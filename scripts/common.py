"""
Shared utilities for the Physical AI Simulation project.
Provides USD environment setup, material creation, mesh helpers, and physics API wrappers.
"""

import os
import re
import sys

# ---------------------------------------------------------------------------
# USD Environment Setup
# ---------------------------------------------------------------------------

def setup_usd_env():
    """Configure DLL directories and Python path for USD."""
    usd_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    for dll_dir in ["lib", "plugin/usd", "bin"]:
        dll_path = os.path.join(usd_root, dll_dir.replace("/", os.sep))
        if hasattr(os, "add_dll_directory"):
            os.add_dll_directory(dll_path)
    sys.path.insert(0, os.path.join(usd_root, "lib", "python"))

setup_usd_env()

from pxr import Usd, UsdGeom, UsdShade, UsdPhysics, UsdLux, Sdf, Gf, Vt

# ---------------------------------------------------------------------------
# Constants (all dimensions in centimeters)
# ---------------------------------------------------------------------------

WALL_THICKNESS = 20       # cm
CEILING_HEIGHT = 300      # cm
DOOR_WIDTH = 120          # cm
DOOR_HEIGHT = 240         # cm
METERS_PER_UNIT = 0.01    # 1 unit = 1 cm
GRAVITY_CM_S2 = 981.0     # cm/s^2

# Project paths
PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(PROJECT_DIR, "assets")
ROOMS_DIR = os.path.join(PROJECT_DIR, "rooms")
BUILDING_DIR = os.path.join(PROJECT_DIR, "building")

# ---------------------------------------------------------------------------
# Stage Creation
# ---------------------------------------------------------------------------

def create_stage(filepath, default_prim_name="World"):
    """Create a new USD stage with standard settings."""
    stage = Usd.Stage.CreateNew(filepath)
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.y)
    UsdGeom.SetStageMetersPerUnit(stage, METERS_PER_UNIT)
    root = UsdGeom.Xform.Define(stage, f"/{default_prim_name}")
    stage.SetDefaultPrim(root.GetPrim())
    return stage, root

# ---------------------------------------------------------------------------
# Material Creation
# ---------------------------------------------------------------------------

def create_material(stage, path, color, metallic=0.0, roughness=0.4, ior=1.5,
                    opacity=1.0):
    """Create a UsdPreviewSurface material."""
    mat = UsdShade.Material.Define(stage, path)
    shader = UsdShade.Shader.Define(stage, f"{path}/Shader")
    shader.CreateIdAttr("UsdPreviewSurface")
    shader.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(color)
    shader.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(roughness)
    shader.CreateInput("metallic", Sdf.ValueTypeNames.Float).Set(metallic)
    shader.CreateInput("ior", Sdf.ValueTypeNames.Float).Set(ior)
    if metallic > 0.5:
        shader.CreateInput("specularColor", Sdf.ValueTypeNames.Color3f).Set(color)
    if opacity < 1.0:
        shader.CreateInput("opacity", Sdf.ValueTypeNames.Float).Set(opacity)
    mat.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), "surface")
    return mat

def bind_material(prim, material):
    """Bind a material to a prim."""
    UsdShade.MaterialBindingAPI.Apply(prim).Bind(material)

# ---------------------------------------------------------------------------
# Mesh Helpers
# ---------------------------------------------------------------------------

