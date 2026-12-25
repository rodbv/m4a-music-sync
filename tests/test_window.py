import threading
import time
from collections import namedtuple

import pytest
from PySide6.QtWidgets import QApplication, QMessageBox
from window_tools import LINK, SONG, fake_download, run, wait

from m4a_music_sync.drives import EjectFailed
from m4a_music_sync.library import count_songs
from m4a_music_sync.sync import Result
from m4a_music_sync.window.view_model import ViewModel
from m4a_music_sync.youtube import DownloadFailed

Usage = namedtuple("Usage", "total used free")


def test_download_is_copied_and_the_player_can_be_ejected(window, tmp_path):
    fake_download(window, tmp_path)
    run(window)
    assert (tmp_path / "player" / SONG.path).read_text() == "audio"
    assert [track.state for track in window.view.tracks] == ["on_player"]
    assert window.view.player[:2] == ("PODE EJETAR", "1 música copiada")


def test_copy_after_the_connection_says_how_many_songs(window, tmp_path):
    controller, view = window.controller, window.view
    (tmp_path / "player").rename(tmp_path / "away")
    controller.look_for_player()
    for name in ("One", "Two", "Three"):
        path = tmp_path / "pc" / f"{name}.m4a"
        path.parent.mkdir(exist_ok=True)
        path.write_text("audio")
        controller.session.to_copy.add(path.name)
    controller.look_for_player()
    assert view.player[1] == "3 para copiar"
    details = []
    show = view.update_copy
    view.update_copy = lambda *progress: (show(*progress), details.append(view.player[:2]))
    (tmp_path / "away").rename(tmp_path / "player")
    controller.look_for_player()
    wait(window)
    assert details[0] == ("NÃO DESCONECTE", "Copiando 3 músicas para o player")
    assert view.player[:2] == ("PODE EJETAR", "3 músicas copiadas")


def test_failed_copy_does_not_allow_to_eject(window, tmp_path, monkeypatch):
    def full(_):
        raise OSError("No space left on device")

    monkeypatch.setattr("os.fsync", full)
    fake_download(window, tmp_path)
    run(window)
    assert window.view.player[0] == "PLAYER CONECTADO"
    assert "No space" in window.view.notice
    assert [track.state for track in window.view.tracks] == ["ready"]


def test_waiting_songs_are_copied_when_the_player_is_connected(window, tmp_path):
    (tmp_path / "player").rename(tmp_path / "away")
    window.controller.look_for_player()
    fake_download(window, tmp_path)
    run(window)
    assert window.view.player[:1] == ("CONECTE O PLAYER",)
    (tmp_path / "away").rename(tmp_path / "player")
    window.controller.look_for_player()
    assert window.view.running
    window.controller.worker.wait()
    QApplication.processEvents()
    assert (tmp_path / "player" / SONG.path).exists()


def test_download_failed_for_the_link_shows_a_message(window):
    def download(*_, **__):
        raise DownloadFailed("private")

    window.controller.session.download = download
    run(window)
    assert "Não consegui abrir" in window.view.notice


def test_copy_does_not_change_a_result_with_the_same_file(window):
    window.view.show_result("abc", "live version", SONG)
    window.view.update_song("def", SONG, "ready")
    window.view.update_copy(SONG.path, 1, 2)
    assert [track.state for track in window.view.tracks] == ["found", "copying"]


def test_songs_clicked_during_a_download_wait_in_a_queue(window):
    links = []

    def download(link, on_song, **_):
        links.append(link[-3:])
        on_song(link[-3:], None, "failed")
        return Result(failed=["x"])

    window.controller.session.download = download
    for video_id in ("abc", "def", "ghi"):
        window.view.update_song(video_id, SONG, "found")
        window.controller.add(video_id)
    assert [track.state for track in window.view.tracks][1:] == ["waiting", "waiting"]
    for _ in range(3):
        wait(window)
    assert links == ["abc", "def", "ghi"]
    assert not window.view.running


