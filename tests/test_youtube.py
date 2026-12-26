import pytest
from yt_dlp.utils import DownloadError

from m4a_music_sync import session as session_module
from m4a_music_sync.session import Session
from m4a_music_sync.settings import Settings
from m4a_music_sync.song import from_youtube
from m4a_music_sync.youtube import DownloadFailed, Playlist, YouTube


def video(name, seconds, title="Great Days"):
    return {"id": name, "title": title, "duration": seconds}


@pytest.fixture
def youtube(monkeypatch):
    youtube = YouTube()
    youtube.found = []
    monkeypatch.setattr(youtube, "_extract", lambda url, **_: {"entries": youtube.found})
    return youtube


def test_search_leaves_out_shorts_clips_and_live_streams(youtube):
    youtube.found = [
        video("clip", 59),
        video("marked", 90, "Great Days on piano #Shorts"),
        video("live", None),
        video("short", 120) | {"url": "https://www.youtube.com/shorts/short"},
        video("opening", 82),
        video("song", 250),
    ]
    assert [found["id"] for found in youtube.search("great days")] == ["opening", "song"]


def test_search_replaces_the_clips_with_the_next_results(youtube):
    youtube.found = [video(f"clip{n}", 20) for n in range(6)]
    youtube.found += [video(f"song{n}", 200) for n in range(14)]
    assert [found["id"] for found in youtube.search("x")] == [f"song{n}" for n in range(8)]


class FakeMusic:
    found = []

    def search(self, words, filter, limit):  # noqa: A002
        return self.found


@pytest.fixture
def music(monkeypatch):
    monkeypatch.setattr("m4a_music_sync.youtube.YTMusic", FakeMusic)
    return FakeMusic


def test_song_of_youtube_music_has_its_names_apart(music):
    artists = [{"name": "Karen Aoki"}, {"name": "Daisuke Hasegawa"}]
    music.found = [
        {
            "videoId": "abc",
            "title": "Great Days",
            "artists": artists,
            "album": {"name": "Great Days"},
            "duration_seconds": 244,
        },
        {"videoId": "clip", "title": "Intro", "artists": artists, "duration_seconds": 20},
    ]
    (found,) = YouTube().songs("great days")
    song = from_youtube(found)
    assert (song.artist, song.title, song.album, song.duration) == (
        "Karen Aoki / Daisuke Hasegawa",
        "Great Days",
        "Great Days",
        244,
    )


def test_change_in_the_pages_of_youtube_music_raises_download_failed(music):
    music.found = [{"unknown": "format"}]
    with pytest.raises(DownloadFailed):
        YouTube().songs("great days")


@pytest.fixture
def session(tmp_path, monkeypatch):
    monkeypatch.setattr(YouTube, "songs", lambda self, words: [video("song", 200)])
    monkeypatch.setattr(YouTube, "search", lambda self, words: [video("cover", 200)])
    monkeypatch.setattr(session_module, "preview", from_youtube)
    return Session(Settings(), tmp_path)


def ids(results):
    return [video_id for video_id, *_ in results]


def test_search_uses_the_place_of_the_settings(session):
    assert ids(session.search("x")) == ["song"]
    session.settings.search_in = "videos"
    assert ids(session.search("x")) == ["cover"]


def test_search_uses_the_videos_when_youtube_music_fails(session, monkeypatch):
    def fail(self, words):
        raise DownloadFailed("changed")

    monkeypatch.setattr(YouTube, "songs", fail)
    assert ids(session.search("x")) == ["cover"]
    assert session.music_failed
    session.settings.search_in = "videos"
    session.search("x")
    assert not session.music_failed


def test_playlists_and_albums_come_in_turns_with_the_id_that_opens_them(monkeypatch):
    cover = [
        {"url": "small", "width": 60},
        {"url": "good", "width": 226},
        {"url": "big", "width": 544},
    ]
    playlist = {"resultType": "playlist", "title": "Openings", "author": "Kid"}
    album = {"resultType": "album", "title": "Alpha", "artists": [{"name": "C418"}]}
    found = {
        "playlists": [
            playlist | {"browseId": "VLPL1", "thumbnails": cover},
            playlist | {"browseId": "VLPL2", "thumbnails": []},
        ],
        "albums": [album | {"playlistId": "OL1", "thumbnails": cover}],
    }

    class Music:
        def search(self, words, filter, limit):  # noqa: A002
            return found[filter]

    monkeypatch.setattr("m4a_music_sync.youtube.YTMusic", Music)
    assert YouTube().playlists("x") == [
        Playlist("PL1", "Openings", "Playlist · Kid", "good"),
        Playlist("OL1", "Alpha", "Álbum · C418", "good"),
        Playlist("PL2", "Openings", "Playlist · Kid"),
    ]


class FakeDownloads:
    """The part of YoutubeDL that a download uses. It counts the questions to YouTube."""

    asked, known_works = 0, True

    def __init__(self, options):
        self.audio = options.get("outtmpl", "").replace("%(ext)s", "m4a")

    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass

    def extract_info(self, url, download):
        FakeDownloads.asked += 1
        if download:
            self.save("asked again")
        return {"id": "abc"}

    def process_ie_result(self, info, download):
        if not self.known_works:
            raise DownloadError("HTTP Error 403: Forbidden")
        self.save("first answer")

    def save(self, text):
        with open(self.audio, "w") as file:
            file.write(text)


@pytest.mark.parametrize(
    ("known_works", "asked", "audio"), [(True, 1, "first answer"), (False, 2, "asked again")]
)
def test_download_asks_youtube_again_only_if_the_first_answer_fails(
    monkeypatch, tmp_path, known_works, asked, audio
):
    monkeypatch.setattr("m4a_music_sync.youtube.yt_dlp.YoutubeDL", FakeDownloads)
    monkeypatch.setattr(FakeDownloads, "asked", 0)
    monkeypatch.setattr(FakeDownloads, "known_works", known_works)
    youtube = YouTube()
    youtube.info("abc")
    file = youtube.download("abc", tmp_path, lambda fraction: None)
    assert (FakeDownloads.asked, file.read_text()) == (asked, audio)
