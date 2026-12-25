"""Embedded external apps inside Quick OS windows (Agent Talk, Portable Agent, Brave).

On Windows, each app's real native window is captured and hosted directly INSIDE
its Quick OS window via Win32 SetParent + MoveWindow, so it opens, moves, resizes,
minimizes, and closes right inside Quick OS instead of popping out to Windows.
"""

import ctypes
import os
import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import (QFileDialog, QHBoxLayout, QLabel, QLineEdit, QPushButton,
                             QStackedWidget, QVBoxLayout, QWidget)

from .. import storage
from ..icons import icon_pixmap
from .common import AppBase

# ---- Win32 window embedding helpers ----------------------------------------
if sys.platform == "win32":
    _user32 = ctypes.windll.user32
    _GWL_STYLE = -16
    _WS_CHILD = 0x40000000
    _WS_VISIBLE = 0x10000000
    _WS_POPUP = 0x80000000
    _WS_CAPTION = 0x00C00000
    _WS_THICKFRAME = 0x00040000
    _WS_MINIMIZEBOX = 0x00020000
    _WS_MAXIMIZEBOX = 0x00010000
    _WS_SYSMENU = 0x00080000
    _WM_CLOSE = 0x0010
    _SWP_NOZORDER = 0x0004
    _SWP_FRAMECHANGED = 0x0020
    _SWP_SHOWWINDOW = 0x0040

    def _visible_top_windows() -> set[int]:
        found = set()
        cb_type = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

        def _cb(hwnd, _lp):
            if _user32.IsWindowVisible(hwnd) and _user32.GetParent(hwnd) == 0:
                if _user32.GetWindowTextLengthW(hwnd) > 0:
                    found.add(int(hwnd))
            return True

        _user32.EnumWindows(cb_type(_cb), 0)
        return found

    def _hwnd_pid(hwnd: int) -> int:
        pid = ctypes.c_ulong(0)
        _user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        return int(pid.value)

    def _hwnd_title(hwnd: int) -> str:
        n = _user32.GetWindowTextLengthW(hwnd)
        if n <= 0:
            return ""
        buf = ctypes.create_unicode_buffer(n + 1)
        _user32.GetWindowTextW(hwnd, buf, n + 1)
        return buf.value

    def _embed_hwnd(child_hwnd: int, parent_hwnd: int, w: int, h: int) -> bool:
        if not _user32.IsWindow(child_hwnd):
            return False
        style = _user32.GetWindowLongW(child_hwnd, _GWL_STYLE)
        strip = _WS_CAPTION | _WS_THICKFRAME | _WS_MINIMIZEBOX | _WS_MAXIMIZEBOX | _WS_SYSMENU | _WS_POPUP
        new_style = (style & ~strip) | _WS_CHILD | _WS_VISIBLE
        _user32.SetWindowLongW(child_hwnd, _GWL_STYLE, new_style)
        _user32.SetParent(child_hwnd, parent_hwnd)
        _user32.SetWindowPos(
            child_hwnd, 0, 0, 0, max(10, w), max(10, h),
            _SWP_NOZORDER | _SWP_FRAMECHANGED | _SWP_SHOWWINDOW,
        )
        return True

    def _resize_hwnd(child_hwnd: int, w: int, h: int):
        if child_hwnd and _user32.IsWindow(child_hwnd):
            _user32.MoveWindow(child_hwnd, 0, 0, max(10, w), max(10, h), True)

    def _undock_hwnd(child_hwnd: int):
        if not child_hwnd or not _user32.IsWindow(child_hwnd):
            return
        _user32.SetParent(child_hwnd, 0)
        style = _user32.GetWindowLongW(child_hwnd, _GWL_STYLE)
        restore = _WS_CAPTION | _WS_THICKFRAME | _WS_MINIMIZEBOX | _WS_MAXIMIZEBOX | _WS_SYSMENU | _WS_VISIBLE
        _user32.SetWindowLongW(child_hwnd, _GWL_STYLE, (style & ~_WS_CHILD) | restore)
        _user32.SetWindowPos(
            child_hwnd, 0, 120, 80, 1020, 680,
            _SWP_NOZORDER | _SWP_FRAMECHANGED | _SWP_SHOWWINDOW,
        )

    def _close_hwnd(child_hwnd: int):
        if child_hwnd and _user32.IsWindow(child_hwnd):
            _user32.PostMessageW(child_hwnd, _WM_CLOSE, 0, 0)
else:
    def _visible_top_windows(): return set()
    def _hwnd_pid(_h): return 0
    def _hwnd_title(_h): return ""
    def _embed_hwnd(_c, _p, _w, _h): return False
    def _resize_hwnd(_c, _w, _h): pass
    def _undock_hwnd(_c): pass
    def _close_hwnd(_c): pass


