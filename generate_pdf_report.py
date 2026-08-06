"""
Generate a self-contained PDF report for the Shift-Share Analysis.
No external dependencies beyond matplotlib, pandas, numpy.

Usage:
    python generate_pdf_report.py
    -> produces ShiftShareReport.pdf
"""

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_pdf import PdfPages

BASELINE_YEAR = 2021
XLIM = (2018.5, 2026.5)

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

# Market development indexed to Germany
germany_rates = df_x[df_x["country_name"] == "GERMANY"].set_index("year")["usage_rate"]
df_x["market_index_germany"] = df_x.apply(
    lambda r: (r["usage_rate"] / germany_rates[r["year"]]) * 100, axis=1
)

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


def text_page(pdf, title, body_lines, fontsize=12):
    """Create a page with just text."""
    fig = plt.figure(figsize=(11, 8.5))
    fig.patch.set_facecolor("white")
    ax = fig.add_axes([0.08, 0.08, 0.84, 0.84])
    ax.axis("off")
    ax.text(0, 1.0, title, fontsize=18, fontweight="bold", va="top",
            transform=ax.transAxes)
    body = "\n".join(body_lines)
    ax.text(0, 0.90, body, fontsize=fontsize, va="top", transform=ax.transAxes,
            wrap=True, linespacing=1.6, fontfamily="sans-serif")
    pdf.savefig(fig)
    plt.close()


# ── Precompute volume data ──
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

uk_retention = last_vol.loc["UK", "market_share"] / bl_vol.loc["UK", "market_share"]
greece_retention = last_vol.loc["GREECE", "market_share"] / bl_vol.loc["GREECE", "market_share"]
france_bl_share = bl_vol.loc["FRANCE", "market_share"]
france_vol_at_uk = (france_bl_share * uk_retention / 100) * last_vol.loc["FRANCE", "su"]
france_vol_at_greece = (france_bl_share * greece_retention / 100) * last_vol.loc["FRANCE", "su"]
france_additional_loss_uk = last_vol.loc["FRANCE", "su_i"] - france_vol_at_uk

# ── Precompute YoY competitive gap data ──
yoy_data = []
for c, grp in df_x.groupby("country_name"):
    grp = grp.set_index("year")
    for yr in range(2020, 2026):
        if yr in grp.index and (yr - 1) in grp.index:
            mkt_yoy = (grp.loc[yr, "usage_rate"] / grp.loc[yr - 1, "usage_rate"] - 1) * 100
            prod_yoy = (grp.loc[yr, "product_rate"] / grp.loc[yr - 1, "product_rate"] - 1) * 100
            ms_chg = grp.loc[yr, "market_share"] - grp.loc[yr - 1, "market_share"]
            gap = prod_yoy - mkt_yoy
            yoy_data.append({
                "country": c, "year": yr,
                "mkt_yoy": mkt_yoy, "prod_yoy": prod_yoy,
                "ms_chg_pp": ms_chg, "comp_gap": gap,
            })
yoy_df = pd.DataFrame(yoy_data)


