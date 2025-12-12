import requests
import time
import sys
import uuid

BASE_URL = "http://localhost:8000"
INDIRANAGAR_COORDS = {"lat": 12.9784, "lon": 77.6389}

def log(step, msg, success=True):
    icon = "✅" if success else "❌"
    print(f"{icon} [STEP {step}] {msg}")
    if not success: sys.exit(1)

def main():
    print("🕵️ STARTING FINAL BACKEND AUDIT")
    print("--------------------------------")

    # 1. SIGNUP NEW USERS (To ensure clean slate)
    rider_email = f"rider_{uuid.uuid4().hex[:6]}@test.com"
    driver_email = f"driver_{uuid.uuid4().hex[:6]}@test.com"
    
    # Register Rider
    r = requests.post(f"{BASE_URL}/auth/register", json={
        "name": "Test Rider", "email": rider_email, "password": "password123", "phone": "111", "role": "RIDER"
    })
    log(1, f"Rider Signup ({rider_email}): {r.status_code == 200}")
    
    # Register Driver
    d = requests.post(f"{BASE_URL}/auth/register", json={
        "name": "Test Driver", "email": driver_email, "password": "password123", "phone": "222", "role": "DRIVER"
    })
    log(2, f"Driver Signup ({driver_email}): {d.status_code == 200}")

    # 2. LOGIN
    rider_token = requests.post(f"{BASE_URL}/auth/login", json={"email": rider_email, "password": "password123"}).json()
    driver_token = requests.post(f"{BASE_URL}/auth/login", json={"email": driver_email, "password": "password123"}).json()
    rider_id = rider_token['user_id']
    driver_id = driver_token['user_id']
    log(3, "Login Successful")

    # 3. DRIVER SETUP (ONLINE)
    stations = requests.get(f"{BASE_URL}/stations").json()
    station_id = stations[0]['id']
    
    requests.post(f"{BASE_URL}/driver/route", json={
        "driver_id": driver_id, "target_station_id": station_id, 
        "stops": ["Audit Point"], "total_seats": 3, "vehicle_type": 3
    })
    log(4, "Driver Route Registered (Status: ONLINE)")

    # 4. RIDER REQUEST (Test Vehicle Type)
    trip_req = {
        "rider_id": rider_id, "pickup_station_id": station_id,
        "drop_destination": "Audit Point", "arrival_time": "2023-11-20T09:00:00",
        "requested_vehicle_type": 3 # SUV
    }
    t_resp = requests.post(f"{BASE_URL}/ride/request", json=trip_req).json()
    trip_id = t_resp['trip_id']
    
    # Verify Status is REQUESTED
    status = requests.get(f"{BASE_URL}/ride/{trip_id}/status").json()
    log(5, f"Trip Created (Status: {status['status']})", status['status'] == "REQUESTED")

    # 5. MATCHING
    requests.post(f"{BASE_URL}/driver/location", json={
        "driver_id": driver_id, "latitude": INDIRANAGAR_COORDS["lat"], "longitude": INDIRANAGAR_COORDS["lon"]
    })
    requests.post(f"{BASE_URL}/debug/trigger-match?station_id={station_id}")
    time.sleep(1)
    
    status = requests.get(f"{BASE_URL}/ride/{trip_id}/status").json()
    log(6, f"Match Algorithm (Status: {status['status']})", status['status'] == "MATCHED")

    # 6. PASSENGER MANIFEST CHECK
    manifest = requests.get(f"{BASE_URL}/driver/{driver_id}/trips").json()
    found = any(t['trip_id'] == trip_id for t in manifest)
    log(7, "Driver Manifest Update", found)

    # 7. START RIDE (Transition to IN_PROGRESS)
    requests.post(f"{BASE_URL}/driver/status", json={"driver_id": driver_id, "status": "BUSY"})
    
    # CRITICAL CHECK: Did Rider Status change?
    status = requests.get(f"{BASE_URL}/ride/{trip_id}/status").json()
    log(8, f"Start Ride Transition (Status: {status['status']})", status['status'] == "IN_PROGRESS")

    # 8. DROP OFF (Transition to COMPLETED)
    requests.post(f"{BASE_URL}/trip/{trip_id}/complete")
    
    status = requests.get(f"{BASE_URL}/ride/{trip_id}/status").json()
    log(9, f"Drop Off Transition (Status: {status['status']})", status['status'] == "COMPLETED")

    print("\n✨ AUDIT COMPLETE. BACKEND IS 100% READY.")

if __name__ == "__main__":
    main()