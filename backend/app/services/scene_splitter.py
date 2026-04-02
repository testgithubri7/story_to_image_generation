from __future__ import annotations

import re
from typing import List


class SceneSplitter:
    """
    Converts short narratives into visual scenes by combining adjacent
    clauses when they describe one continuous beat.
    """

    _SENTENCE_BREAK = re.compile(r"(?<=[.!?])\s+")
    _TRANSITION_MARKERS = (
        "then",
        "next",
        "after",
        "suddenly",
        "meanwhile",
        "later",
        "finally",
        "at last",
    )

    def split(self, story: str, max_scenes: int) -> List[str]:
        normalized = self._normalize(story)
        if not normalized:
            return []

        sentences = [s.strip() for s in self._SENTENCE_BREAK.split(normalized) if s.strip()]
        if len(sentences) <= 1:
            return [normalized]

        scenes: List[str] = []
        buffer = sentences[0]
        for current in sentences[1:]:
            if self._should_start_new_scene(current, buffer):
                scenes.append(buffer.strip())
                buffer = current
            else:
                buffer = f"{buffer} {current}"
        scenes.append(buffer.strip())

        if len(scenes) > max_scenes:
            scenes = self._compress_scenes(scenes, max_scenes)
        return scenes

    def _should_start_new_scene(self, sentence: str, existing_buffer: str) -> bool:
        lower = sentence.lower()
        if any(lower.startswith(marker) for marker in self._TRANSITION_MARKERS):
            return True

        # If location/time shifts are explicit, create a new visual beat.
        if re.search(r"\b(in the|at the|on the|inside|outside|during|by night|at dawn)\b", lower):
            return len(existing_buffer.split()) > 10

        # Start a new beat when sentence has a new subject pronoun after an action-heavy sentence.
        starts_with_subject = bool(re.match(r"^(he|she|they|we|i|the team|the founder)\b", lower))
        action_heavy_before = len(re.findall(r"\b\w+ing\b", existing_buffer.lower())) >= 1
        return starts_with_subject and action_heavy_before

    @staticmethod
    def _compress_scenes(scenes: List[str], max_scenes: int) -> List[str]:
        if max_scenes <= 0:
            return scenes

        step = len(scenes) / max_scenes
        compressed: List[str] = []
        for i in range(max_scenes):
            start = round(i * step)
            end = round((i + 1) * step)
            chunk = " ".join(scenes[start:end]).strip()
            if chunk:
                compressed.append(chunk)
        return compressed if compressed else scenes[:max_scenes]

    @staticmethod
    def _normalize(text: str) -> str:
        return re.sub(r"\s+", " ", text).strip()
