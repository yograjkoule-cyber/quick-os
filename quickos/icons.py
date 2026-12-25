"""All Quick OS icons are drawn in code, so no image files are needed."""

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import (QBrush, QColor, QGuiApplication, QLinearGradient,
                         QPainter, QPainterPath, QPen, QPixmap)


def _gradient(rect: QRectF, top: str, bottom: str) -> QLinearGradient:
    g = QLinearGradient(rect.topLeft(), rect.bottomRight())
    g.setColorAt(0, QColor(top))
    g.setColorAt(1, QColor(bottom))
    return g


def _tile(p: QPainter, s: float, top: str, bottom: str) -> None:
    r = QRectF(s * 0.06, s * 0.06, s * 0.88, s * 0.88)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QBrush(_gradient(r, top, bottom)))
    p.drawRoundedRect(r, s * 0.22, s * 0.22)
    # soft shine on the top half
    shine = QRectF(r.left(), r.top(), r.width(), r.height() * 0.5)
    p.setBrush(QColor(255, 255, 255, 28))
    p.drawRoundedRect(shine, s * 0.22, s * 0.22)


def _white_pen(s: float, width: float) -> QPen:
    pen = QPen(QColor("white"), s * width)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    return pen


def _paint_quick(p, s):
    _tile(p, s, "#4F8BFF", "#9B5CFF")
    p.setPen(_white_pen(s, 0.10))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawEllipse(QPointF(s * 0.48, s * 0.47), s * 0.20, s * 0.20)
    p.drawLine(QPointF(s * 0.58, s * 0.58), QPointF(s * 0.72, s * 0.72))


def _paint_notepad(p, s):
    _tile(p, s, "#FFD166", "#FF9F1C")
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("white"))
    p.drawRoundedRect(QRectF(s * 0.28, s * 0.20, s * 0.44, s * 0.58), s * 0.06, s * 0.06)
    p.setPen(QPen(QColor("#F4A52A"), s * 0.04, cap=Qt.PenCapStyle.RoundCap))
    for i in range(4):
        y = s * (0.34 + i * 0.11)
        p.drawLine(QPointF(s * 0.36, y), QPointF(s * (0.64 if i < 3 else 0.52), y))


def _paint_calculator(p, s):
    _tile(p, s, "#34D399", "#059669")
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("white"))
    p.drawRoundedRect(QRectF(s * 0.26, s * 0.20, s * 0.48, s * 0.15), s * 0.04, s * 0.04)
    p.setBrush(QColor(255, 255, 255, 220))
    for row in range(3):
        for col in range(3):
            p.drawRoundedRect(QRectF(s * (0.26 + col * 0.17), s * (0.42 + row * 0.13),
                                     s * 0.13, s * 0.10), s * 0.03, s * 0.03)


def _folder_shape(p, s, x, y, w, h, back, front):
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(back))
    p.drawRoundedRect(QRectF(x, y, w * 0.45, h * 0.30), s * 0.04, s * 0.04)
    p.drawRoundedRect(QRectF(x, y + h * 0.12, w, h * 0.88), s * 0.05, s * 0.05)
    p.setBrush(QColor(front))
    p.drawRoundedRect(QRectF(x, y + h * 0.26, w, h * 0.74), s * 0.05, s * 0.05)


def _paint_files(p, s):
    _tile(p, s, "#60A5FA", "#2563EB")
    _folder_shape(p, s, s * 0.22, s * 0.26, s * 0.56, s * 0.46, "#DBEAFE", "#FFFFFF")


def _paint_folder(p, s):
    _folder_shape(p, s, s * 0.08, s * 0.16, s * 0.84, s * 0.68, "#F59E0B", "#FBBF24")


def _paint_file(p, s):
    path = QPainterPath()
    path.moveTo(s * 0.22, s * 0.08)
    path.lineTo(s * 0.60, s * 0.08)
    path.lineTo(s * 0.80, s * 0.28)
    path.lineTo(s * 0.80, s * 0.92)
    path.lineTo(s * 0.22, s * 0.92)
    path.closeSubpath()
    p.setPen(QPen(QColor("#94A3B8"), s * 0.03))
    p.setBrush(QColor("#F8FAFC"))
    p.drawPath(path)
    p.setPen(QPen(QColor("#60A5FA"), s * 0.05, cap=Qt.PenCapStyle.RoundCap))
    for i in range(3):
        y = s * (0.46 + i * 0.13)
        p.drawLine(QPointF(s * 0.34, y), QPointF(s * 0.68, y))


