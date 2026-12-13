"""Vehicle management - full CRUD (Chapter 5.5, Table 5.1).

DELETE is guarded by the database itself: vehicles referenced by any
booking survive thanks to ON DELETE RESTRICT, and error 1451 is mapped
to a friendly alert.
"""
from flask import (Blueprint, flash, g, redirect, render_template, request,
                   url_for)

from .auth import login_required
from .db import db_cursor, flash_db_error

bp = Blueprint("vehicles", __name__, url_prefix="/vehicles")


@bp.route("/", strict_slashes=False)
@login_required
def list_vehicles():
    with db_cursor(commit=False) as cur:
        cur.execute("""
            SELECT v.*, COUNT(b.booking_id) AS bookings
            FROM vehicles v
            LEFT JOIN bookings b ON b.vehicle_id = v.vehicle_id
            WHERE v.user_id = %s
            GROUP BY v.vehicle_id, v.user_id, v.registration_no, v.make_model,
                     v.battery_capacity_kwh, v.connector_type
            ORDER BY v.registration_no
        """, (g.user_id,))
        vehicles = cur.fetchall()
    return render_template("vehicles.html", vehicles=vehicles)


@bp.route("/add", methods=["POST"])
@login_required
def add_vehicle():
    reg = request.form.get("registration_no", "").strip().upper()
    model = request.form.get("make_model", "").strip()
    kwh = request.form.get("battery_capacity_kwh", "").strip()
    conn_type = request.form.get("connector_type", "").strip()

    if not reg or not model or not kwh:
        flash("Registration number, model and battery capacity are required.", "danger")
        return redirect(url_for("vehicles.list_vehicles"))
    if conn_type not in ("CCS2", "Type-2", "CHAdeMO"):
        flash("Choose a supported connector: CCS2, Type-2 or CHAdeMO.", "danger")
        return redirect(url_for("vehicles.list_vehicles"))

    try:
        with db_cursor() as cur:
            cur.execute(
                "INSERT INTO vehicles (user_id, registration_no, make_model, "
                "battery_capacity_kwh, connector_type) VALUES (%s,%s,%s,%s,%s)",
                (g.user_id, reg, model, kwh, conn_type))
    except Exception as err:
        flash_db_error(err, action="create")
        return redirect(url_for("vehicles.list_vehicles"))

    flash(f"Vehicle {reg} added to your garage.", "success")
    return redirect(url_for("vehicles.list_vehicles"))


@bp.route("/<int:vehicle_id>/edit", methods=["POST"])
@login_required
def edit_vehicle(vehicle_id):
    model = request.form.get("make_model", "").strip()
    kwh = request.form.get("battery_capacity_kwh", "").strip()
    conn_type = request.form.get("connector_type", "").strip()

    try:
        with db_cursor() as cur:
            cur.execute(
                "UPDATE vehicles SET make_model=%s, battery_capacity_kwh=%s, "
                "connector_type=%s WHERE vehicle_id=%s AND user_id=%s",
                (model, kwh, conn_type, vehicle_id, g.user_id))
            if cur.rowcount == 0:
                flash("Vehicle not found in your garage.", "warning")
                return redirect(url_for("vehicles.list_vehicles"))
    except Exception as err:
        flash_db_error(err, action="update")
        return redirect(url_for("vehicles.list_vehicles"))

    flash("Vehicle updated.", "success")
    return redirect(url_for("vehicles.list_vehicles"))


@bp.route("/<int:vehicle_id>/delete", methods=["POST"])
@login_required
def delete_vehicle(vehicle_id):
    try:
        with db_cursor() as cur:
            cur.execute(
                "DELETE FROM vehicles WHERE vehicle_id=%s AND user_id=%s",
                (vehicle_id, g.user_id))
            if cur.rowcount == 0:
                flash("Vehicle not found in your garage.", "warning")
    except Exception as err:
        flash_db_error(err, action="delete")
        return redirect(url_for("vehicles.list_vehicles"))

    flash("Vehicle removed.", "success")
    return redirect(url_for("vehicles.list_vehicles"))
