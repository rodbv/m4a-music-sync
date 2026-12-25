"""Find the player and copy the new songs to it."""

import json
import os
import sys
from pathlib import Path

from m4a_music_sync.library import keys_of, songs_in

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
    so the label decides.
    """
    if not folder:
        return None
    folder = Path(folder)
    if folder.is_dir() and label_of(folder) == label:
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
        self.items = json.loads(self.path.read_text("utf-8")) if self.path.exists() else []

    def replace(self, items):
        self.items = list(items)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        partial = self.path.with_suffix(".tmp")
        partial.write_text(json.dumps(self.items, ensure_ascii=False, indent=1), "utf-8")
        partial.replace(self.path)

    def add(self, item):
        self.replace([*self.items, item])

    def remove(self, item):
        self.replace(other for other in self.items if other != item)


def copy_songs(to_copy, music_folder, player_folder, report=lambda song, done, total: None):
    """Copy the waiting songs. A song leaves the list only when it is on the player.

    `report` receives the song name, the bytes already copied and the total bytes.
    """
    names = _missing_songs(to_copy, Path(music_folder), songs_in(player_folder))
    total = sum((Path(music_folder) / name).stat().st_size for name in names)
    done = 0
    for name in names:
        source = Path(music_folder) / name
        for size in _copy_file(source, Path(player_folder) / name):
            done += size
            report(source.stem, done, total)
        to_copy.remove(name)
    if hasattr(os, "sync"):
        os.sync()  # Folder entries, which fsync of the files does not include.
    return len(names)


def _missing_songs(to_copy, music_folder, on_player):
    names = []
    for name in list(to_copy.items):
        source = music_folder / name
        if source.is_file() and not keys_of(source) & on_player:
            names.append(name)
            on_player |= keys_of(source)
        else:
            to_copy.remove(name)
    return names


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
