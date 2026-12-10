# SPDX-License-Identifier: AGPL-3.0-only
# -*- coding: utf-8 -*-
"""
Anatomically sculpted European human base-body builder, PBR material library,
articulated rig hierarchy helpers, and studio/export utilities for Blender 5.3+.

Coordinate convention (strictly aligned with driving-simulator glTF Y-up export):
  Blender +X -> glTF +X (person's RIGHT side)
  Blender -X -> glTF -X (person's LEFT side)
  Blender +Y -> glTF -Z (FORWARD: face, chest, knees, toes)
  Blender -Y -> glTF +Z (BACK: occiput, spine, glutes, calves, heels)
  Blender +Z -> glTF +Y (UP, shoe soles resting cleanly at Z = 0.000 m)
"""

from dataclasses import dataclass
import math
import os
from collections import deque

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
EXPORT_DIR = os.path.join(BASE_DIR, "export")
RENDER_DIR = os.path.join(BASE_DIR, "renders")


# ---------------------------------------------------------------------------
# Color & scene helpers
# ---------------------------------------------------------------------------

def srgb_to_linear(c):
    """Convert a single sRGB channel [0, 1] to linear light space."""
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def hex_to_linear(hex_str, alpha=1.0):
    """Convert '#RRGGBB' hex string to Blender linear RGBA tuple."""
    h = hex_str.lstrip("#")
    r = srgb_to_linear(int(h[0:2], 16) / 255.0)
    g = srgb_to_linear(int(h[2:4], 16) / 255.0)
    b = srgb_to_linear(int(h[4:6], 16) / 255.0)
    return (r, g, b, alpha)


def reset_scene():
    """Start from an empty Blender scene with all orphan data blocks removed."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for collection in (
        bpy.data.objects,
        bpy.data.meshes,
        bpy.data.materials,
        bpy.data.images,
        bpy.data.lights,
        bpy.data.cameras,
        bpy.data.worlds,
    ):
        for item in list(collection):
            collection.remove(item, do_unlink=True)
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
               col=None, parent=None, size=0.08):
    """Create a named Empty pivot node for the articulated rig hierarchy."""
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type = "ARROWS"
    emp.empty_display_size = size
    emp.location = Vector(location)
    emp.rotation_euler = Euler(rotation, "XYZ")
    if col is not None:
        col.objects.link(emp)
    else:
        bpy.context.scene.collection.objects.link(emp)
    if parent is not None:
        emp.parent = parent
    return emp


def _set_input(bsdf, name, value):
    """Safely assign a Principled BSDF input socket across Blender versions."""
    if name in bsdf.inputs:
        bsdf.inputs[name].default_value = value


def _build_iris_image(name="tex_european_iris", iris_hex="#4A6E8A", size=128):
    """Generate and pack a realistic radial European iris + dark pupil texture."""
    key = f"{name}_{iris_hex.lstrip('#')}"
    if key in bpy.data.images:
        return bpy.data.images[key]
    h = iris_hex.lstrip("#")
    base_rgb = np.array([int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)], dtype=np.float32)

    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    u = (xx / (size - 1.0)) * 2.0 - 1.0
    v = (yy / (size - 1.0)) * 2.0 - 1.0
    r = np.sqrt(u * u + v * v)
    ang = np.arctan2(v, u)

    fibers = (
        0.5
        + 0.25 * np.sin(ang * 24.0 + r * 6.0)
        + 0.15 * np.sin(ang * 47.0 - r * 9.0)
        + 0.10 * np.cos(ang * 13.0)
    )
    rgba = np.zeros((size, size, 4), dtype=np.float32)
    rgba[:, :, 3] = 1.0

    col_r = base_rgb[0] * (0.72 + 0.45 * fibers)
    col_g = base_rgb[1] * (0.74 + 0.42 * fibers)
    col_b = base_rgb[2] * (0.78 + 0.38 * fibers)

    coll = np.exp(-((r - 0.44) / 0.12) ** 2) * 0.26
    col_r = col_r * (1.0 - coll) + 172.0 * coll
    col_g = col_g * (1.0 - coll) + 132.0 * coll
    col_b = col_b * (1.0 - coll) + 80.0 * coll

    limbal = np.clip((r - 0.72) / 0.26, 0.0, 1.0)
    factor = 1.0 - 0.75 * limbal
    col_r *= factor
    col_g *= factor
    col_b *= factor

    pupil = np.clip((0.38 - r) / 0.05, 0.0, 1.0)
    col_r = col_r * (1.0 - pupil) + 10.0 * pupil
    col_g = col_g * (1.0 - pupil) + 10.0 * pupil
    col_b = col_b * (1.0 - pupil) + 12.0 * pupil

    rgba[:, :, 0] = np.clip(col_r / 255.0, 0.0, 1.0)
    rgba[:, :, 1] = np.clip(col_g / 255.0, 0.0, 1.0)
    rgba[:, :, 2] = np.clip(col_b / 255.0, 0.0, 1.0)

    img = bpy.data.images.new(name=key, width=size, height=size, alpha=True)
    img.pixels.foreach_set(np.flipud(rgba).ravel())
    img.pack()
    return img


def make_pbr_material(name, hex_color, roughness=0.55, metallic=0.0,
                      coat=0.0, coat_rough=0.12, sheen=0.0,
                      subsurface=0.0, iris_tex_hex=None):
    """Create (or update) a named PBR Principled BSDF material."""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (0, 0)
    out.location = (300, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    _set_input(bsdf, "Base Color", hex_to_linear(hex_color))
    _set_input(bsdf, "Metallic", metallic)
    _set_input(bsdf, "Roughness", roughness)
    _set_input(bsdf, "Coat Weight", coat)
    _set_input(bsdf, "Coat Roughness", coat_rough)
    _set_input(bsdf, "Sheen Weight", sheen)
    if subsurface > 0.0:
        _set_input(bsdf, "Subsurface Weight", subsurface)
        _set_input(bsdf, "Subsurface Scale", 0.008)
        _set_input(bsdf, "Subsurface Radius", (1.0, 0.35, 0.20))

    if iris_tex_hex is not None:
        img = _build_iris_image(iris_hex=iris_tex_hex)
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        tex.location = (-320, 0)
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    return mat


def create_human_materials(palette):
    """
    Create the exact required tagged materials for a human character:
      Recolorable: Skin, Hair, Top, Bottom, Shoes, Accessory
      Detail:      EyeWhite, EyeIris, Lips, ShoeSole, MetalTrim
    """
    mats = {}
    mats["Skin"] = make_pbr_material(
        "Skin", palette.get("Skin", "#DFB396"),
        roughness=0.58, metallic=0.0, sheen=0.08, subsurface=0.14
    )
    mats["Hair"] = make_pbr_material(
        "Hair", palette.get("Hair", "#4B3423"),
        roughness=0.46, metallic=0.0, sheen=0.22, coat=0.06, coat_rough=0.35
    )
    mats["Top"] = make_pbr_material(
        "Top", palette.get("Top", "#3C556E"),
        roughness=palette.get("Top_rough", 0.78), metallic=0.0, sheen=0.28
    )
    mats["Bottom"] = make_pbr_material(
        "Bottom", palette.get("Bottom", "#2F3D50"),
        roughness=palette.get("Bottom_rough", 0.80), metallic=0.0, sheen=0.22
    )
    mats["Shoes"] = make_pbr_material(
        "Shoes", palette.get("Shoes", "#3B2C24"),
        roughness=palette.get("Shoes_rough", 0.42), metallic=0.0,
        coat=0.18, coat_rough=0.22
    )
    mats["Accessory"] = make_pbr_material(
        "Accessory", palette.get("Accessory", "#B8A996"),
        roughness=palette.get("Accessory_rough", 0.72), metallic=0.0, sheen=0.25
    )
    mats["EyeWhite"] = make_pbr_material(
        "EyeWhite", "#F0ECE6", roughness=0.14, metallic=0.0, coat=0.65, coat_rough=0.05
    )
    mats["EyeIris"] = make_pbr_material(
        "EyeIris", palette.get("EyeIris", "#466B8A"),
        roughness=0.08, metallic=0.0, coat=0.90, coat_rough=0.03,
        iris_tex_hex=palette.get("EyeIris", "#466B8A")
    )
    mats["Lips"] = make_pbr_material(
        "Lips", palette.get("Lips", "#BE7B6F"),
        roughness=0.42, metallic=0.0, coat=0.14, coat_rough=0.26, subsurface=0.10
    )
    mats["ShoeSole"] = make_pbr_material(
        "ShoeSole", palette.get("ShoeSole", "#24262A"),
        roughness=0.68, metallic=0.0
    )
    mats["MetalTrim"] = make_pbr_material(
        "MetalTrim", palette.get("MetalTrim", "#C8CFD6"),
        roughness=palette.get("MetalTrim_rough", 0.24),
        metallic=palette.get("MetalTrim_metal", 0.86),
        coat=0.20, coat_rough=0.08
    )
    return mats


# ---------------------------------------------------------------------------
# Mesh creation & anatomical lofting engine (ALWAYS ascending Z!)
# ---------------------------------------------------------------------------

def finish_mesh_object(name, bm, mat, col, parent=None, location=(0.0, 0.0, 0.0),
                       smooth=True, mat_list=None):
    """Convert a BMesh into a clean Blender Mesh Object with recalculated normals."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()

    if mat_list is not None:
        for m in mat_list:
            me.materials.append(m)
    elif mat is not None:
        me.materials.append(mat)

    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))

    obj = bpy.data.objects.new(name, me)
    obj.location = Vector(location)
    col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _sample_ring_point(theta, rx, ry, cx, cy, z, harmonics=None):
    """
    Evaluate a sculpted anatomical cross-section point at angle theta.
    theta = 0 is +Y (front), +pi/2 is +X (right), -pi/2 is -X (left), pi is -Y (back).
    """
    sin_t = math.sin(theta)
    cos_t = math.cos(theta)
    r_mod = 1.0
    y_shift = 0.0

    if harmonics:
        sq = harmonics.get("sq", 0.0)
        if sq != 0.0:
            r_mod += sq * math.cos(4.0 * theta)

        chest = harmonics.get("chest_lobes", 0.0)
        if chest != 0.0 and cos_t > 0.0:
            lobe = math.exp(-((abs(theta) - 0.56) / 0.38) ** 2)
            y_shift += chest * lobe
            valley = math.exp(-(theta / 0.22) ** 2)
            y_shift -= chest * 0.26 * valley

        bust = harmonics.get("bust_lobes", 0.0)
        if bust != 0.0 and cos_t > 0.0:
            lobe = math.exp(-((abs(theta) - 0.52) / 0.34) ** 2)
            y_shift += bust * lobe
            valley = math.exp(-(theta / 0.20) ** 2)
            y_shift -= bust * 0.35 * valley

        glute = harmonics.get("glute_lobes", 0.0)
        if glute != 0.0 and cos_t < 0.0:
            back_ang = math.pi - abs(theta)
            lobe = math.exp(-((back_ang - 0.55) / 0.38) ** 2)
            y_shift -= glute * lobe
            cleft = math.exp(-(back_ang / 0.16) ** 2)
            y_shift += glute * 0.42 * cleft

        spine = harmonics.get("spine_groove", 0.0)
        if spine != 0.0 and cos_t < 0.0:
            back_ang = math.pi - abs(theta)
            groove = math.exp(-(back_ang / 0.20) ** 2)
            y_shift += spine * groove

        clav = harmonics.get("clavicle", 0.0)
        if clav != 0.0 and cos_t > 0.0:
            ridge = math.exp(-((abs(theta) - 0.65) / 0.42) ** 2)
            y_shift += clav * ridge

        belly = harmonics.get("belly", 0.0)
        if belly != 0.0 and cos_t > 0.0:
            y_shift += belly * (cos_t ** 1.6)

        front_scale = harmonics.get("front_y_scale", 1.0)
        back_scale = harmonics.get("back_y_scale", 1.0)
        ry_eff = ry * (front_scale if cos_t >= 0.0 else back_scale)
    else:
        ry_eff = ry

    x = cx + rx * r_mod * sin_t
    y = cy + ry_eff * r_mod * cos_t + y_shift
    return Vector((x, y, z))


