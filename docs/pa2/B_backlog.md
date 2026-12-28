# Component B. Product Backlog

Task board: YouTrack project ["VocaSales Capstone" (VSCAP)](https://sales-analytics-stt-team.youtrack.cloud/agiles/204-2/218-5), separate from the diploma project;
sign-in and project access are required. BL-01 to BL-26 are issues VSCAP-1 to VSCAP-26. The import
file `docs/pa2/B_backlog_youtrack_import.csv` creates one issue per item; its summary starts with the backlog ID
and its tags carry the requirement IDs. Machine-readable copy: `docs/pa2/B_backlog.csv`.

The backlog is ordered: Must items first in sprint order, then Should, Could and Won't.
The Must items form the MVP.

| ID | Backlog item | Requirements | Priority | Estimate (h) | Owner | Sprint |
|---|---|---|---|---|---|---|
| BL-01 | Repository skeleton, CI (lint + tests), Docker Compose for PostgreSQL and object storage | NFR-9 | Must | 6 | Diasbek Amangeldiyev | S1 |
| BL-02 | Database schema and migrations for the data model | FR-1, FR-3, FR-5, FR-8 | Must | 8 | Diasbek Amangeldiyev | S1 |
| BL-03 | Job Runner: PostgreSQL job table, claim with SKIP LOCKED, status and two retries | FR-7 | Must | 8 | Diasbek Amangeldiyev | S1 |
| BL-04 | Import Module: CSV schema validation and idempotent re-import | FR-3, FR-4 | Must | 10 | Nursultan Tursunbaev | S1 |
| BL-05 | Upload Module: WAV/MP3 limits, consent record, deal link, language field, job creation | FR-5, FR-6, NFR-8 | Must | 10 | Nursultan Tursunbaev | S1 |
| BL-06 | Integrate ASR Adapter into the Job Runner and store transcripts and segments | FR-8 | Must | 8 | Dameli Taubasar | S1 |
| BL-07 | Kazakh model experiment: medium, large-v3-turbo and a Kazakh fine-tuned model on team recordings | NFR-4, NFR-3 | Must | 12 | Dameli Taubasar | S1 |
| BL-08 | Auth Module: login, password hashing, role matrix and team scope | FR-1, FR-2 | Must | 12 | Diasbek Amangeldiyev | S2 |
| BL-09 | Retention Module and Deletion Handler | FR-18, NFR-8 | Must | 8 | Diasbek Amangeldiyev | S2 |
| BL-10 | Call review page: transcript view and versioned editing | FR-10 | Must | 10 | Nursultan Tursunbaev | S2 |
| BL-11 | Evidence playback from the segment start | FR-14 | Must | 6 | Nursultan Tursunbaev | S2 |
| BL-12 | Gold annotation of the frozen test set (transcripts, findings, evidence) | NFR-5, NFR-6 | Must | 6 | Nursultan Tursunbaev | S2 |
| BL-13 | Objection Detector and Action Extractor with Evidence Linker | FR-11, FR-12 | Must | 16 | Dameli Taubasar | S2 |
| BL-14 | Extraction Scorer: F1 and evidence support | NFR-5, NFR-6 | Must | 6 | Dameli Taubasar | S2 |
| BL-15 | Review Module: confirm, correct, reject with review events | FR-13 | Must | 10 | Dameli Taubasar | S3 |
| BL-16 | Final evaluation run and error analysis by language | NFR-4, NFR-5, NFR-6 | Must | 8 | Dameli Taubasar | S3 |
| BL-17 | Analytics Module and dashboard page with fixture test | FR-15, NFR-1 | Must | 16 | Nursultan Tursunbaev | S3 |
| BL-18 | Usability test with five users | NFR-2 | Must | 6 | Nursultan Tursunbaev | S3 |
| BL-19 | Staging deployment with TLS, private bucket, secret scan | NFR-7 | Must | 8 | Diasbek Amangeldiyev | S3 |
| BL-20 | CSV export with definitions and formula neutralization | FR-17 | Must | 6 | Diasbek Amangeldiyev | S3 |
| BL-21 | Performance test of dashboard and transcription time | NFR-1, NFR-3 | Must | 4 | Diasbek Amangeldiyev | S3 |
| BL-22 | Coverage report and README reproduction check | NFR-9 | Must | 4 | Diasbek Amangeldiyev | S3 |
| BL-23 | Diarizer: anonymous speaker labels and correction | FR-9 | Should | 10 | Dameli Taubasar | reserve |
| BL-24 | Keyword search and call-list filters | FR-16 | Should | 8 | Nursultan Tursunbaev | reserve |
| BL-25 | Read-only live CRM connector | FR-19 | Could | 20 | - | after course |
| BL-26 | Automatic CRM write-back (recorded as out of scope) | FR-20 | Won't | 0 | - | not planned |

## Totals

| Priority | Items | Estimate (h) |
|---|---|---|
| Must | 22 | 188 |
| Should | 2 | 18 |
| Could | 1 | 20 |
| Won't | 1 | 0 |

The MVP (Must) needs 188 h. Available capacity for Sprints 1-3 is 234 h
(3 members x 13 h/week x 6 weeks). The remaining 46 h are a reserve for course reports
(PA3, PA4, ETR), meetings and defects. Should items BL-23 and BL-24 are started only from this reserve after
the Must items of the current sprint are done. See `docs/pa2/G_plan.md`.

## Estimation method

Estimates are initial ideal hours, including tests and review. The owner of an item confirms or corrects its
estimate at sprint planning. No Must item exceeds 16 h.
