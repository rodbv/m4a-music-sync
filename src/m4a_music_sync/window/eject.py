"""Eject the USB drive of the player, so the user does not need the menus of the system."""

import subprocess
import sys

from PySide6.QtCore import QStorageInfo

from m4a_music_sync.window.drives import is_removable

GENERIC_READ_WRITE = 0xC0000000
SHARE_READ_WRITE = 3
OPEN_EXISTING = 3
LOCK_VOLUME, DISMOUNT_VOLUME, EJECT_MEDIA = 0x00090018, 0x00090020, 0x002D4808


class EjectFailed(Exception):
    pass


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
