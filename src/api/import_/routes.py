from __future__ import annotations

from fastapi import APIRouter, Depends, Request, UploadFile
from psycopg.types.json import Jsonb

from ..auth.security import User, deal_scope, require
from ..errors import problem
from .csv_deals import parse_deals

router = APIRouter(prefix="/api/deals")
FIELDS = ("representative_id", "outcome", "amount", "currency", "close_date")


@router.get("")
def list_deals(request: Request, user: User = Depends(require("deals.read"))) -> list[dict]:
    scope, params = deal_scope(user)
    with request.app.state.pool.connection() as conn:
        return conn.execute(
            f"""
            SELECT d.deal_id, d.source_key, r.full_name AS representative, d.outcome, d.amount::float8 AS amount,
                   d.currency, d.close_date,
                   count(DISTINCT c.call_id) AS calls,
                   coalesce(array_agg(DISTINCT f.category) FILTER (WHERE f.type = 'objection'
                       AND f.status IN ('confirmed', 'corrected')), '{{}}') AS objections,
                   count(DISTINCT f.finding_id) FILTER (WHERE f.status = 'draft') AS drafts
            FROM deals d JOIN users r ON r.user_id = d.representative_id
            LEFT JOIN calls c ON c.deal_id = d.deal_id AND c.deleted_at IS NULL
            LEFT JOIN transcripts t ON t.call_id = c.call_id
            LEFT JOIN findings f ON f.transcript_id = t.transcript_id
            WHERE {scope}
            GROUP BY d.deal_id, r.full_name ORDER BY d.close_date DESC, d.source_key
            """, params).fetchall()


@router.post("/import")
def import_deals(file: UploadFile, request: Request, user: User = Depends(require("deals.import"))) -> dict:
    content = file.file.read(5 * 1024 * 1024 + 1)
    if len(content) > 5 * 1024 * 1024:
        raise problem(422, "file_too_large", "The CSV file is larger than 5 MB.")
    counts = {"created": 0, "updated": 0, "unchanged": 0}
    with request.app.state.pool.connection() as conn:  # one transaction for the whole file
        representatives = {r["email"]: r["user_id"] for r in conn.execute(
            "SELECT email, user_id FROM users WHERE team_id = %s AND role = 'representative'", (user.team_id,))}
        rows, errors = parse_deals(content, representatives)
        if errors:
            raise problem(422, "invalid_rows", "Nothing was imported. Fix the lines below and import the file again.",
                          errors=errors[:100], error_count=len(errors))
        known = {r["source_key"]: r for r in conn.execute(
            "SELECT * FROM deals WHERE team_id = %s FOR UPDATE", (user.team_id,))}
        for row in rows:
            old = known.get(row.source_key)
            new = {f: getattr(row, f) for f in FIELDS}
            changed = {f: [str(old[f]), str(new[f])] for f in FIELDS if old[f] != new[f]} if old else {}
            if old and not changed:
                counts["unchanged"] += 1
                continue
            conn.execute(
                "INSERT INTO deals (team_id, source_key, representative_id, outcome, amount, currency, close_date) "
                "VALUES (%(team)s, %(key)s, %(representative_id)s, %(outcome)s, %(amount)s, %(currency)s, %(close_date)s) "
                "ON CONFLICT (team_id, source_key) DO UPDATE SET representative_id = excluded.representative_id, "
                "outcome = excluded.outcome, amount = excluded.amount, currency = excluded.currency, "
                "close_date = excluded.close_date, updated_at = now()",
                {"team": user.team_id, "key": row.source_key, **new})
            counts["updated" if old else "created"] += 1
            if old:
                conn.execute("INSERT INTO audit_log (team_id, actor_id, action, entity, entity_id, details) "
                             "VALUES (%s, %s, 'deal.updated', 'deal', %s, %s)",
                             (user.team_id, user.user_id, row.source_key, Jsonb(changed)))
        conn.execute("INSERT INTO audit_log (team_id, actor_id, action, entity, entity_id, details) "
                     "VALUES (%s, %s, 'deals.imported', 'file', 'csv', %s)",
                     (user.team_id, user.user_id, Jsonb({"rows": len(rows), **counts})))
    return {"rows": len(rows), **counts}
