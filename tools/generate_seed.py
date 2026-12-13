"""Deterministic seed generator for sql/seed.sql.

Run:  python tools/generate_seed.py
Emits a pure-SQL seed file (password hashes are pre-computed with the
same werkzeug scrypt scheme Flask uses at login time).
"""
import random
from datetime import datetime, timedelta
from pathlib import Path

random.seed(42)

ADMIN_HASH = "scrypt:32768:8:1$t8jub86R7RWsPhEZ$91056aadfc681e63ee603bfb56e10fb36219a0d7658ae9291d9afcda160261ce327aef0b6696ee715111872f7a94787a06f4a347ca26f9c9172cf768160bc30c"
USER_HASH = "scrypt:32768:8:1$jaJdqLuPDpbfdbcx$dfe0f8c1b17aa862d962fb1509f893c93d074ca57490041eac0207f44f79f1a7b7ed711882893988bc38a9f74eda11812e45e7479d97ccbd386db94819ef26cd"

USERS = [
    ("Priya Menon", "admin@evcharge.in", "9845010001", ADMIN_HASH, "ADMIN"),
    ("Aarav Sharma", "aarav@example.com", "9876543210", USER_HASH, "USER"),
    ("Diya Rao", "diya@example.com", "9845098765", USER_HASH, "USER"),
    ("Karan Iyer", "karan@example.com", "9900112233", USER_HASH, "USER"),
    ("Meera Nair", "meera@example.com", "9740011223", USER_HASH, "USER"),
    ("Vikram Singh", "vikram@example.com", "9887766554", USER_HASH, "USER"),
]

# (user_id, reg, model, kWh, connector)
VEHICLES = [
    (2, "KA-01-HH-1234", "Tata Nexon EV 45", 40.50, "CCS2"),
    (2, "KA-05-MJ-8899", "MG ZS EV 44.5", 44.50, "CCS2"),
    (3, "KA-03-PR-4521", "Hyundai Kona Electric", 39.20, "CCS2"),
    (4, "KA-02-QS-7788", "Ola S1 Pro Gen 2", 4.00, "Type-2"),
    (4, "KA-04-AN-3344", "BYD Atto 3 Extended", 60.50, "CCS2"),
    (5, "KA-01-ER-9911", "Ather 450X", 3.70, "Type-2"),
    (6, "KA-06-FT-2200", "Mahindra XUV400 EL", 39.40, "CCS2"),
    (5, "KA-09-GH-5566", "Renault KZE 30", 30.00, "CHAdeMO"),
]

STATIONS = [
    ("GreenVolt Hub - Koramangala", "Bengaluru", "12th Main Road, Koramangala 5th Block", "ACTIVE"),
    ("ChargePoint Indiranagar", "Bengaluru", "100 Feet Road, Indiranagar 2nd Stage", "ACTIVE"),
    ("Namma EV Terminal", "Bengaluru", "Phase 1, Electronic City Hosur Road", "ACTIVE"),
    ("Highway Pitstop Hebbal", "Bengaluru", "NH-44 Service Road, Hebbal Flyover", "ACTIVE"),
    ("Cauvery Charge Bay", "Mysuru", "Vijayanagar 2nd Stage, D. Devaraja Mohalla", "ACTIVE"),
    ("Coastal EV Point", "Mangaluru", "Hampankatta Main Road, near KSRTC", "ACTIVE"),
    ("Hubballi Fast Fill", "Hubballi", "Gokul Road Cross, Vidyanagar", "ACTIVE"),
    ("Whitefield Volt Depot", "Bengaluru", "ITPL Main Road, Whitefield", "MAINTENANCE"),
]

# (station_id, connector, kW, rate)
CHARGERS = [
    (1, "CCS2", 150.0, 18.50), (1, "CCS2", 60.0, 15.00),
    (1, "Type-2", 22.0, 10.00), (1, "Type-2", 7.4, 8.00),
    (2, "CCS2", 60.0, 15.00), (2, "Type-2", 22.0, 10.00),
    (2, "CHAdeMO", 50.0, 14.00),
    (3, "CCS2", 150.0, 17.50), (3, "CCS2", 60.0, 14.50),
    (3, "Type-2", 22.0, 9.50),
    (4, "CCS2", 100.0, 16.00), (4, "Type-2", 22.0, 10.00),
    (4, "Type-2", 7.4, 8.00),
    (5, "CCS2", 60.0, 14.00), (5, "Type-2", 22.0, 9.00),
    (5, "Type-2", 7.4, 8.00),
    (6, "CHAdeMO", 50.0, 13.00), (6, "Type-2", 22.0, 9.00),
    (7, "CCS2", 60.0, 13.50), (7, "Type-2", 22.0, 8.50),
    (8, "CCS2", 60.0, 15.00), (8, "Type-2", 22.0, 10.00),
]
FAULTY_CHARGERS = {3, 19}   # 1x Type-2 22kW at GreenVolt, 1x Type-2 at Hubballi

TODAY = datetime(2026, 12, 13, 9, 0, 0)

