"""Action Extractor: a transparent rule baseline for next actions (FR-12).

It marks a segment as a draft next action when it contains a cue for one of three kinds of step.
A due date is filled only from words inside the same segment; "next week" gives no exact day, so
only the words are kept. The side responsible is not guessed: without speaker labels (BL-23) the
rule cannot know who is speaking, so the reviewer sets it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Dict, List, Optional, Tuple

from .asr_adapter import Segment
from .objection_detector import _matches
from .wer_scorer import normalize

ACTION_CATEGORIES = ("send_info", "meeting", "follow_up", "other")

ACTION_CUES: Dict[str, List[str]] = {
    "send_info": ["отправьте", "отправлю", "отправим", "пришлите", "пришлю", "вышлите", "вышлю",
                  "подготовьте", "подготовлю", "жіберіңіз", "жіберемін", "жіберем"],
    "meeting": ["встреч", "встретимся", "демонстраци", "кездес"],
    "follow_up": ["созвон", "перезвон", "позвон", "свяжемся", "свяжитесь", "хабарлас", "қоңырау"],
}

_RU_DAYS = {"понедельник": 0, "вторник": 1, "сред": 2, "четверг": 3, "пятниц": 4, "суббот": 5, "воскресень": 6}
_KK_DAYS = {"дүйсенбі": 0, "сейсенбі": 1, "сәрсенбі": 2, "бейсенбі": 3, "жұма": 4, "сенбі": 5, "жексенбі": 6}
_MONTHS = ["январ", "феврал", "март", "апрел", "ма[яй]", "июн", "июл", "август", "сентябр", "октябр", "ноябр", "декабр"]

_RELATIVE = [(r"\bпослезавтра\b", 2), (r"\bзавтра\b", 1), (r"\bсегодня\b", 0), (r"\bертең\b", 1), (r"\bбүгін\b", 0)]
_VAGUE = [r"\b(?:на|до)\s+следующей\s+недел[еи]\b", r"\bв\s+следующем\s+месяце\b", r"\bчерез\s+неделю\b",
          r"\bкелесі\s+(?:аптада|айда)\b"]


@dataclass(frozen=True)
class DraftAction:
    category: str
    quote: str
    segment_index: int
    due_text: Optional[str] = None
    due_date: Optional[date] = None


class ActionExtractor:
    def extract(self, segments: List[Segment], recorded_on: date) -> List[DraftAction]:
        items: List[DraftAction] = []
        for index, seg in enumerate(segments):
            words = " ".join(normalize(seg.text))
            for category, cues in ACTION_CUES.items():
                if any(_matches(words, cue) for cue in cues):
                    due_text, due_date = find_due(seg.text, recorded_on)
                    items.append(DraftAction(category, seg.text.strip(), index, due_text, due_date))
                    break
        return items


def find_due(text: str, recorded_on: date) -> Tuple[Optional[str], Optional[date]]:
    """Return the exact words that state a deadline and the date they mean, if it is unambiguous."""
    for month, stem in enumerate(_MONTHS, start=1):
        m = re.search(rf"\b(?:(?:до|к)\s+)?(\d{{1,2}})(?:-?го)?\s+{stem}\w*", text, re.IGNORECASE)
        if m:
            return m.group(0), _next_date(int(m.group(1)), month, recorded_on)
    for stem, weekday in _RU_DAYS.items():
        m = re.search(rf"\b(?:до|к|в|во|на)\s+{stem}\w*", text, re.IGNORECASE)
        if m:
            return m.group(0), _next_weekday(weekday, recorded_on)
    for stem, weekday in _KK_DAYS.items():
        m = re.search(rf"\b{stem}\w*(?:\s+дейін)?", text, re.IGNORECASE)
        if m:
            return m.group(0), _next_weekday(weekday, recorded_on)
    for pattern, days in _RELATIVE:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            return m.group(0), recorded_on + timedelta(days=days)
    for pattern in _VAGUE:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            return m.group(0), None
    return None, None


def _next_weekday(weekday: int, after: date) -> date:
    return after + timedelta(days=(weekday - after.weekday() - 1) % 7 + 1)


def _next_date(day: int, month: int, after: date) -> Optional[date]:
    for year in (after.year, after.year + 1):
        try:
            candidate = date(year, month, day)
        except ValueError:
            continue
        if candidate >= after:
            return candidate
    return None
