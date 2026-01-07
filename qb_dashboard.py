import pandas as pd
import numpy as np
import streamlit as st
import matplotlib.pyplot as plt
from matplotlib.offsetbox import OffsetImage, AnnotationBbox
import requests
from PIL import Image
from io import BytesIO

st.set_page_config(page_title="NFL QB Visualizer", layout="wide")

teams = pd.read_csv("teams_colors_logos.csv")
qb_data = pd.read_csv("qb_rankings.csv")

# Filter: must have played
qb_data = qb_data[qb_data["Starts"] > 0].copy()

# Derived stat (your win pct)
qb_data["Win%"] = (qb_data["W"] + qb_data["T"] * 0.5) / (qb_data["W"] + qb_data["L"] + qb_data["T"])

# Choose columns that are numeric (good for plotting)
numeric_cols = qb_data.select_dtypes(include=[np.number]).columns.tolist()

# Add derived stat to choices
if "Win%" not in numeric_cols:
    numeric_cols.append("Win%")

st.title("QB Stat Comparison (with team logos)")

col1, col2, col3 = st.columns([1,1,1])

with col1:
    x_stat = st.selectbox("X-axis stat", options=numeric_cols, index=numeric_cols.index("Win%") if "Win%" in numeric_cols else 0)
with col2:
    y_stat = st.selectbox("Y-axis stat", options=numeric_cols, index=numeric_cols.index("WPA/DB") if "WPA/DB" in numeric_cols else 0)
with col3:
    min_starts = st.slider("Min Starts", min_value=0, max_value=int(qb_data["Starts"].max()), value=1)

plot_df = qb_data[qb_data["Starts"] >= min_starts].copy()

logo_cache = {}

def get_logo(team_abbr, zoom=0.08):
    # Basic safety: if team codes differ, fix them here
    TEAM_MAP = {"JAC": "JAX", "WSH": "WAS", "OAK": "LV", "SD": "LAC", "STL": "LAR"}
    team_abbr = TEAM_MAP.get(team_abbr, team_abbr)

    if team_abbr not in logo_cache:
        url_series = teams.loc[teams["team_abbr"] == team_abbr, "team_logo_espn"]
        if url_series.empty:
            return None

        url = url_series.iloc[0]
        headers = {"User-Agent": "Mozilla/5.0"}
        r = requests.get(url, headers=headers, timeout=15)
        if r.status_code != 200:
            return None

        img = Image.open(BytesIO(r.content)).convert("RGBA")
        img = img.resize((400, 400), Image.LANCZOS)
        logo_cache[team_abbr] = OffsetImage(img, zoom=zoom)

    return logo_cache[team_abbr]

fig, ax = plt.subplots(figsize=(12, 6), dpi=200)

# Robust limits (0th to 100th percentile)
x_min, x_max = qb_data[x_stat].quantile([0.0, 1])
y_min, y_max = qb_data[y_stat].quantile([0.0, 1])

ax.set_xlim(x_min, x_max)
ax.set_ylim(y_min, y_max)


# Plot logos + names
for _, row in plot_df.iterrows():
    x = row[x_stat]
    y = row[y_stat]
    team = str(row["Team"]).strip()
    qb_name = row["QB"]

    logo = get_logo(team)
    if logo is not None and np.isfinite(x) and np.isfinite(y):
        ax.add_artist(AnnotationBbox(logo, (x, y), frameon=False))
    else:
        ax.scatter([x], [y], alpha=0.5)

    ax.text(x, y, qb_name, fontsize=7, ha="center", va="bottom")

# Trendline toggle
show_trend = st.checkbox("Show trendline", value=True)
if show_trend and len(plot_df) >= 2:
    xs = plot_df[x_stat].astype(float).values
    ys = plot_df[y_stat].astype(float).values

    mask = np.isfinite(xs) & np.isfinite(ys)
    xs, ys = xs[mask], ys[mask]

    if len(xs) >= 2:
        m, b = np.polyfit(xs, ys, 1)
        # Draw trendline across full x-axis span (left to right)
        x_line = np.linspace(x_min, x_max, 100)
        y_line = m * x_line + b
        ax.plot(x_line, y_line, linewidth=2, color="black", linestyle="--", label="Trendline")
        ax.legend()

ax.set_title(f"QB Performance: {x_stat} vs {y_stat} (2025 Season)")
ax.set_xlabel(x_stat)
ax.set_ylabel(y_stat)
ax.grid(True)

st.pyplot(fig)

st.caption("Tip: If logos overlap, increase Min Starts or switch stats.")
