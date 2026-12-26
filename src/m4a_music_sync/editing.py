"""Correct a song that the user already has, take it out of the player, or put it back."""

import os
import shutil
from contextlib import suppress
from pathlib import Path
from tempfile import TemporaryDirectory

from m4a_music_sync.player import copy_file
from m4a_music_sync.playlists import remove_from_playlists, rename_in_playlists
from m4a_music_sync.tagging import make_cover, read_song, write_tagged


class SongExists(Exception):
    """Another song already has the new names."""


def edit_song(folder, path, song, backups, playlist_backups):
    """Write the names of `song`, and its cover if it has an address. Return the new path.

    The player shows the names of the files too, so the file moves, also in the playlists.
    Both backups are folders on the PC. They receive the song and the playlists as they were before
    their first change.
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
        _copy(tagged, new)
    if not same_file:
        rename_in_playlists(folder, path, song.path, song.title, Path(playlist_backups))
        _remove(folder, path)
    _finish_writing()
    return song.path


def delete_song(folder, path, deleted, backups):
    """Move a song from the player to `deleted`, a folder on the PC."""
    folder = Path(folder)
    _copy(folder / path, _free_place(Path(deleted) / path))
    remove_from_playlists(folder, path, backups)
    _remove(folder, path)


def restore_song(folder, path, deleted):
    """Move a song from `deleted` to the player again."""
    if (Path(folder) / path).exists():
        raise SongExists(path)
    _copy(Path(deleted) / path, Path(folder) / path)
    _remove(Path(deleted), path)


def _free_place(file):
    """Another deleted song can have the same path, and it must stay."""
    number, place = 1, file
    while place.exists():
        number += 1
        place = file.with_stem(f"{file.stem} ({number})")
    return place


def _copy(source, destination):
    for _ in copy_file(source, destination):
        pass


def _remove(folder, path):
    (folder / path).unlink()
    remove_empty_folders((folder / path).parent, folder)
    _finish_writing()


def _finish_writing():
    """The cable can leave as soon as the app says so."""
    if hasattr(os, "sync"):
        os.sync()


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
