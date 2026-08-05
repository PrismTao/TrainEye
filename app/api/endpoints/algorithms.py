"""
算法注册表 API 端点 - 列出已注册算法
"""
from fastapi import APIRouter

from app.services.algorithm_registry import algorithm_registry
# 导入以下模块以触发算法注册（register 调用在模块末尾）
import app.services.tracking_service  # noqa: F401
import app.services.counting_service  # noqa: F401

router = APIRouter()


@router.get("/", tags=["algorithms"])
def list_algorithms():
    """
    列出所有已注册算法
    """
    return {"algorithms": algorithm_registry.list()}
