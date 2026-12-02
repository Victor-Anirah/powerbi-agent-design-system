"""Deterministic PBIP Report Compiler.

Takes a compact report-spec.json + brand.json + optional background image
and compiles a schema-validated Microsoft Power BI Project (.pbip) folder:
  - <ReportName>.pbip
  - <ReportName>.Report/.platform + definition.pbir + definition/report.json
  - <ReportName>.Report/definition/pages/pages.json + <page_id>/page.json + visuals/*/visual.json
  - <ReportName>.Report/definition/bookmarks/bookmarks.json + *.bookmark.json (optional)
  - <ReportName>.Report/StaticResources/RegisteredResources/theme.json
  - <ReportName>.SemanticModel/.platform + definition.pbism + database.tmdl + model.tmdl + tables/*.tmdl

Usage:
    python compiler/compile_report.py examples/retail_scorecard.spec.json --out dist/compiled
"""
import argparse
import json
import shutil
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tokens"))
sys.path.insert(0, str(ROOT / "canvas"))

from compile_theme import build_theme, build_tmdl_tokens

SCHEMA_BASE = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition"
FABRIC_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric"


def stable_guid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"powerbi-agent-design-system:{seed}"))


def field_projection(item, default_kind: str = None) -> dict:
    """Build a PBIR field projection. Accepts either {'ref': 'T.Col', 'kind': 'Column'|'Measure'} or bare 'T.Col'."""
    if isinstance(item, dict):
        ref = item["ref"]
        kind = item.get("kind") or default_kind
    else:
        ref = str(item)
        kind = default_kind

    entity, prop = ref.split(".", 1)
    if kind in ("Column", "Measure"):
        key = kind
    elif entity.startswith(("Dim", "Fact")):
        key = "Column"
        print(f"  WARN: guessed kind='Column' for '{ref}' (add explicit 'kind' in spec to silence).", file=sys.stderr)
    else:
        key = "Measure"
        print(f"  WARN: guessed kind='Measure' for '{ref}' (add explicit 'kind' in spec to silence).", file=sys.stderr)

    return {
        "field": {
            key: {
                "Expression": {"SourceRef": {"Entity": entity}},
                "Property": prop
            }
        },
        "queryRef": ref,
        "nativeQueryRef": f"{entity}.{prop}"
    }


