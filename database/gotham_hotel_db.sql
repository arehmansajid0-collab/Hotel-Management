

-- CREATE DATABASE gotham_hotel_db;


-- Drop old views and tables first so we can re-run cleanly
DROP VIEW IF EXISTS room_status_summary_view;
DROP VIEW IF EXISTS employee_report_view;
DROP VIEW IF EXISTS customer_report_view;
DROP VIEW IF EXISTS sales_report_view;
DROP VIEW IF EXISTS revenue_report_view;
DROP VIEW IF EXISTS booking_details_view;

DROP TABLE IF EXISTS billing_payments;
DROP TABLE IF EXISTS bookings;
DROP TABLE IF EXISTS rooms;
DROP TABLE IF EXISTS employees;
DROP TABLE IF EXISTS customers;
DROP TABLE IF EXISTS admins;
DROP TABLE IF EXISTS hotel_settings;


-- 1. Admins table (used by admin_login.py and add_admin.py)
CREATE TABLE admins (
    admin_id VARCHAR(10) PRIMARY KEY,
    full_name VARCHAR(60) NOT NULL,
    username VARCHAR(25) NOT NULL UNIQUE,
    role VARCHAR(20) NOT NULL CHECK (role IN ('Super Admin', 'Hotel Admin', 'Manager')),
    email VARCHAR(100) NOT NULL UNIQUE,
    phone VARCHAR(20) NOT NULL,
    password VARCHAR(255) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);


-- 2. Customers table (used by add_customer.py and manage_customer.py)
CREATE TABLE customers (
    customer_id VARCHAR(10) PRIMARY KEY,
    full_name VARCHAR(60) NOT NULL,
    phone VARCHAR(20) NOT NULL,
    email VARCHAR(100) NOT NULL,
    address VARCHAR(150) NOT NULL,
    id_type VARCHAR(20) NOT NULL CHECK (id_type IN ('CNIC', 'Passport', 'Driver License')),
    id_number VARCHAR(20) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (id_type, id_number)
);


-- 3. Employees table (used by add_employee.py and manage_employee.py)
CREATE TABLE employees (
    employee_id VARCHAR(10) PRIMARY KEY,
    full_name VARCHAR(60) NOT NULL,
    position VARCHAR(30) NOT NULL CHECK (position IN ('Manager', 'Receptionist', 'Cleaner')),
    join_date DATE NOT NULL DEFAULT CURRENT_DATE,
    phone VARCHAR(20) NOT NULL,
    email VARCHAR(100) NOT NULL UNIQUE,
    status VARCHAR(20) NOT NULL DEFAULT 'Active' CHECK (status IN ('Active', 'Inactive'))
);


-- 4. Rooms table (used by add_room.py and manage_room.py)
CREATE TABLE rooms (
    room_number VARCHAR(10) PRIMARY KEY,
    room_type VARCHAR(20) NOT NULL CHECK (room_type IN ('Single', 'Double', 'Suite', 'Deluxe')),
    price_per_night NUMERIC(10, 2) NOT NULL CHECK (price_per_night > 0),
    status VARCHAR(20) NOT NULL DEFAULT 'Available' CHECK (status IN ('Available', 'Occupied', 'Maintenance'))
);


-- 5. Bookings table (bookings, booking_details, and checkin_checkout)
CREATE TABLE bookings (
    booking_id VARCHAR(10) PRIMARY KEY,
    customer_id VARCHAR(10) NOT NULL REFERENCES customers(customer_id) ON UPDATE CASCADE ON DELETE RESTRICT,
    room_number VARCHAR(10) NOT NULL REFERENCES rooms(room_number) ON UPDATE CASCADE ON DELETE RESTRICT,
    employee_id VARCHAR(10) REFERENCES employees(employee_id) ON UPDATE CASCADE ON DELETE SET NULL,
    check_in_date DATE NOT NULL,
    check_out_date DATE NOT NULL,
    num_guests INTEGER NOT NULL DEFAULT 1 CHECK (num_guests BETWEEN 1 AND 10),
    key_card_no VARCHAR(15),
    remarks VARCHAR(120),
    actual_check_in TIMESTAMP,
    actual_check_out TIMESTAMP,
    status VARCHAR(20) NOT NULL DEFAULT 'Confirmed'
        CHECK (status IN ('Confirmed', 'Checked-In', 'Checked-Out', 'Cancelled')),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (check_out_date > check_in_date)
);


