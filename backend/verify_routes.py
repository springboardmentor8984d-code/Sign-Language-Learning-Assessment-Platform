import urllib.request
import json

def run_verification():
    base_url = "http://localhost:8000"
    
    print("Testing start practice...")
    start_url = f"{base_url}/practice/start/1?student_id=test_student_E2E&auto_next=true"
    req = urllib.request.Request(start_url, method="POST")
    with urllib.request.urlopen(req) as res:
        assert res.status == 200, f"Expected 200, got {res.status}"
        data = json.loads(res.read().decode("utf-8"))
    
    print("Start practice response:", data)
    session_id = data["session"]["session_id"]
    
    print("\nTesting attempt submission...")
    attempt_url = f"{base_url}/practice/{session_id}/attempt"
    payload = {
        "student_id": "test_student_E2E",
        "predicted_class": "A",
        "is_correct": True,
        "confidence": 0.95,
        "inference_time_ms": 12.5
    }
    payload_bytes = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        attempt_url, 
        data=payload_bytes, 
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    with urllib.request.urlopen(req) as res:
        assert res.status == 200, f"Expected 200, got {res.status}"
        data = json.loads(res.read().decode("utf-8"))
    
    print("Attempt response:", data)
    assert data["attempt_recorded"] is True
    
    print("\nTesting end practice...")
    end_url = f"{base_url}/practice/{session_id}/end"
    req = urllib.request.Request(end_url, method="POST")
    with urllib.request.urlopen(req) as res:
        assert res.status == 200, f"Expected 200, got {res.status}"
        data = json.loads(res.read().decode("utf-8"))
    print("End practice response:", data)
    
    print("\nAll endpoints verified successfully!")

if __name__ == "__main__":
    run_verification()
