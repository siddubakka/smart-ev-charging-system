# VoltSlot — Smart EV Charging Station & Slot Booking System

> **DBMS Mini Project · Database Management Systems (1BCS303) · Visvesvaraya Technological University**
> Department of CSE, BMS Institute of Technology & Management · Academic Year 2026–27

A production-quality, three-tier web application for searching EV charging stations,
booking time slots atomically, and reporting revenue — built with **HTML5 / CSS3 /
JavaScript + Bootstrap 5**, **Python Flask**, and **MySQL 8.0 (PyMySQL)**.

![Home page](docs/screenshots/01-home-page.png)

---

## Table of Contents

- [Features](#features)
- [Screenshots](#screenshots)
- [Tech Stack](#tech-stack)
- [Database Design](#database-design)
- [SQL Queries & Optimisation](#sql-queries--optimisation)
- [Error Handling](#error-handling)
- [Project Structure](#project-structure)
- [Setup & Run](#setup--run)
- [Testing](#testing)
- [Rubric Mapping (CO1–CO5)](#rubric-mapping-co1co5)
- [Report Figure Index](#report-figure-index)
- [Team](#team)

---

## Features

**EV owner (user)**

- Register / log in with unique e-mail & phone; salted, hashed passwords; role-based access.
- CRUD on electric-vehicle profiles (registration no., make/model, battery kWh, connector type).
- Search & filter charging stations by city, station name, connector type, and *available-now*.
- **Slot booking inside an atomic transaction** — booking row + charger status + payment row
  commit together; overlapping slots are rejected with a `SLOT_CONFLICT` alert (Chapter 5.6).
- My Bookings (cancel with status guard) · My Vehicles · personal audit trail.

**Administrator**

- CRUD on stations and individual charger units (city, address, power kW, tariff ₹/kWh, status).
- Dashboard with KPI roll-ups and **city-wise revenue report** (aggregate SQL).
- **Query Lab** — run the report's optimised SQL set (joins, subqueries, aggregates, `EXPLAIN`)
  against the live database and view results as tables.
- Audit log browser fed automatically by database triggers.

**Cross-cutting**

- Full CRUD ↔ DB integration; friendly translation of MySQL error codes (1062, 1451, 1452,
  CHECK 3819/3820/4025, 1292, 1048, 2003) into clear user alerts.
- Responsive light-theme UI (desktop + mobile), PWA manifest, no horizontal overflow at
  1440 px or 390 px viewports (verified by `tools/shots/probe.js`).

---

## Screenshots

| | |
|---|---|
| ![Login](docs/screenshots/02-login-page.png) | ![Station search & slot booking](docs/screenshots/03-station-search-slot-booking.png) |
| **Login page** (Fig 7.2) | **Station search & slot booking modal** (Fig 7.3) |
| ![Admin dashboard](docs/screenshots/04-admin-dashboard-revenue.png) | ![Error handling](docs/screenshots/05-error-handling-alert.png) |
| **Admin dashboard & revenue report** (Fig 7.4) | **Error handling alert — duplicate e-mail** (Fig 7.5) |
| ![MySQL Workbench](docs/screenshots/06-mysql-workbench.png) | ![Query Lab](docs/screenshots/06-query-lab-join.png) |
| **MySQL Workbench query output** (Fig 7.6) | **In-app Query Lab — multi-table JOIN** |

More captures live in [`docs/screenshots/`](docs/screenshots/) — full home page, register,
My Bookings, My Vehicles, Audit Log, admin chargers/stations.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Front end | HTML5, CSS3 (custom design system), JavaScript, Bootstrap 5 |
| Back end | Python 3.10+ · Flask 3 (app-factory, blueprints) |
| Database | MySQL 8.0 (InnoDB, ACID, FK, CHECK, triggers, stored procedure) |
| Connector | PyMySQL 2.x |
| Tooling | MySQL Workbench 8.0, VS Code, Git |

---

## Database Design

Seven normalised tables (**3NF**) in `ev_charging_db`:

| Table | Key columns | Notes |
|---|---|---|
| `users` | PK `user_id`, UNIQUE `email`, `phone` | `role` = USER / ADMIN, hashed password |
| `vehicles` | PK `vehicle_id`, FK `user_id` → users (CASCADE) | UNIQUE `registration_no` |
| `stations` | PK `station_id` | city, address, status; `idx_stations_city` |
| `chargers` | PK `charger_id`, FK `station_id` → stations (CASCADE) | power kW, rate ₹/kWh, status |
| `bookings` | PK `booking_id`, FK `user_id`, `vehicle_id` (RESTRICT), `charger_id` (RESTRICT) | CHECK `end_time > start_time`; indexes on `(user_id, booking_status)` and `(charger_id, start_time, end_time)` |
| `payments` | PK `payment_id`, FK `booking_id` → bookings (CASCADE) | amount, method, status |
| `audit_logs` | PK `log_id` | written by triggers — who changed what, when |

**Design objects** (`sql/`):

- `schema.sql` — 7 tables, PK/FK/CHECK constraints, UNIQUE keys, secondary indexes (CO2, CO4).
- `triggers.sql` — `trg_after_booking_insert`, `trg_after_booking_update` (automatic audit rows)
  and `sp_get_station_summary(IN p_city)` stored procedure (Chapter 5.6).
- `seed.sql` — realistic demo data: 6 users · 8 vehicles · 8 stations · 22 chargers
  (16 available / 2 faulty / 4 occupied) · 34 bookings · 34 payments · 75 audit rows.
- `report_queries.sql` — the report's Chapter 5.4 query set (below).

---

## SQL Queries & Optimisation

`sql/report_queries.sql` (also runnable live in the admin **Query Lab**):

1. **Q1 — plain table output**: station master with `LEFT JOIN` + `GROUP BY` charger roll-up
   (`COUNT`, conditional `SUM`, `MIN` rate).
2. **Optimisation — `EXPLAIN`**: verifies the optimizer uses
   `idx_bookings_user_status` for the user + status lookup.
3. **Q8 — aggregate**: city-wise revenue report with `LEFT JOIN`, `GROUP BY`, `HAVING`,
   `COALESCE` (Bengaluru ₹22,402.83 etc.).
4. **Q4 — multi-table `INNER JOIN`**: bookings ⋈ users ⋈ vehicles ⋈ chargers ⋈ stations
   full history.

The same engine powers the in-app Query Lab (`/admin/queries`), where every statement is
executed against MySQL and rendered as a result table.

---

## Error Handling

`evapp/db.py::flash_db_error` maps raw PyMySQL errors to actionable alerts:

| MySQL code | Meaning | User-facing alert |
|---|---|---|
| 1062 | duplicate UNIQUE key | "Email already registered — log in instead." / phone / registration-no variants |
| 1451 | FK `ON DELETE RESTRICT` | "Cannot delete: referenced by existing bookings…" |
| 1452 | missing referenced row | "Referenced record does not exist (foreign key)." |
| 3819/3820/4025 | CHECK constraint | "…check ranges such as power > 0, rate > 0 or end time after start time." |
| 1292 | invalid date/value | "The database rejected an invalid date/time…" |
| 1048 | NOT NULL | "A required field was left empty…" |
| 2003 | server unreachable | "Cannot reach the MySQL server — is it running?" |

Booking concurrency additionally raises a typed **`SlotConflict`** when the selected window
overlaps an existing booking — rolled back atomically, never leaving a charger or payment
in an inconsistent state (Chapter 5.6.3, ACID).

---

## Project Structure

```
smart-ev-charging-system/
├── app.py                  # entry point:  python app.py  → http://127.0.0.1:5000
├── requirements.txt        # Flask 3.1.x, PyMySQL 2.x
├── evapp/                  # Flask app-factory package
│   ├── __init__.py         # config (env-driven), blueprint wiring
│   ├── db.py               # connection lifecycle, tx context manager, error translation
│   ├── auth.py             # register / login / logout / sessions / role guard
│   ├── main.py             # home, station search, audit trail
│   ├── booking.py          # ACID slot booking + SlotConflict (Chapter 5.6)
│   ├── vehicles.py         # vehicle CRUD
│   └── admin.py            # dashboard, revenue, chargers, stations, Query Lab, audit
├── templates/              # Jinja2 — base, auth/, admin/, errors/ (404 · 500)
├── static/
│   ├── css/style.css       # design system (light theme: clean-energy green + ink)
│   ├── js/main.js          # search filters, modal booking, UI micro-interactions
│   ├── manifest.webmanifest, img/icon.svg   # PWA
├── sql/                    # schema.sql · triggers.sql · seed.sql · report_queries.sql
├── docs/screenshots/       # report figures 7.1–7.6 + extras
└── tools/
    ├── route_test.py       # 42-check route & workflow smoke test (stdlib only)
    ├── generate_seed.py    # deterministic seed generator (pre-computed hashes)
    └── shots/              # headless-Chrome capture + responsive QA (playwright-core)
```

---

## Setup & Run

**1 · Prerequisites** — Python 3.10+, MySQL 8.0 running locally.

**2 · Install**

```bash
pip install -r requirements.txt
```

**3 · Create the database** (schema → triggers → seed):

```bash
mysql -u root -p < sql/schema.sql
mysql -u root -p < sql/triggers.sql
mysql -u root -p < sql/seed.sql
```

**4 · Configure credentials via environment** (never committed):

```bash
# Windows PowerShell
$env:MYSQL_PASSWORD = "<your MySQL root password>"
# bash
export MYSQL_PASSWORD="<your MySQL root password>"
```

Optional overrides: `MYSQL_HOST` (127.0.0.1), `MYSQL_PORT` (3306), `MYSQL_USER` (root),
`MYSQL_DATABASE` (ev_charging_db), `SECRET_KEY`.

**5 · Run**

```bash
python app.py        # → http://127.0.0.1:5000
```

LAN access from phones: `app.py` can be switched to `host="0.0.0.0"`; open
`http://<your-ip>:5000` on the same network.

**Demo accounts**

| Role | E-mail | Password |
|---|---|---|
| Administrator | `admin@evcharge.in` | `admin@123` |
| EV owner | `aarav@example.com` | `user@123` |

---

## Testing

- **`python tools/route_test.py`** — 42/42 checks: every public/protected route, auth
  guards, register/login/duplicate-409, booking workflow, cancel guards, admin CRUD,
  Query Lab execution, 404/500 pages.
- **`node tools/shots/probe.js`** — responsive QA: `scrollWidth == clientWidth` on
  1440 px desktop *and* 390 px mobile for every page (no horizontal overflow).
- **`node tools/shots/capture.js`** — regenerates all report figures headlessly.

---

## Rubric Mapping (CO1–CO5)

| CO | Assessment criterion | Where it lives |
|---|---|---|
| **CO1** Requirement Analysis & Documentation | Problem statement, functional/non-functional requirements, report quality | `Smart_EV_Charging_DBMS_Report.docx` (Ch. 1–2) · this README |
| **CO2** ER Diagram & Conceptual Design | Entities, attributes, relationships, cardinality, notation | Report Ch. 4.1–4.3 · `sql/schema.sql` (7 entities, PK/FK, CASCADE/RESTRICT cardinality) |
| **CO3** SQL Query Development | Correct queries, joins/subqueries, optimisation, edge cases | `sql/report_queries.sql` (Q1/Q4/Q8 + `EXPLAIN`), Query Lab `/admin/queries`, `HAVING`/`COALESCE`/aggregate revenue |
| **CO4** Normalization & Schema Design | 1NF/2NF/3NF, redundancy removed, PK/FK documented | Report Ch. 4.4–4.5 · `sql/schema.sql` (UNIQUE keys, CHECK, 3 secondary indexes) |
| **CO5** Application Integration (front-end) | DB↔UI connectivity, CRUD, UI design, error handling | Full Flask app — CRUD blueprints, `flash_db_error` (7 error classes), `SlotConflict` alerts, responsive design system |

---

## Report Figure Index

| Report figure | Repository file |
|---|---|
| 7.1 Home Page | `docs/screenshots/01-home-page.png` |
| 7.2 Login Page | `docs/screenshots/02-login-page.png` |
| 7.3 Station Search & Slot Booking Page | `docs/screenshots/03-station-search-slot-booking.png` |
| 7.4 Admin Dashboard & Revenue Report | `docs/screenshots/04-admin-dashboard-revenue.png` |
| 7.5 Error Handling Alert (duplicate/conflict) | `docs/screenshots/05-error-handling-alert.png` |
| 7.6 MySQL Workbench Tables & Query Output | `docs/screenshots/06-mysql-workbench.png` |

---

## Team

| Student | USN |
|---|---|
| Sidrameshwar | 1BY25CS280 |
| Rohan Raikar | 1TE25CS232 |
| Mohit Gurav | 1TD25CS169 |

Under the guidance of **Dr. Suhas A Bhyratae**, Professor & Division Head — 4,
Dept. of CSE, BMS Institute of Technology & Management (Autonomous), Bengaluru.

*Mini project for Database Management Systems (1BCS303), Visvesvaraya Technological University, 2026–27.*
