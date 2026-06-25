#!/usr/bin/env python3
"""
GPU Gate Feature Testing
Tests the new GPU Gate feature that requires users to have their own live Colab GPU
before they can create projects or upload media.
"""
import requests
import json
import sys
from pathlib import Path

# Base URL from frontend/.env
BASE_URL = "https://check-my-project-2.preview.emergentagent.com/api"

# Test tokens from seed_gpu_gate_test.py
TOKENS = {
    "noGPU": "test_session_gpugate_noGPU",
    "badGPU": "test_session_gpugate_badGPU",
    "liveGPU": "test_session_gpugate_liveGPU",
}

# Pre-seeded project IDs
PROJECTS = {
    "noGPU": "proj-gpugate-nogpu",
    "badGPU": "proj-gpugate-bad",
    "liveGPU": "proj-gpugate-live",
}

def headers(token):
    """Return headers with Bearer token"""
    return {"Authorization": f"Bearer {token}"}

def test_gpu_status():
    """Test 1: GET /api/user/gpu-status for each token"""
    print("\n" + "="*80)
    print("TEST 1: GET /api/user/gpu-status")
    print("="*80)
    
    results = []
    
    # Test noGPU user
    print("\n[1a] Testing noGPU user (no GPU configured)...")
    resp = requests.get(f"{BASE_URL}/user/gpu-status", headers=headers(TOKENS["noGPU"]))
    print(f"Status: {resp.status_code}")
    print(f"Response: {json.dumps(resp.json(), indent=2)}")
    
    if resp.status_code == 200:
        data = resp.json()
        if data.get("url_set") == False and data.get("connected") == False:
            print("✅ PASS: noGPU user returns url_set=false, connected=false")
            results.append(True)
        else:
            print(f"❌ FAIL: Expected url_set=false, connected=false, got {data}")
            results.append(False)
    else:
        print(f"❌ FAIL: Expected 200, got {resp.status_code}")
        results.append(False)
    
    # Test badGPU user
    print("\n[1b] Testing badGPU user (offline GPU URL)...")
    resp = requests.get(f"{BASE_URL}/user/gpu-status", headers=headers(TOKENS["badGPU"]))
    print(f"Status: {resp.status_code}")
    print(f"Response: {json.dumps(resp.json(), indent=2)}")
    
    if resp.status_code == 200:
        data = resp.json()
        if data.get("connected") == False:
            print("✅ PASS: badGPU user returns connected=false")
            results.append(True)
        else:
            print(f"❌ FAIL: Expected connected=false, got {data}")
            results.append(False)
    else:
        print(f"❌ FAIL: Expected 200, got {resp.status_code}")
        results.append(False)
    
    # Test liveGPU user
    print("\n[1c] Testing liveGPU user (mock live GPU)...")
    resp = requests.get(f"{BASE_URL}/user/gpu-status", headers=headers(TOKENS["liveGPU"]))
    print(f"Status: {resp.status_code}")
    print(f"Response: {json.dumps(resp.json(), indent=2)}")
    
    if resp.status_code == 200:
        data = resp.json()
        if data.get("connected") == True and data.get("gpu") == "Mock Tesla T4":
            print("✅ PASS: liveGPU user returns connected=true, gpu='Mock Tesla T4'")
            results.append(True)
        else:
            print(f"❌ FAIL: Expected connected=true, gpu='Mock Tesla T4', got {data}")
            results.append(False)
    else:
        print(f"❌ FAIL: Expected 200, got {resp.status_code}")
        results.append(False)
    
    return all(results)

