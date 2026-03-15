"""
Generate furniture assets: shelf unit, heavy duty rack, wheeled lab bench,
office desk, office chair, kitchen table, kitchen counter, and cabinet.
Each is a standalone .usda file in assets/furniture/.
"""

import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (
    create_stage, create_material, create_box_mesh, create_cylinder_mesh,
    apply_collision, apply_dynamic_collision, apply_rigid_body, apply_mesh_collision,
    set_translate, set_transform, bind_material,
    ASSETS_DIR, Gf, UsdGeom, UsdPhysics, Sdf
)

FURNITURE_DIR = os.path.join(ASSETS_DIR, "furniture")


def _gen_shelf_unit(output_dir):
    """4-shelf metal storage rack: 90cm wide, 200cm tall, 40cm deep."""
    path = os.path.join(output_dir, "shelf_unit.usda")
    stage, root = create_stage(path, "ShelfUnit")

    W, H, D = 90, 200, 40  # overall dimensions
    UPRIGHT_W = 3
    SHELF_THICK = 2
    NUM_SHELVES = 5  # including bottom

    # Materials
    frame_mat = create_material(stage, "/ShelfUnit/Materials/MetalFrame",
                                Gf.Vec3f(0.5, 0.5, 0.52), metallic=0.7, roughness=0.3)
    shelf_mat = create_material(stage, "/ShelfUnit/Materials/ShelfSurface",
                                Gf.Vec3f(0.45, 0.45, 0.47), metallic=0.5, roughness=0.5)

    # Frame uprights (4 corners)
    frame = UsdGeom.Xform.Define(stage, "/ShelfUnit/Frame")
    corners = [
        ("FL", 0, 0),
        ("FR", W - UPRIGHT_W, 0),
        ("BL", 0, D - UPRIGHT_W),
        ("BR", W - UPRIGHT_W, D - UPRIGHT_W),
    ]
    for name, x, z in corners:
        m = create_box_mesh(stage, f"/ShelfUnit/Frame/{name}", UPRIGHT_W, H, UPRIGHT_W)
        set_translate(m.GetPrim(), x - W/2 + UPRIGHT_W/2, 0, z - D/2 + UPRIGHT_W/2)
        apply_collision(m.GetPrim())
        bind_material(m.GetPrim(), frame_mat)

    # Shelves
    shelves = UsdGeom.Xform.Define(stage, "/ShelfUnit/Shelves")
    for i in range(NUM_SHELVES):
        shelf_y = i * (H - SHELF_THICK) / (NUM_SHELVES - 1)
        m = create_box_mesh(stage, f"/ShelfUnit/Shelves/Shelf_{i}",
                            W - 2 * UPRIGHT_W, SHELF_THICK, D)
        set_translate(m.GetPrim(), 0, shelf_y, 0)
        apply_collision(m.GetPrim())
        bind_material(m.GetPrim(), shelf_mat)

    # Apply rigid body to root (kinematic — furniture doesn't move by default)
    apply_rigid_body(root.GetPrim(), mass=15.0, kinematic=True)

    stage.GetRootLayer().Save()
    print(f"  Generated: {path}")


