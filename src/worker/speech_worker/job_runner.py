"""Job Runner: takes work from the PostgreSQL job table (ADR-002, FR-7).

Three rules keep the queue correct:
1. Claim. `FOR UPDATE SKIP LOCKED` lets several workers claim jobs without taking the same one.
2. Lease. A claimed job belongs to the worker until `lease_until`. A live worker keeps extending it.
   If the worker dies, the lease expires and another worker takes the job.
3. Fence. Every claim gets a new `lease_id`. Results are saved only while that id is still on the job,
   so a worker that froze and woke up late cannot overwrite the result of the worker that replaced it.
"""

from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass
from typing import Optional
from uuid import UUID, uuid4

from psycopg.types.json import Jsonb

from common.db import connect

from .asr_adapter import Segment, Transcript
from .deletion_handler import delete_call_content
from .extraction import DraftFinding, extract_findings
from .waveform import waveform_peaks

log = logging.getLogger("speech_worker")
MAX_ATTEMPTS = 3  # the first run and two automatic retries (FR-7)
RETENTION_CHECK_SECONDS = 30


class LeaseLost(RuntimeError):
    """Another worker owns the job now; this result must not be saved."""


@dataclass(frozen=True)
class Job:
    job_id: UUID
    call_id: UUID
    kind: str
    attempts: int
    lease_id: UUID


