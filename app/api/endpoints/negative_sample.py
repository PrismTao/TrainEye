# -*- coding: utf-8 -*-
"""
负样本数据集生成 —— HTTP 层。

配置读写/检查、单图预览（base64 内存返回，不落盘）、批量启动（后台任务）、进度查询。
业务逻辑全部在 app/services/negative_sample_*.py，本模块只做参数校验与协议转换。
认证由 app/api/api.py 统一注入（include_router 的 dependencies），此处不再加认证依赖。
"""
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Body, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_active_user
from app.db.session import SessionLocal, get_db
from app.models.annotation import AnnotationProject as AnnotationProjectModel
from app.models.annotation import ImageAnnotation as ImageAnnotationModel
from app.models.user import User
from app.crud.crud_dataset import dataset
from app.crud.crud_training_task import training_task
from app.services.negative_sample_blend import (
    BlendRequest,
    blend_negatives,
    list_blends,
    plan_revert,
    revert_blend,
)
from app.services.negative_sample_preview import (
    PreviewOptions,
    normalize_device,
    render_preview,
)
from app.services.negative_sample_service import (
    ERASE_MODES,
    NEGATIVE_PROGRESS,
    NegativeSampleRequest,
    describe_existing_dataset,
    generate_negative_dataset,
    load_lama_config,
    save_lama_config,
)

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/config")
def get_lama_config_endpoint() -> Dict[str, Any]:
    """读取 LaMa 配置（原样返回，含 model_path）。"""
    return load_lama_config()


@router.post("/config")
def save_lama_config_endpoint(
    model_path: str = Body(...),
    dilate_kernel_size: int = Body(15),
    device: str = Body("auto"),
) -> Dict[str, Any]:
    """保存 LaMa 配置；权重文件不存在直接 400。"""
    weight = Path(model_path)
    if not weight.exists():
        raise HTTPException(status_code=400, detail=f"LaMa 权重文件不存在: {model_path}")

    config = {
        "model_path": str(weight.resolve()),
        "dilate_kernel_size": dilate_kernel_size,
        "device": normalize_device(device),
    }
    if not save_lama_config(config):
        raise HTTPException(status_code=500, detail="保存 LaMa 配置失败（磁盘不可写?）")
    return {"success": True, "message": "LaMa 配置保存成功", "config": load_lama_config()}


@router.get("/check")
def check_lama_config() -> Dict[str, Any]:
    """检查 LaMa 是否已配置（永不抛异常，前端据此禁用入口按钮）。"""
    config = load_lama_config()
    model_path = str(config.get("model_path") or "")
    if not model_path:
        return {"configured": False, "message": "未配置 LaMa 权重路径", "model_path": ""}
    if not Path(model_path).exists():
        return {
            "configured": False,
            "message": f"LaMa 权重文件不存在: {model_path}",
            "model_path": model_path,
        }
    return {
        "configured": True,
        "message": "LaMa 配置有效",
        "model_path": model_path,
        "config": config,
    }


