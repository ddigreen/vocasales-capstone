"""Call list with search, call page data, audio playback and transcript versions (FR-7, FR-8, FR-10, FR-14, FR-16)."""

from __future__ import annotations

from datetime import date
from typing import Literal, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import FileResponse
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field

from ..auth.security import User, deal_scope, require
from ..errors import not_found, problem

router = APIRouter(prefix="/api/calls")

# The database compares text byte by byte, so Russian and Kazakh letters need the ICU rules to ignore case.
_PLAIN = """replace(lower({} COLLATE "und-x-icu"), 'ё', 'е')"""

_LIST = """
    SELECT c.call_id, c.recording_id, c.language, c.is_synthetic, c.recorded_at, c.duration_s, c.transcript_check,
           c.created_at, d.source_key AS deal, d.outcome, d.amount::float8 AS amount, d.currency,
           r.full_name AS representative, j.job_id, j.status, j.attempts, j.progress, j.error,
           coalesce(n.objections, 0) AS objections, coalesce(n.actions, 0) AS actions, coalesce(n.drafts, 0) AS drafts,
           coalesce(n.marks, '[]') AS marks, h.hit
    FROM calls c JOIN deals d USING (deal_id) JOIN users r ON r.user_id = d.representative_id
    JOIN LATERAL (SELECT * FROM jobs WHERE call_id = c.call_id AND kind = 'transcribe'
                  ORDER BY created_at DESC LIMIT 1) j ON true
    LEFT JOIN LATERAL (
        SELECT count(*) FILTER (WHERE f.type = 'objection' AND f.status <> 'rejected') AS objections,
               count(*) FILTER (WHERE f.type = 'action' AND f.status <> 'rejected') AS actions,
               count(*) FILTER (WHERE f.status = 'draft') AS drafts,
               jsonb_agg(jsonb_build_object('type', f.type, 'category', f.category, 'status', f.status,
                                            'start_s', e.start_s, 'end_s', e.end_s) ORDER BY e.start_s)
                   FILTER (WHERE f.status <> 'rejected') AS marks
        FROM findings f JOIN transcripts t USING (transcript_id)
        LEFT JOIN LATERAL (SELECT min(s.start_s) AS start_s, max(s.end_s) AS end_s FROM evidence
                           JOIN segments s USING (segment_id) WHERE finding_id = f.finding_id) e ON true
        WHERE t.call_id = c.call_id) n ON true
    LEFT JOIN LATERAL (
        SELECT jsonb_build_object('text', s.text, 'start_s', s.start_s, 'end_s', s.end_s) AS hit
        FROM segments s WHERE s.transcript_id = (SELECT transcript_id FROM transcripts WHERE call_id = c.call_id
                                                 ORDER BY version DESC LIMIT 1)
          AND {text} LIKE %(words)s ORDER BY s.idx LIMIT 1) h ON %(words)s::text IS NOT NULL
    WHERE c.deleted_at IS NULL AND {scope} {extra}
    ORDER BY c.created_at DESC
"""


# Kazakhstan has one time zone, UTC+5, so a call belongs to the same day for every user.
_FILTERS = """
    AND (%(words)s::text IS NULL OR h.hit IS NOT NULL OR lower(d.source_key) LIKE %(words)s)
    AND (%(date_from)s::date IS NULL OR (c.recorded_at AT TIME ZONE INTERVAL '5 hours')::date >= %(date_from)s)
    AND (%(date_to)s::date IS NULL OR (c.recorded_at AT TIME ZONE INTERVAL '5 hours')::date <= %(date_to)s)
    AND (%(language)s::text IS NULL OR c.language = %(language)s)
    AND (%(status)s::text IS NULL OR j.status = %(status)s)
"""
_OUTLINE_BARS = 72


def _like(words: Optional[str]) -> Optional[str]:
    """The search words as a LIKE pattern in which %, _ and \\ are ordinary characters."""
    plain = " ".join((words or "").lower().replace("ё", "е").split())
    for special in ("\\", "%", "_"):
        plain = plain.replace(special, "\\" + special)
    return f"%{plain}%" if plain else None


