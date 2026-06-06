from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy.orm import Session
from app.database import engine, Base, SessionLocal
from app.routers import auth, videos, analytics
from app.models.models import User
from app.services.sync_job import sync_user
from app.config import settings
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# create all tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="TikTok Analytics", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/auth")
app.include_router(videos.router, prefix="/videos")
app.include_router(analytics.router, prefix="/analytics")


# daily sync scheduler
scheduler = AsyncIOScheduler()

async def daily_sync_all_users():
    db: Session = SessionLocal()
    try:
        users = db.query(User).filter(User.tiktok_access_token.isnot(None)).all()
        logger.info(f"Running daily sync for {len(users)} users")
        for user in users:
            await sync_user(user, db)
    finally:
        db.close()


@app.on_event("startup")
async def startup():
    scheduler.add_job(daily_sync_all_users, "cron", hour=6, minute=0)
    scheduler.start()
    logger.info("Scheduler started — daily sync at 6am")


@app.on_event("shutdown")
async def shutdown():
    scheduler.shutdown()


@app.get("/health")
async def health():
    return {"status": "ok"}
