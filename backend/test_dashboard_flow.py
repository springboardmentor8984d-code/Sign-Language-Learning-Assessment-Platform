"""
test_dashboard_flow.py

Exercises the full real flow against the live server:
  register -> login -> log practice attempts for EVERY wlasl_words item
  -> check progress -> claim certificate -> download PDF -> admin view

Uses the wlasl_words course (only 14 items) since it's much faster to
"complete" for testing purposes than all 26 ASL letters.

Run the server first:
    cd backend
    py -3.13 -m uvicorn app.main:app --reload --port 8000

Then:
    py -3.13 backend\\test_dashboard_flow.py
"""

import json
import time
import requests

API = "http://127.0.0.1:8000"
TEST_USERNAME = f"testuser_{int(time.time())}"
TEST_PASSWORD = "testpass123"


def main():
    print(f"Registering '{TEST_USERNAME}'...")
    r = requests.post(f"{API}/api/auth/register", json={"username": TEST_USERNAME, "password": TEST_PASSWORD})
    r.raise_for_status()
    print(f"  Registered: {r.json()}")

    print("\nLogging in...")
    r = requests.post(f"{API}/api/auth/login", json={"username": TEST_USERNAME, "password": TEST_PASSWORD})
    r.raise_for_status()
    token = r.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print("  Got token.")

    print("\nChecking /api/auth/me...")
    r = requests.get(f"{API}/api/auth/me", headers=headers)
    r.raise_for_status()
    print(f"  {r.json()}")

    print("\nChecking initial progress (should be 0%)...")
    r = requests.get(f"{API}/api/progress/me", headers=headers)
    r.raise_for_status()
    wlasl_progress = r.json()["wlasl_words"]
    print(f"  wlasl_words: {wlasl_progress['percent_complete']}% "
          f"({len(wlasl_progress['items_correct'])}/{wlasl_progress['total_items']})")

    items = wlasl_progress["items_remaining"]
    print(f"\nLogging a CORRECT practice attempt for all {len(items)} wlasl_words items...")
    for item in items:
        payload = {
            "course": "wlasl_words",
            "item": item,
            "predicted": item,
            "correct": True,
            "confidence": 0.75,
        }
        r = requests.post(f"{API}/api/practice/log", json=payload, headers=headers)
        r.raise_for_status()
    print("  Done.")

    print("\nRe-checking progress (should be 100%)...")
    r = requests.get(f"{API}/api/progress/me", headers=headers)
    r.raise_for_status()
    wlasl_progress = r.json()["wlasl_words"]
    print(f"  wlasl_words: {wlasl_progress['percent_complete']}% "
          f"is_complete={wlasl_progress['is_complete']}")

    print("\nClaiming certificate for wlasl_words...")
    r = requests.post(f"{API}/api/certificates/claim", params={"course": "wlasl_words"}, headers=headers)
    r.raise_for_status()
    cert = r.json()
    print(f"  {cert}")

    print("\nDownloading the certificate PDF...")
    r = requests.get(f"{API}{cert['download_url']}")
    r.raise_for_status()
    out_path = f"test_certificate_{TEST_USERNAME}.pdf"
    with open(out_path, "wb") as f:
        f.write(r.content)
    print(f"  Saved {len(r.content)} bytes to {out_path} - open it to visually confirm.")

    print("\nChecking /api/certificates/me...")
    r = requests.get(f"{API}/api/certificates/me", headers=headers)
    r.raise_for_status()
    print(f"  {r.json()}")

    print("\nTrying admin endpoints as a non-admin user (should be 403)...")
    r = requests.get(f"{API}/api/admin/users", headers=headers)
    print(f"  Status: {r.status_code} (expected 403 unless this was the very first registered user)")

    print("\n" + "=" * 60)
    print("DONE - full dashboard flow exercised against the live server.")
    print("=" * 60)


if __name__ == "__main__":
    main()