def build_loft_bmesh(sections, n_seg=20, cap_bottom=True, cap_top=True,
                     cap_round_bottom=0.0, cap_round_top=0.0,
                     uv_scale_v=1.0, offset=0.0, offset_fn=None):
    """
    Build a smooth closed or open lofted anatomical BMesh from cross-sections.
    Sections are ALWAYS sorted strictly ascending by Z so bottom/top dome caps
    bulge cleanly outward away from the mesh interior with flawless normals.
    """
    sections = sorted(sections, key=lambda s: s["z"])
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    rings = []

    n_sec = len(sections)
    for si, sec in enumerate(sections):
        z = sec["z"]
        cx = sec.get("cx", 0.0)
        cy = sec.get("cy", 0.0)
        rx = sec["rx"]
        ry = sec["ry"]
        harm = sec.get("h", None)

        ring = []
        for k in range(n_seg):
            theta = (2.0 * math.pi * k) / n_seg
            if theta > math.pi:
                theta -= 2.0 * math.pi
            off = offset if offset_fn is None else offset_fn(si, z, theta, sec)
            pt = _sample_ring_point(theta, max(0.0015, rx + off), max(0.0015, ry + off),
                                    cx, cy, z, harm)
            ring.append(bm.verts.new(pt))
        rings.append(ring)

    # Quad bands
    for si in range(n_sec - 1):
        r0 = rings[si]
        r1 = rings[si + 1]
        v0_uv = (si / max(1, n_sec - 1)) * uv_scale_v
        v1_uv = ((si + 1) / max(1, n_sec - 1)) * uv_scale_v
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
            u0 = k / n_seg
            u1 = (k + 1) / n_seg
            for loop, uv in zip(f.loops, ((u0, v0_uv), (u1, v0_uv), (u1, v1_uv), (u0, v1_uv))):
                loop[uv_layer].uv = uv

    # Bottom dome cap (always at lowest Z, bulging smoothly downward in -Z)
    if cap_bottom:
        s0 = sections[0]
        cx0, cy0, z0 = s0.get("cx", 0.0), s0.get("cy", 0.0), s0["z"]
        if cap_round_bottom > 0.0:
            prev_ring = rings[0]
            for fr, fz in ((0.76, 0.56), (0.40, 0.88)):
                sub = []
                for k in range(n_seg):
                    p0 = rings[0][k].co
                    sub.append(bm.verts.new((
                        cx0 + (p0.x - cx0) * fr,
                        cy0 + (p0.y - cy0) * fr,
                        z0 - cap_round_bottom * fz,
                    )))
                for k in range(n_seg):
                    kn = (k + 1) % n_seg
                    bm.faces.new((sub[k], sub[kn], prev_ring[kn], prev_ring[k]))
                prev_ring = sub
            pole = bm.verts.new((cx0, cy0, z0 - cap_round_bottom))
            for k in range(n_seg):
                kn = (k + 1) % n_seg
                bm.faces.new((pole, prev_ring[kn], prev_ring[k]))
        else:
            pole = bm.verts.new((cx0, cy0, z0))
            for k in range(n_seg):
                kn = (k + 1) % n_seg
                bm.faces.new((pole, rings[0][kn], rings[0][k]))

    # Top dome cap (always at highest Z, bulging smoothly upward in +Z)
    if cap_top:
        s1 = sections[-1]
        cx1, cy1, z1 = s1.get("cx", 0.0), s1.get("cy", 0.0), s1["z"]
        if cap_round_top > 0.0:
            prev_ring = rings[-1]
            for fr, fz in ((0.76, 0.56), (0.40, 0.88)):
                sub = []
                for k in range(n_seg):
                    p0 = rings[-1][k].co
                    sub.append(bm.verts.new((
                        cx1 + (p0.x - cx1) * fr,
                        cy1 + (p0.y - cy1) * fr,
                        z1 + cap_round_top * fz,
                    )))
                for k in range(n_seg):
                    kn = (k + 1) % n_seg
                    bm.faces.new((prev_ring[k], prev_ring[kn], sub[kn], sub[k]))
                prev_ring = sub
            pole = bm.verts.new((cx1, cy1, z1 + cap_round_top))
            for k in range(n_seg):
                kn = (k + 1) % n_seg
                bm.faces.new((prev_ring[k], prev_ring[kn], pole))
        else:
            pole = bm.verts.new((cx1, cy1, z1))
            for k in range(n_seg):
                kn = (k + 1) % n_seg
                bm.faces.new((rings[-1][k], rings[-1][kn], pole))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def add_thick_tube_wall(bm_outer, sections, n_seg=20, thickness=0.005,
                        offset=0.0, offset_fn=None, close_bottom=True, close_top=True):
    """
    Build a thin-walled garment shell with clean rolled-inward thickness rims at open hems,
    necklines, and cuffs. Sections are ALWAYS sorted strictly ascending by Z.
    """
    sections = sorted(sections, key=lambda s: s["z"])
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    outer_rings = []
    n_sec = len(sections)

    for si, sec in enumerate(sections):
        z = sec["z"]
        cx = sec.get("cx", 0.0)
        cy = sec.get("cy", 0.0)
        rx = sec["rx"]
        ry = sec["ry"]
        harm = sec.get("h", None)
        ring = []
        for k in range(n_seg):
            theta = (2.0 * math.pi * k) / n_seg
            if theta > math.pi:
                theta -= 2.0 * math.pi
            off = offset if offset_fn is None else offset_fn(si, z, theta, sec)
            pt = _sample_ring_point(theta, max(0.002, rx + off), max(0.002, ry + off),
                                    cx, cy, z, harm)
            ring.append(bm.verts.new(pt))
        outer_rings.append(ring)

    # Outer wall quads
    for si in range(n_sec - 1):
        r0 = outer_rings[si]
        r1 = outer_rings[si + 1]
        v0 = si / max(1, n_sec - 1)
        v1 = (si + 1) / max(1, n_sec - 1)
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
            u0 = k / n_seg
            u1 = (k + 1) / n_seg
            for loop, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                loop[uv_layer].uv = uv

    # Rolled bottom hem lip (turns inward & gently upward inside the garment)
    if close_bottom:
        s0 = sections[0]
        cx0, cy0, z0 = s0.get("cx", 0.0), s0.get("cy", 0.0), s0["z"]
        dz_up = min(0.020, max(0.008, (sections[1]["z"] - z0) * 0.45))
        in_ring0 = []
        in_ring1 = []
        for k in range(n_seg):
            p = outer_rings[0][k].co
            rad = Vector((p.x - cx0, p.y - cy0, 0.0))
            rl = rad.length
            d = rad / rl if rl > 1e-5 else Vector((1.0, 0.0, 0.0))
            in_ring0.append(bm.verts.new((p.x - d.x * thickness, p.y - d.y * thickness, z0 + 0.001)))
            in_ring1.append(bm.verts.new((p.x - d.x * (thickness * 1.25), p.y - d.y * (thickness * 1.25),
                                          z0 + dz_up)))
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            bm.faces.new((outer_rings[0][kn], outer_rings[0][k], in_ring0[k], in_ring0[kn]))
            bm.faces.new((in_ring0[kn], in_ring0[k], in_ring1[k], in_ring1[kn]))

    # Rolled top collar / waistband lip (turns inward & gently downward inside the garment)
    if close_top:
        s1 = sections[-1]
        cx1, cy1, z1 = s1.get("cx", 0.0), s1.get("cy", 0.0), s1["z"]
        dz_dn = min(0.018, max(0.008, (z1 - sections[-2]["z"]) * 0.45))
        in_top0 = []
        in_top1 = []
        for k in range(n_seg):
            p = outer_rings[-1][k].co
            rad = Vector((p.x - cx1, p.y - cy1, 0.0))
            rl = rad.length
            d = rad / rl if rl > 1e-5 else Vector((1.0, 0.0, 0.0))
            in_top0.append(bm.verts.new((p.x - d.x * thickness, p.y - d.y * thickness, z1 - 0.001)))
            in_top1.append(bm.verts.new((p.x - d.x * (thickness * 1.25), p.y - d.y * (thickness * 1.25),
                                         z1 - dz_dn)))
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            bm.faces.new((outer_rings[-1][k], outer_rings[-1][kn], in_top0[kn], in_top0[k]))
            bm.faces.new((in_top0[k], in_top0[kn], in_top1[kn], in_top1[k]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


# ---------------------------------------------------------------------------
# Anthropometric profiles for the 4 European base bodies
# ---------------------------------------------------------------------------

@dataclass
class BodyProfile:
    """Anthropometric dimensions and sculpted anatomical parameters."""
    kind: str
    height: float
    pelvis_z: float
    hip_x: float
    thigh_len: float
    shin_len: float
    shoulder_x: float
    shoulder_z: float
    shoulder_y: float
    head_z: float
    head_y: float
    upper_arm_len: float
    forearm_len: float
    grip_y: float
    elbow_out: float
    hip_rx: float
    hip_ry: float
    waist_rx: float
    waist_ry: float
    chest_rx: float
    chest_ry: float
    shoulder_rx: float
    shoulder_ry: float
    neck_rx: float
    neck_ry: float
    chest_lobes: float
    bust_lobes: float
    glute_lobes: float
    belly: float
    stoop: float
    head_rx: float
    head_ry: float
    head_rz: float
    chin_z: float
    jaw_square: float
    brow_strength: float
    nose_proj: float
    cheek_fullness: float
    lip_fullness: float
    thigh_rx: float
    thigh_ry: float
    knee_r: float
    calf_r: float
    ankle_r: float
    uarm_r: float
    elbow_r: float
    wrist_r: float
    hand_scale: float
    foot_len: float
    foot_width: float


def get_body_profile(kind):
    """Return calibrated European anthropometric profile for one of the 4 base types."""
    if kind == "adult_male":
        s = 1.78 / 1.72
        return BodyProfile(
            kind="adult_male", height=1.78,
            pelvis_z=0.91 * s, hip_x=0.088 * s,
            thigh_len=0.42 * s, shin_len=0.41 * s,
            shoulder_x=0.184 * s, shoulder_z=0.475 * s, shoulder_y=0.002,
            head_z=0.555 * s, head_y=0.006,
            upper_arm_len=0.30 * s, forearm_len=0.28 * s,
            grip_y=0.05 * s, elbow_out=0.022,
            hip_rx=0.172, hip_ry=0.114,
            waist_rx=0.154, waist_ry=0.106,
            chest_rx=0.184, chest_ry=0.122,
            shoulder_rx=0.194, shoulder_ry=0.092,
            neck_rx=0.061, neck_ry=0.061,
            chest_lobes=0.016, bust_lobes=0.0, glute_lobes=0.020,
            belly=0.005, stoop=0.0,
            head_rx=0.079, head_ry=0.098, head_rz=0.115, chin_z=0.032,
            jaw_square=0.85, brow_strength=0.0075, nose_proj=0.024,
            cheek_fullness=0.0055, lip_fullness=0.0068,
            thigh_rx=0.082, thigh_ry=0.086, knee_r=0.056, calf_r=0.057, ankle_r=0.038,
            uarm_r=0.049, elbow_r=0.038, wrist_r=0.028, hand_scale=1.00,
            foot_len=0.272, foot_width=0.100,
        )
    if kind == "adult_female":
        s = 1.66 / 1.72
        return BodyProfile(
            kind="adult_female", height=1.66,
            pelvis_z=0.91 * s, hip_x=0.089 * s,
            thigh_len=0.42 * s, shin_len=0.41 * s,
            shoulder_x=0.166 * s, shoulder_z=0.475 * s, shoulder_y=0.000,
            head_z=0.555 * s, head_y=0.005,
            upper_arm_len=0.30 * s, forearm_len=0.28 * s,
            grip_y=0.05 * s, elbow_out=0.020,
            hip_rx=0.176, hip_ry=0.112,
            waist_rx=0.125, waist_ry=0.090,
            chest_rx=0.155, chest_ry=0.104,
            shoulder_rx=0.164, shoulder_ry=0.078,
            neck_rx=0.050, neck_ry=0.050,
            chest_lobes=0.0, bust_lobes=0.035, glute_lobes=0.026,
            belly=0.002, stoop=0.0,
            head_rx=0.073, head_ry=0.091, head_rz=0.108, chin_z=0.028,
            jaw_square=0.24, brow_strength=0.0038, nose_proj=0.019,
            cheek_fullness=0.0070, lip_fullness=0.0078,
            thigh_rx=0.078, thigh_ry=0.080, knee_r=0.050, calf_r=0.051, ankle_r=0.033,
            uarm_r=0.041, elbow_r=0.032, wrist_r=0.024, hand_scale=0.88,
            foot_len=0.242, foot_width=0.088,
        )
    if kind == "senior":
        s = 1.70 / 1.72
        return BodyProfile(
            kind="senior", height=1.70,
            pelvis_z=0.91 * s, hip_x=0.088 * s,
            thigh_len=0.42 * s, shin_len=0.41 * s,
            shoulder_x=0.178 * s, shoulder_z=0.468 * s, shoulder_y=0.014,
            head_z=0.548 * s, head_y=0.022,
            upper_arm_len=0.30 * s, forearm_len=0.28 * s,
            grip_y=0.05 * s, elbow_out=0.024,
            hip_rx=0.176, hip_ry=0.120,
            waist_rx=0.172, waist_ry=0.126,
            chest_rx=0.180, chest_ry=0.124,
            shoulder_rx=0.186, shoulder_ry=0.090,
            neck_rx=0.060, neck_ry=0.060,
            chest_lobes=0.010, bust_lobes=0.0, glute_lobes=0.014,
            belly=0.018, stoop=0.018,
            head_rx=0.078, head_ry=0.097, head_rz=0.113, chin_z=0.030,
            jaw_square=0.72, brow_strength=0.0075, nose_proj=0.025,
            cheek_fullness=0.0060, lip_fullness=0.0058,
            thigh_rx=0.079, thigh_ry=0.082, knee_r=0.054, calf_r=0.053, ankle_r=0.037,
            uarm_r=0.046, elbow_r=0.036, wrist_r=0.027, hand_scale=0.96,
            foot_len=0.262, foot_width=0.098,
        )
    if kind == "child":
        return BodyProfile(
            kind="child", height=1.28,
            pelvis_z=0.650, hip_x=0.068,
            thigh_len=0.300, shin_len=0.290,
            shoulder_x=0.134, shoulder_z=0.340, shoulder_y=0.002,
            head_z=0.400, head_y=0.005,
            upper_arm_len=0.220, forearm_len=0.205,
            grip_y=0.038, elbow_out=0.018,
            hip_rx=0.126, hip_ry=0.088,
            waist_rx=0.118, waist_ry=0.086,
            chest_rx=0.128, chest_ry=0.090,
            shoulder_rx=0.138, shoulder_ry=0.068,
            neck_rx=0.046, neck_ry=0.046,
            chest_lobes=0.003, bust_lobes=0.0, glute_lobes=0.012,
            belly=0.009, stoop=0.0,
            head_rx=0.072, head_ry=0.088, head_rz=0.104, chin_z=0.022,
            jaw_square=0.16, brow_strength=0.0028, nose_proj=0.015,
            cheek_fullness=0.010, lip_fullness=0.0068,
            thigh_rx=0.059, thigh_ry=0.061, knee_r=0.042, calf_r=0.041, ankle_r=0.029,
            uarm_r=0.035, elbow_r=0.028, wrist_r=0.021, hand_scale=0.72,
            foot_len=0.204, foot_width=0.078,
        )
    raise ValueError(f"Unknown body profile kind: {kind}")


# ---------------------------------------------------------------------------
# Articulated rig creation
# ---------------------------------------------------------------------------

def create_rig_hierarchy(prof, col, prefix=""):
    """Create the exact required 14-node articulated Empty pivot hierarchy."""
    p = {}

    def nm(base):
        return f"{prefix}{base}" if prefix else base

    p["Pelvis"] = make_empty(nm("Pelvis"), (0.0, 0.0, prof.pelvis_z), col=col, size=0.10)
    p["Torso"] = make_empty(nm("Torso"), (0.0, 0.0, 0.0), col=col, parent=p["Pelvis"], size=0.09)
    p["Head"] = make_empty(nm("Head"), (0.0, prof.head_y, prof.head_z), col=col, parent=p["Torso"], size=0.07)

    p["UpperArm_R"] = make_empty(
        nm("UpperArm_R"), (prof.shoulder_x, prof.shoulder_y, prof.shoulder_z),
        col=col, parent=p["Torso"], size=0.06
    )
    p["Forearm_R"] = make_empty(
        nm("Forearm_R"), (prof.elbow_out, -0.008, -prof.upper_arm_len),
        col=col, parent=p["UpperArm_R"], size=0.05
    )
    p["UmbrellaPivot"] = make_empty(
        nm("UmbrellaPivot"), (0.0, prof.grip_y, -prof.forearm_len),
        col=col, parent=p["Forearm_R"], size=0.05
    )

    p["UpperArm_L"] = make_empty(
        nm("UpperArm_L"), (-prof.shoulder_x, prof.shoulder_y, prof.shoulder_z),
        col=col, parent=p["Torso"], size=0.06
    )
    p["Forearm_L"] = make_empty(
        nm("Forearm_L"), (-prof.elbow_out, -0.008, -prof.upper_arm_len),
        col=col, parent=p["UpperArm_L"], size=0.05
    )

    p["Thigh_R"] = make_empty(
        nm("Thigh_R"), (prof.hip_x, 0.0, 0.0), col=col, parent=p["Pelvis"], size=0.06
    )
    p["Shin_R"] = make_empty(
        nm("Shin_R"), (0.0, 0.006, -prof.thigh_len), col=col, parent=p["Thigh_R"], size=0.05
    )
    p["Foot_R"] = make_empty(
        nm("Foot_R"), (0.0, -0.006, -prof.shin_len), col=col, parent=p["Shin_R"], size=0.05
    )

    p["Thigh_L"] = make_empty(
        nm("Thigh_L"), (-prof.hip_x, 0.0, 0.0), col=col, parent=p["Pelvis"], size=0.06
    )
    p["Shin_L"] = make_empty(
        nm("Shin_L"), (0.0, 0.006, -prof.thigh_len), col=col, parent=p["Thigh_L"], size=0.05
    )
    p["Foot_L"] = make_empty(
        nm("Foot_L"), (0.0, -0.006, -prof.shin_len), col=col, parent=p["Shin_L"], size=0.05
    )
    return p


# ---------------------------------------------------------------------------
# Anatomical cross-section generators (ALL STRICTLY ASCENDING Z!)
# ---------------------------------------------------------------------------

def get_torso_sections(prof):
    """
    Anatomical torso cross-sections in Torso local space (Pelvis = 0), strictly ascending Z.
    Features smooth trapezius shoulder slope, clavicle/pectoral/bust/waist/glute sculpting.
    """
    sz = prof.shoulder_z
    hz = prof.head_z
    st = prof.stoop
    k = sz / 0.49
    return [
        # Perineum / lower pelvis base
        {"z": -0.105 * k, "cx": 0.0, "cy": -0.005,
         "rx": prof.hip_rx * 0.72, "ry": prof.hip_ry * 0.72,
         "h": {"glute_lobes": prof.glute_lobes * 0.45}},
        # Lower glutes / hip joint level
        {"z": -0.030 * k, "cx": 0.0, "cy": -0.008,
         "rx": prof.hip_rx * 0.99, "ry": prof.hip_ry * 1.02,
         "h": {"glute_lobes": prof.glute_lobes * 1.05, "spine_groove": 0.004}},
        # Upper hip / iliac peak
        {"z": 0.055 * k, "cx": 0.0, "cy": -0.004,
         "rx": prof.hip_rx * 0.96, "ry": prof.hip_ry * 0.98,
         "h": {"glute_lobes": prof.glute_lobes * 0.70, "belly": prof.belly * 0.65, "spine_groove": 0.006}},
        # Lower waist
        {"z": 0.135 * k, "cx": 0.0, "cy": 0.004,
         "rx": prof.waist_rx * 1.02, "ry": prof.waist_ry * 1.00,
         "h": {"belly": prof.belly * 1.00, "spine_groove": 0.008}},
        # Natural narrow waist
        {"z": 0.215 * k, "cx": 0.0, "cy": 0.008,
         "rx": prof.waist_rx, "ry": prof.waist_ry * 0.98,
         "h": {"belly": prof.belly * 0.70, "spine_groove": 0.010}},
        # Lower ribcage
        {"z": 0.305 * k, "cx": 0.0, "cy": 0.004 - st * 0.2,
         "rx": prof.waist_rx * 0.35 + prof.chest_rx * 0.65,
         "ry": prof.waist_ry * 0.30 + prof.chest_ry * 0.70,
         "h": {"bust_lobes": prof.bust_lobes * 0.55, "chest_lobes": prof.chest_lobes * 0.40,
               "spine_groove": 0.009}},
        # Full chest / pectoral / bust line
        {"z": 0.390 * k, "cx": 0.0, "cy": -0.002 + st * 0.15,
         "rx": prof.chest_rx, "ry": prof.chest_ry,
         "h": {"bust_lobes": prof.bust_lobes * 1.00, "chest_lobes": prof.chest_lobes * 1.00,
               "spine_groove": 0.007, "sq": -0.02}},
        # Axillary / deltoid shoulder level
        {"z": sz - 0.014, "cx": 0.0, "cy": prof.shoulder_y - 0.003,
         "rx": prof.shoulder_rx, "ry": prof.shoulder_ry * 1.06,
         "h": {"chest_lobes": prof.chest_lobes * 0.45, "bust_lobes": prof.bust_lobes * 0.20,
               "clavicle": 0.006, "sq": -0.02}},
        # Smooth anatomical trapezius slope meeting deltoid cleanly (no shoulder humps!)
        {"z": sz + 0.024 * k, "cx": 0.0, "cy": prof.shoulder_y + 0.001,
         "rx": prof.shoulder_rx * 0.85, "ry": prof.shoulder_ry * 0.90,
         "h": {"clavicle": 0.005}},
        # Upper trapezius tapering cleanly into neck base
        {"z": hz - 0.020, "cx": 0.0, "cy": prof.head_y * 0.85,
         "rx": prof.neck_rx * 1.46, "ry": prof.neck_ry * 1.20,
         "h": {}},
        # Neck root socket
        {"z": hz + 0.016, "cx": 0.0, "cy": prof.head_y,
         "rx": prof.neck_rx * 0.98, "ry": prof.neck_ry * 0.98,
         "h": {}},
    ]


def get_upper_arm_sections(prof, side_sign):
    """Upper arm anatomical cross-sections in UpperArm_R/L local space, STRICTLY ASCENDING Z."""
    L = prof.upper_arm_len
    dx = side_sign * prof.elbow_out
    r = prof.uarm_r
    re = prof.elbow_r
    return [
        # Elbow joint center (lowest Z)
        {"z": -L, "cx": dx, "cy": -0.008, "rx": re * 0.97, "ry": re * 0.97},
        # Distal upper arm above elbow
        {"z": -L * 0.79, "cx": dx * 0.80, "cy": -0.006, "rx": re * 1.05, "ry": re * 1.03},
        # Mid-upper arm (biceps/triceps belly)
        {"z": -L * 0.47, "cx": dx * 0.45, "cy": -0.002,
         "rx": r * 0.94, "ry": r * 1.03, "h": {"front_y_scale": 1.06, "back_y_scale": 0.96}},
        # Full deltoid contour
        {"z": -L * 0.16, "cx": dx * 0.12, "cy": 0.001, "rx": r * 1.03, "ry": r * 1.06},
        # Shoulder deltoid cap (sits flush under trapezius line, overlapping Torso shoulder socket!)
        {"z": -0.008, "cx": -side_sign * 0.014, "cy": 0.0, "rx": r * 0.96, "ry": r * 0.98},
    ]


def get_forearm_sections(prof, side_sign):
    """Forearm anatomical cross-sections in Forearm_R/L local space, STRICTLY ASCENDING Z."""
    Lw = prof.forearm_len * 0.82
    gy = prof.grip_y * 0.72
    re = prof.elbow_r
    rw = prof.wrist_r
    return [
        # Slender elliptical wrist (lowest Z)
        {"z": -Lw, "cx": -side_sign * 0.004, "cy": gy, "rx": rw * 0.86, "ry": rw * 1.12},
        # Mid forearm taper
        {"z": -Lw * 0.65, "cx": -side_sign * 0.003, "cy": gy * 0.62, "rx": rw * 1.18, "ry": rw * 1.24},
        # Brachioradialis muscle belly
        {"z": -Lw * 0.28, "cx": -side_sign * 0.002, "cy": gy * 0.24, "rx": re * 0.98, "ry": re * 1.05},
        # Elbow joint cap (highest Z)
        {"z": 0.006, "cx": 0.0, "cy": 0.0, "rx": re * 0.97, "ry": re * 0.97},
    ]


def get_thigh_sections(prof, side_sign):
    """Thigh anatomical cross-sections in Thigh_R/L local space, STRICTLY ASCENDING Z."""
    L = prof.thigh_len
    rx = prof.thigh_rx
    ry = prof.thigh_ry
    rk = prof.knee_r
    return [
        # Knee joint center (lowest Z)
        {"z": -L, "cx": 0.0, "cy": 0.006, "rx": rk * 0.98, "ry": rk * 1.02},
        # Distal thigh above patella
        {"z": -L * 0.80, "cx": 0.0, "cy": 0.005, "rx": rk * 1.12, "ry": rk * 1.14},
        # Mid thigh quadriceps/hamstring
        {"z": -L * 0.48, "cx": 0.0, "cy": 0.002,
         "rx": rx * 0.86, "ry": ry * 0.91, "h": {"front_y_scale": 1.08, "back_y_scale": 0.95}},
        # Upper thigh fullness
        {"z": -L * 0.16, "cx": side_sign * 0.002, "cy": -0.004,
         "rx": rx * 1.02, "ry": ry * 1.05, "h": {"front_y_scale": 1.04, "back_y_scale": 1.06}},
        # Hip ball overlap inside Pelvis socket (highest Z)
        {"z": 0.022, "cx": -side_sign * 0.008, "cy": -0.004, "rx": rx * 0.98, "ry": ry * 0.98},
    ]


def get_shin_sections(prof, side_sign):
    """Lower leg / calf anatomical cross-sections in Shin_R/L local space, STRICTLY ASCENDING Z."""
    L = prof.shin_len
    rk = prof.knee_r
    rc = prof.calf_r
    ra = prof.ankle_r
    return [
        # Ankle socket into foot/shoe (lowest Z)
        {"z": -L - 0.012, "cx": 0.0, "cy": -0.006, "rx": ra * 0.95, "ry": ra * 1.08},
        # Slim Achilles / ankle malleoli
        {"z": -L * 0.92, "cx": 0.0, "cy": -0.006, "rx": ra * 0.92, "ry": ra * 1.08},
        # Lower calf / soleus taper
        {"z": -L * 0.64, "cx": side_sign * 0.002, "cy": -0.010, "rx": ra * 1.18, "ry": ra * 1.24},
        # Gastrocnemius calf peak (shifted rearward -Y and slightly lateral)
        {"z": -L * 0.34, "cx": side_sign * 0.004, "cy": -0.012,
         "rx": rc * 0.98, "ry": rc * 1.08, "h": {"front_y_scale": 0.86, "back_y_scale": 1.18}},
        # Below knee / tibial tuberosity
        {"z": -L * 0.14, "cx": 0.0, "cy": -0.002, "rx": rk * 0.93, "ry": rk * 0.97},
        # Knee ball overlap (highest Z)
        {"z": 0.008, "cx": 0.0, "cy": 0.0, "rx": rk * 0.97, "ry": rk * 1.01},
    ]


# ---------------------------------------------------------------------------
# Sculpted European Head (cranium, brow, orbital sockets, nose, lips, chin, ears, eyes)
# ---------------------------------------------------------------------------

def build_sculpted_head(prof, mats, col, head_pivot, prefix=""):
    """
    Build a genuinely realistic, well-proportioned European human head + neck +
    recessed eyes/irises + sculpted eyelids + eyebrows + anatomical ears.
    """
    objs = {}
    rx, ry, rz = prof.head_rx, prof.head_ry, prof.head_rz
    z_c = prof.chin_z + rz
    y_c = 0.016 * (rx / 0.079)

    # 1. Sculpted anatomical neck (overlaps Torso below and skull/jaw above)
    neck_secs = [
        {"z": -0.032, "cx": 0.0, "cy": -0.004,
         "rx": prof.neck_rx * 1.26, "ry": prof.neck_ry * 1.18},
        {"z": 0.006, "cx": 0.0, "cy": 0.000,
         "rx": prof.neck_rx * 1.02, "ry": prof.neck_ry * 1.02},
        {"z": 0.044, "cx": 0.0, "cy": 0.004,
         "rx": prof.neck_rx * 0.96, "ry": prof.neck_ry * 0.99,
         "h": {"belly": 0.0032 if prof.jaw_square > 0.6 else 0.0}},
        {"z": 0.095, "cx": 0.0, "cy": 0.006,
         "rx": prof.neck_rx * 1.04, "ry": prof.neck_ry * 1.10},
    ]
    bm_neck = build_loft_bmesh(neck_secs, n_seg=16, cap_bottom=True, cap_top=True,
                               cap_round_bottom=0.012, cap_round_top=0.015)
    objs["neck"] = finish_mesh_object(f"{prefix}Anat_Neck", bm_neck, mats["Skin"], col, head_pivot)

    # 2. Sculpted European head mesh (36 x 24 = ~1,650 tris: super smooth & real-time friendly!)
    n_u = 36
    n_v = 24
    bm_h = bmesh.new()
    uv_layer = bm_h.loops.layers.uv.new("UVMap")

    def eval_head_point(theta, phi):
        """
        theta in [-pi, pi]: 0 = +Y (face center), +/-pi/2 = ears, pi = occiput.
        phi in [0, pi]: 0 = crown (+Z), pi/2 = eye line, pi = submental under-chin.
        """
        nz = math.cos(phi)
        r_lat = math.sin(phi)
        sin_t = math.sin(theta)
        cos_t = math.cos(theta)
        at = abs(theta)

        x_scale = 1.0
        y_scale = 1.0

        # Upper European cranium vault & parietal breadth
        if nz > 0.12:
            x_scale += 0.045 * math.exp(-((nz - 0.42) / 0.32) ** 2)
        # Occipital back fullness & clean sub-occipital nape tuck
        if cos_t < 0.0:
            occ = math.exp(-((nz - 0.12) / 0.46) ** 2) * (-cos_t)
            y_scale += 0.085 * occ
            if nz < -0.32:
                tuck = ((-0.32 - nz) / 0.68) ** 1.25 * (-cos_t)
                y_scale -= 0.34 * tuck
                x_scale -= 0.14 * tuck

        # Subtle temple hollow
        temple = math.exp(-((at - 1.10) / 0.28) ** 2) * math.exp(-((nz - 0.24) / 0.22) ** 2)
        x_scale -= 0.05 * temple

        # Natural European jawline (broad rounded jaw & chin, NO pinched V-point!)
        if nz < -0.10:
            t_jaw = min(1.0, (-0.10 - nz) / 0.90)
            taper_amt = 0.20 - 0.07 * prof.jaw_square
            x_scale *= (1.0 - taper_amt * (t_jaw ** 1.45))
            # Defined mandibular corner (gonion)
            gonion = math.exp(-((at - 0.88) / 0.32) ** 2) * math.exp(-((nz + 0.56) / 0.22) ** 2)
            x_scale += (0.05 + 0.08 * prof.jaw_square) * gonion
            # Keep chin broad & human (never pointy)
            if cos_t > 0.0 and nz < -0.62:
                broad_chin = math.exp(-((nz + 0.80) / 0.18) ** 2) * (cos_t ** 1.2)
                x_scale += (0.06 + 0.08 * prof.jaw_square) * broad_chin

        x = rx * x_scale * r_lat * sin_t
        y = ry * y_scale * r_lat * cos_t
        z = rz * nz

        # Flatten lower submental under-chin plane so jaw meets neck cleanly (not an egg bottom!)
        if nz < -0.84:
            sub_t = (-0.84 - nz) / 0.16
            z += 0.011 * sub_t * (0.4 + 0.6 * max(0.0, -cos_t))

        # Subtle facial mask flattening for natural human planes
        if cos_t > 0.0:
            face_mask = math.exp(-(at / 0.72) ** 2) * math.exp(-((nz + 0.14) / 0.56) ** 2)
            y -= 0.0085 * face_mask

        # Forehead gentle forward curve
        if cos_t > 0.0 and nz > 0.22:
            fh = math.exp(-(at / 0.68) ** 2) * math.exp(-((nz - 0.44) / 0.24) ** 2)
            y += 0.0045 * fh

        # Supraorbital brow ridge (sits just above the eyes at nz ~ +0.14)
        brow_arch = math.exp(-((nz - (0.145 - 0.025 * (at ** 2))) / 0.068) ** 2)
        brow_span = math.exp(-(at / 0.58) ** 2)
        y += prof.brow_strength * brow_arch * brow_span

        # Recessed orbital sockets centered on eye line nz = +0.02
        for sign in (-1.0, 1.0):
            dt = theta - sign * 0.36
            dn = nz - 0.020
            orb = math.exp(-((dt / 0.165) ** 2 + (dn / 0.105) ** 2))
            y -= 0.0135 * orb

        # Sculpted cheekbones (zygomatic arches)
        for sign in (-1.0, 1.0):
            dt = theta - sign * 0.58
            dn = nz + 0.150
            cheek = math.exp(-((dt / 0.26) ** 2 + (dn / 0.17) ** 2))
            y += (0.0055 + prof.cheek_fullness) * cheek
            x += sign * 0.0040 * cheek

        # Sculpted European Nose: crisp nasion -> straight bridge -> rounded tip -> alae wings
        nasion = math.exp(-((theta / 0.11) ** 2 + ((nz - 0.060) / 0.055) ** 2))
        y -= 0.0045 * nasion

        if -0.39 < nz < 0.09 and at < 0.36:
            if nz >= -0.295:
                ramp = max(0.0, (0.050 - nz) / 0.345) ** 0.82
            else:
                ramp = max(0.0, 1.0 - ((-0.295 - nz) / 0.072) ** 1.35)
            bridge_w = 0.082 + 0.032 * max(0.0, (-0.10 - nz) / 0.24)
            nose_ridge = math.exp(-((theta / bridge_w) ** 2)) * ramp
            y += prof.nose_proj * nose_ridge

            tip = math.exp(-((theta / 0.098) ** 2 + ((nz + 0.295) / 0.055) ** 2))
            y += prof.nose_proj * 0.25 * tip
            z -= 0.0022 * tip

            for sign in (-1.0, 1.0):
                ala = math.exp(-(((theta - sign * 0.135) / 0.068) ** 2 + ((nz + 0.315) / 0.048) ** 2))
                y += prof.nose_proj * 0.44 * ala
                x += sign * 0.0038 * ala

        # Philtrum & full natural-width European Mouth (spans |theta| ~ 0.32!)
        philtrum = math.exp(-((theta / 0.048) ** 2 + ((nz + 0.415) / 0.045) ** 2))
        y -= 0.0022 * philtrum

        if -0.68 < nz < -0.39 and at < 0.45:
            # Realistic lip width (~50 mm adult -> |theta| ~ 0.32)
            lip_env = math.exp(-((theta / 0.295) ** 2))
            cupid = 0.013 * math.cos(min(math.pi, at * 11.5))
            u_lip = math.exp(-(((nz + 0.478 - cupid) / 0.036) ** 2)) * lip_env
            cleft = math.exp(-(((nz + 0.525) / 0.019) ** 2)) * math.exp(-((theta / 0.32) ** 2))
            l_lip = math.exp(-(((nz + 0.575) / 0.042) ** 2)) * math.exp(-((theta / 0.265) ** 2))
            y += prof.lip_fullness * 0.95 * u_lip
            y -= 0.0046 * cleft
            y += prof.lip_fullness * 1.15 * l_lip

        # Labiomental crease & sculpted broad European chin
        labio = math.exp(-((theta / 0.26) ** 2 + ((nz + 0.675) / 0.055) ** 2))
        y -= 0.0046 * labio
        chin_w = 0.22 + 0.08 * prof.jaw_square
        chin = math.exp(-((theta / chin_w) ** 2 + ((nz + 0.805) / 0.105) ** 2))
        y += (0.0095 + 0.0040 * prof.jaw_square) * chin
        z -= 0.002 * chin

        return Vector((x, y + y_c, z + z_c))

    top_pole = bm_h.verts.new(eval_head_point(0.0, 0.0))
    bot_pole = bm_h.verts.new(eval_head_point(0.0, math.pi))

    # Non-uniform phi distribution: concentrates latitude rings across the facial zone
    # (brows, eyes, nose, lips, chin) while keeping crown sparse for crisp features at zero extra tris!
    phi_samples = [
        0.16, 0.34, 0.54, 0.74, 0.94, 1.12,
        1.28, 1.38, 1.48, 1.56, 1.65, 1.74,
        1.83, 1.91, 1.98, 2.04, 2.10, 2.16,
        2.23, 2.32, 2.45, 2.62, 2.82,
    ]
    n_v = len(phi_samples) + 1
    rings = []
    ring_meta = []
    for phi in phi_samples:
        nz = math.cos(phi)
        ring = []
        meta = []
        for iu in range(n_u):
            theta = (2.0 * math.pi * iu) / n_u
            if theta > math.pi:
                theta -= 2.0 * math.pi
            ring.append(bm_h.verts.new(eval_head_point(theta, phi)))
            meta.append((theta, nz))
        rings.append(ring)
        ring_meta.append(meta)

    def _is_lip_face(thetas, nzs):
        if max(abs(t) for t in thetas) > 0.50:
            return False
        avg_t = sum(abs(t) for t in thetas) / len(thetas)
        avg_n = sum(nzs) / len(nzs)
        # Graceful almond-tapered Cupid's bow European lip outline
        width_n = avg_t / 0.275
        if width_n >= 1.0:
            return False
        cupid = 0.010 * math.cos(min(math.pi, avg_t * 14.0))
        half_h = 0.056 * math.sqrt(max(0.0, 1.0 - width_n * width_n))
        return abs(avg_n - (-0.525 + cupid * 0.5)) < half_h

    for iu in range(n_u):
        iun = (iu + 1) % n_u
        bm_h.faces.new((top_pole, rings[0][iun], rings[0][iu]))

    for iv in range(len(rings) - 1):
        r0, r1 = rings[iv], rings[iv + 1]
        m0, m1 = ring_meta[iv], ring_meta[iv + 1]
        for iu in range(n_u):
            iun = (iu + 1) % n_u
            f = bm_h.faces.new((r0[iu], r0[iun], r1[iun], r1[iu]))
            thetas = (m0[iu][0], m0[iun][0], m1[iun][0], m1[iu][0])
            nzs = (m0[iu][1], m0[iun][1], m1[iun][1], m1[iu][1])
            f.material_index = 1 if _is_lip_face(thetas, nzs) else 0
            u0, u1 = iu / n_u, (iu + 1) / n_u
            v0, v1 = 1.0 - (iv + 1) / n_v, 1.0 - (iv + 2) / n_v
            for loop, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                loop[uv_layer].uv = uv

    last = rings[-1]
    for iu in range(n_u):
        iun = (iu + 1) % n_u
        bm_h.faces.new((last[iu], last[iun], bot_pole))

    objs["head"] = finish_mesh_object(
        f"{prefix}Anat_Head", bm_h, None, col, head_pivot,
        mat_list=[mats["Skin"], mats["Lips"]]
    )

    # 3. Recessed Eyeballs, Textured Irises, Sculpted Eyelids & Natural Eyebrows
    eye_r = 0.0124 * (rx / 0.079)
    eye_z = z_c + 0.020 * rz
    eye_x_off = rx * 0.425
    socket_pt = eval_head_point(0.36, math.acos(0.020))
    eye_y = socket_pt.y - eye_r * 0.14

    bm_sclera = bmesh.new()
    bm_iris = bmesh.new()
    bm_lids = bmesh.new()
    bm_brows = bmesh.new()
    uv_iris = bm_iris.loops.layers.uv.new("UVMap")

    for sign in (-1.0, 1.0):
        ec = Vector((sign * eye_x_off, eye_y, eye_z))
        res = bmesh.ops.create_uvsphere(bm_sclera, u_segments=12, v_segments=8, radius=eye_r)
        bmesh.ops.translate(bm_sclera, vec=ec, verts=res["verts"])

        iris_r = eye_r * 0.56
        n_ir = 12
        iris_center = bm_iris.verts.new(ec + Vector((0.0, eye_r * 1.035, 0.0)))
        iris_ring = []
        for k in range(n_ir):
            a = 2.0 * math.pi * k / n_ir
            px = ec.x + iris_r * math.cos(a)
            pz = ec.z + iris_r * math.sin(a)
            py = ec.y + math.sqrt(max(0.0, (eye_r * 1.01) ** 2 - iris_r ** 2))
            iris_ring.append(bm_iris.verts.new((px, py, pz)))
        for k in range(n_ir):
            kn = (k + 1) % n_ir
            f = bm_iris.faces.new((iris_center, iris_ring[k], iris_ring[kn]))
            a0 = 2.0 * math.pi * k / n_ir
            a1 = 2.0 * math.pi * kn / n_ir
            for loop, uv in zip(f.loops, (
                (0.5, 0.5),
                (0.5 + 0.48 * math.cos(a0), 0.5 + 0.48 * math.sin(a0)),
                (0.5 + 0.48 * math.cos(a1), 0.5 + 0.48 * math.sin(a1)),
            )):
                loop[uv_iris].uv = uv

        # Almond-shaped upper & lower eyelids framing the eye naturally
        for lid_sign, z_lift, thick in ((1.0, 0.54, 0.0046), (-1.0, -0.52, 0.0034)):
            lid_pts = []
            n_ls = 7
            for j in range(n_ls):
                t = (j / (n_ls - 1.0)) * 2.0 - 1.0
                lx = ec.x + sign * t * eye_r * 1.24
                arch = 1.0 - t * t
                lz = ec.z + lid_sign * eye_r * (0.10 + z_lift * arch)
                ly = ec.y + eye_r * (0.78 * math.sqrt(max(0.1, 1.0 - 0.65 * t * t)))
                lid_pts.append(Vector((lx, ly, lz)))
            lid_rings = []
            for j, pt in enumerate(lid_pts):
                t = (j / (n_ls - 1.0)) * 2.0 - 1.0
                tr = thick * (0.55 + 0.45 * (1.0 - t * t))
                ring = []
                for k in range(5):
                    a = 2.0 * math.pi * k / 5
                    ring.append(bm_lids.verts.new(pt + Vector((0.0, math.cos(a) * tr * 1.2,
                                                               math.sin(a) * tr))))
                lid_rings.append(ring)
            for j in range(n_ls - 1):
                for k in range(5):
                    kn = (k + 1) % 5
                    bm_lids.faces.new((lid_rings[j][k], lid_rings[j][kn],
                                       lid_rings[j + 1][kn], lid_rings[j + 1][k]))
            bm_lids.faces.new(lid_rings[0][::-1])
            bm_lids.faces.new(lid_rings[-1])

        # Natural arched 3D eyebrows sitting right along the brow ridge (nz ~ +0.135)
        brow_rings = []
        n_bs = 7
        for j in range(n_bs):
            u = j / (n_bs - 1.0)
            th = sign * (0.13 + u * 0.44)
            nz_b = 0.132 + 0.024 * math.sin(u * math.pi) - 0.016 * (u ** 2)
            p_surf = eval_head_point(th, math.acos(nz_b))
            bw_z = (0.0044 if prof.jaw_square > 0.5 else 0.0031) * (1.0 - 0.55 * (u ** 1.8)) * (rx / 0.079)
            bw_y = 0.0028 * (rx / 0.079)
            ring = []
            for k in range(5):
                a = 2.0 * math.pi * k / 5
                ring.append(bm_brows.verts.new(
                    p_surf + Vector((0.0, math.cos(a) * bw_y, math.sin(a) * bw_z))
                ))
            brow_rings.append(ring)
        for j in range(n_bs - 1):
            for k in range(5):
                kn = (k + 1) % 5
                bm_brows.faces.new((brow_rings[j][k], brow_rings[j][kn],
                                    brow_rings[j + 1][kn], brow_rings[j + 1][k]))
        bm_brows.faces.new(brow_rings[0][::-1])
        bm_brows.faces.new(brow_rings[-1])

    objs["eyes_white"] = finish_mesh_object(f"{prefix}Anat_EyeWhite", bm_sclera, mats["EyeWhite"], col, head_pivot)
    objs["eyes_iris"] = finish_mesh_object(f"{prefix}Anat_EyeIris", bm_iris, mats["EyeIris"], col, head_pivot)
    objs["eyelids"] = finish_mesh_object(f"{prefix}Anat_Eyelids", bm_lids, mats["Skin"], col, head_pivot)
    objs["eyebrows"] = finish_mesh_object(f"{prefix}Anat_Eyebrows", bm_brows, mats["Hair"], col, head_pivot)

    # 4. Sculpted 3D European Ears
    bm_ears = bmesh.new()
    ear_h = 0.056 * (rz / 0.115)
    ear_w = 0.028 * (rx / 0.079)
    ear_z = z_c - 0.10 * rz
    ear_y = y_c - 0.08 * ry

    for sign in (-1.0, 1.0):
        ear_secs = []
        n_es = 6
        for i in range(n_es):
            t = i / (n_es - 1.0)
            zz = ear_z + (t - 0.5) * ear_h
            yy = ear_y - (t - 0.45) * 0.012
            rad_y = ear_w * (0.45 + 0.55 * math.sin(t * math.pi * 0.88 + 0.12))
            rad_x = 0.0085 * (0.65 + 0.35 * math.sin(t * math.pi))
            ear_secs.append({
                "z": zz,
                "cx": sign * (rx * 0.94 + rad_x * 0.35),
                "cy": yy,
                "rx": rad_x,
                "ry": rad_y * 0.65,
            })
        bm_e = build_loft_bmesh(ear_secs, n_seg=10, cap_bottom=True, cap_top=True,
                                cap_round_bottom=0.005, cap_round_top=0.005)
        me_tmp = bpy.data.meshes.new("_tmp_ear")
        bm_e.to_mesh(me_tmp)
        bm_e.free()
        bm_ears.from_mesh(me_tmp)
        bpy.data.meshes.remove(me_tmp)

    objs["ears"] = finish_mesh_object(f"{prefix}Anat_Ears", bm_ears, mats["Skin"], col, head_pivot)

    meta = {
        "z_c": z_c,
        "y_c": y_c,
        "rx": rx,
        "ry": ry,
        "rz": rz,
        "crown_z": z_c + rz,
        "eval_head_point": eval_head_point,
    }
    return objs, meta


# ---------------------------------------------------------------------------
# Anatomical Hand (sculpted palm + separated thumb + 4 curved fingers)
# ---------------------------------------------------------------------------

def build_anatomical_hand(prof, side_sign, mats, col, forearm_pivot, prefix=""):
    """Build a realistic anatomical 3D European hand with palm, thumb & 4 curved fingers."""
    hs = prof.hand_scale
    Lw = prof.forearm_len * 0.82
    gy = prof.grip_y * 0.72
    cx0 = -side_sign * 0.004

    bm = bmesh.new()

    palm_len = 0.082 * hs
    palm_secs = [
        {"z": -Lw - palm_len, "cx": cx0 - side_sign * 0.005 * hs, "cy": gy + 0.011 * hs,
         "rx": 0.011 * hs, "ry": 0.036 * hs},
        {"z": -Lw - palm_len * 0.72, "cx": cx0 - side_sign * 0.004 * hs, "cy": gy + 0.010 * hs,
         "rx": 0.0135 * hs, "ry": 0.039 * hs},
        {"z": -Lw - palm_len * 0.32, "cx": cx0 - side_sign * 0.002 * hs, "cy": gy + 0.006 * hs,
         "rx": 0.016 * hs, "ry": 0.037 * hs},
        {"z": -Lw + 0.010 * hs, "cx": cx0, "cy": gy,
         "rx": 0.017 * hs, "ry": 0.029 * hs},
    ]
    bm_palm = build_loft_bmesh(palm_secs, n_seg=10, cap_bottom=True, cap_top=True,
                               cap_round_bottom=0.005 * hs, cap_round_top=0.007 * hs)
    me_tmp = bpy.data.meshes.new("_tmp_palm")
    bm_palm.to_mesh(me_tmp)
    bm_palm.free()
    bm.from_mesh(me_tmp)
    bpy.data.meshes.remove(me_tmp)

    def add_finger(p0, p1, p2, p3, r0, r1, r2, r3, segs=5):
        pts = [Vector(p0), Vector(p1), Vector(p2), Vector(p3)]
        rads = [r0, r1, r2, r3]
        rings = []
        for idx, (pt, rad) in enumerate(zip(pts, rads)):
            if idx == 0:
                tang = (pts[1] - pts[0]).normalized()
            elif idx == len(pts) - 1:
                tang = (pts[-1] - pts[-2]).normalized()
            else:
                tang = (pts[idx + 1] - pts[idx - 1]).normalized()
            ref = Vector((1.0, 0.0, 0.0)) if abs(tang.x) < 0.8 else Vector((0.0, 1.0, 0.0))
            n1 = tang.cross(ref).normalized()
            n2 = tang.cross(n1).normalized()
            ring = []
            for k in range(segs):
                a = 2.0 * math.pi * k / segs
                ring.append(bm.verts.new(pt + (n1 * math.cos(a) + n2 * math.sin(a)) * rad))
            rings.append(ring)
        for i in range(len(rings) - 1):
            for k in range(segs):
                kn = (k + 1) % segs
                bm.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]))
        tip_dir = (pts[-1] - pts[-2]).normalized()
        tip_v = bm.verts.new(pts[-1] + tip_dir * (rads[-1] * 0.75))
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((rings[-1][k], rings[-1][kn], tip_v))
        bm.faces.new(rings[0][::-1])

    knuckle_z = -Lw - palm_len + 0.004 * hs
    knuckle_x = cx0 - side_sign * 0.005 * hs
    knuckle_y = gy + 0.011 * hs
    for y_off, flen, fr, curl in (
        (+0.027, 0.072, 0.0080, 1.00),
        (+0.009, 0.080, 0.0082, 1.12),
        (-0.009, 0.074, 0.0078, 1.22),
        (-0.025, 0.058, 0.0066, 1.30),
    ):
        l = flen * hs
        r = fr * hs
        p0 = (knuckle_x, knuckle_y + y_off * hs, knuckle_z + 0.006 * hs)
        p1 = (knuckle_x - side_sign * 0.004 * hs * curl, knuckle_y + y_off * hs + 0.003 * hs, knuckle_z - l * 0.42)
        p2 = (knuckle_x - side_sign * 0.013 * hs * curl, knuckle_y + y_off * hs + 0.005 * hs, knuckle_z - l * 0.78)
        p3 = (knuckle_x - side_sign * 0.023 * hs * curl, knuckle_y + y_off * hs + 0.006 * hs, knuckle_z - l * 1.00)
        add_finger(p0, p1, p2, p3, r * 1.05, r * 0.92, r * 0.80, r * 0.65)

    t_base = Vector((cx0 - side_sign * 0.006 * hs, gy + 0.024 * hs, -Lw - palm_len * 0.30))
    t1 = t_base + Vector((-side_sign * 0.008 * hs, +0.022 * hs, -0.024 * hs))
    t2 = t1 + Vector((-side_sign * 0.010 * hs, +0.016 * hs, -0.024 * hs))
    t3 = t2 + Vector((-side_sign * 0.012 * hs, +0.008 * hs, -0.018 * hs))
    tr = 0.0102 * hs
    add_finger(t_base, t1, t2, t3, tr * 1.15, tr * 0.98, tr * 0.84, tr * 0.68)

    tag = "R" if side_sign > 0 else "L"
    return finish_mesh_object(f"{prefix}Anat_Hand_{tag}", bm, mats["Skin"], col, forearm_pivot)


