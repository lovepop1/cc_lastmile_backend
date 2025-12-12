import requests
import sys
import json

BASE_URL = "http://localhost:8000"

def main():
    print("🔍 DEBUGGING DRIVER STATE")
    print("-----------------------")

    # 1. Login to get ID
    creds = {"email": "ramesh@driver.com", "password": "password123"}
    try:
        resp = requests.post(f"{BASE_URL}/auth/login", json=creds)
        driver_id = resp.json()['user_id']
        print(f"✅ Driver ID: {driver_id}")
    except:
        print("❌ Could not login as Ramesh. Check DB.")
        sys.exit(1)

    # 2. Check Location in Gateway
    try:
        loc_resp = requests.get(f"{BASE_URL}/driver/{driver_id}/location")
        if loc_resp.status_code == 200:
            loc = loc_resp.json()
            print(f"✅ Location in Redis: Lat={loc['latitude']}, Lon={loc['longitude']}")
            
            # Check distance to Indiranagar (12.9784)
            diff = abs(loc['latitude'] - 12.9784)
            if diff < 0.005:
                print("   -> Distance: Perfect (At Station)")
            else:
                print(f"   -> ⚠️ TOO FAR AWAY! Diff is {diff}. Match will fail.")
        else:
            print("❌ Driver NOT FOUND in Redis Location Index. (App didn't send ping?)")
    except Exception as e:
        print(f"❌ Error checking location: {e}")

    # 3. Check Manifest
    try:
        trips = requests.get(f"{BASE_URL}/driver/{driver_id}/trips").json()
        print(f"📋 Current Passengers: {len(trips)}")
        for t in trips:
            print(f"   - {t['rider_id']} ({t['status']}) -> {t['destination']}")
    except:
        print("❌ Could not fetch trips.")

if __name__ == "__main__":
    main()