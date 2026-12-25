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


# ---- 7. Tetris -------------------------------------------------------------
class TetrisGame(QWidget):
    COLS, ROWS = 10, 18
    SHAPES = [
        ([(0, 0), (1, 0), (2, 0), (3, 0)], "#06B6D4"),
        ([(0, 0), (1, 0), (0, 1), (1, 1)], "#FACC15"),
        ([(1, 0), (0, 1), (1, 1), (2, 1)], "#A855F7"),
        ([(0, 0), (0, 1), (1, 1), (2, 1)], "#3B82F6"),
        ([(2, 0), (0, 1), (1, 1), (2, 1)], "#F97316"),
        ([(1, 0), (2, 0), (0, 1), (1, 1)], "#22C55E"),
        ([(0, 0), (1, 0), (1, 1), (2, 1)], "#EF4444"),
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._timer = QTimer(self)
        self._timer.setInterval(420)
        self._timer.timeout.connect(self._tick)
        self.best = 0
        self.reset(start=False)

    def reset(self, start=True):
        self.grid = [[None] * self.COLS for _ in range(self.ROWS)]
        self.score = 0
        self.alive = True
        self.running = start
        self._spawn()
        if start:
            self._timer.start()
            self.setFocus()
        else:
            self._timer.stop()
        self.update()

    def _spawn(self):
        cells, color = random.choice(self.SHAPES)
        self.piece = [list(c) for c in cells]
        self.color = color
        self.px, self.py = 3, 0
        if not self._valid(self.piece, self.px, self.py):
            self.alive = False
            self.running = False
            self._timer.stop()

    def _valid(self, cells, ox, oy):
        for cx, cy in cells:
            x, y = ox + cx, oy + cy
            if x < 0 or x >= self.COLS or y >= self.ROWS:
                return False
            if y >= 0 and self.grid[y][x] is not None:
                return False
        return True

    def _lock(self):
        for cx, cy in self.piece:
            x, y = self.px + cx, self.py + cy
            if 0 <= y < self.ROWS and 0 <= x < self.COLS:
                self.grid[y][x] = self.color
        kept = [row for row in self.grid if any(c is None for c in row)]
        cleared = self.ROWS - len(kept)
        if cleared:
            self.score += cleared * 100
            self.best = max(self.best, self.score)
            self.grid = [[None] * self.COLS for _ in range(cleared)] + kept
        self._spawn()

    def _tick(self):
        if not self.alive:
            return
        if self._valid(self.piece, self.px, self.py + 1):
            self.py += 1
        else:
            self._lock()
        self.update()

    def keyPressEvent(self, event):
        k = event.key()
        if k == Qt.Key.Key_Space:
            if not self.running:
                self.reset(start=True)
                return
            while self._valid(self.piece, self.px, self.py + 1):
                self.py += 1
            self._lock()
            self.update()
            return
        if not self.running or not self.alive:
            super().keyPressEvent(event)
            return
        if k in (Qt.Key.Key_Left, Qt.Key.Key_A) and self._valid(self.piece, self.px - 1, self.py):
            self.px -= 1
        elif k in (Qt.Key.Key_Right, Qt.Key.Key_D) and self._valid(self.piece, self.px + 1, self.py):
            self.px += 1
        elif k in (Qt.Key.Key_Down, Qt.Key.Key_S):
            self._tick()
            return
        elif k in (Qt.Key.Key_Up, Qt.Key.Key_W):
            rot = [[-cy, cx] for cx, cy in self.piece]
            mx, my = min(c[0] for c in rot), min(c[1] for c in rot)
            rot = [[cx - mx, cy - my] for cx, cy in rot]
            if self._valid(rot, self.px, self.py):
                self.piece = rot
        self.update()

    def mousePressEvent(self, event):
        self.setFocus()
        if not self.running:
            self.reset(start=True)

    def paintEvent(self, event):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#090D16"))
        w, h = self.width(), self.height()
        p.setPen(QColor("#E6E9F2"))
        f = QFont("Segoe UI")
        f.setPixelSize(13)
        f.setBold(True)
        p.setFont(f)
        p.drawText(10, 22, f"Score: {self.score}   Best: {self.best}   (Arrows/WASD, Up=Rotate, Space=Drop)")
        cell = min((w - 40) / self.COLS, (h - 44) / self.ROWS)
        ox = (w - cell * self.COLS) / 2
        oy = 34
        p.fillRect(QRectF(ox, oy, cell * self.COLS, cell * self.ROWS), QColor("#111827"))
        for r in range(self.ROWS):
            for c in range(self.COLS):
                if self.grid[r][c]:
                    p.fillRect(QRectF(ox + c * cell + 1, oy + r * cell + 1, cell - 2, cell - 2), QColor(self.grid[r][c]))
        if self.alive:
            for cx, cy in self.piece:
                p.fillRect(QRectF(ox + (self.px + cx) * cell + 1, oy + (self.py + cy) * cell + 1, cell - 2, cell - 2), QColor(self.color))
        if not self.alive:
            p.fillRect(self.rect(), QColor(0, 0, 0, 160))
            p.setPen(QColor("#F87171"))
            f.setPixelSize(26)
            p.setFont(f)
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, f"GAME OVER\nScore: {self.score}\nPress Space to restart")
        elif not self.running:
            p.setPen(QColor("#38BDF8"))
            f.setPixelSize(18)
            p.setFont(f)
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Click here & press Space to start Tetris!")


