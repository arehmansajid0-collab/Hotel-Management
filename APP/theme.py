GOTHAM_QSS = """
QWidget {
    background-color: #0d0f12;
    color: #f3ead8;
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 13px;
}
QFrame#Card {
    background-color: #16191f;
    border: 1px solid #8c6a24;
    border-radius: 10px;
}
QFrame#Sidebar {
    background-color: #12151a;
    border-right: 1px solid #5e4718;
}
QLabel#Title {
    color: #e5b84b;
    font-size: 22px;
    font-weight: 700;
}
QLabel#Subtitle {
    color: #b9ad95;
    font-size: 13px;
}
QLabel#KpiValue {
    color: #e5b84b;
    font-size: 24px;
    font-weight: 700;
}
QLineEdit, QComboBox, QDateEdit {
    background-color: #1d2129;
    border: 1px solid #5e4718;
    border-radius: 6px;
    padding: 7px 10px;
    color: #f8f2e4;
}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus {
    border: 1px solid #e5b84b;
}
QPushButton {
    background-color: #c8962e;
    color: #0d0f12;
    border: none;
    border-radius: 6px;
    padding: 8px 16px;
    font-weight: 700;
}
QPushButton:hover {
    background-color: #e5b84b;
}
QPushButton#Secondary {
    background-color: #222731;
    color: #e5b84b;
    border: 1px solid #8c6a24;
}
QPushButton#Secondary:hover {
    background-color: #2c3340;
}
QTableWidget {
    background-color: #14171d;
    alternate-background-color: #1a1e26;
    gridline-color: #362c18;
    border: 1px solid #5e4718;
    border-radius: 6px;
}
QHeaderView::section {
    background-color: #221d12;
    color: #e5b84b;
    padding: 7px;
    border: 1px solid #4a3916;
    font-weight: 700;
}
"""