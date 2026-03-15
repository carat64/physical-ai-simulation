"""
Convert the floor plan DXF to SVG for PowerPoint editing.

The SVG uses grouped layers matching the DXF layers, with colors that
display well in PowerPoint. The coordinate system is flipped so North
is at the top of the page (matching the architectural convention).

Usage:
    python floor_plan_to_svg.py
    # Input:  docs/floor_plan.dxf
    # Output: docs/floor_plan.svg

Then in PowerPoint:
    Insert > Pictures > This Device > select floor_plan.svg
    Or drag and drop the SVG file onto a slide.
    Right-click the SVG > "Convert to Shape" to make it editable.
    Now you can select, move, recolor, resize individual elements.
"""

import os
import sys
import math
import ezdxf
import svgwrite

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS_DIR = os.path.join(PROJECT_DIR, "docs")

# DXF layer -> SVG color mapping
LAYER_COLORS = {
    "WALLS_EXTERIOR": "#333333",
    "WALLS_INTERIOR": "#666666",
    "DOORS":          "#22AA22",
    "FURNITURE":      "#3366CC",
    "EQUIPMENT":      "#CC33CC",
    "DIMENSIONS":     "#CC3333",
    "LABELS":         "#CC9900",
    "CAMERAS":        "#00AAAA",
    "ROOM_LABELS":    "#222222",
    "TITLE":          "#000000",
    "HATCHING":       "#CCCCCC",
}

LAYER_STROKE_WIDTH = {
    "WALLS_EXTERIOR": 3,
    "WALLS_INTERIOR": 2.5,
    "DOORS":          1.5,
    "FURNITURE":      1.5,
    "EQUIPMENT":      1.5,
    "DIMENSIONS":     0.8,
    "LABELS":         0,
    "CAMERAS":        1.5,
    "ROOM_LABELS":    0,
    "TITLE":          0,
    "HATCHING":       0.5,
}


def get_layer_color(layer_name):
    return LAYER_COLORS.get(layer_name, "#000000")


def get_stroke_width(layer_name):
    return LAYER_STROKE_WIDTH.get(layer_name, 1)


