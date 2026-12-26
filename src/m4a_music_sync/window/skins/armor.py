"""Powered armor: red and gold plates, a glowing reactor and rings of light."""

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainterPath, QPen, QRadialGradient

from m4a_music_sync.states import State
from m4a_music_sync.window.skins.base import (
    CENTER,
    LEFT,
    LIST_LEFT,
    RIGHT,
    Black,
    Bold,
    Skin,
    font,
    polygon,
    text,
    text_in,
)
from m4a_music_sync.window.skins.m2 import fit_m2, paint_song_on_m2

RED, WINE, GOLD, LIGHT, INK = "#b3141c", "#5a0a10", "#f2b63c", "#8be9ff", "#0c0608"


def plate(area, corner):
    """Rectangle with its four corners cut."""
    x, y, right, bottom = area.x(), area.y(), area.right(), area.bottom()
    return polygon(
        (x + corner, y),
        (right - corner, y),
        (right, y + corner),
        (right, bottom - corner),
        (right - corner, bottom),
        (x + corner, bottom),
        (x, bottom - corner),
        (x, y + corner),
    )


def metal(area, light, dark):
    shine = QLinearGradient(area.topLeft(), area.bottomLeft())
    shine.setColorAt(0, QColor(light))
    shine.setColorAt(1, QColor(dark))
    return shine


