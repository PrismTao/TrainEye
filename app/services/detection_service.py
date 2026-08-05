import os
import uuid
import re
import io
import sys
import time
import json
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple

from fastapi import UploadFile, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session

from app.core.config import settings
from app.crud import detection_task, model
from app.models.detection_task import DetectionTask
from app.schemas.detection_task import DetectionTaskCreate, DetectionTaskUpdate


def _bbox_iou(box1: List[float], box2: List[float]) -> float:
    x1 = max(box1[0], box2[0])
    y1 = max(box1[1], box2[1])
    x2 = min(box1[2], box2[2])
    y2 = min(box1[3], box2[3])
    inter = max(0, x2 - x1) * max(0, y2 - y1)
    area1 = (box1[2] - box1[0]) * (box1[3] - box1[1])
    area2 = (box2[2] - box2[0]) * (box2[3] - box2[1])
    union = area1 + area2 - inter
    return inter / union if union > 0 else 0.0


def _run_inference(
    yolo_model,
    image_path: str,
    conf_thres: float = 0.25,
    iou_thres: float = 0.45,
    task_type: str = "detect",
    device: str = "cpu",
    classes: Optional[List[int]] = None,
) -> Tuple[List[List[dict]], float, list]:
    """
    纯推理函数：执行 YOLO 推理，返回标准化检测结果和推理时间。

    Args:
        yolo_model: 已加载的 YOLO 模型
        image_path: 图片路径
        conf_thres: 置信度阈值
        iou_thres: IoU 阈值
        task_type: 任务类型 (detect/segment/obb/pose)
        device: 推理设备 (cuda/cpu)
        classes: 类别过滤，None 表示不过滤

    Returns:
        tuple: (all_detections, inference_time_ms, raw_results)
        all_detections: List[List[dict]]，每个内层 List 对应一张图片的检测结果
        raw_results: 原始 YOLO results 对象列表（用于 save() 可视化）
    """
    import numpy as np

    # 执行检测并捕获输出
    def _run_detection_with_capture():
        old_stdout, old_stderr = sys.stdout, sys.stderr
        stdout_buffer = io.StringIO()
        stderr_buffer = io.StringIO()
        try:
            sys.stdout, sys.stderr = stdout_buffer, stderr_buffer
            results = yolo_model(
                str(image_path),
                conf=conf_thres,
                iou=iou_thres,
                device=device,
                verbose=True,
                classes=classes,
            )
            stdout_str = stdout_buffer.getvalue()
            stderr_str = stderr_buffer.getvalue()
            return results, stdout_str + stderr_str
        finally:
            sys.stdout, sys.stderr = old_stdout, old_stderr

    results, output_log = _run_detection_with_capture()

    # 如果输出日志为空，使用回退方法测量时间
    if not output_log.strip():
        start_time = time.time()
        results = yolo_model(
            str(image_path),
            conf=conf_thres,
            iou=iou_thres,
            device=device,
            verbose=False,
            classes=classes,
        )
        execution_time = (time.time() - start_time) * 1000
        output_log = (
            f"image 1/1 {image_path}: 480x640 1 object, {execution_time:.1f}ms\n"
            f"Speed: 1.0ms preprocess, {execution_time:.1f}ms inference, "
            f"1.0ms postprocess per image at shape (1, 3, 480, 640)\n"
        )

    # 从输出日志中提取推理时间
    inference_time = 0.0
    inference_matches = re.findall(r"(\d+(?:\.\d+)?)ms\s+inference", output_log)
    if inference_matches:
        try:
            inference_time = float(inference_matches[-1])
        except (ValueError, IndexError):
            inference_time = 0.0
    else:
        speed_match = re.search(
            r"Speed:.*?(\d+(?:\.\d+)?)ms\s+inference", output_log
        )
        if speed_match:
            try:
                inference_time = float(speed_match.group(1))
            except (ValueError, IndexError):
                inference_time = 0.0
        else:
            speed_match2 = re.search(
                r"preprocess,\s*(\d+(?:\.\d+)?)ms\s+inference", output_log
            )
            if speed_match2:
                try:
                    inference_time = float(speed_match2.group(1))
                except (ValueError, IndexError):
                    inference_time = 0.0

    # 标准化检测结果
    all_detections: List[List[dict]] = []
    for i, result in enumerate(results):
        json_results: List[dict] = []

        if task_type == "detect":
            for box in result.boxes:
                det = {
                    "class_id": int(box.cls.item()),
                    "class_name": result.names[int(box.cls.item())],
                    "confidence": float(box.conf.item()),
                    "bbox": [round(x, 2) for x in box.xyxy.tolist()[0]],
                }
                if classes is None or det["class_id"] in classes:
                    json_results.append(det)

        elif task_type == "segment":
            for j, box in enumerate(result.boxes):
                det = {
                    "class_id": int(box.cls.item()),
                    "class_name": result.names[int(box.cls.item())],
                    "confidence": float(box.conf.item()),
                    "bbox": [round(x, 2) for x in box.xyxy.tolist()[0]],
                }
                if result.masks:
                    mask = result.masks[j].xy[0].astype(float).tolist()
                    det["mask_polygon"] = [
                        [round(x, 2), round(y, 2)] for x, y in mask
                    ]
                if classes is None or det["class_id"] in classes:
                    json_results.append(det)

        elif task_type == "obb":
            for obb in result.obb:
                obb_params = obb.xywhr.cpu().numpy().flatten().tolist()
                det = {
                    "class_id": int(obb.cls.item()),
                    "class_name": result.names[int(obb.cls.item())],
                    "confidence": float(obb.conf.item()),
                    "obb": {
                        "center": [round(obb_params[0], 2), round(obb_params[1], 2)],
                        "size": [round(obb_params[2], 2), round(obb_params[3], 2)],
                        "angle_deg": round(np.degrees(obb_params[4]), 2),
                    },
                }
                if classes is None or det["class_id"] in classes:
                    json_results.append(det)

        elif task_type == "pose":
            for j, kpt in enumerate(result.keypoints):
                if result.boxes and j < len(result.boxes):
                    box = result.boxes[j]
                else:
                    continue
                points = []
                if kpt is not None and kpt.xy.shape[1] > 0:
                    for idx, pt in enumerate(kpt.xy[0].cpu().numpy()):
                        conf_val = 0.0
                        if kpt.conf is not None and idx < kpt.conf.shape[1]:
                            conf_val = float(kpt.conf[0][idx])
                        points.append(
                            {
                                "x": round(float(pt[0]), 2),
                                "y": round(float(pt[1]), 2),
                                "confidence": round(conf_val, 2),
                            }
                        )
                det = {
                    "class_id": int(box.cls.item()),
                    "class_name": result.names[int(box.cls.item())],
                    "confidence": float(box.conf.item()),
                    "bbox": [round(x, 2) for x in box.xyxy.tolist()[0]],
                    "keypoints": points,
                    "skeleton": result.skeleton if hasattr(result, "skeleton") else [],
                }
                if classes is None or det["class_id"] in classes:
                    json_results.append(det)

        else:
            # 默认按目标检测处理
            for box in result.boxes:
                det = {
                    "class_id": int(box.cls.item()),
                    "class_name": result.names[int(box.cls.item())],
                    "confidence": float(box.conf.item()),
                    "bbox": [round(x, 2) for x in box.xyxy.tolist()[0]],
                }
                if classes is None or det["class_id"] in classes:
                    json_results.append(det)

        all_detections.append(json_results)

    return all_detections, inference_time, results


