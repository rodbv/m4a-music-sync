"""Download a song that the user does not have into the music folder."""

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


def sync(
    video_id,
    youtube,
    music_folder,
    history,
    known,
    on_saved=lambda song: None,
    report=lambda stage, fraction: None,
    on_song=lambda video_id, song, state, fraction=0: None,
    cancelled=lambda: False,
    improve=improve_with_deezer,
    save=save_song,
):
    """`known` holds the song keys already owned.

    `report` receives the `Stage` and the part of it that is done, from 0 to 1.
    `on_song` receives the `State` of the song at each change. The song is None if unknown.
    `cancelled` is asked before the download.
    """
    result = Result()
    if video_id in history:
        return result
    song = None

    def on_fraction(fraction):
        report(Stage.DOWNLOAD, fraction)
        on_song(video_id, song, State.PROCESSING if fraction == 1 else State.DOWNLOADING, fraction)

    try:
        original = from_youtube(youtube.info(video_id))
        song = with_clean_names(improve(original))
        report(Stage.SEARCH, 1)
        if known & (original.keys | song.keys):
            history.add(video_id, song.name)
            result.repeated.append(song.name)
            on_song(video_id, song, State.REPEATED)
        elif not cancelled():
            on_fraction(0)
            save(youtube, video_id, song, music_folder, on_fraction)
            on_saved(song)
            report(Stage.PROCESS, 1)
            on_song(video_id, song, State.READY)
            history.add(video_id, song.name)
            result.new.append(song.name)
    except YouTubeBlocked:
        result.blocked = True
    except (DownloadFailed, subprocess.CalledProcessError):
        result.failed.append(song.name if song else video_id)
        on_song(video_id, song, State.FAILED)
    return result
