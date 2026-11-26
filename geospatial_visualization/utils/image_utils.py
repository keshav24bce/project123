"""
utils/image_utils.py
--------------------
Utility functions for loading, resizing, and processing satellite images.
These helpers are used by both the satellite_view and damage_overlay modules.

For beginners:
- PIL (Pillow) is a Python library for opening and manipulating images.
- NumPy is used to convert images into arrays of numbers that OpenCV can work with.
- OpenCV (cv2) is a computer vision library used to draw shapes and text on images.
"""

import numpy as np
from PIL import Image, ImageDraw, ImageFont
import io
import base64
import cv2


# ─────────────────────────────────────────────────────────────────────────────
# DAMAGE CATEGORY CONSTANTS
# ─────────────────────────────────────────────────────────────────────────────

# Color definitions: BGR format for OpenCV, RGB format for PIL / Plotly
DAMAGE_COLORS_BGR = {
    "no_damage":     (0,   200,  0),    # Green
    "minor_damage":  (0,   220, 255),   # Yellow (BGR: B=0, G=220, R=255)
    "major_damage":  (0,   140, 255),   # Orange (BGR: B=0, G=140, R=255)
    "destroyed":     (0,   0,   220),   # Red    (BGR: B=0, G=0,   R=220)
}

DAMAGE_COLORS_RGB = {
    "no_damage":     (0,   200,  0),    # Green
    "minor_damage":  (255, 220,  0),    # Yellow
    "major_damage":  (255, 140,  0),    # Orange
    "destroyed":     (220,  0,   0),    # Red
}

# Hex colors for Folium map markers and Plotly charts
DAMAGE_COLORS_HEX = {
    "no_damage":     "#00C800",
    "minor_damage":  "#FFDC00",
    "major_damage":  "#FF8C00",
    "destroyed":     "#DC0000",
}

# Human-readable labels for the UI
DAMAGE_LABELS = {
    "no_damage":     "No Damage",
    "minor_damage":  "Minor Damage",
    "major_damage":  "Major Damage",
    "destroyed":     "Destroyed",
}

# Ordered list (most severe last for chart ordering)
DAMAGE_ORDER = ["no_damage", "minor_damage", "major_damage", "destroyed"]


# ─────────────────────────────────────────────────────────────────────────────
# IMAGE LOADING
# ─────────────────────────────────────────────────────────────────────────────

def load_image_from_upload(uploaded_file) -> np.ndarray:
    """
    Load an image uploaded via Streamlit's file uploader.

    Parameters
    ----------
    uploaded_file : Streamlit UploadedFile object
        The file object returned by st.file_uploader()

    Returns
    -------
    np.ndarray
        Image as a NumPy array in BGR format (OpenCV standard).
    """
    # Read raw bytes from the uploaded file
    file_bytes = np.asarray(bytearray(uploaded_file.read()), dtype=np.uint8)
    # Decode bytes into an OpenCV image (BGR format)
    img = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
    return img


def load_image_from_path(path: str) -> np.ndarray:
    """
    Load an image from a file path on disk.

    Parameters
    ----------
    path : str
        Absolute or relative path to the image file.

    Returns
    -------
    np.ndarray
        Image as a NumPy array in BGR format.
    """
    img = cv2.imread(path)
    if img is None:
        raise FileNotFoundError(f"Could not load image from: {path}")
    return img


def bgr_to_rgb(image: np.ndarray) -> np.ndarray:
    """Convert a BGR image (OpenCV) to RGB (Streamlit / PIL display)."""
    return cv2.cvtColor(image, cv2.COLOR_BGR2RGB)


def resize_image(image: np.ndarray, max_width: int = 800, max_height: int = 600) -> np.ndarray:
    """
    Resize an image while preserving its aspect ratio.

    Parameters
    ----------
    image : np.ndarray
        Input image array.
    max_width : int
        Maximum allowed width in pixels.
    max_height : int
        Maximum allowed height in pixels.

    Returns
    -------
    np.ndarray
        Resized image array.
    """
    h, w = image.shape[:2]
    # Calculate scale factor to fit within max dimensions
    scale = min(max_width / w, max_height / h, 1.0)  # never upscale
    new_w = int(w * scale)
    new_h = int(h * scale)
    return cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_AREA)


def numpy_to_pil(image: np.ndarray) -> Image.Image:
    """Convert a BGR NumPy array to a PIL Image (RGB)."""
    rgb = bgr_to_rgb(image)
    return Image.fromarray(rgb)


def pil_to_numpy(image: Image.Image) -> np.ndarray:
    """Convert a PIL Image (RGB) to a BGR NumPy array."""
    rgb_array = np.array(image)
    return cv2.cvtColor(rgb_array, cv2.COLOR_RGB2BGR)


