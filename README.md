# No-Mans-Sky-3D-Base-Aligner

See walkthrough video at https://youtu.be/1q_TYTSEzFk 

Align and adjust No Man's Sky bases exported through Vector Commander's NMSE. Transfer construction between bases, repair a shifted or tilted base, or adjust placement manually in an offline browser editor.

## Importing, Shelving, and Replicating Your Bases

If you wish to manipulate bases, import and export your and other travelers' bases, in your gamesave file, use my [No-Mans-Sky-Base-Replicator](https://github.com/ebaleytherogue/No-Mans-Sky-Base-Replicator) project.

### Optional companion application hand-off (Windows)

Set **File > Preferences > Location of NMS Base Replicator** to the folder containing its compatible portable executable. After successfully saving an adjusted .nmsbase, choose whether to send it to Replicator as a workflow source. You can also use **File > Send Base to NMS Base Replicator** later. A compatible Replicator can send a viewed base directly to Aligner in Single Base mode. Both programs stay independent, and no gamesave is automatically changed. See [Windows companion hand-off](README-Windows.md#optional-companion-application-hand-off) for setup, compatibility, and safety details.

## Choose a workflow

| Goal | Workflow | Inputs |
| --- | --- | --- |
| Copy construction to another owned base | [Two-object transfer](NMS_Base_Aligner_Run_Guide.md#transfer-between-bases) | Four exports; two repositioned reference objects |
| Repair an existing base's position and orientation | [Full 3D repair](NMS_Base_Aligner_Run_Guide.md#repair-an-existing-base) | Before/After exports; one existing part moved and rotated |
| Adjust a base manually in the browser | [Manual adjustment](NMS_Base_Aligner_Run_Guide.md#manual-browser-adjustment) | One export; optionally load an After export later |
| Repair only an affected area | [Selective Alignment](NMS_Base_Aligner_Run_Guide.md#selective-alignment) | Either browser workflow; select pieces; supported connections follow automatically |

## Models ZIP File
 If you want to use the 'shapes' option, download the models.zip file from https://github.com/ebaleytherogue/No-Mans-Sky-3D-Base-Aligner/releases/download/v1.0.0/NMS.Object.Models.zip . Extract the compatible models library once and select its folder (containing `manifest.json`) in **File > Preferences > 3D object models location**. The same folder can be selected in the No Man's Sky Base Replicator without duplicating the library. Leave the field blank to use the existing `models` folder beside the executable. The standalone HTML generator also accepts `--models-folder` and embeds meshes offline. See [How to activate models](How_to_activate_models.md) for details.

## Windows Portable Version
Visit the 'Releases' section (right frame of GitHub) and grab this version, as it is much easier to use, in that you do not need to work with .bat files or the command line.

## Browser features

Whole-base alignment is the default scope; the Base Computer stays fixed. **Lock Base in Place** is on by default. Uncheck it intentionally before translating, rotating, applying measured alignment, or undoing/resetting geometry. The lock persists across Windows sessions and in standalone HTML where browser storage is available. You may still inspect, select and export committed adjustments while locked; unlock to apply or export pending movement. The viewer opens with **Drag action** set to **Orbit camera**. In single-file mode, the **Alignment scope** controls remain available. When Selective Alignment is enabled, applying movement moves only the selected construction pieces; choose **Move whole base** to return to whole-base scope. In two-file mode, the measured X/Y/Z translation and rotation options control the correction calculated from the two exports. The editor includes a selectable pivot, Undo, Redo, Reset, camera presets, and downloadable exports.

Check **Enable Selective Alignment** to select pieces with a rectangle, circle, or individual clicks. Add/remove selection controls refine membership; camera changes preserve it. Electrical wires (`^U_POWERLINE`), short-range teleporter cables (`^U_PORTALLINE`), and supply pipes (`^U_PIPELINE`) are excluded from selection. Matched endpoints follow their sockets when attached objects move. Free ends and unattached junctions stay fixed during selective movement. If a single-file move affects an unresolved connection, **Cancel** leaves the move unapplied and **Move anyway** applies it while preserving the unresolved record.

Inspection controls include **Find a part** search by object ID, type, or index; optional lowest/highest part-origin highlights; and independent **Hide electrical and supply connections** (wires, teleporter cables, supply pipes) and **Hide electrical logic objects** (switches, inverters and ByteBeat switches) display filters. Both filters are unchecked by default; hidden objects remain in the base data and adjusted export.

When a selective rectangle or circle contains hidden logic devices, the editor remembers those area hits and offers to include the devices, move only the selected pieces, or cancel before an affected alignment or export. Wires and pipes continue to follow their original socket attachments. Whole-base movement includes hidden objects automatically, with the Base Computer fixed. See the [Run Guide](NMS_Base_Aligner_Run_Guide.md#selective-alignment) for selection behavior and [viewer controls](NMS_Base_Aligner_Run_Guide.md#browser-controls-and-export) for visibility settings.

Coordinates use X/Z horizontally and Y vertically. Camera direction does not redefine those axes. The [coordinate explanation](NMS_Base_Aligner_Run_Guide.md#coordinates-and-axes) is included in the Run Guide.


### Accelerated Shapes rendering

With **Display > Shapes**, **Shapes renderer** defaults to **Automatic (GPU preferred)**. Select **WebGL 2** to explicitly try that backend (including a reported software implementation), or **Canvas (compatibility)** to use the legacy renderer. Automatic falls back when WebGL 2 cannot initialize or reports a known software adapter. **GPU resolution** offers Low, Balanced (default), and High; this changes rendering resolution only. Diagnostics show the active backend, adapter when available, draw calls, triangles, and CPU frame submission time. The three-second **Benchmark** orbits the camera and restores its original angle on completion or cancellation; use the same scene and settings to compare renderers. A software adapter or CPU frame time is not a measurement of GPU execution time.

When both Original and Proposed are visible in WebGL Shapes mode, Original is shown as a stippled ghost and coincident Proposed surfaces take precedence. Toggle either layer for an unobstructed view. Point markers, alignment controls, selections, and exports remain independent of the rendering backend.

## Requirements

Python 3.9 or newer and NMSE exports are required. No extra Python packages are needed. Keep `nms_base_align.py`, `nms_base_align_3d.py`, `nms_base_editor.html`, and `editor_gpu.js` together for the 3D tools. The generated browser editor works offline.

The tools write new output files without modifying input exports or game saves. Generated HTML contains private base data. Regenerate the HTML after updating the editor template: previously generated pages do not acquire new features automatically.

Import the result through NMSE and verify placement, electrical power, short-range teleporter links, and supply flow in-game using a backed-up save. Automated geometry and browser tests do not establish in-game connectivity.

Use **Ground Reference** in either viewer mode to compare part heights against adjustable guides. The primary plane starts at the Base Computer's local Y = 0. The optional lower plane follows it at the configured depth. Both are visual guides, with no measured terrain data.

See the [Run Guide](NMS_Base_Aligner_Run_Guide.md) for preparation, commands, editor controls, alignment limits, and developer checks.

[AI Disclosure](AI_Disclosure.md)

### Viewer browsing and display

The Windows **Open single base** picker supports individual base files, folders of .nmsbase files and decoded gamesave JSON, with saved object counts before opening. The standalone generated HTML has a **Browse and Preview Bases** button for local file and folder selection where supported; it cannot use Windows preference folders or load additional mesh files automatically. **Remember display setting** is unchecked by default; enable it to remember Points or Shapes. A base without usable meshes falls back to Points without clearing the remembered Shapes preference.
