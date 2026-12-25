# ADR-003. Show an extracted finding as supported only after the Evidence Linker anchors its quote

- Status: accepted (PA2, December 2026).
- Defended by: Nursultan Tursunbaev.

## Context

- FR-11 and FR-12: every displayed objection or next action cites transcript evidence with timestamps.
- FR-13: findings stay drafts until a person reviews them.
- NFR-5: >= 95% of draft findings are supported by the cited audio or checked transcript.
- FR-14: a reviewer verifies a finding by playing the audio at the cited segment.
- Risk R2 (unsupported findings) and the PoC: ASR errors changed words in 7 of 9 clips, so an
  extractor's quote may not match the transcript exactly.

## Options

| Option | For | Against |
|---|---|---|
| A. Trust the extractor output and show its quote as evidence | Simple; highest recall | A paraphrased or invented quote looks like evidence; NFR-5 cannot be guaranteed |
| B. Require a verbatim quote and anchor it automatically to transcript segments (ordered word overlap >= 0.8 within one or two adjacent segments); unanchored items are not shown as supported | Every supported item has timestamps for playback (FR-14); independent of the extraction method (keyword baseline now, a model later) | Loses some true findings when ASR splits or garbles the quote; threshold needs tuning on the gold set |
| C. Manual tagging only (no automatic extraction) | Highest precision | Does not meet the project goal of automatic analysis; too slow for managers |

## Decision

Option B. Extractors (Objection Detector, Action Extractor) must return the exact quote. The Evidence
Linker (`evidence_linker.py`) anchors it with an ordered-overlap score and returns the start and end times
or `None`. Items with `None` stay visible only as "unsupported draft" and are excluded from dashboard counts
until a reviewer fixes them. The threshold 0.8 is tuned on the gold set in Sprint 2 (BL-12, BL-14).

## Consequences

- Cost: about 8 h of annotation and tuning (part of BL-12, BL-14) and one extra review step for unsupported items.
- Limitation: recall falls when the transcript is wrong. In the PoC, the detector found 7 of 7 planted
  objections on manual transcripts but only 4 of 7 on whisper-small output, so Kazakh evidence links depend
  on the ASR decision in ADR-001.
- Benefit: NFR-5 becomes measurable per item, and PT-04 already checks anchoring and rejection.
