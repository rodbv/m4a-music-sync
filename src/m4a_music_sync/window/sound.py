"""Play the song that the drawing of the player shows, and then the next ones of the player."""

import random

from PySide6.QtCore import QObject, QThread, QUrl, Signal
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer

from m4a_music_sync.naming import song_keys
from m4a_music_sync.states import SoundState, State
from m4a_music_sync.youtube import DownloadFailed


class Finder(QThread):
    """Finding the address of the sound takes some seconds, so it needs its own thread."""

    def __init__(self, session, track):
        super().__init__()
        self.session, self.track = session, track
        self.address = ""

    def run(self):
        try:
            self.address = self.session.sound_address(self.track.video_id)
        except (DownloadFailed, OSError):
            self.address = ""


class Sound(QObject):
    problem = Signal(str)

    def __init__(self, session, view, parent=None):
        super().__init__(parent)
        self.session, self.view = session, view
        self.addresses = {}  # By video id, to play the same song again without the wait.
        self.finders = {}
        self.listed = []  # The songs of the player that the user listens to, as in the list.
        self.queue = []  # The same songs, in the order that they play.
        self.failures = 0  # Songs in a row that did not play.
        self.output = QAudioOutput(self)
        self.media = QMediaPlayer(self)
        self.media.setAudioOutput(self.output)
        self.media.positionChanged.connect(self.on_position)
        self.media.durationChanged.connect(self.on_duration)
        self.media.mediaStatusChanged.connect(self.on_status)
        self.media.errorOccurred.connect(self.on_error)

    def use(self, control, value):
        """Obey a control of the player: "play", "move" (-1 or 1) or "seek" (0 to 1)."""
        if control == "play":
            self.play_or_pause()
        elif control == "move":
            self.move(int(value))
        elif self.view.sound in (SoundState.PLAYING, SoundState.PAUSED):
            self.media.setPosition(int(value * self.media.duration()))

    def play_or_pause(self):
        track = self.view.hero
        if not track:
            return
        if self.view.sound == SoundState.STOPPED or track is not self.view.sound_track:
            if track.file:
                self.fill_queue(track)
            self.start(track)
        elif self.view.sound == SoundState.LOADING:
            self.stop()
        elif self.view.sound == SoundState.PLAYING:
            self.media.pause()
            self.view.sound = SoundState.PAUSED
        else:
            self.media.play()
            self.view.sound = SoundState.PLAYING

    def play_song(self, track):
        """Play a song of the list, or pause it when it already plays."""
        self.view.selected = track
        self.play_or_pause()

    def use_next_order(self):
        """Change between the order of the list and a random one. The song at work continues."""
        self.view.shuffle = not self.view.shuffle
        if self.view.shuffle:
            self.shuffle_queue(self.view.sound_track)
        else:
            self.queue = list(self.listed)

    def fill_queue(self, first):
        """Continue with the songs of the list, for example only the ones of the filter."""
        self.listed = list(self.view.shown)
        self.queue = list(self.listed)
        if self.view.shuffle:
            self.shuffle_queue(first)

    def shuffle_queue(self, first):
        random.shuffle(self.queue)
        self.queue.sort(key=lambda track: track is not first)

    def next_in_queue(self, step=1):
        """The song after the one that plays, or None at the end or outside the queue."""
        place = next((n for n, t in enumerate(self.queue) if t is self.view.sound_track), None)
        if place is None or not 0 <= place + step < len(self.queue):
            return None
        return self.queue[place + step]

    def play_next(self):
        """Continue with the queue. Return False at its end."""
        following = self.next_in_queue()
        if not following:
            return False
        if self.view.selected:
            self.view.selected = following
        self.start(following)
        return True

    def release_player(self):
        """Close the file of the player. The system refuses to eject a drive in use."""
        if self.view.sound_track and self.view.sound_track.file:
            self.stop()

    def move(self, step):
        """Show the next or previous song. It also plays when a song was playing."""
        if self.view.sound != SoundState.STOPPED and self.view.sound_track.file:
            if following := self.next_in_queue(step):
                self.view.selected = following
                self.start(following)
            return
        tracks = self.view.shown
        place = next((n for n, track in enumerate(tracks) if track is self.view.hero), None)
        if place is None:
            # After a new search, the song that plays is not in the list.
            place = -step
        if not 0 <= place + step < len(tracks):
            return
        was_active = self.view.sound in (SoundState.PLAYING, SoundState.LOADING)
        self.view.selected = tracks[place + step]
        if was_active:
            self.start(self.view.selected)

    def start(self, track):
        self.stop()
        if track.state == State.PLAYLIST:
            return
        if track.file and not self.view.can_read_player:
            return
        self.view.sound_track, self.view.sound_position = track, 0.0
        if track.file:
            self.play(QUrl.fromLocalFile(track.file))
            return
        owned = track.state != State.FOUND or track.video_id in self.session.history
        keys = song_keys(track.artist, track.title)
        file = owned and self.session.file_of(track.video_id, track.path, keys)
        if file:
            self.play(QUrl.fromLocalFile(str(file)))
        elif track.video_id in self.addresses:
            self.play(QUrl(self.addresses[track.video_id]))
        elif track.video_id:
            self.view.sound = SoundState.LOADING
            self.find(track)

    def find(self, track):
        if track.video_id not in self.finders:
            finder = self.finders[track.video_id] = Finder(self.session, track)
            finder.finished.connect(self.on_found)
            finder.start()

    def play(self, source):
        self.media.setSource(source)
        self.media.play()
        self.view.sound = SoundState.PLAYING

    def stop(self):
        if self.view.sound != SoundState.STOPPED:
            self.view.sound = SoundState.STOPPED
            self.media.stop()
            self.media.setSource(QUrl())
        self.view.sound_position = 0.0

    def follow(self):
        """Stop when the player shows another song, or when the user removes its cable."""
        if not self.view.player_connected:
            self.release_player()
        if self.view.sound != SoundState.STOPPED and self.view.hero is not self.view.sound_track:
            self.stop()

    def close(self):
        self.stop()
        for finder in self.finders.values():
            finder.wait()

    def on_found(self):
        finder = self.sender()
        track = finder.track
        del self.finders[track.video_id]
        if finder.address:
            self.addresses[track.video_id] = finder.address
        current = self.view.sound_track
        if self.view.sound != SoundState.LOADING or current.video_id != track.video_id:
            return
        if finder.address:
            self.play(QUrl(finder.address))
        else:
            self.fail()

    def on_position(self, milliseconds):
        if self.view.sound != SoundState.STOPPED:
            self.view.sound_position = milliseconds / 1000
            if milliseconds:
                self.failures = 0

    def on_duration(self, milliseconds):
        """Songs that waited since an earlier run have no duration in the list."""
        if self.view.sound != SoundState.STOPPED and not self.view.sound_track.duration:
            self.view.sound_track.duration = milliseconds // 1000

    def on_status(self, status):
        if status == QMediaPlayer.MediaStatus.EndOfMedia and not self.play_next():
            self.stop()

    def on_error(self, *_):
        if self.view.sound != SoundState.STOPPED:
            # The address of a sound expires after some hours.
            self.addresses.pop(self.view.sound_track.video_id, None)
            self.failures += 1
            # One broken file does not end the music, but a lost cable breaks all of them.
            if self.view.sound_track.file and self.failures < 3 and self.play_next():
                return
            self.fail()

    def fail(self):
        self.failures = 0
        self.stop()
        self.problem.emit("Não consegui tocar essa música")
