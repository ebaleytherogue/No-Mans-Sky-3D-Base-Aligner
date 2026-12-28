# How to activate models in No Man’s Sky 3D Base Aligner

The browser editor loads optional part meshes when the 3D generator creates an HTML file. After installing a compatible pack, generate a fresh viewer and select **Display → Shapes**. The generated HTML embeds the meshes it loaded and works offline. If you browse another base within the generated HTML, only those already embedded meshes are available; generate a fresh editor to obtain the new base’s full model coverage.

## Where to get models

- **Separate Aligner model ZIP.** If you wish to activate 3D models, and you obtain a compatible ZIP file with a '/Models' folder, use the installation steps below. A public download for the full Aligner model pack can be found as 'NMS Object Models.zip' within [Aligner releases](https://github.com/ebaleytherogue/No-Mans-Sky-3D-Base-Aligner/releases). The pack only has base-related models. Get the ZIP directly here: [NMS.Object.Models.zip](https://github.com/ebaleytherogue/No-Mans-Sky-3D-Base-Aligner/releases/download/v1.0.0/NMS.Object.Models.zip).
- **Upstream Base Builder assets.** If you prefer to get all the models available, download the source from DjMonkey’s repository. To reproduce the catalog’s input, use revision `68c4bc945320a8cfcc4a65bff5273da66f2a24a7` and look under `src/addons/no_mans_sky_base_builder/models/`. Upstream source paths are recorded in the full pack catalog, `base-builder-catalog.json`, and include GLB files. Base Builder’s own releases are another upstream download route. Those downloads require conversion before the Aligner can use their meshes. [Base Builder repository](https://github.com/djmonkeyuk/nms-base-builder) · [Base Builder releases](https://github.com/djmonkeyuk/nms-base-builder/releases)  Please remember that DjMonkey did a hell of a lot of work on his app, and he collected many models. I am not much of a base-builder, and I haven't to date used his app, but it looks amazing, so do give it a look if you are interested.

**Redistribution rights are unverified for the converted catalog and its upstream meshes.** The converted pack includes a Base Builder MIT notice. Preserve that notice and verify that the specific assets and any third-party contributions are covered before publishing a pack or mirror. Availability of a download alone does not establish redistribution rights.

## Configure one shared library (recommended)

1. Extract an Aligner-compatible model ZIP to a location of your choice, or use an existing library without moving it. Select the directory that directly contains `manifest.json` and keep its mesh subfolders and attribution/license notices intact.
2. In the Windows Aligner, open **File > Preferences**, then browse to that directory using **3D object models location**. The displayed status confirms whether a compatible schema-1 manifest was detected; individual mesh files are checked when a base opens.
3. Optionally, open the No Man's Sky Base Replicator's Preferences and set its **3D object models location** to exactly the same directory. For example, both can use `G:\NMS\Shared Models`.
4. Save Preferences and open a base or Before/After pair. Select **Display > Shapes** when usable meshes are available.

Both applications read the same library independently without copying or modifying it. Neither application needs the other to be installed. The Aligner remembers the selected folder even when **Remember browsed locations** is disabled. Changing the preference affects the next opened base, not the active editing session. If the configured folder is moved, disconnected, or invalid, a warning appears and the viewer uses Points mode. Correct the preference or clear it to restore the default search beside the application.

## Default installation beside the Windows executable

If you leave **3D object models location** blank, the following existing installation method still works.

1. In File Explorer, locate the folder containing `NMS-Base-Aligner.exe` and `_internal`. Keep them together.
2. Right-click the model ZIP and choose **Extract All**. If the archive contains a top-level `models` folder, extract it into the executable’s folder. If the archive opens directly to `manifest.json` and mesh folders, extract those into a `models` folder beside the executable. If Explorer creates a ZIP-named wrapper folder, move the resulting `models` folder out of it.
3. Verify that the manifest is directly at `models\manifest.json`. Keep all mesh folders in the locations named by the manifest. If switching packs, back up the old folder first so the manifest and mesh files come from the same pack.

A portable installation with the full catalog can look like this. A smaller pack may have fewer mesh folders.

```text
Portable Aligner/
  NMS-Base-Aligner.exe
  _internal/
  models/
    manifest.json
    meshes/
      F_FLOOR.json
      ...
    base-builder/
      ...
    base-builder-catalog.json
    Base Builder LICENSE.txt
```

## Python source and upstream conversion

Place the same `models` folder beside `nms_base_align_3d.py`, or use the optional `--models-folder` argument to choose an existing library anywhere accessible. Keep `nms_base_align.py`, `nms_base_editor.html`, and `editor_gpu.js` beside the generator. Without the argument, the generator resolves the model directory from the script location (or executable location in a frozen build), independently of the desktop preference. An invalid explicit path emits a warning and generates a Points-only viewer.

```powershell
py -3 .\nms_base_align.py 3d "Before.nmsbase" "After.nmsbase" -o "Preview.html" --models-folder "G:\NMS\Shared Models"
```

The same argument works with a single base or a direct invocation of `nms_base_align_3d.py`. Generated HTML embeds the applicable meshes and needs no later access to the model library.

If starting from upstream assets, export or convert each desired part to a JSON mesh with `vertices` (an array of numeric XYZ triples in the part’s local coordinates) and `indices` (a flat array of zero-based triangle indices). Triangulate the geometry and bake any asset transforms needed to put it in the Aligner’s local axes and units. Compare a known part in the generated viewer to confirm orientation, scale, and origin. No upstream-to-Aligner converter was found with the Aligner source.

Save the mesh files under `models` and create a schema-1 manifest. Use the game object ID with its leading caret removed, and a relative JSON path under `models`. For example:

```json
{
  "schema": 1,
  "parts": {
    "F_FLOOR": "meshes/F_FLOOR.json"
  }
}
```

The Aligner limits each manifest or mesh file to 512,000 bytes and each mesh to 2,048 vertices and 6,144 indices. It also caps the total embedded geometry at 100,000 vertices and 300,000 indices. Parts are matched against IDs in the first base export.

## Verify activation

Use an exported base containing a part listed in the installed manifest.

### Windows portable app

1. Run `NMS-Base-Aligner.exe`.
2. Choose **File → Open single base…** and select your base export.
3. In the viewer, switch **Display** from **Points** to **Shapes**.

### Python source

From the folder containing the scripts, run this command in PowerShell. Replace the example path with the path to your base export. Choose a fresh output filename if `Model Check.html` already exists.

```powershell
py -3 .\nms_base_align_3d.py "C:\path\to\Your Base.nmsbase" -o "Model Check.html"
```

Open the newly generated HTML and switch **Display** from **Points** to **Shapes**.

A matching part should show its mesh. Parts without a usable mesh still appear as points. If **Shapes** is disabled, check for an extra ZIP wrapper or a nested `models\models` folder, a mismatched part ID, or an invalid mesh or manifest. After fixing the pack, reopen the base in the Windows app or generate a fresh HTML file from Python. Older HTML previews keep the meshes embedded when they were generated.

### Accelerated Shapes rendering

The **Display** selector is near the top of the control panel. **Remember display setting** is unchecked by default; enable it to retain Points or Shapes between openings. If remembered Shapes is unavailable for a base, Points is used without forgetting the preference.

With **Display > Shapes**, **Shapes renderer** defaults to **Automatic (GPU preferred)**. Select **WebGL 2** to explicitly try that backend (including a reported software implementation), or **Canvas (compatibility)** to use the legacy renderer. Automatic falls back when WebGL 2 cannot initialize or reports a known software adapter. **GPU resolution** offers Low, Balanced (default), and High; this changes rendering resolution only. Diagnostics show the active backend, adapter when available, draw calls, triangles, and CPU frame submission time. The three-second **Benchmark** orbits the camera and restores its original angle on completion or cancellation; use the same scene and settings to compare renderers. A software adapter or CPU frame time is not a measurement of GPU execution time.

When both Original and Proposed are visible in WebGL Shapes mode, Original is shown as a stippled ghost and coincident Proposed surfaces take precedence. Toggle either layer for an unobstructed view. Point markers, alignment controls, selections, and exports remain independent of the rendering backend.
