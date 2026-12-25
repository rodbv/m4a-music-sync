"""Ask the user about a new version, download it and close the window to install it."""

import threading

from PySide6.QtCore import QObject, Qt, QThread, QTimer, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QApplication, QMessageBox, QProgressDialog

from m4a_music_sync import updates


class CheckWorker(QThread):
    found = Signal(object)

    def run(self):
        if update := updates.find_update(updates.current_version()):
            self.found.emit(update)


class DownloadWorker(QThread):
    progress = Signal(int)
    ready = Signal()
    failed = Signal()

    def __init__(self, update, file):
        super().__init__()
        self.update, self.file = update, file
        self.cancel = threading.Event()

    def run(self):
        try:
            if updates.download_update(
                self.update,
                self.file,
                report=lambda fraction: self.progress.emit(int(fraction * 100)),
                cancelled=self.cancel.is_set,
            ):
                self.ready.emit()
        except updates.UpdateFailed:
            self.failed.emit()


class Updater(QObject):
    def __init__(self, window, folder):
        super().__init__(window)
        self.window, self.file = window, folder / "update-setup.exe"
        self.update = self.checker = self.downloader = self.dialog = self.next_step = None
        self.installer = None  # The file to run after the window closes.
        self.when_idle = QTimer(self, interval=1000, timeout=self.take_next_step)

    def check(self):
        self.checker = CheckWorker()
        self.checker.found.connect(self.on_found)
        self.checker.start()

    def wait_for_idle(self, step):
        """Take this step when no work runs and no other dialog is open."""
        self.next_step = step
        self.when_idle.start()

    def take_next_step(self):
        view = self.window.view
        if view.running or view.searching or QApplication.activeModalWidget():
            return
        self.when_idle.stop()
        self.next_step()

    def on_found(self, update):
        self.update = update
        self.wait_for_idle(self.ask)

    def ask(self):
        box = QMessageBox(self.window)
        box.setWindowTitle("Atualização")
        box.setText(f"Tem uma versão nova, a {self.update.version}. Quer atualizar?")
        yes = box.addButton("Atualizar", QMessageBox.ButtonRole.AcceptRole)
        box.addButton("Depois", QMessageBox.ButtonRole.RejectRole)
        box.exec()
        if box.clickedButton() is yes:
            self.accept()

    def accept(self):
        if updates.can_install():
            self.download()
        else:
            QDesktopServices.openUrl(QUrl(updates.PAGE))

    def download(self):
        self.downloader = DownloadWorker(self.update, self.file)
        self.dialog = QProgressDialog("Baixando a atualização...", "Cancelar", 0, 100, self.window)
        self.dialog.setWindowTitle("Atualização")
        self.dialog.setWindowModality(Qt.WindowModality.WindowModal)
        self.dialog.setAutoClose(False)
        self.dialog.setAutoReset(False)
        self.dialog.setMinimumDuration(0)
        self.dialog.canceled.connect(self.cancel)
        self.downloader.progress.connect(self.on_progress)
        self.downloader.ready.connect(self.on_ready)
        self.downloader.failed.connect(self.on_failed)
        self.dialog.show()
        self.downloader.start()

    def on_progress(self, percent):
        # A late signal must not show a dialog that was closed.
        if self.dialog:
            self.dialog.setValue(percent)

    def cancel(self):
        self.downloader.cancel.set()
        self.close_dialog()

    def close_dialog(self):
        dialog, self.dialog = self.dialog, None
        if dialog:
            dialog.hide()
            dialog.deleteLater()

    def on_ready(self):
        if self.downloader.cancel.is_set():
            return
        self.close_dialog()
        self.window.show_notice("O app vai fechar, atualizar e abrir de novo")
        # The user can connect the player during the download, and that copy must finish first.
        self.wait_for_idle(self.close_and_install)

    def close_and_install(self):
        if self.window.close():
            self.installer = self.file

    def on_failed(self):
        self.close_dialog()
        self.window.show_notice("Não consegui baixar a atualização. Abra o app de novo para tentar")

    def close(self):
        self.when_idle.stop()
        if self.downloader:
            self.downloader.cancel.set()
            self.downloader.wait()
        if self.checker:
            self.checker.wait()
