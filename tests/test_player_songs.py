"""The tab with all the songs of the connected player."""

import shutil
import subprocess
import time
import wave

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from window_tools import SONG, fake_download, run, unplug, wait

from m4a_music_sync.states import SearchIn, SoundState
from m4a_music_sync.tagging import read_song

FILES = (
    "Rush/Moving Pictures/Rush - Limelight.m4a",
    "Rush/Moving Pictures/Rush - Tom Sawyer.m4a",
    "Beyoncé/Lemonade/Beyoncé - Sorry.m4a",
    "Coda - Bloody Stream.mp3",
    "Gravacoes/voz.wav",
)


@pytest.fixture
def full(window, tmp_path):
    """A window on the tab of a player with songs."""
    for name in FILES:
        file = tmp_path / "player" / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("audio")
    window.controller.list_songs()
    settle(window)
    window.switch_search(SearchIn.PLAYER)
    return window


def settle(window):
    for _ in range(4):
        wait(window)


def titles(window):
    return [track.title for track in window.view.shown]


def test_all_songs_of_the_player_are_listed_by_artist(full):
    assert titles(full) == ["Sorry", "Bloody Stream", "voz", "Limelight", "Tom Sawyer"]
    assert [track.artist for track in full.view.shown][:3] == ["Beyoncé", "Coda", "Gravacoes"]


@pytest.mark.parametrize(
    ("words", "found"),
    [("rush", 2), ("sawyer RUSH", 1), ("beyonce", 1), ("  ", 5), ("abba", 0)],
)
def test_the_words_filter_the_songs_while_the_user_types(full, words, found):
    full.currentWidget().words.setText(words)
    assert len(full.view.shown) == found


def test_clear_button_shows_all_the_songs_again(full):
    skin = full.currentWidget()
    skin.words.setText("rush")
    skin.go.click()
    assert (skin.words.text(), len(full.view.shown)) == ("", 5)


def test_return_to_the_search_keeps_its_words_and_results(window, full):
    full.switch_search(SearchIn.SONGS)
    full.view.show_result("abc", "Great Days", SONG)
    full.currentWidget().words.setText("coda")
    full.switch_search(SearchIn.PLAYER)
    assert full.currentWidget().words.text() == ""
    full.currentWidget().words.setText("rush")
    full.switch_search(SearchIn.SONGS)
    assert full.currentWidget().words.text() == "coda"
    assert titles(full) == ["Great Days"]
    assert full.settings.search_in == SearchIn.SONGS


def test_copied_song_enters_the_list_and_the_others_keep_their_place(full, tmp_path):
    before = full.view.shown[-1]
    fake_download(full, tmp_path)
    run(full)
    settle(full)
    assert "Great Days" in titles(full)
    assert full.view.shown[-1] is before


def test_button_of_a_song_plays_and_pauses_the_file_of_the_player(full, media):
    skin = full.currentWidget()
    full.show()
    skin.refresh()
    button = skin.download_button(skin.songs.area(3)).center().toPoint()
    track = full.view.shown[3]
    assert full.view.label(track) == "tocar"
    QTest.mouseClick(skin.songs, Qt.MouseButton.LeftButton, pos=button)
    assert media.calls == ["Rush - Limelight.m4a", "play"]
    assert full.view.label(track) == "pausar"
    QTest.mouseClick(skin.songs, Qt.MouseButton.LeftButton, pos=button)
    assert full.view.sound == SoundState.PAUSED


def test_click_below_the_last_song_does_nothing(full):
    skin = full.currentWidget()
    full.show()
    skin.refresh()
    QTest.mouseClick(skin.songs, Qt.MouseButton.LeftButton, pos=QPoint(50, 5 * 58 + 5))
    assert full.view.selected is None


def test_eject_first_closes_the_files_of_the_player(full, media, monkeypatch):
    seen = []

    def eject(_):
        seen.append((full.view.sound, full.covers.reader.isRunning()))
        full.sound.play_song(full.view.shown[1])
        seen.append(full.view.sound)

    monkeypatch.setattr("m4a_music_sync.window.workers.eject", eject)
    full.sound.play_song(full.view.shown[0])
    full.eject()
    settle(full)
    assert seen == [(SoundState.STOPPED, False), SoundState.STOPPED]


