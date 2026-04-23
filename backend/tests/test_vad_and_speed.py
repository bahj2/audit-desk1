"""
Tests for the new VAD + per-segment speed + drag-drop audio features.

Strategy:
 - Synthesize a tiny WAV via ffmpeg with alternating voice/silence, then
   run the ffmpeg `silencedetect` helpers directly (no DB, no auth).
 - Validate the density/fit helper math on the frontend is consistent with
   a simple chars/sec calculation (sanity only — frontend owns the display).

Run from /app/backend via:
   pytest tests/test_vad_and_speed.py -v
"""
import os
import subprocess
import tempfile
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from server import _run_silencedetect, _silences_to_voice_regions, _get_audio_duration, fit_audio_to_duration, trim_to_duration, apply_canvas_speed  # noqa: E402


def _make_wav_with_silences(path: str):
    """Build a 10-second mono WAV: 0-2s silence, 2-4s tone, 4-6s silence, 6-8s tone, 8-10s silence."""
    cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi", "-t", "2", "-i", "anullsrc=channel_layout=mono:sample_rate=16000",
        "-f", "lavfi", "-t", "2", "-i", "sine=frequency=440:sample_rate=16000",
        "-f", "lavfi", "-t", "2", "-i", "anullsrc=channel_layout=mono:sample_rate=16000",
        "-f", "lavfi", "-t", "2", "-i", "sine=frequency=440:sample_rate=16000",
        "-f", "lavfi", "-t", "2", "-i", "anullsrc=channel_layout=mono:sample_rate=16000",
        "-filter_complex", "[0:a][1:a][2:a][3:a][4:a]concat=n=5:v=0:a=1[out]",
        "-map", "[out]",
        "-ac", "1", "-ar", "16000", path,
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, f"ffmpeg failed: {r.stderr[:400]}"


@pytest.fixture(scope="module")
def sample_wav():
    fd, p = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    _make_wav_with_silences(p)
    yield p
    try:
        os.unlink(p)
    except Exception:
        pass


def test_audio_duration(sample_wav):
    dur = _get_audio_duration(sample_wav)
    assert 9.8 <= dur <= 10.2, f"expected ~10s, got {dur}"


def test_silencedetect_detects_silent_regions(sample_wav):
    silences = _run_silencedetect(sample_wav, noise_db=-30.0, min_silence_sec=0.3)
    # Expect at least 2 silence intervals (start, middle); final trailing silence may be merged
    assert len(silences) >= 2, f"expected ≥2 silence intervals, got {silences}"
    # Each interval is (start, end) with start < end
    for s, e in silences:
        assert e > s


def test_voice_regions_inverse(sample_wav):
    duration = _get_audio_duration(sample_wav)
    silences = _run_silencedetect(sample_wav, noise_db=-30.0, min_silence_sec=0.3)
    voice = _silences_to_voice_regions(silences, duration)
    # Expect 2 voice regions (2-4s and 6-8s)
    assert len(voice) >= 2, f"expected ≥2 voice intervals, got {voice}"
    # Voice regions should roughly coincide with the two sine-tone windows
    # (allow 0.5s tolerance for ffmpeg's detection lag)
    first = voice[0]
    assert 1.5 <= first[0] <= 2.5, f"voice[0] start should be near 2.0, got {first[0]}"
    assert 3.5 <= first[1] <= 4.5, f"voice[0] end should be near 4.0, got {first[1]}"


def test_silences_to_voice_regions_empty_handling():
    # No silences → whole duration is voice
    out = _silences_to_voice_regions([], 10.0)
    assert out == [(0.0, 10.0)]
    # No duration → empty
    out = _silences_to_voice_regions([], 0.0)
    assert out == []


def test_fit_audio_to_duration_noop_short_audio():
    """If audio already fits, fit_audio_to_duration should return it untouched."""
    from pydub import AudioSegment
    silent = AudioSegment.silent(duration=500)  # 500 ms
    out = fit_audio_to_duration(silent, 1000)   # target 1s → already fits
    assert len(out) == 500


def test_fit_audio_to_duration_speeds_up():
    """Legacy test: 2s audio fit to 1s slot → exactly 1s (now via trim, not compress)."""
    from pydub import AudioSegment
    silent = AudioSegment.silent(duration=2000)
    out = fit_audio_to_duration(silent, 1000)
    # user requested trim-not-compress — output should be exactly target length
    assert 950 <= len(out) <= 1050, f"got {len(out)}ms, want ~1000ms"


def test_trim_to_duration_never_compresses():
    """Canvas speed is authoritative — overflowing audio is TRIMMED, never speed-changed."""
    from pydub.generators import Sine
    # 3s tone → 2s slot should become 2s by truncation (not by 1.5x compress)
    tone = Sine(440).to_audio_segment(duration=3000)
    out = trim_to_duration(tone, 2000)
    assert 1990 <= len(out) <= 2010, f"got {len(out)}ms, want ~2000ms (trim, not compress)"
    # short audio: no change
    short = Sine(440).to_audio_segment(duration=500)
    out2 = trim_to_duration(short, 2000)
    assert len(out2) == 500, f"short audio must not be padded, got {len(out2)}ms"


def test_apply_canvas_speed_respects_user_value():
    """User's canvas speed slider is the source of truth — 1.5x must give ~2/3 duration."""
    from pydub.generators import Sine
    tone = Sine(440).to_audio_segment(duration=3000)
    fast = apply_canvas_speed(tone, 1.5)
    # 3000 / 1.5 = 2000 ms, allow ±5% ffmpeg rounding
    assert 1900 <= len(fast) <= 2100, f"1.5x: got {len(fast)}ms, want ~2000ms"
    slow = apply_canvas_speed(tone, 0.5)
    # 3000 / 0.5 = 6000 ms, allow ±5%
    assert 5700 <= len(slow) <= 6300, f"0.5x: got {len(slow)}ms, want ~6000ms"
    # speed = 1.0 must be a no-op (no ffmpeg call overhead)
    same = apply_canvas_speed(tone, 1.0)
    assert len(same) == len(tone), "speed=1.0 must be a no-op"


# ---- Density/fit math sanity (mirrors the frontend meter) ----
def test_density_helper_math():
    """Reproduce the frontend density calc to ensure stable thresholds."""
    def density(chars, slot_sec, speed):
        eff = slot_sec * speed
        return chars / eff if eff > 0 else 0
    # 150 chars over 10s at 1.0x → 15 c/s (tight)
    assert 14.9 < density(150, 10, 1.0) < 15.1
    # same at 1.5x → 10 c/s (good)
    assert 9.9 < density(150, 10, 1.5) < 10.1
    # 300 chars / 10s / 1.0x → 30 c/s (overflow)
    assert density(300, 10, 1.0) > 22