class JobRunner:
    def __init__(self, database_url: str, storage, asr, *, lease_seconds: float = 60, worker_id: str = "worker-1",
                 retry_delay_seconds: float = 2):
        self.database_url = database_url
        self.storage = storage
        self.asr = asr
        self.lease_seconds = lease_seconds
        self.worker_id = worker_id
        self.retry_delay_seconds = retry_delay_seconds

    # ---- queue ---------------------------------------------------------------------------------

    def claim(self) -> Optional[Job]:
        lease_id = uuid4()
        with connect(self.database_url) as conn:
            conn.execute(
                "UPDATE jobs SET status = 'failed', lease_id = NULL, lease_until = NULL, finished_at = now(), "
                "error = coalesce(error, 'The worker stopped during processing') "
                "WHERE status = 'processing' AND lease_until < now() AND attempts >= %s", (MAX_ATTEMPTS,))
            row = conn.execute(
                """
                UPDATE jobs SET status = 'processing', attempts = attempts + 1, progress = 0, lease_id = %(lease)s,
                       lease_until = now() + make_interval(secs => %(secs)s),
                       started_at = coalesce(started_at, now())
                WHERE job_id = (
                    SELECT job_id FROM jobs
                    WHERE attempts < %(max)s
                      AND ((status = 'queued' AND available_at <= now())
                           OR (status = 'processing' AND lease_until < now()))
                    ORDER BY (kind = 'transcribe'), created_at   -- short jobs first, then the oldest
                    LIMIT 1
                    FOR UPDATE SKIP LOCKED)
                RETURNING job_id, call_id, kind, attempts
                """, {"lease": lease_id, "secs": self.lease_seconds, "max": MAX_ATTEMPTS}).fetchone()
        return Job(lease_id=lease_id, **row) if row else None

    def extend(self, job: Job, progress: Optional[float] = None) -> bool:
        """Renew the lease and report progress. Returns False when the job is no longer ours."""
        with connect(self.database_url) as conn:
            cur = conn.execute(
                "UPDATE jobs SET lease_until = now() + make_interval(secs => %s), progress = coalesce(%s, progress) "
                "WHERE job_id = %s AND lease_id = %s AND status = 'processing'",
                (self.lease_seconds, progress, job.job_id, job.lease_id))
            return cur.rowcount == 1

    def _finish(self, conn, job: Job) -> None:
        """Lock the job and mark it completed. Raises if the lease was lost, which rolls everything back."""
        cur = conn.execute(
            "UPDATE jobs SET status = 'completed', progress = 1, error = NULL, lease_id = NULL, lease_until = NULL, "
            "finished_at = now() WHERE job_id = %s AND lease_id = %s AND status = 'processing'",
            (job.job_id, job.lease_id))
        if cur.rowcount != 1:
            raise LeaseLost(str(job.job_id))

    def fail(self, job: Job, error: str) -> None:
        final = job.attempts >= MAX_ATTEMPTS
        with connect(self.database_url) as conn:
            conn.execute(
                "UPDATE jobs SET status = %s, error = %s, lease_id = NULL, lease_until = NULL, progress = 0, "
                "available_at = now() + make_interval(secs => %s), "
                "finished_at = CASE WHEN %s THEN now() END "
                "WHERE job_id = %s AND lease_id = %s AND status = 'processing'",
                ("failed" if final else "queued", error[:500], self.retry_delay_seconds * job.attempts, final,
                 job.job_id, job.lease_id))

    # ---- work ----------------------------------------------------------------------------------

    def run_once(self) -> bool:
        """Process one job. Returns False when the queue is empty."""
        job = self.claim()
        if job is None:
            return False
        log.info("job %s (%s) attempt %s", job.job_id, job.kind, job.attempts)
        stop = threading.Event()
        keeper = threading.Thread(target=self._keep_lease, args=(job, stop), daemon=True)
        keeper.start()
        try:
            {"transcribe": self._transcribe, "extract": self._extract, "delete": self._delete}[job.kind](job)
            log.info("job %s completed", job.job_id)
        except LeaseLost:
            log.warning("job %s: lease lost, result discarded", job.job_id)
        except Exception as exc:  # any error becomes a visible reason and a retry
            log.exception("job %s failed", job.job_id)
            self.fail(job, f"{type(exc).__name__}: {exc}")
        finally:
            stop.set()
            keeper.join()
        return True

    def _keep_lease(self, job: Job, stop: threading.Event) -> None:
        while not stop.wait(min(self.lease_seconds / 3, 5)):
            try:
                self.heartbeat()
                if not self.extend(job):
                    return
            except Exception:  # a short database outage must not kill the transcription
                log.exception("job %s: could not extend the lease", job.job_id)

    def _transcribe(self, job: Job) -> None:
        with connect(self.database_url) as conn:
            call = conn.execute("SELECT audio_key, language, recorded_at, deleted_at FROM calls WHERE call_id = %s",
                                (job.call_id,)).fetchone()
        if call["deleted_at"] is not None:
            with connect(self.database_url) as conn:
                self._finish(conn, job)
            return
        path = str(self.storage.path(call["audio_key"]))
        peaks = waveform_peaks(path)
        last_report = [0.0]

        def report(share: float) -> None:
            if time.monotonic() - last_report[0] >= 0.5:
                last_report[0] = time.monotonic()
                self.extend(job, share)

        # Mixed speech has no language hint. For one language the hint avoids wrong detection
        # (in the PoC Whisper labelled a Kazakh clip as Pashto).
        hint = None if call["language"] == "mixed" else call["language"]
        transcript = self.asr.transcribe(path, language=hint, on_progress=report)
        findings = extract_findings(transcript.segments, call["recorded_at"].date())

        with connect(self.database_url) as conn:  # one transaction: all of the result or nothing
            self._finish(conn, job)
            state = conn.execute("SELECT deleted_at FROM calls WHERE call_id = %s FOR UPDATE",
                                 (job.call_id,)).fetchone()
            if state["deleted_at"] is not None:  # deleted while we were transcribing: save nothing
                return
            transcript_id = _insert_transcript(conn, job.call_id, transcript)
            segment_ids = _insert_segments(conn, transcript_id, transcript.segments)
            for finding in findings:
                _insert_finding(conn, transcript_id, finding, segment_ids)
            # Kazakh misses the accuracy target and mixed speech has none yet (PoC, risk R1),
            # so a person checks these transcripts before findings can be confirmed.
            conn.execute("UPDATE calls SET waveform = %s, transcript_check = %s WHERE call_id = %s",
                         (Jsonb(peaks), "not_needed" if call["language"] == "ru" else "required", job.call_id))

    def _extract(self, job: Job) -> None:
        """After a transcript correction, look for findings in the edited segments of the newest version."""
        with connect(self.database_url) as conn:
            self._finish(conn, job)
            call = conn.execute("SELECT recorded_at FROM calls WHERE call_id = %s FOR UPDATE",
                                (job.call_id,)).fetchone()
            latest = conn.execute("SELECT transcript_id FROM transcripts WHERE call_id = %s "
                                  "ORDER BY version DESC LIMIT 1", (job.call_id,)).fetchone()
            if latest is None:
                return
            rows = conn.execute("SELECT segment_id, start_s, end_s, text, edited FROM segments "
                                "WHERE transcript_id = %s ORDER BY idx", (latest["transcript_id"],)).fetchall()
            known = {(r["type"], r["category"], r["segment_id"]) for r in conn.execute(
                "SELECT f.type, f.category, e.segment_id FROM findings f JOIN evidence e USING (finding_id) "
                "WHERE f.transcript_id = %s", (latest["transcript_id"],))}
            segments = [Segment(r["start_s"], r["end_s"], r["text"]) for r in rows]
            for finding in extract_findings(segments, call["recorded_at"].date()):
                if finding.evidence is None:
                    continue
                cited = [rows[i] for i in finding.evidence.segment_indexes]
                if any(r["edited"] for r in cited) and not any(
                        (finding.type, finding.category, r["segment_id"]) in known for r in cited):
                    _insert_finding(conn, latest["transcript_id"], finding, [r["segment_id"] for r in rows])

    def _delete(self, job: Job) -> None:
        with connect(self.database_url) as conn:
            self._finish(conn, job)
            delete_call_content(conn, self.storage, job.call_id)

    # ---- worker loop ---------------------------------------------------------------------------

    def heartbeat(self) -> None:
        with connect(self.database_url) as conn:
            conn.execute("INSERT INTO workers (worker_id, model_name) VALUES (%s, %s) "
                         "ON CONFLICT (worker_id) DO UPDATE SET last_seen = now(), model_name = excluded.model_name",
                         (self.worker_id, self.asr.model_name))

    def expire_calls(self) -> int:
        """Hide calls that are older than the retention period of their team and queue their deletion (FR-18)."""
        with connect(self.database_url) as conn:
            return conn.execute(
                """
                WITH expired AS (
                    UPDATE calls c SET deleted_at = now() FROM deals d JOIN teams t USING (team_id)
                    WHERE d.deal_id = c.deal_id AND c.deleted_at IS NULL
                      AND c.created_at < now() - make_interval(days => t.retention_days)
                    RETURNING c.call_id, d.team_id
                ), queued AS (
                    INSERT INTO jobs (call_id, kind) SELECT call_id, 'delete' FROM expired
                )
                INSERT INTO audit_log (team_id, action, entity, entity_id)
                SELECT team_id, 'call.retention_expired', 'call', call_id::text FROM expired
                """).rowcount

    def run_forever(self, poll_seconds: float, stop: threading.Event) -> None:
        next_check = 0.0
        while not stop.is_set():
            try:
                self.heartbeat()
                if time.monotonic() >= next_check:
                    self.expire_calls()
                    next_check = time.monotonic() + RETENTION_CHECK_SECONDS
                if self.run_once():
                    continue
            except Exception:  # for example, the database restarts: keep the worker alive and try again
                log.exception("queue error")
            stop.wait(poll_seconds)


