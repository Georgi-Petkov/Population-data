# Shift-Share Analysis: Is the France Investment Worth It?

## Context

The product faces market-wide decline across all European markets. France holds the dominant position with ~65% market share — significantly higher than any other country. This raises a critical strategic question: **is the investment to defend France's market share justified, given the cost?**

This analysis uses shift-share decomposition to separate each country's product volume change into two components:

- **Market Effect** — volume lost simply because the overall market is shrinking (at constant share)
- **Competitive Effect** — volume gained or lost due to actual share movement

Baseline year: 2021. Italy excluded (late market entry distorts comparisons).

---

## 1. Share Retention

Share retention measures what percentage of each country's 2021 market share has been maintained through 2025. A value of 100% means the country held its share perfectly; above 100% means it gained share.

![Share Retention Over Time](report_charts/01_share_retention.png)

France retains 97% of its baseline share — nearly perfect defense. Germany and Spain have gained share (>100%), while UK and Greece have lost ground.

**Critically, UK — where there is almost no competitive spend — shows the worst retention at 89%.** This establishes the "no spend" benchmark.

---

## 2. Competitive Effect

The competitive effect isolates volume change attributable to share shifts, removing the impact of overall market decline. Positive values indicate the country gained volume beyond what the market would predict.

![Competitive Effect Over Time](report_charts/02_competitive_effect.png)

Germany and Spain show positive competitive effects (gaining share), while France, UK, and Greece show negative competitive effects (losing share). However, the magnitude matters — and that requires looking at absolute volumes.

---

## 3. Shift-Share Decomposition (2021 → 2025)

This waterfall view breaks each country's total rate change into its two components.

![Shift-Share Decomposition](report_charts/03_waterfall.png)

For every country, the market effect (blue) dominates — confirming that the primary driver of decline is market shrinkage, not competitive loss. France's competitive effect is small relative to its massive market effect.

---

## 4. Volume Leverage: Why France Matters More

The same percentage of share is worth vastly different absolute volumes across countries. This is the core of the argument.

![Volume Leverage](report_charts/04_volume_leverage.png)

**Left panel**: Competitive effect in absolute SUs. France's competitive loss (-204K SUs) is comparable to UK's (-205K SUs) — but France is defending a base of 7.3M SUs vs UK's 1.7M.

**Right panel**: The value of 1% market share. In France, 1% MS = ~113K SUs. In Greece, 1% MS = ~37K SUs. A small share erosion in France has outsized volume impact.

---

## 5. Summary Table

![Summary Table](report_charts/06_summary_table.png)

---

## 6. The Counterfactual: What Happens Without Spend?

Using UK as the "no spend" benchmark (89% retention), we can model what France's volume would look like under different retention scenarios.

![France Counterfactual](report_charts/05_france_counterfactual.png)

If France dropped to UK-like retention (89%), it would lose approximately **900K additional SUs** — that is more than half of UK's entire product volume.

---

## Key Takeaways

**The France spend is justified by volume leverage:**

- France's 97% share retention demonstrates the investment is working — nearly all volume loss is market-driven, not competitive
- 1% market share in France = ~113K SUs, making every point of share defense high-value
- Without spend (UK-like 89% retention), France would lose ~900K additional SUs — equivalent to more than half of UK's total product volume

**UK validates the "no spend" consequence:**

- UK has the lowest retention (89%) with minimal competitive investment
- This confirms that active spend drives share retention — markets do not defend themselves

**Spain caveat:**

- Spain shows strong retention (118%), but this is largely a regulatory advantage — the main competitor is not reimbursed, not a result of competitive spend
