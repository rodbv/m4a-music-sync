"""The stages of one run and the states of one song, shared by the work and by what shows it."""

from enum import StrEnum


class Stage(StrEnum):
    SEARCH = "search"
    DOWNLOAD = "download"
    PROCESS = "process"
    COPY = "copy"


class State(StrEnum):
    FOUND = "found"  # A search result that the user can download.
    PLAYLIST = "playlist"  # Not a song: a search result that the user can open.
    WAITING = "waiting"
    DOWNLOADING = "downloading"
    PROCESSING = "processing"
    READY = "ready"  # On the PC.
    REPEATED = "repeated"
    FAILED = "failed"
    COPYING = "copying"
    ON_PLAYER = "on_player"
    STORED = "stored"  # In the list of all the songs of the player.
    DELETED = "deleted"  # Not on the player any more. The PC keeps it.


class Order(StrEnum):
    """The order of the search results."""

    RELEVANCE = "relevance"
    SHORTEST = "shortest"
    LONGEST = "longest"


class SearchIn(StrEnum):
    """What a search finds."""

    SONGS = "songs"  # Published songs, from YouTube Music.
    VIDEOS = "videos"  # All of YouTube.
    PLAYLISTS = "playlists"  # Playlists and albums.
    PLAYER = "player"  # The songs of the connected player, without YouTube.


class SoundState(StrEnum):
    STOPPED = "stopped"
    LOADING = "loading"
    PLAYING = "playing"
    PAUSED = "paused"


STAGES = {
    Stage.SEARCH: "Procurar",
    Stage.DOWNLOAD: "Baixar",
    Stage.PROCESS: "Arrumar",
    Stage.COPY: "Copiar",
}
