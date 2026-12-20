---
name: tactical-pattern-detection
description: Detect recurring VALORANT utility placements, player tendencies, and tactical setups across rounds and matches using transparent, testable methods.
---

# Tactical Pattern Detection

## Objective
Find repeated behaviours that are meaningful to a coach, not merely visually dense clusters.

## Workflow
1. Define the behaviour being tested in plain language.
2. Define eligible observations and exclusion rules.
3. Group comparable observations by map, side, player, agent, ability, and other relevant dimensions.
4. Validate and normalize coordinates using map-specific bounds and orientation.
5. Apply a simple baseline first; use DBSCAN or another clustering method only when appropriate.
6. Aggregate cluster membership by distinct rounds and matches.
7. Calculate frequency with an explicit denominator.
8. Compare against a baseline or other relevant groups when possible.
9. Attach supporting event, round, and match IDs.
10. Label confidence and limitations.

## Mandatory reporting fields
- Pattern ID and human-readable description.
- Map and side.
- Player/team/agent/ability dimensions.
- Number of events.
- Number of distinct eligible rounds.
- Number of distinct matches.
- Denominator and observation window.
- Spatial/temporal thresholds and algorithm parameters.
- Supporting evidence IDs.
- Limitations and confidence label.

## Pitfalls to avoid
- Multiple casts in one round must not inflate distinct-round frequency.
- A spatial cluster is not automatically a tactical setup.
- High frequency does not prove effectiveness.
- Do not compare different maps using uncalibrated coordinates.
- Do not call a result statistically significant without a suitable test.
- Do not overfit thresholds to one match.
- Low-sample findings must be marked preliminary.

## Recommended initial approach
Use deterministic grouping and spatial clustering as a transparent baseline. Keep parameters configurable and test with synthetic cases whose expected cluster membership is known.
