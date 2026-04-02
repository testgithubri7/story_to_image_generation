from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal


@dataclass
class VisualAttributes:
    subject: str
    environment: str
    lighting: str
    mood: str
    camera_angle: str


class CinematicPromptService:
    """
    Builds rich, movie-like prompts from compact scene text.

    Design goal:
    - Never echo the source sentence as-is.
    - Convert narrative intent into explicit visual direction.
    - Keep one global style so all scene prompts feel like the same film.
    """

    DEFAULT_GLOBAL_STYLE = "cinematic, ultra realistic, 4k, highly detailed, professional lighting"
    STYLE_PRESETS: dict[str, str] = {
        "Cinematic": "cinematic, ultra realistic, 4k, highly detailed, professional lighting, dramatic color grading",
        "Cartoon": "stylized cartoon illustration, bold linework, expressive shapes, vibrant palette, high detail",
        "Realistic": "photorealistic, natural materials, lifelike skin texture, physically accurate lighting, high fidelity",
    }

    def generate_cinematic_prompt(self, scene_text: str, global_style: str, character_anchor: str) -> str:
        attrs = self._extract_visual_attributes(scene_text, character_anchor=character_anchor)
        style = (global_style or self.DEFAULT_GLOBAL_STYLE).strip()
        # This is a high-signal *base prompt* meant to be expanded by Gemini into a richer,
        # image-model-friendly description. It already encodes the non-negotiables:
        # - subject + consistent identity anchor
        # - environment with background elements
        # - lighting + camera language
        # - mood/tone
        return (
            "Cinematic movie still. "
            f"Subject: {attrs.subject}. "
            f"Environment: {attrs.environment}. "
            f"Lighting: {attrs.lighting}. "
            f"Mood: {attrs.mood}. "
            f"Camera: {attrs.camera_angle}. "
            f"Global style: {style}. "
            "Keep the same character identity across scenes. No text, no watermark."
        )

    def generate_prompts_for_scenes(
        self,
        scenes: list[str],
        style_preset: Literal["Cinematic", "Cartoon", "Realistic"],
        global_style: str,
    ) -> list[str]:
        # Build once per request so identity details stay stable across all scenes.
        character_anchor = self._derive_character_anchor(" ".join(scenes))
        merged_style = self._merge_style(style_preset, global_style)
        return [
            self.generate_cinematic_prompt(scene_text=scene_text, global_style=merged_style, character_anchor=character_anchor)
            for scene_text in scenes
        ]

    def _extract_visual_attributes(self, scene_text: str, character_anchor: str) -> VisualAttributes:
        text = re.sub(r"\s+", " ", scene_text.lower()).strip()
        subject = self._extract_subject(text, character_anchor)
        environment = self._extract_environment(text)
        mood = self._extract_mood(text)
        lighting = self._pick_lighting(mood)
        camera = self._pick_camera(text)
        return VisualAttributes(
            subject=subject,
            environment=environment,
            lighting=lighting,
            mood=mood,
            camera_angle=camera,
        )

    @staticmethod
    def _extract_subject(text: str, character_anchor: str) -> str:
        if "founder" in text:
            return f"{character_anchor}; a startup founder under pressure, micro-expressions visible"
        if "team" in text:
            return f"{character_anchor}; accompanied by the same tight-knit startup team, cohesive wardrobe palette"
        if re.search(r"\bhe\b", text):
            return character_anchor
        if re.search(r"\bshe\b", text):
            return character_anchor
        return character_anchor

    @staticmethod
    def _extract_environment(text: str) -> str:
        if any(k in text for k in ("office", "workspace", "boardroom")):
            return (
                "inside a realistic startup office at late hours; cluttered desks, sticky notes, glowing monitors, "
                "coffee cups, a pitch deck on-screen, shallow background bokeh"
            )
        if any(k in text for k in ("stage", "conference", "auditorium", "investor")):
            return (
                "in a modern conference hall; presentation stage, projector glow, audience silhouettes, "
                "investor faces half-lit, subtle haze, polished architectural lines"
            )
        if any(k in text for k in ("street", "outside", "city", "neon")):
            return (
                "on a neon-lit city street at night; wet pavement reflections, storefront signage, "
                "distant headlights as bokeh, light mist in the air, urban texture and depth"
            )
        return "in a grounded contemporary setting with cinematic production design and rich environmental detail"

    @staticmethod
    def _extract_mood(text: str) -> str:
        if any(k in text for k in ("struggle", "stressed", "anxious", "worried")):
            return "high tension and quiet exhaustion"
        if any(k in text for k in ("present", "pitch", "confident", "answer")):
            return "focused confidence under pressure"
        if any(k in text for k in ("celebrate", "win", "success", "cheer")):
            return "earned triumph and emotional relief"
        return "determined momentum and narrative anticipation"

    @staticmethod
    def _pick_lighting(mood: str) -> str:
        if "tension" in mood:
            return "dramatic cinematic lighting; low-key contrast, strong shadow shapes, motivated practicals"
        if "confidence" in mood:
            return "balanced key lighting; subtle rim light, crisp subject separation, controlled highlights"
        if "triumph" in mood:
            return "warm cinematic lighting; vibrant highlights, soft atmospheric glow, gentle lens bloom"
        return "filmic naturalistic lighting with nuanced contrast and depth"

    @staticmethod
    def _pick_camera(text: str) -> str:
        if any(k in text for k in ("present", "stage", "audience")):
            return "medium-wide shot; slight low-angle cinematic framing, leading lines toward subject, 35mm lens feel"
        if any(k in text for k in ("struggle", "alone", "stressed")):
            return "intimate close-up; shallow depth of field, eye-line focus, handheld intimacy, 85mm portrait feel"
        if any(k in text for k in ("celebrate", "team", "outside", "street")):
            return "wide shot; ensemble composition, environmental scale, cinematic blocking, subtle motion blur"
        return "cinematic medium shot with shallow depth of field"

    @staticmethod
    def _derive_character_anchor(story_text: str) -> str:
        text = story_text.lower()
        if re.search(r"\bshe\b", text):
            return (
                "the same female founder, late twenties, short dark hair, navy blazer over neutral top, "
                "subtle under-eye fatigue, focused but vulnerable expression"
            )
        if re.search(r"\bhe\b", text):
            return (
                "the same male founder, early thirties, trimmed beard, charcoal jacket, "
                "slightly rumpled collar, determined expression with tension in the jaw"
            )
        if "team" in text or re.search(r"\bthey\b", text):
            return "the same recurring startup team, coordinated smart-casual outfits, recognizable faces"
        return "the same recurring protagonist, consistent face, wardrobe, and accessories"

    def _merge_style(self, style_preset: str, global_style: str) -> str:
        base = self.STYLE_PRESETS.get(style_preset, self.STYLE_PRESETS["Cinematic"])
        extra = (global_style or "").strip()
        if not extra:
            return base
        if extra.lower() in base.lower():
            return base
        return f"{base}, {extra}"
