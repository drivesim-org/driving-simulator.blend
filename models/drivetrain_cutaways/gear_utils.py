# SPDX-License-Identifier: AGPL-3.0-only
# -*- coding: utf-8 -*-
"""
Shared PBR material library, true involute/helical gear builders (external & internal),
mechanical cutaway primitives, world-space BVH auditor, GLB exporter, and EEVEE studio
lighting utilities for the educational drivetrain cutaway models (`cutaway_manual` and
`cutaway_auto`).

Coordinate convention (Blender -> glTF export `(x, y, z) -> (x, z, -y)`):
  +Y = engine front (exports to glTF -Z)
  -Y = gearbox rear (exports to glTF +Z)
  +X = open cutaway viewing side facing the PiP camera (exports to glTF +X)
  -X = closed cutaway housing back wall (exports to glTF -X)
  +Z = up (exports to glTF +Y)
  Z = 0.0 = crankshaft / mainshaft centerline (matches `src/render/drivetrainview.cpp`
            exact slider-crank `CRANK_R = 0.048`, `ROD_L = 0.145`, `pistonY` equations).
"""

import json
import math
import os
import struct
from collections import deque

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
EXPORT_DIR = os.path.join(BASE_DIR, "export")
RENDER_DIR = os.path.join(BASE_DIR, "renders")

# Shared kinematic constants matching `src/render/drivetrainview.cpp` verbatim.
CRANK_R = 0.048
ROD_L = 0.145
CYL_Y = (0.61, 0.49, 0.37, 0.25)        # Blender Y -> glTF Z = (-0.61, -0.49, -0.37, -0.25)
CRANK_PHASE = (0.0, math.pi, math.pi, 0.0)
FIRE_PHASE = (0.0, 3.0 * math.pi, math.pi, 2.0 * math.pi)
CRANK_CENTER_Y = 0.43


def srgb_to_linear(c):
    """Convert a single sRGB channel [0, 1] to linear light space."""
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def hex_to_linear(hex_str, alpha=1.0):
    """Convert '#RRGGBB' hex color to a Blender linear RGBA tuple."""
    h = hex_str.lstrip("#")
    r = srgb_to_linear(int(h[0:2], 16) / 255.0)
    g = srgb_to_linear(int(h[2:4], 16) / 255.0)
    b = srgb_to_linear(int(h[4:6], 16) / 255.0)
    return (r, g, b, alpha)