# ---------------------------------------------------------------------------
# Full Anatomical Base Body Assembly
# ---------------------------------------------------------------------------

def build_base_anatomy(prof, mats, col, rig, prefix="", include_bare_feet=False,
                       high_res_body=False):
    """Build the complete sculpted anatomical European base body under `rig`."""
    objs = {}
    seg_torso = 24 if high_res_body else 18
    seg_limb = 18 if high_res_body else 14

    torso_secs = get_torso_sections(prof)
    bm_torso = build_loft_bmesh(torso_secs, n_seg=seg_torso, cap_bottom=True, cap_top=True,
                                cap_round_bottom=0.032, cap_round_top=0.012)
    objs["torso"] = finish_mesh_object(f"{prefix}Anat_Torso", bm_torso, mats["Skin"], col, rig["Torso"])

    head_objs, head_meta = build_sculpted_head(prof, mats, col, rig["Head"], prefix=prefix)
    objs.update(head_objs)
    objs["head_meta"] = head_meta

    for tag, sign in (("R", 1.0), ("L", -1.0)):
        ua_secs = get_upper_arm_sections(prof, sign)
        bm_ua = build_loft_bmesh(ua_secs, n_seg=seg_limb, cap_bottom=True, cap_top=True,
                                 cap_round_bottom=prof.elbow_r * 0.88,
                                 cap_round_top=prof.uarm_r * 0.62)
        objs[f"upper_arm_{tag}"] = finish_mesh_object(
            f"{prefix}Anat_UpperArm_{tag}", bm_ua, mats["Skin"], col, rig[f"UpperArm_{tag}"]
        )

        fa_secs = get_forearm_sections(prof, sign)
        bm_fa = build_loft_bmesh(fa_secs, n_seg=seg_limb, cap_bottom=True, cap_top=True,
                                 cap_round_bottom=prof.wrist_r * 0.65,
                                 cap_round_top=prof.elbow_r * 0.88)
        objs[f"forearm_{tag}"] = finish_mesh_object(
            f"{prefix}Anat_Forearm_{tag}", bm_fa, mats["Skin"], col, rig[f"Forearm_{tag}"]
        )

        objs[f"hand_{tag}"] = build_anatomical_hand(
            prof, sign, mats, col, rig[f"Forearm_{tag}"], prefix=prefix
        )

    for tag, sign in (("R", 1.0), ("L", -1.0)):
        th_secs = get_thigh_sections(prof, sign)
        bm_th = build_loft_bmesh(th_secs, n_seg=seg_limb, cap_bottom=True, cap_top=True,
                                 cap_round_bottom=prof.knee_r * 0.92,
                                 cap_round_top=prof.thigh_rx * 0.92)
        objs[f"thigh_{tag}"] = finish_mesh_object(
            f"{prefix}Anat_Thigh_{tag}", bm_th, mats["Skin"], col, rig[f"Thigh_{tag}"]
        )

        sh_secs = get_shin_sections(prof, sign)
        bm_sh = build_loft_bmesh(sh_secs, n_seg=seg_limb + 2, cap_bottom=True, cap_top=True,
                                 cap_round_bottom=prof.ankle_r * 0.72,
                                 cap_round_top=prof.knee_r * 0.90)
        objs[f"shin_{tag}"] = finish_mesh_object(
            f"{prefix}Anat_Shin_{tag}", bm_sh, mats["Skin"], col, rig[f"Shin_{tag}"]
        )

        if include_bare_feet:
            ankle_h = prof.pelvis_z - prof.thigh_len - prof.shin_len
            objs[f"bare_foot_{tag}"] = _build_bare_foot(prof, sign, ankle_h, mats["Skin"],
                                                        col, rig[f"Foot_{tag}"], prefix=prefix)

    return objs


