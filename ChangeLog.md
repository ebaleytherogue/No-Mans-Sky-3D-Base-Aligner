# ChangeLog

## Unreleased - targeting v1.4.1

### Browse and Preview Bases

Open a single base from an individual .nmsbase file, a folder of base files, or a decoded gamesave JSON. The Windows selection list includes base names, filenames, and saved part counts before opening; search by name or filename. Counts include every saved object entry, including the Base Computer and hidden connections or logic devices.

- The source-specific browsing preferences continue to supply the starting folder. Invalid records are skipped and reported, and canceling does not replace the active base.
- The standalone HTML editor can browse locally selected files and folders through browser file pickers. It uses only the models already embedded in the generated editor.
- The separate Before/After and direct companion hand-off workflows are preserved.

### Viewer Layout and Persistent Display Preferences

Display is now near the top of the control panel, with renderer, GPU resolution, diagnostics and benchmark grouped immediately beneath it. Adjustment axis, rotation and movement controls are grouped below Reset View.

- **Remember display setting** is off by default. Enable it to retain Points or Shapes across base openings and Windows sessions. If a base has no usable models, Points is used without forgetting a remembered Shapes choice.
- The standalone browser editor remembers these choices where browser storage is available.

### Default-On Base Movement Lock

**Lock Base in Place** is enabled by default and retained across base openings and Windows sessions. Intentionally uncheck it before moving or rotating the whole base or selected pieces, or applying measured alignment.

- Camera movement, selection, visibility, highlighting and other inspection tools remain available while locked. Undo, Redo, Reset to original and movement commits require unlocking.
- Locking preserves committed adjustments; they can still be exported. Unapplied movement remains visible but cannot be applied or exported while locked.
- Standalone HTML uses browser storage where available and defaults to locked if no valid preference is present.

### Optional Base Replicator Companion Hand-Off

The Windows applications can pass complete base files between one another without merging their workflows. In **File > Preferences**, configure **Location of NMS Base Replicator** to enable hand-off options when a compatible Replicator portable build is detected.

- After a successful adjusted-base export, choose whether to send the saved file to Replicator as a source for a compatible workflow. **File > Send Base to NMS Base Replicator** also allows a later hand-off, reusing the last saved file only when it still matches the current exportable base; otherwise, save the current adjustment first.
- Replicator can launch Aligner directly in Single Base mode with a complete .nmsbase file. Incoming hand-offs do not change normal browsing preferences, and the original application remains open.
- Both applications continue to work independently. A compatible hand-off protocol marker is required; old, missing or incompatible companion builds do not enable the hand-off. Separate receiver windows protect active workflows and unsaved edits.
- Hand-offs do not automatically modify gamesaves or replicate bases. The Aligner protects its opened input files and the Replicator's temporary snapshot folder from adjusted-export overwrites.

## v1.3.0 - release date not recorded

### GPU-Accelerated 3D Shapes Rendering

Shapes mode now uses native WebGL 2 by default when a compatible hardware renderer is available. Repeated construction pieces share cached model geometry and are drawn in spatially grouped instances, eliminating the previous CPU per-triangle rendering bottleneck and its 65,000-face limit on the accelerated path.

- Choose **Automatic (GPU preferred)**, **WebGL 2**, or **Canvas (compatibility)**. Automatic falls back when WebGL 2 is unavailable, fails, or reports a known software renderer; context loss also falls back safely.
- Choose Low, Balanced, or High GPU resolution without affecting the base geometry, editing coordinates, or exported file. Viewer diagnostics report the active backend, available adapter information, cached meshes, draw calls, submitted triangles, CPU frame submission time, and fallback reason.
- Run a three-second orbit benchmark to compare renderer performance. The benchmark restores the camera when it finishes or is canceled and does not change construction, selection, or editing history.
- Original and Proposed geometry are rendered independently, with a stippled Original ghost when both layers are visible. Coincident Proposed geometry takes precedence. Selection colors, point fallbacks, ground guides, connection indicators, and editing safeguards remain available.
- Both the Windows app and newly generated standalone HTML operate offline with the existing optional shared models library. No new rendering dependency or change to adjusted-base exports is required.

