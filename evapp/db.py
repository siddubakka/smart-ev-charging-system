"""Database access layer: connection lifecycle, transactions and the
Chapter 5.5 error-translation helpers (MySQL codes -> friendly alerts).
"""
from contextlib import contextmanager
from datetime import datetime

import pymysql
from flask import flash, g


def _connect():
    from flask import current_app
    cfg = current_app.config
    return pymysql.connect(
        host=cfg["DB_HOST"],
        port=cfg["DB_PORT"],
        user=cfg["DB_USER"],
        password=cfg["DB_PASSWORD"],
        database=cfg["DB_NAME"],
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=False,
        charset="utf8mb4",
        connect_timeout=5,
    )


def init_app(app):
    @app.teardown_appcontext
    def close_db(_exc):
        conn = g.pop("db_conn", None)
        if conn is not None:
            conn.close()


@contextmanager
def db_cursor(commit=True):
    """Transactional cursor context manager.

    Yields a DictCursor; commits on success, rolls back on ANY exception
    so a booking can never exist without its payment row (Chapter 5.6.3).
    """
    from flask import current_app  # noqa: F401  (keeps app context alive)
    if "db_conn" not in g:
        g.db_conn = _connect()
    conn = g.db_conn
    cur = conn.cursor()
    try:
        yield cur
        if commit:
            conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()


# ----------------------------------------------------------------------
# Error translation (Table 5.1 - Error Handling column)
# ----------------------------------------------------------------------
CHECK_CODES = {3819, 3820, 4025}


def flash_db_error(err, action="save"):
    """Turn raw PyMySQL errors into user-facing, non-technical alerts."""
    code = err.args[0] if err.args else None
    msg = str(err.args[1]) if len(err.args) > 1 else str(err)

    if code == 1062:
        # Duplicate UNIQUE key - name the field where we can.
        if "email" in msg:
            flash("Email already registered - log in instead.", "danger")
        elif "phone" in msg:
            flash("That phone number is already linked to another account.", "danger")
        elif "registration_no" in msg:
            flash("A vehicle with this registration number already exists.", "danger")
        else:
            flash("Duplicate entry rejected by a UNIQUE constraint.", "danger")
    elif code == 1451:
        flash("Cannot delete: this record is referenced by existing bookings "
              "(foreign key ON DELETE RESTRICT keeps your history intact).", "danger")
    elif code == 1452:
        flash("Referenced record does not exist (foreign key constraint).", "danger")
    elif code in CHECK_CODES:
        flash("Database CHECK constraint rejected the value - "
              "check ranges such as power > 0, rate > 0 or end time after start time.", "danger")
    elif code == 1292:
        flash("The database rejected an invalid date/time or value format.", "danger")
    elif code == 1048:
        flash("A required field was left empty (NOT NULL constraint).", "danger")
    elif code == 2003:
        flash("Cannot reach the MySQL server - is it running?", "danger")
    else:
        flash(f"The database could not {action} this record (error {code}).", "danger")


# ----------------------------------------------------------------------
# Formatting helpers used across templates
# ----------------------------------------------------------------------
def fmt_inr(value):
    """Indian digit grouping: 1234567.5 -> 12,34,567.50"""
    try:
        num = float(value)
    except (TypeError, ValueError):
        return "0.00"
    neg = num < 0
    num = abs(num)
    whole = int(num)
    frac = f"{num - whole:0.2f}"[1:]
    s = str(whole)
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        s = ",".join(groups) + "," + tail
    return ("-" if neg else "") + s + frac


def fmt_dt(value, with_time=True):
    """'2026-12-14 10:00:00' -> '14 Dec 2026, 10:00'"""
    if value is None:
        return "-"
    if isinstance(value, str):
        try:
            value = datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            return value
    return value.strftime("%d %b %Y, %H:%M") if with_time else value.strftime("%d %b %Y")
