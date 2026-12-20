"""Validate local round uploads before opening DuckDB for writing."""

import csv
import hashlib
import io
import math
import re
from compression import zstd
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb
import pandas as pd

from src.database.schema import prepare, publish
from .grid_reader import read_series
from .sample import series_paths
from .weapons import WEAPONS

MAX_UPLOAD = 24 * 1024 * 1024
BASE_COLUMNS = 'series,game,round,map,patch,team,side,player,agent,occurred_at,action,item,x_cm,y_cm'
CSV_COLUMNS = BASE_COLUMNS + ',landing_x_cm,landing_y_cm'
LOCAL = 'Local rounds'


class UploadError(ValueError):
    """A validation message safe to show in the import dialog."""


def _position(row: dict[str, str], prefix: str = '') -> tuple[float | None, float | None]:
    x_key, y_key = prefix + 'x_cm', prefix + 'y_cm'
    if not row.get(x_key) and not row.get(y_key):
        return None, None
    try:
        x, y = float(row[x_key]), float(row[y_key])
        if math.isfinite(x) and math.isfinite(y) and max(abs(x), abs(y)) <= 1_000_000:
            return x, y
    except ValueError:
        pass
    raise UploadError(f'Provide both {x_key} and {y_key} in centimetres or leave both empty.')


def _timestamp(value: str) -> str:
    try:
        stamp = datetime.fromisoformat(value)
        if stamp.tzinfo is not None:
            return stamp.astimezone(UTC).isoformat(timespec='microseconds')
    except (ValueError, OverflowError):
        pass
    raise UploadError('Use a timestamp with a time zone, such as 2026-01-01T12:00:00Z.')


def csv_sample(content: bytes) -> dict:
    """One CSV represents one new local series. Rows identify observed players."""
    if len(content) > 4 * 1024 * 1024:
        raise UploadError('CSV files must be at most 4 MB.')
    reader = csv.reader(io.StringIO(content.decode('utf-8-sig'), newline=''), strict=True)
    columns = next(reader, [])
    if sorted(columns) not in (sorted(BASE_COLUMNS.split(',')), sorted(CSV_COLUMNS.split(','))):
        raise UploadError('Use the column headings from the round template.')
    rounds, roster, games, sides = {}, {}, {}, {}
    casts, weapons = [], []
    seen = set()
    sid = None
    for values in reader:
        if not values:
            continue
        line = reader.line_num
        try:
            if line > 25001:
                raise UploadError('Split this file into series of at most 25,000 rows.')
            if len(values) != len(columns):
                raise UploadError('Wrong number of columns.')
            row = dict(zip(columns, (v.strip() for v in values)))
            for key, value in row.items():
                if not value and key not in ('item', 'x_cm', 'y_cm', 'landing_x_cm', 'landing_y_cm'):
                    raise UploadError(f'Missing {key}.')
                if len(value) > 100 or not value.isprintable():
                    raise UploadError(f'Invalid {key}.')
            if not re.fullmatch(r'[A-Za-z0-9_-]{1,60}', row['series']):
                raise UploadError('Use letters, digits, hyphens or underscores for the series ID.')
            current = 'local-' + row['series']
            if sid and sid != current:
                raise UploadError('Upload one series per file.')
            sid = current
            if not re.fullmatch(r'[1-9][0-9]{0,3}', row['round']):
                raise UploadError('Enter a positive round number.')
            number = int(row['round'])
            game = row['game']
            arena = (row['map'].lower(), row['patch'])
            if games.setdefault(game, arena) != arena:
                raise UploadError('Map or patch changed within the same game.')
            stamp = _timestamp(row['occurred_at'])
            key = dict(series_id=sid, session=1, game_id=game, round_id=str(number))
            source = dict(event_id=f'row-{line}', feed_line=line, occurred_at=stamp)
            rnd = (game, number)
            if rnd not in rounds or stamp < rounds[rnd]['occurred_at']:
                rounds[rnd] = dict(**key, **source, map=arena[0], version=arena[1], round_no=number)
            side = row['side'].lower()
            team, player, agent = row['team'], row['player'], row['agent'].lower()
            if side not in {'attacker', 'defender'}:
                raise UploadError('Side must be attacker or defender.')
            if sides.setdefault((rnd, team), side) != side:
                raise UploadError('A team cannot play both sides in one round.')
            pid = f'local:{team}:{player}'
            person = dict(**key, player_id=pid, player_name=player, team_id='local:'+team,
                          team_name=team, side=side, agent_id=agent, agent=agent, covered=True)
            if roster.setdefault((rnd, pid), person) != person:
                raise UploadError('Player or agent changed within a round.')
            action, item = row['action'].lower(), row['item'].lower()
            x, y = _position(row)
            landing_x, landing_y = _position(row, 'landing_')
            if landing_x is not None and action != 'cast':
                raise UploadError('Landing coordinates are only valid for casts.')
            identity = (rnd, pid, action, item, None if action == 'holder' else stamp)
            if identity in seen:
                raise UploadError('Duplicate observation. Use distinct timestamps for repeated events.')
            seen.add(identity)
            event = dict(**key, **source, player_id=pid, x=x, y=y)
            if action == 'cast' and item:
                if landing_x is not None:
                    event.update(landing_x_cm=landing_x, landing_y_cm=landing_y)
                casts.append(dict(**event, ability=item, quality='uploaded' if x is not None else 'missing'))
            elif action in {'holder', 'damage', 'kill', 'opening_kill'}:
                if item not in WEAPONS:
                    raise UploadError('Choose a supported weapon for this action.')
                weapons.append(dict(**event, weapon=item, action=action))
            elif action != 'roster' or item or x is not None:
                raise UploadError('Check action and item against the template instructions.')
        except UploadError as error:
            raise UploadError(f'Line {line} · {error}') from error
    if not casts and not weapons:
        raise UploadError('Include at least one cast or weapon observation.')
    audit = {'source': 'csv', 'sha256': hashlib.sha256(content).hexdigest(), 'rounds': len(rounds),
             'casts': len(casts), 'weapon_observations': len(weapons)}
    # publish() reconciles the number of located casts even for weapon-only uploads.
    cast_frame = pd.DataFrame(casts) if casts else pd.DataFrame(columns=['x'])
    return dict(series_id=sid, competition=LOCAL, audit=audit, rounds=pd.DataFrame(rounds.values()),
                participants=pd.DataFrame(roster.values()), casts=cast_frame,
                weapons=pd.DataFrame(weapons), supplements=pd.DataFrame())


