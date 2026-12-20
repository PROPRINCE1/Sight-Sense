---
name: valorant-map-calibration
description: Verify map asset rights, revisions and coordinate transforms before overlaying VALORANT caster or weapon positions.
---

# Map calibration

Inputs: permitted map artwork and revision, raw coordinate frame and units, known landmarks, independent checkpoints and a predeclared pixel error budget. Do not infer landing points.

1. Record permission, dimensions, crop and revision. Keep raw coordinates and source quality. Separate matching maps and versions before fitting.
2. Resolve origin, scale, rotation, axis directions and aspect ratio using distributed non-collinear anchors. Version the transform with the map and asset.
3. Measure Euclidean pixel errors at held-out landmarks, not fitting anchors. Check corners, orientation, bounds and resizing. Report checkpoint count, median and maximum errors.
4. If rights, revision, orientation or checkpoints are uncertain, or maximum error exceeds budget, disable the overlay. Show a labeled coordinate plot instead. Exclude unlocated events only from plots and report coverage.

Deliver the transform, provenance, test points, error report and overlay decision. Synthetic check: a checkpoint expected at `(20, 10)` but displayed at `(20, 90)` has 80 px error and fails a 5 px budget even if the center aligns.