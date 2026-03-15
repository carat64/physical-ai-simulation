"""
Generate an architectural floor plan in DXF format from the building dimensions.
Uses ezdxf to create a properly layered 2D drawing with dimensions, labels,
and furniture outlines — suitable for opening in FreeCAD, AutoCAD, or LibreCAD.

All dimensions in the DXF are in FEET. Internal data is in cm, converted on output.

Usage:
    python gen_floor_plan_dxf.py
    # Produces: docs/floor_plan.dxf
"""

import os
import sys
import math
import ezdxf
from ezdxf import units
from ezdxf.enums import TextEntityAlignment

# ---------------------------------------------------------------------------
# Conversion
# ---------------------------------------------------------------------------
CM_TO_FT = 1.0 / 30.48  # 1 cm = 0.0328084 ft

def cm(val):
    """Convert cm to feet."""
    return val * CM_TO_FT

# ---------------------------------------------------------------------------
# Building geometry (all values in cm, converted to ft on use)
# ---------------------------------------------------------------------------
BLDG_WIDTH = 2000
BLDG_DEPTH = 1800
WT = 20  # wall thickness
CH = 300  # ceiling height (not used in 2D but noted)
DW = 120  # door width
DH = 240  # door height

# Hallway
HALL_Z_SOUTH = 800
HALL_Z_NORTH = 1000

# Room bounds (X0, X1, Z0, Z1) in cm
ROOMS = {
    "RECEIVING":  (0,    600,  1000, 1800),
    "STORE ROOM": (600,  1400, 1000, 1800),
    "LAB":        (0,    1000, 0,    800),
    "OFFICE":     (1000, 1600, 0,    800),
    "KITCHEN":    (1600, 2000, 0,    800),
}

# Door locations: (x_or_z_center, wall_orientation, wall_position)
# For hallway walls (horizontal, along X): doors at given X center
# For vertical interior walls: doors at given Z center
HALLWAY_SOUTH_DOORS = [500, 1300, 1800]   # Lab, Office, Kitchen
HALLWAY_NORTH_DOORS = [300, 1000]          # Receiving, StoreRoom

# Interior vertical walls with door positions (z_center of door)
INTERIOR_WALLS_VERTICAL = [
    # (wall_x, z_start, z_end, door_z_center)
    (600,  1000, 1800, 1060),   # Receiving / Store Room
    (1000, 0,    800,  690),    # Lab / Office
    (1600, 0,    800,  690),    # Office / Kitchen
]

# Loading dock
DOCK_X_CENTER = 300
DOCK_WIDTH_CM = 300

# Main entrance
ENTRANCE_X_CENTER = 1000

# Furniture placement (room-local coords, converted to building coords in placement)
# Format: (label, x_center, z_center, width, depth, rotation_deg) in cm
# Room-local origin is at room's (X0, Z0)
FURNITURE = {
    "RECEIVING": [
        ("Heavy Rack 1",    450, 600, 240, 80, 0),
        ("Heavy Rack 2",    450, 300, 240, 80, 0),
        ("Shelf",           80,  100, 90,  40, 0),
        ("Scanner Desk",    200, 100, 120, 60, 0),
        ("Dock Platform",   300, 700, 400, 150, 0),
    ],
    "STORE ROOM": [
        ("Shelf 1",  150, 100, 90, 40, 0),
        ("Shelf 2",  150, 320, 90, 40, 0),
        ("Shelf 3",  150, 540, 90, 40, 0),
        ("Shelf 4",  450, 100, 90, 40, 0),
        ("Shelf 5",  450, 320, 90, 40, 0),
        ("Shelf 6",  450, 540, 90, 40, 0),
        ("Cabinet",  700, 700, 80, 40, 0),
    ],
    "LAB": [
        ("Bench 1",      250, 250, 150, 60, 0),
        ("Bench 2",      650, 250, 150, 60, 0),
        ("Bench 3",      250, 550, 150, 60, 0),
        ("Bench 4",      650, 550, 150, 60, 0),
        ("Fume Hood",    500, 720, 120, 70, 0),
        ("Reagent Shelf", 920, 400, 90,  40, 0),
        ("Chem Cabinet", 920, 600, 80,  40, 0),
    ],
    "OFFICE": [
        ("Desk 1",       200, 300, 120, 60, 0),
        ("Desk 2",       200, 550, 120, 60, 0),
        ("Chair 1",      200, 220, 45,  42, 0),
        ("Chair 2",      200, 630, 45,  42, 0),
        ("Bookshelf",    520, 400, 90,  40, 0),
        ("Filing Cab",   520, 200, 80,  40, 0),
    ],
    "KITCHEN": [
        ("Counter (L-shape)", 150, 100, 300, 60, 0),
        ("Counter (short)",   270, 200, 60,  200, 0),
        ("Table",             200, 450, 80,  80, 0),
        ("Chair 1",           150, 450, 45,  42, 0),
        ("Chair 2",           250, 450, 45,  42, 0),
        ("Cabinet",           50,  650, 80,  40, 0),
    ],
}

