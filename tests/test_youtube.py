import pytest

from m4a_music_sync.youtube import YouTube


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
