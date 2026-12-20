---
name: duckdb-analytics-performance
description: Design and profile hybrid DuckDB queries, round summaries and atomic refreshes when implementing or optimizing the scouting backend.
---

# DuckDB analytics performance

Inputs: validated events, round participation and coverage, source/parser revisions, filter contract and a representative query mix. Leave feed parsing to ingestion.

1. Specify eligibility independently per metric and team/player at series/session/game/round grain. Retain covered zero-use rounds; disclose unknowns. Store event counts by round and supported dimensions, not pre-summed distinct denominators.
2. Stage changed series, validate keys and reconcile counts. Replace events, eligibility, summaries and revision together in one transaction. Roll back on failure; skip unchanged revisions.
3. Bind filters as parameters. Query events for unsupported filter combinations, locations and evidence. Union distinct round keys across groups. Cache by snapshot revision, normalized filters and method version.
4. Compare against event-level reference queries under identical filters. On disagreement, block publication and report divergent keys. Profile with `EXPLAIN ANALYZE` before tuning.

Deliver summary grain and SQL, parity checks and a benchmark recording hardware, rows, filter mix, repetitions, cold and warm p95 and evidence timings. Target warm summary p95 under one second on 50 synthetic series; never report an unmeasured target as achieved.

Synthetic check: three events across two ability groups in the same round, three observed empty rounds and one unknown yield three events, `1/4` and one exclusion. Reimport or a failed rebuild leaves counts and active revision unchanged.