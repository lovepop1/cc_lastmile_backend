import requests
import time
import sys
import psycopg2

# CONFIGURATION
BASE_URL = "http://localhost:8000"
DB_CONFIG = {
    "dbname": "driver_db",
    "user": "postgres",
    "password": "dbpassword123",
    "host": "localhost",
    "port": "5433" # Must match your kubectl port-forward
}

def log(msg, success=True):
    icon = "✅" if success else "❌"
    print(f"{icon} {msg}")

def get_db_routes(driver_id):
    """Directly query the SQL database to see what is stored."""
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        cur.execute("""
            SELECT id, status, stops 
            FROM driver_routes 
            WHERE driver_id = %s 
            ORDER BY created_at ASC
        """, (driver_id,))
        rows = cur.fetchall()
        conn.close()
        return rows
    except Exception as e:
        log(f"DB Connection Failed: {e}", False)
        sys.exit(1)

def main():
    print("🧪 STARTING DRIVER LIFECYCLE AUDIT")
    print("----------------------------------")

    # 1. LOGIN
    driver_creds = {"email": "ramesh@driver.com", "password": "password123"}
    d_resp = requests.post(f"{BASE_URL}/auth/login", json=driver_creds).json()
    driver_id = d_resp['user_id']
    
    # 2. REGISTER ROUTE A
    print("\n--- Step 1: Register Route A (Indiranagar) ---")
    req_a = {
        "driver_id": driver_id,
        "target_station_id": "b1000000-0000-0000-0000-000000000001",
        "stops": ["Route A Stop"],
        "total_seats": 4, "vehicle_type": 2
    }
    requests.post(f"{BASE_URL}/driver/route", json=req_a)
    
    # Check DB
    routes = get_db_routes(driver_id)
    # We expect the last route to be ONLINE
    if routes[-1][1] == "ONLINE" and "Route A Stop" in routes[-1][2]:
        log("Route A created and is ONLINE")
    else:
        log(f"Route A creation failed: {routes}", False)

    # 3. REGISTER ROUTE B (Should close Route A)
    print("\n--- Step 2: Register Route B (MG Road) ---")
    req_b = {
        "driver_id": driver_id,
        "target_station_id": "b2000000-0000-0000-0000-000000000002",
        "stops": ["Route B Stop"],
        "total_seats": 4, "vehicle_type": 2
    }
    requests.post(f"{BASE_URL}/driver/route", json=req_b)
    
    # Check DB again
    routes = get_db_routes(driver_id)
    # Logic: 
    # - Route A (2nd to last) should be OFFLINE
    # - Route B (last) should be ONLINE
    
    route_a = routes[-2]
    route_b = routes[-1]
    
    if route_a[1] == "OFFLINE":
        log("Cleanup Logic: Route A was correctly marked OFFLINE")
    else:
        log(f"Cleanup Failed! Route A status is {route_a[1]}", False)
        
    if route_b[1] == "ONLINE":
        log("Route B created and is ONLINE")
    else:
        log(f"Route B creation failed: {route_b[1]}", False)

    # 4. TOGGLE STATUS (Should update SQL)
    print("\n--- Step 3: Go BUSY ---")
    requests.post(f"{BASE_URL}/driver/status?driver_id={driver_id}&status=BUSY")
    
    # Check DB
    routes = get_db_routes(driver_id)
    latest_status = routes[-1][1]
    
    if latest_status == "BUSY":
        log("SQL Sync: Database correctly updated to BUSY")
    else:
        log(f"SQL Sync Failed! Database says: {latest_status}", False)

    print("\n✨ DRIVER LIFECYCLE VERIFIED.")

if __name__ == "__main__":
    main()