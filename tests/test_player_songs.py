"""The tab with all the songs of the connected player."""

import shutil
import subprocess
import time
import wave

import mutagen
import pytest
from PySide6.QtCore import QBuffer, QPoint, Qt
from PySide6.QtGui import QColor, QImage, QPixmap
from PySide6.QtMultimedia import QMediaPlayer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMenu
from window_tools import NEXT, PLAY, SONG, fake_download, press, run, unplug, wait

from m4a_music_sync.playlists import song_id
from m4a_music_sync.song import Song
from m4a_music_sync.states import SearchIn, SoundState
from m4a_music_sync.tagging import read_names, read_song
from m4a_music_sync.window.editor import Editor
from m4a_music_sync.window.view_model import DELETED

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


def beep(file, seconds):
    with wave.open(str(file), "wb") as sound:
        sound.setparams((1, 2, 8000, 0, "NONE", ""))
        sound.writeframes(bytes(int(8000 * seconds) * 2))


def wait_until(ready):
    end = time.monotonic() + 5
    while not ready() and time.monotonic() < end:
        QApplication.processEvents()
        time.sleep(0.01)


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


def end_song(window):
    window.sound.on_status(QMediaPlayer.MediaStatus.EndOfMedia)


def test_songs_of_the_filter_play_in_sequence_until_the_last(full, media):
    full.currentWidget().words.setText("rush")
    full.sound.play_song(full.view.shown[0])
    full.currentWidget().words.setText("")
    end_song(full)
    assert media.calls[-2:] == ["Rush - Tom Sawyer.m4a", "play"]
    assert full.view.hero.title == "Tom Sawyer"
    end_song(full)
    assert full.view.sound == SoundState.STOPPED


def test_sequence_continues_during_a_search(full, media):
    press(full, *PLAY)
    full.switch_search(SearchIn.SONGS)
    end_song(full)
    full.sound.follow()
    assert (full.view.sound, full.view.hero.title) == (SoundState.PLAYING, "Bloody Stream")


def test_random_order_plays_each_song_once(full, media):
    full.currentWidget().order.click()
    assert full.currentWidget().order.text().upper() == "ALEATÓRIO"
    first = full.view.shown[2]
    full.sound.play_song(first)
    heard = [first.title]
    while full.view.sound == SoundState.PLAYING:
        end_song(full)
        heard.append(full.view.hero.title)
    assert sorted(heard[:5]) == sorted(titles(full))


def test_return_to_the_order_of_the_list_continues_after_the_song_at_work(full, media):
    full.currentWidget().order.click()
    full.sound.play_song(full.view.shown[3])
    full.currentWidget().order.click()
    assert media.calls == ["Rush - Limelight.m4a", "play"]
    end_song(full)
    assert full.view.hero.title == "Tom Sawyer"


def test_wheel_changes_to_the_next_song_of_the_sequence(full, media):
    full.sound.play_song(full.view.shown[0])
    press(full, *NEXT)
    assert media.calls[-2:] == ["Coda - Bloody Stream.mp3", "play"]


def test_a_broken_file_is_skipped_but_not_a_whole_player(full, media):
    full.sound.play_song(full.view.shown[0])
    full.sound.on_error()
    assert full.view.hero.title == "Bloody Stream"
    full.sound.on_error()
    full.sound.on_error()
    assert full.view.sound == SoundState.STOPPED
    assert full.view.notice == "Não consegui tocar essa música"


def test_real_songs_play_one_after_the_other(full, tmp_path):
    for name in ("A - One.wav", "A - Two.wav"):
        beep(tmp_path / "player" / name, seconds=0.3)
    full.controller.list_songs()
    settle(full)
    full.currentWidget().words.setText("a one")
    first = full.view.shown[0]
    full.currentWidget().words.setText("")
    full.sound.play_song(first)
    wait_until(lambda: full.view.sound_track.title == "Two" and full.view.sound_position > 0)
    assert full.view.sound_track.title == "Two"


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
    beep(file, seconds=20)
    full.controller.list_songs()
    settle(full)
    full.sound.play_song(next(song for song in full.view.shown if song.title == "One"))
    wait_until(full.sound.media.duration)
    assert full.sound.media.duration() == 20_000
    full.sound.release_player()
    file.rename(file.with_name("free.wav"))


