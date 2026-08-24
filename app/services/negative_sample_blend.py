# -*- coding: utf-8 -*-
"""
负样本掺入服务 —— 把负样本素材集原地追加进正样本数据集的 train 分片，并保留可撤销台账。

设计依据（Ultralytics 官方）：
    "Background images are images with no objects that are added to a dataset to
     reduce False Positives (FP). We recommend about 0-10% background images ...
     No labels are required for background images."
    https://docs.ultralytics.com/yolov5/tutorials/tips-for-best-training-results/

关键决策（与项目负责人确认）：
1. 只掺 train，不动 val/test —— 保证 mAP 与历史训练可比。空标签进 val 会使 mAP 恒为 0。
2. 原地追加而非复制新数据集 —— 省磁盘（11MB vs 6.9GB），代价由台账 + 撤销能力补偿。
3. 撤销采用「file_list 精确删 + 全盘搜遗留」两阶段，因为 split_dataset 可能已把
   负样本随机搬去 val/test（mode=from_train 会 random.sample，redistribute 会清空重排）。
4. 删除必须图标配对：rglob("*_neg.*") 会同时命中 images 与 labels，
   实测负样本集 21 张图匹配出 42 个文件，笼统删除易误判数量。
"""
import logging
import os
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.crud.crud_dataset import dataset as dataset_crud
from app.crud.crud_negative_blend import negative_blend as blend_crud
from app.models.dataset import Dataset as DatasetModel
from app.models.negative_blend import NegativeBlend

logger = logging.getLogger(__name__)

IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".bmp", ".webp")
# 负样本生成器统一使用的文件名后缀（见 negative_sample_service.py 写出 f"{stem}_neg{suffix}"）
NEGATIVE_SUFFIX = "_neg"
SPLITS = ("train", "val", "test")
# Ultralytics 建议上限，超过仅警告不拦截
RECOMMENDED_MAX_RATIO = 0.10


@dataclass
class BlendRequest:
    """一次掺入请求的参数。"""

    target_dataset_id: str
    negative_dataset_id: str
    # None 表示全部掺入；指定则取前 N 张（按文件名排序，保证可复现）
    count: Optional[int] = None
    owner_id: Optional[int] = None


@dataclass
class BlendResult:
    """掺入结果，供端点组装响应。"""

    blend_id: str
    blended_count: int
    skipped: List[str] = field(default_factory=list)
    train_count: int = 0
    ratio: float = 0.0
    warnings: List[str] = field(default_factory=list)


def _list_negative_images(negative_dir: Path) -> List[Path]:
    """列出负样本集 train/images 下的图片，按名排序以保证 count 截断可复现。"""
    images_dir = negative_dir / "train" / "images"
    if not images_dir.exists():
        return []
    files = [
        p for p in images_dir.iterdir()
        if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
    ]
    return sorted(files, key=lambda p: p.name)


def _count_split_images(dataset_dir: Path, split: str) -> int:
    """统计某分片的图片数量。"""
    images_dir = dataset_dir / split / "images"
    if not images_dir.exists():
        return 0
    return sum(
        1 for p in images_dir.iterdir()
        if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
    )


