"""Compile a simple brand.json into a hackathon-grade Power BI theme.json + _DesignTokens.tmdl.

Usage:
    python tokens/compile_theme.py tokens/brand.example.json --out dist/theme
"""
import argparse
import json
from pathlib import Path


def build_theme(brand: dict) -> dict:
    c = brand["colors"]
    font = brand.get("fontFace", "Segoe UI")
    radius = brand.get("radius", 8)
    data_colors = brand.get("dataColors", [
        c["primary"], c["accent"], c["secondary"], c["positive"], c["warning"], c["negative"]
    ])

    return {
        "name": brand.get("name", "Compiled Design System Theme"),
        "dataColors": data_colors,
        "good": c["positive"],
        "bad": c["negative"],
        "neutral": c["warning"],
        "maximum": c["primary"],
        "center": c["accent"],
        "minimum": c["track"],
        "background": c["surface"],
        "foreground": c["textPrimary"],
        "tableAccent": c["border"],
        "firstLevelElements": c["textPrimary"],
        "secondLevelElements": c["textMuted"],
        "thirdLevelElements": c["neutral"],
        "secondaryBackground": c["canvas"],
        "textClasses": {
            "callout": {"fontFace": font, "fontSize": 22, "color": c["textPrimary"]},
            "title": {"fontFace": font, "fontSize": 12, "color": c["textPrimary"]},
            "header": {"fontFace": font, "fontSize": 10, "color": c["textMuted"]},
            "label": {"fontFace": font, "fontSize": 9, "color": c["textMuted"]}
        },
        "visualStyles": {
            "*": {
                "*": {
                    "background": [{"show": True, "color": {"solid": {"color": c["surface"]}}, "transparency": 0}],
                    "border": [{"show": True, "color": {"solid": {"color": c["border"]}}, "radius": radius}],
                    "dropShadow": [{"show": False}],
                    "title": [{"show": True, "fontColor": {"solid": {"color": c["textPrimary"]}}, "fontFamily": font, "fontSize": 11, "titleWrap": True}],
                    "subTitle": [{"show": True, "fontColor": {"solid": {"color": c["textMuted"]}}, "fontFamily": font, "fontSize": 9}],
                    "padding": [{"top": 8, "bottom": 8, "left": 10, "right": 10}],
                    "legend": [{"show": True, "position": "Top"}],
                    "valueAxis": [{"fontFamily": font, "fontSize": 9, "gridlineShow": True, "gridlineColor": {"solid": {"color": c["track"]}}, "showAxisTitle": False}],
                    "categoryAxis": [{"fontFamily": font, "fontSize": 9, "gridlineShow": False, "showAxisTitle": False}]
                }
            },
            "page": {
                "*": {
                    "background": [{"color": {"solid": {"color": c["canvas"]}}, "transparency": 0}],
                    "outspace": [{"color": {"solid": {"color": c["canvas"]}}}]
                }
            },
            "cardVisual": {
                "*": {
                    "border": [{"show": True, "color": {"solid": {"color": c["border"]}}, "radius": radius, "$id": "default"}],
                    "fillCustom": [{"show": True, "fillColor": {"solid": {"color": c["surface"]}}, "transparency": 0, "$id": "default"}],
                    "accentBar": [{"show": True, "position": "Left", "width": 4, "color": {"solid": {"color": c["accent"]}}, "$id": "default"}],
                    "label": [{"show": True, "fontSize": 9.5, "fontColor": {"solid": {"color": c["textMuted"]}}, "position": "aboveValue", "$id": "default"}],
                    "value": [{"bold": True, "fontSize": 22, "fontColor": {"solid": {"color": c["textPrimary"]}}, "fontFamily": font, "$id": "default"}],
                    "referenceLabelValue": [{"show": True, "valueBold": True, "valueFontSize": 9.5, "$id": "default"}],
                    "layout": [{"cellPadding": 12, "verticalAlignment": "top"}]
                }
            },
            "tableEx": {
                "*": {
                    "grid": [{"rowPadding": 5, "imageHeight": 22, "imageWidth": 130, "gridHorizontal": True, "gridHorizontalColor": {"solid": {"color": c["track"]}}, "gridVertical": False}],
                    "columnHeaders": [{"backColor": {"solid": {"color": c["canvas"]}}, "fontColor": {"solid": {"color": c["textPrimary"]}}, "fontFamily": f"{font} Semibold", "fontSize": 9.5}],
                    "values": [{"backColor": {"solid": {"color": c["surface"]}}, "backColorSecondary": {"solid": {"color": c["canvas"]}}, "fontColor": {"solid": {"color": c["textPrimary"]}}, "fontSize": 9.5}],
                    "total": [{"backColor": {"solid": {"color": c["canvas"]}}, "fontColor": {"solid": {"color": c["textPrimary"]}}, "bold": True}]
                },
                "Table Compact": {
                    "grid": [{"rowPadding": 4, "imageHeight": 18, "imageWidth": 120, "gridHorizontal": True, "gridHorizontalColor": {"solid": {"color": c["track"]}}, "gridVertical": False}],
                    "values": [{"fontSize": 9, "backColor": {"solid": {"color": c["surface"]}}, "backColorSecondary": {"solid": {"color": c["canvas"]}}}]
                },
                "Table Airy": {
                    "grid": [{"rowPadding": 8, "imageHeight": 26, "imageWidth": 140, "gridHorizontal": True, "gridHorizontalColor": {"solid": {"color": c["track"]}}, "gridVertical": False}]
                }
            },
            "pivotTable": {
                "*": {
                    "grid": [{"rowPadding": 5, "imageHeight": 22, "imageWidth": 130, "gridHorizontal": True, "gridHorizontalColor": {"solid": {"color": c["track"]}}, "gridVertical": False}],
                    "columnHeaders": [{"backColor": {"solid": {"color": c["canvas"]}}, "fontColor": {"solid": {"color": c["textPrimary"]}}, "fontFamily": f"{font} Semibold", "fontSize": 9.5}],
                    "rowHeaders": [{"fontFamily": f"{font} Semibold", "fontColor": {"solid": {"color": c["textPrimary"]}}, "fontSize": 9.5}],
                    "values": [{"backColor": {"solid": {"color": c["surface"]}}, "backColorSecondary": {"solid": {"color": c["surface"]}}, "fontColor": {"solid": {"color": c["textPrimary"]}}, "fontSize": 9.5}]
                }
            },
            "slicer": {
                "*": {
                    "background": [{"show": False}],
                    "border": [{"show": False}],
                    "header": [{"show": True, "fontColor": {"solid": {"color": c["textMuted"]}}, "textSize": 8.5}],
                    "items": [{"fontColor": {"solid": {"color": c["textPrimary"]}}, "background": {"solid": {"color": c["surface"]}}, "textSize": 9}],
                    "data": [{"mode": "Dropdown"}]
                }
            },
            "pageNavigator": {
                "*": {
                    "background": [{"show": False}],
                    "border": [{"show": False}],
                    "shape": [{"tileShape": "rectangle", "rectangleRoundedCurve": 6, "$id": "default"}],
                    "fill": [
                        {"show": True, "fillColor": {"solid": {"color": c["sidebar"]}}, "transparency": 100, "$id": "default"},
                        {"show": True, "fillColor": {"solid": {"color": c["accent"]}}, "transparency": 80, "$id": "hover"},
                        {"show": True, "fillColor": {"solid": {"color": c["accent"]}}, "transparency": 0, "$id": "selected"}
                    ],
                    "text": [
                        {"show": True, "fontColor": {"solid": {"color": c["track"]}}, "fontSize": 10, "$id": "default"},
                        {"show": True, "fontColor": {"solid": {"color": c["surface"]}}, "fontSize": 10, "bold": True, "$id": "selected"}
                    ]
                }
            },
            "textbox": {
                "*": {
                    "background": [{"show": False}],
                    "border": [{"show": False}],
                    "padding": [{"top": 0, "bottom": 0, "left": 0, "right": 0}]
                }
            }
        }
    }