def create_box_mesh(stage, path, width, height, depth, color=None):
    """
    Create a 6-face box mesh centered at origin in X/Z, bottom at Y=0.
    width = X extent, height = Y extent, depth = Z extent. All in cm.
    Returns the UsdGeom.Mesh.
    """
    mesh = UsdGeom.Mesh.Define(stage, path)

    hw, hh, hd = width / 2.0, height, depth / 2.0

    # 8 vertices: bottom face then top face
    points = [
        Gf.Vec3f(-hw, 0,   -hd),  # 0 bottom-back-left
        Gf.Vec3f( hw, 0,   -hd),  # 1 bottom-back-right
        Gf.Vec3f( hw, 0,    hd),  # 2 bottom-front-right
        Gf.Vec3f(-hw, 0,    hd),  # 3 bottom-front-left
        Gf.Vec3f(-hw, hh,  -hd),  # 4 top-back-left
        Gf.Vec3f( hw, hh,  -hd),  # 5 top-back-right
        Gf.Vec3f( hw, hh,   hd),  # 6 top-front-right
        Gf.Vec3f(-hw, hh,   hd),  # 7 top-front-left
    ]

    # 6 faces (quads), winding order for outward normals
    face_vertex_counts = [4, 4, 4, 4, 4, 4]
    face_vertex_indices = [
        3, 2, 1, 0,  # bottom (Y=0) — facing down
        4, 5, 6, 7,  # top (Y=hh) — facing up
        0, 1, 5, 4,  # back (Z=-hd)
        2, 3, 7, 6,  # front (Z=+hd)
        0, 4, 7, 3,  # left (X=-hw)
        1, 2, 6, 5,  # right (X=+hw)
    ]

    mesh.GetPointsAttr().Set(points)
    mesh.GetFaceVertexCountsAttr().Set(face_vertex_counts)
    mesh.GetFaceVertexIndicesAttr().Set(face_vertex_indices)

    # Per-face normals
    normals = [
        Gf.Vec3f(0, -1, 0), Gf.Vec3f(0, -1, 0), Gf.Vec3f(0, -1, 0), Gf.Vec3f(0, -1, 0),
        Gf.Vec3f(0,  1, 0), Gf.Vec3f(0,  1, 0), Gf.Vec3f(0,  1, 0), Gf.Vec3f(0,  1, 0),
        Gf.Vec3f(0, 0, -1), Gf.Vec3f(0, 0, -1), Gf.Vec3f(0, 0, -1), Gf.Vec3f(0, 0, -1),
        Gf.Vec3f(0, 0,  1), Gf.Vec3f(0, 0,  1), Gf.Vec3f(0, 0,  1), Gf.Vec3f(0, 0,  1),
        Gf.Vec3f(-1, 0, 0), Gf.Vec3f(-1, 0, 0), Gf.Vec3f(-1, 0, 0), Gf.Vec3f(-1, 0, 0),
        Gf.Vec3f( 1, 0, 0), Gf.Vec3f( 1, 0, 0), Gf.Vec3f( 1, 0, 0), Gf.Vec3f( 1, 0, 0),
    ]
    mesh.GetNormalsAttr().Set(normals)
    mesh.SetNormalsInterpolation("faceVarying")

    # Extent
    mesh.GetExtentAttr().Set([Gf.Vec3f(-hw, 0, -hd), Gf.Vec3f(hw, hh, hd)])

    if color:
        mesh.GetDisplayColorAttr().Set([color])

    return mesh


def create_cylinder_mesh(stage, path, radius, height, segments=16, color=None):
    """
    Create a cylinder mesh with axis along Y, bottom at Y=0.
    Returns UsdGeom.Mesh.
    """
    import math
    mesh = UsdGeom.Mesh.Define(stage, path)

    points = []
    # Bottom ring
    for i in range(segments):
        angle = 2.0 * math.pi * i / segments
        points.append(Gf.Vec3f(radius * math.cos(angle), 0, radius * math.sin(angle)))
    # Top ring
    for i in range(segments):
        angle = 2.0 * math.pi * i / segments
        points.append(Gf.Vec3f(radius * math.cos(angle), height, radius * math.sin(angle)))
    # Center bottom and top for caps
    bottom_center = len(points)
    points.append(Gf.Vec3f(0, 0, 0))
    top_center = len(points)
    points.append(Gf.Vec3f(0, height, 0))

    face_vertex_counts = []
    face_vertex_indices = []

    # Side faces (quads)
    for i in range(segments):
        n = (i + 1) % segments
        face_vertex_counts.append(4)
        face_vertex_indices.extend([i, n, n + segments, i + segments])

    # Bottom cap (triangles)
    for i in range(segments):
        n = (i + 1) % segments
        face_vertex_counts.append(3)
        face_vertex_indices.extend([bottom_center, n, i])

    # Top cap (triangles)
    for i in range(segments):
        n = (i + 1) % segments
        face_vertex_counts.append(3)
        face_vertex_indices.extend([top_center, i + segments, n + segments])

    mesh.GetPointsAttr().Set(points)
    mesh.GetFaceVertexCountsAttr().Set(face_vertex_counts)
    mesh.GetFaceVertexIndicesAttr().Set(face_vertex_indices)
    mesh.GetExtentAttr().Set([Gf.Vec3f(-radius, 0, -radius), Gf.Vec3f(radius, height, radius)])

    if color:
        mesh.GetDisplayColorAttr().Set([color])

    return mesh


