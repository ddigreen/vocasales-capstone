from __future__ import annotations

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field

from ..auth.security import User, require
from ..errors import not_found

router = APIRouter(prefix="/api/records")


@router.get("")
def list_records(request: Request, user: User = Depends(require("records.manage"))) -> dict:
    """What an administrator may see: identifiers and dates, never the content of a call (FR-2)."""
    with request.app.state.pool.connection() as conn:
        calls = conn.execute(
            "SELECT c.call_id, d.source_key AS deal, c.created_at, c.duration_s, c.deleted_at, "
            "c.audio_key IS NULL AS content_removed FROM calls c JOIN deals d USING (deal_id) "
            "WHERE d.team_id = %s ORDER BY c.created_at DESC", (user.team_id,)).fetchall()
        audit = conn.execute(
            "SELECT a.audit_id, a.created_at, a.action, a.entity, a.entity_id, u.full_name AS actor "
            "FROM audit_log a LEFT JOIN users u ON u.user_id = a.actor_id "
            "WHERE a.team_id = %s ORDER BY a.audit_id DESC LIMIT 50", (user.team_id,)).fetchall()
        team = conn.execute("SELECT retention_days FROM teams WHERE team_id = %s", (user.team_id,)).fetchone()
    return {"calls": calls, "audit": audit, **team}


class Retention(BaseModel):
    days: Optional[int] = Field(ge=1, le=3650)


@router.put("/retention", status_code=204)
def set_retention(body: Retention, request: Request, user: User = Depends(require("records.manage"))) -> None:
    """Set how long recordings are kept. The Speech Worker deletes older ones within a minute."""
    with request.app.state.pool.connection() as conn:
        old = conn.execute("SELECT retention_days FROM teams WHERE team_id = %s FOR UPDATE", (user.team_id,)).fetchone()
        if old["retention_days"] == body.days:
            return
        conn.execute("UPDATE teams SET retention_days = %s WHERE team_id = %s", (body.days, user.team_id))
        conn.execute("INSERT INTO audit_log (team_id, actor_id, action, entity, entity_id, details) "
                     "VALUES (%s, %s, 'retention.changed', 'team', %s, %s)",
                     (user.team_id, user.user_id, str(user.team_id),
                      Jsonb({"days": [old["retention_days"], body.days]})))


@router.delete("/calls/{call_id}", status_code=202)
def delete_call(call_id: UUID, request: Request, user: User = Depends(require("records.manage"))) -> dict:
    """Hide the call at once. The Speech Worker then removes the audio, transcripts and findings."""
    with request.app.state.pool.connection() as conn:
        row = conn.execute(
            "UPDATE calls c SET deleted_at = now() FROM deals d WHERE d.deal_id = c.deal_id AND d.team_id = %s "
            "AND c.call_id = %s AND c.deleted_at IS NULL RETURNING c.call_id", (user.team_id, call_id)).fetchone()
        if row is None:
            raise not_found()
        job = conn.execute("INSERT INTO jobs (call_id, kind) VALUES (%s, 'delete') RETURNING job_id", (call_id,)).fetchone()
        conn.execute("INSERT INTO audit_log (team_id, actor_id, action, entity, entity_id, details) "
                     "VALUES (%s, %s, 'call.deletion_requested', 'call', %s, %s)",
                     (user.team_id, user.user_id, str(call_id), Jsonb({})))
    return {"job_id": job["job_id"], "status": "queued"}
