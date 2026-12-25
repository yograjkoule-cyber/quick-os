"""25 static wallpapers + 6 animated live wallpapers for Quick OS."""

import math
import random

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPen, QPixmap, QRadialGradient

# 25 rich static wallpapers: name -> (top_left_hex, bottom_right_hex, ((fx, fy, fr, (r,g,b,a)), ...))
STATIC_WALLPAPERS = {
    "Midnight Nebula": ("#0F172A", "#1E1B4B", ((0.18, 0.30, 0.55, (59, 130, 246, 150)), (0.82, 0.22, 0.50, (168, 85, 247, 140)), (0.62, 0.95, 0.55, (20, 184, 166, 110)))),
    "Cyber Matrix": ("#040D08", "#071E14", ((0.20, 0.25, 0.55, (16, 185, 129, 130)), (0.80, 0.75, 0.55, (6, 182, 212, 110)), (0.55, 0.15, 0.40, (34, 197, 94, 90)))),
    "Ocean Aurora": ("#081629", "#0F2942", ((0.15, 0.20, 0.55, (14, 165, 233, 145)), (0.85, 0.35, 0.50, (45, 212, 191, 130)), (0.45, 0.90, 0.50, (99, 102, 241, 110)))),
    "Sunset Ember": ("#1C0F1E", "#2D1224", ((0.20, 0.30, 0.55, (249, 115, 22, 140)), (0.80, 0.25, 0.50, (236, 72, 153, 135)), (0.55, 0.90, 0.50, (168, 85, 247, 110)))),
    "Deep Space": ("#030712", "#0F172A", ((0.30, 0.20, 0.50, (79, 70, 229, 130)), (0.75, 0.80, 0.50, (14, 165, 233, 115)))),
    "Neon Tokyo": ("#140826", "#090D1E", ((0.22, 0.35, 0.50, (236, 72, 153, 160)), (0.78, 0.65, 0.55, (6, 182, 212, 150)))),
    "Emerald Forest": ("#051A12", "#0D2E20", ((0.25, 0.25, 0.55, (34, 197, 94, 130)), (0.80, 0.80, 0.55, (16, 185, 129, 120)))),
    "Crimson Dawn": ("#1F0910", "#3B0D18", ((0.30, 0.25, 0.55, (239, 68, 68, 145)), (0.78, 0.78, 0.50, (249, 115, 22, 125)))),
    "Arctic Ice": ("#0A192F", "#172A45", ((0.20, 0.20, 0.60, (125, 211, 252, 130)), (0.80, 0.85, 0.55, (56, 189, 248, 120)))),
    "Solar Flare": ("#1F1006", "#381808", ((0.28, 0.30, 0.55, (245, 158, 11, 155)), (0.78, 0.75, 0.50, (239, 68, 68, 135)))),
    "Obsidian Gold": ("#0C0A09", "#1C1917", ((0.25, 0.25, 0.50, (234, 179, 8, 125)), (0.78, 0.75, 0.50, (217, 119, 6, 105)))),
    "Royal Velvet": ("#160B2E", "#2E1065", ((0.22, 0.28, 0.55, (168, 85, 247, 150)), (0.78, 0.78, 0.50, (192, 132, 252, 115)))),
    "Mint Breeze": ("#062022", "#0E3438", ((0.20, 0.30, 0.55, (52, 211, 153, 140)), (0.80, 0.70, 0.55, (45, 212, 191, 130)))),
    "Cobalt Storm": ("#0B1120", "#172554", ((0.25, 0.20, 0.55, (37, 99, 235, 155)), (0.80, 0.80, 0.55, (96, 165, 250, 120)))),
    "Sakura Night": ("#1B0E1E", "#2D1433", ((0.22, 0.30, 0.55, (244, 114, 182, 145)), (0.78, 0.75, 0.50, (192, 132, 252, 125)))),
    "Volcanic Ash": ("#121214", "#241616", ((0.30, 0.70, 0.55, (234, 88, 12, 135)), (0.75, 0.25, 0.50, (220, 38, 38, 115)))),
    "Electric Indigo": ("#0D0A2E", "#1E1B4B", ((0.20, 0.25, 0.55, (99, 102, 241, 160)), (0.82, 0.78, 0.55, (56, 189, 248, 130)))),
    "Tropical Lagoon": ("#041C24", "#083344", ((0.22, 0.30, 0.55, (6, 182, 212, 155)), (0.80, 0.75, 0.55, (16, 185, 129, 135)))),
    "Amethyst Dusk": ("#180C24", "#2B1238", ((0.25, 0.25, 0.55, (192, 38, 211, 140)), (0.78, 0.78, 0.55, (99, 102, 241, 130)))),
    "Carbon Stealth": ("#090B10", "#141824", ((0.25, 0.25, 0.50, (71, 85, 105, 125)), (0.80, 0.80, 0.50, (51, 65, 85, 115)))),
    "Amber Horizon": ("#1A1109", "#2E1C0D", ((0.25, 0.35, 0.55, (251, 191, 36, 135)), (0.78, 0.70, 0.55, (249, 115, 22, 120)))),
    "Glacier Mint": ("#071A21", "#0F2F38", ((0.20, 0.25, 0.55, (103, 232, 249, 130)), (0.80, 0.80, 0.55, (110, 231, 183, 120)))),
    "Magenta Pulse": ("#1F0824", "#360C33", ((0.25, 0.25, 0.55, (217, 70, 239, 150)), (0.78, 0.78, 0.50, (244, 63, 94, 135)))),
    "Nordic Fjord": ("#0E1726", "#1C2940", ((0.20, 0.30, 0.55, (56, 189, 248, 125)), (0.80, 0.75, 0.50, (129, 140, 248, 120)))),
    "Cosmic Rose": ("#1A0A1A", "#2E1029", ((0.22, 0.25, 0.55, (251, 113, 133, 145)), (0.78, 0.78, 0.55, (168, 85, 247, 135)))),
}

