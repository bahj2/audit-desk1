#!/usr/bin/env python3
"""
Backend test for Google Cloud Storage (GCS) media offload feature.
Tests the full lifecycle: upload -> GCS offload -> local serve -> cleanup -> cloud redirect.
"""
import requests
import time
import sys
import os
import subprocess

# Configuration
BASE_URL = "https://staging-env-327--5rg8y3tu.preview.emergentagent.com/api"
TOKEN_LIVE_GPU = "test_session_gpugate_liveGPU"
PROJECT_ID = "proj-gpugate-live"
TEST_FILE = "/tmp/clip3s.mp4"

def check_gcs_exists(file_path):
    """Check if a file exists in GCS bucket using the backend venv."""
    cmd = f'/root/.venv/bin/python -c "import sys;sys.path.insert(0,\'/app/backend\');from dotenv import load_dotenv;load_dotenv(\'/app/backend/.env\');import gcs_storage as g;print(g.gcs_enabled(), g.exists(\'{file_path}\'))"'
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    output = result.stdout.strip()
    print(f"  GCS check output: {output}")
    return "True True" in output

def test_1_upload():
    """Test 1: POST /api/projects/{id}/upload -> 200, capture original_file_path"""
    print("\n=== TEST 1: Upload file to project ===")
    url = f"{BASE_URL}/projects/{PROJECT_ID}/upload"
    headers = {"Authorization": f"Bearer {TOKEN_LIVE_GPU}"}
    
    with open(TEST_FILE, "rb") as f:
        files = {"file": ("clip3s.mp4", f, "video/mp4")}
        resp = requests.post(url, headers=headers, files=files, timeout=30)
    
    print(f"  Status: {resp.status_code}")
    if resp.status_code != 200:
        print(f"  ERROR: Expected 200, got {resp.status_code}")
        print(f"  Response: {resp.text}")
        return None
    
    data = resp.json()
    original_file_path = data.get("original_file_path")
    print(f"  ✅ Upload successful")
    print(f"  original_file_path: {original_file_path}")
    return original_file_path

def test_2_gcs_offload(original_file_path):
    """Test 2: Wait ~5s, confirm file exists in GCS bucket"""
    print("\n=== TEST 2: Verify GCS offload (background task) ===")
    print("  Waiting 5 seconds for background offload...")
    time.sleep(5)
    
    exists = check_gcs_exists(original_file_path)
    if exists:
        print(f"  ✅ File exists in GCS bucket")
        return True
    else:
        print(f"  ❌ File NOT found in GCS bucket")
        return False

def test_3_local_range_serve(original_file_path):
    """Test 3: GET /api/files/{path} with Range header -> 206 (local copy)"""
    print("\n=== TEST 3: Serve from local copy with Range header ===")
    url = f"{BASE_URL}/files/{original_file_path}?auth={TOKEN_LIVE_GPU}"
    headers = {"Range": "bytes=0-99"}
    
    resp = requests.get(url, headers=headers, timeout=10)
    print(f"  Status: {resp.status_code}")
    print(f"  Content-Length: {len(resp.content)} bytes")
    
    if resp.status_code == 206:
        print(f"  ✅ Partial content served from local copy (HTTP 206)")
        return True
    else:
        print(f"  ❌ Expected 206, got {resp.status_code}")
        return False

def test_4_cleanup_now(original_file_path):
    """Test 4: POST /api/admin/cleanup-now?retention_hours=0 -> 200, local file deleted"""
    print("\n=== TEST 4: Cleanup local copy (force eviction) ===")
    url = f"{BASE_URL}/admin/cleanup-now?retention_hours=0"
    headers = {"Authorization": f"Bearer {TOKEN_LIVE_GPU}"}
    
    resp = requests.post(url, headers=headers, timeout=10)
    print(f"  Status: {resp.status_code}")
    
    if resp.status_code != 200:
        print(f"  ❌ Expected 200, got {resp.status_code}")
        print(f"  Response: {resp.text}")
        return False
    
    data = resp.json()
    freed = data.get("freed", 0)
    print(f"  Response: {data}")
    
    if freed < 1:
        print(f"  ⚠️  WARNING: freed={freed}, expected >= 1")
    else:
        print(f"  ✅ Cleanup successful, freed={freed}")
    
    # Verify local file is gone
    local_path = f"/app/uploads/{original_file_path}"
    if os.path.exists(local_path):
        print(f"  ❌ Local file still exists at {local_path}")
        return False
    else:
        print(f"  ✅ Local file deleted: {local_path}")
        return True

def test_5_redirect_to_gcs(original_file_path):
    """Test 5: GET /api/files/{path} without redirect -> 302 to storage.googleapis.com"""
    print("\n=== TEST 5: Redirect to GCS signed URL (local copy gone) ===")
    url = f"{BASE_URL}/files/{original_file_path}?auth={TOKEN_LIVE_GPU}"
    
    resp = requests.get(url, allow_redirects=False, timeout=10)
    print(f"  Status: {resp.status_code}")
    
    if resp.status_code != 302:
        print(f"  ❌ Expected 302, got {resp.status_code}")
        return None
    
    location = resp.headers.get("Location", "")
    print(f"  Location header: {location[:100]}...")
    
    if "storage.googleapis.com" in location:
        print(f"  ✅ Redirect to storage.googleapis.com (GCS signed URL)")
        return location
    else:
        print(f"  ❌ Location does not contain 'storage.googleapis.com'")
        return None

