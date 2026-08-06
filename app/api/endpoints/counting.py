"""
计数 API 端点 - 提供越线计数与区域计数功能

- POST /api/counting/line  : 越线计数，传入两点定义线段
- POST /api/counting/zone  : 区域计数，传入多边形顶点定义区域
"""
import json
import logging
import os
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session

from app.core.config import settings
from app.crud import model
from app.db.session import get_db
from app.services.detection_service import _run_inference

logger = logging.getLogger(__name__)

router = APIRouter()


def _parse_points(raw: str, field_name: str, min_points: int) -> List[List[float]]:
    """
    解析 JSON 字符串形式的点列表，例如 "[[100,200],[500,200]]"

    Args:
        raw: 原始 JSON 字符串
        field_name: 字段名（用于报错）
        min_points: 至少需要的点数

    Returns:
        点列表 [[x, y], ...]
    """
    if not raw or not raw.strip():
        raise HTTPException(
            status_code=400,
            detail=f"缺少参数: {field_name}",
        )
    try:
        points = json.loads(raw)
    except (ValueError, TypeError) as exc:
        raise HTTPException(
            status_code=400,
            detail=f"无效的 {field_name} JSON: {raw} ({exc})",
        )
    if not isinstance(points, list) or len(points) < min_points:
        raise HTTPException(
            status_code=400,
            detail=f"{field_name} 至少需要 {min_points} 个点",
        )
    validated: List[List[float]] = []
    for i, pt in enumerate(points):
        if not isinstance(pt, (list, tuple)) or len(pt) < 2:
            raise HTTPException(
                status_code=400,
                detail=f"{field_name} 第 {i} 个点格式错误，应为 [x, y]",
            )
        try:
            validated.append([float(pt[0]), float(pt[1])])
        except (ValueError, TypeError) as exc:
            raise HTTPException(
                status_code=400,
                detail=f"{field_name} 第 {i} 个点坐标非数值: {exc}",
            )
    return validated


def _load_yolo_model(db: Session, model_id: str):
    """加载 YOLO 模型，找不到时抛 404"""
    db_model = model.get(db, id=model_id)
    if not db_model:
        raise HTTPException(status_code=404, detail="Model not found")

    import torch
    from app.services.model_cache import model_cache

    device = "cuda" if torch.cuda.is_available() else "cpu"
    yolo_model = model_cache.get_model(str(db_model.path))
    return yolo_model, device


def _save_temp_image(file: UploadFile) -> Path:
    """保存上传文件到临时目录，返回路径"""
    task_id = str(uuid.uuid4())
    temp_dir = settings.UPLOADS_DIR / f"temp_{task_id}"
    os.makedirs(temp_dir, exist_ok=True)

    file_extension = Path(file.filename).suffix if file.filename else ".jpg"
    temp_path = temp_dir / f"temp{file_extension}"
    return temp_path, temp_dir


def _cleanup(temp_path: Path, temp_dir: Path) -> None:
    try:
        if temp_path.exists():
            os.remove(temp_path)
        if temp_dir.exists():
            os.rmdir(temp_dir)
    except OSError:
        pass


def _parse_classes(classes_str: Optional[str]) -> Optional[List[int]]:
    if not classes_str or not classes_str.strip():
        return None
    try:
        return [int(c.strip()) for c in classes_str.split(",") if c.strip()]
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail=f"无效的类别参数: {classes_str}",
        )


