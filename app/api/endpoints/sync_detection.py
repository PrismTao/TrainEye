from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services.detection_service import _run_inference
from app.crud import model
import uuid
import os
from pathlib import Path
from app.core.config import settings

router = APIRouter()

_VALID_TASKS = {"detect", "segment", "obb", "pose"}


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


@router.post("/sync-detect")
async def sync_detect(
    model_id: str = Form(...),
    files: List[UploadFile] = File(...),
    conf_thres: float = Form(0.25),
    iou_thres: float = Form(0.45),
    task: str = Form("detect"),
    classes: Optional[str] = Form(None),
    batch_size: int = Form(8),
    db: Session = Depends(get_db),
):
    if task not in _VALID_TASKS:
        raise HTTPException(
            status_code=400,
            detail=f"无效的任务类型: {task}。支持: {', '.join(sorted(_VALID_TASKS))}",
        )

    try:
        db_model = model.get(db, id=model_id)
        if not db_model:
            raise HTTPException(status_code=404, detail="Model not found")

        task_id = str(uuid.uuid4())
        temp_dir = settings.UPLOADS_DIR / f"temp_{task_id}"
        os.makedirs(temp_dir, exist_ok=True)

        temp_paths = []
        for idx, f in enumerate(files):
            ext = Path(f.filename).suffix if f.filename else ".jpg"
            path = temp_dir / f"temp_{idx}{ext}"
            with open(path, "wb") as buffer:
                content = await f.read()
                buffer.write(content)
            temp_paths.append(str(path))

        import torch
        from app.services.model_cache import model_cache

        device = "cuda" if torch.cuda.is_available() else "cpu"
        yolo_model = model_cache.get_model(str(db_model.path))

        parsed_classes = _parse_classes(classes)

        all_detections, inference_time, _ = _run_inference(
            yolo_model=yolo_model,
            image_paths=temp_paths,
            conf_thres=conf_thres,
            iou_thres=iou_thres,
            task_type=task,
            device=device,
            classes=parsed_classes,
            batch_size=batch_size,
        )

        all_results = []
        for detections in all_detections:
            all_results.extend(detections)

        for p in temp_paths:
            try:
                os.remove(p)
            except OSError:
                pass
        try:
            os.rmdir(temp_dir)
        except OSError:
            pass

        return {
            "detections": all_results,
            "count": len(all_results),
            "inference_time_ms": inference_time,
            "task_type": task,
            "image_count": len(files),
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Detection failed: {str(e)}",
        )
