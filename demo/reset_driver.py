import requests
import time
import sys

BASE_URL = "http://localhost:8000"

# EXACT COORDINATES (Indiranagar)
LAT = 12.9784
LON = 77.6389

def log(msg):
    print(f"🔧 [FIXER] {msg}")

def main():
    print("---------------------------------------")
    print("🔄 RESETTING DRIVER STATE TO DEFAULTS")
    print("---------------------------------------")

    # 1. Login
    try:
        creds = {"email": "ramesh@driver.com", "password": "password123"}
        resp = requests.post(f"{BASE_URL}/auth/login", json=creds)
        driver_id = resp.json()['user_id']
        log(f"Logged in as Ramesh ({driver_id[:5]}...)")
    except:
        print("❌ Login Failed. Is backend running?")
        sys.exit(1)

    # 2. FORCE END PREVIOUS SHIFT (Clears Redis Seats/Route)
    requests.post(f"{BASE_URL}/driver/status", json={
        "driver_id": driver_id, "status": "OFFLINE"
    })
    log("Forced OFFLINE to clear old state.")
    time.sleep(1)

    # 3. GET STATION ID
    stations = requests.get(f"{BASE_URL}/stations").json()
    station_id = stations[0]['id'] # Indiranagar

    # 4. START FRESH SHIFT (Known Data)
    # WE ARE SETTING THE STOPS TO: "Domlur" and "EGL"
    requests.post(f"{BASE_URL}/driver/route", json={
        "driver_id": driver_id,
        "target_station_id": station_id,
        "stops": ["Domlur", "EGL"], 
        "total_seats": 4,
        "vehicle_type": 3 # SUV
    })
    log("New Shift Started. Stops: ['Domlur', 'EGL'], Seats: 4, Vehicle: SUV")

    # 5. TELEPORT TO STATION
    requests.post(f"{BASE_URL}/driver/location", json={
        "driver_id": driver_id, "latitude": LAT, "longitude": LON
    })
    log("Driver moved to Indiranagar Station.")

    # 6. TRIGGER MATCH
    log("Triggering Matcher...")
    requests.post(f"{BASE_URL}/debug/trigger-match?station_id={station_id}")
    
    print("\n✅ DRIVER IS READY.")
    print("👉 NOW: Go to your Rider App and request:")
    print("   - Pickup: Indiranagar")
    print("   - Drop:   Domlur")
    print("   - Vehicle: SUV")

if __name__ == "__main__":
    main()