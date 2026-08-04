from typing import List, Optional
from sqlalchemy.orm import Session

from app.crud.base import CRUDBase
from app.models.dataset import Dataset
from app.schemas.dataset import DatasetCreate, DatasetUpdate

class CRUDDataset(CRUDBase[Dataset, DatasetCreate, DatasetUpdate]):
    def get_by_name(self, db: Session, *, name: str, user_id: Optional[int] = None, user_role: Optional[str] = None) -> Optional[Dataset]:
        query = db.query(Dataset).filter(Dataset.name == name)
        if user_role != "admin" and user_id is not None:
            query = query.filter(Dataset.owner_id == user_id)
        return query.first()
    
    def get_available(self, db: Session, *, skip: int = 0, limit: int = 100, user_id: Optional[int] = None, user_role: Optional[str] = None) -> List[Dataset]:
        query = db.query(Dataset).filter(Dataset.status == "available")
        if user_role != "admin" and user_id is not None:
            query = query.filter(Dataset.owner_id == user_id)
        return query.offset(skip).limit(limit).all()

dataset = CRUDDataset(Dataset)
