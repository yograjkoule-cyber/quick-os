"""Calculator: click the buttons or use your keyboard."""

from decimal import Decimal, DivisionByZero, InvalidOperation, getcontext

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QGridLayout, QLabel, QPushButton, QSizePolicy, QVBoxLayout

from .common import AppBase

getcontext().prec = 28

SYMBOLS = {"+": "+", "-": "\u2212", "*": "\u00D7", "/": "\u00F7"}

CALC_CSS = """
QPushButton { font-size: 20px; border-radius: 10px; background: #252B40; border: 1px solid #2E3550; }
QPushButton:hover { background: #2F3650; }
QPushButton:pressed { background: #39415E; }
QPushButton[role="op"] { background: #2E3654; color: #8FB4FF; font-size: 22px; }
QPushButton[role="fn"] { background: #2A3047; color: #C9CFDF; font-size: 17px; }
QPushButton[role="clear"] { background: #2A3047; color: #FF8A80; font-size: 17px; }
QPushButton[role="eq"] { background: #3B6FE0; color: white; border-color: #4C8DFF; font-size: 24px; }
QPushButton[role="eq"]:hover { background: #4C7FF0; }
"""


def fmt(value: Decimal) -> str:
    if value == 0:
        return "0"
    text = format(value.normalize(), "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    if len(text.replace("-", "").replace(".", "")) > 15:
        text = f"{float(value):.12g}"
    return text


class CalculatorEngine:
    """The math part, kept separate from the buttons so it is easy to test."""

    def __init__(self):
        self.clear()

    def clear(self):
        self.entry = "0"
        self.acc = None
        self.op = None
        self.fresh = True
        self.expression = ""
        self.error = False

    def _check_error(self):
        if self.error:
            self.clear()

    def digit(self, d: str):
        self._check_error()
        if self.fresh:
            self.entry = "0"
            self.fresh = False
            if self.op is None:
                self.expression = ""
        if d == ".":
            if "." not in self.entry:
                self.entry += "."
        elif self.entry == "0":
            self.entry = d
        elif self.entry == "-0":
            self.entry = "-" + d
        elif len(self.entry.replace("-", "").replace(".", "")) < 15:
            self.entry += d

    def _compute(self, a: Decimal, op: str, b: Decimal) -> Decimal:
        if op == "+":
            return a + b
        if op == "-":
            return a - b
        if op == "*":
            return a * b
        if b == 0:
            raise DivisionByZero
        return a / b

    def _fail(self, message):
        self.clear()
        self.entry = message
        self.error = True

    def operator(self, op: str):
        self._check_error()
        try:
            value = Decimal(self.entry)
            if self.op is not None and not self.fresh:
                self.acc = self._compute(self.acc, self.op, value)
            elif self.op is None:
                self.acc = value
        except (DivisionByZero, InvalidOperation):
            self._fail("Can't divide by zero")
            return
        self.op = op
        self.fresh = True
        self.entry = fmt(self.acc)
        self.expression = f"{fmt(self.acc)} {SYMBOLS[op]}"

    def equals(self):
        self._check_error()
        if self.op is None:
            return
        try:
            value = Decimal(self.entry)
            result = self._compute(self.acc, self.op, value)
        except (DivisionByZero, InvalidOperation):
            self._fail("Can't divide by zero")
            return
        self.expression = f"{fmt(self.acc)} {SYMBOLS[self.op]} {fmt(value)} ="
        self.entry = fmt(result)
        self.acc = None
        self.op = None
        self.fresh = True

    def backspace(self):
        self._check_error()
        if self.fresh:
            return
        self.entry = self.entry[:-1]
        if self.entry in ("", "-"):
            self.entry = "0"

    def negate(self):
        self._check_error()
        if self.entry == "0":
            return
        self.entry = self.entry[1:] if self.entry.startswith("-") else "-" + self.entry
        if self.fresh and self.op is None:
            self.fresh = False

    def percent(self):
        self._check_error()
        value = Decimal(self.entry)
        if self.acc is not None and self.op in ("+", "-"):
            value = self.acc * value / 100
        else:
            value = value / 100
        self.entry = fmt(value)
        self.fresh = False


class Calculator(AppBase):
    APP_ID = "calculator"
    TITLE = "Calculator"
    ICON = "calculator"
    SIZE = (340, 500)

    LAYOUT = [
        [("C", "clear"), ("\u232B", "fn"), ("%", "fn"), ("\u00F7", "op")],
        [("7", "num"), ("8", "num"), ("9", "num"), ("\u00D7", "op")],
        [("4", "num"), ("5", "num"), ("6", "num"), ("\u2212", "op")],
        [("1", "num"), ("2", "num"), ("3", "num"), ("+", "op")],
        [("\u00B1", "fn"), ("0", "num"), (".", "num"), ("=", "eq")],
    ]

    def __init__(self, shell, state=None):
        super().__init__(shell, state)
        self.engine = CalculatorEngine()
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setStyleSheet(CALC_CSS)

        col = QVBoxLayout(self)
        col.setContentsMargins(2, 6, 2, 2)
        col.setSpacing(4)
        self.expr_label = QLabel("", self)
        self.expr_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.expr_label.setStyleSheet("color: #8A92AA; font-size: 15px; padding-right: 6px;")
        self.value_label = QLabel("0", self)
        self.value_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.value_label.setMinimumHeight(64)
        col.addWidget(self.expr_label)
        col.addWidget(self.value_label)

        grid = QGridLayout()
        grid.setSpacing(6)
        self.buttons = {}
        for r, row in enumerate(self.LAYOUT):
            for c, (label, role) in enumerate(row):
                b = QPushButton(label, self)
                b.setProperty("role", role)
                b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
                b.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
                b.setMinimumSize(56, 48)
                b.clicked.connect(lambda _=False, key=label: self.press(key))
                grid.addWidget(b, r, c)
                self.buttons[label] = b
        col.addLayout(grid, 1)
        if state and state.get("display"):
            try:
                self.engine.entry = fmt(Decimal(str(state["display"])))
            except (InvalidOperation, ValueError):
                pass
        self._refresh()

    def press(self, key: str):
        e = self.engine
        if key in "0123456789.":
            e.digit(key)
        elif key in ("+", "\u2212", "\u00D7", "\u00F7"):
            e.operator({"+": "+", "\u2212": "-", "\u00D7": "*", "\u00F7": "/"}[key])
        elif key == "=":
            e.equals()
        elif key == "C":
            e.clear()
        elif key == "\u232B":
            e.backspace()
        elif key == "\u00B1":
            e.negate()
        elif key == "%":
            e.percent()
        self._refresh()

    def _refresh(self):
        text = self.engine.entry
        size = 44 if len(text) <= 10 else 34 if len(text) <= 14 else 26
        self.value_label.setStyleSheet(f"color: #F0F3FA; font-size: {size}px; font-weight: 600;"
                                       " padding-right: 6px;")
        self.value_label.setText(text)
        self.expr_label.setText(self.engine.expression)

    def keyPressEvent(self, event):
        key, text = event.key(), event.text()
        mapping = {"*": "\u00D7", "x": "\u00D7", "X": "\u00D7", "/": "\u00F7",
                   "-": "\u2212", "+": "+", "=": "=", "%": "%", ",": "."}
        if text and text in "0123456789.":
            self.press(text)
        elif text in mapping and text:
            self.press(mapping[text])
        elif key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.press("=")
        elif key == Qt.Key.Key_Backspace:
            self.press("\u232B")
        elif key in (Qt.Key.Key_Escape, Qt.Key.Key_Delete):
            self.press("C")
        else:
            super().keyPressEvent(event)

    def session_state(self):
        return {"display": self.engine.entry if not self.engine.error else "0"}
