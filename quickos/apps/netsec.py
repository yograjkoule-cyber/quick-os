"""NetSec Toolkit: safe, educational cybersecurity & network diagnostic tools.

Includes:
  - Network Diagnostics (Local IP, Ping, DNS Lookup, HTTP Security Header Inspector)
  - Crypto & Password Tools (SHA-256 / SHA-512 / MD5, Base64, Password Generator & Strength)
  - System Info (CPU, OS, Disk usage)
"""

import base64
import hashlib
import platform
import secrets
import shutil
import socket
import string
import subprocess
import sys
import urllib.request

from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit, QPushButton,
                             QTabWidget, QVBoxLayout, QWidget)

from .. import storage
from .common import AppBase

SECURITY_HEADERS = (
    "Strict-Transport-Security",
    "Content-Security-Policy",
    "X-Frame-Options",
    "X-Content-Type-Options",
    "Referrer-Policy",
)


def password_strength(pw: str) -> tuple[str, str]:
    """Return (rating, color_hex) for a password."""
    score = 0
    if len(pw) >= 8:
        score += 1
    if len(pw) >= 12:
        score += 1
    if any(c.islower() for c in pw) and any(c.isupper() for c in pw):
        score += 1
    if any(c.isdigit() for c in pw):
        score += 1
    if any(c in string.punctuation for c in pw):
        score += 1
    if score <= 2:
        return "Weak", "#F87171"
    if score <= 3:
        return "Medium", "#FBBF24"
    if score == 4:
        return "Strong", "#34D399"
    return "Very Strong", "#22C55E"


class _NetTask(QThread):
    done = pyqtSignal(str)

    def __init__(self, fn):
        super().__init__()
        self.fn = fn

    def run(self):
        try:
            self.done.emit(self.fn())
        except Exception as exc:
            self.done.emit(f"Error: {exc}")


