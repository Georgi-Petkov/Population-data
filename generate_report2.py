import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_pdf import PdfPages

BASELINE_YEAR = 2019
XLIM = (2018.5, 2025.5)

df = pd.read_csv("df_x.csv")
df = df.sort_values(["country_name", "year"])

# Market usage rate per 100K population
df["usage_rate"] = (df["su"] / df["population"]) * 100_000

# Index each country's usage rate to 100 at baseline year
bl = df[df["year"] == BASELINE_YEAR].set_index("country_name")
df["baseline_usage_rate"] = df["country_name"].map(bl["usage_rate"])
df["market_index"] = (df["usage_rate"] / df["baseline_usage_rate"]) * 100

HIGHLIGHT = "#1f77b4"  # France
GRAY = "#b0b0b0"

def color_for(country):
    return HIGHLIGHT if country == "FRANCE" else GRAY


def spread_labels(positions, min_gap):
    sorted_idx = np.argsort(positions)
    pos = np.array(positions, dtype=float)
    for i in range(1, len(sorted_idx)):
        curr = sorted_idx[i]
        prev = sorted_idx[i - 1]
        if pos[curr] - pos[prev] < min_gap:
            pos[curr] = pos[prev] + min_gap
    return pos.tolist()


with PdfPages("ShiftShareReport2.pdf") as pdf:

    # --- Page 1: Market Development Over Time (line chart) ---
    fig, ax = plt.subplots(figsize=(12, 7))
    fig.patch.set_facecolor("white")

    # Plot gray lines first, France on top
    labels = []
    for country_name, grp in df.groupby("country_name"):
        color = color_for(country_name)
        zorder = 10 if country_name == "FRANCE" else 2
        lw = 2.5 if country_name == "FRANCE" else 1.8
        ms = 6 if country_name == "FRANCE" else 4
        ax.plot(grp["year"], grp["market_index"],
                marker="o", color=color, linewidth=lw, markersize=ms, zorder=zorder)
        last = grp.iloc[-1]
        labels.append((country_name, last["year"], last["market_index"], color))

    yvals = spread_labels([l[2] for l in labels], min_gap=3)
    for (name, x, y_orig, color), y_spread in zip(labels, yvals):
        ax.annotate(
            f"{name.title()} ({y_orig:.0f})",
            xy=(x, y_orig),
            xytext=(8, 0 if abs(y_spread - y_orig) < 1 else (y_spread - y_orig) * 2),
            textcoords="offset points", va="center",
            fontsize=11, fontweight="bold", color=color,
        )

    ax.axhline(100, color="black", linewidth=0.8, linestyle="--", alpha=0.5)
    ax.set_title(
        f"Market Development (Indexed to 100 at {BASELINE_YEAR})",
        fontsize=14, fontweight="bold", pad=15,
    )
    ax.set_xlabel("Year", fontsize=12)
    ax.set_ylabel("Index (100 = 2019 Usage Rate)", fontsize=12)
    ax.grid(True, alpha=0.2)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_xlim(*XLIM)

    plt.tight_layout()
    pdf.savefig(fig)
    plt.close(fig)

    # --- Page 2: Market Development 2025 Snapshot (horizontal bar chart) ---
    latest = df[df["year"] == 2025].set_index("country_name")
    countries_sorted = latest["market_index"].sort_values(ascending=True)
    bar_colors = [color_for(c) for c in countries_sorted.index]

    fig, ax = plt.subplots(figsize=(12, 6))
    fig.patch.set_facecolor("white")

    bars = ax.barh(range(len(countries_sorted)), countries_sorted.values,
                   color=bar_colors, edgecolor="white", height=0.55)

    for i, (c, v) in enumerate(countries_sorted.items()):
        ax.text(v + 0.8, i, f"{v:.0f}", va="center", fontsize=11, fontweight="bold")

    ax.axvline(100, color="black", linewidth=0.8, linestyle="--", alpha=0.5)
    ax.set_yticks(range(len(countries_sorted)))
    ax.set_yticklabels([c.title() for c in countries_sorted.index], fontsize=12)
    ax.set_xlabel("Index (100 = 2019 Usage Rate)", fontsize=12)
    ax.set_title(
        f"Market Development — 2025 (Indexed to 100 at {BASELINE_YEAR})",
        fontsize=14, fontweight="bold", pad=15,
    )
    ax.grid(True, alpha=0.2, axis="x")
    ax.spines[["top", "right"]].set_visible(False)

    plt.tight_layout()
    pdf.savefig(fig)
    plt.close(fig)

    # --- Page 3: Market Change from 2019 (waterfall bar chart) ---
    change = (latest["market_index"] - 100).sort_values(ascending=True)
    bar_colors_change = [color_for(c) for c in change.index]

    fig, ax = plt.subplots(figsize=(12, 6))
    fig.patch.set_facecolor("white")

    bars = ax.barh(range(len(change)), change.values,
                   color=bar_colors_change, edgecolor="white", height=0.55)

    for i, (c, v) in enumerate(change.items()):
        ha = "left" if v >= 0 else "right"
        offset = 0.8 if v >= 0 else -0.8
        ax.text(v + offset, i, f"{v:+.0f}", va="center", ha=ha,
                fontsize=11, fontweight="bold")

    ax.axvline(0, color="black", linewidth=0.8)
    ax.set_yticks(range(len(change)))
    ax.set_yticklabels([c.title() for c in change.index], fontsize=12)
    ax.set_xlabel("Change from 2019 Baseline (index points)", fontsize=12)
    ax.set_title(
        f"Market Change ({BASELINE_YEAR} → 2025)",
        fontsize=14, fontweight="bold", pad=15,
    )
    ax.grid(True, alpha=0.2, axis="x")
    ax.spines[["top", "right"]].set_visible(False)

    plt.tight_layout()
    pdf.savefig(fig)
    plt.close(fig)

print("Saved ShiftShareReport2.pdf")
