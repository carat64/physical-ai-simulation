"""
Master generator for the Physical AI Simulation.
Runs all generation scripts in dependency order.

Usage:
    python generate_all.py             # Generate everything
    python generate_all.py --part 1    # Generate only part 1
    python generate_all.py --clean     # Clean generated files first
"""

import argparse
import os
import sys
import glob

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import PROJECT_DIR, ASSETS_DIR, ROOMS_DIR, BUILDING_DIR

GENERATORS = {
    1: ("Building Shell", "gen_building_shell"),
    2: ("Furniture Assets", "gen_furniture"),
    3: ("Room Layouts", "gen_rooms"),
    4: ("Scientific Equipment", "gen_equipment"),
    5: ("Supply Items", "gen_supplies"),
    6: ("Inventory Data", "gen_inventory"),
    7: ("Camera Assets", "gen_cameras"),
    8: ("Mobile Robot", "gen_robot"),
    # 9: Physics finalization (integrated into other generators)
    10: ("Building Assembly", "gen_building"),
    11: ("Session Layer (overrides)", "gen_session_layer"),
    12: ("Floor Plan DXF", "gen_floor_plan_dxf"),
}


def clean():
    """Remove all generated .usda files. Preserves overrides.usda (manual edits)."""
    protected = {"overrides.usda"}
    patterns = [
        os.path.join(BUILDING_DIR, "*.usda"),
        os.path.join(ROOMS_DIR, "*.usda"),
        os.path.join(ASSETS_DIR, "**", "*.usda"),
    ]
    removed = 0
    for pattern in patterns:
        for f in glob.glob(pattern, recursive=True):
            if os.path.basename(f) in protected:
                print(f"  Protected: {f}")
                continue
            os.remove(f)
            removed += 1
            print(f"  Removed: {f}")
    print(f"Cleaned {removed} files (overrides.usda preserved).")


def run_part(part_num):
    """Run a single generator by part number."""
    if part_num not in GENERATORS:
        print(f"Part {part_num} not yet implemented or not a generator.")
        return False

    name, module_name = GENERATORS[part_num]
    print(f"\n{'='*60}")
    print(f"Part {part_num}: {name}")
    print(f"{'='*60}")

    try:
        mod = __import__(module_name)
        mod.generate()
        return True
    except ImportError as e:
        print(f"  Module {module_name} not found (not yet implemented): {e}")
        return False
    except Exception as e:
        print(f"  ERROR in {module_name}: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    parser = argparse.ArgumentParser(description="Physical AI Simulation Generator")
    parser.add_argument("--part", type=int, help="Generate only this part number")
    parser.add_argument("--clean", action="store_true", help="Clean generated files first")
    args = parser.parse_args()

    if args.clean:
        print("Cleaning generated files...")
        clean()

    if args.part:
        success = run_part(args.part)
        if success:
            print(f"\nPart {args.part} complete.")
    else:
        # Run all parts in order
        results = {}
        for part_num in sorted(GENERATORS.keys()):
            results[part_num] = run_part(part_num)

        print(f"\n{'='*60}")
        print("Summary")
        print(f"{'='*60}")
        for part_num in sorted(results.keys()):
            name = GENERATORS[part_num][0]
            status = "OK" if results[part_num] else "SKIP/FAIL"
            print(f"  Part {part_num:2d}: [{status:9s}] {name}")


if __name__ == "__main__":
    main()
