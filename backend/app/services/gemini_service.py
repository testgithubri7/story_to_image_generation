from __future__ import annotations

import asyncio
from dataclasses import dataclass

from app.core.config import settings

# Avoid blocking the storyboard endpoint if the Gemini API stalls (network, key, or quota).
GEMINI_CALL_TIMEOUT_SEC = 22.0


@dataclass(frozen=True)
class PromptEnhancementInput:
    base_prompt: str
    style_preset: str
    global_style: str
    scene_text: str


class GeminiService:
    """
    Google Gemini (Generative AI) integration for prompt enhancement.

    Why this exists:
    - We generate a deterministic "base prompt" locally for reliability.
    - Gemini rewrites it into a richer, more image-model-friendly prompt
      while preserving the same character anchor and global tone.
    """

    def __init__(self) -> None:
        self._model = None

    def _ensure_model(self):
        if self._model is not None:
            return self._model
        if not settings.gemini_api_key:
            return None
        try:
            import google.generativeai as genai
        except ModuleNotFoundError:
            return None

        genai.configure(api_key=settings.gemini_api_key)
        self._model = genai.GenerativeModel(settings.gemini_text_model)
        return self._model

    async def enhance_prompt(self, payload: PromptEnhancementInput) -> str:
        """
        Returns an enhanced prompt string.
        Falls back to the base prompt if Gemini is unavailable or errors.
        """
        model = self._ensure_model()
        if model is None:
            return payload.base_prompt

        system_goal = (
            "You are a senior cinematic prompt engineer. "
            "Transform the scene into a vivid, film-grade, image-generation prompt.\n"
            "Rules:\n"
            "- Do NOT reuse the input sentence verbatim.\n"
            "- Output MUST include: subject appearance + emotion, environment with background elements, "
            "lighting, mood, camera angle/framing, and the global style anchor.\n"
            "- Keep character description consistent across scenes (do not change face/wardrobe).\n"
            "- Avoid generic words like 'nice', 'beautiful', 'cool'. Be specific.\n"
            "- No text overlays, no watermarks, no logos.\n"
            "Output ONLY the final prompt."
        )
        user_instructions = (
            f"Style preset: {payload.style_preset}\n"
            f"Global style anchor: {payload.global_style}\n"
            f"Scene text (intent only): {payload.scene_text}\n\n"
            f"Base prompt (must be expanded):\n{payload.base_prompt}\n"
        )

        def _call_sync() -> str:
            # The python SDK is synchronous; run it in a thread so our API stays async.
            response = model.generate_content(
                system_goal + "\n\n" + user_instructions,
                generation_config={
                    "temperature": 0.7,
                    "top_p": 0.95,
                    "max_output_tokens": 360,
                },
            )
            text = (getattr(response, "text", None) or "").strip()
            if text:
                return text

            # Some SDK versions do not populate response.text; extract from candidates/parts.
            try:
                candidates = getattr(response, "candidates", None) or []
                if candidates:
                    content = getattr(candidates[0], "content", None)
                    parts = getattr(content, "parts", None) or []
                    if parts:
                        part_text = (getattr(parts[0], "text", None) or "").strip()
                        if part_text:
                            return part_text
            except Exception:
                pass

            return payload.base_prompt

        for attempt in range(2):
            try:
                return await asyncio.wait_for(
                    asyncio.to_thread(_call_sync),
                    timeout=GEMINI_CALL_TIMEOUT_SEC,
                )
            except (asyncio.TimeoutError, Exception):
                if attempt == 1:
                    return payload.base_prompt
                await asyncio.sleep(0.6)

    async def enhance_prompts_parallel(self, items: list[PromptEnhancementInput], max_parallel: int = 4) -> list[str]:
        semaphore = asyncio.Semaphore(max_parallel)

        async def _guarded(item: PromptEnhancementInput) -> str:
            async with semaphore:
                return await self.enhance_prompt(item)

        return await asyncio.gather(*[_guarded(item) for item in items])

