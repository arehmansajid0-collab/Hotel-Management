<<<<<<< HEAD
# Gotham Hotel Management System

![Python](https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Relational_DB-4169E1?logo=postgresql&logoColor=white)
![PyQt6](https://img.shields.io/badge/Desktop-PyQt6-41CD52?logo=qt&logoColor=white)
![Flask](https://img.shields.io/badge/Web_API-Flask_3.x-000000?logo=flask&logoColor=white)
![Status](https://img.shields.io/badge/Status-University_Final_Project-C8962E)

A full-stack, dual-interface **Hotel Management System** built around a centralized, normalized **PostgreSQL** database (`gotham_hotel_db`). Both the **PyQt6 Desktop Application** (for reception and administration) and the **Flask Web Portal & REST API** (for online guest bookings and remote admin operations) share a single database access layer (`database/connector.py`) to keep room availability, bookings, billing, and reports consistent in real time.

> **Course:** Database Systems — University Final Project  
> **Institution:** [Your University Name]  
> **Term:** [Semester / Year, e.g., Fall 2026]

---

## Table of Contents

- [Project Overview](#project-overview)
- [Key Features](#key-features)
- [System Architecture](#system-architecture)
- [Database Design](#database-design)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [REST API Reference](#rest-api-reference)
- [Installation & Setup](#installation--setup)
- [Default Demo Credentials & Sample Data](#default-demo-credentials--sample-data)
- [Security Notes & Known Limitations](#security-notes--known-limitations)
- [Future Updates & Roadmap](#future-updates--roadmap)
- [Contributors](#contributors)
- [License & Acknowledgments](#license--acknowledgments)

---

## Project Overview

Managing hotel operations across front-desk staff, administrators, and guests requires strong relational integrity so rooms cannot be double-booked, bills remain tied to valid reservations, and operational reports reflect accurate figures.

**Gotham Hotel Management System** solves this by placing all business rules inside a normalized **PostgreSQL** schema backed by foreign key constraints, `CHECK` constraints, unique identifiers, performance indexes, and SQL reporting views, exposed through:

1. **Desktop Client (`APP/`)** — A dark-and-gold themed **PyQt6** application tailored for receptionists and hotel admins, covering guest registration, check-in/check-out, room and staff management, billing, and CSV-exportable visual reports.
2. **Web Portal (`website/`)** — A responsive **Flask + HTML/CSS/JS** web application allowing guests to browse available rooms, make online bookings, and look up booking statuses, while giving admins a session-authenticated dashboard over REST API endpoints.

---

## Key Features

### Desktop Application (`PyQt6`)
- **Splash Screen & Dashboards:** Branded entry window (`Main.py`) routing to the **Reception Dashboard** and role-protected **Admin Dashboard**, styled with a centralized QSS theme (`theme.py`).
- **Guest, Staff & Admin Registration:** Dedicated forms (`add_customer.py`, `add_employee.py`, `add_admin.py`, `add_room.py`) with input validation (CNIC, Passport, and Driver License formats, phone, email, address, and room number rules).
- **CRUD Management Interfaces:** Interactive search, edit dialogs, and deletion workflows (`manage_customer.py`, `manage_room.py`, `manage_employee.py`).
- **Booking & Check-In / Check-Out Workflows:** Live booking viewer (`booking_details.py`) and complete arrival/departure handling (`checkin_checkout.py`) with key card tracking, extra charges, tax calculation, and payment status updates (`Pending`, `Partial`, `Paid`).
- **Analytics & Reports (`reports.py`):** Custom bar-chart visualization (`BarChartWidget`) supporting **5 report types**:
  - Sales Report (Revenue)
  - Occupancy Report (`%`)
  - Customer Report (New Guests)
  - Employee Report (Staff Joined)
  - Room Report (Rooms Booked)
  - One-click **CSV Export** for date-filtered report ranges.
- **Hotel Settings UI (`settings.py`):** Interface structured with General, Appearance, and Backup tabs (hotel name, contact email, currency).

### Web Portal & REST API (`Flask`)
- **Public Guest Pages:** Home showcase (`/`), Online Room Booking & Guest Registration (`/booking`), and live Booking Lookup.
- **Session-Protected Admin Console:** Login (`/admin/login`) and Admin Dashboard (`/admin/dashboard`) using `HttpOnly`, `SameSite=Lax` session cookies.
- **Shared Validation & Database Logic:** Mirrors desktop validation rules and imports `database/connector.py` directly—zero duplicated SQL logic.
- **JSON Serialization Layer:** Cleanly converts PostgreSQL `Decimal`, `date`, `time`, and `datetime` values for frontend consumption.

### Database Highlights
- **Referential Integrity:** Enforced `FOREIGN KEY` actions (`CASCADE`, `RESTRICT`, `SET NULL`) prevent orphaned bills or deleting rooms/customers with active booking history.
- **Domain & Business Constraints:** `CHECK` constraints validate roles, room types, statuses, tax rates (`0–100%`), guest counts (`1–10`), positive prices, and `check_out_date > check_in_date`.
- **Parameterized Queries & Transactions:** `database/connector.py` uses `psycopg2` parameterized `%s` queries with explicit `commit()` / `rollback()` handling to protect against SQL injection and partial writes.
- **Automated Prefixed IDs:** Generates readable sequential identifiers (`A001`, `C001`, `E001`, `B001`, etc.) via `_generate_next_id()`.
- **Pre-Aggregated SQL Views:** Six reporting and operational views accelerate dashboards, revenue tracking, and report generation.

---

## System Architecture

```text
+-------------------------------+       +----------------------------------+
|     PyQt6 Desktop Client      |       |     Web Browser (HTML/CSS/JS)    |
|  Splash • Reception • Admin   |       |  Home • Booking • Admin Portal   |
|  Check-In/Out • Reports (CSV) |       +----------------+-----------------+
+---------------+---------------+                        | HTTP / JSON
                |                                        v
                |                       +----------------------------------+
                |                       |    Flask Web Server & REST API   |
                |                       |       (website/app.py:5000)      |
                |                       +----------------+-----------------+
                |                                        |
                +------------------+---------------------+
                                   |
                                   v
                 +----------------------------------+
                 |  Shared Database Access Layer    |
                 |     (database/connector.py)      |
                 |  psycopg2 • RealDictCursor • Tx  |
                 +-----------------+----------------+
                                   |
                                   v
                 +----------------------------------+
                 |   PostgreSQL (gotham_hotel_db)   |
                 |  7 Tables • 4 Indexes • 6 Views  |
                 +----------------------------------+
```

---

## Database Design

### Entity-Relationship Overview

```text
+-------------+       1 : N       +------------------+       1 : N       +--------------------+
|  customers  |-------------------|     bookings     |-------------------|  billing_payments  |
|-------------|  customer_id      |------------------|  booking_id       |--------------------|
| PK cust_id  |  (RESTRICT/CASC)  | PK booking_id    |  (CASCADE/CASC)   | PK bill_id (SERIAL)|
+-------------+                   | FK customer_id   |                   | FK booking_id      |
                                  | FK room_number   |                   +--------------------+
+-------------+       1 : N       | FK employee_id   |
|    rooms    |-------------------|                  |
|-------------|  room_number      +--------+---------+
| PK room_no  |  (RESTRICT/CASC)           |
+-------------+                            | N : 1
                                           | employee_id (nullable, SET NULL/CASC)
                                  +--------+---------+
                                  |    employees     |
                                  |------------------|
                                  | PK employee_id   |
                                  +------------------+

Standalone Configuration / Access Tables:
  • admins         (PK admin_id)
  • hotel_settings (PK setting_id SERIAL)
```

### Core Tables (`database/gotham_hotel_db.sql`)

| Table | Primary Key | Purpose | Key Constraints |
| :--- | :--- | :--- | :--- |
| `admins` | `admin_id` (`VARCHAR(10)`) | Admin authentication & access control | `UNIQUE` username & email; `role` ∈ `{Super Admin, Hotel Admin, Manager}` |
| `customers` | `customer_id` (`VARCHAR(10)`) | Guest directory & ID verification | `UNIQUE (id_type, id_number)`; `id_type` ∈ `{CNIC, Passport, Driver License}` |
| `employees` | `employee_id` (`VARCHAR(10)`) | Hotel staff records | `UNIQUE` email; `position` ∈ `{Manager, Receptionist, Cleaner}`; `status` ∈ `{Active, Inactive}` |
| `rooms` | `room_number` (`VARCHAR(10)`) | Room inventory & nightly pricing | `room_type` ∈ `{Single, Double, Suite, Deluxe}`; `price_per_night > 0`; `status` ∈ `{Available, Occupied, Maintenance}` |
| `bookings` | `booking_id` (`VARCHAR(10)`) | Reservations & stay lifecycle | `check_out_date > check_in_date`; `num_guests` ∈ `[1, 10]`; `status` ∈ `{Confirmed, Checked-In, Checked-Out, Cancelled}`; FKs to `customers`, `rooms`, `employees` |
| `billing_payments` | `bill_id` (`SERIAL`) | Invoices, taxes & payment ledger | Non-negative monetary fields; `payment_method` ∈ `{Credit Card, Cash, Debit Card}`; `payment_status` ∈ `{Pending, Partial, Paid}`; FK to `bookings` |
| `hotel_settings` | `setting_id` (`SERIAL`) | Global hotel defaults | `tax_rate` ∈ `[0, 100]`; `currency` ∈ `{PKR, USD, EUR, GBP}`; default check-in/out times |

### Performance Indexes
- `idx_customers_name` on `customers(full_name)` — fast guest lookup by name
- `idx_bookings_customer` on `bookings(customer_id)` — fast customer reservation history
- `idx_bookings_room` on `bookings(room_number)` — fast room availability & overlap checks
- `idx_billing_booking` on `billing_payments(booking_id)` — fast payment aggregation per booking

### SQL Views (All Actively Consumed by `connector.py`)

| View | Description |
| :--- | :--- |
| `booking_details_view` | Joins `bookings`, `customers`, and `rooms` with calculated `total_nights` |
| `revenue_report_view` | Joins bills with guest and room info, computing cumulative `balance_due` per booking |
| `sales_report_view` | Daily aggregated bill count, room charges, extra charges, taxes, billed total, and collected total |
| `customer_report_view` | Daily count of newly registered customers |
| `employee_report_view` | Daily staff join counts split by Active/Inactive status with `STRING_AGG` of positions |
| `room_status_summary_view` | Room counts grouped by `room_type`, status breakdown, and average nightly rate |

---

## Tech Stack

| Layer | Technology | Version (Project Environment) |
| :--- | :--- | :--- |
| Language | Python | `3.14` |
| Database | PostgreSQL | Local server (port `5432`) |
| DB Driver | `psycopg2-binary` | `2.9.13` (`>=2.9.9` required) |
| Desktop GUI | PyQt6 (`PyQt6-Qt6`, `PyQt6-sip`) | `6.12.1` |
| Web Backend | Flask (with Werkzeug, Jinja2, Click, Blinker, ItsDangerous, MarkupSafe) | `3.1.3` (`>=3.0.0` required) |
| Web Frontend | HTML5, CSS3, Vanilla JavaScript (`fetch` API) | Standards-compliant |
| Export Format | CSV (Python standard `csv` module) | Built-in |

---

## Project Structure

```text
DataBase_Project/
├── APP/                        # PyQt6 Desktop Application
│   ├── Main.py                 # Entry point & splash screen
│   ├── theme.py                # Shared dark-and-gold QSS stylesheet (GOTHAM_QSS)
│   ├── reception_dashboard.py  # Reception operations hub
│   ├── admin_login.py          # Desktop admin authentication window
│   ├── admin_dashboard.py      # Administration & operations hub
│   ├── add_admin.py            # New admin registration form
│   ├── add_customer.py         # Guest registration form
│   ├── add_employee.py         # Employee registration form
│   ├── add_room.py             # Room registration form
│   ├── manage_customer.py      # Customer search, edit & delete
│   ├── manage_employee.py      # Employee management UI
│   ├── manage_room.py          # Room management & status updates
│   ├── booking_details.py      # Reservation details viewer
│   ├── checkin_checkout.py     # Check-in / check-out & billing workflow
│   ├── reports.py              # Visual bar charts, 5 reports & CSV export
│   └── settings.py             # Hotel settings window
├── database/                   # Database Layer
│   ├── gotham_hotel_db.sql     # Schema, constraints, indexes, seed data & views
│   └── connector.py            # Shared psycopg2 CRUD, billing & reporting module
├── website/                    # Flask Web Portal & REST API
│   ├── app.py                  # Flask server, page routes & REST API endpoints
│   ├── requirements.txt        # Web & DB dependencies
│   ├── index.html              # Public landing page
│   ├── booking.html            # Online booking & guest registration page
│   ├── admin_login.html        # Web admin login page
│   ├── admin_dashboard.html    # Web admin dashboard
│   ├── css/
│   │   └── style.css           # Web styling
│   └── js/
│       ├── api.js              # Fetch API wrapper
│       ├── main.js             # Landing page logic
│       ├── booking.js          # Booking & lookup interactions
│       ├── admin_login.js      # Login handling
│       └── admin_dashboard.js  # Admin CRUD & booking action logic
├── assets/                     # Media assets directory (images & background videos)
├── .gitignore                  # Recommended: exclude .venv/, __pycache__/, .env
└── README.md                   # Project documentation
```

---

## REST API Reference

### Public Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Service & database health check |
| `GET` | `/api/hotel-info` | Fetch hotel metadata from `hotel_settings` |
| `GET` | `/api/rooms/available` | List currently available rooms |
| `GET` | `/api/bookings/next-id` | Preview next auto-generated booking ID |
| `GET` | `/api/bookings/lookup/<booking_id>` | Look up a reservation by ID |
| `POST` | `/api/bookings/online` | Create a guest booking online (validated) |

### Admin Endpoints (Session Cookie Required)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/admin/login` | Authenticate admin and start session |
| `POST` | `/api/admin/logout` | Terminate active admin session |
| `GET` | `/api/admin/me` | Return current authenticated admin profile |
| `GET` | `/api/admin/overview` | Dashboard KPIs and summary metrics |
| `GET` / `POST` | `/api/admin/rooms` | List or create rooms |
| `PUT` / `DELETE` | `/api/admin/rooms/<room_number>` | Update or delete a room |
| `GET` | `/api/admin/rooms/<room_number>/delete-info` | Check booking constraints before deletion |
| `GET` / `POST` | `/api/admin/customers` | List or create customers |
| `PUT` / `DELETE` | `/api/admin/customers/<customer_id>` | Update or delete a customer |
| `GET` / `POST` | `/api/admin/employees` | List or create employees |
| `PUT` / `DELETE` | `/api/admin/employees/<employee_id>` | Update or delete an employee |
| `GET` | `/api/admin/bookings` | List/search bookings (supports `?q=<keyword>`) |
| `POST` | `/api/admin/bookings/<booking_id>/<action>` | Run booking action (`checkin`, `checkout`, `cancel`) |

---

## Installation & Setup

### Prerequisites
- **Python 3.10+** (developed on Python 3.14)
- **PostgreSQL** installed and running locally on port `5432`
- **Git** (optional, for cloning)

### 1. Clone the Repository & Create a Virtual Environment

```bash
git clone [https://github.com/](https://github.com/)<your-username>/<your-repo-name>.git
cd <your-repo-name>

python -m venv .venv
# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# macOS / Linux:
source .venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r website/requirements.txt
pip install PyQt6
```

### 3. Initialize the PostgreSQL Database

Create the database first (the `CREATE DATABASE` line in the SQL script is commented out), then run `gotham_hotel_db.sql`:

```bash
psql -U postgres -c "CREATE DATABASE gotham_hotel_db;"
psql -U postgres -d gotham_hotel_db -f database/gotham_hotel_db.sql
```

*(You can also execute `database/gotham_hotel_db.sql` inside pgAdmin's Query Tool after creating `gotham_hotel_db`.)*

### 4. Configure Database Credentials

Open `database/connector.py` and update `DB_CONFIG` with your local PostgreSQL credentials:

```python
DB_CONFIG = {
    "host": "localhost",
    "port": "5432",
    "database": "gotham_hotel_db",
    "user": "postgres",
    "password": "<your_postgres_password>",
}
```

Optionally set a custom Flask session secret key before starting the web app:

```bash
# Windows (PowerShell)
$env:GOTHAM_SECRET_KEY = "replace-with-a-strong-random-secret"
# macOS / Linux
export GOTHAM_SECRET_KEY="replace-with-a-strong-random-secret"
```

### 5. Run the Applications

**Option A — Desktop Application (PyQt6):**
```bash
cd APP
python Main.py
```

**Option B — Web Portal & REST API (Flask):**
```bash
python website/app.py
```
Then open `http://127.0.0.1:5000` in your browser.

---

## Default Demo Credentials & Sample Data

Loading `database/gotham_hotel_db.sql` populates ready-to-demo seed data:

- **Default Super Admin Login:** `admin` / `1234` *(change immediately outside local academic demos)*
- **Seeded Records:**
  - `1` hotel settings profile (`Gotham Hotel`, `10.00%` tax, `PKR`, check-in `14:00`, check-out `12:00`)
  - `2` admins (`A001`, `A002`)
  - `4` customers (`C001`–`C004` across CNIC, Passport, and Driver License IDs)
  - `3` employees (`E001`–`E003`: Manager, Receptionist, Cleaner)
  - `6` rooms (`101`, `102`, `103`, `104`, `A102`, `201` across Single, Double, Deluxe, and Suite)
  - `3` bookings (`B001` Confirmed, `B002` Checked-Out, `B003` Checked-In)
  - `3` billing/payment records (demonstrating `Partial` and `Paid` statuses)

---

## Security Notes & Known Limitations

- **Credentials & Passwords:** This academic prototype currently stores admin passwords in plain text in the seed data and reads database credentials from `DB_CONFIG` in `database/connector.py`. Before any production deployment, store credentials in environment variables or a secrets manager and hash passwords using `bcrypt`, `argon2`, or `werkzeug.security`.
- **Unwired Desktop Modules:** In the current snapshot, `APP/manage_employee.py` and `APP/settings.py` provide standalone UI screens that are not yet connected directly to `database/connector.py` (employee CRUD and hotel info are already accessible via `connector.py` and the web API).
- **Media Assets:** UI modules reference background images and videos under `assets/` (e.g., `Gaming Channel.png`, `hotel_bg.mp4`, `reception_bg.mp4`, `admin_bg.mp4`, `booking.mp4`, `customer.mp4`, `employee.mp4`, `room.mp4`). Supply your own media files locally if those files are excluded from Git.
- **Flask Development Server:** `website/app.py` runs with `debug=True` for local demonstrations; disable debug mode and deploy behind a WSGI server (such as Gunicorn) in production.

---

## Future Updates & Roadmap

### 1. Remote Cloud Database Deployment on Amazon AWS
To transition Gotham Hotel Management System from a single-machine local PostgreSQL setup to a centralized, remotely accessible multi-branch platform, we plan to migrate the database and backend infrastructure to **Amazon Web Services (AWS)**:

- **Managed Database (`Amazon RDS for PostgreSQL`):**
  - Host `gotham_hotel_db` on **Amazon RDS for PostgreSQL**, preserving our existing schema, constraints, indexes, and SQL views with minimal code changes.
  - Enable **automated daily backups**, **point-in-time recovery (PITR)**, and automated minor-version patching.
  - Scale from a small development instance class (for academic demos) to **Multi-AZ deployment** (automatic failover standby) and **Read Replicas** (to offload heavy analytics/reporting queries) as traffic grows.
- **Network Isolation & Security (`Amazon VPC`, `IAM`, `KMS`):**
  - Place the RDS instance inside **private VPC subnets** with no direct public internet exposure; allow inbound port `5432` strictly from the application tier via **Security Groups**.
  - Enforce **TLS/SSL encryption in transit** (`sslmode=require` in `psycopg2`) and **AWS KMS encryption at rest** for database storage, snapshots, and logs.
  - Replace hardcoded credentials in `DB_CONFIG` with **AWS Secrets Manager** (with automated secret rotation) or **IAM Database Authentication**.
- **API-First Remote Access & Compute Layer:**
  - Containerize and host the **Flask REST API** on **Amazon EC2**, **Elastic Beanstalk**, or **Amazon ECS** behind an **Application Load Balancer (ALB)** with HTTPS (AWS Certificate Manager).
  - Route desktop and future mobile clients through authenticated HTTPS API endpoints instead of exposing PostgreSQL directly to end-user devices, using **Amazon RDS Proxy** or **PgBouncer** for connection pooling.
- **Migration & Observability:**
  - Perform schema and data migration using **`pg_dump` / `pg_restore`** (or **AWS Database Migration Service** for minimal-downtime cutovers).
  - Configure **Amazon CloudWatch** alarms (CPU utilization, free storage, active connections, slow queries) integrated with **Amazon SNS** notifications.

### 2. Offline-First Local Database Copy & File Sync (Desktop & iOS Applications)
Because reception desks and mobile staff may experience unstable internet connectivity, we plan to introduce a resilient **offline-first local storage and synchronization system** for both the **PyQt6 Desktop App** and a planned **iOS Application**:

- **Encrypted Local File Copy / Embedded Store:**
  - **Desktop (PyQt6):** Maintain a lightweight local mirror of essential operational tables (`rooms`, active `bookings`, `customers`, `hotel_settings`) using an embedded **SQLite** database (optionally encrypted via SQLCipher) or atomic JSON snapshot files stored in the OS application data directory.
  - **iOS (Planned Swift/SwiftUI App):** Persist a synchronized local copy using **SQLite / Core Data / SwiftData**, protected at rest by **iOS Data Protection** and storing encryption keys and API tokens in the **iOS Keychain**.
- **Offline Reads & Durable Write Queue (Outbox Pattern):**
  - When the AWS backend is unreachable, the client switches seamlessly into **Offline Mode**, displays a clear offline badge with the *last synced timestamp*, and serves read queries directly from the local copy.
  - Offline mutations (new customer registrations, draft bookings, check-in/out events, or remarks) are appended to a persistent **local transaction queue / write-ahead journal file** containing a **UUID idempotency key**, record payload, user ID, and UTC timestamp—ensuring zero data loss across app restarts.
- **Automatic Sync & Atomic Cache Updates:**
  - A background synchronization worker monitors network reachability; once connectivity returns, it replays queued mutations in order to the remote Flask/AWS API (ignoring duplicates via idempotency keys) and pulls incremental changes using `updated_at` cursors or row version stamps.
  - Snapshot updates use **write-to-temp-file then atomic rename** combined with **SHA-256 checksum verification** to prevent corrupted local database copies during sudden shutdowns.
- **Conflict Resolution Rules:**
  - **Double-Booking Protection:** Reservations created offline are flagged locally as *"Pending Server Confirmation"* until validated against the authoritative **AWS PostgreSQL** instance to guarantee room exclusivity.
  - **Non-Booking Edits:** Updates to customer contact info or remarks follow timestamp-based merging with an admin-review conflict log when simultaneous edits occur on separate devices.

### 3. Additional Planned Enhancements
- Password hashing (`bcrypt` / `argon2` / `werkzeug.security`) and Role-Based Access Control (RBAC) enforcement across both desktop and web layers.
- Connecting `APP/settings.py` and `APP/manage_employee.py` directly to `database/connector.py` (including database backup triggers).
- Automated testing suite (`pytest`) covering overlap detection, billing math, and REST API endpoints.

---

## Contributors

| Name | Roll Number | Role |
| :--- | :--- | :--- |
| Abdul Rehman| F25BDATS1M02008 | Database Design & Backend / Desktop GUI |
| Muhammad Usman| F25BDATS1M02023 |  Web Portal  |


*(Supervised by: Sir Sohail Qureshi, Department of Data Science)*

---

## License & Acknowledgments

This project was developed for educational purposes as part of the **Database Systems** final project curriculum.  
Specify a license (e.g., MIT License) by adding a `LICENSE` file if you intend to open-source it.

**Acknowledgments:** Thanks to our Database Systems course instructor, lab engineers, and the open-source communities behind **PostgreSQL**, **PyQt6**, **Flask**, and **psycopg2**.
=======
