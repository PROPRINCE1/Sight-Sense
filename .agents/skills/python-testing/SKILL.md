---
name: python-testing
description: Create and run focused pytest tests for SiteSense parsers, data joins, analytics, clustering, coordinate transformations, and report evidence.
---

# Python Testing for SiteSense

## Workflow
1. Inspect the function and its callers.
2. Identify normal, boundary, missing, malformed, and duplicate-input cases.
3. Create small deterministic fixtures; prefer synthetic fixtures where licensed data should not be copied.
4. Assert exact outputs and invariants.
5. Run focused tests, then the full suite.
6. Report failures without weakening assertions merely to make tests pass.

## Essential SiteSense cases
- Unknown event type.
- Missing optional fields.
- Malformed JSONL record.
- Duplicate event ID.
- Ability supplement with no matching event.
- Multiple supplements matching one event unexpectedly.
- Null or invalid coordinates.
- Multiple casts in one round.
- Same pattern across multiple rounds and matches.
- Attack/defense separation.
- Empty filters and no-result queries.
- Evidence IDs that do not resolve.
- AI report numeric claims not present in evidence packet.

## Quality bar
Tests should verify behaviour and analytical correctness, not implementation details. Do not use real secrets or commit licensed source data in fixtures.
