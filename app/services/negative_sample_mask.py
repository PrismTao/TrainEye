# -*- coding: utf-8 -*-
"""
负样本生成 —— 图像 IO 与 mask 光栅化辅助函数。

从 diag_negative_poc.py 中已实证验证的逻辑抽取而来（真实项目图 1280x720，
2/2 实例光栅化成功，mask 覆盖 3.02% 像素）。
"""
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

import cv2
import numpy as np

logger = logging.getLogger(__name__)


class NegativeSampleImageError(Exception):
    """图像读写失败（文件缺失/损坏/编码失败）。"""


def imread_unicode(path: Union[str, Path]) -> Optional["np.ndarray"]:
    """
    读取图片为 BGR ndarray。

    必须用 np.fromfile + cv2.imdecode：cv2.imread 在 Windows 上无法读取
    含中文字符的路径（本项目标注目录形如
    app/static/annotations/project_安全帽20250521_.../images/1071.png）。

    返回 None 表示解码失败（文件损坏或不是图片）。
    """
    file_path = Path(path)
    if not file_path.exists():
        raise NegativeSampleImageError(f"图片文件不存在: {file_path}")
    data = np.fromfile(str(file_path), dtype=np.uint8)
    if data.size == 0:
        raise NegativeSampleImageError(f"图片文件为空: {file_path}")
    return cv2.imdecode(data, cv2.IMREAD_COLOR)


def imwrite_unicode(path: Union[str, Path], image: "np.ndarray") -> None:
    """
    写出 BGR ndarray 到磁盘。

    用 cv2.imencode + tofile，同理规避 cv2.imwrite 的非 ASCII 路径问题。
    """
    file_path = Path(path)
    suffix = file_path.suffix if file_path.suffix else ".png"
    ok, buf = cv2.imencode(suffix, image)
    if not ok:
        raise NegativeSampleImageError(f"图片编码失败（后缀 {suffix} 不受支持?）: {file_path}")
    buf.tofile(str(file_path))


def _polygon_to_pixels(
    points: Sequence[Any], width: int, height: int
) -> Optional[List[Tuple[float, float]]]:
    """
    归一化坐标 -> 像素坐标点列。

    兼容嵌套 [[x,y],...] 与扁平 [x1,y1,x2,y2,...] 两种格式
    （见 app/schemas/annotation.py:40）。退化多边形返回 None。
    """
    if not points:
        return None

    first = points[0]
    if isinstance(first, (int, float)):
        if len(points) < 6:
            return None  # 扁平格式至少需要 3 个点 = 6 个数值
        pairs = [(float(points[i]), float(points[i + 1])) for i in range(0, len(points) - 1, 2)]
    else:
        if len(points) < 3:
            return None  # 嵌套格式至少需要 3 个点
        pairs = []
        for p in points:
            if not isinstance(p, (list, tuple)) or len(p) < 2:
                return None
            pairs.append((float(p[0]), float(p[1])))

    return [(x * width, y * height) for x, y in pairs]


def build_mask(
    annotations: Optional[List[Dict[str, Any]]],
    width: int,
    height: int,
    target_class_ids: Optional[Sequence[int]] = None,
    dilate_kernel_size: int = 15,
) -> Tuple["np.ndarray", int]:
    """
    把人工标注的分割多边形光栅化为单通道 mask（非零即待修复）。

    :param annotations: ImageAnnotation.annotations，元素形如 {class_id, points}
    :param width: 图片实际宽度（像素）
    :param height: 图片实际高度（像素）
    :param target_class_ids: 只光栅化这些 class_id；None 表示全部
    :param dilate_kernel_size: 膨胀核大小，<=1 表示不膨胀（15 对齐 Inpaint-Anything 默认）
    :return: (mask uint8 (h, w), 实际光栅化的实例数)
    """
    mask = np.zeros((height, width), np.uint8)
    used = 0
    targets = set(target_class_ids) if target_class_ids is not None else None

    for index, ann in enumerate(annotations or []):
        if not isinstance(ann, dict):
            logger.warning(f"[NegativeSample] 跳过非法标注项（不是 dict）: index={index}")
            continue
        class_id = ann.get("class_id")
        if targets is not None and class_id not in targets:
            continue
        pixels = _polygon_to_pixels(ann.get("points") or [], width, height)
        if pixels is None:
            logger.warning(
                f"[NegativeSample] 跳过退化多边形: index={index}, class_id={class_id}, "
                f"点数不足或格式非法"
            )
            continue
        cv2.fillPoly(mask, [np.array(pixels, dtype=np.int32)], 255)
        used += 1

    if used > 0 and dilate_kernel_size > 1:
        kernel = np.ones((dilate_kernel_size, dilate_kernel_size), np.uint8)
        mask = cv2.dilate(mask, kernel)

    return mask, used


def has_target_class(
    annotations: Optional[List[Dict[str, Any]]], target_class_ids: Sequence[int]
) -> bool:
    """该图的标注里是否包含任一目标类别（用于批量时跳过无关图片）。"""
    targets = set(target_class_ids)
    for ann in annotations or []:
        if isinstance(ann, dict) and ann.get("class_id") in targets and ann.get("points"):
            return True
    return False
