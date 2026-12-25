"""Quick Games Arcade: 6 built-in playable games inside Quick OS!

Games included:
  1. Snake (Arrow keys / WASD)
  2. 2048 Puzzle (Arrow keys / WASD)
  3. Space Dodger (Left / Right arrows or A / D)
  4. Tic-Tac-Toe (vs AI)
  5. Memory Match (4x4 card flip)
  6. Reaction Speed Test
"""

import random
import time

from PyQt6.QtCore import QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QFont, QPainter
from PyQt6.QtWidgets import (QGridLayout, QHBoxLayout, QLabel, QPushButton, QTabWidget,
                             QVBoxLayout, QWidget)

from .common import AppBase


# ---- 1. Snake --------------------------------------------------------------
class SnakeGame(QWidget):
    COLS, ROWS = 24, 16

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._timer = QTimer(self)
        self._timer.setInterval(120)
        self._timer.timeout.connect(self._tick)
        self.best = 0
        self.reset(start=False)

    def reset(self, start=True):
        self.snake = [(10, 8), (9, 8), (8, 8)]
        self.direction = (1, 0)
        self.pending = (1, 0)
        self.score = 0
        self.alive = True
        self.running = start
        self._spawn_food()
        if start:
            self._timer.start()
            self.setFocus()
        else:
            self._timer.stop()
        self.update()

    def _spawn_food(self):
        free = [(x, y) for x in range(self.COLS) for y in range(self.ROWS) if (x, y) not in self.snake]
        self.food = random.choice(free) if free else (0, 0)

    def _tick(self):
        if not self.alive:
            self._timer.stop()
            return
        self.direction = self.pending
        hx, hy = self.snake[0]
        nx, ny = hx + self.direction[0], hy + self.direction[1]
        if nx < 0 or nx >= self.COLS or ny < 0 or ny >= self.ROWS or (nx, ny) in self.snake:
            self.alive = False
            self.running = False
            self._timer.stop()
            self.update()
            return
        self.snake.insert(0, (nx, ny))
        if (nx, ny) == self.food:
            self.score += 10
            self.best = max(self.best, self.score)
            self._spawn_food()
        else:
            self.snake.pop()
        self.update()

    def keyPressEvent(self, event):
        k = event.key()
        moves = {
            Qt.Key.Key_Up: (0, -1), Qt.Key.Key_W: (0, -1),
            Qt.Key.Key_Down: (0, 1), Qt.Key.Key_S: (0, 1),
            Qt.Key.Key_Left: (-1, 0), Qt.Key.Key_A: (-1, 0),
            Qt.Key.Key_Right: (1, 0), Qt.Key.Key_D: (1, 0),
        }
        if k in moves:
            dx, dy = moves[k]
            if (dx + self.direction[0], dy + self.direction[1]) != (0, 0):
                self.pending = (dx, dy)
            if not self.running and self.alive:
                self.running = True
                self._timer.start()
        elif k == Qt.Key.Key_Space:
            self.reset(start=True)
        else:
            super().keyPressEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        p.fillRect(self.rect(), QColor("#090D16"))
        cw = w / self.COLS
        ch = (h - 32) / self.ROWS
        # Score header
        p.setPen(QColor("#E6E9F2"))
        f = QFont("Segoe UI")
        f.setPixelSize(13)
        f.setBold(True)
        p.setFont(f)
        p.drawText(10, 22, f"Score: {self.score}    Best: {self.best}    (Arrows/WASD to move, Space to restart)")
        # Food
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#FB7185"))
        fx, fy = self.food
        p.drawEllipse(QRectF(fx * cw + 3, 32 + fy * ch + 3, cw - 6, ch - 6))
        # Snake
        for idx, (sx, sy) in enumerate(self.snake):
            p.setBrush(QColor("#4ADE80") if idx == 0 else QColor("#22C55E"))
            p.drawRoundedRect(QRectF(sx * cw + 2, 32 + sy * ch + 2, cw - 4, ch - 4), 5, 5)
        if not self.alive:
            p.setBrush(QColor(0, 0, 0, 170))
            p.fillRect(self.rect(), QColor(0, 0, 0, 160))
            p.setPen(QColor("#F87171"))
            f.setPixelSize(28)
            p.setFont(f)
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, f"GAME OVER\nScore: {self.score}\nPress Space to play again")
        elif not self.running:
            p.setPen(QColor("#38BDF8"))
            f.setPixelSize(18)
            p.setFont(f)
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Click here & press Space or Arrow Keys to start Snake!")

    def mousePressEvent(self, event):
        self.setFocus()
        if not self.running:
            self.reset(start=True)


