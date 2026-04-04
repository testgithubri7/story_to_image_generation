from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.routes.storyboard import router as storyboard_router
from app.utils.nlp_utils import ensure_nltk_resources


@asynccontextmanager
async def lifespan(app: FastAPI):
    # NLTK downloads block the process; doing this at startup avoids freezing the first request.
    await asyncio.to_thread(ensure_nltk_resources)
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
)
# Allow both localhost and 127.0.0.1 so dev servers on either host avoid CORS "Failed to fetch".
_cors_origins = {settings.frontend_origin.strip(), "http://localhost:3000", "http://127.0.0.1:3000"}
app.add_middleware(
    CORSMiddleware,
    allow_origins=sorted(_cors_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(storyboard_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