def _gen_heavy_duty_rack(output_dir):
    """Industrial pallet rack: 240cm wide, 300cm tall, 80cm deep."""
    path = os.path.join(output_dir, "heavy_duty_rack.usda")
    stage, root = create_stage(path, "HeavyDutyRack")

    W, H, D = 240, 280, 80
    UPRIGHT_W = 5
    BEAM_H = 8
    NUM_LEVELS = 4  # including bottom

    frame_mat = create_material(stage, "/HeavyDutyRack/Materials/SteelFrame",
                                Gf.Vec3f(0.2, 0.3, 0.6), metallic=0.8, roughness=0.3)
    deck_mat = create_material(stage, "/HeavyDutyRack/Materials/WoodDeck",
                               Gf.Vec3f(0.6, 0.45, 0.25), roughness=0.7)

    # 4 uprights
    frame = UsdGeom.Xform.Define(stage, "/HeavyDutyRack/Frame")
    for i, (name, x, z) in enumerate([
        ("FL", -W/2, -D/2), ("FR", W/2 - UPRIGHT_W, -D/2),
        ("BL", -W/2, D/2 - UPRIGHT_W), ("BR", W/2 - UPRIGHT_W, D/2 - UPRIGHT_W),
    ]):
        m = create_box_mesh(stage, f"/HeavyDutyRack/Frame/{name}", UPRIGHT_W, H, UPRIGHT_W)
        set_translate(m.GetPrim(), x + UPRIGHT_W/2, 0, z + UPRIGHT_W/2)
        apply_collision(m.GetPrim())
        bind_material(m.GetPrim(), frame_mat)

    # Horizontal beams and deck planks at each level
    levels = UsdGeom.Xform.Define(stage, "/HeavyDutyRack/Levels")
    for i in range(NUM_LEVELS):
        level_y = i * (H - BEAM_H) / (NUM_LEVELS - 1)
        # Front and back beams
        for side, z in [("Front", -D/2 + UPRIGHT_W), ("Back", D/2 - UPRIGHT_W - BEAM_H)]:
            beam = create_box_mesh(stage, f"/HeavyDutyRack/Levels/Level_{i}/{side}Beam",
                                   W - 2 * UPRIGHT_W, BEAM_H, UPRIGHT_W)
            set_translate(beam.GetPrim(), 0, level_y, z)
            apply_collision(beam.GetPrim())
            bind_material(beam.GetPrim(), frame_mat)
        # Deck surface
        deck = create_box_mesh(stage, f"/HeavyDutyRack/Levels/Level_{i}/Deck",
                               W - 2 * UPRIGHT_W, 3, D - 2 * UPRIGHT_W)
        set_translate(deck.GetPrim(), 0, level_y + BEAM_H, 0)
        apply_collision(deck.GetPrim())
        bind_material(deck.GetPrim(), deck_mat)

    apply_rigid_body(root.GetPrim(), mass=80.0, kinematic=True)
    stage.GetRootLayer().Save()
    print(f"  Generated: {path}")


def _gen_lab_bench_wheeled(output_dir):
    """Wheeled lab bench: 150cm wide, top at 90cm, 60cm deep, with 4 caster wheels."""
    path = os.path.join(output_dir, "lab_bench_wheeled.usda")
    stage, root = create_stage(path, "LabBench")

    W, D = 150, 60
    TOP_H = 90
    TOP_THICK = 4
    LEG_W = 4
    WHEEL_R = 4
    WHEEL_H = 2

    bench_mat = create_material(stage, "/LabBench/Materials/BenchTop",
                                Gf.Vec3f(0.85, 0.85, 0.85), roughness=0.3, metallic=0.1)
    leg_mat = create_material(stage, "/LabBench/Materials/Legs",
                              Gf.Vec3f(0.55, 0.55, 0.55), metallic=0.6, roughness=0.3)
    wheel_mat = create_material(stage, "/LabBench/Materials/Wheel",
                                Gf.Vec3f(0.15, 0.15, 0.15), roughness=0.8)

    # Tabletop
    top = create_box_mesh(stage, "/LabBench/Top", W, TOP_THICK, D)
    set_translate(top.GetPrim(), 0, TOP_H - TOP_THICK, 0)
    apply_dynamic_collision(top.GetPrim())
    bind_material(top.GetPrim(), bench_mat)

    # Under-bench shelf (for storage, at mid-height)
    shelf = create_box_mesh(stage, "/LabBench/Shelf", W - 10, 2, D - 10)
    set_translate(shelf.GetPrim(), 0, 30, 0)
    apply_dynamic_collision(shelf.GetPrim())
    bind_material(shelf.GetPrim(), leg_mat)

    # 4 legs
    legs = UsdGeom.Xform.Define(stage, "/LabBench/Legs")
    leg_positions = [
        ("FL", -W/2 + LEG_W, -D/2 + LEG_W),
        ("FR",  W/2 - LEG_W, -D/2 + LEG_W),
        ("BL", -W/2 + LEG_W,  D/2 - LEG_W),
        ("BR",  W/2 - LEG_W,  D/2 - LEG_W),
    ]
    for name, lx, lz in leg_positions:
        leg = create_box_mesh(stage, f"/LabBench/Legs/{name}",
                              LEG_W, TOP_H - TOP_THICK - WHEEL_R * 2, LEG_W)
        set_translate(leg.GetPrim(), lx, WHEEL_R * 2, lz)
        apply_dynamic_collision(leg.GetPrim())
        bind_material(leg.GetPrim(), leg_mat)

    # 4 caster wheels
    wheels = UsdGeom.Xform.Define(stage, "/LabBench/Wheels")
    for name, lx, lz in leg_positions:
        wheel = create_cylinder_mesh(stage, f"/LabBench/Wheels/Wheel_{name}",
                                     WHEEL_R, WHEEL_H, segments=12)
        # Wheel lies on its side — rotate 90 degrees around Z
        set_transform(wheel.GetPrim(), translate=(lx, WHEEL_R, lz), rotate=(0, 0, 90))
        apply_dynamic_collision(wheel.GetPrim())
        bind_material(wheel.GetPrim(), wheel_mat)

    # Dynamic rigid body — this bench can be pushed around
    apply_rigid_body(root.GetPrim(), mass=30.0, kinematic=False)

    stage.GetRootLayer().Save()
    print(f"  Generated: {path}")


