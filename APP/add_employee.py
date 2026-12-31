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

    def __init__(self, video_path="employee.mp4", radius=16, parent=None):
        super().__init__(parent)
        self.video_path = video_path
        self.radius = radius
        self._current_image = None
        self._placeholder_text = f"Hotel Video\n(Place '{video_path}' in project folder)"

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


class EmployeeRegistrationWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Employee Registration - Gotham Hotel")
        self.setMinimumSize(940, 580)
        self.resize(1040, 640)
        self.setStyleSheet(GOTHAM_QSS + CUSTOM_QSS)

        self.email_pattern = r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$"

        self.setup_ui()

    def setup_ui(self):
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(24, 24, 24, 24)
        main_layout.setSpacing(20)

        # Left side: Larger rounded video card
        video_card = self.create_video_card()
        main_layout.addWidget(video_card, 5)

        # Right side: Employee form card
        form_card = self.create_form_card()
        main_layout.addWidget(form_card, 6)

    def create_video_card(self):
        card = QFrame()
        card.setObjectName("Card")

        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(14)

        base_dir = os.path.dirname(os.path.abspath(__file__))
        video_path = os.path.join(base_dir, "..","assets", "employee.mp4")

        self.video_widget = RoundedVideoWidget(video_path=video_path, radius=16)
        layout.addWidget(self.video_widget, 1)

        # Short caption under video
        heading = QLabel("Gotham Hotel")
        heading.setObjectName("Title")
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(heading)

        caption = QLabel("Staff On boarding & Registration")
        caption.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(caption)

        return card

    def create_form_card(self):
        card = QFrame()
        card.setObjectName("Card")

        layout = QVBoxLayout(card)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)

        title = QLabel("New Employee Form")
        title.setObjectName("Title")
        layout.addWidget(title)

        hint = QLabel("All fields marked with * are required.")
        layout.addWidget(hint)

        # Full Name
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Enter full name")
        self.name_input.setMinimumHeight(38)
        self.name_input.setMaxLength(60)
        self.name_input.setClearButtonEnabled(True)
        name_validator = QRegularExpressionValidator(QRegularExpression(r"^[A-Za-z\s.'-]{0,60}$"))
        self.name_input.setValidator(name_validator)
        layout.addLayout(self.make_field("Full Name *", self.name_input))

        # Position & Join Date side by side
        row_layout = QHBoxLayout()
        row_layout.setSpacing(14)

        self.position_combo = QComboBox()
        self.position_combo.addItems(["Select Position", "Manager", "Receptionist", "Cleaner"])
        self.position_combo.setMinimumHeight(38)
        row_layout.addLayout(self.make_field("Position *", self.position_combo), 1)

        self.join_date = QDateEdit(QDate.currentDate())
        self.join_date.setCalendarPopup(True)
        self.join_date.setDisplayFormat("yyyy-MM-dd")
        self.join_date.setMinimumHeight(38)
        row_layout.addLayout(self.make_field("Join Date *", self.join_date), 1)

        layout.addLayout(row_layout)

        # Phone Number
        self.phone_input = QLineEdit()
        self.phone_input.setPlaceholderText("+92 300 1234567")
        self.phone_input.setMinimumHeight(38)
        self.phone_input.setMaxLength(20)
        self.phone_input.setClearButtonEnabled(True)
        phone_validator = QRegularExpressionValidator(QRegularExpression(r"^\+?[\d\s\-()]{0,20}$"))
        self.phone_input.setValidator(phone_validator)
        layout.addLayout(self.make_field("Phone Number *", self.phone_input))

        # Email
        self.email_input = QLineEdit()
        self.email_input.setPlaceholderText("employee@gothamhotel.com")
        self.email_input.setMinimumHeight(38)
        self.email_input.setMaxLength(100)
        self.email_input.setClearButtonEnabled(True)
        email_validator = QRegularExpressionValidator(QRegularExpression(r"^[A-Za-z0-9._%+\-@]{0,100}$"))
        self.email_input.setValidator(email_validator)
        self.email_input.returnPressed.connect(self.save_employee)
        layout.addLayout(self.make_field("Email *", self.email_input))

        layout.addStretch()

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(12)

        clear_btn = QPushButton("Clear")
        clear_btn.setMinimumHeight(40)
        clear_btn.clicked.connect(self.clear_form)

        save_btn = QPushButton("Save Employee")
        save_btn.setMinimumHeight(40)
        save_btn.setDefault(True)
        save_btn.clicked.connect(self.save_employee)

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
        name = self.name_input.text().strip()
        position = self.position_combo.currentText()
        phone = self.phone_input.text().strip()
        email = self.email_input.text().strip()

        if not name:
            QMessageBox.warning(self, "Validation Error", "Full Name is required.")
            self.name_input.setFocus()
            return False

        letters_only = re.findall(r"[A-Za-z]", name)
        if len(letters_only) < 2:
            QMessageBox.warning(self, "Validation Error", "Full Name must contain at least 2 letters.")
            self.name_input.setFocus()
            return False

        if position == "Select Position":
            QMessageBox.warning(self, "Validation Error", "Please select a position.")
            self.position_combo.setFocus()
            return False

        if not phone:
            QMessageBox.warning(self, "Validation Error", "Phone Number is required.")
            self.phone_input.setFocus()
            return False

        phone_digits = re.sub(r"\D", "", phone)
        if len(phone_digits) < 10 or len(phone_digits) > 15:
            QMessageBox.warning(self, "Validation Error", "Phone Number must have 10 to 15 digits.")
            self.phone_input.setFocus()
            return False

        if not email:
            QMessageBox.warning(self, "Validation Error", "Email address is required.")
            self.email_input.setFocus()
            return False

        if not re.match(self.email_pattern, email):
            QMessageBox.warning(self, "Validation Error", "Please enter a valid email address.")
            self.email_input.setFocus()
            return False

        return True

    def save_employee(self):
        if not self.validate_form():
            return

        name = " ".join(self.name_input.text().split())
        position = self.position_combo.currentText()
        join_date = self.join_date.date().toString("yyyy-MM-dd")
        phone = " ".join(self.phone_input.text().split())
        email = self.email_input.text().strip()

        # Save employee into PostgreSQL using db.py
        ok, result = connector.add_employee(name, position, join_date, phone, email)

        if ok:
            QMessageBox.information(
                self,
                "Employee Saved",
                f"Employee {name} ({result}) has been registered successfully.",
            )
            self.clear_form()
            self.name_input.setFocus()
        else:
            QMessageBox.warning(self, "Database Error", result)

    def clear_form(self):
        self.name_input.clear()
        self.position_combo.setCurrentIndex(0)
        self.phone_input.clear()
        self.email_input.clear()
        self.join_date.setDate(QDate.currentDate())

    def closeEvent(self, event):
        self.video_widget.stop()
        super().closeEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = EmployeeRegistrationWindow()
    win.show()
    sys.exit(app.exec())