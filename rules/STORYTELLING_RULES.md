# Analytical Storytelling & Power BI UX Decision Rules

This file encodes senior BI architect judgment so an AI agent makes consistent, executive-ready decisions on layout, visual selection, sorting, drill-through, wide tables, and footnotes.

---

## 1. The Three Core Page Archetypes

### A. Executive Summary (`archetypes/executive_summary.json`)
- **Question answered:** *"Are we winning or losing right now, why, and which specific entities need attention today?"*
- **Maximum visual density:** 7 to 9 visuals inside the content canvas (plus navigation rail and footnote strip).
- **Required structure (top to bottom):**
  1. **Header Bar (top 52px):** Page title + 1-line business subtitle on the left; 2 to 3 clean dropdown slicers (Date/Period, Region/Segment) on the right.
  2. **KPI Strip (4 to 5 cards, 110 to 130px tall):** Each card uses the New Card visual (`cardVisual`) with an accent bar, big headline number, YoY/vs-Target delta pill, and an inline **DAX SVG loading/progress bar** or **sparkline**.
  3. **Analytical Split (middle/bottom):**
     - **Left (60 to 65% width):** Primary time-series trend chart (with IBCS styling: solid actuals, dashed/outlined target, optional field-parameter metric switcher).
     - **Right (35 to 40% width):** **Watchlist / Exceptions Matrix** (top 5 to 10 stores, agents, or accounts that need immediate action) with inline DAX SVG Win/Loss or Variance bars and **Drill-Through enabled**.
  4. **Footnote Strip (bottom 28px):** Data freshness, key KPI definitions, and exclusions.
- **Forbidden on Executive Summary:** Horizontal scrollbars, 15+ column tables, pie charts with >4 slices, ungrouped clutter.

### B. Operational / Details Page (`archetypes/operational_details.json`)
- **Question answered:** *"Give my team the complete, sortable, exportable record list so we can work every account, store, or ticket."*
- **The Wide-Table Rule (15 to 24 columns):**
  - **When to accept a wide scrollable table:** ONLY on a dedicated Details / Tabular View page when business users explicitly require operational attributes (IDs, owner names, dates, statuses, notes, multi-period numbers) for day-to-day triage or Excel export.
  - **How to make a 24-column table usable instead of painful:**
    1. Put the **Entity Name / ID** in columns 1 to 2 (users see what row they are on immediately).
    2. Put **1 to 2 compact DAX SVG visual columns** (Status Pill + Win/Loss Bar or Target Progress Bar) in columns 3 to 4 so the user sees *"good vs. needs attention"* without scrolling right.
    3. Group remaining columns logically: **Core KPIs -> Variance/Ratios -> Operational Attributes -> Dates/IDs**.
    4. Use the `Table Compact` theme preset (4px row padding, subtle horizontal gridlines, bold sticky headers).
    5. Place a clean **Top Slicer Bar** (or collapsible slicer drawer) above the table so users can slice down to 20 rows before scrolling.
    6. Keep a small **KPI Summary Strip** (3 to 4 compact callouts) or record count above the table so users always see the filtered totals.

### C. Entity Drill-Through Page (`archetypes/drillthrough_entity.json`)
- **Question answered:** *"I clicked on Store #42 or Agent Jane Doe from the Watchlist. Show me everything about them and why they are flagging."*
- **Required elements:**
  1. **Back Button** (`actionButton` with `Back` navigation action) pinned at top-left of the content canvas.
  2. **Dynamic Entity Context Banner:** Displays selected entity name, manager/region, and overall status badge.
  3. **Peer Benchmark Row:** 4 KPI cards comparing **This Entity vs. Company/Region Average** (with DAX SVG bullet bars).
  4. **Entity Trend Chart:** 12-month trend for that specific entity vs. benchmark line.
  5. **Granular Activity Table:** Underlying deals, tickets, orders, or incidents driving the entity's score.
  6. **Footnote Strip:** Same provenance bar at the bottom.

---

## 2. Table vs. Matrix vs. Chart Decision Rules

| User Need | Choose This Visual | Why |
|---|---|---|
| Flat operational export, 10 to 24 columns, row-level triage | **Table (`tableEx`)** | Clean flat export to Excel/CSV, predictable column order. |
| Hierarchical rollup (Region -> District -> Store -> Agent) with subtotals and inline KPIs | **Matrix (`pivotTable`)** | Expand/collapse hierarchy + inline DAX SVG Win/Loss bars and variance pills. |
| Trend over time (monthly, weekly, daily) | **Line or Column+Line Chart** | Humans read slope and inflection points 10x faster than tables. |
| Comparing 5 to 12 categories (ranked) | **Horizontal Bar Chart (sorted descending)** | Long category labels read cleanly left-to-right. |
| Actual vs. Plan/Target across categories | **DAX SVG Bullet Bar in Matrix** or **Deneb IBCS Variance Chart** | Isolates the gap visually without cluttered dual bars. |
| Showing Win vs. Loss ratio per agent/store | **DAX SVG Win/Loss Diverging Bar inside Matrix/Table** | Instant ratio comparison in 140px of width. |
| Showing % to Goal inside a KPI Card | **New Card (`cardVisual`) + DAX SVG Progress Bar** | Clean visual completion bar that inherits brand accent color. |

---

## 3. Sorting & Visual Encoding Rules

1. **Default Sort Order:**
   - **Watchlist / Exceptions tables:** Always sort by **worst variance** or **lowest performance** ascending (putting the biggest problems at the top) OR **largest negative dollar impact** first.
   - **Leaderboards / Top Performers:** Sort by primary KPI descending.
   - **Never** leave an analytical table sorted alphabetically by Name/ID unless it is a pure directory lookup.
2. **Color Discipline (IBCS-Inspired):**
   - **Brand Primary** is for navigation, active states, and primary Actuals.
   - **Semantic Positive (Green/Teal)** is ONLY for favorable performance / wins / on-track.
   - **Semantic Negative (Red/Coral)** is ONLY for unfavorable variance / losses / at-risk.
   - **Neutral Gray** is for targets, prior periods, tracks, borders, and secondary text.
   - **Never** paint entire table cells bright red/green/yellow (the "Christmas tree" effect). Use subtle **DAX SVG pills, accent bars, or thin inline bars** on clean white/light-gray rows.

---

## 4. Mandatory Page Footnotes (Data Provenance)

Every report page MUST include a subtle 24 to 28px footnote strip along the bottom edge of the content canvas (`footer_provenance.visual.json`). It must answer three questions in one line:
1. **Freshness:** `Data as of: [Last Refresh Date/Time]` (driven by a DAX measure).
2. **Definition:** Plain-English formula for any ratio or custom metric on that page (e.g., `Win Rate = Closed Won / (Closed Won + Closed Lost)`).
3. **Scope / Exclusions:** Any active business exclusion (e.g., `Excludes cancelled orders and internal test accounts`).
