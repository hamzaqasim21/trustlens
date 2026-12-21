"""
How a reel's audio is turned into words, and whether those words count as
speech. Shared by the website scan (video_transcriber.py) and the browser
extension (gateway/reel_audio.py), so one reel is heard and judged the same way
in both.

Everything here is measured, 2026-12-20, on 20 real reels (4 English talker,
8 Urdu talker, 8 music/singing reels from one account):

1. No Urdu "primer" sentence. We used to give Whisper the sentence
   "یہ ایک اردو ویڈیو ہے..." to push it toward Urdu script. On 6 of 8 Urdu
   talker reels the first 30 s then came out as "ایک ایک ایک ایک ..." (the
   primer's own word, looped), the loop filter threw that window away, and
   most of what the person said was lost. Without the primer 6 of 8 were
   fixed at the same speed. Urdu script still comes out because the language
   is set to Urdu.

2. Retry only a window that loops. The other 2 reels still looped. Whisper's
   standard fix is to decode that 30 s window again a bit more randomly
   ("temperature"). Its default also retries every window it is unsure of,
   which on Urdu is nearly all of them: 15-29 s per reel. Retrying only a
   looping window fixed all 8 Urdu reels (1.5-18 s) and left English at 1-3 s.

3. Whisper's own "this window is silence" skip is off. With retries limited to
   loops, the library skips any window it rates more than 60% "no speech"; it
   rated real Urdu speech windows 71-86%. Silence is already removed by the
   voice-activity filter (VAD), and grade() below drops segments that are
   both "no speech" AND low-confidence.

4. Speech vs. music or singing (grade()). Whisper writes out song lyrics as if
   someone were talking. On the 20 reels, singing came out slow (1.5-1.8 words
   per second of voice; talking 2.4-3.8) and with low word confidence (-1.11
   or lower; talking -0.86 or higher on its first, non-retried pass). A sung chorus that is short and repetitive
   ("love you you you you", seen live on a reel) is caught by the word count
   and repetition rules. This is a rule, not a music detector: it can be
   wrong, so a reel it calls "no clear speech" shows Whisper's guess, labelled
   as such, and does not use it for the score.
"""
from __future__ import annotations

import re

# Decode a looping window again at these temperatures, in order.
LOOP_RETRY_TEMPERATURES = (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)   # Whisper's own standard steps

# grade() thresholds (see point 4 above).
MIN_LANGUAGE_PROB = 0.5     # Whisper unsure which language it is
MIN_MEAN_LOGPROB = -1.0     # Whisper unsure of the words
MIN_WORDS = 5               # fewer words is a lyric or a background voice
MIN_UNIQUE_RATIO = 0.5      # half the words repeated = chorus or a loop
# Words per second of voice (silence and music-only parts already removed by
# the voice filter). Measured: talkers 2.4-3.8, the three singing reels 1.5-1.8.
MIN_WORDS_PER_VOICE_SECOND = 2.0

_WORD = re.compile(r"\w", re.UNICODE)


def make_repeatable() -> None:
    """Call right before each transcribe(). A retried window is decoded with
    some randomness; a fixed seed makes it the same randomness every time, so
    the same reel always gives the same transcript and the same verdict
    (measured: without it one Urdu reel flipped between "clear" and "unclear"
    from one run to the next)."""
    try:
        import ctranslate2
        ctranslate2.set_random_seed(20261220)
    except Exception:       # older ctranslate2: still works, just not repeatable
        pass


def transcribe_options(language: str | None) -> dict:
    """Keyword arguments for faster-whisper's model.transcribe()."""
    return {
        "language": language,
        "beam_size": 1,
        "temperature": LOOP_RETRY_TEMPERATURES,
        # One candidate per retry (the library default is 5). Measured
        # 2026-12-21 on 15 real reels (Ducky Bhai, Irfan Junejo, Mynaa,
        # garyvee): identical clear / unclear / no-speech verdict on all 15,
        # Urdu reels that loop 17-26 s -> 7-8 s, English unchanged. With 5,
        # Ducky Bhai's 2nd and 3rd reels never fit in a scan's time limit.
        "best_of": 1,
        "compression_ratio_threshold": 2.4,   # = "this window loops": retry it
        "log_prob_threshold": None,           # never retry just for being unsure
        "no_speech_threshold": None,          # point 3: don't skip real Urdu windows
        "vad_filter": True,                   # skip music-only and silent stretches
        "condition_on_previous_text": False,  # the main cause of loops
        "initial_prompt": None,               # point 1: no Urdu primer
    }


def keep_segment(seg) -> bool:
    """False for a segment Whisper itself doubts is speech, or one that still
    loops after the retries."""
    if seg.no_speech_prob > 0.6 and seg.avg_logprob < -0.8:
        return False
    if seg.compression_ratio > 2.4:
        return False
    return bool(seg.text.strip())


def real_words(text: str) -> list[str]:
    return [w for w in (text or "").split() if _WORD.search(w)]


def grade(text: str, segments: list, language_probability: float,
          voice_seconds: float | None = None) -> dict:
    """Is this clear speech we can judge, or not?

    `segments` are the kept Whisper segments (avg_logprob, temperature, start,
    end). `voice_seconds` is how much of the audio the voice filter kept
    (faster-whisper's info.duration_after_vad). Returns {"is_reliable", "quality", "reason"}; `reason` is a plain
    sentence for the screen when it is not clear speech.
    """
    words = real_words(text)
    if not words:
        return {"is_reliable": False, "quality": "none",
                "reason": "no speech was heard: only music, background sound or silence"}

    # Judge the words' confidence on the normal first pass. A window that had
    # to be retried was decoded with randomness, so its confidence is low even
    # for real speech (measured: -2.75 on a clear Urdu talker).
    first_pass = [s for s in segments if getattr(s, "temperature", 0.0) == 0.0] or segments
    mean_lp = (sum(s.avg_logprob for s in first_pass) / len(first_pass)) if first_pass else -9.0
    unique_ratio = len({w.lower() for w in words}) / len(words)
    # Speed over the stretches whose words were kept: a window dropped for
    # looping must not make a fast talker look slow.
    kept_seconds = sum(max(0.0, s.end - s.start) for s in segments)
    if voice_seconds:
        kept_seconds = min(kept_seconds, voice_seconds)
    words_per_second = (len(words) / kept_seconds) if kept_seconds > 3 else None

    reason = None
    if len(words) < MIN_WORDS:
        reason = ("only a few words were heard, which is usually a song lyric or a "
                  "voice in the background, not someone talking")
    elif unique_ratio < MIN_UNIQUE_RATIO:
        reason = ("the same few words keep repeating, which is what a song chorus "
                  "(or the speech model getting stuck) looks like")
    elif language_probability < MIN_LANGUAGE_PROB:
        reason = ("the speech model couldn't tell which language this is, "
                  "which usually means music or singing")
    elif words_per_second is not None and words_per_second < MIN_WORDS_PER_VOICE_SECOND:
        reason = ("the words come slowly and drawn out, the way they do when someone "
                  "sings, not talks")
    elif mean_lp <= MIN_MEAN_LOGPROB:
        reason = ("the speech model was unsure of the words, which usually means "
                  "singing, or music over the voice")
    return {
        "is_reliable": reason is None,
        "quality": "good" if reason is None else "rough",
        "reason": reason,
        "word_count": len(words),
        "unique_ratio": round(unique_ratio, 2),
        "mean_logprob": round(mean_lp, 2),
        "words_per_second": round(words_per_second, 2) if words_per_second else None,
    }
