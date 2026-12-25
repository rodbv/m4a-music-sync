"""Start the work that the user asks for and keep the view model current."""

import shutil

from PySide6.QtCore import QObject, QTimer

from m4a_music_sync.links import video_link
from m4a_music_sync.states import Stage, State
from m4a_music_sync.window.workers import EjectWorker, SearchWorker, SyncWorker

PREPARING = "Preparando..."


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
            worker = SearchWorker(self.session, words)
            worker.found.connect(self.on_found)
            self.run(worker, "Procurando...")

    def start(self, link=None, keep_songs=False):
        if self.view.running:
            return
        if link:
            self.view.start_run(keep_songs)
            self.served_player = None
        # A copy that follows a stopped download keeps the message of the error.
        notice = PREPARING if link else self.view.notice
        worker = SyncWorker(self.session, link)
        worker.song.connect(self.on_song)
        worker.stage.connect(self.on_stage)
        worker.summary.connect(self.on_summary)
        worker.copy_started.connect(self.on_copy_started)
        worker.copied.connect(self.on_copied)
        worker.copy_finished.connect(self.on_copy_finished)
        self.run(worker, notice)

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
            worker = EjectWorker(self.session, player)
            worker.ejected.connect(self.on_ejected)
            self.run(worker, "Ejetando...")

    def run(self, worker, notice):
        """Start a worker. Its signals must go to methods of this object, which run in the thread
        of the window. Methods of the view model would run in the thread of the worker.
        """
        self.view.notice = notice
        self.view.running = True
        self.worker = worker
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
        if self.worker and self.worker.isRunning() and not self.worker.stop():
            return False
        self.closed = True
        self.watch.stop()
        self.queue.clear()
        return True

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
