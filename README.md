# m4a-music-sync

Download songs from YouTube links and playlists as m4a files, with tags and covers, for a
portable player. Songs that you already have are skipped.

Requires [uv](https://docs.astral.sh/uv/), FFmpeg, and Deno or Node.js on the PATH.

```
uv run m4a-music-sync                 # asks for a link, or Enter for the saved playlist
uv run m4a-music-sync "LINK"          # a video or a playlist
```

Playlists must be public or unlisted. Files are saved as `Artist/Album/NN - Title.m4a`.

## Settings

The first run creates `settings.json` in `~/.config/m4a-music-sync` on Linux and in
`%APPDATA%\m4a-music-sync` on Windows.

| Setting | Default | Meaning |
|---|---|---|
| `music_folder` | `~/Music` | where the songs are saved |
| `playlist` | empty | the playlist that Enter downloads |
| `existing_folders` | empty | more folders with songs to skip, with the same `Artist/Album` layout |
| `browser` | empty | browser whose YouTube login is used, for example `firefox` |

To change the music folder:

```
uv run m4a-music-sync --set-music-folder "D:\Musicas"
```

## Development

```
uv sync
uv run pre-commit install
uv run pytest
```
