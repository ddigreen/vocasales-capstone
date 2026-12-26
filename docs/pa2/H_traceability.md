# Component H. Traceability Table

One row per requirement of `docs/pa2/A_srs.md`. Columns link to the backlog (`docs/pa2/B_backlog.md`),
the architecture (`docs/pa2/D_architecture.md`) and the tests.

| Requirement | Priority | Backlog item | Architecture component | Test ID | Note |
|---|---|---|---|---|---|
| FR-1 | Must | BL-02, BL-08 | API Service / Auth Module | T-FR-01 |  |
| FR-2 | Must | BL-08 | API Service / Auth Module | T-FR-02 |  |
| FR-3 | Must | BL-02, BL-04 | API Service / Import Module | T-FR-03 |  |
| FR-4 | Must | BL-04 | API Service / Import Module | T-FR-04 |  |
| FR-5 | Must | BL-02, BL-05 | API Service / Upload Module | T-FR-05 |  |
| FR-6 | Must | BL-05 | API Service / Upload Module; Object Storage | T-FR-06 |  |
| FR-7 | Must | BL-03 | Speech Worker / Job Runner | T-FR-07 |  |
| FR-8 | Must | BL-02, BL-06 | Speech Worker / ASR Adapter | T-FR-08, PT-02, PT-05 |  |
| FR-9 | Should | BL-23 | Speech Worker / Diarizer | T-FR-09 |  |
| FR-10 | Must | BL-10 | Web App; API Service / Review Module | T-FR-10 |  |
| FR-11 | Must | BL-13 | Speech Worker / Objection Detector, Evidence Linker | T-FR-11, PT-03, PT-04 |  |
| FR-12 | Must | BL-13 | Speech Worker / Action Extractor, Evidence Linker | T-FR-12 |  |
| FR-13 | Must | BL-15 | API Service / Review Module | T-FR-13, PT-03 |  |
| FR-14 | Must | BL-11 | Web App; Object Storage | T-FR-14 |  |
| FR-15 | Must | BL-17 | API Service / Analytics Module; Web App | T-FR-15 |  |
| FR-16 | Should | BL-24 | API Service / Analytics Module | T-FR-16 |  |
| FR-17 | Must | BL-20 | API Service / Analytics Module | T-FR-17 |  |
| FR-18 | Must | BL-09 | API Service / Retention Module; Speech Worker / Deletion Handler | T-FR-18 |  |
| FR-19 | Could | BL-25 |  | T-FR-19 | Component cell empty: the Could item is deferred after the course, so no component is designed yet; the test is written for the future connector. |
| FR-20 | Won't | BL-26 |  | T-FR-20 | Component cell empty on purpose: Won't item; no component may write to a CRM. T-FR-20 checks this absence. |
| NFR-1 | Must | BL-17, BL-21 | API Service / Analytics Module; PostgreSQL Database | T-NFR-01 |  |
| NFR-2 | Must | BL-18 | Web App | T-NFR-02 |  |
| NFR-3 | Should | BL-07, BL-21 | Speech Worker / ASR Adapter | T-NFR-03, PT-05 |  |
| NFR-4 | Must | BL-07, BL-16 | Speech Worker / ASR Adapter, WER Scorer | T-NFR-04, PT-01 |  |
| NFR-5 | Must | BL-12, BL-14, BL-16 | Speech Worker / Evidence Linker, Extraction Scorer | T-NFR-05, PT-04 |  |
| NFR-6 | Should | BL-12, BL-14, BL-16 | Speech Worker / Extraction Scorer | T-NFR-06 |  |
| NFR-7 | Must | BL-19 | API Service / Auth Module; Object Storage | T-NFR-07 |  |
| NFR-8 | Must | BL-05, BL-09 | API Service / Upload Module, Retention Module | T-NFR-08 |  |
| NFR-9 | Must | BL-01, BL-22 | All containers (CI) | T-NFR-09 |  |

Empty cells: only the component cells of FR-19 and FR-20 are empty, explained in the Note column.
Every requirement has a backlog item and a test identifier.

## Test identifiers

- `T-FR` and `T-NFR` identify planned acceptance tests for functional and non-functional requirements, respectively.
  Each test will check the corresponding acceptance criterion in `docs/pa2/A_srs.md` during the sprint of the linked backlog item.
- `PT` stands for prototype test. The automated tests `PT-01` through `PT-05` run in `tests/python/test_speech_worker.py`.
  PT-01 WER definition and normalization (NFR-4); PT-02 segment timestamp validation (FR-8);
  PT-03 RU/KK/mixed objection detection as drafts (FR-11, FR-13); PT-04 evidence anchoring (FR-11, NFR-5);
  PT-05 real-model transcription of a Russian clip (FR-8, NFR-3).

## Components and the requirements they serve

Every component in `docs/pa2/D_architecture.md` serves at least one requirement:

| Component | Requirements |
|---|---|
| API Service / Analytics Module | FR-15, FR-16, FR-17, NFR-1 |
| API Service / Auth Module | FR-1, FR-2, NFR-7 |
| API Service / Import Module | FR-3, FR-4 |
| API Service / Retention Module | FR-18, NFR-8 |
| API Service / Review Module | FR-10, FR-13 |
| API Service / Upload Module | FR-5, FR-6, NFR-8 |
| All containers (CI) | NFR-9 |
| Object Storage | FR-6, FR-14, NFR-7 |
| PostgreSQL Database | NFR-1 |
| Speech Worker / ASR Adapter | FR-8, NFR-3, NFR-4 |
| Speech Worker / Action Extractor | FR-12 |
| Speech Worker / Deletion Handler | FR-18 |
| Speech Worker / Diarizer | FR-9 |
| Speech Worker / Evidence Linker | FR-11, FR-12, NFR-5 |
| Speech Worker / Extraction Scorer | NFR-5, NFR-6 |
| Speech Worker / Job Runner | FR-7 |
| Speech Worker / Objection Detector | FR-11 |
| Speech Worker / WER Scorer | NFR-4 |
| Web App | FR-10, FR-14, FR-15, NFR-2 |

The PostgreSQL Database container stores the data of every requirement and is listed only where it carries a measurable criterion (NFR-1).
