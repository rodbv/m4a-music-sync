"""The songs already downloaded or already on the player."""

import json
import re
from pathlib import Path

from m4a_music_sync.naming import song_keys


def keys_of(path):
    """Song keys of an Artist/Album/NN - Title.m4a file."""
    return song_keys(path.parent.parent.name, re.sub(r"^\d+ - ", "", path.stem))


def songs_in(folder):
    return set().union(*map(keys_of, Path(folder).glob("*/*/*.m4a")))


def next_track_number(album_folder):
    names = (path.name for path in Path(album_folder).glob("*.m4a"))
    return max((int(m[1]) for name in names if (m := re.match(r"(\d+) - ", name))), default=0) + 1


class VideoHistory:
    """Video ids that need no new download, kept in a JSON file."""

    def __init__(self, path):
        self.path = Path(path)
        text = self.path.read_text("utf-8") if self.path.exists() else "{}"
        self.videos = json.loads(text)

    def __contains__(self, video_id):
        return video_id in self.videos

    def add(self, video_id, name):
        self.videos[video_id] = name
        partial = self.path.with_suffix(".tmp")
        partial.write_text(json.dumps(self.videos, ensure_ascii=False, indent=1), "utf-8")
        partial.replace(self.path)
