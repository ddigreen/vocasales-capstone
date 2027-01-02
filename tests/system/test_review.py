"""Transcript, evidence and human review (FR-8, FR-10 to FR-14, FR-18, risk R1)."""


def page(client, call):
    return client.get(f"/api/calls/{call}").json()


def review(client, finding, action, **extra):
    return client.patch(f"/api/findings/{finding['finding_id']}",
                        json={"action": action, "expected_revision": finding["revision"], **extra})


# T-FR-08, T-FR-11, T-FR-12: drafts cite the right place, and a due date comes only from the quote.
def test_findings_cite_the_segment_they_came_from(processed_call, sign_in):
    data = page(sign_in("arman"), processed_call(recorded_at="2026-12-01T10:00:00+05:00"))
    assert data["transcript"]["language"] == "ru" and data["transcript"]["model_name"] == "fake"
    objection, action = data["findings"]
    assert (objection["type"], objection["category"], objection["status"]) == ("objection", "price", "draft")
    assert objection["quote"] == data["transcript"]["segments"][1]["text"]
    assert (objection["start_s"], objection["end_s"]) == (0.67, 1.33)
    assert (action["category"], action["due_text"], action["due_date"]) == ("send_info", "до пятницы", "2026-12-04")


# T-FR-13: a finding changes only through a person, every change is recorded, a stale change gives 409.
def test_review_events_and_stale_revision(processed_call, sign_in, db):
    call = processed_call()
    manager, seller = sign_in("saule"), sign_in("arman")
    objection, action = page(manager, call)["findings"]
    assert db("SELECT count(*) AS n FROM findings WHERE status <> 'draft'")[0]["n"] == 0
    assert review(manager, objection, "confirm").json()["status"] == "confirmed"
    stale = review(seller, objection, "reject")
    assert (stale.status_code, stale.json()["detail"]["code"]) == (409, "stale_revision")
    assert review(seller, action, "correct", category="meeting", responsible="seller").json()["status"] == "corrected"

    after = page(manager, call)["findings"]
    assert [f["status"] for f in after] == ["confirmed", "corrected"]
    assert after[0]["reviewed_by"] == "saule" and after[1]["category"] == "meeting" and after[1]["due_date"] is None
    history = manager.get(f"/api/findings/{action['finding_id']}/history").json()
    assert history[0]["actor"] == "arman"
    assert history[0]["old_value"]["category"] == "send_info" and history[0]["new_value"]["category"] == "meeting"


def test_invalid_corrections(processed_call, sign_in):
    manager = sign_in("saule")
    objection = page(manager, processed_call())["findings"][0]
    assert review(manager, objection, "correct", category="meeting").json()["detail"]["code"] == "invalid_category"
    assert review(manager, objection, "correct").json()["detail"]["code"] == "nothing_changed"
    assert review(sign_in("dana"), objection, "confirm").status_code == 404


def test_finding_without_evidence_cannot_be_confirmed(processed_call, sign_in, db):
    call = processed_call()
    db("DELETE FROM evidence")
    response = review(sign_in("saule"), page(sign_in("saule"), call)["findings"][0], "confirm")
    assert (response.status_code, response.json()["detail"]["code"]) == (409, "no_evidence")


# T-FR-10: two corrections give versions 1, 2, 3; version 1 is unchanged; edited evidence needs a new look.
def test_transcript_versions(processed_call, sign_in, worker):
    call, manager = processed_call(), sign_in("saule")
    first = page(manager, call)
    assert review(manager, first["findings"][0], "confirm").status_code == 200

    def correct(version, idx, text):
        return manager.post(f"/api/calls/{call}/transcripts",
                            json={"expected_version": version, "segments": [{"idx": idx, "text": text}]})

    assert correct(1, 0, "Добрый день, Арман.").status_code == 201
    assert page(manager, call)["findings"][0]["status"] == "confirmed"  # its words did not change
    assert correct(1, 0, "Поздняя правка").json()["detail"]["code"] == "stale_version"
    assert correct(2, 1, "Для нас это немного дорого.").status_code == 201
    while worker().run_once():
        pass
    data = page(manager, call)
    assert [v["version"] for v in data["versions"]] == [3, 2, 1]
    price = data["findings"][0]
    assert (price["status"], price["needs_recheck"], price["quote"]) == ("draft", True, "Для нас это немного дорого.")
    assert len(data["findings"]) == 2  # the correction did not duplicate the finding
    old = manager.get(f"/api/calls/{call}/transcripts/1").json()["segments"]
    assert [s["text"] for s in old] == [s["text"] for s in first["transcript"]["segments"]]


