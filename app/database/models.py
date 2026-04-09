from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean
from datetime import datetime
from app.database.db import Base


class ScanResult(Base):
    __tablename__ = "scan_results"

    id = Column(Integer, primary_key=True, index=True)
    url = Column(String, index=True)
    domain = Column(String, index=True)
    url_score = Column(Float)
    text_score = Column(Float)
    image_score = Column(Float)
    final_score = Column(Float)
    classification = Column(String)
    recommendation = Column(String)
    content_type = Column(String, default="auto")  # text, images, mixed, auto
    chat_id = Column(String, nullable=True)         # Telegram chat ID
    scanned_at = Column(DateTime, default=datetime.utcnow)


class DomainHistory(Base):
    __tablename__ = "domain_history"

    id = Column(Integer, primary_key=True, index=True)
    domain = Column(String, unique=True, index=True)
    first_seen = Column(DateTime, default=datetime.utcnow)
    total_scans = Column(Integer, default=1)
    high_risk_count = Column(Integer, default=0)
    medium_risk_count = Column(Integer, default=0)
    low_risk_count = Column(Integer, default=0)
    last_scanned = Column(DateTime, default=datetime.utcnow)


class UserPreference(Base):
    __tablename__ = "user_preferences"

    id = Column(Integer, primary_key=True, index=True)
    chat_id = Column(String, unique=True, index=True)
    protect_mode = Column(Boolean, default=False)
    is_admin = Column(Boolean, default=False)
    total_scans = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
