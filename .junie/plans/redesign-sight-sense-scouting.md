---
sessionId: session-261219-230350-1gnk
---

# Coach experience

### First screen
Open on the existing imported match selection, not a landing page or setup form. Make **which map, whose utility, and how often** readable at a glance.

- **Top bar:** Sight Sense, Utility / Weapons, Help and Export brief. Replace the duplicate title and dropdown row with one compact team and map selector, the side switch, and **Filters**. Keep competition and period visible as context.
- **Main view:** Give the map most of the space. Put the selected finding beside it on desktop and directly below the map on phones. Lead with the actual agent portrait, player, ability, area label and a labeled hit-round fraction. Show supporting matches and whether the finding is exploratory. Show a short list of alternatives, then **View all**. Give otherwise identical findings distinct grid references that match the chart, not invented site names.
- **New theme:** Deep ink-blue background, layered blue lighting and a restrained angular field texture outside the plot. Use bright cyan for interaction, warm coral for the selected area and a separate lightness scale for density. Keep reading surfaces solid, use sentence case and larger labels, and reserve condensed type for headings. Use short transitions for selection and panel changes, not looping effects or decorative statistics.
- **Relevant characters:** Show portraits for agents actually present in the selection, including in the agent picker, findings, weapon profiles and round details. Always pair portraits with names. No unrelated character wallpaper or generated stand-ins.

### Guided exploration
- **Filters:** Open a side drawer on desktop or a full-width sheet on mobile. Group player, agent and ability or weapon together; put competition, series, patch, composition and round in match filters. Keep cell size and minimum rounds under Advanced. Offer Cloud9 self-scout where supported. Show applied filters as removable chips. Apply commits once; Cancel discards edits; Reset keeps the current team, map and side. Remove incompatible selections when context changes.
- **Tutorial:** Offer a small, dismissible first-visit invitation rather than blocking the map. Four anchored steps cover choosing a match, reading the legend, checking a finding’s rounds and exporting. Support Back, Next, Skip, Escape and replay from Help. Use real visible controls, adapt to Weapons and missing findings, and never change the coach’s filters.
- **Evidence:** Keep it because it lets a coach verify a tendency. Replace the always-visible table with **View supporting rounds**. Expand a strip of round markers grouped by match and game, with counts for repeated observations. Selecting a round highlights its positions and reveals the player, ability or action and UTC time. Put source IDs behind **Source details**. Retain access to all filtered observations, even without a recurring finding.
- **Copy:** Remove “Test fixture” and the permanent source badge. Show a clear practice-data notice only when the selected data includes synthetic records. Remove repetitive generic advice, raw field names and filler. Show only recorded facts, a specific VOD check when supported and clearly labeled optional coaching ideas. Never invent numbers, locations or predictions.

# Map and brief

### One map, two views
Use the selected **shared map data** approach. Both the interactive chart and exported brief show the map name, side and active layer directly above the graphic, for example **Abyss · Defense · Caster positions**. Keep this context visible when the page header scrolls away.

- Default to an event-count heatmap. Label the scale with actual counts per cell and the current cell width in metres. Distinguish recorded dots, highlighted supporting events and the outlined selected area with shapes as well as color. Show plotted versus recorded totals. For Weapons, distinguish freeze-end holders, damage, kills and opening kills without treating observations as purchases or shots.
- Keep the same spatial frame when narrowing a map to a player or ability. Selecting a finding highlights its supporting points without silently changing the heatmap population. Show the difference between all events in an area and distinct supporting rounds. Hover, tap and keyboard selection expose equivalent details.
- Add real minimap artwork for supported map revisions **only after** usage rights and alignment are verified. Otherwise show the map name, a clearly labeled coordinate grid, orientation, scale and area references. Never stretch a map image to the observed points. Utility represents the caster at use, not the device’s final location; weapon positions do not establish held angles.

### Export brief
Make the offline HTML a readable coaching handout. Start with the selected team, map, side, period and meaningful active filters, followed by one key observation, the same annotated map and legend, and a compact round strip. Use a high-contrast print layout with a first-page summary and expandable source appendix. Avoid internal IDs in headlines and raw tables in the main reading flow.

