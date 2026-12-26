# ADR-002. Process calls asynchronously through a PostgreSQL job table

- Status: accepted (PA2, December 2026). Supersedes the Redis/Celery broker proposed in the diploma design review.
- Defended by: Diasbek Amangeldiyev.

## Context

- FR-6: after the upload completes, the API returns job_id and status within 2 s, while transcription of a
  10-minute call takes minutes (PoC: RTF about 0.4-0.85 with the small model).
- FR-7: status queued / processing / completed / failed; at most two automatic retries; a failure must
  not produce duplicate results.
- NFR-9: a teammate reproduces the demo from the README in <= 30 min, so every extra container has a cost.
- Constraint: three people and six weeks (`docs/pa2/G_plan.md`).

## Options

| Option | For | Against |
|---|---|---|
| A. Synchronous processing inside the upload request | Simplest code | Violates FR-6 (request lasts minutes); a crash loses the work; no retries (FR-7) |
| B. Redis broker with Celery workers, job state in PostgreSQL | Mature retries and scaling; used in the diploma design | Two sources of truth (broker and database) need an outbox and reconciliation; one more container to run and secure; more to explain and test |
| C. Job table in PostgreSQL; workers claim rows with `SELECT ... FOR UPDATE SKIP LOCKED` and a lease | One source of truth; job creation and call creation in one transaction; retries are a column update; no extra container | Polling delay (planned 2 s); throughput limited by the database; a broker is needed if the system scales far beyond the pilot |

## Decision

Option C. The API inserts the call and its job in one transaction and returns 202 (FR-6). The Job Runner
claims the oldest queued job with a lease (`lease_until`), increments `attempts`, and commits the
transcript, findings and `status=completed` in one transaction. A job whose lease expires returns to the
queue until `attempts = 3`, then becomes `failed` with the reason (FR-7).

## Consequences

- Cost: polling adds up to 2 s of delay before processing starts and a small constant database load.
- Limitation: suitable for the pilot volume (hundreds of calls per day); beyond that the team would add
  a broker (option B) behind the same Job Runner interface.
- Benefit: no outbox or reconciliation code, one container fewer (Figure D2), and the retry rule is testable
  with a single database (T-FR-07).
