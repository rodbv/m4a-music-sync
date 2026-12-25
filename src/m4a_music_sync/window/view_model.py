"""What the window shows, without any drawing. Every skin reads the same object."""

from dataclasses import dataclass
from pathlib import Path

STAGES = {"search": "Procurar", "download": "Baixar", "process": "Arrumar", "copy": "Copiar"}
STATES = {
    "found": "baixar",
    "waiting": "na fila",
    "downloading": "baixando",
    "processing": "arrumando",
    "ready": "pronta",
    "repeated": "repetida",
    "failed": "falhou",
    "copying": "copiando",
    "on_player": "no player",
}
AT_WORK = {"downloading", "processing", "copying"}


@dataclass
class Track:
    title: str
    artist: str = ""
    cover_url: str = ""
    path: str = ""
    video_id: str = ""
    duration: int = 0
    state: str = "waiting"
    fraction: float = 0

    @property
    def at_work(self):
        return self.state in AT_WORK

    @property
    def faded(self):
        return self.state in ("repeated", "failed")

    def label(self):
        detail = ""
        if self.state == "downloading":
            detail = f" {self.fraction:.0%}"
        elif self.state == "found":
            detail = f" {self.duration // 60}:{self.duration % 60:02d}"
        return STATES[self.state] + detail


class ViewModel:
    def __init__(self):
        self.clock = 0.0  # Seconds, for the animations.
        self.running = False
        self.player_chosen = False
        self.player_connected = False
        self.ejecting = False
        self.free_space = ""
        self.songs_waiting = 0
        self.sound = "stopped"  # Or "loading", "playing" and "paused".
        self.sound_track = None
        self.sound_position = 0.0  # Seconds.
        self.start_run()

    def start_run(self, keep_songs=False):
        if not keep_songs:
            self.tracks = []
            self._by_video = {}
        self.current = None
        self.selected = None
        self.stages = dict.fromkeys(STAGES, 0.0)
        self.notice = ""
        self.copied = False
        self.copying = False

    def update_song(self, video_id, song, state, fraction=0):
        track = self._by_video.get(video_id)
        if not track:
            track = self._by_video[video_id] = Track(f"youtu.be/{video_id}", video_id=video_id)
            self.tracks.append(track)
        if song:
            track.title, track.artist, track.path = song.title, song.artist, song.path
            track.duration = song.duration
            # Only Deezer has square covers. YouTube always has this small JPEG.
            deezer = "dzcdn.net" in song.cover_url
            track.cover_url = (
                song.cover_url if deezer else f"https://i.ytimg.com/vi/{video_id}/mqdefault.jpg"
            )
        track.state, track.fraction = state, fraction
        if track.at_work:
            self.current = track

    def show_result(self, video_id, title, song):
        """The list shows the YouTube title, which tells the versions of a song apart."""
        self.update_song(video_id, song, "found")
        self._by_video[video_id].title = title

    def update_stage(self, stage, done, total):
        self.stages[stage] = done / total if total else 1.0

    def update_copy(self, name, done, total):
        """`name` is the file at work, as Artist/Album/Artist - Title.m4a."""
        self.update_stage("copy", done, total)
        # Another version in the search results can have the same path.
        track = next(
            (track for track in self.tracks if track.path == name and track.state != "found"),
            None,
        )
        if not track:
            path = Path(name)
            title = path.stem.split(" - ", 1)[-1]
            track = Track(title, path.parts[0], path=name)
            self.tracks.append(track)
        if self.current is not track and self.current and self.current.state == "copying":
            self.current.state = "on_player"
        track.state, self.current = "copying", track

    def finish_copy(self):
        for track in self.tracks:
            if track.state in ("copying", "ready"):
                track.state = "on_player"
        self.stages["copy"] = 1.0
        self.copying, self.copied, self.current = False, True, None

    def stop_copy(self):
        """After an error, the song at work goes back to the queue."""
        for track in self.tracks:
            if track.state == "copying":
                track.state = "ready"
        self.copying, self.current = False, None

    def settle(self, known_videos, queued):
        """After a run, no song stays at work: it is a repeated one, or the user can ask again."""
        for track in self.tracks:
            unfinished = track.state in ("waiting", "downloading", "processing")
            if unfinished and track.video_id not in queued:
                track.state = "repeated" if track.video_id in known_videos else "found"

    def select(self, track):
        """Show this song large. The second click returns to the song at work."""
        self.selected = None if track is self.selected else track

    @property
    def hero(self):
        """The song to show large: the one the user clicked, the one that plays or is at work."""
        playing = self.sound_track if self.sound != "stopped" else None
        return self.selected or playing or self.current or (self.tracks[0] if self.tracks else None)

    @property
    def can_eject(self):
        return self.player_connected and not self.running

    @property
    def connection(self):
        """Text and mood ("off", "busy" or "ok") of the label on the drawing of the player."""
        title, _, mood = self.player
        if mood != "idle":
            return title, mood
        return ("CONECTADO", "ok") if self.player_connected else ("DESCONECTADO", "off")

    @property
    def player(self):
        """Title, details and mood ("idle", "busy" or "ok") of the player."""
        waiting = f"{self.songs_waiting} para copiar" if self.songs_waiting else ""
        if self.copying:
            return "NÃO DESCONECTE", "Copiando as músicas para o player", "busy"
        if not self.player_chosen:
            return "SEM PLAYER", "Escolha a pasta do player nas opções", "idle"
        if not self.player_connected:
            return "CONECTE O PLAYER", waiting or "Nada para copiar", "idle"
        if self.copied and not self.running and not self.songs_waiting:
            return "PODE EJETAR", "Tudo copiado", "ok"
        return "PLAYER CONECTADO", waiting or self.free_space, "idle"