@router.post("/preview")
def preview_negative_sample(
    image_id: UUID = Body(...),
    class_ids: List[int] = Body(...),
    dilate_kernel_size: int = Body(15),
    device: str = Body("auto"),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """单图预览：返回 mask 与修复结果的 base64，全程内存操作不落盘（批量前的质量闸门）。"""
    img = (
        db.query(ImageAnnotationModel)
        .filter(ImageAnnotationModel.id == image_id)
        .first()
    )
    if not img:
        raise HTTPException(status_code=404, detail="图片标注记录未找到")

    project = (
        db.query(AnnotationProjectModel)
        .filter(AnnotationProjectModel.id == img.project_id)
        .first()
    )
    if not project:
        raise HTTPException(status_code=404, detail="图片所属项目未找到")
    if project.project_type != "segmentation":
        raise HTTPException(status_code=400, detail="生成负样本集仅支持实例分割项目")
    if not class_ids:
        raise HTTPException(status_code=400, detail="请至少选择一个要抹除的类别")

    options = PreviewOptions(
        class_ids=list(class_ids), dilate_kernel_size=dilate_kernel_size, device=device
    )
    return render_preview(img, project, options)


def _run_generate_negatives(request: NegativeSampleRequest) -> None:
    """后台任务：自建 DB session（请求 session 已随响应关闭），异常写入进度。"""
    project_key = str(request.project_id)
    db = SessionLocal()
    try:
        generate_negative_dataset(db, request)
    except Exception as e:  # noqa: BLE001 - 后台任务无调用方，必须兜底写进度
        message = getattr(e, "detail", None) or str(e)
        logger.error(
            f"[NegativeSample] 后台任务异常 project={project_key}: {message}", exc_info=True
        )
        progress = NEGATIVE_PROGRESS.get(project_key) or {}
        progress.update({"status": "failed", "error": str(message)})
        NEGATIVE_PROGRESS[project_key] = progress
    finally:
        db.close()


def _validate_batch_params(
    project: Optional[AnnotationProjectModel],
    class_ids: List[int],
    erase_mode: str,
    dataset_name: str,
) -> None:
    """启动批量前的入参校验（服务层会再校验一次，此处提前给出 4xx）。"""
    if not project:
        raise HTTPException(status_code=404, detail="项目未找到")
    if project.project_type != "segmentation":
        raise HTTPException(status_code=400, detail="生成负样本集仅支持实例分割项目")
    classes = project.classes if isinstance(project.classes, list) else []
    if not class_ids:
        raise HTTPException(status_code=400, detail="请至少选择一个要抹除的类别")
    for cid in class_ids:
        if not isinstance(cid, int) or cid not in range(len(classes)):
            raise HTTPException(status_code=400, detail=f"类别索引非法: {cid}")
    if erase_mode not in ERASE_MODES:
        raise HTTPException(status_code=400, detail=f"抹除模式非法: {erase_mode}")
    if not (dataset_name or "").strip():
        raise HTTPException(status_code=400, detail="数据集名称不能为空")


@router.post("/projects/{project_id}/generate-negatives")
def start_generate_negatives(
    project_id: UUID,
    background_tasks: BackgroundTasks,
    class_ids: List[int] = Body(...),
    dataset_name: str = Body(...),
    dataset_description: str = Body(""),
    erase_mode: str = Body("full"),
    dilate_kernel_size: int = Body(15),
    device: str = Body("auto"),
    limit: Optional[int] = Body(None),
    overwrite: bool = Body(False),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> Dict[str, Any]:
    """
    启动负样本数据集生成任务（异步，立即返回；前端轮询进度接口）。

    需要 current_user 以获取 owner_id（路由级鉴权不注入 current_user，故显式声明依赖）。
    重名在此同步返回 409 —— 任务一旦转入后台，报错就传不回前端了。
    """
    project_key = str(project_id)
    if (NEGATIVE_PROGRESS.get(project_key) or {}).get("status") == "running":
        raise HTTPException(status_code=409, detail="该项目已有负样本生成任务进行中")

    project = (
        db.query(AnnotationProjectModel)
        .filter(AnnotationProjectModel.id == project_id)
        .first()
    )
    _validate_batch_params(project, class_ids, erase_mode, dataset_name)

    # 同步重名检查：未确认覆盖时返回 409 + 可读详情，供前端弹二次确认框
    if not overwrite:
        existing = dataset.get_by_name(db, name=dataset_name.strip())
        if existing:
            raise HTTPException(status_code=409, detail=describe_existing_dataset(existing))

    resolved_request = NegativeSampleRequest(
        project_id=project_id,
        class_ids=list(class_ids),
        dataset_name=dataset_name.strip(),
        dataset_description=dataset_description,
        erase_mode=erase_mode,
        dilate_kernel_size=dilate_kernel_size,
        device=normalize_device(device),
        limit=limit,
        overwrite=overwrite,
        owner_id=current_user.id,
    )
    background_tasks.add_task(_run_generate_negatives, request=resolved_request)

    # 同步占位，保证前端首次轮询不会看到 not_found
    NEGATIVE_PROGRESS[project_key] = {
        "status": "running",
        "total": 0,
        "done": 0,
        "failed": 0,
        "skipped": 0,
        "current_image": "",
        "device": resolved_request.device,
        "elapsed_seconds": 0.0,
        "dataset_id": None,
        "error": None,
    }
    return {
        "success": True,
        "project_id": project_key,
        "dataset_name": resolved_request.dataset_name,
        "erase_mode": resolved_request.erase_mode,
        "device": resolved_request.device,
        "message": "负样本生成任务已启动，请轮询 /generate-negatives-progress 查询进度",
    }


@router.get("/projects/{project_id}/generate-negatives-progress")
def get_generate_negatives_progress(project_id: UUID) -> Dict[str, Any]:
    """查询负样本生成进度；无任务记录时返回 not_found 而非 404。"""
    progress = NEGATIVE_PROGRESS.get(str(project_id))
    if not progress:
        return {"status": "not_found", "total": 0, "done": 0, "failed": 0}

    payload = dict(progress)
    done = int(payload.get("done") or 0)
    total = int(payload.get("total") or 0)
    elapsed = float(payload.get("elapsed_seconds") or 0.0)
    payload["eta_seconds"] = (
        round(elapsed / done * (total - done), 1) if done > 0 and total > done else 0.0
    )
    return payload


# ---------------------------------------------------------------------------
# 负样本掺入（blend）—— 把负样本素材集原地追加进正样本数据集的 train 分片
# ---------------------------------------------------------------------------


@router.post("/blend")
def blend_negatives_endpoint(
    target_dataset_id: str = Body(...),
    negative_dataset_id: str = Body(...),
    count: Optional[int] = Body(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> Dict[str, Any]:
    """
    把负样本掺入目标数据集的 train 分片（原地追加，留台账可撤销）。

    只掺 train：空标签进 val 会使 mAP 恒为 0，且破坏与历史训练的可比性。
    目标数据集已被训练任务引用时不拦截，仅在响应里给出可比性警告。
    """
    result = blend_negatives(db, BlendRequest(
        target_dataset_id=target_dataset_id,
        negative_dataset_id=negative_dataset_id,
        count=count,
        owner_id=current_user.id,
    ))

    warnings = list(result.warnings)
    referencing = (
        db.query(training_task.model)
        .filter(training_task.model.dataset_id == target_dataset_id)
        .all()
    )
    if referencing:
        warnings.append(
            f"该数据集已被 {len(referencing)} 个训练任务引用，掺入后这些任务的数据基础已改变，"
            f"其历史 mAP 与后续训练不再严格可比。"
        )

    return {
        "success": True,
        "blend_id": result.blend_id,
        "blended_count": result.blended_count,
        "skipped_count": len(result.skipped),
        "skipped_files": result.skipped,
        "train_count": result.train_count,
        "ratio": result.ratio,
        "ratio_percent": round(result.ratio * 100, 2),
        "referencing_task_count": len(referencing),
        "warnings": warnings,
        "message": (
            f"已掺入 {result.blended_count} 张负样本，"
            f"占训练集 {result.ratio * 100:.2f}%（train={result.train_count}）"
        ),
    }


@router.get("/blends")
def list_blends_endpoint(
    target_dataset_id: str,
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """列出某数据集的负样本掺入台账（含已撤销记录，供追溯）。"""
    records = list_blends(db, target_dataset_id)
    return {
        "target_dataset_id": target_dataset_id,
        "total": len(records),
        "active_count": sum(1 for r in records if r["status"] == "active"),
        "blends": records,
    }


@router.post("/blend/{blend_id}/revert")
def revert_blend_endpoint(
    blend_id: str,
    dry_run: bool = Body(True, embed=True),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """
    撤销掺入。两步走：先 dry_run=true 拿预览清单，用户确认后再 dry_run=false 真删。

    预览会区分「台账内仍在原位」与「已被数据集分割搬到其它分片的遗留负样本」，
    后者按统一 `_neg` 后缀识别并配对删除标签。
    """
    if dry_run:
        plan = plan_revert(db, blend_id)
        plan["dry_run"] = True
        return plan
    return revert_blend(db, blend_id)

