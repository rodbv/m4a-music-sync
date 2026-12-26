import sys
from pathlib import Path
from subprocess import CompletedProcess

import pytest

from m4a_music_sync.drives import EjectFailed, Mounter, _eject_on_linux, eject, is_removable


def fake_run(results, calls):
    def run(command, **_):
        calls.append(command[1])
        return CompletedProcess(command, results[command[1]], "", "target is busy")

    return run


def test_linux_unmounts_before_the_power_off():
    calls = []
    _eject_on_linux("/dev/sdx", fake_run({"unmount": 0, "power-off": 0}, calls))
    assert calls == ["unmount", "power-off"]


def test_busy_player_raises_eject_failed_and_stays_on():
    calls = []
    with pytest.raises(EjectFailed, match="busy"):
        _eject_on_linux("/dev/sdx", fake_run({"unmount": 1, "power-off": 0}, calls))
    assert calls == ["unmount"]


def test_refused_power_off_after_the_unmount_is_not_an_error():
    _eject_on_linux("/dev/sdx", fake_run({"unmount": 0, "power-off": 1}, []))


def test_system_disk_raises_eject_failed():
    with pytest.raises(EjectFailed, match="not on a USB drive"):
        eject(Path.home())


def test_system_disk_is_not_a_usb_drive():
    assert not is_removable(Path.home().anchor)


@pytest.mark.skipif(sys.platform == "win32", reason="Windows mounts the drives alone")
def test_a_connected_player_is_mounted_once_and_not_after_the_eject(tmp_path):
    calls = []
    mounter = Mounter(tmp_path, lambda program, words: calls.append(words[:3]))
    device, link = tmp_path / "sda", tmp_path / "MY\\x20M2"
    folder = "/run/media/someone/MY M2/Music"
    mounter.look(folder, connected=False)
    assert calls == []
    device.touch()
    link.symlink_to(device)
    for connected in (False, False, True, False):  # Connection, slow mount, use, eject.
        mounter.look(folder, connected)
    assert calls == [["mount", "-b", str(device)]]
    link.unlink()
    mounter.look(folder, connected=False)
    link.symlink_to(device)
    mounter.look(folder, connected=False)
    assert len(calls) == 2


def test_a_folder_that_is_not_a_drive_is_never_mounted(tmp_path):
    mounter = Mounter(tmp_path, lambda *call: pytest.fail("mounted"))
    for folder in ("", "/home/someone/M2/Music", "E:\\Music"):
        mounter.look(folder, connected=False)
