"""Only one program at a time uses a settings folder, so no song is copied twice."""

from pathlib import Path

from PySide6.QtCore import QLockFile

ALREADY_OPEN = "O m4a-music-sync já está aberto. Feche o outro primeiro."


def lock(folder):
    """The lock, to keep until the program ends, or None when another program has it."""
    Path(folder).mkdir(parents=True, exist_ok=True)
    file = QLockFile(str(Path(folder) / "open.lock"))
    # A download can take hours. Qt still removes the lock of a program that no longer runs.
    file.setStaleLockTime(0)
    return file if file.tryLock(0) else None
