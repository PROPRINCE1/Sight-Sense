---
sessionId: session-261219-230350-1gnk
---

# Requirements

### Scope
Revise the `.agents` project plan and skill pack, not the application. The two plans describe essentially the same product under different names. Keep `.agents/PROJECT_PLAN.md` authoritative, preserve its **Sight Sense** title, and replace the duplicate with a link. No application code, data downloads, dependency changes, or new services.

### What the review found
The plan already covers GRID ingestion, cast heatmaps, recurring patterns, conditional Operator metrics, source evidence, and optional AI reports. The most valuable additions are a faster path from a pattern to a coaching decision and a backend that keeps every number reproducible. `Data/` is empty, so the plan must distinguish documented capabilities from locally verified ones.

### Revised product priorities
- **P0 — Find the habit.** Open with the strongest supported tendencies for the selected opponent, map, and side. Prioritize placeables such as Cypher trips, Killjoy Alarmbot, Vyse walls, and Chamber trips, followed by recon, smokes, reactive stall, and flashes. Map verified identifiers only. Show **caster position at use**, never an assumed trap or landing location.
- **P0 — Check the evidence.** A coach can move from a finding to a highlighted map region and then a short list of matching rounds with timestamps when available. Show distinct hit rounds / eligible rounds, match count, period, coverage, and limitations beside each finding. Display coordinate plots when a map overlay cannot be verified. Pair color with counts and clear legends.
- **P0 — Filter consistently.** Carry team, map, side, player, agent, ability, and time selection across charts, evidence, and reports. Add weapon, composition, patch, and competition filters only when reliable. Explain missing coverage instead of showing misleading zeros. Keep VALORANT and Game Changers cohorts distinct when identifiable.
- **P1 — Profile the Operator.** Separately assess purchasing, possession, firing, kills, opening encounters, and defensive positions. Show holder share by player/agent and changes across rounds where observable. Require explicit evidence for a transfer or a held angle. Treat Odin as an optional extension, not a second engine.
- **P1 — Prepare a response.** Add a no-key coaching card: observed tendency, evidence, possible response, and what to verify in VOD. Reuse the same filters and metrics for a Cloud9 self-scout preset when matches exist. Highlight habits that persist or change across comparable time windows. No unsupported lineup, effectiveness, or prediction claims.
- **P2 — Optional polish.** Keep generative explanations and advanced sequences behind accurate, responsive core workflows. Retain the PyCharm/JetBrains demonstration and `AI_SHOWCASE.md` requirements.

# Technical Design

### Hybrid DuckDB design for the roadmap
Keep the existing Python, DuckDB, Plotly, and Streamlit boundaries. Document the following architecture as planned, not implemented.

```mermaid
graph TD
 I[Validated import] --> E[DuckDB normalized events]
 I --> R[Round eligibility and coverage]
 E --> S[Round summaries]
 R --> S
 S --> Q[Filtered analytics and evidence]
 E --> Q
 R --> Q
 Q --> U[Streamlit views]
 Q --> B[Coaching cards and reports]
 Q --> A[Optional AI analyst]
 A --> B
```

- **Import:** In the proposed `src/ingestion/` and `src/database/schema.py`, validate one series first. Record input version, parser version, rejected records, join outcomes, and coverage. Refresh affected series and summaries together in a transaction; keep the last valid snapshot on failure. Reimporting identical content must not change counts.
- **Eligibility:** Preserve series, game, and round identity. Define each metric’s eligible team/player rounds independently of positive events, including observed zero-use rounds. Exclude unknown coverage explicitly. Count each qualifying round once per metric, even across overlapping summaries. Never sum distinct counts across incompatible groups.
- **Queries:** In planned `src/database/queries.py`, apply a shared filter contract and parameterized queries. Use summaries for supported counts, normalized events for spatial detail, evidence, and combinations the summaries cannot answer. Cache by data revision, normalized filters, and method version. Keep raw feed parsing out of Streamlit reruns.
- **Evidence:** In planned `src/intelligence/evidence.py`, define a finding with metric definition, filters, observed count, distinct hit and eligible rounds, distinct series, window, coverage, limitations, method version, and resolvable evidence references. Both UI and reports consume this result. Separate observations from response hypotheses.
- **Pattern checks:** In planned `src/analytics/patterns.py`, discover regions on earlier matches, then measure recurrence on later comparable matches using unchanged regions and thresholds. Report both fractions and sample sizes. Without a suitable later sample, label results exploratory, not validated.

