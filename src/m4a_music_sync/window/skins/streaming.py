"""Dark music app: purple and lime."""

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient

from m4a_music_sync.states import STAGES, State
from m4a_music_sync.window.skins.base import (
    CENTER,
    LEFT,
    RIGHT,
    Black,
    Bold,
    DemiBold,
    Skin,
    font,
    text,
    text_in,
)
from m4a_music_sync.window.skins.m2 import fit_m2, paint_song_on_m2

PURPLE, LIME, DARK = "#8b5cff", "#c6ff4a", "#12121c"


class Streaming(Skin):
    name = "Streaming"
    song_height = 70
    scroll_color = "#3a3a52"
    message_color = LIME
    version_align = LEFT

    def style_sheet(self):
        return f"""
            QLineEdit {{ background: #232336; color: white; border: 2px solid #232336;
                         border-radius: 22px; padding: 0 18px; font: 16px "Fira Sans" }}
            QLineEdit:focus {{ border-color: {PURPLE} }}
            QPushButton {{ background: #232336; color: white; border: none; border-radius: 22px;
                           font: 600 16px "Fira Sans" }}
            QPushButton:hover {{ background: #3a3a55 }}
            #eject {{ background: #3a3a55; border-radius: 15px; font-size: 14px }}
            #kind, #order, #all {{ border-radius: 13px; font-size: 14px }}
            #eject:hover {{ background: #55557a }}
            QPushButton:disabled {{ color: #6b6b80 }}
        """

    def __init__(self, view, covers):
        super().__init__(view, covers)
        self.go.setStyleSheet(f"QPushButton {{ background: {PURPLE} }}")
        self.stop_button.setStyleSheet(
            f"QPushButton:enabled {{ background: {LIME}; color: {DARK} }}"
        )

    def place(self, w, h):
        self.put(self.stop_button, 22, 142, 206, 46)
        self.put(self.skins, 22, 200, 98, 46)
        self.put(self.options, 130, 200, 98, 46)
        self.put(self.words, 280, 26, w - 280 - 144, 46)
        self.put(self.go, w - 130, 26, 106, 46)
        self.put(self.message, 282, 72, w - 300, 22)
        self.put(self.eject_button, 38, h - 60, 174, 30)
        self.put(self.kind, w - 134, 137, 110, 27)
        self.put(self.order, w - 252, 137, 110, 27)
        self.put(self.all, w - 376, 137, 116, 27)
        self.put(self.scroll, 280, 166, w - 290, h - 176)

    def paint(self, p, w, h):
        p.fillRect(QRectF(0, 0, w, h), QColor(DARK))
        p.fillRect(QRectF(0, 0, 250, h), QColor("#0b0b12"))
        text(p, 22, 60, "Minhas", font(34, Black), "white")
        text(p, 22, 100, "Músicas", font(34, Black), "white")
        self.paint_stages(p, w)
        area = QRectF(22, 262, 206, h - 262 - 168)
        paint_song_on_m2(p, self, fit_m2(area), "#3a3a52")
        self.paint_player(p, h)

    def paint_stages(self, p, w):
        width = (w - 304) / 4
        for i, (stage, name) in enumerate(STAGES.items()):
            done, x = self.view.stages[stage], 280 + i * width
            color = LIME if done >= 1 else "white" if done else "#6b6b80"
            text(p, x, 110, name, font(16, DemiBold), color)
            if done:
                label = "✓" if done >= 1 else f"{done:.0%}"
                area = QRectF(x, 92, width - 18, 24)
                text_in(p, area, RIGHT, label, font(14, Bold), color)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#2a2a3a"))
            p.drawRoundedRect(QRectF(x, 124, width - 18, 8), 4, 4)
            if done:
                gradient = QLinearGradient(x, 0, x + width, 0)
                gradient.setColorAt(0, QColor(PURPLE))
                gradient.setColorAt(1, QColor(LIME))
                p.setBrush(gradient)
                p.drawRoundedRect(QRectF(x, 124, max(8, (width - 18) * done), 8), 4, 4)

    def paint_player(self, p, h):
        title, info, mood = self.view.player
        back, front = {
            "idle": ("#1c1c2a", "white"),
            "busy": ("#ff3d5e", "white"),
            "ok": (LIME, DARK),
        }[mood]
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(back))
        p.drawRoundedRect(QRectF(22, h - 152, 206, 130), 16, 16)
        p.setPen(QColor(front))
        wrap = Qt.TextFlag.TextWordWrap
        p.setFont(font(20, Black))
        p.drawText(QRectF(38, h - 140, 178, 54), wrap, title)
        p.setFont(font(14))
        p.drawText(QRectF(38, h - 84, 178, 58), wrap, info)

    def download_button(self, area):
        return QRectF(area.right() - 138, area.center().y() - 18, 122, 34)

    def paint_song(self, p, index, track, area):
        box = area.adjusted(0, 2, -6, -4)
        p.setPen(Qt.PenStyle.NoPen)
        if track.at_work or track is self.view.selected:
            p.setBrush(QColor("#232336"))
            p.drawRoundedRect(box, 12, 12)
            if track.state == State.DOWNLOADING:
                p.setBrush(QColor("#38305f"))
                width = max(24, box.width() * track.fraction)
                p.drawRoundedRect(QRectF(box.x(), box.y(), width, box.height()), 12, 12)
        y = area.y()
        p.drawPixmap(10, int(y + 8), self.covers.get(track, 52, 8, track.faded))
        width = area.width() - 78 - 160
        color = "#77778c" if track.faded else "white"
        text(p, 78, y + 31, track.title, font(17, DemiBold), color, width)
        text(p, 78, y + 52, track.artist, font(14), "#8d8da6", width)
        color = {State.FAILED: "#ff5c7a", State.READY: LIME, State.ON_PLAYER: LIME}.get(
            track.state, "#a99cff" if track.at_work else "#6b6b80"
        )
        if track.state in (State.FOUND, State.PLAYLIST):
            button = self.download_button(area)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(PURPLE))
            p.drawRoundedRect(button, 17, 17)
            text_in(p, button, CENTER, track.label().capitalize(), font(14, DemiBold), "white")
            return
        text_in(p, box.adjusted(0, 0, -16, 0), RIGHT, track.label(), font(14, DemiBold), color)
