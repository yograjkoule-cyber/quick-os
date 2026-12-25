"""Quick Paint: draw sketches and save them as PNG images in QuickOS_Data/Documents."""

from datetime import datetime

from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtGui import QColor, QImage, QPainter, QPen
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QSlider, QVBoxLayout, QWidget

from .. import storage
from .common import AppBase, bus


class _Canvas(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.image = QImage(960, 600, QImage.Format.Format_ARGB32)
        self.image.fill(QColor("#0F1320"))
        self.pen_color = QColor("#38BDF8")
        self.pen_width = 5
        self._last = None
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.setMinimumSize(400, 260)

    def clear(self):
        self.image.fill(QColor("#0F1320"))
        self.update()

    def _to_image(self, pos) -> QPoint:
        x = int(pos.x() * self.image.width() / max(1, self.width()))
        y = int(pos.y() * self.image.height() / max(1, self.height()))
        return QPoint(x, y)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._last = self._to_image(event.position())

    def mouseMoveEvent(self, event):
        if self._last is not None and (event.buttons() & Qt.MouseButton.LeftButton):
            cur = self._to_image(event.position())
            p = QPainter(self.image)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            pen = QPen(self.pen_color, self.pen_width, Qt.PenStyle.SolidLine,
                       Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
            p.setPen(pen)
            p.drawLine(self._last, cur)
            p.end()
            self._last = cur
            self.update()

    def mouseReleaseEvent(self, event):
        self._last = None

    def paintEvent(self, event):
        p = QPainter(self)
        p.drawImage(self.rect(), self.image)


class PaintApp(AppBase):
    APP_ID = "paint"
    TITLE = "Quick Paint"
    ICON = "paint"
    SIZE = (820, 560)

    COLORS = ("#38BDF8", "#22C55E", "#FACC15", "#FB7185", "#C084FC", "#F97316", "#FFFFFF", "#0F1320")

    def __init__(self, shell, state=None):
        super().__init__(shell, state)
        col = QVBoxLayout(self)
        col.setContentsMargins(0, 4, 0, 0)
        col.setSpacing(6)

        bar = QHBoxLayout()
        bar.setSpacing(6)
        for hex_c in self.COLORS:
            b = QPushButton("", self)
            b.setFixedSize(26, 26)
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setToolTip("Eraser" if hex_c == "#0F1320" else f"Color {hex_c}")
            b.setStyleSheet(
                f"QPushButton {{ background: {hex_c}; border: 2px solid #475569; border-radius: 13px; padding: 0; }}"
                "QPushButton:hover { border-color: white; }"
            )
            b.clicked.connect(lambda _=False, c=hex_c: self._set_color(c))
            bar.addWidget(b)

        bar.addSpacing(8)
        bar.addWidget(QLabel("Size:", self))
        self.slider = QSlider(Qt.Orientation.Horizontal, self)
        self.slider.setRange(2, 32)
        self.slider.setValue(5)
        self.slider.setFixedWidth(90)
        self.slider.valueChanged.connect(self._set_size)
        bar.addWidget(self.slider)

        bar.addStretch(1)
        clear_btn = QPushButton("Clear", self)
        save_btn = QPushButton("Save PNG", self)
        save_btn.setStyleSheet("QPushButton { background: #3B6FE0; border-color: #4C8DFF; }")
        for b in (clear_btn, save_btn):
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        bar.addWidget(clear_btn)
        bar.addWidget(save_btn)
        col.addLayout(bar)

        self.canvas = _Canvas(self)
        col.addWidget(self.canvas, 1)

        self.status = QLabel("Click and drag to draw. Saved images go to Documents.", self)
        self.status.setStyleSheet("color: #8A92AA; font-size: 12px;")
        col.addWidget(self.status)

        clear_btn.clicked.connect(self.canvas.clear)
        save_btn.clicked.connect(self.save_image)

    def _set_color(self, hex_c: str):
        self.canvas.pen_color = QColor(hex_c)

    def _set_size(self, val: int):
        self.canvas.pen_width = val

    def save_image(self):
        stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        path = storage.unique_path(storage.documents_dir() / f"Drawing_{stamp}.png")
        if self.canvas.image.save(str(path), "PNG"):
            self.status.setText(f"Saved: {path.name} ✓")
            bus().files_changed.emit()
        else:
            self.status.setText("Couldn't save drawing.")
