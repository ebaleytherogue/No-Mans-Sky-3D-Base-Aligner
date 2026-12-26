# No Man's Sky 3D Base Aligner – v1.2.2

This release improves Selective Alignment by helping users avoid leaving hidden electrical logic devices behind when moving or rotating portions of a base. It also provides independent electrical visibility controls and improves the Before and After measured alignment workflow.

## New Features

### Protection Against Leaving Hidden Electrical Logic Objects Behind

Previously, when electrical logic objects were hidden from view, selecting an area of a base using the rectangle or circle tools could exclude devices such as proximity switches and power inverters. Moving the selected construction could therefore leave those devices at their original locations.

The 3D Base Aligner now remembers recognized hidden electrical logic devices contained within the selection area. Before applying an affected move or rotation, the application presents the number and types of omitted devices and provides three options:

- **Yes — Include hidden objects:** Apply the same movement and rotation to the hidden devices and the selected construction pieces.
- **No — Move selected objects only:** Leave the excluded devices in their original positions.
- **Cancel:** Return to the editor without committing the adjustment.

This functionality respects rectangle and circle selection, including the Replace, Add, and Remove selection actions. Changing the camera view or visibility filters does not lose the recorded area hits. The safeguard applies to both single-file and Before/After workflows, including direct export of pending adjustments, in both the Windows application and standalone browser editor.

### Choose a Measured Alignment Reference

When more than one object has changed between compatible Before and After exports, the application now presents a list of changed objects from which the user can choose the reference to use for Measured Alignment.

- Each candidate is identified by its object ID and its Before and After indices.
- Where the same object ID appears multiple times, the application pairs objects by nearest position and identifies the pairings for review.
- The selected reference determines the measured correction. Other objects' individual changes do not supply additional corrections.
- Users can cancel the selection if they do not wish to proceed.

## User Interface Improvements

### Independent Electrical and Logic Visibility Controls

The previous combined visibility option has been replaced with two independently selectable options:

- **Hide electrical and supply connections:** Hides electrical wires, short-range teleporter cables, and supply pipes.
- **Hide electrical logic objects:** Hides proximity switches, wall switches, button switches, pressure switches, automatic switches, power inverters, and ByteBeat switches.

Users can now hide connection lines without also hiding logic devices, or hide both categories when inspecting the construction itself. Other physical equipment remains visible. Hidden objects are still included in the underlying base data and adjusted export.

### More Tolerant Before and After Matching

The application now accepts insignificant numeric differences in exported base and object positions and orientation vectors that could previously prevent measured alignment.

- Base position differences of up to 0.01 local position units are accepted.
- Individual object position differences of up to 0.001 local position units are accepted for matching.
- Orientation differences of up to 0.001 degrees are accepted while retaining scale checks.
- Galactic addresses must still match exactly, and incompatible structural changes and Base Computer changes remain protected against.

### Refined Single-Base Opening Workflow

The Windows application's **Open single base** workflow provides separate choices for an individual base file and a gamesave JSON file, opens the appropriate file browser using the configured folder location, and returns to the viewer if the choice is canceled.

## Backward Compatibility

- Whole-base alignment continues to move the entire construction, including hidden logic devices and connections, while keeping the Base Computer fixed.
- Existing selective connection handling is preserved. Electrical wires, teleporter cables, and supply pipes follow their supported socket attachments rather than being treated as ordinary selected construction pieces.
- Existing free ends and unattached wire junctions continue to remain fixed during selective alignment.
- Existing `.nmsbase` and gamesave workflows, Undo and Redo, manual alignment, and adjusted export remain available.

## Documentation

- Updated the project README and Windows application guide to describe the independent visibility controls and hidden-object safeguard.
- Updated the Run Guide and Use Cases documentation to explain selective movement, hidden-device review, and connection behavior.

---

This release gives base builders greater control over what they see and what they move, while reducing the risk of accidentally leaving electrical logic devices behind when realigning construction.
