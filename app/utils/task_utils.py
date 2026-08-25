import json
import os
from typing import Optional

from fastapi import HTTPException

from app.services.training_service import is_valid_uuid


def validate_task_id(task_id):
    """验证任务ID格式"""
    if not is_valid_uuid(task_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid task ID format. Expected a valid UUID.",
        )


def parse_task_parameters(task) -> dict:
    """解析训练任务参数"""
    if not hasattr(task, 'parameters') or task.parameters is None:
        return {}
    if isinstance(task.parameters, dict):
        return task.parameters
    if isinstance(task.parameters, str):
        try:
            parameters = json.loads(task.parameters)
            return parameters if isinstance(parameters, dict) else {}
        except json.JSONDecodeError:
            return {}
    return {}


def get_task_weights_dir(parameters) -> Optional[str]:
    """获取训练任务权重目录"""
    if isinstance(parameters, dict) and "output_dir" in parameters:
        return os.path.join(str(parameters["output_dir"]), "exp", "weights")
    return None
