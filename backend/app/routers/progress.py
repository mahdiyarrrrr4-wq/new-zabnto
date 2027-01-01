from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.deps import CurrentUser, current_user
from app.pb import PocketBase, PocketBaseError, get_pb

router = APIRouter(prefix="/api/progress", tags=["progress"])


class TopicProgress(BaseModel):
    topic: str = Field(min_length=15, max_length=15, description="PocketBase topic id")
    done: bool
    score: int = Field(default=0, ge=0, le=100)


@router.get("")
async def my_progress(
    user: CurrentUser = Depends(current_user),
    pb: PocketBase = Depends(get_pb),
):
    """The signed-in user's progress across all topics."""
    items = await pb.list_records(
        "progress",
        filter=f'user = "{user.id}"',
        token=user.token,
    )
    return [{"topic": p["topic"], "done": p["done"], "score": p["score"]} for p in items]


@router.put("")
async def save_progress(
    body: TopicProgress,
    user: CurrentUser = Depends(current_user),
    pb: PocketBase = Depends(get_pb),
):
    """Create or update one topic's progress for the signed-in user.

    Scores only ever go up, so a retry or an old tab cannot lower a result.
    """
    existing = await pb.list_records(
        "progress",
        filter=f'user = "{user.id}" && topic = "{body.topic}"',
        admin=True,
    )
    payload = {"user": user.id, "topic": body.topic, "done": body.done, "score": body.score}
    try:
        if existing:
            record = existing[0]
            payload["score"] = max(record["score"], body.score)
            payload["done"] = bool(record["done"] or body.done)
            saved = await pb.request(
                "PATCH",
                f"/api/collections/progress/records/{record['id']}",
                admin=True,
                json=payload,
            )
        else:
            saved = await pb.request(
                "POST",
                "/api/collections/progress/records",
                admin=True,
                json=payload,
            )
    except PocketBaseError as exc:
        raise HTTPException(exc.status, "could not save progress")
    return {"topic": saved["topic"], "done": saved["done"], "score": saved["score"]}
