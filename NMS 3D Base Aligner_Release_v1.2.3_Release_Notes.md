# No Man's Sky 3D Base Aligner - v1.2.3

This release allows users to choose where their optional 3D object models are stored. The Aligner and No Man's Sky Base Replicator can now use one shared models library, eliminating the need to maintain separate copies.

## New Features

### Configurable 3D Object Models Location

The Windows application's **File > Preferences** now includes a **3D object models location** field. Browse to the folder containing the compatible `manifest.json` and its mesh files.

- The application remembers your chosen location between sessions, independently of the **Remember browsed locations** option.
- The Preferences dialog provides feedback indicating whether a compatible manifest has been detected.
- Users can configure the same physical folder in both the Aligner and Base Replicator. Each application operates independently and reads the library without modifying its files.
- A new library selection applies when the next single base or Before/After pair opens, leaving the current editing session undisturbed.

### Optional Models Folder for the Standalone Browser Editor

When generating a standalone HTML viewer from Python, the optional `--models-folder` argument allows you to specify a compatible models library.

```powershell
py nms_base_align.py 3d "Before.nmsbase" "After.nmsbase" -o "Preview.html" --models-folder "G:\NMS\Shared Models"
```

The generated HTML continues to embed the applicable meshes and can be opened offline without access to the original library. The argument also works for single-base generation and direct invocation of `nms_base_align_3d.py`.

## Backward Compatibility

- Leaving the Models preference blank preserves discovery of the optional `models` folder beside the executable. The standalone generator uses the folder beside the script when no argument is supplied.
- If a configured library is unavailable or incompatible, the application warns the user and continues in Points mode.
- Shapes remains disabled when no usable mesh matches exist for the loaded base. Where only some parts have compatible meshes, those parts display as shapes and the rest remain visible as points.
- Models remain an optional, separate resource. Existing alignment workflows, geometry, ownership data, and adjusted base exports are unaffected.

## Documentation

- Updated the Windows guide, model activation instructions, project README, Run Guide, and platform documentation to explain shared libraries and standalone HTML generation.
- Preserved existing third-party licensing and model attribution notices.

---

This release makes the Aligner and Base Replicator easier to maintain together, while retaining the ability to run either application independently with or without 3D models.
