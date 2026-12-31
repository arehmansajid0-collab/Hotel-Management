import sys
from PyQt6.QtWidgets import (
    QApplication, QComboBox, QFormLayout, QFrame, QHBoxLayout,
    QLabel, QLineEdit, QMessageBox, QPushButton, QVBoxLayout, QWidget,
)
from theme import GOTHAM_QSS


class SettingsWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Settings - Gotham Hotel")
        self.resize(620, 440)
        self.setStyleSheet(GOTHAM_QSS)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(14)

        title = QLabel("Settings")
        title.setObjectName("Title")
        root.addWidget(title)

        tabs = QHBoxLayout()
        for name in ("General", "Appearance", "Backup"):
            btn = QPushButton(name)
            btn.setObjectName("Secondary")
            btn.clicked.connect(lambda _, n=name: QMessageBox.information(self, "Settings", f"Tab: {n}"))
            tabs.addWidget(btn)
        root.addLayout(tabs)

        card = QFrame(objectName="Card")
        form = QFormLayout(card)
        form.setContentsMargins(24, 24, 24, 24)
        self.hotel_name = QLineEdit("Gotham Hotel")
        self.contact_email = QLineEdit("info@gothamhotel.com")
        self.currency_combo = QComboBox()
        self.currency_combo.addItems(["USD", "PKR", "EUR", "GBP"])
        form.addRow("Hotel Name", self.hotel_name)
        form.addRow("Contact Email", self.contact_email)
        form.addRow("Currency", self.currency_combo)
        root.addWidget(card)

        btns = QHBoxLayout()
        save_btn = QPushButton("Save Settings")
        save_btn.clicked.connect(lambda: QMessageBox.information(self, "Saved", "Settings updated."))
        reset_btn = QPushButton("Reset")
        reset_btn.setObjectName("Secondary")
        reset_btn.clicked.connect(self._reset)
        btns.addWidget(save_btn)
        btns.addWidget(reset_btn)
        root.addLayout(btns)

    def _reset(self):
        self.hotel_name.setText("Gotham Hotel")
        self.contact_email.setText("info@gothamhotel.com")
        self.currency_combo.setCurrentIndex(0)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = SettingsWindow()
    win.show()
    sys.exit(app.exec())