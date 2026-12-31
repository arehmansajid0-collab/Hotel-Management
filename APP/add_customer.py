import os
import re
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
  # Change 'database' to your actual subfolder name

from PyQt6.QtCore import QDate, QRectF, QRegularExpression, Qt, QUrl
from PyQt6.QtGui import (
    QColor,
    QFont,
    QPainter,
    QPainterPath,
    QPen,
    QRegularExpressionValidator,
)
from PyQt6.QtMultimedia import QAudioOutput, QMediaPlayer, QVideoSink
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QDateEdit,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)
from theme import GOTHAM_QSS


CUSTOM_QSS = """
QLabel {
    background-color: transparent;
    border: none;
}
QFrame#Card {
    border-radius: 20px;
}
"""


class RoundedVideoWidget(QWidget):
    """Plays a looping video clipped to smooth anti-aliased rounded corners."""

    def __init__(self, video_path="customer.mp4", radius=16, parent=None):
        super().__init__(parent)
        self.video_path = video_path
        self.radius = radius
        self._current_image = None
        self._placeholder_text = "Hotel Video\n(Place 'customer.mp4' in 'assets' folder)"

        self.setMinimumSize(380, 420)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        self.player = QMediaPlayer(self)
        self.audio_output = QAudioOutput(self)
        self.audio_output.setMuted(True)  # Change to False if you want sound
        self.player.setAudioOutput(self.audio_output)

        self.video_sink = QVideoSink(self)
        self.video_sink.videoFrameChanged.connect(self._on_frame_changed)
        self.player.setVideoSink(self.video_sink)
        self.player.setLoops(QMediaPlayer.Loops.Infinite)
        self.player.errorOccurred.connect(self._on_error)

        if os.path.exists(self.video_path):
            self.player.setSource(QUrl.fromLocalFile(os.path.abspath(self.video_path)))
            self.player.play()

    def _on_frame_changed(self, frame):
        if frame.isValid():
            image = frame.toImage()
            if not image.isNull():
                self._current_image = image
                self.update()

    def _on_error(self, error, error_string):
        if error != QMediaPlayer.Error.NoError:
            self._current_image = None
            self._placeholder_text = f"Unable to play '{self.video_path}'\n({error_string})"
            self.update()

    def paintEvent(self, event):
        if self.width() <= 0 or self.height() <= 0:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        rect = QRectF(self.rect())
        path = QPainterPath()
        path.addRoundedRect(rect, self.radius, self.radius)
        painter.setClipPath(path)

        if self._current_image is not None:
            img_w = self._current_image.width()
            img_h = self._current_image.height()
            if img_w > 0 and img_h > 0:
                # Center-crop to fill the rounded frame without stretching
                target_ratio = rect.width() / rect.height()
                img_ratio = img_w / img_h

                if img_ratio > target_ratio:
                    src_h = img_h
                    src_w = img_h * target_ratio
                    src_x = (img_w - src_w) / 2.0
                    src_y = 0.0
                else:
                    src_w = img_w
                    src_h = img_w / target_ratio
                    src_x = 0.0
                    src_y = (img_h - src_h) / 2.0

                source_rect = QRectF(src_x, src_y, src_w, src_h)
                painter.drawImage(rect, self._current_image, source_rect)
        else:
            painter.fillPath(path, QColor(30, 30, 36, 140))
            pen = QPen(QColor("gray"), 1.5, Qt.PenStyle.DashLine)
            painter.setPen(pen)
            painter.drawRoundedRect(rect.adjusted(1, 1, -1, -1), self.radius, self.radius)
            painter.setPen(QColor(210, 210, 210))
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, self._placeholder_text)

    def stop(self):
        self.player.stop()


