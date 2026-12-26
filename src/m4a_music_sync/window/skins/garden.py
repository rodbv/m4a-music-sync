"""Basketball night: a parquet floor, green jerseys and a scoreboard."""

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPen, QRadialGradient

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
    mono,
    text,
    text_in,
)
from m4a_music_sync.window.skins.m2 import fit_m2, paint_song_on_m2

GREEN, DEEP, GOLD, INK = "#0a8a43", "#04301a", "#d2aa62", "#06140c"
AMBER, RED = "#ffb52e", "#ff4b3a"
WOOD = ("#d79a55", "#c98a46", "#dfa663", "#c08040")
TILE = 54


def paint_ball(p, center, radius, turn=0.0):
    p.save()
    p.translate(center)
    p.rotate(turn)
    light = QRadialGradient(QPointF(-radius * 0.3, -radius * 0.4), radius * 1.6)
    light.setColorAt(0, QColor("#ff9a4a"))
    light.setColorAt(1, QColor("#b34a10"))
    p.setPen(QPen(QColor(INK), 2))
    p.setBrush(light)
    p.drawEllipse(QPointF(0, 0), radius, radius)
    clip = QPainterPath()
    clip.addEllipse(QPointF(0, 0), radius, radius)
    p.setClipPath(clip)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawLine(QPointF(-radius, 0), QPointF(radius, 0))
    p.drawLine(QPointF(0, -radius), QPointF(0, radius))
    for side in (-1, 1):
        p.drawEllipse(QPointF(side * radius * 1.25, 0), radius * 0.8, radius * 0.95)
    p.restore()


