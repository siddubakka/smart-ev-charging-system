-- =====================================================================
--  Smart EV Charging Station & Slot Booking System
--  Chapter 5.3 - Table Creation (normalised to 3NF, 7 relations)
--  MySQL 8.0 | Run this script first, then triggers.sql, then seed.sql
-- =====================================================================

CREATE DATABASE IF NOT EXISTS ev_charging_db;
USE ev_charging_db;

-- ---------------------------------------------------------------------
-- users : EV owners and administrators (role ENUM enforces RBAC)
-- ---------------------------------------------------------------------
CREATE TABLE users (
    user_id INT PRIMARY KEY AUTO_INCREMENT,
    full_name VARCHAR(80) NOT NULL,
    email VARCHAR(120) NOT NULL UNIQUE,
    phone VARCHAR(15) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('ADMIN', 'USER') DEFAULT 'USER',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- ---------------------------------------------------------------------
-- vehicles : owned by exactly one user (ON DELETE CASCADE)
-- ---------------------------------------------------------------------
CREATE TABLE vehicles (
    vehicle_id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    registration_no VARCHAR(20) NOT NULL UNIQUE,
    make_model VARCHAR(60) NOT NULL,
    battery_capacity_kwh DECIMAL(6,2) CHECK (battery_capacity_kwh > 0),
    connector_type VARCHAR(20) NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

-- ---------------------------------------------------------------------
-- stations : charging hubs, each with many chargers
-- ---------------------------------------------------------------------
CREATE TABLE stations (
    station_id INT PRIMARY KEY AUTO_INCREMENT,
    station_name VARCHAR(100) NOT NULL,
    city VARCHAR(50) NOT NULL,
    address VARCHAR(200) NOT NULL,
    total_chargers INT DEFAULT 0 CHECK (total_chargers >= 0),
    status ENUM('ACTIVE', 'MAINTENANCE') DEFAULT 'ACTIVE'
);

-- ---------------------------------------------------------------------
-- chargers : individual connector units at a station
-- ---------------------------------------------------------------------
CREATE TABLE chargers (
    charger_id INT PRIMARY KEY AUTO_INCREMENT,
    station_id INT NOT NULL,
    connector_type VARCHAR(20) NOT NULL,
    power_kw DECIMAL(6,2) NOT NULL CHECK (power_kw > 0),
    rate_per_kwh DECIMAL(6,2) NOT NULL CHECK (rate_per_kwh > 0),
    status ENUM('AVAILABLE', 'OCCUPIED', 'FAULTY') DEFAULT 'AVAILABLE',
    FOREIGN KEY (station_id) REFERENCES stations(station_id) ON DELETE CASCADE
);

-- ---------------------------------------------------------------------
-- bookings : conflict-free slot reservations
--            CHECK (end_time > start_time) rejects invalid windows
-- ---------------------------------------------------------------------
CREATE TABLE bookings (
    booking_id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    vehicle_id INT NOT NULL,
    charger_id INT NOT NULL,
    start_time DATETIME NOT NULL,
    end_time DATETIME NOT NULL,
    energy_kwh DECIMAL(7,2) DEFAULT 0.00,
    total_amount DECIMAL(8,2) NOT NULL CHECK (total_amount >= 0),
    booking_status ENUM('CONFIRMED', 'COMPLETED', 'CANCELLED') DEFAULT 'CONFIRMED',
    CHECK (end_time > start_time),
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (vehicle_id) REFERENCES vehicles(vehicle_id) ON DELETE RESTRICT,
    FOREIGN KEY (charger_id) REFERENCES chargers(charger_id) ON DELETE RESTRICT
);

-- ---------------------------------------------------------------------
-- payments : exactly one payment per booking (UNIQUE FK, 1:1)
-- ---------------------------------------------------------------------
CREATE TABLE payments (
    payment_id INT PRIMARY KEY AUTO_INCREMENT,
    booking_id INT NOT NULL UNIQUE,
    amount DECIMAL(8,2) NOT NULL CHECK (amount >= 0),
    payment_method ENUM('UPI', 'CARD', 'WALLET') NOT NULL,
    payment_status ENUM('PAID', 'PENDING', 'REFUNDED') DEFAULT 'PAID',
    paid_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (booking_id) REFERENCES bookings(booking_id) ON DELETE CASCADE
);

-- ---------------------------------------------------------------------
-- audit_logs : tamper-evident trail populated by triggers
-- ---------------------------------------------------------------------
CREATE TABLE audit_logs (
    log_id INT PRIMARY KEY AUTO_INCREMENT,
    table_name VARCHAR(40) NOT NULL,
    action_type VARCHAR(20) NOT NULL,
    record_id INT NOT NULL,
    description VARCHAR(255) NOT NULL,
    action_time DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- =====================================================================
-- 5.4.5 Query Optimisation - secondary indexes on hot lookup columns
-- =====================================================================
CREATE INDEX idx_stations_city ON stations(city);
CREATE INDEX idx_bookings_user_status ON bookings(user_id, booking_status);
CREATE INDEX idx_bookings_charger_window ON bookings(charger_id, start_time, end_time);
