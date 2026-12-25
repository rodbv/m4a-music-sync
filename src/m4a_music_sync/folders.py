"""Ask for a folder, with the system's folder window when there is one."""

from pathlib import Path


def pick_folder(title, start):
    """Return the chosen folder, or None when the user cancels."""
    try:
        from tkinter import TclError, Tk, filedialog
    except ImportError:
        return _type_folder(title)
    try:
        window = Tk()
    except TclError:
        return _type_folder(title)
    try:
        window.withdraw()
        window.attributes("-topmost", True)
        chosen = filedialog.askdirectory(
            parent=window, title=title, initialdir=start, mustexist=True
        )
    finally:
        window.destroy()
    return Path(chosen) if chosen else None


def _type_folder(title):
    while text := input(f"{title} (escreva o caminho, ou Enter para cancelar)\n> ").strip():
        folder = Path(text.strip('"')).expanduser()
        if folder.is_dir():
            return folder
        print("Essa pasta não existe.")
    return None
