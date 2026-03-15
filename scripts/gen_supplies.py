"""
Generate supply/inventory item assets.
Each is a standalone .usda file in assets/supplies/.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (
    create_stage, create_material, create_box_mesh, create_cylinder_mesh,
    apply_dynamic_collision, apply_rigid_body,
    set_translate, bind_material,
    ASSETS_DIR, Gf, UsdGeom, Sdf
)

SUPPLIES_DIR = os.path.join(ASSETS_DIR, "supplies")


def _gen_cardboard_box(output_dir, size_name, w, h, d):
    """Cardboard box of given dimensions."""
    prim_name = f"CardboardBox_{size_name}"
    path = os.path.join(output_dir, f"cardboard_box_{size_name.lower()}.usda")
    stage, root = create_stage(path, prim_name)

    box_mat = create_material(stage, f"/{prim_name}/Materials/Cardboard",
                              Gf.Vec3f(0.65, 0.50, 0.30), roughness=0.8)

    box = create_box_mesh(stage, f"/{prim_name}/Box", w, h, d)
    set_translate(box.GetPrim(), 0, 0, 0)
    apply_dynamic_collision(box.GetPrim())
    bind_material(box.GetPrim(), box_mat)

    # Tape strip on top
    tape_mat = create_material(stage, f"/{prim_name}/Materials/Tape",
                               Gf.Vec3f(0.6, 0.55, 0.4), roughness=0.5)
    tape = create_box_mesh(stage, f"/{prim_name}/Tape", w * 0.6, 0.2, 5)
    set_translate(tape.GetPrim(), 0, h, 0)
    bind_material(tape.GetPrim(), tape_mat)

    # Barcode label placeholder (white quad)
    label_mat = create_material(stage, f"/{prim_name}/Materials/Label",
                                Gf.Vec3f(0.95, 0.95, 0.95), roughness=0.3)
    label = create_box_mesh(stage, f"/{prim_name}/BarcodeLabel", 8, 4, 0.1)
    set_translate(label.GetPrim(), 0, h/2, d/2 + 0.1)
    bind_material(label.GetPrim(), label_mat)

    # Custom attribute for barcode (to be set per-instance)
    root.GetPrim().CreateAttribute("custom:barcode_id", Sdf.ValueTypeNames.String).Set("")
    root.GetPrim().CreateAttribute("custom:item_category", Sdf.ValueTypeNames.Token).Set("package")
    root.GetPrim().CreateAttribute("custom:item_status", Sdf.ValueTypeNames.Token).Set("received")

    # Mass scales with volume roughly
    volume_factor = (w * h * d) / (30 * 20 * 15)
    apply_rigid_body(root.GetPrim(), mass=1.0 * volume_factor)

    stage.GetRootLayer().Save()
    print(f"  Generated: {path}")


def _gen_reagent_bottle(output_dir):
    """Reagent bottle: cylinder with cap."""
    path = os.path.join(output_dir, "reagent_bottle.usda")
    stage, root = create_stage(path, "ReagentBottle")

    bottle_mat = create_material(stage, "/ReagentBottle/Materials/Glass",
                                 Gf.Vec3f(0.7, 0.85, 0.7), roughness=0.1, opacity=0.7)
    cap_mat = create_material(stage, "/ReagentBottle/Materials/Cap",
                              Gf.Vec3f(0.2, 0.2, 0.8), roughness=0.5)
    label_mat = create_material(stage, "/ReagentBottle/Materials/Label",
                                Gf.Vec3f(0.95, 0.95, 0.95), roughness=0.3)

    # Bottle body
    body = create_cylinder_mesh(stage, "/ReagentBottle/Body", 4, 15, segments=12)
    set_translate(body.GetPrim(), 0, 0, 0)
    apply_dynamic_collision(body.GetPrim())
    bind_material(body.GetPrim(), bottle_mat)

    # Neck (narrower)
    neck = create_cylinder_mesh(stage, "/ReagentBottle/Neck", 2, 3, segments=8)
    set_translate(neck.GetPrim(), 0, 15, 0)
    apply_dynamic_collision(neck.GetPrim())
    bind_material(neck.GetPrim(), bottle_mat)

    # Cap
    cap = create_cylinder_mesh(stage, "/ReagentBottle/Cap", 2.5, 2, segments=8)
    set_translate(cap.GetPrim(), 0, 18, 0)
    apply_dynamic_collision(cap.GetPrim())
    bind_material(cap.GetPrim(), cap_mat)

    # Label on side
    label = create_box_mesh(stage, "/ReagentBottle/BarcodeLabel", 5, 6, 0.1)
    set_translate(label.GetPrim(), 0, 5, 4.1)
    bind_material(label.GetPrim(), label_mat)

    root.GetPrim().CreateAttribute("custom:barcode_id", Sdf.ValueTypeNames.String).Set("")
    root.GetPrim().CreateAttribute("custom:item_category", Sdf.ValueTypeNames.Token).Set("reagent")
    root.GetPrim().CreateAttribute("custom:item_status", Sdf.ValueTypeNames.Token).Set("received")

    apply_rigid_body(root.GetPrim(), mass=0.5)
    stage.GetRootLayer().Save()
    print(f"  Generated: {path}")


def _gen_sample_container(output_dir):
    """Small sample container/vial."""
    path = os.path.join(output_dir, "sample_container.usda")
    stage, root = create_stage(path, "SampleContainer")

    body_mat = create_material(stage, "/SampleContainer/Materials/Body",
                               Gf.Vec3f(0.8, 0.85, 0.9), roughness=0.2, opacity=0.6)
    cap_mat = create_material(stage, "/SampleContainer/Materials/Cap",
                              Gf.Vec3f(0.8, 0.2, 0.2), roughness=0.5)

    body = create_cylinder_mesh(stage, "/SampleContainer/Body", 1.5, 7, segments=8)
    apply_dynamic_collision(body.GetPrim())
    bind_material(body.GetPrim(), body_mat)

    cap = create_cylinder_mesh(stage, "/SampleContainer/Cap", 1.8, 1, segments=8)
    set_translate(cap.GetPrim(), 0, 7, 0)
    apply_dynamic_collision(cap.GetPrim())
    bind_material(cap.GetPrim(), cap_mat)

    root.GetPrim().CreateAttribute("custom:barcode_id", Sdf.ValueTypeNames.String).Set("")
    root.GetPrim().CreateAttribute("custom:item_category", Sdf.ValueTypeNames.Token).Set("sample")
    root.GetPrim().CreateAttribute("custom:item_status", Sdf.ValueTypeNames.Token).Set("received")

    apply_rigid_body(root.GetPrim(), mass=0.05)
    stage.GetRootLayer().Save()
    print(f"  Generated: {path}")


def _gen_supply_crate(output_dir):
    """Plastic supply crate: open-top box."""
    path = os.path.join(output_dir, "supply_crate.usda")
    stage, root = create_stage(path, "SupplyCrate")

    crate_mat = create_material(stage, "/SupplyCrate/Materials/Plastic",
                                Gf.Vec3f(0.2, 0.3, 0.5), roughness=0.5)
    label_mat = create_material(stage, "/SupplyCrate/Materials/Label",
                                Gf.Vec3f(0.95, 0.95, 0.95), roughness=0.3)

    W, H, D = 40, 25, 30
    T = 2  # wall thickness

    # Bottom
    bottom = create_box_mesh(stage, "/SupplyCrate/Bottom", W, T, D)
    apply_dynamic_collision(bottom.GetPrim())
    bind_material(bottom.GetPrim(), crate_mat)

    # Walls (4 sides)
    for name, mesh_w, mesh_h, mesh_d, tx, tz in [
        ("Front", W, H, T, 0, D/2 - T/2),
        ("Back", W, H, T, 0, -D/2 + T/2),
        ("Left", T, H, D, -W/2 + T/2, 0),
        ("Right", T, H, D, W/2 - T/2, 0),
    ]:
        wall = create_box_mesh(stage, f"/SupplyCrate/Walls/{name}", mesh_w, mesh_h, mesh_d)
        set_translate(wall.GetPrim(), tx, T, tz)
        apply_dynamic_collision(wall.GetPrim())
        bind_material(wall.GetPrim(), crate_mat)

    # Label
    label = create_box_mesh(stage, "/SupplyCrate/BarcodeLabel", 8, 4, 0.1)
    set_translate(label.GetPrim(), 0, H/2, D/2 + 0.1)
    bind_material(label.GetPrim(), label_mat)

    root.GetPrim().CreateAttribute("custom:barcode_id", Sdf.ValueTypeNames.String).Set("")
    root.GetPrim().CreateAttribute("custom:item_category", Sdf.ValueTypeNames.Token).Set("crate")
    root.GetPrim().CreateAttribute("custom:item_status", Sdf.ValueTypeNames.Token).Set("received")

    apply_rigid_body(root.GetPrim(), mass=2.0)
    stage.GetRootLayer().Save()
    print(f"  Generated: {path}")


def _gen_pallet(output_dir):
    """Wooden pallet: 120cm x 80cm standard Euro pallet."""
    path = os.path.join(output_dir, "pallet.usda")
    stage, root = create_stage(path, "Pallet")

    wood_mat = create_material(stage, "/Pallet/Materials/Wood",
                               Gf.Vec3f(0.55, 0.40, 0.22), roughness=0.8)

    W, D = 120, 80
    BOARD_THICK = 2
    BLOCK_H = 10
    BOARD_W = 10

    # Top boards (5 boards across width)
    for i in range(5):
        bx = -W/2 + BOARD_W/2 + i * (W - BOARD_W) / 4
        board = create_box_mesh(stage, f"/Pallet/TopBoards/Board_{i}", BOARD_W, BOARD_THICK, D)
        set_translate(board.GetPrim(), bx, BLOCK_H + BOARD_THICK, 0)
        apply_dynamic_collision(board.GetPrim())
        bind_material(board.GetPrim(), wood_mat)

    # Bottom boards (3 runners)
    for i, bz in enumerate([-D/2 + BOARD_W/2, 0, D/2 - BOARD_W/2]):
        board = create_box_mesh(stage, f"/Pallet/BottomBoards/Board_{i}", W, BOARD_THICK, BOARD_W)
        set_translate(board.GetPrim(), 0, 0, bz)
        apply_dynamic_collision(board.GetPrim())
        bind_material(board.GetPrim(), wood_mat)

    # Support blocks (9 blocks in 3x3 grid)
    block_idx = 0
    for bx in [-W/2 + 10, 0, W/2 - 10]:
        for bz in [-D/2 + 10, 0, D/2 - 10]:
            block = create_box_mesh(stage, f"/Pallet/Blocks/Block_{block_idx}",
                                    10, BLOCK_H, 10)
            set_translate(block.GetPrim(), bx, BOARD_THICK, bz)
            apply_dynamic_collision(block.GetPrim())
            bind_material(block.GetPrim(), wood_mat)
            block_idx += 1

    root.GetPrim().CreateAttribute("custom:barcode_id", Sdf.ValueTypeNames.String).Set("")
    root.GetPrim().CreateAttribute("custom:item_category", Sdf.ValueTypeNames.Token).Set("pallet")
    root.GetPrim().CreateAttribute("custom:item_status", Sdf.ValueTypeNames.Token).Set("received")

    apply_rigid_body(root.GetPrim(), mass=25.0)
    stage.GetRootLayer().Save()
    print(f"  Generated: {path}")


def generate():
    """Generate all supply assets."""
    os.makedirs(SUPPLIES_DIR, exist_ok=True)
    _gen_cardboard_box(SUPPLIES_DIR, "Small", 30, 20, 15)
    _gen_cardboard_box(SUPPLIES_DIR, "Medium", 45, 30, 30)
    _gen_cardboard_box(SUPPLIES_DIR, "Large", 60, 40, 40)
    _gen_reagent_bottle(SUPPLIES_DIR)
    _gen_sample_container(SUPPLIES_DIR)
    _gen_supply_crate(SUPPLIES_DIR)
    _gen_pallet(SUPPLIES_DIR)
    print(f"Supply assets generated in {SUPPLIES_DIR}")


if __name__ == "__main__":
    generate()
