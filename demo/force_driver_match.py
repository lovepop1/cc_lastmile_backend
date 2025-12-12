import requests
import sys

BASE_URL = "http://localhost:8000"

def main():
    print("🔧 FORCING DRIVER ARRIVAL & MATCH")
    
    # 1. Login Driver
    creds = {"email": "ramesh@driver.com", "password": "password123"}
    resp = requests.post(f"{BASE_URL}/auth/login", json=creds)
    driver_id = resp.json()['user_id']

    # 2. Register Generic Route (Accepts EVERYTHING)
    # We add common destinations to ensure a match
    requests.post(f"{BASE_URL}/driver/route", json={
        "driver_id": driver_id,
        "target_station_id": "b1000000-0000-0000-0000-000000000001", # Indiranagar
        "stops": ["EGL Business Park", "Domlur", "Whitefield", "Home", "Office"], 
        "total_seats": 4,
        "vehicle_type": 3 # SUV
    })
    print("✅ Driver Online (Route Registered)")

    # 3. Move to Station
    requests.post(f"{BASE_URL}/driver/location", json={
        "driver_id": driver_id, 
        "latitude": 12.9784, 
        "longitude": 77.6389
    })
    print("✅ Driver Teleported to Indiranagar")

    # 4. Trigger Matcher
    requests.post(f"{BASE_URL}/debug/trigger-match?station_id=b1000000-0000-0000-0000-000000000001")
    print("⚡ Match Triggered! Check your phone.")

if __name__ == "__main__":
    main()