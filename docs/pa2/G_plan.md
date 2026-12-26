# Component G. Effort Estimate and Sprint Plan

## Available hours

| Team member | Hours per week | Hours in Sprints 1-3 (6 weeks) | Must work assigned (h) |
|---|---|---|---|
| Dameli Taubasar | 13 | 78 | 60 |
| Diasbek Amangeldiyev | 13 | 78 | 64 |
| Nursultan Tursunbaev | 13 | 78 | 64 |
| Team total | 39 | 234 | 188 |

The weekly figure is the course workload of 13 h per student (10 h independent study + 3 h practice,
syllabus). Each member confirms or corrects this figure at the design review; a lower figure
reduces the Should items first.

## Must estimate against capacity

Must total 188 h <= capacity 234 h (80%). No scope reduction is required.
The reserve of 46 h covers PA3, PA4 and ETR reports, meetings and defects (risk R6).
Should items (BL-23 Diarizer, 10 h; BL-24 search, 8 h) are taken only from the reserve.
If risk R1 or R3 is triggered, BL-23 and BL-24 are dropped first, so the MVP scope in Section I.B is unchanged.

## Sprints (two weeks each)

| Sprint | Dates | Goal | Backlog items | Estimate | Capacity |
|---|---|---|---|---|---|
| S0 | Week 3, 21 - 25 Dec 2026 | PA2 package: SRS, backlog, risks, architecture, proof of concept | PA2 components A-I | PA2 week | 39 h/week |
| S1 | Weeks 5-6, 4 - 17 Jan 2027 | An authorized upload produces a stored transcript; Kazakh model decided | BL-01, BL-02, BL-03, BL-04, BL-05, BL-06, BL-07 | 62 h | 78 h |
| S2 | Weeks 7-8, 18 - 31 Jan 2027 | A reviewer sees evidence-linked draft findings and plays the evidence | BL-08, BL-09, BL-10, BL-11, BL-12, BL-13, BL-14 | 64 h | 78 h |
| S3 | Weeks 9-10, 1 - 14 Feb 2027 | Reviewed findings feed the dashboard and export; evaluation and deployment complete | BL-15, BL-16, BL-17, BL-18, BL-19, BL-20, BL-21, BL-22 | 62 h | 78 h |

### S1: An authorized upload produces a stored transcript; Kazakh model decided

| Item | Owner | Estimate (h) |
|---|---|---|
| BL-01 Repository skeleton, CI (lint + tests), Docker Compose for PostgreSQL and object storage | Diasbek Amangeldiyev | 6 |
| BL-02 Database schema and migrations for the data model | Diasbek Amangeldiyev | 8 |
| BL-03 Job Runner: PostgreSQL job table, claim with SKIP LOCKED, status and two retries | Diasbek Amangeldiyev | 8 |
| BL-04 Import Module: CSV schema validation and idempotent re-import | Nursultan Tursunbaev | 10 |
| BL-05 Upload Module: WAV/MP3 limits, consent record, deal link, language field, job creation | Nursultan Tursunbaev | 10 |
| BL-06 Integrate ASR Adapter into the Job Runner and store transcripts and segments | Dameli Taubasar | 8 |
| BL-07 Kazakh model experiment: medium, large-v3-turbo and a Kazakh fine-tuned model on team recordings | Dameli Taubasar | 12 |

Per member: Dameli Taubasar 20 h, Diasbek Amangeldiyev 22 h, Nursultan Tursunbaev 20 h. Capacity per member: 26 h.

### S2: A reviewer sees evidence-linked draft findings and plays the evidence

| Item | Owner | Estimate (h) |
|---|---|---|
| BL-08 Auth Module: login, password hashing, role matrix and team scope | Diasbek Amangeldiyev | 12 |
| BL-09 Retention Module and Deletion Handler | Diasbek Amangeldiyev | 8 |
| BL-10 Call review page: transcript view and versioned editing | Nursultan Tursunbaev | 10 |
| BL-11 Evidence playback from the segment start | Nursultan Tursunbaev | 6 |
| BL-12 Gold annotation of the frozen test set (transcripts, findings, evidence) | Nursultan Tursunbaev | 6 |
| BL-13 Objection Detector and Action Extractor with Evidence Linker | Dameli Taubasar | 16 |
| BL-14 Extraction Scorer: F1 and evidence support | Dameli Taubasar | 6 |

Per member: Dameli Taubasar 22 h, Diasbek Amangeldiyev 20 h, Nursultan Tursunbaev 22 h. Capacity per member: 26 h.

### S3: Reviewed findings feed the dashboard and export; evaluation and deployment complete

| Item | Owner | Estimate (h) |
|---|---|---|
| BL-15 Review Module: confirm, correct, reject with review events | Dameli Taubasar | 10 |
| BL-16 Final evaluation run and error analysis by language | Dameli Taubasar | 8 |
| BL-17 Analytics Module and dashboard page with fixture test | Nursultan Tursunbaev | 16 |
| BL-18 Usability test with five users | Nursultan Tursunbaev | 6 |
| BL-19 Staging deployment with TLS, private bucket, secret scan | Diasbek Amangeldiyev | 8 |
| BL-20 CSV export with definitions and formula neutralization | Diasbek Amangeldiyev | 6 |
| BL-21 Performance test of dashboard and transcription time | Diasbek Amangeldiyev | 4 |
| BL-22 Coverage report and README reproduction check | Diasbek Amangeldiyev | 4 |

Per member: Dameli Taubasar 18 h, Diasbek Amangeldiyev 22 h, Nursultan Tursunbaev 22 h. Capacity per member: 26 h.


## Milestones

| ID | Milestone | Date |
|---|---|---|
| M1 | PA2 report and slides submitted | 25 Dec 2026 (LMS deadline 25 Dec, 23:59) |
| M1a | PA2 design review | Date not confirmed |
| M2 | MTR: proof of concept and Sprint 1 progress | Week 5, 4 - 10 Jan 2027 (provisional) |
| M3 | PA3: implementation increment | Week 6, by 17 Jan 2027 (provisional) |
| M4 | PA4: testing and evaluation | Week 8, by 31 Jan 2027 (provisional) |
| M5 | Feature freeze | 7 Feb 2027 (team target) |
| M6 | ETR / final course defense | Week 10, 8 - 14 Feb 2027 (provisional) |

The M1 date is the deadline shown in the LMS. Provisional dates are estimated from the course syllabus
(Week 1 = 7-13 Dec 2026); the team replaces each one with the LMS deadline when it is published. 1-2 January and 7 January are public holidays in Kazakhstan; Sprint 1 already
allows for them through the reserve. The date of the graduation project defense is set by the university.
