"""
visualization/damage_overlay.py
---------------------------------
Uses OpenCV to draw bounding boxes and damage labels directly onto satellite
images, producing an annotated "overlay" image.

For beginners:
  - cv2.rectangle() draws a hollow or filled rectangle.
  - cv2.putText()   writes text at a pixel coordinate.
  - BGR vs RGB: OpenCV stores images as Blue-Green-Red; most other libraries
    expect Red-Green-Blue, so we convert when displaying in Streamlit.
"""

import numpy as np
import cv2
import streamlit as st
from typing import List, Dict, Any

from utils.image_utils import (
    bgr_to_rgb,
    resize_image,
    DAMAGE_COLORS_BGR,
    DAMAGE_COLORS_RGB,
    DAMAGE_LABELS,
    DAMAGE_ORDER,
    DAMAGE_COLORS_HEX,
)


# ─────────────────────────────────────────────────────────────────────────────
# CORE ANNOTATION FUNCTION
# ─────────────────────────────────────────────────────────────────────────────

def annotate_image(
    image: np.ndarray,
    predictions: List[Dict[str, Any]],
    show_confidence: bool = True,
    box_thickness: int = 2,
    font_scale: float = 0.45,
) -> np.ndarray:
    """
    Draw coloured bounding boxes and labels for each detected building.

    Parameters
    ----------
    image : np.ndarray
        Base satellite image in BGR format.
    predictions : list of dict
        Each dict must have keys: building_id, bbox [x1,y1,x2,y2],
        damage_class, confidence.
    show_confidence : bool
        Whether to show the confidence score on the label.
    box_thickness : int
        Pixel thickness of the bounding box border.
    font_scale : float
        Size of the text drawn on the image.

    Returns
    -------
    np.ndarray
        Annotated image in BGR format.
    """
    # Work on a copy so we don't modify the original
    annotated = image.copy()

    for pred in predictions:
        building_id  = pred.get("building_id", "???")
        bbox         = pred.get("bbox", [0, 0, 50, 50])          # [x1, y1, x2, y2]
        damage_class = pred.get("damage_class", "no_damage")
        confidence   = pred.get("confidence", 0.0)

        x1, y1, x2, y2 = int(bbox[0]), int(bbox[1]), int(bbox[2]), int(bbox[3])
        color_bgr = DAMAGE_COLORS_BGR.get(damage_class, (180, 180, 180))

        # ── Draw semi-transparent filled rectangle (damage tint) ─────────────
        overlay = annotated.copy()
        cv2.rectangle(overlay, (x1, y1), (x2, y2), color_bgr, -1)
        cv2.addWeighted(overlay, 0.18, annotated, 0.82, 0, annotated)

        # ── Draw solid border rectangle ──────────────────────────────────────
        cv2.rectangle(annotated, (x1, y1), (x2, y2), color_bgr, box_thickness)

        # ── Compose label text ───────────────────────────────────────────────
        label = DAMAGE_LABELS.get(damage_class, damage_class)
        if show_confidence:
            text = f"{building_id} | {label} ({confidence:.0%})"
        else:
            text = f"{building_id} | {label}"

        # ── Draw label background (black pill) ───────────────────────────────
        font       = cv2.FONT_HERSHEY_SIMPLEX
        (tw, th), _ = cv2.getTextSize(text, font, font_scale, 1)
        label_y    = max(y1 - 4, th + 4)   # keep label inside image top
        cv2.rectangle(
            annotated,
            (x1, label_y - th - 4),
            (x1 + tw + 6, label_y + 2),
            (0, 0, 0),
            -1,
        )

        # ── Draw label text in damage colour ─────────────────────────────────
        cv2.putText(
            annotated, text,
            (x1 + 3, label_y - 2),
            font, font_scale, color_bgr, 1, cv2.LINE_AA,
        )

    # ── Add "DEMO DATA" watermark ─────────────────────────────────────────────
    _add_watermark(annotated, "DEMO DATA — Simulated Predictions")

    return annotated


def _add_watermark(image: np.ndarray, text: str) -> None:
    """Stamp a semi-transparent watermark on the bottom-right corner (in-place)."""
    h, w = image.shape[:2]
    font       = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = 0.5
    thickness  = 1
    (tw, th), _ = cv2.getTextSize(text, font, font_scale, thickness)
    x = w - tw - 10
    y = h - 10
    # Dark background
    cv2.rectangle(image, (x - 4, y - th - 4), (w - 4, y + 4), (0, 0, 0), -1)
    cv2.putText(image, text, (x, y), font, font_scale, (160, 160, 160), thickness, cv2.LINE_AA)


