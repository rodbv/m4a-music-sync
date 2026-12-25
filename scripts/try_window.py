"""Open the window with test folders, far from the real songs and the real player."""

import sys
from pathlib import Path

from m4a_music_sync.settings import Settings, settings_file
from m4a_music_sync.window.app import main

TEST_DATA = Path(__file__).resolve().parent.parent / "test-data"


def prepare(folder):
    """Without these settings, the first dialog would suggest a connected player."""
    music, player = folder / "pc", folder / "player"
    for path in (music, player):
        path.mkdir(parents=True, exist_ok=True)
    path = settings_file(folder / "settings")
    # New settings each time, because the last test can have chosen real folders.
    Settings(music_folder=str(music), player_folder=str(player)).save(path)
    return path.parent


if __name__ == "__main__":
    sys.argv[1:] = ["--settings-folder", str(prepare(TEST_DATA))]
    main()
