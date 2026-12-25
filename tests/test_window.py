import os
import threading
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QEventLoop, QPoint, QPointF, Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox

from m4a_music_sync.settings import Settings
from m4a_music_sync.song import Song
from m4a_music_sync.sync import Result
from m4a_music_sync.window.app import Window, load_fonts
from m4a_music_sync.window.drives import Drive, is_removable
from m4a_music_sync.window.eject import EjectFailed
from m4a_music_sync.window.options import Options
from m4a_music_sync.window.skins import SKINS, m2
from m4a_music_sync.window.view_model import ViewModel
from m4a_music_sync.youtube import DownloadFailed

SONG = Song("Coda", "Great Days", "Great Days", track=1)
LINK = "https://youtu.be/uz9NT98_ulk"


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
    window.close()


def without_cover(update_song, view):
    """The tests must not load pictures from the network."""

    def update(*change):
        update_song(*change)
        for track in view.tracks:
            track.cover_url = ""

    return update


def fake_download(window, tmp_path, states=("waiting", "downloading", "ready")):
    def download(link, report, on_song, cancelled):
        for state in states:
            on_song("abc", SONG, state)
        file = tmp_path / "pc" / SONG.path
        file.parent.mkdir(parents=True)
        file.write_text("audio")
        window.controller.session.to_copy.add(SONG.path)
        return Result(new=[SONG.name])

    window.controller.session.download = download


def run(window, link=LINK):
    window.start(link)
    loop = QEventLoop()
    window.controller.worker.finished.connect(lambda: QTimer.singleShot(0, loop.quit))
    QTimer.singleShot(5000, loop.quit)
    loop.exec()
    assert not window.view.running


def test_download_is_copied_and_the_player_can_be_ejected(window, tmp_path):
    fake_download(window, tmp_path)
    run(window)
    assert (tmp_path / "player" / SONG.path).read_text() == "audio"
    assert [track.state for track in window.view.tracks] == ["on_player"]
    assert window.view.player[0] == "PODE EJETAR"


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


def wait(window):
    window.controller.worker.wait()
    for _ in range(3):
        QApplication.processEvents()


@pytest.mark.parametrize("skin", SKINS)
def test_click_on_a_result_only_selects_it_and_its_button_downloads_it(window, tmp_path, skin):
    window.use_skin(skin)
    other = Song("Someone", "Great Days (Cover)", "Great Days (Cover)")
    session = window.controller.session
    session.search = lambda words: [("abc", "GREAT DAYS", SONG), ("def", "cover", other)]
    fake_download(window, tmp_path)
    download, links = session.download, []
    session.download = lambda link, **events: links.append(link) or download(link, **events)
    window.start("great dais")
    wait(window)
    assert [track.state for track in window.view.tracks] == ["found", "found"]
    assert not links

    window.show()
    skin = window.currentWidget()
    skin.refresh()
    area = skin.songs.area(0)
    cover = area.topLeft().toPoint() + QPoint(30, 30)
    QTest.mouseClick(skin.songs, Qt.MouseButton.LeftButton, pos=cover)
    assert window.view.selected is window.view.tracks[0]
    assert not links

    button = skin.download_button(area).center().toPoint()
    QTest.mouseClick(skin.songs, Qt.MouseButton.LeftButton, pos=button)
    wait(window)
    assert links == ["https://www.youtube.com/watch?v=abc"]
    assert [track.state for track in window.view.tracks] == ["on_player", "found"]


def test_result_shows_the_file_as_the_download_names_it(window):
    window.view.show_result("abc", "Coda - GREAT DAYS (Official Video) [4K]", SONG)
    track = window.view.hero
    assert track.title == "Coda - GREAT DAYS (Official Video) [4K]"
    assert m2.file_name(track) == "Coda - Great Days.m4a"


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
    window.controller.start(LINK, keep_songs=True)
    window.controller.add("def")
    window.controller.cancel()
    wait(window)
    assert [track.state for track in window.view.tracks] == ["found"]
    assert not window.view.running


@pytest.mark.parametrize(
    ("text", "label"), [("", "BUSCAR"), ("great days", "BUSCAR"), (LINK, "BAIXAR")]
)
def test_button_says_what_it_will_do(window, text, label):
    window.use_skin("cyberpunk")
    window.currentWidget().link.setText(text)
    window.currentWidget().refresh()
    assert window.currentWidget().go.text() == label


def test_player_drawing_says_if_the_player_is_connected(window, tmp_path):
    assert window.view.connection == ("CONECTADO", "ok")
    (tmp_path / "player").rename(tmp_path / "away")
    window.controller.look_for_player()
    assert window.view.connection == ("DESCONECTADO", "off")


def test_search_without_results_says_so(window):
    window.controller.session.search = lambda words: []
    window.start("zzzz")
    wait(window)
    assert window.view.notice == "Não achei essa música"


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


