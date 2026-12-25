# Component A. Software Requirements Specification (SRS)

Project: VocaSales, a sales analytics system based on structured data and speech-to-text technology.
Team: Dameli Taubasar, Diasbek Amangeldiyev, Nursultan Tursunbaev. Version: PA2, December 2026.

## 1. Purpose and scope

VocaSales imports CRM deal records from CSV and authorized prerecorded sales calls, transcribes Russian,
Kazakh and mixed speech with a local Whisper-family model, extracts sales objections and next actions as
draft findings linked to timestamped evidence, lets a person review them, and reports sales metrics.
The rough requirements R1-R12 of the Project Sketch are rewritten below as testable requirements.
The structure follows ISO/IEC/IEEE 29148 (see `docs/pa2/I_standards_ai.md`).

## 2. Users and external systems

| User or system | Goals (Project Sketch 1) | Covered by |
|---|---|---|
| Sales representative | Upload an authorized call; check the transcript of an assigned call; correct an objection or next action using the recording | FR-5, FR-6, FR-7, FR-8, FR-10, FR-13, FR-14 |
| Sales manager | Review the team's findings; verify timestamps for disputed claims; filter team deal results by period and outcome | FR-2, FR-11, FR-12, FR-13, FR-14, FR-15 |
| Analyst | Filter permitted deal and call records; compare counts and win rates across segments; export reports with metric definitions | FR-15, FR-16, FR-17 |
| Administrator | Manage user access; set recording retention; process authorized deletion requests | FR-1, FR-18 |
| External CRM | Export authorized deal rows with explicit deal IDs, outcome and close date | FR-3, FR-4, FR-5 |
| External audio source | Provide authorized WAV or MP3 recordings with identifiers and recording time | FR-6 |

## 3. Functional requirements (20)

Priorities use MoSCoW. Every acceptance criterion is a pass/fail condition; the test identifiers are
defined in the verification column of the traceability table (`docs/pa2/H_traceability.md`).

| ID | Priority | Requirement | Acceptance criterion | Test ID | Sketch |
|---|---|---|---|---|---|
| FR-1 | Must | The system authenticates users and applies the permission matrix of the four roles: sales representative, sales manager, analyst and administrator. | An unauthenticated API request returns 401. For each role, the permission-matrix test calls every endpoint; a forbidden action on a visible object returns 403. All cases pass. | T-FR-01 | R1 |
| FR-2 | Must | The system limits data to the user's scope: a representative sees own calls, a manager and an analyst see their team, an administrator sees no call content. | With a two-team fixture, a request for an object outside the user's scope returns 404 and list endpoints return only in-scope rows (0 foreign rows). | T-FR-02 | R1 |
| FR-3 | Must | A sales manager imports deal records from a CRM CSV export that follows the documented schema (deal_id, representative, outcome, amount, currency, close_date). | 100 valid rows are applied in one transaction. A file with one invalid row is rejected as a whole, and the response lists the row number and error code. | T-FR-03 | R2 |
| FR-4 | Must | Importing the same CSV file again does not create duplicate deals. | Importing the 100-row fixture twice leaves exactly 100 deals; a changed row updates the existing deal and records the change in the audit log. | T-FR-04 | R2 |
| FR-5 | Must | Each uploaded call is linked to exactly one existing deal through an explicit deal ID; the system never guesses the link. | Upload with an unknown deal ID, a deal of another team or no deal ID is rejected with 422; a valid upload stores exactly one deal_id. | T-FR-05 | R3 |
| FR-6 | Must | A sales representative uploads an authorized WAV or MP3 recording with its consent record, recording ID, recording time and spoken language, and the call is queued for background processing. | After the upload completes, a valid 10-minute file returns job_id and status queued within 2 s. Files over 50 MB or 30 min, other formats and uploads without a consent record are rejected with 422. | T-FR-06 | R4 |
| FR-7 | Must | The system shows the processing status of each call (queued, processing, completed, failed) and retries a failed job at most twice. | A job that fails twice and then succeeds ends as completed with attempts = 3; a job that fails three times ends as failed with the error reason shown; no job runs a fourth time. | T-FR-07 | R5 |
| FR-8 | Must | The system produces a transcript with timestamped segments and stores the language, model name and processing time. | For each completed job every segment satisfies 0 <= start < end <= duration (+0.05 s), the transcript stores language and model name, and an invalid segment makes the job fail. | T-FR-08, PT-02, PT-05 | R6 |
| FR-9 | Should | The system labels anonymous speakers (Speaker A, Speaker B) and lets a reviewer correct a label. | On a two-speaker test call both labels appear; a corrected label is saved as a new transcript version; no real name or role is assigned automatically. | T-FR-09 | - |
| FR-10 | Must | A reviewer corrects transcript text; each correction creates a new transcript version and keeps the previous one. | After two edits the call has versions 1, 2 and 3, version 1 is unchanged, and evidence links that pointed to edited segments are marked for re-review. | T-FR-10 | R6 |
| FR-11 | Must | The system extracts sales objections in six categories (price, timing, fit, competitor, no need, other) as draft items, each citing transcript evidence with timestamps. | Every displayed objection has at least one evidence span inside the same call and transcript version; an item whose quote cannot be anchored is not shown as supported. | T-FR-11, PT-03, PT-04 | R7 |
| FR-12 | Must | The system extracts next actions (action, responsible side, due date if stated) as draft items with transcript evidence. | Every displayed next action has an evidence span; a due date is filled only when the date occurs in the cited evidence, otherwise it is empty. | T-FR-12 | R7 |
| FR-13 | Must | An authorized reviewer confirms, corrects or rejects each draft item; items remain drafts until a person reviews them. | No item reaches the state confirmed without a review event; each review event stores actor, time, old and new value; a stale update returns 409. | T-FR-13, PT-03 | R8 |
| FR-14 | Must | Selecting an evidence link plays the call audio from the start of the cited segment. | In the UI test, selecting an evidence link starts playback within 0.5 s of the segment start time. | T-FR-14 | R7 |
| FR-15 | Must | The dashboard shows deal counts, win rate and objection counts, filtered by period, representative, outcome and call language. | On the fixed 20-deal fixture the dashboard values equal the hand-calculated values for 6 filter combinations; a filter with no eligible deals shows 'not available' instead of 0%. | T-FR-15 | R9 |
| FR-16 | Should | An analyst searches permitted transcripts by keyword and filters the call list by date, language and status. | A known keyword returns all 5 matching fixture calls and 0 calls outside the user's scope; combined filters return the expected subset. | T-FR-16 | - |
| FR-17 | Must | An analyst exports the filtered dashboard data as CSV with metric definitions, filters and data version. | The exported file matches the on-screen values for the active filters, includes the definitions header, and cells starting with =, +, - or @ are neutralized. | T-FR-17 | R10 |
| FR-18 | Must | An administrator sets the retention period and processes a deletion request for a call; the audio, all transcript versions and extracted items are removed. | Within 24 h of a deletion request, no audio object, transcript or item of the call can be read through API or storage; a content-free audit entry remains; calls older than the retention period are deleted by the same job. | T-FR-18 | - |
| FR-19 | Could | A read-only connector imports deals directly from a live CRM. | With a sandbox CRM account, a synchronization imports the same deals as the CSV path and a repeated run creates no duplicates. | T-FR-19 | - |
| FR-20 | Won't | The system writes results back to the CRM automatically. | Not built in this course. Test confirms the API exposes no CRM write endpoint and the worker has no CRM credentials. | T-FR-20 | - |

