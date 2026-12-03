"""Portable desktop host for the existing Aligner viewer."""

import os
import sys
from pathlib import Path

from PySide6.QtCore import QBuffer, QIODevice, QRect, QSettings, QUrl
from PySide6.QtGui import QAction
from PySide6.QtWebEngineCore import (
    QWebEngineDownloadRequest, QWebEnginePage, QWebEngineProfile, QWebEngineUrlRequestInterceptor,
    QWebEngineUrlRequestJob, QWebEngineUrlScheme, QWebEngineUrlSchemeHandler,
)
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout,
    QHBoxLayout, QLineEdit, QMainWindow, QMessageBox, QPushButton, QVBoxLayout,
)

from nms_base_align_3d import AlignmentError, render_editor


VIEWER = QUrl("aligner://viewer/index.html")
BASE_FILTER = "NMSE base exports (*.nmsbase *.json);;All files (*)"


class ViewerRequests(QWebEngineUrlRequestInterceptor):
    def interceptRequest(self, request):
        url = request.requestUrl()
        if url != VIEWER and not url.toString().startswith("blob:aligner://viewer/"):
            request.block(True)


class ViewerContent(QWebEngineUrlSchemeHandler):
    def __init__(self, parent):
        super().__init__(parent)
        self.html = b"<!doctype html><title>NMS 3D Base Aligner</title>"

    def requestStarted(self, job):
        if job.requestUrl() != VIEWER:
            job.fail(QWebEngineUrlRequestJob.Error.RequestDenied)
            return
        buffer = QBuffer(job)
        buffer.setData(self.html)
        buffer.open(QIODevice.OpenModeFlag.ReadOnly)
        job.reply(b"text/html", buffer)


class ViewerPage(QWebEnginePage):
    def acceptNavigationRequest(self, url, navigation_type, is_main_frame):
        return is_main_frame and url == VIEWER

    def createWindow(self, window_type):
        return None


class AlignerWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("NMS 3D Base Aligner")
        self.resize(1200, 800)
        self.settings = QSettings("NMS 3D Base Aligner", "Windows Portable")
        if self.settings.value("preferences/remember_browsed_locations", None) is None:
            self.settings.setValue("preferences/remember_browsed_locations", True)
        self.profile = QWebEngineProfile(QApplication.instance())
        self.requests = ViewerRequests(self.profile)
        self.profile.setUrlRequestInterceptor(self.requests)
        self.content = ViewerContent(self.profile)
        self.profile.installUrlSchemeHandler(b"aligner", self.content)
        self.profile.downloadRequested.connect(self.save_export)

        self.view = QWebEngineView(self)
        self.view.setPage(ViewerPage(self.profile, self.view))
        self.setCentralWidget(self.view)
        self.view.load(VIEWER)
        self.restore_window_location()

        menu = self.menuBar().addMenu("&File")
        for label, shortcut, callback in (
            ("Open &single base…", "Ctrl+O", lambda: self.open_base(False)),
            ("Open &Before and After…", "Ctrl+Shift+O", lambda: self.open_base(True)),
            ("&Save adjusted base…", "Ctrl+S", self.request_export),
        ):
            action = QAction(label, self)
            action.setShortcut(shortcut)
            action.triggered.connect(callback)
            menu.addAction(action)
        menu.addSeparator()
        preferences = QAction("&Preferences", self)
        preferences.triggered.connect(self.show_preferences)
        menu.addAction(preferences)
        self.statusBar().showMessage("Use File to open one or two NMSE base exports.")

    def folder_value(self, key, legacy_key=None):
        folder = self.folder_preference(key, legacy_key)
        return folder if folder and Path(folder).is_dir() else ""

    def folder_preference(self, key, legacy_key=None):
        folder = self.settings.value(key, "", type=str)
        if not folder and legacy_key:
            folder = self.settings.value(legacy_key, "", type=str)
        return folder

    def remember_browsed_locations(self):
        return self.settings.value("preferences/remember_browsed_locations", True, type=bool)

    def move_to_default_location(self):
        screen = QApplication.primaryScreen()
        if screen:
            self.move(screen.availableGeometry().center() - self.rect().center())

    def restore_window_location(self):
        screen = QApplication.primaryScreen()
        if not screen:
            return
        has_position = self.settings.contains("window/x") and self.settings.contains("window/y")
        x = self.settings.value("window/x", 0, type=int)
        y = self.settings.value("window/y", 0, type=int)
        candidate = QRect(x, y, self.width(), self.height()) if has_position else QRect()
        on_screen = any(candidate.intersects(s.availableGeometry()) for s in QApplication.screens())
        if self.settings.value("preferences/remember_window_location", False, type=bool) and on_screen:
            self.move(x, y)
        else:
            self.move_to_default_location()

    def closeEvent(self, event):
        if self.settings.value("preferences/remember_window_location", False, type=bool):
            self.settings.setValue("window/x", self.x())
            self.settings.setValue("window/y", self.y())
        super().closeEvent(event)

    def choose_folder(self, field, title):
        start = field.text().strip()
        folder = QFileDialog.getExistingDirectory(self, title, start if Path(start).is_dir() else "")
        if folder:
            field.setText(folder)

    def show_preferences(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Preferences")
        form = QFormLayout()
        read_location = QLineEdit(self.folder_preference("preferences/base_files_location", "folders/open"))
        export_location = QLineEdit(self.folder_preference("preferences/adjusted_base_location", "folders/save"))

        def folder_row(field, title):
            row = QHBoxLayout()
            row.addWidget(field)
            browse = QPushButton("Browse…")
            browse.clicked.connect(lambda: self.choose_folder(field, title))
            row.addWidget(browse)
            return row

        form.addRow("Base files location (To Read)", folder_row(read_location, "Choose base files folder"))
        form.addRow("Adjusted Base files location (To Export)", folder_row(export_location, "Choose adjusted base folder"))
        remember_browsed = QCheckBox("Remember browsed locations")
        remember_browsed.setChecked(self.remember_browsed_locations())
        form.addRow(remember_browsed)
        remember_window = QCheckBox("Remember window location between sessions")
        remember_window.setChecked(self.settings.value("preferences/remember_window_location", False, type=bool))
        form.addRow(remember_window)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout = QVBoxLayout(dialog)
        layout.addLayout(form)
        layout.addWidget(buttons)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.settings.setValue("preferences/base_files_location", read_location.text().strip())
            self.settings.setValue("preferences/adjusted_base_location", export_location.text().strip())
            self.settings.setValue("preferences/remember_browsed_locations", remember_browsed.isChecked())
            was_remembering = self.settings.value("preferences/remember_window_location", False, type=bool)
            self.settings.setValue("preferences/remember_window_location", remember_window.isChecked())
            if was_remembering and not remember_window.isChecked():
                self.settings.remove("window/x")
                self.settings.remove("window/y")

    def open_base(self, paired):
        start_folder = self.folder_value("preferences/base_files_location", "folders/open")
        before, _ = QFileDialog.getOpenFileName(
            self, "Open Before base", start_folder, BASE_FILTER
        )
        if not before:
            return
        after = None
        if paired:
            after, _ = QFileDialog.getOpenFileName(
                self, "Open After base", str(Path(before).parent), BASE_FILTER
            )
            if not after:
                return
        try:
            html = render_editor(Path(before), Path(after) if after else None)
        except (AlignmentError, OSError, ValueError) as exc:
            QMessageBox.warning(self, "Cannot open base", str(exc))
            return
        if self.remember_browsed_locations():
            most_recent_folder = Path(after or before).parent
            self.settings.setValue("preferences/base_files_location", str(most_recent_folder))
        self.content.html = html.encode("utf-8")
        self.view.reload()
        self.statusBar().showMessage(Path(before).name)

    def request_export(self):
        self.view.page().runJavaScript("document.getElementById('download')?.click()")

    def save_export(self, download):
        if download.url().scheme() != "blob" or download.downloadFileName() != "Adjusted Base.nmsbase":
            download.cancel()
            return
        folder = (
            self.folder_value("preferences/adjusted_base_location", "folders/save")
            or self.folder_value("preferences/base_files_location", "folders/open")
        )
        suggested_path = str(Path(folder) / "Adjusted Base.nmsbase") if folder else "Adjusted Base.nmsbase"
        destination, _ = QFileDialog.getSaveFileName(
            self, "Save adjusted base", suggested_path, "NMSE base (*.nmsbase)"
        )
        if not destination:
            download.cancel()
            return
        path = Path(destination).absolute()
        download.setDownloadDirectory(str(path.parent))
        download.setDownloadFileName(path.name)

        def remember_completed_save(state):
            if state == QWebEngineDownloadRequest.DownloadState.DownloadCompleted and self.remember_browsed_locations():
                self.settings.setValue("preferences/adjusted_base_location", str(path.parent))

        download.stateChanged.connect(remember_completed_save)
        download.accept()


def main():
    os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = (
        "--disable-background-networking --disable-component-update "
        "--disable-sync --no-pings --no-proxy-server "
        '--host-resolver-rules="MAP * ~NOTFOUND"'
    )
    scheme = QWebEngineUrlScheme(b"aligner")
    scheme.setSyntax(QWebEngineUrlScheme.Syntax.Host)
    QWebEngineUrlScheme.registerScheme(scheme)
    app = QApplication(sys.argv)
    window = AlignerWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
