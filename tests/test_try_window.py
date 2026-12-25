import runpy
from pathlib import Path

from m4a_music_sync.settings import Settings, settings_file

SCRIPT = Path(__file__).parent.parent / "scripts" / "try_window.py"


def test_test_window_never_uses_the_real_folders(tmp_path):
    last_test = Settings(music_folder="/real", existing_folders=["/real"])
    last_test.save(settings_file(tmp_path / "settings"))
    folder = runpy.run_path(str(SCRIPT))["prepare"](tmp_path)
    settings = Settings.load(settings_file(folder))
    assert settings.owned_paths == [tmp_path / "pc"]
    assert Path(settings.player_folder) == tmp_path / "player"