def test_create_project():
    """Test 2: POST /api/projects with {"title":"t"} for each token"""
    print("\n" + "="*80)
    print("TEST 2: POST /api/projects (create project gate)")
    print("="*80)
    
    results = []
    
    # Test noGPU user - should get 403 GPU_NOT_CONNECTED
    print("\n[2a] Testing noGPU user (should get 403 GPU_NOT_CONNECTED)...")
    resp = requests.post(
        f"{BASE_URL}/projects",
        headers=headers(TOKENS["noGPU"]),
        json={"title": "Test Project NoGPU"}
    )
    print(f"Status: {resp.status_code}")
    print(f"Response: {json.dumps(resp.json(), indent=2)}")
    
    if resp.status_code == 403:
        data = resp.json()
        detail = data.get("detail", {})
        if detail.get("code") == "GPU_NOT_CONNECTED":
            print("✅ PASS: noGPU user gets 403 with code=GPU_NOT_CONNECTED")
            results.append(True)
        else:
            print(f"❌ FAIL: Expected code=GPU_NOT_CONNECTED, got {detail}")
            results.append(False)
    else:
        print(f"❌ FAIL: Expected 403, got {resp.status_code}")
        results.append(False)
    
    # Test badGPU user - should get 403 GPU_OFFLINE
    print("\n[2b] Testing badGPU user (should get 403 GPU_OFFLINE)...")
    resp = requests.post(
        f"{BASE_URL}/projects",
        headers=headers(TOKENS["badGPU"]),
        json={"title": "Test Project BadGPU"}
    )
    print(f"Status: {resp.status_code}")
    print(f"Response: {json.dumps(resp.json(), indent=2)}")
    
    if resp.status_code == 403:
        data = resp.json()
        detail = data.get("detail", {})
        if detail.get("code") == "GPU_OFFLINE":
            print("✅ PASS: badGPU user gets 403 with code=GPU_OFFLINE")
            results.append(True)
        else:
            print(f"❌ FAIL: Expected code=GPU_OFFLINE, got {detail}")
            results.append(False)
    else:
        print(f"❌ FAIL: Expected 403, got {resp.status_code}")
        results.append(False)
    
    # Test liveGPU user - should get 200 (project created)
    print("\n[2c] Testing liveGPU user (should get 200, project created)...")
    resp = requests.post(
        f"{BASE_URL}/projects",
        headers=headers(TOKENS["liveGPU"]),
        json={"title": "Test Project LiveGPU"}
    )
    print(f"Status: {resp.status_code}")
    print(f"Response: {json.dumps(resp.json(), indent=2)}")
    
    if resp.status_code == 200:
        data = resp.json()
        if "project_id" in data:
            print("✅ PASS: liveGPU user successfully created project")
            results.append(True)
        else:
            print(f"❌ FAIL: Expected project_id in response, got {data}")
            results.append(False)
    else:
        print(f"❌ FAIL: Expected 200, got {resp.status_code}")
        results.append(False)
    
    return all(results)

