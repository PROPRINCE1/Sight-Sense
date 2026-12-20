import duckdb
import pandas as pd
import pytest

from src.database.queries import Filters, explore, totals
from src.database.schema import publish, revision
from src.demo import demo_series


@pytest.fixture
def db():
    with duckdb.connect() as con:
        yield con


def test_round_denominator_and_refresh(db):
    sample = demo_series(0)
    rows = sample['participants']
    player = rows.iloc[0]
    selected = rows[rows.player_id == player.player_id].head(5)
    sample['participants'] = selected.copy()
    sample['participants'].loc[selected.index[-1], 'covered'] = False
    sample['weapons'] = pd.DataFrame()
    sample['rounds'] = sample['rounds'].head(5)
    cast = sample['casts'].iloc[0].to_dict()
    sample['casts'] = pd.DataFrame([dict(cast, event_id=f'e{i}', ability=a)
                                    for i, a in enumerate(['one', 'one', 'two'])])
    scope = Filters(player.team_id, sample['rounds'].iloc[0]['map'], player.side)
    assert publish(db, sample)
    before = revision(db)
    assert not publish(db, sample)
    assert revision(db) == before
    result = explore(db, scope)
    assert (result.counts.events, result.counts.hits, result.counts.eligible, result.counts.excluded) == (3, 1, 4, 1)
    assert result.counts.rate == 0.25
    assert len(result.casts) == 3
    assert totals(db, Filters(scope.team_id, scope.map, scope.side, ability='one')).events == 2
    assert totals(db, Filters(scope.team_id, scope.map, scope.side, ability="' OR TRUE --")).rate == 0
    assert totals(db, Filters('missing', scope.map, scope.side)).rate is None
    sample['casts'].loc[1, 'event_id'] = 'e0'
    with pytest.raises(duckdb.ConstraintException):
        publish(db, sample)
    assert revision(db) == before
    assert totals(db, scope) == result.counts


def test_filter_parity_across_series_and_teams(db):
    for i in range(4):
        publish(db, demo_series(i))
    for team in ['north', 'c9']:
        for side in ['attacker', 'defender']:
            for ability in [None, 'alarmbot', 'dark-cover']:
                scope = Filters(team, 'Ascent', side, ability=ability)
                result = explore(db, scope)
                assert result.counts.events == len(result.casts)
                assert result.counts.hits == len(result.casts.drop_duplicates(['series_id', 'round_id']))
                assert result.counts.series == 4
                assert set(result.rounds.team_id) == {team}
                assert set(result.rounds.side) == {side}
                assert len(result.weapons) > 0
                assert set(result.weapons.team_id) == {team}
    assert totals(db, Filters('north', 'Ascent', 'defender', series_id='demo-01')).series == 1