def _run_counting(
    db: Session,
    model_id: str,
    file: UploadFile,
    conf_thres: float,
    iou_thres: float,
    counting_kwargs: Dict[str, Any],
) -> Dict[str, Any]:
    """共享推理 + 计数流程"""
    from app.services.counting_service import CountingAlgorithm

    yolo_model, device = _load_yolo_model(db, model_id)
    temp_path, temp_dir = _save_temp_image(file)

    try:
        content = file.file.read()
        with open(temp_path, "wb") as buffer:
            buffer.write(content)

        all_detections, inference_time, _ = _run_inference(
            yolo_model=yolo_model,
            image_paths=str(temp_path),
            conf_thres=conf_thres,
            iou_thres=iou_thres,
            task_type="detect",
            device=device,
            classes=counting_kwargs.get("classes"),
        )

        # 合并多张图片的检测结果（单文件上传通常只有一张）
        detections: List[Dict[str, Any]] = []
        for dets in all_detections:
            detections.extend(dets)

        # 读取帧（CountingAlgorithm.process 接口需要 frame，但当前实现不依赖像素）
        import cv2

        frame = cv2.imread(str(temp_path))

        algorithm = CountingAlgorithm()
        results = algorithm.process(frame, detections, **counting_kwargs)

        summary: Dict[str, Any] = {
            "detections": results,
            "count": len(results),
            "inference_time_ms": inference_time,
        }

        if results:
            last_result = results[-1]
            if "count_in" in last_result:
                summary["count_in"] = last_result.get("count_in", 0)
                summary["count_out"] = last_result.get("count_out", 0)
            if "current_in_zone" in last_result:
                summary["current_in_zone"] = last_result.get("current_in_zone", 0)

        return summary

    finally:
        _cleanup(temp_path, temp_dir)


@router.post("/line")
async def counting_line(
    file: UploadFile = File(...),
    line: str = Form(...),
    model_id: str = Form(...),
    conf_thres: float = Form(0.25),
    iou_thres: float = Form(0.45),
    classes: Optional[str] = Form(None),
    db: Session = Depends(get_db),
):
    """
    越线计数 - 接收图片与两点定义的线段，返回越线方向计数

    参数:
        file: 输入图片
        line: 线段两点 JSON，例如 "[[100,200],[500,200]]"
        model_id: YOLO 模型 ID
        conf_thres: 置信度阈值
        iou_thres: IoU 阈值
        classes: 可选类别过滤，逗号分隔
    """
    try:
        line_points = _parse_points(line, "line", min_points=2)
        parsed_classes = _parse_classes(classes)

        summary = _run_counting(
            db=db,
            model_id=model_id,
            file=file,
            conf_thres=conf_thres,
            iou_thres=iou_thres,
            counting_kwargs={
                "counting_line": line_points,
                "classes": parsed_classes,
            },
        )
        return {
            "mode": "line",
            "line": line_points,
            "count_in": summary.get("count_in", 0),
            "count_out": summary.get("count_out", 0),
            "detections": summary["detections"],
            "count": summary["count"],
            "inference_time_ms": summary["inference_time_ms"],
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"越线计数失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"越线计数失败: {str(e)}")


@router.post("/zone")
async def counting_zone(
    file: UploadFile = File(...),
    zone: str = Form(...),
    model_id: str = Form(...),
    conf_thres: float = Form(0.25),
    iou_thres: float = Form(0.45),
    classes: Optional[str] = Form(None),
    db: Session = Depends(get_db),
):
    """
    区域计数 - 接收图片与多边形顶点，返回当前帧区域内目标数量

    参数:
        file: 输入图片
        zone: 多边形顶点 JSON，例如 "[[100,100],[300,100],[300,300],[100,300]]"
        model_id: YOLO 模型 ID
        conf_thres: 置信度阈值
        iou_thres: IoU 阈值
        classes: 可选类别过滤，逗号分隔
    """
    try:
        zone_points = _parse_points(zone, "zone", min_points=3)
        parsed_classes = _parse_classes(classes)

        summary = _run_counting(
            db=db,
            model_id=model_id,
            file=file,
            conf_thres=conf_thres,
            iou_thres=iou_thres,
            counting_kwargs={
                "counting_zone": zone_points,
                "classes": parsed_classes,
            },
        )
        return {
            "mode": "zone",
            "zone": zone_points,
            "current_in_zone": summary.get("current_in_zone", 0),
            "detections": summary["detections"],
            "count": summary["count"],
            "inference_time_ms": summary["inference_time_ms"],
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"区域计数失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"区域计数失败: {str(e)}")
