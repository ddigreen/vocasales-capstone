# Prototype demonstration (Midterm Review)

- [Initial results on the synthetic demo calls](results_demo_calls.md)
- [Progress against the plan](progress.md)
- How to install and run: [README](../../README.md#prototype)

## The idea in one sentence

A CRM shows that a deal was lost. VocaSales shows what the customer said, with the second in the recording.

## Before the demonstration

1. Run `reset`, `up` and `seed` (see the README). Wait until every call is completed.
2. Open http://localhost:8000 and turn the sound on.
3. Keep `.local/demo_calls/LIVE-RU.wav` and `.local/demo_calls/LIVE-KK.wav` ready. They are not in the system yet.
4. Choose the language with the buttons RU and EN. The scenario uses the English names of the buttons.
5. Hints open by themselves on the first visit of each page. Use them to introduce a page, or press "Turn off hints"
   before the demonstration. "Show hints" opens them again.
6. Turn off the internet connection if you want to show that the audio stays on the computer.

## Scenario

| Step | Account | Action | What it shows |
|---|---|---|---|
| 1 | Saule, manager | Open the dashboard. Three of nine lost deals have a confirmed objection. Each lost deal is a tile, and the coral ones have a reason. | The problem: the reasons for the other losses are not known. |
| 2 | Arman, representative | Press "Choose a recording" or drop `LIVE-RU.wav` on the page. Choose deal D-1018 and the language Russian. | The link to the deal and the consent are required (FR-5, FR-6). |
| 3 | Arman | Watch the status. It takes about 5 seconds for 22 seconds of speech. | The work runs in a separate process through the job table (FR-7, ADR-002). |
| 4 | Arman | Press "Listen" on the price objection. | The recording starts at the quoted words (FR-11, FR-14, ADR-003). |
| 5 | Arman | Confirm "Price" and "Competitor". Correct the next action: who does it. | A person decides. Every decision is recorded (FR-13). |
| 6 | Dana, representative | Open "Deals" and press "Upload" in the row D-1020. Choose `LIVE-KK.wav` and the language Kazakh. No objection is found. | The model writes "вақыт жүк" instead of "уақыт жоқ" ("no time"). This is risk R1. |
| 7 | Dana | Listen to 0:04, correct the text to "Ұнады, бірақ қазір уақыт жоқ." and save. | Version 2 appears and the system finds the objection "Timing" (FR-10). |
| 8 | Dana | Press "Transcript matches the audio", then confirm the objection. | Findings in Kazakh cannot be confirmed before a person checks the text. |
| 9 | Saule | Open the dashboard again. Now five of nine lost deals have a confirmed objection. Press a quote to hear it. | The result for the manager (FR-15). |
| 10 | Saule | Open "Calls" and search for "дорого". Open the call that was found. | The search shows the sentence and starts the recording at it (FR-16). |
| 11 | Olga, administrator | Delete a recording. Show the setting "Keep recordings". | The audio and the text are removed by a request or after the retention period. The log keeps no content (FR-18). |

If there is time: stop the worker and upload a call. To do this, start the system with `up --no-worker` and run
`vocasales.py worker` in a second terminal. The upload is accepted without the worker, and the call is processed
when the worker starts.

The recognized words can differ a little between runs, mostly in Kazakh. Rehearse steps 6 and 7 before the demonstration.

If the live transcription fails, continue with the calls that `seed` loaded: D-1001 (Russian) and D-1012 (Kazakh).

## Limits to say openly

- The ten demo calls are computer voices reading our scripts. There are no results on real calls yet.
- Objections and next actions are found with keyword rules. They also react to the seller's words: in D-1016 the
  seller names the price, and the system suggests a price objection. We reject it in the review.
- Kazakh and mixed speech is recognized badly. The person's check is required for this reason.
- The system does not separate the speakers (FR-9).
- The search finds the exact words in the transcript. It does not find other forms of a word or words that the model
  recognized wrongly.
- It runs on one computer. There is no deployment, TLS or cloud storage yet (BL-19).

## Who explains which part

Dameli Taubasar explains the dark theme, mobile deal cards and sign-in equalizer.

Each member explains the parts that the plan assigns to them and must be able to change that code without help.

| Member | Backlog items | Code to know |
|---|---|---|
| Dameli Taubasar | BL-06, BL-13, BL-15 | `speech_worker/asr_adapter.py`, `objection_detector.py`, `action_extractor.py`, `evidence_linker.py`, `api/review/findings.py` |
| Diasbek Amangeldiyev | BL-02, BL-03, BL-08, BL-09, BL-20 | `db/migrations/`, `speech_worker/job_runner.py`, `api/auth/`, `deletion_handler.py`, `api/retention/`, the export in `api/analytics/` |
| Nursultan Tursunbaev | BL-04, BL-05, BL-10, BL-11, BL-17 | `api/import_/`, `api/upload/`, `web/src/pages/CallView.tsx`, `web/src/parts/`, `api/review/calls.py`, `api/analytics/metrics.py` |

The plan has no item for the two languages (`web/src/i18n.ts`, `web/src/ru.ts`) and the hints
(`web/src/parts/Hints.tsx`, `web/src/parts/Tip.tsx`). Diasbek Amangeldiyev asked for them and explains them.
