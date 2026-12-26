# Component I. Standards Mapping, National Requirements and AI Use Statement

## 1. Requirements mapped to ISO/IEC/IEEE 29148

Based on the public overview of ISO/IEC/IEEE 29148:2018 (characteristics of individual requirements and
of the requirement set). Evidence is in `docs/pa2/A_srs.md` and `docs/pa2/H_traceability.md`.

| 29148 characteristic | How the SRS meets it | Example |
|---|---|---|
| Necessary | Each requirement traces to a user goal of Sketch 1 or a project target (R1-R12) | FR-6 <- "Upload an authorized call" |
| Unambiguous | One action per requirement, defined terms (draft, supported, evidence) | FR-13 defines the states of a finding |
| Verifiable | Each acceptance criterion is a pass/fail condition with a test ID | NFR-4: corpus WER <= 25% (ru), <= 30% (kk), T-NFR-04 |
| Singular | Compound needs are split | Import (FR-3) and idempotent re-import (FR-4) |
| Feasible | Checked against the PoC and the capacity | NFR-4 for Kazakh flagged at risk (R1) |
| Traceable | Unique IDs; links to backlog, component and test | Table H |
| Complete (set) | Every Sketch 1 goal is covered; every Sketch 2 item R1-R12 has an ID | SRS Section 2 |
| Consistent (set) | Priorities MoSCoW; no conflicting criteria; Won't item stated explicitly | FR-20 |
| Bounded (set) | Constraints and out-of-scope items listed | SRS Section 5, FR-19, FR-20 |

The SRS follows the 29148 information items in shortened form: purpose and scope, stakeholders (users and
external systems), functional requirements, quality requirements, constraints and assumptions, verification.

## 2. Architecture views mapped to ISO/IEC/IEEE 42010

Based on the public overview of ISO/IEC/IEEE 42010:2022 (stakeholders, concerns, viewpoints, views,
correspondence rules, rationale).

| 42010 element | VocaSales artifact |
|---|---|
| Stakeholders | Sales representative, sales manager, analyst, administrator, customers whose calls are recorded, the team, the supervisor |
| Concerns | Privacy of recordings (NFR-8), ASR accuracy (NFR-4), evidence support (NFR-5), response time (FR-6, NFR-1), maintainability (NFR-9) |
| Context viewpoint / view | C4 level 1, Figure D1: users, external CRM and audio source |
| Container (deployment-oriented) viewpoint / view | C4 level 2, Figure D2: concerns privacy, response time, data storage |
| Component viewpoint / views | C4 level 3, Figures D3a and D3b: concerns responsibility split and testability |
| Behaviour viewpoint / view | UML sequence, Figure D4: concerns FR-6 response and asynchronous processing |
| Information viewpoint / view | UML class model, Figure D5: concerns versioning, evidence and audit |
| Correspondence rules | Same component names in all figures and in `src/worker/speech_worker`; each component serves >= 1 requirement (Table H) |
| Architecture rationale | ADR-001 to ADR-003 in `docs/pa2/E_adr/` |

## 3. Check of national requirements with the graduation project supervisor

Status: **to be carried out**. The team brings this list to the supervisor, Orynbek Alibek Sarsenbekuly,
and records the result below. Nothing in this table is a legal conclusion of the team.

| Candidate requirement | Why it may apply | Result of the check (supervisor) | Action |
|---|---|---|---|
| Law of the RK "On Personal Data and Their Protection" (No. 94-V, 21 May 2013) | Call recordings contain voices, names and phone numbers of customers and staff | | |
| Law of the RK "On Informatization" (No. 418-V, 24 November 2015) | Requirements for information systems that process personal data | | |
| Location of personal data storage in Kazakhstan | Choice of hosting for the pilot (Object Storage, PostgreSQL) | | |
| Consent to the recording and processing of calls | NFR-8, FR-6 consent record | | |
| Use of the state language in the user interface and documents | Kazakh UI texts and Kazakh speech support | | |
| University requirements for graduation project documentation | Format of the final report | | |

Record of the meeting (fill in after the meeting):

- Date:
- Participants:
- Decisions:
- Changes to the requirements or the plan:

## 4. AI Use Statement

In accordance with the course syllabus, the team discloses the use of generative AI in PA2.

- Tool: Claude (Anthropic), used through the Claude Code desktop application, December 2026.
- What it was used for: drafting the PA2 documents (components A-I) from the team's earlier materials
  (Project Sketch, PA1 poster, introduction, diploma research and design files); writing the proof-of-concept
  code, tests and the diagram script; running the PoC on the team's computer; filling the report and slide templates.
- What the team is responsible for: every requirement, estimate, risk and decision in this package, and the
  supervisor check in Section 3. Some commits were made with an AI assistant at the account owner's request.
  Each member must be able to explain the decision record and the risk that the member defends.
- What AI did not do: it did not invent measurements (all PoC numbers come from the runs saved in
  `src/worker/poc/*_results.*`), it did not record or process real customer calls, and it did not decide the
  national requirements.
- Each AI-assisted session, with the tool used, is logged in `docs/ai-log.md`.
