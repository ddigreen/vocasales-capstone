"""Single source of PA2 data: requirements, backlog, risks, sprints, traceability."""

TEAM = ["Dameli Taubasar", "Diasbek Amangeldiyev", "Nursultan Tursunbaev"]
SHORT = {"Dameli": "Dameli Taubasar", "Diasbek": "Diasbek Amangeldiyev", "Nursultan": "Nursultan Tursunbaev"}
HOURS_PER_WEEK = 13  # syllabus: 10 h independent study + 3 h practice per student
SPRINT_WEEKS = 2
SPRINT_CAPACITY = HOURS_PER_WEEK * len(TEAM) * SPRINT_WEEKS  # 78 h

# Labour rate source: Bureau of National Statistics of the RK, average monthly nominal wage,
# "Information and communication", 2025 annual: 834,522 KZT. 168 working hours per month.
WAGE_MONTH = 834522
HOURS_MONTH = 168
RATE = round(WAGE_MONTH / HOURS_MONTH)  # 4,967 KZT per hour
USD_KZT = 458.57  # National Bank of the RK official rate, 26 Nov 2026
ASR_API_USD_PER_MIN = 0.006  # OpenAI whisper-1 list price

# id, type, priority, statement, acceptance criterion, test id, sketch ref, user goal
REQS = [
 ("FR-1","Functional","Must","The system authenticates users and applies the permission matrix of the four roles: sales representative, sales manager, analyst and administrator.",
  "An unauthenticated API request returns 401. For each role, the permission-matrix test calls every endpoint; a forbidden action on a visible object returns 403. All cases pass.","T-FR-01","R1","Administrator: manage user access"),
 ("FR-2","Functional","Must","The system limits data to the user's scope: a representative sees own calls, a manager and an analyst see their team, an administrator sees no call content.",
  "With a two-team fixture, a request for an object outside the user's scope returns 404 and list endpoints return only in-scope rows (0 foreign rows).","T-FR-02","R1","Sales manager: review the team's call findings"),
 ("FR-3","Functional","Must","A sales manager imports deal records from a CRM CSV export that follows the documented schema (deal_id, representative, outcome, amount, currency, close_date).",
  "100 valid rows are applied in one transaction. A file with one invalid row is rejected as a whole, and the response lists the row number and error code.","T-FR-03","R2","External CRM: export authorized deal rows"),
 ("FR-4","Functional","Must","Importing the same CSV file again does not create duplicate deals.",
  "Importing the 100-row fixture twice leaves exactly 100 deals; a changed row updates the existing deal and records the change in the audit log.","T-FR-04","R2","External CRM: supply explicit deal IDs"),
 ("FR-5","Functional","Must","Each uploaded call is linked to exactly one existing deal through an explicit deal ID; the system never guesses the link.",
  "Upload with an unknown deal ID, a deal of another team or no deal ID is rejected with 422; a valid upload stores exactly one deal_id.","T-FR-05","R3","Sales representative: link a call to its deal"),
 ("FR-6","Functional","Must","A sales representative uploads an authorized WAV or MP3 recording with its consent record, recording ID, recording time and spoken language, and the call is queued for background processing.",
  "After the upload completes, a valid 10-minute file returns job_id and status queued within 2 s. Files over 50 MB or 30 min, other formats and uploads without a consent record are rejected with 422.","T-FR-06","R4","Sales representative: upload an authorized call"),
 ("FR-7","Functional","Must","The system shows the processing status of each call (queued, processing, completed, failed) and retries a failed job at most twice.",
  "A job that fails twice and then succeeds ends as completed with attempts = 3; a job that fails three times ends as failed with the error reason shown; no job runs a fourth time.","T-FR-07","R5","Sales representative: see whether processing finished"),
 ("FR-8","Functional","Must","The system produces a transcript with timestamped segments and stores the language, model name and processing time.",
  "For each completed job every segment satisfies 0 <= start < end <= duration (+0.05 s), the transcript stores language and model name, and an invalid segment makes the job fail.","T-FR-08, PT-02, PT-05","R6","Sales representative: check the transcript of an assigned call"),
 ("FR-9","Functional","Should","The system labels anonymous speakers (Speaker A, Speaker B) and lets a reviewer correct a label.",
  "On a two-speaker test call both labels appear; a corrected label is saved as a new transcript version; no real name or role is assigned automatically.","T-FR-09","-","Sales representative: check the transcript"),
 ("FR-10","Functional","Must","A reviewer corrects transcript text; each correction creates a new transcript version and keeps the previous one.",
  "After two edits the call has versions 1, 2 and 3, version 1 is unchanged, and evidence links that pointed to edited segments are marked for re-review.","T-FR-10","R6","Sales representative: check the transcript of an assigned call"),
 ("FR-11","Functional","Must","The system extracts sales objections in six categories (price, timing, fit, competitor, no need, other) as draft items, each citing transcript evidence with timestamps.",
  "Every displayed objection has at least one evidence span inside the same call and transcript version; an item whose quote cannot be anchored is not shown as supported.","T-FR-11, PT-03, PT-04","R7","Sales manager: review the team's call findings"),
 ("FR-12","Functional","Must","The system extracts next actions (action, responsible side, due date if stated) as draft items with transcript evidence.",
  "Every displayed next action has an evidence span; a due date is filled only when the date occurs in the cited evidence, otherwise it is empty.","T-FR-12","R7","Sales manager: review the team's call findings"),
 ("FR-13","Functional","Must","An authorized reviewer confirms, corrects or rejects each draft item; items remain drafts until a person reviews them.",
  "No item reaches the state confirmed without a review event; each review event stores actor, time, old and new value; a stale update returns 409.","T-FR-13, PT-03","R8","Sales representative: correct an objection or next action using the recording"),
 ("FR-14","Functional","Must","Selecting an evidence link plays the call audio from the start of the cited segment.",
  "In the UI test, selecting an evidence link starts playback within 0.5 s of the segment start time.","T-FR-14","R7","Sales manager: verify timestamps for disputed claims"),
 ("FR-15","Functional","Must","The dashboard shows deal counts, win rate and objection counts, filtered by period, representative, outcome and call language.",
  "On the fixed 20-deal fixture the dashboard values equal the hand-calculated values for 6 filter combinations; a filter with no eligible deals shows 'not available' instead of 0%.","T-FR-15","R9","Analyst: compare counts and win rates across segments"),
 ("FR-16","Functional","Should","An analyst searches permitted transcripts by keyword and filters the call list by date, language and status.",
  "A known keyword returns all 5 matching fixture calls and 0 calls outside the user's scope; combined filters return the expected subset.","T-FR-16","-","Analyst: filter permitted deal and call records"),
 ("FR-17","Functional","Must","An analyst exports the filtered dashboard data as CSV with metric definitions, filters and data version.",
  "The exported file matches the on-screen values for the active filters, includes the definitions header, and cells starting with =, +, - or @ are neutralized.","T-FR-17","R10","Analyst: export permitted reports with metric definitions"),
 ("FR-18","Functional","Must","An administrator sets the retention period and processes a deletion request for a call; the audio, all transcript versions and extracted items are removed.",
  "Within 24 h of a deletion request, no audio object, transcript or item of the call can be read through API or storage; a content-free audit entry remains; calls older than the retention period are deleted by the same job.","T-FR-18","-","Administrator: set retention and process deletion requests"),
 ("FR-19","Functional","Could","A read-only connector imports deals directly from a live CRM.",
  "With a sandbox CRM account, a synchronization imports the same deals as the CSV path and a repeated run creates no duplicates.","T-FR-19","-","External CRM (future)"),
 ("FR-20","Functional","Won't","The system writes results back to the CRM automatically.",
  "Not built in this course. Test confirms the API exposes no CRM write endpoint and the worker has no CRM credentials.","T-FR-20","-","-"),
 ("NFR-1","Performance","Must","Dashboard response time.",
  "With 10,000 synthetic deals and 1,000 calls on the reference host (4 vCPU, 8 GB RAM), p95 dashboard API response <= 2 s over 100 requests at concurrency 5.","T-NFR-01","-","Sales manager, analyst"),
 ("NFR-2","Usability","Must","Task completion without help.",
  "At least 4 of 5 test users finish the three fixed tasks (open a call, confirm an objection from its audio, filter the dashboard) without help within 10 min in total.","T-NFR-02","-","All users"),
 ("NFR-3","Performance","Should","Transcription processing time.",
  "On the reference host (Apple M1, 8 GB, CPU int8) the median real-time factor is <= 1.0 for 10-minute recordings; model, hardware and audio length are reported.","T-NFR-03, PT-05","-","Sales representative"),
 ("NFR-4","Accuracy","Must","Transcription accuracy by language.",
  "On the frozen team test set with manual transcripts, corpus WER <= 25% for Russian and <= 30% for Kazakh, each reported with its number of words; mixed speech is reported separately. Normalization rules are published.","T-NFR-04, PT-01","R11","Project target R11"),
 ("NFR-5","Reliability","Must","Evidence support of draft findings.",
  "On the annotated test set (>= 50 findings), >= 95% of draft findings are supported by the cited audio or checked transcript; the counts are reported.","T-NFR-05, PT-04","R12","Project target R12"),
 ("NFR-6","Accuracy","Should","Extraction quality.",
  "On the annotated test set, objection macro F1 >= 0.75 and next-action F1 >= 0.75, reported separately, with mixed-language calls reported separately.","T-NFR-06","-","Project success criterion"),
 ("NFR-7","Security","Must","Protection of transport, storage and secrets.",
  "Deployed endpoints accept only TLS 1.2+; the object storage bucket denies anonymous reads; passwords are stored with Argon2 or bcrypt; the secret scan of the repository reports 0 findings.","T-NFR-07","-","Administrator"),
 ("NFR-8","Privacy","Must","Consent and data minimization.",
  "100% of processed recordings have a consent record; the pipeline refuses a recording without one; audio of real customer calls is processed and stored only on hosts controlled by the team; no recording or personal contact data is committed to the repository (checked by CI).","T-NFR-08","-","Administrator, customers"),
 ("NFR-9","Maintainability","Must","Reproducible build and tests.",
  "CI runs lint and all tests on every push; worker module line coverage >= 70%; a teammate reproduces the demo from the README in <= 30 min.","T-NFR-09","-","Team"),
]