@pytest.mark.parametrize("skin", SKINS)
def test_every_skin_draws_every_song_state(window, skin):
    states = "found waiting downloading processing ready repeated failed copying on_player".split()
    for number, state in enumerate(states):
        window.view.update_song(str(number), SONG, state, 0.5)
    window.use_skin(skin)
    window.show()
    picture = window.grab().toImage()
    colors = {
        picture.pixel(x, y)
        for x in range(0, picture.width(), 9)
        for y in range(0, picture.height(), 9)
    }
    assert len(colors) > 20


@pytest.mark.parametrize("skin", SKINS)
def test_every_skin_shows_the_song_on_the_player(window, skin, monkeypatch):
    shown = []
    monkeypatch.setattr(m2, "paint_m2", lambda p, body, outline, track, **_: shown.append(track))
    window.view.update_song("0", SONG, "waiting")
    window.use_skin(skin)
    window.show()
    window.grab()
    assert window.view.tracks[0] in shown


def test_click_shows_the_song_on_the_player_and_second_click_returns(window):
    for number in range(4):
        window.view.update_song(str(number), SONG, "waiting")
    window.use_skin("game")
    window.show()
    skin = window.currentWidget()
    skin.refresh()
    first, last = window.view.tracks[0], window.view.tracks[3]
    place = skin.songs.area(3).center().toPoint()
    QTest.mouseClick(skin.songs, Qt.MouseButton.LeftButton, pos=place)
    assert window.view.hero is last
    QTest.mouseClick(skin.songs, Qt.MouseButton.LeftButton, pos=place)
    assert window.view.hero is first


def test_skin_change_keeps_the_text_of_the_link(window):
    window.currentWidget().link.setText(LINK)
    window.use_next_skin()
    assert window.currentWidget().link.text() == LINK
    assert Settings.load(window.settings_path).skin == window.settings.skin


def test_songs_waiting_from_another_day_appear_in_the_list_during_the_copy():
    view = ViewModel()
    view.update_copy(SONG.path, 1, 2)
    assert (view.tracks[0].title, view.tracks[0].state) == ("Great Days", "copying")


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


def wait_for_address(window):
    for finder in list(window.sound.finders.values()):
        finder.wait()
    for _ in range(3):
        QApplication.processEvents()


def press(window, x, y):
    """Click the drawing of the player, at a part of its width and height."""
    skin = window.currentWidget()
    window.show()
    window.grab()
    transform, body = skin.player_place
    point = body.topLeft() + QPointF(x * body.width(), y * body.height())
    QTest.mouseClick(skin, Qt.MouseButton.LeftButton, pos=transform.map(point).toPoint())


PLAY, NEXT, MIDDLE_OF_BAR = (0.5, 0.8), (0.73, 0.8), (0.5, 0.392)


@pytest.mark.parametrize("skin", SKINS)
def test_center_of_the_wheel_plays_and_pauses(window, media, skin):
    window.use_skin(skin)
    press(window, *PLAY)
    assert window.view.sound == "loading"
    wait_for_address(window)
    assert window.view.sound == "playing"
    press(window, *PLAY)
    assert window.view.sound == "paused"
    press(window, *PLAY)
    assert media.calls == ["abc", "play", "pause", "play"]


def test_right_side_of_the_wheel_plays_the_next_song(window, media):
    press(window, *PLAY)
    wait_for_address(window)
    press(window, *NEXT)
    wait_for_address(window)
    assert media.calls == ["abc", "play", "def", "play"]
    press(window, *NEXT)
    assert window.view.hero is window.view.tracks[1]


def test_progress_bar_jumps_to_that_point(window, media):
    press(window, *MIDDLE_OF_BAR)
    assert media.calls == []
    press(window, *PLAY)
    wait_for_address(window)
    press(window, *MIDDLE_OF_BAR)
    assert media.calls[-1] == pytest.approx(100_000, abs=2000)


def test_downloaded_song_plays_from_the_file(window, media, tmp_path):
    file = tmp_path / "pc" / SONG.path
    file.parent.mkdir(parents=True)
    file.write_text("audio")
    window.view.update_song("abc", None, "on_player")
    press(window, *PLAY)
    assert media.calls == ["Coda - Great Days.m4a", "play"]


def test_another_song_on_the_player_stops_the_sound(window, media):
    press(window, *PLAY)
    window.view.select(window.view.tracks[1])
    window.draw()
    wait_for_address(window)
    assert window.view.sound == "stopped"
    assert media.calls == []


def test_song_continues_during_a_new_search(window, media):
    press(window, *PLAY)
    wait_for_address(window)
    window.controller.session.search = lambda words: [("ghi", "other", SONG)]
    window.start("other")
    wait(window)
    window.draw()
    assert window.view.sound == "playing"
    assert window.view.hero.video_id == "abc"


