"""
visualization/satellite_view.py
--------------------------------
Handles displaying and comparing satellite images inside the Streamlit app.

Features:
  - Side-by-side before/after comparison.
  - Interactive image slider (using Streamlit components).
  - Zoom instructions.

For beginners:
  - Streamlit is a Python library that turns scripts into web apps.
  - st.columns() creates side-by-side layout columns.
  - st.image() displays an image on the page.
"""

import streamlit as st
import numpy as np
import cv2
from utils.image_utils import (
    bgr_to_rgb,
    resize_image,
    create_demo_satellite_image,
    load_image_from_upload,
)
import streamlit.components.v1 as components


# ─────────────────────────────────────────────────────────────────────────────
# MAIN SECTION: Before / After Comparison
# ─────────────────────────────────────────────────────────────────────────────

def render_satellite_comparison(before_img: np.ndarray, after_img: np.ndarray) -> None:
    """
    Display before and after satellite images side by side.

    Parameters
    ----------
    before_img : np.ndarray
        BGR image taken before the disaster.
    after_img : np.ndarray
        BGR image taken after the disaster.
    """
    st.markdown("### 🛰️ Satellite Image Comparison")
    st.caption(
        "ℹ️ **DEMO MODE** — Sample generated satellite images are shown below. "
        "Upload real imagery using the sidebar to replace them."
    )

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("#### 🟢 Before Disaster")
        before_resized = resize_image(before_img, max_width=680, max_height=460)
        st.image(bgr_to_rgb(before_resized), use_container_width=True, caption="Pre-event satellite image")

    with col2:
        st.markdown("#### 🔴 After Disaster")
        after_resized = resize_image(after_img, max_width=680, max_height=460)
        st.image(bgr_to_rgb(after_resized), use_container_width=True, caption="Post-event satellite image")

    # Slider comparison (HTML/JS based)
    _render_slider_comparison(before_resized, after_resized)


