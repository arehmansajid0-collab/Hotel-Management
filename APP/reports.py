import csv
import sys
from PyQt6.QtCore import QDate, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QDateEdit,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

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

from theme import GOTHAM_QSS


EXTRA_QSS = """
QLabel {
    background-color: transparent;
    border: none;
}
QFrame#Card {
    border-radius: 14px;
}
"""


def _to_qdate(value):
    if isinstance(value, QDate):
        return value
    if hasattr(value, "year") and hasattr(value, "month") and hasattr(value, "day"):
        return QDate(value.year, value.month, value.day)
    return QDate.fromString(str(value)[:10], "yyyy-MM-dd")


class BarChartWidget(QWidget):
    def __init__(self, values, unit_prefix="", unit_suffix=""):
        super().__init__()
        self.values = values
        self.unit_prefix = unit_prefix
        self.unit_suffix = unit_suffix
        self.empty_message = "No data for selected date range"
        self.setMinimumHeight(280)

    def set_data(self, values, unit_prefix="", unit_suffix="", empty_message="No data for selected date range"):
        self.values = values
        self.unit_prefix = unit_prefix
        self.unit_suffix = unit_suffix
        self.empty_message = empty_message
        self.update()

    def format_value(self, val):
        if self.unit_prefix and val >= 1000:
            scaled = val / 1000.0
            return f"{scaled:.0f}k" if scaled.is_integer() else f"{scaled:.1f}k"
        if isinstance(val, float) and not val.is_integer():
            return f"{val:.1f}{self.unit_suffix}"
        return f"{int(val)}{self.unit_suffix}"

    def paintEvent(self, event):
        painter = QPainter(self)
        try:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            rect = self.rect().adjusted(52, 28, -20, -40)

            # Empty state
            if not self.values:
                painter.setPen(QColor("#b8a98a"))
                painter.drawText(
                    rect,
                    Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap,
                    self.empty_message,
                )
                return

            max_val = max(val for _, val in self.values)
            if max_val <= 0:
                max_val = 1

            # Draw 4 horizontal gridlines and Y-axis numbers
            grid_pen = QPen(QColor("#4a3916"))
            grid_pen.setStyle(Qt.PenStyle.DashLine)
            steps = 4
            for step in range(steps + 1):
                y = rect.bottom() - (rect.height() * step / steps)
                painter.setPen(grid_pen)
                painter.drawLine(int(rect.left()), int(y), int(rect.right()), int(y))

                axis_val = (max_val * step / steps) if max_val < steps else int(max_val * step / steps)
                painter.setPen(QColor("#b8a98a"))
                painter.drawText(
                    QRectF(0, y - 10, rect.left() - 8, 20),
                    Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                    self.format_value(axis_val),
                )

            # Draw bottom baseline
            painter.setPen(QPen(QColor("#7a6028"), 1.5))
            painter.drawLine(int(rect.left()), int(rect.bottom()), int(rect.right()), int(rect.bottom()))

            # Draw rounded bars
            n = len(self.values)
            slot_w = rect.width() / n
            bar_w = min(slot_w * 0.5, 58)
            usable_h = max(rect.height() - 18, 1)

            for i, (label, val) in enumerate(self.values):
                clamped_val = max(float(val), 0.0)
                h = (clamped_val / float(max_val)) * usable_h
                x = rect.left() + i * slot_w + (slot_w - bar_w) / 2
                y = rect.bottom() - h

                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor("#c8962e"))
                painter.drawRoundedRect(QRectF(x, y, bar_w, h), 6, 6)

                # Value label on top of bar
                painter.setPen(QColor("#e5b84b"))
                painter.drawText(
                    QRectF(rect.left() + i * slot_w, y - 22, slot_w, 18),
                    Qt.AlignmentFlag.AlignCenter,
                    self.format_value(val),
                )

                # X-axis date label
                painter.setPen(QColor("#f3ead8"))
                painter.drawText(
                    QRectF(rect.left() + i * slot_w, rect.bottom() + 8, slot_w, 24),
                    Qt.AlignmentFlag.AlignCenter,
                    label,
                )
        finally:
            painter.end()


class ReportsWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Reports - Gotham Hotel")
        self.setMinimumSize(980, 620)
        self.resize(1080, 660)
        self.setStyleSheet(GOTHAM_QSS + EXTRA_QSS)

        self.currency = self._load_currency()

        self.report_meta = {
            "Sales Report": {"metric_header": "Revenue", "suffix": ""},
            "Occupancy Report": {"metric_header": "Occupancy", "suffix": "%"},
            "Customer Report": {"metric_header": "Guests", "suffix": ""},
            "Employee Report": {"metric_header": "Staff Joined", "suffix": ""},
            "Room Report": {"metric_header": "Rooms Booked", "suffix": ""},
        }

        self.current_report = "Sales Report"
        self.tab_buttons = {}
        self.current_records = []
        self.last_db_error = None

        self.setup_ui()
        self.switch_report("Sales Report")

    def _load_currency(self):
        settings = connector.get_hotel_settings()
        if settings and settings.get("currency"):
            return str(settings["currency"]).strip().upper()
        return "PKR"

    def _get_prefix(self, report_name):
        return f"{self.currency} " if report_name == "Sales Report" else ""

    def setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 22)
        root.setSpacing(16)

        # Header row: Title + Refresh + Export CSV button
        header_row = QHBoxLayout()
        title = QLabel("Reports & Analytics")
        title.setObjectName("Title")
        header_row.addWidget(title)
        header_row.addStretch()

        refresh_btn = QPushButton("Refresh")
        refresh_btn.setObjectName("Secondary")
        refresh_btn.setMinimumHeight(36)
        refresh_btn.setFixedWidth(100)
        refresh_btn.clicked.connect(self.reload_data)
        header_row.addWidget(refresh_btn)

        export_btn = QPushButton("Export CSV")
        export_btn.setMinimumHeight(36)
        export_btn.setFixedWidth(120)
        export_btn.clicked.connect(self.export_csv)
        header_row.addWidget(export_btn)
        root.addLayout(header_row)

        # Report selector tabs
        tabs_row = QHBoxLayout()
        tabs_row.setSpacing(10)
        for name in self.report_meta:
            btn = QPushButton(name)
            btn.setMinimumHeight(38)
            btn.setObjectName("Secondary")
            btn.clicked.connect(lambda checked, report_name=name: self.switch_report(report_name))
            self.tab_buttons[name] = btn
            tabs_row.addWidget(btn)
        root.addLayout(tabs_row)

        # Date range filter row
        filter_row = QHBoxLayout()
        filter_row.setSpacing(10)

        today = QDate.currentDate()
        self.initial_from = QDate(2025, 1, 1)
        self.initial_to = QDate(max(today.year(), 2026), 12, 31)

        self.from_date = QDateEdit(self.initial_from)
        self.from_date.setCalendarPopup(True)
        self.from_date.setDisplayFormat("yyyy-MM-dd")
        self.from_date.setMinimumHeight(34)
        self.from_date.setMaximumDate(self.initial_to)
        self.from_date.dateChanged.connect(self.on_from_date_changed)

        self.to_date = QDateEdit(self.initial_to)
        self.to_date.setCalendarPopup(True)
        self.to_date.setDisplayFormat("yyyy-MM-dd")
        self.to_date.setMinimumHeight(34)
        self.to_date.setMinimumDate(self.initial_from)
        self.to_date.dateChanged.connect(self.on_to_date_changed)

        reset_btn = QPushButton("Reset Dates")
        reset_btn.setObjectName("Secondary")
        reset_btn.setMinimumHeight(34)
        reset_btn.setFixedWidth(110)
        reset_btn.clicked.connect(self.reset_dates)

        filter_row.addWidget(QLabel("From:"))
        filter_row.addWidget(self.from_date)
        filter_row.addWidget(QLabel("To:"))
        filter_row.addWidget(self.to_date)
        filter_row.addWidget(reset_btn)
        filter_row.addStretch()
        root.addLayout(filter_row)

        # Summary KPI cards row
        kpi_row = QHBoxLayout()
        kpi_row.setSpacing(14)

        self.total_card, self.total_label_title, self.total_label_value = self.create_summary_card("Total")
        self.avg_card, self.avg_label_title, self.avg_label_value = self.create_summary_card("Average")
        self.peak_card, self.peak_label_title, self.peak_label_value = self.create_summary_card("Highest")

        kpi_row.addWidget(self.total_card)
        kpi_row.addWidget(self.avg_card)
        kpi_row.addWidget(self.peak_card)
        root.addLayout(kpi_row)

        # Main content: Chart card (left) + Data breakdown table card (right)
        content_row = QHBoxLayout()
        content_row.setSpacing(16)

        chart_card = QFrame()
        chart_card.setObjectName("Card")
        chart_layout = QVBoxLayout(chart_card)
        chart_layout.setContentsMargins(18, 18, 18, 18)
        chart_layout.setSpacing(10)

        self.active_label = QLabel(self.current_report)
        self.active_label.setStyleSheet("color: #e5b84b; font-weight: bold; font-size: 14px;")
        chart_layout.addWidget(self.active_label)

        self.chart = BarChartWidget([])
        chart_layout.addWidget(self.chart, 1)

        table_card = QFrame()
        table_card.setObjectName("Card")
        table_layout = QVBoxLayout(table_card)
        table_layout.setContentsMargins(18, 18, 18, 18)
        table_layout.setSpacing(10)

        table_title = QLabel("Report Breakdown")
        table_title.setStyleSheet("color: #e5b84b; font-weight: bold; font-size: 14px;")
        table_layout.addWidget(table_title)

        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Date", "Value", "Notes"])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(36)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)

        table_layout.addWidget(self.table, 1)

        content_row.addWidget(chart_card, 6)
        content_row.addWidget(table_card, 5)
        root.addLayout(content_row, 1)

    def create_summary_card(self, title_text):
        card = QFrame()
        card.setObjectName("Card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(4)

        title_lbl = QLabel(title_text)
        title_font = QFont()
        title_font.setPointSize(9)
        title_lbl.setFont(title_font)

        val_lbl = QLabel("0")
        val_lbl.setObjectName("KpiValue")
        val_font = QFont()
        val_font.setPointSize(16)
        val_font.setBold(True)
        val_lbl.setFont(val_font)

        layout.addWidget(title_lbl)
        layout.addWidget(val_lbl)
        return card, title_lbl, val_lbl

    def fetch_records(self):
        start_iso = self.from_date.date().toString("yyyy-MM-dd")
        end_iso = self.to_date.date().toString("yyyy-MM-dd")
        raw_records = []

        if self.current_report == "Sales Report":
            rows = connector.get_sales_report(start_iso, end_iso)
            for r in rows:
                dt = _to_qdate(r["report_date"])
                collected = float(r.get("total_collected") or 0.0)
                billed = float(r.get("total_billed") or 0.0)
                bills = int(r.get("total_bills") or 0)
                bill_word = "bill" if bills == 1 else "bills"
                note = f"{bills} {bill_word} | Billed: {self.currency} {billed:,.0f}"
                raw_records.append((dt, collected, note))

        elif self.current_report == "Occupancy Report":
            rows = connector.get_occupancy_report(start_iso, end_iso)
            for r in rows:
                dt = _to_qdate(r["report_date"])
                pct = float(r.get("occupancy_pct") or 0.0)
                occupied = int(r.get("occupied_rooms") or 0)
                total = int(r.get("total_rooms") or 0)
                note = f"{occupied} of {total} rooms occupied"
                raw_records.append((dt, pct, note))

        elif self.current_report == "Customer Report":
            rows = connector.get_customer_report(start_iso, end_iso)
            for r in rows:
                dt = _to_qdate(r["report_date"])
                count = int(r.get("new_customers") or 0)
                reg_word = "registration" if count == 1 else "registrations"
                note = f"{count} new {reg_word}"
                raw_records.append((dt, count, note))

        elif self.current_report == "Employee Report":
            rows = connector.get_employee_report(start_iso, end_iso)
            for r in rows:
                dt = _to_qdate(r["report_date"])
                joined = int(r.get("joined_count") or 0)
                active = int(r.get("active_count") or 0)
                inactive = int(r.get("inactive_count") or 0)
                positions = r.get("positions") or "—"
                note = f"{active} active, {inactive} inactive | {positions}"
                raw_records.append((dt, joined, note))

        elif self.current_report == "Room Report":
            rows = connector.get_room_report(start_iso, end_iso)
            for r in rows:
                dt = _to_qdate(r["report_date"])
                booked = int(r.get("rooms_booked") or 0)
                room_numbers = r.get("room_numbers") or "—"
                note = f"Rooms: {room_numbers}"
                raw_records.append((dt, booked, note))

        self.last_db_error = connector.get_last_error()

        multi_year = len({dt.year() for dt, _, _ in raw_records}) > 1
        label_fmt = "MMM d 'yy" if multi_year else "MMM d"
        return [(dt, dt.toString(label_fmt), val, note) for dt, val, note in raw_records]

    def format_metric(self, val, prefix, suffix):
        if isinstance(val, float):
            if val.is_integer():
                return f"{prefix}{int(val):,}{suffix}"
            decimals = 2 if prefix else 1
            return f"{prefix}{val:,.{decimals}f}{suffix}"
        return f"{prefix}{val:,}{suffix}"

    def reload_data(self):
        self.currency = self._load_currency()
        self.refresh_report()

    def refresh_report(self):
        report_info = self.report_meta[self.current_report]
        prefix = self._get_prefix(self.current_report)
        suffix = report_info["suffix"]
        records = self.fetch_records()
        self.current_records = records

        if self.last_db_error:
            self.active_label.setText(f"{self.current_report} (Database Error)")
            empty_msg = f"Database error:\n{self.last_db_error}"
        else:
            self.active_label.setText(self.current_report)
            empty_msg = "No data for selected date range"

        # Update chart
        chart_values = [(label, val) for _, label, val, _ in records]
        self.chart.set_data(chart_values, prefix, suffix, empty_message=empty_msg)

        # Update table
        self.table.setHorizontalHeaderLabels(["Date", report_info["metric_header"], "Notes"])
        self.table.setRowCount(0)
        for dt, _, val, note in records:
            row = self.table.rowCount()
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(dt.toString("yyyy-MM-dd")))
            self.table.setItem(row, 1, QTableWidgetItem(self.format_metric(val, prefix, suffix)))
            self.table.setItem(row, 2, QTableWidgetItem(note))

        # Update summary KPI cards
        if not records:
            self.total_label_value.setText("—")
            self.avg_label_value.setText("—")
            self.peak_label_value.setText("—")
            return

        values = [val for _, _, val, _ in records]
        total_val = sum(values)
        avg_val = total_val / len(values)
        peak_record = max(records, key=lambda item: item[2])

        if self.current_report == "Occupancy Report":
            self.total_label_title.setText("Days Shown")
            self.total_label_value.setText(str(len(records)))
        else:
            self.total_label_title.setText(f"Total {report_info['metric_header']}")
            self.total_label_value.setText(self.format_metric(total_val, prefix, suffix))

        self.avg_label_title.setText(f"Average {report_info['metric_header']}")
        self.avg_label_value.setText(self.format_metric(avg_val, prefix, suffix))

        self.peak_label_title.setText(f"Peak ({peak_record[1]})")
        self.peak_label_value.setText(self.format_metric(peak_record[2], prefix, suffix))

    def switch_report(self, name):
        self.current_report = name
        for tab_name, btn in self.tab_buttons.items():
            btn.setObjectName("" if tab_name == name else "Secondary")
        self.setStyleSheet(GOTHAM_QSS + EXTRA_QSS)
        self.refresh_report()

    def on_from_date_changed(self, new_date):
        self.to_date.setMinimumDate(new_date)
        self.refresh_report()

    def on_to_date_changed(self, new_date):
        self.from_date.setMaximumDate(new_date)
        self.refresh_report()

    def reset_dates(self):
        self.from_date.setMaximumDate(self.initial_to)
        self.to_date.setMinimumDate(self.initial_from)
        self.from_date.setDate(self.initial_from)
        self.to_date.setDate(self.initial_to)
        self.refresh_report()

    def export_csv(self):
        records = self.current_records
        if not records:
            QMessageBox.warning(self, "Export Failed", "No data available in the selected range.")
            return

        default_name = self.current_report.lower().replace(" ", "_") + ".csv"
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Report to CSV",
            default_name,
            "CSV Files (*.csv)",
        )
        if not file_path:
            return

        report_info = self.report_meta[self.current_report]
        with open(file_path, "w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(["Date", report_info["metric_header"], "Notes"])
            for dt, _, val, note in records:
                writer.writerow([dt.toString("yyyy-MM-dd"), val, note])

        QMessageBox.information(self, "Export Complete", f"Report saved to:\n{file_path}")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = ReportsWindow()
    win.show()
    sys.exit(app.exec())