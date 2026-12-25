# m4a-music-sync

Search YouTube, download songs as m4a files with tags and covers, and copy the new ones to a
portable player. Songs that you already have are skipped.

| | |
|---|---|
| ![Cyberpunk skin](docs/images/cyberpunk.png) | ![Mangá skin](docs/images/manga.png) |
| ![Game skin](docs/images/game.png) | ![Turno da Noite skin](docs/images/night.png) |
| ![Metal skin](docs/images/metal.png) | ![Garden skin](docs/images/garden.png) |
| ![Armadura skin](docs/images/armor.png) | |

The texts of the app are in Brazilian Portuguese.

## Features

- Search songs, playlists and albums by name, spelling mistakes included.
- Search only published songs, from YouTube Music, or all the videos.
- Choose some songs of a playlist, or download all of them.
- Results without Shorts and without clips of less than one minute, by relevance or by duration.
- Listen to a song before the download.
- Names, album, track number and square cover from Deezer, when it has the same song.
- No repeated songs: the app compares the songs on the PC, on the player and in the history.
- Automatic copy when the player is connected, with a clear sign when it is safe to eject.
- See, filter and play all the songs of the connected player.
- Number of songs and free space of the player, always visible on its drawing.
- Correct the names and the cover of a song of the player, and change its playlists.
- The app deletes a song from the player only when you ask, and it can put the song back.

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
2. Type the name of a song and press `Buscar`. The tabs choose where to search: `YT Music` has only
   published songs, `YouTube` has everything, also covers of fans, and `Playlists` has playlists and
   albums. `Abrir` shows the songs of a playlist, and `Baixar todas` downloads the new ones.
   `No player` lists the songs of the connected player: type to filter them, and press `Tocar`.
   The next songs play after it, in the order of the list or in a random one.
3. Click a song to see how it will look on the player. The wheel of the drawing plays it and changes
   to the next one, and the blue bar jumps to another point. A song that is not downloaded takes
   about 10 seconds to start.
4. Press `Baixar` on the songs that you want. They wait in a queue. You can search for more songs
   while the queue continues: the corner with the state of the player shows its progress.
5. Wait for `PODE EJETAR`, press `Ejetar`, and take the cable out when the app says so.

In the tab `No player`, each song has two more buttons. `+` puts it in a playlist of the player, or
takes it out. The pencil corrects its names and its cover, with suggestions from Deezer and iTunes, and
can delete the song from the player. `Todas` chooses a playlist, and also shows `Apagadas`, where
`Devolver` puts a deleted song back. Before the first change of a song or playlist, the app keeps a copy
in its settings folder on the PC.

While the app downloads, `Parar` ends the queue after the current song. `Ctrl+T` or the `Skins` button
changes the look at any time.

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
