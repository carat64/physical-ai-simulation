"""
Generate the building shell: floor, ceiling, exterior walls, interior partitions,
hallway, doorways, and loading dock ramp.

Building layout (all dimensions in cm):
    North side: Receiving (600x800) | Store Room (600x800)
    Hallway: 2000 wide (full width) x 200 deep
    South side: Lab (1000x800) | Office (600x600) | Kitchen (400x600)

    Total footprint: ~2000 x 1800 cm (20m x 18m)
    Origin (0,0,0) at the southwest corner of the building, floor level.
    X = east, Y = up, Z = north.
"""

import os
import sys

# Add scripts dir to path for common import
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (
    create_stage, create_material, create_box_mesh, create_ramp_mesh,
    apply_collision, set_translate, create_physics_scene, bind_material,
    WALL_THICKNESS as WT, CEILING_HEIGHT as CH, DOOR_WIDTH as DW, DOOR_HEIGHT as DH,
    BUILDING_DIR, Gf, UsdGeom, UsdPhysics, UsdLux
)

# ---------------------------------------------------------------------------
# Room dimensions (cm) — measured from interior walls
# ---------------------------------------------------------------------------

# Building exterior
BLDG_WIDTH = 2000    # X dimension (east-west)
BLDG_DEPTH = 1800    # Z dimension (north-south)

# Hallway runs east-west at Z = 800 to Z = 1000 (200cm wide)
HALL_Z_SOUTH = 800
HALL_Z_NORTH = 1000

# North rooms (Z from HALL_Z_NORTH to BLDG_DEPTH)
# Receiving: X 0..600, Z 1000..1800
RCV_X0, RCV_X1 = 0, 600
RCV_Z0, RCV_Z1 = HALL_Z_NORTH, BLDG_DEPTH

# Store Room: X 600..1400, Z 1000..1800 (widened to 800 for more shelving)
STR_X0, STR_X1 = 600, 1400
STR_Z0, STR_Z1 = HALL_Z_NORTH, BLDG_DEPTH

# Remaining north space X 1400..2000 is part of hallway/open area
# We'll keep it as extended hallway / lobby area

# South rooms (Z from 0 to HALL_Z_SOUTH)
# Lab: X 0..1000, Z 0..800
LAB_X0, LAB_X1 = 0, 1000
LAB_Z0, LAB_Z1 = 0, HALL_Z_SOUTH

# Office: X 1000..1600, Z 0..800
OFF_X0, OFF_X1 = 1000, 1600
OFF_Z0, OFF_Z1 = 0, HALL_Z_SOUTH

# Kitchen: X 1600..2000, Z 0..800
KIT_X0, KIT_X1 = 1600, 2000
KIT_Z0, KIT_Z1 = 0, HALL_Z_SOUTH


def build_wall_segment(stage, parent_path, name, x, y, z, width, height, depth, material):
    """Create a wall segment as a box mesh at the given position."""
    path = f"{parent_path}/{name}"
    xform = UsdGeom.Xform.Define(stage, path)
    set_translate(xform.GetPrim(), x, y, z)
    mesh = create_box_mesh(stage, f"{path}/Mesh", width, height, depth)
    apply_collision(mesh.GetPrim())
    bind_material(mesh.GetPrim(), material)
    return xform


