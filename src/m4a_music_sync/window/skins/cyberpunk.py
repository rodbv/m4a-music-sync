"""Yellow slabs, cut corners and warning stripes."""

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainterPath, QPen

from m4a_music_sync.states import STAGES, State
from m4a_music_sync.window.skins.base import (
    CENTER,
    LEFT,
    RIGHT,
    Black,
    Normal,
    Skin,
    font,
    mono,
    polygon,
    slanted,
    text,
    text_in,
)
from m4a_music_sync.window.skins.m2 import fit_m2, paint_song_on_m2

YELLOW, RED, CYAN, BLACK = "#fcee0a", "#ff003c", "#00f0ff", "#08080c"
TAGS = {
    State.REPEATED: ("JÁ TEM", "#2b2b38", "#9a9aac"),
    State.FAILED: ("FALHOU", RED, "white"),
    State.READY: ("PRONTA", "#083a40", CYAN),
    State.ON_PLAYER: ("NO PLAYER", CYAN, BLACK),
}


def cut(x, y, w, h, c):
    """Rectangle with the top left and bottom right corners cut."""
    return polygon(
        (x + c, y), (x + w, y), (x + w, y + h - c), (x + w - c, y + h), (x, y + h), (x, y + c)
    )


def clip_to(p, shape):
    path = QPainterPath()
    path.addPolygon(shape)
    p.setClipPath(path)


