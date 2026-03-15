PowerPoint Round-Trip Workflow

  Files created:
  - docs/floor_plan.svg — ready to import into PowerPoint right now
  - scripts/floor_plan_to_svg.py — DXF → SVG converter
  - scripts/svg_to_floor_plan_dxf.py — SVG → DXF converter (for your edits)
  - docs/FLOOR_PLAN_EDITING_WORKFLOW.md — step-by-step guide (printable)

  Quick start:
  1. Open PowerPoint, Insert > Pictures > select docs/floor_plan.svg
  2. Right-click > Convert to Shape
  3. Ctrl+Shift+G to ungroup (twice if needed)
  4. Edit with all your familiar tools (move, align, duplicate, snap)
  5. When done: select all > Group > right-click > Save as Picture > SVG
  6. Save as docs/floor_plan_edited.svg
  7. Run python scripts/svg_to_floor_plan_dxf.py to get back to DXF

  Color guide: walls are gray (#333/#666), doors green (#22AA22), furniture blue (#3366CC), cameras cyan (#00AAAA). New shapes you add in those 
  colors will map to the correct DXF layers automatically.