import html

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from data import (
    DEFAULT_SEASONS,
    get_matches,
    player_xg_table,
    season_name,
)

OVER = "#257de0"
UNDER = "#ec4647"
NEUTRAL = "#9c9c9c"
GOALS = "#257de0"
XG = "#f47230"
TEXT = "#191919"
MUTED = "#666666"
GRID = "rgba(25,25,25,0.07)"
FONT = "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif"

st.set_page_config(page_title="xG Outperformers · Premier League", layout="wide",
                   initial_sidebar_state="expanded")

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, .stApp, .stMarkdown p, button, input, textarea { font-family: Inter, sans-serif; }
.block-container { padding-top: 2.2rem; padding-bottom: 3rem; max-width: 1400px; }
h1, h2, h3 { letter-spacing: -0.02em; }

.hero-eyebrow { font-size: .78rem; font-weight: 600; letter-spacing: .12em;
                text-transform: uppercase; color: #257de0; margin-bottom: .25rem; }
.hero-title { font-size: 2.4rem; font-weight: 800; line-height: 1.1;
              color: #191919; margin: 0 0 .5rem 0; letter-spacing: -0.03em; }
.hero-sub { font-size: 1rem; color: #666; max-width: 760px; margin-bottom: 1.4rem; }

.kpi-row { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr));
           gap: 14px; margin-bottom: 1.2rem; }
.kpi { background: #fff; border: 1px solid rgba(25,25,25,.08); border-radius: 14px;
       padding: 16px 18px 14px 20px; position: relative; overflow: hidden;
       box-shadow: 0 1px 2px rgba(25,25,25,.04); }
.kpi::before { content: ""; position: absolute; left: 0; top: 0; bottom: 0;
               width: 4px; background: var(--accent, #d4d4d4); }
.kpi-label { font-size: .78rem; font-weight: 600; color: #666;
             text-transform: uppercase; letter-spacing: .06em; }
.kpi-value { font-size: 1.9rem; font-weight: 700; color: #191919;
             line-height: 1.2; margin-top: 4px; font-variant-numeric: tabular-nums; }
.kpi-sub { font-size: .85rem; color: #666; margin-top: 2px; line-height: 1.35;
           min-height: 2.3em; }
.kpi-sub b { color: #191919; font-weight: 600; }
@media (max-width: 900px) { .kpi-row { grid-template-columns: repeat(2, 1fr); } }

.card-title { font-size: 1.05rem; font-weight: 700; color: #191919; margin: 0; }
.card-sub { font-size: .85rem; color: #666; margin: 2px 0 6px 0; }

.stTabs [data-baseweb="tab-list"] { gap: 6px; border-bottom: 1px solid rgba(25,25,25,.08); }
.stTabs [data-baseweb="tab"] { height: 42px; padding: 0 16px; font-weight: 600; }
[data-testid="stVerticalBlockBorderWrapper"] { border-radius: 14px; background: #fff; }
section[data-testid="stSidebar"] { border-right: 1px solid rgba(25,25,25,.06); }
.sb-brand { font-weight: 800; font-size: 1.15rem; color: #191919; letter-spacing: -0.02em; }
.sb-note { font-size: .8rem; color: #666; }
</style>
""",
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner="Loading Premier League data...")
def load_matches(seasons, refresh=False):
    return get_matches(list(seasons), refresh)


def style(fig, height, **layout):
    fig.update_layout(
        height=height, font=dict(family=FONT, size=12, color=TEXT),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=8, r=8, t=8, b=8),
        hoverlabel=dict(bgcolor="white", bordercolor="rgba(25,25,25,.15)",
                        font=dict(family=FONT, color=TEXT, size=12)),
        legend=dict(orientation="h", yanchor="bottom", y=1.0, x=0,
                    font=dict(color=MUTED)),
        **layout,
    )
    fig.update_xaxes(gridcolor=GRID, zeroline=False, linecolor="rgba(0,0,0,0)",
                     tickfont=dict(color=MUTED), title_font=dict(color=MUTED))
    fig.update_yaxes(gridcolor=GRID, zeroline=False, linecolor="rgba(0,0,0,0)",
                     tickfont=dict(color=MUTED), title_font=dict(color=MUTED))
    return fig


def signed(v, digits=1):
    return f"{v:+.{digits}f}".replace("-", "\u2212")


def place_labels(points, x_range, y_range, width=900, height=440):
    (x0, x1), (y0, y1) = x_range, y_range
    to_px = lambda x, y: ((x - x0) / (x1 - x0) * width, (y1 - y) / (y1 - y0) * height)
    anchors = [to_px(x, y) for x, y, _ in points]
    candidates = [(0, -34), (70, -30), (-70, -30), (95, 0), (-95, 0), (0, 34),
                  (70, 30), (-70, 30), (0, -62), (90, -58), (-90, -58), (0, 62),
                  (120, -40), (-120, -40), (120, 40), (-120, 40)]
    placed, out = [], []
    for (px, py), (_, _, text) in zip(anchors, points):
        w, h = 6.6 * len(text) + 10, 20
        best = candidates[0]
        for ax, ay in candidates:
            cx, cy = px + ax, py + ay
            box = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
            inside = 0 <= box[0] and box[2] <= width and 0 <= box[1] and box[3] <= height
            clash = any(not (box[2] < b[0] or b[2] < box[0] or box[3] < b[1] or b[3] < box[1])
                        for b in placed)
            dot = any(box[0] - 6 < ox < box[2] + 6 and box[1] - 6 < oy < box[3] + 6
                      for ox, oy in anchors)
            if inside and not clash and not dot:
                best = (ax, ay)
                break
        cx, cy = px + best[0], py + best[1]
        placed.append((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2))
        out.append(best)
    return out


def card_header(title, sub=None):
    st.markdown(f'<p class="card-title">{title}</p>'
                + (f'<p class="card-sub">{sub}</p>' if sub else ""),
                unsafe_allow_html=True)


def kpi(label, value, sub, accent=None):
    style_attr = f' style="--accent:{accent}"' if accent else ""
    return (f'<div class="kpi"{style_attr}><div class="kpi-label">{label}</div>'
            f'<div class="kpi-value">{value}</div><div class="kpi-sub">{sub}</div></div>')


def diff_color(d):
    if d >= 0.5:
        return OVER
    if d <= -0.5:
        return UNDER
    return NEUTRAL


def ranking_chart(df, color, height):
    df = df.iloc[::-1]
    fig = go.Figure(go.Bar(
        x=df["goals_minus_xg"].abs(), y=df["label"], orientation="h",
        marker=dict(color=color, cornerradius=4, line=dict(width=0)),
        text=[f"<b>{signed(d)}</b>   {g} / {x:.1f}" for d, g, x in
              zip(df["goals_minus_xg"], df["goals"], df["xg"])],
        textposition="outside", cliponaxis=False, textfont=dict(color=MUTED, size=11),
        customdata=df[["team", "minutes", "goals", "xg"]].to_numpy(),
        hovertemplate="<b>%{y}</b><br>%{customdata[0]}<br>"
                      "%{customdata[2]} goals from %{customdata[3]:.1f} xG<br>"
                      "Minutes: %{customdata[1]:,}<extra></extra>",
    ))
    style(fig, height, bargap=0.3)
    fig.update_xaxes(range=[0, df["goals_minus_xg"].abs().max() * 2.1],
                     showticklabels=False, showgrid=False)
    fig.update_yaxes(showgrid=False, tickfont=dict(color=TEXT, size=12))
    return fig


with st.sidebar:
    st.markdown('<div class="sb-brand">⚽ xG Outperformers</div>'
                '<div class="sb-note">Premier League finishing, measured against Opta xG.</div>',
                unsafe_allow_html=True)
    st.divider()
    seasons = st.multiselect("Seasons", DEFAULT_SEASONS, default=DEFAULT_SEASONS,
                             format_func=season_name)
    if not seasons:
        st.warning("Pick at least one season.")
        st.stop()
    seasons = tuple(sorted(seasons))
    positions = st.pills("Positions", ["FWD", "MID", "DEF", "GK"],
                         selection_mode="multi", default=["FWD", "MID", "DEF"])
    min_minutes = st.slider("Minimum minutes played", 0, 9000, 900, step=90)
    by_season = st.toggle("Split players by season",
                          help="One row per player per season instead of combined totals")

matches = load_matches(seasons)

with st.sidebar:
    teams = st.multiselect("Teams", sorted(matches["team"].unique()),
                           placeholder="All teams",
                           help="Only count matches played for these teams")
    top_n = st.slider("Players in each ranking", 5, 20, 10)
    st.divider()
    if st.button("Download latest gameweeks", width="stretch",
                 help="Re-download the season files to pick up new matches"):
        load_matches.clear()
        load_matches(seasons, refresh=True)
        st.rerun()
    with st.expander("About the data"):
        st.markdown(
            "Official **Fantasy Premier League** match data (Opta xG), archived at "
            "[vaastav/Fantasy-Premier-League](https://github.com/vaastav/Fantasy-Premier-League). "
            "xG includes penalties. A positive *goals − xG* means a player scored more "
            "than the quality of their chances suggests."
        )

if teams:
    matches = matches[matches["team"].isin(teams)]
table = player_xg_table(matches, min_minutes, by_season)
table = table[table["position"].isin(positions or [])]
table = table.assign(label=table["player"] + (" · " + table["season"] if by_season else ""))

span = season_name(seasons[0]) + (f" to {season_name(seasons[-1])}" if len(seasons) > 1 else "")
st.markdown(
    f'<div class="hero-eyebrow">Premier League · {span}</div>'
    '<div class="hero-title">Who scores more than their chances suggest?</div>'
    '<div class="hero-sub">Goals compared with expected goals (xG). Players above zero '
    'finished better than the average player would from the same chances.</div>',
    unsafe_allow_html=True,
)

if table.empty:
    st.info("No players match these filters. Lower the minimum minutes or widen the filters.")
    st.stop()

best, worst = table.iloc[0], table.iloc[-1]
e = html.escape
st.markdown(
    '<div class="kpi-row">'
    + kpi("Players", f"{len(table):,}",
          f"with at least <b>{min_minutes:,}</b> minutes")
    + kpi("Goals vs xG", signed(table['goals_minus_xg'].sum()),
          f"<b>{table['goals'].sum():,}</b> goals from <b>{table['xg'].sum():,.1f}</b> xG")
    + kpi("Top over-performer", signed(best['goals_minus_xg']),
          f"<b>{e(best['label'])}</b> · {best['goals']} goals / {best['xg']:.1f} xG", OVER)
    + kpi("Top under-performer", signed(worst['goals_minus_xg']),
          f"<b>{e(worst['label'])}</b> · {worst['goals']} goals / {worst['xg']:.1f} xG", UNDER)
    + "</div>",
    unsafe_allow_html=True,
)

tab_overview, tab_player, tab_table = st.tabs(["Overview", "Player explorer", "Full table"])

with tab_overview:
    with st.container(border=True):
        head, pick = st.columns([3, 2], vertical_alignment="bottom")
        with head:
            card_header("Finishing above or below expectation",
                        "Each dot is a player. Higher = more goals than xG. "
                        "Further right = more chances. Bigger dots = more minutes.")
        with pick:
            highlight = st.multiselect("Highlight", table["label"].tolist(),
                                       placeholder="Find players…",
                                       label_visibility="collapsed")

        dim = bool(highlight)
        base_opacity = [0.9 if (not dim or l in highlight) else 0.18 for l in table["label"]]
        fig = go.Figure()
        fig.add_hrect(y0=0, y1=1e3, fillcolor=OVER, opacity=0.035, line_width=0)
        fig.add_hrect(y0=-1e3, y1=0, fillcolor=UNDER, opacity=0.035, line_width=0)
        fig.add_hline(y=0, line=dict(color=NEUTRAL, dash="dash", width=1.25))
        fig.add_trace(go.Scatter(
            x=table["xg"], y=table["goals_minus_xg"], mode="markers", showlegend=False,
            customdata=table[["label", "team", "position", "goals", "minutes"]].to_numpy(),
            hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]} · %{customdata[2]}"
                          "<br>%{customdata[3]} goals from %{x:.1f} xG"
                          "<br>Goals − xG: <b>%{y:+.1f}</b>"
                          "<br>Minutes: %{customdata[4]:,}<extra></extra>",
            marker=dict(color=table["goals_minus_xg"].map(diff_color),
                        size=5 + 15 * (table["minutes"] / table["minutes"].max()),
                        opacity=base_opacity, line=dict(color="white", width=1)),
        ))

        to_label = (table[table["label"].isin(highlight)] if dim else pd.concat([
            table.head(5), table.tail(3), table.nlargest(3, "xg")]).drop_duplicates("label"))
        pad = table["goals_minus_xg"].abs().max() * 1.25
        x_range = [-1, table["xg"].max() * 1.08]
        offsets = place_labels(
            list(zip(to_label["xg"], to_label["goals_minus_xg"], to_label["label"])),
            x_range, [-pad, pad])
        for (_, r), (ax, ay) in zip(to_label.iterrows(), offsets):
            fig.add_annotation(
                x=r["xg"], y=r["goals_minus_xg"], text=e(r["label"]),
                showarrow=True, arrowhead=0, arrowwidth=1, arrowcolor="#b0b0b0",
                ax=ax, ay=ay,
                font=dict(size=11, color=TEXT), bgcolor="rgba(255,255,255,.9)",
                bordercolor="rgba(25,25,25,.12)", borderwidth=1, borderpad=3,
            )
        for name, c in [("Scored above xG", OVER), ("Within 0.5 of xG", NEUTRAL),
                        ("Scored below xG", UNDER)]:
            fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", name=name,
                                     marker=dict(color=c, size=9)))
        style(fig, 540)
        fig.update_xaxes(title="Expected goals (xG)", range=x_range)
        fig.update_yaxes(title="Goals − xG", range=[-pad, pad])
        st.plotly_chart(fig, width="stretch")

    height = 70 + 30 * top_n
    left, right = st.columns(2, gap="medium")
    with left, st.container(border=True):
        card_header(f"Top {top_n} over-performers", "Goals − xG, then goals / xG")
        st.plotly_chart(ranking_chart(table.head(top_n), OVER, height), width="stretch")
    with right, st.container(border=True):
        card_header(f"Top {top_n} under-performers", "Goals − xG, then goals / xG")
        st.plotly_chart(ranking_chart(table.tail(top_n).iloc[::-1], UNDER, height),
                        width="stretch")

with tab_player:
    players = table.drop_duplicates("player")["player"].tolist()
    player = st.selectbox("Player", players)
    p = matches[matches["name"] == player].sort_values("kickoff_time")
    p = p.assign(match=range(1, len(p) + 1),
                 cum_goals=p["goals_scored"].cumsum(),
                 cum_xg=p["expected_goals"].cumsum())
    goals, xg, mins = int(p["goals_scored"].sum()), p["expected_goals"].sum(), int(p["minutes"].sum())
    diff = goals - xg
    st.markdown(
        '<div class="kpi-row">'
        + kpi("Goals", f"{goals}", f"<b>{90 * goals / max(mins, 1):.2f}</b> per 90")
        + kpi("Expected goals", f"{xg:.1f}", f"<b>{90 * xg / max(mins, 1):.2f}</b> per 90")
        + kpi("Goals − xG", signed(diff),
              "finishing <b>above</b> expectation" if diff >= 0
              else "finishing <b>below</b> expectation", diff_color(diff))
        + kpi("Minutes", f"{mins:,}", e(", ".join(p["team"].unique())))
        + "</div>",
        unsafe_allow_html=True,
    )

    c1, c2 = st.columns([3, 2], gap="medium")
    with c1, st.container(border=True):
        card_header("Running total: goals vs xG",
                    "When the blue line pulls above the orange one, the player is "
                    "scoring more than their chances suggest.")
        line = go.Figure()
        line.add_trace(go.Scatter(x=p["match"], y=p["cum_xg"], mode="lines", name="xG",
                                  line=dict(color=XG, width=2), hovertemplate="%{y:.1f}"))
        line.add_trace(go.Scatter(x=p["match"], y=p["cum_goals"], mode="lines", name="Goals",
                                  line=dict(color=GOALS, width=2, shape="hv"),
                                  fill="tonexty", fillcolor="rgba(37,125,224,.08)",
                                  hovertemplate="%{y:.0f}"))
        for i, (s, grp) in enumerate(p.groupby("season", sort=True)):
            x0, x1 = grp["match"].min() - 0.5, grp["match"].max() + 0.5
            if i % 2 == 0:
                line.add_vrect(x0=x0, x1=x1, fillcolor="rgba(25,25,25,.035)", line_width=0)
            line.add_annotation(x=(x0 + x1) / 2, y=1, yref="paper", yanchor="bottom",
                                text=s, showarrow=False, font=dict(size=11, color=MUTED))
        style(line, 380, hovermode="x unified")
        line.update_layout(margin=dict(l=8, r=8, t=28, b=8),
                           legend=dict(y=1.1, traceorder="reversed"))
        line.update_xaxes(title="Team fixtures, in order (including games not played)")
        line.update_yaxes(title="Running total")
        st.plotly_chart(line, width="stretch")

    with c2, st.container(border=True):
        card_header("By season", "Goals and xG in each season")
        per = (p.groupby("season")
               .agg(goals=("goals_scored", "sum"), xg=("expected_goals", "sum"))
               .reset_index())
        bars = go.Figure()
        bars.add_trace(go.Bar(x=per["season"], y=per["goals"], name="Goals",
                              marker=dict(color=GOALS, cornerradius=4),
                              hovertemplate="%{y} goals<extra></extra>"))
        bars.add_trace(go.Bar(x=per["season"], y=per["xg"], name="xG",
                              marker=dict(color=XG, cornerradius=4),
                              hovertemplate="%{y:.1f} xG<extra></extra>"))
        for _, r in per.iterrows():
            d = r["goals"] - r["xg"]
            bars.add_annotation(x=r["season"], y=max(r["goals"], r["xg"]),
                                text=f"<b>{signed(d)}</b>", showarrow=False, yshift=12,
                                font=dict(size=11, color=TEXT))
        style(bars, 380, barmode="group", bargap=0.35, bargroupgap=0.08)
        bars.update_layout(margin=dict(l=8, r=8, t=28, b=8), legend=dict(y=1.1))
        bars.update_yaxes(range=[0, per[["goals", "xg"]].to_numpy().max() * 1.25])
        st.plotly_chart(bars, width="stretch")

with tab_table:
    shown = table.drop(columns="label")
    lo, hi = float(shown["goals_minus_xg"].min()), float(shown["goals_minus_xg"].max())
    st.dataframe(
        shown, width="stretch", hide_index=True, height=620,
        column_config={
            "player": st.column_config.TextColumn("Player", width="medium"),
            "season": st.column_config.TextColumn("Season"),
            "team": st.column_config.TextColumn("Team(s)", width="medium"),
            "position": st.column_config.TextColumn("Pos"),
            "minutes": st.column_config.NumberColumn("Minutes", format="%d"),
            "goals": st.column_config.NumberColumn("Goals"),
            "xg": st.column_config.NumberColumn("xG", format="%.1f"),
            "goals_minus_xg": st.column_config.ProgressColumn(
                "Goals − xG", format="%+.1f", min_value=lo, max_value=hi),
            "goals_per90": st.column_config.NumberColumn("Goals / 90", format="%.2f"),
            "xg_per90": st.column_config.NumberColumn("xG / 90", format="%.2f"),
        },
    )
    st.download_button("Download as CSV", shown.to_csv(index=False),
                       file_name="player_xg_table.csv", mime="text/csv")
