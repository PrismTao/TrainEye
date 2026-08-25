import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, DateTime, JSON, ForeignKey, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.db.session import Base
from app.db.types import RelPathType

class DetectionTask(Base):
    __tablename__ = "detection_tasks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    model_id = Column(UUID(as_uuid=True), ForeignKey("models.id"), nullable=False)
    # 均为 output 根内的路径（入库存相对，读出为绝对）——见 app/db/types.py
    input_path = Column(RelPathType, nullable=True)
    output_path = Column(RelPathType, nullable=True)
    parameters = Column(JSON, nullable=False)
    status = Column(String, default="pending")  # pending, running, completed, failed
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    # Relationships
    model = relationship("Model")
    owner = relationship("User")
