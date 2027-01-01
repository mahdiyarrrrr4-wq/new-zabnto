"""The signed-in learner's progress, daily activity and streak."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app import domain
from app.deps import CurrentUser, current_user
from app.pb import PocketBase, PocketBaseError, get_pb, lit

router = APIRouter(prefix="/api", tags=["progress"])


class LessonProgress(BaseModel):
    lesson: str = Field(min_length=15, max_length=15, description="PocketBase lesson id")
    done: bool = False
    score: int = Field(default=0, ge=0, le=100)


class Activity(BaseModel):
    points: int = Field(ge=1, le=500)


@router.get("/progress")
async def my_progress(user: CurrentUser = Depends(current_user), pb: PocketBase = Depends(get_pb)):
    items = await pb.list_records("progress", filter=f"user = {lit(user.id)}", admin=True)
    return [{"lesson": p["lesson"], "done": bool(p["done"]), "score": int(p["score"] or 0)} for p in items]


@router.put("/progress")
async def save_progress(body: LessonProgress, user: CurrentUser = Depends(current_user), pb: PocketBase = Depends(get_pb)):
    """Create or update one lesson's progress. Scores and completion only go up,
    so a retry or an old tab cannot undo a result."""
    existing = await pb.first("progress", f"user = {lit(user.id)} && lesson = {lit(body.lesson)}", admin=True)
    try:
        if existing:
            payload = {
                "done": bool(existing.get("done") or body.done),
                "score": max(int(existing.get("score") or 0), body.score),
            }
            saved = await pb.update("progress", existing["id"], payload)
        else:
            saved = await pb.create(
                "progress", {"user": user.id, "lesson": body.lesson, "done": body.done, "score": body.score}
            )
    except PocketBaseError as exc:
        raise HTTPException(exc.status if exc.status < 500 else 502, "could not save progress")
    return {"lesson": saved["lesson"], "done": bool(saved["done"]), "score": int(saved["score"] or 0)}


@router.post("/activity")
async def add_activity(body: Activity, user: CurrentUser = Depends(current_user), pb: PocketBase = Depends(get_pb)):
    """Adds points to today's activity (Tehran day). Used for the streak and daily goal."""
    day = domain.tehran_day(datetime.now(timezone.utc))
    row = await pb.first("activity", f"user = {lit(user.id)} && day = {lit(day)}", admin=True)
    if row:
        row = await pb.update("activity", row["id"], {"points": int(row["points"] or 0) + body.points})
    else:
        row = await pb.create("activity", {"user": user.id, "day": day, "points": body.points})
    return {"day": day, "points": int(row["points"])}


@router.get("/stats")
async def stats(user: CurrentUser = Depends(current_user), pb: PocketBase = Depends(get_pb)):
    now = datetime.now(timezone.utc)
    today = domain.tehran_day(now)
    rows = await pb.list_records("activity", filter=f"user = {lit(user.id)}", admin=True)
    active = {r["day"] for r in rows if int(r["points"] or 0) > 0}
    done = await pb.count("progress", f"user = {lit(user.id)} && done = true")
    today_points = next((int(r["points"]) for r in rows if r["day"] == today), 0)
    return {
        "streak": domain.streak(active, today),
        "today_points": today_points,
        "lessons_done": done,
        "active_days": len(active),
    }