def _paint_exit(p, s):
    _tile(p, s, "#F87171", "#DC2626")
    p.setPen(_white_pen(s, 0.08))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawArc(QRectF(s * 0.29, s * 0.31, s * 0.42, s * 0.42), 125 * 16, 290 * 16)
    p.drawLine(QPointF(s * 0.5, s * 0.24), QPointF(s * 0.5, s * 0.50))


def _paint_agent_talk(p, s):
    _tile(p, s, "#06B6D4", "#2563EB")
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("white"))
    p.drawRoundedRect(QRectF(s * 0.20, s * 0.24, s * 0.60, s * 0.40), s * 0.14, s * 0.14)
    tail = QPainterPath()
    tail.moveTo(s * 0.34, s * 0.62)
    tail.lineTo(s * 0.26, s * 0.78)
    tail.lineTo(s * 0.48, s * 0.62)
    tail.closeSubpath()
    p.drawPath(tail)
    p.setBrush(QColor("#2563EB"))
    for i in range(3):
        p.drawEllipse(QPointF(s * (0.36 + i * 0.14), s * 0.44), s * 0.045, s * 0.045)


def _paint_portable_agent(p, s):
    _tile(p, s, "#A855F7", "#EC4899")
    p.setPen(_white_pen(s, 0.06))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawRoundedRect(QRectF(s * 0.24, s * 0.30, s * 0.52, s * 0.40), s * 0.12, s * 0.12)
    p.drawLine(QPointF(s * 0.50, s * 0.18), QPointF(s * 0.50, s * 0.30))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("white"))
    p.drawEllipse(QPointF(s * 0.50, s * 0.17), s * 0.045, s * 0.045)
    p.drawEllipse(QPointF(s * 0.40, s * 0.49), s * 0.05, s * 0.05)
    p.drawEllipse(QPointF(s * 0.60, s * 0.49), s * 0.05, s * 0.05)
    p.drawRoundedRect(QRectF(s * 0.38, s * 0.60, s * 0.24, s * 0.045), s * 0.02, s * 0.02)


def _paint_brave(p, s):
    _tile(p, s, "#FB542B", "#D92D20")
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("white"))
    shield = QPainterPath()
    shield.moveTo(s * 0.50, s * 0.18)
    shield.lineTo(s * 0.76, s * 0.30)
    shield.lineTo(s * 0.70, s * 0.66)
    shield.lineTo(s * 0.50, s * 0.82)
    shield.lineTo(s * 0.30, s * 0.66)
    shield.lineTo(s * 0.24, s * 0.30)
    shield.closeSubpath()
    p.drawPath(shield)
    p.setBrush(QColor("#FB542B"))
    p.drawEllipse(QPointF(s * 0.42, s * 0.45), s * 0.045, s * 0.045)
    p.drawEllipse(QPointF(s * 0.58, s * 0.45), s * 0.045, s * 0.045)
    nose = QPainterPath()
    nose.moveTo(s * 0.45, s * 0.54)
    nose.lineTo(s * 0.55, s * 0.54)
    nose.lineTo(s * 0.50, s * 0.62)
    nose.closeSubpath()
    p.drawPath(nose)


def _paint_terminal(p, s):
    _tile(p, s, "#1E293B", "#0F172A")
    pen = QPen(QColor("#22C55E"), s * 0.075)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawLine(QPointF(s * 0.25, s * 0.35), QPointF(s * 0.43, s * 0.50))
    p.drawLine(QPointF(s * 0.43, s * 0.50), QPointF(s * 0.25, s * 0.65))
    p.drawLine(QPointF(s * 0.52, s * 0.65), QPointF(s * 0.74, s * 0.65))


