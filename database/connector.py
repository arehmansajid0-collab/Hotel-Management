# connector.py - Database helper functions for Gotham Hotel Management System
# Install psycopg2 first: pip install psycopg2-binary
# Change the password in DB_CONFIG before running!

from datetime import date, timedelta
import psycopg2
from psycopg2.extras import RealDictCursor

DB_CONFIG = {
    "host": "localhost",
    "port": "5432",
    "database": "gotham_hotel_db",
    "user": "postgres",
    "password": "Add_your_password_here",
}

last_error = None


def get_last_error():
    return last_error


def get_connection():
    return psycopg2.connect(**DB_CONFIG)


def test_connection():
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT version();")
        version = cur.fetchone()[0]
        cur.close()
        return True, f"Connected!\n{version}"
    except Exception as e:
        last_error = str(e)
        return False, f"Connection failed: {e}"
    finally:
        if conn:
            conn.close()


# Helper to make next ID like A003, C005, E004, B004
def _generate_next_id(cur, table_key):
    table_info = {
        "admins": ("admins", "admin_id", "A"),
        "customers": ("customers", "customer_id", "C"),
        "employees": ("employees", "employee_id", "E"),
        "bookings": ("bookings", "booking_id", "B"),
    }
    table, col, prefix = table_info[table_key]

    cur.execute(f"SELECT {col} FROM {table};")
    max_num = 0
    for row in cur.fetchall():
        # Works with both RealDictCursor and normal tuple cursor
        val = row[col] if isinstance(row, dict) else row[0]
        if val.startswith(prefix) and val[len(prefix):].isdigit():
            num = int(val[len(prefix):])
            if num > max_num:
                max_num = num
    return f"{prefix}{max_num + 1:03d}"


def get_next_booking_id():
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor()
        next_id = _generate_next_id(cur, "bookings")
        cur.close()
        return next_id
    except Exception as e:
        last_error = str(e)
        print("Error in get_next_booking_id:", e)
        return None
    finally:
        if conn:
            conn.close()


# ---------------- Admins ----------------

def verify_admin_login(username, password):
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute(
            """
            SELECT admin_id, full_name, username, role, email, phone
            FROM admins
            WHERE username = %s AND password = %s;
            """,
            (username.strip().lower(), password),
        )
        row = cur.fetchone()
        cur.close()
        return dict(row) if row else None
    except Exception as e:
        last_error = str(e)
        print("Error in verify_admin_login:", e)
        return None
    finally:
        if conn:
            conn.close()


def add_admin(full_name, username, role, email, phone, password):
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        clean_user = username.strip().lower()
        clean_email = email.strip().lower()

        cur.execute("SELECT 1 FROM admins WHERE username = %s;", (clean_user,))
        if cur.fetchone():
            return False, f"Username '{clean_user}' is already taken."

        cur.execute("SELECT 1 FROM admins WHERE email = %s;", (clean_email,))
        if cur.fetchone():
            return False, f"Email '{clean_email}' is already registered."

        new_id = _generate_next_id(cur, "admins")
        cur.execute(
            """
            INSERT INTO admins (admin_id, full_name, username, role, email, phone, password)
            VALUES (%s, %s, %s, %s, %s, %s, %s);
            """,
            (new_id, full_name.strip(), clean_user, role, clean_email, phone.strip(), password),
        )
        conn.commit()
        cur.close()
        return True, new_id
    except Exception as e:
        if conn:
            conn.rollback()
        last_error = str(e)
        return False, f"Could not save admin: {e}"
    finally:
        if conn:
            conn.close()


def get_all_admins():
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute(
            """
            SELECT admin_id, full_name, username, role, email, phone, created_at
            FROM admins
            ORDER BY admin_id;
            """
        )
        rows = [dict(r) for r in cur.fetchall()]
        cur.close()
        return rows
    except Exception as e:
        last_error = str(e)
        print("Error in get_all_admins:", e)
        return []
    finally:
        if conn:
            conn.close()


# ---------------- Customers ----------------

def add_customer(full_name, phone, email, address, id_type, id_number):
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        clean_id = id_number.strip().upper()
        cur.execute(
            "SELECT 1 FROM customers WHERE id_type = %s AND id_number = %s;",
            (id_type, clean_id),
        )
        if cur.fetchone():
            return False, f"A customer with {id_type} '{clean_id}' already exists."

        new_id = _generate_next_id(cur, "customers")
        cur.execute(
            """
            INSERT INTO customers (customer_id, full_name, phone, email, address, id_type, id_number)
            VALUES (%s, %s, %s, %s, %s, %s, %s);
            """,
            (new_id, full_name.strip(), phone.strip(), email.strip().lower(), address.strip(), id_type, clean_id),
        )
        conn.commit()
        cur.close()
        return True, new_id
    except Exception as e:
        if conn:
            conn.rollback()
        last_error = str(e)
        return False, f"Could not save customer: {e}"
    finally:
        if conn:
            conn.close()


