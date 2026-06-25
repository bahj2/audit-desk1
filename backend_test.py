"""
Backend test for Auto-Sync Timing endpoint
Tests POST /api/projects/{project_id}/auto-sync-timing
"""
import requests
import json
import time
from pymongo import MongoClient
import os
from dotenv import load_dotenv
from pathlib import Path

# Load environment
load_dotenv(Path('/app/backend/.env'))
load_dotenv(Path('/app/frontend/.env'))

# Configuration
BACKEND_URL = os.getenv('REACT_APP_BACKEND_URL', 'https://project-review-138.preview.emergentagent.com')
API_BASE = f"{BACKEND_URL}/api"
AUTH_TOKEN = "test_session_autosync_001"
TEST_PROJECT_ID = "proj-autosync-001"
TEST_USER_ID = "testuser-autosync"

# MongoDB connection for direct verification
MONGO_URL = os.environ['MONGO_URL']
DB_NAME = os.environ['DB_NAME']

print(f"Testing endpoint: {API_BASE}/projects/{{project_id}}/auto-sync-timing")
print(f"Auth token: {AUTH_TOKEN}")
print(f"Test project: {TEST_PROJECT_ID}")
print("=" * 80)

def get_auth_headers(token=None):
    """Return auth headers"""
    if token:
        return {"Authorization": f"Bearer {token}"}
    return {}

def verify_project_in_db(project_id):
    """Verify project state directly in MongoDB"""
    client = MongoClient(MONGO_URL)
    db = client[DB_NAME]
    project = db.projects.find_one({"project_id": project_id})
    client.close()
    return project

def test_case_1_no_auth():
    """Test Case 1: No auth header -> HTTP 401"""
    print("\n[TEST 1] No auth header -> expect 401")
    url = f"{API_BASE}/projects/{TEST_PROJECT_ID}/auto-sync-timing"
    response = requests.post(url, json={}, timeout=90)
    
    print(f"  Status: {response.status_code}")
    if response.status_code == 401:
        print("  ✅ PASS: Got 401 as expected")
        return True
    else:
        print(f"  ❌ FAIL: Expected 401, got {response.status_code}")
        print(f"  Response: {response.text[:200]}")
        return False

def test_case_2_unknown_project():
    """Test Case 2: Unknown/foreign project id -> HTTP 404"""
    print("\n[TEST 2] Unknown project id with valid auth -> expect 404")
    url = f"{API_BASE}/projects/proj-does-not-exist/auto-sync-timing"
    headers = get_auth_headers(AUTH_TOKEN)
    response = requests.post(url, json={}, headers=headers, timeout=90)
    
    print(f"  Status: {response.status_code}")
    if response.status_code == 404:
        print("  ✅ PASS: Got 404 as expected")
        return True
    else:
        print(f"  ❌ FAIL: Expected 404, got {response.status_code}")
        print(f"  Response: {response.text[:200]}")
        return False

