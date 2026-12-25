from pathlib import Path

import pytest

from m4a_music_sync.library import songs_in
from m4a_music_sync.song import Song
from m4a_music_sync.storage import VideoHistory
from m4a_music_sync.sync import save_song, sync
from m4a_music_sync.youtube import DownloadFailed, YouTubeBlocked


class FakeYouTube:
    def __init__(self, videos):
        self.by_id = videos

    def info(self, video_id):
        value = self.by_id[video_id]
        if isinstance(value, Exception):
            raise value
        return {"title": value, "channel": "Coda - Topic"}


def add_file(folder, path):
    file = folder / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.touch()


@pytest.fixture
def run(tmp_path):
    def save(youtube, video_id, song, music, on_fraction):
        add_file(music, song.path)

    def _run(title, known=(), video_id="a", **options):
        return sync(
            video_id,
            FakeYouTube({video_id: title}),
            tmp_path / "Music",
            VideoHistory(tmp_path / "history.json"),
            set(known),
            improve=lambda song: song,
            **{"save": save} | options,
        )

    return _run


def test_second_run_downloads_nothing(run):
    assert run("Great Days").new == ["Coda - Great Days"]
    second = run("Great Days")
    assert (second.new, second.repeated) == ([], [])


def test_another_video_of_the_same_song_is_repeated(run, tmp_path):
    run("Great Days")
    result = run("GREAT DAYS", songs_in(tmp_path / "Music"), video_id="b")
    assert (len(result.new), len(result.repeated)) == (0, 1)


@pytest.mark.parametrize("name", ["Coda - Great Days.m4a", "01 - Great Days.m4a"])
def test_song_already_on_the_player_is_repeated(run, tmp_path, name):
    add_file(tmp_path / "player", f"Coda/Great Days/{name}")
    assert run("Great Days", songs_in(tmp_path / "player")).new == []


def test_failed_song_is_tried_again_on_the_next_run(run):
    assert run(DownloadFailed("gone")).failed == ["a"]
    assert run("Great Days").new == ["Coda - Great Days"]


def test_real_save_writes_the_file_and_announces_the_song(run, tmp_path, monkeypatch):
    def download(self, video_id, folder, on_fraction):
        return Path(folder) / "audio.m4a"

    def write_tagged(audio, cover, song, path):
        add_file(tmp_path / "Music", path.relative_to(tmp_path / "Music"))

    monkeypatch.setattr(FakeYouTube, "download", download, raising=False)
    monkeypatch.setattr("m4a_music_sync.tagging.make_cover", lambda url, folder: None)
    monkeypatch.setattr("m4a_music_sync.tagging.write_tagged", write_tagged)
    saved = []
    result = run("Great Days", on_saved=saved.append, save=save_song)
    assert result.new == ["Coda - Great Days"]
    assert [song.name for song in saved] == ["Coda - Great Days"]
    assert (tmp_path / "Music" / saved[0].path).exists()


def test_youtube_blocked_is_not_a_failed_song(run):
    result = run(YouTubeBlocked("not a bot"))
    assert result.blocked and not result.failed


def test_song_cancelled_before_its_download_is_not_in_the_history(run):
    assert run("Great Days", cancelled=lambda: True).new == []
    assert run("Great Days").new == ["Coda - Great Days"]


@pytest.mark.parametrize(
    ("artist", "title"),
    [("AC/DC", "T.N.T."), ("Earth - Wind", "September"), ("Prince", "1999 - Live"), ("Coda", "7")],
)
def test_saved_song_is_recognized_by_its_file_name(tmp_path, artist, title):
    song = Song(artist, title, "Album")
    add_file(tmp_path, song.path)
    assert songs_in(tmp_path) == song.keys
