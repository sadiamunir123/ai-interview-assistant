from app.services.communication import (
    count_filler_words,
    detect_pauses,
    fluency_score,
    speaking_rate_wpm,
)


def test_count_filler_words():
    text = "Um, so I basically, like, worked on this project, you know, for six months."
    count = count_filler_words(text)
    assert count >= 4  # um, basically, like, you know


def test_count_filler_words_none():
    assert count_filler_words("I built a scalable API using FastAPI and PostgreSQL.") == 0


def test_detect_pauses():
    segments = [
        {"start": 0.0, "end": 2.0},
        {"start": 2.1, "end": 4.0},   # small gap, not a pause
        {"start": 6.0, "end": 8.0},   # 2s gap, counts as pause
    ]
    assert detect_pauses(segments) == 1


def test_speaking_rate_wpm():
    text = " ".join(["word"] * 150)
    wpm = speaking_rate_wpm(text, duration_seconds=60)
    assert wpm == 150.0


def test_speaking_rate_wpm_zero_duration():
    assert speaking_rate_wpm("some words here", duration_seconds=0) == 0.0


def test_fluency_score_ideal_pace():
    score = fluency_score(wpm=140, filler_count=0, word_count=200, pause_count=0)
    assert score == 100.0


def test_fluency_score_penalizes_fillers_and_pauses():
    score = fluency_score(wpm=140, filler_count=20, word_count=200, pause_count=5)
    assert score < 100.0
