"""Dashboard and export (FR-15, FR-17) on a fixed set of 20 deals counted by hand."""

import csv
import io

import pytest
from conftest import deals_csv

ARMAN, DANA = "arman@example.test", "dana@example.test"
# 20 deals: won 8, lost 9, open 3. Arman: won 4, lost 5, open 1. Dana: won 4, lost 4, open 2.
DEALS = [
    *[(f"W-{i}", ARMAN if i <= 4 else DANA, "won", 100, "KZT", f"2026-11-{i:02}") for i in range(1, 9)],
    *[(f"L-{i}", ARMAN if i <= 5 else DANA, "lost", 100, "KZT", f"2026-12-{i:02}") for i in range(1, 10)],
    *[(f"O-{i}", ARMAN if i == 1 else DANA, "open", 100, "KZT", "2027-01-15") for i in range(1, 4)],
]
# Deal, seller, language, words in the call, review decision.
CALLS = [
    ("L-1", "arman", "ru", ("Это дорого.", "Слишком дорого для нас."), "confirm"),  # one deal counts once
    ("L-2", "arman", "ru", ("Мы работаем с конкурентом.",), "confirm"),
    ("L-6", "dana", "kk", ("Баға бізге қымбат.",), "confirm"),
    ("L-7", "dana", "ru", ("Это дорого.",), "reject"),
    ("W-5", "dana", "ru", ("Цена высокая, но мы согласны.",), "confirm"),
    ("O-1", "arman", "ru", ("Это дорого.",), None),  # still a draft
]


@pytest.fixture
def filled(sign_in, upload, worker):
    from conftest import FakeAsr

    manager = sign_in("saule")
    assert manager.post("/api/deals/import", files={"file": ("d.csv", deals_csv(DEALS))}).status_code == 200
    for deal, user, language, words, decision in CALLS:
        call = upload(user=user, deal_id=deal, language=language).json()["call_id"]
        worker(FakeAsr(*words)).run_once()
        if language == "kk":
            manager.post(f"/api/calls/{call}/transcript-check", json={"expected_version": 1})
        for f in manager.get(f"/api/calls/{call}").json()["findings"]:
            if decision:
                manager.patch(f"/api/findings/{f['finding_id']}", json={"action": decision, "expected_revision": f["revision"]})
    return manager


# T-FR-15: six filter combinations, values counted by hand from the lists above.
# The `deals` fixture adds D-1 (lost, arman), D-2 (won, arman) and D-3 (lost, dana).
@pytest.mark.parametrize("query, total, won, lost, explained, drafts, price_lost", [
    ({}, 23, 9, 11, 3, 1, 2),
    ({"outcome": "lost"}, 11, 0, 11, 3, 0, 2),
    ({"language": "kk"}, 1, 0, 1, 1, 0, 1),
    ({"from": "2026-12-05", "to": "2026-12-31"}, 5, 0, 5, 1, 0, 1),
    ({"from": "2026-11-01", "to": "2026-11-30", "outcome": "won"}, 8, 8, 0, 0, 0, 0),
    ({"representative": "arman", "language": "ru"}, 3, 0, 2, 2, 1, 1),
])
def test_dashboard_matches_hand_counted_values(filled, query, total, won, lost, explained, drafts, price_lost):
    if name := query.pop("representative", None):
        people = filled.get("/api/dashboard").json()["representatives"]
        query["representative_id"] = next(p["user_id"] for p in people if p["full_name"] == name)
    data = filled.get("/api/dashboard", params=query).json()
    price = next(o for o in data["objections"] if o["category"] == "price")
    assert (data["deals"]["total"], data["deals"]["won"], data["deals"]["lost"], data["explained_losses"],
            data["drafts"], price["lost"]) == (total, won, lost, explained, drafts, price_lost)
    expected_rate = won / (won + lost) if won + lost else None
    assert data["deals"]["win_rate"] == expected_rate


def test_each_lost_deal_has_its_reason_or_none(filled):
    lost = {d["deal"]: d for d in filled.get("/api/dashboard").json()["lost_deals"]}
    assert len(lost) == 11
    assert {deal: d["reasons"] for deal, d in lost.items() if d["reasons"]} == {
        "L-1": ["price"], "L-2": ["competitor"], "L-6": ["price"]}
    assert lost["L-7"]["call_id"] and not lost["L-7"]["reasons"]  # its only objection was rejected
    assert lost["L-3"]["call_id"] is None


def test_empty_selection_is_not_available_instead_of_zero(filled):
    assert filled.get("/api/dashboard", params={"from": "2030-01-01"}).json()["deals"]["win_rate"] is None
    assert filled.get("/api/dashboard", params={"outcome": "open"}).json()["deals"]["win_rate"] is None
    assert filled.get("/api/dashboard", params={"from": "2030-01-01", "to": "2029-01-01"}).status_code == 422


# T-FR-17: the export has definitions, filters and the same values, and no cell can run as a formula.
def test_export_matches_the_dashboard(filled, sign_in, db):
    db("UPDATE segments SET text = '=HYPERLINK(1)' WHERE text LIKE 'Мы работаем%'")
    db("UPDATE evidence SET quote = '=HYPERLINK(1)' WHERE quote LIKE 'Мы работаем%'")
    response = sign_in("timur").get("/api/dashboard/export.csv", params={"outcome": "lost"})
    rows = list(csv.reader(io.StringIO(response.content.decode("utf-8-sig"))))
    table = {r[0]: r[1:] for r in rows if r}
    assert table["# filter outcome"] == ["lost"] and table["# filter language"] == ["all"]
    assert "# definition win_rate" in table and len(table["# data_version"][0]) == 12
    assert table["deals_lost"] == ["11"] and table["explained_losses"] == ["3"]
    assert table["price"] == ["2", "0", "0", "3"]
    assert ["L-2", "lost", "competitor", "ru", "0.0", "'=HYPERLINK(1)"] in rows
    assert not any(cell[:1] in ("=", "+", "-", "@") for row in rows for cell in row)
