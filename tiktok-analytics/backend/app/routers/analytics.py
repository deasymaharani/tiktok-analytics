from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.database import get_db
from app.models.models import User, Video, VideoMetric, VideoTag, BaselineSnapshot
from datetime import date, timedelta

router = APIRouter(tags=["analytics"])


def get_user_or_404(user_id: str, db: Session):
    user = db.query(User).filter_by(id=user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.get("/{user_id}/content-dna")
async def content_dna(user_id: str, days: int = 90, db: Session = Depends(get_db)):
    get_user_or_404(user_id, db)
    cutoff = date.today() - timedelta(days=days)

    # completion rate + follows by hook type
    hook_stats = db.execute(text("""
        SELECT
            vt.hook_type,
            COUNT(DISTINCT v.id) as video_count,
            ROUND(AVG(vm.completion_rate)::numeric, 3) as avg_completion_rate,
            ROUND(AVG(vm.follows_gained)::numeric, 1) as avg_follows
        FROM videos v
        JOIN video_tags vt ON vt.video_id = v.id
        JOIN video_metrics vm ON vm.video_id = v.id
        WHERE v.user_id = :user_id
          AND vm.metric_date >= :cutoff
          AND vt.hook_type IS NOT NULL
        GROUP BY vt.hook_type
        ORDER BY avg_completion_rate DESC
    """), {"user_id": user_id, "cutoff": cutoff}).fetchall()

    # by format
    format_stats = db.execute(text("""
        SELECT
            vt.format,
            COUNT(DISTINCT v.id) as video_count,
            ROUND(AVG(vm.completion_rate)::numeric, 3) as avg_completion_rate,
            ROUND(AVG(vm.follows_gained)::numeric, 1) as avg_follows
        FROM videos v
        JOIN video_tags vt ON vt.video_id = v.id
        JOIN video_metrics vm ON vm.video_id = v.id
        WHERE v.user_id = :user_id
          AND vm.metric_date >= :cutoff
          AND vt.format IS NOT NULL
        GROUP BY vt.format
        ORDER BY avg_completion_rate DESC
    """), {"user_id": user_id, "cutoff": cutoff}).fetchall()

    # by sound type
    sound_stats = db.execute(text("""
        SELECT
            vt.sound_type,
            COUNT(DISTINCT v.id) as video_count,
            ROUND(AVG(vm.completion_rate)::numeric, 3) as avg_completion_rate,
            ROUND(AVG(vm.follows_gained)::numeric, 1) as avg_follows
        FROM videos v
        JOIN video_tags vt ON vt.video_id = v.id
        JOIN video_metrics vm ON vm.video_id = v.id
        WHERE v.user_id = :user_id
          AND vm.metric_date >= :cutoff
          AND vt.sound_type IS NOT NULL
        GROUP BY vt.sound_type
        ORDER BY avg_completion_rate DESC
    """), {"user_id": user_id, "cutoff": cutoff}).fetchall()

    # by duration bucket (computed from video duration)
    duration_stats = db.execute(text("""
        SELECT
            CASE
                WHEN v.duration < 15 THEN '<15s'
                WHEN v.duration < 30 THEN '15-30s'
                WHEN v.duration < 60 THEN '30-60s'
                WHEN v.duration < 90 THEN '60-90s'
                ELSE '90s+'
            END as duration_bucket,
            COUNT(DISTINCT v.id) as video_count,
            ROUND(AVG(vm.completion_rate)::numeric, 3) as avg_completion_rate,
            ROUND(AVG(vm.follows_gained)::numeric, 1) as avg_follows
        FROM videos v
        JOIN video_metrics vm ON vm.video_id = v.id
        WHERE v.user_id = :user_id
          AND vm.metric_date >= :cutoff
          AND v.duration IS NOT NULL
        GROUP BY duration_bucket
        ORDER BY avg_completion_rate DESC
    """), {"user_id": user_id, "cutoff": cutoff}).fetchall()

    # outlier videos (top + bottom by completion rate vs baseline)
    baseline = db.query(BaselineSnapshot).filter_by(
        user_id=user_id, metric_name="completion_rate", window_days=days
    ).order_by(BaselineSnapshot.snapshot_at.desc()).first()

    avg_cr = baseline.avg_value if baseline else 0.5

    top_videos = db.execute(text("""
        SELECT
            v.id, v.title, v.published_at, v.duration,
            vm.completion_rate, vm.follows_gained, vm.views,
            vt.hook_type, vt.format, vt.sound_type
        FROM videos v
        JOIN video_metrics vm ON vm.video_id = v.id
        LEFT JOIN video_tags vt ON vt.video_id = v.id
        WHERE v.user_id = :user_id
          AND vm.metric_date >= :cutoff
        ORDER BY vm.completion_rate DESC
        LIMIT 5
    """), {"user_id": user_id, "cutoff": cutoff}).fetchall()

    def row_to_dict(row):
        return dict(row._mapping)

    return {
        "by_hook_type": [row_to_dict(r) for r in hook_stats],
        "by_format": [row_to_dict(r) for r in format_stats],
        "by_sound_type": [row_to_dict(r) for r in sound_stats],
        "by_duration": [row_to_dict(r) for r in duration_stats],
        "top_videos": [row_to_dict(r) for r in top_videos],
        "baseline_completion_rate": avg_cr,
    }


@router.get("/{user_id}/growth-story")
async def growth_story(user_id: str, days: int = 90, db: Session = Depends(get_db)):
    get_user_or_404(user_id, db)
    cutoff = date.today() - timedelta(days=days)

    # follows gained per video, ordered by publish date
    follows_timeline = db.execute(text("""
        SELECT
            v.id,
            v.title,
            v.published_at::date as publish_date,
            vm.follows_gained,
            vm.views,
            vm.completion_rate
        FROM videos v
        JOIN video_metrics vm ON vm.video_id = v.id
        WHERE v.user_id = :user_id
          AND vm.metric_date >= :cutoff
        ORDER BY v.published_at ASC
    """), {"user_id": user_id, "cutoff": cutoff}).fetchall()

    # top follow-driving videos
    top_follow_videos = db.execute(text("""
        SELECT
            v.id, v.title, v.published_at,
            vm.follows_gained, vm.completion_rate,
            vt.hook_type, vt.format
        FROM videos v
        JOIN video_metrics vm ON vm.video_id = v.id
        LEFT JOIN video_tags vt ON vt.video_id = v.id
        WHERE v.user_id = :user_id
          AND vm.metric_date >= :cutoff
        ORDER BY vm.follows_gained DESC
        LIMIT 5
    """), {"user_id": user_id, "cutoff": cutoff}).fetchall()

    # monthly velocity
    monthly = db.execute(text("""
        SELECT
            TO_CHAR(v.published_at, 'Mon YYYY') as month,
            DATE_TRUNC('month', v.published_at) as month_start,
            SUM(vm.follows_gained) as total_follows,
            COUNT(DISTINCT v.id) as video_count
        FROM videos v
        JOIN video_metrics vm ON vm.video_id = v.id
        WHERE v.user_id = :user_id
          AND vm.metric_date >= :cutoff
        GROUP BY month, month_start
        ORDER BY month_start ASC
    """), {"user_id": user_id, "cutoff": cutoff}).fetchall()

    def row_to_dict(row):
        return dict(row._mapping)

    return {
        "follows_timeline": [row_to_dict(r) for r in follows_timeline],
        "top_follow_videos": [row_to_dict(r) for r in top_follow_videos],
        "monthly_velocity": [row_to_dict(r) for r in monthly],
    }


@router.get("/{user_id}/summary")
async def summary(user_id: str, days: int = 90, db: Session = Depends(get_db)):
    get_user_or_404(user_id, db)
    cutoff = date.today() - timedelta(days=days)

    stats = db.execute(text("""
        SELECT
            COUNT(DISTINCT v.id) as video_count,
            ROUND(AVG(vm.completion_rate)::numeric, 3) as avg_completion_rate,
            ROUND(AVG(vm.follows_gained)::numeric, 1) as avg_follows_per_video,
            SUM(vm.follows_gained) as total_follows_gained,
            SUM(vm.views) as total_views
        FROM videos v
        JOIN video_metrics vm ON vm.video_id = v.id
        WHERE v.user_id = :user_id
          AND vm.metric_date >= :cutoff
    """), {"user_id": user_id, "cutoff": cutoff}).fetchone()

    return dict(stats._mapping) if stats else {}
