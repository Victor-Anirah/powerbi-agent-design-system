# Visual Selection Matrix: Native PBIR vs. DAX SVG vs. Deneb

Use this decision rulebook to pick the lightest, cleanest implementation that delivers hackathon-grade craft without hurting VertiPaq / report render speed.

| Pattern | Recommended Implementation | Performance | When to Use |
|---|---|---|---|
| **Executive KPI Card + Target Progress Bar** | Native `cardVisual` (New Card) + `components/dax-svg/kpi_progress_bar.dax` | Fast | Every Executive Summary top row. Zero custom visual approval required in strict enterprise tenants. |
| **Win / Loss Ratio per Row (Agents, Stores, Deals)** | Native `pivotTable` / `tableEx` + `components/dax-svg/win_loss_split_bar.dax` | Fast | Any scorecard where users compare win vs. loss split across 5 to 200 rows. |
| **Actual vs. Target Variance in Table** | Native `pivotTable` / `tableEx` + `components/dax-svg/variance_bullet_bar.dax` | Fast | Financial, retail, or operational scorecards following IBCS standards. |
| **Inline Trend Sparkline** | Native `pivotTable` / `tableEx` + `components/dax-svg/inline_sparkline.dax` | Fast | Showing 6 to 12 period direction right next to current KPI value. |
| **Status / Health Indicator (Good, Watch, Critical)** | Native `pivotTable` / `tableEx` + `components/dax-svg/status_pill.dax` | Fast | Left-most visual column on both Executive Watchlists and wide 24-column Details tables. |
| **Complex Multi-Series IBCS Variance, Sankey, Slope, Bump, Marimekko** | **Deneb (Vega-Lite)** (`components/deneb/CATALOG.md`) | Medium | Only when native visuals + DAX SVGs cannot render the geometry cleanly (requires certified Deneb visual allowed in tenant). |
| **Navigation Sidebar & Page Switcher** | Native `pageNavigator` + `canvas/layouts.json` (`left_rail`) | Fast | Always prefer native `pageNavigator` over manual hardcoded bookmark buttons unless custom SVG hover states are explicitly requested. |
| **Collapsible Slicer Drawer** | Native `slicer` / `advancedSlicerVisual` + 2 Bookmarks (`Slicers Open` / `Slicers Closed`) | Fast | When a page needs 5+ filters without eating 150px of Executive canvas height. |
| **Dynamic Metric Switcher** | Native **Field Parameter** table + `advancedSlicerVisual` (pill style) | Fast | Letting executives switch a single trend chart between Revenue, Margin, Win Rate, and Volume. |
