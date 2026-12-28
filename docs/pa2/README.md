# PA2. Project Plan, Requirements and Design

Capstone Project, SE-2402. Team: Dameli Taubasar, Diasbek Amangeldiyev, Nursultan Tursunbaev.
Supervisor: Orynbek Alibek Sarsenbekuly. Repository: https://github.com/ddigreen/vocasales-capstone

| Component | File |
|---|---|
| A. Software requirements specification | [A_srs.md](A_srs.md), [A_requirements.csv](A_requirements.csv) |
| B. Product backlog | [B_backlog.md](B_backlog.md), [B_backlog.csv](B_backlog.csv), YouTrack import [B_backlog_youtrack_import.csv](B_backlog_youtrack_import.csv), [task board](https://sales-analytics-stt-team.youtrack.cloud/agiles/204-2/218-5) (access required) |
| C. Risk register | [C_risk_register.md](C_risk_register.md), [C_risk_register.csv](C_risk_register.csv) |
| D. Architecture diagrams | [D_architecture.md](D_architecture.md), [diagrams/](diagrams/) |
| E. Architecture decision records | [E_adr/ADR-001](E_adr/ADR-001-local-asr-engine.md), [ADR-002](E_adr/ADR-002-job-queue-in-postgresql.md), [ADR-003](E_adr/ADR-003-mandatory-evidence-linking.md) |
| F. Proof of concept | [F_poc_report.md](F_poc_report.md); code [src/worker/speech_worker](../../src/worker/speech_worker), [src/worker/poc](../../src/worker/poc); tests [tests/python](../../tests/python) |
| G. Effort estimate and sprint plan | [G_plan.md](G_plan.md) |
| H. Traceability table | [H_traceability.md](H_traceability.md), [H_traceability.csv](H_traceability.csv) |
| I. Standards mapping, national requirements, AI Use Statement | [I_standards_ai.md](I_standards_ai.md), [../ai-log.md](../ai-log.md) |
| J. Design review | slides submitted in the LMS with the report |

## Design review assignments (7 minutes, component J)

| Member | Decision record | Risk |
|---|---|---|
| Dameli Taubasar | ADR-001 Local ASR engine | R1 Low transcription accuracy |
| Diasbek Amangeldiyev | ADR-002 Job queue in PostgreSQL | R3 Pilot data late |
| Nursultan Tursunbaev | ADR-003 Mandatory evidence linking | R2 Unsupported findings |

## Submission and later runs

The report and slides were submitted in the LMS on 25 December 2026. They quote the first proof-of-concept run
(Kazakh WER 69.6-73.9%). The run committed on 26 December gave 65.2-78.3%, see [F_poc_report.md](F_poc_report.md).
The conclusion is the same: the 30% target for Kazakh is not met.

## Scope update for report Section I.B

The Must items need 188 h of the 234 h available in Sprints 1-3, so no reduction of the MVP is required.
The proof of concept changes the Kazakh claim: Kazakh and mixed transcripts are marked "correction
required" until NFR-4 is met on team recordings (risk R1).