# ---- 2. 2048 ---------------------------------------------------------------
class Game2048(QWidget):
    TILE_COLORS = {
        0: "#1B2236", 2: "#334155", 4: "#3B4A6B", 8: "#F59E0B", 16: "#EA580C",
        32: "#EF4444", 64: "#DC2626", 128: "#10B981", 256: "#06B6D4",
        512: "#3B82F6", 1024: "#8B5CF6", 2048: "#EC4899",
    }

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        col = QVBoxLayout(self)
        col.setContentsMargins(12, 8, 12, 8)
        top = QHBoxLayout()
        self.score_lbl = QLabel("Score: 0", self)
        self.score_lbl.setStyleSheet("font-size: 16px; font-weight: 700; color: #38BDF8;")
        rst = QPushButton("New Game", self)
        rst.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        rst.clicked.connect(self.reset)
        top.addWidget(self.score_lbl)
        top.addStretch(1)
        top.addWidget(QLabel("Use Arrow Keys / WASD", self))
        top.addWidget(rst)
        col.addLayout(top)

        self.cells = [[None] * 4 for _ in range(4)]
        grid = QGridLayout()
        grid.setSpacing(8)
        for r in range(4):
            for c in range(4):
                lbl = QLabel("", self)
                lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
                lbl.setMinimumSize(82, 74)
                grid.addWidget(lbl, r, c)
                self.cells[r][c] = lbl
        col.addLayout(grid, 1)
        self.reset()

    def reset(self):
        self.board = [[0] * 4 for _ in range(4)]
        self.score = 0
        self._add_tile()
        self._add_tile()
        self._render()
        self.setFocus()

    def _add_tile(self):
        empty = [(r, c) for r in range(4) for c in range(4) if self.board[r][c] == 0]
        if empty:
            r, c = random.choice(empty)
            self.board[r][c] = 4 if random.random() < 0.1 else 2

    def _slide(self, line):
        nums = [x for x in line if x]
        out = []
        i = 0
        while i < len(nums):
            if i + 1 < len(nums) and nums[i] == nums[i + 1]:
                val = nums[i] * 2
                self.score += val
                out.append(val)
                i += 2
            else:
                out.append(nums[i])
                i += 1
        return out + [0] * (4 - len(out))

    def move_dir(self, d: str):
        before = [row[:] for row in self.board]
        if d == "left":
            self.board = [self._slide(row) for row in self.board]
        elif d == "right":
            self.board = [self._slide(row[::-1])[::-1] for row in self.board]
        elif d == "up":
            cols = [self._slide([self.board[r][c] for r in range(4)]) for c in range(4)]
            self.board = [[cols[c][r] for c in range(4)] for r in range(4)]
        elif d == "down":
            cols = [self._slide([self.board[r][c] for r in range(3, -1, -1)])[::-1] for c in range(4)]
            self.board = [[cols[c][r] for c in range(4)] for r in range(4)]
        if self.board != before:
            self._add_tile()
            self._render()

    def _render(self):
        self.score_lbl.setText(f"Score: {self.score}")
        for r in range(4):
            for c in range(4):
                v = self.board[r][c]
                bg = self.TILE_COLORS.get(v, "#F43F5E")
                self.cells[r][c].setText("" if v == 0 else str(v))
                self.cells[r][c].setStyleSheet(
                    f"background: {bg}; color: white; font-size: 24px; font-weight: 700; border-radius: 10px;"
                )

    def keyPressEvent(self, event):
        m = {
            Qt.Key.Key_Left: "left", Qt.Key.Key_A: "left",
            Qt.Key.Key_Right: "right", Qt.Key.Key_D: "right",
            Qt.Key.Key_Up: "up", Qt.Key.Key_W: "up",
            Qt.Key.Key_Down: "down", Qt.Key.Key_S: "down",
        }
        if event.key() in m:
            self.move_dir(m[event.key()])
        else:
            super().keyPressEvent(event)

    def mousePressEvent(self, event):
        self.setFocus()


