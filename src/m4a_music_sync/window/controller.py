"""Run the downloads and copies in a second thread and keep the view model current."""

import shutil
import subprocess
import threading

from PySide6.QtCore import QObject, QThread, QTimer, Signal

from m4a_music_sync.drives import EjectFailed, eject
from m4a_music_sync.links import video_link
from m4a_music_sync.states import Stage, State
from m4a_music_sync.youtube import DownloadFailed

PREPARING = "Preparando..."


class Worker(QThread):
    song = Signal(str, object, str, float)
    stage = Signal(str, float, float)
    copy_started = Signal()
    copied = Signal(str, float, float)
    copy_finished = Signal()
    summary = Signal(object)
    found = Signal(object)
    ejected = Signal()
    error = Signal(str)

    def __init__(self, session, link=None, words=None, player_to_eject=None):
        """With words, only search. Without words or a link, only copy the waiting songs."""
        super().__init__()
        self.session, self.link, self.words = session, link, words
        self.player_to_eject = player_to_eject
        self.cancel = threading.Event()
        self.keep_for_later = threading.Event()  # Set when the window closes.
        self.copying = False

    def run(self):
        try:
            if self.player_to_eject:
                eject(self.player_to_eject)
                self.ejected.emit()
                return
            if self.words:
                self.found.emit(self.session.search(self.words))
                return
            if self.link:
                self.download()
            self.copy()
        except DownloadFailed:
            self.error.emit(
                "A busca falhou. A internet está funcionando?"
                if self.words
                else "Não consegui abrir esse link. Ele existe e não é privado?"
            )
        except EjectFailed:
            self.error.emit("Não consegui ejetar. Feche os programas que usam o player")
        except (OSError, subprocess.SubprocessError) as error:
            self.error.emit(f"Parou por um erro: {error}")

    def download(self):
        result = self.session.download(
            self.link,
            report=lambda stage, _, done, total: self.stage.emit(stage, done, total),
            on_song=lambda video_id, song, state, fraction=0.0: self.song.emit(
                video_id, song, state, fraction
            ),
            cancelled=self.cancel.is_set,
        )
        self.summary.emit(result)

    def copy(self):
        player = self.session.player()
        if not player or not (self.session.to_copy.items or self.link):
            return
        # First the flag, then the question: `close` does the same in the opposite order.
        self.copying = True
        if self.keep_for_later.is_set():
            self.copying = False
            return
        self.copy_started.emit()
        # The byte counts can be larger than a 32-bit integer, so the signal uses floats.
        self.session.copy(player, lambda *progress: self.copied.emit(*progress))
        self.copy_finished.emit()