def _insert_transcript(conn, call_id, transcript: Transcript) -> int:
    return conn.execute(
        "INSERT INTO transcripts (call_id, version, language, language_probability, model_name, processing_s) "
        "VALUES (%s, 1, %s, %s, %s, %s) RETURNING transcript_id",
        (call_id, transcript.language, transcript.language_probability, transcript.model_name,
         transcript.processing_seconds)).fetchone()["transcript_id"]


def _insert_segments(conn, transcript_id: int, segments) -> list[int]:
    return [conn.execute("INSERT INTO segments (transcript_id, idx, start_s, end_s, text) "
                         "VALUES (%s, %s, %s, %s, %s) RETURNING segment_id",
                         (transcript_id, i, s.start, s.end, s.text)).fetchone()["segment_id"]
            for i, s in enumerate(segments)]


def _insert_finding(conn, transcript_id: int, finding: DraftFinding, segment_ids: list[int]) -> None:
    finding_id = conn.execute(
        "INSERT INTO findings (transcript_id, type, category, due_text, due_date) VALUES (%s, %s, %s, %s, %s) "
        "RETURNING finding_id",
        (transcript_id, finding.type, finding.category, finding.due_text, finding.due_date)).fetchone()["finding_id"]
    if finding.evidence:
        for index in finding.evidence.segment_indexes:
            conn.execute("INSERT INTO evidence (finding_id, segment_id, quote, overlap) VALUES (%s, %s, %s, %s)",
                         (finding_id, segment_ids[index], finding.quote, finding.evidence.overlap))