def reset_scene():
    """Start from a completely clean empty Blender scene."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for col_data in (
        bpy.data.objects,
        bpy.data.meshes,
        bpy.data.materials,
        bpy.data.images,
        bpy.data.lights,
        bpy.data.cameras,
    ):
        for item in list(col_data):
            col_data.remove(item, do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)


def get_or_create_collection(name, parent=None):
    """Return an existing collection or create and link a new one."""
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def make_empty(name, location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0),
               col=None, parent=None, size=0.06):
    """Create a named Empty pivot object with zero-default rotation for clean glTF articulation."""
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type = "ARROWS"
    emp.empty_display_size = size
    emp.location = location
    emp.rotation_euler = rotation
    if col is not None:
        col.objects.link(emp)
    else:
        bpy.context.scene.collection.objects.link(emp)
    if parent is not None:
        emp.parent = parent
    return emp


def get_material(name):
    """
    Return a cached or newly created PBR material.
    All metallic factors stay strictly < 0.99 so the C++ VehicleStream PBR loader
    preserves full metallic response even without an ORM texture map.
    Active highlight materials contain substrings matched by
    `VehicleStream::isDrivetrainHighlightMaterial` (`glow`, `synchro`, `clutch`, `band`, `active`).
    """
    if name in bpy.data.materials:
        return bpy.data.materials[name]

    defs = {
        # Iconic museum cutaway deep crimson-red cross-section enamel
        "CutawayRed": dict(
            base_color=hex_to_linear("#B4140F"), metallic=0.05, roughness=0.24,
            coat=0.55, coat_rough=0.07
        ),
        # Engine & housing castings
        "CastIronBlock": dict(
            base_color=hex_to_linear("#38414E"), metallic=0.58, roughness=0.50
        ),
        "CastAluminumHead": dict(
            base_color=hex_to_linear("#C4CDD6"), metallic=0.78, roughness=0.32
        ),
        "CastAluminumGearCase": dict(
            base_color=hex_to_linear("#9EAAB8"), metallic=0.74, roughness=0.35
        ),
        "OilPanDark": dict(
            base_color=hex_to_linear("#262C35"), metallic=0.60, roughness=0.42
        ),
        "HonedSteelLiner": dict(
            base_color=hex_to_linear("#D6DDE5"), metallic=0.90, roughness=0.18
        ),
        "IntakeAluminum": dict(
            base_color=hex_to_linear("#B4BEC9"), metallic=0.76, roughness=0.34
        ),
        "ExhaustHeatSteel": dict(
            base_color=hex_to_linear("#68564B"), metallic=0.76, roughness=0.44
        ),
        "ValveCoverDark": dict(
            base_color=hex_to_linear("#2A323D"), metallic=0.42, roughness=0.36,
            coat=0.30, coat_rough=0.12
        ),
        # Moving engine internals
        "PistonAluminum": dict(
            base_color=hex_to_linear("#E2E8F0"), metallic=0.86, roughness=0.20
        ),
        "PistonRingDark": dict(
            base_color=hex_to_linear("#1E2229"), metallic=0.76, roughness=0.30
        ),
        "ForgedSteelRod": dict(
            base_color=hex_to_linear("#828E9D"), metallic=0.88, roughness=0.26
        ),
        "MachinedCrankSteel": dict(
            base_color=hex_to_linear("#BCC6D2"), metallic=0.92, roughness=0.18
        ),
        "CrankWebDark": dict(
            base_color=hex_to_linear("#434C59"), metallic=0.82, roughness=0.36
        ),
        "BronzeBearing": dict(
            base_color=hex_to_linear("#D9A03C"), metallic=0.90, roughness=0.22
        ),
        "TimingBeltRubber": dict(
            base_color=hex_to_linear("#1D2026"), metallic=0.02, roughness=0.76
        ),
        "SparkPlugCeramic": dict(
            base_color=hex_to_linear("#F0F3F7"), metallic=0.0, roughness=0.18,
            coat=0.55, coat_rough=0.06
        ),
        "IgnitionBootRed": dict(
            base_color=hex_to_linear("#C4261E"), metallic=0.04, roughness=0.34
        ),
        # Manual transmission materials
        "FlywheelIron": dict(
            base_color=hex_to_linear("#353D48"), metallic=0.80, roughness=0.32
        ),
        "StarterRingSteel": dict(
            base_color=hex_to_linear("#CDD5DE"), metallic=0.90, roughness=0.22
        ),
        "DiaphragmSpringGold": dict(
            base_color=hex_to_linear("#E48E2A"), metallic=0.88, roughness=0.24
        ),
        "ClutchCoverSteel": dict(
            base_color=hex_to_linear("#626E7D"), metallic=0.84, roughness=0.32
        ),
        "MainGearSteel": dict(
            base_color=hex_to_linear("#C5CFD9"), metallic=0.90, roughness=0.20
        ),
        "LayGearSteel": dict(
            base_color=hex_to_linear("#8294A8"), metallic=0.88, roughness=0.24
        ),
        "ShaftSteel": dict(
            base_color=hex_to_linear("#9DA8B6"), metallic=0.90, roughness=0.22
        ),
        "ShiftForkAlloy": dict(
            base_color=hex_to_linear("#D09840"), metallic=0.82, roughness=0.28
        ),
        "ReleaseForkRed": dict(
            base_color=hex_to_linear("#C83E2B"), metallic=0.22, roughness=0.34
        ),
        # Automatic transmission materials
        "ImpellerGoldBronze": dict(
            base_color=hex_to_linear("#DE9830"), metallic=0.88, roughness=0.22
        ),
        "TurbineAnodizedBlue": dict(
            base_color=hex_to_linear("#3B8CD4"), metallic=0.84, roughness=0.22
        ),
        "PlanetarySunBrass": dict(
            base_color=hex_to_linear("#ECB63C"), metallic=0.90, roughness=0.18
        ),
        "PlanetaryPlanetSteel": dict(
            base_color=hex_to_linear("#CFD8E2"), metallic=0.90, roughness=0.20
        ),
        "PlanetaryRingSteel": dict(
            base_color=hex_to_linear("#5B7088"), metallic=0.86, roughness=0.26
        ),
        "ClutchDrumSteel": dict(
            base_color=hex_to_linear("#738192"), metallic=0.86, roughness=0.28
        ),
        "ValveBodyAluminum": dict(
            base_color=hex_to_linear("#8290A0"), metallic=0.78, roughness=0.30
        ),
        "AtfFluidRed": dict(
            base_color=hex_to_linear("#B80D1E"), metallic=0.04, roughness=0.10,
            coat=0.90, coat_rough=0.03
        ),
        "ServoCopper": dict(
            base_color=hex_to_linear("#C66432"), metallic=0.86, roughness=0.28
        ),
        # Dedicated live C++ highlight materials (cloned independently per instance)
        "ClutchFriction_Active": dict(
            base_color=hex_to_linear("#945A32"), metallic=0.12, roughness=0.60
        ),
        "StatorFluid_Active": dict(
            base_color=hex_to_linear("#26B6E4"), metallic=0.62, roughness=0.22,
            emission=hex_to_linear("#1AC8FF"), emission_strength=0.30
        ),
    }

    # Dynamic per-cylinder combustion glows (non-zero orange-amber emissiveFactor so C++
    # `emissiveIntensity` modulation illuminates the combustion chamber immediately).
    if name.startswith("CombustionGlow_"):
        cfg = dict(
            base_color=hex_to_linear("#2A2E38"),
            metallic=0.0,
            roughness=0.50,
            emission=hex_to_linear("#FF6A14"),
            emission_strength=0.35,
        )
    elif name.startswith("SynchroBrass_"):
        cfg = dict(
            base_color=hex_to_linear("#E4AC38"),
            metallic=0.88,
            roughness=0.22,
        )
    elif name.startswith("ClutchBand_Active_"):
        cfg = dict(
            base_color=hex_to_linear("#CC6622"),
            metallic=0.42,
            roughness=0.36,
        )
    else:
        cfg = defs.get(name, dict(base_color=(0.6, 0.6, 0.6, 1.0), metallic=0.5, roughness=0.4))

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf is None:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    bsdf.inputs["Base Color"].default_value = cfg.get("base_color", (0.5, 0.5, 0.5, 1.0))
    bsdf.inputs["Metallic"].default_value = cfg.get("metallic", 0.0)
    bsdf.inputs["Roughness"].default_value = cfg.get("roughness", 0.45)
    bsdf.inputs["IOR"].default_value = cfg.get("ior", 1.45)
    bsdf.inputs["Alpha"].default_value = cfg.get("alpha", 1.0)

    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = cfg.get("coat", 0.0)
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = cfg.get("coat_rough", 0.08)
    if "Emission Color" in bsdf.inputs and "emission" in cfg:
        bsdf.inputs["Emission Color"].default_value = cfg["emission"]
    if "Emission Strength" in bsdf.inputs and "emission_strength" in cfg:
        bsdf.inputs["Emission Strength"].default_value = cfg["emission_strength"]

    return mat


def set_smooth(mesh, smooth=True):
    """Set per-polygon smooth shading cleanly in Blender 5.3."""
    n = len(mesh.polygons)
    if n > 0:
        mesh.polygons.foreach_set("use_smooth", [smooth] * n)
    mesh.update()


def assign_box_uv(mesh, scale=4.0):
    """Assign clean tri-planar box UVs so exported glTF meshes always carry valid UVs."""
    uv_layer = mesh.uv_layers.new(name="UVMap") if not mesh.uv_layers else mesh.uv_layers.active
    for poly in mesh.polygons:
        n = poly.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for li in poly.loop_indices:
            v = mesh.vertices[mesh.loops[li].vertex_index].co
            if az >= ax and az >= ay:
                uv = (v.x * scale, v.y * scale)
            elif ax >= ay:
                uv = (v.y * scale, v.z * scale)
            else:
                uv = (v.x * scale, v.z * scale)
            uv_layer.data[li].uv = uv


def create_mesh_object(name, bm, mat_names="ShaftSteel", col=None, parent=None,
                       smooth=True, edge_split_deg=34.0, location=(0.0, 0.0, 0.0),
                       rotation=(0.0, 0.0, 0.0), recalc_normals=True):
    """Finalize a BMesh into a Blender mesh object with crisp normals and UVs."""
    if recalc_normals and len(bm.faces) > 0:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(mesh, smooth=smooth)
    assign_box_uv(mesh)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = rotation

    if isinstance(mat_names, (list, tuple)):
        for mn in mat_names:
            mat = get_material(mn) if isinstance(mn, str) else mn
            obj.data.materials.append(mat)
    elif mat_names:
        mat = get_material(mat_names) if isinstance(mat_names, str) else mat_names
        obj.data.materials.append(mat)

    if col is not None:
        col.objects.link(obj)
    else:
        bpy.context.scene.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent

    if smooth and edge_split_deg is not None:
        mod = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
        mod.use_edge_angle = True
        mod.split_angle = math.radians(edge_split_deg)
        mod.use_edge_sharp = True

    return obj


# ---------------------------------------------------------------------------
# Basic Mechanical Primitives (centered or along any axis)
# ---------------------------------------------------------------------------

def make_box(name, size=(0.1, 0.1, 0.1), location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0),
             bevel=0.0, bevel_segs=2, mat_name="CastIronBlock", col=None, parent=None,
             edge_split_deg=35.0):
    """Create a beveled mechanical block primitive."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(
            bm, geom=list(bm.edges), offset=bevel, offset_type="OFFSET",
            segments=bevel_segs, profile=0.5, affect="EDGES", clamp_overlap=True
        )
    return create_mesh_object(
        name, bm, mat_names=mat_name, col=col, parent=parent,
        smooth=(bevel > 0.0), edge_split_deg=edge_split_deg,
        location=location, rotation=rotation
    )


