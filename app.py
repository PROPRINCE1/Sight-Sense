"""Run the local scouting workspace with your library or a temporary practice library."""

import argparse
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from src.ingestion.sample import data_dir
from src.server import serve

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=int(os.environ.get('PORT', 8517)))
    parser.add_argument('--host', default='0.0.0.0' if os.environ.get('PORT') else '127.0.0.1')
    parser.add_argument('--demo', action='store_true', help='Run four synthetic series locally without touching your library')
    args = parser.parse_args()
    if args.demo:
        from src.demo import create_practice_library

        with TemporaryDirectory(prefix='sight-sense-') as folder:
            database = Path(folder) / 'practice.duckdb'
            create_practice_library(database)
            serve(database, args.port, '127.0.0.1', practice=True)
    else:
        serve(data_dir() / 'sight-sense.duckdb', args.port, args.host)