def test_case_3_default_body():
    """Test Case 3: Default body {} -> status ok, segments adjusted correctly"""
    print("\n[TEST 3] Default body {} with valid auth -> expect 200 with correct speed adjustments")
    url = f"{API_BASE}/projects/{TEST_PROJECT_ID}/auto-sync-timing"
    headers = get_auth_headers(AUTH_TOKEN)
    
    print("  Calling endpoint (may take 10-40s due to Edge TTS network calls)...")
    start_time = time.time()
    response = requests.post(url, json={}, headers=headers, timeout=90)
    elapsed = time.time() - start_time
    
    print(f"  Status: {response.status_code} (took {elapsed:.1f}s)")
    
    if response.status_code != 200:
        print(f"  ❌ FAIL: Expected 200, got {response.status_code}")
        print(f"  Response: {response.text[:500]}")
        return False
    
    data = response.json()
    print(f"  Response keys: {list(data.keys())}")
    
    # Verify response structure
    required_keys = ["status", "total_segments", "adjusted", "sped_up", "segments", "details"]
    missing_keys = [k for k in required_keys if k not in data]
    if missing_keys:
        print(f"  ❌ FAIL: Missing keys in response: {missing_keys}")
        return False
    
    # Verify values
    if data["status"] != "ok":
        print(f"  ❌ FAIL: status should be 'ok', got '{data['status']}'")
        return False
    
    if data["total_segments"] != 3:
        print(f"  ❌ FAIL: total_segments should be 3, got {data['total_segments']}")
        return False
    
    # Check details array
    details = data["details"]
    if len(details) != 3:
        print(f"  ❌ FAIL: details should have 3 entries, got {len(details)}")
        return False
    
    # Verify each detail has required fields
    for detail in details:
        required_detail_keys = ["index", "natural_ms", "available_ms", "speed"]
        missing = [k for k in required_detail_keys if k not in detail]
        if missing:
            print(f"  ❌ FAIL: detail entry missing keys: {missing}")
            return False
    
    # Check segment speeds
    segments = data["segments"]
    seg0_speed = segments[0].get("speed", 0)
    seg1_speed = segments[1].get("speed", 0)
    seg2_speed = segments[2].get("speed", 0)
    
    print(f"  Segment speeds: seg0={seg0_speed}, seg1={seg1_speed}, seg2={seg2_speed}")
    
    # Segment 1 should be clamped to 1.8 (long text in short slot)
    if seg1_speed != 1.8:
        print(f"  ❌ FAIL: seg1 speed should be 1.8 (clamped), got {seg1_speed}")
        return False
    
    # Segments 0 and 2 should be 1.0 (short text)
    if seg0_speed != 1.0:
        print(f"  ❌ FAIL: seg0 speed should be 1.0, got {seg0_speed}")
        return False
    
    if seg2_speed != 1.0:
        print(f"  ❌ FAIL: seg2 speed should be 1.0, got {seg2_speed}")
        return False
    
    # Check sped_up count (at least seg1 should be sped up)
    if data["sped_up"] < 1:
        print(f"  ❌ FAIL: sped_up should be >= 1, got {data['sped_up']}")
        return False
    
    print("  ✅ PASS: All checks passed")
    print(f"    - status: ok")
    print(f"    - total_segments: 3")
    print(f"    - seg0 speed: {seg0_speed} (expected 1.0)")
    print(f"    - seg1 speed: {seg1_speed} (expected 1.8, clamped)")
    print(f"    - seg2 speed: {seg2_speed} (expected 1.0)")
    print(f"    - sped_up: {data['sped_up']}")
    return True

def test_case_4_custom_max_speed():
    """Test Case 4: Custom body {"max_speed": 2.5} -> seg1 speed should be 2.5"""
    print("\n[TEST 4] Custom body {max_speed: 2.5} -> expect seg1 speed = 2.5")
    url = f"{API_BASE}/projects/{TEST_PROJECT_ID}/auto-sync-timing"
    headers = get_auth_headers(AUTH_TOKEN)
    
    print("  Calling endpoint with max_speed=2.5...")
    start_time = time.time()
    response = requests.post(url, json={"max_speed": 2.5}, headers=headers, timeout=90)
    elapsed = time.time() - start_time
    
    print(f"  Status: {response.status_code} (took {elapsed:.1f}s)")
    
    if response.status_code != 200:
        print(f"  ❌ FAIL: Expected 200, got {response.status_code}")
        print(f"  Response: {response.text[:500]}")
        return False
    
    data = response.json()
    segments = data["segments"]
    seg1_speed = segments[1].get("speed", 0)
    
    print(f"  Segment 1 speed: {seg1_speed}")
    
    # With max_speed=2.5, seg1 should now be 2.5 (not clamped at 1.8)
    if seg1_speed != 2.5:
        print(f"  ❌ FAIL: seg1 speed should be 2.5, got {seg1_speed}")
        return False
    
    print("  ✅ PASS: seg1 speed correctly set to 2.5")
    return True

