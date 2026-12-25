"""Settings: 25 wallpapers + 6 animated live wallpapers, shortcuts & portable paths."""

from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (QGridLayout, QLabel, QScrollArea, QTabWidget, QToolButton,
                             QVBoxLayout, QWidget)

from .. import APP_VERSION, storage, wallpapers
from .common import AppBase


class SettingsApp(AppBase):
    APP_ID = "settings"
    TITLE = "Settings"
    ICON = "settings"
    SIZE = (780, 560)

    def __init__(self, shell, state=None):
        super().__init__(shell, state)
        self.theme_buttons = {}

        col = QVBoxLayout(self)
        col.setContentsMargins(0, 4, 0, 0)
        col.setSpacing(6)

        tabs = QTabWidget(self)
        tabs.setStyleSheet("""
            QTabWidget::pane { border: 1px solid #2A3047; border-radius: 8px; background: #141826; }
            QTabBar::tab { background: #1F2538; color: #AAB2C4; padding: 8px 16px;
                           border-top-left-radius: 8px; border-top-right-radius: 8px; margin-right: 4px; }
            QTabBar::tab:selected { background: #2D3654; color: #F0F3FA; font-weight: 700; }
        """)
        tabs.addTab(self._build_gallery(wallpapers.LIVE_WALLPAPERS), f"Live Wallpapers ({len(wallpapers.LIVE_WALLPAPERS)})")
        tabs.addTab(self._build_gallery(list(wallpapers.STATIC_WALLPAPERS.keys())), f"Wallpapers ({len(wallpapers.STATIC_WALLPAPERS)})")
        tabs.addTab(self._build_about_tab(), "Shortcuts & Info")
        col.addWidget(tabs, 1)
        self._sync_buttons()

    def _build_gallery(self, names):
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        inner = QWidget(scroll)
        inner.setStyleSheet("background: transparent;")
        grid = QGridLayout(inner)
        grid.setContentsMargins(12, 12, 12, 12)
        grid.setSpacing(10)

        for i, name in enumerate(names):
            btn = QToolButton(inner)
            btn.setText(name.replace("Live: ", ""))
            btn.setIcon(QIcon(wallpapers.preview_pixmap(name, 160, 90)))
            btn.setIconSize(QSize(160, 90))
            btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            btn.setCheckable(True)
            btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setFixedSize(176, 124)
            btn.clicked.connect(lambda _=False, n=name: self.apply_theme(n))
            grid.addWidget(btn, i // 4, i % 4)
            self.theme_buttons[name] = btn

        grid.setRowStretch((len(names) // 4) + 1, 1)
        scroll.setWidget(inner)
        return scroll

    def _build_about_tab(self):
        w = QWidget(self)
        col = QVBoxLayout(w)
        col.setContentsMargins(16, 16, 16, 16)
        col.setSpacing(12)
        hdr = QLabel(f"Quick OS v{APP_VERSION}", w)
        hdr.setStyleSheet("font-size: 20px; font-weight: 700; color: #F0F3FA;")
        col.addWidget(hdr)
        info = QLabel(
            "<b>Keyboard Shortcuts</b><br>"
            "• <b>Ctrl + Shift + Q</b> — Return to Windows immediately (laptop-safe)<br>"
            "• <b>Ctrl + Alt + X</b> / <b>F12</b> — Backup exit shortcuts<br>"
            "• <b>Esc</b> — Close Start Menu<br><br>"
            f"<b>Wallpapers Installed:</b> {len(wallpapers.STATIC_WALLPAPERS)} static + "
            f"{len(wallpapers.LIVE_WALLPAPERS)} animated live wallpapers<br>"
            f"<b>Portable Data Folder:</b> {storage.data_dir()}<br>"
            f"<b>Portable Apps Folder:</b> {storage.apps_dir()}",
            w,
        )
        info.setWordWrap(True)
        info.setStyleSheet(
            "background: #11141F; border: 1px solid #2A3047; border-radius: 8px;"
            " padding: 14px; font-size: 13px; color: #E6E9F2;"
        )
        col.addWidget(info)
        col.addStretch(1)
        return w

    def apply_theme(self, name: str):
        self.shell.desktop.set_wallpaper_theme(name)
        self.shell.settings["wallpaper"] = name
        storage.save_settings(self.shell.settings)
        self._sync_buttons()

    def _sync_buttons(self):
        current = self.shell.desktop._theme_name
        for name, btn in self.theme_buttons.items():
            active = name == current
            btn.setChecked(active)
            btn.setStyleSheet(
                "QToolButton { background: rgba(76,141,255,0.28); border: 2px solid #4C8DFF;"
                " border-radius: 10px; color: white; font-weight: 700; padding: 4px; }"
                if active
                else
                "QToolButton { background: #1B2134; border: 1px solid #2D3550;"
                " border-radius: 10px; color: #D5DBE8; padding: 4px; }"
                "QToolButton:hover { border-color: #64748B; background: #232A42; }"
            )
