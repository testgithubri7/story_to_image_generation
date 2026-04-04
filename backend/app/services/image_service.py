from __future__ import annotations

import asyncio
from typing import List

from app.services.image_generation_service import ImageGenerationService


class ImageService:
    def __init__(self):
        self.image_generation_service = ImageGenerationService()

    def generate_images(self, prompts: List[str]) -> List[str]:
        """
        Sync wrapper around async image generation.
        This prevents FastAPI route from hanging.
        """

        print("\n🖼️ IMAGE SERVICE STARTED")
        print("PROMPTS:", prompts)

        try:
            # 🔥 Run async function inside sync context
            images = asyncio.run(
                self.image_generation_service.generate_images_parallel(prompts)
            )

            print("✅ IMAGES GENERATED:", images)

            return images

        except Exception as e:
            print("❌ IMAGE SERVICE ERROR:", str(e))

            # fallback images if something fails
            return [
                "https://picsum.photos/1024/768"
                for _ in prompts
            ]