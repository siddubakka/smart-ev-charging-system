"""Administrator console (Chapter 3.3.1 Admin Module).

Dashboard KPIs + city revenue report (report query 8), station/charger
CRUD, booking settlement (fires the release trigger), audit log viewer
and the Query Lab that demonstrates the Chapter 5.4 query set live
including EXPLAIN for index verification.
"""
from flask import (Blueprint, flash, g, redirect, render_template, request,
                   url_for)

from .auth import admin_required
from .db import db_cursor, flash_db_error

bp = Blueprint("admin", __name__, url_prefix="/admin")


# ======================================================================
# Dashboard + revenue report
# ======================================================================
@bp.route("/")
@admin_required
def dashboard():
    with db_cursor(commit=False) as cur:
        cur.execute("""
            SELECT
              (SELECT COALESCE(SUM(total_amount),0) FROM bookings
                 WHERE booking_status='COMPLETED')                 AS revenue,
              (SELECT COALESCE(SUM(energy_kwh),0) FROM bookings
                 WHERE booking_status='COMPLETED')                 AS energy,
              (SELECT COUNT(*) FROM bookings)                      AS bookings,
              (SELECT COUNT(*) FROM users WHERE role='USER')       AS drivers,
              (SELECT COUNT(*) FROM stations WHERE status='ACTIVE') AS stations,
              (SELECT COUNT(*) FROM chargers)                      AS chargers,
              (SELECT COUNT(*) FROM chargers WHERE status='AVAILABLE') AS free,
              (SELECT COUNT(*) FROM audit_logs)                    AS audit_rows
        """)
        kpi = cur.fetchone()

        # Report query 5.4.4 - city-wise completed bookings / energy / revenue
        cur.execute("""
            SELECT s.city,
                   COUNT(b.booking_id) AS total_bookings,
                   COALESCE(SUM(b.energy_kwh), 0) AS total_energy_kwh,
                   COALESCE(SUM(b.total_amount), 0) AS total_revenue_inr
            FROM stations s
            LEFT JOIN chargers c ON s.station_id = c.station_id
            LEFT JOIN bookings b ON c.charger_id = b.charger_id
                                AND b.booking_status = 'COMPLETED'
            GROUP BY s.city
            HAVING COUNT(b.booking_id) >= 1
            ORDER BY total_revenue_inr DESC
        """)
        city_rows = cur.fetchall()

        # booking status mix for the doughnut chart
        cur.execute("""
            SELECT booking_status, COUNT(*) AS n FROM bookings
            GROUP BY booking_status
        """)
        status_rows = cur.fetchall()

        # report query 5.4.3(6) - stations above average revenue
        cur.execute("""
            SELECT s.station_name, SUM(b.total_amount) AS station_revenue
            FROM stations s
            JOIN chargers c ON s.station_id = c.station_id
            JOIN bookings b ON c.charger_id = b.charger_id
            WHERE b.booking_status = 'COMPLETED'
            GROUP BY s.station_id, s.station_name
            HAVING SUM(b.total_amount) > (
                SELECT AVG(rev) FROM (
                    SELECT SUM(b2.total_amount) AS rev
                    FROM chargers c2
                    JOIN bookings b2 ON c2.charger_id = b2.charger_id
                    WHERE b2.booking_status = 'COMPLETED'
                    GROUP BY c2.station_id
                ) AS avg_tbl
            )
            ORDER BY station_revenue DESC
        """)
        top_stations = cur.fetchall()

        cur.execute("SELECT * FROM audit_logs ORDER BY action_time DESC, log_id DESC LIMIT 8")
        recent_audit = cur.fetchall()

    # Chapter 5.6.2 - stored procedure call with the selected city
    default_city = request.args.get("city", "Bengaluru")
    with db_cursor(commit=False) as cur:
        cur.execute("CALL sp_get_station_summary(%s)", (default_city,))
        sp_rows = cur.fetchall()

    return render_template(
        "admin/dashboard.html",
        kpi=kpi, city_rows=city_rows, status_rows=status_rows,
        top_stations=top_stations, recent_audit=recent_audit, sp_rows=sp_rows,
        city_chart=[r["city"] for r in city_rows],
        revenue_chart=[float(r["total_revenue_inr"]) for r in city_rows],
        default_city=default_city,
    )


