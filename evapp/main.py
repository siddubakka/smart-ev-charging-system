"""Public pages: home and the Station Search & Slot Booking screen."""
from flask import Blueprint, g, render_template, request

from .db import db_cursor

bp = Blueprint("main", __name__)


@bp.route("/")
def home():
    with db_cursor(commit=False) as cur:
        cur.execute("""
            SELECT
              (SELECT COUNT(*) FROM stations WHERE status='ACTIVE') AS stations,
              (SELECT COUNT(*) FROM chargers WHERE status='AVAILABLE') AS chargers,
              (SELECT COUNT(DISTINCT city) FROM stations) AS cities,
              (SELECT COALESCE(SUM(energy_kwh),0) FROM bookings
                WHERE booking_status='COMPLETED') AS energy,
              (SELECT COUNT(*) FROM users) AS drivers
        """)
        stats = cur.fetchone()

        # Featured hubs: busiest stations with live availability roll-up
        cur.execute("""
            SELECT s.station_id, s.station_name, s.city, s.address,
                   COUNT(c.charger_id) AS chargers,
                   SUM(c.status='AVAILABLE') AS free,
                   MIN(c.rate_per_kwh) AS from_rate,
                   COALESCE(SUM(b.total_amount),0) AS revenue
            FROM stations s
            JOIN chargers c ON c.station_id = s.station_id
            LEFT JOIN bookings b ON b.charger_id = c.charger_id
                                 AND b.booking_status = 'COMPLETED'
            WHERE s.status = 'ACTIVE'
            GROUP BY s.station_id, s.station_name, s.city, s.address
            ORDER BY revenue DESC, free DESC
            LIMIT 3
        """)
        featured = cur.fetchall()

    return render_template("index.html", stats=stats, featured=featured)


@bp.route("/stations")
def stations():
    q = request.args.get("q", "").strip()
    city = request.args.get("city", "").strip()
    connector = request.args.get("connector", "").strip()
    only_free = request.args.get("free") == "1"

    where, params = ["s.status = 'ACTIVE'"], []
    if q:
        where.append("(s.station_name LIKE %s OR s.address LIKE %s OR s.city LIKE %s)")
        like = f"%{q}%"
        params += [like, like, like]
    if city:
        where.append("s.city = %s")
        params.append(city)
    if connector:
        where.append("c.connector_type = %s")
        params.append(connector)
    if only_free:
        where.append("c.status = 'AVAILABLE'")

    sql = f"""
        SELECT s.station_id, s.station_name, s.city, s.address, s.status AS station_status,
               c.charger_id, c.connector_type, c.power_kw, c.rate_per_kwh,
               c.status AS charger_status
        FROM stations s
        JOIN chargers c ON c.station_id = s.station_id
        WHERE {' AND '.join(where)}
        ORDER BY s.city, s.station_name, c.power_kw DESC
    """
    with db_cursor(commit=False) as cur:
        cur.execute(sql, params)
        rows = cur.fetchall()

        cur.execute("SELECT DISTINCT city FROM stations ORDER BY city")
        cities = [r["city"] for r in cur.fetchall()]

    # group charger rows under their station
    stations_map = {}
    for r in rows:
        st = stations_map.setdefault(r["station_id"], {
            "station_id": r["station_id"],
            "station_name": r["station_name"],
            "city": r["city"],
            "address": r["address"],
            "status": r["station_status"],
            "chargers": [],
        })
        st["chargers"].append(r)

    stations_list = list(stations_map.values())
    total_chargers = sum(len(s["chargers"]) for s in stations_list)

    # vehicles of the signed-in driver (needed by the booking modal)
    vehicles = []
    if g.user_id:
        with db_cursor(commit=False) as cur:
            cur.execute(
                "SELECT vehicle_id, registration_no, make_model, connector_type "
                "FROM vehicles WHERE user_id=%s ORDER BY registration_no",
                (g.user_id,))
            vehicles = cur.fetchall()

    connectors = ["CCS2", "Type-2", "CHAdeMO"]

    return render_template(
        "stations.html",
        stations=stations_list,
        cities=cities,
        connectors=connectors,
        total_chargers=total_chargers,
        vehicles=vehicles,
        filters={"q": q, "city": city, "connector": connector, "free": only_free},
    )
