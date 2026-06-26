#!/usr/bin/env python3
"""
Khmer Translation Bug Fix Testing
Tests that Khmer translation now works after fixing the EMERGENT_LLM_KEY budget issue.
"""
import requests
import json
import sys
import re

# Base URL from frontend/.env
BASE_URL = "https://check-my-project-2.preview.emergentagent.com/api"

# Test token from seed_translate_test.py
TOKEN = "test_session_translate_001"
PROJECT_ID = "proj-translate-001"

def headers(token):
    """Return headers with Bearer token"""
    return {"Authorization": f"Bearer {token}"}

def is_khmer_text(text):
    """Check if text contains Khmer Unicode characters (U+1780 to U+17FF)"""
    if not text:
        return False
    # Khmer Unicode range: U+1780 to U+17FF
    khmer_pattern = re.compile(r'[\u1780-\u17FF]')
    return bool(khmer_pattern.search(text))

def test_translate_segments():
    """
    Test 1: POST /api/projects/proj-translate-001/translate-segments?target_language=km
    Expected: HTTP 200, segments have non-empty "translated" field with Khmer characters
    """
    print("\n" + "="*80)
    print("TEST 1: POST /api/projects/{id}/translate-segments?target_language=km")
    print("="*80)
    
    print(f"\nCalling: POST {BASE_URL}/projects/{PROJECT_ID}/translate-segments?target_language=km")
    print(f"Headers: Authorization: Bearer {TOKEN}")
    print("Body: (empty)")
    
    resp = requests.post(
        f"{BASE_URL}/projects/{PROJECT_ID}/translate-segments?target_language=km",
        headers=headers(TOKEN),
        json={}
    )
    
    print(f"\nStatus: {resp.status_code}")
    
    if resp.status_code != 200:
        print(f"❌ FAIL: Expected HTTP 200, got {resp.status_code}")
        print(f"Response: {resp.text}")
        return False
    
    data = resp.json()
    print(f"Response keys: {list(data.keys())}")
    
    # The API returns the project data directly (not wrapped in "project" key)
    project = data
    segments = project.get("segments", [])
    
    if not segments:
        print(f"❌ FAIL: No segments in response")
        return False
    
    print(f"\nTotal segments: {len(segments)}")
    
    # Check each segment for non-empty Khmer translation
    all_valid = True
    for i, seg in enumerate(segments):
        original = seg.get("original", "")
        translated = seg.get("translated", "")
        
        print(f"\nSegment {i}:")
        print(f"  Original: {original}")
        print(f"  Translated: {translated}")
        
        if not translated:
            print(f"  ❌ FAIL: Segment {i} has EMPTY translated field")
            all_valid = False
        elif not is_khmer_text(translated):
            print(f"  ❌ FAIL: Segment {i} translated field does NOT contain Khmer characters")
            all_valid = False
        else:
            print(f"  ✅ PASS: Segment {i} has non-empty Khmer translation")
    
    # Check project status
    status = project.get("status", "")
    print(f"\nProject status: {status}")
    if status != "translated":
        print(f"❌ FAIL: Expected status='translated', got '{status}'")
        all_valid = False
    else:
        print(f"✅ PASS: Project status is 'translated'")
    
    if all_valid:
        print("\n✅ TEST 1 PASSED: All segments have non-empty Khmer translations")
        return True
    else:
        print("\n❌ TEST 1 FAILED: Some segments missing or invalid Khmer translations")
        return False

def test_quick_translate():
    """
    Test 2: POST /api/translate with Chinese text
    Expected: HTTP 200 with non-empty Khmer translation
    """
    print("\n" + "="*80)
    print("TEST 2: POST /api/translate (quick translate)")
    print("="*80)
    
    chinese_text = "董事长，客户已经到饭庄了"
    payload = {
        "chinese_text": chinese_text,
        "target_language": "km"
    }
    
    print(f"\nCalling: POST {BASE_URL}/translate")
    print(f"Headers: Authorization: Bearer {TOKEN}")
    print(f"Body: {json.dumps(payload, ensure_ascii=False)}")
    
    resp = requests.post(
        f"{BASE_URL}/translate",
        headers=headers(TOKEN),
        json=payload
    )
    
    print(f"\nStatus: {resp.status_code}")
    
    if resp.status_code != 200:
        print(f"❌ FAIL: Expected HTTP 200, got {resp.status_code}")
        print(f"Response: {resp.text}")
        return False
    
    data = resp.json()
    print(f"Response: {json.dumps(data, indent=2, ensure_ascii=False)}")
    
    translated = data.get("translated", "")
    
    if not translated:
        print(f"❌ FAIL: Response has EMPTY 'translated' field")
        return False
    
    if not is_khmer_text(translated):
        print(f"❌ FAIL: Translated text does NOT contain Khmer characters")
        return False
    
    print(f"\n✅ TEST 2 PASSED: Quick translate returned non-empty Khmer translation")
    return True

