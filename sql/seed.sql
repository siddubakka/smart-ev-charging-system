-- =====================================================================
--  Smart EV Charging Station & Slot Booking System - demonstration data
--  Generated deterministically by tools/generate_seed.py (seed = 42)
--  Run AFTER schema.sql and triggers.sql.
-- =====================================================================
USE ev_charging_db;

SET FOREIGN_KEY_CHECKS = 1;

-- ---- 6 accounts (1 administrator + 5 EV owners) ----
INSERT INTO users (full_name, email, phone, password_hash, role) VALUES
    ('Priya Menon', 'admin@evcharge.in', '9845010001', 'scrypt:32768:8:1$t8jub86R7RWsPhEZ$91056aadfc681e63ee603bfb56e10fb36219a0d7658ae9291d9afcda160261ce327aef0b6696ee715111872f7a94787a06f4a347ca26f9c9172cf768160bc30c', 'ADMIN'),
    ('Aarav Sharma', 'aarav@example.com', '9876543210', 'scrypt:32768:8:1$jaJdqLuPDpbfdbcx$dfe0f8c1b17aa862d962fb1509f893c93d074ca57490041eac0207f44f79f1a7b7ed711882893988bc38a9f74eda11812e45e7479d97ccbd386db94819ef26cd', 'USER'),
    ('Diya Rao', 'diya@example.com', '9845098765', 'scrypt:32768:8:1$jaJdqLuPDpbfdbcx$dfe0f8c1b17aa862d962fb1509f893c93d074ca57490041eac0207f44f79f1a7b7ed711882893988bc38a9f74eda11812e45e7479d97ccbd386db94819ef26cd', 'USER'),
    ('Karan Iyer', 'karan@example.com', '9900112233', 'scrypt:32768:8:1$jaJdqLuPDpbfdbcx$dfe0f8c1b17aa862d962fb1509f893c93d074ca57490041eac0207f44f79f1a7b7ed711882893988bc38a9f74eda11812e45e7479d97ccbd386db94819ef26cd', 'USER'),
    ('Meera Nair', 'meera@example.com', '9740011223', 'scrypt:32768:8:1$jaJdqLuPDpbfdbcx$dfe0f8c1b17aa862d962fb1509f893c93d074ca57490041eac0207f44f79f1a7b7ed711882893988bc38a9f74eda11812e45e7479d97ccbd386db94819ef26cd', 'USER'),
    ('Vikram Singh', 'vikram@example.com', '9887766554', 'scrypt:32768:8:1$jaJdqLuPDpbfdbcx$dfe0f8c1b17aa862d962fb1509f893c93d074ca57490041eac0207f44f79f1a7b7ed711882893988bc38a9f74eda11812e45e7479d97ccbd386db94819ef26cd', 'USER');

-- ---- 8 registered EVs (connector must match a charger plug) ----
INSERT INTO vehicles (user_id, registration_no, make_model, battery_capacity_kwh, connector_type) VALUES
    (2, 'KA-01-HH-1234', 'Tata Nexon EV 45', 40.50, 'CCS2'),
    (2, 'KA-05-MJ-8899', 'MG ZS EV 44.5', 44.50, 'CCS2'),
    (3, 'KA-03-PR-4521', 'Hyundai Kona Electric', 39.20, 'CCS2'),
    (4, 'KA-02-QS-7788', 'Ola S1 Pro Gen 2', 4.00, 'Type-2'),
    (4, 'KA-04-AN-3344', 'BYD Atto 3 Extended', 60.50, 'CCS2'),
    (5, 'KA-01-ER-9911', 'Ather 450X', 3.70, 'Type-2'),
    (6, 'KA-06-FT-2200', 'Mahindra XUV400 EL', 39.40, 'CCS2'),
    (5, 'KA-09-GH-5566', 'Renault KZE 30', 30.00, 'CHAdeMO');

-- ---- 8 charging stations across 4 cities ----
INSERT INTO stations (station_name, city, address, status) VALUES
    ('GreenVolt Hub - Koramangala', 'Bengaluru', '12th Main Road, Koramangala 5th Block', 'ACTIVE'),
    ('ChargePoint Indiranagar', 'Bengaluru', '100 Feet Road, Indiranagar 2nd Stage', 'ACTIVE'),
    ('Namma EV Terminal', 'Bengaluru', 'Phase 1, Electronic City Hosur Road', 'ACTIVE'),
    ('Highway Pitstop Hebbal', 'Bengaluru', 'NH-44 Service Road, Hebbal Flyover', 'ACTIVE'),
    ('Cauvery Charge Bay', 'Mysuru', 'Vijayanagar 2nd Stage, D. Devaraja Mohalla', 'ACTIVE'),
    ('Coastal EV Point', 'Mangaluru', 'Hampankatta Main Road, near KSRTC', 'ACTIVE'),
    ('Hubballi Fast Fill', 'Hubballi', 'Gokul Road Cross, Vidyanagar', 'ACTIVE'),
    ('Whitefield Volt Depot', 'Bengaluru', 'ITPL Main Road, Whitefield', 'MAINTENANCE');

