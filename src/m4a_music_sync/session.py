"""One user's songs, lists and player: what the terminal and the window share."""

from pathlib import Path

from m4a_music_sync.library import VideoHistory, songs_in
from m4a_music_sync.player import JsonList, copy_songs, find_player
from m4a_music_sync.song import from_youtube
from m4a_music_sync.sync import sync
from m4a_music_sync.youtube import YouTube


class Session:
    def __init__(self, settings, folder):
        self.settings = settings
        self.to_copy = JsonList(Path(folder) / "to-copy.json")
        self.history = VideoHistory(Path(folder) / "history.json")
        # The last songs seen on the player, to find repeated songs when it is not connected.
        self.on_player = JsonList(Path(folder) / "on-player.json")

    def player(self):
        """The songs folder of the connected player, or None."""
        return find_player(self.settings.player_folder, self.settings.player_label)

    def search(self, words):
        """Pairs of video id and song. The names are those of YouTube, not yet corrected."""
        videos = YouTube(self.settings.browser).search(words)
        return [(video["id"], from_youtube(video)) for video in videos]

    def download(self, link, **events):
        """Download the new songs of a link. `events` are the callbacks of `sync`."""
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
        return copy_songs(self.to_copy, self.settings.music_path, player, report)
