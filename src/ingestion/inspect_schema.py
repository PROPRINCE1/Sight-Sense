"""Report field shapes, not source records, for one locally stored series."""

import argparse
import json
from collections import Counter
from compression import zstd

from .sample import data_dir, series_paths


def shape(record: dict) -> str:
    return " ".join(f"{key}:{type(value).__name__}" for key, value in record.items())


def inspect(series_id: str) -> None:
    feed, supplement = series_paths(series_id)
    types = Counter()
    snapshots = Counter()
    cast_context = Counter()
    with zstd.open(data_dir() / feed, "rt", encoding="utf-8") as stream:
        for number, line in enumerate(stream, 1):
            envelope = json.loads(line)
            if number == 1:
                print("envelope", shape(envelope))
            for event in envelope["events"]:
                kind = event["type"]
                types[kind] += 1
                if event["includesFullState"]:
                    snapshots[kind, "seriesState" in event, (event.get("seriesState") or {}).get("valid")] += 1
                if kind == "player-used-ability":
                    cast_context[len(event["seriesState"]["games"]), bool(event["target"].get("id"))] += 1
                if types[kind] != 1 or kind not in {"game-started-round", "player-used-ability", "game-ended-round"}:
                    continue
                print(kind, shape(event))
                print("roles", event["actor"]["type"], event["target"]["type"])
                if kind == "player-used-ability":
                    print("actor game", shape(event["actor"]["state"]["game"]))
                if kind == "game-started-round":
                    game = event["actor"]["state"]
                    print("map", shape(game.get("map") or {}), "version", shape(game.get("titleVersion") or {}))
                    print("character", shape(game["teams"][0]["players"][0].get("character") or {}))
                print("games", len(event["seriesState"]["games"]), "full state", event["includesFullState"])
    print("event types", len(types), "events", types.total(), "envelopes", number)
    print("full state: type, has seriesState, valid", snapshots)
    print("cast context: games, has target ID", cast_context)
    path = data_dir() / supplement
    if not path.is_file():
        print("Supplement not present")
        return
    with zstd.open(path, "rt", encoding="utf-8") as stream:
        counts = Counter()
        for number, line in enumerate(stream, 1):
            cast = json.loads(line)
            if number == 1:
                print("supplement", shape(cast))
                interpolated = cast.get("interpolated") or {}
                print("interpolated", shape(interpolated))
                print("coordinates", shape(interpolated.get("position") or {}))
            counts[cast["in_grid"], cast["quality"]] += 1
        print("quality", counts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("series_id")
    inspect(parser.parse_args().series_id)