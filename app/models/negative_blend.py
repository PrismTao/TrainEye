# -*- coding: utf-8 -*-
"""
负样本掺入台账 —— 记录「哪些负样本文件被写进了哪个数据集」，使原地追加可撤销。

设计背景：负样本按 Ultralytics 官方建议（0-10%）掺入正样本数据集的 train 分片以降低误检。
掺入采用原地追加（省磁盘），代价是改动了目标数据集，因此必须留台账以支持撤销与追溯。

file_list 是撤销的**主依据**：逐个记录写入的相对路径，避免靠 `_neg` 后缀反推而误删用户文件。
negative_dataset_name 冗余保存，使来源负样本集被删除后仍可追溯。
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, Integer, DateTime, JSON, Text, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.db.session import Base


class NegativeBlend(Base):
    __tablename__ = "negative_blends"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    # 掺入目标（正样本数据集）
    target_dataset_id = Column(UUID(as_uuid=True), ForeignKey("datasets.id"), nullable=False, index=True)
    # 负样本来源；来源可能先于台账被删除，故允许为空并冗余存名
    negative_dataset_id = Column(UUID(as_uuid=True), ForeignKey("datasets.id"), nullable=True)
    negative_dataset_name = Column(String, nullable=False)
    # 实际掺入的图片张数（不含标签文件）
    image_count = Column(Integer, default=0)
    # 逐文件相对路径清单，形如 ["train/images/a_neg.png", "train/labels/a_neg.txt", ...]
    file_list = Column(JSON, nullable=False, default=list)
    # 同名冲突而跳过的源文件名，便于排查
    skipped_files = Column(JSON, nullable=True, default=list)
    blended_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    reverted_at = Column(DateTime, nullable=True)
    status = Column(String, default="active", index=True)  # active, reverted
    note = Column(Text, nullable=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    target_dataset = relationship("Dataset", foreign_keys=[target_dataset_id])
    negative_dataset = relationship("Dataset", foreign_keys=[negative_dataset_id])
    owner = relationship("User")