def make_cylinder(name, radius=0.04, depth=0.10, segments=24, axis="Y",
                  radius2=None, location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0),
                  bevel=0.0, mat_name="ShaftSteel", col=None, parent=None,
                  edge_split_deg=34.0):
    """Create a solid cylinder or frustum aligned along X, Y, or Z."""
    bm = bmesh.new()
    r2 = radius if radius2 is None else radius2
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segments,
        radius1=radius, radius2=r2, depth=depth
    )
    if axis == "Y":
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi * 0.5, 3, "X"), verts=bm.verts)
    elif axis == "X":
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi * 0.5, 3, "Y"), verts=bm.verts)
    if bevel > 0.0:
        cap_edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > 0.6]
        if cap_edges:
            bmesh.ops.bevel(
                bm, geom=cap_edges, offset=bevel, offset_type="OFFSET",
                segments=1, profile=0.5, affect="EDGES", clamp_overlap=True
            )
    return create_mesh_object(
        name, bm, mat_names=mat_name, col=col, parent=parent,
        smooth=True, edge_split_deg=edge_split_deg,
        location=location, rotation=rotation
    )


def make_hollow_cylinder(name, r_outer=0.05, r_inner=0.035, depth=0.04, segments=28, axis="Y",
                         location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0),
                         mat_name="ShaftSteel", col=None, parent=None, edge_split_deg=34.0):
    """Create a closed watertight hollow ring/sleeve along X, Y, or Z."""
    bm = bmesh.new()
    half = depth * 0.5
    rings = []
    for z in (-half, +half):
        outer = []
        inner = []
        for i in range(segments):
            a = (2.0 * math.pi * i) / segments
            ca, sa = math.cos(a), math.sin(a)
            outer.append(bm.verts.new((r_outer * ca, r_outer * sa, z)))
            inner.append(bm.verts.new((r_inner * ca, r_inner * sa, z)))
        rings.append((outer, inner))

    o0, i0 = rings[0]
    o1, i1 = rings[1]
    for k in range(segments):
        kn = (k + 1) % segments
        bm.faces.new((o0[k], o0[kn], o1[kn], o1[k]))
        bm.faces.new((i0[kn], i0[k], i1[k], i1[kn]))
        bm.faces.new((o1[k], o1[kn], i1[kn], i1[k]))
        bm.faces.new((i0[k], i0[kn], o0[kn], o0[k]))

    if axis == "Y":
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi * 0.5, 3, "X"), verts=bm.verts)
    elif axis == "X":
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi * 0.5, 3, "Y"), verts=bm.verts)

    return create_mesh_object(
        name, bm, mat_names=mat_name, col=col, parent=parent,
        smooth=True, edge_split_deg=edge_split_deg,
        location=location, rotation=rotation
    )


def make_cutaway_shell(name, r_outer_front=0.14, r_inner_front=0.125,
                       r_outer_back=None, r_inner_back=None,
                       depth=0.18, arc_start_deg=68.0, arc_end_deg=292.0,
                       segments=28, axis="Y",
                       location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0),
                       mat_body="CastAluminumGearCase", mat_cut="CutawayRed",
                       col=None, parent=None, edge_split_deg=34.0,
                       paint_front_cap=False, paint_back_cap=False):
    """
    Create a thick-walled partial cylindrical or conical cutaway shell around `axis`
    (angles measured from +X toward +Z when axis='Y', or +X toward +Y when axis='Z').
    Material slot 0 = main housing body, material slot 1 = CutawayRed painted on both
    sliced longitudinal cross-section faces (and optionally axial cut faces).
    """
    bm = bmesh.new()
    ro_b = r_outer_front if r_outer_back is None else r_outer_back
    ri_b = r_inner_front if r_inner_back is None else r_inner_back
    half = depth * 0.5

    a0 = math.radians(arc_start_deg)
    a1 = math.radians(arc_end_deg)
    n = max(4, segments)

    # Build in native (X, Z) cross-section along Y (back=-half, front=+half)
    # so angle=0 is +X (toward camera), angle=90 is +Z (up), angle=180 is -X (back wall).
    outer_b, inner_b, outer_f, inner_f = [], [], [], []
    for k in range(n + 1):
        t = k / float(n)
        ang = a0 + (a1 - a0) * t
        ca, sa = math.cos(ang), math.sin(ang)
        if axis == "Y":
            outer_b.append(bm.verts.new((ro_b * ca, -half, ro_b * sa)))
            inner_b.append(bm.verts.new((ri_b * ca, -half, ri_b * sa)))
            outer_f.append(bm.verts.new((r_outer_front * ca, +half, r_outer_front * sa)))
            inner_f.append(bm.verts.new((r_inner_front * ca, +half, r_inner_front * sa)))
        else:
            # axis == "Z" (e.g., vertical cylinder liner: angle=0 is +X, angle=90 is +Y, angle=180 is -X)
            outer_b.append(bm.verts.new((ro_b * ca, ro_b * sa, -half)))
            inner_b.append(bm.verts.new((ri_b * ca, ri_b * sa, -half)))
            outer_f.append(bm.verts.new((r_outer_front * ca, r_outer_front * sa, +half)))
            inner_f.append(bm.verts.new((r_inner_front * ca, r_inner_front * sa, +half)))

    cut_faces = []
    for k in range(n):
        f_out = bm.faces.new((outer_b[k], outer_b[k + 1], outer_f[k + 1], outer_f[k]))
        f_in = bm.faces.new((inner_b[k + 1], inner_b[k], inner_f[k], inner_f[k + 1]))
        f_front = bm.faces.new((outer_f[k], outer_f[k + 1], inner_f[k + 1], inner_f[k]))
        f_back = bm.faces.new((inner_b[k], inner_b[k + 1], outer_b[k + 1], outer_b[k]))
        f_out.material_index = 0
        f_in.material_index = 0
        f_front.material_index = 1 if paint_front_cap else 0
        f_back.material_index = 1 if paint_back_cap else 0

    # Cutaway longitudinal end-caps (painted CutawayRed!)
    f_cut0 = bm.faces.new((inner_b[0], outer_b[0], outer_f[0], inner_f[0]))
    f_cut1 = bm.faces.new((outer_b[n], inner_b[n], inner_f[n], outer_f[n]))
    f_cut0.material_index = 1
    f_cut1.material_index = 1
    cut_faces.extend([f_cut0, f_cut1])

    mats = [mat_body, mat_cut] if mat_cut else [mat_body]
    if not mat_cut:
        for f in bm.faces:
            f.material_index = 0

    return create_mesh_object(
        name, bm, mat_names=mats, col=col, parent=parent,
        smooth=True, edge_split_deg=edge_split_deg,
        location=location, rotation=rotation
    )


