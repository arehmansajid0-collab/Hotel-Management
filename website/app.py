from datetime import date, datetime, time
from decimal import Decimal
from functools import wraps
from pathlib import Path
import os
import re
import sys

from flask import Flask, jsonify, redirect, request, send_from_directory, session

# Locate project root (parent of website/) so we can import database/connector.py
WEBSITE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = WEBSITE_DIR.parent
ASSETS_DIR = PROJECT_ROOT / "assets"

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database import connector  # Uses the exact same connector.py as the desktop app

app = Flask(__name__, static_folder=None)
app.secret_key = os.environ.get("GOTHAM_SECRET_KEY", "gotham-hotel-secret-key-2026")
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

# ---------------- Validation Constants (matching desktop app) ----------------

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
NAME_RE = re.compile(r"^[A-Za-z\s.'-]{2,60}$")
PHONE_ALLOWED_RE = re.compile(r"^\+?[\d\s\-()]{10,20}$")
ADDRESS_RE = re.compile(r"^[A-Za-z0-9\s,./#\-'()]{5,150}$")
ROOM_NO_RE = re.compile(r"^[A-Za-z0-9\-]{1,10}$")

ID_RULES = {
    "CNIC": {
        "regex": re.compile(r"^(\d{5}-\d{7}-\d|\d{13})$"),
        "error": "CNIC must be 13 digits (e.g. 31202-1234567-1).",
    },
    "Passport": {
        "regex": re.compile(r"^[A-Za-z0-9]{6,12}$"),
        "error": "Passport number must be 6 to 12 letters or digits.",
    },
    "Driver License": {
        "regex": re.compile(r"^[A-Za-z0-9\-]{5,20}$"),
        "error": "Driver License must be 5 to 20 letters, digits, or hyphens.",
    },
}

VALID_ROOM_TYPES = {"Single", "Double", "Suite", "Deluxe"}
VALID_ROOM_STATUSES = {"Available", "Occupied", "Maintenance"}
VALID_EMPLOYEE_POSITIONS = {"Manager", "Receptionist", "Cleaner"}
VALID_EMPLOYEE_STATUSES = {"Active", "Inactive"}


# ---------------- Helpers ----------------

