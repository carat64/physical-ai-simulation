# Override Workflow — Preserving Manual Edits

## The Problem
When you move furniture or adjust the scene in Isaac Sim and save, those changes live in the `.usda` file. But when you re-run `generate_all.py`, it overwrites those files, losing your manual edits.

## The Solution: USD Composition Layers

USD's sublayer system lets us separate **generated content** from **manual edits**:

```
building_final.usda              ← OPEN THIS in Isaac Sim
  ├── overrides.usda             ← YOUR manual edits (never overwritten)
  └── building_assembled.usda    ← GENERATED scene (recreated by generate_all.py)
        ├── building_shell.usda
        ├── rooms/*.usda → assets/*.usda
        └── cameras, robot, etc.
```

When you save in Isaac Sim, your edits (moved furniture, adjusted properties) are written to `overrides.usda`. The generated `building_assembled.usda` sits underneath. USD merges them automatically — your overrides always win.

## How It Works

| File | Created By | Overwritten By generate_all.py? | Purpose |
|------|-----------|--------------------------------|---------|
| `building_final.usda` | `gen_session_layer.py` | Yes (thin wrapper, no data) | Entry point — open this |
| `overrides.usda` | `gen_session_layer.py` | **NEVER** | Your manual edits |
| `building_assembled.usda` | `gen_building.py` | Yes | Generated scene |
| `rooms/*.usda` | `gen_rooms.py` | Yes | Room layouts |
| `assets/**/*.usda` | `gen_*.py` | Yes | Individual assets |

## Daily Workflow

### Making Manual Edits
1. Open `building/building_final.usda` in Isaac Sim (or use the extension's "Load Facility" button)
2. Move furniture, adjust positions, change properties
3. Press **Ctrl+S** to save
4. Your edits go into `overrides.usda` automatically

### Regenerating the Base Scene
1. Run `python scripts/generate_all.py` (with or without `--clean`)
2. `overrides.usda` is **protected** — never deleted or overwritten
3. `building_assembled.usda` is regenerated with any code changes
4. `building_final.usda` is recreated (just the sublayer wrapper)
5. Reload in Isaac Sim — your manual edits are still there

### Adding New Assets or Rooms (Code Changes)
1. Edit the Python generator scripts as needed
2. Run `python scripts/generate_all.py`
3. New assets/rooms appear in the scene
4. Your existing overrides for moved furniture persist
5. If a prim path changed in the generators, the override for the old path becomes orphaned (harmless — it just has no effect)

## Important Rules

### DO
- Always open `building_final.usda` (not `building_assembled.usda`)
- Save with Ctrl+S in Isaac Sim — edits go to overrides automatically
- Run `generate_all.py` freely — your edits are safe

### DON'T
- Don't manually edit `building_assembled.usda` — it gets overwritten
- Don't delete `overrides.usda` unless you want to reset all manual edits
- Don't rename prim paths in the generators after you've made manual overrides for those prims (the overrides reference prims by path)

## Resetting Manual Edits

If you want to start fresh and discard all manual edits:

```bat
python scripts/gen_session_layer.py --reset
```

This recreates an empty `overrides.usda`. Your generated scene is unchanged.

## How USD Layer Strength Works

USD sublayers have an order. In `building_final.usda`:
```
subLayerPaths = ["./overrides.usda", "./building_assembled.usda"]
```

The **first** sublayer is **strongest**. So if you moved `/World/Rooms/Lab/Bench_1` to position `(300, 0, 300)` in Isaac Sim, that override in `overrides.usda` wins over the original position `(250, 0, 250)` in `building_assembled.usda`.

If you delete a prim in Isaac Sim, it creates a "deactivate" override. If you add a prim, it's authored directly in overrides.

## Verifying the Layer Stack

In Isaac Sim, you can inspect the layer stack:
1. Go to **Window > Layers** (or **Edit > USD Layers**)
2. You'll see `overrides.usda` listed above `building_assembled.usda`
3. You can toggle layers on/off to see what's generated vs. manually edited

## File Locations

```
physical_ai_simulation/
  building/
    building_final.usda        ← OPEN THIS
    overrides.usda             ← YOUR EDITS (protected)
    building_assembled.usda    ← generated
    building_shell.usda        ← generated
```