def make_tube_along_points(name, points, radius=0.014, segments=12,
                           mat_name="IntakeAluminum", col=None, parent=None,
                           cap_ends=True, edge_split_deg=45.0):
    """Sweep a circular tube smoothly along a polyline of 3D Vector points."""
    pts = [Vector(p) for p in points]
    if len(pts) < 2:
        raise ValueError("Tube requires at least 2 points")

    bm = bmesh.new()
    rings = []
    prev_n = None
    for i, p in enumerate(pts):
        if i == 0:
            t = (pts[1] - pts[0]).normalized()
        elif i == len(pts) - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = (pts[i + 1] - pts[i - 1]).normalized()
        if t.length < 1e-6:
            t = Vector((0, 1, 0))

        if prev_n is None:
            ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
            n = (ref - t * ref.dot(t)).normalized()
        else:
            n = prev_n - t * prev_n.dot(t)
            if n.length < 1e-6:
                ref = Vector((1, 0, 0)) if abs(t.x) < 0.9 else Vector((0, 0, 1))
                n = (ref - t * ref.dot(t)).normalized()
            else:
                n.normalize()
        b = t.cross(n).normalized()
        prev_n = n

        ring = []
        for s in range(segments):
            ang = (2.0 * math.pi * s) / segments
            v = p + (n * math.cos(ang) + b * math.sin(ang)) * radius
            ring.append(bm.verts.new(v))
        rings.append(ring)

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segments):
            sn = (s + 1) % segments
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))

    if cap_ends:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])

    return create_mesh_object(
        name, bm, mat_names=mat_name, col=col, parent=parent,
        smooth=True, edge_split_deg=edge_split_deg
    )


def make_coil_spring(name, coil_radius=0.011, wire_radius=0.0028, length=0.030,
                     turns=4.5, segs_per_turn=10, wire_segs=6, axis="X",
                     location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0),
                     mat_name="BronzeBearing", col=None, parent=None):
    """Build a compact helical coil spring (e.g., clutch damper spring or valve spring)."""
    total_steps = max(12, int(turns * segs_per_turn))
    pts = []
    for i in range(total_steps + 1):
        u = i / float(total_steps)
        ang = u * turns * 2.0 * math.pi
        axial = (u - 0.5) * length
        c, s = math.cos(ang) * coil_radius, math.sin(ang) * coil_radius
        if axis == "Z":
            pts.append(Vector((c, s, axial)))
        elif axis == "Y":
            pts.append(Vector((c, axial, s)))
        else:
            pts.append(Vector((axial, c, s)))
    obj = make_tube_along_points(
        name, pts, radius=wire_radius, segments=wire_segs,
        mat_name=mat_name, col=col, parent=parent, cap_ends=True, edge_split_deg=50.0
    )
    obj.location = location
    obj.rotation_euler = rotation
    return obj


# ---------------------------------------------------------------------------
# True Involute / Helical Gear Builders (External & Internal)
# ---------------------------------------------------------------------------

def _external_gear_ring_points(n_teeth, pitch_radius, phase=0.0,
                               addendum_scale=0.92, dedendum_scale=1.12,
                               tooth_thickness_ratio=0.47):
    """
    Return 2D (x, z) contour points (4 per tooth: root_L, tip_L, tip_R, root_R)
    for a crisp involute-tapered external gear profile.
    """
    mod = (2.0 * pitch_radius) / float(n_teeth)
    r_tip = pitch_radius + addendum_scale * mod
    r_root = max(pitch_radius - dedendum_scale * mod, pitch_radius * 0.45)

    pitch_ang = (2.0 * math.pi) / float(n_teeth)
    # Tapered involute tooth flank angles around each tooth centerline
    h_root = pitch_ang * (0.33 * tooth_thickness_ratio / 0.47)
    h_tip = pitch_ang * (0.135 * tooth_thickness_ratio / 0.47)

    pts = []
    for k in range(n_teeth):
        tc = k * pitch_ang + phase
        pts.append((r_root * math.cos(tc - h_root), r_root * math.sin(tc - h_root)))
        pts.append((r_tip * math.cos(tc - h_tip), r_tip * math.sin(tc - h_tip)))
        pts.append((r_tip * math.cos(tc + h_tip), r_tip * math.sin(tc + h_tip)))
        pts.append((r_root * math.cos(tc + h_root), r_root * math.sin(tc + h_root)))
    return pts, r_root, r_tip