## v1.2.3 - 2026-12-26

### Configurable Shared 3D Object Models Library

The Windows application's **File > Preferences** now includes a **3D object models location**. Choose an Aligner-compatible models folder once and optionally point the No Man's Sky Base Replicator at the same library, avoiding duplicate model collections.

- The folder is remembered between sessions, with Windows-style paths and compatibility feedback for its schema-1 manifest.
- If the field is empty, the Aligner continues to discover the optional `models` folder beside the executable. An invalid or unavailable custom folder displays a warning and uses Points mode rather than silently switching libraries.
- Model changes apply the next time a base or Before/After pair is opened, leaving an active editing session undisturbed. Shapes remain available only when the loaded base has usable mesh matches; unmatched parts remain visible as points.
- Standalone HTML generation supports the optional `--models-folder` argument and embeds applicable meshes for offline use. Without the argument, script-relative discovery remains unchanged.
- Both applications can read the same library independently. Model files, base geometry, ownership, and adjusted-export behavior are unchanged.

## v1.2.2 - 2026-12-26

### Hidden Logic Objects in Selective Alignment

Rectangle and circle selections now track electrical logic devices that were hidden when the area was selected. Before applying or exporting an affected selective move or rotation, the editor identifies the excluded devices by type and count and offers three choices: include them in the move, move only the selected pieces, or cancel. This helps prevent proximity switches, other switches, and power inverters from being unintentionally left behind.

- Hidden-device review respects Replace, Add, Remove, and Clear selection, and remains stable when changing the camera view or visibility filters.
- The safeguard applies to single-file and Before/After workflows in both the Windows application and standalone browser editor, including direct export.
- Including hidden devices uses the same movement and rotation as the selected pieces. Existing connection attachment handling is preserved; cables and pipes follow their original sockets rather than being selected as ordinary parts.
- Whole-base alignment continues to move hidden objects without requiring a selection confirmation, while the Base Computer remains fixed.

### Independent Electrical Visibility Controls

The combined electrical and logic visibility filter has been replaced with two independent viewer controls: **Hide electrical and supply connections** and **Hide electrical logic objects**.

- The connection filter covers electrical wires, teleporter cables, and supply pipes.
- The logic filter covers proximity, wall, button, pressure, and automatic switches, power inverters, and ByteBeat switches. Other physical equipment remains visible.
- Both controls default to showing objects; hiding them never removes their records from the base or exported file.

### Distinct Single-Base Source Selection

The **Open single base** workflow now asks whether the user is opening an individual base file or a gamesave JSON before opening the corresponding file browser.

- Each choice uses its appropriate file type and configured starting folder.
- Canceling the source choice returns to the viewer without opening a file.
- Updated the Windows guide to describe the source choices and folder behavior.

### More Tolerant Before and After Matching

Before and After validation now allows small numeric differences in exported positions and orientation vectors. This prevents insignificant floating-point variation from blocking the measured alignment workflow.

- Allows up to **0.01 position units** of difference in the base position and **0.001 position units** for individual object positions.
- Allows orientation differences up to **0.001 degrees** for `Forward`, `Up`, and `At` vectors while retaining scale checks.
- Galactic addresses must still match exactly.

### Choose a Measured Alignment Reference

When multiple objects have changed between otherwise compatible Before and After files, the application now lists the changed objects and lets the user choose one for the **Measured Alignment** function, or cancel the selection.

- The list identifies each candidate by object ID and its Before and After indices.
- The selected object supplies the measured correction; other objects’ separate movements do not contribute additional measured corrections.
- When an object ID occurs multiple times, the application pairs candidates by nearest position and identifies those pairings for review.
- Added or deleted parts and changes to the Base Computer continue to prevent measured alignment.
