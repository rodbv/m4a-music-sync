"""Find the USB drives that can be the player, so nobody has to look for their folders."""

import sys
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QStorageInfo

USB_FOLDERS = ("/run/media/", "/media/", "/Volumes/")
WINDOWS_REMOVABLE = 2


@dataclass(frozen=True)
class Drive:
    name: str
    songs: Path
    gigabytes: int

    @property
    def label(self):
        return f"Usar {self.name} ({self.gigabytes} GB)"


def is_removable(root):
    if sys.platform != "win32":
        return root.startswith(USB_FOLDERS)
    import ctypes

    return ctypes.windll.kernel32.GetDriveTypeW(str(Path(root))) == WINDOWS_REMOVABLE


def usb_drives():
    drives = []
    for volume in QStorageInfo.mountedVolumes():
        root = Path(volume.rootPath())
        if volume.isReady() and not volume.isReadOnly() and is_removable(volume.rootPath()):
            songs = root / "Music"
            drives.append(
                Drive(
                    volume.name() or root.name or str(root),
                    songs if songs.is_dir() else root,
                    round(volume.bytesTotal() / 1e9),
                )
            )
    return drives
