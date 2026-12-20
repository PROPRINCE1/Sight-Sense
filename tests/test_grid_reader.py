import json
from compression import zstd

import pytest

from src.ingestion.grid_reader import read_series
from src.ingestion.sample import PROJECT, data_dir, series_paths


@pytest.fixture
def records():
    player = {"id": "p", "character": {"id": "c", "name": "agent"}}
    game = {"id": "g", "map": {"name": "arena"}, "teams": [
        {"id": "t", "side": "attack", "players": [player]},
    ]}
    boundary = {"actor": {"id": "g", "state": game}, "target": {"id": "r"},
                "includesFullState": True, "seriesState": {"valid": True}}
    cast = {"type": "player-used-ability", "actor": {"id": "p", "state": {
        "teamId": "t", "side": "attack"}}, "target": {"id": "ability"},
        "seriesState": {"games": [{"id": "g"}]}}
    events = [
        {"id": "start", "type": "grid-started-feed", "includesFullState": True},
        {"id": "open", "type": "game-started-round", **boundary},
        {"id": "a", **cast}, {"id": "b", **cast},
        {"id": "other", "type": "unknown-event"},
        {"id": "close", "type": "game-ended-round", **boundary},
        {"id": "end", "type": "grid-ended-feed", "includesFullState": True},
    ]
    time = "2026-01-01T00:00:00.000Z"
    feed = [{"id": "env", "seriesId": "1", "occurredAt": time, "sequenceNumber": 1, "events": events}]
    extra = {"series_id": "1", "game_id": "g", "player_id": "p", "ability": "ability",
             "occurred_at": time, "in_grid": True, "quality": "ok",
             "interpolated": {"position": {"x": 0, "y": -3, "z": 2}}}
    return feed, [dict(extra, grid_event_id="a"), dict(extra, grid_event_id="b"),
                  dict(extra, in_grid=False, grid_event_id=None)]


def parse(tmp_path, feed, supplements):
    for name, rows in zip(series_paths("1"), [feed, supplements]):
        if rows is None:
            continue
        path = tmp_path / name
        path.parent.mkdir(exist_ok=True)
        with zstd.open(path, "wt", encoding="utf-8") as stream:
            for row in rows:
                stream.write((row if isinstance(row, str) else json.dumps(row)) + "\n")
    return read_series(tmp_path, "1")


def test_one_round_two_casts_and_separate_non_grid_rows(tmp_path, records):
    sample = parse(tmp_path, *records)
    assert len(sample.rounds) == len(sample.participants) == 1
    assert sample.casts.event_id.tolist() == ["a", "b"]
    assert sample.casts.round_id.tolist() == ["r", "r"]
    assert sample.casts.iloc[0].to_dict().items() >= {
        "x": 0, "y": -3, "game_id": "g", "envelope_id": "env", "agent_id": "c",
        "team_id": "t", "side": "attack", "feed_line": 1, "supplement_line": 1,
    }.items()
    assert sample.event_types["unknown-event"] == 1
    assert sample.supplements.status.tolist() == ["matched", "matched", "outside_grid"]


@pytest.mark.parametrize("position", [None, {"x": "bad", "y": 1}, {"x": 1, "y": None}, {"x": True, "y": 0}])
def test_missing_invalid_and_gap_positions_preserve_casts(tmp_path, records, position):
    feed, supplements = records
    supplements[0]["interpolated"] = {"position": position}
    supplements[1]["quality"] = "gap_exceeded"
    sample = parse(tmp_path, feed, supplements)
    assert len(sample.casts) == 2
    assert sample.casts.x.isna().all() and sample.casts.y.isna().all()
    assert sample.casts.quality.tolist() == ["ok", "gap_exceeded"]


def test_missing_file_and_unmatched_keys(tmp_path, records):
    feed, supplements = records
    missing = parse(tmp_path, feed, None)
    assert not missing.has_supplement and len(missing.casts) == 2
    assert missing.casts.supplement_line.isna().all()
    supplements[0]["grid_event_id"] = "unknown"
    sample = parse(tmp_path, feed, supplements)
    assert sample.supplements.status.tolist() == ["unmatched", "matched", "outside_grid"]
    assert sample.casts.supplement_line.isna().tolist() == [True, False]


@pytest.mark.parametrize("field", ["series_id", "game_id", "player_id", "occurred_at", "ability"])
def test_join_context_must_agree(tmp_path, records, field):
    feed, supplements = records
    supplements[0][field] = "wrong"
    with pytest.raises(ValueError, match="line 1"):
        parse(tmp_path, feed, supplements)


@pytest.mark.parametrize("source", ["feed", "supplement"])
def test_duplicate_ids_and_malformed_records_fail_with_location(tmp_path, records, source):
    feed, supplements = records
    if source == "feed":
        feed[0]["events"][3]["id"] = "a"
    else:
        supplements[1]["grid_event_id"] = "a"
    with pytest.raises(ValueError, match="duplicate"):
        parse(tmp_path, feed, supplements)
    with pytest.raises(ValueError, match="line 1"):
        parse(tmp_path, ["{"] if source == "feed" else feed, ["{"])


