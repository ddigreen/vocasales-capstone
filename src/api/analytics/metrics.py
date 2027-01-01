"""Dashboard numbers (FR-15). Only reviewed objections are counted; drafts are shown as a separate number."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Optional

from ..auth.security import User, deal_scope

CATEGORIES = ("price", "timing", "competitor", "no_need", "fit", "other")

DEFINITIONS = {
    "deals": "Deals whose close date is in the selected period and that match the filters.",
    "win_rate": "Won deals / (won + lost deals). Open deals are not included. Empty when no deal is closed.",
    "objection": "A deal counts once per category when a person confirmed or corrected at least one objection "
                 "of this category in its calls. Drafts and rejected findings are not counted.",
    "explained_losses": "Lost deals with at least one confirmed or corrected objection.",
}


@dataclass(frozen=True)
class Filters:
    date_from: Optional[date] = None
    date_to: Optional[date] = None
    representative_id: Optional[int] = None
    outcome: Optional[str] = None
    language: Optional[str] = None


_FILTERED = """
    WITH filtered AS (
        SELECT d.* FROM deals d
        WHERE {scope}
          AND (%(date_from)s::date IS NULL OR d.close_date >= %(date_from)s)
          AND (%(date_to)s::date IS NULL OR d.close_date <= %(date_to)s)
          AND (%(representative_id)s::bigint IS NULL OR d.representative_id = %(representative_id)s)
          AND (%(outcome)s::text IS NULL OR d.outcome = %(outcome)s)
          AND (%(language)s::text IS NULL OR EXISTS (
                SELECT 1 FROM calls c WHERE c.deal_id = d.deal_id AND c.deleted_at IS NULL AND c.language = %(language)s))
    ), reviewed AS (
        SELECT d.deal_id, d.source_key, d.outcome, c.call_id, c.language, f.finding_id, f.category, f.status, f.type
        FROM filtered d JOIN calls c ON c.deal_id = d.deal_id AND c.deleted_at IS NULL
             AND (%(language)s::text IS NULL OR c.language = %(language)s)
        JOIN transcripts t USING (call_id) JOIN findings f USING (transcript_id)
    )
"""
_ACCEPTED = "type = 'objection' AND status IN ('confirmed', 'corrected')"


def dashboard(conn, user: User, filters: Filters) -> dict:
    scope, params = deal_scope(user)
    params |= vars(filters)
    base = _FILTERED.format(scope=scope)

    deals = conn.execute(base + """
        SELECT count(*) AS total, count(*) FILTER (WHERE outcome = 'won') AS won,
               count(*) FILTER (WHERE outcome = 'lost') AS lost, count(*) FILTER (WHERE outcome = 'open') AS open,
               count(*) FILTER (WHERE EXISTS (SELECT 1 FROM calls c WHERE c.deal_id = filtered.deal_id
                                AND c.deleted_at IS NULL)) AS with_calls
        FROM filtered""", params).fetchone()
    closed = deals["won"] + deals["lost"]
    deals["win_rate"] = deals["won"] / closed if closed else None

    counted = {r["category"]: r for r in conn.execute(base + f"""
        SELECT category, count(DISTINCT deal_id) FILTER (WHERE outcome = 'lost') AS lost,
               count(DISTINCT deal_id) FILTER (WHERE outcome = 'won') AS won,
               count(DISTINCT deal_id) FILTER (WHERE outcome = 'open') AS open, count(*) AS findings
        FROM reviewed WHERE {_ACCEPTED} GROUP BY category""", params)}
    empty = {"lost": 0, "won": 0, "open": 0, "findings": 0}
    objections = [{"category": c, **{k: counted.get(c, empty)[k] for k in empty}} for c in CATEGORIES]

    review = conn.execute(base + f"""
        SELECT count(DISTINCT deal_id) FILTER (WHERE outcome = 'lost' AND {_ACCEPTED}) AS explained_losses,
               count(*) FILTER (WHERE status = 'draft') AS drafts FROM reviewed""", params).fetchone()

    lost_deals = conn.execute(base + f"""
        SELECT f.source_key AS deal, f.amount::float8 AS amount, f.currency, f.close_date, p.full_name AS representative,
               (SELECT c.call_id FROM calls c WHERE c.deal_id = f.deal_id AND c.deleted_at IS NULL
                ORDER BY EXISTS (SELECT 1 FROM reviewed r WHERE r.call_id = c.call_id AND {_ACCEPTED}) DESC, c.created_at
                LIMIT 1) AS call_id,
               ARRAY(SELECT DISTINCT category FROM reviewed r WHERE r.deal_id = f.deal_id AND {_ACCEPTED}) AS reasons,
               (SELECT count(*) FROM reviewed r WHERE r.deal_id = f.deal_id AND type = 'objection'
                AND status = 'draft') AS drafts
        FROM filtered f JOIN users p ON p.user_id = f.representative_id
        WHERE f.outcome = 'lost' ORDER BY f.close_date, f.source_key""", params).fetchall()

    quotes = conn.execute(base + f"""
        SELECT r.finding_id, r.call_id, r.source_key AS deal, r.outcome, r.language, r.category, e.quote,
               min(s.start_s) AS start_s, max(s.end_s) AS end_s
        FROM reviewed r JOIN evidence e USING (finding_id) JOIN segments s USING (segment_id)
        WHERE {_ACCEPTED} GROUP BY 1, 2, 3, 4, 5, 6, 7
        ORDER BY (r.outcome = 'lost') DESC, r.source_key, start_s""", params).fetchall()
    return {"deals": deals, "objections": objections, "quotes": quotes, "lost_deals": lost_deals, **review}


def data_version(conn, user: User) -> str:
    """Changes whenever deals, findings or calls of the team change, so an export can be matched to its data."""
    row = conn.execute("""
        SELECT md5(concat_ws('|',
            (SELECT concat(count(*), max(updated_at)) FROM deals WHERE team_id = %(team)s),
            (SELECT concat(count(*), sum(f.revision)) FROM findings f JOIN transcripts t USING (transcript_id)
               JOIN calls c USING (call_id) JOIN deals d USING (deal_id) WHERE d.team_id = %(team)s),
            (SELECT concat(count(*), max(c.deleted_at)) FROM calls c JOIN deals d USING (deal_id)
               WHERE d.team_id = %(team)s))) AS version""", {"team": user.team_id}).fetchone()
    return row["version"][:12]
