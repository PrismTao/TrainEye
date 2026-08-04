from typing import List, Optional
from sqlalchemy.orm import Session

from app.crud.base import CRUDBase
from app.models.detection_task import DetectionTask
from app.schemas.detection_task import DetectionTaskCreate, DetectionTaskUpdate

class CRUDDetectionTask(CRUDBase[DetectionTask, DetectionTaskCreate, DetectionTaskUpdate]):
    def get_by_model_id(self, db: Session, *, model_id: str, skip: int = 0, limit: int = 100, user_id: Optional[int] = None, user_role: Optional[str] = None) -> List[DetectionTask]:
        query = db.query(DetectionTask).filter(DetectionTask.model_id == model_id)
        if user_role != "admin" and user_id is not None:
            query = query.filter(DetectionTask.owner_id == user_id)
        return query.offset(skip).limit(limit).all()
    
    def get_by_status(self, db: Session, *, status: str, skip: int = 0, limit: int = 100, user_id: Optional[int] = None, user_role: Optional[str] = None) -> List[DetectionTask]:
        query = db.query(DetectionTask).filter(DetectionTask.status == status)
        if user_role != "admin" and user_id is not None:
            query = query.filter(DetectionTask.owner_id == user_id)
        return query.offset(skip).limit(limit).all()
    
    def get_with_model(self, db: Session, *, id: str, user_id: Optional[int] = None, user_role: Optional[str] = None) -> Optional[DetectionTask]:
        query = db.query(DetectionTask).filter(DetectionTask.id == id)
        if user_role != "admin" and user_id is not None:
            query = query.filter(DetectionTask.owner_id == user_id)
        return query.first()

detection_task = CRUDDetectionTask(DetectionTask)
