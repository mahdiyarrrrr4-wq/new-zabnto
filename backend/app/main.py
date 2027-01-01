from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routers import admin, content, me, progress, race, tts, wallet


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="ZabanTo API", version="0.2.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "PUT", "POST", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.get("/api/health")
    async def health():
        return {"ok": True}

    for module in (me, content, progress, wallet, race, tts, admin):
        app.include_router(module.router)
    return app


app = create_app()
