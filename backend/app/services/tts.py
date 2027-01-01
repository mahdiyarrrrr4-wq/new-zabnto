"""Text to speech.

The old app used a local neural voice (sherpa-onnx). This service is the place for
that engine. Until a model directory is configured and an engine is wired in, the
API reports speech as unavailable, and the frontend hides the audio buttons.
"""

from __future__ import annotations

from pathlib import Path

from app.config import get_settings


class SpeechUnavailable(Exception):
    pass


def status() -> dict:
    model_dir = get_settings().tts_model_dir
    configured = bool(model_dir) and Path(model_dir).is_dir()
    return {"available": False, "model_installed": configured, "engine": "sherpa-onnx (not wired yet)"}


def synthesize(language: str, text: str) -> bytes:
    raise SpeechUnavailable("speech engine is not configured")