async def create_detection_task(
    db: Session,
    model_id: str,
    file: UploadFile,
    parameters: Dict[str, Any],
    classes: Optional[List[int]] = None,
    algorithms: Optional[List[str]] = None,
    algorithm_params: Optional[Dict[str, Any]] = None,
) -> DetectionTask:
    """
    Create a new detection task
    """
    # Check if model exists
    db_model = model.get(db, id=model_id)
    if not db_model:
        raise HTTPException(
            status_code=404,
            detail="Model not found",
        )

    # Validate file type - allow image and video files
    allowed_image_extensions = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".tif", ".webp"}
    allowed_video_extensions = {".mp4", ".avi", ".mov", ".mkv"}
    file_extension = Path(file.filename).suffix.lower()
    if file_extension not in allowed_image_extensions and file_extension not in allowed_video_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件类型: {file_extension}. 只允许上传图片 ({', '.join(allowed_image_extensions)}) 或视频 ({', '.join(allowed_video_extensions)}) 文件",
        )

    # Generate unique ID for the detection task
    task_id = str(uuid.uuid4())

    # Create input and output directories
    input_dir = settings.UPLOADS_DIR / task_id
    output_dir = settings.RESULTS_DIR / task_id
    os.makedirs(input_dir, exist_ok=True)
    os.makedirs(output_dir, exist_ok=True)

    # Save the uploaded file
    input_path = input_dir / f"input{file_extension}"
    with open(input_path, "wb") as buffer:
        content = await file.read()
        buffer.write(content)

    # Create detection task with all required fields
    obj_in_data = {
        "model_id": model_id,
        "parameters": parameters,
        "input_path": str(input_path),
        "output_path": str(output_dir),
        "status": "pending",
    }

    # 使用 create_with_fields 方法创建完整的记录
    db_task = detection_task.create_with_fields(db, obj_in=obj_in_data)

    # 视频文件走视频推理管线
    if file_extension in allowed_video_extensions:
        return await _create_video_detection_task(
            db, db_task, db_model, input_path, output_dir, parameters, classes, task_id,
            algorithms=algorithms, algorithm_params=algorithm_params,
        )

    # 图片推理
    try:
        from ultralytics import YOLO
        import torch

        # 自动检测设备
        device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"Detection using device: {device}")

        # 加载模型
        model_path = db_model.path
        yolo_model = YOLO(model_path)

        all_detections, inference_time, raw_results = _run_inference(
            yolo_model=yolo_model,
            image_path=str(input_path),
            conf_thres=parameters.get("conf_thres", 0.25),
            iou_thres=parameters.get("iou_thres", 0.45),
            task_type=db_model.task or "detect",
            device=device,
            classes=classes,
        )

        if algorithms:
            from app.services.algorithm_registry import algorithm_registry
            import cv2

            algo_instances = []
            for algo_name in algorithms:
                algorithm_class = algorithm_registry.get(algo_name)
                if algorithm_class is None:
                    raise HTTPException(
                        status_code=400, detail=f"未知算法: {algo_name}"
                    )
                algo_instances.append(algorithm_class())

            for i, json_results in enumerate(all_detections):
                frame = cv2.imread(str(input_path))
                for algo_instance in algo_instances:
                    algo_output = algo_instance.process(
                        frame, json_results, **(algorithm_params or {})
                    )
                    if isinstance(algo_output, list):
                        for det in json_results:
                            det_bbox = det.get("bbox")
                            if not det_bbox:
                                continue
                            for track in algo_output:
                                if not isinstance(track, dict):
                                    continue
                                track_bbox = track.get("bbox")
                                if track_bbox and _bbox_iou(det_bbox, track_bbox) > 0.3:
                                    det.update({k: v for k, v in track.items() if k not in det})
                                    break

        for i, (json_results, result) in enumerate(zip(all_detections, raw_results)):
            result_path = output_dir / f"result_{i}.jpg"
            result.save(filename=str(result_path))

            json_path = output_dir / f"result_{i}.json"
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(json_results, f, indent=2, ensure_ascii=False)

        # 更新任务状态为已完成
        db_task = detection_task.update(
            db,
            db_obj=db_task,
            obj_in={
                "status": "completed",
                "parameters": {**parameters, "inference_time_ms": inference_time},
            },
        )
    except Exception as e:
        db_task = detection_task.update(
            db,
            db_obj=db_task,
            obj_in={"status": "failed", "parameters": {**parameters, "error": str(e)}},
        )
        raise HTTPException(
            status_code=500,
            detail=f"Detection failed: {str(e)}",
        )

    return db_task