class _EmbedCanvas(QWidget):
    """Native Win32 container that holds an embedded external app window."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.embedded_hwnd = 0
        self.setAttribute(Qt.WidgetAttribute.WA_NativeWindow, True)
        self.setStyleSheet("background: #0B0F1A; border-radius: 6px;")

    def host_hwnd(self) -> int:
        return int(self.winId())

    def attach(self, hwnd: int) -> bool:
        if _embed_hwnd(hwnd, self.host_hwnd(), self.width(), self.height()):
            self.embedded_hwnd = hwnd
            return True
        return False

    def detach(self):
        if self.embedded_hwnd:
            _undock_hwnd(self.embedded_hwnd)
            self.embedded_hwnd = 0

    def close_child(self):
        if self.embedded_hwnd:
            _close_hwnd(self.embedded_hwnd)
            self.embedded_hwnd = 0

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.embedded_hwnd:
            _resize_hwnd(self.embedded_hwnd, self.width(), self.height())


class ExternalApp(AppBase):
    SIZE = (980, 640)
    DESCRIPTION = ""
    CANDIDATES = ()
    TITLE_HINTS = ()     # optional substrings to prioritize when matching new windows
    AUTO_LAUNCH = True

    def __init__(self, shell, state=None):
        super().__init__(shell, state)
        self._proc = None
        self._before_hwnds = set()
        self._search_ticks = 0
        self.exe_path = self._find_executable()

        col = QVBoxLayout(self)
        col.setContentsMargins(0, 2, 0, 0)
        col.setSpacing(6)

        # Compact toolbar across the top of the Quick OS window
        self.toolbar = QHBoxLayout()
        self.toolbar.setSpacing(6)
        self.status_badge = QLabel(self)
        self.status_badge.setStyleSheet("color: #AAB2C4; font-size: 12px; padding-left: 4px;")
        self.launch_btn = QPushButton("Launch Inside Quick OS", self)
        self.launch_btn.setStyleSheet("QPushButton { background: #3B6FE0; border-color: #4C8DFF; }")
        self.popout_btn = QPushButton("Pop Out", self)
        self.popout_btn.setEnabled(False)
        self.stop_btn = QPushButton("Stop", self)
        self.stop_btn.setEnabled(False)
        self.locate_btn = QPushButton("Locate .exe...", self)
        for b in (self.launch_btn, self.popout_btn, self.stop_btn, self.locate_btn):
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
        self.toolbar.addWidget(self.status_badge, 1)
        self.toolbar.addWidget(self.launch_btn)
        self.toolbar.addWidget(self.popout_btn)
        self.toolbar.addWidget(self.stop_btn)
        self.toolbar.addWidget(self.locate_btn)
        col.addLayout(self.toolbar)

        # Stacked body: page 0 = launcher card, page 1 = embedded native app canvas
        self.stack = QStackedWidget(self)
        col.addWidget(self.stack, 1)

        card = QWidget(self)
        card_col = QVBoxLayout(card)
        card_col.setContentsMargins(24, 24, 24, 24)
        card_col.setSpacing(12)
        card_col.addStretch(1)
        logo = QLabel(card)
        logo.setPixmap(icon_pixmap(self.ICON, 72))
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title = QLabel(self.TITLE, card)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 24px; font-weight: 700; color: #F0F3FA;")
        desc = QLabel(self.DESCRIPTION, card)
        desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        desc.setWordWrap(True)
        desc.setStyleSheet("font-size: 14px; color: #AAB2C4;")
        self.card_status = QLabel(card)
        self.card_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.card_status.setWordWrap(True)
        self.card_status.setStyleSheet(
            "background: #11141F; border: 1px solid #2A3047; border-radius: 10px;"
            " padding: 12px 16px; font-size: 13px; color: #E6E9F2;"
        )
        card_col.addWidget(logo)
        card_col.addWidget(title)
        card_col.addWidget(desc)
        card_col.addWidget(self.card_status)
        card_col.addStretch(1)
        self.stack.addWidget(card)

        self.canvas = _EmbedCanvas(self)
        self.stack.addWidget(self.canvas)

        self.launch_btn.clicked.connect(self.launch)
        self.popout_btn.clicked.connect(self.pop_out)
        self.stop_btn.clicked.connect(self.stop_app)
        self.locate_btn.clicked.connect(self.locate)

        self._find_timer = QTimer(self)
        self._find_timer.setInterval(200)
        self._find_timer.timeout.connect(self._try_capture_window)

        self._poll = QTimer(self)
        self._poll.setInterval(1000)
        self._poll.timeout.connect(self._check_running)

        self._refresh_ui()

        # Auto-launch embedded inside Quick OS (skip during automated offscreen tests)
        if (self.AUTO_LAUNCH and self.exe_path is not None
                and os.environ.get("QT_QPA_PLATFORM") != "offscreen"):
            QTimer.singleShot(150, self.launch)

    # ---- finding the executable --------------------------------------------
    def _find_executable(self):
        saved = self.shell.settings.get("external_apps", {}).get(self.APP_ID)
        if saved:
            p = storage.from_rel(saved)
            if p.is_file():
                return p
        apps_folder = storage.apps_dir()
        parent_folder = storage.app_dir().parent
        grandparent = parent_folder.parent
        search_roots = [apps_folder, storage.app_dir(), parent_folder, grandparent]
        for rel in self.CANDIDATES:
            p_abs = Path(os.path.expandvars(rel))
            if p_abs.is_absolute():
                if p_abs.is_file():
                    return p_abs.resolve()
                continue
            for root in search_roots:
                candidate = root / rel
                if candidate.is_file():
                    return candidate.resolve()
        return None

    def _save_path(self, path: Path):
        ext = self.shell.settings.setdefault("external_apps", {})
        ext[self.APP_ID] = storage.to_rel(path)
        storage.save_settings(self.shell.settings)

    def _build_command(self) -> list[str]:
        if self.exe_path.suffix.lower() == ".py":
            return [sys.executable, str(self.exe_path)]
        return [str(self.exe_path)]

    # ---- UI state ----------------------------------------------------------
    def _is_running(self) -> bool:
        if self.canvas.embedded_hwnd and sys.platform == "win32":
            if ctypes.windll.user32.IsWindow(self.canvas.embedded_hwnd):
                return True
        return self._proc is not None and self._proc.poll() is None

    def _refresh_ui(self, note: str = ""):
        running = self._is_running()
        embedded = bool(self.canvas.embedded_hwnd)
        self.stop_btn.setEnabled(running)
        self.popout_btn.setEnabled(embedded)
        if self.exe_path is not None and self.exe_path.is_file():
            self.launch_btn.setEnabled(True)
            if embedded:
                self.status_badge.setText(f"● Running inside Quick OS  ·  {self.exe_path.name}")
                self.status_badge.setStyleSheet("color: #34D399; font-size: 12px; font-weight: 600;")
                self.stack.setCurrentWidget(self.canvas)
            elif running:
                self.status_badge.setText(f"● Starting {self.exe_path.name} inside Quick OS...")
                self.status_badge.setStyleSheet("color: #60A5FA; font-size: 12px;")
                self.card_status.setText(note or f"Starting {self.TITLE} and embedding into Quick OS...")
            else:
                self.status_badge.setText(f"Ready  ·  {self.exe_path.name}")
                self.status_badge.setStyleSheet("color: #AAB2C4; font-size: 12px;")
                self.stack.setCurrentIndex(0)
                self.card_status.setText(
                    note or f"File: {self.exe_path}\nClick \"Launch Inside Quick OS\" to start."
                )
        else:
            self.launch_btn.setEnabled(False)
            self.stack.setCurrentIndex(0)
            self.status_badge.setText("Not located yet")
            self.card_status.setText(
                note or f"{self.TITLE} was not found automatically.\n"
                "Click \"Locate .exe...\" or copy it into QuickOS_Apps/."
            )

    # ---- launching & embedding ---------------------------------------------
    def launch(self):
        if self.exe_path is None or not self.exe_path.is_file():
            self._refresh_ui("Please click Locate .exe... first.")
            return
        if self._is_running() and self.canvas.embedded_hwnd:
            self.stack.setCurrentWidget(self.canvas)
            return
        self._before_hwnds = _visible_top_windows()
        self._search_ticks = 0
        try:
            self._proc = subprocess.Popen(self._build_command(), cwd=str(self.exe_path.parent))
            self._find_timer.start()
            self._poll.start()
            self._refresh_ui(f"Launching {self.TITLE} inside Quick OS...")
        except OSError as exc:
            self._refresh_ui(f"Couldn't start {self.TITLE}: {exc}")

    def _try_capture_window(self):
        self._search_ticks += 1
        if self._search_ticks > 75:  # 15 seconds max wait
            self._find_timer.stop()
            self._refresh_ui(f"{self.TITLE} opened in its own window.")
            return
        now = _visible_top_windows()
        new_hwnds = list(now - self._before_hwnds)
        if not new_hwnds:
            return

        # Filter out Quick OS's own process windows
        my_pid = os.getpid()
        candidates = [h for h in new_hwnds if _hwnd_pid(h) != my_pid]
        if not candidates:
            return

        # Prefer windows matching our process PID or title hints
        target = None
        if self._proc is not None:
            for h in candidates:
                if _hwnd_pid(h) == self._proc.pid:
                    target = h
                    break
        if target is None and self.TITLE_HINTS:
            for h in candidates:
                t = _hwnd_title(h).lower()
                if any(hint in t for hint in self.TITLE_HINTS):
                    target = h
                    break
        if target is None:
            target = candidates[0]

        self.stack.setCurrentWidget(self.canvas)
        if self.canvas.attach(target):
            self._find_timer.stop()
            self._refresh_ui()

    def pop_out(self):
        self.canvas.detach()
        self.stack.setCurrentIndex(0)
        self._refresh_ui(f"{self.TITLE} popped out to its own Windows window.")

    def stop_app(self):
        self._find_timer.stop()
        self.canvas.close_child()
        if self._proc is not None and self._proc.poll() is None:
            try:
                self._proc.terminate()
            except OSError:
                pass
        self._proc = None
        self._poll.stop()
        self.stack.setCurrentIndex(0)
        self._refresh_ui("Stopped.")

    def _check_running(self):
        if not self._is_running():
            self._find_timer.stop()
            self.canvas.embedded_hwnd = 0
            self._proc = None
            self._poll.stop()
            self.stack.setCurrentIndex(0)
            self._refresh_ui()

    def locate(self):
        start_dir = str(self.exe_path.parent if self.exe_path else storage.apps_dir())
        chosen, _ = QFileDialog.getOpenFileName(
            self,
            f"Select {self.TITLE} executable",
            start_dir,
            "Programs (*.exe *.bat *.py);;All Files (*.*)",
        )
        if chosen:
            self.exe_path = Path(chosen).resolve()
            self._save_path(self.exe_path)
            self._refresh_ui("Path saved!")

    def on_close(self):
        self.stop_app()


class AgentTalkApp(ExternalApp):
    APP_ID = "agent_talk"
    TITLE = "Agent Talk"
    ICON = "agent_talk"
    SIZE = (1020, 680)
    DESCRIPTION = "Private biometric-locked encrypted chat app — runs right inside Quick OS."
    TITLE_HINTS = ("agent talk", "agenttalk", "clock")
    CANDIDATES = (
        "AgentTalk.exe",
        "AgentTalk_v2.1_Portable.exe",
        "agent talk/dist/AgentTalk.exe",
        "agent talk/dist/AgentTalk_v2.1_Portable.exe",
        "AgentTalk_v2.1_Drive_Package/app/AgentTalk_v2.1_Portable.exe",
    )


class PortableAgentApp(ExternalApp):
    APP_ID = "portable_agent"
    TITLE = "Portable Agent"
    ICON = "portable_agent"
    SIZE = (1020, 680)
    DESCRIPTION = "Your portable AI Agent & assistant — runs right inside Quick OS."
    TITLE_HINTS = ("agent", "assistant", "mark", "jarvis")
    CANDIDATES = (
        "PortableAgent.exe",
        "AgentTalk_v2.1_Portable.exe",
        "my assitant.exe",
        "AgentTalk_v2.1_Drive_Package/app/AgentTalk_v2.1_Portable.exe",
        "my assitant/Mark-LVII/dist/my assitant.exe",
        "agent talk/dist/AgentTalk_v2.1_Portable.exe",
    )


class BraveApp(ExternalApp):
    APP_ID = "brave"
    TITLE = "Brave Browser"
    ICON = "brave"
    SIZE = (1120, 700)
    DESCRIPTION = "Real Brave Browser embedded directly inside Quick OS with private profile."
    TITLE_HINTS = ("brave", "new tab")
    CANDIDATES = (
        "brave.exe",
        r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe",
        r"C:\Program Files (x86)\BraveSoftware\Brave-Browser\Application\brave.exe",
        r"%LOCALAPPDATA%\BraveSoftware\Brave-Browser\Application\brave.exe",
    )

    def __init__(self, shell, state=None):
        super().__init__(shell, state)
        self.url_input = QLineEdit(self)
        self.url_input.setPlaceholderText("Enter URL (e.g. https://github.com) & press Enter")
        self.url_input.setMaximumWidth(280)
        self.url_input.returnPressed.connect(self._open_url)
        self.toolbar.insertWidget(1, self.url_input)

    def _build_command(self) -> list[str]:
        profile = storage.data_dir() / "BraveProfile"
        profile.mkdir(parents=True, exist_ok=True)
        cmd = [
            str(self.exe_path),
            f"--user-data-dir={profile}",
            "--new-window",
            "--no-first-run",
            "--no-default-browser-check",
        ]
        url = self.url_input.text().strip() if hasattr(self, "url_input") else ""
        if url:
            if not url.startswith(("http://", "https://")):
                url = "https://" + url
            cmd.append(url)
        return cmd

    def _open_url(self):
        if self.canvas.embedded_hwnd:
            self.stop_app()
        self.launch()
