"""
Idempotent: make an ISOLATED copy of a real project for overlap-fix testing.

Copies project SRC_PID (default proj_7ea157c0c2c1 — the user's "Project 1",
55 lines, Khmer, VoxPocket clones that talk over each other at ~2:17) to
proj-overlap-copy owned by the UI tester voxpocket@test.com. Every media file
(source video, per-line clips, actor reference clips) is COPIED to a new folder,
so testing (speed-ups, re-voicing, deleting the copy) can never touch the
user's own project or files. The user's project is only read.

Run:  cd /app/backend && /root/.venv/bin/python /app/scripts/seed_overlap_copy.py [SRC_PID]
"""
import copy
import os
import shutil
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

import pymongo
from dotenv import load_dotenv

load_dotenv(Path("/app/backend/.env"))
db = pymongo.MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
ROOT = Path("/app/uploads")

SRC_PID = sys.argv[1] if len(sys.argv) > 1 else "proj_7ea157c0c2c1"
DST_PID = "proj-overlap-copy"
DST_DIR = ROOT / "voxidub" / "test_copies" / DST_PID

src = db.projects.find_one({"project_id": SRC_PID})
if not src:
    sys.exit(f"source project {SRC_PID} not found")
ui = db.users.find_one({"email": "voxpocket@test.com"})
if not ui:
    sys.exit("register voxpocket@test.com first (see /app/memory/test_credentials.md)")

# fresh start (only the copy's own folder; the DB document is replaced below, never deleted)
if DST_DIR.exists():
    shutil.rmtree(DST_DIR)
DST_DIR.mkdir(parents=True, exist_ok=True)


def clone_file(rel):
    """Copy uploads/<rel> into the copy's folder; return the new relative path (or None)."""
    if not rel:
        return None
    f = Path(rel) if os.path.isabs(rel) else ROOT / rel
    if not f.exists():
        return None
    dst = DST_DIR / f"{uuid.uuid4().hex[:8]}_{f.name}"
    shutil.copy2(f, dst)
    return str(dst.relative_to(ROOT))


p = copy.deepcopy(src)
p.pop("_id", None)
p["project_id"] = DST_PID
p["user_id"] = ui["user_id"]
p["title"] = "Overlap test copy (of Project 1)"
p["share_token"] = None
p["original_file_path"] = clone_file(src.get("original_file_path"))
p["dubbed_audio_path"] = None
p["dubbed_video_path"] = None
p["status"] = "translated"
p["audio_mix_dirty"] = True
for s in p.get("segments", []):
    s["audio_path"] = clone_file(s.get("audio_path"))
    if s.get("custom_audio"):
        s["custom_audio"] = clone_file(s["custom_audio"])
    ov = s.get("voice_override")
    if isinstance(ov, dict) and ov.get("voxcpm_reference_audio"):
        ov["voxcpm_reference_audio"] = clone_file(ov["voxcpm_reference_audio"])
for a in p.get("actors", []):
    for k in ("voxcpm_reference_audio", "custom_voice"):
        if a.get(k):
            a[k] = clone_file(a[k])
now = datetime.now(timezone.utc).isoformat()
p["created_at"] = now
p["updated_at"] = now
db.projects.replace_one({"project_id": DST_PID}, p, upsert=True)

segs = p["segments"]
ordered = sorted(segs, key=lambda s: s["start"])
overl = sum(1 for a, b in zip(ordered, ordered[1:]) if b["start"] < a["end"] - 0.01)
print(f"Copied {SRC_PID} -> {DST_PID} for voxpocket@test.com: {len(segs)} lines, "
      f"{sum(1 for s in segs if s.get('audio_path'))} with saved clips, {overl} lines overlapping the next one")
print(f"Files in {DST_DIR}")
