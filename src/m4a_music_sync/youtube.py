"""Everything that talks to YouTube, through yt-dlp."""

from pathlib import Path
from urllib.parse import urlparse

import yt_dlp

HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com", "youtu.be"}


class DownloadFailed(Exception):
    pass


class YouTubeBlocked(DownloadFailed):
    pass


class _Silent:
    def debug(self, message): ...

    info = warning = error = debug


def is_link(text):
    url = urlparse(text)
    return url.scheme in ("http", "https") and url.hostname in HOSTS


class YouTube:
    def __init__(self, browser=None):
        self.options = {
            "format": "bestaudio[ext=m4a]",
            # A link to a video opened from a playlist means that one video.
            "noplaylist": True,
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

    def video_ids(self, url):
        info = self._extract(url, extract_flat="in_playlist")
        if "entries" in info:
            return [entry["id"] for entry in info["entries"]]
        return [info["id"]]

    def info(self, video_id):
        return self._extract(f"https://www.youtube.com/watch?v={video_id}")

    def download(self, video_id, folder):
        self._extract(
            f"https://www.youtube.com/watch?v={video_id}",
            download=True,
            outtmpl=str(Path(folder) / "audio.%(ext)s"),
        )
        return Path(folder) / "audio.m4a"
