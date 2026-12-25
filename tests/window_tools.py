"""Actions that several window tests share."""

from PySide6.QtCore import QEventLoop, QPointF, Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from m4a_music_sync.song import Song
from m4a_music_sync.sync import Result

SONG = Song("Coda", "Great Days", "Great Days", track=1)
LINK = "https://youtu.be/uz9NT98_ulk"


def fake_download(window, tmp_path, states=("waiting", "downloading", "ready")):
    def download(link, report, on_song, cancelled):
        for state in states:
            on_song("abc", SONG, state)
        file = tmp_path / "pc" / SONG.path
        file.parent.mkdir(parents=True)
        file.write_text("audio")
        window.controller.session.to_copy.add(SONG.path)
        return Result(new=[SONG.name])

    window.controller.session.download = download


def run(window, link=LINK):
    window.start(link)
    loop = QEventLoop()
    window.controller.worker.finished.connect(lambda: QTimer.singleShot(0, loop.quit))
    QTimer.singleShot(5000, loop.quit)
    loop.exec()
    assert not window.view.running


def wait(window):
    window.controller.wait()
    for _ in range(3):
        QApplication.processEvents()


def unplug(window, tmp_path):
    """Take the player away. Windows refuses this while the count of the songs reads the folder."""
    for _ in range(3):
        wait(window)
    (tmp_path / "player").rename(tmp_path / "away")
    window.controller.look_for_player()


def wait_for_search(window):
    window.controller.search_worker.wait()
    for _ in range(3):
        QApplication.processEvents()


def wait_for_address(window):
    for finder in list(window.sound.finders.values()):
        finder.wait()
    for _ in range(3):
        QApplication.processEvents()


def press(window, x, y):
    """Click the drawing of the player, at a part of its width and height."""
    skin = window.currentWidget()
    window.show()
    window.grab()
    transform, body = skin.player_place
    point = body.topLeft() + QPointF(x * body.width(), y * body.height())
    QTest.mouseClick(skin, Qt.MouseButton.LeftButton, pos=transform.map(point).toPoint())


PLAY, NEXT, MIDDLE_OF_BAR = (0.5, 0.8), (0.73, 0.8), (0.5, 0.392)
