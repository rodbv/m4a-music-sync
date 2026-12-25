import pytest

from m4a_music_sync.settings import BrokenSettings, Settings
from m4a_music_sync.single import lock


def test_old_music_folder_is_still_owned_after_a_change(tmp_path):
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


@pytest.mark.parametrize(
    "content", ["[]", '{"player_folder": 5}', '{"existing_folders": "/home/x"}']
)
def test_setting_with_the_wrong_type_raises_broken_settings(tmp_path, content):
    path = tmp_path / "settings.json"
    path.write_text(content)
    with pytest.raises(BrokenSettings, match="tem um erro"):
        Settings.load(path)


def test_first_choice_of_a_folder_does_not_add_the_default_one(tmp_path):
    settings = Settings()
    settings.use_music_folder(tmp_path)
    assert settings.existing_folders == []


def test_second_program_with_the_same_settings_gets_no_lock(tmp_path):
    first = lock(tmp_path)
    assert lock(tmp_path) is None
    first.unlock()
    assert lock(tmp_path)


def test_unknown_player_label_survives_save_and_load(tmp_path):
    path = tmp_path / "settings.json"
    Settings().save(path)
    assert Settings.load(path).player_label is None


def test_unknown_setting_is_ignored(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text('{"skin": "game", "volume": 3}')
    assert Settings.load(path).skin == "game"


def test_unknown_place_of_the_search_becomes_the_default(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text('{"search_in": "moon", "playlist": "old", "skin": "streaming"}')
    assert Settings.load(path).search_in == "songs"
