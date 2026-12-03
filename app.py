"""The Scoop: an ice cream shop that picks the best county for a finance graduate."""
import pandas as pd
import streamlit as st

import charts
import scoring
import sundae
from scoring import FLAVORS


@st.cache_data
def load_counties() -> pd.DataFrame:
    return scoring.load_counties()


st.set_page_config(page_title="The Scoop: where should you live?", page_icon="🍦", layout="wide")
counties = load_counties()
STATES = sorted(counties["USPS"].unique())


def county_picker(title: str, key: str, default_state: str, default_county: str) -> str:
    """Two dropdowns (state, then county). Returns the county's 5-digit code as text."""
    c1, c2 = st.columns(2)
    state = c1.selectbox(f"{title}: state", STATES, index=STATES.index(default_state), key=f"{key}_state")
    in_state = counties[counties["USPS"] == state].sort_values("NAME")
    names = in_state["NAME"].tolist()
    start = names.index(default_county) if default_county in names and state == default_state else 0
    name = c2.selectbox(f"{title}: county", names, index=start, key=f"{key}_county_{state}")
    return in_state.loc[in_state["NAME"] == name, "GEOID"].iloc[0]


def fmt(value, decimals: int) -> str:
    return "no data" if pd.isna(value) else f"{value:,.{decimals}f}"

# Our own fonts: Fredoka (round and friendly) for headings, Nunito for text. Loaded from Google Fonts.
# If the fonts cannot load, the browser falls back to its normal sans-serif font and nothing breaks.
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Fredoka:wght@500;600;700&family=Nunito:wght@400;600;700&display=swap');
.stApp, .stApp p, .stApp label, .stApp li, .stApp td, .stApp th, .stApp [data-testid="stCaptionContainer"],
.stApp [data-testid="stMarkdownContainer"] {font-family: 'Nunito', sans-serif;}
.stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp [data-baseweb="tab"] p {
    font-family: 'Fredoka', 'Nunito', sans-serif; letter-spacing: 0.01em;}
