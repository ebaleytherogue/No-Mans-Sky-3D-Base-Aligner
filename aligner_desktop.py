"""Portable desktop host for the existing Aligner viewer."""

import json
import os
import sys
from pathlib import Path

from PySide6.QtCore import QBuffer, QIODevice, QRect, QSettings, QTimer, QUrl
from PySide6.QtGui import QAction
from PySide6.QtWebEngineCore import (
    QWebEngineDownloadRequest, QWebEnginePage, QWebEngineProfile, QWebEngineUrlRequestInterceptor,
    QWebEngineUrlRequestJob, QWebEngineUrlScheme, QWebEngineUrlSchemeHandler,
)
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog,
    QHBoxLayout, QLabel, QLineEdit, QMainWindow, QMessageBox, QPushButton, QInputDialog, QSizePolicy,
    QRadioButton, QVBoxLayout,
)

from nms_base_align import read_base, validate_base_data
from nms_base_align_3d import (
    AlignmentError, changed_reference_pairs, reference_pairs, render_editor_data,
    default_models_folder, model_folder_valid,
)
from companion_handoff import (
    activate_foreground, is_snapshot_destination, launch_replicator,
    parse_desktop_args, replicator_status, same_path,
)


VIEWER = QUrl("aligner://viewer/index.html")
BASE_FILTER = "NMSE base exports (*.nmsbase *.json);;All files (*)"
MODELS_PREFERENCE = "preferences/3d_object_models_location"
REPLICATOR_PREFERENCE = "preferences/replicator_location"


def normalize_model_folder(folder):
    folder = folder.strip()
    return os.path.normpath(folder) if folder else ""


