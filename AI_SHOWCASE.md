# Sight Sense · JetBrains workflow

JetBrains Junie assisted with the GRID parser, synthetic tests, DuckDB queries, pattern detector, and migration from Streamlit to React and TypeScript in the PyCharm workspace. The running product does not depend on a model. Statistics come from queries, and suggested coaching responses are conditional templates.

### Decisions and checks

- The parser review distinguished matched GRID casts from supplement-only events. The import preserves the distinction, and `tests/test_grid_reader.py` checks missing supplements and metadata rejection.
- The dashboard initially used Streamlit and invented examples. Feedback about latency and fabricated-looking numbers led to a compiled React client, explicit empty state and a private read-only server. Tests and benchmarks still use synthetic data without putting it in the production path.
- Detector profiling identified repeated DataFrame work. The revised implementation was compared against the prior findings and their ordered evidence references. `tests/test_patterns.py` exercises the earlier/later split and incomplete samples.
- The IDE Browser was used to review the layout and inspect a source event on a synthetic fixture, then verify the local Operator view. `tests/test_dashboard.py` checks report references, filter isolation and stale-snapshot rejection.

### Reproduce in PyCharm

Follow the [setup](README.md), run pytest, build the web client and run `app.py`. With an authorized import, open the loopback URL, select a finding and trace its evidence into the report. For public development examples use tests, not licensed exports or raw feeds. No public recording or publication is implied by these steps.