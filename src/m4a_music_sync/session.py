"""One user's songs, lists and player: all the work that the window asks for."""

import subprocess
from concurrent.futures import ThreadPoolExecutor
from contextlib import suppress
from pathlib import Path

from m4a_music_sync.editing import SongExists, delete_song, edit_song, restore_song
from m4a_music_sync.library import find_song, songs_in
from m4a_music_sync.naming import song_keys
from m4a_music_sync.player import copy_songs, find_player
from m4a_music_sync.settings import settings_file
from m4a_music_sync.song import from_youtube, improve_with_deezer, with_clean_names
from m4a_music_sync.states import SearchIn
from m4a_music_sync.storage import JsonList, VideoHistory
from m4a_music_sync.sync import sync
from m4a_music_sync.youtube import DownloadFailed, YouTube


def preview(video):
    return with_clean_names(improve_with_deezer(from_youtube(video)))


class Session:
    def __init__(self, settings, folder):
        self.settings, self.settings_path = settings, settings_file(folder)
        self.to_copy = JsonList(Path(folder) / "to-copy.json")
        self.history = VideoHistory(Path(folder) / "history.json")
        # The last songs seen on the player, to find repeated songs when it is not connected.
        self.on_player = JsonList(Path(folder) / "on-player.json")

        self.playlist_backups = Path(folder) / "playlist-backups"
        self.deleted_songs = Path(folder) / "deleted-songs"
        self.song_backups = Path(folder) / "song-backups"
        self.music_failed = False  # The last search gave videos instead of songs.

    def player(self):
        """The songs folder of the connected player, or None."""
        return find_player(self.settings.player_folder, self.settings.player_label)

    def search(self, words):
        """Video id, YouTube title and song of each result, with the song as a download names it."""
        videos = self._find(words)
        with ThreadPoolExecutor(max_workers=4) as pool:
            songs = pool.map(preview, videos)
            return [
                (video["id"], video["title"], song)
                for video, song in zip(videos, songs, strict=True)
            ]

    def _find(self, words):
        youtube = YouTube(self.settings.browser)
        self.music_failed = False
        if self.settings.search_in == SearchIn.SONGS:
            try:
                return youtube.songs(words)
            except DownloadFailed:
                self.music_failed = True
        return youtube.search(words)

    def playlists(self, words):
        return YouTube(self.settings.browser).playlists(words)

    def playlist(self, playlist_id):
        """The songs, as in `search`, and the ids of the ones that the user already has.

        The names are those of YouTube. A long playlist would need too many requests to
        Deezer, and the download asks Deezer anyway.
        """
        videos = YouTube(self.settings.browser).playlist(playlist_id)
        # A private or deleted video stays in the playlist without a duration.
        songs = [
            (video["id"], video["title"], with_clean_names(from_youtube(video)))
            for video in videos
            if video.get("duration")
        ]
        player = self.player()
        owned = self._owned_keys() | (songs_in(player) if player else set())
        known = {
            video_id for video_id, _, song in songs if video_id in self.history or owned & song.keys
        }
        return songs, known

    def _owned_keys(self):
        """Keys of the songs on the PC, and of the last ones seen on the player."""
        on_pc = map(songs_in, self.settings.owned_paths)
        return set().union(*on_pc, map(tuple, self.on_player.items))

    def sound_address(self, video_id):
        """Address of the sound on YouTube, to play it without a download."""
        return YouTube(self.settings.browser).info(video_id)["url"]

    def download(self, video_id, **events):
        """Download the song of a video, if it is new. `events` are the callbacks of `sync`."""
        if not self.settings.music_folder:
            # The user can choose another folder later, and the songs of this one must stay known.
            self.settings.music_folder = str(self.settings.music_path)
            self.settings.save(self.settings_path)
        if player := self.player():
            self.on_player.replace(sorted(songs_in(player)))
        return sync(
            video_id,
            YouTube(self.settings.browser),
            self.settings.music_path,
            self.history,
            self._owned_keys(),
            on_saved=lambda song: self.to_copy.add(song.path),
            **events,
        )

    def copy(self, player, report):
        return copy_songs(self.to_copy, self.settings.owned_paths, player, report)

    def edit_song(self, player, path, song):
        """Correct a song of the player, and the same file on the PC."""
        backups = self.song_backups, self.playlist_backups
        edit_song(player, path, song, *backups)
        if (self.settings.music_path / path).is_file():
            # The player has the correct song already, so a problem on the PC is no failure.
            with suppress(OSError, SongExists, subprocess.SubprocessError):
                edit_song(self.settings.music_path, path, song, *backups)

    def delete_song(self, player, path):
        """The song leaves the player. Its file in the music folder of the PC stays."""
        delete_song(player, path, self.deleted_songs, self.playlist_backups)

    def restore_song(self, player, path):
        restore_song(player, path, self.deleted_songs)

    def file_of(self, video_id, song_path, keys):
        """The file on the PC with this path, or else with the same song. None without a file."""
        artist, _, title = self.history.videos.get(video_id, "").partition(" - ")
        keys = keys | song_keys(artist, title) if title else keys
        places = [folder / song_path for folder in self.settings.owned_paths]
        exact = next((place for place in places if place.is_file()), None)
        return exact or find_song(self.settings.owned_paths, keys)
