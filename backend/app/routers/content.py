"""Public course content: languages, units, lessons, stories, exams, podcasts."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query

from app.pb import PocketBase, PocketBaseError, get_pb, lit

router = APIRouter(prefix="/api", tags=["content"])

Lang = Literal["de", "en", "tr", "fr", "es", "ru", "ar"]
Level = Literal["A1", "A2", "B1", "B2", "C1", "C2"]


async def _language(pb: PocketBase, code: str) -> dict:
    rec = await pb.first("languages", f"code = {lit(code)}")
    if rec is None:
        raise HTTPException(404, "language not found")
    return rec


def _not_found(exc: PocketBaseError) -> HTTPException:
    return HTTPException(404 if exc.status == 404 else 502, "not found")


@router.get("/languages")
async def languages(pb: PocketBase = Depends(get_pb)):
    items = await pb.list_records("languages", sort="name")
    return [
        {"code": x["code"], "name": x["name"], "word_count": x.get("word_count", 0), "course_key": x.get("course_key", "")}
        for x in items
    ]


@router.get("/languages/{lang}/units")
async def units(lang: Lang, pb: PocketBase = Depends(get_pb)):
    language = await _language(pb, lang)
    items = await pb.list_records("units", filter=f"language = {lit(language['id'])}", sort="position")
    return [
        {"id": u["id"], "position": u["position"], "level": u["level"], "title": u["title"], "lesson_count": u["lesson_count"]}
        for u in items
    ]


@router.get("/languages/{lang}/lessons")
async def lessons(
    lang: Lang,
    level: Level | None = Query(default=None),
    pb: PocketBase = Depends(get_pb),
):
    """Lesson list without bodies. Use the detail endpoint for a lesson's content."""
    language = await _language(pb, lang)
    filters = [f"language = {lit(language['id'])}"]
    if level:
        filters.append(f"level = {lit(level)}")
    items = await pb.list_records("lessons", filter=" && ".join(filters), sort="position")
    return [
        {
            "id": x["id"],
            "position": x["position"],
            "level": x["level"],
            "title": x["title"],
            "title_fa": x.get("title_fa", ""),
            "unit": x.get("unit") or None,
            "has_body": bool(x.get("body")),
        }
        for x in items
    ]


@router.get("/languages/{lang}/lessons/{position}")
async def lesson(lang: Lang, position: int, pb: PocketBase = Depends(get_pb)):
    """One lesson with its body and practice banks.

    Banks are keyed by lesson position. A sub-lesson such as 24.1 is included with lesson 24.
    """
    language = await _language(pb, lang)
    rec = await pb.first(
        "lessons", f"language = {lit(language['id'])} && position = {position}"
    )
    if rec is None:
        raise HTTPException(404, "lesson not found")
    key = str(position)
    banks = await pb.list_records("exercise_banks", filter=f"language = {lit(language['id'])}")
    practice: dict[str, dict] = {}
    for b in banks:
        # Exact match, or a sub-lesson of this one ("24" and "24.1", but not "124").
        if b["key"] == key or b["key"].startswith(key + "."):
            practice.setdefault(b["key"], {})[b["kind"]] = b["data"]
    return {
        "id": rec["id"],
        "position": rec["position"],
        "level": rec["level"],
        "title": rec["title"],
        "title_fa": rec.get("title_fa", ""),
        "body": rec.get("body"),
        "practice": practice,
    }


@router.get("/languages/{lang}/stories")
async def stories(lang: Lang, level: Level | None = Query(default=None), pb: PocketBase = Depends(get_pb)):
    language = await _language(pb, lang)
    filters = [f"language = {lit(language['id'])}"]
    if level:
        filters.append(f"level = {lit(level)}")
    items = await pb.list_records("stories", filter=" && ".join(filters), sort="position")
    return [
        {"id": x["id"], "level": x["level"], "title": x["title"], "title_fa": x.get("title_fa", ""), "has_text": bool(x.get("sentences"))}
        for x in items
    ]


@router.get("/stories/{story_id}")
async def story(story_id: str, pb: PocketBase = Depends(get_pb)):
    try:
        x = await pb.get("stories", story_id)
    except PocketBaseError as exc:
        raise _not_found(exc)
    return {
        "id": x["id"],
        "level": x["level"],
        "title": x["title"],
        "title_fa": x.get("title_fa", ""),
        "sentences": x.get("sentences"),
    }


@router.get("/languages/{lang}/exams")
async def exams(lang: Lang, pb: PocketBase = Depends(get_pb)):
    language = await _language(pb, lang)
    items = await pb.list_records("exam_sets", filter=f"language = {lit(language['id'])}", sort="level")
    return [{"id": x["id"], "exam": x["exam"], "level": x["level"], "name": x["name"], "minutes": x["minutes"]} for x in items]


@router.get("/exams/{exam_id}")
async def exam(exam_id: str, pb: PocketBase = Depends(get_pb)):
    try:
        x = await pb.get("exam_sets", exam_id)
    except PocketBaseError as exc:
        raise _not_found(exc)
    return {"id": x["id"], "exam": x["exam"], "level": x["level"], "name": x["name"], "minutes": x["minutes"], "sections": x["sections"]}


@router.get("/languages/{lang}/podcasts")
async def podcasts(lang: Lang, pb: PocketBase = Depends(get_pb)):
    language = await _language(pb, lang)
    items = await pb.list_records("podcasts", filter=f"language = {lit(language['id'])}", sort="episode")
    return [{"id": x["id"], "episode": x["episode"], "level": x["level"], "title": x["title"], "title_fa": x.get("title_fa", "")} for x in items]


@router.get("/podcasts/{podcast_id}")
async def podcast(podcast_id: str, pb: PocketBase = Depends(get_pb)):
    try:
        x = await pb.get("podcasts", podcast_id)
    except PocketBaseError as exc:
        raise _not_found(exc)
    return {"id": x["id"], "episode": x["episode"], "level": x["level"], "title": x["title"], "title_fa": x.get("title_fa", ""), "data": x["data"]}