# Camera positions (building coords in cm)
CAMERAS = [
    ("CAM-RCV-01",  100, 1750),
    ("CAM-RCV-02",  500, 1050),
    ("CAM-STR-01",  800, 1200),
    ("CAM-STR-02", 1100, 1600),
    ("CAM-LAB-01",  300,  300),
    ("CAM-LAB-02",  700,  500),
    ("CAM-OFF-01", 1050,   50),
    ("CAM-KIT-01", 1650,   50),
    ("CAM-HALL-01", 500,  900),
    ("CAM-HALL-02",1500,  900),
]


def setup_doc():
    """Create a new DXF document with layers."""
    doc = ezdxf.new("R2010")
    doc.units = units.FT

    # Layers
    doc.layers.add("WALLS_EXTERIOR", color=7)       # white
    doc.layers.add("WALLS_INTERIOR", color=8)        # gray
    doc.layers.add("DOORS", color=3)                 # green
    doc.layers.add("FURNITURE", color=5)             # blue
    doc.layers.add("EQUIPMENT", color=6)             # magenta
    doc.layers.add("DIMENSIONS", color=1)            # red
    doc.layers.add("LABELS", color=2)                # yellow
    doc.layers.add("CAMERAS", color=4)               # cyan
    doc.layers.add("ROOM_LABELS", color=7)           # white
    doc.layers.add("TITLE", color=7)                 # white
    doc.layers.add("HATCHING", color=9)              # light gray

    # Text styles
    doc.styles.add("ROOM_LABEL", font="Arial")
    doc.styles.add("DIM_LABEL", font="Arial")
    doc.styles.add("FURNITURE_LABEL", font="Arial")

    return doc


def draw_rect(msp, x, z, w, d, layer, close=True):
    """Draw a rectangle (in plan view: X horizontal, Z vertical / Y in DXF).
    x,z = bottom-left corner in cm. w,d = width(X), depth(Z) in cm.
    DXF uses X,Y so we map our X->DXF X, our Z->DXF Y.
    """
    x0, y0 = cm(x), cm(z)
    x1, y1 = cm(x + w), cm(z + d)
    points = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    if close:
        points.append((x0, y0))
    msp.add_lwpolyline(points, dxfattribs={"layer": layer})


def draw_wall(msp, x, z, w, d, layer="WALLS_EXTERIOR"):
    """Draw a filled wall rectangle."""
    draw_rect(msp, x, z, w, d, layer)


def draw_door_opening(msp, x1_cm, z1_cm, x2_cm, z2_cm, swing_dir="up"):
    """Draw a door opening with arc swing indicator."""
    x1, y1 = cm(x1_cm), cm(z1_cm)
    x2, y2 = cm(x2_cm), cm(z2_cm)

    # Door opening line
    msp.add_line((x1, y1), (x2, y2), dxfattribs={"layer": "DOORS"})

    # Door swing arc (quarter circle)
    door_len = math.sqrt((x2 - x1)**2 + (y2 - y1)**2)
    cx, cy = x1, y1  # hinge point
    if abs(x2 - x1) > abs(y2 - y1):
        # Horizontal door
        if swing_dir == "up":
            msp.add_arc((cx, cy), door_len, 0, 90, dxfattribs={"layer": "DOORS"})
        else:
            msp.add_arc((cx, cy), door_len, 270, 360, dxfattribs={"layer": "DOORS"})
    else:
        # Vertical door
        if swing_dir == "right":
            msp.add_arc((cx, cy), door_len, 0, 90, dxfattribs={"layer": "DOORS"})
        else:
            msp.add_arc((cx, cy), door_len, 90, 180, dxfattribs={"layer": "DOORS"})


