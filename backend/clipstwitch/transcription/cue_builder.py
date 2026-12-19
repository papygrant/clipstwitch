"""Groups timed words into short, punchy subtitle cues (a few words at a time, TikTok style)."""

from dataclasses import dataclass

from ..domain.project import SubtitleCue
from .transcriber import TranscribedWord

SENTENCE_ENDINGS = (".", "!", "?", "…")


@dataclass(frozen=True)
class CueRules:
    max_words: int = 4
    max_characters: int = 22
    max_duration_seconds: float = 2.0
    # A silence longer than this always starts a new cue.
    max_gap_seconds: float = 0.6


DEFAULT_CUE_RULES = CueRules()


def build_cues(words: list[TranscribedWord], rules: CueRules = DEFAULT_CUE_RULES) -> list[SubtitleCue]:
    cues: list[SubtitleCue] = []
    current_words: list[TranscribedWord] = []

    def flush() -> None:
        if current_words:
            cues.append(
                SubtitleCue(
                    start_seconds=current_words[0].start_seconds,
                    end_seconds=current_words[-1].end_seconds,
                    text=" ".join(word.text for word in current_words),
                )
            )
            current_words.clear()

    for word in words:
        if current_words and _starts_new_cue(current_words, word, rules):
            flush()
        current_words.append(word)
        if word.text.endswith(SENTENCE_ENDINGS):
            flush()
    flush()
    return cues


def _starts_new_cue(current_words: list[TranscribedWord], word: TranscribedWord, rules: CueRules) -> bool:
    text_length = sum(len(existing.text) + 1 for existing in current_words) + len(word.text)
    return (
        len(current_words) >= rules.max_words
        or text_length > rules.max_characters
        or word.end_seconds - current_words[0].start_seconds > rules.max_duration_seconds
        or word.start_seconds - current_words[-1].end_seconds > rules.max_gap_seconds
    )
