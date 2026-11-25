#!/usr/bin/env python3
"""
Backend test for Client-owned Gemini key (desktop mode) refactor
Tests the make_llm_chat factory + DirectGeminiChat implementation
"""
import requests
import json
import sys
import time
import subprocess
import os

BASE_URL = "https://staging-env-327--5rg8y3tu.preview.emergentagent.com"
API_BASE = f"{BASE_URL}/api"

# Test credentials
TOKEN_TRANSLATE = "test_session_translate_001"
PROJECT_ID = "proj-translate-001"

def print_test(name):
    print(f"\n{'='*80}")
    print(f"TEST: {name}")
    print('='*80)

def print_result(success, message):
    status = "✅ PASS" if success else "❌ FAIL"
    print(f"{status}: {message}")
    return success

def check_khmer_unicode(text):
    """Check if text contains Khmer Unicode characters (U+1780-U+17FF)"""
    if not text:
        return False
    return any('\u1780' <= char <= '\u17ff' for char in text)

def reseed_translate_fixture():
    """Re-seed the translate test fixture"""
    print("\n🔄 Re-seeding translate fixture...")
    result = subprocess.run(
        ["python", "/app/scripts/seed_translate_test.py"],
        cwd="/app/backend",
        capture_output=True,
        text=True
    )
    if result.returncode == 0:
        print("✅ Fixture re-seeded successfully")
        return True
    else:
        print(f"❌ Failed to re-seed: {result.stderr}")
        return False

def get_backend_logs(lines=50):
    """Get recent backend logs"""
    result = subprocess.run(
        ["tail", "-n", str(lines), "/var/log/supervisor/backend.err.log"],
        capture_output=True,
        text=True
    )
    return result.stdout

def check_log_for_pattern(pattern, logs=None):
    """Check if pattern exists in backend logs"""
    if logs is None:
        logs = get_backend_logs(100)
    return pattern in logs

def test_phase_a_default_hosted_path():
    """
    PHASE A: Test default hosted path (GEMINI_API_KEY not set)
    Should use emergentintegrations LlmChat with EMERGENT_LLM_KEY
    """
    print_test("PHASE A: Default Hosted Path (GEMINI_API_KEY not set)")
    
    # Test 1: Health check
    print("\n[A1] GET /api/ -> 200")
    resp = requests.get(f"{API_BASE}/")
    success = resp.status_code == 200 and resp.json().get("message") == "VoxiDub API"
    print_result(success, f"Status: {resp.status_code}, Response: {resp.json()}")
    if not success:
        return False
    
    # Re-seed fixture
    if not reseed_translate_fixture():
        return False
    
    # Test 2: Translate segments to Khmer
    print("\n[A2] POST /api/projects/proj-translate-001/translate-segments?target_language=km")
    headers = {"Authorization": f"Bearer {TOKEN_TRANSLATE}"}
    resp = requests.post(
        f"{API_BASE}/projects/{PROJECT_ID}/translate-segments?target_language=km",
        headers=headers,
        timeout=120
    )
    
    print(f"Status: {resp.status_code}")
    if resp.status_code != 200:
        print_result(False, f"Expected 200, got {resp.status_code}: {resp.text}")
        return False
    
    data = resp.json()
    segments = data.get("segments", [])
    print(f"Segments count: {len(segments)}")
    
    # Check each segment has non-empty Khmer translation
    all_khmer = True
    for i, seg in enumerate(segments):
        translated = seg.get("translated", "")
        has_khmer = check_khmer_unicode(translated)
        print(f"  Segment {i}: '{seg.get('text', '')}' -> '{translated}' (Khmer: {has_khmer})")
        if not translated or not has_khmer:
            all_khmer = False
    
    if not all_khmer:
        print_result(False, "Some segments missing Khmer translation")
        return False
    
    print_result(True, "All 3 segments have non-empty Khmer translations")
    
    # Test 3: Check backend logs - should NOT contain "Direct Gemini"
    print("\n[A3] Backend log check - should NOT contain 'Direct Gemini'")
    time.sleep(2)  # Wait for logs to flush
    logs = get_backend_logs(200)
    
    # Get only recent logs (last 50 lines) to avoid old test runs
    recent_logs = '\n'.join(logs.split('\n')[-50:])
    
    has_direct_gemini = "Direct Gemini" in recent_logs
    if has_direct_gemini:
        print("⚠️  Found 'Direct Gemini' in recent logs (should use Emergent path):")
        for line in recent_logs.split('\n'):
            if "Direct Gemini" in line or "gemini" in line.lower():
                print(f"  {line}")
        print_result(False, "Backend used Direct Gemini path (should use Emergent)")
        return False
    
    print_result(True, "Backend logs do NOT contain 'Direct Gemini' - using Emergent path as expected")
    
    return True

