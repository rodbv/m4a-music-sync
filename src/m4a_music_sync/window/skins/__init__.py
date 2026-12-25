"""The looks of the window. All of them show the same view model."""

from m4a_music_sync.window.skins.armor import Armor
from m4a_music_sync.window.skins.cyberpunk import Cyberpunk
from m4a_music_sync.window.skins.game import Game
from m4a_music_sync.window.skins.garden import Garden
from m4a_music_sync.window.skins.manga import Manga
from m4a_music_sync.window.skins.metal import Metal
from m4a_music_sync.window.skins.night import Night

# The keys are saved in the settings.
SKINS = {
    "cyberpunk": Cyberpunk,
    "manga": Manga,
    "game": Game,
    "night": Night,
    "metal": Metal,
    "garden": Garden,
    "armor": Armor,
}
