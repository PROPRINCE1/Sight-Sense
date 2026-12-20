"""Run the local scouting workspace against imported GRID data only."""

import argparse

from src.ingestion.sample import data_dir
from src.server import serve

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8517)
    serve(data_dir() / 'sight-sense.duckdb', parser.parse_args().port)