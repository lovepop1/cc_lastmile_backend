import sys
import os
import grpc
from fastapi import FastAPI, HTTPException, status
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import logging
import json

# --- PATH SETUP ---
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_dir))
sys.path.append(project_root)
sys.path.append(os.path.join(project_root, "services", "generated"))
# ------------------

from services.generated import (
    user_pb2, user_pb2_grpc,
    station_pb2, station_pb2_grpc,
    driver_pb2, driver_pb2_grpc,
    rider_pb2, rider_pb2_grpc,
    trip_pb2, trip_pb2_grpc,
    notification_pb2, notification_pb2_grpc,
    matching_pb2, matching_pb2_grpc,
    common_pb2
)

# Initialize FastAPI
app = FastAPI(title="LastMile Gateway")

# Enable CORS (Allows your Frontend to talk to this API)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("Gateway")

# --- gRPC CHANNELS ---
# For local dev, we point to specific ports. 
# In K8s, these will be Env Vars pointing to Service DNS names.
# --- gRPC CHANNELS ---
# We use os.getenv to read K8s DNS names, defaulting to localhost for local dev
CHANNELS = {
    "user": os.getenv("USER_SERVICE_HOST", "localhost:50051"),
    "station": os.getenv("STATION_SERVICE_HOST", "localhost:50052"),
    "driver": os.getenv("DRIVER_SERVICE_HOST", "localhost:50053"),
    "trip": os.getenv("TRIP_SERVICE_HOST", "localhost:50054"),
    "notification": os.getenv("NOTIFICATION_SERVICE_HOST", "localhost:50056")
}
# --- STUBS ---
user_stub = user_pb2_grpc.UserServiceStub(grpc.insecure_channel(CHANNELS["user"]))
station_stub = station_pb2_grpc.StationServiceStub(grpc.insecure_channel(CHANNELS["station"]))
driver_stub = driver_pb2_grpc.DriverServiceStub(grpc.insecure_channel(CHANNELS["driver"]))
trip_stub = trip_pb2_grpc.TripServiceStub(grpc.insecure_channel(CHANNELS["trip"]))
rider_stub = rider_pb2_grpc.RiderServiceStub(grpc.insecure_channel(CHANNELS["trip"])) # Note: Rider service functions are often logically in Trip or separate. 
matching_stub = matching_pb2_grpc.MatchingServiceStub(grpc.insecure_channel(os.getenv("MATCHING_SERVICE_HOST", "localhost:50055")))
# Correction: We defined RiderService in rider.proto. Wait, did we implement services/rider/server.py? 
# CHECK: We implemented User, Station, Driver, Trip, Matching, Notification.
# We missed implementing 'RiderService' explicitly because its logic overlaps heavily with Trip.
# Let's point Rider calls to the Trip Service for now or implement the missing Rider logic. 
# Actually, looking back at Phase 4 steps, Step 4 covered Trip Service. 
# We skipped a dedicated 'Rider Service' implementation file because RequestRide is usually handled there.
# Let's assume for this Gateway that we will route Ride Requests to the Trip Service 
# OR we need to quickly create services/rider/server.py.
# DESIGN DECISION: To keep it simple, we will route 'RequestRide' to a new method in this Gateway 
# that calls CreateTrip directly on the Trip Service.

notification_stub = notification_pb2_grpc.NotificationServiceStub(grpc.insecure_channel(CHANNELS["notification"]))


# --- DATA MODELS (JSON INPUTS) ---
class LoginRequest(BaseModel):
    email: str
    password: str

class RegisterRequest(BaseModel):
    name: str
    email: str
    password: str
    role: str # RIDER or DRIVER
    phone: str

class LocationUpdate(BaseModel):
    driver_id: str
    latitude: float
    longitude: float

class RouteRequest(BaseModel):
    driver_id: str
    target_station_id: str
    stops: List[str]
    total_seats: int
    vehicle_type: int # 1=Hatchback, 2=Sedan...

