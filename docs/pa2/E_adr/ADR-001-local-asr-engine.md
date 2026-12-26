# ADR-001. Run speech recognition locally with a Whisper-family model behind an ASR Adapter

- Status: accepted (PA2, December 2026); the Kazakh model choice is revisited at the end of Sprint 1.
- Defended by: Dameli Taubasar.

## Context

- NFR-8 requires that only authorized recordings are processed and that no personal data leaves the
  controlled environment without a basis. Sales calls contain customer names, prices and phone numbers.
- NFR-4 requires corpus WER <= 25% for Russian and <= 30% for Kazakh, reported separately, with mixed
  speech reported on its own.
- NFR-3 requires a median real-time factor <= 1.0 on the reference host (Apple M1, 8 GB, CPU).
- FR-8 requires segment timestamps for evidence links (FR-11, FR-12, FR-14).
- Budget: the team has no paid cloud budget; R4 in the risk register prices a cloud fallback.

## Options

| Option | For | Against |
|---|---|---|
| A. Local Whisper-family model via faster-whisper (CTranslate2, int8) | Audio stays on the team's host (NFR-8); segment timestamps built in (FR-8); multilingual including Kazakh; open weights, no per-minute cost | Kazakh WER was 69.6-73.9% in the first run and 65.2-78.3% in the [26 December 2026 run](../F_poc_report.md). Both exceeded the 30% limit (NFR-4). Larger models are slower on CPU (R4). |
| B. Cloud ASR API (for example OpenAI whisper-1 at USD 0.006/min) | No local compute; simple integration | Recordings leave the controlled environment (conflicts with NFR-8 unless a data processing agreement exists); per-minute cost; whisper-1 shutdown announced for Feb 2027 (R8) |
| C. A Kazakh-specific open model only | Possibly better Kazakh WER | Weak on Russian and code-switching; a second model needed anyway; less tooling for timestamps |

## Decision

Option A. The worker calls ASR through one interface, `AsrAdapter.transcribe(path, language)`, which
returns a `Transcript` with validated segments and the model name. The language is passed from the
upload (FR-6) because the PoC showed that automatic detection labelled Kazakh clip `kk2` as Pashto (`ps`).
Option C is kept as a candidate model **behind the same adapter**: in Sprint 1 (BL-07) the team compares
whisper medium, large-v3-turbo and a Kazakh fine-tuned checkpoint on team recordings, and routes each
language to the model that meets NFR-4 within NFR-3.

## Consequences

- Cost: model download and local compute; large-v3 needs about 3 GB of disk and more RAM than the
  8 GB reference host may comfortably give (to be measured in BL-07).
- Limitation: with the small model, Kazakh does not meet NFR-4 (PoC). If no local model passes, the scope
  of the Kazakh claim narrows (risk R1 response) and Kazakh transcripts require correction before review.
- The adapter isolates the model choice, so changing the model affects one file and the tests PT-02, PT-05.
