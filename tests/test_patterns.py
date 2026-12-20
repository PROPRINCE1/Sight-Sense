import pandas as pd
import pytest

from src.analytics.patterns import detect


def schedule(*sizes):
    return pd.DataFrame([
        {"series_id": f"s{10 - day}", "session": 1, "game_id": "g", "round_id": str(r),
         "team_id": "t", "player_id": "p", "player_name": "Player", "agent_id": "a",
         "agent": "Agent", "side": "attack", "map": "arena", "version": "1.0",
         "competition": "VAL", "started_at": f"2026-01-{day:02}T10:00:00Z", "covered": True}
        for day, size in enumerate(sizes, 1) for r in range(size)
    ])


def uses(rounds, indices, ability="wall", x=-1, y=500):
    casts = rounds.iloc[indices].copy()
    casts["ability"] = ability
    casts["x"] = x
    casts["y"] = y
    casts["event_id"] = [f"{ability}-{i}" for i in range(len(casts))]
    casts["occurred_at"] = casts.started_at
    return casts


def multi_session_sample():
    player = schedule(6, 6, 6, 6)
    player["session"] = [1, 1, 1, 2, 2, 2] * 4
    player["round_id"] = ["0", "1", "2"] * 8
    player["covered"] = pd.array([True] * 24, dtype="boolean")
    player.loc[15, "covered"] = None
    rounds = pd.concat([player.assign(player_id=f"p{i}") for i in range(5)])
    groups = []
    for i in range(15):
        indices = [0, 3, 6, 9, 12, 18, 1, 4, 7, 10, 13, 19, 12]
        x = [0] * 6 + [500] * 6 + [None]
        if i < 6:
            indices.append(15)
            x.append(0)
        group = uses(player, indices, ability=f"ability{i % 3}", x=x)
        group["player_id"] = f"p{i // 3}"
        # The first two events reuse an ID in different sessions.
        group["event_id"] = [f"{i}-0"] * 2 + [f"{i}-{j}" for j in range(2, len(group))]
        groups.append(group)
    casts = pd.concat(groups)
    casts["source_line"] = range(len(casts))
    return rounds, casts.sample(frac=1, random_state=42)


def test_multi_session_evidence_and_cell_specific_eligibility():
    rounds, casts = multi_session_sample()
    findings = detect(rounds, casts)
    assert len(findings) == len({f.id for f in findings}) == 30
    for f in findings:
        player = f.events.player_id.iloc[0]
        assert (f.hits, f.series, f.status) == (6, 4, "Exploratory")
        assert (f.earlier.period, f.later.period) == ("2026-01-01–2026-01-02", "2026-01-03–2026-01-04")
        assert (f.earlier.hits, f.earlier.eligible, f.earlier.casts) == (4, 12, 8)
        assert (f.later.hits, f.later.uncovered, f.later.unlocated) == (2, 1, 1)
        assert f.later.casts == (6 if player in ("p0", "p1") else 5)
        assert f.later.eligible == (11 if f.x0 == 0 else 10)
        expected = casts[(casts.player_id == player) & (casts.ability == f.ability)
                         & (casts.x == f.x0) & casts.covered]
        pd.testing.assert_frame_equal(f.events, expected.sort_values("source_line", ignore_index=True))


def test_rule_id_preserves_numeric_group_keys_with_nullable_dtypes():
    rounds = schedule(2).assign(team_id=8, player_id=1, agent_id=3)
    casts = uses(rounds, [0, 1], ability=4)
    types = {"player_id": "Int64", "agent_id": "Int64"}
    finding, = detect(rounds.astype(types), casts.astype({**types, "ability": "Int64"}))
    assert finding.id == "grid-v1-27e4183a9a5337c1"


def test_single_series_keeps_zero_use_rounds_and_source_events():
    rounds = schedule(5)
    rounds.loc[4, "covered"] = False
    casts = uses(rounds, [0, 0, 0, 4])
    casts["source_line"] = [31, 32, 33, 34]
    assert detect(rounds, casts) == []
    finding, = detect(rounds, casts, min_rounds=1)
    assert (finding.player_name, finding.agent, finding.ability) == ("Player", "Agent", "wall")
    assert (finding.hits, finding.eligible, finding.series, finding.excluded) == (1, 4, 1, 1)
    assert finding.status == "Exploratory"
    assert "unavailable" in finding.comparison and "1/4" in finding.comparison
    pd.testing.assert_frame_equal(finding.events.reset_index(drop=True), casts.iloc[:3].reset_index(drop=True))


