"""Draw packaging/icon.ico: the wheel of the player on a yellow square."""

import os
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter, QPolygonF

app = QGuiApplication([])
image = QImage(256, 256, QImage.Format.Format_ARGB32)
image.fill(Qt.GlobalColor.transparent)
p = QPainter(image)
p.setRenderHint(QPainter.RenderHint.Antialiasing)
p.setPen(Qt.PenStyle.NoPen)
p.setBrush(QColor("#fcee0a"))
p.drawRoundedRect(QRectF(4, 4, 248, 248), 44, 44)
center = QPointF(128, 128)
for radius, color in ((100, "#08080c"), (52, "#fcee0a")):
    p.setBrush(QColor(color))
    p.drawEllipse(center, radius, radius)
p.setBrush(QColor("#08080c"))
p.drawPolygon(QPolygonF([QPointF(112, 100), QPointF(158, 128), QPointF(112, 156)]))
p.end()
assert image.save(str(Path(__file__).parent / "icon.ico"))
