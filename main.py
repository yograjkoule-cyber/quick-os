"""Start Quick OS.

Run from source:   python main.py
Testing helper:    python main.py --screenshot shot.png --screenshot-delay 4000
"""

import argparse
import sys

from PyQt6.QtCore import QTimer
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication

from quickos import APP_NAME, theme
from quickos.icons import icon_pixmap
from quickos.shell import QuickShell


def main():
    parser = argparse.ArgumentParser(description=APP_NAME)
    parser.add_argument("--screenshot", help="save a screenshot to this file (for testing)")
    parser.add_argument("--screenshot-delay", type=int, default=4000)
    args, qt_args = parser.parse_known_args()

    if sys.platform == "win32":
        # Lets Windows show the Quick OS icon on its taskbar instead of Python's.
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("QuickOS.Desktop")
        except Exception:
            pass

    app = QApplication([sys.argv[0]] + qt_args)
    app.setApplicationName(APP_NAME)
    app.setFont(theme.font(14))
    app.setWindowIcon(QIcon(icon_pixmap("quick", 256)))

    shell = QuickShell()
    shell.showFullScreen()
    shell.activateWindow()
    shell.raise_()

    if args.screenshot:
        QTimer.singleShot(args.screenshot_delay, lambda: shell.grab().save(args.screenshot))

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