def test_6_cloud_range_serve(signed_url):
    """Test 6: GET signed URL with Range header following redirect -> 206"""
    print("\n=== TEST 6: Serve from GCS with Range header (browser seek) ===")
    headers = {"Range": "bytes=0-99"}
    
    resp = requests.get(signed_url, headers=headers, timeout=10)
    print(f"  Status: {resp.status_code}")
    print(f"  Content-Length: {len(resp.content)} bytes")
    
    if resp.status_code == 206:
        print(f"  ✅ Partial content served from GCS (HTTP 206)")
        return True
    else:
        print(f"  ❌ Expected 206, got {resp.status_code}")
        return False

def test_7a_upload_no_auth():
    """Test 7a: Upload without auth -> 401"""
    print("\n=== TEST 7a: Regression - Upload without auth ===")
    url = f"{BASE_URL}/projects/{PROJECT_ID}/upload"
    
    with open(TEST_FILE, "rb") as f:
        files = {"file": ("clip3s.mp4", f, "video/mp4")}
        resp = requests.post(url, files=files, timeout=10)
    
    print(f"  Status: {resp.status_code}")
    
    if resp.status_code == 401:
        print(f"  ✅ Auth validation working (401)")
        return True
    else:
        print(f"  ❌ Expected 401, got {resp.status_code}")
        return False

def test_7b_duration_cap():
    """Test 7b: Upload >60min file -> 400 'Max 60 minutes.' and no leftover file"""
    print("\n=== TEST 7b: Regression - Duration cap enforcement ===")
    
    # Create a >60min audio file (65 minutes)
    print("  Creating 65-minute audio file...")
    over_60min_file = "/tmp/over_65min.mp3"
    cmd = f"ffmpeg -y -f lavfi -i anullsrc=r=16000:cl=mono -t 3900 -q:a 9 {over_60min_file} 2>&1 | tail -3"
    subprocess.run(cmd, shell=True, timeout=30)
    
    if not os.path.exists(over_60min_file):
        print(f"  ❌ Failed to create test file")
        return False
    
    print(f"  Created: {over_60min_file}")
    
    # Count files before upload
    upload_dir = "/app/uploads"
    files_before = len([f for f in os.listdir(upload_dir) if os.path.isfile(os.path.join(upload_dir, f))]) if os.path.exists(upload_dir) else 0
    
    # Try to upload
    url = f"{BASE_URL}/projects/{PROJECT_ID}/upload"
    headers = {"Authorization": f"Bearer {TOKEN_LIVE_GPU}"}
    
    with open(over_60min_file, "rb") as f:
        files = {"file": ("over_65min.mp3", f, "audio/mpeg")}
        resp = requests.post(url, headers=headers, files=files, timeout=60)
    
    print(f"  Status: {resp.status_code}")
    print(f"  Response: {resp.text}")
    
    if resp.status_code != 400:
        print(f"  ❌ Expected 400, got {resp.status_code}")
        return False
    
    if "Max 60 minutes" not in resp.text:
        print(f"  ❌ Expected 'Max 60 minutes' in error message")
        return False
    
    # Check no leftover file
    files_after = len([f for f in os.listdir(upload_dir) if os.path.isfile(os.path.join(upload_dir, f))]) if os.path.exists(upload_dir) else 0
    
    if files_after > files_before:
        print(f"  ❌ Leftover file detected (before: {files_before}, after: {files_after})")
        return False
    
    print(f"  ✅ Duration cap enforced, no leftover files")
    
    # Cleanup
    try:
        os.unlink(over_60min_file)
    except:
        pass
    
    return True

def main():
    print("=" * 70)
    print("GCS MEDIA OFFLOAD FEATURE - COMPREHENSIVE TEST")
    print("=" * 70)
    
    results = {}
    
    # Test 1: Upload
    original_file_path = test_1_upload()
    results["test_1_upload"] = original_file_path is not None
    
    if not original_file_path:
        print("\n❌ CRITICAL: Upload failed, cannot continue")
        sys.exit(1)
    
    # Test 2: GCS offload
    results["test_2_gcs_offload"] = test_2_gcs_offload(original_file_path)
    
    # Test 3: Local range serve
    results["test_3_local_range"] = test_3_local_range_serve(original_file_path)
    
    # Test 4: Cleanup
    results["test_4_cleanup"] = test_4_cleanup_now(original_file_path)
    
    # Test 5: Redirect to GCS
    signed_url = test_5_redirect_to_gcs(original_file_path)
    results["test_5_redirect"] = signed_url is not None
    
    # Test 6: Cloud range serve
    if signed_url:
        results["test_6_cloud_range"] = test_6_cloud_range_serve(signed_url)
    else:
        results["test_6_cloud_range"] = False
        print("\n⚠️  Skipping test 6 (no signed URL)")
    
    # Test 7a: No auth
    results["test_7a_no_auth"] = test_7a_upload_no_auth()
    
    # Test 7b: Duration cap
    results["test_7b_duration_cap"] = test_7b_duration_cap()
    
    # Summary
    print("\n" + "=" * 70)
    print("TEST SUMMARY")
    print("=" * 70)
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"  {test_name}: {status}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 ALL TESTS PASSED - GCS feature is working correctly!")
        sys.exit(0)
    else:
        print(f"\n⚠️  {total - passed} test(s) failed")
        sys.exit(1)

if __name__ == "__main__":
    main()
