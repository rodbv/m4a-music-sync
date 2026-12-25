"""The user can search and choose more songs while the queue and the copy continue."""

import threading

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from window_tools import LINK, SONG, wait, wait_for_search

from m4a_music_sync.drives import EjectFailed
from m4a_music_sync.song import Song
from m4a_music_sync.sync import Result
from m4a_music_sync.window.skins import SKINS
from m4a_music_sync.youtube import DownloadFailed

OTHER = Song("Rush", "Tom Sawyer", "Moving Pictures")
PLAYLIST = "https://www.youtube.com/playlist?list=PL123456789012"


@pytest.fixture
def busy(window):
    """The window with "abc" in download, until `release` is set, and "def" in the queue."""
    window.release, window.links = threading.Event(), []

    def download(link, on_song, **_):
        video_id = link[-3:]
        window.links.append(video_id)
        on_song(video_id, SONG, "downloading", 0.5)
        window.release.wait(5)
        on_song(video_id, SONG, "ready")
        return Result(new=[SONG.name])

    session = window.controller.session
    session.download = download
    session.search = lambda words: [("new", "Tom Sawyer live", OTHER)]
    for video_id in ("old", "abc", "def"):
        window.view.show_result(video_id, video_id, SONG)
    window.controller.add("abc")
    window.controller.add("def")
    yield window
    finish(window)


def states(window):
    return {track.video_id: str(track.state) for track in window.view.tracks}


def finish(window):
    window.release.set()
    for _ in range(10):
        wait(window)
    assert not window.view.running


def test_search_shows_the_results_first_and_keeps_the_queue(busy):
    busy.start("tom sawyer")
    wait_for_search(busy)
    assert list(states(busy)) == ["new", "abc", "def"]
    assert states(busy)["new"] == "found"
    assert states(busy)["def"] == "waiting"
    assert busy.view.running
    assert not busy.view.searching


def test_corner_of_the_player_shows_the_progress_of_the_queue_during_a_search(busy):
    busy.start("tom sawyer")
    wait_for_search(busy)
    assert busy.view.player[1] == "Great Days: baixando 50% · mais 1 na fila"
    finish(busy)
    assert "fila" not in busy.view.player[1]


def test_result_chosen_during_a_download_is_downloaded_after_the_queue(busy):
    busy.start("tom sawyer")
    wait_for_search(busy)
    busy.controller.add("new")
    finish(busy)
    assert busy.links == ["abc", "def", "new"]
    assert not busy.view.running


def test_result_that_is_already_in_the_queue_keeps_its_state(busy):
    busy.controller.session.search = lambda words: [("def", "again", SONG), ("new", "x", OTHER)]
    busy.start("great days")
    wait_for_search(busy)
    assert states(busy)["def"] == "waiting"
    busy.controller.add("def")
    finish(busy)
    assert busy.links == ["abc", "def"]


def test_failed_search_does_not_stop_the_downloads(busy):
    def search(words):
        raise DownloadFailed("no network")

    busy.controller.session.search = search
    busy.start("tom sawyer")
    wait_for_search(busy)
    assert "A busca falhou" in busy.view.notice
    finish(busy)
    assert busy.links == ["abc", "def"]


def test_next_song_of_the_queue_keeps_the_song_that_the_user_selected(busy):
    busy.start("tom sawyer")
    wait_for_search(busy)
    result = busy.view.tracks[0]
    busy.view.select(result)
    finish(busy)
    assert busy.view.selected is result


def test_search_during_a_copy_does_not_change_the_copy(window):
    release, started = threading.Event(), threading.Event()

    def copy(player, report):
        report(SONG.path, 1, 2)
        started.set()
        release.wait(5)

    session = window.controller.session
    session.download = lambda link, **_: Result()
    session.copy = copy
    session.search = lambda words: [("new", "Tom Sawyer live", OTHER)]
    window.start(LINK)
    started.wait(5)
    window.start("tom sawyer")
    wait_for_search(window)
    assert window.view.player[0] == "NÃO DESCONECTE"
    assert [str(track.state) for track in window.view.tracks] == ["found", "copying"]
    release.set()
    wait(window)
    assert window.view.player[0] == "PODE EJETAR"


def test_video_link_during_a_download_waits_in_the_queue(busy):
    busy.start(LINK)
    assert states(busy)["uz9NT98_ulk"] == "waiting"
    assert busy.controller.queue == ["def", "uz9NT98_ulk"]


def test_copy_error_stays_visible_after_a_search(window):
    def copy(player, report):
        raise OSError("No space left on device")

    session = window.controller.session
    session.download = lambda link, **_: Result()
    session.copy = copy
    session.search = lambda words: [("new", "Tom Sawyer live", OTHER)]
    window.start(LINK)
    wait(window)
    window.start("tom sawyer")
    wait_for_search(window)
    assert "No space" in window.view.player[1]
    session.copy = lambda player, report: None
    window.start(LINK)
    wait(window)
    assert not window.view.problem