def _serialize(obj):
    """Recursively convert PostgreSQL Decimal/date/time/datetime objects for JSON."""
    if isinstance(obj, Decimal):
        return float(obj)
    if isinstance(obj, datetime):
        return obj.strftime("%Y-%m-%d %H:%M")
    if isinstance(obj, date):
        return obj.isoformat()
    if isinstance(obj, time):
        return obj.strftime("%H:%M")
    if isinstance(obj, dict):
        return {k: _serialize(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_serialize(item) for item in obj]
    return obj


def _normalize_id_number(id_type: str, id_number: str) -> str:
    cleaned = id_number.strip()
    if id_type == "CNIC" and len(cleaned) == 13 and cleaned.isdigit():
        return f"{cleaned[:5]}-{cleaned[5:12]}-{cleaned[12]}"
    return cleaned.upper()


def _validate_customer_payload(data: dict):
    name = " ".join(str(data.get("full_name", "")).split())
    phone = " ".join(str(data.get("phone", "")).split())
    email = str(data.get("email", "")).strip()
    address = " ".join(str(data.get("address", "")).split())
    id_type = str(data.get("id_type", "")).strip()
    id_number = str(data.get("id_number", "")).strip()

    if not name or len(re.findall(r"[A-Za-z]", name)) < 2 or not NAME_RE.match(name):
        return None, "Full Name is required (2–60 characters, letters and basic punctuation only)."

    phone_digits = re.sub(r"\D", "", phone)
    if not phone or not PHONE_ALLOWED_RE.match(phone) or not (10 <= len(phone_digits) <= 15):
        return None, "Phone Number must contain 10 to 15 digits."

    if not email or len(email) > 100 or not EMAIL_RE.match(email):
        return None, "Please enter a valid email address (e.g. guest@example.com)."

    if not address or not ADDRESS_RE.match(address):
        return None, "Address must be 5 to 150 valid characters."

    if id_type not in ID_RULES:
        return None, "ID Type must be CNIC, Passport, or Driver License."

    if not id_number or not ID_RULES[id_type]["regex"].match(id_number):
        return None, ID_RULES[id_type]["error"]

    return {
        "full_name": name,
        "phone": phone,
        "email": email.lower(),
        "address": address,
        "id_type": id_type,
        "id_number": _normalize_id_number(id_type, id_number),
    }, None


def _validate_room_payload(data: dict, require_room_number: bool = True):
    room_number = str(data.get("room_number", "")).strip().upper()
    room_type = str(data.get("room_type", "")).strip()
    status = str(data.get("status", "Available")).strip()
    raw_price = data.get("price_per_night", "")

    if require_room_number:
        if not room_number or not ROOM_NO_RE.match(room_number):
            return None, "Room Number is required (1–10 letters, digits, or hyphens)."

    if room_type not in VALID_ROOM_TYPES:
        return None, "Room Type must be Single, Double, Suite, or Deluxe."

    if status not in VALID_ROOM_STATUSES:
        return None, "Status must be Available, Occupied, or Maintenance."

    try:
        price = round(float(raw_price), 2)
    except (TypeError, ValueError):
        return None, "Please enter a valid numeric Price per Night."

    if price <= 0:
        return None, "Price per Night must be greater than 0."

    return {
        "room_number": room_number,
        "room_type": room_type,
        "price_per_night": price,
        "status": status,
    }, None


def _validate_employee_payload(data: dict, is_update: bool = False):
    name = " ".join(str(data.get("full_name", "")).split())
    position = str(data.get("position", "")).strip()
    join_date = str(data.get("join_date", "")).strip()
    phone = " ".join(str(data.get("phone", "")).split())
    email = str(data.get("email", "")).strip()
    status = str(data.get("status", "Active")).strip()

    if not name or len(re.findall(r"[A-Za-z]", name)) < 2 or not NAME_RE.match(name):
        return None, "Full Name is required (2–60 characters, letters only)."

    if position not in VALID_EMPLOYEE_POSITIONS:
        return None, "Position must be Manager, Receptionist, or Cleaner."

    if join_date:
        try:
            date.fromisoformat(join_date)
        except ValueError:
            return None, "Join Date must be in YYYY-MM-DD format."
    elif not is_update:
        join_date = date.today().isoformat()

    phone_digits = re.sub(r"\D", "", phone)
    if not phone or not PHONE_ALLOWED_RE.match(phone) or not (10 <= len(phone_digits) <= 15):
        return None, "Phone Number must contain 10 to 15 digits."

    if not email or len(email) > 100 or not EMAIL_RE.match(email):
        return None, "Please enter a valid email address."

    if status not in VALID_EMPLOYEE_STATUSES:
        return None, "Status must be Active or Inactive."

    return {
        "full_name": name,
        "position": position,
        "join_date": join_date or None,
        "phone": phone,
        "email": email.lower(),
        "status": status,
    }, None


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("admin"):
            return jsonify({"ok": False, "error": "Authentication required. Please log in."}), 401
        return fn(*args, **kwargs)
    return wrapper


# ---------------- Page & Static File Routes ----------------

@app.route("/")
@app.route("/index.html")
def page_home():
    return send_from_directory(WEBSITE_DIR, "index.html")


@app.route("/booking")
@app.route("/booking.html")
def page_booking():
    return send_from_directory(WEBSITE_DIR, "booking.html")


@app.route("/admin")
@app.route("/admin/login")
@app.route("/admin_login.html")
def page_admin_login():
    if session.get("admin"):
        return redirect("/admin/dashboard")
    return send_from_directory(WEBSITE_DIR, "admin_login.html")


@app.route("/admin/dashboard")
@app.route("/admin_dashboard.html")
def page_admin_dashboard():
    if not session.get("admin"):
        return redirect("/admin/login")
    return send_from_directory(WEBSITE_DIR, "admin_dashboard.html")


@app.route("/css/<path:filename>")
def serve_css(filename):
    return send_from_directory(WEBSITE_DIR / "css", filename)


@app.route("/js/<path:filename>")
def serve_js(filename):
    return send_from_directory(WEBSITE_DIR / "js", filename)


@app.route("/assets/<path:filename>")
def serve_assets(filename):
    if not ASSETS_DIR.exists():
        return jsonify({"ok": False, "error": "Assets folder not found."}), 404
    return send_from_directory(ASSETS_DIR, filename)


# ---------------- Public API Routes ----------------

@app.route("/api/health", methods=["GET"])
def api_health():
    ok, msg = connector.test_connection()
    return jsonify({"ok": ok, "message": msg}), (200 if ok else 500)


@app.route("/api/hotel-info", methods=["GET"])
def api_hotel_info():
    settings = connector.get_hotel_settings() or {
        "hotel_name": "Gotham Hotel",
        "contact_email": "info@gothamhotel.com",
        "tax_rate": 10.0,
        "currency": "PKR",
        "default_check_in_time": "14:00",
        "default_check_out_time": "12:00",
    }
    summary = connector.get_room_status_summary()
    available_rooms = connector.get_available_rooms()
    return jsonify({
        "ok": True,
        "settings": _serialize(settings),
        "room_summary": _serialize(summary),
        "available_rooms": _serialize(available_rooms),
    })


@app.route("/api/rooms/available", methods=["GET"])
def api_available_rooms():
    rooms = connector.get_available_rooms()
    err = connector.get_last_error()
    if err and not rooms:
        return jsonify({"ok": False, "error": err}), 500
    return jsonify({"ok": True, "rooms": _serialize(rooms)})


@app.route("/api/bookings/next-id", methods=["GET"])
def api_next_booking_id():
    next_id = connector.get_next_booking_id()
    return jsonify({"ok": True, "next_booking_id": next_id or "Auto-generated"})


@app.route("/api/bookings/lookup/<booking_id>", methods=["GET"])
def api_lookup_booking(booking_id):
    bid = booking_id.strip().upper()
    if not bid:
        return jsonify({"ok": False, "error": "Booking ID is required."}), 400
    details = connector.get_booking_details(bid)
    err = connector.get_last_error()
    if err and not details:
        return jsonify({"ok": False, "error": err}), 500
    if not details:
        return jsonify({"ok": False, "error": f"Booking '{bid}' was not found."}), 404

    # Return only safe public reservation status details (mask private ID number)
    public_data = {
        "booking_id": details.get("booking_id"),
        "customer_name": details.get("customer_name"),
        "room_number": details.get("room_number"),
        "room_type": details.get("room_type"),
        "price_per_night": details.get("price_per_night"),
        "check_in_date": details.get("check_in_date"),
        "check_out_date": details.get("check_out_date"),
        "total_nights": details.get("total_nights"),
        "booking_status": details.get("booking_status"),
    }
    return jsonify({"ok": True, "booking": _serialize(public_data)})


@app.route("/api/bookings/online", methods=["POST"])
def api_online_booking():
    """Registers a new customer and reserves an available room (same flow as add_customer.py)."""
    data = request.get_json(silent=True) or {}

    customer_data, err = _validate_customer_payload(data)
    if err:
        return jsonify({"ok": False, "error": err}), 400

    room_number = str(data.get("room_number", "")).strip().upper()
    check_in = str(data.get("check_in_date", "")).strip()
    check_out = str(data.get("check_out_date", "")).strip()
    remarks = " ".join(str(data.get("remarks", "")).split())[:120] or None

    try:
        num_guests = int(data.get("num_guests", 1))
        if not (1 <= num_guests <= 10):
            return jsonify({"ok": False, "error": "Number of guests must be between 1 and 10."}), 400
    except (TypeError, ValueError):
        return jsonify({"ok": False, "error": "Invalid number of guests."}), 400

    if not room_number:
        return jsonify({"ok": False, "error": "Please select an available room to reserve."}), 400

    try:
        ci_date = date.fromisoformat(check_in)
        co_date = date.fromisoformat(check_out)
    except ValueError:
        return jsonify({"ok": False, "error": "Please provide valid Check-In and Check-Out dates."}), 400

    if co_date <= ci_date:
        return jsonify({"ok": False, "error": "Check-Out Date must be after Check-In Date."}), 400

    # Step 1: Save customer into PostgreSQL
    ok, customer_result = connector.add_customer(
        customer_data["full_name"],
        customer_data["phone"],
        customer_data["email"],
        customer_data["address"],
        customer_data["id_type"],
        customer_data["id_number"],
    )
    if not ok:
        return jsonify({"ok": False, "error": str(customer_result)}), 400

    customer_id = customer_result

    # Step 2: Reserve room (creates booking + marks room Occupied)
    booking_ok, booking_result = connector.add_booking(
        customer_id,
        room_number,
        check_in,
        check_out,
        num_guests=num_guests,
        remarks=remarks,
    )
    if not booking_ok:
        # Roll back customer save so guest can choose another room and retry
        connector.delete_customer(customer_id)
        return jsonify({"ok": False, "error": str(booking_result)}), 400

    booking_details = connector.get_booking_details(booking_result)
    return jsonify({
        "ok": True,
        "message": (
            f"Customer {customer_data['full_name']} ({customer_id}) registered successfully. "
            f"Booking {booking_result} confirmed for Room {room_number}."
        ),
        "customer_id": customer_id,
        "booking_id": booking_result,
        "room_number": room_number,
        "booking": _serialize(booking_details) if booking_details else None,
    }), 201


# ---------------- Admin Authentication API ----------------

@app.route("/api/admin/login", methods=["POST"])
def api_admin_login():
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip()
    password = str(data.get("password", ""))

    if not username or not password:
        return jsonify({"ok": False, "error": "Please enter both username and password."}), 400

    admin = connector.verify_admin_login(username, password)
    if not admin:
        db_err = connector.get_last_error()
        if db_err:
            return jsonify({"ok": False, "error": f"Database connection error: {db_err}"}), 500
        return jsonify({"ok": False, "error": "Invalid username or password."}), 401

    session["admin"] = _serialize(admin)
    return jsonify({"ok": True, "admin": session["admin"]})


@app.route("/api/admin/logout", methods=["POST"])
def api_admin_logout():
    session.pop("admin", None)
    return jsonify({"ok": True, "message": "Logged out successfully."})


@app.route("/api/admin/me", methods=["GET"])
def api_admin_me():
    admin = session.get("admin")
    if not admin:
        return jsonify({"ok": False, "authenticated": False}), 401
    return jsonify({"ok": True, "authenticated": True, "admin": admin})


# ---------------- Admin Overview API ----------------

@app.route("/api/admin/overview", methods=["GET"])
@admin_required
def api_admin_overview():
    rooms = connector.get_all_rooms()
    customers = connector.get_all_customers()
    employees = connector.get_all_employees()
    bookings = connector.get_all_bookings()

    stats = {
        "total_rooms": len(rooms),
        "available_rooms": sum(1 for r in rooms if r.get("status") == "Available"),
        "occupied_rooms": sum(1 for r in rooms if r.get("status") == "Occupied"),
        "maintenance_rooms": sum(1 for r in rooms if r.get("status") == "Maintenance"),
        "total_customers": len(customers),
        "total_employees": len(employees),
        "active_employees": sum(1 for e in employees if e.get("status") == "Active"),
        "total_bookings": len(bookings),
        "active_bookings": sum(
            1 for b in bookings if b.get("booking_status") in ("Confirmed", "Checked-In")
        ),
    }
    return jsonify({"ok": True, "stats": stats})


# ---------------- Admin Rooms CRUD API ----------------

@app.route("/api/admin/rooms", methods=["GET"])
@admin_required
def api_admin_get_rooms():
    keyword = request.args.get("q", "").strip()
    rooms = connector.search_rooms(keyword) if keyword else connector.get_all_rooms()
    err = connector.get_last_error()
    if err and not rooms:
        return jsonify({"ok": False, "error": err}), 500
    return jsonify({"ok": True, "rooms": _serialize(rooms)})


@app.route("/api/admin/rooms", methods=["POST"])
@admin_required
def api_admin_add_room():
    data = request.get_json(silent=True) or {}
    parsed, err = _validate_room_payload(data, require_room_number=True)
    if err:
        return jsonify({"ok": False, "error": err}), 400

    ok, result = connector.add_room(
        parsed["room_number"],
        parsed["room_type"],
        parsed["price_per_night"],
        parsed["status"],
    )
    if not ok:
        return jsonify({"ok": False, "error": str(result)}), 400
    return jsonify({"ok": True, "room_number": result, "message": f"Room {result} added successfully."}), 201


@app.route("/api/admin/rooms/<room_number>", methods=["PUT"])
@admin_required
def api_admin_update_room(room_number):
    data = request.get_json(silent=True) or {}
    parsed, err = _validate_room_payload(data, require_room_number=False)
    if err:
        return jsonify({"ok": False, "error": err}), 400

    ok, msg = connector.update_room(
        room_number,
        parsed["room_type"],
        parsed["price_per_night"],
        parsed["status"],
    )
    if not ok:
        return jsonify({"ok": False, "error": str(msg)}), 400
    return jsonify({"ok": True, "message": str(msg)})


@app.route("/api/admin/rooms/<room_number>/delete-info", methods=["GET"])
@admin_required
def api_admin_room_delete_info(room_number):
    info = connector.get_room_delete_info(room_number)
    if not info:
        return jsonify({"ok": False, "error": f"Room {room_number} not found."}), 404
    return jsonify({"ok": True, "info": _serialize(info)})


@app.route("/api/admin/rooms/<room_number>", methods=["DELETE"])
@admin_required
def api_admin_delete_room(room_number):
    ok, msg = connector.delete_room(room_number)
    if not ok:
        return jsonify({"ok": False, "error": str(msg)}), 400
    return jsonify({"ok": True, "message": str(msg)})


# ---------------- Admin Customers CRUD API ----------------

@app.route("/api/admin/customers", methods=["GET"])
@admin_required
def api_admin_get_customers():
    keyword = request.args.get("q", "").strip()
    customers = connector.search_customers(keyword) if keyword else connector.get_all_customers()
    err = connector.get_last_error()
    if err and not customers:
        return jsonify({"ok": False, "error": err}), 500
    return jsonify({"ok": True, "customers": _serialize(customers)})


@app.route("/api/admin/customers", methods=["POST"])
@admin_required
def api_admin_add_customer():
    data = request.get_json(silent=True) or {}
    parsed, err = _validate_customer_payload(data)
    if err:
        return jsonify({"ok": False, "error": err}), 400

    ok, result = connector.add_customer(
        parsed["full_name"],
        parsed["phone"],
        parsed["email"],
        parsed["address"],
        parsed["id_type"],
        parsed["id_number"],
    )
    if not ok:
        return jsonify({"ok": False, "error": str(result)}), 400
    return jsonify({"ok": True, "customer_id": result, "message": f"Customer {result} added successfully."}), 201


@app.route("/api/admin/customers/<customer_id>", methods=["PUT"])
@admin_required
def api_admin_update_customer(customer_id):
    data = request.get_json(silent=True) or {}
    parsed, err = _validate_customer_payload(data)
    if err:
        return jsonify({"ok": False, "error": err}), 400

    ok, msg = connector.update_customer(
        customer_id,
        parsed["full_name"],
        parsed["phone"],
        parsed["email"],
        parsed["address"],
        parsed["id_type"],
        parsed["id_number"],
    )
    if not ok:
        return jsonify({"ok": False, "error": str(msg)}), 400
    return jsonify({"ok": True, "message": str(msg)})


@app.route("/api/admin/customers/<customer_id>", methods=["DELETE"])
@admin_required
def api_admin_delete_customer(customer_id):
    ok, msg = connector.delete_customer(customer_id)
    if not ok:
        return jsonify({"ok": False, "error": str(msg)}), 400
    return jsonify({"ok": True, "message": str(msg)})


# ---------------- Admin Employees CRUD API ----------------

@app.route("/api/admin/employees", methods=["GET"])
@admin_required
def api_admin_get_employees():
    keyword = request.args.get("q", "").strip()
    employees = connector.search_employees(keyword) if keyword else connector.get_all_employees()
    err = connector.get_last_error()
    if err and not employees:
        return jsonify({"ok": False, "error": err}), 500
    return jsonify({"ok": True, "employees": _serialize(employees)})


@app.route("/api/admin/employees", methods=["POST"])
@admin_required
def api_admin_add_employee():
    data = request.get_json(silent=True) or {}
    parsed, err = _validate_employee_payload(data, is_update=False)
    if err:
        return jsonify({"ok": False, "error": err}), 400

    ok, result = connector.add_employee(
        parsed["full_name"],
        parsed["position"],
        parsed["join_date"],
        parsed["phone"],
        parsed["email"],
    )
    if not ok:
        return jsonify({"ok": False, "error": str(result)}), 400
    if parsed["status"] != "Active":
        connector.update_employee_status(result, parsed["status"])
    return jsonify({"ok": True, "employee_id": result, "message": f"Employee {result} added successfully."}), 201


@app.route("/api/admin/employees/<employee_id>", methods=["PUT"])
@admin_required
def api_admin_update_employee(employee_id):
    data = request.get_json(silent=True) or {}
    parsed, err = _validate_employee_payload(data, is_update=True)
    if err:
        return jsonify({"ok": False, "error": err}), 400

    ok, msg = connector.update_employee(
        employee_id,
        parsed["full_name"],
        parsed["position"],
        parsed["phone"],
        join_date=parsed["join_date"],
        email=parsed["email"],
        status=parsed["status"],
    )
    if not ok:
        return jsonify({"ok": False, "error": str(msg)}), 400
    return jsonify({"ok": True, "message": str(msg)})


@app.route("/api/admin/employees/<employee_id>", methods=["DELETE"])
@admin_required
def api_admin_delete_employee(employee_id):
    ok, msg = connector.delete_employee(employee_id)
    if not ok:
        return jsonify({"ok": False, "error": str(msg)}), 400
    return jsonify({"ok": True, "message": str(msg)})


# ---------------- Admin Bookings Actions API ----------------

@app.route("/api/admin/bookings", methods=["GET"])
@admin_required
def api_admin_get_bookings():
    bookings = connector.get_all_bookings()
    keyword = request.args.get("q", "").strip().lower()
    if keyword:
        bookings = [
            b for b in bookings
            if keyword in str(b.get("booking_id", "")).lower()
            or keyword in str(b.get("customer_name", "")).lower()
            or keyword in str(b.get("room_number", "")).lower()
            or keyword in str(b.get("booking_status", "")).lower()
        ]
    return jsonify({"ok": True, "bookings": _serialize(bookings)})


@app.route("/api/admin/bookings/<booking_id>/<action>", methods=["POST"])
@admin_required
def api_admin_booking_action(booking_id, action):
    action = action.strip().lower()
    if action == "checkin":
        ok, msg = connector.check_in_booking(booking_id)
    elif action == "checkout":
        ok, msg = connector.check_out_booking(booking_id)
    elif action == "cancel":
        ok, msg = connector.cancel_booking(booking_id)
    else:
        return jsonify({"ok": False, "error": "Unsupported booking action."}), 400

    if not ok:
        return jsonify({"ok": False, "error": str(msg)}), 400
    return jsonify({"ok": True, "message": str(msg)})


if __name__ == "__main__":
    print("==============================================")
    print("  Gotham Hotel Web Application")
    print(f"  Website Dir : {WEBSITE_DIR}")
    print(f"  Assets Dir  : {ASSETS_DIR}")
    print("  URL         : http://127.0.0.1:5000")
    print("==============================================")
    app.run(host="127.0.0.1", port=5000, debug=True)
