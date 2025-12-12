import requests
import uuid
import sys

BASE_URL = "http://localhost:8000"

def log(msg, success=True):
    icon = "✅" if success else "❌"
    print(f"{icon} {msg}")

def run_tests():
    print("🧪 STARTING FULL SYSTEM AUDIT...")
    print("--------------------------------")

    # ---------------------------------------------------------
    # TEST 1: HEALTH CHECK
    # ---------------------------------------------------------
    try:
        r = requests.get(f"{BASE_URL}/")
        if r.status_code == 200: log("Gateway Health: OK")
        else: log("Gateway Health: FAILED", False)
    except:
        log("Gateway Offline!", False)
        sys.exit(1)

    # ---------------------------------------------------------
    # TEST 2: USER REGISTRATION (Create NEW User)
    # ---------------------------------------------------------
    # We use a random email so we can run this test multiple times
    random_email = f"testuser_{uuid.uuid4().hex[:6]}@test.com"
    new_user = {
        "name": "Test User",
        "email": random_email,
        "password": "password123",
        "role": "RIDER",
        "phone": "1234567890"
    }
    r = requests.post(f"{BASE_URL}/auth/register", json=new_user)
    if r.status_code == 200 and r.json().get("success"):
        log(f"Register New User ({random_email}): OK")
    else:
        log(f"Register Failed: {r.text}", False)

    # ---------------------------------------------------------
    # TEST 3: GET STATIONS (Station Service)
    # ---------------------------------------------------------
    r = requests.get(f"{BASE_URL}/stations")
    if r.status_code == 200 and len(r.json()) >= 5:
        log(f"Fetch Stations ({len(r.json())} found): OK")
    else:
        log(f"Fetch Stations Failed: {r.text}", False)

    # ---------------------------------------------------------
    # TEST 4: GET DRIVER LOCATION (The New Feature)
    # ---------------------------------------------------------
    # First, force an update for a known driver (Ramesh)
    ramesh_id = "d1000000-0000-0000-0000-000000000001"
    requests.post(f"{BASE_URL}/driver/location", json={
        "driver_id": ramesh_id, "latitude": 12.97, "longitude": 77.59
    })
    
    # Now try to fetch it back
    r = requests.get(f"{BASE_URL}/driver/{ramesh_id}/location")
    if r.status_code == 200:
        data = r.json()
        
        # FIX: Redis Geohashing causes tiny precision loss. 
        # We check if the value is within 0.0001 degrees (approx 11 meters)
        lat_diff = abs(data['latitude'] - 12.97)
        
        if lat_diff < 0.0001:
            log(f"Get Driver Location: OK (Diff: {lat_diff:.6f})")
        else:
            log(f"Get Driver Location Data Mismatch: {data}", False)
    else:
        log(f"Get Driver Location Failed (Status {r.status_code})", False)

    # ---------------------------------------------------------
    # TEST 5: NOTIFICATION STREAM CHECK
    # ---------------------------------------------------------
    # We just check if the endpoint exists, not the full stream logic (hard in scripts)
    r = requests.get(f"{BASE_URL}/notifications/stream/{ramesh_id}", stream=True)
    if r.status_code == 200:
        log("Notification Stream Endpoint: REACHABLE")
        r.close() # Close connection immediately
    else:
        log(f"Notification Stream Failed: {r.status_code}", False)

if __name__ == "__main__":
    run_tests()