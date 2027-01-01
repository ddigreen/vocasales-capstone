# VocaSales. Capstone Project

A sales analytics system that links recorded sales calls to deal records, transcribes them, and shows
objections and next actions with links to the exact fragment of the recording for human review.

Capstone Project, group SE-2402, Astana IT University, academic year 2026-2027.
Team: Dameli Taubasar, Diasbek Amangeldiyev, Nursultan Tursunbaev.
Supervisor: Orynbek Alibek Sarsenbekuly.

## Prototype

![Calls page of a sales representative: the upload panel and the list of calls](docs/mtr/calls-page.jpg)

![Call page: the recording, the transcript and the objections](docs/mtr/call-page.jpg)

![Dashboard: lost deals and their confirmed objections](docs/mtr/dashboard.jpg)

A sales representative uploads a call and links it to a deal. The Speech Worker turns the call into text on the
same computer and finds objections and next actions. Each finding has a quote and its time in the recording. A
person listens, then confirms, corrects or rejects it. The dashboard counts only findings that a person reviewed.
The calls can be searched by the words that were said.

The interface is in English and Russian. Hints explain each page on the first visit, and the button "Show hints" opens
them again.

### Requirements

- Python 3.10 or newer, Node.js 20 or newer, PostgreSQL 14 or newer (`brew install postgresql@14`) or Docker.
- About 1 GB of free disk space. The first transcription downloads the Whisper `small` model.
- macOS for the synthetic demo calls. On another system, copy the folder `.local/demo_calls` from a teammate's Mac.

### Install

```bash
python3 -m venv .venv
.venv/bin/pip install -r src/requirements-dev.txt
.venv/bin/python scripts/make_demo_calls.py
```

### Run

```bash
.venv/bin/python scripts/vocasales.py up
```

Open http://localhost:8000. In a second terminal, load the demo data. This takes about one minute:

```bash
.venv/bin/python scripts/vocasales.py seed
```

The first page lists the demo accounts. They are invented people. To start again with clean data, stop the
program with Ctrl+C and run `.venv/bin/python scripts/vocasales.py reset`.

The script keeps its own PostgreSQL in `.local/pg` on port 55432. It does not use other PostgreSQL servers on
the computer.

### PostgreSQL in Docker

```bash
docker compose up -d
export VOCASALES_DATABASE_URL=postgresql://vocasales:vocasales@127.0.0.1:55433/vocasales
```

Then run the same commands.

### Tests

```bash
.venv/bin/ruff check src tests scripts
.venv/bin/python -m pytest tests
```

The system tests create a temporary PostgreSQL and delete it. To use a running server, set
`VOCASALES_TEST_DATABASE_URL`.

### Code

| Folder | Content |
|---|---|
| `src/web` | Web App (React, TypeScript) |
| `src/api` | API Service (FastAPI): sign-in, import, upload, review, search, dashboard, deletion |
| `src/worker/speech_worker` | Speech Worker: job queue, transcription, objections, next actions, evidence |
| `src/db/migrations` | PostgreSQL schema |
| `src/common` | Settings, database connection, audio storage |
| `demo` | Invented accounts, deals and call scripts |
| `tests/python`, `tests/system` | Tests from PA2, tests of the whole system |

## Contents

- [docs/mtr](docs/mtr): prototype demonstration: scenario, initial results, progress against the plan.

- [docs/pa2](docs/pa2): PA2 package (requirements, plan and design). The components are added during the assignment.
- [docs/pa2/A_srs.md](docs/pa2/A_srs.md): software requirements specification.
- [docs/ai-log.md](docs/ai-log.md): AI use log.

## Relation to the diploma project

The Capstone Project has the same topic as the team members' diploma project and uses its research and design
materials. The diploma project has a different team and its own repository, where its contributors are listed:
[sales-analytics-stt](https://github.com/ddigreen/sales-analytics-stt).

## Data rules

Recordings, transcripts of real calls, credentials and personal contacts are not stored in this repository.
