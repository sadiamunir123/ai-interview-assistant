"""
Communication analysis derived from a Whisper transcript (text + segments).

All of this operates on data we already have from speech.transcribe_audio(),
so it stays fast and needs no extra model calls.
"""
import re

FILLER_WORDS = {
    "um", "uh", "uhh", "umm", "like", "you know", "basically", "actually",
    "literally", "sort of", "kind of", "i mean", "so yeah", "right",
}

_WORD_RE = re.compile(r"[a-zA-Z']+")


def count_filler_words(text: str) -> int:
    lower = text.lower()
    count = 0
    for phrase in FILLER_WORDS:
        count += len(re.findall(rf"\b{re.escape(phrase)}\b", lower))
    return count


def detect_pauses(segments: list[dict], gap_threshold_seconds: float = 1.2) -> int:
    """Counts gaps between consecutive transcript segments longer than the threshold —
    a reasonable proxy for noticeable pauses/hesitation in the absence of raw audio energy analysis."""
    pauses = 0
    for prev, curr in zip(segments, segments[1:]):
        gap = curr.get("start", 0) - prev.get("end", 0)
        if gap >= gap_threshold_seconds:
            pauses += 1
    return pauses


def speaking_rate_wpm(text: str, duration_seconds: float) -> float:
    if duration_seconds <= 0:
        return 0.0
    word_count = len(_WORD_RE.findall(text))
    return round((word_count / duration_seconds) * 60, 1)


def fluency_score(wpm: float, filler_count: int, word_count: int, pause_count: int) -> float:
    """Heuristic 0-100 fluency score. Ideal conversational speaking pace is ~110-160 WPM;
    penalize filler-word density and excessive pausing."""
    score = 100.0

    if wpm < 90 or wpm > 190:
        score -= 15
    elif wpm < 110 or wpm > 160:
        score -= 7

    filler_density = filler_count / max(word_count, 1)
    score -= min(30, filler_density * 300)  # each 1% filler density costs 3 points, capped

    score -= min(20, pause_count * 4)

    return round(max(0.0, min(100.0, score)), 1)


def analyze_communication(text: str, segments: list[dict], duration_seconds: float) -> dict:
    word_count = len(_WORD_RE.findall(text))
    filler_count = count_filler_words(text)
    pause_count = detect_pauses(segments)
    wpm = speaking_rate_wpm(text, duration_seconds)
    fluency = fluency_score(wpm, filler_count, word_count, pause_count)

    return {
        "speaking_wpm": wpm,
        "filler_word_count": filler_count,
        "pause_count": pause_count,
        "fluency_score": fluency,
    }
