"""The main fullscreen Quick OS window that holds everything else."""

from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import QEasingCurve, QEvent, QPropertyAnimation, QRect, Qt
from PyQt6.QtGui import QKeySequence, QShortcut
from PyQt6.QtWidgets import QApplication, QGraphicsOpacityEffect, QWidget

from . import APP_NAME, storage
from .apps import APPS
from .boot import BootScreen
from .desktop import Desktop
from .window import QuickWindow

SHELL_CSS = """
QToolTip { color: #F0F3FA; background: #1B2033; border: 1px solid #3A4160; padding: 4px; }
QMenu { background: #1B2033; color: #E6E9F2; border: 1px solid #343B57; padding: 6px; }
QMenu::item { padding: 6px 24px 6px 12px; border-radius: 6px; }
QMenu::item:selected { background: rgba(76,141,255,0.35); }
QMenu::item:disabled { color: #6B7390; }
QMenu::separator { height: 1px; background: #343B57; margin: 4px 6px; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar:horizontal { background: transparent; height: 10px; margin: 2px; }
QScrollBar::handle:vertical { background: rgba(255,255,255,0.18); border-radius: 3px; min-height: 30px; }
QScrollBar::handle:horizontal { background: rgba(255,255,255,0.18); border-radius: 3px; min-width: 30px; }
QScrollBar::handle:hover { background: rgba(255,255,255,0.32); }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: none; }
"""


