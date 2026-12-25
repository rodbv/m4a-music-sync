"""Settings in a JSON file that the user can edit."""

import json
import os
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

DEFAULT_MUSIC_FOLDER = "~/Music"


def settings_folder():
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / "m4a-music-sync"


@dataclass
class Settings:
    # Empty until the user chooses. DEFAULT_MUSIC_FOLDER applies meanwhile.
    music_folder: str = ""
    player_folder: str = ""
    # Label of the player's drive. Windows can change the drive letter.
    player_label: str = ""
    playlist: str = ""
    # More folders with songs that must not be downloaded again.
    existing_folders: list[str] = field(default_factory=list)
    # Browser whose YouTube login yt-dlp uses, for example "firefox".
    browser: str = ""
    # Look of the window.
    skin: str = "cyberpunk"

    @property
    def music_path(self):
        return Path(self.music_folder or DEFAULT_MUSIC_FOLDER).expanduser()

    @property
    def owned_paths(self):
        return [self.music_path, *(Path(folder).expanduser() for folder in self.existing_folders)]

    @classmethod
    def load(cls, path):
        return cls(**json.loads(path.read_text("utf-8"))) if path.exists() else cls()

    def save(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(asdict(self), ensure_ascii=False, indent=2) + "\n", "utf-8")