def test_locations_are_ability_and_cell_specific_not_a_cast_count_filter():
    rounds = schedule(7)
    rounds["covered"] = pd.array([True] * 6 + [None], dtype="boolean")
    casts = uses(rounds, [0, 0, 1, 2, 3, 4, 6], x=[0, None, 499.9, None, float("inf"), 500, 1])
    other = uses(rounds, [5], ability="other", y=None)
    finding, = detect(rounds, pd.concat([casts, other]))
    assert (finding.x0, finding.y0, finding.cell_cm) == (0, 500, 500)
    assert (finding.hits, finding.eligible, finding.excluded) == (2, 4, 3)
    assert finding.events.event_id.tolist() == ["wall-0", "wall-2"]
    assert finding.earlier.casts == 7 and finding.earlier.unlocated == 3
    assert "coverage" in finding.comparison and "unlocated" in finding.comparison


def test_round_identity_grid_edges_and_stable_ranking():
    rounds = schedule(3, 1, 1, 1)
    rounds.loc[1:2, "round_id"] = "0"
    rounds.loc[1, "game_id"] = "g2"
    rounds.loc[2, "session"] = 2
    casts = uses(rounds, [0, 1, 2, 0, 3, 4], x=[-101, -200, -199.5, -100, -0.1, -1], y=0)
    results = detect(rounds, casts, cell_cm=100)
    assert [(f.x0, f.y0, f.series, f.hits) for f in results] == [(-100, 0, 3, 3), (-200, 0, 1, 3)]
    assert all(f.eligible == 6 for f in results)
    again = detect(rounds.sample(frac=1, random_state=1), casts.sample(frac=1, random_state=2), 100)
    assert len({f.id for f in results}) == 2
    for first, second in zip(results, again, strict=True):
        assert first.id == second.id and first.comparison == second.comparison
        pd.testing.assert_frame_equal(first.events, second.events)


def test_player_agent_and_ability_do_not_share_hits_or_denominators():
    rounds = schedule(3)
    rounds = pd.concat([rounds, rounds.assign(player_id="other"),
                        rounds.assign(agent_id="b", game_id="g2")], ignore_index=True)
    casts = pd.concat([uses(rounds, [0, 1, 3, 6]), uses(rounds, [0], ability="orb")])
    finding, = detect(rounds, casts)
    assert (finding.hits, finding.eligible) == (2, 3)
    assert set(finding.events.event_id) == {"wall-0", "wall-1"}


def test_rank_by_rounds_not_number_of_casts_within_equal_series_support():
    rounds = schedule(4)
    casts = pd.concat([uses(rounds, [0, 0, 0, 1]), uses(rounds, [0, 1, 2], ability="orb")])
    findings = detect(rounds, casts)
    assert [(f.ability, f.hits, len(f.events)) for f in findings] == [("orb", 3, 3), ("wall", 2, 4)]


def test_only_earlier_cells_can_qualify_even_if_later_hits_are_dense():
    rounds = schedule(10, 10)
    casts = uses(rounds, [*range(7), *range(10, 20)], x=[1] * 6 + [501] + [2] * 2 + [501] * 4 + [1000] * 4)
    finding, = detect(rounds, casts)
    assert finding.status == "Exploratory"
    assert (finding.hits, finding.eligible, finding.series, len(finding.events)) == (8, 20, 2, 8)
    assert finding.earlier.series_ids == ("s9",) and finding.later.series_ids == ("s8",)
    for text in ("6/10", "2/10", "-40.0 pp", "2026-01-01", "2026-01-02"):
        assert text in finding.comparison
    earlier, = detect(rounds.iloc[:10], casts.iloc[:7])
    assert finding.id == earlier.id and finding.earlier == earlier.earlier


