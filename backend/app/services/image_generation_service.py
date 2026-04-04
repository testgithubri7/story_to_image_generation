from __future__ import annotations

import asyncio
import base64
import hashlib
import logging
import urllib.parse
from typing import Optional

from app.core.config import settings

logger = logging.getLogger(__name__)


def _bytes_look_like_image(data: bytes) -> bool:
    if len(data) < 12:
        return False
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return True
    if data[:3] == b"\xff\xd8\xff":
        return True
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return True
    if data[:4] == b"RIFF" and len(data) > 12 and data[8:12] == b"WEBP":
        return True
    return False


def _http_response_is_image(content_type: Optional[str], body: bytes) -> bool:
    ct = (content_type or "").lower()
    if "image" in ct and "json" not in ct:
        return True
    return _bytes_look_like_image(body)


class ImageGenerationService:
    def __init__(
        self,
        max_parallel: int = 2,
        max_retries: int = 3,
        base_delay_seconds: float = 0.8,
    ) -> None:
        self.max_parallel = max_parallel
        self.max_retries = max_retries
        self.base_delay_seconds = base_delay_seconds

    @staticmethod
    def _prepare_image_prompt(prompt: str) -> str:
        return (
            f"{prompt}. "
            "Photorealistic human scene, natural anatomy, cinematic lighting, highly detailed."
        )

    @staticmethod
    def _pollinations_fallback_url(prompt: str) -> str:
        encoded = urllib.parse.quote(prompt[:240])
        seed = int(hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:8], 16)
        return f"https://image.pollinations.ai/prompt/{encoded}?width=1024&height=768&seed={seed}"

    async def generate_image(self, prompt: str) -> str:
        import httpx

        print("\n================ IMAGE DEBUG ================")
        print("PROMPT:", prompt)
        print("HF KEY:", settings.hf_api_key)
        print("STABILITY KEY:", settings.stability_api_key)
        print("============================================\n")

        prepared_prompt = self._prepare_image_prompt(prompt)

        # Short read cap so slow HF/Stability cold-starts fall through to Pollinations quickly.
        timeout = httpx.Timeout(15.0, read=55.0)

        async with httpx.AsyncClient(timeout=timeout) as client:

            # =========================
            # 🔹 1. HUGGING FACE
            # =========================
            if settings.hf_api_key:
                try:
                    url = f"https://api-inference.huggingface.co/models/{settings.hf_sd_model}"
                    print("HF URL:", url)

                    headers = {
                        "Authorization": f"Bearer {settings.hf_api_key}"
                    }

                    payload = {
                        "inputs": prepared_prompt
                    }

                    resp = await client.post(url, headers=headers, json=payload)

                    print("HF STATUS:", resp.status_code)
                    print("HF CONTENT-TYPE:", resp.headers.get("content-type"))

                    if resp.status_code != 200:
                        print("HF ERROR BODY:", resp.text[:300])

                    if resp.status_code == 200:
                        image_bytes = resp.content
                        print("HF IMAGE SIZE:", len(image_bytes))

                        if image_bytes and _http_response_is_image(
                            resp.headers.get("content-type"), image_bytes
                        ):
                            b64 = base64.b64encode(image_bytes).decode("ascii")
                            print("HF SUCCESS ✅")
                            return f"data:image/png;base64,{b64}"
                        print("HF ERROR: body is not image (often JSON error) ❌")

                except Exception as e:
                    print("HF FAILED ❌:", str(e))
            else:
                print("HF KEY NOT FOUND ❌")

            # =========================
            # 🔹 2. STABILITY AI
            # =========================
            if settings.stability_api_key:
                try:
                    url = "https://api.stability.ai/v2beta/stable-image/generate/core"
                    print("STABILITY URL:", url)

                    headers = {
                        "Authorization": f"Bearer {settings.stability_api_key}",
                        "Accept": "image/*"
                    }

                    data = {
                        "prompt": prepared_prompt,
                        "output_format": "png"
                    }

                    resp = await client.post(url, headers=headers, data=data)

                    print("STABILITY STATUS:", resp.status_code)
                    print("STABILITY CONTENT-TYPE:", resp.headers.get("content-type"))

                    if resp.status_code != 200:
                        print("STABILITY ERROR BODY:", resp.text[:300])

                    if resp.status_code == 200:
                        image_bytes = resp.content
                        print("STABILITY IMAGE SIZE:", len(image_bytes))

                        if image_bytes and _http_response_is_image(
                            resp.headers.get("content-type"), image_bytes
                        ):
                            b64 = base64.b64encode(image_bytes).decode("ascii")
                            print("STABILITY SUCCESS ✅")
                            return f"data:image/png;base64,{b64}"
                        print("STABILITY ERROR: body is not image ❌")

                except Exception as e:
                    print("STABILITY FAILED ❌:", str(e))
            else:
                print("STABILITY KEY NOT FOUND ❌")

            # =========================
            # 🔹 3. FALLBACK (ALWAYS WORKS)
            # =========================
            print("⚠️ USING FALLBACK IMAGE")

            fallback_url = self._pollinations_fallback_url(prepared_prompt)
            print("FALLBACK URL:", fallback_url)

            return fallback_url

    async def generate_images_parallel(self, prompts: list[str]) -> list[str]:
        semaphore = asyncio.Semaphore(self.max_parallel)

        async def _run(prompt: str):
            async with semaphore:
                return await self.generate_image(prompt)

        return await asyncio.gather(*[_run(p) for p in prompts])