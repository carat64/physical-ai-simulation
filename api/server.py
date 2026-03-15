"""
Physical AI Simulation — Inventory API Server

Usage:
    python server.py                    # Start on default port 8420
    python server.py --port 8080        # Custom port
    python server.py --migrate          # Migrate existing JSON data to SQLite

The API serves at: http://localhost:8420
Interactive docs at: http://localhost:8420/docs  (Swagger UI)
"""

import argparse
import json
import os
import sys

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Project paths
API_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(API_DIR)
INVENTORY_DIR = os.path.join(PROJECT_DIR, "inventory")
DB_PATH = os.path.join(INVENTORY_DIR, "inventory.db")

sys.path.insert(0, API_DIR)
from models import init_db, Item, BarcodeCounter
from routes import router, set_session_factory

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Physical AI Simulation — Inventory API",
    description="REST API for inventory tracking in the Physical AI Simulation facility.",
    version="0.1.0",
)

# CORS — allow requests from any origin (web apps, Omniverse extension)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)

# Serve the web dashboard
WEBAPP_DIR = os.path.join(PROJECT_DIR, "webapp")

from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

@app.get("/", include_in_schema=False)
def serve_dashboard():
    return FileResponse(os.path.join(WEBAPP_DIR, "index.html"))

# Serve any additional static files (CSS, JS, images) from webapp/
if os.path.isdir(WEBAPP_DIR):
    app.mount("/static", StaticFiles(directory=WEBAPP_DIR), name="static")


@app.on_event("startup")
def startup():
    os.makedirs(INVENTORY_DIR, exist_ok=True)
    Session = init_db(DB_PATH)
    set_session_factory(Session)
    print(f"Database: {DB_PATH}")
    print(f"Dashboard: http://localhost:8420/")
    print(f"API docs: http://localhost:8420/docs")


# ---------------------------------------------------------------------------
# JSON migration
# ---------------------------------------------------------------------------

def migrate_json_to_sqlite():
    """Import existing inventory_db.json into the SQLite database."""
    json_path = os.path.join(INVENTORY_DIR, "inventory_db.json")
    if not os.path.exists(json_path):
        print(f"No JSON file found at {json_path}")
        return

    os.makedirs(INVENTORY_DIR, exist_ok=True)
    Session = init_db(DB_PATH)
    session = Session()

    with open(json_path, "r") as f:
        data = json.load(f)

    # Check if DB already has items
    existing_count = session.query(Item).count()
    if existing_count > 0:
        print(f"Database already has {existing_count} items. Skipping migration.")
        print("To force re-migration, delete inventory.db first.")
        session.close()
        return

    items = data.get("items", [])
    migrated = 0
    for item_data in items:
        item = Item(
            barcode_id=item_data["barcode_id"],
            name=item_data["name"],
            category=item_data["category"],
            asset_type=item_data["asset_type"],
            current_room=item_data["current_room"],
            location_detail=item_data.get("location_detail", ""),
            status=item_data.get("status", "received"),
            weight_kg=item_data.get("weight_kg", 0.0),
            received_date=item_data.get("received_date", ""),
        )
        session.add(item)
        migrated += 1

    # Set up barcode counters from metadata
    metadata = data.get("metadata", {})
    next_ids = metadata.get("next_id", {})
    for prefix, next_num in next_ids.items():
        counter = BarcodeCounter(prefix=prefix, next_number=next_num)
        session.merge(counter)

    session.commit()
    session.close()
    print(f"Migrated {migrated} items from JSON to SQLite")
    print(f"Database: {DB_PATH}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Inventory API Server")
    parser.add_argument("--port", type=int, default=8420,
                        help="Port to run on (default: 8420)")
    parser.add_argument("--host", default="0.0.0.0",
                        help="Host to bind to (default: 0.0.0.0)")
    parser.add_argument("--migrate", action="store_true",
                        help="Migrate existing JSON inventory to SQLite, then exit")
    args = parser.parse_args()

    if args.migrate:
        migrate_json_to_sqlite()
    else:
        # Auto-migrate on first run if JSON exists and DB doesn't
        if not os.path.exists(DB_PATH) and os.path.exists(
                os.path.join(INVENTORY_DIR, "inventory_db.json")):
            print("First run: migrating JSON data to SQLite...")
            migrate_json_to_sqlite()

        print(f"\n  Dashboard: http://localhost:{args.port}/")
        print(f"  API docs:  http://localhost:{args.port}/docs")
        print()
        uvicorn.run(app, host=args.host, port=args.port, log_level="warning")
