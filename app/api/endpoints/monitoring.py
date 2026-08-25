from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Dict, Any
import psutil
import time
from datetime import datetime

from app.db.session import get_db
from app.services.monitoring_service import system_monitor

router = APIRouter()

@router.get("/system-resources")
def get_system_resources():
    """获取当前系统资源使用情况"""
    try:
        return system_monitor.collect_system_resources(raise_errors=True)
    except Exception as e:
        return {"error": str(e)}

@router.get("/system-resources/history")
def get_system_resources_history(minutes: int = 60, points: int = 100):
    """获取历史系统资源使用情况（默认最近60分钟）"""
    try:
        # 从监控服务获取历史数据，指定数据点数量
        history_data = system_monitor.get_recent_data(count=points, minutes=minutes)
        
        # 如果没有历史数据，生成示例数据
        if not history_data:
            # 生成示例历史数据，控制数据点数量
            history_data = []
            current_time = time.time()
            
            # 计算采样步长
            step = max(1, minutes // points)
            
            for i in range(0, minutes, step):
                timestamp = current_time - (minutes - i) * 60
                history_data.append({
                    "timestamp": datetime.fromtimestamp(timestamp).isoformat(),
                    "cpu_percent": psutil.cpu_percent(interval=0.1),
                    "memory_percent": psutil.virtual_memory().percent,
                    "disk_percent": (psutil.disk_usage('/').used / psutil.disk_usage('/').total) * 100
                })
            
            # 确保不超过指定的数据点数量
            if len(history_data) > points:
                history_data = history_data[:points]
        
        return {
            "data": history_data,
            "period": f"Last {minutes} minutes",
            "points": len(history_data)
        }
    except Exception as e:
        return {"error": str(e)}

@router.get("/system-resources/control/status")
def get_system_monitoring_status():
    """获取系统监控服务状态"""
    try:
        return {"enabled": system_monitor.is_enabled()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/system-resources/control")
def control_system_monitoring(action: str):
    """控制系统监控服务的启用/禁用"""
    try:
        if action == "enable":
            system_monitor.enable()
            return {"message": "系统监控服务已启用"}
        elif action == "disable":
            system_monitor.disable()
            return {"message": "系统监控服务已禁用"}
        elif action == "status":
            return {"enabled": system_monitor.is_enabled()}
        else:
            raise HTTPException(status_code=400, detail="无效的操作，支持的操作: enable, disable, status")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))