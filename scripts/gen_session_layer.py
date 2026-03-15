"""
Generate the session/override layer files for manual editing in Isaac Sim / Omniverse.

Creates:
  building/building_final.usda   — the file you open in Isaac Sim (sublayers overrides + generated)
  building/overrides.usda        — your manual edits go here (never regenerated)

Workflow:
  1. Run generate_all.py to regenerate building_assembled.usda (the base scene)
  2. Run this script to create/update building_final.usda (only if it doesn't exist,
     or to reset it — overrides.usda is NEVER overwritten if it already exists)
  3. Open building_final.usda in Isaac Sim
  4. Move furniture, adjust layouts, etc.
  5. Save (Ctrl+S) — edits go into overrides.usda via the stronger sublayer
  6. Re-run generate_all.py anytime — your overrides.usda is preserved
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import BUILDING_DIR, METERS_PER_UNIT, Gf, UsdGeom

# Need raw Usd/Sdf for layer manipulation
from pxr import Usd, Sdf


def generate(force_reset=False):
    """Generate the session layer files."""
    os.makedirs(BUILDING_DIR, exist_ok=True)

    final_path = os.path.join(BUILDING_DIR, "building_final.usda")
    overrides_path = os.path.join(BUILDING_DIR, "overrides.usda")

    # --- Create overrides.usda (only if it doesn't exist) ---
    if not os.path.exists(overrides_path) or force_reset:
        override_stage = Usd.Stage.CreateNew(overrides_path)
        UsdGeom.SetStageUpAxis(override_stage, UsdGeom.Tokens.y)
        UsdGeom.SetStageMetersPerUnit(override_stage, METERS_PER_UNIT)

        # Create a comment prim to document what this file is for
        override_stage.SetDefaultPrim(
            UsdGeom.Xform.Define(override_stage, "/World").GetPrim()
        )

        # Add a documentation string as layer metadata
        layer = override_stage.GetRootLayer()
        layer.comment = (
            "Manual overrides layer for Physical AI Simulation.\n"
            "This file stores your manual edits made in Isaac Sim / Omniverse.\n"
            "It is NEVER overwritten by generate_all.py.\n"
            "To reset all manual edits, delete this file and re-run gen_session_layer.py."
        )
        override_stage.GetRootLayer().Save()
        if force_reset:
            print(f"  Reset: {overrides_path}")
        else:
            print(f"  Created: {overrides_path}")
    else:
        print(f"  Preserved (exists): {overrides_path}")

    # --- Create/update building_final.usda (always recreated) ---
    # This is a thin wrapper that sublayers overrides on top of the generated scene
    final_stage = Usd.Stage.CreateNew(final_path)
    UsdGeom.SetStageUpAxis(final_stage, UsdGeom.Tokens.y)
    UsdGeom.SetStageMetersPerUnit(final_stage, METERS_PER_UNIT)

    root_layer = final_stage.GetRootLayer()

    # Sublayers: overrides on top (stronger), generated on bottom (weaker)
    # USD sublayer order: first = strongest
    root_layer.subLayerPaths = [
        "./overrides.usda",
        "./building_assembled.usda",
    ]

    # Set the default prim (inherited from building_assembled via composition)
    root_layer.defaultPrim = "World"

    # Add documentation
    root_layer.comment = (
        "Physical AI Simulation — Final Scene\n"
        "Open THIS file in Isaac Sim / Omniverse.\n"
        "Sublayers:\n"
        "  overrides.usda          — your manual edits (preserved across regeneration)\n"
        "  building_assembled.usda — generated scene (recreated by generate_all.py)\n"
        "\n"
        "Your Ctrl+S saves go into overrides.usda automatically."
    )

    root_layer.Save()
    print(f"  Created: {final_path}")
    print()
    print("  Open in Isaac Sim: building/building_final.usda")
    print("  Your manual edits are saved to: building/overrides.usda")
    print("  Regenerating with generate_all.py will NOT lose your edits.")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true",
                        help="Reset overrides.usda (WARNING: discards all manual edits)")
    args = parser.parse_args()
    generate(force_reset=args.reset)
