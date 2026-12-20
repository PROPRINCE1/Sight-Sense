"""Player/agent summaries for a single weapon in a prefiltered cohort."""

import pandas as pd

from src.ingestion.weapons import WEAPONS

ROUND = ["series_id", "session", "game_id", "round_id"]
GROUP = ["team_id", "player_id", "agent"]
COLUMNS = ["team_id", "player_id", "player_name", "agent", "series_count", "observed_rounds",
           "holder_rounds", "team_holder_rounds", "holder_share", "damage_events", "damage_rounds",
           "kills", "kill_rounds", "opening_kills", "events", "located_events"]


def profile(events: pd.DataFrame) -> pd.DataFrame:
    """Count evidence, with share relative to observed team holder-rounds, not eligible rounds."""
    if events.empty:
        return pd.DataFrame(columns=COLUMNS)
    if events.weapon.nunique() != 1 or not events.weapon.isin(WEAPONS).all():
        raise ValueError("filter to one supported weapon")
    if not events.action.isin(["holder", "damage", "kill", "opening_kill"]).all():
        raise ValueError("unknown weapon action")
    if events[ROUND + ["team_id", "player_id", "event_id"]].isna().any().any():
        raise ValueError("missing weapon evidence key")
    if events.duplicated(["series_id", "session", "event_id", "player_id"]).any():
        raise ValueError("duplicate weapon evidence")

    rounds = events.groupby(ROUND).ngroup()
    damage = events.action.eq("damage")
    kill = events.action.isin(["kill", "opening_kill"])
    observations = events.assign(
        observed=rounds, held=rounds.where(events.action.eq("holder")),
        damage=damage, damaged=rounds.where(damage), kill=kill, killed=rounds.where(kill),
        opening=events.action.eq("opening_kill"), located=events.x.notna() & events.y.notna(),
    )
    result = observations.groupby(GROUP, dropna=False, observed=True, as_index=False).agg(
        player_name=("player_name", "first"), series_count=("series_id", "nunique"),
        observed_rounds=("observed", "nunique"), holder_rounds=("held", "nunique"),
        damage_events=("damage", "sum"), damage_rounds=("damaged", "nunique"),
        kills=("kill", "sum"), kill_rounds=("killed", "nunique"), opening_kills=("opening", "sum"),
        events=("event_id", "size"), located_events=("located", "sum"),
    )
    totals = result.groupby("team_id").holder_rounds.transform("sum")
    result["team_holder_rounds"] = totals
    result["holder_share"] = result.holder_rounds / totals.where(totals > 0)
    return result[COLUMNS]