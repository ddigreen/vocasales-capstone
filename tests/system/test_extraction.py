"""Extraction rules that need no database (FR-11, FR-12, ADR-003)."""

from datetime import date
from types import SimpleNamespace

import pytest
from speech_worker import EvidenceLinker, ObjectionDetector, Segment
from speech_worker.action_extractor import ActionExtractor, find_due
from speech_worker.asr_adapter import AsrAdapter
from speech_worker.extraction import extract_findings

TUESDAY = date(2026, 12, 1)


def one(text):
    return [Segment(0.0, 1.0, text)]


# Regression for PoC clip ru3: an agreed meeting next week is a next action, not a timing objection.
def test_agreed_meeting_is_not_an_objection():
    text = "Хорошо, отправьте договор до пятницы, и мы назначим встречу на следующей неделе."
    assert ObjectionDetector().detect(one(text)) == []
    assert ActionExtractor().extract(one(text), TUESDAY)[0].category == "send_info"
    assert ObjectionDetector().detect(one("Давайте решим на следующей неделе."))[0].category == "timing"


def test_centre_is_not_a_price():
    assert ObjectionDetector().detect(one("Наш склад в центре города.")) == []


@pytest.mark.parametrize("text, words, day", [
    ("Отправлю до пятницы.", "до пятницы", date(2026, 12, 4)),
    ("Позвоните во вторник.", "во вторник", date(2026, 12, 8)),
    ("Перезвоню завтра.", "завтра", date(2026, 12, 2)),
    ("Созвонимся 15 февраля.", "15 февраля", date(2027, 2, 15)),
    ("Ұсынысты жұмаға дейін жіберемін.", "жұмаға дейін", date(2026, 12, 4)),
    ("Ертең хабарласайық.", "Ертең", date(2026, 12, 2)),
    ("Встретимся на следующей неделе.", "на следующей неделе", None),
    ("Отправьте договор.", None, None),
    ("Созвонимся 31 февраля.", "31 февраля", None),
])
def test_due_date_only_from_the_words(text, words, day):
    assert find_due(text, TUESDAY) == (words, day)


def test_repeated_words_keep_their_own_time():
    segments = [Segment(0.0, 1.0, "Это дорого."), Segment(1.0, 2.0, "Почему?"), Segment(2.0, 3.0, "Это дорого.")]
    assert [f.evidence.start for f in extract_findings(segments, TUESDAY)] == [0.0, 2.0]
    assert EvidenceLinker().link("это дорого", segments).start == 0.0


# Found with demo call DEMO-05: Whisper ended the last segment at 18.0 s in a file of 17.93 s.
@pytest.mark.parametrize("end, expected", [(18.0, 17.93), (17.5, 17.5), (25.0, None)])
def test_rounded_end_of_the_last_segment(end, expected):
    asr = AsrAdapter()
    raw = SimpleNamespace(start=13.0, end=end, text=" Подпишем документы.")
    info = SimpleNamespace(duration=17.93, language="ru", language_probability=1.0)
    asr._model = SimpleNamespace(transcribe=lambda *_, **__: (iter([raw]), info))
    if expected is None:
        with pytest.raises(ValueError):
            asr.transcribe("call.wav")
    else:
        assert asr.transcribe("call.wav").segments[0].end == expected
