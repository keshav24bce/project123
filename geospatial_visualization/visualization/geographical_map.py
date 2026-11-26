"""
visualization/geographical_map.py
-----------------------------------
Creates an interactive Folium map showing the locations of detected buildings,
colour-coded by damage severity.

IMPORTANT — About Coordinates
------------------------------
Real satellite images must be georeferenced (contain GPS metadata or be
accompanied by a GeoJSON/shapefile) for real coordinates to be shown.

When working with ordinary image files (JPEG/PNG without GPS data), this
module uses SIMULATED coordinates centred around a demo location.
The map clearly labels this as DEMO DATA.

When your team's pipeline provides real lat/lon values in the prediction JSON,
those values will automatically be used instead — no code change needed.

For beginners:
  - Folium is a Python library that creates Leaflet.js maps you can embed
    in a web page or Streamlit app.
  - A "marker" is the coloured pin you see on the map.
  - "Popup" is the info window that appears when you click a marker.
"""

import folium
from folium import plugins
import streamlit as st
import streamlit.components.v1 as components
from typing import List, Dict, Any

from utils.image_utils import (
    DAMAGE_COLORS_HEX,
    DAMAGE_LABELS,
    DAMAGE_ORDER,
)


# ─────────────────────────────────────────────────────────────────────────────
# MAP BUILDER
# ─────────────────────────────────────────────────────────────────────────────

DEMO_NOTICE = (
    "⚠️ SIMULATED COORDINATES — These locations are DEMO DATA. "
    "Real coordinates will be used automatically once your pipeline "
    "provides georeferenced predictions."
)


def build_folium_map(
    predictions: List[Dict[str, Any]],
    center_lat: float = 29.95,
    center_lon: float = -90.07,
    zoom_start: int = 15,
    tile_style: str = "CartoDB dark_matter",
) -> folium.Map:
    """
    Build and return an interactive Folium map with coloured damage markers.

    Parameters
    ----------
    predictions : list of dict
        Each dict should contain 'building_id', 'damage_class', 'confidence',
        and optionally 'lat' and 'lon'.
    center_lat, center_lon : float
        Map centre coordinates (used if no predictions contain coordinates).
    zoom_start : int
        Initial zoom level (1 = world, 18 = street level).
    tile_style : str
        Folium tile layer name.

    Returns
    -------
    folium.Map
        A configured Folium map object.
    """
    # Create the base map
    fmap = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=zoom_start,
        tiles=tile_style,
    )

    # ── Add a "DEMO DATA" notice tile layer ───────────────────────────────────
    folium.TileLayer(
        tiles="CartoDB positron",
        name="Light Basemap",
        show=False,
    ).add_to(fmap)

    # ── Marker Cluster (groups nearby markers at low zoom) ────────────────────
    marker_cluster = plugins.MarkerCluster(name="Building Clusters").add_to(fmap)

    # ── Add a marker per building ─────────────────────────────────────────────
    for pred in predictions:
        lat = pred.get("lat", center_lat)
        lon = pred.get("lon", center_lon)

        building_id  = pred.get("building_id", "Unknown")
        damage_class = pred.get("damage_class", "no_damage")
        confidence   = pred.get("confidence", 0.0)
        bbox         = pred.get("bbox", [])
        area         = pred.get("area_sqm", "N/A")

        label      = DAMAGE_LABELS.get(damage_class, damage_class)
        hex_color  = DAMAGE_COLORS_HEX.get(damage_class, "#AAAAAA")

        # Build circle markers (more visible than default teardrops)
        circle_marker = folium.CircleMarker(
            location=[lat, lon],
            radius=10,
            color=hex_color,
            fill=True,
            fill_color=hex_color,
            fill_opacity=0.75,
            weight=2,
            popup=_build_popup(building_id, label, hex_color, confidence, bbox, lat, lon, area),
            tooltip=folium.Tooltip(f"<b>{building_id}</b><br>{label}"),
        )
        circle_marker.add_to(marker_cluster)

    # ── Add individual (non-clustered) markers layer for detail view ──────────
    detail_group = folium.FeatureGroup(name="Individual Markers (Detail)", show=False)
    for pred in predictions:
        lat = pred.get("lat", center_lat)
        lon = pred.get("lon", center_lon)
        damage_class = pred.get("damage_class", "no_damage")
        hex_color    = DAMAGE_COLORS_HEX.get(damage_class, "#AAAAAA")
        building_id  = pred.get("building_id", "Unknown")
        label        = DAMAGE_LABELS.get(damage_class, damage_class)

        folium.Marker(
            location=[lat, lon],
            icon=folium.Icon(color=_folium_color(damage_class), icon="home", prefix="fa"),
            popup=_build_popup(
                building_id, label, hex_color,
                pred.get("confidence", 0),
                pred.get("bbox", []),
                lat, lon,
                pred.get("area_sqm", "N/A"),
            ),
            tooltip=f"{building_id} — {label}",
        ).add_to(detail_group)
    detail_group.add_to(fmap)

    # ── Heatmap layer ─────────────────────────────────────────────────────────
    damage_weights = {
        "no_damage": 0.1,
        "minor_damage": 0.4,
        "major_damage": 0.75,
        "destroyed": 1.0,
    }
    heat_data = [
        [pred.get("lat", center_lat), pred.get("lon", center_lon),
         damage_weights.get(pred.get("damage_class", "no_damage"), 0.5)]
        for pred in predictions
    ]
    plugins.HeatMap(
        heat_data,
        name="Damage Heatmap",
        min_opacity=0.3,
        max_zoom=18,
        radius=20,
        blur=15,
        gradient={
            "0.1": "#00C800",
            "0.4": "#FFDC00",
            "0.7": "#FF8C00",
            "1.0": "#DC0000",
        },
        show=False,
    ).add_to(fmap)

    # ── Legend ────────────────────────────────────────────────────────────────
    _add_legend(fmap)

    # ── Layer control (top-right toggle) ─────────────────────────────────────
    folium.LayerControl(collapsed=False).add_to(fmap)

    # ── Scale bar ─────────────────────────────────────────────────────────────
    plugins.MeasureControl(position="bottomleft", primary_length_unit="meters").add_to(fmap)

    # ── Fullscreen button ─────────────────────────────────────────────────────
    plugins.Fullscreen(position="topright").add_to(fmap)

    # ── Demo notice banner inside map ─────────────────────────────────────────
    _add_demo_banner(fmap)

    return fmap