# ======================================================================
# Stations CRUD
# ======================================================================
@bp.route("/stations", methods=["GET", "POST"])
@admin_required
def stations():
    if request.method == "POST":
        action = request.form.get("action")
        try:
            with db_cursor() as cur:
                if action == "add":
                    cur.execute(
                        "INSERT INTO stations (station_name, city, address, status) "
                        "VALUES (%s,%s,%s,%s)",
                        (request.form.get("station_name", "").strip(),
                         request.form.get("city", "").strip(),
                         request.form.get("address", "").strip(),
                         request.form.get("status", "ACTIVE")))
                    flash("Station created.", "success")
                elif action == "edit":
                    cur.execute(
                        "UPDATE stations SET station_name=%s, city=%s, address=%s, "
                        "status=%s WHERE station_id=%s",
                        (request.form.get("station_name", "").strip(),
                         request.form.get("city", "").strip(),
                         request.form.get("address", "").strip(),
                         request.form.get("status", "ACTIVE"),
                         request.form.get("station_id", type=int)))
                    flash("Station updated.", "success")
                elif action == "delete":
                    cur.execute(
                        "DELETE FROM stations WHERE station_id=%s",
                        (request.form.get("station_id", type=int),))
                    if cur.rowcount:
                        flash("Station and its chargers deleted "
                              "(bookings keep the history via RESTRICT).", "info")
                    else:
                        flash("Station not found.", "warning")
                elif action == "toggle":
                    cur.execute(
                        "UPDATE stations SET status = IF(status='ACTIVE',"
                        "'MAINTENANCE','ACTIVE') WHERE station_id=%s",
                        (request.form.get("station_id", type=int),))
                    flash("Station status toggled.", "success")
        except Exception as err:
            flash_db_error(err, action="save station")

        return redirect(url_for("admin.stations"))

    with db_cursor(commit=False) as cur:
        cur.execute("""
            SELECT s.*,
                   COUNT(c.charger_id) AS chargers,
                   SUM(c.status='AVAILABLE') AS free,
                   COALESCE((SELECT SUM(b.total_amount) FROM bookings b
                             JOIN chargers c2 ON c2.charger_id=b.charger_id
                             WHERE c2.station_id=s.station_id
                               AND b.booking_status='COMPLETED'),0) AS revenue
            FROM stations s
            LEFT JOIN chargers c ON c.station_id = s.station_id
            GROUP BY s.station_id, s.station_name, s.city, s.address,
                     s.total_chargers, s.status
            ORDER BY s.city, s.station_name
        """)
        rows = cur.fetchall()
    return render_template("admin/stations.html", stations=rows)


# ======================================================================
# Chargers CRUD (CHECK constraint demo: negative rate hits the DB)
# ======================================================================
@bp.route("/chargers", methods=["GET", "POST"])
@admin_required
def chargers():
    if request.method == "POST":
        action = request.form.get("action")
        try:
            with db_cursor() as cur:
                if action == "add":
                    cur.execute(
                        "INSERT INTO chargers (station_id, connector_type, power_kw, "
                        "rate_per_kwh, status) VALUES (%s,%s,%s,%s,%s)",
                        (request.form.get("station_id", type=int),
                         request.form.get("connector_type", "CCS2"),
                         request.form.get("power_kw"),
                         request.form.get("rate_per_kwh"),
                         request.form.get("status", "AVAILABLE")))
                    flash("Charger unit added.", "success")
                elif action == "edit":
                    cur.execute(
                        "UPDATE chargers SET connector_type=%s, power_kw=%s, "
                        "rate_per_kwh=%s, status=%s WHERE charger_id=%s",
                        (request.form.get("connector_type", "CCS2"),
                         request.form.get("power_kw"),
                         request.form.get("rate_per_kwh"),
                         request.form.get("status", "AVAILABLE"),
                         request.form.get("charger_id", type=int)))
                    flash("Charger updated.", "success")
                elif action == "delete":
                    cur.execute(
                        "DELETE FROM chargers WHERE charger_id=%s",
                        (request.form.get("charger_id", type=int),))
                    flash("Charger removed." if cur.rowcount else "Charger not found.",
                          "success" if cur.rowcount else "warning")
        except Exception as err:
            flash_db_error(err, action="save charger")
        return redirect(url_for("admin.chargers"))

    with db_cursor(commit=False) as cur:
        cur.execute("""
            SELECT c.*, s.station_name, s.city,
                   (SELECT COUNT(*) FROM bookings b WHERE b.charger_id=c.charger_id) AS bookings
            FROM chargers c JOIN stations s ON s.station_id=c.station_id
            ORDER BY s.station_name, c.power_kw DESC
        """)
        rows = cur.fetchall()
        cur.execute("SELECT station_id, station_name FROM stations ORDER BY station_name")
        stations = cur.fetchall()
    return render_template("admin/chargers.html", chargers=rows, stations=stations)


