"""Explore weekly vehicle search interest in Trinidad and Tobago."""

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

DATA = Path(__file__).resolve().parent / "data" / "processed"
ALL = "All dealerships"
TEAL = "#54D8C0"
BLUE = "#85B5EE"
MUTED = "#7890A8"
AMBER = "#FFB97D"
GRID = "#2A394A"
PALETTE = [BLUE, TEAL, AMBER, "#CCABFF", "#F58AAB", "#CCE58A", "#A5B6C7"]


@st.cache_data(show_spinner=False)
def read_table(path, modified):
    """Invalidate the cached table whenever the notebook replaces its CSV."""
    return pd.read_csv(path)


def load(name):
    path = DATA / f"{name}.csv"
    return read_table(path, path.stat().st_mtime_ns)


def chart(fig, height=315):
    fig.update_layout(
        height=height,
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=2, r=14, t=12, b=6),
        font=dict(family="Arial, sans-serif", color="#DDE8F3", size=13),
        legend=dict(orientation="h", y=-0.16, font_size=12),
        hoverlabel=dict(bgcolor="#162536", font_color="white"),
    )
    fig.update_xaxes(gridcolor=GRID, zerolinecolor=MUTED, automargin=True)
    fig.update_yaxes(gridcolor=GRID, zerolinecolor=MUTED, automargin=True)
    st.plotly_chart(
        fig,
        theme=None,
        width="stretch",
        config={"displayModeBar": False, "scrollZoom": False},
    )


def signed_value(value):
    """Retain the direction of changes that round to zero at two decimals."""
    return f"{value:+.4f}" if 0 < abs(value) < 0.005 else f"{value:+.2f}"


def bars(frame, label, value, focus, unit="%", signed=False):
    """Keep the zero baseline and reserve room for the end labels."""
    data = frame.sort_values(value)
    values = data[value]
    if signed:
        colours = [TEAL if v >= 0 else AMBER for v in values]
    else:
        colours = [
            BLUE if focus == ALL else TEAL if d == focus else MUTED for d in data.dealer
        ]
    labels = [f"{signed_value(v)}{unit}" if signed else f"{v:.2f}{unit}" for v in values]
    names = [f"<b>{n}</b>" if d == focus else n for n, d in zip(data[label], data.dealer)]
    fig = go.Figure(
        go.Bar(
            x=values,
            y=names,
            orientation="h",
            marker_color=colours,
            width=0.57,
            text=labels,
            textposition="outside",
            cliponaxis=False,
            textfont_size=13,
            customdata=data.dealer,
            hovertemplate="%{y} · %{text}<extra>%{customdata}</extra>",
        )
    )
    span = max(values.max(), 0) - min(values.min(), 0) or 1
    lo = min(values.min(), 0) - (span * 0.27 if signed else 0)
    fig.update_xaxes(
        range=[lo, max(0, values.max()) + span * 0.30],
        showticklabels=False,
        showgrid=False,
        zeroline=True,
    )
    fig.update_yaxes(showgrid=False, type="category", tickmode="linear")
    chart(fig, max(245, len(data) * 34 + 40))


def histories(panel, column, names, focus=None):
    """Smooth weekly shares only for display."""
    if not names:
        st.caption("Select at least one series to draw the chart.")
        return
    pivot = panel.pivot(index="date", columns=column, values="share_pct").sort_index()
    series = pivot[names].rolling(4, min_periods=1).mean()
    fig = go.Figure()
    for i, name in enumerate(names):
        colour = (
            PALETTE[i % len(PALETTE)] if not focus else TEAL if name == focus else MUTED
        )
        fig.add_scatter(
            x=pd.to_datetime(series.index),
            y=series[name],
            name=name,
            mode="lines",
            line=dict(color=colour, width=3.5 if name == focus else 2),
            hovertemplate="%{y:.2f}%<extra>" + name + "</extra>",
        )
    fig.update_layout(hovermode="x unified")
    fig.update_xaxes(tickformat="%b ’%y", nticks=6, showgrid=False)
    fig.update_yaxes(ticksuffix="%", rangemode="tozero")
    chart(fig, 340)