def _validate_blend(
    db: Session, request: BlendRequest
) -> Tuple[DatasetModel, DatasetModel, Path, Path]:
    """
    校验掺入前置条件，返回 (目标数据集, 负样本集, 目标目录, 负样本目录)。

    幂等保护：同一对已有 active 台账时直接拒绝，避免掺两遍导致数量翻倍。
    """
    target = dataset_crud.get(db, id=request.target_dataset_id)
    if not target:
        raise HTTPException(status_code=404, detail="目标数据集未找到")
    negative = dataset_crud.get(db, id=request.negative_dataset_id)
    if not negative:
        raise HTTPException(status_code=404, detail="负样本数据集未找到")
    if str(target.id) == str(negative.id):
        raise HTTPException(status_code=400, detail="目标数据集与负样本数据集不能相同")

    if getattr(target, "is_external", False):
        raise HTTPException(
            status_code=400,
            detail="外部数据集为引用式导入，掺入会直接改动原始目录，已禁止。请先复制为系统数据集。",
        )

    # 负样本集不能作为掺入目标：它自己就是背景素材池，掺进去没有任何意义，
    # 且会让两批负样本混在一起无法分别撤销。
    if getattr(target, "is_negative", False):
        raise HTTPException(
            status_code=400,
            detail=(
                f"「{target.name}」是负样本素材集，不能作为掺入目标。"
                f"负样本只应掺入含真实标注的正样本数据集。"
            ),
        )

    # 来源必须是负样本集：掺入带标注的正样本会让目标数据集出现重复/冲突标注
    if not getattr(negative, "is_negative", False):
        raise HTTPException(
            status_code=400,
            detail=(
                f"「{negative.name}」不是负样本素材集，不能作为掺入来源。"
                f"请在「在线标注」页对实例分割项目使用「生成负样本集」来产出负样本。"
            ),
        )

    target_dir = Path(str(target.path or ""))
    negative_dir = Path(str(negative.path or ""))
    if not target_dir.exists():
        raise HTTPException(status_code=400, detail=f"目标数据集目录不存在: {target_dir}")
    if not negative_dir.exists():
        raise HTTPException(status_code=400, detail=f"负样本数据集目录不存在: {negative_dir}")
    if not (target_dir / "train" / "images").exists():
        raise HTTPException(
            status_code=400,
            detail="目标数据集缺少 train/images 分片，无法掺入负样本",
        )

    target_classes = [str(c) for c in (target.classes if isinstance(target.classes, list) else [])]
    negative_classes = [
        str(c) for c in (negative.classes if isinstance(negative.classes, list) else [])
    ]
    if target_classes != negative_classes:
        raise HTTPException(
            status_code=400,
            detail=(
                f"类别列表不一致，掺入会导致类别索引错位。"
                f"目标 {len(target_classes)} 类，负样本 {len(negative_classes)} 类。"
            ),
        )

    existing = blend_crud.get_active_by_pair(
        db, target_dataset_id=target.id, negative_dataset_id=negative.id
    )
    if existing:
        raise HTTPException(
            status_code=409,
            detail=(
                f"该负样本集已掺入过（{existing.image_count} 张，"
                f"{existing.blended_at.strftime('%Y-%m-%d %H:%M') if existing.blended_at else '未知时间'}）。"
                f"如需重新掺入，请先撤销上一次掺入。"
            ),
        )

    return target, negative, target_dir, negative_dir


