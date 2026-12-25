# m4a-music-sync

Download songs from YouTube links and playlists as m4a files, with tags and covers, for a
portable player. Songs that you already have are skipped.

Requires [uv](https://docs.astral.sh/uv/), FFmpeg, and Deno or Node.js on the PATH.

```
uv run m4a-music-sync                 # asks for a link, or Enter for the saved playlist
uv run m4a-music-sync "LINK"          # a video or a playlist
```

The window also searches YouTube: type a song name, spelling mistakes included. A click on a song
shows it on the drawing of the player, which also says if the player is connected. The wheel of
the drawing plays the song and changes to the next one, and its blue bar jumps to another point.
A song that is not downloaded takes about 10 seconds to start. The `Baixar`
button of a result downloads it, or puts it in the queue when another download is running.

The window shows the same work with four skins (Cyberpunk, Mangá, Game and Streaming). `Ctrl+T`
or the `Skins` button changes the skin at any time:

```
uv run m4a-music-sync-window
```

Playlists must be public or unlisted. Files are saved as `Artist/Album/NN - Title.m4a`.

## Settings

The first run creates `settings.json` in `~/.config/m4a-music-sync` on Linux and in
`%APPDATA%\m4a-music-sync` on Windows.

| Setting | Default | Meaning |
|---|---|---|
| `music_folder` | `~/Music` | where the songs are saved on the PC |
| `player_folder` | empty | songs folder on the player, for example `E:\Music` |
| `player_label` | empty | label of the player's drive on Windows, where the letter can change |
| `playlist` | empty | the playlist that Enter downloads |
| `existing_folders` | empty | more folders with songs to skip, with the same `Artist/Album` layout |
| `skin` | `cyberpunk` | look of the window: `cyberpunk`, `manga`, `game` or `streaming` |
| `browser` | empty | browser whose YouTube login is used, for example `firefox` |

The first run asks for both folders and stores them. To choose them again:

```
uv run m4a-music-sync --choose-folders
```

## Copy to the player

New songs are copied when the player is connected. If it is not connected, they wait for the next
run. A song already on the player is not copied again, and nothing is deleted from the player.

## Ideas

- Eject the player from the window after the copy.
- Add a listen button next to the `Baixar` button of each result.
- Show the songs that are on the player when it is connected, and add new ones from there.
- Name songs better when Deezer does not have them. Today the channel can become the artist, and a
  title such as `Metallica: Master of Puppets (Manchester, England - June 18, 2019)` is cut at the
  hyphen.
- Installer for Windows, with FFmpeg and Deno.
- Search by song name in the terminal, and accept Spotify links as the source of names.
- Recognize a repeated song when one source writes the artist in Japanese and the other in Latin
  letters. Today it is downloaded again.
- Find a better version of a song: first the right version, then an official channel, then the
  bitrate.

## Development

`window/view_model.py` holds what the window shows and `window/controller.py` runs the work in a
second thread. A skin only draws the view model. To add one, write a subclass of `Skin` and
register it in `window/skins/__init__.py`.

The fonts in `window/fonts` (Fira Sans and JetBrains Mono) have the SIL Open Font License.

```
uv sync
uv run pre-commit install
uv run pytest
```
