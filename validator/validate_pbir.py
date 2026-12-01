"""Local PBIR & Archetype Validator: checks schema, bounds, overlaps, and required footnotes.

Usage:
    python validator/validate_pbir.py archetypes/executive_summary.json --layout left_rail
    python validator/validate_pbir.py path/to/MyReport.Report --layout left_rail
"""
import argparse
import json
import sys
from pathlib import Path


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


def validate_slots(slots: list, layout_def: dict) -> list:
    errors = []
    zones = layout_def["zones"]
    canvas = layout_def["canvas"]

    # 1. Check canvas bounds and zone bounds
    for s in slots:
        sid = s.get("id") or s.get("name", "unknown")
        if s["x"] < 0 or s["y"] < 0 or s["x"] + s["width"] > canvas["width"] or s["y"] + s["height"] > canvas["height"]:
            errors.append(f"[OUT_OF_CANVAS] '{sid}' exceeds {canvas['width']}x{canvas['height']}")
        zname = s.get("zone")
        if zname and zname in zones and zones[zname]:
            if not inside_zone(s, zones[zname]):
                errors.append(f"[OUT_OF_ZONE] '{sid}' exceeds zone '{zname}' ({zones[zname]})")

    # 2. Check pairwise overlaps
    for i in range(len(slots)):
        for j in range(i + 1, len(slots)):
            a, b = slots[i], slots[j]
            if rects_overlap(a, b):
                aid = a.get("id") or a.get("name")
                bid = b.get("id") or b.get("name")
                errors.append(f"[OVERLAP] '{aid}' overlaps '{bid}'")

    # 3. Check mandatory provenance footnote (not required on compact 320x240 Tooltip pages)
    if layout_def.get("canvas", {}).get("width", 1280) > 400 or "footer_strip" in zones:
        has_footer = any(
            s.get("zone") == "footer_strip" or "footer" in (s.get("id") or s.get("name", "")).lower()
            for s in slots
        )
        if not has_footer:
            errors.append("[MISSING_FOOTNOTE] No provenance footnote visual detected in footer_strip.")

    return errors


def main():
    parser = argparse.ArgumentParser(description="Validate PBIR report folder or archetype JSON")
    parser.add_argument("target", help="Path to an archetype JSON file or a PBIR .Report folder")
    parser.add_argument("--layout", default="left_rail", help="Layout preset name in canvas/layouts.json")
    parser.add_argument("--layouts-file", default=str(Path(__file__).resolve().parent.parent / "canvas" / "layouts.json"))
    args = parser.parse_args()

    layouts = json.loads(Path(args.layouts_file).read_text(encoding="utf-8"))
    if args.layout not in layouts:
        print(f"ERROR: Unknown layout '{args.layout}'. Available: {list(layouts.keys())}")
        sys.exit(1)
    layout_def = layouts[args.layout]

    target = Path(args.target)
    if target.is_file():
        data = json.loads(target.read_text(encoding="utf-8"))
        slots = data.get("slots", [])
        errors = validate_slots(slots, layout_def)
        if errors:
            print(f"FAIL ({target.name}):")
            for e in errors:
                print("  -", e)
            sys.exit(1)
        print(f"PASS ({target.name}): {len(slots)} visuals validated with 0 overlaps and 0 out-of-bounds errors.")
    elif target.is_dir():
        visual_files = list(target.glob("definition/pages/*/visuals/*/visual.json"))
        if not visual_files:
            print(f"WARN: No PBIR visual.json files found under {target}")
            sys.exit(1)
        by_page = {}
        for vf in visual_files:
            page_id = vf.parent.parent.parent.name
            vd = json.loads(vf.read_text(encoding="utf-8"))
            pos = vd.get("position", {})
            pos["name"] = vd.get("name", vf.parent.name)
            by_page.setdefault(page_id, []).append(pos)
        all_ok = True
        for page_id, slots in by_page.items():
            page_json_path = target / "definition" / "pages" / page_id / "page.json"
            page_layout_def = layout_def
            if page_json_path.exists():
                pmeta = json.loads(page_json_path.read_text(encoding="utf-8"))
                if pmeta.get("type") == "Tooltip" and "tooltip" in layouts:
                    page_layout_def = layouts["tooltip"]
            errs = validate_slots(slots, page_layout_def)
            if errs:
                all_ok = False
                print(f"FAIL (Page {page_id}):")
                for e in errs:
                    print("  -", e)
            else:
                print(f"PASS (Page {page_id}): {len(slots)} visuals validated cleanly.")
        sys.exit(0 if all_ok else 1)
    else:
        print(f"ERROR: Target not found: {target}")
        sys.exit(1)


if __name__ == "__main__":
    main()
