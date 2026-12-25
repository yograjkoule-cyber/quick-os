"""Quick Terminal: sleek built-in command-line console for Quick OS."""

import base64
import hashlib
import os
import platform
import socket
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit, QPushButton, QVBoxLayout

from .. import storage
from .common import AppBase


class _CommandWorker(QThread):
    done = pyqtSignal(str)

    def __init__(self, cmd: str, cwd: Path):
        super().__init__()
        self.cmd = cmd
        self.cwd = cwd

    def run(self):
        try:
            proc = subprocess.run(
                self.cmd,
                shell=True,
                cwd=str(self.cwd),
                capture_output=True,
                text=True,
                timeout=12,
            )
            out = (proc.stdout or "") + (proc.stderr or "")
            self.done.emit(out.rstrip() or f"(finished with exit code {proc.returncode})")
        except subprocess.TimeoutExpired:
            self.done.emit("[timed out after 12 seconds]")
        except OSError as exc:
            self.done.emit(f"[error: {exc}]")


class TerminalApp(AppBase):
    APP_ID = "terminal"
    TITLE = "Terminal"
    ICON = "terminal"
    SIZE = (760, 480)

    def __init__(self, shell, state=None):
        super().__init__(shell, state)
        self.cwd = storage.documents_dir()
        self.history = []
        self._hist_idx = 0
        self._worker = None

        col = QVBoxLayout(self)
        col.setContentsMargins(0, 4, 0, 0)
        col.setSpacing(6)

        self.output = QPlainTextEdit(self)
        self.output.setReadOnly(True)
        mono = QFont("Consolas")
        mono.setPixelSize(14)
        self.output.setFont(mono)
        self.output.setStyleSheet(
            "QPlainTextEdit { background: #090D16; color: #4ADE80; border: 1px solid #1E293B;"
            " border-radius: 8px; padding: 8px; }"
        )
        col.addWidget(self.output, 1)

        row = QHBoxLayout()
        row.setSpacing(6)
        self.prompt_lbl = QLabel("quick@os:~$", self)
        self.prompt_lbl.setFont(mono)
        self.prompt_lbl.setStyleSheet("color: #38BDF8; font-weight: 700;")
        self.input = QLineEdit(self)
        self.input.setFont(mono)
        self.input.setPlaceholderText("Type 'help' for built-in commands...")
        self.input.setStyleSheet(
            "QLineEdit { background: #090D16; color: #F0F3FA; border: 1px solid #334155;"
            " border-radius: 6px; padding: 6px 8px; }"
            "QLineEdit:focus { border: 1px solid #22C55E; }"
        )
        run_btn = QPushButton("Run", self)
        run_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        row.addWidget(self.prompt_lbl)
        row.addWidget(self.input, 1)
        row.addWidget(run_btn)
        col.addLayout(row)

        self.setFocusProxy(self.input)
        self.input.returnPressed.connect(self._on_submit)
        run_btn.clicked.connect(self._on_submit)

        self._write("Quick OS Terminal v1.0  —  Type 'help' to see available commands.\n")

    def _write(self, text: str):
        self.output.appendPlainText(text)
        sb = self.output.verticalScrollBar()
        sb.setValue(sb.maximum())

    def _on_submit(self):
        cmd = self.input.text().strip()
        self.input.clear()
        if not cmd:
            return
        self.history.append(cmd)
        self._hist_idx = len(self.history)
        self._write(f"quick@os:~$ {cmd}")
        self.run_command(cmd)

    def run_command(self, cmd: str):
        parts = cmd.split(maxsplit=1)
        head = parts[0].lower()
        arg = parts[1].strip() if len(parts) > 1 else ""

        if head == "help":
            self._write(
                "Built-in commands:\n"
                "  help              Show this list\n"
                "  clear / cls       Clear screen\n"
                "  whoami            Show current user & host\n"
                "  pwd               Print current folder path\n"
                "  uname             Show OS & architecture info\n"
                "  cat <file>        Read a text file in Documents\n"
                "  sysinfo           Show OS, CPU & Python details\n"
                "  ip                Show local IP address\n"
                "  dns <domain>      Resolve domain to IP addresses\n"
                "  ping <host>       Ping a host (2 packets)\n"
                "  hash <text>       Compute SHA-256 & MD5 hash\n"
                "  b64enc <text>     Base64 encode text\n"
                "  b64dec <text>     Base64 decode text\n"
                "  ls / dir          List files in QuickOS Documents\n"
                "  date              Show current date & time\n"
                "  echo <text>       Print text\n"
                "  <any command>     Run a standard Windows shell command"
            )
            return
        if head in ("clear", "cls"):
            self.output.clear()
            return
        if head == "whoami":
            self._write(f"{os.environ.get('USERNAME', 'user')}@{socket.gethostname()}")
            return
        if head == "pwd":
            self._write(str(self.cwd))
            return
        if head == "uname":
            self._write(f"QuickOS/{platform.system()} {platform.release()} {platform.machine()}")
            return
        if head == "cat":
            if not arg:
                self._write("Usage: cat filename.txt")
                return
            target = self.cwd / arg
            if not target.is_file():
                self._write(f"cat: {arg}: No such file")
                return
            self._write(target.read_text(encoding="utf-8", errors="replace")[:4000])
            return
        if head == "date":
            self._write(datetime.now().strftime("%A, %d %B %Y  %I:%M:%S %p"))
            return
        if head == "echo":
            self._write(arg)
            return
        if head == "sysinfo":
            self._write(
                f"Host:     {socket.gethostname()}\n"
                f"OS:       {platform.system()} {platform.release()} ({platform.machine()})\n"
                f"Python:   {sys.version.split()[0]}\n"
                f"Data Dir: {storage.data_dir()}"
            )
            return
        if head == "ip":
            try:
                host = socket.gethostname()
                ip = socket.gethostbyname(host)
                self._write(f"Hostname: {host}\nLocal IP: {ip}")
            except OSError as exc:
                self._write(f"Error: {exc}")
            return
        if head == "dns":
            if not arg:
                self._write("Usage: dns example.com")
                return
            try:
                infos = socket.getaddrinfo(arg, None)
                ips = sorted({i[4][0] for i in infos})
                self._write(f"DNS for {arg}:\n  " + "\n  ".join(ips))
            except OSError as exc:
                self._write(f"DNS lookup failed: {exc}")
            return
        if head == "hash":
            if not arg:
                self._write("Usage: hash hello")
                return
            raw = arg.encode("utf-8")
            self._write(
                f"SHA-256: {hashlib.sha256(raw).hexdigest()}\n"
                f"MD5:     {hashlib.md5(raw).hexdigest()}"
            )
            return
        if head == "b64enc":
            self._write(base64.b64encode(arg.encode("utf-8")).decode("ascii"))
            return
        if head == "b64dec":
            try:
                self._write(base64.b64decode(arg.encode("ascii")).decode("utf-8", errors="replace"))
            except Exception as exc:
                self._write(f"Invalid Base64: {exc}")
            return
        if head in ("ls", "dir"):
            items = sorted(self.cwd.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
            if not items:
                self._write("(empty folder)")
            else:
                self._write("\n".join(("[DIR]  " if p.is_dir() else "[FILE] ") + p.name for p in items))
            return
        if head == "ping":
            if not arg:
                self._write("Usage: ping 8.8.8.8")
                return
            flag = "-n" if sys.platform == "win32" else "-c"
            cmd = f"ping {flag} 2 {arg}"

        # Run non-builtin command in a background thread so Quick OS never freezes.
        if self._worker is not None and self._worker.isRunning():
            self._write("[wait for the current command to finish]")
            return
        self._worker = _CommandWorker(cmd, self.cwd)
        self._worker.done.connect(self._write)
        self._worker.start()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Up and self.history:
            self._hist_idx = max(0, self._hist_idx - 1)
            self.input.setText(self.history[self._hist_idx])
        elif event.key() == Qt.Key.Key_Down and self.history:
            self._hist_idx = min(len(self.history), self._hist_idx + 1)
            self.input.setText(self.history[self._hist_idx] if self._hist_idx < len(self.history) else "")
        else:
            super().keyPressEvent(event)
