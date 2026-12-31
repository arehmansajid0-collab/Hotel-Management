import os
import re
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


class AdminRegistrationWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("New Admin Form - Gotham Hotel")
        self.setMinimumSize(960, 580)
        self.resize(1060, 620)
        self.setStyleSheet(GOTHAM_QSS + EXTRA_QSS)

        self.email_pattern = r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$"
        self.media_player = None
        self.audio_output = None

        self.setup_ui()

    def setup_ui(self):
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(24, 24, 24, 24)
        main_layout.setSpacing(20)

        # Left side: Rounded video card
        video_card = self.create_video_card()
        main_layout.addWidget(video_card, 5)

        # Right side: Admin form card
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
        video_path = os.path.join(base_dir,"..", "assets", "admin.mp4")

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
            fallback = QLabel("Video not found\nPlace 'admin.mp4' inside the 'assets' folder")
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

        caption = QLabel("Admin Account & Access Setup")
        caption.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(caption)

        return card

    def create_form_card(self):
        card = QFrame()
        card.setObjectName("Card")

        layout = QVBoxLayout(card)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)

        title = QLabel("New Admin Form")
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

        # Username & Role side by side
        user_role_row = QHBoxLayout()
        user_role_row.setSpacing(14)

        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("e.g. admin_ahmed")
        self.username_input.setMinimumHeight(38)
        self.username_input.setMaxLength(25)
        self.username_input.setClearButtonEnabled(True)
        user_validator = QRegularExpressionValidator(QRegularExpression(r"^[A-Za-z0-9_]{0,25}$"))
        self.username_input.setValidator(user_validator)
        user_role_row.addLayout(self.make_field("Username *", self.username_input), 1)

        self.role_combo = QComboBox()
        self.role_combo.addItems(["Select Role", "Super Admin", "Hotel Admin", "Manager"])
        self.role_combo.setMinimumHeight(38)
        user_role_row.addLayout(self.make_field("Role *", self.role_combo), 1)

        layout.addLayout(user_role_row)

        # Email & Phone side by side
        contact_row = QHBoxLayout()
        contact_row.setSpacing(14)

        self.email_input = QLineEdit()
        self.email_input.setPlaceholderText("admin@gothamhotel.com")
        self.email_input.setMinimumHeight(38)
        self.email_input.setMaxLength(100)
        self.email_input.setClearButtonEnabled(True)
        email_validator = QRegularExpressionValidator(QRegularExpression(r"^[A-Za-z0-9._%+\-@]{0,100}$"))
        self.email_input.setValidator(email_validator)
        contact_row.addLayout(self.make_field("Email *", self.email_input), 1)

        self.phone_input = QLineEdit()
        self.phone_input.setPlaceholderText("+92 300 1234567")
        self.phone_input.setMinimumHeight(38)
        self.phone_input.setMaxLength(20)
        self.phone_input.setClearButtonEnabled(True)
        phone_validator = QRegularExpressionValidator(QRegularExpression(r"^\+?[\d\s\-()]{0,20}$"))
        self.phone_input.setValidator(phone_validator)
        contact_row.addLayout(self.make_field("Phone Number *", self.phone_input), 1)

        layout.addLayout(contact_row)

        # Password & Confirm Password side by side
        pass_row = QHBoxLayout()
        pass_row.setSpacing(14)

        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Min 6 characters")
        self.password_input.setMinimumHeight(38)
        self.password_input.setMaxLength(50)
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        pass_row.addLayout(self.make_field("Password *", self.password_input), 1)

        self.confirm_password_input = QLineEdit()
        self.confirm_password_input.setPlaceholderText("Re-enter password")
        self.confirm_password_input.setMinimumHeight(38)
        self.confirm_password_input.setMaxLength(50)
        self.confirm_password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.confirm_password_input.returnPressed.connect(self.save_admin)
        pass_row.addLayout(self.make_field("Confirm Password *", self.confirm_password_input), 1)

        layout.addLayout(pass_row)

        layout.addStretch()

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(12)

        clear_btn = QPushButton("Clear")
        clear_btn.setObjectName("Secondary")
        clear_btn.setMinimumHeight(40)
        clear_btn.clicked.connect(self.clear_form)

        save_btn = QPushButton("Save Admin")
        save_btn.setMinimumHeight(40)
        save_btn.setDefault(True)
        save_btn.clicked.connect(self.save_admin)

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
        username = self.username_input.text().strip().lower()
        role = self.role_combo.currentText()
        email = self.email_input.text().strip().lower()
        phone = self.phone_input.text().strip()
        password = self.password_input.text()
        confirm_password = self.confirm_password_input.text()

        if not name:
            QMessageBox.warning(self, "Validation Error", "Full Name is required.")
            self.name_input.setFocus()
            return False

        if len(re.findall(r"[A-Za-z]", name)) < 2:
            QMessageBox.warning(self, "Validation Error", "Full Name must contain at least 2 letters.")
            self.name_input.setFocus()
            return False

        if not username:
            QMessageBox.warning(self, "Validation Error", "Username is required.")
            self.username_input.setFocus()
            return False

        if len(username) < 4:
            QMessageBox.warning(self, "Validation Error", "Username must be at least 4 characters.")
            self.username_input.setFocus()
            return False

        if role == "Select Role":
            QMessageBox.warning(self, "Validation Error", "Please select a Role.")
            self.role_combo.setFocus()
            return False

        if not email:
            QMessageBox.warning(self, "Validation Error", "Email address is required.")
            self.email_input.setFocus()
            return False

        if not re.match(self.email_pattern, email):
            QMessageBox.warning(self, "Validation Error", "Please enter a valid email address.")
            self.email_input.setFocus()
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

        if not password:
            QMessageBox.warning(self, "Validation Error", "Password is required.")
            self.password_input.setFocus()
            return False

        if len(password) < 6:
            QMessageBox.warning(self, "Validation Error", "Password must be at least 6 characters long.")
            self.password_input.setFocus()
            return False

        if password != confirm_password:
            QMessageBox.warning(self, "Validation Error", "Passwords do not match.")
            self.confirm_password_input.setFocus()
            return False

        return True

    def save_admin(self):
        if not self.validate_form():
            return

        name = " ".join(self.name_input.text().split())
        username = self.username_input.text().strip().lower()
        role = self.role_combo.currentText()
        email = self.email_input.text().strip().lower()
        phone = " ".join(self.phone_input.text().split())
        password = self.password_input.text()

        # Save admin in PostgreSQL database
        success, result = connector.add_admin(
            name, username, role, email, phone, password
        )

        if success:
            QMessageBox.information(
                self,
                "Admin Saved",
                f"Admin {name} ({result}) has been created successfully.",
            )
            self.clear_form()
            self.name_input.setFocus()
        else:
            QMessageBox.warning(self, "Database Error", result)

    def clear_form(self):
        self.name_input.clear()
        self.username_input.clear()
        self.role_combo.setCurrentIndex(0)
        self.email_input.clear()
        self.phone_input.clear()
        self.password_input.clear()
        self.confirm_password_input.clear()

    def closeEvent(self, event):
        if self.media_player is not None:
            self.media_player.stop()
        super().closeEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = AdminRegistrationWindow()
    win.show()
    sys.exit(app.exec())