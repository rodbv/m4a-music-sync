"""Find the YouTube video or playlist in a text that somebody pasted."""

import base64
import binascii
import re
from urllib.parse import parse_qs, urlparse

YOUTUBE = {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com", "youtu.be"}
GOOGLE = re.compile(r"(www\.)?google\.(com?\.)?[a-z]{2,3}")
URL = re.compile(r"https?://\S+")
URL_WITHOUT_SCHEME = re.compile(r"(?:(?:www|m|music)\.)?(?:youtube\.com|youtu\.be)/\S+")
VIDEO_ID = re.compile(r"[\w-]{11}", re.ASCII)


def video_link(video_id):
    return f"https://www.youtube.com/watch?v={video_id}"


def clean_link(text):
    """A plain link to the video or playlist in the text, or None.

    A video inside a playlist means the video. A Google result that shows a video means that video.
    """
    url = _url_in(text)
    if url and GOOGLE.fullmatch(url.hostname or ""):
        url = _url_behind_google(url)
    if not url or url.hostname not in YOUTUBE:
        return None
    if video_id := _video_id(url):
        return video_link(video_id)
    if playlist_id := _parameter(url.query, "list"):
        return f"https://www.youtube.com/playlist?list={playlist_id}"
    is_page = url.path in ("", "/", "/watch", "/results", "/playlist")
    return None if is_page else url.geturl()


def clean_playlist_link(text):
    """Same as `clean_link`, but a video inside a playlist means the playlist."""
    url = _url_in(text)
    playlist_id = url and url.hostname in YOUTUBE and _parameter(url.query, "list")
    # YouTube makes the lists with RD for each viewer, so they have no page of their own.
    if playlist_id and not playlist_id.startswith("RD"):
        return f"https://www.youtube.com/playlist?list={playlist_id}"
    link = clean_link(text)
    return None if link and video_id_in(link) else link


def words_to_search(text):
    """The song name in the text, or None when the text is a link to something else.

    The address of a results page of Google or YouTube gives the words of that search.
    """
    url = _url_in(text)
    if not url:
        return text.strip() or None
    if GOOGLE.fullmatch(url.hostname or ""):
        return _parameter(url.query, "q") or None
    if url.hostname in YOUTUBE:
        return _parameter(url.query, "search_query") or None
    return None


def video_id_in(link):
    """The id of a link to one video, or None. The playlist part of the link is ignored."""
    return _video_id(urlparse(link))


def _url_in(text):
    if match := URL.search(text):
        address = match[0]
    elif match := URL_WITHOUT_SCHEME.search(text):
        address = f"https://{match[0]}"
    else:
        return None
    try:
        return urlparse(address)
    except ValueError:
        return None


def _url_behind_google(url):
    if url.path == "/url":
        return _url_in(_parameter(url.query, "q") or _parameter(url.query, "url"))
    if video_id := _video_open_in_google(url.fragment):
        return urlparse(f"https://youtu.be/{video_id}")
    return None


def _video_open_in_google(fragment):
    """Google writes the video that is open on the results page after the # of the address."""
    if match := re.search(r"vid:([\w-]{11})", _parameter(fragment, "vld"), re.ASCII):
        return match[1]
    data = _parameter(fragment, "sv").replace(" ", "+").rstrip("=")
    try:
        data = base64.b64decode(data + "=" * (-len(data) % 4), altchars=b"-_")
    except (binascii.Error, ValueError):
        return None
    # Protocol buffer: field 2, 11 bytes long.
    match = re.search(rb"\x12\x0b([\w-]{11})", data)
    return match[1].decode() if match else None


def _video_id(url):
    parts = url.path.strip("/").split("/")
    if url.hostname == "youtu.be":
        video_id = parts[0]
    elif len(parts) == 2 and parts[0] in ("shorts", "live", "embed"):
        video_id = parts[1]
    else:
        video_id = _parameter(url.query, "v")
    return video_id if VIDEO_ID.fullmatch(video_id) else None


def _parameter(query, name):
    return parse_qs(query).get(name, [""])[0]