def get_all_customers():
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute(
            """
            SELECT customer_id, full_name, phone, email, address, id_type, id_number, created_at
            FROM customers
            ORDER BY customer_id;
            """
        )
        rows = [dict(r) for r in cur.fetchall()]
        cur.close()
        return rows
    except Exception as e:
        last_error = str(e)
        print("Error in get_all_customers:", e)
        return []
    finally:
        if conn:
            conn.close()


def search_customers(keyword):
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        text = f"%{keyword.strip().lower()}%"
        cur.execute(
            """
            SELECT customer_id, full_name, phone, email, address, id_type, id_number, created_at
            FROM customers
            WHERE LOWER(customer_id) LIKE %s
               OR LOWER(full_name) LIKE %s
               OR LOWER(phone) LIKE %s
               OR LOWER(email) LIKE %s
               OR LOWER(id_type) LIKE %s
               OR LOWER(id_number) LIKE %s
            ORDER BY customer_id;
            """,
            (text, text, text, text, text, text),
        )
        rows = [dict(r) for r in cur.fetchall()]
        cur.close()
        return rows
    except Exception as e:
        last_error = str(e)
        print("Error in search_customers:", e)
        return []
    finally:
        if conn:
            conn.close()


def update_customer(customer_id, full_name, phone, email, address, id_type, id_number):
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor()
        cid = customer_id.strip().upper()
        clean_id = id_number.strip().upper()

        cur.execute(
            "SELECT 1 FROM customers WHERE id_type = %s AND id_number = %s AND customer_id != %s;",
            (id_type, clean_id, cid),
        )
        if cur.fetchone():
            return False, f"Another customer already has {id_type} '{clean_id}'."

        cur.execute(
            """
            UPDATE customers
            SET full_name = %s, phone = %s, email = %s,
                address = %s, id_type = %s, id_number = %s
            WHERE customer_id = %s;
            """,
            (full_name.strip(), phone.strip(), email.strip().lower(), address.strip(), id_type, clean_id, cid),
        )
        updated = cur.rowcount > 0
        conn.commit()
        cur.close()
        return (True, "Customer updated.") if updated else (False, "Customer not found.")
    except Exception as e:
        if conn:
            conn.rollback()
        last_error = str(e)
        return False, f"Could not update customer: {e}"
    finally:
        if conn:
            conn.close()


def delete_customer(customer_id):
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM customers WHERE customer_id = %s;", (customer_id.strip().upper(),))
        deleted = cur.rowcount > 0
        conn.commit()
        cur.close()
        return (True, "Customer deleted.") if deleted else (False, "Customer not found.")
    except psycopg2.errors.ForeignKeyViolation:
        if conn:
            conn.rollback()
        msg = f"Cannot delete customer {customer_id}: they still have bookings."
        last_error = msg
        return False, msg
    except Exception as e:
        if conn:
            conn.rollback()
        last_error = str(e)
        return False, f"Could not delete customer: {e}"
    finally:
        if conn:
            conn.close()


# ---------------- Employees ----------------

def add_employee(full_name, position, join_date, phone, email):
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        clean_email = email.strip().lower()
        cur.execute("SELECT 1 FROM employees WHERE email = %s;", (clean_email,))
        if cur.fetchone():
            return False, f"Email '{clean_email}' is already used."

        new_id = _generate_next_id(cur, "employees")
        cur.execute(
            """
            INSERT INTO employees (employee_id, full_name, position, join_date, phone, email)
            VALUES (%s, %s, %s, %s, %s, %s);
            """,
            (new_id, full_name.strip(), position, join_date, phone.strip(), clean_email),
        )
        conn.commit()
        cur.close()
        return True, new_id
    except Exception as e:
        if conn:
            conn.rollback()
        last_error = str(e)
        return False, f"Could not save employee: {e}"
    finally:
        if conn:
            conn.close()


def get_all_employees():
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute(
            """
            SELECT employee_id, full_name, position, join_date, phone, email, status
            FROM employees
            ORDER BY employee_id;
            """
        )
        rows = [dict(r) for r in cur.fetchall()]
        cur.close()
        return rows
    except Exception as e:
        last_error = str(e)
        print("Error in get_all_employees:", e)
        return []
    finally:
        if conn:
            conn.close()


