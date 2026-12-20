# Sight Sense — VALORANT Competitive Intelligence Platform

**Tagline:** Know their habits. Predict their setups. Break their strategy.

## 1. Project summary

Sight Sense is an AI-assisted scouting and tactical intelligence platform for professional VALORANT and Game Changers coaching workflows. It processes match-event data and ability-position supplements to identify repeatable opponent tendencies, visualize utility usage, profile Operator players where the source data supports it, and produce evidence-backed scouting reports.

The core differentiator is the **Tactical Pattern Engine**: Sight Sense should identify repeated behaviours across eligible rounds and matches, quantify how often they occur, expose the underlying evidence, and help a coach consider counter-strategies.

The AI assistant is an explanation and report-generation layer. It must not invent observations, statistics, events, or tactical conclusions.

## 2. Product goals

1. Turn raw match events into queryable, normalized analytical data.
2. Visualize ability-cast locations and recurring utility patterns.
3. Profile Operator-related behaviour only where weapon, event, and positional evidence exists.
4. Detect recurring setups and player tendencies with transparent methodology.
5. Generate concise scouting reports whose claims link to supporting matches, rounds, and events.
6. Deliver a reliable, judge-accessible application built and demonstrated using PyCharm and JetBrains AI tooling.

## 3. Target users and workflow

**Primary user:** VALORANT / Game Changers coach or analyst preparing for an opponent.

1. Select the scouted team, map and side. Keep player, agent, ability and time/series filters consistent across findings, plots, evidence and reports. Offer weapon, composition, patch and competition only with verified coverage. Separate VALORANT and Game Changers cohorts when identifiable; disclose unclassified matches.
2. Lead with the strongest supported habits, ranked by distinct supporting series then hit rounds within comparable samples. Show hit/eligible rounds, series count, period, coverage and limitations immediately. Explain missing coverage rather than displaying a zero.
3. Select a finding to highlight its region, then open the matching rounds and timestamps where available. Pair density colors with numbers, units and a legend. Retain unlocated casts in non-spatial evidence.
4. Prepare a no-key coaching card: observation, evidence, possible Cloud9 response and a VOD check. For example, consider scouting an approach early; verify the actual trap in VOD. Do not claim a precise lineup, effectiveness or a prediction.
5. Switch to Cloud9 self-scout only if matching data exists. Reuse the same definitions, clear stale opponent selections and compare like periods. Export a report without requiring an AI provider.

## 4. Product modules

### 4.1 Utility Intelligence

- Prioritize placeables (Cypher trapwires, Killjoy Alarmbot, Vyse walls, Chamber trips), then recon, smokes, reactive stall and flashes. These are product examples, not feed identifiers. Verify each mapping before enabling it.

- Filter ability events by team, player, agent, ability, map, side, match, and round.
- Plot cast positions on a correctly calibrated map.
- Show cast density and clustered locations.
- Compare attack and defense separately.
- Show event counts and distinct eligible rounds/matches.
- Distinguish cast location, aim direction, and inferred landing/impact location. Never label a cast position as the final landing location.
- Provide event-level evidence: match ID, round ID, timestamp, player, agent, ability, coordinates, and source event ID.

### 4.2 Operator Profiler

- Identify Operator-related weapon events only after confirming the exact source schema and weapon identifiers.
- Gate purchases, possession, firing, weapon-attributed kills, opening encounters and defensive positions separately. Report holder share by player/agent over observed holder-rounds and changes between rounds. Require explicit transfer evidence for a handoff and sustained equipped-position evidence for a held angle. Odin may reuse the same pipeline.
- Compare attack and defense, maps, and match periods.
- Characterize positioning tendencies only when enough observations exist.
- Avoid calling someone an Operator main based on a small sample.
- Show sample size, coverage, and uncertainty; mark unsupported metrics as unavailable rather than estimating them.

### 4.3 Tactical Pattern Engine

