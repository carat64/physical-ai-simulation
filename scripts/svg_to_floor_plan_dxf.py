"""
Convert an SVG floor plan (edited in PowerPoint) back to DXF.

This reads the SVG exported from PowerPoint and reconstructs a DXF file
that can be opened in FreeCAD or used to update our USD generators.

Usage:
    python svg_to_floor_plan_dxf.py
    python svg_to_floor_plan_dxf.py --input docs/floor_plan_edited.svg
    python svg_to_floor_plan_dxf.py --input docs/floor_plan_edited.svg --output docs/floor_plan_edited.dxf

PowerPoint export workflow:
    1. Edit the floor plan in PowerPoint
    2. Select all floor plan shapes
    3. Right-click > "Save as Picture" > choose SVG format
    4. Save as docs/floor_plan_edited.svg
    5. Run this script

Notes on PowerPoint SVG export:
    - PowerPoint exports shapes as SVG paths, rects, polygons, etc.
    - Colors are preserved, which we use to map back to DXF layers
    - Text is preserved as SVG text elements
    - The coordinate system may differ from our original — this script
      handles the transformation back to DXF coordinates (feet)
"""

import argparse
import os
import sys
import re
import math
import xml.etree.ElementTree as ET
import ezdxf
from ezdxf import units

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS_DIR = os.path.join(PROJECT_DIR, "docs")

# Map SVG colors back to DXF layers (reverse of floor_plan_to_svg.py)
COLOR_TO_LAYER = {
    "#333333": "WALLS_EXTERIOR",
    "#666666": "WALLS_INTERIOR",
    "#22aa22": "DOORS",
    "#22AA22": "DOORS",
    "#3366cc": "FURNITURE",
    "#3366CC": "FURNITURE",
    "#cc33cc": "EQUIPMENT",
    "#CC33CC": "EQUIPMENT",
    "#cc3333": "DIMENSIONS",
    "#CC3333": "DIMENSIONS",
    "#cc9900": "LABELS",
    "#CC9900": "LABELS",
    "#00aaaa": "CAMERAS",
    "#00AAAA": "CAMERAS",
    "#222222": "ROOM_LABELS",
    "#000000": "TITLE",
}

# DXF layer colors
LAYER_DXF_COLORS = {
    "WALLS_EXTERIOR": 7,
    "WALLS_INTERIOR": 8,
    "DOORS": 3,
    "FURNITURE": 5,
    "EQUIPMENT": 6,
    "DIMENSIONS": 1,
    "LABELS": 2,
    "CAMERAS": 4,
    "ROOM_LABELS": 7,
    "TITLE": 7,
}

SVG_NS = {"svg": "http://www.w3.org/2000/svg"}


def parse_color(style_or_attr):
    """Extract a hex color from SVG style string or attribute."""
    if not style_or_attr:
        return None
    # Check for direct hex color
    match = re.search(r'#[0-9a-fA-F]{6}', str(style_or_attr))
    if match:
        return match.group(0)
    # Check style attribute
    for prop in ["stroke", "fill", "color"]:
        match = re.search(rf'{prop}\s*:\s*(#[0-9a-fA-F]{{6}})', str(style_or_attr))
        if match:
            return match.group(1)
    return None


def color_to_layer(color):
    """Map a color to a DXF layer name."""
    if not color:
        return "OTHER"
    color_upper = color.upper()
    color_lower = color.lower()
    for key, layer in COLOR_TO_LAYER.items():
        if key.upper() == color_upper:
            return layer
    return "OTHER"


def get_element_color(elem):
    """Get the primary color of an SVG element."""
    # Check stroke first, then fill, then style
    for attr in ["stroke", "fill"]:
        val = elem.get(attr)
        if val and val != "none" and val != "white":
            color = parse_color(val)
            if color:
                return color
    style = elem.get("style", "")
    color = parse_color(style)
    return color