def add(window, name, title):
    track = next(track for track in window.view.player_songs if track.title == title)
    window.controller.change_playlist(name, track)


def test_playlist_shows_and_plays_its_songs_in_its_order(full, media, tmp_path):
    add(full, "Treino", "Tom Sawyer")
    add(full, "Treino", "Sorry")
    settle(full)
    assert b"Rush - Tom Sawyer.m4a" in (tmp_path / "player" / "Treino.m3u").read_bytes()
    full.view.open_player_playlist("Treino")
    assert titles(full) == ["Tom Sawyer", "Sorry"]
    full.currentWidget().refresh()
    assert full.currentWidget().playlist.text().upper() == "TREINO ↓"
    full.sound.play_song(full.view.shown[0])
    full.currentWidget().order.click()
    full.currentWidget().order.click()
    end_song(full)
    assert full.view.hero.title == "Sorry"


def test_second_change_takes_the_song_out_and_keeps_its_file(full, tmp_path):
    add(full, "Treino", "Sorry")
    full.view.open_player_playlist("Treino")
    add(full, "treino", "Sorry")
    settle(full)
    assert full.view.playlists == {"Treino": []}
    assert full.view.player_hint == "Essa playlist está vazia"
    assert full.view.notice == "Sorry saiu de Treino"
    assert (tmp_path / "player" / FILES[2]).exists()


def test_playlists_are_read_with_the_songs_and_leave_with_the_player(full, tmp_path):
    (tmp_path / "player" / "Rock.m3u").write_text(FILES[0].replace("/", "\\"))
    full.controller.list_songs()
    settle(full)
    full.view.open_player_playlist("Rock")
    assert titles(full) == ["Limelight"]
    unplug(full, tmp_path)
    assert (full.view.playlists, full.view.playlist) == ({}, "")


def test_failed_change_shows_again_what_the_player_has(full, monkeypatch):
    def fail(*_, **__):
        raise OSError("No space left on device")

    monkeypatch.setattr("m4a_music_sync.window.controller.change_playlist", fail)
    add(full, "Treino", "Sorry")
    settle(full)
    settle(full)
    assert full.view.playlists == {}
    assert "Não consegui gravar" in full.view.notice


def test_eject_waits_for_the_playlists(full, tmp_path, monkeypatch):
    seen = []
    player = tmp_path / "player"
    monkeypatch.setattr(
        "m4a_music_sync.window.workers.eject", lambda _: seen.append(sorted(player.glob("*.m3u")))
    )
    add(full, "Treino", "Sorry")
    add(full, "Rock", "Limelight")
    full.eject()
    add(full, "Late", "Limelight")
    settle(full)
    assert seen == [[player / "Rock.m3u", player / "Treino.m3u"]]


def test_plus_button_asks_for_the_playlists_of_that_song(full):
    skin = full.currentWidget()
    full.show()
    skin.refresh()
    asked = []
    skin.add_to_playlist.disconnect()
    skin.add_to_playlist.connect(lambda track, place: asked.append(track.title))
    QTest.mouseClick(
        skin.songs,
        Qt.MouseButton.LeftButton,
        pos=skin.add_button(skin.songs.area(3)).center().toPoint(),
    )
    assert (asked, full.view.selected) == (["Limelight"], None)


@pytest.mark.parametrize(
    ("answer", "name"),
    [
        (("Treino: 1", True), "Treino_ 1"),
        (("  ", True), ""),
        (("X", False), ""),
        (("rock", True), ""),
    ],
)
def test_name_of_a_new_playlist(full, monkeypatch, answer, name):
    full.view.playlists = {"Rock": []}
    monkeypatch.setattr("m4a_music_sync.window.app.QInputDialog.getText", lambda *_: answer)
    assert full.ask_playlist_name() == name


class FakeMenu(QMenu):
    """Choose the action with this text, without a real menu."""

    choice = ""

    def exec(self, _):
        return next(action for action in self.actions() if action.text() == self.choice)


