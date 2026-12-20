"""Fixed-grid caster positions, discovered before evaluating later series."""

import hashlib
import json
import math
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from numbers import Real

import pandas as pd


_ROUND = ["series_id", "session", "game_id", "round_id", "team_id", "player_id"]
_CONTEXT = ["team_id", "competition", "map", "side"]
_MIN_SERIES = 2
_MIN_ELIGIBLE = 10


@dataclass(frozen=True)
class Window:
    series_ids: tuple[str, ...]
    period: str
    hits: int
    eligible: int
    series: int
    eligible_series: int
    excluded: int
    events: int
    casts: int
    unlocated: int
    uncovered: int
    other_patch: int

    def summary(self) -> str:
        if not self.series_ids:
            return "unavailable (no series)"
        if not self.eligible:
            return f"{self.period}: unavailable (no eligible rounds, {self.excluded} excluded)"
        return (f"{self.period}: {self.hits}/{self.eligible}, {self.events} events, "
                f"{self.series}/{self.eligible_series} series, {self.excluded} excluded")


@dataclass
class Finding:
    id: str
    player_name: str
    agent: str
    ability: str
    x0: int
    y0: int
    cell_cm: int
    events: pd.DataFrame
    hits: int
    eligible: int
    series: int
    excluded: int
    status: str
    comparison: str
    earlier: Window
    later: Window
    min_rounds: int


@dataclass
class _WindowIndex:
    series_ids: tuple[str, ...]
    period: str
    # Keys extend (player, agent) with patch, then ability. Round IDs are row positions.
    participants: Counter = field(default_factory=Counter)
    comparable: Counter = field(default_factory=Counter)
    covered: dict[tuple, set[int]] = field(default_factory=lambda: defaultdict(set))
    casts: Counter = field(default_factory=Counter)
    unlocated: dict[tuple, Counter] = field(default_factory=lambda: defaultdict(Counter))
    hits: dict[tuple, Counter] = field(default_factory=lambda: defaultdict(Counter))

    def measure(self, group: tuple, cell: tuple, series: list) -> Window:
        player = group[:2]
        patch = group[:3]
        covered = self.covered[patch]
        hits = self.hits[group, cell]
        unlocated = self.unlocated[group]
        # A known hit resolves the round even if another cast has no position.
        eligible = covered - (unlocated.keys() - hits.keys()) if unlocated else covered
        return Window(
            series_ids=self.series_ids, period=self.period, hits=len(hits),
            eligible=len(eligible), series=len({series[i] for i in hits}),
            eligible_series=len({series[i] for i in eligible}),
            excluded=self.participants[player] - len(eligible), events=sum(hits.values()),
            casts=self.casts[group], unlocated=sum(unlocated.values()),
            uncovered=self.comparable[patch] - len(covered),
            other_patch=self.participants[player] - self.comparable[patch],
        )


def _split(rounds: pd.DataFrame) -> tuple[_WindowIndex, _WindowIndex]:
    starts = pd.to_datetime(rounds.started_at, utc=True, format="ISO8601", errors="coerce")
    if starts.isna().any() or starts.groupby(rounds.series_id).nunique().max() != 1:
        raise ValueError("expected one valid started_at per series")
    times = starts.groupby(rounds.series_id).first().sort_values(kind="stable")
    # Only cut between distinct instants; prefer a larger discovery half on ties.
    cuts = [i for i in range(1, len(times)) if times.iloc[i - 1] != times.iloc[i]]
    cut = min(cuts, key=lambda i: (abs(len(times) - 2 * i), -i), default=len(times))

    def window(part: pd.Series) -> _WindowIndex:
        dates = part.dt.strftime("%Y-%m-%d")
        period = "–".join(dates.iloc[[0, -1]].unique()) if len(part) else ""
        return _WindowIndex(tuple(part.index), period)

    return window(times.iloc[:cut]), window(times.iloc[cut:])


def _cell(x: float, y: float, size: int) -> tuple[int, int] | None:
    for value in (x, y):
        if not isinstance(value, Real) or isinstance(value, bool) or not math.isfinite(value):
            return None
    return math.floor(x / size) * size, math.floor(y / size) * size


