import requests
import time
import sys

BASE_URL = "http://localhost:8000"

def log(msg):
    print(f"🚕 [DRIVER APP] {msg}")

def main():
    print("---------------------------------------")
    print("🎮 SIMULATING RIDE LIFECYCLE")
    print("---------------------------------------")

    # 1. LOGIN DRIVER
    driver_creds = {"email": "ramesh@driver.com", "password": "password123"}
    try:
        resp = requests.post(f"{BASE_URL}/auth/login", json=driver_creds)
        driver_data = resp.json()
        driver_id = driver_data['user_id']
        log(f"Ramesh ({driver_id[:5]}...) is logged in.")
    except Exception:
        print("❌ Login Failed. Make sure backend is running.")
        sys.exit(1)

    # 2. CHECK PASSENGER MANIFEST
    # We need to find YOUR trip ID to drop you off
    log("Checking Passenger List...")
    manifest = requests.get(f"{BASE_URL}/driver/{driver_id}/trips").json()
    
    if not manifest:
        print("❌ No passengers found! Did you request a ride?")
        sys.exit(1)

    # Pick the first passenger (You)
    your_trip = manifest[0]
    trip_id = your_trip['trip_id']
    log(f"Found Passenger! Trip ID: {trip_id[:8]}...")
    log(f"Destination: {your_trip['destination']}")

    # 3. START THE RIDE (Go BUSY)
    print("\n--- 🟢 ACTION: STARTING RIDE ---")
    print("👉 Watch your phone. Status should change to 'IN PROGRESS' (or stay on map).")
    
    requests.post(f"{BASE_URL}/driver/status", json={
        "driver_id": driver_id, 
        "status": "BUSY"
    })
    log("Driver clicked 'Start Ride'. Status is now BUSY.")

    # 4. SIMULATE DRIVING TIME
    print("\n⏳ Driving to destination... (Waiting 10 seconds)")
    for i in range(10, 0, -1):
        print(f"{i}...", end=" ", flush=True)
        time.sleep(1)
    print("\n")

    # 5. DROP OFF
    print("--- 🔴 ACTION: DROP OFF ---")
    print("👉 Watch your phone. You should see the 'Arrived' Modal now.")
    
    requests.post(f"{BASE_URL}/trip/{trip_id}/complete")
    log("Driver clicked 'Drop Off'. Trip Marked COMPLETED.")

    print("\n✅ Journey Finished.")

if __name__ == "__main__":
    main()