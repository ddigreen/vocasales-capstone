"""Speech Worker components used by the PA2 proof of concept.

Component names match the architecture diagrams in docs/pa2/D_architecture.md:
ASR Adapter, WER Scorer, Objection Detector and Evidence Linker.
"""

from .asr_adapter import AsrAdapter, Segment, Transcript, validate_segments
from .evidence_linker import EvidenceLinker, Evidence
from .objection_detector import ObjectionDetector, DraftItem
from .wer_scorer import normalize, word_errors, wer, corpus_wer

__all__ = [
    "AsrAdapter", "Segment", "Transcript", "validate_segments",
    "EvidenceLinker", "Evidence",
    "ObjectionDetector", "DraftItem",
    "normalize", "word_errors", "wer", "corpus_wer",
]
