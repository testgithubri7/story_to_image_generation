from __future__ import annotations

"""
Stable Diffusion image generation wrapper.

Keeps a simple API (`generate_image`, `generate_images`) while delegating to the
robust async implementation with retries and provider fallbacks.
"""

from app.services.image_generation_service import ImageGenerationService

_service = ImageGenerationService()


async def generate_image(prompt: str) -> str:
    return await _service.generate_image(prompt)


async def generate_images(prompts: list[str]) -> list[str]:
    return await _service.generate_images_parallel(prompts)

    