"""Download the new songs of a link into the music folder."""

import subprocess
import tempfile
from dataclasses import dataclass, field, replace

from m4a_music_sync import tagging
from m4a_music_sync.library import next_track_number
from m4a_music_sync.song import from_youtube, improve_with_deezer, with_clean_names
from m4a_music_sync.youtube import DownloadFailed, YouTubeBlocked


@dataclass
class Result:
    new: list = field(default_factory=list)
    repeated: list = field(default_factory=list)
    failed: list = field(default_factory=list)
    blocked: bool = False


def save_song(youtube, video_id, song, music_folder, on_fraction):
    if not song.track:
        song = replace(song, track=next_track_number(music_folder / song.folder))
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
    improve=improve_with_deezer,
    save=save_song,
):
    """`known` holds the song keys already owned.

    `report` receives the stage ("search", "download" or "process"), the song name,
    the songs done (with fractions) and the total.
    """
    result = Result()
    songs = _find_new_songs(url, youtube, history, known, report, improve, result)
    total = len(songs)
    report("download", "", 0, total)
    report("process", "", 0, total)
    for number, (video_id, song) in enumerate(songs):

        def on_fraction(fraction, name=song.name, number=number):
            report("download", name, number + fraction, total)
            if fraction == 1:
                report("process", name, number, total)

        on_fraction(0)
        try:
            on_saved(save(youtube, video_id, song, music_folder, on_fraction))
            history.add(video_id, song.name)
            result.new.append(song.name)
        except YouTubeBlocked:
            result.blocked = True
            break
        except (DownloadFailed, subprocess.CalledProcessError):
            result.failed.append(song.name)
        report("download", "", number + 1, total)
        report("process", "", number + 1, total)
    return result


def _find_new_songs(url, youtube, history, known, report, improve, result):
    report("search", "", 0, 1)
    videos = [video for video in youtube.videos(url) if video["id"] not in history]
    seen, songs = set(known), []
    for number, video in enumerate(videos):
        video_id = video["id"]
        # The playlist already has title and channel, so a repeated song needs no request.
        if video.get("title") and seen & (listed := from_youtube(video)).keys:
            history.add(video_id, listed.name)
            result.repeated.append(listed.name)
            continue
        try:
            original = from_youtube(youtube.info(video_id))
        except YouTubeBlocked:
            result.blocked = True
            return songs
        except DownloadFailed:
            result.failed.append(f"https://youtu.be/{video_id}")
        else:
            song = with_clean_names(improve(original))
            keys = original.keys | song.keys
            if seen & keys:
                history.add(video_id, song.name)
                result.repeated.append(song.name)
            else:
                songs.append((video_id, song))
            seen |= keys
            report("search", song.name, number, len(videos))
    report("search", "", len(videos), len(videos))
    return songs
