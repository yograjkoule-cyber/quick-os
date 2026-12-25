"""The desktop: wallpaper, desktop icons, taskbar and start menu."""

from PyQt6.QtCore import QRect, QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QPainter, QPixmap
from PyQt6.QtWidgets import QWidget

from . import theme, wallpapers
from .icons import icon_pixmap
from .taskbar import StartMenu, Taskbar
from .window import WindowManager

WALLPAPERS = wallpapers.ALL_WALLPAPERS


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
        self._theme_name = "Midnight Nebula"
        self._live_engine = wallpapers.LiveWallpaperEngine()
        self._live_timer = QTimer(self)
        self._live_timer.setInterval(33)
        self._live_timer.timeout.connect(self._tick_live)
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

    def set_wallpaper_theme(self, name: str):
        if name in wallpapers.ALL_WALLPAPERS:
            self._theme_name = name
            if wallpapers.is_live(name):
                self._live_timer.start()
            else:
                self._live_timer.stop()
                self._render_wallpaper()
            self.update()

    def _tick_live(self):
        self._live_engine.step(0.033)
        self.update()

    # ---- painting & layout -------------------------------------------------
    def _render_wallpaper(self):
        if not wallpapers.is_live(self._theme_name):
            self._wallpaper = wallpapers.render_static(self._theme_name, self.width(), self.height())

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
        if wallpapers.is_live(self._theme_name):
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            self._live_engine.paint(p, self._theme_name, self.width(), self.height())
        else:
            p.drawPixmap(0, 0, self._wallpaper)

    def mousePressEvent(self, event):
        self.select_icon(None)
        self.start_menu.hide()
        self.setFocus()
