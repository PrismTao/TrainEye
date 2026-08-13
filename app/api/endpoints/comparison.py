from typing import List, Dict, Any, Tuple
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
import asyncio
import io
from fastapi.datastructures import UploadFile as FastAPIUploadFile

from app.db.session import get_db, SessionLocal
from app.services import detection_service
from app.crud import model
from app.models.model import Model

router = APIRouter()


def _compute_iou(box_a: list, box_b: list) -> float:
    """计算两个边界框 [x1, y1, x2, y2] 的 IoU。"""
    x1 = max(box_a[0], box_b[0])
    y1 = max(box_a[1], box_b[1])
    x2 = min(box_a[2], box_b[2])
    y2 = min(box_a[3], box_b[3])

    inter_area = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    area_a = (box_a[2] - box_a[0]) * (box_a[3] - box_a[1])
    area_b = (box_b[2] - box_b[0]) * (box_b[3] - box_b[1])
    union_area = area_a + area_b - inter_area
    if union_area <= 0:
        return 0.0
    return inter_area / union_area


def _extract_detections(result_data: Dict[str, Any]) -> list:
    """从检测结果响应中提取所有检测框。"""
    detections: list = []
    for r in result_data.get("results", []):
        detections.extend(r.get("detections", []))
    return detections


def _compute_iou_overlap(detections_a: list, detections_b: list) -> float:
    """计算两组检测结果的平均最佳匹配 IoU。

    对 A 中每个检测框，在 B 中同类框里找 IoU 最大的匹配，取均值。
    """
    if not detections_a or not detections_b:
        return 0.0

    iou_values: list = []
    for det_a in detections_a:
        best_iou = 0.0
        for det_b in detections_b:
            if det_a.get("class_id") != det_b.get("class_id"):
                continue
            box_a = det_a.get("bbox")
            box_b = det_b.get("bbox")
            if not box_a or not box_b:
                continue
            iou = _compute_iou(box_a, box_b)
            if iou > best_iou:
                best_iou = iou
        iou_values.append(best_iou)

    if not iou_values:
        return 0.0
    return sum(iou_values) / len(iou_values)


async def _run_single_detection(
    model_id: str, file: UploadFile, parameters: Dict[str, Any]
) -> Tuple[Dict[str, Any], float]:
    """使用独立 Session 执行单个检测任务，返回结果数据和推理时间。

    SQLAlchemy Session 非并发安全，每个并行分支必须使用独立 Session。
    """
    db = SessionLocal()
    try:
        result = await detection_service.create_detection_task(
            db=db, model_id=model_id, files=[file], parameters=parameters
        )
        result_data = detection_service.get_detection_result(db, result.id)
        execution_time = result_data.get("inference_time_ms", 0)
        return result_data, execution_time
    finally:
        db.close()


@router.post("/compare-detection")
async def compare_detection(
    model_a_id: str = Form(...),
    model_b_id: str = Form(...),
    file: UploadFile = File(...),
    conf_thres_a: float = Form(0.25),
    iou_thres_a: float = Form(0.45),
    conf_thres_b: float = Form(0.25),
    iou_thres_b: float = Form(0.45),
    db: Session = Depends(get_db),
):
    """
    执行两个模型的对比检测。

    - 两模型任务类型必须相同，否则返回 400
    - 两模型并行执行（各自独立 DB Session，避免并发安全问题）
    - 包含时间对比和 IoU 精度对比
    """
    try:
        # 检查模型是否存在
        model_a = model.get(db, id=model_a_id)
        model_b = model.get(db, id=model_b_id)

        if not model_a:
            raise HTTPException(status_code=404, detail="模型 A 未找到")
        if not model_b:
            raise HTTPException(status_code=404, detail="模型 B 未找到")

        # 模型任务类型校验（detect/segment/obb/pose 必须一致）
        if model_a.task != model_b.task:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"模型任务类型不匹配: 模型A={model_a.task}, "
                    f"模型B={model_b.task}。两模型必须为相同任务类型。"
                ),
            )

        parameters_a = {"conf_thres": conf_thres_a, "iou_thres": iou_thres_a}
        parameters_b = {"conf_thres": conf_thres_b, "iou_thres": iou_thres_b}

        filename = file.filename or "upload"
        file_content = await file.read()

        # 为每个分支创建独立的文件对象（BytesIO 互不干扰）
        file_a = FastAPIUploadFile(
            filename=filename,
            file=io.BytesIO(file_content),
            size=len(file_content),
        )
        file_b = FastAPIUploadFile(
            filename=filename,
            file=io.BytesIO(file_content),
            size=len(file_content),
        )

        # 并行执行两个模型的检测（各自独立 Session，避免并发安全问题）
        (result_a_data, execution_time_a), (result_b_data, execution_time_b) = (
            await asyncio.gather(
                _run_single_detection(model_a_id, file_a, parameters_a),
                _run_single_detection(model_b_id, file_b, parameters_b),
            )
        )

        # 计算 IoU 重叠率
        detections_a = _extract_detections(result_a_data)
        detections_b = _extract_detections(result_b_data)
        iou_overlap = _compute_iou_overlap(detections_a, detections_b)

        return {
            "file": filename,
            "model_a": {
                "model_info": {
                    "id": model_a.id,
                    "name": model_a.name,
                    "type": model_a.type,
                    "task": model_a.task,
                },
                "result": result_a_data,
                "execution_time_ms": execution_time_a,
            },
            "model_b": {
                "model_info": {
                    "id": model_b.id,
                    "name": model_b.name,
                    "type": model_b.type,
                    "task": model_b.task,
                },
                "result": result_b_data,
                "execution_time_ms": execution_time_b,
            },
            "comparison": {
                "execution_time_a": execution_time_a,
                "execution_time_b": execution_time_b,
                "faster_model": "model_a" if execution_time_a < execution_time_b else "model_b",
                "time_difference_ms": abs(execution_time_a - execution_time_b),
                "performance_improvement_percent": (
                    (abs(execution_time_a - execution_time_b) / max(execution_time_a, execution_time_b)) * 100
                ) if max(execution_time_a, execution_time_b) > 0 else 0,
                "iou_overlap_percent": round(iou_overlap * 100, 2),
            },
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"对比检测失败: {str(e)}")
