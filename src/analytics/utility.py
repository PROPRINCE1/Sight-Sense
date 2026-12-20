"""Display priorities for observed GRID IDs; unknown abilities remain selectable."""

import pandas as pd

from src.database.schema import ROUND

GROUPS = {
    'Placeable': {'alarmbot', 'shear', 'trapwire', 'trademark', 'turret', 'nanoswarm', 'spycam'},
    'Recon': {'recon-bolt', 'owl-drone', 'haunt'},
    'Smoke': {'dark-cover', 'cloudburst', 'poison-cloud', 'ruse', 'nebula-dissipate'},
    'Stall': {'slow-orb', 'barrier-orb', 'razorvine', 'snake-bite'},
    'Flash': {'curveball', 'blindside', 'arc-rose'},
}


def category(ability: str) -> str:
    return next((group for group, ids in GROUPS.items() if ability in ids), 'Other')


def priority(ability: str) -> int:
    return [*GROUPS, 'Other'].index(category(ability))


def breakdown(casts: pd.DataFrame) -> pd.DataFrame:
    uses = casts.assign(round_key=casts.groupby(ROUND.split(', ')).ngroup())
    result = uses.groupby('ability', as_index=False).agg(
        casts=('event_id', 'size'), rounds=('round_key', 'nunique'),
        series=('series_id', 'nunique'), located=('x', 'count'))
    result.insert(0, 'type', result.ability.map(category))
    return result.assign(rank=result.ability.map(priority)).sort_values(
        ['rank', 'rounds', 'ability'], ascending=[True, False, True]).drop(columns='rank')