def table(frame, labels, decimals=2):
    view = frame[list(labels)].rename(columns=labels).round(decimals)
    st.dataframe(view, hide_index=True, width="stretch")


def overview(dealers, brands, focus):
    selected = dealers.loc[dealers.dealer.eq(focus)]
    if selected.empty:
        leader = dealers.nlargest(1, "change_pp").iloc[0]
        metrics = [
            ("Dealerships", len(dealers)),
            ("Brands", len(brands)),
            (
                "Brands with measurable change",
                f"{brands.measurable.sum()} of {len(brands)}",
            ),
            ("Top three combined", f"{dealers.share_pct.nlargest(3).sum():.1f}%"),
        ]
        summary = (
            f"**{leader.dealer}** gained the most share between the first and last 13 weeks, "
            f"moving from {leader.early_share:.2f}% to {leader.late_share:.2f}% "
            f"({leader.change_pp:+.2f} percentage points)."
        )
    else:
        row = selected.iloc[0]
        metrics = [
            ("Portfolio rank", f"{row['rank']} / {len(dealers)}"),
            ("Index share", f"{row.share_pct:.2f}%"),
            ("Change in share", f"{signed_value(row.change_pp)} pp"),
            ("Leading brand", row.top_brand),
        ]
        summary = (
            f"**{focus}** has {row.brands} studied {'brand' if row.brands == 1 else 'brands'}. "
            f"{row.top_brand} accounts for {row.top_brand_pct:.1f}% of its score. "
            f"Average weekly share moved from {row.early_share:.2f}% to {row.late_share:.2f}%."
        )
    for col, (label, value) in zip(st.columns(4), metrics):
        col.metric(label, value)
    st.write(summary)
    left, right = st.columns(2, gap="medium")
    with left.container(border=True):
        st.markdown("#### Share of search interest by brand portfolio")
        st.caption("Each dealership’s brands as a percentage of the 51-week index")
        bars(dealers, "dealer", "share_pct", focus)
    with right.container(border=True):
        st.markdown("#### Change in weekly share")
        st.caption("Last 13 weeks less first 13 weeks, in percentage points")
        bars(dealers, "dealer", "change_pp", focus, " pp", True)
    st.markdown("#### Weekly search share")
    st.caption("Trailing four-week mean. The first three points use the weeks available.")
    names = sorted(dealers.dealer)
    if focus != ALL:
        names.remove(focus)
        names.append(focus)
    histories(load("dealer_weekly"), "dealer", names, None if focus == ALL else focus)
    st.markdown("#### Portfolio comparison")
    st.caption(
        "Larger portfolios can earn higher totals. The mean per brand adjusts for the number of brands."
    )
    table(
        dealers,
        {
            "rank": "Rank",
            "dealer": "Dealership",
            "brands": "Brands",
            "score": "Score",
            "average_brand_score": "Mean per brand",
            "share_pct": "Share (%)",
            "change_pct": "Relative change (%)",
            "top_brand": "Top brand",
            "top_brand_pct": "Weight (%)",
        },
    )


def peer_view(brands, focus):
    groups = load("groups")
    options = list(brands.group.unique())
    local = brands if focus == ALL else brands.loc[brands.dealer.eq(focus)]
    initial = local.groupby("group").score.sum().idxmax()
    group = st.radio(
        "Peer group",
        options,
        index=options.index(initial),
        horizontal=True,
        key=f"group_{focus}",
    )
    subset = brands.loc[brands.group.eq(group)]
    peers = groups.loc[groups.group.eq(group)]
    if focus != ALL and focus not in peers.dealer.values:
        st.caption(f"{focus} has no brands in this group.")
    left, right = st.columns(2)
    with left.container(border=True):
        st.markdown("#### Mean weekly score")
        st.caption("Calibrated index points per brand")
        bars(subset, "brand", "score", focus, "")
    with right.container(border=True):
        st.markdown("#### Share within the group")
        st.caption(f"Only the {len(subset)} brands in this group enter the denominator.")
        bars(peers, "dealer", "group_share_pct", focus)
    st.markdown("#### Brand comparison")
    table(
        subset,
        {
            "rank_in_group": "Group rank",
            "brand": "Brand",
            "dealer": "Dealership",
            "score": "Mean score",
            "share_pct": "All-brand share (%)",
            "volatility": "Weekly SD",
            "coverage_pct": "Positive weeks (%)",
            "change_pct": "Relative change (%)",
        },
    )
    own = subset.loc[subset.dealer.eq(focus), "brand"].head(1).tolist()
    defaults = list(dict.fromkeys(own + subset.brand.head(2).tolist()))
    chosen = st.multiselect(
        "Compare weekly shares",
        subset.brand.tolist(),
        default=defaults,
        max_selections=5,
        key=f"brands_{focus}_{group}",
    )
    st.caption("Four-week average of each brand’s share across all 31 brands.")
    histories(load("weekly"), "brand", chosen)


