# Sight Sense Agent Instructions

## Mission
Build Sight Sense, an evidence-first VALORANT scouting and tactical intelligence application. Read the [canonical plan](PROJECT_PLAN.md) before making architectural decisions. Stop after the [one-series feasibility check](AI_AGENT_BOOTSTRAP_PROMPT.md) for review before building persistence or UI.

## Operating mode
- Work in small, independently testable tasks.
- Before editing, inspect the relevant code/data and provide a short implementation plan.
- Do not implement unrelated features in the same task.
- After editing, run relevant tests and report changed files, commands, results, and unresolved risks.
- Ask before destructive operations, dependency upgrades, broad refactors, or changes to data/licensing boundaries.

## Source-data integrity
- Never invent GRID schema fields, identifiers, event semantics, weapon names, ability names, or map coordinate systems.
- Inspect the repository README and actual sample files first.
- Preserve original event, match, round, player, and team identifiers wherever available.
- Validate ability-supplement joins and report unmatched/duplicate records.
- Do not silently drop malformed records.
- Read the [starter instructions](https://github.com/cloud9esports/stl-hackathon-2026-grid-starter/blob/main/AGENTS.md) and license. Keep inputs, metadata and derived stores outside the project via `STL_DATA_DIR`. Use synthetic public fixtures and check staged paths before any commit.
- Start from the VAL index and one authorized series. Match supplement `grid_event_id` only to ability `events[].id`; separate `in_grid: false`, missing maps, duplicates, rejected rows and coordinate quality. Check session validity; partial snapshots are not complete state.
- Do not send GRID data to external AI services unless the license and provider settings permit it.

## Analytics integrity
- Distinguish cast position from ability landing/impact position.
- Distinguish event count, distinct round count, and distinct match count.
- Repeated events in one round must not inflate the number of independent rounds.
- Separate attack and defense where possible.
- Report sample sizes, denominators, date range, and coverage.
- Do not equate frequency with effectiveness or infer causation.
- Label low-sample patterns preliminary.
- Every surfaced insight must link to supporting source records.
- Never fabricate missing statistics or silently impute tactical facts.

## Architecture
- Prefer simple Python modules and explicit interfaces.
- Keep ingestion, analytics, database access, visualization, and AI/reporting separate.
- Keep the core product functional without an LLM key.
- Use DuckDB for analytical persistence and Streamlit for the initial UI unless a documented reason justifies a change.
- Avoid unnecessary frameworks and abstractions.

## Code quality
- Add tests for parsing and analytical logic.
- Handle missing/unknown event types explicitly.
- Use type hints for public functions.
- Keep functions focused and names descriptive.
- Avoid hard-coded file paths; use configuration.
- Keep secrets in environment variables and provide `.env.example` without secrets.
- Do not add dependencies without explaining why.

## UI and reporting
- Show data coverage and limitations.
- Make filters explicit.
- Use accurate labels and units.
- Provide evidence drill-downs for findings.
- Clearly distinguish observed facts from AI-generated hypotheses.
- If evidence is insufficient, say so.

## Task completion format
At the end of each task report:
1. What changed.
2. Files changed.
3. Tests/commands run and results.
4. Known limitations.
5. Recommended next task.
