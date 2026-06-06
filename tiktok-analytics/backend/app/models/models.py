from sqlalchemy import Column, String, Integer, Float, DateTime, Date, Boolean, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import uuid


def gen_uuid():
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=gen_uuid)
    email = Column(String, unique=True, nullable=True)
    display_name = Column(String, nullable=True)
    tiktok_account_id = Column(String, unique=True, nullable=True)
    tiktok_access_token = Column(Text, nullable=True)
    tiktok_refresh_token = Column(Text, nullable=True)
    token_expires_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, server_default=func.now())

    videos = relationship("Video", back_populates="user")
    baseline_snapshots = relationship("BaselineSnapshot", back_populates="user")


class Video(Base):
    __tablename__ = "videos"

    id = Column(String, primary_key=True, default=gen_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    tiktok_video_id = Column(String, unique=True, nullable=False)
    title = Column(String, nullable=True)
    duration = Column(Integer, nullable=True)  # seconds
    published_at = Column(DateTime, nullable=True)
    synced_at = Column(DateTime, server_default=func.now())

    user = relationship("User", back_populates="videos")
    tags = relationship("VideoTag", back_populates="video", uselist=False)
    metrics = relationship("VideoMetric", back_populates="video")


class VideoTag(Base):
    __tablename__ = "video_tags"

    id = Column(String, primary_key=True, default=gen_uuid)
    video_id = Column(String, ForeignKey("videos.id"), unique=True, nullable=False)
    hook_type = Column(String, nullable=True)       # question, how-to, story, shock, none
    format = Column(String, nullable=True)          # talking-head, voiceover, screen-record, pov, duet
    duration_bucket = Column(String, nullable=True) # <15s, 15-30s, 30-60s, 60-90s, 90s+
    cta_type = Column(String, nullable=True)        # follow, comment, share, none
    sound_type = Column(String, nullable=True)      # trending, original, random
    time_slot = Column(String, nullable=True)       # morning, afternoon, evening, night
    custom_tags = Column(JSON, nullable=True)
    tagged_at = Column(DateTime, server_default=func.now())

    video = relationship("Video", back_populates="tags")


class VideoMetric(Base):
    __tablename__ = "video_metrics"

    id = Column(String, primary_key=True, default=gen_uuid)
    video_id = Column(String, ForeignKey("videos.id"), nullable=False)
    metric_date = Column(Date, nullable=False)
    views = Column(Integer, default=0)
    likes = Column(Integer, default=0)
    comments = Column(Integer, default=0)
    shares = Column(Integer, default=0)
    profile_visits = Column(Integer, default=0)
    follows_gained = Column(Integer, default=0)
    watch_time_avg_sec = Column(Float, default=0)
    completion_rate = Column(Float, default=0)  # computed: watch_time / duration
    fetched_at = Column(DateTime, server_default=func.now())

    video = relationship("Video", back_populates="metrics")


class BaselineSnapshot(Base):
    __tablename__ = "baseline_snapshots"

    id = Column(String, primary_key=True, default=gen_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    metric_name = Column(String, nullable=False)
    window_days = Column(Integer, nullable=False)
    avg_value = Column(Float, default=0)
    p25 = Column(Float, default=0)
    p75 = Column(Float, default=0)
    snapshot_at = Column(DateTime, server_default=func.now())

    user = relationship("User", back_populates="baseline_snapshots")
