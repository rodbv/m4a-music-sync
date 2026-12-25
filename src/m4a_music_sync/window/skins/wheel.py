"""Where the controls of the M2 player are, as parts of the width and height of its body."""

import math

from PySide6.QtCore import QPointF, QRectF

WHEEL_CENTER = 0.8
WHEEL, BUTTON = 0.3, 0.16  # Radius of the wheel and of the button in its center.
MARGIN = 0.11
PROGRESS = 0.392


def wheel_center(body):
    return QPointF(body.center().x(), body.y() + body.height() * WHEEL_CENTER)


def control_at(body, point):
    """Name and value of the control at this point, or None."""
    w = body.width()
    bar = QRectF(body.x() + w * MARGIN, 0, w * (1 - 2 * MARGIN), 24)
    bar.moveCenter(QPointF(bar.center().x(), body.y() + body.height() * PROGRESS))
    if bar.contains(point):
        return "seek", (point.x() - bar.x()) / bar.width()
    away = point - wheel_center(body)
    distance = math.hypot(away.x(), away.y())
    if distance <= w * BUTTON:
        return "play", 0.0
    if distance <= w * WHEEL and abs(away.x()) > abs(away.y()):
        return "move", math.copysign(1.0, away.x())
    return None