def image_to_base64(image: np.ndarray) -> str:
    """
    Encode a NumPy image array to a base64 string.
    Useful for embedding images in HTML.

    Returns
    -------
    str
        Base64-encoded PNG image string.
    """
    _, buffer = cv2.imencode('.png', image)
    b64 = base64.b64encode(buffer).decode('utf-8')
    return b64


# ─────────────────────────────────────────────────────────────────────────────
# DEMO IMAGE GENERATION
# ─────────────────────────────────────────────────────────────────────────────

def create_demo_satellite_image(
    label: str = "BEFORE",
    width: int = 720,
    height: int = 480,
    damage_level: float = 0.0,
) -> np.ndarray:
    """
    Generate a synthetic satellite-like image for demonstration purposes.

    This creates a colourful placeholder image so the app can be shown
    without uploading real satellite imagery.

    Parameters
    ----------
    label : str
        "BEFORE" or "AFTER" — stamped on the image.
    width, height : int
        Dimensions of the generated image.
    damage_level : float
        0.0 = pristine; 1.0 = heavily damaged appearance (affects colour tint).

    Returns
    -------
    np.ndarray
        Generated image in BGR format.
    """
    # Build a base green (vegetation) background
    img = np.zeros((height, width, 3), dtype=np.uint8)

    # Base layer — simulated terrain
    img[:, :] = (34, 85, 34)  # Dark green (BGR)

    # Add random texture to simulate aerial view
    rng = np.random.default_rng(42 if label == "BEFORE" else 99)
    noise = rng.integers(0, 30, (height, width, 3), dtype=np.uint8)
    img = cv2.add(img, noise)

    # Draw simulated roads (grey lines)
    cv2.line(img, (0, height // 3), (width, height // 3), (80, 80, 80), 6)
    cv2.line(img, (0, 2 * height // 3), (width, 2 * height // 3), (80, 80, 80), 6)
    cv2.line(img, (width // 3, 0), (width // 3, height), (80, 80, 80), 4)
    cv2.line(img, (2 * width // 3, 0), (2 * width // 3, height), (80, 80, 80), 4)

    # Draw simulated buildings (rectangles) on a grid
    building_positions = [
        (120, 85, 185, 145), (210, 90, 275, 155), (310, 75, 390, 150),
        (420, 80, 500, 155), (520, 95, 590, 160), (130, 200, 205, 265),
        (225, 195, 300, 270), (330, 205, 400, 270), (430, 190, 510, 265),
        (530, 200, 600, 265), (140, 310, 215, 380), (240, 305, 315, 380),
        (340, 315, 415, 380), (445, 310, 520, 380), (540, 315, 615, 385),
    ]

    for i, (x1, y1, x2, y2) in enumerate(building_positions):
        if label == "BEFORE":
            # Clean buildings — light grey/beige
            color = (160 + (i * 5) % 40, 160 + (i * 3) % 30, 150 + (i * 7) % 40)
            cv2.rectangle(img, (x1, y1), (x2, y2), color, -1)
            cv2.rectangle(img, (x1, y1), (x2, y2), (90, 90, 90), 1)
        else:
            # After — some buildings show damage (rubble = brownish)
            if i in [2, 3, 6, 7, 10, 11, 14]:
                # Damaged / destroyed — brown rubble
                brown_level = int(60 + damage_level * 80)
                color = (20, 60, brown_level + (i * 5) % 40)
                cv2.rectangle(img, (x1, y1), (x2, y2), color, -1)
                # Add debris scatter
                for _ in range(10):
                    dx = rng.integers(x1, x2)
                    dy = rng.integers(y1, y2)
                    cv2.circle(img, (int(dx), int(dy)), 2, (10, 40, 90), -1)
            else:
                color = (160 + (i * 5) % 40, 160 + (i * 3) % 30, 150 + (i * 7) % 40)
                cv2.rectangle(img, (x1, y1), (x2, y2), color, -1)
                cv2.rectangle(img, (x1, y1), (x2, y2), (90, 90, 90), 1)

    # Add water / flood effect for "after" image
    if label == "AFTER":
        overlay = img.copy()
        flood_y = int(height * 0.72)
        cv2.rectangle(overlay, (0, flood_y), (width, height), (120, 80, 20), -1)
        cv2.addWeighted(overlay, 0.35, img, 0.65, 0, img)

    # Stamp the label
    font = cv2.FONT_HERSHEY_DUPLEX
    text_color = (255, 255, 255)
    cv2.rectangle(img, (8, 8), (200, 46), (0, 0, 0), -1)
    cv2.putText(img, f"[DEMO] {label}", (12, 36), font, 0.75, text_color, 2)

    return img


def get_damage_color_hex(damage_class: str) -> str:
    """Return the hex color string for a given damage class key."""
    return DAMAGE_COLORS_HEX.get(damage_class, "#AAAAAA")


def get_damage_label(damage_class: str) -> str:
    """Return the human-readable label for a damage class key."""
    return DAMAGE_LABELS.get(damage_class, damage_class.replace("_", " ").title())