# ---- 8. Brick Breaker ------------------------------------------------------
class BrickBreakerGame(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._timer = QTimer(self)
        self._timer.setInterval(20)
        self._timer.timeout.connect(self._tick)
        self._keys = set()
        self.reset(start=False)

    def reset(self, start=True):
        self.paddle_x = 0.5
        self.bx, self.by = 0.5, 0.72
        self.vx, self.vy = 0.009, -0.011
        self.score = 0
        self.alive = True
        self.won = False
        self.running = start
        colors = ("#EF4444", "#F97316", "#FACC15", "#22C55E", "#38BDF8")
        self.bricks = [(c, r, colors[r]) for r in range(5) for c in range(8)]
        if start:
            self._timer.start()
            self.setFocus()
        else:
            self._timer.stop()
        self.update()

    def _tick(self):
        if not self.alive or self.won:
            return
        if Qt.Key.Key_Left in self._keys or Qt.Key.Key_A in self._keys:
            self.paddle_x = max(0.10, self.paddle_x - 0.022)
        if Qt.Key.Key_Right in self._keys or Qt.Key.Key_D in self._keys:
            self.paddle_x = min(0.90, self.paddle_x + 0.022)
        self.bx += self.vx
        self.by += self.vy
        if self.bx <= 0.02 or self.bx >= 0.98:
            self.vx = -self.vx
        if self.by <= 0.08:
            self.vy = abs(self.vy)
        if 0.88 <= self.by <= 0.93 and abs(self.bx - self.paddle_x) <= 0.11:
            self.vy = -abs(self.vy)
            self.vx += (self.bx - self.paddle_x) * 0.04
            self.vx = max(-0.018, min(0.018, self.vx))
        if self.by > 1.02:
            self.alive = False
            self.running = False
            self._timer.stop()
        kept = []
        hit = False
        for c, r, col in self.bricks:
            rx = 0.05 + c * 0.112
            ry = 0.13 + r * 0.065
            if not hit and rx <= self.bx <= rx + 0.10 and ry <= self.by <= ry + 0.05:
                hit = True
                self.vy = -self.vy
                self.score += 20
            else:
                kept.append((c, r, col))
        self.bricks = kept
        if not self.bricks:
            self.won = True
            self.running = False
            self._timer.stop()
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
        p.fillRect(self.rect(), QColor("#090D16"))
        p.setPen(QColor("#E6E9F2"))
        f = QFont("Segoe UI")
        f.setPixelSize(13)
        f.setBold(True)
        p.setFont(f)
        p.drawText(10, 22, f"Score: {self.score}   (Left/Right or A/D, Space to restart)")
        p.setPen(Qt.PenStyle.NoPen)
        for c, r, col in self.bricks:
            p.setBrush(QColor(col))
            p.drawRoundedRect(QRectF((0.05 + c * 0.112) * w, (0.13 + r * 0.065) * h, 0.10 * w, 0.05 * h), 5, 5)
        p.setBrush(QColor("#38BDF8"))
        p.drawRoundedRect(QRectF((self.paddle_x - 0.10) * w, 0.90 * h, 0.20 * w, 12), 6, 6)
        p.setBrush(QColor("white"))
        p.drawEllipse(QRectF(self.bx * w - 7, self.by * h - 7, 14, 14))
        if not self.alive or self.won:
            p.fillRect(self.rect(), QColor(0, 0, 0, 160))
            p.setPen(QColor("#4ADE80" if self.won else "#F87171"))
            f.setPixelSize(26)
            p.setFont(f)
            msg = "YOU WIN! 🎉" if self.won else "GAME OVER"
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, f"{msg}\nScore: {self.score}\nPress Space to play again")
        elif not self.running:
            p.setPen(QColor("#38BDF8"))
            f.setPixelSize(18)
            p.setFont(f)
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Click here & press Space to start Brick Breaker!")


