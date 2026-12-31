import re
import sys
from PyQt6.QtCore import Qt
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
from theme import GOTHAM_QSS


TRANSPARENT_TEXT_QSS = """
QLabel {
    background-color: transparent;
    border: none;
}
"""


class EditEmployeeDialog(QDialog):
    def __init__(self, employee, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Edit Employee")
        self.setFixedWidth(380)
        self.setStyleSheet(GOTHAM_QSS + TRANSPARENT_TEXT_QSS)

        self.updated_employee = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        title = QLabel("Edit Employee Details")
        title.setObjectName("Title")
        layout.addWidget(title)

        form = QFormLayout()
        form.setSpacing(10)

        self.id_input = QLineEdit(employee[0])
        self.id_input.setReadOnly(True)
        self.id_input.setMinimumHeight(34)

        self.name_input = QLineEdit(employee[1])
        self.name_input.setMinimumHeight(34)

        self.position_combo = QComboBox()
        self.position_combo.addItems(["Manager", "Receptionist", "Cleaner"])
        self.position_combo.setCurrentText(employee[2])
        self.position_combo.setMinimumHeight(34)

        self.phone_input = QLineEdit(employee[3])
        self.phone_input.setMinimumHeight(34)

        form.addRow("ID:", self.id_input)
        form.addRow("Name:", self.name_input)
        form.addRow("Position:", self.position_combo)
        form.addRow("Phone:", self.phone_input)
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

    def save_changes(self):
        emp_id = self.id_input.text().strip()
        name = self.name_input.text().strip()
        position = self.position_combo.currentText()
        phone = self.phone_input.text().strip()

        if not name:
            QMessageBox.warning(self, "Validation Error", "Name cannot be empty.")
            self.name_input.setFocus()
            return

        phone_digits = re.sub(r"\D", "", phone)
        if len(phone_digits) < 10 or len(phone_digits) > 15:
            QMessageBox.warning(self, "Validation Error", "Phone number must have 10 to 15 digits.")
            self.phone_input.setFocus()
            return

        self.updated_employee = [emp_id, name, position, phone]
        self.accept()


class EmployeeManagementWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Employee Management - Gotham Hotel")
        self.setMinimumSize(860, 540)
        self.resize(920, 560)
        self.setStyleSheet(GOTHAM_QSS + TRANSPARENT_TEXT_QSS)

        self.employees = [
            ["E001", "John Doe", "Manager", "0312-1234567"],
            ["E002", "Maria Khan", "Receptionist", "0321-7654321"],
            ["E003", "Ali Raza", "Cleaner", "0333-1112233"],
        ]

        self.setup_ui()
        self.load_table(self.employees)

    def setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(16)

        title = QLabel("Employee Management")
        title.setObjectName("Title")
        root.addWidget(title)

        # Search bar + Search button
        search_row = QHBoxLayout()
        search_row.setSpacing(10)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search by Employee ID, name, or position...")
        self.search_input.setMinimumHeight(38)
        self.search_input.setClearButtonEnabled(True)
        self.search_input.returnPressed.connect(self.search_employee)
        self.search_input.textChanged.connect(self.on_search_text_changed)

        self.search_btn = QPushButton("Search")
        self.search_btn.setMinimumHeight(38)
        self.search_btn.setFixedWidth(110)
        self.search_btn.clicked.connect(self.search_employee)

        search_row.addWidget(self.search_input)
        search_row.addWidget(self.search_btn)
        root.addLayout(search_row)

        # Table card
        card = QFrame()
        card.setObjectName("Card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(16, 16, 16, 16)
        card_layout.setSpacing(12)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["ID", "Name", "Position", "Phone"])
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

        card_layout.addWidget(self.table)

        # Edit and Delete buttons
        action_row = QHBoxLayout()
        action_row.setSpacing(10)
        action_row.addStretch()

        self.edit_btn = QPushButton("Edit")
        self.edit_btn.setMinimumHeight(36)
        self.edit_btn.setFixedWidth(110)
        self.edit_btn.clicked.connect(self.edit_employee)

        self.delete_btn = QPushButton("Delete")
        self.delete_btn.setMinimumHeight(36)
        self.delete_btn.setFixedWidth(110)
        self.delete_btn.clicked.connect(self.delete_employee)

        action_row.addWidget(self.edit_btn)
        action_row.addWidget(self.delete_btn)
        card_layout.addLayout(action_row)

        root.addWidget(card)

    def load_table(self, rows):
        self.table.setRowCount(0)
        for row_data in rows:
            row_index = self.table.rowCount()
            self.table.insertRow(row_index)
            for col_index, value in enumerate(row_data):
                item = QTableWidgetItem(value)
                self.table.setItem(row_index, col_index, item)

    def on_search_text_changed(self, text):
        # Reload all employees automatically when search box is cleared
        if text.strip() == "":
            self.load_table(self.employees)

    def search_employee(self):
        query = self.search_input.text().strip().lower()
        if not query:
            self.load_table(self.employees)
            return

        filtered = []
        for emp in self.employees:
            if query in emp[0].lower() or query in emp[1].lower() or query in emp[2].lower():
                filtered.append(emp)

        self.load_table(filtered)

        if not filtered:
            QMessageBox.information(self, "No Results", "No employee found matching your search.")

    def get_selected_employee_id(self):
        row = self.table.currentRow()
        if row < 0:
            return None
        return self.table.item(row, 0).text()

    def edit_employee(self):
        emp_id = self.get_selected_employee_id()
        if not emp_id:
            QMessageBox.warning(self, "No Selection", "Please select an employee to edit.")
            return

        selected_index = -1
        for i, emp in enumerate(self.employees):
            if emp[0] == emp_id:
                selected_index = i
                break

        if selected_index == -1:
            return

        dialog = EditEmployeeDialog(self.employees[selected_index], self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.employees[selected_index] = dialog.updated_employee
            self.search_employee()

    def delete_employee(self):
        emp_id = self.get_selected_employee_id()
        if not emp_id:
            QMessageBox.warning(self, "No Selection", "Please select an employee to delete.")
            return

        confirm = QMessageBox.question(
            self,
            "Confirm Delete",
            f"Are you sure you want to delete employee {emp_id}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if confirm == QMessageBox.StandardButton.Yes:
            self.employees = [emp for emp in self.employees if emp[0] != emp_id]
            self.search_employee()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = EmployeeManagementWindow()
    win.show()
    sys.exit(app.exec())