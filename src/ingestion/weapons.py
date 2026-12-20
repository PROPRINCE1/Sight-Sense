"""Extract point-in-time inventory and event-local weapon evidence from GRID."""

import math

# IDs observed in inventory, single-source damage and weapon kill deltas.
WEAPONS = frozenset({
    "operator", "odin", "vandal", "phantom", "bulldog", "guardian", "marshal", "outlaw",
    "bucky", "judge", "spectre", "stinger", "classic", "frenzy", "ghost", "sheriff", "shorty",
})


def _position(state: dict) -> tuple:
    position = state.get("position")
    if isinstance(position, dict):
        x, y = position.get("x"), position.get("y")
        if all(type(n) in (int, float) and math.isfinite(n) for n in (x, y)):
            return x, y
    return None, None


def _count(row: dict, key: str) -> int:
    value = row[key]
    if type(value) is not int or value < 0:
        raise ValueError(f"expected nonnegative integer for {key}")
    return value


def _combat(kind: str, delta: dict) -> tuple[str, str] | None:
    if kind == "player-damaged-player":
        sources = delta["damageDealtSources"]
        if len(sources) != 1:
            raise ValueError("expected one damage source")
        weapon = sources[0]["source"]["name"]
        if weapon in WEAPONS and _count(sources[0], "damageAmount") > 0:
            return weapon, "damage"
        return None

    kills = delta.get("weaponKills", {})
    if not WEAPONS.intersection(kills):
        return None
    weapon = next(iter(kills))
    if len(kills) != 1 or _count(delta, "kills") != 1 or _count(kills, weapon) != 1:
        raise ValueError("ambiguous weapon kill delta")
    opening = delta.get("firstKill", False)
    if not isinstance(opening, bool):
        raise ValueError("expected boolean firstKill")
    return weapon, "opening_kill" if opening else "kill"


def weapon_events(event: dict, active: dict | None, players: dict, source: dict) -> list[dict]:
    """Return one row per supported player/weapon observation, not per envelope."""
    kind = event["type"]
    if kind not in {"round-ended-freezetime", "player-damaged-player", "player-killed-player"}:
        return []
    if not active:
        raise ValueError("weapon event outside a known round")

    def observation(player_id, team_id, weapon, action, state):
        if player_id not in players or players[player_id]["team_id"] != team_id:
            raise ValueError("weapon player or team differs from round roster")
        x, y = _position(state)
        return {
            "series_id": active["series_id"], "session": active["session"],
            "game_id": active["game_id"], "round_id": active["round_id"],
            "player_id": player_id, "event_id": event["id"], "envelope_id": source["envelope_id"],
            "occurred_at": source["occurred_at"], "feed_line": source["feed_line"],
            "weapon": weapon, "action": action, "x": x, "y": y,
        }

    actor = event["actor"]
    games = event["seriesState"]["games"]
    if kind != "round-ended-freezetime":
        delta = actor["stateDelta"]["round"]
        evidence = _combat(kind, delta)
        if not evidence:
            return []
        if len(games) != 1 or games[0]["id"] != active["game_id"] or delta["id"] != actor["id"]:
            raise ValueError("weapon game or actor mismatch")
        state = actor["state"]
        return [observation(actor["id"], state["teamId"], *evidence, state.get("game") or {})]

    current = [game for game in games if game["id"] == active["game_id"]]
    if event["includesFullState"] is not True or actor["id"] != active["round_id"] or len(current) != 1:
        raise ValueError("expected full freeze-end snapshot for active game and round")
    rows = []
    seen = set()
    for team in current[0]["teams"]:
        for player in team["players"]:
            player_id = player["id"]
            for item in player["inventory"]["items"]:
                weapon = item["id"]
                if weapon not in WEAPONS or not _count(item, "equipped"):
                    continue
                if ((player_id, weapon) in seen or _count(item, "quantity") != 1
                        or item["equipped"] != 1 or _count(item, "stashed") != 0):
                    raise ValueError("ambiguous freeze-end weapon inventory")
                seen.add((player_id, weapon))
                rows.append(observation(player_id, team["id"], weapon, "holder", player))
    return rows