class QuickShell(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.setStyleSheet(SHELL_CSS)
        self._exiting = False
        self._anims = []
        self.settings = storage.load_settings()

        self.desktop = Desktop(self)
        if self.settings.get("wallpaper"):
            self.desktop.set_wallpaper_theme(self.settings["wallpaper"])
        self.wm = self.desktop.wm
        self.desktop.taskbar.exit_clicked.connect(self.return_to_windows)
        self.desktop.start_menu.exit_clicked.connect(self.return_to_windows)
        for app_id, cls in APPS.items():
            self.desktop.add_icon(cls.ICON, cls.TITLE, lambda a=app_id: self.open_app(a))
            self.desktop.start_menu.add_app(cls.ICON, cls.TITLE, lambda a=app_id: self.open_app(a))
        self.desktop.add_icon("exit", "Return to Windows", self.return_to_windows)

        self.boot = BootScreen(self)
        self.boot.finished.connect(self._end_boot)

        # Ctrl+Shift+Q (primary, laptop-safe), Ctrl+Alt+X, and F12 all exit Quick OS.
        for seq in ("Ctrl+Shift+Q", "Ctrl+Alt+X", "F12"):
            exit_key = QShortcut(QKeySequence(seq), self)
            exit_key.setContext(Qt.ShortcutContext.ApplicationShortcut)
            exit_key.activated.connect(lambda: self.return_to_windows(instant=True))

        QApplication.instance().installEventFilter(self)

    # ---- apps ----------------------------------------------------------------
    def open_app(self, app_id, state=None):
        cls = APPS.get(app_id)
        if cls is None:
            return None
        self.desktop.start_menu.hide()
        return self.wm.open(cls(self, state))

    def open_file(self, path: Path):
        """Open a text file in Notepad (or bring its window to the front)."""
        path = Path(path).resolve()
        for win in self.wm.windows:
            p = getattr(win.content, "path", None)
            if p is not None and Path(p).resolve() == path:
                self.wm.activate(win)
                return win
        return self.open_app("notepad", {"path": str(path)})

    def file_renamed(self, old: Path, new: Path):
        """Keep open Notepad windows pointing at a file after it was renamed."""
        old = Path(old).resolve()
        for win in self.wm.windows:
            p = getattr(win.content, "path", None)
            if p is None:
                continue
            p = Path(p).resolve()
            if p == old or old in p.parents:
                win.content.path = Path(new) / p.relative_to(old) if p != old else Path(new)
                win.content.title_changed.emit(win.content.window_title())

    # ---- start-up ----------------------------------------------------------
    def showEvent(self, event):
        super().showEvent(event)
        if self.boot is not None and not self.boot.property("started"):
            self.boot.setProperty("started", True)
            self.boot.raise_()
            self.boot.setFocus()
            self.boot.start()

    def _end_boot(self):
        if self.boot is None or self.boot.graphicsEffect() is not None:
            return
        self._restore_session()
        self.boot.raise_()
        effect = QGraphicsOpacityEffect(self.boot)
        self.boot.setGraphicsEffect(effect)
        fade = QPropertyAnimation(effect, b"opacity", self)
        fade.setDuration(450)
        fade.setStartValue(1.0)
        fade.setEndValue(0.0)
        fade.setEasingCurve(QEasingCurve.Type.OutCubic)
        fade.finished.connect(self._remove_boot)
        self._anims.append(fade)
        fade.start()

    def _remove_boot(self):
        if self.boot is not None:
            self.boot.deleteLater()
            self.boot = None
        if self.wm.active is not None:
            self.wm.active.content.setFocus()
        else:
            self.desktop.setFocus()

    def _restore_session(self):
        """Re-open the windows that were open last time."""
        for item in self.settings.get("session", []):
            try:
                win = self.open_app(item.get("app"), item.get("state"))
                if win is None:
                    continue
                geo = item.get("geometry")
                if geo and len(geo) == 4:
                    win.setGeometry(QRect(*geo))
                    win.move_clamped(win.pos())
                if item.get("maximized"):
                    win.toggle_maximize()
                if item.get("minimized"):
                    self.wm.minimize(win)
            except Exception:
                continue

    def resizeEvent(self, event):
        self.desktop.setGeometry(self.rect())
        if self.boot is not None:
            self.boot.setGeometry(self.rect())

    # ---- closing -----------------------------------------------------------
    def save_state(self):
        session = []
        for win in self.wm.windows:
            try:
                g = win.normal_geometry()
                session.append({
                    "app": win.content.APP_ID,
                    "state": win.content.session_state(),
                    "geometry": [g.x(), g.y(), g.width(), g.height()],
                    "maximized": win.maximized,
                    "minimized": not win.isVisible(),
                })
            except Exception:
                continue
        self.settings["session"] = session
        self.settings["last_closed"] = datetime.now().isoformat(timespec="seconds")
        storage.save_settings(self.settings)

    def return_to_windows(self, instant=False):
        if self._exiting:
            return
        self._exiting = True
        self.save_state()
        if instant:
            QApplication.instance().quit()
            return
        fade = QPropertyAnimation(self, b"windowOpacity", self)
        fade.setDuration(220)
        fade.setStartValue(1.0)
        fade.setEndValue(0.0)
        fade.finished.connect(QApplication.instance().quit)
        self._anims.append(fade)
        fade.start()

    def closeEvent(self, event):  # e.g. Alt+F4
        if not self._exiting:
            self._exiting = True
            self.save_state()
        event.accept()
        QApplication.instance().quit()

    # ---- clicks: bring windows to the front, close the start menu ------------
    def eventFilter(self, obj, event):
        etype = event.type()
        if etype == QEvent.Type.MouseButtonPress and isinstance(obj, QWidget):
            w = obj
            while w is not None and not isinstance(w, QuickWindow):
                w = w.parentWidget()
            if w is not None:
                self.wm.activate(w)
            menu = self.desktop.start_menu
            if menu.isVisible():
                pos = event.globalPosition().toPoint()
                button = self.desktop.taskbar.quick_button
                in_menu = menu.rect().contains(menu.mapFromGlobal(pos))
                in_button = button.rect().contains(button.mapFromGlobal(pos))
                if not in_menu and not in_button:
                    menu.hide()
        elif etype == QEvent.Type.KeyPress and event.key() == Qt.Key.Key_Escape:
            if self.desktop.start_menu.isVisible():
                self.desktop.start_menu.hide()
                return True
        return super().eventFilter(obj, event)
