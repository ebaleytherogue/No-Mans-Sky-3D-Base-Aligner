"""Companion protocol and desktop hand-off regression checks."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
from types import SimpleNamespace

import companion_handoff as protocol
from test_alignment_3d import fixture
from test_model_library import payload
import test_model_preferences as preferences_tests

desktop = preferences_tests.desktop


class ProtocolTests(unittest.TestCase):
    def test_marker_and_launch_with_spaces_and_unicode(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder) / "Replicator with spaces"
            folder.mkdir()
            exe = folder / protocol.REPLICATOR_EXE
            self.assertIsNone(protocol.replicator_status(folder)[0])
            exe.touch()
            self.assertIsNone(protocol.replicator_status(folder)[0])
            marker = folder / protocol.MARKER_NAME
            marker.write_text("NMS_BASE_HANDOFF_V1:aligner", encoding="utf-8")
            self.assertIsNone(protocol.replicator_status(folder)[0])
            marker.write_text(protocol.REPLICATOR_MARKER + "\n", encoding="utf-8")
            self.assertEqual(protocol.replicator_status(folder)[0], exe)
            base = folder / "adjusted café base.nmsbase"
            base.write_text(json.dumps(fixture()), encoding="utf-8")
            with patch.object(protocol.subprocess, "Popen") as popen, \
                    patch.object(protocol, "allow_foreground") as foreground:
                protocol.launch_replicator(folder, base)
                popen.assert_called_once_with([str(exe.resolve()), "--source-base", str(base.resolve())],
                                              cwd=str(folder.resolve()), shell=False)
                foreground.assert_called_once_with(popen.return_value.pid)
                with self.assertRaises(FileNotFoundError):
                    protocol.launch_replicator(folder, folder / "missing.nmsbase")
            self.assertEqual(protocol.parse_desktop_args(["--open-base", str(base)]).open_base, base)
            self.assertIsNone(protocol.parse_desktop_args([]).open_base)

    def test_snapshot_destination_boundary(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "hand-off"
            with patch.object(protocol, "TEMP_SNAPSHOT_ROOT", root):
                self.assertTrue(protocol.is_snapshot_destination(root / "unique" / "base.nmsbase"))
                self.assertFalse(protocol.is_snapshot_destination(root.parent / "hand-off-other" / "base.nmsbase"))


@unittest.skipIf(desktop is None, "Optional Qt desktop dependencies unavailable")
class HandoffDesktopTests(unittest.TestCase):
    # Use the existing isolated Qt harness without creating a WebEngine subprocess.
    setUpClass = classmethod(preferences_tests.ModelPreferencesTests.setUpClass.__func__)
    setUp = preferences_tests.ModelPreferencesTests.setUp
    dialog = preferences_tests.ModelPreferencesTests.dialog

    def prepare(self):
        for name in ("open_handoff_base", "request_send_to_replicator",
                     "confirm_send_to_replicator", "save_export"):
            setattr(self.host, name, getattr(desktop.AlignerWindow, name).__get__(self.host))
        self.host.request_export = Mock()
        self.host._input_paths = ()
        self.host._last_saved_export = None
        self.host._editor_generation = 0
        self.folder = self.root / "replicator folder"
        self.folder.mkdir()
        (self.folder / protocol.REPLICATOR_EXE).touch()
        (self.folder / protocol.MARKER_NAME).write_text(protocol.REPLICATOR_MARKER, encoding="utf-8")
        self.base = self.root / "source café.nmsbase"
        self.record = fixture()
        self.record["Owner"] = {"UID": "synthetic", "LID": "keep"}
        self.record["Objects"].append(dict(self.record["Objects"][1], ObjectID="^U_SWITCHPROX"))
        self.base.write_text(json.dumps(self.record), encoding="utf-8")

    def test_preference_and_direct_open(self):
        self.prepare()
        from PySide6.QtWidgets import QLabel, QLineEdit, QPushButton
        with patch.object(desktop.QFileDialog, "getExistingDirectory", return_value=str(self.folder)):
            def browse(dialog):
                dialog.findChild(QPushButton, "replicatorLocationBrowse").click()
                self.assertEqual(dialog.findChild(QLineEdit, "replicatorLocation").text(), str(self.folder))
                self.assertIn("Compatible", dialog.findChild(QLabel, "replicatorStatus").text())
            self.dialog(browse)
        self.assertEqual(self.host.settings.value(desktop.REPLICATOR_PREFERENCE), str(self.folder))
        self.host.settings.setValue("preferences/base_files_location", "normal folder")
        self.assertTrue(self.host.open_handoff_base(self.base))
        data = payload(self.host.content.html.decode("utf-8"))
        self.assertEqual(data["before"], self.record)
        self.assertIsNone(data["after"])
        self.assertEqual(self.host._input_paths, (self.base,))
        self.assertEqual(self.host.settings.value("preferences/base_files_location"), "normal folder")
        with patch.object(desktop.QMessageBox, "warning") as warning:
            self.assertFalse(self.host.open_handoff_base(self.root / "missing.nmsbase"))
            warning.assert_called_once()
        self.assertEqual(payload(self.host.content.html.decode("utf-8"))["before"], self.record)
        self.dialog(lambda d: d.findChild(QLineEdit, "replicatorLocation").clear(), accept=False)
        self.assertEqual(self.host.settings.value(desktop.REPLICATOR_PREFERENCE), str(self.folder))
        self.dialog(lambda d: d.findChild(QLineEdit, "replicatorLocation").clear())
        self.assertEqual(self.host.settings.value(desktop.REPLICATOR_PREFERENCE), "")

    def test_menu_reuses_only_exact_saved_export(self):
        self.prepare()
        self.host.settings.setValue(desktop.REPLICATOR_PREFERENCE, str(self.folder))
        self.host.open_handoff_base(self.base)
        saved = self.root / "adjusted.nmsbase"
        saved.write_text(json.dumps(self.record), encoding="utf-8")
        self.host._last_saved_export = saved
        self.host.confirm_send_to_replicator = Mock()
        js = self.host.view.page().runJavaScript
        self.host.request_send_to_replicator()
        js.call_args.args[1](saved.read_text(encoding="utf-8"))
        self.host.confirm_send_to_replicator.assert_called_once_with(saved)
        self.host.request_export.assert_not_called()
        self.host.request_send_to_replicator()
        js.call_args.args[1]("changed")
        self.host.request_export.assert_called_once()
        self.host.request_send_to_replicator()
        js.call_args.args[1](None)
        self.assertEqual(self.host.request_export.call_count, 2)

    def test_menu_visibility_requires_compatible_companion(self):
        self.prepare()
        self.host.send_action = Mock()
        self.host.refresh_handoff_action = desktop.AlignerWindow.refresh_handoff_action.__get__(self.host)
        self.host.refresh_handoff_action()
        self.host.send_action.setVisible.assert_called_with(False)
        self.host.settings.setValue(desktop.REPLICATOR_PREFERENCE, str(self.folder))
        self.host.refresh_handoff_action()
        self.host.send_action.setVisible.assert_called_with(True)
        self.host.send_action.setEnabled.assert_called_with(False)
        self.host.open_handoff_base(self.base)
        self.host.send_action.setEnabled.assert_called_with(True)
        (self.folder / protocol.MARKER_NAME).unlink()
        self.host.refresh_handoff_action()
        self.host.send_action.setVisible.assert_called_with(False)

    def test_save_completion_cancellation_and_input_protection(self):
        self.prepare()
        self.host.open_handoff_base(self.base)
        self.host.confirm_send_to_replicator = Mock()
        download = Mock()
        download.url().scheme.return_value = "blob"
        download.downloadFileName.return_value = "Adjusted Base.nmsbase"
        for destination in ("", str(self.base)):
            with patch.object(desktop.QFileDialog, "getSaveFileName", return_value=(destination, "")), \
                    patch.object(desktop.QMessageBox, "warning"):
                self.host.save_export(download)
        with patch.object(protocol, "TEMP_SNAPSHOT_ROOT", self.root / "temporary"), \
                patch.object(desktop.QFileDialog, "getSaveFileName",
                             return_value=(str(self.root / "temporary" / "base.nmsbase"), "")), \
                patch.object(desktop.QMessageBox, "warning"):
            self.host.save_export(download)
        self.assertEqual(download.cancel.call_count, 3)
        download.accept.assert_not_called()
        saved = self.root / "adjusted.nmsbase"
        with patch.object(desktop.QFileDialog, "getSaveFileName", return_value=(str(saved), "")):
            self.host.save_export(download)
        download.accept.assert_called_once()
        completed = download.stateChanged.connect.call_args.args[0]
        with patch.object(desktop.QTimer, "singleShot", side_effect=lambda _, fn: fn()):
            completed(desktop.QWebEngineDownloadRequest.DownloadState.DownloadInterrupted)
            self.host.confirm_send_to_replicator.assert_not_called()
            completed(desktop.QWebEngineDownloadRequest.DownloadState.DownloadCompleted)
        self.host.confirm_send_to_replicator.assert_called_once_with(saved)
        self.assertEqual(self.host._last_saved_export, saved)
        self.assertEqual(json.loads(self.base.read_text(encoding="utf-8")), self.record)

    def test_confirmation_and_launch_error(self):
        self.prepare()
        self.host.settings.setValue(desktop.REPLICATOR_PREFERENCE, str(self.folder))
        with patch.object(desktop, "launch_replicator") as launch, \
                patch.object(desktop.QMessageBox, "question",
                             return_value=desktop.QMessageBox.StandardButton.No):
            self.host.confirm_send_to_replicator(self.base)
            launch.assert_not_called()
        with patch.object(desktop, "launch_replicator", side_effect=OSError("mock launch failure")), \
                patch.object(desktop.QMessageBox, "question",
                             return_value=desktop.QMessageBox.StandardButton.Yes), \
                patch.object(desktop.QMessageBox, "warning") as warning:
            self.host.confirm_send_to_replicator(self.base)
            warning.assert_called_once()


if __name__ == "__main__":
    unittest.main()
