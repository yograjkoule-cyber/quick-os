"""The desktop: wallpaper, desktop icons, taskbar and start menu."""

from PyQt6.QtCore import QPointF, QRect, QRectF, Qt
from PyQt6.QtGui import QColor, QLinearGradient, QPainter, QPixmap, QRadialGradient
from PyQt6.QtWidgets import QWidget

from . import theme
from .icons import icon_pixmap
from .taskbar import StartMenu, Taskbar
from .window import WindowManager


class DesktopIcon(QWidget):
    W, H = 92, 100

    def __init__(self, kind, label, callback, parent):
        super().__init__(parent)
        self.setFixedSize(self.W, self.H)
        self._pix = icon_pixmap(kind, 52)
        self._label = label
        self._callback = callback
        self._hover = False
        self.selected = False
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(f"Double-click to open {label}")
        self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)

    def enterEvent(self, event):
        self._hover = True
        self.update()

    def leaveEvent(self, event):
        self._hover = False
        self.update()

    def mousePressEvent(self, event):
        self.parent().select_icon(self)

    def mouseDoubleClickEvent(self, event):
        self._callback()

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self._callback()
        else:
            super().keyPressEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self.selected or self._hover:
            p.setPen(QColor(255, 255, 255, 70 if self.selected else 30))
            p.setBrush(QColor(255, 255, 255, 55 if self.selected else 28))
            p.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 10, 10)
        p.drawPixmap((self.W - 52) // 2, 8, self._pix)
        p.setFont(theme.font(12, bold=True))
        text_rect = QRectF(4, 64, self.W - 8, self.H - 66)
        flags = Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap
        p.setPen(QColor(0, 0, 0, 150))
        p.drawText(text_rect.translated(1, 1), flags, self._label)
        p.setPen(theme.TEXT)
        p.drawText(text_rect, flags, self._label)


class Desktop(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._wallpaper = QPixmap()
        self.icons = []
        self.taskbar = Taskbar(self)
        self.start_menu = StartMenu(self)
        self.start_menu.hide()
        self.taskbar.quick_clicked.connect(self.toggle_start_menu)
        self.wm = WindowManager(self)

    # ---- icons -------------------------------------------------------------
    def add_icon(self, kind, label, callback):
        icon = DesktopIcon(kind, label, callback, self)
        self.icons.append(icon)
        self._layout_icons()
        icon.show()
        return icon

    def select_icon(self, chosen):
        for icon in self.icons:
            icon.selected = icon is chosen
            icon.update()

    def _layout_icons(self):
        x, y = 16, 16
        bottom = self.height() - theme.TASKBAR_HEIGHT
        for icon in self.icons:
            if y + DesktopIcon.H > bottom and y > 16:
                y = 16
                x += DesktopIcon.W + 8
            icon.move(x, y)
            y += DesktopIcon.H + 6

    # ---- start menu --------------------------------------------------------
    def toggle_start_menu(self):
        if self.start_menu.isVisible():
            self.start_menu.hide()
        else:
            self._place_start_menu()
            self.start_menu.show()
            self.start_menu.raise_()

    def _place_start_menu(self):
        self.start_menu.adjustSize()
        self.start_menu.move(8, self.height() - theme.TASKBAR_HEIGHT - self.start_menu.height() - 8)

    def work_area(self) -> QRect:
        """The part of the screen above the taskbar, where windows live."""
        return QRect(0, 0, self.width(), self.height() - theme.TASKBAR_HEIGHT)

    # ---- painting & layout -------------------------------------------------
    def _render_wallpaper(self):
        w, h = max(1, self.width()), max(1, self.height())
        pm = QPixmap(w, h)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        base = QLinearGradient(0, 0, w, h)
        base.setColorAt(0, QColor("#0F172A"))
        base.setColorAt(1, QColor("#1E1B4B"))
        p.fillRect(0, 0, w, h, base)
        for (fx, fy, fr, color) in ((0.18, 0.30, 0.55, QColor(59, 130, 246, 150)),
                                    (0.82, 0.22, 0.50, QColor(168, 85, 247, 140)),
                                    (0.62, 0.95, 0.55, QColor(20, 184, 166, 110)),
                                    (0.05, 0.95, 0.35, QColor(236, 72, 153, 80))):
            g = QRadialGradient(QPointF(w * fx, h * fy), max(w, h) * fr)
            g.setColorAt(0, color)
            transparent = QColor(color)
            transparent.setAlpha(0)
            g.setColorAt(1, transparent)
            p.fillRect(0, 0, w, h, g)
        p.end()
        self._wallpaper = pm

    def resizeEvent(self, event):
        self._render_wallpaper()
        self.taskbar.setGeometry(0, self.height() - theme.TASKBAR_HEIGHT,
                                 self.width(), theme.TASKBAR_HEIGHT)
        self._layout_icons()
        self.wm.fit_to_screen()
        if self.start_menu.isVisible():
            self._place_start_menu()

    def paintEvent(self, event):
        p = QPainter(self)
        p.drawPixmap(0, 0, self._wallpaper)

    def mousePressEvent(self, event):
        self.select_icon(None)
        self.start_menu.hide()
        self.setFocus()
