# -*- coding: utf-8 -*-
"""
负样本数据集打包 —— 目录结构、classes.txt / dataset.yaml、标签写出。

格式严格对齐既有导出器 app/services/annotation_service.py::export_to_dataset，
以保证生成的数据集可以直接被训练任务选中。
"""
import logging
import os
import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

# partial 模式复用既有导出器的标签格式化器（延迟构造，避免 import 期循环依赖）
_LABEL_FORMATTER: Optional[Any] = None


def resolve_source_image(image_directory: str, image_name: str, image_path: str) -> Path:
    """定位源图文件：优先 image_directory/image_name，回退 image_directory/image_path。"""
    primary = Path(image_directory) / (image_name or "")
    if primary.exists():
        return primary
    fallback = Path(image_directory) / (image_path or "")
    if fallback.exists():
        return fallback
    raise FileNotFoundError(f"源图不存在: 已尝试 {primary} 与 {fallback}")


def _format_kept_labels(annotations: List[Dict[str, Any]]) -> List[str]:
    """复用既有导出器的 YOLO 行格式化，保证 partial 模式标签格式与平台一致。"""
    global _LABEL_FORMATTER
    if _LABEL_FORMATTER is None:
        from app.services.annotation_service import AnnotationService

        _LABEL_FORMATTER = AnnotationService()
    return _LABEL_FORMATTER._format_annotation_labels(annotations)


def write_label(
    label_file: Path,
    annotations: List[Dict[str, Any]],
    erase_mode: str,
    class_ids: List[int],
) -> None:
    """
    写 YOLO 标签文件。

    full    -> 空文件（纯负样本，YOLO 官方约定）
    partial -> 保留非目标类别的标注，坐标不变
    """
    if erase_mode == "full":
        label_file.write_text("", encoding="utf-8")
        return

    targets = set(class_ids)
    kept = [
        ann for ann in annotations or []
        if isinstance(ann, dict) and ann.get("class_id") not in targets
    ]
    lines = _format_kept_labels(kept) if kept else []
    label_file.write_text("\n".join(lines), encoding="utf-8")


def create_dataset_dirs(dataset_dir: Path) -> Tuple[Path, Path]:
    """建立 train/images 与 train/labels（目录已存在则先整体删除）。"""
    if dataset_dir.exists():
        shutil.rmtree(dataset_dir)
    images_dir = dataset_dir / "train" / "images"
    labels_dir = dataset_dir / "train" / "labels"
    os.makedirs(images_dir, exist_ok=True)
    os.makedirs(labels_dir, exist_ok=True)
    return images_dir, labels_dir


def write_dataset_meta(dataset_dir: Path, classes: List[str], erase_mode: str = "full") -> None:
    """
    写 classes.txt 与 dataset.yaml。

    full 模式产出的是纯负样本（全部标签为空文件），**不可单独用于训练**：
    验证集里没有任何 GT 框会导致 mAP 恒为 0。故 val/test 不指向 train/images，
    并在 yaml 头部写明用途，避免被误选为训练数据源。
    正确用法是按 0-10% 比例掺入正样本数据集的 train 分片
    （Ultralytics 官方建议，COCO 参考值为 1%）。
    """
    with open(dataset_dir / "classes.txt", "w", encoding="utf-8") as f:
        for cls in classes:
            f.write(f"{cls}\n")

    if erase_mode == "full":
        header = (
            "# ⚠ 负样本素材集（background images）：全部标签为空文件，不可单独训练。\n"
            "# 用途：按 0-10% 比例掺入正样本数据集的 train 分片以降低误检（FP）。\n"
            "# 参考：https://docs.ultralytics.com/yolov5/tutorials/tips-for-best-training-results/\n"
            "# 未设置 val/test —— 空标签验证集会使 mAP 恒为 0。\n"
        )
        splits = "train: train/images\n"
    else:
        header = (
            "# 负样本集（partial 模式）：目标类别已抹除，保留其余类别标注。\n"
        )
        splits = "train: train/images\nval: train/images\n"

    yaml_content = f"""{header}
path: {str(dataset_dir)}
{splits}
# 任务类型: detection, segment, classify, pose, obb
task: segmentation

nc: {len(classes)}
names: {classes}"""
    with open(dataset_dir / "dataset.yaml", "w", encoding="utf-8") as f:
        f.write(yaml_content)
