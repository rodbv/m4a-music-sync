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
    """Song keys of an Artist/Album/Artist - Title.m4a file, or NN - Title.m4a."""
    artist = path.parent.parent.name
    title = path.stem.removeprefix(f"{artist} - ")
    if title == path.stem:
        title = re.sub(r"^\d+ - ", "", title)
    return song_keys(artist, title)


def songs_in(folder):
    return set().union(*map(keys_of, Path(folder).glob("*/*/*.m4a")))


def find_song(folders, keys):
    """The file of a song in Artist/Album folders, or None."""
    files = (path for folder in folders for path in Path(folder).glob("*/*/*.m4a"))
    return next((path for path in files if keys_of(path) & keys), None)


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
