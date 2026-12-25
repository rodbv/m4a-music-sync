"""The options dialog: both folders and the playlist."""

from pathlib import Path

from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)

from m4a_music_sync.links import clean_playlist_link
from m4a_music_sync.player import drive_label


class Options(QDialog):
    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.setWindowTitle("Opções")
        self.setMinimumWidth(560)
        self.setStyleSheet("""
            QDialog { background: #14141d } QLabel { color: white; font: 600 14px "Fira Sans" }
            QLineEdit { background: #232336; color: white; border: 1px solid #3a3a52;
                        padding: 8px; font: 14px "Fira Sans" }
            QPushButton { background: #2e2e44; color: white; border: none; padding: 9px 16px;
                          font: 600 14px "Fira Sans" }
            QPushButton:hover { background: #46466a }
        """)
        self.layout_ = QVBoxLayout(self)
        self.layout_.setSpacing(8)
        self.music = self.add_folder("Pasta das músicas no PC", str(settings.music_path))
        self.player = self.add_folder(
            "Pasta das músicas no player (conecte o player antes)", settings.player_folder
        )
        self.playlist = self.add_field("Link da sua playlist do YouTube", settings.playlist)
        self.problem = QLabel()
        self.problem.setStyleSheet("color: #ff5c7a")
        self.layout_.addWidget(self.problem)
        buttons = QDialogButtonBox()
        buttons.addButton("Cancelar", QDialogButtonBox.ButtonRole.RejectRole)
        buttons.addButton("Salvar", QDialogButtonBox.ButtonRole.AcceptRole).setDefault(True)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        self.layout_.addWidget(buttons)

    def add_field(self, title, value):
        field = QLineEdit(value)
        self.layout_.addWidget(QLabel(title))
        self.layout_.addWidget(field)
        return field

    def add_folder(self, title, value):
        field, row = QLineEdit(value), QHBoxLayout()
        choose = QPushButton("Escolher...")
        choose.setAutoDefault(False)
        choose.clicked.connect(lambda: self.choose(title, field))
        self.layout_.addWidget(QLabel(title))
        row.addWidget(field, 1)
        row.addWidget(choose)
        self.layout_.addLayout(row)
        return field

    def choose(self, title, field):
        start = field.text() or str(Path.home())
        if folder := QFileDialog.getExistingDirectory(self, title, start):
            field.setText(str(Path(folder)))

    def accept(self):
        """Store the options, or say what is wrong and stay open."""
        music, player = self.music.text().strip(), self.player.text().strip()
        playlist = clean_playlist_link(self.playlist.text())
        if not music:
            self.problem.setText("Escolha a pasta das músicas no PC.")
        elif self.playlist.text().strip() and not playlist:
            self.problem.setText("Esse não é o link de uma playlist do YouTube.")
        elif player and player != self.settings.player_folder and not Path(player).is_dir():
            self.problem.setText("A pasta do player não existe. O player está conectado?")
        else:
            if player != self.settings.player_folder:
                self.settings.player_label = drive_label(player) if player else ""
            self.settings.use_music_folder(music)
            self.settings.player_folder = player
            self.settings.playlist = playlist or ""
            super().accept()