## 4. Non-functional requirements (9)

| ID | Type | Priority | Requirement | Measurable acceptance criterion | Test ID | Sketch |
|---|---|---|---|---|---|---|
| NFR-1 | Performance | Must | Dashboard response time. | With 10,000 synthetic deals and 1,000 calls on the reference host (4 vCPU, 8 GB RAM), p95 dashboard API response <= 2 s over 100 requests at concurrency 5. | T-NFR-01 | - |
| NFR-2 | Usability | Must | Task completion without help. | At least 4 of 5 test users finish the three fixed tasks (open a call, confirm an objection from its audio, filter the dashboard) without help within 10 min in total. | T-NFR-02 | - |
| NFR-3 | Performance | Should | Transcription processing time. | On the reference host (Apple M1, 8 GB, CPU int8) the median real-time factor is <= 1.0 for 10-minute recordings; model, hardware and audio length are reported. | T-NFR-03, PT-05 | - |
| NFR-4 | Accuracy | Must | Transcription accuracy by language. | On the frozen team test set with manual transcripts, corpus WER <= 25% for Russian and <= 30% for Kazakh, each reported with its number of words; mixed speech is reported separately. Normalization rules are published. | T-NFR-04, PT-01 | R11 |
| NFR-5 | Reliability | Must | Evidence support of draft findings. | On the annotated test set (>= 50 findings), >= 95% of draft findings are supported by the cited audio or checked transcript; the counts are reported. | T-NFR-05, PT-04 | R12 |
| NFR-6 | Accuracy | Should | Extraction quality. | On the annotated test set, objection macro F1 >= 0.75 and next-action F1 >= 0.75, reported separately, with mixed-language calls reported separately. | T-NFR-06 | - |
| NFR-7 | Security | Must | Protection of transport, storage and secrets. | Deployed endpoints accept only TLS 1.2+; the object storage bucket denies anonymous reads; passwords are stored with Argon2 or bcrypt; the secret scan of the repository reports 0 findings. | T-NFR-07 | - |
| NFR-8 | Privacy | Must | Consent and data minimization. | 100% of processed recordings have a consent record; the pipeline refuses a recording without one; audio of real customer calls is processed and stored only on hosts controlled by the team; no recording or personal contact data is committed to the repository (checked by CI). | T-NFR-08 | - |
| NFR-9 | Maintainability | Must | Reproducible build and tests. | CI runs lint and all tests on every push; worker module line coverage >= 70%; a teammate reproduces the demo from the README in <= 30 min. | T-NFR-09 | - |

## 5. Constraints and assumptions

- Only recordings with a recorded authorization basis enter the system (NFR-8). Role-play recordings made by the team require the written consent of each speaker.
- CSV is the only CRM interface in the MVP (FR-19 is deferred; FR-20 is excluded).
- Speech is processed on a host controlled by the team; recordings are not sent to third-party APIs (ADR-001).
- Reference host for NFR-3: Apple M1, 8 GB RAM, CPU int8 inference. Reference host for NFR-1: 4 vCPU, 8 GB RAM.
- The PoC result (KK WER 69.6-73.9% with whisper small on synthetic clips) means NFR-4 for Kazakh is at risk; see risk R1 and `docs/pa2/F_poc_report.md`.

## 6. Summary

20 functional requirements (Must 16, Should 2, Could 1, Won't 1) and
9 non-functional requirements (Must 7, Should 2). Machine-readable copy: `docs/pa2/A_requirements.csv`.
