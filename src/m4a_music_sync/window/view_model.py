"""What the window shows, without any drawing. Every skin reads the same object."""

from dataclasses import dataclass

from m4a_music_sync.naming import names_in, names_on_player, plain
from m4a_music_sync.playlists import song_id
from m4a_music_sync.states import STAGES, Order, SearchIn, SoundState, Stage, State

STATES = {
    State.FOUND: "baixar",
    State.PLAYLIST: "abrir",
    State.WAITING: "na fila",
    State.DOWNLOADING: "baixando",
    State.PROCESSING: "arrumando",
    State.READY: "pronta",
    State.REPEATED: "já tem",
    State.FAILED: "falhou",
    State.COPYING: "copiando",
    State.ON_PLAYER: "no player",
    State.STORED: "tocar",
    State.DELETED: "devolver",
}
ORDERS = {
    Order.RELEVANCE: "Relevantes",
    Order.SHORTEST: "Mais curtas",
    Order.LONGEST: "Mais longas",
}
SEARCHES = {
    SearchIn.SONGS: "YT Music",
    SearchIn.VIDEOS: "YouTube",
    SearchIn.PLAYLISTS: "Playlists",
    SearchIn.PLAYER: "No player",
}
DELETED = "/deleted"  # Shown as a playlist. No real playlist can have a / in its name.
AT_WORK = {State.DOWNLOADING, State.PROCESSING, State.COPYING}
UNFINISHED = {State.WAITING, State.DOWNLOADING, State.PROCESSING}


@dataclass
class Track:
    title: str
    artist: str = ""
    cover_url: str = ""
    path: str = ""
    file: str = ""  # Only of a song in the list of the player: where to read it.
    video_id: str = ""
    duration: int = 0
    rank: int = 0  # Place in the search results.
    state: State = State.WAITING
    fraction: float = 0

    @property
    def at_work(self):
        return self.state in AT_WORK

    @property
    def faded(self):
        return self.state in (State.REPEATED, State.FAILED)

    def label(self):
        detail = ""
        if self.state == State.DOWNLOADING:
            detail = f" {self.fraction:.0%}"
        return STATES[self.state] + detail


def songs_text(count):
    return f"{count} música" if count == 1 else f"{count} músicas"


