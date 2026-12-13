"""Slot booking - the ACID transaction heart of the system (Chapter 5.6.3).

POST /bookings            -> overlap check (SELECT ... FOR UPDATE),
                             INSERT booking, INSERT payment, COMMIT.
POST /bookings/<id>/cancel -> booking CANCELLED + payment REFUNDED,
                             both committed together (triggers free the
                             charger and write the audit row).
"""
from datetime import datetime, timedelta

import pymysql
from flask import (Blueprint, current_app, flash, g, redirect, render_template,
                   request, url_for)

from .auth import login_required
from .db import db_cursor, flash_db_error

bp = Blueprint("booking", __name__)


class SlotConflict(Exception):
    """Raised when another CONFIRMED booking overlaps the requested window."""
    def __init__(self, row):
        super().__init__("overlapping CONFIRMED booking exists")
        self.row = row


@bp.route("/bookings")
@login_required
def my_bookings():
    with db_cursor(commit=False) as cur:
        cur.execute("""
            SELECT b.booking_id, b.start_time, b.end_time, b.energy_kwh,
                   b.total_amount, b.booking_status,
                   v.registration_no, v.make_model,
                   c.charger_id, c.connector_type, c.power_kw,
                   s.station_name, s.city,
                   p.payment_method, p.payment_status, p.amount AS paid_amount
            FROM bookings b
            JOIN vehicles v ON v.vehicle_id = b.vehicle_id
            JOIN chargers c ON c.charger_id = b.charger_id
            JOIN stations s ON s.station_id = c.station_id
            LEFT JOIN payments p ON p.booking_id = b.booking_id
            WHERE b.user_id = %s
            ORDER BY b.start_time DESC
        """, (g.user_id,))
        rows = cur.fetchall()
    return render_template("bookings.html", bookings=rows)


@bp.route("/bookings", methods=["POST"])
@login_required
def create_booking():
    cfg = current_app.config
    charger_id = request.form.get("charger_id", type=int)
    vehicle_id = request.form.get("vehicle_id", type=int)
    date = request.form.get("date", "")
    start_hhmm = request.form.get("start_time", "")
    end_hhmm = request.form.get("end_time", "")
    method = request.form.get("payment_method", "UPI")

    def bail(msg, cat="danger"):
        flash(msg, cat)
        return redirect(url_for("main.stations") + "#search")

    if not all([charger_id, vehicle_id, date, start_hhmm, end_hhmm]):
        return bail("Pick a charger, vehicle and time window to continue.")
    if method not in ("UPI", "CARD", "WALLET"):
        return bail("Choose a valid payment method.")

    try:
        start_at = datetime.strptime(f"{date} {start_hhmm}", "%Y-%m-%d %H:%M")
        end_at = datetime.strptime(f"{date} {end_hhmm}", "%Y-%m-%d %H:%M")
    except ValueError:
        return bail("Enter a valid date and time window.")

    now = datetime.now()
    if start_at < now - timedelta(minutes=1):
        return bail("That slot is in the past - pick a future window.")
    if end_at <= start_at:
        return bail("End time must be after the start time "
                    "(CHECK constraint: end_time > start_time).")
    if end_at - start_at > timedelta(hours=cfg["MAX_SLOT_HOURS"]):
        return bail(f"Slots are capped at {cfg['MAX_SLOT_HOURS']} hours.")

    # --- vehicle must belong to the signed-in driver -------------------
    with db_cursor(commit=False) as cur:
        cur.execute(
            "SELECT vehicle_id, connector_type FROM vehicles "
            "WHERE vehicle_id=%s AND user_id=%s", (vehicle_id, g.user_id))
        vehicle = cur.fetchone()
    if vehicle is None:
        return bail("That vehicle is not in your garage.")

    # --- charger + station readiness -----------------------------------
    with db_cursor(commit=False) as cur:
        cur.execute("""
            SELECT c.charger_id, c.status, c.power_kw, c.rate_per_kwh,
                   c.connector_type, s.station_name, s.status AS station_status
            FROM chargers c JOIN stations s ON s.station_id = c.station_id
            WHERE c.charger_id = %s
        """, (charger_id,))
        charger = cur.fetchone()
    if charger is None:
        return bail("That charger no longer exists.")
    if charger["station_status"] != "ACTIVE":
        return bail("This station is under maintenance right now.")
    if charger["status"] == "FAULTY":
        return bail("That charger is marked FAULTY and cannot be reserved.")
    if charger["connector_type"] != vehicle["connector_type"]:
        return bail(f"Plug mismatch: your {vehicle['connector_type']} vehicle "
                    f"needs a {vehicle['connector_type']} charger.")

    hours = (end_at - start_at).total_seconds() / 3600
    power = float(charger["power_kw"])       # DECIMAL columns arrive as Decimal
    rate = float(charger["rate_per_kwh"])
    energy = round(power * hours * cfg["ESTIMATE_LOAD_FACTOR"], 2)
    amount = round(energy * rate, 2)

    # ---------------- atomic booking + payment transaction --------------
    try:
        with db_cursor() as cur:
            # 1. Lock the overlapping window: no two CONFIRMED bookings may
            #    intersect on the same charger (race-proof double-booking).
            cur.execute(
                "SELECT booking_id, start_time, end_time FROM bookings "
                "WHERE charger_id=%s AND booking_status='CONFIRMED' "
                "AND start_time < %s AND end_time > %s FOR UPDATE",
                (charger_id, end_at, start_at))
            clash = cur.fetchone()
            if clash:
                raise SlotConflict(clash)

            # 2. Booking insert fires trg_after_booking_insert
            #    (charger -> OCCUPIED + audit_logs row).
            cur.execute(
                "INSERT INTO bookings (user_id, vehicle_id, charger_id, "
                "start_time, end_time, energy_kwh, total_amount) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s)",
                (g.user_id, vehicle_id, charger_id, start_at, end_at,
                 energy, amount))
            booking_id = cur.lastrowid

            # 3. The payment commits with the booking - or neither does.
            cur.execute(
                "INSERT INTO payments (booking_id, amount, payment_method, "
                "payment_status) VALUES (%s,%s,%s,'PAID')",
                (booking_id, amount, method))

    except SlotConflict as err:
        clash = err.row
        flash(f"Slot conflict caught: charger #{charger_id} is already reserved "
              f"{clash['start_time']:%d %b %H:%M}-{clash['end_time']:%H:%M}. "
              "Nothing was written - pick another window.", "danger")
        return redirect(url_for("main.stations") + "#search")
    except Exception as err:
        flash_db_error(err, action="book")
        return redirect(url_for("main.stations") + "#search")

    flash(f"Booking #{booking_id} confirmed - {charger['station_name']}, "
          f"{start_at:%d %b %H:%M}-{end_at:%H:%M} | {method} {('₹' + str(amount))}. "
          "Charger set OCCUPIED and an audit row was written by trigger.",
          "success")
    return redirect(url_for("booking.my_bookings"))


