"""Settings: switch wallpaper themes and view Quick OS shortcuts & folders."""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QGridLayout, QLabel, QPushButton, QVBoxLayout

from .. import APP_VERSION, storage
from ..desktop import WALLPAPERS
from .common import AppBase


class SettingsApp(AppBase):
    APP_ID = "settings"
    TITLE = "Settings"
    ICON = "settings"
    SIZE = (560, 420)

    def __init__(self, shell, state=None):
        super().__init__(shell, state)
        col = QVBoxLayout(self)
        col.setContentsMargins(16, 14, 16, 14)
        col.setSpacing(12)

        hdr = QLabel(f"Quick OS v{APP_VERSION} Settings", self)
        hdr.setStyleSheet("font-size: 20px; font-weight: 700; color: #F0F3FA;")
        col.addWidget(hdr)

        wp_title = QLabel("Desktop Wallpaper Theme", self)
        wp_title.setStyleSheet("font-size: 14px; font-weight: 600; color: #AAB2C4;")
        col.addWidget(wp_title)

        grid = QGridLayout()
        grid.setSpacing(8)
        self.theme_buttons = {}
        for i, name in enumerate(WALLPAPERS.keys()):
            btn = QPushButton(name, self)
            btn.setCheckable(True)
            btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setMinimumHeight(44)
            btn.clicked.connect(lambda _=False, n=name: self.apply_theme(n))
            grid.addWidget(btn, i // 2, i % 2)
            self.theme_buttons[name] = btn
        col.addLayout(grid)

        info = QLabel(
            "<b>Keyboard Shortcuts</b><br>"
            "• <b>Ctrl + Shift + Q</b> — Return to Windows immediately (laptop-safe)<br>"
            "• <b>Ctrl + Alt + X</b> / <b>F12</b> — Backup exit shortcuts<br>"
            "• <b>Esc</b> — Close Start Menu<br><br>"
            f"<b>Portable Data Folder:</b> {storage.data_dir()}<br>"
            f"<b>Portable Apps Folder:</b> {storage.apps_dir()}",
            self,
        )
        info.setWordWrap(True)
        info.setStyleSheet(
            "background: #11141F; border: 1px solid #2A3047; border-radius: 8px;"
            " padding: 12px; font-size: 13px; color: #E6E9F2;"
        )
        col.addWidget(info)
        col.addStretch(1)

        self._sync_buttons()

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
                "QPushButton { background: #3B6FE0; border-color: #4C8DFF; color: white; font-weight: 700; }"
                if active
                else ""
            )
