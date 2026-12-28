# No Man's Sky 3D Base Aligner - v1.4.1

This release improves base browsing, viewer controls and editing safety, and introduces optional companion application hand-offs between the 3D Base Aligner and NMS Base Replicator while keeping the two applications fully independent.

## New Features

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

### Optional NMS Base Replicator Integration

- Configure **Location of NMS Base Replicator** in **File > Preferences**. The Aligner remembers the folder between sessions and identifies whether a compatible portable executable is present.
- After saving an adjusted base, choose whether to send that file directly to Replicator as the source for a compatible workflow.
- The **File > Send Base to NMS Base Replicator** command lets you initiate a hand-off later. If the saved export is no longer current, save the adjustment before sending.
- A compatible Replicator can launch the Aligner directly in Single Base mode with a complete base selected in its viewer.

### Independent Workflows and Data Protection

- Each receiving application opens independently, leaving existing windows and editing sessions intact.
- Hand-offs transfer complete base files, not just their rendered models. Existing alignment safeguards continue to apply, and no gamesave is changed automatically.
- Adjusted exports cannot overwrite the opened input or be saved into the Replicator's temporary hand-off folder.

## Backward Compatibility

- The Windows hand-off requires compatible companion builds with the v1 protocol marker (intended Replicator v1.6.0). Preferences hides the hand-off options if no compatible Replicator is configured.
- The Aligner remains fully usable without Replicator. NMSE, standalone offline HTML, and the optional shared model library remain supported.

See the [Windows guide](README-Windows.md#optional-companion-application-hand-off) for configuration and launch instructions. Verify adjusted bases in-game using a backed-up save.
