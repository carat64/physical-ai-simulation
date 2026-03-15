"""
Scene utilities for the Physical AI Simulation extension.
Handles loading the facility scene, physics validation, and camera management.
"""

import os
from pxr import Usd, UsdGeom, UsdPhysics, UsdShade, Sdf, Gf


def get_project_dir():
    """Get the physical_ai_simulation project directory.
    Path: .../physical_ai_simulation/extension/exts/phys_ai_sim/phys_ai_sim/scene_utils.py
    We need to go up 4 levels from this file's directory.
    """
    d = os.path.dirname(os.path.abspath(__file__))  # phys_ai_sim/
    d = os.path.dirname(d)  # exts/phys_ai_sim/
    d = os.path.dirname(d)  # exts/
    d = os.path.dirname(d)  # extension/
    d = os.path.dirname(d)  # physical_ai_simulation/
    return d


def get_building_path():
    """Get the path to building_final.usda (the layered scene with overrides).
    Falls back to building_assembled.usda if final doesn't exist yet."""
    final = os.path.join(get_project_dir(), "building", "building_final.usda")
    if os.path.exists(final):
        return final
    return os.path.join(get_project_dir(), "building", "building_assembled.usda")


def fix_collision_gaps(stage):
    """
    Scan the stage and add CollisionAPI to meshes that are missing it.
    Skips very small decorative meshes (barcode labels, tape strips).
    Returns count of prims fixed.
    """
    fixed = 0
    for prim in stage.Traverse():
        if not prim.IsA(UsdGeom.Mesh):
            continue
        if prim.HasAPI(UsdPhysics.CollisionAPI):
            continue

        # Get mesh extent to determine if it's a significant object
        extent_attr = prim.GetAttribute("extent")
        if extent_attr and extent_attr.IsValid():
            extent = extent_attr.Get()
            if extent and len(extent) == 2:
                size = [abs(extent[1][i] - extent[0][i]) for i in range(3)]
                # Skip tiny decorative meshes (all dimensions < 5cm)
                if all(s < 5 for s in size):
                    continue

        # Apply collision
        UsdPhysics.CollisionAPI.Apply(prim)
        fixed += 1

    return fixed


def apply_physics_material(stage, prim_path, static_friction=0.5,
                           dynamic_friction=0.3, restitution=0.1):
    """Apply a physics material to a prim for friction/bounce properties."""
    mat_path = f"{prim_path}/PhysicsMaterial"
    mat = UsdPhysics.MaterialAPI.Apply(stage.GetPrimAtPath(prim_path))
    mat.CreateStaticFrictionAttr().Set(static_friction)
    mat.CreateDynamicFrictionAttr().Set(dynamic_friction)
    mat.CreateRestitutionAttr().Set(restitution)
    return mat


def list_cameras(stage):
    """Find all UsdGeomCamera prims on the stage with their custom IDs."""
    cameras = []
    for prim in stage.Traverse():
        if prim.IsA(UsdGeom.Camera):
            cam_id = ""
            # Look at parent for custom:camera_id
            parent = prim.GetParent()
            while parent and parent.IsValid():
                attr = parent.GetAttribute("custom:camera_id")
                if attr and attr.IsValid() and attr.Get():
                    cam_id = attr.Get()
                    break
                parent = parent.GetParent()

            # Get world position
            xf_cache = UsdGeom.XformCache()
            world_xf = xf_cache.GetLocalToWorldTransform(prim)
            pos = world_xf.ExtractTranslation()

            cameras.append({
                "prim_path": str(prim.GetPath()),
                "camera_id": cam_id,
                "position": (pos[0], pos[1], pos[2]),
            })
    return cameras


def list_robots(stage):
    """Find all prims with custom:robot_id attribute."""
    robots = []
    for prim in stage.Traverse():
        attr = prim.GetAttribute("custom:robot_id")
        if attr and attr.IsValid() and attr.Get():
            xf = UsdGeom.Xformable(prim)
            pos = (0, 0, 0)
            if xf:
                ops = xf.GetOrderedXformOps()
                for op in ops:
                    if op.GetOpType() == UsdGeom.XformOp.TypeTranslate:
                        v = op.Get()
                        pos = (v[0], v[1], v[2])
                        break
            robots.append({
                "prim_path": str(prim.GetPath()),
                "robot_id": attr.Get(),
                "status": prim.GetAttribute("custom:robot_status").Get() or "unknown",
                "position": pos,
            })
    return robots


def validate_physics(stage):
    """
    Validate that the scene is physics-ready.
    Returns a report dict with counts and any issues found.
    """
    report = {
        "total_prims": 0,
        "meshes": 0,
        "with_collision": 0,
        "with_rigid_body": 0,
        "with_material": 0,
        "physics_scene": False,
        "issues": [],
    }

    for prim in stage.Traverse():
        report["total_prims"] += 1

        if prim.IsA(UsdGeom.Mesh):
            report["meshes"] += 1
            if prim.HasAPI(UsdPhysics.CollisionAPI):
                report["with_collision"] += 1
            if prim.HasAPI(UsdPhysics.RigidBodyAPI):
                report["with_rigid_body"] += 1
            binding = UsdShade.MaterialBindingAPI(prim).GetDirectBinding()
            if binding.GetMaterial():
                report["with_material"] += 1

        if prim.IsA(UsdPhysics.Scene):
            report["physics_scene"] = True

    if not report["physics_scene"]:
        report["issues"].append("No PhysicsScene found — physics simulation won't run")

    missing_collision = report["meshes"] - report["with_collision"]
    if missing_collision > 5:
        # Allow up to 5 decorative meshes (labels, tape, stripes) without collision
        report["issues"].append(f"{missing_collision} meshes missing CollisionAPI (some may be decorative)")

    missing_material = report["meshes"] - report["with_material"]
    if missing_material > 5:
        report["issues"].append(f"{missing_material} meshes missing material binding")

    return report
