from __future__ import annotations

import hashlib
from typing import Literal, List

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator

from app.services.scene_segmentation_service import SceneSegmentationService
from app.services.cinematic_prompt_service import CinematicPromptService
from app.services.image_service import generate_images
from app.services.gemini_service import GeminiService, PromptEnhancementInput

router = APIRouter(tags=["storyboard"])

segmentation_service = SceneSegmentationService()
prompt_service = CinematicPromptService()
gemini_service = GeminiService()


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


# ===================== RESPONSE =====================
class SceneResponse(BaseModel):
    scene_id: int
    text: str
    prompt: str
    image_url: str


class StoryboardEnvelopeResponse(BaseModel):
    storyboard: List[SceneResponse]


# ===================== API =====================
@router.post("/generate-storyboard", response_model=StoryboardEnvelopeResponse)
async def generate_storyboard(payload: StoryboardRequest) -> StoryboardEnvelopeResponse:
    try:
        # 1️⃣ Scene segmentation
        scenes = segmentation_service.segment(payload.text, min_scenes=3)

        if not scenes:
            raise HTTPException(status_code=422, detail="Unable to process input.")

        # Ensure at least 3 scenes for storyboard flow.
        if len(scenes) < 3:
            base_text = payload.text
            scenes = [
                type(scenes[0])(scene_id=1, text=f"{base_text}, beginning scene, wide shot"),
                type(scenes[0])(scene_id=2, text=f"{base_text}, middle scene, emotional close-up"),
                type(scenes[0])(scene_id=3, text=f"{base_text}, final scene, cinematic ending, celebration"),
            ]

        # 2️⃣ Prompt generation (OUTSIDE IF ✅)
        prompts = prompt_service.generate_prompts_for_scenes(
            scenes=[scene.text for scene in scenes],
            style_preset=payload.style_preset,
            global_style=payload.global_style,
        )

        # 3️⃣ Gemini enhancement
        enhanced_prompts = await gemini_service.enhance_prompts_parallel(
            [
                PromptEnhancementInput(
                    base_prompt=prompt,
                    style_preset=payload.style_preset,
                    global_style=payload.global_style,
                    scene_text=scene.text,
                )
                for scene, prompt in zip(scenes, prompts)
            ]
        )

        # 4️⃣ Image generation with explicit scene context to avoid generic outputs.
        image_prompts = [
            f"{prompt}. Scene context: {scene.text}. Keep visual composition faithful to this exact scene."
            for scene, prompt in zip(scenes, enhanced_prompts)
        ]
        image_urls = await generate_images(image_prompts)

        # If provider returns duplicate fallback images, retry with extra anti-abstract constraints.
        hashes = [
            hashlib.sha256(url.encode("utf-8")).hexdigest() if url.startswith("data:image") else ""
            for url in image_urls
        ]
        non_empty_hashes = [h for h in hashes if h]
        if non_empty_hashes and len(set(non_empty_hashes)) < len(non_empty_hashes):
            retry_prompts = [
                f"Scene {scene.scene_id}: {scene.text}. {prompt}. "
                "Single clear human subject, realistic environment details, no abstract patterns, no stripes."
                for scene, prompt in zip(scenes, enhanced_prompts)
            ]
            retry_urls = await generate_images(retry_prompts)
            image_urls = [new if new else old for old, new in zip(image_urls, retry_urls)]

        # 5️⃣ Build response
        response: List[SceneResponse] = []

        for scene, prompt, image_url in zip(scenes, enhanced_prompts, image_urls):
            response.append(
                SceneResponse(
                    scene_id=scene.scene_id,
                    text=scene.text,
                    prompt=prompt,
                    image_url=image_url,
                )
            )

        return StoryboardEnvelopeResponse(storyboard=response)

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate storyboard: {exc}",
        ) from exc

        