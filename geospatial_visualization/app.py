"""
app.py — Main Streamlit Application
=====================================
AI Disaster Damage Assessment — Geospatial Visualization Module
Task 6 | College Team Project

HOW TO RUN
----------
  cd geospatial_visualization
  streamlit run app.py

WHAT THIS FILE DOES
-------------------
This is the entry point of the entire application.
It orchestrates:
  1. Sidebar controls (image upload, prediction source)
  2. Satellite image viewer with before/after comparison + slider
  3. Building damage overlay (OpenCV annotated image)
  4. Interactive Folium geographical map
  5. Damage statistics dashboard (Plotly charts + metrics)

INTEGRATION WITH OTHER TEAM MEMBERS
------------------------------------
Other team members (models, pipeline) can connect to this module by:
  a) Writing their predictions to: data/sample_predictions.json
     (following the schema documented in that file), OR
  b) Using the Python API: pass a list of dicts directly to the
     visualization functions — see `load_predictions()` below.

The sidebar provides a "Load predictions from JSON file" option that
automatically picks up any predictions file your teammates produce.
"""

# ─── Standard library ─────────────────────────────────────────────────────────
import json
import os
import sys
from pathlib import Path
from typing import List, Dict, Any

# ─── Add project root to Python path ──────────────────────────────────────────
# This lets Python find the 'visualization' and 'utils' packages regardless
# of which directory the user launches streamlit from.
ROOT = Path(__file__).parent.resolve()
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# ─── Third-party ──────────────────────────────────────────────────────────────
import streamlit as st

# ─── Project modules ──────────────────────────────────────────────────────────
from visualization.satellite_view   import render_satellite_comparison, sidebar_image_upload
from visualization.damage_overlay   import render_damage_overlay_section
from visualization.geographical_map import render_geographical_map_section
from visualization.statistics       import render_statistics_section
from utils.image_utils              import DAMAGE_COLORS_HEX, DAMAGE_LABELS, DAMAGE_ORDER


# ══════════════════════════════════════════════════════════════════════════════
# PAGE CONFIGURATION  (must be the first Streamlit call)
# ══════════════════════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="AI Disaster Damage Assessment",
    page_icon="🛰️",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ══════════════════════════════════════════════════════════════════════════════
