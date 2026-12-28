# No Man's Sky 3D Base Aligner - v1.3.0

This release brings the GPU rendering overhaul from the Base Replicator to the Aligner, while preserving the Original/Proposed comparison and existing editing safeguards.

## New Features

### GPU-Accelerated Shapes Rendering

Shapes now uses native WebGL 2 when supported. Repeated construction pieces share GPU-cached geometry and render in spatially grouped instances instead of having every model triangle projected, sorted, and painted individually by the CPU. The accelerated renderer is not subject to the previous 65,000-face drawing limit.

- **Automatic (GPU preferred)** is the default, with explicit **WebGL 2** and **Canvas (compatibility)** options.
- **Low**, **Balanced**, and **High** GPU resolutions provide a choice between rendering workload and visual detail.
- Viewer diagnostics identify the active backend, available graphics adapter, cached meshes, draw calls, submitted triangles, CPU frame submission time, and fallback reason.
- A three-second orbit benchmark allows comparison of rendering performance, restoring the camera when finished or canceled.

### Original and Proposed Comparison

The two layers have independent geometry caches. When both are displayed, the Original is a stippled ghost and coincident Proposed surfaces take precedence. Toggle either layer for a clear view. Existing part colors, point markers, ground planes, connection indicators, and selection tools remain available.

## Backward Compatibility

- Unsupported or failed WebGL rendering falls back to Canvas. Automatic also avoids known software WebGL implementations.
- Existing optional shared model libraries work unchanged. Parts without usable meshes remain visible as points.
- The Windows application and generated standalone HTML remain offline-capable. No new rendering dependency or separate Replicator installation is required.
- Renderer choice, resolution, and the benchmark do not change construction geometry, selection, ownership, connection math, or adjusted exports.
- Regenerate previously created standalone HTML files to use the new renderer.

Verify the result in-game using a backed-up save.