# ======================================================================
# All bookings + settlement actions (trigger demos)
# ======================================================================
@bp.route("/bookings", methods=["GET", "POST"])
@admin_required
def bookings():
    if request.method == "POST":
        bid = request.form.get("booking_id", type=int)
        action = request.form.get("action")
        try:
            with db_cursor() as cur:
                if action == "complete":
                    # trg_after_booking_update: charger -> AVAILABLE + audit row
                    cur.execute(
                        "UPDATE bookings SET booking_status='COMPLETED' "
                        "WHERE booking_id=%s AND booking_status='CONFIRMED'", (bid,))
                    if cur.rowcount:
                        flash(f"Booking #{bid} marked COMPLETED - trigger freed the "
                              "charger and wrote an audit entry.", "success")
                    else:
                        flash("Only CONFIRMED bookings can be completed.", "warning")
                elif action == "cancel":
                    cur.execute(
                        "UPDATE bookings SET booking_status='CANCELLED' "
                        "WHERE booking_id=%s AND booking_status='CONFIRMED'", (bid,))
                    changed = cur.rowcount
                    cur.execute(
                        "UPDATE payments SET payment_status='REFUNDED' "
                        "WHERE booking_id=%s AND payment_status='PAID'", (bid,))
                    if changed:
                        flash(f"Booking #{bid} cancelled and refunded.", "info")
                    else:
                        flash("Only CONFIRMED bookings can be cancelled.", "warning")
        except Exception as err:
            flash_db_error(err, action="update booking")
        return redirect(url_for("admin.bookings"))

    status = request.args.get("status", "")
    where, params = ("", []) if not status else ("WHERE b.booking_status=%s", [status])

    with db_cursor(commit=False) as cur:
        cur.execute(f"""
            SELECT b.*, u.full_name, u.email, v.registration_no,
                   c.connector_type, c.power_kw, s.station_name, s.city,
                   p.payment_method, p.payment_status
            FROM bookings b
            JOIN users u ON u.user_id=b.user_id
            JOIN vehicles v ON v.vehicle_id=b.vehicle_id
            JOIN chargers c ON c.charger_id=b.charger_id
            JOIN stations s ON s.station_id=c.station_id
            LEFT JOIN payments p ON p.booking_id=b.booking_id
            {where}
            ORDER BY b.start_time DESC
            LIMIT 300
        """, params)
        rows = cur.fetchall()
    return render_template("admin/bookings.html", bookings=rows, status=status)


# ======================================================================
# Audit log (trigger output, Chapter 5.6.1)
# ======================================================================
@bp.route("/audit")
@admin_required
def audit():
    table = request.args.get("table", "")
    where, params = ("", []) if not table else ("WHERE table_name=%s", [table])
    with db_cursor(commit=False) as cur:
        cur.execute(f"""
            SELECT * FROM audit_logs {where}
            ORDER BY action_time DESC, log_id DESC LIMIT 200
        """, params)
        rows = cur.fetchall()
    return render_template("admin/audit.html", logs=rows, table=table)