def build_exterior_walls(stage, root_path, wall_mat):
    """Build exterior walls with door openings."""
    walls_path = f"{root_path}/Walls/Exterior"
    UsdGeom.Xform.Define(stage, f"{root_path}/Walls")
    UsdGeom.Xform.Define(stage, walls_path)

    # South wall (Z=0): full width, with main entrance door at center
    entrance_x = BLDG_WIDTH / 2  # door centered at X=1000
    # Left of entrance
    build_wall_segment(stage, walls_path, "South_L",
                       0, 0, -WT, entrance_x - DW/2, CH, WT, wall_mat)
    # Right of entrance
    build_wall_segment(stage, walls_path, "South_R",
                       entrance_x + DW/2, 0, -WT,
                       BLDG_WIDTH - (entrance_x + DW/2), CH, WT, wall_mat)
    # Above entrance
    build_wall_segment(stage, walls_path, "South_Above_Door",
                       entrance_x - DW/2, DH, -WT,
                       DW, CH - DH, WT, wall_mat)

    # North wall (Z=BLDG_DEPTH): full width, with loading dock opening for receiving
    dock_x = RCV_X0 + (RCV_X1 - RCV_X0) / 2  # centered in receiving area
    dock_width = 300  # 3m wide loading dock door
    # Left of dock
    build_wall_segment(stage, walls_path, "North_L",
                       0, 0, BLDG_DEPTH, dock_x - dock_width/2, CH, WT, wall_mat)
    # Right of dock
    build_wall_segment(stage, walls_path, "North_R",
                       dock_x + dock_width/2, 0, BLDG_DEPTH,
                       BLDG_WIDTH - (dock_x + dock_width/2), CH, WT, wall_mat)
    # Above dock
    build_wall_segment(stage, walls_path, "North_Above_Dock",
                       dock_x - dock_width/2, DH, BLDG_DEPTH,
                       dock_width, CH - DH, WT, wall_mat)

    # West wall (X=0): full depth
    build_wall_segment(stage, walls_path, "West",
                       -WT, 0, 0, WT, CH, BLDG_DEPTH, wall_mat)

    # East wall (X=BLDG_WIDTH): full depth
    build_wall_segment(stage, walls_path, "East",
                       BLDG_WIDTH, 0, 0, WT, CH, BLDG_DEPTH, wall_mat)


def build_interior_walls(stage, root_path, wall_mat):
    """Build interior partition walls with doorways."""
    walls_path = f"{root_path}/Walls/Interior"
    UsdGeom.Xform.Define(stage, walls_path)

    # --- North-south dividers (run along Z axis) ---

    # Between Receiving and Store Room (X=600, Z from 1000 to 1800)
    # Door at Z=1000 end (near hallway)
    door_z = RCV_Z0
    build_wall_segment(stage, walls_path, "Rcv_Str_Above",
                       RCV_X1 - WT/2, DH, door_z,
                       WT, CH - DH, DW, wall_mat)
    build_wall_segment(stage, walls_path, "Rcv_Str_Wall",
                       RCV_X1 - WT/2, 0, door_z + DW,
                       WT, CH, (RCV_Z1 - RCV_Z0) - DW, wall_mat)

    # Between Lab and Office (X=1000, Z from 0 to 800)
    door_z_lab_off = LAB_Z1 - DW - 50  # door near hallway end
    build_wall_segment(stage, walls_path, "Lab_Off_L",
                       LAB_X1 - WT/2, 0, LAB_Z0,
                       WT, CH, door_z_lab_off - LAB_Z0, wall_mat)
    build_wall_segment(stage, walls_path, "Lab_Off_Above",
                       LAB_X1 - WT/2, DH, door_z_lab_off,
                       WT, CH - DH, DW, wall_mat)
    build_wall_segment(stage, walls_path, "Lab_Off_R",
                       LAB_X1 - WT/2, 0, door_z_lab_off + DW,
                       WT, CH, LAB_Z1 - (door_z_lab_off + DW), wall_mat)

    # Between Office and Kitchen (X=1600, Z from 0 to 800)
    door_z_off_kit = OFF_Z1 - DW - 50
    build_wall_segment(stage, walls_path, "Off_Kit_L",
                       OFF_X1 - WT/2, 0, OFF_Z0,
                       WT, CH, door_z_off_kit - OFF_Z0, wall_mat)
    build_wall_segment(stage, walls_path, "Off_Kit_Above",
                       OFF_X1 - WT/2, DH, door_z_off_kit,
                       WT, CH - DH, DW, wall_mat)
    build_wall_segment(stage, walls_path, "Off_Kit_R",
                       OFF_X1 - WT/2, 0, door_z_off_kit + DW,
                       WT, CH, OFF_Z1 - (door_z_off_kit + DW), wall_mat)

    # --- East-west dividers (run along X axis) ---

    # South side of hallway (Z=800): wall between hallway and south rooms
    # Need doors from hallway into Lab, Office, Kitchen
    # Lab door at X=500 (centered in lab width)
    # Office door at X=1300 (centered in office width)
    # Kitchen door at X=1800 (centered in kitchen width)
    hallway_south_doors = [
        ("Lab", LAB_X0 + (LAB_X1 - LAB_X0) / 2),
        ("Office", OFF_X0 + (OFF_X1 - OFF_X0) / 2),
        ("Kitchen", KIT_X0 + (KIT_X1 - KIT_X0) / 2),
    ]
    _build_wall_with_doors(stage, walls_path, "Hallway_South",
                           0, HALL_Z_SOUTH - WT/2, BLDG_WIDTH, CH, WT,
                           hallway_south_doors, wall_mat, axis='x')

    # North side of hallway (Z=1000): wall between hallway and north rooms
    # Receiving door at X=300, Store Room door at X=1000
    hallway_north_doors = [
        ("Receiving", RCV_X0 + (RCV_X1 - RCV_X0) / 2),
        ("StoreRoom", STR_X0 + (STR_X1 - STR_X0) / 2),
    ]
    _build_wall_with_doors(stage, walls_path, "Hallway_North",
                           0, HALL_Z_NORTH - WT/2, BLDG_WIDTH, CH, WT,
                           hallway_north_doors, wall_mat, axis='x')


