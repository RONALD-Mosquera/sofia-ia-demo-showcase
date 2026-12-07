import os
import time
import urllib.request
from urllib.error import HTTPError

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000").rstrip("/")

print(f"Waiting for deployment at {API_URL}...")
for _ in range(20):
    try:
        res = urllib.request.urlopen(f"{API_URL}/api/stats")
        if res.status == 200:
            print("200 OK! Deploy successful.")
            break
    except HTTPError as e:
        print(f"Waiting... {e.code}")
    except Exception as e:
        print(f"Waiting... {e}")
    time.sleep(10)
