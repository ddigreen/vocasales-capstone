"""WER Scorer: word error rate with published normalization rules (NFR-4).

WER = (substitutions + deletions + insertions) / reference words.
Normalization: lower case, "ё" -> "е", punctuation removed, whitespace collapsed.
Corpus WER sums errors and reference words before dividing (micro average).
"""

from __future__ import annotations

import re
import unicodedata
from typing import Iterable, List, Tuple

_PUNCT = re.compile(r"[^\w\s]", re.UNICODE)
_SPACE = re.compile(r"\s+")


def normalize(text: str) -> List[str]:
    text = unicodedata.normalize("NFC", text).lower().replace("ё", "е")
    text = _PUNCT.sub(" ", text).replace("_", " ")
    text = _SPACE.sub(" ", text).strip()
    return text.split(" ") if text else []


def word_errors(reference: str, hypothesis: str) -> Tuple[int, int]:
    """Return (edit distance in words, number of reference words)."""
    ref, hyp = normalize(reference), normalize(hypothesis)
    previous = list(range(len(hyp) + 1))
    for i, r in enumerate(ref, start=1):
        current = [i] + [0] * len(hyp)
        for j, h in enumerate(hyp, start=1):
            current[j] = min(
                previous[j] + 1,          # deletion
                current[j - 1] + 1,       # insertion
                previous[j - 1] + (r != h),  # substitution or match
            )
        previous = current
    return previous[-1], len(ref)


def wer(reference: str, hypothesis: str) -> float:
    errors, n = word_errors(reference, hypothesis)
    if n == 0:
        raise ValueError("WER is undefined for an empty reference")
    return errors / n


def corpus_wer(pairs: Iterable[Tuple[str, str]]) -> float:
    total_errors = total_words = 0
    for ref, hyp in pairs:
        e, n = word_errors(ref, hyp)
        total_errors += e
        total_words += n
    if total_words == 0:
        raise ValueError("corpus WER is undefined without reference words")
    return total_errors / total_words