def _gen_office_desk(output_dir):
    """Standard office desk: 120cm wide, 75cm tall, 60cm deep."""
    path = os.path.join(output_dir, "office_desk.usda")
    stage, root = create_stage(path, "OfficeDesk")

    W, H, D = 120, 75, 60
    TOP_THICK = 3
    LEG_W = 4
    PANEL_THICK = 2

    desk_mat = create_material(stage, "/OfficeDesk/Materials/DeskTop",
                               Gf.Vec3f(0.55, 0.40, 0.25), roughness=0.5)
    leg_mat = create_material(stage, "/OfficeDesk/Materials/Legs",
                              Gf.Vec3f(0.5, 0.5, 0.5), metallic=0.5, roughness=0.4)

    # Top
    top = create_box_mesh(stage, "/OfficeDesk/Top", W, TOP_THICK, D)
    set_translate(top.GetPrim(), 0, H - TOP_THICK, 0)
    apply_collision(top.GetPrim())
    bind_material(top.GetPrim(), desk_mat)

    # 4 legs
    for name, x, z in [("FL", -W/2+LEG_W/2, -D/2+LEG_W/2),
                         ("FR", W/2-LEG_W/2, -D/2+LEG_W/2),
                         ("BL", -W/2+LEG_W/2, D/2-LEG_W/2),
                         ("BR", W/2-LEG_W/2, D/2-LEG_W/2)]:
        leg = create_box_mesh(stage, f"/OfficeDesk/Legs/{name}", LEG_W, H - TOP_THICK, LEG_W)
        set_translate(leg.GetPrim(), x, 0, z)
        apply_collision(leg.GetPrim())
        bind_material(leg.GetPrim(), leg_mat)

    # Modesty panel (back)
    panel = create_box_mesh(stage, "/OfficeDesk/BackPanel", W - 2*LEG_W, H - TOP_THICK - 20, PANEL_THICK)
    set_translate(panel.GetPrim(), 0, 0, D/2 - LEG_W/2)
    apply_collision(panel.GetPrim())
    bind_material(panel.GetPrim(), desk_mat)

    apply_rigid_body(root.GetPrim(), mass=20.0, kinematic=True)
    stage.GetRootLayer().Save()
    print(f"  Generated: {path}")


def _gen_office_chair(output_dir):
    """Simple office chair: seat + backrest + base cylinder."""
    path = os.path.join(output_dir, "office_chair.usda")
    stage, root = create_stage(path, "OfficeChair")

    chair_mat = create_material(stage, "/OfficeChair/Materials/Fabric",
                                Gf.Vec3f(0.2, 0.2, 0.25), roughness=0.7)
    metal_mat = create_material(stage, "/OfficeChair/Materials/Metal",
                                Gf.Vec3f(0.4, 0.4, 0.4), metallic=0.6, roughness=0.3)

    SEAT_H = 47
    SEAT_W = 45
    SEAT_D = 42

    # Base cylinder (pedestal)
    base = create_cylinder_mesh(stage, "/OfficeChair/Base", 5, SEAT_H - 5, segments=8)
    set_translate(base.GetPrim(), 0, 0, 0)
    apply_dynamic_collision(base.GetPrim())
    bind_material(base.GetPrim(), metal_mat)

    # Base star (simplified as a flat disc)
    star = create_cylinder_mesh(stage, "/OfficeChair/Star", 25, 3, segments=10)
    set_translate(star.GetPrim(), 0, 0, 0)
    apply_dynamic_collision(star.GetPrim())
    bind_material(star.GetPrim(), metal_mat)

    # Seat
    seat = create_box_mesh(stage, "/OfficeChair/Seat", SEAT_W, 5, SEAT_D)
    set_translate(seat.GetPrim(), 0, SEAT_H - 5, 0)
    apply_dynamic_collision(seat.GetPrim())
    bind_material(seat.GetPrim(), chair_mat)

    # Backrest
    back = create_box_mesh(stage, "/OfficeChair/Backrest", SEAT_W, 35, 3)
    set_translate(back.GetPrim(), 0, SEAT_H, -SEAT_D/2 + 1.5)
    apply_dynamic_collision(back.GetPrim())
    bind_material(back.GetPrim(), chair_mat)

    apply_rigid_body(root.GetPrim(), mass=10.0, kinematic=False)
    stage.GetRootLayer().Save()
    print(f"  Generated: {path}")