def test_unsupported_sessions_invalid_state_and_missing_fields(tmp_path, records):
    feed, supplements = records
    with pytest.raises(ValueError, match="session"):
        parse(tmp_path, feed * 2, supplements)
    feed[0]["events"][-2]["seriesState"]["valid"] = False
    with pytest.raises(ValueError, match="valid"):
        parse(tmp_path, feed, supplements)
    del feed[0]["events"][2]["actor"]["id"]
    with pytest.raises(ValueError, match="line 1"):
        parse(tmp_path, feed, supplements)


def test_data_boundaries(monkeypatch):
    monkeypatch.setenv("STL_DATA_DIR", str(PROJECT / "Data"))
    with pytest.raises(ValueError, match="outside"):
        data_dir()
    with pytest.raises(ValueError, match="numeric"):
        series_paths("../1")


def test_zero_cast_round_and_repeatable_summary(tmp_path, records):
    feed, _ = records
    del feed[0]["events"][2:4]
    result = parse(tmp_path, feed, None).summary()
    assert result["rounds"] == result["player_rounds"] == 1
    assert result["grid_casts"] == result["matched"] == result["located_grid_casts"] == 0
    assert len(result["source_sha256"]) == 1
    assert result == read_series(tmp_path, "1").summary()


def test_feed_to_database_with_roster_and_missing_supplement(tmp_path, records):
    import duckdb
    import pandas as pd

    from src.database.queries import Filters, explore
    from src.database.schema import prepare, publish

    feed, _ = records
    feed[0]['events'][1]['actor']['state']['titleVersion'] = {'name': 'v1'}
    sample = parse(tmp_path, feed, None)
    meta = tmp_path / 'meta'
    meta.mkdir()
    base = dict(title='val', series_id='1', game_id='g', session='1')
    pd.DataFrame([dict(series_id='1', event='Practice')]).to_csv(tmp_path / 'val/series.csv', index=False)
    pd.DataFrame([dict(**base, session_valid=True, finished=True, patch='v1')]).to_csv(meta / 'games.csv', index=False)
    roster = dict(**base, team_id='t', player_id='p', character_id='c', team_name='A', player_name='B',
                  character_name='C', participation_status='active')
    pd.DataFrame([roster]).to_csv(meta / 'rosters.csv', index=False)
    with duckdb.connect() as db:
        publish(db, prepare(tmp_path, sample))
        result = explore(db, Filters('t', 'arena', 'attack', competition='Practice'))
        assert (result.counts.events, result.counts.hits, result.counts.located) == (2, 1, 0)
        assert result.casts.event_id.tolist() == ['a', 'b']
        assert result.weapons.empty
        pd.DataFrame([dict(**base, session_valid=False, finished=True, patch='v1')]).to_csv(meta / 'games.csv', index=False)
        with pytest.raises(ValueError, match='valid session'):
            prepare(tmp_path, sample)


def test_inconsistent_non_grid_marker_is_not_a_join(tmp_path, records):
    feed, supplements = records
    supplements[0]["in_grid"] = False
    with pytest.raises(ValueError, match="disagree"):
        parse(tmp_path, feed, supplements)


def test_same_round_id_across_games_and_side_switch(tmp_path, records):
    from copy import deepcopy

    feed, supplements = records
    events = feed[0]["events"]
    second = deepcopy(events[1:6])
    for event in second:
        event["id"] += "2"
    for boundary in (second[0], second[-1]):
        boundary["actor"]["id"] = "g2"
        boundary["actor"]["state"]["id"] = "g2"
        boundary["actor"]["state"]["teams"][0]["side"] = "defense"
    for cast in second[1:3]:
        cast["seriesState"]["games"][0]["id"] = "g2"
        cast["actor"]["state"]["side"] = "defense"
    events[-1:-1] = second
    sample = parse(tmp_path, feed, supplements)
    assert len(sample.rounds) == 2
    assert sample.casts.side.tolist() == ["attack", "attack", "defense", "defense"]
    assert sample.summary()["games_without_matches"] == 1
    assert sample.summary()["grid_only"] == 2


def test_canceled_opening_requires_exact_reverse_event_references(tmp_path, records):
    feed, supplements = records
    events = feed[0]["events"]
    opening = [{"type": kind, "id": f"start-{i}"} for i, kind in enumerate((
        "series-started-game", "game-started-gameClock", "game-started-round",
        "round-started-freezetime", "game-set-gameClock"))]
    opening[2] = dict(events[1], id="canceled")
    opening.append(dict(events[2], id="void-cast"))
    supplements.append(dict(supplements[0], grid_event_id="void-cast"))
    undo = [{"type": e["type"].replace("-", "-!", 1), "revertedEventId": e["id"], "id": f"undo-{i}"}
            for i, e in enumerate(reversed(opening))]
    events[1:1] = opening + undo
    sample = parse(tmp_path, feed, supplements)
    assert sample.summary()["canceled_openings"] == 1
    assert sample.summary()["reverted_casts"] == sample.summary()["reverted_supplements"] == 1
    assert sample.casts.event_id.tolist() == ["a", "b"]
    assert sample.rounds.event_id.tolist() == ["open"]
    assert len(sample.participants) == 1 and sample.summary()["matched"] == 2
    undo[2]["revertedEventId"] = "wrong"
    with pytest.raises(ValueError, match="mismatched opening"):
        parse(tmp_path, feed, supplements)
    events[1 + len(opening):1 + len(opening) + len(undo)] = undo[:2]
    with pytest.raises(ValueError, match="incomplete"):
        parse(tmp_path, feed, supplements)
