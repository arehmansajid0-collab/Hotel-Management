import os
import sys

from PyQt6.QtCore import QDate, QRectF, Qt, QUrl
from PyQt6.QtGui import (
    QColor,
    QFont,
    QPainter,
    QPainterPath,
    QPen,
)
from PyQt6.QtMultimedia import QAudioOutput, QMediaPlayer, QVideoSink
from PyQt6.QtWidgets import (
    QApplication,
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
    def __init__(self, video_path="booking.mp4", radius=16, parent=None):
        super().__init__(parent)
        self.video_path = video_path
        self.radius = radius
        self._current_image = None
        filename = os.path.basename(self.video_path)
        self._placeholder_text = f"Hotel Video\n(Place '{filename}' in 'assets' folder)"

        self.setMinimumSize(380, 420)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        self.player = QMediaPlayer(self)
        self.audio_output = QAudioOutput(self)
        self.audio_output.setMuted(True)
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
            filename = os.path.basename(self.video_path)
            self._placeholder_text = f"Unable to play '{filename}'\n({error_string})"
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


class BookingDetailsWindow(QWidget):
    def __init__(self, booking_id=None):
        super().__init__()
        self.setWindowTitle("Booking Details - Gotham Hotel")
        self.setMinimumSize(940, 620)
        self.resize(1040, 660)
        self.setStyleSheet(GOTHAM_QSS + CUSTOM_QSS)

        self.current_booking_id = None

        self.setup_ui()

        # Only load automatically if a booking_id was passed in
        if booking_id:
            self.load_booking(booking_id, show_errors=True)

    def setup_ui(self):
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(24, 24, 24, 24)
        main_layout.setSpacing(20)

        main_layout.addWidget(self.create_video_card(), 5)
        main_layout.addWidget(self.create_details_card(), 6)

    def create_video_card(self):
        card = QFrame()
        card.setObjectName("Card")

        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(14)

        base_dir = os.path.dirname(os.path.abspath(__file__))
        video_path = os.path.join(base_dir, "..","assets", "booking.mp4")

        self.video_widget = RoundedVideoWidget(video_path=video_path, radius=16)
        layout.addWidget(self.video_widget, 1)

        heading = QLabel("Gotham Hotel")
        heading.setObjectName("Title")
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(heading)

        caption = QLabel("Reservation Lookup & Cancellation")
        caption.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(caption)

        return card

    def create_details_card(self):
        card = QFrame()
        card.setObjectName("Card")

        layout = QVBoxLayout(card)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)

        title = QLabel("Booking Details")
        title.setObjectName("Title")
        layout.addWidget(title)

        hint = QLabel("Enter a Booking ID to view reservation details or cancel a confirmed booking.")
        layout.addWidget(hint)

        search_row = QHBoxLayout()
        search_row.setSpacing(10)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Enter Booking ID (e.g. B001)")
        self.search_input.setMinimumHeight(38)
        self.search_input.setMaxLength(15)
        self.search_input.setClearButtonEnabled(True)
        self.search_input.returnPressed.connect(self.search_booking)

        self.find_btn = QPushButton("Find")
        self.find_btn.setMinimumHeight(38)
        self.find_btn.setFixedWidth(96)
        self.find_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.find_btn.clicked.connect(self.search_booking)

        search_row.addWidget(self.search_input, 1)
        search_row.addWidget(self.find_btn)
        layout.addLayout(self.make_field("Search Booking ID *", search_row))

        self.booking_id_field = self._create_readonly_field()
        self.status_field = self._create_readonly_field()
        self.customer_name_field = self._create_readonly_field()
        self.customer_phone_field = self._create_readonly_field()
        self.room_number_field = self._create_readonly_field()
        self.room_type_field = self._create_readonly_field()
        self.rate_field = self._create_readonly_field()
        self.check_in_field = self._create_readonly_field()
        self.check_out_field = self._create_readonly_field()
        self.nights_field = self._create_readonly_field()
        self.total_field = self._create_readonly_field()

        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(14)

        grid.addLayout(self.make_field("Booking ID", self.booking_id_field), 0, 0)
        grid.addLayout(self.make_field("Status", self.status_field), 0, 1)
        grid.addLayout(self.make_field("Customer Name", self.customer_name_field), 1, 0, 1, 2)
        grid.addLayout(self.make_field("Phone Number", self.customer_phone_field), 2, 0)
        grid.addLayout(self.make_field("Room Number", self.room_number_field), 2, 1)
        grid.addLayout(self.make_field("Room Type", self.room_type_field), 3, 0)
        grid.addLayout(self.make_field("Rate / Night (PKR)", self.rate_field), 3, 1)
        grid.addLayout(self.make_field("Check-In Date", self.check_in_field), 4, 0)
        grid.addLayout(self.make_field("Check-Out Date", self.check_out_field), 4, 1)
        grid.addLayout(self.make_field("Total Nights", self.nights_field), 5, 0)
        grid.addLayout(self.make_field("Estimated Total (PKR)", self.total_field), 5, 1)

        layout.addLayout(grid)

        # Quick payment summary pulled from billing_payments
        self.payment_info_label = QLabel("Paid: PKR 0.00  |  Est. Balance: PKR 0.00")
        info_font = QFont()
        info_font.setPointSize(9)
        info_font.setBold(True)
        self.payment_info_label.setFont(info_font)
        layout.addWidget(self.payment_info_label)

        layout.addStretch()

        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(12)

        self.clear_btn = QPushButton("Clear")
        self.clear_btn.setObjectName("Secondary")
        self.clear_btn.setMinimumHeight(40)
        self.clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clear_btn.clicked.connect(self.clear_details)

        self.refresh_btn = QPushButton("Refresh")
        self.refresh_btn.setObjectName("Secondary")
        self.refresh_btn.setMinimumHeight(40)
        self.refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.refresh_btn.clicked.connect(self.refresh_booking)

        self.cancel_btn = QPushButton("Cancel Booking")
        self.cancel_btn.setMinimumHeight(40)
        self.cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.clicked.connect(self.cancel_booking)

        btn_layout.addWidget(self.clear_btn, 1)
        btn_layout.addWidget(self.refresh_btn, 1)
        btn_layout.addWidget(self.cancel_btn, 2)
        layout.addLayout(btn_layout)

        return card

    def _create_readonly_field(self):
        field = QLineEdit()
        field.setReadOnly(True)
        field.setMinimumHeight(38)
        field.setPlaceholderText("—")
        return field

    def make_field(self, label_text, widget_or_layout):
        box = QVBoxLayout()
        box.setSpacing(6)

        label = QLabel(label_text)
        font = QFont()
        font.setPointSize(9)
        font.setBold(True)
        label.setFont(font)

        box.addWidget(label)
        if isinstance(widget_or_layout, QWidget):
            box.addWidget(widget_or_layout)
        else:
            box.addLayout(widget_or_layout)
        return box

    def get_paid_amount(self, bid):
        paid = 0.0
        try:
            for bill in connector.get_all_bills():
                if str(bill.get("booking_id", "")).upper() == bid:
                    paid += float(bill.get("amount_paid", 0) or 0)
        except Exception:
            pass
        return round(paid, 2)

    def search_booking(self):
        bid = self.search_input.text().strip().upper()
        if not bid:
            QMessageBox.warning(self, "Search Error", "Please enter a Booking ID to search.")
            self.search_input.setFocus()
            return
        self.load_booking(bid, show_errors=True)

    def refresh_booking(self):
        if self.current_booking_id:
            self.load_booking(self.current_booking_id, show_errors=True)
        else:
            self.search_booking()

    def load_booking(self, bid, show_errors=True):
        bid = bid.strip().upper()
        try:
            data = connector.get_booking_details(bid)
            db_error = connector.get_last_error() if hasattr(connector, "get_last_error") else None
            if db_error and not data:
                if show_errors:
                    QMessageBox.critical(
                        self,
                        "Database Error",
                        f"Could not load booking '{bid}' from the database.\n\n{db_error}",
                    )
                return

            if not data:
                if show_errors:
                    QMessageBox.information(
                        self,
                        "Booking Not Found",
                        f"Booking '{bid}' was not found in the database.",
                    )
                return

            check_in_raw = str(data.get("check_in_date", ""))[:10]
            check_out_raw = str(data.get("check_out_date", ""))[:10]
            check_in = QDate.fromString(check_in_raw, "yyyy-MM-dd")
            check_out = QDate.fromString(check_out_raw, "yyyy-MM-dd")

            nights = max(1, check_in.daysTo(check_out)) if check_in.isValid() and check_out.isValid() else 0

            try:
                rate = float(data.get("price_per_night", 0) or 0)
            except (TypeError, ValueError):
                rate = 0.0

            total = nights * rate if nights > 0 else 0.0
            paid = self.get_paid_amount(bid)
            balance = max(0.0, total - paid)
            status = str(data.get("booking_status", ""))

            self.current_booking_id = bid

            self.search_input.setText(bid)
            self.booking_id_field.setText(bid)
            self.status_field.setText(status)
            self.customer_name_field.setText(str(data.get("customer_name", "")))
            self.customer_phone_field.setText(str(data.get("customer_phone", "")))
            self.room_number_field.setText(str(data.get("room_number", "")))
            self.room_type_field.setText(str(data.get("room_type", "")))
            self.rate_field.setText(f"{rate:,.2f}")
            self.check_in_field.setText(check_in_raw)
            self.check_out_field.setText(check_out_raw)
            self.nights_field.setText(str(nights) if nights > 0 else "—")
            self.total_field.setText(f"{total:,.2f}" if nights > 0 else "—")
            self.payment_info_label.setText(f"Paid: PKR {paid:,.2f}  |  Est. Balance: PKR {balance:,.2f}")

            # Only Confirmed bookings can be cancelled
            self.cancel_btn.setEnabled(status == "Confirmed")
        except Exception as err:
            if show_errors:
                QMessageBox.critical(
                    self,
                    "Database Error",
                    f"Failed to load booking '{bid}':\n{err}",
                )

    def cancel_booking(self):
        if not self.current_booking_id:
            QMessageBox.warning(self, "No Booking Selected", "Please search for a booking first.")
            self.search_input.setFocus()
            return

        bid = self.current_booking_id
        try:
            latest = connector.get_booking_details(bid)
        except Exception as err:
            QMessageBox.critical(self, "Database Error", f"Could not verify booking {bid}:\n{err}")
            return

        if not latest:
            QMessageBox.warning(
                self,
                "Booking Not Found",
                f"Booking '{bid}' no longer exists in the database.",
            )
            self.clear_details()
            return

        status = str(latest.get("booking_status", ""))
        room_num = str(latest.get("room_number", ""))
        guest_name = str(latest.get("customer_name", ""))

        if status == "Cancelled":
            QMessageBox.information(self, "Already Cancelled", f"Booking {bid} is already Cancelled.")
            self.load_booking(bid, show_errors=False)
            return

        if status == "Checked-In":
            QMessageBox.warning(
                self,
                "Cannot Cancel",
                f"Booking {bid} is already Checked-In. Check the guest out instead.",
            )
            self.load_booking(bid, show_errors=False)
            return

        if status == "Checked-Out":
            QMessageBox.warning(
                self,
                "Cannot Cancel",
                f"Booking {bid} is already Checked-Out and cannot be cancelled.",
            )
            self.load_booking(bid, show_errors=False)
            return

        confirm = QMessageBox.question(
            self,
            "Confirm Cancellation",
            f"Cancel booking {bid} for {guest_name}?\n\n"
            f"Room {room_num} will be marked as Available again.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if confirm != QMessageBox.StandardButton.Yes:
            return

        try:
            success, message = connector.cancel_booking(bid)
            if success:
                QMessageBox.information(
                    self,
                    "Booking Cancelled",
                    f"Booking {bid} has been cancelled and Room {room_num} is now Available.",
                )
                self.load_booking(bid, show_errors=False)
            else:
                QMessageBox.warning(self, "Database Error", str(message))
        except Exception as err:
            QMessageBox.critical(
                self,
                "Unexpected Error",
                f"An error occurred while cancelling booking {bid}:\n{err}",
            )

    def clear_details(self):
        self.current_booking_id = None
        self.search_input.clear()

        for field in (
            self.booking_id_field,
            self.status_field,
            self.customer_name_field,
            self.customer_phone_field,
            self.room_number_field,
            self.room_type_field,
            self.rate_field,
            self.check_in_field,
            self.check_out_field,
            self.nights_field,
            self.total_field,
        ):
            field.clear()

        self.payment_info_label.setText("Paid: PKR 0.00  |  Est. Balance: PKR 0.00")
        self.cancel_btn.setEnabled(False)
        self.search_input.setFocus()

    def closeEvent(self, event):
        self.video_widget.stop()
        super().closeEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = BookingDetailsWindow()
    win.show()
    sys.exit(app.exec())
