"""
Inventory management operations.
Python module for receiving, moving, querying, and reporting on tracked items.
Manipulates both the JSON inventory database and USD stages.
"""

import json
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import PROJECT_DIR, Sdf

INVENTORY_DIR = os.path.join(PROJECT_DIR, "inventory")
DB_PATH = os.path.join(INVENTORY_DIR, "inventory_db.json")
MANIFEST_PATH = os.path.join(INVENTORY_DIR, "barcode_manifest.json")


def _load_db():
    """Load the inventory database."""
    with open(DB_PATH, "r") as f:
        return json.load(f)


def _save_db(db):
    """Save the inventory database."""
    with open(DB_PATH, "w") as f:
        json.dump(db, f, indent=2)


def _load_manifest():
    """Load the barcode manifest."""
    with open(MANIFEST_PATH, "r") as f:
        return json.load(f)


def _save_manifest(manifest):
    """Save the barcode manifest."""
    with open(MANIFEST_PATH, "w") as f:
        json.dump(manifest, f, indent=2)


def _get_next_barcode(db, room):
    """Generate the next barcode ID for a given room."""
    prefixes = db["metadata"]["room_prefixes"]
    prefix = prefixes.get(room, "GEN")
    year = datetime.now().year
    next_id = db["metadata"]["next_id"].get(prefix, 1)
    barcode = f"{prefix}-{year}-{next_id:05d}"
    db["metadata"]["next_id"][prefix] = next_id + 1
    return barcode


def receive_item(name, category, asset_type, weight_kg=0.0, room="receiving",
                 location_detail=""):
    """
    Register a new item in the inventory system.

    Args:
        name: Human-readable item name
        category: Item category (reagent, consumable, sample, equipment, etc.)
        asset_type: USD asset type (reagent_bottle, cardboard_box_small, etc.)
        weight_kg: Weight in kilograms
        room: Room where item is initially placed (default: receiving)
        location_detail: Specific location within the room

    Returns:
        The assigned barcode ID
    """
    db = _load_db()
    barcode = _get_next_barcode(db, room)

    item = {
        "barcode_id": barcode,
        "name": name,
        "category": category,
        "asset_type": asset_type,
        "current_room": room,
        "location_detail": location_detail,
        "status": "received",
        "received_date": datetime.now().strftime("%Y-%m-%d"),
        "weight_kg": weight_kg,
    }

    db["items"].append(item)
    _save_db(db)

    # Update manifest
    manifest = _load_manifest()
    manifest[barcode] = {
        "name": name,
        "category": category,
        "current_room": room,
        "status": "received",
    }
    _save_manifest(manifest)

    print(f"Received item: {name} -> {barcode}")
    return barcode


def move_item(barcode_id, new_room, new_location_detail="", new_status=None):
    """
    Move an item to a new location.

    Args:
        barcode_id: The item's barcode
        new_room: Destination room
        new_location_detail: Specific location in the new room
        new_status: Optional new status (stored, in_use, etc.)

    Returns:
        True if successful, False if item not found
    """
    db = _load_db()

    for item in db["items"]:
        if item["barcode_id"] == barcode_id:
            old_room = item["current_room"]
            item["current_room"] = new_room
            item["location_detail"] = new_location_detail
            if new_status:
                item["status"] = new_status
            _save_db(db)

            # Update manifest
            manifest = _load_manifest()
            if barcode_id in manifest:
                manifest[barcode_id]["current_room"] = new_room
                if new_status:
                    manifest[barcode_id]["status"] = new_status
                _save_manifest(manifest)

            print(f"Moved {barcode_id}: {old_room} -> {new_room} ({new_location_detail})")
            return True

    print(f"Item not found: {barcode_id}")
    return False


def query_items(room=None, category=None, status=None):
    """
    Query items in the inventory with optional filters.

    Returns:
        List of matching items
    """
    db = _load_db()
    results = db["items"]

    if room:
        results = [i for i in results if i["current_room"] == room]
    if category:
        results = [i for i in results if i["category"] == category]
    if status:
        results = [i for i in results if i["status"] == status]

    return results


def find_item(barcode_id):
    """Look up a single item by barcode."""
    db = _load_db()
    for item in db["items"]:
        if item["barcode_id"] == barcode_id:
            return item
    return None


def generate_report():
    """Generate a summary report of the inventory."""
    db = _load_db()
    items = db["items"]

    report = {
        "total_items": len(items),
        "by_room": {},
        "by_category": {},
        "by_status": {},
    }

    for item in items:
        room = item["current_room"]
        cat = item["category"]
        status = item["status"]

        report["by_room"][room] = report["by_room"].get(room, 0) + 1
        report["by_category"][cat] = report["by_category"].get(cat, 0) + 1
        report["by_status"][status] = report["by_status"].get(status, 0) + 1

    return report


if __name__ == "__main__":
    # Demo: print inventory report
    report = generate_report()
    print("\n=== Inventory Report ===")
    print(f"Total items: {report['total_items']}")
    print("\nBy room:")
    for room, count in sorted(report["by_room"].items()):
        print(f"  {room}: {count}")
    print("\nBy category:")
    for cat, count in sorted(report["by_category"].items()):
        print(f"  {cat}: {count}")
    print("\nBy status:")
    for status, count in sorted(report["by_status"].items()):
        print(f"  {status}: {count}")
