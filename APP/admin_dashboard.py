import importlib
import inspect
import os
import sys

from PyQt6.QtCore import QRectF, Qt, QUrl
from PyQt6.QtGui import QColor, QPainter
from PyQt6.QtMultimedia import QAudioOutput, QMediaPlayer, QVideoSink
from PyQt6.QtWidgets import (
    QAbstractButton,
    QApplication,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from theme import GOTHAM_QSS


# ================= GLOW BUTTON =================

class GlowButton(QPushButton):

    def __init__(self, text):
        super().__init__(text)

        self.setFixedSize(215, 58)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self.glow = QGraphicsDropShadowEffect(self)
        self.glow.setBlurRadius(0)
        self.glow.setOffset(0, 0)
        self.glow.setColor(QColor("#ffe19a"))

        self.setGraphicsEffect(self.glow)

        self.setStyleSheet("""
            QPushButton {
                color: #ffffff;
                background-color: rgba(25, 20, 14, 5);
                border: 1px solid rgba(201, 155, 66, 35);
                border-radius: 16px;

                font-family: Georgia;
                font-size: 13px;
                font-weight: 900;
                letter-spacing: 1px;

                padding: 10px 8px;
            }

            QPushButton:hover {
                color: #ffffff;
                background-color: rgba(201, 155, 66, 75);
                border: 1px solid rgba(255, 225, 154, 180);
                border-radius: 16px;
                font-weight: 900;
            }

            QPushButton:pressed {
                color: #ffffff;
                background-color: rgba(201, 155, 66, 110);
                border: 1px solid #ffe19a;
                border-radius: 16px;
            }
        """)

    def enterEvent(self, event):
        self.glow.setColor(QColor("#ffe19a"))
        self.glow.setBlurRadius(38)
        self.glow.setOffset(0, 0)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.glow.setBlurRadius(0)
        super().leaveEvent(event)


# ================= ADMIN DASHBOARD =================

class AdminDashboardWindow(QWidget):

    def __init__(self, on_logout=None):
        super().__init__()

        self.setWindowTitle("Admin Dashboard - Gotham Hotel")
        self.resize(1200, 780)
        self.setMinimumSize(1000, 700)

        self.setStyleSheet(GOTHAM_QSS)

        self._on_logout = on_logout
        self._windows: dict[str, QWidget] = {}

        # ================= BACKGROUND VIDEO =================

        self._bg_frame = None
        base_dir = os.path.dirname(os.path.abspath(__file__))
        video_path = os.path.join(base_dir, "..","assets", "admin_bg.mp4")

        self.bg_player = QMediaPlayer(self)
        self.bg_audio = QAudioOutput(self)
        self.bg_audio.setMuted(True)
        self.bg_player.setAudioOutput(self.bg_audio)

        self.bg_sink = QVideoSink(self)
        self.bg_sink.videoFrameChanged.connect(self._on_bg_frame)
        self.bg_player.setVideoSink(self.bg_sink)
        self.bg_player.setLoops(QMediaPlayer.Loops.Infinite)

        if os.path.exists(video_path):
            self.bg_player.setSource(QUrl.fromLocalFile(video_path))
            self.bg_player.play()

        # ================= ROOT LAYOUT =================

        root = QVBoxLayout(self)
        root.setContentsMargins(40, 25, 40, 20)
        root.setSpacing(14)

        # ================= HEADER =================

        title = QLabel("GOTHAM HOTEL")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("""
            QLabel {
                color: #faf9f5;
                font-family: Georgia;
                font-size: 34px;
                font-weight: bold;
                letter-spacing: 5px;
                background: transparent;
            }
        """)

        subtitle = QLabel("ADMIN DASHBOARD  |  HOTEL MANAGEMENT SYSTEM")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet("""
            QLabel {
                color: #f7e6ba;
                font-family: Georgia;
                font-size: 11px;
                font-weight: bold;
                letter-spacing: 2px;
                background: transparent;
            }
        """)

        root.addWidget(title)
        root.addWidget(subtitle)

        # ================= GOLD DIVIDER =================

        divider = QWidget()
        divider.setFixedHeight(2)
        divider.setStyleSheet("""
            background-color: #c99b42;
            border: none;
        """)
        root.addWidget(divider)

        # ================= SECTION HEADING =================

        section_title = QLabel("ADMINISTRATION & OPERATIONS")
        section_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        section_title.setStyleSheet("""
            QLabel {
                color: #f7e6ba;
                font-family: Georgia;
                font-size: 16px;
                font-weight: 900;
                letter-spacing: 3px;
                background: transparent;
            }
        """)
        root.addWidget(section_title)

        root.addStretch(1)

        # ================= U-FRAME BUTTON PATTERN (OPEN CENTER) =================
        # 3 buttons on the left, 3 on the right, 3 across the bottom

        left_modules = [
            "add_admin",
            "add_employee",
            "add_room",
        ]
        right_modules = [
            "manage_customer",
            "manage_room",
            "manage_employee",
        ]
        bottom_modules = [
            "reception_dashboard",
            "booking_details",
            "reports",
        ]

        middle_row = QHBoxLayout()
        middle_row.setContentsMargins(10, 0, 10, 0)

        left_col = QVBoxLayout()
        left_col.setSpacing(16)
        for module_name in left_modules:
            left_col.addWidget(self._create_nav_button(module_name))

        # ================= CENTER ADMIN TEXT =================

        center_text = QLabel("ADMIN")
        center_text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        center_text.setStyleSheet("""
            QLabel {
                color: #f0c96a;
                font-family: Georgia;
                font-size: 52px;
                font-weight: 900;
                letter-spacing: 10px;
                background: transparent;
                border: none;
            }
        """)

        text_glow = QGraphicsDropShadowEffect(self)
        text_glow.setBlurRadius(28)
        text_glow.setOffset(0, 0)
        text_glow.setColor(QColor("#c99b42"))
        center_text.setGraphicsEffect(text_glow)

        right_col = QVBoxLayout()
        right_col.setSpacing(16)
        for module_name in right_modules:
            right_col.addWidget(self._create_nav_button(module_name))

        middle_row.addLayout(left_col)
        middle_row.addStretch(1)
        middle_row.addWidget(center_text, 0, Qt.AlignmentFlag.AlignCenter)
        middle_row.addStretch(1)
        middle_row.addLayout(right_col)

        root.addLayout(middle_row)

        root.addStretch(1)

        # ================= BOTTOM ROW =================

        bottom_btn_row = QHBoxLayout()
        bottom_btn_row.setSpacing(14)
        bottom_btn_row.addStretch()
        for module_name in bottom_modules:
            bottom_btn_row.addWidget(self._create_nav_button(module_name))
        bottom_btn_row.addStretch()

        root.addLayout(bottom_btn_row)

        # ================= LOGOUT =================

        logout_btn = QPushButton("LOGOUT")
        logout_btn.setFixedSize(150, 38)
        logout_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        logout_btn.setStyleSheet("""
            QPushButton {
                color: #c99b42;
                background: transparent;
                border: none;

                font-family: Georgia;
                font-size: 13px;
                font-weight: 900;
                letter-spacing: 3px;
            }

            QPushButton:hover {
                color: #fff2c2;
                background: transparent;
                border: none;
            }

            QPushButton:pressed {
                color: #ffe19a;
                background: transparent;
                border: none;
            }
        """)
        logout_btn.clicked.connect(self._handle_logout)

        logout_layout = QHBoxLayout()
        logout_layout.addStretch()
        logout_layout.addWidget(logout_btn)
        logout_layout.addStretch()

        root.addLayout(logout_layout)

    # ================= BUTTON HELPER =================

    def _create_nav_button(self, module_name: str) -> GlowButton:
        button_text = module_name.replace("_", " ").upper()
        btn = GlowButton(button_text)
        btn.clicked.connect(
            lambda _, name=module_name: self._handle_nav(name)
        )
        return btn

    # ================= BACKGROUND VIDEO =================

    def _on_bg_frame(self, frame):
        if frame.isValid():
            image = frame.toImage()
            if not image.isNull():
                self._bg_frame = image
                self.update()

    def paintEvent(self, event):
        if self._bg_frame is not None and self.width() > 0 and self.height() > 0:
            painter = QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

            rect = QRectF(self.rect())
            img_w = self._bg_frame.width()
            img_h = self._bg_frame.height()

            if img_w > 0 and img_h > 0:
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

                painter.drawImage(rect, self._bg_frame, QRectF(src_x, src_y, src_w, src_h))
                return

        super().paintEvent(event)

    def closeEvent(self, event):
        self.bg_player.stop()
        super().closeEvent(event)

    # ================= NAVIGATION =================

    @staticmethod
    def _can_instantiate_no_args(cls) -> bool:
        try:
            sig = inspect.signature(cls.__init__)
            for index, param in enumerate(sig.parameters.values()):
                if index == 0:  # self
                    continue
                if param.kind in (
                    inspect.Parameter.VAR_POSITIONAL,
                    inspect.Parameter.VAR_KEYWORD,
                ):
                    continue
                if param.default is inspect.Parameter.empty:
                    return False
            return True
        except (TypeError, ValueError):
            return True

    @classmethod
    def _find_window_class(cls, module):
        ignored_bases = (QAbstractButton, QLabel)
        candidates = []

        for _, obj in inspect.getmembers(module, inspect.isclass):
            if (
                issubclass(obj, QWidget)
                and obj is not QWidget
                and obj.__module__ == module.__name__
                and not issubclass(obj, ignored_bases)
            ):
                candidates.append(obj)

        if not candidates:
            return None

        def score(candidate):
            name = candidate.__name__.lower()
            return (
                1 if cls._can_instantiate_no_args(candidate) else 0,
                1 if issubclass(candidate, QMainWindow) else 0,
                1
                if any(
                    kw in name
                    for kw in (
                        "window",
                        "dashboard",
                        "dialog",
                        "screen",
                        "page",
                        "panel",
                    )
                )
                else 0,
                0 if issubclass(candidate, QFrame) else 1,
            )

        candidates.sort(key=score, reverse=True)
        return candidates[0]

    def _handle_nav(self, module_name: str):
        if module_name == "admin_dashboard":
            self.show()
            self.raise_()
            self.activateWindow()
            return

        target_module = module_name

        try:
            win = self._windows.get(module_name)
            if win is not None and self._is_alive(win):
                win.show()
                win.raise_()
                win.activateWindow()
                return

            base_dir = os.path.dirname(os.path.abspath(__file__))
            if base_dir not in sys.path:
                sys.path.insert(0, base_dir)

            module = importlib.import_module(target_module)
            window_class = self._find_window_class(module)

            if window_class is None:
                QMessageBox.information(
                    self,
                    "Module Error",
                    f"No QWidget window class found in {target_module}.py",
                )
                return

            win = window_class()
            win.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, False)
            self._windows[module_name] = win

            win.show()
            win.raise_()
            win.activateWindow()

        except Exception as exc:
            QMessageBox.critical(
                self,
                "Navigation Error",
                f"Failed to open {target_module}:\n\n{exc}",
            )

    def _open_section(self, name: str):
        self._handle_nav(name.lower().replace(" ", "_"))

    # ================= WINDOW CHECK =================

    @staticmethod
    def _is_alive(widget: QWidget) -> bool:
        try:
            _ = widget.windowTitle()
            return True
        except RuntimeError:
            return False

    # ================= LOGOUT =================

    def _handle_logout(self):
        for win in list(self._windows.values()):
            try:
                win.close()
            except RuntimeError:
                pass

        if callable(self._on_logout):
            self._on_logout()

        self.close()


# ================= APPLICATION ENTRY POINT =================

if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = AdminDashboardWindow()
    win.show()
    sys.exit(app.exec())