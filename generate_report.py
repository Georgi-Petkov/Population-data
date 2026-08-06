"""
Generate chart images for the Shift-Share Analysis report.
Run this script, then convert ShiftShareReport.md to PDF:
    python generate_report.py
    pandoc ShiftShareReport.md -o ShiftShareReport.pdf --pdf-engine=xelatex -V geometry:margin=1in
"""

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import os

os.makedirs("report_charts", exist_ok=True)

BASELINE_YEAR = 2021

df_x = pd.read_csv("df_x.csv")
df_x = df_x[df_x["country_name"] != "ITALY"]
df_x = df_x.sort_values(["country_name", "year"])

# Rates per 100K
df_x["usage_rate"] = (df_x["su"] / df_x["population"]) * 100_000
df_x["product_rate"] = (df_x["su_i"] / df_x["population"]) * 100_000
df_x["market_share"] = (df_x["su_i"] / df_x["su"]) * 100

# Baseline values
bl = df_x[df_x["year"] == BASELINE_YEAR].set_index("country_name")
df_x["baseline_share"] = df_x["country_name"].map(bl["market_share"])
df_x["baseline_product_rate"] = df_x["country_name"].map(bl["product_rate"])
df_x["baseline_usage_rate"] = df_x["country_name"].map(bl["usage_rate"])

# Shift-share decomposition
df_x["expected_product_rate"] = (df_x["baseline_share"] / 100) * df_x["usage_rate"]
df_x["total_change"] = df_x["product_rate"] - df_x["baseline_product_rate"]
df_x["market_effect"] = (df_x["usage_rate"] - df_x["baseline_usage_rate"]) * (df_x["baseline_share"] / 100)
df_x["competitive_effect"] = df_x["total_change"] - df_x["market_effect"]
df_x["share_retention"] = (df_x["market_share"] / df_x["baseline_share"]) * 100
df_x["competitive_effect_pct"] = (df_x["competitive_effect"] / df_x["baseline_product_rate"]) * 100

COLORS = {
    "FRANCE": "#1f77b4",
    "GERMANY": "#2ca02c",
    "GREECE": "#d62728",
    "SPAIN": "#9467bd",
    "UK": "#8c564b",
}

def spread_labels(positions, min_gap):
    sorted_idx = np.argsort(positions)
    pos = np.array(positions, dtype=float)
    for i in range(1, len(sorted_idx)):
        curr = sorted_idx[i]
        prev = sorted_idx[i - 1]
        if pos[curr] - pos[prev] < min_gap:
            pos[curr] = pos[prev] + min_gap
    return pos.tolist()

DPI = 150

# ── Chart 1: Share Retention Over Time ──
fig, ax = plt.subplots(figsize=(12, 7))
fig.patch.set_facecolor("white")
labels = []
for country_name, grp in df_x.groupby("country_name"):
    color = COLORS.get(country_name, "gray")
    valid = grp.dropna(subset=["share_retention"])
    ax.plot(valid["year"], valid["share_retention"], marker="o", color=color, linewidth=2.5, markersize=6)
    if not valid.empty:
        last = valid.iloc[-1]
        labels.append((country_name, last["year"], last["share_retention"], color))
yvals = spread_labels([l[2] for l in labels], min_gap=3)
for (name, x, y_orig, color), y_spread in zip(labels, yvals):
    ax.annotate(f"{name.title()} ({y_orig:.0f}%)", xy=(x, y_orig),
                xytext=(8, 0 if abs(y_spread - y_orig) < 1 else (y_spread - y_orig) * 2),
                textcoords="offset points", va="center", fontsize=11, fontweight="bold", color=color)
ax.axhline(100, color="black", linewidth=0.8, linestyle="--", alpha=0.5)
ax.set_title(f"Share Retention (% of {BASELINE_YEAR} Market Share Retained)", fontsize=14, fontweight="bold", pad=15)
ax.set_xlabel("Year", fontsize=12)
ax.set_ylabel("% of Baseline Share", fontsize=12)
ax.grid(True, alpha=0.2)
ax.spines[["top", "right"]].set_visible(False)
ax.set_xlim(2020.5, 2026.5)
plt.tight_layout()
fig.savefig("report_charts/01_share_retention.png", dpi=DPI, bbox_inches="tight")
plt.close()

