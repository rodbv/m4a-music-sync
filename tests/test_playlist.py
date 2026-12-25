"""A search can find playlists and albums. The user opens one and chooses what to download."""

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from window_tools import SONG, wait, wait_for_search

from m4a_music_sync import session as session_module
from m4a_music_sync.settings import Settings
from m4a_music_sync.sync import Result
from m4a_music_sync.window.skins import SKINS
from m4a_music_sync.youtube import DownloadFailed, Playlist

FOUND = [
    Playlist("PL1", "JoJo openings", "Playlist · Kid"),
    Playlist("OL2", "Alpha", "Álbum · C418"),
]


@pytest.fixture
def found(window):
    """The window after a search of playlists. The history already has "old"."""
    window.asked = []

    def download(video_id, on_song, **_):
        window.asked.append(video_id)
        on_song(video_id, SONG, "ready")
        return Result(new=[SONG.name])

    session = window.controller.session
    session.download = download
    session.playlists = lambda words: FOUND
    session.playlist = lambda playlist_id: (
        [(name, name, SONG) for name in ("old", "abc", "def")],
        {"old"},
    )
    window.controller.switch_search("playlists")
    window.search("jojo")
    wait_for_search(window)
    return window


@pytest.fixture
def opened(found):
    found.controller.open_playlist("PL1")
    wait_for_search(found)
    return found


def states(window):
    return {track.video_id: str(track.state) for track in window.view.tracks}


@pytest.mark.parametrize("skin", SKINS)
def test_click_on_a_playlist_shows_its_songs_and_the_way_back(found, skin):
    found.use_skin(skin)
    found.show()
    skin = found.currentWidget()
    skin.refresh()
    assert skin.places["playlists"].text().lower() == "playlists"
    assert not skin.all.isVisible()
    place = skin.songs.area(0).topLeft().toPoint() + QPoint(30, 30)
    QTest.mouseClick(skin.songs, Qt.MouseButton.LeftButton, pos=place)
    wait_for_search(found)
    assert states(found) == {"abc": "found", "def": "found", "old": "repeated"}
    skin.refresh()
    assert skin.places["playlists"].text().lower() == "‹ voltar"
    skin.places["playlists"].click()
    skin.refresh()
    assert states(found) == {"PL1": "playlist", "OL2": "playlist"}
    assert skin.places["playlists"].text().lower() == "playlists"


def test_open_playlist_downloads_nothing_before_the_choice(opened):
    assert "2 músicas novas" in opened.view.notice
    assert not opened.asked


@pytest.mark.parametrize("skin", SKINS)
def test_download_all_downloads_only_the_new_songs(opened, skin):
    opened.use_skin(skin)
    opened.show()
    opened.currentWidget().refresh()
    assert opened.currentWidget().all.isVisible()
    opened.currentWidget().all.click()
    for _ in range(3):
        wait(opened)
    assert opened.asked == ["abc", "def"]


def test_way_back_keeps_the_songs_of_the_queue(opened):
    opened.view.running = True
    opened.view.update_song("abc", None, "waiting")
    opened.controller.switch_search("playlists")
    opened.view.running = False
    assert states(opened) == {"PL1": "playlist", "OL2": "playlist", "abc": "waiting"}


def test_new_search_in_an_open_playlist_finds_playlists(opened):
    opened.search("rush")
    wait_for_search(opened)
    assert list(states(opened)) == ["PL1", "OL2"]
    assert not opened.view.is_playlist


def test_playlist_that_does_not_open_leaves_the_others_in_the_list(found):
    def fail(playlist_id):
        raise DownloadFailed("private")

    found.controller.session.playlist = fail
    found.controller.open_playlist("PL1")
    wait_for_search(found)
    assert "Não consegui abrir" in found.view.notice
    assert list(states(found)) == ["PL1", "OL2"]


def test_play_on_a_playlist_plays_nothing(found):
    found.sound.use("play", 0)
    assert found.view.sound == "stopped"


def test_place_of_the_search_is_saved(window):
    window.controller.switch_search("playlists")
    assert Settings.load(window.settings_path).search_in == "playlists"


def test_other_place_leaves_the_open_playlist_and_repeats_the_search(opened):
    opened.controller.session.search = lambda words: [("new", words, SONG)]
    opened.controller.switch_search("songs")
    wait_for_search(opened)
    assert states(opened) == {"new": "found"}
    assert not opened.view.is_playlist


def test_playlist_knows_the_songs_of_the_history_the_pc_and_the_player(
    window, tmp_path, monkeypatch
):
    videos = [
        {"id": name, "title": f"Rush - {name}", "duration": 250}
        for name in ("Limelight", "Subdivisions", "YYZ", "Xanadu")
    ]
    monkeypatch.setattr(session_module.YouTube, "playlist", lambda self, playlist_id: videos)
    window.controller.session.history.add("Limelight", "Rush - Limelight")
    for place, title in (("pc", "Subdivisions"), ("player", "YYZ")):
        file = tmp_path / place / "Rush" / "Album" / f"Rush - {title}.m4a"
        file.parent.mkdir(parents=True)
        file.write_text("audio")
    _, known = window.controller.session.playlist("PL1")
    assert known == {"Limelight", "Subdivisions", "YYZ"}


def test_deleted_video_of_a_playlist_is_left_out(window, monkeypatch):
    videos = [
        {"id": "gone", "title": "[Deleted video]", "duration": None},
        {"id": "song", "title": "Great Days", "duration": 250},
    ]
    monkeypatch.setattr(session_module.YouTube, "playlist", lambda self, playlist_id: videos)
    songs, _ = window.controller.session.playlist("PL1")
    assert [video_id for video_id, *_ in songs] == ["song"]
