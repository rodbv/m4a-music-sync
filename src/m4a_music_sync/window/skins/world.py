"""Side-scrolling world: hills, clouds, blocks and a green pipe."""

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFontMetricsF, QLinearGradient, QPainter, QPainterPath, QPen

from m4a_music_sync.states import State
from m4a_music_sync.window.skins.base import (
    CENTER,
    LEFT,
    STATUS_HEIGHT,
    Black,
    Skin,
    font,
    mono,
    text_in,
)
from m4a_music_sync.window.skins.m2 import fit_m2, paint_song_on_m2

RED, YELLOW, GREEN, BLUE = "#e8352b", "#ffd22e", "#2fb544", "#2c7be5"
INK, NAVY, EARTH = "#10183a", "#1d2f78", "#b5713a"
CLOUD = ("  ####  ", " ###### ", "########", "########")
LOGO = "M4A SYNC"


def paint_pixels(p, x, y, size, rows, color):
    for down, row in enumerate(rows):
        for right, pixel in enumerate(row):
            if pixel != " ":
                p.fillRect(QRectF(x + right * size, y + down * size, size, size), QColor(color))


def paint_block(p, area, color, light):
    """A block with a nail in each corner."""
    p.fillRect(area, QColor(INK))
    p.fillRect(area.adjusted(2, 2, -2, -2), QColor(color))
    p.fillRect(QRectF(area.x() + 2, area.y() + 2, area.width() - 4, 3), QColor(light))
    for x in (area.x() + 4, area.right() - 7):
        for y in (area.y() + 6, area.bottom() - 7):
            p.fillRect(QRectF(x, y, 3, 3), QColor(INK))


