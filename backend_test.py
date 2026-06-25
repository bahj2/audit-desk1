#!/usr/bin/env python3
"""
Backend API testing for VoxiDub - Video Upload Faststart Feature
Tests the POST /api/projects/{project_id}/upload endpoint with focus on:
1. Video upload with faststart remux (timeout raised to 300s)
2. Faststart verification (moov atom before mdat)
3. Cleanup of temp files
4. Duration limit enforcement (regression test)
"""

import requests
import os
import subprocess
import time

# Read backend URL from frontend/.env
def get_backend_url():
    env_path = "/app/frontend/.env"
    with open(env_path, "r") as f:
        for line in f:
            if line.startswith("REACT_APP_BACKEND_URL="):
                return line.strip().split("=", 1)[1]
    return "http://localhost:8001"

BASE_URL = get_backend_url()
API_BASE = f"{BASE_URL}/api"

# Test credentials from seed script
AUTH_TOKEN = "test_session_longvideo_001"
PROJECT_ID = "proj-longvideo-001"
HEADERS = {"Authorization": f"Bearer {AUTH_TOKEN}"}

print(f"Testing backend at: {API_BASE}")
print(f"Project ID: {PROJECT_ID}")
print(f"Auth Token: {AUTH_TOKEN}")
print("=" * 80)

def test_case_1_upload_video_with_auth():
    """Test Case 1: Upload 20s MP4 with auth -> expect HTTP 200, file_type='video'"""
    print("\n[TEST CASE 1] Upload 20s video with auth")
    print("-" * 80)
    
    video_path = "/tmp/clip_20s.mp4"
    if not os.path.exists(video_path):
        print(f"❌ FAIL: Test video not found at {video_path}")
        return None
    
    with open(video_path, "rb") as f:
        files = {"file": ("clip_20s.mp4", f, "video/mp4")}
        response = requests.post(
            f"{API_BASE}/projects/{PROJECT_ID}/upload",
            files=files,
            headers=HEADERS,
            timeout=120
        )
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text[:500]}")
    
    if response.status_code == 200:
        data = response.json()
        file_type = data.get("file_type")
        original_file_path = data.get("original_file_path")
        
        if file_type == "video" and original_file_path:
            print(f"✅ PASS: Upload successful")
            print(f"   - file_type: {file_type}")
            print(f"   - original_file_path: {original_file_path}")
            return original_file_path
        else:
            print(f"❌ FAIL: Response missing expected fields")
            print(f"   - file_type: {file_type}")
            print(f"   - original_file_path: {original_file_path}")
            return None
    else:
        print(f"❌ FAIL: Expected HTTP 200, got {response.status_code}")
        return None


def test_case_2_verify_faststart(original_file_path):
    """Test Case 2: Verify faststart applied - moov atom before mdat"""
    print("\n[TEST CASE 2] Verify faststart applied")
    print("-" * 80)
    
    if not original_file_path:
        print("❌ SKIP: No file path from previous test")
        return False
    
    # Construct full path
    full_path = f"/app/uploads/{original_file_path}"
    print(f"Checking file: {full_path}")
    
    # Check file exists
    if not os.path.exists(full_path):
        print(f"❌ FAIL: File not found at {full_path}")
        return False
    
    file_size = os.path.getsize(full_path)
    print(f"File size: {file_size} bytes")
    
    # Verify file is valid MP4 with ffprobe
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=nokey=1:noprint_wrappers=1", full_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode == 0:
        duration = float(result.stdout.strip())
        print(f"✅ File is valid MP4, duration: {duration:.1f}s (expected ~20s)")
        
        if not (18 <= duration <= 22):
            print(f"⚠️  WARNING: Duration {duration:.1f}s outside expected range 18-22s")
    else:
        print(f"❌ FAIL: ffprobe failed: {result.stderr}")
        return False
    
    # Check moov/mdat atom positions
    print("\nChecking moov/mdat atom positions...")
    try:
        with open(full_path, "rb") as f:
            data = f.read(200000)  # Read first 200KB
        
        moov_offset = data.find(b'moov')
        mdat_offset = data.find(b'mdat')
        
        print(f"moov atom offset: {moov_offset}")
        print(f"mdat atom offset: {mdat_offset}")
        
        if moov_offset == -1 or mdat_offset == -1:
            print(f"❌ FAIL: Could not find moov or mdat atoms")
            return False
        
        if moov_offset < mdat_offset:
            print(f"✅ PASS: Faststart applied correctly (moov before mdat)")
            
            # Check backend log for confirmation
            log_cmd = "tail -n 100 /var/log/supervisor/backend.err.log | grep -i 'faststart'"
            log_result = subprocess.run(log_cmd, shell=True, capture_output=True, text=True)
            
            if "Applied faststart to uploaded video" in log_result.stdout:
                print(f"✅ Backend log confirms: 'Applied faststart to uploaded video'")
            else:
                print(f"⚠️  WARNING: Backend log message not found (may have been rotated)")
            
            return True
        else:
            print(f"❌ FAIL: Faststart NOT applied (moov after mdat)")
            return False
            
    except Exception as e:
        print(f"❌ FAIL: Error checking atom positions: {e}")
        return False