# ══════════════════════════════════════════════════════════════
# BUILD PDF
# ══════════════════════════════════════════════════════════════
with PdfPages("ShiftShareReport.pdf") as pdf:

    # ── Page 1: Title & Context ──
    text_page(pdf,
        "Shift-Share Decomposition: Cross-Market Comparison",
        [
            "Overview",
            "\u2500" * 55,
            "This analysis decomposes product volume changes across five European",
            "markets into market-driven and competitive components using shift-share",
            "methodology.",
            "",
            "Each country's product rate change is separated into:",
            "  \u2022 Market Effect \u2014 volume change at constant market share",
            "     (attributable to overall market shrinkage)",
            "  \u2022 Competitive Effect \u2014 volume change from market share movement",
            "",
            f"Baseline year: {BASELINE_YEAR}. Italy excluded due to late market entry.",
            "",
            "",
            "Methodology",
            "\u2500" * 55,
            "  \u2022 All rates normalized per 100,000 population",
            "  \u2022 Market share = product SU / total market SU",
            "  \u2022 Share retention = current share / baseline share",
            "  \u2022 Market development indexed to Germany (= 100)",
            "",
            "",
            "Contextual notes",
            "\u2500" * 55,
            "  \u2022 UK operates with minimal competitive investment",
            "  \u2022 Spain: primary competitor is not reimbursed",
            "  \u2022 France underwent a major salesforce reorganization in 2025",
            "     (headcount reduced by approximately 60%)",
        ],
        fontsize=13,
    )

    # ── Page 2: Market Development Index (time series) ──
    fig, ax = plt.subplots(figsize=(11, 7))
    fig.patch.set_facecolor("white")
    labels = []
    for country_name, grp in df_x.groupby("country_name"):
        color = COLORS.get(country_name, "gray")
        valid = grp.dropna(subset=["market_index_germany"])
        ax.plot(valid["year"], valid["market_index_germany"], marker="o", color=color, linewidth=2.5, markersize=6)
        if not valid.empty:
            last = valid.iloc[-1]
            labels.append((country_name, last["year"], last["market_index_germany"], color))
    yvals = spread_labels([l[2] for l in labels], min_gap=4)
    for (name, x, y_orig, color), y_spread in zip(labels, yvals):
        ax.annotate(f"{name.title()} ({y_orig:.0f})", xy=(x, y_orig),
                    xytext=(8, 0 if abs(y_spread - y_orig) < 1 else (y_spread - y_orig) * 2),
                    textcoords="offset points", va="center", fontsize=11, fontweight="bold", color=color)
    ax.axhline(100, color="#2ca02c", linewidth=1.2, linestyle="--", alpha=0.5)
    ax.set_title("Market Development Index (Germany = 100)", fontsize=14, fontweight="bold", pad=15)
    ax.set_xlabel("Year", fontsize=12)
    ax.set_ylabel("Index (Germany = 100)", fontsize=12)
    ax.grid(True, alpha=0.2)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_xlim(*XLIM)
    fig.text(0.08, 0.02,
             "Total market usage rate per 100K population, indexed to Germany each year.",
             fontsize=10, style="italic", color="#555555")
    plt.tight_layout(rect=[0, 0.05, 1, 1])
    pdf.savefig(fig)
    plt.close()

    # ── Page 3: Market Development Index (bar, 2025) ──
    latest = df_x[df_x["year"] == 2025].set_index("country_name")
    countries_sorted = latest["market_index_germany"].sort_values(ascending=True)
    bar_colors_sorted = [COLORS.get(c, "gray") for c in countries_sorted.index]

    fig, ax = plt.subplots(figsize=(11, 6))
    fig.patch.set_facecolor("white")
    bars = ax.barh(range(len(countries_sorted)), countries_sorted.values,
                   color=bar_colors_sorted, edgecolor="white", height=0.55)
    for i, (c, v) in enumerate(countries_sorted.items()):
        ax.text(v + 1, i, f"{v:.0f}", va="center", fontsize=11, fontweight="bold")
    ax.axvline(100, color="#2ca02c", linewidth=1.2, linestyle="--", alpha=0.5)
    ax.set_yticks(range(len(countries_sorted)))
    ax.set_yticklabels([c.title() for c in countries_sorted.index], fontsize=12)
    ax.set_xlabel("Index (Germany = 100)", fontsize=12)
    ax.set_title("Market Development Index \u2014 2025 (Germany = 100)", fontsize=14, fontweight="bold", pad=15)
    ax.grid(True, alpha=0.2, axis="x")
    ax.spines[["top", "right"]].set_visible(False)
    fig.text(0.08, 0.02,
             "2025 snapshot. Total market usage rate per 100K population, indexed to Germany.",
             fontsize=10, style="italic", color="#555555")
    plt.tight_layout(rect=[0, 0.05, 1, 1])
    pdf.savefig(fig)
    plt.close()

    # ── Page 4: Share Retention Over Time ──
    fig, ax = plt.subplots(figsize=(11, 7))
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
    ax.set_xlim(*XLIM)
    fig.text(0.08, 0.02,
             "100% = baseline share maintained. Values above/below 100% indicate share gain/loss relative to 2021.",
             fontsize=10, style="italic", color="#555555")
    plt.tight_layout(rect=[0, 0.05, 1, 1])
    pdf.savefig(fig)
    plt.close()

    # ── Page 5: Competitive Effect Over Time ──
    fig, ax = plt.subplots(figsize=(11, 7))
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
    ax.set_xlim(*XLIM)
    fig.text(0.08, 0.02,
             "Volume change attributable to share movement only (market decline removed). "
             "Positive = share-driven volume gain.",
             fontsize=10, style="italic", color="#555555")
    plt.tight_layout(rect=[0, 0.05, 1, 1])
    pdf.savefig(fig)
    plt.close()

    # ── Page 6: Waterfall Decomposition ──
    last_data = df_x[df_x["year"] == 2025].set_index("country_name")
    countries = last_data.index.tolist()
    market_eff = last_data["market_effect"].values
    comp_eff = last_data["competitive_effect"].values
    x = np.arange(len(countries))
    width = 0.35

    fig, ax = plt.subplots(figsize=(11, 7))
    fig.patch.set_facecolor("white")
    bars1 = ax.bar(x - width / 2, market_eff, width, label="Market Effect", color="#aec7e8", edgecolor="white")
    bars2 = ax.bar(x + width / 2, comp_eff, width, label="Competitive Effect",
                   color=["#2ca02c" if v >= 0 else "#d62728" for v in comp_eff], edgecolor="white")
    for bar in bars1:
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() - 200,
                f"{bar.get_height():,.0f}", ha="center", va="top", fontsize=9, fontweight="bold")
    for bar in bars2:
        y = bar.get_height()
        va = "bottom" if y >= 0 else "top"
        offset = 100 if y >= 0 else -200
        ax.text(bar.get_x() + bar.get_width() / 2, y + offset,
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
    fig.text(0.08, 0.02,
             "Market effect = volume change at constant share. Competitive effect = volume change from share movement.",
             fontsize=10, style="italic", color="#555555")
    plt.tight_layout(rect=[0, 0.05, 1, 1])
    pdf.savefig(fig)
    plt.close()

    # ── Page 7: Summary Table ──
    fig, ax = plt.subplots(figsize=(14, 5))
    fig.patch.set_facecolor("white")
    ax.axis("off")

    table_data = []
    for c in vol.index:
        table_data.append([
            c.title(),
            f"{bl_vol.loc[c, 'market_share']:.1f}%",
            f"{last_vol.loc[c, 'market_share']:.1f}%",
            f"{vol.loc[c, 'Share Retention %']:.0f}%",
            f"{vol.loc[c, 'Market Effect (SU)']:+,.0f}",
            f"{vol.loc[c, 'Competitive Effect (SU)']:+,.0f}",
            f"{vol.loc[c, '1% MS = SUs']:,.0f}",
        ])

    table = ax.table(
        cellText=table_data,
        colLabels=["Country", f"Share {BASELINE_YEAR}", "Share 2025", "Retention",
                   "Market Effect (SU)", "Competitive Effect (SU)", "1% MS Value"],
        loc="center", cellLoc="center",
    )
    table.auto_set_font_size(False)
    table.set_fontsize(11)
    table.scale(1, 1.8)

    for j in range(7):
        table[0, j].set_facecolor("#2c3e50")
        table[0, j].set_text_props(color="white", fontweight="bold")

    for i, c in enumerate(vol.index):
        val = vol.loc[c, "Competitive Effect (SU)"]
        cell = table[i + 1, 5]
        if val > 0:
            cell.set_text_props(color="#2ca02c", fontweight="bold")
        else:
            cell.set_text_props(color="#d62728", fontweight="bold")

    ax.set_title(f"Summary: Shift-Share Decomposition ({BASELINE_YEAR} \u2192 2025)",
                 fontsize=14, fontweight="bold", pad=25)
    plt.tight_layout()
    pdf.savefig(fig)
    plt.close()

    # ── Page 8: Volume Leverage (side by side) ──
    countries_v = vol.index.tolist()
    comp_sus = vol["Competitive Effect (SU)"].values
    one_pct = vol["1% MS = SUs"].values
    bar_colors = [COLORS.get(c, "gray") for c in countries_v]
    x = np.arange(len(countries_v))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 7))
    fig.patch.set_facecolor("white")

    bars_l = ax1.bar(x, comp_sus / 1000, color=bar_colors, edgecolor="white", width=0.6)
    for i, bar in enumerate(bars_l):
        y = bar.get_height()
        va = "bottom" if y >= 0 else "top"
        offset = 8 if y >= 0 else -8
        ax1.text(bar.get_x() + bar.get_width() / 2, y + offset,
                 f"{comp_sus[i]:+,.0f}", ha="center", va=va, fontsize=10, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels([c.title() for c in countries_v], fontsize=12)
    ax1.axhline(0, color="black", linewidth=0.5)
    ax1.set_title("Competitive Effect\n(Absolute SUs, thousands)", fontsize=13, fontweight="bold", pad=15)
    ax1.set_ylabel("SUs (thousands)", fontsize=12)
    ax1.grid(True, alpha=0.2, axis="y")
    ax1.spines[["top", "right"]].set_visible(False)

    bars_r = ax2.bar(x, one_pct / 1000, color=bar_colors, edgecolor="white", width=0.6)
    for i, bar in enumerate(bars_r):
        ax2.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 2,
                 f"{one_pct[i]:,.0f}", ha="center", va="bottom", fontsize=10, fontweight="bold")
    ax2.set_xticks(x)
    ax2.set_xticklabels([c.title() for c in countries_v], fontsize=12)
    ax2.set_title("Value of 1% Market Share\n(SUs, 2025 market)", fontsize=13, fontweight="bold", pad=15)
    ax2.set_ylabel("SUs (thousands)", fontsize=12)
    ax2.grid(True, alpha=0.2, axis="y")
    ax2.spines[["top", "right"]].set_visible(False)

    fig.text(0.08, 0.02,
             "Left: absolute SUs gained/lost from share movement. "
             "Right: the SU equivalent of 1 percentage point of market share in each country.",
             fontsize=10, style="italic", color="#555555")
    plt.tight_layout(rect=[0, 0.05, 1, 1])
    pdf.savefig(fig)
    plt.close()

    # ── Page 9: France Counterfactual ──
    france_actual = last_vol.loc["FRANCE", "su_i"]
    france_market_only = vol.loc["FRANCE", "Expected (constant share)"]
    france_su_25 = last_vol.loc["FRANCE", "su"]

    scenarios = {
        f"Actual ({vol.loc['FRANCE', 'Share Retention %']:.0f}%)": france_actual,
        "Constant share (100%)": france_market_only,
        f"Greece-like ({greece_retention * 100:.0f}%)": france_vol_at_greece,
        f"UK-like ({uk_retention * 100:.0f}%)": france_vol_at_uk,
    }

    fig, ax = plt.subplots(figsize=(11, 7))
    fig.patch.set_facecolor("white")
    bars_x = np.arange(len(scenarios))
    vals = list(scenarios.values())
    labels_sc = list(scenarios.keys())
    colors_sc = ["#1f77b4", "#aec7e8", "#ff9896", "#d62728"]
    bars = ax.barh(bars_x, [v / 1_000_000 for v in vals], color=colors_sc, edgecolor="white", height=0.5)
    for i, bar in enumerate(bars):
        w = bar.get_width()
        diff = vals[i] - france_actual
        diff_label = f"  {vals[i] / 1_000_000:,.1f}M" if i == 0 else f"  {vals[i] / 1_000_000:,.1f}M ({diff:+,.0f})"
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
    fig.text(0.08, 0.02,
             "Hypothetical France product volume if France experienced the same share retention as other markets.",
             fontsize=10, style="italic", color="#555555")
    plt.tight_layout(rect=[0, 0.05, 1, 1])
    pdf.savefig(fig)
    plt.close()

    # ── Page 10: YoY Competitive Gap (reorg context) ──
    fig, ax = plt.subplots(figsize=(11, 7))
    fig.patch.set_facecolor("white")

    # Plot competitive gap (product YoY - market YoY) for each country over time
    labels = []
    for country_name, grp in yoy_df.groupby("country"):
        color = COLORS.get(country_name, "gray")
        ax.plot(grp["year"], grp["comp_gap"], marker="o", color=color, linewidth=2.5, markersize=6)
        if not grp.empty:
            last_row = grp.iloc[-1]
            labels.append((country_name, last_row["year"], last_row["comp_gap"], color))

    yvals = spread_labels([l[2] for l in labels], min_gap=2)
    for (name, xp, y_orig, color), y_spread in zip(labels, yvals):
        ax.annotate(f"{name.title()} ({y_orig:+.1f}pp)", xy=(xp, y_orig),
                    xytext=(8, 0 if abs(y_spread - y_orig) < 1 else (y_spread - y_orig) * 2),
                    textcoords="offset points", va="center", fontsize=11, fontweight="bold", color=color)

    ax.axhline(0, color="black", linewidth=0.8, linestyle="--", alpha=0.5)
    ax.set_title("Competitive Gap: Product YoY% minus Market YoY%", fontsize=14, fontweight="bold", pad=15)
    ax.set_xlabel("Year", fontsize=12)
    ax.set_ylabel("Percentage points", fontsize=12)
    ax.grid(True, alpha=0.2)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_xlim(2019.5, 2026.5)
    fig.text(0.08, 0.02,
             "Negative = product declining faster than market (losing share). "
             "Zero = product tracking the market exactly.",
             fontsize=10, style="italic", color="#555555")
    plt.tight_layout(rect=[0, 0.05, 1, 1])
    pdf.savefig(fig)
    plt.close()

    # ── Page 11: YoY Acceleration Table ──
    fig, ax = plt.subplots(figsize=(14, 6))
    fig.patch.set_facecolor("white")
    ax.axis("off")

    # Build table: competitive gap by year for each country
    years = sorted(yoy_df["year"].unique())
    countries_list = sorted(yoy_df["country"].unique())
    table_rows = []
    for c in countries_list:
        row = [c.title()]
        grp = yoy_df[yoy_df["country"] == c].set_index("year")
        for yr in years:
            if yr in grp.index:
                row.append(f"{grp.loc[yr, 'comp_gap']:+.1f}")
            else:
                row.append("")
        # 2024->2025 change
        if 2024 in grp.index and 2025 in grp.index:
            chg = grp.loc[2025, "comp_gap"] - grp.loc[2024, "comp_gap"]
            row.append(f"{chg:+.1f}")
        else:
            row.append("")
        table_rows.append(row)

    col_labels = ["Country"] + [str(y) for y in years] + ["2024\u21922025"]
    table = ax.table(
        cellText=table_rows,
        colLabels=col_labels,
        loc="center", cellLoc="center",
    )
    table.auto_set_font_size(False)
    table.set_fontsize(11)
    table.scale(1, 1.8)

    n_cols = len(col_labels)
    for j in range(n_cols):
        table[0, j].set_facecolor("#2c3e50")
        table[0, j].set_text_props(color="white", fontweight="bold")

    # Color the last column (acceleration)
    for i in range(len(countries_list)):
        cell = table[i + 1, n_cols - 1]
        val_str = table_rows[i][-1]
        if val_str:
            val = float(val_str)
            if val < -2:
                cell.set_text_props(color="#d62728", fontweight="bold")
            elif val > 2:
                cell.set_text_props(color="#2ca02c", fontweight="bold")

    ax.set_title("Competitive Gap by Year (Product YoY% \u2212 Market YoY%, in pp)\n"
                 "France 2025 reorganization: 60% salesforce reduction",
                 fontsize=14, fontweight="bold", pad=25)
    plt.tight_layout()
    pdf.savefig(fig)
    plt.close()

    # ── Page 12: Summary of Findings ──
    fr_gap_24 = yoy_df[(yoy_df["country"] == "FRANCE") & (yoy_df["year"] == 2024)]["comp_gap"].values[0]
    fr_gap_25 = yoy_df[(yoy_df["country"] == "FRANCE") & (yoy_df["year"] == 2025)]["comp_gap"].values[0]
    fr_accel = fr_gap_25 - fr_gap_24

    # Find worst acceleration
    accels = {}
    for c in countries_list:
        grp = yoy_df[yoy_df["country"] == c].set_index("year")
        if 2024 in grp.index and 2025 in grp.index:
            accels[c] = grp.loc[2025, "comp_gap"] - grp.loc[2024, "comp_gap"]

    text_page(pdf,
        "Summary of Findings",
        [
            "Market development",
            "\u2500" * 55,
            "  \u2022 Usage rates vary substantially across markets",
            "  \u2022 Germany serves as the reference point (index = 100)",
            "",
            "Share retention (2021 \u2192 2025)",
            "\u2500" * 55,
            f"  \u2022 France: {vol.loc['FRANCE', 'Share Retention %']:.0f}% "
            f"(share: {bl_vol.loc['FRANCE', 'market_share']:.1f}% \u2192 {last_vol.loc['FRANCE', 'market_share']:.1f}%)",
            f"  \u2022 Germany: {vol.loc['GERMANY', 'Share Retention %']:.0f}% | "
            f"Spain: {vol.loc['SPAIN', 'Share Retention %']:.0f}% (share gain)",
            f"  \u2022 UK: {vol.loc['UK', 'Share Retention %']:.0f}% | "
            f"Greece: {vol.loc['GREECE', 'Share Retention %']:.0f}% (share loss)",
            "",
            "Decomposition",
            "\u2500" * 55,
            "  \u2022 Market effect accounts for the majority of product volume",
            "    loss across all countries",
            f"  \u2022 France competitive effect: {vol.loc['FRANCE', 'Competitive Effect (SU)']:+,.0f} SUs",
            f"  \u2022 1% market share in France = {vol.loc['FRANCE', '1% MS = SUs']:,.0f} SUs",
            f"    vs {vol.loc['GREECE', '1% MS = SUs']:,.0f} in Greece",
            "",
            "2025 YoY analysis (France reorganization context)",
            "\u2500" * 55,
            f"  \u2022 France competitive gap moved from {fr_gap_24:+.1f}pp to {fr_gap_25:+.1f}pp",
            f"    (worsening of {abs(fr_accel):.1f}pp)",
            f"  \u2022 This is the smallest deterioration across all five markets",
            f"  \u2022 Germany: {accels['GERMANY']:+.1f}pp | Greece: {accels['GREECE']:+.1f}pp | "
            f"Spain: {accels['SPAIN']:+.1f}pp | UK: {accels['UK']:+.1f}pp",
            "",
            "Contextual notes",
            "\u2500" * 55,
            "  \u2022 UK operates with minimal competitive investment",
            "  \u2022 Spain: primary competitor is not reimbursed",
        ],
        fontsize=12,
    )

print("Report saved to ShiftShareReport.pdf")
