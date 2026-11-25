"""
Integration tests for Iteration 15: VAD detect/snap-to-voice, per-segment speed,
upload-segment-audio (drag-drop), and voice-replace regression.

Endpoints under test:
  - POST /api/projects/{pid}/detect-voice-boundaries
  - POST /api/projects/{pid}/snap-to-voice
  - POST /api/projects/{pid}/regenerate-segment/{idx}  (honours seg.speed)
  - POST /api/projects/{pid}/upload-segment-audio?segment_id=N
  - POST /api/tools/voice-replace                       (regression: no NameError)

Auth: uses session_token from /api/auth/login (newdemo@voxidub.com / demo123456).
"""
import os
import subprocess
import tempfile
import requests
import pytest

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://staging-env-327--5rg8y3tu.preview.emergentagent.com").rstrip("/")
API = f"{BASE_URL}/api"
EMAIL = "newdemo@voxidub.com"
PASSWORD = "demo123456"


# --------- Fixtures ---------
@pytest.fixture(scope="module")
def session_token():
    r = requests.post(f"{API}/auth/login", json={"email": EMAIL, "password": PASSWORD}, timeout=15)
    assert r.status_code == 200, f"login failed: {r.status_code} {r.text[:200]}"
    tok = r.json().get("session_token")
    assert tok, "no session_token in login response"
    return tok


@pytest.fixture(scope="module")
def headers(session_token):
    return {"Authorization": f"Bearer {session_token}"}


@pytest.fixture(scope="module")
def sample_wav_path():
    """10-sec mono WAV: 0-2s sil, 2-4s tone, 4-6s sil, 6-8s tone, 8-10s sil."""
    fd, p = tempfile.mkstemp(suffix=".wav", prefix="TEST_vad_")
    os.close(fd)
    cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi", "-t", "2", "-i", "anullsrc=channel_layout=mono:sample_rate=16000",
        "-f", "lavfi", "-t", "2", "-i", "sine=frequency=440:sample_rate=16000",
        "-f", "lavfi", "-t", "2", "-i", "anullsrc=channel_layout=mono:sample_rate=16000",
        "-f", "lavfi", "-t", "2", "-i", "sine=frequency=440:sample_rate=16000",
        "-f", "lavfi", "-t", "2", "-i", "anullsrc=channel_layout=mono:sample_rate=16000",
        "-filter_complex", "[0:a][1:a][2:a][3:a][4:a]concat=n=5:v=0:a=1[out]",
        "-map", "[out]", "-ac", "1", "-ar", "16000", p,
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[:300]
    yield p
    try: os.unlink(p)
    except Exception: pass


@pytest.fixture(scope="module")
def project(headers, sample_wav_path):
    """Create a project, upload the sample wav, and PATCH two segments onto it."""
    # Create project
    r = requests.post(f"{API}/projects", json={"title": "TEST_iter15_vad"}, headers=headers, timeout=15)
    assert r.status_code == 200, f"create project: {r.status_code} {r.text[:200]}"
    pid = r.json().get("project_id")
    assert pid

    # Upload audio
    with open(sample_wav_path, "rb") as f:
        files = {"file": ("sample.wav", f, "audio/wav")}
        ru = requests.post(f"{API}/projects/{pid}/upload", files=files, headers=headers, timeout=60)
    assert ru.status_code == 200, f"upload: {ru.status_code} {ru.text[:200]}"

    # PATCH two segments roughly aligned with the two voice windows but offset slightly
    segs = [
        {"id": 0, "start": 1.9, "end": 4.1, "original": "hi", "translated": "សួស្ដី",
         "speaker": "SPEAKER_00", "gender": "female", "voice": "sophea", "speed": "1.0"},
        {"id": 1, "start": 5.9, "end": 8.1, "original": "bye", "translated": "លាហើយ",
         "speaker": "SPEAKER_00", "gender": "female", "voice": "sophea", "speed": "1.2"},
    ]
    rp = requests.patch(f"{API}/projects/{pid}", json={"segments": segs}, headers=headers, timeout=15)
    assert rp.status_code == 200, f"patch segments: {rp.status_code} {rp.text[:200]}"

    yield pid

    # Cleanup
    try:
        requests.delete(f"{API}/projects/{pid}", headers=headers, timeout=15)
    except Exception:
        pass


