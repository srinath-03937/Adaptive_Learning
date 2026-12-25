"""YouTube Data API v3 resource discovery with caching and safe demo database fallback."""

import logging
import re
from typing import Dict, List, Optional, Tuple

import httpx
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.resource import Resource, ResourceInteraction
from app.models.user import User
from app.schemas.resource import ResourceInteractionRequest

logger = logging.getLogger(__name__)

# Simple in-memory TTL cache to respect YouTube API quotas
_SEARCH_CACHE: Dict[str, List[Dict]] = {}


def _parse_iso_duration(duration: str) -> Optional[int]:
    if not duration:
        return None
    match = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", duration)
    if not match:
        return None
    h, m, s = (int(x) if x else 0 for x in match.groups())
    return h * 3600 + m * 60 + s


def search_resources(
    db: Session,
    query: str = "",
    course_id: Optional[str] = None,
    topic_id: Optional[str] = None,
    language: Optional[str] = None,
    difficulty: Optional[str] = None,
    max_duration_minutes: Optional[int] = None,
    max_results: int = 12,
) -> Tuple[List[Resource], str, Optional[str]]:
    settings = get_settings()

    if settings.youtube_configured and query.strip():
        cache_key = f"{query.lower()}|{language or ''}|{max_results}"
        try:
            items = _SEARCH_CACHE.get(cache_key)
            if items is None:
                items = _fetch_youtube_api(query, language, max_results, settings.YOUTUBE_API_KEY)
                _SEARCH_CACHE[cache_key] = items
            resources = _upsert_youtube_resources(db, items, course_id, topic_id, language, difficulty)
            return resources, "youtube_api", None
        except Exception as exc:
            logger.warning("YouTube Data API request failed (%s); falling back to stored catalog.", exc)
            notice = "YouTube API request failed temporarily. Showing cached/demo educational resources."
    elif not settings.youtube_configured:
        notice = "YOUTUBE_API_KEY is not configured. Showing clearly labeled demo educational resources."
    else:
        notice = None

    q = db.query(Resource)
    if course_id:
        q = q.filter(Resource.course_id == course_id)
    if topic_id:
        q = q.filter(Resource.topic_id == topic_id)
    if language:
        q = q.filter(Resource.language == language)
    if difficulty:
        q = q.filter(Resource.difficulty == difficulty)
    if max_duration_minutes:
        q = q.filter((Resource.duration_seconds.is_(None)) | (Resource.duration_seconds <= max_duration_minutes * 60))
    if query.strip():
        pattern = f"%{query.strip()}%"
        q = q.filter(
            Resource.title.ilike(pattern) | Resource.description.ilike(pattern) | Resource.channel_name.ilike(pattern)
        )

    results = q.limit(max_results).all()
    mode = "database_demo_fallback"
    return results, mode, notice


def _fetch_youtube_api(query: str, language: Optional[str], max_results: int, api_key: str) -> List[Dict]:
    search_q = f"{query} {'Telugu' if language == 'Telugu' else ''} lecture tutorial".strip()
    params = {
        "part": "snippet",
        "q": search_q,
        "type": "video",
        "maxResults": min(max_results, 20),
        "relevanceLanguage": "te" if language == "Telugu" else "en",
        "safeSearch": "strict",
        "key": api_key,
    }
    with httpx.Client(timeout=10.0) as client:
        resp = client.get("https://www.googleapis.com/youtube/v3/search", params=params)
        resp.raise_for_status()
        data = resp.json()

        raw_items = data.get("items", [])
        video_ids = [i["id"]["videoId"] for i in raw_items if i.get("id", {}).get("videoId")]
        durations: Dict[str, Optional[int]] = {}
        if video_ids:
            v_resp = client.get(
                "https://www.googleapis.com/youtube/v3/videos",
                params={"part": "contentDetails", "id": ",".join(video_ids), "key": api_key},
            )
            if v_resp.status_code == 200:
                for vi in v_resp.json().get("items", []):
                    durations[vi["id"]] = _parse_iso_duration(vi.get("contentDetails", {}).get("duration", ""))

        results: List[Dict] = []
        for item in raw_items:
            vid = item.get("id", {}).get("videoId")
            if not vid:
                continue
            sn = item.get("snippet", {})
            thumbs = sn.get("thumbnails", {})
            thumb_url = (thumbs.get("high") or thumbs.get("medium") or thumbs.get("default") or {}).get("url")
            results.append(
                {
                    "external_id": f"yt-{vid}",
                    "title": sn.get("title", "YouTube Lecture"),
                    "channel_name": sn.get("channelTitle", ""),
                    "description": sn.get("description", ""),
                    "url": f"https://www.youtube.com/watch?v={vid}",
                    "thumbnail_url": thumb_url,
                    "duration_seconds": durations.get(vid),
                }
            )
        return results


def _upsert_youtube_resources(
    db: Session,
    items: List[Dict],
    course_id: Optional[str],
    topic_id: Optional[str],
    language: Optional[str],
    difficulty: Optional[str],
) -> List[Resource]:
    out: List[Resource] = []
    for item in items:
        existing = db.query(Resource).filter(Resource.external_id == item["external_id"]).first()
        if existing:
            out.append(existing)
            continue
        res = Resource(
            course_id=course_id,
            topic_id=topic_id,
            external_id=item["external_id"],
            source="youtube",
            resource_type="video",
            title=item["title"][:300],
            channel_name=item.get("channel_name", "")[:200],
            description=item.get("description", ""),
            url=item["url"],
            thumbnail_url=item.get("thumbnail_url"),
            language=language or "English",
            difficulty=difficulty or "Beginner",
            duration_seconds=item.get("duration_seconds"),
            tags=["youtube", (language or "english").lower()],
            is_demo_data=False,
        )
        db.add(res)
        db.flush()
        out.append(res)
    db.commit()
    return out


def record_resource_interaction(
    db: Session, user: User, payload: ResourceInteractionRequest
) -> ResourceInteraction:
    interaction = ResourceInteraction(
        user_id=user.id,
        resource_id=payload.resource_id,
        topic_id=payload.topic_id,
        interaction_type=payload.interaction_type,
        watch_progress_pct=payload.watch_progress_pct,
        watch_seconds=payload.watch_seconds,
        completed=payload.completed or payload.interaction_type == "completed" or payload.watch_progress_pct >= 90.0,
        saved=payload.saved or payload.interaction_type == "saved",
        feedback_rating=payload.feedback_rating,
        feedback_comment=payload.feedback_comment,
    )
    db.add(interaction)
    db.commit()
    db.refresh(interaction)
    return interaction
