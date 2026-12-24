"""Windows inside Quick OS: drag, resize, minimize, maximize and close.

Every app (Notepad, Calculator, ...) is a normal QWidget that gets placed
inside a QuickWindow. The WindowManager keeps track of which window is in
front and keeps the taskbar buttons in sync.
"""

from PyQt6.QtCore import QObject, QPoint, QRect, QRectF, QSize, Qt
from PyQt6.QtGui import QColor, QFont, QFontDatabase, QIcon, QPainter
from PyQt6.QtWidgets import (QApplication, QFrame, QHBoxLayout, QLabel, QToolButton,
                             QVBoxLayout, QWidget)

from . import theme
from .icons import icon_pixmap

SHADOW = 10      # invisible margin around a window (soft shadow + resize grip)
PAD = 6          # padding between the window edge and the app inside
TITLE_H = 38
RADIUS = 10

WINDOW_CSS = """
QLabel { color: #E6E9F2; background: transparent; }
QPushButton {
    background: #2A3047; color: #E6E9F2; border: 1px solid #353C58;
    border-radius: 7px; padding: 6px 12px; font-size: 13px;
}
QPushButton:hover { background: #343B57; }
QPushButton:pressed { background: #3D4566; }
QPushButton:disabled { color: #6B7390; }
QPushButton::menu-indicator { width: 0; }
QPlainTextEdit {
    background: #11141F; color: #E9ECF5; border: 1px solid #2A3047; border-radius: 8px;
    padding: 6px; selection-background-color: #3B6FE0;
}
QLineEdit {
    background: #11141F; color: #E9ECF5; border: 1px solid #3A4160; border-radius: 6px;
    padding: 5px 8px; selection-background-color: #3B6FE0;
}
QLineEdit:focus { border: 1px solid #4C8DFF; }
QListWidget {
    background: #11141F; color: #E9ECF5; border: 1px solid #2A3047; border-radius: 8px;
    padding: 8px; outline: 0;
}
QListWidget::item { border-radius: 8px; padding: 4px; }
QListWidget::item:hover { background: rgba(255,255,255,0.06); }
QListWidget::item:selected { background: rgba(76,141,255,0.35); color: white; }
QToolButton#winbtn, QToolButton#closebtn {
    background: transparent; color: #C9CFDF; border: none; border-radius: 6px;
}
QToolButton#winbtn:hover { background: rgba(255,255,255,0.12); color: white; }
QToolButton#closebtn:hover { background: #E81123; color: white; }
"""

_GLYPHS_FALLBACK = {"min": "\u2013", "max": "\u25A1", "restore": "\u2750", "close": "\u2715"}
_GLYPHS_SEGOE = {"min": "\uE921", "max": "\uE922", "restore": "\uE923", "close": "\uE8BB"}


def _glyph_font():
    families = set(QFontDatabase.families())
    for name in ("Segoe Fluent Icons", "Segoe MDL2 Assets"):
        if name in families:
            f = QFont(name)
            f.setPixelSize(10)
            return f, _GLYPHS_SEGOE
    return theme.font(14), _GLYPHS_FALLBACK


