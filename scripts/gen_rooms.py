"""
Generate room layout files. Each room references furniture and equipment assets
with position and rotation transforms.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (
    create_stage, create_material, create_box_mesh,
    set_translate, set_transform, bind_material,
    ROOMS_DIR, ASSETS_DIR, Gf, UsdGeom, Sdf, Usd
)

# Relative paths from rooms/ to assets/
FURNITURE = "../assets/furniture"
EQUIPMENT = "../assets/equipment"
SUPPLIES = "../assets/supplies"


def _add_reference(stage, parent_path, name, asset_rel_path, translate=(0,0,0), rotate=(0,0,0)):
    """Add a referenced asset at the given position."""
    prim_path = f"{parent_path}/{name}"
    prim = stage.DefinePrim(prim_path)
    prim.GetReferences().AddReference(asset_rel_path)
    xformable = UsdGeom.Xformable(prim)
    xformable.AddTranslateOp().Set(Gf.Vec3d(*translate))
    if rotate != (0, 0, 0):
        xformable.AddRotateXYZOp().Set(Gf.Vec3f(*rotate))
    return prim


def _gen_receiving(output_dir):
    """Receiving room: 600cm x 800cm (X: 0-600, Z: 1000-1800 in building coords).
    Room-local coords: origin at room's southwest corner."""
    path = os.path.join(output_dir, "receiving.usda")
    stage, root = create_stage(path, "Room")

    # Heavy duty racks along east wall
    _add_reference(stage, "/Room", "HeavyRack_1",
                   f"{FURNITURE}/heavy_duty_rack.usda", translate=(450, 0, 600))
    _add_reference(stage, "/Room", "HeavyRack_2",
                   f"{FURNITURE}/heavy_duty_rack.usda", translate=(450, 0, 300))

    # Shelf unit near hallway door
    _add_reference(stage, "/Room", "ShelfUnit_1",
                   f"{FURNITURE}/shelf_unit.usda", translate=(80, 0, 100))

    # Desk with barcode scanner station near entrance
    _add_reference(stage, "/Room", "ScannerDesk",
                   f"{FURNITURE}/office_desk.usda", translate=(200, 0, 100))
    _add_reference(stage, "/Room", "BarcodeScanner",
                   f"{EQUIPMENT}/barcode_scanner.usda", translate=(200, 75, 100))
    _add_reference(stage, "/Room", "ScannerMonitor",
                   f"{EQUIPMENT}/monitor.usda", translate=(230, 75, 80))

    # A pallet on the dock platform area
    _add_reference(stage, "/Room", "Pallet_1",
                   f"{SUPPLIES}/pallet.usda", translate=(300, 60, 700))

    # Some incoming boxes on the pallet
    _add_reference(stage, "/Room", "IncomingBox_1",
                   f"{SUPPLIES}/cardboard_box_large.usda", translate=(280, 74, 690))
    _add_reference(stage, "/Room", "IncomingBox_2",
                   f"{SUPPLIES}/cardboard_box_medium.usda", translate=(330, 74, 700))

    stage.GetRootLayer().Save()
    print(f"  Generated: {path}")


def _gen_store_room(output_dir):
    """Store room: 800cm x 800cm. 6 shelf units in 2 rows of 3 with aisles."""
    path = os.path.join(output_dir, "store_room.usda")
    stage, root = create_stage(path, "Room")

    # Row 1 (west side): 3 shelf units along Z
    for i in range(3):
        _add_reference(stage, "/Room", f"ShelfRow1_{i}",
                       f"{FURNITURE}/shelf_unit.usda",
                       translate=(150, 0, 100 + i * 220))

    # Row 2 (east side): 3 shelf units along Z
    for i in range(3):
        _add_reference(stage, "/Room", f"ShelfRow2_{i}",
                       f"{FURNITURE}/shelf_unit.usda",
                       translate=(450, 0, 100 + i * 220),
                       rotate=(0, 180, 0))

    # Cabinet for high-value items (far corner)
    _add_reference(stage, "/Room", "HighValueCabinet",
                   f"{FURNITURE}/cabinet.usda", translate=(700, 0, 700))

    # Some supply crates on shelves
    _add_reference(stage, "/Room", "Crate_1",
                   f"{SUPPLIES}/supply_crate.usda", translate=(150, 50, 120))
    _add_reference(stage, "/Room", "Crate_2",
                   f"{SUPPLIES}/supply_crate.usda", translate=(150, 100, 120))
    _add_reference(stage, "/Room", "ReagentBottle_1",
                   f"{SUPPLIES}/reagent_bottle.usda", translate=(450, 50, 340))

    stage.GetRootLayer().Save()
    print(f"  Generated: {path}")


