import requests
import time
import sys

# CONFIGURATION
BASE_URL = "http://localhost:8000"
INDIRANAGAR_COORDS = {"lat": 12.9784, "lon": 77.6389}

# Colors for pretty printing
GREEN = '\033[92m'
CYAN = '\033[96m'
YELLOW = '\033[93m'
RESET = '\033[0m'

def log(role, message):
    color = CYAN if role == "SYSTEM" else (GREEN if role == "RIDER" else YELLOW)
    print(f"{color}[{role}] {message}{RESET}")

def main():
    log("SYSTEM", "🚀 Starting LastMile Matching Simulation...")

    # ---------------------------------------------------------
    # 1. AUTHENTICATION (Login as Agents)
    # ---------------------------------------------------------
    # We use the seed users we created in SQL
    rider_creds = {"email": "anjali@rider.com", "password": "password123"}
    driver_creds = {"email": "ramesh@driver.com", "password": "password123"}

    # Login Rider
    r_resp = requests.post(f"{BASE_URL}/auth/login", json=rider_creds)
    if r_resp.status_code != 200: sys.exit("Rider Login Failed")
    rider_data = r_resp.json()
    log("RIDER", f"Logged in as Anjali ({rider_data['user_id']})")

    # Login Driver
    d_resp = requests.post(f"{BASE_URL}/auth/login", json=driver_creds)
    if d_resp.status_code != 200: sys.exit("Driver Login Failed")
    driver_data = d_resp.json()
    log("DRIVER", f"Logged in as Ramesh ({driver_data['user_id']})")

    # ---------------------------------------------------------
    # 2. SETUP (Get Station ID)
    # ---------------------------------------------------------
    # Fetch stations to find Indiranagar's ID
    stations = requests.get(f"{BASE_URL}/stations").json()
    indiranagar = next(s for s in stations if "Indiranagar" in s["name"])
    station_id = indiranagar["id"]
    log("SYSTEM", f"Target Station: Indiranagar ({station_id})")

    # ---------------------------------------------------------
    # 3. RIDER REQUESTS RIDE
    # ---------------------------------------------------------
    trip_req = {
        "rider_id": rider_data["user_id"],
        "pickup_station_id": station_id,
        "drop_destination": "EGL Business Park", # Matches Driver's Route
        "arrival_time": "2023-11-20T09:00:00",
        "requested_vehicle_type": 3 # SUV
    }
    t_resp = requests.post(f"{BASE_URL}/ride/request", json=trip_req)
    trip_id = t_resp.json()["trip_id"]
    log("RIDER", f"Requested Ride! Trip ID: {trip_id} | Status: REQUESTED")

    # ---------------------------------------------------------
    # 4. DRIVER STARTS SHIFT
    # ---------------------------------------------------------
    # Register Route
    route_req = {
        "driver_id": driver_data["user_id"],
        "target_station_id": station_id,
        "stops": ["Domlur Flyover", "EGL Business Park"],
        "total_seats": 4,
        "vehicle_type": 3 # SUV
    }
    requests.post(f"{BASE_URL}/driver/route", json=route_req)
    log("DRIVER", "Registered Route: Indiranagar -> EGL Business Park")

    # ---------------------------------------------------------
    # 5. THE MOVEMENT LOOP (Simulate GPS Updates)
    # ---------------------------------------------------------
    # Start 3km away (Lat: 12.95, Lon: 77.63) -> Move North towards 12.9784
    current_lat = 12.9500
    step_size = 0.0050 # Approx 500 meters per jump
    
    log("SYSTEM", "🎬 Action! Driver is starting to move towards station...")
    
    matched = False
    
    for i in range(10):
        if matched: break
        
        # A. Update Location
        current_lat += step_size
        requests.post(f"{BASE_URL}/driver/location", json={
            "driver_id": driver_data["user_id"],
            "latitude": current_lat,
            "longitude": INDIRANAGAR_COORDS["lon"]
        })
        log("DRIVER", f"📍 Moved to Lat: {current_lat:.4f} (Approaching...)")

        # B. Trigger Matching Algorithm (Simulating System Interval)
        # In a real app, this runs automatically. For demo, we force it.
        requests.post(f"{BASE_URL}/debug/trigger-match?station_id={station_id}")
        
        # C. Check Status
        status_resp = requests.get(f"{BASE_URL}/ride/{trip_id}/status").json()
        status = status_resp["status"]
        
        if status == "MATCHED":
            print("\n" + "="*50)
            log("SYSTEM", f"🎉 MATCH SUCCESSFUL!")
            log("SYSTEM", f"Trip matched with Driver: {status_resp['driver_id']}")
            print("="*50 + "\n")
            matched = True
        else:
            log("RIDER", f"Waiting... (Status: {status})")
            time.sleep(1) # Wait 1 second before next move

    if not matched:
        log("SYSTEM", "❌ Simulation ended without a match. (Driver passed the station?)")

if __name__ == "__main__":
    main()