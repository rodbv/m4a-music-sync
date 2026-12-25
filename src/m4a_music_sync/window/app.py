"""The desktop window."""

import argparse
import shutil
import sys
from pathlib import Path

from PySide6.QtCore import QLoggingCategory, QPoint, QTimer
from PySide6.QtGui import QFontDatabase, QKeySequence, QShortcut
from PySide6.QtWidgets import QApplication, QMenu, QMessageBox, QStackedWidget

from m4a_music_sync.links import clean_link, words_to_search
from m4a_music_sync.session import Session
from m4a_music_sync.settings import BrokenSettings, Settings, settings_file, settings_folder
from m4a_music_sync.single import ALREADY_OPEN, lock
from m4a_music_sync.states import SoundState
from m4a_music_sync.updates import start_installer
from m4a_music_sync.window.controller import Controller
from m4a_music_sync.window.covers import Covers
from m4a_music_sync.window.options import Options
from m4a_music_sync.window.skins import SKINS
from m4a_music_sync.window.sound import Sound
from m4a_music_sync.window.updater import Updater
from m4a_music_sync.window.view_model import ViewModel

FAST, SLOW = 40, 120  # Milliseconds between two pictures, at work and at rest.


class Window(QStackedWidget):
    def __init__(self, settings, folder):
        super().__init__()
        self.setWindowTitle("m4a-music-sync")
        self.setMinimumSize(1000, 720)
        session = Session(settings, folder)
        self.settings, self.settings_path = settings, session.settings_path
        self.view = ViewModel()
        self.controller = Controller(session, self.view, self)
        self.sound = Sound(session, self.view, self)
        self.sound.problem.connect(self.show_notice)
        self.updater = Updater(self, Path(folder))
        covers = Covers(self)
        self.skins = {key: skin(self.view, covers) for key, skin in SKINS.items()}
        for skin in self.skins.values():
            self.addWidget(skin)
            skin.start.connect(self.start)
            skin.download.connect(self.controller.add)
            skin.download_all.connect(self.controller.add_all)
            skin.switch_search.connect(self.controller.switch_search)
            skin.start_playlist.connect(self.start_playlist)
            skin.stop.connect(self.controller.cancel)
            skin.control.connect(self.sound.use)
            skin.select.connect(self.view.select)
            skin.eject.connect(self.controller.eject)
            skin.choose_skin.connect(self.show_skin_menu)
            skin.open_options.connect(lambda: self.open_options())
        self.use_skin(settings.skin if settings.skin in SKINS else next(iter(SKINS)))
        QShortcut(QKeySequence("Ctrl+T"), self, activated=self.use_next_skin)
        self.drawing = QTimer(self, interval=FAST, timeout=self.draw)
        self.drawing.start()

    def draw(self):
        sound_moves = self.view.sound in (SoundState.LOADING, SoundState.PLAYING)
        moving = self.view.running or self.view.searching or sound_moves
        interval = FAST if moving else SLOW
        self.sound.follow()
        self.view.clock += self.drawing.interval() / 1000
        self.drawing.setInterval(interval)
        self.currentWidget().refresh()

    def show_notice(self, text):
        self.view.notice = text

    def use_skin(self, key):
        """Change the look. The text in the link field and the work continue."""
        link = self.currentWidget().link.text()
        self.settings.skin = key
        self.setCurrentWidget(self.skins[key])
        self.currentWidget().link.setText(link)
        self.currentWidget().refresh()

    def use_next_skin(self):
        keys = list(SKINS)
        self.use_skin(keys[(keys.index(self.settings.skin) + 1) % len(keys)])
        self.settings.save(self.settings_path)

    def show_skin_menu(self, button):
        menu = QMenu(self)
        for key, skin in SKINS.items():
            action = menu.addAction(skin.name)
            action.setCheckable(True)
            action.setChecked(key == self.settings.skin)
            action.setData(key)
        if chosen := menu.exec(button.mapToGlobal(QPoint(0, button.height()))):
            self.use_skin(chosen.data())
            self.settings.save(self.settings_path)

    def start(self, text):
        if link := clean_link(text):
            self.controller.open_link(link)
            self.currentWidget().link.clear()
        elif words := words_to_search(text):
            self.controller.search(words)
            self.currentWidget().link.selectAll()
        else:
            self.view.notice = "Esse link não é do YouTube. Digite o nome da música"

    def start_playlist(self):
        if not self.settings.playlist:
            self.open_options()
        if self.settings.playlist:
            self.controller.download_link(self.settings.playlist)

    def choose_folders(self):
        """The first run needs only the folders. The playlist can wait."""
        self.open_options(folders_only=True)

    def open_options(self, folders_only=False):
        if Options(self.settings, self, folders_only).exec():
            self.settings.save(self.settings_path)
            self.controller.look_for_player()

    def closeEvent(self, event):
        if not self.controller.close():
            QMessageBox.warning(self, "Copiando", "Espere a cópia para o player terminar.")
            event.ignore()
            return
        self.hide()
        self.sound.close()
        self.controller.wait()
        self.updater.close()
        event.accept()


def load_fonts():
    for file in (Path(__file__).parent / "fonts").glob("*.ttf"):
        QFontDatabase.addApplicationFont(str(file))


def main():
    parser = argparse.ArgumentParser(description="Window of m4a-music-sync")
    parser.add_argument("--settings-folder", type=Path, default=settings_folder())
    args = parser.parse_args()
    # Without this, FFmpeg writes the details of each song on the terminal.
    QLoggingCategory.setFilterRules("qt.multimedia.*=false")
    app = QApplication(sys.argv[:1])
    app.setStyle("Fusion")
    load_fonts()
    if not shutil.which("ffmpeg"):
        QMessageBox.critical(None, "m4a-music-sync", "Falta instalar o FFmpeg.")
        sys.exit(1)
    if not (this_program := lock(args.settings_folder)):
        QMessageBox.critical(None, "m4a-music-sync", ALREADY_OPEN)
        sys.exit(1)
    try:
        settings = Settings.load(settings_file(args.settings_folder))
    except BrokenSettings as error:
        QMessageBox.critical(None, "m4a-music-sync", str(error))
        sys.exit(1)
    window = Window(settings, args.settings_folder)
    window.resize(1080, 760)
    window.show()
    if not settings.music_folder:
        QTimer.singleShot(0, window.choose_folders)
    window.updater.check()
    code = app.exec()
    this_program.unlock()
    if window.updater.installer:
        start_installer(window.updater.installer)
    sys.exit(code)