@pytest.mark.parametrize("answer", [True, False])
def test_last_song_out_of_a_playlist_asks_to_delete_it(full, tmp_path, monkeypatch, answer):
    questions = []
    monkeypatch.setattr("m4a_music_sync.window.app.QMenu", FakeMenu)
    monkeypatch.setattr(FakeMenu, "choice", "Treino")
    monkeypatch.setattr(full, "ask", lambda *texts: questions.append(texts[0]) or answer)
    add(full, "Treino", "Sorry")
    add(full, "Treino", "Limelight")
    full.view.open_player_playlist("Treino")
    first, second = full.view.shown
    full.show_playlists_of(first, QPoint())
    assert questions == []
    full.show_playlists_of(second, QPoint())
    settle(full)
    assert questions == ["Treino ficou vazia. Apagar a playlist?"]
    assert (tmp_path / "player" / "Treino.m3u").exists() is not answer
    assert full.view.playlist == ("" if answer else "Treino")


def test_open_playlist_can_be_deleted_and_its_songs_stay(full, tmp_path, monkeypatch):
    monkeypatch.setattr("m4a_music_sync.window.app.QMenu", FakeMenu)
    monkeypatch.setattr(FakeMenu, "choice", "Apagar Treino...")
    monkeypatch.setattr(full, "ask", lambda *_: True)
    add(full, "Treino", "Sorry")
    full.view.open_player_playlist("Treino")
    full.show_playlists(full.currentWidget().playlist)
    settle(full)
    assert (full.view.playlists, len(full.view.shown)) == ({}, 5)
    assert not (tmp_path / "player" / "Treino.m3u").exists()
    assert b"Sorry" in (tmp_path / "playlist-backups" / "Treino (apagada).m3u").read_bytes()


def real_song(file):
    """An m4a with tags, a genre and a red cover."""
    file.parent.mkdir(parents=True, exist_ok=True)
    cover = file.with_suffix(".jpg")
    ffmpeg = "ffmpeg -y -loglevel error -f lavfi -i".split()
    subprocess.run([*ffmpeg, *"color=red:s=64x64 -frames:v 1".split(), str(cover)], check=True)
    picture = "-map 0 -map 1 -c:v copy -disposition:v attached_pic".split()
    tags = "-metadata title=Sory -metadata artist=Beyonce -metadata album=L -metadata genre=Pop"
    subprocess.run(
        [*ffmpeg, "sine=d=2", "-i", str(cover), *picture, *tags.split(), str(file)], check=True
    )
    cover.unlink()


needs_ffmpeg = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
FIXED = Song("Beyoncé", "Sorry", "Lemonade")


@pytest.fixture
def wrong(full, tmp_path):
    """A song with wrong names on the player, on the PC and in a playlist."""
    path = "Beyonce/L/Beyonce - Sory.m4a"
    for place in ("player", "pc"):
        real_song(tmp_path / place / path)
    (tmp_path / "player" / FILES[2]).unlink()
    full.controller.list_songs()
    settle(full)
    add(full, "Treino", "Sory")
    settle(full)
    return next(track for track in full.view.shown if track.title == "Sory")


@needs_ffmpeg
def test_corrected_song_moves_on_the_player_on_the_pc_and_in_the_playlists(full, wrong, tmp_path):
    old = (tmp_path / "player" / wrong.path).read_bytes()
    full.controller.edit(wrong, FIXED)
    assert full.view.player[:2] == ("NÃO DESCONECTE", "Salvando a música no player")
    settle(full)
    settle(full)
    for place in ("player", "pc"):
        file = tmp_path / place / FIXED.path
        assert read_names(file) == ("Sorry", "Beyoncé", "Lemonade")
        assert mutagen.File(file).tags["\xa9gen"] == ["Pop"]
        cover, duration = read_song(file)
        assert (cover[:2], duration) == (b"\xff\xd8", 2)
        assert not (tmp_path / place / "Beyonce").exists()
    assert (tmp_path / "song-backups" / wrong.path).read_bytes() == old
    assert b"Sory" in (tmp_path / "playlist-backups" / "Treino.m3u").read_bytes()
    assert (full.view.selected.title, full.view.notice) == ("Sorry", "Música corrigida")
    assert full.view.playlists == {"Treino": [song_id(FIXED.path)]}
    assert "EXTINF:-1,Sorry" in (tmp_path / "player" / "Treino.m3u").read_text("utf-8")
    assert (full.view.running, full.view.copying) == (False, False)


