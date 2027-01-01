"""Loudness outline of a recording for the call page (about 600 values from 0 to 1)."""

from __future__ import annotations

from typing import List


def waveform_peaks(audio_path: str, buckets: int = 600) -> List[float]:
    import numpy as np
    from faster_whisper.audio import decode_audio

    samples = np.abs(decode_audio(audio_path, sampling_rate=16000))
    if samples.size == 0:
        return []
    buckets = min(buckets, samples.size)
    edges = np.linspace(0, samples.size, buckets + 1, dtype=int)
    peaks = np.array([samples[a:b].max() for a, b in zip(edges[:-1], edges[1:], strict=True)])
    top = float(np.percentile(peaks, 99))  # one loud click must not flatten the rest of the outline
    return [round(min(float(p) / top, 1.0), 3) for p in peaks] if top > 0 else [0.0] * buckets