class CustomerRegistrationWindow(QWidget):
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

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Customer Registration - Gotham Hotel")
        self.setMinimumSize(960, 660)
        self.resize(1060, 700)
        self.setStyleSheet(GOTHAM_QSS + CUSTOM_QSS)

        self.setup_ui()
        self.load_available_rooms()
        self.load_next_booking_id()

    def setup_ui(self):
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(24, 24, 24, 24)
        main_layout.setSpacing(20)

        # Left side: Rounded video card (same as add_employee.py)
        video_card = self.create_video_card()
        main_layout.addWidget(video_card, 5)

        # Right side: Customer form card
        form_card = self.create_form_card()
        main_layout.addWidget(form_card, 6)

    def create_video_card(self):
        card = QFrame()
        card.setObjectName("Card")

        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(14)

        base_dir = os.path.dirname(os.path.abspath(__file__))
        video_path = os.path.join(base_dir, "..","assets", "customer.mp4")

        self.video_widget = RoundedVideoWidget(video_path=video_path, radius=16)
        layout.addWidget(self.video_widget, 1)

        # Short caption under video
        heading = QLabel("Gotham Hotel")
        heading.setObjectName("Title")
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(heading)

        caption = QLabel("Guest Onboarding & Registration")
        caption.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(caption)

        return card

    def create_form_card(self):
        card = QFrame()
        card.setObjectName("Card")

        layout = QVBoxLayout(card)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)

        title = QLabel("New Customer Form")
        title.setObjectName("Title")
        layout.addWidget(title)

        hint = QLabel("All fields marked with * are required.")
        layout.addWidget(hint)

        # Inputs with live input constraints
        self.name_input = self._create_line_edit(
            "Enter full legal name",
            regex=r"^[A-Za-z\s.'-]{0,60}$",
            max_length=60,
        )
        self.phone_input = self._create_line_edit(
            "+92 300 1234567",
            regex=r"^\+?[\d\s\-()]{0,20}$",
            max_length=20,
        )
        self.email_input = self._create_line_edit(
            "guest@example.com",
            regex=r"^[A-Za-z0-9._%+\-@]{0,100}$",
            max_length=100,
        )
        self.address_input = self._create_line_edit(
            "Street address, city",
            regex=r"^[A-Za-z0-9\s,./#\-'()]{0,150}$",
            max_length=150,
        )

        self.id_type_combo = QComboBox()
        self.id_type_combo.addItems(list(self.ID_RULES.keys()))
        self.id_type_combo.setMinimumHeight(38)
        self.id_type_combo.setCursor(Qt.CursorShape.PointingHandCursor)
        self.id_type_combo.currentTextChanged.connect(self._update_id_constraints)

        self.id_number_input = self._create_line_edit("")
        self.id_number_input.returnPressed.connect(self.save_customer)
        self._update_id_constraints(self.id_type_combo.currentText())

        # 2-column form grid
        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(14)

        grid.addLayout(self.make_field("Full Name *", self.name_input), 0, 0, 1, 2)
        grid.addLayout(self.make_field("Phone Number *", self.phone_input), 1, 0)
        grid.addLayout(self.make_field("Email *", self.email_input), 1, 1)
        grid.addLayout(self.make_field("Address *", self.address_input), 2, 0, 1, 2)
        grid.addLayout(self.make_field("ID Type *", self.id_type_combo), 3, 0)
        grid.addLayout(self.make_field("ID Number *", self.id_number_input), 3, 1)

        layout.addLayout(grid)

        # ---- Room Reservation Section ----
        layout.addSpacing(4)
        room_header_row = QHBoxLayout()
        room_header_row.setSpacing(10)

        room_heading = QLabel("Room Reservation")
        room_font = QFont()
        room_font.setPointSize(11)
        room_font.setBold(True)
        room_heading.setFont(room_font)
        room_header_row.addWidget(room_heading)

        room_header_row.addStretch()

        booking_id_label = QLabel("Booking ID:")
        label_font = QFont()
        label_font.setPointSize(9)
        label_font.setBold(True)
        booking_id_label.setFont(label_font)
        room_header_row.addWidget(booking_id_label)

        self.booking_id_input = QLineEdit()
        self.booking_id_input.setReadOnly(True)
        self.booking_id_input.setPlaceholderText("Auto-generated")
        self.booking_id_input.setMinimumHeight(34)
        self.booking_id_input.setFixedWidth(140)
        self.booking_id_input.setAlignment(Qt.AlignmentFlag.AlignCenter)
        room_header_row.addWidget(self.booking_id_input)

        layout.addLayout(room_header_row)

        # Available rooms dropdown + Refresh button
        room_row = QHBoxLayout()
        room_row.setSpacing(10)

        self.room_combo = QComboBox()
        self.room_combo.setMinimumHeight(38)
        self.room_combo.setCursor(Qt.CursorShape.PointingHandCursor)

        refresh_btn = QPushButton("Refresh")
        refresh_btn.setObjectName("Secondary")
        refresh_btn.setMinimumHeight(38)
        refresh_btn.setFixedWidth(90)
        refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        refresh_btn.clicked.connect(self._refresh_reservation_data)

        room_row.addWidget(self.room_combo, 1)
        room_row.addWidget(refresh_btn)

        room_box = QVBoxLayout()
        room_box.setSpacing(6)
        room_label = QLabel("Select Available Room *")
        room_label.setFont(label_font)
        room_box.addWidget(room_label)
        room_box.addLayout(room_row)
        layout.addLayout(room_box)

        # Check-In & Check-Out dates side by side
        dates_row = QHBoxLayout()
        dates_row.setSpacing(14)

        self.check_in_date = QDateEdit(QDate.currentDate())
        self.check_in_date.setCalendarPopup(True)
        self.check_in_date.setDisplayFormat("yyyy-MM-dd")
        self.check_in_date.setMinimumHeight(38)
        dates_row.addLayout(self.make_field("Check-In Date *", self.check_in_date), 1)

        self.check_out_date = QDateEdit(QDate.currentDate().addDays(1))
        self.check_out_date.setCalendarPopup(True)
        self.check_out_date.setDisplayFormat("yyyy-MM-dd")
        self.check_out_date.setMinimumHeight(38)
        dates_row.addLayout(self.make_field("Check-Out Date *", self.check_out_date), 1)

        layout.addLayout(dates_row)

        layout.addStretch()

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(12)

        clear_btn = QPushButton("Clear")
        clear_btn.setMinimumHeight(40)
        clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        clear_btn.clicked.connect(self.clear_form)

        save_btn = QPushButton("Save & Reserve Room")
        save_btn.setMinimumHeight(40)
        save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        save_btn.setDefault(True)
        save_btn.clicked.connect(self.save_customer)

        btn_layout.addWidget(clear_btn, 1)
        btn_layout.addWidget(save_btn, 2)
        layout.addLayout(btn_layout)

        return card

    def _refresh_reservation_data(self):
        self.load_available_rooms()
        self.load_next_booking_id()

    def load_next_booking_id(self):
        """Previews the next auto-generated Booking ID if supported by connector."""
        try:
            if hasattr(connector, "get_next_booking_id"):
                next_id = connector.get_next_booking_id()
                if next_id:
                    self.booking_id_input.setText(str(next_id))
                    return

            if hasattr(connector, "get_all_bookings"):
                bookings = connector.get_all_bookings() or []
                max_num = 0
                for b in bookings:
                    if isinstance(b, dict):
                        bid = str(b.get("booking_id", "")).strip().upper()
                        match = re.fullmatch(r"B(\d+)", bid)
                        if match:
                            max_num = max(max_num, int(match.group(1)))
                self.booking_id_input.setText(f"B{max_num + 1:03d}")
                return
        except Exception:
            pass

        self.booking_id_input.clear()
        self.booking_id_input.setPlaceholderText("Auto-generated")

    def load_available_rooms(self):
        """Loads only rooms with status = 'Available' from PostgreSQL."""
        selected_room = self.room_combo.currentData()
        self.room_combo.clear()

        rooms = connector.get_available_rooms()
        if not rooms:
            self.room_combo.addItem("No Available Rooms", None)
            return

        self.room_combo.addItem("Select Available Room", None)
        for room in rooms:
            display_text = f"{room['room_number']} - {room['room_type']} ({room['price_per_night']}/night)"
            self.room_combo.addItem(display_text, room["room_number"])

        # Keep previous selection if it is still available
        if selected_room is not None:
            idx = self.room_combo.findData(selected_room)
            if idx >= 0:
                self.room_combo.setCurrentIndex(idx)

    def _create_line_edit(self, placeholder, regex=None, max_length=None):
        field = QLineEdit()
        field.setPlaceholderText(placeholder)
        field.setMinimumHeight(38)
        field.setClearButtonEnabled(True)
        if max_length is not None:
            field.setMaxLength(max_length)
        if regex is not None:
            field.setValidator(QRegularExpressionValidator(QRegularExpression(regex), field))
        return field

    def make_field(self, label_text, widget):
        box = QVBoxLayout()
        box.setSpacing(6)

        label = QLabel(label_text)
        font = QFont()
        font.setPointSize(9)
        font.setBold(True)
        label.setFont(font)

        box.addWidget(label)
        box.addWidget(widget)
        return box

    def _update_id_constraints(self, id_type):
        rule = self.ID_RULES[id_type]
        self.id_number_input.setPlaceholderText(rule["placeholder"])
        self.id_number_input.setMaxLength(rule["max_length"])
        self.id_number_input.setValidator(
            QRegularExpressionValidator(QRegularExpression(rule["input_regex"]), self.id_number_input)
        )
        self.id_number_input.clear()

    def _normalize_id_number(self, id_type, id_number):
        if id_type == "CNIC" and len(id_number) == 13 and id_number.isdigit():
            return f"{id_number[:5]}-{id_number[5:12]}-{id_number[12]}"
        return id_number.upper()

    def validate_form(self):
        name = self.name_input.text().strip()
        phone = self.phone_input.text().strip()
        email = self.email_input.text().strip()
        address = self.address_input.text().strip()
        id_type = self.id_type_combo.currentText()
        id_number = self.id_number_input.text().strip()
        room_number = self.room_combo.currentData()

        if not name:
            QMessageBox.warning(self, "Validation Error", "Full Name is required.")
            self.name_input.setFocus()
            return False

        if len(re.findall(r"[A-Za-z]", name)) < 2:
            QMessageBox.warning(self, "Validation Error", "Full Name must contain at least 2 letters.")
            self.name_input.setFocus()
            return False

        if not phone:
            QMessageBox.warning(self, "Validation Error", "Phone Number is required.")
            self.phone_input.setFocus()
            return False

        phone_digits = re.sub(r"\D", "", phone)
        if not (10 <= len(phone_digits) <= 15):
            QMessageBox.warning(self, "Validation Error", "Phone Number must contain between 10 and 15 digits.")
            self.phone_input.setFocus()
            return False

        if not email:
            QMessageBox.warning(self, "Validation Error", "Email address is required.")
            self.email_input.setFocus()
            return False

        if not self.EMAIL_REGEX.match(email):
            QMessageBox.warning(self, "Validation Error", "Please enter a valid email address (e.g. guest@example.com).")
            self.email_input.setFocus()
            return False

        if not address:
            QMessageBox.warning(self, "Validation Error", "Address is required.")
            self.address_input.setFocus()
            return False

        if len(address) < 5:
            QMessageBox.warning(self, "Validation Error", "Address must be at least 5 characters long.")
            self.address_input.setFocus()
            return False

        if not id_number:
            QMessageBox.warning(self, "Validation Error", f"{id_type} number is required.")
            self.id_number_input.setFocus()
            return False

        rule = self.ID_RULES[id_type]
        if not re.match(rule["submit_regex"], id_number):
            QMessageBox.warning(self, "Validation Error", rule["error"])
            self.id_number_input.setFocus()
            return False

        if room_number is None:
            QMessageBox.warning(self, "Validation Error", "Please select an available room to reserve.")
            self.room_combo.setFocus()
            return False

        if self.check_out_date.date() <= self.check_in_date.date():
            QMessageBox.warning(self, "Validation Error", "Check-Out Date must be after Check-In Date.")
            self.check_out_date.setFocus()
            return False

        return True

    def save_customer(self):
        if not self.validate_form():
            return

        name = " ".join(self.name_input.text().split())
        phone = " ".join(self.phone_input.text().split())
        email = self.email_input.text().strip()
        address = " ".join(self.address_input.text().split())
        id_type = self.id_type_combo.currentText()
        id_number = self._normalize_id_number(id_type, self.id_number_input.text().strip())

        room_number = self.room_combo.currentData()
        check_in = self.check_in_date.date().toString("yyyy-MM-dd")
        check_out = self.check_out_date.date().toString("yyyy-MM-dd")

        # 1. Save customer into PostgreSQL
        ok, customer_id = connector.add_customer(name, phone, email, address, id_type, id_number)
        if not ok:
            QMessageBox.warning(self, "Database Error", customer_id)
            return

        # 2. Reserve room (creates booking + sets room status to 'Occupied')
        booking_ok, booking_result = connector.add_booking(
            customer_id, room_number, check_in, check_out
        )
        if booking_ok:
            # Show the actual saved Booking ID returned by the database
            self.booking_id_input.setText(str(booking_result))
            QMessageBox.information(
                self,
                "Customer & Booking Saved",
                f"Customer {name} ({customer_id}) registered successfully.\n"
                f"Booking {booking_result} created for Room {room_number} (now Occupied).",
            )
            self.clear_form()
            self.load_available_rooms()
            self.load_next_booking_id()
            self.name_input.setFocus()
        else:
            # Undo customer save so user can pick another room and retry
            connector.delete_customer(customer_id)
            QMessageBox.warning(self, "Booking Error", booking_result)
            self.load_available_rooms()
            self.load_next_booking_id()

    def clear_form(self):
        for field in (
            self.name_input,
            self.phone_input,
            self.email_input,
            self.address_input,
            self.id_number_input,
        ):
            field.clear()
        self.id_type_combo.setCurrentIndex(0)
        self.room_combo.setCurrentIndex(0)
        self.check_in_date.setDate(QDate.currentDate())
        self.check_out_date.setDate(QDate.currentDate().addDays(1))

    def showEvent(self, event):
        super().showEvent(event)
        self.load_available_rooms()
        self.load_next_booking_id()

    def closeEvent(self, event):
        self.video_widget.stop()
        super().closeEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = CustomerRegistrationWindow()
    win.show()
    sys.exit(app.exec())