Initial deterministic patterns:
- Repeated ability-cast locations.
- Repeated player/agent/ability combinations.
- Recurring site-area utility clusters.
- Similar timing relative to round start, if timestamps support it.
- Side-specific patterns.
- Repeated Operator holding areas, if positional and weapon data support it.

Suggested initial algorithm:
1. Filter to comparable events (same map, ability, agent/player as appropriate, and side).
2. Normalize coordinates using verified map bounds and coordinate orientation.
3. Cluster spatially similar events (DBSCAN is a candidate, not a requirement).
4. Aggregate by distinct eligible rounds and matches.
5. Report event count, distinct round count, distinct match count, frequency denominator, and time window.
6. Attach exact supporting event and round identifiers.
7. Compare against a baseline where feasible before calling a pattern unusual.
8. Discover regions on earlier series only. Freeze geometry and thresholds, then measure on later comparable series without refitting. Show both fractions and sample sizes, flag patch/roster/coverage changes and mark findings exploratory without sufficient later evidence.

Rules:
- Multiple casts in one round do not count as multiple independent rounds.
- Do not equate frequency with effectiveness or success.
- Do not infer causation from correlation.
- Do not call a pattern statistically significant unless an appropriate statistical test and assumptions support that claim.
- Label low-sample findings as preliminary.
- Make thresholds configurable and document them.

### 4.4 AI Scouting Analyst

- Answer questions using only retrieved, structured Sight Sense findings.
- Use retrieval/query functions to fetch relevant evidence before generating a response.
- Every numeric claim must come from computed data, not model estimation.
- Every tactical recommendation must distinguish observed fact from strategic hypothesis.
- Cite match IDs, round IDs, timestamps, and pattern IDs in the response.
- If evidence is insufficient, say so and ask for a broader match range or different filter.
- Keep the LLM provider replaceable; the core application must function without an API key.

### 4.5 Scouting Reports

A report should contain:
- Opponent, map, side, time range, and matches analyzed.
- Data coverage and limitations.
- Top verified tendencies.
- Utility placement visualizations.
- Relevant player/Operator profiles.
- Evidence references.
- Counter-strategy hypotheses clearly marked for coach validation.
- Sample sizes and methodology.

## 5. Scope and priorities

### P0 — Required MVP
- GRID sample data ingestion.
- Normalized match, round, player, team, event, and ability-event tables as supported by the source.
- Ability supplement join using the documented event identifier.
- Placeable-first caster-position heatmap, shared filters, side comparison and labeled coordinate fallback.
- At least one robust recurring-pattern detector.
- Evidence panel linking findings to source events/rounds.
- Basic Streamlit dashboard.
- Reproducible setup and tests.

### P1 — Competitive differentiators
- Operator profile, if source fields support it.
- Cloud9 self-scout preset when supported and no-key anti-strat cards with VOD checks.
- Cross-match persistence and change across comparable periods.
- PDF/HTML report export.

### P2 — Stretch goals
- Optional generative explanations grounded in structured results.
- More advanced temporal/sequence patterns.
- Team-vs-team comparison.
- More sophisticated baseline comparisons.
- Polished map overlays and guided demo mode.

Do not sacrifice P0 correctness to implement P2 features.

### React dashboard progress

- [x] Expand both imported VALORANT competitions from the pinned GRID starter index. Validate sessions, rosters and cast joins, skip existing series and report exclusions. Keep licensed inputs and DuckDB outside the project.
- [x] Measure catalog and scouting latency on the expanded dataset. Reduce the initial payload and repeated work on filter changes.
- [x] Add responsive skeletons for startup and filter changes. Keep the layout stable and clear stale results immediately.
- [x] Add hover, focus and touch feedback for controls, agent cards and map points. Honor reduced motion.
- [x] Verify filter changes, empty results, map coverage and exports with the larger import on desktop and mobile.

Remaining follow-ups include map and patch validation against gameplay footage, round replay, cross-match comparisons and PDF export.

