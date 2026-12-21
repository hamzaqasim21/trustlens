"""Speech vs. music/singing grading and the shared Whisper settings
(speech_quality.py). No audio and no model: segments are faked."""
from types import SimpleNamespace as Seg

import speech_quality as sq


def seg(text, start, end, lp=-0.3, temperature=0.0, nsp=0.1, cr=1.6):
    return Seg(text=text, start=start, end=end, avg_logprob=lp, temperature=temperature,
               no_speech_prob=nsp, compression_ratio=cr)


TALK = ("I believe comic books are the underrated storytelling medium of the world "
        "and they should be respected like the best literature ever written")


def test_no_words_means_no_speech():
    g = sq.grade("", [], 0.58)
    assert g["is_reliable"] is False and g["quality"] == "none"
    assert "no speech" in g["reason"]


def test_clear_talking_counts():
    g = sq.grade(TALK, [seg(TALK, 0.0, 8.0)], 0.99, voice_seconds=8.0)
    assert g["is_reliable"] is True and g["reason"] is None


def test_the_love_you_you_you_lyric_from_a_real_reel_is_not_speech():
    # Seen live 2026-12-20 on a music reel: Whisper "heard" this, 95% sure it was Urdu.
    text = "لو یو یو یو یو"
    g = sq.grade(text, [seg(text, 30.0, 33.0)], 0.95, voice_seconds=3.0)
    assert g["is_reliable"] is False
    assert "few words" in g["reason"]


def test_a_repeating_chorus_is_not_speech():
    text = "la zantera por es " * 6
    g = sq.grade(text, [seg(text, 0.0, 10.0)], 0.9, voice_seconds=10.0)
    assert g["is_reliable"] is False and "repeating" in g["reason"]


def test_slow_drawn_out_words_read_as_singing():
    # 15 words over 13.6 s of voice = 1.1 words/s (a real sung ad jingle).
    text = " ".join(f"word{i}" for i in range(15))
    g = sq.grade(text, [seg(text, 0.1, 13.7)], 0.69, voice_seconds=13.6)
    assert g["is_reliable"] is False and "sings" in g["reason"]


def test_a_dropped_looping_window_does_not_make_a_talker_look_slow():
    # 40 s of voice, but the first 30 s window looped and was dropped: the
    # speed is judged on the 10 s that was kept.
    text = " ".join(f"word{i}" for i in range(30))
    g = sq.grade(text, [seg(text, 30.0, 40.0)], 0.99, voice_seconds=40.0)
    assert g["is_reliable"] is True


def test_unsure_words_read_as_music_over_the_voice():
    g = sq.grade(TALK, [seg(TALK, 0.0, 8.0, lp=-1.13)], 0.9, voice_seconds=8.0)
    assert g["is_reliable"] is False and "unsure of the words" in g["reason"]


def test_a_retried_windows_low_confidence_is_not_held_against_real_speech():
    # Retried windows are decoded with randomness, so their confidence is low
    # even for clear speech; the first pass decides.
    more = "then we moved to a new town where all the boys played football every single evening"
    segs = [seg(TALK, 0.0, 8.0, lp=-0.6), seg(more, 8.0, 16.0, lp=-2.7, temperature=0.6)]
    g = sq.grade(TALK + " " + more, segs, 0.96, voice_seconds=16.0)
    assert g["is_reliable"] is True


def test_unknown_language_is_not_speech_we_judge():
    g = sq.grade(TALK, [seg(TALK, 0.0, 8.0)], 0.3, voice_seconds=8.0)
    assert g["is_reliable"] is False and "which language" in g["reason"]


def test_whisper_settings_have_no_urdu_primer_and_retry_only_loops():
    opts = sq.transcribe_options("ur")
    assert opts["initial_prompt"] is None            # the primer caused "ایک ایک ایک" loops
    assert opts["log_prob_threshold"] is None        # never retry just for being unsure
    assert opts["no_speech_threshold"] is None       # real Urdu windows were being skipped
    assert opts["compression_ratio_threshold"] == 2.4
    assert opts["temperature"][0] == 0.0 and len(opts["temperature"]) > 1
    assert opts["best_of"] == 1                      # 5 candidates per retry made Urdu reels 3x slower


def test_segments_whisper_doubts_or_that_still_loop_are_dropped():
    assert sq.keep_segment(seg("hello there", 0, 1)) is True
    assert sq.keep_segment(seg("hello there", 0, 1, nsp=0.7, lp=-0.9)) is False
    assert sq.keep_segment(seg("ایک ایک ایک", 0, 1, cr=5.0)) is False
    assert sq.keep_segment(seg("   ", 0, 1)) is False
