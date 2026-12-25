import pytest

from m4a_music_sync.library import songs_in
from m4a_music_sync.song import Song
from m4a_music_sync.storage import VideoHistory
from m4a_music_sync.sync import sync
from m4a_music_sync.youtube import DownloadFailed, YouTubeBlocked


class FakeYouTube:
    def __init__(self, videos):
        self.by_id = videos

    def videos(self, url):
        return [{"id": video_id} for video_id in self.by_id]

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
    def _run(videos, known=()):
        def save(youtube, video_id, song, music, on_fraction):
            add_file(music, song.path)
            return song

        return sync(
            "url",
            FakeYouTube(videos),
            tmp_path / "Music",
            VideoHistory(tmp_path / "history.json"),
            set(known),
            improve=lambda song: song,
            save=save,
        )

    return _run


def test_second_run_downloads_nothing(run):
    assert run({"a": "Great Days"}).new == ["Coda - Great Days"]
    second = run({"a": "Great Days"})
    assert (second.new, second.repeated) == ([], [])


def test_another_video_of_the_same_song_is_repeated(run):
    result = run({"a": "Great Days", "b": "GREAT DAYS"})
    assert (len(result.new), len(result.repeated)) == (1, 1)


@pytest.mark.parametrize("name", ["Coda - Great Days.m4a", "01 - Great Days.m4a"])
def test_song_already_on_the_player_is_repeated(run, tmp_path, name):
    add_file(tmp_path / "player", f"Coda/Great Days/{name}")
    assert run({"a": "Great Days"}, songs_in(tmp_path / "player")).new == []


def test_failed_song_is_tried_again_on_the_next_run(run):
    result = run({"a": DownloadFailed("gone"), "b": "Chase"})
    assert (len(result.failed), len(result.new)) == (1, 1)
    assert run({"a": "Great Days", "b": "Chase"}).new == ["Coda - Great Days"]


def test_youtube_blocked_stops_the_run(run):
    result = run({"a": YouTubeBlocked("not a bot"), "b": "Chase"})
    assert result.blocked and result.new == []


@pytest.mark.parametrize(
    ("artist", "title"),
    [("AC/DC", "T.N.T."), ("Earth - Wind", "September"), ("Prince", "1999 - Live"), ("Coda", "7")],
)
def test_saved_song_is_recognized_by_its_file_name(tmp_path, artist, title):
    song = Song(artist, title, "Album")
    add_file(tmp_path, song.path)
    assert songs_in(tmp_path) == song.keys
