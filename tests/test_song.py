from concurrent.futures import ThreadPoolExecutor

from m4a_music_sync.song import Song, find_covers, find_names, from_youtube, improve_with_deezer


def test_topic_channel_is_the_artist():
    song = from_youtube({"title": "BLOODY STREAM", "channel": "Coda - Topic", "duration": 262})
    assert (song.artist, song.title) == ("Coda", "BLOODY STREAM")


def test_topic_channel_name_wins_over_the_artist_field():
    info = {"title": "awake", "channel": "Taku Iwasaki - Topic", "track": "awake"}
    assert from_youtube(info | {"artists": ["岩崎琢"]}).artist == "Taku Iwasaki"


def test_shared_channel_is_not_the_artist():
    info = {"title": "Blue Bird", "channel": "Release - Topic", "track": "Blue Bird"}
    assert from_youtube(info | {"artists": ["Beppe Caruana"]}).artist == "Beppe Caruana"


def test_artist_comes_from_the_video_title_without_the_noise():
    song = from_youtube({"title": "Dio - Holy Diver (Official Music Video)", "channel": "RHINO"})
    assert (song.artist, song.title) == ("Dio", "Holy Diver")


def fake_deezer(duration):
    def deezer(path, **params):
        if path == "search":
            album = {"title": "Bloody Stream", "cover_xl": "http://cover"}
            hit = {"id": 7, "title": "Bloody Stream", "artist": {"name": "Coda"}}
            return {"data": [hit | {"album": album, "duration": duration}]}
        return {"track_position": 3}

    return deezer


def test_deezer_match_gives_album_cover_and_track():
    song = improve_with_deezer(Song("CODA", "BLOODY STREAM", "CODA", 262), fake_deezer(260))
    assert song.path == "Coda/Bloody Stream/Coda - Bloody Stream.m4a"
    assert song.cover_url == "http://cover"


def test_deezer_song_with_another_duration_is_ignored():
    song = Song("CODA", "BLOODY STREAM", "CODA", 262)
    assert improve_with_deezer(song, fake_deezer(90)) == song


def test_video_called_title_then_artist_is_corrected_with_deezer():
    song = improve_with_deezer(
        Song("Bloody Stream", "Coda", "Bloody Stream", 262), fake_deezer(260)
    )
    assert (song.artist, song.title) == ("Coda", "Bloody Stream")


def test_title_and_artist_are_not_swapped_when_the_duration_is_different():
    song = Song("Bloody Stream", "Coda", "Bloody Stream", 262)
    assert improve_with_deezer(song, fake_deezer(90)) == song


def test_search_for_the_right_names_ignores_the_words_in_brackets():
    hit = {
        "id": 1,
        "title": "Tom Sawyer",
        "artist": {"name": "Rush"},
        "album": {"title": "Moving Pictures", "cover_xl": "https://x/xl.jpg"},
        "duration": 276,
    }
    asked = []

    def deezer(path, **params):
        if path != "search":
            return {"track_position": 1}
        asked.append(params["q"])
        return {"data": [hit] if "AMV" not in params["q"] else []}

    found = find_names("rush tom sawer (HD) [AMV]", ThreadPoolExecutor, deezer)
    assert asked == ["rush tom sawer [AMV]", "rush tom sawer  "]
    song = Song("Rush", "Tom Sawyer", "Moving Pictures", 276, "https://x/xl.jpg", 1)
    assert found == [(song, b"")]


def test_covers_come_from_both_places_without_repetition(monkeypatch):
    monkeypatch.setattr("m4a_music_sync.song._picture", lambda url: url.encode())
    albums = [{"cover_xl": f"d{n}-xl", "cover_medium": f"d{n}"} for n in (1, 1, 2)]
    art = "https://a/100x100bb.jpg"
    covers = find_covers(
        "rush",
        ThreadPoolExecutor,
        deezer=lambda *_, **__: {"data": [{"album": album} for album in albums]},
        itunes=lambda **_: {"results": [{"artworkUrl100": art}, {}]},
    )
    assert covers == [
        ("d1-xl", b"d1"),
        ("https://a/1000x1000bb.jpg", b"https://a/200x200bb.jpg"),
        ("d2-xl", b"d2"),
    ]


def test_one_place_without_an_answer_leaves_the_covers_of_the_other(monkeypatch):
    monkeypatch.setattr("m4a_music_sync.song._picture", lambda url: b"x")
    hit = {"artworkUrl100": "https://a/100x100bb.jpg"}
    covers = find_covers(
        "rush", ThreadPoolExecutor, lambda *_, **__: {}, lambda **_: {"results": [hit]}
    )
    assert covers == [("https://a/1000x1000bb.jpg", b"x")]