class RideRequestModel(BaseModel):
    rider_id: str
    pickup_station_id: str
    drop_destination: str
    arrival_time: str # ISO String
    requested_vehicle_type: int

class DriverStatusUpdate(BaseModel):
    driver_id: str
    status: str

# --- API ROUTES ---

@app.get("/")
def health_check():
    return {"status": "Gateway Online"}

# 1. AUTH
@app.post("/auth/register")
def register(req: RegisterRequest):
    role_enum = common_pb2.RIDER if req.role.upper() == "RIDER" else common_pb2.DRIVER
    try:
        resp = user_stub.Register(user_pb2.RegisterRequest(
            name=req.name, email=req.email, password=req.password,
            role=role_enum, phone=req.phone
        ))
        return {"success": resp.success, "user_id": resp.user_id}
    except grpc.RpcError as e:
        raise HTTPException(status_code=500, detail=e.details())

@app.post("/auth/login")
def login(req: LoginRequest):
    try:
        resp = user_stub.Login(user_pb2.LoginRequest(email=req.email, password=req.password))
        if not resp.token:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        return {"token": resp.token, "user_id": resp.user_id, "role": resp.role}
    except grpc.RpcError as e:
        raise HTTPException(status_code=500, detail=e.details())

# 2. STATIONS
@app.get("/stations")
def get_stations():
    try:
        resp = station_stub.GetAllStations(station_pb2.Empty())
        stations = []
        for s in resp.stations:
            stations.append({
                "id": s.id, "name": s.name, 
                "lat": s.location.latitude, "lon": s.location.longitude
            })
        return stations
    except grpc.RpcError as e:
        raise HTTPException(status_code=500, detail=e.details())

# 3. DRIVER
@app.post("/driver/route")
def register_route(req: RouteRequest):
    try:
        resp = driver_stub.RegisterRoute(driver_pb2.RouteRequest(
            driver_id=req.driver_id,
            target_station_id=req.target_station_id,
            stops=req.stops,
            vehicle_type=req.vehicle_type,
            total_seats=req.total_seats
        ))
        return {"success": resp.success, "message": resp.message}
    except grpc.RpcError as e:
        raise HTTPException(status_code=500, detail=e.details())

@app.post("/driver/location")
def update_location(req: LocationUpdate):
    try:
        resp = driver_stub.UpdateLocation(driver_pb2.LocationUpdate(
            driver_id=req.driver_id,
            location=common_pb2.Location(latitude=req.latitude, longitude=req.longitude)
        ))
        return {"success": resp.success}
    except grpc.RpcError as e:
        raise HTTPException(status_code=500, detail=e.details())

@app.post("/ride/request")
def request_ride(req: RideRequestModel):
    try:
        resp = trip_stub.CreateTrip(trip_pb2.CreateTripRequest(
            rider_id=req.rider_id,
            pickup_station_id=req.pickup_station_id,
            drop_destination=req.drop_destination,
            arrival_time=req.arrival_time,
            requested_vehicle_type=req.requested_vehicle_type # <--- FIX: Passing the Int
        ))
        return {"trip_id": resp.trip_id}
    except grpc.RpcError as e:
        raise HTTPException(status_code=500, detail=e.details())

@app.get("/ride/{trip_id}/status")
def get_trip_status(trip_id: str):
    try:
        resp = trip_stub.GetTrip(trip_pb2.TripIdRequest(trip_id=trip_id))
        return {"trip_id": resp.trip_id, "status": resp.status, "driver_id": resp.driver_id}
    except grpc.RpcError as e:
        raise HTTPException(status_code=404, detail="Trip not found")

# 5. NOTIFICATIONS (SSE)
@app.get("/notifications/stream/{user_id}")
async def notification_stream(user_id: str):
    """
    Streams updates to the browser using Server-Sent Events (SSE).
    """
    def event_generator():
        try:
            # Connect to gRPC stream
            stream = notification_stub.Subscribe(notification_pb2.SubscribeRequest(user_id=user_id))
            for note in stream:
                # Format as SSE (data: ...)
                data = json.dumps({"message": note.message, "timestamp": note.timestamp})
                yield f"data: {data}\n\n"
        except grpc.RpcError as e:
            logger.error(f"Stream broken for {user_id}: {e}")
            yield f"data: {json.dumps({'error': 'stream_closed'})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")

