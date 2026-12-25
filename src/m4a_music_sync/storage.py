"""The lists that the program keeps between runs, in JSON files."""

import json
from pathlib import Path


def read_json(path, default):
    return json.loads(path.read_text("utf-8")) if path.exists() else default


def write_json(path, data):
    """Replace the file in one step, so a stop in the middle leaves the old content."""
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(".tmp")
    partial.write_text(json.dumps(data, ensure_ascii=False, indent=1), "utf-8")
    partial.replace(path)


class JsonList:
    """A list kept in a JSON file."""

    def __init__(self, path):
        self.path = Path(path)
        self.items = read_json(self.path, [])

    def replace(self, items):
        self.items = list(items)
        write_json(self.path, self.items)

    def add(self, item):
        self.replace([*self.items, item])

    def remove(self, item):
        self.replace(other for other in self.items if other != item)


class VideoHistory:
    """Video ids that need no new download, kept in a JSON file."""

    def __init__(self, path):
        self.path = Path(path)
        self.videos = read_json(self.path, {})

    def __contains__(self, video_id):
        return video_id in self.videos

    def add(self, video_id, name):
        self.videos[video_id] = name
        write_json(self.path, self.videos)