def test_upload_gate():
    """Test 3: POST /api/projects/{id}/upload on pre-seeded projects"""
    print("\n" + "="*80)
    print("TEST 3: POST /api/projects/{id}/upload (upload gate)")
    print("="*80)
    
    # First, generate a tiny test video
    print("\n[Setup] Generating test video file...")
    import subprocess
    video_path = "/tmp/clip_5s.mp4"
    cmd = [
        "ffmpeg", "-y", "-f", "lavfi", "-i", "testsrc=size=320x240:rate=15",
        "-f", "lavfi", "-i", "anullsrc=r=16000:cl=mono", "-t", "5",
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-shortest", video_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"❌ FAIL: Could not generate test video: {result.stderr}")
        return False
    print(f"✅ Generated test video: {video_path}")
    
    results = []
    
    # Test noGPU user - should get 403 GPU_NOT_CONNECTED
    print("\n[3a] Testing noGPU user upload (should get 403 GPU_NOT_CONNECTED)...")
    with open(video_path, "rb") as f:
        resp = requests.post(
            f"{BASE_URL}/projects/{PROJECTS['noGPU']}/upload",
            headers=headers(TOKENS["noGPU"]),
            files={"file": ("test.mp4", f, "video/mp4")}
        )
    print(f"Status: {resp.status_code}")
    print(f"Response: {json.dumps(resp.json(), indent=2)}")
    
    if resp.status_code == 403:
        data = resp.json()
        detail = data.get("detail", {})
        if detail.get("code") == "GPU_NOT_CONNECTED":
            print("✅ PASS: noGPU user upload gets 403 with code=GPU_NOT_CONNECTED")
            results.append(True)
        else:
            print(f"❌ FAIL: Expected code=GPU_NOT_CONNECTED, got {detail}")
            results.append(False)
    else:
        print(f"❌ FAIL: Expected 403, got {resp.status_code}")
        results.append(False)
    
    # Test badGPU user - should get 403 GPU_OFFLINE
    print("\n[3b] Testing badGPU user upload (should get 403 GPU_OFFLINE)...")
    with open(video_path, "rb") as f:
        resp = requests.post(
            f"{BASE_URL}/projects/{PROJECTS['badGPU']}/upload",
            headers=headers(TOKENS["badGPU"]),
            files={"file": ("test.mp4", f, "video/mp4")}
        )
    print(f"Status: {resp.status_code}")
    print(f"Response: {json.dumps(resp.json(), indent=2)}")
    
    if resp.status_code == 403:
        data = resp.json()
        detail = data.get("detail", {})
        if detail.get("code") == "GPU_OFFLINE":
            print("✅ PASS: badGPU user upload gets 403 with code=GPU_OFFLINE")
            results.append(True)
        else:
            print(f"❌ FAIL: Expected code=GPU_OFFLINE, got {detail}")
            results.append(False)
    else:
        print(f"❌ FAIL: Expected 403, got {resp.status_code}")
        results.append(False)
    
    # Test liveGPU user - should get 200 (file accepted)
    print("\n[3c] Testing liveGPU user upload (should get 200, file accepted)...")
    with open(video_path, "rb") as f:
        resp = requests.post(
            f"{BASE_URL}/projects/{PROJECTS['liveGPU']}/upload",
            headers=headers(TOKENS["liveGPU"]),
            files={"file": ("test.mp4", f, "video/mp4")}
        )
    print(f"Status: {resp.status_code}")
    print(f"Response: {json.dumps(resp.json(), indent=2)}")
    
    if resp.status_code == 200:
        data = resp.json()
        if "original_file_path" in data:
            print("✅ PASS: liveGPU user upload successful")
            results.append(True)
        else:
            print(f"❌ FAIL: Expected original_file_path in response, got {data}")
            results.append(False)
    else:
        print(f"❌ FAIL: Expected 200, got {resp.status_code}")
        results.append(False)
    
    return all(results)

def test_regression():
    """Test 4: Regression tests - non-gated endpoints should still work"""
    print("\n" + "="*80)
    print("TEST 4: Regression tests (non-gated endpoints)")
    print("="*80)
    
    results = []
    
    # Test GET /api/projects with noGPU user - should work (200)
    print("\n[4a] Testing GET /api/projects with noGPU user (should get 200)...")
    resp = requests.get(f"{BASE_URL}/projects", headers=headers(TOKENS["noGPU"]))
    print(f"Status: {resp.status_code}")
    if resp.status_code == 200:
        print("✅ PASS: GET /api/projects works for noGPU user")
        results.append(True)
    else:
        print(f"❌ FAIL: Expected 200, got {resp.status_code}")
        results.append(False)
    
    # Test GET /api/auth/me with noGPU user - should work (200)
    print("\n[4b] Testing GET /api/auth/me with noGPU user (should get 200)...")
    resp = requests.get(f"{BASE_URL}/auth/me", headers=headers(TOKENS["noGPU"]))
    print(f"Status: {resp.status_code}")
    if resp.status_code == 200:
        print("✅ PASS: GET /api/auth/me works for noGPU user")
        results.append(True)
    else:
        print(f"❌ FAIL: Expected 200, got {resp.status_code}")
        results.append(False)
    
    # Test GET /api/user/colab-settings with noGPU user - should work (200)
    print("\n[4c] Testing GET /api/user/colab-settings with noGPU user (should get 200)...")
    resp = requests.get(f"{BASE_URL}/user/colab-settings", headers=headers(TOKENS["noGPU"]))
    print(f"Status: {resp.status_code}")
    if resp.status_code == 200:
        print("✅ PASS: GET /api/user/colab-settings works for noGPU user")
        results.append(True)
    else:
        print(f"❌ FAIL: Expected 200, got {resp.status_code}")
        results.append(False)
    
    # Test GET /api/user/gpu-status without auth - should get 401
    print("\n[4d] Testing GET /api/user/gpu-status without auth (should get 401)...")
    resp = requests.get(f"{BASE_URL}/user/gpu-status")
    print(f"Status: {resp.status_code}")
    if resp.status_code == 401:
        print("✅ PASS: GET /api/user/gpu-status without auth returns 401")
        results.append(True)
    else:
        print(f"❌ FAIL: Expected 401, got {resp.status_code}")
        results.append(False)
    
    # Test POST /api/projects without auth - should get 401
    print("\n[4e] Testing POST /api/projects without auth (should get 401)...")
    resp = requests.post(f"{BASE_URL}/projects", json={"title": "Test"})
    print(f"Status: {resp.status_code}")
    if resp.status_code == 401:
        print("✅ PASS: POST /api/projects without auth returns 401")
        results.append(True)
    else:
        print(f"❌ FAIL: Expected 401, got {resp.status_code}")
        results.append(False)
    
    return all(results)

def main():
    """Run all GPU Gate tests"""
    print("\n" + "="*80)
    print("GPU GATE FEATURE TESTING")
    print("="*80)
    print(f"Base URL: {BASE_URL}")
    print(f"Test tokens: {list(TOKENS.keys())}")
    print(f"Pre-seeded projects: {list(PROJECTS.keys())}")
    
    all_passed = True
    
    # Run all tests
    test1_passed = test_gpu_status()
    test2_passed = test_create_project()
    test3_passed = test_upload_gate()
    test4_passed = test_regression()
    
    # Summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)
    print(f"Test 1 (GET /api/user/gpu-status): {'✅ PASS' if test1_passed else '❌ FAIL'}")
    print(f"Test 2 (POST /api/projects gate): {'✅ PASS' if test2_passed else '❌ FAIL'}")
    print(f"Test 3 (POST /api/projects/{{id}}/upload gate): {'✅ PASS' if test3_passed else '❌ FAIL'}")
    print(f"Test 4 (Regression tests): {'✅ PASS' if test4_passed else '❌ FAIL'}")
    
    all_passed = test1_passed and test2_passed and test3_passed and test4_passed
    
    if all_passed:
        print("\n🎉 ALL TESTS PASSED!")
        return 0
    else:
        print("\n❌ SOME TESTS FAILED")
        return 1

if __name__ == "__main__":
    sys.exit(main())
