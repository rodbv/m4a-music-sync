"""Metal concert: amplifiers, fire, moving lights and a set list on paper."""

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainterPath, QPen, QRadialGradient

from m4a_music_sync.states import State
from m4a_music_sync.window.skins.base import (
    CENTER,
    LEFT,
    LIST_LEFT,
    RIGHT,
    STATUS_HEIGHT,
    Black,
    Bold,
    Skin,
    font,
    polygon,
    text_in,
)
from m4a_music_sync.window.skins.m2 import fit_m2, paint_song_on_m2

RED, GOLD, PAPER, INK = "#d3121f", "#d9a441", "#e9e1cd", "#0b090a"
STEEL = ((0, "#ffffff"), (0.45, "#8d939c"), (0.5, "#3e434b"), (0.55, "#b9bfc8"), (1, "#f4f6f8"))


def paint_bolt(p, x, y, size):
    shape = polygon(
        (x + size * 0.55, y),
        (x, y + size * 0.6),
        (x + size * 0.32, y + size * 0.6),
        (x + size * 0.12, y + size * 1.15),
        (x + size * 0.75, y + size * 0.42),
        (x + size * 0.42, y + size * 0.42),
        (x + size * 0.85, y),
    )
    p.setPen(QPen(QColor(INK), 3))
    p.setBrush(QColor(GOLD))
    p.drawPolygon(shape)


def paint_speaker(p, center, radius):
    cone = QRadialGradient(center, radius)
    for place, color in ((0, "#4a4a50"), (0.3, "#1a1a1d"), (0.85, "#2c2c31"), (1, "#0d0d0f")):
        cone.setColorAt(place, QColor(color))
    p.setPen(QPen(QColor("#4b4b52"), 3))
    p.setBrush(cone)
    p.drawEllipse(center, radius, radius)


def paint_flame(p, x, bottom, width, height, clock):
    for part, color in ((1.0, "#e2360c"), (0.68, "#ff8a1c"), (0.38, "#ffe27a")):
        wide, tall = width * part, height * part * (0.9 + math.sin(clock * 9 + x) * 0.1)
        lean = math.sin(clock * 6 + x * 0.7) * width * 0.22
        path = QPainterPath(QPointF(x - wide / 2, bottom))
        tip = QPointF(x + lean, bottom - tall)
        path.cubicTo(
            x - wide * 0.8,
            bottom - tall * 0.5,
            x + lean * 0.2,
            bottom - tall * 0.6,
            tip.x(),
            tip.y(),
        )
        path.cubicTo(
            x + wide * 0.3,
            bottom - tall * 0.6,
            x + wide * 0.8,
            bottom - tall * 0.4,
            x + wide / 2,
            bottom,
        )
        p.setPen(Qt.PenStyle.NoPen)
        p.fillPath(path, QColor(color))