def _paint_netsec(p, s):
    _tile(p, s, "#10B981", "#047857")
    p.setPen(_white_pen(s, 0.07))
    p.setBrush(Qt.BrushStyle.NoBrush)
    shield = QPainterPath()
    shield.moveTo(s * 0.50, s * 0.20)
    shield.lineTo(s * 0.75, s * 0.31)
    shield.lineTo(s * 0.72, s * 0.58)
    shield.lineTo(s * 0.50, s * 0.80)
    shield.lineTo(s * 0.28, s * 0.58)
    shield.lineTo(s * 0.25, s * 0.31)
    shield.closeSubpath()
    p.drawPath(shield)
    p.drawLine(QPointF(s * 0.39, s * 0.50), QPointF(s * 0.47, s * 0.58))
    p.drawLine(QPointF(s * 0.47, s * 0.58), QPointF(s * 0.63, s * 0.42))


def _paint_settings(p, s):
    _tile(p, s, "#64748B", "#334155")
    p.setPen(_white_pen(s, 0.08))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawEllipse(QPointF(s * 0.50, s * 0.50), s * 0.17, s * 0.17)
    for angle in range(0, 360, 45):
        import math
        rad = math.radians(angle)
        p.drawLine(
            QPointF(s * (0.50 + 0.22 * math.cos(rad)), s * (0.50 + 0.22 * math.sin(rad))),
            QPointF(s * (0.50 + 0.30 * math.cos(rad)), s * (0.50 + 0.30 * math.sin(rad))),
        )


def _paint_paint(p, s):
    _tile(p, s, "#F472B6", "#9333EA")
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("white"))
    p.drawEllipse(QPointF(s * 0.50, s * 0.52), s * 0.27, s * 0.24)
    p.setBrush(QColor("#F472B6"))
    p.drawEllipse(QPointF(s * 0.61, s * 0.60), s * 0.065, s * 0.065)
    for (fx, fy, hex_c) in ((0.38, 0.46, "#38BDF8"), (0.48, 0.38, "#FACC15"),
                            (0.60, 0.44, "#22C55E"), (0.42, 0.60, "#FB7185")):
        p.setBrush(QColor(hex_c))
        p.drawEllipse(QPointF(s * fx, s * fy), s * 0.045, s * 0.045)


def _paint_games(p, s):
    _tile(p, s, "#8B5CF6", "#3B82F6")
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("white"))
    p.drawRoundedRect(QRectF(s * 0.18, s * 0.34, s * 0.64, s * 0.34), s * 0.16, s * 0.16)
    p.setBrush(QColor("#3B82F6"))
    p.drawRoundedRect(QRectF(s * 0.27, s * 0.47, s * 0.16, s * 0.06), s * 0.02, s * 0.02)
    p.drawRoundedRect(QRectF(s * 0.32, s * 0.42, s * 0.06, s * 0.16), s * 0.02, s * 0.02)
    p.setBrush(QColor("#EC4899"))
    p.drawEllipse(QPointF(s * 0.66, s * 0.46), s * 0.045, s * 0.045)
    p.setBrush(QColor("#10B981"))
    p.drawEllipse(QPointF(s * 0.58, s * 0.54), s * 0.045, s * 0.045)


_PAINTERS = {
    "quick": _paint_quick,
    "notepad": _paint_notepad,
    "calculator": _paint_calculator,
    "files": _paint_files,
    "folder": _paint_folder,
    "file": _paint_file,
    "exit": _paint_exit,
    "agent_talk": _paint_agent_talk,
    "portable_agent": _paint_portable_agent,
    "brave": _paint_brave,
    "terminal": _paint_terminal,
    "netsec": _paint_netsec,
    "settings": _paint_settings,
    "paint": _paint_paint,
    "games": _paint_games,
}

_cache = {}


def icon_pixmap(kind: str, size: int, dpr: float = None) -> QPixmap:
    if dpr is None:
        screen = QGuiApplication.primaryScreen()
        dpr = screen.devicePixelRatio() if screen else 1.0
    key = (kind, size, dpr)
    if key in _cache:
        return _cache[key]
    pm = QPixmap(int(size * dpr), int(size * dpr))
    pm.setDevicePixelRatio(dpr)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    _PAINTERS.get(kind, _paint_quick)(p, float(size))
    p.end()
    _cache[key] = pm
    return pm
