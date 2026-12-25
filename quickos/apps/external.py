"""Launcher apps for external portable tools (Agent Talk, Portable Agent, etc.).

Each app automatically looks in:
  1. The path you picked earlier (saved in QuickOS_Data/settings.json).
  2. QuickOS_Apps/ right next to QuickOS.exe (ideal for a USB pendrive).
  3. Sibling project folders next to the Quick OS folder on this PC.
"""

import os
import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import QFileDialog, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout

from .. import storage
from ..icons import icon_pixmap
from .common import AppBase


class ExternalApp(AppBase):
    SIZE = (540, 340)
    DESCRIPTION = ""
    CANDIDATES = ()  # relative paths checked inside QuickOS_Apps/ and sibling folders

    def __init__(self, shell, state=None):
        super().__init__(shell, state)
        self._proc = None
        self.exe_path = self._find_executable()

        col = QVBoxLayout(self)
        col.setContentsMargins(16, 14, 16, 14)
        col.setSpacing(12)

        # Header
        head = QHBoxLayout()
        head.setSpacing(14)
        logo = QLabel(self)
        logo.setPixmap(icon_pixmap(self.ICON, 64))
        head.addWidget(logo)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        title = QLabel(self.TITLE, self)
        title.setStyleSheet("font-size: 22px; font-weight: 700; color: #F0F3FA;")
        desc = QLabel(self.DESCRIPTION, self)
        desc.setWordWrap(True)
        desc.setStyleSheet("font-size: 13px; color: #AAB2C4;")
        title_col.addWidget(title)
        title_col.addWidget(desc)
        head.addLayout(title_col, 1)
        col.addLayout(head)

        # Status + path box
        self.status_label = QLabel(self)
        self.status_label.setStyleSheet(
            "background: #11141F; border: 1px solid #2A3047; border-radius: 8px;"
            " padding: 10px 12px; font-size: 13px; color: #E6E9F2;"
        )
        self.status_label.setWordWrap(True)
        col.addWidget(self.status_label)

        # Action buttons
        btns = QHBoxLayout()
        btns.setSpacing(8)
        self.launch_btn = QPushButton(f"Launch {self.TITLE}", self)
        self.launch_btn.setStyleSheet(
            "QPushButton { background: #3B6FE0; border-color: #4C8DFF; font-weight: 600;"
            " padding: 10px 18px; font-size: 14px; }"
            "QPushButton:hover { background: #4C7FF0; }"
            "QPushButton:disabled { background: #262C42; color: #6B7390; border-color: #2E3550; }"
        )
        self.stop_btn = QPushButton("Stop", self)
        self.stop_btn.setEnabled(False)
        self.locate_btn = QPushButton("Locate .exe...", self)
        for b in (self.launch_btn, self.stop_btn, self.locate_btn):
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
        btns.addWidget(self.launch_btn, 1)
        btns.addWidget(self.stop_btn)
        btns.addWidget(self.locate_btn)
        col.addLayout(btns)

        hint = QLabel(
            "Tip: For USB pendrive portability, copy your .exe files into the "
            "\"QuickOS_Apps\" folder next to QuickOS.exe.",
            self,
        )
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #8A92AA; font-size: 12px;")
        col.addWidget(hint)
        col.addStretch(1)

        self.launch_btn.clicked.connect(self.launch)
        self.stop_btn.clicked.connect(self.stop_app)
        self.locate_btn.clicked.connect(self.locate)

        self._poll = QTimer(self)
        self._poll.setInterval(1000)
        self._poll.timeout.connect(self._check_running)
        self._refresh_ui()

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

    # ---- UI state ----------------------------------------------------------
    def _is_running(self) -> bool:
        return self._proc is not None and self._proc.poll() is None

    def _refresh_ui(self, note: str = ""):
        running = self._is_running()
        self.stop_btn.setEnabled(running)
        if self.exe_path is not None and self.exe_path.is_file():
            self.launch_btn.setEnabled(True)
            state_txt = (
                f"<b style='color:#34D399'>Running</b> (PID {self._proc.pid})"
                if running
                else "<b style='color:#60A5FA'>Ready</b>"
            )
            extra = f"<br><span style='color:#FFD166'>{note}</span>" if note else ""
            self.status_label.setText(
                f"Status: {state_txt}<br>"
                f"<span style='color:#AAB2C4'>File: {self.exe_path}</span>{extra}"
            )
        else:
            self.launch_btn.setEnabled(False)
            self.status_label.setText(
                "<b style='color:#FBBF24'>App file not found yet</b><br>"
                "<span style='color:#AAB2C4'>Click <b>Locate .exe...</b> to pick the app file, "
                "or copy it into <b>QuickOS_Apps/</b>.</span>"
            )

    # ---- actions -----------------------------------------------------------
    def launch(self):
        if self.exe_path is None or not self.exe_path.is_file():
            self._refresh_ui("Please locate the app file first.")
            return
        try:
            cmd = (
                [sys.executable, str(self.exe_path)]
                if self.exe_path.suffix.lower() == ".py"
                else [str(self.exe_path)]
            )
            self._proc = subprocess.Popen(cmd, cwd=str(self.exe_path.parent))
            self._poll.start()
            self._refresh_ui()
        except OSError as exc:
            self._refresh_ui(f"Couldn't start app: {exc}")

    def stop_app(self):
        if self._is_running():
            try:
                self._proc.terminate()
            except OSError:
                pass
        self._proc = None
        self._poll.stop()
        self._refresh_ui("Stopped.")

    def _check_running(self):
        if not self._is_running():
            self._proc = None
            self._poll.stop()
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


class AgentTalkApp(ExternalApp):
    APP_ID = "agent_talk"
    TITLE = "Agent Talk"
    ICON = "agent_talk"
    DESCRIPTION = "Private biometric-locked encrypted chat app."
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
    DESCRIPTION = "Your portable AI Agent & assistant launcher."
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
    SIZE = (560, 380)
    DESCRIPTION = "Fast, private web browser with built-in ad & tracker blocking."
    CANDIDATES = (
        "brave.exe",
        r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe",
        r"C:\Program Files (x86)\BraveSoftware\Brave-Browser\Application\brave.exe",
        r"%LOCALAPPDATA%\BraveSoftware\Brave-Browser\Application\brave.exe",
    )

    def __init__(self, shell, state=None):
        super().__init__(shell, state)
        url_row = QHBoxLayout()
        url_row.setSpacing(8)
        self.url_input = QLineEdit(self)
        self.url_input.setPlaceholderText("Optional URL (e.g. https://github.com) and press Enter...")
        self.url_input.returnPressed.connect(self.launch)
        open_url_btn = QPushButton("Open URL", self)
        open_url_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        open_url_btn.clicked.connect(self.launch)
        url_row.addWidget(self.url_input, 1)
        url_row.addWidget(open_url_btn)
        # Insert URL bar right above the action buttons
        self.layout().insertLayout(2, url_row)

    def launch(self):
        if self.exe_path is None or not self.exe_path.is_file():
            self._refresh_ui("Brave wasn't found automatically. Click Locate .exe... to select brave.exe.")
            return
        url = self.url_input.text().strip()
        args = [str(self.exe_path)]
        if url:
            if not url.startswith(("http://", "https://")):
                url = "https://" + url
            args.append(url)
        try:
            self._proc = subprocess.Popen(args, cwd=str(self.exe_path.parent))
            self._poll.start()
            self._refresh_ui("Opened Brave!" + (f" ({url})" if url else ""))
        except OSError as exc:
            self._refresh_ui(f"Couldn't start Brave: {exc}")