def _render_slider_comparison(before_img: np.ndarray, after_img: np.ndarray) -> None:
    """
    Render an interactive drag-to-compare slider using HTML + CSS + JavaScript.

    The slider lets the user drag a divider left/right to reveal before/after.
    Both images are encoded as base64 PNGs and embedded directly in the HTML.
    """
    import base64

    def to_b64(img: np.ndarray) -> str:
        """Encode BGR image to base64 PNG string."""
        rgb = bgr_to_rgb(img)
        import cv2
        _, buf = cv2.imencode(".png", img)
        return base64.b64encode(buf).decode("utf-8")

    b64_before = to_b64(before_img)
    b64_after = to_b64(after_img)

    h, w = before_img.shape[:2]
    # Cap display size for the slider
    display_w = min(w, 680)
    display_h = int(h * display_w / w)

    slider_html = f"""
    <div style="margin-top:12px;">
      <p style="font-size:0.85rem; color:#888; margin-bottom:6px;">
        🖱️ <strong>Drag the slider</strong> left/right to compare Before (left) and After (right)
      </p>
      <div id="slider-container" style="
            position: relative;
            width: {display_w}px;
            height: {display_h}px;
            overflow: hidden;
            border: 2px solid #444;
            border-radius: 6px;
            cursor: col-resize;
            user-select: none;
      ">
        <!-- AFTER image (full width, bottom layer) -->
        <img src="data:image/png;base64,{b64_after}"
             style="position:absolute; top:0; left:0;
                    width:{display_w}px; height:{display_h}px; object-fit:cover;" />

        <!-- BEFORE image clipped on the left -->
        <div id="before-clip" style="
              position:absolute; top:0; left:0;
              width:50%; height:{display_h}px; overflow:hidden;">
          <img src="data:image/png;base64,{b64_before}"
               style="position:absolute; top:0; left:0;
                      width:{display_w}px; height:{display_h}px; object-fit:cover;" />
        </div>

        <!-- Divider line -->
        <div id="divider" style="
              position:absolute; top:0; left:50%;
              width:3px; height:{display_h}px;
              background:#fff; cursor:col-resize;
              box-shadow: 0 0 6px rgba(0,0,0,0.6);">
          <!-- Handle circle -->
          <div style="
                position:absolute; top:50%; left:50%;
                transform: translate(-50%, -50%);
                width:34px; height:34px;
                background:#fff; border-radius:50%;
                display:flex; align-items:center; justify-content:center;
                font-size:16px; box-shadow:0 0 8px rgba(0,0,0,0.5);">⟺</div>
        </div>

        <!-- Labels -->
        <div style="position:absolute; top:8px; left:8px;
                    background:rgba(0,0,0,0.6); color:#0f0; padding:3px 8px;
                    border-radius:4px; font-size:12px; font-weight:bold;">BEFORE</div>
        <div style="position:absolute; top:8px; right:8px;
                    background:rgba(0,0,0,0.6); color:#f44; padding:3px 8px;
                    border-radius:4px; font-size:12px; font-weight:bold;">AFTER</div>
      </div>
    </div>

    <script>
      (function() {{
        const container = document.getElementById('slider-container');
        const beforeClip = document.getElementById('before-clip');
        const divider    = document.getElementById('divider');
        let dragging = false;

        function updateSlider(x) {{
          const rect = container.getBoundingClientRect();
          let pct = (x - rect.left) / rect.width;
          pct = Math.max(0.02, Math.min(0.98, pct));
          beforeClip.style.width = (pct * 100) + '%';
          divider.style.left     = (pct * 100) + '%';
        }}

        divider.addEventListener('mousedown',  () => dragging = true);
        document.addEventListener('mouseup',   () => dragging = false);
        document.addEventListener('mousemove', e => {{ if (dragging) updateSlider(e.clientX); }});

        // Touch support
        divider.addEventListener('touchstart',  e => {{ dragging = true; }}, {{passive:true}});
        document.addEventListener('touchend',   () => dragging = false);
        document.addEventListener('touchmove',  e => {{
          if (dragging) updateSlider(e.touches[0].clientX);
        }}, {{passive:true}});
      }})();
    </script>
    """

    with st.expander("🔀 Interactive Before/After Slider", expanded=True):
        components.html(slider_html, height=display_h + 60, scrolling=False)


# ─────────────────────────────────────────────────────────────────────────────
# SIDEBAR: Image Upload
# ─────────────────────────────────────────────────────────────────────────────

def sidebar_image_upload() -> tuple:
    """
    Render image upload widgets in the Streamlit sidebar.

    Returns
    -------
    tuple : (before_img, after_img)
        Both images as BGR NumPy arrays.
        Returns generated demo images if no file is uploaded.
    """
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 📁 Upload Satellite Images")

    before_file = st.sidebar.file_uploader(
        "Before Disaster Image", type=["png", "jpg", "jpeg", "tif", "tiff"],
        help="Upload a pre-disaster satellite image. If skipped, a demo image will be used."
    )
    after_file = st.sidebar.file_uploader(
        "After Disaster Image", type=["png", "jpg", "jpeg", "tif", "tiff"],
        help="Upload a post-disaster satellite image. If skipped, a demo image will be used."
    )

    # Load or generate demo images
    if before_file is not None:
        before_img = load_image_from_upload(before_file)
        st.sidebar.success("✅ Before image loaded.")
    else:
        before_img = create_demo_satellite_image(label="BEFORE", damage_level=0.0)
        st.sidebar.info("ℹ️ Using demo BEFORE image.")

    if after_file is not None:
        after_img = load_image_from_upload(after_file)
        st.sidebar.success("✅ After image loaded.")
    else:
        after_img = create_demo_satellite_image(label="AFTER", damage_level=0.8)
        st.sidebar.info("ℹ️ Using demo AFTER image.")

    return before_img, after_img
