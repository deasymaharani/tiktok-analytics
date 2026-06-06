from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from app.database import get_db
from app.models.models import User, Video, VideoTag
from app.services.sync_job import sync_user

router = APIRouter(tags=["videos"])


class TagUpdate(BaseModel):
    hook_type: Optional[str] = None
    format: Optional[str] = None
    sound_type: Optional[str] = None
    cta_type: Optional[str] = None
    custom_tags: Optional[dict] = None


@router.post("/sync/{user_id}")
async def trigger_sync(user_id: str, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    user = db.query(User).filter_by(id=user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if not user.tiktok_access_token:
        raise HTTPException(status_code=400, detail="TikTok not connected")

    background_tasks.add_task(sync_user, user, db)
    return {"message": "Sync started"}


@router.get("/{user_id}")
async def list_videos(user_id: str, limit: int = 50, offset: int = 0, db: Session = Depends(get_db)):
    videos = db.query(Video).filter_by(user_id=user_id)\
        .order_by(Video.published_at.desc())\
        .offset(offset).limit(limit).all()

    result = []
    for v in videos:
        latest_metric = max(v.metrics, key=lambda m: m.metric_date) if v.metrics else None
        result.append({
            "id": v.id,
            "tiktok_video_id": v.tiktok_video_id,
            "title": v.title,
            "duration": v.duration,
            "published_at": v.published_at,
            "tags": {
                "hook_type": v.tags.hook_type if v.tags else None,
                "format": v.tags.format if v.tags else None,
                "sound_type": v.tags.sound_type if v.tags else None,
                "cta_type": v.tags.cta_type if v.tags else None,
            },
            "metrics": {
                "views": latest_metric.views if latest_metric else 0,
                "likes": latest_metric.likes if latest_metric else 0,
                "completion_rate": latest_metric.completion_rate if latest_metric else 0,
                "follows_gained": latest_metric.follows_gained if latest_metric else 0,
            } if latest_metric else None,
        })
    return result


@router.put("/{video_id}/tags")
async def update_tags(video_id: str, tags: TagUpdate, db: Session = Depends(get_db)):
    video = db.query(Video).filter_by(id=video_id).first()
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    if not video.tags:
        tag = VideoTag(video_id=video_id, **tags.dict(exclude_none=True))
        db.add(tag)
    else:
        for k, v in tags.dict(exclude_none=True).items():
            setattr(video.tags, k, v)

    db.commit()
    return {"message": "Tags updated"}