def _build_wall_with_doors(stage, parent_path, name, x_start, z, total_width,
                           height, thickness, doors, material, axis='x'):
    """
    Build a wall along the X axis at Z position, with multiple door openings.
    doors: list of (door_name, door_center_x)
    """
    # Sort doors by X position
    doors = sorted(doors, key=lambda d: d[1])

    seg_idx = 0
    current_x = x_start

    for door_name, door_cx in doors:
        door_left = door_cx - DW / 2
        door_right = door_cx + DW / 2

        # Wall segment before door
        seg_width = door_left - current_x
        if seg_width > 0:
            build_wall_segment(stage, parent_path, f"{name}_Seg{seg_idx}",
                               current_x, 0, z, seg_width, height, thickness, material)
            seg_idx += 1

        # Above-door segment
        build_wall_segment(stage, parent_path, f"{name}_Above_{door_name}",
                           door_left, DH, z, DW, height - DH, thickness, material)

        current_x = door_right

    # Final wall segment after last door
    remaining = (x_start + total_width) - current_x
    if remaining > 0:
        build_wall_segment(stage, parent_path, f"{name}_Seg{seg_idx}",
                           current_x, 0, z, remaining, height, thickness, material)


def generate():
    """Generate the building shell USD file."""
    output_path = os.path.join(BUILDING_DIR, "building_shell.usda")
    os.makedirs(BUILDING_DIR, exist_ok=True)

    stage, root = create_stage(output_path, "World")
    root_path = "/World"

    # Physics scene
    create_physics_scene(stage, f"{root_path}/PhysicsScene")

    # --- Materials ---
    mats_path = f"{root_path}/Materials"
    UsdGeom.Xform.Define(stage, mats_path)

    floor_mat = create_material(stage, f"{mats_path}/ConcreteFloor",
                                Gf.Vec3f(0.6, 0.6, 0.58), roughness=0.8)
    wall_mat = create_material(stage, f"{mats_path}/WallPaint",
                               Gf.Vec3f(0.92, 0.91, 0.88), roughness=0.6)
    hallway_mat = create_material(stage, f"{mats_path}/HallwayFloor",
                                  Gf.Vec3f(0.55, 0.55, 0.52), roughness=0.7)
    ceiling_mat = create_material(stage, f"{mats_path}/Ceiling",
                                  Gf.Vec3f(0.95, 0.95, 0.95), roughness=0.5)
    dock_mat = create_material(stage, f"{mats_path}/LoadingDock",
                               Gf.Vec3f(0.5, 0.5, 0.48), roughness=0.9)

    # --- Floor ---
    floor_xform = UsdGeom.Xform.Define(stage, f"{root_path}/Floor")
    floor_mesh = create_box_mesh(stage, f"{root_path}/Floor/Mesh",
                                 BLDG_WIDTH, 2, BLDG_DEPTH)  # 2cm thick slab
    set_translate(floor_mesh.GetPrim(), BLDG_WIDTH/2, -2, BLDG_DEPTH/2)
    apply_collision(floor_mesh.GetPrim())
    bind_material(floor_mesh.GetPrim(), floor_mat)

    # Hallway floor overlay (visual distinction)
    hall_floor = create_box_mesh(stage, f"{root_path}/Floor/HallwayOverlay",
                                BLDG_WIDTH, 0.5, HALL_Z_NORTH - HALL_Z_SOUTH)
    set_translate(hall_floor.GetPrim(), BLDG_WIDTH/2, 0, (HALL_Z_SOUTH + HALL_Z_NORTH)/2)
    apply_collision(hall_floor.GetPrim())
    bind_material(hall_floor.GetPrim(), hallway_mat)

    # --- Ceiling ---
    ceiling_mesh = create_box_mesh(stage, f"{root_path}/Ceiling/Mesh",
                                   BLDG_WIDTH, 2, BLDG_DEPTH)
    set_translate(ceiling_mesh.GetPrim(), BLDG_WIDTH/2, CH, BLDG_DEPTH/2)
    apply_collision(ceiling_mesh.GetPrim())
    bind_material(ceiling_mesh.GetPrim(), ceiling_mat)

    # --- Walls ---
    build_exterior_walls(stage, root_path, wall_mat)
    build_interior_walls(stage, root_path, wall_mat)

    # --- Loading Dock Ramp ---
    dock_path = f"{root_path}/LoadingDock"
    UsdGeom.Xform.Define(stage, dock_path)
    # Ramp outside the north wall, in front of the receiving area
    ramp = create_ramp_mesh(stage, f"{dock_path}/Ramp", 250, 60, 200)
    set_translate(ramp.GetPrim(), RCV_X0 + (RCV_X1 - RCV_X0)/2, 0, BLDG_DEPTH + WT)
    apply_collision(ramp.GetPrim())
    bind_material(ramp.GetPrim(), dock_mat)

    # Dock platform (raised area inside receiving near north wall)
    dock_platform = create_box_mesh(stage, f"{dock_path}/Platform", 400, 60, 150)
    set_translate(dock_platform.GetPrim(), RCV_X0 + (RCV_X1 - RCV_X0)/2, 0,
                  BLDG_DEPTH - 150)
    apply_collision(dock_platform.GetPrim())
    bind_material(dock_platform.GetPrim(), dock_mat)

    # --- Lighting ---
    lights_path = f"{root_path}/Lights"
    UsdGeom.Xform.Define(stage, lights_path)

    # Overhead lights for each room area
    light_positions = [
        ("Receiving",  RCV_X0 + 300, RCV_Z0 + 400),
        ("StoreRoom",  STR_X0 + 400, STR_Z0 + 400),
        ("Lab",        LAB_X0 + 500, LAB_Z0 + 400),
        ("Office",     OFF_X0 + 300, OFF_Z0 + 400),
        ("Kitchen",    KIT_X0 + 200, KIT_Z0 + 300),
        ("Hallway_1",  500,  (HALL_Z_SOUTH + HALL_Z_NORTH) / 2),
        ("Hallway_2",  1500, (HALL_Z_SOUTH + HALL_Z_NORTH) / 2),
    ]
    for name, lx, lz in light_positions:
        light = UsdLux.RectLight.Define(stage, f"{lights_path}/{name}")
        set_translate(light.GetPrim(), lx, CH - 5, lz)
        light.CreateWidthAttr().Set(200)
        light.CreateHeightAttr().Set(200)
        light.CreateIntensityAttr().Set(500)
        # Point downward
        xf = UsdGeom.Xformable(light.GetPrim())
        xf.AddRotateXYZOp().Set(Gf.Vec3f(90, 0, 0))

    stage.GetRootLayer().Save()
    print(f"Generated: {output_path}")
    return output_path


if __name__ == "__main__":
    generate()
