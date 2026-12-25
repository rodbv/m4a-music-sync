"""The slow work of the window. Each kind of work is one class, and it runs in its own thread."""

import subprocess
import threading

from PySide6.QtCore import QThread, Signal

from m4a_music_sync.drives import EjectFailed, eject
from m4a_music_sync.library import count_songs
from m4a_music_sync.youtube import DownloadFailed


class Worker(QThread):
    """Subclasses write `work`. An expected exception there becomes a message for the user."""

    error = Signal(str)
    download_failed = "Não consegui abrir esse link. Ele existe e não é privado?"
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
        except DownloadFailed:
            self.error.emit(self.download_failed)
        except EjectFailed:
            self.error.emit("Não consegui ejetar. Feche os programas que usam o player")
        except (OSError, subprocess.SubprocessError) as error:
            self.error.emit(f"Parou por um erro: {error}")

    def stop(self):
        """Ask for the end of the work. Return False when it must not stop now."""
        self.cancel.set()
        return True


class SearchWorker(Worker):
    found = Signal(object)
    download_failed = "A busca falhou. A internet está funcionando?"

    def __init__(self, session, words):
        super().__init__(session)
        self.words = words

    def work(self):
        self.found.emit(self.session.search(self.words))


class PlaylistWorker(Worker):
    found = Signal(object)

    def __init__(self, session, link):
        super().__init__(session)
        self.link = link

    def work(self):
        self.found.emit(self.session.playlist(self.link))


class EjectWorker(Worker):
    ejected = Signal()

    def __init__(self, session, player):
        super().__init__(session)
        self.player = player

    def work(self):
        eject(self.player)
        self.ejected.emit()


class CountWorker(Worker):
    """Count the songs of the player. The folders of a USB drive are slow to read."""

    counted = Signal(int)

    def __init__(self, session, player):
        super().__init__(session)
        self.player = player

    def work(self):
        count = count_songs(self.player, self.cancel.is_set)
        if count is not None:
            self.counted.emit(count)


class SyncWorker(Worker):
    """Download the songs of a link, then copy the waiting songs. Without a link, only copy."""

    song = Signal(str, object, str, float)
    stage = Signal(str, float, float)
    summary = Signal(object)
    copy_started = Signal(int)  # Number of waiting songs.
    copied = Signal(str, float, float)
    copy_finished = Signal(int)  # Number of copied songs.

    def __init__(self, session, link=None):
        super().__init__(session)
        self.link = link
        self.keep_for_later = threading.Event()  # Set when the window closes.

    def work(self):
        if self.link:
            self.download()
        self.copy()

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