def generate():
    dxf_path = os.path.join(DOCS_DIR, "floor_plan.dxf")
    svg_path = os.path.join(DOCS_DIR, "floor_plan.svg")

    if not os.path.exists(dxf_path):
        print(f"Error: {dxf_path} not found. Run gen_floor_plan_dxf.py first.")
        sys.exit(1)

    doc = ezdxf.readfile(dxf_path)
    msp = doc.modelspace()

    # Compute bounding box
    min_x = min_y = float('inf')
    max_x = max_y = float('-inf')

    entities = list(msp)
    for entity in entities:
        try:
            if entity.dxftype() == "LWPOLYLINE":
                for x, y, *_ in entity.get_points(format="xy"):
                    min_x, min_y = min(min_x, x), min(min_y, y)
                    max_x, max_y = max(max_x, x), max(max_y, y)
            elif entity.dxftype() == "LINE":
                for pt in [entity.dxf.start, entity.dxf.end]:
                    min_x, min_y = min(min_x, pt.x), min(min_y, pt.y)
                    max_x, max_y = max(max_x, pt.x), max(max_y, pt.y)
            elif entity.dxftype() == "ARC":
                cx, cy = entity.dxf.center.x, entity.dxf.center.y
                r = entity.dxf.radius
                min_x, min_y = min(min_x, cx - r), min(min_y, cy - r)
                max_x, max_y = max(max_x, cx + r), max(max_y, cy + r)
            elif entity.dxftype() in ("TEXT", "MTEXT"):
                pt = entity.dxf.insert
                min_x, min_y = min(min_x, pt.x), min(min_y, pt.y)
                max_x, max_y = max(max_x, pt.x + 5), max(max_y, pt.y + 1)
        except Exception:
            pass

    # Add padding
    pad = 3  # feet
    min_x -= pad
    min_y -= pad
    max_x += pad
    max_y += pad

    width = max_x - min_x
    height = max_y - min_y

    # SVG dimensions (scale to reasonable pixel size for PowerPoint)
    # PowerPoint slides are 13.33" x 7.5" at 96 DPI → ~1280 x 720 px
    # We'll make the SVG larger for quality
    scale = 15  # pixels per foot
    svg_w = width * scale
    svg_h = height * scale

    dwg = svgwrite.Drawing(svg_path, size=(f"{svg_w}px", f"{svg_h}px"),
                           viewBox=f"0 0 {svg_w} {svg_h}")

    # White background
    dwg.add(dwg.rect(insert=(0, 0), size=(svg_w, svg_h), fill="white"))

    def tx(x):
        """Transform DXF X to SVG X."""
        return (x - min_x) * scale

    def ty(y):
        """Transform DXF Y to SVG Y (flip vertical so North is up)."""
        return (max_y - y) * scale

    # Create SVG groups for each layer
    layer_groups = {}
    for layer_name in LAYER_COLORS:
        g = dwg.g(id=layer_name)
        dwg.add(g)
        layer_groups[layer_name] = g

    # Default group for unlayered entities
    default_group = dwg.g(id="OTHER")
    dwg.add(default_group)

    for entity in entities:
        layer = entity.dxf.layer if hasattr(entity.dxf, 'layer') else "OTHER"
        group = layer_groups.get(layer, default_group)
        color = get_layer_color(layer)
        sw = get_stroke_width(layer) * (scale / 15)

        try:
            if entity.dxftype() == "LWPOLYLINE":
                points = [(tx(x), ty(y)) for x, y, *_ in entity.get_points(format="xy")]
                if len(points) >= 2:
                    is_closed = entity.close
                    if is_closed and len(points) > 2:
                        # Draw as filled rectangle for walls
                        if "WALL" in layer:
                            group.add(dwg.polygon(points, fill=color, fill_opacity=0.3,
                                                  stroke=color, stroke_width=sw))
                        else:
                            group.add(dwg.polygon(points, fill="none",
                                                  stroke=color, stroke_width=sw))
                    else:
                        group.add(dwg.polyline(points, fill="none",
                                               stroke=color, stroke_width=sw))

            elif entity.dxftype() == "LINE":
                x1, y1 = tx(entity.dxf.start.x), ty(entity.dxf.start.y)
                x2, y2 = tx(entity.dxf.end.x), ty(entity.dxf.end.y)
                group.add(dwg.line((x1, y1), (x2, y2),
                                   stroke=color, stroke_width=sw))

            elif entity.dxftype() == "ARC":
                cx_dxf, cy_dxf = entity.dxf.center.x, entity.dxf.center.y
                r = entity.dxf.radius * scale
                start_angle = math.radians(entity.dxf.start_angle)
                end_angle = math.radians(entity.dxf.end_angle)

                # SVG arc: compute start and end points
                sx = tx(cx_dxf + entity.dxf.radius * math.cos(start_angle))
                sy = ty(cy_dxf + entity.dxf.radius * math.sin(start_angle))
                ex = tx(cx_dxf + entity.dxf.radius * math.cos(end_angle))
                ey = ty(cy_dxf + entity.dxf.radius * math.sin(end_angle))

                # Determine arc sweep
                angle_diff = end_angle - start_angle
                if angle_diff < 0:
                    angle_diff += 2 * math.pi
                large_arc = 1 if angle_diff > math.pi else 0
                # SVG Y is flipped, so sweep direction reverses
                sweep = 0

                path_data = f"M {sx},{sy} A {r},{r} 0 {large_arc},{sweep} {ex},{ey}"
                group.add(dwg.path(d=path_data, fill="none",
                                   stroke=color, stroke_width=sw))

            elif entity.dxftype() in ("TEXT", "MTEXT"):
                text = entity.dxf.text if entity.dxftype() == "TEXT" else entity.text
                if not text:
                    continue
                pt = entity.dxf.insert
                x_svg, y_svg = tx(pt.x), ty(pt.y)
                font_size = entity.dxf.height * scale * 0.9

                # Determine text anchor from alignment
                anchor = "middle"
                if hasattr(entity.dxf, 'halign'):
                    halign = entity.dxf.halign
                    if halign == 0:
                        anchor = "start"
                    elif halign == 2:
                        anchor = "end"

                # Use alignment point if available
                if hasattr(entity.dxf, 'align_point') and entity.dxf.align_point is not None:
                    apt = entity.dxf.align_point
                    x_svg, y_svg = tx(apt.x), ty(apt.y)

                group.add(dwg.text(text, insert=(x_svg, y_svg),
                                   fill=color, font_size=font_size,
                                   font_family="Arial", text_anchor=anchor,
                                   dominant_baseline="middle"))

            elif entity.dxftype() == "DIMENSION":
                # Dimensions are complex — skip the entity itself,
                # the associated geometry block handles the lines
                pass

        except Exception as e:
            # Skip problematic entities
            pass

    # Add legend
    legend_x = svg_w - 200
    legend_y = svg_h - 180
    legend = dwg.g(id="LEGEND")
    dwg.add(legend)
    legend.add(dwg.rect((legend_x - 10, legend_y - 25),
                         (195, 175), fill="white", stroke="#999", stroke_width=1))
    legend.add(dwg.text("LEGEND", (legend_x, legend_y - 5),
                         font_size=12, font_family="Arial", font_weight="bold"))

    legend_items = [
        ("WALLS_EXTERIOR", "Exterior Walls"),
        ("WALLS_INTERIOR", "Interior Walls"),
        ("DOORS",          "Doors"),
        ("FURNITURE",      "Furniture"),
        ("EQUIPMENT",      "Equipment/Robot"),
        ("CAMERAS",        "Cameras"),
        ("DIMENSIONS",     "Dimensions"),
    ]
    for i, (layer, label) in enumerate(legend_items):
        y = legend_y + 15 + i * 20
        color = LAYER_COLORS[layer]
        legend.add(dwg.rect((legend_x, y - 5), (15, 12), fill=color, fill_opacity=0.5,
                             stroke=color, stroke_width=1))
        legend.add(dwg.text(label, (legend_x + 22, y + 5),
                             font_size=11, font_family="Arial", fill="#333"))

    dwg.save()
    print(f"Generated: {svg_path}")
    print()
    print("To use in PowerPoint:")
    print("  1. Open PowerPoint")
    print("  2. Insert > Pictures > This Device > select floor_plan.svg")
    print("  3. Right-click the image > 'Convert to Shape'")
    print("  4. Now Ungroup (Ctrl+Shift+G) to edit individual elements")
    print("  5. Move, resize, recolor, add shapes as needed")
    print("  6. When done, select all floor plan shapes, Group them")
    print("  7. Right-click > 'Save as Picture' > save as SVG")
    print("  8. Run: python svg_to_floor_plan_dxf.py  (to convert back)")
    return svg_path


if __name__ == "__main__":
    generate()