## 6. Proposed technical stack

| Layer | Technology | Responsibility |
|---|---|---|
| Language | Python | Application and analytics |
| UI | Streamlit | Dashboard and navigation |
| Processing | Pandas, NumPy | Parsing and transformations |
| Storage | DuckDB | Local analytical queries |
| Visualization | Plotly | Heatmaps, charts, filters |
| Clustering | scikit-learn | DBSCAN and supporting methods |
| Validation | Pydantic (optional) | Typed input/output models |
| Testing | pytest | Unit and integration tests |
| AI | Configurable LLM API | Evidence-grounded explanations |

Use the Python version compatible with the chosen dependencies and deployment target. Do not assume the newest Python version is supported by every package.

## 7. Proposed architecture

```text
GRID source files
      |
      v
Ingestion and schema validation
      |
      v
Normalized event model
      |
      v
DuckDB analytical store
      |
      +-------------------+
      |          |        |
      v          v        v
Utility      Operator   Pattern
analytics    analytics  engine
      |          |        |
      +----------+--------+
                 |
                 v
         Evidence/query layer
                 |
          +------+------+
          |             |
          v             v
      Streamlit      AI analyst
      dashboard      (optional)
          |             |
          +------+------+
                 v
           Scouting report
```

### Hybrid DuckDB contract (planned, not implemented)

- `src/ingestion/` and `src/database/schema.py`: validate one series first. Record input revision, parser version, rejects, join outcomes and coverage. Atomically replace affected normalized events, eligibility and summaries in one transaction. Identical reimports are no-ops; roll back failures to the last valid snapshot.
- Build eligibility from independently observed rounds and participation, **not** casts. Key by series, feed session, game, round, team and, for player metrics, player. Include observed zero-use rounds, disclose unknowns separately. Summarize events per round and supported metric dimensions (e.g. player, ability, region); deduplicate round keys across overlapping selections. Never sum distinct counts across groups.
- `src/database/queries.py`: use one normalized filter contract and parameterized SQL. Read summaries for supported counts; query normalized events for coordinates, evidence or unsupported combinations, with the same eligibility rules. Cache by data revision, normalized filters and method version. Never parse feeds on Streamlit reruns.
- `src/intelligence/evidence.py`: return definition, filters, event count, distinct hit and eligible rounds, distinct series, period, coverage, limitations, method version and resolvable event/round references. UI, reports and optional AI consume the same finding; response hypotheses stay separate.

### Suggested repository structure

```text
Sight Sense/
├── app.py
├── pages/
│   ├── 1_Overview.py
│   ├── 2_Utility_Intelligence.py
│   ├── 3_Operator_Profiler.py
│   ├── 4_Pattern_Detection.py
│   └── 5_AI_Scout.py
├── src/
│   ├── ingestion/
│   │   ├── grid_reader.py
│   │   ├── event_parser.py
│   │   └── ability_parser.py
│   ├── analytics/
│   │   ├── utility.py
│   │   ├── operator.py
│   │   ├── patterns.py
│   │   └── statistics.py
│   ├── database/
│   │   ├── schema.py
│   │   └── queries.py
│   ├── intelligence/
│   │   ├── evidence.py
│   │   ├── report_generator.py
│   │   └── ai_analyst.py
│   └── visualization/
│       ├── maps.py
│       └── charts.py
├── tests/
├── docs/
├── .agents/              # roadmap, instructions and engineering skills
├── .env.example
├── .gitignore
├── requirements.txt
├── AGENTS.md
├── README.md
└── AI_SHOWCASE.md
```

## 8. Data engineering rules

