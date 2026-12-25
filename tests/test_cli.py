from pathlib import Path

from m4a_music_sync.cli import ask_link, choose_folders
from m4a_music_sync.settings import Settings

PLAYLIST = "https://www.youtube.com/playlist?list=PL1"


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
