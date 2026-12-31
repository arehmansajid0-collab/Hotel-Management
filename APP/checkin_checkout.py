import sys

import sys
from pathlib import Path

import sys
from pathlib import Path

# Get project root directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Add project root to Python path (insert at 0 so local folders take priority)
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Import the connector module itself so connector.<func>() works
from database import connector

from PyQt6.QtCore import QDate, QRegularExpression
from PyQt6.QtGui import QFont, QRegularExpressionValidator
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDateEdit,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)
from theme import GOTHAM_QSS


EXTRA_QSS = """
QLabel {
    background-color: transparent;
    border: none;
}
QFrame#Card {
    border-radius: 14px;
}
"""


class CheckInOutWindow(QWidget):
    def __init__(self, booking_id=None):
        super().__init__()
        self.setWindowTitle("Check-In / Check-Out - Gotham Hotel")
        self.setMinimumSize(940, 620)
        self.resize(1020, 660)
        self.setStyleSheet(GOTHAM_QSS + EXTRA_QSS)

        self.mode = "Check-In"
        self.loaded_booking_id = None
        self.saved_paid = 0.0
        self._syncing_amounts = False

        self.setup_ui()
        self.set_mode("Check-In")

        if booking_id:
            self.load_booking(booking_id, show_errors=True)

    def setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 22)
        root.setSpacing(16)

        header_row = QHBoxLayout()
        header_row.setSpacing(12)

        title = QLabel("Front Desk  •  Check-In / Check-Out")
        title.setObjectName("Title")
        header_row.addWidget(title)
        header_row.addStretch()

        self.in_btn = QPushButton("Check-In")
        self.in_btn.setMinimumHeight(38)
        self.in_btn.setFixedWidth(130)
        self.in_btn.clicked.connect(lambda: self.set_mode("Check-In"))

        self.out_btn = QPushButton("Check-Out")
        self.out_btn.setObjectName("Secondary")
        self.out_btn.setMinimumHeight(38)
        self.out_btn.setFixedWidth(130)
        self.out_btn.clicked.connect(lambda: self.set_mode("Check-Out"))

        header_row.addWidget(self.in_btn)
        header_row.addWidget(self.out_btn)
        root.addLayout(header_row)

        body = QHBoxLayout()
        body.setSpacing(18)

        body.addWidget(self.create_guest_card(), 5)
        body.addWidget(self.create_stay_billing_card(), 5)
        root.addLayout(body, 1)

        bottom_row = QHBoxLayout()
        bottom_row.setSpacing(12)

        self.status_label = QLabel("Booking Status: —")
        font = QFont()
        font.setPointSize(10)
        font.setBold(True)
        self.status_label.setFont(font)
        bottom_row.addWidget(self.status_label)
        bottom_row.addStretch()

        clear_btn = QPushButton("Clear")
        clear_btn.setObjectName("Secondary")
        clear_btn.setMinimumHeight(40)
        clear_btn.setFixedWidth(120)
        clear_btn.clicked.connect(self.clear_form)

        self.confirm_btn = QPushButton("Confirm Check-In")
        self.confirm_btn.setMinimumHeight(40)
        self.confirm_btn.setFixedWidth(190)
        self.confirm_btn.clicked.connect(self.confirm_action)

        bottom_row.addWidget(clear_btn)
        bottom_row.addWidget(self.confirm_btn)
        root.addLayout(bottom_row)

    def create_guest_card(self):
        card = QFrame()
        card.setObjectName("Card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        heading = QLabel("Booking & Guest Information")
        heading.setObjectName("Title")
        layout.addWidget(heading)

        lookup_row = QHBoxLayout()
        lookup_row.setSpacing(10)

        self.booking_id = QLineEdit()
        self.booking_id.setPlaceholderText("e.g. B001, B002, B003")
        self.booking_id.setMinimumHeight(38)
        self.booking_id.setMaxLength(15)
        self.booking_id.returnPressed.connect(self.find_booking)

        find_btn = QPushButton("Find")
        find_btn.setMinimumHeight(38)
        find_btn.setFixedWidth(90)
        find_btn.clicked.connect(self.find_booking)

        lookup_row.addWidget(self.booking_id)
        lookup_row.addWidget(find_btn)
        layout.addLayout(self.make_field("Booking ID *", lookup_row))

        # Guest & ID fields are read-only because changes here aren't saved to customers table
        self.guest_name = QLineEdit()
        self.guest_name.setPlaceholderText("Loaded from booking")
        self.guest_name.setMinimumHeight(38)
        self.guest_name.setReadOnly(True)
        layout.addLayout(self.make_field("Guest Full Name", self.guest_name))

        contact_row = QHBoxLayout()
        contact_row.setSpacing(12)

        self.phone_input = QLineEdit()
        self.phone_input.setPlaceholderText("Loaded from booking")
        self.phone_input.setMinimumHeight(38)
        self.phone_input.setReadOnly(True)
        contact_row.addLayout(self.make_field("Phone Number", self.phone_input), 2)

        # Front-desk note only (not saved to DB yet)
        self.guests_spin = QSpinBox()
        self.guests_spin.setRange(1, 10)
        self.guests_spin.setMinimumHeight(38)
        contact_row.addLayout(self.make_field("No. of Guests", self.guests_spin), 1)

        layout.addLayout(contact_row)

        id_row = QHBoxLayout()
        id_row.setSpacing(12)

        self.id_type_combo = QComboBox()
        self.id_type_combo.addItems(["CNIC", "Passport", "Driver License"])
        self.id_type_combo.setMinimumHeight(38)
        self.id_type_combo.setEnabled(False)
        id_row.addLayout(self.make_field("ID Type", self.id_type_combo), 1)

        self.id_number_input = QLineEdit()
        self.id_number_input.setPlaceholderText("Loaded from booking")
        self.id_number_input.setMinimumHeight(38)
        self.id_number_input.setReadOnly(True)
        id_row.addLayout(self.make_field("ID Number", self.id_number_input), 2)

        layout.addLayout(id_row)

        # Front-desk note only (not saved to DB yet)
        self.remarks_input = QLineEdit()
        self.remarks_input.setPlaceholderText("e.g. Early arrival, extra pillow (front-desk note only)")
        self.remarks_input.setMinimumHeight(38)
        self.remarks_input.setMaxLength(120)
        layout.addLayout(self.make_field("Remarks / Special Requests", self.remarks_input))

        layout.addStretch()
        return card

    def create_stay_billing_card(self):
        card = QFrame()
        card.setObjectName("Card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        heading = QLabel("Room Stay & Billing Details")
        heading.setObjectName("Title")
        layout.addWidget(heading)

        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(12)

        # Room, dates, and rate come straight from the booking (read-only)
        self.room_no = QLineEdit()
        self.room_no.setPlaceholderText("—")
        self.room_no.setMinimumHeight(38)
        self.room_no.setReadOnly(True)

        self.room_type_combo = QComboBox()
        self.room_type_combo.addItems(["Single", "Double", "Suite", "Deluxe"])
        self.room_type_combo.setMinimumHeight(38)
        self.room_type_combo.setEnabled(False)

        grid.addLayout(self.make_field("Room Number", self.room_no), 0, 0)
        grid.addLayout(self.make_field("Room Type", self.room_type_combo), 0, 1)

        self.checkin_date = QDateEdit(QDate.currentDate())
        self.checkin_date.setCalendarPopup(True)
        self.checkin_date.setDisplayFormat("yyyy-MM-dd")
        self.checkin_date.setMinimumHeight(38)
        self.checkin_date.setEnabled(False)

        self.checkout_date = QDateEdit(QDate.currentDate().addDays(1))
        self.checkout_date.setCalendarPopup(True)
        self.checkout_date.setDisplayFormat("yyyy-MM-dd")
        self.checkout_date.setMinimumHeight(38)
        self.checkout_date.setEnabled(False)

        grid.addLayout(self.make_field("Check-In Date", self.checkin_date), 1, 0)
        grid.addLayout(self.make_field("Check-Out Date", self.checkout_date), 1, 1)

        # Key card is front-desk note only (not saved to DB yet)
        self.key_card_input = QLineEdit()
        self.key_card_input.setPlaceholderText("e.g. KC-101")
        self.key_card_input.setMinimumHeight(38)
        self.key_card_input.setMaxLength(15)

        self.payment_method = QComboBox()
        self.payment_method.addItems(["Cash", "Credit Card", "Debit Card"])
        self.payment_method.setMinimumHeight(38)

        grid.addLayout(self.make_field("Key Card No", self.key_card_input), 2, 0)
        grid.addLayout(self.make_field("Payment Method *", self.payment_method), 2, 1)

        money_validator = QRegularExpressionValidator(QRegularExpression(r"^\d{0,8}(\.\d{0,2})?$"))

        self.rate_input = QLineEdit("0")
        self.rate_input.setMinimumHeight(38)
        self.rate_input.setReadOnly(True)

        self.advance_input = QLineEdit("0")
        self.advance_input.setMinimumHeight(38)
        self.advance_input.setValidator(money_validator)
        self.advance_input.textChanged.connect(self.update_bill_summary)

        grid.addLayout(self.make_field("Rate per Night (PKR)", self.rate_input), 3, 0)
        grid.addLayout(self.make_field("Total Paid / Advance (PKR)", self.advance_input), 3, 1)

        self.extra_charges_input = QLineEdit("0")
        self.extra_charges_input.setMinimumHeight(38)
        self.extra_charges_input.setValidator(money_validator)
        self.extra_charges_input.textChanged.connect(self.update_bill_summary)

        self.balance_input = QLineEdit("0.00")
        self.balance_input.setMinimumHeight(38)
        self.balance_input.setReadOnly(True)
        self.balance_input.setValidator(money_validator)
        self.balance_input.textEdited.connect(self.on_balance_edited)

        grid.addLayout(self.make_field("Extra Charges (PKR)", self.extra_charges_input), 4, 0)
        grid.addLayout(self.make_field("Balance Due (PKR)", self.balance_input), 4, 1)

        layout.addLayout(grid)

        self.verification_check = QCheckBox("Guest ID verified & key card issued")
        layout.addWidget(self.verification_check)

        self.bill_summary_label = QLabel("Nights: 1  |  Total Bill: PKR 0.00")
        summary_font = QFont()
        summary_font.setPointSize(9)
        summary_font.setBold(True)
        self.bill_summary_label.setFont(summary_font)
        layout.addWidget(self.bill_summary_label)

        layout.addStretch()
        return card

    def make_field(self, label_text, widget_or_layout):
        box = QVBoxLayout()
        box.setSpacing(6)

        label = QLabel(label_text)
        font = QFont()
        font.setPointSize(9)
        font.setBold(True)
        label.setFont(font)

        box.addWidget(label)
        if isinstance(widget_or_layout, QWidget):
            box.addWidget(widget_or_layout)
        else:
            box.addLayout(widget_or_layout)
        return box

    def refresh_button_style(self, button):
        button.style().unpolish(button)
        button.style().polish(button)
        button.update()

    def set_mode(self, mode):
        self.mode = mode
        self.in_btn.setObjectName("" if mode == "Check-In" else "Secondary")
        self.out_btn.setObjectName("" if mode == "Check-Out" else "Secondary")
        self.refresh_button_style(self.in_btn)
        self.refresh_button_style(self.out_btn)

        self.verification_check.setChecked(False)

        # Keep Total Paid editable in both modes; make Balance Due editable in Check-Out
        self.advance_input.setReadOnly(False)

        if mode == "Check-In":
            self.confirm_btn.setText("Confirm Check-In")
            self.guests_spin.setEnabled(True)
            self.key_card_input.setEnabled(True)
            self.extra_charges_input.setText("0")
            self.extra_charges_input.setEnabled(False)
            self.balance_input.setReadOnly(True)
            self.verification_check.setText("Guest ID verified & key card issued")
        else:
            self.confirm_btn.setText("Confirm Check-Out")
            self.guests_spin.setEnabled(False)
            self.key_card_input.setEnabled(False)
            self.extra_charges_input.setEnabled(True)
            self.balance_input.setReadOnly(False)
            self.verification_check.setText("Room inspected, key card returned & bill settled")

        # Refresh Total Paid from DB safely (fallback to cached value if DB read fails)
        if self.loaded_booking_id:
            try:
                paid_so_far, _ = self.get_paid_amount_for_booking(self.loaded_booking_id)
                self.saved_paid = paid_so_far
            except Exception as err:
                QMessageBox.warning(
                    self,
                    "Database Warning",
                    f"Could not refresh paid amount for '{self.loaded_booking_id}'. "
                    f"Showing last loaded value.\n\n{err}",
                )
            self.advance_input.setText(f"{self.saved_paid:.2f}")

        self.update_bill_summary()

    def get_paid_amount_for_booking(self, bid):
        target = str(bid).strip().upper()
        total_paid = 0.0
        last_method = None

        for bill in connector.get_all_bills():
            if str(bill.get("booking_id") or "").strip().upper() == target:
                total_paid += float(bill.get("amount_paid") or 0)
                method = bill.get("payment_method")
                if last_method is None and method:
                    last_method = str(method)
        return round(total_paid, 2), last_method

    def find_booking(self):
        bid = self.booking_id.text().strip().upper()
        if not bid:
            QMessageBox.warning(self, "Search Error", "Enter a Booking ID to search.")
            self.booking_id.setFocus()
            return

        self.load_booking(bid, show_errors=True)

    def clear_booking_fields(self, keep_booking_id=False):
        self.loaded_booking_id = None
        self.saved_paid = 0.0
        if not keep_booking_id:
            self.booking_id.clear()
        self.guest_name.clear()
        self.phone_input.clear()
        self.id_type_combo.setCurrentIndex(0)
        self.id_number_input.clear()
        self.remarks_input.clear()
        self.room_no.clear()
        self.room_type_combo.setCurrentIndex(0)
        self.guests_spin.setValue(1)
        self.checkin_date.setDate(QDate.currentDate())
        self.checkout_date.setDate(QDate.currentDate().addDays(1))
        self.key_card_input.clear()
        self.payment_method.setCurrentIndex(0)
        self.rate_input.setText("0")
        self.advance_input.setText("0")
        self.extra_charges_input.setText("0")
        self.verification_check.setChecked(False)
        self.status_label.setText("Booking Status: —")
        self.update_bill_summary()

    def load_booking(self, bid, show_errors=True):
        bid = str(bid).strip().upper()
        try:
            data = connector.get_booking_details(bid)
            if not data:
                self.clear_booking_fields(keep_booking_id=True)
                if show_errors:
                    QMessageBox.information(
                        self,
                        "Not Found",
                        f"Booking '{bid}' was not found in the database.",
                    )
                return

            id_type = str(data.get("id_type") or "CNIC")
            id_number = str(data.get("id_number") or "")
            if not id_number:
                customer_id = data.get("customer_id")
                if customer_id is not None:
                    for cust in connector.get_all_customers():
                        if cust.get("customer_id") == customer_id:
                            id_type = str(cust.get("id_type") or "CNIC")
                            id_number = str(cust.get("id_number") or "")
                            break

            paid_so_far, last_method = self.get_paid_amount_for_booking(bid)

            check_in_raw = str(data.get("check_in_date") or "")[:10]
            check_out_raw = str(data.get("check_out_date") or "")[:10]
            check_in = QDate.fromString(check_in_raw, "yyyy-MM-dd")
            check_out = QDate.fromString(check_out_raw, "yyyy-MM-dd")

            room_number = str(data.get("room_number") or "")
            room_type = str(data.get("room_type") or "")
            rate = float(data.get("price_per_night") or 0)

            self.loaded_booking_id = bid
            self.saved_paid = paid_so_far

            self.booking_id.setText(bid)
            self.guest_name.setText(str(data.get("customer_name") or ""))
            self.phone_input.setText(str(data.get("customer_phone") or ""))

            # Reset front-desk-only fields and checkbox so previous guest data doesn't carry over
            self.guests_spin.setValue(1)
            self.remarks_input.clear()
            self.verification_check.setChecked(False)

            if self.id_type_combo.findText(id_type) >= 0:
                self.id_type_combo.setCurrentText(id_type)
            else:
                self.id_type_combo.setCurrentIndex(0)
            self.id_number_input.setText(id_number)

            self.room_no.setText(room_number)
            if self.room_type_combo.findText(room_type) >= 0:
                self.room_type_combo.setCurrentText(room_type)
            else:
                self.room_type_combo.setCurrentIndex(0)

            self.checkin_date.setDate(check_in if check_in.isValid() else QDate.currentDate())
            self.checkout_date.setDate(check_out if check_out.isValid() else QDate.currentDate().addDays(1))

            self.key_card_input.setText(f"KC-{room_number}" if room_number else "")
            if last_method and self.payment_method.findText(last_method) >= 0:
                self.payment_method.setCurrentText(last_method)
            else:
                self.payment_method.setCurrentIndex(0)

            self.rate_input.setText(f"{rate:.2f}")
            self.advance_input.setText(f"{paid_so_far:.2f}")
            self.extra_charges_input.setText("0")
            self.status_label.setText(f"Booking Status: {data.get('booking_status') or 'Unknown'}")
            self.update_bill_summary()
        except Exception as err:
            if show_errors:
                QMessageBox.critical(
                    self,
                    "Database Error",
                    f"Could not load booking '{bid}':\n{err}",
                )

    def parse_amount(self, text):
        try:
            cleaned = text.replace(",", "").strip()
            return float(cleaned) if cleaned else 0.0
        except ValueError:
            return 0.0

    def on_balance_edited(self):
        if self._syncing_amounts or self.mode != "Check-Out":
            return

        self._syncing_amounts = True
        try:
            nights = max(1, self.checkin_date.date().daysTo(self.checkout_date.date()))
            rate = self.parse_amount(self.rate_input.text())
            extras = self.parse_amount(self.extra_charges_input.text())
            room_charges = round(nights * rate, 2)
            total_bill = round(room_charges + extras, 2)

            balance_due = self.parse_amount(self.balance_input.text())
            implied_paid = max(0.0, round(total_bill - balance_due, 2))

            self.advance_input.blockSignals(True)
            self.advance_input.setText(f"{implied_paid:.2f}")
            self.advance_input.blockSignals(False)

            self.bill_summary_label.setText(
                f"Nights: {nights}  |  Room Charges: PKR {room_charges:,.2f}  |  Total Bill: PKR {total_bill:,.2f}"
            )
        finally:
            self._syncing_amounts = False

    def update_bill_summary(self):
        if self._syncing_amounts:
            return

        self._syncing_amounts = True
        try:
            nights = max(1, self.checkin_date.date().daysTo(self.checkout_date.date()))
            rate = self.parse_amount(self.rate_input.text())
            advance = self.parse_amount(self.advance_input.text())
            extras = self.parse_amount(self.extra_charges_input.text()) if self.mode == "Check-Out" else 0.0

            room_charges = round(nights * rate, 2)
            total_bill = round(room_charges + extras, 2)
            balance_due = max(0.0, round(total_bill - advance, 2))

            # Use plain decimal format (no commas) so Balance Due stays cleanly editable with money_validator
            self.balance_input.setText(f"{balance_due:.2f}")
            self.bill_summary_label.setText(
                f"Nights: {nights}  |  Room Charges: PKR {room_charges:,.2f}  |  Total Bill: PKR {total_bill:,.2f}"
            )
        finally:
            self._syncing_amounts = False

    def validate_form(self):
        bid = self.booking_id.text().strip().upper()

        if not bid:
            QMessageBox.warning(self, "Validation Error", "Booking ID is required.")
            self.booking_id.setFocus()
            return False

        if not self.loaded_booking_id or bid != self.loaded_booking_id:
            QMessageBox.warning(self, "Search First", "Click 'Find' to load this Booking ID before confirming.")
            self.booking_id.setFocus()
            return False

        nights = max(1, self.checkin_date.date().daysTo(self.checkout_date.date()))
        rate = self.parse_amount(self.rate_input.text())
        if rate <= 0:
            QMessageBox.warning(self, "Validation Error", "Room rate must be greater than 0.")
            return False

        extras = self.parse_amount(self.extra_charges_input.text()) if self.mode == "Check-Out" else 0.0
        total_bill = round((nights * rate) + extras, 2)
        advance = self.parse_amount(self.advance_input.text())

        if self.mode == "Check-Out":
            balance_due = self.parse_amount(self.balance_input.text())
            max_balance = max(0.0, round(total_bill - self.saved_paid, 2))
            if balance_due > max_balance:
                QMessageBox.warning(
                    self,
                    "Invalid Balance Due",
                    f"Balance Due (PKR {balance_due:,.2f}) cannot exceed the unpaid bill "
                    f"(PKR {max_balance:,.2f}).\nAdd Extra Charges if the total bill should be higher.",
                )
                self.balance_input.setFocus()
                return False

        if advance < self.saved_paid:
            QMessageBox.warning(
                self,
                "Invalid Amount",
                f"Total Paid / Advance cannot be less than what is already paid "
                f"(PKR {self.saved_paid:,.2f}).",
            )
            self.advance_input.setFocus()
            return False

        if advance > total_bill:
            reply = QMessageBox.question(
                self,
                "Overpayment Check",
                f"Entered paid amount (PKR {advance:,.2f}) is higher than the total bill "
                f"(PKR {total_bill:,.2f}).\n\nContinue anyway?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if reply != QMessageBox.StandardButton.Yes:
                return False

        if not self.verification_check.isChecked():
            QMessageBox.warning(
                self,
                "Verification Required",
                f"Please confirm: {self.verification_check.text()}.",
            )
            return False

        return True

    def confirm_action(self):
        if not self.validate_form():
            return

        bid = self.loaded_booking_id
        guest = self.guest_name.text().strip()
        room = self.room_no.text().strip().upper()
        method = self.payment_method.currentText()

        nights = max(1, self.checkin_date.date().daysTo(self.checkout_date.date()))
        rate = self.parse_amount(self.rate_input.text())
        advance = self.parse_amount(self.advance_input.text())
        extras = self.parse_amount(self.extra_charges_input.text()) if self.mode == "Check-Out" else 0.0
        room_charges = round(nights * rate, 2)
        total_bill = round(room_charges + extras, 2)

        try:
            booking = connector.get_booking_details(bid)
            if not booking:
                QMessageBox.warning(
                    self,
                    "Booking Not Found",
                    f"Booking '{bid}' no longer exists in the database.",
                )
                self.clear_form()
                return

            current_status = booking.get("booking_status", "")
            db_paid, _ = self.get_paid_amount_for_booking(bid)

            if advance < db_paid:
                QMessageBox.warning(
                    self,
                    "Invalid Amount",
                    f"Total Paid / Advance cannot be less than what is already paid "
                    f"(PKR {db_paid:,.2f}).",
                )
                self.load_booking(bid, show_errors=False)
                return

            if self.mode == "Check-In":
                if current_status != "Confirmed":
                    QMessageBox.warning(
                        self,
                        "Action Not Allowed",
                        f"Only Confirmed bookings can be checked in (current status: {current_status}).",
                    )
                    self.load_booking(bid, show_errors=False)
                    return

                ok, message = connector.check_in_booking(bid)
                if not ok:
                    QMessageBox.warning(self, "Database Error", str(message))
                    return

                payment_to_record = round(advance - db_paid, 2)
            else:
                if current_status != "Checked-In":
                    QMessageBox.warning(
                        self,
                        "Action Not Allowed",
                        f"Only Checked-In bookings can be checked out (current status: {current_status}).",
                    )
                    self.load_booking(bid, show_errors=False)
                    return

                payment_to_record = round(advance - db_paid, 2)

                # If entered Total Paid is less than Total Bill, let staff choose before checking out
                if advance < total_bill:
                    full_remaining = round(total_bill - db_paid, 2)
                    partial_due = round(total_bill - advance, 2)
                    reply = QMessageBox.question(
                        self,
                        "Settle Remaining Balance?",
                        f"Total Bill: PKR {total_bill:,.2f}\n"
                        f"Already Paid in DB: PKR {db_paid:,.2f}\n"
                        f"Entered Total Paid: PKR {advance:,.2f} (new payment: PKR {payment_to_record:,.2f})\n"
                        f"Remaining Balance: PKR {partial_due:,.2f}\n\n"
                        f"Yes  — Collect & record full remaining balance (PKR {full_remaining:,.2f})\n"
                        f"No   — Record only PKR {payment_to_record:,.2f} and leave PKR {partial_due:,.2f} due\n"
                        f"Cancel — Go back and edit",
                        QMessageBox.StandardButton.Yes
                        | QMessageBox.StandardButton.No
                        | QMessageBox.StandardButton.Cancel,
                    )
                    if reply == QMessageBox.StandardButton.Cancel:
                        return
                    if reply == QMessageBox.StandardButton.Yes:
                        payment_to_record = full_remaining

                ok, message = connector.check_out_booking(bid)
                if not ok:
                    QMessageBox.warning(self, "Database Error", str(message))
                    return

            payment_note = ""
            saved_payment = 0.0
            payment_failed = False

            if payment_to_record > 0:
                # NOTE: Verify what your connector expects as the 3rd arg (e.g. taxes vs extra_charges).
                pay_ok, pay_result = connector.save_billing_payment(
                    bid, room_charges, 0.0, total_bill, method, payment_to_record
                )
                if pay_ok:
                    saved_payment = payment_to_record
                    payment_note = f"\nPayment Recorded: PKR {payment_to_record:,.2f} (Bill #{pay_result})"
                else:
                    payment_failed = True
                    QMessageBox.warning(
                        self,
                        "Payment Save Warning",
                        f"{self.mode} succeeded, but the payment could not be saved:\n{pay_result}",
                    )

            remaining_balance = max(0.0, round(total_bill - (db_paid + saved_payment), 2))

            # Reload from DB so status and paid amount stay up to date
            self.load_booking(bid, show_errors=False)
            if payment_failed and self.mode == "Check-Out" and extras > 0:
                # Keep unpaid extra charges visible instead of wiping them back to 0
                self.extra_charges_input.setText(f"{extras:.2f}")
                self.update_bill_summary()

            QMessageBox.information(
                self,
                f"{self.mode} Confirmed",
                f"{self.mode} completed for {guest}\n"
                f"Booking ID: {bid}  |  Room: {room}\n"
                f"Payment Method: {method}\n"
                f"Total Bill: PKR {total_bill:,.2f}\n"
                f"Total Paid: PKR {db_paid + saved_payment:,.2f}\n"
                f"Balance Due: PKR {remaining_balance:,.2f}{payment_note}",
            )
        except Exception as err:
            QMessageBox.critical(
                self,
                "Unexpected Error",
                f"Could not complete {self.mode} for {bid}:\n{err}",
            )

    def clear_form(self):
        self.clear_booking_fields(keep_booking_id=False)
        self.booking_id.setFocus()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = CheckInOutWindow()
    win.show()
    sys.exit(app.exec())