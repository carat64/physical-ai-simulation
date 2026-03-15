"""
Generate scientific equipment assets for the lab.
Each is a standalone .usda file in assets/equipment/.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (
    create_stage, create_material, create_box_mesh, create_cylinder_mesh,
    apply_collision, apply_dynamic_collision, apply_rigid_body,
    set_translate, set_transform, bind_material,
    ASSETS_DIR, Gf, UsdGeom, Sdf
)

EQUIPMENT_DIR = os.path.join(ASSETS_DIR, "equipment")


def _gen_microscope(output_dir):
    """Simplified microscope: base plate + column + eyepiece arm."""
    path = os.path.join(output_dir, "microscope.usda")
    stage, root = create_stage(path, "Microscope")

    body_mat = create_material(stage, "/Microscope/Materials/Body",
                               Gf.Vec3f(0.15, 0.15, 0.18), metallic=0.3, roughness=0.4)
    lens_mat = create_material(stage, "/Microscope/Materials/Lens",
                               Gf.Vec3f(0.1, 0.1, 0.12), metallic=0.6, roughness=0.2)

    # Base plate
    base = create_box_mesh(stage, "/Microscope/Base", 20, 3, 25)
    set_translate(base.GetPrim(), 0, 0, 0)
    apply_dynamic_collision(base.GetPrim())
    bind_material(base.GetPrim(), body_mat)

    # Stage (specimen platform)
    plat = create_box_mesh(stage, "/Microscope/Platform", 12, 1, 12)
    set_translate(plat.GetPrim(), 0, 15, 2)
    apply_dynamic_collision(plat.GetPrim())
    bind_material(plat.GetPrim(), body_mat)

    # Column
    col = create_cylinder_mesh(stage, "/Microscope/Column", 2.5, 40, segments=8)
    set_translate(col.GetPrim(), 0, 3, -8)
    apply_dynamic_collision(col.GetPrim())
    bind_material(col.GetPrim(), body_mat)

    # Eyepiece arm (horizontal)
    arm = create_box_mesh(stage, "/Microscope/Arm", 5, 5, 15)
    set_translate(arm.GetPrim(), 0, 35, -2)
    apply_dynamic_collision(arm.GetPrim())
    bind_material(arm.GetPrim(), body_mat)

    # Eyepiece tubes
    for name, dx in [("Left", -3), ("Right", 3)]:
        ep = create_cylinder_mesh(stage, f"/Microscope/Eyepiece/{name}", 1.5, 8, segments=8)
        set_transform(ep.GetPrim(), translate=(dx, 40, -8), rotate=(-30, 0, 0))
        apply_dynamic_collision(ep.GetPrim())
        bind_material(ep.GetPrim(), lens_mat)

    # Objective lens (below platform)
    obj = create_cylinder_mesh(stage, "/Microscope/Objective", 1, 5, segments=8)
    set_translate(obj.GetPrim(), 0, 10, 2)
    apply_dynamic_collision(obj.GetPrim())
    bind_material(obj.GetPrim(), lens_mat)

    apply_rigid_body(root.GetPrim(), mass=5.0)
    stage.GetRootLayer().Save()
    print(f"  Generated: {path}")


def _gen_fume_hood(output_dir):
    """Fume hood: box-like enclosure with open front, ~120cm wide."""
    path = os.path.join(output_dir, "fume_hood.usda")
    stage, root = create_stage(path, "FumeHood")

    body_mat = create_material(stage, "/FumeHood/Materials/Body",
                               Gf.Vec3f(0.8, 0.8, 0.78), roughness=0.4)
    glass_mat = create_material(stage, "/FumeHood/Materials/Glass",
                                Gf.Vec3f(0.85, 0.9, 0.95), roughness=0.1, metallic=0.0, opacity=0.3)

    W, H, D = 120, 100, 70
    WALL_T = 3

    # Back wall
    back = create_box_mesh(stage, "/FumeHood/Body/Back", W, H, WALL_T)
    set_translate(back.GetPrim(), 0, 0, -D/2)
    apply_collision(back.GetPrim())
    bind_material(back.GetPrim(), body_mat)

    # Left wall
    left = create_box_mesh(stage, "/FumeHood/Body/Left", WALL_T, H, D)
    set_translate(left.GetPrim(), -W/2, 0, 0)
    apply_collision(left.GetPrim())
    bind_material(left.GetPrim(), body_mat)

    # Right wall
    right = create_box_mesh(stage, "/FumeHood/Body/Right", WALL_T, H, D)
    set_translate(right.GetPrim(), W/2 - WALL_T, 0, 0)
    apply_collision(right.GetPrim())
    bind_material(right.GetPrim(), body_mat)

    # Top
    top = create_box_mesh(stage, "/FumeHood/Body/Top", W, WALL_T, D)
    set_translate(top.GetPrim(), 0, H - WALL_T, 0)
    apply_collision(top.GetPrim())
    bind_material(top.GetPrim(), body_mat)

    # Work surface
    work = create_box_mesh(stage, "/FumeHood/Body/WorkSurface", W - 2*WALL_T, WALL_T, D - WALL_T)
    set_translate(work.GetPrim(), 0, 0, WALL_T/2)
    apply_collision(work.GetPrim())
    bind_material(work.GetPrim(), body_mat)

    # Glass sash (front, partially open)
    sash = create_box_mesh(stage, "/FumeHood/Sash", W - 2*WALL_T, H * 0.4, 1)
    set_translate(sash.GetPrim(), 0, H * 0.6, D/2)
    bind_material(sash.GetPrim(), glass_mat)

    # Vent hood on top
    vent = create_box_mesh(stage, "/FumeHood/Vent", 30, 20, 30)
    set_translate(vent.GetPrim(), 0, H, -10)
    apply_collision(vent.GetPrim())
    bind_material(vent.GetPrim(), body_mat)

    apply_rigid_body(root.GetPrim(), mass=50.0, kinematic=True)
    stage.GetRootLayer().Save()
    print(f"  Generated: {path}")


def _gen_centrifuge(output_dir):
    """Lab centrifuge: cylindrical drum on a base box."""
    path = os.path.join(output_dir, "centrifuge.usda")
    stage, root = create_stage(path, "Centrifuge")

    body_mat = create_material(stage, "/Centrifuge/Materials/Body",
                               Gf.Vec3f(0.85, 0.85, 0.82), roughness=0.3, metallic=0.1)
    lid_mat = create_material(stage, "/Centrifuge/Materials/Lid",
                              Gf.Vec3f(0.7, 0.7, 0.72), roughness=0.3, metallic=0.2)

    # Base housing
    base = create_box_mesh(stage, "/Centrifuge/Base", 35, 15, 35)
    set_translate(base.GetPrim(), 0, 0, 0)
    apply_dynamic_collision(base.GetPrim())
    bind_material(base.GetPrim(), body_mat)

    # Drum
    drum = create_cylinder_mesh(stage, "/Centrifuge/Drum", 14, 20, segments=16)
    set_translate(drum.GetPrim(), 0, 15, 0)
    apply_dynamic_collision(drum.GetPrim())
    bind_material(drum.GetPrim(), body_mat)

    # Lid
    lid = create_cylinder_mesh(stage, "/Centrifuge/Lid", 15, 2, segments=16)
    set_translate(lid.GetPrim(), 0, 35, 0)
    apply_dynamic_collision(lid.GetPrim())
    bind_material(lid.GetPrim(), lid_mat)

    apply_rigid_body(root.GetPrim(), mass=8.0)
    stage.GetRootLayer().Save()
    print(f"  Generated: {path}")


def _gen_pipette_rack(output_dir):
    """Pipette rack: small stand with slots."""
    path = os.path.join(output_dir, "pipette_rack.usda")
    stage, root = create_stage(path, "PipetteRack")

    rack_mat = create_material(stage, "/PipetteRack/Materials/Rack",
                               Gf.Vec3f(0.3, 0.4, 0.6), roughness=0.5)

    # Base
    base = create_box_mesh(stage, "/PipetteRack/Base", 15, 2, 10)
    set_translate(base.GetPrim(), 0, 0, 0)
    apply_dynamic_collision(base.GetPrim())
    bind_material(base.GetPrim(), rack_mat)

    # Back stand
    stand = create_box_mesh(stage, "/PipetteRack/Stand", 15, 25, 2)
    set_translate(stand.GetPrim(), 0, 2, -4)
    apply_dynamic_collision(stand.GetPrim())
    bind_material(stand.GetPrim(), rack_mat)

    # Hooks/slots (simplified as small cylinders)
    for i in range(4):
        hook = create_cylinder_mesh(stage, f"/PipetteRack/Hook_{i}", 0.5, 3, segments=6)
        set_translate(hook.GetPrim(), -5 + i * 3.5, 20, -3)
        bind_material(hook.GetPrim(), rack_mat)

    apply_rigid_body(root.GetPrim(), mass=0.5)
    stage.GetRootLayer().Save()
    print(f"  Generated: {path}")


def _gen_monitor(output_dir):
    """Flat panel monitor on a stand: reusable for lab and office."""
    path = os.path.join(output_dir, "monitor.usda")
    stage, root = create_stage(path, "Monitor")

    screen_mat = create_material(stage, "/Monitor/Materials/Screen",
                                 Gf.Vec3f(0.05, 0.05, 0.08), roughness=0.1)
    frame_mat = create_material(stage, "/Monitor/Materials/Frame",
                                Gf.Vec3f(0.12, 0.12, 0.12), roughness=0.3, metallic=0.3)
    stand_mat = create_material(stage, "/Monitor/Materials/Stand",
                                Gf.Vec3f(0.2, 0.2, 0.2), metallic=0.5, roughness=0.3)

    # Screen panel (60cm wide, 35cm tall, thin)
    screen = create_box_mesh(stage, "/Monitor/Screen", 60, 35, 1.5)
    set_translate(screen.GetPrim(), 0, 20, 0)
    apply_dynamic_collision(screen.GetPrim())
    bind_material(screen.GetPrim(), screen_mat)

    # Bezel frame
    frame = create_box_mesh(stage, "/Monitor/Frame", 62, 37, 2)
    set_translate(frame.GetPrim(), 0, 19, -0.5)
    apply_dynamic_collision(frame.GetPrim())
    bind_material(frame.GetPrim(), frame_mat)

    # Stand neck
    neck = create_cylinder_mesh(stage, "/Monitor/Neck", 2, 18, segments=8)
    set_translate(neck.GetPrim(), 0, 2, -3)
    apply_dynamic_collision(neck.GetPrim())
    bind_material(neck.GetPrim(), stand_mat)

    # Stand base
    base = create_box_mesh(stage, "/Monitor/Base", 25, 2, 18)
    set_translate(base.GetPrim(), 0, 0, -3)
    apply_dynamic_collision(base.GetPrim())
    bind_material(base.GetPrim(), stand_mat)

    apply_rigid_body(root.GetPrim(), mass=4.0)
    stage.GetRootLayer().Save()
    print(f"  Generated: {path}")


def _gen_barcode_scanner(output_dir):
    """Handheld barcode scanner."""
    path = os.path.join(output_dir, "barcode_scanner.usda")
    stage, root = create_stage(path, "BarcodeScanner")

    body_mat = create_material(stage, "/BarcodeScanner/Materials/Body",
                               Gf.Vec3f(0.1, 0.1, 0.12), roughness=0.4)
    window_mat = create_material(stage, "/BarcodeScanner/Materials/Window",
                                 Gf.Vec3f(0.5, 0.1, 0.1), roughness=0.2)

    # Handle
    handle = create_box_mesh(stage, "/BarcodeScanner/Handle", 4, 12, 3)
    set_translate(handle.GetPrim(), 0, 0, 0)
    apply_dynamic_collision(handle.GetPrim())
    bind_material(handle.GetPrim(), body_mat)

    # Head (scanning part, angled forward)
    head = create_box_mesh(stage, "/BarcodeScanner/Head", 5, 4, 8)
    set_transform(head.GetPrim(), translate=(0, 12, 3), rotate=(-20, 0, 0))
    apply_dynamic_collision(head.GetPrim())
    bind_material(head.GetPrim(), body_mat)

    # Scan window (red)
    window = create_box_mesh(stage, "/BarcodeScanner/Window", 3, 0.5, 6)
    set_transform(window.GetPrim(), translate=(0, 12, 7), rotate=(-20, 0, 0))
    bind_material(window.GetPrim(), window_mat)

    apply_rigid_body(root.GetPrim(), mass=0.3)
    stage.GetRootLayer().Save()
    print(f"  Generated: {path}")


def generate():
    """Generate all equipment assets."""
    os.makedirs(EQUIPMENT_DIR, exist_ok=True)
    _gen_microscope(EQUIPMENT_DIR)
    _gen_fume_hood(EQUIPMENT_DIR)
    _gen_centrifuge(EQUIPMENT_DIR)
    _gen_pipette_rack(EQUIPMENT_DIR)
    _gen_monitor(EQUIPMENT_DIR)
    _gen_barcode_scanner(EQUIPMENT_DIR)
    print(f"Equipment assets generated in {EQUIPMENT_DIR}")


if __name__ == "__main__":
    generate()