def test_stop_returns_the_queue_to_the_results(window):
    window.view.update_song("def", SONG, "found")
    window.controller.session.download = lambda link, cancelled, **_: (
        window.controller.worker.cancel.wait(5) and Result()
    )
    window.controller.add("abc")
    window.controller.add("def")
    window.controller.cancel()
    wait(window)
    assert [track.state for track in window.view.tracks] == ["found", "found"]
    assert not window.view.running


def test_search_without_results_says_so(window):
    window.controller.session.search = lambda words: []
    window.start("zzzz")
    wait(window)
    assert window.view.notice == "Não achei essa música. Tente no YouTube"


def test_download_failed_in_a_search_shows_a_message(window):
    def search(words):
        raise DownloadFailed("no network")

    window.controller.session.search = search
    window.start("great days")
    wait(window)
    assert "A busca falhou" in window.view.notice
    assert not window.view.running


def test_link_to_another_site_starts_nothing(window):
    window.start("https://open.spotify.com/track/1")
    assert not window.view.running
    assert "não é do YouTube" in window.view.notice


def test_songs_waiting_from_another_day_appear_in_the_list_during_the_copy():
    view = ViewModel()
    view.update_copy(SONG.path, 1, 2)
    assert (view.tracks[0].title, view.tracks[0].state) == ("Great Days", "copying")


def test_result_already_in_the_history_becomes_repeated(window):
    window.controller.session.history.add("abc", "Coda - Great Days")
    window.view.update_song("abc", SONG, "found")
    window.controller.add("abc")
    wait(window)
    assert [track.state for track in window.view.tracks] == ["repeated"]


def test_youtube_block_returns_the_songs_to_the_results(window):
    def download(link, on_song, **_):
        on_song("abc", SONG, "downloading", 0.5)
        return Result(blocked=True)

    window.controller.session.download = download
    for video_id in ("abc", "def"):
        window.view.update_song(video_id, SONG, "found")
        window.controller.add(video_id)
    wait(window)
    assert [track.state for track in window.view.tracks] == ["found", "found"]
    assert not window.view.running


def test_player_connected_during_a_download_is_shown(window, tmp_path):
    (tmp_path / "player").rename(tmp_path / "away")
    window.controller.look_for_player()
    window.view.running = True
    (tmp_path / "away").rename(tmp_path / "player")
    window.controller.look_for_player()
    window.view.running = False
    assert window.view.connection == ("CONECTADO", "ok")


def test_close_during_a_download_leaves_the_copy_for_later(window, tmp_path):
    release = threading.Event()

    def download(link, cancelled, **_):
        release.wait(5)
        file = tmp_path / "pc" / SONG.path
        file.parent.mkdir(parents=True)
        file.write_text("audio")
        window.controller.session.to_copy.add(SONG.path)
        return Result(new=[SONG.name])

    window.controller.session.download = download
    window.start(LINK)
    threading.Timer(0.2, release.set).start()
    assert window.close()
    for _ in range(3):
        QApplication.processEvents()
    window.controller.look_for_player()
    assert not window.view.running
    assert not (tmp_path / "player" / SONG.path).exists()
    assert window.controller.session.to_copy.items == [SONG.path]


def test_close_during_a_copy_is_refused(window, monkeypatch):
    release, started = threading.Event(), threading.Event()

    def copy(player, report):
        started.set()
        release.wait(5)

    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: warnings.append(args[-1]))
    window.controller.session.download = lambda link, **_: Result()
    window.controller.session.copy = copy
    window.start(LINK)
    started.wait(5)
    assert not window.close()
    release.set()
    wait(window)
    assert warnings


def test_song_saved_before_an_error_is_copied_to_a_player_that_had_a_copy(window, tmp_path):
    fake_download(window, tmp_path)
    run(window)
    other = "Batta/Chase/01 - Chase.m4a"

    def download(link, **_):
        file = tmp_path / "pc" / other
        file.parent.mkdir(parents=True)
        file.write_text("audio")
        window.controller.session.to_copy.add(other)
        raise OSError("disk problem")

    window.controller.session.download = download
    window.start(LINK)
    for _ in range(2):
        wait(window)
    assert (tmp_path / "player" / other).exists()
    assert "disk problem" in window.view.notice


