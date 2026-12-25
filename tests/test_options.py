from pathlib import Path

import pytest

from m4a_music_sync.drives import Drive
from m4a_music_sync.window.options import Options


def test_first_run_chooses_the_drive_that_is_connected_later(window, monkeypatch):
    drives = []
    monkeypatch.setattr("m4a_music_sync.window.options.usb_drives", lambda: list(drives))
    window.settings.player_folder = ""
    options = Options(window.settings, window, first_run=True)
    assert options.player.text() == ""
    drives.append(Drive("M2", Path("/run/media/kid/M2/Music"), 31))
    options.look_for_drives()
    assert Path(options.player.text()) == Path("/run/media/kid/M2/Music")


def test_with_two_drives_the_user_presses_the_button_of_the_player(window, monkeypatch):
    drives = [Drive("BACKUP", Path("/media/a"), 64), Drive("M2", Path("/media/b/Music"), 31)]
    monkeypatch.setattr("m4a_music_sync.window.options.usb_drives", lambda: drives)
    window.settings.player_folder = ""
    options = Options(window.settings, window, first_run=True)
    assert options.player.text() == ""
    button = options.drive_buttons.itemAt(1).widget()
    assert button.text() == "Usar M2 (31 GB)"
    button.click()
    assert Path(options.player.text()) == Path("/media/b/Music")


@pytest.mark.parametrize(("pressed", "label"), [(True, "NEW"), (False, "M2")])
def test_label_changes_only_when_the_user_chooses_the_drive(
    window, tmp_path, monkeypatch, pressed, label
):
    drives = [Drive("NEW", tmp_path / "player", 31)]
    monkeypatch.setattr("m4a_music_sync.window.options.usb_drives", lambda: drives)
    monkeypatch.setattr("m4a_music_sync.window.options.drive_label", lambda _: "NEW")
    window.settings.player_label = "M2"
    options = Options(window.settings, window)
    if pressed:
        options.drive_buttons.itemAt(0).widget().click()
    options.accept()
    assert window.settings.player_label == label
