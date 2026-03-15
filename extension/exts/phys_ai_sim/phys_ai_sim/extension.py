"""
Physical AI Simulation — Omniverse Kit Extension

Provides a dockable UI panel with tabs for:
- Scene: Load facility, validate physics, fix collisions
- Inventory: Receive/move/query items, spawn on stage
- Cameras: List and switch between camera views
- Robot: View robot status, set position
"""

import os
import carb
import omni.ext
import omni.ui as ui
import omni.usd

from .inventory_manager import InventoryManager
from .scene_utils import (
    get_project_dir, get_building_path,
    fix_collision_gaps, validate_physics,
    list_cameras, list_robots
)
from pxr import UsdGeom, Gf

BTN_STYLE = {"margin": 4}
WINDOW_WIDTH = 420
WINDOW_HEIGHT = 650


class PhysAISimExtension(omni.ext.IExt):

    def on_startup(self, ext_id):
        carb.log_info(f"[PhysAISim] Extension starting: {ext_id}")
        self._project_dir = get_project_dir()
        self._inv_mgr = InventoryManager(self._project_dir)
        self._inv_mgr.load()
        self._window = None
        self._build_ui()

    def on_shutdown(self):
        carb.log_info("[PhysAISim] Extension shutting down")
        if self._window:
            self._window.destroy()
            self._window = None

    # ------------------------------------------------------------------
    # UI Construction
    # ------------------------------------------------------------------

    def _build_ui(self):
        self._window = ui.Window("Physical AI Simulation", width=WINDOW_WIDTH,
                                  height=WINDOW_HEIGHT)
        with self._window.frame:
            with ui.ScrollingFrame():
                with ui.VStack(spacing=6, style={"margin": 6}):
                    ui.Label("Physical AI Simulation",
                             style={"font_size": 18, "color": 0xFFFFFFFF},
                             height=25, alignment=ui.Alignment.CENTER)

                    # Status — using StringField (read-only) to avoid repaint issues
                    api_ok = self._inv_mgr.is_api_running()
                    status = "API: Connected" if api_ok else "API: Not running (start api/run.bat)"
                    self._status_field = ui.StringField(height=20, read_only=True)
                    self._status_field.model.set_value(status)

                    self._build_scene_section()
                    self._build_inventory_section()
                    self._build_cameras_section()
                    self._build_robot_section()

    def _set_status(self, text):
        self._status_field.model.set_value(text)
        carb.log_info(f"[PhysAISim] {text}")

    # ------------------------------------------------------------------
    # Scene Section
    # ------------------------------------------------------------------

    def _build_scene_section(self):
        with ui.CollapsableFrame("Scene", height=0):
            with ui.VStack(spacing=4):
                with ui.HStack(spacing=4):
                    ui.Button("Load Facility", clicked_fn=self._on_load_scene,
                              style=BTN_STYLE, height=28)
                    ui.Button("Validate Physics", clicked_fn=self._on_validate,
                              style=BTN_STYLE, height=28)
                with ui.HStack(spacing=4):
                    ui.Button("Fix Collision Gaps", clicked_fn=self._on_fix_collisions,
                              style=BTN_STYLE, height=28)
                    ui.Button("Refresh", clicked_fn=self._on_refresh,
                              style=BTN_STYLE, height=28)
                self._scene_info = ui.StringField(height=20, read_only=True)
                self._scene_info.model.set_value("No scene loaded")

    def _on_load_scene(self):
        building_path = get_building_path()
        if not os.path.exists(building_path):
            self._set_status(f"File not found: {os.path.basename(building_path)}")
            return
        context = omni.usd.get_context()
        context.open_stage(building_path.replace("\\", "/"))
        self._set_status("Facility loaded")
        self._on_refresh()

    def _on_validate(self):
        stage = self._get_stage()
        if not stage:
            return
        r = validate_physics(stage)
        info = (f"Meshes:{r['meshes']} Collision:{r['with_collision']} "
                f"RigidBody:{r['with_rigid_body']} Materials:{r['with_material']}")
        if r["issues"]:
            info += f" | Issues: {len(r['issues'])}"
        self._scene_info.model.set_value(info)
        if r["issues"]:
            self._set_status(f"Issues: {'; '.join(r['issues'][:2])}")
        else:
            self._set_status("Physics validation passed")

    def _on_fix_collisions(self):
        stage = self._get_stage()
        if not stage:
            return
        fixed = fix_collision_gaps(stage)
        self._set_status(f"Fixed {fixed} collision gaps")

    def _on_refresh(self):
        stage = self._get_stage()
        if not stage:
            self._scene_info.model.set_value("No scene loaded")
            return
        count = sum(1 for _ in stage.Traverse())
        self._scene_info.model.set_value(f"Stage loaded: {count} prims")
        self._set_status("Refreshed")

    # ------------------------------------------------------------------
    # Inventory Section
    # ------------------------------------------------------------------

    def _build_inventory_section(self):
        with ui.CollapsableFrame("Inventory", height=0):
            with ui.VStack(spacing=4):
                ui.Label("Inventory Management",
                         style={"font_size": 14, "color": 0xFFDDDDDD})
                self._inv_summary = ui.StringField(height=18, read_only=True)
                self._refresh_inventory_summary()

                ui.Separator(height=4)
                ui.Label("Receive New Item", style={"font_size": 13})

                with ui.HStack(spacing=4):
                    ui.Label("Name:", width=70)
                    self._recv_name = ui.StringField(height=22)
                    self._recv_name.model.set_value("")

                with ui.HStack(spacing=4):
                    ui.Label("Category:", width=70)
                    self._recv_category = ui.ComboBox(0, "consumable", "reagent",
                                                       "sample", "glassware",
                                                       "equipment", "kitchen",
                                                       height=22)

                with ui.HStack(spacing=4):
                    ui.Label("Asset:", width=70)
                    self._recv_asset = ui.ComboBox(0, "cardboard_box_small",
                                                    "cardboard_box_medium",
                                                    "cardboard_box_large",
                                                    "reagent_bottle",
                                                    "sample_container",
                                                    "supply_crate",
                                                    height=22)

                with ui.HStack(spacing=4):
                    ui.Label("Weight (kg):", width=70)
                    self._recv_weight = ui.FloatField(height=22)
                    self._recv_weight.model.set_value(1.0)

                with ui.HStack(spacing=4):
                    ui.Label("Room:", width=70)
                    self._recv_room = ui.ComboBox(0, "receiving", "store_room",
                                                   "lab", "office", "kitchen",
                                                   height=22)

                ui.Button("Receive Item", clicked_fn=self._on_receive_item,
                           style=BTN_STYLE, height=28)

                ui.Separator(height=4)
                ui.Label("Query / Search", style={"font_size": 13})

                with ui.HStack(spacing=4):
                    ui.Label("Room:", width=70)
                    self._query_room = ui.ComboBox(0, "(all)", "receiving",
                                                    "store_room", "lab",
                                                    "office", "kitchen",
                                                    height=22)

                ui.Button("Search", clicked_fn=self._on_query,
                           style=BTN_STYLE, height=28)
                self._query_results = ui.StringField(height=18, read_only=True,
                                                      multiline=True)

                ui.Separator(height=4)
                ui.Label("Stage Integration", style={"font_size": 13})

                with ui.HStack(spacing=4):
                    ui.Label("Barcode:", width=70)
                    self._spawn_barcode = ui.StringField(height=22)
                    self._spawn_barcode.model.set_value("")

                with ui.HStack(spacing=4):
                    ui.Button("Spawn on Stage", clicked_fn=self._on_spawn_item,
                              style=BTN_STYLE, height=28)
                    ui.Button("Scan Stage", clicked_fn=self._on_scan_stage,
                              style=BTN_STYLE, height=28)

                with ui.HStack(spacing=4):
                    ui.Button("Sync Positions to DB",
                               clicked_fn=self._on_sync_positions,
                               style=BTN_STYLE, height=28)
                    ui.Button("Tag Selected Prim",
                               clicked_fn=self._on_tag_selected,
                               style=BTN_STYLE, height=28)

    def _refresh_inventory_summary(self):
        summary = self._inv_mgr.get_summary()
        rooms = ", ".join(f"{r}:{c}" for r, c in sorted(summary["by_room"].items()))
        self._inv_summary.model.set_value(
            f"Total: {summary['total']} | {rooms}")

    def _on_receive_item(self):
        name = self._recv_name.model.get_value_as_string().strip()
        if not name:
            self._set_status("Enter a name for the item")
            return

        categories = ["consumable", "reagent", "sample", "glassware", "equipment", "kitchen"]
        cat_idx = self._recv_category.model.get_item_value_model().get_value_as_int()
        category = categories[cat_idx] if cat_idx < len(categories) else "consumable"

        assets = ["cardboard_box_small", "cardboard_box_medium", "cardboard_box_large",
                  "reagent_bottle", "sample_container", "supply_crate"]
        asset_idx = self._recv_asset.model.get_item_value_model().get_value_as_int()
        asset_type = assets[asset_idx] if asset_idx < len(assets) else "cardboard_box_small"

        weight = self._recv_weight.model.get_value_as_float()

        rooms = ["receiving", "store_room", "lab", "office", "kitchen"]
        room_idx = self._recv_room.model.get_item_value_model().get_value_as_int()
        room = rooms[room_idx] if room_idx < len(rooms) else "receiving"

        try:
            barcode = self._inv_mgr.receive_item(name, category, asset_type, weight, room=room)
            # Auto-spawn on stage if a stage is open
            stage = self._get_stage()
            if stage:
                # Default spawn position in the receiving area
                spawn_positions = {
                    "receiving": (200, 75, 1200),
                    "store_room": (800, 50, 1200),
                    "lab": (400, 90, 400),
                    "office": (1200, 75, 400),
                    "kitchen": (1700, 90, 300),
                }
                pos = spawn_positions.get(room, (200, 75, 1200))
                self._inv_mgr.spawn_item_on_stage(stage, barcode, position=pos)
            self._set_status(f"Received + spawned: {barcode} - {name}")
            self._spawn_barcode.model.set_value(barcode)  # show barcode for reference
            self._recv_name.model.set_value("")
            self._refresh_inventory_summary()
        except Exception as e:
            self._set_status(f"Error: {e}")

    def _on_query(self):
        rooms = [None, "receiving", "store_room", "lab", "office", "kitchen"]
        room_idx = self._query_room.model.get_item_value_model().get_value_as_int()
        room = rooms[room_idx] if room_idx < len(rooms) else None

        results = self._inv_mgr.query(room=room)
        if not results:
            self._query_results.model.set_value("No items found")
            return

        lines = []
        for item in results[:10]:
            lines.append(f"{item['barcode_id']}  {item['name'][:25]}  [{item['current_room']}]")
        if len(results) > 10:
            lines.append(f"... +{len(results) - 10} more")
        self._query_results.model.set_value("\n".join(lines))
        self._set_status(f"Found {len(results)} items")

    def _on_spawn_item(self):
        stage = self._get_stage()
        if not stage:
            return
        barcode = self._spawn_barcode.model.get_value_as_string().strip()
        if not barcode:
            self._set_status("Enter a barcode to spawn")
            return
        item = self._inv_mgr.find_item(barcode)
        if not item:
            self._set_status(f"Not found: {barcode}")
            return

        # Use item's stored position if available, otherwise default by room
        pos = item.get("position", {})
        if pos.get("x", 0) != 0 or pos.get("y", 0) != 0 or pos.get("z", 0) != 0:
            position = (pos["x"], pos["y"], pos["z"])
        else:
            # Default spawn positions per room (building coords in cm)
            defaults = {
                "receiving": (300, 75, 1400),
                "store_room": (800, 50, 1200),
                "lab": (400, 90, 400),
                "office": (1200, 75, 400),
                "kitchen": (1700, 90, 300),
            }
            position = defaults.get(item.get("current_room", ""), (300, 75, 1400))

        prim = self._inv_mgr.spawn_item_on_stage(stage, barcode, position=position)
        if prim:
            self._set_status(f"Spawned {barcode} at {prim.GetPath()}")
            # Select the new prim so user can see it
            context = omni.usd.get_context()
            context.get_selection().set_selected_prim_paths([str(prim.GetPath())], True)
        else:
            self._set_status(f"Failed to spawn {barcode} - check asset files exist")

    def _on_scan_stage(self):
        stage = self._get_stage()
        if not stage:
            return
        found = self._inv_mgr.scan_stage_for_items(stage)
        if not found:
            self._query_results.model.set_value("No barcoded items on stage")
            return
        lines = [f"{bc}  ({px:.0f},{py:.0f},{pz:.0f})" for bc, _, (px, py, pz) in found]
        self._query_results.model.set_value("\n".join(lines))
        self._set_status(f"Found {len(found)} items on stage")

    def _on_sync_positions(self):
        stage = self._get_stage()
        if not stage:
            return
        if not self._inv_mgr.is_api_running():
            self._set_status("API not running - start api/run.bat")
            return
        synced = self._inv_mgr.sync_positions_to_db(stage)
        self._set_status(f"Synced {synced} positions to database")

    def _on_tag_selected(self):
        """Tag the currently selected prim in Isaac Sim with a barcode from the Barcode field."""
        stage = self._get_stage()
        if not stage:
            return
        barcode = self._spawn_barcode.model.get_value_as_string().strip()
        if not barcode:
            self._set_status("Enter a barcode in the Barcode field first")
            return

        # Get the selected prim
        context = omni.usd.get_context()
        selection = context.get_selection()
        paths = selection.get_selected_prim_paths()
        if not paths:
            self._set_status("Select a prim in the viewport first")
            return

        prim = stage.GetPrimAtPath(paths[0])
        if not prim or not prim.IsValid():
            self._set_status(f"Invalid prim: {paths[0]}")
            return

        # Look up the item in the database
        item = self._inv_mgr.find_item(barcode)

        # Write custom attributes onto the prim
        from pxr import Sdf
        prim.CreateAttribute("custom:barcode_id", Sdf.ValueTypeNames.String).Set(barcode)
        if item:
            prim.CreateAttribute("custom:item_name", Sdf.ValueTypeNames.String).Set(
                item.get("name", ""))
            prim.CreateAttribute("custom:item_category", Sdf.ValueTypeNames.Token).Set(
                item.get("category", ""))
            prim.CreateAttribute("custom:item_status", Sdf.ValueTypeNames.Token).Set(
                item.get("status", ""))
            prim.CreateAttribute("custom:asset_type", Sdf.ValueTypeNames.Token).Set(
                item.get("asset_type", ""))
            self._set_status(f"Tagged {paths[0]} with {barcode} ({item.get('name', '')})")
        else:
            self._set_status(f"Tagged {paths[0]} with {barcode} (not in DB)")

    # ------------------------------------------------------------------
    # Cameras Section
    # ------------------------------------------------------------------

    def _build_cameras_section(self):
        with ui.CollapsableFrame("Cameras", height=0, collapsed=True):
            with ui.VStack(spacing=4):
                ui.Button("List Cameras", clicked_fn=self._on_list_cameras,
                           style=BTN_STYLE, height=28)
                self._cameras_info = ui.StringField(height=18, read_only=True,
                                                     multiline=True)

    def _on_list_cameras(self):
        stage = self._get_stage()
        if not stage:
            return
        cameras = list_cameras(stage)
        if not cameras:
            self._cameras_info.model.set_value("No cameras found")
            return
        lines = [f"{c['camera_id'] or '(unnamed)'}  ({c['position'][0]:.0f},"
                 f"{c['position'][1]:.0f},{c['position'][2]:.0f})"
                 for c in cameras]
        self._cameras_info.model.set_value("\n".join(lines))
        self._set_status(f"Found {len(cameras)} cameras")

    # ------------------------------------------------------------------
    # Robot Section
    # ------------------------------------------------------------------

    def _build_robot_section(self):
        with ui.CollapsableFrame("Robot", height=0, collapsed=True):
            with ui.VStack(spacing=4):
                ui.Button("Find Robots", clicked_fn=self._on_list_robots,
                           style=BTN_STYLE, height=28)
                self._robot_info = ui.StringField(height=18, read_only=True)

                ui.Separator(height=2)
                ui.Label("Move Robot To:", style={"font_size": 12})
                with ui.HStack(spacing=4):
                    ui.Label("X:", width=18)
                    self._robot_x = ui.FloatField(height=22)
                    self._robot_x.model.set_value(1000)
                    ui.Label("Y:", width=18)
                    self._robot_y = ui.FloatField(height=22)
                    self._robot_y.model.set_value(0)
                    ui.Label("Z:", width=18)
                    self._robot_z = ui.FloatField(height=22)
                    self._robot_z.model.set_value(900)
                ui.Button("Move Robot", clicked_fn=self._on_move_robot,
                           style=BTN_STYLE, height=28)

                ui.Label("Quick Destinations:", style={"font_size": 12})
                with ui.HStack(spacing=2):
                    ui.Button("Receiving", height=24,
                              clicked_fn=lambda: self._move_robot_to(300, 0, 1400))
                    ui.Button("Store", height=24,
                              clicked_fn=lambda: self._move_robot_to(900, 0, 1400))
                    ui.Button("Lab", height=24,
                              clicked_fn=lambda: self._move_robot_to(500, 0, 400))
                with ui.HStack(spacing=2):
                    ui.Button("Office", height=24,
                              clicked_fn=lambda: self._move_robot_to(1300, 0, 400))
                    ui.Button("Kitchen", height=24,
                              clicked_fn=lambda: self._move_robot_to(1800, 0, 400))
                    ui.Button("Hallway", height=24,
                              clicked_fn=lambda: self._move_robot_to(1000, 0, 900))

    def _on_list_robots(self):
        stage = self._get_stage()
        if not stage:
            return
        robots = list_robots(stage)
        if not robots:
            self._robot_info.model.set_value("No robots found")
            return
        r = robots[0]
        self._robot_info.model.set_value(
            f"{r['robot_id']} [{r['status']}] ({r['position'][0]:.0f},"
            f"{r['position'][1]:.0f},{r['position'][2]:.0f})")
        self._set_status(f"Found {len(robots)} robot(s)")

    def _on_move_robot(self):
        x = self._robot_x.model.get_value_as_float()
        y = self._robot_y.model.get_value_as_float()
        z = self._robot_z.model.get_value_as_float()
        self._move_robot_to(x, y, z)

    def _move_robot_to(self, x, y, z):
        stage = self._get_stage()
        if not stage:
            return
        robots = list_robots(stage)
        if not robots:
            self._set_status("No robot on stage")
            return
        prim = stage.GetPrimAtPath(robots[0]["prim_path"])
        if prim and prim.IsValid():
            xf = UsdGeom.Xformable(prim)
            xf.ClearXformOpOrder()
            xf.AddTranslateOp().Set(Gf.Vec3d(x, y, z))
            self._robot_x.model.set_value(x)
            self._robot_y.model.set_value(y)
            self._robot_z.model.set_value(z)
            self._set_status(f"Robot moved to ({x:.0f}, {y:.0f}, {z:.0f})")

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _get_stage(self):
        context = omni.usd.get_context()
        stage = context.get_stage()
        if not stage:
            self._set_status("No USD stage open")
            return None
        return stage
