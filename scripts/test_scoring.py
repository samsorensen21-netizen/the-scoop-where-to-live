"""Check scoring.py against a slow, independent calculation written with plain loops.

Run:  .venv/bin/python -I scripts/test_scoring.py
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import scoring  # noqa: E402

counties = scoring.load_counties()
scoops = {"Mint Chip": 3, "Strawberry": 2, "Chocolate": 0, "Pistachio": 1, "Vanilla": 0}
ranked, left_out, used = scoring.rank_counties(counties, scoops, None)
print("flavors used:", [f["flavor"] for f in used])
print("counties ranked:", len(ranked), "left out:", left_out, "total:", len(counties))

# Independent calculation with loops
cols = {"Mint Chip": ("Rent_2026_09", "lower"), "Strawberry": ("Job_outlook_pct_2018_2023", "higher"),
        "Pistachio": ("Median_Household_Income_2022", "higher")}
rows = []
for _, r in counties.iterrows():
    vals = {k: r[c] for k, (c, _) in cols.items()}
    if all(not (isinstance(v, float) and math.isnan(v)) for v in vals.values()):
        rows.append((r["GEOID"], vals))
n = len(rows)
assert n == len(ranked), (n, len(ranked))


def score(geoid_vals, flavor):
    v = geoid_vals[flavor]
    better = cols[flavor][1]
    if better == "higher":
        return 100 * sum(1 for _, o in rows if o[flavor] <= v) / n
    return 100 * sum(1 for _, o in rows if o[flavor] >= v) / n


fit = {}
for g, vals in rows:
    fit[g] = (3 * score(vals, "Mint Chip") + 2 * score(vals, "Strawberry") + 1 * score(vals, "Pistachio")) / 6
worst = max(abs(fit[g] - ranked.loc[ranked.GEOID == g, "Fit score"].iloc[0]) for g in list(fit)[:300])
print("largest difference between the two calculations (300 counties):", worst)
assert worst < 1e-9

best = max(fit, key=fit.get)
assert ranked.iloc[0]["GEOID"] == best or math.isclose(fit[ranked.iloc[0]["GEOID"]], fit[best])
print("top county:", ranked.iloc[0]["Label"], round(ranked.iloc[0]["Fit score"], 2))

# Benton County worked example
b = ranked[ranked.GEOID == "05007"].iloc[0]
print("Benton AR: rank", b["Rank"], "of", len(ranked), "fit", round(b["Fit score"], 2),
      "| rent score", round(b["Score: Mint Chip"], 1), "job score", round(b["Score: Strawberry"], 1),
      "income score", round(b["Score: Pistachio"], 1))

# Distance check: Benton County AR to Pulaski County AR is about 140 miles straight line
r = scoring.rank_counties(counties, {"Chocolate": 5}, "05007")[0]
p = r[r.GEOID == "05119"].iloc[0]
print("Benton to Pulaski AR distance (miles):", round(p["distance_miles"], 1))
print("Benton to itself:", round(r[r.GEOID == "05007"].iloc[0]["distance_miles"], 3))
print("OK")