# ─────────────────────────────────────────────────────────────────────────────
# HELPER BUILDERS
# ─────────────────────────────────────────────────────────────────────────────

def _build_popup(
    building_id: str,
    label: str,
    hex_color: str,
    confidence: float,
    bbox: list,
    lat: float,
    lon: float,
    area: Any,
) -> folium.Popup:
    """Create a styled HTML popup for a building marker."""
    bbox_str = f"[{', '.join(str(v) for v in bbox)}]" if bbox else "N/A"
    html = f"""
    <div style="font-family: Arial, sans-serif; font-size:13px; min-width:220px;">
      <div style="background:{hex_color}; color:#fff; padding:6px 10px;
                  border-radius:4px 4px 0 0; font-weight:bold; font-size:14px;">
        {building_id}
      </div>
      <div style="padding:8px 10px; border:1px solid #ddd; border-top:none; border-radius:0 0 4px 4px;">
        <table style="width:100%; border-collapse:collapse;">
          <tr><td style="color:#666;">Damage Class</td>
              <td style="font-weight:bold; color:{hex_color};">{label}</td></tr>
          <tr><td style="color:#666;">Confidence</td>
              <td>{confidence:.1%}</td></tr>
          <tr><td style="color:#666;">Bbox (px)</td>
              <td style="font-size:11px;">{bbox_str}</td></tr>
          <tr><td style="color:#666;">Lat / Lon</td>
              <td style="font-size:11px;">{lat:.5f}, {lon:.5f}</td></tr>
          <tr><td style="color:#666;">Area</td>
              <td>{area} m²</td></tr>
        </table>
        <div style="margin-top:6px; font-size:10px; color:#aaa;">⚠️ Coordinates are SIMULATED</div>
      </div>
    </div>
    """
    return folium.Popup(folium.IFrame(html=html, width=260, height=200), max_width=270)