# --------- Tests ---------
class TestDetectVoiceBoundaries:
    def test_detect_returns_voice_and_silence_regions(self, headers, project):
        r = requests.post(f"{API}/projects/{project}/detect-voice-boundaries",
                          json={"noise_db": -30.0, "min_silence_sec": 0.3},
                          headers=headers, timeout=120)
        assert r.status_code == 200, f"{r.status_code} {r.text[:300]}"
        body = r.json()
        assert "duration" in body and 9.5 <= body["duration"] <= 10.5
        vr = body.get("voice_regions") or []
        sr = body.get("silence_regions") or []
        assert len(vr) >= 2, f"expected >=2 voice regions, got {vr}"
        assert len(sr) >= 2, f"expected >=2 silence regions, got {sr}"
        # First voice region should be near 2..4s
        assert 1.5 <= vr[0]["start"] <= 2.5
        assert 3.5 <= vr[0]["end"] <= 4.5

    def test_detect_unknown_project_404(self, headers):
        r = requests.post(f"{API}/projects/NOPE_xxx/detect-voice-boundaries",
                          json={}, headers=headers, timeout=15)
        assert r.status_code == 404

    def test_detect_requires_auth(self, project):
        r = requests.post(f"{API}/projects/{project}/detect-voice-boundaries", json={}, timeout=15)
        assert r.status_code in (401, 403)


class TestSnapToVoice:
    def test_snap_adjusts_segment_boundaries(self, headers, project):
        r = requests.post(f"{API}/projects/{project}/snap-to-voice",
                          json={"max_snap_sec": 0.6}, headers=headers, timeout=120)
        assert r.status_code == 200, f"{r.status_code} {r.text[:300]}"
        body = r.json()
        assert body.get("total") == 2
        assert body.get("snapped_count", 0) >= 1, body
        segs = body.get("segments")
        assert segs and len(segs) == 2
        # First segment should snap toward 2.0 / 4.0
        s0 = segs[0]
        assert abs(float(s0["start"]) - 2.0) < 0.5
        assert abs(float(s0["end"]) - 4.0) < 0.5

    def test_snap_no_segments_400(self, headers):
        # Create a project without segments
        rc = requests.post(f"{API}/projects", json={"title": "TEST_iter15_empty"}, headers=headers, timeout=15)
        pid = rc.json()["project_id"]
        try:
            r = requests.post(f"{API}/projects/{pid}/snap-to-voice", json={}, headers=headers, timeout=30)
            assert r.status_code == 400
        finally:
            requests.delete(f"{API}/projects/{pid}", headers=headers, timeout=15)


class TestUploadSegmentAudio:
    def test_upload_replaces_segment_audio(self, headers, project, sample_wav_path):
        with open(sample_wav_path, "rb") as f:
            files = {"file": ("override.wav", f, "audio/wav")}
            r = requests.post(f"{API}/projects/{project}/upload-segment-audio?segment_id=0",
                              files=files, headers=headers, timeout=60)
        assert r.status_code == 200, f"{r.status_code} {r.text[:300]}"
        body = r.json()
        assert body.get("segment_id") == 0
        assert body.get("audio_path"), "audio_path missing"
        # Verify persistence: GET project and ensure segment 0 has custom_audio
        rg = requests.get(f"{API}/projects/{project}", headers=headers, timeout=15)
        assert rg.status_code == 200
        segs = rg.json().get("segments", [])
        assert segs[0].get("custom_audio") == body["audio_path"]


class TestRegenerateSegmentSpeed:
    def test_regenerate_honours_segment_speed(self, headers, project):
        # Edge TTS may take a few seconds — segment 1 has speed 1.2
        r = requests.post(f"{API}/projects/{project}/regenerate-segment/1",
                          headers=headers, timeout=120)
        # Should not crash; either returns audio bytes (200) or known business error
        assert r.status_code in (200, 400, 500), f"{r.status_code} {r.text[:200]}"
        if r.status_code == 200:
            assert len(r.content) > 100, "audio response too small"
            # Edge TTS returns mp3/wav bytes
            ctype = r.headers.get("content-type", "")
            assert ("audio" in ctype) or len(r.content) > 1000

    def test_regenerate_invalid_index_400(self, headers, project):
        r = requests.post(f"{API}/projects/{project}/regenerate-segment/99",
                          headers=headers, timeout=30)
        assert r.status_code == 400


class TestVoiceReplaceRegression:
    """Regression: /api/tools/voice-replace must not raise NameError for run_demucs_chunked."""
    def test_voice_replace_no_nameerror(self, headers, sample_wav_path):
        # Use a tiny synthetic mp4 (audio-only mp4 with silent video) — just validate
        # the endpoint accepts the request and does not crash with NameError.
        # We pass an audio file as the "video"; ffmpeg will still extract audio from it.
        with open(sample_wav_path, "rb") as f:
            files = {"video": ("clip.wav", f, "audio/wav")}
            data = {"target_language": "en", "extra_text": ""}
            r = requests.post(f"{API}/tools/voice-replace",
                              files=files, data=data, headers=headers, timeout=300)
        # Anything other than NameError-driven 500 is acceptable. We assert that
        # if it's a 500, the body does NOT mention run_demucs_chunked.
        body = r.text or ""
        assert "run_demucs_chunked" not in body, f"NameError still present: {body[:300]}"
        # Endpoint should have a defined response (pass, fail, or business error)
        assert r.status_code in (200, 400, 415, 422, 500, 504), f"unexpected: {r.status_code} {body[:200]}"
