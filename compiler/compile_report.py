"""Deterministic PBIP Report Compiler.

Takes a compact report-spec.json + brand.json + optional background image
and compiles a valid Microsoft Power BI Project (.pbip) folder structure:
  - <ReportName>.pbip
  - <ReportName>.Report/definition.pbir
  - <ReportName>.Report/definition/report.json
  - <ReportName>.Report/definition/pages/pages.json
  - <ReportName>.Report/definition/pages/<page_id>/page.json
  - <ReportName>.Report/definition/pages/<page_id>/visuals/<slot_id>/visual.json
  - <ReportName>.Report/StaticResources/RegisteredResources/theme.json
  - <ReportName>.SemanticModel/definition/tables/_DesignTokens.tmdl

Usage:
    python compiler/compile_report.py examples/retail_scorecard.spec.json --out dist/compiled
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tokens"))
sys.path.insert(0, str(ROOT / "canvas"))

from compile_theme import build_theme, build_tmdl_tokens
from detect_safe_zone import detect_zones


SCHEMA_BASE = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition"


def field_projection(ref: str, kind: str = "Measure") -> dict:
    entity, prop = ref.split(".", 1)
    key = "Column" if kind == "Column" or entity.startswith("Dim") or entity.startswith("Fact") else "Measure"
    return {
        "field": {
            key: {
                "Expression": {"SourceRef": {"Entity": entity}},
                "Property": prop
            }
        },
        "queryRef": ref,
        "nativeQueryRef": prop
    }


def rescale_slot_to_zone(slot: dict, base_zone: dict, target_zone: dict) -> dict:
    """Proportionally maps a slot from an archetype's base zone into a detected custom background zone."""
    if not base_zone or not target_zone:
        return {k: slot[k] for k in ("x", "y", "width", "height")}
    rx = (slot["x"] - base_zone["x"]) / max(base_zone["width"], 1)
    ry = (slot["y"] - base_zone["y"]) / max(base_zone["height"], 1)
    rw = slot["width"] / max(base_zone["width"], 1)
    rh = slot["height"] / max(base_zone["height"], 1)
    return {
        "x": round(target_zone["x"] + rx * target_zone["width"]),
        "y": round(target_zone["y"] + ry * target_zone["height"]),
        "width": max(40, round(rw * target_zone["width"])),
        "height": max(20, round(rh * target_zone["height"]))
    }


def build_visual_json(slot: dict, pos: dict, page_spec: dict, provenance: dict, tab_order: int) -> dict:
    sid = slot["id"]
    vtype = slot["visualType"]
    binding = page_spec.get("bindings", {}).get(sid, {})

    visual_obj = {
        "visualType": vtype,
        "drillFilterOtherVisuals": True
    }

    if vtype == "textbox":
        if slot.get("zone") == "footer_strip":
            text = (
                f"Data as of: [{provenance.get('refreshMeasure', 'Last Refresh')}]  |  "
                f"{provenance.get('definition', '')}  |  {provenance.get('exclusions', '')}"
            )
            font_size = "8.5pt"
            color = "#64748B"
        else:
            text = f"{page_spec.get('title', page_spec['displayName'])}  |  {page_spec.get('subtitle', '')}"
            font_size = "15pt"
            color = "#0F172A"
        visual_obj["objects"] = {
            "general": [{
                "properties": {
                    "paragraphs": [{
                        "textRuns": [{
                            "value": text,
                            "textStyle": {"fontFamily": "Segoe UI", "fontSize": font_size, "color": color}
                        }]
                    }]
                }
            }]
        }
    elif vtype == "cardVisual" and binding:
        projs = []
        if "entity" in binding and "property" in binding:
            projs.append(field_projection(f"{binding['entity']}.{binding['property']}", binding.get("kind", "Measure")))
        for v in binding.get("values", []):
            projs.append(field_projection(v, "Measure"))
        if projs:
            visual_obj["query"] = {"queryState": {"Data": {"projections": projs}}}
    elif vtype == "slicer" and binding:
        ref = f"{binding['entity']}.{binding['property']}"
        visual_obj["query"] = {"queryState": {"Values": {"projections": [field_projection(ref, "Column")]}}}
    elif vtype == "pivotTable" and binding:
        qstate = {}
        if binding.get("rows"):
            qstate["Rows"] = {"projections": [field_projection(r, "Column") for r in binding["rows"]]}
        if binding.get("values"):
            qstate["Values"] = {"projections": [field_projection(v, "Measure") for v in binding["values"]]}
        query = {"queryState": qstate}
        if binding.get("sortBy"):
            query["sortDefinition"] = {
                "sort": [{
                    "field": field_projection(binding["sortBy"], "Measure")["field"],
                    "direction": binding.get("sortDirection", "Ascending")
                }]
            }
        visual_obj["query"] = query
    elif vtype == "tableEx" and binding:
        cols = binding.get("columns", [])
        if cols:
            visual_obj["query"] = {"queryState": {"Values": {"projections": [field_projection(c) for c in cols]}}}
    elif vtype in ("lineClusteredColumnComboChart", "clusteredBarChart", "lineChart") and binding:
        qstate = {}
        if binding.get("axis"):
            qstate["Category"] = {"projections": [field_projection(binding["axis"], "Column")]}
        if binding.get("values"):
            qstate["Y"] = {"projections": [field_projection(v, "Measure") for v in binding["values"]]}
        visual_obj["query"] = {"queryState": qstate}

    return {
        "$schema": f"{SCHEMA_BASE}/visualContainer/2.9.0/schema.json",
        "name": sid,
        "position": {
            "x": pos["x"],
            "y": pos["y"],
            "z": tab_order * 10,
            "width": pos["width"],
            "height": pos["height"],
            "tabOrder": tab_order * 10
        },
        "visual": visual_obj
    }