# ======================================================================
# Query Lab - live Chapter 5.4 queries + EXPLAIN (CO3 evidence)
# ======================================================================
QUERIES = {
    "join": {
        "title": "Multi-table JOIN - full booking history",
        "chapter": "5.4.2 · Query 4",
        "sql": """SELECT b.booking_id, u.full_name, v.registration_no, s.station_name,
       c.connector_type, b.start_time, b.total_amount, b.booking_status
FROM bookings b
INNER JOIN users u ON b.user_id = u.user_id
INNER JOIN vehicles v ON b.vehicle_id = v.vehicle_id
INNER JOIN chargers c ON b.charger_id = c.charger_id
INNER JOIN stations s ON c.station_id = s.station_id
ORDER BY b.start_time DESC
LIMIT 25""",
    },
    "leftjoin": {
        "title": "LEFT JOIN - stations with their available chargers",
        "chapter": "5.4.2 · Query 5",
        "sql": """SELECT s.station_name, s.city, c.charger_id, c.power_kw, c.status
FROM stations s
LEFT JOIN chargers c ON s.station_id = c.station_id AND c.status = 'AVAILABLE'
WHERE s.status = 'ACTIVE'
ORDER BY s.city, s.station_name""",
    },
    "subquery_avg": {
        "title": "Subquery - stations earning above the average",
        "chapter": "5.4.3 · Query 6",
        "sql": """SELECT s.station_id, s.station_name, SUM(b.total_amount) AS station_revenue
FROM stations s
JOIN chargers c ON s.station_id = c.station_id
JOIN bookings b ON c.charger_id = b.charger_id
WHERE b.booking_status = 'COMPLETED'
GROUP BY s.station_id, s.station_name
HAVING SUM(b.total_amount) > (
    SELECT AVG(rev) FROM (
        SELECT SUM(b2.total_amount) AS rev
        FROM chargers c2
        JOIN bookings b2 ON c2.charger_id = b2.charger_id
        WHERE b2.booking_status = 'COMPLETED'
        GROUP BY c2.station_id
    ) AS avg_tbl
)
ORDER BY station_revenue DESC""",
    },
    "subquery_dc": {
        "title": "Subquery - drivers of DC fast chargers (> 50 kW)",
        "chapter": "5.4.3 · Query 7",
        "sql": """SELECT user_id, full_name, email
FROM users
WHERE user_id IN (
    SELECT DISTINCT b.user_id
    FROM bookings b
    JOIN chargers c ON b.charger_id = c.charger_id
    WHERE c.power_kw > 50
)""",
    },
    "aggregate": {
        "title": "Aggregate - city-wise energy and revenue report",
        "chapter": "5.4.4 · Query 8",
        "sql": """SELECT s.city,
       COUNT(b.booking_id) AS total_bookings,
       COALESCE(SUM(b.energy_kwh), 0) AS total_energy_kwh,
       COALESCE(SUM(b.total_amount), 0) AS total_revenue_inr
FROM stations s
LEFT JOIN chargers c ON s.station_id = c.station_id
LEFT JOIN bookings b ON c.charger_id = b.charger_id AND b.booking_status = 'COMPLETED'
GROUP BY s.city
HAVING COUNT(b.booking_id) >= 1
ORDER BY total_revenue_inr DESC""",
    },
    "explain": {
        "title": "EXPLAIN - verify idx_bookings_user_status is used",
        "chapter": "5.4.5 · Optimisation",
        "sql": """EXPLAIN SELECT b.booking_id, b.start_time, b.total_amount
FROM bookings b
WHERE b.user_id = 1 AND b.booking_status = 'CONFIRMED'""",
    },
}


@bp.route("/queries", methods=["GET", "POST"])
@admin_required
def queries():
    result = None
    active = None
    if request.method == "POST":
        key = request.form.get("q", "join")
        active = QUERIES.get(key)
        if active:
            import time
            try:
                with db_cursor(commit=False) as cur:
                    started = time.perf_counter()
                    cur.execute(active["sql"])
                    rows = cur.fetchall()
                    elapsed = (time.perf_counter() - started) * 1000
                result = {"rows": rows, "ms": round(elapsed, 1),
                          "count": len(rows),
                          "columns": list(rows[0].keys()) if rows else []}
            except Exception as err:
                flash_db_error(err, action="run query")
        else:
            flash("Unknown query.", "warning")
    return render_template("admin/queries.html", queries=QUERIES,
                           result=result, active=active)
