#!/usr/bin/env python3
"""
Backend API testing for VoxiDub - Per-User Colab GPU Settings (Bring Your Own GPU)
Tests the new endpoints:
1. GET /api/user/colab-settings (with/without auth)
2. POST /api/user/colab-settings (save settings)
3. POST /api/user/colab-settings/test (test connection)
4. Regression: GET /api/ (health check)
"""

import requests
import json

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
HEADERS_WITH_AUTH = {"Authorization": f"Bearer {AUTH_TOKEN}"}
HEADERS_NO_AUTH = {}

# Known-good Colab for testing (from review request)
VALID_COLAB_URL = "https://denial-freckled-punk.ngrok-free.dev"
VALID_COLAB_SECRET = "voxidub-change-me-random-secret"

print(f"Testing backend at: {API_BASE}")
print(f"Auth Token: {AUTH_TOKEN}")
print("=" * 80)


def test_case_1_get_without_auth():
    """Test Case 1: GET /api/user/colab-settings WITHOUT auth -> expect HTTP 401"""
    print("\n[TEST CASE 1] GET /api/user/colab-settings WITHOUT auth header")
    print("-" * 80)
    
    response = requests.get(
        f"{API_BASE}/user/colab-settings",
        headers=HEADERS_NO_AUTH,
        timeout=10
    )
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text[:500]}")
    
    if response.status_code == 401:
        print(f"✅ PASS: Correctly rejected with HTTP 401")
        return True
    else:
        print(f"❌ FAIL: Expected HTTP 401, got {response.status_code}")
        return False


def test_case_2_get_initial_state():
    """Test Case 2: GET /api/user/colab-settings WITH auth -> 200, initially empty"""
    print("\n[TEST CASE 2] GET /api/user/colab-settings WITH auth (initial state)")
    print("-" * 80)
    
    response = requests.get(
        f"{API_BASE}/user/colab-settings",
        headers=HEADERS_WITH_AUTH,
        timeout=10
    )
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text[:500]}")
    
    if response.status_code != 200:
        print(f"❌ FAIL: Expected HTTP 200, got {response.status_code}")
        return False
    
    try:
        data = response.json()
        colab_gpu_url = data.get("colab_gpu_url")
        has_secret = data.get("has_secret")
        server_default_configured = data.get("server_default_configured")
        
        print(f"   - colab_gpu_url: '{colab_gpu_url}'")
        print(f"   - has_secret: {has_secret}")
        print(f"   - server_default_configured: {server_default_configured}")
        
        # Check required fields exist
        if "colab_gpu_url" not in data or "has_secret" not in data or "server_default_configured" not in data:
            print(f"❌ FAIL: Missing required fields in response")
            return False
        
        # Initially should be empty (fresh seeded user)
        if colab_gpu_url == "" and has_secret == False:
            print(f"✅ PASS: Initial state correct (empty url, no secret)")
            return True
        else:
            print(f"⚠️  WARNING: Expected empty initial state, but got url='{colab_gpu_url}', has_secret={has_secret}")
            print(f"   (This may be OK if user was previously configured)")
            return True  # Still pass, as this is acceptable
            
    except Exception as e:
        print(f"❌ FAIL: Error parsing response: {e}")
        return False


def test_case_3_post_save_settings():
    """Test Case 3: POST /api/user/colab-settings WITH auth -> save url+secret"""
    print("\n[TEST CASE 3] POST /api/user/colab-settings WITH auth (save settings)")
    print("-" * 80)
    
    payload = {
        "colab_gpu_url": VALID_COLAB_URL,
        "colab_gpu_secret": VALID_COLAB_SECRET
    }
    
    print(f"Payload: {json.dumps(payload, indent=2)}")
    
    response = requests.post(
        f"{API_BASE}/user/colab-settings",
        headers=HEADERS_WITH_AUTH,
        json=payload,
        timeout=10
    )
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text[:500]}")
    
    if response.status_code != 200:
        print(f"❌ FAIL: Expected HTTP 200, got {response.status_code}")
        return False
    
    try:
        data = response.json()
        status = data.get("status")
        colab_gpu_url = data.get("colab_gpu_url")
        has_secret = data.get("has_secret")
        
        print(f"   - status: {status}")
        print(f"   - colab_gpu_url: {colab_gpu_url}")
        print(f"   - has_secret: {has_secret}")
        
        if status == "ok" and colab_gpu_url == VALID_COLAB_URL and has_secret == True:
            print(f"✅ PASS: Settings saved correctly")
            return True
        else:
            print(f"❌ FAIL: Unexpected response values")
            return False
            
    except Exception as e:
        print(f"❌ FAIL: Error parsing response: {e}")
        return False


