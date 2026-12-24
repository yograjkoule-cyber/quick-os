"""Colors, sizes and fonts shared by every part of Quick OS."""

from PyQt6.QtGui import QColor, QFont

TASKBAR_HEIGHT = 52

ACCENT = QColor(76, 141, 255)
TEXT = QColor(240, 243, 250)
TEXT_DIM = QColor(170, 178, 196)
PANEL = QColor(20, 24, 40, 238)
PANEL_BORDER = QColor(255, 255, 255, 28)
TASKBAR_BG = QColor(14, 17, 30, 220)

FONT_FAMILY = "Segoe UI"


def font(pixel_size: int, bold: bool = False) -> QFont:
    f = QFont(FONT_FAMILY)
    f.setPixelSize(pixel_size)
    f.setBold(bold)
    return f


# Style used by flat buttons on dark panels (taskbar, start menu).
FLAT_BUTTON_CSS = """
QToolButton, QPushButton {
    background: transparent;
    color: #F0F3FA;
    border: none;
    border-radius: 8px;
    padding: 4px 10px;
    font-family: 'Segoe UI';
    font-size: 14px;
}
QToolButton:hover, QPushButton:hover { background: rgba(255, 255, 255, 0.12); }
QToolButton:pressed, QPushButton:pressed { background: rgba(255, 255, 255, 0.20); }
QToolButton:checked, QPushButton:checked { background: rgba(76, 141, 255, 0.35); }
"""
