"""
visualization/statistics.py
-----------------------------
Builds the Damage Statistics Dashboard using Plotly charts
and Streamlit metric cards.

For beginners:
  - Plotly is a Python library for interactive charts (hover, zoom, download).
  - plotly.express gives quick chart creation with minimal code.
  - plotly.graph_objects gives full control over every chart element.
  - st.metric() shows a big number with an optional delta arrow.
"""

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
from typing import List, Dict, Any
from collections import Counter

from utils.image_utils import (
    DAMAGE_COLORS_HEX,
    DAMAGE_LABELS,
    DAMAGE_ORDER,
)


# ─────────────────────────────────────────────────────────────────────────────
# DATA AGGREGATION
# ─────────────────────────────────────────────────────────────────────────────

def compute_statistics(predictions: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Compute summary statistics from a list of prediction dicts.

    Returns
    -------
    dict with keys:
        total, counts (per class), percentages, damaged_pct,
        avg_confidence, avg_confidence_per_class
    """
    total = len(predictions)
    if total == 0:
        return {"total": 0, "counts": {k: 0 for k in DAMAGE_ORDER},
                "percentages": {k: 0.0 for k in DAMAGE_ORDER},
                "damaged_pct": 0.0, "avg_confidence": 0.0,
                "avg_confidence_per_class": {k: 0.0 for k in DAMAGE_ORDER}}

    # Count buildings per damage class
    class_counts = Counter(p.get("damage_class", "no_damage") for p in predictions)
    counts = {k: class_counts.get(k, 0) for k in DAMAGE_ORDER}

    # Percentage of total per class
    percentages = {k: (v / total * 100) for k, v in counts.items()}

    # Overall damage percentage (buildings with any damage)
    no_damage_count = counts.get("no_damage", 0)
    damaged_pct = ((total - no_damage_count) / total * 100) if total > 0 else 0.0

    # Average confidence score overall
    all_confs = [p.get("confidence", 0.0) for p in predictions]
    avg_confidence = sum(all_confs) / len(all_confs) if all_confs else 0.0

    # Average confidence per damage class
    conf_by_class: Dict[str, List[float]] = {k: [] for k in DAMAGE_ORDER}
    for p in predictions:
        cls = p.get("damage_class", "no_damage")
        conf_by_class[cls].append(p.get("confidence", 0.0))
    avg_conf_cls = {
        k: (sum(v) / len(v) if v else 0.0)
        for k, v in conf_by_class.items()
    }

    return {
        "total": total,
        "counts": counts,
        "percentages": percentages,
        "damaged_pct": damaged_pct,
        "avg_confidence": avg_confidence,
        "avg_confidence_per_class": avg_conf_cls,
    }


# ─────────────────────────────────────────────────────────────────────────────
# METRIC CARDS
# ─────────────────────────────────────────────────────────────────────────────

def render_metric_cards(stats: Dict[str, Any]) -> None:
    """Display the top-row KPI metric cards."""
    counts = stats["counts"]
    total  = stats["total"]

    # Row 1: totals
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("🏠 Total Buildings",    total)
    c2.metric("🟢 No Damage",          counts["no_damage"])
    c3.metric("🟡 Minor Damage",       counts["minor_damage"])
    c4.metric("🟠 Major Damage",       counts["major_damage"])
    c5.metric("🔴 Destroyed",          counts["destroyed"])
    c6.metric("💥 Damage Rate",        f"{stats['damaged_pct']:.1f}%")


# ─────────────────────────────────────────────────────────────────────────────
# PLOTLY CHARTS
# ─────────────────────────────────────────────────────────────────────────────

_PLOT_BG   = "#0e1117"
_GRID_CLR  = "#2a2a3a"
_TEXT_CLR  = "#ccccdd"
_FONT      = "Arial, sans-serif"


def _base_layout(**kwargs) -> dict:
    """Return a consistent dark layout dict for Plotly figures."""
    base = dict(
        paper_bgcolor=_PLOT_BG,
        plot_bgcolor=_PLOT_BG,
        font=dict(color=_TEXT_CLR, family=_FONT, size=12),
        margin=dict(l=20, r=20, t=50, b=20),
    )
    base.update(kwargs)
    return base


def create_pie_chart(stats: Dict[str, Any]) -> go.Figure:
    """
    Create an interactive donut / pie chart showing damage distribution.

    Returns
    -------
    plotly.graph_objects.Figure
    """
    counts  = stats["counts"]
    labels  = [DAMAGE_LABELS[k] for k in DAMAGE_ORDER]
    values  = [counts[k]        for k in DAMAGE_ORDER]
    colors  = [DAMAGE_COLORS_HEX[k] for k in DAMAGE_ORDER]

    fig = go.Figure(go.Pie(
        labels=labels,
        values=values,
        marker=dict(colors=colors, line=dict(color="#111", width=2)),
        hole=0.42,          # donut style
        textinfo="percent+label",
        textfont=dict(size=12, color="#fff"),
        hovertemplate="<b>%{label}</b><br>Count: %{value}<br>Share: %{percent}<extra></extra>",
        pull=[0.04 if k != "no_damage" else 0 for k in DAMAGE_ORDER],
    ))

    fig.update_layout(
        **_base_layout(
            title=dict(text="Damage Distribution", font=dict(size=16), x=0.5),
            showlegend=True,
            legend=dict(
                orientation="v", x=1.02, y=0.5,
                font=dict(size=11),
                bgcolor="rgba(0,0,0,0.3)",
                bordercolor="#444",
                borderwidth=1,
            ),
            annotations=[dict(
                text=f"<b>{stats['total']}</b><br>buildings",
                x=0.5, y=0.5, showarrow=False,
                font=dict(size=14, color=_TEXT_CLR),
            )],
        )
    )
    return fig


def create_bar_chart(stats: Dict[str, Any]) -> go.Figure:
    """
    Create a vertical bar chart comparing damage categories.

    Returns
    -------
    plotly.graph_objects.Figure
    """
    counts = stats["counts"]
    labels = [DAMAGE_LABELS[k] for k in DAMAGE_ORDER]
    values = [counts[k]        for k in DAMAGE_ORDER]
    colors = [DAMAGE_COLORS_HEX[k] for k in DAMAGE_ORDER]

    fig = go.Figure(go.Bar(
        x=labels,
        y=values,
        marker=dict(
            color=colors,
            line=dict(color="#111", width=1),
            opacity=0.88,
        ),
        text=values,
        textposition="outside",
        textfont=dict(color=_TEXT_CLR, size=13),
        hovertemplate="<b>%{x}</b><br>Buildings: %{y}<extra></extra>",
        name="Buildings",
    ))

    fig.update_layout(
        **_base_layout(
            title=dict(text="Buildings per Damage Category", font=dict(size=16), x=0.5),
            xaxis=dict(
                title="Damage Category",
                gridcolor=_GRID_CLR,
                tickfont=dict(size=11),
            ),
            yaxis=dict(
                title="Number of Buildings",
                gridcolor=_GRID_CLR,
                tickfont=dict(size=11),
                rangemode="tozero",
            ),
            showlegend=False,
        )
    )
    return fig


def create_confidence_chart(predictions: List[Dict[str, Any]]) -> go.Figure:
    """
    Create a box-plot / strip chart of confidence scores per damage class.

    Returns
    -------
    plotly.graph_objects.Figure
    """
    fig = go.Figure()

    for key in DAMAGE_ORDER:
        confs = [
            p["confidence"]
            for p in predictions
            if p.get("damage_class") == key
        ]
        if not confs:
            continue
        label = DAMAGE_LABELS[key]
        color = DAMAGE_COLORS_HEX[key]

        fig.add_trace(go.Box(
            y=confs,
            name=label,
            marker_color=color,
            line_color=color,
            boxpoints="all",
            jitter=0.3,
            pointpos=-1.6,
            hovertemplate=f"<b>{label}</b><br>Confidence: %{{y:.2f}}<extra></extra>",
        ))

    fig.update_layout(
        **_base_layout(
            title=dict(text="Confidence Score Distribution by Damage Class",
                       font=dict(size=16), x=0.5),
            yaxis=dict(
                title="Confidence Score",
                gridcolor=_GRID_CLR,
                range=[0, 1.05],
                tickformat=".0%",
            ),
            xaxis=dict(gridcolor=_GRID_CLR),
            showlegend=False,
        )
    )
    return fig


def create_summary_table(predictions: List[Dict[str, Any]]) -> pd.DataFrame:
    """
    Build a Pandas DataFrame summarising every building.

    Returned dataframe is used in st.dataframe() for the data table view.
    """
    rows = []
    for p in predictions:
        dc = p.get("damage_class", "no_damage")
        rows.append({
            "Building ID":    p.get("building_id", "—"),
            "Damage Class":   DAMAGE_LABELS.get(dc, dc),
            "Confidence":     f"{p.get('confidence', 0):.1%}",
            "Bbox [x1,y1,x2,y2]": str(p.get("bbox", [])),
            "Lat":            p.get("lat", "N/A"),
            "Lon":            p.get("lon", "N/A"),
            "Area (m²)":      p.get("area_sqm", "N/A"),
        })
    return pd.DataFrame(rows)


# ─────────────────────────────────────────────────────────────────────────────
# MAIN SECTION RENDER
# ─────────────────────────────────────────────────────────────────────────────

def render_statistics_section(predictions: List[Dict[str, Any]]) -> None:
    """
    Render the full Damage Statistics Dashboard inside Streamlit.

    Parameters
    ----------
    predictions : list of dict
        Building prediction records.
    """
    st.markdown("### 📊 Damage Statistics Dashboard")
    st.caption("ℹ️ DEMO DATA — All statistics are computed from simulated predictions.")

    stats = compute_statistics(predictions)

    # ── Metric cards ─────────────────────────────────────────────────────────
    render_metric_cards(stats)
    st.markdown("---")

    # ── Charts row ───────────────────────────────────────────────────────────
    col_pie, col_bar = st.columns(2)
    with col_pie:
        st.plotly_chart(create_pie_chart(stats), use_container_width=True)
    with col_bar:
        st.plotly_chart(create_bar_chart(stats), use_container_width=True)

    # ── Confidence box plot (full width) ──────────────────────────────────────
    st.plotly_chart(create_confidence_chart(predictions), use_container_width=True)

    # ── Data table ────────────────────────────────────────────────────────────
    with st.expander("📋 Full Building Data Table", expanded=False):
        df = create_summary_table(predictions)
        st.dataframe(
            df,
            use_container_width=True,
            column_config={
                "Confidence": st.column_config.ProgressColumn(
                    "Confidence", min_value=0, max_value=1, format="%.0f%%"
                )
            },
        )
        # CSV download
        csv_data = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "⬇️ Download CSV",
            data=csv_data,
            file_name="damage_predictions.csv",
            mime="text/csv",
        )
