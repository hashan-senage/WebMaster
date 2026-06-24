"""Modern light theme (QSS) for WebMaster.

A clean white desktop look: soft off-white window, white cards, an indigo/blue
accent matching the app icon, rounded corners, flat tabs with an accent
underline, and slim modern scrollbars.
"""

from __future__ import annotations

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

# --- palette ---------------------------------------------------------------

ACCENT = "#4F8DFD"
ACCENT_DARK = "#3B74E0"
ACCENT_SOFT = "#EAF1FE"
WINDOW_BG = "#F5F6F8"
CARD_BG = "#FFFFFF"
BORDER = "#E5E7EB"
BORDER_STRONG = "#D1D5DB"
TEXT = "#1F2937"
TEXT_MUTED = "#6B7280"
ROW_ALT = "#FAFBFC"

STYLESHEET = f"""
* {{
    font-family: "Segoe UI", "Inter", system-ui, sans-serif;
}}

QWidget {{
    background-color: {WINDOW_BG};
    color: {TEXT};
    font-size: 10pt;
}}

/* ---- Group boxes / cards ---- */
QGroupBox {{
    background-color: {CARD_BG};
    border: 1px solid {BORDER};
    border-radius: 10px;
    margin-top: 14px;
    padding: 12px;
    font-weight: 600;
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 12px;
    padding: 0 4px;
    color: {TEXT_MUTED};
}}

/* ---- Labels ---- */
QLabel {{
    background: transparent;
}}

/* ---- Inputs ---- */
QLineEdit, QSpinBox, QComboBox {{
    background-color: {CARD_BG};
    border: 1px solid {BORDER_STRONG};
    border-radius: 7px;
    padding: 7px 10px;
    selection-background-color: {ACCENT};
    selection-color: white;
}}
QLineEdit:focus, QSpinBox:focus, QComboBox:focus {{
    border: 1px solid {ACCENT};
}}
QComboBox::drop-down {{
    border: none;
    width: 22px;
}}
QComboBox QAbstractItemView {{
    background: {CARD_BG};
    border: 1px solid {BORDER};
    selection-background-color: {ACCENT_SOFT};
    selection-color: {TEXT};
    outline: none;
}}
QSpinBox::up-button, QSpinBox::down-button {{
    width: 18px;
    border-left: 1px solid {BORDER};
    background: {WINDOW_BG};
}}

/* ---- Buttons ---- */
QPushButton {{
    background-color: {CARD_BG};
    color: {TEXT};
    border: 1px solid {BORDER_STRONG};
    border-radius: 8px;
    padding: 8px 16px;
    font-weight: 600;
}}
QPushButton:hover {{
    background-color: #F3F4F6;
    border-color: {ACCENT};
}}
QPushButton:pressed {{
    background-color: #E9EBEE;
}}
QPushButton:disabled {{
    color: #B0B6BE;
    background-color: #F3F4F6;
    border-color: {BORDER};
}}
QPushButton#primaryButton {{
    background-color: {ACCENT};
    color: white;
    border: none;
}}
QPushButton#primaryButton:hover {{
    background-color: {ACCENT_DARK};
}}
QPushButton#primaryButton:disabled {{
    background-color: #A9C4F6;
    color: #EEF3FD;
}}

/* ---- Progress bar ---- */
QProgressBar {{
    background-color: {BORDER};
    border: none;
    border-radius: 7px;
    height: 14px;
    text-align: center;
    color: {TEXT_MUTED};
    font-size: 8pt;
}}
QProgressBar::chunk {{
    background-color: {ACCENT};
    border-radius: 7px;
}}

/* ---- Tabs ---- */
QTabWidget::pane {{
    background-color: {CARD_BG};
    border: 1px solid {BORDER};
    border-radius: 10px;
    top: -1px;
}}
QTabBar::tab {{
    background: transparent;
    border: none;
    padding: 9px 18px;
    margin-right: 2px;
    color: {TEXT_MUTED};
    font-weight: 600;
}}
QTabBar::tab:selected {{
    color: {ACCENT};
    border-bottom: 2px solid {ACCENT};
}}
QTabBar::tab:hover:!selected {{
    color: {TEXT};
}}

/* ---- Tables ---- */
QTableWidget, QTableView {{
    background-color: {CARD_BG};
    alternate-background-color: {ROW_ALT};
    border: 1px solid {BORDER};
    border-radius: 8px;
    gridline-color: #EEF0F2;
    selection-background-color: {ACCENT_SOFT};
    selection-color: {TEXT};
    outline: none;
}}
QTableWidget::item, QTableView::item {{
    padding: 4px 6px;
}}
QHeaderView::section {{
    background-color: #F3F4F6;
    color: {TEXT_MUTED};
    padding: 7px 8px;
    border: none;
    border-right: 1px solid {BORDER};
    border-bottom: 1px solid {BORDER};
    font-weight: 600;
}}
QTableCornerButton::section {{
    background-color: #F3F4F6;
    border: none;
}}

/* ---- Checkbox ---- */
QCheckBox {{
    spacing: 8px;
    background: transparent;
}}
QCheckBox::indicator {{
    width: 18px;
    height: 18px;
    border: 1px solid {BORDER_STRONG};
    border-radius: 5px;
    background: {CARD_BG};
}}
QCheckBox::indicator:checked {{
    background-color: {ACCENT};
    border-color: {ACCENT};
    image: none;
}}

/* ---- Status bar ---- */
QStatusBar {{
    background: transparent;
    color: {TEXT_MUTED};
}}
QStatusBar::item {{
    border: none;
}}

/* ---- Scrollbars ---- */
QScrollBar:vertical {{
    background: transparent;
    width: 11px;
    margin: 2px;
}}
QScrollBar::handle:vertical {{
    background: #C7CCD3;
    border-radius: 5px;
    min-height: 28px;
}}
QScrollBar::handle:vertical:hover {{
    background: #AEB4BD;
}}
QScrollBar:horizontal {{
    background: transparent;
    height: 11px;
    margin: 2px;
}}
QScrollBar::handle:horizontal {{
    background: #C7CCD3;
    border-radius: 5px;
    min-width: 28px;
}}
QScrollBar::handle:horizontal:hover {{
    background: #AEB4BD;
}}
QScrollBar::add-line, QScrollBar::sub-line {{
    height: 0; width: 0;
}}
QScrollBar::add-page, QScrollBar::sub-page {{
    background: transparent;
}}

QToolTip {{
    background-color: {TEXT};
    color: white;
    border: none;
    padding: 6px 8px;
    border-radius: 6px;
}}
"""


def apply_theme(app: QApplication) -> None:
    """Apply the light theme and a sensible default font to the app."""
    app.setStyle("Fusion")
    font = QFont("Segoe UI", 10)
    app.setFont(font)
    app.setStyleSheet(STYLESHEET)