LIVE_WALLPAPERS = (
    "Live: Matrix Rain",
    "Live: Starfield Warp",
    "Live: Aurora Waves",
    "Live: Cyber Grid",
    "Live: Floating Orbs",
    "Live: Neon Rain",
)

ALL_WALLPAPERS = list(STATIC_WALLPAPERS.keys()) + list(LIVE_WALLPAPERS)


def is_live(name: str) -> bool:
    return name in LIVE_WALLPAPERS


def render_static(name: str, w: int, h: int) -> QPixmap:
    w, h = max(1, w), max(1, h)
    pm = QPixmap(w, h)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    c1, c2, blobs = STATIC_WALLPAPERS.get(name, STATIC_WALLPAPERS["Midnight Nebula"])
    base = QLinearGradient(0, 0, w, h)
    base.setColorAt(0, QColor(c1))
    base.setColorAt(1, QColor(c2))
    p.fillRect(0, 0, w, h, base)
    for (fx, fy, fr, rgba) in blobs:
        color = QColor(*rgba)
        g = QRadialGradient(QPointF(w * fx, h * fy), max(w, h) * fr)
        g.setColorAt(0, color)
        transparent = QColor(color)
        transparent.setAlpha(0)
        g.setColorAt(1, transparent)
        p.fillRect(0, 0, w, h, g)
    p.end()
    return pm


