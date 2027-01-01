# Progress against the plan

Status on 2 January 2027. The plan is [Component G](../pa2/G_plan.md). Sprint 1 starts on 4 January 2027.

"Built" means that the code exists and its automated tests pass. Claude wrote the code of this prototype at the request
of Diasbek Amangeldiyev (see the [AI use log](../ai-log.md)). The team has not reviewed it yet. An item is done when its
owner has reviewed it, can explain it and has moved the card on the board.

| Item | Sprint | Owner | Status | Evidence or what is missing |
|---|---|---|---|---|
| BL-01 Repository, CI, Docker Compose | S1 | Diasbek | Partly built | Lint rules and a Compose file for PostgreSQL. Missing: CI, a container for object storage. The Compose file was checked for syntax and not started. |
| BL-02 Schema and migrations | S1 | Diasbek | Built | `src/db/migrations` |
| BL-03 Job Runner | S1 | Diasbek | Built | T-FR-07; tests with two workers, an expired lease and a late worker |
| BL-04 CSV import | S1 | Nursultan | Built | T-FR-03, T-FR-04 |
| BL-05 Upload | S1 | Nursultan | Built | T-FR-05, T-FR-06 |
| BL-06 Transcription in the Job Runner | S1 | Dameli | Built | T-FR-08, PT-02, PT-05 |
| BL-07 Kazakh model experiment | S1 | Dameli | Not started | Needs the team recordings |
| BL-08 Sign-in, roles and team scope | S2 | Diasbek | Built | T-FR-01, T-FR-02 |
| BL-09 Retention and deletion | S2 | Diasbek | Built | T-FR-18: a deletion request and the end of the retention period |
| BL-10 Transcript editing with versions | S2 | Nursultan | Built | T-FR-10 |
| BL-11 Evidence playback | S2 | Nursultan | Built | Checked by hand in the browser; the automated UI test T-FR-14 is missing |
| BL-12 Annotated test set | S2 | Nursultan | Not started | Needs the team recordings |
| BL-13 Objections, next actions, evidence | S2 | Dameli | Built | T-FR-11, T-FR-12. A keyword baseline. |
| BL-14 Extraction Scorer | S2 | Dameli | Not started | `scripts/evaluate_demo.py` only counts drafts on ten synthetic calls |
| BL-15 Review | S3 | Dameli | Built | T-FR-13 |
| BL-16 Final evaluation | S3 | Dameli | Not started | Depends on BL-12 |
| BL-17 Dashboard | S3 | Nursultan | Built | T-FR-15: six filter combinations counted by hand |
| BL-18 Usability test | S3 | Nursultan | Not started | Needs five people |
| BL-19 Deployment | S3 | Diasbek | Not started | Includes TLS, a private bucket and a secret scan |
| BL-20 CSV export | S3 | Diasbek | Built | T-FR-17 |
| BL-21 Performance test | S3 | Diasbek | Not started | |
| BL-22 Coverage and reproduction check | S3 | Diasbek | Partly built | Coverage is measured. Missing: a teammate runs the system from the README. |
| BL-23 Speaker labels | Reserve | | Not started | Should item |
| BL-24 Search | Reserve | | Built | T-FR-16: words, language and period together |

Hours worked: each member adds their own hours here. They are not known from the repository.

- Dameli Taubasar:
- Diasbek Amangeldiyev:
- Nursultan Tursunbaev:

## Test results

On 2 January 2027 all 90 automated tests passed in a new environment with the pinned package versions. Line coverage
is 94% in total. Every module of the Speech Worker has at least 90% (NFR-9 target: 70%), except its start file
`__main__.py`, which the tests do not run. 85 of the tests check the system or its rules and 5 are the tests of the
proof of concept. One of the 5 uses the real Whisper model.

The pages of the Web App have no automated tests yet. They were checked by hand in a browser at the widths 1440, 1280
and 390 pixels, in Russian and English.

The behaviour on ten synthetic calls is in [results_demo_calls.md](results_demo_calls.md).

## Changes to the PA2 design and code

| Change | Reason |
|---|---|
| Audio is kept in a private local folder behind a storage interface. | Cloud storage is part of BL-19. The interface lets us change it without changing the modules. |
| Saving a corrected transcript starts a job that looks for new findings in the corrected lines. | In the proof of concept, an objection in clip kk2 was lost because of one wrong word. |
| Findings in Kazakh and mixed calls are blocked until a person checks the transcript. | Risk R1 |
| "Next week" is no longer an objection when a meeting is agreed, and the word "центр" is no longer a price. | The first version had one false detection, in clip ru3. The nine clips were run again on 2 January 2027 with the language given: 0 false detections, and 4 of 7 objections as before. |
| The end of the last segment may pass the end of the file by up to one second and is then cut. | Whisper rounded 17.93 s to 18.0 s and a correct call failed. |
| The interface is in English and Russian and has hints. | Not in the SRS. The customers of the product speak Russian, and a new user must understand the pages without training. |

## Next steps

1. Collect the team recordings with consent. BL-07, BL-12, BL-14 and BL-16 depend on them (risk R3).
2. Each owner reviews their part of the code.
3. Add CI and an automated UI test for playback.
4. Separate the speakers or ask the reviewer who is speaking, so that the seller's words do not become objections.
