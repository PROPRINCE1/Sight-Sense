"""Run the local scouting workspace against imported GRID data only."""

import argparse
import os

from src.ingestion.sample import data_dir
from src.server import serve

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=int(os.environ.get('PORT', 8517)))
    parser.add_argument('--host', default='0.0.0.0' if os.environ.get('PORT') else '127.0.0.1')
    args = parser.parse_args()
    serve(data_dir() / 'sight-sense.duckdb', args.port, args.host)