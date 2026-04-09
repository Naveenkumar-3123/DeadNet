import requests
import time

url = "https://yogibala789-ship-it.github.io/abinayaTimesGift-shop/"
headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

print(f"Testing URL: {url}")
try:
    start = time.time()
    resp = requests.get(url, headers=headers, timeout=20, allow_redirects=True, verify=False)
    elapsed = time.time() - start
    print(f"Status Code: {resp.status_code}")
    print(f"Elapsed Time: {elapsed:.2f}s")
    print(f"Content Length: {len(resp.text)} bytes")
    print(f"First 200 chars: {resp.text[:200]}")
except Exception as e:
    print(f"Error: {e}")
