# SiteSense Agent Pack

This pack contains the project plan, persistent agent instructions, and six focused Agent Skills for building SiteSense.

## Contents

- `PROJECT_PLAN.md` — product definition, architecture, roadmap, quality bar, and submission checklist.
- `AGENTS.md` — project-wide instructions for coding agents that support this file.
- `AI_AGENT_BOOTSTRAP_PROMPT.md` — initial bounded task for Phase 1.
- `skills/grid-data-engineering/` — GRID ingestion and schema validation.
- `skills/valorant-event-analytics/` — match, utility, and Operator analytics.
- `skills/tactical-pattern-detection/` — recurring pattern methodology.
- `skills/streamlit-analytics-ui/` — dashboard and visualization implementation.
- `skills/evidence-grounded-scouting/` — grounded AI analyst and report generation.
- `skills/python-testing/` — testing strategy.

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
The skills are project-specific instructions authored for SiteSense, not external packages that automatically add code or APIs. The agent must still inspect source data and implement/test the requested functionality.

Always re-check GRID licensing, the official hackathon rules, and JetBrains documentation before submission or data sharing.
