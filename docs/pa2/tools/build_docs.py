"""Writes docs/pa2 components A, B, C, G, H (CSV + Markdown) from pa2_data."""
import csv, sys
from pathlib import Path
from pa2_data import *

OUT = Path(sys.argv[1]) / "docs" / "pa2"
OUT.mkdir(parents=True, exist_ok=True)

def md_table(header, rows):
    esc = lambda v: str(v).replace("|", "\\|").replace("\n", " ")
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(esc(c) for c in r) + " |" for r in rows]
    return "\n".join(lines)

def write_csv(name, header, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(rows)

kzt = lambda v: f"{v:,.0f}".replace(",", " ")

# ---------- A. SRS ----------
hdr = ["ID", "Type", "Priority", "Requirement", "Acceptance criterion", "Test ID", "Sketch", "User goal covered"]
write_csv("A_requirements.csv", hdr, REQS)
frs = [r for r in REQS if r[0].startswith("FR")]
nfrs = [r for r in REQS if r[0].startswith("NFR")]
goals = sorted({r[7] for r in REQS if r[7] not in ("-",)})
a = f"""# Component A. Software Requirements Specification (SRS)

Project: VocaSales, a sales analytics system based on structured data and speech-to-text technology.
Team: {", ".join(TEAM)}. Version: PA2, December 2026.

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

## 3. Functional requirements ({len(frs)})

Priorities use MoSCoW. Every acceptance criterion is a pass/fail condition; the test identifiers are
defined in the verification column of the traceability table (`docs/pa2/H_traceability.md`).

{md_table(["ID","Priority","Requirement","Acceptance criterion","Test ID","Sketch"], [(r[0],r[2],r[3],r[4],r[5],r[6]) for r in frs])}

## 4. Non-functional requirements ({len(nfrs)})

{md_table(["ID","Type","Priority","Requirement","Measurable acceptance criterion","Test ID","Sketch"], [(r[0],r[1],r[2],r[3],r[4],r[5],r[6]) for r in nfrs])}

## 5. Constraints and assumptions

- Only recordings with a recorded authorization basis enter the system (NFR-8). Role-play recordings made by the team require the written consent of each speaker.
- CSV is the only CRM interface in the MVP (FR-19 is deferred; FR-20 is excluded).
- Speech is processed on a host controlled by the team; recordings are not sent to third-party APIs (ADR-001).
- Reference host for NFR-3: Apple M1, 8 GB RAM, CPU int8 inference. Reference host for NFR-1: 4 vCPU, 8 GB RAM.
- The PoC result (KK WER 69.6-73.9% with whisper small on synthetic clips) means NFR-4 for Kazakh is at risk; see risk R1 and `docs/pa2/F_poc_report.md`.

## 6. Summary

{len(frs)} functional requirements (Must {sum(1 for r in frs if r[2]=='Must')}, Should {sum(1 for r in frs if r[2]=='Should')}, Could {sum(1 for r in frs if r[2]=='Could')}, Won't {sum(1 for r in frs if r[2]=="Won't")}) and
{len(nfrs)} non-functional requirements (Must {sum(1 for r in nfrs if r[2]=='Must')}, Should {sum(1 for r in nfrs if r[2]=='Should')}). Machine-readable copy: `docs/pa2/A_requirements.csv`.
"""
(OUT / "A_srs.md").write_text(a, encoding="utf-8")

# ---------- B. Backlog ----------
bh = ["ID", "Backlog item", "Requirements", "Priority", "Estimate (h)", "Owner", "Sprint"]
rows = [(b[0], b[1], b[2], b[3], b[4], SHORT.get(b[5], b[5]), b[6]) for b in BACKLOG]
write_csv("B_backlog.csv", bh, rows)
# YouTrack CSV import file
with open(OUT / "B_backlog_youtrack_import.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["Summary", "Description", "Priority", "Estimation", "Assignee", "Sprint", "Tags"])
    for b in BACKLOG:
        w.writerow([f"{b[0]} {b[1]}", f"Requirements: {b[2]}. Source: docs/pa2/B_backlog.md", b[3],
                    f"{b[4]}h", SHORT.get(b[5], ""), b[6], ",".join(x.strip() for x in b[2].split(","))])
by_pri = {p: (sum(1 for b in BACKLOG if b[3]==p), sum(b[4] for b in BACKLOG if b[3]==p)) for p in ["Must","Should","Could","Won't"]}
b = f"""# Component B. Product Backlog

Task board: YouTrack project ["VocaSales Capstone" (VSCAP)](https://sales-analytics-stt-team.youtrack.cloud/agiles/204-2/218-5), separate from the diploma project;
sign-in and project access are required. BL-01 to BL-26 are issues VSCAP-1 to VSCAP-26. The import
file `docs/pa2/B_backlog_youtrack_import.csv` creates one issue per item; its summary starts with the backlog ID
and its tags carry the requirement IDs. Machine-readable copy: `docs/pa2/B_backlog.csv`.

The backlog is ordered: Must items first in sprint order, then Should, Could and Won't.
The Must items form the MVP.

{md_table(bh, rows)}

## Totals

| Priority | Items | Estimate (h) |
|---|---|---|
""" + "\n".join(f"| {p} | {n} | {h} |" for p, (n, h) in by_pri.items()) + f"""

The MVP (Must) needs {must_total()} h. Available capacity for Sprints 1-3 is {SPRINT_CAPACITY*3} h
({len(TEAM)} members x {HOURS_PER_WEEK} h/week x 6 weeks). The remaining {SPRINT_CAPACITY*3-must_total()} h are a reserve for course reports
(PA3, PA4, ETR), meetings and defects. Should items BL-23 and BL-24 are started only from this reserve after
the Must items of the current sprint are done. See `docs/pa2/G_plan.md`.

## Estimation method

Estimates are initial ideal hours, including tests and review. The owner of an item confirms or corrects its
estimate at sprint planning. No Must item exceeds 16 h.
"""
(OUT / "B_backlog.md").write_text(b, encoding="utf-8")

# ---------- C. Risks ----------
rh = ["ID","Risk","Cause","Consequence","Probability","Lost work (h)","Cost impact (KZT)","Calculation","Expected cost (KZT)","Owner","Response","Trigger","Action"]
ranked = sorted(RISKS, key=risk_ev, reverse=True)
rrows = []
for r in ranked:
    cost = risk_cost(r)
    calc = f"{r[5]} h x {RATE} KZT/h" + (f" + {kzt(r[6])} KZT" if r[6] else "") + f" = {kzt(cost)}; {r[4]} x {kzt(cost)} = {kzt(risk_ev(r))}"
    rrows.append((r[0], r[1], r[2], r[3], r[4], r[5], kzt(cost), calc, kzt(risk_ev(r)), SHORT[r[8]], r[9], r[10], r[11]))
write_csv("C_risk_register.csv", rh, rrows)
total = sum(risk_ev(r) for r in RISKS)
top = ranked[:3]
c = f"""# Component C. Risk Register

## Method

- Probability: team estimate on a 0-1 scale, based on the PoC result where available (R1, R4).
- Cost impact: lost or extra work in person-hours x labour rate, plus any direct expense.
- Expected cost = probability x cost impact.
- Labour rate: {RATE} KZT/h = {kzt(WAGE_MONTH)} KZT per month / {HOURS_MONTH} h. Source: Bureau of National Statistics of the
  Republic of Kazakhstan, average monthly nominal wage, section "Information and communication", 2025 annual
  ({kzt(WAGE_MONTH)} KZT), https://stat.gov.kz/en/industries/labor-and-income/stat-wags/ . 168 h is the
  standard month for a 40-hour week. Student work is unpaid; the rate values the hours at the market price.
- Direct expense (R4): OpenAI whisper-1 list price USD {ASR_API_USD_PER_MIN} per audio minute
  (https://developers.openai.com/api/docs/models/whisper-1 , checked December 2026), converted at
  {USD_KZT} KZT/USD, official rate of the National Bank of Kazakhstan on 26 Nov 2026
  (https://nationalbank.kz/en/exchangerates/ezhednevnye-oficialnye-rynochnye-kursy-valyut ).
- Ranking is by expected cost. The Project Sketch listed "unsupported findings" second and "pilot data late"
  third; the estimates place them the other way round.

## Register ({len(RISKS)} risks, ranked)

{md_table(["ID","Risk","Cause","Consequence","P","Hours","Cost impact (KZT)","Expected cost (KZT)","Owner","Response"],
          [(r[0],r[1],r[2],r[3],r[4],r[5],kzt(risk_cost(r)),kzt(risk_ev(r)),SHORT[r[8]],r[9]) for r in ranked])}

Total expected cost: {kzt(total)} KZT (about USD {total/USD_KZT:,.0f}).

## Calculations

{md_table(["ID","Rework that makes up the hours","Calculation"], [(r[0], r[7], rr[7]) for r, rr in zip(ranked, rrows)])}

## Response plans for the three most serious risks

""" + "\n".join(f"""### {r[0]}. {r[1]} (owner: {SHORT[r[8]]}, expected cost {kzt(risk_ev(r))} KZT)

- Response type: {r[9]}.
- Trigger: {r[10]}.
- Action: {r[11]}.
- Calculation: {r[5]} h x {RATE} KZT/h{f" + {kzt(r[6])} KZT" if r[6] else ""} = {kzt(risk_cost(r))} KZT; x {r[4]} = {kzt(risk_ev(r))} KZT.
""" for r in top) + f"""
## Triggers and actions for the other risks

{md_table(["ID","Trigger","Action"], [(r[0], r[10], r[11]) for r in ranked[3:]])}

Owners: Dameli Taubasar (R1, R7, R9), Diasbek Amangeldiyev (R3, R4, R5), Nursultan Tursunbaev (R2, R6, R8).
Machine-readable copy: `docs/pa2/C_risk_register.csv`.
"""
(OUT / "C_risk_register.md").write_text(c, encoding="utf-8")

# ---------- G. Plan ----------
srows = []
for s in SPRINTS:
    if s[0] == "S0":
        srows.append((s[0], s[1], s[2], s[3], "PA2 week", "39 h/week"))
        continue
    items = sprint_items(s[0])
    est = sum(x[4] for x in items)
    srows.append((s[0], s[1], s[2], ", ".join(x[0] for x in items), f"{est} h", f"{s[5]} h"))
person = [(n, HOURS_PER_WEEK, HOURS_PER_WEEK*6,
           sum(b[4] for b in BACKLOG if b[3]=="Must" and SHORT.get(b[5])==n)) for n in TEAM]
g = f"""# Component G. Effort Estimate and Sprint Plan

## Available hours

| Team member | Hours per week | Hours in Sprints 1-3 (6 weeks) | Must work assigned (h) |
|---|---|---|---|
""" + "\n".join(f"| {p[0]} | {p[1]} | {p[2]} | {p[3]} |" for p in person) + f"""
| Team total | {HOURS_PER_WEEK*len(TEAM)} | {SPRINT_CAPACITY*3} | {must_total()} |

The weekly figure is the course workload of 13 h per student (10 h independent study + 3 h practice,
syllabus). Each member confirms or corrects this figure at the design review; a lower figure
reduces the Should items first.

## Must estimate against capacity

Must total {must_total()} h <= capacity {SPRINT_CAPACITY*3} h ({must_total()/(SPRINT_CAPACITY*3):.0%}). No scope reduction is required.
The reserve of {SPRINT_CAPACITY*3-must_total()} h covers PA3, PA4 and ETR reports, meetings and defects (risk R6).
Should items (BL-23 Diarizer, 10 h; BL-24 search, 8 h) are taken only from the reserve.
If risk R1 or R3 is triggered, BL-23 and BL-24 are dropped first, so the MVP scope in Section I.B is unchanged.

## Sprints (two weeks each)

{md_table(["Sprint","Dates","Goal","Backlog items","Estimate","Capacity"], srows)}

""" + "\n".join(f"""### {s[0]}: {s[2]}

{md_table(["Item","Owner","Estimate (h)"], [(f"{x[0]} {x[1]}", SHORT.get(x[5],x[5]), x[4]) for x in sprint_items(s[0])])}

Per member: """ + ", ".join(f"{SHORT[o]} {sum(x[4] for x in sprint_items(s[0]) if x[5]==o)} h" for o in SHORT) + f". Capacity per member: {HOURS_PER_WEEK*2} h.\n" for s in SPRINTS[1:]) + f"""

## Milestones

{md_table(["ID","Milestone","Date"], MILESTONES)}

The M1 date is the deadline shown in the LMS. Provisional dates are estimated from the course syllabus
(Week 1 = 7-13 Dec 2026); the team replaces each one with the LMS deadline when it is published. 1-2 January and 7 January are public holidays in Kazakhstan; Sprint 1 already
allows for them through the reserve. The date of the graduation project defense is set by the university.
"""
(OUT / "G_plan.md").write_text(g, encoding="utf-8")

# ---------- H. Traceability ----------
th = ["Requirement","Priority","Backlog item","Architecture component","Test ID","Note"]
trows = []
for r in REQS:
    comp = COMPONENT[r[0]]
    note = EMPTY_NOTE.get(r[0], "")
    trows.append((r[0], r[2], ", ".join(reqs_backlog(r[0])), "" if comp.startswith("(") else comp, r[5], note))
write_csv("H_traceability.csv", th, trows)
tests = """
## Test identifiers

- `T-FR-nn` and `T-NFR-nn`: acceptance tests planned in the sprint of the linked backlog item; each implements the acceptance criterion in `docs/pa2/A_srs.md` word for word.
- `PT-01` to `PT-05`: automated proof-of-concept tests that already run (`tests/python/test_speech_worker.py`):
  PT-01 WER definition and normalization (NFR-4); PT-02 segment timestamp validation (FR-8);
  PT-03 RU/KK/mixed objection detection as drafts (FR-11, FR-13); PT-04 evidence anchoring (FR-11, NFR-5);
  PT-05 real-model transcription of a Russian clip (FR-8, NFR-3).

## Components and the requirements they serve

Every component in `docs/pa2/D_architecture.md` serves at least one requirement:

| Component | Requirements |
|---|---|
"""
comp_map = {}
for rid, comp in COMPONENT.items():
    if comp.startswith("("): continue
    for part in comp.split(";"):
        part = part.strip()
        if "/" in part:
            cont, subs = part.split("/", 1)
            for sub in subs.split(","):
                comp_map.setdefault(f"{cont.strip()} / {sub.strip()}", []).append(rid)
        else:
            comp_map.setdefault(part, []).append(rid)
tests += "\n".join(f"| {k} | {', '.join(v)} |" for k, v in sorted(comp_map.items()))
h = f"""# Component H. Traceability Table

One row per requirement of `docs/pa2/A_srs.md`. Columns link to the backlog (`docs/pa2/B_backlog.md`),
the architecture (`docs/pa2/D_architecture.md`) and the tests.

{md_table(th, trows)}

Empty cells: only the component cells of FR-19 and FR-20 are empty, explained in the Note column.
Every requirement has a backlog item and a test identifier.
{tests}

The PostgreSQL Database container stores the data of every requirement and is listed only where it carries a measurable criterion (NFR-1).
"""
(OUT / "H_traceability.md").write_text(h, encoding="utf-8")
print("ok", OUT)
