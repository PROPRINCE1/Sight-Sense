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

Prioritize verified placeable identifiers before recon, smokes, reactive stall and flashes. Label coordinates as caster position at use, never a landing point. Include unlocated casts in event counts and report plot coverage separately. Derive eligible rounds independently from participation and coverage, not from positive events.

## Operator metrics
Before implementing, inspect weapon, inventory, kill, and position event schemas. Determine whether weapon purchase, possession, firing, and kill attribution are separately represented.

Only calculate metrics supported by the source:
- Operator purchase/possession/usage frequency.
- Operator-attributed kills.
- Opening engagements with the weapon.
- Player position while the weapon is held or used.
- Attack/defense and map differences.

Compute each action independently. A purchase alone proves neither possession nor use. For holder share, divide distinct player/agent holder-rounds by total observed player holder-rounds; report unknown intervals. Changes across rounds are not transfers without explicit handoff evidence. A shot location does not prove a held angle; require sustained equipped-position observations. Define opening encounters independently of opening kills. Apply these gates to Odin if enabled.

## Statistical discipline
- Distinguish counts from rates.
- Define every denominator.
- Do not treat repeated events in one round as independent rounds.
- Compare like with like: same map, side, event type, and relevant context.
- Do not claim causation or effectiveness from usage frequency alone.
- Add tests with manually verifiable small examples.

## Output
Every metric should include its definition, value, denominator, coverage, and evidence identifiers.
