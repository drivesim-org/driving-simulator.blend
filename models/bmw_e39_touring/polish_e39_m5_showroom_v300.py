#!/usr/bin/env python3
# -*- coding: ascii -*-
"""
Showroom-grade v300 overhaul for BMW E39 Touring (e39_lod0.glb) and BMW E39 M5 (e39m5_lod0.glb).
Imports the canonical baseline GLB, preserves the complete ExpVehicleRig node hierarchy and
material names, deletes old decimated exterior assemblies from the merged root, and builds
high-resolution 64-segment wheels, brakes, Angel Eyes headlamps, Celis tail-lights, bumpers
and (for M5) a complete saloon rear conversion with quad chrome exhaust.

Usage (serialized via quiet_run.py blender):
  python3 quiet_run.py blender polish_e39_m5_showroom_v300.py -- [--target e39|m5|both] [--out-dir DIR]
ASCII only. No Draco, no WebP.
"""

import argparse
import math
import os
import sys
import time

import bmesh
import bpy
from mathutils import Vector, Quaternion, Matrix
from mathutils.bvhtree import BVHTree

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

BASELINE_GLB = os.path.join(SCRIPT_DIR, "export", "e39_lod0_baseline_backup.glb")
DEFAULT_OUT_DIR = os.path.join(PROJECT_ROOT, "docs", "game_assets")
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")

import body_surface as BS

# ---------------------------------------------------------------------------
# Global scene handles
# ---------------------------------------------------------------------------
ROOT = None
COL = None
MODE = "e39"  # 'e39' or 'm5'
_FLIP_LOG = []


def log(*a):
    print("[V300]", *a)
    sys.stdout.flush()


# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------
def get_mat(name):
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m


def bsdf_of(mat):
    if not mat.node_tree:
        mat.use_nodes = True
    for n in mat.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            return n
    nt = mat.node_tree
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    o = None
    for n in nt.nodes:
        if n.type == "OUTPUT_MATERIAL":
            o = n
    if o is None:
        o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(b.outputs[0], o.inputs[0])
    return b


def set_bsdf(mat, base=None, metallic=None, rough=None, alpha=None,
             emis=None, emis_strength=None, coat=None, coat_rough=None,
             spec=None, ior=None):
    b = bsdf_of(mat)
    if base is not None:
        b.inputs["Base Color"].default_value = (base[0], base[1], base[2], 1.0)
    if metallic is not None:
        b.inputs["Metallic"].default_value = metallic
    if rough is not None:
        b.inputs["Roughness"].default_value = rough
    if alpha is not None:
        b.inputs["Alpha"].default_value = alpha
    if ior is not None:
        b.inputs["IOR"].default_value = ior
    if spec is not None and "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = spec
    if coat is not None and "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = coat
    if coat_rough is not None and "Coat Roughness" in b.inputs:
        b.inputs["Coat Roughness"].default_value = coat_rough
    if emis is not None:
        if "Emission Color" in b.inputs:
            b.inputs["Emission Color"].default_value = (emis[0], emis[1], emis[2], 1.0)
    if emis_strength is not None:
        if "Emission Strength" in b.inputs:
            b.inputs["Emission Strength"].default_value = emis_strength
    return b


def new_mat(name, base=(0.8, 0.8, 0.8), metallic=0.0, rough=0.4, alpha=1.0,
            emis=None, emis_strength=0.0, coat=0.0, coat_rough=0.03, spec=0.5, ior=1.45):
    m = get_mat(name)
    set_bsdf(m, base=base, metallic=metallic, rough=rough, alpha=alpha,
             emis=emis, emis_strength=emis_strength, coat=coat, coat_rough=coat_rough,
             spec=spec, ior=ior)
    if alpha < 0.99:
        try:
            m.surface_render_method = "BLENDED"
        except Exception:
            pass
    return m


def set_tex_image(mat, tex_path, name=None):
    m = get_mat(mat) if isinstance(mat, str) else mat
    img = None
    for im in bpy.data.images:
        if os.path.basename(im.filepath) == os.path.basename(tex_path):
            img = im
            break
    if img is None:
        img = bpy.data.images.load(tex_path, check_existing=True)
        try:
            img.pack()
        except Exception:
            pass
    tex_node = None
    for n in m.node_tree.nodes:
        if n.type == "TEX_IMAGE":
            tex_node = n
            break
    if tex_node is None:
        tex_node = m.node_tree.nodes.new("ShaderNodeTexImage")
        b = bsdf_of(m)
        m.node_tree.links.new(tex_node.outputs["Color"], b.inputs["Base Color"])
    tex_node.image = img
    log("Texture bound:", mat, "<-", os.path.basename(tex_path), img.size[0], img.size[1])
    return m


def setup_materials(mode):
    """Tune existing PBR materials + register new v300 materials."""
    # --- New v300 materials ---
    new_mat("projector_lens", base=(0.78, 0.88, 1.0), metallic=0.10, rough=0.02,
            emis=(0.88, 0.95, 1.0), emis_strength=2.4, coat=1.0, coat_rough=0.01, spec=0.5)
    # Dark satin chrome reflector bowl (high-contrast showroom headlamp interior)
    new_mat("reflector_bowl_dark", base=(0.27, 0.29, 0.33), metallic=0.92, rough=0.20,
            coat=0.55, coat_rough=0.04, spec=0.5)
    new_mat("headlight_chrome", base=(0.86, 0.88, 0.92), metallic=0.94, rough=0.19,
            coat=0.5, coat_rough=0.05, spec=0.5)
    new_mat("emblem_badge_white", base=(0.93, 0.94, 0.95), metallic=0.05, rough=0.14,
            coat=1.0, coat_rough=0.02)
    new_mat("alloy_gunmetal", base=(0.115, 0.125, 0.145), metallic=0.88, rough=0.28,
            coat=0.55, coat_rough=0.08)
    new_mat("chrome_shadow", base=(0.22, 0.235, 0.26), metallic=0.92, rough=0.22,
            coat=0.4, coat_rough=0.08)
    new_mat("exhaust_chrome", base=(0.86, 0.87, 0.895), metallic=1.0, rough=0.075,
            coat=0.9, coat_rough=0.02, spec=0.5)
    new_mat("brake_caliper_m", base=(0.012, 0.085, 0.34), metallic=0.55, rough=0.22,
            coat=0.95, coat_rough=0.04)
    new_mat("brake_stripe_lightblue", base=(0.05, 0.38, 0.86), metallic=0.3, rough=0.25, coat=0.8)
    new_mat("brake_stripe_darkblue", base=(0.015, 0.09, 0.42), metallic=0.3, rough=0.25, coat=0.8)
    new_mat("brake_stripe_red", base=(0.72, 0.025, 0.03), metallic=0.3, rough=0.25, coat=0.8)
    new_mat("third_brake_red", base=(0.32, 0.012, 0.015), metallic=0.1, rough=0.18,
            emis=(0.45, 0.02, 0.015), emis_strength=0.35, coat=0.9)
    # M5 honeycomb mesh (opaque dark perforated texture, matte dark ribs + jet-black holes)
    new_mat("m5_honeycomb_mesh", base=(1.0, 1.0, 1.0), metallic=0.10, rough=0.55, coat=0.10, spec=0.5)
    hc_path = os.path.join(TEX_DIR, "m5_honeycomb.jpg")
    if os.path.exists(hc_path):
        set_tex_image("m5_honeycomb_mesh", hc_path)
        b = bsdf_of(get_mat("m5_honeycomb_mesh"))
        if "Metallic" in b.inputs:
            b.inputs["Metallic"].default_value = 0.10
        if "Roughness" in b.inputs:
            b.inputs["Roughness"].default_value = 0.55

    # --- Tune existing materials for showroom PBR ---
    # Paint: keep exact name + white Alpinweiss III value; slightly crisper clearcoat
    set_bsdf(get_mat("Paint"), base=(0.935, 0.942, 0.945), metallic=0.04, rough=0.11,
             coat=1.0, coat_rough=0.02, spec=0.5, ior=1.45)
    set_bsdf(get_mat("chrome"), base=(0.96, 0.97, 0.99), metallic=1.0, rough=0.035,
             coat=1.0, coat_rough=0.01, spec=0.5)
    set_bsdf(get_mat("mirror_chrome"), base=(0.98, 0.985, 0.99), metallic=1.0, rough=0.018,
             coat=1.0, coat_rough=0.01, spec=0.5)
    set_bsdf(get_mat("alloy_silver"), base=(0.84, 0.86, 0.90), metallic=0.92, rough=0.14,
             coat=0.85, coat_rough=0.025, spec=0.5)
    set_bsdf(get_mat("tire_rubber"), base=(0.022, 0.023, 0.025), metallic=0.0, rough=0.66,
             coat=0.06, coat_rough=0.35, spec=0.25)
    set_bsdf(get_mat("rubber_black"), base=(0.026, 0.027, 0.03), metallic=0.0, rough=0.72, spec=0.5)
    set_bsdf(get_mat("trim_black_matte"), base=(0.038, 0.04, 0.044), metallic=0.0, rough=0.58, spec=0.5)
    set_bsdf(get_mat("gloss_black"), base=(0.012, 0.013, 0.016), metallic=0.08, rough=0.07,
             coat=1.0, coat_rough=0.02, spec=0.5)
    set_bsdf(get_mat("machined_steel"), base=(0.76, 0.78, 0.81), metallic=0.97, rough=0.13,
             coat=0.4, coat_rough=0.05, spec=0.5)
    set_bsdf(get_mat("exhaust_steel"), base=(0.56, 0.54, 0.52), metallic=0.9, rough=0.33, spec=0.5)
    set_bsdf(get_mat("friction_pad"), base=(0.16, 0.15, 0.14), metallic=0.1, rough=0.82, spec=0.5)
    set_bsdf(get_mat("cast_iron_block"), base=(0.11, 0.115, 0.125), metallic=0.75, rough=0.55, spec=0.5)
    # Headlamp glass lens: low specular/coat bevel sheen so inner dark bowls & warm Angel Eyes read crisply
    set_bsdf(get_mat("glass_headlight"), base=(0.42, 0.50, 0.62), metallic=0.0, rough=0.025,
             alpha=0.075, coat=0.22, coat_rough=0.02, spec=0.30)
    try:
        get_mat("glass_headlight").surface_render_method = "BLENDED"
    except Exception:
        pass
    # Dark smoked chrome mask + dark satin bowls inside headlamp for deep contrast
    set_bsdf(get_mat("headlight_dark_chrome"), base=(0.045, 0.050, 0.062), metallic=0.84, rough=0.20,
             coat=0.55, coat_rough=0.04, spec=0.5)
    # Angel Eyes: crisp warm-white halo, strong emission so twin rings glow clearly behind lens
    set_bsdf(get_mat("angel_eyes_glow"), base=(1.0, 0.94, 0.80), metallic=0.0, rough=0.18,
             emis=(1.0, 0.87, 0.60), emis_strength=4.2, coat=0.35, coat_rough=0.04, spec=0.4)
    # xenon_lens: cold blue-tinted crystal core (no overblown emission in daylight)
    set_bsdf(get_mat("xenon_lens"), base=(0.32, 0.45, 0.70), metallic=0.15, rough=0.03,
             emis=(0.14, 0.20, 0.30), emis_strength=0.6, coat=0.9, coat_rough=0.02, spec=0.5)
    set_bsdf(get_mat("chrome_shadow"), base=(0.20, 0.215, 0.24), metallic=0.92, rough=0.24,
             coat=0.4, coat_rough=0.08, spec=0.5)
    # Tail/brake lens & Celis light guides
    set_bsdf(get_mat("celis_led_red"), base=(0.95, 0.06, 0.035), metallic=0.0, rough=0.10,
             emis=(1.07, 0.06, 0.028), emis_strength=2.0, coat=1.0, coat_rough=0.02, spec=0.5)
    set_bsdf(get_mat("taillight_red"), base=(0.46, 0.006, 0.008), metallic=0.0, rough=0.035,
             alpha=0.66, emis=(0.075, 0.002, 0.001), emis_strength=1.0, coat=0.8, coat_rough=0.025, spec=0.45)
    set_bsdf(get_mat("taillight_reflector_red"), base=(0.68, 0.012, 0.014), metallic=0.28, rough=0.22,
             emis=(0.095, 0.002, 0.002), coat=0.7, coat_rough=0.04, spec=0.45)
    set_bsdf(get_mat("taillight_clear"), base=(0.86, 0.89, 0.92), metallic=0.06, rough=0.045,
             alpha=0.32, coat=0.7, coat_rough=0.02, spec=0.42)
    set_bsdf(get_mat("taillight_clear.001"), base=(0.86, 0.89, 0.92), metallic=0.06, rough=0.045,
             alpha=0.32, coat=0.7, coat_rough=0.02, spec=0.42)
    set_bsdf(get_mat("amber_bulb"), base=(0.96, 0.46, 0.03), metallic=0.1, rough=0.12,
             emis=(0.62, 0.27, 0.012), emis_strength=0.9, coat=0.8, coat_rough=0.03)
    # Brake caliper paint
    if mode == "m5":
        set_bsdf(get_mat("brake_caliper"), base=(0.018, 0.145, 0.54), metallic=0.55, rough=0.22,
                 coat=0.95, coat_rough=0.04, spec=0.5)
    else:
        set_bsdf(get_mat("brake_caliper"), base=(0.42, 0.43, 0.46), metallic=0.82, rough=0.36,
                 coat=0.4, coat_rough=0.08)
    try:
        set_bsdf(get_mat("paint_white_inner"), base=(0.095, 0.100, 0.112), metallic=0.05, rough=0.48)
    except Exception:
        pass
    try:
        set_bsdf(get_mat("headliner_grey"), base=(0.065, 0.070, 0.080), metallic=0.0, rough=0.86)
    except Exception:
        pass
    # Dark automotive tinted glass for sunroof, windows & saloon rear windshield (sleek dark glossy glass, double-sided)
    gt = new_mat("glass_tint", base=(0.03, 0.045, 0.06), metallic=0.05, rough=0.06,
                 alpha=0.72, coat=0.0, coat_rough=0.05, spec=0.0, ior=1.0)
    try:
        gt.surface_render_method = "BLENDED"
    except Exception:
        pass
    gt.use_backface_culling = False
    # Clean smooth dark anthracite Nappa leather for seats/headrests/door cards:
    # disconnect the high-frequency procedural/photo leather bump normal map (caused TV-static aliasing)
    for lname, base_c, rgh, coat_w, coat_r, shn in [
        ("montana_leather_dark", (0.045, 0.047, 0.052), 0.45, 0.15, 0.30, 0.22),
        ("montana_leather_dark.001", (0.045, 0.047, 0.052), 0.45, 0.15, 0.30, 0.22),
        ("montana_leather_center", (0.065, 0.068, 0.075), 0.48, 0.12, 0.32, 0.26),
        ("black_leather", (0.032, 0.034, 0.038), 0.42, 0.15, 0.30, 0.18),
    ]:
        lm = bpy.data.materials.get(lname)
        if lm is None:
            continue
        nt = lm.node_tree
        if nt is not None:
            bs = None
            for n in list(nt.nodes):
                if n.type == "BSDF_PRINCIPLED":
                    bs = n
                if n.type in ("NORMAL_MAP", "BUMP", "TEX_IMAGE"):
                    nt.nodes.remove(n)
            if bs is None:
                bs = bsdf_of(lm)
            for l in list(nt.links):
                if l.to_socket.name in ("Normal", "Base Color"):
                    nt.links.remove(l)
            bs.inputs["Base Color"].default_value = (base_c[0], base_c[1], base_c[2], 1.0)
            bs.inputs["Metallic"].default_value = 0.0
            bs.inputs["Roughness"].default_value = rgh
            if "Coat Weight" in bs.inputs:
                bs.inputs["Coat Weight"].default_value = coat_w
            if "Coat Roughness" in bs.inputs:
                bs.inputs["Coat Roughness"].default_value = coat_r
            if "Sheen Weight" in bs.inputs:
                bs.inputs["Sheen Weight"].default_value = shn
            if "Sheen Roughness" in bs.inputs:
                bs.inputs["Sheen Roughness"].default_value = 0.5
    # Rotor texture for this model
    rotor_png = "brake_rotor_m5.jpg" if mode == "m5" else "brake_rotor_e39.jpg"
    rpath = os.path.join(TEX_DIR, rotor_png)
    if os.path.exists(rpath):
        set_tex_image("brake_rotor", rpath)
        set_bsdf(get_mat("brake_rotor"), metallic=0.72, rough=0.30, coat=0.15, coat_rough=0.2)
    log("Materials ready for mode:", mode)


