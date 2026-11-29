"""
Idempotent seed for VoxPocket (Khmer clone) tests.

Creates a project for the translate test user (token test_session_translate_001)
with 2 translated Khmer lines and 2 actors that use the VoxCPM clone provider:
  SPEAKER_00 -> voxcpm_model=voxpocket WITH a reference clip (clone)
  SPEAKER_01 -> voxcpm_model=voxpocket WITHOUT a reference clip (voice design)

The reference clip is generated with free Edge TTS (Khmer male voice).

Run:  cd /app/backend && python /app/scripts/seed_voxpocket_test.py
Then: POST /api/projects/proj-voxpocket-001/regenerate-segment/0   (clone)
      POST /api/projects/proj-voxpocket-001/regenerate-segment/1   (design)
"""
import os
import subprocess
from datetime import datetime, timezone, timedelta
from pathlib import Path
from dotenv import load_dotenv
import pymongo

load_dotenv(Path("/app/backend/.env"))
client = pymongo.MongoClient(os.environ["MONGO_URL"])
db = client[os.environ["DB_NAME"]]

UID = "user_translate_test"
TOKEN = "test_session_translate_001"
PID = "proj-voxpocket-001"
now = datetime.now(timezone.utc).isoformat()
exp = (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()

ref_dir = Path("/app/uploads/voxidub/test_refs")
ref_dir.mkdir(parents=True, exist_ok=True)
ref = ref_dir / "voxpocket_ref_km.mp3"
if not ref.exists():
    subprocess.run(["/root/.venv/bin/edge-tts", "--voice", "km-KH-PisethNeural", "--text",
                    "ថ្ងៃនេះអាកាសធាតុល្អណាស់ ខ្ញុំចង់ទៅលេងសមុទ្រជាមួយគ្រួសាររបស់ខ្ញុំ នៅចុងសប្តាហ៍នេះ។",
                    "--write-media", str(ref)], check=True)

user = db.users.find_one({"session_token": TOKEN}) or {}
sess = db.user_sessions.find_one({"session_token": TOKEN})
if sess:
    UID = sess["user_id"]
else:
    db.users.update_one({"user_id": UID}, {"$set": {"user_id": UID, "email": "translate@test.com",
                                                  "name": "translate", "picture": "", "created_at": now}}, upsert=True)
    db.user_sessions.update_one({"session_token": TOKEN}, {"$set": {
        "user_id": UID, "session_token": TOKEN, "expires_at": exp, "created_at": now}}, upsert=True)

segments = [
    {"id": 0, "start": 0.0, "end": 3.5, "text": "Hello everyone, thank you for coming.",
     "translated": "សួស្តីបងប្អូនទាំងអស់គ្នា អរគុណដែលបានមក។", "speaker": "SPEAKER_00", "gender": "male", "speed": "1.0"},
    {"id": 1, "start": 4.0, "end": 7.5, "text": "Today the weather is really nice.",
     "translated": "ថ្ងៃនេះអាកាសធាតុល្អណាស់។", "speaker": "SPEAKER_01", "gender": "female", "speed": "1.0"},
]
actors = [
    {"id": "SPEAKER_00", "speaker": "SPEAKER_00", "name": "Hero", "gender": "male", "age_category": "adult",
     "tts_provider": "voxcpm", "voxcpm_model": "voxpocket", "voxcpm_cfg": 2.0, "voxcpm_instruction": "",
     "voxcpm_reference_audio": str(ref.relative_to("/app/uploads")), "voxcpm_voice_name": "Test ref"},
    {"id": "SPEAKER_01", "speaker": "SPEAKER_01", "name": "Heroine", "gender": "female", "age_category": "young",
     "tts_provider": "voxcpm", "voxcpm_model": "voxpocket", "voxcpm_cfg": 2.0,
     "voxcpm_instruction": "A young woman, clear and bright voice, cheerful tone", "voxcpm_reference_audio": None},
]
db.projects.update_one({"project_id": PID}, {"$set": {
    "project_id": PID, "user_id": UID, "title": "VoxPocket Test", "file_type": "text",
    "status": "translated", "source_language": "en", "target_language": "km",
    "segments": segments, "actors": actors, "created_at": now, "updated_at": now}}, upsert=True)

print("Seeded VoxPocket test:")
print("  Bearer token : " + TOKEN)
print("  Project      : " + PID + "  (seg 0 = clone w/ reference, seg 1 = voice design)")
print("  Reference    : " + str(ref))

# ── UI fixtures for the email/password tester (voxpocket@test.com) ──────────────
# Two projects: Khmer target (new clone voices should start on VoxPocket) and
# English target (should start on VoxCPM2). Each has one Edge actor (never a clone)
# and one existing VoxCPM2 clone actor (must keep VoxCPM2).
ui_user = db.users.find_one({"email": "voxpocket@test.com"})
if ui_user:
    UI_UID = ui_user["user_id"]
    db.users.update_one({"user_id": UI_UID}, {"$set": {"colab_gpu_url": "http://127.0.0.1:8799",
                                                        "colab_gpu_secret": "mock-secret"}})
    for pid, lang, title in (("proj-vp-ui-km", "km", "VoxPocket UI - Khmer"),
                             ("proj-vp-ui-en", "en", "VoxPocket UI - English")):
        segs = [
            {"id": 0, "start": 0.0, "end": 3.0, "text": "你好，欢迎大家。", "speaker": "SPEAKER_00", "gender": "male",
             "translated": "សួស្តី សូមស្វាគមន៍។" if lang == "km" else "Hello, welcome everyone.", "speed": "1.0"},
            {"id": 1, "start": 3.5, "end": 6.5, "text": "今天天气很好。", "speaker": "SPEAKER_01", "gender": "female",
             "translated": "ថ្ងៃនេះអាកាសធាតុល្អ។" if lang == "km" else "The weather is nice today.", "speed": "1.0"},
        ]
        acts = [
            {"id": "SPEAKER_00", "label": "Male", "gender": "male", "voice": "dara", "tts_provider": "edge",
             "line_count": 1, "total_speaking_time": 3.0},
            {"id": "SPEAKER_01", "label": "Female", "gender": "female", "voice": "sophea", "tts_provider": "voxcpm",
             "voxcpm_model": "voxcpm2", "voxcpm_instruction": "A young woman, soft voice", "voxcpm_cfg": 2.0,
             "voxcpm_reference_audio": None, "line_count": 1, "total_speaking_time": 3.0},
        ]
        db.projects.update_one({"project_id": pid}, {"$set": {
            "project_id": pid, "user_id": UI_UID, "title": title, "file_type": "text",
            "status": "translated", "source_language": "zh", "target_language": lang,
            "segments": segs, "actors": acts, "created_at": now, "updated_at": now}}, upsert=True)
    print("  UI projects  : proj-vp-ui-km (Khmer), proj-vp-ui-en (English) for voxpocket@test.com")
else:
    print("  (register voxpocket@test.com first to also seed the UI projects)")