def test_download_failed_for_a_sound_shows_a_message(window, media):
    def sound_address(video_id):
        raise DownloadFailed("blocked")

    window.controller.session.sound_address = sound_address
    press(window, *PLAY)
    wait_for_address(window)
    assert window.view.sound == "stopped"
    assert "Não consegui tocar" in window.view.notice


def test_next_after_a_new_search_plays_the_first_result(window, media):
    press(window, *PLAY)
    wait_for_address(window)
    window.controller.session.search = lambda words: [("ghi", "other", SONG)]
    window.start("other")
    wait(window)
    press(window, *NEXT)
    assert window.view.hero.video_id == "ghi"


def test_repeated_song_plays_the_file_that_is_on_the_pc(window, media, tmp_path):
    file = tmp_path / "pc" / "Coda" / "Anthology" / "07 - Great Days.m4a"
    file.parent.mkdir(parents=True)
    file.write_text("audio")
    window.view.update_song("abc", SONG, "repeated")
    press(window, *PLAY)
    assert media.calls == ["07 - Great Days.m4a", "play"]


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


def test_result_in_the_history_plays_the_file_with_the_name_of_the_history(window, media, tmp_path):
    file = tmp_path / "pc" / "Coda" / "Great Days" / "03 - Great Days.m4a"
    file.parent.mkdir(parents=True)
    file.write_text("audio")
    window.controller.session.history.add("ghi", "Coda - Great Days")
    noisy = Song("JoJo Channel", "GREAT DAYS full opening", "JoJo Channel")
    window.view.show_result("ghi", "GREAT DAYS full opening", noisy)
    window.view.select(window.view.tracks[-1])
    press(window, *PLAY)
    assert media.calls == ["03 - Great Days.m4a", "play"]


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


@pytest.mark.parametrize(("folders_only", "visible"), [(True, False), (False, True)])
def test_options_ask_for_the_playlist_only_after_the_first_run(window, folders_only, visible):
    options = Options(window.settings, window, folders_only)
    options.show()
    assert options.playlist.isVisible() is visible
    options.close()


def test_first_run_keeps_a_playlist_saved_before(window, tmp_path):
    window.settings.playlist = "https://www.youtube.com/playlist?list=PL1"
    Options(window.settings, window, folders_only=True).accept()
    assert window.settings.playlist == "https://www.youtube.com/playlist?list=PL1"


def test_first_run_chooses_the_drive_that_is_connected_later(window, monkeypatch):
    drives = []
    monkeypatch.setattr("m4a_music_sync.window.options.usb_drives", lambda: list(drives))
    window.settings.player_folder = ""
    options = Options(window.settings, window, folders_only=True)
    assert options.player.text() == ""
    drives.append(Drive("M2", Path("/run/media/kid/M2/Music"), 31))
    options.look_for_drives()
    assert Path(options.player.text()) == Path("/run/media/kid/M2/Music")


def test_with_two_drives_the_user_presses_the_button_of_the_player(window, monkeypatch):
    drives = [Drive("BACKUP", Path("/media/a"), 64), Drive("M2", Path("/media/b/Music"), 31)]
    monkeypatch.setattr("m4a_music_sync.window.options.usb_drives", lambda: drives)
    window.settings.player_folder = ""
    options = Options(window.settings, window, folders_only=True)
    assert options.player.text() == ""
    button = options.drive_buttons.itemAt(1).widget()
    assert button.text() == "Usar M2 (31 GB)"
    button.click()
    assert Path(options.player.text()) == Path("/media/b/Music")


def test_system_disk_is_not_a_usb_drive():
    assert not is_removable(Path.home().anchor)


@pytest.mark.parametrize("skin", SKINS)
def test_eject_button_ejects_and_says_to_take_the_cable_out(window, tmp_path, monkeypatch, skin):
    def eject(player):
        player.rename(tmp_path / "away")

    monkeypatch.setattr("m4a_music_sync.window.controller.eject", eject)
    window.use_skin(skin)
    window.show()
    QTest.mouseClick(window.currentWidget().eject_button, Qt.MouseButton.LeftButton)
    wait(window)
    window.currentWidget().refresh()
    assert window.view.notice == "Pronto, pode tirar o cabo"
    assert window.view.connection == ("DESCONECTADO", "off")
    assert not window.currentWidget().eject_button.isVisible()


def test_eject_failed_shows_a_message_and_the_player_stays_connected(window, monkeypatch):
    def eject(player):
        raise EjectFailed("busy")

    monkeypatch.setattr("m4a_music_sync.window.controller.eject", eject)
    window.controller.eject()
    wait(window)
    assert "Não consegui ejetar" in window.view.notice
    assert window.view.can_eject


def test_eject_button_is_hidden_during_the_work(window):
    window.show()
    window.view.running = True
    window.currentWidget().refresh()
    assert not window.currentWidget().eject_button.isVisible()
    window.view.running = False
