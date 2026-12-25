"""The slow work of the window. Each kind of work is one class, and it runs in its own thread."""

import subprocess
import threading

from PySide6.QtCore import QThread, Signal

from m4a_music_sync.drives import EjectFailed, eject
from m4a_music_sync.editing import SongExists
from m4a_music_sync.library import list_songs
from m4a_music_sync.playlists import read_playlists
from m4a_music_sync.youtube import DownloadFailed


class Worker(QThread):
    """Subclasses write `work`. An expected exception there becomes a message for the user."""

    error = Signal(str)
    copying = False

    def __init__(self, session):
        super().__init__()
        self.session = session
        self.cancel = threading.Event()

    def work(self):
        raise NotImplementedError

    def run(self):
        try:
            self.work()
        except EjectFailed:
            self.error.emit("Não consegui ejetar. Feche os programas que usam o player")
        except (OSError, subprocess.SubprocessError) as error:
            self.error.emit(f"Parou por um erro: {error}")

    def stop(self):
        """Ask for the end of the work. Return False when it must not stop now."""
        self.cancel.set()
        return True


class SearchWorker(Worker):
    """Emit what `find` returns, or `failure` when YouTube gives no answer."""

    found = Signal(object)

    def __init__(self, session, find, failure):
        super().__init__(session)
        self.find, self.failure = find, failure

    def work(self):
        try:
            self.found.emit(self.find())
        except DownloadFailed:
            self.error.emit(self.failure)


class EjectWorker(Worker):
    ejected = Signal()

    def __init__(self, session, player):
        super().__init__(session)
        self.player = player

    def work(self):
        eject(self.player)
        self.ejected.emit()


class ListWorker(Worker):
    """List the songs of the player. The folders of a USB drive are slow to read."""

    listed = Signal(object, object, object, object)

    def __init__(self, session, player):
        super().__init__(session)
        self.player = player

    def work(self):
        songs = list_songs(self.player, self.cancel.is_set)
        deleted = list_songs(self.session.deleted_songs, self.cancel.is_set)
        if songs is not None and deleted is not None:
            self.listed.emit(self.player, songs, read_playlists(self.player), deleted)


class PlaylistWorker(Worker):
    """Write the changes of the playlists, one after the other. Each one is a function and its
    values.
    """

    def __init__(self, session, changes):
        super().__init__(session)
        self.changes = changes

    def work(self):
        while self.changes:
            change, *values = self.changes.popleft()
            change(*values, backups=self.session.playlist_backups)


class ChangeWorker(Worker):
    """Change a song of the player. It must not stop in the middle."""

    changed = Signal()

    def __init__(self, session, change):
        super().__init__(session)
        self.change = change

    def work(self):
        try:
            self.change()
        except SongExists:
            self.error.emit("Você já tem uma música com esse nome no player")
        else:
            self.changed.emit()

    def stop(self):
        return False


class SyncWorker(Worker):
    """Download a video, if there is one, and then copy the waiting songs."""

    song = Signal(str, object, str, float)
    stage = Signal(str, float)
    summary = Signal(object)
    copy_started = Signal(int)  # Number of waiting songs.
    copied = Signal(str, float, float)
    copy_finished = Signal(int)  # Number of copied songs.

    def __init__(self, session, video_id=None):
        super().__init__(session)
        self.video_id = video_id
        self.keep_for_later = threading.Event()  # Set when the window closes.

    def work(self):
        if self.video_id:
            self.download()
        self.copy()

    def download(self):
        result = self.session.download(
            self.video_id,
            report=self.stage.emit,
            on_song=lambda video_id, song, state, fraction=0.0: self.song.emit(
                video_id, song, state, fraction
            ),
            cancelled=self.cancel.is_set,
        )
        self.summary.emit(result)

    def copy(self):
        player = self.session.player()
        if not player or not (self.session.to_copy.items or self.video_id):
            return
        # First the flag, then the question: `stop` does the same in the opposite order.
        self.copying = True
        if self.keep_for_later.is_set():
            self.copying = False
            return
        self.copy_started.emit(len(self.session.to_copy.items))
        # The byte counts can be larger than a 32-bit integer, so the signal uses floats.
        count = self.session.copy(player, lambda *progress: self.copied.emit(*progress))
        self.copy_finished.emit(count)

    def stop(self):
        """A copy must not stop in the middle. A copy that did not start waits for the next run."""
        self.keep_for_later.set()
        if self.copying:
            self.keep_for_later.clear()
            return False
        return super().stop()
