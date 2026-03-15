"""
Generate initial inventory data: inventory_db.json and barcode_manifest.json.
Populates rooms with tracked supply instances.
"""

import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import PROJECT_DIR

INVENTORY_DIR = os.path.join(PROJECT_DIR, "inventory")

# Initial inventory items
INITIAL_INVENTORY = [
    {
        "barcode_id": "RCV-2026-00001",
        "name": "Cardboard Box - Lab Gloves (Large)",
        "category": "consumable",
        "asset_type": "cardboard_box_large",
        "current_room": "receiving",
        "location_detail": "Pallet_1",
        "status": "received",
        "received_date": "2026-03-13",
        "weight_kg": 5.0,
    },
    {
        "barcode_id": "RCV-2026-00002",
        "name": "Cardboard Box - Pipette Tips 1000ct",
        "category": "consumable",
        "asset_type": "cardboard_box_medium",
        "current_room": "receiving",
        "location_detail": "Pallet_1",
        "status": "received",
        "received_date": "2026-03-13",
        "weight_kg": 2.5,
    },
    {
        "barcode_id": "STR-2026-00001",
        "name": "Supply Crate - Beakers 250ml (12pk)",
        "category": "glassware",
        "asset_type": "supply_crate",
        "current_room": "store_room",
        "location_detail": "ShelfRow1_0/Shelf_1",
        "status": "stored",
        "received_date": "2026-03-10",
        "weight_kg": 3.0,
    },
    {
        "barcode_id": "STR-2026-00002",
        "name": "Supply Crate - Petri Dishes (50pk)",
        "category": "consumable",
        "asset_type": "supply_crate",
        "current_room": "store_room",
        "location_detail": "ShelfRow1_0/Shelf_2",
        "status": "stored",
        "received_date": "2026-03-10",
        "weight_kg": 1.5,
    },
    {
        "barcode_id": "LAB-2026-00001",
        "name": "Reagent Bottle - NaCl 1M (500ml)",
        "category": "reagent",
        "asset_type": "reagent_bottle",
        "current_room": "lab",
        "location_detail": "ReagentShelf/Shelf_0",
        "status": "in_use",
        "received_date": "2026-03-08",
        "weight_kg": 0.6,
    },
    {
        "barcode_id": "LAB-2026-00002",
        "name": "Reagent Bottle - HCl 0.1M (500ml)",
        "category": "reagent",
        "asset_type": "reagent_bottle",
        "current_room": "lab",
        "location_detail": "ReagentShelf/Shelf_1",
        "status": "in_use",
        "received_date": "2026-03-08",
        "weight_kg": 0.55,
    },
    {
        "barcode_id": "LAB-2026-00003",
        "name": "Reagent Bottle - Ethanol 95% (1L)",
        "category": "reagent",
        "asset_type": "reagent_bottle",
        "current_room": "lab",
        "location_detail": "ReagentShelf/Shelf_2",
        "status": "in_use",
        "received_date": "2026-03-05",
        "weight_kg": 0.85,
    },
    {
        "barcode_id": "LAB-2026-00004",
        "name": "Sample Container - Culture A",
        "category": "sample",
        "asset_type": "sample_container",
        "current_room": "lab",
        "location_detail": "Bench_3/top",
        "status": "in_use",
        "received_date": "2026-03-12",
        "weight_kg": 0.05,
    },
    {
        "barcode_id": "LAB-2026-00005",
        "name": "Sample Container - Culture B",
        "category": "sample",
        "asset_type": "sample_container",
        "current_room": "lab",
        "location_detail": "Bench_3/top",
        "status": "in_use",
        "received_date": "2026-03-12",
        "weight_kg": 0.05,
    },
    {
        "barcode_id": "LAB-2026-00006",
        "name": "Sample Container - Control",
        "category": "sample",
        "asset_type": "sample_container",
        "current_room": "lab",
        "location_detail": "Bench_3/top",
        "status": "in_use",
        "received_date": "2026-03-12",
        "weight_kg": 0.05,
    },
    {
        "barcode_id": "LAB-2026-00007",
        "name": "Sample Container - Blank",
        "category": "sample",
        "asset_type": "sample_container",
        "current_room": "lab",
        "location_detail": "Bench_3/top",
        "status": "in_use",
        "received_date": "2026-03-12",
        "weight_kg": 0.05,
    },
    {
        "barcode_id": "STR-2026-00003",
        "name": "Reagent Bottle - PBS Buffer (1L)",
        "category": "reagent",
        "asset_type": "reagent_bottle",
        "current_room": "store_room",
        "location_detail": "ShelfRow2_1/Shelf_1",
        "status": "stored",
        "received_date": "2026-03-07",
        "weight_kg": 1.1,
    },
    {
        "barcode_id": "KIT-2026-00001",
        "name": "Cardboard Box - Coffee Supplies",
        "category": "kitchen",
        "asset_type": "cardboard_box_small",
        "current_room": "kitchen",
        "location_detail": "SupplyCabinet/Shelf_0",
        "status": "stored",
        "received_date": "2026-03-11",
        "weight_kg": 1.0,
    },
    {
        "barcode_id": "RCV-2026-00003",
        "name": "Pallet - Mixed Incoming Shipment",
        "category": "pallet",
        "asset_type": "pallet",
        "current_room": "receiving",
        "location_detail": "LoadingDock",
        "status": "received",
        "received_date": "2026-03-13",
        "weight_kg": 25.0,
    },
]


def generate():
    """Generate inventory JSON files. Skips if they already exist to preserve live data."""
    os.makedirs(INVENTORY_DIR, exist_ok=True)

    db_path = os.path.join(INVENTORY_DIR, "inventory_db.json")
    manifest_path = os.path.join(INVENTORY_DIR, "barcode_manifest.json")

    if os.path.exists(db_path) and os.path.exists(manifest_path):
        print(f"  Preserved (exists): {db_path}")
        print(f"  Preserved (exists): {manifest_path}")
        print(f"Inventory data preserved in {INVENTORY_DIR}")
        return

    # Inventory database
    inventory_db = {
        "metadata": {
            "version": "1.0",
            "created": "2026-03-13",
            "facility": "Physical AI Simulation Facility",
            "barcode_format": "<ROOM_PREFIX>-YYYY-NNNNN",
            "room_prefixes": {
                "receiving": "RCV",
                "store_room": "STR",
                "lab": "LAB",
                "office": "OFF",
                "kitchen": "KIT",
            },
            "next_id": {
                "RCV": 4,
                "STR": 4,
                "LAB": 8,
                "OFF": 1,
                "KIT": 2,
            },
        },
        "items": INITIAL_INVENTORY,
    }

    db_path = os.path.join(INVENTORY_DIR, "inventory_db.json")
    with open(db_path, "w") as f:
        json.dump(inventory_db, f, indent=2)
    print(f"  Generated: {db_path}")

    # Barcode manifest (quick lookup)
    manifest = {}
    for item in INITIAL_INVENTORY:
        manifest[item["barcode_id"]] = {
            "name": item["name"],
            "category": item["category"],
            "current_room": item["current_room"],
            "status": item["status"],
        }

    manifest_path = os.path.join(INVENTORY_DIR, "barcode_manifest.json")
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)
    print(f"  Generated: {manifest_path}")
    print(f"Inventory data generated in {INVENTORY_DIR}")


if __name__ == "__main__":
    generate()
