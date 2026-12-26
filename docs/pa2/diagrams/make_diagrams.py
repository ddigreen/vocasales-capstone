"""Draws the PA2 C4/UML diagrams as PNG files (matplotlib).

Usage: python make_diagrams.py <repository root>
Output: docs/pa2/diagrams/D1..D5 *.png. Component names match docs/pa2 and src/worker/speech_worker.
"""
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Ellipse

OUT = Path(sys.argv[1]) / "docs" / "pa2" / "diagrams"
OUT.mkdir(parents=True, exist_ok=True)
plt.rcParams["font.family"] = "DejaVu Sans"

DARK, BLUE, LIGHT, GRAY, RED = "#2B2F36", "#1F5FAE", "#5BB3E8", "#8A9099", "#C0392B"
FILL = {"person": DARK, "system": BLUE, "container": BLUE, "component": LIGHT, "external": GRAY, "db": BLUE, "planned": "#E3EAF2"}
TEXT = {"person": "white", "system": "white", "container": "white", "component": DARK, "external": "white", "db": "white", "planned": DARK}


def fig(w, h, title, notation):
    f, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, w); ax.set_ylim(0, h); ax.axis("off")
    ax.text(0.25, h - 0.3, title, fontsize=15, fontweight="bold", color=DARK, va="top")
    ax.text(0.25, h - 0.72, notation, fontsize=9.5, color="#555", va="top")
    return f, ax


def box(ax, x, y, w, h, title, sub="", kind="container", risky=False, fs=10.5):
    if kind == "db":
        ax.add_patch(Rectangle((x, y + 0.12), w, h - 0.24, fc=FILL[kind], ec=FILL[kind], zorder=2))
        ax.add_patch(Ellipse((x + w/2, y + 0.12), w, 0.24, fc=FILL[kind], ec=FILL[kind], zorder=2))
        ax.add_patch(Ellipse((x + w/2, y + h - 0.12), w, 0.24, fc="#3A78C4", ec="white", lw=1, zorder=3))
    else:
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12",
                                    fc=FILL[kind], ec=RED if risky else ("#8FA3B8" if kind == "planned" else FILL[kind]),
                                    lw=3 if risky else 1.1, ls="--" if kind == "planned" else "-", zorder=2))
    multi = "\n" in sub
    ty = y + h - 0.3 if multi else y + h/2 + (0.14 if sub else 0)
    ax.text(x + w/2, ty, title, ha="center", va="center", fontsize=fs, fontweight="bold", color=TEXT[kind], zorder=4)
    if sub:
        ax.text(x + w/2, y + h - 0.5 if multi else y + h/2 - 0.2, sub, ha="center", va="top" if multi else "center",
                fontsize=fs - 2.5, color=TEXT[kind], zorder=4, linespacing=1.1)
    return (x, y, w, h)


def edge(b, side, t=0.5):
    x, y, w, h = b
    return {"l": (x, y + h*t), "r": (x + w, y + h*t), "t": (x + w*t, y + h), "b": (x + w*t, y)}[side]


def label(ax, x, y, text, fs=8, ha="center"):
    ax.text(x, y, text, ha=ha, va="center", fontsize=fs, color="#222", zorder=5,
            bbox=dict(fc="white", ec="none", pad=1.0, alpha=0.95))


def arrow(ax, pts, text="", at=None, fs=8, ls="-", ha="center"):
    """Polyline arrow through pts; the head is on the last point. Label at `at` (x, y)."""
    for a, b in zip(pts[:-2], pts[1:-1]):
        ax.plot([a[0], b[0]], [a[1], b[1]], color="#444", lw=1.2, ls=ls, zorder=1)
    ax.annotate("", xy=pts[-1], xytext=pts[-2], arrowprops=dict(arrowstyle="-|>", color="#444", lw=1.2, ls=ls,
                shrinkA=0, shrinkB=2), zorder=1)
    if text:
        label(ax, *(at or ((pts[0][0] + pts[-1][0]) / 2, (pts[0][1] + pts[-1][1]) / 2)), text, fs, ha)


def legend(ax, x, y, items, extra=""):
    for i, (kind, name) in enumerate(items):
        ax.add_patch(Rectangle((x, y - i*0.32), 0.3, 0.2, fc=FILL[kind], ec="#8FA3B8" if kind == "planned" else FILL[kind],
                               ls="--" if kind == "planned" else "-"))
        ax.text(x + 0.4, y - i*0.32 + 0.1, name, fontsize=8.5, va="center")
    if extra:
        ax.text(x, y - len(items)*0.32 + 0.05, extra, fontsize=8, va="top", color="#444")


