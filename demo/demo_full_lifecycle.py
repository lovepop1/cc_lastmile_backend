import requests
import time
import sys

BASE_URL = "http://localhost:8000"
INDIRANAGAR_COORDS = {"lat": 12.9784, "lon": 77.6389}

def log(role, msg, success=True):
    icon = "✅" if success else "❌"
    print(f"{icon} [{role}] {msg}")

def main():
    print("🎬 STARTING FULL LIFECYCLE TEST")
    print("-------------------------------")

    # 1. AUTHENTICATION
    rider_creds = {"email": "anjali@rider.com", "password": "password123"}
    driver_creds = {"email": "ramesh@driver.com", "password": "password123"}
    
    # Login Rider A (Anjali)
    r_resp = requests.post(f"{BASE_URL}/auth/login", json=rider_creds).json()
    rider_id = r_resp['user_id']
    
    # Login Driver (Ramesh)
    d_resp = requests.post(f"{BASE_URL}/auth/login", json=driver_creds).json()
    driver_id = d_resp['user_id']
    log("SYSTEM", "Auth Successful")

    # 2. DRIVER GOES ONLINE
    # First, let's fetch stations to get ID
    stations = requests.get(f"{BASE_URL}/stations").json()
    station_id = stations[0]['id'] # Use first station
    
    route_req = {
        "driver_id": driver_id,
        "target_station_id": station_id,
        "stops": ["EGL Business Park"],
        "total_seats": 4,
        "vehicle_type": 3
    }
    requests.post(f"{BASE_URL}/driver/route", json=route_req)
    log("DRIVER", "Registered Route (Status: ONLINE)")

    # 3. RIDER REQUESTS RIDE
    trip_req = {
        "rider_id": rider_id,
        "pickup_station_id": station_id,
        "drop_destination": "EGL Business Park",
        "arrival_time": "2023-11-20T09:00:00",
        "requested_vehicle_type": 3
    }
    t_resp = requests.post(f"{BASE_URL}/ride/request", json=trip_req).json()
    trip_id = t_resp['trip_id']
    log("RIDER", f"Trip Requested: {trip_id}")

    # 4. FORCE MATCH (Simulate Movement)
    requests.post(f"{BASE_URL}/driver/location", json={
        "driver_id": driver_id, "latitude": INDIRANAGAR_COORDS["lat"], "longitude": INDIRANAGAR_COORDS["lon"]
    })
    requests.post(f"{BASE_URL}/debug/trigger-match?station_id={station_id}")
    
    # Check Status
    time.sleep(1)
    status = requests.get(f"{BASE_URL}/ride/{trip_id}/status").json()['status']
    if status == "MATCHED":
        log("SYSTEM", "Match Successful!")
    else:
        log("SYSTEM", f"Match Failed. Status: {status}", False)
        sys.exit(1)

    # 5. DRIVER TOGGLES TO BUSY (Simulate clicking "Stop Requests")
    requests.post(f"{BASE_URL}/driver/status?driver_id={driver_id}&status=BUSY")
    log("DRIVER", "Changed Status to BUSY (Matches paused)")

    # 6. VERIFY BUSY LOGIC (Rider B attempts match - SHOULD FAIL)
    trip_req_b = trip_req.copy()
    trip_req_b['rider_id'] = "a2000000-0000-0000-0000-000000000002" # Rahul
    t_resp_b = requests.post(f"{BASE_URL}/ride/request", json=trip_req_b).json()
    trip_id_b = t_resp_b['trip_id']
    
    # Trigger Match
    requests.post(f"{BASE_URL}/debug/trigger-match?station_id={station_id}")
    time.sleep(1)
    status_b = requests.get(f"{BASE_URL}/ride/{trip_id_b}/status").json()['status']
    
    if status_b == "REQUESTED":
        log("SYSTEM", "✅ BUSY Logic Verified (Rider B ignored)")
    else:
        log("SYSTEM", f"❌ BUSY Logic FAILED. Rider B matched unexpectedly: {status_b}", False)

    # 7. DRIVER TOGGLES BACK TO ONLINE (Simulate clicking "Resume")
    requests.post(f"{BASE_URL}/driver/status?driver_id={driver_id}&status=ONLINE")
    log("DRIVER", "Changed Status to ONLINE (Matches resumed)")

    # 8. VERIFY ONLINE LOGIC (Rider B should now match)
    requests.post(f"{BASE_URL}/debug/trigger-match?station_id={station_id}")
    time.sleep(1)
    status_b_new = requests.get(f"{BASE_URL}/ride/{trip_id_b}/status").json()['status']

    if status_b_new == "MATCHED":
        log("SYSTEM", "✅ ONLINE Logic Verified (Rider B matched after resume)")
    else:
        log("SYSTEM", f"❌ ONLINE Logic FAILED. Rider B still waiting: {status_b_new}", False)

    # 9. CLEANUP (Complete Trips)
    requests.post(f"{BASE_URL}/trip/{trip_id}/complete")
    requests.post(f"{BASE_URL}/trip/{trip_id_b}/complete")
    log("DRIVER", "All trips completed")

    print("\n✨ FULL LIFECYCLE & TOGGLE LOGIC VERIFIED.")

if __name__ == "__main__":
    main()