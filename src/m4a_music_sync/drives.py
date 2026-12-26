"""USB drives: find them, name them and eject them. All code that depends on the system is here."""

import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QProcess, QStorageInfo

LABELS = "/dev/disk/by-label"  # Links from the label of each Linux drive to its device.
USB_FOLDERS = ("/run/media/", "/media/", "/Volumes/")
WINDOWS_REMOVABLE = 2
GENERIC_READ_WRITE = 0xC0000000
SHARE_READ_WRITE = 3
OPEN_EXISTING = 3
LOCK_VOLUME, DISMOUNT_VOLUME, EJECT_MEDIA = 0x00090018, 0x00090020, 0x002D4808


class EjectFailed(Exception):
    pass


@dataclass(frozen=True)
class Drive:
    name: str
    songs: Path
    gigabytes: int

    @property
    def label(self):
        return f"Usar {self.name} ({self.gigabytes} GB)"


def drive_label(path):
    """Label of a Windows drive. Empty elsewhere, where the mount path has the label."""
    if sys.platform != "win32":
        return ""
    import ctypes

    label = ctypes.create_unicode_buffer(261)
    root = Path(path).anchor
    ok = ctypes.windll.kernel32.GetVolumeInformationW(root, label, 261, None, None, None, None, 0)
    return label.value if ok else ""


def drive_letters():
    return os.listdrives() if sys.platform == "win32" else []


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


def free_space(folder):
    """Free space of the drive of this folder, for the user. Empty if the drive is gone."""
    try:
        drive = shutil.disk_usage(folder)
    except OSError:
        return ""
    size = f"{drive.free / 1e9:.1f}".replace(".", ",")
    return f"{size} GB livres ({drive.free / drive.total:.0%})"


class Mounter:
    """Mount the player when the user connects it. Not every Linux desktop does this alone."""

    def __init__(self, labels=LABELS, start=QProcess.startDetached):
        self.labels, self.start = Path(labels), start
        self.known = None  # The drive that is mounted, or that the user ejected.

    def look(self, folder, connected):
        """Mount each drive once per connection, so an ejected one stays ejected."""
        place = re.match(r"/run/media/[^/]+/([^/]+)", str(folder))
        # The system writes the special characters of a label as \x20.
        label = place and re.sub(r"[^\w#+\-.:=@]", lambda ch: f"\\x{ord(ch[0]):02x}", place[1])
        link = self.labels / label if label else None
        drive = str(link.resolve()) if link and link.exists() else None
        if drive and drive != self.known and not connected:
            self.start("udisksctl", ["mount", "-b", drive, "--no-user-interaction"])
        self.known = drive


def eject(folder, system=sys.platform):
    volume = QStorageInfo(str(folder))
    if not is_removable(volume.rootPath()):
        raise EjectFailed(f"{folder} is not on a USB drive")
    if system == "win32":
        _eject_on_windows(volume.rootPath()[0])
    else:
        _eject_on_linux(volume.device().data().decode())


def _eject_on_linux(device, run=subprocess.run):
    def udisks(action):
        command = ["udisksctl", action, "-b", device, "--no-user-interaction"]
        try:
            return run(command, capture_output=True, text=True, timeout=120)
        except (OSError, subprocess.TimeoutExpired) as error:
            raise EjectFailed(str(error)) from error

    unmounted = udisks("unmount")
    if unmounted.returncode:
        raise EjectFailed(unmounted.stderr)
    # The songs are safe after the unmount. Some players do not accept the power-off.
    udisks("power-off")


def _eject_on_windows(letter):
    import ctypes
    from ctypes import wintypes

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateFileW.restype = wintypes.HANDLE
    kernel.DeviceIoControl.argtypes = [
        wintypes.HANDLE,
        wintypes.DWORD,
        *[wintypes.LPVOID, wintypes.DWORD] * 2,
        wintypes.LPVOID,
        wintypes.LPVOID,
    ]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel.CreateFileW(
        f"\\\\.\\{letter}:", GENERIC_READ_WRITE, SHARE_READ_WRITE, None, OPEN_EXISTING, 0, None
    )
    if handle == wintypes.HANDLE(-1).value:
        raise EjectFailed(ctypes.FormatError(ctypes.get_last_error()))
    try:
        size = wintypes.DWORD()
        # The lock fails while another program has a file of the player open.
        for action in (LOCK_VOLUME, DISMOUNT_VOLUME, EJECT_MEDIA):
            if not kernel.DeviceIoControl(
                handle, action, None, 0, None, 0, ctypes.byref(size), None
            ):
                raise EjectFailed(ctypes.FormatError(ctypes.get_last_error()))
    finally:
        kernel.CloseHandle(handle)