def search_employees(keyword):
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        text = f"%{keyword.strip().lower()}%"
        cur.execute(
            """
            SELECT employee_id, full_name, position, join_date, phone, email, status
            FROM employees
            WHERE LOWER(employee_id) LIKE %s
               OR LOWER(full_name) LIKE %s
               OR LOWER(position) LIKE %s
               OR LOWER(phone) LIKE %s
               OR LOWER(email) LIKE %s
               OR LOWER(status) LIKE %s
            ORDER BY employee_id;
            """,
            (text, text, text, text, text, text),
        )
        rows = [dict(r) for r in cur.fetchall()]
        cur.close()
        return rows
    except Exception as e:
        last_error = str(e)
        print("Error in search_employees:", e)
        return []
    finally:
        if conn:
            conn.close()


def update_employee(employee_id, full_name, position, phone, join_date=None, email=None, status=None):
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor()
        eid = employee_id.strip().upper()
        clean_email = email.strip().lower() if email else None

        if clean_email:
            cur.execute(
                "SELECT 1 FROM employees WHERE email = %s AND employee_id != %s;",
                (clean_email, eid),
            )
            if cur.fetchone():
                return False, f"Email '{clean_email}' is already used."

        cur.execute(
            """
            UPDATE employees
            SET full_name = %s,
                position = %s,
                phone = %s,
                join_date = COALESCE(%s, join_date),
                email = COALESCE(%s, email),
                status = COALESCE(%s, status)
            WHERE employee_id = %s;
            """,
            (full_name.strip(), position, phone.strip(), join_date, clean_email, status, eid),
        )
        updated = cur.rowcount > 0
        conn.commit()
        cur.close()
        return (True, "Employee updated.") if updated else (False, "Employee not found.")
    except Exception as e:
        if conn:
            conn.rollback()
        last_error = str(e)
        return False, f"Could not update employee: {e}"
    finally:
        if conn:
            conn.close()


def update_employee_status(employee_id, status):
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "UPDATE employees SET status = %s WHERE employee_id = %s;",
            (status, employee_id.strip().upper()),
        )
        updated = cur.rowcount > 0
        conn.commit()
        cur.close()
        return (True, "Status updated.") if updated else (False, "Employee not found.")
    except Exception as e:
        if conn:
            conn.rollback()
        last_error = str(e)
        return False, f"Could not update status: {e}"
    finally:
        if conn:
            conn.close()


def delete_employee(employee_id):
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM employees WHERE employee_id = %s;", (employee_id.strip().upper(),))
        deleted = cur.rowcount > 0
        conn.commit()
        cur.close()
        return (True, "Employee deleted.") if deleted else (False, "Employee not found.")
    except Exception as e:
        if conn:
            conn.rollback()
        last_error = str(e)
        return False, f"Could not delete employee: {e}"
    finally:
        if conn:
            conn.close()


# ---------------- Rooms ----------------

def add_room(room_number, room_type, price_per_night, status="Available"):
    global last_error
    last_error = None
    conn = None
    try:
        price = float(price_per_night)
        if price <= 0:
            return False, "Price must be greater than 0."

        conn = get_connection()
        cur = conn.cursor()
        room_no = room_number.strip().upper()

        cur.execute("SELECT 1 FROM rooms WHERE room_number = %s;", (room_no,))
        if cur.fetchone():
            return False, f"Room {room_no} already exists."

        cur.execute(
            """
            INSERT INTO rooms (room_number, room_type, price_per_night, status)
            VALUES (%s, %s, %s, %s);
            """,
            (room_no, room_type, price, status),
        )
        conn.commit()
        cur.close()
        return True, room_no
    except Exception as e:
        if conn:
            conn.rollback()
        last_error = str(e)
        return False, f"Could not save room: {e}"
    finally:
        if conn:
            conn.close()


def get_all_rooms():
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("SELECT room_number, room_type, price_per_night, status FROM rooms ORDER BY room_number;")
        rows = [dict(r) for r in cur.fetchall()]
        cur.close()
        return rows
    except Exception as e:
        last_error = str(e)
        print("Error in get_all_rooms:", e)
        return []
    finally:
        if conn:
            conn.close()


def get_available_rooms():
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute(
            """
            SELECT room_number, room_type, price_per_night, status
            FROM rooms
            WHERE status = 'Available'
            ORDER BY room_number;
            """
        )
        rows = [dict(r) for r in cur.fetchall()]
        cur.close()
        return rows
    except Exception as e:
        last_error = str(e)
        print("Error in get_available_rooms:", e)
        return []
    finally:
        if conn:
            conn.close()


