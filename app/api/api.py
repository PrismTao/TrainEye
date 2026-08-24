from fastapi import APIRouter, Depends

from app.api.deps import get_current_active_user, get_current_admin_user
from app.api.endpoints import auth, datasets, models, training, detection, opencv, video, tracking, streaming, annotation, settings, tools, sync_detection, monitoring, comparison, sam3, audit, algorithms, counting, negative_sample

api_router = APIRouter()

# 认证路由（无需认证）
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])

# 功能模块路由（全部需要认证）
api_router.include_router(sam3.router, prefix="/sam3", tags=["sam3"], dependencies=[Depends(get_current_active_user)])
api_router.include_router(datasets.router, prefix="/datasets", tags=["datasets"], dependencies=[Depends(get_current_active_user)])
api_router.include_router(models.router, prefix="/models", tags=["models"], dependencies=[Depends(get_current_active_user)])
api_router.include_router(training.router, prefix="/training", tags=["training"], dependencies=[Depends(get_current_active_user)])
api_router.include_router(detection.router, prefix="/detection", tags=["detection"], dependencies=[Depends(get_current_active_user)])
api_router.include_router(sync_detection.router, prefix="/sync-detection", tags=["sync-detection"], dependencies=[Depends(get_current_active_user)])
api_router.include_router(opencv.router, prefix="/opencv", tags=["opencv"], dependencies=[Depends(get_current_active_user)])
api_router.include_router(video.router, prefix="/video", tags=["video"], dependencies=[Depends(get_current_active_user)])
api_router.include_router(tracking.router, prefix="/tracking", tags=["tracking"], dependencies=[Depends(get_current_active_user)])
api_router.include_router(streaming.router, prefix="/streaming", tags=["streaming"], dependencies=[Depends(get_current_active_user)])
api_router.include_router(annotation.router, prefix="/annotation", tags=["annotation"], dependencies=[Depends(get_current_active_user)])
api_router.include_router(settings.router, prefix="/settings", tags=["settings"], dependencies=[Depends(get_current_active_user)])
api_router.include_router(tools.router, prefix="/tools", tags=["tools"], dependencies=[Depends(get_current_active_user)])
api_router.include_router(monitoring.router, prefix="/monitoring", tags=["monitoring"], dependencies=[Depends(get_current_active_user)])
api_router.include_router(comparison.router, prefix="/comparison", tags=["comparison"], dependencies=[Depends(get_current_active_user)])
api_router.include_router(audit.router, prefix="/audit-logs", tags=["audit-logs"], dependencies=[Depends(get_current_admin_user)])
api_router.include_router(algorithms.router, prefix="/algorithms", tags=["algorithms"], dependencies=[Depends(get_current_active_user)])
api_router.include_router(counting.router, prefix="/counting", tags=["counting"], dependencies=[Depends(get_current_active_user)])
api_router.include_router(negative_sample.router, prefix="/negative-sample", tags=["negative-sample"], dependencies=[Depends(get_current_active_user)])
