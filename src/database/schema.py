"""Publish complete, validated series as atomic DuckDB snapshots."""

import hashlib
import json
from pathlib import Path

import duckdb
import pandas as pd

from src.ingestion.grid_reader import SeriesSample

ROUND = 'series_id, session, game_id, round_id'
PLAYER = ROUND + ', player_id'
KEY = 'series_id VARCHAR, session INTEGER, game_id VARCHAR, round_id VARCHAR'
SOURCE = 'event_id VARCHAR, occurred_at VARCHAR, envelope_id VARCHAR, feed_line INTEGER'
TABLES = {
    'rounds': f'''{KEY}, {SOURCE}, end_event_id VARCHAR, ended_at VARCHAR, map VARCHAR,
                  version VARCHAR, round_no INTEGER, PRIMARY KEY ({ROUND})''',
    'participants': f'''{KEY}, player_id VARCHAR, team_id VARCHAR NOT NULL, agent_id VARCHAR,
                        side VARCHAR, team_name VARCHAR, player_name VARCHAR, agent VARCHAR,
                        covered BOOLEAN NOT NULL, composition VARCHAR, PRIMARY KEY ({PLAYER})''',
    'casts': f'''{KEY}, player_id VARCHAR, {SOURCE}, ability VARCHAR NOT NULL,
                 supplement_line INTEGER, quality VARCHAR, x DOUBLE, y DOUBLE, z DOUBLE,
                 PRIMARY KEY (series_id, event_id)''',
    'weapons': f'''{KEY}, player_id VARCHAR, {SOURCE}, weapon VARCHAR, action VARCHAR,
                   x DOUBLE, y DOUBLE, PRIMARY KEY (series_id, event_id, player_id, weapon, action)''',
    'supplements': '''series_id VARCHAR, game_id VARCHAR, player_id VARCHAR, event_id VARCHAR,
                      ability VARCHAR, occurred_at VARCHAR, supplement_line INTEGER, quality VARCHAR,
                      x DOUBLE, y DOUBLE, z DOUBLE, status VARCHAR, PRIMARY KEY (series_id, supplement_line)''',
}


def initialize(db: duckdb.DuckDBPyConnection) -> None:
    db.execute('''CREATE TABLE IF NOT EXISTS matches (
        series_id VARCHAR PRIMARY KEY, competition VARCHAR, started_at VARCHAR,
        audit VARCHAR, digest VARCHAR, imported_at TIMESTAMP DEFAULT current_timestamp)''')
    for table, definition in TABLES.items():
        db.execute(f'CREATE TABLE IF NOT EXISTS {table} ({definition})')
    db.execute(f'''CREATE TABLE IF NOT EXISTS usage_summary (
        {KEY}, player_id VARCHAR, ability VARCHAR, events INTEGER, located INTEGER,
        PRIMARY KEY ({PLAYER}, ability))''')
    db.execute(f'''CREATE OR REPLACE VIEW cohort AS
        SELECT p.*, r.map, r.version, r.round_no, r.occurred_at AS round_start,
               r.event_id AS round_event, m.competition, m.started_at
        FROM participants p JOIN rounds r USING ({ROUND}) JOIN matches m USING (series_id)''')


def revision(db: duckdb.DuckDBPyConnection) -> str:
    return db.execute("SELECT md5(string_agg(digest, '' ORDER BY series_id)) FROM matches").fetchone()[0]