class LiveWallpaperEngine:
    """Smooth, lightweight procedural live wallpapers rendered via QPainter."""

    def __init__(self):
        self.t = 0.0
        self._rng = random.Random(42)
        self._matrix_cols = [self._rng.uniform(0, 40) for _ in range(90)]
        self._matrix_speeds = [self._rng.uniform(0.35, 0.95) for _ in range(90)]
        self._stars = [(self._rng.uniform(-1, 1), self._rng.uniform(-1, 1), self._rng.uniform(0.1, 1.0))
                       for _ in range(140)]
        self._orbs = [(self._rng.uniform(0.1, 0.9), self._rng.uniform(0.1, 0.9),
                       self._rng.uniform(0.08, 0.22), self._rng.uniform(0.3, 1.0),
                       self._rng.choice([(59, 130, 246), (168, 85, 247), (20, 184, 166), (236, 72, 153)]))
                      for _ in range(9)]
        self._drops = [(self._rng.uniform(0, 1), self._rng.uniform(0, 1),
                        self._rng.uniform(0.012, 0.028), self._rng.uniform(14, 34))
                       for _ in range(95)]
        self._matrix_font = QFont("Consolas")
        self._matrix_font.setPixelSize(16)
        self._matrix_font.setBold(True)
        self._chars = "01QUICKOS789ABCDEF#$%"

    def step(self, dt: float = 0.033):
        self.t += dt
        for i in range(len(self._matrix_cols)):
            self._matrix_cols[i] = (self._matrix_cols[i] + self._matrix_speeds[i]) % 45.0
        for i, (sx, sy, sz) in enumerate(self._stars):
            sz -= 0.012
            if sz <= 0.04:
                sx = self._rng.uniform(-1, 1)
                sy = self._rng.uniform(-1, 1)
                sz = 1.0
            self._stars[i] = (sx, sy, sz)
        for i, (rx, ry, spd, length) in enumerate(self._drops):
            ry += spd
            if ry > 1.1:
                ry = -0.1
                rx = self._rng.uniform(0, 1)
            self._drops[i] = (rx, ry, spd, length)

    def paint(self, p: QPainter, name: str, w: int, h: int):
        if name == "Live: Matrix Rain":
            self._paint_matrix(p, w, h)
        elif name == "Live: Starfield Warp":
            self._paint_starfield(p, w, h)
        elif name == "Live: Aurora Waves":
            self._paint_aurora(p, w, h)
        elif name == "Live: Cyber Grid":
            self._paint_cyber_grid(p, w, h)
        elif name == "Live: Floating Orbs":
            self._paint_orbs(p, w, h)
        elif name == "Live: Neon Rain":
            self._paint_neon_rain(p, w, h)

    def _paint_matrix(self, p: QPainter, w: int, h: int):
        p.fillRect(0, 0, w, h, QColor("#040B07"))
        p.setFont(self._matrix_font)
        col_w = max(18, w // 64)
        n_cols = min(len(self._matrix_cols), (w // col_w) + 1)
        for c in range(n_cols):
            head_row = int(self._matrix_cols[c])
            x = c * col_w + 4
            for trail in range(12):
                row = head_row - trail
                y = row * 22
                if y < -20 or y > h + 20:
                    continue
                alpha = max(25, 255 - trail * 21)
                color = QColor(180, 255, 200, alpha) if trail == 0 else QColor(34, 197, 94, alpha)
                p.setPen(color)
                ch = self._chars[(c * 7 + row * 3 + int(self.t * 4)) % len(self._chars)]
                p.drawText(x, y, ch)

    def _paint_starfield(self, p: QPainter, w: int, h: int):
        bg = QLinearGradient(0, 0, w, h)
        bg.setColorAt(0, QColor("#030612"))
        bg.setColorAt(1, QColor("#0D1330"))
        p.fillRect(0, 0, w, h, bg)
        cx, cy = w / 2.0, h / 2.0
        for sx, sy, sz in self._stars:
            px = cx + (sx / sz) * (w * 0.45)
            py = cy + (sy / sz) * (h * 0.45)
            if 0 <= px <= w and 0 <= py <= h:
                size = max(1.2, (1.0 - sz) * 4.2)
                alpha = int(min(255, (1.0 - sz) * 280))
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(210, 230, 255, alpha))
                p.drawEllipse(QPointF(px, py), size, size)

    def _paint_aurora(self, p: QPainter, w: int, h: int):
        bg = QLinearGradient(0, 0, 0, h)
        bg.setColorAt(0, QColor("#040B1A"))
        bg.setColorAt(1, QColor("#0A1F2E"))
        p.fillRect(0, 0, w, h, bg)
        bands = [
            (0.28, (34, 211, 238, 90), 1.0, 0.0),
            (0.45, (16, 185, 129, 85), 1.3, 1.8),
            (0.60, (168, 85, 247, 75), 0.8, 3.4),
        ]
        for base_y, rgba, freq, phase in bands:
            for x in range(0, w, 28):
                nx = x / max(1, w)
                cy = h * base_y + math.sin(nx * 5.0 * freq + self.t * 1.1 + phase) * (h * 0.10)
                g = QRadialGradient(QPointF(x, cy), h * 0.22)
                g.setColorAt(0, QColor(*rgba))
                g.setColorAt(1, QColor(rgba[0], rgba[1], rgba[2], 0))
                p.fillRect(int(x - h * 0.22), int(cy - h * 0.22), int(h * 0.44), int(h * 0.44), g)

    def _paint_cyber_grid(self, p: QPainter, w: int, h: int):
        bg = QLinearGradient(0, 0, 0, h)
        bg.setColorAt(0, QColor("#0B0620"))
        bg.setColorAt(0.52, QColor("#280B3B"))
        bg.setColorAt(1, QColor("#080B1A"))
        p.fillRect(0, 0, w, h, bg)
        horizon = h * 0.52
        # Glowing synthwave sun
        sun_r = min(w, h) * 0.16
        sun_g = QLinearGradient(0, horizon - sun_r * 1.4, 0, horizon)
        sun_g.setColorAt(0, QColor("#FDE047"))
        sun_g.setColorAt(0.5, QColor("#FB7185"))
        sun_g.setColorAt(1, QColor("#C026D3"))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(sun_g)
        p.drawEllipse(QPointF(w / 2.0, horizon - sun_r * 0.35), sun_r, sun_r)
        p.fillRect(0, int(horizon), w, int(h - horizon), QColor("#0A0618"))
        # Perspective grid
        p.setPen(QPen(QColor(236, 72, 153, 150), 1.5))
        cx = w / 2.0
        for i in range(-12, 13):
            p.drawLine(QPointF(cx + i * (w * 0.03), horizon), QPointF(cx + i * (w * 0.16), h))
        offset = (self.t * 0.5) % 1.0
        p.setPen(QPen(QColor(56, 189, 248, 145), 1.5))
        for i in range(1, 14):
            frac = ((i + offset) / 14.0) ** 2
            y = horizon + frac * (h - horizon)
            p.drawLine(QPointF(0, y), QPointF(w, y))

    def _paint_orbs(self, p: QPainter, w: int, h: int):
        bg = QLinearGradient(0, 0, w, h)
        bg.setColorAt(0, QColor("#0B1120"))
        bg.setColorAt(1, QColor("#1A1333"))
        p.fillRect(0, 0, w, h, bg)
        for idx, (ox, oy, rad, spd, rgb) in enumerate(self._orbs):
            cx = (ox + math.sin(self.t * spd * 0.5 + idx) * 0.08) * w
            cy = (oy + math.cos(self.t * spd * 0.4 + idx * 1.7) * 0.08) * h
            r = max(w, h) * rad
            g = QRadialGradient(QPointF(cx, cy), r)
            g.setColorAt(0, QColor(rgb[0], rgb[1], rgb[2], 140))
            g.setColorAt(1, QColor(rgb[0], rgb[1], rgb[2], 0))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(g)
            p.drawEllipse(QPointF(cx, cy), r, r)

    def _paint_neon_rain(self, p: QPainter, w: int, h: int):
        bg = QLinearGradient(0, 0, 0, h)
        bg.setColorAt(0, QColor("#070B19"))
        bg.setColorAt(1, QColor("#141933"))
        p.fillRect(0, 0, w, h, bg)
        for i, (rx, ry, _spd, length) in enumerate(self._drops):
            x = rx * w
            y = ry * h
            color = QColor(56, 189, 248, 170) if i % 2 == 0 else QColor(232, 121, 249, 150)
            p.setPen(QPen(color, 1.8))
            p.drawLine(QPointF(x, y), QPointF(x - 3, y + length))


def preview_pixmap(name: str, w: int = 160, h: int = 92) -> QPixmap:
    if not is_live(name):
        return render_static(name, w, h)
    pm = QPixmap(w, h)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    eng = LiveWallpaperEngine()
    eng.t = 2.4
    eng.paint(p, name, w, h)
    # "LIVE" pill badge
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(239, 68, 68, 220))
    p.drawRoundedRect(QRectF(w - 44, 6, 38, 18), 5, 5)
    p.setPen(QColor("white"))
    f = QFont("Segoe UI")
    f.setPixelSize(10)
    f.setBold(True)
    p.setFont(f)
    p.drawText(QRectF(w - 44, 6, 38, 18), Qt.AlignmentFlag.AlignCenter, "LIVE")
    p.end()
    return pm