def blend_negatives(db: Session, request: BlendRequest) -> BlendResult:
    """
    把负样本集的图片与空标签追加进目标数据集的 train 分片。

    同名文件跳过而不覆盖，避免破坏用户原有数据；跳过项记入台账 skipped_files。
    """
    target, negative, target_dir, negative_dir = _validate_blend(db, request)

    sources = _list_negative_images(negative_dir)
    if not sources:
        raise HTTPException(
            status_code=400, detail="负样本数据集的 train/images 下没有图片"
        )
    if request.count is not None and request.count > 0:
        sources = sources[: request.count]

    dst_images = target_dir / "train" / "images"
    dst_labels = target_dir / "train" / "labels"
    os.makedirs(dst_images, exist_ok=True)
    os.makedirs(dst_labels, exist_ok=True)

    src_labels = negative_dir / "train" / "labels"
    file_list: List[str] = []
    skipped: List[str] = []
    blended = 0

    for src_img in sources:
        dst_img = dst_images / src_img.name
        if dst_img.exists():
            skipped.append(src_img.name)
            logger.warning(f"[Blend] 跳过同名图片: {src_img.name}")
            continue
        try:
            shutil.copy2(str(src_img), str(dst_img))
            file_list.append(f"train/images/{src_img.name}")

            # 负样本标签为空文件；源缺失也要建空标签，否则 YOLO 会当成未标注图
            label_name = f"{src_img.stem}.txt"
            src_label = src_labels / label_name
            dst_label = dst_labels / label_name
            if src_label.exists():
                shutil.copy2(str(src_label), str(dst_label))
            else:
                dst_label.write_text("", encoding="utf-8")
            file_list.append(f"train/labels/{label_name}")
            blended += 1
        except OSError as e:
            logger.error(f"[Blend] 复制失败 {src_img.name}: {e}", exc_info=True)
            # 图已落地但标签失败时回滚该图，避免留下无标签孤图
            if dst_img.exists():
                dst_img.unlink(missing_ok=True)
                if f"train/images/{src_img.name}" in file_list:
                    file_list.remove(f"train/images/{src_img.name}")
            skipped.append(src_img.name)

    if blended == 0:
        raise HTTPException(
            status_code=400,
            detail=f"没有任何负样本被掺入（{len(skipped)} 张因同名或复制失败被跳过）",
        )

    train_count = _count_split_images(target_dir, "train")
    val_count = _count_split_images(target_dir, "val")
    test_count = _count_split_images(target_dir, "test")
    dataset_crud.update(db, db_obj=target, obj_in={
        "image_count": train_count + val_count + test_count,
        "train_count": train_count,
        "val_count": val_count,
        "test_count": test_count,
    })

    record = blend_crud.create_with_fields(db, obj_in={
        "target_dataset_id": target.id,
        "negative_dataset_id": negative.id,
        "negative_dataset_name": str(negative.name or ""),
        "image_count": blended,
        "file_list": file_list,
        "skipped_files": skipped,
        "status": "active",
        "owner_id": request.owner_id,
    })

    ratio = (blended / train_count) if train_count else 0.0
    warnings: List[str] = []
    if ratio > RECOMMENDED_MAX_RATIO:
        warnings.append(
            f"负样本占训练集 {ratio * 100:.1f}%，超过 Ultralytics 建议的 0-10% 上限，"
            f"可能压低召回率。"
        )
    warnings.append(
        "请勿对该数据集再执行「比例分割」：分割会把负样本随机打散进 val/test，"
        "空标签验证图会拉低 mAP 且破坏与历史训练的可比性。"
    )
    if skipped:
        warnings.append(f"{len(skipped)} 张因文件名已存在而跳过。")

    logger.info(
        f"[Blend] 掺入完成 target={target.name} negative={negative.name} "
        f"掺入={blended} 跳过={len(skipped)} train={train_count} 占比={ratio * 100:.2f}%"
    )

    return BlendResult(
        blend_id=str(record.id),
        blended_count=blended,
        skipped=skipped,
        train_count=train_count,
        ratio=round(ratio, 4),
        warnings=warnings,
    )


def _scan_stray_negatives(target_dir: Path, known: set) -> List[str]:
    """
    全盘搜三个分片里清单外的 `_neg` 图片 —— 它们是被 split_dataset 搬走的负样本。

    只认 images 目录下的图片文件，标签由调用方按 stem 配对推导，
    避免 rglob("*_neg.*") 把 labels 也算成「张数」（21 张图会匹配出 42 个文件）。
    """
    stray: List[str] = []
    for split in SPLITS:
        images_dir = target_dir / split / "images"
        if not images_dir.exists():
            continue
        for p in sorted(images_dir.iterdir(), key=lambda x: x.name):
            if not p.is_file() or p.suffix.lower() not in IMAGE_EXTENSIONS:
                continue
            if NEGATIVE_SUFFIX not in p.stem:
                continue
            rel = f"{split}/images/{p.name}"
            if rel not in known:
                stray.append(rel)
    return stray


