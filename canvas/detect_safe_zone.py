"""Detect the safe content bounding box and navigation rail from any Power BI background image.

Usage:
    python canvas/detect_safe_zone.py path/to/background.png --canvas-width 1280 --canvas-height 720
"""
import argparse
import json
from pathlib import Path


def detect_zones(image_path: str, canvas_w: int = 1280, canvas_h: int = 720, padding: int = 14, gutter: int = 12) -> dict:
    from PIL import Image

    img = Image.open(image_path).convert("L")
    w, h = img.size
    pixels = img.load()

    # Sample bright pixels (> 200 luminance) to find the main light content card/canvas
    bright_xs = []
    bright_ys = []
    step_x = max(1, w // 320)
    step_y = max(1, h // 180)

    for y in range(0, h, step_y):
        for x in range(0, w, step_x):
            if pixels[x, y] >= 200:
                bright_xs.append(x)
                bright_ys.append(y)

    if not bright_xs:
        return {
            "detected": False,
            "note": "No distinct light content panel detected; falling back to full_canvas safe zone.",
            "source_image_size": {"width": w, "height": h},
            "canvas": {"width": canvas_w, "height": canvas_h},
            "gutter": gutter,
            "zones": {
                "nav_rail": None,
                "header_bar": {"x": padding, "y": 14, "width": canvas_w - 2 * padding, "height": 50},
                "content_canvas": {"x": padding, "y": 72, "width": canvas_w - 2 * padding, "height": canvas_h - 108},
                "footer_strip": {"x": padding, "y": canvas_h - 32, "width": canvas_w - 2 * padding, "height": 26},
            },
        }

    # Trim 1st/99th percentile to ignore stray white pixels (such as stars/logos on dark sidebars)
    bright_xs.sort()
    bright_ys.sort()
    x0 = bright_xs[int(len(bright_xs) * 0.01)]
    x1 = bright_xs[int(len(bright_xs) * 0.99)]
    y0 = bright_ys[int(len(bright_ys) * 0.01)]
    y1 = bright_ys[int(len(bright_ys) * 0.99)]

    sx = canvas_w / w
    sy = canvas_h / h

    box_x = round(x0 * sx) + padding
    box_y = round(y0 * sy) + padding
    box_right = round(x1 * sx) - padding
    box_bottom = round(y1 * sy) - padding
    box_w = max(100, box_right - box_x)
    box_h = max(100, box_bottom - box_y)

    header_h = 52
    footer_h = 26
    content_y = box_y + header_h + gutter
    content_h = box_h - header_h - footer_h - (2 * gutter)

    zones = {
        "header_bar": {"x": box_x, "y": box_y, "width": box_w, "height": header_h},
        "content_canvas": {"x": box_x, "y": content_y, "width": box_w, "height": content_h},
        "footer_strip": {"x": box_x, "y": box_bottom - footer_h, "width": box_w, "height": footer_h},
    }

    # If the content box starts meaningfully to the right, expose the left navigation rail
    rail_width = round(x0 * sx)
    if rail_width >= 100:
        zones["nav_rail"] = {
            "x": 14,
            "y": 110,
            "width": rail_width - 32,
            "height": canvas_h - 180,
        }
    else:
        zones["nav_rail"] = None

    return {
        "detected": True,
        "source_image_size": {"width": w, "height": h},
        "canvas": {"width": canvas_w, "height": canvas_h},
        "gutter": gutter,
        "zones": zones,
    }


def main():
    parser = argparse.ArgumentParser(description="Detect safe-zone bounding boxes from a Power BI background image")
    parser.add_argument("image", help="Path to background image (PNG/JPG)")
    parser.add_argument("--canvas-width", type=int, default=1280)
    parser.add_argument("--canvas-height", type=int, default=720)
    parser.add_argument("--out", help="Optional path to write detected layout JSON")
    args = parser.parse_args()

    result = detect_zones(args.image, args.canvas_width, args.canvas_height)
    output = json.dumps(result, indent=2)
    if args.out:
        Path(args.out).write_text(output, encoding="utf-8")
        print(f"Wrote detected layout -> {args.out}")
    else:
        print(output)


if __name__ == "__main__":
    main()