def rescale_slot_to_zone(slot: dict, base_zone: dict, target_zone: dict, slot_id: str = "?", zone_name: str = "?") -> dict:
    """Proportionally maps a slot from an archetype's base zone into a detected custom background zone."""
    raw = {k: slot[k] for k in ("x", "y", "width", "height")}
    if not base_zone:
        return raw
    if not target_zone:
        raise ValueError(
            f"slot '{slot_id}' needs zone '{zone_name}', which the detected background does not provide. "
            f"Either pick an archetype whose layout matches the background, or pass --layout to override detection."
        )
    if base_zone == target_zone:
        return raw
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
            paragraphs = [{
                "textRuns": [{
                    "value": text,
                    "textStyle": {"fontFamily": "Segoe UI", "fontSize": "8.5pt", "color": "#64748B"}
                }]
            }]
        else:
            title = page_spec.get("title", page_spec["displayName"])
            subtitle = page_spec.get("subtitle", "")
            paragraphs = [{
                "textRuns": [{
                    "value": title,
                    "textStyle": {"fontFamily": "Segoe UI Semibold", "fontSize": "13pt", "color": "#0F172A"}
                }]
            }]
            if subtitle:
                paragraphs.append({
                    "textRuns": [{
                        "value": subtitle,
                        "textStyle": {"fontFamily": "Segoe UI", "fontSize": "9pt", "color": "#64748B"}
                    }]
                })
        visual_obj["objects"] = {
            "general": [{"properties": {"paragraphs": paragraphs}}]
        }
    elif vtype == "cardVisual" and binding:
        projs = []
        if "entity" in binding and "property" in binding:
            projs.append(field_projection({"ref": f"{binding['entity']}.{binding['property']}", "kind": binding.get("kind", "Measure")}))
        for v in binding.get("values", []):
            projs.append(field_projection(v, "Measure"))
        if projs:
            visual_obj["query"] = {"queryState": {"Data": {"projections": projs}}}
        if pos["height"] <= 72:
            visual_obj["objects"] = {
                "value": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "14D"}}}}}],
                "label": [{"properties": {"fontSize": {"expr": {"Literal": {"Value": "8D"}}}}}]
            }
    elif vtype == "slicer" and binding:
        ref = f"{binding['entity']}.{binding['property']}"
        visual_obj["query"] = {"queryState": {"Values": {"projections": [field_projection(ref, "Column")]}}}
        visual_obj["objects"] = {
            "data": [{"properties": {"mode": {"expr": {"Literal": {"Value": "'Dropdown'"}}}}}],
            "general": [{"properties": {"orientation": {"expr": {"Literal": {"Value": "0D"}}}}}],
            "header": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "fontColor": {"solid": {"color": {"expr": {"Literal": {"Value": "'#E2E8F0'"}}}}}, "textSize": {"expr": {"Literal": {"Value": "9D"}}}}}],
            "items": [{"properties": {"fontColor": {"solid": {"color": {"expr": {"Literal": {"Value": "'#0F172A'"}}}}}, "background": {"solid": {"color": {"expr": {"Literal": {"Value": "'#FFFFFF'"}}}}}, "textSize": {"expr": {"Literal": {"Value": "9D"}}}}}]
        }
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
    elif vtype == "lineClusteredColumnComboChart" and binding:
        qstate = {}
        if binding.get("axis"):
            qstate["Category"] = {"projections": [field_projection(binding["axis"], "Column")]}
        if binding.get("columnValues"):
            qstate["Y"] = {"projections": [field_projection(v, "Measure") for v in binding["columnValues"]]}
        elif binding.get("values"):
            qstate["Y"] = {"projections": [field_projection(v, "Measure") for v in binding["values"]]}
        if binding.get("lineValues"):
            qstate["Y2"] = {"projections": [field_projection(v, "Measure") for v in binding["lineValues"]]}
        visual_obj["query"] = {"queryState": qstate}
    elif vtype in ("clusteredBarChart", "lineChart") and binding:
        qstate = {}
        if binding.get("axis"):
            qstate["Category"] = {"projections": [field_projection(binding["axis"], "Column")]}
        if binding.get("values"):
            qstate["Y"] = {"projections": [field_projection(v, "Measure") for v in binding["values"]]}
        visual_obj["query"] = {"queryState": qstate}
    elif vtype == "pageNavigator":
        visual_obj["objects"] = {
            "layout": [{
                "properties": {
                    "orientation": {"expr": {"Literal": {"Value": "1D"}}},
                    "cellPadding": {"expr": {"Literal": {"Value": "6D"}}}
                }
            }]
        }
    elif vtype == "actionButton":
        link = {"show": True}
        action = slot.get("action", "Back")
        if action == "Back":
            link["type"] = "Back"
        elif action == "Bookmark" and slot.get("targetBookmark"):
            link["type"] = "Bookmark"
            link["bookmark"] = slot["targetBookmark"]
        elif action == "PageNavigation" and slot.get("targetPage"):
            link["type"] = "PageNavigation"
            link["navigationSection"] = slot["targetPage"]
        visual_obj.setdefault("visualContainerObjects", {})["visualLink"] = [{"properties": link}]

    # Wire named stylePreset if specified on slot (H3)
    if slot.get("themePreset"):
        visual_obj.setdefault("visualContainerObjects", {})["stylePreset"] = [
            {"properties": {"name": slot["themePreset"]}}
        ]

    # Wire custom Canvas Tooltip page if specified on slot or binding (H4)
    tt_page = binding.get("tooltipPage") or slot.get("tooltipPage")
    if tt_page:
        visual_obj.setdefault("visualContainerObjects", {})["visualTooltip"] = [
            {"properties": {"show": True, "type": "Canvas", "section": tt_page}}
        ]

    z_val = slot.get("z", tab_order * 10)
    return {
        "$schema": f"{SCHEMA_BASE}/visualContainer/2.9.0/schema.json",
        "name": sid,
        "position": {
            "x": pos["x"],
            "y": pos["y"],
            "z": z_val,
            "width": pos["width"],
            "height": pos["height"],
            "tabOrder": tab_order * 10
        },
        "visual": visual_obj
    }


def write_platform_file(folder: Path, item_type: str, display_name: str):
    platform_json = {
        "$schema": f"{FABRIC_SCHEMA}/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {
            "type": item_type,
            "displayName": display_name
        },
        "config": {
            "version": "2.0",
            "logicalId": stable_guid(f"{item_type}:{display_name}")
        }
    }
    (folder / ".platform").write_text(json.dumps(platform_json, indent=2), encoding="utf-8")


