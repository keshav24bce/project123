# Geospatial Visualization Module
### AI Disaster Damage Assessment — Task 6

> **College Team Project** | 6-Member Team | Python · Streamlit · Folium · OpenCV · Plotly

---

## 📋 What This Module Does

This module is **Task 6 — Geospatial Visualization** of the AI Disaster Damage Assessment project.

It provides a **complete interactive web application** that:

| Feature | Technology |
|---|---|
| Before/After satellite image comparison with drag slider | Streamlit + HTML/JS |
| Building bounding boxes colour-coded by damage severity | OpenCV |
| Interactive geographical map with markers, heatmap, and popups | Folium |
| Damage statistics dashboard (pie chart, bar chart, confidence) | Plotly |
| Sample 15-building prediction dataset | JSON |
| Integration interface for other team members' model outputs | JSON schema |

> ⚠️ **DEMO DATA NOTICE** — All building locations and damage predictions in this module are **simulated** for demonstration purposes. Real coordinates will be used automatically once the AI pipeline (Tasks 1–5) produces georeferenced outputs.

---

## 🗂️ Folder Structure

```
geospatial_visualization/
│
├── app.py                         ← Main Streamlit application (run this)
│
├── visualization/
│   ├── satellite_view.py          ← Before/after image comparison + slider
│   ├── damage_overlay.py          ← OpenCV bounding box annotation
│   ├── geographical_map.py        ← Folium interactive map
│   └── statistics.py              ← Plotly charts + metrics dashboard
│
├── data/
│   └── sample_predictions.json    ← 15-building demo dataset (JSON)
│
├── utils/
│   └── image_utils.py             ← Shared colours, image helpers, constants
│
├── assets/                        ← Auto-generated files (map HTML saved here)
│
├── requirements.txt               ← Python dependencies
└── README.md                      ← This file
```

---

## 🚀 Installation & Setup (Windows)

### Step 1 — Install Python 3.10 or 3.11

