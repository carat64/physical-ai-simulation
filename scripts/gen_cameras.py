"""
Generate camera assets (wall, ceiling, robot-mount) and a cameras overlay
that places stationary cameras throughout the building.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (
    create_stage, create_material, create_box_mesh, create_cylinder_mesh,
    apply_collision, apply_rigid_body,
    set_translate, set_transform, bind_material,
    ASSETS_DIR, ROOMS_DIR, Gf, UsdGeom, Sdf
)

CAMERAS_DIR = os.path.join(ASSETS_DIR, "cameras")


def _gen_wall_camera(output_dir):
    """Wall-mounted security camera with housing and UsdGeomCamera."""
    path = os.path.join(output_dir, "wall_camera.usda")
    stage, root = create_stage(path, "WallCamera")

    body_mat = create_material(stage, "/WallCamera/Materials/Body",
                               Gf.Vec3f(0.2, 0.2, 0.22), roughness=0.4, metallic=0.3)
    lens_mat = create_material(stage, "/WallCamera/Materials/Lens",
                               Gf.Vec3f(0.05, 0.05, 0.08), roughness=0.1, metallic=0.5)

    # Mounting bracket
    bracket = create_box_mesh(stage, "/WallCamera/Bracket", 8, 8, 3)
    set_translate(bracket.GetPrim(), 0, 0, 0)
    apply_collision(bracket.GetPrim())
    bind_material(bracket.GetPrim(), body_mat)

    # Camera body (cylindrical)
    body = create_cylinder_mesh(stage, "/WallCamera/Body", 4, 12, segments=12)
    set_transform(body.GetPrim(), translate=(0, 4, 8), rotate=(90, 0, 0))
    apply_collision(body.GetPrim())
    bind_material(body.GetPrim(), body_mat)

    # Lens front
    lens = create_cylinder_mesh(stage, "/WallCamera/Lens", 2.5, 2, segments=10)
    set_transform(lens.GetPrim(), translate=(0, 4, 14), rotate=(90, 0, 0))
    bind_material(lens.GetPrim(), lens_mat)

    # UsdGeomCamera (the actual camera for rendering viewpoints)
    cam = UsdGeom.Camera.Define(stage, "/WallCamera/Camera")
    cam.CreateFocalLengthAttr().Set(24.0)  # wide angle
    cam.CreateHorizontalApertureAttr().Set(36.0)  # 35mm equivalent
    cam.CreateClippingRangeAttr().Set(Gf.Vec2f(1, 5000))
    set_transform(cam.GetPrim(), translate=(0, 4, 14))

    # Custom attributes
    root.GetPrim().CreateAttribute("custom:camera_id", Sdf.ValueTypeNames.String).Set("")
    root.GetPrim().CreateAttribute("custom:camera_type", Sdf.ValueTypeNames.Token).Set("wall")

    apply_rigid_body(root.GetPrim(), mass=0.5, kinematic=True)
    stage.GetRootLayer().Save()
    print(f"  Generated: {path}")


def _gen_ceiling_camera(output_dir):
    """Ceiling-mounted dome camera."""
    path = os.path.join(output_dir, "ceiling_camera.usda")
    stage, root = create_stage(path, "CeilingCamera")

    body_mat = create_material(stage, "/CeilingCamera/Materials/Body",
                               Gf.Vec3f(0.85, 0.85, 0.82), roughness=0.3)
    dome_mat = create_material(stage, "/CeilingCamera/Materials/Dome",
                               Gf.Vec3f(0.1, 0.1, 0.12), roughness=0.1, metallic=0.3)

    # Ceiling mount plate
    mount = create_cylinder_mesh(stage, "/CeilingCamera/Mount", 6, 2, segments=12)
    set_translate(mount.GetPrim(), 0, 0, 0)
    apply_collision(mount.GetPrim())
    bind_material(mount.GetPrim(), body_mat)

    # Dome housing (hemisphere approximated as short cylinder)
    dome = create_cylinder_mesh(stage, "/CeilingCamera/Dome", 5, 4, segments=16)
    set_translate(dome.GetPrim(), 0, -4, 0)
    apply_collision(dome.GetPrim())
    bind_material(dome.GetPrim(), dome_mat)

    # UsdGeomCamera pointing downward
    cam = UsdGeom.Camera.Define(stage, "/CeilingCamera/Camera")
    cam.CreateFocalLengthAttr().Set(18.0)  # ultra wide
    cam.CreateHorizontalApertureAttr().Set(36.0)
    cam.CreateClippingRangeAttr().Set(Gf.Vec2f(1, 5000))
    set_transform(cam.GetPrim(), translate=(0, -4, 0), rotate=(90, 0, 0))

    root.GetPrim().CreateAttribute("custom:camera_id", Sdf.ValueTypeNames.String).Set("")
    root.GetPrim().CreateAttribute("custom:camera_type", Sdf.ValueTypeNames.Token).Set("ceiling")

    apply_rigid_body(root.GetPrim(), mass=0.3, kinematic=True)
    stage.GetRootLayer().Save()
    print(f"  Generated: {path}")


def _gen_robot_camera(output_dir):
    """Compact camera module for robot mounting."""
    path = os.path.join(output_dir, "robot_camera.usda")
    stage, root = create_stage(path, "RobotCamera")

    body_mat = create_material(stage, "/RobotCamera/Materials/Body",
                               Gf.Vec3f(0.15, 0.15, 0.18), roughness=0.3, metallic=0.4)
    lens_mat = create_material(stage, "/RobotCamera/Materials/Lens",
                               Gf.Vec3f(0.05, 0.05, 0.05), roughness=0.1)

    # Camera module body
    body = create_box_mesh(stage, "/RobotCamera/Body", 4, 3, 4)
    apply_collision(body.GetPrim())
    bind_material(body.GetPrim(), body_mat)

    # Lens
    lens = create_cylinder_mesh(stage, "/RobotCamera/Lens", 1, 1.5, segments=8)
    set_transform(lens.GetPrim(), translate=(0, 1.5, 3), rotate=(90, 0, 0))
    bind_material(lens.GetPrim(), lens_mat)

    # UsdGeomCamera
    cam = UsdGeom.Camera.Define(stage, "/RobotCamera/Camera")
    cam.CreateFocalLengthAttr().Set(28.0)
    cam.CreateHorizontalApertureAttr().Set(36.0)
    cam.CreateClippingRangeAttr().Set(Gf.Vec2f(1, 3000))
    set_transform(cam.GetPrim(), translate=(0, 1.5, 3))

    root.GetPrim().CreateAttribute("custom:camera_id", Sdf.ValueTypeNames.String).Set("")
    root.GetPrim().CreateAttribute("custom:camera_type", Sdf.ValueTypeNames.Token).Set("robot")

    stage.GetRootLayer().Save()
    print(f"  Generated: {path}")


def generate():
    """Generate all camera assets."""
    os.makedirs(CAMERAS_DIR, exist_ok=True)
    _gen_wall_camera(CAMERAS_DIR)
    _gen_ceiling_camera(CAMERAS_DIR)
    _gen_robot_camera(CAMERAS_DIR)
    print(f"Camera assets generated in {CAMERAS_DIR}")


if __name__ == "__main__":
    generate()
