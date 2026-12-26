"""Cover pictures, loaded in the background and kept in memory."""

from collections import deque
from contextlib import suppress

from PySide6.QtCore import QObject, QRectF, Qt, QThread, QUrl, Signal
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPainterPath, QPixmap
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkRequest

from m4a_music_sync.tagging import read_song

FILE_COVER = 240  # Pixels.
MOST_WAITING = 30  # More songs than the list shows at the same time.
FILE_COVERS = 200  # Large pictures of the player in memory, about 45 MB.


class FileReader(QThread):
    """Read the cover and the duration of the songs of the player that the window shows.

    The window asks again at each drawing, so the songs that left the list are forgotten.
    """

    read = Signal(object, QImage, int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.waiting = deque()
        self.asked = set()  # Files, until the window has the answer.
        self.at_work = False  # Until the window knows that the thread ended.
        self.finished.connect(self.on_finished)

    def ask(self, track):
        if track.file in self.asked:
            return
        self.asked.add(track.file)
        self.waiting.append(track)
        if len(self.waiting) > MOST_WAITING:
            with suppress(IndexError):  # The thread can take the last one now.
                self.asked.discard(self.waiting.popleft().file)
        self.start_reading()

    def start_reading(self):
        if self.waiting and not self.at_work:
            self.at_work = True
            self.start(QThread.Priority.LowPriority)

    def run(self):
        while True:
            try:
                track = self.waiting.pop()  # The last one is the one that the user looks at.
            except IndexError:
                return
            try:
                cover, duration = read_song(track.file)
            except OSError:
                self.asked.discard(track.file)  # The window can ask again after a connection.
                continue
            image = QImage.fromData(cover)
            if not image.isNull():
                image = image.scaled(
                    FILE_COVER,
                    FILE_COVER,
                    Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                    Qt.TransformationMode.SmoothTransformation,
                )
            self.read.emit(track, image, duration)

    def on_finished(self):
        self.at_work = False
        self.start_reading()

    def release(self):
        """Close the files of the player."""
        self.waiting.clear()
        self.wait()
        self.asked.clear()


class Covers(QObject):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.network = QNetworkAccessManager(self)
        self.originals = {}  # url: picture, or None while it loads.
        self.from_files = {}  # file: picture, or None for a song without a cover.
        self.drawn = {}
        self.reader = FileReader(self)
        self.reader.read.connect(self._read)
        self.reads_files = lambda: True

    def get(self, track, size, radius=0, faded=False):
        """A square picture of the song. A placeholder takes its place until it loads."""
        source = (track.file or track.cover_url) if track else ""
        key = (source, size, radius, faded)
        if source and key in self.drawn:
            return self.drawn[key]
        original = self._from_file(track) if track and track.file else self._original(source)
        if not original:
            source = source or (track.title if track else "")
            key = ("", source, size, radius, faded)
        if key not in self.drawn:
            self.drawn[key] = self._draw(original, source, size, radius, faded)
        return self.drawn[key]

    def forget(self, file):
        """Read this file again, because its cover changed."""
        self.from_files.pop(file, None)
        self.drawn = {key: picture for key, picture in self.drawn.items() if key[0] != file}

    def _from_file(self, track):
        if track.file not in self.from_files and self.reads_files():
            self.reader.ask(track)
        return self.from_files.get(track.file)

    def _read(self, track, image, duration):
        self.reader.asked.discard(track.file)
        track.duration = track.duration or duration
        self.from_files[track.file] = None if image.isNull() else QPixmap.fromImage(image)
        large = [file for file, picture in self.from_files.items() if picture]
        if len(large) > FILE_COVERS:
            del self.from_files[large[0]]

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

    def _draw(self, original, name, size, radius, faded):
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
        p.end()
        return result