-- ---- 22 charger units (power, tariff and plug per site survey) ----
INSERT INTO chargers (station_id, connector_type, power_kw, rate_per_kwh) VALUES
    (1, 'CCS2', 150.0, 18.50),
    (1, 'CCS2', 60.0, 15.00),
    (1, 'Type-2', 22.0, 10.00),
    (1, 'Type-2', 7.4, 8.00),
    (2, 'CCS2', 60.0, 15.00),
    (2, 'Type-2', 22.0, 10.00),
    (2, 'CHAdeMO', 50.0, 14.00),
    (3, 'CCS2', 150.0, 17.50),
    (3, 'CCS2', 60.0, 14.50),
    (3, 'Type-2', 22.0, 9.50),
    (4, 'CCS2', 100.0, 16.00),
    (4, 'Type-2', 22.0, 10.00),
    (4, 'Type-2', 7.4, 8.00),
    (5, 'CCS2', 60.0, 14.00),
    (5, 'Type-2', 22.0, 9.00),
    (5, 'Type-2', 7.4, 8.00),
    (6, 'CHAdeMO', 50.0, 13.00),
    (6, 'Type-2', 22.0, 9.00),
    (7, 'CCS2', 60.0, 13.50),
    (7, 'Type-2', 22.0, 8.50),
    (8, 'CCS2', 60.0, 15.00),
    (8, 'Type-2', 22.0, 10.00);

-- keep denormalised counter honest
UPDATE stations s SET total_chargers = (SELECT COUNT(*) FROM chargers c WHERE c.station_id = s.station_id);

