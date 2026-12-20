# Sight Sense · JetBrains workflow

I used PyCharm and JetBrains Junie to develop a VALORANT scouting tool that lets a coach check a claim against the rounds behind it. Junie assisted with the event parser, DuckDB queries, tests and the move from Streamlit to React. The app calculates its statistics locally and requires no model or API key.

## What changed during development

**Matching ability events.** A supplement can contain a cast without a matching GRID event. Counting both inputs independently risks counting a cast twice. During parser review, I checked event IDs, player IDs and timestamps. The importer separates matched casts from supplement-only records and keeps the source references. [Parser tests](tests/test_grid_reader.py) cover missing supplements and rejected metadata.

**Counting rounds.** A player can use an ability more than once in a round. The detector keeps each event for inspection and counts a hit once per eligible round. Profiling in the PyCharm workspace exposed repeated DataFrame work. I compared the revised detector with the earlier findings and their ordered evidence references. [Pattern tests](tests/test_patterns.py) cover the time split and incomplete samples.

**Checking the interface.** Feedback about latency led to a React and TypeScript client backed by a Python API. I used the IDE browser to trace a plotted event to its source and inspect the Operator view. I kept synthetic examples separate from imported matches. The normal app opens the user's library, while the practice command creates a temporary one.

## Reproduce the review in PyCharm

1. Follow the [setup instructions](README.md#run-the-demo). Select the virtual environment interpreter, open `app.py` and set the script parameter to `--demo`.
2. Run the app and open Northstar on Ascent, Defense. Inspect a violet dot in the Alarmbot pattern, then compare it with **Supporting rounds** and the offline brief.
3. Run [the practice test](tests/test_practice.py) to verify the 26-of-40 count and embedded map. [Dashboard tests](tests/test_dashboard.py) check source references, filter isolation and stale exports.

The practice walkthrough demonstrates the calculation with invented events. It makes no claim about a real team's tactics.