# To run: uvicorn services.gateway.main:app --reload --port 8000

@app.post("/debug/trigger-match")
def trigger_matching(station_id: str):
    try:
        resp = matching_stub.TriggerMatch(matching_pb2.MatchRequest(station_id=station_id))
        return {"success": resp.success, "message": resp.message}
    except grpc.RpcError as e:
        raise HTTPException(status_code=500, detail=e.details())
    

@app.get("/driver/{driver_id}/location")
def get_driver_location(driver_id: str):
    try:
        resp = driver_stub.GetDriverLocation(driver_pb2.DriverLocationRequest(driver_id=driver_id))
        return {
            "driver_id": resp.driver_id,
            "latitude": resp.location.latitude,
            "longitude": resp.location.longitude
        }
    except grpc.RpcError as e:
        # Map gRPC NotFound to HTTP 404
        status_code = 404 if e.code() == grpc.StatusCode.NOT_FOUND else 500
        raise HTTPException(status_code=status_code, detail=e.details())
    
@app.post("/driver/status")
def update_driver_status(req: DriverStatusUpdate):
    try:
        # 1. Update Driver Availability (Redis/SQL)
        driver_resp = driver_stub.UpdateDriverStatus(driver_pb2.DriverStatusRequest(
            driver_id=req.driver_id, status=req.status
        ))

        # 2. CRITICAL FIX: If status is BUSY, trigger Trip Service
        if req.status == "BUSY":
            trip_stub.StartRide(trip_pb2.StartRideRequest(driver_id=req.driver_id))

        return {"success": driver_resp.success}
    except grpc.RpcError as e:
        raise HTTPException(status_code=500, detail=e.details())

# 2. Driver completes a specific passenger's trip
@app.post("/trip/{trip_id}/complete")
def complete_trip(trip_id: str):
    try:
        resp = trip_stub.CompleteTrip(trip_pb2.TripIdRequest(trip_id=trip_id))
        return {"success": resp.success}
    except grpc.RpcError as e:
        raise HTTPException(status_code=500, detail=e.details())
    
@app.post("/ride/{trip_id}/cancel")
def cancel_trip(trip_id: str):
    try:
        resp = trip_stub.CancelTrip(trip_pb2.TripIdRequest(trip_id=trip_id))
        return {"success": resp.success}
    except grpc.RpcError as e:
        raise HTTPException(status_code=500, detail=e.details())
    

@app.get("/driver/{driver_id}/trips")
def get_driver_trips(driver_id: str):
    try:
        resp = trip_stub.GetDriverTrips(trip_pb2.DriverTripsRequest(driver_id=driver_id))
        trips = []
        for t in resp.trips:
            # Optional: Call User Service here to get Rider Name if needed, 
            # but for now ID and Destination is enough for the demo.
            trips.append({
                "trip_id": t.trip_id,
                "rider_id": t.rider_id,
                "destination": t.drop_destination,
                "status": t.status
            })
        return trips
    except grpc.RpcError as e:
        raise HTTPException(status_code=500, detail=e.details())
    
# Add to services/gateway/main.py

@app.get("/user/{user_id}")
def get_user_details(user_id: str):
    try:
        # We defined GetUser in user.proto way back in Phase 2
        resp = user_stub.GetUser(user_pb2.GetUserRequest(user_id=user_id))
        
        # Convert Enum to String for easy frontend consumption
        role_str = "RIDER" if resp.role == common_pb2.RIDER else "DRIVER"
        
        return {
            "id": resp.id,
            "name": resp.name,
            "email": resp.email,
            "phone": resp.phone,
            "role": role_str
        }
    except grpc.RpcError as e:
        status_code = 404 if e.code() == grpc.StatusCode.NOT_FOUND else 500
        raise HTTPException(status_code=status_code, detail=e.details())