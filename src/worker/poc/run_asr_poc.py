"""PA2 proof of concept runner.

Technical question: can a local Whisper-family model transcribe Russian, Kazakh and
mixed sales phrases accurately and fast enough, with timestamps that can anchor
extracted objections to their source?

Usage (from the repository root):
    python src/worker/poc/run_asr_poc.py --manifest src/worker/poc/manifest_synthetic.csv
    python src/worker/poc/run_asr_poc.py --manifest src/worker/poc/manifest_team.csv --model small

Only rows with consent=yes are processed (NFR-8). Results are written next to the
manifest as <manifest>_results.json and <manifest>_results.md.
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from speech_worker import AsrAdapter, EvidenceLinker, ObjectionDetector, Segment, corpus_wer, wer  # noqa: E402

PASS_WER = {"ru": 0.25, "kk": 0.30}  # NFR-4 targets; mixed speech is reported only
PASS_RTF = 1.0                       # NFR-3 target: median real-time factor
PASS_ANCHOR = 0.9                    # share of planted objections detected and anchored


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--model", default="small")
    parser.add_argument("--force-language", action="store_true",
                        help="pass the manifest language to the model instead of auto-detection")
    args = parser.parse_args()

    manifest = Path(args.manifest)
    rows = list(csv.DictReader(manifest.open(encoding="utf-8")))
    adapter = AsrAdapter(model_size=args.model)
    detector, linker = ObjectionDetector(), EvidenceLinker()

    results, skipped = [], []
    for row in rows:
        if row["consent"].strip().lower() != "yes":
            skipped.append(row["clip_id"])
            continue
        audio = (manifest.parent / row["file"]).resolve()
        lang_hint = row["language"] if args.force_language and row["language"] in ("ru", "kk") else None
        tr = adapter.transcribe(str(audio), language=lang_hint)
        items = detector.detect(tr.segments)
        expected = {c for c in row["expected_category"].split("|") if c}
        anchored = []
        for item in items:
            ev = linker.link(item.quote, tr.segments)
            anchored.append({"category": item.category, "quote": item.quote,
                             "evidence": None if ev is None else [ev.start, ev.end]})
        hit = (not expected) or any(a["category"] in expected and a["evidence"] for a in anchored)
        # Same detector on the manual reference transcript, to separate ASR errors from detector errors.
        ref_items = detector.detect([Segment(0.0, tr.duration, row["reference"])])
        ref_hit = (not expected) or any(i.category in expected for i in ref_items)
        results.append({
            "clip_id": row["clip_id"], "language": row["language"], "source": row["source"],
            "detected_language": tr.language, "duration_s": round(tr.duration, 2),
            "processing_s": round(tr.processing_seconds, 2), "rtf": round(tr.real_time_factor, 3),
            "reference": row["reference"], "hypothesis": tr.text,
            "wer": round(wer(row["reference"], tr.text), 3),
            "segments": [[s.start, s.end, s.text] for s in tr.segments],
            "expected_category": sorted(expected), "items": anchored, "objection_hit": hit,
            "reference_items": [i.category for i in ref_items], "objection_hit_reference": ref_hit,
        })

    summary = summarize(results, args.model)
    summary["language_mode"] = "forced from manifest (mixed = auto)" if args.force_language else "auto-detect"
    suffix = "_results_forced" if args.force_language else "_results"
    out_json = manifest.with_name(manifest.stem + suffix + ".json")
    out_md = manifest.with_name(manifest.stem + suffix + ".md")
    out_json.write_text(json.dumps({"summary": summary, "clips": results, "skipped_without_consent": skipped},
                                   ensure_ascii=False, indent=2), encoding="utf-8")
    out_md.write_text(render_markdown(summary, results, skipped), encoding="utf-8")
    print(render_markdown(summary, results, skipped))
    return 0


def summarize(results, model):
    by_lang = {}
    for lang in sorted({r["language"] for r in results}):
        rs = [r for r in results if r["language"] == lang]
        by_lang[lang] = {
            "clips": len(rs),
            "corpus_wer": round(corpus_wer((r["reference"], r["hypothesis"]) for r in rs), 3),
            "target": PASS_WER.get(lang),
        }
        t = by_lang[lang]["target"]
        by_lang[lang]["pass"] = None if t is None else by_lang[lang]["corpus_wer"] <= t
    planted = [r for r in results if r["expected_category"]]
    anchor_rate = sum(r["objection_hit"] for r in planted) / len(planted) if planted else None
    anchor_rate_ref = sum(r["objection_hit_reference"] for r in planted) / len(planted) if planted else None
    false_items = sum(1 for r in results for i in r["items"] if i["category"] not in r["expected_category"])
    median_rtf = statistics.median(r["rtf"] for r in results) if results else None
    return {
        "model": f"faster-whisper {model} int8 CPU",
        "wer_by_language": by_lang,
        "median_rtf": median_rtf, "rtf_pass": None if median_rtf is None else median_rtf <= PASS_RTF,
        "objection_anchor_rate": anchor_rate,
        "anchor_pass": None if anchor_rate is None else anchor_rate >= PASS_ANCHOR,
        "planted_objections": len(planted),
        "objection_rate_on_reference": anchor_rate_ref,
        "unexpected_items": false_items,
        "audio_seconds": round(sum(r["duration_s"] for r in results), 1),
        "segments_valid": True,  # AsrAdapter raises if any timestamp is invalid
    }


def render_markdown(summary, results, skipped):
    lines = ["# PoC results", "", f"Model: {summary['model']}; language: {summary['language_mode']}", "",
             "| Language | Clips | Corpus WER | Target | Pass |", "|---|---|---|---|---|"]
    for lang, s in summary["wer_by_language"].items():
        target = "report only" if s["target"] is None else f"<= {s['target']:.0%}"
        verdict = "-" if s["pass"] is None else ("yes" if s["pass"] else "no")
        lines.append(f"| {lang} | {s['clips']} | {s['corpus_wer']:.1%} | {target} | {verdict} |")
    lines += ["", f"Median real-time factor: {summary['median_rtf']} (target <= {PASS_RTF}; pass: {summary['rtf_pass']})",
              f"Planted objections detected and anchored: {summary['objection_anchor_rate']} "
              f"(target >= {PASS_ANCHOR}; pass: {summary['anchor_pass']})",
              f"Same detector on the manual reference transcripts: {summary['objection_rate_on_reference']}",
              f"Items outside the expected category (false detections): {summary['unexpected_items']}",
              f"Total audio: {summary['audio_seconds']} s in {len(results)} clips",
              f"All segment timestamps valid: {summary['segments_valid']}", "",
              "| Clip | Lang | Detected | RTF | WER | Hypothesis | Objections (evidence s) |",
              "|---|---|---|---|---|---|---|"]
    for r in results:
        items = "; ".join(f"{i['category']} {i['evidence']}" for i in r["items"]) or "none"
        lines.append(f"| {r['clip_id']} | {r['language']} | {r['detected_language']} | {r['rtf']} | "
                     f"{r['wer']:.0%} | {r['hypothesis']} | {items} |")
    if skipped:
        lines += ["", f"Skipped without consent: {', '.join(skipped)}"]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    raise SystemExit(main())