def test_case_5_persistence():
    """Test Case 5: Verify persistence - segments[].speed updated and audio_mix_dirty=true"""
    print("\n[TEST 5] Verify persistence in database")
    
    # First, call the endpoint to ensure data is fresh
    url = f"{API_BASE}/projects/{TEST_PROJECT_ID}/auto-sync-timing"
    headers = get_auth_headers(AUTH_TOKEN)
    
    print("  Calling endpoint to update project...")
    response = requests.post(url, json={}, headers=headers, timeout=90)
    
    if response.status_code != 200:
        print(f"  ❌ FAIL: Endpoint call failed with {response.status_code}")
        return False
    
    # Now verify via GET API
    print("  Fetching project via GET API...")
    get_url = f"{API_BASE}/projects/{TEST_PROJECT_ID}"
    get_response = requests.get(get_url, headers=headers, timeout=30)
    
    if get_response.status_code != 200:
        print(f"  ❌ FAIL: GET request failed with {get_response.status_code}")
        return False
    
    project_data = get_response.json()
    segments = project_data.get("segments", [])
    audio_mix_dirty = project_data.get("audio_mix_dirty", False)
    
    print(f"  audio_mix_dirty: {audio_mix_dirty}")
    print(f"  segments count: {len(segments)}")
    
    if not audio_mix_dirty:
        print(f"  ❌ FAIL: audio_mix_dirty should be true, got {audio_mix_dirty}")
        return False
    
    # Verify segment speeds are persisted
    if len(segments) != 3:
        print(f"  ❌ FAIL: Expected 3 segments, got {len(segments)}")
        return False
    
    seg0_speed = segments[0].get("speed", 0)
    seg1_speed = segments[1].get("speed", 0)
    seg2_speed = segments[2].get("speed", 0)
    
    print(f"  Persisted speeds: seg0={seg0_speed}, seg1={seg1_speed}, seg2={seg2_speed}")
    
    if seg1_speed != 1.8:
        print(f"  ❌ FAIL: seg1 speed should be persisted as 1.8, got {seg1_speed}")
        return False
    
    # Also verify directly in MongoDB
    print("  Verifying directly in MongoDB...")
    db_project = verify_project_in_db(TEST_PROJECT_ID)
    
    if not db_project:
        print(f"  ❌ FAIL: Project not found in database")
        return False
    
    db_audio_mix_dirty = db_project.get("audio_mix_dirty", False)
    db_segments = db_project.get("segments", [])
    
    if not db_audio_mix_dirty:
        print(f"  ❌ FAIL: audio_mix_dirty not set in DB")
        return False
    
    if len(db_segments) != 3:
        print(f"  ❌ FAIL: DB segments count mismatch")
        return False
    
    print("  ✅ PASS: Persistence verified")
    print(f"    - audio_mix_dirty: true (API and DB)")
    print(f"    - segments[].speed updated correctly")
    return True

def test_case_6_empty_segments():
    """Test Case 6: Project with empty segments -> HTTP 400"""
    print("\n[TEST 6] Project with empty segments -> expect 400")
    
    # Create a temporary project with empty segments
    temp_project_id = f"proj-empty-{int(time.time())}"
    
    print(f"  Creating temp project {temp_project_id} with empty segments...")
    client = MongoClient(MONGO_URL)
    db = client[DB_NAME]
    
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc).isoformat()
    
    db.projects.insert_one({
        "project_id": temp_project_id,
        "user_id": TEST_USER_ID,
        "title": "Empty Segments Test",
        "target_language": "km",
        "status": "ready",
        "segments": [],  # Empty segments
        "actors": [],
        "created_at": now,
        "updated_at": now,
    })
    
    # Test the endpoint
    url = f"{API_BASE}/projects/{temp_project_id}/auto-sync-timing"
    headers = get_auth_headers(AUTH_TOKEN)
    response = requests.post(url, json={}, headers=headers, timeout=90)
    
    print(f"  Status: {response.status_code}")
    
    # Clean up
    db.projects.delete_one({"project_id": temp_project_id})
    client.close()
    
    if response.status_code == 400:
        print("  ✅ PASS: Got 400 as expected for empty segments")
        return True
    else:
        print(f"  ❌ FAIL: Expected 400, got {response.status_code}")
        print(f"  Response: {response.text[:200]}")
        return False

def run_all_tests():
    """Run all test cases"""
    print("\n" + "=" * 80)
    print("TESTING: POST /api/projects/{project_id}/auto-sync-timing")
    print("=" * 80)
    
    results = {}
    
    # Run all tests
    results["Test 1: No auth (401)"] = test_case_1_no_auth()
    results["Test 2: Unknown project (404)"] = test_case_2_unknown_project()
    results["Test 3: Default body (200, correct speeds)"] = test_case_3_default_body()
    results["Test 4: Custom max_speed (2.5)"] = test_case_4_custom_max_speed()
    results["Test 5: Persistence verification"] = test_case_5_persistence()
    results["Test 6: Empty segments (400)"] = test_case_6_empty_segments()
    
    # Summary
    print("\n" + "=" * 80)
    print("TEST SUMMARY")
    print("=" * 80)
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for test_name, passed_flag in results.items():
        status = "✅ PASS" if passed_flag else "❌ FAIL"
        print(f"{status}: {test_name}")
    
    print("=" * 80)
    print(f"TOTAL: {passed}/{total} tests passed")
    print("=" * 80)
    
    return passed == total

if __name__ == "__main__":
    try:
        all_passed = run_all_tests()
        exit(0 if all_passed else 1)
    except Exception as e:
        print(f"\n❌ CRITICAL ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        exit(1)
