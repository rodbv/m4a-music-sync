"""The desktop window."""

import argparse
import shutil
import sys
from pathlib import Path

from PySide6.QtCore import QLoggingCategory, QPoint, QTimer
from PySide6.QtGui import QFontDatabase, QKeySequence, QShortcut
from PySide6.QtWidgets import QApplication, QInputDialog, QMenu, QMessageBox, QStackedWidget

from m4a_music_sync.naming import file_name
from m4a_music_sync.playlists import song_id
from m4a_music_sync.session import Session
from m4a_music_sync.settings import BrokenSettings, Settings, settings_file, settings_folder
from m4a_music_sync.single import ALREADY_OPEN, lock
from m4a_music_sync.song import Song
from m4a_music_sync.states import SoundState
from m4a_music_sync.tagging import read_names, read_song
from m4a_music_sync.updates import start_installer
from m4a_music_sync.window.controller import Controller
from m4a_music_sync.window.covers import Covers
from m4a_music_sync.window.editor import Editor
from m4a_music_sync.window.options import Options
from m4a_music_sync.window.skins import SKINS
from m4a_music_sync.window.sound import Sound
from m4a_music_sync.window.updater import Updater
from m4a_music_sync.window.view_model import DELETED, ViewModel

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
        self.covers = Covers(self)
        self.controller.song_changed.connect(self.covers.forget)
        self.covers.reads_files = lambda: self.view.can_read_player
        self.search_text = ""  # Stays here while the field filters the songs of the player.
        self.skins = {key: skin(self.view, self.covers) for key, skin in SKINS.items()}
        for skin in self.skins.values():
            self.addWidget(skin)
            skin.search.connect(self.search)
            skin.open_playlist.connect(self.controller.open_playlist)
            skin.download.connect(self.controller.add)
            skin.download_all.connect(self.controller.add_all)
            skin.switch_search.connect(self.switch_search)
            skin.stop.connect(self.controller.cancel)
            skin.control.connect(self.sound.use)
            skin.select.connect(self.view.select)
            skin.eject.connect(self.eject)
            skin.play_song.connect(self.sound.play_song)
            skin.change_order.connect(self.change_order)
            skin.choose_playlist.connect(self.show_playlists)
            skin.add_to_playlist.connect(self.show_playlists_of)
            skin.edit.connect(self.edit_song)
            skin.restore.connect(self.restore_song)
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
        """Change the look. The words of the search and the work continue."""
        words = self.currentWidget().words.text()
        self.settings.skin = key
        self.setCurrentWidget(self.skins[key])
        self.currentWidget().words.setText(words)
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

    def search(self, words):
        self.controller.search(words)
        self.currentWidget().words.selectAll()

    def switch_search(self, place):
        """The field has two uses: words for YouTube, and a filter for the songs of the player."""
        field, filtered = self.currentWidget().words, self.view.shows_player
        text = field.text()
        self.controller.switch_search(place)
        if self.view.shows_player != filtered:
            field.setText(self.search_text if filtered else "")
            self.view.filter_player("")
            self.search_text = text
        self.currentWidget().scroll.verticalScrollBar().setValue(0)
        field.setFocus()

    def show_playlists(self, button):
        """Choose which songs the list shows."""
        menu = QMenu(self)
        for name in ("", *sorted(self.view.playlists, key=str.casefold)):
            count = len(self.view.songs_of(name))
            action = menu.addAction(f"{name or 'Todas as músicas'} ({count})".replace("&", "&&"))
            action.setCheckable(True)
            action.setChecked(name == self.view.playlist)
            action.setData(name)
        if self.view.deleted_songs:
            menu.addSeparator()
            action = menu.addAction(f"Apagadas ({len(self.view.deleted_songs)})")
            action.setCheckable(True)
            action.setChecked(self.view.playlist == DELETED)
            action.setData(DELETED)
        delete, current = None, self.view.playlist
        if current in self.view.playlists:
            menu.addSeparator()
            delete = menu.addAction(f"Apagar {current}...".replace("&", "&&"))
        chosen = menu.exec(button.mapToGlobal(QPoint(0, button.height())))
        if chosen and chosen is delete:
            self.delete_playlist(current, f"Apagar a playlist {current}?")
        elif chosen and chosen.data() in ("", DELETED, *self.view.playlists):
            self.view.open_player_playlist(chosen.data())
            self.currentWidget().scroll.verticalScrollBar().setValue(0)
            self.currentWidget().refresh()

    def show_playlists_of(self, track, place):
        """The playlists with a mark have the song. A click puts it there, or takes it out."""
        menu = QMenu(self)
        for name in sorted(self.view.playlists, key=str.casefold):
            action = menu.addAction(name.replace("&", "&&"))
            action.setCheckable(True)
            action.setChecked(song_id(track.path) in self.view.playlists[name])
            action.setData(name)
        menu.addSeparator()
        new = menu.addAction("Nova playlist...")
        chosen = menu.exec(place)
        if not chosen:
            return
        name = self.ask_playlist_name() if chosen is new else chosen.data()
        if name:
            self.controller.change_playlist(name, track)
            if self.view.playlists.get(name) == []:
                self.delete_playlist(name, f"{name} ficou vazia. Apagar a playlist?")
            self.currentWidget().refresh()

    def delete_playlist(self, name, question):
        if self.ask(question, "As músicas continuam no player.", "Apagar"):
            self.controller.delete_playlist(name)
            self.currentWidget().refresh()

    def ask(self, question, detail, yes):
        box = QMessageBox(QMessageBox.Icon.Question, "m4a-music-sync", question, parent=self)
        box.setInformativeText(detail)
        confirm = box.addButton(yes, QMessageBox.ButtonRole.AcceptRole)
        box.setDefaultButton(box.addButton("Cancelar", QMessageBox.ButtonRole.RejectRole))
        box.exec()
        return box.clickedButton() is confirm

    def edit_song(self, track):
        if self.view.running:
            self.show_notice("Espere as músicas da fila terminarem para corrigir")
            return
        if not track.file.lower().endswith(".m4a"):
            self.show_notice("Só dá para corrigir músicas .m4a")
            return
        title, artist, album = read_names(track.file)
        song = Song(artist or track.artist, title or track.title, album or artist or track.artist)
        editor = Editor(song, self.cover_of(track), self)
        if not editor.exec():
            return
        question = f"Apagar {track.title} do player?"
        detail = "Ela vai para Apagadas, e dá para devolver depois."
        if not editor.delete or self.ask(question, detail, "Apagar"):
            self.release_files()
            if editor.delete:
                self.controller.delete(track)
            else:
                self.controller.edit(track, editor.song)

    @staticmethod
    def cover_of(track):
        try:
            return read_song(track.file)[0]
        except OSError:
            return b""

    def ask_playlist_name(self):
        """A free name, as the file of the playlist can have it. Empty after a cancel."""
        text, ok = QInputDialog.getText(self, "Nova playlist", "Nome da playlist:")
        if not ok or not text.strip():
            return ""
        name = file_name(text)
        if name.casefold() in map(str.casefold, self.view.playlists):
            self.show_notice(f"Você já tem uma playlist {name}")
            return ""
        return name

    def change_order(self):
        if self.view.shows_player:
            self.sound.use_next_order()
        else:
            self.view.use_next_order()
        self.currentWidget().refresh()

    def restore_song(self, track):
        self.release_files()
        self.controller.restore(track)

    def eject(self):
        self.release_files()
        self.controller.eject()

    def release_files(self):
        """Windows does not move an open file, and does not eject its drive."""
        self.sound.release_player()
        self.covers.reader.release()

    def choose_folders(self):
        self.open_options(first_run=True)

    def open_options(self, first_run=False):
        if Options(self.settings, self, first_run).exec():
            self.settings.save(self.settings_path)
            self.controller.look_for_player()

    def closeEvent(self, event):
        if not self.controller.close():
            QMessageBox.warning(self, "Copiando", "Espere a cópia para o player terminar.")
            event.ignore()
            return
        self.hide()
        self.sound.close()
        self.covers.reader.release()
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
