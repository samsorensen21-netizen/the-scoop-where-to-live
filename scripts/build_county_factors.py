"""Build data_clean/county_factors.csv from the county table and four raw files.

Spine: data_clean/county_table.csv (3,222 counties, one row per county).
Joins (all left joins onto the spine, key GEOID = 5-digit text):
  1. Census gazetteer 2025  -> latitude, longitude
  2. Zillow ZORI snapshot   -> rent, September 2026
  3. USDA ERS unemployment  -> employed 2018, employed 2023, job outlook %
  4. FEMA declarations      -> count of non-COVID disasters, 2015-2026
Control total after every join: sum of POPESTIMATE2024.
Run from anywhere:  python -I scripts/build_county_factors.py
"""
import hashlib
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data_raw"
OUT = ROOT / "data_clean" / "county_factors.csv"
CONTROL = "POPESTIMATE2024"

ZORI = RAW / "zillow_zori_county_snapshot2026-10-26_2026-11-03.csv"
USDA = RAW / "Unemployment2023_2026-11-03.xlsx"
FEMA = RAW / "fema_disaster_declarations_snapshot2026-10-26_2026-11-03.csv"
GAZ = RAW / "2025_Gaz_counties_national_2026-10-22.zip"
SPINE = ROOT / "data_clean" / "county_table.csv"


def examples(df, cols, n=3):
    return "; ".join(" ".join(str(v) for v in r) for r in df[cols].head(n).to_numpy())


def total(df):
    return pd.to_numeric(df[CONTROL], errors="coerce").sum()


def left_join(spine, right, name, new_cols, right_label_cols):
    """Left join on GEOID with the checks from CLAUDE.md. Stops if rows change."""
    print(f"\n=== JOIN: {name} ===")
    print(f"key left : GEOID, text, unique={spine.GEOID.is_unique}")
    print(f"key right: GEOID, text, unique={right.GEOID.is_unique}")
    if not right.GEOID.is_unique:
        sys.exit(f"STOP: {name} has several rows per key")
    expected = len(spine)
    print(f"expected rows out: {expected}")
    m = spine.merge(right[["GEOID"] + new_cols], on="GEOID", how="left",
                    indicator=True, validate="one_to_one")
    matched = int((m["_merge"] == "both").sum())
    unmatched_left = spine[~spine.GEOID.isin(right.GEOID)]
    unmatched_right = right[~right.GEOID.isin(spine.GEOID)]
    print(f"rows in: spine {len(spine)}, right {len(right)}; rows out {len(m)}; matched {matched}")
    print(f"unmatched spine rows: {len(unmatched_left)}  e.g. {examples(unmatched_left, ['GEOID', 'NAME', 'USPS'])}")
    print(f"unmatched right rows: {len(unmatched_right)}  e.g. {examples(unmatched_right, ['GEOID'] + right_label_cols)}")
    print("unmatched spine rows by state:", unmatched_left.USPS.value_counts().head(8).to_dict())
    print("unmatched right rows by state code:", unmatched_right.GEOID.str[:2].value_counts().head(8).to_dict())
    if len(m) != expected:
        sys.exit(f"STOP: {name} changed the row count to {len(m)}")
    m = m.drop(columns="_merge")
    print(f"after join: rows {len(m)}, columns {m.shape[1]}, control total {CONTROL} = {total(m):,.0f}")
    return m