# id, title, requirement ids, priority, hours, owner, sprint
BACKLOG = [
 ("BL-01","Repository skeleton, CI (lint + tests), Docker Compose for PostgreSQL and object storage","NFR-9","Must",6,"Diasbek","S1"),
 ("BL-02","Database schema and migrations for the data model","FR-1, FR-3, FR-5, FR-8","Must",8,"Diasbek","S1"),
 ("BL-03","Job Runner: PostgreSQL job table, claim with SKIP LOCKED, status and two retries","FR-7","Must",8,"Diasbek","S1"),
 ("BL-04","Import Module: CSV schema validation and idempotent re-import","FR-3, FR-4","Must",10,"Nursultan","S1"),
 ("BL-05","Upload Module: WAV/MP3 limits, consent record, deal link, language field, job creation","FR-5, FR-6, NFR-8","Must",10,"Nursultan","S1"),
 ("BL-06","Integrate ASR Adapter into the Job Runner and store transcripts and segments","FR-8","Must",8,"Dameli","S1"),
 ("BL-07","Kazakh model experiment: medium, large-v3-turbo and a Kazakh fine-tuned model on team recordings","NFR-4, NFR-3","Must",12,"Dameli","S1"),
 ("BL-08","Auth Module: login, password hashing, role matrix and team scope","FR-1, FR-2","Must",12,"Diasbek","S2"),
 ("BL-09","Retention Module and Deletion Handler","FR-18, NFR-8","Must",8,"Diasbek","S2"),
 ("BL-10","Call review page: transcript view and versioned editing","FR-10","Must",10,"Nursultan","S2"),
 ("BL-11","Evidence playback from the segment start","FR-14","Must",6,"Nursultan","S2"),
 ("BL-12","Gold annotation of the frozen test set (transcripts, findings, evidence)","NFR-5, NFR-6","Must",6,"Nursultan","S2"),
 ("BL-13","Objection Detector and Action Extractor with Evidence Linker","FR-11, FR-12","Must",16,"Dameli","S2"),
 ("BL-14","Extraction Scorer: F1 and evidence support","NFR-5, NFR-6","Must",6,"Dameli","S2"),
 ("BL-15","Review Module: confirm, correct, reject with review events","FR-13","Must",10,"Dameli","S3"),
 ("BL-16","Final evaluation run and error analysis by language","NFR-4, NFR-5, NFR-6","Must",8,"Dameli","S3"),
 ("BL-17","Analytics Module and dashboard page with fixture test","FR-15, NFR-1","Must",16,"Nursultan","S3"),
 ("BL-18","Usability test with five users","NFR-2","Must",6,"Nursultan","S3"),
 ("BL-19","Staging deployment with TLS, private bucket, secret scan","NFR-7","Must",8,"Diasbek","S3"),
 ("BL-20","CSV export with definitions and formula neutralization","FR-17","Must",6,"Diasbek","S3"),
 ("BL-21","Performance test of dashboard and transcription time","NFR-1, NFR-3","Must",4,"Diasbek","S3"),
 ("BL-22","Coverage report and README reproduction check","NFR-9","Must",4,"Diasbek","S3"),
 ("BL-23","Diarizer: anonymous speaker labels and correction","FR-9","Should",10,"Dameli","reserve"),
 ("BL-24","Keyword search and call-list filters","FR-16","Should",8,"Nursultan","reserve"),
 ("BL-25","Read-only live CRM connector","FR-19","Could",20,"-","after course"),
 ("BL-26","Automatic CRM write-back (recorded as out of scope)","FR-20","Won't",0,"-","not planned"),
]

