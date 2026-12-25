"""Game inventory: songs are loot and the run is a mission."""

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPen

from m4a_music_sync.window.skins.base import CENTER, Black, Normal, Skin, font, text, text_in
from m4a_music_sync.window.skins.m2 import WIDTH_TO_HEIGHT, paint_m2
from m4a_music_sync.window.view_model import STAGES

CYAN, ORANGE, GREEN, RED, LINE = "#3df2ff", "#ffa630", "#6dff7a", "#ff4d5e", "#1d4454"


def mono(size, weight=Black):
    return font(size, weight, family="JetBrains Mono")


class Game(Skin):
    name = "Game"
    columns = 3
    song_height = 124
    scroll_color = LINE
    labels = {"go": "START", "stop": "STOP", "playlist": "QUEST: MINHA PLAYLIST"}

    def style_sheet(self):
        return f"""
            QLineEdit {{ background: #07111a; color: {CYAN}; border: 2px solid {LINE};
                         font: 16px "JetBrains Mono"; padding: 0 12px }}
            QLineEdit:focus {{ border-color: {CYAN} }}
            QPushButton {{ background: #0c2430; color: {CYAN}; border: 2px solid {CYAN};
                           font: 800 14px "JetBrains Mono" }}
            QPushButton:hover {{ background: {CYAN}; color: #04090e }}
            QPushButton:disabled {{ color: {LINE}; border-color: {LINE} }}
        """

    def place(self, w, h):
        self.put(self.link, 24, 22, w - 24 - 556, 46)
        self.put(self.go, w - 520, 22, 90, 46)
        self.put(self.playlist, w - 420, 22, 214, 46)
        self.put(self.skins, w - 196, 22, 80, 46)
        self.put(self.options, w - 106, 22, 82, 46)
        self.put(self.scroll, 342, 124, w - 342 - 28, h - 124 - 148)

    def paint(self, p, w, h):
        p.fillRect(QRectF(0, 0, w, h), QColor("#04090e"))
        p.setPen(QPen(QColor(61, 242, 255, 14), 1))
        for x in range(0, w, 32):
            p.drawLine(x, 0, x, h)
        for y in range(0, h, 32):
            p.drawLine(0, y, w, y)
        bottom = h - 128
        self.paint_player(p, QRectF(24, 88, 290, bottom - 104))
        states = [track.state for track in self.view.tracks]
        repeated, failed = states.count("repeated"), states.count("failed")
        new = len(states) - repeated - failed
        title = f"LOOT  novas {new} · repetidas {repeated} · falhas {failed}"
        self.box(p, QRectF(330, 88, w - 354, bottom - 104), title)
        self.paint_mission(p, QRectF(24, bottom, w - 48, 108))

    def box(self, p, area, title, color=LINE):
        p.setPen(QPen(QColor(color), 2))
        p.setBrush(QColor(8, 20, 30, 220))
        p.drawRect(area)
        text(p, area.x() + 14, area.y() + 24, title, mono(13), "#5f9bb0")

    def paint_player(self, p, area):
        title, info, mood = self.view.player
        color = {"idle": CYAN, "busy": RED, "ok": GREEN}[mood]
        blink = mood == "busy" and int(self.view.clock * 3) % 2
        self.box(p, area, "", "#5a1a22" if blink else color)
        height = min(area.height() - 90, (area.width() - 40) / WIDTH_TO_HEIGHT)
        width = height * WIDTH_TO_HEIGHT
        body = QRectF(area.center().x() - width / 2, area.y() + 14, width, height)
        track, tracks = self.view.hero, self.view.tracks
        paint_m2(
            p,
            body,
            color,
            track,
            cover=lambda size: self.covers.get(track, size),
            position=tracks.index(track) + 1 if track else 0,
            count=len(tracks),
            seconds=self.view.clock,
        )
        label = QRectF(area.x() + 8, body.bottom() + 6, area.width() - 16, 28)
        text_in(p, label, CENTER, title, mono(19), color)
        p.setFont(mono(12, Normal))
        p.setPen(QColor("#8fb7c4"))
        details = QRectF(area.x() + 12, label.bottom(), area.width() - 24, 36)
        wrap = Qt.TextFlag.TextWordWrap | Qt.AlignmentFlag.AlignHCenter
        p.drawText(details, int(wrap), info)

    def paint_mission(self, p, area):
        self.box(p, area, "MISSÃO")
        width = (area.width() - 28 - 36) / 4
        for i, (stage, name) in enumerate(STAGES.items()):
            done, x = self.view.stages[stage], area.x() + 14 + i * (width + 12)
            color = GREEN if done >= 1 else ORANGE if done else "#35505c"
            text(p, x, area.y() + 52, f"{i + 1}. {name.upper()}", mono(15), color)
            blocks = 16
            for n in range(blocks):
                block = QRectF(x + n * width / blocks, area.y() + 66, width / blocks - 3, 22)
                p.fillRect(block, QColor(color if n < round(done * blocks) else "#0f2430"))

    def paint_song(self, p, index, track, area):
        box = area.adjusted(2, 2, -10, -10)
        color = {
            "repeated": "#3a5560",
            "failed": RED,
            "ready": ORANGE,
            "on_player": GREEN,
        }.get(track.state, CYAN if track.at_work else LINE)
        p.setPen(QPen(QColor(color), 3 if track.at_work else 2))
        p.setBrush(QColor("#143445" if track is self.view.selected else "#0a1822"))
        p.drawRect(box)
        size = int(min(box.height() - 20, box.width() * 0.38))
        p.drawPixmap(
            int(box.x() + 8), int(box.y() + 8), self.covers.get(track, size, 0, track.faded)
        )
        x = box.x() + size + 18
        width = box.right() - x - 6
        p.setFont(mono(14))
        p.setPen(QColor("#5b7884" if track.faded else "white"))
        p.setClipRect(box)
        p.drawText(QRectF(x, box.y() + 8, width, 38), int(Qt.TextFlag.TextWordWrap), track.title)
        text(p, x, box.y() + 62, track.artist, mono(12, Normal), "#6f97a5", width)
        text(p, x, box.y() + 84, track.label().upper(), mono(12), color, width)
        if track.state == "downloading":
            bar = QRectF(box.x(), box.bottom() - 6, box.width() * track.fraction, 6)
            p.fillRect(bar, QColor(CYAN))
