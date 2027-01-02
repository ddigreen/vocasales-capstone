"""Review of one finding: confirm, correct, reject or return to draft (FR-13)."""

from __future__ import annotations

from datetime import date
from typing import Literal, Optional

from fastapi import APIRouter, Depends, Request
from psycopg.types.json import Jsonb
from pydantic import BaseModel

from ..auth.security import User, deal_scope, require
from ..errors import not_found, problem

router = APIRouter(prefix="/api/findings")

CATEGORIES = {
    "objection": ("price", "timing", "fit", "competitor", "no_need", "other"),
    "action": ("send_info", "meeting", "follow_up", "other"),
}
STATUS_AFTER = {"confirm": "confirmed", "correct": "corrected", "reject": "rejected", "reopen": "draft"}


class Review(BaseModel):
    action: Literal["confirm", "correct", "reject", "reopen"]
    expected_revision: int
    category: Optional[str] = None
    responsible: Optional[Literal["seller", "customer"]] = None
    due_date: Optional[date] = None


@router.patch("/{finding_id}")
def review_finding(finding_id: int, body: Review, request: Request,
                   user: User = Depends(require("calls.review"))) -> dict:
    scope, params = deal_scope(user)
    with request.app.state.pool.connection() as conn:
        row = conn.execute(
            f"SELECT f.*, c.transcript_check, "
            f"EXISTS (SELECT 1 FROM evidence e WHERE e.finding_id = f.finding_id) AS supported "
            f"FROM findings f JOIN transcripts t USING (transcript_id) JOIN calls c USING (call_id) JOIN deals d USING (deal_id) "
            f"WHERE f.finding_id = %(finding)s AND c.deleted_at IS NULL AND {scope} FOR UPDATE OF f",
            {"finding": finding_id, **params}).fetchone()
        if row is None:
            raise not_found()
        if row["revision"] != body.expected_revision:
            raise problem(409, "stale_revision", "Someone changed this finding. Reload the page and decide again.")
        if body.action in ("confirm", "correct"):
            if not row["supported"]:
                raise problem(409, "no_evidence", "This finding has no evidence in the recording, so it cannot be confirmed.")
            if row["transcript_check"] == "required":
                raise problem(409, "transcript_check_required",
                              "Check the transcript against the audio first. Kazakh and mixed speech is not accurate enough yet.")
        new = {k: row[k] for k in ("category", "responsible", "due_date")}
        if body.action == "correct":
            if body.category is not None and body.category not in CATEGORIES[row["type"]]:
                raise problem(422, "invalid_category", "This category does not fit the finding.")
            new["category"] = body.category or row["category"]
            if row["type"] == "action":
                new["responsible"], new["due_date"] = body.responsible, body.due_date
            if all(new[k] == row[k] for k in new):
                raise problem(422, "nothing_changed", "Nothing was changed. Use Confirm to accept the finding as it is.")
        new["status"] = STATUS_AFTER[body.action]
        conn.execute("UPDATE findings SET status = %(status)s, category = %(category)s, responsible = %(responsible)s, "
                     "due_date = %(due_date)s, needs_recheck = false, revision = revision + 1 WHERE finding_id = %(id)s",
                     {**new, "id": finding_id})
        conn.execute("INSERT INTO review_events (finding_id, actor_id, action, old_value, new_value) VALUES (%s, %s, %s, %s, %s)",
                     (finding_id, user.user_id, body.action, Jsonb(_plain({k: row[k] for k in new})), Jsonb(_plain(new))))
    return {"finding_id": finding_id, "status": new["status"], "revision": row["revision"] + 1}


@router.get("/{finding_id}/history")
def finding_history(finding_id: int, request: Request, user: User = Depends(require("calls.read"))) -> list[dict]:
    scope, params = deal_scope(user)
    with request.app.state.pool.connection() as conn:
        found = conn.execute(
            f"SELECT 1 FROM findings f JOIN transcripts t USING (transcript_id) JOIN calls c USING (call_id) "
            f"JOIN deals d USING (deal_id) WHERE f.finding_id = %(finding)s AND c.deleted_at IS NULL AND {scope}",
            {"finding": finding_id, **params}).fetchone()
        if found is None:
            raise not_found()
        return conn.execute("SELECT r.action, r.old_value, r.new_value, r.created_at, u.full_name AS actor "
                            "FROM review_events r JOIN users u ON u.user_id = r.actor_id "
                            "WHERE r.finding_id = %s ORDER BY r.event_id", (finding_id,)).fetchall()


def _plain(value: dict) -> dict:
    return {k: v.isoformat() if isinstance(v, date) else v for k, v in value.items()}
