"""Start of the installed program, which brings its own FFmpeg and Deno."""

import ctypes
import os
import sys
import tempfile
import traceback
from pathlib import Path

TOOLS = Path(__file__).parent / "tools"
os.environ["PATH"] = f"{TOOLS}{os.pathsep}{os.environ.get('PATH', '')}"

from m4a_music_sync.window import app  # noqa: E402


def self_check(report, video_id=None):
    """Prove that the package is complete. With the id of a video, also download it."""
    import shutil
    import subprocess

    import yt_dlp_ejs  # noqa: F401
    import ytmusicapi
    from PySide6.QtGui import QFontDatabase
    from PySide6.QtWidgets import QApplication

    from m4a_music_sync.settings import Settings
    from m4a_music_sync.updates import current_version
    from m4a_music_sync.window.skins import SKINS

    report.write(f"version {current_version()}\n")

    for tool in ("ffmpeg", "deno"):
        found = shutil.which(tool)
        assert found and Path(found).parent == TOOLS, f"{tool} is not in the package: {found}"
        subprocess.run([found, "-version" if tool == "ffmpeg" else "--version"], check=True)
        report.write(f"{tool} works\n")
    ytmusicapi.YTMusic()  # It needs its translations.
    report.write("ytmusicapi works\n")
    QApplication(sys.argv[:1])
    app.load_fonts()
    assert "Fira Sans" in QFontDatabase.families(), "the fonts are missing"
    with tempfile.TemporaryDirectory() as folder:
        settings = Settings(music_folder=f"{folder}/pc")
        window = app.Window(settings, folder)
        window.show()
        for skin in SKINS:
            window.use_skin(skin)
            assert not window.grab().isNull()
        report.write("the window opens\n")
        if video_id:
            result = window.controller.session.download(video_id)
            files = [file.name for file in Path(folder).rglob("*.m4a")]
            report.write(f"new: {result.new}, failed: {result.failed}, files: {files}\n")
            assert files, "the download failed"
        window.close()
    report.write("OK\n")


def tell_the_installer_that_the_app_is_open():
    """The installer waits for the end of this mutex, which Windows removes with the program."""
    if sys.platform == "win32":
        ctypes.windll.kernel32.CreateMutexW(None, False, "m4a-music-sync-open")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--self-check"]:
        # A program without a console has no standard output, so the report goes to a file.
        with open(sys.argv[2], "w", encoding="utf-8") as report:
            try:
                self_check(report, *sys.argv[3:4])
            except Exception:
                traceback.print_exc(file=report)
                sys.exit(1)
    else:
        tell_the_installer_that_the_app_is_open()
        app.main()
