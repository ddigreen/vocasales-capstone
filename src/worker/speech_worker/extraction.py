"""Runs the extractors on a transcript and anchors every draft with the Evidence Linker (ADR-003)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import List, Optional

from .action_extractor import ActionExtractor
from .asr_adapter import Segment
from .evidence_linker import Evidence, EvidenceLinker
from .objection_detector import ObjectionDetector


@dataclass(frozen=True)
class DraftFinding:
    type: str  # "objection" or "action"
    category: str
    quote: str
    evidence: Optional[Evidence]  # None means "unsupported": it is stored but never counted
    due_text: Optional[str] = None
    due_date: Optional[date] = None


def extract_findings(segments: List[Segment], recorded_on: date,
                     linker: Optional[EvidenceLinker] = None) -> List[DraftFinding]:
    linker = linker or EvidenceLinker()
    findings = [
        DraftFinding("objection", item.category, item.quote,
                     linker.link(item.quote, segments, prefer=item.segment_index))
        for item in ObjectionDetector().detect(segments)
    ]
    findings += [
        DraftFinding("action", item.category, item.quote,
                     linker.link(item.quote, segments, prefer=item.segment_index), item.due_text, item.due_date)
        for item in ActionExtractor().extract(segments, recorded_on)
    ]
    return findings
