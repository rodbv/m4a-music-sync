"""Page of a bizarre adventure: rays, stars, slanted panels and menacing sounds."""

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainterPath, QPen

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
    slanted,
    text_in,
)
from m4a_music_sync.window.skins.m2 import fit_m2, paint_song_on_m2

GOLD, MAGENTA, TEAL, INK = "#ffcf1f", "#f0197d", "#1fe0c0", "#12061f"
VIOLET, PLUM, LILAC, WINE = "#5a22a8", "#2c1054", "#c78bff", "#b3125f"


def star(center, radius, turn=0.0):
    points = []
    for n in range(10):
        length = radius if n % 2 == 0 else radius * 0.45
        angle = math.radians(n * 36 - 90 + turn)
        points.append(
            (center.x() + math.cos(angle) * length, center.y() + math.sin(angle) * length)
        )
    return polygon(*points)


def paint_sound(p, place, size, letters, color):
    """Letters of a comic sound, with a thick outline."""
    path = QPainterPath()
    path.addText(place, font(size, Black, True), letters)
    p.setPen(QPen(QColor(INK), size / 6))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPath(path)
    p.fillPath(path, QColor(color))


class Manga(Skin):
    name = "Mangá"
    title_font = font(17, Black, True)
    detail_font = font(14, Bold)
    label_font = font(14, Black, True)
    detail_color = "#d3b8f5"
    scroll_color = GOLD
    message_color = GOLD
    capitals = True

    def style_sheet(self):
        return f"""
            QLineEdit {{ background: white; color: black; border: 3px solid {INK};
                         font: 700 17px "Fira Sans"; padding: 0 12px }}
            QPushButton {{ background: {GOLD}; color: {INK}; border: 3px solid {INK};
                           font: italic 900 17px "Fira Sans" }}
            #small, #order, #place {{ background: {PLUM}; color: white; font-size: 14px;
                                      border: 2px solid {LILAC} }}
            #place:checked {{ background: {GOLD}; color: {INK}; border-color: {INK} }}
            #all {{ background: {TEAL}; font-size: 14px; border-width: 2px }}
            #stop {{ background: {INK}; color: {GOLD}; border-color: {GOLD} }}
            QPushButton:hover, #place:hover {{ background: white; color: {INK} }}
            #small:disabled, QPushButton:disabled {{ color: #8d7bb0 }}
        """

    def paint_background(self, p, w, h):
        background = QLinearGradient(0, 0, w, h)
        background.setColorAt(0, QColor(PLUM))
        background.setColorAt(1, QColor("#7a0f5e"))
        p.fillRect(QRectF(0, 0, w, h), background)
        p.setPen(Qt.PenStyle.NoPen)
        center, far = QPointF(174, h * 0.5), w + h
        p.setBrush(QColor(255, 255, 255, 14))
        for n in range(0, 360, 12):
            a, b = math.radians(n), math.radians(n + 5)
            p.drawPolygon(
                polygon(
                    (center.x(), center.y()),
                    (center.x() + math.cos(a) * far, center.y() + math.sin(a) * far),
                    (center.x() + math.cos(b) * far, center.y() + math.sin(b) * far),
                )
            )
        edge = LIST_LEFT - 12
        p.setPen(QPen(QColor(INK), 4))
        p.setBrush(QColor(MAGENTA))
        p.drawPolygon(polygon((-4, -4), (w + 4, -4), (w + 4, 62), (edge, 66), (-4, 100)))
        p.setBrush(QColor(GOLD))
        p.drawPolygon(star(QPointF(298, 40), 26, -12))
        paint_sound(p, QPointF(20, 66), 46, "M4A SYNC", "white")

    def paint_stage(self, p, area, number, name, done):
        shape = slanted(area.x(), area.y(), area.width() - 10, area.height(), 10)
        p.setPen(QPen(QColor(INK), 3))
        p.setBrush(QColor(VIOLET))
        p.drawPolygon(shape)
        if done:
            p.save()
            path = QPainterPath()
            path.addPolygon(shape)
            p.setClipPath(path)
            filled = QRectF(area.x(), area.y(), area.width() * done, area.height())
            p.fillRect(filled, QColor(TEAL if done >= 1 else WINE))
            p.restore()
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPolygon(shape)
        color = INK if done >= 1 else "white"
        text_in(p, area.adjusted(16, 0, -14, 0), LEFT, name, font(17, Black, True), color)
        if done:
            value = "OK" if done >= 1 else f"{done:.0%}"
            text_in(p, area.adjusted(16, 0, -16, 0), RIGHT, value, font(15, Black, True), color)

    def paint_player(self, p, area):
        clock, busy = self.view.clock, self.view.running
        center = area.center()
        p.setPen(QPen(QColor(INK), 5))
        p.setBrush(QColor(MAGENTA))
        p.drawPolygon(star(center, 200, math.sin(clock) * 3))
        p.save()
        p.translate(center)
        p.rotate(-5 + math.sin(clock * 2) * 1.2)
        height = area.height() - 26
        body = fit_m2(QRectF(-120, -height / 2, 240, height))
        p.setPen(QPen(QColor(INK), 5))
        p.setBrush(QColor(GOLD))
        p.drawRoundedRect(body.translated(11, 11), 9, 9)
        paint_song_on_m2(p, self, body, INK)
        p.restore()
        for n in range(3):
            shake = math.sin(clock * 18 + n) * 2 if busy else 0
            left = QPointF(area.x() - 14 + n * 5 + shake, area.y() + 70 + n * 58)
            right = QPointF(area.right() - 44 + n * 5 - shake, area.bottom() - 150 + n * 58)
            paint_sound(p, left, 44 - n * 5, "ゴ", LILAC)
            paint_sound(p, right, 34 + n * 5, "ゴ", LILAC)

    def paint_status(self, p, area, mood):
        """An arrow to the left, as at the end of an episode."""
        back, front = {
            "idle": (GOLD, INK),
            "busy": ("#ff2020", "white"),
            "ok": (TEAL, INK),
        }[mood]
        if mood == "busy" and int(self.view.clock * 3) % 2:
            back = "#b80f0f"
        top, bottom, right = area.y() + 4, area.bottom() - 4, area.right() + 10
        p.setPen(QPen(QColor(INK), 4))
        p.setBrush(QColor(back))
        p.drawPolygon(
            polygon(
                (4, area.center().y()),
                (38, top),
                (38, top + 9),
                (right, top + 9),
                (right, bottom - 9),
                (38, bottom - 9),
                (38, bottom),
            )
        )
        return front

    def paint_row(self, p, box, track):
        selected = track is self.view.selected
        shape = slanted(box.x(), box.y(), box.width() - 10, box.height(), 10)
        p.setPen(QPen(QColor(GOLD if track.at_work else TEAL if selected else INK), 3))
        p.setBrush(QColor(VIOLET if selected or track.at_work else "#3d1670"))
        p.drawPolygon(shape)
        if track.state == State.DOWNLOADING:
            path = QPainterPath()
            path.addPolygon(shape)
            p.save()
            p.setClipPath(path)
            filled = QRectF(box.x(), box.y(), box.width() * track.fraction, box.height())
            p.fillRect(filled, QColor(WINE))
            p.setClipRect(filled, Qt.ClipOperation.IntersectClip)
            shout = box.adjusted(100, 0, 0, 0)
            text_in(p, shout, LEFT, "オラ" * 12, font(42, Black, True), "#d42a80")
            p.restore()

    def paint_number(self, p, area, number):
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(GOLD))
        center = area.center()
        p.drawPolygon(star(center, 19))
        text_in(p, area.adjusted(0, 3, 0, 0), CENTER, str(number), font(12, Black), INK)

    def paint_tag(self, p, area, color):
        p.setPen(QPen(QColor(INK), 2))
        p.setBrush(QColor(color))
        p.drawPolygon(slanted(area.x(), area.y(), area.width() - 6, area.height(), 6))

    def tag_colors(self, track):
        return {
            State.WAITING: (LILAC, INK),
            State.REPEATED: ("#8d7bb0", INK),
            State.FAILED: ("#ff4040", INK),
            State.READY: (TEAL, INK),
            State.ON_PLAYER: (TEAL, INK),
        }.get(track.state, (GOLD, INK))
