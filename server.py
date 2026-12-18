# -*- coding: utf-8 -*-
"""
AJO LOGISTICS — Backend Web & MySQL API Server
Serves static frontend files (auth.html, index.html, locations.js, logos)
and provides full MySQL CRUD endpoints for trips, drivers, driver expenses, and auth.
"""
import secrets
import hashlib
import time
import json
import os
import re
import sys
import smtplib
import ssl
from email.message import EmailMessage
from decimal import Decimal
from datetime import date, datetime
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

import mysql.connector
from mysql.connector import pooling
from db_setup import DB_CONFIG, DB_NAME
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HOST = os.environ.get("AJO_HOST", "0.0.0.0")
PORT = int(
    os.environ.get("PORT")
    or os.environ.get("AJO_PORT", "5000")
)

otp_store = {}

POOL_CONFIG = {
    **DB_CONFIG,
    "database": DB_NAME,
    "pool_name": "ajo_pool",
    "pool_size": 8,
    "charset": "utf8mb4",
    "use_unicode": True,
}
db_pool = None

def send_otp_email(receiver_email, otp):
    msg = EmailMessage()

    msg["Subject"] = "AJO Logistics - Password Reset OTP"
    msg["From"] = (
        f"{os.getenv('SMTP_FROM_NAME', 'AJO Logistics')} "
        f"<{os.getenv('SMTP_FROM_EMAIL')}>"
    )
    msg["To"] = receiver_email

    msg.set_content(f"""
Hello,

Your AJO Logistics password reset OTP is:

{otp}

This OTP is valid for 5 minutes.

If you did not request this password reset, please ignore this email.

Regards,
AJO Logistics Team
""")

    context = ssl.create_default_context()

    with smtplib.SMTP(
        os.getenv("SMTP_HOST"),
        int(os.getenv("SMTP_PORT", "587"))
    ) as server:

        server.starttls(context=context)

        server.login(
            os.getenv("SMTP_USER"),
            os.getenv("SMTP_PASSWORD")
        )

        server.send_message(msg)
def generate_otp():
    return str(secrets.randbelow(900000) + 100000)

def init_pool():
    global db_pool

    db_pool = pooling.MySQLConnectionPool(**POOL_CONFIG)

def get_conn():
    global db_pool
    if db_pool is None:
        init_pool()
    return db_pool.get_connection()


def to_float(val):
    if val is None:
        return 0.0
    if isinstance(val, Decimal):
        return float(val)
    try:
        return float(val)
    except (TypeError, ValueError):
        return 0.0


def to_date_str(val):
    if val is None:
        return ""
    if isinstance(val, (date, datetime)):
        return val.strftime("%Y-%m-%d")
    return str(val)[:10]


def serialize_trip(row):
    return {
        "id": row["id"],
        "date": to_date_str(row["trip_date"]),
        "vehicle": row["vehicle_number"],
        "pickup": row["pickup_location"] or "",
        "drop": row["drop_location"] or "",
        "desc": row["description"] or "",
        "amount": to_float(row["trip_amount"]),
        "diesel": to_float(row["diesel_expense"]),
        "toll": to_float(row["toll_expense"]),
        "driver": to_float(row["driver_salary"]),
        "other": to_float(row["other_expenses"]),
        "totalExp": to_float(row["total_expenses"]),
        "pending": to_float(row["pending_amount"]),
        "received": to_float(row["received_amount"]),
        "profit": to_float(row["profit_loss"]),
    }


def serialize_driver(row, expenses_list):
    return {
        "id": row["id"],
        "name": row["name"],
        "phone": row["phone"] or "",
        "place": row["place"] or "",
        "joiningDate": to_date_str(row["joining_date"]),
        "relievingDate": to_date_str(row["relieving_date"]),
        "vehicle": row["vehicle_number"],
        "notes": row["notes"] or "",
        "expenses": expenses_list,
    }


class AjoRequestHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=BASE_DIR, **kwargs)

    def end_headers(self):
        # Enable CORS so VS Code Live Server (e.g. :5500) or :5000 both work seamlessly
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(204)
        self.end_headers()

    def send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def read_json_body(self):
        length = int(self.headers.get("Content-Length", "0") or 0)
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/" or path == "":
            self.path = "/auth.html"
            return super().do_GET()

        if path.startswith("/api/"):
            return self.handle_api_get(path)

        return super().do_GET()

    def do_POST(self):
        path = urlparse(self.path).path
        if not path.startswith("/api/"):
            return self.send_json(404, {"error": "Not found"})
        self.handle_api_post(path)

    def do_PUT(self):
        path = urlparse(self.path).path
        if not path.startswith("/api/"):
            return self.send_json(404, {"error": "Not found"})
        self.handle_api_put(path)

    def do_DELETE(self):
        path = urlparse(self.path).path
        if not path.startswith("/api/"):
            return self.send_json(404, {"error": "Not found"})
        self.handle_api_delete(path)

    # --------------------------------------------------------
    # API GET HANDLERS
    # --------------------------------------------------------
    def handle_api_get(self, path):
        conn = None
        cur = None
        try:
            conn = get_conn()
            cur = conn.cursor(dictionary=True)

            if path == "/api/health":
                cur.execute("SELECT COUNT(*) AS cnt FROM trip_expenses")
                trip_cnt = cur.fetchone()["cnt"]
                cur.execute("SELECT COUNT(*) AS cnt FROM drivers")
                drv_cnt = cur.fetchone()["cnt"]
                return self.send_json(200, {
                    "ok": True,
                    "database": DB_NAME,
                    "tripCount": trip_cnt,
                    "driverCount": drv_cnt,
                })

            if path == "/api/vehicles":
                cur.execute("SELECT id, vehicle_number, vehicle_label, is_active FROM vehicles WHERE is_active = 1 ORDER BY id ASC")
                return self.send_json(200, {"vehicles": cur.fetchall()})

            if path == "/api/trips":
                cur.execute(
                    """
                    SELECT id, trip_date, vehicle_number, pickup_location, drop_location, description,
                           trip_amount, diesel_expense, toll_expense, driver_salary, other_expenses,
                           total_expenses, pending_amount, received_amount, profit_loss
                    FROM trip_expenses
                    ORDER BY trip_date ASC, id ASC
                    """
                )
                rows = [serialize_trip(r) for r in cur.fetchall()]
                return self.send_json(200, {"trips": rows})

            if path == "/api/drivers":
                cur.execute(
                    """
                    SELECT id, name, phone, place, joining_date, relieving_date, vehicle_number, notes
                    FROM drivers
                    ORDER BY id ASC
                    """
                )
                drv_rows = cur.fetchall()
                cur.execute(
                    """
                    SELECT id, driver_id, expense_date, amount, description
                    FROM driver_expenses
                    ORDER BY expense_date DESC, id DESC
                    """
                )
                exp_rows = cur.fetchall()
                exp_by_driver = {}
                for er in exp_rows:
                    did = er["driver_id"]
                    exp_by_driver.setdefault(did, []).append({
                        "id": er["id"],
                        "date": to_date_str(er["expense_date"]),
                        "amount": to_float(er["amount"]),
                        "desc": er["description"] or "",
                    })
                result = [serialize_driver(d, exp_by_driver.get(d["id"], [])) for d in drv_rows]
                return self.send_json(200, {"drivers": result})

            return self.send_json(404, {"error": f"Unknown API endpoint: {path}"})
        except Exception as exc:
            return self.send_json(500, {"error": str(exc)})
        finally:
            if cur:
                cur.close()
            if conn:
                conn.close()

     # --------------------------------------------------------
    # API POST HANDLERS
    # --------------------------------------------------------
    def handle_api_post(self, path):
        conn = None
        cur = None

        try:
            body = self.read_json_body()

            # =================================================
            # 1. SEND PASSWORD RESET OTP
            # =================================================
            if path == "/api/auth/send-otp":

                email = str(body.get("email", "")).strip().lower()
                registered_email = os.getenv("SMTP_USER", "").strip().lower()

                if not email or email != registered_email:
                    return self.send_json(400, {
                        "ok": False,
                        "error": "Invalid email address."
                    })

                otp = generate_otp()

                try:
                    send_otp_email(email, otp)

                    otp_store[email] = {
                        "otp_hash": hashlib.sha256(
                            otp.encode()
                        ).hexdigest(),
                        "expires": time.time() + 300,
                        "verified": False,
                        "attempts": 0
                    }

                    return self.send_json(200, {
                        "ok": True,
                        "message": "OTP sent successfully."
                    })

                except Exception as e:
                    print("OTP Email Error:", e)

                    return self.send_json(500, {
                        "ok": False,
                        "error": "Unable to send OTP email. Please try again."
                    })

            # =================================================
            # 2. VERIFY PASSWORD RESET OTP
            # =================================================
            if path == "/api/auth/verify-otp":

                email = str(body.get("email", "")).strip().lower()
                entered_otp = str(body.get("otp", "")).strip()

                record = otp_store.get(email)

                if not record:
                    return self.send_json(400, {
                        "ok": False,
                        "error": "Please request a new OTP."
                    })

                if time.time() > record["expires"]:
                    otp_store.pop(email, None)

                    return self.send_json(400, {
                        "ok": False,
                        "error": "OTP expired. Please request a new OTP."
                    })

                if record["attempts"] >= 5:
                    otp_store.pop(email, None)

                    return self.send_json(429, {
                        "ok": False,
                        "error": "Too many incorrect attempts. Request a new OTP."
                    })

                entered_hash = hashlib.sha256(
                    entered_otp.encode()
                ).hexdigest()

                if not secrets.compare_digest(
                    entered_hash,
                    record["otp_hash"]
                ):
                    record["attempts"] += 1

                    return self.send_json(400, {
                        "ok": False,
                        "error": "Incorrect OTP."
                    })

                record["verified"] = True
                record["reset_token"] = secrets.token_urlsafe(32)

                return self.send_json(200, {
                    "ok": True,
                    "reset_token": record["reset_token"],
                    "message": "OTP verified successfully."
                })

            # =================================================
            # 3. CONNECT TO DATABASE FOR OTHER API REQUESTS
            # =================================================
            conn = get_conn()
            cur = conn.cursor(dictionary=True)

            # =================================================
            # 4. AUTH LOGIN
            # =================================================
            if path == "/api/auth/login":

                identity = str(body.get("identity", "")).strip()
                password = str(body.get("password", ""))

                cur.execute(
                    "SELECT setting_key, setting_value FROM app_settings"
                )

                settings = {
                    r["setting_key"]: r["setting_value"]
                    for r in cur.fetchall()
                }

                owner_mobile = settings.get(
                    "owner_mobile", "8098414317"
                )

                owner_email = settings.get(
                    "owner_email", "elorytham@gmail.com"
                )

                owner_pwd = settings.get(
                    "owner_password", "Ajo@123"
                )

                if (
                    identity != owner_mobile
                    and identity.lower() != owner_email.lower()
                ):
                    return self.send_json(401, {
                        "ok": False,
                        "error": "Incorrect mobile number or email."
                    })

                if password != owner_pwd:
                    return self.send_json(401, {
                        "ok": False,
                        "error": "Incorrect password."
                    })

                return self.send_json(200, {
                    "ok": True,
                    "session": {
                        "name": "Owner",
                        "mobile": owner_mobile,
                        "email": owner_email
                    }
                })

            # =================================================
            # 5. RESET PASSWORD AFTER OTP VERIFICATION
            # =================================================
            if path == "/api/auth/reset-password":

                email = str(body.get("email", "")).strip().lower()
                new_pwd = str(body.get("password", ""))
                reset_token = str(body.get("reset_token", ""))

                record = otp_store.get(email)

                if not record or not record.get("verified"):
                    return self.send_json(401, {
                        "ok": False,
                        "error": "Please verify your OTP first."
                    })

                if time.time() > record["expires"]:
                    otp_store.pop(email, None)

                    return self.send_json(400, {
                        "ok": False,
                        "error": "Reset session expired. Request a new OTP."
                    })

                if not secrets.compare_digest(
                    reset_token,
                    record.get("reset_token", "")
                ):
                    return self.send_json(401, {
                        "ok": False,
                        "error": "Invalid reset token."
                    })

                if len(new_pwd) < 6:
                    return self.send_json(400, {
                        "ok": False,
                        "error": "Password must be at least 6 characters."
                    })

                cur.execute(
                    """
                    INSERT INTO app_settings
                    (setting_key, setting_value)
                    VALUES ('owner_password', %s)
                    ON DUPLICATE KEY UPDATE
                    setting_value = VALUES(setting_value)
                    """,
                    (new_pwd,)
                )

                conn.commit()

                # OTP and reset token can only be used once.
                otp_store.pop(email, None)

                return self.send_json(200, {
                    "ok": True,
                    "message": "Password reset successfully."
                })

            # =================================================
            # 6. CREATE TRIPS
            # =================================================
            if path == "/api/trips":

                items = (
                    body.get("trips")
                    if isinstance(body.get("trips"), list)
                    else [body]
                )

                inserted = []

                for item in items:

                    trip_date = str(
                        item.get("date", "")
                    ).strip()

                    vehicle = str(
                        item.get("vehicle", "")
                    ).strip()

                    if not trip_date or not vehicle:
                        continue

                    cur.execute(
                        """
                        INSERT INTO trip_expenses
                        (
                            trip_date,
                            vehicle_number,
                            pickup_location,
                            drop_location,
                            description,
                            trip_amount,
                            diesel_expense,
                            toll_expense,
                            driver_salary,
                            other_expenses,
                            pending_amount
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        """,
                        (
                            trip_date,
                            vehicle,
                            str(item.get("pickup", "")).strip(),
                            str(item.get("drop", "")).strip(),
                            str(item.get("desc", "")).strip(),
                            to_float(item.get("amount")),
                            to_float(item.get("diesel")),
                            to_float(item.get("toll")),
                            to_float(item.get("driver")),
                            to_float(item.get("other")),
                            to_float(item.get("pending"))
                        )
                    )

                    new_id = cur.lastrowid

                    cur.execute(
                        """
                        SELECT
                            id, trip_date, vehicle_number,
                            pickup_location, drop_location, description,
                            trip_amount, diesel_expense, toll_expense,
                            driver_salary, other_expenses,
                            total_expenses, pending_amount,
                            received_amount, profit_loss
                        FROM trip_expenses
                        WHERE id = %s
                        """,
                        (new_id,)
                    )

                    inserted.append(
                        serialize_trip(cur.fetchone())
                    )

                conn.commit()

                return self.send_json(201, {
                    "trips": inserted
                })

            # =================================================
            # 7. IMPORT LOCAL STORAGE TRIPS
            # =================================================
            if path == "/api/trips/import-local":

                items = (
                    body.get("trips")
                    if isinstance(body.get("trips"), list)
                    else []
                )

                cur.execute(
                    """
                    SELECT
                        trip_date, vehicle_number,
                        pickup_location, drop_location, description,
                        trip_amount, diesel_expense, toll_expense,
                        driver_salary, other_expenses, pending_amount
                    FROM trip_expenses
                    """
                )

                existing_sigs = set()

                for r in cur.fetchall():

                    sig = (
                        to_date_str(r["trip_date"]),
                        (r["vehicle_number"] or "").strip(),
                        (r["pickup_location"] or "").strip().lower(),
                        (r["drop_location"] or "").strip().lower(),
                        (r["description"] or "").strip().lower(),
                        round(to_float(r["trip_amount"]), 2),
                        round(to_float(r["diesel_expense"]), 2),
                        round(to_float(r["toll_expense"]), 2),
                        round(to_float(r["driver_salary"]), 2),
                        round(to_float(r["other_expenses"]), 2),
                        round(to_float(r["pending_amount"]), 2)
                    )

                    existing_sigs.add(sig)

                imported_count = 0

                for item in items:

                    trip_date = str(
                        item.get("date", "")
                    ).strip()[:10]

                    vehicle = str(
                        item.get("vehicle", "")
                    ).strip()

                    if not trip_date or not vehicle:
                        continue

                    pickup = str(item.get("pickup", "")).strip()
                    drop = str(item.get("drop", "")).strip()
                    desc = str(item.get("desc", "")).strip()

                    amt = round(to_float(item.get("amount")), 2)
                    diesel = round(to_float(item.get("diesel")), 2)
                    toll = round(to_float(item.get("toll")), 2)
                    driver_sal = round(to_float(item.get("driver")), 2)
                    other = round(to_float(item.get("other")), 2)
                    pending = round(to_float(item.get("pending")), 2)

                    sig = (
                        trip_date, vehicle,
                        pickup.lower(), drop.lower(), desc.lower(),
                        amt, diesel, toll, driver_sal, other, pending
                    )

                    if sig in existing_sigs:
                        continue

                    existing_sigs.add(sig)

                    cur.execute(
                        """
                        INSERT INTO trip_expenses
                        (
                            trip_date, vehicle_number,
                            pickup_location, drop_location, description,
                            trip_amount, diesel_expense, toll_expense,
                            driver_salary, other_expenses, pending_amount
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        """,
                        (
                            trip_date, vehicle, pickup, drop, desc,
                            amt, diesel, toll, driver_sal, other, pending
                        )
                    )

                    imported_count += 1

                conn.commit()

                return self.send_json(200, {
                    "imported": imported_count
                })

            # =================================================
            # 8. CREATE DRIVER
            # =================================================
            if path == "/api/drivers":

                name = str(body.get("name", "")).strip()
                vehicle = str(body.get("vehicle", "")).strip()

                if not name or not vehicle:
                    return self.send_json(400, {
                        "error": "Driver name and vehicle are required."
                    })

                jdate = str(
                    body.get("joiningDate", "")
                ).strip() or None

                rdate = str(
                    body.get("relievingDate", "")
                ).strip() or None

                cur.execute(
                    """
                    INSERT INTO drivers
                    (
                        name, phone, place, joining_date,
                        relieving_date, vehicle_number, notes
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        name,
                        str(body.get("phone", "")).strip(),
                        str(body.get("place", "")).strip(),
                        jdate,
                        rdate,
                        vehicle,
                        str(body.get("notes", "")).strip()
                    )
                )

                new_id = cur.lastrowid
                conn.commit()

                cur.execute(
                    """
                    SELECT
                        id, name, phone, place, joining_date,
                        relieving_date, vehicle_number, notes
                    FROM drivers
                    WHERE id = %s
                    """,
                    (new_id,)
                )

                return self.send_json(201, {
                    "driver": serialize_driver(cur.fetchone(), [])
                })

            # =================================================
            # 9. ADD DRIVER EXPENSE
            # =================================================
            m = re.match(
                r"^/api/drivers/(\d+)/expenses$",
                path
            )

            if m:

                driver_id = int(m.group(1))

                exp_date = str(
                    body.get("date", "")
                ).strip()

                amount = to_float(body.get("amount"))

                desc = str(
                    body.get("desc", "")
                ).strip()

                if not exp_date or amount <= 0 or not desc:
                    return self.send_json(400, {
                        "error": "Valid date, positive amount, and description are required."
                    })

                cur.execute(
                    """
                    INSERT INTO driver_expenses
                    (driver_id, expense_date, amount, description)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (
                        driver_id,
                        exp_date,
                        amount,
                        desc
                    )
                )

                new_exp_id = cur.lastrowid
                conn.commit()

                return self.send_json(201, {
                    "expense": {
                        "id": new_exp_id,
                        "date": exp_date,
                        "amount": amount,
                        "desc": desc
                    }
                })

            # =================================================
            # UNKNOWN API ENDPOINT
            # =================================================
            return self.send_json(404, {
                "error": f"Unknown API endpoint: {path}"
            })

        except Exception as exc:

            if conn:
                conn.rollback()

            print("POST API Error:", exc)

            return self.send_json(500, {
                "error": str(exc)
            })

        finally:

            if cur:
                cur.close()

            if conn:
                conn.close()
if __name__ == "__main__":
    init_pool()

    server = ThreadingHTTPServer((HOST, PORT), AjoRequestHandler)

    print(f"AJO LOGISTICS Server running on http://localhost:{PORT} (MySQL: {DB_NAME})")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
        server.server_close()