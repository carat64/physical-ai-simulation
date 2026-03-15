"""
Generate the top-level building assembly that references the building shell,
all rooms, cameras, and a robot into a single scene.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (
    create_stage, create_material, create_physics_scene,
    set_translate, set_transform, bind_material,
    BUILDING_DIR, Gf, UsdGeom, UsdLux, Sdf
)

# Room positions in building coordinates (cm)
# These map room-local (0,0,0) to building coordinates
ROOM_PLACEMENTS = {
    "Receiving":  {"file": "../rooms/receiving.usda",   "pos": (0, 0, 1000)},
    "StoreRoom":  {"file": "../rooms/store_room.usda",  "pos": (600, 0, 1000)},
    "Lab":        {"file": "../rooms/lab.usda",         "pos": (0, 0, 0)},
    "Office":     {"file": "../rooms/office.usda",      "pos": (1000, 0, 0)},
    "Kitchen":    {"file": "../rooms/kitchen.usda",     "pos": (1600, 0, 0)},
}

# Camera placements in building coordinates
CAMERA_PLACEMENTS = [
    # Receiving
    {"name": "CAM_RCV_01", "asset": "../assets/cameras/wall_camera.usda",
     "pos": (100, 270, 1750), "rot": (0, 180, 0), "camera_id": "CAM-RCV-01"},
    {"name": "CAM_RCV_02", "asset": "../assets/cameras/wall_camera.usda",
     "pos": (500, 270, 1050), "rot": (0, 0, 0), "camera_id": "CAM-RCV-02"},
    # Store Room
    {"name": "CAM_STR_01", "asset": "../assets/cameras/ceiling_camera.usda",
     "pos": (800, 295, 1200), "rot": (0, 0, 0), "camera_id": "CAM-STR-01"},
    {"name": "CAM_STR_02", "asset": "../assets/cameras/ceiling_camera.usda",
     "pos": (1100, 295, 1600), "rot": (0, 0, 0), "camera_id": "CAM-STR-02"},
    # Lab
    {"name": "CAM_LAB_01", "asset": "../assets/cameras/ceiling_camera.usda",
     "pos": (300, 295, 300), "rot": (0, 0, 0), "camera_id": "CAM-LAB-01"},
    {"name": "CAM_LAB_02", "asset": "../assets/cameras/ceiling_camera.usda",
     "pos": (700, 295, 500), "rot": (0, 0, 0), "camera_id": "CAM-LAB-02"},
    # Office
    {"name": "CAM_OFF_01", "asset": "../assets/cameras/wall_camera.usda",
     "pos": (1050, 270, 50), "rot": (0, 0, 0), "camera_id": "CAM-OFF-01"},
    # Kitchen
    {"name": "CAM_KIT_01", "asset": "../assets/cameras/wall_camera.usda",
     "pos": (1650, 270, 50), "rot": (0, 0, 0), "camera_id": "CAM-KIT-01"},
    # Hallway
    {"name": "CAM_HALL_01", "asset": "../assets/cameras/ceiling_camera.usda",
     "pos": (500, 295, 900), "rot": (0, 0, 0), "camera_id": "CAM-HALL-01"},
    {"name": "CAM_HALL_02", "asset": "../assets/cameras/ceiling_camera.usda",
     "pos": (1500, 295, 900), "rot": (0, 0, 0), "camera_id": "CAM-HALL-02"},
]


def generate():
    """Generate the assembled building USD file."""
    output_path = os.path.join(BUILDING_DIR, "building_assembled.usda")
    os.makedirs(BUILDING_DIR, exist_ok=True)

    stage, root = create_stage(output_path, "World")

    # Physics scene
    create_physics_scene(stage)

    # Reference building shell
    shell_prim = stage.DefinePrim("/World/Building")
    shell_prim.GetReferences().AddReference("./building_shell.usda")

    # Reference rooms with position offsets
    rooms_xform = UsdGeom.Xform.Define(stage, "/World/Rooms")
    for room_name, info in ROOM_PLACEMENTS.items():
        prim_path = f"/World/Rooms/{room_name}"
        prim = stage.DefinePrim(prim_path)
        prim.GetReferences().AddReference(info["file"])
        xf = UsdGeom.Xformable(prim)
        xf.AddTranslateOp().Set(Gf.Vec3d(*info["pos"]))

    # Place cameras
    cameras_xform = UsdGeom.Xform.Define(stage, "/World/Cameras")
    for cam in CAMERA_PLACEMENTS:
        prim_path = f"/World/Cameras/{cam['name']}"
        prim = stage.DefinePrim(prim_path)
        prim.GetReferences().AddReference(cam["asset"])
        xf = UsdGeom.Xformable(prim)
        xf.AddTranslateOp().Set(Gf.Vec3d(*cam["pos"]))
        if cam["rot"] != (0, 0, 0):
            xf.AddRotateXYZOp().Set(Gf.Vec3f(*cam["rot"]))
        # Override camera_id custom attribute
        prim.CreateAttribute("custom:camera_id", Sdf.ValueTypeNames.String).Set(cam["camera_id"])

    # Place a robot in the hallway
    robots_xform = UsdGeom.Xform.Define(stage, "/World/Robots")
    robot_prim = stage.DefinePrim("/World/Robots/Robot_01")
    robot_prim.GetReferences().AddReference("../assets/robots/mobile_robot.usda")
    xf = UsdGeom.Xformable(robot_prim)
    xf.AddTranslateOp().Set(Gf.Vec3d(1000, 0, 900))  # hallway center

    # Overview camera (bird's eye)
    overview_cam = UsdGeom.Camera.Define(stage, "/World/OverviewCamera")
    overview_cam.CreateFocalLengthAttr().Set(35.0)
    overview_cam.CreateHorizontalApertureAttr().Set(36.0)
    overview_cam.CreateClippingRangeAttr().Set(Gf.Vec2f(10, 10000))
    set_transform(overview_cam.GetPrim(),
                  translate=(1000, 2500, 900),  # above center
                  rotate=(70, 0, 0))  # looking down

    # Ambient dome light
    dome = UsdLux.DomeLight.Define(stage, "/World/AmbientLight")
    dome.CreateIntensityAttr().Set(200)

    stage.GetRootLayer().Save()
    print(f"Generated: {output_path}")


if __name__ == "__main__":
    generate()