def make_helical_gear(name, n_teeth=20, pitch_radius=0.060, face_width=0.022,
                      bore_radius=0.018, helix_deg=18.0, phase=0.0,
                      recess_web=True, hub_width=None, dog_side=0,
                      location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0),
                      mat_name="MainGearSteel", dog_mat_name="BronzeBearing",
                      col=None, parent=None, edge_split_deg=34.0):
    """
    Build a watertight true-toothed external spur or helical gear rotating around Blender Y.
    - `helix_deg`: positive = right-hand helix, negative = left-hand helix (meshing pair uses
      opposite signs!), 0.0 = crisp straight-cut spur gear.
    - `recess_web`: carves a realistic machined recessed gear web between rim and central hub.
    - `dog_side`: +1 adds a chamfered synchronizer dog-clutch engagement ring on +Y face,
                  -1 on -Y face, 0 = none.
    """
    bm = bmesh.new()
    # Single clean axial twist slice keeps helical teeth razor-sharp with optimal tri count
    n_slices = 1
    total_twist = (face_width * math.tan(math.radians(helix_deg))) / max(pitch_radius, 1e-4)

    _, r_root, _ = _external_gear_ring_points(n_teeth, pitch_radius, phase=phase)
    # Build axial rings along Blender Y (-face_width/2 .. +face_width/2)
    outer_rings = []
    for s in range(n_slices + 1):
        u = s / float(n_slices)
        y = (u - 0.5) * face_width
        ang_shift = (u - 0.5) * total_twist
        pts_2d, _, _ = _external_gear_ring_points(n_teeth, pitch_radius, phase=phase + ang_shift)
        ring = [bm.verts.new((px, y, pz)) for (px, pz) in pts_2d]
        outer_rings.append(ring)

    n_pts = len(outer_rings[0])
    # Stitch outer involute tooth flanks across axial face width
    for s in range(n_slices):
        r0 = outer_rings[s]
        r1 = outer_rings[s + 1]
        for i in range(n_pts):
            inext = (i + 1) % n_pts
            f = bm.faces.new((r0[i], r0[inext], r1[inext], r1[i]))
            f.material_index = 0

    # Clean, efficient inner rim & bore rings (1 vertex per tooth on bore/web)
    r_rim_inner = max(bore_radius + 0.004, r_root - max(0.004, (r_root - bore_radius) * 0.24))
    do_recess = recess_web and (r_rim_inner - bore_radius > 0.014) and (face_width >= 0.018)
    web_recess = face_width * 0.20 if do_recess else 0.0

    def make_tooth_ring(radius, y_val, twist_shift):
        verts = []
        pitch_ang = (2.0 * math.pi) / float(n_teeth)
        for k in range(n_teeth):
            a = k * pitch_ang + phase + twist_shift
            verts.append(bm.verts.new((radius * math.cos(a), y_val, radius * math.sin(a))))
        return verts

    def cap_side(outer_r, y_face, twist_shift, is_front):
        # outer_r has 4 verts per tooth: [root_L, tip_L, tip_R, root_R]
        inner_target_r = r_rim_inner if do_recess else bore_radius
        inner_y = (y_face - web_recess if is_front else y_face + web_recess) if do_recess else y_face
        ring_in = make_tooth_ring(inner_target_r, inner_y, twist_shift)
        for k in range(n_teeth):
            o0 = outer_r[4 * k + 0]
            o1 = outer_r[4 * k + 1]
            o2 = outer_r[4 * k + 2]
            o3 = outer_r[4 * k + 3]
            o4 = outer_r[(4 * k + 4) % n_pts]
            r0_v = ring_in[k]
            r1_v = ring_in[(k + 1) % n_teeth]
            # Tooth face quad + root-to-inner triangle + valley quad
            faces_spec = [
                (o0, o1, o2, o3),
                (r0_v, o0, o3),
                (r0_v, o3, o4, r1_v),
            ]
            for q in faces_spec:
                f = bm.faces.new(q if is_front else tuple(reversed(q)))
                f.material_index = 0

        if do_recess:
            bore_ring = make_tooth_ring(bore_radius, y_face, twist_shift)
            for k in range(n_teeth):
                kn = (k + 1) % n_teeth
                q = (bore_ring[k], ring_in[k], ring_in[kn], bore_ring[kn])
                f = bm.faces.new(q if is_front else tuple(reversed(q)))
                f.material_index = 0
            return bore_ring
        return ring_in

    bore_back = cap_side(outer_rings[0], -face_width * 0.5, -0.5 * total_twist, is_front=False)
    bore_front = cap_side(outer_rings[-1], +face_width * 0.5, +0.5 * total_twist, is_front=True)

    # Stitch inner bore cylinder
    nb = len(bore_back)
    for i in range(nb):
        inext = (i + 1) % nb
        f = bm.faces.new((bore_back[inext], bore_back[i], bore_front[i], bore_front[inext]))
        f.material_index = 0

    mats = [mat_name]
    # Optional synchronizer dog-clutch collar & brass blocker cone facing the synchronizer sleeve
    if dog_side in (-1, 1):
        mats.append(dog_mat_name)
        r_dog = min(r_root * 0.78, max(bore_radius + 0.011, 0.030))
        y_base = dog_side * (face_width * 0.5)
        y_mid = y_base + dog_side * 0.008
        y_tip = y_base + dog_side * 0.014
        n_seg = 12
        rb0, rb1, rb2 = [], [], []
        for i in range(n_seg):
            a = (2.0 * math.pi * i) / n_seg
            ca, sa = math.cos(a), math.sin(a)
            rb0.append(bm.verts.new((r_dog * ca, y_base, r_dog * sa)))
            rb1.append(bm.verts.new((r_dog * 0.96 * ca, y_mid, r_dog * 0.96 * sa)))
            rb2.append(bm.verts.new((r_dog * 0.80 * ca, y_tip, r_dog * 0.80 * sa)))
        for i in range(n_seg):
            inext = (i + 1) % n_seg
            q1 = (rb0[i], rb0[inext], rb1[inext], rb1[i])
            q2 = (rb1[i], rb1[inext], rb2[inext], rb2[i])
            for q in (q1, q2):
                f = bm.faces.new(q if dog_side > 0 else tuple(reversed(q)))
                f.material_index = 1
        cap_f = bm.faces.new(rb2 if dog_side > 0 else list(reversed(rb2)))
        cap_f.material_index = 1

    return create_mesh_object(
        name, bm, mat_names=mats, col=col, parent=parent,
        smooth=True, edge_split_deg=edge_split_deg,
        location=location, rotation=rotation
    )