async def _create_video_detection_task(
    db: Session,
    db_task: DetectionTask,
    db_model,
    input_path: Path,
    output_dir: Path,
    parameters: Dict[str, Any],
    classes: Optional[List[int]],
    task_id: str,
    algorithms: Optional[List[str]] = None,
    algorithm_params: Optional[Dict[str, Any]] = None,
) -> DetectionTask:
    """
    视频推理：用 BackgroundTasks 后台执行，逐帧推理，聚合为单个 JSON。
    立即返回 pending 状态的 task，前端轮询状态。
    """
    import threading

    def _process_video():
        """视频推理后台线程（使用独立 DB session）"""
        from app.db.session import SessionLocal

        db_session = SessionLocal()
        try:
            import cv2
            from ultralytics import YOLO
            import torch

            device = "cuda" if torch.cuda.is_available() else "cpu"
            yolo_model = YOLO(str(db_model.path))

            # 算法管线（视频开始时创建，跨帧维护状态）
            algo_instances = []
            if algorithms:
                from app.services.algorithm_registry import algorithm_registry
                for algo_name in algorithms:
                    algorithm_class = algorithm_registry.get(algo_name)
                    if algorithm_class is None:
                        raise ValueError(f"未知算法: {algo_name}")
                    algo_instances.append(algorithm_class())

            cap = cv2.VideoCapture(str(input_path))
            if not cap.isOpened():
                raise RuntimeError(f"无法打开视频文件: {input_path}")

            fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
            frame_interval = max(1, int(fps))  # 默认每秒1帧
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

            frames_data = []
            frame_idx = 0
            saved_idx = 0

            while True:
                ret, frame = cap.read()
                if not ret:
                    break

                if frame_idx % frame_interval == 0:
                    # 保存临时帧图片
                    temp_frame_path = output_dir / f"frame_{saved_idx}.jpg"
                    cv2.imwrite(str(temp_frame_path), frame)

                    # 推理
                    all_detections, inference_time, raw_results = _run_inference(
                        yolo_model=yolo_model,
                        image_path=str(temp_frame_path),
                        conf_thres=parameters.get("conf_thres", 0.25),
                        iou_thres=parameters.get("iou_thres", 0.45),
                        task_type=db_model.task or "detect",
                        device=device,
                        classes=classes,
                    )

                    # 算法后处理管线（每帧按顺序执行，跨帧维护状态）
                    if algo_instances:
                        frame_detections = all_detections[0] if all_detections else []
                        for algo_instance in algo_instances:
                            algo_output = algo_instance.process(
                                frame, frame_detections, **(algorithm_params or {})
                            )
                            if isinstance(algo_output, list):
                                for det in frame_detections:
                                    det_bbox = det.get("bbox")
                                    if not det_bbox:
                                        continue
                                    for track in algo_output:
                                        if not isinstance(track, dict):
                                            continue
                                        track_bbox = track.get("bbox")
                                        if track_bbox and _bbox_iou(det_bbox, track_bbox) > 0.3:
                                            det.update({k: v for k, v in track.items() if k not in det})
                                            break

                    # 保存可视化帧
                    vis_path = output_dir / f"result_{saved_idx}.jpg"
                    if raw_results:
                        raw_results[0].save(filename=str(vis_path))

                    frames_data.append({
                        "frame_index": frame_idx,
                        "timestamp": round(frame_idx / fps, 2),
                        "detections": all_detections[0] if all_detections else [],
                        "count": len(all_detections[0]) if all_detections else 0,
                        "inference_time_ms": inference_time,
                    })

                    # 清理临时帧
                    try:
                        os.remove(temp_frame_path)
                    except OSError:
                        pass

                    saved_idx += 1

                frame_idx += 1

            cap.release()

            for algo_instance in algo_instances:
                algo_instance.reset()

            # 聚合结果存为单个 JSON
            video_result_path = output_dir / "video_result.json"
            with open(video_result_path, "w", encoding="utf-8") as f:
                json.dump({
                    "total_frames": total_frames,
                    "processed_frames": saved_idx,
                    "fps": round(fps, 2),
                    "frame_interval": frame_interval,
                    "frames": frames_data,
                }, f, indent=2, ensure_ascii=False)

            # 更新 DB 状态
            detection_task.update(
                db_session,
                db_obj=db_task,
                obj_in={
                    "status": "completed",
                    "parameters": {
                        **parameters,
                        "total_frames": total_frames,
                        "processed_frames": saved_idx,
                    },
                },
            )
        except Exception as e:
            detection_task.update(
                db_session,
                db_obj=db_task,
                obj_in={"status": "failed", "parameters": {**parameters, "error": str(e)}},
            )
            print(f"Video detection failed: {e}")
        finally:
            db_session.close()

    # 启动后台线程
    thread = threading.Thread(target=_process_video, daemon=True)
    thread.start()

    return db_task


