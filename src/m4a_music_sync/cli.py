"""The window the user sees. All messages are in Portuguese."""

import argparse
import shutil
import sys
from functools import partial
from pathlib import Path

from m4a_music_sync.folders import pick_folder
from m4a_music_sync.library import VideoHistory, songs_in
from m4a_music_sync.player import JsonList, copy_songs, drive_label, find_player
from m4a_music_sync.screen import Timeline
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


def choose_folders(settings, settings_path, ask=input, pick=pick_folder, label_of=drive_label):
    """Ask for both folders and store them."""
    print(f"Escolha a pasta do PC para guardar as músicas. Cancelar usa {settings.music_path}")
    chosen = pick("Pasta das músicas no PC", settings.music_path)
    settings.music_folder = str(chosen or settings.music_path)
    settings.save(settings_path)

    answer = ask("\nConecte o player e aperte Enter (ou digite N se não tiver um player): ")
    if answer.strip().lower() == "n":
        return
    if folder := pick("Pasta das músicas no player", settings.player_folder or Path.home()):
        settings.player_folder = str(folder)
        settings.player_label = label_of(folder)
        settings.save(settings_path)


def connected_player(settings):
    return find_player(settings.player_folder, settings.player_label)


def wait_for_player(settings, waiting, ask=input):
    """Return the player, or None when the user leaves the copy for later."""
    question = f"{waiting} para copiar. Conecte o player e aperte Enter (ou digite N para depois): "
    while not (player := connected_player(settings)):
        if ask(question).strip().lower() == "n":
            return None
    return player


def copy_to_player(settings, to_copy, timeline, interactive):
    """Return the player when it has all the songs, or None when songs still wait."""
    player = connected_player(settings)
    if to_copy.items and not player and interactive:
        with timeline.paused():
            player = wait_for_player(settings, len(to_copy.items))
    if not player:
        return None
    if to_copy.items:
        timeline.do_not_unplug()
    timeline.report("copy", "", 0, len(to_copy.items))
    copy_songs(to_copy, settings.music_path, player, partial(timeline.report, "copy"))
    # Waiting songs that the player already had report no progress.
    timeline.report("copy", "", 1, 1)
    return player


def show_summary(result, settings, to_copy):
    print(
        f"\n{len(result.new)} novas, {len(result.repeated)} repetidas, {len(result.failed)} falhas"
    )
    for name in result.new:
        print(f"  Nova: {name}")
    for name in result.failed:
        print(f"  Falhou: {name}")
    if result.blocked:
        print("O YouTube bloqueou os downloads por enquanto. Tente de novo mais tarde.")
    print(f"As músicas estão em {settings.music_path}")
    if to_copy.items and settings.player_folder:
        print(f"Falta copiar para o player: {len(to_copy.items)}. Abra o programa de novo com ele.")


def main():
    parser = argparse.ArgumentParser(description="Download YouTube songs as tagged m4a files")
    parser.add_argument("link", nargs="?", help="video or playlist; asks when missing")
    parser.add_argument("--choose-folders", action="store_true", help="choose both folders again")
    parser.add_argument(
        "--settings-folder", type=Path, default=settings_folder(), help="default: %(default)s"
    )
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
    interactive = sys.stdin.isatty()

    if not shutil.which("ffmpeg"):
        sys.exit("Falta instalar o FFmpeg.")
    if args.link and not is_link(args.link):
        sys.exit(NOT_A_LINK)
    settings_path = args.settings_folder / "settings.json"
    settings = Settings.load(settings_path)
    if args.choose_folders or (interactive and not settings.music_folder):
        choose_folders(settings, settings_path)
    link = args.link or ask_link(settings, settings_path)

    to_copy = JsonList(args.settings_folder / "to-copy.json")
    # The last songs seen on the player, so repeated songs are found when it is not connected.
    on_player = JsonList(args.settings_folder / "on-player.json")
    if player := connected_player(settings):
        on_player.replace(sorted(songs_in(player)))
    known = set().union(*map(songs_in, settings.owned_paths), map(tuple, on_player.items))

    player, copy_error = None, None
    try:
        with Timeline() as timeline:
            result = sync(
                link,
                YouTube(settings.browser),
                settings.music_path,
                VideoHistory(args.settings_folder / "history.json"),
                known,
                on_saved=lambda song: to_copy.add(song.path),
                report=timeline.report,
            )
            try:
                player = copy_to_player(settings, to_copy, timeline, interactive)
            except OSError as error:
                copy_error = error
    except DownloadFailed:
        sys.exit("Não consegui abrir esse link. Ele existe e não é privado?")
    show_summary(result, settings, to_copy)
    if copy_error:
        print(f"A cópia para o player parou: {copy_error}")
    if player:
        timeline.show_ok_to_eject()