def main():
    spine = pd.read_csv(SPINE, dtype=str)
    print(f"SPINE county_table.csv: rows {len(spine)}, columns {spine.shape[1]}, "
          f"GEOID unique {spine.GEOID.is_unique}, control total {CONTROL} = {total(spine):,.0f}")

    # ---- 1. Gazetteer ------------------------------------------------------
    with zipfile.ZipFile(GAZ) as z:
        gaz = pd.read_csv(z.open("2025_Gaz_counties_national.txt"), sep="|", dtype=str)
    gaz.columns = gaz.columns.str.strip()
    gaz["GEOID"] = gaz["GEOID"].str.strip().str.zfill(5)
    print(f"\nGazetteer: {len(gaz)} rows; spine keys identical to gazetteer keys: "
          f"{set(gaz.GEOID) == set(spine.GEOID)}")
    gaz["Latitude"] = pd.to_numeric(gaz["INTPTLAT"].str.strip()).round(6).map("{:.6f}".format)
    gaz["Longitude"] = pd.to_numeric(gaz["INTPTLONG"].str.strip()).round(6).map("{:.6f}".format)
    df = left_join(spine, gaz, "Gazetteer 2025 (one-to-one)", ["Latitude", "Longitude"], ["NAME"])

    # ---- 2. Zillow rent ----------------------------------------------------
    z = pd.read_csv(ZORI, dtype=str)
    print(f"\nZillow before filter: {len(z)} rows; region types {z.RegionType.value_counts().to_dict()}")
    z = z[z.RegionType == "county"].copy()
    print(f"Zillow after filter to county level: {len(z)} rows")
    z["GEOID"] = z.StateCodeFIPS.str.zfill(2) + z.MunicipalCodeFIPS.str.zfill(3)
    z["Rent_2026_09"] = pd.to_numeric(z["2026-09-30"], errors="coerce").round(2).map(
        lambda v: "" if pd.isna(v) else f"{v:.2f}")
    z.loc[z.Rent_2026_09 == "", "Rent_2026_09"] = np.nan
    print(f"Zillow rows with a Sept 2026 value: {z.Rent_2026_09.notna().sum()}")
    df = left_join(df, z, "Zillow rent, Sept 2026 (one-to-one)", ["Rent_2026_09"], ["RegionName", "State"])

    # ---- 3. USDA employment ------------------------------------------------
    u = pd.read_excel(USDA, sheet_name=0, header=4, dtype=str)
    print(f"\nUSDA before filter: {len(u)} rows")
    u["GEOID"] = u.FIPS_Code.str.zfill(5)
    is_county = (u.GEOID != "00000") & (u.GEOID.str[2:] != "000")
    u = u[is_county].copy()
    print(f"USDA after filter to county level (drops US and state rows): {len(u)} rows")
    e18 = pd.to_numeric(u.Employed_2018, errors="coerce")
    e23 = pd.to_numeric(u.Employed_2023, errors="coerce")
    u["Employed_2018"] = e18
    u["Employed_2023"] = e23
    pct = (e23 - e18) / e18.where(e18 > 0) * 100
    u["Job_outlook_pct_2018_2023"] = pct.round(4)
    u["Area_Name"] = u["Area_Name"].astype(str)
    u["State"] = u["State"].astype(str)
    print(f"USDA rows with job outlook computable: {u.Job_outlook_pct_2018_2023.notna().sum()}")
    df = left_join(df, u, "USDA employment 2018 and 2023 (one-to-one)",
                   ["Employed_2018", "Employed_2023", "Job_outlook_pct_2018_2023"], ["Area_Name", "State"])
    for c in ["Employed_2018", "Employed_2023"]:
        df[c] = df[c].map(lambda v: "" if pd.isna(v) else f"{v:.0f}").replace("", np.nan)
    df["Job_outlook_pct_2018_2023"] = df["Job_outlook_pct_2018_2023"].map(
        lambda v: "" if pd.isna(v) else f"{v:.4f}").replace("", np.nan)

    # ---- 4. FEMA -----------------------------------------------------------
    f = pd.read_csv(FEMA, dtype=str)
    print(f"\nFEMA before filter: {len(f)} rows")
    f["GEOID"] = f.fipsStateCode.str.zfill(2) + f.fipsCountyCode.str.zfill(3)
    f = f[f.fipsCountyCode.str.zfill(3) != "000"]
    print(f"FEMA after dropping statewide rows (county code 000): {len(f)} rows")
    f = f[f.incidentType != "Biological"]
    print(f"FEMA after dropping Biological (COVID) declarations: {len(f)} rows")
    # Crosswalk: Shannon County SD (46113) was renamed Oglala Lakota County (46102) in 2015.
    n_shannon = int((f.GEOID == "46113").sum())
    f["GEOID"] = f["GEOID"].replace({"46113": "46102"})
    print(f"FEMA crosswalk 46113 -> 46102 (Shannon renamed Oglala Lakota, 2015): {n_shannon} rows recoded")
    agg = (f.groupby("GEOID")["disasterNumber"].nunique().rename("Disaster_count_2015_2026").reset_index())
    print(f"FEMA aggregated to one row per county (count of distinct disaster numbers): {len(agg)} rows")
    # Zero means the file was searched and holds nothing; blank means the file does not cover the county.
    # The file is national, but only states that appear at county level are treated as covered.
    # Connecticut (2022 planning regions) and Alaska (census areas split or renamed) use county codes
    # that FEMA's older codes cannot be matched to, so an unmatched county there is blank, not zero.
    covered_states = set(agg.GEOID.str[:2]) - {"09", "02"}
    agg["GEOID"] = agg["GEOID"].astype(str)
    df = left_join(df, agg, "FEMA disasters (one-to-one after aggregation)", ["Disaster_count_2015_2026"], [])
    state_code = df.GEOID.str[:2]
    searched = state_code.isin(covered_states)
    n_zero = int((df.Disaster_count_2015_2026.isna() & searched).sum())
    n_blank = int((df.Disaster_count_2015_2026.isna() & ~searched).sum())
    print(f"FEMA: counties set to 0 (state present in file, county has none): {n_zero}; "
          f"left blank (state not in file at county level): {n_blank}")
    df.loc[df.Disaster_count_2015_2026.isna() & searched, "Disaster_count_2015_2026"] = 0
    df["Disaster_count_2015_2026"] = df["Disaster_count_2015_2026"].map(
        lambda v: "" if pd.isna(v) else f"{int(v)}").replace("", np.nan)

    # ---- write -------------------------------------------------------------
    df.to_csv(OUT, index=False, lineterminator="\n")
    sha = hashlib.sha256(OUT.read_bytes()).hexdigest()
    print(f"\nWROTE {OUT.name}: rows {len(df)}, columns {df.shape[1]}, control total {CONTROL} = {total(df):,.0f}")
    print(f"SHA-256 {sha}")
    print("Counties with a value per new column:")
    for c in ["Latitude", "Rent_2026_09", "Employed_2018", "Job_outlook_pct_2018_2023", "Disaster_count_2015_2026"]:
        print(f"  {c}: {df[c].notna().sum()}")
    b = df[df.GEOID == "05007"].iloc[0]
    print("Benton AR 05007:", {c: b[c] for c in ["NAME", "Latitude", "Longitude", "Rent_2026_09",
          "Employed_2018", "Employed_2023", "Job_outlook_pct_2018_2023", "Disaster_count_2015_2026"]})


if __name__ == "__main__":
    main()