class World(Skin):
    name = "Mundo Pixel"
    title_font = mono(15)
    detail_font = font(14, Black)
    label_font = mono(13)
    status_font = mono(27)
    detail_color, faded_color = "#a9c4ff", "#8294c9"
    scroll_color = YELLOW
    message_color = INK
    version_color = "rgba(16, 24, 58, 170)"
    capitals = True

    def style_sheet(self):
        return f"""
            QLineEdit {{ background: white; color: {INK}; border: 3px solid {INK};
                         font: 800 16px "JetBrains Mono"; padding: 0 12px }}
            QPushButton {{ background: {YELLOW}; color: {INK}; border: 3px solid {INK};
                           font: 800 15px "JetBrains Mono" }}
            #small, #order, #place {{ background: white; font-size: 13px; border-width: 2px }}
            #place:checked {{ background: {RED}; color: white }}
            #all {{ background: {GREEN}; color: white; font-size: 13px; border-width: 2px }}
            #stop {{ background: {RED}; color: white }}
            QPushButton:hover, #place:hover {{ background: {INK}; color: {YELLOW} }}
            #small:disabled, QPushButton:disabled {{ color: #8b93ad }}
        """

    def paint_background(self, p, w, h):
        p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        sky = QLinearGradient(0, 0, 0, h)
        sky.setColorAt(0, QColor("#4aa3ff"))
        sky.setColorAt(1, QColor("#c4ecff"))
        p.fillRect(QRectF(0, 0, w, h), sky)
        ground = h - STATUS_HEIGHT
        for x, width, height, color in (
            (-90, 330, 330, "#7fd6a2"),
            (190, 300, 220, "#8fe0b0"),
            (w - 420, 460, 300, "#7fd6a2"),
        ):
            hill = QRectF(x, ground - height, width, height * 2)
            p.setPen(QPen(QColor("#3f9d6b"), 3))
            p.setBrush(QColor(color))
            p.drawRoundedRect(hill, width * 0.45, width * 0.45)
            for n in range(5):
                spot = QRectF(
                    x + width * (0.24 + n * 0.12), ground - height * 0.7 + n % 2 * 40, 9, 24
                )
                p.fillRect(spot, QColor("#5cbb85"))
        for n, (x, y) in enumerate(((20, 118), (250, 240), (w - 330, 330), (w - 120, 480))):
            drift = math.sin(self.view.clock * 0.4 + n) * 10
            paint_pixels(p, x + drift, y, 9, CLOUD, "white")
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        letters, x = font(47, Black), 22
        for n, letter in enumerate(LOGO):
            path = QPainterPath()
            path.addText(QPointF(x, 66 + (n % 2) * 5), letters, letter)
            p.setPen(QPen(QColor(INK), 9, j=Qt.PenJoinStyle.RoundJoin))
            p.drawPath(path)
            p.fillPath(path, QColor((RED, YELLOW, GREEN, BLUE)[n % 4]))
            x += QFontMetricsF(letters).horizontalAdvance(letter) + 4

    def paint_stage(self, p, area, number, name, done):
        text_in(p, area.adjusted(0, -2, 0, -16), LEFT, f"{number}-{name}", mono(13), INK)
        blocks, width = 9, area.width() / 9
        for n in range(blocks):
            block = QRectF(area.x() + n * width, area.y() + 18, width - 1, 15)
            p.fillRect(block, QColor(INK))
            full = n < round(done * blocks)
            color = GREEN if done >= 1 else YELLOW if full else "#d8ecff"
            p.fillRect(block.adjusted(2, 2, -2, -2), QColor(color))

    def paint_player(self, p, area):
        pipe = QRectF(area.x() + 48, area.bottom() - 60, area.width() - 96, 84)
        lip = QRectF(pipe.x() - 14, pipe.y(), pipe.width() + 28, 34)
        jump = abs(math.sin(self.view.clock * 5)) * 8 if self.view.running else 0
        body = fit_m2(area.adjusted(0, 8, 0, -34)).translated(0, -jump)
        p.setPen(Qt.PenStyle.NoPen)
        for part in (pipe, lip):
            shine = QLinearGradient(part.topLeft(), part.topRight())
            for place, color in ((0, "#1c7d2e"), (0.2, "#a5f28f"), (0.35, GREEN), (1, "#14641f")):
                shine.setColorAt(place, QColor(color))
            p.setPen(QPen(QColor(INK), 3))
            p.setBrush(shine)
            p.drawRect(part)
        paint_song_on_m2(p, self, body, INK)

    def paint_status(self, p, area, mood):
        grass, front = {"idle": (GREEN, "white"), "busy": (RED, "white"), "ok": (YELLOW, "white")}[
            mood
        ]
        p.fillRect(area, QColor(EARTH))
        for n in range(int(area.width() / 34) + 1):
            spot = QRectF(n * 34 + 6, area.y() + 30 + n % 2 * 18, 12, 7)
            p.fillRect(spot, QColor("#9c5c2b"))
        blink = mood == "busy" and int(self.view.clock * 3) % 2
        p.fillRect(QRectF(0, area.y(), area.width(), 13), QColor("#8a1610" if blink else grass))
        for n in range(int(area.width() / 24) + 1):
            p.fillRect(QRectF(n * 24, area.y() + 13, 12, 5), QColor("#8a1610" if blink else grass))
        p.fillRect(QRectF(0, area.y(), area.width(), 3), QColor(INK))
        sign = QRectF(30, area.center().y() - 20, area.width() - 40, 42)
        p.setPen(QPen(QColor("white"), 2))
        p.setBrush(QColor(INK))
        p.drawRoundedRect(sign, 6, 6)
        return front

    def paint_row(self, p, box, track):
        now, selected = track.at_work, track is self.view.selected
        p.setPen(QPen(QColor(YELLOW if now else "white" if selected else INK), 3))
        p.setBrush(QColor(BLUE if selected else NAVY))
        p.drawRoundedRect(box.adjusted(1, 1, -1, -1), 8, 8)
        if track.state == State.DOWNLOADING:
            width = (box.width() - 12) * track.fraction
            p.fillRect(QRectF(box.x() + 6, box.bottom() - 7, width, 4), QColor(YELLOW))

    def paint_number(self, p, area, number):
        block = QRectF(0, 0, 32, 32)
        block.moveCenter(area.center())
        paint_block(p, block, "#f5a623", "#ffe08a")
        text_in(p, block, CENTER, str(number), font(15, Black), INK)

    def paint_tag(self, p, area, color):
        p.setPen(QPen(QColor(INK), 2))
        p.setBrush(QColor(color))
        p.drawRoundedRect(area, 6, 6)

    def tag_colors(self, track):
        return {
            State.FOUND: (YELLOW, INK),
            State.PLAYLIST: (YELLOW, INK),
            State.FAILED: (RED, "white"),
            State.READY: (GREEN, "white"),
            State.ON_PLAYER: (GREEN, "white"),
        }.get(track.state, ("", YELLOW if track.at_work else "#c9d8ff"))