def prepare(root: Path, sample: SeriesSample) -> dict:
    rounds = sample.rounds.copy()
    sid = rounds.series_id.iloc[0]
    rounds['round_no'] = rounds.groupby('game_id').cumcount() + 1

    def metadata(name: str) -> pd.DataFrame:
        table = pd.read_csv(root / 'meta' / f'{name}.csv', dtype=str, keep_default_na=False)
        return table[(table.title == 'val') & (table.series_id == sid)]

    index = pd.read_csv(root / 'val/series.csv', dtype=str, keep_default_na=False)
    competition = index.loc[index.series_id == sid, 'event'].item() or f'Unclassified · {sid}'
    games = metadata('games')
    if (set(games.game_id) != set(rounds.game_id) or games.game_id.duplicated().any()
            or not (games.session.eq('1') & games.session_valid.eq('True') & games.finished.eq('True')).all()):
        raise ValueError('Expected a single valid session with all indexed games finished')
    versions = rounds.merge(games[['game_id', 'patch']], on='game_id')
    if not versions.version.eq(versions.patch).fillna(False).all():
        raise ValueError('Patch differs from the round snapshot')
    roster = metadata('rosters').rename(columns={'character_id': 'agent_id', 'character_name': 'agent'})
    keys = ['game_id', 'team_id', 'player_id', 'agent_id']
    roster = roster[roster.session == '1'][keys + ['team_name', 'player_name', 'agent', 'participation_status']]
    players = sample.participants.merge(roster, on=keys, how='left', validate='many_to_one')
    if set(players.game_id) != set(rounds.game_id) or players.team_name.isna().any():
        raise ValueError('Round roster missing from indexed game')
    players['covered'] = players.pop('participation_status').eq('active') & players.side.notna()
    players['composition'] = players.groupby(['game_id', 'round_id', 'team_id']).agent.transform(
        lambda names: ' / '.join(sorted(names)) if len(names) == 5 and names.all() else None)
    return {'series_id': sid, 'competition': competition, 'audit': sample.summary(),
            'rounds': rounds, 'participants': players,
            'casts': sample.casts.drop(columns=['team_id', 'side', 'agent_id']),
            'weapons': sample.weapons, 'supplements': sample.supplements}


def publish(db: duckdb.DuckDBPyConnection, sample: dict) -> bool:
    initialize(db)
    sid = sample['series_id']
    audit = json.dumps(sample['audit'], sort_keys=True)
    digest = hashlib.sha256((sid + sample['competition'] + audit).encode())
    for name in TABLES:
        frame = sample[name]
        if not frame.empty and not frame.series_id.eq(sid).fillna(False).all():
            raise ValueError(f'Unexpected series in {name}')
        digest.update(pd.util.hash_pandas_object(frame, index=False).values.tobytes())
    previous = db.execute('SELECT digest FROM matches WHERE series_id=?', [sid]).fetchone()
    if previous == (digest.hexdigest(),):
        return False
    db.begin()
    try:
        # Extend existing libraries only on the first import with observed landings.
        if 'landing_x_cm' in sample['casts']:
            db.execute('ALTER TABLE casts ADD COLUMN IF NOT EXISTS landing_x_cm DOUBLE')
            db.execute('ALTER TABLE casts ADD COLUMN IF NOT EXISTS landing_y_cm DOUBLE')
        for name in [*TABLES, 'usage_summary', 'matches']:
            db.execute(f'DELETE FROM {name} WHERE series_id=?', [sid])
        db.execute('INSERT INTO matches BY POSITION VALUES (?, ?, ?, ?, ?, DEFAULT)',
                   [sid, sample['competition'], sample['rounds'].occurred_at.min(), audit, digest.hexdigest()])
        for name in TABLES:
            frame = sample[name]
            if not frame.empty:
                db.register('incoming', frame)
                try:
                    db.execute(f'INSERT INTO {name} BY NAME SELECT * FROM incoming')
                finally:
                    db.unregister('incoming')
        for name in ('casts', 'weapons', 'participants'):
            if db.execute(f'''SELECT 1 FROM {name} ANTI JOIN cohort USING ({PLAYER})
                              WHERE series_id=? LIMIT 1''', [sid]).fetchone():
                raise ValueError(f'Unresolved round/player in {name}')
        if db.execute(f'''SELECT 1 FROM rounds ANTI JOIN participants USING ({ROUND})
                          WHERE series_id=? LIMIT 1''', [sid]).fetchone():
            raise ValueError('Round without participants')
        db.execute(f'''INSERT INTO usage_summary SELECT {PLAYER}, ability, count(*), count(x)
                       FROM casts WHERE series_id=? GROUP BY ALL''', [sid])
        counts = db.execute('''SELECT coalesce(sum(events), 0), coalesce(sum(located), 0)
                               FROM usage_summary WHERE series_id=?''', [sid]).fetchone()
        if counts != (len(sample['casts']), sample['casts'].x.count()):
            raise ValueError('Round summary and cast counts disagree')
        db.commit()
    except Exception:
        db.rollback()
        raise
    return True