def q(s):
    return "'" + str(s).replace("'", "''") + "'"

def dt(d):
    return "'" + d.strftime("%Y-%m-%d %H:%M:%S") + "'"

lines = []
lines.append("-- =====================================================================")
lines.append("--  Smart EV Charging Station & Slot Booking System - demonstration data")
lines.append("--  Generated deterministically by tools/generate_seed.py (seed = 42)")
lines.append("--  Run AFTER schema.sql and triggers.sql.")
lines.append("-- =====================================================================")
lines.append("USE ev_charging_db;")
lines.append("")
lines.append("SET FOREIGN_KEY_CHECKS = 1;")
lines.append("")
lines.append("-- ---- 6 accounts (1 administrator + 5 EV owners) ----")
lines.append("INSERT INTO users (full_name, email, phone, password_hash, role) VALUES")
lines.append(",\n".join(
    "    (%s, %s, %s, %s, %s)" % (q(n), q(e), q(p), q(h), q(r))
    for n, e, p, h, r in USERS) + ";")
lines.append("")
lines.append("-- ---- 8 registered EVs (connector must match a charger plug) ----")
lines.append("INSERT INTO vehicles (user_id, registration_no, make_model, battery_capacity_kwh, connector_type) VALUES")
lines.append(",\n".join(
    "    (%d, %s, %s, %.2f, %s)" % (u, q(reg), q(model), kwh, q(conn))
    for u, reg, model, kwh, conn in VEHICLES) + ";")
lines.append("")
lines.append("-- ---- 8 charging stations across 4 cities ----")
lines.append("INSERT INTO stations (station_name, city, address, status) VALUES")
lines.append(",\n".join(
    "    (%s, %s, %s, %s)" % (q(n), q(c), q(a), q(s)) for n, c, a, s in STATIONS) + ";")
lines.append("")
lines.append("-- ---- 22 charger units (power, tariff and plug per site survey) ----")
lines.append("INSERT INTO chargers (station_id, connector_type, power_kw, rate_per_kwh) VALUES")
lines.append(",\n".join(
    "    (%d, %s, %.1f, %.2f)" % (sid, q(conn), kw, rate)
    for sid, conn, kw, rate in CHARGERS) + ";")
lines.append("")
lines.append("-- keep denormalised counter honest")
lines.append("UPDATE stations s SET total_chargers = (SELECT COUNT(*) FROM chargers c WHERE c.station_id = s.station_id);")
lines.append("")

# ---------------------------------------------------------------- bookings
# charger_id is 1-based index into CHARGERS list
charger_info = {}   # id -> (connector, kW, rate, station_id)
for i, (sid, conn, kw, rate) in enumerate(CHARGERS, start=1):
    charger_info[i] = (conn, kw, rate, sid)

# vehicles by connector
veh_by_conn = {}
for i, (u, reg, model, kwh, conn) in enumerate(VEHICLES, start=1):
    veh_by_conn.setdefault(conn, []).append((i, u, kwh))

bookings = []  # dicts
future = [
    (datetime(2026, 12, 14, 10, 0), 1.5, 2),   # aarav, CCS2 car
    (datetime(2026, 12, 15, 9, 0), 2.0, 4),    # karan, Type-2 scooter
    (datetime(2026, 12, 16, 17, 30), 1.0, 6),  # meera, Ather
    (datetime(2026, 12, 18, 8, 0), 2.0, 7),    # vikram, CCS2
]
# fixed future charger picks (compatible plug, never a FAULTY unit)
future_chargers = [8, 15, 12, 14]

def pick_charger(conn):
    opts = [cid for cid, (c, kw, r, s) in charger_info.items()
            if c == conn and cid not in FAULTY_CHARGERS]
    return random.choice(opts)

# past bookings: Nov 15 -> Dec 12
past_count = 30
for i in range(past_count):
    day = TODAY - timedelta(days=random.randint(1, 28))
    hour = random.choice([7, 8, 9, 10, 11, 14, 15, 16, 17, 18, 20])
    start = day.replace(hour=hour, minute=random.choice([0, 30]))
    dur = random.choice([0.5, 1.0, 1.0, 1.5, 2.0, 3.0])
    end = start + timedelta(hours=dur)
    conn = random.choice(list(veh_by_conn.keys()))
    veh_id, user_id, _ = random.choice(veh_by_conn[conn])
    cid = pick_charger(conn)
    _, kw, rate, _ = charger_info[cid]
    energy = round(kw * dur * random.uniform(0.78, 0.94), 2)
    amount = round(energy * rate, 2)
    status = "CANCELLED" if random.random() < 0.16 else "COMPLETED"
    bookings.append(dict(user=user_id, veh=veh_id, charger=cid, start=start, end=end,
                         energy=energy, amount=amount, status=status))

