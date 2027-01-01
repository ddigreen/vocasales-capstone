"""Job queue (FR-6, FR-7, ADR-002) against a real PostgreSQL."""

import threading
import time

from conftest import FakeAsr

from common.db import connect


def job(db):
    return db("SELECT * FROM jobs ORDER BY created_at LIMIT 1")[0]


# T-FR-06 / ADR-002: the upload answers at once and the call never exists without its job.
def test_upload_returns_a_queued_job_without_waiting_for_the_worker(upload, db):
    started = time.perf_counter()
    response = upload()
    assert time.perf_counter() - started < 2
    assert response.status_code == 202
    body = response.json()
    assert body["status"] == "queued"
    assert db("SELECT call_id::text, status FROM jobs") == [{"call_id": body["call_id"], "status": "queued"}]


def test_a_call_and_its_job_are_saved_together_or_not_at_all(upload, db, settings):
    db("ALTER TABLE jobs ADD CONSTRAINT no_jobs CHECK (false) NOT VALID")
    try:
        upload()
    except Exception:
        pass  # the test client re-raises the server error
    assert db("SELECT count(*) AS n FROM calls")[0]["n"] == 0
    assert not [p for p in settings.storage_dir.rglob("*") if p.is_file()]


# T-FR-07: fails twice, then succeeds -> completed with attempts = 3.
def test_job_that_fails_twice_completes_on_the_third_attempt(upload, worker, db):
    upload()
    runner = worker(FakeAsr(errors=2))
    assert runner.run_once()
    assert (job(db)["status"], job(db)["error"]) == ("queued", "RuntimeError: model error 1")
    assert runner.run_once() and runner.run_once()
    assert (job(db)["status"], job(db)["attempts"], job(db)["error"]) == ("completed", 3, None)
    assert db("SELECT count(*) AS n FROM transcripts")[0]["n"] == 1


# T-FR-07: fails three times -> failed with the reason, and no fourth run.
def test_job_that_always_fails_stops_after_three_attempts(upload, worker, db):
    upload()
    asr = FakeAsr(errors=99)
    runner = worker(asr)
    for _ in range(3):
        assert runner.run_once()
    assert not runner.run_once()
    assert asr.calls == 3
    assert (job(db)["status"], job(db)["attempts"]) == ("failed", 3)
    assert "model error 3" in job(db)["error"]


def test_two_workers_never_take_the_same_job(upload, worker, db):
    for _ in range(6):
        upload()
    claimed, barrier = [], threading.Barrier(6)

    def claim():
        runner = worker()
        barrier.wait()
        claimed.append(runner.claim())

    threads = [threading.Thread(target=claim) for _ in range(6)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert len({c.job_id for c in claimed if c}) == 6


def test_skip_locked_passes_a_row_that_another_worker_holds(upload, worker, settings, db):
    upload()
    upload()
    oldest = job(db)["job_id"]
    with connect(settings.database_url) as conn:
        conn.execute("SELECT 1 FROM jobs WHERE job_id = %s FOR UPDATE", (oldest,))
        assert worker().claim().job_id != oldest


def test_expired_lease_returns_the_job_and_the_late_worker_cannot_save(upload, worker, db):
    upload()
    frozen = worker(FakeAsr("Старый результат."))

    def another_worker_takes_over():
        db("UPDATE jobs SET lease_until = now() - interval '1 second'")
        assert worker(FakeAsr("Новый результат.")).run_once()

    frozen.asr.during = another_worker_takes_over
    assert frozen.run_once()
    assert [r["text"] for r in db("SELECT text FROM segments")] == ["Новый результат."]
    assert (job(db)["status"], job(db)["attempts"]) == ("completed", 2)


def test_worker_that_dies_on_the_third_attempt_leaves_a_failed_job(upload, worker, db):
    upload()
    runner = worker()
    for _ in range(3):
        assert runner.claim()
        db("UPDATE jobs SET lease_until = now() - interval '1 second'")
    assert runner.claim() is None
    assert job(db)["status"] == "failed" and "stopped" in job(db)["error"]


def test_live_worker_keeps_its_lease_during_a_long_transcription(upload, worker, db):
    upload()
    slow = worker(FakeAsr(), lease_seconds=0.9)
    slow.asr.during = lambda: time.sleep(1.6)
    thread = threading.Thread(target=slow.run_once)
    thread.start()
    time.sleep(1.2)
    assert worker().claim() is None
    thread.join()
    assert (job(db)["status"], job(db)["attempts"]) == ("completed", 1)


# PoC result: one language is passed to the model, mixed speech is detected automatically.
def test_language_hint(upload, worker):
    for language, hint in (("kk", "kk"), ("ru", "ru"), ("mixed", None)):
        upload(language=language)
        asr = FakeAsr()
        worker(asr).run_once()
        assert asr.language == hint


def test_the_worker_loop_survives_an_error_and_removes_expired_calls(processed_call, worker, db, settings):
    processed_call()
    db("UPDATE calls SET created_at = now() - interval '40 days'")
    db("UPDATE teams SET retention_days = 30")
    runner, stop, beat = worker(), threading.Event(), []
    heartbeat = runner.heartbeat

    def fail_once():
        beat.append(1)
        if len(beat) == 1:
            raise OSError("the database restarts")
        heartbeat()

    runner.heartbeat = fail_once
    loop = threading.Thread(target=runner.run_forever, args=(0.01, stop))
    loop.start()
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline and any(p.is_file() for p in settings.storage_dir.rglob("*")):
        time.sleep(0.02)
    stop.set()
    loop.join(timeout=5)
    assert not loop.is_alive()
    assert not any(p.is_file() for p in settings.storage_dir.rglob("*"))
    assert db("SELECT count(*) AS n FROM transcripts")[0]["n"] == 0
