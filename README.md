# Sight Sense

Sight Sense is a local VALORANT scouting dashboard. Compare utility casts and weapon observations by team, map, side and patch. Inspect the rounds behind a pattern or download an offline HTML brief. The React client runs on a Python server that queries a local DuckDB database. No API key or separate database service is needed.

## First run on Windows

Use **Python 3.14** with Zstandard support and **Node.js 22.12 or later in the 22.x series** with npm. These instructions use PowerShell. Open the project root, the folder containing `app.py` and `web`, and check your tools.

```powershell
python --version
node --version
npm.cmd --version
```

### 1. Install dependencies and build the dashboard

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm.cmd --prefix web ci
npm.cmd --prefix web run build
```

If `python` points to a different version, use `py -3.14 -m venv .venv` for the first line. These commands use the virtual environment directly, so activation is optional. The build creates `web/dist/`. Python serves that directory and the API together.

### 2. Choose where matches live

By default the app uses `..\stl-hackathon-2026-grid-starter\sight-sense.duckdb` beside the project. If you already have an import there, go straight to step 3.

To use a different library, set `STL_DATA_DIR` to the **directory** containing `sight-sense.duckdb`, outside the repository. For example, to start a separate library in your home directory, run this before launching the app or importing data.

```powershell
$env:STL_DATA_DIR = Join-Path $HOME 'SightSenseData'
```

Set the same value in each new PowerShell session or in your PyCharm run configuration. The app does not read `.env` automatically. Changing the directory switches libraries and leaves the previous one intact.

### 3. Start the server

```powershell
.\.venv\Scripts\python.exe app.py
```

Open [http://127.0.0.1:8517](http://127.0.0.1:8517) and keep the terminal open. Press **Ctrl+C** to stop. The server listens only on this computer. In PyCharm, select `.venv\Scripts\python.exe` as the interpreter, run `app.py` and use the project root as the working directory.

**No matches imported** is expected on a fresh install. Select **Upload rounds → Round CSV** to use your own data, or follow the [GRID import steps](#authorized-grid-import). The repository does not include a match database.

## Run again

From the project root, restore your custom `STL_DATA_DIR` if needed, then run the server.

```powershell
.\.venv\Scripts\python.exe app.py
```

| Situation | What to run or check |
| --- | --- |
| Port 8517 is busy | Run `.\.venv\Scripts\python.exe app.py --port 8527` and open [127.0.0.1:8527](http://127.0.0.1:8527). |
| Missing dashboard or changed React files | Run `npm.cmd --prefix web run build` and refresh the browser. |
| Changed dependencies | Repeat the pip install or npm ci command from step 1, then rebuild the client for npm changes. |
| Changed Python files | Stop and restart `app.py`. |
| Previously imported matches are missing | Check the active directory with `.\.venv\Scripts\python.exe -c "from src.ingestion.sample import data_dir; print(data_dir())"`. |
| Map shows a coordinate grid | Choose a single patch with recorded positions. Check the [local artwork files](docs/scouting-assets.md) if the grid remains. |

## Host on Railway

The simplest setup uses one Railway service. Python serves both the dashboard and its API. Keep licensed data local unless your agreement allows hosted processing. Start with a synthetic CSV or data you own.

1. Use the repository root as the service root and Railpack as the builder. The existing `railpack.json` builds the client with Node 22. Set [`RAILPACK_PYTHON_VERSION`](https://railpack.com/languages/python/) to `3.14` for Zstandard support. Set the start command to `python app.py`. Railway provides `PORT`.
2. Generate a public HTTPS domain. The app uses [`RAILWAY_PUBLIC_DOMAIN`](https://docs.railway.com/variables/reference) to accept requests for that host. If the value is missing, set it to the hostname without `https://` or a trailing slash.
3. Set `SIGHT_SENSE_PASSWORD` to a long, random password in Railway's service variables. Keep it out of Git and Vercel's client build. Sign in with username `scout` and this password over HTTPS. Anyone with the password can read, export and import records.
4. Attach a persistent volume at `/data` and use one replica. The app reads `RAILWAY_VOLUME_MOUNT_PATH` automatically. An explicit `STL_DATA_DIR` overrides it, so remove any Windows path on Railway. A fresh volume starts empty. The database on your computer stays there.
5. Set the health check path to `/api/health`. Open that path on the Railway domain and expect `{"ok":true}`. Then open `/api/catalog` to verify sign-in and database access. An empty options list means the service needs data. Open the root page and use **Upload rounds**.

### Optional Vercel frontend

Set Vercel's root directory to `web`, use the Vite preset, build with `npm run build` and serve `dist`. The [external rewrite](https://vercel.com/docs/routing/rewrites) in [web/vercel.json](web/vercel.json) forwards `/api/:path*` to the same path on Railway. Update the destination hostname if the Railway domain changes. Test `/api/health` on both domains, then `/api/catalog`. HTML on the Vercel API path indicates a routing problem. A 403 from Railway means the hostname or upload request was rejected. A 401 requires sign-in.

