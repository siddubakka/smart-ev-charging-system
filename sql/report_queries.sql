-- =====================================================================
-- VoltSlot - Smart EV Charging Station & Slot Booking System
-- DBMS Mini Project · Chapter 5.4 — Optimised SQL query set
-- Run this script in MySQL Workbench against ev_charging_db.
-- =====================================================================
USE ev_charging_db;

-- Q1 · Plain table output — station master with live charger roll-up
SELECT s.station_id, s.station_name, s.city, s.status,
       COUNT(c.charger_id)            AS chargers,
       SUM(c.status = 'AVAILABLE')    AS free_now,
       MIN(c.rate_per_kwh)            AS from_rate_inr
FROM stations s
LEFT JOIN chargers c ON c.station_id = s.station_id
GROUP BY s.station_id, s.station_name, s.city, s.status
ORDER BY s.city, s.station_name;

-- Optimisation · EXPLAIN — verify idx_bookings_user_status is used
EXPLAIN SELECT b.booking_id, b.start_time, b.total_amount
FROM bookings b
WHERE b.user_id = 1 AND b.booking_status = 'CONFIRMED';

-- Q8 · Aggregate + GROUP BY + HAVING — city-wise revenue report
SELECT s.city,
       COUNT(b.booking_id)             AS total_bookings,
       COALESCE(SUM(b.energy_kwh), 0)  AS total_energy_kwh,
       COALESCE(SUM(b.total_amount),0) AS total_revenue_inr
FROM stations s
LEFT JOIN chargers c ON s.station_id = c.station_id
LEFT JOIN bookings b ON c.charger_id = b.charger_id
                    AND b.booking_status = 'COMPLETED'
GROUP BY s.city
HAVING COUNT(b.booking_id) >= 1
ORDER BY total_revenue_inr DESC;

-- Q4 · Multi-table INNER JOIN — full booking history
SELECT b.booking_id, u.full_name, v.registration_no, s.station_name,
       c.connector_type, b.start_time, b.total_amount, b.booking_status
FROM bookings b
INNER JOIN users u    ON b.user_id    = u.user_id
INNER JOIN vehicles v ON b.vehicle_id = v.vehicle_id
INNER JOIN chargers c ON b.charger_id  = c.charger_id
INNER JOIN stations s ON c.station_id  = s.station_id
ORDER BY b.start_time DESC
LIMIT 12;
