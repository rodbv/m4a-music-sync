"""Yellow slabs, cut corners and warning stripes."""

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainterPath, QPen

from m4a_music_sync.states import State
from m4a_music_sync.window.skins.base import (
    CENTER,
    LEFT,
    LIST_LEFT,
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
PANEL, LINE = "#12121a", "#34344a"


def cut(area, corner):
    """Rectangle with the top left and bottom right corners cut."""
    x, y, right, bottom = area.x(), area.y(), area.right(), area.bottom()
    return polygon(
        (x + corner, y),
        (right, y),
        (right, bottom - corner),
        (right - corner, bottom),
        (x, bottom),
        (x, y + corner),
    )


class Cyberpunk(Skin):
    name = "Cyberpunk"
    title_font = font(17, Black)
    detail_font = mono(13, Normal)
    label_font = mono(13)
    scroll_color = YELLOW
    message_color = CYAN
    capitals = True

    def style_sheet(self):
        return f"""
            QLineEdit {{ background: {BLACK}; color: {CYAN}; border: none;
                         border-left: 6px solid {RED}; padding: 0 12px;
                         font: 800 16px "JetBrains Mono" }}
            QPushButton {{ background: {BLACK}; color: {YELLOW}; border: none;
                           font: 800 15px "JetBrains Mono" }}
            #small, #order, #place {{ background: {PANEL}; color: {CYAN}; font-size: 13px;
                                      border: 1px solid {LINE} }}
            #place {{ border-bottom: 3px solid {LINE} }}
            #place:checked {{ color: {YELLOW}; border-bottom: 3px solid {YELLOW} }}
            #all {{ background: {YELLOW}; color: {BLACK}; font-size: 13px }}
            #stop {{ background: {RED}; color: white }}
            QPushButton:hover, #place:hover {{ background: {CYAN}; color: {BLACK} }}
            QPushButton:disabled {{ color: #77752a }}
            #small:disabled {{ color: #4d6a75 }}
            #stop:disabled {{ background: #5a1024; color: #c08a96 }}
        """

    def paint_background(self, p, w, h):
        background = QLinearGradient(0, 0, w, h)
        background.setColorAt(0, QColor("#0b0b12"))
        background.setColorAt(1, QColor("#1c0712"))
        p.fillRect(QRectF(0, 0, w, h), background)
        p.setPen(QPen(QColor(0, 0, 0, 45), 1))
        for y in range(104, h, 4):
            p.drawLine(0, y, w, y)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(YELLOW))
        edge = LIST_LEFT - 12
        p.drawPolygon(polygon((0, 0), (w, 0), (w, 66), (edge, 66), (edge - 24, 98), (0, 98)))
        text(p, 22, 58, "M4A//SYNC", font(48, Black, True), BLACK, edge - 40)
        for n in range(48):
            p.fillRect(QRectF(26 + n * 5, 72, 1 + n * 7 % 4, 16), QColor(BLACK))

    def paint_stage(self, p, area, number, name, done):
        color = CYAN if done >= 1 else YELLOW if done else LINE
        shape = cut(area, 9)
        p.setPen(QPen(QColor(color), 2))
        p.setBrush(QColor(PANEL))
        p.drawPolygon(shape)
        filled = QRectF(area.x(), area.y(), area.width() * done, area.height())
        rest = QRectF(filled.right(), area.y(), area.width() - filled.width(), area.height())
        if done:
            p.save()
            path = QPainterPath()
            path.addPolygon(shape)
            p.setClipPath(path)
            p.fillRect(filled, QColor(color))
            p.restore()
        label = area.adjusted(12, 0, -10, 0)
        # Drawn twice, so each part of a letter contrasts with what is behind it.
        for part, front in ((filled, BLACK), (rest, color if done else "#a0a0b4")):
            p.save()
            p.setClipRect(part)
            text_in(p, label, LEFT, name, mono(14), front)
            if done:
                text_in(p, label, RIGHT, "OK" if done >= 1 else f"{done:.0%}", mono(14), front)
            p.restore()

    def paint_player(self, p, area):
        body = fit_m2(area)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(YELLOW))
        p.drawPolygon(slanted(area.x() + 14, area.y() + 60, 230, area.height() - 120, 50))
        for move, color in ((-3, CYAN), (3, RED)):
            p.setBrush(QColor(color))
            p.drawRoundedRect(body.translated(move, 0), 9, 9)
        p.drawPolygon(slanted(area.x(), area.y() + 90, 14, area.height() - 180, 40))
        paint_song_on_m2(p, self, body, BLACK)

    def paint_status(self, p, area, mood):
        back, front = {
            "idle": ("#16161f", CYAN),
            "busy": (RED, "white"),
            "ok": (CYAN, BLACK),
        }[mood]
        p.fillRect(area, QColor(back))
        p.save()
        p.setClipRect(QRectF(0, area.y() - 6, area.width(), 10))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#3a3a48" if mood == "idle" else YELLOW))
        x = -40 + (self.view.clock * 30 % 28 if mood == "busy" else 0)
        while x < area.width():
            p.drawPolygon(slanted(x, area.y() - 6, 14, 10, 12))
            x += 28
        p.restore()
        text_in(p, area.adjusted(16, 0, 0, 0), LEFT, "//", self.status_font, front)
        return front

    def paint_row(self, p, box, track):
        now, selected = track.at_work, track is self.view.selected
        p.setPen(
            QPen(QColor(YELLOW if now else CYAN if selected else LINE), 2 if now or selected else 1)
        )
        p.setBrush(QColor("#22200a" if now else "#0c2228" if selected else PANEL))
        p.drawPolygon(cut(box, 10))
        if track.state == State.DOWNLOADING:
            width = (box.width() - 10) * track.fraction
            p.fillRect(QRectF(box.x(), box.bottom() - 4, width, 4), QColor(YELLOW))

    def paint_number(self, p, area, number):
        text_in(p, area, CENTER, f"{number:02d}", mono(13), "#7d7d94")

    def paint_tag(self, p, area, color):
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(color))
        p.drawPolygon(cut(area, 7))

    def tag_colors(self, track):
        return {
            State.FOUND: (YELLOW, BLACK),
            State.PLAYLIST: (YELLOW, BLACK),
            State.STORED: (YELLOW, BLACK),
            State.DELETED: (YELLOW, BLACK),
            State.REPEATED: ("#2b2b38", "#b0b0c0"),
            State.FAILED: (RED, "white"),
            State.READY: ("#083a40", CYAN),
            State.ON_PLAYER: (CYAN, BLACK),
        }.get(track.state, ("", YELLOW if track.at_work else "#a0a0b4"))