# id, risk, cause, consequence, probability, hours, extra KZT, cost note, owner, strategy, trigger, action
RISKS = [
 ("R1","Low transcription accuracy for Kazakh and mixed speech",
  "Language switching, Kazakh under-represented in model training data, noise and sales terms; PoC measured KK WER 69.6-73.9% with whisper small",
  "Findings missed or distorted (PoC: 3 of 7 planted objections lost); NFR-4 fails; pilot claim narrows to Russian",
  0.7, 40, 0, "model trials 12 h + Kazakh model integration 10 h + rerun and rescoring 8 h + correction-first UI changes 10 h",
  "Dameli","Mitigate","Kazakh corpus WER > 30% on the team test set at the end of Sprint 1 (17 Jan 2027)",
  "Compare medium, large-v3-turbo and a Kazakh fine-tuned checkpoint; if none passes, mark Kazakh transcripts 'correction required', count Kazakh findings only after review, and report mixed speech separately"),
 ("R2","Unsupported findings (wrong quote, number or timestamp)",
  "Extractor paraphrases or misreads a number; ASR errors move words between segments",
  "Reviewers trust a false claim; NFR-5 fails; affected findings must be rechecked before the demo",
  0.5, 24, 0, "recheck affected calls 8 h + fix evidence rule 8 h + rerun checks 8 h",
  "Nursultan","Mitigate","Evidence support < 95% on the gold set, or any numeric claim without evidence, in the Sprint 2 evaluation",
  "Raise the Evidence Linker threshold, hide items without an anchor, require review before dashboard counts include an item, and add the failing cases to the test set"),
 ("R3","Pilot data arrives late or without consent",
  "Company approval, consent records or explicit call-to-deal IDs arrive after the preparation window",
  "No real calls for NFR-4/5/6 evaluation; schedule slips into Sprint 2",
  0.5, 30, 0, "write role-play scripts 6 h + record and transcribe 12 h + annotate 8 h + rebuild deal links 4 h",
  "Diasbek","Mitigate","Less than 15 min of consented audio per language by 10 Jan 2027",
  "Record team and volunteer role-play calls from scripts with written consent of each speaker, freeze them as the test set, and label all results as role-play data"),
 ("R4","Larger ASR models too slow on CPU",
  "medium or large models needed for Kazakh are several times slower than small on the M1 CPU",
  "NFR-3 fails; evaluation runs take too long",
  0.4, 8, round(20*60*ASR_API_USD_PER_MIN*USD_KZT), "8 h integration + 20 h of consented role-play audio x 60 min x $0.006 x 458.57 KZT/$",
  "Diasbek","Mitigate","Median RTF > 1.0 for the selected Kazakh model in BL-07","Use int8 quantization and batched decoding; for role-play data only, compare with a cloud ASR API"),
 ("R5","Personal data exposure",
  "Misconfigured bucket, recordings committed to Git, or a leaked credential",
  "Breach of the Law of the RK on Personal Data and Its Protection; loss of pilot trust",
  0.1, 40, 0, "incident response, rotation and rework 40 h (possible fines not estimated)",
  "Diasbek","Avoid","Secret scan or CI audio check reports a finding; anonymous bucket read succeeds",
  "Block the merge, rotate credentials, remove the object and its history, notify the supervisor"),
 ("R6","Team member unavailable for a week",
  "Illness, exams in other courses or a job",
  "Sprint goal missed; one owner's items stall",
  0.3, 18, 0, "13 h of lost work + 5 h handover",
  "Nursultan","Accept with reserve","A member reports less than 6 h in a sprint week",
  "Use the 46 h reserve; move the member's Should items out; pair on the Must item"),
 ("R7","Scope creep from the diploma specification",
  "The diploma design has 26 detailed requirements that exceed six weeks of work",
  "Must items not finished by the ETR",
  0.4, 20, 0, "20 h of work on non-MVP features",
  "Dameli","Avoid","An item not in the Must list is started while a Must item of the same sprint is open",
  "Stop the item, return it to the backlog, review scope at sprint planning"),
 ("R8","Third-party model or library change",
  "Gated model access (pyannote), API deprecation (whisper-1 shutdown announced for Feb 2027) or a breaking faster-whisper release",
  "Rework of the ASR Adapter or Diarizer",
  0.2, 12, 0, "12 h adapter rework",
  "Nursultan","Mitigate","A pinned dependency fails to install or a model is withdrawn",
  "Pin versions in requirements files, keep the ASR Adapter interface, keep a cached model copy"),
 ("R9","Integration delays between Web App, API Service and Speech Worker",
  "Interfaces change while three people work in parallel",
  "End-to-end demo not ready for MTR or ETR",
  0.4, 16, 0, "16 h of integration fixes",
  "Dameli","Mitigate","The end-to-end smoke test fails for more than 2 days",
  "Freeze the API contract (OpenAPI) at sprint start; run the smoke test in CI"),
]

