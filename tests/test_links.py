import pytest

from m4a_music_sync.links import clean_link, clean_playlist_link, words_to_search

VIDEO = "https://www.youtube.com/watch?v=xwTPvcPYaOo"
PLAYLIST = "https://www.youtube.com/playlist?list=PL1"
GOOGLE = "https://www.google.com/search?q=the+chain+fleetwod+youtube&ie=UTF-8"
OPEN_VIDEO = "#sv=CAUSGQoIMzYyYjQ1NGISC3h3VFB2Y1BZYU9vGAAgleePpQZSAggB"


@pytest.mark.parametrize(
    "text",
    [
        VIDEO,
        f"  {VIDEO}&list=PL1&index=3&pp=abc  ",
        "https://youtu.be/xwTPvcPYaOo?si=abc&t=30",
        "youtu.be/xwTPvcPYaOo",
        "www.youtube.com/watch?v=xwTPvcPYaOo",
        "https://music.youtube.com/watch?v=xwTPvcPYaOo&si=abc",
        "https://m.youtube.com/watch?v=xwTPvcPYaOo",
        "https://www.youtube.com/shorts/xwTPvcPYaOo?feature=share",
        "olha essa https://youtu.be/xwTPvcPYaOo muito boa",
        GOOGLE + OPEN_VIDEO,
        GOOGLE.replace("google.com", "google.pt") + OPEN_VIDEO,
        GOOGLE + "#fpstate=ive&vld=cid:1a2b3c4d,vid:xwTPvcPYaOo,st:0",
        "https://www.google.com.br/url?sa=t&url=https%3A%2F%2Fwww.youtube.com%2Fwatch%3Fv%3DxwTPvcPYaOo",
    ],
)
def test_pasted_text_becomes_a_plain_link_to_the_video(text):
    assert clean_link(text) == VIDEO


def test_playlist_link_loses_the_extra_parameters():
    assert clean_link(f"{PLAYLIST}&si=abc") == PLAYLIST


@pytest.mark.parametrize(
    "text",
    [
        "",
        "bloody stream",
        "https://youtube.com.evil.example/watch?v=xwTPvcPYaOo",
        "https://google.com.evil.example/search?q=a" + OPEN_VIDEO,
        "https://www.youtube.com/",
        "https://www.youtube.com/watch?v=short",
        "https://[broken",
        GOOGLE,
        GOOGLE + "#sv=not-base64",
    ],
)
def test_text_without_a_video_or_playlist_gives_none(text):
    assert clean_link(text) is None


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (f"{VIDEO}&list=PL1", PLAYLIST),
        (f"{PLAYLIST}&si=abc", PLAYLIST),
        (VIDEO, None),
        (f"{VIDEO}&list=RDxwTPvcPYaOo", None),
    ],
)
def test_playlist_field_takes_the_playlist_and_refuses_a_single_video(text, expected):
    assert clean_playlist_link(text) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (" the chain fleetwod ", "the chain fleetwod"),
        (GOOGLE, "the chain fleetwod youtube"),
        ("https://www.youtube.com/results?search_query=great+days", "great days"),
        ("https://open.spotify.com/track/1", None),
        ("https://www.youtube.com/", None),
        ("  ", None),
    ],
)
def test_text_or_results_page_gives_the_words_and_other_links_none(text, expected):
    assert words_to_search(text) == expected
