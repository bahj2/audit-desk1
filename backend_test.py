#!/usr/bin/env python3
"""
Backend API test for VoxiDub upload duration limit change.
Tests POST /api/projects/{project_id}/upload with new 60-minute limit.
"""
import requests
import sys
import os

# Read backend URL from frontend .env
BACKEND_URL = "https://project-review-138.preview.emergentagent.com/api"

# Test credentials from seed script
AUTH_TOKEN = "test_session_longvideo_001"
PROJECT_ID = "proj-longvideo-001"

def test_upload_no_auth():
    """Test Case 1: Upload without auth header should return 401"""
    print("\n" + "="*80)
    print("TEST CASE 1: Upload without Authorization header")
    print("="*80)
    
    url = f"{BACKEND_URL}/projects/{PROJECT_ID}/upload"
    files = {'file': ('short_30s.mp3', open('/tmp/short_30s.mp3', 'rb'), 'audio/mpeg')}
    
    try:
        response = requests.post(url, files=files, timeout=30)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
        
        if response.status_code == 401:
            print("✅ PASS: Correctly rejected upload without auth (401)")
            return True
        else:
            print(f"❌ FAIL: Expected 401, got {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ FAIL: Exception occurred: {e}")
        return False

def test_upload_short_file():
    """Test Case 2: Upload 30-second file with auth should return 200"""
    print("\n" + "="*80)
    print("TEST CASE 2: Upload short file (30 seconds) with auth")
    print("="*80)
    
    url = f"{BACKEND_URL}/projects/{PROJECT_ID}/upload"
    headers = {'Authorization': f'Bearer {AUTH_TOKEN}'}
    files = {'file': ('short_30s.mp3', open('/tmp/short_30s.mp3', 'rb'), 'audio/mpeg')}
    
    try:
        response = requests.post(url, files=files, headers=headers, timeout=30)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text[:500]}")
        
        if response.status_code == 200:
            data = response.json()
            if 'original_file_path' in data and data.get('file_type') == 'audio':
                print("✅ PASS: Short file uploaded successfully (200)")
                print(f"   - original_file_path: {data.get('original_file_path')}")
                print(f"   - file_type: {data.get('file_type')}")
                return True
            else:
                print("❌ FAIL: Response missing expected fields")
                return False
        else:
            print(f"❌ FAIL: Expected 200, got {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ FAIL: Exception occurred: {e}")
        return False

def test_upload_15min_file():
    """Test Case 3: Upload 15-minute file (was rejected under old 10-min limit) should now return 200"""
    print("\n" + "="*80)
    print("TEST CASE 3: Upload 15-minute file with auth (KEY FIX TEST)")
    print("="*80)
    print("This file was REJECTED under the old 10-minute limit.")
    print("With the new 60-minute limit, it should now be ACCEPTED.")
    
    url = f"{BACKEND_URL}/projects/{PROJECT_ID}/upload"
    headers = {'Authorization': f'Bearer {AUTH_TOKEN}'}
    files = {'file': ('long_15min.mp3', open('/tmp/long_15min.mp3', 'rb'), 'audio/mpeg')}
    
    try:
        response = requests.post(url, files=files, headers=headers, timeout=60)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text[:500]}")
        
        if response.status_code == 200:
            data = response.json()
            if 'original_file_path' in data and data.get('file_type') == 'audio':
                print("✅ PASS: 15-minute file uploaded successfully (200) - FIX VERIFIED!")
                print(f"   - original_file_path: {data.get('original_file_path')}")
                print(f"   - file_type: {data.get('file_type')}")
                return True
            else:
                print("❌ FAIL: Response missing expected fields")
                return False
        else:
            print(f"❌ FAIL: Expected 200, got {response.status_code}")
            print("The 15-minute file should now be accepted with the new 60-minute limit!")
            return False
    except Exception as e:
        print(f"❌ FAIL: Exception occurred: {e}")
        return False

def test_upload_65min_file():
    """Test Case 4: Upload 65-minute file should return 400 with 'Max 60 minutes' message"""
    print("\n" + "="*80)
    print("TEST CASE 4: Upload 65-minute file with auth (should be rejected)")
    print("="*80)
    
    url = f"{BACKEND_URL}/projects/{PROJECT_ID}/upload"
    headers = {'Authorization': f'Bearer {AUTH_TOKEN}'}
    files = {'file': ('over_65min.mp3', open('/tmp/over_65min.mp3', 'rb'), 'audio/mpeg')}
    
    try:
        response = requests.post(url, files=files, headers=headers, timeout=90)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
        
        if response.status_code == 400:
            response_text = response.text.lower()
            if 'max 60 minutes' in response_text or 'max 60' in response_text:
                print("✅ PASS: 65-minute file correctly rejected (400) with 'Max 60 minutes' message")
                return True
            else:
                print("❌ FAIL: Got 400 but error message doesn't contain 'Max 60 minutes'")
                return False
        else:
            print(f"❌ FAIL: Expected 400, got {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ FAIL: Exception occurred: {e}")
        return False

def main():
    print("\n" + "="*80)
    print("VOXIDUB UPLOAD DURATION LIMIT TEST SUITE")
    print("Testing POST /api/projects/{project_id}/upload")
    print("New limit: 60 minutes (changed from 10 minutes)")
    print("="*80)
    
    results = []
    
    # Run all test cases
    results.append(("No auth header -> 401", test_upload_no_auth()))
    results.append(("Short file (30s) -> 200", test_upload_short_file()))
    results.append(("15-minute file -> 200 (KEY FIX)", test_upload_15min_file()))
    results.append(("65-minute file -> 400", test_upload_65min_file()))
    
    # Summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {test_name}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 ALL TESTS PASSED! The upload duration limit change is working correctly.")
        return 0
    else:
        print(f"\n⚠️  {total - passed} test(s) failed. Please review the failures above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