- Begin with a small sample of matches; do not download/process the entire dataset before understanding its schema.
- Inspect the official README, metadata files, sample event feed, and ability supplements first.
- Treat the actual source schema as authoritative. Do not invent field names or assume every event contains every field.
- Confirm how match IDs, game IDs, event IDs, round IDs, player IDs, team IDs, timestamps, map names, coordinates, weapon names, and ability names are represented.
- Match `grid_event_id` to `events[].id` on `player-used-ability` only. Check series, game, player, time and one-to-one cardinality. Separate `in_grid: false` casts from unexpected misses. Track missing maps, coordinate provenance, quality and unlocated casts. Missing supplement coverage is not evidence of non-use.
- Preserve source identifiers through every transformation.
- Store source provenance and parser version.
- Make ingestion idempotent.
- Log malformed records and schema mismatches; do not silently discard them.
- Keep licensed inputs, extracts and derived stores outside the repository (`STL_DATA_DIR`). Use synthetic fixtures for public examples. Only authorized participants may use data during the hackathon period for this project; limit real-data demonstrations to permitted audiences and uses.
- Do not upload licensed match data to an LLM unless the relevant license and provider data controls permit it.

## 9. Coordinate and map visualization rules

- Determine coordinate bounds, origin, axis direction, rotation, and map-specific transformations from source documentation or empirical validation.
- Do not assume every map uses the same coordinate system.
- Keep raw coordinates alongside transformed display coordinates.
- Validate overlays against known points or source-provided map assets.
- If map assets or exact calibration are unavailable, label the plot as a coordinate-space visualization rather than a true tactical map.
- Never fabricate map artwork or claim exact geographic placement without validation.

## 10. Development schedule

The original target schedule is December 19, 2026 to January 12, 2027 (submission deadline listed as 11:00 AM Pacific Time). Re-check the official Devpost page for any updates.

| Dates | Phase | Deliverable |
|---|---|---|
| Dec 19–21 | Data exploration | One-match parser and schema notes |
| Dec 22–25 | Data foundation | Transactional DuckDB import, eligibility, summaries and reconciliation |
| Dec 26–29 | Utility intelligence | Placeable-first heatmaps, filters and supporting rounds |
| Dec 30–Jan 2 | Operator + patterns | Evidence-gated profile and later-series validation |
| Jan 3–6 | UI + reports | Dashboard, response cards, self-scout and export; AI optional |
| Jan 7–11 | QA + submission | Tests, deployment, docs, demo video |
| Jan 12 | Submission | Final checks and submission |

If work starts later, preserve the order and reduce scope: keep ingestion, utility analysis, pattern detection, evidence, and a polished demo; cut unsupported or unfinished features.

## 11. First milestone: data feasibility

Do not begin by building the dashboard.

1. Create the project and virtual environment in PyCharm.
2. Read the official starter README, supplement notes and license; confirm authorization.
3. Download the index, metadata and one matching feed/supplement pair outside Git.
4. Inspect metadata CSVs and one compressed match feed.
5. Inspect one corresponding ability supplement.
6. Identify actual schemas and stable join keys.
7. Parse one match into a small, inspectable DataFrame.
8. Confirm round/player/ability/position coverage.
9. Write schema notes and tests.
10. Decide which product claims are supported by the available data.

Stop for review here. See the [Phase 1 schema and observed coverage](../docs/grid-schema.md) separately from the following feasibility gates; a single series cannot establish recurring opponent habits.

| Capability | Required evidence | If missing |
|---|---|---|
| Utility and filters | Verified cast, IDs, actor context, side and time | Disable unknown dimensions; show coverage |
| Region evidence | Usable caster coordinates and verified map revision/transform | Coordinate plot or event-only list, never landing sites |
| Frequency | Independent round universe and metric coverage | Counts only, no rate |
| Operator | Verified weapon identifier and evidence per action | Hide unsupported measures, never infer holds from buys |
| Self-scout and trends | Cloud9 identity, comparable cohorts and later series | Disable preset or label exploratory |
| Response card | Resolvable supporting rounds | Withhold advice; show limitations |
| JetBrains demonstration | Actual PyCharm workflow and permitted demo inputs | Use synthetic data and document only demonstrated steps |

