"""Download a single indexed VALORANT sample for authorized participants."""

import argparse
import csv
import os
import shutil
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

REVISION = "af2355877299e99b27e247951415e6fb5a40fc82"
REPOSITORY = "stl-hackathon-2026-grid-starter"
BASE = f"https://raw.githubusercontent.com/cloud9esports/{REPOSITORY}/{REVISION}"
PROJECT = Path(__file__).resolve().parents[2]
METADATA = ("characters", "games", "players", "rosters", "teams", "tournaments")


def data_dir() -> Path:
    root = Path(os.getenv("STL_DATA_DIR") or os.getenv("RAILWAY_VOLUME_MOUNT_PATH") or PROJECT.parent / REPOSITORY).resolve()
    if root.is_relative_to(PROJECT):
        raise ValueError("Choose an STL_DATA_DIR outside the project")
    return root


def fetch(root: Path, relative: str) -> Path:
    path = root / relative
    if not path.resolve().is_relative_to(root):
        raise ValueError("Destination outside data directory")
    if path.exists():
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    with urlopen(f"{BASE}/{relative}", timeout=60) as response:
        with NamedTemporaryFile(dir=path.parent, delete_on_close=False) as tmp:
            shutil.copyfileobj(response, tmp)
            size = tmp.tell()
            if not size or size != int(response.headers.get("Content-Length", size)):
                raise ValueError(f"Incomplete download: {relative}")
            tmp.close()
            Path(tmp.name).rename(path)
    return path


def series_paths(series_id: str) -> tuple[str, str]:
    if not series_id.isascii() or not series_id.isdecimal():
        raise ValueError("Expected a numeric GRID series ID")
    return f"val/events_{series_id}_grid.jsonl.zst", f"val-ability-supplements/{series_id}.jsonl.zst"


def download(series_id: str | None) -> None:
    root = data_dir()
    fetch(root, "LICENSE.md")
    index = fetch(root, "val/series.csv")
    with index.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    for table in METADATA:
        path = fetch(root, f"meta/{table}.csv")
        with path.open(encoding="utf-8-sig", newline="") as stream:
            print(table, next(csv.reader(stream)))
    if series_id is None:
        candidates = [row for row in rows if "Cloud9" in row["teams"] and row["ability_supplement"]]
        print("Indexed series:", len(rows), "Cloud9 with supplement:", len(candidates))
        recent = sorted(candidates, key=lambda row: row["scheduled_start"], reverse=True)[:5]
        with (root / "meta/games.csv").open(encoding="utf-8-sig", newline="") as stream:
            games = [game for game in csv.DictReader(stream) if game["title"] == "val"]
        for row in recent:
            matches = [g for g in games if g["series_id"] == row["series_id"]]
            print(row["series_id"], len(matches), "games; session, valid, finished:",
                  sorted({(g["session"], g["session_valid"], g["finished"]) for g in matches}))
        return
    feed, supplement = series_paths(series_id)
    if not any(row["series_id"] == series_id and row["file"] == feed
               and row["ability_supplement"] == supplement for row in rows):
        raise ValueError("No indexed VAL feed/supplement pair for that ID")
    for relative in (feed, supplement):
        path = fetch(root, relative)
        print(path, path.stat().st_size, "bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--authorized", action="store_true", required=True,
                        help="Confirm eligible hackathon participation and acceptance of the data license")
    parser.add_argument("series_id", nargs="?", help="Omit to fetch only the index and metadata")
    download(parser.parse_args().series_id)