# GLOBAL CSS — Custom styling injected into the page
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("""
<style>
/* ── Overall dark theme tweaks ───────────────────────────────────────────── */
html, body, [class*="css"] {
    font-family: 'Segoe UI', Arial, sans-serif;
}

/* ── Main header ─────────────────────────────────────────────────────────── */
.main-header {
    background: linear-gradient(135deg, #0d1b2a 0%, #1b2838 50%, #0d1b2a 100%);
    border: 1px solid #2a4a6b;
    border-radius: 12px;
    padding: 24px 32px;
    margin-bottom: 24px;
    text-align: center;
}
.main-header h1 {
    color: #4fc3f7;
    font-size: 2.2rem;
    margin: 0 0 6px 0;
    letter-spacing: 1px;
}
.main-header p {
    color: #90a4ae;
    font-size: 1rem;
    margin: 0;
}
.main-header .subtitle {
    color: #80cbc4;
    font-size: 0.9rem;
    margin-top: 6px;
}

/* ── Section divider ─────────────────────────────────────────────────────── */
.section-divider {
    border: none;
    border-top: 1px solid #2a3a4a;
    margin: 28px 0 20px 0;
}

/* ── Damage badge pills ──────────────────────────────────────────────────── */
.badge {
    display: inline-block;
    padding: 2px 10px;
    border-radius: 12px;
    font-size: 0.8rem;
    font-weight: bold;
    color: #fff;
    margin: 2px;
}

/* ── Sidebar styling ─────────────────────────────────────────────────────── */
[data-testid="stSidebar"] {
    background: #0d1b2a;
    border-right: 1px solid #1e3a5f;
}

/* ── Metric card tweaks ──────────────────────────────────────────────────── */
[data-testid="metric-container"] {
    background: #121c2b;
    border: 1px solid #1e3a5f;
    border-radius: 8px;
    padding: 12px;
}
</style>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# PREDICTION LOADER
# ══════════════════════════════════════════════════════════════════════════════

DEFAULT_PREDICTIONS_PATH = ROOT / "data" / "sample_predictions.json"


def load_predictions(json_path: Path | str = DEFAULT_PREDICTIONS_PATH) -> List[Dict[str, Any]]:
    """
    Load building predictions from a JSON file.

    The JSON file must have a "predictions" key containing a list of dicts.
    Each dict should have at minimum:
        building_id  (str)
        bbox         ([x1, y1, x2, y2] in pixels)
        damage_class ("no_damage" | "minor_damage" | "major_damage" | "destroyed")
        confidence   (float 0.0–1.0)

    Optional fields that enable the map:
        lat, lon     (float — WGS84 decimal degrees)
        polygon      (list of [x,y] pixel coordinate pairs)
        area_sqm     (int — building footprint in square metres)

    Parameters
    ----------
    json_path : str or Path
        Path to the JSON predictions file.

    Returns
    -------
    list of dict
    """
    path = Path(json_path)
    if not path.exists():
        st.error(f"Predictions file not found: {path}")
        return []

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    preds = data.get("predictions", [])
    return preds


def load_predictions_from_upload(uploaded_file) -> List[Dict[str, Any]]:
    """
    Parse predictions from a JSON file uploaded via Streamlit's file uploader.

    This is the integration point for other team members:
    They can export their model outputs as JSON and upload it here.
    """
    try:
        content = json.loads(uploaded_file.read().decode("utf-8"))
        # Support both {predictions: [...]} and bare lists [...]
        if isinstance(content, list):
            return content
        return content.get("predictions", [])
    except json.JSONDecodeError as exc:
        st.error(f"❌ Invalid JSON file: {exc}")
        return []


# ══════════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ══════════════════════════════════════════════════════════════════════════════

def render_sidebar() -> tuple:
    """
    Render the full sidebar and return (before_img, after_img, predictions).
    """
    st.sidebar.markdown("""
    <div style="text-align:center; padding:10px 0 6px 0;">
      <div style="font-size:2rem;">🛰️</div>
      <div style="color:#4fc3f7; font-weight:bold; font-size:1.1rem;">
        Geospatial Viz Module
      </div>
      <div style="color:#78909c; font-size:0.75rem;">Task 6 — Team Project</div>
    </div>
    """, unsafe_allow_html=True)

    # ── Image upload (defined in satellite_view.py) ───────────────────────────
    before_img, after_img = sidebar_image_upload()

    # ── Predictions source ────────────────────────────────────────────────────
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 📡 Prediction Data Source")

    pred_source = st.sidebar.radio(
        "Choose predictions source",
        options=["Sample Demo Data", "Upload JSON File"],
        index=0,
        help=(
            "Use 'Sample Demo Data' for the demo. "
            "When other team members finish their models, "
            "choose 'Upload JSON File' and upload their output."
        ),
    )

    if pred_source == "Sample Demo Data":
        predictions = load_predictions(DEFAULT_PREDICTIONS_PATH)
        st.sidebar.success(f"✅ Loaded {len(predictions)} demo buildings.")
    else:
        pred_file = st.sidebar.file_uploader(
            "Upload predictions JSON",
            type=["json"],
            help="Upload a JSON file with the format described in data/sample_predictions.json",
        )
        if pred_file is not None:
            predictions = load_predictions_from_upload(pred_file)
            st.sidebar.success(f"✅ Loaded {len(predictions)} buildings from uploaded file.")
        else:
            st.sidebar.warning("⚠️ No file uploaded. Falling back to demo data.")
            predictions = load_predictions(DEFAULT_PREDICTIONS_PATH)

    # ── Filter controls ───────────────────────────────────────────────────────
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 🔍 Filter Buildings")

    selected_classes = st.sidebar.multiselect(
        "Show damage categories",
        options=DAMAGE_ORDER,
        default=DAMAGE_ORDER,
        format_func=lambda k: DAMAGE_LABELS[k],
    )

    min_conf = st.sidebar.slider(
        "Minimum confidence threshold",
        min_value=0.0, max_value=1.0, value=0.0, step=0.05,
        format="%.0f%%",
        help="Only show buildings where the model's confidence is above this value.",
    )

    # Apply filters
    predictions = [
        p for p in predictions
        if p.get("damage_class", "no_damage") in selected_classes
        and p.get("confidence", 0.0) >= min_conf
    ]

    st.sidebar.caption(f"Showing **{len(predictions)}** buildings after filters.")

    # ── About ─────────────────────────────────────────────────────────────────
    st.sidebar.markdown("---")
    with st.sidebar.expander("ℹ️ About this module"):
        st.markdown("""
        **Geospatial Visualization Module**
        Part of the *AI Disaster Damage Assessment* college project.

        **Team responsibilities:**
        1. Data & Image Processing
        2. Building Detection Model
        3. Damage Assessment
        4. Pipeline Integration
        5. Model Serving
        6. **Geospatial Visualization** ← *This module*

        **Tech stack:** Python · Streamlit · Folium · OpenCV · Plotly
        """)

    return before_img, after_img, predictions


# ══════════════════════════════════════════════════════════════════════════════
# MAIN APP
# ══════════════════════════════════════════════════════════════════════════════

def main() -> None:
    """Entry point — renders the full Streamlit application."""

    # ── Page header ───────────────────────────────────────────────────────────
    st.markdown("""
    <div class="main-header">
      <h1>🛰️ AI Disaster Damage Assessment</h1>
      <p>Geospatial Visualization Module — Building Damage Detection & Analysis</p>
      <div class="subtitle">
        College Team Project &nbsp;|&nbsp; Task 6: Geospatial Visualization
        &nbsp;|&nbsp; ⚠️ DEMO DATA — Simulated predictions & coordinates
      </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Sidebar → get images + predictions ───────────────────────────────────
    before_img, after_img, predictions = render_sidebar()

    if not predictions:
        st.warning("⚠️ No predictions loaded. Check the sidebar to load data.")
        return

    # ── Navigation tabs ───────────────────────────────────────────────────────
    tab1, tab2, tab3, tab4 = st.tabs([
        "🛰️ Satellite Comparison",
        "🏗️ Damage Overlay",
        "🗺️ Geographical Map",
        "📊 Statistics Dashboard",
    ])

    # ── Tab 1: Satellite Image Comparison ────────────────────────────────────
    with tab1:
        render_satellite_comparison(before_img, after_img)

    # ── Tab 2: Damage Overlay ─────────────────────────────────────────────────
    with tab2:
        render_damage_overlay_section(after_img, predictions)

    # ── Tab 3: Geographical Map ───────────────────────────────────────────────
    with tab3:
        render_geographical_map_section(predictions)

    # ── Tab 4: Statistics ─────────────────────────────────────────────────────
    with tab4:
        render_statistics_section(predictions)

    # ── Footer ────────────────────────────────────────────────────────────────
    st.markdown("---")
    st.markdown(
        "<div style='text-align:center; color:#546e7a; font-size:0.8rem;'>"
        "AI Disaster Damage Assessment · Geospatial Visualization Module · Task 6 · "
        "⚠️ All coordinates and predictions shown are SIMULATED DEMO DATA"
        "</div>",
        unsafe_allow_html=True,
    )


# ── Run ───────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    main()
