# Voice Library (shared VoxCPM2 clone voices) API tests: list, upload, from-actor, audio, soft delete
import os
import pytest
import requests
from pymongo import MongoClient

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api/voice-library"
OWNER = {"Authorization": "Bearer test_session_translate_001"}
OTHER = {"Authorization": "Bearer test_session_lib_other"}
MEDIA = "/usr/lib/code-server/lib/vscode/out/vs/workbench/contrib/agentsVoice/browser/media"
MALE = f"{MEDIA}/daniel_neutral.mp3"
FEMALE = f"{MEDIA}/it_eva_neutral.mp3"
PROJECT = "proj_c36338535af8"

CREATED = []


def _env(key):
    for line in open("/app/backend/.env"):
        if line.startswith(key + "="):
            return line.split("=", 1)[1].strip().strip('"')


mdb = MongoClient(_env("MONGO_URL"))[_env("DB_NAME")]


def _upload(path, headers=OWNER, **form):
    data = {"name": "TEST_voice", "gender": "auto", "category": "hero", "source": "TEST_src",
            "start": "0", "end": "0", "clean_music": "false", "consent": "true"}
    data.update({k: str(v) for k, v in form.items()})
    with open(path, "rb") as f:
        return requests.post(API, headers=headers, data=data,
                             files={"file": (os.path.basename(path), f, "audio/mpeg")}, timeout=180)


@pytest.fixture(scope="module", autouse=True)
def cleanup():
    yield
    for vid in CREATED:
        requests.delete(f"{API}/{vid}", headers=OWNER, timeout=30)


# --- list ---
def test_list_requires_auth():
    assert requests.get(API, timeout=30).status_code == 401


def test_list_shape():
    r = requests.get(API, headers=OWNER, timeout=30)
    assert r.status_code == 200
    d = r.json()
    assert "hero" in d["categories"] and isinstance(d["voices"], list)
    for v in d["voices"]:
        for k in ("voice_id", "name", "gender", "category", "source", "duration", "owner_name", "audio_path", "is_owner"):
            assert k in v
        assert "_id" not in v and "owner_user_id" not in v


# --- upload validation ---
def test_upload_no_consent():
    r = _upload(MALE, consent="false")
    assert r.status_code == 400 and "permission" in r.json()["detail"]


def test_upload_empty_name():
    r = _upload(MALE, name="   ")
    assert r.status_code == 400


def test_upload_too_short():
    r = _upload(MALE, start=0, end=1.5)
    assert r.status_code == 400 and "3 seconds" in r.json()["detail"]


def test_upload_bad_file(tmp_path):
    p = tmp_path / "x.txt"
    p.write_text("not audio" * 100)
    r = _upload(str(p))
    assert r.status_code == 400


# --- upload success + gender detection ---
def test_upload_male_autogender():
    r = _upload(MALE, name="TEST_male")
    assert r.status_code == 200, r.text
    v = r.json()
    CREATED.append(v["voice_id"])
    assert v["gender"] == "male" and v["is_owner"] is True and v["category"] == "hero"
    assert 3 <= v["duration"] <= 20
    lst = requests.get(API, headers=OTHER, timeout=30).json()["voices"]
    mine = [x for x in lst if x["voice_id"] == v["voice_id"]]
    assert mine and mine[0]["is_owner"] is False  # shared with other users


def test_upload_female_autogender_bad_category():
    r = _upload(FEMALE, name="TEST_female", category="nonsense")
    assert r.status_code == 200, r.text
    v = r.json()
    CREATED.append(v["voice_id"])
    assert v["gender"] == "female" and v["category"] == "other"


def test_upload_duration_capped():
    r = _upload(FEMALE, name="TEST_cap", start=0, end=60)
    assert r.status_code == 200, r.text
    v = r.json()
    CREATED.append(v["voice_id"])
    assert v["duration"] <= 20.0


def test_upload_clean_music_true():
    r = _upload(MALE, name="TEST_clean", clean_music="true", start=1, end=8)
    assert r.status_code == 200, r.text
    v = r.json()
    CREATED.append(v["voice_id"])
    assert 5.5 <= v["duration"] <= 7.5


# --- audio ---
def test_audio_endpoint():
    vid = CREATED[0]
    r = requests.get(f"{API}/{vid}/audio", headers=OWNER, timeout=30)
    assert r.status_code == 200 and r.headers["content-type"].startswith("audio/wav")
    assert r.content[:4] == b"RIFF"
    assert requests.get(f"{API}/{vid}/audio", timeout=30).status_code == 401
    assert requests.get(f"{API}/vl_nope/audio", headers=OWNER, timeout=30).status_code == 404


# --- from actor ---
def test_from_actor_validation():
    body = {"project_id": PROJECT, "actor_id": "SPEAKER_00", "name": "TEST_actor", "consent": False}
    assert requests.post(f"{API}/from-actor", headers=OWNER, json=body, timeout=60).status_code == 400
    body["consent"] = True
    assert requests.post(f"{API}/from-actor", headers=OTHER, json=body, timeout=60).status_code == 404
    body["actor_id"] = "SPEAKER_99"
    assert requests.post(f"{API}/from-actor", headers=OWNER, json=body, timeout=60).status_code == 404


def test_from_actor_success_keeps_existing_ref():
    before = mdb.projects.find_one({"project_id": PROJECT}, {"_id": 0, "actors": 1})["actors"]
    ref_before = {a["id"]: a.get("voxcpm_reference_audio") for a in before}
    for aid, g in (("SPEAKER_00", "male"), ("SPEAKER_01", "female")):
        r = requests.post(f"{API}/from-actor", headers=OWNER, timeout=120,
                          json={"project_id": PROJECT, "actor_id": aid, "name": f"TEST_{aid}",
                                "category": "narrator", "source": "TEST", "consent": True})
        assert r.status_code == 200, r.text
        v = r.json()
        CREATED.append(v["voice_id"])
        assert v["gender"] == g and v["category"] == "narrator" and v["duration"] >= 3
    after = mdb.projects.find_one({"project_id": PROJECT}, {"_id": 0, "actors": 1})["actors"]
    ref_after = {a["id"]: a.get("voxcpm_reference_audio") for a in after}
    # actor that already had a reference must keep it
    assert ref_after["SPEAKER_01"] == ref_before["SPEAKER_01"]
    print("SPEAKER_00 ref before/after:", ref_before["SPEAKER_00"], ref_after["SPEAKER_00"])


# --- soft delete ---
def test_delete_non_owner_and_soft_delete():
    r = _upload(MALE, name="TEST_del")
    assert r.status_code == 200
    vid = r.json()["voice_id"]
    assert requests.delete(f"{API}/{vid}", headers=OTHER, timeout=30).status_code == 403
    r = requests.delete(f"{API}/{vid}", headers=OWNER, timeout=30)
    assert r.status_code == 200
    doc = mdb.voice_library.find_one({"voice_id": vid})
    assert doc["deleted"] is True
    assert os.path.exists(os.path.join("/app/uploads", doc["audio_path"]))
    ids = [v["voice_id"] for v in requests.get(API, headers=OWNER, timeout=30).json()["voices"]]
    assert vid not in ids
    assert requests.delete(f"{API}/{vid}", headers=OWNER, timeout=30).status_code == 404
    # audio still served (projects using it keep working)
    assert requests.get(f"{API}/{vid}/audio", headers=OWNER, timeout=30).status_code == 200
