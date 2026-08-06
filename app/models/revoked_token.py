from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime

from app.db.session import Base

class RevokedToken(Base):
    __tablename__ = "revoked_tokens"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    jti = Column(String(255), nullable=False, unique=True, index=True)
    username = Column(String(50), nullable=True)
    expires_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
