import httpx
from datetime import datetime, timedelta
from app.config import settings
import logging

logger = logging.getLogger(__name__)

TIKTOK_AUTH_URL = "https://www.tiktok.com/v2/auth/authorize/"
TIKTOK_TOKEN_URL = "https://open.tiktokapis.com/v2/oauth/token/"
TIKTOK_VIDEO_LIST_URL = "https://open.tiktokapis.com/v2/video/list/"
TIKTOK_VIDEO_QUERY_URL = "https://open.tiktokapis.com/v2/video/query/"
TIKTOK_USER_INFO_URL = "https://open.tiktokapis.com/v2/user/info/"


def get_auth_url(state: str) -> str:
    params = {
        "client_key": settings.tiktok_client_id,
        "scope": "user.info.basic,video.list",
        "response_type": "code",
        "redirect_uri": settings.tiktok_redirect_uri,
        "state": state,
    }
    query = "&".join(f"{k}={v}" for k, v in params.items())
    return f"{TIKTOK_AUTH_URL}?{query}"


async def exchange_code_for_token(code: str) -> dict:
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            TIKTOK_TOKEN_URL,
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "Cache-Control": "no-cache",
            },
            data={
                "client_key": settings.tiktok_client_id,
                "client_secret": settings.tiktok_client_secret,
                "code": code,
                "grant_type": "authorization_code",
                "redirect_uri": settings.tiktok_redirect_uri,
            },
        )
        data = resp.json()

        # TikTok wraps tokens inside a "data" key in sandbox
        if "data" in data and "access_token" in data["data"]:
            return data["data"]

        # production format - tokens at top level
        if "access_token" in data:
            return data

        # error case - return full response for debugging
        return data


async def refresh_access_token(refresh_token: str) -> dict:
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            TIKTOK_TOKEN_URL,
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "Cache-Control": "no-cache",
            },
            data={
                "client_key": settings.tiktok_client_id,
                "client_secret": settings.tiktok_client_secret,
                "grant_type": "refresh_token",
                "refresh_token": refresh_token,
            },
        )
        data = resp.json()
        if "data" in data and "access_token" in data["data"]:
            return data["data"]
        return data


async def get_user_info(access_token: str) -> dict:
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            TIKTOK_USER_INFO_URL,
            headers={"Authorization": f"Bearer {access_token}"},
            params={"fields": "open_id,display_name,avatar_url"},
        )
        return resp.json()


async def fetch_video_list(access_token: str) -> list:
    videos = []
    cursor = None

    async with httpx.AsyncClient() as client:
        while True:
            body = {"max_count": 20}
            if cursor:
                body["cursor"] = cursor

            resp = await client.post(
                TIKTOK_VIDEO_LIST_URL,
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "application/json",
                },
                params={
                    "fields": "id,title,duration,create_time,share_url",
                },
                json=body,
            )

            logger.info(f"Video list response status: {resp.status_code}")
            data = resp.json()
            logger.info(f"Video list response keys: {list(data.keys())}")

            if "data" in data:
                logger.info(f"Video list data keys: {list(data['data'].keys()) if isinstance(data['data'], dict) else 'not a dict'}")

            if "data" not in data or "videos" not in data.get("data", {}):
                logger.error(f"Video list failed: {data}")
                break

            videos.extend(data["data"]["videos"])
            logger.info(f"Fetched {len(data['data']['videos'])} videos, total: {len(videos)}")

            if not data["data"].get("has_more", False):
                break
            cursor = data["data"].get("cursor")

    return videos


async def fetch_video_metrics(access_token: str, video_ids: list) -> list:
    results = []
    chunk_size = 20

    async with httpx.AsyncClient() as client:
        for i in range(0, len(video_ids), chunk_size):
            chunk = video_ids[i:i + chunk_size]
            resp = await client.post(
                TIKTOK_VIDEO_QUERY_URL,
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "application/json",
                },
                params={
                    "fields": "id,view_count,like_count,comment_count,share_count,duration,title",
                },
                json={
                    "filters": {"video_ids": chunk},
                },
            )
            data = resp.json()
            logger.info(f"Video query status: {resp.status_code}, keys: {list(data.keys())}")
            if "data" in data and "videos" in data.get("data", {}):
                results.extend(data["data"]["videos"])
                logger.info(f"Got metrics for {len(data['data']['videos'])} videos")
            else:
                logger.error(f"Video query failed: {data}")

    return results

    return results