def create_ramp_mesh(stage, path, width, height, length, color=None):
    """
    Create a ramp/wedge mesh. Bottom is flat at Y=0, rises to Y=height over Z length.
    Width along X, centered. Front edge (Z=length) is at full height.
    """
    mesh = UsdGeom.Mesh.Define(stage, path)
    hw = width / 2.0

    points = [
        Gf.Vec3f(-hw, 0, 0),           # 0 back-left-bottom
        Gf.Vec3f( hw, 0, 0),           # 1 back-right-bottom
        Gf.Vec3f( hw, 0, length),      # 2 front-right-bottom
        Gf.Vec3f(-hw, 0, length),      # 3 front-left-bottom
        Gf.Vec3f( hw, height, length), # 4 front-right-top
        Gf.Vec3f(-hw, height, length), # 5 front-left-top
    ]

    face_vertex_counts = [4, 3, 3, 4, 4]
    face_vertex_indices = [
        0, 1, 2, 3,   # bottom
        0, 5, 1,       # back triangle (left)  -- actually not right, let me fix
        1, 4, 2,       # right triangle
        3, 2, 4, 5,   # front face (vertical)
        0, 3, 5, 0,   # left side -- triangle
    ]

    # Simpler approach: 6 vertices, 5 faces
    # bottom quad, front quad, slope quad, left tri, right tri
    face_vertex_counts = [4, 4, 4, 3, 3]
    face_vertex_indices = [
        0, 1, 2, 3,   # bottom (Y=0)
        3, 2, 4, 5,   # front (Z=length, vertical)
        0, 3, 5, 0,   # This doesn't work for a quad with repeated vertex
    ]

    # Let me use the correct topology for a wedge/ramp
    # 6 vertices, faces: bottom(quad), front(quad), slope(quad), left(tri), right(tri)
    face_vertex_counts = [4, 4, 4, 3, 3]
    face_vertex_indices = [
        3, 2, 1, 0,   # bottom
        2, 3, 5, 4,   # front face
        0, 1, 4, 5,   # slope (ramp surface)
        0, 5, 3,       # left triangle
        1, 2, 4,       # right triangle
    ]

    mesh.GetPointsAttr().Set(points)
    mesh.GetFaceVertexCountsAttr().Set(face_vertex_counts)
    mesh.GetFaceVertexIndicesAttr().Set(face_vertex_indices)
    mesh.GetExtentAttr().Set([Gf.Vec3f(-hw, 0, 0), Gf.Vec3f(hw, height, length)])

    if color:
        mesh.GetDisplayColorAttr().Set([color])

    return mesh

# ---------------------------------------------------------------------------
# Transform Helpers
# ---------------------------------------------------------------------------

def set_translate(prim, x, y, z):
    """Set translation on an Xformable prim."""
    xformable = UsdGeom.Xformable(prim)
    xformable.ClearXformOpOrder()
    xformable.AddTranslateOp().Set(Gf.Vec3d(x, y, z))

def set_transform(prim, translate=(0,0,0), rotate=(0,0,0), scale=(1,1,1)):
    """Set translate, rotate (degrees, XYZ order), and scale on an Xformable prim."""
    xformable = UsdGeom.Xformable(prim)
    xformable.ClearXformOpOrder()
    xformable.AddTranslateOp().Set(Gf.Vec3d(*translate))
    xformable.AddRotateXYZOp().Set(Gf.Vec3f(*rotate))
    if scale != (1, 1, 1):
        xformable.AddScaleOp().Set(Gf.Vec3f(*scale))

# ---------------------------------------------------------------------------
# Physics Helpers
# ---------------------------------------------------------------------------

def create_physics_scene(stage, path="/World/PhysicsScene"):
    """Create a UsdPhysicsScene with standard gravity."""
    scene = UsdPhysics.Scene.Define(stage, path)
    scene.CreateGravityDirectionAttr().Set(Gf.Vec3f(0, -1, 0))
    scene.CreateGravityMagnitudeAttr().Set(GRAVITY_CM_S2)
    return scene

def apply_collision(prim, approximation=None):
    """Apply CollisionAPI to a prim. For dynamic bodies, set approximation to 'convexHull'."""
    UsdPhysics.CollisionAPI.Apply(prim)
    if approximation:
        UsdPhysics.MeshCollisionAPI.Apply(prim)
        prim.CreateAttribute("physics:approximation", Sdf.ValueTypeNames.Token).Set(approximation)

def apply_dynamic_collision(prim):
    """Apply CollisionAPI with convexHull approximation (required for dynamic rigid bodies)."""
    apply_collision(prim, approximation="convexHull")

def apply_rigid_body(prim, mass=None, kinematic=False):
    """Apply RigidBodyAPI + CollisionAPI with convexHull, optionally MassAPI."""
    rb = UsdPhysics.RigidBodyAPI.Apply(prim)
    UsdPhysics.CollisionAPI.Apply(prim)
    UsdPhysics.MeshCollisionAPI.Apply(prim)
    prim.CreateAttribute("physics:approximation", Sdf.ValueTypeNames.Token).Set("convexHull")
    if kinematic:
        rb.CreateKinematicEnabledAttr().Set(True)
    if mass is not None:
        mass_api = UsdPhysics.MassAPI.Apply(prim)
        mass_api.CreateMassAttr().Set(mass)

def apply_mesh_collision(prim, approximation="convexHull"):
    """Apply MeshCollisionAPI with given approximation mode."""
    UsdPhysics.MeshCollisionAPI.Apply(prim)
    prim.CreateAttribute("physics:approximation", Sdf.ValueTypeNames.Token).Set(approximation)

# ---------------------------------------------------------------------------
# Utility
# ---------------------------------------------------------------------------

def make_safe_name(name):
    """Convert a string to a valid USD prim name."""
    safe = re.sub(r'[^a-zA-Z0-9_]', '_', name)
    if safe and safe[0].isdigit():
        safe = '_' + safe
    return safe
