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


def save_song(youtube, video_id, song, music_folder):
    if not song.track:
        song = replace(song, track=next_track_number(music_folder / song.folder))
    with tempfile.TemporaryDirectory() as temp:
        audio = youtube.download(video_id, temp)
        cover = tagging.make_cover(song.cover_url, temp)
        tagging.write_tagged(audio, cover, song, music_folder / song.path)


def sync(
    url,
    youtube,
    music_folder,
    history,
    known,
    say=print,
    improve=improve_with_deezer,
    save=save_song,
):
    """`known` holds the song keys already owned. New songs are added to it."""
    result = Result()
    pending = [video for video in youtube.video_ids(url) if video not in history]
    for number, video_id in enumerate(pending, 1):
        name = video_id
        try:
            original = from_youtube(youtube.info(video_id))
            song = with_clean_names(improve(original))
            name = f"{song.artist} - {song.title}"
            if known & {original.key, song.key}:
                say(f"[{number}/{len(pending)}] Repetida: {name}")
                result.repeated.append(name)
            else:
                say(f"[{number}/{len(pending)}] Baixando: {name}")
                save(youtube, video_id, song, music_folder)
                known |= {original.key, song.key}
                result.new.append(name)
            history.add(video_id, name)
        except YouTubeBlocked:
            result.blocked = True
            break
        except (DownloadFailed, subprocess.CalledProcessError):
            say(f"[{number}/{len(pending)}] Falhou: {name}")
            result.failed.append(name)
    return result