def search_rooms(keyword):
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        text = f"%{keyword.strip().lower()}%"
        cur.execute(
            """
            SELECT room_number, room_type, price_per_night, status
            FROM rooms
            WHERE LOWER(room_number) LIKE %s
               OR LOWER(room_type) LIKE %s
               OR LOWER(status) LIKE %s
            ORDER BY room_number;
            """,
            (text, text, text),
        )
        rows = [dict(r) for r in cur.fetchall()]
        cur.close()
        return rows
    except Exception as e:
        last_error = str(e)
        print("Error in search_rooms:", e)
        return []
    finally:
        if conn:
            conn.close()


def update_room(room_number, room_type, price_per_night, status):
    global last_error
    last_error = None
    conn = None
    try:
        price = float(price_per_night)
        if price <= 0:
            return False, "Price must be greater than 0."

        conn = get_connection()
        cur = conn.cursor()
        room_no = room_number.strip().upper()
        cur.execute(
            """
            UPDATE rooms
            SET room_type = %s, price_per_night = %s, status = %s
            WHERE room_number = %s;
            """,
            (room_type, price, status, room_no),
        )
        updated = cur.rowcount > 0
        conn.commit()
        cur.close()
        return (True, "Room updated.") if updated else (False, f"Room {room_no} not found.")
    except Exception as e:
        if conn:
            conn.rollback()
        last_error = str(e)
        return False, f"Could not update room: {e}"
    finally:
        if conn:
            conn.close()


def update_room_status(room_number, new_status):
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor()
        room_no = room_number.strip().upper()
        cur.execute("UPDATE rooms SET status = %s WHERE room_number = %s;", (new_status, room_no))
        updated = cur.rowcount > 0
        conn.commit()
        cur.close()
        return (True, "Room status updated.") if updated else (False, f"Room {room_no} not found.")
    except Exception as e:
        if conn:
            conn.rollback()
        last_error = str(e)
        return False, f"Could not update room status: {e}"
    finally:
        if conn:
            conn.close()


def get_room_delete_info(room_number):
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        room_no = room_number.strip().upper()

        cur.execute("SELECT room_number, status FROM rooms WHERE room_number = %s;", (room_no,))
        room = cur.fetchone()
        if not room:
            cur.close()
            return None

        cur.execute("SELECT COUNT(*) AS cnt FROM bookings WHERE room_number = %s;", (room_no,))
        total = cur.fetchone()["cnt"]

        cur.execute(
            """
            SELECT COUNT(*) AS cnt FROM bookings
            WHERE room_number = %s AND status IN ('Confirmed', 'Checked-In');
            """,
            (room_no,),
        )
        active = cur.fetchone()["cnt"]
        cur.close()

        return {
            "room_number": room["room_number"],
            "status": room["status"],
            "total_bookings": int(total),
            "active_bookings": int(active),
        }
    except Exception as e:
        last_error = str(e)
        print("Error in get_room_delete_info:", e)
        return None
    finally:
        if conn:
            conn.close()


def delete_room(room_number):
    # Deletes Available/Maintenance room and clears its old bookings/bills.
    # Blocks deleting if Occupied or if it still has active bookings.
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        room_no = room_number.strip().upper()

        cur.execute("SELECT status FROM rooms WHERE room_number = %s;", (room_no,))
        room = cur.fetchone()
        if not room:
            return False, f"Room {room_no} not found."

        if room["status"] == "Occupied":
            return False, f"Room {room_no} is Occupied. Check out or cancel first."

        cur.execute(
            """
            SELECT COUNT(*) AS cnt FROM bookings
            WHERE room_number = %s AND status IN ('Confirmed', 'Checked-In');
            """,
            (room_no,),
        )
        if cur.fetchone()["cnt"] > 0:
            return False, f"Room {room_no} still has active bookings."

        # Remove old billing records and past bookings first
        cur.execute(
            "DELETE FROM billing_payments WHERE booking_id IN (SELECT booking_id FROM bookings WHERE room_number = %s);",
            (room_no,),
        )
        cur.execute("DELETE FROM bookings WHERE room_number = %s;", (room_no,))
        cur.execute("DELETE FROM rooms WHERE room_number = %s;", (room_no,))

        conn.commit()
        cur.close()
        return True, f"Room {room_no} deleted."
    except Exception as e:
        if conn:
            conn.rollback()
        last_error = str(e)
        return False, f"Could not delete room: {e}"
    finally:
        if conn:
            conn.close()


