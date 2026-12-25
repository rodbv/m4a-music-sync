"""Correct the names and the cover of a song that the user already has."""

import os
import shutil
from contextlib import suppress
from pathlib import Path
from tempfile import TemporaryDirectory

from m4a_music_sync.player import copy_file
from m4a_music_sync.playlists import rename_in_playlists
from m4a_music_sync.tagging import make_cover, read_song, write_tagged


class SongExists(Exception):
    """Another song already has the new names."""


def edit_song(folder, path, song, backups):
    """Write the names of `song`, and its cover if it has an address. Return the new path.

    The player shows the names of the files too, so the file moves, also in the playlists.
    `backups` is a folder on the PC. It receives the song as it was before its first change.
    """
    folder, backup = Path(folder), Path(backups) / path
    old, new = folder / path, folder / song.path
    same_file = new.exists() and new.samefile(old)
    if new.exists() and not same_file:
        raise SongExists(song.name)
    with TemporaryDirectory() as temp:
        original, tagged = Path(temp) / "original.m4a", Path(temp) / "tagged.m4a"
        shutil.copyfile(old, original)
        write_tagged(original, _cover(song, original, temp), song, tagged, keep_others=True)
        if not backup.exists():
            backup.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(original, backup)
        if same_file:
            old.rename(new)  # FAT keeps the old capital letters without this.
        for _ in copy_file(tagged, new):
            pass
    if not same_file:
        rename_in_playlists(folder, path, song.path, song.title, Path(backups))
        old.unlink()
        remove_empty_folders(old.parent, folder)
    if hasattr(os, "sync"):
        os.sync()
    return song.path


def remove_empty_folders(folder, top):
    with suppress(OSError):  # A folder with files stays.
        while folder != top:
            folder.rmdir()
            folder = folder.parent


def _cover(song, original, temp):
    """The new cover, or the one that the song has."""
    if song.cover_url and (cover := make_cover(song.cover_url, temp)):
        return cover
    picture, _ = read_song(original)
    if not picture:
        return None
    old = Path(temp) / "old-cover"
    old.write_bytes(picture)
    is_jpeg = picture.startswith(b"\xff\xd8")
    return old if is_jpeg else make_cover(old.as_uri(), temp)