def _build_bare_foot(prof, side_sign, ankle_h, mat_skin, col, foot_pivot, prefix=""):
    """Build a sculpted anatomical bare foot resting cleanly at world Z = 0."""
    L = prof.foot_len
    W = prof.foot_width
    heel_y = -L * 0.25
    toe_y = L * 0.75
    bm = bmesh.new()
    n_seg = 14
    y_profile = [
        (0.00, W * 0.34, 0.012, 0.044, 0.0),
        (0.12, W * 0.42, 0.000, ankle_h * 0.95, 0.0),
        (0.28, W * 0.40, 0.002, ankle_h * 0.92, side_sign * 0.002),
        (0.55, W * 0.45, 0.006, 0.048, side_sign * 0.003),
        (0.78, W * 0.50, 0.000, 0.032, side_sign * 0.002),
        (0.93, W * 0.42, 0.001, 0.022, -side_sign * 0.004),
        (1.00, W * 0.20, 0.005, 0.016, -side_sign * 0.008),
    ]
    rings = []
    for yf, rx_f, zb, zt, xo in y_profile:
        yy = heel_y + yf * L
        zc = 0.5 * (zb + zt) - ankle_h
        rz_f = max(0.004, 0.5 * (zt - zb))
        ring = []
        for k in range(n_seg):
            a = 2.0 * math.pi * k / n_seg
            px = xo + rx_f * math.cos(a)
            pz = max(-ankle_h, zc + rz_f * math.sin(a))
            ring.append(bm.verts.new((px, yy, pz)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            bm.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]))
    p_back = bm.verts.new((0.0, heel_y - 0.005, 0.028 - ankle_h))
    p_front = bm.verts.new((-side_sign * 0.008, toe_y + 0.004, 0.010 - ankle_h))
    for k in range(n_seg):
        kn = (k + 1) % n_seg
        bm.faces.new((p_back, rings[0][kn], rings[0][k]))
        bm.faces.new((rings[-1][k], rings[-1][kn], p_front))

    bm_ank = build_loft_bmesh([
        {"z": -ankle_h + 0.028, "cx": 0.0, "cy": 0.0, "rx": prof.ankle_r * 0.96, "ry": prof.ankle_r * 1.06},
        {"z": 0.016, "cx": 0.0, "cy": 0.0, "rx": prof.ankle_r * 0.95, "ry": prof.ankle_r * 1.05},
    ], n_seg=12, cap_bottom=True, cap_top=True)
    me_tmp = bpy.data.meshes.new("_tmp_ank")
    bm_ank.to_mesh(me_tmp)
    bm_ank.free()
    bm.from_mesh(me_tmp)
    bpy.data.meshes.remove(me_tmp)

    tag = "R" if side_sign > 0 else "L"
    return finish_mesh_object(f"{prefix}Anat_BareFoot_{tag}", bm, mat_skin, col, foot_pivot)


