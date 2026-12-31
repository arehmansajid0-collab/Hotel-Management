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


class EditRoomDialog(QDialog):
    def __init__(self, room, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Edit Room")
        self.setFixedWidth(380)
        self.setStyleSheet(GOTHAM_QSS + TRANSPARENT_TEXT_QSS)

        self.updated_room = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        title = QLabel("Edit Room Details")
        title.setObjectName("Title")
        layout.addWidget(title)

        form = QFormLayout()
        form.setSpacing(10)

        self.room_num_input = QLineEdit(str(room[0]))
        self.room_num_input.setReadOnly(True)
        self.room_num_input.setMinimumHeight(34)

        self.room_type_combo = QComboBox()
        self.room_type_combo.addItems(["Single", "Double", "Suite", "Deluxe"])
        self.room_type_combo.setCurrentText(str(room[1]))
        self.room_type_combo.setMinimumHeight(34)

        self.price_input = QLineEdit(str(room[2]))
        self.price_input.setMinimumHeight(34)
        self.price_input.setMaxLength(10)
        price_validator = QRegularExpressionValidator(QRegularExpression(r"^\d{0,7}(\.\d{0,2})?$"))
        self.price_input.setValidator(price_validator)

        self.status_combo = QComboBox()
        self.status_combo.addItems(["Available", "Occupied", "Maintenance"])
        self.status_combo.setCurrentText(str(room[3]))
        self.status_combo.setMinimumHeight(34)

        form.addRow("Room Number:", self.room_num_input)
        form.addRow("Room Type:", self.room_type_combo)
        form.addRow("Price / Night:", self.price_input)
        form.addRow("Status:", self.status_combo)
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
        room_num = self.room_num_input.text().strip()
        room_type = self.room_type_combo.currentText()
        price_text = self.price_input.text().strip()
        status = self.status_combo.currentText()

        if not room_num:
            QMessageBox.warning(self, "Validation Error", "Room Number is missing.")
            return

        if not price_text or price_text == ".":
            QMessageBox.warning(self, "Validation Error", "Price per night cannot be empty.")
            self.price_input.setFocus()
            return

        try:
            price = float(price_text)
        except ValueError:
            QMessageBox.warning(self, "Validation Error", "Please enter a valid numeric price.")
            self.price_input.setFocus()
            return

        if price <= 0:
            QMessageBox.warning(self, "Validation Error", "Price must be greater than 0.")
            self.price_input.setFocus()
            return

        if price > 9999999.99:
            QMessageBox.warning(self, "Validation Error", "Price is too large.")
            self.price_input.setFocus()
            return

        self.updated_room = [room_num, room_type, f"{price:.2f}", status]
        self.accept()


class RoomManagementWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Room Management - Gotham Hotel")
        self.setMinimumSize(860, 540)
        self.resize(920, 560)
        self.setStyleSheet(GOTHAM_QSS + TRANSPARENT_TEXT_QSS)

        self.rooms = []
        self.showing_available_only = False

        self.setup_ui()
        if self.load_rooms_from_db():
            self.load_table(self.rooms)

    def setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(16)

        title = QLabel("Room Management")
        title.setObjectName("Title")
        root.addWidget(title)

        # Search bar + Search button
        search_row = QHBoxLayout()
        search_row.setSpacing(10)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search by Room Number, type, or status...")
        self.search_input.setMinimumHeight(38)
        self.search_input.setClearButtonEnabled(True)
        self.search_input.returnPressed.connect(self.search_room)
        self.search_input.textChanged.connect(self.on_search_text_changed)

        self.search_btn = QPushButton("Search")
        self.search_btn.setMinimumHeight(38)
        self.search_btn.setFixedWidth(110)
        self.search_btn.clicked.connect(self.search_room)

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
        self.table.setHorizontalHeaderLabels(["Room Number", "Room Type", "Price / Night", "Status"])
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

        # Edit, Delete, and Available buttons
        action_row = QHBoxLayout()
        action_row.setSpacing(10)
        action_row.addStretch()

        self.edit_btn = QPushButton("Edit")
        self.edit_btn.setMinimumHeight(36)
        self.edit_btn.setFixedWidth(110)
        self.edit_btn.clicked.connect(self.edit_room)

        self.delete_btn = QPushButton("Delete")
        self.delete_btn.setMinimumHeight(36)
        self.delete_btn.setFixedWidth(110)
        self.delete_btn.clicked.connect(self.delete_room)

        self.available_btn = QPushButton("Available")
        self.available_btn.setMinimumHeight(36)
        self.available_btn.setFixedWidth(110)
        self.available_btn.clicked.connect(self.toggle_available_rooms)

        action_row.addWidget(self.edit_btn)
        action_row.addWidget(self.delete_btn)
        action_row.addWidget(self.available_btn)
        card_layout.addLayout(action_row)

        root.addWidget(card)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Delete and self.table.hasFocus():
            self.delete_room()
            return
        super().keyPressEvent(event)

    def load_rooms_from_db(self):
        # Fetch all rooms from PostgreSQL safely
        try:
            rows = connector.get_all_rooms()
            db_error = connector.get_last_error() if hasattr(connector, "get_last_error") else None
            if db_error:
                QMessageBox.critical(
                    self,
                    "Database Error",
                    f"Could not load rooms from the database.\n\n{db_error}",
                )
                return False

            if not isinstance(rows, list):
                QMessageBox.warning(self, "Data Error", "Received unexpected data from the database.")
                return False

            self.rooms = [
                [
                    str(r.get("room_number", "")),
                    str(r.get("room_type", "")),
                    str(r.get("price_per_night", "")),
                    str(r.get("status", "")),
                ]
                for r in rows
            ]
            return True
        except Exception as err:
            QMessageBox.critical(
                self,
                "Database Error",
                f"Failed to load rooms from the database:\n{err}",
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

        for room in self.rooms:
            if self.showing_available_only and room[3] != "Available":
                continue

            if query:
                matches_query = (
                    query in room[0].lower()
                    or query in room[1].lower()
                    or query in room[3].lower()
                )
                if not matches_query:
                    continue

            filtered.append(room)

        self.load_table(filtered)

        if show_popup and not filtered:
            QMessageBox.information(self, "No Results", "No matching rooms found.")

    def on_search_text_changed(self, text):
        if text.strip() == "":
            self.apply_filters()

    def search_room(self):
        if not self.load_rooms_from_db():
            return
        self.apply_filters(show_popup=True)

    def toggle_available_rooms(self):
        if not self.load_rooms_from_db():
            return

        self.showing_available_only = not self.showing_available_only

        if self.showing_available_only:
            self.available_btn.setText("Show All")
        else:
            self.available_btn.setText("Available")

        self.apply_filters(show_popup=True)

    def get_selected_room_number(self):
        row = self.table.currentRow()
        if row < 0:
            return None
        item = self.table.item(row, 0)
        if item is None:
            return None
        return item.text().strip()

    def edit_room(self):
        room_num = self.get_selected_room_number()
        if not room_num:
            QMessageBox.warning(self, "No Selection", "Please select a room to edit.")
            return

        selected_index = -1
        for i, room in enumerate(self.rooms):
            if room[0] == room_num:
                selected_index = i
                break

        if selected_index == -1:
            QMessageBox.warning(
                self,
                "Room Not Found",
                f"Room {room_num} could not be found. Refreshing the room list.",
            )
            if self.load_rooms_from_db():
                self.apply_filters()
            return

        dialog = EditRoomDialog(self.rooms[selected_index], self)
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.updated_room:
            room_number, room_type, price_text, status = dialog.updated_room
            try:
                price_val = float(price_text)
                success, message = connector.update_room(
                    room_number, room_type, price_val, status
                )
            except Exception as err:
                QMessageBox.critical(
                    self,
                    "Unexpected Error",
                    f"An error occurred while updating Room {room_number}:\n{err}",
                )
                return

            if success:
                QMessageBox.information(
                    self,
                    "Room Updated",
                    f"Room {room_number} has been updated successfully.",
                )
                if self.load_rooms_from_db():
                    self.apply_filters()
            else:
                QMessageBox.warning(self, "Database Error", str(message))


    def delete_room(self):
            room_num = self.get_selected_room_number()

            if not room_num:
                QMessageBox.warning(
                    self,
                    "No Selection",
                    "Please select a room to delete.",
                )
                return

            info = connector.get_room_delete_info(room_num)
            if not info:
                QMessageBox.warning(
                    self,
                    "Room Not Found",
                    f"Room {room_num} could not be found in the database. Refreshing the list.",
                )
                if self.load_rooms_from_db():
                    self.apply_filters()
                return

            status = info["status"]
            total_bookings = info["total_bookings"]
            active_bookings = info["active_bookings"]

            # Block Occupied rooms or rooms with active bookings immediately
            if status == "Occupied" or active_bookings > 0:
                QMessageBox.warning(
                    self,
                    "Cannot Delete Occupied Room",
                    f"Room {room_num} cannot be deleted because it is currently Occupied"
                    + (
                        f" ({active_bookings} active booking{'s' if active_bookings != 1 else ''})"
                        if active_bookings > 0
                        else ""
                    )
                    + ".\n\nPlease check out the guest or cancel the booking before deleting this room.",
                )
                return

            # Tailored confirmation for Maintenance and Available rooms
            if status == "Maintenance":
                title = "Delete Room Under Maintenance"
                if total_bookings > 0:
                    prompt = (
                        f"Room {room_num} is currently under Maintenance and has "
                        f"{total_bookings} past booking record(s).\n\n"
                        "Deleting this room will also remove its past booking and billing records.\n\n"
                        "Are you sure you want to delete it?"
                    )
                else:
                    prompt = (
                        f"Room {room_num} is currently under Maintenance.\n\n"
                        "Are you sure you want to permanently delete it?"
                    )
            else:  # Available
                title = "Confirm Delete Room"
                if total_bookings > 0:
                    prompt = (
                        f"Room {room_num} is Available, with {total_bookings} past booking record(s).\n\n"
                        "Deleting this room will also remove its past booking and billing records.\n\n"
                        "Are you sure you want to delete it?"
                    )
                else:
                    prompt = (
                        f"Room {room_num} is Available.\n\n"
                        "Are you sure you want to permanently delete it?"
                    )

            confirm = QMessageBox.question(
                self,
                title,
                prompt,
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )

            if confirm != QMessageBox.StandardButton.Yes:
                return

            try:
                success, message = connector.delete_room(room_num)

                if success:
                    QMessageBox.information(
                        self,
                        "Room Deleted",
                        f"Room {room_num} ({status}) has been deleted successfully.",
                    )
                    if self.load_rooms_from_db():
                        self.apply_filters()
                else:
                    QMessageBox.warning(
                        self,
                        "Action Not Allowed",
                        str(message),
                    )
                    if self.load_rooms_from_db():
                        self.apply_filters()

            except Exception as err:
                QMessageBox.critical(
                    self,
                    "Unexpected Error",
                    f"An error occurred while deleting Room {room_num}:\n{err}",
                )


if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = RoomManagementWindow()
    win.show()
    sys.exit(app.exec())