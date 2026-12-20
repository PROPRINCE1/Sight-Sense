# SiteSense — VALORANT Competitive Intelligence Platform

**Tagline:** Know their habits. Predict their setups. Break their strategy.

## 1. Project summary

SiteSense is an AI-assisted scouting and tactical intelligence platform for professional VALORANT and Game Changers coaching workflows. It processes match-event data and ability-position supplements to identify repeatable opponent tendencies, visualize utility usage, profile Operator players where the source data supports it, and produce evidence-backed scouting reports.

The core differentiator is the **Tactical Pattern Engine**: SiteSense should identify repeated behaviours across eligible rounds and matches, quantify how often they occur, expose the underlying evidence, and help a coach consider counter-strategies.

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

Typical workflow:
1. Select a team, opponent, map, side, player, and date/match range.
2. Review match coverage and data-quality warnings.
3. Inspect utility placement heatmaps and player profiles.
4. Review detected patterns, their frequency, sample size, and evidence.
5. Open the source rounds/events behind a finding.
6. Ask the AI analyst to summarize verified findings and propose hypotheses for coach review.
7. Export a scouting report.

## 4. Product modules

### 4.1 Utility Intelligence

- Filter ability events by team, player, agent, ability, map, side, match, and round.
- Plot cast positions on a correctly calibrated map.
- Show cast density and clustered locations.
- Compare attack and defense separately.
- Show event counts and distinct eligible rounds/matches.
- Distinguish cast location, aim direction, and inferred landing/impact location. Never label a cast position as the final landing location.
- Provide event-level evidence: match ID, round ID, timestamp, player, agent, ability, coordinates, and source event ID.

### 4.2 Operator Profiler

- Identify Operator-related weapon events only after confirming the exact source schema and weapon identifiers.
- Analyze purchases/weapon possession, usage, kills, opening engagements, and player positions where available.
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

Rules:
- Multiple casts in one round do not count as multiple independent rounds.
- Do not equate frequency with effectiveness or success.
- Do not infer causation from correlation.
- Do not call a pattern statistically significant unless an appropriate statistical test and assumptions support that claim.
- Label low-sample findings as preliminary.
- Make thresholds configurable and document them.

### 4.4 AI Scouting Analyst

- Answer questions using only retrieved, structured SiteSense findings.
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
- Utility heatmap with filters.
- At least one robust recurring-pattern detector.
- Evidence panel linking findings to source events/rounds.
- Basic Streamlit dashboard.
- Reproducible setup and tests.

### P1 — Competitive differentiators
- Operator profile, if source fields support it.
- Attack/defense comparison.
- Cross-match pattern persistence.
- AI scouting report grounded in structured results.
- PDF/HTML report export.

### P2 — Stretch goals
- More advanced temporal/sequence patterns.
- Team-vs-team comparison.
- More sophisticated baseline comparisons.
- Polished map overlays and guided demo mode.

Do not sacrifice P0 correctness to implement P2 features.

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

### Suggested repository structure

```text
sitesense/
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
├── data/                 # ignored; never commit GRID data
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
- Join ability supplements using the documented stable event identifier; validate join cardinality and unmatched rows.
- Preserve source identifiers through every transformation.
- Store source provenance and parser version.
- Make ingestion idempotent.
- Log malformed records and schema mismatches; do not silently discard them.
- Keep raw GRID data out of Git. Review GRID licensing and hackathon rules before using, sharing, deploying, or sending data to external AI services.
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
| Dec 22–25 | Data foundation | Normalized tables and DuckDB |
| Dec 26–29 | Utility intelligence | Filterable heatmaps and event evidence |
| Dec 30–Jan 2 | Operator + patterns | Operator feasibility/profile and pattern engine |
| Jan 3–6 | UI + AI | Dashboard, evidence-grounded analyst, report export |
| Jan 7–11 | QA + submission | Tests, deployment, docs, demo video |
| Jan 12 | Submission | Final checks and submission |

If work starts later, preserve the order and reduce scope: keep ingestion, utility analysis, pattern detection, evidence, and a polished demo; cut unsupported or unfinished features.

## 11. First milestone: data feasibility

Do not begin by building the dashboard.

1. Create the project and virtual environment in PyCharm.
2. Clone or download the official GRID starter repository.
3. Read its README and licensing terms.
4. Inspect metadata CSVs and one compressed match feed.
5. Inspect one corresponding ability supplement.
6. Identify actual schemas and stable join keys.
7. Parse one match into a small, inspectable DataFrame.
8. Confirm round/player/ability/position coverage.
9. Write schema notes and tests.
10. Decide which product claims are supported by the available data.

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

SiteSense is ready when a judge can install/run it, select a supported opponent/map, inspect real match-derived utility patterns, open evidence for each important finding, understand the sample sizes and limitations, and generate a useful scouting report. The application must remain useful without the optional LLM integration.

## 16. Official references

- Hackathon: https://cloud9.devpost.com/
- Official rules: https://cloud9.devpost.com/rules
- GRID starter repository: https://github.com/cloud9esports/stl-hackathon-2026-grid-starter
- JetBrains AI Assistant documentation: https://www.jetbrains.com/help/pycharm/ai-assistant-in-jetbrains-ides.html
- JetBrains Agent Skills documentation: https://www.jetbrains.com/help/ai-assistant/agent-skills.html