# ---- 3. Space Dodger -------------------------------------------------------
class SpaceDodgerGame(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._timer = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self._tick)
        self._keys = set()
        self.best = 0
        self.reset(start=False)

    def reset(self, start=True):
        self.ship_x = 0.5
        self.meteors = []
        self.score = 0
        self.alive = True
        self.running = start
        self._spawn_cd = 0
        if start:
            self._timer.start()
            self.setFocus()
        else:
            self._timer.stop()
        self.update()

    def _tick(self):
        if not self.alive:
            self._timer.stop()
            return
        if Qt.Key.Key_Left in self._keys or Qt.Key.Key_A in self._keys:
            self.ship_x = max(0.06, self.ship_x - 0.025)
        if Qt.Key.Key_Right in self._keys or Qt.Key.Key_D in self._keys:
            self.ship_x = min(0.94, self.ship_x + 0.025)
        self._spawn_cd -= 1
        if self._spawn_cd <= 0:
            self.meteors.append([random.uniform(0.05, 0.95), -0.04, random.uniform(0.012, 0.022)])
            self._spawn_cd = max(6, 18 - self.score // 120)
        kept = []
        for m in self.meteors:
            m[1] += m[2]
            if abs(m[0] - self.ship_x) < 0.055 and abs(m[1] - 0.88) < 0.065:
                self.alive = False
                self.running = False
                self._timer.stop()
                break
            if m[1] < 1.08:
                kept.append(m)
            else:
                self.score += 5
                self.best = max(self.best, self.score)
        self.meteors = kept
        self.update()

    def keyPressEvent(self, event):
        self._keys.add(event.key())
        if event.key() == Qt.Key.Key_Space:
            self.reset(start=True)

    def keyReleaseEvent(self, event):
        self._keys.discard(event.key())

    def mousePressEvent(self, event):
        self.setFocus()
        if not self.running:
            self.reset(start=True)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        p.fillRect(self.rect(), QColor("#050814"))
        p.setPen(QColor("#E6E9F2"))
        f = QFont("Segoe UI")
        f.setPixelSize(13)
        f.setBold(True)
        p.setFont(f)
        p.drawText(10, 22, f"Score: {self.score}    Best: {self.best}    (Left/Right or A/D to dodge, Space to restart)")
        # Meteors
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#F97316"))
        for mx, my, _ in self.meteors:
            p.drawEllipse(QRectF(mx * w - 13, my * h - 13, 26, 26))
        # Ship
        sx, sy = self.ship_x * w, 0.88 * h
        p.setBrush(QColor("#38BDF8"))
        p.drawRoundedRect(QRectF(sx - 18, sy - 10, 36, 20), 8, 8)
        if not self.alive:
            p.fillRect(self.rect(), QColor(0, 0, 0, 160))
            p.setPen(QColor("#F87171"))
            f.setPixelSize(26)
            p.setFont(f)
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, f"CRASHED!\nScore: {self.score}\nPress Space to fly again")
        elif not self.running:
            p.setPen(QColor("#38BDF8"))
            f.setPixelSize(18)
            p.setFont(f)
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Click here & press Space to launch Space Dodger!")


