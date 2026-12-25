"""A link to a playlist shows the songs, and the user chooses what to download."""

import pytest
from window_tools import SONG, wait, wait_for_search

from m4a_music_sync import session as session_module
from m4a_music_sync.sync import Result
from m4a_music_sync.window.skins import SKINS
from m4a_music_sync.youtube import DownloadFailed

PLAYLIST = "https://www.youtube.com/playlist?list=PL123456789012"


@pytest.fixture
def opened(window):
    """The window with three songs of a playlist. The history already has "old"."""
    window.links = []

    def download(link, on_song, **_):
        window.links.append(link)
        on_song(link[-3:], SONG, "ready")
        return Result(new=[SONG.name])

    session = window.controller.session
    session.download = download
    session.playlist = lambda link: (
        [(name, name, SONG) for name in ("old", "abc", "def")],
        {"old"},
    )
    window.start(PLAYLIST)
    wait_for_search(window)
    return window


def states(window):
    return {track.video_id: str(track.state) for track in window.view.tracks}


def test_playlist_link_downloads_nothing_before_the_choice(opened):
    assert states(opened) == {"abc": "found", "def": "found", "old": "repeated"}
    assert "2 músicas novas" in opened.view.notice
    assert not opened.links


@pytest.mark.parametrize("skin", SKINS)
def test_download_all_downloads_only_the_new_songs(opened, skin):
    opened.use_skin(skin)
    opened.show()
    opened.currentWidget().refresh()
    assert opened.currentWidget().all.isVisible()
    opened.currentWidget().all.click()
    for _ in range(3):
        wait(opened)
    assert [link[-3:] for link in opened.links] == ["abc", "def"]


def test_search_after_a_playlist_has_no_download_all(opened):
    opened.controller.session.search = lambda words: [(name, name, SONG) for name in ("a", "b")]
    opened.start("great days")
    wait_for_search(opened)
    opened.show()
    opened.currentWidget().refresh()
    assert opened.currentWidget().order.isVisible()
    assert not opened.currentWidget().all.isVisible()


def test_private_playlist_shows_a_message(window):
    def playlist(link):
        raise DownloadFailed("private")

    window.controller.session.playlist = playlist
    window.start(PLAYLIST)
    wait_for_search(window)
    assert "Não consegui abrir" in window.view.notice


def test_saved_playlist_downloads_everything_at_once(opened):
    opened.settings.playlist = PLAYLIST
    opened.start_playlist()
    wait(opened)
    assert opened.links == [PLAYLIST]


def test_button_opens_a_playlist_link(window):
    window.currentWidget().link.setText(PLAYLIST)
    window.currentWidget().refresh()
    assert window.currentWidget().go.text().lower() == "abrir"


def test_playlist_knows_the_songs_of_the_history_the_pc_and_the_player(
    window, tmp_path, monkeypatch
):
    videos = [
        {"id": name, "title": f"Rush - {name}", "duration": 250}
        for name in ("Limelight", "Subdivisions", "YYZ", "Xanadu")
    ]
    monkeypatch.setattr(session_module.YouTube, "videos", lambda self, url: videos)
    window.controller.session.history.add("Limelight", "Rush - Limelight")
    for place, title in (("pc", "Subdivisions"), ("player", "YYZ")):
        file = tmp_path / place / "Rush" / "Album" / f"Rush - {title}.m4a"
        file.parent.mkdir(parents=True)
        file.write_text("audio")
    _, known = window.controller.session.playlist(PLAYLIST)
    assert known == {"Limelight", "Subdivisions", "YYZ"}


def test_deleted_video_of_a_playlist_is_left_out(window, monkeypatch):
    videos = [
        {"id": "gone", "title": "[Deleted video]", "duration": None},
        {"id": "song", "title": "Great Days", "duration": 250},
    ]
    monkeypatch.setattr(session_module.YouTube, "videos", lambda self, url: videos)
    songs, _ = window.controller.session.playlist(PLAYLIST)
    assert [video_id for video_id, *_ in songs] == ["song"]