def build_field_parameter_tmdl(field_params: list) -> str:
    """Template Metric Switcher.tmdl from components/tmdl/field_parameter_metrics.tmdl so both stay in sync."""
    template_path = ROOT / "components" / "tmdl" / "field_parameter_metrics.tmdl"
    lines = template_path.read_text(encoding="utf-8").splitlines()
    # Keep everything up to the 'source =' opening brace (not ParameterMetadata's brace), then inject rows
    header_lines = []
    saw_source = False
    for line in lines:
        if line.strip().startswith("//"):
            continue
        header_lines.append(line)
        if line.strip().startswith("source ="):
            saw_source = True
        elif saw_source and line.strip() == "{":
            break
    rows = []
    for idx, fp in enumerate(field_params):
        ent, prop = fp["measure"].split(".", 1)
        rows.append(f'\t\t\t\t\t("{fp["label"]}", NAMEOF(\'{ent}\'[{prop}]), {idx})')
    return "\n".join(header_lines) + "\n" + ",\n".join(rows) + "\n\t\t\t\t}\n"


def compile_report(spec_path: Path, out_root: Path, bg_override: str = None, layout_override: str = None) -> Path:
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    report_name = spec["reportName"]
    layout_name = layout_override or spec.get("layout", "left_rail")

    layouts = json.loads((ROOT / "canvas" / "layouts.json").read_text(encoding="utf-8"))
    base_layout = layouts[layout_name]

    bg_path = bg_override or spec.get("backgroundImage")
    if bg_path:
        from detect_safe_zone import detect_zones
        target_layout = detect_zones(
            bg_path,
            canvas_w=base_layout["canvas"]["width"],
            canvas_h=base_layout["canvas"]["height"],
            gutter=base_layout.get("gutter", 12),
        )
    else:
        target_layout = base_layout

    for k in ("canvas", "zones"):
        if k not in target_layout:
            raise ValueError(f"layout source is missing '{k}': {sorted(target_layout)}")

    brand_path = ROOT / spec.get("brandFile", "tokens/brand.example.json")
    brand = json.loads(brand_path.read_text(encoding="utf-8"))

    # Create PBIP root
    out_root.mkdir(parents=True, exist_ok=True)
    report_dir = out_root / f"{report_name}.Report"
    model_dir = out_root / f"{report_name}.SemanticModel"
    def_dir = report_dir / "definition"
    pages_dir = def_dir / "pages"
    res_dir = report_dir / "StaticResources" / "RegisteredResources"
    model_def_dir = model_dir / "definition"
    tmdl_dir = model_def_dir / "tables"

    for d in (pages_dir, res_dir, tmdl_dir):
        d.mkdir(parents=True, exist_ok=True)

    # 1. .pbip manifest + .platform files (C1b)
    pbip_manifest = {
        "version": "1.0",
        "artifacts": [{"report": {"path": f"{report_name}.Report"}}],
        "settings": {"enableAutoRecovery": True}
    }
    (out_root / f"{report_name}.pbip").write_text(json.dumps(pbip_manifest, indent=2), encoding="utf-8")
    write_platform_file(report_dir, "Report", report_name)
    write_platform_file(model_dir, "SemanticModel", report_name)

    # 2. definition.pbir (C1a: includes required $schema)
    pbir_def = {
        "$schema": f"{FABRIC_SCHEMA}/item/report/definitionProperties/1.0.0/schema.json",
        "version": "4.0",
        "datasetReference": {
            "byPath": {"path": f"../{report_name}.SemanticModel"}
        }
    }
    (report_dir / "definition.pbir").write_text(json.dumps(pbir_def, indent=2), encoding="utf-8")

    # 2b. SemanticModel shell (C1b: definition.pbism, database.tmdl, model.tmdl)
    pbism_def = {
        "$schema": f"{FABRIC_SCHEMA}/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.2",
        "settings": {}
    }
    (model_dir / "definition.pbism").write_text(json.dumps(pbism_def, indent=2), encoding="utf-8")
    (model_def_dir / "database.tmdl").write_text("database\n\tcompatibilityLevel: 1567\n", encoding="utf-8")

    # 3. Theme JSON + _DesignTokens.tmdl (+ optional Field Parameter TMDL)
    (res_dir / "theme.json").write_text(json.dumps(build_theme(brand), indent=2), encoding="utf-8")
    (tmdl_dir / "_DesignTokens.tmdl").write_text(build_tmdl_tokens(brand), encoding="utf-8")
    tmdl_tables = ["_DesignTokens"]

    if spec.get("fieldParameters"):
        (tmdl_dir / "Metric Switcher.tmdl").write_text(
            build_field_parameter_tmdl(spec["fieldParameters"]), encoding="utf-8"
        )
        tmdl_tables.append("'Metric Switcher'")

    model_tmdl_lines = [
        "model Model",
        "\tculture: en-US",
        "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
        "\tsourceQueryCulture: en-US",
        "",
        f'\tannotation PBI_QueryOrder = [{", ".join(json.dumps(t.strip(chr(39))) for t in tmdl_tables)}]',
        ""
    ]
    for tbl in tmdl_tables:
        model_tmdl_lines.append(f"ref table {tbl}")
    (model_def_dir / "model.tmdl").write_text("\n".join(model_tmdl_lines) + "\n", encoding="utf-8")

    # 3b. Optional Collapsible Slicer Drawer Bookmarks (C4: schema-valid + dynamic activeSection)
    if spec.get("slicerDrawer"):
        drawer_page_id = spec.get("slicerDrawerPage") or spec["pages"][0]["id"]
        bm_dir = def_dir / "bookmarks"
        bm_dir.mkdir(parents=True, exist_ok=True)
        drawer_bp = json.loads((ROOT / "components" / "pbir" / "slicer_drawer_bookmarks.json").read_text(encoding="utf-8"))
        bm_items = []
        for bm_tpl in drawer_bp["bookmarks"]:
            bm = json.loads(json.dumps(bm_tpl))
            bm["explorationState"]["activeSection"] = drawer_page_id
            default_sec = next(iter(bm["explorationState"]["sections"].values()))
            bm["explorationState"]["sections"] = {drawer_page_id: default_sec}
            (bm_dir / f"{bm['name']}.bookmark.json").write_text(json.dumps(bm, indent=2), encoding="utf-8")
            bm_items.append({"name": bm["name"]})
        bm_meta = {
            "$schema": f"{SCHEMA_BASE}/bookmarksMetadata/1.0.0/schema.json",
            "items": bm_items
        }
        (bm_dir / "bookmarks.json").write_text(json.dumps(bm_meta, indent=2), encoding="utf-8")

    # 4. version.json (written now; report.json written after pages so all RegisteredResources images are listed)
    version_json = {
        "$schema": f"{SCHEMA_BASE}/versionMetadata/1.0.0/schema.json",
        "version": "2.0.0"
    }
    (def_dir / "version.json").write_text(json.dumps(version_json, indent=2), encoding="utf-8")

    registered_items = [
        {"name": "theme.json", "path": "theme.json", "type": "CustomTheme"}
    ]
    registered_names = {"theme.json"}

    # 5. Compile each page from its archetype
    page_order = []
    provenance = spec.get("provenance", {})
    rail_mode = spec.get("railMode", "navigation")  # "navigation" or "slicers"

    for page_spec in spec["pages"]:
        pid = page_spec["id"]
        page_order.append(pid)
        archetype = json.loads((ROOT / "archetypes" / f"{page_spec['archetype']}.json").read_text(encoding="utf-8"))
        arch_layout_name = archetype.get("layout", layout_name)
        arch_base = layouts[arch_layout_name]

        is_tooltip = archetype.get("pageType") == "Tooltip"
        if is_tooltip:
            page_layout = layouts["tooltip"]
        elif archetype.get("fixedCanvas"):
            page_layout = layouts[arch_layout_name]
        else:
            page_layout = target_layout

        pdir = pages_dir / pid
        vdir = pdir / "visuals"
        if vdir.exists():
            shutil.rmtree(vdir)
        vdir.mkdir(parents=True, exist_ok=True)

        page_json = {
            "$schema": f"{SCHEMA_BASE}/page/2.0.0/schema.json",
            "name": pid,
            "displayName": page_spec["displayName"],
            "displayOption": "ActualSize" if is_tooltip else "FitToPage",
            "width": page_layout["canvas"]["width"],
            "height": page_layout["canvas"]["height"]
        }

        # Optional per-page or report-level background image embedded in RegisteredResources
        page_bg_str = page_spec.get("backgroundImage") or (None if is_tooltip else bg_path)
        if page_bg_str and Path(page_bg_str).exists():
            bg_src = Path(page_bg_str)
            bg_dest = res_dir / bg_src.name
            if not bg_dest.exists():
                shutil.copy2(bg_src, bg_dest)
            if bg_src.name not in registered_names:
                registered_items.append({"name": bg_src.name, "path": bg_src.name, "type": "Image"})
                registered_names.add(bg_src.name)
            page_json["objects"] = {
                "background": [{
                    "properties": {
                        "image": {
                            "image": {
                                "name": {"expr": {"Literal": {"Value": f"'{bg_src.name}'"}}},
                                "url": {
                                    "expr": {
                                        "ResourcePackageItem": {
                                            "PackageName": "RegisteredResources",
                                            "PackageType": 1,
                                            "ItemName": bg_src.name
                                        }
                                    }
                                },
                                "scaling": {"expr": {"Literal": {"Value": "'Fit'"}}}
                            }
                        },
                        "transparency": {"expr": {"Literal": {"Value": "0D"}}}
                    }
                }]
            }
        if is_tooltip:
            page_json["type"] = "Tooltip"
            page_json["visibility"] = "HiddenInViewMode"

        # C5: Real Drillthrough filterConfig + type + HiddenInViewMode
        if page_spec.get("drillThroughField"):
            entity, prop = page_spec["drillThroughField"].split(".", 1)
            field_expr = {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}
            filter_name = f"flt_{pid}_{prop}"
            page_json["type"] = "Drillthrough"
            page_json["visibility"] = "HiddenInViewMode"
            page_json["filterConfig"] = {
                "filters": [{"name": filter_name, "type": "Categorical", "field": field_expr}]
            }
            page_json["pageBinding"] = {
                "name": f"drill_{pid}",
                "type": "Drillthrough",
                "parameters": [{
                    "name": f"param_{prop}",
                    "boundFilter": filter_name,
                    "fieldExpr": field_expr
                }]
            }
        (pdir / "page.json").write_text(json.dumps(page_json, indent=2), encoding="utf-8")

        # When railMode == "slicers": drop pageNavigator, stack slicers in the left nav_rail, and widen header_title
        slots_to_emit = []
        slicer_stack_idx = 0
        nav_zone = page_layout["zones"].get("nav_rail")
        header_zone = page_layout["zones"].get("header_bar")
        for slot in archetype["slots"]:
            s = dict(slot)
            # If the target layout has no nav_rail (e.g. full_canvas or dark fallback), drop pageNavigator cleanly
            if s.get("zone") == "nav_rail" and not nav_zone:
                continue
            if rail_mode == "slicers" and not is_tooltip and nav_zone:
                if s["visualType"] == "pageNavigator":
                    continue
                if s["visualType"] == "slicer":
                    s["zone"] = "nav_rail"
                    s["x"] = nav_zone["x"]
                    s["y"] = nav_zone["y"] + slicer_stack_idx * 68
                    s["width"] = nav_zone["width"]
                    s["height"] = 54
                    slicer_stack_idx += 1
                    slots_to_emit.append((s, {k: s[k] for k in ("x", "y", "width", "height")}))
                    continue
                if s["id"] == "header_title" and header_zone:
                    s["width"] = header_zone["width"]
                    slots_to_emit.append((s, {k: s[k] for k in ("x", "y", "width", "height")}))
                    continue
            zname = s.get("zone")
            pos = rescale_slot_to_zone(
                s,
                arch_base["zones"].get(zname),
                page_layout["zones"].get(zname),
                slot_id=s["id"],
                zone_name=str(zname),
            )
            slots_to_emit.append((s, pos))

        for idx, (slot, pos) in enumerate(slots_to_emit, start=1):
            vjson = build_visual_json(slot, pos, page_spec, provenance, idx)
            sv_dir = vdir / slot["id"]
            sv_dir.mkdir(parents=True, exist_ok=True)
            (sv_dir / "visual.json").write_text(json.dumps(vjson, indent=2), encoding="utf-8")

    # Write report.json with RegisteredResources package (theme + all page background images)
    report_json = {
        "$schema": f"{SCHEMA_BASE}/report/2.0.0/schema.json",
        "themeCollection": {
            "customTheme": {
                "name": "theme.json",
                "type": "RegisteredResources",
                "reportVersionAtImport": "5.55"
            }
        },
        "resourcePackages": [
            {
                "name": "RegisteredResources",
                "type": "RegisteredResources",
                "items": registered_items
            }
        ]
    }
    (def_dir / "report.json").write_text(json.dumps(report_json, indent=2), encoding="utf-8")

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
    parser.add_argument("--layout", default=None, help="Optional layout preset override (left_rail, top_header, full_canvas)")
    parser.add_argument("--preview", action="store_true", help="Render 1280x720 preview PNGs into dist/previews after compiling")
    args = parser.parse_args()

    report_dir = compile_report(Path(args.spec), Path(args.out), args.background, args.layout)
    print(f"Compiled PBIP report -> {report_dir}")
    if args.preview:
        sys.path.insert(0, str(ROOT / "validator"))
        from render_preview import render_report_previews
        render_report_previews(report_dir, Path(args.out).parent / "previews")


if __name__ == "__main__":
    main()
