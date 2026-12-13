"""Smart EV Charging Station & Slot Booking System - entry point.

Run locally:  python app.py   (http://127.0.0.1:5000)
"""
from evapp import create_app

app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
