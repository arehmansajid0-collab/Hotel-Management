import re
import sys
from PyQt6.QtCore import QRegularExpression, Qt
from PyQt6.QtGui import QRegularExpressionValidator
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QComboBox,
    QDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

try:
    from theme import GOTHAM_QSS
except ImportError:
    GOTHAM_QSS = ""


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



TRANSPARENT_TEXT_QSS = """
QLabel {
    background-color: transparent;
    border: none;
}
"""


class EditCustomerDialog(QDialog):
    ID_RULES = {
        "CNIC": {
            "placeholder": "e.g. 31202-1234567-1",
            "input_regex": r"^[\d-]{0,15}$",
            "max_length": 15,
            "submit_regex": r"^(\d{5}-\d{7}-\d|\d{13})$",
            "error": "CNIC must be 13 digits (e.g. 31202-1234567-1).",
        },
        "Passport": {
            "placeholder": "e.g. AB1234567",
            "input_regex": r"^[A-Za-z0-9]{0,12}$",
            "max_length": 12,
            "submit_regex": r"^[A-Za-z0-9]{6,12}$",
            "error": "Passport number must be 6 to 12 letters or digits.",
        },
        "Driver License": {
            "placeholder": "e.g. DL-987654",
            "input_regex": r"^[A-Za-z0-9\-]{0,20}$",
            "max_length": 20,
            "submit_regex": r"^[A-Za-z0-9\-]{5,20}$",
            "error": "Driver License must be 5 to 20 letters, digits, or hyphens.",
        },
    }

    EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")

    def __init__(self, customer, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Edit Customer")
        self.setFixedWidth(420)
        self.setStyleSheet(GOTHAM_QSS + TRANSPARENT_TEXT_QSS)

        self.updated_customer = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        title = QLabel("Edit Customer Details")
        title.setObjectName("Title")
        layout.addWidget(title)

        form = QFormLayout()
        form.setSpacing(10)

        self.id_input = QLineEdit(str(customer[0]))
        self.id_input.setReadOnly(True)
        self.id_input.setMinimumHeight(34)

        self.name_input = QLineEdit(str(customer[1]))
        self.name_input.setMinimumHeight(34)
        self.name_input.setMaxLength(60)
        self.name_input.setValidator(
            QRegularExpressionValidator(QRegularExpression(r"^[A-Za-z\s.'-]{0,60}$"), self.name_input)
        )

        self.phone_input = QLineEdit(str(customer[2]))
        self.phone_input.setMinimumHeight(34)
        self.phone_input.setMaxLength(20)
        self.phone_input.setValidator(
            QRegularExpressionValidator(QRegularExpression(r"^\+?[\d\s\-()]{0,20}$"), self.phone_input)
        )

        self.email_input = QLineEdit(str(customer[3]))
        self.email_input.setMinimumHeight(34)
        self.email_input.setMaxLength(100)
        self.email_input.setValidator(
            QRegularExpressionValidator(QRegularExpression(r"^[A-Za-z0-9._%+\-@]{0,100}$"), self.email_input)
        )

        self.address_input = QLineEdit(str(customer[4]))
        self.address_input.setMinimumHeight(34)
        self.address_input.setMaxLength(150)
        self.address_input.setValidator(
            QRegularExpressionValidator(QRegularExpression(r"^[A-Za-z0-9\s,./#\-'()]{0,150}$"), self.address_input)
        )

        self.id_type_combo = QComboBox()
        self.id_type_combo.addItems(list(self.ID_RULES.keys()))
        if str(customer[5]) in self.ID_RULES:
            self.id_type_combo.setCurrentText(str(customer[5]))
        self.id_type_combo.setMinimumHeight(34)

        self.id_number_input = QLineEdit()
        self.id_number_input.setMinimumHeight(34)
        # Apply rules for the current ID type without clearing the loaded value
        self._apply_id_constraints(self.id_type_combo.currentText(), clear_text=False)
        self.id_number_input.setText(str(customer[6]))
        self.id_type_combo.currentTextChanged.connect(
            lambda id_type: self._apply_id_constraints(id_type, clear_text=True)
        )

        form.addRow("Customer ID:", self.id_input)
        form.addRow("Full Name:", self.name_input)
        form.addRow("Phone:", self.phone_input)
        form.addRow("Email:", self.email_input)
        form.addRow("Address:", self.address_input)
        form.addRow("ID Type:", self.id_type_combo)
        form.addRow("ID Number:", self.id_number_input)
        layout.addLayout(form)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setMinimumHeight(36)
        cancel_btn.clicked.connect(self.reject)

        save_btn = QPushButton("Save Changes")
        save_btn.setMinimumHeight(36)
        save_btn.setDefault(True)
        save_btn.clicked.connect(self.save_changes)

        btn_row.addWidget(cancel_btn)
        btn_row.addWidget(save_btn)
        layout.addLayout(btn_row)

    def _apply_id_constraints(self, id_type, clear_text=True):
        rule = self.ID_RULES[id_type]
        self.id_number_input.setPlaceholderText(rule["placeholder"])
        self.id_number_input.setMaxLength(rule["max_length"])
        self.id_number_input.setValidator(
            QRegularExpressionValidator(QRegularExpression(rule["input_regex"]), self.id_number_input)
        )
        if clear_text:
            self.id_number_input.clear()

    def _normalize_id_number(self, id_type, id_number):
        if id_type == "CNIC" and len(id_number) == 13 and id_number.isdigit():
            return f"{id_number[:5]}-{id_number[5:12]}-{id_number[12]}"
        return id_number.upper()

    def save_changes(self):
        customer_id = self.id_input.text().strip()
        name = " ".join(self.name_input.text().split())
        phone = " ".join(self.phone_input.text().split())
        email = self.email_input.text().strip().lower()
        address = " ".join(self.address_input.text().split())
        id_type = self.id_type_combo.currentText()
        id_number = self.id_number_input.text().strip()

        if not customer_id:
            QMessageBox.warning(self, "Validation Error", "Customer ID is missing.")
            return

        if not name or len(re.findall(r"[A-Za-z]", name)) < 2:
            QMessageBox.warning(self, "Validation Error", "Full Name must contain at least 2 letters.")
            self.name_input.setFocus()
            return

        phone_digits = re.sub(r"\D", "", phone)
        if not phone or not (10 <= len(phone_digits) <= 15):
            QMessageBox.warning(self, "Validation Error", "Phone Number must contain between 10 and 15 digits.")
            self.phone_input.setFocus()
            return

        if not email or not self.EMAIL_REGEX.match(email):
            QMessageBox.warning(self, "Validation Error", "Please enter a valid email address.")
            self.email_input.setFocus()
            return

        if not address or len(address) < 5:
            QMessageBox.warning(self, "Validation Error", "Address must be at least 5 characters long.")
            self.address_input.setFocus()
            return

        rule = self.ID_RULES[id_type]
        if not id_number or not re.match(rule["submit_regex"], id_number):
            QMessageBox.warning(self, "Validation Error", rule["error"])
            self.id_number_input.setFocus()
            return

        normalized_id = self._normalize_id_number(id_type, id_number)
        self.updated_customer = [
            customer_id,
            name,
            phone,
            email,
            address,
            id_type,
            normalized_id,
        ]
        self.accept()


class CustomerManagementWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Customer Management - Gotham Hotel")
        self.setMinimumSize(940, 540)
        self.resize(1040, 580)
        self.setStyleSheet(GOTHAM_QSS + TRANSPARENT_TEXT_QSS)

        self.customers = []

        self.setup_ui()
        if self.load_customers_from_db():
            self.load_table(self.customers)

    def setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(16)

        title = QLabel("Customer Management")
        title.setObjectName("Title")
        root.addWidget(title)

        # Search bar + Search button
        search_row = QHBoxLayout()
        search_row.setSpacing(10)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search by ID, name, phone, email, or ID number...")
        self.search_input.setMinimumHeight(38)
        self.search_input.setClearButtonEnabled(True)
        self.search_input.returnPressed.connect(self.search_customer)
        self.search_input.textChanged.connect(self.on_search_text_changed)

        self.search_btn = QPushButton("Search")
        self.search_btn.setMinimumHeight(38)
        self.search_btn.setFixedWidth(110)
        self.search_btn.clicked.connect(self.search_customer)

        search_row.addWidget(self.search_input)
        search_row.addWidget(self.search_btn)
        root.addLayout(search_row)

        # Table card
        card = QFrame()
        card.setObjectName("Card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(16, 16, 16, 16)
        card_layout.setSpacing(12)

        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(
            ["ID", "Full Name", "Phone", "Email", "Address", "ID Type", "ID Number"]
        )
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(38)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(6, QHeaderView.ResizeMode.ResizeToContents)

        card_layout.addWidget(self.table)

        # Edit, Delete, and Refresh buttons
        action_row = QHBoxLayout()
        action_row.setSpacing(10)
        action_row.addStretch()

        self.edit_btn = QPushButton("Edit")
        self.edit_btn.setMinimumHeight(36)
        self.edit_btn.setFixedWidth(110)
        self.edit_btn.clicked.connect(self.edit_customer)

        self.delete_btn = QPushButton("Delete")
        self.delete_btn.setMinimumHeight(36)
        self.delete_btn.setFixedWidth(110)
        self.delete_btn.clicked.connect(self.delete_customer)

        self.refresh_btn = QPushButton("Refresh")
        self.refresh_btn.setMinimumHeight(36)
        self.refresh_btn.setFixedWidth(110)
        self.refresh_btn.clicked.connect(self.refresh_customers)

        action_row.addWidget(self.edit_btn)
        action_row.addWidget(self.delete_btn)
        action_row.addWidget(self.refresh_btn)
        card_layout.addLayout(action_row)

        root.addWidget(card)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Delete and self.table.hasFocus():
            self.delete_customer()
            return
        super().keyPressEvent(event)

    def load_customers_from_db(self):
        # Fetch all customers from PostgreSQL safely
        try:
            rows = connector.get_all_customers()
            db_error = connector.get_last_error() if hasattr(connector, "get_last_error") else None
            if db_error:
                QMessageBox.critical(
                    self,
                    "Database Error",
                    f"Could not load customers from the database.\n\n{db_error}",
                )
                return False

            if not isinstance(rows, list):
                QMessageBox.warning(self, "Data Error", "Received unexpected data from the database.")
                return False

            self.customers = [
                [
                    str(c.get("customer_id", "")),
                    str(c.get("full_name", "")),
                    str(c.get("phone", "")),
                    str(c.get("email", "")),
                    str(c.get("address", "")),
                    str(c.get("id_type", "")),
                    str(c.get("id_number", "")),
                ]
                for c in rows
            ]
            return True
        except Exception as err:
            QMessageBox.critical(
                self,
                "Database Error",
                f"Failed to load customers from the database:\n{err}",
            )
            return False

    def load_table(self, rows):
        self.table.setRowCount(0)
        for row_data in rows:
            row_index = self.table.rowCount()
            self.table.insertRow(row_index)
            for col_index, value in enumerate(row_data):
                item = QTableWidgetItem(str(value))
                self.table.setItem(row_index, col_index, item)

    def apply_filters(self, show_popup=False):
        query = self.search_input.text().strip().lower()
        filtered = []

        for customer in self.customers:
            if query:
                matches_query = any(query in field.lower() for field in customer)
                if not matches_query:
                    continue
            filtered.append(customer)

        self.load_table(filtered)

        if show_popup and not filtered:
            QMessageBox.information(self, "No Results", "No matching customers found.")

    def on_search_text_changed(self, text):
        if text.strip() == "":
            self.apply_filters()

    def search_customer(self):
        if not self.load_customers_from_db():
            return
        self.apply_filters(show_popup=True)

    def refresh_customers(self):
        if not self.load_customers_from_db():
            return
        self.apply_filters()

    def get_selected_customer_id(self):
        row = self.table.currentRow()
        if row < 0:
            return None
        item = self.table.item(row, 0)
        if item is None:
            return None
        return item.text().strip()

    def edit_customer(self):
        customer_id = self.get_selected_customer_id()
        if not customer_id:
            QMessageBox.warning(self, "No Selection", "Please select a customer to edit.")
            return

        selected_index = -1
        for i, customer in enumerate(self.customers):
            if customer[0] == customer_id:
                selected_index = i
                break

        if selected_index == -1:
            QMessageBox.warning(
                self,
                "Customer Not Found",
                f"Customer {customer_id} could not be found. Refreshing the list.",
            )
            if self.load_customers_from_db():
                self.apply_filters()
            return

        dialog = EditCustomerDialog(self.customers[selected_index], self)
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.updated_customer:
            cid, name, phone, email, address, id_type, id_number = dialog.updated_customer
            try:
                success, message = connector.update_customer(
                    cid, name, phone, email, address, id_type, id_number
                )
            except Exception as err:
                QMessageBox.critical(
                    self,
                    "Unexpected Error",
                    f"An error occurred while updating customer {cid}:\n{err}",
                )
                return

            if success:
                QMessageBox.information(
                    self,
                    "Customer Updated",
                    f"Customer {name} ({cid}) has been updated successfully.",
                )
                if self.load_customers_from_db():
                    self.apply_filters()
            else:
                QMessageBox.warning(self, "Database Error", str(message))

    def delete_customer(self):
        customer_id = self.get_selected_customer_id()
        if not customer_id:
            QMessageBox.warning(self, "No Selection", "Please select a customer to delete.")
            return

        customer_name = ""
        for customer in self.customers:
            if customer[0] == customer_id:
                customer_name = customer[1]
                break

        confirm = QMessageBox.question(
            self,
            "Confirm Delete Customer",
            f"Are you sure you want to permanently delete {customer_name} ({customer_id})?\n\n"
            "Note: Customers who have existing bookings cannot be deleted.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if confirm != QMessageBox.StandardButton.Yes:
            return

        try:
            success, message = connector.delete_customer(customer_id)

            if success:
                QMessageBox.information(
                    self,
                    "Customer Deleted",
                    f"Customer {customer_name} ({customer_id}) has been deleted successfully.",
                )
                if self.load_customers_from_db():
                    self.apply_filters()
            else:
                QMessageBox.warning(
                    self,
                    "Action Not Allowed",
                    str(message),
                )
                if self.load_customers_from_db():
                    self.apply_filters()

        except Exception as err:
            QMessageBox.critical(
                self,
                "Unexpected Error",
                f"An error occurred while deleting customer {customer_id}:\n{err}",
            )


if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = CustomerManagementWindow()
    win.show()
    sys.exit(app.exec())