---
name: powerbi-agent-design-system
description: Build hackathon-grade Power BI reports programmatically using PBIP, PBIR, TMDL, design tokens, DAX SVG micro-visuals, and deterministic canvas geometry.
---

# Power BI Agent Operating Manual (`SKILL.md`)

Follow this exact sequence whenever asked to design, wireframe, upgrade, or programmatically build a Power BI report. Do NOT guess PBIR JSON properties or hand-calculate arbitrary pixel coordinates.

## Step 1: Multi-Modal Intake (Accept Any Starting Point)

Identify which input the user gave you and normalize it into a **Report Blueprint** before touching any JSON:

1. **Blank Slate ("I don't know what it should look like"):**
   - Inspect the semantic model (TMDL, Unity Catalog, or Power BI MCP).
   - Identify the core business entities (for example: Store, Agent, Customer, Product, Asset) and core KPIs (Actual, Target/Plan, Prior Period, Win/Loss).
   - Propose a 3-page default architecture:
     1. `Executive Summary` (KPIs + primary trend + driver breakdown + Watchlist table).
     2. `Operational Details` (full sortable/exportable table or matrix with inline DAX SVGs).
     3. `Entity Drill-Through` (triggered from the Watchlist or Details page).
2. **Excel Wireframe, PowerPoint Slide, Online Screenshot, or ERD:**
   - Extract the user's intended metrics, groupings, and page flow.
   - Cross-check every metric on the wireframe against the live semantic model / Unity Catalog.
   - Explicitly report two lists before building: **Matched Metrics** and **Missing Metrics to Build**.
   - Upgrade rough layouts to the archetypes in `archetypes/` and the standards in `rules/STORYTELLING_RULES.md`.

## Step 2: Lock Design Tokens & Canvas Safe Zone

1. **Brand Colors:** Ask for or load `brand.json` (see `tokens/brand.example.json`). Run `python tokens/compile_theme.py <brand.json>` to generate:
   - `theme.json` (contains global typography, borders, and named visual presets).
   - `_DesignTokens.tmdl` (DAX color measures referenced by all DAX SVG micro-visuals).
2. **Background Image / Layout Geometry:**
   - If the user provides a background image (such as a dark left navigation sidebar with a rounded light content area), run `python canvas/detect_safe_zone.py <image>` to get exact `nav_rail`, `content_canvas`, and `footer_strip` bounding boxes in 1280x720 coordinates.
   - Otherwise, load a preset from `canvas/layouts.json` (`left_rail`, `top_header`, or `full_canvas`).
   - **Hard Rule:** Every visual must sit strictly inside its assigned zone (`content_canvas`, `nav_rail`, or `footer_strip`) with a minimum 12px gutter between visuals.

## Step 3: Apply Storytelling & Component Rules

Read `rules/STORYTELLING_RULES.md` and `rules/VISUAL_SELECTION_MATRIX.md` before choosing visuals:
- Never put a 20-column scrollable table on an Executive Summary page. Put it on a dedicated `Operational Details` page with frozen left ID columns and inline DAX SVG status visuals.
- Always default-sort analytical tables and watchlists by **worst variance or highest business impact**, never alphabetically.
- Use **DAX SVG measures** from `components/dax-svg/` (all set to `DataCategory: ImageUrl`) for:
  - KPI Card loading/progress bars (`kpi_progress_bar.dax`)
  - Table/Matrix Win/Loss diverging bars (`win_loss_split_bar.dax`)
  - IBCS Actual vs. Target bullet bars (`variance_bullet_bar.dax`)
  - Inline sparklines (`inline_sparkline.dax`)
  - Status & delta pills (`status_pill.dax`)
- Reserve the bottom **26px footer strip** of every page for data provenance footnotes (`footer_provenance.visual.json`): Last Refresh timestamp, key metric formulas, and scope exclusions.
- Before emitting any DAX SVG measure from `components/dax-svg/`, rewrite every line in its `MODEL CONTRACT` header against the live semantic model.

## Step 4: Generate Modular PBIR + TMDL (Save Tokens!)

- **Never** edit a legacy monolithic `report.json` if PBIP/PBIR is available.
- Clone verified visual skeletons from `components/pbir/` and swap only `name`, `position`, `queryState` projections, and titles.
- Keep each `visual.json` small and schema-compliant (`visualContainer/2.x.0`).

## Step 5: 2-Layer Self-Check Loop (Validate + Preview, Max 2 Passes)

Always run the local validator and preview renderer before handing files back or uploading to SharePoint / Fabric:

```bash
python compiler/compile_report.py <spec.json> --out dist/compiled --preview
python validator/validate_pbir.py dist/compiled/<ReportName>.Report --layout left_rail --strict-gutters
```

1. **Layer 1 (0 LLM tokens):** Fix any schema, overlap, or gutter errors flagged by `validate_pbir.py` locally.
2. **Layer 2 (Max 2 visual passes):** Inspect the rendered PNGs in `dist/previews/*.png` directly to verify margins, card heights, and visual hierarchy before delivering. Hard-cap at 2 visual passes so the loop never burns excessive tokens.