def plan_revert(db: Session, blend_id: str) -> Dict[str, Any]:
    """
    撤销预览（dry_run）：算出将删除哪些文件，不做任何改动。

    分两类呈现：
      tracked —— 台账 file_list 里仍在原位的文件（精确、安全）
      stray   —— 清单外的 `_neg` 图片，通常是被数据集分割搬到 val/test 的
      missing —— 台账里有但已不在磁盘上的（已被删除或改名）
    """
    record = blend_crud.get(db, id=blend_id)
    if not record:
        raise HTTPException(status_code=404, detail="掺入记录未找到")

    target = dataset_crud.get(db, id=record.target_dataset_id)
    if not target:
        raise HTTPException(status_code=404, detail="目标数据集已不存在，无法撤销")
    target_dir = Path(str(target.path or ""))
    if not target_dir.exists():
        raise HTTPException(status_code=400, detail=f"目标数据集目录不存在: {target_dir}")

    recorded = [str(x) for x in (record.file_list or [])]
    tracked: List[str] = []
    missing: List[str] = []
    for rel in recorded:
        if (target_dir / rel).exists():
            tracked.append(rel)
        else:
            missing.append(rel)

    stray_images = _scan_stray_negatives(target_dir, set(recorded))
    # 为每张遗留图配对同名标签，避免只删图留下孤儿标签
    stray: List[str] = []
    for rel in stray_images:
        stray.append(rel)
        split = rel.split("/", 1)[0]
        stem = Path(rel).stem
        label_rel = f"{split}/labels/{stem}.txt"
        if (target_dir / label_rel).exists():
            stray.append(label_rel)

    tracked_images = [r for r in tracked if "/images/" in r]
    stray_only_images = [r for r in stray if "/images/" in r]

    return {
        "blend_id": str(record.id),
        "status": record.status,
        "target_dataset_id": str(target.id),
        "target_dataset_name": str(target.name or ""),
        "negative_dataset_name": str(record.negative_dataset_name or ""),
        "recorded_count": record.image_count or 0,
        "tracked": tracked,
        "tracked_image_count": len(tracked_images),
        "stray": stray,
        "stray_image_count": len(stray_only_images),
        "missing": missing,
        "total_files_to_delete": len(tracked) + len(stray),
        "summary": (
            f"将从数据集「{target.name}」删除 "
            f"{len(tracked_images) + len(stray_only_images)} 张负样本图片"
            f"（含配套标签共 {len(tracked) + len(stray)} 个文件）。"
            + (f" 其中 {len(stray_only_images)} 张已被数据集分割移动到其它分片。"
               if stray_only_images else "")
            + (f" {len(missing)} 个台账记录的文件已不在磁盘上，将跳过。" if missing else "")
        ),
    }


def revert_blend(db: Session, blend_id: str) -> Dict[str, Any]:
    """
    执行撤销：按预览清单删除文件，回写数据集计数，台账标记 reverted。

    尽力回滚 + 诚实报告：删不掉的逐项记录，不假装成功。
    """
    plan = plan_revert(db, blend_id)
    record = blend_crud.get(db, id=blend_id)
    if record.status == "reverted":
        raise HTTPException(status_code=400, detail="该掺入记录已撤销，无需重复操作")

    target = dataset_crud.get(db, id=record.target_dataset_id)
    target_dir = Path(str(target.path or ""))

    deleted: List[str] = []
    failed: List[str] = []
    for rel in list(plan["tracked"]) + list(plan["stray"]):
        path = target_dir / rel
        try:
            if path.exists():
                path.unlink()
                deleted.append(rel)
        except OSError as e:
            failed.append(rel)
            logger.error(f"[Blend] 撤销删除失败 {rel}: {e}")

    train_count = _count_split_images(target_dir, "train")
    val_count = _count_split_images(target_dir, "val")
    test_count = _count_split_images(target_dir, "test")
    dataset_crud.update(db, db_obj=target, obj_in={
        "image_count": train_count + val_count + test_count,
        "train_count": train_count,
        "val_count": val_count,
        "test_count": test_count,
    })

    deleted_images = [r for r in deleted if "/images/" in r]
    note = (
        f"撤销：删除 {len(deleted_images)} 张图片（共 {len(deleted)} 个文件）"
        f"，失败 {len(failed)}，台账缺失 {len(plan['missing'])}"
    )
    blend_crud.mark_reverted(db, db_obj=record, note=note)
    logger.info(f"[Blend] {note} target={target.name}")

    return {
        "success": True,
        "blend_id": str(record.id),
        "deleted_image_count": len(deleted_images),
        "deleted_file_count": len(deleted),
        "failed": failed,
        "missing": plan["missing"],
        "train_count": train_count,
        "val_count": val_count,
        "test_count": test_count,
        "message": note,
    }


def list_blends(db: Session, target_dataset_id: str) -> List[Dict[str, Any]]:
    """列出某数据集的掺入台账，供前端展示与撤销入口。"""
    records = blend_crud.get_by_target(db, target_dataset_id=target_dataset_id)
    return [
        {
            "id": str(r.id),
            "negative_dataset_id": str(r.negative_dataset_id) if r.negative_dataset_id else None,
            "negative_dataset_name": str(r.negative_dataset_name or ""),
            "image_count": r.image_count or 0,
            "skipped_count": len(r.skipped_files or []),
            "blended_at": r.blended_at.isoformat() if r.blended_at else None,
            "reverted_at": r.reverted_at.isoformat() if r.reverted_at else None,
            "status": r.status,
            "note": r.note,
        }
        for r in records
    ]
