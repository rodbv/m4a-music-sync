"""What a song is called, from the YouTube data and from Deezer."""

import json
import re
import urllib.parse
import urllib.request
from dataclasses import dataclass, replace
from itertools import zip_longest

from m4a_music_sync.naming import key, song_keys, song_path, title_case

DURATION_TOLERANCE = 10
NOISE = re.compile(
    r"\s*[(\[【][^)\]】]*\b(?:official|oficial|video|vídeo|audio|áudio|lyrics?|letra|legendado"
    r"|visualizer|hd|hq|4k|mv|m/v)\b[^)\]】]*[)\]】]",
    re.IGNORECASE,
)


# Channels that YouTube makes for songs without a channel of the artist.
SHARED_CHANNELS = {"Release", "Various Artists"}


@dataclass(frozen=True)
class Song:
    artist: str
    title: str
    album: str
    duration: int = 0
    cover_url: str = ""
    track: int = 0

    @property
    def keys(self):
        return song_keys(self.artist, self.title)

    @property
    def name(self):
        return f"{self.artist} - {self.title}"

    @property
    def path(self):
        return song_path(self.artist, self.album, self.title)


def channel_name(info):
    return re.sub(r"\s+-\s+Topic$", "", info.get("channel") or info.get("uploader") or "")


def from_youtube(info):
    channel = channel_name(info)
    title = NOISE.sub("", info["title"]).strip() or info["title"]
    if (info.get("channel") or "").endswith(" - Topic"):
        # The artist field of these videos can be in another script than the channel name.
        artist, title = channel, info.get("track") or title
        if channel in SHARED_CHANNELS and info.get("artists"):
            artist = " / ".join(info["artists"])
    elif info.get("track") and info.get("artists"):
        artist, title = info["artists"][0], info["track"]
    elif not re.search(r"\s[-–—]\s", title):
        artist = channel
    else:
        artist, title = (part.strip() for part in re.split(r"\s[-–—]\s", title, maxsplit=1))
    artist = artist or "YouTube"
    return Song(
        artist=artist,
        title=title,
        album=info.get("album") or artist,
        duration=int(info.get("duration") or 0),
        cover_url=info.get("thumbnail") or "",
    )


def _deezer(path, **params):
    return _ask("https://api.deezer.com/" + path, params)


def _itunes(**params):
    return _ask("https://itunes.apple.com/search", params)


def _ask(address, params):
    url = f"{address}?{urllib.parse.urlencode(params)}"
    try:
        with urllib.request.urlopen(url, timeout=20) as response:
            return json.load(response)
    except (OSError, ValueError):
        return {}


def _same_artist(a, b):
    a, b = key(a), key(b)
    return bool(a and b) and (a in b or b in a)


def _is_same_song(song, hit):
    return (
        key(hit["title"]) == key(song.title)
        and _same_artist(hit["artist"]["name"], song.artist)
        and abs(hit["duration"] - song.duration) <= DURATION_TOLERANCE
    )


def improve_with_deezer(song, deezer=_deezer):
    """Use Deezer's names, cover and track number, only when the song surely matches."""
    hits = deezer("search", q=f"{song.artist} {song.title}", limit=10).get("data", [])
    # Some videos are called "Title - Artist".
    swapped = replace(song, artist=song.title, title=song.artist)
    matches = [hit for hit in hits if _is_same_song(song, hit)] or [
        hit for hit in hits if _is_same_song(swapped, hit)
    ]
    if not matches:
        return song
    same_album = [hit for hit in matches if key(hit["album"]["title"]) == key(song.album)]
    hit = (same_album or matches)[0]
    return replace(
        song,
        artist=hit["artist"]["name"],
        title=hit["title"],
        album=hit["album"]["title"],
        cover_url=hit["album"].get("cover_xl") or song.cover_url,
        track=deezer(f"track/{hit['id']}").get("track_position") or 0,
    )


def find_names(words, pool, deezer=_deezer):
    """The songs of Deezer for these words, each one with the bytes of a small cover."""
    hits = _first_hits(words, lambda query: deezer("search", q=query, limit=6).get("data", []))

    def read(hit):
        song = Song(
            artist=hit["artist"]["name"],
            title=hit["title"],
            album=hit["album"]["title"],
            duration=hit["duration"],
            cover_url=hit["album"].get("cover_xl") or "",
            track=deezer(f"track/{hit['id']}").get("track_position") or 0,
        )
        return song, _picture(hit["album"].get("cover_medium"))

    with pool(max_workers=6) as workers:
        return list(workers.map(read, hits))


def find_covers(words, pool, deezer=_deezer, itunes=_itunes):
    """Addresses of large covers for these words, each one with the bytes of a small one."""

    def from_deezer(query):
        albums = [hit["album"] for hit in deezer("search", q=query, limit=12).get("data", [])]
        return [(a["cover_xl"], a["cover_medium"]) for a in albums if a.get("cover_xl")]

    def from_itunes(query):
        found = itunes(term=query, media="music", entity="song", limit=12).get("results", [])
        small = [hit["artworkUrl100"] for hit in found if hit.get("artworkUrl100")]
        return [
            (url.replace("100x100bb", "1000x1000bb"), url.replace("100x100bb", "200x200bb"))
            for url in small
        ]

    with pool(max_workers=8) as workers:
        both = list(workers.map(lambda find: _first_hits(words, find), (from_deezer, from_itunes)))
        # The best results of the two places come first.
        pairs = [pair for row in zip_longest(*both) for pair in row if pair]
        covers = list(dict.fromkeys(pairs))
        pictures = workers.map(lambda cover: _picture(cover[1]), covers)
        return [(large, small) for (large, _), small in zip(covers, pictures, strict=True) if small]


def _first_hits(words, find):
    """The names that need a correction often have words such as (HD) or [AMV]."""
    for query in dict.fromkeys((NOISE.sub("", words), re.sub(r"[(\[【].*?[)\]】]", "", words))):
        if hits := find(query):
            return hits
    return []


def _picture(url):
    try:
        with urllib.request.urlopen(url or "", timeout=10) as response:
            return response.read()
    except (OSError, ValueError):
        return b""


def with_clean_names(song):
    # An artist name in capitals is usually the real spelling (REM, YOASOBI).
    artist = song.artist if song.artist.isupper() else title_case(song.artist)
    return replace(song, artist=artist, title=title_case(song.title), album=title_case(song.album))
