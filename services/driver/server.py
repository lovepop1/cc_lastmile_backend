import sys
import os
import grpc
from concurrent import futures
import logging
import json
import time

# --- PATH SETUP ---
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_dir))
sys.path.append(project_root)
sys.path.append(os.path.join(project_root, "services", "generated"))
# ------------------

from services.generated import driver_pb2, driver_pb2_grpc, common_pb2
from services.common.db import DBConnection
from services.common.redis_client import get_redis_client
from config.redis_keys import DRIVER_GEO_INDEX, get_driver_state_key, DRIVER_TTL_SECONDS

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("DriverService")

class DriverService(driver_pb2_grpc.DriverServiceServicer):
    
    def __init__(self):
        self.db = DBConnection(db_name="driver_db")
        self.redis = get_redis_client()

    # --- HELPER: SELF-HEALING STATE ---
    def _ensure_redis_state(self, driver_id):
        """
        If Redis state is missing, reload it from the SQL Database.
        This prevents 'Zombie Drivers' (Location exists, but State is gone).
        """
        try:
            redis_key = get_driver_state_key(driver_id)
            if self.redis.exists(redis_key):
                return True # State exists, all good

            logger.warning(f"⚠️ Redis State missing for {driver_id}. Attempting Re-hydration from SQL...")

            # Fetch the most recent active route
            query = """
                SELECT id, stops, vehicle_type, total_seats, available_seats, status 
                FROM driver_routes 
                WHERE driver_id = %s 
                ORDER BY created_at DESC 
                LIMIT 1
            """
            row = self.db.execute_query(query, (driver_id,), fetch_one=True)
            
            if row:
                # Restore to Redis
                state_data = {
                    "route_id": str(row['id']),
                    "vehicle_type": row['vehicle_type'],
                    "available_seats": row['available_seats'],
                    "stops": json.dumps(row['stops']), # Postgres Array -> JSON List
                    "last_updated": time.time(),
                    "status": row['status']
                }
                self.redis.hset(redis_key, mapping=state_data)
                self.redis.expire(redis_key, DRIVER_TTL_SECONDS)
                logger.info(f"✅ State Re-hydrated for {driver_id}")
                return True
            else:
                logger.error(f"❌ No active route found in SQL for {driver_id}")
                return False
        except Exception as e:
            logger.error(f"Hydration failed: {e}")
            return False

    # ------------------------------------------------
    # 1. REGISTER ROUTE
    # ------------------------------------------------
    def RegisterRoute(self, request, context):
        logger.info(f"Registering route for Driver: {request.driver_id}")
        
        vehicle_map = {
            common_pb2.HATCHBACK: 'HATCHBACK',
            common_pb2.SEDAN_AC: 'SEDAN_AC',
            common_pb2.SUV: 'SUV',
            common_pb2.LUXURY: 'LUXURY',
            common_pb2.VAN: 'VAN',
            common_pb2.AUTO: 'AUTO'
        }
        vehicle_str = vehicle_map.get(request.vehicle_type, 'SEDAN_AC')

        try:
            # Cleanup old routes
            cleanup_query = """
                UPDATE driver_routes 
                SET status = 'OFFLINE', updated_at = CURRENT_TIMESTAMP
                WHERE driver_id = %s AND status IN ('ONLINE', 'BUSY')
            """
            self.db.execute_query(cleanup_query, (request.driver_id,), commit=True)

            # Insert new route
            query = """
                INSERT INTO driver_routes 
                (driver_id, target_station_id, stops, vehicle_type, total_seats, available_seats, status)
                VALUES (%s, %s, %s, %s, %s, %s, 'ONLINE')
                RETURNING id;
            """
            result = self.db.execute_query(
                query,
                (
                    request.driver_id,
                    request.target_station_id,
                    list(request.stops),
                    vehicle_str,
                    request.total_seats,
                    request.total_seats
                ),
                fetch_one=True,
                commit=True
            )
            route_id = str(result['id'])

            # Set Redis State
            redis_key = get_driver_state_key(request.driver_id)
            state_data = {
                "route_id": route_id,
                "vehicle_type": vehicle_str,
                "available_seats": request.total_seats,
                "stops": json.dumps(list(request.stops)),
                "last_updated": time.time(),
                "status": "ONLINE"
            }
            if self.redis:
                self.redis.hset(redis_key, mapping=state_data)
                self.redis.expire(redis_key, DRIVER_TTL_SECONDS)

            return common_pb2.StatusResponse(success=True, message=f"Route Registered: {route_id}")

        except Exception as e:
            logger.error(f"Failed to register route: {e}")
            return common_pb2.StatusResponse(success=False, message=str(e))

    # ------------------------------------------------
    # 2. UPDATE LOCATION (Now with Self-Healing)
    # ------------------------------------------------
    def UpdateLocation(self, request, context):
        if not self.redis:
            return common_pb2.StatusResponse(success=False, message="Redis unavailable")

        try:
            # A. Update Geo Index
            self.redis.geoadd(
                DRIVER_GEO_INDEX, 
                (request.location.longitude, request.location.latitude, request.driver_id)
            )

            # B. CRITICAL FIX: Ensure State Exists
            # If the driver app pings location, we ensure their State (seats, route) is also alive.
            self._ensure_redis_state(request.driver_id)
            
            # C. Refresh TTL
            state_key = get_driver_state_key(request.driver_id)
            self.redis.expire(state_key, DRIVER_TTL_SECONDS)

            return common_pb2.StatusResponse(success=True, message="Location Updated")

        except Exception as e:
            logger.error(f"Redis error: {e}")
            return common_pb2.StatusResponse(success=False, message=str(e))

    # ------------------------------------------------
    # 3. GET DRIVER LOCATION
    # ------------------------------------------------
    def GetDriverLocation(self, request, context):
        try:
            # We don't import at top level to avoid circular imports during startup sometimes
            from config.redis_keys import DRIVER_GEO_INDEX 
            
            pos = self.redis.geopos(DRIVER_GEO_INDEX, request.driver_id)
            
            if pos and pos[0]:
                return driver_pb2.LocationUpdate(
                    driver_id=request.driver_id,
                    location=common_pb2.Location(latitude=pos[0][1], longitude=pos[0][0])
                )
            else:
                context.set_code(grpc.StatusCode.NOT_FOUND)
                context.set_details("Driver location not found")
                return driver_pb2.LocationUpdate()
        except Exception as e:
            logger.error(f"Redis error: {e}")
            context.set_code(grpc.StatusCode.INTERNAL)
            context.set_details(str(e))
            return driver_pb2.LocationUpdate()

    # ------------------------------------------------
    # 4. UPDATE STATUS
    # ------------------------------------------------
    def UpdateDriverStatus(self, request, context):
        try:
            from config.redis_keys import get_driver_state_key
            
            # 1. Self-Heal first (ensure key exists before setting field)
            self._ensure_redis_state(request.driver_id)

            # 2. Update Redis
            redis_key = get_driver_state_key(request.driver_id)
            if self.redis:
                self.redis.hset(redis_key, "status", request.status)
            
            # 3. Update SQL
            status_map = { "ONLINE": "ONLINE", "BUSY": "BUSY", "OFFLINE": "OFFLINE" }
            db_status = status_map.get(request.status, 'ONLINE')
            
            query = """
                UPDATE driver_routes
                SET status = %s, updated_at = CURRENT_TIMESTAMP
                WHERE driver_id = %s 
                  AND id = (SELECT id FROM driver_routes WHERE driver_id = %s ORDER BY created_at DESC LIMIT 1)
            """
            self.db.execute_query(query, (db_status, request.driver_id, request.driver_id), commit=True)
                
            return common_pb2.StatusResponse(success=True, message="Status Updated")
        except Exception as e:
            logger.error(f"Status update failed: {e}")
            return common_pb2.StatusResponse(success=False, message=str(e))

def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    driver_pb2_grpc.add_DriverServiceServicer_to_server(DriverService(), server)
    port = "50053"
    server.add_insecure_port(f'[::]:{port}')
    logger.info(f"✅ Driver Service started on port {port}")
    server.start()
    server.wait_for_termination()

if __name__ == '__main__':
    serve()