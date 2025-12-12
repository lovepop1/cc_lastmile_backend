import sys
import os
import grpc
from concurrent import futures
import logging
import json

# --- PATH SETUP ---
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_dir))
sys.path.append(project_root)
sys.path.append(os.path.join(project_root, "services", "generated"))
# ------------------

from services.generated import matching_pb2, matching_pb2_grpc, trip_pb2, trip_pb2_grpc, common_pb2
from services.generated import notification_pb2, notification_pb2_grpc
from services.common.db import DBConnection
from services.common.redis_client import get_redis_client
from config.redis_keys import DRIVER_GEO_INDEX, get_driver_state_key

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("MatchingService")

class MatchingService(matching_pb2_grpc.MatchingServiceServicer):
    
    def __init__(self):
        self.trip_db = DBConnection(db_name="trip_db")
        
        # Initialize Redis (might be None if startup race condition occurs)
        self.redis = get_redis_client()
        
        # 1. Trip Service Client
        trip_host = os.getenv('TRIP_SERVICE_HOST', 'localhost:50054')
        self.trip_channel = grpc.insecure_channel(trip_host)
        self.trip_stub = trip_pb2_grpc.TripServiceStub(self.trip_channel)

        # 2. Notification Service Client
        notif_host = os.getenv('NOTIFICATION_SERVICE_HOST', 'localhost:50056')
        self.notif_channel = grpc.insecure_channel(notif_host)
        self.notif_stub = notification_pb2_grpc.NotificationServiceStub(self.notif_channel)

    def TriggerMatch(self, request, context):
        # FAILSAFE: Reconnect to Redis if it failed at startup
        if not self.redis:
            self.redis = get_redis_client()
            if not self.redis:
                logger.error("❌ Redis unavailable")
                return common_pb2.StatusResponse(success=False, message="Redis unavailable")

        station_id = request.station_id
        logger.info(f"🤖 Triggering Match Algorithm for Station: {station_id}")
        
        pending_trips = self._get_pending_trips(station_id)
        if not pending_trips:
            return common_pb2.StatusResponse(success=True, message="No pending trips")
            
        station_loc = self._get_station_location(station_id)
        if not station_loc: 
            return common_pb2.StatusResponse(success=False, message="Station location not found")

        # Find drivers within 2km (2000m)
        try:
            nearby_drivers = self.redis.georadius(
                DRIVER_GEO_INDEX, 
                longitude=station_loc['lon'], latitude=station_loc['lat'], 
                radius=2000, unit='m'
            )
        except Exception as e:
            logger.error(f"Redis GEORADIUS failed: {e}")
            return common_pb2.StatusResponse(success=False, message=str(e))
        
        matches_made = 0
        
        for trip in pending_trips:
            for driver_id in nearby_drivers:
                if self._check_compatibility(trip, driver_id):
                    logger.info(f"🎉 MATCH FOUND: Trip {trip['id']} <--> Driver {driver_id}")
                    
                    try:
                        # A. Update Trip DB
                        self.trip_stub.UpdateTripMatch(trip_pb2.MatchUpdate(
                            trip_id=str(trip['id']),
                            driver_id=driver_id
                        ))
                        
                        # B. Decrement Seats
                        self._decrement_seats(driver_id)

                        # --- C. SEND NOTIFICATIONS ---
                        
                        # 1. Notify Rider
                        try:
                            self.notif_stub.SendNotification(notification_pb2.NotificationRequest(
                                user_id=str(trip['rider_id']), 
                                message=f"MATCH FOUND: Driver {driver_id} is arriving!"
                            ))
                        except:
                            logger.warning(f"Failed to notify rider {trip['rider_id']}")

                        # 2. Notify Driver
                        try:
                            self.notif_stub.SendNotification(notification_pb2.NotificationRequest(
                                user_id=driver_id,
                                message=f"NEW PASSENGER: Pickup at Station"
                            ))
                        except:
                            logger.warning(f"Failed to notify driver {driver_id}")
                        
                        matches_made += 1
                        break 
                    except grpc.RpcError as e:
                        logger.error(f"Failed to match: {e}")

        return common_pb2.StatusResponse(success=True, message=f"Matches made: {matches_made}")

    # --- HELPERS ---

    def _get_pending_trips(self, station_id):
        query = """
            SELECT id, rider_id, drop_destination, requested_vehicle_type 
            FROM trips 
            WHERE pickup_station_id = %s AND status = 'REQUESTED'
        """
        return self.trip_db.execute_query(query, (station_id,))
    
    def _get_station_location(self, station_id):
        db = DBConnection(db_name="station_db")
        query = "SELECT ST_X(location::geometry) as lon, ST_Y(location::geometry) as lat FROM stations WHERE id=%s"
        return db.execute_query(query, (station_id,), fetch_one=True)

    def _check_compatibility(self, trip, driver_id):
        # 1. Fetch State
        state_key = get_driver_state_key(driver_id)
        driver_state = self.redis.hgetall(state_key)
        
        logger.info(f"🔍 CHECKING DRIVER {driver_id} FOR TRIP {trip['id']}")
        
        if not driver_state:
            logger.error(f"   ❌ Driver State Missing in Redis for {state_key}")
            return False

        # 2. Check Status
        status = driver_state.get('status', 'OFFLINE')
        if status != 'ONLINE':
            logger.info(f"   ❌ Status Mismatch: Driver is {status}")
            return False
        
        # 3. Check Seats
        seats = int(driver_state.get('available_seats', 0))
        if seats <= 0:
            logger.info(f"   ❌ Seats Full: {seats} available")
            return False

        # 4. Check Vehicle Type (CRITICAL DEBUG HERE)
        # Note: We cast both to strings to ensure '3' == 3 works
        req_vehicle = str(trip.get('requested_vehicle_type', ''))
        driver_vehicle = str(driver_state.get('vehicle_type', ''))
        
        # If request is specific (not 0/empty), check it
        if req_vehicle and req_vehicle != "0" and req_vehicle != "None":
            if req_vehicle != driver_vehicle:
                logger.info(f"   ❌ Vehicle Mismatch: Rider wanted '{req_vehicle}' vs Driver '{driver_vehicle}'")
                return False

        # 5. Check Destination
        stops_json = driver_state.get('stops', '[]')
        drop_dest = trip['drop_destination']
        try:
            stops = json.loads(stops_json)
            if drop_dest not in stops:
                logger.info(f"   ❌ Destination Mismatch: '{drop_dest}' NOT IN {stops}")
                return False
        except Exception as e:
            logger.error(f"   ❌ JSON Error parsing stops: {e}")
            return False
            
        logger.info("   ✅ COMPATIBLE!")
        return True

    def _decrement_seats(self, driver_id):
        state_key = get_driver_state_key(driver_id)
        self.redis.hincrby(state_key, "available_seats", -1)

def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    matching_pb2_grpc.add_MatchingServiceServicer_to_server(MatchingService(), server)
    
    port = "50055"
    server.add_insecure_port(f'[::]:{port}')
    logger.info(f"✅ Matching Service started on port {port}")
    server.start()
    server.wait_for_termination()

if __name__ == '__main__':
    serve()