# The Scoop: where should a finance graduate live?

An ice cream themed website that ranks US counties by how well they fit what a visitor cares about,
and compares two counties side by side. Built for FINN 43203, Financial Data Analytics I,
Sam M. Walton College of Business, University of Arkansas.

The visitor gives five flavors (factors) 0 to 10 scoops each. The scoops become weights, each county gets a
0 to 100 percentile score on each flavor, and the fit score is the weighted average of those scores.
The "How this works" tab on the site explains the data, sources, dates, math and caveats.

## Files
- `app.py`: the Streamlit website (form, ranking, comparison, charts, methodology page)
- `scoring.py`: percentile scores, fit score, ranking, distance
- `charts.py`: the Plotly charts
- `data_clean/county_factors.csv`: one row per county (3,222), the only data the website reads
- `scripts/build_county_factors.py`: rebuilds that file from the raw downloads (the raw files are not in this repository)
- `scripts/test_scoring.py`: checks the scoring math against a slow independent calculation
- `output/memo_county_factors.md`: data memo with every join, its key, row counts and unmatched rows

## Run it on your computer
```
pip install -r requirements.txt
streamlit run app.py
```

## Sources
Zillow Observed Rent Index (Sept 2026); USDA Economic Research Service employment 2018 and 2023
(BLS LAUS) and median household income 2022 (Census SAIPE); Census 2025 county Gazetteer;
FEMA disaster declarations 2015 to 2026. Dates and caveats are on the "How this works" tab.