-- ---- 34 bookings: 30 historical + 4 upcoming reservations ----
-- Each INSERT fires trg_after_booking_insert (charger -> OCCUPIED + audit row).
INSERT INTO bookings (user_id, vehicle_id, charger_id, start_time, end_time, energy_kwh, total_amount, booking_status) VALUES
    (4, 4, 12, '2026-11-22 08:00:00', '2026-11-22 11:00:00', 52.95, 529.50, 'CONFIRMED'),
    (4, 4, 4, '2026-11-19 17:00:00', '2026-11-19 19:00:00', 11.77, 94.16, 'CONFIRMED'),
    (5, 8, 7, '2026-11-23 07:00:00', '2026-11-23 10:00:00', 127.78, 1788.92, 'CONFIRMED'),
    (5, 6, 13, '2026-11-15 07:00:00', '2026-11-15 10:00:00', 17.87, 142.96, 'CONFIRMED'),
    (3, 3, 11, '2026-12-02 08:00:00', '2026-12-02 09:30:00', 131.49, 2103.84, 'CONFIRMED'),
    (6, 7, 9, '2026-11-19 16:00:00', '2026-11-19 17:30:00', 82.14, 1191.03, 'CONFIRMED'),
    (2, 1, 8, '2026-11-15 14:00:00', '2026-11-15 17:00:00', 406.66, 7116.55, 'CONFIRMED'),
    (5, 6, 15, '2026-11-15 10:00:00', '2026-11-15 11:30:00', 26.60, 239.40, 'CONFIRMED'),
    (5, 8, 7, '2026-11-21 11:00:00', '2026-11-21 13:00:00', 80.61, 1128.54, 'CONFIRMED'),
    (4, 4, 12, '2026-11-22 17:00:00', '2026-11-22 20:00:00', 60.16, 601.60, 'CONFIRMED'),
    (5, 8, 7, '2026-11-30 11:00:00', '2026-11-30 12:00:00', 44.24, 619.36, 'CONFIRMED'),
    (2, 2, 9, '2026-11-22 16:00:00', '2026-11-22 17:00:00', 53.97, 782.56, 'CONFIRMED'),
    (6, 7, 21, '2026-11-24 15:30:00', '2026-11-24 16:30:00', 47.67, 715.05, 'CONFIRMED'),
    (4, 4, 16, '2026-12-09 09:00:00', '2026-12-09 12:00:00', 18.67, 149.36, 'CONFIRMED'),
    (5, 8, 17, '2026-11-26 11:00:00', '2026-11-26 14:00:00', 135.45, 1760.85, 'CONFIRMED'),
    (3, 3, 5, '2026-12-03 15:00:00', '2026-12-03 16:30:00', 77.51, 1162.65, 'CONFIRMED'),
    (4, 4, 20, '2026-11-22 11:00:00', '2026-11-22 12:00:00', 20.52, 174.42, 'CONFIRMED'),
    (2, 1, 11, '2026-12-12 18:30:00', '2026-12-12 20:00:00', 138.09, 2209.44, 'CONFIRMED'),
    (5, 8, 7, '2026-12-03 10:00:00', '2026-12-03 11:00:00', 44.86, 628.04, 'CONFIRMED'),
    (5, 8, 7, '2026-11-18 17:00:00', '2026-11-18 18:00:00', 41.12, 575.68, 'CONFIRMED'),
    (5, 6, 15, '2026-11-29 10:00:00', '2026-11-29 13:00:00', 56.11, 504.99, 'CONFIRMED'),
    (4, 4, 22, '2026-12-09 10:00:00', '2026-12-09 10:30:00', 9.55, 95.50, 'CONFIRMED'),
    (2, 1, 11, '2026-12-12 08:00:00', '2026-12-12 09:00:00', 79.13, 1266.08, 'CONFIRMED'),
    (6, 7, 21, '2026-11-21 16:00:00', '2026-11-21 18:00:00', 98.27, 1474.05, 'CONFIRMED'),
    (5, 8, 17, '2026-11-29 10:00:00', '2026-11-29 10:30:00', 21.19, 275.47, 'CONFIRMED'),
    (5, 6, 6, '2026-11-19 07:00:00', '2026-11-19 07:30:00', 9.02, 90.20, 'CONFIRMED'),
    (5, 6, 12, '2026-11-28 09:30:00', '2026-11-28 10:30:00', 20.24, 202.40, 'CONFIRMED'),
    (5, 8, 7, '2026-11-17 17:00:00', '2026-11-17 17:30:00', 23.21, 324.94, 'CONFIRMED'),
    (4, 5, 1, '2026-12-07 15:30:00', '2026-12-07 17:00:00', 181.43, 3356.45, 'CONFIRMED'),
    (5, 6, 10, '2026-11-30 11:30:00', '2026-11-30 12:30:00', 17.83, 169.38, 'CONFIRMED'),
    (2, 2, 8, '2026-12-14 10:00:00', '2026-12-14 11:30:00', 198.00, 3465.00, 'CONFIRMED'),
    (4, 4, 15, '2026-12-15 09:00:00', '2026-12-15 11:00:00', 38.72, 348.48, 'CONFIRMED'),
    (5, 6, 12, '2026-12-16 17:30:00', '2026-12-16 18:30:00', 19.36, 193.60, 'CONFIRMED'),
    (6, 7, 14, '2026-12-18 08:00:00', '2026-12-18 10:00:00', 105.60, 1478.40, 'CONFIRMED');

-- settle history; trg_after_booking_update frees each charger and logs it
UPDATE bookings SET booking_status = 'COMPLETED' WHERE booking_id IN (2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 14, 15, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 28, 30);
UPDATE bookings SET booking_status = 'CANCELLED' WHERE booking_id IN (1, 13, 16, 27, 29);

