"""Start the work that the user asks for and keep the view model current."""

from collections import Counter, deque

from PySide6.QtCore import QObject, QTimer, Signal

from m4a_music_sync.drives import Mounter, free_space
from m4a_music_sync.playlists import change_playlist, delete_playlist
from m4a_music_sync.states import SearchIn, Stage, State
from m4a_music_sync.window.workers import (
    ChangeWorker,
    EjectWorker,
    ListWorker,
    PlaylistWorker,
    SearchWorker,
    SyncWorker,
)

PREPARING = "Preparando..."
BLOCKED = "O YouTube bloqueou por enquanto. Tente mais tarde"

PLAYLIST_FAILED = "Não consegui abrir essa playlist. Tente outra"


class Controller(QObject):
    song_changed = Signal(str)  # Its file, so the window reads the cover again.

    def __init__(self, session, view, parent=None):
        super().__init__(parent)
        self.session, self.view = session, view
        self.worker = self.search_worker = self.lister = None
        self.closed = False
        self.last_words = None
        self.playlists = []  # The last ones that a search found.
        self.listing = self.list_again = False
        self.listed_player = None
        self.copy_failed = False
        self.totals = Counter()  # Of all the songs since the user started the queue.
        self.served_player = None  # The connected player that already had its copy.
        self.queue = []  # Ids of the results that the user clicked.
        self.mounter = Mounter()
        self.list_after_write = False
        self.changes = deque()  # Of the playlists, until the worker writes them.
        self.writer = None
        self.view.search_in = SearchIn(session.settings.search_in)
        self.watch = QTimer(self, interval=2000, timeout=self.look_for_player)
        self.watch.start()
        self.look_for_player()

    def look_for_player(self):
        """Copy the waiting songs as soon as the user connects the player."""
        if self.view.copying or self.closed:
            return
        player = self.session.player()
        self.view.player_chosen = bool(self.session.settings.player_folder)
        self.view.player_connected = bool(player)
        self.mounter.look(self.session.settings.player_folder, connected=bool(player))
        self.view.songs_waiting = len(self.session.to_copy.items)
        if not player:
            self.view.copied, self.view.free_space = False, ""
            self.view.forget_player_songs()
            self.listed_player = None
            self.served_player = None
            return
        self.view.free_space = free_space(player)
        if player != self.listed_player:
            self.view.forget_player_songs()
            self.listed_player = player
            self.list_songs()
        # A failed copy waits for a new connection, so it does not repeat every two seconds.
        waiting = self.session.to_copy.items and player != self.served_player
        if waiting and not self.view.running:
            self.view.songs_copied = 0
            self.start()

    def list_songs(self):
        """List now, or after the list at work, which can miss the newest songs."""
        self.list_again = True
        if self.listing:
            self.lister.cancel.set()
        elif not self.closed and not self.view.ejecting and (player := self.session.player()):
            self.listing, self.list_again = True, False
            self.lister = ListWorker(self.session, player)
            self.lister.listed.connect(self.on_listed)
            self.lister.finished.connect(self.on_list_finished)
            self.lister.start()

    def on_list_finished(self):
        self.lister.wait()
        self.listing = False
        if self.list_again:
            self.list_songs()

    def on_listed(self, player, files, playlists, deleted):
        if player == self.listed_player:
            if self.writer:  # The view is newer than what the list read.
                self.list_after_write = True
            else:
                self.view.playlists = playlists
            self.view.show_deleted_songs(self.session.deleted_songs, deleted)
            self.view.show_player_songs(player, files)

    def change_playlist(self, name, track):
        """Put a song in a playlist, or take it out if it is there. A new name makes a playlist."""
        player = self.session.player()
        # The path of the song can change while the app saves another change.
        if not self.view.can_read_player or not player:
            return
        if all(track is not song for song in self.view.player_songs or ()):
            return
        name, inside = self.view.change_playlist(name, track)
        self.changes.append((change_playlist, player, name, track.path, track.title, inside))
        action = "entrou em" if inside else "saiu de"
        self.view.notice = f"{track.title} {action} {name}"
        self.write_playlists()

    def edit(self, track, song):
        """Correct the names and the cover of a song of the player."""
        self.change_song(
            track,
            lambda player: self.session.edit_song(player, track.path, song),
            "Música corrigida",
            wanted=song.path,
        )

    def delete(self, track):
        self.change_song(
            track,
            lambda player: self.session.delete_song(player, track.path),
            f"{track.title} saiu do player e está em Apagadas",
        )

    def restore(self, track):
        self.change_song(
            track,
            lambda player: self.session.restore_song(player, track.path),
            f"{track.title} voltou para o player",
        )

    def change_song(self, track, change, notice, wanted=""):
        """Do a change that must not stop, and list the songs again. `wanted` is then selected."""
        player = self.session.player()
        songs = [*(self.view.player_songs or ()), *self.view.deleted_songs]
        is_listed = any(track is song for song in songs)
        if not player or not is_listed or self.view.running or self.writer:
            self.view.notice = "Espere um pouco e tente de novo"
            return
        self.set_problem("")
        self.view.notice = f"{track.title}: salvando..."
        self.view.copying = self.view.saving = True
        self.done_notice, self.changed_file, self.wanted = notice, track.file, wanted
        worker = ChangeWorker(self.session, lambda: change(player))
        worker.changed.connect(self.on_song_changed)
        self.run(worker)

    def on_song_changed(self):
        self.view.notice = self.done_notice
        self.view.forget_song(self.changed_file)
        self.song_changed.emit(self.changed_file)
        self.view.wanted = self.wanted

    def delete_playlist(self, name):
        player = self.session.player()
        if player and self.view.can_read_player and name in self.view.playlists:
            self.view.delete_playlist(name)
            self.changes.append((delete_playlist, player, name))
            self.view.notice = f"Playlist {name} apagada. As músicas continuam no player"
            self.write_playlists()

    def write_playlists(self):
        if self.changes and not self.writer:
            self.writer = PlaylistWorker(self.session, self.changes)
            self.writer.error.connect(self.on_playlist_error)
            self.writer.finished.connect(self.on_playlists_written)
            self.writer.start()

    def on_playlists_written(self):
        self.writer.wait()
        self.writer = None
        self.write_playlists()
        if self.list_after_write and not self.writer:
            self.list_after_write = False
            self.list_songs()

    def on_playlist_error(self, _):
        self.changes.clear()
        self.view.notice = "Não consegui gravar a playlist. O player está conectado?"
        self.list_songs()  # Shows again what the files have.

    def search(self, words):
        """Show what YouTube finds. The downloads and the copy continue."""
        if self.view.searching:
            return
        self.last_words = words
        find, show = self.session.search, self.on_found
        if self.view.search_in == SearchIn.PLAYLISTS:
            find, show = self.session.playlists, self.on_playlists
        self.run_search(
            lambda: find(words),
            show,
            "Procurando...",
            "A busca falhou. A internet está funcionando?",
        )

    def switch_search(self, place):
        """Search in this `SearchIn`. For PLAYLISTS, an open playlist returns to the others."""
        if self.view.searching:
            return
        if place == self.view.search_in:
            if place == SearchIn.PLAYLISTS and self.view.is_playlist:
                self.close_playlist()
            return
        settings = self.session.settings
        self.view.selected, self.view.notice = None, ""
        self.view.search_in = SearchIn(place)
        if self.view.shows_player and self.view.player_connected:
            self.view.notice = "Aperte + para pôr uma música em uma playlist"
        # The app opens with a search, and the results stay for the return from the player.
        if place in (SearchIn.PLAYER, settings.search_in):
            return
        settings.search_in = self.view.search_in
        settings.save(self.session.settings_path)
        if self.last_words:
            self.search(self.last_words)

    def open_playlist(self, playlist_id):
        """Show the songs of a playlist. The user then chooses some of them, or all."""
        if not self.view.searching:
            self.run_search(
                lambda: self.session.playlist(playlist_id),
                self.on_playlist,
                "Abrindo a playlist...",
                PLAYLIST_FAILED,
            )

    def close_playlist(self):
        self.view.start_search()
        self.on_playlists(self.playlists)

    def run_search(self, find, show, notice, failure):
        self.view.start_search()
        self.view.searching = True
        self.view.notice = notice
        self.search_worker = SearchWorker(self.session, find, failure)
        self.search_worker.found.connect(show)
        self.search_worker.error.connect(self.on_search_error)
        self.search_worker.finished.connect(self.on_search_finished)
        self.search_worker.start()

    def add_all(self):
        for track in self.view.results:
            self.add(track.video_id)

    def start(self, video_id=None):
        """Download a video, if there is one, and copy the waiting songs."""
        if self.view.running:
            return
        if video_id:
            self.served_player = None
        worker = SyncWorker(self.session, video_id)
        worker.song.connect(self.on_song)
        worker.stage.connect(self.on_stage)
        worker.summary.connect(self.on_summary)
        worker.copy_started.connect(self.on_copy_started)
        worker.copied.connect(self.on_copied)
        worker.copy_finished.connect(self.on_copy_finished)
        self.run(worker)

    def add(self, video_id):
        """Download a search result now, or after the songs that the user chose before."""
        if self.view.is_unfinished(video_id):
            return
        self.queue.append(video_id)
        self.view.update_song(video_id, None, State.WAITING)
        if not self.view.running:
            self.view.selected = None
            self.start_queue()
            self.start_next()

    def start_queue(self):
        self.set_problem("")
        self.view.notice = PREPARING
        self.totals.clear()
        self.view.songs_copied = 0

    def set_problem(self, message, from_copy=False):
        self.view.problem, self.copy_failed = message, from_copy
        if message:
            self.view.notice = message

    def start_next(self):
        self.view.start_next_song()
        self.start(self.queue.pop(0))

    def eject(self):
        player = self.session.player()
        if player and not self.view.running:
            self.view.ejecting = True
            if self.listing:
                # The system refuses to eject a drive in use.
                self.list_songs()
                self.lister.wait()
            if self.writer:
                self.writer.wait()
            worker = EjectWorker(self.session, player)
            worker.ejected.connect(self.on_ejected)
            self.set_problem("")
            self.view.notice = "Ejetando..."
            self.run(worker)

    def run(self, worker):
        """Start a worker. Its signals must go to methods of this object, which run in the thread
        of the window. Methods of the view model would run in the thread of the worker.
        """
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
        if self.lister:
            self.lister.cancel.set()
        self.queue.clear()
        return True

    def wait(self):
        for worker in (self.worker, self.search_worker, self.lister, self.writer):
            if worker:
                worker.wait()

    def on_song(self, video_id, song, state, fraction):
        self.view.update_song(video_id, song, state, fraction)
        if state == State.DOWNLOADING and self.view.notice == PREPARING:
            self.view.notice = ""

    def on_stage(self, stage, fraction):
        self.view.update_stage(stage, fraction)

    def on_copied(self, name, done, total):
        self.view.update_copy(name, done, total)

    def on_copy_finished(self, count):
        self.view.finish_copy(count)
        self.list_songs()
        if self.copy_failed:
            # The copy worked now. The problem of a download must stay visible.
            if self.view.notice == self.view.problem:
                self.view.notice = ""
            self.set_problem("")

    def on_copy_started(self, count):
        self.view.copying, self.view.songs_waiting = True, count
        self.served_player = self.session.player()

    def on_summary(self, result):
        self.totals.update(
            new=len(result.new), repeated=len(result.repeated), failed=len(result.failed)
        )
        if self.queue and not result.blocked:
            return  # The message of a search stays until the end of the queue.
        new, repeated, failed = (self.totals[name] for name in ("new", "repeated", "failed"))
        self.view.notice = f"Novas: {new} · Repetidas: {repeated} · Falhas: {failed}"
        if not new + repeated + failed:
            self.view.notice = "Nenhuma música nova"
        if result.blocked:
            self.queue.clear()
            self.set_problem(BLOCKED)

    def on_found(self, songs):
        self.view.show_results(songs)
        if not self.view.running:
            self.view.update_stage(Stage.SEARCH, 1)
        found = "Clique em uma música e aperte o play do player para ouvir"
        if self.session.music_failed:
            found = "O YT Music falhou. Estes resultados são do YouTube"
        hint = ". Tente no YouTube" if self.view.search_in == SearchIn.SONGS else ""
        self.view.notice = found if songs else f"Não achei essa música{hint}"

    def on_playlists(self, playlists):
        self.playlists = playlists
        self.view.show_playlists(playlists)
        found = "Aperte ABRIR para ver as músicas"
        self.view.notice = found if playlists else "Não achei nenhuma playlist"

    def on_playlist(self, playlist):
        self.view.show_results(*playlist)
        self.view.is_playlist = True
        count = len(self.view.results)
        self.view.notice = f"{count} músicas novas. Escolha algumas ou baixe todas"
        if not count:
            self.view.notice = "Nenhuma música nova nessa playlist"

    def on_search_error(self, message):
        if message == PLAYLIST_FAILED:
            self.close_playlist()
        self.view.notice = message

    def on_search_finished(self):
        self.view.searching = False

    def on_ejected(self):
        self.view.notice = "Pronto, pode tirar o cabo"

    def on_error(self, message):
        from_copy = self.view.copying
        if isinstance(self.worker, SyncWorker) and not from_copy:
            self.queue.clear()  # A full disk would stop each of the next songs too.
        self.view.stop_copy()
        self.set_problem(message, from_copy)

    def on_finished(self):
        if self.view.saving:
            self.view.copying = self.view.saving = False
            self.list_songs()
        self.view.running = self.view.ejecting = False
        self.view.settle(self.session.history, self.queue)
        if self.queue:
            self.start_next()
        else:
            self.look_for_player()
            if self.list_again:
                self.list_songs()
