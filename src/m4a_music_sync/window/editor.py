"""The dialog that corrects a song."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import QSize, Qt, QThread, Signal
from PySide6.QtGui import QIcon, QImage, QPixmap
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
)

from m4a_music_sync.song import find_covers, find_names
from m4a_music_sync.window.options import STYLE

COVER, SMALL_COVER = 190, 44


class Finder(QThread):
    """Run `find_names` or `find_covers` without stopping the window."""

    found = Signal(object)

    def __init__(self, find, words, parent):
        super().__init__(parent)
        self.find, self.words = find, words

    def run(self):
        self.found.emit(self.find(self.words, ThreadPoolExecutor))


def thumbnail(content):
    """The colors of a picture in 8 x 8 points."""
    image = QImage.fromData(content).scaled(8, 8, mode=Qt.TransformationMode.SmoothTransformation)
    colors = [image.pixelColor(n % 8, n // 8) for n in range(64)] if not image.isNull() else []
    return [part for color in colors for part in (color.red(), color.green(), color.blue())]


def alike(one, other):
    """The same cover from two places differs a little."""
    if not one or not other:
        return False
    return sum(abs(a - b) for a, b in zip(one, other, strict=True)) / len(one) < 10


class Editor(QDialog):
    """After `exec`, `song` has the names of the fields, and the address of a new cover."""

    def __init__(self, song, cover, parent=None):
        super().__init__(parent)
        self.song, self.finder = replace(song, cover_url=""), None
        self.setWindowTitle("Corrigir música")
        self.setMinimumWidth(620)
        self.setStyleSheet(STYLE)
        layout, top, form = QVBoxLayout(self), QHBoxLayout(), QFormLayout()
        self.title, self.artist, self.album = map(QLineEdit, (song.title, song.artist, song.album))
        for name, field in (
            ("Música", self.title),
            ("Artista", self.artist),
            ("Álbum", self.album),
        ):
            form.addRow(name, field)
        side = QVBoxLayout()
        self.cover = QLabel()
        self.cover.setFixedSize(COVER, COVER)
        side.addWidget(self.cover)
        self.before = self.button("‹", lambda: self.show_option(self.place - 1))
        self.after = self.button("›", self.next_cover)
        self.count = QLabel()
        steps = QHBoxLayout()
        steps.addWidget(self.before)
        steps.addWidget(self.count, 1, Qt.AlignmentFlag.AlignCenter)
        steps.addWidget(self.after)
        side.addLayout(steps)
        side.addWidget(self.button("Do PC...", self.choose_picture))
        self.start_options("", cover)
        for field in (self.title, self.artist):
            # Other names can have other covers.
            field.textChanged.connect(lambda: self.show_option(self.place))
        top.addLayout(form, 1)
        top.addLayout(side)
        layout.addLayout(top)
        self.search = self.button("Procurar nome e capa certos", self.find_names)
        layout.addWidget(self.search)
        self.results = QListWidget()
        self.results.setIconSize(QSize(SMALL_COVER, SMALL_COVER))
        self.results.setMinimumHeight(4 * (SMALL_COVER + 8))
        self.results.itemClicked.connect(self.use)
        self.results.hide()
        layout.addWidget(self.results)
        self.problem = QLabel()
        layout.addWidget(self.problem)
        self.delete = False  # The user wants this song out of the player.
        buttons = QDialogButtonBox()
        delete = self.button("Apagar do player...", self.choose_delete)
        buttons.addButton(delete, QDialogButtonBox.ButtonRole.ResetRole)
        buttons.addButton("Cancelar", QDialogButtonBox.ButtonRole.RejectRole)
        buttons.addButton("Salvar", QDialogButtonBox.ButtonRole.AcceptRole).setDefault(True)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def button(self, text, action):
        button = QPushButton(text)
        button.setAutoDefault(False)
        button.clicked.connect(action)
        return button

    def show_cover(self, content):
        picture = QPixmap()
        self.cover.clear()
        if content and picture.loadFromData(content):
            fill = Qt.AspectRatioMode.KeepAspectRatioByExpanding
            smooth = Qt.TransformationMode.SmoothTransformation
            self.cover.setPixmap(picture.scaled(COVER, COVER, fill, smooth))

    def start_options(self, address, content):
        """This cover is the first option. The others come when the user asks for the next one."""
        self.options, self.searched = [(address, content)], ""
        self.show_option(0)

    def show_option(self, place):
        self.place = place
        address, content = self.options[place]
        self.song = replace(self.song, cover_url=address)
        self.show_cover(content)
        self.count.setText(f"{place + 1} de {len(self.options)}" if self.searched else "")
        self.before.setEnabled(place > 0)
        self.after.setEnabled(place + 1 < len(self.options) or self.words() != self.searched)

    def next_cover(self):
        if self.place + 1 < len(self.options):
            self.show_option(self.place + 1)
        elif self.words() != self.searched:
            self.searched = self.words()
            self.start(find_covers, self.add_covers)

    def add_covers(self, covers):
        self.finish_search()
        seen = [thumbnail(content) for _, content in self.options]
        for address, content in covers:
            small = thumbnail(content)
            if not any(alike(small, other) for other in seen):
                self.options.append((address, content))
                seen.append(small)
        more = self.place + 1 < len(self.options)
        self.problem.setText("" if more else "Não achei outra capa")
        self.show_option(self.place + more)

    def choose_picture(self):
        kinds = "Imagens (*.jpg *.jpeg *.png *.webp)"
        file, _ = QFileDialog.getOpenFileName(self, "Escolha a capa", str(Path.home()), kinds)
        if file:
            self.start_options(Path(file).as_uri(), Path(file).read_bytes())

    def words(self):
        return f"{self.artist.text()} {self.title.text()}"

    def find_names(self):
        self.start(find_names, self.show_results)

    def start(self, find, show):
        for button in (self.search, self.before, self.after):
            button.setEnabled(False)
        self.problem.setText("Procurando...")
        self.finder = Finder(find, self.words(), self)
        self.finder.found.connect(show)
        self.finder.start()

    def finish_search(self):
        self.search.setEnabled(True)
        self.show_option(self.place)

    def show_results(self, songs):
        self.results.clear()
        for song, cover in songs:
            minutes = f"{song.duration // 60}:{song.duration % 60:02d}"
            text = f"{song.title}\n{song.artist} · {song.album} · {minutes}"
            picture = QPixmap()
            picture.loadFromData(cover)
            item = QListWidgetItem(QIcon(picture), text)
            item.setData(Qt.ItemDataRole.UserRole, (song, cover))
            self.results.addItem(item)
        self.results.setVisible(bool(songs))
        self.finish_search()
        found = "Clique na música certa"
        self.problem.setText(found if songs else "Não achei. Mude os nomes e procure de novo")

    def use(self, item):
        song, cover = item.data(Qt.ItemDataRole.UserRole)
        self.title.setText(song.title)
        self.artist.setText(song.artist)
        self.album.setText(song.album)
        self.song = song
        self.start_options(song.cover_url, cover)
        self.problem.setText("Confira e aperte Salvar")

    def choose_delete(self):
        self.delete = True
        super().accept()

    def accept(self):
        title, artist, album = (
            field.text().strip() for field in (self.title, self.artist, self.album)
        )
        if not title or not artist:
            self.problem.setText("A música precisa de nome e artista")
            return
        self.song = replace(self.song, title=title, artist=artist, album=album or artist)
        super().accept()

    def done(self, result):
        if self.finder:
            self.finder.wait()
        super().done(result)