def test_case_3_no_temp_files(original_file_path):
    """Test Case 3: Verify no leftover *.faststart.mp4 temp files"""
    print("\n[TEST CASE 3] Verify no leftover temp files")
    print("-" * 80)
    
    if not original_file_path:
        print("❌ SKIP: No file path from previous test")
        return False
    
    # Get the directory of the uploaded file
    upload_dir = os.path.dirname(f"/app/uploads/{original_file_path}")
    print(f"Checking directory: {upload_dir}")
    
    if not os.path.exists(upload_dir):
        print(f"❌ FAIL: Upload directory not found")
        return False
    
    # Look for any .faststart.mp4 files
    cmd = f"find {upload_dir} -name '*.faststart.mp4' 2>/dev/null"
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    
    temp_files = result.stdout.strip().split('\n') if result.stdout.strip() else []
    temp_files = [f for f in temp_files if f]  # Remove empty strings
    
    if temp_files:
        print(f"❌ FAIL: Found {len(temp_files)} leftover temp file(s):")
        for f in temp_files:
            print(f"   - {f}")
        return False
    else:
        print(f"✅ PASS: No leftover *.faststart.mp4 temp files found")
        return True


def test_case_4_duration_limit_regression():
    """Test Case 4: Regression test - 65-min audio still rejected with HTTP 400"""
    print("\n[TEST CASE 4] Regression test - duration limit enforcement")
    print("-" * 80)
    
    # Generate 65-minute audio file
    long_audio_path = "/tmp/over_65min.mp3"
    print(f"Generating 65-minute audio file...")
    
    cmd = [
        "ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=16000:cl=mono",
        "-t", "3900", "-q:a", "9", long_audio_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    
    if result.returncode != 0 or not os.path.exists(long_audio_path):
        print(f"❌ FAIL: Could not generate test audio file")
        print(f"Error: {result.stderr[:200]}")
        return False
    
    file_size = os.path.getsize(long_audio_path)
    print(f"Generated file: {long_audio_path} ({file_size} bytes)")
    
    # Upload the file
    with open(long_audio_path, "rb") as f:
        files = {"file": ("over_65min.mp3", f, "audio/mpeg")}
        response = requests.post(
            f"{API_BASE}/projects/{PROJECT_ID}/upload",
            files=files,
            headers=HEADERS,
            timeout=120
        )
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text[:500]}")
    
    # Clean up
    try:
        os.unlink(long_audio_path)
    except:
        pass
    
    if response.status_code == 400:
        detail = response.json().get("detail", "")
        if "Max 60 minutes" in detail:
            print(f"✅ PASS: Duration limit enforced correctly")
            print(f"   - Error message: {detail}")
            return True
        else:
            print(f"❌ FAIL: Got HTTP 400 but wrong error message")
            print(f"   - Expected: 'Max 60 minutes'")
            print(f"   - Got: {detail}")
            return False
    else:
        print(f"❌ FAIL: Expected HTTP 400, got {response.status_code}")
        return False


def main():
    print("\n" + "=" * 80)
    print("VOXIDUB BACKEND TESTING - VIDEO UPLOAD FASTSTART")
    print("=" * 80)
    
    results = {}
    
    # Test Case 1: Upload video
    original_file_path = test_case_1_upload_video_with_auth()
    results["test_1_upload"] = original_file_path is not None
    
    # Test Case 2: Verify faststart
    results["test_2_faststart"] = test_case_2_verify_faststart(original_file_path)
    
    # Test Case 3: No temp files
    results["test_3_no_temp"] = test_case_3_no_temp_files(original_file_path)
    
    # Test Case 4: Duration limit regression
    results["test_4_duration_limit"] = test_case_4_duration_limit_regression()
    
    # Summary
    print("\n" + "=" * 80)
    print("TEST SUMMARY")
    print("=" * 80)
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {test_name}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    print("=" * 80)
    
    return passed == total


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