def compile_report(spec_path: Path, out_root: Path, bg_override: str = None) -> Path:
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    report_name = spec["reportName"]
    layout_name = spec.get("layout", "left_rail")

    layouts = json.loads((ROOT / "canvas" / "layouts.json").read_text(encoding="utf-8"))
    base_layout = layouts[layout_name]

    bg_path = bg_override or spec.get("backgroundImage")
    target_layout = detect_zones(bg_path) if bg_path else base_layout

    brand_path = ROOT / spec.get("brandFile", "tokens/brand.example.json")
    brand = json.loads(brand_path.read_text(encoding="utf-8"))

    # Create PBIP root
    out_root.mkdir(parents=True, exist_ok=True)
    report_dir = out_root / f"{report_name}.Report"
    model_dir = out_root / f"{report_name}.SemanticModel"
    def_dir = report_dir / "definition"
    pages_dir = def_dir / "pages"
    res_dir = report_dir / "StaticResources" / "RegisteredResources"
    tmdl_dir = model_dir / "definition" / "tables"

    for d in (pages_dir, res_dir, tmdl_dir):
        d.mkdir(parents=True, exist_ok=True)

    # 1. .pbip manifest
    pbip_manifest = {
        "version": "1.0",
        "artifacts": [{"report": {"path": f"{report_name}.Report"}}],
        "settings": {"enableAutoRecovery": True}
    }
    (out_root / f"{report_name}.pbip").write_text(json.dumps(pbip_manifest, indent=2), encoding="utf-8")

    # 2. definition.pbir
    pbir_def = {
        "version": "4.0",
        "datasetReference": {
            "byPath": {"path": f"../{report_name}.SemanticModel"}
        }
    }
    (report_dir / "definition.pbir").write_text(json.dumps(pbir_def, indent=2), encoding="utf-8")

    # 3. Theme JSON + _DesignTokens.tmdl (+ optional Field Parameter TMDL)
    (res_dir / "theme.json").write_text(json.dumps(build_theme(brand), indent=2), encoding="utf-8")
    (tmdl_dir / "_DesignTokens.tmdl").write_text(build_tmdl_tokens(brand), encoding="utf-8")
    if spec.get("fieldParameters"):
        fp_rows = []
        for idx, fp in enumerate(spec["fieldParameters"]):
            ent, prop = fp["measure"].split(".", 1)
            fp_rows.append(f'\t\t\t\t\t("{fp["label"]}", NAMEOF(\'{ent}\'[{prop}]), {idx})')
        fp_tmdl = (
            "table 'Metric Switcher'\n"
            "\tlineageTag: 00000000-0000-0000-0000-000000000201\n\n"
            "\tcolumn Metric\n\t\tdataType: string\n\t\tsummarizeBy: none\n\t\tsourceColumn: [Value1]\n\t\tsortByColumn: 'Metric Order'\n\n"
            "\tcolumn 'Metric Fields'\n\t\tdataType: string\n\t\tisHidden\n\t\tsummarizeBy: none\n\t\tsourceColumn: [Value2]\n\t\tsortByColumn: 'Metric Order'\n\n"
            "\tcolumn 'Metric Order'\n\t\tdataType: int64\n\t\tisHidden\n\t\tformatString: 0\n\t\tsummarizeBy: sum\n\t\tsourceColumn: [Value3]\n\n"
            "\tpartition 'Metric Switcher' = calculated\n\t\tmode: import\n\t\tsource =\n\t\t\t\t{\n"
            + ",\n".join(fp_rows)
            + "\n\t\t\t\t}\n"
        )
        (tmdl_dir / "Metric Switcher.tmdl").write_text(fp_tmdl, encoding="utf-8")

    # 3b. Optional Collapsible Slicer Drawer Bookmarks
    if spec.get("slicerDrawer"):
        bm_dir = def_dir / "bookmarks"
        bm_dir.mkdir(parents=True, exist_ok=True)
        drawer_bp = json.loads((ROOT / "components" / "pbir" / "slicer_drawer_bookmarks.json").read_text(encoding="utf-8"))
        bm_items = []
        for bm in drawer_bp["bookmarks"]:
            (bm_dir / f"{bm['name']}.bookmark.json").write_text(json.dumps(bm, indent=2), encoding="utf-8")
            bm_items.append({"name": bm["name"]})
        bm_meta = {
            "$schema": f"{SCHEMA_BASE}/bookmarksMetadata/1.0.0/schema.json",
            "items": bm_items
        }
        (bm_dir / "bookmarks.json").write_text(json.dumps(bm_meta, indent=2), encoding="utf-8")

    # 4. report.json
    report_json = {
        "$schema": f"{SCHEMA_BASE}/report/2.0.0/schema.json",
        "themeCollection": {
            "customTheme": {
                "name": "theme.json",
                "type": "RegisteredResources"
            }
        }
    }
    (def_dir / "report.json").write_text(json.dumps(report_json, indent=2), encoding="utf-8")

    # 5. Compile each page from its archetype
    page_order = []
    provenance = spec.get("provenance", {})

    for page_spec in spec["pages"]:
        pid = page_spec["id"]
        page_order.append(pid)
        archetype = json.loads((ROOT / "archetypes" / f"{page_spec['archetype']}.json").read_text(encoding="utf-8"))
        arch_base = layouts[archetype.get("layout", "left_rail")]

        pdir = pages_dir / pid
        vdir = pdir / "visuals"
        vdir.mkdir(parents=True, exist_ok=True)

        is_tooltip = archetype.get("pageType") == "Tooltip"
        page_layout = layouts["tooltip"] if is_tooltip else target_layout

        page_json = {
            "$schema": f"{SCHEMA_BASE}/page/2.0.0/schema.json",
            "name": pid,
            "displayName": page_spec["displayName"],
            "displayOption": "ActualSize" if is_tooltip else "FitToPage",
            "width": page_layout["canvas"]["width"],
            "height": page_layout["canvas"]["height"]
        }
        if is_tooltip:
            page_json["type"] = "Tooltip"
            page_json["visibility"] = "HiddenInViewMode"
        if page_spec.get("drillThroughField"):
            entity, prop = page_spec["drillThroughField"].split(".", 1)
            page_json["pageBinding"] = {
                "name": f"drill_{pid}",
                "type": "Drillthrough",
                "parameters": [{
                    "name": "Param1",
                    "boundFilter": "Filter1",
                    "fieldExpr": {
                        "Column": {
                            "Expression": {"SourceRef": {"Entity": entity}},
                            "Property": prop
                        }
                    }
                }]
            }
        (pdir / "page.json").write_text(json.dumps(page_json, indent=2), encoding="utf-8")

        for idx, slot in enumerate(archetype["slots"], start=1):
            zname = slot.get("zone")
            pos = rescale_slot_to_zone(
                slot,
                arch_base["zones"].get(zname),
                page_layout["zones"].get(zname)
            )
            vjson = build_visual_json(slot, pos, page_spec, provenance, idx)
            sv_dir = vdir / slot["id"]
            sv_dir.mkdir(parents=True, exist_ok=True)
            (sv_dir / "visual.json").write_text(json.dumps(vjson, indent=2), encoding="utf-8")

    pages_manifest = {
        "$schema": f"{SCHEMA_BASE}/pagesMetadata/1.0.0/schema.json",
        "pageOrder": page_order,
        "activePageName": page_order[0]
    }
    (pages_dir / "pages.json").write_text(json.dumps(pages_manifest, indent=2), encoding="utf-8")
    return report_dir


def main():
    parser = argparse.ArgumentParser(description="Compile a compact report-spec.json into a complete PBIP report")
    parser.add_argument("spec", help="Path to report-spec.json")
    parser.add_argument("--out", default="dist/compiled", help="Output directory for .pbip project")
    parser.add_argument("--background", default=None, help="Optional custom background image to auto-fit zones")
    args = parser.parse_args()

    report_dir = compile_report(Path(args.spec), Path(args.out), args.background)
    print(f"Compiled PBIP report -> {report_dir}")


if __name__ == "__main__":
    main()