# PoC clip kk2: Whisper wrote "вақыт жоқ" and the objection was lost. A correction brings it back.
def test_corrected_kazakh_text_reveals_the_missed_objection(processed_call, sign_in, worker):
    call = processed_call("Қазір вақыт жоқ, келесайда хабарла сайық.", language="kk")
    manager = sign_in("saule")
    assert page(manager, call)["findings"] == []
    manager.post(f"/api/calls/{call}/transcripts",
                 json={"expected_version": 1, "segments": [{"idx": 0, "text": "Қазір уақыт жоқ, келесі айда хабарласайық."}]})
    assert page(manager, call)["extracting"] is True
    worker().run_once()
    found = page(manager, call)["findings"]
    assert [(f["type"], f["category"], f["status"]) for f in found] == [
        ("objection", "timing", "draft"), ("action", "follow_up", "draft")]


# Risk R1: Kazakh and mixed transcripts are checked by a person before a finding can be confirmed.
def test_kazakh_findings_wait_for_the_transcript_check(processed_call, sign_in):
    call, manager = processed_call("Баға бізге қымбат.", language="kk"), sign_in("saule")
    data = page(manager, call)
    assert data["transcript_check"] == "required"
    blocked = review(manager, data["findings"][0], "confirm")
    assert (blocked.status_code, blocked.json()["detail"]["code"]) == (409, "transcript_check_required")
    assert manager.post(f"/api/calls/{call}/transcript-check", json={"expected_version": 1}).status_code == 204
    assert review(manager, data["findings"][0], "confirm").status_code == 200


# T-FR-14: the player can start from the middle of the recording.
def test_audio_supports_seeking(processed_call, sign_in):
    response = sign_in("arman").get(f"/api/calls/{processed_call()}/audio", headers={"Range": "bytes=1000-1099"})
    assert response.status_code == 206 and len(response.content) == 100


# T-FR-18: after a deletion nothing readable is left, only a log entry without content.
def test_deletion_removes_all_content(processed_call, sign_in, worker, db, settings):
    call, admin = processed_call(), sign_in("olga")
    manager = sign_in("saule")
    review(manager, page(manager, call)["findings"][0], "confirm")
    assert sign_in("admin_b").delete(f"/api/records/calls/{call}").status_code == 404
    assert admin.delete(f"/api/records/calls/{call}").status_code == 202
    assert manager.get(f"/api/calls/{call}").status_code == 404  # hidden at once
    worker().run_once()
    assert not [p for p in settings.storage_dir.rglob("*") if p.is_file()]
    for table in ("transcripts", "segments", "findings", "evidence", "review_events"):
        assert db(f"SELECT count(*) AS n FROM {table}")[0]["n"] == 0, table
    records = admin.get("/api/records").json()
    assert records["calls"][0]["content_removed"] is True
    assert [a["action"] for a in records["audit"]][:2] == ["call.content_deleted", "call.deletion_requested"]


def test_call_deleted_during_transcription_is_not_saved(upload, worker, sign_in, db):
    call = upload().json()["call_id"]
    runner = worker()
    runner.asr.during = lambda: sign_in("olga").delete(f"/api/records/calls/{call}")
    runner.run_once()
    runner.run_once()
    assert db("SELECT count(*) AS n FROM transcripts")[0]["n"] == 0
    assert {r["status"] for r in db("SELECT status FROM jobs")} == {"completed"}