# ── Chart 2: Competitive Effect Over Time ──
fig, ax = plt.subplots(figsize=(12, 7))
fig.patch.set_facecolor("white")
labels = []
for country_name, grp in df_x.groupby("country_name"):
    color = COLORS.get(country_name, "gray")
    valid = grp.dropna(subset=["competitive_effect_pct"])
    ax.plot(valid["year"], valid["competitive_effect_pct"], marker="o", color=color, linewidth=2.5, markersize=6)
    if not valid.empty:
        last = valid.iloc[-1]
        labels.append((country_name, last["year"], last["competitive_effect_pct"], color))
yvals = spread_labels([l[2] for l in labels], min_gap=3)
for (name, x, y_orig, color), y_spread in zip(labels, yvals):
    ax.annotate(f"{name.title()} ({y_orig:+.1f}%)", xy=(x, y_orig),
                xytext=(8, 0 if abs(y_spread - y_orig) < 1 else (y_spread - y_orig) * 2),
                textcoords="offset points", va="center", fontsize=11, fontweight="bold", color=color)
ax.axhline(0, color="black", linewidth=0.8, linestyle="--", alpha=0.5)
ax.set_title(f"Competitive Effect (% of {BASELINE_YEAR} Product Rate)", fontsize=14, fontweight="bold", pad=15)
ax.set_xlabel("Year", fontsize=12)
ax.set_ylabel("% Competitive Gain/Loss", fontsize=12)
ax.grid(True, alpha=0.2)
ax.spines[["top", "right"]].set_visible(False)
ax.set_xlim(2020.5, 2026.5)
plt.tight_layout()
fig.savefig("report_charts/02_competitive_effect.png", dpi=DPI, bbox_inches="tight")
plt.close()

# ── Chart 3: Waterfall Decomposition ──
last = df_x[df_x["year"] == 2025].set_index("country_name")
countries = last.index.tolist()
market_eff = last["market_effect"].values
comp_eff = last["competitive_effect"].values
x = np.arange(len(countries))
width = 0.35

fig, ax = plt.subplots(figsize=(12, 7))
fig.patch.set_facecolor("white")
bars1 = ax.bar(x - width/2, market_eff, width, label="Market Effect", color="#aec7e8", edgecolor="white")
bars2 = ax.bar(x + width/2, comp_eff, width, label="Competitive Effect",
               color=["#2ca02c" if v >= 0 else "#d62728" for v in comp_eff], edgecolor="white")
for bar in bars1:
    ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() - 200,
            f"{bar.get_height():,.0f}", ha="center", va="top", fontsize=9, fontweight="bold")
for bar in bars2:
    y = bar.get_height()
    va = "bottom" if y >= 0 else "top"
    offset = 100 if y >= 0 else -200
    ax.text(bar.get_x() + bar.get_width()/2, y + offset,
            f"{y:+,.0f}", ha="center", va=va, fontsize=9, fontweight="bold")
ax.set_xticks(x)
ax.set_xticklabels([c.title() for c in countries], fontsize=12)
ax.axhline(0, color="black", linewidth=0.5)
ax.set_title(f"Shift-Share Decomposition ({BASELINE_YEAR} \u2192 2025)", fontsize=14, fontweight="bold", pad=15)
ax.set_ylabel("Change in Rate per 100K", fontsize=12)
ax.legend(fontsize=11)
ax.grid(True, alpha=0.2, axis="y")
ax.spines[["top", "right"]].set_visible(False)
ax.set_ylim(bottom=-5200)
plt.tight_layout()
fig.savefig("report_charts/03_waterfall.png", dpi=DPI, bbox_inches="tight")
plt.close()

# ── Chart 4: Competitive Effect & 1% MS Value (side by side) ──
last_vol = df_x[df_x["year"] == 2025].set_index("country_name")
bl_vol = df_x[df_x["year"] == BASELINE_YEAR].set_index("country_name")

