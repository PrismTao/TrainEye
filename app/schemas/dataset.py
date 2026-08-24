from datetime import datetime
from typing import List, Optional
from uuid import UUID
from pydantic import BaseModel

class DatasetBase(BaseModel):
    name: str
    description: Optional[str] = None

class DatasetCreate(DatasetBase):
    path: str
    classes: List[str]
    image_count: int = 0
    task: str = "detect"

class DatasetUpdate(DatasetBase):
    name: Optional[str] = None

class DatasetInDBBase(DatasetBase):
    id: UUID
    path: str
    classes: List[str]
    image_count: int
    train_count: Optional[int] = None
    val_count: Optional[int] = None
    test_count: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    status: str
    task: str = "detect"
    # 负样本素材集标识：前端据此隐藏「分割数据集」「掺入负样本」入口
    is_negative: Optional[bool] = False
    # 外部数据集（引用式导入，目录不由平台管理）
    is_external: Optional[bool] = False

    class Config:
        from_attributes = True

class Dataset(DatasetInDBBase):
    pass

class DatasetInDB(DatasetInDBBase):
    pass
