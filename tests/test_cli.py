from pathlib import Path

import pytest

from m4a_music_sync.cli import ask_link, choose_folders
from m4a_music_sync.settings import Settings
from m4a_music_sync.youtube import is_link, video_id_in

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


@pytest.mark.parametrize(
    ("link", "expected"),
    [
        ("https://youtu.be/uz9NT98_ulk?si=x", "uz9NT98_ulk"),
        ("https://www.youtube.com/watch?v=uz9NT98_ulk&list=PL1", "uz9NT98_ulk"),
        (PLAYLIST, None),
    ],
)
def test_link_to_a_video_inside_a_playlist_means_that_video(link, expected):
    assert video_id_in(link) == expected


def test_enter_asks_for_the_playlist_once_and_saves_it(tmp_path):
    path = tmp_path / "settings.json"
    answers = iter(["", PLAYLIST])
    assert ask_link(Settings(), path, ask=lambda _: next(answers)) == PLAYLIST
    assert ask_link(Settings.load(path), path, ask=lambda _: "") == PLAYLIST


def test_music_folder_is_the_home_music_folder_by_default(tmp_path):
    settings = Settings.load(tmp_path / "missing.json")
    assert settings.music_path == Path.home() / "Music"


def test_chosen_folders_are_stored(tmp_path):
    path = tmp_path / "settings.json"
    answers = iter([tmp_path / "pc", tmp_path / "player"])
    choose_folders(
        Settings(), path, lambda _: "", lambda *_: next(answers), label_of=lambda _: "M2"
    )
    stored = Settings.load(path)
    assert stored.music_path == tmp_path / "pc"
    assert (stored.player_folder, stored.player_label) == (str(tmp_path / "player"), "M2")


def test_cancel_keeps_the_default_music_folder(tmp_path):
    path = tmp_path / "settings.json"
    choose_folders(Settings(), path, lambda _: "n", lambda *_: None)
    assert Settings.load(path).music_path == Path.home() / "Music"
