from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from app.database import get_db
from app.models.models import User
from app.services import tiktok_client
import secrets
import logging

logger = logging.getLogger(__name__)

router = APIRouter(tags=["auth"])

# simple in-memory state store (fine for single-user MVP)
_states = {}


@router.get("/login")
async def login():
    state = secrets.token_urlsafe(16)
    _states[state] = True
    url = tiktok_client.get_auth_url(state)
    return {"url": url}


@router.get("/callback")
async def callback(code: str, state: str, db: Session = Depends(get_db)):
    if state not in _states:
        raise HTTPException(status_code=400, detail="Invalid state")
    del _states[state]

    # exchange code for tokens
    logger.info(f"Exchanging code for token...")
    token_data = await tiktok_client.exchange_code_for_token(code)
    logger.info(f"Token response keys: {list(token_data.keys())}")

    if "access_token" not in token_data:
        logger.error(f"Token exchange failed. Full response: {token_data}")
        raise HTTPException(status_code=400, detail=f"Token exchange failed: {token_data}")

    access_token = token_data["access_token"]
    refresh_token = token_data.get("refresh_token")
    expires_in = token_data.get("expires_in", 86400)
    open_id = token_data.get("open_id")

    logger.info(f"Got access token, open_id: {open_id}")

    # get user info
    user_info = await tiktok_client.get_user_info(access_token)
    display_name = user_info.get("data", {}).get("user", {}).get("display_name", "Creator")

    # upsert user
    user = db.query(User).filter_by(tiktok_account_id=open_id).first()
    if not user:
        user = User(tiktok_account_id=open_id, display_name=display_name)
        db.add(user)

    user.tiktok_access_token = access_token
    user.tiktok_refresh_token = refresh_token
    user.token_expires_at = datetime.utcnow() + timedelta(seconds=expires_in)
    user.display_name = display_name
    db.commit()
    db.refresh(user)

    logger.info(f"User saved: {user.id} / {user.display_name}")

    # redirect to frontend with user id
    return RedirectResponse(url=f"http://localhost:5173?user_id={user.id}")


@router.get("/me/{user_id}")
async def get_me(user_id: str, db: Session = Depends(get_db)):
    user = db.query(User).filter_by(id=user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return {
        "id": user.id,
        "display_name": user.display_name,
        "tiktok_account_id": user.tiktok_account_id,
        "connected": user.tiktok_access_token is not None,
    }
