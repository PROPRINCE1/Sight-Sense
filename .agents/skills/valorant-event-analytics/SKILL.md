---
name: valorant-event-analytics
description: Implement reliable VALORANT match-event analytics for SiteSense, including round context, ability usage, weapon events, player tendencies, and map/side comparisons.
---

# VALORANT Event Analytics

## First principles
- Use only semantics confirmed by the actual GRID schema and documentation.
- Preserve match, round, player, team, event, and timestamp identifiers.
- Separate event parsing from metric calculation.
- Keep raw values and derived values distinguishable.

## Utility metrics
For ability events, calculate as supported:
- Cast count.
- Distinct rounds with at least one cast.
- Distinct matches.
- Cast timing relative to round start, if timestamps support it.
- Player, agent, ability, map, and side breakdowns.
- Position distribution and cluster membership.

A cast coordinate is not necessarily the projectile landing point or final area affected. Label it accurately.

## Operator metrics
Before implementing, inspect weapon, inventory, kill, and position event schemas. Determine whether weapon purchase, possession, firing, and kill attribution are separately represented.

Only calculate metrics supported by the source:
- Operator purchase/possession/usage frequency.
- Operator-attributed kills.
- Opening engagements with the weapon.
- Player position while the weapon is held or used.
- Attack/defense and map differences.

Do not infer an Operator player's identity from one purchase or one round. Include sample sizes and coverage.

## Statistical discipline
- Distinguish counts from rates.
- Define every denominator.
- Do not treat repeated events in one round as independent rounds.
- Compare like with like: same map, side, event type, and relevant context.
- Do not claim causation or effectiveness from usage frequency alone.
- Add tests with manually verifiable small examples.

## Output
Every metric should include its definition, value, denominator, coverage, and evidence identifiers.
