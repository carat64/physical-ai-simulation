"""
Seed the database with barcoded locations throughout the facility.

Location barcode format: LOC-<ROOM>-<ZONE><SPOT>
Examples:
  LOC-RCV-DOCK       Receiving, loading dock area
  LOC-STR-R1S2       Store Room, Row 1, Shelf 2
  LOC-LAB-B3-TOP     Lab, Bench 3, top surface
  LOC-KIT-CAB-S1     Kitchen, Cabinet, Shelf 1

Usage:
    python seed_locations.py
"""

import os
import sys

API_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, API_DIR)

from models import init_db, Location

PROJECT_DIR = os.path.dirname(API_DIR)
DB_PATH = os.path.join(PROJECT_DIR, "inventory", "inventory.db")

# All facility locations
LOCATIONS = [
    # --- Receiving ---
    {"barcode": "LOC-RCV-DOCK",    "room": "receiving",  "zone": "LoadingDock", "spot": "",
     "description": "Receiving — Loading dock platform",
     "position_x": 300, "position_y": 60, "position_z": 1700},
    {"barcode": "LOC-RCV-FLOOR",   "room": "receiving",  "zone": "Floor",      "spot": "",
     "description": "Receiving — Open floor area",
     "position_x": 300, "position_y": 0, "position_z": 1400},
    {"barcode": "LOC-RCV-DESK",    "room": "receiving",  "zone": "ScannerDesk","spot": "TOP",
     "description": "Receiving — Scanner desk",
     "position_x": 200, "position_y": 75, "position_z": 1100},
    {"barcode": "LOC-RCV-RACK1",   "room": "receiving",  "zone": "HeavyRack1", "spot": "",
     "description": "Receiving — Heavy rack 1",
     "position_x": 450, "position_y": 0, "position_z": 1600},
    {"barcode": "LOC-RCV-RACK2",   "room": "receiving",  "zone": "HeavyRack2", "spot": "",
     "description": "Receiving — Heavy rack 2",
     "position_x": 450, "position_y": 0, "position_z": 1300},

    # --- Store Room (shelves in 2 rows of 3) ---
    {"barcode": "LOC-STR-R1S1",    "room": "store_room", "zone": "Row1",  "spot": "Shelf1",
     "description": "Store Room — Row 1, Shelf unit 1",
     "position_x": 750, "position_y": 0, "position_z": 1100},
    {"barcode": "LOC-STR-R1S2",    "room": "store_room", "zone": "Row1",  "spot": "Shelf2",
     "description": "Store Room — Row 1, Shelf unit 2",
     "position_x": 750, "position_y": 0, "position_z": 1320},
    {"barcode": "LOC-STR-R1S3",    "room": "store_room", "zone": "Row1",  "spot": "Shelf3",
     "description": "Store Room — Row 1, Shelf unit 3",
     "position_x": 750, "position_y": 0, "position_z": 1540},
    {"barcode": "LOC-STR-R2S1",    "room": "store_room", "zone": "Row2",  "spot": "Shelf1",
     "description": "Store Room — Row 2, Shelf unit 1",
     "position_x": 1050, "position_y": 0, "position_z": 1100},
    {"barcode": "LOC-STR-R2S2",    "room": "store_room", "zone": "Row2",  "spot": "Shelf2",
     "description": "Store Room — Row 2, Shelf unit 2",
     "position_x": 1050, "position_y": 0, "position_z": 1320},
    {"barcode": "LOC-STR-R2S3",    "room": "store_room", "zone": "Row2",  "spot": "Shelf3",
     "description": "Store Room — Row 2, Shelf unit 3",
     "position_x": 1050, "position_y": 0, "position_z": 1540},
    {"barcode": "LOC-STR-CAB",     "room": "store_room", "zone": "Cabinet","spot": "",
     "description": "Store Room — High-value cabinet",
     "position_x": 1300, "position_y": 0, "position_z": 1700},

    # --- Lab (4 benches + shelf + cabinet) ---
    {"barcode": "LOC-LAB-B1-TOP",  "room": "lab",  "zone": "Bench1", "spot": "TOP",
     "description": "Lab — Bench 1, top surface",
     "position_x": 250, "position_y": 90, "position_z": 250},
    {"barcode": "LOC-LAB-B2-TOP",  "room": "lab",  "zone": "Bench2", "spot": "TOP",
     "description": "Lab — Bench 2, top surface",
     "position_x": 650, "position_y": 90, "position_z": 250},
    {"barcode": "LOC-LAB-B3-TOP",  "room": "lab",  "zone": "Bench3", "spot": "TOP",
     "description": "Lab — Bench 3, top surface",
     "position_x": 250, "position_y": 90, "position_z": 550},
    {"barcode": "LOC-LAB-B4-TOP",  "room": "lab",  "zone": "Bench4", "spot": "TOP",
     "description": "Lab — Bench 4, top surface",
     "position_x": 650, "position_y": 90, "position_z": 550},
    {"barcode": "LOC-LAB-SHELF",   "room": "lab",  "zone": "ReagentShelf", "spot": "",
     "description": "Lab — Reagent shelf (east wall)",
     "position_x": 920, "position_y": 0, "position_z": 400},
    {"barcode": "LOC-LAB-CAB",     "room": "lab",  "zone": "ChemCabinet",  "spot": "",
     "description": "Lab — Chemical storage cabinet",
     "position_x": 920, "position_y": 0, "position_z": 600},
    {"barcode": "LOC-LAB-HOOD",    "room": "lab",  "zone": "FumeHood",     "spot": "",
     "description": "Lab — Fume hood work surface",
     "position_x": 500, "position_y": 0, "position_z": 720},

    # --- Office ---
    {"barcode": "LOC-OFF-DESK1",   "room": "office", "zone": "Desk1", "spot": "TOP",
     "description": "Office — Desk 1",
     "position_x": 1200, "position_y": 75, "position_z": 300},
    {"barcode": "LOC-OFF-DESK2",   "room": "office", "zone": "Desk2", "spot": "TOP",
     "description": "Office — Desk 2",
     "position_x": 1200, "position_y": 75, "position_z": 550},
    {"barcode": "LOC-OFF-SHELF",   "room": "office", "zone": "Bookshelf", "spot": "",
     "description": "Office — Bookshelf",
     "position_x": 1520, "position_y": 0, "position_z": 400},
    {"barcode": "LOC-OFF-CAB",     "room": "office", "zone": "FilingCab",  "spot": "",
     "description": "Office — Filing cabinet",
     "position_x": 1520, "position_y": 0, "position_z": 200},

    # --- Kitchen ---
    {"barcode": "LOC-KIT-CTR",     "room": "kitchen", "zone": "Counter", "spot": "TOP",
     "description": "Kitchen — Counter top",
     "position_x": 1750, "position_y": 90, "position_z": 100},
    {"barcode": "LOC-KIT-TBL",     "room": "kitchen", "zone": "Table",   "spot": "TOP",
     "description": "Kitchen — Table",
     "position_x": 1800, "position_y": 75, "position_z": 450},
    {"barcode": "LOC-KIT-CAB-S1",  "room": "kitchen", "zone": "Cabinet", "spot": "Shelf1",
     "description": "Kitchen — Cabinet, shelf 1",
     "position_x": 1650, "position_y": 45, "position_z": 650},
    {"barcode": "LOC-KIT-CAB-S2",  "room": "kitchen", "zone": "Cabinet", "spot": "Shelf2",
     "description": "Kitchen — Cabinet, shelf 2",
     "position_x": 1650, "position_y": 90, "position_z": 650},

    # --- Hallway ---
    {"barcode": "LOC-HALL-W",      "room": "hallway", "zone": "West",  "spot": "",
     "description": "Hallway — West end",
     "position_x": 200, "position_y": 0, "position_z": 900},
    {"barcode": "LOC-HALL-C",      "room": "hallway", "zone": "Center","spot": "",
     "description": "Hallway — Center",
     "position_x": 1000, "position_y": 0, "position_z": 900},
    {"barcode": "LOC-HALL-E",      "room": "hallway", "zone": "East",  "spot": "",
     "description": "Hallway — East end",
     "position_x": 1800, "position_y": 0, "position_z": 900},
]


def seed():
    Session = init_db(DB_PATH)
    session = Session()

    existing = session.query(Location).count()
    if existing > 0:
        print(f"Database already has {existing} locations. Skipping seed.")
        print("To re-seed, delete all locations first or drop the locations table.")
        session.close()
        return

    for loc_data in LOCATIONS:
        loc = Location(**loc_data)
        session.add(loc)

    session.commit()
    print(f"Seeded {len(LOCATIONS)} locations into the database.")
    print(f"Database: {DB_PATH}")

    # Print summary by room
    rooms = {}
    for loc_data in LOCATIONS:
        r = loc_data["room"]
        rooms[r] = rooms.get(r, 0) + 1
    for room, count in sorted(rooms.items()):
        print(f"  {room}: {count} locations")

    session.close()


if __name__ == "__main__":
    seed()
