from __future__ import annotations

from typing import List

from pydantic import BaseModel, Field


class StoryRequest(BaseModel):
    story: str = Field(..., min_length=20, description="Narrative paragraph with 3-5 sentences")
    style_anchor: str = Field(
        default="grounded cinematic realism with rich color contrast",
        min_length=10,
        max_length=160,
    )


class SceneResult(BaseModel):
    index: int
    caption: str
    cinematic_prompt: str
    image_url: str


class StoryboardResponse(BaseModel):
    style_anchor: str
    scenes: List[SceneResult]