def test_case_4_get_saved_settings():
    """Test Case 4: GET /api/user/colab-settings -> verify saved url, secret NOT returned"""
    print("\n[TEST CASE 4] GET /api/user/colab-settings (verify saved settings)")
    print("-" * 80)
    
    response = requests.get(
        f"{API_BASE}/user/colab-settings",
        headers=HEADERS_WITH_AUTH,
        timeout=10
    )
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text[:500]}")
    
    if response.status_code != 200:
        print(f"❌ FAIL: Expected HTTP 200, got {response.status_code}")
        return False
    
    try:
        data = response.json()
        colab_gpu_url = data.get("colab_gpu_url")
        has_secret = data.get("has_secret")
        
        print(f"   - colab_gpu_url: {colab_gpu_url}")
        print(f"   - has_secret: {has_secret}")
        
        # Check URL matches what we saved
        if colab_gpu_url != VALID_COLAB_URL:
            print(f"❌ FAIL: URL mismatch. Expected '{VALID_COLAB_URL}', got '{colab_gpu_url}'")
            return False
        
        # Check has_secret is true
        if has_secret != True:
            print(f"❌ FAIL: has_secret should be True, got {has_secret}")
            return False
        
        # CRITICAL: Check that raw secret is NOT in response
        response_text = response.text.lower()
        if VALID_COLAB_SECRET.lower() in response_text or "colab_gpu_secret" in data:
            print(f"❌ FAIL: Raw secret value appears in response! Security issue!")
            return False
        
        print(f"✅ PASS: Saved settings retrieved correctly, secret NOT exposed")
        return True
            
    except Exception as e:
        print(f"❌ FAIL: Error parsing response: {e}")
        return False


def test_case_5_test_saved_connection():
    """Test Case 5: POST /api/user/colab-settings/test {} -> test saved connection"""
    print("\n[TEST CASE 5] POST /api/user/colab-settings/test (empty body, use saved)")
    print("-" * 80)
    
    payload = {}
    
    response = requests.post(
        f"{API_BASE}/user/colab-settings/test",
        headers=HEADERS_WITH_AUTH,
        json=payload,
        timeout=15
    )
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text[:500]}")
    
    if response.status_code != 200:
        print(f"❌ FAIL: Expected HTTP 200, got {response.status_code}")
        return False
    
    try:
        data = response.json()
        connected = data.get("connected")
        
        print(f"   - connected: {connected}")
        
        if connected == True:
            # Live Colab is up
            device = data.get("device")
            gpu = data.get("gpu")
            print(f"   - device: {device}")
            print(f"   - gpu: {gpu}")
            
            if device and gpu:
                print(f"✅ PASS: Connected to live Colab (device={device}, gpu={gpu})")
                return True
            else:
                print(f"⚠️  WARNING: Connected but missing device/gpu info")
                return True  # Still acceptable
        
        elif connected == False:
            # Colab is down or unreachable
            error = data.get("error")
            print(f"   - error: {error}")
            
            if error and isinstance(error, str) and len(error) > 0:
                print(f"✅ PASS: Colab unreachable (acceptable, got error message)")
                print(f"   NOTE: This is acceptable - the Colab helper may be down")
                return True
            else:
                print(f"❌ FAIL: connected=false but no error message")
                return False
        
        else:
            print(f"❌ FAIL: Invalid 'connected' value: {connected}")
            return False
            
    except Exception as e:
        print(f"❌ FAIL: Error parsing response: {e}")
        return False


def test_case_6_test_invalid_connection():
    """Test Case 6: POST /api/user/colab-settings/test with invalid URL -> connected=false"""
    print("\n[TEST CASE 6] POST /api/user/colab-settings/test (invalid URL)")
    print("-" * 80)
    
    payload = {
        "colab_gpu_url": "https://invalid.example.com",
        "colab_gpu_secret": "x"
    }
    
    print(f"Payload: {json.dumps(payload, indent=2)}")
    
    response = requests.post(
        f"{API_BASE}/user/colab-settings/test",
        headers=HEADERS_WITH_AUTH,
        json=payload,
        timeout=15
    )
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text[:500]}")
    
    # MUST NOT return HTTP 500
    if response.status_code == 500:
        print(f"❌ FAIL: Got HTTP 500 (should handle gracefully with 200 + error)")
        return False
    
    if response.status_code != 200:
        print(f"❌ FAIL: Expected HTTP 200, got {response.status_code}")
        return False
    
    try:
        data = response.json()
        connected = data.get("connected")
        error = data.get("error")
        
        print(f"   - connected: {connected}")
        print(f"   - error: {error}")
        
        if connected == False and error and isinstance(error, str) and len(error) > 0:
            print(f"✅ PASS: Invalid URL handled gracefully (connected=false, error message present)")
            return True
        else:
            print(f"❌ FAIL: Expected connected=false with error message")
            return False
            
    except Exception as e:
        print(f"❌ FAIL: Error parsing response: {e}")
        return False


