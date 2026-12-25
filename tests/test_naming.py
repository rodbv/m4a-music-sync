from pathlib import PurePath

import pytest

from m4a_music_sync.naming import file_name, key, names_in, song_keys, song_path, title_case


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("BLOODY STREAM", "Bloody Stream"),
        ("il vento d'oro", "Il Vento D'oro"),
        ("JOJO SONO CHINO SADAME", "JoJo Sono Chino Sadame"),
        ("Theme of Stone Ocean", "Theme of Stone Ocean"),
        ("T.N.T.", "T.N.T."),
        ("裏切り者のレクイエム", "裏切り者のレクイエム"),
    ],
)
def test_title_case(text, expected):
    assert title_case(text) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [("AC/DC", "AC_DC"), ("..", "_"), ("Who?", "Who_"), ("CON", "_CON"), ("Etc. ", "Etc")],
)
def test_file_name_is_accepted_by_fat_and_windows(text, expected):
    assert file_name(text) == expected


def test_different_japanese_titles_have_different_keys():
    assert key("スターダストクルセイダース") != key("裏切り者のレクイエム") != ""


def test_remaster_is_the_same_song_and_live_is_not():
    assert key("Hells Bells (Remastered 2020)") == key("Hells Bells")
    assert key("Hells Bells (Live)") != key("Hells Bells")


def test_song_keys_from_a_file_name_equal_the_keys_from_the_tags():
    assert song_keys("AC_DC", "Who Made Who_") == song_keys("AC/DC", "Who made who?")


def test_one_artist_in_common_is_enough_to_be_the_same_song():
    on_player = song_keys("Karen Aoki, ハセガワダイスケ", "Great Days")
    assert on_player & song_keys("Karen Aoki / Daisuke Hasegawa", "Great Days")
    assert not on_player & song_keys("Daisuke Hasegawa", "Great Days")


def test_song_in_a_folder_with_other_capitals_keeps_its_names():
    path = "QUEEN/Jazz/Queen - Bohemian Rhapsody.m4a"
    assert names_in(path) == ("QUEEN", "Bohemian Rhapsody")


@pytest.mark.parametrize(("artist", "title"), [("あ" * 16, "い" * 70), ("あ" * 100, "い" * 100)])
def test_long_japanese_names_fit_in_a_linux_file_name(artist, title):
    path = PurePath(song_path(artist, title, title)).with_suffix(".part")
    assert max(len(part.encode()) for part in path.parts) <= 255
    assert names_in(path)[1].startswith("い" * 40)
