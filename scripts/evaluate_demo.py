"""Runs the real speech model on the ten synthetic demo calls and compares the drafts with the scripts.

    python scripts/evaluate_demo.py docs/mtr/results_demo_calls.md

A draft is correct when its type and category are in the script of the call, each at most once. The team wrote
the scripts and the keyword rules, so the result shows how the prototype behaves. It is not an accuracy estimate.
"""

from __future__ import annotations

import json
import platform
import sys
from collections import Counter
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "src" / "worker")]

from speech_worker.asr_adapter import AsrAdapter  # noqa: E402
from speech_worker.extraction import extract_findings  # noqa: E402

KIND = {"objection": "objections", "action": "next actions"}


def names(items: Counter) -> str:
    return ", ".join(sorted(f"{category}" for _, category in items.elements())) or "none"


def main(target: Path) -> None:
    demo = json.loads((ROOT / "demo" / "calls.json").read_text(encoding="utf-8"))
    asr = AsrAdapter()
    asr.load()
    rows, totals, seconds, audio = [], {}, 0.0, 0.0
    for call in demo["seeded"] + demo["live"]:
        language = call["language"]
        result = asr.transcribe(str(ROOT / ".local" / "demo_calls" / f"{call['recording_id']}.wav"),
                                language=None if language == "mixed" else language)
        recorded = datetime.fromisoformat(call["recorded_at"]).date()
        drafts = extract_findings(result.segments, recorded)
        found = Counter((d.type, d.category) for d in drafts)
        expected = Counter(tuple(item) for item in call["expected"])
        for kind in KIND:
            part = totals.setdefault((language, kind), Counter())
            part["expected"] += sum(n for (t, _), n in expected.items() if t == kind)
            part["found"] += sum(n for (t, _), n in (expected & found).items() if t == kind)
            part["false"] += sum(n for (t, _), n in (found - expected).items() if t == kind)
        unsupported = sum(d.evidence is None for d in drafts)
        ratio = result.processing_seconds / result.duration
        seconds, audio = seconds + result.processing_seconds, audio + result.duration
        rows.append(f"| {call['recording_id']} | {language} | {result.duration:.0f} | {ratio:.2f} "
                    f"| {names(expected)} | {names(expected - found)} | {names(found - expected)} | {unsupported} |")
        print(rows[-1], flush=True)

    lines = [
        "# Initial results on the synthetic demo calls", "",
        f"Created by `scripts/evaluate_demo.py` on {date.today():%d %B %Y}. Model: {asr.model_name}, CPU, "
        f"{platform.system()} {platform.machine()}.", "",
        "The team wrote these ten scripts and the keyword rules, and computer voices read the scripts. The numbers show how "
        "the prototype behaves. They are not an accuracy estimate for real calls (NFR-4 and NFR-5 need the team recordings).", "",
        "| Language | Drafts | In the scripts | Found | Missed | False |", "|---|---|---|---|---|---|",
    ]
    for (language, kind), n in sorted(totals.items(), key=lambda item: (item[0][1] != "objection", item[0][0] != "ru")):
        missed = n["expected"] - n["found"]
        lines.append(f"| {language} | {KIND[kind]} | {n['expected']} | {n['found']} | {missed} | {n['false']} |")
    lines += ["", f"Processing: {seconds:.0f} s for {audio:.0f} s of audio, {seconds / audio:.2f} s per second of audio "
              "(NFR-3 target: at most 1.0).", "",
              "| Call | Language | Length, s | Processing time / length | In the script | Missed | False | Without evidence |",
              "|---|---|---|---|---|---|---|---|", *rows, ""]
    target.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / ".local" / "results_demo_calls.md")
