import sys
import os
import grpc
from concurrent import futures
import logging
from datetime import datetime

# --- PATH SETUP ---
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_dir))
sys.path.append(project_root)
sys.path.append(os.path.join(project_root, "services", "generated"))
# ------------------

from services.generated import trip_pb2, trip_pb2_grpc, common_pb2
from services.common.db import DBConnection

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("TripService")

class TripService(trip_pb2_grpc.TripServiceServicer):
    
    def __init__(self):
        self.db = DBConnection(db_name="trip_db")

    def CreateTrip(self, request, context):
        print(f"DEBUG: Request received for Rider {request.rider_id}", flush=True)
        
        # Safe Enum Mapping
        vehicle_map = {
            0: "ANY", 1: "HATCHBACK", 2: "SEDAN_AC", 
            3: "SUV", 4: "LUXURY", 5: "VAN", 6: "AUTO"
        }
        veh_type = vehicle_map.get(request.requested_vehicle_type, "ANY")

        try:
            print(f"DEBUG: Attempting Insert... Vehicle: {veh_type}", flush=True)
            query = """
                INSERT INTO trips 
                (rider_id, pickup_station_id, drop_destination, rider_arrival_time, requested_vehicle_type, status)
                VALUES (%s, %s, %s, %s, %s, 'REQUESTED')
                RETURNING id;
            """
            result = self.db.execute_query(
                query,
                (
                    request.rider_id, 
                    request.pickup_station_id, 
                    request.drop_destination, 
                    request.arrival_time,
                    veh_type
                ),
                fetch_one=True,
                commit=True
            )
            
            # Safety check for db.py return value
            if not result or 'id' not in result:
                raise Exception(f"DB returned invalid result: {result}")

            trip_id = str(result['id'])
            print(f"DEBUG: Insert Success. Trip ID: {trip_id}", flush=True)
            return trip_pb2.CreateTripResponse(trip_id=trip_id)

        except Exception as e:
            print(f"❌ CRITICAL ERROR in CreateTrip: {e}", flush=True)
            import traceback
            traceback.print_exc()
            context.set_code(grpc.StatusCode.INTERNAL)
            context.set_details(str(e))
            return trip_pb2.CreateTripResponse()

    # ------------------------------------------------
    # 2. UPDATE MATCH (Matching Service Links Driver)
    # ------------------------------------------------
    def UpdateTripMatch(self, request, context):
        try:
            query = "UPDATE trips SET driver_id = %s, status = 'MATCHED', matched_at = CURRENT_TIMESTAMP WHERE id = %s"
            self.db.execute_query(query, (request.driver_id, request.trip_id), commit=True)
            return common_pb2.StatusResponse(success=True)
        except Exception as e:
            return common_pb2.StatusResponse(success=False, message=str(e))

    # ------------------------------------------------
    # 3. GET TRIP DETAILS (Polling status)
    # ------------------------------------------------
    def GetTrip(self, request, context):
        query = "SELECT id, status, driver_id, pickup_station_id FROM trips WHERE id = %s"
        row = self.db.execute_query(query, (request.trip_id,), fetch_one=True)
        if row:
            d_id = str(row['driver_id']) if row['driver_id'] else ""
            return trip_pb2.TripDetails(trip_id=str(row['id']), status=row['status'], driver_id=d_id, pickup_station_id=str(row['pickup_station_id']))
        return trip_pb2.TripDetails()
        
    # Add to TripService class
    def CompleteTrip(self, request, context):
        try:
            self.db.execute_query("UPDATE trips SET status = 'COMPLETED' WHERE id = %s", (request.trip_id,), commit=True)
            return common_pb2.StatusResponse(success=True)
        except Exception as e:
            return common_pb2.StatusResponse(success=False, message=str(e))
        
    # Add inside TripService class
    def CancelTrip(self, request, context):
        try:
            self.db.execute_query("UPDATE trips SET status = 'CANCELLED' WHERE id = %s", (request.trip_id,), commit=True)
            return common_pb2.StatusResponse(success=True)
        except Exception as e:
            return common_pb2.StatusResponse(success=False, message=str(e))
        
    # ------------------------------------------------
    # 6. GET DRIVER MANIFEST (Who is in my car?)
    # ------------------------------------------------
    def GetDriverTrips(self, request, context):
        try:
            query = "SELECT id, rider_id, drop_destination, status, pickup_station_id FROM trips WHERE driver_id = %s AND status IN ('MATCHED', 'IN_PROGRESS')"
            rows = self.db.execute_query(query, (request.driver_id,))
            resp = trip_pb2.DriverTripsResponse()
            for r in rows:
                resp.trips.append(trip_pb2.TripSummary(trip_id=str(r['id']), rider_id=str(r['rider_id']), drop_destination=r['drop_destination'], status=r['status'], pickup_station_id=str(r['pickup_station_id'])))
            return resp
        except Exception as e:
            return trip_pb2.DriverTripsResponse()
        
    # ------------------------------------------------
    # 7. START RIDE (Bulk Update to IN_PROGRESS)
    # ------------------------------------------------
    def StartRide(self, request, context):
        try:
            query = "UPDATE trips SET status = 'IN_PROGRESS' WHERE driver_id = %s AND status = 'MATCHED'"
            self.db.execute_query(query, (request.driver_id,), commit=True)
            return common_pb2.StatusResponse(success=True)
        except Exception as e:
            return common_pb2.StatusResponse(success=False, message=str(e))

def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    trip_pb2_grpc.add_TripServiceServicer_to_server(TripService(), server)
    port = "50054"
    server.add_insecure_port(f'[::]:{port}')
    print(f"✅ Trip Service started on port {port}", flush=True)
    server.start()
    server.wait_for_termination()

if __name__ == '__main__':
    serve()