"""Local PBIR & Archetype Validator: offline Microsoft JSON Schema validation, bounds, overlaps, gutters, and cross-file checks.

Usage:
    python validator/validate_pbir.py archetypes/executive_summary.json --layout left_rail
    python validator/validate_pbir.py components/pbir/card_kpi_svg.visual.json
    python validator/validate_pbir.py dist/compiled/Executive_Retail_Scorecard.Report --layout left_rail
"""
import argparse
import json
import sys
from pathlib import Path

SCHEMAS_DIR = Path(__file__).resolve().parent / "schemas"


def build_schema_registry():
    """Load vendored Microsoft PBIR schemas into an offline referencing.Registry."""
    from referencing import Registry, Resource

    index_path = SCHEMAS_DIR / "index.json"
    if not index_path.exists():
        return None, {}
    index = json.loads(index_path.read_text(encoding="utf-8"))
    resources = []
    loaded = {}
    for url, filename in index.items():
        sdata = json.loads((SCHEMAS_DIR / filename).read_text(encoding="utf-8"))
        loaded[url] = sdata
        resources.append((url, Resource.from_contents(sdata)))
    return Registry().with_resources(resources), loaded


def validate_json_schema(doc: dict, label: str, registry, loaded_schemas: dict) -> list:
    schema_url = doc.get("$schema")
    if not schema_url:
        return [f"[SCHEMA_MISSING] '{label}' has no '$schema' property."]
    if schema_url not in loaded_schemas:
        return [f"[SCHEMA_UNKNOWN] '{label}' references unvendored schema: {schema_url}"]
    from jsonschema import Draft7Validator, Draft202012Validator, validators

    schema = loaded_schemas[schema_url]
    cls = validators.validator_for(schema, default=Draft7Validator)
    validator = cls(schema, registry=registry)
    errs = []
    for err in sorted(validator.iter_errors(doc), key=lambda e: list(e.path)):
        loc = "/".join(str(p) for p in err.path) or "(root)"
        errs.append(f"[SCHEMA_ERROR] {label} @ [{loc}]: {err.message}")
    return errs


def rects_overlap(a: dict, b: dict) -> bool:
    return not (
        a["x"] + a["width"] <= b["x"] or
        b["x"] + b["width"] <= a["x"] or
        a["y"] + a["height"] <= b["y"] or
        b["y"] + b["height"] <= a["y"]
    )


def inside_zone(v: dict, z: dict, tol: int = 2) -> bool:
    return (
        v["x"] >= z["x"] - tol and
        v["y"] >= z["y"] - tol and
        v["x"] + v["width"] <= z["x"] + z["width"] + tol and
        v["y"] + v["height"] <= z["y"] + z["height"] + tol
    )


def validate_slots(slots: list, layout_def: dict) -> tuple:
    errors = []
    warnings = []
    zones = layout_def["zones"]
    canvas = layout_def["canvas"]
    gutter = layout_def.get("gutter", 12)

    # 1. Canvas and zone bounds
    for s in slots:
        sid = s.get("id") or s.get("name", "unknown")
        if s["x"] < 0 or s["y"] < 0 or s["x"] + s["width"] > canvas["width"] or s["y"] + s["height"] > canvas["height"]:
            errors.append(f"[OUT_OF_CANVAS] '{sid}' exceeds {canvas['width']}x{canvas['height']}")
        zname = s.get("zone")
        if zname and zname in zones and zones[zname]:
            if not inside_zone(s, zones[zname]):
                errors.append(f"[OUT_OF_ZONE] '{sid}' exceeds zone '{zname}' ({zones[zname]})")

    # 2. Pairwise overlaps and gutter checks
    for i in range(len(slots)):
        for j in range(i + 1, len(slots)):
            a, b = slots[i], slots[j]
            aid = a.get("id") or a.get("name")
            bid = b.get("id") or b.get("name")
            if rects_overlap(a, b):
                errors.append(f"[OVERLAP] '{aid}' overlaps '{bid}'")
                continue
            v_overlap = not (a["y"] + a["height"] <= b["y"] or b["y"] + b["height"] <= a["y"])
            h_overlap = not (a["x"] + a["width"] <= b["x"] or b["x"] + b["width"] <= a["x"])
            gaps = []
            if v_overlap:
                gaps.append(max(b["x"] - (a["x"] + a["width"]), a["x"] - (b["x"] + b["width"])))
            if h_overlap:
                gaps.append(max(b["y"] - (a["y"] + a["height"]), a["y"] - (b["y"] + b["height"])))
            for g in gaps:
                if 0 <= g < gutter:
                    warnings.append(f"[TIGHT_GUTTER] '{aid}' to '{bid}' is {g}px (min {gutter}px)")

    # 3. Mandatory provenance footnote (not required on compact 320x240 Tooltip pages)
    if layout_def.get("canvas", {}).get("width", 1280) > 400 or "footer_strip" in zones:
        has_footer = any(
            s.get("zone") == "footer_strip" or "footer" in (s.get("id") or s.get("name", "")).lower()
            for s in slots
        )
        if not has_footer:
            errors.append("[MISSING_FOOTNOTE] No provenance footnote visual detected in footer_strip.")

    return errors, warnings


