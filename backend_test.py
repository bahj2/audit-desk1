#!/usr/bin/env python3
"""
Backend test for streaming chunked upload on POST /api/projects/{project_id}/upload
Tests the new bounded-memory implementation that writes files in 1MB chunks.
"""
import requests
import os
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

# Configuration
BASE_URL = "https://project-review-138.preview.emergentagent.com/api"
AUTH_TOKEN = "test_session_longvideo_001"
PROJECT_ID = "proj-longvideo-001"
HEADERS = {"Authorization": f"Bearer {AUTH_TOKEN}"}

# Test files
CLIP_20S = "/tmp/clip_20s.mp4"
OVER_65MIN = "/tmp/over_65min.mp3"
UPLOAD_DIR = Path("/app/uploads")

def print_test(test_num, description):
    print(f"\n{'='*80}")
    print(f"TEST CASE {test_num}: {description}")
    print('='*80)

def upload_file(file_path, auth_headers=None, project_id=PROJECT_ID):
    """Upload a file to the project."""
    url = f"{BASE_URL}/projects/{project_id}/upload"
    with open(file_path, 'rb') as f:
        files = {'file': (os.path.basename(file_path), f)}
        headers = auth_headers if auth_headers else {}
        response = requests.post(url, files=files, headers=headers, timeout=120)
    return response

def check_backend_health():
    """Check if backend is still responding."""
    response = requests.get(f"{BASE_URL.rsplit('/api', 1)[0]}/api/", timeout=10)
    return response