@needs_ffmpeg
def test_names_of_another_song_are_refused(full, wrong, tmp_path):
    taken = Song("Rush", "Limelight", "Moving Pictures")
    full.controller.edit(wrong, taken)
    settle(full)
    assert full.view.notice == "Você já tem uma música com esse nome no player"
    assert (tmp_path / "player" / wrong.path).exists()
    assert (tmp_path / "player" / taken.path).read_text() == "audio"
    assert full.view.player[0] == "PLAYER CONECTADO"


@needs_ffmpeg
def test_new_cover_with_the_same_names_replaces_the_picture(full, wrong, tmp_path):
    picture = tmp_path / "blue.png"
    command = "ffmpeg -loglevel error -f lavfi -i color=blue:s=80x60 -frames:v 1".split()
    subprocess.run([*command, str(picture)], check=True)
    before = read_song(wrong.file)[0]
    song = Song("Beyonce", "Sory", "L", cover_url=picture.as_uri())
    full.covers.from_files[wrong.file] = QPixmap(4, 4)
    full.controller.edit(wrong, song)
    full.covers.get(wrong, 42)
    assert not full.covers.reader.isRunning()
    settle(full)
    assert wrong.file not in full.covers.from_files
    after = read_song(tmp_path / "player" / wrong.path)[0]
    assert after != before
    assert QImage.fromData(after).pixelColor(9, 9).blue() > 200


@needs_ffmpeg
def test_change_of_capital_letters_only_keeps_the_song(full, wrong, tmp_path):
    full.controller.edit(wrong, Song("BEYONCE", "Sory", "L"))
    settle(full)
    settle(full)
    files = [f for f in (tmp_path / "player").rglob("*.m4a") if "sory" in f.name.lower()]
    assert len(files) == 1
    assert read_names(files[0])[1] == "BEYONCE"


def test_editor_fills_the_fields_with_the_chosen_song(app, monkeypatch):
    hit = Song("Beyoncé", "Sorry", "Lemonade", 232, "https://example/cover", 4)
    monkeypatch.setattr("m4a_music_sync.window.editor.find_names", lambda *_: [(hit, b"")])
    editor = Editor(Song("Beyonce", "Sory", "L"), b"")
    editor.search.click()
    editor.finder.wait()
    QApplication.processEvents()
    editor.use(editor.results.item(0))
    editor.album.setText("")
    editor.accept()
    assert editor.song == Song("Beyoncé", "Sorry", "Beyoncé", 232, "https://example/cover", 4)


def picture(color):
    image, content = QImage(40, 40, QImage.Format.Format_RGB32), QBuffer()
    image.fill(QColor(color))
    image.save(content, "PNG")
    return content.data().data()


@pytest.fixture
def editor(app, monkeypatch):
    """Its search finds the current cover, in another size, and two other ones."""
    covers = [("https://x/red", picture("#f80000")), ("https://x/blue", picture("blue"))]
    covers += [("https://x/blue2", picture("#0000fa")), ("https://x/green", picture("green"))]
    monkeypatch.setattr("m4a_music_sync.window.editor.find_covers", lambda *_: covers)
    return Editor(Song("Beyonce", "Sory", "L"), picture("red"))


def press_next(editor):
    editor.after.click()
    editor.finder.wait()
    QApplication.processEvents()
    return editor.song.cover_url


def test_next_shows_the_different_covers_and_previous_returns_to_the_first(editor):
    assert not editor.before.isEnabled()
    assert press_next(editor) == "https://x/blue"
    assert editor.count.text() == "2 de 3"
    assert press_next(editor) == "https://x/green"
    assert not editor.after.isEnabled()
    editor.before.click()
    editor.before.click()
    editor.accept()
    assert editor.song == Song("Beyonce", "Sory", "L")


def test_covers_are_searched_again_after_a_change_of_the_names(editor, monkeypatch):
    press_next(editor)
    press_next(editor)
    white = [("https://x/white", picture("white"))]
    monkeypatch.setattr("m4a_music_sync.window.editor.find_covers", lambda *_: white)
    editor.title.setText("Sorry")
    assert editor.after.isEnabled()
    assert press_next(editor) == "https://x/white"
    assert editor.count.text() == "4 de 4"