def paint_reactor(p, center, radius, power=1.0):
    glow = QRadialGradient(center, radius * 1.7)
    glow.setColorAt(0, QColor(139, 233, 255, int(190 * power)))
    glow.setColorAt(1, QColor(139, 233, 255, 0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(glow)
    p.drawEllipse(center, radius * 1.7, radius * 1.7)
    p.setBrush(QColor("#10222a"))
    p.setPen(QPen(QColor(LIGHT), radius * 0.12))
    p.drawEllipse(center, radius, radius)
    ring = QRectF(0, 0, radius * 1.4, radius * 1.4)
    ring.moveCenter(center)
    p.setPen(QPen(QColor("#d9f8ff"), radius * 0.2, c=Qt.PenCapStyle.FlatCap))
    for n in range(10):
        p.drawArc(ring, n * 36 * 16, 25 * 16)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("white"))
    p.drawEllipse(center, radius * 0.36, radius * 0.36)


class Armor(Skin):
    name = "Armadura"
    title_font = font(17, Bold)
    detail_font = font(14, Bold)
    label_font = font(14, Black)
    status_font = font(30, Black)
    detail_color, faded_color = "#d9a9a0", "#94706c"
    scroll_color = GOLD
    message_color = LIGHT
    capitals = True

    def style_sheet(self):
        return f"""
            QLineEdit {{ background: {INK}; color: {LIGHT}; border: 2px solid {GOLD};
                         border-radius: 6px; padding: 0 12px; font: 700 17px "Fira Sans" }}
            QPushButton {{ background: {GOLD}; color: {INK}; border: 2px solid #ffe29a;
                           border-radius: 6px; font: 900 16px "Fira Sans" }}
            #small, #order, #place {{ background: #22090c; color: {GOLD}; font-size: 14px;
                                      border: 1px solid #8a5a22 }}
            #place:checked {{ background: {LIGHT}; color: {INK}; border-color: white }}
            #all {{ font-size: 14px }}
            #stop {{ background: {INK}; color: {LIGHT}; border-color: {LIGHT} }}
            QPushButton:hover, #place:hover {{ background: white; color: {RED} }}
            #small:disabled, QPushButton:disabled {{ color: #7a5a3a }}
        """

    def paint_background(self, p, w, h):
        background = QRadialGradient(QPointF(174, h * 0.5), w)
        background.setColorAt(0, QColor("#14303c"))
        background.setColorAt(0.45, QColor("#150b10"))
        background.setColorAt(1, QColor("#0a0507"))
        p.fillRect(QRectF(0, 0, w, h), background)
        p.setPen(QPen(QColor(139, 233, 255, 16), 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        for row, y in enumerate(range(100, h, 33)):
            for x in range(19 * (row % 2), w, 38):
                sides = [(n * 60 + 30) * math.pi / 180 for n in range(6)]
                p.drawPolygon(
                    polygon(*((x + math.cos(a) * 21, y + math.sin(a) * 21) for a in sides))
                )
        edge = LIST_LEFT - 12
        area = QRectF(0, 0, w, 98)
        p.setPen(QPen(QColor(GOLD), 3))
        p.setBrush(metal(area, "#d8222b", WINE))
        p.drawPolygon(
            polygon((-4, -4), (w + 4, -4), (w + 4, 66), (edge, 66), (edge - 30, 98), (-4, 98))
        )
        p.setPen(QPen(QColor(0, 0, 0, 90), 2))
        p.drawLine(QPointF(edge - 18, 0), QPointF(edge - 18, 66))
        p.drawLine(QPointF(0, 78), QPointF(edge - 14, 78))
        text(p, 22, 60, "M4A SYNC", font(46, Black), "#ffe29a", 232)

    def paint_moving(self, p, w, h):
        paint_reactor(p, QPointF(290, 40), 21, 0.7 + math.sin(self.view.clock * 2) * 0.3)

    def paint_stage(self, p, area, number, name, done):
        color = LIGHT if done >= 1 else GOLD if done else "#8a5a22"
        shape = plate(area.adjusted(1, 1, -1, -1), 7)
        p.setPen(QPen(QColor(color), 2))
        p.setBrush(QColor("#1b080b"))
        p.drawPolygon(shape)
        if done:
            path = QPainterPath()
            path.addPolygon(shape)
            p.save()
            p.setClipPath(path)
            filled = QRectF(area.x(), area.y(), area.width() * done, area.height())
            p.fillRect(filled, QColor("#1f5a6c" if done >= 1 else RED))
            p.restore()
        label = area.adjusted(12, 0, -12, 0)
        front = "white" if done else "#d9a9a0"
        text_in(p, label, LEFT, name, font(15, Black), front)
        if done:
            text_in(p, label, RIGHT, "OK" if done >= 1 else f"{done:.0%}", font(15, Black), front)

    def paint_player(self, p, area):
        center, clock = area.center(), self.view.clock
        speed = 60 if self.view.running else 12
        p.setBrush(Qt.BrushStyle.NoBrush)
        for radius, width, pieces, turn in ((146, 3, 3, 1), (134, 8, 5, -1), (120, 2, 9, 1.6)):
            ring = QRectF(0, 0, radius * 2, radius * 2)
            ring.moveCenter(center)
            p.setPen(QPen(QColor(139, 233, 255, 150), width, c=Qt.PenCapStyle.FlatCap))
            step = 360 / pieces
            for n in range(pieces):
                p.drawArc(ring, int((clock * speed * turn + n * step) * 16), int(step * 0.7 * 16))
        body = fit_m2(area)
        for side in (-1, 1):
            x = center.x() + side * (body.width() / 2 + 2)
            for y, height in ((area.y() + 20, 90), (area.bottom() - 110, 90)):
                shape = polygon(
                    (x, y),
                    (x + side * 26, y + 16),
                    (x + side * 26, y + height - 16),
                    (x, y + height),
                )
                p.setPen(QPen(QColor(GOLD), 2))
                p.setBrush(metal(QRectF(x, y, 1, height), "#d8222b", WINE))
                p.drawPolygon(shape)
        paint_song_on_m2(p, self, body, GOLD)

    def paint_status(self, p, area, mood):
        light, dark, front = {
            "idle": ("#8f1118", "#4a080d", "#ffe29a"),
            "busy": ("#ff3a2a", "#a00f12", "white"),
            "ok": ("#a9f1ff", "#4fb9d6", INK),
        }[mood]
        if mood == "busy" and int(self.view.clock * 3) % 2:
            light = dark
        p.fillRect(area, metal(area, light, dark))
        p.fillRect(QRectF(0, area.y(), area.width(), 3), QColor(GOLD))
        paint_reactor(p, QPointF(26, area.center().y()), 11)
        return front

    def paint_row(self, p, box, track):
        now, selected = track.at_work, track is self.view.selected
        shape = plate(box, 8)
        border = GOLD if now else LIGHT if selected else "#6b2a22"
        p.setPen(QPen(QColor(border), 2))
        p.setBrush(metal(box, "#4a1016" if selected or now else "#33090e", "#1c0609"))
        p.drawPolygon(shape)
        if track.state == State.DOWNLOADING:
            width = (box.width() - 16) * track.fraction
            p.fillRect(QRectF(box.x() + 8, box.bottom() - 5, width, 4), QColor(LIGHT))

    def paint_number(self, p, area, number):
        center = area.center()
        p.setPen(QPen(QColor(LIGHT), 2))
        p.setBrush(QColor("#10222a"))
        p.drawEllipse(center, 14, 14)
        text_in(p, area, CENTER, str(number), font(13, Black), "#d9f8ff")

    def paint_tag(self, p, area, color):
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(color))
        p.drawPolygon(plate(area, 7))

    def tag_colors(self, track):
        return {
            State.FOUND: (GOLD, INK),
            State.PLAYLIST: (GOLD, INK),
            State.STORED: (GOLD, INK),
            State.DELETED: (GOLD, INK),
            State.REPEATED: ("#4a2a28", "#d9a9a0"),
            State.FAILED: ("#ff3a2a", INK),
            State.READY: (LIGHT, INK),
            State.ON_PLAYER: (LIGHT, INK),
        }.get(track.state, ("", GOLD if track.at_work else "#d9a9a0"))