def draw_furniture_rect(msp, cx_cm, cz_cm, w_cm, d_cm, label, layer="FURNITURE"):
    """Draw a furniture item as a rectangle centered at (cx, cz) with a label."""
    x = cx_cm - w_cm / 2
    z = cz_cm - d_cm / 2
    draw_rect(msp, x, z, w_cm, d_cm, layer)
    # Label inside
    tx, ty = cm(cx_cm), cm(cz_cm)
    text_height = max(0.3, min(cm(w_cm) * 0.15, cm(d_cm) * 0.15, 0.6))
    msp.add_text(
        label,
        height=text_height,
        dxfattribs={"layer": "FURNITURE", "style": "FURNITURE_LABEL"}
    ).set_placement((tx, ty), align=TextEntityAlignment.MIDDLE_CENTER)


def draw_camera(msp, x_cm, z_cm, label):
    """Draw a camera symbol (small triangle + label)."""
    x, y = cm(x_cm), cm(z_cm)
    r = 0.6  # symbol radius in feet
    # Small diamond
    pts = [(x, y + r), (x + r, y), (x, y - r), (x - r, y), (x, y + r)]
    msp.add_lwpolyline(pts, dxfattribs={"layer": "CAMERAS"})
    # Cross inside
    msp.add_line((x - r*0.5, y), (x + r*0.5, y), dxfattribs={"layer": "CAMERAS"})
    msp.add_line((x, y - r*0.5), (x, y + r*0.5), dxfattribs={"layer": "CAMERAS"})
    # Label
    msp.add_text(
        label, height=0.35,
        dxfattribs={"layer": "CAMERAS", "style": "DIM_LABEL"}
    ).set_placement((x + r + 0.2, y), align=TextEntityAlignment.MIDDLE_LEFT)


def add_dim_linear(msp, p1_cm, p2_cm, offset_cm, horizontal=True):
    """Add a linear dimension."""
    if horizontal:
        x1, y1 = cm(p1_cm[0]), cm(p1_cm[1])
        x2, y2 = cm(p2_cm[0]), cm(p2_cm[1])
        dim_y = cm(p1_cm[1] + offset_cm)
        msp.add_linear_dim(
            base=(0, dim_y),
            p1=(x1, y1), p2=(x2, y2),
            dxfattribs={"layer": "DIMENSIONS"}
        ).render()
    else:
        x1, y1 = cm(p1_cm[0]), cm(p1_cm[1])
        x2, y2 = cm(p2_cm[0]), cm(p2_cm[1])
        dim_x = cm(p1_cm[0] + offset_cm)
        msp.add_linear_dim(
            base=(dim_x, 0),
            p1=(x1, y1), p2=(x2, y2),
            angle=90,
            dxfattribs={"layer": "DIMENSIONS"}
        ).render()