def make_internal_ring_gear_cutaway(name, n_teeth=42, pitch_radius=0.105,
                                    outer_radius=0.126, face_width=0.056,
                                    arc_start_deg=60.0, arc_end_deg=300.0,
                                    phase=0.0,
                                    location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0),
                                    mat_body="PlanetaryRingSteel", mat_cut="CutawayRed",
                                    col=None, parent=None, edge_split_deg=34.0):
    """
    Build a watertight cutaway internal-toothed planetary ring gear drum around Blender Y.
    Leaves the +X viewing window open between `arc_end_deg - 360` and `arc_start_deg` so
    the meshing brass sun gear and orbiting steel planet pinions remain completely visible.
    Cutaway cross-section faces receive `CutawayRed` (material slot 1).
    """
    bm = bmesh.new()
    mod = (2.0 * pitch_radius) / float(n_teeth)
    # Internal tooth tips protrude INWARD; roots sit slightly outside pitch_radius.
    r_tip = pitch_radius - 0.85 * mod
    r_root = pitch_radius + 1.15 * mod
    pitch_ang = (2.0 * math.pi) / float(n_teeth)
    h_root = pitch_ang * 0.34
    h_tip = pitch_ang * 0.14

    a_start = math.radians(arc_start_deg)
    a_end = math.radians(arc_end_deg)
    half = face_width * 0.5

    inner_pts = []
    outer_pts = []

    # Start cleanly on the cutaway boundary at a_start
    inner_pts.append((r_root * math.cos(a_start), r_root * math.sin(a_start)))
    outer_pts.append((outer_radius * math.cos(a_start), outer_radius * math.sin(a_start)))

    for k in range(n_teeth):
        tc = k * pitch_ang + phase
        while tc < a_start - pitch_ang:
            tc += 2.0 * math.pi
        if tc - h_root <= a_start + 0.005 or tc + h_root >= a_end - 0.005:
            continue
        ang_rad = [
            (tc - h_root, r_root),
            (tc - h_tip, r_tip),
            (tc + h_tip, r_tip),
            (tc + h_root, r_root),
        ]
        for ang, rad in ang_rad:
            inner_pts.append((rad * math.cos(ang), rad * math.sin(ang)))
            outer_pts.append((outer_radius * math.cos(ang), outer_radius * math.sin(ang)))

    # Close cleanly on the cutaway boundary at a_end
    inner_pts.append((r_root * math.cos(a_end), r_root * math.sin(a_end)))
    outer_pts.append((outer_radius * math.cos(a_end), outer_radius * math.sin(a_end)))

    n = len(inner_pts)
    in_b = [bm.verts.new((px, -half, pz)) for (px, pz) in inner_pts]
    in_f = [bm.verts.new((px, +half, pz)) for (px, pz) in inner_pts]
    out_b = [bm.verts.new((px, -half, pz)) for (px, pz) in outer_pts]
    out_f = [bm.verts.new((px, +half, pz)) for (px, pz) in outer_pts]

    for i in range(n - 1):
        # Outer cylindrical drum wall
        f1 = bm.faces.new((out_b[i], out_b[i + 1], out_f[i + 1], out_f[i]))
        # Inner involute tooth flanks & roots
        f2 = bm.faces.new((in_b[i + 1], in_b[i], in_f[i], in_f[i + 1]))
        # Front (+Y) and Back (-Y) annular gear faces
        f3 = bm.faces.new((out_f[i], out_f[i + 1], in_f[i + 1], in_f[i]))
        f4 = bm.faces.new((in_b[i], in_b[i + 1], out_b[i + 1], out_b[i]))
        for f in (f1, f2, f3, f4):
            f.material_index = 0

    # Painted CutawayRed machined cross-section end faces
    fc0 = bm.faces.new((in_b[0], out_b[0], out_f[0], in_f[0]))
    fc1 = bm.faces.new((out_b[-1], in_b[-1], in_f[-1], out_f[-1]))
    fc0.material_index = 1
    fc1.material_index = 1

    return create_mesh_object(
        name, bm, mat_names=[mat_body, mat_cut], col=col, parent=parent,
        smooth=True, edge_split_deg=edge_split_deg,
        location=location, rotation=rotation
    )


def make_splined_shaft(name, radius=0.017, length=0.40, spline_regions=(),
                       n_splines=12, location=(0.0, 0.0, 0.0),
                       mat_name="ShaftSteel", col=None, parent=None):
    """
    Build a longitudinal steel shaft along Blender Y with optional raised splined sections.
    `spline_regions`: sequence of `(y_start, y_end, r_spline_outer)` in local shaft Y.
    """
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=20,
        radius1=radius, radius2=radius, depth=length
    )
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi * 0.5, 3, "X"), verts=bm.verts)

    for (y0, y1, r_out) in spline_regions:
        yc = 0.5 * (y0 + y1)
        w = abs(y1 - y0)
        tooth_w = (2.0 * math.pi * radius / n_splines) * 0.42
        tooth_h = max(0.002, r_out - radius)
        for k in range(n_splines):
            a = (2.0 * math.pi * k) / n_splines
            ret = bmesh.ops.create_cube(bm, size=1.0)
            vs = ret["verts"]
            bmesh.ops.scale(bm, vec=Vector((tooth_h * 1.4, w, tooth_w)), verts=vs)
            bmesh.ops.translate(bm, vec=Vector((radius + tooth_h * 0.3, yc, 0.0)), verts=vs)
            bmesh.ops.rotate(bm, cent=(0, yc, 0), matrix=Matrix.Rotation(a, 3, "Y"), verts=vs)

    return create_mesh_object(
        name, bm, mat_names=mat_name, col=col, parent=parent,
        smooth=True, edge_split_deg=34.0, location=location
    )


def make_curved_vane_wheel(name, n_vanes=16, r_inner=0.052, r_outer=0.128,
                           depth=0.040, vane_thickness=0.0032, curve_angle_deg=26.0,
                           axial_curve=0.012, bowl_dir=1,
                           location=(0.0, 0.0, 0.0), mat_name="ImpellerGoldBronze",
                           col=None, parent=None):
    """
    Create a radial array of curved hydrodynamic vanes (for torque converter impeller,
    turbine, or stator) rotating around Blender Y.
    """
    bm = bmesh.new()
    n_rad = 4
    n_ax = 2
    curve_rad = math.radians(curve_angle_deg)

    for k in range(n_vanes):
        base_a = (2.0 * math.pi * k) / float(n_vanes)
        # Create a curved thin blade quad strip with thickness
        grid_pos = []
        grid_neg = []
        for ir in range(n_rad + 1):
            ur = ir / float(n_rad)
            r = r_inner + (r_outer - r_inner) * ur
            row_p, row_n = [], []
            for ia in range(n_ax + 1):
                ua = ia / float(n_ax)
                # Axial torus contour: curved gently toward bowl_dir
                y_off = (ua - 0.5) * depth + bowl_dir * axial_curve * (1.0 - 4.0 * (ur - 0.5) ** 2) * (0.5 - ua)
                # Curved blade pitch twist along both radius and axial flow
                a = base_a + curve_rad * (ur - 0.35) + bowl_dir * 0.24 * (ua - 0.5)
                tx = -math.sin(a) * (vane_thickness * 0.5)
                tz = math.cos(a) * (vane_thickness * 0.5)
                cx = r * math.cos(a)
                cz = r * math.sin(a)
                row_p.append(bm.verts.new((cx + tx, y_off, cz + tz)))
                row_n.append(bm.verts.new((cx - tx, y_off, cz - tz)))
            grid_pos.append(row_p)
            grid_neg.append(row_n)

        for ir in range(n_rad):
            for ia in range(n_ax):
                bm.faces.new((grid_pos[ir][ia], grid_pos[ir + 1][ia],
                              grid_pos[ir + 1][ia + 1], grid_pos[ir][ia + 1]))
                bm.faces.new((grid_neg[ir + 1][ia], grid_neg[ir][ia],
                              grid_neg[ir][ia + 1], grid_neg[ir + 1][ia + 1]))
        # Stitch outer/inner/front/back blade rims
        for ir in range(n_rad):
            bm.faces.new((grid_pos[ir][0], grid_neg[ir][0],
                          grid_neg[ir + 1][0], grid_pos[ir + 1][0]))
            bm.faces.new((grid_neg[ir][-1], grid_pos[ir][-1],
                          grid_pos[ir + 1][-1], grid_neg[ir + 1][-1]))
        for ia in range(n_ax):
            bm.faces.new((grid_neg[0][ia], grid_pos[0][ia],
                          grid_pos[0][ia + 1], grid_neg[0][ia + 1]))
            bm.faces.new((grid_pos[-1][ia], grid_neg[-1][ia],
                          grid_neg[-1][ia + 1], grid_pos[-1][ia + 1]))

    return create_mesh_object(
        name, bm, mat_names=mat_name, col=col, parent=parent,
        smooth=True, edge_split_deg=35.0, location=location
    )


