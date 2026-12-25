"""Save the pictures of docs/images, with invented songs and without the network."""

import os
import tempfile
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication

from m4a_music_sync.settings import Settings
from m4a_music_sync.song import Song
from m4a_music_sync.states import SearchIn
from m4a_music_sync.window.app import Window, load_fonts
from m4a_music_sync.window.skins import SKINS

IMAGES = Path(__file__).parent.parent / "docs" / "images"
SONGS = [
    ("Neon Dragons", "Midnight Circuit", 214, "on_player"),
    ("Neon Dragons", "Paper Tigers", 187, "ready"),
    ("Iron Lanterns", "Thunder Kitchen", 263, "repeated"),
    ("Pixel Samurai", "Final Stage", 156, "downloading"),
    ("Iron Lanterns", "The Last Tram", 301, "waiting"),
    ("Velvet Robots", "Orbit", 242, "found"),
    ("Velvet Robots", "Orbit (Live)", 275, "found"),
    ("Pixel Samurai", "Boss Theme", 198, "found"),
]


def fill(view):
    for number, (artist, title, duration, state) in enumerate(SONGS):
        song = Song(artist, title, artist, duration, track=number + 1)
        view.update_song(str(number), song, state, 0.6)
    for track in view.tracks:
        track.cover_url = ""
    view.running = True
    view.update_stage("search", 1)
    view.update_stage("download", 0.65)
    view.update_stage("process", 0.5)


def fill_player(window, folder):
    """The tab with the songs of the player."""
    files = [folder / f"{artist}/Album/{artist} - {title}.m4a" for artist, title, *_ in SONGS]
    view = window.view
    view.start_search()
    view.player_connected = view.player_chosen = True
    view.playlists = {"Arcade": []}
    view.show_player_songs(folder, files)
    durations = {title: duration for _, title, duration, _ in SONGS}
    for track in view.player_songs:
        track.duration = durations[track.title]
        window.covers.from_files[track.file] = None
    view.free_space = "12,4 GB livres (39%)"
    window.switch_search(SearchIn.PLAYER)
    view.select(view.shown[2])


def main():
    app = QApplication([])
    load_fonts()
    IMAGES.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        window = Window(Settings(folder, folder), folder)
        window.resize(1080, 760)
        window.show()
        fill(window.view)
        for key in SKINS:
            window.use_skin(key)
            app.processEvents()
            window.grab().save(str(IMAGES / f"{key}.png"))
        window.view.running = False
        window.controller.watch.stop()
        fill_player(window, Path(folder))
        window.use_skin("cyberpunk")
        app.processEvents()
        window.grab().save(str(IMAGES / "player.png"))
        window.close()


if __name__ == "__main__":
    main()
