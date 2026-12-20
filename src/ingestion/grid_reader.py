"""Explore one complete, single-session VALORANT series without replaying partial states."""

import argparse
import hashlib
import json
import math
from collections import Counter
from collections.abc import Iterator
from compression import zstd
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from .sample import data_dir, series_paths
from .weapons import weapon_events

PARSER_VERSION = "4"

# Only this complete pre-play restart has been verified. Other reversals
# require replaying state and must still block the import.
_OPENING = ("series-started-game", "game-started-gameClock", "game-started-round",
            "round-started-freezetime", "game-set-gameClock")


@dataclass
class SeriesSample:
    rounds: pd.DataFrame
    participants: pd.DataFrame
    casts: pd.DataFrame
    weapons: pd.DataFrame
    supplements: pd.DataFrame
    event_types: Counter[str]
    has_supplement: bool
    source_sha256: dict[str, str]

    def summary(self) -> dict:
        matches = self.supplements["status"].value_counts()
        return {
            "parser_version": PARSER_VERSION,
            "source_sha256": self.source_sha256,
            "events": self.event_types.total(),
            "games": self.rounds.game_id.nunique(),
            "rounds": len(self.rounds),
            "reverted_casts": self.event_types["player-!used-ability"],
            "reverted_supplements": int(matches.get("reverted", 0)),
            "canceled_openings": self.event_types["game-!started-round"],
            "players": self.participants.player_id.nunique(),
            "player_rounds": len(self.participants),
            "rounds_with_map": int(self.rounds["map"].notna().sum()),
            "rounds_with_version": int(self.rounds.version.notna().sum()),
            "grid_casts": len(self.casts),
            "weapon_observations": len(self.weapons),
            "casts_with_agent": int(self.casts.agent_id.notna().sum()),
            "casts_with_side": int(self.casts.side.notna().sum()),
            "supplement_present": self.has_supplement,
            "supplement_rows": len(self.supplements),
            "matched": int(matches.get("matched", 0)),
            "outside_grid": int(matches.get("outside_grid", 0)),
            "unmatched_supplements": int(matches.get("unmatched", 0)),
            "grid_only": int(self.casts.supplement_line.isna().sum()),
            "games_without_matches": len(set(self.rounds.game_id) - set(
                self.casts.loc[self.casts.supplement_line.notna(), "game_id"]
            )),
            "located_grid_casts": int(self.casts.x.notna().sum()),
            "matched_quality": self.casts.quality.value_counts().to_dict(),
        }


@contextmanager
def _at(path: Path, number: int) -> Iterator[None]:
    try:
        yield
    except (KeyError, TypeError, AttributeError, ValueError) as exc:
        raise ValueError(f"{path.name} line {number}: {exc}") from exc


def _text(row: dict, key: str) -> str:
    value = row[key]
    if not isinstance(value, str) or not value:
        raise ValueError(f"expected nonempty string for {key}")
    return value


def _roster(game: dict, key: dict) -> dict[str, dict]:
    players = {}
    for team in game["teams"]:
        for player in team["players"]:
            player_id = _text(player, "id")
            if player_id in players:
                raise ValueError("duplicate player in round")
            players[player_id] = {
                **key, "player_id": player_id, "team_id": _text(team, "id"),
                "side": team.get("side"), "agent_id": (player.get("character") or {}).get("id"),
            }
    return players


def _cast(event: dict, active: dict | None, players: dict, source: dict) -> dict:
    games = event["seriesState"]["games"]
    if not active or len(games) != 1 or games[0]["id"] != active["game_id"]:
        raise ValueError("cast outside a known game/round")
    player = players[_text(event["actor"], "id")]
    state = event["actor"].get("state") or {}
    if state.get("teamId", player["team_id"]) != player["team_id"]:
        raise ValueError("cast team differs from round roster")
    if state.get("side", player["side"]) != player["side"]:
        raise ValueError("cast side differs from round roster")
    return {
        **player, **source, "event_id": event["id"], "ability": _text(event["target"], "id"),
        "side": state.get("side", player["side"]), "supplement_line": None,
        "quality": None, "x": None, "y": None, "z": None,
    }


