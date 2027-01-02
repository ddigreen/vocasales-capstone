from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Form, Request, UploadFile
from psycopg.errors import UniqueViolation

from ..auth.security import User, current_user, deal_scope, require
from ..errors import not_found, problem
from .audio_check import inspect_audio

router = APIRouter(prefix="/api")
LANGUAGES = ("ru", "kk", "mixed")


@router.post("/calls", status_code=202)
def upload_call(request: Request, file: UploadFile, deal_id: str = Form(""), recording_id: str = Form(""),
                recorded_at: str = Form(""), language: str = Form(""), consent_ref: str = Form(""),
                is_synthetic: bool = Form(False), user: User = Depends(require("calls.upload"))) -> dict:
    """Store the recording and queue it. Transcription happens later in the Speech Worker (FR-6)."""
    settings, storage = request.app.state.settings, request.app.state.storage
    recording_id, consent_ref = recording_id.strip(), consent_ref.strip()
    if not consent_ref:
        raise problem(422, "consent_required", "Add the consent record. A call without consent is not accepted.",
                      field="consent_ref")
    if not recording_id or len(recording_id) > 100:
        raise problem(422, "recording_id_required", "Add the recording ID (up to 100 characters).", field="recording_id")
    if language not in LANGUAGES:
        raise problem(422, "language_required", "Choose the spoken language.", field="language")
    try:
        moment = datetime.fromisoformat(recorded_at.replace("Z", "+00:00"))
    except ValueError:
        raise problem(422, "recorded_at_required", "Add the date and time of the call.", field="recorded_at") from None
    moment = moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)
    if moment > datetime.now(timezone.utc) + timedelta(minutes=5):
        raise problem(422, "recorded_in_future", "The time of the call is in the future.", field="recorded_at")
    if (file.size or 0) > settings.max_upload_bytes:
        raise problem(422, "file_too_large", f"The file is larger than {settings.max_upload_bytes // 2**20} MB.", field="file")
    audio = inspect_audio(file.file)
    if audio is None:
        raise problem(422, "unsupported_format", "This is not a WAV or MP3 recording.", field="file")
    extension, duration = audio
    if duration > settings.max_duration_s:
        raise problem(422, "too_long", f"The recording is longer than {settings.max_duration_s / 60:.0f} minutes.", field="file")

    scope, params = deal_scope(user)
    with request.app.state.pool.connection() as conn:
        deal = conn.execute(f"SELECT d.deal_id FROM deals d WHERE d.source_key = %(key)s AND {scope}",
                            {"key": deal_id.strip(), **params}).fetchone()
    if deal is None:
        raise problem(422, "unknown_deal", "Choose one of your deals. The system never guesses the deal.", field="deal_id")

    call_id = uuid4()
    audio_key = f"team-{user.team_id}/{call_id}.{extension}"
    storage.put(audio_key, file.file)
    try:
        with request.app.state.pool.connection() as conn:  # ADR-002: the call and its job in one transaction
            conn.execute(
                "INSERT INTO calls (call_id, deal_id, recording_id, audio_key, language, consent_ref, is_synthetic, "
                "recorded_at, duration_s, uploaded_by) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                (call_id, deal["deal_id"], recording_id, audio_key, language, consent_ref, is_synthetic, moment,
                 duration, user.user_id))
            job = conn.execute("INSERT INTO jobs (call_id) VALUES (%s) RETURNING job_id, status", (call_id,)).fetchone()
    except UniqueViolation:
        storage.delete(audio_key)
        raise problem(422, "duplicate_recording", f"Recording {recording_id} is already uploaded for this deal.",
                      field="recording_id") from None
    except Exception:
        storage.delete(audio_key)
        raise
    return {"call_id": call_id, "job_id": job["job_id"], "status": job["status"]}


@router.get("/jobs/{job_id}")
def job_status(job_id: UUID, request: Request, user: User = Depends(require("calls.read"))) -> dict:
    scope, params = deal_scope(user)
    with request.app.state.pool.connection() as conn:
        row = conn.execute(
            f"SELECT j.job_id, j.call_id, j.kind, j.status, j.attempts, j.progress, j.error FROM jobs j "
            f"JOIN calls c USING (call_id) JOIN deals d USING (deal_id) "
            f"WHERE j.job_id = %(job)s AND c.deleted_at IS NULL AND {scope}", {"job": job_id, **params}).fetchone()
    if row is None:
        raise not_found()
    return row


@router.get("/system")
def system_status(request: Request, user: User = Depends(current_user)) -> dict:
    """Is a Speech Worker alive? Uploads work either way: jobs wait in the queue."""
    with request.app.state.pool.connection() as conn:
        worker = conn.execute("SELECT model_name FROM workers WHERE last_seen > now() - interval '15 seconds' "
                              "ORDER BY last_seen DESC LIMIT 1").fetchone()
        waiting = conn.execute("SELECT count(*) AS n FROM jobs WHERE status IN ('queued', 'processing')").fetchone()
    return {"worker_online": worker is not None, "model_name": worker["model_name"] if worker else None,
            "open_jobs": waiting["n"], "demo_mode": request.app.state.settings.demo_mode}
