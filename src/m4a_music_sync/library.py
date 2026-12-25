"""The songs already downloaded or already on the player."""

from pathlib import Path

from m4a_music_sync.naming import names_in, song_keys


def keys_of(path):
    return song_keys(*names_in(path))


def song_files(folder):
    return Path(folder).glob("*/*/*.m4a")


def songs_in(folder):
    return set().union(*map(keys_of, song_files(folder)))


def find_song(folders, keys):
    """The file of a song in one of the folders, or None."""
    files = (path for folder in folders for path in song_files(folder))
    return next((path for path in files if keys_of(path) & keys), None)
