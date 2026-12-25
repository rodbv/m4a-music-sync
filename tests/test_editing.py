"""The files of a corrected song. The tags are in test_player_songs.py, which needs ffmpeg."""

import shutil

import pytest

from m4a_music_sync.editing import delete_song, edit_song
from m4a_music_sync.song import Song

OLD = "Beyonce/L/Beyonce - Sory.m4a"


@pytest.fixture
def folder(tmp_path, monkeypatch):
    def copy(audio, cover, song, destination, keep_others):
        shutil.copyfile(audio, destination)

    monkeypatch.setattr("m4a_music_sync.editing.write_tagged", copy)
    file = tmp_path / "Music" / OLD
    file.parent.mkdir(parents=True)
    file.write_text("audio")
    return tmp_path / "Music"


def files(folder):
    return [str(file.relative_to(folder).as_posix()) for file in folder.rglob("*.*")]


def test_change_of_capital_letters_never_loses_the_song(folder, tmp_path):
    """On Windows and on the player, both names are the same file."""
    edit_song(folder, OLD, Song("Beyonce", "SORY", "L"), tmp_path / "backups", tmp_path / "lists")
    assert files(folder) == ["Beyonce/L/Beyonce - SORY.m4a"]
    edit_song(
        folder,
        files(folder)[0],
        Song("BEYONCE", "Sory", "l"),
        tmp_path / "backups",
        tmp_path / "lists",
    )
    (left,) = files(folder)
    assert left.casefold() == OLD.casefold()
    assert (folder / left).read_text() == "audio"


def test_other_songs_of_the_album_stay(folder, tmp_path):
    other = folder / "Beyonce/L/Beyonce - Halo.m4a"
    other.write_text("halo")
    edit_song(
        folder, OLD, Song("Beyoncé", "Sorry", "Lemonade"), tmp_path / "backups", tmp_path / "lists"
    )
    assert sorted(files(folder)) == [
        "Beyonce/L/Beyonce - Halo.m4a",
        "Beyoncé/Lemonade/Beyoncé - Sorry.m4a",
    ]


def test_full_player_keeps_the_song(folder, tmp_path, monkeypatch):
    def full(_):
        raise OSError("No space left on device")

    monkeypatch.setattr("os.fsync", full)
    with pytest.raises(OSError, match="No space"):
        edit_song(
            folder,
            OLD,
            Song("Beyoncé", "Sorry", "Lemonade"),
            tmp_path / "backups",
            tmp_path / "lists",
        )
    assert files(folder) == [OLD]


def test_two_deleted_songs_with_the_same_path_are_both_kept(folder, tmp_path):
    for content in ("one", "two"):
        (folder / OLD).parent.mkdir(parents=True, exist_ok=True)
        (folder / OLD).write_text(content)
        delete_song(folder, OLD, tmp_path / "deleted", tmp_path / "lists")
    kept = sorted(file.read_text() for file in (tmp_path / "deleted").rglob("*.m4a"))
    assert (kept, files(folder)) == (["one", "two"], [])
