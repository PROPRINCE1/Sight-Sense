---
name: grid-data-engineering
description: Inspect, parse, validate, and normalize Cloud9/GRID VALORANT match feeds and ability supplements for SiteSense. Use when exploring schemas, building ingestion, joining event supplements, or storing match data.
---

# GRID Data Engineering

## Workflow
1. Read the official dataset README and licensing terms before processing.
2. Inspect real metadata and sample files before writing parsers.
3. Confirm file compression, JSONL structure, schema version, and actual field names.
4. Identify stable identifiers for matches, rounds, events, players, teams, and ability supplements.
5. Parse a single match first; retain source IDs and provenance.
6. Join supplements only through the documented stable key.
7. Validate join cardinality, unmatched rows, duplicate keys, and null coordinates.
8. Normalize into explicit tables/dataframes and persist with DuckDB.
9. Add fixtures and tests for every discovered schema behaviour.

## Required safeguards
- Never guess a field name or event meaning.
- Never assume all event types share one schema.
- Never silently discard malformed records.
- Preserve raw identifiers and timestamps.
- Make ingestion idempotent.
- Do not commit raw GRID data or derived data unless the license explicitly allows it.
- Do not send licensed data to an external model without verifying permission and data controls.

## Expected outputs
- A schema note documenting observed fields and types.
- A parser with explicit handling of unknown/missing fields.
- A normalized sample dataset.
- A validation summary with record counts and join statistics.
- Tests covering valid, missing, malformed, duplicate, and unmatched records.

## Completion report
State the files inspected, schema actually observed, records parsed, join results, tests run, and unresolved assumptions.
