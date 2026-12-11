# ChangeLog

## Unreleased — targeting v1.2.2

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
