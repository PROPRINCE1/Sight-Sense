"""Build the local scouting database from explicitly selected, downloaded series."""

import argparse

import duckdb

from src.database.schema import prepare, publish, revision
from .grid_reader import read_series
from .sample import data_dir


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--authorized', action='store_true', required=True,
                        help='Confirm eligibility and acceptance of the hackathon data license')
    parser.add_argument('series_id', nargs='+')
    args = parser.parse_args()
    root = data_dir()
    with duckdb.connect(root / 'sight-sense.duckdb') as db:
        for sid in args.series_id:
            sample = read_series(root, sid)
            changed = publish(db, prepare(root, sample))
            print(sid, 'published' if changed else 'unchanged', len(sample.rounds), 'rounds,',
                  len(sample.casts), 'casts,', sample.casts.x.count(), 'located,',
                  len(sample.weapons), 'weapon observations')
        print('Snapshot:', revision(db))


if __name__ == '__main__':
    main()