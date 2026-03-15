# Floor Plan Editing Workflow

Edit the floor plan in PowerPoint (familiar tools), then bring changes back to DXF/FreeCAD.

## The Round-Trip

```
gen_floor_plan_dxf.py     (Python generates DXF from building data)
        |
        v
   floor_plan.dxf         (architectural drawing, opens in FreeCAD)
        |
floor_plan_to_svg.py      (converts DXF to SVG)
        |
        v
   floor_plan.svg          (vector graphics, opens in PowerPoint)
        |
        v
   [YOU EDIT IN POWERPOINT]
        |
        v
   floor_plan_edited.svg   (save from PowerPoint as SVG)
        |
svg_to_floor_plan_dxf.py  (converts SVG back to DXF)
        |
        v
   floor_plan_edited.dxf   (updated drawing, opens in FreeCAD)
```

## Step-by-Step Instructions

### 1. Generate the SVG (if not already done)

```bat
cd physical_ai_simulation
python scripts/floor_plan_to_svg.py
```

This creates `docs/floor_plan.svg`.

### 2. Open in PowerPoint

1. Open PowerPoint (new blank presentation)
2. **Insert > Pictures > This Device** > navigate to `docs/floor_plan.svg`
3. The floor plan appears as a single image

### 3. Make It Editable

1. **Right-click** the inserted SVG image
2. Select **"Convert to Shape"** (if prompted, click Yes)
3. The SVG is now a grouped shape
4. **Right-click > Group > Ungroup** (or **Ctrl+Shift+G**)
5. Click Yes if prompted about ungrouping
6. You may need to ungroup **twice** (PowerPoint sometimes nests groups)
7. Now every wall, door, furniture item, label is an individual shape

### 4. Edit Using Familiar PowerPoint Tools

| Action | How |
|--------|-----|
| **Move an item** | Click and drag, or arrow keys for fine control |
| **Align items** | Select multiple > Format > Align (Left, Center, Top, etc.) |
| **Distribute evenly** | Select multiple > Format > Distribute Horizontally/Vertically |
| **Resize** | Drag corner handles (hold Shift for proportional) |
| **Duplicate** | Ctrl+D or Ctrl+drag |
| **Add new room/wall** | Insert > Shapes > Rectangle, color it to match layer |
| **Add label** | Insert > Text Box, type label |
| **Delete** | Select > Delete key |
| **Precise position** | Right-click > Size and Position (or Format pane) |
| **Snap to grid** | View > check "Snap to Grid" |

### Color Guide (Preserving Layers)

When adding new shapes, use these colors so they map to the correct DXF layer:

| Element | Fill/Stroke Color | Hex Code |
|---------|------------------|----------|
| Exterior walls | Dark gray | #333333 |
| Interior walls | Medium gray | #666666 |
| Doors | Green | #22AA22 |
| Furniture | Blue | #3366CC |
| Equipment | Magenta | #CC33CC |
| Cameras | Cyan | #00AAAA |
| Room labels | Dark | #222222 |
| Dimensions | Red | #CC3333 |

### 5. Export from PowerPoint

1. **Select all** floor plan shapes (Ctrl+A, or draw a selection box)
2. **Group** them: Right-click > Group > Group (or Ctrl+G)
3. **Right-click** the group > **Save as Picture**
4. In the file type dropdown, choose **SVG (*.svg)**
5. Save as `docs/floor_plan_edited.svg`

### 6. Convert Back to DXF

```bat
python scripts/svg_to_floor_plan_dxf.py
```

Or specify custom paths:
```bat
python scripts/svg_to_floor_plan_dxf.py --input docs/floor_plan_edited.svg --output docs/floor_plan_v2.dxf
```

### 7. Open in FreeCAD

Open the new DXF in FreeCAD to verify the changes look correct.

## Tips

- **Don't delete the legend** in the bottom-right — it documents the color mapping
- **Keep walls as rectangles** (not freeform shapes) for clean DXF conversion
- **Use PowerPoint's ruler and guides** (View > Ruler, View > Guides) for alignment
- **Save the PowerPoint file too** (.pptx) so you can re-edit later without starting over
- **Multiple iterations**: you can repeat this cycle as many times as needed
- If you add a new room, add a text label inside it with the room name

## Files

| File | Location | Purpose |
|------|----------|---------|
| `floor_plan.dxf` | `docs/` | Master DXF (generated from Python) |
| `floor_plan.svg` | `docs/` | SVG for PowerPoint import |
| `floor_plan_edited.svg` | `docs/` | Your edited version from PowerPoint |
| `floor_plan_edited.dxf` | `docs/` | Converted back to DXF |
| `gen_floor_plan_dxf.py` | `scripts/` | Python → DXF generator |
| `floor_plan_to_svg.py` | `scripts/` | DXF → SVG converter |
| `svg_to_floor_plan_dxf.py` | `scripts/` | SVG → DXF converter |