@bp.route("/bookings/<int:booking_id>/cancel", methods=["POST"])
@login_required
def cancel_booking(booking_id):
    with db_cursor(commit=False) as cur:
        cur.execute("""
            SELECT b.booking_id, b.booking_status, b.total_amount,
                   b.user_id, s.station_name, b.start_time
            FROM bookings b
            JOIN chargers c ON c.charger_id = b.charger_id
            JOIN stations s ON s.station_id = c.station_id
            WHERE b.booking_id = %s
        """, (booking_id,))
        booking = cur.fetchone()

    if booking is None:
        flash("Booking not found.", "warning")
        return redirect(url_for("booking.my_bookings"))
    if booking["user_id"] != g.user_id and g.role != "ADMIN":
        flash("You can only cancel your own bookings.", "danger")
        return redirect(url_for("booking.my_bookings"))
    if booking["booking_status"] != "CONFIRMED":
        flash("Only CONFIRMED bookings can be cancelled.", "warning")
        return redirect(url_for("booking.my_bookings"))

    # booking CANCELLED + payment REFUNDED commit together; the update
    # trigger frees the charger and appends the audit row.
    try:
        with db_cursor() as cur:
            cur.execute(
                "UPDATE bookings SET booking_status='CANCELLED' "
                "WHERE booking_id=%s", (booking_id,))
            cur.execute(
                "UPDATE payments SET payment_status='REFUNDED' "
                "WHERE booking_id=%s AND payment_status='PAID'", (booking_id,))
    except Exception as err:
        flash_db_error(err, action="cancel")
        return redirect(url_for("booking.my_bookings"))

    flash(f"Booking #{booking_id} cancelled - ₹{booking['total_amount']} refunded. "
          "Trigger released the charger and logged the change.", "info")
    return redirect(url_for("booking.my_bookings"))
