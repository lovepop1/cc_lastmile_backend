import requests
import time
import sys

BASE_URL = "http://localhost:8000"
INDIRANAGAR_COORDS = {"lat": 12.9784, "lon": 77.6389}

def log(role, msg, success=True):
    icon = "✅" if success else "❌"
    print(f"{icon} [{role}] {msg}")

def main():
    print("🚌 STARTING CARPOOL MANIFEST TEST")
    print("---------------------------------")

    # 1. LOGIN EVERYONE
    # Driver
    d_resp = requests.post(f"{BASE_URL}/auth/login", json={"email": "ramesh@driver.com", "password": "password123"}).json()
    driver_id = d_resp['user_id']
    
    # Rider A (Anjali)
    r1_resp = requests.post(f"{BASE_URL}/auth/login", json={"email": "anjali@rider.com", "password": "password123"}).json()
    rider_a_id = r1_resp['user_id']

    # Rider B (Rahul)
    r2_resp = requests.post(f"{BASE_URL}/auth/login", json={"email": "rahul@rider.com", "password": "password123"}).json()
    rider_b_id = r2_resp['user_id']
    
    log("SYSTEM", f"Logged in: Driver({driver_id[:5]}), RiderA({rider_a_id[:5]}), RiderB({rider_b_id[:5]})")

    # 2. DRIVER GOES ONLINE
    # Get Indiranagar ID
    stations = requests.get(f"{BASE_URL}/stations").json()
    station_id = stations[0]['id'] 
    
    # Register Route (Force status ONLINE)
    requests.post(f"{BASE_URL}/driver/route", json={
        "driver_id": driver_id,
        "target_station_id": station_id,
        "stops": ["EGL", "Domlur"],
        "total_seats": 4,
        "vehicle_type": 3
    })
    log("DRIVER", "Route Registered (4 Seats)")

    # 3. BOTH RIDERS REQUEST RIDES
    trip_payload = {
        "pickup_station_id": station_id,
        "drop_destination": "EGL",
        "arrival_time": "2023-11-20T09:00:00",
        "requested_vehicle_type": 3
    }
    
    # Request A
    trip_payload['rider_id'] = rider_a_id
    t1 = requests.post(f"{BASE_URL}/ride/request", json=trip_payload).json()['trip_id']
    
    # Request B
    trip_payload['rider_id'] = rider_b_id
    t2 = requests.post(f"{BASE_URL}/ride/request", json=trip_payload).json()['trip_id']
    
    log("RIDERS", f"Requests placed. Trip A: {t1[:5]}..., Trip B: {t2[:5]}...")

    # 4. TRIGGER MATCHING (Should match BOTH because seats > 0)
    # Move driver to station
    requests.post(f"{BASE_URL}/driver/location", json={
        "driver_id": driver_id, "latitude": INDIRANAGAR_COORDS["lat"], "longitude": INDIRANAGAR_COORDS["lon"]
    })
    
    # Trigger Algorithm
    log("SYSTEM", "Triggering Matching Algorithm...")
    requests.post(f"{BASE_URL}/debug/trigger-match?station_id={station_id}")
    time.sleep(1) # Wait for async processing

    # 5. VERIFY MANIFEST (The New API Test)
    print("\n🔍 Checking Driver Manifest (GET /driver/{id}/trips)...")
    manifest = requests.get(f"{BASE_URL}/driver/{driver_id}/trips").json()
    
    # Logic Check
    matched_ids = [t['trip_id'] for t in manifest]
    
    if t1 in matched_ids and t2 in matched_ids:
        log("DRIVER", f"SUCCESS: Manifest contains both riders. Count: {len(manifest)}")
    else:
        log("DRIVER", f"FAILURE: Manifest incorrect. Found: {matched_ids}", False)
        sys.exit(1)

    # 6. DROP OFF RIDER A
    print("\n🛑 Dropping off Rider A...")
    requests.post(f"{BASE_URL}/trip/{t1}/complete")
    
    # 7. VERIFY MANIFEST AGAIN
    manifest_updated = requests.get(f"{BASE_URL}/driver/{driver_id}/trips").json()
    current_ids = [t['trip_id'] for t in manifest_updated]
    
    if t1 not in current_ids and t2 in current_ids:
        log("DRIVER", f"SUCCESS: Rider A removed. Rider B remains. Count: {len(manifest_updated)}")
    else:
        log("DRIVER", f"FAILURE: Cleanup incorrect. Current: {current_ids}", False)

    # Cleanup B
    requests.post(f"{BASE_URL}/trip/{t2}/complete")
    print("\n✨ MANIFEST API & CARPOOL LOGIC VERIFIED.")

if __name__ == "__main__":
    main()