"""The options dialog: both folders and the playlist."""

from pathlib import Path

from PySide6.QtCore import QTimer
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

from m4a_music_sync.drives import drive_label, usb_drives
from m4a_music_sync.links import clean_playlist_link

NO_DRIVE = """Conecte o player no USB para ele aparecer aqui.
No Linux, abra o player uma vez no gerenciador de arquivos.
Você também pode fazer isso depois, em Opções."""


class Options(QDialog):
    def __init__(self, settings, parent=None, folders_only=False):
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
        self.player = self.add_folder("Pasta das músicas no player", settings.player_folder)
        self.drives, self.first_run = None, folders_only
        self.player_chosen = False  # Now, in this dialog.
        self.drive_buttons = QVBoxLayout()
        self.layout_.addLayout(self.drive_buttons)
        self.look_for_drives()
        QTimer(self, interval=1000, timeout=self.look_for_drives).start()
        self.playlist = QLineEdit(settings.playlist)
        if not folders_only:
            self.layout_.addWidget(QLabel("Link da sua playlist do YouTube"))
            self.layout_.addWidget(self.playlist)
        self.problem = QLabel()
        self.problem.setStyleSheet("color: #ff5c7a")
        self.layout_.addWidget(self.problem)
        buttons = QDialogButtonBox()
        buttons.addButton("Cancelar", QDialogButtonBox.ButtonRole.RejectRole)
        buttons.addButton("Salvar", QDialogButtonBox.ButtonRole.AcceptRole).setDefault(True)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        self.layout_.addWidget(buttons)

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

    def look_for_drives(self):
        """Offer each connected USB drive. On the first run, a single drive is chosen at once."""
        drives = usb_drives()
        if drives == self.drives:
            return
        self.drives = drives
        while old := self.drive_buttons.takeAt(0):
            old.widget().deleteLater()
        for drive in drives:
            button = QPushButton(drive.label)
            button.setAutoDefault(False)
            button.clicked.connect(lambda _, songs=drive.songs: self.set_folder(self.player, songs))
            self.drive_buttons.addWidget(button)
        if not drives:
            self.drive_buttons.addWidget(QLabel(NO_DRIVE))
        elif self.first_run and len(drives) == 1 and not self.player.text():
            self.set_folder(self.player, drives[0].songs)

    def choose(self, title, field):
        start = field.text() or str(Path.home())
        if folder := QFileDialog.getExistingDirectory(self, title, start):
            self.set_folder(field, Path(folder))

    def set_folder(self, field, folder):
        field.setText(str(folder))
        self.player_chosen |= field is self.player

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
            # On Windows, another player can have the same letter, and so the same folder.
            if player != self.settings.player_folder or self.player_chosen:
                self.settings.player_label = drive_label(player) if player else ""
            self.settings.use_music_folder(music)
            self.settings.player_folder = player
            self.settings.playlist = playlist or ""
            super().accept()
