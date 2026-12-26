"""Write tags and cover into the m4a, with ffmpeg, and read them from any song."""

import subprocess
import urllib.request
from pathlib import Path

import mutagen


def _ffmpeg(*args):
    subprocess.run(
        ["ffmpeg", "-nostdin", "-loglevel", "error", "-y", *map(str, args)],
        check=True,
        capture_output=True,
        # Without this, Windows opens a console for each call from the window.
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def make_cover(url, folder):
    """Return a square 500x500 JPEG, or None when the image is not available."""
    original, cover = Path(folder) / "original", Path(folder) / "cover.jpg"
    try:
        with urllib.request.urlopen(url, timeout=20) as response:
            original.write_bytes(response.read())
        # The player shows only 4:2:0 JPEG covers.
        square = "crop='min(iw,ih)':'min(iw,ih)',scale=500:500,format=yuvj420p"
        _ffmpeg("-i", original, "-vf", square, "-frames:v", 1, "-q:v", 3, cover)
    except (OSError, ValueError, subprocess.CalledProcessError):
        return None
    return cover


def write_tagged(audio, cover, song, destination, keep_others=False):
    """`keep_others` keeps the tags that `song` does not have, such as the genre."""
    tags = {
        "artist": song.artist,
        "album_artist": song.artist,
        "album": song.album,
        "title": song.title,
    }
    if song.track:
        tags["track"] = song.track
    inputs = ["-i", audio, *(["-i", cover] if cover else [])]
    streams = ["-map", "0:a"]
    if cover:
        streams += ["-map", "1", "-disposition:v", "attached_pic"]
    metadata = [arg for name, value in tags.items() for arg in ("-metadata", f"{name}={value}")]
    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_suffix(".part")
    _ffmpeg(
        *inputs,
        *streams,
        "-c",
        "copy",
        "-map_metadata",
        0 if keep_others else -1,
        *metadata,
        "-f",
        "ipod",
        partial,
    )
    partial.replace(destination)


def read_song(file):
    """The bytes of the cover, empty without one, and the duration in seconds.

    Raise FileNotFoundError when the file is gone, for example with the cable of the player.
    """
    try:
        song = mutagen.File(file)
    except mutagen.MutagenError as error:
        if not Path(file).exists():
            raise FileNotFoundError(file) from error
        return b"", 0
    if song is None:
        return b"", 0
    pictures = [picture.data for picture in getattr(song, "pictures", ())]  # FLAC
    for name, value in (song.tags or {}).items():
        if name == "covr":  # M4A
            pictures += map(bytes, value)
        elif name.startswith("APIC"):  # MP3
            pictures.append(value.data)
    return (pictures[0] if pictures else b""), int(song.info.length)


def read_names(file):
    """Title, artist and album of an m4a. Empty for the ones that it does not have."""
    try:
        tags = mutagen.File(file).tags or {}
    except (mutagen.MutagenError, AttributeError):
        tags = {}
    return tuple((tags.get(name) or [""])[0] for name in ("\xa9nam", "\xa9ART", "\xa9alb"))