.stApp h1 {font-size: 3.4rem; font-weight: 700; color: #E8618C;}
.stApp [data-baseweb="tab"] p {font-size: 1.05rem; font-weight: 600;}
</style>
""", unsafe_allow_html=True)

st.title("🍦 The Scoop")
st.subheader("Where should a finance graduate live? Build your sundae and we'll find your county.")

tab_build, tab_rank, tab_compare, tab_how = st.tabs(
    ["🍨 Build your sundae", "🏆 Top counties", "⚖️ Compare two counties", "📖 How this works"]
)

# ---------------------------------------------------------------- 1. the form
with tab_build:
    st.write("You have a scoop of every flavor to spread around. "
             "**The more scoops you give a flavor, the more it counts in your ranking.** "
             "Put 0 scoops on anything you don't care about.")

    # Sliders on the left; on the right, the sundae and a live ranking. Streamlit reruns the page on
    # every slider move, so the right side updates as the visitor changes the weights.
    form_col, live_col = st.columns([5, 4], gap="large")

    scoops = {}
    with form_col:
        for f in FLAVORS:
            scoops[f["flavor"]] = st.slider(
                f"{f['icon']} {f['flavor']}: {f['factor']} ({f['better']} is better)", 0, 10, 5,
                key=f"scoops_{f['flavor']}")
        st.markdown("#### 🍫 Where does your family live?")
        st.caption("Chocolate measures the straight-line distance from each county to your family's county.")
        family_geoid = county_picker("Family", "family", "AR", "Benton County")

    total = sum(scoops.values())
    with live_col:
        st.markdown("### 🍨 Your sundae")
        pic_col, table_col = st.columns([4, 5], gap="small", vertical_alignment="center")
        with pic_col:
            st.image(sundae.sundae_svg(scoops), width="stretch")
        with table_col:
            if total == 0:
                st.warning("Every flavor has 0 scoops. Give at least one flavor a scoop to get a ranking.")
            else:
                weights = pd.DataFrame({
                    "Flavor": [f"{f['icon']} {f['flavor']}" for f in FLAVORS],
                    "Scoops": [scoops[f["flavor"]] for f in FLAVORS],
                    "Weight (%)": [round(100 * scoops[f["flavor"]] / total, 1) for f in FLAVORS],
                })
                st.dataframe(weights, hide_index=True, width="stretch")
                st.caption(f"Weight = scoops divided by the total of {total} scoops, so weights add up to 100%. "
                           "A bigger scoop in the picture means a bigger weight.")

        if total > 0:
            st.markdown("### 🏆 Your top 10 right now")
            live, _, _ = scoring.rank_counties(counties, scoops, family_geoid)
            new_ranks = dict(zip(live["GEOID"], live["Rank"]))
            # Remember the ranking from before the last change, to show who moved.
            if st.session_state.get("cur_ranks") != new_ranks:
                st.session_state["prev_ranks"] = st.session_state.get("cur_ranks", {})
                st.session_state["cur_ranks"] = new_ranks
            prev = st.session_state.get("prev_ranks", {})

            def moved(geoid, rank):
                if not prev:
                    return "–"
                if geoid not in prev:
                    return "new"
                change = prev[geoid] - rank
                return f"▲ {change}" if change > 0 else f"▼ {-change}" if change < 0 else "–"

            top10 = live.head(10)
            st.dataframe(pd.DataFrame({
                "Rank": top10["Rank"],
                "County": top10["Label"],
                "Fit score": top10["Fit score"].round(1),
                "Moved": [moved(g, r) for g, r in zip(top10["GEOID"], top10["Rank"])],
            }), hide_index=True, width="stretch")
            st.caption(f"Out of {len(live):,} ranked counties. Move a slider and watch the list change. "
                       "'Moved' shows how far each county shifted since your last change. "
                       "The Top counties tab has the full table and charts.")

# ----------------------------------------------------- 2. the ranking table
with tab_rank:
    if total == 0:
        st.info("Give at least one flavor a scoop on the first tab to see your ranking.")
    else:
        ranked, left_out, used = scoring.rank_counties(counties, scoops, family_geoid)
        names_used = ", ".join(f"{f['icon']} {f['flavor']}" for f in used)
        st.write(f"Your sundae uses {names_used}.")
        st.write(f"**{len(ranked):,} counties are ranked.** "
                 f"{left_out:,} of the {len(counties):,} counties are left out because they have no value "
                 f"for at least one flavor you picked. Give a flavor 0 scoops to bring its counties back.")

        how_many = st.radio("How many counties to show", [10, 25, 50], horizontal=True)
        top = ranked.head(how_many)
        table = pd.DataFrame({"Rank": top["Rank"], "County": top["Label"], "Fit score (0 to 100)": top["Fit score"]})
        config = {"Fit score (0 to 100)": st.column_config.NumberColumn(format="%.1f")}
        for f in used:
            table[f["label"]] = top[f["column"]].round(f["decimals"])
            config[f["label"]] = st.column_config.NumberColumn(
                format="localized" if f["decimals"] == 0 else f"%.{f['decimals']}f")
        st.dataframe(table, hide_index=True, width="stretch", column_config=config)
        st.caption("Fit score: 100 means a county is the best on everything you care about, weighted by your scoops.")

        st.plotly_chart(
            charts.contributions_figure(top, used, scoops, f"What builds the fit score of your top {how_many} counties"),
            width="stretch")
        st.caption("Each bar is one county's fit score. The colored pieces show how many points each flavor "
                   "adds, so you can see why a county ranks where it does. Hover over a piece for the exact number.")

        st.markdown("#### Where does my county rank?")
        pick = st.selectbox("Pick a county", ranked.sort_values("Label")["Label"].tolist(),
                            index=None, placeholder="Start typing a county name")
        if pick:
            row = ranked[ranked["Label"] == pick].iloc[0]
            st.success(f"{pick} ranks **#{row['Rank']} of {len(ranked):,}** with a fit score of "
                       f"**{row['Fit score']:.1f}**.")

# --------------------------------------------------------- 3. the comparison
with tab_compare:
    st.write("Pick two counties and see every flavor side by side. The better county on each flavor gets a ✅.")
    col_a, col_b = st.columns(2)
    with col_a:
        geoid_a = county_picker("County A", "cmp_a", "AR", "Benton County")
    with col_b:
        geoid_b = county_picker("County B", "cmp_b", "AR", "Pulaski County")

    with_dist = scoring.add_distance(counties, family_geoid)
    a = with_dist[with_dist["GEOID"] == geoid_a].iloc[0]
    b = with_dist[with_dist["GEOID"] == geoid_b].iloc[0]
    rows, wins_a, wins_b = [], 0, 0
    for f in FLAVORS:
        va, vb = a[f["column"]], b[f["column"]]
        mark_a = mark_b = ""
        if pd.notna(va) and pd.notna(vb) and va != vb:
            a_better = va > vb if f["better"] == "higher" else va < vb
            mark_a, mark_b = ("✅", "") if a_better else ("", "✅")
            wins_a, wins_b = wins_a + a_better, wins_b + (not a_better)
        rows.append({"Flavor": f"{f['icon']} {f['flavor']}: {f['label']} ({f['better']} is better)",
                     a["Label"]: f"{fmt(va, f['decimals'])} {mark_a}".strip(),
                     b["Label"]: f"{fmt(vb, f['decimals'])} {mark_b}".strip()})

    if total > 0:
        ranked_c, _, used_c = scoring.rank_counties(counties, scoops, family_geoid)
        ranks = ranked_c.set_index("GEOID")
        def sundae_line(g):
            return (f"#{ranks.loc[g, 'Rank']} of {len(ranked_c):,}, fit {ranks.loc[g, 'Fit score']:.1f}"
                    if g in ranks.index else "not ranked (a blank value in a flavor you picked)")
        rows.append({"Flavor": "🏆 Rank on your sundae", a["Label"]: sundae_line(geoid_a), b["Label"]: sundae_line(geoid_b)})

    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")

    fs = scoring.flavor_scores(with_dist).set_index("GEOID")
    st.plotly_chart(
        charts.flavor_scores_figure(
            a["Label"], [fs.loc[geoid_a, f["flavor"]] for f in FLAVORS],
            b["Label"], [fs.loc[geoid_b, f["flavor"]] for f in FLAVORS],
            FLAVORS, "Who wins on each flavor?"),
        width="stretch")
    st.caption("Each score compares a county with every county that has data for that flavor: "
               "100 is the best county in the country, 50 is in the middle. A higher bar is always better.")

    if total > 0 and geoid_a in ranks.index and geoid_b in ranks.index:
        pair = ranked_c[ranked_c["GEOID"].isin([geoid_a, geoid_b])].copy()
        pair["order"] = pair["GEOID"].map({geoid_a: 0, geoid_b: 1})
        pair = pair.sort_values("order")
        st.plotly_chart(
            charts.contributions_figure(pair, used_c, scoops, "What builds each county's fit score"),
            width="stretch")
        st.caption("These bars use your scoops. Each colored piece is the points that flavor adds to the fit score.")
    elif total > 0:
        st.info("The fit score chart needs both counties to have a value for every flavor you gave scoops to.")

    if geoid_a == geoid_b:
        st.warning("You picked the same county twice. Pick two different counties to compare.")
    else:
        st.caption(f"{a['Label']} wins {wins_a} flavors and {b['Label']} wins {wins_b}. "
                   "Flavors where a county has no data are not counted. "
                   "Distance is measured from the family county you picked on the first tab.")

# ------------------------------------------------- 5. the methodology page
SOURCES = {
    "Mint Chip": ("Zillow Observed Rent Index (ZORI), county level",
                  "September 2026 (value dated 2026-09-30; file snapshot 2026-10-26, downloaded 2026-11-03)",
                  "The typical monthly rent, in dollars, as modeled by Zillow for the whole rental market of the county."),
    "Strawberry": ("U.S. Department of Agriculture, Economic Research Service, using Bureau of Labor Statistics "
                   "Local Area Unemployment Statistics",
                   "annual averages for 2018 and 2023 (file data as of 2025-01-31, downloaded 2026-11-03)",
                   "The change in the number of employed residents from 2018 to 2023, in percent: "
                   "(employed in 2023 minus employed in 2018) divided by employed in 2018, times 100."),
    "Chocolate": ("U.S. Census Bureau 2025 county Gazetteer (center point of each county)",
                  "2025 (downloaded 2026-10-22)",
                  "The straight-line (great-circle) distance in miles from the center of the family county "
                  "you pick to the center of each county."),
    "Pistachio": ("U.S. Census Bureau Small Area Income and Poverty Estimates (SAIPE), "
                  "as published in the USDA Economic Research Service file",
                  "2022 (file data as of 2025-01-31, downloaded 2026-11-03)",
                  "The estimated median household income of the county, in dollars."),
    "Vanilla": ("FEMA disaster declarations, county level",
                "declarations dated 2015 to 2026 (snapshot 2026-10-26, downloaded 2026-11-03)",
                "The number of different disasters declared for the county. Statewide declarations and "
                "COVID-19 (\"Biological\") declarations are not counted."),
}

with tab_how:
    st.header("How this works")
    st.write("The Scoop ranks every US county by how well it fits what **you** care about. "
             "Here is where the numbers come from, how your answers turn into a ranking, "
             "and what the ranking cannot tell you.")

    st.subheader("1. The data: one flavor per factor")
    st.write("Each flavor is one column in a table with one row per county "
             f"({len(counties):,} counties and county equivalents, from the Census 2025 Gazetteer). "
             "The last column shows how many counties have a value.")
    src = pd.DataFrame({
        "Flavor": [f"{f['icon']} {f['flavor']}: {f['factor']}" for f in FLAVORS],
        "What it measures": [SOURCES[f["flavor"]][2] for f in FLAVORS],
        "Better when": [f["better"] for f in FLAVORS],
        "Source": [SOURCES[f["flavor"]][0] for f in FLAVORS],
        "Date": [SOURCES[f["flavor"]][1] for f in FLAVORS],
        "Counties with a value": [
            f"{counties[f['column']].notna().sum():,}" if f["column"] in counties.columns else f"{len(counties):,}"
            for f in FLAVORS],
    })
    st.dataframe(src, hide_index=True, width="stretch")
    st.caption("Distance has a value for every county because every county has a center point.")
    st.write("The files were joined to the county table by the five-digit county code, kept as text so that "
             "codes like 05007 keep their leading zero.")

    st.subheader("2. Your answers become weights")
    st.write("You give each flavor 0 to 10 scoops. A flavor's **weight** is its scoops divided by the total scoops, "
             "shown as a percent, so the weights always add up to 100%. "
             "A flavor with 0 scoops has a weight of 0 and is left out completely.")

    st.subheader("3. Each county gets a score from 0 to 100 on each flavor")
    st.write("Rent is in dollars, job growth is in percent and distance is in miles, so they cannot be added "
             "together. Each flavor is first turned into a **percentile score**:")
    st.markdown(
        "- If **higher is better** (job growth, income): the score is the share of ranked counties whose value is "
        "at or below this county's value.\n"
        "- If **lower or closer is better** (rent, distance, disasters): the score is the share of ranked counties "
        "whose value is at or above this county's value.\n"
        "- The best county on a flavor scores 100, and the worst scores close to 0. "
        "A county with a score of 41 beats 41% of the ranked counties on that flavor, counting ties in its favor.\n"
        "- **The Compare tab works slightly differently.** There you can look at a flavor you gave 0 scoops, "
        "so each score is measured against every county that has a value for that flavor, not only the ranked ones. "
        "That is why a county's flavor score on the Compare tab can differ a little from the score behind its rank.")

    st.subheader("4. The fit score")
    st.write("A county's **fit score** is the weighted average of its flavor scores: "
             "multiply each score by the flavor's scoops, add them up, and divide by the total scoops "
             "of the flavors in use. Counties are ranked from the highest fit score down; "
             "counties with the same fit score share a rank.")
    st.latex(r"\text{fit score} = \frac{\sum (\text{scoops} \times \text{flavor score})}{\sum \text{scoops}}")

    if total > 0:
        ranked_h, _, used_h = scoring.rank_counties(counties, scoops, family_geoid)
        top1 = ranked_h.iloc[0]
        st.markdown(f"**Worked example with your sundae: {top1['Label']}, your #1 county**")
        work = pd.DataFrame({
            "Flavor": [f"{f['icon']} {f['flavor']}" for f in used_h],
            "Scoops": [scoops[f["flavor"]] for f in used_h],
            "Flavor score (0 to 100)": [round(top1["Score: " + f["flavor"]], 1) for f in used_h],
        })
        work["Scoops x score"] = (work["Scoops"] * work["Flavor score (0 to 100)"]).round(1)
        st.dataframe(work, hide_index=True, width="stretch")
        st.write(f"Total scoops = {work['Scoops'].sum()}. Sum of scoops x score = {work['Scoops x score'].sum():,.1f}. "
                 f"Fit score = {work['Scoops x score'].sum():,.1f} / {work['Scoops'].sum()} = "
                 f"**{top1['Fit score']:.1f}**. (Small differences come from rounding the scores to one decimal.)")
    else:
        st.info("Give a flavor a scoop on the first tab to see a worked example here.")

    st.subheader("5. Caveats: read these before you move")
    n_total = len(counties)
    n_rent = int(counties["Rent_2026_09"].notna().sum())
    st.markdown(
        f"- **Not every county is ranked.** A county needs a value for every flavor you gave scoops to. "
        f"Zillow publishes a rent for only {n_rent:,} of {n_total:,} counties (mostly places with larger rental "
        f"markets), so any ranking that uses Mint Chip leaves out the other {n_total - n_rent:,}. "
        f"The Top counties tab tells you how many were left out. Give Mint Chip 0 scoops to bring them back.\n"
        "- **Connecticut and parts of Alaska are mostly missing.** Connecticut's counties were replaced by "
        "planning regions in the 2025 county list, while the rent, employment and FEMA files still use the old "
        "counties, so they cannot be matched. A few Alaska areas that were split or renamed have the same problem. "
        "Their disaster counts are left blank, not zero.\n"
        "- **A blank is not a zero.** A zero disaster count means FEMA's file holds no declaration for the county. "
        "A blank means the file does not cover it.\n"
        "- **Scores are relative.** A score compares a county only with the other ranked counties, "
        "so the same county can score differently when you change the flavors in your sundae.\n"
        "- **Job growth is noisy in small counties** and covers 2018 to 2023, which includes the pandemic.\n"
        "- **Income is a county median for all households,** not a finance salary, and it is from 2022.\n"
        "- **Disaster counts are declarations, not damage.** A big county and a small county can have the same count.\n"
        "- **Distance is a straight line** between county centers, not a driving distance.\n"
        "- **Rent is a modeled typical rent** for all rental homes, not the price of a listing.\n"
        "- **This is a way to explore, not financial advice.** Many things that matter, such as crime, "
        "weather and the jobs you want, are not in the ranking.")

    st.subheader("6. Where the numbers can be checked")
    bc = counties[counties["GEOID"] == "05007"].iloc[0]
    st.write("The code and the data this site uses are in its "
             "[public GitHub repository](https://github.com/samsorensen21-netizen/the-scoop-where-to-live). "
             "One county to check against the sources: Benton County, Arkansas (code 05007) has a rent of "
             f"${float(bc['Rent_2026_09']):,.0f}, employment that grew from {float(bc['Employed_2018']):,.0f} to "
             f"{float(bc['Employed_2023']):,.0f} ({float(bc['Job_outlook_pct_2018_2023']):+.1f}%), and "
             f"{int(float(bc['Disaster_count_2015_2026']))} FEMA disaster declarations.")
