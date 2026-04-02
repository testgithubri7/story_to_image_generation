from __future__ import annotations

import asyncio
import base64
import hashlib
import logging
import urllib.parse
from typing import Optional

from app.core.config import settings

logger = logging.getLogger(__name__)


class ImageGenerationService:
    """
    Image generation abstraction.

    Stable Diffusion implementation (Hugging Face Inference API):
    - Input: a cinematic prompt string
    - Output: a `data:image/png;base64,...` URL for direct frontend rendering

    Notes:
    - We return base64 to avoid having to run object storage in this MVP.
    - If you prefer a real URL, store bytes in S3/GCS and return a signed URL instead.
    """

    def __init__(self, max_parallel: int = 2, max_retries: int = 3, base_delay_seconds: float = 0.8) -> None:
        self.max_parallel = max_parallel
        self.max_retries = max_retries
        self.base_delay_seconds = base_delay_seconds

    @staticmethod
    def _prepare_image_prompt(prompt: str) -> str:
        """
        Adapts the cinematic prompt to Stable Diffusion-friendly wording.
        This reduces generic/abstract outputs and pushes scene-faithful renders.
        """
        return (
            f"{prompt}. "
            "Photorealistic human scene, natural anatomy, coherent face and body proportions, "
            "cinematic composition, rich environmental detail, no abstract patterns, no stripes, no geometric texture."
        )

    @staticmethod
    def _pollinations_fallback_url(prompt: str) -> str:
        """
        Last-resort image provider when SD APIs are unavailable.
        Keeps image generation alive using full prompt context.
        """
        short_prompt = prompt[:240]
        encoded = urllib.parse.quote(short_prompt)
        seed = int(hashlib.sha256(short_prompt.encode("utf-8")).hexdigest()[:8], 16)
        return (
            f"https://image.pollinations.ai/prompt/{encoded}"
            f"?width=1024&height=768&model=flux&seed={seed}&nologo=true"
        )

    async def _pollinations_fallback_data_url(self, client, prompt: str) -> str:
        # Return direct URL for faster fallback and less backend latency.
        await asyncio.sleep(0)
        return self._pollinations_fallback_url(prompt)

    async def generate_image(self, prompt: str) -> str:
        """
        Generates one image for a prompt.

        Failure behavior:
        - Returns "" when the API key is missing or all retries fail, so the storyboard
          response still returns prompts/captions without crashing the request.
        """
        if not settings.hf_api_key and not settings.stability_api_key:
            return ""

        try:
            import httpx
        except ModuleNotFoundError:
            return ""

        prepared_prompt = self._prepare_image_prompt(prompt)
        timeout = httpx.Timeout(connect=10.0, read=120.0, write=10.0, pool=10.0)
        async with httpx.AsyncClient(timeout=timeout) as client:
            last_error: Exception | None = None
            if settings.hf_api_key:
                hf_headers = {"Authorization": f"Bearer {settings.hf_api_key}"}
                hf_payload = {
                    "inputs": prepared_prompt,
                    "parameters": {"guidance_scale": 7.5, "num_inference_steps": 30},
                }
                candidate_models = [settings.hf_sd_model, "stabilityai/stable-diffusion-2"]
                for model_name in dict.fromkeys(candidate_models):
                    # HF now exposes router endpoint; keep legacy endpoint as fallback.
                    hf_urls = [
                        f"https://router.huggingface.co/hf-inference/models/{model_name}",
                        f"https://api-inference.huggingface.co/models/{model_name}",
                    ]
                    for url in hf_urls:
                        for attempt in range(1, self.max_retries + 1):
                            try:
                                resp = await client.post(url, headers=hf_headers, json=hf_payload)
                                if resp.status_code == 410:
                                    raise RuntimeError(f"Model endpoint retired: {model_name} via {url}")
                                if resp.status_code in (503, 504):
                                    wait_seconds = None
                                    try:
                                        data = resp.json()
                                        wait_seconds = float(data.get("estimated_time")) if isinstance(data, dict) else None
                                    except Exception:
                                        wait_seconds = None
                                    await asyncio.sleep((wait_seconds + 1.0) if wait_seconds else self.base_delay_seconds)
                                    raise RuntimeError(f"Model temporarily unavailable ({resp.status_code})")

                                resp.raise_for_status()
                                content_type = (resp.headers.get("content-type") or "").lower()
                                if "application/json" in content_type:
                                    data = resp.json()
                                    raise RuntimeError(f"Hugging Face inference error: {data}")

                                image_bytes = resp.content
                                if not image_bytes:
                                    raise RuntimeError("Empty image payload from Hugging Face.")
                                b64 = base64.b64encode(image_bytes).decode("ascii")
                                return f"data:image/png;base64,{b64}"
                            except Exception as exc:
                                last_error = exc
                                if attempt < self.max_retries:
                                    await asyncio.sleep(self.base_delay_seconds * (2 ** (attempt - 1)))
                                    continue
                                break

            # Optional provider fallback: Stability AI image API.
            if settings.stability_api_key:
                stability_url = "https://api.stability.ai/v2beta/stable-image/generate/core"
                stability_headers = {
                    "Authorization": f"Bearer {settings.stability_api_key}",
                    "Accept": "image/*",
                }
                for attempt in range(1, self.max_retries + 1):
                    try:
                        data = {
                            "prompt": prepared_prompt,
                            "model": settings.stability_model,
                            "output_format": "png",
                        }
                        # Stability core endpoint expects multipart/form-data.
                        resp = await client.post(
                            stability_url,
                            headers=stability_headers,
                            data=data,
                            files={"none": ("", "")},
                        )
                        if resp.status_code == 400:
                            # Invalid request/key/model - no benefit in retrying same payload.
                            raise RuntimeError(f"Stability request rejected (400): {resp.text[:240]}")
                        if resp.status_code in (429, 503, 504):
                            await asyncio.sleep(self.base_delay_seconds * (2 ** (attempt - 1)))
                            raise RuntimeError(f"Stability temporarily unavailable ({resp.status_code})")
                        resp.raise_for_status()
                        image_bytes = resp.content
                        if not image_bytes:
                            raise RuntimeError("Empty image payload from Stability API.")
                        b64 = base64.b64encode(image_bytes).decode("ascii")
                        return f"data:image/png;base64,{b64}"
                    except Exception as exc:
                        last_error = exc
                        if "rejected (400)" in str(exc):
                            break
                        if attempt < self.max_retries:
                            await asyncio.sleep(self.base_delay_seconds * (2 ** (attempt - 1)))
                            continue
                        break

            logger.warning("Stable Diffusion generation failed after retries: %s", last_error)
            # Fallback provider to avoid blank storyboard cards.
            return await self._pollinations_fallback_data_url(client, prepared_prompt)

    async def generate_images_parallel(self, prompts: list[str]) -> list[str]:
        semaphore = asyncio.Semaphore(self.max_parallel)

        async def _guarded(prompt: str) -> str:
            async with semaphore:
                return await self.generate_image(prompt)

        return await asyncio.gather(*[_guarded(prompt) for prompt in prompts])
