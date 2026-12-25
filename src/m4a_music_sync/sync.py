"""Download the new songs of a link into the music folder."""

import subprocess
import tempfile
from dataclasses import dataclass, field

from m4a_music_sync import tagging
from m4a_music_sync.song import from_youtube, improve_with_deezer, with_clean_names
from m4a_music_sync.states import Stage, State
from m4a_music_sync.youtube import DownloadFailed, YouTubeBlocked


@dataclass
class Result:
    new: list = field(default_factory=list)
    repeated: list = field(default_factory=list)
    failed: list = field(default_factory=list)
    blocked: bool = False


def save_song(youtube, video_id, song, music_folder, on_fraction):
    with tempfile.TemporaryDirectory() as temp:
        audio = youtube.download(video_id, temp, on_fraction)
        on_fraction(1)
        cover = tagging.make_cover(song.cover_url, temp)
        tagging.write_tagged(audio, cover, song, music_folder / song.path)
    return song


def sync(
    url,
    youtube,
    music_folder,
    history,
    known,
    on_saved=lambda song: None,
    report=lambda stage, song, done, total: None,
    on_song=lambda video_id, song, state, fraction=0: None,
    cancelled=lambda: False,
    improve=improve_with_deezer,
    save=save_song,
):
    """`known` holds the song keys already owned.

    `report` receives the `Stage`, the song name, the songs done (with fractions) and the total.
    `on_song` receives the `State` of a song at each change. The song is None if unknown.
    `cancelled` is asked before each song.
    """
    result = Result()
    songs = _find_new_songs(
        url, youtube, history, known, report, on_song, cancelled, improve, result
    )
    total = len(songs)
    report(Stage.DOWNLOAD, "", 0, total)
    report(Stage.PROCESS, "", 0, total)
    for number, (video_id, song) in enumerate(songs):
        if cancelled():
            break

        def on_fraction(fraction, video_id=video_id, song=song, number=number):
            report(Stage.DOWNLOAD, song.name, number + fraction, total)
            state = State.PROCESSING if fraction == 1 else State.DOWNLOADING
            on_song(video_id, song, state, fraction)
            if fraction == 1:
                report(Stage.PROCESS, song.name, number, total)

        on_fraction(0)
        try:
            saved = save(youtube, video_id, song, music_folder, on_fraction)
            on_saved(saved)
            on_song(video_id, saved, State.READY)
            history.add(video_id, song.name)
            result.new.append(song.name)
        except YouTubeBlocked:
            result.blocked = True
            break
        except (DownloadFailed, subprocess.CalledProcessError):
            result.failed.append(song.name)
            on_song(video_id, song, State.FAILED)
        report(Stage.DOWNLOAD, "", number + 1, total)
        report(Stage.PROCESS, "", number + 1, total)
    return result


def _find_new_songs(url, youtube, history, known, report, on_song, cancelled, improve, result):
    report(Stage.SEARCH, "", 0, 1)
    videos = [video for video in youtube.videos(url) if video["id"] not in history]
    seen, songs = set(known), []
    for number, video in enumerate(videos):
        if cancelled():
            return []
        video_id = video["id"]
        # The playlist already has title and channel, so a repeated song needs no request.
        if video.get("title") and seen & (listed := from_youtube(video)).keys:
            history.add(video_id, listed.name)
            result.repeated.append(listed.name)
            on_song(video_id, listed, State.REPEATED)
            continue
        try:
            original = from_youtube(youtube.info(video_id))
        except YouTubeBlocked:
            result.blocked = True
            return songs
        except DownloadFailed:
            result.failed.append(f"https://youtu.be/{video_id}")
            on_song(video_id, from_youtube(video) if video.get("title") else None, State.FAILED)
        else:
            song = with_clean_names(improve(original))
            keys = original.keys | song.keys
            if seen & keys:
                history.add(video_id, song.name)
                result.repeated.append(song.name)
                on_song(video_id, song, State.REPEATED)
            else:
                songs.append((video_id, song))
                on_song(video_id, song, State.WAITING)
            seen |= keys
            report(Stage.SEARCH, song.name, number, len(videos))
    report(Stage.SEARCH, "", len(videos), len(videos))
    return songs
