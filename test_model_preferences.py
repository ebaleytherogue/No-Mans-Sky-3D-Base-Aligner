"""Qt preferences and File-menu loading tests with isolated INI settings."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from test_model_library import make_library, payload
from test_alignment_3d import fixture

try:
    from PySide6.QtCore import QSettings, QTimer
    from PySide6.QtWidgets import QApplication, QDialog, QDialogButtonBox, QLabel, QLineEdit, QMainWindow, QPushButton
    import aligner_desktop as desktop
except ImportError:
    desktop = None


@unittest.skipIf(desktop is None, 'Optional Qt desktop dependencies unavailable')
class ModelPreferencesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.ini = self.root / 'settings.ini'
        # Exercise the real desktop methods on a Qt window without starting a WebEngine subprocess.
        class Host(QMainWindow):
            show_preferences = desktop.AlignerWindow.show_preferences
            choose_folder = desktop.AlignerWindow.choose_folder
            folder_preference = desktop.AlignerWindow.folder_preference
            folder_value = desktop.AlignerWindow.folder_value
            remember_browsed_locations = desktop.AlignerWindow.remember_browsed_locations
            open_base = desktop.AlignerWindow.open_base
            load_selected_base = desktop.AlignerWindow.load_selected_base
            install_editor = desktop.AlignerWindow.install_editor
            browse_single_base = desktop.AlignerWindow.browse_single_base
            def choose_base_entry(self, entries):
                return entries[0]
            def replace_editor(self, *args):
                self.install_editor(*args)
            def refresh_handoff_action(self):
                pass
            def choose_single_base_source(self):
                return 'base'

        self.host = Host()
        self.addCleanup(self.host.close)
        self.host.settings = QSettings(str(self.ini), QSettings.Format.IniFormat)
        self.host.settings.setValue('preferences/remember_browsed_locations', False)
        self.host.content = SimpleNamespace(html=b'active editor')
        self.host.view = Mock()

    def dialog(self, action, accept=True):
        errors = []
        def interact():
            dialog = QApplication.activeModalWidget()
            try:
                self.assertIsInstance(dialog, QDialog)
                action(dialog)
                buttons = dialog.findChild(QDialogButtonBox)
                buttons.button(QDialogButtonBox.StandardButton.Ok if accept
                               else QDialogButtonBox.StandardButton.Cancel).click()
            except Exception as error:
                errors.append(error)
                if dialog:
                    dialog.reject()
        QTimer.singleShot(0, interact)
        self.host.show_preferences()
        if errors:
            raise errors[0]

    def test_browse_persist_cancel_clear_and_defer_reload(self):
        library = make_library(self.root / 'shared library')
        with patch.object(desktop.QFileDialog, 'getExistingDirectory', return_value=library.as_posix()):
            def browse(dialog):
                field = dialog.findChild(QLineEdit, 'modelsLocation')
                dialog.findChild(QPushButton, 'modelsLocationBrowse').click()
                self.assertEqual(field.text(), str(library))
                self.assertIn('Compatible manifest detected', dialog.findChild(QLabel, 'modelsStatus').text())
            self.dialog(browse)
        self.host.settings.sync()
        # Verify that a fresh Python/Qt process can read the stored preference.
        result = subprocess.run([sys.executable, '-B', '-c',
            'import sys; from PySide6.QtCore import QSettings; '
            'print(QSettings(sys.argv[1],QSettings.Format.IniFormat).value(sys.argv[2]))',
            str(self.ini), desktop.MODELS_PREFERENCE], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), str(library))
        # A new settings object reads the persisted location from disk.
        self.host.settings = QSettings(str(self.ini), QSettings.Format.IniFormat)
        self.assertEqual(self.host.settings.value(desktop.MODELS_PREFERENCE), str(library))
        self.assertEqual(self.host.content.html, b'active editor')
        self.host.view.reload.assert_not_called()

        def invalid(dialog):
            dialog.findChild(QLineEdit, 'modelsLocation').setText(str(self.root / 'missing'))
            self.assertIn('Points mode', dialog.findChild(QLabel, 'modelsStatus').text())
        self.dialog(invalid, accept=False)
        self.assertEqual(self.host.settings.value(desktop.MODELS_PREFERENCE), str(library))
        self.dialog(invalid)
        self.assertEqual(self.host.settings.value(desktop.MODELS_PREFERENCE), str(self.root / 'missing'))
        self.dialog(lambda dialog: dialog.findChild(QLineEdit, 'modelsLocation').clear())
        self.assertEqual(self.host.settings.value(desktop.MODELS_PREFERENCE), '')

    def test_three_sources_counts_starting_folders_and_cancel(self):
        base_dir = self.root / "bases"
        save_dir = self.root / "saves"
        other_dir = self.root / "other"
        for folder in (base_dir, save_dir, other_dir):
            folder.mkdir()
        base = fixture()
        base["Name"] = "First base"
        other = copy.deepcopy(base)
        other["Name"] = "Second base"
        other["Objects"].append(copy.deepcopy(other["Objects"][1]))
        file = other_dir / "Z.nmsbase"
        file.write_text(json.dumps(base), encoding="utf-8")
        (other_dir / "a.nmsbase").write_text(json.dumps(other), encoding="utf-8")
        (other_dir / "bad.nmsbase").write_text("not JSON", encoding="utf-8")
        save = other_dir / "save.json"
        save.write_text(json.dumps({"BaseContext": {"PlayerStateData": {
            "PersistentPlayerBases": [base, other, {"Name": "bad"}]}}}), encoding="utf-8")
        self.host.settings.setValue("preferences/base_files_location", str(base_dir))
        self.host.settings.setValue("preferences/gamesave_files_location", str(save_dir))
        self.host.settings.setValue("preferences/remember_browsed_locations", True)
        records, errors = desktop.base_entries(other_dir, "folder")
        self.assertEqual([r[0].name for r in records], ["a.nmsbase", "Z.nmsbase"])
        self.assertEqual(len(errors), 1)
        self.assertIn(f"{len(other['Objects'])} parts", desktop.entry_label(records[0]))
        self.assertIn("a.nmsbase", desktop.entry_label(records[0]))
        records, errors = desktop.base_entries(save, "gamesave")
        self.assertEqual([r[2] for r in records], [0, 1])
        self.assertEqual(len(errors), 1)
        self.assertIn("save.json / base #2", desktop.entry_label(records[1]))
        for kind, target, start, expected in (
            ("base", file, base_dir, base), ("folder", other_dir, other_dir, other),
            ("gamesave", save, save_dir, base)):
            with patch.object(self.host, "choose_single_base_source", return_value=kind), \
                    patch.object(desktop.QFileDialog, "getOpenFileName", return_value=(str(target), "")) as files, \
                    patch.object(desktop.QFileDialog, "getExistingDirectory", return_value=str(target)) as folders, \
                    patch.object(desktop.QMessageBox, "warning"):
                self.host.open_base(False)
                self.assertEqual((folders if kind == "folder" else files).call_args.args[2], str(start))
            self.assertEqual(payload(self.host.content.html.decode("utf-8"))["before"], expected)
        previous = self.host.content.html
        with patch.object(self.host, "choose_single_base_source", return_value="folder"), \
                patch.object(desktop.QFileDialog, "getExistingDirectory", return_value=str(other_dir)), \
                patch.object(desktop.QMessageBox, "warning"), \
                patch.object(self.host, "choose_base_entry", return_value=None):
            self.host.open_base(False)
        self.assertEqual(self.host.content.html, previous)
        with patch.object(self.host, "choose_single_base_source", return_value="folder"), \
                patch.object(desktop.QFileDialog, "getExistingDirectory", return_value=str(base_dir)), \
                patch.object(desktop.QMessageBox, "information") as info:
            self.host.open_base(False)
            info.assert_called_once()
        self.assertEqual(self.host.content.html, previous)

    def test_viewer_preference_defaults_and_storage(self):
        self.assertEqual(desktop.viewer_preferences(self.host.settings),
                         {"locked": True, "remember": False, "display": "points"})
        for invalid in ("null", "[]", "{", '{"locked":"false"}'):
            self.host.settings.setValue(desktop.VIEWER_PREFERENCE, invalid)
            self.assertTrue(desktop.viewer_preferences(self.host.settings)["locked"])
        chosen = {"locked": False, "remember": True, "display": "shapes"}
        self.host.settings.setValue(desktop.VIEWER_PREFERENCE, json.dumps(chosen))
        self.host.settings.sync()
        fresh = QSettings(str(self.ini), QSettings.Format.IniFormat)
        self.assertEqual(desktop.viewer_preferences(fresh), chosen)

    def test_new_single_and_paired_loads_use_current_preference(self):
        first = make_library(self.root / 'first')
        second = make_library(self.root / 'second', 'OTHER')
        before, after = self.root / 'before.nmsbase', self.root / 'after.nmsbase'
        base = fixture()
        moved = copy.deepcopy(base)
        moved['Objects'][1]['Position'][0] += 5
        before.write_text(json.dumps(base), encoding='utf-8')
        after.write_text(json.dumps(moved), encoding='utf-8')
        for folder, paired, expected in ((first, False, {'FLOOR'}), (second, True, {'OTHER'}),
                                          (self.root / 'missing', False, set())):
            self.host.settings.setValue(desktop.MODELS_PREFERENCE, str(folder))
            selections = [(str(before), '')] + ([(str(after), '')] if paired else [])
            with patch.object(desktop.QFileDialog, 'getOpenFileName', side_effect=selections):
                self.host.open_base(paired)
            data = payload(self.host.content.html.decode('utf-8'))
            self.assertEqual(set(data['models']), expected)
            self.assertEqual(data['before'], base)
            self.assertEqual(data['after'], moved if paired else None)
            if not expected:
                self.assertIn('Points mode', self.host.statusBar().currentMessage())
        self.assertEqual(self.host.view.reload.call_count, 3)


if __name__ == '__main__':
    unittest.main()