def parse_svg_points(points_str):
    """Parse SVG points attribute into list of (x, y) tuples."""
    points = []
    nums = re.findall(r'[-+]?[0-9]*\.?[0-9]+(?:[eE][-+]?[0-9]+)?', points_str)
    for i in range(0, len(nums) - 1, 2):
        points.append((float(nums[i]), float(nums[i+1])))
    return points


def generate(input_svg=None, output_dxf=None):
    if input_svg is None:
        input_svg = os.path.join(DOCS_DIR, "floor_plan_edited.svg")
    if output_dxf is None:
        output_dxf = input_svg.replace(".svg", ".dxf")

    if not os.path.exists(input_svg):
        print(f"Error: {input_svg} not found.")
        print(f"Expected an SVG file exported from PowerPoint.")
        print(f"If you haven't edited yet, the original is at: docs/floor_plan.svg")
        sys.exit(1)

    # Parse SVG
    tree = ET.parse(input_svg)
    root = tree.getroot()

    # Get SVG dimensions
    svg_width = float(re.findall(r'[\d.]+', root.get("width", "1000"))[0])
    svg_height = float(re.findall(r'[\d.]+', root.get("height", "800"))[0])

    # Parse viewBox if present
    viewbox = root.get("viewBox")
    if viewbox:
        vb = [float(x) for x in viewbox.split()]
        vb_x, vb_y, vb_w, vb_h = vb
    else:
        vb_x, vb_y, vb_w, vb_h = 0, 0, svg_width, svg_height

    # Create DXF
    doc = ezdxf.new("R2010")
    doc.units = units.FT
    msp = doc.modelspace()

    # Create layers
    for layer, color in LAYER_DXF_COLORS.items():
        doc.layers.add(layer, color=color)
    doc.layers.add("OTHER", color=7)

    # Scale factor: SVG pixels to DXF feet
    # Our original SVG used scale=15 pixels per foot
    # But PowerPoint may have resized, so we compute from the viewBox
    # The original building is ~72 feet wide in DXF space
    # We'll detect scale from the SVG dimensions
    scale_factor = 1.0 / 15.0  # default: 15 px per foot

    def to_dxf_x(svg_x):
        return (svg_x - vb_x) * scale_factor

    def to_dxf_y(svg_y):
        # SVG Y is flipped (top=0), DXF Y increases upward
        return (vb_h - (svg_y - vb_y)) * scale_factor

    elements_processed = 0

    # Walk all elements recursively
    for elem in root.iter():
        tag = elem.tag.split("}")[-1] if "}" in elem.tag else elem.tag
        color = get_element_color(elem)
        layer = color_to_layer(color)

        try:
            if tag == "line":
                x1 = float(elem.get("x1", 0))
                y1 = float(elem.get("y1", 0))
                x2 = float(elem.get("x2", 0))
                y2 = float(elem.get("y2", 0))
                msp.add_line(
                    (to_dxf_x(x1), to_dxf_y(y1)),
                    (to_dxf_x(x2), to_dxf_y(y2)),
                    dxfattribs={"layer": layer}
                )
                elements_processed += 1

            elif tag == "polyline":
                points_str = elem.get("points", "")
                points = parse_svg_points(points_str)
                if len(points) >= 2:
                    dxf_points = [(to_dxf_x(x), to_dxf_y(y)) for x, y in points]
                    msp.add_lwpolyline(dxf_points, dxfattribs={"layer": layer})
                    elements_processed += 1

            elif tag == "polygon":
                points_str = elem.get("points", "")
                points = parse_svg_points(points_str)
                if len(points) >= 3:
                    dxf_points = [(to_dxf_x(x), to_dxf_y(y)) for x, y in points]
                    dxf_points.append(dxf_points[0])  # close
                    msp.add_lwpolyline(dxf_points, dxfattribs={"layer": layer},
                                       close=True)
                    elements_processed += 1

            elif tag == "rect":
                x = float(elem.get("x", 0))
                y = float(elem.get("y", 0))
                w = float(elem.get("width", 0))
                h = float(elem.get("height", 0))
                if w > 0 and h > 0:
                    corners = [
                        (to_dxf_x(x), to_dxf_y(y)),
                        (to_dxf_x(x + w), to_dxf_y(y)),
                        (to_dxf_x(x + w), to_dxf_y(y + h)),
                        (to_dxf_x(x), to_dxf_y(y + h)),
                        (to_dxf_x(x), to_dxf_y(y)),  # close
                    ]
                    msp.add_lwpolyline(corners, dxfattribs={"layer": layer}, close=True)
                    elements_processed += 1

            elif tag == "text":
                x = float(elem.get("x", 0))
                y = float(elem.get("y", 0))
                text_content = elem.text or ""
                # Also check tspan children
                for tspan in elem:
                    if tspan.text:
                        text_content += tspan.text
                if text_content.strip():
                    font_size = float(re.findall(r'[\d.]+',
                                      elem.get("font-size", "12"))[0])
                    dxf_height = font_size * scale_factor * 0.8
                    msp.add_text(
                        text_content.strip(),
                        height=max(dxf_height, 0.3),
                        dxfattribs={"layer": layer, "insert": (to_dxf_x(x), to_dxf_y(y))}
                    )
                    elements_processed += 1

            elif tag == "path":
                # SVG paths from PowerPoint — parse move/line commands
                d = elem.get("d", "")
                if d:
                    # Simple path parsing: M, L, Z commands
                    points = []
                    commands = re.findall(r'([MLHVZCQAmlhvzcqa])\s*([-\d.,\s]*)', d)
                    cx, cy = 0, 0
                    for cmd, args in commands:
                        nums = [float(n) for n in re.findall(
                            r'[-+]?[0-9]*\.?[0-9]+(?:[eE][-+]?[0-9]+)?', args)]
                        if cmd == 'M' and len(nums) >= 2:
                            cx, cy = nums[0], nums[1]
                            points.append((to_dxf_x(cx), to_dxf_y(cy)))
                        elif cmd == 'm' and len(nums) >= 2:
                            cx += nums[0]
                            cy += nums[1]
                            points.append((to_dxf_x(cx), to_dxf_y(cy)))
                        elif cmd == 'L':
                            for i in range(0, len(nums) - 1, 2):
                                cx, cy = nums[i], nums[i+1]
                                points.append((to_dxf_x(cx), to_dxf_y(cy)))
                        elif cmd == 'l':
                            for i in range(0, len(nums) - 1, 2):
                                cx += nums[i]
                                cy += nums[i+1]
                                points.append((to_dxf_x(cx), to_dxf_y(cy)))
                        elif cmd == 'H':
                            cx = nums[0]
                            points.append((to_dxf_x(cx), to_dxf_y(cy)))
                        elif cmd == 'h':
                            cx += nums[0]
                            points.append((to_dxf_x(cx), to_dxf_y(cy)))
                        elif cmd == 'V':
                            cy = nums[0]
                            points.append((to_dxf_x(cx), to_dxf_y(cy)))
                        elif cmd == 'v':
                            cy += nums[0]
                            points.append((to_dxf_x(cx), to_dxf_y(cy)))
                        elif cmd in ('Z', 'z'):
                            if points:
                                points.append(points[0])

                    if len(points) >= 2:
                        msp.add_lwpolyline(points, dxfattribs={"layer": layer})
                        elements_processed += 1

        except Exception as e:
            pass

    doc.saveas(output_dxf)
    print(f"Generated: {output_dxf}")
    print(f"Processed {elements_processed} SVG elements into DXF entities")
    print(f"Open in FreeCAD: File > Open > {output_dxf}")
    return output_dxf


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Convert SVG floor plan back to DXF")
    parser.add_argument("--input", default=None,
                        help="Input SVG file (default: docs/floor_plan_edited.svg)")
    parser.add_argument("--output", default=None,
                        help="Output DXF file (default: same name as input with .dxf)")
    args = parser.parse_args()
    generate(args.input, args.output)
