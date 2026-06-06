from datetime import datetime, timedelta, date
from sqlalchemy.orm import Session
from app.models.models import User, Video, VideoMetric, BaselineSnapshot
from app.services import tiktok_client
import logging

logger = logging.getLogger(__name__)


def get_duration_bucket(seconds: int) -> str:
    if seconds < 15:
        return "<15s"
    elif seconds < 30:
        return "15-30s"
    elif seconds < 60:
        return "30-60s"
    elif seconds < 90:
        return "60-90s"
    return "90s+"


async def sync_user(user: User, db: Session):
    logger.info(f"Syncing user {user.id}")

    # refresh token if needed
    if user.token_expires_at and datetime.utcnow() + timedelta(minutes=30) >= user.token_expires_at:
        try:
            tokens = await tiktok_client.refresh_access_token(user.tiktok_refresh_token)
            user.tiktok_access_token = tokens["access_token"]
            user.tiktok_refresh_token = tokens.get("refresh_token", user.tiktok_refresh_token)
            user.token_expires_at = datetime.utcnow() + timedelta(seconds=tokens.get("expires_in", 86400))
            db.commit()
        except Exception as e:
            logger.error(f"Token refresh failed for user {user.id}: {e}")
            return

    # fetch video list
    try:
        tiktok_videos = await tiktok_client.fetch_video_list(user.tiktok_access_token)
    except Exception as e:
        logger.error(f"Video list fetch failed: {e}")
        return

    # upsert videos
    for tv in tiktok_videos:
        existing = db.query(Video).filter_by(tiktok_video_id=tv["id"]).first()
        if not existing:
            video = Video(
                user_id=user.id,
                tiktok_video_id=tv["id"],
                title=tv.get("title", ""),
                duration=tv.get("duration", 0),
                published_at=datetime.fromtimestamp(tv["create_time"]) if tv.get("create_time") else None,
            )
            db.add(video)
    db.commit()

    # fetch metrics for all videos
    all_videos = db.query(Video).filter_by(user_id=user.id).all()
    video_ids = [v.tiktok_video_id for v in all_videos]

    try:
        metrics_data = await tiktok_client.fetch_video_metrics(user.tiktok_access_token, video_ids)
    except Exception as e:
        logger.error(f"Metrics fetch failed: {e}")
        return

    today = date.today()
    for m in metrics_data:
        video = db.query(Video).filter_by(tiktok_video_id=m["id"]).first()
        if not video:
            continue

        duration = video.duration or 1
        watch_time = m.get("average_time_watched", 0)
        completion_rate = min(round(watch_time / duration, 4), 1.0) if duration > 0 else 0

        existing_metric = db.query(VideoMetric).filter_by(
            video_id=video.id, metric_date=today
        ).first()

        if existing_metric:
            existing_metric.views = m.get("view_count", 0)
            existing_metric.likes = m.get("like_count", 0)
            existing_metric.comments = m.get("comment_count", 0)
            existing_metric.shares = m.get("share_count", 0)
            existing_metric.watch_time_avg_sec = watch_time
            existing_metric.completion_rate = completion_rate
            existing_metric.fetched_at = datetime.utcnow()
        else:
            metric = VideoMetric(
                video_id=video.id,
                metric_date=today,
                views=m.get("view_count", 0),
                likes=m.get("like_count", 0),
                comments=m.get("comment_count", 0),
                shares=m.get("share_count", 0),
                watch_time_avg_sec=watch_time,
                completion_rate=completion_rate,
            )
            db.add(metric)

    db.commit()
    update_baselines(user.id, db)
    logger.info(f"Sync complete for user {user.id}")


def update_baselines(user_id: str, db: Session):
    from sqlalchemy import func, text

    for window in [30, 90]:
        cutoff = date.today() - timedelta(days=window)
        for metric_name in ["completion_rate", "views", "follows_gained"]:
            result = db.execute(
                text(f"""
                    SELECT
                        AVG(vm.{metric_name}) as avg_val,
                        PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY vm.{metric_name}) as p25,
                        PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY vm.{metric_name}) as p75
                    FROM video_metrics vm
                    JOIN videos v ON v.id = vm.video_id
                    WHERE v.user_id = :user_id
                      AND vm.metric_date >= :cutoff
                """),
                {"user_id": user_id, "cutoff": cutoff}
            ).fetchone()

            if result and result[0] is not None:
                snapshot = BaselineSnapshot(
                    user_id=user_id,
                    metric_name=metric_name,
                    window_days=window,
                    avg_value=round(float(result[0]), 4),
                    p25=round(float(result[1]), 4),
                    p75=round(float(result[2]), 4),
                )
                db.add(snapshot)

    db.commit()
