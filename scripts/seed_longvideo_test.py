"""Seed a test user, session, and an EMPTY project so the file-upload
duration-limit (now 60 minutes) can be tested deterministically.

Usage: python /app/scripts/seed_longvideo_test.py
"""
import asyncio, os
from datetime import datetime, timezone, timedelta
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
from pathlib import Path

load_dotenv(Path('/app/backend/.env'))
client = AsyncIOMotorClient(os.environ['MONGO_URL'])
db = client[os.environ['DB_NAME']]

USER_ID = "testuser-longvideo"
SESSION_TOKEN = "test_session_longvideo_001"
PROJECT_ID = "proj-longvideo-001"

async def main():
    now = datetime.now(timezone.utc).isoformat()
    await db.users.delete_many({"user_id": USER_ID})
    await db.user_sessions.delete_many({"user_id": USER_ID})
    await db.projects.delete_many({"project_id": PROJECT_ID})

    await db.users.insert_one({
        "user_id": USER_ID,
        "email": "longvideo.tester@example.com",
        "name": "LongVideo Tester",
        "picture": "",
        "auth_provider": "email",
        "created_at": now,
    })
    await db.user_sessions.insert_one({
        "user_id": USER_ID,
        "session_token": SESSION_TOKEN,
        "expires_at": (datetime.now(timezone.utc) + timedelta(days=7)).isoformat(),
        "created_at": now,
    })
    await db.projects.insert_one({
        "project_id": PROJECT_ID,
        "user_id": USER_ID,
        "title": "LongVideo Upload Test Project",
        "file_type": "text",
        "original_file_path": None,
        "original_filename": None,
        "segments": [],
        "actors": [],
        "status": "created",
        "created_at": now,
        "updated_at": now,
    })
    print("Seeded.")
    print("SESSION_TOKEN:", SESSION_TOKEN)
    print("PROJECT_ID:", PROJECT_ID)

asyncio.run(main())
