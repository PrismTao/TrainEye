import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, DateTime, JSON, Text, Boolean, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.db.session import Base
from app.db.types import RelPathType

class AnnotationProject(Base):
    __tablename__ = "annotation_projects"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False, index=True)
    description = Column(Text, nullable=True)
    dataset_id = Column(UUID(as_uuid=True), ForeignKey("datasets.id"), nullable=True)
    classes = Column(JSON, nullable=False)  # 类别列表
    class_keypoints = Column(JSON, nullable=True)  # 类别和关键点的映射关系
    # 相对 output 根的目录路径（入库存相对，读出为绝对）——见 app/db/types.py
    image_directory = Column(RelPathType, nullable=False)  # 图片目录路径
    project_type = Column(String, default="detection")  # detection, segmentation, obb, keypoints
    import_original_annotations = Column(Boolean, default=False)  # 是否导入原标注
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    status = Column(String, default="active")  # active, completed, archived
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    # 关联关系
    dataset = relationship("Dataset", back_populates="annotation_projects")
    owner = relationship("User")
    image_annotations = relationship("ImageAnnotation", back_populates="project", cascade="all, delete-orphan")

class ImageAnnotation(Base):
    __tablename__ = "image_annotations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("annotation_projects.id"), nullable=False)
    # 注意：此列**故意保持 String**，不要改成 RelPathType。
    # 它存的是相对所属项目 image_directory 的路径，实际数据里就是裸文件名
    # （如 "1071.png"），不含任何目录信息，因此本身就与 base_dir 无关、
    # 天然可迁移。套上 RelPathType 会把裸文件名错误地拼成绝对路径。
    image_path = Column(String, nullable=False)  # 相对于项目目录的路径（实为文件名）
    image_name = Column(String, nullable=False)  # 图片文件名
    annotations = Column(JSON, default=list)  # YOLO格式标注数据
    is_completed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 关联关系
    project = relationship("AnnotationProject", back_populates="image_annotations")