vol = pd.DataFrame(index=bl_vol.index)
vol["SU_i Baseline"] = bl_vol["su_i"]
vol["SU_i 2025"] = last_vol["su_i"]
vol["Expected (constant share)"] = (bl_vol["market_share"] / 100) * last_vol["su"]
vol["Market Effect (SU)"] = vol["Expected (constant share)"] - vol["SU_i Baseline"]
vol["Competitive Effect (SU)"] = vol["SU_i 2025"] - vol["Expected (constant share)"]
vol["1% MS = SUs"] = last_vol["su"] / 100
vol["Share Retention %"] = (last_vol["market_share"] / bl_vol["market_share"]) * 100

countries = vol.index.tolist()
comp_sus = vol["Competitive Effect (SU)"].values
one_pct = vol["1% MS = SUs"].values
bar_colors = [COLORS.get(c, "gray") for c in countries]
x = np.arange(len(countries))

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(18, 7))
fig.patch.set_facecolor("white")

bars = ax1.bar(x, comp_sus / 1000, color=bar_colors, edgecolor="white", width=0.6)
for i, bar in enumerate(bars):
    y = bar.get_height()
    va = "bottom" if y >= 0 else "top"
    offset = 8 if y >= 0 else -8
    ax1.text(bar.get_x() + bar.get_width()/2, y + offset,
             f"{comp_sus[i]:+,.0f}", ha="center", va=va, fontsize=10, fontweight="bold")
ax1.set_xticks(x)
ax1.set_xticklabels([c.title() for c in countries], fontsize=12)
ax1.axhline(0, color="black", linewidth=0.5)
ax1.set_title("Competitive Effect (Absolute SUs, thousands)", fontsize=13, fontweight="bold", pad=15)
ax1.set_ylabel("SUs (thousands)", fontsize=12)
ax1.grid(True, alpha=0.2, axis="y")
ax1.spines[["top", "right"]].set_visible(False)

bars2 = ax2.bar(x, one_pct / 1000, color=bar_colors, edgecolor="white", width=0.6)
for i, bar in enumerate(bars2):
    ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 2,
             f"{one_pct[i]:,.0f}", ha="center", va="bottom", fontsize=10, fontweight="bold")
ax2.set_xticks(x)
ax2.set_xticklabels([c.title() for c in countries], fontsize=12)
ax2.set_title("Value of 1% Market Share (SUs, 2025 market)", fontsize=13, fontweight="bold", pad=15)
ax2.set_ylabel("SUs (thousands)", fontsize=12)
ax2.grid(True, alpha=0.2, axis="y")
ax2.spines[["top", "right"]].set_visible(False)

plt.tight_layout()
fig.savefig("report_charts/04_volume_leverage.png", dpi=DPI, bbox_inches="tight")
plt.close()

# ── Chart 5: France Counterfactual Scenarios ──
france_actual = last_vol.loc["FRANCE", "su_i"]
france_market_only = vol.loc["FRANCE", "Expected (constant share)"]
france_su_25 = last_vol.loc["FRANCE", "su"]
france_bl_share = bl_vol.loc["FRANCE", "market_share"]
uk_retention = last_vol.loc["UK", "market_share"] / bl_vol.loc["UK", "market_share"]
france_vol_at_uk_retention = (france_bl_share * uk_retention / 100) * france_su_25
greece_retention = last_vol.loc["GREECE", "market_share"] / bl_vol.loc["GREECE", "market_share"]
france_vol_at_greece_retention = (france_bl_share * greece_retention / 100) * france_su_25

scenarios = {
    f"Actual ({vol.loc['FRANCE', 'Share Retention %']:.0f}%)": france_actual,
    f"Perfect defense (100%)": france_market_only,
    f"UK-like retention ({uk_retention*100:.0f}%)": france_vol_at_uk_retention,
    f"Greece-like retention ({greece_retention*100:.0f}%)": france_vol_at_greece_retention,
}

