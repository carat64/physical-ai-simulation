# CLAUDE.md — Physical AI Simulation

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

OpenUSD-based facility simulation for NVIDIA Omniverse / Isaac Sim. Simulates a facility with 5 rooms (receiving, store room, lab, office, kitchen) where items are received, tracked via barcodes, stored, used, and monitored by cameras and robots.

## Dependencies

This project depends on the **OpenUSD distribution** located at the parent directory (`../`). The parent `usd_root` contains:
- `bin/`, `lib/`, `plugin/usd/` — USD binaries and DLLs
- `lib/python/` — Python bindings (`from pxr import Usd, UsdGeom, ...`)
- `scripts/set_usd_env.bat` — environment setup

Python packages (install in your venv): `fastapi`, `uvicorn`, `sqlalchemy`, `ezdxf`, `svgwrite`, `svgpathtools`

## Key Commands

```bat
# Generate all USD files (building, assets, rooms)
python scripts/generate_all.py

# Start the inventory API server (keep running in a terminal)
api\run.bat
# Dashboard: http://localhost:8420/
# API docs:  http://localhost:8420/docs

# Generate floor plan DXF
python scripts/gen_floor_plan_dxf.py

# Convert floor plan for PowerPoint editing
python scripts/floor_plan_to_svg.py
```

## Architecture

```
scripts/         Python generators that produce .usda files
  common.py        Shared utilities (USD env, mesh helpers, physics, materials)
  gen_*.py         Individual generators (building, furniture, equipment, etc.)
  generate_all.py  Master orchestrator (run this to regenerate everything)

assets/          Standalone .usda asset files (furniture, equipment, supplies, cameras, robots)
rooms/           Room layout .usda files (reference assets with positions)
building/        Building shell + assembled scene + override layer
  building_final.usda     ← Open THIS in Isaac Sim (not building_assembled.usda)
  overrides.usda          ← User's manual edits (NEVER overwritten by generators)
  building_assembled.usda ← Generated (recreated by generate_all.py)

api/             FastAPI REST server + SQLAlchemy models for inventory
  server.py        API server (port 8420)
  models.py        Database models: Item, Location, History, BarcodeCounter
  routes.py        REST endpoints (/items, /locations, /report, etc.)
  seed_locations.py  Seeds 30 physical locations into the database

extension/       Omniverse Kit extension (works in both Omniverse and Isaac Sim)
  exts/phys_ai_sim/
    extension.toml       Extension metadata (must be at this level for Kit discovery)
    phys_ai_sim/
      extension.py       Main UI panel (Scene, Inventory, Cameras, Robot sections)
      inventory_manager.py  Inventory CRUD via REST API + USD stage integration
      scene_utils.py     Physics validation, camera/robot queries

webapp/          Web dashboard (served by FastAPI at http://localhost:8420/)
  index.html       Single-page inventory management UI

inventory/       Runtime data (not tracked in git)
  inventory.db     SQLite database
```

## Generation Pipeline

`generate_all.py` runs 12 parts sequentially (order matters — later parts reference earlier outputs). Each `gen_*.py` exports a `generate()` function with no arguments. Part 9 is intentionally omitted (physics finalization was distributed into other generators).

The `clean()` function recursively deletes all generated `.usda` files but **explicitly skips `overrides.usda`**. The `--clean` flag triggers this before regeneration.

### Generator Contract (common.py)

All generators use `common.py` which auto-executes `setup_usd_env()` at import time (adds DLL dirs and Python paths for Windows). Key helpers:
- `create_stage(path, name)` — creates a stage with Y-up, metersPerUnit=0.01, and a `/World` Xform as `defaultPrim`
- `create_material()` — UsdPreviewSurface with conditional metallic/opacity inputs (Omniverse-compatible)
- `create_box_mesh()` — manually computes per-face normals (hard edges, no smoothing)
- `apply_collision()` — static geometry (walls, shelves)
- `apply_dynamic_collision()` — dynamic items with `convexHull` approximation
- `apply_rigid_body()` — full RigidBodyAPI with optional mass and kinematic flag

### Custom Attributes Pattern

Assets define empty custom attributes at generation time; the extension fills them at runtime:
```python
prim.CreateAttribute("custom:barcode_id", Sdf.ValueTypeNames.String).Set("")
prim.CreateAttribute("custom:item_category", Sdf.ValueTypeNames.Token).Set("package")
```

## USD Sublayer / Override System