# ---------------- Bookings & Check-In / Check-Out ----------------

def add_booking(
    customer_id,
    room_number,
    check_in_date,
    check_out_date,
    employee_id=None,
    num_guests=1,
    key_card_no=None,
    remarks=None,
):
    global last_error
    last_error = None
    if str(check_out_date) <= str(check_in_date):
        return False, "Check-out date must be after check-in date."

    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        cid = customer_id.strip().upper()
        room_no = room_number.strip().upper()
        eid = employee_id.strip().upper() if employee_id else None

        cur.execute("SELECT 1 FROM customers WHERE customer_id = %s;", (cid,))
        if not cur.fetchone():
            return False, f"Customer {cid} does not exist."

        cur.execute("SELECT status FROM rooms WHERE room_number = %s;", (room_no,))
        room = cur.fetchone()
        if not room:
            return False, f"Room {room_no} does not exist."
        if room["status"] != "Available":
            return False, f"Room {room_no} is currently {room['status']}."

        new_id = _generate_next_id(cur, "bookings")
        cur.execute(
            """
            INSERT INTO bookings (
                booking_id, customer_id, room_number, employee_id,
                check_in_date, check_out_date, num_guests, key_card_no, remarks, status
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 'Confirmed');
            """,
            (new_id, cid, room_no, eid, check_in_date, check_out_date, int(num_guests), key_card_no, remarks),
        )
        cur.execute("UPDATE rooms SET status = 'Occupied' WHERE room_number = %s;", (room_no,))

        conn.commit()
        cur.close()
        return True, new_id
    except Exception as e:
        if conn:
            conn.rollback()
        last_error = str(e)
        return False, f"Could not create booking: {e}"
    finally:
        if conn:
            conn.close()


def update_booking(booking_id, room_number, check_in_date, check_out_date, num_guests=None, remarks=None):
    global last_error
    last_error = None
    if str(check_out_date) <= str(check_in_date):
        return False, "Check-out date must be after check-in date."

    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        bid = booking_id.strip().upper()
        new_room = room_number.strip().upper()

        cur.execute("SELECT room_number, status FROM bookings WHERE booking_id = %s;", (bid,))
        booking = cur.fetchone()
        if not booking:
            return False, f"Booking {bid} not found."
        if booking["status"] in ("Cancelled", "Checked-Out"):
            return False, f"Cannot edit a {booking['status']} booking."

        old_room = booking["room_number"]
        if new_room != old_room:
            cur.execute("SELECT status FROM rooms WHERE room_number = %s;", (new_room,))
            room = cur.fetchone()
            if not room:
                return False, f"Room {new_room} does not exist."
            if room["status"] != "Available":
                return False, f"Room {new_room} is currently {room['status']}."

            cur.execute("UPDATE rooms SET status = 'Available' WHERE room_number = %s;", (old_room,))
            cur.execute("UPDATE rooms SET status = 'Occupied' WHERE room_number = %s;", (new_room,))

        cur.execute(
            """
            UPDATE bookings
            SET room_number = %s,
                check_in_date = %s,
                check_out_date = %s,
                num_guests = COALESCE(%s, num_guests),
                remarks = COALESCE(%s, remarks)
            WHERE booking_id = %s;
            """,
            (new_room, check_in_date, check_out_date, num_guests, remarks, bid),
        )
        conn.commit()
        cur.close()
        return True, f"Booking {bid} updated."
    except Exception as e:
        if conn:
            conn.rollback()
        last_error = str(e)
        return False, f"Could not update booking: {e}"
    finally:
        if conn:
            conn.close()


def get_booking_details(booking_id):
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("SELECT * FROM booking_details_view WHERE booking_id = %s;", (booking_id.strip().upper(),))
        row = cur.fetchone()
        cur.close()
        return dict(row) if row else None
    except Exception as e:
        last_error = str(e)
        print("Error in get_booking_details:", e)
        return None
    finally:
        if conn:
            conn.close()


def get_all_bookings():
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("SELECT * FROM booking_details_view ORDER BY booking_id DESC;")
        rows = [dict(r) for r in cur.fetchall()]
        cur.close()
        return rows
    except Exception as e:
        last_error = str(e)
        print("Error in get_all_bookings:", e)
        return []
    finally:
        if conn:
            conn.close()


