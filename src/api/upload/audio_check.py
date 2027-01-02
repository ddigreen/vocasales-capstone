"""Checks that an uploaded file really is WAV or MP3 audio. The file name is not trusted."""

from __future__ import annotations

from typing import BinaryIO, Optional, Tuple


def inspect_audio(source: BinaryIO) -> Optional[Tuple[str, float]]:
    """Return (extension, duration in seconds), or None when the file is not WAV or MP3."""
    import av

    source.seek(0)
    head = source.read(12)
    source.seek(0)
    is_wav = head[:4] == b"RIFF" and head[8:12] == b"WAVE"
    is_mp3 = head[:3] == b"ID3" or (len(head) > 1 and head[0] == 0xFF and head[1] & 0xE0 == 0xE0)
    if not (is_wav or is_mp3):
        return None
    try:
        with av.open(source, mode="r", format="wav" if is_wav else "mp3") as container:
            if not container.streams.audio:
                return None
            stream = container.streams.audio[0]
            if stream.duration and stream.time_base:
                duration = float(stream.duration * stream.time_base)
            else:
                duration = (container.duration or 0) / av.time_base
    except (av.error.FFmpegError, ValueError, OSError):
        return None
    finally:
        source.seek(0)
    return ("wav" if is_wav else "mp3", duration) if duration > 0 else None