**Utility** exports the selected tendency, sample size, limitations and relevant VOD check; with no qualifying finding, show observed usage without tactical advice. **Weapons** exports the selected weapon, holder shares and attributed observations, not an unrelated utility finding. Preserve private-use and data-origin notices, source references and offline readability without remote fonts, imagery or scripts.

# Technical design

### Existing behavior and decision
`Workspace` currently renders five selects before its extended filters. `Plot.project()` fits D3 contours to the filtered events, while `region_svg()` independently bins a narrower set of casts. The report also appends weapon evidence unconditionally. Keep React, TypeScript, Python, DuckDB and the current read-only API. Replace the two competing spatial calculations with one Python map model; React still handles interaction locally.

```mermaid
graph LR
 D[DuckDB snapshot] --> S[Filtered Scout]
 D --> F[Stable map frame]
 A[Verified map assets] --> F
 F --> M[Shared map data]
 S --> M
 M --> Q[Scout API]
 S --> Q
 Q --> R[React workspace]
 R --> P[Plot and round strip]
 R -->|Mode and selection| B[Report API]
 M --> B
 S --> B
 B --> H[Offline HTML and SVG]
```

### Contracts and behavior
- Extend the existing cached `analyze()` result with a shared frame and separate utility and weapon layers. `MapFrame` carries map, compatible revisions, bounds, orientation, cell width, grid labels and optional verified artwork transform. `MapLayer` carries occupied cell coordinates and counts, numeric legend breaks, recorded and located totals. Reuse `cells()` and the existing event arrays; do not duplicate event rows per finding. Cache stable bounds by snapshot and map revision, independent of player filters. Use coordinate mode for incompatible revisions. Keep negative coordinates and empty layers valid.
- Both renderers consume the same frame, scale and filtered layer. Use the selected finding’s `refs` for highlighting, not for recomputing the background. Retain `focus()` for reference validation. Pass `mode=utility|weapons` to `/api/report`, defaulting to Utility. Require snapshot agreement in both modes, validate findings only for Utility and omit the finding from weapon requests. Derive practice-data warnings from all matching audits, not the global catalog flag or first audit alone.
- Keep `Workspace` responsible for committed scope, active mode, finding and selected round. Use a local draft for the filter dialog, catalog-based dependent choices and the existing `useData` abort behavior. Do not remount the entire chart when a finding changes. Clear stale evidence on scope or mode changes. Group observations by `(series_id, session, game_id, round_id)`; preserve individual timestamps and references. Keep tutorial dismissal in versioned local storage with an in-memory fallback.
- Source portraits and minimaps from permitted assets, checking [Riot’s guidance](https://developer.riotgames.com/docs/valorant) and recording source, revision, permission and attribution. Resolve by normalized agent or map identifiers, not player names. Serve locally under the existing same-origin policy. Use named initials if artwork is missing. Embed permitted map artwork in the standalone report; if offline embedding is not permitted, use the shared coordinate fallback for that asset. Verify transforms with distributed anchors and independent checkpoints against a declared pixel tolerance before enabling any overlay.

### File structure
| Files | Work |
|---|---|
| `web/src/main.tsx`, `data.ts`, `style.css` | Simplify `Workspace`, `Patterns`, `Profile` and export state; add typed map data, responsive theme and loading states. |
| New `web/src/Filters.tsx`, `AgentPortrait.tsx`, `Tour.tsx`, `RoundEvidence.tsx` | Isolate the filter draft, portrait fallback, guided help and visual evidence controls. |
| `web/src/Plot.tsx`, `web/package.json`, `web/package-lock.json` | Render shared cells, markers, zoom and accessible legend; remove unused contour dependencies once replaced. |
| New `web/public/scouting/` and `docs/scouting-assets.md` | Store permitted local artwork, a versioned lookup manifest and calibration records. |
| `src/database/queries.py`, `src/visualization/maps.py`, `src/server.py` | Resolve stable bounds, build shared layers, expose them via the cached API and validate report mode. |
| `src/intelligence/evidence.py` | Build mode-specific, escaped, self-contained briefs with a print stylesheet and source appendix. |
| `tests/test_dashboard.py`, new `tests/test_map_layers.py`, `README.md` | Cover API and export parity, frame and calibration behavior, and update the coach walkthrough. |

No changes to ingestion, eligibility, tendency ranking, weapon denominators or database schema.

# Validation

### Data and export checks
- Run the Python suite with `.\.venv\Scripts\python.exe -m pytest -q` and the TypeScript/Vite build with `npm.cmd --prefix web run build`.
- Compare API and exported SVG for the same snapshot, map frame, cell counts, legend breaks, selected area and plotted coverage. Exercise negative positions, one occupied cell, missing coordinates, mixed revisions and no events. Verify a flipped or out-of-budget overlay falls back to coordinates.
- Confirm multiple casts in one round produce one round marker with multiple events. Do not merge identical round numbers across games or series. Ensure no stale opponent evidence survives self-scout or a rapid filter change.
- Verify Utility and Weapons exports separately, including no finding, no weapon observations, invalid mode, stale snapshot, mismatched finding, escaped names, practice-data warnings and resolvable source references. Check the downloaded HTML without network access and inspect the print layout for clipping.

### Browser checks
- Inspect desktop, tablet and narrow phone layouts in the IDE Browser. Confirm map identity and the primary observation are easy to locate, with no page-level horizontal overflow, obstructed legend or permanently open evidence table.
- Exercise Apply, Cancel, Reset, removable chips, agent fallback, mode switching, zoom, touch and keyboard inspection. Check visible focus, dialog focus return, reduced motion, readable contrast and touch targets of at least 44 CSS pixels for primary controls.
- Verify the tutorial can be skipped, completed and replayed without changing the selection. Check empty imports, unavailable evidence, long names and loading states.
- Verify filter drafts, finding changes, zoom, round selection and the tour issue no new scouting requests; a changed committed filter set issues one. Confirm “Test fixture” is absent from the UI and export and no mock statistics appear on an empty database.

# Delivery Steps

### ✓ Step 1: Simplify the workspace and introduce the new theme
The first screen presents the selected match, map and one leading finding instead of a row of controls.
- Rework `Workspace`, `Patterns`, `Profile` and `style.css` around a responsive map-first layout and the new ink-blue, cyan and coral palette.
- Add `AgentPortrait` and the local artwork manifest, with named fallbacks for unavailable assets.
- Replace the header badge with selection-specific practice-data disclosure and remove filler copy.
- Check the opening screen, missing portraits and empty states at desktop and phone widths.

### * Step 2: Group filters and add guided onboarding
A first-time coach can narrow a match or follow a short tutorial without losing the current selection.
- Add `Filters.tsx` with grouped controls, draft changes, dependent choices, Apply, Cancel, Reset and removable chips.
- Add `Tour.tsx` with a dismissible invitation, four contextual steps and Help replay.
- Preserve self-scout and mode-specific options; test keyboard navigation, focus return, narrow layouts and request counts.

###   Step 3: Build the shared map and numeric legend
Utility and weapon charts show a named, stable map frame with count-based legends reusable in the brief.
- Extend `queries.py`, `maps.py`, `server.py` and `data.ts` with the shared frame and layer contract.
- Replace independently fitted contours in `Plot.tsx` with counted cells, highlighted evidence, accessible point inspection and local zoom.
- Record asset provenance and checkpoint results, enabling verified overlays only where supported.
- Test frame stability, missing locations, grid boundaries, overlay rejection and legend counts in `test_map_layers.py`.

###   Step 4: Turn round evidence into a visual drill-down
A coach can verify any finding from its highlighted rounds without reading a raw event table.
- Connect `RoundEvidence.tsx` to `supporting()`, the selected finding, weapon observations and `Plot` highlights.
- Group repeated events by full round identity and reveal timestamps and source details on demand.
- Distinguish similar findings with map-linked area labels and preserve all-event access.
- Check repeated casts, duplicate round numbers, no findings, rapid filter changes and self-scout resets.

###   Step 5: Make the offline brief match the active view
Export produces a focused, print-friendly handout using the same evidence and map as the dashboard.
- Pass the active mode and applicable finding from `Workspace` and validate them with the snapshot in `server.py`.
- Update `evidence.py` and `region_svg()` to render the shared map, legend, round summary and collapsible source appendix.
- Extend `test_dashboard.py` for scoped exports, offline assets, provenance, escaping and stale selections.
- Update `README.md`, run the Python suite and production build, and check the complete filter-to-export workflow.