# ---- 9. Pong vs AI ---------------------------------------------------------
class PongGame(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._timer = QTimer(self)
        self._timer.setInterval(20)
        self._timer.timeout.connect(self._tick)
        self._keys = set()
        self.reset(start=False)

    def reset(self, start=True):
        self.py, self.ai_y = 0.5, 0.5
        self.bx, self.by = 0.5, 0.5
        self.vx, self.vy = 0.012, 0.008
        self.p_score, self.ai_score = 0, 0
        self.running = start
        if start:
            self._timer.start()
            self.setFocus()
        else:
            self._timer.stop()
        self.update()

    def _tick(self):
        if Qt.Key.Key_Up in self._keys or Qt.Key.Key_W in self._keys:
            self.py = max(0.14, self.py - 0.025)
        if Qt.Key.Key_Down in self._keys or Qt.Key.Key_S in self._keys:
            self.py = min(0.88, self.py + 0.025)
        if self.ai_y < self.by - 0.02:
            self.ai_y = min(0.88, self.ai_y + 0.014)
        elif self.ai_y > self.by + 0.02:
            self.ai_y = max(0.14, self.ai_y - 0.014)
        self.bx += self.vx
        self.by += self.vy
        if self.by <= 0.08 or self.by >= 0.96:
            self.vy = -self.vy
        if self.bx <= 0.06 and abs(self.by - self.py) <= 0.12:
            self.vx = abs(self.vx) * 1.03
        if self.bx >= 0.94 and abs(self.by - self.ai_y) <= 0.12:
            self.vx = -abs(self.vx) * 1.03
        if self.bx < 0:
            self.ai_score += 1
            self.bx, self.by, self.vx = 0.5, 0.5, 0.012
        elif self.bx > 1:
            self.p_score += 1
            self.bx, self.by, self.vx = 0.5, 0.5, -0.012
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
        p.fillRect(self.rect(), QColor("#090D16"))
        p.setPen(QColor("#E6E9F2"))
        f = QFont("Segoe UI")
        f.setPixelSize(14)
        f.setBold(True)
        p.setFont(f)
        p.drawText(10, 22, f"You: {self.p_score}    AI: {self.ai_score}    (Up/Down or W/S, Space to restart)")
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#38BDF8"))
        p.drawRoundedRect(QRectF(0.03 * w, (self.py - 0.10) * h, 12, 0.20 * h), 5, 5)
        p.setBrush(QColor("#FB7185"))
        p.drawRoundedRect(QRectF(0.95 * w, (self.ai_y - 0.10) * h, 12, 0.20 * h), 5, 5)
        p.setBrush(QColor("white"))
        p.drawEllipse(QRectF(self.bx * w - 8, self.by * h - 8, 16, 16))
        if not self.running:
            p.setPen(QColor("#38BDF8"))
            f.setPixelSize(18)
            p.setFont(f)
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Click here & press Space to start Pong!")


# ---- 10. Flappy Neon -------------------------------------------------------
class FlappyNeonGame(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._timer = QTimer(self)
        self._timer.setInterval(25)
        self._timer.timeout.connect(self._tick)
        self.best = 0
        self.reset(start=False)

    def reset(self, start=True):
        self.by = 0.5
        self.vy = 0.0
        self.pipes = [[0.9, random.uniform(0.28, 0.70), False]]
        self.score = 0
        self.alive = True
        self.running = start
        if start:
            self._timer.start()
            self.setFocus()
        else:
            self._timer.stop()
        self.update()

    def _flap(self):
        if not self.running or not self.alive:
            self.reset(start=True)
        self.vy = -0.020

    def _tick(self):
        if not self.alive:
            return
        self.vy += 0.0014
        self.by += self.vy
        if self.by < 0.05 or self.by > 0.96:
            self.alive = False
            self.running = False
            self._timer.stop()
        for pipe in self.pipes:
            pipe[0] -= 0.009
            if not pipe[2] and pipe[0] < 0.24:
                pipe[2] = True
                self.score += 1
                self.best = max(self.best, self.score)
            if abs(pipe[0] - 0.24) < 0.045 and abs(self.by - pipe[1]) > 0.13:
                self.alive = False
                self.running = False
                self._timer.stop()
        if self.pipes[-1][0] < 0.62:
            self.pipes.append([1.05, random.uniform(0.28, 0.70), False])
        self.pipes = [p for p in self.pipes if p[0] > -0.1]
        self.update()

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Space, Qt.Key.Key_Up, Qt.Key.Key_W):
            self._flap()

    def mousePressEvent(self, event):
        self.setFocus()
        self._flap()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        p.fillRect(self.rect(), QColor("#070B18"))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#22C55E"))
        for px, gap_y, _ in self.pipes:
            top_h = max(0.0, (gap_y - 0.14) * h)
            bot_y = (gap_y + 0.14) * h
            p.drawRoundedRect(QRectF(px * w - 22, 0, 44, top_h), 6, 6)
            p.drawRoundedRect(QRectF(px * w - 22, bot_y, 44, h - bot_y), 6, 6)
        p.setBrush(QColor("#FACC15"))
        p.drawEllipse(QRectF(0.24 * w - 13, self.by * h - 13, 26, 26))
        p.setPen(QColor("#E6E9F2"))
        f = QFont("Segoe UI")
        f.setPixelSize(14)
        f.setBold(True)
        p.setFont(f)
        p.drawText(10, 22, f"Score: {self.score}   Best: {self.best}   (Click or Space to fly)")
        if not self.alive:
            p.fillRect(self.rect(), QColor(0, 0, 0, 160))
            p.setPen(QColor("#F87171"))
            f.setPixelSize(26)
            p.setFont(f)
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, f"CRASHED!\nScore: {self.score}\nClick or press Space to fly again")
        elif not self.running:
            p.setPen(QColor("#38BDF8"))
            f.setPixelSize(18)
            p.setFont(f)
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Click or press Space to launch Flappy Neon!")