# ---------------------------------------------------------------------------
# Export, BVH Audit & Studio Lighting Helpers
# ---------------------------------------------------------------------------

def export_clean_glb(glb_filename, objects=None):
    """Export the model to export/<glb_filename>."""
    os.makedirs(EXPORT_DIR, exist_ok=True)
    glb_path = os.path.join(EXPORT_DIR, glb_filename)
    use_sel = objects is not None
    if use_sel:
        bpy.ops.object.select_all(action="DESELECT")
        for obj in objects:
            obj.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        use_selection=use_sel,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_yup=True,
    )
    print(f"[EXPORT] {glb_path} ({os.path.getsize(glb_path) / 1024.0:.1f} KB)")
    return glb_path


def compute_model_stats(objs=None, skip_prefixes=("Studio_", "Audit_")):
    """Compute mesh count, vertex count, triangle count, and world-space bounding box."""
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    n_meshes = 0
    n_verts = 0
    n_tris = 0
    min_pt = Vector((1e9, 1e9, 1e9))
    max_pt = Vector((-1e9, -1e9, -1e9))

    src = objs if objs is not None else bpy.data.objects
    for obj in src:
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


def run_world_space_bvh_audit(model_label="Model", objs=None, threshold=0.010):
    """World-space BVH connectivity audit returning (floating_list, components, stats)."""
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    src = objs if objs is not None else bpy.data.objects
    mesh_objs = [
        o for o in src
        if o.type == "MESH" and not o.hide_render and not o.name.startswith(("Studio_", "Audit_"))
    ]

    bboxes = {}
    bvhs = {}
    for o in mesh_objs:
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
            min_dists[na] = min(min_dists[na], d)
            min_dists[nb] = min(min_dists[nb], d)
            if d <= threshold:
                adj[na].add(nb)
                adj[nb].add(na)

    floating = [(na, min_dists[na], bboxes[na]) for na in names if not adj[na]]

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

    stats = compute_model_stats(mesh_objs)
    return floating, components, stats