def _gen_kitchen_table(output_dir):
    """Small kitchen/break room table: 80cm x 80cm, 75cm tall."""
    path = os.path.join(output_dir, "kitchen_table.usda")
    stage, root = create_stage(path, "KitchenTable")

    table_mat = create_material(stage, "/KitchenTable/Materials/Top",
                                Gf.Vec3f(0.7, 0.55, 0.35), roughness=0.5)
    leg_mat = create_material(stage, "/KitchenTable/Materials/Legs",
                              Gf.Vec3f(0.45, 0.45, 0.45), metallic=0.4, roughness=0.4)

    W, H, D = 80, 75, 80
    TOP_THICK = 3
    LEG_W = 4

    top = create_box_mesh(stage, "/KitchenTable/Top", W, TOP_THICK, D)
    set_translate(top.GetPrim(), 0, H - TOP_THICK, 0)
    apply_collision(top.GetPrim())
    bind_material(top.GetPrim(), table_mat)

    for name, x, z in [("FL", -W/2+4, -D/2+4), ("FR", W/2-4, -D/2+4),
                         ("BL", -W/2+4, D/2-4), ("BR", W/2-4, D/2-4)]:
        leg = create_box_mesh(stage, f"/KitchenTable/Legs/{name}", LEG_W, H - TOP_THICK, LEG_W)
        set_translate(leg.GetPrim(), x, 0, z)
        apply_collision(leg.GetPrim())
        bind_material(leg.GetPrim(), leg_mat)

    apply_rigid_body(root.GetPrim(), mass=12.0, kinematic=True)
    stage.GetRootLayer().Save()
    print(f"  Generated: {path}")


def _gen_kitchen_counter(output_dir):
    """L-shaped kitchen counter: two segments forming an L."""
    path = os.path.join(output_dir, "kitchen_counter.usda")
    stage, root = create_stage(path, "KitchenCounter")

    counter_mat = create_material(stage, "/KitchenCounter/Materials/Countertop",
                                  Gf.Vec3f(0.8, 0.8, 0.78), roughness=0.3, metallic=0.1)
    cabinet_mat = create_material(stage, "/KitchenCounter/Materials/Cabinet",
                                  Gf.Vec3f(0.85, 0.82, 0.75), roughness=0.5)

    COUNTER_H = 90
    COUNTER_D = 60
    TOP_THICK = 4

    # Long segment along south wall (X direction): 300cm
    # Cabinet body
    cab1 = create_box_mesh(stage, "/KitchenCounter/Segment1/Cabinet", 300, COUNTER_H - TOP_THICK, COUNTER_D)
    set_translate(cab1.GetPrim(), 150, 0, COUNTER_D/2)
    apply_collision(cab1.GetPrim())
    bind_material(cab1.GetPrim(), cabinet_mat)
    # Countertop
    top1 = create_box_mesh(stage, "/KitchenCounter/Segment1/Top", 300, TOP_THICK, COUNTER_D)
    set_translate(top1.GetPrim(), 150, COUNTER_H - TOP_THICK, COUNTER_D/2)
    apply_collision(top1.GetPrim())
    bind_material(top1.GetPrim(), counter_mat)

    # Short segment along east wall (Z direction): 200cm
    cab2 = create_box_mesh(stage, "/KitchenCounter/Segment2/Cabinet", COUNTER_D, COUNTER_H - TOP_THICK, 200)
    set_translate(cab2.GetPrim(), 300 - COUNTER_D/2, 0, COUNTER_D + 100)
    apply_collision(cab2.GetPrim())
    bind_material(cab2.GetPrim(), cabinet_mat)
    top2 = create_box_mesh(stage, "/KitchenCounter/Segment2/Top", COUNTER_D, TOP_THICK, 200)
    set_translate(top2.GetPrim(), 300 - COUNTER_D/2, COUNTER_H - TOP_THICK, COUNTER_D + 100)
    apply_collision(top2.GetPrim())
    bind_material(top2.GetPrim(), counter_mat)

    apply_rigid_body(root.GetPrim(), mass=60.0, kinematic=True)
    stage.GetRootLayer().Save()
    print(f"  Generated: {path}")


