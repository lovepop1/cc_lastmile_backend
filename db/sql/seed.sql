-- ==========================================
-- SEED DATA: USER SERVICE
-- ==========================================
\c user_db;

TRUNCATE users CASCADE;

-- Password for everyone is: 'password123'
-- Hash Algorithm: SHA256 (Hex Digest)
-- Hash: ef92b778bafe771e89245b89ecbc08a44a4e166c06659911881f383d4473e94f

-- 1. Drivers
INSERT INTO users (id, name, email, password_hash, phone, role) VALUES
('d1000000-0000-0000-0000-000000000001', 'Ramesh Driver', 'ramesh@driver.com', 'ef92b778bafe771e89245b89ecbc08a44a4e166c06659911881f383d4473e94f', '9999911111', 'DRIVER'),
('d2000000-0000-0000-0000-000000000002', 'Suresh Driver', 'suresh@driver.com', 'ef92b778bafe771e89245b89ecbc08a44a4e166c06659911881f383d4473e94f', '9999922222', 'DRIVER'),
('d3000000-0000-0000-0000-000000000003', 'Mahesh Driver', 'mahesh@driver.com', 'ef92b778bafe771e89245b89ecbc08a44a4e166c06659911881f383d4473e94f', '9999933333', 'DRIVER');

-- 2. Riders
INSERT INTO users (id, name, email, password_hash, phone, role) VALUES
('a1000000-0000-0000-0000-000000000001', 'Anjali Rider', 'anjali@rider.com', 'ef92b778bafe771e89245b89ecbc08a44a4e166c06659911881f383d4473e94f', '8888811111', 'RIDER'),
('a2000000-0000-0000-0000-000000000002', 'Rahul Rider', 'rahul@rider.com', 'ef92b778bafe771e89245b89ecbc08a44a4e166c06659911881f383d4473e94f', '8888822222', 'RIDER');


-- ==========================================
-- SEED DATA: STATION SERVICE
-- ==========================================
\c station_db;
TRUNCATE stations CASCADE;

INSERT INTO stations (id, name, location, catchment_radius_meters) VALUES
('b1000000-0000-0000-0000-000000000001', 'Indiranagar Station', ST_GeogFromText('SRID=4326;POINT(77.6389 12.9784)'), 2000),
('b2000000-0000-0000-0000-000000000002', 'MG Road Station', ST_GeogFromText('SRID=4326;POINT(77.6066 12.9756)'), 2000),
('b3000000-0000-0000-0000-000000000003', 'Baiyappanahalli Station', ST_GeogFromText('SRID=4326;POINT(77.6525 12.9907)'), 3000),
('b4000000-0000-0000-0000-000000000004', 'Jayanagar Station', ST_GeogFromText('SRID=4326;POINT(77.5801 12.9207)'), 2000),
('b5000000-0000-0000-0000-000000000005', 'Majestic Station', ST_GeogFromText('SRID=4326;POINT(77.5728 12.9757)'), 2500);


-- ==========================================
-- SEED DATA: DRIVER SERVICE
-- ==========================================
\c driver_db;
TRUNCATE driver_routes CASCADE;

INSERT INTO driver_routes (driver_id, target_station_id, stops, vehicle_type, total_seats, available_seats, status) VALUES
('d1000000-0000-0000-0000-000000000001', 'b1000000-0000-0000-0000-000000000001', ARRAY['Domlur Flyover', 'EGL Business Park'], 'SUV', 6, 5, 'ONLINE'),
('d2000000-0000-0000-0000-000000000002', 'b2000000-0000-0000-0000-000000000002', ARRAY['Brigade Road', 'Garuda Mall'], 'SEDAN_AC', 4, 3, 'ONLINE');