# Component F. VocaSales Speech Worker proof of concept

**26 December 2026 · Dameli Taubasar · [Part B, commit 3344c28](https://github.com/ddigreen/vocasales-capstone/commit/3344c286d2d6eb9d5f61320c6a1673bc9df031ca)**

**Finding.** Giving Whisper the language reduced Kazakh word errors from 18 to 15 across
23 reference words. The system still found and timestamped only four of seven objections.
The team should keep language selection at upload and test other Kazakh models before
relying on the extracted objections.

## 1. Technical question

Can a local speech recognition model transcribe Russian, Kazakh and mixed sales conversations
fast enough to let a reviewer find a customer objection and replay the relevant passage?
The main risk is losing the words that signal an objection before the detector sees them.

## 2. Evaluation criteria

The [runner](../../src/worker/poc/run_asr_poc.py) applies the following checks.
The [requirements](A_srs.md) specify the larger evaluation needed for acceptance.

| Measure | PoC criterion | Interpretation |
|---|---|---|
| Word error rate (WER) | Russian ≤25%, Kazakh ≤30%. Report mixed speech separately. | Count word substitutions, deletions and insertions across each language, then divide by its reference word count. |
| Real-time factor (RTF) | Median ≤1.0 | Divide processing time by audio duration for each clip. A value below 1 means processing was faster than playback. |
| Segment timestamps | Every segment passes FR-8 validation. | Start times must be nonnegative and ordered. Each end must follow its start and fall within 0.05 seconds of the recording end or earlier. |
| Objections with evidence | At least 90% of the seven positive clips | Count a hit when the system finds an expected category and links a quote to a time span. With seven clips, the target requires all seven. |

The [scorer](../../src/worker/speech_worker/wer_scorer.py) normalizes Unicode, lowercases text,
maps Russian ё to е, replaces punctuation with spaces and collapses whitespace.

## 3. Experimental setup

- **Hardware and software.** Apple M1, 8 GB RAM, macOS, Python 3.11.3, faster-whisper 1.2.1
  and CTranslate2 4.9.4. Whisper `small` ran locally on the CPU with int8 weights, beam size 5
  and voice activity detection disabled.
- **Data.** The [manifest](../../src/worker/poc/manifest_synthetic.csv) contains nine synthetic
  clips totalling 40.1 seconds and 84 reference words. macOS voices Milena and Aru read the
  scripts. Seven clips contain a planned objection and two serve as negative examples.
  No customer audio was used.
- **Comparison.** The first run detected the language automatically. The second supplied
  Russian or Kazakh from the manifest. Mixed clips used automatic detection in both runs.
  The detector also processed the original scripts to isolate recognition errors.

[Run instructions](../../src/worker/poc/README.md) · [Automatic detection](../../src/worker/poc/manifest_synthetic_results.md) · [Language supplied](../../src/worker/poc/manifest_synthetic_results_forced.md)

## 4. Results

| Measure | Automatic detection | Language supplied | PoC outcome |
|---|---:|---:|---|
| Russian WER, 3 clips | 2/34 (5.9%) | 2/34 (5.9%) | Passed |
| Kazakh WER, 3 clips | 18/23 (78.3%) | 15/23 (65.2%) | Failed |
| Mixed WER, 3 clips | 17/27 (63.0%) | 17/27 (63.0%) | Report only |
| Median RTF | 0.591 | 0.465 | Passed on short clips |
| Valid segment timestamps | 13/13 | 13/13 | Passed |
| Objections detected and linked | 4/7 (57.1%) | 4/7 (57.1%) | Failed |
| Objections detected in reference scripts | 7/7 | 7/7 | Diagnostic |
| Unexpected detections | 1 | 1 | Diagnostic |

**Where the language hint helped.** On `kk2`, automatic detection selected Pashto (`ps`).
The transcript had seven errors against six words (116.7% WER). Insertions can push WER
above 100%. Supplying Kazakh reduced this to four errors (66.7%). This one clip accounts
for all three fewer errors. The model still rendered “уақыт” as “вақыт”, and the detector
missed the request to call next month.

**Where the pipeline lost objections.** Both runs linked the expected categories in `ru1`,
`ru2`, `kk1` and `mx3`. For example, the price objection in `ru1` links to 3.68–5.00 seconds.
The detector missed `kk2`, `kk3` and `mx1` in both runs but found them in the reference scripts.
These examples show how the keyword rules depend on the wording that survives transcription.

**Where the detector itself erred.** In `ru3`, the customer agreed to meet next week.
The detector treated “на следующей неделе” as a timing objection even on the correct script.
The extractor should distinguish a scheduled next step from resistance to a proposed date.

The counts above come from the [automatic JSON](../../src/worker/poc/manifest_synthetic_results.json)
and [language-supplied JSON](../../src/worker/poc/manifest_synthetic_results_forced.json).
Earlier estimates in [risk R1](C_risk_register.md) and [ADR-001](E_adr/ADR-001-local-asr-engine.md)
refer to a different run. This report uses only the two runs committed in Part B.

## 5. Automated tests

Part B ran `python -m pytest tests/python -q` in a temporary directory using the archived
`test_speech_worker.py` and the working copy of the [worker](../../src/worker/speech_worker/).
The output was `5 passed in 13.19s`. The test file is absent from commit `3344c28`, so a
checkout of that commit alone cannot repeat the pytest step.

[Commit 0286291](https://github.com/ddigreen/vocasales-capstone/commit/028629137802061685b292900f77bcc45056b433)
added [the test suite](../../tests/python/test_speech_worker.py). On `main` at that commit,
`python -m pytest tests/python -q` returned `5 passed in 3.22s` with PyAV 18.1.1.
PT-05 used the local Whisper model and the synthetic Russian clip `ru1.wav`.

| Test | What it checked |
|---|---|
| PT-01 | Word normalization, edit counts, corpus aggregation and empty references |
| PT-02 | Rejection of invalid segment timestamps |
| PT-03 | Detection of draft objections and quotes in all three language groups |
| PT-04 | Matching a quote to one or two segments and rejecting an unsupported quote |
| PT-05 | Real Whisper inference on one Russian clip with WER at or below 25% |

## 6. Design implications and limits

The prototype supports a reviewer locating selected passages. It misses too many objections
to count them reliably without review. Five passing software tests establish that specific
functions worked on the test cases. They do not establish accuracy on customer calls.

1. Keep the language hint and compare models through the existing adapter (BL-07).
   Require human correction of unreliable Kazakh and mixed transcripts before review (BL-10).
2. Preserve the [evidence requirement](E_adr/ADR-003-mandatory-evidence-linking.md).
   Add `ru3` as a regression case when improving the extractor (BL-13).
3. Evaluate speed on ten-minute recordings for NFR-3. Two short runs cannot separate the
   effect of language selection from changes in machine load. Test NFR-4 on manually
   transcribed team recordings with noise, multiple speakers and language switching.
4. Measure NFR-5 separately on at least 50 annotated findings. It asks whether at least
   95% of draft findings have supporting evidence. The 4/7 figure measures how many
   expected objections the system recovered, which answers a different question.

## 7. Follow-up experiment

The following steps are planned in the [backlog](B_backlog.md).

| Date | Owner | Action and decision rule |
|---|---|---|
| By 10 Jan 2027 | Diasbek Amangeldiyev | Collect at least 15 minutes of role-play audio per language with written consent from every speaker. |
| By 14 Jan 2027 | Nursultan Tursunbaev | Prepare manual transcripts, have a second team member check them and freeze the comparison set. |
| By 17 Jan 2027 | Dameli Taubasar | Compare small, medium, large-v3-turbo and a Kazakh fine-tuned model on the same recordings. Report word counts, WER and median RTF per language. |
| 17 Jan 2027 | Dameli Taubasar | Update ADR-001 with the model choice. If no Kazakh model meets both thresholds, retain mandatory correction and document the limitation. |