## Authorized GRID import

Review the [starter license](https://github.com/cloud9esports/stl-hackathon-2026-grid-starter/blob/main/LICENSE.md) before downloading. Use these commands only if you are authorized. Keep the feeds, metadata, derived data and reports private and outside the repository. For your own CSV uploads, skip this section.

Stop the server before command-line imports. Use the same data directory for every command. The downloader uses starter revision `af2355877299e99b27e247951415e6fb5a40fc82` and reuses existing files. Use a fresh directory when changing revisions.

```powershell
# Fetch the index and metadata, then list recent Cloud9 candidates.
.\.venv\Scripts\python.exe -m src.ingestion.sample --authorized

# Enter a numeric series ID from the list to download its feed and supplement.
$seriesId = Read-Host 'Series ID'
.\.venv\Scripts\python.exe -m src.ingestion.sample --authorized $seriesId
.\.venv\Scripts\python.exe -m src.ingestion.import_series --authorized $seriesId

# Start the dashboard with the updated library.
.\.venv\Scripts\python.exe app.py
```

For more series, repeat the download for each ID. The import command accepts several downloaded IDs separated by spaces. It skips unchanged series and can refresh a changed series. The browser uploader only adds new series.

To inspect a downloaded series without importing it, run the following in the same session with the server stopped.

```powershell
.\.venv\Scripts\python.exe -m src.ingestion.inspect_schema $seriesId
.\.venv\Scripts\python.exe -m src.ingestion.grid_reader $seriesId
```

## Upload rounds

Use **Upload rounds** in the header or on the empty dashboard. The browser sends selected files to the server running the dashboard. It inserts a new series after validation, rejects an existing series ID and opens the new selection. No browser upload replaces an existing series.

- **Round CSV** accepts UTF-8 files up to 4 MB and 25,000 rows. Download the [template](web/public/rounds.csv) from the dialog. Give the series a unique ID of letters, numbers, hyphens or underscores. Use one game ID per map within the series, one positive round number per round and one row per event. Use the exact patch (for example `13.05`), `attacker` or `defender`, and an ISO 8601 timestamp with a time zone. Enter `x_cm` and `y_cm` in game centimetres or leave both blank.
- **Ability landings** are optional. On a `cast` row, keep the caster position in `x_cm` and `y_cm`. If you observed the landing, enter `landing_x_cm` and `landing_y_cm` on that same row in the same coordinate system. Leave both blank on other rows. Older CSVs without these two columns still work. GRID player positions and view angles cannot establish where an ability landed.
- Set `action` to `cast` with an ability in `item`, or use `holder` (freeze end), `damage`, `kill` or `opening_kill` with a [supported weapon](docs/weapons.md). Record an opening kill once. Use `roster` with an empty item and coordinates to include an observed player with no events. Include all observed player rounds. Missing player rounds cannot be reconstructed. CSV records are kept under **Local rounds**. Round dates use the earliest submitted timestamp in each round.
- **GRID series** accepts an authorized `events_<series ID>_grid.jsonl.zst` and optional `<series ID>.jsonl.zst` ability supplement up to 24 MB combined. The local VAL index and game and roster metadata must include the series. Only validated records are kept in DuckDB. Retain your original files separately for future reimports.

## Read a match

1. Select the team and map beside the title, then choose Defense or Attack. **Tour** walks through the screen. **Filters** narrows the competition, player, agent, ability or weapon. Expand **Series, patch & rounds** for more options. Select **Apply** to update the workspace.
2. In the **Patch** row, select a version to load its map. The highlighted button shows the active filter. Select **All** to combine versions. Other compatible versions stay in place while the map updates.
3. In **Utility**, choose a recurring cast. The violet square marks the area. White dots show caster positions and violet dots identify supporting events. Teal through red indicates increasing relative density within this view. Zoom in and drag with a mouse or one finger to pan. **Fit positions** resets the view. Select a dot to isolate the cast on its own patch map. A white circle marks the caster and a mint diamond marks a landing supplied by CSV. The main heatmap and recurring cast counts use only caster positions. Open **Supporting rounds** to compare counts, then expand a round for times and source IDs. **Ability breakdown** includes unlocated casts.
4. Check supporting series, excluded rounds and the earlier/later comparison. A single series is exploratory. Confirm ability landing points and effectiveness in video.
5. In **Weapons**, select a weapon beside the side switch. Only team/map combinations with covered observations are shown. Check the freeze-end holder share and weapon-attributed combat events. Missing observations do not prove non-use. **Export brief** saves a private offline HTML file with the current view first, round references and an embedded map when available. Keep it outside Git and within the license terms.

## Tests

Run from the project root after installing dependencies. The Python tests use synthetic match records. The map and offline brief tests expect the [local map PNGs](docs/scouting-assets.md) to be present.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
node --experimental-strip-types --test web/tests/*.test.mjs
```

## GitHub file checklist

| Include | Contents |
| --- | --- |
| Root | `README.md`, `.gitignore`, `.env.example`, `app.py`, `requirements.txt`, `railpack.json`, `AI_SHOWCASE.md` |
| Python and documentation | `src/`, `tests/`, `docs/` |
| Web client | `web/index.html`, `web/vercel.json`, `web/package.json`, `web/package-lock.json`, `web/tsconfig.json`, `web/src/`, `web/tests/` |
| Static files | `web/public/favicon.svg`, `web/public/rounds.csv` (blank template), `web/public/scouting/manifest.json` |

**Artwork** — Check redistribution permission before including `web/public/scouting/*.png`. The [asset guide](docs/scouting-assets.md) describes the expected files and fallbacks.

**Keep local** — Exclude match data, uploaded CSVs, metadata, databases, exported briefs, secrets, `.env`, `Data/`, `.venv/`, `web/node_modules/`, `web/dist/`, caches and IDE settings. The app runs without `.agents/` or `.junie/`. Review staged paths with `git diff --cached --name-only` before publishing.

## Map and portrait assets

The local client uses [Riot’s public content catalog](https://developer.riotgames.com/docs/valorant#assets). The [13.05 archive](https://valorant.dyn.riotcdn.net/x/content-catalog/PublicContentCatalog-release-13.05.zip) supplies 29 character icons and the Abyss, Ascent and Lotus maps. The [11.00 archive](https://valorant.dyn.riotcdn.net/x/content-catalog/PublicContentCatalog-release-11.00.zip) supplies the earlier Ascent, Haven and Lotus alongside Corrode, Sunset, Bind and Icebox. The 12.11, 13.01, 13.02 and 13.04 catalogs supply the corresponding Pearl, Haven, Lotus, Split, Summit and Sunset revisions. Each minimap is the full square PNG from `Maps/{uuid}.png`. Abyss, Pearl and newer Lotus are 1024 px. Other images are 2048 px. The scene banners are the list-view images. All artwork belongs to Riot Games. Sight Sense is independent and unaffiliated with Riot Games.

[Valorant-API map metadata](https://valorant-api.com/v1/maps) and [agent IDs](https://valorant-api.com/v1/agents?isPlayableCharacter=true) were consulted at release 13.11. No external requests are made at runtime. The client and offline brief share `web/src/arenas.json`. On a 512 px square the native image coordinates are `512 × (offsetX + scale × gameY, offsetY − scale × gameX)` in centimetre-based world space. The signed rotation in degrees applies equally to the image, sites and positions. Defense is at the top. No transform was fitted to player positions.

`node --experimental-strip-types --test web/tests/*.test.mjs` checks projection against site, spawn and lobby areas measured separately on the images. Across 21 map revisions and 93 checks, the median distance outside the reference rectangles was 0 px and maximum was 15.63 px against a 20 px tolerance at 512 px. These are area checks. They do not establish pixel-level accuracy, elevation or ability landing points. Unsupported or mixed patches and failed image loads use a labeled grid. The dashboard counts off-map observations separately and plots the remaining points. The brief uses a grid if any focused positions exceed the map bounds. Missing positions stay in coverage totals. Check new revisions before extending the allowlist.

## Method and validation

- The importer handles fully reversed openings before freeze end. It checks the complete undo sequence against the original event IDs in reverse order. Reverted casts and supplements are counted in the audit and excluded from gameplay. Other reversals still block import.
- The server caches catalogs by database revision and compresses JSON in transit. The first visit and filter changes show a loading skeleton until the new selection arrives.

- [GRID schema and feasibility](docs/grid-schema.md) · [pattern method](docs/patterns.md) · [weapon evidence](docs/weapons.md) · [JetBrains workflow](AI_SHOWCASE.md).
- Imports validate game sessions and join round rosters before publishing `sight-sense.duckdb` in the external data directory. Each series is replaced in a transaction with its round summaries; unchanged imports are skipped. A failed refresh preserves the preceding snapshot. Audit details include parser revision, source digests and join coverage.
- Usage means distinct covered rounds with a recorded cast divided by covered rounds for the filtered participants. This is team usage unless narrowed to a player or agent. Repeated casts in a round do not increase the numerator. Missing coordinates affect plotted coverage, not recorded usage. Findings have their own player/agent eligibility and spatial exclusions.
- `python -m pytest -q` uses synthetic fixtures only. `python -m src.database.benchmark` measures summary and evidence query times on 50 invented series independently of the UI. `src/demo.py` is a test/benchmark fixture, never a source for `app.py`.