class Controller(QObject):
    def __init__(self, session, view, parent=None):
        super().__init__(parent)
        self.session, self.view = session, view
        self.worker = None
        self.closed = False
        self.copy_error = ""
        self.served_player = None  # The connected player that already had its copy.
        self.queue = []  # Ids of the results that the user clicked.
        self.watch = QTimer(self, interval=2000, timeout=self.look_for_player)
        self.watch.start()
        self.look_for_player()

    def look_for_player(self):
        """Copy the waiting songs as soon as the user connects the player."""
        if self.view.copying or self.closed:
            return
        was_connected = self.view.player_connected
        player = self.session.player()
        self.view.player_chosen = bool(self.session.settings.player_folder)
        self.view.player_connected = bool(player)
        self.view.songs_waiting = len(self.session.to_copy.items)
        if not player:
            self.view.copied = False
            self.served_player = None
            return
        if not was_connected:
            self.view.free_space = f"{shutil.disk_usage(player).free / 1e9:.0f} GB livres"
        # A failed copy waits for a new connection, so it does not repeat every two seconds.
        waiting = self.session.to_copy.items and player != self.served_player
        if waiting and not self.view.running:
            self.start()

    def search(self, words):
        """Show the songs that YouTube finds. The user then clicks the right one."""
        if not self.view.running:
            self.view.start_run()
            self.run(Worker(self.session, words=words), "Procurando...")

    def start(self, link=None, keep_songs=False):
        if self.view.running:
            return
        if link:
            self.view.start_run(keep_songs)
            self.served_player = None
        # A copy that follows a stopped download keeps the message of the error.
        self.run(Worker(self.session, link), PREPARING if link else self.view.notice)

    def add(self, video_id):
        """Download a search result now, or after the songs that the user chose before."""
        self.queue.append(video_id)
        self.view.update_song(video_id, None, State.WAITING)
        if not self.view.running:
            self.start_next()

    def start_next(self):
        self.start(video_link(self.queue.pop(0)), keep_songs=True)

    def eject(self):
        player = self.session.player()
        if player and not self.view.running:
            self.view.ejecting = True
            self.run(Worker(self.session, player_to_eject=player), "Ejetando...")

    def run(self, worker, notice=""):
        self.view.notice = notice
        self.view.running = True
        self.worker = worker
        # Methods of this object run in the window's thread. Those of the view model would not.
        worker.song.connect(self.on_song)
        worker.stage.connect(self.on_stage)
        worker.copied.connect(self.on_copied)
        worker.copy_started.connect(self.on_copy_started)
        worker.copy_finished.connect(self.on_copy_finished)
        worker.summary.connect(self.on_summary)
        worker.found.connect(self.on_found)
        worker.ejected.connect(self.on_ejected)
        worker.error.connect(self.on_error)
        worker.finished.connect(self.on_finished)
        worker.start()

    def cancel(self):
        """Stop the downloads after the current song. The finished songs are still copied."""
        if self.view.running and not self.view.copying and not self.view.ejecting:
            self.worker.cancel.set()
            self.queue.clear()
            self.view.notice = "Parando depois desta música..."

    def close(self):
        """Stop the work. Return False during a copy, which must not stop in the middle."""
        worker = self.worker
        if not worker or not worker.isRunning():
            self.stop_for_good()
            return True
        worker.keep_for_later.set()
        if worker.copying:
            worker.keep_for_later.clear()
            return False
        worker.cancel.set()
        self.stop_for_good()
        return True

    def stop_for_good(self):
        self.closed = True
        self.watch.stop()
        self.queue.clear()

    def on_song(self, video_id, song, state, fraction):
        self.view.update_song(video_id, song, state, fraction)
        if state == State.DOWNLOADING and self.view.notice == PREPARING:
            self.view.notice = ""

    def on_stage(self, stage, done, total):
        self.view.update_stage(stage, done, total)

    def on_copied(self, name, done, total):
        self.view.update_copy(name, done, total)

    def on_copy_finished(self):
        self.view.finish_copy()
        if self.view.notice == self.copy_error:
            self.view.notice = ""

    def on_copy_started(self):
        self.view.copying = True
        self.served_player = self.session.player()

    def on_summary(self, result):
        new, repeated, failed = map(len, (result.new, result.repeated, result.failed))
        self.view.notice = f"Novas: {new} · Repetidas: {repeated} · Falhas: {failed}"
        if not new + repeated + failed:
            self.view.notice = "Nenhuma música nova"
        if result.blocked:
            self.queue.clear()
            self.view.notice = "O YouTube bloqueou por enquanto. Tente mais tarde"

    def on_found(self, songs):
        for result in songs:
            self.view.show_result(*result)
        self.view.update_stage(Stage.SEARCH, 1, 1)
        found = "Clique em uma música e aperte o play do player para ouvir"
        self.view.notice = found if songs else "Não achei essa música"

    def on_ejected(self):
        self.view.notice = "Pronto, pode tirar o cabo"

    def on_error(self, message):
        self.copy_error = message if self.view.copying else ""
        self.view.stop_copy()
        self.view.notice = message

    def on_finished(self):
        self.view.running = self.view.ejecting = False
        self.view.settle(self.session.history, self.queue)
        if self.queue:
            self.start_next()
        else:
            self.look_for_player()
