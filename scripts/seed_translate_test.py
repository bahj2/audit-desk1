"""
Idempotent seed for the TRANSLATION bug-fix verification (Chinese -> Khmer).

Creates a user + bearer token and a project that already has Chinese 'transcribed'
segments (no media needed), so the testing agent can call
POST /api/projects/proj-translate-001/translate-segments?target_language=km
and confirm each segment gets a non-empty Khmer 'translated' value.

Run:  python /app/scripts/seed_translate_test.py
Token: test_session_translate_001   Project: proj-translate-001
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

UID = "user_translate_test"
TOKEN = "test_session_translate_001"
PID = "proj-translate-001"

db.users.update_one({"user_id": UID}, {"$set": {
    "user_id": UID, "email": "translate@test.com", "name": "translate",
    "picture": "", "created_at": now}}, upsert=True)
db.user_sessions.update_one({"session_token": TOKEN}, {"$set": {
    "user_id": UID, "session_token": TOKEN, "expires_at": exp, "created_at": now}}, upsert=True)

# Chinese segments (same kind of text the user had), translation field empty.
chinese = [
    "董事长，客户已经到饭庄了",
    "陈总，这位就是我们飞腾集团的董事长",
    "余总，余总能亲自前来，实在是我们的荣幸",
]
segments = [{
    "start": i * 5.0, "end": i * 5.0 + 4.0, "original": t,
    "translated": "", "speaker": "Female" if i % 2 == 0 else "Male", "speed": 1.0,
} for i, t in enumerate(chinese)]

db.projects.update_one({"project_id": PID}, {"$set": {
    "project_id": PID, "user_id": UID, "title": "Translate Test",
    "file_type": "video", "status": "transcribed", "detected_language": "zh",
    "segments": segments, "actors": [], "created_at": now, "updated_at": now,
}}, upsert=True)

print("Seeded translation test:")
print("  Bearer token : test_session_translate_001")
print("  Project      : proj-translate-001  (3 Chinese segments, status=transcribed)")
print("  Endpoint     : POST /api/projects/proj-translate-001/translate-segments?target_language=km")
