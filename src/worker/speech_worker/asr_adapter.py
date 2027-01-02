"""ASR Adapter: wraps a local Whisper-family model (faster-whisper).

The adapter returns a Transcript with timestamped segments. Segment timestamps
are validated (FR-8): 0 <= start < end <= duration. The model is loaded lazily,
so the validation logic can be tested without downloading a model.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Callable, Iterable, List, Optional


@dataclass(frozen=True)
class Segment:
    start: float
    end: float
    text: str


@dataclass
class Transcript:
    language: str
    language_probability: float
    duration: float
    segments: List[Segment] = field(default_factory=list)
    model_name: str = ""
    processing_seconds: float = 0.0

    @property
    def text(self) -> str:
        return " ".join(s.text.strip() for s in self.segments).strip()

    @property
    def real_time_factor(self) -> float:
        """Processing seconds divided by audio seconds (NFR-3)."""
        if self.duration <= 0:
            raise ValueError("duration must be positive")
        return self.processing_seconds / self.duration


def validate_segments(segments: Iterable[Segment], duration: float) -> List[Segment]:
    """Return the segments if every timestamp is valid, otherwise raise ValueError."""
    result = list(segments)
    if duration <= 0:
        raise ValueError("duration must be positive")
    tolerance = 0.05  # decoders may round the last end time slightly past the file length
    previous_start = -1.0
    for i, seg in enumerate(result):
        if not (0 <= seg.start < seg.end <= duration + tolerance):
            raise ValueError(f"segment {i} has invalid times {seg.start}-{seg.end} for duration {duration}")
        if seg.start < previous_start:
            raise ValueError(f"segment {i} starts before the previous segment")
        previous_start = seg.start
    return result


def _trim_end(end: float, duration: float) -> float:
    """Whisper may round the last end time up to a whole second, past the end of the file.
    Up to one second is trimmed; a larger error stays and is rejected by validate_segments."""
    return round(min(end, duration), 2) if end - duration <= 1.0 else round(end, 2)


class AsrAdapter:
    """Transcribes one audio file with faster-whisper on the local machine."""

    def __init__(self, model_size: str = "small", device: str = "cpu", compute_type: str = "int8"):
        self.model_size = model_size
        self.device = device
        self.compute_type = compute_type
        self._model = None

    def load(self):
        if self._model is None:
            from faster_whisper import WhisperModel  # imported lazily on purpose

            options = {"device": self.device, "compute_type": self.compute_type}
            try:  # a downloaded model needs no internet connection
                self._model = WhisperModel(self.model_size, local_files_only=True, **options)
            except Exception:  # the first run downloads the model
                self._model = WhisperModel(self.model_size, **options)
        return self._model

    @property
    def model_name(self) -> str:
        return f"faster-whisper-{self.model_size}-{self.compute_type}"

    def transcribe(self, audio_path: str, language: Optional[str] = None,
                   on_progress: Optional[Callable[[float], None]] = None) -> Transcript:
        model = self.load()
        started = time.perf_counter()
        segments_iter, info = model.transcribe(audio_path, language=language, beam_size=5, vad_filter=False)
        raw = []
        for s in segments_iter:  # the decoder works lazily, so each step is real progress
            if s.text.strip():
                raw.append(Segment(round(s.start, 2), _trim_end(s.end, info.duration), s.text.strip()))
            if on_progress:
                on_progress(min(s.end / info.duration, 1.0))
        elapsed = time.perf_counter() - started
        segments = validate_segments(raw, info.duration)
        return Transcript(
            language=info.language,
            language_probability=float(info.language_probability),
            duration=float(info.duration),
            segments=segments,
            model_name=self.model_name,
            processing_seconds=elapsed,
        )