def _read_feed(path: Path, series_id: str) -> tuple[list, list, dict, Counter, list, dict]:
    rounds, participants, casts = [], [], {}
    weapons = []
    types = Counter()
    event_ids, round_ids = set(), set()
    players = {}
    active = None
    valid = None
    opening = []
    canceled = {}
    undoing = False
    with zstd.open(path, "rt", encoding="utf-8") as stream:
        for number, line in enumerate(stream, 1):
            with _at(path, number):
                envelope = json.loads(line)
                if envelope["seriesId"] != series_id:
                    raise ValueError("wrong series")
                if envelope["sequenceNumber"] != number:
                    raise ValueError("sequence gap or unsupported second session")
                source = {"feed_line": number, "envelope_id": _text(envelope, "id"),
                          "occurred_at": _text(envelope, "occurredAt")}
                if not isinstance(envelope["events"], list) or not envelope["events"]:
                    raise ValueError("expected a nonempty event list")
                for event in envelope["events"]:
                    kind = _text(event, "type")
                    if types["grid-ended-feed"] or (not types and kind != "grid-started-feed"):
                        raise ValueError("event outside feed session")
                    types[kind] += 1
                    event_id = _text(event, "id")
                    if event_id in event_ids:
                        raise ValueError("duplicate GRID event ID")
                    event_ids.add(event_id)
                    if "-!" in kind or undoing:
                        if not undoing:
                            if not active or tuple(k for k, _ in opening[:len(_OPENING)]) != _OPENING:
                                raise ValueError("reversal requires state replay")
                            undoing = True
                        original, original_id = opening.pop()
                        if kind != original.replace("-", "-!", 1) or event.get("revertedEventId") != original_id:
                            raise ValueError("incomplete or mismatched opening reversal")
                        if original == "player-used-ability":
                            canceled[original_id] = casts.pop(original_id)
                        if not opening:
                            # This entire opening was undone before freeze end. Keep
                            # earlier games intact and require a fresh roster snapshot.
                            round_ids.remove((active["game_id"], active["round_id"]))
                            rounds.pop()
                            del participants[len(participants) - len(players):]
                            players = {}
                            active = valid = None
                            undoing = False
                        continue
                    if kind == "series-started-game" and not active:
                        opening = [(kind, event_id)]
                    elif opening and kind != "grid-invalidated-series":
                        if len(opening) < len(_OPENING) and kind == _OPENING[len(opening)]:
                            opening.append((kind, event_id))
                        elif len(opening) >= len(_OPENING) and kind in {"player-used-ability", "player-pickedUp-item"}:
                            opening.append((kind, event_id))
                        else:
                            opening.clear()
                    if kind in {"grid-started-feed", "grid-ended-feed"}:
                        continue
                    if event.get("includesFullState") is True:
                        valid = event["seriesState"].get("valid")
                    if kind == "game-started-round":
                        game_id = _text(event["actor"], "id")
                        round_id = _text(event["target"], "id")
                        game = event["actor"]["state"]
                        if active or not event["includesFullState"] or game["id"] != game_id:
                            raise ValueError("ambiguous round start")
                        if (game_id, round_id) in round_ids:
                            raise ValueError("duplicate round")
                        round_ids.add((game_id, round_id))
                        active = {"series_id": series_id, "session": 1, "game_id": game_id,
                                  "round_id": round_id}
                        rounds.append({**active, **source, "event_id": event_id,
                                       "map": (game.get("map") or {}).get("name"),
                                       "version": (game.get("titleVersion") or {}).get("name")})
                        players = _roster(game, active)
                        participants.extend(players.values())
                    elif kind == "game-ended-round":
                        if (not active or active["game_id"] != event["actor"]["id"]
                                or active["round_id"] != event["target"]["id"]):
                            raise ValueError("round end without matching start")
                        rounds[-1].update(end_event_id=event_id, ended_at=source["occurred_at"])
                        active = None
                    elif kind == "player-used-ability":
                        casts[event_id] = _cast(event, active, players, source)
                    weapons.extend(weapon_events(event, active, players, source))
    if types["grid-started-feed"] != 1 or types["grid-ended-feed"] != 1 or active or not rounds:
        raise ValueError("expected one complete session with closed rounds")
    if valid is not True:
        raise ValueError("last full state is not confirmed valid")
    return rounds, participants, casts, types, weapons, canceled