SPRINTS = [
 ("S0","Week 3, 21 - 25 Dec 2026","PA2 package: SRS, backlog, risks, architecture, proof of concept","PA2 components A-I","-", "-"),
 ("S1","Weeks 5-6, 4 - 17 Jan 2027","An authorized upload produces a stored transcript; Kazakh model decided","BL-01 - BL-07",None,SPRINT_CAPACITY),
 ("S2","Weeks 7-8, 18 - 31 Jan 2027","A reviewer sees evidence-linked draft findings and plays the evidence","BL-08 - BL-14",None,SPRINT_CAPACITY),
 ("S3","Weeks 9-10, 1 - 14 Feb 2027","Reviewed findings feed the dashboard and export; evaluation and deployment complete","BL-15 - BL-22",None,SPRINT_CAPACITY),
]

MILESTONES = [
 ("M1","PA2 report and slides submitted","25 Dec 2026 (LMS deadline 25 Dec, 23:59)"),
 ("M1a","PA2 design review","Date not confirmed"),
 ("M2","MTR: proof of concept and Sprint 1 progress","Week 5, 4 - 10 Jan 2027 (provisional)"),
 ("M3","PA3: implementation increment","Week 6, by 17 Jan 2027 (provisional)"),
 ("M4","PA4: testing and evaluation","Week 8, by 31 Jan 2027 (provisional)"),
 ("M5","Feature freeze","7 Feb 2027 (team target)"),
 ("M6","ETR / final course defense","Week 10, 8 - 14 Feb 2027 (provisional)"),
]

