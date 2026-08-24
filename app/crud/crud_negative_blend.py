# -*- coding: utf-8 -*-
"""负样本掺入台账的数据访问层。"""
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.crud.base import CRUDBase
from app.models.negative_blend import NegativeBlend


class CRUDNegativeBlend(CRUDBase[NegativeBlend, Any, Any]):
    def get_active_by_pair(
        self, db: Session, *, target_dataset_id: Any, negative_dataset_id: Any
    ) -> Optional[NegativeBlend]:
        """幂等校验用：同一对（目标, 负样本）是否已有生效中的掺入记录。"""
        return (
            db.query(NegativeBlend)
            .filter(
                NegativeBlend.target_dataset_id == target_dataset_id,
                NegativeBlend.negative_dataset_id == negative_dataset_id,
                NegativeBlend.status == "active",
            )
            .first()
        )

    def get_by_target(
        self, db: Session, *, target_dataset_id: Any, only_active: bool = False
    ) -> List[NegativeBlend]:
        """列出某数据集的掺入台账，按时间倒序。"""
        query = db.query(NegativeBlend).filter(
            NegativeBlend.target_dataset_id == target_dataset_id
        )
        if only_active:
            query = query.filter(NegativeBlend.status == "active")
        return query.order_by(NegativeBlend.blended_at.desc()).all()

    def has_active(self, db: Session, *, target_dataset_id: Any) -> bool:
        """分割端点的警告依据：该数据集是否掺过负样本且未撤销。"""
        return (
            db.query(NegativeBlend)
            .filter(
                NegativeBlend.target_dataset_id == target_dataset_id,
                NegativeBlend.status == "active",
            )
            .count()
            > 0
        )

    def mark_reverted(
        self, db: Session, *, db_obj: NegativeBlend, note: Optional[str] = None
    ) -> NegativeBlend:
        """标记为已撤销（保留记录本身，供追溯）。"""
        from datetime import datetime, timezone

        db_obj.status = "reverted"
        db_obj.reverted_at = datetime.now(timezone.utc)
        if note:
            db_obj.note = note
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj


negative_blend = CRUDNegativeBlend(NegativeBlend)