**This is the core architectural pattern.** `building_final.usda` defines:
```
subLayerPaths = ["./overrides.usda", "./building_assembled.usda"]
```
First sublayer is strongest — any prim in `overrides.usda` wins over the same path in `building_assembled.usda`. This means:
- Manual Isaac Sim edits (transforms, visibility, new prims) survive regeneration
- `gen_session_layer.py` creates `overrides.usda` only if it doesn't already exist
- `building_final.usda` is recreated every run (it's just a thin sublayer wrapper)
- Orphaned overrides (from renamed prims) become inert but harmless

When saving in Isaac Sim with authoring layer set to `overrides.usda`, Ctrl+S writes edits there automatically.

## API Server Design

- **Port 8420** — hard-coded in both API server and extension (no config file)
- **SQLite with WAL mode** for concurrent access, foreign keys enabled
- **Auto-barcode generation** via `BarcodeCounter` table: `ITM-YYYY-NNNNN` format
- **Location auto-resolution**: POST `/items` with `location_barcode` auto-fills room from Location record
- **JSON migration**: at startup, checks if `.db` is missing but `.json` exists, then migrates
- **History is append-only**: tracks every action (received, moved, status_change, position_update, disposed)

## Extension Patterns

- **API-first with fallback**: tries REST API, falls back to read-only JSON if API is down
- **Items spawn under `/World/Inventory`** (top level, not nested in room references — avoids composition arc scoping issues)
- **Safe prim naming**: barcode hyphens stripped (`ITM-2025-00001` → `ITM_2025_00001`) because USD prim names can't have hyphens
- **Spawning creates references**: `prim.GetReferences().AddReference(asset_file_path)` with absolute paths (backslashes → forward slashes)
- **Robot movement is direct transform edits**, not physics-driven (despite having RigidBodyAPI with kinematic=True)
- **Camera/robot discovery uses `custom:camera_id`/`custom:robot_id` attributes**, searching up the prim hierarchy

## Conventions

- All coordinates in **centimeters** (`metersPerUnit = 0.01`)
- Y-up axis, X = East, Z = North
- Origin (0,0,0) at southwest corner of building, floor level
- Room .usda files use room-local (0,0,0) at their southwest corner; positioned via translate in `building_assembled.usda`
- `defaultPrim` set on every .usda file
- UsdPreviewSurface materials (Omniverse-compatible)
- Static colliders: `CollisionAPI` (triangle mesh OK)
- Dynamic rigid bodies: `CollisionAPI` + `MeshCollisionAPI` with `physics:approximation = "convexHull"`
- Furniture uses `kinematic=True` (won't move in sim); supplies use dynamic mass scaled by volume
- Item barcodes: `ITM-YYYY-NNNNN` (location-independent)
- Location barcodes: `LOC-<ROOM>-<ZONE><SPOT>` (fixed labels on physical spots)
- Relative path references in generated USD (e.g., `"../assets/cameras/wall_camera.usda"`)
- No payloads or variants — all stages fully loaded

## Important Workflows

### Regenerating USD files
`python scripts/generate_all.py` — rebuilds all generated .usda files. Safe to run anytime:
- `overrides.usda` is NEVER overwritten (user's manual Isaac Sim edits preserved)
- `inventory.db` is NEVER overwritten (inventory data preserved)
- Use `--clean` to remove generated files first (still protects overrides)

### Opening in Isaac Sim
Always open `building/building_final.usda` (not `building_assembled.usda`). This loads the override layer on top so manual edits persist.

### Extension installation
In Isaac Sim: Window > Extensions > gear > add search path:
`C:\Users\three\Documents\usd_root\physical_ai_simulation\extension\exts`

### Database migrations
When adding columns to SQLAlchemy models, existing SQLite databases need manual `ALTER TABLE`:
```python
import sqlite3
db = sqlite3.connect('inventory/inventory.db')
db.execute('ALTER TABLE items ADD COLUMN new_col TEXT DEFAULT ""')
db.commit()
```
SQLAlchemy's `create_all()` only creates new tables, not new columns on existing tables.

## What NOT to Regenerate

- `building/overrides.usda` — user's manual scene edits
- `inventory/inventory.db` — live inventory data
- Extension code — it's hand-written, not generated

## Docs Reference

- `docs/BUILD_LOG.md` — detailed record of everything built, issues, and resolutions
- `docs/OVERRIDE_WORKFLOW.md` — how the sublayer system preserves manual edits
- `docs/FLOOR_PLAN_EDITING_WORKFLOW.md` — PowerPoint round-trip for floor plan editing
- `docs/OBJECT_PLACEMENT_GUIDE.md` — keyboard shortcuts for Omniverse/Isaac Sim
- `docs/FLOOR_PLAN_ARCHITECTURAL.md` — dimensions in feet with item sizes
