from typing import List, Optional
from sqlalchemy.orm import Session

from app.crud.base import CRUDBase
from app.models.training_task import TrainingTask
from app.schemas.training_task import TrainingTaskCreate, TrainingTaskUpdate

class CRUDTrainingTask(CRUDBase[TrainingTask, TrainingTaskCreate, TrainingTaskUpdate]):
    def get_by_dataset_id(self, db: Session, *, dataset_id: str, skip: int = 0, limit: int = 100, user_id: Optional[int] = None, user_role: Optional[str] = None) -> List[TrainingTask]:
        query = db.query(TrainingTask).filter(TrainingTask.dataset_id == dataset_id)
        if user_role != "admin" and user_id is not None:
            query = query.filter(TrainingTask.owner_id == user_id)
        return query.offset(skip).limit(limit).all()
    
    def get_by_model_id(self, db: Session, *, model_id: str, skip: int = 0, limit: int = 100, user_id: Optional[int] = None, user_role: Optional[str] = None) -> List[TrainingTask]:
        query = db.query(TrainingTask).filter(TrainingTask.model_id == model_id)
        if user_role != "admin" and user_id is not None:
            query = query.filter(TrainingTask.owner_id == user_id)
        return query.offset(skip).limit(limit).all()
    
    def get_by_status(self, db: Session, *, status: str, skip: int = 0, limit: int = 100, user_id: Optional[int] = None, user_role: Optional[str] = None) -> List[TrainingTask]:
        query = db.query(TrainingTask).filter(TrainingTask.status == status)
        if user_role != "admin" and user_id is not None:
            query = query.filter(TrainingTask.owner_id == user_id)
        return query.offset(skip).limit(limit).all()
    
    def get_with_relations(self, db: Session, *, id: str, user_id: Optional[int] = None, user_role: Optional[str] = None) -> Optional[TrainingTask]:
        query = db.query(TrainingTask).filter(TrainingTask.id == id)
        if user_role != "admin" and user_id is not None:
            query = query.filter(TrainingTask.owner_id == user_id)
        return query.first()

training_task = CRUDTrainingTask(TrainingTask)
