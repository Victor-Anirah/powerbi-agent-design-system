# Curated Deneb / Vega-Lite IBCS Catalog

Use Deneb (certified custom visual) ONLY when native Power BI visuals + DAX SVGs cannot render the exact geometry cleanly.

## Included Ready-to-Use Specs

1. **`ibcs_variance_bar.vg.json`**: Diverging Actual vs. Plan variance bar chart sorted by worst variance first (green = favorable, red = unfavorable, direct callout labels, zero chart junk).
2. **`ibcs_small_multiples.vg.json`**: Unified-scale small multiples (`resolve.scale.y = "shared"`) comparing Actual (solid primary line) vs. Plan (dashed muted line) across stores, regions, or business units.

## External Community Reference Libraries

- **Andrzej Leszkiewicz (`avatorl/Deneb-Vega-Templates`)**: 50+ templates covering Deviation (back-to-back bar, diverging stacked bar), Ranking (bump chart, slope chart, lollipop), Magnitude (bullet graph, Marimekko), and Flow (Sankey, waterfall).
- **PowerBI-Tips (`PowerBI-Tips/Deneb-Templates`)**: Community-maintained Deneb JSON specifications.
