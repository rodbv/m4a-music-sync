"""Comic page: slanted panels, halftone dots and stamps."""

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPen

from m4a_music_sync.states import STAGES, State
from m4a_music_sync.window.skins.base import (
    CENTER,
    RIGHT,
    Black,
    Bold,
    Skin,
    font,
    polygon,
    slanted,
    text,
    text_in,
)
from m4a_music_sync.window.skins.m2 import fit_m2, paint_song_on_m2

PINK, GOLD, TEAL, INK = "#ff2e88", "#ffd21f", "#19e3c2", "#140a24"
STAMPS = {
    State.WAITING: ("NA FILA", "#cbbfe0"),
    State.REPEATED: ("JÁ TEM", "#9b8bb8"),
    State.FAILED: ("FALHOU", "#ff4040"),
    State.READY: ("PRONTA", TEAL),
    State.ON_PLAYER: ("NO PLAYER", TEAL),
}


class Manga(Skin):
    name = "Mangá"
    columns = 3
    song_height = 190
    scroll_color = GOLD
    capitals = True

    def style_sheet(self):
        return f"""
            QLineEdit {{ background: white; color: black; border: 4px solid black;
                         font: 700 17px "Fira Sans"; padding: 0 12px }}
            QPushButton {{ background: {GOLD}; color: black; border: 4px solid black;
                           font: italic 900 18px "Fira Sans" }}
            QPushButton:hover {{ background: white }}
            QPushButton:disabled {{ background: #a08a3a }}
        """

    def place(self, w, h):
        self.put(self.link, w - 640, 18, 330, 50)
        self.put(self.go, w - 302, 18, 84, 50)
        self.put(self.playlist, w - 210, 18, 186, 50)
        self.put(self.skins, w - 210, 198, 88, 36)
        self.put(self.options, w - 114, 198, 90, 36)
        self.put(self.message, w - 636, 68, 420, 22)
        self.put(self.eject_button, 450, h - 58, 120, 44)
        left = 450
        self.put(self.kind, w - 340, 198, 122, 36)
        self.put(self.order, w - 474, 198, 126, 36)
        self.put(self.all, w - 624, 198, 142, 36)
        self.put(self.scroll, left, 244, w - left - 14, h - 244 - 88)

    def paint(self, p, w, h):
        p.fillRect(QRectF(0, 0, w, h), QColor(INK))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#3b1a6b"))
        for row, y in enumerate(range(100, h, 22)):
            for x in range(11 * (row % 2), w, 22):
                radius = 8 * (1 - x / w) * (y / h)
                if radius > 1:
                    p.drawEllipse(QPointF(x, y), radius, radius)
        p.setBrush(QColor(PINK))
        p.drawPolygon(polygon((0, 0), (w, 0), (w, 84), (0, 116)))
        text(p, 24, 74, "M4A SYNC", font(42, Black, True), "white", w - 680)
        self.paint_stages(p, w)
        self.paint_m2(p, h)
        self.paint_player(p, w, h)

    def paint_stages(self, p, w):
        width = (w - 80) / 4
        for i, (stage, name) in enumerate(STAGES.items()):
            done, x = self.view.stages[stage], 24 + i * (width + 6)
            shape = slanted(x, 134, width - 6, 52, 18)
            p.setPen(QPen(QColor("black"), 4))
            p.setBrush(QColor("#2b1a47"))
            p.drawPolygon(shape)
            if done:
                p.save()
                clip = QPainterPath()
                clip.addPolygon(shape)
                p.setClipPath(clip)
                p.fillRect(QRectF(x, 134, (width + 14) * done, 52), QColor(TEAL))
                p.restore()
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawPolygon(shape)
            label = name.upper()
            color = "black" if done > 0.55 else "white"
            text(p, x + 26, 168, label, font(22, Black, True), color)

    def paint_m2(self, p, h):
        clock, height = self.view.clock, h - 330
        p.save()
        p.translate(175, 220 + height / 2)
        p.rotate(-5 + math.sin(clock * 2) * 1.2)
        body = fit_m2(QRectF(-120, -height / 2, 240, height))
        p.setPen(QPen(QColor("black"), 5))
        p.setBrush(QColor(GOLD))
        p.drawRoundedRect(body.translated(13, 13), 9, 9)
        paint_song_on_m2(p, self, body, "black")
        p.restore()
        if self.view.running:
            for n in range(4):
                shake = math.sin(clock * 18 + n) * 2
                path = QPainterPath()
                place = QPointF(320 + n * 14 + shake, 270 + n * 56)
                path.addText(place, font(48 - n * 5, Black, True), "ゴ")
                p.setPen(QPen(QColor("black"), 7))
                p.drawPath(path)
                p.fillPath(path, QColor("#b06bff"))

    def paint_player(self, p, w, h):
        title, info, mood = self.view.player
        back, front = {
            "idle": ("#2b1a47", "white"),
            "busy": ("#ff2020", "white"),
            "ok": (TEAL, "black"),
        }[mood]
        if mood == "busy" and int(self.view.clock * 3) % 2:
            back = "#b80f0f"
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(back))
        p.drawPolygon(polygon((0, h - 58), (w, h - 84), (w, h), (0, h)))
        text(p, 28, h - 18, title, font(34, Black, True), front)
        area = QRectF(w * 0.4, h - 58, w * 0.6 - 28, 50)
        text_in(p, area, RIGHT, info, font(17, Bold), front)

    @staticmethod
    def cover_size(area):
        return int(min(area.width() - 18, area.height() - 44))

    def download_button(self, area):
        size = self.cover_size(area)
        button = QRectF(0, 0, size * 0.84, 40)
        button.moveCenter(QPointF(area.center().x(), area.y() + 6 + size - 20))
        return button

    def paint_song(self, p, index, track, area):
        size = self.cover_size(area)
        x, y = area.x() + (area.width() - size) / 2, area.y() + 6
        p.drawPixmap(int(x), int(y), self.covers.get(track, size, 0, track.faded))
        p.setBrush(Qt.BrushStyle.NoBrush)
        selected = track is self.view.selected
        border = GOLD if track.at_work else TEAL if selected else "black"
        p.setPen(QPen(QColor(border), 6 if track.at_work or selected else 4))
        p.drawRect(QRectF(x, y, size, size))
        name = QRectF(area.x() + 4, y + size + 4, area.width() - 8, 26)
        color = "#8f80aa" if track.faded else "white"
        text_in(p, name, CENTER, track.title.upper(), font(15, Black, True), color)
        label, back = STAMPS.get(track.state, (track.label().upper(), GOLD))
        p.translate(x + size / 2, y + size - 20)
        p.rotate(-6)
        stamp = QRectF(-size * 0.42, -14, size * 0.84, 28)
        p.setPen(QPen(QColor("black"), 3))
        p.setBrush(QColor(back))
        p.drawRect(stamp)
        text_in(p, stamp, CENTER, label, font(15, Black, True), "black")