def _outline(peaks: Optional[list[float]]) -> Optional[list[float]]:
    """A short version of the waveform for the list."""
    if not peaks:
        return None
    step = max(1, len(peaks) // _OUTLINE_BARS)
    return [max(peaks[i:i + step]) for i in range(0, len(peaks) - step + 1, step)]


@router.get("")
def list_calls(request: Request, q: Optional[str] = Query(None, max_length=100),
               date_from: Optional[date] = Query(None, alias="from"), date_to: Optional[date] = Query(None, alias="to"),
               language: Optional[Literal["ru", "kk", "mixed"]] = None,
               status: Optional[Literal["queued", "processing", "completed", "failed"]] = None,
               user: User = Depends(require("calls.read"))) -> list[dict]:
    """Calls in the user's scope. `q` finds words in the newest transcript or a deal ID (FR-16)."""
    scope, params = deal_scope(user)
    params |= {"words": _like(q), "date_from": date_from, "date_to": date_to, "language": language, "status": status}
    with request.app.state.pool.connection() as conn:
        rows = conn.execute(_LIST.format(scope=scope, extra=_FILTERS, text=_PLAIN.format("s.text")), params).fetchall()
        outlines = {r["call_id"]: _outline(r["waveform"]) for r in conn.execute(
            "SELECT call_id, waveform FROM calls WHERE call_id = ANY(%s)", ([r["call_id"] for r in rows],))}
    return [{**r, "outline": outlines.get(r["call_id"])} for r in rows]


@router.get("/{call_id}")
def call_page(call_id: UUID, request: Request, user: User = Depends(require("calls.read"))) -> dict:
    scope, params = deal_scope(user)
    with request.app.state.pool.connection() as conn:
        call = conn.execute(_LIST.format(scope=scope, extra="AND c.call_id = %(call)s", text=_PLAIN.format("s.text")),
                            {"call": call_id, "words": None, **params}).fetchone()
        if call is None:
            raise not_found()
        call["waveform"] = conn.execute("SELECT waveform FROM calls WHERE call_id = %s",
                                        (call_id,)).fetchone()["waveform"]
        versions = conn.execute(
            "SELECT t.transcript_id, t.version, t.language, t.language_probability, t.model_name, t.processing_s, "
            "t.created_at, u.full_name AS author FROM transcripts t LEFT JOIN users u ON u.user_id = t.created_by "
            "WHERE t.call_id = %s ORDER BY t.version DESC", (call_id,)).fetchall()
        call["versions"] = [{k: v[k] for k in ("version", "author", "created_at")} for v in versions]
        call["transcript"] = None
        call["findings"] = []
        call["extracting"] = conn.execute(
            "SELECT EXISTS (SELECT 1 FROM jobs WHERE call_id = %s AND kind = 'extract' "
            "AND status IN ('queued', 'processing')) AS open", (call_id,)).fetchone()["open"]
        if versions:
            latest = versions[0]
            call["transcript"] = {**latest, "segments": _segments(conn, latest["transcript_id"]),
                                  "processing_s": versions[-1]["processing_s"]}
            call["findings"] = _findings(conn, latest["transcript_id"])
    return call


@router.get("/{call_id}/transcripts/{version}")
def transcript_version(call_id: UUID, version: int, request: Request,
                       user: User = Depends(require("calls.read"))) -> dict:
    with request.app.state.pool.connection() as conn:
        _scoped_call(conn, call_id, user)
        row = conn.execute("SELECT transcript_id, version FROM transcripts WHERE call_id = %s AND version = %s",
                           (call_id, version)).fetchone()
        if row is None:
            raise not_found()
        return {"version": version, "segments": _segments(conn, row["transcript_id"])}


@router.get("/{call_id}/audio")
def audio(call_id: UUID, request: Request, user: User = Depends(require("calls.read"))) -> FileResponse:
    """Streams the recording after the same scope check as the page. Range requests let the player seek."""
    with request.app.state.pool.connection() as conn:
        call = _scoped_call(conn, call_id, user)
    path = request.app.state.storage.path(call["audio_key"])
    if not path.exists():
        raise not_found()
    return FileResponse(path, media_type="audio/wav" if path.suffix == ".wav" else "audio/mpeg",
                        headers={"Cache-Control": "private, no-store"})


class EditedSegment(BaseModel):
    idx: int = Field(ge=0)
    text: str = Field(min_length=1, max_length=5000)


class Correction(BaseModel):
    expected_version: int
    segments: list[EditedSegment] = Field(min_length=1, max_length=2000)


@router.post("/{call_id}/transcripts", status_code=201)
def correct_transcript(call_id: UUID, body: Correction, request: Request,
                       user: User = Depends(require("calls.review"))) -> dict:
    """Save a correction as a new version. The old version stays as it was (FR-10)."""
    with request.app.state.pool.connection() as conn:
        _scoped_call(conn, call_id, user, lock=True)
        latest = _latest_transcript(conn, call_id, body.expected_version)
        old = _segments(conn, latest["transcript_id"])
        edits = {s.idx: " ".join(s.text.split()) for s in body.segments}
        if any(i >= len(old) for i in edits) or not all(edits.values()):
            raise problem(422, "invalid_segment", "A segment is empty or does not exist.")
        changed = {s["idx"] for s in old if s["idx"] in edits and edits[s["idx"]] != s["text"]}
        if not changed:
            raise problem(422, "nothing_changed", "The text is the same as before.")
        new_id = conn.execute(
            "INSERT INTO transcripts (call_id, version, language, language_probability, model_name, processing_s, created_by) "
            "SELECT call_id, version + 1, language, language_probability, model_name, 0, %s FROM transcripts "
            "WHERE transcript_id = %s RETURNING transcript_id", (user.user_id, latest["transcript_id"])
        ).fetchone()["transcript_id"]
        for seg in old:
            text = edits[seg["idx"]] if seg["idx"] in changed else seg["text"]
            new_segment = conn.execute(
                "INSERT INTO segments (transcript_id, idx, start_s, end_s, text, edited) "
                "VALUES (%s, %s, %s, %s, %s, %s) RETURNING segment_id",
                (new_id, seg["idx"], seg["start_s"], seg["end_s"], text, seg["edited"] or seg["idx"] in changed)
            ).fetchone()["segment_id"]
            if seg["idx"] in changed:
                # The words behind these findings changed, so a person must look at them again.
                for f in conn.execute("SELECT f.finding_id, f.status, e.quote FROM findings f JOIN evidence e USING (finding_id) "
                                      "WHERE e.segment_id = %s FOR UPDATE OF f", (seg["segment_id"],)).fetchall():
                    conn.execute("UPDATE findings SET status = 'draft', needs_recheck = true, revision = revision + 1 "
                                 "WHERE finding_id = %s", (f["finding_id"],))
                    conn.execute("INSERT INTO review_events (finding_id, actor_id, action, old_value, new_value) "
                                 "VALUES (%s, %s, 'evidence_edited', %s, %s)",
                                 (f["finding_id"], user.user_id, Jsonb({"status": f["status"], "quote": f["quote"]}),
                                  Jsonb({"status": "draft", "quote": text})))
                conn.execute("UPDATE evidence SET quote = %s WHERE segment_id = %s", (text, seg["segment_id"]))
            conn.execute("UPDATE evidence SET segment_id = %s WHERE segment_id = %s", (new_segment, seg["segment_id"]))
        conn.execute("UPDATE findings SET transcript_id = %s WHERE transcript_id = %s", (new_id, latest["transcript_id"]))
        conn.execute("INSERT INTO jobs (call_id, kind) VALUES (%s, 'extract')", (call_id,))
    return {"version": body.expected_version + 1, "changed_segments": len(changed)}


class CheckedVersion(BaseModel):
    expected_version: int


@router.post("/{call_id}/transcript-check", status_code=204)
def mark_transcript_checked(call_id: UUID, body: CheckedVersion, request: Request,
                            user: User = Depends(require("calls.review"))) -> None:
    """A person confirms that the Kazakh or mixed transcript matches the audio (risk R1)."""
    with request.app.state.pool.connection() as conn:
        _scoped_call(conn, call_id, user, lock=True)
        _latest_transcript(conn, call_id, body.expected_version)
        conn.execute("UPDATE calls SET transcript_check = 'done' WHERE call_id = %s AND transcript_check = 'required'",
                     (call_id,))
        conn.execute("INSERT INTO audit_log (team_id, actor_id, action, entity, entity_id, details) "
                     "VALUES (%s, %s, 'transcript.checked', 'call', %s, %s)",
                     (user.team_id, user.user_id, str(call_id), Jsonb({"version": body.expected_version})))


def _scoped_call(conn, call_id: UUID, user: User, lock: bool = False) -> dict:
    scope, params = deal_scope(user)
    row = conn.execute(f"SELECT c.* FROM calls c JOIN deals d USING (deal_id) "
                       f"WHERE c.call_id = %(call)s AND c.deleted_at IS NULL AND {scope}"
                       + (" FOR UPDATE OF c" if lock else ""), {"call": call_id, **params}).fetchone()
    if row is None:
        raise not_found()
    return row


def _latest_transcript(conn, call_id: UUID, expected_version: int) -> dict:
    row = conn.execute("SELECT transcript_id, version FROM transcripts WHERE call_id = %s ORDER BY version DESC LIMIT 1",
                       (call_id,)).fetchone()
    if row is None:
        raise problem(409, "not_ready", "The transcript is not ready yet.")
    if row["version"] != expected_version:
        raise problem(409, "stale_version", "Someone saved a newer version. Reload the page and repeat the change.")
    return row


def _segments(conn, transcript_id: int) -> list[dict]:
    return conn.execute("SELECT segment_id, idx, start_s, end_s, text, edited FROM segments WHERE transcript_id = %s "
                        "ORDER BY idx", (transcript_id,)).fetchall()


def _findings(conn, transcript_id: int) -> list[dict]:
    return conn.execute(
        """
        SELECT f.finding_id, f.type, f.category, f.due_text, f.due_date, f.responsible, f.status, f.needs_recheck,
               f.revision, e.quote, e.overlap, e.start_s, e.end_s, e.segments,
               last.actor AS reviewed_by, last.created_at AS reviewed_at
        FROM findings f
        LEFT JOIN LATERAL (
            SELECT min(e.quote) AS quote, min(e.overlap) AS overlap, min(s.start_s) AS start_s, max(s.end_s) AS end_s,
                   array_agg(s.idx ORDER BY s.idx) AS segments
            FROM evidence e JOIN segments s USING (segment_id) WHERE e.finding_id = f.finding_id) e ON true
        LEFT JOIN LATERAL (
            SELECT u.full_name AS actor, r.created_at FROM review_events r JOIN users u ON u.user_id = r.actor_id
            WHERE r.finding_id = f.finding_id AND r.action <> 'evidence_edited'
            ORDER BY r.event_id DESC LIMIT 1) last ON true
        WHERE f.transcript_id = %s ORDER BY e.start_s NULLS LAST, f.finding_id
        """, (transcript_id,)).fetchall()
