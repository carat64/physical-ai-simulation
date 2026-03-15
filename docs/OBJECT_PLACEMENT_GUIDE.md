# Object Placement & Alignment Guide

Quick reference for positioning objects in USD scenes across different tools.

## usdview

usdview is a **viewer only** — no interactive object movement or snapping. Use it for inspection, navigation, and toggling visibility.

## Omniverse (Create / USD Composer)

### Transform Shortcuts
| Key | Action |
|-----|--------|
| **W** | Translate (move) mode |
| **E** | Rotate mode |
| **R** | Scale mode |
| **Ctrl+D** | Duplicate selected prim |
| **Delete** | Delete selected prim |
| **F** | Focus/frame selected object |

### Snapping
| Action | How |
|--------|-----|
| **Snap to surface** | Hold **Shift** while dragging |
| **Grid snap toggle** | Click magnet icon in toolbar |
| **Incremental snap** | Hold **Ctrl** while dragging |
| **Configure snap size** | Edit > Preferences > Transform |

### Alignment (PowerPoint-style)
- **Edit > Arrange** — align and distribute objects:
  - Align tops, bottoms, left, right, centers
  - Distribute evenly (horizontal/vertical)

### Precise Positioning
- Select an object, then type exact X/Y/Z values in the **Property** panel
- To reset an object to floor level: set **Y = 0** in the transform

### If an Object Falls Through the Floor
1. Select the object in the Stage panel
2. In the Property panel, set the Y translation to `0` (or the appropriate surface height)
3. Alternatively: Undo with **Ctrl+Z**

## Isaac Sim / Isaac Lab

All Omniverse shortcuts above apply, plus:

### Physics-Aware Placement
1. Position objects roughly above their target surface
2. Press **Play** to start physics simulation
3. Objects will fall and settle naturally (gravity + collision)
4. Press **Stop** when objects are settled
5. Save the scene — positions are now physically accurate

This is the easiest way to get objects "flush" with surfaces.

## Programmatic Placement (This Project)

For bulk changes, edit positions in Python generators and regenerate:

1. Edit translate values in `scripts/gen_rooms.py` (or other gen scripts)
2. Run `python scripts/generate_all.py` to regenerate all USD files
3. Reload in viewer/Omniverse

### Key files for room layouts
| File | Controls |
|------|----------|
| `scripts/gen_rooms.py` | Furniture and item placement in each room |
| `scripts/gen_building_shell.py` | Wall, floor, door positions |
| `scripts/gen_building.py` | Room positions within building, camera placement |

### Coordinate System
- **X** = East, **Y** = Up, **Z** = North
- All values in **centimeters** (metersPerUnit = 0.01)
- Origin (0,0,0) = southwest corner of building at floor level
- Floor is at Y = 0
- Ceiling is at Y = 300 (3 meters)

### Common Surface Heights (for placing items)
| Surface | Y height (cm) |
|---------|---------------|
| Floor | 0 |
| Pallet top | 14 |
| Loading dock platform | 60 |
| Office desk top | 75 |
| Kitchen table top | 75 |
| Lab bench top | 90 |
| Kitchen counter top | 90 |
| Shelf unit shelf 1 | 0 |
| Shelf unit shelf 2 | ~50 |
| Shelf unit shelf 3 | ~100 |
| Shelf unit shelf 4 | ~150 |
| Shelf unit shelf 5 | ~200 |
