"""Search in calls (FR-16) and the retention period (FR-18)."""

from datetime import datetime, timezone

from conftest import FakeAsr


def found(client, **query):
    return {c["recording_id"] for c in client.get("/api/calls", params=query).json()}


# T-FR-16: a known keyword returns all 5 matching calls and nothing outside the user's scope.
def test_keyword_search(upload, worker, sign_in):
    texts = {"R-1": "Это слишком ДОРОГО.", "R-2": "Дорого для нас.", "R-3": "Очень дорого!", "R-4": "Говорят, дорого.",
             "R-5": "Недорого, но не сейчас.", "R-6": "Отправьте договор.", "R-7": "Скидка 100% нужна."}
    for name, text in texts.items():
        assert upload(recording_id=name).status_code == 202
        worker(FakeAsr("Добрый день.", text)).run_once()
    upload(user="ilyas", deal_id="B-1", recording_id="R-B")
    worker(FakeAsr("У других дорого.")).run_once()

    manager = sign_in("saule")
    assert found(manager, q="дорого") == {"R-1", "R-2", "R-3", "R-4", "R-5"}
    assert found(manager, q="  СЛИШКОМ   дорого ") == {"R-1"}
    assert found(manager, q="%") == {"R-7"}  # special characters are ordinary text
    assert found(manager, q="нет такого") == set()
    assert found(sign_in("manager_b"), q="дорого") == {"R-B"}
    assert found(sign_in("dana"), q="дорого") == set()
    hit = next(c for c in manager.get("/api/calls", params={"q": "дорого"}).json() if c["recording_id"] == "R-1")["hit"]
    assert hit == {"text": "Это слишком ДОРОГО.", "start_s": 1.0, "end_s": 2.0}


def test_search_reads_the_newest_transcript_and_the_deal_id(processed_call, sign_in):
    call, manager = processed_call("Қазір вақыт жоқ.", recording_id="R-1", language="kk"), sign_in("saule")
    edited = [{"idx": 0, "text": "Қазір уақыт жоқ."}]
    manager.post(f"/api/calls/{call}/transcripts", json={"expected_version": 1, "segments": edited})
    assert found(manager, q="УАҚЫТ ЖОҚ") == {"R-1"}
    assert found(manager, q="вақыт") == set()
    assert found(manager, q="d-1") == {"R-1"}


# T-FR-16: combined filters. A call recorded at 20:00 UTC belongs to the next day in Kazakhstan.
def test_filters(upload, worker, sign_in):
    def at(day, hour):
        return datetime(2026, 11, day, hour, tzinfo=timezone.utc).isoformat()

    upload(recording_id="R-1", language="ru", recorded_at=at(10, 9))
    worker(FakeAsr("Это дорого.")).run_once()
    upload(recording_id="R-2", language="kk", recorded_at=at(10, 20))
    upload(recording_id="R-3", language="ru", recorded_at=at(12, 9))
    manager = sign_in("saule")
    assert found(manager, **{"from": "2026-11-11", "to": "2026-11-11"}) == {"R-2"}
    assert found(manager, language="ru") == {"R-1", "R-3"}
    assert found(manager, language="ru", status="queued") == {"R-3"}
    assert found(manager, language="ru", status="completed", q="дорого", to="2026-11-10") == {"R-1"}


def test_list_shows_where_the_findings_are(processed_call, sign_in):
    processed_call()
    row = sign_in("arman").get("/api/calls").json()[0]
    assert [(m["type"], m["category"], m["start_s"]) for m in row["marks"]] == [
        ("objection", "price", 0.67), ("action", "send_info", 1.33)]
    assert 60 <= len(row["outline"]) <= 80 and max(row["outline"]) == 1


# T-FR-18: calls older than the retention period are deleted by the same job. Other teams are not touched.
def test_retention_period(processed_call, upload, worker, sign_in, db, settings):
    old, new = processed_call(recording_id="R-old"), processed_call(recording_id="R-new")
    other = upload(user="ilyas", deal_id="B-1").json()["call_id"]
    worker().run_once()
    db("UPDATE calls SET created_at = now() - interval '40 days' WHERE call_id = ANY(%s::uuid[])", [old, other])
    runner, admin = worker(), sign_in("olga")
    assert runner.expire_calls() == 0  # no period is set
    assert admin.put("/api/records/retention", json={"days": 0}).status_code == 422
    assert admin.put("/api/records/retention", json={"days": 30}).status_code == 204
    assert runner.expire_calls() == 1
    assert sign_in("saule").get(f"/api/calls/{old}").status_code == 404
    assert runner.run_once() and runner.expire_calls() == 0
    records = admin.get("/api/records").json()
    assert records["retention_days"] == 30
    assert {c["call_id"]: c["content_removed"] for c in records["calls"]} == {old: True, new: False}
    assert [a["action"] for a in records["audit"]][:3] == ["call.content_deleted", "call.retention_expired", "retention.changed"]
    assert len([p for p in settings.storage_dir.rglob("*") if p.is_file()]) == 2
