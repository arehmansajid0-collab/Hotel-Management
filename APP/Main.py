import os
import sys
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap, QPalette, QBrush
from PyQt6.QtWidgets import (
    QApplication, QLabel, QMessageBox,
    QPushButton, QVBoxLayout, QHBoxLayout, QWidget,
)

from theme import GOTHAM_QSS
from reception_dashboard import ReceptionDashboardWindow


class SplashWindow(QWidget):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Gotham Hotel")
        self.resize(1280, 720)
        self.setStyleSheet(GOTHAM_QSS)

        self.reception_win = None

        # Background Image
        base_dir = os.path.dirname(os.path.abspath(__file__))
        bg_path = os.path.join(base_dir,".." ,"assets", "Gaming Channel.png")
        self.bg_pixmap = QPixmap(bg_path)
        self._update_background()

        # Splash Layout
        layout = QVBoxLayout(self)
        layout.setContentsMargins(56, 44, 56, 42)
        layout.setSpacing(12)

        layout.addStretch(1)

        # Hotel Title
        title = QLabel("GOTHAM HOTEL")
        title.setAlignment(
            Qt.AlignmentFlag.AlignRight |
            Qt.AlignmentFlag.AlignVCenter
        )

        title.setStyleSheet(
            "QLabel { color: #faf9f5; "
            "font-family: 'Georgia'; "
            "font-size: 42px; "
            "font-weight: bold; "
            "letter-spacing: 5px; "
            "background: transparent; "
            "padding: 8px 4px; }"
        )

        # Tagline
        tagline = QLabel(
            "WELCOME TO APPLICATION PRESS GET STARTED"
        )
        tagline.setAlignment(
            Qt.AlignmentFlag.AlignRight |
            Qt.AlignmentFlag.AlignVCenter
        )

        tagline.setStyleSheet(
            "QLabel { color: #f7e6ba; "
            "font-family: 'Georgia'; "
            "font-size: 13px; "
            "letter-spacing: 2px; "
            "background: transparent; "
            "padding: 2px 4px; }"
        )

        layout.addWidget(title)
        layout.addWidget(tagline)

        layout.addStretch(3)

        # Get Started Button
        get_started_btn = QPushButton("GET STARTED")
        get_started_btn.setMinimumHeight(48)
        get_started_btn.setFixedWidth(210)

        get_started_btn.setStyleSheet(
            "QPushButton { "
            "color: #fff2c2; "
            "background-color: rgba(25, 20, 14, 220); "
            "border: 1px solid #c99b42; "
            "border-radius: 6px; "
            "font-size: 14px; "
            "font-weight: bold; "
            "letter-spacing: 2px; "
            "padding: 10px; }"

            "QPushButton:hover { "
            "background-color: rgba(116, 77, 20, 230); "
            "border: 1px solid #ffe19a; }"

            "QPushButton:pressed { "
            "background-color: rgba(45, 35, 20, 230); }"
        )

        get_started_btn.clicked.connect(self._enter_system)

        # Center Button
        hbox = QHBoxLayout()
        hbox.addStretch(1)
        hbox.addWidget(get_started_btn)
        hbox.addStretch(1)

        layout.addLayout(hbox)

    def _update_background(self):
        if not self.bg_pixmap.isNull():
            scaled_bg = self.bg_pixmap.scaled(
                self.size(),
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation
            )

            x = max(0, (scaled_bg.width() - self.width()) // 2)
            y = max(0, (scaled_bg.height() - self.height()) // 2)
            cropped_bg = scaled_bg.copy(x, y, self.width(), self.height())

            palette = self.palette()
            palette.setBrush(
                QPalette.ColorRole.Window,
                QBrush(cropped_bg)
            )

            self.setPalette(palette)
            self.setAutoFillBackground(True)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_background()

    def _enter_system(self):
        try:
            if self.reception_win is None:
                self.reception_win = ReceptionDashboardWindow()

            self.reception_win.show()
            self.reception_win.raise_()
            self.reception_win.activateWindow()

            self.close()

        except Exception as exc:
            QMessageBox.critical(
                self,
                "Navigation Error",
                str(exc)
            )


if __name__ == "__main__":
    app = QApplication(sys.argv)

    splash = SplashWindow()
    splash.show()

    sys.exit(app.exec())