def get_detection_task(db: Session, task_id: str) -> DetectionTask:
    """
    Get a detection task by ID
    """
    db_task = detection_task.get(db, id=task_id)
    if not db_task:
        raise HTTPException(
            status_code=404,
            detail="Detection task not found",
        )
    return db_task


def get_detection_tasks(db: Session, skip: int = 0, limit: int = 100) -> List[DetectionTask]:
    """
    Get all detection tasks
    """
    return detection_task.get_multi(db, skip=skip, limit=limit)


def get_detection_result(db: Session, task_id: str) -> Dict[str, Any]:
    """
    Get the detection result for a task
    """
    # 获取任务信息
    db_task = detection_task.get(db, id=task_id)
    if not db_task:
        raise HTTPException(
            status_code=404,
            detail="Detection task not found",
        )

    # 检查任务状态
    if db_task.status != "completed":
        return {
            "status": db_task.status,
            "message": f"Detection task is {db_task.status}",
            "results": None,
        }

    # 获取输出目录
    output_dir = Path(db_task.output_path)
    if not output_dir.exists():
        return {
            "status": "error",
            "message": "Output directory not found",
            "results": None,
        }

    # 检查是否有视频结果
    video_result_path = output_dir / "video_result.json"
    if video_result_path.exists():
        with open(video_result_path, "r", encoding="utf-8") as f:
            video_data = json.load(f)
        return {
            "status": "completed",
            "message": "Video detection completed successfully",
            "results": video_data,
            "input_file": str(Path(db_task.input_path).name),
            "is_video": True,
        }

    # 图片结果
    result_images = list(output_dir.glob("result_*.jpg"))
    result_jsons = list(output_dir.glob("result_*.json"))

    if not result_images or not result_jsons:
        return {
            "status": "error",
            "message": "No detection results found",
            "results": None,
        }

    # 构建结果对象
    results = []
    for i, (img_path, json_path) in enumerate(zip(sorted(result_images), sorted(result_jsons))):
        # 读取JSON结果
        try:
            with open(json_path, "r", encoding="utf-8") as f:
                detections = json.load(f)

            # 构建相对URL路径
            img_rel_path = img_path.relative_to(settings.STATIC_DIR)
            img_url = f"/static/{img_rel_path.as_posix()}"

            results.append({
                "image_url": img_url,
                "detections": detections,
                "count": len(detections),
            })
        except Exception as e:
            print(f"Error loading detection result {json_path}: {e}")

    # 获取推理时间
    inference_time_ms = 0
    if hasattr(db_task, "parameters") and db_task.parameters:
        try:
            inference_time_ms = db_task.parameters.get("inference_time_ms", 0)
        except Exception as e:
            print(f"Error getting inference time from parameters: {e}")
            inference_time_ms = 0

    return {
        "status": "completed",
        "message": "Detection completed successfully",
        "results": results,
        "input_image": str(Path(db_task.input_path).name),
        "inference_time_ms": inference_time_ms,
    }