def cancel_booking(booking_id):
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        bid = booking_id.strip().upper()

        cur.execute("SELECT room_number, status FROM bookings WHERE booking_id = %s;", (bid,))
        booking = cur.fetchone()
        if not booking:
            return False, f"Booking {bid} not found."
        if booking["status"] != "Confirmed":
            return False, f"Only Confirmed bookings can be cancelled (current: {booking['status']})."

        cur.execute("UPDATE bookings SET status = 'Cancelled' WHERE booking_id = %s;", (bid,))
        cur.execute("UPDATE rooms SET status = 'Available' WHERE room_number = %s;", (booking["room_number"],))

        conn.commit()
        cur.close()
        return True, f"Booking {bid} cancelled."
    except Exception as e:
        if conn:
            conn.rollback()
        last_error = str(e)
        return False, f"Could not cancel booking: {e}"
    finally:
        if conn:
            conn.close()


def check_in_booking(booking_id, num_guests=None, key_card_no=None, remarks=None):
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        bid = booking_id.strip().upper()

        cur.execute("SELECT room_number, status FROM bookings WHERE booking_id = %s;", (bid,))
        booking = cur.fetchone()
        if not booking:
            return False, f"Booking {bid} not found."
        if booking["status"] != "Confirmed":
            return False, f"Only Confirmed bookings can check in (current: {booking['status']})."

        cur.execute(
            """
            UPDATE bookings
            SET status = 'Checked-In',
                actual_check_in = CURRENT_TIMESTAMP,
                num_guests = COALESCE(%s, num_guests),
                key_card_no = COALESCE(%s, key_card_no),
                remarks = COALESCE(%s, remarks)
            WHERE booking_id = %s;
            """,
            (num_guests, key_card_no, remarks, bid),
        )
        cur.execute("UPDATE rooms SET status = 'Occupied' WHERE room_number = %s;", (booking["room_number"],))

        conn.commit()
        cur.close()
        return True, f"Booking {bid} checked in."
    except Exception as e:
        if conn:
            conn.rollback()
        last_error = str(e)
        return False, f"Could not check in booking: {e}"
    finally:
        if conn:
            conn.close()


def check_out_booking(booking_id, remarks=None):
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        bid = booking_id.strip().upper()

        cur.execute("SELECT room_number, status FROM bookings WHERE booking_id = %s;", (bid,))
        booking = cur.fetchone()
        if not booking:
            return False, f"Booking {bid} not found."
        if booking["status"] != "Checked-In":
            return False, f"Only Checked-In bookings can check out (current: {booking['status']})."

        cur.execute(
            """
            UPDATE bookings
            SET status = 'Checked-Out',
                actual_check_out = CURRENT_TIMESTAMP,
                remarks = COALESCE(%s, remarks)
            WHERE booking_id = %s;
            """,
            (remarks, bid),
        )
        cur.execute("UPDATE rooms SET status = 'Available' WHERE room_number = %s;", (booking["room_number"],))

        conn.commit()
        cur.close()
        return True, f"Booking {bid} checked out."
    except Exception as e:
        if conn:
            conn.rollback()
        last_error = str(e)
        return False, f"Could not check out booking: {e}"
    finally:
        if conn:
            conn.close()


# ---------------- Billing & Payments ----------------

def get_paid_amount_for_booking(booking_id):
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "SELECT COALESCE(SUM(amount_paid), 0) FROM billing_payments WHERE booking_id = %s;",
            (booking_id.strip().upper(),),
        )
        paid = float(cur.fetchone()[0])
        cur.close()
        return round(paid, 2)
    except Exception as e:
        last_error = str(e)
        print("Error in get_paid_amount_for_booking:", e)
        return 0.0
    finally:
        if conn:
            conn.close()


def calculate_bill(booking_id, extra_charges=0.0):
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        bid = booking_id.strip().upper()

        cur.execute("SELECT * FROM booking_details_view WHERE booking_id = %s;", (bid,))
        booking = cur.fetchone()
        if not booking:
            cur.close()
            return None

        cur.execute("SELECT tax_rate, currency FROM hotel_settings ORDER BY setting_id LIMIT 1;")
        settings = cur.fetchone()
        tax_rate = float(settings["tax_rate"]) if settings else 10.0
        currency = settings["currency"] if settings else "PKR"

        cur.execute(
            "SELECT COALESCE(SUM(amount_paid), 0) AS paid FROM billing_payments WHERE booking_id = %s;",
            (bid,),
        )
        paid = round(float(cur.fetchone()["paid"]), 2)
        cur.close()

        nights = max(1, int(booking["total_nights"]))
        room_charges = round(nights * float(booking["price_per_night"]), 2)
        extras = round(max(0.0, float(extra_charges or 0)), 2)
        taxes = round(room_charges * tax_rate / 100, 2)
        total = round(room_charges + extras + taxes, 2)
        balance = round(max(0.0, total - paid), 2)

        return {
            "booking_id": booking["booking_id"],
            "customer_name": booking["customer_name"],
            "room_number": booking["room_number"],
            "nights": nights,
            "room_charges": room_charges,
            "extra_charges": extras,
            "tax_rate": tax_rate,
            "taxes": taxes,
            "total_amount": total,
            "amount_paid": paid,
            "balance_due": balance,
            "currency": currency,
        }
    except Exception as e:
        last_error = str(e)
        print("Error in calculate_bill:", e)
        return None
    finally:
        if conn:
            conn.close()


