import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_pdf import PdfPages

BASELINE_YEAR = 2019
XLIM = (2018.5, 2025.5)

df = pd.read_csv("df_x.csv")
df = df[df["country_name"] != "ITALY"]
df = df.sort_values(["country_name", "year"])

# Rates per 100K
df["usage_rate"] = (df["su"] / df["population"]) * 100_000
df["product_rate"] = (df["su_i"] / df["population"]) * 100_000
df["market_share"] = (df["su_i"] / df["su"]) * 100

# Baseline values (2019)
bl = df[df["year"] == BASELINE_YEAR].set_index("country_name")
df["baseline_share"] = df["country_name"].map(bl["market_share"])
df["baseline_product_rate"] = df["country_name"].map(bl["product_rate"])
df["baseline_usage_rate"] = df["country_name"].map(bl["usage_rate"])

# Shift-share decomposition
df["total_change"] = df["product_rate"] - df["baseline_product_rate"]
df["market_effect"] = (df["usage_rate"] - df["baseline_usage_rate"]) * (df["baseline_share"] / 100)
df["competitive_effect"] = df["total_change"] - df["market_effect"]

# Share retention indexed to 100 at baseline
df["share_retention"] = (df["market_share"] / df["baseline_share"]) * 100

# Competitive effect as % of baseline product rate
df["competitive_effect_pct"] = (df["competitive_effect"] / df["baseline_product_rate"]) * 100

# --- Style ---
HIGHLIGHT = "#1f77b4"
GRAY = "#b0b0b0"
LIGHT_BLUE = "#aec7e8"
LIGHT_GRAY = "#d9d9d9"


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


last = df[df["year"] == 2025].set_index("country_name")
bl_vol = df[df["year"] == BASELINE_YEAR].set_index("country_name")

