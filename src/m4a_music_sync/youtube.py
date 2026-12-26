"""Everything that talks to YouTube, through yt-dlp."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import suppress
from dataclasses import dataclass
from itertools import chain, zip_longest
from pathlib import Path

import yt_dlp
from ytmusicapi import YTMusic

SHORTEST_SONG = 60  # Seconds.
COVER_SIZE = 190  # Smallest width of the picture of a playlist.


class DownloadFailed(Exception):
    pass


class YouTubeBlocked(DownloadFailed):
    pass


@dataclass(frozen=True)
class Playlist:
    """A playlist or an album."""

    id: str
    title: str
    author: str
    cover_url: str = ""


class _Silent:
    def debug(self, message): ...

    info = warning = error = debug


def is_song(video):
    """False for a live stream, which has no duration, and for a clip or a Short."""
    title = (video.get("title") or "").lower()
    is_short = "#short" in title or "/shorts/" in (video.get("url") or "")
    return (video.get("duration") or 0) >= SHORTEST_SONG and not is_short


def _as_video(song):
    """A song of YouTube Music as yt-dlp describes the same video."""
    artists = " / ".join(artist["name"] for artist in song["artists"])
    return {
        "id": song["videoId"],
        "title": song["title"],
        "channel": f"{artists} - Topic",
        "album": (song.get("album") or {}).get("name"),
        "duration": song.get("duration_seconds"),
    }


def _as_playlist(found):
    """A playlist or an album of YouTube Music. Both open as a playlist of YouTube."""
    if found["resultType"] == "album":
        artists = " / ".join(artist["name"] for artist in found["artists"])
        playlist_id, author = found["playlistId"], f"Álbum · {artists}"
    else:
        playlist_id = found["browseId"].removeprefix("VL")
        author = f"Playlist · {found['author']}"
    covers = sorted(found["thumbnails"], key=lambda cover: cover["width"])
    large = [cover for cover in covers if cover["width"] >= COVER_SIZE] or covers[-1:]
    return Playlist(playlist_id, found["title"], author, large[0]["url"] if large else "")


def _ask_youtube_music(kind, words, count):
    try:
        return YTMusic().search(words, filter=kind, limit=count)
    except Exception as error:
        # The library reads the pages of YouTube Music. When they change, any error can appear.
        raise DownloadFailed(str(error)) from error


def _convert(convert, found):
    try:
        return [convert(result) for result in found]
    except (KeyError, TypeError, AttributeError) as error:
        raise DownloadFailed(f"unknown format: {error!r}") from error


def video_link(video_id):
    return f"https://www.youtube.com/watch?v={video_id}"


class YouTube:
    def __init__(self, browser=None):
        self.options = {
            "format": "bestaudio[ext=m4a]",
            "logger": _Silent(),
            "noprogress": True,
            "js_runtimes": {"deno": {}, "node": {}},
            "sleep_interval_requests": 1,
        }
        if browser:
            self.options["cookiesfrombrowser"] = (browser,)
        self.known = {}  # What YouTube said about the last video, by its id.

    def _extract(self, url, download=False, **options):
        return self._use(lambda ydl: ydl.extract_info(url, download=download), options)

    def _use(self, action, options):
        try:
            with yt_dlp.YoutubeDL(self.options | options) as ydl:
                return action(ydl)
        except yt_dlp.utils.DownloadError as error:
            kind = YouTubeBlocked if "not a bot" in str(error) else DownloadFailed
            raise kind(str(error)) from error

    def playlist(self, playlist_id):
        """The videos of a playlist or album, with what YouTube lists about them."""
        link = f"https://www.youtube.com/playlist?list={playlist_id}"
        return list(self._extract(link, extract_flat="in_playlist")["entries"])

    def playlists(self, words, count=20):
        """The best playlists and albums of YouTube Music, in turns."""
        with ThreadPoolExecutor() as pool:
            found = pool.map(
                lambda kind: _ask_youtube_music(kind, words, count), ("playlists", "albums")
            )
            in_turns = chain.from_iterable(zip_longest(*found))
        playlists = _convert(_as_playlist, [result for result in in_turns if result])
        return [playlist for playlist in playlists if playlist.id][:count]

    def search(self, words, count=8):
        """The best results of YouTube, which accepts spelling mistakes."""
        # One page of YouTube has about 20 videos, enough to replace the ones that are not songs.
        info = self._extract(f"ytsearch20:{words}", extract_flat=True)
        return [video for video in info["entries"] if is_song(video)][:count]

    def songs(self, words, count=8):
        """The best results of YouTube Music, as `search` gives them.

        This has no covers of fans, clips or tutorials, only published songs.
        """
        videos = _convert(_as_video, _ask_youtube_music("songs", words, count))
        return [video for video in videos if video["id"] and is_song(video)][:count]

    def info(self, video_id):
        info = self._extract(video_link(video_id))
        self.known = {video_id: info}
        return info

    def download(self, video_id, folder, on_fraction):
        def hook(status):
            size = status.get("total_bytes") or status.get("total_bytes_estimate")
            if status["status"] == "downloading" and size:
                # The last part (1) is for the caller, when the file is complete.
                on_fraction(min(status.get("downloaded_bytes", 0) / size, 0.99))

        options = {"progress_hooks": [hook], "outtmpl": str(Path(folder) / "audio.%(ext)s")}
        audio = Path(folder) / "audio.m4a"
        if info := self.known.pop(video_id, None):
            # Another question to YouTube takes some seconds, so the first answer is enough.
            with suppress(DownloadFailed):
                self._use(lambda ydl: ydl.process_ie_result(info, download=True), options)
                if audio.exists():
                    return audio
        self._extract(video_link(video_id), download=True, **options)
        return audio
