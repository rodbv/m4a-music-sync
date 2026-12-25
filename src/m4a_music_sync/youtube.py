"""Everything that talks to YouTube, through yt-dlp."""

from pathlib import Path

import yt_dlp
from ytmusicapi import YTMusic

from m4a_music_sync.links import video_id_in, video_link

SHORTEST_SONG = 60  # Seconds.


class DownloadFailed(Exception):
    pass


class YouTubeBlocked(DownloadFailed):
    pass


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

    def _extract(self, url, download=False, **options):
        try:
            with yt_dlp.YoutubeDL(self.options | options) as ydl:
                return ydl.extract_info(url, download=download)
        except yt_dlp.utils.DownloadError as error:
            kind = YouTubeBlocked if "not a bot" in str(error) else DownloadFailed
            raise kind(str(error)) from error

    def videos(self, url):
        """The videos of a link, with the id and what YouTube lists about them."""
        if video_id := video_id_in(url):
            return [{"id": video_id}]
        info = self._extract(url, extract_flat="in_playlist")
        return list(info["entries"]) if "entries" in info else [info]

    def search(self, words, count=8):
        """The best results of YouTube, which accepts spelling mistakes."""
        # One page of YouTube has about 20 videos, enough to replace the ones that are not songs.
        info = self._extract(f"ytsearch20:{words}", extract_flat=True)
        return [video for video in info["entries"] if is_song(video)][:count]

    def songs(self, words, count=8):
        """The best results of YouTube Music, as `search` gives them.

        This has no covers of fans, clips or tutorials, only published songs.
        """
        try:
            found = YTMusic().search(words, filter="songs", limit=count)
            videos = [_as_video(song) for song in found if song["videoId"]]
        except Exception as error:
            # The library reads the pages of YouTube Music. When they change, any error can
            # appear, and the caller uses the other search.
            raise DownloadFailed(str(error)) from error
        return [video for video in videos if is_song(video)][:count]

    def info(self, video_id):
        return self._extract(video_link(video_id))

    def download(self, video_id, folder, on_fraction):
        def hook(status):
            size = status.get("total_bytes") or status.get("total_bytes_estimate")
            if status["status"] == "downloading" and size:
                # The last part (1) is for the caller, when the file is complete.
                on_fraction(min(status.get("downloaded_bytes", 0) / size, 0.99))

        self._extract(
            video_link(video_id),
            download=True,
            progress_hooks=[hook],
            outtmpl=str(Path(folder) / "audio.%(ext)s"),
        )
        return Path(folder) / "audio.m4a"
