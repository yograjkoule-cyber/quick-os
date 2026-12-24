"""Small helpers shared by the built-in apps."""

import re

from PyQt6.QtCore import QObject, Qt, pyqtSignal
from PyQt6.QtGui import QKeySequence, QShortcut
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton, QWidget

TEXT_EXTENSIONS = {".txt", ".md", ".log", ".py", ".json", ".csv", ".ini", ".cfg",
                   ".html", ".htm", ".css", ".js", ".xml", ".bat", ".yaml", ".yml"}

_RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)),
             *(f"LPT{i}" for i in range(1, 10))}


class _Bus(QObject):
    files_changed = pyqtSignal()


_bus = None


def bus() -> _Bus:
    """Apps use this to tell each other that files were added/changed."""
    global _bus
    if _bus is None:
        _bus = _Bus()
    return _bus


def check_name(text: str):
    """Returns (clean_name, error_message). error_message is None if OK."""
    name = text.strip().rstrip(".")
    if not name:
        return None, "Please type a name."
    if re.search(r'[\\/:*?"<>|]', name):
        return None, 'A name can\'t contain any of these: \\ / : * ? " < > |'
    if name.split(".")[0].upper() in _RESERVED:
        return None, "That name is reserved by Windows. Try another one."
    if len(name) > 120:
        return None, "That name is too long."
    return name, None


class AppBase(QWidget):
    """Every Quick OS app inherits from this."""

    title_changed = pyqtSignal(str)
    APP_ID = "app"
    TITLE = "App"
    ICON = "quick"
    SIZE = (640, 480)

    def __init__(self, shell, state=None):
        super().__init__()
        self.shell = shell

    def window_title(self) -> str:
        return self.TITLE

    def session_state(self) -> dict:
        """Saved when Quick OS closes so the window can come back next time."""
        return {}

    def on_close(self):
        """Called right before the window closes."""


class PromptBar(QFrame):
    """A small bar that slides into an app to ask a question (instead of a pop-up)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("PromptBar { background: #232941; border: 1px solid #3A4160;"
                           " border-radius: 8px; }")
        row = QHBoxLayout(self)
        row.setContentsMargins(10, 6, 6, 6)
        row.setSpacing(8)
        self.label = QLabel(self)
        self.edit = QLineEdit(self)
        self.edit.setMinimumWidth(180)
        self.ok = QPushButton("OK", self)
        self.cancel = QPushButton("Cancel", self)
        row.addWidget(self.label)
        row.addWidget(self.edit, 1)
        row.addWidget(self.ok)
        row.addWidget(self.cancel)
        self._spacer_stretch = row
        self._callback = None
        self.ok.clicked.connect(self._accept)
        self.cancel.clicked.connect(self.close_bar)
        self.edit.returnPressed.connect(self._accept)
        esc = QShortcut(QKeySequence(Qt.Key.Key_Escape), self)
        esc.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        esc.activated.connect(self.close_bar)
        self.hide()

    def ask(self, message, callback, default_text=None, ok_text="OK", danger=False):
        """callback(text) should return an error message to keep the bar open, or None."""
        self._callback = callback
        self.label.setText(message)
        self.label.setStyleSheet("")
        self.ok.setText(ok_text)
        self.ok.setStyleSheet("QPushButton { background: #C42B1C; border-color: #E0453A; }"
                              "QPushButton:hover { background: #D9392A; }" if danger else
                              "QPushButton { background: #3B6FE0; border-color: #4C8DFF; }"
                              "QPushButton:hover { background: #4C7FF0; }")
        self.edit.setVisible(default_text is not None)
        self.show()
        if default_text is not None:
            self.edit.setText(default_text)
            self.edit.setFocus()
            dot = default_text.rfind(".")
            self.edit.setSelection(0, dot if dot > 0 else len(default_text))
        else:
            self.ok.setFocus()

    def _accept(self):
        if self._callback is None:
            return
        error = self._callback(self.edit.text())
        if error:
            self.label.setText(error)
            self.label.setStyleSheet("color: #FF8A80;")
        else:
            self.close_bar()

    def close_bar(self):
        self._callback = None
        self.hide()
        if self.parentWidget():
            self.parentWidget().setFocus()