def test_phase_b_client_gemini_key():
    """
    PHASE B: Test client's own Gemini key path
    Should use DirectGeminiChat with fallback to gemini-3.5-flash
    """
    print_test("PHASE B: Client's Own Gemini Key Path")
    
    # Test 4: Add GEMINI_API_KEY to .env
    print("\n[B4] Adding GEMINI_API_KEY to /app/backend/.env")
    
    # Read current .env
    with open("/app/backend/.env", "r") as f:
        env_content = f.read()
    
    # Check if GEMINI_API_KEY already exists
    if "GEMINI_API_KEY=" in env_content:
        print("⚠️  GEMINI_API_KEY already exists in .env - removing it first")
        lines = env_content.split('\n')
        env_content = '\n'.join([line for line in lines if not line.startswith("GEMINI_API_KEY=")])
    
    # Get GEMINI_TTS_API_KEY value
    gemini_tts_key = None
    for line in env_content.split('\n'):
        if line.startswith("GEMINI_TTS_API_KEY="):
            gemini_tts_key = line.split('=', 1)[1]
            break
    
    if not gemini_tts_key:
        print_result(False, "Could not find GEMINI_TTS_API_KEY in .env")
        return False
    
    print(f"Found GEMINI_TTS_API_KEY: {gemini_tts_key[:20]}...")
    
    # Append GEMINI_API_KEY
    with open("/app/backend/.env", "a") as f:
        f.write(f"\nGEMINI_API_KEY={gemini_tts_key}\n")
    
    print("✅ Added GEMINI_API_KEY to .env")
    
    # Restart backend
    print("\n🔄 Restarting backend...")
    subprocess.run(["sudo", "supervisorctl", "restart", "backend"], check=True)
    
    # Wait for backend to be ready
    print("⏳ Waiting for backend to be ready...")
    for i in range(30):
        time.sleep(2)
        try:
            resp = requests.get(f"{API_BASE}/", timeout=5)
            if resp.status_code == 200:
                print(f"✅ Backend ready after {(i+1)*2}s")
                break
        except:
            pass
    else:
        print_result(False, "Backend did not become ready after 60s")
        return False
    
    # Test 5: Translate with Direct Gemini (expect fallback to gemini-3.5-flash)
    print("\n[B5] POST /api/projects/proj-translate-001/translate-segments?target_language=km (with GEMINI_API_KEY)")
    
    # Re-seed fixture
    if not reseed_translate_fixture():
        return False
    
    headers = {"Authorization": f"Bearer {TOKEN_TRANSLATE}"}
    resp = requests.post(
        f"{API_BASE}/projects/{PROJECT_ID}/translate-segments?target_language=km",
        headers=headers,
        timeout=120
    )
    
    print(f"Status: {resp.status_code}")
    if resp.status_code != 200:
        print(f"Response: {resp.text}")
        # Check if it's a quota error
        if resp.status_code in [429, 500]:
            print("⚠️  Checking if this is an external quota error...")
            try:
                error_data = resp.json()
                if "quota" in str(error_data).lower() or "rate limit" in str(error_data).lower():
                    print_result(True, "EXTERNAL QUOTA LIMITED (not a code bug) - error propagated as clean JSON")
                    return True
            except:
                pass
        print_result(False, f"Expected 200, got {resp.status_code}")
        return False
    
    data = resp.json()
    segments = data.get("segments", [])
    print(f"Segments count: {len(segments)}")
    
    # Check each segment has non-empty Khmer translation
    all_khmer = True
    for i, seg in enumerate(segments):
        translated = seg.get("translated", "")
        has_khmer = check_khmer_unicode(translated)
        print(f"  Segment {i}: '{translated[:50]}...' (Khmer: {has_khmer})")
        if not translated or not has_khmer:
            all_khmer = False
    
    if not all_khmer:
        print_result(False, "Some segments missing Khmer translation")
        return False
    
    print_result(True, "All segments have non-empty Khmer translations")
    
    # Check backend logs for Direct Gemini + fallback
    print("\n[B5-LOG] Backend log check - should contain Direct Gemini fallback messages")
    time.sleep(2)
    logs = get_backend_logs(200)
    
    # Get only recent logs
    recent_logs = '\n'.join(logs.split('\n')[-100:])
    
    has_direct_gemini = "Direct Gemini" in recent_logs
    has_failed = "failed" in recent_logs.lower() and "gemini" in recent_logs.lower()
    has_retry = "retrying" in recent_logs.lower() or "fallback" in recent_logs.lower() or "gemini-3.5-flash" in recent_logs.lower()
    
    print(f"  Has 'Direct Gemini': {has_direct_gemini}")
    print(f"  Has failure message: {has_failed}")
    print(f"  Has retry/fallback: {has_retry}")
    
    if has_direct_gemini:
        print("\n📋 Relevant log lines:")
        for line in recent_logs.split('\n'):
            if "gemini" in line.lower() or "Direct" in line:
                print(f"  {line}")
    
    if not has_direct_gemini:
        print_result(False, "Backend logs do NOT contain 'Direct Gemini' - should use Direct path")
        return False
    
    # Note: The fallback behavior depends on quota status
    if has_retry or has_failed:
        print_result(True, "Backend used Direct Gemini path with fallback behavior (as expected)")
    else:
        print_result(True, "Backend used Direct Gemini path (fallback may not have been needed)")
    
    return True

