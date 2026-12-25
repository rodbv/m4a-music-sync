"""The songs already downloaded or already on the player."""

import json
import re
from pathlib import Path

from m4a_music_sync.naming import song_keys


def read_json(path, default):
    return json.loads(path.read_text("utf-8")) if path.exists() else default


def write_json(path, data):
    """Replace the file in one step, so a stop in the middle leaves the old content."""
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(".tmp")
    partial.write_text(json.dumps(data, ensure_ascii=False, indent=1), "utf-8")
    partial.replace(path)


def keys_of(path):
    """Song keys of an Artist/Album/NN - Title.m4a file."""
    return song_keys(path.parent.parent.name, re.sub(r"^\d+ - ", "", path.stem))


def songs_in(folder):
    return set().union(*map(keys_of, Path(folder).glob("*/*/*.m4a")))


def find_song(folders, keys):
    """The file of a song in Artist/Album folders, or None."""
    files = (path for folder in folders for path in Path(folder).glob("*/*/*.m4a"))
    return next((path for path in files if keys_of(path) & keys), None)


def next_track_number(album_folder):
    names = (path.name for path in Path(album_folder).glob("*.m4a"))
    return max((int(m[1]) for name in names if (m := re.match(r"(\d+) - ", name))), default=0) + 1


class VideoHistory:
    """Video ids that need no new download, kept in a JSON file."""

    def __init__(self, path):
        self.path = Path(path)
        self.videos = read_json(self.path, {})

    def __contains__(self, video_id):
        return video_id in self.videos

    def add(self, video_id, name):
        # The terminal and the window can be open at the same time.
        self.videos = read_json(self.path, {}) | {video_id: name}
        write_json(self.path, self.videos)
