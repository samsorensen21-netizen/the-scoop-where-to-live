"""The math behind The Scoop: percentile scores, fit scores and ranks.

No Streamlit in this file, so the math can be tested on its own.
"""
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).parent / "data_clean" / "county_factors.csv"

EARTH_RADIUS_MILES = 3958.8

# One flavor per factor. "better" is "higher", "lower" or "closer" (closer = lower distance).
FLAVORS = [
    {"flavor": "Mint Chip", "color": "#6FCFB8", "icon": "🍃", "factor": "Low rent", "column": "Rent_2026_09",
     "better": "lower", "label": "Rent ($ per month)", "decimals": 0},
    {"flavor": "Strawberry", "color": "#E8618C", "icon": "🍓", "factor": "Job growth", "column": "Job_outlook_pct_2018_2023",
     "better": "higher", "label": "Job growth 2018 to 2023 (%)", "decimals": 1},
    {"flavor": "Chocolate", "color": "#7B4B3A", "icon": "🍫", "factor": "Close to family", "column": "distance_miles",
     "better": "closer", "label": "Distance to family (miles)", "decimals": 0},
    {"flavor": "Pistachio", "color": "#A8B545", "icon": "🥜", "factor": "High income", "column": "Median_Household_Income_2022",
     "better": "higher", "label": "Median household income 2022 ($)", "decimals": 0},
    {"flavor": "Vanilla", "color": "#F2D27A", "icon": "🍦", "factor": "Few disasters", "column": "Disaster_count_2015_2026",
     "better": "lower", "label": "Disaster declarations 2015 to 2026 (count)", "decimals": 0},
]


def load_counties() -> pd.DataFrame:
    """Read the county table. GEOID is text so codes like 05007 keep their leading zero."""
    df = pd.read_csv(DATA, dtype={"GEOID": str})
    df["Label"] = df["NAME"] + ", " + df["USPS"]
    return df


def distance_miles(lat1, lon1, lat2, lon2):
    """Straight-line (great-circle) distance in miles between points given in degrees."""
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dphi = p2 - p1
    dlmb = np.radians(lon2) - np.radians(lon1)
    a = np.sin(dphi / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dlmb / 2) ** 2
    return 2 * EARTH_RADIUS_MILES * np.arcsin(np.sqrt(a))


def percentile_score(values: pd.Series, better: str) -> pd.Series:
    """0 to 100 score where the best county scores 100.

    higher is better: the share of counties whose value is at or below this one.
    lower or closer is better: the share of counties whose value is at or above this one.
    """
    n = values.notna().sum()
    if better == "higher":
        return 100 * values.rank(method="max") / n
    return 100 * (n - values.rank(method="min") + 1) / n


def add_distance(counties: pd.DataFrame, family_geoid: str | None) -> pd.DataFrame:
    """Return a copy with distance_miles: straight-line miles from the family county."""
    df = counties.copy()
    if family_geoid is not None:
        fam = df[df["GEOID"] == family_geoid].iloc[0]
        df["distance_miles"] = distance_miles(
            float(fam["Latitude"]), float(fam["Longitude"]),
            df["Latitude"].astype(float), df["Longitude"].astype(float))
    return df


def flavor_scores(df: pd.DataFrame) -> pd.DataFrame:
    """0 to 100 percentile score on every flavor, among all counties that have a value for that flavor.

    Used for the comparison chart, where a county can be looked at on flavors the visitor gave 0 scoops.
    """
    out = df[["GEOID"]].copy()
    for f in FLAVORS:
        out[f["flavor"]] = percentile_score(df[f["column"]], f["better"])
    return out


def rank_counties(counties: pd.DataFrame, scoops: dict, family_geoid: str | None):
    """Rank counties for one visitor.

    scoops: flavor name -> number of scoops (0 to 10). A flavor with 0 scoops is not used.
    Only counties with a value in every used flavor are ranked.
    Returns (ranked table, number of counties left out, list of used flavor dicts).
    """
    df = add_distance(counties, family_geoid)
    used =[f for f in FLAVORS if scoops.get(f["flavor"], 0) > 0 and f["column"] in df.columns]
    if not used:
        return df.iloc[0:0], len(df), used

    has_all = df[[f["column"] for f in used]].notna().all(axis=1)
    ranked = df[has_all].copy()
    total = sum(scoops[f["flavor"]] for f in used)
    ranked["Fit score"] = 0.0
    for f in used:
        score = percentile_score(ranked[f["column"]], f["better"])
        ranked["Score: " + f["flavor"]] = score
        ranked["Fit score"] += scoops[f["flavor"]] * score / total
    ranked["Rank"] = ranked["Fit score"].rank(method="min", ascending=False).astype(int)
    ranked = ranked.sort_values(["Rank", "GEOID"]).reset_index(drop=True)
    return ranked, int((~has_all).sum()), used
