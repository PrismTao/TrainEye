# -*- coding: utf-8 -*-
"""
负样本数据集生成服务。

流程：取实例分割项目的人工标注 polygon -> 归一化坐标光栅化为 mask -> 膨胀
-> LaMa（simple-lama-inpainting，Apache-2.0，TorchScript）修复抹除目标物
-> 打包为一个全新的独立 YOLO 数据集（图片 + 空标签/保留标签）。

不调用 SAM3：已有人工修正过的 polygon 就是 mask 源（项目负责人的架构决定）。
"""
import json
import logging
import os
import shutil
import time
import uuid
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import UUID

import cv2
import numpy as np
from PIL import Image
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.paths import paths as output_paths
from app.crud import image_annotation
from app.crud.crud_dataset import dataset
from app.models.annotation import AnnotationProject as AnnotationProjectModel
from app.services.negative_sample_dataset import (
    create_dataset_dirs,
    resolve_source_image,
    write_dataset_meta,
    write_label,
)
from app.services.negative_sample_mask import (
    build_mask,
    has_target_class,
    imread_unicode,
    imwrite_unicode,
)

logger = logging.getLogger(__name__)

# 配置文件（运行时生成，仿 sam3_config.json）
LAMA_CONFIG_FILE = "lama_config.json"

DEFAULT_LAMA_CONFIG: Dict[str, Any] = {
    "model_path": "",
    "dilate_kernel_size": 15,
    "device": "auto",
    "last_updated": None,
}

# LaMa 模型缓存：key = f"{model_path}|{device}"，避免每图重载 200MB TorchScript 模型
_LAMA_MODEL_CACHE: Dict[str, Any] = {}

# 负样本生成任务进度（内存字典，重启清空；key = project_id 字符串）
NEGATIVE_PROGRESS: Dict[str, Dict[str, Any]] = {}

ERASE_MODES = ("full", "partial")


class LamaConfigError(Exception):
    """LaMa 权重未配置或路径无效。"""


class LamaModelLoadError(Exception):
    """LaMa 模型构造失败（依赖缺失或权重损坏）。"""


@dataclass(frozen=True)
class NegativeSampleRequest:
    """一次负样本数据集生成请求的全部参数。"""

    project_id: UUID
    class_ids: List[int]
    dataset_name: str
    dataset_description: str = ""
    erase_mode: str = "full"
    dilate_kernel_size: int = 15
    device: str = "auto"
    limit: Optional[int] = None
    model_path: Optional[str] = None
    # 同名数据集已存在时是否删除旧记录与旧目录后重建（前端二次确认后置 True）
    overwrite: bool = False
    # 数据集归属用户；None 时由 init_db 的存量迁移兜底归给 admin
    owner_id: Optional[int] = None


def load_lama_config() -> Dict[str, Any]:
    """加载 LaMa 配置，文件缺失或损坏时返回默认配置。"""
    try:
        with open(LAMA_CONFIG_FILE, "r", encoding="utf-8") as f:
            config = json.load(f)
    except FileNotFoundError:
        return dict(DEFAULT_LAMA_CONFIG)
    except (json.JSONDecodeError, OSError) as e:
        logger.error(f"加载LaMa配置失败: {e}")
        return dict(DEFAULT_LAMA_CONFIG)
    merged = dict(DEFAULT_LAMA_CONFIG)
    if isinstance(config, dict):
        merged.update(config)
    return merged