def _gen_cabinet(output_dir):
    """Storage cabinet: 80cm wide, 180cm tall, 40cm deep, with 2 doors."""
    path = os.path.join(output_dir, "cabinet.usda")
    stage, root = create_stage(path, "Cabinet")

    body_mat = create_material(stage, "/Cabinet/Materials/Body",
                               Gf.Vec3f(0.75, 0.72, 0.68), roughness=0.5)
    door_mat = create_material(stage, "/Cabinet/Materials/Door",
                               Gf.Vec3f(0.7, 0.68, 0.65), roughness=0.4)

    W, H, D = 80, 180, 40
    DOOR_THICK = 2
    WALL_T = 2

    # Cabinet body (open front)
    # Back
    back = create_box_mesh(stage, "/Cabinet/Body/Back", W, H, WALL_T)
    set_translate(back.GetPrim(), 0, 0, -D/2 + WALL_T/2)
    apply_collision(back.GetPrim())
    bind_material(back.GetPrim(), body_mat)
    # Left side
    left = create_box_mesh(stage, "/Cabinet/Body/Left", WALL_T, H, D)
    set_translate(left.GetPrim(), -W/2 + WALL_T/2, 0, 0)
    apply_collision(left.GetPrim())
    bind_material(left.GetPrim(), body_mat)
    # Right side
    right = create_box_mesh(stage, "/Cabinet/Body/Right", WALL_T, H, D)
    set_translate(right.GetPrim(), W/2 - WALL_T/2, 0, 0)
    apply_collision(right.GetPrim())
    bind_material(right.GetPrim(), body_mat)
    # Top
    top = create_box_mesh(stage, "/Cabinet/Body/Top", W, WALL_T, D)
    set_translate(top.GetPrim(), 0, H - WALL_T, 0)
    apply_collision(top.GetPrim())
    bind_material(top.GetPrim(), body_mat)
    # Bottom
    bottom = create_box_mesh(stage, "/Cabinet/Body/Bottom", W, WALL_T, D)
    set_translate(bottom.GetPrim(), 0, 0, 0)
    apply_collision(bottom.GetPrim())
    bind_material(bottom.GetPrim(), body_mat)

    # Internal shelves (3)
    for i in range(3):
        shelf_y = (i + 1) * H / 4
        shelf = create_box_mesh(stage, f"/Cabinet/Body/Shelf_{i}", W - 2*WALL_T, WALL_T, D - WALL_T)
        set_translate(shelf.GetPrim(), 0, shelf_y, WALL_T/2)
        apply_collision(shelf.GetPrim())
        bind_material(shelf.GetPrim(), body_mat)

    # Two doors (left and right)
    for name, dx in [("Left", -W/4), ("Right", W/4)]:
        door = create_box_mesh(stage, f"/Cabinet/Doors/{name}", W/2 - 1, H - 2, DOOR_THICK)
        set_translate(door.GetPrim(), dx, 1, D/2 - DOOR_THICK/2)
        apply_collision(door.GetPrim())
        bind_material(door.GetPrim(), door_mat)

    apply_rigid_body(root.GetPrim(), mass=25.0, kinematic=True)
    stage.GetRootLayer().Save()
    print(f"  Generated: {path}")


def generate():
    """Generate all furniture assets."""
    os.makedirs(FURNITURE_DIR, exist_ok=True)
    _gen_shelf_unit(FURNITURE_DIR)
    _gen_heavy_duty_rack(FURNITURE_DIR)
    _gen_lab_bench_wheeled(FURNITURE_DIR)
    _gen_office_desk(FURNITURE_DIR)
    _gen_office_chair(FURNITURE_DIR)
    _gen_kitchen_table(FURNITURE_DIR)
    _gen_kitchen_counter(FURNITURE_DIR)
    _gen_cabinet(FURNITURE_DIR)
    print(f"Furniture assets generated in {FURNITURE_DIR}")


if __name__ == "__main__":
    generate()
