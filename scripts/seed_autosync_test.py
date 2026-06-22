"""Seed a test user, session, and a project with translated segments so the
auto-sync-timing endpoint can be tested deterministically."""
import asyncio, os, uuid
from datetime import datetime, timezone, timedelta
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
from pathlib import Path

load_dotenv(Path('/app/backend/.env'))
client = AsyncIOMotorClient(os.environ['MONGO_URL'])
db = client[os.environ['DB_NAME']]

USER_ID = "testuser-autosync"
SESSION_TOKEN = "test_session_autosync_001"
PROJECT_ID = "proj-autosync-001"

async def main():
    now = datetime.now(timezone.utc).isoformat()
    await db.users.delete_many({"user_id": USER_ID})
    await db.user_sessions.delete_many({"user_id": USER_ID})
    await db.projects.delete_many({"project_id": PROJECT_ID})

    await db.users.insert_one({
        "user_id": USER_ID,
        "email": "autosync.tester@example.com",
        "name": "AutoSync Tester",
        "picture": "https://via.placeholder.com/150",
        "created_at": now,
    })
    await db.user_sessions.insert_one({
        "user_id": USER_ID,
        "session_token": SESSION_TOKEN,
        "expires_at": (datetime.now(timezone.utc) + timedelta(days=7)).isoformat(),
        "created_at": now,
    })

    # Segments (Khmer target). seg1 has a LONG translation in a short 2s slot ->
    # should be sped up (>1.0). seg0/seg2 short -> ~1.0.
    segments = [
        {"start": 0.0, "end": 2.0, "text": "Hello",
         "translated": "សួស្តី", "speaker": "spk1", "gender": "female", "speed": 1.0},
        {"start": 2.0, "end": 4.0, "text": "I want to tell you a long story",
         "translated": "ខ្ញុំចង់ប្រាប់អ្នកអំពីរឿងដ៏អស្ចារ្យមួយដែលបានកើតឡើងនៅទីក្រុងភ្នំពេញកាលពីសប្តាហ៍មុននៅពេលដែលយើងទាំងអស់គ្នាបានជួបជុំគ្នាដើម្បីអបអរសាទរ",
         "speaker": "spk1", "gender": "female", "speed": 1.0},
        {"start": 4.0, "end": 10.0, "text": "Thank you",
         "translated": "អរគុណច្រើន", "speaker": "spk1", "gender": "female", "speed": 1.0},
    ]
    await db.projects.insert_one({
        "project_id": PROJECT_ID,
        "user_id": USER_ID,
        "title": "AutoSync Test Project",
        "target_language": "km",
        "status": "ready",
        "segments": segments,
        "actors": [{"id": "spk1", "gender": "female", "tts_provider": "edge"}],
        "duration_ms": 10000,
        "created_at": now,
        "updated_at": now,
    })
    print("Seeded.")
    print("SESSION_TOKEN:", SESSION_TOKEN)
    print("PROJECT_ID:", PROJECT_ID)
    print("segments:", len(segments))

asyncio.run(main())
