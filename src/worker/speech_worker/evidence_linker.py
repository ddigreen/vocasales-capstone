"""Evidence Linker: anchors a draft item's quote to transcript timestamps (FR-11, NFR-5).

A quote is supported when at least `min_overlap` of its normalized words occur,
in order, inside one segment or two adjacent segments. Unsupported quotes return
None and the item must stay unconfirmed.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

from .asr_adapter import Segment
from .wer_scorer import normalize


@dataclass(frozen=True)
class Evidence:
    start: float
    end: float
    segment_indexes: tuple
    overlap: float


class EvidenceLinker:
    def __init__(self, min_overlap: float = 0.8):
        if not 0 < min_overlap <= 1:
            raise ValueError("min_overlap must be in (0, 1]")
        self.min_overlap = min_overlap

    def link(self, quote: str, segments: List[Segment], prefer: int = -1) -> Optional[Evidence]:
        """Anchor the quote. `prefer` is the segment the quote came from; it wins when the same
        words are spoken more than once, so the reviewer hears the right moment."""
        target = normalize(quote)
        if not target or not segments:
            return None
        best: Optional[Evidence] = None
        best_rank: tuple = ()
        windows = [(i,) for i in range(len(segments))] + [(i, i + 1) for i in range(len(segments) - 1)]
        for window in windows:
            words: List[str] = []
            for i in window:
                words.extend(normalize(segments[i].text))
            overlap = _ordered_overlap(target, words)
            if overlap < self.min_overlap:
                continue
            rank = (round(overlap, 3), window == (prefer,), -len(window))
            if best is None or rank > best_rank:
                best_rank = rank
                best = Evidence(segments[window[0]].start, segments[window[-1]].end, window, round(overlap, 3))
        return best


def _ordered_overlap(target: List[str], words: List[str]) -> float:
    """Share of target words found in order (longest common subsequence / target length)."""
    previous = [0] * (len(words) + 1)
    for t in target:
        current = [0]
        for j, w in enumerate(words, start=1):
            current.append(previous[j - 1] + 1 if t == w else max(previous[j], current[j - 1]))
        previous = current
    return previous[-1] / len(target)
