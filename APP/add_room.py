import os
import sys
from PyQt6.QtCore import QRegularExpression, Qt, QUrl
from PyQt6.QtGui import QFont, QPainterPath, QRegion, QRegularExpressionValidator
from PyQt6.QtMultimedia import QAudioOutput, QMediaPlayer
from PyQt6.QtMultimediaWidgets import QVideoWidget
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from theme import GOTHAM_QSS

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



EXTRA_QSS = """
QLabel {
    background-color: transparent;
    border: none;
}
QFrame#Card {
    border-radius: 16px;
}
"""


class RoundedVideoWidget(QVideoWidget):
    def __init__(self, radius=14, parent=None):
        super().__init__(parent)
        self.radius = radius

    def resizeEvent(self, event):
        super().resizeEvent(event)
        path = QPainterPath()
        path.addRoundedRect(0, 0, self.width(), self.height(), self.radius, self.radius)
        region = QRegion(path.toFillPolygon().toPolygon())
        self.setMask(region)


class RoomRegistrationWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("New Room Form - Gotham Hotel")
        self.setMinimumSize(940, 560)
        self.resize(1040, 600)
        self.setStyleSheet(GOTHAM_QSS + EXTRA_QSS)

        self.media_player = None
        self.audio_output = None

        self.setup_ui()

    def setup_ui(self):
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(24, 24, 24, 24)
        main_layout.setSpacing(20)

        # Left side: Larger rounded video card
        video_card = self.create_video_card()
        main_layout.addWidget(video_card, 5)

        # Right side: Room form card
        form_card = self.create_form_card()
        main_layout.addWidget(form_card, 5)

    def create_video_card(self):
        card = QFrame()
        card.setObjectName("Card")

        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(14)

        # Path to video inside the assets folder next to this script
        base_dir = os.path.dirname(os.path.abspath(__file__))
        video_path = os.path.join(base_dir,"..", "assets", "room.mp4")

        if os.path.exists(video_path):
            self.video_widget = RoundedVideoWidget(radius=14)
            self.video_widget.setMinimumHeight(380)
            self.video_widget.setAspectRatioMode(Qt.AspectRatioMode.KeepAspectRatioByExpanding)

            self.media_player = QMediaPlayer(self)
            self.audio_output = QAudioOutput(self)
            self.audio_output.setMuted(True)

            self.media_player.setAudioOutput(self.audio_output)
            self.media_player.setVideoOutput(self.video_widget)
            self.media_player.setSource(QUrl.fromLocalFile(video_path))
            self.media_player.setLoops(QMediaPlayer.Loops.Infinite)
            self.media_player.play()

            layout.addWidget(self.video_widget, 1)
        else:
            fallback = QLabel("Video not found\nPlace 'room.mp4' inside the 'assets' folder")
            fallback.setAlignment(Qt.AlignmentFlag.AlignCenter)
            fallback.setMinimumHeight(380)
            fallback.setStyleSheet(
                "QLabel { border: 1px dashed gray; border-radius: 14px; padding: 16px; }"
            )
            layout.addWidget(fallback, 1)

        # Short caption under video
        heading = QLabel("Gotham Hotel")
        heading.setObjectName("Title")
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(heading)

        caption = QLabel("Room Setup & Registration")
        caption.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(caption)

        return card

    def create_form_card(self):
        card = QFrame()
        card.setObjectName("Card")

        layout = QVBoxLayout(card)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)

        title = QLabel("New Room Form")
        title.setObjectName("Title")
        layout.addWidget(title)

        hint = QLabel("All fields marked with * are required.")
        layout.addWidget(hint)

        # Room Number
        self.room_num = QLineEdit()
        self.room_num.setPlaceholderText("e.g. 101 or A102")
        self.room_num.setMinimumHeight(38)
        self.room_num.setMaxLength(10)
        self.room_num.setClearButtonEnabled(True)
        room_validator = QRegularExpressionValidator(QRegularExpression(r"^[A-Za-z0-9\-]{0,10}$"))
        self.room_num.setValidator(room_validator)
        layout.addLayout(self.make_field("Room Number *", self.room_num))

        # Room Type & Status side by side
        row_layout = QHBoxLayout()
        row_layout.setSpacing(14)

        self.room_type = QComboBox()
        self.room_type.addItems(["Select Type", "Single", "Double", "Suite", "Deluxe"])
        self.room_type.setMinimumHeight(38)
        row_layout.addLayout(self.make_field("Room Type *", self.room_type), 1)

        self.status_combo = QComboBox()
        self.status_combo.addItems(["Available", "Occupied", "Maintenance"])
        self.status_combo.setMinimumHeight(38)
        row_layout.addLayout(self.make_field("Status *", self.status_combo), 1)

        layout.addLayout(row_layout)

        # Price per Night
        self.price_input = QLineEdit()
        self.price_input.setPlaceholderText("e.g. 8500")
        self.price_input.setMinimumHeight(38)
        self.price_input.setMaxLength(10)
        self.price_input.setClearButtonEnabled(True)
        price_validator = QRegularExpressionValidator(QRegularExpression(r"^\d{0,7}(\.\d{0,2})?$"))
        self.price_input.setValidator(price_validator)
        self.price_input.returnPressed.connect(self.save_room)
        layout.addLayout(self.make_field("Price per Night *", self.price_input))

        layout.addStretch()

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(12)

        clear_btn = QPushButton("Clear")
        clear_btn.setObjectName("Secondary")
        clear_btn.setMinimumHeight(40)
        clear_btn.clicked.connect(self.clear_form)

        save_btn = QPushButton("Save Room")
        save_btn.setMinimumHeight(40)
        save_btn.setDefault(True)
        save_btn.clicked.connect(self.save_room)

        btn_layout.addWidget(clear_btn, 1)
        btn_layout.addWidget(save_btn, 2)
        layout.addLayout(btn_layout)

        return card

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

    def validate_form(self):
        room_no = self.room_num.text().strip().upper()
        rtype = self.room_type.currentText()
        price_text = self.price_input.text().strip()

        if not room_no:
            QMessageBox.warning(self, "Validation Error", "Room Number is required.")
            self.room_num.setFocus()
            return False

        if rtype == "Select Type":
            QMessageBox.warning(self, "Validation Error", "Please select a Room Type.")
            self.room_type.setFocus()
            return False

        if not price_text:
            QMessageBox.warning(self, "Validation Error", "Price per Night is required.")
            self.price_input.setFocus()
            return False

        try:
            price = float(price_text)
        except ValueError:
            QMessageBox.warning(self, "Validation Error", "Please enter a valid price.")
            self.price_input.setFocus()
            return False

        if price <= 0:
            QMessageBox.warning(self, "Validation Error", "Price per Night must be greater than 0.")
            self.price_input.setFocus()
            return False

        return True

    def save_room(self):
        if not self.validate_form():
            return

        room_number = self.room_num.text().strip().upper()
        room_type = self.room_type.currentText()
        price = float(self.price_input.text().strip())
        status = self.status_combo.currentText()

        # Save room in PostgreSQL database
        success, result = connector.add_room(room_number, room_type, price, status)

        if success:
            QMessageBox.information(
                self,
                "Room Saved",
                f"Room {result} ({room_type}) has been added successfully.",
            )
            self.clear_form()
            self.room_num.setFocus()
        else:
            QMessageBox.warning(self, "Database Error", result)

    def clear_form(self):
        self.room_num.clear()
        self.room_type.setCurrentIndex(0)
        self.price_input.clear()
        self.status_combo.setCurrentIndex(0)

    def closeEvent(self, event):
        if self.media_player is not None:
            self.media_player.stop()
        super().closeEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = RoomRegistrationWindow()
    win.show()
    sys.exit(app.exec())