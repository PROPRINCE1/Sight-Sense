# Weapon evidence — local VALORANT feed

The supported inventory IDs, damage source names and weapon-kill keys were cross-checked on the local VALORANT feeds. The importer currently recognizes Bucky, Bulldog, Classic, Frenzy, Ghost, Guardian, Judge, Marshal, Odin, Operator, Outlaw, Phantom, Sheriff, Shorty, Spectre, Stinger and Vandal. Each weapon must be explicitly attributed in the source. The Weapons selectors use covered observations, including rows without coordinates. A map with no observations for that weapon is omitted. Unavailable sides are disabled.

### Actions

| `action` | Required evidence |
|---|---|
| `holder` | Full `round-ended-freezetime` snapshot with `actor.id` equal to the active round. Select the active game by ID from `seriesState.games` (not necessarily the first). Read `teams[].players[].inventory.items[]` with weapon `id`, integer `quantity=1`, `equipped=1`, `stashed=0`. |
| `damage` | `player-damaged-player` with one `actor.stateDelta.round.damageDealtSources[]` entry, matching `source.name` and positive integer `damageAmount`. Counts events, not points, shots or engagements. |
| `kill` | `player-killed-player` with `actor.stateDelta.round.kills=1` and a single matching `weaponKills` key incremented by one, without the first-kill flag. |
| `opening_kill` | Same kill evidence with `actor.stateDelta.round.firstKill=true`. Replaces `kill` on that row; included once in total kills. Not an opening engagement. |

The sample had one freeze-end snapshot per round. The first-kill flag agreed with the first `player-killed-player` in feed order in every round, **before** filtering weapons. Combat deltas refer to the actor (`round.id` here is the player ID), not cumulative `state` totals. Damage and kills can describe the same play; do not sum them as uses.

Positions are finite GRID `position.x/y` pairs from the snapshot player or combat `actor.state.game`. Both coordinates are null if either is invalid. These are feed observations, potentially lagging, not calibrated firing locations, impacts or held angles. Holder means inventory at freeze end only; intervening possession, transfers, active selection and sustained positions are unknown. No verified purchase or firing event, nor pickup/drop target for these weapons, was found. Missing evidence does not prove absence.

### Integration

- Extend a list with `weapon_events(event, active, players, source)` after the reader updates round state. Keep reader validation and line context. A snapshot can yield multiple players: key rows by `(series_id, session, event_id, player_id, weapon)`, not `event_id` alone. Preserve `envelope_id`, `occurred_at` and `feed_line` for drill-down. Reimport old series with parser version 4 to populate the additional weapons. A primary and sidearm can appear for the same player in a freeze snapshot.
- Join participants many-to-one on `(series_id, session, game_id, round_id, player_id)` and rounds on the first four keys. Supply `team_id`, `player_name`, `agent`, `side`, `map`. Filter to **one** weapon and the desired map, side and series cohort before calling `profile(events)`. Keep all team players and actions through aggregation; apply player/agent display filters afterwards.
- One row per team/player ID/agent (including unknown agent). `holder_share` is a fraction: distinct `holder_rounds` divided by `team_holder_rounds`, the sum of observed player holder-rounds on that team in the filtered cohort. Two holders in one round contribute two. No denominator yields null. This is not a rate over eligible rounds.
- `series_count` and `observed_rounds` count distinct series and full round keys with evidence. `damage_events`, `kills` and `opening_kills` count rows as defined above; `damage_rounds` and `kill_rounds` count distinct rounds. `located_events` out of `events` reports coordinate coverage. Retain the filtered evidence frame for source IDs; players without observations have no profile row.

Run `.\.venv\Scripts\python.exe -m pytest -q tests\test_weapons.py` for synthetic checks. Local verification also checked roster joins, duplicate evidence keys, coordinate completeness and profile reconciliation without persisting match records.
