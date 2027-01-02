"""Objection Detector: a transparent keyword baseline for the PoC (FR-11).

It marks a segment as a draft objection when it contains a cue word for one of
the six categories. Every draft item keeps the exact quote that triggered it,
so the Evidence Linker can anchor it to a timestamp. This is a baseline, not
the final extraction method.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

from .asr_adapter import Segment
from .wer_scorer import normalize

CATEGORIES = ("price", "timing", "fit", "competitor", "no_need", "other")

# Cue stems in Russian (ru) and Kazakh (kk). A cue matches the start of a word.
CUES: Dict[str, List[str]] = {
    "price": ["дорог", "цена", "цену", "цены", "цене", "ценой", "ценник", "скидк", "бюджет", "қымбат", "баға", "жеңілдік"],
    "timing": ["позже", "потом", "не сейчас", "следующ", "кейін", "уақыт жоқ"],
    "fit": ["не подход", "не нужн функц", "сәйкес емес", "келмейді"],
    "competitor": ["конкурент", "у других", "басқа компания", "бәсекелес"],
    "no_need": ["не нужно", "не нужен", "керек емес", "қажет емес"],
}

# "Next week" postpones a decision only when no step is agreed. In PoC clip ru3 the customer accepted
# a meeting "на следующей неделе", and the first version reported it as a timing objection.
WEAK_TIMING_CUES = ("следующ",)
AGREED_STEP_CUES = ("встреч", "созвон", "договорились")


@dataclass(frozen=True)
class DraftItem:
    category: str
    quote: str
    status: str = "draft"  # never "reviewed" until a person confirms it (FR-13)
    segment_index: int = -1


class ObjectionDetector:
    def detect(self, segments: List[Segment]) -> List[DraftItem]:
        items: List[DraftItem] = []
        for index, seg in enumerate(segments):
            words = " ".join(normalize(seg.text))
            agreed_step = any(_matches(words, cue) for cue in AGREED_STEP_CUES)
            for category, cues in CUES.items():
                hits = [cue for cue in cues if _matches(words, cue)]
                if agreed_step:
                    hits = [cue for cue in hits if cue not in WEAK_TIMING_CUES]
                if hits:
                    items.append(DraftItem(category=category, quote=seg.text.strip(), segment_index=index))
                    break
        return items


def _matches(words: str, cue: str) -> bool:
    cue_words = " ".join(normalize(cue))
    padded = " " + words
    return (" " + cue_words) in padded