Download from [python.org](https://www.python.org/downloads/).  
During installation, **check "Add Python to PATH"**.

Verify in PowerShell:
```powershell
python --version
```

### Step 2 — Open a Terminal in the Project Folder

```powershell
cd "d:\EPICS SIMMY\geospatial_visualization"
```

### Step 3 — (Recommended) Create a Virtual Environment

A virtual environment keeps your project dependencies separate from your system Python.

```powershell
python -m venv venv
venv\Scripts\activate
```

After activation, your prompt will start with `(venv)`.

### Step 4 — Install Dependencies

```powershell
pip install -r requirements.txt
```

This installs: Streamlit, OpenCV, Folium, Plotly, Pandas, Pillow, NumPy, and Branca.

> **If pip install is slow**, add `--no-cache-dir` to the command.

---

## ▶️ Running the Application

```powershell
# Make sure you are inside geospatial_visualization/ and venv is active
streamlit run app.py
```

Streamlit will print something like:

```
  Local URL: http://localhost:8501
  Network URL: http://192.168.x.x:8501
```

Open **http://localhost:8501** in your browser (Chrome or Edge recommended).

---

## 🖥️ Using the Application

### Sidebar Controls

| Control | What it does |
|---|---|
| **Upload Before/After Images** | Load real satellite imagery (PNG, JPG, TIF) |
| **Prediction Data Source** | Switch between demo data and uploaded JSON |
| **Upload predictions JSON** | Load your team's model outputs |
| **Filter by damage category** | Show/hide specific damage classes |
| **Minimum confidence** | Filter out low-confidence predictions |

### Tabs

| Tab | Contents |
|---|---|
| 🛰️ Satellite Comparison | Side-by-side images + drag slider |
| 🏗️ Damage Overlay | OpenCV-annotated image with bounding boxes |
| 🗺️ Geographical Map | Interactive Folium map with markers & heatmap |
| 📊 Statistics Dashboard | Pie chart, bar chart, confidence box plots, data table |

---

## 🔗 Integration Guide for Other Team Members

### How to send predictions to this module

Your model should output a JSON file with this structure:

```json
{
  "_metadata": {
    "note": "Model output from Building Detection + Damage Assessment pipeline",
    "format_version": "1.0"
  },
  "predictions": [
    {
      "building_id": "BLD_001",
      "bbox": [120, 85, 185, 145],
      "damage_class": "major_damage",
      "confidence": 0.91,
      "lat": 29.9538,
      "lon": -90.0695,
      "polygon": [[120,85],[185,85],[185,145],[120,145]],
      "area_sqm": 220
    }
  ]
}
```

#### Field Reference

| Field | Type | Required | Description |
|---|---|---|---|
| `building_id` | string | ✅ | Unique identifier e.g. `"BLD_001"` |
| `bbox` | `[x1, y1, x2, y2]` | ✅ | Pixel bounding box coordinates |
| `damage_class` | string | ✅ | One of: `no_damage`, `minor_damage`, `major_damage`, `destroyed` |
| `confidence` | float 0–1 | ✅ | Model confidence score |
| `lat` | float | ⚪ Optional | WGS84 latitude (enables real map) |
| `lon` | float | ⚪ Optional | WGS84 longitude (enables real map) |
| `polygon` | list of `[x,y]` | ⚪ Optional | Polygon vertices in pixel space |
| `area_sqm` | int | ⚪ Optional | Building footprint area in m² |

#### Damage Class Labels

| Key (use in JSON) | Display label | Map colour |
|---|---|---|
| `no_damage` | No Damage | 🟢 Green `#00C800` |
| `minor_damage` | Minor Damage | 🟡 Yellow `#FFDC00` |
| `major_damage` | Major Damage | 🟠 Orange `#FF8C00` |
| `destroyed` | Destroyed | 🔴 Red `#DC0000` |

#### How to load your predictions file

1. Run the Streamlit app.
2. In the sidebar, select **"Upload JSON File"** under *Prediction Data Source*.
3. Click the file uploader and select your JSON file.
4. All visualizations update automatically.

#### Python API (for pipeline integration)

If your pipeline runs in the same Python process, you can call the functions directly:

```python
# In your pipeline code:
from visualization.damage_overlay   import annotate_image
from visualization.geographical_map import build_folium_map
from visualization.statistics       import compute_statistics

predictions = [...]   # your model's output list

# Annotate the post-disaster image
annotated = annotate_image(after_image_bgr, predictions)

# Build a Folium map
folium_map = build_folium_map(predictions)
folium_map.save("output_map.html")

# Compute statistics
stats = compute_statistics(predictions)
print(stats)
```

---

## 📦 Module Descriptions (for beginners)

### `app.py`
The **main file** you run. It calls all other modules and builds the Streamlit
web interface. Think of it as the "director" that organises everything.

### `utils/image_utils.py`
**Shared utilities**: colour constants, image loading/resizing helpers, and
the demo image generator. Every other module imports from here to keep colours consistent.

### `visualization/satellite_view.py`
Handles the **before/after satellite image display** including the drag-to-compare slider.
The slider is a custom HTML+JavaScript component embedded in Streamlit.

### `visualization/damage_overlay.py`
Uses **OpenCV** to draw coloured bounding boxes and damage labels on the satellite image.
Produces a downloadable annotated PNG.

### `visualization/geographical_map.py`
Builds an **interactive Folium map** with:
- Clustered markers at low zoom
- Individual icon markers at high zoom
- Heatmap layer
- Legend, scale bar, fullscreen button
- Popups with building details

### `visualization/statistics.py`
Computes damage statistics and renders **Plotly charts**:
- Donut/pie chart (distribution)
- Bar chart (counts per category)
- Box plot (confidence scores)
- Data table with CSV export

### `data/sample_predictions.json`
A **15-building demo dataset** with realistic simulated predictions.
Replace or supplement this file with your team's actual model outputs.

---

## ❓ Troubleshooting

| Problem | Solution |
|---|---|
| `ModuleNotFoundError` | Run `pip install -r requirements.txt` again |
| Map not displaying | Ensure `folium` is installed and you are using Chrome/Edge |
| Streamlit command not found | Activate the virtual environment: `venv\Scripts\activate` |
| Images not loading | Use PNG or JPG format; TIF may need extra libraries |
| Port 8501 already in use | Run `streamlit run app.py --server.port 8502` |

---

## 🏫 Professor Demonstration Checklist

Before your demo, verify these work:

- [ ] `streamlit run app.py` opens the app in the browser
- [ ] Demo satellite images display in the Comparison tab
- [ ] Drag slider works to compare before/after
- [ ] Damage Overlay tab shows coloured bounding boxes
- [ ] Geographical Map tab shows markers with popups
- [ ] Statistics Dashboard shows pie chart, bar chart, and metrics
- [ ] Filtering by damage category works in the sidebar
- [ ] Annotated image can be downloaded

---

*AI Disaster Damage Assessment — Geospatial Visualization Module — Task 6*