# ---- 4. Tic-Tac-Toe vs AI --------------------------------------------------
class TicTacToeGame(QWidget):
    WINS = ((0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6), (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6))

    def __init__(self, parent=None):
        super().__init__(parent)
        col = QVBoxLayout(self)
        col.setContentsMargins(16, 12, 16, 12)
        top = QHBoxLayout()
        self.status = QLabel("Your turn (X)", self)
        self.status.setStyleSheet("font-size: 16px; font-weight: 700; color: #38BDF8;")
        rst = QPushButton("Reset", self)
        rst.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        rst.clicked.connect(self.reset)
        top.addWidget(self.status)
        top.addStretch(1)
        top.addWidget(rst)
        col.addLayout(top)

        grid = QGridLayout()
        grid.setSpacing(8)
        self.btns = []
        for i in range(9):
            b = QPushButton("", self)
            b.setMinimumSize(96, 86)
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            b.setStyleSheet("font-size: 34px; font-weight: 700; background: #1E253B; border-radius: 10px;")
            b.clicked.connect(lambda _=False, idx=i: self._play(idx))
            grid.addWidget(b, i // 3, i % 3)
            self.btns.append(b)
        col.addLayout(grid, 1)
        self.reset()

    def reset(self):
        self.cells = [""] * 9
        self.done = False
        for b in self.btns:
            b.setText("")
            b.setEnabled(True)
        self.status.setText("Your turn (X)")

    def _winner(self):
        for a, b, c in self.WINS:
            if self.cells[a] and self.cells[a] == self.cells[b] == self.cells[c]:
                return self.cells[a]
        return "Draw" if all(self.cells) else None

    def _play(self, idx: int):
        if self.done or self.cells[idx]:
            return
        self.cells[idx] = "X"
        self.btns[idx].setText("X")
        w = self._winner()
        if w:
            self._finish(w)
            return
        # Simple smart AI: win if possible, block X, else pick center/random
        empty = [i for i, v in enumerate(self.cells) if not v]
        pick = None
        for mark in ("O", "X"):
            for i in empty:
                self.cells[i] = mark
                if self._winner() == mark:
                    pick = i
                self.cells[i] = ""
                if pick is not None:
                    break
            if pick is not None:
                break
        if pick is None:
            pick = 4 if 4 in empty else random.choice(empty)
        self.cells[pick] = "O"
        self.btns[pick].setText("O")
        w = self._winner()
        if w:
            self._finish(w)

    def _finish(self, w: str):
        self.done = True
        self.status.setText("It's a Draw!" if w == "Draw" else ("You Win! 🎉" if w == "X" else "AI Wins!"))


# ---- 5. Memory Match -------------------------------------------------------
class MemoryMatchGame(QWidget):
    SYMBOLS = ["🚀", "⚡", "🔥", "💎", "🌙", "🎯", "🎮", "🛡️"]

    def __init__(self, parent=None):
        super().__init__(parent)
        col = QVBoxLayout(self)
        col.setContentsMargins(16, 10, 16, 10)
        top = QHBoxLayout()
        self.info = QLabel("Moves: 0", self)
        self.info.setStyleSheet("font-size: 15px; font-weight: 700; color: #34D399;")
        rst = QPushButton("Shuffle", self)
        rst.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        rst.clicked.connect(self.reset)
        top.addWidget(self.info)
        top.addStretch(1)
        top.addWidget(rst)
        col.addLayout(top)

        grid = QGridLayout()
        grid.setSpacing(8)
        self.btns = []
        for i in range(16):
            b = QPushButton("?", self)
            b.setMinimumSize(72, 66)
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            b.setStyleSheet("font-size: 26px; background: #232B45; border-radius: 10px;")
            b.clicked.connect(lambda _=False, idx=i: self._flip(idx))
            grid.addWidget(b, i // 4, i % 4)
            self.btns.append(b)
        col.addLayout(grid, 1)
        self.reset()

    def reset(self):
        self.cards = self.SYMBOLS * 2
        random.shuffle(self.cards)
        self.matched = set()
        self.open_idx = []
        self.moves = 0
        self._locked = False
        for b in self.btns:
            b.setText("?")
            b.setEnabled(True)
        self.info.setText("Moves: 0  —  Match all 8 pairs!")

    def _flip(self, idx: int):
        if self._locked or idx in self.matched or idx in self.open_idx:
            return
        self.btns[idx].setText(self.cards[idx])
        self.open_idx.append(idx)
        if len(self.open_idx) == 2:
            self.moves += 1
            a, b = self.open_idx
            if self.cards[a] == self.cards[b]:
                self.matched.update((a, b))
                self.open_idx.clear()
                if len(self.matched) == 16:
                    self.info.setText(f"You matched all 8 pairs in {self.moves} moves! 🎉")
                else:
                    self.info.setText(f"Moves: {self.moves}  ·  Pairs: {len(self.matched)//2}/8")
            else:
                self._locked = True
                self.info.setText(f"Moves: {self.moves}")
                QTimer.singleShot(650, self._hide_pair)

    def _hide_pair(self):
        for i in self.open_idx:
            self.btns[i].setText("?")
        self.open_idx.clear()
        self._locked = False


# ---- 6. Reaction Speed Test ------------------------------------------------
class ReactionGame(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        col = QVBoxLayout(self)
        col.setContentsMargins(20, 20, 20, 20)
        self.best_ms = None
        self.state = "idle"
        self._go_time = 0.0
        self._wait_timer = QTimer(self)
        self._wait_timer.setSingleShot(True)
        self._wait_timer.timeout.connect(self._go_green)

        self.pad = QPushButton("Click to Start Reaction Test", self)
        self.pad.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.pad.setMinimumHeight(280)
        self.pad.clicked.connect(self._clicked)
        col.addWidget(self.pad, 1)
        self._style("#1E293B", "Click to Start Reaction Test")

    def _style(self, bg: str, text: str):
        self.pad.setText(text)
        self.pad.setStyleSheet(
            f"QPushButton {{ background: {bg}; color: white; font-size: 22px; font-weight: 700;"
            " border-radius: 14px; border: none; }"
        )

    def _clicked(self):
        if self.state in ("idle", "result"):
            self.state = "waiting"
            self._style("#B91C1C", "Wait for GREEN...")
            self._wait_timer.start(random.randint(1400, 3800))
        elif self.state == "waiting":
            self._wait_timer.stop()
            self.state = "result"
            self._style("#D97706", "Too early! Click to try again.")
        elif self.state == "go":
            ms = int((time.perf_counter() - self._go_time) * 1000)
            self.best_ms = ms if self.best_ms is None else min(self.best_ms, ms)
            self.state = "result"
            self._style("#2563EB", f"{ms} ms!\nBest: {self.best_ms} ms\n\nClick to play again")

    def _go_green(self):
        self.state = "go"
        self._go_time = time.perf_counter()
        self._style("#16A34A", "CLICK NOW!")


# ---- Arcade Window ---------------------------------------------------------
class GamesApp(AppBase):
    APP_ID = "games"
    TITLE = "Quick Games"
    ICON = "games"
    SIZE = (780, 560)

    def __init__(self, shell, state=None):
        super().__init__(shell, state)
        col = QVBoxLayout(self)
        col.setContentsMargins(0, 4, 0, 0)
        self.tabs = QTabWidget(self)
        self.tabs.setStyleSheet("""
            QTabWidget::pane { border: 1px solid #2A3047; border-radius: 8px; background: #141826; }
            QTabBar::tab { background: #1F2538; color: #AAB2C4; padding: 8px 14px;
                           border-top-left-radius: 8px; border-top-right-radius: 8px; margin-right: 3px; }
            QTabBar::tab:selected { background: #3B6FE0; color: white; font-weight: 700; }
        """)
        self.snake = SnakeGame(self)
        self.g2048 = Game2048(self)
        self.dodger = SpaceDodgerGame(self)
        self.ttt = TicTacToeGame(self)
        self.memory = MemoryMatchGame(self)
        self.reaction = ReactionGame(self)

        self.tabs.addTab(self.snake, "🐍 Snake")
        self.tabs.addTab(self.g2048, "🔢 2048")
        self.tabs.addTab(self.dodger, "🚀 Space Dodger")
        self.tabs.addTab(self.ttt, "❌⭕ Tic-Tac-Toe")
        self.tabs.addTab(self.memory, "🃏 Memory")
        self.tabs.addTab(self.reaction, "⚡ Reaction")
        col.addWidget(self.tabs, 1)
