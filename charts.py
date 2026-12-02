"""Plotly charts for The Scoop. No Streamlit in this file."""
import plotly.graph_objects as go

TEXT = "#4A2C2A"
GRID = "#EBD3D8"


def _style(fig, height, title):
    fig.update_layout(
        title=dict(text=title, font=dict(size=18, color=TEXT)),
        height=height + 70, margin=dict(l=10, r=10, t=60, b=110),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=TEXT, size=13),
        legend=dict(orientation="h", yanchor="top", y=-0.22, xanchor="left", x=0, title_text=""),
    )
    return fig


def contributions_figure(rows, used, scoops, title):
    """Stacked bars: how many points each flavor adds to each county's fit score.

    rows: ranked table (one row per county) with 'Label' and a 'Score: <flavor>' column per used flavor.
    The bars of one county add up to its fit score.
    """
    total = sum(scoops[f["flavor"]] for f in used)
    labels = rows["Label"].tolist()
    fig = go.Figure()
    for f in used:
        points = (scoops[f["flavor"]] * rows["Score: " + f["flavor"]] / total).tolist()
        fig.add_bar(
            y=labels, x=points, orientation="h", name=f"{f['icon']} {f['flavor']} ({f['factor']})",
            marker=dict(color=f["color"], line=dict(color="#8A6A66", width=0.6)),
            hovertemplate="%{y}<br>" + f["flavor"] + ": %{x:.1f} points<extra></extra>")
    fig.update_layout(barmode="stack")
    fig.update_xaxes(title_text="Fit score (0 to 100), split by flavor", range=[0, 100], gridcolor=GRID)
    fig.update_yaxes(autorange="reversed", title_text="")
    return _style(fig, max(260, 34 * len(labels) + 140), title)


def flavor_scores_figure(label_a, scores_a, label_b, scores_b, flavors, title):
    """Grouped bars: each county's 0 to 100 score on every flavor (100 = best of all counties with data)."""
    names = [f"{f['icon']} {f['flavor']}<br>{f['factor']}" for f in flavors]
    fig = go.Figure()
    for label, scores, color in ((label_a, scores_a, "#E8618C"), (label_b, scores_b, "#7B4B3A")):
        vals = [None if v != v else round(v, 1) for v in scores]
        fig.add_bar(x=names, y=vals, name=label, marker_color=color,
                    text=[("no data" if v is None else f"{v:.0f}") for v in vals], textposition="outside",
                    hovertemplate="%{x}<br>" + label + ": %{y:.1f}<extra></extra>")
    fig.update_layout(barmode="group")
    fig.update_yaxes(title_text="Score (0 to 100, 100 = best county)", range=[0, 112], gridcolor=GRID)
    fig.update_xaxes(title_text="")
    return _style(fig, 420, title)