def test_case_7_empty_secret_preservation():
    """Test Case 7: POST empty url+secret -> url cleared but secret preserved"""
    print("\n[TEST CASE 7] POST /api/user/colab-settings (empty url+secret)")
    print("-" * 80)
    
    # First, save settings again to ensure we have a secret
    print("Step 1: Re-save settings to ensure secret exists...")
    payload = {
        "colab_gpu_url": VALID_COLAB_URL,
        "colab_gpu_secret": VALID_COLAB_SECRET
    }
    response = requests.post(
        f"{API_BASE}/user/colab-settings",
        headers=HEADERS_WITH_AUTH,
        json=payload,
        timeout=10
    )
    if response.status_code != 200:
        print(f"❌ FAIL: Could not re-save settings (setup failed)")
        return False
    print("   Settings re-saved successfully")
    
    # Now POST empty values
    print("\nStep 2: POST empty url and secret...")
    payload = {
        "colab_gpu_url": "",
        "colab_gpu_secret": ""
    }
    
    print(f"Payload: {json.dumps(payload, indent=2)}")
    
    response = requests.post(
        f"{API_BASE}/user/colab-settings",
        headers=HEADERS_WITH_AUTH,
        json=payload,
        timeout=10
    )
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text[:500]}")
    
    if response.status_code != 200:
        print(f"❌ FAIL: Expected HTTP 200, got {response.status_code}")
        return False
    
    # Now GET to verify
    print("\nStep 3: GET to verify url cleared but secret preserved...")
    response = requests.get(
        f"{API_BASE}/user/colab-settings",
        headers=HEADERS_WITH_AUTH,
        timeout=10
    )
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text[:500]}")
    
    if response.status_code != 200:
        print(f"❌ FAIL: Expected HTTP 200, got {response.status_code}")
        return False
    
    try:
        data = response.json()
        colab_gpu_url = data.get("colab_gpu_url")
        has_secret = data.get("has_secret")
        
        print(f"   - colab_gpu_url: '{colab_gpu_url}'")
        print(f"   - has_secret: {has_secret}")
        
        # URL should be empty
        if colab_gpu_url != "":
            print(f"❌ FAIL: URL should be empty, got '{colab_gpu_url}'")
            return False
        
        # Secret should STILL be true (empty secret should NOT erase saved secret)
        if has_secret != True:
            print(f"❌ FAIL: has_secret should still be True (empty secret should not erase), got {has_secret}")
            return False
        
        print(f"✅ PASS: URL cleared but secret preserved (as expected)")
        return True
            
    except Exception as e:
        print(f"❌ FAIL: Error parsing response: {e}")
        return False


def test_case_8_regression_health():
    """Test Case 8: Regression - GET /api/ -> health check still works"""
    print("\n[TEST CASE 8] Regression test - GET /api/ (health check)")
    print("-" * 80)
    
    response = requests.get(
        f"{API_BASE}/",
        timeout=10
    )
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text[:500]}")
    
    if response.status_code == 500:
        print(f"❌ FAIL: Backend crashed (HTTP 500)")
        return False
    
    if response.status_code != 200:
        print(f"❌ FAIL: Expected HTTP 200, got {response.status_code}")
        return False
    
    try:
        data = response.json()
        message = data.get("message")
        
        print(f"   - message: {message}")
        
        if message == "VoxiDub API":
            print(f"✅ PASS: Health check working, backend not crashed")
            return True
        else:
            print(f"⚠️  WARNING: Unexpected message, but backend responding")
            return True  # Still acceptable
            
    except Exception as e:
        print(f"❌ FAIL: Error parsing response: {e}")
        return False


def main():
    print("\n" + "=" * 80)
    print("VOXIDUB BACKEND TESTING - PER-USER COLAB GPU SETTINGS")
    print("=" * 80)
    
    results = {}
    
    # Test Case 1: GET without auth
    results["test_1_no_auth"] = test_case_1_get_without_auth()
    
    # Test Case 2: GET initial state
    results["test_2_initial_state"] = test_case_2_get_initial_state()
    
    # Test Case 3: POST save settings
    results["test_3_save_settings"] = test_case_3_post_save_settings()
    
    # Test Case 4: GET saved settings (verify secret not exposed)
    results["test_4_get_saved"] = test_case_4_get_saved_settings()
    
    # Test Case 5: Test saved connection
    results["test_5_test_saved"] = test_case_5_test_saved_connection()
    
    # Test Case 6: Test invalid connection
    results["test_6_test_invalid"] = test_case_6_test_invalid_connection()
    
    # Test Case 7: Empty secret preservation
    results["test_7_empty_secret"] = test_case_7_empty_secret_preservation()
    
    # Test Case 8: Regression health check
    results["test_8_regression"] = test_case_8_regression_health()
    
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
