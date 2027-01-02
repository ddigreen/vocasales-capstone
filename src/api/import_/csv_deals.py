"""Parses and validates the CRM export. A file is accepted or rejected as a whole (FR-3)."""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation

COLUMNS = ("deal_id", "representative", "outcome", "amount", "currency", "close_date")
OUTCOMES = ("won", "lost", "open")
MAX_ROWS = 20_000


@dataclass(frozen=True)
class DealRow:
    source_key: str
    representative_id: int
    outcome: str
    amount: Decimal
    currency: str
    close_date: date


def parse_deals(content: bytes, representatives: dict[str, int]) -> tuple[list[DealRow], list[dict]]:
    """Return (rows, errors). `representatives` maps lower-case email to user_id within the team."""
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        return [], [_error(1, "file", "encoding", "Save the file as UTF-8.")]
    header_line = text.split("\n", 1)[0]
    reader = csv.DictReader(io.StringIO(text), delimiter=";" if header_line.count(";") > header_line.count(",") else ",")
    missing = [c for c in COLUMNS if c not in (reader.fieldnames or [])]
    if missing:
        return [], [_error(1, c, "missing_column", f"The column '{c}' is missing.") for c in missing]

    rows: list[DealRow] = []
    errors: list[dict] = []
    seen: dict[str, int] = {}
    for raw in reader:
        line = reader.line_num
        if len(rows) >= MAX_ROWS:
            return [], [_error(line, "file", "too_many_rows", f"Import at most {MAX_ROWS} rows at a time.")]
        value = {c: (raw.get(c) or "").strip() for c in COLUMNS}
        before = len(errors)
        if not value["deal_id"]:
            errors.append(_error(line, "deal_id", "required", "The deal ID is empty."))
        elif value["deal_id"] in seen:
            errors.append(_error(line, "deal_id", "duplicate",
                                 f"Deal {value['deal_id']} is already in line {seen[value['deal_id']]}."))
        else:
            seen[value["deal_id"]] = line
        representative_id = representatives.get(value["representative"].lower())
        if representative_id is None:
            errors.append(_error(line, "representative", "unknown_representative",
                                 f"'{value['representative']}' is not a sales representative in your team."))
        outcome = value["outcome"].lower()
        if outcome not in OUTCOMES:
            errors.append(_error(line, "outcome", "invalid_outcome", "Use won, lost or open."))
        amount = Decimal(0)
        try:
            amount = Decimal(value["amount"])
            if not amount.is_finite() or amount < 0 or amount >= Decimal(10) ** 12:
                raise InvalidOperation
        except InvalidOperation:
            errors.append(_error(line, "amount", "invalid_amount", "Use a number from 0, with a dot for decimals."))
        currency = value["currency"].upper()
        if len(currency) != 3 or not currency.isascii() or not currency.isalpha():
            errors.append(_error(line, "currency", "invalid_currency", "Use a three-letter code such as KZT."))
        close_date = date.min
        try:
            close_date = date.fromisoformat(value["close_date"])
        except ValueError:
            errors.append(_error(line, "close_date", "invalid_date", "Use the format YYYY-MM-DD."))
        if len(errors) == before:
            rows.append(DealRow(value["deal_id"], representative_id, outcome, amount, currency, close_date))
    if not rows and not errors:
        errors.append(_error(1, "file", "empty", "The file has no deals."))
    return ([], errors) if errors else (rows, [])


def _error(line: int, field: str, code: str, message: str) -> dict:
    return {"line": line, "field": field, "code": code, "message": message}
