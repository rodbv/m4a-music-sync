import pytest

from m4a_music_sync.settings import BrokenSettings, Settings


def test_old_music_folder_is_still_owned_after_a_change(tmp_path):
    (tmp_path / "old").mkdir()
    settings = Settings(str(tmp_path / "old"))
    settings.use_music_folder(tmp_path / "new")
    assert settings.owned_paths == [tmp_path / "new", tmp_path / "old"]


def test_same_music_folder_is_not_repeated(tmp_path):
    settings = Settings(str(tmp_path))
    settings.use_music_folder(tmp_path)
    assert settings.owned_paths == [tmp_path]


def test_windows_path_with_one_backslash_raises_broken_settings(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text(r'{"player_folder": "E:\Music"}')
    with pytest.raises(BrokenSettings, match="settings.json"):
        Settings.load(path)


def test_unknown_setting_is_ignored(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text('{"skin": "game", "volume": 3}')
    assert Settings.load(path).skin == "game"
