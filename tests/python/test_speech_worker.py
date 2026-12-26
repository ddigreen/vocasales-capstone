"""Automated tests for the PA2 proof of concept (run: python -m pytest tests/python -q).

PT-01..PT-04 run without a model download. PT-05 runs the real model and is skipped
unless the synthetic clips exist (generate them with src/worker/poc/make_synthetic_clips.sh).
"""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src" / "worker"))

from speech_worker import (  # noqa: E402
    EvidenceLinker, ObjectionDetector, Segment, corpus_wer, normalize, validate_segments, wer,
)


# PT-01 (NFR-4): WER uses the published normalization and edit-distance definition.
def test_wer_normalization_and_counts():
    assert normalize("Цена, ВЫСОКАЯ! Ёлка") == ["цена", "высокая", "елка"]
    assert wer("для нас это дорого", "для нас это дорого") == 0.0
    assert wer("для нас это дорого", "для нас дорого") == pytest.approx(0.25)   # one deletion
    assert wer("баға бізге қымбат", "баға бізге қымбат емес") == pytest.approx(1 / 3)  # one insertion
    assert corpus_wer([("a b c d", "a b x d"), ("e f", "e f")]) == pytest.approx(1 / 6)
    with pytest.raises(ValueError):
        wer("", "anything")


# PT-02 (FR-8): invalid segment timestamps are rejected.
def test_segment_validation_rejects_bad_timestamps():
    ok = [Segment(0.0, 1.5, "a"), Segment(1.5, 3.0, "b")]
    assert validate_segments(ok, duration=3.0) == ok
    for bad in ([Segment(-0.1, 1.0, "a")], [Segment(2.0, 2.0, "a")], [Segment(0.0, 4.0, "a")],
                [Segment(1.0, 2.0, "a"), Segment(0.5, 1.5, "b")]):
        with pytest.raises(ValueError):
            validate_segments(bad, duration=3.0)


# PT-03 (FR-11, FR-13): RU, KK and mixed objections become draft items with a quote.
def test_detector_finds_ru_kk_and_mixed_objections_as_drafts():
    segments = [
        Segment(0.0, 2.0, "Здравствуйте, это слишком дорого для нас."),
        Segment(2.0, 4.0, "Қазір уақыт жоқ, кейін хабарласайық."),
        Segment(4.0, 6.0, "Ұсыныс жақсы, но цена высокая."),
        Segment(6.0, 8.0, "Хорошо, отправьте договор."),
    ]
    items = ObjectionDetector().detect(segments)
    assert [i.category for i in items] == ["price", "timing", "price"]
    assert all(i.status == "draft" for i in items)
    assert items[0].quote == segments[0].text


# PT-04 (FR-11, NFR-5): a quote is anchored to the right time span; unsupported quotes are not.
def test_evidence_linker_anchors_supported_quotes_only():
    segments = [
        Segment(0.0, 2.0, "Добрый день."),
        Segment(2.0, 5.0, "Ваше предложение интересное, но"),
        Segment(5.0, 8.0, "для нас это слишком дорого."),
    ]
    linker = EvidenceLinker(min_overlap=0.8)
    ev = linker.link("для нас это слишком дорого", segments)
    assert ev is not None and (ev.start, ev.end) == (5.0, 8.0)
    spanning = linker.link("предложение интересное но для нас это слишком дорого", segments)
    assert spanning is not None and (spanning.start, spanning.end) == (2.0, 8.0)
    assert linker.link("мы готовы подписать договор сегодня", segments) is None


CLIPS = ROOT / "src" / "worker" / "poc" / "clips"


# PT-05 (FR-8, NFR-3): the real model returns valid timestamps and language metadata.
@pytest.mark.skipif(not (CLIPS / "ru1.wav").exists(), reason="synthetic clips not generated")
def test_real_model_transcribes_a_russian_clip():
    from speech_worker import AsrAdapter

    tr = AsrAdapter(model_size="small").transcribe(str(CLIPS / "ru1.wav"), language="ru")
    assert tr.language == "ru"
    assert tr.segments and tr.duration > 0
    assert wer("Здравствуйте, я посмотрел ваше предложение, но для нас это слишком дорого.", tr.text) <= 0.25