# ---------------------------------------------------------------------------
# Export, Studio Setup, Save, and World-Space BVH & GLB Auditors
# ---------------------------------------------------------------------------

def compute_model_stats(skip_prefixes=("Studio_", "Showcase_", "Audit_")):
    """Return mesh count, vertex count, triangle count, and world-space bounding box."""
    deps = bpy.context.evaluated_depsgraph_get()
    n_meshes = 0
    n_verts = 0
    n_tris = 0
    min_pt = Vector((1e9, 1e9, 1e9))
    max_pt = Vector((-1e9, -1e9, -1e9))

    for obj in bpy.data.objects:
        if obj.type != "MESH" or obj.hide_render:
            continue
        if any(obj.name.startswith(p) for p in skip_prefixes):
            continue
        eo = obj.evaluated_get(deps)
        me = eo.to_mesh()
        if len(me.vertices) == 0:
            eo.to_mesh_clear()
            continue
        me.calc_loop_triangles()
        n_meshes += 1
        n_verts += len(me.vertices)
        n_tris += len(me.loop_triangles)
        mw = eo.matrix_world
        for v in me.vertices:
            wco = mw @ v.co
            min_pt.x = min(min_pt.x, wco.x)
            min_pt.y = min(min_pt.y, wco.y)
            min_pt.z = min(min_pt.z, wco.z)
            max_pt.x = max(max_pt.x, wco.x)
            max_pt.y = max(max_pt.y, wco.y)
            max_pt.z = max(max_pt.z, wco.z)
        eo.to_mesh_clear()

    return {
        "meshes": n_meshes,
        "verts": n_verts,
        "tris": n_tris,
        "bbox_min": min_pt,
        "bbox_max": max_pt,
        "size": max_pt - min_pt,
    }


def run_world_space_bvh_audit(model_label="Model", threshold=0.010,
                              allowed_detached_prefixes=("Glow_",)):
    """
    Audit every non-studio mesh in world space using BVH overlap and nearest-surface
    distances. Returns `(floating_list, connected_components, stats_dict)`.
    """
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    objs = []
    for o in bpy.data.objects:
        if o.type != "MESH" or o.hide_render:
            continue
        if o.name.startswith(("Studio_", "Audit_", "Showcase_")):
            continue
        objs.append(o)

    bboxes = {}
    bvhs = {}
    for o in objs:
        eo = o.evaluated_get(deps)
        me = eo.to_mesh()
        if len(me.vertices) == 0:
            eo.to_mesh_clear()
            continue
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.transform(eo.matrix_world)
        eo.to_mesh_clear()
        xs = [v.co.x for v in bm.verts]
        ys = [v.co.y for v in bm.verts]
        zs = [v.co.z for v in bm.verts]
        bboxes[o.name] = (Vector((min(xs), min(ys), min(zs))), Vector((max(xs), max(ys), max(zs))))
        bvhs[o.name] = BVHTree.FromBMesh(bm)
        bm.free()

    names = list(bvhs.keys())
    adj = {n: set() for n in names}
    min_dists = {n: 999.0 for n in names}
    margin = threshold * 2.5

    for i in range(len(names)):
        na = names[i]
        bmin_a, bmax_a = bboxes[na]
        bvh_a = bvhs[na]
        for j in range(i + 1, len(names)):
            nb = names[j]
            bmin_b, bmax_b = bboxes[nb]
            if (bmax_a.x + margin < bmin_b.x or bmin_a.x - margin > bmax_b.x or
                bmax_a.y + margin < bmin_b.y or bmin_a.y - margin > bmax_b.y or
                bmax_a.z + margin < bmin_b.z or bmin_a.z - margin > bmax_b.z):
                continue
            if bvh_a.overlap(bvhs[nb]):
                adj[na].add(nb)
                adj[nb].add(na)
                min_dists[na] = 0.0
                min_dists[nb] = 0.0
                continue
            d = 999.0
            ca = 0.5 * (bmin_a + bmax_a)
            cb = 0.5 * (bmin_b + bmax_b)
            cm = 0.5 * (
                Vector((max(bmin_a.x, bmin_b.x), max(bmin_a.y, bmin_b.y), max(bmin_a.z, bmin_b.z))) +
                Vector((min(bmax_a.x, bmax_b.x), min(bmax_a.y, bmax_b.y), min(bmax_a.z, bmax_b.z)))
            )
            for seed in (ca, cb, cm):
                h1 = bvhs[nb].find_nearest(seed)
                if h1[0] is not None:
                    h2 = bvh_a.find_nearest(h1[0])
                    if h2[0] is not None:
                        d = min(d, (h1[0] - h2[0]).length)
                h3 = bvh_a.find_nearest(seed)
                if h3[0] is not None:
                    h4 = bvhs[nb].find_nearest(h3[0])
                    if h4[0] is not None:
                        d = min(d, (h3[0] - h4[0]).length)
            if d < min_dists[na]:
                min_dists[na] = d
            if d < min_dists[nb]:
                min_dists[nb] = d
            if d <= threshold:
                adj[na].add(nb)
                adj[nb].add(na)

    floating = []
    for na in names:
        if any(na.startswith(p) for p in allowed_detached_prefixes):
            continue
        if not adj[na]:
            floating.append((na, min_dists[na], bboxes[na]))

    visited = set()
    components = []
    for n in names:
        if n in visited:
            continue
        comp = []
        q = deque([n])
        visited.add(n)
        while q:
            cur = q.popleft()
            comp.append(cur)
            for nb in adj[cur]:
                if nb not in visited:
                    visited.add(nb)
                    q.append(nb)
        components.append(comp)
    components.sort(key=lambda c: -len(c))

    stats = compute_model_stats()
    print(f"\n========== BVH AUDIT: {model_label} ({len(names)} meshes, {stats['tris']:,} tris) ==========")
    print(f"  Bounds: X=[{stats['bbox_min'].x:+.3f}, {stats['bbox_max'].x:+.3f}] "
          f"Y=[{stats['bbox_min'].y:+.3f}, {stats['bbox_max'].y:+.3f}] "
          f"Z=[{stats['bbox_min'].z:+.3f}, {stats['bbox_max'].z:+.3f}] "
          f"(W={stats['size'].x:.2f}m, L={stats['size'].y:.2f}m, H={stats['size'].z:.2f}m)")
    if not floating:
        print(f"  [PASS] 0 unintended floating parts (connected within {threshold*1000:.0f} mm).")
    else:
        floating.sort(key=lambda t: -t[1])
        print(f"  [FAIL] {len(floating)} floating parts detected:")
        for na, d, (b0, b1) in floating[:30]:
            c = 0.5 * (b0 + b1)
            print(f"    - {na:40s} dist={d*1000:5.1f} mm  center=({c.x:+.3f}, {c.y:+.3f}, {c.z:+.3f})")
    print(f"  Connected components: {len(components)} (sizes: {[len(c) for c in components[:10]]})")
    if len(components) > 1:
        for idx, comp in enumerate(components[1:10], start=2):
            print(f"    Island #{idx} ({len(comp)} meshes): {', '.join(comp[:6])}")
    print("=" * 72 + "\n")
    return floating, components, stats