def save_billing_payment(booking_id, room_charges, taxes, total_amount, payment_method, amount_paid, extra_charges=0.0):
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor()
        bid = booking_id.strip().upper()

        cur.execute("SELECT 1 FROM bookings WHERE booking_id = %s;", (bid,))
        if not cur.fetchone():
            return False, f"Booking {bid} does not exist."

        cur.execute("SELECT COALESCE(SUM(amount_paid), 0) FROM billing_payments WHERE booking_id = %s;", (bid,))
        already_paid = float(cur.fetchone()[0])

        total_paid = round(already_paid + float(amount_paid), 2)
        total_val = round(float(total_amount), 2)

        if total_paid <= 0:
            pay_status = "Pending"
        elif total_paid < total_val:
            pay_status = "Partial"
        else:
            pay_status = "Paid"

        cur.execute(
            """
            INSERT INTO billing_payments (
                booking_id, room_charges, extra_charges, taxes, total_amount,
                payment_method, amount_paid, payment_status
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING bill_id;
            """,
            (bid, room_charges, extra_charges or 0, taxes, total_val, payment_method, amount_paid, pay_status),
        )
        bill_id = cur.fetchone()[0]
        conn.commit()
        cur.close()
        return True, bill_id
    except Exception as e:
        if conn:
            conn.rollback()
        last_error = str(e)
        return False, f"Could not save payment: {e}"
    finally:
        if conn:
            conn.close()


def get_all_bills():
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("SELECT * FROM revenue_report_view ORDER BY bill_id DESC;")
        rows = [dict(r) for r in cur.fetchall()]
        cur.close()
        return rows
    except Exception as e:
        last_error = str(e)
        print("Error in get_all_bills:", e)
        return []
    finally:
        if conn:
            conn.close()


def get_revenue_summary():
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute(
            """
            SELECT payment_method,
                   COUNT(*) AS total_bills,
                   COALESCE(SUM(amount_paid), 0) AS total_collected
            FROM billing_payments
            GROUP BY payment_method
            ORDER BY total_collected DESC;
            """
        )
        rows = [dict(r) for r in cur.fetchall()]
        cur.close()
        return rows
    except Exception as e:
        last_error = str(e)
        print("Error in get_revenue_summary:", e)
        return []
    finally:
        if conn:
            conn.close()


# ---------------- Reports ----------------

def get_sales_report(start_date, end_date):
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute(
            "SELECT * FROM sales_report_view WHERE report_date BETWEEN %s AND %s ORDER BY report_date;",
            (start_date, end_date),
        )
        rows = [dict(r) for r in cur.fetchall()]
        cur.close()
        return rows
    except Exception as e:
        last_error = str(e)
        print("Error in get_sales_report:", e)
        return []
    finally:
        if conn:
            conn.close()


def get_occupancy_report(start_date, end_date):
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        cur.execute("SELECT COUNT(*) AS cnt FROM rooms;")
        total_rooms = cur.fetchone()["cnt"]

        cur.execute(
            """
            SELECT room_number, check_in_date, check_out_date
            FROM bookings
            WHERE status IN ('Confirmed', 'Checked-In', 'Checked-Out')
              AND check_in_date <= %s
              AND check_out_date > %s;
            """,
            (end_date, start_date),
        )
        bookings = cur.fetchall()
        cur.close()

        # Simple day-by-day loop to count occupied rooms
        if isinstance(start_date, str):
            start_d = date.fromisoformat(start_date)
        else:
            start_d = start_date
        if isinstance(end_date, str):
            end_d = date.fromisoformat(end_date)
        else:
            end_d = end_date

        results = []
        current = start_d
        while current <= end_d:
            occupied = set()
            for b in bookings:
                if b["check_in_date"] <= current < b["check_out_date"]:
                    occupied.add(b["room_number"])

            if occupied:
                pct = round((len(occupied) / total_rooms) * 100, 1) if total_rooms > 0 else 0.0
                results.append({
                    "report_date": current,
                    "occupied_rooms": len(occupied),
                    "total_rooms": total_rooms,
                    "occupancy_pct": pct,
                })
            current += timedelta(days=1)

        return results
    except Exception as e:
        last_error = str(e)
        print("Error in get_occupancy_report:", e)
        return []
    finally:
        if conn:
            conn.close()