-- 6. Billing and payments table
CREATE TABLE billing_payments (
    bill_id SERIAL PRIMARY KEY,
    booking_id VARCHAR(10) NOT NULL REFERENCES bookings(booking_id) ON UPDATE CASCADE ON DELETE CASCADE,
    room_charges NUMERIC(10, 2) NOT NULL CHECK (room_charges >= 0),
    extra_charges NUMERIC(10, 2) NOT NULL DEFAULT 0.00 CHECK (extra_charges >= 0),
    taxes NUMERIC(10, 2) NOT NULL DEFAULT 0.00 CHECK (taxes >= 0),
    total_amount NUMERIC(10, 2) NOT NULL CHECK (total_amount >= 0),
    payment_method VARCHAR(20) NOT NULL CHECK (payment_method IN ('Credit Card', 'Cash', 'Debit Card')),
    amount_paid NUMERIC(10, 2) NOT NULL DEFAULT 0.00 CHECK (amount_paid >= 0),
    payment_status VARCHAR(20) NOT NULL DEFAULT 'Pending' CHECK (payment_status IN ('Pending', 'Partial', 'Paid')),
    payment_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);


-- 7. Hotel settings table (used by settings.py)
CREATE TABLE hotel_settings (
    setting_id SERIAL PRIMARY KEY,
    hotel_name VARCHAR(100) NOT NULL DEFAULT 'Gotham Hotel',
    contact_email VARCHAR(100) NOT NULL DEFAULT 'info@gothamhotel.com',
    tax_rate NUMERIC(5, 2) NOT NULL DEFAULT 10.00 CHECK (tax_rate >= 0 AND tax_rate <= 100),
    currency VARCHAR(10) NOT NULL DEFAULT 'PKR' CHECK (currency IN ('PKR', 'USD', 'EUR', 'GBP')),
    default_check_in_time TIME NOT NULL DEFAULT '14:00:00',
    default_check_out_time TIME NOT NULL DEFAULT '12:00:00',
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);


-- Basic indexes for faster lookups
CREATE INDEX idx_customers_name ON customers(full_name);
CREATE INDEX idx_bookings_customer ON bookings(customer_id);
CREATE INDEX idx_bookings_room ON bookings(room_number);
CREATE INDEX idx_billing_booking ON billing_payments(booking_id);


-- ================= SAMPLE DATA =================

INSERT INTO hotel_settings (
    hotel_name, contact_email, tax_rate, currency, default_check_in_time, default_check_out_time
) VALUES (
    'Gotham Hotel', 'info@gothamhotel.com', 10.00, 'PKR', '14:00:00', '12:00:00'
);

-- Default login: admin / 1234
INSERT INTO admins (admin_id, full_name, username, role, email, phone, password) VALUES
('A001', 'System Admin', 'admin', 'Super Admin', 'admin@gothamhotel.com', '+92 300 1234567', '1234'),
('A002', 'Ahmed Raza', 'admin_ahmed', 'Hotel Admin', 'ahmed.admin@gothamhotel.com', '+92 301 7654321', 'gotham2026');

INSERT INTO customers (customer_id, full_name, phone, email, address, id_type, id_number, created_at) VALUES
('C001', 'Ahmed Khan', '+92 300 4128901', 'ahmed.khan@example.com', 'Model Town A, Bahawalpur', 'CNIC', '31202-4128901-1', '2026-11-01 10:15:00'),
('C002', 'Sara Ali', '+92 321 8845120', 'sara.ali@example.com', 'Satellite Town, Bahawalpur', 'CNIC', '31202-8845120-2', '2026-11-08 13:20:00'),
('C003', 'Usman Ahmed', '+92 333 9012456', 'usman.ahmed@example.com', 'Gulberg III, Lahore', 'Passport', 'PK9012456', '2026-11-15 11:45:00'),
('C004', 'Ayesha Malik', '+92 345 6671209', 'ayesha.malik@example.com', 'F-7 Markaz, Islamabad', 'Driver License', 'DL-667120', '2026-11-22 16:05:00');

INSERT INTO employees (employee_id, full_name, position, join_date, phone, email, status) VALUES
('E001', 'Bilal Tariq', 'Manager', '2025-01-15', '+92 302 1112233', 'bilal.manager@gothamhotel.com', 'Active'),
('E002', 'Hina Shah', 'Receptionist', '2025-06-10', '+92 304 4445566', 'hina.reception@gothamhotel.com', 'Active'),
('E003', 'Kamran Ali', 'Cleaner', '2025-09-01', '+92 306 7778899', 'kamran.staff@gothamhotel.com', 'Active');

-- 101 has confirmed B001, A102 has checked-in B003
INSERT INTO rooms (room_number, room_type, price_per_night, status) VALUES
('101', 'Single', 8500.00, 'Occupied'),
('102', 'Double', 12000.00, 'Available'),
('103', 'Double', 12000.00, 'Available'),
('104', 'Single', 8500.00, 'Available'),
('A102', 'Deluxe', 18000.00, 'Occupied'),
('201', 'Suite', 25000.00, 'Maintenance');

