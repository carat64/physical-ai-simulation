# Physical AI Simulation — Omniverse Extension

## Overview

This extension adds a UI panel to Omniverse (Composer, Isaac Sim, or Kit-based apps) for managing the Physical AI Simulation facility. It provides:

- **Scene Management** — Load the facility, validate physics setup, fix collision gaps
- **Inventory Tracking** — Receive new items, assign barcodes, query inventory, spawn items on the USD stage
- **Camera System** — List and locate all surveillance cameras
- **Robot Control** — Find the mobile robot, move it to predefined or custom locations

## Installation

### Method 1: Extension Manager (Recommended)

1. Open Omniverse Composer or Isaac Sim
2. Go to **Window > Extensions**
3. Click the **gear icon** (Settings)
4. Click **+** to add a search path
5. Enter: `C:\Users\three\Documents\usd_root\physical_ai_simulation\extension\exts`
6. Search for "Physical AI Simulation" in the Extensions window
7. Click **Enable**

### Method 2: Command Line

```bat
# For Omniverse Kit:
kit.exe --ext-folder "C:\Users\three\Documents\usd_root\physical_ai_simulation\extension\exts" --enable phys_ai_sim

# For Isaac Sim:
isaacsim.bat --ext-folder "C:\Users\three\Documents\usd_root\physical_ai_simulation\extension\exts" --enable phys_ai_sim
```

## Usage

1. After enabling, the **"Physical AI Simulation"** window appears
2. Click **"Load Facility"** to open the building scene
3. Click **"Validate Physics"** to check collision and material coverage
4. Click **"Fix Collision Gaps"** to auto-apply CollisionAPI to missing meshes
5. Use the **Inventory** section to receive items and spawn them on the stage
6. Use **Robot** quick-destination buttons to move the robot between rooms

## File Structure

```
phys_ai_sim/
  __init__.py           # Module entry point
  extension.py          # Main UI extension (omni.ext.IExt)
  inventory_manager.py  # Inventory CRUD + USD stage integration
  scene_utils.py        # Physics validation, camera/robot queries
config/
  extension.toml        # Extension metadata
```
