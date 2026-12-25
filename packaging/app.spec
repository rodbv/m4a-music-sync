# Run with: uv run --group packaging pyinstaller packaging/app.spec
import shutil
import sys
from pathlib import Path

import deno
import imageio_ffmpeg
from PyInstaller.utils.hooks import collect_data_files, copy_metadata

HERE = Path(SPECPATH)
SUFFIX = ".exe" if sys.platform == "win32" else ""
tools = HERE.parent / "build" / "tools"
tools.mkdir(parents=True, exist_ok=True)
shutil.copy2(imageio_ffmpeg.get_ffmpeg_exe(), tools / f"ffmpeg{SUFFIX}")
shutil.copy2(deno.find_deno_bin(), tools / f"deno{SUFFIX}")

analysis = Analysis(
    [str(HERE / "start.py")],
    datas=[
        *collect_data_files("m4a_music_sync"),
        *copy_metadata("m4a-music-sync"),
        *collect_data_files("ytmusicapi"),
        (str(tools), "tools"),
        (str(HERE.parent / "LICENSE"), "licenses"),
        (str(HERE / "licenses"), "licenses"),
    ],
    hiddenimports=["yt_dlp_ejs"],
    # The window does not use the folder dialog of the terminal version.
    excludes=["tkinter", "deno", "imageio_ffmpeg"],
)
exe = EXE(
    PYZ(analysis.pure),
    analysis.scripts,
    exclude_binaries=True,
    name="m4a-music-sync",
    icon=str(HERE / "icon.ico"),
    console=False,
)
COLLECT(exe, analysis.binaries, analysis.datas, name="m4a-music-sync")