class NetSecApp(AppBase):
    APP_ID = "netsec"
    TITLE = "NetSec Toolkit"
    ICON = "netsec"
    SIZE = (780, 520)

    def __init__(self, shell, state=None):
        super().__init__(shell, state)
        self._worker = None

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
        tabs.addTab(self._build_network_tab(), "Network Diagnostics")
        tabs.addTab(self._build_crypto_tab(), "Crypto & Passwords")
        tabs.addTab(self._build_sysinfo_tab(), "System Monitor")
        tabs.addTab(self._build_manual_tab(), "How to Use (Manual)")
        col.addWidget(tabs, 1)

    # ---- Tab 1: Network Diagnostics ----------------------------------------
    def _build_network_tab(self):
        w = QWidget(self)
        col = QVBoxLayout(w)
        col.setContentsMargins(12, 12, 12, 12)
        col.setSpacing(8)

        row = QHBoxLayout()
        row.setSpacing(6)
        self.host_input = QLineEdit(w)
        self.host_input.setPlaceholderText("Enter domain or IP (e.g. github.com or 1.1.1.1)")
        self.host_input.setText("github.com")
        ping_btn = QPushButton("Ping", w)
        dns_btn = QPushButton("DNS Lookup", w)
        hdr_btn = QPushButton("Security Headers", w)
        ip_btn = QPushButton("My Local IP", w)
        for b in (ping_btn, dns_btn, hdr_btn, ip_btn):
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        row.addWidget(self.host_input, 1)
        for b in (ping_btn, dns_btn, hdr_btn, ip_btn):
            row.addWidget(b)
        col.addLayout(row)

        self.net_out = QPlainTextEdit(w)
        self.net_out.setReadOnly(True)
        mono = QFont("Consolas")
        mono.setPixelSize(13)
        self.net_out.setFont(mono)
        self.net_out.setStyleSheet(
            "QPlainTextEdit { background: #0B0F1A; color: #67E8F9; border: 1px solid #2A3047;"
            " border-radius: 8px; padding: 8px; }"
        )
        self.net_out.setPlainText(
            "Defensive Network Diagnostics — ready.\n"
            "• Ping: test reachability & latency\n"
            "• DNS Lookup: inspect IPv4/IPv6 DNS records\n"
            "• Security Headers: check HTTPS security headers (HSTS, CSP, X-Frame-Options)\n"
            "• My Local IP: view this device's hostname and local IP"
        )
        col.addWidget(self.net_out, 1)

        ping_btn.clicked.connect(self._run_ping)
        dns_btn.clicked.connect(self._run_dns)
        hdr_btn.clicked.connect(self._run_headers)
        ip_btn.clicked.connect(self._run_local_ip)
        return w

    def _run_bg(self, fn):
        if self._worker is not None and self._worker.isRunning():
            self.net_out.setPlainText("A network check is already running...")
            return
        self.net_out.setPlainText("Running check...")
        self._worker = _NetTask(fn)
        self._worker.done.connect(self.net_out.setPlainText)
        self._worker.start()

    def _run_local_ip(self):
        host = socket.gethostname()
        try:
            ip = socket.gethostbyname(host)
        except OSError:
            ip = "Unavailable"
        self.net_out.setPlainText(f"Hostname: {host}\nLocal IP: {ip}")

    def _run_dns(self):
        target = self.host_input.text().strip().replace("https://", "").replace("http://", "").split("/")[0]
        if not target:
            self.net_out.setPlainText("Please enter a domain name.")
            return

        def task():
            infos = socket.getaddrinfo(target, None)
            ips = sorted({i[4][0] for i in infos})
            return f"DNS Lookup for {target}:\n\n" + "\n".join(f"  • {ip}" for ip in ips)

        self._run_bg(task)

    def _run_ping(self):
        target = self.host_input.text().strip().replace("https://", "").replace("http://", "").split("/")[0]
        if not target:
            self.net_out.setPlainText("Please enter a host or IP.")
            return

        def task():
            flag = "-n" if sys.platform == "win32" else "-c"
            proc = subprocess.run(["ping", flag, "3", target], capture_output=True, text=True, timeout=10)
            return (proc.stdout or proc.stderr or "No output").strip()

        self._run_bg(task)

    def _run_headers(self):
        raw = self.host_input.text().strip()
        if not raw:
            self.net_out.setPlainText("Please enter a website URL or domain.")
            return
        url = raw if raw.startswith(("http://", "https://")) else "https://" + raw

        def task():
            req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "QuickOS-NetSec/1.0"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                hdrs = dict(resp.headers.items())
                lines = [f"URL: {resp.geturl()}", f"HTTP Status: {resp.status}", "", "Security Header Audit:"]
                lower_map = {k.lower(): v for k, v in hdrs.items()}
                for h in SECURITY_HEADERS:
                    val = lower_map.get(h.lower())
                    lines.append(f"  [OK]      {h}: {val}" if val else f"  [MISSING] {h}")
                return "\n".join(lines)

        self._run_bg(task)

    # ---- Tab 2: Crypto & Passwords -----------------------------------------
    def _build_crypto_tab(self):
        w = QWidget(self)
        col = QVBoxLayout(w)
        col.setContentsMargins(12, 12, 12, 12)
        col.setSpacing(8)

        self.crypto_in = QLineEdit(w)
        self.crypto_in.setPlaceholderText("Type text to hash, encode/decode, or check password strength...")
        col.addWidget(self.crypto_in)

        row = QHBoxLayout()
        row.setSpacing(6)
        hash_btn = QPushButton("Hash (SHA-256 / MD5)", w)
        b64e_btn = QPushButton("Base64 Encode", w)
        b64d_btn = QPushButton("Base64 Decode", w)
        gen_btn = QPushButton("Generate Strong Password", w)
        for b in (hash_btn, b64e_btn, b64d_btn, gen_btn):
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            row.addWidget(b)
        col.addLayout(row)

        self.pw_label = QLabel("Password strength: —", w)
        self.pw_label.setStyleSheet("font-size: 13px; color: #AAB2C4;")
        col.addWidget(self.pw_label)

        self.crypto_out = QPlainTextEdit(w)
        self.crypto_out.setReadOnly(True)
        mono = QFont("Consolas")
        mono.setPixelSize(13)
        self.crypto_out.setFont(mono)
        col.addWidget(self.crypto_out, 1)

        self.crypto_in.textChanged.connect(self._update_strength)
        hash_btn.clicked.connect(self._do_hash)
        b64e_btn.clicked.connect(self._do_b64_enc)
        b64d_btn.clicked.connect(self._do_b64_dec)
        gen_btn.clicked.connect(self._gen_password)
        return w

    def _update_strength(self, text: str):
        if not text:
            self.pw_label.setText("Password strength: —")
            self.pw_label.setStyleSheet("font-size: 13px; color: #AAB2C4;")
            return
        rating, color = password_strength(text)
        self.pw_label.setText(f"Password strength: {rating} ({len(text)} characters)")
        self.pw_label.setStyleSheet(f"font-size: 13px; font-weight: 700; color: {color};")

    def _do_hash(self):
        raw = self.crypto_in.text().encode("utf-8")
        self.crypto_out.setPlainText(
            f"SHA-256:\n{hashlib.sha256(raw).hexdigest()}\n\n"
            f"SHA-512:\n{hashlib.sha512(raw).hexdigest()}\n\n"
            f"MD5:\n{hashlib.md5(raw).hexdigest()}"
        )

    def _do_b64_enc(self):
        self.crypto_out.setPlainText(base64.b64encode(self.crypto_in.text().encode("utf-8")).decode("ascii"))

    def _do_b64_dec(self):
        try:
            decoded = base64.b64decode(self.crypto_in.text().encode("ascii")).decode("utf-8", errors="replace")
            self.crypto_out.setPlainText(decoded)
        except Exception as exc:
            self.crypto_out.setPlainText(f"Invalid Base64 input: {exc}")

    def _gen_password(self):
        alphabet = string.ascii_letters + string.digits + "!@#$%^&*()-_=+"
        pw = "".join(secrets.choice(alphabet) for _ in range(18))
        self.crypto_in.setText(pw)
        self.crypto_out.setPlainText(f"Generated 18-character secure password:\n{pw}")

    # ---- Tab 3: System Info ------------------------------------------------
    def _build_sysinfo_tab(self):
        w = QWidget(self)
        col = QVBoxLayout(w)
        col.setContentsMargins(12, 12, 12, 12)
        col.setSpacing(8)
        self.sys_out = QPlainTextEdit(w)
        self.sys_out.setReadOnly(True)
        mono = QFont("Consolas")
        mono.setPixelSize(13)
        self.sys_out.setFont(mono)
        refresh_btn = QPushButton("Refresh System Info", w)
        refresh_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        refresh_btn.clicked.connect(self._refresh_sysinfo)
        col.addWidget(refresh_btn, alignment=Qt.AlignmentFlag.AlignLeft)
        col.addWidget(self.sys_out, 1)
        self._refresh_sysinfo()
        return w

    # ---- Tab 4: Built-in How to Use Manual ---------------------------------
    def _build_manual_tab(self):
        w = QWidget(self)
        col = QVBoxLayout(w)
        col.setContentsMargins(12, 12, 12, 12)
        guide = QPlainTextEdit(w)
        guide.setReadOnly(True)
        mono = QFont("Segoe UI")
        mono.setPixelSize(13)
        guide.setFont(mono)
        guide.setPlainText(
            "QUICK OS — NETSEC TOOLKIT & TERMINAL MANUAL\n"
            "==================================================\n\n"
            "1. NETWORK DIAGNOSTICS TAB\n"
            "   • Ping: Type a website or IP (e.g. github.com or 1.1.1.1) and click Ping.\n"
            "     Shows whether the server is online and how fast (in ms) it responds.\n"
            "   • DNS Lookup: Translates a domain name into its IPv4/IPv6 addresses.\n"
            "   • Security Headers: Audits a website's HTTPS defense headers:\n"
            "       - Strict-Transport-Security (forces HTTPS)\n"
            "       - Content-Security-Policy (blocks script injection)\n"
            "       - X-Frame-Options (blocks clickjacking)\n"
            "   • My Local IP: Shows your computer's hostname and local network IP.\n\n"
            "2. CRYPTO & PASSWORDS TAB\n"
            "   • Hash (SHA-256 / SHA-512 / MD5): Converts any text into a one-way digital\n"
            "     fingerprint used to verify file integrity and protect stored passwords.\n"
            "   • Base64 Encode / Decode: Converts text to/from safe ASCII text format.\n"
            "   • Password Generator & Strength Meter: Generates an 18-character random\n"
            "     password and checks how strong any typed password is.\n\n"
            "3. TERMINAL LINUX PRACTICE COMMANDS\n"
            "   Open the Terminal app and practice everyday Linux & diagnostic commands:\n"
            "     help           Show all commands\n"
            "     pwd            Print current working folder\n"
            "     ls             List files and folders\n"
            "     cat <file>     Display the text inside a file\n"
            "     uname          Show OS & system architecture\n"
            "     whoami         Show current user and computer name\n"
            "     ip             Show local IP address\n"
            "     dns <domain>   Look up DNS records\n"
            "     hash <text>    Compute SHA-256 & MD5 hash\n"
            "     clear          Clear the terminal screen\n\n"
            "4. SAFE LEARNING RULE\n"
            "   Only run security tests on your own devices or legal learning labs\n"
            "   (such as TryHackMe or Hack The Box Academy)."
        )
        col.addWidget(guide, 1)
        return w

    def _refresh_sysinfo(self):
        usage = shutil.disk_usage(storage.data_dir())
        gb = 1024 ** 3
        self.sys_out.setPlainText(
            f"Quick OS System Monitor\n"
            f"──────────────────────────────────────────\n"
            f"Computer Name:   {socket.gethostname()}\n"
            f"Host OS:         {platform.system()} {platform.release()} ({platform.version()})\n"
            f"Architecture:    {platform.machine()}\n"
            f"CPU Cores:       {os.cpu_count() if 'os' in globals() else __import__('os').cpu_count()}\n"
            f"Python Runtime:  {sys.version.split()[0]}\n"
            f"QuickOS Data:    {storage.data_dir()}\n"
            f"QuickOS Apps:    {storage.apps_dir()}\n"
            f"Drive Free:      {usage.free / gb:.1f} GB free / {usage.total / gb:.1f} GB total"
        )