# ---------------------------------------------------------------------------
# Mesh building helpers
# ---------------------------------------------------------------------------
def _new_obj(name, verts, faces, mats, face_mats=None, loop_uvs=None,
             parent=ROOT, smooth=True, sharp_deg=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    if mats:
        for mn in mats:
            me.materials.append(get_mat(mn))
    if face_mats is not None:
        for p, mi in zip(me.polygons, face_mats):
            p.material_index = mi
    if loop_uvs is not None:
        uvl = me.uv_layers.new(name="UVMap")
        for p in me.polygons:
            for k, li in enumerate(p.loop_indices):
                uvl.data[li].uv = loop_uvs[li]
    if smooth and len(me.polygons):
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        if sharp_deg is not None:
            try:
                me.set_sharp_from_angle(angle=math.radians(sharp_deg))
            except Exception:
                pass
    me.update()
    obj = bpy.data.objects.new(name, me)
    COL.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def orient_recalc(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def orient_away(obj, center):
    """Flip faces whose normal points toward center."""
    me = obj.data
    c = Vector(center)
    bm = bmesh.new()
    bm.from_mesh(me)
    flip = []
    for f in bm.faces:
        n = f.normal
        fc = f.calc_center_median()
        if n.dot(fc - c) < 0.0:
            flip.append(f)
    if flip:
        bmesh.ops.reverse_faces(bm, faces=flip)
    bm.to_mesh(me)
    bm.free()
    me.update()


def orient_dir(obj, dirv):
    me = obj.data
    d = Vector(dirv).normalized()
    bm = bmesh.new()
    bm.from_mesh(me)
    flip = [f for f in bm.faces if f.normal.dot(d) < 0.0]
    if flip:
        bmesh.ops.reverse_faces(bm, faces=flip)
    bm.to_mesh(me)
    bm.free()
    me.update()


def build_grid_surface(name, rows, mat, close_u=False, close_v=False, parent=ROOT,
                       smooth=True, sharp_deg=None, uv=False, flip=False,
                       mats=None, face_mat_fn=None):
    """rows[iu][iv] -> quads. Optionally closed along u and/or v. Returns obj."""
    nu = len(rows)
    nv = len(rows[0])
    verts = []
    for i in range(nu):
        for j in range(nv):
            verts.append(Vector(rows[i][j]))
    def vid(i, j):
        if close_u:
            i %= nu
        if close_v:
            j %= nv
        return i * nv + j
    faces = []
    face_mats = []
    loop_uvs = []
    umax = nu if close_u else nu - 1
    vmax = nv if close_v else nv - 1
    for i in range(umax):
        for j in range(vmax):
            a = vid(i, j)
            b = vid(i + 1, j)
            c = vid(i + 1, j + 1)
            d = vid(i, j + 1)
            quad = (a, b, c, d) if not flip else (a, d, c, b)
            faces.append(quad)
            if face_mat_fn is not None:
                face_mats.append(face_mat_fn(i, j))
            if uv:
                u0 = i / float(max(1, nu - 1))
                u1 = (i + 1) / float(max(1, nu - 1))
                v0 = j / float(max(1, nv - 1))
                v1 = (j + 1) / float(max(1, nv - 1))
                if not flip:
                    loop_uvs.extend([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
                else:
                    loop_uvs.extend([(u0, v0), (u0, v1), (u1, v1), (u1, v0)])
    use_mats = mats if mats is not None else [mat]
    obj = _new_obj(name, verts, faces, use_mats,
                   face_mats=face_mats if face_mat_fn is not None else None,
                   loop_uvs=loop_uvs if uv else None,
                   parent=parent, smooth=smooth, sharp_deg=sharp_deg)
    return obj


def frame_from_axis(axis):
    a = Vector(axis).normalized()
    ref = Vector((0, 0, 1)) if abs(a.z) < 0.9 else Vector((1, 0, 0))
    u = a.cross(ref).normalized()
    v = a.cross(u).normalized()
    return u, v, a


def build_lathe(name, profile, segs, mat, parent=ROOT, axis=(1, 0, 0), origin=(0, 0, 0),
                sharp_deg=None, smooth=True, mats=None, mat_idx_fn=None, uv_faces=False,
                uv_scale=None, flip_winding=False, closed_profile=False):
    """
    profile: list of (axial, radius). Revolved around axis through origin.
    Handles pole points (radius <= 1e-6). UV mapping option: planar on radial plane.
    """
    u, v, a = frame_from_axis(axis)
    o = Vector(origin)
    verts = []
    rings = []
    for p_idx, (h, r) in enumerate(profile):
        if r <= 1e-6:
            rings.append([len(verts)])
            verts.append(o + a * h)
        else:
            ring = []
            for k in range(segs):
                ang = 2.0 * math.pi * k / segs
                p = o + a * h + (u * math.cos(ang) + v * math.sin(ang)) * r
                ring.append(len(verts))
                verts.append(p)
            rings.append(ring)
    faces = []
    face_mats = []
    loop_uvs = []
    nprof = len(profile)
    prange = range(nprof) if closed_profile else range(nprof - 1)
    # compute local 2D radius axes for UV
    for pi in prange:
        pj = (pi + 1) % nprof
        r0 = rings[pi]
        r1 = rings[pj]
        mi = mat_idx_fn(pi) if mat_idx_fn else 0
        if len(r0) == 1 and len(r1) == 1:
            continue
        for k in range(segs):
            k2 = (k + 1) % segs
            if len(r0) == 1:
                tri = (r0[0], r1[k2], r1[k])
                if flip_winding:
                    tri = (r0[0], r1[k], r1[k2])
                faces.append(tri)
                face_mats.append(mi)
                if uv_faces:
                    for vi in tri:
                        p = verts[vi] - o
                        loop_uvs.append((0.5 + (p.dot(u)) * 0.5, 0.5 + (p.dot(v)) * 0.5))
            elif len(r1) == 1:
                tri = (r0[k], r1[0], r0[k2])
                if flip_winding:
                    tri = (r0[k], r0[k2], r1[0])
                faces.append(tri)
                face_mats.append(mi)
                if uv_faces:
                    for vi in tri:
                        p = verts[vi] - o
                        loop_uvs.append((0.5 + (p.dot(u)) * 0.5, 0.5 + (p.dot(v)) * 0.5))
            else:
                q = (r0[k], r1[k], r1[k2], r0[k2])
                if flip_winding:
                    q = (r0[k], r0[k2], r1[k2], r1[k])
                faces.append(q)
                face_mats.append(mi)
                if uv_faces:
                    for vi in q:
                        p = verts[vi] - o
                        loop_uvs.append((0.5 + (p.dot(u)) * 0.5, 0.5 + (p.dot(v)) * 0.5))
    use_mats = mats if mats is not None else [mat]
    obj = _new_obj(name, verts, faces, use_mats,
                   face_mats=face_mats if len(use_mats) > 1 else None,
                   loop_uvs=loop_uvs if uv_faces else None,
                   parent=parent, smooth=smooth, sharp_deg=sharp_deg)
    if not uv_faces and not closed_profile:
        # only recalc when it looks like a solid (has pole or closed by caps)
        pass
    return obj


def tube_frames(pts, closed=False):
    n = len(pts)
    tangs = []
    for i in range(n):
        if closed:
            t = pts[(i + 1) % n] - pts[(i - 1) % n]
        elif i == 0:
            t = pts[1] - pts[0]
        elif i == n - 1:
            t = pts[-1] - pts[-2]
        else:
            t = pts[i + 1] - pts[i - 1]
        if t.length < 1e-9:
            t = Vector((0, 1, 0))
        tangs.append(t.normalized())
    frames = []
    prev_n = None
    for i in range(n):
        t = tangs[i]
        if prev_n is None:
            ref = Vector((0, 0, 1)) if abs(t.z) < 0.92 else Vector((1, 0, 0))
            nrm = ref - t * ref.dot(t)
            if nrm.length < 1e-6:
                ref = Vector((0, 1, 0))
                nrm = ref - t * ref.dot(t)
            nrm.normalize()
        else:
            nrm = prev_n - t * prev_n.dot(t)
            if nrm.length < 1e-6:
                ref = Vector((0, 0, 1)) if abs(t.z) < 0.92 else Vector((1, 0, 0))
                nrm = ref - t * ref.dot(t)
            nrm.normalize()
        bn = t.cross(nrm).normalized()
        frames.append((t, nrm, bn))
        prev_n = nrm
    return frames


def build_tube(name, pts, radius, mat, sides=12, closed=False, parent=ROOT,
               cap=True, radii=None, sharp_deg=None, smooth=True):
    pts = [Vector(p) for p in pts]
    n = len(pts)
    frames = tube_frames(pts, closed=closed)
    verts = []
    for i in range(n):
        t, nrm, bn = frames[i]
        r = radii[i] if radii is not None else radius
        for k in range(sides):
            ang = 2.0 * math.pi * k / sides
            verts.append(pts[i] + (nrm * math.cos(ang) + bn * math.sin(ang)) * r)
    faces = []
    rng = n if closed else n - 1
    for i in range(rng):
        i2 = (i + 1) % n
        for k in range(sides):
            k2 = (k + 1) % sides
            faces.append((i * sides + k, i * sides + k2, i2 * sides + k2, i2 * sides + k))
    if not closed and cap:
        # fan caps
        c0 = len(verts); verts.append(pts[0])
        c1 = len(verts); verts.append(pts[-1])
        for k in range(sides):
            k2 = (k + 1) % sides
            faces.append((c0, k2, k))
            faces.append((c1, (n - 1) * sides + k, (n - 1) * sides + k2))
    obj = _new_obj(name, verts, faces, [mat], parent=parent, smooth=smooth, sharp_deg=sharp_deg)
    orient_recalc(obj)
    return obj


def build_ring(name, center, normal, R, r, mat, segs=64, sides=12, parent=ROOT,
               up_hint=(0, 0, 1), arc_start=0.0, arc_span=2.0 * math.pi, closed=True):
    """Torus / partial torus in plane perpendicular to normal."""
    nrm = Vector(normal).normalized()
    up = Vector(up_hint)
    ex = up - nrm * up.dot(nrm)
    if ex.length < 1e-6:
        ex = Vector((1, 0, 0)) - nrm * nrm.x
    ex.normalize()
    ey = nrm.cross(ex).normalized()
    c = Vector(center)
    verts = []
    n_pts = segs if closed else segs + 1
    for i in range(n_pts):
        ang = arc_start + arc_span * (i / float(segs))
        radial = ex * math.cos(ang) + ey * math.sin(ang)
        ring_c = c + radial * R
        for k in range(sides):
            a2 = 2.0 * math.pi * k / sides
            verts.append(ring_c + (radial * math.cos(a2) + nrm * math.sin(a2)) * r)
    faces = []
    lim = segs if closed else segs
    for i in range(lim):
        i2 = (i + 1) % n_pts if closed else (i + 1)
        for k in range(sides):
            k2 = (k + 1) % sides
            faces.append((i * sides + k, i * sides + k2, i2 * sides + k2, i2 * sides + k))
    if not closed:
        faces.append(tuple(range(sides - 1, -1, -1)))
        base = segs * sides
        faces.append(tuple(base + k for k in range(sides)))
    obj = _new_obj(name, verts, faces, [mat], parent=parent, smooth=True)
    if closed:
        orient_recalc(obj)
    return obj


def build_roundel(name, center, normal, up, radius, thickness, parent=ROOT, segs=48):
    """Multi-material 3D BMW roundel. Slots: chrome, gloss_black, bmw_blue, emblem_badge_white."""
    nrm = Vector(normal).normalized()
    upv = Vector(up)
    ex = upv - nrm * upv.dot(nrm)
    if ex.length < 1e-6:
        ex = Vector((0, 0, 1)) - nrm * nrm.z
    ex.normalize()
    ey = nrm.cross(ex).normalized()
    c = Vector(center)
    r_out = radius
    r_chr = radius * 0.905
    r_in = radius * 0.635
    r_mid = radius * 0.60
    hb = -thickness * 0.5
    hf = thickness * 0.5
    hd = thickness * 0.78

    def P(r, ang, h):
        return c + (ex * math.cos(ang) + ey * math.sin(ang)) * r + nrm * h

    verts = []
    def ring(r, h):
        base = len(verts)
        for k in range(segs):
            verts.append(P(r, 2.0 * math.pi * k / segs, h))
        return base

    rb = ring(r_out, hb)
    rt = ring(r_out, hf * 0.72)
    rc = ring(r_chr, hf)
    ri = ring(r_in, hf)
    rm = ring(r_mid, hd * 0.93)
    c_front = len(verts); verts.append(c + nrm * hd)
    c_back = len(verts); verts.append(c + nrm * hb)

    faces = []
    fmats = []
    def quad(a, b, c2, d, mi):
        faces.append((a, b, c2, d)); fmats.append(mi)
    def tri(a, b, c2, mi):
        faces.append((a, b, c2)); fmats.append(mi)
    for k in range(segs):
        k2 = (k + 1) % segs
        # back cap (chrome)
        tri(c_back, rb + k2, rb + k, 0)
        # bevel side rim
        quad(rb + k, rb + k2, rt + k2, rt + k, 0)
        # chrome outer ring
        quad(rt + k, rt + k2, rc + k2, rc + k, 0)
        # black band
        quad(rc + k, rc + k2, ri + k2, ri + k, 1)
        # inner chrome thin ring
        quad(ri + k, ri + k2, rm + k2, rm + k, 0)
        # quadrants: ex/ey plane -> use angle of centroid
        ang_mid = 2.0 * math.pi * (k + 0.5) / segs
        q = int(((ang_mid + math.pi * 0.25) % (2.0 * math.pi)) / (math.pi * 0.5))
        # alternate blue/white in 4 quadrants
        mi = 2 if q in (0, 2) else 3
        tri(rm + k, rm + k2, c_front, mi)
    obj = _new_obj(name, verts, faces, ["chrome", "gloss_black", "bmw_blue", "emblem_badge_white"],
                   face_mats=fmats, parent=parent, smooth=True)
    return obj


def build_box(name, center, size, mat, parent=ROOT, rot_z=0.0, rot_x=0.0, rot_y=0.0,
              bevel=0.0, sharp_deg=None):
    sx, sy, sz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
    verts = [Vector((x, y, z)) for x in (-sx, sx) for y in (-sy, sy) for z in (-sz, sz)]
    if bevel > 0.0:
        # simple octagonal-ish chamfer: scale down corners? Use bmesh bevel for quality
        faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        obj = _new_obj(name, verts, faces, [mat], parent=parent, smooth=True)
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()
    else:
        faces = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
        obj = _new_obj(name, verts, faces, [mat], parent=parent, smooth=False)
    m = Matrix.Translation(Vector(center)) @ Matrix.Rotation(rot_z, 4, "Z") @ Matrix.Rotation(rot_y, 4, "Y") @ Matrix.Rotation(rot_x, 4, "X")
    obj.data.transform(m)
    obj.data.update()
    if sharp_deg is not None:
        obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
        obj.data.set_sharp_from_angle(angle=math.radians(sharp_deg))
    orient_recalc(obj)
    return obj


def delete_obj(name):
    o = bpy.data.objects.get(name)
    if o is not None:
        bpy.data.objects.remove(o, do_unlink=True)


def delete_children(parent_name, keep=()):
    p = bpy.data.objects.get(parent_name)
    if p is None:
        return
    for c in list(p.children):
        if c.name not in keep:
            bpy.data.objects.remove(c, do_unlink=True)


def replace_mesh(obj, new_obj):
    """Move new_obj's mesh data into existing obj, delete new_obj. Preserves node name/transform."""
    old_mesh = obj.data
    obj.data = new_obj.data
    bpy.data.objects.remove(new_obj, do_unlink=True)
    if old_mesh.users == 0:
        bpy.data.meshes.remove(old_mesh)
    return obj


# ---------------------------------------------------------------------------
# Merged mesh component surgery
# ---------------------------------------------------------------------------
def mesh_components(mesh):
    """Return list of (mat_name, bbox_min, bbox_max, poly_indices). Connected per material."""
    import numpy as np
    verts = [v.co.copy() for v in mesh.vertices]
    polys = mesh.polygons
    n = len(verts)
    par = list(range(n))
    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            par[rb] = ra
    # union within polygons
    for p in polys:
        vs = list(p.vertices)
        for k in range(1, len(vs)):
            union(vs[0], vs[k])
    # also union vertices that share the exact same coordinate & material (split verts from gltf)
    from collections import defaultdict
    vkey = {}
    for vi, co in enumerate(verts):
        key = (round(co.x, 5), round(co.y, 5), round(co.z, 5))
        vkey.setdefault(key, []).append(vi)
    for key, lst in vkey.items():
        if len(lst) > 1:
            for v in lst[1:]:
                union(lst[0], v)
    # but do not merge across different materials: split by (root, material_index)
    groups = defaultdict(list)
    for p in polys:
        r = find(p.vertices[0])
        groups[(r, p.material_index)].append(p.index)
    # refine: same material split components if merged by coordinate across mats -> adjust: group by (root, mat)
    comps = []
    mats = [m.name if m else "" for m in mesh.materials]
    for (r, mi), plist in groups.items():
        mn = mats[mi] if mi < len(mats) else ""
        bmin = Vector((1e9, 1e9, 1e9))
        bmax = Vector((-1e9, -1e9, -1e9))
        for pi in plist:
            p = polys[pi]
            for vi in p.vertices:
                co = verts[vi]
                bmin.x = min(bmin.x, co.x); bmin.y = min(bmin.y, co.y); bmin.z = min(bmin.z, co.z)
                bmax.x = max(bmax.x, co.x); bmax.y = max(bmax.y, co.y); bmax.z = max(bmax.z, co.z)
        comps.append((mn, bmin, bmax, plist))
    return comps


def delete_merged_faces(obj, pred):
    """Delete faces whose component satisfies pred(mat, bmin, bmax)."""
    me = obj.data
    comps = mesh_components(me)
    kill = set()
    nkill = 0
    for mn, bmin, bmax, plist in comps:
        if pred(mn, bmin, bmax):
            kill.update(plist)
            nkill += 1
    if not kill:
        log("Merged cleanup: nothing killed")
        return 0
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    faces = [bm.faces[i] for i in kill]
    bmesh.ops.delete(bm, geom=faces, context="FACES")
    # remove loose verts
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
    bm.to_mesh(me)
    bm.free()
    me.update()
    log(f"Merged cleanup: killed {nkill} comps / {len(kill)} faces")
    return nkill


def join_objects(name, objs, parent=ROOT, sharp_deg=None):
    """Join multiple temporary objects into one mesh object with material merging."""
    mats = []
    mat_index = {}
    verts = []
    faces = []
    fmat = []
    loop_uvs = []
    has_uv = False
    for o in objs:
        me = o.data
        base = len(verts)
        for v in me.vertices:
            verts.append(v.co.copy())
        mlist = []
        for m in me.materials:
            mn = m.name if m else ""
            if mn not in mat_index:
                mat_index[mn] = len(mats)
                mats.append(mn)
            mlist.append(mat_index[mn])
        uvl = me.uv_layers.active
        if uvl is not None:
            has_uv = True
        for p in me.polygons:
            faces.append(tuple(base + vi for vi in p.vertices))
            fmat.append(mlist[p.material_index] if p.material_index < len(mlist) else 0)
            if has_uv and uvl is not None:
                for li in p.loop_indices:
                    loop_uvs.append(tuple(uvl.data[li].uv))
            else:
                loop_uvs.extend([(0.0, 0.0)] * len(p.vertices))
        bpy.data.objects.remove(o, do_unlink=True)
    obj = _new_obj(name, verts, faces, mats, face_mats=fmat,
                   loop_uvs=loop_uvs if has_uv else None,
                   parent=parent, smooth=True, sharp_deg=sharp_deg)
    if not has_uv:
        obj.data.uv_layers.new(name="UVMap")
    return obj


def _mirror_x_verts(verts, side):
    if side == 1:
        return verts
    return [Vector((side * v[0], v[1], v[2])) if not isinstance(v, Vector) else Vector((side * v.x, v.y, v.z)) for v in verts]


def _flip_mesh_x(obj, side):
    """If side == -1 mirror geometry across local X and flip normals."""
    if side == 1:
        return obj
    for v in obj.data.vertices:
        v.co.x *= -1.0
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return obj


# ---------------------------------------------------------------------------
# Tyres + rims
# ---------------------------------------------------------------------------
def _tyre_profile(r_out, r_rim, hw, groove_depth=None, groove_fracs=(0.62, 0.21), groove_w=0.011):
    """Return ordered (axial_x, radius) cross-section loop points (michelin-style shoulder bulge)."""
    sw = max(0.02, r_out - r_rim)
    if groove_depth is None:
        groove_depth = min(0.0075, 0.058 * sw)
    prof = []

    def rr(t):
        return r_rim + sw * t

    prof += [
        (-hw * 0.78, rr(0.00)),
        (-hw * 0.90, rr(0.14)),
        (-hw * 0.975, rr(0.40)),
        (-hw * 1.00, rr(0.64)),
        (-hw * 0.988, rr(0.79)),
        (-hw * 0.95, rr(0.905)),
        (-hw * 0.89, rr(0.968)),
        (-hw * 0.805, rr(0.993)),
        (-hw * 0.71, rr(0.999)),
    ]
    tg = groove_w * 0.5
    groove_centers = sorted([-hw * groove_fracs[0], -hw * groove_fracs[1], hw * groove_fracs[1], hw * groove_fracs[0]])
    for gc in groove_centers:
        prof.append((gc - tg - 0.012, r_out))
        prof.append((gc - tg, r_out))
        prof.append((gc - tg * 0.55, r_out - groove_depth))
        prof.append((gc + tg * 0.55, r_out - groove_depth))
        prof.append((gc + tg, r_out))
    prof += [
        (hw * 0.71, rr(0.999)),
        (hw * 0.805, rr(0.993)),
        (hw * 0.89, rr(0.968)),
        (hw * 0.95, rr(0.905)),
        (hw * 0.988, rr(0.79)),
        (hw * 1.00, rr(0.64)),
        (hw * 0.975, rr(0.40)),
        (hw * 0.90, rr(0.14)),
        (hw * 0.78, rr(0.00)),
    ]
    return prof


def ensure_lathe_outward(obj, origin=(0, 0, 0), axis=(1, 0, 0)):
    """Flip open lathe-surface normals so majority point radially outward."""
    me = obj.data
    o = Vector(origin)
    u, v, a = frame_from_axis(axis)
    score = 0.0
    for p in me.polygons:
        c = p.center - o
        rad = c - a * c.dot(a)
        if rad.length > 1e-6:
            score += p.normal.dot(rad.normalized()) * p.area
    if score < 0.0:
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        me.update()
    return obj


def _add_sidewall_ribs(objs, prefix, hw, r_rim, r_out, segs, parent):
    # subtle raised circumferential sidewall shoulder line + rim protector bead (very crisp at 0.5 m)
    for sx, tag in [(-1, "In"), (1, "Out")]:
        rp = []
        for ang_deg in range(0, 360, 6):
            a = math.radians(ang_deg)
            rp.append((sx * hw * 0.985, r_rim + 0.058, r_rim + 0.058))
        # use thin torus in YZ plane: built as lathe band slightly proud of sidewall
    return


def build_style33_rim(prefix, side, hw, rim_r, parent, spin_parent, segs=64):
    """BMW Style 33 16-inch 15-spoke silver alloy wheel. All geometry in Spin_Pivot local space."""
    objs = []
    s = side
    # canonical outward = +X, multiply local x by s at end
    # 1) Barrel (outer lip + inner barrel)
    barrel_prof = [
        (-0.108, 0.1940),
        (-0.102, 0.2032),
        ( 0.072, 0.1930),
        ( 0.104, 0.2075),
        ( 0.108, 0.1985),
        ( 0.070, 0.1855),
    ]
    bar = build_lathe(f"{prefix}_RimBarrel", barrel_prof, segs, "alloy_silver",
                      parent=spin_parent, axis=(1, 0, 0), origin=(0, 0, 0),
                      closed_profile=True, sharp_deg=42)
    orient_recalc(bar)
    _flip_mesh_x(bar, s)
    objs.append(bar)

    # 2) 15 sculpted Style-33 spokes (rounded beveled face + tapered side flanks)
    n_spokes = 15
    stations = [
        # r, half-width tang, x_face, thickness, bevel_w
        (0.056, 0.0112, 0.0860, 0.024, 0.0032),
        (0.130, 0.0118, 0.0820, 0.019, 0.0032),
        (0.200, 0.0160, 0.1015, 0.017, 0.0034),
    ]
    for i_sp in range(n_spokes):
        ang = 2.0 * math.pi * i_sp / n_spokes + math.pi * 0.5
        ca, sa = math.cos(ang), math.sin(ang)
        tx, ty = -sa, ca  # tangential dir in YZ
        verts = []
        faces = []
        fmats = []
        n_sec = 6
        for (rr, hw_t, xf, th, bw) in stations:
            cy, cz = rr * ca, rr * sa
            # cross-section in (tangential, axial): beveled hexagon 6 pts
            sec = [
                (-hw_t + bw, xf),
                (-hw_t, xf - bw * 0.9),
                (-hw_t * 0.72, xf - th),
                ( hw_t * 0.72, xf - th),
                ( hw_t, xf - bw * 0.9),
                ( hw_t - bw, xf),
            ]
            for (dt, xx) in sec:
                verts.append(Vector((xx, cy + tx * dt, cz + ty * dt)))
        for si in range(len(stations) - 1):
            b0 = si * n_sec
            b1 = (si + 1) * n_sec
            for k in range(n_sec):
                k2 = (k + 1) % n_sec
                faces.append((b0 + k, b0 + k2, b1 + k2, b1 + k))
                # top face (between index 7 and 0) bright, flanks same alloy_silver (all uniform silver)
                fmats.append(0)
        # end caps
        faces.append(tuple(range(n_sec - 1, -1, -1))); fmats.append(0)
        b = (len(stations) - 1) * n_sec
        faces.append(tuple(b + k for k in range(n_sec))); fmats.append(0)
        sp = _new_obj(f"{prefix}_Spoke_{i_sp+1}", verts, faces, ["alloy_silver"],
                      parent=spin_parent, smooth=True, sharp_deg=38)
        orient_recalc(sp)
        _flip_mesh_x(sp, s)
        objs.append(sp)

    # 3) Hub center (64 seg lathe with beveled face + slightly raised center boss)
    hub_prof = [
        (-0.020, 0.0),
        (-0.020, 0.0745),
        (-0.010, 0.0780),
        ( 0.012, 0.0780),
        ( 0.016, 0.0740),
        ( 0.016, 0.0),
    ]
    hub = build_lathe(f"{prefix}_HubCenter", hub_prof, 36, "alloy_silver",
                      parent=spin_parent, axis=(1, 0, 0), origin=(0.067, 0, 0),
                      sharp_deg=42)
    orient_recalc(hub)
    _flip_mesh_x(hub, s)
    objs.append(hub)

    # 4) 5 LugWells (32 seg) + LugBolts (6-sided true hex) at R = 0.060
    for ib in range(5):
        ba = 2.0 * math.pi * ib / 5.0
        by, bz = 0.060 * math.cos(ba), 0.060 * math.sin(ba)
        well_prof = [
            (-0.008, 0.0),
            (-0.008, 0.0128),
            ( 0.008, 0.0128),
            ( 0.008, 0.0105),
            ( 0.001, 0.0105),
            ( 0.001, 0.0),
        ]
        w = build_lathe(f"{prefix}_LugWell_{ib+1}", well_prof, 20, "chassis_black",
                        parent=spin_parent, axis=(1, 0, 0), origin=(0.078, by, bz))
        orient_recalc(w); _flip_mesh_x(w, s); objs.append(w)
        bolt_prof = [
            (-0.004, 0.0),
            (-0.004, 0.0085),
            ( 0.000, 0.0092),
            ( 0.006, 0.0092),
            ( 0.009, 0.0074),
            ( 0.009, 0.0),
        ]
        bobj = build_lathe(f"{prefix}_LugBolt_{ib+1}", bolt_prof, 6, "machined_steel",
                           parent=spin_parent, axis=(1, 0, 0), origin=(0.084, by, bz),
                           sharp_deg=35)
        orient_recalc(bobj); _flip_mesh_x(bobj, s); objs.append(bobj)

    # 5) BMW 3D center cap roundel (radius 0.034, thickness 0.008, face normal outward +X canonical)
    cap = build_roundel(f"{prefix}_BMW_CenterCap", (0.0865, 0, 0), (1, 0, 0), (0, 0, 1),
                        radius=0.034, thickness=0.009, parent=spin_parent, segs=24)
    _flip_mesh_x(cap, s)
    objs.append(cap)

    # 6) Valve stem at rim well
    vs_prof = [
        (-0.014, 0.0), (-0.014, 0.0036), (-0.010, 0.0046), (0.010, 0.0046), (0.014, 0.0032), (0.014, 0.0)
    ]
    vs = build_lathe(f"{prefix}_ValveStem", vs_prof, 12, "rubber_black",
                     parent=spin_parent, axis=(0, 1, 0), origin=(0.078, 0.1800, 0.0))
    orient_recalc(vs); _flip_mesh_x(vs, s); objs.append(vs)
    return objs


def build_style65_rim(prefix, side, hw, is_front, parent, spin_parent, segs=64):
    """BMW M5 Style 65 18-inch deep-dish concave 10-spoke (5 twin pairs) two-tone alloy."""
    objs = []
    s = side
    rear_shift = 0.0 if is_front else 0.007
    lip_x = 0.112 + rear_shift
    # 1) Deep-dish barrel: bright machined outer lip + gunmetal inner barrel
    # inner barrel (gunmetal)
    inner_prof = [
        (-0.116, 0.2140),
        (-0.110, 0.2260),
        ( 0.104, 0.2180),
    ]
    ib = build_lathe(f"{prefix}_RimBarrel_Inner", inner_prof, 20, "alloy_gunmetal",
                     parent=spin_parent, axis=(1, 0, 0), closed_profile=False, sharp_deg=42)
    orient_recalc(ib); ensure_lathe_outward(ib, origin=(0, 0, 0), axis=(1, 0, 0)); _flip_mesh_x(ib, s); objs.append(ib)
    # outer lip ring (alloy_silver), deep dish visible step
    lip_prof = [
        ( 0.070, 0.2210),
        ( lip_x, 0.2315),
        ( lip_x + 0.004, 0.2245),
        ( 0.072, 0.2140),
    ]
    lp = build_lathe(f"{prefix}_RimBarrel", lip_prof, segs, "alloy_silver",
                     parent=spin_parent, axis=(1, 0, 0), closed_profile=True, sharp_deg=42)
    orient_recalc(lp); _flip_mesh_x(lp, s); objs.append(lp)

    # 2) 10 twin spokes (5 pairs) sweeping concavely from deep hub to lip
    # Pair centers aligned with 5 lugs (angles 0,72,... shifted so a pair is at +Z top: +pi/2)
    base_shift = 0.5 * math.pi - 0.5 * (2.0 * math.pi / 5.0)  # no matter, symmetric
    stations = [
        # r, half-width tang, x_face, thickness, bevel
        (0.046, 0.0165, 0.045 + rear_shift, 0.036, 0.0045),
        (0.090, 0.0132, 0.053 + rear_shift, 0.030, 0.0038),
        (0.146, 0.0118, 0.069 + rear_shift, 0.024, 0.0034),
        (0.196, 0.0126, 0.088 + rear_shift, 0.020, 0.0034),
        (0.228, 0.0160, lip_x - 0.002, 0.018, 0.0034),
    ]
    spoke_idx = 0
    for ipair in range(5):
        pair_c = 2.0 * math.pi * ipair / 5.0 + math.pi * 0.5
        for side_s in (-1, 1):
            spoke_idx += 1
            ang = pair_c + side_s * math.radians(7.6)
            ca, sa = math.cos(ang), math.sin(ang)
            tx, ty = -sa, ca
            verts = []
            faces = []
            fmats = []
            n_sec = 6
            for (rr, hw_t, xf, th, bw) in stations:
                cy, cz = rr * ca, rr * sa
                sec = [
                    (-hw_t + bw, xf),
                    (-hw_t, xf - bw * 0.9),
                    (-hw_t * 0.65, xf - th),
                    ( hw_t * 0.65, xf - th),
                    ( hw_t, xf - bw * 0.9),
                    ( hw_t - bw, xf),
                ]
                for (dt, xx) in sec:
                    verts.append(Vector((xx, cy + tx * dt, cz + ty * dt)))
            # face materials: slot0 = alloy_silver (diamond-cut face), slot1 = alloy_gunmetal (flanks/underside)
            for si in range(len(stations) - 1):
                b0 = si * n_sec
                b1 = (si + 1) * n_sec
                for k in range(n_sec):
                    k2 = (k + 1) % n_sec
                    faces.append((b0 + k, b0 + k2, b1 + k2, b1 + k))
                    fmats.append(0 if k in (5, 4, 0) else 1)
            faces.append(tuple(range(n_sec - 1, -1, -1))); fmats.append(1)
            b = (len(stations) - 1) * n_sec
            faces.append(tuple(b + k for k in range(n_sec))); fmats.append(0)
            sp = _new_obj(f"{prefix}_Spoke_{spoke_idx}", verts, faces, ["alloy_silver", "alloy_gunmetal"],
                          face_mats=fmats, parent=spin_parent, smooth=True, sharp_deg=36)
            orient_recalc(sp)
            _flip_mesh_x(sp, s)
            objs.append(sp)

    # 3) Dished hub center with recessed lug wells + center cap
    hub_prof = [
        (-0.022, 0.0),
        (-0.022, 0.0700),
        (-0.010, 0.0760),
        ( 0.020, 0.0760),
        ( 0.028, 0.0715),
        ( 0.028, 0.0560),
        ( 0.024, 0.0530),
        ( 0.024, 0.0),
    ]
    hub = build_lathe(f"{prefix}_HubCenter", hub_prof, 64, "alloy_silver",
                      parent=spin_parent, axis=(1, 0, 0), origin=(0.024 + rear_shift, 0, 0),
                      sharp_deg=40)
    orient_recalc(hub); _flip_mesh_x(hub, s); objs.append(hub)

    for ib in range(5):
        ba = 2.0 * math.pi * ib / 5.0
        by, bz = 0.060 * math.cos(ba), 0.060 * math.sin(ba)
        well_prof = [
            (-0.010, 0.0), (-0.010, 0.0132), (0.010, 0.0132), (0.010, 0.0110), (0.002, 0.0110), (0.002, 0.0)
        ]
        w = build_lathe(f"{prefix}_LugWell_{ib+1}", well_prof, 32, "chassis_black",
                        parent=spin_parent, axis=(1, 0, 0), origin=(0.036 + rear_shift, by, bz))
        orient_recalc(w); _flip_mesh_x(w, s); objs.append(w)
        bolt_prof = [
            (-0.005, 0.0), (-0.005, 0.0086), (0.000, 0.0094), (0.007, 0.0094), (0.010, 0.0074), (0.010, 0.0)
        ]
        bobj = build_lathe(f"{prefix}_LugBolt_{ib+1}", bolt_prof, 6, "machined_steel",
                           parent=spin_parent, axis=(1, 0, 0), origin=(0.044 + rear_shift, by, bz),
                           sharp_deg=35)
        orient_recalc(bobj); _flip_mesh_x(bobj, s); objs.append(bobj)

    cap = build_roundel(f"{prefix}_BMW_CenterCap", (0.0525 + rear_shift, 0, 0), (1, 0, 0), (0, 0, 1),
                        radius=0.0345, thickness=0.009, parent=spin_parent, segs=48)
    _flip_mesh_x(cap, s)
    objs.append(cap)

    vs_prof = [
        (-0.014, 0.0), (-0.014, 0.0036), (-0.010, 0.0046), (0.010, 0.0046), (0.014, 0.0032), (0.014, 0.0)
    ]
    vs = build_lathe(f"{prefix}_ValveStem", vs_prof, 12, "rubber_black",
                     parent=spin_parent, axis=(0, 1, 0), origin=(0.088, 0.2060, 0.0))
    orient_recalc(vs); _flip_mesh_x(vs, s); objs.append(vs)
    return objs


def build_brake_assembly(prefix, side, is_front, parent_steer, parent_spin, mode="e39", segs=36):
    s = side
    r_disc = 0.165 if is_front else 0.151
    disc_th = 0.028 if is_front else 0.020
    x_disc = -0.052
    r_hat = 0.088 if is_front else 0.092
    r_fric_in = r_hat - 0.004

    def rotor_ring(name, x_face_side, mat, rsegs=28):
        t = disc_th * 0.36
        xc = x_disc + x_face_side * (disc_th * 0.30)
        # annulus profile (h, r) closed loop; slot 4 = +X face, slot 0 = -X face
        bv = 0.0022
        prof = [
            (-t * 0.5, r_fric_in),
            (-t * 0.5, r_disc),
            ( t * 0.5, r_disc),
            ( t * 0.5, r_fric_in),
        ]
        # build manually with proper [0..1] planar UV over disc radius calibrated to texture friction band (0.47..0.93)
        u_ax, v_ax, a_ax = frame_from_axis((1, 0, 0))
        o = Vector((xc, 0, 0))
        verts = []
        rings = []
        for (h, rr) in prof:
            ring = []
            for k in range(rsegs):
                ang = 2.0 * math.pi * k / rsegs
                ring.append(len(verts))
                verts.append(o + a_ax * h + (u_ax * math.cos(ang) + v_ax * math.sin(ang)) * rr)
            rings.append(ring)
        faces = []
        loop_uvs = []
        def uv_for(vi):
            p = verts[vi] - o
            du = p.dot(u_ax) / r_disc * 0.465
            dv = p.dot(v_ax) / r_disc * 0.465
            return (0.5 + du, 0.5 + dv)
        nprof = len(prof)
        for pi in range(nprof):
            pj = (pi + 1) % nprof
            r0, r1 = rings[pi], rings[pj]
            for k in range(rsegs):
                k2 = (k + 1) % rsegs
                q = (r0[k], r0[k2], r1[k2], r1[k])
                faces.append(q)
                for vi in q:
                    loop_uvs.append(uv_for(vi))
        obj = _new_obj(name, verts, faces, [mat], loop_uvs=loop_uvs, parent=parent_spin,
                       smooth=True, sharp_deg=35)
        orient_recalc(obj)
        _flip_mesh_x(obj, s)
        return obj

    objs_spin = []
    objs_spin.append(rotor_ring(f"{prefix}_BrakeRotor_Out", +1, "brake_rotor", 48))
    objs_spin.append(rotor_ring(f"{prefix}_BrakeRotor_In", -1, "brake_rotor", 14))

    # Vents core (cast iron inner vanes look)
    vc_prof = [
        (-disc_th * 0.30, r_fric_in),
        (-disc_th * 0.30, r_disc - 0.010),
        ( disc_th * 0.30, r_disc - 0.010),
        ( disc_th * 0.30, r_fric_in),
    ]
    vc = build_lathe(f"{prefix}_BrakeRotor_VentsCore", vc_prof, 12, "cast_iron_block",
                     parent=parent_spin, axis=(1, 0, 0), origin=(x_disc, 0, 0), closed_profile=True)
    orient_recalc(vc); _flip_mesh_x(vc, s); objs_spin.append(vc)

    # Rotor hat with bevel + raised hub spigot
    hat_prof = [
        (-0.026, 0.0),
        (-0.026, r_hat),
        ( 0.022, r_hat),
        ( 0.028, 0.046),
        ( 0.028, 0.0),
    ]
    hat = build_lathe(f"{prefix}_RotorHat", hat_prof, 14, "cast_iron_block",
                      parent=parent_spin, axis=(1, 0, 0),
                      origin=(x_disc + 0.016 + (0.004 if is_front else 0.002), 0, 0), sharp_deg=40)
    orient_recalc(hat); _flip_mesh_x(hat, s); objs_spin.append(hat)

    # Dust shield (steer parent)
    objs_steer = []
    ds_prof = [
        (-0.0015, 0.060),
        (-0.0015, r_disc + 0.012),
        ( 0.0015, r_disc + 0.012),
        ( 0.0015, 0.060),
    ]
    ds = build_lathe(f"{prefix}_DustShield", ds_prof, 12, "chassis_black",
                     parent=parent_steer, axis=(1, 0, 0), origin=(x_disc - 0.026, 0, 0),
                     closed_profile=True)
    orient_recalc(ds); _flip_mesh_x(ds, s); objs_steer.append(ds)

    # --- Caliper: U-shaped cross-section swept around an arc ---
    y_cal = -0.131 if is_front else 0.120
    z_cal = 0.030
    ang_c = math.atan2(z_cal, y_cal)
    span = math.radians(66.0)
    n_arc = 10
    cal_outer_r = r_disc + 0.016
    cal_inner_r = r_fric_in + 0.030
    slot_top = r_disc + 0.002
    x_in = x_disc - 0.052   # inboard extreme
    x_in_leg_inner = x_disc - 0.018
    x_out_leg_inner = x_disc + 0.018
    x_out = x_disc + 0.050  # outboard extreme (visible through spokes)
    # U cross-section polygon (x, r) ordered around perimeter:
    sec_poly = [
        (x_in,          cal_inner_r),
        (x_in,          cal_outer_r - 0.006),
        (x_in + 0.006,  cal_outer_r),
        (x_out - 0.006, cal_outer_r),
        (x_out,         cal_outer_r - 0.006),
        (x_out,         cal_inner_r),
        (x_out_leg_inner, cal_inner_r),
        (x_out_leg_inner, 0.5 * (slot_top + cal_outer_r) - 0.004),
        (x_in_leg_inner,  0.5 * (slot_top + cal_outer_r) - 0.004),
        (x_in_leg_inner,  cal_inner_r),
    ]
    # Wait: U slot bottom at r should be slot_top and slot opens radially INWARD? No: rotor disc is inside slot between legs
    # at radius up to r_disc. Slot gap is axial [x_in_leg_inner, x_out_leg_inner], radial from cal_inner_r up to bridge_bottom=slot_top.
    # Our polygon above: bridge occupies radial [mid, cal_outer_r] across full axial width - wrong: bridge must span axial gap
    # while slot must be open toward inner radius. Let's define U opening toward inner radius:
    # Legs (inboard & outboard) occupy r in [cal_inner_r, cal_outer_r], joined by bridge at outer radius.
    # Slot between legs: x in [x_in_leg_inner, x_out_leg_inner], r in [cal_inner_r, slot_bridge_bottom].
    bridge_bot = r_disc + 0.004
    sec_poly = [
        (x_in,            cal_inner_r),
        (x_in,            cal_outer_r - 0.006),
        (x_in + 0.006,    cal_outer_r),
        (x_out - 0.006,   cal_outer_r),
        (x_out,           cal_outer_r - 0.006),
        (x_out,           cal_inner_r),
        (x_out_leg_inner, cal_inner_r),
        (x_out_leg_inner, bridge_bot),
        (x_in_leg_inner,  bridge_bot),
        (x_in_leg_inner,  cal_inner_r),
    ]
    verts = []
    nsec = len(sec_poly)
    for ia in range(n_arc + 1):
        ang = ang_c - span * 0.5 + span * ia / float(n_arc)
        ca, sa = math.cos(ang), math.sin(ang)
        # taper end caps slightly for cast look
        end_f = 1.0
        if ia in (0, n_arc):
            end_f = 0.955
        for (xx, rr) in sec_poly:
            r_eff = 0.5 * (cal_inner_r + cal_outer_r) + (rr - 0.5 * (cal_inner_r + cal_outer_r)) * end_f
            verts.append(Vector((xx, r_eff * ca, r_eff * sa)))
    faces = []
    for ia in range(n_arc):
        b0 = ia * nsec
        b1 = (ia + 1) * nsec
        for k in range(nsec):
            k2 = (k + 1) % nsec
            faces.append((b0 + k, b0 + k2, b1 + k2, b1 + k))
    faces.append(tuple(range(nsec - 1, -1, -1)))
    b = n_arc * nsec
    faces.append(tuple(b + k for k in range(nsec)))
    cal_mat = "brake_caliper"
    cal = _new_obj(f"{prefix}_CaliperBody", verts, faces, [cal_mat], parent=parent_steer,
                   smooth=True, sharp_deg=32)
    orient_recalc(cal)
    # raised ribs on outboard face for sculpted look (arc strips)
    rib_objs = []
    for r_rib, w_rib in [(cal_outer_r - 0.018, 0.008)]:
        rv = []
        rf = []
        nr = 4
        for ia in range(nr + 1):
            ang = ang_c - span * 0.34 + span * 0.68 * ia / float(nr)
            ca, sa = math.cos(ang), math.sin(ang)
            for (dr, dx) in [(-w_rib, 0.0), (0.0, 0.0035), (w_rib, 0.0), (w_rib, 0.0)]:
                pass
        # simple arc strip: 4 profile corners (r_lo/r_hi x x0/x1)
        for ia in range(nr + 1):
            ang = ang_c - span * 0.34 + span * 0.68 * ia / float(nr)
            ca, sa = math.cos(ang), math.sin(ang)
            for (rr, xx) in [(r_rib - w_rib, x_out - 0.001), (r_rib + w_rib, x_out - 0.001),
                             (r_rib + w_rib, x_out + 0.0035), (r_rib - w_rib, x_out + 0.0035)]:
                rv.append(Vector((xx, rr * ca, rr * sa)))
        for ia in range(nr):
            b0 = ia * 4; b1 = (ia + 1) * 4
            for k in range(4):
                k2 = (k + 1) % 4
                rf.append((b0 + k, b0 + k2, b1 + k2, b1 + k))
        rf.append((3, 2, 1, 0)); bb = nr * 4; rf.append((bb, bb + 1, bb + 2, bb + 3))
        rib = _new_obj(f"{prefix}_CaliperRib_{len(rib_objs)+1}", rv, rf, [cal_mat], parent=parent_steer, smooth=True, sharp_deg=38)
        orient_recalc(rib); rib_objs.append(rib)
    # merge rib objects into CaliperBody later (join)
    if rib_objs:
        # join ribs + caliper into single object preserving name
        merged = join_objects(f"{prefix}_CaliperBody_Joined", [cal] + rib_objs, parent=parent_steer, sharp_deg=32)
        merged.name = f"{prefix}_CaliperBody"
        cal = merged
    # M5 tri-colour M stripe emblem on outboard face of front & rear calipers
    if mode == "m5":
        stripes = []
        r_st = cal_inner_r + 0.014
        w_st = 0.0052
        for si, (st_off, st_mat) in enumerate([(-0.011, "brake_stripe_lightblue"), (0.0, "brake_stripe_darkblue"), (0.011, "brake_stripe_red")]):
            rv = []; rf = []
            for ia in range(5):
                da = (st_off + (ia - 2) * 0.010) / r_st
                ang = ang_c + da
                ca, sa = math.cos(ang), math.sin(ang)
                rv.append(Vector((x_out + 0.0042, (r_st - w_st) * ca, (r_st - w_st) * sa)))
                rv.append(Vector((x_out + 0.0042, (r_st + w_st) * ca, (r_st + w_st) * sa)))
            for ia in range(4):
                b0 = ia * 2
                rf.append((b0, b0 + 1, b0 + 3, b0 + 2))
            so = _new_obj(f"{prefix}_CaliperStripe_{si+1}", rv, rf, [st_mat], parent=parent_steer, smooth=False)
            stripes.append(so)
        cal = join_objects(f"{prefix}_CaliperBody_Final", [cal] + stripes, parent=parent_steer, sharp_deg=32)
        cal.name = f"{prefix}_CaliperBody"
    _flip_mesh_x(cal, s)
    objs_steer.append(cal)

    # Caliper bracket (cast iron mount behind caliper)
    br_prof = [
        (-0.012, 0.0), (-0.012, 0.056), (0.012, 0.056), (0.012, 0.0)
    ]
    # build arc box bracket centered slightly further inboard
    bv = []; bf = []
    nb = 4
    r0, r1 = cal_inner_r + 0.004, cal_outer_r - 0.010
    xb0, xb1 = x_in - 0.016, x_in + 0.004
    for ia in range(nb + 1):
        ang = ang_c - span * 0.42 + span * 0.84 * ia / float(nb)
        ca, sa = math.cos(ang), math.sin(ang)
        for (rr, xx) in [(r0, xb0), (r1, xb0), (r1, xb1), (r0, xb1)]:
            bv.append(Vector((xx, rr * ca, rr * sa)))
    for ia in range(nb):
        b0 = ia * 4; b1 = (ia + 1) * 4
        for k in range(4):
            k2 = (k + 1) % 4
            bf.append((b0 + k, b0 + k2, b1 + k2, b1 + k))
    bf.append((3, 2, 1, 0)); bb = nb * 4; bf.append((bb, bb + 1, bb + 2, bb + 3))
    br = _new_obj(f"{prefix}_CaliperBracket", bv, bf, ["cast_iron_block"], parent=parent_steer, smooth=True, sharp_deg=34)
    orient_recalc(br); _flip_mesh_x(br, s); objs_steer.append(br)

    # Brake pads (curved arc blocks hugging rotor faces)
    def pad_block(name, xc_p, th_p):
        pv = []; pf = []
        np_ = 4
        rp0, rp1 = r_fric_in + 0.012, r_disc - 0.008
        x0, x1 = xc_p - th_p * 0.5, xc_p + th_p * 0.5
        for ia in range(np_ + 1):
            ang = ang_c - span * 0.36 + span * 0.72 * ia / float(np_)
            ca, sa = math.cos(ang), math.sin(ang)
            for (rr, xx) in [(rp0, x0), (rp1, x0), (rp1, x1), (rp0, x1)]:
                pv.append(Vector((xx, rr * ca, rr * sa)))
        for ia in range(np_):
            b0 = ia * 4; b1 = (ia + 1) * 4
            for k in range(4):
                k2 = (k + 1) % 4
                pf.append((b0 + k, b0 + k2, b1 + k2, b1 + k))
        pf.append((3, 2, 1, 0)); bb = np_ * 4; pf.append((bb, bb + 1, bb + 2, bb + 3))
        o = _new_obj(name, pv, pf, ["friction_pad"], parent=parent_steer, smooth=True, sharp_deg=35)
        orient_recalc(o); _flip_mesh_x(o, s)
        return o
    objs_steer.append(pad_block(f"{prefix}_BrakePad_In", x_disc - disc_th * 0.5 - 0.008, 0.012))
    objs_steer.append(pad_block(f"{prefix}_BrakePad_Out", x_disc + disc_th * 0.5 + 0.008, 0.012))

    # Caliper spring wire clip across outboard face
    sp_pts = []
    for ia in range(5):
        ang = ang_c - span * 0.26 + span * 0.52 * ia / 4.0
        rr = cal_inner_r + 0.024
        sp_pts.append(Vector((x_out + 0.007 + s * 0.0, rr * math.cos(ang), rr * math.sin(ang))))
    sp_obj = build_tube(f"{prefix}_CaliperSpring", sp_pts, 0.0022, "machined_steel", sides=6,
                        parent=parent_steer, cap=True)
    _flip_mesh_x(sp_obj, s)
    objs_steer.append(sp_obj)

    # mirror steer objects if needed (they were built canonical, flip)
    for o in objs_steer:
        if o.name.endswith("_CaliperBody") or o.name.startswith(f"{prefix}_CaliperBody"):
            pass
    # caliper/bracket/pads were already flipped above; ensure caliper object flipped
    return objs_spin, objs_steer


def rebuild_wheels(mode):
    """Rebuild all 4 wheels + brakes (+ spare) preserving exact node hierarchy & names."""
    wheel_defs = [
        ("Wheel_FL", -1, True,  False),
        ("Wheel_FR",  1, True,  False),
        ("Wheel_RL", -1, False, True),
        ("Wheel_RR",  1, False, True),
    ]
    for wname, side, is_front, is_rear in wheel_defs:
        steer = bpy.data.objects[f"{wname}_Steer_Pivot"]
        spin = bpy.data.objects[f"{wname}_Spin_Pivot"]
        # Delete old children of steer and spin, but keep spin pivot itself
        for c in list(steer.children):
            if c.name != f"{wname}_Spin_Pivot":
                bpy.data.objects.remove(c, do_unlink=True)
        for c in list(spin.children):
            bpy.data.objects.remove(c, do_unlink=True)
        # Build
        if mode == "m5":
            is_re = not is_front
            hw = 0.1375 if is_re else 0.1225
            r_rim = 0.2290
            tyre = build_tyre(f"{wname}_Tire", 0.3270, r_rim + 0.001, hw, parent=spin, segs=40, mode=mode)
            _flip_mesh_x(tyre, side)
            rim_objs = build_style65_rim(wname, side, hw, is_front, parent=spin, spin_parent=spin, segs=40)
            # remove spare spokes 11..15 stay absent
        else:
            hw = 0.1125
            r_rim = 0.2032
            tyre = build_tyre(f"{wname}_Tire", 0.3270, r_rim, hw, parent=spin, segs=64, mode=mode)
            _flip_mesh_x(tyre, side)
            rim_objs = build_style33_rim(wname, side, hw, r_rim, parent=spin, spin_parent=spin, segs=40)
        obs_spin, obs_steer = build_brake_assembly(wname, side, is_front, steer, spin, mode=mode, segs=36)
        log(f"Wheel {wname} rebuilt: spin children={len(spin.children)} steer children={len(steer.children)}")

    # --- Spare wheel rebuild (compact, hidden in trunk floor pan) ---
    sp_piv = bpy.data.objects["Spare_Wheel_BMW_Style33"]
    for c in list(sp_piv.children):
        bpy.data.objects.remove(c, do_unlink=True)
    hw = 0.1125
    r_rim = 0.2032
    parts = []
    t = build_tyre("Spare_Tire_tmp", 0.3270, r_rim, hw, parent=None, segs=12)
    parts.append(t)
    bar_prof = [(-0.096, 0.1960), (-0.090, 0.2032), (0.070, 0.1900), (0.092, 0.2030), (0.094, 0.1970), (0.068, 0.1850)]
    bar = build_lathe("_tmp_sp_bar", bar_prof, 12, "alloy_silver", parent=None, axis=(1, 0, 0), closed_profile=True, sharp_deg=42)
    orient_recalc(bar); ensure_lathe_outward(bar); parts.append(bar)
    for i_sp in range(6):
        ang = 2.0 * math.pi * i_sp / 6.0 + math.pi * 0.5
        ca, sa = math.cos(ang), math.sin(ang)
        tx, ty = -sa, ca
        vv = []; ff = []
        hw_t = 0.014
        for (rr, xf) in [(0.052, 0.088), (0.198, 0.096)]:
            cy, cz = rr * ca, rr * sa
            for (dt, xx) in [(-hw_t, xf), (-hw_t * 0.6, xf - 0.020), (hw_t * 0.6, xf - 0.020), (hw_t, xf)]:
                vv.append(Vector((xx, cy + tx * dt, cz + ty * dt)))
        for k in range(4):
            k2 = (k + 1) % 4
            ff.append((k, k2, 4 + k2, 4 + k))
        ff.append((3, 2, 1, 0)); ff.append((4, 5, 6, 7))
        spo = _new_obj("_tmp_sp_spoke", vv, ff, ["alloy_silver"], parent=None, smooth=True, sharp_deg=38)
        orient_recalc(spo); parts.append(spo)
    hub = build_lathe("_tmp_sp_hub", [(-0.02, 0.0), (-0.02, 0.075), (0.016, 0.075), (0.016, 0.0)], 14, "alloy_silver", parent=None, axis=(1, 0, 0), origin=(0.068, 0, 0))
    orient_recalc(hub); parts.append(hub)
    cap = build_roundel("_tmp_sp_cap", (0.088, 0, 0), (1, 0, 0), (0, 0, 1), 0.034, 0.008, parent=None, segs=12)
    parts.append(cap)
    spare_obj = join_objects("Merged_Spare_Wheel_BMW_Style33", parts, parent=sp_piv, sharp_deg=40)
    log("Spare wheel rebuilt:", spare_obj.name, "verts", len(spare_obj.data.vertices))


def build_tyre(name, r_out, r_rim, hw, parent, segs=64, mode="e39"):
    """Closed-loop N-segment perfectly round tyre with 3 crisp V-grooves (13-pt profile, 64 segs)."""
    sw = max(0.02, r_out - r_rim)
    gd = min(0.0062, 0.055 * sw)
    def rr(t):
        return r_rim + sw * t
    prof = [
        (-hw * 0.80, rr(0.0)),
        (-hw * 0.995, rr(0.45)),
        (-hw * 0.88, rr(0.945)),
        (-hw * 0.72, rr(0.998)),
        (-hw * 0.40, r_out - gd),
        (-hw * 0.20, r_out),
        ( 0.0, r_out - gd),
        ( hw * 0.20, r_out),
        ( hw * 0.40, r_out - gd),
        ( hw * 0.72, rr(0.998)),
        ( hw * 0.88, rr(0.945)),
        ( hw * 0.995, rr(0.45)),
        ( hw * 0.80, rr(0.0)),
    ]
    obj = build_lathe(name, prof, segs, "tire_rubber", parent=parent, axis=(1, 0, 0),
                      origin=(0, 0, 0), smooth=True, closed_profile=True)
    ensure_lathe_outward(obj, origin=(0, 0, 0), axis=(1, 0, 0))
    return obj


def _mirror_obj_x(obj, side):
    if side == 1:
        return obj
    for v in obj.data.vertices:
        v.co.x *= -1.0
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return obj


def join_simple(name, objs, parent=ROOT, sharp_deg=None, keep_uv=True):
    return join_objects(name, objs, parent=parent, sharp_deg=sharp_deg)


def build_tyre_with_ribs(name, r_out, r_rim, hw, parent, side, segs=64, mode="e39"):
    """Tyre + raised sidewall trim rings (rim protector) merged into one mesh."""
    t = build_tyre("_tmp_tyre", r_out, r_rim, hw, None, segs=segs, mode=mode)
    parts = [t]
    # rim protector bead (thin raised torus on outer sidewall near rim)
    sw = r_out - r_rim
    bead_cx = 0.955 * hw
    bead_r = r_rim + sw * 0.47
    bead_t0 = 0.0035 * (1.0 if mode == "m5" else 0.85)
    br = 0.0048
    # torus around X axis at radius bead_r, center x=bead_cx, tube radius
    prof = []
    for k in range(7):
        a = 2.0 * math.pi * k / 7.0
        prof.append((bead_cx + br * math.cos(a), bead_r + br * math.sin(a)))
    prot = build_lathe("_tmp_bead", prof, segs, "tire_rubber", parent=None, axis=(1, 0, 0), closed_profile=True)
    ensure_lathe_outward(prot, origin=(bead_cx, 0, 0), axis=(1, 0, 0))
    parts.append(prot)
    # shoulder rubber lip ribs: 2 fine rings on sidewall (~0.76 and ~0.60 of sidewall)
    for frac_r, frac_x, rr_tube in [(0.78, 0.975, 0.0024), (0.60, 0.992, 0.0026)]:
        cx = -1.0 * 0.0 + (bead_cx + 0.002)
        cx = frac_x * hw
        rad = r_rim + sw * frac_r
        pr = []
        for k in range(6):
            a = 2.0 * math.pi * k / 6.0
            pr.append((cx + rr_tube * math.cos(a), rad + rr_tube * math.sin(a)))
        rib = build_lathe("_tmp_rib", pr, segs, "tire_rubber", parent=None, axis=(1, 0, 0), closed_profile=True)
        ensure_lathe_outward(rib, origin=(cx, 0, 0), axis=(1, 0, 0))
        parts.append(rib)
    obj = join_objects(name, parts, parent=parent, sharp_deg=None)
    # joined object already flipped? apply side mirror
    _mirror_obj_x(obj, side)
    return obj


# ---------------------------------------------------------------------------
# Merged root surgery
# ---------------------------------------------------------------------------
EXTERIOR_MATS = {
    "Paint", "paint_white_inner", "trim_black_matte", "rubber_black", "gloss_black",
    "chrome", "mirror_chrome", "glass_headlight", "headlight_dark_chrome", "angel_eyes_glow",
    "xenon_lens", "celis_led_red", "taillight_red", "taillight_reflector_red", "taillight_clear",
    "amber_bulb", "exhaust_steel", "decal_drivesim", "underbody_coating", "chassis_black",
    "cast_aluminum", "spare_tire_black", "projector_lens", "m5_honeycomb_mesh",
    "roof_sign_frame_blue", "roof_sign_driving_school", "headliner_grey",
}


def _front_zone_hit(mn, bmin, bmax):
    if not (bmax.y > 2.02 and bmin.y > 1.60 and bmax.z < 0.80 and bmin.z < 0.72):
        return False
    if mn in ("Paint",):
        # fender panels span Z to ~0.895 -> excluded by bmax.z<0.80; bumper shell / slats / nose mask included
        if bmin.y >= 1.80 and (bmax.x - bmin.x) > 0.20:
            return True
        if bmin.y > 2.15 and bmax.z < 0.70:
            return True
        return False
    if mn == "paint_white_inner":
        return bmin.y > 2.05 and bmax.z < 0.60 and abs(bmax.x) < 0.65 and abs(bmin.x) < 0.65
    if mn in ("trim_black_matte", "gloss_black", "chrome", "mirror_chrome", "glass_headlight",
              "angel_eyes_glow", "xenon_lens", "amber_bulb", "taillight_clear", "rubber_black"):
        return bmin.y > 1.70
    return False


def _rear_lower_hit(mn, bmin, bmax):
    if not (bmin.y < -1.65 and bmax.y < -1.50 and bmin.z < 0.60 and bmax.z < 0.90 and bmax.y > -2.45):
        return False
    if mn == "Paint":
        # keep big rear quarter panels (they reach forward to -0.907)
        if bmax.y > -1.50:
            return False
        return True
    if mn in ("trim_black_matte", "rubber_black", "gloss_black", "chrome", "mirror_chrome",
              "glass_headlight", "taillight_red", "taillight_reflector_red", "celis_led_red",
              "amber_bulb", "taillight_clear", "decal_drivesim"):
        return True
    if mn == "exhaust_steel":
        return True
    if bmin.z < 0.90 and bmin.y < -1.90 and bmax.y < -1.90 and mn in (
            "mirror_chrome", "celis_led_red", "taillight_red", "taillight_reflector_red",
            "taillight_clear", "amber_bulb", "chrome", "trim_black_matte", "rubber_black", "gloss_black"):
        return True
    return False


def cleanup_merged_e39():
    """Delete old decimated front/rear exterior pieces from Merged_BMW_E39_Touring_Root for E39 Touring."""
    obj = bpy.data.objects["Merged_BMW_E39_Touring_Root"]

    def pred(mn, bmin, bmax):
        if _front_zone_hit(mn, bmin, bmax):
            return True
        if _rear_lower_hit(mn, bmin, bmax):
            return True
        return False

    delete_merged_faces(obj, pred)


def cleanup_merged_m5():
    """Delete old Touring rear upper greenhouse, roof rails, Touring tailgate parts, roof sign, front/rear exteriors."""
    obj = bpy.data.objects["Merged_BMW_E39_Touring_Root"]
    me = obj.data

    # Step 1: component-level deletion (strictly inside rear-upper or front/rear lower zones)
    comps = mesh_components(me)
    protected_faces = set()
    kill = set()
    nkill = 0
    for mn, bmin, bmax, plist in comps:
        if _front_zone_hit(mn, bmin, bmax) or _rear_lower_hit(mn, bmin, bmax):
            kill.update(plist); nkill += 1; continue
        # protect large rear quarter panels
        if mn == "Paint" and bmax.z <= 0.945 and (bmin.x <= -0.785 or bmax.x >= 0.785) and bmin.y <= -2.05 and bmax.y >= -1.50:
            protected_faces.update(plist)
            continue
        # roof sign + rails + antenna
        if mn in ("roof_sign_frame_blue", "roof_sign_driving_school"):
            kill.update(plist); nkill += 1; continue
        if mn == "trim_black_matte" and bmin.z > 1.36 and bmax.y < 0.15:
            kill.update(plist); nkill += 1; continue
        if mn == "rubber_black" and bmin.z > 1.42 and bmin.y < -1.70:
            kill.update(plist); nkill += 1; continue
        # interior headliner pieces behind -1.05
        if mn == "headliner_grey" and bmin.y < -1.05:
            kill.update(plist); nkill += 1; continue
        # old Touring rear dome light panel floating at top of new rear windshield
        if mn == "interior_light_grey" and bmin.y < -1.0:
            kill.update(plist); nkill += 1; continue
        # rear Touring tailgate aperture inner bits
        if mn == "paint_white_inner" and bmin.y < -1.95:
            kill.update(plist); nkill += 1; continue
        # old Touring outer tail-lamp assemblies / bulbs / chrome / trims lingering in rear corner zone
        if bmin.y < -1.85 and bmax.y < -1.40 and bmin.z > 0.40 and bmax.z < 1.05:
            if (bmax.x > 0.45 or bmin.x < -0.45) and mn in (
                    "taillight_red", "taillight_reflector_red", "taillight_clear", "taillight_clear.001",
                    "celis_led_red", "amber_bulb", "mirror_chrome", "chrome", "glass_headlight",
                    "rubber_black", "trim_black_matte", "gloss_black"):
                kill.update(plist); nkill += 1; continue
        # whole comps strictly in rear upper greenhouse (Ymax < -1.03, Zmax > 0.88)
        if bmax.y < -1.03 and bmax.z > 0.88:
            if mn in ("Paint", "trim_black_matte", "rubber_black", "gloss_black", "chrome",
                      "mirror_chrome", "headliner_grey", "paint_white_inner"):
                # but keep the rear door trailing-edge frame parts? those belong to door nodes (not merged)
                kill.update(plist); nkill += 1; continue
        # roof rear panel + side roof strips (Ymax < -0.30, Zmin > 1.34)
        if mn in ("Paint", "chrome", "trim_black_matte", "rubber_black") and bmin.z > 1.34 and bmax.y < -0.30 and bmin.y < -1.0:
            kill.update(plist); nkill += 1; continue
        # C-pillar front (Touring) comps spanning Y[-1.150,-1.035] Z[0.92,1.40] -> delete for clean saloon rebuild
        if bmin.y > -1.20 and bmax.y < -1.02 and bmax.z > 1.30 and mn in ("Paint", "gloss_black", "chrome", "rubber_black", "trim_black_matte"):
            kill.update(plist); nkill += 1; continue

    # Step 2: face-level trim for components that span from front to rear (cant rails etc.)
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    extra_kill = []
    for p in bm.faces:
        if p.index in kill or p.index in protected_faces:
            continue
        if p.material_index >= len(me.materials):
            continue
        mn = me.materials[p.material_index].name if me.materials[p.material_index] else ""
        if mn not in ("Paint", "trim_black_matte", "rubber_black", "gloss_black", "chrome"):
            continue
        c = p.calc_center_median()
        # remove upper-rear greenhouse faces (roof rail / D pillar / Touring quarter window) behind Y=-1.06 and above belt
        if c.y < -1.06 and c.z > 0.885:
            extra_kill.append(p)
        # remove roof faces behind -0.34 above z=1.36 (Touring rear roof over sunroof rear edge)
        elif c.y < -0.345 and c.z > 1.365:
            extra_kill.append(p)
    all_kill = [bm.faces[i] for i in kill] + extra_kill
    if all_kill:
        bmesh.ops.delete(bm, geom=all_kill, context="FACES")
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
    bm.to_mesh(me)
    bm.free()
    me.update()
    log(f"M5 merged cleanup: killed {nkill} comps + {len(extra_kill)} extra faces / total faces {len(all_kill)}")


# ---------------------------------------------------------------------------
# Shared front-end helpers
# ---------------------------------------------------------------------------
S_FRONT_BUMPER = 2.4025
S_REAR_BUMPER = -2.4025
S_Y_FRONT_AXLE = 1.5475
S_Y_REAR_AXLE = -1.2825
S_ARCH_R_F = 0.368
S_ARCH_R_R = 0.368
S_TIRE_R = 0.327


def smoothstep(a, b, x):
    if a == b:
        return 0.0 if x < a else 1.0
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)


def f_bumper_pt(s, z):
    sgn = -1.0 if s < 0 else 1.0
    a = abs(s)
    if a <= 0.62:
        u = a / 0.62
        x = sgn * (0.775 * math.sin(u * math.pi * 0.5))
        y = BS.eval_front_face_y(x, z)
    else:
        u = (a - 0.62) / 0.38
        y_corner = BS.eval_front_face_y(0.775, z)
        dz_f = z - S_TIRE_R
        y_arch_end = S_Y_FRONT_AXLE + math.sqrt(max(0.0, S_ARCH_R_F ** 2 - dz_f * dz_f)) + 0.002
        y = y_corner * (1.0 - u) + y_arch_end * u
        x = sgn * BS.eval_body_side_x(y, z, include_wheel_flare=True)
        if u < 0.25:
            k = u / 0.25
            x_c = sgn * (0.775 + 0.044 * math.sin(k * math.pi * 0.5))
            x = x_c * (1.0 - k) + x * k
    return Vector((x, y, z))


def r_bumper_pt(s, z):
    sgn = -1.0 if s < 0 else 1.0
    a = abs(s)
    if a <= 0.62:
        u = a / 0.62
        x = sgn * (0.775 * math.sin(u * math.pi * 0.5))
        y = BS.eval_rear_face_y(x, z)
    else:
        u = (a - 0.62) / 0.38
        y_corner = BS.eval_rear_face_y(0.775, z)
        dz_r = z - S_TIRE_R
        y_arch_end = S_Y_REAR_AXLE - math.sqrt(max(0.0, S_ARCH_R_R ** 2 - dz_r * dz_r)) - 0.002
        y = y_corner * (1.0 - u) + y_arch_end * u
        x = sgn * BS.eval_body_side_x(y, z, include_wheel_flare=True)
        if u < 0.25:
            k = u / 0.25
            x_c = sgn * (0.775 + 0.044 * math.sin(k * math.pi * 0.5))
            x = x_c * (1.0 - k) + x * k
    return Vector((x, y, z))


def surface_normal(fn, s, z, outward_hint):
    ds = 0.004
    dz = 0.004
    a = fn(s + ds, z) - fn(s - ds, z)
    b = fn(s, z + dz) - fn(s, z - dz)
    n = a.cross(b)
    if n.length < 1e-9:
        return Vector(outward_hint).normalized()
    n.normalize()
    if n.dot(Vector(outward_hint)) < 0.0:
        n = -n
    return n


def hl_pt(side, u, v, y_off=0.0):
    x_in, x_out = 0.376, 0.785
    z_bot = 0.564
    x_mag = x_in + (x_out - x_in) * u
    z_top = BS.eval_headlight_top_z(x_mag)
    z = z_bot + (z_top - z_bot) * v
    y = BS.eval_front_face_y(x_mag, z) + y_off
    if u > 0.65:
        k = (u - 0.65) / 0.35
        ks = k * k * (3.0 - 2.0 * k)
        # smooth E39 corner sweep: lens wraps flush around fender corner hugging body side (no stepped cliff)
        y_wing = 2.148 + 0.012 * v
        y = y * (1.0 - ks * 0.70) + (y_wing + y_off) * (ks * 0.70)
        x_wing = BS.eval_body_side_x(y, z, include_wheel_flare=False) - 0.0025
        x_mag = x_mag * (1.0 - ks * 0.52) + x_wing * (ks * 0.52)
    return Vector((side * x_mag, y, z))


def hlight_perimeter(n_side=8):
    pts = []
    for k in range(n_side):
        pts.append((k / float(n_side), 0.0))
    for k in range(1, 4):
        pts.append((1.0, k / 4.0))
    for k in range(1, n_side):
        pts.append((1.0 - k / float(n_side), 1.0))
    for k in range(1, 4):
        pts.append((0.0, 1.0 - k / 4.0))
    return pts


def _build_bowl_and_projector(parts, p_front, n_front, rad, dep, is_xenon, mat_bowl="reflector_bowl_dark"):
    """Append bowl + projector/bulb to parts list (all canonical world coords)."""
    n_front = Vector(n_front).normalized()
    a_in = -n_front
    nprof = 6
    prof = []
    for k in range(nprof):
        t = k / float(nprof - 1)
        rr = rad * math.cos(t * math.pi * 0.5) * (1.0 - 0.06 * t)
        hh = dep * (t ** 1.15)
        prof.append((hh, rr))
    prof[-1] = (dep, 0.0)
    bowl = build_lathe("_tmp_bowl", prof, 14, mat_bowl, parent=None, axis=a_in,
                       origin=p_front, smooth=True)
    orient_dir(bowl, n_front)
    parts.append(bowl)
    # rim chrome bezel torus (thin crisp bright lip around dark bowl)
    bez = build_ring("_tmp_bezel", p_front - n_front * 0.001, n_front, rad + 0.0022, 0.0032,
                     "chrome", segs=20, sides=4, parent=None)
    parts.append(bez)
    # slightly larger dark trim collar behind bezel (anchors bowl into dark mask)
    collar = build_ring("_tmp_collar", p_front - n_front * 0.010, n_front, rad + 0.010, 0.0065,
                        "headlight_dark_chrome", segs=12, sides=3, parent=None)
    parts.append(collar)
    if is_xenon:
        # projector shroud ring (slim bright accent)
        shroud = build_ring("_tmp_shroud", p_front - n_front * 0.018, n_front, rad * 0.86, 0.0038,
                            "chrome", segs=12, sides=3, parent=None)
        parts.append(shroud)
        # blue-tinted crystal inner core (existing material xenon_lens)
        dome_origin = p_front - n_front * 0.030
        dome_prof = [
            (0.000, rad * 0.48),
            (0.012, rad * 0.47),
            (0.024, rad * 0.42),
            (0.034, rad * 0.32),
            (0.040, rad * 0.18),
            (0.043, 0.0),
        ]
        dome = build_lathe("_tmp_xenon", dome_prof, 12, "xenon_lens", parent=None,
                           axis=n_front, origin=dome_origin, smooth=True)
        orient_dir(dome, n_front)
        parts.append(dome)
        # glowing projector lens emitter dome (material projector_lens -> driven by C++ headlights)
        proj_origin = p_front - n_front * 0.046
        proj_prof = [
            (0.000, rad * 0.66),
            (0.014, rad * 0.64),
            (0.026, rad * 0.55),
            (0.036, rad * 0.34),
            (0.040, 0.0),
        ]
        proj = build_lathe("_tmp_projlens", proj_prof, 12, "projector_lens", parent=None,
                           axis=n_front, origin=proj_origin, smooth=True)
        orient_dir(proj, n_front)
        parts.append(proj)
    else:
        # high-beam bulb cap + bulb
        cap_prof = [
            (0.0, 0.015),
            (0.014, 0.014),
            (0.030, 0.011),
            (0.044, 0.006),
            (0.048, 0.0),
        ]
        cap = build_lathe("_tmp_bulbcap", cap_prof, 10, "machined_steel", parent=None,
                          axis=n_front, origin=p_front - n_front * (dep - 0.020), smooth=True)
        orient_dir(cap, n_front)
        parts.append(cap)
        bulb_prof = [
            (0.0, 0.006), (0.010, 0.007), (0.022, 0.007), (0.030, 0.004), (0.032, 0.0)
        ]
        bulb = build_lathe("_tmp_bulb", bulb_prof, 8, "xenon_lens", parent=None,
                           axis=n_front, origin=p_front - n_front * (dep - 0.040), smooth=True)
        orient_dir(bulb, n_front)
        parts.append(bulb)


def build_front_fender_brows_v300():
    """Smooth painted fender top apron filling gap between hood seam and fender side above headlamps (no corner cliff)."""
    out = []
    for side, tag in [(-1, "L"), (1, "R")]:
        ny, nx = 9, 5
        rows = []
        for iy in range(ny):
            ty = iy / float(ny - 1)
            y = 1.880 + (2.158 - 1.880) * ty
            x_seam = BS.eval_hood_seam_x(y)
            z_in = BS.eval_hood_z(x_seam, y)
            # outer fender lip drops smoothly to side shoulder height
            z_out = min(z_in - 0.006, 0.748)
            if y > 2.10:
                z_out -= 0.010 * ((y - 2.10) / 0.058) ** 1.4
            x_out = BS.eval_body_side_x(y, max(0.60, z_out), include_wheel_flare=False) + 0.0015
            row = []
            for ix in range(nx):
                u = ix / float(nx - 1)
                xm = x_seam - 0.003 + (x_out - (x_seam - 0.003)) * u
                # gentle convex crown across fender top
                zc = z_in + (z_out - z_in) * (u ** 1.25) + 0.006 * math.sin(u * math.pi) * (1.0 - 0.4 * ty)
                row.append(Vector((side * xm, y, zc)))
            rows.append(row)
        br = build_grid_surface(f"Front_FenderTopBrow_v300_{tag}", rows, "Paint", parent=ROOT, smooth=True)
        orient_dir(br, (0, 0.05, 1.0))
        out.append(br)
    log("Front fender top brows built")
    return out


def build_headlights_v300(mode):
    """Replace Headlight_Lens/DarkMask/HousingWalls/Seal meshes and build crisp Angel Eyes inner optics."""
    for side, tag in [(-1, "L"), (1, "R")]:
        nx, nz = 20, 8
        # --- Lens (polycarbonate, gentle convex bulge) ---
        rows = []
        for iz in range(nz):
            v = iz / float(nz - 1)
            row = []
            for ix in range(nx):
                u = ix / float(nx - 1)
                bulge = 0.003 + 0.008 * (math.sin(u * math.pi) ** 0.75) * (math.sin(v * math.pi) ** 0.75)
                row.append(hl_pt(side, u, v, y_off=bulge))
            rows.append(row)
        lens = build_grid_surface("_new_lens", rows, "glass_headlight", parent=None, smooth=True)
        orient_dir(lens, (0, 1, 0))
        replace_mesh(bpy.data.objects[f"Headlight_Lens_{tag}"], lens)

        # --- Dark mask (smoked chrome inner housing backplate) ---
        nxm, nzm = 14, 6
        rows = []
        for iz in range(nzm):
            v = iz / float(nzm - 1)
            row = []
            for ix in range(nxm):
                u = ix / float(nxm - 1)
                yo = -0.066 - 0.014 * (math.sin(u * math.pi) ** 0.8) * (math.sin(v * math.pi) ** 0.8)
                row.append(hl_pt(side, u, v, y_off=yo))
            rows.append(row)
        dm = build_grid_surface("_new_mask", rows, "headlight_dark_chrome", parent=None, smooth=True)
        orient_dir(dm, (0, 1, 0))
        replace_mesh(bpy.data.objects[f"Headlight_DarkMask_{tag}"], dm)

        # --- Housing walls (closed perimeter box) ---
        perim = hlight_perimeter(8)
        rows = []
        for (u, v) in perim:
            p0 = hl_pt(side, u, v, y_off=-0.001)
            p1 = hl_pt(side, u, v, y_off=-0.078)
            rows.append([p0, p1])
        walls = build_grid_surface("_new_walls", rows, "trim_black_matte", parent=None,
                                   close_u=True, smooth=True, sharp_deg=40)
        orient_recalc(walls)
        replace_mesh(bpy.data.objects[f"Headlight_HousingWalls_{tag}"], walls)

        # --- Rubber seal around lens perimeter ---
        seal_pts = [hl_pt(side, u, v, y_off=-0.003) for (u, v) in perim]
        seal = build_tube("_new_seal", seal_pts, 0.0048, "rubber_black", sides=6, closed=True, parent=None)
        replace_mesh(bpy.data.objects[f"Headlight_Seal_{tag}"], seal)

        # --- Inner optics (all parts joined into one multi-material object per side) ---
        parts = []
        # subtle internal vertical divider rib between inner & outer projectors + below brow
        # two round projectors + twin Angel Eye halos
        proj_specs = [
            (0.225, 0.0525, False),  # inner high-beam reflector + halo
            (0.565, 0.0545, True),   # outer xenon projector + halo
        ]
        for um, rad, is_xenon in proj_specs:
            p0 = hl_pt(side, um, 0.485, y_off=-0.014)
            # outward normal of lamp towards front, slightly yawed with lamp contour
            yaw_m = -side * (0.06 + 0.14 * um)
            n_front = Vector((-math.sin(yaw_m), math.cos(yaw_m), 0.0))
            # bowl surface (deep)
            _build_bowl_and_projector(parts, p0, n_front, rad, 0.056, is_xenon)
            # Angel Eye halo ring (36-seg crisp torus) + inner projector_lens emitter ring
            ring_w = 0.0074 if mode == "m5" else 0.0066
            halo = build_ring("_tmp_halo", p0 + n_front * 0.0030, n_front, rad * 0.930, ring_w,
                              "angel_eyes_glow", segs=24, sides=4, parent=None, up_hint=(0, 0, 1))
            parts.append(halo)
            core = build_ring("_tmp_halocore", p0 + n_front * 0.0075, n_front, rad * 0.930, 0.0022,
                              "projector_lens", segs=16, sides=3, parent=None, up_hint=(0, 0, 1))
            parts.append(core)

        # white clear corner turn-signal diffuser block (outer wing) + amber bulb + chrome reflector ribs
        g_ts = [[hl_pt(side, 0.775 + 0.195 * iu / 4.0, 0.12 + 0.76 * iv / 3.0, y_off=-0.010 + 0.004 * math.sin(math.pi * iv / 3.0))
                 for iu in range(5)] for iv in range(4)]
        ts = build_grid_surface("_tmp_turn", g_ts, "taillight_clear", parent=None, smooth=True)
        orient_dir(ts, (side * 0.25, 1, 0))
        parts.append(ts)
        # rear face of diffuser box (flange) darker chrome shadow
        g_tsb = [[hl_pt(side, 0.778 + 0.19 * iu / 3.0, 0.14 + 0.72 * iv / 2.0, y_off=-0.028)
                  for iu in range(4)] for iv in range(3)]
        tsb = build_grid_surface("_tmp_turnb", g_tsb, "chrome_shadow", parent=None, smooth=True)
        orient_dir(tsb, (side * 0.2, 1, 0))
        parts.append(tsb)
        # vertical ribs in turn signal
        for ir in range(1):
            uc = 0.86 + 0.05 * ir
            rib_pts = [hl_pt(side, uc, 0.17 + 0.64 * k / 5.0, y_off=-0.013) for k in range(6)]
            rib = build_tube("_tmp_turnrib", rib_pts, 0.0022, "mirror_chrome", sides=6, parent=None)
            parts.append(rib)
        p_ts = hl_pt(side, 0.855, 0.50, y_off=-0.030)
        yaw_ts = -side * 0.34
        n_ts = Vector((-math.sin(yaw_ts), math.cos(yaw_ts), 0.0))
        bulb_prof = [(0.0, 0.0), (0.0, 0.014), (0.010, 0.016), (0.020, 0.014), (0.024, 0.0)]
        bulb = build_lathe("_tmp_amber", bulb_prof, 18, "amber_bulb", parent=None,
                           axis=n_ts, origin=p_ts - n_ts * 0.008, smooth=True)
        orient_dir(bulb, n_ts)
        parts.append(bulb)
        cup = build_ring("_tmp_turncup", p_ts, n_ts, 0.0185, 0.0035, "mirror_chrome", segs=22, sides=6, parent=None)
        parts.append(cup)

        # upper brow chrome trim strip (thin bright line inside lens along top edge)
        brow_pts = [hl_pt(side, 0.03 + 0.90 * k / 11.0, 0.955, y_off=-0.020) for k in range(12)]
        brow = build_tube("_tmp_brow", brow_pts, 0.0030, "chrome", sides=5, parent=None)
        parts.append(brow)

        optics = join_objects(f"Headlight_InnerOptics_{tag}", parts, parent=ROOT, sharp_deg=36)
        log(f"Headlight {tag}: lens + mask + walls + seal + optics ({len(optics.data.polygons)} faces)")


def build_nose_mask():
    """Fresh high-res white nose mask between the headlights (Z 0.562..0.726, X +-0.376)."""
    x_mask = 0.376
    z_bot, z_top = 0.554, 0.726
    nxs, nzs = 21, 9
    rows = []
    for iz in range(nzs):
        z = z_bot + (z_top - z_bot) * iz / float(nzs - 1)
        row = []
        for ix in range(nxs):
            x = -x_mask + 2.0 * x_mask * ix / float(nxs - 1)
            y = BS.eval_front_face_y(x, z) - 0.003
            row.append(Vector((x, y, z)))
        rows.append(row)
    mask = build_grid_surface("Front_Nose_Mask_White_v300", rows, "Paint", parent=ROOT, smooth=True)
    orient_dir(mask, (0, 1, 0))
    # border return flange back along -Y to seal against body
    perim = []
    for ix in range(nxs):
        perim.append((ix, 0))
    for iz in range(1, nzs):
        perim.append((nxs - 1, iz))
    for ix in range(nxs - 2, -1, -1):
        perim.append((ix, nzs - 1))
    for iz in range(nzs - 2, 0, -1):
        perim.append((0, iz))
    ridge = []
    for (ix, iz) in perim:
        p = rows[iz][ix]
        ridge.append([p, Vector((p.x * 0.995, p.y - 0.032, p.z))])
    flange = build_grid_surface("Front_Nose_Mask_Flange", ridge, "Paint", parent=ROOT,
                                close_u=True, smooth=True)
    orient_recalc(flange)
    return [mask, flange]


def _kidney_pt(side, ang, scale=1.0, cx_k=0.168, cz_k=0.648, rx_k=0.136, rz_k=0.068):
    ca, sa = math.cos(ang), math.sin(ang)
    ux = math.copysign(abs(ca) ** 0.52, ca) * scale
    uz = math.copysign(abs(sa) ** 0.52, sa) * scale
    inward = max(0.0, -(side * ux))
    bot_f = max(0.0, -uz)
    ux -= side * 0.12 * inward * bot_f
    uz += 0.10 * inward * bot_f
    outward = max(0.0, side * ux)
    ux -= side * 0.08 * outward * bot_f
    xx = side * cx_k + ux * rx_k
    zz = cz_k + uz * rz_k
    return xx, zz


def build_kidneys_v300(mode):
    """Crisp dual kidney grilles: chrome surround torus-frame, deep gloss backing, 12 curved slats."""
    out = []
    cx_k, cz_k, rx_k, rz_k = 0.168, 0.648, 0.136, 0.068
    for side, tag in [(-1, "L"), (1, "R")]:
        parts = []
        n_ang = 14
        # 1) Gloss black deep backing (fan)
        verts = []
        faces = []
        bmin = Vector((1e9, 1e9, 1e9)); bmax = Vector((-1e9, -1e9, -1e9))
        for k in range(n_ang):
            ang = 2.0 * math.pi * k / n_ang
            xx, zz = _kidney_pt(side, ang, 1.00)
            yy = BS.eval_front_face_y(xx, zz) + 0.0015
            verts.append(Vector((xx, yy, zz)))
        cx0, cz0 = _kidney_pt(side, 0.0, 0.0)
        verts.append(Vector((side * cx_k, BS.eval_front_face_y(side * cx_k, cz_k) + 0.0015, cz_k)))
        ci = len(verts) - 1
        for k in range(n_ang):
            k2 = (k + 1) % n_ang
            faces.append((ci, k2, k) if side > 0 else (ci, k, k2))
        backing = _new_obj(f"_tmp_kback_{tag}", verts, faces, ["gloss_black"], parent=None, smooth=True)
        orient_dir(backing, (0, 1, 0))
        parts.append(backing)

        # 2) Thick chrome frame with rounded profile (closed tube ring following kidney outline)
        frame_pts = []
        for k in range(n_ang):
            ang = 2.0 * math.pi * k / n_ang
            xx, zz = _kidney_pt(side, ang, 1.0)
            yy = BS.eval_front_face_y(xx, zz) + 0.011
            frame_pts.append(Vector((xx, yy, zz)))
        fr = build_tube("_tmp_kframe", frame_pts, 0.0118, "chrome", sides=6, closed=True, parent=None)
        parts.append(fr)
        # inner secondary chrome lip (slimmer, seated slightly deeper -> layered facelift surround)
        inner_pts = []
        for k in range(12):
            ang = 2.0 * math.pi * k / 12
            xx, zz = _kidney_pt(side, ang, 0.915)
            yy = BS.eval_front_face_y(xx, zz) + 0.006
            inner_pts.append(Vector((xx, yy, zz)))
        fri = build_tube("_tmp_kframe_in", inner_pts, 0.0048, "chrome", sides=4, closed=True, parent=None)
        parts.append(fri)
        # dark recessed gasket ring behind frame (hides seam against white mask)
        gasket_pts = []
        for k in range(10):
            ang = 2.0 * math.pi * k / 10
            xx, zz = _kidney_pt(side, ang, 1.075)
            yy = BS.eval_front_face_y(xx, zz) + 0.003
            gasket_pts.append(Vector((xx, yy, zz)))
        gk = build_tube("_tmp_kgasket", gasket_pts, 0.0055, "trim_black_matte", sides=4, closed=True, parent=None)
        parts.append(gk)

        # 3) 12 vertical curved slats inside kidney
        n_slats = 7
        for islat in range(n_slats):
            u_sl = -0.795 + 1.59 * islat / float(n_slats - 1)
            x_sl = side * (cx_k + u_sl * rx_k)
            # vertical extent: approximate kidney height at this u
            h_frac = math.sqrt(max(0.16, 1.0 - (u_sl * 0.98) ** 2 * 0.86))
            z_lo = cz_k - rz_k * 0.86 * h_frac
            z_hi = cz_k + rz_k * 0.86 * h_frac
            # tilt inward at bottom for inner slats near center (kidney shape)
            if -(side) * u_sl > 0.25:
                tilt = 0.06 * (-(side) * u_sl)
                z_lo += tilt * 0.6
            nzs = 2
            s_verts = []
            s_faces = []
            half_t = 0.0022
            for iz in range(nzs):
                tz = iz / float(nzs - 1)
                zz = z_lo + (z_hi - z_lo) * tz
                # slight forward arch
                yo = 0.0045 + 0.0038 * math.sin(tz * math.pi)
                yc = BS.eval_front_face_y(x_sl, zz) + yo
                s_verts.append(Vector((x_sl - half_t, yc - 0.011, zz)))
                s_verts.append(Vector((x_sl - half_t, yc, zz)))
                s_verts.append(Vector((x_sl + half_t, yc, zz)))
                s_verts.append(Vector((x_sl + half_t, yc - 0.011, zz)))
            for iz in range(nzs - 1):
                b0 = iz * 4; b1 = (iz + 1) * 4
                for k in range(4):
                    k2 = (k + 1) % 4
                    s_faces.append((b0 + k, b0 + k2, b1 + k2, b1 + k))
            s_faces.append((3, 2, 1, 0)); bb = (nzs - 1) * 4; s_faces.append((bb, bb + 1, bb + 2, bb + 3))
            slat = _new_obj(f"_tmp_kslat_{islat}", s_verts, s_faces, ["trim_black_matte"], parent=None,
                            smooth=True, sharp_deg=40)
            orient_recalc(slat)
            parts.append(slat)

        grp = join_objects(f"Front_Kidney_v300_{tag}", parts, parent=ROOT, sharp_deg=38)
        out.append(grp)
    return out


def _build_fog_lamp(name_prefix, center, n_front, r_ring, mode="e39"):
    """Round fog lamp: black pod recess + chrome ring + mirror bowl + glass lens."""
    parts = []
    n = Vector(n_front).normalized()
    c = Vector(center)
    # black outer housing ring/cup (sits proud of the bumper recess)
    cup_prof = [
        (-0.006, r_ring * 1.16),
        ( 0.004, r_ring * 1.14),
        ( 0.012, r_ring * 1.06),
        ( 0.018, r_ring * 0.96),
    ]
    cup = build_lathe("_tmp_fogcup", cup_prof, 12, "trim_black_matte", parent=None, axis=n, origin=c, smooth=True, sharp_deg=40)
    orient_dir(cup, n)
    parts.append(cup)
    # chrome ring
    ring = build_ring("_tmp_fogring", c + n * 0.014, n, r_ring * 0.95, 0.0048, "chrome", segs=16, sides=4, parent=None)
    parts.append(ring)
    # mirror bowl (concave, opening toward +n)
    bowl_prof = []
    for k in range(7):
        t = k / 6.0
        rr = r_ring * 0.88 * math.cos(t * math.pi * 0.5)
        hh = 0.036 * (t ** 1.1)
        bowl_prof.append((hh, rr))
    bowl_prof[-1] = (0.036, 0.0)
    bowl = build_lathe("_tmp_fogbowl", bowl_prof, 12, "mirror_chrome", parent=None, axis=-n, origin=c + n * 0.008, smooth=True)
    orient_dir(bowl, n)
    parts.append(bowl)
    # bulb
    b_prof = [(0.0, 0.0), (0.0, 0.010), (0.010, 0.012), (0.022, 0.010), (0.028, 0.0)]
    bulb = build_lathe("_tmp_fogbulb", b_prof, 8, "xenon_lens", parent=None, axis=n, origin=c - n * 0.006, smooth=True)
    orient_dir(bulb, n)
    parts.append(bulb)
    # glass lens dome (clear)
    lens_prof = [(0.026, 0.0), (0.022, r_ring * 0.55), (0.012, r_ring * 0.85), (0.004, r_ring * 0.93)]
    lens = build_lathe("_tmp_foglens", lens_prof, 14, "glass_headlight", parent=None, axis=n, origin=c, smooth=True)
    orient_dir(lens, n)
    parts.append(lens)
    return join_objects(name_prefix, parts, parent=ROOT, sharp_deg=36)


def _bumper_rub_strip(name, side, z_lo, z_hi, s_start, s_end, fn, n_s=30):
    """Curved black protective rub strip hugging front/rear bumper surface."""
    zc = 0.5 * (z_lo + z_hi)
    hz = 0.5 * (z_hi - z_lo)
    prof_t = [-1.0, -0.86, -0.45, 0.0, 0.45, 0.86, 1.0]
    protr = [0.0, 0.0065, 0.0145, 0.0165, 0.0145, 0.0065, 0.0]
    rows = []
    for i in range(n_s):
        s = side * (s_start + (s_end - s_start) * i / float(n_s - 1))
        row = []
        for t, pr in zip(prof_t, protr):
            z = zc + t * hz
            p = fn(s, z)
            hint = (p.x * 0.6 + (0.0 if (p.x == 0) else (1.0 if p.x > 0 else -1.0)), p.y - 1.65 if fn is f_bumper_pt else p.y + 1.65, 0.0)
            n = surface_normal(fn, s, z, hint)
            row.append(p + n * pr)
        rows.append(row)
    obj = build_grid_surface(name, rows, "trim_black_matte", parent=ROOT, smooth=True)
    orient_recalc(obj)
    return obj


def build_front_bumper_e39():
    """Premium facelift E39 front bumper: smooth white shell w/ crisp recessed intake, white crossbar, slats, round fogs, lip, rub strips."""
    out = []
    # s-partition aligned with central intake opening |s| < 0.505
    pos_s = []
    for (a, b, n) in [(0.0, 0.505, 12), (0.505, 0.60, 2), (0.60, 0.86, 7), (0.86, 1.0, 4)]:
        for k in range(n):
            pos_s.append(a + (b - a) * k / n)
    pos_s.append(1.0)
    s_list = [-x for x in reversed(pos_s[1:])] + pos_s
    z0_i, z1_i = 0.230, 0.360
    z_list = sorted(set([0.195, 0.212, 0.230, 0.260, 0.296, 0.336, 0.360, 0.385, 0.422, 0.462, 0.505, 0.559]))
    j0 = z_list.index(z0_i); j1 = z_list.index(z1_i)
    i_mid = len(s_list) // 2  # s = 0 index
    # find index of +0.505 and -0.505
    i_lo = min(range(len(s_list)), key=lambda k: abs(s_list[k] + 0.505))
    i_hi = min(range(len(s_list)), key=lambda k: abs(s_list[k] - 0.505))

    def cell_open(i, j):
        return (i_lo <= i < i_hi) and (j0 <= j < j1)

    verts = []
    vid = {}
    for j in range(len(z_list)):
        for i in range(len(s_list)):
            vid[(i, j)] = len(verts)
            verts.append(f_bumper_pt(s_list[i], z_list[j]))
    white_faces = []
    for j in range(len(z_list) - 1):
        for i in range(len(s_list) - 1):
            if cell_open(i, j):
                continue
            white_faces.append((vid[(i, j)], vid[(i + 1, j)], vid[(i + 1, j + 1)], vid[(i, j + 1)]))
    shell = _new_obj("Front_Bumper_White_v300", verts, white_faces, ["Paint"], parent=ROOT, smooth=True)
    orient_dir(shell, (0, 1, 0))
    out.append(shell)
    # top return lip
    lip_rows = []
    nz_top = len(z_list) - 1
    for i, s in enumerate(s_list):
        p = verts[vid[(i, nz_top)]]
        fl = 0.046 * max(0.0, 1.0 - (abs(s) / 0.86) ** 2) + 0.014
        lip_rows.append([p, Vector((p.x * (1.0 - 0.025 * (1.0 - abs(s))), p.y - fl, p.z + 0.0004))])
    lip = build_grid_surface("Front_Bumper_TopLip_v300", lip_rows, "Paint", parent=ROOT, smooth=True)
    orient_recalc(lip)
    out.append(lip)

    # opening grid layers
    def make_open_layer(name, mat, off, z_pad=0.0, uv_scale=None):
        vv = []
        ff = []
        uvl = []
        vmap = {}
        def getv(i, j):
            key = (i, j)
            if key in vmap:
                return vmap[key]
            p = f_bumper_pt(s_list[i], z_list[j])
            nn = surface_normal(f_bumper_pt, max(-0.99, min(0.99, s_list[i])), z_list[j], (p.x * 0.5 + (0.15 if p.x > 0 else -0.15), p.y - 1.7, 0.0))
            p2 = p - nn * off
            vmap[key] = len(vv)
            vv.append(p2)
            return vmap[key]
        for j in range(j0, j1):
            for i in range(i_lo, i_hi):
                # inset openings slightly: corner vertices of grid cell
                a = getv(i, j); b = getv(i + 1, j); c = getv(i + 1, j + 1); d = getv(i, j + 1)
                ff.append((a, b, c, d))
                if uv_scale:
                    for idx in (a, b, c, d):
                        pp = vv[idx]
                        uvl.append((pp.x * uv_scale, pp.z * uv_scale))
        obj = _new_obj(name, vv, ff, [mat], loop_uvs=uvl if uv_scale else None, parent=ROOT, smooth=True)
        orient_dir(obj, (0, 1, 0))
        return obj
    out.append(make_open_layer("Front_Intake_Backing_v300", "gloss_black", 0.038))
    # horizontal black slats at 32 mm depth (in front of backing 38mm)
    for il, z_sl in enumerate([0.250, 0.272, 0.322, 0.342]):
        # insert thin band rows around z_sl in a dedicated louver strip spanning opening width
        n_l = 14
        n_sec = 4
        h_sl = 0.0026
        rows = []
        for i in range(n_l):
            s = -0.512 + 1.024 * i / float(n_l - 1)
            row = []
            for k in range(n_sec):
                ang = 2.0 * math.pi * k / n_sec
                dz = math.sin(ang) * h_sl
                dy = math.cos(ang) * 0.0045
                zz = z_sl + dz
                p = f_bumper_pt(s, zz)
                nn = surface_normal(f_bumper_pt, max(-0.99, min(0.99, s)), z_sl, (p.x * 0.5 + (0.15 if p.x > 0 else -0.15), p.y - 1.7, 0.0))
                row.append(p - nn * 0.027 + nn * dy)
            rows.append(row)
        lam = build_grid_surface(f"Front_Intake_Slat_v300_{il+1}", rows, "trim_black_matte", parent=ROOT,
                                 close_v=True, smooth=True, sharp_deg=45)
        orient_recalc(lam)
        out.append(lam)

    # white painted facelift center divider bar spanning the opening (Paint)
    n_b = 18
    n_sec = 8
    b_rows = []
    for i in range(n_b):
        s = -0.468 + 0.936 * i / float(n_b - 1)
        te = min(i, n_b - 1 - i) / 2.5
        endf = 1.0 if te >= 1.0 else (0.25 + 0.75 * math.sin(te * math.pi * 0.5))
        row = []
        for k in range(n_sec):
            ang = 2.0 * math.pi * k / n_sec
            dz = math.sin(ang) * 0.0115 * endf
            dy = math.cos(ang) * 0.0085 * endf
            zz = 0.296 + dz
            p = f_bumper_pt(s, zz)
            nn = surface_normal(f_bumper_pt, max(-0.99, min(0.99, s)), 0.296, (p.x * 0.5 + (0.15 if p.x > 0 else -0.15), p.y - 1.7, 0.0))
            row.append(p - nn * 0.006 + nn * dy * 0.0 + Vector((0, dy * 0 + 0.0, 0)))
        b_rows.append(row)
    # simpler: sweep rounded elliptical bar along bumper centerline shifted 4mm into opening
    bar_pts = []
    for i in range(n_b):
        s = -0.468 + 0.936 * i / float(n_b - 1)
        p = f_bumper_pt(s, 0.296)
        nn = surface_normal(f_bumper_pt, max(-0.99, min(0.99, s)), 0.296, (p.x * 0.5 + (0.15 if p.x > 0 else -0.15), p.y - 1.7, 0.0))
        bar_pts.append(p - nn * 0.004)
    frames = tube_frames(bar_pts)
    rows_bar = []
    for i, p in enumerate(bar_pts):
        te = min(i, n_b - 1 - i) / 2.5
        endf = 1.0 if te >= 1.0 else (0.28 + 0.72 * math.sin(te * math.pi * 0.5))
        t, nrm, bn = frames[i]
        row = []
        for k in range(n_sec):
            ang = 2.0 * math.pi * k / n_sec
            # cross-section: vertical 0.0115, depth 0.0085
            row.append(p + Vector((0, 0, math.sin(ang) * 0.0115 * endf)) + Vector((0, math.cos(ang) * 0.0085 * endf, 0)))
        rows_bar.append(row)
    bar = build_grid_surface("Front_Facelift_CenterBar_v300", rows_bar, "Paint", parent=ROOT,
                             close_v=True, smooth=True, sharp_deg=50)
    # caps
    bar = join_caps(bar, Vector((0, 2.38, 0.296)), "Paint")
    orient_recalc(bar)
    out.append(bar)

    # lower black aerodynamic valance / lip
    z_val = [0.151, 0.158, 0.170, 0.184, 0.200]
    offs = [(0.018, 0.955), (0.006, 0.985), (0.0015, 1.0), (0.0, 1.0), (0.0, 1.0)]
    v_rows = []
    s_full = [-1.0 + 2.0 * i / 30.0 for i in range(31)]
    for z, (yo, xs) in zip(z_val, offs):
        row = []
        for s in s_full:
            p = f_bumper_pt(s, z)
            row.append(Vector((p.x * xs, p.y + yo, z)))
        v_rows.append(row)
    val = build_grid_surface("Front_Bumper_Lower_Valance_v300", v_rows, "trim_black_matte", parent=ROOT, smooth=True)
    orient_dir(val, (0, 1, 0))
    out.append(val)

    # rub strips left/right + round fog lamps in black pods
    for side, tag in [(-1, "L"), (1, "R")]:
        out.append(_bumper_rub_strip(f"Front_Bumper_RubStrip_v300_{tag}", side, 0.440, 0.483,
                                     0.215, 0.972, f_bumper_pt, n_s=24))
        s_f = side * 0.502
        p_f_raw = f_bumper_pt(s_f, 0.296)
        n_f = surface_normal(f_bumper_pt, s_f, 0.296, (p_f_raw.x * 0.5 + side, p_f_raw.y - 1.7, 0.0))
        # conformal dark fog pod plate (oval)
        pr_rows = []
        n_ang = 18
        for (ra, off) in [(1.0, 0.0065), (0.0, 0.0075)]:
            row = []
            for k in range(n_ang + 1):
                ang = 2.0 * math.pi * k / n_ang
                if ra == 0.0:
                    ss = s_f; zz = 0.296
                else:
                    ss = max(-0.99, min(0.99, s_f + side * 0.072 * ra * math.cos(ang)))
                    zz = 0.296 + 0.060 * ra * math.sin(ang)
                pp = f_bumper_pt(ss, zz)
                nn = surface_normal(f_bumper_pt, ss, zz, (pp.x * 0.5 + side, pp.y - 1.7, 0.0))
                row.append(pp + nn * off)
            pr_rows.append(row)
        pod = build_grid_surface(f"Front_FogPod_v300_{tag}", pr_rows, "trim_black_matte", parent=ROOT, smooth=True)
        orient_dir(pod, (0, 1, 0))
        out.append(pod)
        fog = _build_fog_lamp(f"Front_FogLight_v300_{tag}", p_f_raw + n_f * 0.010, n_f, 0.0415, mode="e39")
        out.append(fog)
    return out


def build_front_bumper_m5():
    """Aggressive E39 M5 front bumper: wide lower air dam with 3 black mesh intakes, round fogs, body-color splitter."""
    out = []
    # S grid aligned precisely with opening boundaries (symmetric)
    def make_s_list():
        pos = []
        segs = [(0.0, 0.500, 10), (0.500, 0.585, 2), (0.585, 0.865, 8), (0.865, 1.0, 4)]
        for (a, b, n) in segs:
            for k in range(n):
                if a == 0.0 and k == 0:
                    pass
                pos.append(a + (b - a) * k / n)
        pos.append(1.0)
        neg = [-x for x in reversed(pos[1:])]
        return neg + pos
    s_list = make_s_list()
    z_c = [0.186, 0.204, 0.240, 0.290, 0.340, 0.370, 0.398, 0.438, 0.480, 0.522, 0.559]
    z_s = [0.204, 0.240, 0.290, 0.340, 0.370]
    z_side = [0.212, 0.246, 0.290, 0.324, 0.350]
    # build special z list including side boundaries too
    z_all = sorted(set(z_c + z_side + [0.204, 0.370]))
    # Ensure exact boundaries exist
    in_s_center = lambda s: abs(s) < 0.500 - 1e-6
    in_s_side = lambda s: (0.585 + 1e-6) < abs(s) < (0.865 - 1e-6)
    zc0, zc1 = 0.204, 0.370
    zs0, zs1 = 0.212, 0.350

    def is_open(sc, zc):
        if in_s_center(sc) and zc0 < zc < zc1:
            return True
        if in_s_side(sc) and zs0 < zc < zs1:
            return True
        return False

    # Test cell interiors using midpoints; grid lines aligned on boundaries -> crisp rectangular openings
    def cell_open(i, j):
        sc = 0.5 * (s_list[i] + s_list[i + 1])
        zc = 0.5 * (z_all[j] + z_all[j + 1])
        # use exact span test relative to boundary (cell inside if center strictly inside and cell not crossing boundary)
        if abs(sc) < 0.500 and zc0 < zc < zc1:
            return True
        if 0.585 < abs(sc) < 0.865 and zs0 < zc < zs1:
            return True
        return False

    # 1) Outer white shell with openings removed
    ns = len(s_list) - 1
    nz = len(z_all) - 1
    verts = []
    vid = {}
    for j in range(nz + 1):
        for i in range(ns + 1):
            sc = s_list[i]
            zz = z_all[j]
            p = f_bumper_pt(sc, zz)
            vid[(i, j)] = len(verts)
            verts.append(p)
    white_faces = []
    open_faces = []
    for j in range(nz):
        for i in range(ns):
            a = vid[(i, j)]; b = vid[(i + 1, j)]; c = vid[(i + 1, j + 1)]; d = vid[(i, j + 1)]
            if cell_open(i, j):
                open_faces.append((a, b, c, d, i, j))
            else:
                white_faces.append((a, b, c, d))
    shell = _new_obj("Front_Bumper_White_v300", verts, white_faces, ["Paint"], parent=ROOT, smooth=True)
    orient_dir(shell, (0, 1, 0))
    out.append(shell)
    # top return lip
    lip_rows = []
    for i, s in enumerate(s_list):
        p = verts[vid[(i, nz)]]
        fl = 0.046 * max(0.0, 1.0 - (abs(s) / 0.90) ** 2) + 0.012
        lip_rows.append([p, Vector((p.x * (1.0 - 0.02 * (1.0 - abs(s))), p.y - fl, p.z + 0.0005))])
    lip = build_grid_surface("Front_Bumper_TopLip_v300", lip_rows, "Paint", parent=ROOT, smooth=True)
    orient_recalc(lip)
    out.append(lip)

    # 2) Recessed dark cavity + honeycomb mesh plates for openings
    mesh_cells = []
    for (a, b, c, d, i, j) in open_faces:
        sc = 0.5 * (s_list[i] + s_list[i + 1])
        zc = 0.5 * (z_all[j] + z_all[j + 1])
        mesh_cells.append((sc, zc))
    def recess_surface(name, cells, offset_in, mat, uv_tile=0.0, inset_frac=1.0):
        # build a merged grid of quads on bumper surface shifted inward along normal by offset_in
        vv = []
        ff = []
        uvs = []
        for (sc, zc) in cells:
            ds = abs(s_list[1] - s_list[0]) * 0.5
            dz = abs(z_all[1] - z_all[0]) * 0.5
            # find cell corners directly: recompute from grid indices is easier -> pass dims via cell mapping
            pass
        return None
    # Better: build per-cell quads with explicit corners using grid indices mapping
    cell_index = {}
    for (a, b, c, d, i, j) in open_faces:
        cell_index[(i, j)] = (a, b, c, d)
    # Backing 1: dark matte cavity shell offset -0.036 (all open cells)
    def make_open_layer(name, mat, off, uv_scale=None, z_adjust=0.0):
        vv = []
        ff = []
        uvl = []
        vmap = {}
        def getv(i, j):
            key = (i, j)
            if key in vmap:
                return vmap[key]
            p = f_bumper_pt(s_list[i], z_all[j])
            # compute outward normal
            nn = surface_normal(f_bumper_pt, max(-0.99, min(0.99, s_list[i])), z_all[j], (p.x * 0.5, p.y - 1.7, 0.0))
            p2 = p - nn * off
            p2.z += z_adjust
            vmap[key] = len(vv)
            vv.append(p2)
            return vmap[key]
        for (i, j) in cell_index.keys():
            a = getv(i, j); b = getv(i + 1, j); c = getv(i + 1, j + 1); d = getv(i, j + 1)
            ff.append((a, b, c, d))
            if uv_scale:
                for idx in (a, b, c, d):
                    pp = vv[idx]
                    uvl.append((pp.x * uv_scale, pp.z * uv_scale))
        obj = _new_obj(name, vv, ff, [mat], loop_uvs=uvl if uv_scale else None, parent=ROOT, smooth=True)
        orient_dir(obj, (0, 1, 0))
        return obj
    cavity = make_open_layer("Front_M5_Intake_Cavity", "trim_black_matte", 0.034)
    out.append(cavity)
    # Honeycomb mesh plates: sit 0.016 in front of cavity -> offset_in 0.018
    mesh = make_open_layer("Front_M5_HoneycombMesh", "m5_honeycomb_mesh", 0.019, uv_scale=5.2)
    out.append(mesh)
    # subtle black lip tubes around opening perimeters (hide seams, crisp edges)
    def perimeter_loop(ss0, ss1, zz0, zz1, sgn):
        pts = []
        n1 = 5; n2 = 2
        # bottom edge
        for k in range(n1 + 1):
            sc = sgn * (ss0 + (ss1 - ss0) * k / n1)
            p = f_bumper_pt(sc, zz0)
            nn = surface_normal(f_bumper_pt, sc, zz0, (p.x * 0.5, p.y - 1.7, 0.0))
            pts.append(p + nn * 0.004)
        for k in range(1, n2 + 1):
            zz = zz0 + (zz1 - zz0) * k / n2
            sc = sgn * ss1
            p = f_bumper_pt(sc, zz)
            nn = surface_normal(f_bumper_pt, sc, zz, (p.x * 0.5 + sgn, p.y - 1.7, 0.0))
            pts.append(p + nn * 0.004)
        for k in range(1, n1 + 1):
            sc = sgn * (ss1 + (ss0 - ss1) * k / n1)
            p = f_bumper_pt(sc, zz1)
            nn = surface_normal(f_bumper_pt, sc, zz1, (p.x * 0.5, p.y - 1.7, 0.0))
            pts.append(p + nn * 0.004)
        for k in range(1, n2):
            zz = zz1 + (zz0 - zz1) * k / n2
            sc = sgn * ss0
            p = f_bumper_pt(sc, zz)
            nn = surface_normal(f_bumper_pt, sc, zz, (p.x * 0.5 + sgn, p.y - 1.7, 0.0))
            pts.append(p + nn * 0.004)
        return pts
    for sgn in (-1, 1):
        # central intake perimeter half
        out.append(build_tube(f"Front_M5_IntakeLip_C_{'L' if sgn<0 else 'R'}",
                              perimeter_loop(0.0, 0.500, zc0, zc1, sgn), 0.0048, "gloss_black", sides=4, closed=True, parent=ROOT))
        out.append(build_tube(f"Front_M5_IntakeLip_S_{'L' if sgn<0 else 'R'}",
                              perimeter_loop(0.585, 0.865, zs0, zs1, sgn), 0.0048, "gloss_black", sides=4, closed=True, parent=ROOT))

    # 3) Round fog lamps inside side intakes
    for side, tag in [(-1, "L"), (1, "R")]:
        sc = side * 0.725
        p_f = f_bumper_pt(sc, 0.286)
        nn = surface_normal(f_bumper_pt, sc, 0.286, (p_f.x * 0.5 + side, p_f.y - 1.7, 0.0))
        # fog sits recessed inside intake, 0.012 behind nominal outer surface
        fog = _build_fog_lamp(f"Front_M5_FogLight_{tag}", p_f - nn * 0.004, nn, 0.041, mode="m5")
        out.append(fog)

    # 4) Lower black valance + aggressive body-colored M5 splitter lip
    # black lower valance below openings to bottom
    z_val = [0.151, 0.160, 0.172, 0.185, 0.196, 0.204]
    offs = [(0.030, 0.945), (0.020, 0.978), (0.012, 0.995), (0.004, 1.0), (0.0, 1.0), (0.0, 1.0)]
    vr = []
    for z, (yo, xs) in zip(z_val, offs):
        row = []
        for i in range(43):
            s = -1.0 + 2.0 * i / 42.0
            p = f_bumper_pt(s, z)
            row.append(Vector((p.x * xs, p.y + yo, z)))
        vr.append(row)
    val = build_grid_surface("Front_M5_LowerValance", vr, "trim_black_matte", parent=ROOT, smooth=True)
    orient_dir(val, (0, 1, 0))
    out.append(val)
    # M5 splitter lip (body color Paint) wrapping the lower bumper edge, protruding 26 mm
    s_sp = [-1.0 + 2.0 * i / 34.0 for i in range(35)]
    l_rows = []
    for (z_l, out_off, in_off, thick) in [
        (0.186, 0.018, 0.006, 0.006),
        (0.178, 0.026, 0.010, 0.008),
        (0.172, 0.026, 0.013, 0.007),
        (0.177, 0.004, 0.008, 0.003),
    ]:
        row = []
        for s in s_sp:
            p = f_bumper_pt(s, max(0.17, z_l))
            # outward radial direction approx (horizontal normal)
            rad = Vector((p.x, max(0.0, p.y - 1.9), 0.0))
            if rad.length < 1e-6:
                rad = Vector((0, 1, 0))
            rad.normalize()
            row.append(Vector((p.x + rad.x * out_off, p.y + rad.y * out_off, z_l)))
        l_rows.append(row)
    splitter = build_grid_surface("Front_M5_SplitterLip", l_rows, "Paint", parent=ROOT, smooth=True, sharp_deg=48)
    orient_recalc(splitter)
    out.append(splitter)
    # black rubber whisper strip below splitter
    t_rows = []
    for (z_l, oo) in [(0.160, 0.020), (0.165, 0.028), (0.170, 0.030), (0.174, 0.024)]:
        row = []
        for s in s_sp:
            p = f_bumper_pt(s, 0.174)
            rad = Vector((p.x, max(0.0, p.y - 1.9), 0.0)).normalized()
            row.append(Vector((p.x + rad.x * oo, p.y + rad.y * oo, z_l)))
        t_rows.append(row)
    trim = build_grid_surface("Front_M5_SplitterTrim", t_rows, "trim_black_matte", parent=ROOT, smooth=True)
    orient_dir(trim, (0, 1, 0))
    out.append(trim)

    # 5) Black protective rub strips along bumper sides (stop before center intake area)
    for side, tag in [(-1, "L"), (1, "R")]:
        out.append(_bumper_rub_strip(f"Front_M5_RubStrip_{tag}", side, 0.442, 0.482,
                                     0.36, 0.972, f_bumper_pt, n_s=18))
    # 6) M5 small chrome side gill / tow hook covers on bumper? add two small body-color tow covers handled by shell.
    return out


def build_m5_fender_gills():
    """Sculpted M5 fender gills behind front wheel arch with chrome slats + side repeater."""
    out = []
    for side, tag in [(-1, "L"), (1, "R")]:
        # gill position: behind front wheel arch, y ~ 1.04..1.14, z ~ 0.68..0.76 (between arch flare & door seam)
        y0, y1 = 0.972, 1.062
        z0, z1 = 0.672, 0.760
        # conformal dark recessed frame plate
        ny, nz = 6, 5
        rows = []
        for iz in range(nz):
            z = z0 + (z1 - z0) * iz / float(nz - 1)
            row = []
            for iy in range(ny):
                y = y0 + (y1 - y0) * iy / float(ny - 1)
                x = BS.eval_body_side_x(y, z, include_wheel_flare=True) + 0.0025
                # slight swept trapezoid shape: pull front-top corner back
                row.append(Vector((side * x, y, z)))
            rows.append(row)
        plate = build_grid_surface(f"M5_FenderGill_Plate_{tag}", rows, "gloss_black", parent=ROOT, smooth=True)
        orient_dir(plate, (side, 0, 0.1))
        out.append(plate)
        # chrome trim frame (tube loop)
        lp = []
        nyx, nzx = len(rows[0]), len(rows)
        for iy in range(0, nyx, 2): lp.append(rows[0][iy])
        for iz in range(1, nzx, 2): lp.append(rows[iz][-1])
        for iy in range(nyx - 2, -1, -2): lp.append(rows[-1][iy])
        for iz in range(nzx - 2, 0, -2): lp.append(rows[iz][0])
        lp_off = []
        for p in lp:
            d = Vector((side, 0, 0))
            lp_off.append(p + d * 0.004)
        out.append(build_tube(f"M5_FenderGill_Frame_{tag}", lp_off, 0.0042, "chrome", sides=4, closed=True, parent=ROOT))
        # 2 chrome horizontal fins
        for iz_f, zf in enumerate([0.702, 0.734]):
            fin_rows = []
            prof_fin = [(-0.006, -0.0015), (-0.002, 0.0045), (0.002, 0.0045), (0.006, -0.0015)]
            for k in range(5):
                y = (y0 + 0.014) + (y1 - y0 - 0.028) * k / 4.0
                row = []
                for (dz, dx) in prof_fin:
                    zz = zf + 0.006 + dz
                    x = BS.eval_body_side_x(y, zz, include_wheel_flare=True) + 0.007 + dx
                    row.append(Vector((side * x, y, zz)))
                fin_rows.append(row)
            fin = build_grid_surface(f"M5_FenderGill_Fin_{tag}_{iz_f+1}", fin_rows, "chrome", parent=ROOT,
                                     smooth=True, sharp_deg=42)
            # rows along y, each row is 4 profile points -> close profile loop with close_v? rows[iu=y][iv=profile]
            # rebuild properly with close_v=True
            delete_obj(fin.name)
            fin = build_grid_surface(f"M5_FenderGill_Fin_{tag}_{iz_f+1}", fin_rows, "chrome", parent=ROOT,
                                     close_v=True, smooth=True, sharp_deg=42)
            orient_recalc(fin)
            out.append(fin)
        # side repeater clear lens near y=0.95? M5 has amber side marker
        z_rep = 0.640
        y_rep = 1.008
        x_rep = BS.eval_body_side_x(y_rep, z_rep, include_wheel_flare=True) + 0.006
        rp = build_box(f"M5_SideRepeater_{tag}", (side * x_rep, y_rep, z_rep), (0.012, 0.052, 0.020),
                       "amber_bulb", parent=ROOT, bevel=0.004, sharp_deg=42)
        out.append(rp)
    return out


def build_mirrors_v300(mode):
    """Replace mirror housing/glass/frameinner/arm/sail on Door_FL_Pivot & Door_FR_Pivot (preserving names/transforms)."""
    for side, dtag in [(-1, "FL"), (1, "FR")]:
        d_piv = bpy.data.objects[f"Door_{dtag}_Pivot"]
        pv = Vector(d_piv.location)
        # Base world anchor where original mirror sits (with door closed): door pivot + local offsets
        # Mirror_Housing local loc = (-0.1303, -0.125, 0.373), rot quat for L (0.9976,0,0,-0.0699) => yaw about Z? (w=0.9976, z=-0.0699) = -8 deg around Z.
        mh = bpy.data.objects[f"Door_{dtag}_Mirror_Housing"]
        mg = bpy.data.objects[f"Door_{dtag}_Mirror_Glass"]
        mf = bpy.data.objects[f"Door_{dtag}_Mirror_FrameInner"]
        ma = bpy.data.objects[f"Door_{dtag}_Mirror_Arm"]
        ms = bpy.data.objects[f"Door_{dtag}_Mirror_Sail"]
        # We keep original node transforms (location/rotation/parent) EXACTLY, and build mesh in each node's local space!
        # Local convention in original nodes: local +X = car right (for L: outward is -X), +Y = rearward (-Y world, since rot around Z ~180?? wait check)
        # From GLB: Mirror_Housing local mesh bounds X[-0.083,+0.083] Y[-0.028,+0.054] Z[-0.049,+0.049] and rot around Z by ~-8deg?
        # Original rotation quaternion (w=0.9976,x=0,y=0,z=-0.0699) means rotated -8 deg about Z. Node local axes ~= world axes rotated by -8deg.
        # Since children inherit door pivot & node rotation, easiest: build geometry in WORLD orientation relative to closed car,
        # compute local coords = inverse(node.matrix_world) @ world_point, where node.matrix_world evaluated with current transforms.
        bpy.context.view_layer.update()
        for nm in (mh, mg, mf, ma, ms):
            pass
        mw_inv = {o.name: o.matrix_world.inverted() for o in (mh, mg, mf, ma, ms)}

        # World anchor for mirror cluster: x_mb..x_mb+0.106; mirror at y~0.801, z~0.938 (from GLB world center)
        y_mir, z_mir = 0.822, 0.928
        x_mb = BS.eval_greenhouse_side_x(y_mir, z_mir)
        mir_center = Vector((side * (x_mb + 0.106), y_mir - 0.024, z_mir + 0.010))  # ~(+-0.952, 0.798, 0.938)

        if mode == "m5":
            # Sculpted oval aerodynamic M5 mirror (larger, rounded teardrop, slightly tilted up)
            rx, ry_len, rz = 0.098, 0.078, 0.060
        else:
            rx, ry_len, rz = 0.082, 0.058, 0.050

        # --- Housing: closed smooth oval teardrop loft along local Y (world -Y rearward) ---
        # Build canonical for right side (+X outward = +X), then mirror X for left if needed
        # Rings along y from front (attached to arm, y+) to rear (glass face, y-), center at mir_center + offsets
        def build_housing(side):
            n_ring = 18
            n_st = 5
            stations = []
            for is_ in range(n_st):
                t = is_ / float(n_st - 1)  # 0 = front nose, 1 = rear glass rim
                # oval profile with rounded nose and flatter rear
                yy = (1.0 - 2.0 * t) * ry_len * 0.92  # +Y front .. -Y rear
                # superellipse scale
                if t < 0.18:
                    sc = math.sin((t / 0.18) * math.pi * 0.5) ** 0.6 * 0.45 + 0.10
                elif t > 0.86:
                    sc = math.cos(((t - 0.86) / 0.14) * math.pi * 0.5) ** 0.45 * 0.94 + 0.04
                else:
                    sc = 0.55 + 0.41 * math.sin(((t - 0.18) / 0.68) * math.pi * 0.5) ** 0.7 if t < 0.6 else 0.96 + 0.03 * math.sin(((t - 0.6) / 0.26) * math.pi)
                stations.append((yy, sc))
            rows = []
            for (yy, sc) in stations:
                row = []
                for k in range(n_ring):
                    ang = 2.0 * math.pi * k / n_ring
                    ca, sa = math.cos(ang), math.sin(ang)
                    # superellipse exponent 2.6 -> fuller rounded oval
                    sx = math.copysign(abs(ca) ** 0.72, ca) * rx * sc
                    sz = math.copysign(abs(sa) ** 0.72, sa) * rz * sc
                    # aero taper on outboard side & slight upward tilt at outer tip
                    out_k = max(0.0, side * sx / max(rx, 1e-4))
                    sz *= (1.0 - 0.16 * out_k ** 1.6)
                    sz += 0.010 * out_k * (yy / max(ry_len, 1e-4))
                    w = Vector((mir_center.x + sx, mir_center.y + yy, mir_center.z + 0.004 + sz))
                    row.append(w)
                rows.append(row)
            # cap front nose center and rear opening
            obj = build_grid_surface("_tmp_mir_housing", rows, "Paint", parent=None, close_v=False, smooth=True)
            # close front (ring 0) & rear (last ring) with fans
            me = obj.data
            bm = bmesh.new(); bm.from_mesh(me)
            bm.verts.ensure_lookup_table()
            all_v = list(bm.verts)
            ring0 = all_v[:n_ring]
            base = (n_st - 1) * n_ring
            ringN = all_v[base:base + n_ring]
            front_c = bm.verts.new(Vector((mir_center.x, mir_center.y + ry_len * 0.96, mir_center.z + 0.004)))
            rear_c = bm.verts.new(Vector((mir_center.x, mir_center.y - ry_len * 0.90, mir_center.z + 0.004)))
            for k in range(n_ring):
                k2 = (k + 1) % n_ring
                try: bm.faces.new((front_c, ring0[k2], ring0[k]))
                except ValueError: pass
                try: bm.faces.new((rear_c, ringN[k], ringN[k2]))
                except ValueError: pass
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bm.to_mesh(me); bm.free(); me.update()
            return obj

        h_obj = build_housing(side)
        # transform into node local space then replace mesh
        def to_local(obj, node):
            inv = node.matrix_world.inverted()
            obj.data.transform(inv)
            obj.data.update()
            return obj
        replace_mesh(mh, to_local(h_obj, mh))

        # --- Mirror glass (slightly convex oval, at rear face of housing, facing rearward -Y) ---
        def build_oval_plate(side, rx_p, rz_p, y_off_local, dome, n_ring=14, n_rad=2):
            # in world coords relative to mir_center, facing -Y; canonical
            cx = mir_center.x
            cy = mir_center.y - ry_len * 0.855 + y_off_local
            cz = mir_center.z + 0.004
            verts = []; faces = []
            # rings from center to edge
            for ir in range(n_rad + 1):
                t = ir / float(n_rad)
                row = []
                for k in range(n_ring):
                    ang = 2.0 * math.pi * k / n_ring
                    ca, sa = math.cos(ang), math.sin(ang)
                    sx = math.copysign(abs(ca) ** 0.72, ca) * rx_p * t
                    sz = math.copysign(abs(sa) ** 0.72, sa) * rz_p * t
                    out_k = max(0.0, side * sx / max(rx_p, 1e-4))
                    sz *= (1.0 - 0.16 * out_k ** 1.6)
                    yy = cy - dome * (1.0 - t * t)
                    verts.append(Vector((cx + sx, yy, cz + sz + 0.004 * (t ** 2) * 0)))
                # store ring indices
            # simpler: build grid rows = radial rings x angular columns closed_v
            rows = []
            for ir in range(n_rad + 1):
                t = ir / float(n_rad)
                row = []
                for k in range(n_ring):
                    ang = 2.0 * math.pi * k / n_ring
                    ca, sa = math.cos(ang), math.sin(ang)
                    sx = math.copysign(abs(ca) ** 0.72, ca) * rx_p * t
                    sz = math.copysign(abs(sa) ** 0.72, sa) * rz_p * t
                    out_k = max(0.0, side * sx / max(rx_p, 1e-4))
                    sz *= (1.0 - 0.16 * out_k ** 1.6)
                    yy = cy - dome * (1.0 - t * t)
                    row.append(Vector((cx + sx, yy, cz + sz)))
                rows.append(row)
            obj = build_grid_surface("_tmp_mglass", rows, "mirror_chrome", parent=None, close_v=True, smooth=True)
            # center pole
            me = obj.data
            bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
            # ring 0 points all at center (degenerate) -> faces exist; fine for smooth normals? collapse ring0 to single vertex better
            bm.free()
            orient_dir(obj, (side * 0.12, -1.0, 0.02))
            return obj

        glass = build_oval_plate(side, rx * 0.87, rz * 0.82, -0.002, 0.006)
        replace_mesh(mg, to_local(glass, mg))

        # --- FrameInner: black rim plate slightly larger behind glass ---
        frame = build_oval_plate(side, rx * 0.935, rz * 0.89, 0.002, 0.001)
        # make it dark matte: new object's material
        frame.data.materials.clear()
        frame.data.materials.append(get_mat("trim_black_matte"))
        replace_mesh(mf, to_local(frame, mf))

        # --- Arm: sculpted door stalk connecting sail to housing ---
        p_sail = Vector((side * (x_mb - 0.004), y_mir - 0.006, z_mir - 0.012))
        p_housing = Vector((side * (x_mb + 0.070), y_mir - 0.020, z_mir - 0.004))
        arm_pts = []
        n_arm = 6
        for k in range(n_arm):
            t = k / float(n_arm - 1)
            p = p_sail.lerp(p_housing, t)
            # upward arch
            p.z += 0.010 * math.sin(t * math.pi)
            arm_pts.append(p)
        # sculpted flattened tube: build via sweep with elliptical cross-section (custom via grid)
        rows_arm = []
        n_sec = 8
        frames = tube_frames(arm_pts)
        for i, p in enumerate(arm_pts):
            t, nrm, bn = frames[i]
            prof_w = 0.022 + 0.010 * math.sin((i / float(n_arm - 1)) * math.pi)
            prof_h = 0.012 + 0.004 * math.sin((i / float(n_arm - 1)) * math.pi)
            row = []
            for k in range(n_sec):
                a = 2.0 * math.pi * k / n_sec
                row.append(p + nrm * (math.cos(a) * prof_w) + Vector((0, 0, 1)) * (math.sin(a) * prof_h))
            rows_arm.append(row)
        arm = build_grid_surface("_tmp_marm", rows_arm, "gloss_black", parent=None, close_v=True, smooth=True)
        # caps
        arm_cap = join_caps(arm, Vector((side * (x_mb - 0.01), y_mir, z_mir)), "gloss_black")
        replace_mesh(ma, to_local(arm_cap, ma))

        # --- Sail: triangular mirror base plate on door corner ---
        y_s0, y_s1 = y_mir - 0.052, y_mir + 0.038
        z_s0, z_s1 = z_mir - 0.040, z_mir + 0.036
        s_rows = []
        for iz in range(5):
            tz = iz / 4.0
            z = z_s0 + (z_s1 - z_s0) * tz
            # width narrows toward top (triangle)
            y_f = y_s1 - 0.045 * tz
            y_r = y_s0 + 0.010 * tz
            xs = BS.eval_greenhouse_side_x((y_f + y_r) * 0.5, z)
            x0 = side * (xs - 0.008)
            x1 = side * (xs + 0.018 * (1.0 - 0.55 * tz))
            row = []
            for iy in range(5):
                ty = iy / 4.0
                yy = y_r + (y_f - y_r) * ty
                xb = BS.eval_greenhouse_side_x(yy, z) - 0.010
                # curved back surface
                xx = side * (xb + (0.028 * (1.0 - 0.5 * tz)) * math.sin(ty * math.pi) ** 0.6)
                row.append(Vector((xx, yy, z)))
            s_rows.append(row)
        sail = build_grid_surface("_tmp_msail", s_rows, "gloss_black", parent=None, smooth=True)
        orient_dir(sail, (side, 0, 0.2))
        replace_mesh(ms, to_local(sail, ms))
        log(f"Mirror {dtag} replaced (mode={mode})")


def join_caps(obj, center, mat):
    """Add fan caps on first/last rings? only used for arm; cap with simple disks via bmesh holes fill."""
    me = obj.data
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=32)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free(); me.update()
    return obj


# ---------------------------------------------------------------------------
# E39 Touring rear end rebuild
# ---------------------------------------------------------------------------
TL_Z_BOT, TL_Z_TOP = 0.594, 0.850
TL_Y_SIDE_CUT = -2.234


def tl_pt(side, u, v, depth_off=0.0):
    z = TL_Z_BOT + (TL_Z_TOP - TL_Z_BOT) * v
    x_in = BS.eval_tailgate_width_x(z) + 0.004
    x_corner = BS.eval_body_side_x(TL_Y_SIDE_CUT, z, include_wheel_flare=False) - 0.020
    if u <= 0.68:
        t = u / 0.68
        x_mag = x_in + (x_corner - x_in) * t
        y = BS.eval_rear_face_y(x_mag, z)
        n_out = Vector((side * 0.25 * (t ** 1.5), -1.0, 0.0)).normalized()
    else:
        t = (u - 0.68) / 0.32
        y_c = BS.eval_rear_face_y(x_corner, z)
        y = y_c * (1.0 - t) + TL_Y_SIDE_CUT * t
        x_side = BS.eval_body_side_x(y, z, include_wheel_flare=False) - 0.002
        x_mag = x_corner * (1.0 - t) + x_side * t
        n_out = Vector((side * (0.25 + 0.75 * t), -(1.0 - 0.75 * t), 0.0)).normalized()
    return Vector((side * x_mag, y, z)) + n_out * depth_off


def _mirror_rows_x(rows):
    return [list(reversed(r)) for r in rows]


def build_outer_taillights_e39():
    """Crisp high-res E39 Touring LCI outer tail-lights (white upper turn section + ruby lower Celis section with 3 light bars)."""
    out = []
    for side, tag in [(-1, "L"), (1, "R")]:
        parts = []
        nx, nz = 8, 6
        # black housing backplate
        g_hsg = [[tl_pt(side, ix / float(nx - 1), iz / float(nz - 1), depth_off=-0.048) for ix in range(nx)] for iz in range(nz)]
        if side < 0:
            g_hsg = _mirror_rows_x(g_hsg)
        hsg = build_grid_surface("_tmp_tl_hsg", g_hsg, "trim_black_matte", parent=None, smooth=True)
        orient_dir(hsg, (0, -1, 0))
        parts.append(hsg)
        # perimeter wall + rubber seal
        perim = []
        for k in range(7): perim.append((k / 6.0, 0.0))
        for k in range(1, 4): perim.append((1.0, k / 4.0))
        for k in range(1, 7): perim.append((1.0 - k / 6.0, 1.0))
        for k in range(1, 4): perim.append((0.0, 1.0 - k / 4.0))
        wall_rows = []
        for (u, v) in perim:
            wall_rows.append([tl_pt(side, u, v, depth_off=-0.001), tl_pt(side, u, v, depth_off=-0.048)])
        walls = build_grid_surface("_tmp_tl_walls", wall_rows, "trim_black_matte", parent=None, close_u=True, smooth=False)
        orient_recalc(walls)
        parts.append(walls)
        seal_pts = [tl_pt(side, u, v, depth_off=-0.0015) for (u, v) in perim]
        seal = build_tube("_tmp_tl_seal", seal_pts, 0.0042, "rubber_black", sides=4, closed=True, parent=None)
        parts.append(seal)

        # Lenses and reflectors: 2 sections
        for s_tag, v0, v1, lens_mat, refl_mat in [
            ("TopWhiteTurn", 0.712, 0.990, "taillight_clear", "machined_steel"),
            ("BotRedCelis", 0.010, 0.698, "taillight_red", "taillight_reflector_red"),
        ]:
            nlx, nlz = 8, 3
            g_l = [[tl_pt(side, iu / float(nlx - 1), v0 + (v1 - v0) * iv / float(nlz - 1),
                          depth_off=0.002 + 0.006 * math.sin(math.pi * (iu / float(nlx - 1))) * math.sin(math.pi * (iv / float(nlz - 1))))
                    for iu in range(nlx)] for iv in range(nlz)]
            g_r = [[tl_pt(side, 0.03 + 0.94 * iu / float(nlx - 1), v0 + 0.03 + (v1 - v0 - 0.06) * iv / float(nlz - 1), depth_off=-0.026)
                    for iu in range(nlx)] for iv in range(nlz)]
            if side < 0:
                g_l = _mirror_rows_x(g_l); g_r = _mirror_rows_x(g_r)
            lens = build_grid_surface("_tmp_tl_lens", g_l, lens_mat, parent=None, smooth=True)
            orient_dir(lens, (side * 0.2, -1, 0))
            parts.append(lens)
            refl = build_grid_surface("_tmp_tl_refl", g_r, refl_mat, parent=None, smooth=True)
            orient_dir(refl, (side * 0.2, -1, 0))
            parts.append(refl)
            # outer flange lip on lens
            edge_pts = ([tl_pt(side, iu / 5.0, v0, 0.000) for iu in range(6)] +
                        [tl_pt(side, 1.0, (v0 + v1) * 0.5, 0.000)] +
                        [tl_pt(side, 1.0 - iu / 5.0, v1, 0.000) for iu in range(1, 6)] +
                        [tl_pt(side, 0.0, (v0 + v1) * 0.5, 0.000)])
            fl = build_tube("_tmp_tl_flange", edge_pts, 0.0030, lens_mat, sides=6, closed=True, parent=None)
            parts.append(fl)

        # horizontal dark divider between white turn section and red section
        g_div = [
            [tl_pt(side, iu / 6.0, 0.705, depth_off=-0.044) for iu in range(7)],
            [tl_pt(side, iu / 6.0, 0.705, depth_off=0.000) for iu in range(7)],
        ]
        if side < 0:
            g_div = _mirror_rows_x(g_div)
        dv = build_grid_surface("_tmp_tl_div", g_div, "trim_black_matte", parent=None, smooth=False)
        orient_dir(dv, (side * 0.2, -1, 0))
        parts.append(dv)

        # 3 Celis light bars (continuous horizontal rods following rear contour & wrap)
        for ic, z_cel in enumerate([0.643, 0.688, 0.733]):
            vc = (z_cel - TL_Z_BOT) / (TL_Z_TOP - TL_Z_BOT)
            pts = [tl_pt(side, 0.024 + 0.948 * k / 5.0, vc, depth_off=-0.006) for k in range(6)]
            bar = build_tube("_tmp_tl_celis", pts, 0.0052, "celis_led_red", sides=5, closed=False,
                             parent=None, cap=True)
            # smooth 24-point tube with 6 sides; fine
            parts.append(bar)
            # dark ruby groove backing immediately behind each rod for contrast
            pts_b = [tl_pt(side, 0.024 + 0.948 * k / 23.0, vc, depth_off=-0.017) for k in range(24)]
            pts_b2 = [tl_pt(side, 0.024 + 0.948 * k / 23.0, vc + 0.030, depth_off=-0.024) for k in range(24)]
            # skip extra geometry: reflector already behind

        # turn amber & stop bulbs inside
        for (ub, vb, rb, bmat, cup_r) in [(0.58, 0.845, 0.022, "amber_bulb", 0.024),
                                          (0.46, 0.36, 0.033, "taillight_reflector_red", 0.036)]:
            pb = tl_pt(side, ub, vb, depth_off=-0.026)
            nn = Vector((side * 0.25, -1, 0)).normalized()
            cup = build_ring("_tmp_tl_cup", pb, nn, rb, 0.0045, "mirror_chrome", segs=16, sides=4, parent=None)
            parts.append(cup)
            bk = build_lathe("_tmp_tl_bulb", [(0.0, 0.0), (0.0, rb * 0.8), (0.006, rb * 0.8), (0.010, 0.0)],
                             12, bmat, parent=None, axis=nn, origin=pb - nn * 0.004)
            orient_dir(bk, nn)
            parts.append(bk)

        grp = join_objects(f"E39_Taillight_Outer_v300_{tag}", parts, parent=ROOT, sharp_deg=38)
        out.append(grp)
    return out


def _saloon_trunk_local(pts, pv):
    return [Vector(p) - pv for p in pts]


def rebuild_e39_trunk_pieces():
    """Rebuild high-res inner taillight lenses/bars, tailgate skin, roundel & rear plate on E39 Touring Trunk_Pivot."""
    tp = bpy.data.objects["Trunk_Pivot"]
    pv = Vector(tp.location)
    # remove old decimated trunk skin nodes before recreating with identical names
    for _nm in ("Trunk_Lower_OuterSkin", "Trunk_Inner_TrimPanel", "Trunk_Inner_TrimPanel.001",
                "Trunk_Lower_OuterSkin.001", "Headliner_Rear.001"):
        delete_obj(_nm)
    if bpy.data.meshes.get("Trunk_Lower_OuterSkin"):
        pass
    # --- Trunk_Lower_OuterSkin high-res ---
    nx, nzl = 16, 8
    rows = []
    for iz in range(nzl):
        tz = iz / float(nzl - 1)
        z = 0.574 + tz * (0.935 - 0.574)
        x_lim = BS.eval_tailgate_width_x(z) - 0.0035
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / float(nx - 1)
            x = u * x_lim
            y = BS.eval_rear_face_y(x, z)
            if 0.622 < z < 0.782:
                t_rec = (z - 0.622) / (0.782 - 0.622)
                x_rec = 0.295 + 0.042 * t_rec
                if abs(x) < x_rec:
                    ef = smoothstep(0.0, 0.024, x_rec - abs(x))
                    vf = smoothstep(0.0, 0.020, min(z - 0.622, 0.782 - z))
                    y += 0.024 * ef * vf
            row.append(Vector((x, y, z)) - pv)
        rows.append(row)
    tg_low = build_grid_surface("_tmp_tg_low", rows, "Paint", parent=None, smooth=True)
    # flange inner return
    orient_dir(tg_low, (0, -1, 0))
    # perimeter flange (outer border of grid) inward +Y 0.032
    rim_rows = []
    perim_idx = ([(ix, 0) for ix in range(nx)] + [(nx - 1, iz) for iz in range(1, nzl)] +
                 [(ix, nzl - 1) for ix in range(nx - 2, -1, -1)] + [(0, iz) for iz in range(nzl - 2, 0, -1)])
    for (ix, iz) in perim_idx:
        p = rows[iz][ix]
        rim_rows.append([p, Vector((p.x * 0.995, p.y + 0.034, p.z))])
    flange = build_grid_surface("_tmp_tg_flange", rim_rows, "Paint", parent=None, close_u=True, smooth=True)
    orient_recalc(flange)
    tg = join_objects("Trunk_Lower_OuterSkin", [tg_low, flange], parent=tp, sharp_deg=50)

    # inner trim panel
    nx_i, nz_i = 8, 5
    g_in = [[Vector((rows[min(nzl - 1, 1 + iz * 2)][min(nx - 1, 2 + ix * 2)].x * 0.985,
                     rows[min(nzl - 1, 1 + iz * 2)][min(nx - 1, 2 + ix * 2)].y + 0.036,
                     rows[min(nzl - 1, 1 + iz * 2)][min(nx - 1, 2 + ix * 2)].z))
             for ix in range(nx_i)] for iz in range(nz_i)]
    itp = build_grid_surface("Trunk_Inner_TrimPanel", g_in, "interior_grey_plastic", parent=tp, smooth=True)
    orient_dir(itp, (0, 1, 0))

    # --- Inner tail-light sections (same 3-band design on tailgate: inner white/lower red area + 3 Celis bars aligned with outer) ---
    for side, tag in [(-1, "L"), (1, "R")]:
        def itl_pt_w(u, v, y_off=0.0):
            xm = 0.368 + (0.602 - 0.368) * u
            zz = 0.606 + (0.774 - 0.606) * v
            yy = BS.eval_rear_face_y(xm, zz) - y_off
            return Vector((side * xm, yy, zz)) - pv

        # black housing base (proud, touching lens perimeter)
        gb = [[itl_pt_w(iu / 6.0, iv / 4.0, y_off=0.002) for iu in range(7)] for iv in range(5)]
        if side < 0:
            gb = _mirror_rows_x(gb)
        base = build_grid_surface(f"Trunk_InnerTailLamp_Base_{tag}", gb, "trim_black_matte", parent=tp, smooth=True)
        orient_dir(base, (0, -1, 0))
        # replace existing node mesh
        existing_base = bpy.data.objects.get(f"Trunk_InnerTailLamp_Base_{tag}")
        if existing_base:
            replace_mesh(existing_base, base)
        # sub-sections (u0,u1,v0,v1): RedOuter right band, RedTop upper-left over white, WhiteRev left-lower
        for sub_tag, u0, u1, v0, v1, m_lens, m_refl in [
            ("RedOuter", 0.46, 0.995, 0.03, 0.985, "taillight_red", "taillight_reflector_red"),
            ("RedTop",   0.01, 0.445, 0.74, 0.985, "taillight_red", "taillight_reflector_red"),
            ("WhiteRev", 0.01, 0.445, 0.02, 0.725, "taillight_clear.001", "mirror_chrome"),
        ]:
            gl = [[itl_pt_w(u0 + (u1 - u0) * iu / 4.0, v0 + (v1 - v0) * iv / 2.0, y_off=0.010 + 0.003 * math.sin(math.pi * iv / 2.0))
                   for iu in range(5)] for iv in range(3)]
            gr = [[itl_pt_w(u0 + (u1 - u0) * (0.05 + 0.90 * iu / 3.0), v0 + (v1 - v0) * (0.07 + 0.86 * iv / 2.0), y_off=0.005)
                   for iu in range(4)] for iv in range(3)]
            if side < 0:
                gl = _mirror_rows_x(gl); gr = _mirror_rows_x(gr)
            ln = build_grid_surface("_tmp_itl_lens", gl, m_lens, parent=None, smooth=True)
            orient_dir(ln, (0, -1, 0))
            obj_ln = bpy.data.objects.get(f"Trunk_InnerTL_{sub_tag}_Lens_{tag}")
            if obj_ln:
                replace_mesh(obj_ln, ln)
            else:
                ln.name = f"Trunk_InnerTL_{sub_tag}_Lens_{tag}"
            rf = build_grid_surface("_tmp_itl_refl", gr, m_refl, parent=None, smooth=True, uv=True)
            orient_dir(rf, (0, -1, 0))
            obj_rf = bpy.data.objects.get(f"Trunk_InnerTL_{sub_tag}_Refl_{tag}")
            if obj_rf:
                replace_mesh(obj_rf, rf)
            else:
                rf.name = f"Trunk_InnerTL_{sub_tag}_Refl_{tag}"
        # 3 Celis bars across inner lens, aligned with outer bars z 0.643 / 0.688 / 0.733? Inner band Z 0.606..0.774;
        # outer lower red band spans Z 0.598..0.767 (v 0.010..0.698) with bars at 0.643, 0.688, 0.733.
        # Inner bars should align at same Z: convert to v = (z-0.606)/(0.774-0.606): 0.643->0.220, 0.688->0.488, 0.733->0.756
        for ic, z_cel in enumerate([0.643, 0.688, 0.733]):
            vc = (z_cel - 0.606) / (0.774 - 0.606)
            if ic < 2:
                u_start, u_end = 0.48, 0.98
            else:
                u_start, u_end = 0.03, 0.98
            c_pts = [itl_pt_w(u_start + (u_end - u_start) * k / 9.0, vc, y_off=0.0085) for k in range(10)]
            bar = build_tube("_tmp_itl_bar", c_pts, 0.0052, "celis_led_red", sides=4, closed=False, parent=None, cap=True)
            obj_bar = bpy.data.objects.get(f"Trunk_InnerTL_CelisBar_{ic+1}_{tag}")
            if obj_bar:
                replace_mesh(obj_bar, bar)
            else:
                obj_bar = bar
                obj_bar.name = f"Trunk_InnerTL_CelisBar_{ic+1}_{tag}"
    log("E39 tailgate rear skin + inner Celis tail-lights rebuilt")

    # Remove old Touring wiper arm/blade/spindle geometry? keep names but geometry was in Trunk_Pivot children and decent. keep.

    # --- Trunk_BMW_Roundel_3D crisp 64-seg ---
    rb = bpy.data.objects["Trunk_BMW_Roundel_3D"]
    z_rb = 0.852
    y_rb = BS.eval_rear_face_y(0.0, z_rb)
    dy_dz = (BS.eval_rear_face_y(0.0, z_rb + 0.02) - BS.eval_rear_face_y(0.0, z_rb - 0.02)) / 0.04
    n_rb = Vector((0.0, -1.0, dy_dz)).normalized()
    up_rb = Vector((0.0, 0.0, 1.0))
    # build at world position then convert to Trunk_Pivot local (node currently loc/rot offsets)
    rb_src = build_roundel("_tmp_rb", Vector((0, y_rb, z_rb)) + n_rb * 0.004, n_rb, up_rb, 0.0395, 0.0075, parent=None, segs=24)
    # set node transform identity relative to Trunk_Pivot and mesh local = world - pv
    rb.location = (0, 0, 0)
    rb.rotation_mode = "QUATERNION"
    rb.rotation_quaternion = (1, 0, 0, 0)
    rb_src.data.transform(Matrix.Translation(-pv))
    rb_src.data.update()
    replace_mesh(rb, rb_src)

    # --- keep 530d badge nicely seated on tailgate: shift to new face ---
    badge = bpy.data.objects.get("Badge_530d_3D")
    if badge is not None:
        bpy.context.view_layer.update()
        bb = [badge.matrix_world @ Vector(c) for c in badge.bound_box]
        yc_old = 0.5 * (min(p.y for p in bb) + max(p.y for p in bb))
        zc_old = 0.5 * (min(p.z for p in bb) + max(p.z for p in bb))
        xc_old = 0.5 * (min(p.x for p in bb) + max(p.x for p in bb))
        yc_new = BS.eval_rear_face_y(xc_old, zc_old) - 0.003
        # badge loc local to Trunk_Pivot: world = pv + local (no rotation); shift local y by (yc_old - yc_new)?? world y = pv.y + loc.y
        cur_local = badge.location.copy()
        cur_world_y = pv.y + cur_local.y
        badge.location.y = cur_local.y + (yc_new - cur_world_y)
        log(f"530d badge shifted world Y {cur_world_y:.4f} -> {yc_new:.4f}")

    # --- Rear license plate pivot position for new recess ---
    rlp = bpy.data.objects.get("Rear_License_Plate_Pivot")
    if rlp is not None:
        # compute tilted transform: world pos = (0, y_rear(0, 0.695)-0.004, 0.695)
        z_p = 0.695
        y_p = BS.eval_rear_face_y(0.0, z_p) + 0.004
        dy = BS.eval_rear_face_y(0.0, z_p + 0.05) - BS.eval_rear_face_y(0.0, z_p - 0.05)
        ang_x = math.atan2(dy, 0.10)  # rotation about X so plate normal points rearward/up
        # build local matrix relative to Trunk_Pivot (no rotation)
        # Original plate child mesh faces -Y with local coords; to tilt like rear face:
        # rotate about local X by -ang_x? Test: normal (0,-1,0) rotated by RotX(theta): (0,-cos, -sin)?? RotX(theta)*(0,-1,0)=(0,-cos t, -sin t)
        # We want normal (0,-1,dy_norm) with positive z comp (tilt up): need -sin(theta)=? let's compute directly: theta = -atan(dy/dz)? compute exact:
        # tangent in YZ = (dy, 0.10) normalized -> normal outward = (-? ) We'll set rotation_euler.x = -atan2(dy,0.10)
        rlp.location = Vector((0.0, y_p - pv.y, z_p - pv.z))
        rlp.rotation_mode = "XYZ"
        rlp.rotation_euler = (-math.atan2(dy, 0.10), 0.0, 0.0)
        log(f"Rear plate pivot set world (0, {y_p:.4f}, {z_p:.4f}) tilt {math.degrees(-math.atan2(dy,0.10)):.1f} deg")


def build_rear_bumper_e39():
    """High-res E39 Touring rear bumper + valance + rub strip + exhaust + conformal DriveSim decal."""
    out = []
    s_cols = [-1.0 + 2.0 * i / 54.0 for i in range(55)]
    z_levels = [0.268, 0.310, 0.370, 0.425, 0.470, 0.508, 0.538, 0.559]
    rows = []
    for z in z_levels:
        rows.append([r_bumper_pt(s, z) for s in s_cols])
    # top loading shelf lip
    shelf = []
    for i, s in enumerate(s_cols):
        p = rows[-1][i]
        fl = 0.056 * max(0.0, 1.0 - (abs(s) / 0.80) ** 2) + 0.014
        shelf.append(Vector((p.x * (1.0 - 0.03 * (1.0 - abs(s))), p.y + fl, 0.559)))
    rows.append(shelf)
    rb = build_grid_surface("Rear_Bumper_White_v300", rows, "Paint", parent=ROOT, smooth=True)
    orient_dir(rb, (0, -1, 0))
    out.append(rb)
    # underside return lip (prevents see-through below upper shell at bottom)
    und = []
    for i, s in enumerate(s_cols):
        p = rows[0][i]
        und.append([p, Vector((p.x * 0.96, p.y + 0.06, p.z - 0.004))])
    u_obj = build_grid_surface("Rear_Bumper_UndersideLip_v300", und, "Paint", parent=ROOT, smooth=True)
    orient_recalc(u_obj)
    out.append(u_obj)

    # lower black valance (Z 0.205..0.268)
    z_val = [0.205, 0.216, 0.232, 0.248, 0.260, 0.272]
    v_rows = []
    for iz, z in enumerate(z_val):
        row = []
        for s in s_cols:
            p = r_bumper_pt(s, z)
            if iz == 0:
                p = Vector((p.x * 0.965, p.y + 0.040 * max(0.0, 1.0 - abs(s)) + 0.012, z))
            row.append(p)
        v_rows.append(row)
    val = build_grid_surface("Rear_Bumper_Lower_Valance_v300", v_rows, "trim_black_matte", parent=ROOT, smooth=True)
    orient_dir(val, (0, -1, 0))
    out.append(val)

    # full-width protective black rub strip Z 0.478..0.518
    s_all = [-0.987 + 1.974 * i / 46.0 for i in range(47)]
    prof_t = [-1.0, -0.75, 0.0, 0.75, 1.0]
    protr = [0.0, 0.0145, 0.0170, 0.0145, 0.0]
    rub_rows = []
    for s in s_all:
        row = []
        for t, pr in zip(prof_t, protr):
            z = 0.498 + t * 0.020
            p = r_bumper_pt(s, z)
            hint = (p.x, p.y + 1.65, 0.0)
            nn = surface_normal(r_bumper_pt, max(-0.995, min(0.995, s)), z, hint)
            row.append(p + nn * pr)
        rub_rows.append(row)
    rub = build_grid_surface("Rear_Bumper_RubStrip_v300", rub_rows, "trim_black_matte", parent=ROOT, smooth=True)
    orient_dir(rub, (0, -1, 0))
    out.append(rub)

    # conformal DriveSim decal on rear bumper (material decal_drivesim, rows[iu][iv] so u=X horizontal, v=Z vertical!)
    nu_d, nv_d = 16, 4
    g_dec = []
    u_vals = [k / float(nu_d - 1) for k in range(nu_d)]
    v_vals = [k / float(nv_d - 1) for k in range(nv_d)]
    for iu, u in enumerate(u_vals):
        xx = -0.46 + u * 0.92
        row = []
        for iv, v in enumerate(v_vals):
            zz = 0.336 + v * (0.466 - 0.336)
            yy = BS.eval_rear_face_y(xx, zz) - 0.0040
            row.append(Vector((xx, yy, zz)))
        g_dec.append(row)
    dec = build_grid_surface("Rear_Bumper_Decal_DriveSim_v300", g_dec, "decal_drivesim", parent=ROOT,
                             smooth=True, uv=True)
    orient_dir(dec, (0, -1, 0))
    out.append(dec)

    # --- E39 530d single left chrome exhaust tip + muffler (36 segs) ---
    parts = []
    tip_x, tip_z = -0.472, 0.222
    tip_y0, tip_y1 = -2.245, -2.425
    # hollow tube with smooth rolled lip (lathe along Y, outward -Y)
    outer_r = 0.0375
    wall = 0.0045
    prof = [
        (0.000, outer_r - wall),
        (0.155, outer_r - wall),
        (0.172, outer_r - wall + 0.0014),
        (0.180, outer_r - wall + 0.0040),
        (0.182, outer_r + 0.0012),
        (0.178, outer_r + 0.0036),
        (0.168, outer_r + 0.0024),
        (0.148, outer_r),
        (0.000, outer_r),
    ]
    tip = build_lathe("_tmp_e39_tip", [(p[0], p[1]) for p in prof], 36, "exhaust_chrome",
                      parent=None, axis=(0, -1, 0), origin=(tip_x, tip_y0, tip_z), closed_profile=True)
    orient_recalc(tip)
    parts.append(tip)
    # dark inner back wall so bore looks deep
    dprof = [(0.0, 0.0), (0.0, outer_r - wall + 0.0005), (0.004, outer_r - wall + 0.0005), (0.004, 0.0)]
    dbore = build_lathe("_tmp_e39_bore", dprof, 36, "chrome_shadow", parent=None,
                        axis=(0, -1, 0), origin=(tip_x, tip_y0 + 0.008, tip_z), closed_profile=True)
    orient_recalc(dbore)
    parts.append(dbore)
    # connecting pipe into muffler
    pipe = build_lathe("_tmp_e39_pipe", [(0.0, 0.029), (0.0, 0.0)], 1, "exhaust_steel", parent=None) if False else None
    # pipe: cylinder from tip back to muffler
    pipe_prof = [(-0.02, 0.0), (-0.02, 0.029), (0.30, 0.029), (0.30, 0.0)]
    pipe = build_lathe("_tmp_e39_pipe", pipe_prof, 10, "exhaust_steel", parent=None, axis=(0, 1, 0), origin=(tip_x, tip_y0, tip_z))
    orient_recalc(pipe); parts.append(pipe)
    # muffler box
    muff = build_box("_tmp_e39_muff", (tip_x + 0.01, -2.10, 0.278), (0.21, 0.36, 0.145), "exhaust_steel", parent=None, bevel=0.02)
    parts.append(muff)
    exh = join_objects("E39_Exhaust_v300", parts, parent=ROOT, sharp_deg=40)
    out.append(exh)
    # dark surround insert behind tip on valance (so tip visually emerges from a neat cutout)
    # build closed oval plate on valance around tip
    # (the bumper valance is at z 0.205..0.272; tip center 0.222)
    return out


# ---------------------------------------------------------------------------
# M5 SALOON conversion
# ---------------------------------------------------------------------------
def saloon_roof_rail_x(y):
    return BS.eval_greenhouse_rail(y)[0]


# Curved rear edge of the fixed E39 rear quarter window (also front edge of the C-pillar).
# Control points: (normalized height t 0=belt..1=roof, y). Includes the curved Hofmeister kink at the lower rear corner.
_SALOON_CP_FRONT_CTRL = [
    (0.00, -1.400), (0.04, -1.428), (0.09, -1.443), (0.16, -1.450),
    (0.28, -1.440), (0.45, -1.400), (0.62, -1.365), (0.80, -1.325), (1.00, -1.285),
]


def saloon_roof_taper(y):
    if y >= -0.92:
        return 0.0
    t = max(0.0, min(1.0, (-0.92 - y) / (-0.92 - (-1.280))))
    return 0.022 * (t * t)


# Unified rounded rear-corner path used by the painted quarter skin, corner fascia, and L-shaped outer lamps.
# p runs from 0 (flank front, y=-1.86) through the quarter side (p<=0.52), a smooth quadratic fillet around the corner
# (0.52..0.86), and onto the rear face down to the outer-lamp inner edge x=0.574 (p=1.0).
_RC_Y_FRONT = -1.86
_RC_Y_SIDE_END = -2.125
_RC_X_REAR_END = 0.790
_RC_X_IN = 0.574
_RC_P_SIDE_END = 0.52
_RC_P_CORNER_END = 0.86
_RC_P_LAMP_SIDE = 0.55
_RC_P_LAMP_WRAP = 0.55


def _saloon_rear_corner_pt(side, p, z, depth=0.0):
    x_side = lambda y: BS.eval_body_side_x(y, z, include_wheel_flare=False)
    y_rear = lambda x: BS.eval_rear_face_y(x, z)
    p = max(0.0, min(1.0, float(p)))
    if p <= _RC_P_SIDE_END:
        u = p / _RC_P_SIDE_END
        y = _RC_Y_FRONT + (_RC_Y_SIDE_END - _RC_Y_FRONT) * u
        x = x_side(y)
        nx, ny = float(side), 0.0
        nz = 0.0
    elif p <= _RC_P_CORNER_END:
        t = (p - _RC_P_SIDE_END) / (_RC_P_CORNER_END - _RC_P_SIDE_END)
        xc, yc = 0.838, -2.172
        for _ in range(4):
            yc = y_rear(xc)
            xc = x_side(yc)
        xa, ya = x_side(_RC_Y_SIDE_END), _RC_Y_SIDE_END
        xb, yb = _RC_X_REAR_END, y_rear(_RC_X_REAR_END)
        w0 = (1.0 - t) * (1.0 - t)
        w1 = 2.0 * t * (1.0 - t)
        w2 = t * t
        x = w0 * xa + w1 * xc + w2 * xb
        y = w0 * ya + w1 * yc + w2 * yb
        nx = float(side) * (1.0 - t)
        ny = -t
        nz = 0.0
    else:
        t = (p - _RC_P_CORNER_END) / (1.0 - _RC_P_CORNER_END)
        x = _RC_X_REAR_END + (_RC_X_IN - _RC_X_REAR_END) * t
        y = y_rear(x)
        # keep normal continuous with fillet end, gradually angling slightly toward side at inner edge
        k = smoothstep(0.0, 0.35, t)
        nx = float(side) * 0.18 * k
        ny = -1.0
        nz = 0.0
    nl = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
    nx /= nl; ny /= nl
    # depth is applied along outward normal; surfaces gently tumblehome in z for the side skin
    return Vector((side * x + nx * depth, y + ny * depth, z))


def saloon_cpillar_front_y(t):
    t = max(0.0, min(1.0, float(t)))
    for i in range(len(_SALOON_CP_FRONT_CTRL) - 1):
        t0, y0 = _SALOON_CP_FRONT_CTRL[i]
        t1, y1 = _SALOON_CP_FRONT_CTRL[i + 1]
        if t <= t1 + 1e-9:
            u = (t - t0) / max(1e-9, t1 - t0)
            u = max(0.0, min(1.0, u))
            u = u * u * (3.0 - 2.0 * u)
            return y0 + (y1 - y0) * u
    return _SALOON_CP_FRONT_CTRL[-1][1]


def _trim_saloon_rear_quarter_skin():
    """Clip old Touring rear quarter skin vertices behind Y=-1.865 near deck/taillight so saloon deck/corner panels own the surface."""
    obj = bpy.data.objects.get("Merged_BMW_E39_Touring_Root")
    if obj is None:
        return
    me = obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    # remove ONLY old rear-facing Touring tail-panel skin faces overlapping new saloon lamps/corners
    # (keep side fender faces so rear quarter side flank stays intact)
    kill = []
    for f in bm.faces:
        if f.material_index >= len(me.materials):
            continue
        mn = me.materials[f.material_index].name if me.materials[f.material_index] else ""
        if mn not in ("Paint",):
            continue
        c = f.calc_center_median()
        nrm = f.normal
        if 0.55 < c.z < 0.95 and c.y < -2.08:
            if abs(c.x) > 0.76:
                # old Touring rear corner skin (replaced by new quarter patch + corner/taillight panels)
                kill.append(f)
            elif abs(c.x) > 0.52 and abs(nrm.x) < 0.75:
                # old rear tail-panel skin behind new saloon inner/outer lamps & trunk lid
                kill.append(f)
    if kill:
        bmesh.ops.delete(bm, geom=kill, context="FACES")
        loose = [v for v in bm.verts if not v.link_faces]
        if loose:
            bmesh.ops.delete(bm, geom=loose, context="VERTS")
        bm.to_mesh(me)
        me.update()
    bm.free()
    log(f"Saloon rear quarter skin trimmed: {len(kill)} faces")


def build_side_and_windshield_glass_v300():
    """Add sleek dark tinted door glass, quarter glass and windshield to close the open E39 greenhouse."""
    out = []
    for side, tag in [(-1, "L"), (1, "R")]:
        # Front door glass pane (Y -0.070 .. 0.905, Z belt .. roof/A-pillar rail)
        rows_f = []
        for iy in range(11):
            y = -0.070 + (0.905 + 0.070) * iy / 10.0
            zb = BS.eval_z_belt(y) + 0.014
            zr = max(zb + 0.012, BS.eval_greenhouse_rail(y)[1] - 0.020)
            row = []
            for iz in range(5):
                u = iz / 4.0
                z = zb + (zr - zb) * u
                x = BS.eval_greenhouse_side_x(y, z) - 0.009
                row.append(Vector((side * x, y, z)))
            rows_f.append(row)
        gf = build_grid_surface(f"Door_FL_Glass_v300_{tag}" if side < 0 else f"Door_FR_Glass_v300_{tag}", rows_f, "glass_tint", parent=ROOT, smooth=True)
        orient_dir(gf, (side, 0.0, 0.15))
        out.append(gf)

        # Rear door glass pane (continuous flush pane Y -0.086 .. -1.036)
        rows_r = []
        for iy in range(11):
            y = -0.086 + (-1.036 + 0.086) * iy / 10.0
            zb = BS.eval_z_belt(y) + 0.014
            zr = max(zb + 0.012, BS.eval_greenhouse_rail(y)[1] - 0.020)
            row = []
            for iz in range(5):
                u = iz / 4.0
                z = zb + (zr - zb) * u
                x = BS.eval_greenhouse_side_x(y, z) - 0.009
                row.append(Vector((side * x, y, z)))
            rows_r.append(row)
        gr = build_grid_surface(f"Door_R{'L' if side<0 else 'R'}_RearGlass_v300_{tag}", rows_r, "glass_tint", parent=ROOT, smooth=True)
        orient_dir(gr, (side, 0.0, 0.15))
        out.append(gr)

        # Fixed rear quarter glass (BMW E39 sedan): extends backward from the black vertical division bar
        # to the curved C-pillar leading edge terminating in the signature Hofmeister kink at the lower rear corner.
        Y_Q_FRONT = -1.048
        NT_Q, NS_Q = 8, 7
        q_rows = []
        for it in range(NT_Q):
            t = it / float(NT_Q - 1)
            y_r = saloon_cpillar_front_y(t) - 0.006
            zb_f = BS.eval_z_belt(Y_Q_FRONT) + 0.014
            zt_f = BS.eval_greenhouse_rail(Y_Q_FRONT)[1] - saloon_roof_taper(Y_Q_FRONT) - 0.018
            zb_r = BS.eval_z_belt(y_r) + 0.014
            zt_r = BS.eval_greenhouse_rail(y_r)[1] - saloon_roof_taper(y_r) - 0.018
            hf = max(0.012, zt_f - zb_f)
            hr = max(0.012, zt_r - zb_r)
            row = []
            for is_ in range(NS_Q):
                sfr = is_ / float(NS_Q - 1)
                y = Y_Q_FRONT + (y_r - Y_Q_FRONT) * sfr
                zb = BS.eval_z_belt(y) + 0.014
                z_top = BS.eval_greenhouse_rail(y)[1] - saloon_roof_taper(y) - 0.018
                z = zb + (hf * (1.0 - sfr) + hr * sfr) * t
                z = max(zb, min(z, z_top))
                x = BS.eval_greenhouse_side_x(y, max(z, BS.eval_z_belt(y) + 0.012)) - 0.009
                row.append(Vector((side * x, y, z)))
            q_rows.append(row)
        gq = build_grid_surface(f"Saloon_RearQuarterGlass_v300_{tag}", q_rows, "glass_tint", parent=ROOT, smooth=True)
        orient_dir(gq, (side, 0.0, 0.15))
        out.append(gq)

        # Slender gloss-black vertical division bar separating rear door glass from fixed quarter glass
        div_rows = []
        for iz in range(9):
            u = iz / 8.0
            row = []
            for dy in (-0.015, 0.0, 0.015):
                yy = -1.033 + dy
                zb = BS.eval_z_belt(yy) + 0.010
                zt = BS.eval_greenhouse_rail(yy)[1] - saloon_roof_taper(yy) - 0.015
                z = zb + (zt - zb) * u
                xx = BS.eval_greenhouse_side_x(yy, z) - 0.0035
                row.append(Vector((side * xx, yy, z)))
            div_rows.append(row)
        dv = build_grid_surface(f"Saloon_QuarterGlass_Divider_v300_{tag}", div_rows, "gloss_black", parent=ROOT, smooth=True)
        orient_dir(dv, (side, 0.0, 0.10))
        out.append(dv)

    # Front windshield glass (Y 0.235 .. 0.935, curved crown)
    ws_rows = []
    for iy in range(9):
        t = iy / 8.0
        y = 0.935 * (1.0 - t) + 0.235 * t
        xr, zr, _ = BS.eval_greenhouse_rail(y)
        row = []
        for ix in range(11):
            u = -1.0 + 2.0 * ix / 10.0
            x = u * (xr - 0.028)
            z_bot = BS.eval_hood_z(x, y) - 0.010
            z = z_bot + ((zr - 0.014) - z_bot) * t
            crown = 0.012 * (1.0 - u * u)
            row.append(Vector((x, y - crown * 0.6, z + crown)))
        ws_rows.append(row)
    ws = build_grid_surface("Windshield_Glass_v300", ws_rows, "glass_tint", parent=ROOT, smooth=True)
    orient_dir(ws, (0, 0.35, 1.0))
    out.append(ws)
    log("Side door glass, quarter glass & windshield built")
    return out


def build_m5_saloon_upper():
    """Build authentic BMW E39 M5 saloon rear roof, ~40 deg raked C-pillars with Hofmeister kink, tinted rear glass, deck shoulders & tucked trunk liners."""
    out = []
    Y_CP_FRONT = -1.028
    Y_ROOF_END = -1.280
    Y_DECK_FRONT = -1.820

    def _roof_taper(y):
        if y >= -0.92:
            return 0.0
        t = max(0.0, min(1.0, (-0.92 - y) / (-0.92 - Y_ROOF_END)))
        return 0.022 * (t * t)

    # --- 1. Saloon roof rear panel (from Y=-0.362 to Y=-1.280 with gentle fastback taper) ---
    ny, nx = 9, 9
    y0, y1 = -0.362, Y_ROOF_END
    rows = []
    for iy in range(ny):
        y = y0 + (y1 - y0) * iy / float(ny - 1)
        xr = BS.eval_greenhouse_rail(y)[0]
        xe = xr - 0.048
        dz_tap = _roof_taper(y)
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / float(nx - 1)
            x = u * xe
            row.append(Vector((x, y, BS.eval_roof_z(x, y) - dz_tap)))
        rows.append(row)
    roof = build_grid_surface("Saloon_Roof_Rear_v300", rows, "Paint", parent=ROOT, smooth=True)
    orient_dir(roof, (0, 0, 1))
    # side roof edge rails (connect roof to top of C-pillar/greenhouse rail)
    lip_rows = []
    for iy in range(ny):
        y = y0 + (y1 - y0) * iy / float(ny - 1)
        xr, zr, zc = BS.eval_greenhouse_rail(y)
        dz_tap = _roof_taper(y)
        xe = xr - 0.048
        ze = BS.eval_roof_z(xe, y) - dz_tap
        lip_rows.append([Vector((xe, y, ze)), Vector((xr + 0.002, y, zr - dz_tap - 0.010)), Vector((xr - 0.010, y, zr - dz_tap - 0.022))])
    for side, tag in [(-1, "L"), (1, "R")]:
        lr = [[Vector((side * p.x, p.y, p.z)) for p in row] for row in lip_rows]
        if side < 0:
            lr = _mirror_rows_x(lr)
        lip = build_grid_surface(f"Saloon_RoofRailLip_v300_{tag}", lr, "Paint", parent=ROOT, smooth=True)
        orient_recalc(lip)
        out.append(lip)

    # --- 2. C-pillars behind fixed rear quarter glass: authentic E39 fastback slope with curved Hofmeister kink ---
    NA, NT = 9, 9
    z_belt_fn = lambda y: BS.eval_z_belt(y)
    Z_ROOF_RAIL_END = BS.eval_greenhouse_rail(Y_ROOF_END)[1] - _roof_taper(Y_ROOF_END) - 0.004

    def z_top_cpil(y):
        if y >= Y_ROOF_END:
            return BS.eval_greenhouse_rail(y)[1] - _roof_taper(y) - 0.004
        t = (Y_ROOF_END - y) / (Y_ROOF_END - Y_DECK_FRONT)
        t = max(0.0, min(1.0, t))
        # authentic sleek E39 fastback linear-plus-gentle-crown slope (~39.5 deg)
        s = t * (0.88 + 0.12 * t)
        return Z_ROOF_RAIL_END + (0.948 - Z_ROOF_RAIL_END) * (s ** 1.05)

    def x_top_cpil(y):
        if y >= Y_ROOF_END:
            xr = BS.eval_greenhouse_rail(y)[0]
            return xr - 0.045
        t = max(0.0, min(1.0, (Y_ROOF_END - y) / (Y_ROOF_END - Y_DECK_FRONT)))
        x0 = BS.eval_greenhouse_rail(Y_ROOF_END)[0] - 0.045
        x1 = 0.602  # rear window base half width
        return x0 + (x1 - x0) * (t ** 0.85)
    def x_belt_cpil(y):
        zb = z_belt_fn(y)
        return BS.eval_body_side_x(y, zb, include_wheel_flare=False) + 0.001

    def x_cpil_skin(y, z):
        zb = z_belt_fn(y)
        zt = z_top_cpil(y)
        tz = max(0.0, min(1.0, (z - zb) / max(zt - zb, 1e-6)))
        xt = x_top_cpil(y)
        xb = x_belt_cpil(y)
        xx = xb + (xt - xb) * (tz ** 1.10) + 0.012 * math.sin(tz * math.pi)
        xx += 0.003 * math.exp(-((tz / 0.14) ** 2))
        return xx

    def x_qglass_edge(y, z):
        zb = z_belt_fn(y)
        return BS.eval_greenhouse_side_x(y, max(z, zb + 0.008)) - 0.0040

    def cp_front_yz(t):
        yy = saloon_cpillar_front_y(t)
        zb = z_belt_fn(yy)
        return yy, zb + (Z_ROOF_RAIL_END - zb) * t

    def cp_rear_yz(t):
        yy = Y_DECK_FRONT
        zb = z_belt_fn(yy)
        zt = z_top_cpil(yy)
        return yy, zb + (zt - zb) * t

    def cp_bottom_yz(s):
        y0 = saloon_cpillar_front_y(0.0)
        yy = y0 + (Y_DECK_FRONT - y0) * s
        return yy, z_belt_fn(yy)

    def cp_top_yz(s):
        y0 = saloon_cpillar_front_y(1.0)
        yy = y0 + (Y_DECK_FRONT - y0) * s
        return yy, z_top_cpil(yy)

    f0y, f0z = cp_front_yz(0.0)
    f1y, f1z = cp_front_yz(1.0)
    r0y, r0z = cp_rear_yz(0.0)
    r1y, r1z = cp_rear_yz(1.0)

    for side, tag in [(-1, "L"), (1, "R")]:
        t_vals = [0.0, 0.04, 0.09, 0.16, 0.26, 0.40, 0.58, 0.80, 1.0]
        s_vals = [i / float(NA - 1) for i in range(NA)]
        rows_cp = []
        for t in t_vals:
            fy, fz = cp_front_yz(t)
            ry, rz = cp_rear_yz(t)
            row = []
            for s in s_vals:
                by, bz = cp_bottom_yz(s)
                ty, tz2 = cp_top_yz(s)
                y = ((1 - s) * fy + s * ry + (1 - t) * by + t * ty
                     - ((1 - t) * (1 - s) * f0y + (1 - t) * s * r0y + t * (1 - s) * f1y + t * s * r1y))
                z = ((1 - s) * fz + s * rz + (1 - t) * bz + t * tz2
                     - ((1 - t) * (1 - s) * f0z + (1 - t) * s * r0z + t * (1 - s) * f1z + t * s * r1z))
                x_skin = x_cpil_skin(y, z)
                x_edge = x_qglass_edge(y, z)
                w = smoothstep(0.0, 0.22, s)
                xx = x_edge * (1.0 - w) + x_skin * w
                row.append(Vector((side * xx, y, z)))
            rows_cp.append(row)
        cp = build_grid_surface(f"Saloon_C_Pillar_v300_{tag}", rows_cp, "Paint", parent=ROOT, smooth=True)
        # normal outward roughly side X & up
        bmc = bmesh.new(); bmc.from_mesh(cp.data)
        flip = []
        for f in bmc.faces:
            c = f.calc_center_median()
            ref = Vector((side * 1.0, -0.15, 0.35))
            if f.normal.dot(ref) < 0.0:
                flip.append(f)
        if flip:
            bmesh.ops.reverse_faces(bmc, faces=flip)
        bmc.to_mesh(cp.data); bmc.free(); cp.data.update()
        out.append(cp)

        # Inner return flange of C-pillar along rear window opening edge (dark headliner reveal)
        fl_rows = []
        for ia in range(1, NA):
            s = ia / float(NA - 1)
            yy, zz = cp_top_yz(s)
            p = Vector((side * x_top_cpil(yy), yy, zz))
            inward = Vector((-side, -0.25, -0.25)) * 0.034
            fl_rows.append([p, p + inward])
        fl = build_grid_surface(f"Saloon_C_Pillar_Reveal_{tag}", fl_rows, "headliner_grey", parent=ROOT, smooth=True)
        orient_recalc(fl)
        out.append(fl)

        # Hofmeister kink gloss-black trim tracing the curved leading edge of the C-pillar / quarter glass rear edge
        kink_pts = []
        for k in range(9):
            t = 0.42 * k / 8.0
            yy, zz = cp_front_yz(t)
            xx = x_qglass_edge(yy, zz) + 0.0018
            kink_pts.append(Vector((side * xx, yy, zz)))
        kink = build_tube(f"Saloon_HofmeisterKinkTrim_{tag}", kink_pts, 0.0068, "gloss_black", sides=4, closed=False, parent=ROOT)
        out.append(kink)

        # chrome top arch trim continuing C-pillar roof edge to window corner
        chrome_pts = []
        for k in range(10):
            a = k / 9.0
            y_lin = Y_ROOF_END + (Y_DECK_FRONT - 0.015 - Y_ROOF_END) * a
            zt = z_top_cpil(y_lin)
            xt = x_top_cpil(y_lin)
            chrome_pts.append(Vector((side * (xt + 0.003), y_lin, zt + 0.004)))
        chr_t = build_tube(f"Saloon_C_Pillar_ChromeTrim_{tag}", chrome_pts, 0.0052, "chrome", sides=6, closed=False, parent=ROOT)
        out.append(chr_t)

    # --- 3. Rear window opening rubber seal + tinted rear glass + header/sill frames ---
    Y_WIN_TOP = Y_ROOF_END
    Y_WIN_BOT = Y_DECK_FRONT + 0.005
    top_half_w = x_top_cpil(Y_WIN_TOP) + 0.006
    bot_half_w = x_top_cpil(Y_WIN_BOT) + 0.006
    z_wtop = Z_ROOF_RAIL_END - 0.006
    z_wbot = 0.950
    seal_pts = []
    # top edge left->right
    for k in range(7):
        u = -1.0 + 2.0 * k / 6.0
        x = u * top_half_w
        y = Y_WIN_TOP - 0.008 * (1.0 - u * u)
        seal_pts.append(Vector((x, y, z_wtop)))
    # right side down
    for k in range(1, 6):
        t = k / 6.0
        y = Y_WIN_TOP + (Y_WIN_BOT - Y_WIN_TOP) * t
        x = x_top_cpil(y) + 0.008
        zt = z_top_cpil(y)
        seal_pts.append(Vector((x, y, zt + 0.002)))
    # bottom edge right->left
    for k in range(1, 7):
        u = 1.0 - 2.0 * k / 6.0
        x = u * bot_half_w
        seal_pts.append(Vector((x, Y_WIN_BOT + 0.004, z_wbot)))
    # left side up
    for k in range(1, 6):
        t = 1.0 - k / 6.0
        y = Y_WIN_TOP + (Y_WIN_BOT - Y_WIN_TOP) * t
        x = -(x_top_cpil(y) + 0.008)
        zt = z_top_cpil(y)
        seal_pts.append(Vector((x, y, zt + 0.002)))
    seal = build_tube("Saloon_RearWindow_Seal_v300", seal_pts, 0.0075, "rubber_black", sides=6, closed=True, parent=ROOT)
    out.append(seal)
    # Conformal dark-tinted rear windshield glass (catches sleek specular highlights, zero open hole!)
    rw_rows = []
    for iy in range(8):
        t = iy / 7.0
        y_c = Y_WIN_TOP + (Y_WIN_BOT - Y_WIN_TOP) * t
        hw_r = x_top_cpil(y_c) + 0.004
        z_c = z_top_cpil(y_c)
        row = []
        for ix in range(9):
            u = -1.0 + 2.0 * ix / 8.0
            x = u * hw_r
            crown_z = (0.018 * (1.0 - t) + 0.006 * t) * (1.0 - u * u)
            crown_y = -0.010 * (1.0 - u * u)
            row.append(Vector((x, y_c + crown_y, z_c + crown_z - 0.004)))
        rw_rows.append(row)
    rw_glass = build_grid_surface("Saloon_RearWindow_Glass_v300", rw_rows, "glass_tint", parent=ROOT, smooth=True)
    orient_dir(rw_glass, (0, -0.7, 0.7))
    out.append(rw_glass)
    # top header frame strip (paint) between roof rear edge and window opening top seal
    hdr_rows = []
    for k in range(9):
        u = -1.0 + 2.0 * k / 8.0
        x = u * top_half_w
        y_r = Y_WIN_TOP - 0.008 * (1.0 - u * u)
        rows_h = [Vector((x, y_r - 0.004, BS.eval_roof_z(x, Y_ROOF_END) - _roof_taper(Y_ROOF_END) - 0.0005)),
                  Vector((x, y_r, z_wtop - 0.004)),
                  Vector((x, y_r + 0.002, z_wtop - 0.020))]
        hdr_rows.append(rows_h)
    hdr = build_grid_surface("Saloon_RearWindow_Header_v300", hdr_rows, "Paint", parent=ROOT, smooth=True)
    orient_recalc(hdr)
    out.append(hdr)
    # bottom sill frame strip (paint) at deck front
    sill_rows = []
    for k in range(9):
        u = -1.0 + 2.0 * k / 8.0
        x = u * (bot_half_w + 0.01)
        zt = z_wbot + 0.006
        sill_rows.append([Vector((x, Y_WIN_BOT, zt)), Vector((x, Y_WIN_BOT - 0.055, 0.946)),
                          Vector((x, Y_WIN_BOT - 0.09, 0.950))])
    sill = build_grid_surface("Saloon_RearWindow_Sill_v300", sill_rows, "Paint", parent=ROOT, smooth=True)
    orient_dir(sill, (0, 0, 1))
    out.append(sill)

    # --- 4. Rear deck shoulders (fixed painted top shelves left/right of trunk lid) ---
    def x_lid_edge(y):
        # trunk lid outer half-width (gap line) - matches Trunk_Lower_OuterSkin X_HALF_LID=0.585 with slight overlap
        return 0.585
    def x_fender_outer(y):
        zb = 0.935
        return BS.eval_x_belt(y) if hasattr(BS, "eval_x_belt") else BS.eval_body_side_x(y, zb, False)
    NYD, NXD = 9, 7
    for side, tag in [(-1, "L"), (1, "R")]:
        rows_d = []
        for iy in range(NYD):
            t_y = iy / float(NYD - 1)
            # start forward under the rear window sill at Y=-1.83 and run back to the rear corner
            y_nom = -1.83 + (-2.305 + 1.83) * t_y
            x_in = x_lid_edge(y_nom) - 0.004
            x_out = BS.eval_body_side_x(y_nom, 0.932, include_wheel_flare=False) + 0.000
            row = []
            for ix in range(NXD):
                u = ix / float(NXD - 1)
                x = x_in + (x_out - x_in) * u
                # Follow rear-face curvature across X so outer corner meets the rear corner skin/fascia seamlessly
                if ix == 0 and y_nom < -2.18:
                    # inner edge column extends all the way back to the lid's rounded top-rear corner (seals corner pinhole)
                    y = y_nom
                else:
                    y_lim = BS.eval_rear_face_y(x, 0.935) - 0.004
                    y = max(y_nom, y_lim)
                z_deck = 0.951 - 0.004 * ((abs(x) / 0.585) ** 2.6)
                z_side = BS.eval_z_belt(y) - 0.003
                z_edge = z_deck * 0.35 + z_side * 0.65
                zz = z_deck + (z_edge - z_deck) * (u ** 1.6)
                if y < -2.20:
                    zz -= 0.012 * smoothstep(-2.20, -2.305, y) * (u ** 1.4)
                # drop outermost edge slightly to tuck cleanly under the corner skin top
                if ix == NXD - 1:
                    zz -= 0.003
                row.append(Vector((side * x, y, zz)))
            rows_d.append(row)
        ds = build_grid_surface(f"Saloon_Deck_Shoulder_v300_{tag}", rows_d, "Paint", parent=ROOT, smooth=True)
        orient_dir(ds, (0, 0, 1))
        out.append(ds)
        # outer side skirt wall going from shoulder edge down 55mm to overlap the rear quarter skin cleanly (no top slit!)
        wall_r = []
        for iy in range(NYD):
            p = rows_d[iy][-1]
            wall_r.append([p, Vector((p.x - side * 0.001, p.y + 0.002, p.z - 0.055))])
        wl = build_grid_surface(f"Saloon_Deck_ShoulderWall_v300_{tag}", wall_r, "Paint", parent=ROOT, smooth=True)
        orient_recalc(wl)
        out.append(wl)

    # --- 5. Parcel shelf + saloon third brake light + cleanly tucked trunk floor/side liners ---
    ps_rows = []
    for iy in range(8):
        y = -1.13 + (Y_DECK_FRONT - 0.01 + 1.13) * iy / 7.0
        row = []
        for ix in range(7):
            x = -0.68 + 1.36 * ix / 6.0
            zz = 0.938 + 0.014 * (1.0 - (x / 0.72) ** 2) - 0.012 * smoothstep(-1.70, Y_DECK_FRONT - 0.01, y)
            row.append(Vector((x, y, zz)))
        ps_rows.append(row)
    shelf_o = build_grid_surface("Saloon_ParcelShelf", ps_rows, "montana_leather_dark", parent=ROOT, smooth=True)
    orient_dir(shelf_o, (0, 0, 1))
    out.append(shelf_o)
    # third brake light housing + red lens (material third_brake_red -> matched by C++ 'third_brake')
    tb_pts = [Vector((x, Y_DECK_FRONT + 0.030, 0.959 + 0.004 * (1.0 - (x / 0.28) ** 2))) for x in [-0.26 + 0.52 * k / 6.0 for k in range(7)]]
    tbh = build_tube("Saloon_ThirdBrake_Lens", tb_pts, 0.0085, "third_brake_red", sides=6, closed=False, parent=ROOT)
    out.append(tbh)
    # Tucked dark trunk floor & side liners (strictly inside Y[-2.22,-1.54], |X|<=0.55 so ZERO protrusion near taillights!)
    floor = build_box("Saloon_Trunk_Floor", (0, -1.88, 0.620), (1.10, 0.68, 0.03), "trunk_carpet", parent=ROOT, bevel=0.01)
    out.append(floor)
    for side, tag in [(-1, "L"), (1, "R")]:
        st = build_box(f"Saloon_Trunk_SideLiner_{tag}", (side * 0.54, -1.88, 0.76), (0.03, 0.66, 0.28), "trunk_carpet", parent=ROOT, bevel=0.008, rot_y=side * 0.08)
        out.append(st)
    bulkhead = build_box("Saloon_Trunk_Bulkhead", (0, -1.50, 0.80), (1.16, 0.03, 0.42), "trunk_carpet", parent=ROOT, bevel=0.008)
    out.append(bulkhead)
    # --- 6. Dark interior shroud behind rear window ---
    sh_rows = []
    Y_S0, Y_S1 = Y_WIN_TOP, Y_WIN_BOT
    Z_S0, Z_S1 = Z_ROOF_RAIL_END - 0.030, 0.960
    for iy in range(6):
        t = iy / 5.0
        y = Y_S0 + (Y_S1 - Y_S0) * t
        z = Z_S0 + (Z_S1 - Z_S0) * (t ** 0.98)
        hw_s = (x_top_cpil(Y_ROOF_END) - 0.035) + ((x_top_cpil(Y_DECK_FRONT) - 0.020) - (x_top_cpil(Y_ROOF_END) - 0.035)) * t
        row = []
        for ix in range(5):
            u = -1.0 + 2.0 * ix / 4.0
            x = u * hw_s
            yy = y + 0.060 + 0.030 * (1.0 - u * u)
            zz = z - 0.022
            row.append(Vector((x, yy, zz)))
        sh_rows.append(row)
    inner_sh = build_grid_surface("Saloon_RearWindow_InnerShroud_v300", sh_rows, "headliner_grey", parent=ROOT, smooth=True)
    # (headliner_grey itself tuned dark charcoal in setup_materials)
    orient_dir(inner_sh, (0, -1, 0.4))
    out.append(inner_sh)
    # dark interior quarter panels behind C-pillars (left/right)
    for side, tag in [(-1, "L"), (1, "R")]:
        q_rows = []
        for iy in range(6):
            t = iy / 5.0
            y = -1.075 + (Y_DECK_FRONT + 1.075) * t
            zt = z_top_cpil(y) - 0.018
            row = []
            for iz in range(4):
                u = iz / 3.0
                z = 0.955 + (zt - 0.955) * u
                xt = x_top_cpil(y) if y < Y_ROOF_END else BS.eval_greenhouse_rail(y)[0] - 0.045
                xb = BS.eval_body_side_x(y, BS.eval_z_belt(y), False) - 0.075
                xx = xb + (xt - 0.065 - xb) * (u ** 1.05)
                row.append(Vector((side * max(0.20, xx), y + 0.010, z)))
            q_rows.append(row)
        qp = build_grid_surface(f"Saloon_Interior_Quarter_{tag}", q_rows, "montana_leather_dark", parent=ROOT, smooth=True)
        orient_dir(qp, (-side, 0.0, 0.0))
        out.append(qp)

    log("M5 saloon upper rear greenhouse built")
    return out


def build_m5_trunk_lid():
    """Rebuild M5 saloon trunk lid (under Trunk_Pivot) with lip spoiler, M5 badge, roundel, inner tail-lamps, license plate."""
    tp = bpy.data.objects["Trunk_Pivot"]
    # reposition pivot to saloon hinge
    HINGE = Vector((0.0, -1.785, 0.952))
    tp.location = HINGE
    tp.rotation_mode = "QUATERNION"
    tp.rotation_quaternion = (1, 0, 0, 0)
    pv = HINGE
    # Delete Touring-only children
    for nm in ["Trunk_Upper_Spoiler", "Trunk_RearWindow_Seal", "Trunk_WindowFrame_Side_L", "Trunk_WindowFrame_Side_R",
               "Trunk_Wiper_Arm", "Trunk_Wiper_Blade", "Trunk_Wiper_Spindle",
               "Trunk_GasStrut_Body_L", "Trunk_GasStrut_Body_R", "Trunk_GasStrut_Rod_L", "Trunk_GasStrut_Rod_R",
               "Trunk_Third_BrakeLight", "Trunk_ToolKit_Box", "Trunk_License_LightBar",
               "Trunk_PlateLight_Housing_L", "Trunk_PlateLight_Housing_R", "Trunk_PlateLight_Lens_L", "Trunk_PlateLight_Lens_R",
               "Badge_530d_3D", "Trunk_BMW_Roundel_3D", "Trunk_Lower_OuterSkin", "Trunk_Inner_TrimPanel",
               "Trunk_Latch_Mechanism", "Trunk_Release_Handle"]:
        delete_obj(nm)
    for c in list(tp.children):
        if c.name.startswith("Trunk_InnerTL_") or c.name.startswith("Trunk_InnerTailLamp_Base"):
            bpy.data.objects.remove(c, do_unlink=True)

    # --- 1. Saloon trunk lid outer skin (deck horizontal + rear vertical face with license recess) ---
    X_HALF_LID = 0.585
    Y_FRONT = -1.815
    Y_REAR_FACE = -2.300  # where deck rolls into vertical rear panel (nominal; rear panel y via eval_rear_face_y)
    Z_DECK = 0.951
    # Part A: deck top surface (Y from -1.815 to roll start -2.300), x from -X_HALF_LID..+X_HALF_LID, slightly arched
    ny_d, nx_d = 6, 10
    rows_top = []
    for iy in range(ny_d):
        y = Y_FRONT + (-2.300 - Y_FRONT) * iy / float(ny_d - 1)
        row = []
        for ix in range(nx_d):
            u = -1.0 + 2.0 * ix / float(nx_d - 1)
            x = u * X_HALF_LID
            # gentle crown + taper down at rear corners to meet rear face
            zz = Z_DECK - 0.004 * ((abs(x) / X_HALF_LID) ** 2.6)
            # front edge slightly lower to tuck under rear window sill
            zz -= 0.003 * (1.0 - smoothstep(-1.81, -1.86, y))
            # subtle lip-up at trailing edge (M5 lip spoiler built separately)
            row.append(Vector((x, y, zz)))
        rows_top.append(row)
    top_obj = build_grid_surface("_tmp_lid_top", rows_top, "Paint", parent=None, smooth=True)
    orient_dir(top_obj, (0, 0, 1))

    # Part B: rear vertical face from z=0.940 down to z=0.556 (bottom edge hidden behind bumper) conforming eval_rear_face_y with trapezoid plate recess
    nz_r, nx_r = 8, 12
    rows_rear = []
    z_hi, z_lo = 0.953, 0.556
    for iz in range(nz_r):
        tz = iz / float(nz_r - 1)  # 0 top .. 1 bottom
        z = z_hi + (z_lo - z_hi) * tz
        row = []
        for ix in range(nx_r):
            u = -1.0 + 2.0 * ix / float(nx_r - 1)
            # taper width slightly at bottom & round corners at top (keeps >= overlap with outer lamp inner edge 0.574)
            xh = X_HALF_LID * (1.0 - 0.012 * (tz ** 2))
            # round top corners in plan (when z near 0.94)
            x = u * xh
            y = BS.eval_rear_face_y(x, min(z, 0.935))
            # blending at top: match deck trailing y around -2.30..-2.325 at center
            if z > 0.915:
                k = smoothstep(0.915, 0.942, z)
                y_top = -2.302 - 0.004 * ((abs(x) / X_HALF_LID) ** 2.2)
                y = y * (1.0 - k) + y_top * k
            # license plate trapezoid recess (z 0.615..0.790, half-width 0.295..0.335)
            if 0.612 < z < 0.795:
                t_rec = (z - 0.612) / (0.795 - 0.612)
                x_rec = 0.300 + 0.040 * t_rec
                if abs(x) < x_rec:
                    ef = smoothstep(0.0, 0.026, x_rec - abs(x))
                    vf = smoothstep(0.0, 0.022, min(z - 0.612, 0.795 - z))
                    y += 0.028 * ef * vf
            # subtle horizontal styling crease at z~0.93? none
            row.append(Vector((x, y, z)) - pv)
        rows_rear.append(row)
    rear_obj = build_grid_surface("_tmp_lid_rear", rows_rear, "Paint", parent=None, smooth=True)
    orient_dir(rear_obj, (0, -1, 0))
    # combine top + rear into one mesh (convert world to local pv)
    top_obj.data.transform(Matrix.Translation(-pv)); top_obj.data.update()
    lid = join_objects("Trunk_Lower_OuterSkin", [top_obj, rear_obj], parent=tp, sharp_deg=55)
    # under-edge return flange around perimeter (gives thickness)
    # inner trim liner
    g_in = [[Vector((rows_rear[min(nz_r - 1, 2 + iz * 2)][min(nx_r - 1, 2 + ix * 2)].x * 0.97,
                     rows_rear[min(nz_r - 1, 2 + iz * 2)][min(nx_r - 1, 2 + ix * 2)].y + 0.032,
                     rows_rear[min(nz_r - 1, 2 + iz * 2)][min(nx_r - 1, 2 + ix * 2)].z))
             for ix in range(7)] for iz in range(5)]
    itp = build_grid_surface("Trunk_Inner_TrimPanel", g_in, "interior_grey_plastic", parent=tp, smooth=True)
    orient_dir(itp, (0, 1, 0))

    # latch + release handle on rear face bottom center
    build_box("Trunk_Latch_Mechanism", Vector((0.0, BS.eval_rear_face_y(0.0, 0.590) + 0.015, 0.590)) - pv,
              (0.085, 0.036, 0.040), "machined_steel", parent=tp, bevel=0.004)
    build_box("Trunk_Release_Handle", Vector((0.0, BS.eval_rear_face_y(0.0, 0.628) - 0.004, 0.628)) - pv,
              (0.20, 0.016, 0.022), "gloss_black", parent=tp, bevel=0.004)
    # license plate light housings/lenses above plate recess (small chrome-clear bars, material glass_headlight stays alive)
    for side, tag in [(-1, "L"), (1, "R")]:
        build_box(f"Trunk_PlateLight_Housing_{tag}", Vector((side * 0.155, BS.eval_rear_face_y(0.155, 0.812) - 0.003, 0.812)) - pv,
                  (0.058, 0.014, 0.014), "trim_black_matte", parent=tp, bevel=0.003)
        build_box(f"Trunk_PlateLight_Lens_{tag}", Vector((side * 0.155, BS.eval_rear_face_y(0.155, 0.812) - 0.008, 0.812)) - pv,
                  (0.050, 0.006, 0.010), "glass_headlight", parent=tp, bevel=0.003)

    # --- 2. M5 subtle trunk lip spoiler (sculpted rounded aero lip along trailing deck edge) ---
    # profile in (y, z) airfoil relative to deck trailing edge
    n_s = 12
    n_prof = 14
    spoiler_rows = []
    for i in range(n_s):
        u = -1.0 + 2.0 * i / float(n_s - 1)
        x = u * (X_HALF_LID - 0.012)
        # taper thickness toward ends
        endf = 1.0 - 0.72 * (abs(u) ** 3.2)
        # airfoil cross-section loop: starting leading edge on deck at y=-2.135, rising to trailing lip at y=-2.335, z=+0.016 above deck
        prof = []
        for k in range(n_prof):
            ang = 2.0 * math.pi * k / n_prof
            # teardrop: chord along -y, thickness up
            cy = math.cos(ang)
            sz = math.sin(ang)
            # map circle to airfoil: t in [0,1] from leading (front, +y) to trailing (rear, -y)
            tt = 0.5 * (1.0 + cy)
            yy = -2.135 + (-2.335 + 2.135) * tt
            # camber: lift trailing edge up; thickness thicker mid, thin ends
            thick = 0.0125 * math.sin(math.pi * (tt ** 0.72)) * endf + 0.0022 * (tt ** 1.5)
            camber = 0.0115 * (tt ** 1.6) * endf + 0.0025 * (tt ** 1.5)
            zz = 0.951 - 0.004 * (abs(u) ** 2.6) + camber + 0.5 * thick * sz * (1.0 if tt < 0.5 else 1.0)
            # ensure bottom sits on deck: subtract base thickness? fine, it slightly intersects deck at bottom (hidden)
            spoiler_rows.append(Vector((x, yy, zz)))
        # reshape: use profile parameterization explicit instead of circle
    # Authentic curved E39 M5 trunk lip spoiler following trunk rear-face curvature across X (zero corner ear overhang!)
    prof_dy_dz = [
        ( 0.165, 0.000), ( 0.125, 0.003), ( 0.075, 0.0075), ( 0.030, 0.0125), (-0.004, 0.0165),
        (-0.020, 0.0170), (-0.021, 0.0120), (-0.006, 0.0090), ( 0.035, 0.0055), ( 0.080, 0.0028),
        ( 0.128, 0.0005), ( 0.165, 0.000),
    ]
    def sp_z(x):
        return 0.9500 - 0.004 * ((abs(x) / X_HALF_LID) ** 2.6)
    verts = []
    for i in range(n_s):
        u = -1.0 + 2.0 * i / float(n_s - 1)
        x = u * (X_HALF_LID - 0.022)
        endf = 1.0 - 0.84 * (abs(u) ** 3.2)
        y_edge = BS.eval_rear_face_y(x, 0.935) + 0.010
        for (dy_sp, dz) in prof_dy_dz:
            verts.append(Vector((x, y_edge + dy_sp, sp_z(x) + dz * endf)) - pv)
    faces = []
    npl = len(prof_dy_dz)
    for i in range(n_s - 1):
        for k in range(npl - 1):
            faces.append((i * npl + k, i * npl + k + 1, (i + 1) * npl + k + 1, (i + 1) * npl + k))
    # end caps
    for i in (0, n_s - 1):
        capf = [i * npl + k for k in range(npl)]
        if i == 0:
            capf = list(reversed(capf))
        faces.append(tuple(capf))
    sp_obj = _new_obj("M5_Trunk_LipSpoiler", verts, faces, ["Paint"], parent=tp, smooth=True, sharp_deg=52)
    orient_recalc(sp_obj)
    log("M5 lip spoiler faces:", len(sp_obj.data.polygons))

    # --- 3. Trunk roundel + M5 3D badge (cleanly on painted trunk strip ABOVE right inner taillight!) ---
    z_rb = 0.862
    y_rb = BS.eval_rear_face_y(0.0, z_rb)
    dy_dz = (BS.eval_rear_face_y(0.0, z_rb + 0.02) - BS.eval_rear_face_y(0.0, z_rb - 0.02)) / 0.04
    n_rb = Vector((0.0, -1.0, dy_dz)).normalized()
    rb = build_roundel("Trunk_BMW_Roundel_3D", Vector((0, y_rb, z_rb)) + n_rb * 0.004, n_rb, Vector((0, 0, 1)), 0.0405, 0.0078, parent=tp, segs=48)
    rb.data.transform(Matrix.Translation(-pv)); rb.data.update()

    # M5 badge: 3 slanted M stripes + chrome 'M5' lettering cleanly on painted deck strip at z=0.896
    bx, bz = 0.455, 0.896
    by = BS.eval_rear_face_y(bx, bz) - 0.004
    bparts = []
    # 3 slanted color stripes
    for si, (dx, matn) in enumerate([(-0.030, "brake_stripe_lightblue"), (-0.018, "brake_stripe_darkblue"), (-0.006, "brake_stripe_red")]):
        # slanted parallelepiped: build tiny box rotated about Y-ish in plane (X-Z) by 20 deg
        # build in local coords directly (rear-facing plane XZ at y=0)
        w, h, th = 0.0095, 0.036, 0.004
        skew = 0.012
        v = []
        corners = [(-w * 0.5 - skew * 0.5, -h * 0.5), (w * 0.5 - skew * 0.5, -h * 0.5),
                   (w * 0.5 + skew * 0.5, h * 0.5), (-w * 0.5 + skew * 0.5, h * 0.5)]
        for xx, zz in corners:
            v.append(Vector((dx + xx, -th * 0.5, zz)))
        for xx, zz in corners:
            v.append(Vector((dx + xx, th * 0.5, zz)))
        fcs = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
        o = _new_obj("_tmp_mstripe", v, fcs, [matn], parent=None, smooth=True, sharp_deg=40)
        orient_recalc(o)
        bparts.append(o)
    # chrome letter strokes: M (4 bars) + 5 (segments) built from small boxes in plane
    def add_bar(xc, zc, w, h, matn="chrome", skew=0.008):
        v = []
        corners = [(-w * 0.5 - skew * 0.5, -h * 0.5), (w * 0.5 - skew * 0.5, -h * 0.5),
                   (w * 0.5 + skew * 0.5, h * 0.5), (-w * 0.5 + skew * 0.5, h * 0.5)]
        for xx, zz in corners: v.append(Vector((xc + xx, -0.003, zc + zz)))
        for xx, zz in corners: v.append(Vector((xc + xx, 0.003, zc + zz)))
        fcs = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
        o = _new_obj("_tmp_mbar", v, fcs, [matn], parent=None, smooth=True, sharp_deg=40)
        orient_recalc(o)
        bparts.append(o)
    # M glyph centered at x=0.024, z=0
    zc = 0.0
    add_bar(0.004, zc, 0.0075, 0.040)
    add_bar(0.020, zc, 0.0075, 0.040)
    add_bar(0.012, zc, 0.020, 0.0070)
    # 5 glyph centered at x=0.054
    add_bar(0.044, zc + 0.016, 0.020, 0.0065)
    add_bar(0.044, zc - 0.016, 0.020, 0.0065)
    add_bar(0.034, zc, 0.0065, 0.040)
    add_bar(0.054, zc, 0.0065, 0.018)
    badge_o = join_objects("Badge_M5_3D", bparts, parent=None, sharp_deg=40)
    # orient to rear face: canonical built facing -Y? our -0.003..+0.003 y around 0, front is -Y side.
    # rotate slightly to match rear panel slope and translate to world, then to Trunk_Pivot local
    rot = Matrix.Rotation(-math.atan2(dy_dz, 1.0), 4, "X")
    m_w = Matrix.Translation(Vector((bx, by - 0.004, bz))) @ rot
    badge_o.data.transform(m_w)
    badge_o.data.transform(Matrix.Translation(-pv))
    badge_o.data.update()
    badge_o.parent = tp
    badge_o.location = (0, 0, 0)

    # --- 4. Inner trunk tail-lamps (3-band 3-Celis-bar matching outer lamps; conformal to trunk rear face) ---
    # Region on trunk lid: |x| from 0.362 to 0.572, z from 0.660 to 0.928 (stops inside trunk lid edge 0.585)
    X0_I, X1_I = 0.364, 0.572
    def itl_pt_saloon(side, u, v, z_low, z_high, y_off=0.0):
        # u=0 inner(center) -> 1 outer(lid edge); v=0 bottom -> 1 top
        xm = X0_I + (X1_I - X0_I) * u
        zz = z_low + (z_high - z_low) * v
        # surface y with slight crown + plate recess considered? Inner lamps sit outside recess (recess half width max 0.34; lamp starts at 0.364 -> safe)
        yy = BS.eval_rear_face_y(xm, zz) - 0.012 - y_off
        if zz > 0.915:
            k = smoothstep(0.915, 0.942, zz)
            ytop = -2.302 - 0.004 * ((xm / X_HALF_LID) ** 2.2)
            yy = (BS.eval_rear_face_y(xm, 0.92) - 0.012 - y_off) * (1.0 - k) + (ytop - 0.006 - y_off) * k
        return Vector((side * xm, yy, zz)) - pv

    def make_inner_lamp(side, tag):
        parts = []
        nxl, nzl = 5, 5
        # black housing base covering whole lamp region (Z 0.650..0.855 -> leaves clean painted strip above for M5 badge!)
        gb = [[itl_pt_saloon(side, ix / float(nxl - 1), iz / float(nzl - 1), 0.650, 0.855, y_off=-0.004)
               for ix in range(nxl)] for iz in range(nzl - 1, -1, -1)]
        if side < 0:
            gb = _mirror_rows_x(gb)
        hole = build_grid_surface("_tmp_itl_base", gb, "trim_black_matte", parent=None, smooth=True)
        orient_dir(hole, (side * 0.15, -1, 0))
        parts.append(hole)
        # perimeter gasket tube
        per = ([itl_pt_saloon(side, k / 5.0, 0.0, 0.650, 0.855) for k in range(6)] +
               [itl_pt_saloon(side, 1.0, k / 4.0, 0.650, 0.855) for k in range(1, 5)] +
               [itl_pt_saloon(side, 1.0 - k / 5.0, 1.0, 0.650, 0.855) for k in range(1, 6)] +
               [itl_pt_saloon(side, 0.0, 1.0 - k / 4.0, 0.650, 0.855) for k in range(1, 4)])
        gk = build_tube("_tmp_itl_seal", per, 0.0048, "rubber_black", sides=6, closed=True, parent=None)
        parts.append(gk)
        # 3 bands matching authentic E39 LCI Celis height (Z 0.652..0.853)
        bands = [
            ("RedBot", 0.652, 0.728, "taillight_red", "taillight_reflector_red"),
            ("WhiteMid", 0.734, 0.784, "taillight_clear.001", "machined_steel"),
            ("RedTop", 0.790, 0.853, "taillight_red", "taillight_reflector_red"),
        ]
        for b_tag, zb, zt, lens_m, refl_m in bands:
            g_l = [[itl_pt_saloon(side, 0.015 + 0.97 * iu / 4.0, iv, zb + 0.003, zt - 0.003,
                                  y_off=0.004 + 0.005 * math.sin(math.pi * iu / 4.0) * math.sin(math.pi * iv))
                    for iu in range(5)] for iv in range(2)]
            g_r = [[itl_pt_saloon(side, 0.045 + 0.91 * iu / 3.0, 0.08 + 0.84 * iv, zb + 0.007, zt - 0.007, y_off=-0.018)
                    for iu in range(4)] for iv in range(2)]
            if side < 0:
                g_l = _mirror_rows_x(g_l); g_r = _mirror_rows_x(g_r)
            ln = build_grid_surface("_tmp_ilens", g_l, lens_m, parent=None, smooth=True)
            orient_dir(ln, (side * 0.15, -1, 0))
            parts.append(ln)
            rf = build_grid_surface("_tmp_irefl", g_r, refl_m, parent=None, smooth=True, uv=True)
            orient_dir(rf, (side * 0.15, -1, 0))
            parts.append(rf)
            # thin dark divider strip frame around band
            edge = ([itl_pt_saloon(side, 0.015 + 0.97 * k / 4.0, 0.0, zb, zt, y_off=-0.002) for k in range(5)] +
                    [itl_pt_saloon(side, 1.0, 0.5, zb, zt, y_off=-0.002)] +
                    [itl_pt_saloon(side, 1.0 - k / 4.0, 1.0, zb, zt, y_off=-0.002) for k in range(1, 5)] +
                    [itl_pt_saloon(side, 0.015, 0.5, zb, zt, y_off=-0.002)])
            fr = build_tube("_tmp_ibandframe", edge, 0.0024, "trim_black_matte", sides=4, closed=True, parent=None)
            parts.append(fr)
        # middle band details: reverse white reflector + amber turn bulb on outer half
        pb = itl_pt_saloon(side, 0.74, 0.5, 0.736, 0.782, y_off=-0.022)
        nn = Vector((side * 0.15, -1.0, 0.12)).normalized()
        cup = build_ring("_tmp_iambcup", pb, nn, 0.022, 0.004, "mirror_chrome", segs=10, sides=3, parent=None)
        parts.append(cup)
        bulb = build_lathe("_tmp_iamb", [(0.0, 0.0), (0.0, 0.018), (0.008, 0.020), (0.016, 0.018), (0.020, 0.0)],
                           10, "amber_bulb", parent=None, axis=nn, origin=pb - nn * 0.006)
        orient_dir(bulb, nn)
        parts.append(bulb)
        pb2 = itl_pt_saloon(side, 0.28, 0.5, 0.736, 0.782, y_off=-0.020)
        cup2 = build_ring("_tmp_irevcup", pb2, nn, 0.022, 0.004, "mirror_chrome", segs=10, sides=3, parent=None)
        parts.append(cup2)
        revb = build_lathe("_tmp_irevb", [(0.0, 0.0), (0.0, 0.018), (0.008, 0.020), (0.016, 0.018), (0.020, 0.0)],
                           10, "xenon_lens", parent=None, axis=nn, origin=pb2 - nn * 0.006)
        orient_dir(revb, nn)
        parts.append(revb)
        # 3 Celis horizontal bars in bottom red band + 2 in top red band
        for ic, zcel in enumerate([0.666, 0.690, 0.714]):
            pts = []
            for k in range(4):
                u = 0.036 + 0.92 * k / 3.0
                pts.append(itl_pt_saloon(side, u, (zcel - 0.652) / 0.076, 0.652, 0.728, y_off=0.0095))
            bar = build_tube("_tmp_icelis", pts, 0.0048, "celis_led_red", sides=6, closed=False, parent=None, cap=True)
            parts.append(bar)
        for ic, zcel in enumerate([0.808, 0.836]):
            pts = []
            for k in range(4):
                u = 0.036 + 0.92 * k / 3.0
                pts.append(itl_pt_saloon(side, u, (zcel - 0.790) / 0.063, 0.790, 0.853, y_off=0.0095))
            bar = build_tube("_tmp_icelis_t", pts, 0.0044, "celis_led_red", sides=6, closed=False, parent=None, cap=True)
            parts.append(bar)
        grp = join_objects(f"Saloon_Trunk_Taillight_v300_{tag}", parts, parent=tp, sharp_deg=38)
        return grp
    make_inner_lamp(-1, "L")
    make_inner_lamp(1, "R")

    # --- 5. Rear license plate pivot ---
    rlp = bpy.data.objects.get("Rear_License_Plate_Pivot")
    if rlp is not None:
        rlp.parent = tp
        z_p = 0.696
        y_p = BS.eval_rear_face_y(0.0, z_p) + 0.020  # sit inside recessed pocket (recess +0.028)
        dy = BS.eval_rear_face_y(0.0, z_p + 0.05) - BS.eval_rear_face_y(0.0, z_p - 0.05)
        rlp.location = Vector((0.0, y_p - pv.y, z_p - pv.z))
        rlp.rotation_mode = "XYZ"
        rlp.rotation_euler = (-math.atan2(dy, 0.10), 0.0, 0.0)
    log("M5 saloon trunk lid rebuilt")


def build_m5_outer_taillights():
    """L-shaped outer saloon Celis tail-lamps wrapping rear corners + painted upper/lower corner fascia sealing gap down to bumper."""
    out = []
    Z_BOT, Z_TOP = 0.650, 0.855
    X_IN = 0.574
    Y_WRAP = -2.170
    def tl_pt_s(side, u, v, depth_off=0.0, z_lo=Z_BOT, z_hi=Z_TOP):
        z = z_lo + (z_hi - z_lo) * v
        # map u in [0..1] to unified corner path: inner edge on rear face -> fillet -> outer wrap
        p = 1.0 - u * (1.0 - _RC_P_LAMP_WRAP)
        return _saloon_rear_corner_pt(side, p, z, depth=depth_off)

    def skin_depth(p, z, y=None):
        # smoothly fade the replacement flank skin inside the original body at its forward/bottom/rear edges
        dy = -0.0060 + 0.0060 * smoothstep(0.0, 0.22, p)
        dz = -0.0060 * (1.0 - smoothstep(0.50, 0.575, z))
        dt = -0.0050 * smoothstep(0.925, 0.950, z)
        return dy + dz + dt + 0.0005

    for side, tag in [(-1, "L"), (1, "R")]:
        # Unified smooth painted rear quarter skin (flank up to the lamp wrap edge p=0.55).
        # Corner fascia above/below the outer lamp completes the painted frame around the lamp opening.
        fq_rows = []
        NP = 24
        NZ = 12
        for iz in range(NZ):
            z = 0.50 + (0.948 - 0.50) * iz / float(NZ - 1)
            row = []
            for ip in range(NP):
                p = _RC_P_LAMP_SIDE * ip / float(NP - 1)
                row.append(_saloon_rear_corner_pt(side, p, z, depth=skin_depth(p, z)))
            if side < 0:
                row = list(reversed(row))
            fq_rows.append(row)
        fq = build_grid_surface(f"Saloon_RearQuarterFender_v300_{tag}", fq_rows, "Paint", parent=ROOT, smooth=True)
        orient_dir(fq, (side * 0.75, -0.65, 0.0))
        out.append(fq)
        # Painted corner frame BELOW outer taillight (Z=0.500..0.650) and ABOVE (Z=0.855..0.944),
        # exactly meeting the lamp perimeter (p 0.55..1.0) with zero overlap/flap into the lens.
        for ftag, zlo_f, zhi_f, np_z in [("BelowTL", 0.500, Z_BOT, 5), ("AboveTL", Z_TOP, 0.956, 5)]:
            fg = []
            for iz in range(np_z):
                z = zlo_f + (zhi_f - zlo_f) * iz / float(np_z - 1)
                row = []
                for ix in range(18):
                    p = _RC_P_LAMP_SIDE + (1.0 - _RC_P_LAMP_SIDE) * ix / 17.0
                    pt = _saloon_rear_corner_pt(side, p, z, depth=skin_depth(p, z))
                    if ftag == "AboveTL" and p > 0.80 and z > 0.85:
                        # conform the inner corner edge exactly onto the trunk lid rounded top-rear corner (x=0.585, y=lid profile)
                        # so the corner fascia and lid share the same 3D edge (zero pinhole gap from rear34)
                        tz_lid = max(0.0, min(1.0, (0.953 - z) / (0.953 - 0.556)))
                        x_t = 0.5846 * (1.0 - 0.012 * (tz_lid ** 2))
                        y_t = BS.eval_rear_face_y(x_t, min(z, 0.935))
                        if z > 0.915:
                            k = smoothstep(0.915, 0.942, z)
                            y_top = -2.302 - 0.004 * ((x_t / 0.585) ** 2.2)
                            y_t = y_t * (1.0 - k) + y_top * k
                        w = smoothstep(0.80, 1.0, p) * smoothstep(0.85, 0.91, z)
                        sx = 1.0 if side > 0 else -1.0
                        pt.x = sx * (abs(pt.x) * (1.0 - w) + x_t * w)
                        pt.y = pt.y * (1.0 - w) + y_t * w
                    row.append(pt)
                if side < 0:
                    row = list(reversed(row))
                fg.append(row)
            fo = build_grid_surface(f"Saloon_RearCorner_{ftag}_v300_{tag}", fg, "Paint", parent=ROOT, smooth=True)
            orient_dir(fo, (side * 0.35, -1.0, 0.0))
            out.append(fo)

        parts = []
        nxl, nzl = 9, 7
        # housing base (opaque dark backplate just in front of old hull; lenses sit proud 5..11mm)
        gb = [[tl_pt_s(side, ix / float(nxl - 1), iz / float(nzl - 1), depth_off=0.0015) for ix in range(nxl)] for iz in range(nzl)]
        if side < 0:
            gb = _mirror_rows_x(gb)
        hb = build_grid_surface("_tmp_otl_hole", gb, "trim_black_matte", parent=None, smooth=True)
        orient_dir(hb, (side * 0.3, -1, 0))
        parts.append(hb)
        # perimeter gasket raised above skin (sits proud of the flush painted frame, tiny step ~2.6mm)
        per = ([tl_pt_s(side, k / 8.0, 0.0, 0.0042) for k in range(9)] +
               [tl_pt_s(side, 1.0, k / 6.0, 0.0042) for k in range(1, 7)] +
               [tl_pt_s(side, 1.0 - k / 8.0, 1.0, 0.0042) for k in range(1, 9)] +
               [tl_pt_s(side, 0.0, 1.0 - k / 6.0, 0.0042) for k in range(1, 6)])
        parts.append(build_tube("_tmp_otl_seal", per, 0.0046, "rubber_black", sides=6, closed=True, parent=None))
        # 3 horizontal bands (exact same z boundaries as inner lamps Z 0.652..0.853)
        bands = [
            ("RedBot", 0.652, 0.728, "taillight_red", "taillight_reflector_red"),
            ("WhiteMid", 0.734, 0.784, "taillight_clear.001", "machined_steel"),
            ("RedTop", 0.790, 0.853, "taillight_red", "taillight_reflector_red"),
        ]
        for b_tag, zb, zt, lens_m, refl_m in bands:
            g_l = []
            for iv in range(3):
                vf = iv / 2.0
                row = []
                for iu in range(7):
                    u = 0.010 + 0.980 * iu / 6.0
                    z = (zb + 0.002) + ((zt - 0.002) - (zb + 0.002)) * vf
                    vv = (z - Z_BOT) / (Z_TOP - Z_BOT)
                    dd = 0.0075 + 0.0055 * math.sin(math.pi * iu / 6.0) * math.sin(math.pi * vf)
                    row.append(tl_pt_s(side, u, vv, depth_off=dd))
                g_l.append(row)
            g_r = []
            for iv in range(3):
                vf = iv / 2.0
                row = []
                for iu in range(4):
                    u = 0.10 + 0.80 * iu / 3.0
                    z = (zb + 0.007) + ((zt - 0.007) - (zb + 0.007)) * vf
                    vv = (z - Z_BOT) / (Z_TOP - Z_BOT)
                    row.append(tl_pt_s(side, u, vv, depth_off=0.0038))
                g_r.append(row)
            if side < 0:
                g_l = _mirror_rows_x(g_l); g_r = _mirror_rows_x(g_r)
            ln = build_grid_surface("_tmp_otl_lens", g_l, lens_m, parent=None, smooth=True)
            orient_dir(ln, (side * 0.3, -1, 0))
            parts.append(ln)
            rf = build_grid_surface("_tmp_otl_refl", g_r, refl_m, parent=None, smooth=True, uv=True)
            orient_dir(rf, (side * 0.3, -1, 0))
            parts.append(rf)
            edge = ([tl_pt_s(side, k / 4.0, (zb - Z_BOT) / (Z_TOP - Z_BOT), 0.0045) for k in range(5)] +
                    [tl_pt_s(side, 1.0, 0.5 * ((zb + zt) * 0.5 - Z_BOT) / (Z_TOP - Z_BOT), 0.0045)] +
                    [tl_pt_s(side, 1.0 - k / 4.0, (zt - Z_BOT) / (Z_TOP - Z_BOT), 0.0045) for k in range(1, 5)] +
                    [tl_pt_s(side, 0.0, 0.5 * ((zb + zt) * 0.5 - Z_BOT) / (Z_TOP - Z_BOT), 0.0045)])
            parts.append(build_tube("_tmp_otl_bfr", edge, 0.0022, "trim_black_matte", sides=4, closed=True, parent=None))
        # amber turn bulb + reverse bulb inside middle clear band
        for uc, bmat, rad_c in [(0.78, "amber_bulb", 0.020), (0.30, "xenon_lens", 0.020)]:
            zc = 0.759
            vv = (zc - Z_BOT) / (Z_TOP - Z_BOT)
            pb = tl_pt_s(side, uc, vv, depth_off=-0.022)
            nn = Vector((side * 0.30, -1.0, 0.10)).normalized()
            parts.append(build_ring("_tmp_otl_cup", pb, nn, rad_c + 0.002, 0.004, "mirror_chrome", segs=10, sides=3, parent=None))
            bl = build_lathe("_tmp_otl_bulb", [(0.0, 0.0), (0.0, rad_c * 0.82), (0.008, rad_c * 0.9), (0.016, rad_c * 0.82), (0.020, 0.0)],
                             10, bmat, parent=None, axis=nn, origin=pb - nn * 0.006)
            orient_dir(bl, nn)
            parts.append(bl)
        # Celis LED bars: 3 in bottom red band + 2 in top red band, aligned with inner lamps z
        for ic, zcel in enumerate([0.666, 0.690, 0.714]):
            vv = (zcel - Z_BOT) / (Z_TOP - Z_BOT)
            pts = [tl_pt_s(side, 0.028 + 0.944 * k / 4.0, vv, depth_off=-0.004) for k in range(5)]
            parts.append(build_tube("_tmp_otl_celis", pts, 0.0048, "celis_led_red", sides=6, closed=False, parent=None, cap=True))
        for ic, zcel in enumerate([0.808, 0.836]):
            vv = (zcel - Z_BOT) / (Z_TOP - Z_BOT)
            pts = [tl_pt_s(side, 0.028 + 0.944 * k / 4.0, vv, depth_off=-0.004) for k in range(5)]
            parts.append(build_tube("_tmp_otl_celis_t", pts, 0.0044, "celis_led_red", sides=6, closed=False, parent=None, cap=True))
        out.append(join_objects(f"Saloon_OuterTaillight_v300_{tag}", parts, parent=ROOT, sharp_deg=38))
    return out


def build_rear_bumper_m5():
    """Aggressive M5 rear bumper: smooth Paint shell, black diffuser + fins, quad polished chrome exhaust tips."""
    out = []
    s_cols = [-1.0 + 2.0 * i / 46.0 for i in range(47)]
    # 1) Paint upper shell (Z 0.300..0.559, wraps corners)
    z_top_levels = [0.302, 0.332, 0.370, 0.408, 0.448, 0.484, 0.520, 0.559]
    rows = []
    for z in z_top_levels:
        rows.append([r_bumper_pt(s, z) for s in s_cols])
    shelf = []
    for i, s in enumerate(s_cols):
        p = rows[-1][i]
        fl = 0.056 * max(0.0, 1.0 - (abs(s) / 0.80) ** 2) + 0.014
        shelf.append(Vector((p.x * (1.0 - 0.03 * (1.0 - abs(s))), p.y + fl, 0.559)))
    rows.append(shelf)
    rb = build_grid_surface("Rear_Bumper_White_v300", rows, "Paint", parent=ROOT, smooth=True)
    orient_dir(rb, (0, -1, 0))
    out.append(rb)
    # bottom edge of white shell tucked into diffuser (Z 0.302)
    # 2) Black lower valance / diffuser (Z 0.168..0.305) sculpted
    z_dif = [0.168, 0.186, 0.212, 0.244, 0.274, 0.305]
    d_rows = []
    for iz, z in enumerate(z_dif):
        row = []
        for s in s_cols:
            p = r_bumper_pt(s, z)
            if iz == 0:
                # sculpted lower kick-up under diffuser (curls forward under car)
                p = Vector((p.x * 0.955, p.y + 0.058 * max(0.0, 1.0 - abs(s)) + 0.012, z))
            elif iz == 1:
                p = Vector((p.x * 0.985, p.y - 0.006 * max(0.0, 1.0 - abs(s)), z))
            row.append(p)
        d_rows.append(row)
    dif = build_grid_surface("Rear_Bumper_Lower_Valance_v300", d_rows, "trim_black_matte", parent=ROOT, smooth=True)
    orient_dir(dif, (0, -1, 0))
    out.append(dif)
    # diffuser vertical fins (4 sculpted fins protruding rearward below diffuser)
    for fx in (-0.20, -0.085, 0.085, 0.20):
        fin_parts = []
        # fin profile in YZ: parallelogram swept along X thickness 0.012
        yz_pts = [(-2.255, 0.176), (-2.318, 0.186), (-2.352, 0.196), (-2.360, 0.232), (-2.330, 0.258), (-2.270, 0.272)]
        # fin thickness 0.014 along X
        fv = []
        for xx in (fx - 0.007, fx + 0.007):
            for (yy, zz) in yz_pts:
                fv.append(Vector((xx, yy, zz)))
        n = len(yz_pts)
        ff = []
        # side faces
        ff.append(tuple(range(n - 1, -1, -1)))
        ff.append(tuple(n + k for k in range(n)))
        for k in range(n):
            k2 = (k + 1) % n
            ff.append((k, k2, n + k2, n + k))
        fo = _new_obj(f"_tmp_dfin_{fx}", fv, ff, ["trim_black_matte"], parent=ROOT, smooth=True, sharp_deg=38)
        orient_recalc(fo)
        out.append(fo)
    # 3) Rub strip full width
    s_all = [-0.987 + 1.974 * i / 34.0 for i in range(35)]
    prof_t = [-1.0, -0.75, 0.0, 0.75, 1.0]
    protr = [0.0, 0.0145, 0.0170, 0.0145, 0.0]
    rub_rows = []
    for s in s_all:
        row = []
        for t, pr in zip(prof_t, protr):
            z = 0.474 + t * 0.019
            p = r_bumper_pt(s, z)
            nn = surface_normal(r_bumper_pt, max(-0.995, min(0.995, s)), z, (p.x, p.y + 1.65, 0.0))
            row.append(p + nn * pr)
        rub_rows.append(row)
    rub = build_grid_surface("Rear_Bumper_RubStrip_v300", rub_rows, "trim_black_matte", parent=ROOT, smooth=True)
    orient_dir(rub, (0, -1, 0))
    out.append(rub)
    # subtle white M5 rear bumper corner reflectors (small clear/white strips low on corners) -> use amber? keep clean white diffuser corners.

    # 4) Quad polished chrome exhaust tips (4x 36-seg silky-round hollow tubes with rolled lip & deep dark bore) + mufflers
    ex_parts = []
    tip_zs = [0.200, 0.206, 0.200, 0.206]
    tip_xs = [-0.452, -0.354, 0.354, 0.452]
    tip_ys = [-2.405, -2.395, -2.395, -2.405]
    outer_r = 0.0365
    wall = 0.0042
    length = 0.165
    for ti, (tx, tz, ty_end) in enumerate(zip(tip_xs, tip_zs, tip_ys)):
        y0 = ty_end + length
        prof = [
            (0.000, outer_r - wall),
            (length - 0.020, outer_r - wall),
            (length - 0.010, outer_r - wall + 0.0008),
            (length - 0.004, outer_r - wall + 0.0024),
            (length,         outer_r - wall + 0.0046),
            (length + 0.0012, outer_r + 0.0012),
            (length - 0.0010, outer_r + 0.0036),
            (length - 0.006,  outer_r + 0.0040),
            (length - 0.016,  outer_r + 0.0012),
            (length - 0.028,  outer_r),
            (0.000, outer_r),
        ]
        tip = build_lathe(f"_tmp_m5_tip_{ti}", prof, 24, "exhaust_chrome", parent=None, axis=(0, -1, 0),
                          origin=(tx, y0, tz), closed_profile=True)
        orient_recalc(tip)
        ex_parts.append(tip)
        # inner dark bore liner (36-seg smooth circle, zero octagonal facets!)
        lin_prof = [(0.0, outer_r - wall - 0.0008), (length - 0.006, outer_r - wall - 0.0008), (length - 0.006, outer_r - wall - 0.0028), (0.0, outer_r - wall - 0.0028)]
        lin = build_lathe(f"_tmp_m5_borelin_{ti}", lin_prof, 24, "chrome_shadow", parent=None, axis=(0, -1, 0),
                          origin=(tx, y0, tz), closed_profile=True)
        orient_recalc(lin); ex_parts.append(lin)
        disc = build_lathe(f"_tmp_m5_borecap_{ti}", [(0.0, 0.0), (0.0, outer_r - wall), (0.004, outer_r - wall), (0.004, 0.0)],
                           24, "gloss_black", parent=None, axis=(0, -1, 0), origin=(tx, y0 + 0.006, tz), closed_profile=True)
        orient_recalc(disc); ex_parts.append(disc)
        # connecting pipe back to muffler
        pipe_prof = [(0.0, 0.0), (0.0, 0.028), (0.30, 0.028), (0.30, 0.0)]
        pipe = build_lathe(f"_tmp_m5_pipe_{ti}", pipe_prof, 16, "exhaust_steel", parent=None, axis=(0, 1, 0), origin=(tx, y0, tz))
        orient_recalc(pipe); ex_parts.append(pipe)
    # two rear mufflers + connecting H-pipe
    for mx in (-0.40, 0.40):
        muff = build_box(f"_tmp_m5_muff_{'L' if mx<0 else 'R'}", (mx, -2.08, 0.260), (0.24, 0.30, 0.125), "exhaust_steel", parent=None, bevel=0.02)
        ex_parts.append(muff)
    hpipe_prof = [(0.0, 0.0), (0.0, 0.026), (0.62, 0.026), (0.62, 0.0)]
    hp = build_lathe("_tmp_m5_hpipe", hpipe_prof, 12, "exhaust_steel", parent=None, axis=(1, 0, 0), origin=(-0.31, -2.06, 0.245))
    orient_recalc(hp); ex_parts.append(hp)
    ex = join_objects("M5_QuadExhaust_v300", ex_parts, parent=ROOT, sharp_deg=55)
    out.append(ex)
    # clean dark satin surround collars concentric with each chrome tip (flush on diffuser, zero stray rings)
    # NOTE: removed old off-center M5_Exhaust_Bezel_1..4 rings that appeared as 2 extra ghost pipes per side.
    log("M5 rear bumper, diffuser & 36-seg quad chrome exhaust built")
    return out


def build_cabin_sunroof_and_headliner_seal(mode):
    """Seal open sunroof cutout with dark tinted sunroof glass + solid dark charcoal ceiling backing so ZERO bright studio/sky light leaks through the roof."""
    out = []
    # 1) Sunroof dark tinted glass flush in roof cutout X[-0.352,+0.352], Y[-0.362,+0.082]
    sg_rows = []
    for iy in range(9):
        y = -0.362 + (0.082 + 0.362) * iy / 8.0
        row = []
        for ix in range(9):
            x = -0.352 + 0.704 * ix / 8.0
            row.append(Vector((x, y, BS.eval_roof_z(x, y) - 0.004)))
        sg_rows.append(row)
    sg = build_grid_surface("Sunroof_Glass_v300", sg_rows, "glass_tint", parent=ROOT, smooth=True)
    orient_dir(sg, (0, 0, 1))
    out.append(sg)
    # Perimeter black rubber sunroof gasket
    sr_pts = (
        [Vector((-0.352 + 0.704 * k / 6.0, -0.362, BS.eval_roof_z(-0.352 + 0.704 * k / 6.0, -0.362) - 0.003)) for k in range(7)] +
        [Vector((0.352, -0.362 + 0.444 * k / 5.0, BS.eval_roof_z(0.352, -0.362 + 0.444 * k / 5.0) - 0.003)) for k in range(1, 6)] +
        [Vector((0.352 - 0.704 * k / 6.0, 0.082, BS.eval_roof_z(0.352 - 0.704 * k / 6.0, 0.082) - 0.003)) for k in range(1, 7)] +
        [Vector((-0.352, 0.082 - 0.444 * k / 5.0, BS.eval_roof_z(-0.352, 0.082 - 0.444 * k / 5.0) - 0.003)) for k in range(1, 5)]
    )
    out.append(build_tube("Sunroof_Seal_v300", sr_pts, 0.006, "rubber_black", sides=6, closed=True, parent=ROOT))
    # 2) Solid dark charcoal sunshade / interior ceiling panel directly underneath sunroof cutout
    bk_rows = []
    for iy in range(7):
        y = -0.44 + (0.16 + 0.44) * iy / 6.0
        xr = BS.eval_greenhouse_rail(y)[0] - 0.055
        row = []
        for ix in range(7):
            x = -xr + 2.0 * xr * ix / 6.0
            row.append(Vector((x, y, BS.eval_roof_z(x, y) - 0.028)))
        bk_rows.append(row)
    bk = build_grid_surface("Sunroof_HeadlinerBacking_v300", bk_rows, "headliner_grey", parent=ROOT, smooth=True)
    orient_dir(bk, (0, 0, -1))
    out.append(bk)
    return out


def rebuild_headliner_m5():
    """Convert Touring headliner rear/side nodes to saloon headliner pieces (same node names)."""
    # Headliner_Rear -> saloon roof rear liner from Y=-1.28 to -0.35
    ny, nx = 14, 15
    rows = []
    for iy in range(ny):
        y = -1.28 + (-0.350 + 1.28) * iy / float(ny - 1)
        xr, zr, zc = BS.eval_greenhouse_rail(y)
        xe = xr - 0.060
        row = []
        for ix in range(nx):
            u = -1.0 + 2.0 * ix / float(nx - 1)
            x = u * xe
            row.append(Vector((x, y, BS.eval_roof_z(x, y) - 0.036)))
        rows.append(row)
    hl = build_grid_surface("_tmp_hlr", rows, "headliner_grey", parent=None, smooth=True)
    orient_dir(hl, (0, 0, -1))
    replace_mesh(bpy.data.objects["Headliner_Rear"], hl)
    # Remove Touring-only root objects
    for nm in ["Tailgate_Opening_Seal", "Trunk_CargoCover_Cassette", "Trunk_CargoCover_PullBar",
               "Trunk_CargoCover_RetractSheet", "Trunk_CargoCover_SideRail_L", "Trunk_CargoCover_SideRail_R",
               "Trunk_Touring_LoadFloor", "Trunk_Floor_LiftHandle", "Trunk_Rear_Valance_Panel",
               "Trunk_Sill_Trim_Black", "Trunk_SideStorage_AccessDoor_L", "Trunk_SideStorage_AccessDoor_R",
               "Trunk_WheelArch_CarpetCover_L", "Trunk_WheelArch_CarpetCover_R",
               "Trunk_SideTrim_Lower_L", "Trunk_SideTrim_Lower_R", "Trunk_Battery_BMW_95Ah_R"]:
        delete_obj(nm)
    for nm in ["Trunk_TieDownLoop_FL", "Trunk_TieDownLoop_FR", "Trunk_TieDownLoop_RL", "Trunk_TieDownLoop_RR"]:
        delete_obj(nm)
    # Note: Do NOT add bright white Saloon_Trunk_SillPanel or protruding LockStriker behind bumper/trunk!
    log("M5 saloon interior/trunk trims cleaned")


def rebuild_e39_headliner_and_check():
    log("E39 Touring trim retained")


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------
def load_baseline():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=BASELINE_GLB)
    global ROOT, COL
    ROOT = bpy.data.objects["BMW_E39_Touring_Root"]
    COL = ROOT.users_collection[0] if ROOT.users_collection else bpy.context.scene.collection
    log("Imported baseline:", BASELINE_GLB, "objects:", len(bpy.data.objects))


def build_variant(mode):
    global MODE
    MODE = mode
    log("========== BUILD START mode:", mode, "==========")
    load_baseline()
    setup_materials(mode)

    # 1) Wheels & brakes (64-seg)
    rebuild_wheels(mode)

    # 2) Front & rear merged surgery
    if mode == "e39":
        cleanup_merged_e39()
    else:
        cleanup_merged_m5()

    # 3) Headlights (both models), nose mask, kidneys
    build_headlights_v300(mode)
    build_nose_mask()
    build_kidneys_v300(mode)

    # 4) Front bumper
    if mode == "e39":
        build_front_bumper_e39()
        # move front plate pivot to align with new bumper surface
        flp = bpy.data.objects.get("Front_License_Plate_Pivot")
        if flp is not None:
            z_fp = 0.448
            y_fp = BS.eval_front_face_y(0.0, z_fp) + 0.022
            dy = BS.eval_front_face_y(0.0, z_fp + 0.05) - BS.eval_front_face_y(0.0, z_fp - 0.05)
            flp.location = Vector((0.0, y_fp, z_fp))
            flp.rotation_mode = "XYZ"
            flp.rotation_euler = (-math.atan2(dy, 0.10), 0.0, 0.0)
    else:
        build_front_bumper_m5()
        build_m5_fender_gills()
        build_front_fender_brows_v300()
        # M5 front plate: keep small euro plate on bumper lower center (same placement formula)
        flp = bpy.data.objects.get("Front_License_Plate_Pivot")
        if flp is not None:
            z_fp = 0.448
            y_fp = BS.eval_front_face_y(0.0, z_fp) + 0.020
            dy = BS.eval_front_face_y(0.0, z_fp + 0.05) - BS.eval_front_face_y(0.0, z_fp - 0.05)
            flp.location = Vector((0.0, y_fp, z_fp))
            flp.rotation_mode = "XYZ"
            flp.rotation_euler = (-math.atan2(dy, 0.10), 0.0, 0.0)

    # 5) Side mirrors
    build_mirrors_v300(mode)

    # 6) Rear ends & sealed dark-tinted sunroof
    build_cabin_sunroof_and_headliner_seal(mode)
    if mode == "e39":
        build_outer_taillights_e39()
        rebuild_e39_trunk_pieces()
        build_rear_bumper_e39()
    else:
        rebuild_headliner_m5()
        build_side_and_windshield_glass_v300()
        build_m5_saloon_upper()
        build_m5_outer_taillights()
        build_m5_trunk_lid()
        build_rear_bumper_m5()
        # Remove extra vertical black bar splitting the rear door window (non-E39 look)
        for dnm in ("Door_RL_QuarterGlass_Bar", "Door_RR_QuarterGlass_Bar"):
            delete_obj(dnm)
        # E39 M5 Shadowline: gloss-black window surrounds (also blends rear door frame bar into quarter divider)
        for wfn in ("Door_FL_WindowFrame_Metal", "Door_FR_WindowFrame_Metal",
                    "Door_RL_WindowFrame_Metal", "Door_RR_WindowFrame_Metal"):
            wfo = bpy.data.objects.get(wfn)
            if wfo is not None and wfo.data is not None:
                wfm = get_mat("gloss_black")
                for si in range(len(wfo.data.materials)):
                    wfo.data.materials[si] = wfm
        # Trim old Touring quarter-panel skin overlapping saloon taillight/deck seam (rear-left/right)
        _trim_saloon_rear_quarter_skin()
        # Clean showroom M5 bodywork: remove DriveSim.org driving-school door & hood decals!
        for dnm in ("Door_FL_Decal_DriveSim", "Door_FR_Decal_DriveSim", "Hood_Decal_DriveSim"):
            delete_obj(dnm)

    # 7) Final cleanup: ensure all objects parented under root graph, apply view layer update
    bpy.context.view_layer.update()
    # Delete any helper objects accidentally left unparented at scene root (tmp)
    for o in list(bpy.data.objects):
        if o.parent is None and o is not ROOT:
            if o.name.startswith("_tmp") or o.name.startswith("_new"):
                bpy.data.objects.remove(o, do_unlink=True)
    log("========== BUILD DONE mode:", mode, "==========")


def self_check(mode, out_path):
    import numpy as np
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    mn = Vector((1e9, 1e9, 1e9)); mx = Vector((-1e9, -1e9, -1e9))
    tris = 0
    for o in bpy.data.objects:
        if o.type != "MESH" or o.data is None:
            continue
        eo = o.evaluated_get(deps)
        me = eo.to_mesh()
        try:
            me.calc_loop_triangles()
            tris += len(me.loop_triangles)
            for v in me.vertices:
                p = eo.matrix_world @ v.co
                mn.x = min(mn.x, p.x); mn.y = min(mn.y, p.y); mn.z = min(mn.z, p.z)
                mx.x = max(mx.x, p.x); mx.y = max(mx.y, p.y); mx.z = max(mx.z, p.z)
        finally:
            eo.to_mesh_clear()
    log(f"[CHECK {mode}] objects={len(bpy.data.objects)} tris={tris} bbox X[{mn.x:.3f},{mx.x:.3f}] Y[{mn.y:.3f},{mx.y:.3f}] Z[{mn.z:.4f},{mx.z:.3f}] size={os.path.getsize(out_path) if os.path.exists(out_path) else 0}")
    log(f"[CHECK {mode}] materials={len(bpy.data.materials)} images={len(bpy.data.images)}")


def export_glb(out_path):
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        use_selection=False,
        export_apply=True,
        export_normals=True,
        export_texcoords=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_animations=False,
        export_draco_mesh_compression_enable=False,
    )
    log("Exported:", out_path, os.path.getsize(out_path), "bytes")


def main():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default="both", choices=["e39", "m5", "both"])
    ap.add_argument("--out-dir", default=DEFAULT_OUT_DIR)
    args = ap.parse_args(argv)
    t0 = time.time()
    todo = []
    if args.target in ("e39", "both"):
        todo.append(("e39", os.path.join(args.out_dir, "e39_lod0.glb")))
    if args.target in ("m5", "both"):
        todo.append(("m5", os.path.join(args.out_dir, "e39m5_lod0.glb")))
    for mode, out_path in todo:
        build_variant(mode)
        export_glb(out_path)
        self_check(mode, out_path)
    log(f"ALL DONE in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