def _coordinates(row: dict) -> dict:
    position = (row.get("interpolated") or {}).get("position") or {}
    xyz = [position.get(axis) for axis in "xyz"]
    if row["quality"] != "ok" or not all(type(n) in (float, int) and math.isfinite(n) for n in xyz):
        return dict.fromkeys("xyz")
    return dict(zip("xyz", xyz))


def _join(path: Path, series_id: str, casts: dict, canceled: dict) -> Iterator[dict]:
    seen = set()
    with zstd.open(path, "rt", encoding="utf-8") as stream:
        for number, line in enumerate(stream, 1):
            with _at(path, number):
                row = json.loads(line)
                if row["series_id"] != series_id:
                    raise ValueError("supplement series mismatch")
                event_id = row["grid_event_id"]
                context = {field: _text(row, field) for field in ("game_id", "player_id", "occurred_at")}
                location = {"supplement_line": number, "quality": _text(row, "quality"), **_coordinates(row)}
                if row["in_grid"] is False and event_id is None:
                    status = "outside_grid"
                elif row["in_grid"] is True:
                    event_id = _text(row, "grid_event_id")
                    if event_id in seen:
                        raise ValueError("duplicate supplement event ID")
                    seen.add(event_id)
                    status = "unmatched"
                    if event_id in casts or event_id in canceled:
                        cast = canceled[event_id] if event_id in canceled else casts[event_id]
                        if any(cast[key] != value for key, value in context.items()):
                            raise ValueError("game, player or timestamp mismatch")
                        if row.get("ability") not in (None, cast["ability"]):
                            raise ValueError("ability mismatch")
                        cast.update(location)
                        status = "reverted" if event_id in canceled else "matched"
                else:
                    raise ValueError("in_grid and grid_event_id disagree")
                yield {**context, **location, "series_id": series_id, "event_id": event_id,
                       "ability": row.get("ability"), "status": status}


def read_series(root: Path, series_id: str) -> SeriesSample:
    feed, supplement = series_paths(series_id)
    rounds, participants, casts, types, weapons, canceled = _read_feed(root / feed, series_id)
    path = root / supplement
    has_supplement = path.is_file()
    rows = list(_join(path, series_id, casts, canceled)) if has_supplement else []
    digests = {}
    for name in ([feed, supplement] if has_supplement else [feed]):
        with (root / name).open("rb") as stream:
            digests[name] = hashlib.file_digest(stream, "sha256").hexdigest()
    player_columns = ["series_id", "session", "game_id", "round_id", "player_id", "team_id", "side", "agent_id"]
    return SeriesSample(
        rounds=pd.DataFrame(rounds),
        participants=pd.DataFrame(participants, columns=player_columns),
        weapons=pd.DataFrame(weapons),
        casts=pd.DataFrame(casts.values(), columns=[
            *player_columns, "event_id", "ability", "occurred_at", "envelope_id", "feed_line", "supplement_line",
            "quality", "x", "y", "z",
        ]),
        supplements=pd.DataFrame(rows, columns=[
            "series_id", "game_id", "player_id", "event_id", "ability", "occurred_at", "supplement_line",
            "quality", "x", "y", "z", "status",
        ]),
        event_types=types,
        has_supplement=has_supplement,
        source_sha256=digests,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("series_id")
    sample = read_series(data_dir(), parser.parse_args().series_id)
    print(json.dumps(sample.summary(), indent=2))
