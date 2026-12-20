"""Reproducible local timings; no licensed inputs or Streamlit cache."""

import os
import platform
from statistics import quantiles
from time import perf_counter

import duckdb

from src.demo import demo_database
from .queries import Filters, explore, totals


def main() -> None:
    print(platform.platform(), platform.processor(), os.cpu_count(), 'logical CPUs', duckdb.__version__)
    with demo_database(50) as db:
        for table in ('matches', 'rounds', 'participants', 'casts', 'usage_summary'):
            print(table, db.execute(f'SELECT count(*) FROM {table}').fetchone()[0])
        scopes = [Filters('north', 'Ascent', 'defender'), Filters('c9', 'Haven', 'attacker', ability='alarmbot'),
                  Filters('north', 'Ascent', 'attacker', player_id='north-1'),
                  Filters('c9', 'Haven', 'defender', series_id='demo-01')]
        for query in (totals, explore):
            times = []
            for i in range(41):
                start = perf_counter()
                query(db, scopes[i % len(scopes)])
                times.append(1000 * (perf_counter() - start))
            print(query.__name__, f'first {times[0]:.1f} ms; warm p95 (40) {quantiles(times[1:], n=20)[-1]:.1f} ms')


if __name__ == '__main__':
    main()