def setup_studio(cam_loc, cam_tgt, lens=45.0, floor_size=20.0, exposure=-0.22):
    """Configure a clean EEVEE portrait/character studio with soft three-point lighting."""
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
    scene.view_settings.exposure = exposure

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.18, 0.21, 0.25, 1.0)
    ramp.color_ramp.elements[1].position = 0.45
    ramp.color_ramp.elements[1].color = (0.52, 0.56, 0.62, 1.0)
    e2 = ramp.color_ramp.elements.new(0.88)
    e2.color = (0.82, 0.85, 0.90, 1.0)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.85
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    col_st = get_or_create_collection("00_Studio")

    bm_fl = bmesh.new()
    bmesh.ops.create_grid(bm_fl, x_segments=2, y_segments=2, size=floor_size * 0.5)
    bmesh.ops.translate(bm_fl, vec=Vector((0.0, 0.0, -0.001)), verts=bm_fl.verts)
    fl_mat = make_pbr_material("StudioFloor_Mat", "#686E78", roughness=0.58)
    fl_obj = finish_mesh_object("Studio_Floor", bm_fl, fl_mat, col_st, smooth=False)

    tgt = Vector(cam_tgt)

    def add_area(name, loc, energy, sx, sy, rgb):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.shape = "RECTANGLE"
        ld.size = sx
        ld.size_y = sy
        ld.color = rgb
        lo = bpy.data.objects.new(name, ld)
        lo.location = Vector(loc)
        lo.rotation_euler = (tgt - lo.location).to_track_quat("-Z", "Y").to_euler()
        col_st.objects.link(lo)
        return lo

    add_area("Studio_KeyFront",  ( 3.2,  4.8, 3.2), 420, 3.5, 2.8, (1.00, 0.96, 0.91))
    add_area("Studio_FillFront", (-3.8,  4.0, 2.6), 240, 3.6, 2.6, (0.88, 0.94, 1.00))
    add_area("Studio_RimBackR",  ( 3.4, -4.6, 3.0), 340, 3.2, 2.6, (0.96, 0.98, 1.00))
    add_area("Studio_RimBackL",  (-3.2, -4.4, 2.8), 260, 3.2, 2.6, (0.95, 0.97, 1.00))
    add_area("Studio_Overhead",  ( 0.0,  0.2, 5.2), 260, 4.5, 3.5, (0.98, 0.99, 1.00))

    cd = bpy.data.cameras.new("Studio_Cam")
    cd.lens = lens
    cd.clip_start = 0.02
    cd.clip_end = 120.0
    cam = bpy.data.objects.new("Studio_Cam", cd)
    cam.location = Vector(cam_loc)
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    col_st.objects.link(cam)
    scene.camera = cam
    return cam, fl_obj
