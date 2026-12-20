# Local scouting artwork

The dashboard loads images from `web/public/scouting/`. The [README](../README.md#map-and-portrait-assets) records the source catalogs, revisions and attribution. Confirm permission for the intended use and distribution before publishing third-party artwork. Redistribution permission has not been verified here.

## File layout

| File | Purpose |
| --- | --- |
| `manifest.json` | Version 1 maps lowercase agent names with punctuation removed to portrait filenames. For example, KAY/O uses the key `kayo`. |
| `agent-<name>.png` | Local agent portrait matching a filename in the manifest. |
| `<map>-view.png` | Background banner for the selected map. |
| `<map>-<patch>.png` | Full square minimap for one supported revision. Use the lowercase map name and remove the decimal point from the patch. Ascent 13.05 uses `ascent-1305.png`. |

## Restore local images

1. Use the [Riot Public Content Catalog](https://developer.riotgames.com/docs/valorant#assets) for the appropriate revision if you have permission. Check [arenas.json](../web/src/arenas.json) for the supported patches on each map. Keep the minimap square and uncropped so the coordinates line up.
2. Place the matching files in `web/public/scouting/` using the names above and the portrait filenames in [manifest.json](../web/public/scouting/manifest.json).
3. Run `npm.cmd --prefix web run build` from the project root and refresh the dashboard. Keep the originals in place because offline brief generation and map tests read them directly.

The application uses agent initials when a portrait fails to load. A missing minimap or a combination of different patches produces a coordinate grid. Missing banners leave the gradient background visible. The client makes no external artwork requests.