def save_lama_config(config: Dict[str, Any]) -> bool:
    """保存 LaMa 配置（自动写入 last_updated）。"""
    payload = dict(DEFAULT_LAMA_CONFIG)
    payload.update(config or {})
    payload["last_updated"] = datetime.now().isoformat()
    try:
        with open(LAMA_CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        return True
    except OSError as e:
        logger.error(f"保存LaMa配置失败: {e}")
        return False


def _resolve_device(device: str) -> str:
    """
    解析 device 参数为实际可用设备字符串。

    - "auto": CUDA 可用则 cuda:0，否则 cpu
    - "cpu": 强制 CPU
    - "cuda:N": 不可用时降级为 cpu 并 warning（不抛异常）
    """
    try:
        import torch
    except ImportError:
        logger.warning("[NegativeSample] torch 不可用，降级为 cpu")
        return "cpu"

    if device == "auto":
        return "cuda:0" if torch.cuda.is_available() else "cpu"
    if device == "cpu":
        return "cpu"
    if device.startswith("cuda:"):
        try:
            idx = int(device.split(":", 1)[1])
        except ValueError:
            logger.warning(f"[NegativeSample] device 格式错误: {device}，降级为 cpu")
            return "cpu"
        if torch.cuda.is_available() and 0 <= idx < torch.cuda.device_count():
            return device
        logger.warning(f"[NegativeSample] 请求 {device} 不可用（CUDA 不可用或索引越界），降级为 cpu")
        return "cpu"

    logger.warning(f"[NegativeSample] 未知 device: {device}，降级为 cpu")
    return "cpu"


def get_lama_model(model_path: str, device: str) -> Any:
    """
    构造（或从缓存取）SimpleLama 实例。

    :param model_path: big-lama.pt 的绝对路径（必填，simple-lama 只认 LAMA_MODEL 环境变量）
    :param device: 已由 _resolve_device 解析过的设备字符串
    """
    if not model_path:
        raise LamaConfigError("LaMa 权重未配置：请先在设置页填写 big-lama.pt 的绝对路径")
    weight = Path(model_path)
    if not weight.exists():
        raise LamaConfigError(f"LaMa 权重文件不存在: {weight}")

    cache_key = f"{model_path}|{device}"
    cached = _LAMA_MODEL_CACHE.get(cache_key)
    if cached is not None:
        logger.info(f"[NegativeSample] LaMa 模型缓存命中: {cache_key}")
        return cached

    import torch
    from simple_lama_inpainting import SimpleLama

    # 该库唯一支持的本地权重注入方式：构造前设置环境变量
    os.environ["LAMA_MODEL"] = str(weight)
    started = time.time()
    try:
        model = SimpleLama(device=torch.device(device))
    except Exception as e:
        raise LamaModelLoadError(f"LaMa 模型加载失败（device={device}）: {e}") from e
    logger.info(f"[NegativeSample] LaMa 模型加载完成 device={device} 耗时={time.time() - started:.1f}s")

    _LAMA_MODEL_CACHE[cache_key] = model
    return model


def erase_image(model: Any, bgr: "np.ndarray", mask: "np.ndarray") -> "np.ndarray":
    """
    对单张图执行抹除，返回修复后的 BGR 图。

    LaMa 要求 RGB 输入，返回 PIL(RGB)；此处负责两次通道转换，
    弄反会得到颜色通道翻转的输出。
    """
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    result = model(Image.fromarray(rgb), mask)
    result_rgb = np.array(result)
    return cv2.cvtColor(result_rgb, cv2.COLOR_RGB2BGR)


def _validate_request(db: Session, request: NegativeSampleRequest) -> AnnotationProjectModel:
    """校验项目类型、类别索引、模式与数据集重名，返回项目对象。"""
    project = (
        db.query(AnnotationProjectModel)
        .filter(AnnotationProjectModel.id == request.project_id)
        .first()
    )
    if not project:
        raise HTTPException(status_code=404, detail="项目未找到")
    if project.project_type != "segmentation":
        raise HTTPException(status_code=400, detail="生成负样本集仅支持实例分割项目")

    classes = project.classes if isinstance(project.classes, list) else []
    if not request.class_ids:
        raise HTTPException(status_code=400, detail="请至少选择一个要抹除的类别")
    for cid in request.class_ids:
        if not isinstance(cid, int) or cid < 0 or cid >= len(classes):
            raise HTTPException(status_code=400, detail=f"类别索引非法: {cid}")
    if request.erase_mode not in ERASE_MODES:
        raise HTTPException(status_code=400, detail=f"抹除模式非法: {request.erase_mode}")
    if not request.dataset_name:
        raise HTTPException(status_code=400, detail="数据集名称不能为空")
    existing = dataset.get_by_name(db, name=request.dataset_name)
    if existing and not request.overwrite:
        raise HTTPException(status_code=409, detail=describe_existing_dataset(existing))
    return project


def describe_existing_dataset(existing: Any) -> str:
    """把重名数据集的关键信息拼成一句人能看懂的提示（含张数与创建时间）。"""
    count = getattr(existing, "image_count", None) or 0
    created = getattr(existing, "created_at", None)
    when = created.strftime("%Y-%m-%d %H:%M") if created else "未知时间"
    return (
        f"数据集「{getattr(existing, 'name', '')}」已存在"
        f"（{count} 张，创建于 {when}）。可覆盖重建，或改用其它名称。"
    )


def remove_existing_dataset(db: Session, name: str) -> None:
    """overwrite 时清理同名旧数据集：先删磁盘目录，再删数据库记录。"""
    existing = dataset.get_by_name(db, name=name)
    if not existing:
        return
    old_path = str(getattr(existing, "path", "") or "")
    if old_path:
        shutil.rmtree(old_path, ignore_errors=True)
        logger.info(f"[NegativeSample] 覆盖重建：已删除旧目录 {old_path}")
    db.delete(existing)
    db.commit()
    logger.info(f"[NegativeSample] 覆盖重建：已删除旧数据集记录 name={name}")


def _init_progress(project_key: str, total: int, skipped: int, device: str) -> Dict[str, Any]:
    progress: Dict[str, Any] = {
        "status": "running",
        "total": total,
        "done": 0,
        "failed": 0,
        "skipped": skipped,
        "current_image": "",
        "device": device,
        "elapsed_seconds": 0.0,
        "dataset_id": None,
        "error": None,
    }
    NEGATIVE_PROGRESS[project_key] = progress
    return progress


def generate_negative_dataset(db: Session, request: NegativeSampleRequest) -> Dict[str, Any]:
    """
    批量生成负样本数据集（供后台任务调用；调用方负责自建/关闭 DB session）。

    单图失败不中断整批：累加 failed 并继续，最终状态仍为 completed。
    """
    project_key = str(request.project_id)
    project = _validate_request(db, request)

    resolved_device = _resolve_device(request.device)
    model_path = request.model_path if request.model_path is not None else load_lama_config().get("model_path", "")
    model = get_lama_model(str(model_path), resolved_device)

    images = image_annotation.get_by_project_id(db, project_id=request.project_id)
    candidates = [
        img for img in images
        if has_target_class(img.annotations if isinstance(img.annotations, list) else [], request.class_ids)
    ]
    skipped = len(images) - len(candidates)
    if request.limit is not None and request.limit > 0:
        candidates = candidates[: request.limit]

    total = len(candidates)
    progress = _init_progress(project_key, total, skipped, resolved_device)
    if total == 0:
        progress["status"] = "failed"
        progress["error"] = "该项目没有包含所选类别的已标注图片"
        raise HTTPException(status_code=400, detail=progress["error"])

    classes = [str(c) for c in (project.classes if isinstance(project.classes, list) else [])]
    dataset_dir = output_paths.DATASETS_DIR / str(uuid.uuid4())
    images_dir, labels_dir = create_dataset_dirs(dataset_dir)
    image_directory = str(project.image_directory or "")

    started = time.time()
    logger.info(
        f"[NegativeSample] 任务开始 project={project.name} 图片数={total} 跳过={skipped} "
        f"模式={request.erase_mode} 设备={resolved_device} 膨胀={request.dilate_kernel_size}"
    )

    for index, img in enumerate(candidates, start=1):
        image_name = str(img.image_name or "")
        progress["current_image"] = image_name
        logger.info(f"[NegativeSample] [{index}/{total}] 开始 {image_name}")
        image_started = time.time()
        try:
            annotations = img.annotations if isinstance(img.annotations, list) else []
            source = resolve_source_image(image_directory, image_name, str(img.image_path or ""))
            bgr = imread_unicode(source)
            if bgr is None:
                raise ValueError(f"图片解码失败（可能已损坏）: {source}")
            height, width = bgr.shape[:2]
            mask, used = build_mask(
                annotations, width, height, request.class_ids, request.dilate_kernel_size
            )
            if used == 0:
                progress["skipped"] = int(progress["skipped"]) + 1
                logger.warning(f"[NegativeSample] [{index}/{total}] 跳过 {image_name}：无有效多边形")
                continue

            result_bgr = erase_image(model, bgr, mask)
            stem = Path(image_name).stem
            suffix = Path(image_name).suffix or ".png"
            imwrite_unicode(images_dir / f"{stem}_neg{suffix}", result_bgr)
            write_label(
                labels_dir / f"{stem}_neg.txt", annotations, request.erase_mode, request.class_ids
            )
            progress["done"] = int(progress["done"]) + 1
            logger.info(
                f"[NegativeSample] [{index}/{total}] 完成 {image_name} 抹除{used}个实例 "
                f"耗时{time.time() - image_started:.1f}s"
            )
        except (OSError, ValueError, RuntimeError, FileNotFoundError) as e:
            progress["failed"] = int(progress["failed"]) + 1
            logger.error(f"[NegativeSample] [{index}/{total}] 失败 {image_name}: {e}", exc_info=True)
        finally:
            progress["elapsed_seconds"] = round(time.time() - started, 1)

    progress["current_image"] = ""
    done = int(progress["done"])
    if done == 0:
        shutil.rmtree(dataset_dir, ignore_errors=True)
        progress["status"] = "failed"
        progress["error"] = "所有图片均处理失败，未生成数据集"
        logger.error(f"[NegativeSample] 任务失败：0/{total} 成功，已清理目录 {dataset_dir}")
        return progress

    write_dataset_meta(dataset_dir, classes, request.erase_mode)
    # 覆盖重建：产物已就位才删旧数据，避免生成失败却丢了原有数据集
    if request.overwrite:
        remove_existing_dataset(db, request.dataset_name)
    created = dataset.create_with_fields(db, obj_in={
        "name": request.dataset_name,
        "description": request.dataset_description,
        "classes": classes,
        "path": str(dataset_dir),
        "image_count": done,
        "status": "available",
        "task": "segmentation",
        "is_negative": True,
        "owner_id": request.owner_id,
    })
    progress["dataset_id"] = str(created.id)
    progress["status"] = "completed"
    progress["elapsed_seconds"] = round(time.time() - started, 1)
    logger.info(
        f"[NegativeSample] 任务完成 数据集={request.dataset_name} id={created.id} "
        f"成功={done} 失败={progress['failed']} 跳过={progress['skipped']} "
        f"总耗时={progress['elapsed_seconds']}s"
    )
    return progress
