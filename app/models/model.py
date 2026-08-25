import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, DateTime, Text, Integer, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.db.session import Base
from app.db.types import RelPathType

class Model(Base):
    __tablename__ = "models"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False, index=True)
    description = Column(Text, nullable=True)
    # 相对 output 根的路径（入库存相对，读出为绝对）——见 app/db/types.py
    path = Column(RelPathType, nullable=False)
    type = Column(String, nullable=False)  # yolov8n, yolov8s, yolov8m, yolov8l, yolov8x
    task = Column(String, nullable=False, default="detect")  # detect, segment, classify, pose
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    source = Column(String, default="upload")  # upload, training
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    owner = relationship("User")
