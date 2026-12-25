"""The playlists of the player: .m3u files next to its songs folder.

Other programs also write these files, so a change touches only the lines of one song.
"""

import os
import unicodedata
from pathlib import Path

from m4a_music_sync.naming import file_name

HEADER, NEW_LINE = "#EXTM3U", "\r\n"


def song_id(path):
    """A path inside the songs folder, in one spelling. FAT ignores the case of the letters."""
    return unicodedata.normalize("NFC", str(path).replace("\\", "/")).casefold()


def drive_folder(songs_folder):
    """Where the player looks for playlists: the folder that contains `Music`."""
    folder = Path(songs_folder)
    return folder.parent if folder.name.casefold() == "music" else folder


def read_playlists(songs_folder):
    """The ids of the songs of each playlist, by the name of the playlist."""
    return {
        file.stem: [song for line in _lines(file) if (song := _song_of(line, songs_folder))]
        for file in _files(songs_folder)
    }


def change_playlist(songs_folder, name, path, title, inside, backups):
    """Put a song in a playlist, or take it out. `path` is inside the songs folder.

    `backups` is a folder on the PC. It receives each playlist as it was before its first change.
    """
    folder = drive_folder(songs_folder)
    file = folder / f"{file_name(name)}.m3u"
    lines = _lines(file) if file.exists() else [HEADER + NEW_LINE]
    if file.exists():
        _keep(file, Path(backups))
    kept = _without(lines, song_id(path), songs_folder)
    if inside:
        if len(kept) < len(lines):
            return  # The song is already there.
        if kept and not kept[-1].endswith("\n"):
            kept[-1] += NEW_LINE
        entry = (Path(songs_folder) / path).relative_to(folder)
        kept += [f"#EXTINF:-1,{title}{NEW_LINE}", "\\".join(entry.parts) + NEW_LINE]
    _write(file, "".join(kept))


def delete_playlist(songs_folder, name, backups):
    """Delete a playlist, not its songs. `backups` receives it as it was now."""
    file = drive_folder(songs_folder) / f"{name}.m3u"
    if file.exists():
        Path(backups).mkdir(parents=True, exist_ok=True)
        _write(Path(backups) / f"{name} (apagada).m3u", _decoded(file.read_bytes()))
        file.unlink()


def remove_from_playlists(songs_folder, path, backups):
    """Take a song out of every playlist."""
    for file in _files(songs_folder):
        lines = _lines(file)
        kept = _without(lines, song_id(path), songs_folder)
        if len(kept) < len(lines):
            _keep(file, Path(backups))
            _write(file, "".join(kept))


def rename_in_playlists(songs_folder, old, new, title, backups):
    """Follow a song to its new path, in every playlist."""
    folder = drive_folder(songs_folder)
    entry = "\\".join((Path(songs_folder) / new).relative_to(folder).parts)
    for file in _files(songs_folder):
        lines, changed = _lines(file), False
        for number, line in enumerate(lines):
            if _song_of(line, songs_folder) == song_id(old):
                changed = True
                lines[number] = entry + NEW_LINE
                if number and lines[number - 1].startswith("#EXTINF"):
                    lines[number - 1] = f"#EXTINF:-1,{title}{NEW_LINE}"
        if changed:
            _keep(file, backups)
            _write(file, "".join(lines))


def _files(songs_folder):
    return [
        file
        for file in sorted(drive_folder(songs_folder).iterdir())
        if file.suffix.lower() == ".m3u" and file.name[0] != "."
    ]


def _lines(file):
    # The strange bytes of an old file stay the same after a change.
    return _decoded(file.read_bytes()).splitlines(keepends=True)


def _decoded(content):
    return content.decode("utf-8", errors="surrogateescape")


def _song_of(line, songs_folder):
    """Id of the song of a line. Empty for comments and for files outside the songs folder."""
    entry = line.strip().lstrip("\ufeff")
    if not entry or entry.startswith("#"):
        return ""
    song = song_id(entry).lstrip("/")
    inside = song_id(Path(songs_folder).relative_to(drive_folder(songs_folder)).as_posix())
    if inside == ".":
        return song
    return song.removeprefix(f"{inside}/") if song.startswith(f"{inside}/") else ""


def _without(lines, song, songs_folder):
    kept = []
    for line in lines:
        if _song_of(line, songs_folder) == song:
            if kept and kept[-1].startswith("#EXTINF"):
                kept.pop()
        else:
            kept.append(line)
    return kept


def _keep(file, backups):
    backup = backups / file.name
    if not backup.exists():
        backups.mkdir(parents=True, exist_ok=True)
        _write(backup, _decoded(file.read_bytes()))


def _write(file, text):
    """Replace the file only when the new one is complete."""
    partial = file.with_suffix(".part")
    with open(partial, "wb") as target:
        target.write(text.encode("utf-8", errors="surrogateescape"))
        target.flush()
        os.fsync(target.fileno())
    partial.replace(file)
