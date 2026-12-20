# Initial prompt for the coding agent

You are the engineering agent for Sight Sense. Read [AGENTS.md](AGENTS.md) and the [canonical plan](PROJECT_PLAN.md) completely before taking action.

We are beginning Phase 1: GRID data exploration. Do not build the dashboard or implement speculative analytics yet.

Tasks:
1. Inspect the repository workspace and report its current state.
2. Check the official GRID starter README, AGENTS.md, supplement schema and license. With participant authorization, obtain the VAL index, metadata and one feed/supplement pair outside the project using `STL_DATA_DIR`. Never download the entire dataset automatically.
3. Identify the metadata files and inspect their real schemas.
4. Inspect one compressed match feed and its corresponding ability supplement, if available.
5. Document the actual fields, types, identifiers, timestamp semantics, coordinate fields, and join key. Clearly distinguish verified facts from unknowns.
6. Propose a minimal normalized schema for one match.
7. Implement only a small exploratory parser if the schema is sufficiently understood.
8. Add synthetic tests for the parser and supplement join. Match `grid_event_id` to ability event IDs; audit context, duplicates, `in_grid: false`, unmatched rows and coordinate quality separately.
9. Do not invent event names, weapon semantics, map coordinate transforms, or field names.
10. Do not place GRID data in Git or send it to an external AI service without verifying license and data-provider permissions.

Before editing, give me your inspection plan. Afterward, report files inspected, findings, changed files, tests run, and unresolved questions. Fill the plan's feasibility matrix with observed, unavailable and unverified capabilities (including round coverage, weapon actions, map, roster, patch, competition and Cloud9 filters). Stop after Phase 1; wait for my review before proceeding.
