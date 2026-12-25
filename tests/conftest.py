"""Fixtures of the window tests. They use no network and no sound card."""

import os

# The platform of Qt must be chosen before its import.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication
from window_tools import SONG, wait

from m4a_music_sync.settings import Settings
from m4a_music_sync.window.app import Window, load_fonts


@pytest.fixture(scope="session")
def app():
    app = QApplication.instance() or QApplication([])
    load_fonts()
    return app


@pytest.fixture
def window(app, tmp_path):
    (tmp_path / "player").mkdir()
    settings = Settings(str(tmp_path / "pc"), str(tmp_path / "player"))
    window = Window(settings, tmp_path)
    window.view.update_song = without_cover(window.view.update_song, window.view)
    yield window
    # A copy at work would open a warning, which stops the tests.
    for _ in range(3):
        wait(window)
    window.close()


def without_cover(update_song, view):
    """The tests must not load pictures from the network."""

    def update(*change):
        update_song(*change)
        for track in view.tracks:
            track.cover_url = ""

    return update


class FakeMedia:
    """The part of QMediaPlayer that Sound uses. CI has no sound card."""

    def __init__(self):
        self.calls = []

    def setSource(self, source):  # noqa: N802
        if not source.isEmpty():
            self.calls.append(source.fileName())

    def setPosition(self, milliseconds):  # noqa: N802
        self.calls.append(milliseconds)

    def duration(self):
        return 200_000

    def play(self):
        self.calls.append("play")

    def pause(self):
        self.calls.append("pause")

    def stop(self):
        pass


@pytest.fixture
def media(window):
    window.sound.media.stop()
    window.sound.media = FakeMedia()
    window.controller.session.sound_address = lambda video_id: f"https://sound.example/{video_id}"
    for video_id in ("abc", "def"):
        window.view.show_result(video_id, video_id, SONG)
    return window.sound.media