def changes(brands, focus):
    st.markdown("#### Change in brand share")
    st.caption(
        "Mean weekly shares for the first and last 13 weeks. A move from 2% to 3% is +1 percentage point or +50% relative."
    )
    subset = brands if focus == ALL else brands[brands.dealer.eq(focus)]
    eligible = subset[subset.measurable].sort_values("change_pct", ascending=False)
    if not eligible.empty:
        bars(eligible, "brand", "change_pct", focus, "%", True)
        table(
            eligible,
            {
                "brand": "Brand",
                "dealer": "Dealership",
                "early_share": "First 13 (%)",
                "late_share": "Last 13 (%)",
                "change_pp": "Change (pp)",
                "change_pct": "Relative (%)",
                "trend": "Classification",
            },
        )
    else:
        st.write("No brands meet the coverage rules for this selection.")
    with st.expander(f"Insufficient readings · {len(subset)-len(eligible)} brands"):
        st.caption(
            "Each window needs 10 positive weeks and a mean score of at least 1. The detection rates omit the middle week."
        )
        table(
            subset[~subset.measurable],
            {
                "brand": "Brand",
                "dealer": "Dealership",
                "weeks_detected": "Positive weeks",
                "detect_first_half": "First 25 (%)",
                "detect_second_half": "Last 25 (%)",
            },
        )
    st.markdown("#### Average weekly share by period")
    st.caption("The first three periods span 13 weeks each. The last spans 12 weeks.")
    level = st.radio("Compare series", ["Dealerships", "Brands"], horizontal=True)
    key = "dealer" if level == "Dealerships" else "brand"
    blocks = load("periods")
    block = blocks[blocks.level.eq(key)]
    choices = sorted(block.name.unique())
    if key == "dealer":
        defaults = choices[:2] if focus == ALL else [focus]
    else:
        defaults = subset.brand.head(2).tolist()
    picks = st.multiselect(
        "Series", choices, default=defaults, max_selections=5, key=f"blocks_{key}_{focus}"
    )
    if picks:
        pivot = block.pivot(index="name", columns="period", values="mean_share").loc[picks]
        pivot.columns = ["P1 (%)", "P2 (%)", "P3 (%)", "P4 (%)"]
        st.dataframe(pivot.round(2).rename_axis("Series"), width="stretch")
        fig = go.Figure()
        for i, name in enumerate(picks):
            fig.add_scatter(
                x=["P1", "P2", "P3", "P4"],
                y=pivot.loc[name],
                mode="lines+markers",
                line_color=PALETTE[i],
                name=name,
                hovertemplate="%{y:.2f}%<extra>" + name + "</extra>",
            )
        fig.update_yaxes(ticksuffix="%", rangemode="tozero")
        chart(fig, 270)
    else:
        st.caption("Select one or more series to compare.")