# ─────────────────────────────────────────────────────────────────────────────
# LEGEND
# ─────────────────────────────────────────────────────────────────────────────

def create_legend_image(width: int = 300, cell_height: int = 36) -> np.ndarray:
    """
    Generate a small legend image that explains damage colour coding.

    Returns
    -------
    np.ndarray
        Legend image in BGR format.
    """
    n = len(DAMAGE_ORDER)
    height = cell_height * n + 20
    legend = np.zeros((height, width, 3), dtype=np.uint8)
    legend[:] = (30, 30, 30)   # dark background

    for i, key in enumerate(DAMAGE_ORDER):
        color = DAMAGE_COLORS_BGR[key]
        label = DAMAGE_LABELS[key]
        y_top = 10 + i * cell_height
        y_bot = y_top + cell_height - 4

        # Colour swatch
        cv2.rectangle(legend, (10, y_top), (40, y_bot), color, -1)
        cv2.rectangle(legend, (10, y_top), (40, y_bot), (200, 200, 200), 1)

        # Label
        cv2.putText(
            legend, label,
            (50, y_top + cell_height // 2 + 5),
            cv2.FONT_HERSHEY_SIMPLEX, 0.55, (230, 230, 230), 1, cv2.LINE_AA,
        )

    return legend


# ─────────────────────────────────────────────────────────────────────────────
# STREAMLIT RENDER FUNCTION
# ─────────────────────────────────────────────────────────────────────────────

def render_damage_overlay_section(
    after_img: np.ndarray,
    predictions: List[Dict[str, Any]],
) -> np.ndarray:
    """
    Render the annotated damage overlay section in the Streamlit app.

    Parameters
    ----------
    after_img : np.ndarray
        Post-disaster satellite image (BGR).
    predictions : list of dict
        Building prediction records.

    Returns
    -------
    np.ndarray
        The annotated image (BGR), so it can be reused elsewhere.
    """
    st.markdown("### 🏗️ Building Damage Overlay")
    st.caption(
        "Bounding boxes are drawn using OpenCV. "
        "Colors indicate damage severity (green → yellow → orange → red)."
    )

    # Controls
    col_ctrl1, col_ctrl2 = st.columns(2)
    with col_ctrl1:
        show_conf = st.checkbox("Show confidence scores", value=True,
                                help="Toggle confidence % display on labels")
    with col_ctrl2:
        thickness = st.slider("Box border thickness", 1, 5, 2)

    # Generate annotated image
    annotated = annotate_image(
        after_img.copy(), predictions,
        show_confidence=show_conf,
        box_thickness=thickness,
    )

    # Display
    display = resize_image(annotated, max_width=900, max_height=600)
    st.image(bgr_to_rgb(display), use_container_width=True,
             caption="Annotated post-disaster image — coloured bounding boxes show detected buildings")

    # Legend
    st.markdown("#### 🎨 Damage Severity Legend")
    _render_html_legend()

    # Download button
    _, buf = cv2.imencode(".png", annotated)
    st.download_button(
        label="⬇️ Download Annotated Image",
        data=buf.tobytes(),
        file_name="annotated_damage_overlay.png",
        mime="image/png",
    )

    return annotated


def _render_html_legend() -> None:
    """Render a clean HTML colour legend in Streamlit."""
    items_html = ""
    for key in DAMAGE_ORDER:
        hex_color = DAMAGE_COLORS_HEX[key]
        label     = DAMAGE_LABELS[key]
        items_html += f"""
        <div style="display:flex; align-items:center; margin-bottom:6px;">
          <div style="width:28px; height:22px; background:{hex_color};
                      border-radius:4px; border:1px solid #555; margin-right:10px; flex-shrink:0;"></div>
          <span style="font-size:0.9rem; color:#ddd;">{label}</span>
        </div>
        """
    legend_html = f"""
    <div style="background:#1e1e2e; padding:14px 18px; border-radius:8px;
                border:1px solid #444; display:inline-block; margin-top:4px;">
      {items_html}
    </div>
    """
    st.markdown(legend_html, unsafe_allow_html=True)
