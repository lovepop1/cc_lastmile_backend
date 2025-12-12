-- ==========================================
-- 1. USER SERVICE SCHEMA (CORRECTED)
-- ==========================================
CREATE DATABASE user_db;
\c user_db;

CREATE TYPE user_role AS ENUM ('RIDER', 'DRIVER');

CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(100) NOT NULL,
    email VARCHAR(150) UNIQUE NOT NULL,
    
    -- NEW: Stores the bcrypt hash, not plain text
    password_hash VARCHAR(255) NOT NULL, 
    
    phone VARCHAR(20),
    role user_role NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ==========================================
-- 2. STATION SERVICE SCHEMA
-- ==========================================
CREATE DATABASE station_db;
\c station_db;

CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TABLE stations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(100) NOT NULL,
    location GEOGRAPHY(POINT, 4326) NOT NULL,
    catchment_radius_meters INTEGER DEFAULT 2000
);

-- ==========================================
-- 3. DRIVER SERVICE SCHEMA
-- ==========================================
CREATE DATABASE driver_db;
\c driver_db;

CREATE TYPE route_status AS ENUM ('ONLINE', 'BUSY', 'OFFLINE');
CREATE TYPE vehicle_category AS ENUM ('HATCHBACK', 'SEDAN_AC', 'SUV', 'LUXURY', 'VAN', 'AUTO');

CREATE TABLE driver_routes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    driver_id UUID NOT NULL, 
    target_station_id UUID NOT NULL, 
    stops TEXT[] NOT NULL,
    vehicle_type vehicle_category NOT NULL,
    total_seats INTEGER NOT NULL,
    available_seats INTEGER NOT NULL,
    status route_status DEFAULT 'ONLINE',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ==========================================
-- 4. TRIP SERVICE SCHEMA (Transactions)
-- ==========================================
CREATE DATABASE trip_db;
\c trip_db;

CREATE TYPE trip_status AS ENUM ('REQUESTED', 'MATCHED', 'IN_PROGRESS', 'COMPLETED', 'CANCELLED');

CREATE TABLE trips (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    rider_id UUID NOT NULL,
    driver_id UUID, 
    
    pickup_station_id UUID NOT NULL,
    drop_destination VARCHAR(200) NOT NULL,
    
    -- THIS IS THE MISSING COLUMN
    requested_vehicle_type VARCHAR(50), 
    
    rider_arrival_time TIMESTAMP NOT NULL,
    
    status trip_status DEFAULT 'REQUESTED',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    matched_at TIMESTAMP
);