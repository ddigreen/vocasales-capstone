# Component C. Risk Register

## Method

- Probability: team estimate on a 0-1 scale, based on the PoC result where available (R1, R4).
- Cost impact: lost or extra work in person-hours x labour rate, plus any direct expense.
- Expected cost = probability x cost impact.
- Labour rate: 4967 KZT/h = 834 522 KZT per month / 168 h. Source: Bureau of National Statistics of the
  Republic of Kazakhstan, average monthly nominal wage, section "Information and communication", 2025 annual
  (834 522 KZT), https://stat.gov.kz/en/industries/labor-and-income/stat-wags/ . 168 h is the
  standard month for a 40-hour week. Student work is unpaid; the rate values the hours at the market price.
- Direct expense (R4): OpenAI whisper-1 list price USD 0.006 per audio minute
  (https://developers.openai.com/api/docs/models/whisper-1 , checked December 2026), converted at
  458.57 KZT/USD, official rate of the National Bank of Kazakhstan on 26 Nov 2026
  (https://nationalbank.kz/en/exchangerates/ezhednevnye-oficialnye-rynochnye-kursy-valyut ).
- Ranking is by expected cost. The Project Sketch listed "unsupported findings" second and "pilot data late"
  third; the estimates place them the other way round.

## Register (9 risks, ranked)

| ID | Risk | Cause | Consequence | P | Hours | Cost impact (KZT) | Expected cost (KZT) | Owner | Response |
|---|---|---|---|---|---|---|---|---|---|
| R1 | Low transcription accuracy for Kazakh and mixed speech | Language switching, Kazakh under-represented in model training data, noise and sales terms; PoC measured KK WER 69.6-73.9% with whisper small | Findings missed or distorted (PoC: 3 of 7 planted objections lost); NFR-4 fails; pilot claim narrows to Russian | 0.7 | 40 | 198 680 | 139 076 | Dameli Taubasar | Mitigate |
| R3 | Pilot data arrives late or without consent | Company approval, consent records or explicit call-to-deal IDs arrive after the preparation window | No real calls for NFR-4/5/6 evaluation; schedule slips into Sprint 2 | 0.5 | 30 | 149 010 | 74 505 | Diasbek Amangeldiyev | Mitigate |
| R2 | Unsupported findings (wrong quote, number or timestamp) | Extractor paraphrases or misreads a number; ASR errors move words between segments | Reviewers trust a false claim; NFR-5 fails; affected findings must be rechecked before the demo | 0.5 | 24 | 119 208 | 59 604 | Nursultan Tursunbaev | Mitigate |
| R7 | Scope creep from the diploma specification | The diploma design has 26 detailed requirements that exceed six weeks of work | Must items not finished by the ETR | 0.4 | 20 | 99 340 | 39 736 | Dameli Taubasar | Avoid |
| R9 | Integration delays between Web App, API Service and Speech Worker | Interfaces change while three people work in parallel | End-to-end demo not ready for MTR or ETR | 0.4 | 16 | 79 472 | 31 789 | Dameli Taubasar | Mitigate |
| R6 | Team member unavailable for a week | Illness, exams in other courses or a job | Sprint goal missed; one owner's items stall | 0.3 | 18 | 89 406 | 26 822 | Nursultan Tursunbaev | Accept with reserve |
| R5 | Personal data exposure | Misconfigured bucket, recordings committed to Git, or a leaked credential | Breach of the Law of the RK on Personal Data and Its Protection; loss of pilot trust | 0.1 | 40 | 198 680 | 19 868 | Diasbek Amangeldiyev | Avoid |
| R4 | Larger ASR models too slow on CPU | medium or large models needed for Kazakh are several times slower than small on the M1 CPU | NFR-3 fails; evaluation runs take too long | 0.4 | 8 | 43 038 | 17 215 | Diasbek Amangeldiyev | Mitigate |
| R8 | Third-party model or library change | Gated model access (pyannote), API deprecation (whisper-1 shutdown announced for Feb 2027) or a breaking faster-whisper release | Rework of the ASR Adapter or Diarizer | 0.2 | 12 | 59 604 | 11 921 | Nursultan Tursunbaev | Mitigate |

Total expected cost: 420 536 KZT (about USD 917).

## Calculations

| ID | Rework that makes up the hours | Calculation |
|---|---|---|
| R1 | model trials 12 h + Kazakh model integration 10 h + rerun and rescoring 8 h + correction-first UI changes 10 h | 40 h x 4967 KZT/h = 198 680; 0.7 x 198 680 = 139 076 |
| R3 | write role-play scripts 6 h + record and transcribe 12 h + annotate 8 h + rebuild deal links 4 h | 30 h x 4967 KZT/h = 149 010; 0.5 x 149 010 = 74 505 |
| R2 | recheck affected calls 8 h + fix evidence rule 8 h + rerun checks 8 h | 24 h x 4967 KZT/h = 119 208; 0.5 x 119 208 = 59 604 |
| R7 | 20 h of work on non-MVP features | 20 h x 4967 KZT/h = 99 340; 0.4 x 99 340 = 39 736 |
| R9 | 16 h of integration fixes | 16 h x 4967 KZT/h = 79 472; 0.4 x 79 472 = 31 789 |
| R6 | 13 h of lost work + 5 h handover | 18 h x 4967 KZT/h = 89 406; 0.3 x 89 406 = 26 822 |
| R5 | incident response, rotation and rework 40 h (possible fines not estimated) | 40 h x 4967 KZT/h = 198 680; 0.1 x 198 680 = 19 868 |
| R4 | 8 h integration + 20 h of consented role-play audio x 60 min x $0.006 x 458.57 KZT/$ | 8 h x 4967 KZT/h + 3 302 KZT = 43 038; 0.4 x 43 038 = 17 215 |
| R8 | 12 h adapter rework | 12 h x 4967 KZT/h = 59 604; 0.2 x 59 604 = 11 921 |

## Response plans for the three most serious risks

### R1. Low transcription accuracy for Kazakh and mixed speech (owner: Dameli Taubasar, expected cost 139 076 KZT)

- Response type: Mitigate.
- Trigger: Kazakh corpus WER > 30% on the team test set at the end of Sprint 1 (17 Jan 2027).
- Action: Compare medium, large-v3-turbo and a Kazakh fine-tuned checkpoint; if none passes, mark Kazakh transcripts 'correction required', count Kazakh findings only after review, and report mixed speech separately.
- Calculation: 40 h x 4967 KZT/h = 198 680 KZT; x 0.7 = 139 076 KZT.

### R3. Pilot data arrives late or without consent (owner: Diasbek Amangeldiyev, expected cost 74 505 KZT)

- Response type: Mitigate.
- Trigger: Less than 15 min of consented audio per language by 10 Jan 2027.
- Action: Record team and volunteer role-play calls from scripts with written consent of each speaker, freeze them as the test set, and label all results as role-play data.
- Calculation: 30 h x 4967 KZT/h = 149 010 KZT; x 0.5 = 74 505 KZT.

### R2. Unsupported findings (wrong quote, number or timestamp) (owner: Nursultan Tursunbaev, expected cost 59 604 KZT)

- Response type: Mitigate.
- Trigger: Evidence support < 95% on the gold set, or any numeric claim without evidence, in the Sprint 2 evaluation.
- Action: Raise the Evidence Linker threshold, hide items without an anchor, require review before dashboard counts include an item, and add the failing cases to the test set.
- Calculation: 24 h x 4967 KZT/h = 119 208 KZT; x 0.5 = 59 604 KZT.

## Triggers and actions for the other risks

| ID | Trigger | Action |
|---|---|---|
| R7 | An item not in the Must list is started while a Must item of the same sprint is open | Stop the item, return it to the backlog, review scope at sprint planning |
| R9 | The end-to-end smoke test fails for more than 2 days | Freeze the API contract (OpenAPI) at sprint start; run the smoke test in CI |
| R6 | A member reports less than 6 h in a sprint week | Use the 46 h reserve; move the member's Should items out; pair on the Must item |
| R5 | Secret scan or CI audio check reports a finding; anonymous bucket read succeeds | Block the merge, rotate credentials, remove the object and its history, notify the supervisor |
| R4 | Median RTF > 1.0 for the selected Kazakh model in BL-07 | Use int8 quantization and batched decoding; for role-play data only, compare with a cloud ASR API |
| R8 | A pinned dependency fails to install or a model is withdrawn | Pin versions in requirements files, keep the ASR Adapter interface, keep a cached model copy |

Owners: Dameli Taubasar (R1, R7, R9), Diasbek Amangeldiyev (R3, R4, R5), Nursultan Tursunbaev (R2, R6, R8).
Machine-readable copy: `docs/pa2/C_risk_register.csv`.