INSERT INTO bookings (
    booking_id, customer_id, room_number, employee_id,
    check_in_date, check_out_date, num_guests, key_card_no, remarks,
    actual_check_in, actual_check_out, status, created_at
) VALUES
('B001', 'C001', '101', 'E002', '2026-11-22', '2026-11-23', 1, NULL, 'Early check-in requested', NULL, NULL, 'Confirmed', '2026-11-20 10:00:00'),
('B002', 'C002', '102', 'E002', '2026-12-01', '2026-12-03', 2, 'KC-102', NULL, '2026-12-01 14:15:00', '2026-12-03 11:30:00', 'Checked-Out', '2026-11-29 12:30:00'),
('B003', 'C003', 'A102', 'E001', '2026-12-18', '2026-12-21', 2, 'KC-A102', 'Extra pillow', '2026-12-18 15:00:00', NULL, 'Checked-In', '2026-12-16 09:45:00');

INSERT INTO billing_payments (
    booking_id, room_charges, extra_charges, taxes, total_amount,
    payment_method, amount_paid, payment_status, payment_date
) VALUES
('B001', 8500.00, 0.00, 850.00, 9350.00, 'Credit Card', 8500.00, 'Partial', '2026-11-22 15:30:00'),
('B002', 24000.00, 0.00, 2400.00, 26400.00, 'Cash', 26400.00, 'Paid', '2026-12-03 11:35:00'),
('B003', 54000.00, 0.00, 5400.00, 59400.00, 'Debit Card', 59400.00, 'Paid', '2026-12-18 15:10:00');


-- ================= VIEWS =================

-- Joined booking info (used by booking_details.py and checkin_checkout.py)
CREATE VIEW booking_details_view AS
SELECT
    b.booking_id,
    c.customer_id,
    c.full_name AS customer_name,
    c.phone AS customer_phone,
    c.email AS customer_email,
    c.id_type,
    c.id_number,
    b.employee_id,
    r.room_number,
    r.room_type,
    r.price_per_night,
    b.check_in_date,
    b.check_out_date,
    (b.check_out_date - b.check_in_date) AS total_nights,
    b.num_guests,
    b.key_card_no,
    b.remarks,
    b.actual_check_in,
    b.actual_check_out,
    b.status AS booking_status,
    b.created_at
FROM bookings b
JOIN customers c ON b.customer_id = c.customer_id
JOIN rooms r ON b.room_number = r.room_number;

-- Bills with customer name, room number, and remaining balance
CREATE VIEW revenue_report_view AS
SELECT
    bp.bill_id,
    bp.booking_id,
    c.full_name AS customer_name,
    b.room_number,
    bp.room_charges,
    bp.extra_charges,
    bp.taxes,
    bp.total_amount,
    bp.amount_paid,
    GREATEST(
        bp.total_amount - COALESCE((
            SELECT SUM(bp2.amount_paid)
            FROM billing_payments bp2
            WHERE bp2.booking_id = bp.booking_id
              AND bp2.bill_id <= bp.bill_id
        ), 0),
        0.00
    ) AS balance_due,
    bp.payment_method,
    bp.payment_status,
    bp.payment_date
FROM billing_payments bp
JOIN bookings b ON bp.booking_id = b.booking_id
JOIN customers c ON b.customer_id = c.customer_id;

-- Daily sales summary for reports.py
CREATE VIEW sales_report_view AS
SELECT
    DATE(payment_date) AS report_date,
    COUNT(*) AS total_bills,
    COALESCE(SUM(room_charges), 0.00) AS room_charges,
    COALESCE(SUM(extra_charges), 0.00) AS extra_charges,
    COALESCE(SUM(taxes), 0.00) AS taxes,
    COALESCE(SUM(total_amount), 0.00) AS total_billed,
    COALESCE(SUM(amount_paid), 0.00) AS total_collected
FROM billing_payments
GROUP BY DATE(payment_date)
ORDER BY report_date;

-- Daily new customer count for reports.py
CREATE VIEW customer_report_view AS
SELECT
    DATE(created_at) AS report_date,
    COUNT(*) AS new_customers
FROM customers
GROUP BY DATE(created_at)
ORDER BY report_date;

-- Employee count grouped by join date for reports.py
CREATE VIEW employee_report_view AS
SELECT
    join_date AS report_date,
    COUNT(*) AS joined_count,
    SUM(CASE WHEN status = 'Active' THEN 1 ELSE 0 END) AS active_count,
    SUM(CASE WHEN status = 'Inactive' THEN 1 ELSE 0 END) AS inactive_count,
    STRING_AGG(DISTINCT position, ', ') AS positions
FROM employees
GROUP BY join_date
ORDER BY report_date;

-- Room count summary grouped by room type
CREATE VIEW room_status_summary_view AS
SELECT
    room_type,
    COUNT(*) AS total_rooms,
    SUM(CASE WHEN status = 'Available' THEN 1 ELSE 0 END) AS available_rooms,
    SUM(CASE WHEN status = 'Occupied' THEN 1 ELSE 0 END) AS occupied_rooms,
    SUM(CASE WHEN status = 'Maintenance' THEN 1 ELSE 0 END) AS maintenance_rooms,
    ROUND(AVG(price_per_night), 2) AS avg_price_per_night
FROM rooms
GROUP BY room_type
ORDER BY room_type;