class Metal(Skin):
    name = "Metal"
    title_font = font(17, Black, True)
    detail_font = font(14, Bold)
    label_font = font(14, Black, True)
    title_color, faded_color, detail_color = "#17120f", "#8f8470", "#6b5c48"
    scroll_color = RED
    message_color = "#f1e6d0"
    capitals = True

    def style_sheet(self):
        return f"""
            QLineEdit {{ background: {INK}; color: white; border: 2px solid #6d6f76;
                         padding: 0 12px; font: 700 17px "Fira Sans" }}
            QPushButton {{ background: {RED}; color: white; border: 2px solid {INK};
                           font: italic 900 16px "Fira Sans" }}
            #small, #order, #place {{ background: #1d1c1f; color: #e6e3dc; font-size: 14px;
                                      border: 1px solid #5a5b62 }}
            #place:checked {{ background: {RED}; color: white; border-color: #ff6a5c }}
            #all {{ background: {GOLD}; color: {INK}; font-size: 14px }}
            #stop {{ background: #e6e3dc; color: {RED} }}
            QPushButton:hover, #place:hover {{ background: white; color: {INK} }}
            #small:disabled, QPushButton:disabled {{ color: #77757c }}
        """

    def paint_background(self, p, w, h):
        dark = QLinearGradient(0, 0, 0, h)
        dark.setColorAt(0, QColor("#1d0a0c"))
        dark.setColorAt(1, QColor("#0a0708"))
        p.fillRect(QRectF(0, 0, w, h), dark)
        self.paint_amplifiers(p, QRectF(10, 108, 318, h - 108 - STATUS_HEIGHT - 6))
        edge = LIST_LEFT - 12
        p.setPen(QPen(QColor("#5a5b62"), 2))
        p.setBrush(QColor("#161417"))
        p.drawPolygon(
            polygon((-4, -4), (w + 4, -4), (w + 4, 66), (edge, 66), (edge - 16, 98), (-4, 98))
        )
        p.fillRect(QRectF(0, 0, w, 4), QColor(RED))
        path = QPainterPath()
        path.addText(QPointF(20, 70), font(51, Black, True), "M4A SYNC")
        p.setPen(QPen(QColor(RED), 7))
        p.drawPath(path)
        steel = QLinearGradient(0, 32, 0, 72)
        for place, color in STEEL:
            steel.setColorAt(place, QColor(color))
        p.fillPath(path, steel)
        paint_bolt(p, 282, 24, 42)

    def paint_amplifiers(self, p, area):
        height = (area.height() - 8) / 2
        for n in range(2):
            box = QRectF(area.x(), area.y() + n * (height + 8), area.width(), height)
            p.setPen(QPen(QColor("#3b3b41"), 3))
            p.setBrush(QColor("#121114"))
            p.drawRoundedRect(box, 8, 8)
            p.setPen(QPen(QColor(GOLD), 1))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(box.adjusted(7, 7, -7, -7), 5, 5)
            radius = min(box.width(), box.height()) * 0.21
            for side in (0.24, 0.76):
                for down in (0.27, 0.74):
                    x, y = box.x() + box.width() * side, box.y() + box.height() * down
                    paint_speaker(p, QPointF(x, y), radius)

    def paint_moving(self, p, w, h):
        clock = self.view.clock
        busy = self.view.running
        p.setPen(Qt.PenStyle.NoPen)
        lamps = ((0.42, "#ff2a2a"), (0.62, "#ffb13b"), (0.82, "#ff2a2a"), (0.96, "#6a7bff"))
        for n, (place, color) in enumerate(lamps):
            x = w * place
            aim = x + math.sin(clock * (1.6 if busy else 0.5) + n * 1.7) * 200
            beam = QLinearGradient(x, 66, aim, h)
            light, end = QColor(color), QColor(color)
            light.setAlpha(80)
            end.setAlpha(0)
            beam.setColorAt(0, light)
            beam.setColorAt(1, end)
            p.setBrush(beam)
            p.drawPolygon(polygon((x - 6, 68), (x + 6, 68), (aim + 90, h), (aim - 90, h)))

    def paint_stage(self, p, area, number, name, done):
        """An amplifier knob for each stage. It turns up to the maximum."""
        p.setPen(QPen(QColor("#5a5b62"), 1))
        p.setBrush(QColor("#1a181b"))
        p.drawRoundedRect(area, 4, 4)
        center = QPointF(area.x() + 19, area.center().y())
        color = GOLD if done >= 1 else "#ff5a3c" if done else "#8d8f96"
        ring = QRectF(center.x() - 13, center.y() - 13, 26, 26)
        p.setPen(QPen(QColor(color), 2.5))
        p.drawArc(ring, 225 * 16, int(-270 * done * 16))
        p.setPen(QPen(QColor(INK), 1))
        p.setBrush(QColor("#d4d6da"))
        p.drawEllipse(center, 9.5, 9.5)
        angle = math.radians(225 - 270 * done)
        tip = QPointF(center.x() + math.cos(angle) * 9, center.y() - math.sin(angle) * 9)
        p.setPen(QPen(QColor(RED), 3))
        p.drawLine(center, tip)
        label = area.adjusted(38, 0, -8, 0)
        front = "white" if done else "#b9bbc2"
        text_in(p, label, LEFT, name, font(14, Black), front)
        if done:
            text_in(p, label, RIGHT, "OK" if done >= 1 else f"{done:.0%}", font(13, Black), color)

    def paint_player(self, p, area):
        body = fit_m2(area)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(0, 0, 0, 150))
        p.drawRoundedRect(body.adjusted(-10, -6, 10, 10), 12, 12)
        height = 120 if self.view.running else 58
        for n, x in enumerate((18, 48, 300, 330)):
            tall = height * (1 if n in (0, 3) else 0.72)
            paint_flame(p, x, area.bottom() + 20, 40, tall, self.view.clock)
        paint_song_on_m2(p, self, body, RED)

    def paint_status(self, p, area, mood):
        front = {"idle": "#f1e6d0", "busy": "white", "ok": INK}[mood]
        back = {"idle": "#1a171a", "busy": RED, "ok": GOLD}[mood]
        if mood == "busy" and int(self.view.clock * 3) % 2:
            back = "#7d0a12"
        p.fillRect(area, QColor(back))
        p.fillRect(QRectF(0, area.y(), area.width(), 4), QColor(GOLD))
        p.setPen(QPen(QColor(INK), 2))
        p.setBrush(QColor("#ff4a3a"))
        p.drawEllipse(QPointF(28, area.center().y()), 8, 8)
        return front

    def paint_row(self, p, box, track):
        now, selected = track.at_work, track is self.view.selected
        p.setPen(QPen(QColor(RED if now or selected else "#8a7d64"), 3 if now or selected else 1))
        p.setBrush(QColor("#fff6dd" if selected else "#cfc6b0" if track.faded else PAPER))
        p.drawRect(box)
        if track.state == State.DOWNLOADING:
            width = box.width() * track.fraction
            p.fillRect(QRectF(box.x(), box.y(), width, box.height()), QColor(255, 110, 40, 90))
            p.fillRect(QRectF(box.x(), box.bottom() - 5, width, 5), QColor(RED))

    def paint_number(self, p, area, number):
        text_in(p, area, CENTER, f"{number}.", font(22, Black, True), RED)

    def paint_tag(self, p, area, color):
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(color))
        p.drawPolygon(
            polygon(
                (area.x() + 8, area.y()),
                (area.right(), area.y()),
                (area.right() - 8, area.bottom()),
                (area.x(), area.bottom()),
            )
        )

    def tag_colors(self, track):
        return {
            State.FOUND: (INK, "white"),
            State.PLAYLIST: (INK, "white"),
            State.STORED: (INK, "white"),
            State.DELETED: (INK, "white"),
            State.FAILED: (RED, "white"),
            State.READY: (GOLD, INK),
            State.ON_PLAYER: (GOLD, INK),
        }.get(track.state, ("", RED if track.at_work else "#5d503e"))