def _check_compressed(path: Path) -> None:
    # Bound memory and expansion before giving an uploaded file to the GRID reader.
    with zstd.open(path, 'rb', options={zstd.DecompressionParameter.window_log_max: 27}) as stream:
        total = 0
        while line := stream.readline(4 * 1024 * 1024 + 1):
            total += len(line)
            if len(line) > 4 * 1024 * 1024 or total > 512 * 1024 * 1024:
                raise UploadError('Expanded GRID file or event line is too large.')


def parse_upload(root: Path, content: bytes, series: str = '', feed_bytes: str = '') -> dict:
    if not content or len(content) > MAX_UPLOAD:
        raise UploadError('Choose a nonempty file up to 24 MB.')
    if not series and not feed_bytes:
        try:
            return csv_sample(content)
        except (UnicodeError, csv.Error) as error:
            raise UploadError('Choose a valid UTF-8 CSV file.') from error
    if not re.fullmatch('[0-9]{1,24}', series) or not re.fullmatch('[0-9]{1,9}', feed_bytes):
        raise UploadError('Invalid GRID series ID or file length.')
    split = int(feed_bytes)
    if not 0 < split <= len(content):
        raise UploadError('Incomplete GRID file.')
    if not all((root / file).is_file() for file in ('val/series.csv', 'meta/games.csv', 'meta/rosters.csv')):
        raise UploadError('Install the GRID index and metadata first, or upload a round CSV.')
    with TemporaryDirectory(dir=root) as temp:
        folder = Path(temp)
        try:
            for name, data in zip(series_paths(series), (content[:split], content[split:])):
                if data:
                    path = folder / name
                    path.parent.mkdir()
                    path.write_bytes(data)
                    _check_compressed(path)
            return prepare(root, read_series(folder, series))
        except UploadError:
            raise
        except (ValueError, TypeError, IndexError, KeyError, OverflowError, EOFError, zstd.ZstdError) as error:
            raise UploadError('Check the GRID feed, series metadata and matching supplement.') from error


def save_upload(database: Path, sample: dict) -> dict:
    sid = sample['series_id']
    with duckdb.connect(database) as db:
        if db.execute("SELECT 1 FROM information_schema.tables WHERE table_name='matches'").fetchone():
            if db.execute('SELECT 1 FROM matches WHERE series_id=?', [sid]).fetchone():
                raise UploadError('This series already exists. No data was replaced.')
        publish(db, sample)
    return dict(series_id=sid, rounds=len(sample['rounds']), casts=len(sample['casts']),
                weapons=len(sample['weapons']))