# ---- Free & Legal Open-Source & Free-to-Play PC Games Directory ------------
class FreeGamesTab(QWidget):
    CATALOG = [
        ("Warframe", "100% Free-to-Play AAA sci-fi action & co-op shooter (Official PC Launcher / Steam).", "https://www.warframe.com/download"),
        ("Luanti (Minetest)", "100% Free & Open-Source 3D block-building sandbox game (like Minecraft).", "https://www.luanti.org/downloads/"),
        ("SuperTuxKart", "Free open-source 3D kart racing game with tracks & multiplayer.", "https://supertuxkart.net/Download"),
        ("0 A.D.", "Free open-source 3D ancient warfare real-time strategy game.", "https://play0ad.com/download/"),
        ("OpenTTD", "Free open-source transport & city tycoon simulation game.", "https://www.openttd.org/downloads/openttd-releases/latest"),
        ("itch.io Free Games", "Thousands of free indie PC games you can legally download or play.", "https://itch.io/games/free"),
    ]
    WARFRAME_PATHS = (
        r"%LOCALAPPDATA%\Warframe\Downloaded\Public\Tools\Launcher.exe",
        r"C:\Program Files (x86)\Steam\steamapps\common\Warframe\Tools\Launcher.exe",
        r"C:\Program Files\Epic Games\Warframe\Tools\Launcher.exe",
    )

    def __init__(self, shell, parent=None):
        super().__init__(parent)
        self.shell = shell
        col = QVBoxLayout(self)
        col.setContentsMargins(16, 14, 16, 14)
        col.setSpacing(10)
        hdr = QLabel("100% Free & Legal PC Games", self)
        hdr.setStyleSheet("font-size: 18px; font-weight: 700; color: #F0F3FA;")
        col.addWidget(hdr)
        sub = QLabel("Launch installed games directly, or open the official free download page inside Brave:", self)
        sub.setStyleSheet("color: #AAB2C4; font-size: 13px;")
        col.addWidget(sub)
        for name, desc, url in self.CATALOG:
            row = QHBoxLayout()
            lbl = QLabel(f"<b>{name}</b><br><span style='color:#AAB2C4; font-size:12px'>{desc}</span>", self)
            lbl.setWordWrap(True)
            row.addWidget(lbl, 1)
            if name == "Warframe":
                play_btn = QPushButton("Play Warframe", self)
                play_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
                play_btn.setStyleSheet("QPushButton { background: #10B981; border-color: #34D399; font-weight: 600; }")
                play_btn.clicked.connect(self._launch_warframe)
                row.addWidget(play_btn)
            btn = QPushButton("Official Free Download", self)
            btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            btn.setStyleSheet("QPushButton { background: #3B6FE0; border-color: #4C8DFF; }")
            btn.clicked.connect(lambda _=False, u=url: self._open(u))
            row.addWidget(btn)
            col.addLayout(row)
        self.info_lbl = QLabel("", self)
        self.info_lbl.setStyleSheet("color: #FBBF24; font-size: 12px;")
        col.addWidget(self.info_lbl)
        col.addStretch(1)

    def _launch_warframe(self):
        import os
        import subprocess
        from pathlib import Path
        for raw in self.WARFRAME_PATHS:
            p = Path(os.path.expandvars(raw))
            if p.is_file():
                subprocess.Popen([str(p)], cwd=str(p.parent))
                self.info_lbl.setText(f"Launched Warframe: {p}")
                return
        self.info_lbl.setText("Warframe is not installed on this PC yet — opening official free download page...")
        self._open("https://www.warframe.com/download")

    def _open(self, url: str):
        win = self.shell.open_app("brave")
        if win is not None and hasattr(win.content, "url_input"):
            win.content.url_input.setText(url)
            win.content._open_url()


