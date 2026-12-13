"""Route + workflow smoke test (stdlib only). Run: python tools/route_test.py"""
import http.cookiejar
import urllib.parse
import urllib.request

BASE = "http://127.0.0.1:5000"
jar = http.cookiejar.CookieJar()


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Capture 3xx instead of following it, so assertions see the real code."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


opener = urllib.request.build_opener(_NoRedirect,
                                     urllib.request.HTTPCookieProcessor(jar))

results = []


def hit(method, path, data=None, expect=200, label=None):
    url = BASE + path
    body = urllib.parse.urlencode(data).encode() if data else None
    req = urllib.request.Request(url, data=body, method=method)
    if body:
        req.add_header("Content-Type", "application/x-www-form-urlencoded")
    try:
        resp = opener.open(req, timeout=15)
        code = resp.status
        html = resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        code = e.code
        html = e.read().decode("utf-8", "replace")
    ok = code == expect
    results.append((ok, f"{label or (method + ' ' + path)} -> {code} (want {expect})"))
    return code, html


# public pages
hit("GET", "/", expect=200, label="GET / home")
hit("GET", "/stations", expect=200, label="GET /stations search")
hit("GET", "/stations?city=Bengaluru&connector=CCS2&free=1", expect=200, label="GET /stations filtered")
hit("GET", "/stations?q=zzzznothing", expect=200, label="GET /stations empty state")
hit("GET", "/login", expect=200, label="GET /login")
hit("GET", "/register", expect=200, label="GET /register")
hit("GET", "/no-such-page", expect=404, label="GET 404 page")

# protected redirect
code, _ = hit("GET", "/bookings", expect=302, label="GET /bookings (anon -> redirect)")
hit("GET", "/admin/", expect=302, label="GET /admin/ (anon -> redirect)")

# bad login
code, html = hit("POST", "/login", {"email": "admin@evcharge.in", "password": "wrong"},
                 expect=401, label="POST /login wrong password")
results.append(("Invalid email or password" in html, "login error message rendered"))

# duplicate registration (Chapter 5.5 / screenshot 5)
code, html = hit("POST", "/register", {
    "full_name": "Duplicate Test", "email": "aarav@example.com",
    "phone": "9999999999", "password": "secret1"},
    expect=409, label="POST /register duplicate email")
results.append(("Email already registered" in html, "duplicate-email alert rendered"))

# valid registration then logout (unique email+phone per run keeps this idempotent)
import time as _time
_ns = _time.time_ns() % 1000000
TEST_EMAIL = f"route.tester{_ns}@example.com"
TEST_PHONE = f"9{(_ns * 7 + 123456) % 1000000000:09d}"
hit("POST", "/register", {
    "full_name": "Route Tester", "email": TEST_EMAIL,
    "phone": TEST_PHONE, "password": "secret1"},
    expect=302, label="POST /register valid")
hit("GET", "/logout", expect=302, label="GET /logout")

# admin login
hit("POST", "/login", {"email": "admin@evcharge.in", "password": "admin@123"},
    expect=302, label="POST /login admin")
hit("GET", "/admin/", expect=200, label="GET /admin dashboard")
hit("GET", "/admin/stations", expect=200, label="GET /admin/stations")
hit("GET", "/admin/chargers", expect=200, label="GET /admin/chargers")
hit("GET", "/admin/bookings", expect=200, label="GET /admin/bookings")
hit("GET", "/admin/bookings?status=CONFIRMED", expect=200, label="GET /admin/bookings filtered")
hit("GET", "/admin/audit", expect=200, label="GET /admin/audit")
hit("GET", "/admin/queries", expect=200, label="GET /admin/queries")
code, html = hit("POST", "/admin/queries", {"q": "aggregate"}, expect=200, label="POST run aggregate query")
results.append(("total_revenue_inr" in html, "query result table rendered"))
code, html = hit("POST", "/admin/queries", {"q": "explain"}, expect=200, label="POST run EXPLAIN")
results.append(("idx_bookings_user_status" in html, "EXPLAIN shows index usage"))

# stored procedure panel
hit("GET", "/admin/?city=Mysuru", expect=200, label="GET dashboard sp city=Mysuru")

# user flows: driver login, book, cancel
hit("GET", "/logout", expect=302, label="logout admin")
hit("POST", "/login", {"email": "aarav@example.com", "password": "user@123"},
    expect=302, label="POST /login driver")
hit("GET", "/vehicles", expect=200, label="GET /vehicles")
hit("GET", "/bookings", expect=200, label="GET /bookings driver")

# invalid booking window (CHECK / validation path)
code, html = hit("POST", "/bookings", {
    "charger_id": "5", "vehicle_id": "1", "date": "2026-12-20",
    "start_time": "14:00", "end_time": "13:00", "payment_method": "UPI"},
    expect=302, label="POST /bookings invalid window")
# duplicate overlap booking
code, html = hit("POST", "/bookings", {
    "charger_id": "5", "vehicle_id": "1", "date": "2026-12-20",
    "start_time": "14:00", "end_time": "15:00", "payment_method": "UPI"},
    expect=302, label="POST /bookings valid (creates overlap pair)")
code, html = hit("POST", "/bookings", {
    "charger_id": "5", "vehicle_id": "1", "date": "2026-12-20",
    "start_time": "14:30", "end_time": "15:30", "payment_method": "WALLET"},
    expect=302, label="POST /bookings overlapping (must be rejected)")
code, html = hit("GET", "/bookings", expect=200, label="GET /bookings after booking")
results.append((html.count("20 Dec 2026, 14:30") == 0,
                "overlapping booking rejected (no 14:30 row on page)"))
results.append((html.count("20 Dec 2026, 14:00") >= 1,
                "valid booking row present on page"))

# vehicle CRUD
hit("POST", "/vehicles/add", {
    "registration_no": "KA-99-TEST-1", "make_model": "Test EV",
    "battery_capacity_kwh": "50", "connector_type": "CCS2"},
    expect=302, label="POST /vehicles/add")
hit("POST", "/vehicles/add", {
    "registration_no": "KA-99-TEST-1", "make_model": "Test EV dup",
    "battery_capacity_kwh": "50", "connector_type": "CCS2"},
    expect=302, label="POST /vehicles/add duplicate plate")

# cancel own booking (find newest confirmed id from page)
code, html = hit("GET", "/bookings", expect=200, label="GET /bookings for cancel")
import re
ids = re.findall(r"/bookings/(\d+)/cancel", html)
if ids:
    hit("POST", f"/bookings/{ids[0]}/cancel", expect=302,
        label=f"POST /bookings/{ids[0]}/cancel")
else:
    results.append((False, "no cancellable booking found"))

print("\n===== ROUTE TEST RESULTS =====")
fails = 0
for ok, label in results:
    print(("PASS  " if ok else "FAIL  ") + label)
    if not ok:
        fails += 1
print(f"\n{len(results) - fails}/{len(results)} passed")
raise SystemExit(1 if fails else 0)
