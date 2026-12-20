---
name: streamlit-analytics-ui
description: Build and refine SiteSense Streamlit pages for esports scouting, including filters, tactical visualizations, evidence drill-downs, and clear data-quality messaging.
---

# Streamlit Analytics UI

## Design goals
Create a professional coaching/analyst interface. Prioritize clarity, speed, and evidence over decorative effects.

## Page structure
- Overview: selected opponent, map, match coverage, data freshness, key findings.
- Utility Intelligence: filters, calibrated map/coordinate plot, ability heatmaps, event table.
- Operator Profiler: player profile, weapon-supported metrics, positioning and engagement evidence.
- Pattern Detection: pattern cards/table, sample sizes, confidence, evidence drill-down.
- AI Scout: question interface, retrieved evidence, grounded answer, report export.

## Interaction rules
- Lead with supported tendencies and placeables. Select a finding to highlight a region and list matching rounds, timestamps and event references. Pair density with counts, units and a legend.
- Reuse normalized filters in charts, evidence and exports. Show hit/eligible rounds, distinct series, period and excluded coverage; distinguish unavailable from observed zero. Separate identifiable competition cohorts.
- Offer Cloud9 self-scout only with matching data. On switch, clear stale selections and evidence; test that prior opponent rows do not survive.
- Provide a no-key card with observed habit, supporting rounds, possible response and VOD check. Keep hypotheses separate from observations.
- Filters must drive all relevant charts and tables consistently.
- Show empty states when no matching data exists.
- Show data coverage and sample sizes beside metrics.
- Keep raw event identifiers accessible in evidence views.
- Clearly label coordinate-space plots if exact map calibration is unavailable.
- Avoid fake/demo numbers in production paths. If using mock data, label it prominently.

## Engineering rules
- Keep data access and analytics out of page files.
- Use reusable components for repeated filters and evidence displays.
- Cache expensive deterministic queries appropriately.
- Avoid loading the full raw dataset into Streamlit on every rerun.
- Test filters with empty, single-match, and multi-match selections.
