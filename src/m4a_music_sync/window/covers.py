"""Cover pictures, loaded in the background and kept in memory."""

from PySide6.QtCore import QObject, QRectF, Qt, QUrl
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPixmap
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkRequest


class Covers(QObject):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.network = QNetworkAccessManager(self)
        self.originals = {}  # url: picture, or None while it loads.
        self.drawn = {}

    def clear(self):
        self.originals.clear()
        self.drawn.clear()

    def get(self, track, size, radius=0, faded=False, tint=None):
        """A square picture of the song. A placeholder takes its place until it loads."""
        url = track.cover_url if track else ""
        original = self._original(url)
        name = url or (track.title if track else "")
        key = (name, original is not None, size, radius, faded, tint)
        if key not in self.drawn:
            self.drawn[key] = self._draw(original, name, size, radius, faded, tint)
        return self.drawn[key]

    def _original(self, url):
        if url and url not in self.originals:
            self.originals[url] = None
            reply = self.network.get(QNetworkRequest(QUrl(url)))
            reply.finished.connect(lambda: self._loaded(url, reply))
        return self.originals.get(url)

    def _loaded(self, url, reply):
        picture = QPixmap()
        if picture.loadFromData(reply.readAll()) and url in self.originals:
            self.originals[url] = picture
        reply.deleteLater()

    def _draw(self, original, name, size, radius, faded, tint):
        result = QPixmap(size, size)
        result.fill(Qt.GlobalColor.transparent)
        p = QPainter(result)
        p.setRenderHints(
            QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform
        )
        area = QRectF(0, 0, size, size)
        clip = QPainterPath()
        clip.addRoundedRect(area, radius, radius)
        p.setClipPath(clip)
        if original:
            side = min(original.width(), original.height())
            left, top = (original.width() - side) / 2, (original.height() - side) / 2
            p.drawPixmap(area, original, QRectF(left, top, side, side))
        else:
            p.fillRect(area, QColor.fromHsv(sum(map(ord, name)) % 360, 120, 90))
            font = QFont()
            font.setPixelSize(max(8, size // 2))
            p.setFont(font)
            p.setPen(QColor(255, 255, 255, 120))
            p.drawText(area, Qt.AlignmentFlag.AlignCenter, "♪")
        if faded:
            p.fillRect(area, QColor(10, 10, 16, 175))
        if tint:
            p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Multiply)
            p.fillRect(area, QColor(tint))
        p.end()
        return result
