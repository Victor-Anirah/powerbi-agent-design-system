# Connecting AI Agents via GitHub MCP (Databricks Genie, Claude Code, Copilot)

This guide shows how to connect this repository to any MCP-enabled AI agent so it builds hackathon-grade Power BI `.pbip` reports with minimal token burn.

---

## 1. Why This Cuts Agent Token / Credit Spend

Instead of asking a cloud agent (like Databricks Genie) to read and rewrite 4,000+ lines of raw report JSON over SharePoint MCP:

1. **Agent reads** `SKILL.md`, `rules/STORYTELLING_RULES.md`, and your semantic model (Unity Catalog / TMDL).
2. **Agent writes** only a compact **30-to-80 line `report-spec.json`** (which archetypes, which measures bind to which slots, what the watchlist sort order is, and what footnotes belong on each page).
3. **Python compiles & validates locally (zero LLM tokens):**
   ```bash
   python compiler/compile_report.py path/to/report-spec.json --out dist/compiled --background path/to/bg.png
   python validator/validate_pbir.py dist/compiled/<ReportName>.Report --layout left_rail
   ```

---

## 2. Connecting via GitHub MCP

Once pushed to GitHub (`<your-username>/powerbi-agent-design-system`):

1. **Databricks Genie / Agent Frameworks:**
   - Connect your GitHub MCP server with read access to `<your-username>/powerbi-agent-design-system`.
   - Start your prompt with:
     > *"Read `SKILL.md` and `rules/STORYTELLING_RULES.md` from `powerbi-agent-design-system` via GitHub MCP. Inspect my Unity Catalog tables / Power BI semantic model, compare against my wireframe/requirements, list any missing metrics, and generate a `report-spec.json` following `examples/retail_scorecard.spec.json`."*
2. **Claude Code / Cursor / GitHub Copilot (Local):**
   - Clone this repo alongside your `.pbip` workspace or reference `SKILL.md` directly.
   - Run `compile_report.py` and `validate_pbir.py` directly in the terminal before opening the `.pbip` in Power BI Desktop.

---

## 3. Enterprise Security & Firewall Rules

- **Keep this repo 100% generic:** Never commit company logos, background images, internal table names, column names, or real business metrics to a public GitHub repo.
- **Keep company inputs local or in internal Git:** Store your company's `brand.json`, `background.png`, and `report-spec.json` inside your private corporate repo (such as Azure DevOps) or local `local/` folder (gitignored).
- **Check IT policy before connecting personal GitHub MCP to a work workspace:** If your employer blocks external GitHub MCP servers, mirror this public repo into your internal Azure DevOps / GitHub Enterprise instance and point your work agent there instead.
