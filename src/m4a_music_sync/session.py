"""One user's songs, lists and player: what the terminal and the window share."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from m4a_music_sync.library import find_song, songs_in
from m4a_music_sync.naming import song_keys
from m4a_music_sync.player import copy_songs, find_player
from m4a_music_sync.settings import settings_file
from m4a_music_sync.song import from_youtube, improve_with_deezer, with_clean_names
from m4a_music_sync.storage import JsonList, VideoHistory
from m4a_music_sync.sync import sync
from m4a_music_sync.youtube import YouTube


def preview(video):
    return with_clean_names(improve_with_deezer(from_youtube(video)))


class Session:
    def __init__(self, settings, folder):
        self.settings, self.settings_path = settings, settings_file(folder)
        self.to_copy = JsonList(Path(folder) / "to-copy.json")
        self.history = VideoHistory(Path(folder) / "history.json")
        # The last songs seen on the player, to find repeated songs when it is not connected.
        self.on_player = JsonList(Path(folder) / "on-player.json")

    def player(self):
        """The songs folder of the connected player, or None."""
        return find_player(self.settings.player_folder, self.settings.player_label)

    def search(self, words):
        """Video id, YouTube title and song of each result, with the song as a download names it."""
        videos = YouTube(self.settings.browser).search(words)
        with ThreadPoolExecutor(max_workers=4) as pool:
            songs = pool.map(preview, videos)
            return [
                (video["id"], video["title"], song)
                for video, song in zip(videos, songs, strict=True)
            ]

    def playlist(self, link):
        """The same as `search`, with the names of YouTube. A long playlist would need too many
        requests to Deezer, and the download asks Deezer anyway.
        """
        videos = YouTube(self.settings.browser).videos(link)
        # A private or deleted video stays in the playlist without a duration.
        return [
            (video["id"], video["title"], with_clean_names(from_youtube(video)))
            for video in videos
            if video.get("duration")
        ]

    def sound_address(self, video_id):
        """Address of the sound on YouTube, to play it without a download."""
        return YouTube(self.settings.browser).info(video_id)["url"]

    def download(self, link, **events):
        """Download the new songs of a link. `events` are the callbacks of `sync`."""
        if not self.settings.music_folder:
            # The user can choose another folder later, and the songs of this one must stay known.
            self.settings.music_folder = str(self.settings.music_path)
            self.settings.save(self.settings_path)
        if player := self.player():
            self.on_player.replace(sorted(songs_in(player)))
        owned = map(songs_in, self.settings.owned_paths)
        return sync(
            link,
            YouTube(self.settings.browser),
            self.settings.music_path,
            self.history,
            set().union(*owned, map(tuple, self.on_player.items)),
            on_saved=lambda song: self.to_copy.add(song.path),
            **events,
        )

    def copy(self, player, report):
        return copy_songs(self.to_copy, self.settings.owned_paths, player, report)

    def file_of(self, video_id, song_path, keys):
        """The file on the PC with this path, or else with the same song. None without a file."""
        artist, _, title = self.history.videos.get(video_id, "").partition(" - ")
        keys = keys | song_keys(artist, title) if title else keys
        places = [folder / song_path for folder in self.settings.owned_paths]
        exact = next((place for place in places if place.is_file()), None)
        return exact or find_song(self.settings.owned_paths, keys)
