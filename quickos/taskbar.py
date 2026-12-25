"""Taskbar (bottom bar) and the Quick start menu."""

from PyQt6.QtCore import QDateTime, QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QIcon, QPainter
from PyQt6.QtWidgets import (QFrame, QGraphicsDropShadowEffect, QHBoxLayout, QLabel,
                             QLineEdit, QPushButton, QScrollArea, QToolButton, QVBoxLayout, QWidget)

from . import theme
from .icons import icon_pixmap


class Clock(QLabel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet("color: #F0F3FA; font-family: 'Segoe UI'; padding: 0 6px;")
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(1000)
        self._tick()

    def _tick(self):
        now = QDateTime.currentDateTime()
        self.setText(
            f"<div style='font-size:14px; font-weight:600'>{now.toString('h:mm:ss AP')}</div>"
            f"<div style='font-size:11px; color:#AAB2C4'>{now.toString('ddd, d MMM yyyy')}</div>")


class Taskbar(QWidget):
    quick_clicked = pyqtSignal()
    exit_clicked = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(theme.FLAT_BUTTON_CSS)

        row = QHBoxLayout(self)
        row.setContentsMargins(8, 6, 10, 6)
        row.setSpacing(6)

        self.quick_button = QToolButton(self)
        self.quick_button.setText("Quick")
        self.quick_button.setIcon(QIcon(icon_pixmap("quick", 28)))
        self.quick_button.setIconSize(QSize(28, 28))
        self.quick_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.quick_button.setStyleSheet("QToolButton { font-weight: 700; font-size: 15px; }")
        self.quick_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.quick_button.setToolTip("Open the Quick menu")
        self.quick_button.clicked.connect(self.quick_clicked)
        row.addWidget(self.quick_button)

        divider = QFrame(self)
        divider.setFixedSize(1, 26)
        divider.setStyleSheet("background: rgba(255,255,255,0.15);")
        row.addWidget(divider)

        # Buttons for open windows are added here (Stage 2).
        self.window_buttons = QHBoxLayout()
        self.window_buttons.setSpacing(4)
        row.addLayout(self.window_buttons)
        row.addStretch(1)

        self.clock = Clock(self)
        row.addWidget(self.clock)

        self.exit_button = QToolButton(self)
        self.exit_button.setIcon(QIcon(icon_pixmap("exit", 26)))
        self.exit_button.setIconSize(QSize(26, 26))
        self.exit_button.setToolTip("Return to Windows (Ctrl+Shift+Q)")
        self.exit_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.exit_button.clicked.connect(self.exit_clicked)
        row.addWidget(self.exit_button)

    def paintEvent(self, event):
        p = QPainter(self)
        p.fillRect(self.rect(), theme.TASKBAR_BG)
        p.fillRect(0, 0, self.width(), 1, theme.PANEL_BORDER)


class StartMenu(QFrame):
    """The menu that pops up when you click the "Quick" button."""

    exit_clicked = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(330)
        self.setStyleSheet(theme.FLAT_BUTTON_CSS + """
            QPushButton { text-align: left; padding: 8px 12px; font-size: 14px; }
            QLabel { color: #F0F3FA; font-family: 'Segoe UI'; background: transparent; }
        """)
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(40)
        shadow.setOffset(0, 8)
        shadow.setColor(Qt.GlobalColor.black)
        self.setGraphicsEffect(shadow)

        col = QVBoxLayout(self)
        col.setContentsMargins(14, 16, 14, 12)
        col.setSpacing(4)

        header = QHBoxLayout()
        logo = QLabel(self)
        logo.setPixmap(icon_pixmap("quick", 44))
        header.addWidget(logo)
        title = QLabel("<div style='font-size:20px; font-weight:700'>Quick OS</div>"
                       "<div style='font-size:12px; color:#AAB2C4'>Welcome back!</div>", self)
        header.addWidget(title, 1)
        col.addLayout(header)
        col.addSpacing(10)

        self._apps_label = QLabel("APPS", self)
        self._apps_label.setStyleSheet("color:#AAB2C4; font-size:11px; font-weight:700;"
                                       " letter-spacing:1px; padding-left:4px;")
        col.addWidget(self._apps_label)

        self.search = QLineEdit(self)
        self.search.setPlaceholderText("Search apps...")
        self.search.setStyleSheet(
            "QLineEdit { background: #11141F; color: #F0F3FA; border: 1px solid #353C58;"
            " border-radius: 8px; padding: 6px 10px; font-size: 13px; margin-bottom: 4px; }"
            "QLineEdit:focus { border-color: #4C8DFF; }"
        )
        self.search.textChanged.connect(self._filter_apps)
        col.addWidget(self.search)

        self._app_buttons = []
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setMaximumHeight(340)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        apps_holder = QWidget(scroll)
        apps_holder.setStyleSheet("background: transparent;")
        self._apps = QVBoxLayout(apps_holder)
        self._apps.setContentsMargins(0, 0, 0, 0)
        self._apps.setSpacing(2)
        scroll.setWidget(apps_holder)
        col.addWidget(scroll)
        self._placeholder = QLabel("More apps are on the way!", apps_holder)
        self._placeholder.setStyleSheet("color:#AAB2C4; font-size:13px; padding:8px 4px;")
        self._apps.addWidget(self._placeholder)

        col.addSpacing(10)
        line = QFrame(self)
        line.setFixedHeight(1)
        line.setStyleSheet("background: rgba(255,255,255,0.12);")
        col.addWidget(line)

        exit_btn = self._make_item("exit", "Return to Windows")
        exit_btn.setToolTip("Close Quick OS (Ctrl+Shift+Q)")
        exit_btn.clicked.connect(self._on_exit)
        col.addWidget(exit_btn)
        self.adjustSize()

    def _make_item(self, kind, label):
        btn = QPushButton(label, self)
        btn.setIcon(QIcon(icon_pixmap(kind, 30)))
        btn.setIconSize(QSize(30, 30))
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        return btn

    def add_app(self, kind, label, callback):
        self._placeholder.hide()
        btn = self._make_item(kind, label)
        btn.clicked.connect(lambda: (self.hide(), callback()))
        self._apps.addWidget(btn)
        self._app_buttons.append((label.lower(), btn))
        self.adjustSize()

    def _filter_apps(self, text: str):
        q = text.strip().lower()
        for label, btn in self._app_buttons:
            btn.setVisible(q in label)

    def _on_exit(self):
        self.hide()
        self.exit_clicked.emit()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(theme.PANEL_BORDER)
        p.setBrush(theme.PANEL)
        p.drawRoundedRect(self.rect().adjusted(0, 0, -1, -1), 14, 14)
