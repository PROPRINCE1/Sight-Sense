import pandas as pd
import pytest

from src.analytics.operator import profile
from src.ingestion.weapons import WEAPONS, weapon_events


ROUND = {"series_id": "s", "session": 1, "game_id": "g", "round_id": "r"}
SOURCE = {"envelope_id": "env", "occurred_at": "2026-01-01T00:00:00.000Z", "feed_line": 3}
PLAYERS = {p: {**ROUND, "player_id": p, "team_id": "team"} for p in ("p", "q")}


def snapshot():
    players = [{"id": p, "position": {"x": 0, "y": -4}, "inventory": {"items": [
        {"id": w, "quantity": 1, "equipped": 1, "stashed": 0},
    ]}} for p, w in [("p", "operator"), ("q", "odin")]]
    return {"id": "freeze", "type": "round-ended-freezetime", "actor": {"id": "r"},
            "includesFullState": True, "seriesState": {"games": [
                {"id": "previous", "teams": [{"id": "team", "players": players}]},
                {"id": "g", "teams": [{"id": "team", "players": players}]},
            ]}}


def combat(kind="player-killed-player", **delta):
    state = {"teamId": "team", "game": {"position": {"x": 2, "y": 5}, "weaponKills": {"operator": 4}}}
    return {"id": "combat", "type": kind, "seriesState": {"games": [{"id": "g"}]},
            "actor": {"id": "p", "state": state, "stateDelta": {"round": {"id": "p", **delta}}}}


def extract(event):
    return weapon_events(event, ROUND, PLAYERS, SOURCE)


def test_one_freeze_end_snapshot_multiple_holders_only_in_active_game():
    common = {**ROUND, **SOURCE, "event_id": "freeze", "action": "holder", "x": 0, "y": -4}
    assert extract(snapshot()) == [dict(common, player_id="p", weapon="operator"),
                                   dict(common, player_id="q", weapon="odin")]


def test_no_inference_from_other_phases_or_stashed_inventory():
    event = snapshot()
    for kind in ("game-started-round", "player-pickedUp-item", "player-dropped-item", "unknown"):
        assert extract(dict(event, type=kind)) == []
    players = event["seriesState"]["games"][1]["teams"][0]["players"]
    players[0]["inventory"]["items"][0].update(equipped=0, stashed=1)
    players[1]["inventory"]["items"][0]["id"] = "other"
    assert extract(event) == []


@pytest.mark.parametrize("weapon", sorted(WEAPONS))
def test_damage_and_kills_use_only_current_round_delta(weapon):
    source = {"source": {"name": weapon}, "damageAmount": 25}
    event = combat("player-damaged-player", damageDealtSources=[source])
    expected = {**ROUND, **SOURCE, "player_id": "p", "event_id": "combat", "weapon": weapon,
                "action": "damage", "x": 2, "y": 5}
    assert extract(event) == [expected]
    source["damageAmount"] = 0
    assert extract(event) == []
    kill = combat(kills=1, weaponKills={weapon: 1})
    assert extract(kill) == [dict(expected, action="kill")]
    kill["actor"]["stateDelta"]["round"]["firstKill"] = True
    assert extract(kill) == [dict(expected, action="opening_kill")]
    assert extract(combat(kills=1)) == []
    assert extract(combat(kills=1, weaponKills={"other": 1})) == []


@pytest.mark.parametrize("pos", [None, {"x": True, "y": 1}, {"x": 0}, {"x": 4, "y": float("inf")}])
def test_invalid_position_does_not_remove_evidence(pos):
    event = combat(kills=1, weaponKills={"operator": 1})
    event["actor"]["state"]["game"]["position"] = pos
    row, = extract(event)
    assert row["x"] is row["y"] is None


def test_reject_ambiguous_or_conflicting_evidence():
    event = combat(kills=1, weaponKills={"odin": 1, "operator": 1})
    with pytest.raises(ValueError):
        extract(event)
    with pytest.raises(ValueError):
        extract(dict(snapshot(), includesFullState=False))
    with pytest.raises(ValueError):
        weapon_events(snapshot(), dict(ROUND, round_id="other"), PLAYERS, SOURCE)
    event = combat(kills=1, weaponKills={"odin": 1})
    for active in (None, dict(ROUND, game_id="other")):
        with pytest.raises(ValueError):
            weapon_events(event, active, PLAYERS, SOURCE)
    with pytest.raises(ValueError):
        weapon_events(event, ROUND, {}, SOURCE)
    event["actor"]["state"]["teamId"] = "other"
    with pytest.raises(ValueError):
        extract(event)


def test_reject_invalid_counts_and_conflicting_inventory():
    with pytest.raises(ValueError):
        extract(combat(kills=1, weaponKills={"operator": True}))
    with pytest.raises(ValueError):
        extract(combat(kills=1, weaponKills={"odin": 1}, firstKill="true"))
    source = {"source": {"name": "odin"}, "damageAmount": 20}
    with pytest.raises(ValueError):
        extract(combat("player-damaged-player", damageDealtSources=[source, source]))
    event = snapshot()
    items = event["seriesState"]["games"][1]["teams"][0]["players"][0]["inventory"]["items"]
    items.append(dict(items[0]))
    with pytest.raises(ValueError):
        extract(event)
    items.pop()
    items[0]["stashed"] = 1
    with pytest.raises(ValueError):
        extract(event)


def row(event_id, action, player="p", **context):
    return {**ROUND, **SOURCE, "player_id": player, "player_name": player, "agent": "agent",
            "team_id": "team", "side": "attack", "map": "arena", "weapon": "operator",
            "event_id": event_id, "action": action, "x": 0, "y": 3, **context}


def test_player_agent_share_counts_holder_rounds_per_team_not_events():
    events = pd.DataFrame([
        row("freeze", "holder"), row("freeze", "holder", "q"),
        row("d1", "damage"), row("d2", "damage", x=None, y=None),
        row("k1", "opening_kill"), row("k2", "kill"),
        row("freeze2", "holder", game_id="g2", side="defense"),
        row("freeze", "holder", series_id="s2", agent="other"),
        row("freeze", "holder", "b", team_id="opponent"),
        row("d3", "damage", "c", team_id="unknown", agent=None),
    ])
    result = profile(events).set_index(["player_id", "agent"])
    p = result.loc["p", "agent"]
    assert p.holder_rounds == 2 and p.team_holder_rounds == 4 and p.holder_share == 0.5
    assert p.damage_events == 2 and p.damage_rounds == 1
    assert p.kills == 2 and p.opening_kills == 1 and p.kill_rounds == 1
    assert p.events == 6 and p.located_events == 5
    assert result.loc["p", "other"].holder_share == 0.25
    assert result.loc["b", "agent"].holder_share == 1
    assert pd.isna(result.loc["c"].iloc[0].holder_share)
    assert profile(events[events.side == "defense"]).iloc[0].holder_rounds == 1
    assert profile(events.iloc[:0]).columns.tolist() == profile(events).columns.tolist()


def test_profile_rejects_mixed_weapons_and_duplicate_evidence():
    first = row("id", "holder")
    for other in (first, row("id2", "holder", weapon="odin"), row("id3", "purchase")):
        with pytest.raises(ValueError):
            profile(pd.DataFrame([first, other]))


def test_distinct_primary_and_sidearm_are_both_counted():
    event = snapshot()
    items = event["seriesState"]["games"][1]["teams"][0]["players"][0]["inventory"]["items"]
    items.append(dict(items[0], id="classic"))
    assert [row["weapon"] for row in extract(event)] == ["operator", "classic", "odin"]