def _folium_color(damage_class: str) -> str:
    """Map damage class to a Folium-supported icon color name."""
    mapping = {
        "no_damage":    "green",
        "minor_damage": "orange",
        "major_damage": "darkred",
        "destroyed":    "red",
    }
    return mapping.get(damage_class, "gray")


def _add_legend(fmap: folium.Map) -> None:
    """Inject a floating HTML legend into the Folium map."""
    legend_items = "".join(
        f"""<div style="display:flex;align-items:center;margin-bottom:6px;">
              <div style="width:18px;height:18px;background:{DAMAGE_COLORS_HEX[k]};
                          border-radius:50%;margin-right:8px;border:2px solid #fff;"></div>
              <span>{DAMAGE_LABELS[k]}</span></div>"""
        for k in DAMAGE_ORDER
    )
    legend_html = f"""
    <div style="
        position: fixed; bottom: 40px; right: 10px; z-index: 9999;
        background: rgba(10,10,20,0.88); color: #eee;
        padding: 12px 16px; border-radius: 8px;
        font-family: Arial, sans-serif; font-size: 13px;
        border: 1px solid #555; min-width: 160px;">
      <div style="font-weight:bold;font-size:14px;margin-bottom:8px;
                  border-bottom:1px solid #555;padding-bottom:4px;">
        🗺️ Damage Severity
      </div>
      {legend_items}
      <div style="margin-top:8px;font-size:10px;color:#aaa;">⚠️ SIMULATED COORDS</div>
    </div>
    """
    fmap.get_root().html.add_child(folium.Element(legend_html))


def _add_demo_banner(fmap: folium.Map) -> None:
    """Add a top banner inside the map to warn this is demo data."""
    banner_html = """
    <div style="
        position: fixed; top: 8px; left: 50%; transform: translateX(-50%);
        z-index: 9999; background: rgba(220,100,0,0.9); color: #fff;
        padding: 5px 16px; border-radius: 20px; font-size: 12px;
        font-family: Arial, sans-serif; font-weight: bold;
        pointer-events: none; white-space: nowrap;">
      ⚠️ DEMO DATA — Geographical coordinates are SIMULATED
    </div>
    """
    fmap.get_root().html.add_child(folium.Element(banner_html))


# ─────────────────────────────────────────────────────────────────────────────
# STREAMLIT RENDER
# ─────────────────────────────────────────────────────────────────────────────

def render_geographical_map_section(predictions: List[Dict[str, Any]]) -> None:
    """
    Render the interactive geographical map section in the Streamlit app.

    Parameters
    ----------
    predictions : list of dict
        Building prediction records with optional lat/lon fields.
    """
    st.markdown("### 🗺️ Interactive Geographical Map")

    # Sidebar controls
    tile_option = st.sidebar.selectbox(
        "🗺️ Map Tile Style",
        options=["CartoDB dark_matter", "CartoDB positron", "OpenStreetMap", "Stamen Terrain"],
        index=0,
        help="Choose the base map style."
    )

    st.info(
        "🌍 **Map Information** — "
        + DEMO_NOTICE
        + "\n\nClick any marker for building details. "
        "Use the layer control (top-right) to switch between Clusters, Individual Markers, and Heatmap."
    )

    # Determine map centre from predictions
    lats = [p.get("lat") for p in predictions if p.get("lat") is not None]
    lons = [p.get("lon") for p in predictions if p.get("lon") is not None]
    center_lat = float(sum(lats) / len(lats)) if lats else 29.95
    center_lon = float(sum(lons) / len(lons)) if lons else -90.07

    # Build the map
    fmap = build_folium_map(
        predictions,
        center_lat=center_lat,
        center_lon=center_lon,
        tile_style=tile_option,
    )

    # Render inside Streamlit
    map_html = fmap._repr_html_()
    components.html(map_html, height=520, scrolling=False)

    # Save as standalone file
    map_path = "geospatial_visualization/assets/damage_map.html"
    fmap.save(map_path)
    st.caption(f"📄 Map also saved to `{map_path}` — open it in any browser for a full-screen view.")