# ---- Arcade Window ---------------------------------------------------------
class GamesApp(AppBase):
    APP_ID = "games"
    TITLE = "Quick Games"
    ICON = "games"
    SIZE = (860, 580)

    def __init__(self, shell, state=None):
        super().__init__(shell, state)
        col = QVBoxLayout(self)
        col.setContentsMargins(0, 4, 0, 0)
        self.tabs = QTabWidget(self)
        self.tabs.setStyleSheet("""
            QTabWidget::pane { border: 1px solid #2A3047; border-radius: 8px; background: #141826; }
            QTabBar::tab { background: #1F2538; color: #AAB2C4; padding: 7px 11px;
                           border-top-left-radius: 8px; border-top-right-radius: 8px; margin-right: 2px; font-size: 12px; }
            QTabBar::tab:selected { background: #3B6FE0; color: white; font-weight: 700; }
        """)
        self.snake = SnakeGame(self)
        self.g2048 = Game2048(self)
        self.dodger = SpaceDodgerGame(self)
        self.tetris = TetrisGame(self)
        self.breaker = BrickBreakerGame(self)
        self.pong = PongGame(self)
        self.flappy = FlappyNeonGame(self)
        self.ttt = TicTacToeGame(self)
        self.memory = MemoryMatchGame(self)
        self.reaction = ReactionGame(self)
        self.free_hub = FreeGamesTab(shell, self)

        self.tabs.addTab(self.snake, "🐍 Snake")
        self.tabs.addTab(self.tetris, "🧱 Tetris")
        self.tabs.addTab(self.breaker, "🏓 Breaker")
        self.tabs.addTab(self.g2048, "🔢 2048")
        self.tabs.addTab(self.dodger, "🚀 Dodger")
        self.tabs.addTab(self.flappy, "⚡ Flappy")
        self.tabs.addTab(self.pong, "🎾 Pong")
        self.tabs.addTab(self.ttt, "❌⭕ TTT")
        self.tabs.addTab(self.memory, "🃏 Memory")
        self.tabs.addTab(self.reaction, "⏱️ Speed")
        self.tabs.addTab(self.free_hub, "🌐 Free PC Games")
        col.addWidget(self.tabs, 1)