def generate():
    """Generate the floor plan DXF."""
    doc = setup_doc()
    msp = doc.modelspace()

    # -----------------------------------------------------------------------
    # Exterior walls
    # -----------------------------------------------------------------------
    # South wall (with entrance opening)
    ent_left = ENTRANCE_X_CENTER - DW / 2
    ent_right = ENTRANCE_X_CENTER + DW / 2
    draw_wall(msp, 0, -WT, ent_left, WT)          # left of entrance
    draw_wall(msp, ent_right, -WT, BLDG_WIDTH - ent_right, WT)  # right of entrance
    # Draw entrance opening
    draw_door_opening(msp, ent_left, 0, ent_right, 0, swing_dir="up")

    # North wall (with loading dock opening)
    dock_left = DOCK_X_CENTER - DOCK_WIDTH_CM / 2
    dock_right = DOCK_X_CENTER + DOCK_WIDTH_CM / 2
    draw_wall(msp, 0, BLDG_DEPTH, dock_left, WT)
    draw_wall(msp, dock_right, BLDG_DEPTH, BLDG_WIDTH - dock_right, WT)
    # Dock opening
    msp.add_line((cm(dock_left), cm(BLDG_DEPTH)), (cm(dock_right), cm(BLDG_DEPTH)),
                 dxfattribs={"layer": "DOORS", "linetype": "DASHED"})
    msp.add_text("LOADING DOCK", height=0.5,
                 dxfattribs={"layer": "LABELS", "style": "DIM_LABEL"}
    ).set_placement((cm(DOCK_X_CENTER), cm(BLDG_DEPTH + 40)),
                    align=TextEntityAlignment.MIDDLE_CENTER)

    # West wall
    draw_wall(msp, -WT, 0, WT, BLDG_DEPTH)

    # East wall
    draw_wall(msp, BLDG_WIDTH, 0, WT, BLDG_DEPTH)

    # -----------------------------------------------------------------------
    # Interior walls — Hallway (horizontal, along X)
    # -----------------------------------------------------------------------
    # South hallway wall (Z = HALL_Z_SOUTH) with doors to Lab, Office, Kitchen
    _draw_wall_with_doors_h(msp, 0, HALL_Z_SOUTH, BLDG_WIDTH, WT,
                            HALLWAY_SOUTH_DOORS)

    # North hallway wall (Z = HALL_Z_NORTH) with doors to Receiving, StoreRoom
    _draw_wall_with_doors_h(msp, 0, HALL_Z_NORTH, BLDG_WIDTH, WT,
                            HALLWAY_NORTH_DOORS)

    # -----------------------------------------------------------------------
    # Interior walls — Vertical (along Z)
    # -----------------------------------------------------------------------
    for wall_x, z_start, z_end, door_z in INTERIOR_WALLS_VERTICAL:
        door_z_start = door_z - DW / 2
        door_z_end = door_z + DW / 2
        wx = wall_x - WT / 2
        # Below door
        if door_z_start - z_start > 1:
            draw_wall(msp, wx, z_start, WT, door_z_start - z_start, "WALLS_INTERIOR")
        # Above door
        if z_end - door_z_end > 1:
            draw_wall(msp, wx, door_z_end, WT, z_end - door_z_end, "WALLS_INTERIOR")
        # Door opening
        draw_door_opening(msp, wx + WT/2, door_z_start, wx + WT/2, door_z_end,
                          swing_dir="right")

    # -----------------------------------------------------------------------
    # Room labels
    # -----------------------------------------------------------------------
    for room_name, (x0, x1, z0, z1) in ROOMS.items():
        cx = (x0 + x1) / 2
        cz = (z0 + z1) / 2
        msp.add_text(
            room_name, height=1.0,
            dxfattribs={"layer": "ROOM_LABELS", "style": "ROOM_LABEL"}
        ).set_placement((cm(cx), cm(cz)), align=TextEntityAlignment.MIDDLE_CENTER)

        # Room dimensions as subtitle
        w_ft = cm(x1 - x0)
        d_ft = cm(z1 - z0)
        msp.add_text(
            f"{w_ft:.0f}' x {d_ft:.0f}'", height=0.6,
            dxfattribs={"layer": "ROOM_LABELS", "style": "DIM_LABEL"}
        ).set_placement((cm(cx), cm(cz) - 1.4), align=TextEntityAlignment.MIDDLE_CENTER)

    # Hallway label
    msp.add_text("HALLWAY", height=0.8,
                 dxfattribs={"layer": "ROOM_LABELS", "style": "ROOM_LABEL"}
    ).set_placement((cm(1000), cm(900)), align=TextEntityAlignment.MIDDLE_CENTER)

    # -----------------------------------------------------------------------
    # Furniture
    # -----------------------------------------------------------------------
    for room_name, items in FURNITURE.items():
        x0, _, z0, _ = ROOMS[room_name]
        for (label, fx, fz, fw, fd, _rot) in items:
            # Convert room-local to building coords
            bx = x0 + fx
            bz = z0 + fz
            draw_furniture_rect(msp, bx, bz, fw, fd, label)

    # -----------------------------------------------------------------------
    # Cameras
    # -----------------------------------------------------------------------
    for cam_id, cx, cz in CAMERAS:
        draw_camera(msp, cx, cz, cam_id)

    # -----------------------------------------------------------------------
    # Robot initial position
    # -----------------------------------------------------------------------
    robot_x, robot_z = 1000, 900
    draw_furniture_rect(msp, robot_x, robot_z, 60, 45, "ROBOT", layer="EQUIPMENT")

    # -----------------------------------------------------------------------
    # Dimensions (outside the building)
    # -----------------------------------------------------------------------
    dim_offset = 100  # cm outside walls

    # Overall width (bottom)
    add_dim_linear(msp, (0, -WT), (BLDG_WIDTH, -WT), -dim_offset, horizontal=True)

    # Overall depth (left side)
    add_dim_linear(msp, (-WT, 0), (-WT, BLDG_DEPTH), -dim_offset, horizontal=False)

    # Room widths along bottom
    add_dim_linear(msp, (0, -WT), (1000, -WT), -dim_offset * 2.5, horizontal=True)
    add_dim_linear(msp, (1000, -WT), (1600, -WT), -dim_offset * 2.5, horizontal=True)
    add_dim_linear(msp, (1600, -WT), (2000, -WT), -dim_offset * 2.5, horizontal=True)

    # Room widths along top
    add_dim_linear(msp, (0, BLDG_DEPTH + WT), (600, BLDG_DEPTH + WT),
                   dim_offset, horizontal=True)
    add_dim_linear(msp, (600, BLDG_DEPTH + WT), (1400, BLDG_DEPTH + WT),
                   dim_offset, horizontal=True)

    # Room depths on right side
    add_dim_linear(msp, (BLDG_WIDTH + WT, 0), (BLDG_WIDTH + WT, HALL_Z_SOUTH),
                   dim_offset, horizontal=False)
    add_dim_linear(msp, (BLDG_WIDTH + WT, HALL_Z_SOUTH), (BLDG_WIDTH + WT, HALL_Z_NORTH),
                   dim_offset, horizontal=False)
    add_dim_linear(msp, (BLDG_WIDTH + WT, HALL_Z_NORTH), (BLDG_WIDTH + WT, BLDG_DEPTH),
                   dim_offset, horizontal=False)

    # -----------------------------------------------------------------------
    # Title block
    # -----------------------------------------------------------------------
    title_y = cm(-WT) - 12
    msp.add_text(
        "PHYSICAL AI SIMULATION FACILITY — FLOOR PLAN",
        height=1.0,
        dxfattribs={"layer": "TITLE", "style": "ROOM_LABEL"}
    ).set_placement((0, title_y), align=TextEntityAlignment.BOTTOM_LEFT)

    msp.add_text(
        f"Overall: {cm(BLDG_WIDTH):.0f}' x {cm(BLDG_DEPTH):.0f}'  |  "
        f"Ceiling: {cm(CH):.0f}'  |  "
        f"Scale: Not to scale  |  Units: Feet",
        height=0.5,
        dxfattribs={"layer": "TITLE", "style": "DIM_LABEL"}
    ).set_placement((0, title_y - 1.2), align=TextEntityAlignment.BOTTOM_LEFT)

    msp.add_text(
        "N ^  (Z axis)    E ->  (X axis)",
        height=0.5,
        dxfattribs={"layer": "TITLE", "style": "DIM_LABEL"}
    ).set_placement((0, title_y - 2.4), align=TextEntityAlignment.BOTTOM_LEFT)

    # North arrow
    arrow_x = cm(BLDG_WIDTH + 200)
    arrow_y = cm(BLDG_DEPTH / 2)
    msp.add_line((arrow_x, arrow_y), (arrow_x, arrow_y + 5),
                 dxfattribs={"layer": "TITLE"})
    msp.add_line((arrow_x - 0.5, arrow_y + 4), (arrow_x, arrow_y + 5),
                 dxfattribs={"layer": "TITLE"})
    msp.add_line((arrow_x + 0.5, arrow_y + 4), (arrow_x, arrow_y + 5),
                 dxfattribs={"layer": "TITLE"})
    msp.add_text("N", height=1.0,
                 dxfattribs={"layer": "TITLE", "style": "ROOM_LABEL"}
    ).set_placement((arrow_x, arrow_y + 5.5), align=TextEntityAlignment.BOTTOM_CENTER)

    # -----------------------------------------------------------------------
    # Save
    # -----------------------------------------------------------------------
    output_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs")
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, "floor_plan.dxf")
    doc.saveas(output_path)
    print(f"Generated: {output_path}")
    print(f"Open in FreeCAD: File > Open > {output_path}")
    return output_path


def _draw_wall_with_doors_h(msp, x_start, z, total_width, thickness, door_x_centers):
    """Draw a horizontal wall with door openings."""
    door_x_centers = sorted(door_x_centers)
    current_x = x_start

    for door_cx in door_x_centers:
        door_left = door_cx - DW / 2
        door_right = door_cx + DW / 2

        seg_width = door_left - current_x
        if seg_width > 1:
            draw_wall(msp, current_x, z - thickness/2, seg_width, thickness, "WALLS_INTERIOR")

        # Door swing
        draw_door_opening(msp, door_left, z, door_right, z, swing_dir="up")

        current_x = door_right

    remaining = (x_start + total_width) - current_x
    if remaining > 1:
        draw_wall(msp, current_x, z - thickness/2, remaining, thickness, "WALLS_INTERIOR")


if __name__ == "__main__":
    generate()
