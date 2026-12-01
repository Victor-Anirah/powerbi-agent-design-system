"""Renders compiled PBIR pages onto their background images as 1280x720 preview PNGs.

Eliminates manual screenshot loops: agents can inspect the generated PNGs directly
to verify visual hierarchy, safe zones, card heights, and margins before opening Desktop.

Usage:
    python validator/render_preview.py dist/compiled/Executive_Retail_Scorecard.Report --out dist/previews
"""
import argparse
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def load_font(size: int):
    for candidate in ("seguisb.ttf", "segoeui.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            continue
    return ImageFont.load_default()


def render_report_previews(report_dir: Path, out_dir: Path) -> list:
    out_dir.mkdir(parents=True, exist_ok=True)
    res_dir = report_dir / "StaticResources" / "RegisteredResources"
    pages_dir = report_dir / "definition" / "pages"
    written = []

    font_sm = load_font(12)
    font_md = load_font(14)

    for page_dir in sorted(p for p in pages_dir.iterdir() if p.is_dir()):
        pmeta = json.loads((page_dir / "page.json").read_text(encoding="utf-8"))
        w = int(pmeta.get("width", 1280))
        h = int(pmeta.get("height", 720))

        # Load page background image if configured
        img = Image.new("RGBA", (w, h), (244, 247, 251, 255))
        bg_objs = pmeta.get("objects", {}).get("background", [])
        if bg_objs:
            item_name = (
                bg_objs[0]
                .get("properties", {})
                .get("image", {})
                .get("image", {})
                .get("url", {})
                .get("expr", {})
                .get("ResourcePackageItem", {})
                .get("ItemName")
            )
            if item_name and (res_dir / item_name).exists():
                bg_img = Image.open(res_dir / item_name).convert("RGBA").resize((w, h), Image.Resampling.LANCZOS)
                img.alpha_composite(bg_img)

        draw = ImageDraw.Draw(img, "RGBA")

        vdir = page_dir / "visuals"
        visuals = []
        for vf in sorted(vdir.glob("*/visual.json")) if vdir.exists() else []:
            vd = json.loads(vf.read_text(encoding="utf-8"))
            visuals.append(vd)
        visuals.sort(key=lambda v: v.get("position", {}).get("z", 0))

        for vd in visuals:
            pos = vd.get("position", {})
            x, y, vw, vh = int(pos["x"]), int(pos["y"]), int(pos["width"]), int(pos["height"])
            vtype = vd.get("visual", {}).get("visualType", "unknown")
            name = vd.get("name", "?")

            if vtype == "textbox":
                fill = (255, 255, 255, 160)
                outline = (148, 163, 184, 180)
            elif vtype == "slicer":
                fill = (255, 255, 255, 235)
                outline = (37, 99, 235, 220)
            elif vtype == "cardVisual":
                fill = (255, 255, 255, 245)
                outline = (15, 41, 74, 200)
            else:
                fill = (255, 255, 255, 235)
                outline = (71, 85, 105, 200)

            draw.rounded_rectangle([x, y, x + vw, y + vh], radius=6, fill=fill, outline=outline, width=2)
            if vtype == "cardVisual":
                draw.rectangle([x, y + 2, x + 4, y + vh - 2], fill=(37, 99, 235, 255))

            label = f"{name} ({vtype}) [{vw}x{vh}]"
            draw.text((x + 10, y + 6), label, fill=(15, 23, 42, 255), font=font_md if vh >= 48 else font_sm)

        out_path = out_dir / f"{page_dir.name}.png"
        img.convert("RGB").save(out_path)
        written.append(out_path)
        print(f"Rendered preview -> {out_path}")

    return written


def main():
    parser = argparse.ArgumentParser(description="Render compiled PBIR pages to preview PNGs")
    parser.add_argument("report_dir", help="Path to compiled <ReportName>.Report folder")
    parser.add_argument("--out", default="dist/previews", help="Output directory for PNG previews")
    args = parser.parse_args()
    render_report_previews(Path(args.report_dir), Path(args.out))


if __name__ == "__main__":
    main()
