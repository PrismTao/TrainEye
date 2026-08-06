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

@router.get("/stream-detect/{stream_id}/{model_id}")
async def stream_detect(
    stream_id: str,
    model_id: str,
    conf_thres: float = 0.25,
    iou_thres: float = 0.45,
    db: Session = Depends(get_db),
):
    from app.crud import model as model_crud
    from fastapi.responses import StreamingResponse

    db_model = model_crud.get(db, id=model_id)
    if not db_model:
        raise HTTPException(status_code=404, detail="Model not found")

    from app.services.stream_service import stream_service
    if stream_service.get_stream_info(stream_id) is None:
        raise HTTPException(status_code=404, detail=f"Stream {stream_id} not found")

    model_path = str(db_model.path)
    task_type = db_model.task or "detect"

    def generate():
        import cv2
        import json
        import torch
        import time
        import base64
        from app.services.model_cache import model_cache

        device = "cuda" if torch.cuda.is_available() else "cpu"
        yolo_model = model_cache.get_model(model_path)

        while True:
            frame = stream_service.get_frame(stream_id)
            if frame is None:
                yield f"data: {json.dumps({'error': 'stream ended'})}\n\n"
                break

            try:
                start_time = time.time()
                results = yolo_model(
                    frame,
                    conf=conf_thres,
                    iou=iou_thres,
                    device=device,
                    verbose=False,
                )
                inference_time = round((time.time() - start_time) * 1000, 1)

                result = results[0]
                detections = []
                for box in result.boxes:
                    det = {
                        "class_id": int(box.cls.item()),
                        "class_name": result.names[int(box.cls.item())],
                        "confidence": float(box.conf.item()),
                        "bbox": [round(x, 2) for x in box.xyxy.tolist()[0]],
                    }
                    detections.append(det)

                vis_frame = result.plot()
                _, buffer = cv2.imencode('.jpg', vis_frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
                image_base64 = base64.b64encode(buffer.tobytes()).decode()

                result_data = {
                    "detections": detections,
                    "count": len(detections),
                    "inference_time_ms": inference_time,
                    "image": image_base64,
                }
                yield f"data: {json.dumps(result_data)}\n\n"

            except Exception as e:
                yield f"data: {json.dumps({'error': str(e)})}\n\n"
                break

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )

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
