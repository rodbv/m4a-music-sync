import pytest
from window_tools import MIDDLE_OF_BAR, NEXT, PLAY, SONG, press, wait, wait_for_address

from m4a_music_sync.song import Song
from m4a_music_sync.window.skins import SKINS
from m4a_music_sync.youtube import DownloadFailed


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
    window.search("other")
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
    window.search("other")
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
