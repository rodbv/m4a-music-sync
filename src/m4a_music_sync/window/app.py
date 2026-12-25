"""The desktop window."""

import argparse
import shutil
import sys
from pathlib import Path

from PySide6.QtCore import QPoint, QTimer
from PySide6.QtGui import QFontDatabase, QKeySequence, QShortcut
from PySide6.QtWidgets import QApplication, QMenu, QMessageBox, QStackedWidget

from m4a_music_sync.links import clean_link, words_to_search
from m4a_music_sync.session import Session
from m4a_music_sync.settings import Settings, settings_folder
from m4a_music_sync.window.controller import Controller
from m4a_music_sync.window.covers import Covers
from m4a_music_sync.window.options import Options
from m4a_music_sync.window.skins import SKINS
from m4a_music_sync.window.view_model import ViewModel

FAST, SLOW = 40, 120  # Milliseconds between two pictures, at work and at rest.


class Window(QStackedWidget):
    def __init__(self, settings, folder):
        super().__init__()
        self.setWindowTitle("m4a-music-sync")
        self.setMinimumSize(1000, 720)
        self.settings, self.settings_path = settings, Path(folder) / "settings.json"
        self.view = ViewModel()
        self.controller = Controller(Session(settings, folder), self.view, self)
        covers = Covers(self)
        self.skins = {key: skin(self.view, covers) for key, skin in SKINS.items()}
        for skin in self.skins.values():
            self.addWidget(skin)
            skin.start.connect(self.start)
            skin.download.connect(self.download_found)
            skin.start_playlist.connect(self.start_playlist)
            skin.stop.connect(self.controller.cancel)
            skin.choose_skin.connect(self.show_skin_menu)
            skin.open_options.connect(self.open_options)
        self.use_skin(settings.skin if settings.skin in SKINS else next(iter(SKINS)))
        QShortcut(QKeySequence("Ctrl+T"), self, activated=self.use_next_skin)
        self.drawing = QTimer(self, interval=FAST, timeout=self.draw)
        self.drawing.start()

    def draw(self):
        interval = FAST if self.view.running else SLOW
        self.view.clock += self.drawing.interval() / 1000
        self.drawing.setInterval(interval)
        self.currentWidget().refresh()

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
            self.controller.start(link)
            self.currentWidget().link.clear()
        elif words := words_to_search(text):
            self.controller.search(words)
        else:
            self.view.notice = "Isso não é um link do YouTube"

    def download_found(self, video_id):
        """The other results stay in the list, so the user can choose more than one."""
        if self.view.running:
            self.view.notice = "Espere esta música terminar"
        else:
            link = f"https://www.youtube.com/watch?v={video_id}"
            self.controller.start(link, keep_songs=True)

    def start_playlist(self):
        if not self.settings.playlist:
            self.open_options()
        if self.settings.playlist:
            self.controller.start(self.settings.playlist)

    def open_options(self):
        """Return True when the user saves."""
        if not Options(self.settings, self).exec():
            return False
        self.settings.save(self.settings_path)
        self.controller.look_for_player()
        return True

    def closeEvent(self, event):
        if self.view.copying:
            QMessageBox.warning(self, "Copiando", "Espere a cópia para o player terminar.")
            event.ignore()
            return
        worker = self.controller.worker
        if worker and worker.isRunning():
            self.hide()
            self.controller.cancel()
            worker.wait()
        event.accept()


def load_fonts():
    for file in (Path(__file__).parent / "fonts").glob("*.ttf"):
        QFontDatabase.addApplicationFont(str(file))


def main():
    parser = argparse.ArgumentParser(description="Window of m4a-music-sync")
    parser.add_argument("--settings-folder", type=Path, default=settings_folder())
    args = parser.parse_args()
    app = QApplication(sys.argv[:1])
    app.setStyle("Fusion")
    load_fonts()
    if not shutil.which("ffmpeg"):
        QMessageBox.critical(None, "m4a-music-sync", "Falta instalar o FFmpeg.")
        sys.exit(1)
    settings = Settings.load(args.settings_folder / "settings.json")
    window = Window(settings, args.settings_folder)
    window.resize(1080, 760)
    window.show()
    if not settings.music_folder:
        QTimer.singleShot(0, window.open_options)
    sys.exit(app.exec())
