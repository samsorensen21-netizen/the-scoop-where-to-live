# Memo: data_clean/county_factors.csv

## Source and pull date
Built by scripts/build_county_factors.py from data_clean/county_table.csv (3,222 counties, built from the Census 2025 gazetteer) and four raw files, all pulled in October and November 2026:
- Census 2025 county gazetteer, pulled 2026-10-22 (latitude and longitude).
- Zillow Observed Rent Index (county), snapshot 2026-10-26, pulled 2026-11-03 (rent, September 2026).
- USDA Economic Research Service unemployment file (BLS LAUS, data as of 2025-01-31), pulled 2026-11-03 (employed residents 2018 and 2023).
- FEMA disaster declarations, snapshot 2026-10-26, pulled 2026-11-03 (declarations 2015 to 2026).

## Rows and unit of observation
3,222 rows and 20 columns. One row is one county or county equivalent, identified by GEOID (text, five digits, leading zeros kept, unique). Control total POPESTIMATE2024 is 340,110,988 before and after every join.

## Period
Rent is September 2026. Job outlook compares employed residents in 2018 and 2023. Disaster count covers declarations from 2015 to 2026. Latitude and longitude are the 2025 gazetteer centers.

## Missing and duplicates
GEOID has no duplicates. Counties with a value: latitude and longitude 3,222; rent 1,358; employed 2018 and 2023 and job outlook 3,210; disaster count 3,203. A blank in rent means Zillow does not cover the county. A blank in job outlook means the USDA file has no usable employment figure for the county. A blank in disaster count means the county's code could not be matched to FEMA's codes (Connecticut and part of Alaska). A zero in disaster count means FEMA's file was searched and holds no non-COVID declaration for the county.

## Cleaning
No row was removed. Job_outlook_pct_2018_2023 is a new column: (employed 2023 minus employed 2018) divided by employed 2018, times 100; it is blank for 12 counties: the 9 Connecticut planning regions and Kalawao County HI have no match in the USDA file, and 2 others have missing employment figures. FEMA rows with incident type Biological (COVID) were dropped before counting. Filter steps: Zillow 1,366 to 1,366 rows (county level); USDA 3,286 to 3,233 rows (US and state rows dropped); FEMA 26,199 to 25,286 rows (statewide rows with county code 000 dropped), then to 18,049 rows (Biological dropped).

## Combining
Spine: county_table.csv, 3,222 rows. All four joins are left joins on GEOID, one-to-one, with text keys unique on both sides. Every join returned 3,222 rows.
- Gazetteer 2025: right side 3,222 rows, matched 3,222, unmatched 0 on each side.
- Zillow: right side 1,366 rows, matched 1,358. Unmatched spine rows 1,864: Zillow does not cover these counties (including all 78 Puerto Rico municipios and the 9 Connecticut planning regions). Unmatched Zillow rows 8: Connecticut counties under the old codes (09001 and so on).
- USDA: right side 3,233 rows after the county filter, matched 3,221 (of which 3,210 have a job outlook value). Unmatched spine row 1: Kalawao County HI, absent from the file. Unmatched USDA rows 12: 8 old Connecticut counties and 4 Alaska census areas that were split or renamed.
- FEMA: right side 2,949 rows after aggregation to one row per county (count of distinct disaster numbers), matched 2,923. Shannon County SD (46113) was recoded to Oglala Lakota County (46102), its code since 2015. Unmatched spine rows 299: 280 counties with no non-COVID declaration, set to 0; 19 in Connecticut and Alaska, left blank because the codes do not match. Unmatched FEMA rows 26: old Connecticut counties, Alaska census areas, American Samoa, Guam, Northern Mariana Islands, US Virgin Islands, and Bedford city VA (not in the 2025 county list).

## Caveats
- Rent covers 1,358 of 3,222 counties, so any ranking that includes rent leaves out the rest.
- Connecticut uses the 2022 planning regions in the spine, while Zillow, USDA and FEMA use the old eight counties, so Connecticut has no rent, job outlook or disaster count.
- Disaster count counts declarations, not damage, and a large county can have the same count as a small one.
- Rent is a typical rent for all rental units and is modeled by Zillow, not a listing price.
- Sources and vintages: Census gazetteer 2025, Zillow September 2026, USDA data as of 2025-01-31, FEMA snapshot 2026-10-26. The only crosswalk is 46113 to 46102.
