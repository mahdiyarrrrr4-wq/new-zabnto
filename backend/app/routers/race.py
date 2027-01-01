"""Live speed race endpoints. Questions come from the vocabulary of real lessons."""

import random

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.deps import CurrentUser, current_user
from app.pb import PocketBase, get_pb, lit
from app.race import Player, Question, RaceError, RaceStore

router = APIRouter(prefix="/api/race", tags=["race"])

_store = RaceStore()


def get_store() -> RaceStore:
    return _store


class NewRace(BaseModel):
    language: str = Field(pattern="^(de|en|tr|fr|es|ru|ar)$")
    level: str | None = Field(default=None, pattern="^(A1|A2|B1|B2|C1|C2)$")
    questions: int = Field(default=10, ge=3, le=30)


class Answer(BaseModel):
    index: int = Field(ge=0)
    choice: int = Field(ge=0, le=3)


def _error(exc: RaceError) -> HTTPException:
    status = {"no_room": 404, "forbidden": 403, "not_in_room": 403, "full": 409, "started": 409}.get(exc.code, 400)
    return HTTPException(status, {"code": exc.code})


async def build_questions(pb: PocketBase, language: str, level: str | None, count: int) -> list[Question]:
    lang = await pb.first("languages", f"code = {lit(language)}")
    if lang is None:
        raise HTTPException(404, {"code": "no_language"})
    filters = [f"language = {lit(lang['id'])}"]
    if level:
        filters.append(f"level = {lit(level)}")
    lessons = await pb.list_records("lessons", filter=" && ".join(filters), sort="position")

    pairs: dict[str, str] = {}
    for les in lessons:
        for word, meaning in (les.get("body") or {}).get("w", []):
            pairs.setdefault(word, meaning)
    meanings = list(pairs.values())
    if len(pairs) < 4:
        raise HTTPException(400, {"code": "not_enough_words"})

    rng = random.SystemRandom()
    chosen = rng.sample(list(pairs.items()), min(count, len(pairs)))
    if not chosen:
        raise HTTPException(400, {"code": "not_enough_words"})
    questions: list[Question] = []
    for word, meaning in chosen:
        wrong = sorted({m for m in meanings if m != meaning})
        if len(wrong) < 3:
            continue
        options = rng.sample(wrong, 3) + [meaning]
        rng.shuffle(options)
        questions.append(Question(prompt=word, options=options, answer=options.index(meaning)))
    return questions


def _player(user: CurrentUser) -> Player:
    return Player(id=user.id, name=(user.name or "بازیکن")[:24], avatar="🙂")


@router.post("")
async def create(
    body: NewRace,
    user: CurrentUser = Depends(current_user),
    pb: PocketBase = Depends(get_pb),
    store: RaceStore = Depends(get_store),
):
    questions = await build_questions(pb, body.language, body.level, body.questions)
    try:
        room = store.create(_player(user), questions)
    except RaceError as exc:
        raise _error(exc)
    return store.state(room.code, user.id)


@router.post("/{code}/join")
async def join(code: str, user: CurrentUser = Depends(current_user), store: RaceStore = Depends(get_store)):
    try:
        store.join(code, _player(user))
        return store.state(code, user.id)
    except RaceError as exc:
        raise _error(exc)


@router.post("/{code}/start")
async def start(code: str, user: CurrentUser = Depends(current_user), store: RaceStore = Depends(get_store)):
    try:
        store.start(code, user.id)
        return store.state(code, user.id)
    except RaceError as exc:
        raise _error(exc)


@router.get("/{code}")
async def state(code: str, user: CurrentUser = Depends(current_user), store: RaceStore = Depends(get_store)):
    try:
        return store.state(code, user.id)
    except RaceError as exc:
        raise _error(exc)


@router.post("/{code}/answer")
async def answer(code: str, body: Answer, user: CurrentUser = Depends(current_user), store: RaceStore = Depends(get_store)):
    try:
        result = store.answer(code, user.id, body.index, body.choice)
    except RaceError as exc:
        raise _error(exc)
    return {**result, **store.state(code, user.id)}
