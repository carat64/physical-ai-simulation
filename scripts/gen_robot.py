"""
Generate mobile robot (AMR) asset with chassis, wheels, sensors, and camera.
"""

import os
import sys
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (
    create_stage, create_material, create_box_mesh, create_cylinder_mesh,
    apply_dynamic_collision, apply_rigid_body, apply_mesh_collision,
    set_translate, set_transform, bind_material,
    ASSETS_DIR, Gf, UsdGeom, UsdPhysics, Sdf
)

ROBOTS_DIR = os.path.join(ASSETS_DIR, "robots")


def generate():
    """Generate the mobile robot asset."""
    os.makedirs(ROBOTS_DIR, exist_ok=True)
    path = os.path.join(ROBOTS_DIR, "mobile_robot.usda")
    stage, root = create_stage(path, "MobileRobot")

    # Dimensions (cm)
    CHASSIS_W = 60
    CHASSIS_H = 25
    CHASSIS_D = 45
    WHEEL_R = 6
    WHEEL_W = 3
    PLATFORM_H = 3

    # Materials
    body_mat = create_material(stage, "/MobileRobot/Materials/Body",
                               Gf.Vec3f(0.1, 0.15, 0.35), metallic=0.4, roughness=0.3)
    wheel_mat = create_material(stage, "/MobileRobot/Materials/Wheel",
                                Gf.Vec3f(0.08, 0.08, 0.08), roughness=0.9)
    sensor_mat = create_material(stage, "/MobileRobot/Materials/Sensor",
                                 Gf.Vec3f(0.15, 0.15, 0.18), metallic=0.3, roughness=0.3)
    accent_mat = create_material(stage, "/MobileRobot/Materials/Accent",
                                 Gf.Vec3f(0.9, 0.5, 0.1), roughness=0.4)

    # --- Chassis ---
    chassis_xform = UsdGeom.Xform.Define(stage, "/MobileRobot/Chassis")
    chassis = create_box_mesh(stage, "/MobileRobot/Chassis/Body",
                              CHASSIS_W, CHASSIS_H, CHASSIS_D)
    set_translate(chassis.GetPrim(), 0, WHEEL_R * 2, 0)
    apply_dynamic_collision(chassis.GetPrim())
    bind_material(chassis.GetPrim(), body_mat)

    # Accent stripe
    stripe = create_box_mesh(stage, "/MobileRobot/Chassis/Stripe",
                             CHASSIS_W + 0.5, 3, CHASSIS_D + 0.5)
    set_translate(stripe.GetPrim(), 0, WHEEL_R * 2 + CHASSIS_H - 5, 0)
    bind_material(stripe.GetPrim(), accent_mat)

    # --- Top Platform (payload surface) ---
    platform = create_box_mesh(stage, "/MobileRobot/Platform",
                               CHASSIS_W - 4, PLATFORM_H, CHASSIS_D - 4)
    set_translate(platform.GetPrim(), 0, WHEEL_R * 2 + CHASSIS_H, 0)
    apply_dynamic_collision(platform.GetPrim())
    bind_material(platform.GetPrim(), body_mat)

    # Payload area marker (just an Xform for future item placement)
    payload = UsdGeom.Xform.Define(stage, "/MobileRobot/PayloadArea")
    set_translate(payload.GetPrim(), 0, WHEEL_R * 2 + CHASSIS_H + PLATFORM_H, 0)

    # --- Wheels (4) ---
    wheels_xform = UsdGeom.Xform.Define(stage, "/MobileRobot/Wheels")
    wheel_positions = [
        ("FL", -CHASSIS_W/2 - WHEEL_W/2, WHEEL_R,  CHASSIS_D/2 - 8),
        ("FR",  CHASSIS_W/2 + WHEEL_W/2, WHEEL_R,  CHASSIS_D/2 - 8),
        ("BL", -CHASSIS_W/2 - WHEEL_W/2, WHEEL_R, -CHASSIS_D/2 + 8),
        ("BR",  CHASSIS_W/2 + WHEEL_W/2, WHEEL_R, -CHASSIS_D/2 + 8),
    ]

    for name, wx, wy, wz in wheel_positions:
        # Create a wheel Xform to hold position, with the mesh inside
        wheel_xform_path = f"/MobileRobot/Wheels/{name}"
        wheel_xform = UsdGeom.Xform.Define(stage, wheel_xform_path)
        set_translate(wheel_xform.GetPrim(), wx, wy, wz)

        wheel_mesh_path = f"{wheel_xform_path}/Mesh"
        wheel_mesh = create_cylinder_mesh(stage, wheel_mesh_path, WHEEL_R, WHEEL_W, segments=16)
        # Rotate mesh so cylinder axis is along X (wheel rolls along X)
        set_transform(wheel_mesh.GetPrim(), rotate=(0, 0, 90))
        apply_dynamic_collision(wheel_mesh.GetPrim())
        bind_material(wheel_mesh.GetPrim(), wheel_mat)

        # Each wheel Xform is a separate rigid body
        UsdPhysics.RigidBodyAPI.Apply(wheel_xform.GetPrim())
        wheel_mass = UsdPhysics.MassAPI.Apply(wheel_xform.GetPrim())
        wheel_mass.CreateMassAttr().Set(1.0)

        # Revolute joint: chassis (body0) <-> wheel (body1)
        # localPos is in each body's local frame
        joint_path = f"/MobileRobot/Wheels/{name}_Joint"
        joint = UsdPhysics.RevoluteJoint.Define(stage, joint_path)
        joint.CreateAxisAttr().Set("X")
        joint.CreateBody0Rel().SetTargets(["/MobileRobot/Chassis"])
        joint.CreateBody1Rel().SetTargets([wheel_xform_path])
        # In chassis frame: where the wheel attaches
        joint.CreateLocalPos0Attr().Set(Gf.Vec3f(wx, wy - WHEEL_R * 2, wz))
        joint.CreateLocalRot0Attr().Set(Gf.Quatf(1, 0, 0, 0))
        # In wheel frame: center of wheel
        joint.CreateLocalPos1Attr().Set(Gf.Vec3f(0, 0, 0))
        joint.CreateLocalRot1Attr().Set(Gf.Quatf(1, 0, 0, 0))

        # Drive API for powered wheels (front wheels drive)
        if name.startswith("F"):
            drive = UsdPhysics.DriveAPI.Apply(joint.GetPrim(), "angular")
            drive.CreateTypeAttr().Set("force")
            drive.CreateMaxForceAttr().Set(1000.0)
            drive.CreateDampingAttr().Set(100.0)
            drive.CreateStiffnessAttr().Set(0.0)

    # --- Sensors ---
    sensors = UsdGeom.Xform.Define(stage, "/MobileRobot/Sensors")

    # Front LiDAR (simplified as a cylinder on top-front)
    lidar = create_cylinder_mesh(stage, "/MobileRobot/Sensors/FrontLidar",
                                 3, 4, segments=12)
    set_translate(lidar.GetPrim(), 0, WHEEL_R * 2 + CHASSIS_H + PLATFORM_H,
                  CHASSIS_D/2 - 5)
    bind_material(lidar.GetPrim(), sensor_mat)

    # Robot camera (reference to robot_camera asset)
    cam_prim = stage.DefinePrim("/MobileRobot/Sensors/Camera")
    cam_prim.GetReferences().AddReference("../cameras/robot_camera.usda")
    cam_xf = UsdGeom.Xformable(cam_prim)
    cam_xf.AddTranslateOp().Set(Gf.Vec3d(0, WHEEL_R * 2 + CHASSIS_H + PLATFORM_H + 4,
                                          CHASSIS_D/2))

    # Rear bumper sensor
    bumper = create_box_mesh(stage, "/MobileRobot/Sensors/RearBumper",
                             CHASSIS_W - 10, 2, 2)
    set_translate(bumper.GetPrim(), 0, WHEEL_R * 2 + 2, -CHASSIS_D/2 - 1)
    bind_material(bumper.GetPrim(), sensor_mat)

    # --- Physics ---
    # Rigid body on the chassis (not the root, so wheels can be separate bodies)
    rb = UsdPhysics.RigidBodyAPI.Apply(chassis_xform.GetPrim())
    mass_api = UsdPhysics.MassAPI.Apply(chassis_xform.GetPrim())
    mass_api.CreateMassAttr().Set(25.0)  # kg

    # Custom attributes
    root.GetPrim().CreateAttribute("custom:robot_id", Sdf.ValueTypeNames.String).Set("ROBOT-01")
    root.GetPrim().CreateAttribute("custom:robot_status", Sdf.ValueTypeNames.Token).Set("idle")
    root.GetPrim().CreateAttribute("custom:carrying_item", Sdf.ValueTypeNames.String).Set("")

    stage.GetRootLayer().Save()
    print(f"  Generated: {path}")
    print(f"Robot asset generated in {ROBOTS_DIR}")


if __name__ == "__main__":
    generate()
