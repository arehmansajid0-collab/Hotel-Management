import sys
from pathlib import Path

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

from admin_dashboard import AdminDashboardWindow

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QColor, QImage, QPainter
from PyQt6.QtMultimedia import QAudioOutput, QMediaPlayer, QVideoFrame, QVideoSink
from PyQt6.QtWidgets import (
    QApplication,
    QFrame,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

try:
    from theme import GOTHAM_QSS
except ImportError:
    GOTHAM_QSS = ""


class AdminLoginWindow(QWidget):
    def __init__(self):
        super().__init__()

        self.setObjectName("AdminLoginWindow")
        self.setWindowTitle("Admin Login - Gotham Hotel")
        self.resize(440, 540)
        self.setMinimumSize(400, 500)

        self._bg_frame: QImage | None = None

        # ---------------- VIDEO SINK BACKGROUND ----------------

        self.video_sink = QVideoSink(self)
        self.video_sink.videoFrameChanged.connect(self._on_video_frame)

        self.media_player = QMediaPlayer(self)
        self.audio_output = QAudioOutput(self)

        self.audio_output.setVolume(0.0)
        self.media_player.setLoops(QMediaPlayer.Loops.Infinite)
        self.media_player.setAudioOutput(self.audio_output)
        self.media_player.setVideoSink(self.video_sink)
        self.media_player.errorOccurred.connect(self._handle_video_error)

        video_path = (
            Path(__file__).resolve().parent
            / ".."
            / "assets"
            / "hotel_bg.mp4"
        )

        if video_path.exists():
            self.media_player.setSource(QUrl.fromLocalFile(str(video_path)))
            self.media_player.play()
        else:
            print(f"Video file not found: {video_path}")

        # ---------------- GOTHAM HOTEL THEME ----------------

        self.setStyleSheet(GOTHAM_QSS + """
            QWidget#AdminLoginWindow {
                background-color: #101216;
            }

            QFrame#Card {
            background-color: transparent;
            border: none;
            border-radius: 18px;
            }

            QFrame#Card QLabel {
                background-color: transparent;
                color: #f3ead8;
                font-weight: 800;
            }

            QLabel#Title {
                color: #e5b84b;
                font-size: 28px;
                font-weight: 900;
                letter-spacing: 1px;
            }

            QLabel#Subtitle {
                color: #b9ad95;
                font-size: 15px;
                font-weight: 700;
            }

            QLineEdit {
                background-color: #1d2129;
                color: #f8f2e4;
                border: 1px solid #5e4718;
                border-radius: 10px;
                padding: 12px 14px;
                font-size: 14px;
                font-weight: 700;
            }

            QLineEdit:hover {
                border: 1px solid #c8962e;
            }

            QLineEdit:focus {
                border: 2px solid #e5b84b;
                background-color: #222731;
            }

            QPushButton {
                background-color: #6d531d;
                color: #ffffff;
                border: 1px solid #8c6a24;
                border-radius: 12px;
                padding: 12px 16px;
                font-size: 15px;
                font-weight: 900;
            }

            QPushButton:hover {
                background-color: #e5b84b;
                color: #101216;
                border: 1px solid #e5b84b;
            }

            QPushButton:pressed {
                background-color: #8c6a24;
                color: #ffffff;
            }

            QPushButton#Secondary {
                background-color: transparent;
                color: #e5b84b;
                border: 1px solid transparent;
                border-radius: 10px;
                font-size: 13px;
                font-weight: 800;
            }

            QPushButton#Secondary:hover {
                background-color: rgba(34, 39, 49, 180);
                color: #e5b84b;
                border: 1px solid #8c6a24;
            }
        """)

        # ---------------- MAIN LAYOUT ----------------

        root = QVBoxLayout(self)
        root.setContentsMargins(32, 32, 32, 32)
        root.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.card = QFrame(self)
        self.card.setObjectName("Card")
        self.card.setMinimumWidth(340)
        self.card.setMaximumWidth(420)

        layout = QVBoxLayout(self.card)
        layout.setContentsMargins(28, 36, 28, 36)
        layout.setSpacing(14)

        title = QLabel("ADMIN LOGIN")
        title.setObjectName("Title")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        welcome = QLabel("Welcome Back!")
        welcome.setObjectName("Subtitle")
        welcome.setAlignment(Qt.AlignmentFlag.AlignCenter)

        username_label = QLabel("USERNAME")
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Enter your username")
        self.username_input.setMinimumHeight(46)

        password_label = QLabel("PASSWORD")
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Enter your password")
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_input.setMinimumHeight(46)
        self.password_input.returnPressed.connect(self._handle_login)

        login_btn = QPushButton("LOGIN")
        login_btn.setMinimumHeight(48)
        login_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        login_btn.clicked.connect(self._handle_login)

        forgot_btn = QPushButton("Forgot Password?")
        forgot_btn.setObjectName("Secondary")
        forgot_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        forgot_btn.clicked.connect(self._handle_forgot_password)

        layout.addWidget(title)
        layout.addWidget(welcome)
        layout.addSpacing(18)
        layout.addWidget(username_label)
        layout.addWidget(self.username_input)
        layout.addWidget(password_label)
        layout.addWidget(self.password_input)
        layout.addSpacing(14)
        layout.addWidget(login_btn)
        layout.addWidget(forgot_btn)

        root.addWidget(self.card)

    def _on_video_frame(self, frame: QVideoFrame):
        if not frame.isValid():
            return
        image = frame.toImage()
        if not image.isNull():
            self._bg_frame = image.convertToFormat(QImage.Format.Format_RGB32)
            self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#101216"))

        if self._bg_frame is not None and not self._bg_frame.isNull():
            scaled = self._bg_frame.scaled(
                self.size(),
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation,
            )
            x = (self.width() - scaled.width()) // 2
            y = (self.height() - scaled.height()) // 2
            painter.drawImage(x, y, scaled)
            # Subtle dark scrim so text and controls stay high-contrast
            painter.fillRect(self.rect(), QColor(16, 18, 22, 110))

        super().paintEvent(event)

    def _handle_video_error(self, error, error_string):
        if error != QMediaPlayer.Error.NoError:
            print(f"Video playback error: {error_string}")

    def _show_message(self, kind: str, title: str, text: str):
        box = QMessageBox(self)
        box.setWindowTitle(title)
        box.setText(text)
        box.setIcon(
            QMessageBox.Icon.Warning
            if kind == "warning"
            else QMessageBox.Icon.Information
        )
        box.setStyleSheet("""
            QMessageBox {
                background-color: #16191f;
                color: #f3ead8;
            }
            QMessageBox QLabel {
                color: #f3ead8;
                background-color: transparent;
            }
            QPushButton {
                background-color: #8c6a24;
                color: #ffffff;
                border-radius: 6px;
                padding: 6px 14px;
                min-width: 72px;
            }
            QPushButton:hover {
                background-color: #e5b84b;
            }
        """)
        box.exec()

    def _handle_forgot_password(self):
        self._show_message(
            "info",
            "Reset",
            "Contact the system administrator to reset credentials.",
        )

    def _handle_login(self):
        user = self.username_input.text().strip()
        pwd = self.password_input.text()

        if not user or not pwd:
            self._show_message(
                "warning",
                "Missing Fields",
                "Please enter both username and password.",
            )
            return

        # Check admin credentials in PostgreSQL using connector.py
        admin = connector.verify_admin_login(user, pwd)

        if admin:
            self._show_message(
                "info",
                "Authenticated",
                f"Welcome {admin['full_name']} ({admin['role']})!",
            )

            self.dashboard_window = AdminDashboardWindow()
            self.dashboard_window.show()

            self.close()
        else:
            self._show_message(
                "warning",
                "Login Failed",
                "Invalid username or password.",
            )


if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = AdminLoginWindow()
    win.show()
    sys.exit(app.exec())