def robustness(dealers):
    st.markdown("#### How much could ranks move?")
    st.write(
        "The reference batch stays fixed. Each setting tests 43 combinations of calibration factors."
    )
    adjustment = st.radio(
        "Factor adjustment",
        [10, 20, 30],
        index=1,
        horizontal=True,
        format_func=lambda v: f"±{v}%",
    )
    tests = load("sensitivity")
    result = dealers.merge(
        tests[tests.adjustment.eq(adjustment)], on="dealer", validate="one_to_one"
    )
    stable = result.best_rank.eq(result.worst_rank).sum()
    st.write(
        f"**{stable} of {len(result)} dealerships** kept the same rank in every scenario at ±{adjustment}%."
    )
    table(
        result,
        {
            "dealer": "Dealership",
            "rank": "Baseline",
            "best_rank": "Best rank",
            "worst_rank": "Worst rank",
            "scenarios": "Cases",
        },
    )
    st.caption(
        "The ranges describe the cases tested. They carry no probability or confidence level."
    )
    st.markdown("#### Removing the leading brand")
    st.write(
        "The first scenario removes one dealership’s top brand while leaving competitors unchanged. The second removes each dealership’s top brand at once."
    )
    table(
        dealers,
        {
            "dealer": "Dealership",
            "rank": "Baseline",
            "top_brand": "Top brand",
            "top_brand_pct": "Weight (%)",
            "hhi": "HHI",
            "rank_one": "One removal",
            "rank_all": "All removals",
        },
        3,
    )
    st.caption(
        "HHI sums squared brand weights. A portfolio with one brand has an HHI of 1. These scenarios assume no substitution."
    )


def methods():
    st.markdown("#### Scope and data")
    st.write(
        "Google Trends · Trinidad and Tobago · Web Search · All categories · Collected 26 November 2026. "
        "The comparison covers 51 complete weeks for 31 brands mapped to seven dealerships. Dates refer to week starts."
    )
    st.write(
        "Brand interest can include servicing, used vehicles and news. Each rank reflects interest in a portfolio of brands. A search can concern a grey market import or have no connection to the authorised dealership. Search data alone cannot establish sales, enquiries or market share."
    )
    st.markdown("#### Reading the figures")
    st.markdown(
        """
- **Scores.** Mazda appears in all six batches. Median weekly Mazda ratios put the readings on the reference scale. Each dealer’s score adds its brands’ weekly means.
- **Shares.** Full-period shares divide the portfolio score by the combined score. Weekly charts divide by each week’s total before averaging. Peer group shares use only the selected group.
- **Change.** Compare weeks 1–13 with weeks 39–51. The labels flag relative changes of at least 10% in either direction. Each window needs ten positive weeks and a mean score of at least 1. Zeros can reflect limited search volume.
- **Peer groups.** The three groups combine market positioning and ownership. Other classifications could give different ranks.
- **Selection.** A dealership highlights its portfolio and narrows the brand change list. The comparison totals stay fixed. Sensitivity covers all seven dealerships.
"""
    )
    st.markdown(
        "[How Google Trends scales search data](https://support.google.com/trends/answer/4365533?hl=en)"
    )


def main():
    st.set_page_config(page_title="Local Automotive Intelligence", layout="wide")
    st.markdown(
        "<style>.block-container {padding-top: 4rem; max-width: 1450px;} h1 {letter-spacing: -0.035em;}</style>",
        unsafe_allow_html=True,
    )
    dealers = load("dealers")
    brands = load("brands")
    title, selector = st.columns([2.25, 1])
    with title:
        st.title("Local Automotive Intelligence", anchor=False)
        st.caption(
            "Google Trends   /   Trinidad and Tobago   /   Week starts 30 Nov 2025 – 15 Nov 2026"
        )
    focus = selector.selectbox("Dealership", [ALL] + sorted(dealers.dealer))
    score, peers, move, test, about = st.tabs(
        ["Overview", "Peer groups", "Momentum", "Sensitivity", "Method"]
    )
    with score:
        overview(dealers, brands, focus)
    with peers:
        peer_view(brands, focus)
    with move:
        changes(brands, focus)
    with test:
        robustness(dealers)
    with about:
        methods()
    st.caption(
        "Shares describe relative search interest across the studied brands. Sales and registrations are outside the scope of this study."
    )


if __name__ == "__main__":
    main()
