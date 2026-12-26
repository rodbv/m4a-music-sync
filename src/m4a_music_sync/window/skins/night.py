"""Night shift in a closed pizzeria: security cameras, static and eyes in the dark."""

import math
import random

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPen, QRadialGradient

from m4a_music_sync.states import State
from m4a_music_sync.window.skins.base import (
    CENTER,
    LEFT,
    LIST_LEFT,
    RIGHT,
    STATUS_HEIGHT,
    Black,
    Skin,
    font,
    mono,
    polygon,
    text,
    text_in,
)
from m4a_music_sync.window.skins.m2 import fit_m2, paint_song_on_m2

GREEN, AMBER, RED, INK = "#9dffb0", "#ffb347", "#ff3b3b", "#07070a"
PANEL, LINE, GRAY = "#121318", "#3a3d49", "#a4a8b8"
FINISHED = (State.READY, State.COPYING, State.ON_PLAYER, State.REPEATED, State.FAILED)
HOURS = ("12 AM", "1 AM", "2 AM", "3 AM", "4 AM", "5 AM", "6 AM")


def hour_of(view):
    """The shift ends at 6 AM, when the queue ends."""
    if not view.running:
        return HOURS[-1] if view.copied else HOURS[0]
    states = [track.state for track in view.tracks]
    finished = sum(state in FINISHED for state in states)
    left = sum(track.at_work or track.state == State.WAITING for track in view.tracks)
    return HOURS[min(5, 6 * finished // max(1, finished + left))]


def paint_eyes(p, center, distance, open_part):
    for side in (-1, 1):
        eye = QPointF(center.x() + side * distance, center.y())
        glow = QRadialGradient(eye, 22)
        glow.setColorAt(0, QColor(255, 255, 230, 120))
        glow.setColorAt(1, QColor(255, 255, 230, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(glow)
        p.drawEllipse(eye, 22, 22)
        p.setBrush(QColor("#fffbe6"))
        p.drawEllipse(eye, 7, 7 * open_part)
        p.setBrush(QColor(INK))
        p.drawEllipse(eye, 2.5, 2.5 * open_part)


class Night(Skin):
    name = "Turno da Noite"
    title_font = mono(15)
    detail_font = font(14, Black)
    label_font = mono(13)
    status_font = mono(27)
    detail_color, faded_color = GRAY, "#747889"
    scroll_color = LINE
    message_color = GREEN
    capitals = True

    def style_sheet(self):
        return f"""
            QLineEdit {{ background: #000; color: {GREEN}; border: 2px solid {LINE};
                         padding: 0 12px; font: 800 16px "JetBrains Mono" }}
            QPushButton {{ background: {PANEL}; color: {GREEN}; border: 2px solid {GREEN};
                           font: 800 15px "JetBrains Mono" }}
            #small, #order, #place {{ color: #d5d8e3; font-size: 13px; border: 1px solid {LINE} }}
            #place:checked {{ background: {GREEN}; color: {INK} }}
            #all {{ background: {AMBER}; color: {INK}; border: none; font-size: 13px }}
            #stop {{ color: {RED}; border-color: {RED} }}
            QPushButton:hover, #place:hover {{ background: white; color: {INK} }}
            #small:disabled, QPushButton:disabled {{ color: #5b5f70 }}
        """

    def paint_background(self, p, w, h):
        room = QRadialGradient(QPointF(174, h * 0.45), w * 0.75)
        room.setColorAt(0, QColor("#2b2f3d"))
        room.setColorAt(0.4, QColor("#14151c"))
        room.setColorAt(1, QColor(INK))
        p.fillRect(QRectF(0, 0, w, h), room)
        self.paint_floor(p, h)
        p.fillRect(QRectF(0, 0, w, 66), QColor("#0d0e13"))
        p.fillRect(QRectF(0, 66, LIST_LEFT - 12, 32), QColor("#0d0e13"))
        p.fillRect(QRectF(0, 98, LIST_LEFT - 12, 2), QColor(LINE))
        p.fillRect(QRectF(LIST_LEFT - 12, 66, w, 2), QColor(LINE))
        for move, color in ((-3, RED), (3, "#35c8ff"), (0, "white")):
            text(p, 22 + move, 58, "M4A SYNC", font(47, Black), color, 260)

    def paint_floor(self, p, h):
        """Black and white squares that go away into the dark."""
        horizon, center = h - STATUS_HEIGHT - 130, 174
        p.save()
        p.setClipRect(QRectF(0, horizon, LIST_LEFT - 12, 130))
        for row in range(4):
            top_y = horizon + 130 * (row / 4) ** 1.6
            low_y = horizon + 130 * ((row + 1) / 4) ** 1.6
            near, far = 30 + row * 16, 30 + (row + 1) * 16
            for n in range(-9, 9):
                shade = 26 + row * 17 if (row + n) % 2 else 10
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(shade, shade, shade + 5))
                x, side = center + n * near, center + n * far
                tile = polygon((x, top_y), (x + near, top_y), (side + far, low_y), (side, low_y))
                p.drawPolygon(tile)
        p.restore()

    def paint_moving(self, p, w, h):
        clock = self.view.clock
        turn = clock % 9
        if turn < 2.5:  # The eyes open for a moment, each time on the other side.
            open_part = min(1.0, turn * 4, (2.5 - turn) * 4)
            side = 1 if int(clock / 9) % 2 else -1
            paint_eyes(
                p, QPointF(174 + side * 134, h * (0.3 + int(clock / 9) % 3 * 0.12)), 13, open_part
            )
        dice = random.Random(int(clock * 8))
        for _ in range(70):
            x, y = dice.random() * w, 100 + dice.random() * (h - 100)
            p.fillRect(QRectF(x, y, 2 + dice.random() * 12, 1), QColor(255, 255, 255, 34))
        band = clock * 60 % (h + 120) - 120
        shine = QLinearGradient(0, band, 0, band + 90)
        shine.setColorAt(0, QColor(255, 255, 255, 0))
        shine.setColorAt(1, QColor(255, 255, 255, 13))
        p.fillRect(QRectF(0, band, w, 90), shine)
        if clock % 1.2 < 0.8:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(RED))
            p.drawEllipse(QPointF(30, 82), 6, 6)
        text(p, 42, 88, "REC", mono(15), RED)
        text_in(p, QRectF(150, 72, 164, 22), RIGHT, hour_of(self.view), mono(17), "white")

    def paint_stage(self, p, area, number, name, done):
        color = GREEN if done >= 1 else AMBER if done else GRAY
        p.fillRect(area, QColor("#0b0c10"))
        filled = QRectF(area.x(), area.y(), area.width() * done, area.height())
        p.fillRect(filled, QColor("#1f4a2a" if done >= 1 else "#5a3a10"))
        p.setPen(QPen(QColor(color if done else LINE), 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRect(area)
        label = area.adjusted(10, 0, -10, 0)
        text_in(p, label, LEFT, name, mono(14), color)
        if done:
            text_in(p, label, RIGHT, "OK" if done >= 1 else f"{done:.0%}", mono(14), color)

    def paint_player(self, p, area):
        shake = math.sin(self.view.clock * 40) * 1.5 if self.view.clock % 7 < 0.2 else 0
        body = fit_m2(area).translated(shake, 0)
        light = QRadialGradient(body.center(), body.height() * 0.6)
        light.setColorAt(0, QColor(157, 255, 176, 60))
        light.setColorAt(1, QColor(157, 255, 176, 0))
        p.fillRect(area.adjusted(-24, 0, 12, 20), light)
        paint_song_on_m2(p, self, body, "#59606f")

    def paint_status(self, p, area, mood):
        front = {"idle": GREEN, "busy": RED, "ok": GREEN}[mood]
        blink = mood == "busy" and int(self.view.clock * 3) % 2
        p.fillRect(area, QColor("#2b0a0c" if blink else "#0d0e13"))
        p.fillRect(QRectF(0, area.y(), area.width(), 2), QColor(front))
        power = {"idle": 3, "busy": 1, "ok": 4}[mood]
        battery = QRectF(16, area.center().y() - 16, 18, 34)
        p.setPen(QPen(QColor(front), 2))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRect(battery)
        p.fillRect(QRectF(battery.x() + 5, battery.y() - 5, 8, 4), QColor(front))
        for n in range(power):
            p.fillRect(QRectF(battery.x() + 3, battery.bottom() - 9 - n * 8, 12, 6), QColor(front))
        return front

    def paint_row(self, p, box, track):
        now, selected = track.at_work, track is self.view.selected
        p.fillRect(box, QColor("#26301f" if selected else "#1f1a12" if now else PANEL))
        for y in range(int(box.y()) + 3, int(box.bottom()), 4):
            p.fillRect(QRectF(box.x(), y, box.width(), 1), QColor(0, 0, 0, 60))
        p.setPen(
            QPen(QColor(AMBER if now else GREEN if selected else LINE), 2 if now or selected else 1)
        )
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRect(box)
        if track.state == State.DOWNLOADING:
            width = box.width() * track.fraction
            p.fillRect(QRectF(box.x(), box.bottom() - 4, width, 4), QColor(AMBER))

    def paint_number(self, p, area, number):
        text_in(p, area.adjusted(0, 6, 0, -30), CENTER, "CAM", mono(11), RED)
        text_in(p, area.adjusted(0, 18, 0, -4), CENTER, f"{number:02d}", mono(17), "white")

    def paint_tag(self, p, area, color):
        p.fillRect(area, QColor(color))

    def tag_colors(self, track):
        return {
            State.FOUND: (GREEN, INK),
            State.PLAYLIST: (GREEN, INK),
            State.STORED: (GREEN, INK),
            State.DELETED: (GREEN, INK),
            State.FAILED: (RED, INK),
            State.READY: ("#1f4a2a", GREEN),
            State.ON_PLAYER: ("#1f4a2a", GREEN),
        }.get(track.state, ("", AMBER if track.at_work else GRAY))
