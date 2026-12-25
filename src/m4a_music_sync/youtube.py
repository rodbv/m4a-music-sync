"""Everything that talks to YouTube, through yt-dlp."""

import re
from pathlib import Path
from urllib.parse import parse_qs, urlparse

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


def video_id_in(link):
    """The id of a link to one video, or None. The playlist part of the link is ignored."""
    url = urlparse(link)
    video_id = url.path[1:] if url.hostname == "youtu.be" else parse_qs(url.query).get("v", [""])[0]
    return video_id if re.fullmatch(r"[\w-]{11}", video_id) else None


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

    def info(self, video_id):
        return self._extract(f"https://www.youtube.com/watch?v={video_id}")

    def download(self, video_id, folder, on_fraction):
        def hook(status):
            size = status.get("total_bytes") or status.get("total_bytes_estimate")
            if status["status"] == "downloading" and size:
                # The last part (1) is for the caller, when the file is complete.
                on_fraction(min(status.get("downloaded_bytes", 0) / size, 0.99))

        self._extract(
            f"https://www.youtube.com/watch?v={video_id}",
            download=True,
            progress_hooks=[hook],
            outtmpl=str(Path(folder) / "audio.%(ext)s"),
        )
        return Path(folder) / "audio.m4a"
