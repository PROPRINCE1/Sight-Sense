# Sight Sense Agent Pack

This pack contains one [project plan](PROJECT_PLAN.md), [agent instructions](AGENTS.md), a [Phase 1 bootstrap](AI_AGENT_BOOTSTRAP_PROMPT.md) and nine focused engineering skills.

## Contents

- [grid-data-engineering](skills/grid-data-engineering/SKILL.md) — inspect feeds, validate ingestion and join supplements.
- [python-testing](skills/python-testing/SKILL.md) — design synthetic fixtures and run regression checks.
- [duckdb-analytics-performance](skills/duckdb-analytics-performance/SKILL.md) — implement round summaries, atomic refresh, query parity and profiling.
- [valorant-event-analytics](skills/valorant-event-analytics/SKILL.md) — define utility and weapon metrics from verified actions.
- [valorant-map-calibration](skills/valorant-map-calibration/SKILL.md) — validate asset rights and transforms before overlays.
- [tactical-pattern-detection](skills/tactical-pattern-detection/SKILL.md) — discover candidate habits.
- [tendency-validation](skills/tendency-validation/SKILL.md) — evaluate frozen candidates on later series.
- [streamlit-analytics-ui](skills/streamlit-analytics-ui/SKILL.md) — build coaching cards, filters and evidence drill-downs.
- [evidence-grounded-scouting](skills/evidence-grounded-scouting/SKILL.md) — generate evidence-backed reports and optional explanations.

## Install in PyCharm

JetBrains documents Agent Skills support for Claude Agent and Codex in AI Assistant. Skills are not currently listed as supported for Junie in the agent compatibility table. Check the current documentation for your installed IDE version.

For supported agents:
1. Open **Settings → Tools → AI Assistant → Skills**.
2. Open Skills Settings and choose **Manage Skill Directories**.
3. Add the `skills` folder from this pack as a local skill directory.
4. Enable the skills you want.
5. Install them at Project level where possible.
6. Add `AGENTS.md` to the project root for agents that support it.
7. Use the bootstrap prompt in `AI_AGENT_BOOTSTRAP_PROMPT.md`.

If using an agent that does not support Agent Skills, keep `AGENTS.md` and `PROJECT_PLAN.md` in the repository and explicitly attach them as context in the agent chat.

## Recommended enabled skills

Start with:
1. `grid-data-engineering`
2. `valorant-event-analytics`
3. `tactical-pattern-detection`
4. `python-testing`

Enable `streamlit-analytics-ui` when the data foundation is stable, and `evidence-grounded-scouting` when the evidence/query layer exists. Avoid loading every skill into every task if the agent supports selective activation.

## Important
The skills are project-specific instructions for Sight Sense, not external packages that automatically add code or APIs. The agent must still inspect source data and implement/test the requested functionality.

Always re-check GRID licensing, the official hackathon rules, and JetBrains documentation before submission or data sharing.
