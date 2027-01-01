# AI use log

Required by the Capstone Project syllabus: every use of generative AI is disclosed in the assignment's
AI Use Statement, and the prompts are kept here. Add one entry per session.

## 2026-12-21. PA2 package (Claude, Anthropic; Claude Code desktop application)

Requested by: Diasbek Amangeldiyev.

Prompts by the team member (translated from Russian where needed):

1. Attached `PA2 Assignment Specification_1.pdf`: "do it" (сделай).
2. Answers to the assistant's questions: use the existing repository `sales-analytics-stt` and YouTrack;
   13 h per week per member (syllabus figure); proof of concept with a real Whisper model on recordings;
   dates derived from the syllabus.

What the assistant produced:

- `docs/pa2/` components A-I, the diagram script and figures.
- Proof-of-concept code `src/worker/speech_worker/`, `src/worker/poc/`, tests `tests/python/`.
- The PoC runs (whisper small, synthetic clips generated with macOS voices) and their result files.
- Drafts of the PA2 report (IEEE template) and the nine slides (course template).

Sources the assistant consulted: the team's Project Sketch worksheet, PA1 poster, introduction, the
diploma research and design materials in the diploma repository
(https://github.com/ddigreen/sales-analytics-stt), the course syllabus; for prices and rates:
stat.gov.kz (average wage, information and communication, 2025), nationalbank.kz (USD/KZT, 26 Nov 2026),
the OpenAI whisper-1 pricing page.

## 2026-12-25. PA2 slides, separate repository and first commits (same assistant)

Requested by: Diasbek Amangeldiyev. Prompts: explain what was done and what to submit; push a couple of
commits from my account; create a separate repository for the Capstone Project and push there. The assistant
corrected slides 6 and 9, created this repository and, on this request, committed and pushed the README, the
SRS draft and this log with the account of Diasbek Amangeldiyev. The files were drafted on 2026-12-21; the
commit dates show when they were added to the repository.

Team review: (each member adds the date and what was checked or changed)

- Dameli Taubasar:
- Diasbek Amangeldiyev:
- Nursultan Tursunbaev:

## 2026-12-25. PA2 ADR-003 (OpenAI Codex)

Codex copied ADR-003 from the PA2 archive and compared its evidence-linking rule with the SRS,
the archived Evidence Linker code and risk R2.

## 2026-12-26. PA2 risk register and ADR-001 (OpenAI Codex)

Codex copied the risk register and ADR-001 from the PA2 archive, checked the nine expected costs and their total, and compared the Kazakh error rates with the archived PoC report. The PoC was not rerun.

## 2026-12-26. SRS correction and backlog (Claude)

Requested by: Diasbek Amangeldiyev. Claude reviewed the pushed components and found two errors in its own
drafts: NFR-8 did not state where audio is processed, although ADR-001 relies on it, and the PoC text named
the detected language of clip kk2 as Persian instead of Pashto (code ps). Claude corrected NFR-8 and, on
request, committed and pushed the correction and the backlog with the account of Diasbek Amangeldiyev.

## 2026-12-26. PA2 Speech Worker PoC (OpenAI Codex)

Codex copied the worker and runner from the archive, generated nine synthetic clips and ran Whisper small locally in both modes. All five archived tests passed against the working copy in a temporary test directory. Kazakh WER was 78.3% in auto mode and 65.2% with a language hint. Both runs anchored 4 of 7 objections. Both measures missed their targets.

## 2026-12-26. PA2 Component F (OpenAI Codex)

Codex updated the PoC report from the two Part B result files in commit 3344c28,
recalculated word errors and median processing factors, and distinguished the short
synthetic tests from the acceptance criteria. No new inference run was performed.

## 2026-12-26. Architecture diagrams and ADR-002 (Claude)

Requested by: Diasbek Amangeldiyev. Claude checked the diagrams and ADR-002 against the SRS and the worker code,
removed a wrong reference to NFR-3 from ADR-002 and, on request, committed and pushed both components with the
account of Diasbek Amangeldiyev.

## 2026-12-26. PA2 PoC tests and traceability (OpenAI Codex)

Codex added PT-01 through PT-05 from the archive and checked all 29 traceability rows against the SRS and backlog.
Codex generated nine synthetic clips. PT-05 failed with PyAV 19.1.0, then all five tests passed locally with PyAV 16.1.0.

## 2026-12-26. Plan, standards mapping and PA2 index (Claude)

Requested by: Diasbek Amangeldiyev. Claude replaced the PA2 date estimated from the syllabus with the LMS deadline
(25 December 2026), marked the later course dates as provisional, updated the PA2 index and, on request, committed
and pushed components G and I with the account of Diasbek Amangeldiyev.

## 2026-12-26. PA2 ADR-001 and PoC test status (OpenAI Codex)

Codex corrected the language label for kk2, distinguished the two Kazakh WER ranges,
checked all 18 links and ran the repository tests on main at 0286291 (5 passed in 3.22s).

## 2026-12-26. PA2 PyAV pin and test identifiers (OpenAI Codex)

Codex pinned PyAV to 16.1.0 and clarified the test identifiers. In a fresh virtual environment,
Codex generated nine synthetic clips and ran all five prototype tests. All passed, including PT-05.

## 2027-01-02. Prototype for the Midterm Review (Claude, Anthropic; Claude Code desktop application)

Requested by: Diasbek Amangeldiyev. Prompts (translated from Russian): "what does the LMS say to do next, build a
prototype?"; "make a complete, good prototype that shows the whole idea of our project, do your best".

What the assistant produced: the API Service, the Web App, the database schema, the job queue and the other new modules
of the Speech Worker, the demo data and call scripts, the scripts in `scripts/`, the tests in `tests/system/`, the
README instructions and `docs/mtr/`. It also changed the objection rules, the Evidence Linker and the ASR Adapter from
PA2. The reasons are in `docs/mtr/progress.md`.

What the assistant checked: 80 automated tests, the main scenario in a browser, ten synthetic calls and the nine PA2
clips with the real Whisper model. Three expected next actions were missing in `demo/calls.json` and were added after the
first measurement (DEMO-07, DEMO-08, LIVE-KK). The published table uses the complete list.

Team review: (each member adds the date and what was checked or changed)

- Dameli Taubasar:
- Diasbek Amangeldiyev:
- Nursultan Tursunbaev:
