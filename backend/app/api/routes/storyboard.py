from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.models.storyboard import StoryRequest, StoryboardResponse
from app.services.storyboard_service import StoryboardService

router = APIRouter(prefix="/storyboards", tags=["storyboards"])
service = StoryboardService()


@router.post("/generate", response_model=StoryboardResponse)
def generate_storyboard(payload: StoryRequest) -> StoryboardResponse:
    try:
        return service.build(story=payload.story, style_anchor=payload.style_anchor)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Storyboard generation failed: {exc}") from exc
