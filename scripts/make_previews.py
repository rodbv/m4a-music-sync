"""Save a picture of each skin in docs/images, with invented songs and without the network."""

import os
import tempfile
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication

from m4a_music_sync.settings import Settings
from m4a_music_sync.song import Song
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
    view.update_stage("search", 1, 1)
    view.update_stage("download", 2.6, 4)
    view.update_stage("process", 2, 4)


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
        window.close()


if __name__ == "__main__":
    main()
