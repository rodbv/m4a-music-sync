import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from window_tools import SONG, fake_download, unplug, wait

from m4a_music_sync.settings import Settings
from m4a_music_sync.song import Song
from m4a_music_sync.states import State
from m4a_music_sync.updates import current_version
from m4a_music_sync.window.skins import SKINS, m2
from m4a_music_sync.window.skins.night import hour_of
from m4a_music_sync.window.view_model import ViewModel


@pytest.mark.parametrize("skin", SKINS)
def test_click_on_a_result_only_selects_it_and_its_button_downloads_it(window, tmp_path, skin):
    window.use_skin(skin)
    other = Song("Someone", "Great Days (Cover)", "Great Days (Cover)")
    session = window.controller.session
    session.search = lambda words: [("abc", "GREAT DAYS", SONG), ("def", "cover", other)]
    fake_download(window, tmp_path)
    download, asked = session.download, []
    session.download = lambda name, **events: asked.append(name) or download(name, **events)
    window.search("great dais")
    wait(window)
    assert [track.state for track in window.view.tracks] == ["found", "found"]
    assert not asked

    window.show()
    skin = window.currentWidget()
    skin.refresh()
    area = skin.songs.area(0)
    cover = area.topLeft().toPoint() + QPoint(30, 30)
    QTest.mouseClick(skin.songs, Qt.MouseButton.LeftButton, pos=cover)
    assert window.view.selected is window.view.tracks[0]
    assert not asked

    button = skin.download_button(area).center().toPoint()
    QTest.mouseClick(skin.songs, Qt.MouseButton.LeftButton, pos=button)
    wait(window)
    assert asked == ["abc"]
    assert [track.state for track in window.view.tracks] == ["on_player", "found"]


def test_result_shows_the_file_as_the_download_names_it(window):
    window.view.show_result("abc", "Coda - GREAT DAYS (Official Video) [4K]", SONG)
    track = window.view.hero
    assert track.title == "Coda - GREAT DAYS (Official Video) [4K]"
    assert m2.file_name(track) == "Coda - Great Days.m4a"


def test_player_drawing_says_if_the_player_is_connected(window, tmp_path):
    assert window.view.connection == ("CONECTADO", "ok")
    unplug(window, tmp_path)
    assert window.view.connection == ("DESCONECTADO", "off")


@pytest.mark.parametrize("skin", SKINS)
def test_every_skin_draws_every_song_state(window, skin):
    for number, state in enumerate(State):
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


def test_skin_change_keeps_the_words_of_the_search(window):
    window.currentWidget().words.setText("great days")
    window.use_next_skin()
    assert window.currentWidget().words.text() == "great days"
    assert Settings.load(window.settings_path).skin == window.settings.skin


@pytest.mark.parametrize("skin", SKINS)
def test_eject_button_ejects_and_says_to_take_the_cable_out(window, tmp_path, monkeypatch, skin):
    def eject(player):
        player.rename(tmp_path / "away")

    monkeypatch.setattr("m4a_music_sync.window.workers.eject", eject)
    window.use_skin(skin)
    window.show()
    QTest.mouseClick(window.currentWidget().eject_button, Qt.MouseButton.LeftButton)
    wait(window)
    window.currentWidget().refresh()
    assert window.view.notice == "Pronto, pode tirar o cabo"
    assert window.view.connection == ("DESCONECTADO", "off")
    assert not window.currentWidget().eject_button.isVisible()


def test_eject_button_is_hidden_during_the_work(window):
    window.show()
    window.view.running = True
    window.currentWidget().refresh()
    assert not window.currentWidget().eject_button.isVisible()
    window.view.running = False


@pytest.mark.parametrize("skin", SKINS)
def test_button_changes_the_search_and_repeats_it(window, skin):
    session = window.controller.session
    session.search = lambda words: [(session.settings.search_in, words, SONG)]
    window.use_skin(skin)
    window.show()
    skin = window.currentWidget()
    window.search("great days")
    wait(window)
    skin.refresh()
    assert skin.places["songs"].isChecked()
    skin.places["videos"].click()
    wait(window)
    skin.refresh()
    assert skin.places["videos"].isChecked()
    assert not skin.places["songs"].isChecked()
    assert [track.video_id for track in window.view.tracks] == ["videos"]
    assert Settings.load(window.settings_path).search_in == "videos"


def test_button_before_a_search_only_changes_the_place(window):
    window.currentWidget().places["videos"].click()
    assert not window.view.searching
    assert window.view.search_in == "videos"


@pytest.mark.parametrize("skin", SKINS)
def test_buttons_do_not_cover_each_other_in_the_smallest_window(window, skin):
    window.use_skin(skin)
    window.resize(window.minimumSize())
    window.show()
    skin = window.currentWidget()
    window.view.show_results([(name, name, SONG) for name in ("a", "b")])
    window.view.is_playlist = window.view.running = True
    skin.refresh()
    buttons = [
        skin.all,
        skin.order,
        *skin.places.values(),
        skin.go,
        skin.stop_button,
        skin.skins,
        skin.options,
    ]
    for number, button in enumerate(buttons):
        assert button.isVisible()
        for other in buttons[number + 1 :]:
            assert not button.geometry().intersects(other.geometry())
    window.view.running = False


@pytest.mark.parametrize("skin", SKINS)
def test_every_skin_shows_the_version(window, skin):
    window.use_skin(skin)
    window.show()
    label = window.currentWidget().version
    assert label.isVisible()
    assert label.text() == f"v{current_version()}"


def test_night_shift_ends_when_the_queue_ends():
    view = ViewModel()
    assert hour_of(view) == "12 AM"
    view.running = True
    for number, state in enumerate(("ready", "downloading", "waiting")):
        view.update_song(str(number), SONG, state)
    assert hour_of(view) == "2 AM"
    view.running, view.copied = False, True
    assert hour_of(view) == "6 AM"


def test_background_is_drawn_again_only_for_another_size_or_scale(window, monkeypatch):
    skin = window.currentWidget()
    skin.resize(1000, 720)
    first = skin.background_picture()
    assert skin.background_picture() is first
    monkeypatch.setattr(skin, "devicePixelRatioF", lambda: 1.5)
    larger = skin.background_picture()
    assert (larger.width(), larger.devicePixelRatio()) == (1500, 1.5)
    monkeypatch.setattr(skin, "devicePixelRatioF", lambda: 1.0)
    skin.resize(1500, 1080)
    assert skin.background_picture().devicePixelRatio() == 1.0
