from __future__ import annotations

from typing import List, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator

from app.core.config import settings
from app.services.scene_segmentation_service import SceneSegmentationService
from app.services.cinematic_prompt_service import CinematicPromptService
from app.services.image_generation_service import ImageGenerationService
from app.services.gemini_service import GeminiService, PromptEnhancementInput

router = APIRouter(prefix="/storyboards", tags=["storyboard"])

segmentation_service = SceneSegmentationService()
prompt_service = CinematicPromptService()
gemini_service = GeminiService()
image_generation_service = ImageGenerationService()


# ===================== REQUEST =====================
class StoryboardRequest(BaseModel):
    text: str = Field(..., min_length=20, max_length=3000)
    style_preset: Literal["Cinematic", "Cartoon", "Realistic"] = "Cinematic"
    global_style: str = Field(
        default=CinematicPromptService.DEFAULT_GLOBAL_STYLE,
        min_length=10,
        max_length=200,
    )

    @field_validator("text")
    @classmethod
    def validate_text_content(cls, value: str) -> str:
        normalized = " ".join(value.split())
        if len(normalized.split()) < 8:
            raise ValueError("Input text must contain enough detail to infer scenes.")
        return normalized


# ===================== RESPONSE (matches frontend types) =====================
class SceneResponse(BaseModel):
    scene_id: int
    text: str
    prompt: str
    image_url: str


class StoryboardEnvelopeResponse(BaseModel):
    storyboard: List[SceneResponse]


# ===================== API =====================
@router.post("/generate", response_model=StoryboardEnvelopeResponse)
async def generate_storyboard(payload: StoryboardRequest) -> StoryboardEnvelopeResponse:
    try:
        segmented = segmentation_service.segment(payload.text, min_scenes=3)
        if not segmented:
            raise ValueError("Could not split story into scenes; add a bit more narrative detail.")

        max_scenes = max(1, settings.max_scenes)
        segmented = segmented[:max_scenes]

        scene_texts = [s.text for s in segmented]
        base_prompts = prompt_service.generate_prompts_for_scenes(
            scene_texts,
            payload.style_preset,
            payload.global_style,
        )

        enhancement_inputs = [
            PromptEnhancementInput(
                base_prompt=base,
                style_preset=payload.style_preset,
                global_style=payload.global_style,
                scene_text=scene_text,
            )
            for base, scene_text in zip(base_prompts, scene_texts)
        ]
        # Bounded concurrency + per-call timeout in GeminiService avoids hanging forever.
        final_prompts = await gemini_service.enhance_prompts_parallel(
            enhancement_inputs, max_parallel=2
        )

        image_urls = await image_generation_service.generate_images_parallel(final_prompts)

        storyboard = [
            SceneResponse(
                scene_id=seg.scene_id,
                text=seg.text,
                prompt=prompt,
                image_url=url,
            )
            for seg, prompt, url in zip(segmented, final_prompts, image_urls)
        ]

        return StoryboardEnvelopeResponse(storyboard=storyboard)

    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Storyboard generation failed: {exc}",
        ) from exc