def parse_glb_json(glb_path):
    """Read and return the parsed glTF JSON chunk from a binary `.glb` file."""
    with open(glb_path, "rb") as f:
        header = f.read(12)
        magic, version, _length = struct.unpack("<4sII", header)
        if magic != b"glTF" or version != 2:
            raise ValueError(f"Invalid GLB header in {glb_path}")
        chunk_len, chunk_type = struct.unpack("<I4s", f.read(8))
        if chunk_type != b"JSON":
            raise ValueError(f"Expected JSON chunk first in {glb_path}")
        return json.loads(f.read(chunk_len).decode("utf-8"))


def export_clean_glb(glb_filename):
    """Export only the drivetrain model hierarchy (before adding studio lights/backdrop)."""
    os.makedirs(EXPORT_DIR, exist_ok=True)
    glb_path = os.path.join(EXPORT_DIR, glb_filename)
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
    )
    print(f"[EXPORT] GLB: {glb_path} ({os.path.getsize(glb_path) / 1024.0:.1f} KB)")
    return glb_path


def setup_studio(cam_loc=(1.55, -0.95, 0.68), cam_tgt=(0.0, -0.05, 0.08), fov_deg=34.0):
    """
    Attach a museum-grade dark-navy educational studio environment matching the C++
    DrivetrainView PiP aesthetic (`#0E141E` backdrop, warm +X key light illuminating
    all open cutaway internals, cool blue rim light defining silhouettes).
    """
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.10

    # Deep slate-navy studio backdrop echoing DrivetrainView's 0x0E141E PiP window
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = hex_to_linear("#0B111A")
    ramp.color_ramp.elements[1].position = 0.55
    ramp.color_ramp.elements[1].color = hex_to_linear("#162130")
    e2 = ramp.color_ramp.elements.new(0.95)
    e2.color = hex_to_linear("#26384E")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.15
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    col_st = get_or_create_collection("00_Studio_Lighting_Cameras")

    def add_area(name, loc, tgt, energy, sx, sy, rgb=(1.0, 1.0, 1.0)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.shape = "RECTANGLE"
        ld.size = sx
        ld.size_y = sy
        ld.color = rgb
        lo = bpy.data.objects.new(name, ld)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(tgt) - lo.location).to_track_quat("-Z", "Y").to_euler()
        col_st.objects.link(lo)
        return lo

    tgt = Vector(cam_tgt)
    # Warm key from +X/+Z/-Y (same side as PiP camera so every open cutaway recess catches crisp speculars)
    add_area("Studio_KeyCutaway",   ( 2.20, -1.20,  1.65), tgt, 165.0, 1.8, 1.4, (1.00, 0.96, 0.90))
    # Soft front-right fill into the engine cylinders & timing side
    add_area("Studio_FillEngine",   ( 1.90,  1.45,  1.10), tgt,  95.0, 1.5, 1.2, (0.92, 0.96, 1.00))
    # Overhead specular strip highlighting machined shafts, camshaft & gear teeth
    add_area("Studio_TopStrip",     ( 0.35, -0.05,  2.30), tgt,  90.0, 0.9, 2.2, (0.98, 0.99, 1.00))
    # Cool steel-blue rim from -X/+Y to separate cast housing from dark backdrop
    add_area("Studio_RimCool",      (-2.10,  1.10,  1.15), tgt, 130.0, 1.8, 1.4, (0.55, 0.78, 1.00))
    # Low bounce fill illuminating layshaft gears, oil pan & valve body labyrinth
    add_area("Studio_UnderFill",    ( 1.45, -0.75, -1.10), tgt,  55.0, 1.6, 1.2, (0.85, 0.92, 1.00))

    cd = bpy.data.cameras.new("Studio_PiP_Cam")
    cd.type = "PERSP"
    # Match vertical FOV = 34 deg (`perspectiveCamera(34.0, ...)` in drivetrainview.h)
    cd.sensor_fit = "VERTICAL"
    cd.sensor_height = 24.0
    cd.lens = 12.0 / math.tan(math.radians(fov_deg * 0.5))
    cd.clip_start = 0.02
    cd.clip_end = 40.0
    cam = bpy.data.objects.new("Studio_PiP_Cam", cd)
    cam.location = Vector(cam_loc)
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    col_st.objects.link(cam)
    scene.camera = cam
    return cam


def save_blend(blend_filename):
    """Save the `.blend` file cleanly."""
    blend_path = os.path.join(BASE_DIR, blend_filename)
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"[SAVED] Blend: {blend_path} ({os.path.getsize(blend_path) / 1024.0:.1f} KB)")
    return blend_path
