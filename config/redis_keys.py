"""
Redis Key Schema Definition
---------------------------
This file acts as the single source of truth for all Redis Keys 
used across the LastMile microservices.
"""

# =========================================================
# 1. GEOSPATIAL INDEX (The "Map")
# =========================================================
# Type: GEO (Sorted Set)
# Purpose: Stores the specific Lat/Long of every active driver.
# Command to Add: GEOADD driver_geo_index <lon> <lat> <driver_id>
# Command to Search: GEORADIUS driver_geo_index <lon> <lat> <radius> m
DRIVER_GEO_INDEX = "drivers:geo"


# =========================================================
# 2. DRIVER STATE (The "Metadata")
# =========================================================
# Type: HASH
# Purpose: Stores fast-access info needed for matching (seats, route).
# Format: "driver:{driver_id}:state"
# Fields:
#   - route_id: UUID
#   - vehicle_type: String (SUV, SEDAN)
#   - available_seats: Int
#   - last_updated: Timestamp (To detect stale drivers)
def get_driver_state_key(driver_id):
    return f"driver:{driver_id}:state"


# =========================================================
# 3. EXPIRY SETTINGS
# =========================================================
# If a driver app crashes or internet dies, we must remove them 
# from the map so we don't match riders to ghost drivers.
# TTL: 60 Seconds
DRIVER_TTL_SECONDS = 60