"""Find the player and copy the new songs to it."""

import os
import sys
from pathlib import Path

from m4a_music_sync.library import keys_of, read_json, songs_in, write_json

BLOCK_SIZE = 1024 * 1024


def drive_label(path):
    """Label of a Windows drive. Empty elsewhere, where the mount path has the label."""
    if sys.platform != "win32":
        return ""
    import ctypes

    label = ctypes.create_unicode_buffer(261)
    root = Path(path).anchor
    ok = ctypes.windll.kernel32.GetVolumeInformationW(root, label, 261, None, None, None, None, 0)
    return label.value if ok else ""


def drives():
    return os.listdrives() if sys.platform == "win32" else []


def find_player(folder, label, label_of=drive_label, drives=drives):
    """The songs folder of the connected player, or None.

    Windows can give the player another letter, or its letter to another drive,
    so the label decides. If the settings do not say it (None), the folder is enough.
    """
    if not folder:
        return None
    folder = Path(folder)
    if folder.is_dir() and (label is None or label_of(folder) == label):
        return folder
    if label:
        for drive in drives():
            moved = Path(drive) / folder.relative_to(folder.anchor)
            if label_of(drive) == label and moved.is_dir():
                return moved
    return None


class JsonList:
    """A list kept in a JSON file."""

    def __init__(self, path):
        self.path = Path(path)
        self.items = read_json(self.path, [])

    def replace(self, items):
        self.items = list(items)
        write_json(self.path, self.items)

    def add(self, item):
        # The terminal and the window can be open at the same time.
        self.replace([*read_json(self.path, []), item])

    def remove(self, item):
        self.replace(other for other in read_json(self.path, []) if other != item)


def copy_songs(to_copy, music_folders, player_folder, report=lambda name, done, total: None):
    """Copy the waiting songs. A song leaves the list when it is on the player, or when its file
    is in none of the music folders. It stays while one of those folders is not available.

    `report` receives the file name, the bytes already copied and the total bytes.
    """
    sources = _missing_songs(to_copy, music_folders, songs_in(player_folder))
    total = sum(source.stat().st_size for source in sources.values())
    done = 0
    for name, source in sources.items():
        for size in _copy_file(source, Path(player_folder) / name):
            done += size
            report(name, done, total)
        to_copy.remove(name)
    if hasattr(os, "sync"):
        os.sync()  # Folder entries, which fsync of the files does not include.
    return len(sources)


def _missing_songs(to_copy, music_folders, on_player):
    sources = {}
    all_available = all(Path(folder).is_dir() for folder in music_folders)
    for name in list(to_copy.items):
        places = [Path(folder) / name for folder in music_folders]
        source = next((place for place in places if place.is_file()), None)
        if source and not keys_of(source) & on_player:
            sources[name] = source
            on_player |= keys_of(source)
        elif source or all_available:
            to_copy.remove(name)
    return sources


def _copy_file(source, destination):
    """Copy in blocks and yield the size of each one."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_suffix(".part")
    try:
        with source.open("rb") as reader, partial.open("wb") as writer:
            while block := reader.read(BLOCK_SIZE):
                writer.write(block)
                # Without this the system keeps the data in memory and the progress is false.
                writer.flush()
                os.fsync(writer.fileno())
                yield len(block)
        partial.replace(destination)
    except OSError:
        partial.unlink(missing_ok=True)
        raise
