# Physical AI Simulation

OpenUSD-based facility simulation for operations management, inventory tracking, and robotic automation. Designed for NVIDIA Omniverse.

## Quick Start

```bat
run.bat           REM Generate all USD files
run.bat 1         REM Generate only Part 1 (building shell)
```

Or manually:
```bat
cd <usd_root>
scripts\set_usd_env.bat
cd physical_ai_simulation
python scripts/generate_all.py
```

## Viewing

```bat
..\scripts\usdview.bat building\building_assembled.usda
```

## Structure

- `assets/` — Reusable USD assets (furniture, equipment, supplies, robots, cameras)
- `rooms/` — Room layouts referencing assets with positions
- `building/` — Building shell + assembled scene
- `scripts/` — Python generators
- `inventory/` — Item tracking data (JSON)
- `docs/` — Documentation

## Facility Layout

5 rooms connected by a central hallway:
- **Receiving** — Loading dock, incoming item processing
- **Store Room** — Shelved storage with aisles for robot access
- **Lab** — Reconfigurable wheeled benches with scientific equipment
- **Office** — Workstations
- **Kitchen** — Break area

See `docs/FLOOR_PLAN.md` for detailed dimensions.

## Implementation Parts

1. Building shell (walls, floor, ceiling, hallway)
2. Furniture assets (shelves, racks, benches, desks)
3. Room layouts (furniture placed in rooms)
4. Scientific equipment (microscope, fume hood, etc.)
5. Supply items (boxes, bottles, containers)
6. Barcode/inventory data model
7. Camera system (stationary surveillance)
8. Mobile robot (AMR with cameras)
9. Physics finalization
10. Building assembly
11. Inventory management system
12. Master generator + documentation
