# m4a-music-sync

A desktop app to find songs on YouTube, download them as m4a files with tags and covers, and take care
of the songs and playlists of a portable player.

![The songs of the player](docs/images/player.png)

The app has seven skins:

| | |
|---|---|
| ![Cyberpunk skin](docs/images/cyberpunk.png) | ![Mangá skin](docs/images/manga.png) |
| ![Game skin](docs/images/game.png) | ![Turno da Noite skin](docs/images/night.png) |
| ![Metal skin](docs/images/metal.png) | ![Garden skin](docs/images/garden.png) |
| ![Armadura skin](docs/images/armor.png) | |

The texts of the app are in Brazilian Portuguese.

## Features

**Find and download**

- Search songs, playlists and albums by name, spelling mistakes included.
- Search only published songs, from YouTube Music, or all the videos.
- See the results without Shorts and without clips of less than one minute, by relevance or by
  duration.
- Listen to a song before the download.
- Download some songs of a playlist, or all of them, and continue to search during the downloads.
- Get names, album, track number and square cover from Deezer, when it has the same song.
- Skip the songs that you already have on the PC or on the player.

**Copy to the player**

- The copy starts when you connect the player, and the app says when it is safe to eject.
- The songs that you download without the player wait for it.
- The drawing of the player shows its number of songs and its free space.

**Take care of the player**

- See all its songs, filter them while you type, and play them in order or at random.
- Make playlists, and put songs in them or take them out.
- Correct the names of a song and choose another cover, with suggestions from Deezer and iTunes.
- Delete a song from the player, and put it back when you want. The app deletes nothing alone.

**Stay up to date**

- The Windows app updates itself after a question. Each month, GitHub makes a version with the newest
  yt-dlp, the part that downloads from YouTube, if there is a new one.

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
player yet. The playlists are `.m3u` files next to the `Music` folder, as this player uses them.

## Use the window

1. Choose the folder for the songs on the PC, connect the player and press its button, for example
   `Usar M2`. On Linux, open the player once in the file manager first.
2. Type the name of a song and press `Buscar`. The tabs choose where to search:
   - `YT Music`: only published songs.
   - `YouTube`: everything, also covers of fans.
   - `Playlists`: playlists and albums. `Abrir` shows their songs, and `Baixar todas` downloads the
     new ones.
3. Click a song to see how it will look on the player. The wheel of the drawing plays it and changes
   to the next one, and the blue bar jumps to another point. A song that is not downloaded takes
   about 10 seconds to start.
4. Press `Baixar` on the songs that you want. They wait in a queue. You can search for more songs
   while the queue continues: the corner with the state of the player shows its progress. `Parar` ends
   the queue after the current song.
5. Wait for `PODE EJETAR`, press `Ejetar`, and take the cable out when the app says so.

`Ctrl+T` or the `Skins` button changes the look at any time.

### The songs of the player

Connect the player and open the tab `No player`.

| Button | What it does |
|---|---|
| `Tocar` | plays the song from the player, and then the next ones of the list |
| `Em ordem` | changes between the order of the list and a random one |
| `Todas` | chooses the playlist that the list shows. `Apagadas` has the deleted songs |
| `+` | puts the song in a playlist, or takes it out. `Nova playlist...` makes one |
| pencil | corrects the names and the cover, or deletes the song from the player |
| `Devolver` | puts a deleted song back on the player, but not in its old playlists |

In the window of the pencil, `Procurar nome e capa certos` shows songs with the right names, `‹` and
`›` show other covers, and `Do PC...` uses a picture of yours. A correction also changes the same song
in the music folder of the PC.

The app keeps copies on the PC, in the folder of the settings: each song and playlist as it was before
its first change, in `song-backups` and `playlist-backups`, and the deleted songs, in `deleted-songs`.

## Settings

The app keeps `settings.json` in `~/.config/m4a-music-sync` on Linux and in
`%APPDATA%\m4a-music-sync` on Windows.

| Setting | Default | Meaning |
|---|---|---|
| `music_folder` | `~/Music` | where the songs are saved on the PC, as `Artist/Album/Artist - Title.m4a` |
| `player_folder` | empty | songs folder on the player, for example `E:/Music` |
| `player_label` | `null` | label of the player's drive on Windows, where the letter can change. The app fills it when you choose the folder |
| `existing_folders` | empty | more folders with songs to skip, with the same `Artist/Album` layout. When you change `music_folder`, the app adds the old one here |
| `skin` | `cyberpunk` | look of the window: `cyberpunk`, `manga`, `game`, `night`, `metal`, `garden` or `armor` |
| `search_in` | `songs` | tab of the search when the app opens: `songs`, `videos` or `playlists` |
| `browser` | empty | browser whose YouTube login is used, for example `firefox` |

## Ideas

- Download two songs at the same time, and return to one if YouTube complains.
- Add a listen button next to the `Baixar` button of each result.
- Forget a waiting song whose file no longer exists. Today it waits forever if one of the music
  folders is also missing, and the window does not say that the player can be ejected.
- Name songs better when Deezer does not have them. Today the channel can become the artist, and a
  title such as `Metallica: Master of Puppets (Manchester, England - June 18, 2019)` is cut at the
  hyphen.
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
law of your country. This project has no relation with YouTube, Deezer, Apple or innioasis.