def main():
    parser = argparse.ArgumentParser(description="Validate PBIR report folder, visual JSON, or archetype JSON")
    parser.add_argument("target", help="Path to archetype JSON, visual JSON, or PBIR .Report folder")
    parser.add_argument("--layout", default="left_rail", help="Layout preset name in canvas/layouts.json")
    parser.add_argument("--layouts-file", default=str(Path(__file__).resolve().parent.parent / "canvas" / "layouts.json"))
    parser.add_argument("--strict-gutters", action="store_true", help="Treat tight gutter warnings as errors")
    args = parser.parse_args()

    layouts = json.loads(Path(args.layouts_file).read_text(encoding="utf-8"))
    if args.layout not in layouts:
        print(f"ERROR: Unknown layout '{args.layout}'. Available: {list(layouts.keys())}")
        sys.exit(1)
    layout_def = layouts[args.layout]
    registry, loaded_schemas = build_schema_registry()

    target = Path(args.target)
    if target.is_file():
        data = json.loads(target.read_text(encoding="utf-8"))
        if "$schema" in data:
            errs = validate_json_schema(data, target.name, registry, loaded_schemas)
            if errs:
                print(f"FAIL ({target.name}):")
                for e in errs:
                    print("  -", e)
                sys.exit(1)
            print(f"PASS ({target.name}): official Microsoft PBIR schema valid.")
            sys.exit(0)
        slots = data.get("slots", [])
        errs, warns = validate_slots(slots, layout_def)
        for w in warns:
            print("  WARN:", w)
        if errs or (args.strict_gutters and warns):
            print(f"FAIL ({target.name}):")
            for e in errs:
                print("  -", e)
            sys.exit(1)
        print(f"PASS ({target.name}): {len(slots)} visuals validated with 0 errors and {len(warns)} warnings.")
        sys.exit(0)

    if not target.is_dir():
        print(f"ERROR: Target not found: {target}")
        sys.exit(1)

    all_errors = []
    all_warnings = []
    schema_files_checked = 0

    # Validate report-level PBIR JSON files against official schemas
    json_targets = []
    for rel in ("definition.pbir", ".platform", "definition/version.json", "definition/report.json", "definition/pages/pages.json", "definition/bookmarks/bookmarks.json"):
        p = target / rel
        if p.exists():
            json_targets.append((p, rel))
    for bm in sorted((target / "definition" / "bookmarks").glob("*.bookmark.json")) if (target / "definition" / "bookmarks").exists() else []:
        json_targets.append((bm, f"bookmarks/{bm.name}"))

    # Also validate sibling SemanticModel files if present
    sibling_model = target.parent / f"{target.name.removesuffix('.Report')}.SemanticModel"
    for rel in ("definition.pbism", ".platform"):
        p = sibling_model / rel
        if p.exists():
            json_targets.append((p, f"SemanticModel/{rel}"))

    for p, label in json_targets:
        doc = json.loads(p.read_text(encoding="utf-8"))
        all_errors.extend(validate_json_schema(doc, label, registry, loaded_schemas))
        schema_files_checked += 1

    # Cross-file check: registered theme exists
    report_json_path = target / "definition" / "report.json"
    if report_json_path.exists():
        rj = json.loads(report_json_path.read_text(encoding="utf-8"))
        theme_name = rj.get("themeCollection", {}).get("customTheme", {}).get("name")
        if theme_name:
            tpath = target / "StaticResources" / "RegisteredResources" / theme_name
            if not tpath.exists():
                all_errors.append(f"[MISSING_THEME] Registered theme '{theme_name}' not found in StaticResources/RegisteredResources/.")

    # Collect page ids
    pages_dir = target / "definition" / "pages"
    page_ids = {p.name for p in pages_dir.iterdir() if p.is_dir()} if pages_dir.exists() else set()

    # Validate pages and visuals
    for page_dir in sorted(p for p in pages_dir.iterdir() if p.is_dir()) if pages_dir.exists() else []:
        page_id = page_dir.name
        page_json_path = page_dir / "page.json"
        page_layout_def = layout_def
        if page_json_path.exists():
            pmeta = json.loads(page_json_path.read_text(encoding="utf-8"))
            all_errors.extend(validate_json_schema(pmeta, f"pages/{page_id}/page.json", registry, loaded_schemas))
            schema_files_checked += 1
            if pmeta.get("type") == "Tooltip" and "tooltip" in layouts:
                page_layout_def = layouts["tooltip"]
            # Check drill-through boundFilter exists in filterConfig
            if "pageBinding" in pmeta:
                filter_names = {f.get("name") for f in pmeta.get("filterConfig", {}).get("filters", [])}
                for param in pmeta["pageBinding"].get("parameters", []):
                    bf = param.get("boundFilter")
                    if bf and bf not in filter_names:
                        all_errors.append(f"[DANGLING_FILTER] Page '{page_id}' boundFilter '{bf}' not found in filterConfig.")

        slots = []
        vdir = page_dir / "visuals"
        for vf in sorted(vdir.glob("*/visual.json")) if vdir.exists() else []:
            vd = json.loads(vf.read_text(encoding="utf-8"))
            all_errors.extend(validate_json_schema(vd, f"pages/{page_id}/visuals/{vf.parent.name}/visual.json", registry, loaded_schemas))
            schema_files_checked += 1

            # Check tooltip section reference
            vco = vd.get("visual", {}).get("visualContainerObjects", {})
            for tt in vco.get("visualTooltip", []):
                sec = tt.get("properties", {}).get("section")
                if sec and sec not in page_ids:
                    all_errors.append(f"[DANGLING_TOOLTIP] '{vf.parent.name}' references missing tooltip page '{sec}'.")

            # Check nativeQueryRef uniqueness per visual
            qstate = vd.get("visual", {}).get("query", {}).get("queryState", {})
            seen_nq = set()
            for role_state in qstate.values():
                for proj in role_state.get("projections", []):
                    nq = proj.get("nativeQueryRef")
                    if nq in seen_nq:
                        all_warnings.append(f"[DUPLICATE_NATIVE_REF] '{vf.parent.name}' has duplicate nativeQueryRef '{nq}'.")
                    elif nq:
                        seen_nq.add(nq)

            pos = dict(vd.get("position", {}))
            pos["name"] = vd.get("name", vf.parent.name)
            slots.append(pos)

        errs, warns = validate_slots(slots, page_layout_def)
        for e in errs:
            all_errors.append(f"Page '{page_id}': {e}")
        for w in warns:
            all_warnings.append(f"Page '{page_id}': {w}")

    for w in all_warnings:
        print("  WARN:", w)

    if all_errors or (args.strict_gutters and all_warnings):
        print(f"FAIL ({target.name}): {len(all_errors)} errors, {len(all_warnings)} warnings ({schema_files_checked} JSON files schema-checked):")
        for e in all_errors:
            print("  -", e)
        sys.exit(1)

    print(f"PASS ({target.name}): {schema_files_checked} JSON files passed official Microsoft PBIR schemas, 0 layout errors, {len(all_warnings)} warnings.")


if __name__ == "__main__":
    main()
