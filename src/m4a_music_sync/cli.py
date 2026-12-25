"""The window the user sees. All messages are in Portuguese."""

import argparse
import shutil
import sys
from pathlib import Path

from m4a_music_sync.library import VideoHistory, songs_in
from m4a_music_sync.settings import Settings, settings_folder
from m4a_music_sync.sync import sync
from m4a_music_sync.youtube import DownloadFailed, YouTube, is_link

QUESTION = """
Cole um link do YouTube,
ou aperte Enter para baixar a sua playlist:
> """
NOT_A_LINK = "Isso não é um link do YouTube."


def ask_link(settings, settings_path, ask=input):
    while True:
        text = ask(QUESTION).strip()
        if not text and settings.playlist:
            return settings.playlist
        if not text:
            text = ask("Qual é o link da sua playlist? (só precisa uma vez)\n> ").strip()
            if is_link(text):
                settings.playlist = text
                settings.save(settings_path)
        if is_link(text):
            return text
        print(NOT_A_LINK)


def main():
    parser = argparse.ArgumentParser(description="Download YouTube songs as tagged m4a files")
    parser.add_argument("link", nargs="?", help="video or playlist; asks when missing")
    parser.add_argument("--set-music-folder", metavar="FOLDER", help="save the folder and exit")
    parser.add_argument(
        "--settings-folder", type=Path, default=settings_folder(), help="default: %(default)s"
    )
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

    settings_path = args.settings_folder / "settings.json"
    settings = Settings.load(settings_path)
    if args.set_music_folder:
        settings.music_folder = str(Path(args.set_music_folder).expanduser().absolute())
    settings.save(settings_path)
    if args.set_music_folder:
        print(f"As músicas vão para {settings.music_folder}")
        return

    if not shutil.which("ffmpeg"):
        sys.exit("Falta instalar o FFmpeg.")
    if args.link and not is_link(args.link):
        sys.exit(NOT_A_LINK)
    link = args.link or ask_link(settings, settings_path)

    print("Procurando músicas novas...")
    try:
        result = sync(
            link,
            YouTube(settings.browser),
            settings.music_path,
            VideoHistory(args.settings_folder / "history.json"),
            set().union(*map(songs_in, settings.owned_paths)),
        )
    except DownloadFailed:
        sys.exit("Não consegui abrir esse link. Ele existe e não é privado?")
    print(
        f"\nPronto! {len(result.new)} novas, {len(result.repeated)} repetidas,"
        f" {len(result.failed)} falhas."
    )
    if result.blocked:
        print("O YouTube bloqueou os downloads por enquanto. Tente de novo mais tarde.")
    print(f"As músicas estão em {settings.music_path}")
