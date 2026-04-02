from __future__ import annotations

from dataclasses import dataclass
from typing import List

from app.utils.nlp_utils import split_into_clauses, tokenize_sentences


@dataclass
class Scene:
    scene_id: int
    text: str


class SceneSegmentationService:
    """
    Segments a story into meaningful visual scenes.

    Strategy:
    1) NLP sentence tokenization (NLTK) provides robust sentence boundaries.
    2) Adjacent sentences are merged when they look like a continuous beat.
    3) If fewer than min_scenes are produced, the longest beats are split by clauses.
    """

    TRANSITION_WORDS = (
        "then",
        "next",
        "after",
        "later",
        "meanwhile",
        "suddenly",
        "eventually",
        "finally",
    )

    def segment(self, text: str, min_scenes: int = 3) -> List[Scene]:
        sentences = tokenize_sentences(text)
        if not sentences:
            return []

        grouped = self._group_sentences(sentences)
        scenes = self._ensure_minimum_scenes(grouped, sentences, min_scenes=min_scenes)
        return [Scene(scene_id=index + 1, text=scene) for index, scene in enumerate(scenes)]

    def _group_sentences(self, sentences: List[str]) -> List[str]:
        groups: List[str] = []
        current = sentences[0]

        for sentence in sentences[1:]:
            if self._starts_new_scene(sentence, current):
                groups.append(current.strip())
                current = sentence
            else:
                # Keep continuity by joining related actions into one beat.
                current = f"{current} {sentence}".strip()
        groups.append(current.strip())
        return groups

    def _starts_new_scene(self, sentence: str, previous_group: str) -> bool:
        lower = sentence.lower().strip()
        if any(lower.startswith(word) for word in self.TRANSITION_WORDS):
            return True

        has_location_shift = any(
            marker in lower for marker in ("in the ", "at the ", "outside", "inside", "on the ", "by the ")
        )
        previous_long_enough = len(previous_group.split()) >= 10
        if has_location_shift and previous_long_enough:
            return True

        return False

    def _ensure_minimum_scenes(self, scenes: List[str], original_sentences: List[str], min_scenes: int) -> List[str]:
        if len(scenes) >= min_scenes:
            return scenes

        result = scenes[:]
        # Split the longest available scene each round until min_scenes is met.
        while len(result) < min_scenes:
            idx = self._longest_scene_index(result)
            clause_parts = split_into_clauses(result[idx])
            if len(clause_parts) <= 1:
                # If we cannot split further, stop to avoid low-quality fragments.
                break

            first = clause_parts[0]
            second = " ".join(clause_parts[1:]).strip()
            result[idx : idx + 1] = [first, second]

        if len(result) >= min_scenes:
            return result

        # Final fallback: use sentence-level beats to satisfy minimum scene count.
        sentence_based = [s.strip() for s in original_sentences if s.strip()]
        if len(sentence_based) >= min_scenes:
            return sentence_based
        return result

    @staticmethod
    def _longest_scene_index(scenes: List[str]) -> int:
        return max(range(len(scenes)), key=lambda i: len(scenes[i].split()))
