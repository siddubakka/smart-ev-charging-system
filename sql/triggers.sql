-- =====================================================================
--  Smart EV Charging Station & Slot Booking System
--  Chapter 5.6 - Triggers, Stored Procedures and Transactions
--  Run AFTER schema.sql  (mysql < triggers.sql handles DELIMITER)
-- =====================================================================
USE ev_charging_db;

DELIMITER //

-- ---------------------------------------------------------------------
-- Trigger 1: every confirmed booking immediately marks its charger
--            OCCUPIED and writes an audit trail entry.
-- ---------------------------------------------------------------------
CREATE TRIGGER trg_after_booking_insert
AFTER INSERT ON bookings
FOR EACH ROW
BEGIN
    UPDATE chargers SET status = 'OCCUPIED' WHERE charger_id = NEW.charger_id;
    INSERT INTO audit_logs (table_name, action_type, record_id, description)
    VALUES ('bookings', 'INSERT', NEW.booking_id,
            CONCAT('Slot booked on charger ', NEW.charger_id));
END //

-- ---------------------------------------------------------------------
-- Trigger 2: completing or cancelling a booking frees the charger
--            back to AVAILABLE and logs the state transition.
-- ---------------------------------------------------------------------
CREATE TRIGGER trg_after_booking_update
AFTER UPDATE ON bookings
FOR EACH ROW
BEGIN
    IF NEW.booking_status IN ('COMPLETED', 'CANCELLED') THEN
        UPDATE chargers SET status = 'AVAILABLE' WHERE charger_id = NEW.charger_id;
        INSERT INTO audit_logs (table_name, action_type, record_id, description)
        VALUES ('bookings', 'UPDATE', NEW.booking_id,
                CONCAT('Booking marked ', NEW.booking_status));
    END IF;
END //

-- ---------------------------------------------------------------------
-- Stored procedure: city-level station performance report that powers
-- the admin dashboard (Chapter 5.6.2).
-- ---------------------------------------------------------------------
CREATE PROCEDURE sp_get_station_summary(IN p_city VARCHAR(50))
BEGIN
    SELECT s.station_name,
           COUNT(DISTINCT c.charger_id) AS total_chargers,
           COUNT(b.booking_id) AS completed_bookings,
           COALESCE(SUM(b.total_amount), 0) AS total_revenue
    FROM stations s
    LEFT JOIN chargers c ON s.station_id = c.station_id
    LEFT JOIN bookings b ON c.charger_id = b.charger_id AND b.booking_status = 'COMPLETED'
    WHERE s.city = p_city
    GROUP BY s.station_id, s.station_name;
END //

DELIMITER ;
