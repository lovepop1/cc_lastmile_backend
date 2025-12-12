import requests
import time
import sys
import uuid
import random

BASE_URL = "http://localhost:8000"
# We target Indiranagar because our seed data has its coordinates ready
STATION_NAME = "Indiranagar Station" 
DESTINATION = "Domlur"

# Colors
GREEN = '\033[92m'
CYAN = '\033[96m'
RESET = '\033[0m'

def get_indiranagar_id():
    stations = requests.get(f"{BASE_URL}/stations").json()
    for s in stations:
        if STATION_NAME in s['name']:
            return s['id']
    print(f"❌ Error: {STATION_NAME} not found in DB.")
    sys.exit(1)

def create_rider(index):
    # 1. Register a fresh rider
    email = f"rider_{uuid.uuid4().hex[:4]}@test.com"
    name = f"Rider #{index}"
    
    requests.post(f"{BASE_URL}/auth/register", json={
        "name": name, "email": email, "password": "password123", 
        "phone": "999", "role": "RIDER"
    })
    
    # 2. Login
    resp = requests.post(f"{BASE_URL}/auth/login", json={"email": email, "password": "password123"})
    return resp.json()['user_id'], name

def main():
    print("---------------------------------------")
    print(f"👥 SIMULATING CROWD AT {STATION_NAME}")
    print("---------------------------------------")
    
    station_id = get_indiranagar_id()
    
    print(f"👉 PRE-REQ: Your Driver App must be ONLINE at '{STATION_NAME}'")
    print(f"👉 PRE-REQ: Your Stops must include '{DESTINATION}'")
    print(f"👉 PRE-REQ: Select Vehicle Type 'SUV'")
    
    input("\nPress Enter when your Driver App is ready/waiting...")

    # We will spawn 4 riders. 
    # If you set capacity to 3, the last one should fail to appear on your screen.
    for i in range(1, 5):
        print(f"\n[System] Spawning Rider {i}...")
        rider_id, rider_name = create_rider(i)
        
        # Request Ride
        req = {
            "rider_id": rider_id,
            "pickup_station_id": station_id,
            "drop_destination": DESTINATION,
            "arrival_time": "2025-11-25T09:00:00",
            "requested_vehicle_type": 3 # SUV
        }
        requests.post(f"{BASE_URL}/ride/request", json=req)
        print(f"{CYAN}🙋 {rider_name} requested a ride!{RESET}")
        
        # Trigger Matcher
        requests.post(f"{BASE_URL}/debug/trigger-match?station_id={station_id}")
        
        print(f"{GREEN}⚡ Matcher Triggered.{RESET} Check your phone list!")
        
        # Wait 5 seconds so you can see them appear one by one
        time.sleep(5)

    print("\n✅ Simulation Complete. If capacity was 3, you should see 3 riders.")

if __name__ == "__main__":
    main()