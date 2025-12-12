import grpc
import sys
import os
sys.path.append(os.path.abspath('.'))
sys.path.append(os.path.abspath('services/generated'))
from services.generated import trip_pb2, trip_pb2_grpc

channel = grpc.insecure_channel('localhost:50054')
stub = trip_pb2_grpc.TripServiceStub(channel)

try:
    resp = stub.CreateTrip(trip_pb2.CreateTripRequest(
        rider_id="test_rider",
        pickup_station_id="test_station",
        drop_destination="Debug Point",
        arrival_time="2023-01-01",
        requested_vehicle_type=3
    ))
    print(f"Success! Trip ID: {resp.trip_id}")
except Exception as e:
    print(f"Failed: {e}")