# requirement id -> architecture component(s)
COMPONENT = {
 "FR-1":"API Service / Auth Module","FR-2":"API Service / Auth Module","FR-3":"API Service / Import Module",
 "FR-4":"API Service / Import Module","FR-5":"API Service / Upload Module","FR-6":"API Service / Upload Module; Object Storage",
 "FR-7":"Speech Worker / Job Runner","FR-8":"Speech Worker / ASR Adapter","FR-9":"Speech Worker / Diarizer",
 "FR-10":"Web App; API Service / Review Module","FR-11":"Speech Worker / Objection Detector, Evidence Linker",
 "FR-12":"Speech Worker / Action Extractor, Evidence Linker","FR-13":"API Service / Review Module",
 "FR-14":"Web App; Object Storage","FR-15":"API Service / Analytics Module; Web App","FR-16":"API Service / Analytics Module",
 "FR-17":"API Service / Analytics Module","FR-18":"API Service / Retention Module; Speech Worker / Deletion Handler",
 "FR-19":"(none in MVP)","FR-20":"(none)",
 "NFR-1":"API Service / Analytics Module; PostgreSQL Database","NFR-2":"Web App","NFR-3":"Speech Worker / ASR Adapter",
 "NFR-4":"Speech Worker / ASR Adapter, WER Scorer","NFR-5":"Speech Worker / Evidence Linker, Extraction Scorer",
 "NFR-6":"Speech Worker / Extraction Scorer","NFR-7":"API Service / Auth Module; Object Storage",
 "NFR-8":"API Service / Upload Module, Retention Module","NFR-9":"All containers (CI)",
}
EMPTY_NOTE = {
 "FR-19":"Component cell empty: the Could item is deferred after the course, so no component is designed yet; the test is written for the future connector.",
 "FR-20":"Component cell empty on purpose: Won't item; no component may write to a CRM. T-FR-20 checks this absence.",
}

def reqs_backlog(rid):
    return [b[0] for b in BACKLOG if rid in [x.strip() for x in b[2].split(",")]]

def risk_cost(r):
    hours, extra = r[5], r[6]
    return hours * RATE + extra

def risk_ev(r):
    return round(r[4] * risk_cost(r))

def sprint_items(sid):
    return [b for b in BACKLOG if b[6] == sid]

def must_total():
    return sum(b[4] for b in BACKLOG if b[3] == "Must")
