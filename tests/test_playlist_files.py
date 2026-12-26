"""The .m3u files of the player."""

import pytest

from m4a_music_sync.playlists import change_playlist, read_playlists, song_id

OLD = (
    "#EXTM3U\r\n#EXTINF:-1,Awake\r\nMusic\\Taku\\OST\\Taku - Awake.m4a\r\n"
    "#EXTINF:-1,Ação\r\nMusic\\Banda\\Disco\\Banda - Ação.m4a\r\n"
).encode()
AWAKE, NEW = "Taku/OST/Taku - Awake.m4a", "Coda/Great Days/Coda - Great Days.m4a"


@pytest.fixture
def songs(tmp_path):
    folder = tmp_path / "M2" / "Music"
    folder.mkdir(parents=True)
    (tmp_path / "M2" / "Jojo.m3u").write_bytes(OLD)
    return folder


def change(songs, name, path, inside):
    backups = songs.parent.parent / "backups"
    change_playlist(songs, name, path, path.split(" - ")[1][:-4], inside, backups)


def content(songs, name="Jojo"):
    return (songs.parent / f"{name}.m3u").read_bytes()


def test_playlists_of_the_player_are_read(songs):
    (songs.parent / "._Jojo.m3u").write_text("a file of macOS")
    assert read_playlists(songs) == {
        "Jojo": [song_id(AWAKE), song_id("Banda/Disco/Banda - Ação.m4a")]
    }


def test_a_new_song_goes_to_the_end_and_the_rest_stays_the_same(songs):
    change(songs, "Jojo", NEW, inside=True)
    added = "#EXTINF:-1,Great Days\r\nMusic\\Coda\\Great Days\\Coda - Great Days.m4a\r\n"
    assert content(songs) == OLD + added.encode()
    change(songs, "Jojo", NEW, inside=True)
    assert content(songs) == OLD + added.encode()
    change(songs, "Jojo", NEW, inside=False)
    assert content(songs) == OLD


def test_removed_song_leaves_with_its_title_line(songs):
    change(songs, "Jojo", AWAKE.upper().replace("AWAKE.M4A", "Awake.m4a"), inside=False)
    assert b"Awake" not in content(songs)
    assert read_playlists(songs) == {"Jojo": [song_id("Banda/Disco/Banda - Ação.m4a")]}


def test_new_playlist_has_the_format_of_the_player(songs):
    change(songs, "Treino", NEW, inside=True)
    expected = (
        "#EXTM3U\r\n#EXTINF:-1,Great Days\r\nMusic\\Coda\\Great Days\\Coda - Great Days.m4a\r\n"
    )
    assert content(songs, "Treino") == expected.encode()


def test_backup_has_the_playlist_before_the_first_change(songs, tmp_path):
    change(songs, "Jojo", NEW, inside=True)
    change(songs, "Jojo", AWAKE, inside=False)
    assert (tmp_path / "backups" / "Jojo.m3u").read_bytes() == OLD


def test_old_encoding_and_missing_last_line_end_are_kept(songs):
    old = "#EXTM3U\r\nMusic\\A\\B\\A - Ação.m4a".encode("cp1252")
    (songs.parent / "Jojo.m3u").write_bytes(old)
    change(songs, "Jojo", NEW, inside=True)
    assert content(songs).startswith(old + b"\r\n#EXTINF")


def test_failed_write_keeps_the_playlist(songs, monkeypatch):
    def full(_):
        raise OSError("No space left on device")

    monkeypatch.setattr("os.fsync", full)
    with pytest.raises(OSError, match="No space"):
        change(songs, "Jojo", NEW, inside=True)
    assert content(songs) == OLD


def test_player_without_a_music_folder(tmp_path):
    change_playlist(tmp_path, "Jojo", NEW, "Great Days", True, tmp_path / "backups")
    assert (
        (tmp_path / "Jojo.m3u")
        .read_bytes()
        .endswith(b"\r\nCoda\\Great Days\\Coda - Great Days.m4a\r\n")
    )
    assert read_playlists(tmp_path) == {"Jojo": [song_id(NEW)]}
