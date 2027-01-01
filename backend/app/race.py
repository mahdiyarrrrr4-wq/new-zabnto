"""Live speed race: players answer the same question at the same moment.

The first correct answer takes the point and closes the question. Answers are never
sent to players while a question is open. The clock is passed in, so the timing
rules can be tested exactly. Rooms live in memory and expire after three hours.
"""

from __future__ import annotations

import secrets
import string
import threading
import time
from dataclasses import dataclass, field

QUESTION_SECONDS = 12.0  # time for one question
GAP_SECONDS = 1.7  # pause after a question closes
LEAD_SECONDS = 4.0  # countdown before the first question
ROOM_TTL_SECONDS = 3 * 3600
MAX_PLAYERS = 8

_ALPHABET = string.ascii_uppercase.replace("O", "").replace("I", "") + "23456789"


class RaceError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


@dataclass
class Player:
    id: str
    name: str
    avatar: str
    score: int = 0
    wrong: set[int] = field(default_factory=set)


@dataclass
class Question:
    prompt: str
    options: list[str]
    answer: int  # index into options; never sent while open


@dataclass
class Room:
    code: str
    host: str
    questions: list[Question]
    players: dict[str, Player] = field(default_factory=dict)
    status: str = "waiting"  # waiting | running | ended
    index: int = 0
    phase: str = "open"  # open | gap (current question closed, waiting for the next)
    opens_at: float = 0.0
    closes_at: float = 0.0
    gap_until: float = 0.0
    winners: dict[int, str | None] = field(default_factory=dict)
    created: float = 0.0


class RaceStore:
    def __init__(self, now=time.time):
        self._rooms: dict[str, Room] = {}
        self._lock = threading.Lock()
        self._now = now

    def _new_code(self) -> str:
        while True:
            code = "".join(secrets.choice(_ALPHABET) for _ in range(6))
            if code not in self._rooms:
                return code

    def _expire(self, now: float) -> None:
        for code in [c for c, r in self._rooms.items() if now - r.created > ROOM_TTL_SECONDS]:
            del self._rooms[code]

    def create(self, host: Player, questions: list[Question]) -> Room:
        if not questions:
            raise RaceError("no_questions")
        with self._lock:
            now = self._now()
            self._expire(now)
            room = Room(code=self._new_code(), host=host.id, questions=questions, created=now)
            room.players[host.id] = host
            self._rooms[room.code] = room
            return room

    def join(self, code: str, player: Player) -> Room:
        with self._lock:
            room = self._get(code)
            if room.status != "waiting":
                raise RaceError("started")
            if player.id not in room.players and len(room.players) >= MAX_PLAYERS:
                raise RaceError("full")
            room.players.setdefault(player.id, player)
            return room

    def start(self, code: str, user_id: str) -> Room:
        with self._lock:
            room = self._get(code)
            if room.host != user_id:
                raise RaceError("forbidden")
            if room.status != "waiting":
                raise RaceError("started")
            now = self._now()
            room.status = "running"
            room.phase = "open"
            room.index = 0
            room.opens_at = now + LEAD_SECONDS
            room.closes_at = room.opens_at + QUESTION_SECONDS
            self._advance(room, now)
            return room

    def answer(self, code: str, user_id: str, index: int, choice: int) -> dict:
        with self._lock:
            room = self._get(code)
            now = self._now()
            self._advance(room, now)
            player = room.players.get(user_id)
            if player is None:
                raise RaceError("not_in_room")
            if room.status != "running":
                raise RaceError("not_running")
            if index != room.index:
                raise RaceError("wrong_question")
            if room.phase != "open" or now < room.opens_at:
                raise RaceError("closed")
            if index in player.wrong:
                # One wrong answer per question: the player is out for that question.
                raise RaceError("already_answered")
            q = room.questions[index]
            if not (0 <= choice < len(q.options)):
                raise RaceError("bad_choice")
            if choice == q.answer:
                room.winners[index] = user_id
                player.score += 1
                self._close(room, now)
                self._advance(room, now)
                return {"correct": True}
            player.wrong.add(index)
            return {"correct": False}

    def state(self, code: str, user_id: str) -> dict:
        with self._lock:
            room = self._get(code)
            now = self._now()
            self._advance(room, now)
            if user_id not in room.players:
                raise RaceError("not_in_room")
            return self._view(room, user_id, now)

    # ---- internals ----

    def _get(self, code: str) -> Room:
        room = self._rooms.get(code.upper())
        if room is None:
            raise RaceError("no_room")
        return room

    def _close(self, room: Room, now: float) -> None:
        room.phase = "gap"
        room.gap_until = now + GAP_SECONDS
        room.winners.setdefault(room.index, None)

    def _advance(self, room: Room, now: float) -> None:
        """Moves the race forward to `now`: closes timed-out questions, opens the next."""
        while room.status == "running":
            if room.phase == "open" and now >= room.closes_at:
                self._close(room, room.closes_at)
                continue
            if room.phase == "gap" and now >= room.gap_until:
                room.index += 1
                if room.index >= len(room.questions):
                    room.status = "ended"
                    return
                room.phase = "open"
                room.opens_at = room.gap_until
                room.closes_at = room.opens_at + QUESTION_SECONDS
                continue
            return

    def _view(self, room: Room, user_id: str, now: float) -> dict:
        reveal = room.status == "ended" or room.phase == "gap"
        current = None
        if room.status != "waiting" and room.index < len(room.questions):
            q = room.questions[room.index]
            current = {
                "index": room.index,
                "prompt": q.prompt,
                "options": q.options,
                "phase": room.phase,
                "seconds_left": max(0.0, round((room.closes_at if room.phase == "open" else room.gap_until) - now, 2)),
                "starts_in": max(0.0, round(room.opens_at - now, 2)) if room.phase == "open" else 0.0,
                "answer": q.answer if reveal else None,
            }
        return {
            "code": room.code,
            "status": room.status,
            "is_host": room.host == user_id,
            "total": len(room.questions),
            "current": current,
            "players": sorted(
                [{"id": p.id, "name": p.name, "avatar": p.avatar, "score": p.score} for p in room.players.values()],
                key=lambda p: -p["score"],
            ),
            "winner": room.winners.get(room.index) if reveal else None,
        }