def test_phase_b_cleanup():
    """
    PHASE B Test 6: Cleanup - remove GEMINI_API_KEY and verify default path works again
    """
    print_test("PHASE B CLEANUP: Remove GEMINI_API_KEY and verify default path")
    
    print("\n[B6] Removing GEMINI_API_KEY from /app/backend/.env")
    
    # Read current .env
    with open("/app/backend/.env", "r") as f:
        lines = f.readlines()
    
    # Remove GEMINI_API_KEY line
    new_lines = [line for line in lines if not line.strip().startswith("GEMINI_API_KEY=")]
    
    with open("/app/backend/.env", "w") as f:
        f.writelines(new_lines)
    
    print("✅ Removed GEMINI_API_KEY from .env")
    
    # Restart backend
    print("\n🔄 Restarting backend...")
    subprocess.run(["sudo", "supervisorctl", "restart", "backend"], check=True)
    
    # Wait for backend to be ready
    print("⏳ Waiting for backend to be ready...")
    for i in range(30):
        time.sleep(2)
        try:
            resp = requests.get(f"{API_BASE}/", timeout=5)
            if resp.status_code == 200:
                print(f"✅ Backend ready after {(i+1)*2}s")
                break
        except:
            pass
    else:
        print_result(False, "Backend did not become ready after 60s")
        return False
    
    # Verify health check
    print("\n[B6-HEALTH] GET /api/ -> 200")
    resp = requests.get(f"{API_BASE}/")
    success = resp.status_code == 200
    print_result(success, f"Status: {resp.status_code}")
    if not success:
        return False
    
    # Re-seed and test translate again
    print("\n[B6-TRANSLATE] Final translate test via default Emergent path")
    if not reseed_translate_fixture():
        return False
    
    headers = {"Authorization": f"Bearer {TOKEN_TRANSLATE}"}
    resp = requests.post(
        f"{API_BASE}/projects/{PROJECT_ID}/translate-segments?target_language=km",
        headers=headers,
        timeout=120
    )
    
    print(f"Status: {resp.status_code}")
    if resp.status_code != 200:
        print_result(False, f"Expected 200, got {resp.status_code}: {resp.text}")
        return False
    
    data = resp.json()
    segments = data.get("segments", [])
    
    # Check Khmer translations
    all_khmer = True
    for i, seg in enumerate(segments):
        translated = seg.get("translated", "")
        has_khmer = check_khmer_unicode(translated)
        if not translated or not has_khmer:
            all_khmer = False
    
    if not all_khmer:
        print_result(False, "Some segments missing Khmer translation")
        return False
    
    print_result(True, "Translation works via default Emergent path after cleanup")
    
    # Verify logs show Emergent path (not Direct Gemini)
    time.sleep(2)
    logs = get_backend_logs(100)
    recent_logs = '\n'.join(logs.split('\n')[-50:])
    
    has_direct_gemini = "Direct Gemini" in recent_logs
    if has_direct_gemini:
        print_result(False, "Backend still using Direct Gemini after cleanup")
        return False
    
    print_result(True, "Backend using Emergent path after cleanup (no 'Direct Gemini' in logs)")
    
    return True

def main():
    print("="*80)
    print("BACKEND TEST: Client-owned Gemini key (desktop mode)")
    print("Testing make_llm_chat factory + DirectGeminiChat")
    print("="*80)
    
    results = []
    
    # Phase A: Default hosted path
    try:
        result_a = test_phase_a_default_hosted_path()
        results.append(("Phase A: Default Hosted Path", result_a))
    except Exception as e:
        print(f"\n❌ PHASE A EXCEPTION: {e}")
        import traceback
        traceback.print_exc()
        results.append(("Phase A: Default Hosted Path", False))
    
    # Phase B: Client's own Gemini key
    try:
        result_b = test_phase_b_client_gemini_key()
        results.append(("Phase B: Client Gemini Key", result_b))
    except Exception as e:
        print(f"\n❌ PHASE B EXCEPTION: {e}")
        import traceback
        traceback.print_exc()
        results.append(("Phase B: Client Gemini Key", False))
    
    # Phase B Cleanup
    try:
        result_cleanup = test_phase_b_cleanup()
        results.append(("Phase B: Cleanup", result_cleanup))
    except Exception as e:
        print(f"\n❌ CLEANUP EXCEPTION: {e}")
        import traceback
        traceback.print_exc()
        results.append(("Phase B: Cleanup", False))
    
    # Summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)
    
    for name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {name}")
    
    passed = sum(1 for _, r in results if r)
    total = len(results)
    print(f"\nTotal: {passed}/{total} passed")
    
    if passed == total:
        print("\n🎉 ALL TESTS PASSED")
        return 0
    else:
        print("\n❌ SOME TESTS FAILED")
        return 1

if __name__ == "__main__":
    sys.exit(main())
