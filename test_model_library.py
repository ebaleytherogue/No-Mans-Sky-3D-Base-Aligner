"""Regression coverage for the optional, read-only shared mesh library."""
import copy
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import nms_base_align_3d as aligner
from test_alignment_3d import fixture, part


def payload(html):
    return json.loads(re.search(r'const DATA=(.*?);\n', html).group(1))


def make_library(root, part_id='FLOOR', size=1):
    root.mkdir(parents=True)
    (root / 'manifest.json').write_text(json.dumps({
        'schema': 1, 'parts': {part_id: 'mesh.json'},
    }), encoding='utf-8')
    (root / 'mesh.json').write_text(json.dumps({
        'vertices': [[0, 0, 0], [size, 0, 0], [0, size, 0]],
        'indices': [0, 1, 2],
    }), encoding='utf-8')
    return root


class ModelLibraryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.default = self.root / 'models'
        self.base = fixture()
        self.after = copy.deepcopy(self.base)
        self.after['Objects'][1]['Position'][0] += 5

    def render(self, folder=None, paired=False, warning=None):
        after = self.after if paired else None
        pairs = aligner.reference_pairs(self.base, after or self.base)
        return payload(aligner.render_editor_data(
            self.base, after, pairs, models_folder=folder, on_model_warning=warning))

    def test_default_discovery_when_unconfigured(self):
        with patch.object(aligner, 'default_models_folder', return_value=self.default):
            warnings = []
            self.assertEqual(self.render(warning=warnings.append)['models'], {})
            make_library(self.default)
            self.assertEqual(set(self.render('')['models']), {'FLOOR'})
            self.assertEqual(warnings, [])
        with patch.object(aligner.sys, 'frozen', True, create=True), \
                patch.object(aligner.sys, 'executable', str(self.root / 'app.exe')):
            self.assertEqual(aligner.default_models_folder(), self.default)
        with patch.object(aligner, '__file__', str(self.root / 'nms_base_align_3d.py')):
            self.assertEqual(aligner.default_models_folder(), self.default)

    def test_custom_precedence_switching_partial_and_moved(self):
        make_library(self.default, 'FLOOR')
        custom = make_library(self.root / 'shared library', 'OTHER', 2)
        second = make_library(self.root / 'second', 'FLOOR', 3)
        warnings = []
        original_files = {p.name: p.read_bytes() for p in custom.iterdir()}
        with patch.object(aligner, 'default_models_folder', return_value=self.default):
            self.assertTrue(aligner.model_folder_valid(custom))
            self.assertEqual(set(self.render(custom)['models']), {'OTHER'})
            self.assertEqual(self.render(second)['models']['FLOOR']['vertices'][1], [3, 0, 0])
            self.assertEqual({p.name: p.read_bytes() for p in custom.iterdir()}, original_files)
            custom.rename(self.root / 'moved')
            self.assertEqual(self.render(custom, warning=warnings.append)['models'], {})
            self.assertIn('Points mode', warnings[0])
            self.assertFalse(aligner.model_folder_valid(custom))
            self.assertEqual(set(self.render('')['models']), {'FLOOR'})

    def test_invalid_manifest_meshes_and_path_traversal(self):
        library = make_library(self.root / 'library')
        manifest = library / 'manifest.json'
        for invalid in ('not JSON', '{"schema":2,"parts":{}}', '{"schema":true,"parts":{}}',
                        '{"schema":1,"parts":[]}', ' ' * 512001):
            manifest.write_text(invalid, encoding='utf-8')
            self.assertFalse(aligner.model_folder_valid(library))
            self.assertEqual(self.render(library)['models'], {})
        manifest.write_text(json.dumps({'schema': 1, 'parts': {
            'FLOOR': '../outside.json', 'OTHER': 'missing.json',
        }}), encoding='utf-8')
        self.assertTrue(aligner.model_folder_valid(library))
        (self.root / 'outside.json').write_bytes((library / 'mesh.json').read_bytes())
        self.assertEqual(self.render(library)['models'], {})
        manifest.write_text('{"schema":1,"parts":{"FLOOR":"mesh.json"}}', encoding='utf-8')
        (library / 'mesh.json').write_text('{"vertices":[],"indices":[]}', encoding='utf-8')
        self.assertEqual(self.render(library)['models'], {})

    def test_wiring_only_library_does_not_enable_shapes(self):
        self.base['Objects'].append(part('^U_POWERLINE', [1, 2, 3]))
        library = make_library(self.root / 'wiring', 'U_POWERLINE')
        self.assertEqual(self.render(library)['models'], {})

    def test_viewer_payload_isolation_single_and_pair(self):
        library = make_library(self.root / 'shared')
        snapshot = copy.deepcopy((self.base, self.after))
        for paired in (False, True):
            with self.subTest(paired=paired):
                without = self.render(self.root / 'missing', paired)
                with_models = self.render(library, paired)
                self.assertEqual(set(with_models.pop('models')), {'FLOOR'})
                self.assertEqual(without.pop('models'), {})
                self.assertEqual(with_models, without)
        self.assertEqual((self.base, self.after), snapshot)

    def test_cli_embeds_meshes_and_warns_without_failing(self):
        library = make_library(self.root / 'shared library')
        before = self.root / 'before.nmsbase'
        after = self.root / 'after.nmsbase'
        before.write_text(json.dumps(self.base), encoding='utf-8')
        after.write_text(json.dumps(self.after), encoding='utf-8')
        origin = Path(aligner.__file__).parent
        for name, extra, paired in (('nms_base_align_3d.py', [], False),
                                    ('nms_base_align.py', ['3d'], True)):
            with self.subTest(command=name):
                out = self.root / (name + '.html')
                cmd = [sys.executable, '-B', str(origin / name), *extra, str(before),
                       *([str(after)] if paired else []), '-o', str(out),
                       '--models-folder', str(library)]
                result = subprocess.run(cmd, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                html = out.read_text(encoding='utf-8')
                self.assertIn('class EditorGPU', html)
                self.assertIn('drawElementsInstanced', html)
                self.assertNotIn('/*EDITOR_GPU*/', html)
                self.assertNotIn('<script src=', html)
                self.assertEqual(set(payload(html)['models']), {'FLOOR'})
                self.assertEqual(payload(out.read_text(encoding='utf-8'))['after'],
                                 self.after if paired else None)
        library.rename(self.root / 'relocated')
        self.assertIn('FLOOR', payload(out.read_text(encoding='utf-8'))['models'])
        result = subprocess.run([*cmd, '--overwrite'], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('Points mode', result.stderr)
        self.assertEqual(payload(out.read_text(encoding='utf-8'))['models'], {})


if __name__ == '__main__':
    unittest.main()
