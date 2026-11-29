# Iteration 17: proxy-safe 502/504->503 errors, VoxPocket Colab-first (mock GPU), public notebook sanitized
import os, re, json, time
import pytest
import requests

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL').rstrip('/')
TOKEN = "test_session_translate_001"
H = {"Authorization": f"Bearer {TOKEN}"}
MOCK_FILE = "/tmp/mock_last_voxpocket.json"


def set_colab(url, secret):
    r = requests.post(f"{BASE_URL}/api/user/colab-settings", headers=H,
                      json={"colab_gpu_url": url, "colab_gpu_secret": secret}, timeout=60)
    assert r.status_code == 200, r.text
    return r


# Health
def test_root():
    r = requests.get(f"{BASE_URL}/api/", timeout=30)
    assert r.status_code == 200
    assert r.json()["message"] == "VoxiDub API"


# Proxy-safe errors (no Colab -> HF demo quota exhausted -> 503 JSON)
class TestProxySafe:
    def test_sync_regenerate_503_json(self):
        set_colab("", "")
        r = requests.post(f"{BASE_URL}/api/projects/proj-voxpocket-001/regenerate-segment/1", headers=H, timeout=290)
        print("STATUS", r.status_code, r.headers.get("content-type"), r.headers.get("x-original-status"), r.text[:400])
        if r.status_code == 200:
            pytest.skip("HF demo quota reset - got audio (external)")
        assert r.status_code == 503
        assert "application/json" in r.headers.get("content-type", "")
        d = r.json()["detail"]
        assert "VoxPocket voice cloning failed and no fallback was available" in d
        assert r.headers.get("x-original-status") == "502"

    def test_async_regenerate_503_json(self):
        set_colab("", "")
        r = requests.post(f"{BASE_URL}/api/projects/proj-voxpocket-001/regenerate-segment-async/1", headers=H, timeout=60)
        assert r.status_code == 200, r.text
        job_id = r.json()["job_id"]
        final = None
        for _ in range(90):
            time.sleep(3)
            p = requests.get(f"{BASE_URL}/api/regenerate-job/{job_id}", headers=H, timeout=60)
            ct = p.headers.get("content-type", "")
            if "json" in ct:
                body = p.json()
                if isinstance(body, dict) and body.get("status") == "in_progress":
                    continue
            final = p
            break
        assert final is not None, "job never finished"
        print("ASYNC FINAL", final.status_code, final.headers.get("content-type"), final.headers.get("x-original-status"), final.text[:400])
        if final.status_code == 200 and "audio" in final.headers.get("content-type", ""):
            pytest.skip("HF demo quota reset (external)")
        assert final.status_code == 503
        assert "application/json" in final.headers.get("content-type", "")
        assert "VoxPocket voice cloning failed and no fallback was available" in final.json()["detail"]


# Other status codes unchanged
class TestOtherCodes:
    def test_404(self):
        r = requests.get(f"{BASE_URL}/api/projects/does-not-exist", headers=H, timeout=30)
        assert r.status_code == 404 and "detail" in r.json()

    def test_401(self):
        r = requests.get(f"{BASE_URL}/api/auth/me", timeout=30)
        assert r.status_code == 401 and "detail" in r.json()

    def test_422(self):
        r = requests.patch(f"{BASE_URL}/api/projects/proj-translate-001", headers=H, json={"num_speakers": 99}, timeout=30)
        assert r.status_code == 422 and "detail" in r.json()


# VoxPocket Colab-first via mock GPU
class TestColabFirst:
    def test_regenerate_via_mock(self):
        try:
            set_colab("http://127.0.0.1:8799", "mock-secret")
            if os.path.exists(MOCK_FILE):
                os.remove(MOCK_FILE)
            r = requests.post(f"{BASE_URL}/api/projects/proj-voxpocket-001/regenerate-segment/0", headers=H, timeout=290)
            print("STATUS", r.status_code, r.headers.get("content-type"), r.text[:200] if r.status_code != 200 else "")
            assert r.status_code == 200
            assert "audio/mpeg" in r.headers.get("content-type", "")
            assert os.path.exists(MOCK_FILE)
            d = json.load(open(MOCK_FILE))
            print("MOCK", {k: (v if not isinstance(v, str) or len(v) < 80 else v[:80]) for k, v in d.items()})
            for k in ["text", "style", "prompt_text", "cfg_value", "steps", "reference"]:
                assert k in d["fields"], k
            assert d.get("has_reference") is True
            assert d.get("secret") == "mock-secret"

            r2 = requests.post(f"{BASE_URL}/api/voxcpm-preview", headers=H, json={
                "text": "សួស្តី", "model": "voxpocket",
                "control_instruction": "A young woman, clear voice", "cfg_value": 2.0}, timeout=290)
            print("PREVIEW", r2.status_code, r2.headers.get("content-type"))
            assert r2.status_code == 200
            assert "audio/wav" in r2.headers.get("content-type", "")
            assert r2.content[:4] == b"RIFF"
        finally:
            set_colab("", "")


# Public notebook sanitized
def test_notebook_sanitized():
    r = requests.get(f"{BASE_URL}/voxidub_gpu.ipynb", timeout=30)
    assert r.status_code == 200
    nb = json.loads(r.text)
    assert "cells" in nb
    assert not re.search(r"hf_[A-Za-z0-9]{20,}", r.text)
    src = "".join(nb["cells"][1]["source"]) if isinstance(nb["cells"][1]["source"], list) else nb["cells"][1]["source"]
    print(src[:500])
    assert 'HF_TOKEN = ""' in src
