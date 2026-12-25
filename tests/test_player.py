from pathlib import Path

import pytest

from m4a_music_sync.player import JsonList, copy_songs, find_player

SONG = "Coda/Great Days/01 - Great Days.m4a"


def add_file(folder, name, content="audio"):
    path = folder / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)


@pytest.fixture
def pc(tmp_path):
    add_file(tmp_path / "pc", SONG)
    return tmp_path / "pc"


@pytest.fixture
def to_copy(tmp_path):
    songs = JsonList(tmp_path / "to-copy.json")
    songs.add(SONG)
    return songs


def test_waiting_song_is_copied_once(pc, to_copy, tmp_path):
    player = tmp_path / "player"
    player.mkdir()
    assert copy_songs(to_copy, [pc], player) == 1
    assert (player / SONG).read_text() == "audio"
    assert JsonList(to_copy.path).items == []


def test_progress_counts_the_bytes_of_all_waiting_songs(pc, to_copy, tmp_path):
    add_file(pc, "Batta/Chase/01 - Chase.m4a", "12345678")
    to_copy.add("Batta/Chase/01 - Chase.m4a")
    reports = []
    copy_songs(to_copy, [pc], tmp_path / "player", lambda *report: reports.append(report))
    assert reports == [(SONG, 5, 13), ("Batta/Chase/01 - Chase.m4a", 13, 13)]


def test_song_on_the_player_in_another_album_is_not_copied(pc, to_copy, tmp_path):
    player = tmp_path / "player"
    add_file(player, "Coda/Anthology/07 - Great Days.m4a")
    assert copy_songs(to_copy, [pc], player) == 0
    assert not (player / SONG).exists()


def test_song_keeps_waiting_when_the_copy_fails(pc, to_copy, tmp_path, monkeypatch):
    def full(_):
        raise OSError("No space left on device")

    monkeypatch.setattr("os.fsync", full)
    with pytest.raises(OSError, match="No space"):
        copy_songs(to_copy, [pc], tmp_path / "player")
    assert JsonList(to_copy.path).items == [SONG]
    assert not list((tmp_path / "player").rglob("*.*"))


def test_player_is_found_by_its_label_when_the_drive_changes(tmp_path):
    old = Path(tmp_path.anchor) / "Music-that-moved"
    new_drive = tmp_path / "F"
    (new_drive / "Music-that-moved").mkdir(parents=True)
    labels = {new_drive: "M2"}
    found = find_player(old, "M2", lambda path: labels.get(path, "OTHER"), lambda: [new_drive])
    assert found == new_drive / "Music-that-moved"


def test_another_drive_at_the_same_path_is_not_the_player(tmp_path):
    assert find_player(tmp_path, "M2", lambda _: "OTHER", list) is None


def test_waiting_song_in_the_old_music_folder_is_copied(pc, to_copy, tmp_path):
    assert copy_songs(to_copy, [tmp_path / "new", pc], tmp_path / "player") == 1
    assert (tmp_path / "player" / SONG).exists()


def test_song_added_by_another_window_stays_in_the_list(to_copy):
    other = JsonList(to_copy.path)
    other.add("second")
    to_copy.add("third")
    assert JsonList(to_copy.path).items == [SONG, "second", "third"]


def test_song_waits_while_its_music_folder_is_not_available(to_copy, tmp_path):
    (tmp_path / "new").mkdir()
    folders = [tmp_path / "new", tmp_path / "unplugged"]
    assert copy_songs(to_copy, folders, tmp_path / "player") == 0
    assert to_copy.items == [SONG]


def test_deleted_song_leaves_the_list(to_copy, tmp_path):
    (tmp_path / "new").mkdir()
    assert copy_songs(to_copy, [tmp_path / "new"], tmp_path / "player") == 0
    assert to_copy.items == []


def test_unknown_label_accepts_the_drive_at_the_player_folder(tmp_path):
    assert find_player(tmp_path, None, lambda _: "Windows", list) == tmp_path


def test_player_without_a_label_is_not_a_drive_with_one(tmp_path):
    assert find_player(tmp_path, "", lambda _: "OTHER", list) is None
