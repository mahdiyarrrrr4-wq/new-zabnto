from typing import Literal

from fastapi import APIRouter, Depends, Query

from app.pb import PocketBase, get_pb

router = APIRouter(prefix="/api", tags=["topics"])

Lang = Literal["de", "en", "tr", "fr", "es", "ru", "ar"]
Level = Literal["A1", "A2", "B1", "B2", "C1", "C2"]

LANGUAGES = [
    {"code": "de", "name": "آلمانی"},
    {"code": "en", "name": "انگلیسی"},
    {"code": "tr", "name": "ترکی"},
    {"code": "fr", "name": "فرانسوی"},
    {"code": "es", "name": "اسپانیایی"},
    {"code": "ru", "name": "روسی"},
    {"code": "ar", "name": "عربی"},
]


@router.get("/languages")
async def languages():
    return LANGUAGES


@router.get("/topics")
async def topics(
    lang: Lang,
    level: Level | None = Query(default=None),
    pb: PocketBase = Depends(get_pb),
):
    """Public: the ordered list of lesson topics for one language."""
    filters = [f'lang = "{lang}"']
    if level:
        filters.append(f'level = "{level}"')
    items = await pb.list_records(
        "topics",
        filter=" && ".join(filters),
        sort="position,created",
    )
    return [
        {
            "id": t["id"],
            "title": t["title"],
            "level": t["level"],
            "position": t.get("position", 0),
        }
        for t in items
    ]
