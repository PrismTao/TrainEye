from typing import List, Optional
from sqlalchemy.orm import Session

from app.crud.base import CRUDBase
from app.models.model import Model
from app.schemas.model import ModelCreate, ModelUpdate

class CRUDModel(CRUDBase[Model, ModelCreate, ModelUpdate]):
    def get_by_name(self, db: Session, *, name: str, user_id: Optional[int] = None, user_role: Optional[str] = None) -> Optional[Model]:
        query = db.query(Model).filter(Model.name == name)
        if user_role != "admin" and user_id is not None:
            query = query.filter(Model.owner_id == user_id)
        return query.first()
    
    def get_by_type(self, db: Session, *, type: str, skip: int = 0, limit: int = 100, user_id: Optional[int] = None, user_role: Optional[str] = None) -> List[Model]:
        query = db.query(Model).filter(Model.type == type)
        if user_role != "admin" and user_id is not None:
            query = query.filter(Model.owner_id == user_id)
        return query.offset(skip).limit(limit).all()
    
    def get_by_task(self, db: Session, *, task: str, skip: int = 0, limit: int = 100, user_id: Optional[int] = None, user_role: Optional[str] = None) -> List[Model]:
        query = db.query(Model).filter(Model.task == task)
        if user_role != "admin" and user_id is not None:
            query = query.filter(Model.owner_id == user_id)
        return query.offset(skip).limit(limit).all()

model = CRUDModel(Model)
