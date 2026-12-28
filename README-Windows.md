# NMS 3D Base Aligner for Windows

Extract the portable ZIP and run `NMS-Base-Aligner.exe`. Keep the `_internal` folder beside it. Use the File menu to open one base for manual editing or both Before and After for measured correction. **Open single base** offers **Single base file (.nmsbase)**, **Folder of base files**, or **Gamesave JSON file**. The first option also accepts a single-base JSON export. The searchable list shows names, filenames and saved part counts (all saved object entries, including hidden objects and the Base Computer) before opening. Folder mode lists valid .nmsbase files directly in the chosen folder; gamesave mode lets you select a base from a decoded gamesave. Canceling leaves the current editor intact. The viewer can also add After after opening a single base. The open filename or filenames appear at the upper right of the viewer. Use **Save adjusted base** or the viewer's existing download button to choose a destination for the adjusted export.

Choose **File > Preferences** to set the **Base files location (To Read)**, **Adjusted Base files location (To Export)**, and **Gamesave files location** folders. If no gamesave folder is set, the first gamesave you choose sets it to that file's containing folder. With **Remember browsed locations** enabled, later file choices update the corresponding folder preference; with it disabled, later browsing does not change the saved folder values. **Remember window location between sessions** restores the window's last screen position when enabled. When disabled, the window opens centered on the primary screen.

In either mode, **Ground Reference** starts at the Base Computer's local Y = 0. Enter an elevation or choose **Move ground plane** under **Drag action** and drag vertically in the viewer. The optional lower plane follows at the configured depth. These visual guides use no measured terrain data and are excluded from saved base files.

The viewer opens with **Drag action** set to **Orbit camera**. **Lock Base in Place**, immediately below the electrical visibility filters, is enabled by default and persists between base openings and application sessions. Uncheck it intentionally before moving, rotating, applying measured alignment, undoing, redoing or resetting geometry. Camera controls, inspection and selection still work when locked. Committed adjustments remain exportable; unlock before committing or exporting a pending preview. If you inspect a different selection while a transformation is frozen, its original movement scope is restored on unlock to prevent an unexpected shift. The **Alignment scope** controls remain available in single-file mode; when Selective Alignment is enabled, applying movement moves only the selected construction pieces. The independent **Hide electrical and supply connections** and **Hide electrical logic objects** controls can reduce visual clutter without deleting any objects. If a rectangle or circle selection contains hidden logic devices, the viewer offers to include them before applying movement or exporting (including **File > Save adjusted base**). Choose Yes to include the devices, No to move only selected pieces, or Cancel to return to the editor. Connections still follow their attached sockets. Whole-base movement includes hidden objects automatically, with the Base Computer fixed. See the [Run Guide](NMS_Base_Aligner_Run_Guide.md#selective-alignment) for selection behavior and [viewer controls](NMS_Base_Aligner_Run_Guide.md#browser-controls-and-export) for other controls.

For optional meshes, set **3D object models location** in **File > Preferences** to the directory containing a compatible `manifest.json`. You can select the same folder in the No Man's Sky Base Replicator; neither application modifies the library or requires the other. The preference is saved between sessions independently of **Remember browsed locations**. Clear it to restore discovery of the `models` folder beside the EXE.

Preferences reports whether a compatible manifest was detected. If a configured folder becomes unavailable or invalid, the viewer opens in Points mode with a warning rather than using another library. Open a new base or Before/After pair to apply changes to the preference without disturbing an active edit. Switch **Display** to **Shapes** when usable meshes exist; parts without meshes remain points. See [How to activate models](How_to_activate_models.md).


### Accelerated Shapes rendering

**Display** is near the top of the control panel, above the grouped rendering options. **Remember display setting** starts unchecked; each new base opens in Points unless you enable it. When enabled, the chosen mode persists across openings and application restarts. Bases without usable meshes fall back to Points without losing a remembered Shapes choice. Unchecking Remember leaves the current display unchanged and restores Points for future openings. Adjustment axis, rotation, and movement are immediately below **Reset View**.

With **Display > Shapes**, **Shapes renderer** defaults to **Automatic (GPU preferred)**. Select **WebGL 2** to explicitly try that backend (including a reported software implementation), or **Canvas (compatibility)** to use the legacy renderer. Automatic falls back when WebGL 2 cannot initialize or reports a known software adapter. **GPU resolution** offers Low, Balanced (default), and High; this changes rendering resolution only. Diagnostics show the active backend, adapter when available, draw calls, triangles, and CPU frame submission time. The three-second **Benchmark** orbits the camera and restores its original angle on completion or cancellation; use the same scene and settings to compare renderers. A software adapter or CPU frame time is not a measurement of GPU execution time.

When both Original and Proposed are visible in WebGL Shapes mode, Original is shown as a stippled ghost and coincident Proposed surfaces take precedence. Toggle either layer for an unobstructed view. Point markers, alignment controls, selections, and exports remain independent of the rendering backend.

## Optional companion application hand-off

Install a compatible [NMS Base Replicator](https://github.com/ebaleytherogue/No-Mans-Sky-Base-Replicator) portable build (protocol v1, intended for its v1.6.0 release). In **File > Preferences**, set **Location of NMS Base Replicator** to the extracted folder containing `NMS Base Replicator.exe` and `nms-base-handoff-v1.txt`. The preference is retained regardless of Remember browsed locations. Clear it to disable outgoing hand-offs. Preferences reports whether the executable and protocol marker are compatible; older builds without the marker do not enable the command.

- **Aligner to Replicator:** Save an adjusted .nmsbase via the File menu or viewer download button. When the save succeeds, choose Yes to launch Replicator with the saved file as the source, or No to continue working. The Aligner stays open. Use **File > Send Base to NMS Base Replicator** later; if the last saved file still matches the exportable adjustment, it is reused, otherwise the normal save process runs first (including hidden-logic review). Canceling a save does not send anything.
- **Replicator to Aligner:** A compatible Replicator can open a complete viewed base directly in Single Base mode. Set the reciprocal folder preference there to the Aligner's extracted folder containing `NMS-Base-Aligner.exe` and its protocol marker. The incoming base is loaded into memory; Aligner does not delete the source file or change the normal browsing location. Save the adjusted base with a new filename outside the temporary hand-off folder. The original input and any decoded gamesave remain unchanged.
- Each hand-off launches a separate receiver instance instead of replacing a workflow or unsaved editor in another window. Foreground activation is best effort under Windows. The receiving application determines the available workflows and the user must explicitly make any destination/replication choices.
- This integration is optional and available in the Windows desktop host only. The standalone offline HTML editor and NMSE workflows remain independent.

The desktop executable also accepts a local single-base file directly from PowerShell:

```powershell
& '.\NMS-Base-Aligner.exe' --open-base 'C:\Bases\My Base.nmsbase'
```

The path must refer to a complete .nmsbase file with exactly one Base Computer. No source picker or gamesave import is performed.

## Build the prototype

From PowerShell with Windows x64 Python 3.14:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-windows.txt
.\build-windows.ps1 -Version v1.4.1 -Python .\.venv\Scripts\python.exe
```

The ZIP is written to `dist/NMS-Base-Aligner-Windows-x64-Portable_v1.4.1.zip`. The bundle includes the companion protocol marker beside the executable. Dependency acquisition is a build step. The app loads the viewer from an embedded local origin and has no localhost server.

This prototype needs a clean-machine launch and export test and process-level network verification before release.