@pytest.mark.parametrize("later, status", [([], "Not observed later"), ([10, 15], "Repeated later")])
def test_supported_windows_include_series_without_casts(later, status):
    rounds = schedule(5, 5, 5, 5)
    finding, = detect(rounds, uses(rounds, [0, 5, *later]))
    assert finding.status == status
    assert finding.later.eligible == 10 and finding.later.eligible_series == 2
    assert finding.later.series == finding.later.hits == len(later)
    assert f"{len(later)}/10" in finding.comparison


def test_no_later_denominator_is_not_an_observed_zero():
    rounds = schedule(2, 2)
    rounds.loc[2:, "covered"] = False
    finding, = detect(rounds, uses(rounds, [0, 1, 2]))
    assert finding.later.excluded == 2 and finding.later.eligible == 0
    assert "unavailable" in finding.comparison and " pp" not in finding.comparison
    assert finding.status == "Exploratory" and len(finding.events) == 2


def test_unlocated_later_cast_is_not_a_miss_and_counts_remain_visible():
    rounds = schedule(2, 2)
    casts = uses(rounds, [0, 1, 2, 3], y=[1, 1, None, float("nan")])
    finding, = detect(rounds, casts)
    assert finding.later.casts == finding.later.unlocated == finding.later.excluded == 2
    assert finding.later.eligible == finding.later.events == 0
    assert "unavailable" in finding.comparison and "0/0" not in finding.comparison


def test_unknown_patch_and_competition_limit_even_large_samples():
    rounds = schedule(5, 5, 5, 5).assign(version=None, competition="unclassified")
    finding, = detect(rounds, uses(rounds, [0, 5, 10, 15]))
    assert finding.status == "Exploratory"
    assert "patch unknown" in finding.comparison and "competition unknown" in finding.comparison


def test_patch_changes_do_not_pool_and_roster_changes_are_flagged():
    rounds = schedule(5, 5, 5, 5)
    casts = uses(rounds, [0, 5, 10, 15])
    changed = pd.concat([rounds, rounds.iloc[10:].assign(player_id="new")])
    finding, = detect(changed, casts)
    assert "roster" in finding.comparison and finding.status == "Exploratory"
    rounds.loc[10:, "version"] = "2.0"
    finding, = detect(rounds, uses(rounds, [0, 5, 10, 15]))
    assert "patch" in finding.comparison and finding.status == "Exploratory"
    assert finding.later.eligible == 0 and finding.later.excluded == 10
    assert finding.hits == 2


def test_equal_starts_stay_together_and_conflicting_series_times_fail():
    rounds = schedule(2, 2, 2)
    rounds.loc[2:, "started_at"] = "2026-01-02T10:00:00Z"
    finding, = detect(rounds, uses(rounds, [0, 1, 2, 4]))
    assert finding.earlier.series_ids == ("s9",)
    assert set(finding.later.series_ids) == {"s8", "s7"}
    rounds.loc[1, "started_at"] = rounds.started_at.iloc[-1]
    with pytest.raises(ValueError, match="started_at"):
        detect(rounds, uses(rounds, [0, 1]))


def test_invalid_parameters_ambiguous_evidence_and_empty_inputs():
    rounds = schedule(2)
    casts = uses(rounds, [0, 1])
    assert detect(pd.DataFrame(), pd.DataFrame()) == []
    assert detect(rounds, pd.DataFrame()) == []
    assert detect(rounds, casts.assign(x=None)) == []
    for kwargs in ({"cell_cm": 0}, {"min_rounds": -1}, {"cell_cm": 1.5}):
        with pytest.raises(ValueError):
            detect(rounds, casts, **kwargs)
    with pytest.raises(ValueError, match="duplicate"):
        detect(rounds, pd.concat([casts, casts]))
    with pytest.raises(ValueError, match="duplicate"):
        detect(pd.concat([rounds, rounds]), casts)
    with pytest.raises(ValueError, match="round"):
        detect(rounds, casts.assign(round_id="orphan"))
    with pytest.raises(ValueError, match="side"):
        detect(rounds, casts.assign(side="defense"))
    with pytest.raises(ValueError, match="started_at"):
        detect(rounds, casts.assign(started_at="2026-02-01T10:00:00Z"))