def _gen_lab(output_dir):
    """Lab: 1000cm x 800cm. 4 wheeled benches, equipment, shelving."""
    path = os.path.join(output_dir, "lab.usda")
    stage, root = create_stage(path, "Room")

    # 4 wheeled lab benches in 2x2 grid
    bench_positions = [
        ("Bench_1", (250, 0, 250)),
        ("Bench_2", (650, 0, 250)),
        ("Bench_3", (250, 0, 550)),
        ("Bench_4", (650, 0, 550)),
    ]
    for name, pos in bench_positions:
        _add_reference(stage, "/Room", name,
                       f"{FURNITURE}/lab_bench_wheeled.usda", translate=pos)

    # Equipment on benches
    _add_reference(stage, "/Room", "Microscope_1",
                   f"{EQUIPMENT}/microscope.usda", translate=(220, 90, 240))
    _add_reference(stage, "/Room", "Centrifuge_1",
                   f"{EQUIPMENT}/centrifuge.usda", translate=(680, 90, 240))
    _add_reference(stage, "/Room", "PipetteRack_1",
                   f"{EQUIPMENT}/pipette_rack.usda", translate=(280, 90, 260))
    _add_reference(stage, "/Room", "LabMonitor_1",
                   f"{EQUIPMENT}/monitor.usda", translate=(620, 90, 550))

    # Fume hood along north wall
    _add_reference(stage, "/Room", "FumeHood_1",
                   f"{EQUIPMENT}/fume_hood.usda", translate=(500, 0, 720))

    # Reagent shelf along east wall
    _add_reference(stage, "/Room", "ReagentShelf",
                   f"{FURNITURE}/shelf_unit.usda", translate=(920, 0, 400))

    # Chemical storage cabinet
    _add_reference(stage, "/Room", "ChemCabinet",
                   f"{FURNITURE}/cabinet.usda", translate=(920, 0, 600))

    # Some reagent bottles on the shelf
    for i in range(3):
        _add_reference(stage, "/Room", f"ReagentBottle_{i}",
                       f"{SUPPLIES}/reagent_bottle.usda",
                       translate=(920, 50 + i * 50, 400 + i * 8))

    # Sample containers on bench
    for i in range(4):
        _add_reference(stage, "/Room", f"Sample_{i}",
                       f"{SUPPLIES}/sample_container.usda",
                       translate=(240 + i * 10, 90, 550))

    stage.GetRootLayer().Save()
    print(f"  Generated: {path}")


def _gen_office(output_dir):
    """Office: 600cm x 800cm. 2 desks, chairs, shelf, cabinet."""
    path = os.path.join(output_dir, "office.usda")
    stage, root = create_stage(path, "Room")

    # 2 desks facing each other
    _add_reference(stage, "/Room", "Desk_1",
                   f"{FURNITURE}/office_desk.usda", translate=(200, 0, 300))
    _add_reference(stage, "/Room", "Desk_2",
                   f"{FURNITURE}/office_desk.usda", translate=(200, 0, 550),
                   rotate=(0, 180, 0))

    # Monitors on desks
    _add_reference(stage, "/Room", "Monitor_1",
                   f"{EQUIPMENT}/monitor.usda", translate=(200, 75, 280))
    _add_reference(stage, "/Room", "Monitor_2",
                   f"{EQUIPMENT}/monitor.usda", translate=(200, 75, 570),
                   rotate=(0, 180, 0))

    # Chairs
    _add_reference(stage, "/Room", "Chair_1",
                   f"{FURNITURE}/office_chair.usda", translate=(200, 0, 220))
    _add_reference(stage, "/Room", "Chair_2",
                   f"{FURNITURE}/office_chair.usda", translate=(200, 0, 630),
                   rotate=(0, 180, 0))

    # Bookshelf
    _add_reference(stage, "/Room", "Bookshelf",
                   f"{FURNITURE}/shelf_unit.usda", translate=(520, 0, 400))

    # Filing cabinet
    _add_reference(stage, "/Room", "FilingCabinet",
                   f"{FURNITURE}/cabinet.usda", translate=(520, 0, 200))

    stage.GetRootLayer().Save()
    print(f"  Generated: {path}")


def _gen_kitchen(output_dir):
    """Kitchen: 400cm x 800cm. L-counter, table, chairs, cabinet."""
    path = os.path.join(output_dir, "kitchen.usda")
    stage, root = create_stage(path, "Room")

    # L-shaped counter (positioned in corner)
    _add_reference(stage, "/Room", "Counter",
                   f"{FURNITURE}/kitchen_counter.usda", translate=(50, 0, 50))

    # Kitchen table in center area
    _add_reference(stage, "/Room", "Table",
                   f"{FURNITURE}/kitchen_table.usda", translate=(200, 0, 450))

    # Chairs around table
    _add_reference(stage, "/Room", "Chair_1",
                   f"{FURNITURE}/office_chair.usda", translate=(150, 0, 450))
    _add_reference(stage, "/Room", "Chair_2",
                   f"{FURNITURE}/office_chair.usda", translate=(250, 0, 450))

    # Supply cabinet
    _add_reference(stage, "/Room", "SupplyCabinet",
                   f"{FURNITURE}/cabinet.usda", translate=(50, 0, 650))

    stage.GetRootLayer().Save()
    print(f"  Generated: {path}")


def generate():
    """Generate all room layouts."""
    os.makedirs(ROOMS_DIR, exist_ok=True)
    _gen_receiving(ROOMS_DIR)
    _gen_store_room(ROOMS_DIR)
    _gen_lab(ROOMS_DIR)
    _gen_office(ROOMS_DIR)
    _gen_kitchen(ROOMS_DIR)
    print(f"Room layouts generated in {ROOMS_DIR}")


if __name__ == "__main__":
    generate()