**Milestone acceptance criteria:** Given a match identifier, a script can parse the match, identify its supported rounds and players, extract ability events, join available cast-position supplements, and produce a provenance-preserving output with no unexplained join duplication.

## 12. Quality and testing requirements

- Unit tests for parsing, normalization, coordinate transforms, clustering, aggregation, and report evidence.
- Fixtures made from small synthetic examples or permitted small samples.
- Test missing fields, unknown event types, duplicate events, unmatched supplements, null coordinates, and malformed records.
- Verify denominators manually on a small match set.
- Test that repeated events in one round do not inflate distinct-round counts.
- Test that every reported finding resolves to valid source event and round IDs.
- Add integration tests for the full one-match ingestion pipeline.
- Record data coverage and known limitations in the UI.

Acceptance cases for future phases:
- Three casts in one of four covered eligible rounds give three events and `1/4`; a fifth unknown round is disclosed separately. No eligible rounds means unavailable, not `0%`.
- Reconcile summaries and event queries through filter changes, identical reimport and failed refresh. A purchase alone produces neither holder nor angle.
- Reject a flipped overlay using independent checkpoints. Missing coordinates reduce plotted coverage, not verified cast count. Freeze earlier regions before evaluating later series.
- On synthetic data follow a finding to rounds, switch to self-scout with no residual opponent evidence and export without an LLM key.
- Proposed performance target, not a measured result: warm summary query p95 below one second over 50 synthetic series. Record hardware, row counts, filter mix, repetitions and separate cold and drill-down timings.

## 13. JetBrains AI agent workflow

Use an agent-driven workflow, but keep tasks bounded and reviewable.

For each task:
1. Ask the agent to inspect relevant files and explain its plan before editing.
2. Give it one well-defined deliverable and acceptance criteria.
3. Require it to inspect the actual source schema rather than guessing.
4. Ask it to implement the smallest coherent change.
5. Require tests and a concise summary of changed files.
6. Run the tests and inspect the diff in PyCharm.
7. Keep or revert changes deliberately.

Do not ask the agent to build the entire application in one prompt. Do not accept unverified analytics or invented data fields.

## 14. Submission checklist

- [ ] Public GitHub/GitLab/Bitbucket repository.
- [ ] Open-source license visible at repository root.
- [ ] Clear README with installation and run instructions.
- [ ] Working demo or judge-accessible build.
- [ ] Methodology write-up.
- [ ] Public YouTube demo under three minutes.
- [ ] Video shows the actual application running.
- [ ] Evidence of JetBrains tool usage.
- [ ] `AI_SHOWCASE.md` documenting real JetBrains AI workflow for the bonus prize.
- [ ] No secrets, API keys, raw licensed GRID data, or unauthorized assets committed.
- [ ] Verify all current Devpost rules and GRID licensing before submission.

## 15. Definition of done

Sight Sense is ready when a judge can install/run it, select a supported opponent/map/side, trace a habit through a highlighted region to source rounds, understand denominators and gaps, and export a useful response card without an LLM. Reconcile event and summary counts, verify self-scout isolation when available and demonstrate the workflow in PyCharm with an accurate `AI_SHOWCASE.md`.

## 16. Official references

- Hackathon: https://cloud9.devpost.com/
- Official rules: https://cloud9.devpost.com/rules
- GRID starter repository: https://github.com/cloud9esports/stl-hackathon-2026-grid-starter
- [Supplement schema](https://github.com/cloud9esports/stl-hackathon-2026-grid-starter/blob/main/val-ability-supplements/README.md) and [data license](https://github.com/cloud9esports/stl-hackathon-2026-grid-starter/blob/main/LICENSE.md)
- JetBrains AI Assistant documentation: https://www.jetbrains.com/help/pycharm/ai-assistant-in-jetbrains-ides.html
- JetBrains Agent Skills documentation: https://www.jetbrains.com/help/ai-assistant/agent-skills.html
