import ssl
import urllib.request
from pathlib import Path

import certifi
import pandas as pd

URL = "https://raw.githubusercontent.com/vaastav/Fantasy-Premier-League/master/data/{season}/gws/merged_gw.csv"
DEFAULT_SEASONS = [2023, 2024, 2025, 2026]
DATA_DIR = Path(__file__).resolve().parent / "soccerdata"


def season_name(year):
    return f"{year}-{str(year + 1)[-2:]}"


def download_season(year, refresh=False):
    path = DATA_DIR / f"fpl_{season_name(year)}.csv"
    if path.exists() and not refresh:
        return path
    # Some Python installs (e.g. python.org on macOS) ship without CA certificates.
    context = ssl.create_default_context(cafile=certifi.where())
    with urllib.request.urlopen(URL.format(season=season_name(year)), context=context) as r:
        path.write_bytes(r.read())
    return path


def get_matches(seasons, refresh=False):
    DATA_DIR.mkdir(exist_ok=True)
    frames = []
    for year in seasons:
        df = pd.read_csv(download_season(year, refresh))
        # The archive occasionally repeats a player's row for the same match.
        df = df.drop_duplicates(subset=["element", "fixture"])
        frames.append(df.assign(season=season_name(year)))
    return pd.concat(frames, ignore_index=True)


def player_xg_table(matches, min_minutes=900, by_season=False):
    keys = ["player"] + (["season"] if by_season else [])
    table = (
        matches.rename(columns={"name": "player"})
        .groupby(keys)
        .agg(
            team=("team", lambda t: ", ".join(t.unique())),
            position=("position", "last"),
            minutes=("minutes", "sum"),
            goals=("goals_scored", "sum"),
            xg=("expected_goals", "sum"),
        )
        .reset_index()
    )
    table["goals_minus_xg"] = table["goals"] - table["xg"]
    table["goals_per90"] = 90 * table["goals"] / table["minutes"]
    table["xg_per90"] = 90 * table["xg"] / table["minutes"]
    table = table[table["minutes"] >= min_minutes]
    return table.sort_values("goals_minus_xg", ascending=False).round(2)
