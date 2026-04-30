"""
Database setup using SQLite + SQLAlchemy
"""

from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime

DATABASE_URL = "sqlite:///./tracking.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class DetectionLog(Base):
    __tablename__ = "detection_logs"

    id            = Column(Integer, primary_key=True, index=True)
    camera_id     = Column(String, index=True)
    object_id     = Column(Integer)          # DeepSORT unique ID
    object_class  = Column(String)           # person, car, bike, etc.
    confidence    = Column(Float)
    timestamp     = Column(DateTime, default=datetime.utcnow)
    frame_number  = Column(Integer)
    bbox_x        = Column(Float)
    bbox_y        = Column(Float)
    bbox_w        = Column(Float)
    bbox_h        = Column(Float)
    source_file   = Column(String)           # filename or "live"


class AlertLog(Base):
    __tablename__ = "alert_logs"

    id            = Column(Integer, primary_key=True, index=True)
    camera_id     = Column(String)
    alert_type    = Column(String)           # loitering, intrusion, crowd
    object_class  = Column(String)
    object_count  = Column(Integer)
    timestamp     = Column(DateTime, default=datetime.utcnow)
    email_sent    = Column(Boolean, default=False)
    sound_played  = Column(Boolean, default=False)
    message       = Column(String)


class CameraConfig(Base):
    __tablename__ = "camera_configs"

    id            = Column(Integer, primary_key=True, index=True)
    camera_id     = Column(String, unique=True, index=True)
    name          = Column(String)
    location      = Column(String)
    source        = Column(String)           # URL, device index, or "upload"
    owner_email   = Column(String)
    police_email  = Column(String)
    is_active     = Column(Boolean, default=True)
    created_at    = Column(DateTime, default=datetime.utcnow)


class ObjectCount(Base):
    __tablename__ = "object_counts"

    id            = Column(Integer, primary_key=True, index=True)
    camera_id     = Column(String, index=True)
    object_class  = Column(String)
    object_id     = Column(Integer)
    appearances   = Column(Integer, default=1)
    first_seen    = Column(DateTime, default=datetime.utcnow)
    last_seen     = Column(DateTime, default=datetime.utcnow)


def create_tables():
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