class TitleBar(QWidget):
    def __init__(self, window):
        super().__init__(window)
        self.win = window
        self._drag = None
        self.setFixedHeight(TITLE_H)
        self.setCursor(Qt.CursorShape.ArrowCursor)

        row = QHBoxLayout(self)
        row.setContentsMargins(10, 0, 4, 0)
        row.setSpacing(8)
        icon = QLabel(self)
        icon.setPixmap(icon_pixmap(window.content.ICON, 20))
        row.addWidget(icon)
        self.title = QLabel(self)
        self.title.setFont(theme.font(13, bold=True))
        row.addWidget(self.title, 1)

        glyph_font, self.glyphs = _glyph_font()
        self.min_btn = self._button("min", "Minimize", glyph_font, window.minimize)
        self.max_btn = self._button("max", "Maximize", glyph_font, window.toggle_maximize)
        self.close_btn = self._button("close", "Close", glyph_font, window.close_window)
        self.close_btn.setObjectName("closebtn")
        for b in (self.min_btn, self.max_btn, self.close_btn):
            row.addWidget(b)

    def _button(self, glyph, tip, font, slot):
        b = QToolButton(self)
        b.setObjectName("winbtn")
        b.setText(self.glyphs[glyph])
        b.setFont(font)
        b.setFixedSize(40, 28)
        b.setToolTip(tip)
        b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        b.clicked.connect(slot)
        return b

    def set_title(self, text):
        self.title.setText(text)

    def set_maximized(self, maximized):
        self.max_btn.setText(self.glyphs["restore" if maximized else "max"])
        self.max_btn.setToolTip("Restore" if maximized else "Maximize")

    def set_active(self, active):
        self.title.setStyleSheet(f"color: {'#F0F3FA' if active else '#8A92AA'};")

    def _desktop_pos(self, event):
        return self.win.parentWidget().mapFromGlobal(event.globalPosition().toPoint())

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag = self._desktop_pos(event) - self.win.pos()

    def mouseMoveEvent(self, event):
        if self._drag is None or not (event.buttons() & Qt.MouseButton.LeftButton):
            return
        pos = self._desktop_pos(event)
        if self.win.maximized:
            # Dragging a maximized window "pulls" it back to normal size.
            ratio = event.position().x() / max(1, self.width())
            self.win.toggle_maximize()
            self._drag = QPoint(int(self.win.width() * ratio), SHADOW + TITLE_H // 2)
        self.win.move_clamped(pos - self._drag)

    def mouseReleaseEvent(self, event):
        if self._drag is not None and self._desktop_pos(event).y() <= 1 and not self.win.maximized:
            self.win.toggle_maximize()   # drop on the top edge = maximize
        self._drag = None

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.win.toggle_maximize()


class QuickWindow(QFrame):
    def __init__(self, content, manager):
        super().__init__(manager.desktop)
        self.wm = manager
        self.content = content
        self.maximized = False
        self.active = False
        self._normal = QRect()
        self._resize = None
        self.setMouseTracking(True)
        self.setStyleSheet(WINDOW_CSS)
        self.setMinimumSize(300 + 2 * SHADOW, 220 + 2 * SHADOW)

        col = QVBoxLayout(self)
        col.setSpacing(0)
        self.titlebar = TitleBar(self)
        col.addWidget(self.titlebar)
        body = QWidget(self)
        body.setCursor(Qt.CursorShape.ArrowCursor)
        inner = QVBoxLayout(body)
        inner.setContentsMargins(PAD, 0, PAD, PAD)
        inner.addWidget(content)
        col.addWidget(body, 1)
        self._apply_margins()

        self.titlebar.set_title(content.window_title())
        content.title_changed.connect(self._on_title)

    # ---- helpers -----------------------------------------------------------
    def _apply_margins(self):
        m = 1 if self.maximized else SHADOW + 1
        self.layout().setContentsMargins(m, m, m, m)

    def _on_title(self, text):
        self.titlebar.set_title(text)
        self.wm.update_button(self)

    def normal_geometry(self) -> QRect:
        return QRect(self._normal) if self.maximized else self.geometry()

    def move_clamped(self, pos: QPoint):
        work = self.wm.desktop.work_area()
        x = max(-self.width() + 140, min(pos.x(), work.right() - 140))
        y = max(-SHADOW, min(pos.y(), work.bottom() - SHADOW - TITLE_H))
        self.move(x, y)

    def set_active(self, active):
        self.active = active
        self.titlebar.set_active(active)
        self.update()

    # ---- window actions ----------------------------------------------------
    def minimize(self):
        self.wm.minimize(self)

    def close_window(self):
        self.wm.close(self)

    def toggle_maximize(self):
        if self.maximized:
            self.maximized = False
            self._apply_margins()
            self.setGeometry(self._normal)
        else:
            self._normal = self.geometry()
            self.maximized = True
            self._apply_margins()
            self.setGeometry(self.wm.desktop.work_area())
        self.titlebar.set_maximized(self.maximized)
        self.update()

    # ---- resizing by dragging the edges ------------------------------------
    def _edges(self, pos):
        if self.maximized:
            return None
        grip = SHADOW + PAD
        left = pos.x() < grip
        right = pos.x() > self.width() - grip
        top = pos.y() < SHADOW
        bottom = pos.y() > self.height() - grip
        if not (left or right or top or bottom):
            return None
        return left, right, top, bottom

    def _cursor_for(self, edges):
        if edges is None:
            return Qt.CursorShape.ArrowCursor
        left, right, top, bottom = edges
        if (left and top) or (right and bottom):
            return Qt.CursorShape.SizeFDiagCursor
        if (right and top) or (left and bottom):
            return Qt.CursorShape.SizeBDiagCursor
        if left or right:
            return Qt.CursorShape.SizeHorCursor
        return Qt.CursorShape.SizeVerCursor

    def mousePressEvent(self, event):
        edges = self._edges(event.position().toPoint())
        if edges and event.button() == Qt.MouseButton.LeftButton:
            self._resize = (edges, event.globalPosition().toPoint(), self.geometry())

    def mouseMoveEvent(self, event):
        if self._resize is None:
            self.setCursor(self._cursor_for(self._edges(event.position().toPoint())))
            return
        (left, right, top, bottom), start, geo = self._resize
        delta = event.globalPosition().toPoint() - start
        r = QRect(geo)
        min_w, min_h = self.minimumWidth(), self.minimumHeight()
        work = self.wm.desktop.work_area()
        if left:
            r.setLeft(min(r.left() + delta.x(), r.right() - min_w))
        if right:
            r.setRight(max(r.right() + delta.x(), r.left() + min_w))
        if top:
            r.setTop(max(-SHADOW, min(r.top() + delta.y(), r.bottom() - min_h)))
        if bottom:
            r.setBottom(min(max(r.bottom() + delta.y(), r.top() + min_h), work.bottom() + SHADOW))
        self.setGeometry(r)

    def mouseReleaseEvent(self, event):
        self._resize = None

    def leaveEvent(self, event):
        if self._resize is None:
            self.unsetCursor()

    # ---- painting ----------------------------------------------------------
    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self.maximized:
            p.fillRect(self.rect(), QColor("#1A1F30"))
            return
        body = QRectF(self.rect()).adjusted(SHADOW, SHADOW, -SHADOW, -SHADOW)
        p.setPen(Qt.PenStyle.NoPen)
        strength = 9 if self.active else 5
        for i in range(SHADOW, 0, -1):
            p.setBrush(QColor(0, 0, 0, strength))
            p.drawRoundedRect(body.adjusted(-i, -i + 3, i, i + 3), RADIUS + i, RADIUS + i)
        p.setPen(QColor(255, 255, 255, 45 if self.active else 22))
        p.setBrush(QColor("#1A1F30") if self.active else QColor("#181C2B"))
        p.drawRoundedRect(body.adjusted(0.5, 0.5, -0.5, -0.5), RADIUS, RADIUS)


class WindowManager(QObject):
    def __init__(self, desktop):
        super().__init__(desktop)
        self.desktop = desktop
        self.windows = []      # back-to-front order
        self.active = None
        self._buttons = {}

    def open(self, content) -> QuickWindow:
        win = QuickWindow(content, self)
        work = self.desktop.work_area()
        w, h = content.SIZE
        w = min(w + 2 * SHADOW, work.width() - 20)
        h = min(h + TITLE_H + 2 * SHADOW, work.height() - 20)
        n = len(self.windows) % 8
        x = min(140 + n * 34, max(0, work.width() - w))
        y = min(30 + n * 34, max(0, work.height() - h))
        win.setGeometry(x, y, w, h)

        btn = QToolButton(self.desktop.taskbar)
        btn.setIcon(QIcon(icon_pixmap(content.ICON, 22)))
        btn.setIconSize(QSize(22, 22))
        btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        btn.setCheckable(True)
        btn.setMaximumWidth(200)
        btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        btn.clicked.connect(lambda: self._task_clicked(win))
        self.desktop.taskbar.window_buttons.addWidget(btn)
        self._buttons[win] = btn
        self.windows.append(win)
        self.update_button(win)

        win.show()
        self.activate(win)
        return win

    def update_button(self, win):
        btn = self._buttons.get(win)
        if btn:
            title = win.content.window_title()
            short = title if len(title) <= 22 else title[:21] + "\u2026"
            btn.setText(short)
            btn.setToolTip(title)

    def _task_clicked(self, win):
        if not win.isVisible():
            self.activate(win)
        elif self.active is win:
            self.minimize(win)
        else:
            self.activate(win)

    def activate(self, win):
        if win not in self.windows:
            return
        if self.active is win and win.isVisible():
            return
        win.show()
        self.windows.remove(win)
        self.windows.append(win)
        win.raise_()
        self.desktop.taskbar.raise_()
        if self.desktop.start_menu.isVisible():
            self.desktop.start_menu.raise_()
        self.active = win
        for w in self.windows:
            w.set_active(w is win)
        focus = QApplication.focusWidget()
        if focus is None or not win.isAncestorOf(focus):
            win.content.setFocus()
        self._sync_buttons()

    def minimize(self, win):
        win.hide()
        win.set_active(False)
        if self.active is win:
            self.active = None
            self._activate_top()
        self._sync_buttons()

    def close(self, win):
        if win not in self.windows:
            return
        try:
            win.content.on_close()
        finally:
            self.windows.remove(win)
            btn = self._buttons.pop(win, None)
            if btn:
                btn.deleteLater()
            win.hide()
            win.deleteLater()
            if self.active is win:
                self.active = None
                self._activate_top()
            self._sync_buttons()

    def _activate_top(self):
        for w in reversed(self.windows):
            if w.isVisible():
                self.activate(w)
                return
        self.desktop.setFocus()

    def _sync_buttons(self):
        for w, btn in self._buttons.items():
            btn.setChecked(w is self.active and w.isVisible())

    def fit_to_screen(self):
        for w in self.windows:
            if w.maximized:
                w.setGeometry(self.desktop.work_area())
            else:
                w.move_clamped(w.pos())
