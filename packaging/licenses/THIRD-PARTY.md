# Programs inside the installer

The code of m4a-music-sync has the MIT license. The installer also contains the programs below. Some
of them have the GPL, so the installer as a whole follows the
GNU General Public License, version 3. Its text is in `gpl-3.0.txt`, and the text of the LGPL is in
`lgpl-3.0.txt`.

| Program | License | Source code |
|---|---|---|
| Python | PSF | https://github.com/python/cpython |
| Qt and PySide6 | LGPL 3 or GPL 3 | https://code.qt.io/cgit/pyside/pyside-setup.git |
| FFmpeg, from the imageio-ffmpeg package | GPL 3 | https://github.com/FFmpeg/FFmpeg and https://github.com/imageio/imageio-ffmpeg |
| Deno | MIT | https://github.com/denoland/deno |
| yt-dlp | Unlicense | https://github.com/yt-dlp/yt-dlp |
| yt-dlp-ejs | Unlicense, MIT and ISC | https://github.com/yt-dlp/ejs |
| ytmusicapi | MIT | https://github.com/sigma67/ytmusicapi |
| mutagen | GPL 2 or later | https://github.com/quodlibet/mutagen |
| Rich | MIT | https://github.com/Textualize/rich |
| Fira Sans and JetBrains Mono | SIL Open Font License | in the folder of the app |

The file `uv.lock` of each release has the exact version and the hash of every package:
https://github.com/rodbv/m4a-music-sync
