from __future__ import annotations


APP_STYLE = """
QWidget {
    background: #f3f6fb;
    color: #172033;
    font-size: 14px;
}
QScrollArea {
    border: 0;
    background: #f3f6fb;
}
QLabel#titleLabel {
    font-size: 26px;
    font-weight: 700;
    color: #102033;
}
QLabel#dialogTitle {
    font-size: 22px;
    font-weight: 700;
    color: #102033;
}
QLabel#subtitleLabel,
QLabel#sectionHint,
QLabel#mutedLabel {
    color: #647089;
    font-size: 13px;
}
QLabel#fieldLabel {
    color: #27364f;
    font-size: 14px;
    font-weight: 700;
}
QGroupBox {
    background: #ffffff;
    border: 1px solid #dfe5ef;
    border-radius: 8px;
    margin-top: 14px;
    padding: 18px 16px 16px 16px;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: #33415c;
    font-weight: 700;
}
QLineEdit,
QPlainTextEdit {
    background: #ffffff;
    border: 1px solid #cfd7e6;
    border-radius: 8px;
    padding: 10px 12px;
    selection-background-color: #2f6fed;
}
QLineEdit:focus,
QPlainTextEdit:focus {
    border: 1px solid #2f6fed;
}
QPushButton {
    border-radius: 8px;
    padding: 9px 18px;
    font-weight: 600;
}
QPushButton#primaryButton {
    color: #ffffff;
    background: #2563eb;
    border: 1px solid #1d4ed8;
}
QPushButton#primaryButton:hover {
    background: #1d4ed8;
}
QPushButton#secondaryButton {
    color: #33415c;
    background: #ffffff;
    border: 1px solid #cfd7e6;
}
QPushButton#secondaryButton:hover {
    background: #eef2f8;
}
QPushButton#ghostButton {
    color: #33415c;
    background: transparent;
    border: 1px solid #d5deec;
}
QFrame#formPanel,
QFrame#progressPanel {
    background: #ffffff;
    border: 1px solid #dde5f0;
    border-radius: 14px;
}
"""