def hex_to_rgb_css(hex_val: str) -> str:
    h = hex_val.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgb({r},{g},{b})"


def build_tmdl_tokens(brand: dict) -> str:
    c = brand["colors"]
    token_map = [
        ("Token Primary", c["primary"]),
        ("Token Accent", c["accent"]),
        ("Token Secondary", c["secondary"]),
        ("Token Positive", c["positive"]),
        ("Token Negative", c["negative"]),
        ("Token Warning", c["warning"]),
        ("Token Neutral", c["neutral"]),
        ("Token Track", c["track"]),
        ("Token Surface", c["surface"]),
        ("Token Text", c["textPrimary"]),
        ("Token Text Muted", c["textMuted"]),
    ]
    lines = [
        "table _DesignTokens",
        "\tlineageTag: 00000000-0000-0000-0000-000000000101",
        "",
        "\tcolumn Token",
        "\t\tdataType: string",
        "\t\tisHidden",
        "\t\tlineageTag: 00000000-0000-0000-0000-000000000102",
        "\t\tsummarizeBy: none",
        "\t\tsourceColumn: Token",
        ""
    ]
    for name, hex_val in token_map:
        rgb_val = hex_to_rgb_css(hex_val)
        lines.append(f"\tmeasure '{name}' = \"{rgb_val}\"")
        lines.append("\t\tdisplayFolder: Design Tokens (SVG)")
        lines.append("")
        lines.append(f"\tmeasure '{name} Hex' = \"{hex_val}\"")
        lines.append("\t\tdisplayFolder: Design Tokens (Native)")
        lines.append("")
    lines.extend([
        "\tpartition _DesignTokens = calculated",
        "\t\tmode: import",
        "\t\tsource = ROW(\"Token\", \"Init\")",
        ""
    ])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Compile brand.json into Power BI theme.json and _DesignTokens.tmdl")
    parser.add_argument("brand_json", help="Path to brand.json")
    parser.add_argument("--out", default="dist/theme", help="Output directory")
    args = parser.parse_args()

    brand = json.loads(Path(args.brand_json).read_text(encoding="utf-8"))
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    theme_path = out_dir / "theme.json"
    tmdl_path = out_dir / "_DesignTokens.tmdl"

    theme_path.write_text(json.dumps(build_theme(brand), indent=2), encoding="utf-8")
    tmdl_path.write_text(build_tmdl_tokens(brand), encoding="utf-8")

    print(f"Compiled theme -> {theme_path}")
    print(f"Compiled DAX tokens -> {tmdl_path}")


if __name__ == "__main__":
    main()