def test_sound_stops_and_the_list_is_empty_without_the_player(full, media, tmp_path):
    full.sound.play_song(full.view.shown[0])
    unplug(full, tmp_path)
    full.sound.follow()
    assert full.view.sound == SoundState.STOPPED
    assert (full.view.shown, full.view.selected) == ([], None)
    assert full.view.player_hint == "Conecte o player para ver as músicas dele"


def test_only_the_visible_songs_are_read(full, tmp_path, monkeypatch):
    for number in range(300):
        (tmp_path / "player" / f"Band - {number:03d}.m4a").write_text("audio")
    full.controller.list_songs()
    settle(full)
    read = []
    monkeypatch.setattr(
        "m4a_music_sync.window.covers.read_song", lambda file: read.append(file) or (b"", 61)
    )
    full.resize(1000, 720)
    full.show()
    for _ in range(6):
        full.currentWidget().refresh()
        full.grab()
        full.covers.reader.wait()
        QApplication.processEvents()
        time.sleep(0.01)
    assert 5 <= len(set(read)) <= 12
    assert len(read) == len(set(read))
    assert full.view.shown[0].duration == 61


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
@pytest.mark.parametrize("kind", ["m4a", "mp3", "flac"])
def test_cover_and_duration_of_a_file(tmp_path, kind):
    def ffmpeg(command):
        subprocess.run(["ffmpeg", "-loglevel", "error", *command.split()], cwd=tmp_path, check=True)

    ffmpeg("-f lavfi -i color=red:s=64x64 -frames:v 1 cover.jpg")
    ffmpeg(
        "-f lavfi -i sine=d=3 -i cover.jpg -map 0 -map 1 -c:v copy "
        f"-disposition:v attached_pic song.{kind}"
    )
    cover, duration = read_song(tmp_path / f"song.{kind}")
    assert (cover[:2], duration) == (b"\xff\xd8", 3)


def test_broken_file_has_no_cover(tmp_path):
    (tmp_path / "song.m4a").write_text("not a song")
    assert read_song(tmp_path / "song.m4a") == (b"", 0)
    with pytest.raises(FileNotFoundError):
        read_song(tmp_path / "gone.m4a")


def test_covers_load_after_a_lost_connection(full, monkeypatch):
    def lost(file):
        raise FileNotFoundError(file)

    def draw():
        full.currentWidget().refresh()
        full.grab()
        full.covers.reader.wait()
        for _ in range(3):
            QApplication.processEvents()

    full.show()
    monkeypatch.setattr("m4a_music_sync.window.covers.read_song", lost)
    draw()
    assert full.view.shown[0].duration == 0
    monkeypatch.setattr("m4a_music_sync.window.covers.read_song", lambda file: (b"", 61))
    draw()
    draw()
    assert [track.duration for track in full.view.shown] == [61] * 5


def test_second_click_on_the_tab_keeps_the_open_playlist(full):
    full.switch_search(SearchIn.PLAYLISTS)
    full.view.show_result("abc", "Great Days", SONG)
    full.view.is_playlist = True
    full.switch_search(SearchIn.PLAYER)
    full.switch_search(SearchIn.PLAYER)
    full.switch_search(SearchIn.PLAYLISTS)
    assert (full.view.is_playlist, titles(full)) == (True, ["Great Days"])


def test_the_file_is_free_as_soon_as_the_sound_stops(full, tmp_path):
    """Windows refuses to rename an open file, and to eject its drive."""
    file = tmp_path / "player" / "Beep - One.wav"
    with wave.open(str(file), "wb") as sound:
        sound.setparams((1, 2, 8000, 0, "NONE", ""))
        sound.writeframes(bytes(8000 * 2 * 20))
    full.controller.list_songs()
    settle(full)
    full.sound.play_song(next(song for song in full.view.shown if song.title == "One"))
    end = time.monotonic() + 5
    while not full.sound.media.duration() and time.monotonic() < end:
        QApplication.processEvents()
        time.sleep(0.01)
    assert full.sound.media.duration() == 20_000
    full.sound.release_player()
    file.rename(file.with_name("free.wav"))