def _index(rounds: pd.DataFrame, casts: pd.DataFrame, size: int,
           early: _WindowIndex, late: _WindowIndex) -> tuple[dict, bool]:
    for col in _CONTEXT:
        if pd.concat([rounds[col], casts[col]]).nunique(dropna=False) != 1:
            raise ValueError(f"expected a single {col}")
    keys = rounds[_ROUND]
    by_key = {key: i for i, key in enumerate(keys.itertuples(index=False, name=None))}
    if keys.isna().any().any() or len(by_key) != len(rounds):
        raise ValueError("missing or duplicate player-round key")
    if casts.event_id.isna().any() or casts.duplicated(["series_id", "session", "event_id"]).any():
        raise ValueError("missing or duplicate event ID")
    try:
        positions = [by_key[key] for key in casts[_ROUND].itertuples(index=False, name=None)]
    except KeyError:
        raise ValueError("cast without a matching player-round") from None
    obs = rounds.take(positions).reset_index(drop=True)
    for col in ("agent_id", "version", "covered", "started_at"):
        both_missing = obs[col].isna() & casts[col].isna()
        if not (obs[col].eq(casts[col]).fillna(False) | both_missing).all():
            raise ValueError(f"cast {col} disagrees with player-round")

    rosters = defaultdict(set)
    earlier = set(early.series_ids)
    windows = [early if sid in earlier else late for sid in rounds.series_id]
    # Match groupby's Python scalar keys for stable rule IDs, including nullable integers.
    versions = rounds.version.astype("string").fillna("")
    patches = list(zip(rounds.player_id.tolist(), rounds.agent_id.tolist(), versions))
    covered = rounds.covered.eq(True).fillna(False).tolist()
    for key, rid in by_key.items():
        rosters[key[:-1]].add(key[-1])
        window = windows[rid]
        patch = patches[rid]
        window.participants[patch[:2]] += 1
        window.comparable[patch] += 1
        if covered[rid]:
            window.covered[patch].add(rid)

    support = defaultdict(list)
    for i, (rid, ability, x, y) in enumerate(zip(positions, casts.ability.tolist(), casts.x, casts.y)):
        patch = patches[rid]
        if pd.isna(patch[1]) or pd.isna(ability):
            continue
        window = windows[rid]
        group = (*patch, ability)
        window.casts[group] += 1
        cell = _cell(x, y, size)
        if cell is None:
            window.unlocated[group][rid] += 1
        elif covered[rid]:
            window.hits[group, cell][rid] += 1
            support[group, cell].append(i)
    return support, len(set(map(frozenset, rosters.values()))) > 1


def _compare(early: Window, late: Window, min_rounds: int, warnings: list[str]) -> tuple[str, str]:
    text = f"Earlier {early.summary()}; later {late.summary()}"
    if late.eligible:
        delta = late.hits / late.eligible - early.hits / early.eligible
        text += f" ({delta * 100:+.1f} pp)"
    if early.other_patch or late.other_patch:
        warnings.append("other patches excluded")
    if early.uncovered or late.uncovered:
        warnings.append("coverage gaps")
    if early.unlocated or late.unlocated:
        warnings.append(f"{early.unlocated + late.unlocated} unlocated casts")
    if (early.series < _MIN_SERIES or late.eligible_series < _MIN_SERIES
            or min(early.eligible, late.eligible) < _MIN_ELIGIBLE):
        warnings.append("limited sample")
    if late.hits and (late.series < _MIN_SERIES or late.hits < min_rounds):
        warnings.append("limited later support")
    if warnings:
        return "Exploratory", text + "; " + ", ".join(warnings)
    status = "Repeated later" if late.hits else "Not observed later"
    return status, text + "; descriptive only"


def detect(rounds: pd.DataFrame, casts: pd.DataFrame, cell_cm: int = 500,
           min_rounds: int = 2) -> list[Finding]:
    """Rank recurring caster cells for one team, competition, map and side."""
    for param in (cell_cm, min_rounds):
        if not isinstance(param, int) or isinstance(param, bool) or param < 1:
            raise ValueError("cell_cm and min_rounds must be positive integers")
    if rounds.empty or casts.empty:
        return []

    early, late = _split(rounds)
    casts = casts.sort_values(
        ["started_at", "series_id", "session", "occurred_at", "event_id"], ignore_index=True
    )
    support, roster_changed = _index(rounds, casts, cell_cm, early, late)
    candidates = [key for key, hits in early.hits.items() if len(hits) >= min_rounds]
    if not candidates:
        return []

    warnings = []
    if roster_changed:
        warnings.append("visible roster changed")
    competition = rounds.competition.iloc[0]
    if pd.isna(competition) or str(competition).lower() in ("unknown", "unclassified", ""):
        warnings.append("competition unknown")

    # Gather once so each finding needs only a contiguous slice of the original columns.
    evidence = casts.take([i for key in candidates for i in support[key]])
    context = list(casts.iloc[0][_CONTEXT])
    series = rounds.series_id.tolist()
    results = []
    start = 0
    for group, cell in candidates:
        player_id, agent_id, patch, ability = group
        x0, y0 = cell
        before = early.measure(group, cell, series)
        after = late.measure(group, cell, series)
        limits = warnings.copy()
        if not patch or str(patch).lower() == "unknown":
            limits.append("patch unknown")
        status, comparison = _compare(before, after, min_rounds, limits)
        end = start + len(support[group, cell])
        events = evidence.iloc[start:end].reset_index(drop=True)
        start = end
        key = [*context, player_id, agent_id, patch, ability, x0, y0, cell_cm, min_rounds]
        digest = hashlib.sha256(json.dumps(key, default=str).encode()).hexdigest()[:16]
        results.append(Finding(
            id=f"grid-v1-{digest}", player_name=events.player_name.iat[0], agent=events.agent.iat[0],
            ability=ability, x0=x0, y0=y0, cell_cm=cell_cm, events=events,
            hits=before.hits + after.hits, eligible=before.eligible + after.eligible,
            series=before.series + after.series, excluded=before.excluded + after.excluded,
            status=status, comparison=comparison, earlier=before, later=after, min_rounds=min_rounds,
        ))
    return sorted(results, key=lambda f: (-f.series, -f.hits, f.id))