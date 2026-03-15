# Physical AI Simulation — Build Log

Record of everything built, issues encountered, and how they were resolved.

---

## Part 1: Project Scaffolding + Building Shell
**Date:** 2026-03-14

### Built
- `scripts/common.py` — shared utilities: USD env setup, `create_material()`, `create_box_mesh()`, `create_cylinder_mesh()`, `create_ramp_mesh()`, `apply_collision()`, `apply_rigid_body()`, `set_translate()`, `set_transform()`, `create_physics_scene()`
- `scripts/gen_building_shell.py` — generates building with floor, ceiling, exterior walls (with door openings), interior partitions with doorways, hallway, loading dock ramp and platform, room lighting
- `run.bat` — wrapper script to set USD env and run generators
- `docs/README.md`, `docs/FLOOR_PLAN.md`

### Building Layout
- ~20m x 18m facility, 5 rooms: Receiving, Store Room, Lab, Office, Kitchen
- Connected by a 2m-wide east-west hallway
- Loading dock on north wall of Receiving with external ramp
- Main entrance on south wall center
- All coordinates in centimeters (metersPerUnit = 0.01), Y-up

### Issues & Resolutions

**Issue:** `build_wall_segment()` function had 9 parameters (x, z without y), but "above door" calls passed 10 (x, y, z). TypeError on first run.
**Fix:** Added `y` parameter to `build_wall_segment()` signature and updated all call sites — some needed explicit `y=0` added.

**Issue:** `UsdLux` not imported in gen_building_shell.py.
**Fix:** Added `UsdLux` to the import list from common.py.

---

## Part 2: Furniture Assets
**Date:** 2026-03-14

### Built
8 standalone `.usda` furniture assets in `assets/furniture/`:
- `shelf_unit.usda` — 4-shelf metal rack (90x200x40cm), kinematic
- `heavy_duty_rack.usda` — industrial pallet rack (240x280x80cm), kinematic
- `lab_bench_wheeled.usda` — wheeled bench (150x90x60cm), dynamic, 30kg
- `office_desk.usda` — standard desk (120x75x60cm), kinematic
- `office_chair.usda` — swivel chair, dynamic, 10kg
- `kitchen_table.usda` — break room table (80x75x80cm), kinematic
- `kitchen_counter.usda` — L-shaped counter, kinematic
- `cabinet.usda` — storage cabinet with 3 internal shelves and 2 doors, kinematic

