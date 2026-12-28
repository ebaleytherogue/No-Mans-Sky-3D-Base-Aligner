# NMS 3D Base Aligner for Windows

Extract the portable ZIP and run `NMS-Base-Aligner.exe`. Keep the `_internal` folder beside it. Use the File menu to open one base for manual editing or both Before and After for measured correction. **Open single base** first asks whether to open a single-base file or a gamesave. The single-base option accepts an `.nmsbase` export or a single-base JSON export. The gamesave option opens a decoded gamesave JSON and lets you select a base from the list. The viewer can also add After after opening a single base. The open filename or filenames appear at the upper right of the viewer. Use **Save adjusted base** or the viewer's existing download button to choose a destination for the adjusted export.

Choose **File > Preferences** to set the **Base files location (To Read)**, **Adjusted Base files location (To Export)**, and **Gamesave files location** folders. If no gamesave folder is set, the first gamesave you choose sets it to that file's containing folder. With **Remember browsed locations** enabled, later file choices update the corresponding folder preference; with it disabled, later browsing does not change the saved folder values. **Remember window location between sessions** restores the window's last screen position when enabled. When disabled, the window opens centered on the primary screen.

In either mode, **Ground Reference** starts at the Base Computer's local Y = 0. Enter an elevation or choose **Move ground plane** under **Drag action** and drag vertically in the viewer. The optional lower plane follows at the configured depth. These visual guides use no measured terrain data and are excluded from saved base files.

The viewer opens with **Drag action** set to **Orbit camera**. The **Alignment scope** controls remain available in single-file mode; when Selective Alignment is enabled, applying movement moves only the selected construction pieces. The independent **Hide electrical and supply connections** and **Hide electrical logic objects** controls can reduce visual clutter without deleting any objects. If a rectangle or circle selection contains hidden logic devices, the viewer offers to include them before applying movement or exporting (including **File > Save adjusted base**). Choose Yes to include the devices, No to move only selected pieces, or Cancel to return to the editor. Connections still follow their attached sockets. Whole-base movement includes hidden objects automatically, with the Base Computer fixed. See the [Run Guide](NMS_Base_Aligner_Run_Guide.md#selective-alignment) for selection behavior and [viewer controls](NMS_Base_Aligner_Run_Guide.md#browser-controls-and-export) for other controls.

For optional meshes, set **3D object models location** in **File > Preferences** to the directory containing a compatible `manifest.json`. You can select the same folder in the No Man's Sky Base Replicator; neither application modifies the library or requires the other. The preference is saved between sessions independently of **Remember browsed locations**. Clear it to restore discovery of the `models` folder beside the EXE.

Preferences reports whether a compatible manifest was detected. If a configured folder becomes unavailable or invalid, the viewer opens in Points mode with a warning rather than using another library. Open a new base or Before/After pair to apply changes to the preference without disturbing an active edit. Switch **Display** to **Shapes** when usable meshes exist; parts without meshes remain points. See [How to activate models](How_to_activate_models.md).


### Accelerated Shapes rendering

With **Display > Shapes**, **Shapes renderer** defaults to **Automatic (GPU preferred)**. Select **WebGL 2** to explicitly try that backend (including a reported software implementation), or **Canvas (compatibility)** to use the legacy renderer. Automatic falls back when WebGL 2 cannot initialize or reports a known software adapter. **GPU resolution** offers Low, Balanced (default), and High; this changes rendering resolution only. Diagnostics show the active backend, adapter when available, draw calls, triangles, and CPU frame submission time. The three-second **Benchmark** orbits the camera and restores its original angle on completion or cancellation; use the same scene and settings to compare renderers. A software adapter or CPU frame time is not a measurement of GPU execution time.

When both Original and Proposed are visible in WebGL Shapes mode, Original is shown as a stippled ghost and coincident Proposed surfaces take precedence. Toggle either layer for an unobstructed view. Point markers, alignment controls, selections, and exports remain independent of the rendering backend.

## Build the prototype

From PowerShell with Windows x64 Python 3.14:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-windows.txt
.\build-windows.ps1 -Version v1.3.0 -Python .\.venv\Scripts\python.exe
```

The ZIP is written to `dist/NMS-Base-Aligner-Windows-x64-Portable_v1.3.0.zip`. Dependency acquisition is a build step. The app loads the viewer from an embedded local origin and has no localhost server.

This prototype needs a clean-machine launch and export test and process-level network verification before release.