def get_ffprobe_duration(file_path):
    """Get media duration using ffprobe."""
    cmd = [
        'ffprobe', '-v', 'error',
        '-show_entries', 'format=duration',
        '-of', 'default=nokey=1:noprint_wrappers=1',
        str(file_path)
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if result.returncode == 0 and result.stdout.strip():
        return float(result.stdout.strip())
    return None

def check_moov_mdat_order(file_path, read_bytes=200*1024):
    """Check if moov atom appears before mdat atom (faststart verification)."""
    with open(file_path, 'rb') as f:
        data = f.read(read_bytes)
    moov_offset = data.find(b'moov')
    mdat_offset = data.find(b'mdat')
    return moov_offset, mdat_offset

def find_leftover_files(project_id):
    """Find any leftover partial files in the project's upload directory."""
    # Pattern: /app/uploads/voxidub/uploads/{user_id}/{project_id}/
    pattern = f"**/uploads/**/{project_id}/*"
    files = list(UPLOAD_DIR.glob(pattern))
    return files

# ============================================================================
# TEST CASE 1: Upload 20s video with auth -> HTTP 200, file complete
# ============================================================================
print_test(1, "Upload 20s video with auth -> HTTP 200, file complete")

response = upload_file(CLIP_20S, HEADERS)
print(f"Status Code: {response.status_code}")
print(f"Response: {response.json() if response.status_code == 200 else response.text}")

if response.status_code == 200:
    data = response.json()
    file_type = data.get('file_type')
    original_file_path = data.get('original_file_path')
    
    print(f"\n✓ Upload successful")
    print(f"  - file_type: {file_type}")
    print(f"  - original_file_path: {original_file_path}")
    
    # Verify file exists and is complete
    if original_file_path:
        stored_file = UPLOAD_DIR / original_file_path
        if stored_file.exists():
            print(f"\n✓ File exists at: {stored_file}")
            file_size = stored_file.stat().st_size
            print(f"  - File size: {file_size:,} bytes ({file_size/1024:.1f} KB)")
            
            # Check duration with ffprobe
            duration = get_ffprobe_duration(stored_file)
            if duration:
                print(f"  - Duration (ffprobe): {duration:.2f} seconds")
                if 19 <= duration <= 21:
                    print(f"  ✓ Duration is correct (~20s)")
                    test1_result = "PASS"
                else:
                    print(f"  ✗ Duration mismatch (expected ~20s, got {duration:.2f}s)")
                    test1_result = "FAIL"
            else:
                print(f"  ✗ Could not determine duration")
                test1_result = "FAIL"
        else:
            print(f"\n✗ File does not exist at: {stored_file}")
            test1_result = "FAIL"
    else:
        print(f"\n✗ No original_file_path in response")
        test1_result = "FAIL"
else:
    print(f"\n✗ Upload failed with status {response.status_code}")
    test1_result = "FAIL"

print(f"\nTEST CASE 1: {test1_result}")

# Store the file path for later tests
test1_file_path = stored_file if response.status_code == 200 and original_file_path else None

# ============================================================================
# TEST CASE 2: Verify faststart applied (moov before mdat)
# ============================================================================
print_test(2, "Verify faststart applied (moov atom before mdat)")

if test1_file_path and test1_file_path.exists():
    moov_offset, mdat_offset = check_moov_mdat_order(test1_file_path)
    
    print(f"moov atom offset: {moov_offset} bytes")
    print(f"mdat atom offset: {mdat_offset} bytes")
    
    if moov_offset != -1 and mdat_offset != -1:
        if moov_offset < mdat_offset:
            print(f"\n✓ moov atom appears BEFORE mdat atom (faststart correctly applied)")
            print(f"  - moov is at byte {moov_offset}")
            print(f"  - mdat is at byte {mdat_offset}")
            print(f"  - File is progressively seekable for browser preview")
            
            # Check backend log for faststart message
            log_check = subprocess.run(
                ["tail", "-n", "100", "/var/log/supervisor/backend.err.log"],
                capture_output=True, text=True, timeout=5
            )
            if "Applied faststart to uploaded video" in log_check.stdout:
                print(f"\n✓ Backend log confirms: 'Applied faststart to uploaded video'")
                test2_result = "PASS"
            else:
                print(f"\n⚠ Backend log does not show faststart message (may have scrolled off)")
                test2_result = "PASS"  # Still pass if atoms are in correct order
        else:
            print(f"\n✗ moov atom appears AFTER mdat atom (faststart NOT applied)")
            test2_result = "FAIL"
    else:
        print(f"\n✗ Could not find moov/mdat atoms in file")
        test2_result = "FAIL"
else:
    print(f"\n✗ Cannot test - file from Test Case 1 not available")
    test2_result = "SKIP"

print(f"\nTEST CASE 2: {test2_result}")

# ============================================================================
# TEST CASE 3: CONCURRENCY - Upload 4-5 times in parallel
# ============================================================================
print_test(3, "CONCURRENCY - Upload 20s video 5 times in parallel")

def concurrent_upload(index):
    """Upload file and return result."""
    try:
        start = time.time()
        response = upload_file(CLIP_20S, HEADERS)
        elapsed = time.time() - start
        return {
            'index': index,
            'status': response.status_code,
            'elapsed': elapsed,
            'success': response.status_code == 200,
            'response': response.json() if response.status_code == 200 else response.text[:200]
        }
    except Exception as e:
        return {
            'index': index,
            'status': 'ERROR',
            'elapsed': 0,
            'success': False,
            'response': str(e)
        }

print("Starting 5 concurrent uploads...")
start_time = time.time()

with ThreadPoolExecutor(max_workers=5) as executor:
    futures = [executor.submit(concurrent_upload, i) for i in range(1, 6)]
    results = [future.result() for future in as_completed(futures)]

total_time = time.time() - start_time

# Sort results by index for consistent output
results.sort(key=lambda x: x['index'])

print(f"\nConcurrent upload results (total time: {total_time:.2f}s):")
all_success = True
for result in results:
    status_icon = "✓" if result['success'] else "✗"
    print(f"  {status_icon} Upload {result['index']}: HTTP {result['status']} ({result['elapsed']:.2f}s)")
    if not result['success']:
        all_success = False
        print(f"      Error: {result['response']}")

# Check if backend is still alive
print("\nChecking backend health after concurrent uploads...")
try:
    health_response = check_backend_health()
    if health_response.status_code == 200 and health_response.json().get('message') == 'VoxiDub API':
        print(f"✓ Backend still responding: {health_response.json()}")
        backend_alive = True
    else:
        print(f"✗ Backend response unexpected: {health_response.status_code} {health_response.text}")
        backend_alive = False
except Exception as e:
    print(f"✗ Backend health check failed: {e}")
    backend_alive = False

if all_success and backend_alive:
    print(f"\n✓ All 5 concurrent uploads succeeded, no 500s, no connection drops")
    print(f"✓ Backend did not crash (still responding to GET /api/)")
    test3_result = "PASS"
else:
    print(f"\n✗ Concurrency test failed")
    if not all_success:
        print(f"  - Some uploads failed")
    if not backend_alive:
        print(f"  - Backend crashed or not responding")
    test3_result = "FAIL"

print(f"\nTEST CASE 3: {test3_result}")

# ============================================================================
# TEST CASE 4: Duration cap enforcement + no leftover files
# ============================================================================
print_test(4, "Duration cap enforcement (65min file) + no leftover files")

# Get list of files before upload
files_before = find_leftover_files(PROJECT_ID)
print(f"Files in project directory before upload: {len(files_before)}")

response = upload_file(OVER_65MIN, HEADERS)
print(f"\nStatus Code: {response.status_code}")

if response.status_code == 400:
    error_detail = response.json().get('detail', '')
    print(f"Response: {response.json()}")
    
    if "Max 60 minutes" in error_detail:
        print(f"\n✓ Upload correctly rejected with 'Max 60 minutes' message")
        
        # Check for leftover files
        time.sleep(1)  # Give filesystem a moment
        files_after = find_leftover_files(PROJECT_ID)
        print(f"\nFiles in project directory after rejected upload: {len(files_after)}")
        
        # Check if any new files were added
        new_files = set(files_after) - set(files_before)
        if new_files:
            print(f"\n✗ Found {len(new_files)} leftover file(s) from rejected upload:")
            for f in new_files:
                print(f"  - {f} ({f.stat().st_size:,} bytes)")
            test4_result = "FAIL"
        else:
            print(f"\n✓ No leftover partial files (stream helper deleted partial file on rejection)")
            test4_result = "PASS"
    else:
        print(f"\n✗ Error message does not contain 'Max 60 minutes'")
        test4_result = "FAIL"
else:
    print(f"Response: {response.text[:500]}")
    print(f"\n✗ Expected HTTP 400, got {response.status_code}")
    test4_result = "FAIL"

print(f"\nTEST CASE 4: {test4_result}")

# ============================================================================
# TEST CASE 5: No auth header -> HTTP 401
# ============================================================================
print_test(5, "Upload without auth header -> HTTP 401")

response = upload_file(CLIP_20S, auth_headers={})
print(f"Status Code: {response.status_code}")

if response.status_code == 401:
    print(f"Response: {response.json()}")
    print(f"\n✓ Auth validation working correctly (HTTP 401)")
    test5_result = "PASS"
else:
    print(f"Response: {response.text[:500]}")
    print(f"\n✗ Expected HTTP 401, got {response.status_code}")
    test5_result = "FAIL"

print(f"\nTEST CASE 5: {test5_result}")

# ============================================================================
# SUMMARY
# ============================================================================
print("\n" + "="*80)
print("STREAMING CHUNKED UPLOAD TEST SUMMARY")
print("="*80)

test_results = [
    ("Test 1: Upload 20s video with auth", test1_result),
    ("Test 2: Faststart applied (moov before mdat)", test2_result),
    ("Test 3: Concurrency (5 parallel uploads)", test3_result),
    ("Test 4: Duration cap + no leftover files", test4_result),
    ("Test 5: Auth validation (401 without token)", test5_result),
]

passed = sum(1 for _, result in test_results if result == "PASS")
failed = sum(1 for _, result in test_results if result == "FAIL")
skipped = sum(1 for _, result in test_results if result == "SKIP")

for test_name, result in test_results:
    icon = "✓" if result == "PASS" else ("✗" if result == "FAIL" else "⊘")
    print(f"{icon} {test_name}: {result}")

print(f"\nTotal: {passed} PASSED, {failed} FAILED, {skipped} SKIPPED")

if failed == 0 and skipped == 0:
    print("\n🎉 ALL TESTS PASSED - Streaming chunked upload is working correctly!")
    exit(0)
else:
    print(f"\n⚠ SOME TESTS FAILED OR SKIPPED")
    exit(1)