### Design Decisions
- Each asset is a standalone file with `defaultPrim` set, materials, physics, and extent
- Origin at bottom-center for all furniture
- Kinematic = static furniture (won't move in physics). Dynamic = can be pushed/moved
- UsdPreviewSurface materials for Omniverse compatibility

---

## Part 3: Room Layouts
**Date:** 2026-03-14

### Built
5 room layout files in `rooms/`, each referencing furniture assets via USD composition:
- `receiving.usda` — 2 heavy racks, shelf, scanner desk, barcode scanner, monitor, pallet with incoming boxes
- `store_room.usda` — 6 shelf units in 2 rows of 3, cabinet, supply crates, reagent bottle
- `lab.usda` — 4 wheeled benches (2x2 grid), microscope, centrifuge, pipette rack, monitor, fume hood, reagent shelf, chemical cabinet, reagent bottles, sample containers
- `office.usda` — 2 desks with monitors, 2 chairs, bookshelf, filing cabinet
- `kitchen.usda` — L-shaped counter, table, 2 chairs, supply cabinet

### Design Decisions
- Room-local coordinate system (origin at room's southwest corner)
- Building assembly translates each room to its building-coordinate position
- Assets referenced with relative paths (`../assets/furniture/shelf_unit.usda`)

---

## Part 4: Scientific Equipment Assets
**Date:** 2026-03-14

### Built
6 equipment assets in `assets/equipment/`:
- `microscope.usda` — base, column, eyepiece arm, objective lens (5kg, dynamic)
- `fume_hood.usda` — enclosure with glass sash and vent (50kg, kinematic)
- `centrifuge.usda` — drum on base housing (8kg, dynamic)
- `pipette_rack.usda` — stand with hook slots (0.5kg, dynamic)
- `monitor.usda` — flat panel on stand (4kg, dynamic, reused for lab + office)
- `barcode_scanner.usda` — handheld scanner with scan window (0.3kg, dynamic)

---

## Part 5: Supply/Inventory Item Assets
**Date:** 2026-03-14

### Built
7 supply assets in `assets/supplies/`:
- `cardboard_box_small/medium/large.usda` — with tape strip and barcode label placeholder
- `reagent_bottle.usda` — cylinder body, neck, cap, barcode label
- `sample_container.usda` — small vial with cap
- `supply_crate.usda` — open-top plastic crate with barcode label
- `pallet.usda` — Euro pallet (120x80cm) with top boards, bottom runners, 9 support blocks

### Design Decisions
- All supplies are dynamic rigid bodies with realistic mass
- Each has `custom:barcode_id`, `custom:item_category`, `custom:item_status` attributes (set empty, populated per-instance)
- Barcode label is a small white quad mesh child (visual placeholder)
- Mass scales with volume for cardboard boxes

---

## Part 6: Barcode System + Inventory Data Model
**Date:** 2026-03-14

### Built
- `scripts/gen_inventory.py` — generates initial inventory JSON files
- `inventory/inventory_db.json` — 14 initial items with barcodes, rooms, statuses
- `inventory/barcode_manifest.json` — quick-lookup barcode-to-item mapping

### Barcode Format
- `RCV-YYYY-NNNNN` (receiving), `STR-YYYY-NNNNN` (store room), `LAB-YYYY-NNNNN` (lab), etc.
- Auto-incrementing counter per prefix

### Later Update
- `gen_inventory.py` modified to skip if JSON files already exist (protects live data from regeneration)

---

## Part 7: Camera Assets + Placement
**Date:** 2026-03-14

### Built
3 camera assets in `assets/cameras/`:
- `wall_camera.usda` — cylindrical housing with mounting bracket + UsdGeomCamera (focal 24mm wide angle)
- `ceiling_camera.usda` — dome housing with ceiling mount + UsdGeomCamera (focal 18mm ultra-wide)
- `robot_camera.usda` — compact module for robot mounting + UsdGeomCamera (focal 28mm)

10 stationary cameras placed in building assembly:
- 2 in Receiving (wall-mounted)
- 2 in Store Room (ceiling)
- 2 in Lab (ceiling)
- 1 in Office (wall)
- 1 in Kitchen (wall)
- 2 in Hallway (ceiling)

Each camera has `custom:camera_id` and `custom:camera_type` attributes.

---

## Part 8: Mobile Robot (AMR)
**Date:** 2026-03-14

### Built
- `assets/robots/mobile_robot.usda` — autonomous mobile robot with:
  - Chassis (60x25x45cm) with accent stripe
  - Top payload platform
  - 4 wheels with RevoluteJoint + DriveAPI (front wheels powered)
  - Front LiDAR sensor (cylinder)
  - Mounted camera (reference to robot_camera.usda)
  - Rear bumper sensor
  - Custom attributes: `robot_id`, `robot_status`, `carrying_item`

### Issues & Resolutions

**Issue (initial):** Robot joints error "cannot create a joint between a body and itself" — RigidBodyAPI was on root prim, so chassis and wheels were the same physics body.
**Fix:** Moved RigidBodyAPI from root to chassis Xform. Applied separate RigidBodyAPI to each wheel prim. Wheels are now independent rigid bodies connected via RevoluteJoints.

**Issue (second iteration):** Joint warning "found a joint with disjointed body transforms" — wheel meshes had both translation and rotation in a single transform, making the joint local frame ambiguous.
**Fix:** Restructured wheels to use Xform (holds position) → Mesh child (holds rotation only). Joint references the Xform. Each wheel gets its own MassAPI (1kg). Added explicit `localRot0`/`localRot1` identity quaternions.

---

## Part 9: Physics Finalization
**Date:** 2026-03-14

### Issues & Resolutions

**Issue:** Building shell ceiling and hallway floor overlay were missing CollisionAPI. Items could pass through ceiling.
**Fix:** Added `apply_collision()` calls to ceiling mesh and hallway overlay mesh in `gen_building_shell.py`.

**Issue (Isaac Sim):** Hundreds of warnings: "triangle mesh collision cannot be part of a dynamic body, falling back to convexHull" — PhysX requires convexHull (or other approximation) for any mesh on a dynamic rigid body. Raw triangle mesh is only valid for static colliders.
**Fix:** Created `apply_dynamic_collision()` helper in common.py that applies both CollisionAPI and MeshCollisionAPI with `physics:approximation = "convexHull"`. Updated all generators:
- `gen_furniture.py` — lab_bench_wheeled and office_chair (dynamic) switched to `apply_dynamic_collision()`
- `gen_equipment.py` — microscope, centrifuge, pipette_rack, monitor, barcode_scanner switched
- `gen_supplies.py` — all supplies switched (all are dynamic)
- `gen_robot.py` — all meshes switched
- Kinematic furniture (shelves, desks, cabinets, etc.) left as `apply_collision()` (triangle mesh OK for static/kinematic)

### Key Learning
PhysX collision approximation rules:
- **Static colliders** (no RigidBodyAPI, or kinematic=True): triangle mesh is fine
- **Dynamic rigid bodies**: MUST use convexHull, convexDecomposition, box, sphere, or SDF approximation
- Set via `physics:approximation` attribute on the mesh prim with MeshCollisionAPI applied

---

## Part 10: Building Assembly
**Date:** 2026-03-14

### Built
- `building/building_assembled.usda` — top-level scene that references:
  - Building shell (walls, floor, ceiling)
  - 5 rooms with position offsets
  - 10 stationary cameras
  - 1 mobile robot in hallway
  - Overview camera (bird's eye)
  - Ambient dome light

---

## Part 11: Override/Session Layer System
**Date:** 2026-03-14

### Problem
When users move furniture in Isaac Sim and save, edits go into the `.usda` files. But `generate_all.py` overwrites those files, losing manual edits.

### Solution — USD Sublayer Composition
Created a layer stack:
```
building_final.usda              ← Open THIS in Isaac Sim
  ├── overrides.usda             ← Manual edits (NEVER overwritten)
  └── building_assembled.usda    ← Generated (recreated by generate_all.py)
```

### Built
- `scripts/gen_session_layer.py` — creates `building_final.usda` (thin sublayer wrapper) and `overrides.usda` (empty, for user edits)
- `overrides.usda` is protected: `generate_all.py --clean` skips it, `gen_session_layer.py` skips it if it exists
- `--reset` flag available to intentionally discard overrides
- `docs/OVERRIDE_WORKFLOW.md` — documentation

### Key Learning
- USD sublayer order: first listed = strongest (overrides win)
- When user saves in Isaac Sim, overrides are written to the strongest sublayer
- This pattern cleanly separates generated vs. manual content
- `generate_all.py --clean` must explicitly protect `overrides.usda`

---

## Part 12: DXF Floor Plan + PowerPoint Workflow
**Date:** 2026-03-14

### Built
- `scripts/gen_floor_plan_dxf.py` — generates `docs/floor_plan.dxf` with:
  - Exterior/interior walls with door openings
  - All furniture outlined and labeled
  - Camera locations (diamond symbols)
  - Robot position
  - Dimension lines
  - Room labels with dimensions in feet
  - North arrow and title block
  - Everything on named DXF layers (WALLS_EXTERIOR, FURNITURE, CAMERAS, etc.)

- `scripts/floor_plan_to_svg.py` — converts DXF to SVG for PowerPoint import
- `scripts/svg_to_floor_plan_dxf.py` — converts edited SVG back to DXF
- `docs/FLOOR_PLAN_EDITING_WORKFLOW.md` — step-by-step instructions
- `docs/FLOOR_PLAN_ARCHITECTURAL.md` — dimensions in feet with item sizes
- `docs/OBJECT_PLACEMENT_GUIDE.md` — keyboard shortcuts for Omniverse/Isaac Sim

### PowerPoint Round-Trip Workflow
```
DXF → SVG → PowerPoint (user edits) → SVG → DXF → FreeCAD
```
Color-coded layers preserve DXF layer mapping through the round-trip.

### Issues & Resolutions
**Issue:** `ezdxf.units.US_FOOT` doesn't exist in ezdxf 1.4.3.
**Fix:** Changed to `ezdxf.units.FT`.

### Key Learning
- FreeCAD's Draft workbench is non-intuitive for users accustomed to PowerPoint
- SVG is the best interchange format for PowerPoint (supports Convert to Shape → Ungroup for editing)
- Color-coding is the mechanism to preserve layer semantics through format conversions
- FreeCAD BIM workbench (dropdown in toolbar) provides architectural tools — the old Arch workbench was merged into BIM

---

## Omniverse Extension
**Date:** 2026-03-14

### Built
- `extension/exts/phys_ai_sim/` — Omniverse Kit extension with:
  - `extension.toml` — extension metadata
  - `phys_ai_sim/__init__.py` — entry point
  - `phys_ai_sim/extension.py` — main UI with 4 collapsible sections:
    - **Scene**: Load Facility, Validate Physics, Fix Collision Gaps, Refresh
    - **Inventory**: Receive items, Query/Search, Spawn on Stage, Scan Stage, Sync Positions to DB
    - **Cameras**: List all cameras with IDs and positions
    - **Robot**: Find robots, move to XYZ or quick-destination buttons
  - `phys_ai_sim/inventory_manager.py` — inventory CRUD via REST API + USD stage integration
  - `phys_ai_sim/scene_utils.py` — physics validation, camera/robot queries

### Issues & Resolutions

**Issue:** Extension not discovered by Omniverse Extension Manager — searching "Physical AI" returned nothing.
**Root cause:** `extension.toml` was in `config/` subdirectory (IsaacLab convention), but standard Omniverse Kit expects it at the extension folder root.
**Fix:** Copied `extension.toml` to `extension/exts/phys_ai_sim/extension.toml` (root level).

**Issue:** "Load Facility" showed wrong path error — pointed to `extension/exts/phys_ai_sim/building/` instead of `physical_ai_simulation/building/`.
**Root cause:** `get_project_dir()` walked up wrong number of directory levels.
**Fix:** Counted levels explicitly: `scene_utils.py` is 4 directories deep from project root. Changed to 5 successive `dirname()` calls with comments.

**Issue:** UI text overlap — "API: Connected" overlapped with "Not running" text, "Ready" overlapped with "Scene refreshed". Old text bled through when labels were updated.
**Root cause:** Two separate labels stacked at the same position, both updating independently.
**Fix:** Consolidated to a single status label.

**Issue:** Hydra render errors when loading scene: "Invalid USD RenderProduct Prim" / "HydraEngine::render failed".
**Resolution:** These are internal Isaac Sim rendering pipeline errors during scene load — not caused by our scene. They resolve after a moment and don't affect physics or scene correctness. Safe to ignore.

### Key Learning
- Omniverse Kit extension discovery requires `extension.toml` at the extension folder root (not in a subdirectory)
- The IsaacLab template uses `config/extension.toml` — this is an IsaacLab-specific convention, not standard Kit
- `omni.ui` labels don't clear old text when updated — avoid stacking multiple labels in the same space
- The extension search path in Omniverse points to the `exts/` directory (containing extension folders), not to the extension folder itself
- Always use `localhost` in browser URLs, never `0.0.0.0` (that's a server bind address)

---

## Inventory API (SQLite + FastAPI)
**Date:** 2026-03-14

### Built
- `api/models.py` — SQLAlchemy models: Item, History (audit trail), BarcodeCounter
- `api/routes.py` — FastAPI REST endpoints:
  - `GET /items` — list with filters (room, category, status, limit, offset)
  - `GET /items/{barcode}` — single item lookup
  - `POST /items` — receive new item (auto-assigns barcode)
  - `PUT /items/{barcode}` — update item (move room, change status)
  - `PUT /items/{barcode}/position` — update 3D position from simulation
  - `DELETE /items/{barcode}` — dispose item
  - `GET /items/{barcode}/history` — full audit trail
  - `GET /report` — summary statistics
  - `GET /health` — health check
- `api/server.py` — FastAPI app with CORS, SQLite setup, JSON migration, static file serving
- `api/run.bat` — server launcher
- `inventory/inventory.db` — SQLite database (migrated from JSON)
- Updated `inventory_manager.py` in extension to use REST API (with JSON fallback)

### Architecture
```
REST API (FastAPI, port 8420)
   /          |           \
Omniverse   Web App     CLI/curl
Extension   (browser)
   \          |          /
    -------   |   -------
           SQLite DB
```

### Migration
- `python api/server.py --migrate` imports existing `inventory_db.json` into SQLite
- Auto-migrates on first run if JSON exists but DB doesn't
- 14 items successfully migrated with barcode counters preserved

### Audit Trail
Every action is logged in the `history` table:
- received, moved, status_change, position_update, disposed
- Each entry has timestamp, from/to room, from/to status, position, details

### Issues & Resolutions

**Issue:** Relative imports failed when running `server.py` directly — `from .models import ...` threw ImportError.
**Fix:** Added try/except fallback: `from .models` with fallback to `from models`.

**Issue:** Port 8420 already in use from background process after testing.
**Fix:** Used `netstat -ano | findstr :8420` to find PID, then `taskkill /PID <pid> /F`.

**Issue:** `0.0.0.0:8420` not accessible in browser — users tried opening the uvicorn bind address.
**Fix:** Changed startup messages to show `localhost` URLs. Added note that `0.0.0.0` is a server bind directive, not a browser URL.

**Issue:** DeprecationWarning for `@app.on_event("startup")` in FastAPI.
**Status:** Known deprecation, will migrate to lifespan handlers in future. Functional, warning is cosmetic.

### Key Learning
- SQLite with WAL mode handles concurrent reads well (API + extension + web app)
- FastAPI auto-generates Swagger UI at `/docs` — useful for testing without a frontend
- CORS must be enabled for cross-origin requests (Omniverse extension runs in a different context)
- `urllib.request` works in Omniverse's Python environment (no need for `requests` library)
- JSON fallback in the extension provides graceful degradation when API is down

---

## Web Dashboard
**Date:** 2026-03-14

### Built
- `webapp/index.html` — single-page inventory dashboard:
  - Summary cards (total items, per-room counts)
  - Filterable, sortable item table with color-coded room tags and status badges
  - Search by name or barcode
  - "Receive Item" modal form
  - "Move" button per item with room/status/location fields
  - Click barcode to view full audit history
  - Auto-refreshes every 30 seconds
  - Served by FastAPI at `http://localhost:8420/`

### Design Decisions
- Single HTML file with inline CSS/JS — no build tools, no dependencies
- Dark theme matching Omniverse aesthetic
- Calls same REST API that the Omniverse extension uses
- Color scheme: rooms have distinct colors, statuses use semantic colors (yellow=received, green=stored, blue=in use, gray=disposed)

---

## Barcode Schema Redesign + Location System
**Date:** 2026-03-14

### Problem
Original barcode format (`RCV-2026-00001`, `LAB-2026-00003`) embedded the room where an item was received. When items move between rooms, the barcode falsely implies a location — confusing for operations and unusable for real inventory management.

### Solution — Separate Item and Location Barcodes

**Item barcodes** (location-independent):
```
ITM-YYYY-NNNNN    (e.g., ITM-2026-00019)
```

**Location barcodes** (fixed labels on physical spots):
```
LOC-<ROOM>-<ZONE><SPOT>    (e.g., LOC-STR-R1S2, LOC-LAB-B3-TOP)
```

Items are **associated** with locations in the database. When you scan an item at a location, the system links them and auto-resolves the room from the location.

### Built
- Updated `models.py`: `Location` table, `location_barcode` column on `Item`, `from_location`/`to_location` on `History`
- Updated `routes.py`: Location CRUD endpoints (`/locations`, `/locations/{barcode}`), ITM barcode generation, auto-room-resolution from location
- `api/seed_locations.py`: Seeds 30 physical locations across all rooms
- 30 locations: 5 receiving, 7 store room, 7 lab, 4 office, 4 kitchen, 3 hallway

### Issues & Resolutions

**Issue:** After adding `location_barcode` column to the SQLAlchemy model, the existing SQLite database threw `OperationalError: no such column: items.location_barcode`. The API returned 500 errors and the extension couldn't start.

**Root cause:** SQLAlchemy's `Base.metadata.create_all()` only creates **new tables** — it does NOT alter existing tables to add new columns. The `items` table was created before `location_barcode` existed, so the column was missing from the actual database schema even though the model defined it.

**Fix:** Ran manual `ALTER TABLE` migration:
```python
import sqlite3
db = sqlite3.connect('inventory/inventory.db')
db.execute('ALTER TABLE items ADD COLUMN location_barcode TEXT DEFAULT ""')
db.execute('ALTER TABLE history ADD COLUMN from_location TEXT DEFAULT ""')
db.execute('ALTER TABLE history ADD COLUMN to_location TEXT DEFAULT ""')
db.commit()
```

**Key Learning:**
- SQLAlchemy `create_all()` is NOT a migration tool — it only creates missing tables, never alters existing ones
- For production, use Alembic for database migrations
- For development with SQLite, `ALTER TABLE ADD COLUMN` is the quick fix
- Always verify table schema after model changes: `PRAGMA table_info(tablename)`
- This is a common trap when iterating on database schemas during development

---

## Stage-Database Integration (Tagging Prims)
**Date:** 2026-03-14

### Problem
Barcode and inventory data lives in the database but wasn't visible on USD prims in Isaac Sim. Users couldn't click an object in the viewport and see its barcode, name, or status.

### Solution
- **Auto-spawn on receive**: When items are received via the extension, they're automatically spawned on the stage with `custom:barcode_id` and other attributes set
- **Tag Selected Prim**: New button lets you select any prim in Isaac Sim, enter a barcode in the Barcode field, and click "Tag Selected Prim" — writes `custom:barcode_id`, `custom:item_name`, `custom:item_category`, `custom:item_status`, `custom:asset_type` onto the prim
- These custom attributes are visible in Isaac Sim's **Property** panel under "Custom" when you select the prim

### How to Find Barcode Info in Isaac Sim
1. **Select a prim** in viewport or Stage panel
2. Look at **Property** panel (right side) → scroll to **Custom** section
3. You'll see `custom:barcode_id`, `custom:item_name`, etc.
4. Or use the extension's **"Scan Stage"** button to list all barcoded items
5. Use Isaac Sim's **Stage** panel search (magnifying glass) to search for specific text in prim names

### Key Learning
- `custom:` prefix attributes are the standard USD way to add application-specific metadata
- Isaac Sim displays them in the Property panel under "Custom"
- The Stage panel search in Isaac Sim searches prim names/paths, not attribute values — so barcode search must go through our extension or API

---

## Architecture Summary

### File Organization
```
physical_ai_simulation/
  assets/furniture/     8 .usda files (shelves, benches, desks, chairs, counter, cabinet)
  assets/equipment/     6 .usda files (microscope, fume hood, centrifuge, etc.)
  assets/supplies/      7 .usda files (boxes, bottles, containers, crate, pallet)
  assets/cameras/       3 .usda files (wall, ceiling, robot camera)
  assets/robots/        1 .usda file (mobile robot with joints)
  rooms/                5 .usda files (one per room, referencing assets)
  building/             building_shell, building_assembled, building_final, overrides
  scripts/              12 Python generators + common.py
  api/                  FastAPI server, SQLAlchemy models, routes
  webapp/               HTML dashboard
  inventory/            SQLite database + legacy JSON
  extension/exts/       Omniverse Kit extension
  docs/                 README, floor plans, workflow guides, this build log
```

### Key Technical Patterns
1. **USD Composition**: Assets → Rooms (via references) → Building (via references) → Final (via sublayers with overrides)
2. **Physics**: Static colliders use triangle mesh, dynamic bodies use convexHull approximation
3. **Override preservation**: Sublayer system separates generated content from manual edits
4. **API-first inventory**: SQLite + FastAPI serves extension, web app, and future integrations
5. **Audit trail**: Every inventory action logged with timestamp for item tracking forensics

### Dependency Chain
```
common.py → gen_building_shell.py → gen_furniture/equipment/supplies/cameras/robot.py
         → gen_rooms.py (needs furniture) → gen_building.py (needs rooms + shell)
         → gen_session_layer.py (needs building_assembled) → gen_floor_plan_dxf.py
```

### Software Dependencies
- **Python packages**: ezdxf, svgwrite, svgpathtools, fastapi, uvicorn, sqlalchemy
- **USD**: OpenUSD 0.25.8 (bundled distribution, Python 3.12)
- **External tools**: FreeCAD (DXF viewing), PowerPoint (floor plan editing), Omniverse/Isaac Sim (simulation)
