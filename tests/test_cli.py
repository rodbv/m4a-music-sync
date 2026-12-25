from pathlib import Path

import pytest

from m4a_music_sync.cli import ask_link
from m4a_music_sync.settings import Settings
from m4a_music_sync.youtube import is_link

PLAYLIST = "https://www.youtube.com/playlist?list=PL1"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("https://youtu.be/abc", True),
        (PLAYLIST, True),
        ("https://youtube.com.evil.example/watch?v=abc", False),
        ("bloody stream", False),
    ],
)
def test_is_link(text, expected):
    assert is_link(text) is expected


def test_enter_asks_for_the_playlist_once_and_saves_it(tmp_path):
    path = tmp_path / "settings.json"
    answers = iter(["", PLAYLIST])
    assert ask_link(Settings(), path, ask=lambda _: next(answers)) == PLAYLIST
    assert ask_link(Settings.load(path), path, ask=lambda _: "") == PLAYLIST


def test_music_folder_is_the_home_music_folder_by_default(tmp_path):
    settings = Settings.load(tmp_path / "missing.json")
    assert settings.music_path == Path.home() / "Music"
