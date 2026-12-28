"""Full 3D correction from one existing part; creates an offline HTML editor."""
import argparse
import copy
import json
import math
import sys
from collections import Counter
from pathlib import Path
from nms_base_align import AlignmentError, FLAG, read_base, flag


# Numeric tolerances for values that can be re-serialized with tiny float drift.
BASE_POSITION_TOLERANCE = 0.01
OBJECT_POSITION_TOLERANCE = 0.001
ORIENTATION_TOLERANCE_DEGREES = 0.001
VECTOR_SCALE_REL_TOLERANCE = 1e-5


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def cross(a, b):
    return [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]


def unit(v):
    length = math.sqrt(dot(v, v))
    if length < 1e-9:
        raise AlignmentError('Reference has a zero or degenerate orientation vector.')
    return [x/length for x in v]


def frame(obj):
    up, at = unit(obj['Up']), unit(obj['At'])
    if abs(dot(up, at)) > 1e-4:
        raise AlignmentError('Reference Up and At must be perpendicular. Choose a regular building part, not wiring.')
    right = unit(cross(up, at))
    return [right, up, unit(cross(right, up))]


def rotation(a, b):
    old, new = frame(a), frame(b)
    for field in ('Up', 'At'):
        if not math.isclose(dot(a[field], a[field]), dot(b[field], b[field]),
                            rel_tol=VECTOR_SCALE_REL_TOLERANCE, abs_tol=1e-8):
            raise AlignmentError('Reference scale changed. Move and rotate the existing part without resizing it.')
    return [[sum(new[k][i]*old[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def mv(matrix, vector):
    return [dot(row, vector) for row in matrix]


def vector_distance(a, b):
    return math.sqrt(sum((x-y) ** 2 for x, y in zip(a, b)))


def orientation_equal(a, b):
    length_a = math.sqrt(dot(a, a))
    length_b = math.sqrt(dot(b, b))
    if length_a < 1e-9 or length_b < 1e-9:
        return length_a == length_b
    if not math.isclose(length_a, length_b, rel_tol=VECTOR_SCALE_REL_TOLERANCE, abs_tol=1e-8):
        return False
    cosine = max(-1.0, min(1.0, dot(a, b) / (length_a * length_b)))
    return math.degrees(math.acos(cosine)) <= ORIENTATION_TOLERANCE_DEGREES


def validate(before, after):
    if before.get('GalacticAddress') != after.get('GalacticAddress'):
        raise AlignmentError('Base identity field GalacticAddress changed between exports.')
    for key in ('Position', 'Forward'):
        for base in (before, after):
            value = base.get(key)
            if (not isinstance(value, list) or len(value) != 3
                    or any(not isinstance(n, (int, float)) or not math.isfinite(n) for n in value)):
                raise AlignmentError(f'Base identity field {key} is missing or invalid.')
    if vector_distance(before['Position'], after['Position']) > BASE_POSITION_TOLERANCE:
        raise AlignmentError('Base identity field Position changed beyond the 0.01-unit tolerance.')
    if not orientation_equal(before['Forward'], after['Forward']):
        raise AlignmentError('Base identity field Forward changed beyond the 0.001-degree tolerance.')
    before_flag, after_flag = flag(before), flag(after)
    if (not geometry_equal(before_flag, after_flag)
            or {k: v for k, v in before_flag.items() if k not in ('Position', 'Up', 'At')}
            != {k: v for k, v in after_flag.items() if k not in ('Position', 'Up', 'At')}):
        raise AlignmentError('The Base Computer changed. Leave it untouched during calibration.')
    if Counter(o['ObjectID'] for o in before['Objects'] if not is_wiring(o)) != Counter(o['ObjectID'] for o in after['Objects'] if not is_wiring(o)):
        raise AlignmentError('Parts were added or deleted. Move and rotate one existing part only.')


def geometry_equal(a, b):
    return (a['ObjectID'] == b['ObjectID']
            and vector_distance(a['Position'], b['Position']) <= OBJECT_POSITION_TOLERANCE
            and orientation_equal(a['Up'], b['Up'])
            and orientation_equal(a['At'], b['At']))


# Electrical wire geometry can change when a powered reference is moved.
WIRE_IDS = frozenset({'^U_POWERLINE', '^U_PORTALLINE', '^U_PIPELINE'})


def is_wiring(obj):
    return obj['ObjectID'] in WIRE_IDS


def wiring_pairs(before, after):
    remaining = {j for j, obj in enumerate(after['Objects']) if is_wiring(obj)}
    pairs = {}
    # Preserve exact matches first; pair remaining wires by ID/export order.
    for i, obj in enumerate(before['Objects']):
        if not is_wiring(obj):
            continue
        j = next((j for j in sorted(remaining) if geometry_equal(obj, after['Objects'][j])), None)
        if j is not None:
            pairs[i] = j
            remaining.remove(j)
    for i, obj in enumerate(before['Objects']):
        if is_wiring(obj) and i not in pairs:
            j = next((j for j in sorted(remaining) if obj['ObjectID'] == after['Objects'][j]['ObjectID']), None)
            if j is None:
                continue
            pairs[i] = j
            remaining.remove(j)
    return pairs


def _matched_objects(before, after):
    old, new = before['Objects'], after['Objects']
    matches = wiring_pairs(before, after)
    remaining = {j for j, obj in enumerate(new) if not is_wiring(obj)}
    for i, obj in enumerate(old):
        if i in matches or is_wiring(obj):
            continue
        options = [j for j in sorted(remaining) if geometry_equal(obj, new[j])]
        if options:
            j = options[0]
            matches[i] = j
            remaining.remove(j)
    unmatched = [i for i in range(len(old)) if i not in matches and not is_wiring(old[i])]
    return matches, unmatched, remaining


def changed_reference_pairs(before, after):
    """Return matched non-wiring pairs whose geometry changed beyond tolerance."""
    validate(before, after)
    old, new = before['Objects'], after['Objects']
    _, unmatched, remaining = _matched_objects(before, after)
    changed = []
    ids = sorted({old[i]['ObjectID'] for i in unmatched})
    for object_id in ids:
        old_group = [i for i in unmatched if old[i]['ObjectID'] == object_id]
        new_group = [j for j in sorted(remaining) if new[j]['ObjectID'] == object_id]
        if len(old_group) != len(new_group):
            raise AlignmentError('Parts were added or deleted. Move existing parts only.')
        # Match repeated ObjectIDs by closest position first; break ties by index.
        edges = sorted(
            (vector_distance(old[i]['Position'], new[j]['Position']), i, j)
            for i in old_group for j in new_group
        )
        used_old, used_new = set(), set()
        for _, i, j in edges:
            if i in used_old or j in used_new:
                continue
            used_old.add(i)
            used_new.add(j)
            changed.append((i, j))
        if len(used_old) != len(old_group):
            raise AlignmentError(f'Could not match changed {object_id} objects between exports.')
        remaining.difference_update(used_new)
    return changed


def reference_pairs(before, after, selector=None):
    validate(before, after)
    old, new = before['Objects'], after['Objects']
    matches, _, _ = _matched_objects(before, after)
    changed = changed_reference_pairs(before, after)
    if selector:
        if ':' in selector:
            try:
                i, j = map(int, selector.split(':'))
                if i < 0 or j < 0:
                    raise ValueError()
                old[i], new[j]
            except (ValueError, IndexError):
                raise AlignmentError('Use zero-based before:after indices for --reference.')
        else:
            aa = [i for i, o in enumerate(old) if o['ObjectID'] == selector]
            bb = [j for j, o in enumerate(new) if o['ObjectID'] == selector]
            if len(aa) != 1 or len(bb) != 1:
                raise AlignmentError('Reference ID is not unique; use before:after indices.')
            i, j = aa[0], bb[0]
        candidates = [(i, j)]
    elif changed:
        candidates = changed
    else:
        candidates = [(i, j) for i, j in matches.items() if old[i]['ObjectID'] != FLAG and not is_wiring(old[i])]
    valid = []
    candidate_errors = []
    for i, j in candidates:
        a, b = old[i], new[j]
        if a['ObjectID'] == FLAG or is_wiring(a) or a['ObjectID'] != b['ObjectID']:
            if selector:
                raise AlignmentError('Reference must identify the same non-computer, non-wiring part in both exports.')
            continue
        if not changed and not geometry_equal(a, b):
            raise AlignmentError('Reference indices do not match the same unchanged part.')
        if changed and (i, j) not in changed:
            raise AlignmentError('Select one of the changed objects as the measured reference.')
        try:
            rotation(a, b)
        except AlignmentError as exc:
            if selector or (changed and len(candidates) == 1):
                raise
            candidate_errors.append(exc)
            continue
        valid.append((i, j))
    if not valid:
        if candidate_errors:
            raise candidate_errors[0]
        raise AlignmentError('No reliable reference found. Choose an existing part with perpendicular, nonzero Up/At vectors.')
    return valid


def align(before, after, pair, axes=(True, True, True), apply_rotation=True):
    i, j = pair
    a, b = before['Objects'][i], after['Objects'][j]
    same_orientation = all(orientation_equal(a[key], b[key]) for key in ('Up', 'At'))
    r = rotation(a, b) if apply_rotation and not same_orientation else None
    shift = [(y-x) if enabled else 0 for x, y, enabled in zip(a['Position'], b['Position'], axes)]
    result = copy.deepcopy(after)
    # Ignore After wire movement: transform the original wiring exactly once.
    wire_matches = wiring_pairs(before, after)
    # Retain every original segment, even if moving a device removed/rebuilt
    # segments in After. Keep matched After properties where available.
    for old_index, new_index in wire_matches.items():
        for field in ('Position', 'Up', 'At'):
            result['Objects'][new_index][field] = copy.deepcopy(before['Objects'][old_index][field])
    kept = [k for k, obj in enumerate(after['Objects']) if not is_wiring(obj) or k in wire_matches.values()]
    result['Objects'] = [result['Objects'][k] for k in kept] + [
        copy.deepcopy(obj) for i, obj in enumerate(before['Objects'])
        if is_wiring(obj) and i not in wire_matches]
    j = kept.index(j)
    for index, obj in enumerate(result['Objects']):
        if obj['ObjectID'] == FLAG or index == j:
            continue
        if r:
            offset = [x-y for x, y in zip(obj['Position'], a['Position'])]
            obj['Position'] = [x+y for x, y in zip(mv(r, offset), a['Position'])]
            for field in ('Up', 'At'):
                obj[field] = mv(r, obj[field])
        if any(shift):
            obj['Position'] = [x+y for x, y in zip(obj['Position'], shift)]
    return result


def read_model_json(path):
    with path.open('rb') as stream:
        data = stream.read(512_001)
    if len(data) > 512_000:
        raise ValueError('Model pack file exceeds size limit.')
    return json.loads(data)


def default_models_folder():
    return Path(sys.executable if getattr(sys, 'frozen', False) else __file__).resolve().parent / 'models'


def model_manifest(root):
    """Return the schema-1 part map, or None for an unavailable/incompatible library."""
    try:
        manifest = read_model_json(Path(root) / 'manifest.json')
    except (OSError, ValueError, RecursionError):
        return None
    if not isinstance(manifest, dict) or type(manifest.get('schema')) is not int or manifest['schema'] != 1:
        return None
    entries = manifest.get('parts')
    return entries if isinstance(entries, dict) else None


def model_folder_valid(folder):
    return bool(folder) and model_manifest(folder) is not None


def load_models(root, objects, *, on_invalid=None):
    root = Path(root)
    entries = model_manifest(root)
    if entries is None:
        if on_invalid:
            on_invalid(f'No compatible manifest at {root}. Using Points mode.')
        return {}
    models = {}
    remaining_vertices = 100_000
    remaining_indices = 300_000
    for part_id in dict.fromkeys(obj['ObjectID'].removeprefix('^') for obj in objects if not is_wiring(obj)):
        relative = entries.get(part_id)
        if not isinstance(relative, str):
            continue
        try:
            path = Path(relative)
            if path.anchor or '..' in path.parts or path.suffix.lower() != '.json':
                continue
            target = (root / path).resolve()
            if not target.is_relative_to(root.resolve()):
                continue
            mesh = read_model_json(target)
        except (OSError, ValueError, RuntimeError):
            continue
        if not isinstance(mesh, dict):
            continue
        vertices, indices = mesh.get('vertices'), mesh.get('indices')
        if not isinstance(vertices, list) or not 3 <= len(vertices) <= min(2048, remaining_vertices):
            continue
        if not all(isinstance(v, list) and len(v) == 3 and
                   all(type(x) in (int, float) and -100_000 <= x <= 100_000 for x in v)
                   for v in vertices):
            continue
        if (not isinstance(indices, list) or not 3 <= len(indices) <= min(6144, remaining_indices)
                or len(indices) % 3
                or not all(type(i) is int and 0 <= i < len(vertices) for i in indices)):
            continue
        models[part_id] = {'vertices': vertices, 'indices': indices}
        remaining_vertices -= len(vertices)
        remaining_indices -= len(indices)
    return models


def render_editor(before_path, after_path=None, reference=None, *, models_folder=None, on_model_warning=None):
    before = read_base(before_path)
    after = read_base(after_path) if after_path else copy.deepcopy(before)
    pairs = reference_pairs(before, after, reference)
    filenames = {
        'before': Path(before_path).name,
        'after': Path(after_path).name if after_path else '',
    }
    selected_reference = None
    if reference and after_path and pairs[0] in changed_reference_pairs(before, after):
        selected_reference = pairs[0]
    return render_editor_data(before, after if after_path else None, pairs, filenames, selected_reference,
                              models_folder=models_folder, on_model_warning=on_model_warning)


def render_editor_data(before, after, pairs, filenames=None, selected_reference=None, *,
                       models_folder=None, on_model_warning=None):
    # An explicit library always wins, even when it is unavailable. Do not silently
    # use a different pack; absent optional default models remain a normal condition.
    root = Path(models_folder) if models_folder else default_models_folder()
    models = load_models(root, before['Objects'],
                         on_invalid=on_model_warning if models_folder else None)
    payload = json.dumps({'before': before, 'after': after,
                          'pairs': pairs, 'models': models,
                          'filenames': filenames or {'before': '', 'after': ''},
                          'selectedReference': selected_reference},
                         allow_nan=False).replace('<', '\\u003c').replace('&', '\\u0026')
    template_path = Path(__file__).with_name('nms_base_editor.html')
    try:
        template = template_path.read_text(encoding='utf-8')
    except FileNotFoundError:
        raise AlignmentError(
            f'Missing browser editor template: {template_path}. '
            'Restore nms_base_editor.html from the original download beside '
            'nms_base_align.py and nms_base_align_3d.py, then rerun this command. '
            'Keep this template for future runs; use a different name for the generated viewer.'
        ) from None
    renderer_path = template_path.with_name('editor_gpu.js')
    try:
        renderer = renderer_path.read_text(encoding='utf-8')
    except FileNotFoundError:
        raise AlignmentError(f'Missing local WebGL renderer: {renderer_path}. Restore editor_gpu.js beside the editor template.') from None
    return template.replace('/*EDITOR_GPU*/', renderer).replace('/*BASE_DATA*/null', payload)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('before', type=Path)
    parser.add_argument('after', type=Path, nargs='?', help='optional corrected export; omit for manual editing')
    parser.add_argument('-o', '--output', type=Path, required=True, help='new offline .html editor')
    parser.add_argument('--reference', help='unique ^ObjectID or zero-based before:after indices')
    parser.add_argument('--models-folder', type=Path,
                        help='optional schema-1 models library; defaults to models beside the script')
    parser.add_argument('--overwrite', action='store_true')
    args = parser.parse_args()
    try:
        before = read_base(args.before)
        after = read_base(args.after) if args.after else copy.deepcopy(before)
        pairs = reference_pairs(before, after, args.reference)
        if args.output.suffix.lower() != '.html':
            raise AlignmentError('Editor output must have an .html extension.')
        if args.output.resolve() in (p.resolve() for p in (args.before, args.after) if p):
            raise AlignmentError('Output must not replace an input.')
        if args.output.exists() and not args.overwrite:
            raise AlignmentError('Output exists; choose another name or use --overwrite.')
        filenames = {
            'before': args.before.name,
            'after': args.after.name if args.after else '',
        }
        html = render_editor_data(before, after if args.after else None, pairs, filenames,
                                  models_folder=args.models_folder,
                                  on_model_warning=lambda message: print(f'Warning: {message}', file=sys.stderr))
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(html, encoding='utf-8')
        print(f'Created {args.output}. Open it in your browser; select the reference, refine, then download the adjusted base.')
    except (AlignmentError, OSError, ValueError) as exc:
        parser.exit(2, f'Error: {exc}\n')


if __name__ == '__main__':
    main()

