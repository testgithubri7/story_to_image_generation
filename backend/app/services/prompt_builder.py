from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List


@dataclass
class SceneSpec:
    subject: str
    environment: str
    mood: str
    action: str
    lighting: str
    camera_angle: str


class PromptBuilder:
    ENVIRONMENT_HINTS: Dict[str, List[str]] = {
        "modern startup office": ["office", "startup", "boardroom", "workspace", "desk", "pitch deck"],
        "city street at night": ["street", "traffic", "city", "sidewalk", "neon", "downtown"],
        "conference stage": ["conference", "hall", "auditorium", "stage", "audience"],
        "home studio": ["home", "living room", "bedroom", "kitchen", "house"],
        "cozy cafe": ["cafe", "coffee", "barista", "restaurant"],
    }
    MOOD_HINTS: Dict[str, List[str]] = {
        "determined optimism": ["determined", "focused", "hopeful", "optimistic"],
        "high tension": ["tense", "stressed", "anxious", "worried"],
        "energized confidence": ["excited", "confident", "bold", "thrilled"],
        "quiet reflection": ["calm", "quiet", "reflective", "thoughtful"],
        "celebratory triumph": ["celebrate", "victory", "success", "cheer"],
    }
    CAMERA_PLAN = [
        "wide establishing shot",
        "medium shot with shallow depth of field",
        "over-the-shoulder composition",
        "low-angle hero shot",
        "close-up portrait framing",
    ]
    LIGHTING_PLAN = [
        "soft cinematic key light with practical warm accents",
        "dramatic side lighting with controlled shadows",
        "cool rim lighting with subtle atmospheric haze",
        "golden-hour directional light",
        "high-contrast studio lighting",
    ]

    def build_storyboard_prompts(self, scenes: List[str], style_anchor: str) -> List[str]:
        character_anchor = self._derive_character_anchor(scenes)
        prompts: List[str] = []
        for idx, scene in enumerate(scenes):
            spec = self._analyze(scene, idx)
            prompt = (
                "Create a single cinematic storyboard frame. "
                f"Visual style anchor: {style_anchor}. "
                f"Character continuity anchor: {character_anchor}. "
                f"Subject: {spec.subject}. Action: {spec.action}. "
                f"Environment: {spec.environment}. Mood: {spec.mood}. "
                f"Lighting: {spec.lighting}. Camera angle: {spec.camera_angle}. "
                "Use realistic textures, narrative composition, coherent costume and face continuity, "
                "and production-grade color grading. No text overlay, no watermark."
            )
            prompts.append(prompt)
        return prompts

    def _analyze(self, scene: str, scene_index: int) -> SceneSpec:
        normalized = scene.lower()
        environment = self._match_first(normalized, self.ENVIRONMENT_HINTS, "cinematic interior set")
        mood = self._match_first(normalized, self.MOOD_HINTS, "focused anticipation")
        subject = self._extract_subject(scene)
        action = self._extract_action(scene)
        lighting = self.LIGHTING_PLAN[scene_index % len(self.LIGHTING_PLAN)]
        camera = self.CAMERA_PLAN[scene_index % len(self.CAMERA_PLAN)]
        return SceneSpec(subject, environment, mood, action, lighting, camera)

    @staticmethod
    def _match_first(text: str, lookup: Dict[str, List[str]], fallback: str) -> str:
        for label, words in lookup.items():
            if any(w in text for w in words):
                return label
        return fallback

    @staticmethod
    def _extract_subject(scene: str) -> str:
        cleaned = re.sub(r"\s+", " ", re.sub(r"[^A-Za-z0-9\s']", " ", scene)).strip()
        if not cleaned:
            return "a primary protagonist"
        pronoun = re.match(r"^(he|she|they|we|i)\b", cleaned.lower())
        if pronoun:
            return {
                "he": "the same male founder from previous scene",
                "she": "the same female founder from previous scene",
                "they": "the same core team from previous scene",
                "we": "the same founding team from previous scene",
                "i": "the same first-person protagonist from previous scene",
            }.get(pronoun.group(1), "the recurring protagonist")
        return " ".join(cleaned.split()[:6])

    @staticmethod
    def _extract_action(scene: str) -> str:
        match = re.search(r"\b(\w+ing)\b", scene.lower())
        return match.group(1) if match else "captured in a meaningful narrative moment"

    @staticmethod
    def _derive_character_anchor(scenes: List[str]) -> str:
        text = " ".join(scenes).lower()
        if "she" in text:
            return "same woman in late 20s, expressive eyes, minimalist professional outfit"
        if "he" in text:
            return "same man in early 30s, short dark hair, smart casual startup attire"
        if "team" in text or "they" in text:
            return "same small startup team, cohesive wardrobe palette, recurring faces"
        return "same protagonist with consistent facial structure, wardrobe, and accessories"
