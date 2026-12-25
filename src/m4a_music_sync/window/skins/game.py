"""Game inventory: each song is an item in a slot."""

from PySide6.QtCore import QRectF
from PySide6.QtGui import QColor, QPen

from m4a_music_sync.states import State
from m4a_music_sync.window.skins.base import (
    CENTER,
    LEFT,
    LIST_LEFT,
    Black,
    Normal,
    Skin,
    font,
    mono,
    text,
    text_in,
)
from m4a_music_sync.window.skins.m2 import fit_m2, paint_song_on_m2

CYAN, ORANGE, GREEN, RED, LINE = "#3df2ff", "#ffa630", "#6dff7a", "#ff4d5e", "#1d4454"
DARK, SLOT = "#04090e", "#0a1822"


class Game(Skin):
    name = "Game"
    title_font = mono(15)
    detail_font = mono(13, Normal)
    label_font = mono(13)
    status_font = mono(27)
    detail_color = "#8fb7c4"
    scroll_color = CYAN
    message_color = ORANGE
    capitals = True

    def style_sheet(self):
        return f"""
            QLineEdit {{ background: #07111a; color: {CYAN}; border: 2px solid {LINE};
                         font: 16px "JetBrains Mono"; padding: 0 12px }}
            QLineEdit:focus {{ border-color: {CYAN} }}
            QPushButton {{ background: #0c2430; color: {CYAN}; border: 2px solid {CYAN};
                           font: 800 15px "JetBrains Mono" }}
            #small, #order, #place {{ font-size: 13px; border: 1px solid #2f6478 }}
            #place:checked {{ background: {CYAN}; color: {DARK} }}
            #all {{ font-size: 13px; color: {ORANGE}; border-color: {ORANGE} }}
            #stop {{ color: {RED}; border-color: {RED} }}
            QPushButton:hover, #place:hover {{ background: {CYAN}; color: {DARK} }}
            #small:disabled, QPushButton:disabled {{ color: #3f7186; border-color: {LINE} }}
        """

    def paint_background(self, p, w, h):
        p.fillRect(QRectF(0, 0, w, h), QColor(DARK))
        p.setPen(QPen(QColor(61, 242, 255, 14), 1))
        for x in range(0, w, 32):
            p.drawLine(x, 0, x, h)
        for y in range(0, h, 32):
            p.drawLine(0, y, w, y)
        text(p, 24, 58, "M4A_SYNC", font(46, Black), CYAN, LIST_LEFT - 40)
        text(p, 26, 88, "INVENTÁRIO DE MÚSICAS", mono(14), ORANGE)

    def paint_stage(self, p, area, number, name, done):
        color = GREEN if done >= 1 else ORANGE if done else "#7fa3b0"
        line = QRectF(area.x(), area.y(), area.width(), 18)
        text_in(p, line, LEFT, f"{number}. {name}", mono(13), color)
        blocks, width = 14, area.width() / 14
        for n in range(blocks):
            block = QRectF(area.x() + n * width, area.y() + 21, width - 3, 11)
            p.fillRect(block, QColor(color if n < round(done * blocks) else "#12303e"))

    def paint_player(self, p, area):
        color = {"idle": CYAN, "busy": RED, "ok": GREEN}[self.view.player[2]]
        p.setPen(QPen(QColor(LINE), 2))
        p.setBrush(QColor(8, 20, 30, 220))
        p.drawRect(area)
        p.setPen(QPen(QColor(color), 3))
        for x, side in ((area.x(), 1), (area.right(), -1)):
            for y, down in ((area.y(), 1), (area.bottom(), -1)):
                p.drawLine(int(x), int(y), int(x + 22 * side), int(y))
                p.drawLine(int(x), int(y), int(x), int(y + 22 * down))
        paint_song_on_m2(p, self, fit_m2(area.adjusted(14, 14, -14, -14)), color)

    def paint_status(self, p, area, mood):
        color = {"idle": CYAN, "busy": RED, "ok": GREEN}[mood]
        blink = mood == "busy" and int(self.view.clock * 3) % 2
        p.fillRect(area, QColor("#3a1016" if blink else "#08141e"))
        p.fillRect(QRectF(0, area.y(), area.width(), 3), QColor(color))
        p.fillRect(QRectF(24, area.center().y() - 12, 10, 24), QColor(color))
        return color

    def paint_row(self, p, box, track):
        now, selected = track.at_work, track is self.view.selected
        p.setPen(QPen(QColor(CYAN if now or selected else LINE), 2))
        p.setBrush(QColor("#143445" if selected else SLOT))
        p.drawRect(box)
        if track.state == State.DOWNLOADING:
            width = box.width() * track.fraction
            p.fillRect(QRectF(box.x(), box.bottom() - 5, width, 5), QColor(CYAN))

    def paint_number(self, p, area, number):
        text_in(p, area, CENTER, f"{number:02d}", mono(13), "#6f97a5")

    def paint_tag(self, p, area, color):
        p.fillRect(area, QColor(color))

    def tag_colors(self, track):
        return {
            State.FOUND: (CYAN, DARK),
            State.PLAYLIST: (CYAN, DARK),
            State.STORED: (CYAN, DARK),
            State.DELETED: (CYAN, DARK),
            State.REPEATED: ("", "#7fa3b0"),
            State.FAILED: ("", RED),
            State.READY: ("", ORANGE),
            State.ON_PLAYER: ("", GREEN),
        }.get(track.state, ("", CYAN if track.at_work else "#7fa3b0"))
