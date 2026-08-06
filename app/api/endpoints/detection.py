from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.detection_task import DetectionTask
from app.services import detection_service

router = APIRouter()


def _parse_classes(classes_str: Optional[str]) -> Optional[List[int]]:
    if not classes_str or not classes_str.strip():
        return None
    try:
        return [int(c.strip()) for c in classes_str.split(",") if c.strip()]
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail=f"无效的类别参数: {classes_str}。请使用逗号分隔的整数，如 0,1,2",
        )


@router.post("/", response_model=DetectionTask)
async def create_detection_task(
    model_id: str = Form(...),
    files: List[UploadFile] = File(...),
    conf_thres: float = Form(0.25),
    iou_thres: float = Form(0.45),
    classes: Optional[str] = Form(None),
    algorithms: Optional[str] = Form(None),
    algorithm_params: Optional[str] = Form(None),
    batch_size: int = Form(8),
    db: Session = Depends(get_db),
):
    parameters = {
        "conf_thres": conf_thres,
        "iou_thres": iou_thres,
    }

    parsed_classes = _parse_classes(classes)

    parsed_algorithm_params = None
    if algorithm_params:
        try:
            import json as _json
            parsed_algorithm_params = _json.loads(algorithm_params)
        except (ValueError, TypeError):
            raise HTTPException(
                status_code=400,
                detail=f"无效的算法参数 JSON: {algorithm_params}",
            )

    parsed_algorithms = None
    if algorithms:
        parsed_algorithms = [a.strip() for a in algorithms.split(",") if a.strip()]

    return await detection_service.create_detection_task(
        db=db,
        model_id=model_id,
        files=files,
        parameters=parameters,
        classes=parsed_classes,
        algorithms=parsed_algorithms,
        algorithm_params=parsed_algorithm_params,
        batch_size=batch_size,
    )

@router.get("/", response_model=List[DetectionTask])
def read_detection_tasks(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """
    Retrieve detection tasks
    """
    tasks = detection_service.get_detection_tasks(db, skip=skip, limit=limit)
    return tasks

@router.get("/{task_id}", response_model=DetectionTask)
def read_detection_task(
    task_id: str,
    db: Session = Depends(get_db)
):
    """
    Get a specific detection task by id
    """
    task = detection_service.get_detection_task(db, task_id=task_id)
    return task

@router.get("/{task_id}/result")
def get_detection_result(
    task_id: str,
    db: Session = Depends(get_db)
):
    """
    Get the detection result for a task
    """
    # 直接从模块中导入函数，避免使用缓存的导入
    from app.services.detection_service import get_detection_result
    return get_detection_result(db, task_id=task_id)