def test_no_other_cover_keeps_the_current_one(editor, monkeypatch):
    monkeypatch.setattr("m4a_music_sync.window.editor.find_covers", lambda *_: [])
    assert press_next(editor) == ""
    assert editor.problem.text() == "Não achei outra capa"


def test_editor_needs_a_title_and_an_artist(app):
    editor = Editor(Song("Beyonce", "Sory", "L"), b"")
    editor.title.setText(" ")
    editor.accept()
    assert editor.result() == 0
    assert editor.problem.text() == "A música precisa de nome e artista"


def test_deleted_song_leaves_the_player_and_can_return(full, tmp_path):
    add(full, "Treino", "Sorry")
    add(full, "Treino", "Limelight")
    settle(full)
    file = tmp_path / "player" / FILES[2]
    full.controller.delete(next(t for t in full.view.shown if t.title == "Sorry"))
    settle(full)
    settle(full)
    assert "Sorry" not in titles(full)
    assert not file.parent.parent.exists()
    assert len(full.view.playlists["Treino"]) == 1
    full.view.open_player_playlist(DELETED)
    assert titles(full) == ["Sorry"]
    skin = full.currentWidget()
    full.show()
    skin.refresh()
    assert skin.playlist.text().upper() == "APAGADAS ↓"
    button = skin.download_button(skin.songs.area(0)).center().toPoint()
    QTest.mouseClick(skin.songs, Qt.MouseButton.LeftButton, pos=button)
    settle(full)
    settle(full)
    assert file.read_text() == "audio"
    assert (titles(full), full.view.player_hint) == ([], "Nada aqui")
    full.view.open_player_playlist("")
    assert "Sorry" in titles(full)


def test_failed_copy_to_the_pc_keeps_the_song_on_the_player(full, tmp_path, monkeypatch):
    def broken(_):
        raise OSError("No space left on device")

    monkeypatch.setattr("os.fsync", broken)
    full.controller.delete(full.view.shown[0])
    settle(full)
    assert (tmp_path / "player" / FILES[2]).exists()
    assert "No space" in full.view.notice


@pytest.mark.parametrize("answer", [True, False])
def test_delete_button_of_the_editor_asks_first(full, monkeypatch, answer):
    deleted = []
    monkeypatch.setattr(Editor, "exec", lambda editor: editor.choose_delete() or 1)
    monkeypatch.setattr(full, "ask", lambda *_: answer)
    monkeypatch.setattr(full.controller, "delete", lambda track: deleted.append(track.title))
    full.edit_song(full.view.shown[0])
    assert deleted == (["Sorry"] if answer else [])


def test_song_that_is_twice_in_a_playlist_plays_once(full, media):
    songs = {track.title: song_id(track.path) for track in full.view.shown}
    order = ("Sorry", "Limelight", "Sorry", "voz")
    full.view.playlists = {"Treino": [songs[title] for title in order]}
    full.view.open_player_playlist("Treino")
    full.sound.play_song(full.view.shown[0])
    heard = [full.view.hero.title]
    while full.view.sound == SoundState.PLAYING and len(heard) < 9:
        end_song(full)
        heard.append(full.view.hero.title)
    assert heard[:3] == ["Sorry", "Limelight", "voz"]
    assert len(heard) == 4


def test_playlist_never_receives_the_old_path_of_a_changed_song(full, tmp_path):
    track = full.view.shown[0]
    full.controller.delete(track)
    full.controller.change_playlist("Treino", track)
    full.controller.worker.wait()
    QApplication.processEvents()
    full.controller.change_playlist("Treino", track)
    settle(full)
    settle(full)
    assert full.view.playlists == {}
    assert not (tmp_path / "player" / "Treino.m3u").exists()


def test_files_of_the_player_stay_closed_during_a_change(full, media):
    full.controller.delete(full.view.shown[0])
    full.sound.play_song(full.view.shown[1])
    assert full.view.sound == SoundState.STOPPED
    settle(full)
    settle(full)
    full.sound.play_song(full.view.shown[1])
    assert full.view.sound == SoundState.PLAYING
