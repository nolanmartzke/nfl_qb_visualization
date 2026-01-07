import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.offsetbox import OffsetImage, AnnotationBbox
import requests
from PIL import Image
from io import BytesIO

teams = pd.read_csv("teams_colors_logos.csv")

qb_data = pd.read_csv("qb_rankings.csv")

qb_data = qb_data[qb_data["Starts"] > 0]

logo_cache = {}

def get_logo(team_abbr, zoom=0.08):
    if team_abbr not in logo_cache:
        url = teams.loc[teams["team_abbr"] == team_abbr, "team_logo_espn"].iloc[0]
        img = Image.open(BytesIO(requests.get(url).content)).convert("RGBA")
        img = img.resize((400, 400), Image.LANCZOS)
        logo_cache[team_abbr] = OffsetImage(img, zoom=zoom)
    return logo_cache[team_abbr]

fig, ax = plt.subplots(figsize=(12,6))

for _, row in qb_data.iterrows():
    x, y = (row['W'] + row['T'] * 0.5) / (row['W'] + row['L'] + row['T']), row["WPA/DB"]
    team = row["Team"]
    ab = AnnotationBbox(get_logo(team), (x, y), frameon=False)
    ax.add_artist(ab)

    qb_name = row["QB"]
    ax.text(
        x,
        y,
        qb_name,
        fontsize=8,
        ha="center",
        va="bottom"
    )

x = (qb_data['W'] + qb_data['T'] * 0.5) / (qb_data['W'] + qb_data['L'] + qb_data['T'])
y = qb_data["WPA/DB"]

m, b = np.polyfit(x, y, 1)

x_line = np.linspace(x.min(), x.max(), 100)
y_line = m * x_line + b

ax.plot(x_line, y_line, linewidth=2, color = "black", label="Trendline")

plt.scatter((qb_data['W'] + qb_data['T'] * 0.5) / (qb_data['W'] + qb_data['L'] + qb_data['T']), qb_data['WPA/DB'], color='blue', alpha=0.0)

plt.title('Quarterback Performance: Win Percentage vs WPA/DB (2025 Season)')
plt.xlabel('Win Percentage')
plt.ylabel('WPA/DB (Win Probability Added Per Dropback)')
plt.grid(True)

plt.show()
