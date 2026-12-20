"""One bound filter contract for round summaries, evidence and exports."""

from dataclasses import asdict, dataclass, replace

import duckdb
import pandas as pd

from src.analytics.operator import profile
from .schema import PLAYER, ROUND

METHOD = 'grid-rounds-v1'


def catalog(db: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    return db.execute(f'''SELECT competition, team_name, team_id, map, side, version,
        composition, player_id, player_name, agent, series_id, started_at, ability,
        list(DISTINCT round_no ORDER BY round_no) AS round_numbers
        FROM cohort LEFT JOIN usage_summary USING ({PLAYER})
        GROUP BY ALL
        ORDER BY started_at DESC, team_name, map, side, player_name, ability''').df()


def weapon_catalog(db: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Match the exact join and coverage conditions used by explore()."""
    return db.execute(f'''SELECT competition, team_name, team_id, map, side, version,
        composition, player_id, player_name, agent, series_id, started_at, weapon,
        list(DISTINCT round_no ORDER BY round_no) AS round_numbers
        FROM cohort JOIN weapons USING ({PLAYER}) WHERE covered
        GROUP BY ALL ORDER BY started_at DESC, team_name, map, side, player_name, weapon''').df()


def audits(db: duckdb.DuckDBPyConnection, scope: 'Filters') -> pd.DataFrame:
    sql, args = scope.cohort()
    return db.execute(f'''SELECT series_id, imported_at, audit FROM matches WHERE series_id IN
                          (SELECT series_id FROM ({sql})) ORDER BY started_at''', args).df()


@dataclass(frozen=True)
class Filters:
    team_id: str
    map: str
    side: str
    competition: str | None = None
    series_id: str | None = None
    version: str | None = None
    composition: str | None = None
    player_id: str | None = None
    agent: str | None = None
    ability: str | None = None
    round_no: int | None = None
    weapon: str = 'Operator'

    def cohort(self) -> tuple[str, list]:
        fields = {k: v for k, v in asdict(self).items() if k not in ('ability', 'weapon') and v is not None}
        return 'SELECT * FROM cohort WHERE ' + ' AND '.join(f'{k}=?' for k in fields), list(fields.values())


@dataclass(frozen=True)
class Counts:
    events: int
    hits: int
    eligible: int
    excluded: int
    series: int
    located: int

    @property
    def rate(self) -> float | None:
        return self.hits / self.eligible if self.eligible else None


@dataclass
class Scout:
    filters: Filters
    counts: Counts
    rounds: pd.DataFrame
    casts: pd.DataFrame
    weapons: pd.DataFrame
    profile: pd.DataFrame


def totals(db: duckdb.DuckDBPyConnection, scope: Filters) -> Counts:
    sql, args = scope.cohort()
    row = db.execute(f'''WITH per_round AS (
        SELECT {ROUND}, bool_or(covered) AS seen, sum(events) FILTER (covered) AS uses,
               sum(located) FILTER (covered) AS plotted
        FROM ({sql}) LEFT JOIN (SELECT * FROM usage_summary WHERE ? IS NULL OR ability=?) USING ({PLAYER})
        GROUP BY ALL)
        SELECT coalesce(sum(uses),0), count(*) FILTER (uses>0), count(*) FILTER (seen), count(*) FILTER (NOT seen),
               count(DISTINCT series_id) FILTER (seen), coalesce(sum(plotted),0) FROM per_round''',
                     [*args, scope.ability, scope.ability]).fetchone()
    return Counts(*row)


def explore(db: duckdb.DuckDBPyConnection, scope: Filters) -> Scout:
    sql, args = scope.cohort()
    rounds = db.execute(sql + ' ORDER BY started_at, round_no, player_id', args).df()
    events = f'FROM ({sql}) JOIN {{}} USING ({PLAYER}) WHERE covered AND '
    casts = db.execute('SELECT * ' + events.format('casts') + '(? IS NULL OR ability=?) ORDER BY occurred_at',
                       [*args, scope.ability, scope.ability]).df()
    team_sql, team_args = replace(scope, player_id=None, agent=None).cohort()
    weapons = db.execute(f'''SELECT * FROM ({team_sql}) JOIN weapons USING ({PLAYER})
                             WHERE covered AND weapon=lower(?) ORDER BY occurred_at''',
                         [*team_args, scope.weapon]).df()
    stats = profile(weapons)
    for field in ('player_id', 'agent'):
        value = getattr(scope, field)
        if value is not None:
            weapons = weapons[weapons[field] == value]
            stats = stats[stats[field] == value]
    counts = totals(db, scope)
    distinct = len(casts.drop_duplicates(ROUND.split(', ')))
    if (counts.events, counts.hits, counts.located) != (len(casts), distinct, casts.x.count()):
        raise ValueError('Evidence and summary diverged; rebuild the selected series')
    return Scout(scope, counts, rounds, casts, weapons, stats)
