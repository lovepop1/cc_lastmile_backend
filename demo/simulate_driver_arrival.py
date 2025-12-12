import requests
import time
import sys

# CONFIGURATION
BASE_URL = "http://localhost:8000"
# Coordinates for Indiranagar Station (matches your DB Seed)
INDIRANAGAR_COORDS = {"lat": 12.9784, "lon": 77.6389}

def log(msg):
    print(f"🚕 [DRIVER BOT] {msg}")

def main():
    print("---------------------------------------")
    print("🎮 SIMULATING DRIVER ARRIVAL FOR DEMO")
    print("---------------------------------------")

    # 1. LOGIN DRIVER (Ramesh)
    driver_creds = {"email": "ramesh@driver.com", "password": "password123"}
    try:
        resp = requests.post(f"{BASE_URL}/auth/login", json=driver_creds)
        if resp.status_code != 200:
            print("❌ Driver Login Failed")
            sys.exit(1)
        driver_data = resp.json()
        driver_id = driver_data['user_id']
        log(f"Ramesh ({driver_id[:5]}...) is waking up.")
    except Exception as e:
        print(f"❌ Connection Error: {e}")
        sys.exit(1)

    # 2. GET STATION ID
    stations = requests.get(f"{BASE_URL}/stations").json()
    # Find Indiranagar
    target_station = next((s for s in stations if "Indiranagar" in s['name']), stations[0])
    log(f"Targeting Station: {target_station['name']}")

    # 3. REGISTER ROUTE (This puts the driver ONLINE)
    route_req = {
        "driver_id": driver_id,
        "target_station_id": target_station['id'],
        "stops": ["EGL Business Park", "Domlur"],
        "total_seats": 4,
        "vehicle_type": 3
    }
    requests.post(f"{BASE_URL}/driver/route", json=route_req)
    log("Shift Started. Status: ONLINE")

    # 4. MOVE DRIVER TO STATION (The "Arrival")
    # We send the exact coordinates of the station to ensure they are inside the 2km radius
    requests.post(f"{BASE_URL}/driver/location", json={
        "driver_id": driver_id, 
        "latitude": target_station['lat'], 
        "longitude": target_station['lon']
    })
    log(f"Teleported to {target_station['name']} coordinates.")

    # 5. TRIGGER THE MATCHING ALGORITHM
    log("Triggering System Matcher...")
    # This forces the backend to check for riders NOW
    requests.post(f"{BASE_URL}/debug/trigger-match?station_id={target_station['id']}")

    print("\n✅ DONE! Look at your phone screen now.")

if __name__ == "__main__":
    main()