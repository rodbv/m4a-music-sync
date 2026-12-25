"""The songs already downloaded or already on the player."""

from pathlib import Path

from m4a_music_sync.naming import names_in, song_keys

AUDIO = {".m4a", ".mp3", ".flac", ".wav", ".ogg", ".opus", ".aac", ".wma", ".ape"}


def keys_of(path):
    return song_keys(*names_in(path))


def song_files(folder):
    return Path(folder).glob("*/*/*.m4a")


def list_songs(folder, cancelled=lambda: False):
    """All the songs, also the ones that another program copied. None after a cancel.

    It reads only the names of the files, because a USB drive is slow.
    """
    songs = []
    for file in Path(folder).rglob("*"):
        if cancelled():
            return None
        # macOS leaves a hidden file with the same extension next to each song.
        if file.suffix.lower() in AUDIO and file.name[0] != ".":
            songs.append(file)
    return songs


def songs_in(folder):
    return set().union(*map(keys_of, song_files(folder)))


def find_song(folders, keys):
    """The file of a song in one of the folders, or None."""
    files = (path for folder in folders for path in song_files(folder))
    return next((path for path in files if keys_of(path) & keys), None)
