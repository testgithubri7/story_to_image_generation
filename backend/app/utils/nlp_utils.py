from __future__ import annotations

import re
from functools import lru_cache
from typing import List

try:
    import nltk
    from nltk import sent_tokenize
except ModuleNotFoundError:  # pragma: no cover - environment-dependent fallback
    nltk = None
    sent_tokenize = None


@lru_cache(maxsize=1)
def ensure_nltk_resources() -> None:
    """
    Downloads required NLTK resources once per process.
    Quiet mode avoids noisy logs in production containers.
    """
    if nltk is None:
        return
    for resource in ("punkt", "punkt_tab"):
        try:
            nltk.data.find(f"tokenizers/{resource}")
        except LookupError:
            nltk.download(resource, quiet=True)


def tokenize_sentences(text: str) -> List[str]:
    ensure_nltk_resources()
    if sent_tokenize is not None:
        return [segment.strip() for segment in sent_tokenize(text) if segment.strip()]
    # Fallback keeps endpoint usable if NLTK is unavailable at runtime.
    return [segment.strip() for segment in re.split(r"(?<=[.!?])\s+", text) if segment.strip()]


def split_into_clauses(sentence: str) -> List[str]:
    """
    Clause-aware split used as a fallback to create additional visual beats.
    We only split on soft connectors to keep fragments semantically meaningful.
    """
    connectors = r"\s*(?:,\s+|;\s+|\s+and\s+|\s+but\s+|\s+then\s+|\s+while\s+)\s*"
    parts = [p.strip() for p in re.split(connectors, sentence, flags=re.IGNORECASE) if p.strip()]
    return parts if len(parts) > 1 else [sentence.strip()]
