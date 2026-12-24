"""Build the portable QuickOS.exe.

Usage:  python build_exe.py
Result: dist/QuickOS.exe  (one file - copy it anywhere, e.g. a USB pendrive)
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
ICON = ASSETS / "QuickOS.ico"


def make_icon():
    """Draw the Quick logo and save it as a Windows .ico file."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtGui import QGuiApplication
    sys.path.insert(0, str(ROOT))
    from quickos.icons import icon_pixmap

    app = QGuiApplication.instance() or QGuiApplication([])
    ASSETS.mkdir(exist_ok=True)
    png = ASSETS / "QuickOS.png"
    icon_pixmap("quick", 256, dpr=1.0).toImage().save(str(png), "PNG")
    try:
        from PIL import Image  # optional: makes a sharper multi-size icon
        Image.open(png).save(ICON, sizes=[(16, 16), (24, 24), (32, 32), (48, 48),
                                          (64, 64), (128, 128), (256, 256)])
    except ImportError:
        icon_pixmap("quick", 256, dpr=1.0).toImage().save(str(ICON), "ICO")
    del app
    print(f"Icon created: {ICON}")


def build():
    for folder in (ROOT / "build", ROOT / "dist" / "QuickOS"):
        shutil.rmtree(folder, ignore_errors=True)
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm", "--clean",
        "--onefile",            # everything in a single .exe
        "--windowed",           # no black console window
        "--name", "QuickOS",
        "--icon", str(ICON),
        "--distpath", str(ROOT / "dist"),
        "--workpath", str(ROOT / "build"),
        "--specpath", str(ROOT / "build"),
        "--exclude-module", "tkinter",
        "--exclude-module", "PyQt6.QtTest",
        str(ROOT / "main.py"),
    ]
    print("Running:", " ".join(cmd))
    subprocess.run(cmd, check=True, cwd=ROOT)
    exe = ROOT / "dist" / "QuickOS.exe"
    size_mb = exe.stat().st_size / (1024 * 1024)
    print(f"\nDone! Your portable app is ready: {exe}  ({size_mb:.0f} MB)")


if __name__ == "__main__":
    make_icon()
    build()