class Garden(Skin):
    name = "Garden"
    title_font = font(17, Black)
    detail_font = font(14, Bold)
    label_font = font(14, Black)
    status_font = mono(27)
    detail_color, faded_color = "#bfe3cd", "#86a893"
    scroll_color = GOLD
    message_color = "white"
    version_color = "rgba(6, 20, 12, 170)"
    capitals = True

    def style_sheet(self):
        return f"""
            QLineEdit {{ background: white; color: {INK}; border: none;
                         border-bottom: 4px solid {GOLD}; padding: 0 12px;
                         font: 700 17px "Fira Sans" }}
            QPushButton {{ background: white; color: {GREEN}; border: none;
                           font: 900 16px "Fira Sans" }}
            #small, #order, #place {{ background: {DEEP}; color: white; font-size: 14px;
                                      border: 2px solid {GREEN} }}
            #place:checked {{ background: white; color: {GREEN}; border-color: white }}
            #all {{ background: {GOLD}; color: {INK}; font-size: 14px }}
            #stop {{ background: {INK}; color: {AMBER} }}
            QPushButton:hover, #place:hover {{ background: {GOLD}; color: {INK} }}
            #small:disabled, QPushButton:disabled {{ color: #5e8a70 }}
        """

    def paint_background(self, p, w, h):
        p.fillRect(QRectF(0, 0, w, h), QColor(DEEP))
        self.paint_floor(p, QRectF(0, 98, LIST_LEFT - 12, h - 98 - STATUS_HEIGHT))
        p.fillRect(QRectF(0, 0, w, 66), QColor(GREEN))
        p.fillRect(QRectF(0, 66, LIST_LEFT - 12, 32), QColor(GREEN))
        p.fillRect(QRectF(0, 98, LIST_LEFT - 12, 4), QColor("white"))
        p.fillRect(QRectF(LIST_LEFT - 12, 66, w, 4), QColor("white"))
        p.fillRect(QRectF(LIST_LEFT - 12, 66, 4, 36), QColor("white"))
        text(p, 22, 60, "M4A SYNC", font(47, Black), "white", 236)
        text(p, 24, 86, "EST. 2026", font(15, Black), GOLD)

    def paint_moving(self, p, w, h):
        bounce = abs(math.sin(self.view.clock * 5)) * 14 if self.view.running else 0
        paint_ball(p, QPointF(290, 52 - bounce), 27, self.view.clock * 90 if bounce else 15)

    def paint_floor(self, p, area):
        """Squares of short boards, each one turned from the last."""
        p.save()
        p.setClipRect(area)
        p.setPen(Qt.PenStyle.NoPen)
        board = TILE / 4
        for row in range(int(area.height() / TILE) + 1):
            for column in range(int(area.width() / TILE) + 1):
                x, y = area.x() + column * TILE, area.y() + row * TILE
                for n in range(4):
                    turned = (row + column) % 2
                    wood = QRectF(x, y + n * board, TILE - 1, board - 1)
                    if turned:
                        wood = QRectF(x + n * board, y, board - 1, TILE - 1)
                    p.fillRect(wood, QColor(WOOD[(row * 3 + column * 5 + n) % 4]))
        center = area.center()
        p.setBrush(QColor(10, 138, 67, 235))
        p.setPen(QPen(QColor("white"), 5))
        p.drawEllipse(center, 150, 150)
        p.drawLine(QPointF(area.x(), center.y()), QPointF(area.right(), center.y()))
        p.restore()

    def paint_stage(self, p, area, number, name, done):
        color = AMBER if done else "#7e8f84"
        p.setPen(QPen(QColor("#3c4a41"), 2))
        p.setBrush(QColor(INK))
        p.drawRoundedRect(area, 4, 4)
        label = area.adjusted(10, 0, -10, -4)
        text_in(p, label, LEFT, name, mono(14), color)
        if done:
            text_in(p, label, RIGHT, "OK" if done >= 1 else f"{done:.0%}", mono(14), color)
        line = QRectF(area.x() + 6, area.bottom() - 7, (area.width() - 12) * done, 3)
        p.fillRect(line, QColor("#35d07a" if done >= 1 else AMBER))

    def paint_player(self, p, area):
        body = fit_m2(area)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(0, 0, 0, 90))
        p.drawRoundedRect(body.translated(10, 10), 10, 10)
        paint_song_on_m2(p, self, body, "white")

    def paint_status(self, p, area, mood):
        front = {"idle": AMBER, "busy": RED, "ok": "#4be38d"}[mood]
        blink = mood == "busy" and int(self.view.clock * 3) % 2
        p.fillRect(area, QColor("#30100c" if blink else "#0b0d0c"))
        p.fillRect(QRectF(0, area.y(), area.width(), 4), QColor(GOLD))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 255, 255, 12))
        for x in range(6, int(area.width()), 12):
            for y in range(int(area.y()) + 12, int(area.bottom()), 12):
                p.drawEllipse(QPointF(x, y), 2, 2)
        p.setBrush(QColor(front))
        p.drawEllipse(QPointF(30, area.center().y()), 7, 7)
        return front

    def paint_row(self, p, box, track):
        now, selected = track.at_work, track is self.view.selected
        p.setPen(QPen(QColor(GOLD if now else "white" if selected else "#0d5c31"), 2))
        p.setBrush(QColor("#0b7038" if selected or now else "#07502a"))
        p.drawRoundedRect(box, 5, 5)
        for move, color in ((0, "white"), (4, GOLD)):
            p.fillRect(QRectF(box.x() + 2 + move, box.y() + 2, 3, box.height() - 4), QColor(color))
        if track.state == State.DOWNLOADING:
            width = (box.width() - 30) * track.fraction
            y = box.bottom() - 4
            p.fillRect(QRectF(box.x() + 10, y, width, 3), QColor(GOLD))
            paint_ball(p, QPointF(box.x() + 12 + width, y - 5), 8, self.view.clock * 200)

    def paint_number(self, p, area, number):
        text_in(p, area.adjusted(6, 0, 4, 0), CENTER, str(number), font(24, Black), "white")

    def paint_tag(self, p, area, color):
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(color))
        p.drawRoundedRect(area, 14, 14)

    def tag_colors(self, track):
        return {
            State.FOUND: ("white", "#066b33"),
            State.PLAYLIST: ("white", "#066b33"),
            State.STORED: ("white", "#066b33"),
            State.DELETED: ("white", "#066b33"),
            State.FAILED: (RED, INK),
            State.READY: (GOLD, INK),
            State.ON_PLAYER: (GOLD, INK),
        }.get(track.state, ("", GOLD if track.at_work else "#bfe3cd"))
