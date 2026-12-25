import io

import pytest
from rich.console import Console

from m4a_music_sync.cli import copy_to_player
from m4a_music_sync.screen import Timeline
from m4a_music_sync.session import Session
from m4a_music_sync.settings import Settings
from m4a_music_sync.storage import JsonList

SONG = "Coda/Great Days/01 - Great Days.m4a"


@pytest.fixture
def timeline():
    return Timeline(Console(file=io.StringIO(), width=100))


@pytest.fixture
def to_copy(tmp_path):
    (tmp_path / "pc" / SONG).parent.mkdir(parents=True)
    (tmp_path / "pc" / SONG).write_text("audio")
    songs = JsonList(tmp_path / "to-copy.json")
    songs.add(SONG)
    return songs


def session_for(tmp_path):
    settings = Settings(music_folder=str(tmp_path / "pc"), player_folder=str(tmp_path / "player"))
    return Session(settings, tmp_path)


def test_player_can_be_ejected_after_the_copy(tmp_path, to_copy, timeline):
    (tmp_path / "player").mkdir()
    assert copy_to_player(session_for(tmp_path), timeline, False) == tmp_path / "player"
    assert (tmp_path / "player" / SONG).exists()
    assert "NÃO DESCONECTE" in timeline.console.file.getvalue()


def test_songs_wait_when_the_player_is_not_connected(tmp_path, to_copy, timeline):
    assert copy_to_player(session_for(tmp_path), timeline, False) is None
    assert to_copy.items == [SONG]


def test_failed_copy_never_says_that_the_player_can_be_ejected(
    tmp_path, to_copy, timeline, monkeypatch
):
    def full(_):
        raise OSError("No space left on device")

    monkeypatch.setattr("os.fsync", full)
    (tmp_path / "player").mkdir()
    with pytest.raises(OSError, match="No space"):
        copy_to_player(session_for(tmp_path), timeline, False)
