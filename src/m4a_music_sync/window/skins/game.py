"""Game inventory: each song is an item in a slot."""

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPen

from m4a_music_sync.states import STAGES, State
from m4a_music_sync.window.skins.base import CENTER, Normal, Skin, mono, text, text_in
from m4a_music_sync.window.skins.m2 import fit_m2, paint_song_on_m2

CYAN, ORANGE, GREEN, RED, LINE = "#3df2ff", "#ffa630", "#6dff7a", "#ff4d5e", "#1d4454"


class Game(Skin):
    name = "Game"
    columns = 3
    song_height = 124
    scroll_color = LINE
    message_color = ORANGE
    capitals = True

    def style_sheet(self):
        return f"""
            QLineEdit {{ background: #07111a; color: {CYAN}; border: 2px solid {LINE};
                         font: 16px "JetBrains Mono"; padding: 0 12px }}
            QLineEdit:focus {{ border-color: {CYAN} }}
            QPushButton {{ background: #0c2430; color: {CYAN}; border: 2px solid {CYAN};
                           font: 800 14px "JetBrains Mono" }}
            QPushButton:hover {{ background: {CYAN}; color: #04090e }}
            #kind, #order, #all {{ font-size: 12px; border-width: 1px }}
            QPushButton:disabled {{ color: {LINE}; border-color: {LINE} }}
        """

    def place(self, w, h):
        self.put(self.link, 24, 22, w - 24 - 556, 46)
        self.put(self.go, w - 520, 22, 90, 46)
        self.put(self.playlist, w - 420, 22, 214, 46)
        self.put(self.skins, w - 196, 22, 80, 46)
        self.put(self.options, w - 106, 22, 82, 46)
        self.put(self.message, 26, 67, w - 50, 21)
        self.put(self.eject_button, 94, h - 186, 150, 32)
        self.put(self.kind, w - 132, 93, 96, 26)
        self.put(self.order, w - 238, 93, 100, 26)
        self.put(self.all, w - 344, 93, 100, 26)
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
        repeated, failed = states.count(State.REPEATED), states.count(State.FAILED)
        new = len(states) - repeated - failed - states.count(State.FOUND)
        title = f"novas {new} · repetidas {repeated} · falhas {failed}"
        self.box(p, QRectF(330, 88, w - 354, bottom - 104), title)
        self.paint_stages(p, QRectF(24, bottom, w - 48, 108))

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
        body = fit_m2(area.adjusted(20, 14, -20, -114))
        paint_song_on_m2(p, self, body, color)
        label = QRectF(area.x() + 8, body.bottom() + 6, area.width() - 16, 28)
        text_in(p, label, CENTER, title, mono(19), color)
        p.setFont(mono(12, Normal))
        p.setPen(QColor("#8fb7c4"))
        details = QRectF(area.x() + 12, label.bottom(), area.width() - 24, 36)
        wrap = Qt.TextFlag.TextWordWrap | Qt.AlignmentFlag.AlignHCenter
        p.drawText(details, int(wrap), info)

    def paint_stages(self, p, area):
        self.box(p, area, "PROGRESSO")
        width = (area.width() - 28 - 36) / 4
        for i, (stage, name) in enumerate(STAGES.items()):
            done, x = self.view.stages[stage], area.x() + 14 + i * (width + 12)
            color = GREEN if done >= 1 else ORANGE if done else "#35505c"
            text(p, x, area.y() + 52, f"{i + 1}. {name.upper()}", mono(15), color)
            blocks = 16
            for n in range(blocks):
                block = QRectF(x + n * width / blocks, area.y() + 66, width / blocks - 3, 22)
                p.fillRect(block, QColor(color if n < round(done * blocks) else "#0f2430"))

    def download_button(self, area):
        box = area.adjusted(2, 2, -10, -10)
        left = box.x() + self.cover_size(box) + 16
        return QRectF(left, box.y() + 72, box.right() - left - 8, 28)

    @staticmethod
    def cover_size(box):
        return int(min(box.height() - 20, box.width() * 0.38))

    def paint_song(self, p, index, track, area):
        box = area.adjusted(2, 2, -10, -10)
        color = {
            State.REPEATED: "#3a5560",
            State.FAILED: RED,
            State.READY: ORANGE,
            State.ON_PLAYER: GREEN,
        }.get(track.state, CYAN if track.at_work or track is self.view.selected else LINE)
        p.setPen(QPen(QColor(color), 3 if track.at_work else 2))
        p.setBrush(QColor("#143445" if track is self.view.selected else "#0a1822"))
        p.drawRect(box)
        size = self.cover_size(box)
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
        if track.state == State.FOUND:
            button = self.download_button(area)
            p.fillRect(button, QColor(CYAN))
            text_in(p, button, CENTER, track.label().upper(), mono(12), "#04090e")
        else:
            text(p, x, box.y() + 84, track.label().upper(), mono(12), color, width)
        if track.state == State.DOWNLOADING:
            bar = QRectF(box.x(), box.bottom() - 6, box.width() * track.fraction, 6)
            p.fillRect(bar, QColor(CYAN))