def boundary(ax, x, y, w, h, text, where="top"):
    ax.add_patch(Rectangle((x, y), w, h, fc="none", ec=GRAY, ls="--", lw=1.2, zorder=0))
    ty = y + h - 0.12 if where == "top" else y + 0.12
    ax.text(x + 0.12, ty, text, fontsize=9, color="#555", va="top" if where == "top" else "bottom", fontweight="bold")


def save(f, name):
    f.savefig(OUT / f"{name}.png", dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(f)


# ---------- D1 system context ----------
f, ax = fig(14, 7.4, "Figure D1. VocaSales system context",
            "Notation: C4 model, level 1 (system context). Arrows are labelled interactions.")
people = [("Sales representative", "uploads calls, reviews own findings", 4.2),
          ("Sales manager", "imports deal CSV, reviews team findings", 3.75),
          ("Analyst", "filters, compares, exports reports", 3.25),
          ("Administrator", "manages access, retention, deletion", 2.8)]
sysb = box(ax, 6.2, 2.6, 3.4, 1.8, "VocaSales", "[Software system]\nimport, transcription, evidence,\nhuman review, analytics", "system")
for i, (name, rel, ty) in enumerate(people):
    py = 5.2 - i * 1.5
    pb = box(ax, 0.4, py, 2.5, 0.9, name, "[Person]", "person")
    arrow(ax, [edge(pb, "r"), (6.2, ty)], rel, ((2.9 + 6.2) / 2, (py + 0.45 + ty) / 2 + 0.22))
crm = box(ax, 11.3, 4.7, 2.4, 0.9, "External CRM", "[External system]", "external")
aud = box(ax, 11.3, 1.4, 2.4, 0.9, "Audio source", "[External system]", "external")
arrow(ax, [edge(crm, "l"), (9.6, 4.0)], "deal rows as CSV export\n(no live link, no write-back)", (10.2, 4.9))
arrow(ax, [edge(aud, "l"), (9.6, 3.0)], "authorized WAV/MP3 recordings\nwith consent and recording IDs", (10.2, 2.0))
legend(ax, 6.2, 1.5, [("person", "Person"), ("system", "System in scope"), ("external", "External system")])
save(f, "D1_context")

# ---------- D2 containers ----------
f, ax = fig(13.6, 7.8, "Figure D2. VocaSales containers",
            "Notation: C4 model, level 2 (container). Red outline: riskiest container, tested by the proof of concept (docs/pa2/F_poc_report.md).")
users = box(ax, 0.3, 5.05, 2.6, 0.9, "Users", "[Person: representative, manager,\nanalyst, administrator]", "person", fs=10)
boundary(ax, 3.4, 0.2, 9.9, 6.35, "VocaSales [software system]")
web = box(ax, 4.0, 5.0, 2.8, 1.0, "Web App", "[React, TypeScript]\nupload, review, dashboard", "container")
obj = box(ax, 10.0, 4.9, 2.7, 1.2, "Object Storage", "[S3-compatible, private]\naudio files", "db", fs=10)
api = box(ax, 4.0, 2.55, 2.8, 1.15, "API Service", "[Python, FastAPI]\nauth, import, upload, review,\nanalytics, retention", "container")
wrk = box(ax, 9.85, 2.55, 3.0, 1.15, "Speech Worker", "[Python, faster-whisper]\nASR, extraction, evidence,\ndeletion", "container", risky=True)
db = box(ax, 6.6, 0.45, 3.0, 1.25, "PostgreSQL Database", "[PostgreSQL 16]\ndeals, calls, jobs, transcripts,\nfindings, reviews, audit", "db", fs=10)
arrow(ax, [edge(users, "r"), edge(web, "l")], "uses [HTTPS]", (3.45, 5.75))
arrow(ax, [(6.8, 5.5), (10.0, 5.5)], "streams evidence audio [signed URL, HTTPS]", (8.4, 5.75))
arrow(ax, [edge(web, "b"), edge(api, "t")], "JSON API [HTTPS]", (5.4, 4.35))
arrow(ax, [(6.8, 3.55), (10.0, 5.0)], "stores uploaded audio [S3 API]", (8.25, 4.45))
arrow(ax, [(6.8, 3.0), (9.85, 3.0)], "job queued as a row in the jobs table\n(no direct call)", (8.33, 3.32), ls="--")
arrow(ax, [edge(wrk, "t"), (11.35, 4.9)], "reads audio,\ndeletes objects\n[S3 API]", (12.45, 4.3))
arrow(ax, [edge(api, "b"), (6.6, 1.1)], "reads/writes [SQL]", (5.15, 1.75))
arrow(ax, [edge(wrk, "b"), (9.6, 1.1)], "claims jobs (SKIP LOCKED),\nwrites transcripts and\ndraft findings [SQL]", (11.55, 1.5))
legend(ax, 0.3, 1.5, [("person", "Person"), ("container", "Container")], "Dashed arrow: indirect\ncoordination through\nthe database")
save(f, "D2_container")

# ---------- D3a API Service components ----------
f, ax = fig(13.6, 6.9, "Figure D3a. API Service components",
            "Notation: C4 model, level 3 (component). Planned modules of src/api; each serves the requirements shown.")
boundary(ax, 3.0, 0.3, 7.6, 5.55, "API Service [container: Python, FastAPI]")
webb = box(ax, 0.2, 2.75, 2.2, 0.95, "Web App", "[container]", "container")
comps = [("Auth Module", "FR-1, FR-2, NFR-7"), ("Import Module", "FR-3, FR-4"), ("Upload Module", "FR-5, FR-6, NFR-8"),
         ("Review Module", "FR-9, FR-10, FR-13"), ("Analytics Module", "FR-15, FR-16, FR-17"), ("Retention Module", "FR-18")]
for i, (n, r) in enumerate(comps):
    box(ax, 3.35 + (i % 2) * 3.6, 4.3 - (i // 2) * 1.5, 3.2, 0.95, n, f"[component] {r}", "component", fs=10)
ax.text(6.8, 0.55, "Every module checks role and team scope through Auth Module before any query.", fontsize=8.5, ha="center", color="#333")
dbb = box(ax, 11.6, 3.7, 1.9, 1.25, "PostgreSQL\nDatabase", "", "db", fs=9.5)
objb = box(ax, 11.6, 1.1, 1.9, 1.25, "Object\nStorage", "", "db", fs=9.5)
arrow(ax, [edge(webb, "r"), (3.0, 3.225)], "HTTPS JSON\n(OpenAPI)", (2.7, 3.75))
arrow(ax, [(10.6, 4.3), (11.6, 4.3)], "all modules\n[SQL]", (11.1, 4.85))
arrow(ax, [(10.6, 1.7), (11.6, 1.7)], "Upload and\nRetention\n[S3 API]", (11.1, 2.5))
legend(ax, 0.2, 1.4, [("container", "Container"), ("component", "Component")])
save(f, "D3a_api_components")

# ---------- D3b Speech Worker components ----------
f, ax = fig(15.6, 7.6, "Figure D3b. Speech Worker components",
            "Notation: C4 model, level 3 (component). Light blue: code in src/worker/speech_worker (PoC). Dashed: planned.")
boundary(ax, 2.7, 0.25, 10.75, 6.3, "Speech Worker [container: Python, faster-whisper]", where="bottom")
ax.set_ylim(-0.1, 7.6)
dbb = box(ax, 0.2, 4.3, 2.0, 1.25, "PostgreSQL\nDatabase", "", "db", fs=9.5)
objb = box(ax, 0.2, 1.5, 2.0, 1.25, "Object\nStorage", "", "db", fs=9.5)
tsb = box(ax, 13.9, 0.95, 1.6, 1.2, "Test set", "[files] manifest,\nmanual transcripts,\nannotations", "external", fs=9.5)
W, H = 2.8, 0.95
X = [3.1, 6.7, 10.3]
Y = [5.0, 3.05, 1.05]
jr = box(ax, X[0], Y[0], W, H, "Job Runner", "[planned] FR-7", "planned", fs=10)
asr = box(ax, X[1], Y[0], W, H, "ASR Adapter", "asr_adapter.py  FR-8", "component", fs=10)
dia = box(ax, X[2], Y[0], W, H, "Diarizer", "[planned] FR-9", "planned", fs=10)
od = box(ax, X[0], Y[1], W, H, "Objection Detector", "objection_detector.py  FR-11", "component", fs=10)
ae = box(ax, X[1], Y[1], W, H, "Action Extractor", "[planned] FR-12", "planned", fs=10)
el = box(ax, X[2], Y[1], W, H, "Evidence Linker", "evidence_linker.py  FR-11, NFR-5", "component", fs=10)
dh = box(ax, X[0], Y[2], W, H, "Deletion Handler", "[planned] FR-18", "planned", fs=10)
ws = box(ax, X[1], Y[2], W, H, "WER Scorer", "wer_scorer.py  NFR-4", "component", fs=10)
es = box(ax, X[2], Y[2], W, H, "Extraction Scorer", "[planned] NFR-5, NFR-6", "planned", fs=10)
arrow(ax, [(3.1, 5.47), (2.2, 5.0)], "", fs=7.5)
label(ax, 1.2, 6.0, "claims jobs; saves transcript\nand findings [SQL]", fs=7.5)
arrow(ax, [(3.1, 5.15), (2.9, 5.15), (2.9, 2.45), (2.2, 2.45)], "reads\naudio", (2.9, 3.9), fs=7.5)
arrow(ax, [edge(dh, "l", 0.35), (2.2, 1.75)], "deletes\nobjects", (2.65, 1.12), fs=7.5)
arrow(ax, [edge(dh, "b", 0.5), (4.5, 0.08), (0.06, 0.08), (0.06, 4.9), (0.2, 4.9)], "deletes rows [SQL]", (2.3, 0.08), fs=7.5)
arrow(ax, [edge(jr, "r"), edge(asr, "l")], "audio\nfile", (6.3, 5.72), fs=7)
arrow(ax, [edge(asr, "r"), edge(dia, "l")], "segments", (9.9, 5.72), fs=7)
arrow(ax, [edge(asr, "b", 0.3), edge(od, "t", 0.7)], "segments", (6.4, 4.45), fs=7.5)
arrow(ax, [edge(asr, "b", 0.6), edge(ae, "t", 0.6)], "segments", (8.9, 4.45), fs=7.5)
arrow(ax, [edge(ae, "r"), edge(el, "l")], "draft\nactions", (9.9, 3.82), fs=7)
arrow(ax, [edge(od, "b", 0.5), (4.5, 2.6), (11.0, 2.6), edge(el, "b", 0.25)], "draft objections with quotes", (8.1, 2.6), fs=7.5)
arrow(ax, [edge(el, "r"), (13.2, 3.525), (13.2, 6.3), (4.5, 6.3), edge(jr, "t")], "anchored findings; unanchored items are not marked 'supported'", (8.8, 6.3), fs=7.5)
arrow(ax, [edge(ws, "b"), (8.1, 0.55), (14.7, 0.55), edge(tsb, "b")], "reads reference transcripts", (11.3, 0.55), fs=7.5, ls=":")
arrow(ax, [edge(es, "r"), (13.9, 1.525)], "reads\nannotations", (13.55, 2.25), fs=7.5, ls=":")
legend(ax, 13.75, 6.0, [("component", "PoC code"), ("planned", "Planned"), ("external", "Data files")],
       "Dotted: offline\nevaluation, not in\nthe request path")
save(f, "D3b_worker_components")

# ---------- D4 sequence ----------
f, ax = fig(15.2, 10.2, "Figure D4. Core scenario: upload a call, then review an evidence-linked objection",
            "Notation: UML 2.5 sequence diagram. Solid arrow: synchronous call; dashed arrow: return; numbers give the order.")
parts = ["Sales\nrepresentative", "Web App", "API Service", "PostgreSQL\nDatabase", "Object\nStorage", "Speech Worker"]
xs = [1.0 + i * 2.55 for i in range(len(parts))]
top = 8.35
for x, p in zip(xs, parts):
    kind = "person" if p.startswith("Sales") else ("db" if ("Database" in p or "Storage" in p) else "container")
    box(ax, x - 0.9, top, 1.8, 0.75, p, "", kind, risky=(p == "Speech Worker"), fs=9)
    ax.plot([x, x], [0.3, top], ls="--", color="#999", lw=1, zorder=0)
msgs = [
 (0, 1, "1. choose WAV/MP3, deal ID, language, consent", False),
 (1, 2, "2. POST /calls (multipart)", False),
 (2, 2, "3. check role, scope, size, format, consent (FR-1, FR-5, FR-6)", False),
 (2, 4, "4. put audio object", False),
 (2, 3, "5. INSERT call + job (status=queued) in one transaction", False),
 (2, 1, "6. 202 {job_id, status: queued} within 2 s", True),
 (5, 3, "7. claim next job (FOR UPDATE SKIP LOCKED); status=processing", False),
 (5, 4, "8. read audio", False),
 (5, 5, "9. ASR Adapter -> Objection Detector / Action Extractor -> Evidence Linker", False),
 (5, 3, "10. save transcript v1, draft findings + evidence; status=completed", False),
 (0, 1, "11. open the call review page", False),
 (1, 2, "12. GET /calls/{id}/findings", False),
 (2, 3, "13. scoped SELECT (FR-2)", False),
 (2, 1, "14. transcript + draft findings + evidence spans", True),
 (0, 1, "15. select an evidence link", False),
 (1, 4, "16. stream audio from the segment start (signed URL) (FR-14)", False),
 (0, 1, "17. confirm or correct the objection", False),
 (1, 2, "18. PATCH /findings/{id} {status, expected_revision}", False),
 (2, 3, "19. update finding + review event (actor, time, old/new) (FR-13)", False),
 (2, 1, "20. 200 confirmed (or 409 if the revision is stale)", True),
]
y = top - 0.45
ys = []
for a, b, text, ret in msgs:
    ys.append(y)
    if a == b:
        x = xs[a]
        ax.annotate("", xy=(x + 0.05, y - 0.22), xytext=(x + 0.05, y),
                    arrowprops=dict(arrowstyle="-|>", color="#444", connectionstyle="arc3,rad=-1.4"))
        if a == 5:
            ax.text(x - 0.35, y - 0.11, text, fontsize=8, va="center", ha="right", bbox=dict(fc="white", ec="none", pad=0.5))
        else:
            ax.text(x + 0.4, y - 0.11, text, fontsize=8, va="center", ha="left", bbox=dict(fc="white", ec="none", pad=0.5))
        y -= 0.55
        continue
    arrow(ax, [(xs[a], y), (xs[b], y)], ls="--" if ret else "-")
    ax.text((xs[a] + xs[b]) / 2, y + 0.07, text, fontsize=8, ha="center", va="bottom")
    y -= 0.4
ax.add_patch(Rectangle((xs[5] - 0.1, ys[9] - 0.1), 0.2, ys[6] - ys[9] + 0.2, fc=LIGHT, ec=DARK, lw=0.8, zorder=2))
ax.add_patch(Rectangle((xs[2] - 0.1, ys[5] - 0.1), 0.2, ys[1] - ys[5] + 0.2, fc=LIGHT, ec=DARK, lw=0.8, zorder=2))
ax.text(xs[0] - 0.85, (ys[6] + ys[9]) / 2, "asynchronous\nprocessing", fontsize=8, color="#555", va="center", style="italic")
save(f, "D4_sequence_upload_review")

# ---------- D5 data model ----------
f, ax = fig(18.6, 8.9, "Figure D5. VocaSales data model",
            "Notation: UML class diagram (entities, key attributes, multiplicities). PK = primary key, FK = foreign key.")
ax.set_ylim(-0.25, 8.9)
CX = [0.3, 4.0, 7.7, 11.4, 15.1]
ents = {
 "Team": (CX[0], 6.25, ["team_id PK", "name"]),
 "User": (CX[0], 3.0, ["user_id PK", "team_id FK", "email", "password_hash", "role"]),
 "Deal": (CX[1], 5.15, ["deal_id PK", "team_id FK", "source_key", "representative_id FK", "outcome", "amount, currency", "close_date"]),
 "Call": (CX[1], 0.9, ["call_id PK", "deal_id FK", "audio_key", "language", "consent_ref", "recorded_at", "duration_s", "deleted_at"]),
 "Job": (CX[2], 5.4, ["job_id PK", "call_id FK", "status", "attempts", "error", "lease_until"]),
 "Transcript": (CX[2], 2.7, ["transcript_id PK", "call_id FK", "version", "language", "model_name", "processing_s"]),
 "Segment": (CX[2], 0.0, ["segment_id PK", "transcript_id FK", "start_s, end_s", "speaker", "text"]),
 "Finding": (CX[3], 2.7, ["finding_id PK", "transcript_id FK", "type: objection | action", "category", "status: draft | confirmed |", "  corrected | rejected", "revision"]),
 "Evidence": (CX[3], 0.0, ["evidence_id PK", "finding_id FK", "segment_id FK", "quote", "overlap"]),
 "ReviewEvent": (CX[4], 2.7, ["event_id PK", "finding_id FK", "actor_id FK", "action", "old_value, new_value", "created_at"]),
}
pos = {}
for name, (x, y, attrs) in ents.items():
    h = 0.55 + 0.27 * len(attrs); w = 3.0
    ax.add_patch(Rectangle((x, y), w, h, fc="white", ec=BLUE, lw=1.3))
    ax.add_patch(Rectangle((x, y + h - 0.42), w, 0.42, fc=BLUE, ec=BLUE))
    ax.text(x + w/2, y + h - 0.21, name, ha="center", va="center", color="white", fontweight="bold", fontsize=10)
    for i, a in enumerate(attrs):
        ax.text(x + 0.1, y + h - 0.62 - i*0.27, a, fontsize=8, va="center")
    pos[name] = (x, y, w, h)
E = lambda n, s, t=0.5: edge(pos[n], s, t)


def rel(pts, ma, mb, text, at, mpos=None):
    xs_, ys_ = zip(*pts)
    ax.plot(xs_, ys_, color="#444", lw=1.1, zorder=0)
    (m1, m2) = mpos
    ax.text(*m1, ma, fontsize=8.5, color=RED, ha="center", va="center")
    ax.text(*m2, mb, fontsize=8.5, color=RED, ha="center", va="center")
    if text:
        label(ax, *at, text, 7.5)


rel([E("Team", "b"), E("User", "t")], "1", "0..*", "has", (1.8, 5.65), ((2.0, 6.05), (2.1, 5.1)))
rel([E("Team", "r"), (4.0, E("Team", "r")[1])], "1", "0..*", "owns", (3.65, 6.55), ((3.5, 7.0), (3.8, 7.0)))
rel([(3.3, 4.7), (4.0, 5.5)], "1", "0..*", "repre-\nsents", (3.62, 4.3), ((3.42, 5.05), (3.75, 5.65)))
rel([E("Deal", "b"), E("Call", "t")], "1", "0..*", "linked by deal_id", (5.5, 4.4), ((5.7, 4.95), (5.75, 3.85)))
rel([(7.0, 3.3), (7.7, 6.0)], "1", "1", "processed\nby", (7.3, 4.45), ((7.2, 3.65), (7.45, 6.05)))
rel([(7.0, 2.1), (7.7, 3.2)], "1", "0..*", "versions", (7.35, 2.35), ((7.15, 2.6), (7.5, 3.45)))
rel([E("Transcript", "b"), E("Segment", "t")], "1", "1..*", "contains", (9.2, 2.3), ((9.35, 2.55), (9.45, 2.03)))
rel([E("Transcript", "r"), (11.4, E("Transcript", "r")[1])], "1", "0..*", "yields", (11.05, 3.55), ((10.9, 4.05), (11.2, 4.05)))
rel([E("Finding", "b"), E("Evidence", "t")], "1", "1..*", "cited by", (12.9, 2.3), ((13.05, 2.55), (13.15, 2.03)))
rel([E("Evidence", "l"), (10.7, E("Evidence", "l")[1])], "0..*", "1", "points to", (11.05, 0.65), ((11.2, 1.2), (10.9, 1.2)))
rel([E("Finding", "r"), (15.1, E("Finding", "r")[1])], "1", "0..*", "reviewed\nby", (14.75, 3.5), ((14.6, 4.2), (14.95, 4.2)))
rel([(1.8, 3.0), (1.8, -0.2), (16.6, -0.2), (16.6, 2.7)], "1", "0..*", "acts in (actor_id)", (12.0, -0.2), ((2.0, 2.8), (16.85, 2.45)))
ax.text(15.1, 7.6, "Constraints\n- Job.attempts <= 3 (FR-7)\n- a Finding counts as supported only\n  with >= 1 Evidence row (FR-11)\n- every Segment: 0 <= start_s < end_s\n  <= Call.duration_s (FR-8)\n- deletion removes Call content and\n  keeps a content-free audit row (FR-18)",
        fontsize=8, va="top", color="#333")
save(f, "D5_data_model")
print("diagrams ok")
