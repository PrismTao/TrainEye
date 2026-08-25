import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, DateTime, JSON, Text, Boolean, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.db.session import Base
from app.db.types import RelPathType

class Dataset(Base):
    __tablename__ = "datasets"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False, index=True)
    description = Column(Text, nullable=True)
    # 相对 output 根的路径（入库存相对，读出为绝对）——见 app/db/types.py
    path = Column(RelPathType, nullable=False)
    classes = Column(JSON, nullable=False)
    image_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    status = Column(String, default="processing")  # processing, available, error
    is_external = Column(Boolean, default=False)  # 是否为外部数据集
    task = Column(String, default="detect")  # 任务类型: detect, segment, pose, classify, obb
    train_count = Column(Integer, default=0)  # 训练集图像数量
    val_count = Column(Integer, default=0)    # 验证集图像数量
    test_count = Column(Integer, default=0)   # 测试集图像数量
    # 负样本素材集标识：标签全为空文件，只能被掺入正样本集，不能自身被分割或被掺入
    is_negative = Column(Boolean, default=False)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # 关联关系
    annotation_projects = relationship("AnnotationProject", back_populates="dataset")
    owner = relationship("User")
