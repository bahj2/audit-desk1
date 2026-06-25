"""
Idempotent seed for the GPU-Gate feature tests.

Creates 3 users + bearer session tokens covering the 3 gate states, plus
pre-seeded projects (so the UPLOAD gate can be tested without first passing the
CREATE gate):

  1) NO GPU configured     -> token: test_session_gpugate_noGPU   (expect 403 GPU_NOT_CONNECTED)
  2) OFFLINE GPU (bad URL)  -> token: test_session_gpugate_badGPU  (expect 403 GPU_OFFLINE)
  3) LIVE GPU (mock /health)-> token: test_session_gpugate_liveGPU (expect 200 — needs mock_gpu_server.py on :8799)

Run:  python /app/scripts/seed_gpu_gate_test.py
"""
import os
from datetime import datetime, timezone, timedelta
from pathlib import Path
from dotenv import load_dotenv
import pymongo

load_dotenv(Path("/app/backend/.env"))
client = pymongo.MongoClient(os.environ["MONGO_URL"])
db = client[os.environ["DB_NAME"]]

now = datetime.now(timezone.utc).isoformat()
exp = (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()


def upsert_user(uid, email, token, url=None, secret=None):
    base = {"user_id": uid, "email": email, "name": email.split("@")[0], "picture": "", "created_at": now}
    db.users.update_one({"user_id": uid}, {"$set": base}, upsert=True)
    if url is None:
        db.users.update_one({"user_id": uid}, {"$unset": {"colab_gpu_url": "", "colab_gpu_secret": ""}})
    else:
        db.users.update_one({"user_id": uid}, {"$set": {"colab_gpu_url": url, "colab_gpu_secret": secret or ""}})
    db.user_sessions.update_one(
        {"session_token": token},
        {"$set": {"user_id": uid, "session_token": token, "expires_at": exp, "created_at": now}},
        upsert=True,
    )


def upsert_project(pid, uid, title):
    db.projects.update_one(
        {"project_id": pid},
        {"$set": {"project_id": pid, "user_id": uid, "title": title, "file_type": "text",
                  "status": "created", "segments": [], "actors": [], "created_at": now, "updated_at": now}},
        upsert=True,
    )


# 1) No GPU
upsert_user("user_gpugate_nogpu", "gate_nogpu@test.com", "test_session_gpugate_noGPU")
upsert_project("proj-gpugate-nogpu", "user_gpugate_nogpu", "GpuGate NoGPU")

# 2) Offline GPU (unreachable URL → /health ping fails)
upsert_user("user_gpugate_bad", "gate_bad@test.com", "test_session_gpugate_badGPU",
            url="http://127.0.0.1:59999", secret="whatever")
upsert_project("proj-gpugate-bad", "user_gpugate_bad", "GpuGate BadGPU")

# 3) Live GPU (mock /health on :8799 — start mock_gpu_server.py first)
upsert_user("user_gpugate_live", "gate_live@test.com", "test_session_gpugate_liveGPU",
            url="http://127.0.0.1:8799", secret="testsecret")
upsert_project("proj-gpugate-live", "user_gpugate_live", "GpuGate LiveGPU")

print("Seeded GPU-gate test users + projects:")
print("  noGPU  -> Bearer test_session_gpugate_noGPU  (project proj-gpugate-nogpu)")
print("  badGPU -> Bearer test_session_gpugate_badGPU (project proj-gpugate-bad)")
print("  liveGPU-> Bearer test_session_gpugate_liveGPU(project proj-gpugate-live)  [needs mock on :8799]")