def get_customer_report(start_date, end_date):
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute(
            "SELECT * FROM customer_report_view WHERE report_date BETWEEN %s AND %s ORDER BY report_date;",
            (start_date, end_date),
        )
        rows = [dict(r) for r in cur.fetchall()]
        cur.close()
        return rows
    except Exception as e:
        last_error = str(e)
        print("Error in get_customer_report:", e)
        return []
    finally:
        if conn:
            conn.close()


def get_employee_report(start_date, end_date):
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute(
            "SELECT * FROM employee_report_view WHERE report_date BETWEEN %s AND %s ORDER BY report_date;",
            (start_date, end_date),
        )
        rows = [dict(r) for r in cur.fetchall()]
        cur.close()
        return rows
    except Exception as e:
        last_error = str(e)
        print("Error in get_employee_report:", e)
        return []
    finally:
        if conn:
            conn.close()


def get_room_report(start_date, end_date):
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute(
            """
            SELECT
                check_in_date AS report_date,
                COUNT(DISTINCT room_number) AS rooms_booked,
                STRING_AGG(DISTINCT room_number, ', ') AS room_numbers
            FROM bookings
            WHERE status != 'Cancelled'
              AND check_in_date BETWEEN %s AND %s
            GROUP BY check_in_date
            ORDER BY check_in_date;
            """,
            (start_date, end_date),
        )
        rows = [dict(r) for r in cur.fetchall()]
        cur.close()
        return rows
    except Exception as e:
        last_error = str(e)
        print("Error in get_room_report:", e)
        return []
    finally:
        if conn:
            conn.close()


def get_room_status_summary():
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("SELECT * FROM room_status_summary_view;")
        rows = [dict(r) for r in cur.fetchall()]
        cur.close()
        return rows
    except Exception as e:
        last_error = str(e)
        print("Error in get_room_status_summary:", e)
        return []
    finally:
        if conn:
            conn.close()


# ---------------- Settings ----------------

def get_hotel_settings():
    global last_error
    last_error = None
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("SELECT * FROM hotel_settings ORDER BY setting_id LIMIT 1;")
        row = cur.fetchone()
        cur.close()
        return dict(row) if row else None
    except Exception as e:
        last_error = str(e)
        print("Error in get_hotel_settings:", e)
        return None
    finally:
        if conn:
            conn.close()


def update_hotel_settings(hotel_name, tax_rate, currency, check_in_time, check_out_time, contact_email=None):
    global last_error
    last_error = None
    conn = None
    try:
        tax = float(tax_rate)
        if tax < 0 or tax > 100:
            return False, "Tax rate must be between 0 and 100."

        conn = get_connection()
        cur = conn.cursor()
        clean_email = contact_email.strip().lower() if contact_email else None

        cur.execute(
            """
            UPDATE hotel_settings
            SET hotel_name = %s,
                contact_email = COALESCE(%s, contact_email),
                tax_rate = %s,
                currency = %s,
                default_check_in_time = %s,
                default_check_out_time = %s,
                updated_at = CURRENT_TIMESTAMP
            WHERE setting_id = (SELECT setting_id FROM hotel_settings ORDER BY setting_id LIMIT 1);
            """,
            (hotel_name.strip(), clean_email, tax, currency.strip().upper(), check_in_time, check_out_time),
        )
        if cur.rowcount == 0:
            cur.execute(
                """
                INSERT INTO hotel_settings (
                    hotel_name, contact_email, tax_rate, currency, default_check_in_time, default_check_out_time
                ) VALUES (%s, %s, %s, %s, %s, %s);
                """,
                (
                    hotel_name.strip(),
                    clean_email or "info@gothamhotel.com",
                    tax,
                    currency.strip().upper(),
                    check_in_time,
                    check_out_time,
                ),
            )
        conn.commit()
        cur.close()
        return True, "Settings saved."
    except Exception as e:
        if conn:
            conn.rollback()
        last_error = str(e)
        return False, f"Could not save settings: {e}"
    finally:
        if conn:
            conn.close()


if __name__ == "__main__":
    ok, msg = test_connection()
    print(msg)
