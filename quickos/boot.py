"""The boot / welcome screen shown for a couple of seconds at start-up."""

from PyQt6.QtCore import QEasingCurve, QPointF, QRectF, Qt, QVariantAnimation, pyqtSignal
from PyQt6.QtGui import QColor, QLinearGradient, QPainter, QRadialGradient
from PyQt6.QtWidgets import QWidget

from . import theme
from .icons import icon_pixmap

BOOT_MS = 2200


class BootScreen(QWidget):
    finished = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._progress = 0.0
        self._done = False
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.BlankCursor)

        self._anim = QVariantAnimation(self)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setDuration(BOOT_MS)
        self._anim.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self._anim.valueChanged.connect(self._on_progress)
        self._anim.finished.connect(self._finish)

    def start(self):
        self._anim.start()

    def _on_progress(self, value):
        self._progress = float(value)
        self.update()

    def _finish(self):
        if not self._done:
            self._done = True
            self.finished.emit()

    # Click or press any key (except F12, which exits) to skip the boot screen.
    def mousePressEvent(self, event):
        self._anim.stop()
        self._finish()

    def keyPressEvent(self, event):
        self._anim.stop()
        self._finish()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        cx, cy = w / 2, h / 2

        bg = QRadialGradient(QPointF(cx, cy * 0.9), max(w, h) * 0.7)
        bg.setColorAt(0, QColor("#1A2350"))
        bg.setColorAt(1, QColor("#05070F"))
        p.fillRect(self.rect(), bg)

        logo = icon_pixmap("quick", 120)
        p.drawPixmap(int(cx - 60), int(cy - 170), logo)

        p.setPen(theme.TEXT)
        p.setFont(theme.font(72, bold=True))
        p.drawText(QRectF(0, cy - 40, w, 90), Qt.AlignmentFlag.AlignCenter, "Quick")

        p.setPen(theme.TEXT_DIM)
        p.setFont(theme.font(18))
        p.drawText(QRectF(0, cy + 48, w, 30), Qt.AlignmentFlag.AlignCenter,
                   "Fast. Simple. Yours.")

        # progress bar
        bar_w, bar_h = 260.0, 6.0
        bar = QRectF(cx - bar_w / 2, cy + 110, bar_w, bar_h)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 255, 255, 30))
        p.drawRoundedRect(bar, 3, 3)
        filled = QRectF(bar.left(), bar.top(), bar_w * self._progress, bar_h)
        grad = QLinearGradient(bar.topLeft(), bar.topRight())
        grad.setColorAt(0, QColor("#4F8BFF"))
        grad.setColorAt(1, QColor("#9B5CFF"))
        p.setBrush(grad)
        p.drawRoundedRect(filled, 3, 3)

        p.setPen(theme.TEXT_DIM)
        p.setFont(theme.font(13))
        p.drawText(QRectF(0, cy + 128, w, 24), Qt.AlignmentFlag.AlignCenter,
                   "Starting Quick OS...")
        p.drawText(QRectF(0, h - 48, w, 24), Qt.AlignmentFlag.AlignCenter,
                   "Press Ctrl + Shift + Q at any time to return to Windows")