def model_preference_status(folder):
    folder = normalize_model_folder(folder)
    if folder:
        if model_folder_valid(folder):
            return "Compatible manifest detected; individual meshes are checked when opening a base."
        return "No compatible manifest detected. The viewer will use Points mode."
    if model_folder_valid(default_models_folder()):
        return "Using the default models folder beside the application; compatible manifest detected."
    return "Default models folder has no compatible manifest. The viewer will use Points mode."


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
        self._input_paths = ()
        self._last_saved_export = None
        self._editor_generation = 0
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
        self.send_action = QAction("Send Base to NMS Base Replicator", self)
        self.send_action.triggered.connect(self.request_send_to_replicator)
        menu.addAction(self.send_action)
        menu.aboutToShow.connect(self.refresh_handoff_action)
        self.refresh_handoff_action()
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

    def refresh_handoff_action(self):
        exe, _ = replicator_status(self.folder_preference(REPLICATOR_PREFERENCE))
        self.send_action.setVisible(exe is not None)
        self.send_action.setEnabled(bool(self._input_paths))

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

    def choose_folder(self, field, title, normalize=lambda value: value):
        start = field.text().strip()
        folder = QFileDialog.getExistingDirectory(self, title, start if Path(start).is_dir() else "")
        if folder:
            field.setText(normalize(folder))

    def show_preferences(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Preferences")
        dialog.setSizeGripEnabled(True)
        screen = QApplication.primaryScreen()
        available_width = screen.availableGeometry().width() if screen else 980
        dialog.setMinimumWidth(min(650, available_width))
        layout = QVBoxLayout(dialog)
        read_location = QLineEdit(self.folder_preference("preferences/base_files_location", "folders/open"), dialog)
        export_location = QLineEdit(self.folder_preference("preferences/adjusted_base_location", "folders/save"), dialog)
        gamesave_location = QLineEdit(self.folder_preference("preferences/gamesave_files_location"), dialog)
        models_location = QLineEdit(normalize_model_folder(self.folder_preference(MODELS_PREFERENCE)), dialog)
        models_location.setObjectName("modelsLocation")
        replicator_location = QLineEdit(
            normalize_model_folder(self.folder_preference(REPLICATOR_PREFERENCE)), dialog)
        replicator_location.setObjectName("replicatorLocation")
        replicator_location.setClearButtonEnabled(True)

        def folder_row(label, field, title, normalize=lambda value: value):
            field.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            field.setToolTip(field.text())
            field.textChanged.connect(field.setToolTip)
            row = QHBoxLayout()
            row.addWidget(field, 1)
            browse = QPushButton("Browse…", dialog)
            browse.clicked.connect(lambda: self.choose_folder(field, title, normalize))
            if field.objectName():
                browse.setObjectName(field.objectName() + "Browse")
            row.addWidget(browse)
            layout.addWidget(QLabel(label, dialog))
            layout.addLayout(row)

        folder_row("Base files location (To Read)", read_location, "Choose base files folder")
        folder_row("Adjusted Base files location (To Export)", export_location, "Choose adjusted base folder")
        folder_row("Gamesave files location", gamesave_location, "Choose gamesave files folder")
        # Model selection is independent of the remember-browsed-locations option.
        folder_row("3D object models location", models_location, "Choose 3D object models folder",
                   normalize_model_folder)
        models_status = QLabel(dialog)
        models_status.setObjectName("modelsStatus")
        models_status.setWordWrap(True)
        models_location.textChanged.connect(lambda value: models_status.setText(model_preference_status(value)))
        models_location.editingFinished.connect(
            lambda: models_location.setText(normalize_model_folder(models_location.text())))
        models_status.setText(model_preference_status(models_location.text()))
        layout.addWidget(models_status)
        models_help = QLabel("Clear this field to use the default folder beside the application. "
                             "Changes apply when opening a base.", dialog)
        models_help.setWordWrap(True)
        layout.addWidget(models_help)
        folder_row("Location of NMS Base Replicator", replicator_location,
                   "Choose NMS Base Replicator application folder", normalize_model_folder)
        replicator_feedback = QLabel(dialog)
        replicator_feedback.setObjectName("replicatorStatus")
        replicator_feedback.setWordWrap(True)
        replicator_location.textChanged.connect(
            lambda value: replicator_feedback.setText(replicator_status(value)[1]))
        replicator_location.editingFinished.connect(
            lambda: replicator_location.setText(normalize_model_folder(replicator_location.text())))
        replicator_feedback.setText(replicator_status(replicator_location.text())[1])
        layout.addWidget(replicator_feedback)
        remember_browsed = QCheckBox("Remember browsed locations", dialog)
        remember_browsed.setChecked(self.remember_browsed_locations())
        layout.addWidget(remember_browsed)
        remember_window = QCheckBox("Remember window location between sessions", dialog)
        remember_window.setChecked(self.settings.value("preferences/remember_window_location", False, type=bool))
        layout.addWidget(remember_window)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel, dialog
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        dialog.resize(min(980, max(min(760, available_width), int(available_width * 0.82))), 540)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.settings.setValue("preferences/base_files_location", read_location.text().strip())
            self.settings.setValue("preferences/adjusted_base_location", export_location.text().strip())
            self.settings.setValue("preferences/gamesave_files_location", gamesave_location.text().strip())
            self.settings.setValue(MODELS_PREFERENCE, normalize_model_folder(models_location.text()))
            self.settings.setValue(REPLICATOR_PREFERENCE, normalize_model_folder(replicator_location.text()))
            self.settings.setValue("preferences/remember_browsed_locations", remember_browsed.isChecked())
            was_remembering = self.settings.value("preferences/remember_window_location", False, type=bool)
            self.settings.setValue("preferences/remember_window_location", remember_window.isChecked())
            if was_remembering and not remember_window.isChecked():
                self.settings.remove("window/x")
                self.settings.remove("window/y")
            self.refresh_handoff_action()

    def open_base(self, paired):
        source_kind = "base"
        if not paired:
            source_kind = self.choose_single_base_source()
            if source_kind is None:
                return

        if source_kind == "gamesave":
            preference_key = "preferences/gamesave_files_location"
            start_folder = self.folder_value(preference_key)
            file_filter = "Gamesave JSON (*.json);;All files (*)"
            title = "Open gamesave file"
        else:
            preference_key = "preferences/base_files_location"
            start_folder = self.folder_value(preference_key, "folders/open")
            file_filter = BASE_FILTER
            title = "Open Before base" if paired else "Open single base file"

        before, _ = QFileDialog.getOpenFileName(
            self, title, start_folder, file_filter
        )
        if not before:
            return
        selected_folder = str(Path(before).parent)
        # When the gamesave folder has not been set (or no longer exists), the
        # first selected gamesave establishes it regardless of the remember toggle.
        if source_kind == "gamesave" and not self.folder_value(preference_key):
            self.settings.setValue(preference_key, selected_folder)
        try:
            before_base, before_label = self.load_selected_base(Path(before))
        except (AlignmentError, OSError, ValueError) as exc:
            QMessageBox.warning(self, "Cannot open base", str(exc))
            return
        if before_base is None:
            return
        after = None
        after_base = None
        if paired:
            after, _ = QFileDialog.getOpenFileName(
                self, "Open After base", str(Path(before).parent), BASE_FILTER
            )
            if not after:
                return
            try:
                after_base, _ = self.load_selected_base(Path(after))
            except (AlignmentError, OSError, ValueError) as exc:
                QMessageBox.warning(self, "Cannot open base", str(exc))
                return
            if after_base is None:
                return
        try:
            selected_reference = None
            model_warnings = []
            model_options = {
                "models_folder": self.folder_preference(MODELS_PREFERENCE),
                "on_model_warning": model_warnings.append,
            }
            if after_base is None:
                html = render_editor_data(
                    before_base, None, reference_pairs(before_base, before_base),
                    {"before": before_label, "after": ""},
                    **model_options,
                )
            else:
                candidates = reference_pairs(before_base, after_base)
                moved = changed_reference_pairs(before_base, after_base)
                if moved and len(candidates) > 1:
                    choices = [
                        f"{before_base['Objects'][i]['ObjectID']} - Before #{i} -> After #{j}"
                        for i, j in candidates
                    ]
                    repeated_ids = {
                        before_base["Objects"][i]["ObjectID"]
                        for i, _ in candidates
                        if sum(1 for candidate_i, _ in candidates
                               if before_base["Objects"][candidate_i]["ObjectID"]
                               == before_base["Objects"][i]["ObjectID"]) > 1
                    }
                    prompt = (
                        "More than one object has changed between the two base files. "
                        "Please select the one item to use for the ‘Measured Alignment’ function.\n\n"
                        "The other changes will not contribute separate measured movements."
                    )
                    if repeated_ids:
                        prompt += "\n\nRepeated ObjectIDs are paired by nearest position; review the Before and After indices."
                    choice, accepted = QInputDialog.getItem(
                        self,
                        "Choose Measured Alignment Reference",
                        prompt,
                        choices,
                        0,
                        False,
                    )
                    if not accepted:
                        return
                    selected_reference = candidates[choices.index(choice)]
                html = render_editor_data(
                    before_base, after_base, candidates,
                    {"before": before_label, "after": Path(after).name},
                    selected_reference=selected_reference,
                    **model_options,
                )
        except (AlignmentError, OSError, ValueError) as exc:
            QMessageBox.warning(self, "Cannot open base", str(exc))
            return
        if self.remember_browsed_locations() and (paired or source_kind == "base"):
            most_recent_folder = Path(after or before).parent
            self.settings.setValue("preferences/base_files_location", str(most_recent_folder))
        elif self.remember_browsed_locations() and source_kind == "gamesave":
            self.settings.setValue(preference_key, selected_folder)
        self.install_editor(html, before_label, model_warnings, (before, after))

    def install_editor(self, html, before_label, model_warnings, paths):
        self._input_paths = tuple(Path(path).resolve() for path in paths if path)
        self._last_saved_export = None
        self._editor_generation = getattr(self, "_editor_generation", 0) + 1
        self.content.html = html.encode("utf-8")
        self.view.reload()
        self.refresh_handoff_action()
        if model_warnings:
            self.statusBar().setToolTip(model_warnings[0])
            self.statusBar().showMessage(
                "Configured 3D models unavailable or incompatible. Using Points mode; check File > Preferences.")
        else:
            self.statusBar().setToolTip("")
            self.statusBar().showMessage(before_label)

    def open_handoff_base(self, path):
        """Load the complete incoming base without changing normal folder preferences."""
        try:
            path = Path(path).resolve(strict=True)
            if path.suffix.lower() != ".nmsbase" or not path.is_file():
                raise AlignmentError("The companion must provide a complete .nmsbase file.")
            base = read_base(path)
            warnings = []
            html = render_editor_data(
                base, None, reference_pairs(base, base),
                {"before": path.name, "after": ""},
                models_folder=self.folder_preference(MODELS_PREFERENCE),
                on_model_warning=warnings.append,
            )
            self.install_editor(html, path.name, warnings, (path,))
            return True
        except (AlignmentError, OSError, ValueError, RuntimeError) as exc:
            QMessageBox.warning(self, "Cannot open handed-off base", str(exc))
            return False

    def bring_to_foreground(self):
        if self.isMinimized():
            self.showNormal()
        self.raise_()
        self.activateWindow()
        activate_foreground(int(self.winId()))

    def load_selected_base(self, path):
        """Load one NMSE export, or select one base from an exported gamesave JSON."""
        if path.suffix.lower() != ".json":
            return read_base(path), path.name

        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise AlignmentError(f"Cannot read {path}: {exc}") from exc

        # Preserve the existing workflow for single-base JSON exports.
        if isinstance(data, dict) and isinstance(data.get("Objects"), list):
            return read_base(path), path.name

        candidates = find_gamesave_bases(data)
        if not candidates:
            raise AlignmentError(
                f"{path} does not contain any bases in BaseContext.PlayerStateData.PersistentPlayerBases."
            )

        dialog = QDialog(self)
        dialog.setWindowTitle("Select a base")
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel("Choose a base from this gamesave:", dialog))
        choices = QComboBox(dialog)
        for index, base in candidates:
            name = base_name(base) or f"Unnamed base {index + 1}"
            base_type = base.get("BaseType", {})
            if isinstance(base_type, dict):
                base_type = base_type.get("PersistentBaseTypes", "")
            if isinstance(base_type, str) and base_type:
                name = f"{name} — {base_type}"
            choices.addItem(f"{name} (base #{index + 1})", index)
        layout.addWidget(choices)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        screen = QApplication.primaryScreen()
        available_width = screen.availableGeometry().width() if screen else 980
        dialog.resize(min(980, max(min(760, available_width), int(available_width * 0.82))), 150)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return None, None

        selected_index = choices.currentData()
        selected = next(base for index, base in candidates if index == selected_index)
        # Validate the selected record using the same checks as .nmsbase files.
        validate_base_data(selected, f"base #{selected_index + 1} in {path.name}")
        return selected, path.name

    def choose_single_base_source(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Open Single Base")
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel("Choose the source for the single base:", dialog))
        base_file = QRadioButton("From Single Base File", dialog)
        gamesave_file = QRadioButton("From Gamesave File", dialog)
        base_file.setChecked(True)
        layout.addWidget(base_file)
        layout.addWidget(gamesave_file)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel, dialog
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        dialog.adjustSize()
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return None
        return "gamesave" if gamesave_file.isChecked() else "base"

    def request_export(self):
        self.view.page().runJavaScript("document.getElementById('download')?.click()")

    def request_send_to_replicator(self):
        """Reuse a saved export only if it still matches the current exportable base."""
        exe, status = replicator_status(self.folder_preference(REPLICATOR_PREFERENCE))
        if exe is None:
            self.refresh_handoff_action()
            QMessageBox.warning(self, "Companion unavailable", status)
            return
        if not self._input_paths:
            return
        path = self._last_saved_export
        generation = self._editor_generation

        def check_saved(snapshot):
            if generation != self._editor_generation:
                return
            if path is not None and isinstance(snapshot, str):
                try:
                    if path.read_text(encoding="utf-8") == snapshot:
                        self.confirm_send_to_replicator(path)
                        return
                except (OSError, UnicodeError):
                    pass
            # Use the normal export pipeline, including hidden-object review.
            # Its completion handler will offer the hand-off; cancellation sends nothing.
            self.request_export()

        self.view.page().runJavaScript(
            "typeof handoffSnapshot === 'function' ? handoffSnapshot() : null", check_saved)

    def confirm_send_to_replicator(self, path):
        folder = self.folder_preference(REPLICATOR_PREFERENCE)
        exe, _ = replicator_status(folder)
        if exe is None:
            self.refresh_handoff_action()
            return
        if QMessageBox.question(
            self, "Send Base to NMS Base Replicator",
            f"Send this saved base to a workflow in NMS Base Replicator?\n\n{path}",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        ) != QMessageBox.StandardButton.Yes:
            return
        try:
            read_base(path)
            launch_replicator(folder, path)
        except (AlignmentError, OSError, ValueError, RuntimeError) as exc:
            QMessageBox.warning(self, "Cannot send base", str(exc))
            return
        self.statusBar().showMessage("Replicator launch requested; the saved base is unchanged.")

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
        if not path.suffix:
            path = path.with_suffix(".nmsbase")
        try:
            if path.suffix.lower() != ".nmsbase":
                raise ValueError("Save the adjusted base with a .nmsbase extension.")
            if is_snapshot_destination(path) or any(same_path(path, source) for source in self._input_paths):
                raise ValueError("Choose a new destination outside the original input and temporary hand-off folders.")
            # The native dialog confirmed the typed path, not an automatically appended extension.
            if str(path) != str(Path(destination).absolute()) and path.exists():
                raise ValueError("That .nmsbase already exists. Choose it explicitly or use a new filename.")
        except (OSError, RuntimeError, ValueError) as exc:
            download.cancel()
            QMessageBox.warning(self, "Cannot save adjusted base", str(exc))
            return
        download.setDownloadDirectory(str(path.parent))
        download.setDownloadFileName(path.name)
        generation = self._editor_generation

        def completed_save(state):
            if state != QWebEngineDownloadRequest.DownloadState.DownloadCompleted:
                return
            if self.remember_browsed_locations():
                self.settings.setValue("preferences/adjusted_base_location", str(path.parent))
            if generation == self._editor_generation:
                self._last_saved_export = path
            # A canceled dialog or failed download never triggers this callback.
            QTimer.singleShot(0, lambda: self.confirm_send_to_replicator(path))

        download.stateChanged.connect(completed_save)
        download.accept()


