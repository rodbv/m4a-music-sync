# m4a-music-sync

Search YouTube, download songs as m4a files with tags and covers, and copy the new ones to a
portable player. Songs that you already have are skipped.

| | |
|---|---|
| ![Cyberpunk skin](docs/images/cyberpunk.png) | ![Mangá skin](docs/images/manga.png) |
| ![Game skin](docs/images/game.png) | ![Streaming skin](docs/images/streaming.png) |

The texts of the app are in Brazilian Portuguese.

## Features

- Search by name, spelling mistakes included, or paste a link to a video or playlist.
- Search only published songs, from YouTube Music, or all the videos.
- Choose some songs of a playlist, or download all of them.
- Results without Shorts and without clips of less than one minute, by relevance or by duration.
- Listen to a song before the download.
- Names, album, track number and square cover from Deezer, when it has the same song.
- No repeated songs: the app compares the songs on the PC, on the player and in the history.
- Automatic copy when the player is connected, with a clear sign when it is safe to eject.
- Number of songs and free space of the player, always visible on its drawing.
- Nothing is deleted from the player.

## Install

### Windows

Download `m4a-music-sync-...-setup.exe` from the
[releases](https://github.com/rodbv/m4a-music-sync/releases) and open it. It brings everything that
the app needs. The installer has no paid signature, so Windows shows a warning the first time: press
`Mais informações`, then `Executar assim mesmo`.

When a newer version exists, the app asks if you want to update. It downloads the installer from the
releases, checks it, and opens again. YouTube changes often, so an update can also repair downloads.

### Linux, or to work on the code

1. Install [uv](https://docs.astral.sh/uv/getting-started/installation/),
   [FFmpeg](https://ffmpeg.org/download.html), and [Deno](https://deno.com) or Node.js. All of them
   must be on the PATH.
2. Download the code and open the window:

```
git clone https://github.com/rodbv/m4a-music-sync
cd m4a-music-sync
uv run m4a-music-sync-window
```

The app was tested on Linux with an innioasis M2 player. The Windows version was not tested with a
player yet.

## Use the window

1. Choose the folder for the songs on the PC, connect the player and press its button, for example
   `Usar M2`. On Linux, open the player once in the file manager first.
2. Type the name of a song, or paste a link. A link to a playlist shows its songs, and `Baixar todas`
   downloads all of them.
   The button `YT Music` changes the search to `YouTube`, which also has covers of fans.
3. Click a song to see how it will look on the player. The wheel of the drawing plays it and changes
   to the next one, and the blue bar jumps to another point. A song that is not downloaded takes
   about 10 seconds to start.
4. Press `Baixar` on the songs that you want. They wait in a queue. You can search for more songs
   while the queue continues: the corner with the state of the player shows its progress.
5. Wait for `PODE EJETAR`, press `Ejetar`, and take the cable out when the app says so.

`Baixar playlist` downloads at once the new songs of the playlist chosen in `Opções`. The playlist must be
public or unlisted. While the app works, this button is `Parar`. `Ctrl+T` or the `Skins` button changes the look at any time.

## Use the terminal

```
uv run m4a-music-sync                    # asks for a link, or Enter for the saved playlist
uv run m4a-music-sync "LINK"             # a video or a playlist
uv run m4a-music-sync --choose-folders   # choose both folders again
```

## Settings

Only one of the two, the window or the terminal, can be open at a time.

The app keeps `settings.json` in `~/.config/m4a-music-sync` on Linux and in
`%APPDATA%\m4a-music-sync` on Windows.

| Setting | Default | Meaning |
|---|---|---|
| `music_folder` | `~/Music` | where the songs are saved on the PC, as `Artist/Album/Artist - Title.m4a` |
| `player_folder` | empty | songs folder on the player, for example `E:/Music` |
| `player_label` | `null` | label of the player's drive on Windows, where the letter can change. The app fills it when you choose the folder |
| `playlist` | empty | the saved playlist |
| `existing_folders` | empty | more folders with songs to skip, with the same `Artist/Album` layout. When you change `music_folder`, the app adds the old one here |
| `skin` | `cyberpunk` | look of the window: `cyberpunk`, `manga`, `game` or `streaming` |
| `browser` | empty | browser whose YouTube login is used, for example `firefox` |

## Ideas

- Add a listen button next to the `Baixar` button of each result.
- Show and play the songs that are on the player when it is connected, and add new ones from there.
- Edit the tags of a song in a form, opened with a pencil icon. Later, also change the cover.
- Edit playlists, with "add to playlist" on each song.
- Forget a waiting song whose file no longer exists. Today it waits forever if one of the music
  folders is also missing, and the window does not say that the player can be ejected.
- Name songs better when Deezer does not have them. Today the channel can become the artist, and a
  title such as `Metallica: Master of Puppets (Manchester, England - June 18, 2019)` is cut at the
  hyphen.
- Build a version each month with the newest yt-dlp.
- Search by song name in the terminal, and accept Spotify links as the source of names.
- Recognize a repeated song when one source writes the artist in Japanese and the other in Latin
  letters. Today it is downloaded again.
- Find a better version of a song: first the right version, then an official channel, then the
  bitrate.

See [CONTRIBUTING.md](CONTRIBUTING.md) to work on the code.

## License and legal

The code has the [MIT license](LICENSE). The fonts in `src/m4a_music_sync/window/fonts` (Fira Sans
and JetBrains Mono) have the SIL Open Font License.

Dependencies keep their own licenses. A single executable that contains all of them must follow the
GPL, because [mutagen](https://github.com/quodlibet/mutagen) comes with yt-dlp.

Download only content that you have the right to download, and follow the terms of YouTube and the
law of your country. This project has no relation with YouTube, Deezer or innioasis.
