"""The looks of the window. All of them show the same view model."""

from m4a_music_sync.window.skins.cyberpunk import Cyberpunk
from m4a_music_sync.window.skins.game import Game
from m4a_music_sync.window.skins.manga import Manga
from m4a_music_sync.window.skins.streaming import Streaming

# The keys are saved in the settings.
SKINS = {"cyberpunk": Cyberpunk, "manga": Manga, "game": Game, "streaming": Streaming}