def find_gamesave_bases(data):
    """Find the PersistentPlayerBases collection in a decoded NMS gamesave."""
    def find_collection(value):
        if isinstance(value, dict):
            bases = value.get("PersistentPlayerBases")
            if isinstance(bases, (list, dict)):
                return bases
            for child in value.values():
                found = find_collection(child)
                if found is not None:
                    return found
        elif isinstance(value, list):
            for child in value:
                found = find_collection(child)
                if found is not None:
                    return found
        return None

    collection = find_collection(data)
    if isinstance(collection, list):
        return [(index, base) for index, base in enumerate(collection) if isinstance(base, dict)]
    if isinstance(collection, dict):
        result = []
        for ordinal, (key, base) in enumerate(collection.items()):
            if not isinstance(base, dict):
                continue
            try:
                index = int(key)
            except (TypeError, ValueError):
                index = ordinal
            result.append((index, base))
        return result
    return []


def base_name(base):
    name = base.get("Name", "")
    if isinstance(name, dict):
        name = name.get("Value", "")
    return name.strip() if isinstance(name, str) else ""


def main():
    args = parse_desktop_args(sys.argv[1:])
    os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = (
        "--disable-background-networking --disable-component-update "
        "--disable-sync --no-pings --no-proxy-server "
        '--host-resolver-rules="MAP * ~NOTFOUND"'
    )
    scheme = QWebEngineUrlScheme(b"aligner")
    scheme.setSyntax(QWebEngineUrlScheme.Syntax.Host)
    QWebEngineUrlScheme.registerScheme(scheme)
    app = QApplication([sys.argv[0]])
    window = AlignerWindow()
    if args.open_base is not None:
        def receive_handoff(_ok):
            # Wait for the initial empty viewer load before replacing its content.
            window.view.loadFinished.disconnect(receive_handoff)
            window.bring_to_foreground()
            window.open_handoff_base(args.open_base)
        window.view.loadFinished.connect(receive_handoff)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