with PdfPages("ShiftShareReport2.2.pdf") as pdf:

    # =====================================================================
    # Page 1: Share Retention Over Time
    # =====================================================================
    fig, ax = plt.subplots(figsize=(12, 7))
    fig.patch.set_facecolor("white")

    labels = []
    for country_name, grp in df.groupby("country_name"):
        color = color_for(country_name)
        zorder = 10 if country_name == "FRANCE" else 2
        lw = 2.5 if country_name == "FRANCE" else 1.8
        ms = 6 if country_name == "FRANCE" else 4
        ax.plot(grp["year"], grp["share_retention"],
                marker="o", color=color, linewidth=lw, markersize=ms, zorder=zorder)
        last_row = grp.iloc[-1]
        labels.append((country_name, last_row["year"], last_row["share_retention"], color))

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
    ax.set_title(f"Share Retention (Indexed to 100 at {BASELINE_YEAR})",
                 fontsize=14, fontweight="bold", pad=15)
    ax.set_xlabel("Year", fontsize=12)
    ax.set_ylabel("Index (100 = Baseline Share)", fontsize=12)
    ax.grid(True, alpha=0.2)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_xlim(*XLIM)
    plt.tight_layout()
    pdf.savefig(fig); plt.close(fig)

    # =====================================================================
    # Page 2: Competitive Effect Over Time
    # =====================================================================
    fig, ax = plt.subplots(figsize=(12, 7))
    fig.patch.set_facecolor("white")

    labels = []
    for country_name, grp in df.groupby("country_name"):
        color = color_for(country_name)
        zorder = 10 if country_name == "FRANCE" else 2
        lw = 2.5 if country_name == "FRANCE" else 1.8
        ms = 6 if country_name == "FRANCE" else 4
        ax.plot(grp["year"], grp["competitive_effect_pct"],
                marker="o", color=color, linewidth=lw, markersize=ms, zorder=zorder)
        last_row = grp.iloc[-1]
        labels.append((country_name, last_row["year"], last_row["competitive_effect_pct"], color))

    yvals = spread_labels([l[2] for l in labels], min_gap=3)
    for (name, x, y_orig, color), y_spread in zip(labels, yvals):
        ax.annotate(
            f"{name.title()} ({y_orig:+.1f}%)",
            xy=(x, y_orig),
            xytext=(8, 0 if abs(y_spread - y_orig) < 1 else (y_spread - y_orig) * 2),
            textcoords="offset points", va="center",
            fontsize=11, fontweight="bold", color=color,
        )

    ax.axhline(0, color="black", linewidth=0.8, linestyle="--", alpha=0.5)
    ax.set_title(f"Competitive Effect (% of {BASELINE_YEAR} Product Rate)",
                 fontsize=14, fontweight="bold", pad=15)
    ax.set_xlabel("Year", fontsize=12)
    ax.set_ylabel("% Competitive Gain/Loss", fontsize=12)
    ax.grid(True, alpha=0.2)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_xlim(*XLIM)
    plt.tight_layout()
    pdf.savefig(fig); plt.close(fig)

    # =====================================================================
    # Page 3: Shift-Share Decomposition (2019 → 2025)
    # =====================================================================
    countries = last.index.tolist()
    market_eff = last["market_effect"].values
    comp_eff = last["competitive_effect"].values
    x_pos = np.arange(len(countries))
    width = 0.35

    fig, ax = plt.subplots(figsize=(12, 7))
    fig.patch.set_facecolor("white")

    # Market effect bars: light blue for France, light gray for others
    me_colors = [LIGHT_BLUE if c == "FRANCE" else LIGHT_GRAY for c in countries]
    # Competitive effect bars: highlight blue for France, gray for others
    ce_colors = [HIGHLIGHT if c == "FRANCE" else GRAY for c in countries]

    bars1 = ax.bar(x_pos - width / 2, market_eff, width, label="Market Effect",
                   color=me_colors, edgecolor="white")
    bars2 = ax.bar(x_pos + width / 2, comp_eff, width, label="Competitive Effect",
                   color=ce_colors, edgecolor="white")

    for bar in bars1:
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() - 200,
                f"{bar.get_height():,.0f}", ha="center", va="top", fontsize=9, fontweight="bold")
    for bar in bars2:
        y = bar.get_height()
        va = "bottom" if y >= 0 else "top"
        offset = 100 if y >= 0 else -200
        ax.text(bar.get_x() + bar.get_width() / 2, y + offset,
                f"{y:+,.0f}", ha="center", va=va, fontsize=9, fontweight="bold")

    ax.set_xticks(x_pos)
    ax.set_xticklabels([c.title() for c in countries], fontsize=12)
    ax.axhline(0, color="black", linewidth=0.5)
    ax.set_title(f"Shift-Share Decomposition ({BASELINE_YEAR} \u2192 2025)",
                 fontsize=14, fontweight="bold", pad=15)
    ax.set_ylabel("Change in Rate per 100K", fontsize=12)
    ax.legend(fontsize=11)
    ax.grid(True, alpha=0.2, axis="y")
    ax.spines[["top", "right"]].set_visible(False)
    plt.tight_layout()
    pdf.savefig(fig); plt.close(fig)

    # =====================================================================
    # Page 4: Volume Leverage (two panels)
    # =====================================================================
    vol = pd.DataFrame(index=bl_vol.index)
    vol["SU_i Baseline"] = bl_vol["su_i"]
    vol["SU_i 2025"] = last["su_i"]
    vol["Expected (constant share)"] = (bl_vol["market_share"] / 100) * last["su"]
    vol["Competitive Effect (SU)"] = vol["SU_i 2025"] - vol["Expected (constant share)"]
    vol["1% MS = SUs"] = last["su"] / 100

    countries_v = vol.index.tolist()
    x_pos = np.arange(len(countries_v))
    bar_colors_v = [color_for(c) for c in countries_v]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(18, 7))
    fig.patch.set_facecolor("white")

    # Left: Competitive effect in absolute SUs
    comp_sus = vol["Competitive Effect (SU)"].values
    bars = ax1.bar(x_pos, comp_sus / 1000, color=bar_colors_v, edgecolor="white", width=0.6)
    for i, bar in enumerate(bars):
        y = bar.get_height()
        va = "bottom" if y >= 0 else "top"
        offset = 8 if y >= 0 else -8
        ax1.text(bar.get_x() + bar.get_width() / 2, y + offset,
                 f"{comp_sus[i]:+,.0f}", ha="center", va=va, fontsize=10, fontweight="bold")

    ax1.set_xticks(x_pos)
    ax1.set_xticklabels([c.title() for c in countries_v], fontsize=12)
    ax1.axhline(0, color="black", linewidth=0.5)
    ax1.set_title("Competitive Effect (Absolute SUs, thousands)",
                  fontsize=13, fontweight="bold", pad=15)
    ax1.set_ylabel("SUs (thousands)", fontsize=12)
    ax1.grid(True, alpha=0.2, axis="y")
    ax1.spines[["top", "right"]].set_visible(False)

    # Right: Value of 1% market share
    one_pct = vol["1% MS = SUs"].values
    bars2 = ax2.bar(x_pos, one_pct / 1000, color=bar_colors_v, edgecolor="white", width=0.6)
    for i, bar in enumerate(bars2):
        ax2.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 2,
                 f"{one_pct[i]:,.0f}", ha="center", va="bottom", fontsize=10, fontweight="bold")

    ax2.set_xticks(x_pos)
    ax2.set_xticklabels([c.title() for c in countries_v], fontsize=12)
    ax2.set_title("Value of 1% Market Share (SUs, 2025 market)",
                  fontsize=13, fontweight="bold", pad=15)
    ax2.set_ylabel("SUs (thousands)", fontsize=12)
    ax2.grid(True, alpha=0.2, axis="y")
    ax2.spines[["top", "right"]].set_visible(False)

    plt.tight_layout()
    pdf.savefig(fig); plt.close(fig)

    # =====================================================================
    # Page 5: Summary Table
    # =====================================================================
    last_copy = df[df["year"] == 2025].copy()
    summary = last_copy[["country_name", "baseline_share", "market_share",
                          "share_retention", "market_effect", "competitive_effect",
                          "competitive_effect_pct"]].copy()
    summary.columns = ["Country", f"Share {BASELINE_YEAR} %", "Share 2025 %",
                        "Share Retention", "Market Effect", "Competitive Effect",
                        "Comp. Effect %"]
    summary = summary.sort_values("Comp. Effect %", ascending=False).reset_index(drop=True)
    summary = summary.round(1)

    fig, ax = plt.subplots(figsize=(14, 4))
    fig.patch.set_facecolor("white")
    ax.axis("off")

    col_labels = summary.columns.tolist()
    cell_text = []
    for _, row in summary.iterrows():
        cell_text.append([
            row["Country"].title(),
            f"{row[f'Share {BASELINE_YEAR} %']:.1f}",
            f"{row['Share 2025 %']:.1f}",
            f"{row['Share Retention']:.0f}",
            f"{row['Market Effect']:+,.0f}",
            f"{row['Competitive Effect']:+,.0f}",
            f"{row['Comp. Effect %']:+.1f}%",
        ])

    table = ax.table(cellText=cell_text, colLabels=col_labels, loc="center",
                     cellLoc="center")
    table.auto_set_font_size(False)
    table.set_fontsize(11)
    table.scale(1, 1.6)

    # Style header
    for j in range(len(col_labels)):
        table[0, j].set_facecolor("#4472c4")
        table[0, j].set_text_props(color="white", fontweight="bold")

    # Highlight France row
    for i, (_, row) in enumerate(summary.iterrows()):
        bg = "#dce6f1" if row["Country"] == "FRANCE" else "white"
        for j in range(len(col_labels)):
            table[i + 1, j].set_facecolor(bg)

    ax.set_title(f"Summary Table ({BASELINE_YEAR} \u2192 2025)",
                 fontsize=14, fontweight="bold", pad=20)
    plt.tight_layout()
    pdf.savefig(fig); plt.close(fig)

    # =====================================================================
    # Page 6: France Counterfactual
    # =====================================================================
    france_actual = last.loc["FRANCE", "su_i"]
    france_su_25 = last.loc["FRANCE", "su"]
    france_bl_share = bl_vol.loc["FRANCE", "market_share"]
    france_constant = (france_bl_share / 100) * france_su_25

    uk_retention = last.loc["UK", "market_share"] / bl_vol.loc["UK", "market_share"]
    canada_retention = last.loc["CANADA", "market_share"] / bl_vol.loc["CANADA", "market_share"]

    france_vol_at_canada = (france_bl_share * canada_retention / 100) * france_su_25
    france_vol_at_uk = (france_bl_share * uk_retention / 100) * france_su_25

    france_retention = last.loc["FRANCE", "market_share"] / bl_vol.loc["FRANCE", "market_share"]

    scenarios = {
        f"Actual ({france_retention * 100:.0f}%)": france_actual,
        "Constant share (100%)": france_constant,
        f"Canada-like ({canada_retention * 100:.0f}%)": france_vol_at_canada,
        f"UK-like ({uk_retention * 100:.0f}%)": france_vol_at_uk,
    }

    fig, ax = plt.subplots(figsize=(12, 7))
    fig.patch.set_facecolor("white")

    bars_x = np.arange(len(scenarios))
    vals = list(scenarios.values())
    labels_sc = list(scenarios.keys())

    colors_sc = [HIGHLIGHT, LIGHT_BLUE, LIGHT_GRAY, GRAY]
    bars = ax.barh(bars_x, [v / 1_000_000 for v in vals],
                   color=colors_sc, edgecolor="white", height=0.5)

    for i, bar in enumerate(bars):
        w = bar.get_width()
        diff = vals[i] - france_actual
        diff_label = (f"  {vals[i] / 1_000_000:,.1f}M" if i == 0
                      else f"  {vals[i] / 1_000_000:,.1f}M ({diff:+,.0f})")
        ax.text(w + 0.05, bar.get_y() + bar.get_height() / 2, diff_label,
                va="center", fontsize=11, fontweight="bold")

    ax.set_yticks(bars_x)
    ax.set_yticklabels(labels_sc, fontsize=12)
    ax.set_xlabel("Product SUs (millions)", fontsize=12)
    ax.set_title("France 2025: Estimated Volume at Different Retention Levels",
                 fontsize=14, fontweight="bold", pad=15)
    ax.grid(True, alpha=0.2, axis="x")
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_xlim(0, max(vals) / 1_000_000 * 1.25)
    ax.invert_yaxis()
    plt.tight_layout()
    pdf.savefig(fig); plt.close(fig)

print("Saved ShiftShareReport2.2.pdf")
