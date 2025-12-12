import sys
import os
import grpc
from concurrent import futures
import logging

# --- PATH SETUP (Standard Fix) ---
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_dir))
sys.path.append(project_root)
sys.path.append(os.path.join(project_root, "services", "generated"))
# ---------------------------------

from services.generated import station_pb2, station_pb2_grpc, common_pb2
from services.common.db import DBConnection

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("StationService")

class StationService(station_pb2_grpc.StationServiceServicer):
    
    def __init__(self):
        # Connect to station_db
        self.db = DBConnection(db_name="station_db")

    def GetAllStations(self, request, context):
        logger.info("Fetching all stations...")
        
        # PostGIS Magic: Extract Lat/Lon from the Geography column
        # ST_X = Longitude, ST_Y = Latitude
        query = """
            SELECT 
                id, 
                name, 
                ST_X(location::geometry) as lon, 
                ST_Y(location::geometry) as lat 
            FROM stations;
        """
        
        try:
            rows = self.db.execute_query(query)
            response = station_pb2.StationList()
            
            for row in rows:
                station_data = station_pb2.StationData(
                    id=str(row['id']),
                    name=row['name'],
                    location=common_pb2.Location(
                        latitude=row['lat'],
                        longitude=row['lon']
                    )
                )
                response.stations.append(station_data)
                
            return response
            
        except Exception as e:
            logger.error(f"Error fetching stations: {e}")
            context.set_code(grpc.StatusCode.INTERNAL)
            context.set_details('Database error')
            return station_pb2.StationList()

    def GetStation(self, request, context):
        logger.info(f"Fetching station: {request.station_id}")
        
        query = """
            SELECT 
                id, 
                name, 
                ST_X(location::geometry) as lon, 
                ST_Y(location::geometry) as lat 
            FROM stations
            WHERE id = %s;
        """
        
        row = self.db.execute_query(query, (request.station_id,), fetch_one=True)
        
        if row:
            return station_pb2.StationData(
                id=str(row['id']),
                name=row['name'],
                location=common_pb2.Location(
                    latitude=row['lat'],
                    longitude=row['lon']
                )
            )
        else:
            context.set_code(grpc.StatusCode.NOT_FOUND)
            context.set_details('Station not found')
            return station_pb2.StationData()

def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    station_pb2_grpc.add_StationServiceServicer_to_server(StationService(), server)
    
    # Listen on Port 50052
    port = "50052"
    server.add_insecure_port(f'[::]:{port}')
    logger.info(f"✅ Station Service started on port {port}")
    server.start()
    server.wait_for_termination()

if __name__ == '__main__':
    serve()