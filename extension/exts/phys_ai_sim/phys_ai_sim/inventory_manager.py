"""
Inventory manager that talks to the REST API server and integrates with the USD stage.
Falls back to direct JSON access if the API is not running.
"""

import json
import os
import urllib.request
import urllib.error
from pxr import Usd, UsdGeom, Sdf, Gf


API_BASE = "http://localhost:8420"


class InventoryManager:
    """Manages inventory items via REST API + USD stage integration."""

    ASSET_FILES = {
        "cardboard_box_small": "assets/supplies/cardboard_box_small.usda",
        "cardboard_box_medium": "assets/supplies/cardboard_box_medium.usda",
        "cardboard_box_large": "assets/supplies/cardboard_box_large.usda",
        "reagent_bottle": "assets/supplies/reagent_bottle.usda",
        "sample_container": "assets/supplies/sample_container.usda",
        "supply_crate": "assets/supplies/supply_crate.usda",
        "pallet": "assets/supplies/pallet.usda",
    }

    ROOM_PATHS = {
        "receiving": "/World/Rooms/Receiving",
        "store_room": "/World/Rooms/StoreRoom",
        "lab": "/World/Rooms/Lab",
        "office": "/World/Rooms/Office",
        "kitchen": "/World/Rooms/Kitchen",
    }

    def __init__(self, project_dir, api_url=API_BASE):
        self.project_dir = project_dir
        self.api_url = api_url
        self._api_available = None

    def _check_api(self):
        """Check if the API server is running."""
        if self._api_available is not None:
            return self._api_available
        try:
            req = urllib.request.Request(f"{self.api_url}/health", method="GET")
            with urllib.request.urlopen(req, timeout=2) as resp:
                self._api_available = resp.status == 200
        except Exception:
            self._api_available = False
        return self._api_available

    def _api_get(self, path):
        """GET request to the API."""
        url = f"{self.api_url}{path}"
        req = urllib.request.Request(url, method="GET")
        req.add_header("Accept", "application/json")
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode())

    def _api_post(self, path, data):
        """POST request to the API."""
        url = f"{self.api_url}{path}"
        body = json.dumps(data).encode()
        req = urllib.request.Request(url, data=body, method="POST")
        req.add_header("Content-Type", "application/json")
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode())

    def _api_put(self, path, data):
        """PUT request to the API."""
        url = f"{self.api_url}{path}"
        body = json.dumps(data).encode()
        req = urllib.request.Request(url, data=body, method="PUT")
        req.add_header("Content-Type", "application/json")
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode())

    def _api_delete(self, path):
        """DELETE request to the API."""
        url = f"{self.api_url}{path}"
        req = urllib.request.Request(url, method="DELETE")
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode())

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def is_api_running(self):
        """Check and return whether the API server is reachable."""
        self._api_available = None  # force re-check
        return self._check_api()

    def load(self):
        """Verify connection to the API (or fallback to JSON)."""
        if self._check_api():
            return True
        return False

    @property
    def items(self):
        if self._check_api():
            result = self._api_get("/items?limit=1000")
            return result.get("items", [])
        return self._fallback_items()

    def receive_item(self, name, category, asset_type, weight_kg=0.0,
                     room="receiving", location_detail=""):
        """Register a new item. Returns the barcode_id."""
        if self._check_api():
            data = {
                "name": name,
                "category": category,
                "asset_type": asset_type,
                "weight_kg": weight_kg,
                "room": room,
                "location_detail": location_detail,
            }
            result = self._api_post("/items", data)
            return result["barcode_id"]
        raise RuntimeError("API server not running. Start it with: api/run.bat")

    def move_item(self, barcode_id, new_room, location_detail="", new_status=None):
        """Move an item to a new room/location."""
        if self._check_api():
            data = {"current_room": new_room, "location_detail": location_detail}
            if new_status:
                data["status"] = new_status
            self._api_put(f"/items/{barcode_id}", data)
            return True
        raise RuntimeError("API server not running")

    def update_position(self, barcode_id, x, y, z):
        """Update an item's 3D position in the database."""
        if self._check_api():
            self._api_put(f"/items/{barcode_id}/position",
                          {"x": x, "y": y, "z": z})
            return True
        return False

    def find_item(self, barcode_id):
        """Look up item by barcode."""
        if self._check_api():
            try:
                return self._api_get(f"/items/{barcode_id}")
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    return None
                raise
        return None

    def query(self, room=None, category=None, status=None):
        """Filter items."""
        if self._check_api():
            params = []
            if room:
                params.append(f"room={room}")
            if category:
                params.append(f"category={category}")
            if status:
                params.append(f"status={status}")
            query_str = "&".join(params)
            path = f"/items?{query_str}" if query_str else "/items"
            result = self._api_get(path)
            return result.get("items", [])
        return []

    def get_history(self, barcode_id):
        """Get the audit trail for an item."""
        if self._check_api():
            return self._api_get(f"/items/{barcode_id}/history")
        return {"history": []}

    def get_summary(self):
        """Return counts by room, category, status."""
        if self._check_api():
            return self._api_get("/report")
        return {"total": 0, "by_room": {}, "by_category": {}, "by_status": {}}

    def dispose_item(self, barcode_id):
        """Mark an item as disposed."""
        if self._check_api():
            return self._api_delete(f"/items/{barcode_id}")
        raise RuntimeError("API server not running")

    # ------------------------------------------------------------------
    # USD Stage Integration
    # ------------------------------------------------------------------

    def spawn_item_on_stage(self, stage, barcode_id, position=(0, 0, 0)):
        """Spawn an inventory item onto the USD stage."""
        item = self.find_item(barcode_id)
        if not item:
            return None

        asset_type = item.get("asset_type", "")
        asset_file = self.ASSET_FILES.get(asset_type)
        if not asset_file:
            return None

        # Verify asset file exists
        asset_abs = os.path.join(self.project_dir, asset_file).replace("\\", "/")
        if not os.path.exists(asset_abs):
            print(f"[PhysAISim] Asset file not found: {asset_abs}")
            return None

        safe_name = barcode_id.replace("-", "_")

        # Spawn under /World/Inventory (top-level, not nested in room references)
        # This avoids path resolution issues with composition arcs
        prim_path = f"/World/Inventory/{safe_name}"

        # Check if prim already exists
        existing = stage.GetPrimAtPath(prim_path)
        if existing and existing.IsValid():
            xf = UsdGeom.Xformable(existing)
            xf.ClearXformOpOrder()
            xf.AddTranslateOp().Set(Gf.Vec3d(*position))
            self._set_item_attributes(existing, barcode_id, item)
            self.update_position(barcode_id, *position)
            return existing

        # Create parent Xform if needed
        parent_path = "/World/Inventory"
        if not stage.GetPrimAtPath(parent_path):
            UsdGeom.Xform.Define(stage, parent_path)

        # Create new prim with reference to asset
        prim = stage.DefinePrim(prim_path)
        asset_abs = os.path.join(self.project_dir, asset_file).replace("\\", "/")
        prim.GetReferences().AddReference(asset_abs)

        xf = UsdGeom.Xformable(prim)
        xf.AddTranslateOp().Set(Gf.Vec3d(*position))

        self._set_item_attributes(prim, barcode_id, item)

        # Update position in database
        self.update_position(barcode_id, *position)

        return prim

    def _set_item_attributes(self, prim, barcode_id, item):
        """Write inventory attributes onto a USD prim."""
        prim.CreateAttribute("custom:barcode_id", Sdf.ValueTypeNames.String).Set(barcode_id)
        prim.CreateAttribute("custom:item_name", Sdf.ValueTypeNames.String).Set(
            item.get("name", ""))
        prim.CreateAttribute("custom:item_category", Sdf.ValueTypeNames.Token).Set(
            item.get("category", ""))
        prim.CreateAttribute("custom:item_status", Sdf.ValueTypeNames.Token).Set(
            item.get("status", "received"))
        prim.CreateAttribute("custom:asset_type", Sdf.ValueTypeNames.Token).Set(
            item.get("asset_type", ""))

    def sync_positions_to_db(self, stage):
        """Scan stage for barcoded items and update their positions in the database."""
        found = self.scan_stage_for_items(stage)
        synced = 0
        for barcode, path, pos in found:
            if self.update_position(barcode, pos[0], pos[1], pos[2]):
                synced += 1
        return synced

    def scan_stage_for_items(self, stage):
        """Walk the stage and find all prims with custom:barcode_id."""
        found = []
        for prim in stage.Traverse():
            attr = prim.GetAttribute("custom:barcode_id")
            if attr and attr.IsValid():
                barcode = attr.Get()
                if barcode:
                    pos = (0, 0, 0)
                    xf = UsdGeom.Xformable(prim)
                    if xf:
                        ops = xf.GetOrderedXformOps()
                        for op in ops:
                            if op.GetOpType() == UsdGeom.XformOp.TypeTranslate:
                                v = op.Get()
                                pos = (v[0], v[1], v[2])
                                break
                    found.append((barcode, str(prim.GetPath()), pos))
        return found

    # ------------------------------------------------------------------
    # JSON Fallback (read-only, for when API is down)
    # ------------------------------------------------------------------

    def _fallback_items(self):
        db_path = os.path.join(self.project_dir, "inventory", "inventory_db.json")
        if os.path.exists(db_path):
            with open(db_path, "r") as f:
                data = json.load(f)
            return data.get("items", [])
        return []
