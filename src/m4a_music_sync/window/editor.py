"""The dialog that corrects a song."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import QSize, Qt, QThread, Signal
from PySide6.QtGui import QIcon, QPixmap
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

from m4a_music_sync.song import find_names
from m4a_music_sync.window.options import STYLE

COVER, SMALL_COVER = 150, 44


class NamesFinder(QThread):
    found = Signal(object)  # Songs with the bytes of their covers.

    def __init__(self, words, parent):
        super().__init__(parent)
        self.words = words

    def run(self):
        self.found.emit(find_names(self.words, ThreadPoolExecutor))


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
        self.show_cover(cover)
        side.addWidget(self.cover)
        side.addWidget(self.button("Outra imagem...", self.choose_picture))
        top.addLayout(form, 1)
        top.addLayout(side)
        layout.addLayout(top)
        self.search = self.button("Procurar nome e capa certos", self.find)
        layout.addWidget(self.search)
        self.results = QListWidget()
        self.results.setIconSize(QSize(SMALL_COVER, SMALL_COVER))
        self.results.setMinimumHeight(4 * (SMALL_COVER + 8))
        self.results.itemClicked.connect(self.use)
        self.results.hide()
        layout.addWidget(self.results)
        self.problem = QLabel()
        layout.addWidget(self.problem)
        buttons = QDialogButtonBox()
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
        if content and picture.loadFromData(content):
            fill = Qt.AspectRatioMode.KeepAspectRatioByExpanding
            smooth = Qt.TransformationMode.SmoothTransformation
            self.cover.setPixmap(picture.scaled(COVER, COVER, fill, smooth))

    def choose_picture(self):
        kinds = "Imagens (*.jpg *.jpeg *.png *.webp)"
        file, _ = QFileDialog.getOpenFileName(self, "Escolha a capa", str(Path.home()), kinds)
        if file:
            self.song = replace(self.song, cover_url=Path(file).as_uri())
            self.show_cover(Path(file).read_bytes())

    def find(self):
        self.search.setEnabled(False)
        self.problem.setText("Procurando...")
        self.finder = NamesFinder(f"{self.artist.text()} {self.title.text()}", self)
        self.finder.found.connect(self.show_results)
        self.finder.start()

    def show_results(self, songs):
        self.search.setEnabled(True)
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
        found = "Clique na música certa"
        self.problem.setText(found if songs else "Não achei. Mude os nomes e procure de novo")

    def use(self, item):
        self.song, cover = item.data(Qt.ItemDataRole.UserRole)
        self.title.setText(self.song.title)
        self.artist.setText(self.song.artist)
        self.album.setText(self.song.album)
        self.show_cover(cover)
        self.problem.setText("Confira e aperte Salvar")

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