class Cyberpunk(Skin):
    name = "Cyberpunk"
    song_height = 56
    scroll_color = YELLOW
    message_color = CYAN
    capitals = True

    def style_sheet(self):
        return f"""
            QLineEdit {{ background: {BLACK}; color: {CYAN}; border: none;
                         border-left: 6px solid {RED}; padding: 0 12px;
                         font: 800 15px "JetBrains Mono" }}
            QPushButton {{ background: {BLACK}; color: {YELLOW}; border: none;
                           font: 800 15px "JetBrains Mono" }}
            QPushButton:hover {{ background: {RED}; color: white }}
            QPushButton:disabled {{ color: #77752a }}
        """

    def __init__(self, view, covers):
        super().__init__(view, covers)
        for button in (self.skins, self.options, self.kind, self.order, self.all):
            button.setStyleSheet(
                f"QPushButton {{ background: #16161f; color: {CYAN}; font-size: 13px }}"
            )

    def place(self, w, h):
        self.put(self.link, w - 660, 20, 324, 46)
        self.put(self.go, w - 328, 20, 96, 46)
        self.put(self.playlist, w - 224, 20, 200, 46)
        self.put(self.skins, w - 224, 88, 96, 26)
        self.put(self.options, w - 120, 88, 96, 26)
        self.put(self.message, w - 654, 86, 420, 30)
        self.put(self.eject_button, 440, h - 56, 120, 40)
        left = 370
        self.put(self.kind, w - 144, 174, 120, 24)
        self.put(self.order, w - 280, 174, 128, 24)
        self.put(self.all, w - 418, 174, 130, 24)
        self.put(self.scroll, left, 202, w - left - 14, h - 202 - 90)

    def paint(self, p, w, h):
        background = QLinearGradient(0, 0, w, h)
        background.setColorAt(0, QColor("#0b0b12"))
        background.setColorAt(1, QColor("#1c0712"))
        p.fillRect(QRectF(0, 0, w, h), background)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(YELLOW))
        p.drawPolygon(polygon((0, 0), (w, 0), (w, 80), (420, 80), (396, 104), (0, 104)))
        text(p, 22, 62, "M4A//SYNC", font(48, Black, True), BLACK, w - 690)
        for n in range(26):
            p.fillRect(QRectF(262 + n * 5, 78, 1 + n * 7 % 4, 16), QColor(BLACK))
        self.paint_stages(p, w)
        self.paint_m2(p, h)
        self.paint_player(p, w, h)
        p.setPen(QPen(QColor(0, 0, 0, 45), 1))
        for y in range(104, h, 4):
            p.drawLine(0, y, w, y)

    def paint_stages(self, p, w):
        width = (w - 48 - 30) / 4
        for i, (stage, name) in enumerate(STAGES.items()):
            done, x = self.view.stages[stage], 24 + i * (width + 10)
            color = CYAN if done >= 1 else YELLOW if done else "#4a4a58"
            shape = cut(x, 128, width, 42, 12)
            p.setPen(QPen(QColor(color), 2))
            p.setBrush(QColor("#101018"))
            p.drawPolygon(shape)
            filled = QRectF(x, 128, width * done, 42)
            if done:
                p.save()
                clip_to(p, shape)
                p.fillRect(filled, QColor(color))
                p.restore()
            label = QRectF(x + 18, 128, width - 34, 42)
            rest = QRectF(filled.right(), 128, width - filled.width(), 42)
            # Drawn twice, so each part of a letter contrasts with what is behind it.
            for area, front in ((filled, BLACK), (rest, color if done else "#8a8a99")):
                p.save()
                p.setClipRect(area)
                text_in(p, label, LEFT, f"0{i + 1} {name.upper()}", mono(16), front)
                value = "OK" if done >= 1 else f"{done:.0%}"
                text_in(p, label, RIGHT, value, mono(16), front)
                p.restore()

    def paint_m2(self, p, h):
        area = QRectF(34, 192, 300, h - 192 - 92)
        body = fit_m2(area)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(YELLOW))
        p.drawPolygon(slanted(44, area.y() + 60, 230, area.height() - 120, 50))
        for move, color in ((-3, CYAN), (3, RED)):
            p.setBrush(QColor(color))
            p.drawRoundedRect(body.translated(move, 0), 9, 9)
        p.drawPolygon(slanted(24, area.y() + 90, 14, area.height() - 180, 40))
        paint_song_on_m2(p, self, body, BLACK)

    def paint_player(self, p, w, h):
        title, info, mood = self.view.player
        back, front = {
            "idle": ("#16161f", CYAN),
            "busy": (RED, "white"),
            "ok": (CYAN, BLACK),
        }[mood]
        p.fillRect(QRectF(0, h - 72, w, 72), QColor(back))
        p.save()
        p.setClipRect(QRectF(0, h - 80, w, 12))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#3a3a48" if mood == "idle" else YELLOW))
        x = -40 + (self.view.clock * 30 % 28 if mood == "busy" else 0)
        while x < w:
            p.drawPolygon(slanted(x, h - 80, 14, 12, 12))
            x += 28
        p.restore()
        big = font(34, Black, True)
        text(p, 24, h - 24, f"// {title}", big, front)
        area = QRectF(w * 0.42, h - 68, w * 0.58 - 24, 68)
        text_in(p, area, RIGHT, info, mono(14), front)

    def download_button(self, area):
        return QRectF(area.right() - 144, area.center().y() - 13, 126, 26)

    def paint_song(self, p, index, track, area):
        now, y = track.at_work, area.y() + 3
        width, height = area.width() - 4, area.height() - 7
        selected = track is self.view.selected
        border = YELLOW if now else CYAN if selected else "#2b2b38"
        p.setPen(QPen(QColor(border), 2 if now or selected else 1))
        p.setBrush(QColor("#22200a" if now else "#111119"))
        p.drawPolygon(cut(2, y, width, height, 10))
        if track.state == State.DOWNLOADING:
            bar = QRectF(2, y + height - 4, (width - 10) * track.fraction, 4)
            p.fillRect(bar, QColor(YELLOW))
        text(p, 14, y + 29, f"{index + 1:02d}", mono(13), "#5d5d70")
        p.drawPixmap(44, int(y + 5), self.covers.get(track, 38, 0, track.faded))
        color = "#6a6a7c" if track.faded else YELLOW if now else "white"
        text(p, 96, y + 21, track.title.upper(), font(17, Black), color, width - 250)
        text(p, 96, y + 40, track.artist, mono(12, Normal), "#8d8da0", width - 250)
        tag = self.download_button(area)
        label, back, front = TAGS.get(
            track.state, (track.label().upper(), "", YELLOW if now else "#6a6a7c")
        )
        if track.state == State.FOUND:
            back, front = YELLOW, BLACK
        if back:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(back))
            p.drawPolygon(cut(tag.x(), tag.y(), tag.width(), tag.height(), 7))
        text_in(p, tag, CENTER, label, mono(12), front)
