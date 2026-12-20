# GRID feasibility — one VALORANT series

Scope: one authorized Cloud9 series from the [starter](https://github.com/cloud9esports/stl-hackathon-2026-grid-starter), selected from the VAL index for a matching [ability supplement](https://github.com/cloud9esports/stl-hackathon-2026-grid-starter/blob/main/val-ability-supplements/README.md). Reproduce with the [local commands](../README.md). The summary includes input hashes and parser version. No licensed records are bundled.

### Observed source structure

- The index links `series_id` to `file`, `ability_supplement`, `teams`, `event`, `stage` and `scheduled_start`. Use schedule for selection, not as event time. Scope CSV IDs by `title` (`val`), keep them as strings, and do not join on display names.
- `meta/games.csv` has series, game, session, `session_valid`, `finished`, map, patch, team IDs and scores. This sample had one valid session with all games finished. `meta/rosters.csv` links game/session, team, player, character and participation status. `players.csv`, `teams.csv`, `characters.csv` and `tournaments.csv` expose the corresponding ID/name lookups. A player's latest team and a game-level side do not establish round context.
- Both compressed files are UTF-8 JSON Lines. No explicit schema version was observed in the envelope. Each envelope has string `seriesId`, `id`, `correlationId`, `occurredAt` (UTC, milliseconds), integer `sequenceNumber` and an `events` array. `events[].id` is the event identifier, not the envelope ID. Events in an envelope share its time.
- Feed start/end markers set `includesFullState` but have no `seriesState`. Check `valid` on the last actual full snapshot. Partial states are not replacements. Round starts carry `actor.id` (game), `target.id` (round) and `actor.state` with `map.name`, `titleVersion.name`, teams, their sides and players with `character.id`. Match `game-ended-round` against both IDs.
- On `player-used-ability`, `actor.id` is the player, `actor.state` carries `teamId` and `side`, `target.id` is the ability and `seriesState.games` identifies one game. Round membership comes from the active round, not nearest timestamp. Unhandled event types are counted, not interpreted.
- Supplement `grid_event_id` (nullable string) joins only to the ability event ID. Check `series_id`, `game_id`, `player_id`, exact UTC `occurred_at` and non-null `ability`. `in_grid` is boolean. `false` with null ID is a separate observed cast, not a join failure or proof of a specific phase. Keep unexpected misses in both directions visible.
- Use finite `interpolated.position.{x,y,z}` numbers only for `quality=ok`. Units are documented as centimetres, z up. Do not use gap interpolation, extrapolation or lagging feed positions as substitutes. Retain rejected coordinates' quality and source line. `view` and `velocity` are not landing evidence.

### In-memory model and future storage keys

| Table | Grain and evidence |
|---|---|
| `rounds` | Series/session/game/round, map and title version, start/end event IDs and times, start envelope and line |
| `participants` | Round key plus player; team, side and character from round-start roster, independent of casts |
| `casts` | One row per GRID ability event; round/player keys, ability, time, event/envelope IDs, line references, quality and optional caster coordinates |
| `supplements` | One row per source line, including nullable event ID, context, quality, location and match status |

The reader fails on malformed records, duplicate keys, conflicting context, reversals, discontinuous sequences, multiple sessions, invalid final state and ambiguous rounds. It does not implement arbitrary event replay. A future transactional import should add series/game metadata and a normalized event table, preserve these keys and independently verify eligibility before publishing rates.

### Feasibility observed locally

| Capability | Outcome and limit |
|---|---|
| Utility and evidence | Every GRID cast resolved one-to-one to a supplement and a round with player, team, side and agent. Separate non-GRID rows exist. Specific placeable categories still require identifier mapping. |
| Positions | All games have matches; some rows exceed the frame-gap threshold. Count these casts but leave them unlocated. No landing locations or calibrated map overlays. |
| Round coverage | Roster snapshots exist independently of casts. Not yet a validated per-metric denominator; no frequency or effectiveness claims. |
| Weapon actions | Pickup, drop, kill, inventory and weapon-stat fields are candidates. No direct purchase or firing event type observed. Operator-specific identity, possession intervals, transfers and held angles are unverified. |
| Filters and comparison | Cloud9 appears in the index and the sample has map, roster and title version data. Patch equivalence, competition classification including Game Changers, other rosters and cross-series recurrence remain unverified. |
| Coaching workflow | Evidence references are available for later drill-down. No dashboard, DuckDB benchmark, response generator or JetBrains demo has been validated in this phase. |