-- ---- one payment row per booking (UNIQUE booking_id => 1:1) ----
INSERT INTO payments (booking_id, amount, payment_method, payment_status, paid_at) VALUES
    (1, 529.50, 'WALLET', 'REFUNDED', '2026-11-22 02:00:00'),
    (2, 94.16, 'WALLET', 'PAID', '2026-11-19 17:02:00'),
    (3, 1788.92, 'UPI', 'PAID', '2026-11-23 07:02:00'),
    (4, 142.96, 'CARD', 'PAID', '2026-11-15 07:02:00'),
    (5, 2103.84, 'WALLET', 'PAID', '2026-12-02 08:02:00'),
    (6, 1191.03, 'UPI', 'PAID', '2026-11-19 16:02:00'),
    (7, 7116.55, 'CARD', 'PAID', '2026-11-15 14:02:00'),
    (8, 239.40, 'WALLET', 'PAID', '2026-11-15 10:02:00'),
    (9, 1128.54, 'UPI', 'PAID', '2026-11-21 11:02:00'),
    (10, 601.60, 'CARD', 'PAID', '2026-11-22 17:02:00'),
    (11, 619.36, 'WALLET', 'PAID', '2026-11-30 11:02:00'),
    (12, 782.56, 'UPI', 'PAID', '2026-11-22 16:02:00'),
    (13, 715.05, 'WALLET', 'REFUNDED', '2026-11-24 09:30:00'),
    (14, 149.36, 'WALLET', 'PAID', '2026-12-09 09:02:00'),
    (15, 1760.85, 'UPI', 'PAID', '2026-11-26 11:02:00'),
    (16, 1162.65, 'WALLET', 'REFUNDED', '2026-12-03 09:00:00'),
    (17, 174.42, 'WALLET', 'PAID', '2026-11-22 11:02:00'),
    (18, 2209.44, 'UPI', 'PAID', '2026-12-12 18:32:00'),
    (19, 628.04, 'CARD', 'PAID', '2026-12-03 10:02:00'),
    (20, 575.68, 'WALLET', 'PAID', '2026-11-18 17:02:00'),
    (21, 504.99, 'UPI', 'PAID', '2026-11-29 10:02:00'),
    (22, 95.50, 'CARD', 'PAID', '2026-12-09 10:02:00'),
    (23, 1266.08, 'WALLET', 'PAID', '2026-12-12 08:02:00'),
    (24, 1474.05, 'UPI', 'PAID', '2026-11-21 16:02:00'),
    (25, 275.47, 'CARD', 'PAID', '2026-11-29 10:02:00'),
    (26, 90.20, 'WALLET', 'PAID', '2026-11-19 07:02:00'),
    (27, 202.40, 'WALLET', 'REFUNDED', '2026-11-28 03:30:00'),
    (28, 324.94, 'CARD', 'PAID', '2026-11-17 17:02:00'),
    (29, 3356.45, 'WALLET', 'REFUNDED', '2026-12-07 09:30:00'),
    (30, 169.38, 'UPI', 'PAID', '2026-11-30 11:32:00'),
    (31, 3465.00, 'CARD', 'PAID', '2026-12-14 10:02:00'),
    (32, 348.48, 'WALLET', 'PAID', '2026-12-15 09:02:00'),
    (33, 193.60, 'UPI', 'PAID', '2026-12-16 17:32:00'),
    (34, 1478.40, 'CARD', 'PAID', '2026-12-18 08:02:00');

-- ---- manual audit entries (trigger-generated rows land above) ----
INSERT INTO audit_logs (table_name, action_type, record_id, description, action_time) VALUES
    ('stations', 'INSERT', 1, 'Station created: GreenVolt Hub - Koramangala', '2026-11-13 10:00:00'),
    ('stations', 'INSERT', 2, 'Station created: ChargePoint Indiranagar', '2026-11-13 11:00:00'),
    ('stations', 'INSERT', 3, 'Station created: Namma EV Terminal', '2026-11-13 12:00:00'),
    ('stations', 'INSERT', 4, 'Station created: Highway Pitstop Hebbal', '2026-11-13 13:00:00'),
    ('stations', 'INSERT', 5, 'Station created: Cauvery Charge Bay', '2026-11-13 14:00:00'),
    ('stations', 'INSERT', 6, 'Station created: Coastal EV Point', '2026-11-13 15:00:00'),
    ('stations', 'INSERT', 7, 'Station created: Hubballi Fast Fill', '2026-11-13 16:00:00'),
    ('stations', 'INSERT', 8, 'Station created: Whitefield Volt Depot', '2026-11-13 17:00:00'),
    ('stations', 'UPDATE', 8, 'Station flagged MAINTENANCE: Whitefield Volt Depot', '2026-12-09 09:00:00'),
    ('chargers', 'UPDATE', 3, 'Charger 3 reported FAULTY by site engineer', '2026-12-11 09:00:00'),
    ('chargers', 'UPDATE', 19, 'Charger 19 reported FAULTY by site engineer', '2026-12-11 09:00:00');

-- ---- final live charger state ----
UPDATE chargers SET status = 'AVAILABLE';
UPDATE chargers SET status = 'OCCUPIED' WHERE charger_id = 8;
UPDATE chargers SET status = 'OCCUPIED' WHERE charger_id = 12;
UPDATE chargers SET status = 'OCCUPIED' WHERE charger_id = 14;
UPDATE chargers SET status = 'OCCUPIED' WHERE charger_id = 15;
UPDATE chargers SET status = 'FAULTY' WHERE charger_id = 3;
UPDATE chargers SET status = 'FAULTY' WHERE charger_id = 19;

SELECT 'seed complete' AS result, (SELECT COUNT(*) FROM users) AS users, (SELECT COUNT(*) FROM vehicles) AS vehicles, (SELECT COUNT(*) FROM stations) AS stations, (SELECT COUNT(*) FROM chargers) AS chargers, (SELECT COUNT(*) FROM bookings) AS bookings, (SELECT COUNT(*) FROM payments) AS payments, (SELECT COUNT(*) FROM audit_logs) AS audit_rows;
