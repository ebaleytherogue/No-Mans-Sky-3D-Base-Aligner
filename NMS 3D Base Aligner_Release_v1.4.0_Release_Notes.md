# No Man's Sky 3D Base Aligner - v1.4.0

This release introduces optional companion application hand-offs between the 3D Base Aligner and NMS Base Replicator while keeping the two applications fully independent.

## New Features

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
