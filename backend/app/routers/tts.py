"""Speech endpoint. Returns 503 until the speech engine is installed."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field

from app.deps import CurrentUser, current_user
from app.services import tts

router = APIRouter(prefix="/api/speech", tags=["speech"])


class Speak(BaseModel):
    language: Literal["de", "en", "tr", "fr", "es", "ru", "ar"]
    text: str = Field(min_length=1, max_length=400)


@router.get("/status")
async def speech_status():
    return tts.status()


@router.post("")
async def speak(body: Speak, _: CurrentUser = Depends(current_user)):
    try:
        audio = tts.synthesize(body.language, body.text)
    except tts.SpeechUnavailable:
        raise HTTPException(503, {"code": "speech_unavailable"})
    return Response(content=audio, media_type="audio/wav")