fig, ax = plt.subplots(figsize=(12, 7))
fig.patch.set_facecolor("white")
bars_x = np.arange(len(scenarios))
vals = list(scenarios.values())
labels_sc = list(scenarios.keys())
colors_sc = ["#1f77b4", "#aec7e8", "#d62728", "#ff9896"]
bars = ax.barh(bars_x, [v / 1_000_000 for v in vals], color=colors_sc, edgecolor="white", height=0.5)
for i, bar in enumerate(bars):
    w = bar.get_width()
    diff = vals[i] - france_actual
    diff_label = f"  {vals[i]/1_000_000:,.1f}M" if i == 0 else f"  {vals[i]/1_000_000:,.1f}M ({diff:+,.0f})"
    ax.text(w + 0.05, bar.get_y() + bar.get_height()/2, diff_label,
            va="center", fontsize=11, fontweight="bold")
ax.set_yticks(bars_x)
ax.set_yticklabels(labels_sc, fontsize=12)
ax.set_xlabel("Product SUs (millions)", fontsize=12)
ax.set_title("France 2025: Volume Under Different Retention Scenarios", fontsize=14, fontweight="bold", pad=15)
ax.grid(True, alpha=0.2, axis="x")
ax.spines[["top", "right"]].set_visible(False)
ax.set_xlim(0, max(vals) / 1_000_000 * 1.25)
ax.invert_yaxis()
plt.tight_layout()
fig.savefig("report_charts/05_france_counterfactual.png", dpi=DPI, bbox_inches="tight")
plt.close()

# ── Generate summary table as image ──
summary_data = pd.DataFrame({
    "Country": vol.index.str.title(),
    f"Share {BASELINE_YEAR} (%)": bl_vol["market_share"].values.round(1),
    "Share 2025 (%)": last_vol["market_share"].values.round(1),
    "Retention (%)": vol["Share Retention %"].values.round(0).astype(int),
    "Market Eff. (SU)": vol["Market Effect (SU)"].values,
    "Comp. Eff. (SU)": vol["Competitive Effect (SU)"].values,
    "1% MS (SU)": vol["1% MS = SUs"].values,
}).reset_index(drop=True)

fig, ax = plt.subplots(figsize=(14, 3.5))
fig.patch.set_facecolor("white")
ax.axis("off")

table = ax.table(
    cellText=[
        [row["Country"],
         f"{row[f'Share {BASELINE_YEAR} (%)']:.1f}%",
         f"{row['Share 2025 (%)']:.1f}%",
         f"{row['Retention (%)']:.0f}%",
         f"{row['Market Eff. (SU)']:+,.0f}",
         f"{row['Comp. Eff. (SU)']:+,.0f}",
         f"{row['1% MS (SU)']:,.0f}"]
        for _, row in summary_data.iterrows()
    ],
    colLabels=["Country", f"Share {BASELINE_YEAR}", "Share 2025", "Retention",
               "Market Effect (SU)", "Competitive Effect (SU)", "1% MS Value"],
    loc="center",
    cellLoc="center",
)
table.auto_set_font_size(False)
table.set_fontsize(11)
table.scale(1, 1.6)

# Style header
for j in range(len(summary_data.columns)):
    table[0, j].set_facecolor("#2c3e50")
    table[0, j].set_text_props(color="white", fontweight="bold")

# Color competitive effect cells
for i in range(len(summary_data)):
    val = summary_data.iloc[i]["Comp. Eff. (SU)"]
    cell = table[i + 1, 5]
    if val > 0:
        cell.set_text_props(color="#2ca02c", fontweight="bold")
    else:
        cell.set_text_props(color="#d62728", fontweight="bold")

ax.set_title("Summary: Shift-Share Decomposition (2021 → 2025)", fontsize=14, fontweight="bold", pad=20)
plt.tight_layout()
fig.savefig("report_charts/06_summary_table.png", dpi=DPI, bbox_inches="tight")
plt.close()

print("All charts saved to report_charts/")
print("Now convert the report to PDF:")
print("  pandoc ShiftShareReport.md -o ShiftShareReport.pdf --pdf-engine=xelatex -V geometry:margin=1in")
