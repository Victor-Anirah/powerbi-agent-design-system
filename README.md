# Power BI Agent Design System (PBIR + TMDL + DAX SVG)

An open-source, hackathon-grade **Power BI Design System, Analytical Storytelling Rulebook, DAX SVG Component Library, and PBIR Layout Engine** built for AI agents (Databricks Genie, Claude Code, GitHub Copilot, Cursor) and senior BI developers.

Point an AI agent at this repository via GitHub MCP, hand it your semantic model, a `brand.json`, and an optional background image (or wireframe/screenshot), and it compiles modular `.pbip` / PBIR reports validated offline against Microsoft's published PBIR JSON schemas.

> **Current Status:** All 43 compiled PBIR JSON files (`definition.pbir`, `.platform`, `definition/version.json`, `report.json`, `pages.json`, `page.json`, `visual.json`, `bookmarks.json`, `*.bookmark.json`, `definition.pbism`) and both Deneb Vega-Lite v5 specs pass offline schema validation against Microsoft's 20 published PBIR schemas (`validator/schemas/`). The compiled `.pbip` opens live in Power BI Desktop (`v2.160.1151.0`) with all 4 pages rendering cleanly; visuals bind live once real semantic model tables back the spec's placeholder names.

## What Is Inside

1. **`SKILL.md`**: The master agent operating manual (intake workflow, build order, token-saving rules, validation checklist).
2. **`rules/STORYTELLING_RULES.md`**: Senior BI architect judgment encoded as concrete rules (Executive Summary vs. Operational Details vs. Drill-Through, Watchlist sorting, when to allow a wide 24-column scrollable table, IBCS visual discipline, and mandatory page footnotes).
3. **`tokens/`**: Design tokens (`brand.example.json`) + `compile_theme.py`, which compiles a 12-line brand file into a full Power BI `theme.json` (with named visual presets like `Table Airy`, `Table Compact`, `Brand Button`, `KPI Card`) plus a `_DesignTokens.tmdl` DAX measure table so every DAX SVG automatically matches company colors.
4. **`canvas/`**: Safe-zone geometry for 1280x720 and Mobile layouts (`left_rail`, `top_header`, `full_canvas`) plus `detect_safe_zone.py`, which inspects any uploaded background image (for example, a dark left navigation sidebar with a rounded light content area) and calculates exact non-overlapping pixel coordinates for a 12-column grid.
5. **`components/dax-svg/`**: Hackathon-grade, token-aware DAX SVG measures (`DataCategory: ImageUrl`) for KPI progress/loading bars, Win/Loss ratio diverging bars, IBCS variance bullets, inline sparklines, and status pills.
6. **`components/pbir/` & `archetypes/`**: Valid Microsoft PBIR `visual.json` blueprints and complete page archetypes (`executive_summary`, `operational_details`, `drillthrough_entity`).
7. **`validator/validate_pbir.py`**: Local PBIR coordinate, overlap, safe-zone, and schema validator so agents catch layout bugs locally instead of burning paid cloud credits.

## Quick Start

```bash
# 1. Compile your brand colors into Power BI theme.json + DAX color tokens
python tokens/compile_theme.py tokens/brand.example.json --out dist/theme

# 2. (Optional) Detect safe-zone pixel coordinates from a custom background image
python canvas/detect_safe_zone.py path/to/background.png --canvas-width 1280 --canvas-height 720

# 3. Validate any generated PBIR report folder before opening in Power BI Desktop
python validator/validate_pbir.py path/to/MyReport.Report --layout left_rail
```

## Research Credits & Inspiration

Built by studying winning patterns from the Power BI community:
- **Power BI DataViz World Championships** (FabCon 2026 winning patterns: named theme presets, sidebar navigation geometry, dedicated Tabular View pages, modular SVG/HTML components).
- **IBCS (International Business Communication Standards)** & Andrzej Leszkiewicz's Deneb/Vega-Lite library.
- **Kerry Kolosko**'s DAX SVG micro-visual patterns.
- **Data Goblins (Kurt Buhler)** & Microsoft's **PBIP / PBIR / TMDL** open format specifications.
