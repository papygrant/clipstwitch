from clipstwitch.transcription.cue_builder import CueRules, build_cues
from clipstwitch.transcription.transcriber import TranscribedWord


def words(*timed_texts: tuple[float, float, str]) -> list[TranscribedWord]:
    return [TranscribedWord(start, end, text) for start, end, text in timed_texts]


def test_cues_hold_a_few_words_at_most():
    cues = build_cues(
        words(
            (0, 0.2, "un"), (0.2, 0.4, "deux"), (0.4, 0.6, "trois"), (0.6, 0.8, "quatre"), (0.8, 1, "cinq")
        ),
        CueRules(max_words=3, max_characters=50),
    )

    assert [cue.text for cue in cues] == ["un deux trois", "quatre cinq"]
    assert cues[0].start_seconds == 0 and cues[0].end_seconds == 0.6


def test_sentence_end_and_long_silence_start_a_new_cue():
    cues = build_cues(words((0, 0.3, "GG."), (0.3, 0.6, "Bien"), (2.0, 2.3, "joué")))

    assert [cue.text for cue in cues] == ["GG.", "Bien", "joué"]