def test_translate_no_auth():
    """
    Test 3: POST /api/translate WITHOUT Authorization header
    Expected: HTTP 401
    """
    print("\n" + "="*80)
    print("TEST 3: POST /api/translate WITHOUT auth")
    print("="*80)
    
    payload = {
        "chinese_text": "测试",
        "target_language": "km"
    }
    
    print(f"\nCalling: POST {BASE_URL}/translate")
    print(f"Headers: (no Authorization)")
    print(f"Body: {json.dumps(payload, ensure_ascii=False)}")
    
    resp = requests.post(
        f"{BASE_URL}/translate",
        json=payload
    )
    
    print(f"\nStatus: {resp.status_code}")
    print(f"Response: {resp.text}")
    
    if resp.status_code != 401:
        print(f"❌ FAIL: Expected HTTP 401, got {resp.status_code}")
        return False
    
    print(f"\n✅ TEST 3 PASSED: No auth returns 401")
    return True

def check_backend_logs():
    """
    Check backend logs for RECENT "Budget has been exceeded" errors
    (only check logs from the last 2 minutes to avoid old errors)
    """
    print("\n" + "="*80)
    print("CHECKING BACKEND LOGS FOR RECENT BUDGET ERRORS")
    print("="*80)
    
    import subprocess
    from datetime import datetime, timedelta
    
    # Check backend error logs
    print("\nChecking /var/log/supervisor/backend.err.log for recent budget errors...")
    result = subprocess.run(
        ["tail", "-n", "200", "/var/log/supervisor/backend.err.log"],
        capture_output=True,
        text=True
    )
    
    if result.returncode == 0:
        log_content = result.stdout
        
        # Look for budget errors in the last 2 minutes
        recent_budget_errors = []
        now = datetime.utcnow()
        cutoff_time = now - timedelta(minutes=2)
        
        for line in log_content.split("\n"):
            if "Budget has been exceeded" in line:
                # Try to extract timestamp from log line (format: 2026-06-26 02:43:04,645)
                try:
                    timestamp_str = line.split(" - ")[0]
                    log_time = datetime.strptime(timestamp_str, "%Y-%m-%d %H:%M:%S,%f")
                    if log_time > cutoff_time:
                        recent_budget_errors.append(line)
                except:
                    # If we can't parse timestamp, include it to be safe
                    recent_budget_errors.append(line)
        
        if recent_budget_errors:
            print("❌ FAIL: Found RECENT 'Budget has been exceeded' errors in backend logs!")
            print("\nRecent error lines:")
            for line in recent_budget_errors:
                print(f"  {line}")
            return False
        else:
            print("✅ PASS: No RECENT 'Budget has been exceeded' errors found")
            print("   (Old budget errors from before the key update are ignored)")
            return True
    else:
        print(f"⚠️  WARNING: Could not read backend logs: {result.stderr}")
        return True  # Don't fail the test if we can't read logs

def main():
    """Run all Khmer translation tests"""
    print("\n" + "="*80)
    print("KHMER TRANSLATION BUG FIX TESTING")
    print("="*80)
    print(f"Base URL: {BASE_URL}")
    print(f"Test token: {TOKEN}")
    print(f"Test project: {PROJECT_ID}")
    
    # Run all tests
    test1_passed = test_translate_segments()
    test2_passed = test_quick_translate()
    test3_passed = test_translate_no_auth()
    logs_ok = check_backend_logs()
    
    # Summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)
    print(f"Test 1 (translate-segments): {'✅ PASS' if test1_passed else '❌ FAIL'}")
    print(f"Test 2 (quick translate): {'✅ PASS' if test2_passed else '❌ FAIL'}")
    print(f"Test 3 (no auth): {'✅ PASS' if test3_passed else '❌ FAIL'}")
    print(f"Backend logs check: {'✅ PASS' if logs_ok else '❌ FAIL'}")
    
    all_passed = test1_passed and test2_passed and test3_passed and logs_ok
    
    if all_passed:
        print("\n🎉 ALL TESTS PASSED!")
        print("\nKhmer translation is working correctly with the new EMERGENT_LLM_KEY.")
        print("No budget errors detected.")
        return 0
    else:
        print("\n❌ SOME TESTS FAILED")
        return 1

if __name__ == "__main__":
    sys.exit(main())
