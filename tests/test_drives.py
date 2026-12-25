from pathlib import Path
from subprocess import CompletedProcess

import pytest

from m4a_music_sync.drives import EjectFailed, _eject_on_linux, eject, is_removable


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