### GRID feasibility gates
Use the [starter documentation](https://github.com/cloud9esports/stl-hackathon-2026-grid-starter), [supplement schema](https://github.com/cloud9esports/stl-hackathon-2026-grid-starter/blob/main/val-ability-supplements/README.md), and [data license](https://github.com/cloud9esports/stl-hackathon-2026-grid-starter/blob/main/LICENSE.md) as references, then verify against an authorized sample. Match `grid_event_id` to `events[].id` for corresponding ability events; check series/game context and cardinality. Keep documented `in_grid: false` casts separate from unexpected join failures. Track missing maps, coordinate source, and unlocated casts. Never count missing supplement coverage as absence of utility. Keep licensed inputs and derived stores outside the repository; use synthetic fixtures for public examples and restrict real-data demos to permitted use.

### Agent pack changes
| File under `.agents/` | Change |
|---|---|
| `PROJECT_PLAN.md` | Revise workflows, priorities, architecture, feasibility matrix, milestones, and definition of done. |
| `SiteSense_PROJECT_PLAN.md` | Retain the path as a short link to the canonical plan so bookmarks still work. |
| `AGENTS.md`, `AI_AGENT_BOOTSTRAP_PROMPT.md` | Align plan references, source safeguards, and one-series capability checks; preserve the Phase 1 stop point. |
| `skills/duckdb-analytics-performance/SKILL.md` | Define summary grain, atomic rebuilds, invalidation, query profiling, and reconciliation with event-level results. |
| `skills/valorant-map-calibration/SKILL.md` | Define permitted assets, map revisions, orientation, independent checkpoint errors, and fallback to labeled coordinate space. |
| `skills/tendency-validation/SKILL.md` | Validate previously detected habits on later matches, check sample sufficiency, and flag changes in patch, roster, or coverage. |
| `skills/valorant-event-analytics/SKILL.md`, `skills/streamlit-analytics-ui/SKILL.md` | Extend existing guidance for weapon evidence, placeable priority, self-scout, coaching cards, and consistent drill-downs rather than duplicating these skills. |
| `README.md` | Index all nine skills, describe activation triggers, and distinguish new skills from existing ingestion, detection, UI, reporting, and testing guidance. |

Give each new skill a discoverable name and description, scoped workflow, inputs, expected outputs, failure cases, and a small synthetic acceptance example. Skills are instructions for later engineering work, not runtime features.

# Validation

### Checks for this documentation change
- Resolve relative links, verify one authoritative roadmap, and match the README inventory to the nine skill directories. Verify new skill metadata, triggers, and example outcomes.
- Trace both blueprints, filtering, evidence, anti-strat, self-scouting, and JetBrains usage to a priority, data prerequisite, fallback, and acceptance check. Preserve the one-series bootstrap boundary.
- Check that the documents never describe unobserved weapon, patch, map, roster, or Cloud9 coverage as available. No application tests or real-data benchmarks are claimed in this phase.

### Acceptance examples to add for the future build
- **Counting:** Three casts in one of four fully observed eligible rounds produce three events and `1/4` round frequency. A fifth round with unknown coverage is disclosed separately. Zero eligible rounds yield unavailable, not `0%`.
- **Evidence:** Verify matching summary and event-query results after changing filters, reimporting a series, and simulating a failed refresh. Confirm a purchase without possession evidence cannot create a holder or angle.
- **Maps and trends:** A flipped overlay fails independent calibration checks. Missing coordinates reduce plotted coverage but do not erase verified cast counts. A region learned on earlier matches stays fixed during later-match evaluation.
- **Coach workflow:** On synthetic data, follow a finding to its supporting rounds, switch to self-scout, and confirm no prior opponent evidence remains. Verify a usable report without an LLM key.
- **Performance:** Set an initial target of p95 under one second for warm summary queries over a documented 50-series synthetic benchmark. Record hardware, row counts, filter mix, repetitions, and separate cold and drill-down timings. Treat this as a proposed target, not an achieved result.

# Delivery Steps

###   Step 1: Consolidate the roadmap and define the coach workflow
One authoritative plan maps the category brief to prioritized coaching outcomes.
- Update `.agents/PROJECT_PLAN.md` with placeable-first scouting, shared filters, evidence navigation, and conditional weapon profiling.
- Specify Cloud9 self-scouting, response cards, and the repeatability check across matches.
- Replace the duplicate plan body with a relative link and verify both entry points resolve to the same roadmap.

###   Step 2: Specify the hybrid backend and data safeguards
The plan defines how summary counts stay consistent with original match events.
- Document eligibility, summary grain, refresh behavior, filtered event queries, and evidence fields in the architecture and milestone sections.
- Align `.agents/AGENTS.md` and the bootstrap prompt with the official GRID guidance and the one-series feasibility matrix.
- Add explicit counting, unavailable-data, recovery, and performance acceptance examples; verify that no untested capability is presented as confirmed.

###   Step 3: Add three specialist engineering skills
Dedicated guidance covers DuckDB performance, map accuracy, and validation on later matches.
- Add `duckdb-analytics-performance`, `valorant-map-calibration`, and `tendency-validation` under `.agents/skills/`.
- Provide each skill with activation criteria, a bounded workflow, deliverables, failure handling, and a synthetic example.
- Check that each skill addresses a gap without duplicating parsing, discovery, or general testing guidance.

###   Step 4: Connect the skills to coaching tasks
The agent pack directs future development tasks to the right skills and acceptance checks.
- Extend the existing event analytics and Streamlit skills with weapon-evidence limits and the finding-to-round coaching workflow.
- Update `.agents/README.md` with the nine-skill inventory and when each skill applies.
- Check relative links, skill names, Phase 1 boundaries, and coverage of the category brief across the revised documents.