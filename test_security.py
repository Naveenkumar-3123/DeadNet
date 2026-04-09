"""
DeadNet HMAC-SHA256 Security Flow Tester

Signature format:
  payload  = timestamp + request_body
  signature = HMAC_SHA256(SECRET_KEY, payload)

Run while server is on: python run.py
Then: python test_security.py
"""

import hmac
import hashlib
import time
import json
import requests

BASE_URL = "http://localhost:8000"
SECRET_KEY = "super_strong_secret_key_92KJHskd9823"


def generate_signature(secret_key: str, message: str) -> str:
    """Generate HMAC-SHA256 signature."""
    return hmac.new(
        secret_key.encode(),
        message.encode(),
        hashlib.sha256
    ).hexdigest()


def test_valid_request():
    """Test 1: Correct HMAC signature → 200"""
    timestamp = str(int(time.time()))
    body = {"url": "http://example.com"}
    body_str = json.dumps(body)

    # payload = timestamp + request_body
    payload = timestamp + body_str
    signature = generate_signature(SECRET_KEY, payload)

    headers = {
        "x-timestamp": timestamp,
        "x-signature": signature,
        "Content-Type": "application/json",
    }

    resp = requests.post(f"{BASE_URL}/analyze", data=body_str, headers=headers)
    passed = resp.status_code == 200
    print(f"[{'PASS' if passed else 'FAIL'}] Valid HMAC request → {resp.status_code}")
    if passed:
        print(f"       Response: {json.dumps(resp.json(), indent=2)}")
    else:
        print(f"       Response: {resp.text}")
    return passed


def test_wrong_signature():
    """Test 2: Wrong signature → 403"""
    timestamp = str(int(time.time()))
    body = {"url": "http://example.com"}

    headers = {
        "x-timestamp": timestamp,
        "x-signature": "wrong_signature_here",
        "Content-Type": "application/json",
    }

    resp = requests.post(f"{BASE_URL}/analyze", json=body, headers=headers)
    passed = resp.status_code == 403
    print(f"[{'PASS' if passed else 'FAIL'}] Wrong signature → {resp.status_code}")
    return passed


def test_expired_timestamp():
    """Test 3: Expired timestamp (2 min old) → 401"""
    timestamp = str(int(time.time()) - 120)
    body = {"url": "http://example.com"}
    body_str = json.dumps(body)

    payload = timestamp + body_str
    signature = generate_signature(SECRET_KEY, payload)

    headers = {
        "x-timestamp": timestamp,
        "x-signature": signature,
        "Content-Type": "application/json",
    }

    resp = requests.post(f"{BASE_URL}/analyze", data=body_str, headers=headers)
    passed = resp.status_code == 401
    print(f"[{'PASS' if passed else 'FAIL'}] Expired timestamp → {resp.status_code}")
    return passed


def test_missing_headers():
    """Test 4: No auth headers → 401"""
    body = {"url": "http://example.com"}
    headers = {"Content-Type": "application/json"}

    resp = requests.post(f"{BASE_URL}/analyze", json=body, headers=headers)
    passed = resp.status_code == 401
    print(f"[{'PASS' if passed else 'FAIL'}] Missing headers → {resp.status_code}")
    return passed


def test_public_routes():
    """Test 5: Public routes don't need auth → 200"""
    r1 = requests.get(f"{BASE_URL}/")
    r2 = requests.get(f"{BASE_URL}/health")
    passed = r1.status_code == 200 and r2.status_code == 200
    print(f"[{'PASS' if passed else 'FAIL'}] Public routes (/, /health) → {r1.status_code}, {r2.status_code}")
    return passed


if __name__ == "__main__":
    print("=" * 50)
    print("DeadNet HMAC-SHA256 Security Test")
    print("=" * 50)
    print()
    print("Signature format: HMAC_SHA256(SECRET_KEY, timestamp + body)")
    print()

    results = [
        test_valid_request(),
        test_wrong_signature(),
        test_expired_timestamp(),
        test_missing_headers(),
        test_public_routes(),
    ]

    print()
    print("=" * 50)
    passed = sum(results)
    total = len(results)
    print(f"Results: {passed}/{total} passed")

    if passed == total:
        print("✅ HMAC-SHA256 Security VERIFIED")
    else:
        print("❌ Some tests failed — check above")
