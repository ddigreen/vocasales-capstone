"""Creates the synthetic demo calls from demo/calls.json with the macOS voices Milena (ru) and Aru (kk).

Both speakers use one voice; the customer is made lower by resampling. The result is synthetic speech.
It shows how the system works and says nothing about accuracy on real calls.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / ".local" / "demo_calls"
RATE = 16000
CUSTOMER_STRETCH = 1.16  # longer and lower
KAZAKH = re.compile("[әғқңөұүһі]", re.IGNORECASE)


def say(text: str, voice: str, rate: int, target: Path) -> np.ndarray:
    subprocess.run(["say", "-v", voice, "-r", str(rate), "--file-format=WAVE", f"--data-format=LEI16@{RATE}",
                    "-o", str(target), text], check=True)
    with wave.open(str(target)) as f:
        return np.frombuffer(f.readframes(f.getnframes()), dtype="<i2").astype(np.float32)


def render(call: dict, folder: Path) -> Path:
    pause = np.zeros(int(0.45 * RATE), dtype=np.float32)
    parts = [pause]
    with tempfile.TemporaryDirectory() as tmp:
        for i, (speaker, text) in enumerate(call["lines"]):
            # A Kazakh voice reads Kazakh and mixed calls, as in the PoC clips.
            voice = "Aru" if call["language"] != "ru" or KAZAKH.search(text) else "Milena"
            customer = speaker == "C"
            sound = say(text, voice, 195 if customer else 172, Path(tmp) / f"{i}.wav")
            if customer:
                positions = np.arange(0, len(sound) - 1, 1 / CUSTOMER_STRETCH)
                sound = np.interp(positions, np.arange(len(sound)), sound).astype(np.float32)
            parts += [sound, pause]
    samples = np.clip(np.concatenate(parts), -32768, 32767).astype("<i2")
    target = folder / f"{call['recording_id']}.wav"
    with wave.open(str(target), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(samples.tobytes())
    return target


def main() -> None:
    if sys.platform != "darwin":
        sys.exit("The demo voices exist only on macOS. Copy .local/demo_calls from a teammate or upload your own "
                 "recordings made with written consent.")
    OUT.mkdir(parents=True, exist_ok=True)
    calls = json.loads((ROOT / "demo" / "calls.json").read_text(encoding="utf-8"))
    for call in calls["seeded"] + calls["live"]:
        target = OUT / f"{call['recording_id']}.wav"
        if not target.exists():
            render(call, OUT)
        with wave.open(str(target)) as f:
            print(f"{target.relative_to(ROOT)}  {f.getnframes() / RATE:.1f} s")


if __name__ == "__main__":
    main()
