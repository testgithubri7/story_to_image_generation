"""
Storyboard prompt engineering system.

Features:
- Extracts subject, environment, emotion, and action from each scene.
- Generates cinematic prompts with enforced lighting and camera feel.
- Maintains style consistency across all scenes in a storyboard.
"""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Dict, List


@dataclass
class SceneAnalysis:
    main_subject: str
    environment: str
    emotion: str
    action: str


class ScenePromptEngineer:
    """
    Prompt engineering pipeline for visual storyboard generation.
    """

    ENVIRONMENT_HINTS: Dict[str, List[str]] = {
        "office": ["office", "startup", "meeting", "corporate", "workspace", "desk"],
        "street": ["street", "road", "traffic", "city", "sidewalk", "market"],
        "home": ["home", "house", "kitchen", "bedroom", "living room", "family"],
        "nature": ["park", "forest", "mountain", "beach", "river", "sunset"],
        "cafe": ["cafe", "coffee shop", "restaurant", "table", "barista"],
        "school": ["school", "classroom", "college", "university", "campus"],
        "hospital": ["hospital", "clinic", "doctor", "ward", "medical"],
        "studio": ["studio", "stage", "set", "film set", "lights"],
    }

    EMOTION_HINTS: Dict[str, List[str]] = {
        "happy": ["happy", "joy", "smile", "delighted", "cheerful", "relief"],
        "stressed": ["stressed", "anxious", "tense", "worried", "overwhelmed"],
        "excited": ["excited", "thrilled", "pumped", "energetic", "eager"],
        "sad": ["sad", "crying", "heartbroken", "upset", "grief"],
        "angry": ["angry", "furious", "frustrated", "rage", "mad"],
        "confident": ["confident", "determined", "focused", "bold"],
        "hopeful": ["hopeful", "optimistic", "encouraged", "inspired"],
        "calm": ["calm", "peaceful", "serene", "relaxed"],
    }

    ACTION_HINTS: List[str] = [
        "running",
        "walking",
        "typing",
        "presenting",
        "celebrating",
        "arguing",
        "thinking",
        "studying",
        "working",
        "talking",
        "calling",
        "driving",
        "building",
        "cooking",
        "reading",
        "writing",
        "looking at",
        "holding",
        "watching",
    ]

    LIGHTING_MODES: List[str] = [
        "soft light",
        "neon lighting",
        "sunset lighting",
        "dramatic lighting",
    ]

    CAMERA_FEELS: List[str] = [
        "close-up shot",
        "wide shot",
        "low-angle shot",
        "over-the-shoulder shot",
    ]

    DEFAULT_SUBJECT = "a central character"
    DEFAULT_ENVIRONMENT = "cinematic interior setting"
    DEFAULT_EMOTION = "focused"
    DEFAULT_ACTION = "engaged in a meaningful moment"

    STYLE_BASE = (
        "cinematic lighting, dramatic composition, ultra detailed, high quality, 4k, "
        "professional photography, consistent style, depth of field, realistic textures"
    )

    def __init__(self, style_anchor: str = "modern cinematic realism") -> None:
        self.style_anchor = style_anchor

    def analyze_scene(self, scene_text: str) -> SceneAnalysis:
        text = self._normalize(scene_text)
        subject = self._extract_subject(scene_text)
        environment = self._extract_environment(text)
        emotion = self._extract_emotion(text)
        action = self._extract_action(text)
        return SceneAnalysis(
            main_subject=subject,
            environment=environment,
            emotion=emotion,
            action=action,
        )

    def generate_prompt(self, analysis: SceneAnalysis, scene_index: int) -> str:
        lighting = self.LIGHTING_MODES[scene_index % len(self.LIGHTING_MODES)]
        camera_feel = self.CAMERA_FEELS[scene_index % len(self.CAMERA_FEELS)]

        return (
            f"{analysis.main_subject}, {analysis.action}, in a {analysis.environment}, "
            f"showing {analysis.emotion}, {lighting}, {camera_feel}, "
            f"{self.STYLE_BASE}, visual style: {self.style_anchor}"
        )

    def generate_storyboard(self, scenes: List[str]) -> List[Dict[str, str]]:
        storyboard = []
        for index, scene in enumerate(scenes):
            analysis = self.analyze_scene(scene)
            prompt = self.generate_prompt(analysis, index)
            storyboard.append(
                {
                    "scene": scene,
                    "subject": analysis.main_subject,
                    "environment": analysis.environment,
                    "emotion": analysis.emotion,
                    "action": analysis.action,
                    "prompt": prompt,
                }
            )
        return storyboard

    def _extract_environment(self, text: str) -> str:
        for environment, keywords in self.ENVIRONMENT_HINTS.items():
            if any(k in text for k in keywords):
                return environment
        return self.DEFAULT_ENVIRONMENT

    def _extract_emotion(self, text: str) -> str:
        for emotion, keywords in self.EMOTION_HINTS.items():
            if any(k in text for k in keywords):
                return emotion
        return self.DEFAULT_EMOTION

    def _extract_action(self, text: str) -> str:
        for action in self.ACTION_HINTS:
            if action in text:
                return action

        # fallback: try verb-like phrases
        candidates = re.findall(r"\b(\w+ing)\b", text)
        if candidates:
            return candidates[0]
        return self.DEFAULT_ACTION

    def _extract_subject(self, raw_text: str) -> str:
        # Pulls a likely noun phrase before key verbs; conservative fallback if uncertain.
        cleaned = re.sub(r"[^A-Za-z0-9\s']", " ", raw_text).strip()
        if not cleaned:
            return self.DEFAULT_SUBJECT

        patterns = [
            r"^([A-Za-z0-9\s']{3,60}?)\s+(is|was|are|were|finally|starts|begins|tries|works)\b",
            r"^([A-Za-z0-9\s']{3,60}?)\s+(running|walking|typing|presenting|celebrating|working)\b",
        ]
        for pattern in patterns:
            match = re.search(pattern, cleaned, flags=re.IGNORECASE)
            if match:
                subject = match.group(1).strip()
                if subject:
                    return subject

        # "He/She/They" refinement
        pronoun_start = re.match(r"^(he|she|they|we|i)\b", cleaned, flags=re.IGNORECASE)
        if pronoun_start:
            pronoun = pronoun_start.group(1).lower()
            map_subject = {
                "he": "a young man",
                "she": "a young woman",
                "they": "a group of people",
                "we": "a team",
                "i": "a first-person protagonist",
            }
            return map_subject.get(pronoun, self.DEFAULT_SUBJECT)

        # fallback to first 4 words
        tokens = cleaned.split()
        return " ".join(tokens[:4]) if tokens else self.DEFAULT_SUBJECT

    @staticmethod
    def _normalize(text: str) -> str:
        return re.sub(r"\s+", " ", text.lower()).strip()


if __name__ == "__main__":
    scenes = [
        "He finally got success in his startup",
        "She is pitching her idea in a boardroom and feels excited",
        "The team celebrates together at night on the city street",
    ]

    engineer = ScenePromptEngineer(style_anchor="grounded cinematic realism")
    results = engineer.generate_storyboard(scenes)
    for item in results:
        print("-" * 80)
        print(f"Scene: {item['scene']}")
        print(f"Subject: {item['subject']}")
        print(f"Environment: {item['environment']}")
        print(f"Emotion: {item['emotion']}")
        print(f"Action: {item['action']}")
        print(f"Prompt: {item['prompt']}")
