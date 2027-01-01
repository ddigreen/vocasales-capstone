from __future__ import annotations

import csv
import io
from datetime import date, datetime, timezone
from typing import Literal, Optional

from fastapi import APIRouter, Depends, Query, Request, Response

from ..auth.security import User, require
from ..errors import problem
from .metrics import DEFINITIONS, Filters, dashboard, data_version

router = APIRouter(prefix="/api/dashboard")


def read_filters(date_from: Optional[date] = Query(None, alias="from"), date_to: Optional[date] = Query(None, alias="to"),
                 representative_id: Optional[int] = None, outcome: Optional[Literal["won", "lost", "open"]] = None,
                 language: Optional[Literal["ru", "kk", "mixed"]] = None) -> Filters:
    if date_from and date_to and date_from > date_to:
        raise problem(422, "invalid_period", "The start of the period is after its end.")
    return Filters(date_from, date_to, representative_id, outcome, language)


@router.get("")
def read_dashboard(request: Request, filters: Filters = Depends(read_filters),
                   user: User = Depends(require("dashboard.read"))) -> dict:
    with request.app.state.pool.connection() as conn:
        people = conn.execute("SELECT user_id, full_name FROM users WHERE team_id = %s AND role = 'representative' "
                              "ORDER BY full_name", (user.team_id,)).fetchall()
        return {**dashboard(conn, user, filters), "representatives": people, "definitions": DEFINITIONS}


def safe_cell(value: object) -> str:
    """A spreadsheet must not run imported text as a formula (FR-17)."""
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


@router.get("/export.csv")
def export_csv(request: Request, filters: Filters = Depends(read_filters),
               user: User = Depends(require("dashboard.export"))) -> Response:
    with request.app.state.pool.connection() as conn:
        data, version = dashboard(conn, user, filters), data_version(conn, user)
    out = io.StringIO()
    writer = csv.writer(out)

    def row(*cells: object) -> None:
        writer.writerow([safe_cell(c) for c in cells])

    row("# VocaSales dashboard export")
    row("# exported_at", datetime.now(timezone.utc).isoformat(timespec="seconds"))
    row("# data_version", version)
    for name, value in vars(filters).items():
        row(f"# filter {name}", "all" if value is None else value)
    for name, text in DEFINITIONS.items():
        row(f"# definition {name}", text)
    row()
    row("metric", "value")
    for name in ("total", "won", "lost", "open"):
        row(f"deals_{name}", data["deals"][name])
    rate = data["deals"]["win_rate"]
    row("win_rate", "not available" if rate is None else round(rate, 4))
    row("explained_losses", data["explained_losses"])
    row("findings_waiting_for_review", data["drafts"])
    row()
    row("objection", "lost_deals", "won_deals", "open_deals", "findings")
    for item in data["objections"]:
        row(item["category"], item["lost"], item["won"], item["open"], item["findings"])
    row()
    row("deal", "outcome", "objection", "language", "start_s", "quote")
    for q in data["quotes"]:
        row(q["deal"], q["outcome"], q["category"], q["language"], q["start_s"], q["quote"])
    return Response("\ufeff" + out.getvalue(), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": 'attachment; filename="vocasales-dashboard.csv"'})
