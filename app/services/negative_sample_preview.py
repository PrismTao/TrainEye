# -*- coding: utf-8 -*-
"""
单图预览管线 —— 读图 -> 光栅化 mask -> LaMa 抹除 -> base64 内存编码。

与批量流程共用 negative_sample_service 的模型缓存与设备解析；全程不落盘，
产物只以 base64 出现在 HTTP 响应体里（批量前的质量闸门）。
"""
import base64
import logging
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Set

import cv2
from fastapi import HTTPException

from app.services.negative_sample_dataset import resolve_source_image
from app.services.negative_sample_mask import build_mask, imread_unicode
from app.services.negative_sample_service import (
    LamaConfigError,
    LamaModelLoadError,
    _resolve_device,
    erase_image,
    get_lama_model,
    load_lama_config,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class PreviewOptions:
    """一次预览请求的可调参数。"""

    class_ids: List[int]
    dilate_kernel_size: int = 15
    device: str = "auto"


def allowed_devices() -> Set[str]:
    """device 白名单：auto/cpu + 实际可用的 cuda:N。"""
    allowed = {"auto", "cpu"}
    try:
        import torch as _torch

        if _torch.cuda.is_available():
            for i in range(_torch.cuda.device_count()):
                allowed.add(f"cuda:{i}")
    except ImportError:
        pass
    return allowed


def normalize_device(device: str) -> str:
    """非法 device 降级为 auto 并告警（不报错，与批量预标注行为一致）。"""
    if device in allowed_devices():
        return device
    logger.warning(f"[NegativeSample] 未知 device={device}，降级为 auto")
    return "auto"


def load_model_or_400(device: str) -> Any:
    """按当前配置加载 LaMa 模型；未配置/权重损坏一律转 400，不外泄 500。"""
    model_path = str(load_lama_config().get("model_path") or "")
    try:
        return get_lama_model(model_path, device)
    except (LamaConfigError, LamaModelLoadError) as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


def _encode_base64(image: Any, suffix: str) -> str:
    ok, buf = cv2.imencode(suffix, image)
    if not ok:
        raise HTTPException(status_code=500, detail=f"图片编码失败: {suffix}")
    return base64.b64encode(buf.tobytes()).decode()


def render_preview(img: Any, project: Any, options: PreviewOptions) -> Dict[str, Any]:
    """对单张图跑一次抹除，返回 mask 与结果的 base64 及统计数值。"""
    resolved_device = _resolve_device(normalize_device(options.device))
    model = load_model_or_400(resolved_device)

    try:
        source = resolve_source_image(
            str(project.image_directory or ""),
            str(img.image_name or ""),
            str(img.image_path or ""),
        )
        bgr = imread_unicode(source)
    except (FileNotFoundError, OSError) as e:
        raise HTTPException(status_code=400, detail=f"源图读取失败: {e}") from e
    if bgr is None:
        raise HTTPException(status_code=400, detail=f"图片解码失败（可能已损坏）: {source}")

    height, width = bgr.shape[:2]
    annotations = img.annotations if isinstance(img.annotations, list) else []
    mask, used = build_mask(
        annotations, width, height, options.class_ids, options.dilate_kernel_size
    )
    if used == 0:
        raise HTTPException(status_code=400, detail="该图不含所选类别的有效多边形标注")

    started = time.time()
    try:
        result_bgr = erase_image(model, bgr, mask)
    except (RuntimeError, ValueError) as e:
        logger.error(f"[NegativeSample] 预览抹除失败 image={img.image_name}: {e}", exc_info=True)
        raise HTTPException(status_code=400, detail=f"抹除失败: {e}") from e
    elapsed = round(time.time() - started, 2)

    mask_ratio = round(float((mask > 0).sum()) / float(width * height), 4)
    logger.info(
        f"[NegativeSample] 预览完成 image={img.image_name} 实例={used} "
        f"mask占比={mask_ratio} 设备={resolved_device} 耗时={elapsed}s"
    )
    return {
        "success": True,
        "image_name": str(img.image_name or ""),
        "image_size": {"width": width, "height": height},
        "mask_base64": _encode_base64(mask, ".png"),
        "result_base64": _encode_base64(result_bgr, ".jpg"),
        "mask_pixel_ratio": mask_ratio,
        "instances_erased": used,
        "elapsed_seconds": elapsed,
        "device": resolved_device,
    }
