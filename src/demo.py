"""Deterministic, entirely invented coaching scenarios. Never mixed with GRID imports."""

from datetime import UTC, datetime, timedelta
from pathlib import Path
from random import Random

import duckdb
import pandas as pd

from src.database.schema import publish


def demo_series(index: int) -> dict:
    rng = Random(index)
    sid = f'demo-{index + 1:02}'
    start = datetime(2026, 1, 4, 16, tzinfo=UTC) + timedelta(days=index * 3)
    rounds, participants, casts, weapons = [], [], [], []
    squads = [('north', 'Northstar', ['Iris', 'Flint', 'Lumen', 'Echo', 'Ash']),
              ('c9', 'Cloud9', ['Orbit', 'Tide', 'Nova', 'Frost', 'Kite'])]
    agents = ['killjoy', 'omen', 'sova', 'jett', 'sage']
    abilities = ['alarmbot', 'dark-cover', 'recon-bolt', 'cloudburst', 'slow-orb']
    for game_number, arena in enumerate(['Ascent', 'Haven']):
        for number in range(1, 21):
            key = dict(series_id=sid, session=1, game_id=f'g{game_number}', round_id=f'r{number}')
            time = start + timedelta(hours=game_number, minutes=number * 2)
            tag = f'{sid}-{game_number}-{number}'
            rounds.append(dict(**key, map=arena, round_no=number, version='Demo A', event_id=tag,
                               occurred_at=time.isoformat(), end_event_id=f'{tag}-end',
                               ended_at=(time + timedelta(seconds=90)).isoformat()))
            for team, name, players in squads:
                defending = (number <= 10) == (team == 'north')
                for i, player in enumerate(players):
                    actor = dict(**key, player_id=f'{team}-{i}')
                    participants.append(dict(**actor, player_name=player, team_id=team, team_name=name,
                                             agent_id=agents[i], agent=agents[i], covered=True,
                                             composition=' / '.join(sorted(agents)),
                                             side='defender' if defending else 'attacker'))
                    source = dict(**actor, occurred_at=(time + timedelta(seconds=5 + i * 8)).isoformat(),
                                  envelope_id=f'{tag}-{team}-{i}', feed_line=number)
                    if (i == 3 and number % 3 == 0) or (i == 1 and number % 8 == 0):
                        weapon = 'operator' if i == 3 or number == 8 else 'odin'
                        for action in (['holder', 'opening_kill'] if number % 2 == 0 else ['holder']):
                            weapons.append(dict(**source, event_id=f'{tag}-{team}-{i}-{action}', weapon=weapon,
                                                action=action, x=100 * number, y=-120 * i))
                    if rng.random() < (0.08 if i == 0 else 0.29):
                        continue
                    for j in range(2 if i == 1 and number % 2 else 1):
                        repeat = (i == 0 and number % 10 < (8 if index < 2 else 6))
                        x = (1250 if defending else -1250) + game_number * 500
                        y = 750 if team == 'north' else -750
                        if not repeat:
                            x, y = rng.randrange(-4, 5) * 500 + 250, rng.randrange(-3, 4) * 500 + 250
                        located = number != 7 or i != 1
                        casts.append(dict(**source, ability=abilities[i], event_id=f'{tag}-{team}-{i}-{j}',
                                          quality='ok' if located else 'gap_exceeded',
                                          x=x + rng.randint(-190, 190) if located else None,
                                          y=y + rng.randint(-190, 190) if located else None, z=0 if located else None))
    return dict(series_id=sid, competition='Practice league', audit={'synthetic': True},
                rounds=pd.DataFrame(rounds), participants=pd.DataFrame(participants),
                casts=pd.DataFrame(casts), weapons=pd.DataFrame(weapons), supplements=pd.DataFrame())


def demo_database(count: int = 4) -> duckdb.DuckDBPyConnection:
    db = duckdb.connect()
    for index in range(count):
        publish(db, demo_series(index))
    return db


def create_practice_library(path: Path) -> None:
    """Build the isolated local walkthrough using the same publisher as imports."""
    if path.exists():
        raise FileExistsError(path)
    with duckdb.connect(path) as db:
        for index in range(4):
            sample = demo_series(index)
            sample['rounds']['version'] = sample['rounds']['map'].map({'Ascent': '13.05', 'Haven': '13.04'})
            # Center the invented scenarios on supported map frames.
            for key in ('casts', 'weapons'):
                sample[key]['y'] -= 4500
            publish(db, sample)