# upcoming confirmed bookings
for (start, dur, veh_id), cid in zip(future, future_chargers):
    user_id = VEHICLES[veh_id - 1][0]
    conn = VEHICLES[veh_id - 1][4]
    assert charger_info[cid][0] == conn, "future booking plug mismatch"
    end = start + timedelta(hours=dur)
    _, kw, rate, _ = charger_info[cid]
    energy = round(kw * dur * 0.88, 2)
    amount = round(energy * rate, 2)
    bookings.append(dict(user=user_id, veh=veh_id, charger=cid, start=start, end=end,
                         energy=energy, amount=amount, status="CONFIRMED"))

# assign ids in insertion order (AUTO_INCREMENT from 1)
for n, b in enumerate(bookings, start=1):
    b["id"] = n

lines.append("-- ---- %d bookings: 30 historical + 4 upcoming reservations ----" % len(bookings))
lines.append("-- Each INSERT fires trg_after_booking_insert (charger -> OCCUPIED + audit row).")
lines.append("INSERT INTO bookings (user_id, vehicle_id, charger_id, start_time, end_time, energy_kwh, total_amount, booking_status) VALUES")
lines.append(",\n".join(
    "    (%d, %d, %d, %s, %s, %.2f, %.2f, 'CONFIRMED')"
    % (b["user"], b["veh"], b["charger"], dt(b["start"]), dt(b["end"]), b["energy"], b["amount"])
    for b in bookings) + ";")
lines.append("")
lines.append("-- settle history; trg_after_booking_update frees each charger and logs it")
completed = [b["id"] for b in bookings if b["status"] == "COMPLETED"]
cancelled = [b["id"] for b in bookings if b["status"] == "CANCELLED"]
lines.append("UPDATE bookings SET booking_status = 'COMPLETED' WHERE booking_id IN (%s);"
             % ", ".join(map(str, completed)))
lines.append("UPDATE bookings SET booking_status = 'CANCELLED' WHERE booking_id IN (%s);"
             % ", ".join(map(str, cancelled)))
lines.append("")

methods = ["UPI", "CARD", "WALLET"]
pay_rows = []
for b in bookings:
    if b["status"] == "CANCELLED":
        pstatus, m = "REFUNDED", "WALLET"
        paid = b["start"] - timedelta(hours=6)
    else:
        pstatus = "PAID"
        m = methods[b["id"] % 3]
        paid = b["start"] + timedelta(minutes=2)
    pay_rows.append("    (%d, %.2f, %s, %s, %s)"
                    % (b["id"], b["amount"], q(m), q(pstatus), dt(paid)))

lines.append("-- ---- one payment row per booking (UNIQUE booking_id => 1:1) ----")
lines.append("INSERT INTO payments (booking_id, amount, payment_method, payment_status, paid_at) VALUES")
lines.append(",\n".join(pay_rows) + ";")
lines.append("")

audit = []
for sid, (name, city, addr, st) in enumerate(STATIONS, start=1):
    audit.append("    ('stations', 'INSERT', %d, %s, %s)"
                 % (sid, q("Station created: " + name), dt(TODAY - timedelta(days=30) + timedelta(hours=sid))))
audit.append("    ('stations', 'UPDATE', 8, %s, %s)"
             % (q("Station flagged MAINTENANCE: Whitefield Volt Depot"),
                dt(TODAY - timedelta(days=4))))
for cid in sorted(FAULTY_CHARGERS):
    audit.append("    ('chargers', 'UPDATE', %d, %s, %s)"
                 % (cid, q("Charger %d reported FAULTY by site engineer" % cid),
                    dt(TODAY - timedelta(days=2))))
lines.append("-- ---- manual audit entries (trigger-generated rows land above) ----")
lines.append("INSERT INTO audit_logs (table_name, action_type, record_id, description, action_time) VALUES")
lines.append(",\n".join(audit) + ";")
lines.append("")

occupied = sorted({b["charger"] for b in bookings if b["status"] == "CONFIRMED"})
lines.append("-- ---- final live charger state ----")
lines.append("UPDATE chargers SET status = 'AVAILABLE';")
for cid in occupied:
    lines.append("UPDATE chargers SET status = 'OCCUPIED' WHERE charger_id = %d;" % cid)
for cid in sorted(FAULTY_CHARGERS):
    lines.append("UPDATE chargers SET status = 'FAULTY' WHERE charger_id = %d;" % cid)
lines.append("")
lines.append("SELECT 'seed complete' AS result, "
             "(SELECT COUNT(*) FROM users) AS users, "
             "(SELECT COUNT(*) FROM vehicles) AS vehicles, "
             "(SELECT COUNT(*) FROM stations) AS stations, "
             "(SELECT COUNT(*) FROM chargers) AS chargers, "
             "(SELECT COUNT(*) FROM bookings) AS bookings, "
             "(SELECT COUNT(*) FROM payments) AS payments, "
             "(SELECT COUNT(*) FROM audit_logs) AS audit_rows;")

out = Path(__file__).resolve().parent.parent / "sql" / "seed.sql"
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("wrote", out)
print("bookings:", len(bookings), "| completed:", len(completed),
      "| cancelled:", len(cancelled),
      "| future-occupied chargers:", occupied)