def test_eject_that_works_removes_the_error_of_the_first_try(window, monkeypatch):
    def fail(player):
        raise EjectFailed

    monkeypatch.setattr("m4a_music_sync.window.workers.eject", fail)
    window.controller.eject()
    wait(window)
    assert "ejetar" in window.view.player[1]
    monkeypatch.setattr("m4a_music_sync.window.workers.eject", lambda player: None)
    window.controller.eject()
    wait(window)
    assert not window.view.problem


def test_block_stays_visible_when_the_copy_works_after_a_failed_copy(window):
    def fail(player, report):
        raise OSError("No space left on device")

    session = window.controller.session
    session.download = lambda link, **_: Result()
    session.copy = fail
    window.start(LINK)
    wait(window)
    session.download = lambda link, **_: Result(blocked=True)
    session.copy = lambda player, report: None
    window.start(LINK)
    wait(window)
    assert "bloqueou" in window.view.problem
    assert "bloqueou" in window.view.notice


def test_full_disk_stops_the_queue(window):
    tried = []

    def download(link, **_):
        tried.append(link[-3:])
        raise OSError("No space left on device")

    window.controller.session.download = download
    for video_id in ("abc", "def", "ghi"):
        window.view.update_song(video_id, SONG, "found")
        window.controller.add(video_id)
    for _ in range(4):
        wait(window)
    assert tried == ["abc"]
    assert states(window) == {"abc": "found", "def": "found", "ghi": "found"}
    assert "No space" in window.view.problem


def test_song_that_failed_stays_in_the_list_and_can_be_tried_again(busy):
    download = busy.controller.session.download

    def fail_first(link, on_song, **events):
        if link.endswith("abc"):
            on_song("abc", SONG, "failed")
            return Result(failed=[SONG.name])
        return download(link, on_song, **events)

    finish(busy)
    busy.release.clear()
    busy.controller.session.download = fail_first
    for video_id in ("abc", "def"):
        busy.view.update_song(video_id, SONG, "found")
        busy.controller.add(video_id)
    busy.controller.worker.wait()
    for _ in range(3):
        QApplication.processEvents()
    busy.start("tom sawyer")
    wait_for_search(busy)
    assert states(busy)["abc"] == "failed"
    busy.controller.session.search = lambda words: [("abc", "again", SONG)]
    busy.start("great days")
    wait_for_search(busy)
    assert states(busy)["abc"] == "found"
    finish(busy)
    assert busy.view.notice == "Novas: 1 · Repetidas: 0 · Falhas: 1"


def test_order_changes_the_results_and_leaves_the_queue_last(busy):
    results = [
        (video_id, video_id, Song("Rush", video_id, "", duration=seconds))
        for video_id, seconds in (("medium", 200), ("long", 300), ("short", 100))
    ]
    busy.controller.session.search = lambda words: results
    busy.start("rush")
    wait_for_search(busy)
    orders = []
    for _ in range(4):
        orders.append([track.video_id for track in busy.view.tracks])
        busy.currentWidget().order.click()
    queue = ["abc", "def"]
    assert orders == [
        ["medium", "long", "short", *queue],
        ["short", "medium", "long", *queue],
        ["long", "medium", "short", *queue],
        ["medium", "long", "short", *queue],
    ]


def test_order_stays_for_the_next_search(busy):
    busy.view.use_next_order()
    long = Song("Rush", "long", "", duration=300)
    short = Song("Rush", "short", "", duration=100)
    busy.controller.session.search = lambda words: [("l", "long", long), ("s", "short", short)]
    busy.start("rush")
    wait_for_search(busy)
    assert [track.video_id for track in busy.view.results] == ["s", "l"]


def test_playlist_link_during_a_download_shows_its_songs(busy):
    busy.controller.session.playlist = lambda link: ([("new", "Tom Sawyer", OTHER)], set())
    busy.start(PLAYLIST)
    wait_for_search(busy)
    assert states(busy)["new"] == "found"
    assert states(busy)["def"] == "waiting"


@pytest.mark.parametrize("skin", SKINS)
def test_window_has_search_and_stop_during_a_download(busy, skin):
    busy.use_skin(skin)
    busy.show()
    skin = busy.currentWidget()
    skin.link.setText("tom sawyer")
    skin.refresh()
    assert skin.go.text().lower() == "buscar"
    assert skin.playlist.text().lower() == "parar"
    QTest.mouseClick(skin.go, Qt.MouseButton.LeftButton)
    wait_for_search(busy)
    assert states(busy)["new"] == "found"
    QTest.mouseClick(skin.playlist, Qt.MouseButton.LeftButton)
    finish(busy)
    skin.refresh()
    assert busy.links == ["abc"]
    assert skin.playlist.text().lower() == "baixar playlist"