def test_copy_error_disappears_when_the_next_copy_succeeds(window, tmp_path, monkeypatch):
    def full(_):
        raise OSError("No space left on device")

    fake_download(window, tmp_path)
    with monkeypatch.context() as broken:
        broken.setattr("os.fsync", full)
        run(window)
    assert "No space" in window.view.notice
    (tmp_path / "player").rename(tmp_path / "away")
    window.controller.look_for_player()
    (tmp_path / "away").rename(tmp_path / "player")
    window.controller.look_for_player()
    wait(window)
    assert window.view.player[0] == "PODE EJETAR"
    assert window.view.notice == ""


def test_eject_failed_shows_a_message_and_the_player_stays_connected(window, monkeypatch):
    def eject(player):
        raise EjectFailed("busy")

    monkeypatch.setattr("m4a_music_sync.window.workers.eject", eject)
    window.controller.eject()
    wait(window)
    assert "Não consegui ejetar" in window.view.notice
    assert window.view.can_eject


def test_free_space_changes_after_a_copy_and_disappears_without_the_player(
    window, tmp_path, monkeypatch
):
    drive = [32_000_000_000, 0, 16_000_000_000]
    monkeypatch.setattr("shutil.disk_usage", lambda folder: Usage(*drive))
    window.controller.look_for_player()
    assert window.view.free_space == "16,0 GB livres (50%)"
    drive[2] = 8_000_000_000
    fake_download(window, tmp_path)
    run(window)
    assert window.view.free_space == "8,0 GB livres (25%)"
    (tmp_path / "player").rename(tmp_path / "away")
    window.controller.look_for_player()
    assert window.view.free_space == ""


def test_song_count_includes_other_formats_and_grows_after_a_copy(window, tmp_path):
    folder = tmp_path / "player" / "Rush"
    folder.mkdir()
    for name in ("Limelight.mp3", "YYZ.M4A", "._YYZ.m4a", "cover.jpg"):
        (folder / name).write_text("x")
    window.controller.count_songs()
    for _ in range(3):
        wait(window)
    assert window.view.storage[0] == "2 músicas"
    fake_download(window, tmp_path)
    run(window)
    for _ in range(3):
        wait(window)
    assert window.view.storage[0] == "3 músicas"
    (tmp_path / "player").rename(tmp_path / "away")
    window.controller.look_for_player()
    assert window.view.storage == []


@pytest.fixture
def slow_count(monkeypatch):
    """A count that reads the files at its start and then needs time, as on a USB drive."""

    def count(folder, cancelled):
        songs = count_songs(folder)
        for _ in range(50):
            if cancelled():
                return None
            time.sleep(0.01)
        return songs

    monkeypatch.setattr("m4a_music_sync.window.workers.count_songs", count)


def test_copy_during_a_count_starts_a_new_count(window, tmp_path, slow_count):
    window.controller.count_songs()
    fake_download(window, tmp_path)
    run(window)
    for _ in range(3):
        wait(window)
    assert window.view.storage[0] == "1 música"


def test_eject_cancels_a_count_and_a_failed_eject_counts_again(window, monkeypatch, slow_count):
    def fail(player):
        raise EjectFailed

    monkeypatch.setattr("m4a_music_sync.window.workers.eject", fail)
    window.controller.count_songs()
    window.view.song_count = None
    started = time.monotonic()
    window.controller.eject()
    assert time.monotonic() - started < 0.2
    for _ in range(4):
        wait(window)
    assert window.view.storage[0] == "0 músicas"


def test_other_player_chosen_in_the_options_gets_its_own_count(window, tmp_path):
    wait(window)
    other = tmp_path / "other"
    (other / "Rush").mkdir(parents=True)
    (other / "Rush" / "YYZ.mp3").write_text("x")
    window.settings.player_folder, window.settings.player_label = str(other), None
    window.controller.look_for_player()
    wait(window)
    assert window.view.storage[0] == "1 música"


def test_failure_of_youtube_music_is_said_with_the_results(window):
    session = window.controller.session

    def search(words):
        session.music_failed = True
        return [("abc", "Great Days", SONG)]

    session.search = search
    window.start("great days")
    wait(window)
    assert "O YT Music falhou" in window.view.notice