class ViewModel:
    def __init__(self):
        self.clock = 0.0  # Seconds, for the animations.
        self.running = False  # A download, a copy or an eject. A search has its own flag.
        self.searching = False
        self.player_chosen = False
        self.player_connected = False
        self.ejecting = False
        self.free_space = ""
        self.player_songs = None  # Of the connected player, None until the list is ready.
        self.playlists = {}  # Ids of the songs of each playlist of the player, by its name.
        self.playlist = ""  # The one in the list, or DELETED. Empty for all the songs.
        self.deleted_songs = []
        self.player_filter = ""
        self.shuffle = False  # The order of the songs that play from the player.
        self.filtered_songs = []  # The songs of the player that have the words of the filter.
        self.wanted = ""  # Path of the song that the list must show when it is ready.
        self._player_tracks = {}  # By file, also after the player leaves.
        self.songs_waiting = 0
        self.songs_copied = 0  # Since the start of the queue, or since the connection.
        self.problem = ""  # Why the last work stopped. A search does not remove it.
        self.sound = SoundState.STOPPED
        self.sound_track = None
        self.sound_position = 0.0  # Seconds.
        self.order = Order.RELEVANCE
        self.search_in = SearchIn.SONGS
        self.is_playlist = False  # The results are the songs of a playlist.
        self.tracks = []
        self.saving = False  # The app corrects a song of the player.
        self.start_run()

    def start_run(self):
        self.keep_only(())
        self.notice = ""
        self.start_next_song()

    def start_next_song(self):
        """The list, the selected song and the message stay, because the user may be searching."""
        self.current = None
        self.stages = dict.fromkeys(STAGES, 0.0)
        self.copied = False
        self.copying = False

    def start_search(self):
        """Remove the old results. The songs of a run that continues stay in the list."""
        self.is_playlist = False
        if self.running:
            self.keep_only({*AT_WORK, State.WAITING, State.READY, State.FAILED})
        else:
            self.start_run()

    def keep_only(self, states):
        self.tracks = [track for track in self.tracks if track.state in states]
        self._by_video = {track.video_id: track for track in self.tracks if track.video_id}
        self.selected = None

    def is_unfinished(self, video_id):
        track = self._by_video.get(video_id)
        return bool(track) and track.state in UNFINISHED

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
        track = self._by_video.get(video_id)
        if track and track.state != State.FAILED:
            return  # A song of the run that continues, which must keep its state.
        self.update_song(video_id, song, State.FOUND)
        self._by_video[video_id].title = title

    def show_results(self, results, known_videos=()):
        """The results come first, because the user is looking for them."""
        for rank, result in enumerate(results):
            self.show_result(*result)
            track = self._by_video[result[0]]
            track.rank = rank
            if track.state == State.FOUND and track.video_id in known_videos:
                track.state = State.REPEATED
        self.sort_results()

    def show_playlists(self, playlists):
        found = [
            Track(item.title, item.author, item.cover_url, video_id=item.id, state=State.PLAYLIST)
            for item in playlists
        ]
        self.tracks = found + self.tracks

    @property
    def can_read_player(self):
        """False while the app needs the files of the player closed."""
        return self.player_connected and not self.ejecting and not self.saving

    @property
    def shows_player(self):
        return self.search_in == SearchIn.PLAYER

    @property
    def shown(self):
        """The songs of the list in the window."""
        return self.filtered_songs if self.shows_player else self.tracks

    def tracks_of(self, folder, files, state):
        """A song that was in the list before keeps its track, with what the app read from it."""
        for file in files:
            if str(file) not in self._player_tracks:
                path = file.relative_to(folder)
                artist, title = names_on_player(path)
                self._player_tracks[str(file)] = Track(
                    title, artist, path=path.as_posix(), file=str(file), state=state
                )
        songs = [self._player_tracks[str(file)] for file in files]
        return sorted(songs, key=lambda song: (plain(song.artist), plain(song.title)))

    def show_deleted_songs(self, folder, files):
        self.deleted_songs = self.tracks_of(folder, files, State.DELETED)

    def show_player_songs(self, folder, files):
        songs = self.player_songs = self.tracks_of(folder, files, State.STORED)
        if self.playlist not in (*self.playlists, DELETED):
            self.playlist = ""
        self.filter_player(self.player_filter)
        if self.wanted:
            path, self.wanted = song_id(self.wanted), ""
            self.selected = next((song for song in songs if song_id(song.path) == path), None)

    def forget_song(self, file):
        """The song leaves the list, until the next one has its new path."""
        track = self._player_tracks.pop(file, None)
        if track is self.selected:
            self.selected = None
        for songs in (self.player_songs or [], self.filtered_songs, self.deleted_songs):
            songs[:] = [song for song in songs if song is not track]

    def forget_player_songs(self):
        self.player_songs, self.filtered_songs = None, []
        self.playlists, self.playlist = {}, ""
        if self.selected and self.selected.file:
            self.selected = None

    def filter_player(self, words):
        """Show the songs that have all the words, in the artist or in the title."""
        self.player_filter = words
        parts = [plain(word) for word in words.split()]
        self.filtered_songs = [
            song
            for song in self.songs_of(self.playlist)
            if all(part in plain(f"{song.artist} {song.title}") for part in parts)
        ]

    def songs_of(self, playlist):
        """The songs of a playlist in its order, or all the songs."""
        songs = self.player_songs or []
        if playlist == DELETED:
            return self.deleted_songs
        if not playlist:
            return songs
        by_id = {song_id(song.path): song for song in songs}
        # A song can be twice in the file of a playlist. The list shows it once.
        return [by_id[song] for song in dict.fromkeys(self.playlists[playlist]) if song in by_id]

    def open_player_playlist(self, name):
        self.playlist, self.selected = name, None
        self.filter_player(self.player_filter)

    def change_playlist(self, name, track):
        """Add or remove the song. Return the name of the playlist, and if the song is inside."""
        # FAT does not accept two files whose names differ only in the case.
        name = next((old for old in self.playlists if old.casefold() == name.casefold()), name)
        songs, song = self.playlists.setdefault(name, []), song_id(track.path)
        inside = song not in songs
        if inside:
            songs.append(song)
        else:
            self.playlists[name] = [other for other in songs if other != song]
        self.filter_player(self.player_filter)
        return name, inside

    def delete_playlist(self, name):
        del self.playlists[name]
        if self.playlist == name:
            self.open_player_playlist("")

    @property
    def player_hint(self):
        """Why the list of the player is empty."""
        if not self.player_connected:
            return "Conecte o player para ver as músicas dele"
        if self.player_songs is None:
            return "Lendo as músicas do player..."
        if not self.player_songs:
            return "O player está vazio"
        if self.playlist and not self.songs_of(self.playlist):
            return "Nada aqui" if self.playlist == DELETED else "Essa playlist está vazia"
        return "Nenhuma música com esse nome"

    def label(self, track):
        plays = track is self.sound_track and self.sound == SoundState.PLAYING
        return "pausar" if plays and track.state == State.STORED else track.label()

    def use_next_order(self):
        orders = list(ORDERS)
        self.order = orders[(orders.index(self.order) + 1) % len(orders)]
        self.sort_results()

    def sort_results(self):
        keys = {
            Order.RELEVANCE: lambda track: track.rank,
            Order.SHORTEST: lambda track: track.duration,
            Order.LONGEST: lambda track: -track.duration,
        }
        others = [track for track in self.tracks if track.state != State.FOUND]
        self.tracks = sorted(self.results, key=keys[self.order]) + others

    @property
    def results(self):
        return [track for track in self.tracks if track.state == State.FOUND]

    def update_stage(self, stage, fraction):
        self.stages[stage] = fraction

    def update_copy(self, name, done, total):
        """`name` is the file at work, as Artist/Album/Artist - Title.m4a."""
        self.update_stage(Stage.COPY, done / total if total else 1.0)
        # Another version in the search results can have the same path.
        track = next(
            (track for track in self.tracks if track.path == name and track.state != State.FOUND),
            None,
        )
        if not track:
            artist, title = names_in(name)
            track = Track(title, artist, path=name)
            self.tracks.append(track)
        if self.current is not track and self.current and self.current.state == State.COPYING:
            self.current.state = State.ON_PLAYER
        track.state, self.current = State.COPYING, track

    def finish_copy(self, count):
        self.songs_copied += count
        for track in self.tracks:
            if track.state in (State.COPYING, State.READY):
                track.state = State.ON_PLAYER
        self.stages[Stage.COPY] = 1.0
        self.copying, self.copied, self.current = False, True, None

    def stop_copy(self):
        """After an error, the song at work goes back to the queue."""
        for track in self.tracks:
            if track.state == State.COPYING:
                track.state = State.READY
        self.copying, self.current = False, None

    def settle(self, known_videos, queued):
        """After a run, no song stays at work: it is a repeated one, or the user can ask again."""
        for track in self.tracks:
            if track.state in UNFINISHED and track.video_id not in queued:
                track.state = State.REPEATED if track.video_id in known_videos else State.FOUND

    def select(self, track):
        """Show this song large. The second click returns to the song at work."""
        self.selected = None if track is self.selected else track

    @property
    def hero(self):
        """The song to show large: the one the user clicked, the one that plays or is at work."""
        playing = self.sound_track if self.sound != SoundState.STOPPED else None
        return self.selected or playing or self.current or next(iter(self.shown), None)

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
    def storage(self):
        """The songs and the free space of the connected player, one per line."""
        count = "" if self.player_songs is None else songs_text(len(self.player_songs))
        return [line for line in (count, self.free_space) if line]

    @property
    def queue_progress(self):
        """The song at work and the size of the queue, for a user who looks at other songs."""
        parts = []
        if self.current and self.current.at_work:
            title = self.current.title
            short = title if len(title) <= 24 else f"{title[:23].rstrip()}…"
            parts.append(f"{short}: {self.current.label()}")
        waiting = sum(track.state == State.WAITING for track in self.tracks)
        if waiting:
            parts.append(f"mais {waiting} na fila" if parts else f"{waiting} na fila")
        return " · ".join(parts)

    @property
    def player(self):
        """Title, details and mood ("idle", "busy" or "ok") of the player."""
        waiting = f"{self.songs_waiting} para copiar" if self.songs_waiting else ""
        if self.copying and self.songs_waiting > 1:
            waiting = f"Copiando {songs_text(self.songs_waiting)} para o player"
        elif self.running and self.queue_progress:
            waiting = self.queue_progress
        elif self.problem:
            waiting = self.problem
        if self.saving:
            return "NÃO DESCONECTE", "Salvando a música no player", "busy"
        if self.copying:
            return "NÃO DESCONECTE", waiting or "Copiando as músicas para o player", "busy"
        if not self.player_chosen:
            hint = "Escolha a pasta do player nas opções"
            return "SEM PLAYER", self.running and self.queue_progress or hint, "idle"
        if not self.player_connected:
            return "CONECTE O PLAYER", waiting or "Nada para copiar", "idle"
        if self.copied and not self.running and not self.songs_waiting:
            copied = self.songs_copied
            ending = "copiada" if copied == 1 else "copiadas"
            detail = f"{songs_text(copied)} {ending}" if copied else "Tudo copiado"
            return "PODE EJETAR", detail, "ok"
        return "PLAYER CONECTADO", waiting or self.free_space, "idle"
