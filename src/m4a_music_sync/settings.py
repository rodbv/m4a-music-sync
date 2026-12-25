"""Settings in a JSON file that the user can edit."""

import json
import os
import sys
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

from m4a_music_sync.states import SearchIn
from m4a_music_sync.storage import write_json

DEFAULT_MUSIC_FOLDER = "~/Music"


def settings_folder():
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / "m4a-music-sync"


def settings_file(folder):
    return Path(folder) / "settings.json"


class BrokenSettings(Exception):
    pass


@dataclass
class Settings:
    # Empty until the user chooses. DEFAULT_MUSIC_FOLDER applies meanwhile.
    music_folder: str = ""
    player_folder: str = ""
    # Label of the player's drive, empty for a drive without one, None if unknown.
    player_label: str | None = None
    # More folders with songs that must not be downloaded again.
    existing_folders: list[str] = field(default_factory=list)
    # Browser whose YouTube login yt-dlp uses, for example "firefox".
    browser: str = ""
    skin: str = "cyberpunk"
    search_in: str = SearchIn.SONGS

    @property
    def music_path(self):
        return Path(self.music_folder or DEFAULT_MUSIC_FOLDER).expanduser()

    @property
    def owned_paths(self):
        return [self.music_path, *(Path(folder).expanduser() for folder in self.existing_folders)]

    def use_music_folder(self, folder):
        """The songs of the old folder are still owned, and some can be waiting for the player."""
        old = self.music_path if self.music_folder else None
        self.music_folder = str(folder)
        if old and old not in self.owned_paths:
            self.existing_folders.append(str(old))

    @classmethod
    def load(cls, path):
        if not path.exists():
            return cls()
        try:
            data = json.loads(path.read_text("utf-8"))
        except ValueError as error:
            raise BrokenSettings(f"O arquivo {path} tem um erro: {error}") from error
        if not isinstance(data, dict):
            raise BrokenSettings(f"O arquivo {path} tem um erro: falta {{ }}")
        known = {f.name: data[f.name] for f in fields(cls) if f.name in data}
        for name, value in known.items():
            if name == "player_label" and value is None:
                continue
            texts = value if name == "existing_folders" else [value]
            if not isinstance(texts, list) or not all(isinstance(text, str) for text in texts):
                raise BrokenSettings(f"O arquivo {path} tem um erro em {name}")
        if known.get("search_in") not in list(SearchIn):
            known.pop("search_in", None)
        return cls(**known)

    def save(self, path):
        write_json(path, asdict(self))
