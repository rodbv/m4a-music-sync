import hashlib
import io
import json

import pytest
from PySide6.QtWidgets import QApplication

from m4a_music_sync import updates
from m4a_music_sync.updates import FILES, Update, UpdateFailed, download_update, find_update
from m4a_music_sync.window import updater as updater_module

CONTENT = b"installer" * 100_000
SHA256 = hashlib.sha256(CONTENT).hexdigest()
UPDATE = Update("0.10.0", f"{FILES}v0.10.0/app-0.10.0-setup.exe", SHA256)


class Response(io.BytesIO):
    headers = {"Content-Length": str(len(CONTENT))}


def release(version, url=None, digest=f"sha256:{SHA256}"):
    name = f"app-{version}-setup.exe"
    url = url or f"{FILES}v{version}/{name}"
    file = {"name": name, "browser_download_url": url, "digest": digest}
    return {"tag_name": f"v{version}", "assets": [file]}


def github(*releases):
    return lambda url, timeout: Response(json.dumps(releases).encode())


def test_newest_version_is_found_by_number_and_not_by_text():
    found = find_update("0.2.0", github(release("0.9.0"), release("0.10.0"), release("0.2.0")))
    assert found == UPDATE


@pytest.mark.parametrize("current", ["0.10.0", "0.11.0"])
def test_no_update_for_the_newest_version(current):
    assert find_update(current, github(release("0.10.0"))) is None


@pytest.mark.parametrize(
    "bad",
    [
        release("0.10.0", url="https://example.com/app-setup.exe"),
        release("0.10.0", digest=None),
        {"tag_name": "test-1", "assets": []},
        {"tag_name": "v0.10.0", "assets": []},
        {"message": "API rate limit exceeded"},
    ],
)
def test_release_without_a_safe_installer_is_ignored(bad):
    assert find_update("0.2.0", github(bad)) is None


def test_no_internet_gives_no_update():
    def offline(url, timeout):
        raise OSError("offline")

    assert find_update("0.2.0", offline) is None


def save(file, content, report=lambda fraction: None, cancelled=lambda: False):
    return download_update(UPDATE, file, report, cancelled, lambda url, timeout: Response(content))


def test_download_saves_the_installer_and_reports_the_progress(tmp_path):
    progress = []
    assert save(tmp_path / "setup.exe", CONTENT, progress.append)
    assert (tmp_path / "setup.exe").read_bytes() == CONTENT
    assert progress[-1] == 1


def test_incomplete_download_raises_update_failed(tmp_path):
    with pytest.raises(UpdateFailed):
        save(tmp_path / "setup.exe", CONTENT[:-1])


def test_cancelled_download_is_not_ready(tmp_path):
    assert not save(tmp_path / "setup.exe", CONTENT, cancelled=lambda: True)


def finish(updater):
    updater.downloader.wait()
    for _ in range(3):
        QApplication.processEvents()


def download_with_progress(update, file, report, cancelled):
    for percent in range(0, 101, 25):
        report(percent / 100)
    return True


@pytest.fixture
def updater(window, monkeypatch):
    monkeypatch.setattr(updates, "can_install", lambda: True)
    monkeypatch.setattr(updates, "download_update", download_with_progress)
    window.updater.update = UPDATE
    return window.updater


def test_update_waits_for_the_end_of_a_copy_before_it_closes_the_window(updater, window):
    window.view.running = True
    updater.accept()
    finish(updater)
    updater.take_next_step()
    assert updater.installer is None
    window.view.running = False
    updater.take_next_step()
    assert updater.installer == updater.file


def test_dialog_closes_after_the_download(updater, window):
    window.show()
    updater.accept()
    assert QApplication.activeModalWidget()
    finish(updater)
    assert not QApplication.activeModalWidget()


def test_cancel_closes_the_dialog_and_installs_nothing(updater, window):
    window.show()
    updater.accept()
    updater.dialog.canceled.emit()
    finish(updater)
    assert not QApplication.activeModalWidget()
    assert not updater.when_idle.isActive()


def test_failed_download_keeps_the_app_open(updater, window, monkeypatch):
    def fail(*_, **__):
        raise UpdateFailed("offline")

    monkeypatch.setattr(updates, "download_update", fail)
    updater.accept()
    finish(updater)
    assert "Não consegui baixar a atualização" in window.view.notice
    assert not QApplication.activeModalWidget()
    assert updater.installer is None
    assert not updater.when_idle.isActive()


def test_app_without_an_installer_opens_the_page_of_the_releases(updater, monkeypatch):
    pages = []
    monkeypatch.setattr(updates, "can_install", lambda: False)
    monkeypatch.setattr(
        updater_module.QDesktopServices, "openUrl", lambda url: pages.append(url.toString())
    )
    updater.accept()
    assert pages == [updates.PAGE]


def test_question_waits_for_the_end_of_the_work(updater, window, monkeypatch):
    asked = []
    monkeypatch.setattr(updater, "ask", lambda: asked.append(True))
    window.view.searching = True
    updater.on_found(UPDATE)
    updater.take_next_step()
    assert not asked
    window.view.searching = False
    updater.take_next_step()
    assert asked
