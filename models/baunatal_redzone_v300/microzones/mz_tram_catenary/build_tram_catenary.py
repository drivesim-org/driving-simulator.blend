#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_tram_catenary.py -- Builds the Baunatal Red-Zone Tram Line 5 Overhead Catenary
& StVO Tram Crossing Warning Assemblies GLB (bz_redzone_tram_catenary).

Geometry built:
  1. 17 galvanized/green KVG steel H-beam catenary masts with concrete plinths
     buried -0.95 m below ground, base flanges/bolts, cantilevered registration
     arms (Ausleger) with diagonal stays, ceramic insulators, and steady arms.
  2. Overhead contact wire (Fahrdraht) at strictly +5.55 m above rail, upper
     messenger wire (Tragseil) curving from +6.55 m at masts to +6.05 m at
     mid-span, and vertical droppers (Haenger) every 7-9 m.
  3. 8 StVO tram crossing warning assemblies (Andreaskreuz Z201 with 50m plate,
     flashing red/amber tram beacon housings with 3D hoods, yellow Bue box)
     at Maximilian-Kolbe-Strasse and Kirchbaunaer-Strasse (Kirchbaunaer K 22).

Strict exclusions:
  - 0 vertices inside ZOB inner platform box wx in [545..705], wz in [-75..75].
  - 0 vertices inside sacred THA 5-7 box wx in [720..880], wz in [130..240].
  - All ground-level vertices (< 5.2 m above rail) strictly >= 0.50 m outside
    live FSB GM_ASPHALT.

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background \
    -t 2 --python-exit-code 1 --python .../mz_tram_catenary/build_tram_catenary.py

Strictly ASCII / English (zero Cyrillic).
"""

import json
import math
import os
import sys
import time

import bpy
import bmesh
import numpy as np
from mathutils import Vector

for _sp in ("/home/user/.local/lib/python3.13/site-packages", "/usr/lib/python3/dist-packages"):
    if os.path.isdir(_sp) and _sp not in sys.path:
        sys.path.append(_sp)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

PLAN_JSON = os.path.join(BASE_DIR, "tram_catenary_plan.json")
TEX_DIR = os.path.join(BASE_DIR, "textures")
OUT_DIR = os.path.join(BASE_DIR, "exports")
os.makedirs(OUT_DIR, exist_ok=True)
OUT_GLB = os.path.join(OUT_DIR, "bz_redzone_tram_catenary.glb")
OUT_MANIFEST = os.path.join(BASE_DIR, "tram_catenary_manifest.json")

LID = "bz_redzone_tram_catenary"
STVO_UVS = {
    "andreaskreuz": (0.015, 0.030, 0.455, 0.970),
    "bue_box":      (0.520, 0.530, 0.760, 0.950),
    "dist_50":      (0.790, 0.530, 0.965, 0.950),
    "signal_plate": (0.520, 0.045, 0.965, 0.455),
}
TEX_PATHS = {
    "stvo_atlas": os.path.join(TEX_DIR, "cat_stvo_signs_atlas.png"),
    "mast_green_diff": os.path.join(TEX_DIR, "cat_mast_green_diff.jpg"),
    "mast_green_nor": os.path.join(TEX_DIR, "cat_mast_green_nor.jpg"),
    "galv_diff": os.path.join(TEX_DIR, "cat_galv_diff.jpg"),
    "galv_nor": os.path.join(TEX_DIR, "cat_galv_nor.jpg"),
    "plinth_diff": os.path.join(TEX_DIR, "cat_plinth_diff.jpg"),
    "plinth_nor": os.path.join(TEX_DIR, "cat_plinth_nor.jpg"),
    "wire_nor": os.path.join(TEX_DIR, "cat_wire_nor.jpg"),
}


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_solid_mat(name, rgb, rough=0.55, metallic=0.2, spec=0.45, double_sided=False):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)
    bsdf.inputs["Roughness"].default_value = float(rough)
    bsdf.inputs["Metallic"].default_value = float(metallic)
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = float(spec)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    mat.use_backface_culling = not double_sided
    return mat


def make_pbr_mat(name, diff_path, nor_path=None, rough=0.55, metallic=0.4,
                 normal_strength=0.85, spec=0.45, double_sided=False, alpha_modes=None):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = float(rough)
    bsdf.inputs["Metallic"].default_value = float(metallic)
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = float(spec)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    if diff_path and os.path.exists(diff_path):
        td = nt.nodes.new("ShaderNodeTexImage")
        td.image = bpy.data.images.load(diff_path, check_existing=True)
        td.image.colorspace_settings.name = "sRGB"
        nt.links.new(mp.outputs["Vector"], td.inputs["Vector"])
        nt.links.new(td.outputs["Color"], bsdf.inputs["Base Color"])
        if alpha_modes == "MASK":
            if hasattr(mat, "blend_method"):
                mat.blend_method = "CLIP"
            if hasattr(mat, "surface_render_method"):
                mat.surface_render_method = "DITHERED"
            if hasattr(mat, "alpha_threshold"):
                mat.alpha_threshold = 0.45
            if "Alpha" in bsdf.inputs:
                nt.links.new(td.outputs["Alpha"], bsdf.inputs["Alpha"])
    else:
        bsdf.inputs["Base Color"].default_value = (0.14, 0.15, 0.15, 1.0)

    if nor_path and os.path.exists(nor_path):
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = bpy.data.images.load(nor_path, check_existing=True)
        tn.image.colorspace_settings.name = "Non-Color"
        nt.links.new(mp.outputs["Vector"], tn.inputs["Vector"])
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = float(normal_strength)
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    mat.use_backface_culling = not double_sided
    return mat


class MeshBuilder:
    def __init__(self, ax, ay, az):
        self.ax = float(ax)
        self.ay = float(ay)
        self.az = float(az)
        self.verts = []
        self.faces = []
        self.face_mats = []
        self.face_uvs = []
        self.face_smooth = []

    def w2l(self, wx, wy, wz):
        # Blender local Z-up coordinates matching glTF export_yup=True
        return (float(wx) - self.ax, -(float(wz) - self.az), float(wy) - self.ay)

    def add_vert(self, wx, wy, wz):
        self.verts.append(self.w2l(wx, wy, wz))
        return len(self.verts) - 1

    def add_face(self, idxs, mat_name, uvs=None, smooth=False):
        if uvs is None:
            uvs = [(0.0, 0.0)] * len(idxs)
        self.faces.append(tuple(idxs))
        self.face_mats.append(mat_name)
        self.face_uvs.append(list(uvs))
        self.face_smooth.append(smooth)

    def add_box(self, cx, cy, cz, ux, uz, vx, vz, u0, u1, v0, v1, z0, z1, mat_name, uv_scale=1.0, skip_caps=False):
        """Oriented box centered at (cx, cy, cz) in XZ with axes ux=(x,z), v=(-uz,ux)."""
        # Ensure uid and vid perpendic
        ul = math.hypot(ux, uz) + 1e-9
        ux, uz = ux / ul, uz / ul
        vx, vz = -uz, ux

        def world_pt(u, v, z):
            return (cx + ux * u + vx * v, z, cz + uz * u + vz * v)

        pts = [
            world_pt(u0, v0, z0),  # 0
            world_pt(u1, v0, z0),  # 1
            world_pt(u1, v1, z0),  # 2
            world_pt(u0, v1, z0),  # 3
            world_pt(u0, v0, z1),  # 4
            world_pt(u1, v0, z1),  # 5
            world_pt(u1, v1, z1),  # 6
            world_pt(u0, v1, z1),  # 7
        ]
        vs = [self.add_vert(p[0], p[1], p[2]) for p in pts]
        ulen = max(abs(u1 - u0), 1e-4)
        vlen = max(abs(v1 - v0), 1e-4)
        hlen = max(abs(z1 - z0), 1e-4)

        def side_quad(a, b, c, d, lu, lz):
            # Normal outward check: in Blender Z-up, CCW order gives normal pointing out
            u0f, u1f = 0.0, lu * uv_scale
            v0f, v1f = 0.0, lz * uv_scale
            self.add_face([a, b, c, d], mat_name, [(u0f, v0f), (u1f, v0f), (u1f, v1f), (u0f, v1f)], smooth=False)

        # Note: In DriveSim world XZ (Y-up), (u=(ux,uz), v=(-uz,ux), up) is left-handed
        # because +X(east) x +Z(south) = -up. Reversing each face loop ensures outward normals
        # in Blender Z-up local coordinates (X=wx, Y=-wz, Z=wy).
        # Bottom (facing -Z)
        if not skip_caps:
            self.add_face([vs[0], vs[1], vs[2], vs[3]], mat_name, [(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
            # Top (facing +Z)
            self.add_face([vs[4], vs[7], vs[6], vs[5]], mat_name, [(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        # 4 vertical walls with outward normals
        # Wall v=v0 (outward -v): 0->4->5->1
        side_quad(vs[0], vs[4], vs[5], vs[1], ulen, hlen)
        # Wall u=u1 (outward +u): 1->5->6->2
        side_quad(vs[1], vs[5], vs[6], vs[2], vlen, hlen)
        # Wall v=v1 (outward +v): 2->6->7->3
        side_quad(vs[2], vs[6], vs[7], vs[3], ulen, hlen)
        # Wall u=u0 (outward -u): 3->7->4->0
        side_quad(vs[3], vs[7], vs[4], vs[0], vlen, hlen)

    def add_h_beam(self, cx, cy, cz, ux, uz, z0, z1, w_flange=0.17, d_web=0.16, tf=0.020, tw=0.018, mat_name="CatMastGreenSteelDE"):
        """
        True 3D H-beam / I-profile mast built from 3 clean boxes (2 flanges + web)
        with crisp real depth, centered at (cx, cz), aligned along u=(ux,uz).
        """
        ul = math.hypot(ux, uz) + 1e-9
        ux, uz = ux / ul, uz / ul
        vx, vz = -uz, ux
        # Two flanges along v = +-d_web/2, 3-box I profile extruded vertically z0..z1
        # Actually build a full 12-vertex I profile cap and 4 side walls per component via 3 boxes (always closed, robust)
        # Flange 1: v in [-d_web/2 - tf, -d_web/2], u in [-w_flange/2, w_flange/2]
        self.add_box(cx, cy, cz, ux, uz, vx, vz,
                     -w_flange * 0.5, w_flange * 0.5,
                     -d_web * 0.5 - tf, -d_web * 0.5,
                     z0, z1, mat_name, uv_scale=1.2)
        # Flange 2: v in [+d_web/2, +d_web/2 + tf]
        self.add_box(cx, cy, cz, ux, uz, vx, vz,
                     -w_flange * 0.5, w_flange * 0.5,
                     d_web * 0.5, d_web * 0.5 + tf,
                     z0, z1, mat_name, uv_scale=1.2)
        # Web: v in [-d_web/2, +d_web/2], u in [-tw/2, +tw/2]
        self.add_box(cx, cy, cz, ux, uz, vx, vz,
                     -tw * 0.5, tw * 0.5,
                     -d_web * 0.5, d_web * 0.5,
                     z0, z1, mat_name, uv_scale=1.2)

    def add_tube_polyline(self, pts_w, radius, mat_name, segs=6, cap_ends=False):
        """Builds a tubular wire along 3D world polyline pts_w=[(wx,wy,wz), ...] using parallel transport frames."""
        if len(pts_w) < 2:
            return
        pts = [Vector(p) for p in pts_w]
        # parallel transport normal
        tangents = []
        for i in range(len(pts)):
            if i == 0:
                t = (pts[1] - pts[0]).normalized()
            elif i == len(pts) - 1:
                t = (pts[-1] - pts[-2]).normalized()
            else:
                t = (pts[i + 1] - pts[i - 1]).normalized()
            tangents.append(t)
        # initial normal perpendicular to t0
        up = Vector((0.0, 1.0, 0.0))
        if abs(tangents[0].dot(up)) > 0.9:
            up = Vector((1.0, 0.0, 0.0))
        n0 = tangents[0].cross(up).normalized()
        normals = [n0]
        for i in range(1, len(pts)):
            t_prev = tangents[i - 1]
            t_cur = tangents[i]
            axis = t_prev.cross(t_cur)
            if axis.length < 1e-6:
                normals.append(normals[-1])
            else:
                axis.normalize()
                ang = math.acos(max(-1.0, min(1.0, t_prev.dot(t_cur))))
                n_new = normals[-1].copy()
                n_new.rotate(__import__("mathutils").Quaternion(axis, ang))
                # reorthogonalize
                n_new = (n_new - t_cur * n_new.dot(t_cur)).normalized()
                normals.append(n_new)

        rings = []
        for i, p in enumerate(pts):
            t = tangents[i]
            n = normals[i]
            b = t.cross(n).normalized()
            ring = []
            for k in range(segs):
                ang = 2.0 * math.pi * k / segs
                q = p + (n * math.cos(ang) + b * math.sin(ang)) * radius
                # p is (wx, wy, wz) world coords
                ring.append(self.add_vert(q.x, q.y, q.z))
            rings.append(ring)

        for i in range(len(rings) - 1):
            r0 = rings[i]
            r1 = rings[i + 1]
            for k in range(segs):
                k2 = (k + 1) % segs
                u0 = k / float(segs)
                u1 = (k + 1) / float(segs)
                v0 = i * 0.5
                v1 = (i + 1) * 0.5
                self.add_face(
                    [r0[k], r0[k2], r1[k2], r1[k]],
                    mat_name,
                    [(u0, v0), (u1, v0), (u1, v1), (u0, v1)],
                    smooth=True,
                )
        if cap_ends:
            self.add_face(list(reversed(rings[0])), mat_name, [(0.5, 0.5)] * segs, smooth=False)
            self.add_face(list(rings[-1]), mat_name, [(0.5, 0.5)] * segs, smooth=False)

    def add_sign_board(self, wx, wy, wz, ux, uz, nx, nz, width, height, uv_rect, mat_front, mat_back):
        """
        Vertical sign board centered at (wx, wy, wz), width along u=(ux,uz), height along Z,
        facing normal n=(nx,nz).
        """
        u0, v0, u1, v1 = uv_rect
        hw = width * 0.5
        hh = height * 0.5
        # Front face (offset +0.015 along n)
        fx_off = wx + nx * 0.015
        fz_off = wz + nz * 0.015
        u_b = Vector((ux, -uz, 0.0))
        n_b = Vector((nx, -nz, 0.0))
        sgn = -1.0 if u_b.cross(Vector((0.0, 0.0, 1.0))).dot(n_b) < 0.0 else 1.0
        p0 = self.add_vert(fx_off - sgn * ux * hw, wy - hh, fz_off - sgn * uz * hw)
        p1 = self.add_vert(fx_off + sgn * ux * hw, wy - hh, fz_off + sgn * uz * hw)
        p2 = self.add_vert(fx_off + sgn * ux * hw, wy + hh, fz_off + sgn * uz * hw)
        p3 = self.add_vert(fx_off - sgn * ux * hw, wy + hh, fz_off - sgn * uz * hw)
        # UVs: front face u0..u1 left->right, v0..v1 bottom->top
        self.add_face([p0, p1, p2, p3], mat_front, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], smooth=False)
        # Back face (offset -0.015 along n)
        bx_off = wx - nx * 0.015
        bz_off = wz - nz * 0.015
        q0 = self.add_vert(bx_off - sgn * ux * hw, wy - hh, bz_off - sgn * uz * hw)
        q1 = self.add_vert(bx_off + sgn * ux * hw, wy - hh, bz_off + sgn * uz * hw)
        q2 = self.add_vert(bx_off + sgn * ux * hw, wy + hh, bz_off + sgn * uz * hw)
        q3 = self.add_vert(bx_off - sgn * ux * hw, wy + hh, bz_off - sgn * uz * hw)
        self.add_face([q3, q2, q1, q0], mat_back, [(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        # Thin dark edge strips
        # just add side edges as small quads
        self.add_face([p1, q1, q2, p2], mat_back, [(0, 0), (0.1, 0), (0.1, 0.1), (0, 0.1)], smooth=False)
        self.add_face([p3, q3, q0, p0], mat_back, [(0, 0), (0.1, 0), (0.1, 0.1), (0, 0.1)], smooth=False)
        self.add_face([p2, q2, q3, p3], mat_back, [(0, 0), (0.1, 0), (0.1, 0.1), (0, 0.1)], smooth=False)
        self.add_face([p0, q0, q1, p1], mat_back, [(0, 0), (0.1, 0), (0.1, 0.1), (0, 0.1)], smooth=False)


def emit_mast(mb, m):
    wx, wz = float(m["wx"]), float(m["wz"])
    tx, tz = float(m["tx"]), float(m["tz"])
    nx, nz = float(m["nx"]), float(m["nz"])
    ky = float(m["ky"])
    rail_x, rail_z, rail_y = float(m["rail_x"]), float(m["rail_z"]), float(m["rail_y"])
    side = int(m["side"])  # +1 = south (+n), -1 = north (-n)
    base_y = float(m["base_y"])

    # 1) Concrete plinth buried -0.95m below min ground, top flush +0.24m above ky
    mb.add_box(
        wx, ky, wz, tx, tz, nx, nz,
        -0.30, 0.30, -0.30, 0.30,
        base_y, ky + 0.24,
        "CatConcretePlinthDE", uv_scale=0.8,
    )
    # 2) Base steel flange + collar plate
    mb.add_box(
        wx, ky + 0.27, wz, tx, tz, nx, nz,
        -0.22, 0.22, -0.22, 0.22,
        ky + 0.23, ky + 0.27,
        "CatGalvSteelDE", uv_scale=1.0,
    )
    # 3) H-beam steel mast column from ky+0.24 up to rail_y + 7.15
    mast_z0 = ky + 0.25
    mast_z1 = rail_y + 7.18
    # Orient flanges along track (tx, tz) so cantilever reads authentically
    mb.add_h_beam(
        wx, ky, wz, tx, tz, mast_z0, mast_z1,
        w_flange=0.17, d_web=0.16, tf=0.022, tw=0.018,
        mat_name="CatMastGreenSteelDE",
    )
    # Top cap / finial
    mb.add_box(
        wx, rail_y + 7.21, wz, tx, tz, nx, nz,
        -0.095, 0.095, -0.095, 0.095,
        rail_y + 7.16, rail_y + 7.24,
        "CatGalvSteelDE", uv_scale=1.0,
    )

    # 4) Cantilevered registration arm (Ausleger) reaching out to track center (rail_x, rail_z)
    #    Track center in world XZ:
    cx_tr, cz_tr = rail_x, rail_z
    # Horizontal main cantilever tube at rail_y + 6.55 from mast face (offset 0.12m toward track) to track center + 0.35m past center
    dir_x = rail_x - wx
    dir_z = rail_z - wz
    span_lat = math.hypot(dir_x, dir_z)
    if span_lat < 0.1:
        lx, lz = -side * nx, -side * nz
    else:
        lx, lz = dir_x / span_lat, dir_z / span_lat

    p_mast_top = (wx + lx * 0.10, rail_y + 6.55, wz + lz * 0.10)
    p_arm_end = (cx_tr + lx * 0.25, rail_y + 6.55, cz_tr + lz * 0.25)
    # Main horizontal cantilever tube (galvanized)
    mb.add_tube_polyline(
        [p_mast_top, (cx_tr, rail_y + 6.55, cz_tr), p_arm_end],
        0.042, "CatGalvSteelDE", segs=6, cap_ends=True,
    )
    # Diagonal upper/lower stay tube from mast at rail_y + 5.40 to arm near track center
    p_stay_mast = (wx + lx * 0.10, rail_y + 5.35, wz + lz * 0.10)
    p_stay_arm = (cx_tr - lx * 0.35, rail_y + 6.52, cz_tr - lz * 0.35)
    mb.add_tube_polyline(
        [p_stay_mast, p_stay_arm],
        0.030, "CatGalvSteelDE", segs=6, cap_ends=True,
    )
    # Insulator on diagonal stay near mast
    mb.add_tube_polyline(
        [
            (wx + lx * 0.28, rail_y + 5.52, wz + lz * 0.28),
            (wx + lx * 0.50, rail_y + 5.68, wz + lz * 0.50),
        ],
        0.060, "CatInsulatorCeramicDE", segs=8, cap_ends=True,
    )
    # Bracket clamp at mast (ring / box)
    mb.add_box(
        wx + lx * 0.08, rail_y + 6.55, wz + lz * 0.08, tx, tz, nx, nz,
        -0.16, 0.16, -0.14, 0.14,
        rail_y + 6.42, rail_y + 6.68,
        "CatGalvSteelDE", uv_scale=1.0,
    )

    # 5) Registration arm (Seitenhalter / steady arm) dropping to contact wire at rail_y + 5.55
    #    Sloping from arm clamp at rail_y + 6.48 out to contact wire clamp at rail_y + 5.55,
    #    plus ceramic insulator near top and horizontal pull-off steady arm
    p_reg_top = (cx_tr - lx * 0.12, rail_y + 6.48, cz_tr - lz * 0.12)
    p_reg_bot = (cx_tr, rail_y + 5.55, cz_tr)
    mb.add_tube_polyline([p_reg_top, p_reg_bot], 0.016, "CatGalvSteelDE", segs=5, cap_ends=True)
    # Ceramic insulator on registration arm
    p_ins0 = (cx_tr - lx * 0.10, rail_y + 6.30, cz_tr - lz * 0.10)
    p_ins1 = (cx_tr - lx * 0.04, rail_y + 6.04, cz_tr - lz * 0.04)
    mb.add_tube_polyline([p_ins0, p_ins1], 0.045, "CatInsulatorCeramicDE", segs=8, cap_ends=True)
    # Contact wire clamp box at +5.55m
    mb.add_box(
        cx_tr, rail_y + 5.55, cz_tr, tx, tz, nx, nz,
        -0.045, 0.045, -0.045, 0.045,
        rail_y + 5.50, rail_y + 5.60,
        "CatGalvSteelDE", uv_scale=1.0,
    )
    # Messenger wire saddle clamp at +6.55m
    mb.add_box(
        cx_tr, rail_y + 6.55, cz_tr, tx, tz, nx, nz,
        -0.045, 0.045, -0.045, 0.045,
        rail_y + 6.50, rail_y + 6.60,
        "CatGalvSteelDE", uv_scale=1.0,
    )

    # 6) If west double-track portal zone (side offset 4.65m), also add north-track cantilever arm
    #    to cover the Z6 twin-track corridor cleanly? Keep single cantilever to live centerline Gleis 1
    #    as Z6/Z5 already serve both tracks inside their own scopes; west end x<494 is single track.


def emit_crossing_signal(mb, s, idx):
    wx, wz = float(s["wx"]), float(s["wz"])
    ky = float(s["ky"])
    base_y = float(s["base_y"])
    facing = s["facing"]
    # In Baunatal coords, north is more negative wz and south is more positive wz.
    # A crossing signal on the north side (wz < rail_z) must face north (-z) toward
    # drivers approaching from the north; a signal on the south side faces south (+z).
    # Choose u = (nz, -nx) so that (a) viewer's right matches text reading direction and
    # (b) add_box's derived v = (-uz, ux) = (nx, nz) points out the front face!
    if facing == "N":
        nx, nz = 0.0, -1.0
    else:
        nx, nz = 0.0, 1.0
    ux, uz = nz, -nx

    # 1) Buried concrete footing plinth (0.40x0.40m, buried -0.85m)
    mb.add_box(
        wx, ky, wz, 1.0, 0.0, 0.0, 1.0,
        -0.20, 0.20, -0.20, 0.20,
        base_y, ky + 0.08,
        "CatConcretePlinthDE", uv_scale=0.9,
    )
    # 2) Galvanized steel round pole (cylinder via tube polyline with 8 sides)
    mb.add_tube_polyline(
        [(wx, ky + 0.02, wz), (wx, ky + 3.80, wz)],
        0.046, "CatGalvSteelDE", segs=8, cap_ends=True,
    )
    # 3) Andreaskreuz (StVO Z201) at ky + 2.58 m (0.84 x 0.84 m)
    #    Standoff +0.075 m forward along facing normal n so plate back face (at +0.060 m)
    #    clears the pole radius (0.046 m) completely -- zero pole bleed-through!
    standoff = 0.075
    sx_a, sz_a = wx + nx * standoff, wz + nz * standoff
    mb.add_sign_board(
        sx_a, ky + 2.58, sz_a, ux, uz, nx, nz,
        0.84, 0.84, STVO_UVS["andreaskreuz"],
        "CatStvoSignsDE", "CatGalvSteelDE",
    )
    # Thin dark rear clamp bracket behind Andreaskreuz (joins pole to plate back)
    mb.add_box(
        wx + nx * 0.030, ky + 2.58, wz + nz * 0.030, ux, uz, nx, nz,
        -0.030, 0.030, -0.028, 0.034,
        ky + 2.44, ky + 2.72,
        "CatSignalHousingDE", uv_scale=1.0,
    )
    # 4) White "50 m" distance sub-plate below Andreaskreuz at ky + 2.04 m
    sx_p, sz_p = wx + nx * standoff, wz + nz * standoff
    mb.add_sign_board(
        sx_p, ky + 2.04, sz_p, ux, uz, nx, nz,
        0.34, 0.26, STVO_UVS["dist_50"],
        "CatStvoSignsDE", "CatGalvSteelDE",
    )
    # Thin dark rear clamp bracket behind "50 m" sub-plaque
    mb.add_box(
        wx + nx * 0.030, ky + 2.04, wz + nz * 0.030, ux, uz, nx, nz,
        -0.028, 0.028, -0.028, 0.034,
        ky + 1.94, ky + 2.14,
        "CatSignalHousingDE", uv_scale=1.0,
    )
    # 5) Flashing tram beacon housing at ky + 3.32 m (black housing, white backing, red + amber lenses, 3D sun-visor hoods)
    sh_y = ky + 3.32
    # Housing body
    mb.add_box(
        wx, sh_y, wz, ux, uz, nx, nz,
        -0.20, 0.20, -0.09, 0.14,
        sh_y - 0.34, sh_y + 0.34,
        "CatSignalHousingDE", uv_scale=1.0,
    )
    # White border backing plate behind housing
    mb.add_box(
        wx, sh_y, wz, ux, uz, nx, nz,
        -0.24, 0.24, -0.12, -0.09,
        sh_y - 0.38, sh_y + 0.38,
        "CatGalvSteelDE", uv_scale=1.0,
    )
    # Two lenses: upper red (+0.15), lower amber (-0.15) on front face (+n)
    for ly_off, lens_mat in ((+0.15, "CatSignalRedLensDE"), (-0.15, "CatSignalAmberLensDE")):
        mb.add_box(
            wx, sh_y + ly_off, wz, ux, uz, nx, nz,
            -0.095, 0.095, 0.14, 0.20,
            sh_y + ly_off - 0.095, sh_y + ly_off + 0.095,
            lens_mat, uv_scale=1.0,
        )
        # 3D sun-visor hood protruding forward over lens
        mb.add_box(
            wx, sh_y + ly_off + 0.095, wz, ux, uz, nx, nz,
            -0.11, 0.11, 0.18, 0.30,
            sh_y + ly_off + 0.085, sh_y + ly_off + 0.115,
            "CatSignalHousingDE", uv_scale=1.0,
        )
        # Side hood cheeks (short)
        for sx_off in (-0.105, 0.105):
            mb.add_box(
                wx + ux * sx_off, sh_y + ly_off, wz + uz * sx_off, ux, uz, nx, nz,
                -0.010, 0.010, 0.16, 0.30,
                sh_y + ly_off - 0.10, sh_y + ly_off + 0.115,
                "CatSignalHousingDE", uv_scale=1.0,
            )

    # 6) Yellow Bue box mounted on pole side at ky + 1.55 m (offset 0.38m along u)
    bx_o = 0.38
    mb.add_sign_board(
        wx + ux * bx_o, ky + 1.58, wz + uz * bx_o,
        0.95, 0.0, nx, nz,
        0.32, 0.34, STVO_UVS["bue_box"],
        "CatStvoSignsDE", "CatWarningYellowDE",
    )


def main():
    t0 = time.time()
    plan = json.load(open(PLAN_JSON, "r", encoding="utf-8"))
    ax, az = [float(v) for v in plan["anchor_xz"]]
    ay = float(plan["anchor_y"])

    # Use pre-generated textures (generated via system Python where PIL is available)
    tex_paths = TEX_PATHS
    for k_t, p_t in tex_paths.items():
        assert os.path.exists(p_t), f"Missing texture {k_t}: {p_t}"

    clear_scene()

    # Materials (all PBR with normalTexture, emissiveFactor == 0)
    mats = {
        "CatMastGreenSteelDE": make_pbr_mat(
            "CatMastGreenSteelDE",
            tex_paths["mast_green_diff"], tex_paths["mast_green_nor"],
            rough=0.46, metallic=0.58, normal_strength=0.75, spec=0.45,
        ),
        "CatGalvSteelDE": make_pbr_mat(
            "CatGalvSteelDE",
            tex_paths["galv_diff"], tex_paths["galv_nor"],
            rough=0.40, metallic=0.72, normal_strength=0.65, spec=0.52,
        ),
        "CatConcretePlinthDE": make_pbr_mat(
            "CatConcretePlinthDE",
            tex_paths["plinth_diff"], tex_paths["plinth_nor"],
            rough=0.86, metallic=0.0, normal_strength=0.75, spec=0.22,
        ),
        "CatWireCopperDarkDE": make_solid_mat(
            "CatWireCopperDarkDE", (0.16, 0.14, 0.11), rough=0.38, metallic=0.78, spec=0.52, double_sided=True,
        ),
        "CatInsulatorCeramicDE": make_solid_mat(
            "CatInsulatorCeramicDE", (0.28, 0.11, 0.07), rough=0.22, metallic=0.05, spec=0.68, double_sided=False,
        ),
        "CatStvoSignsDE": make_pbr_mat(
            "CatStvoSignsDE",
            tex_paths["stvo_atlas"], tex_paths["galv_nor"],
            rough=0.42, metallic=0.05, normal_strength=0.30, spec=0.45,
            double_sided=True, alpha_modes="MASK",
        ),
        "CatSignalHousingDE": make_solid_mat(
            "CatSignalHousingDE", (0.045, 0.048, 0.052), rough=0.42, metallic=0.22, spec=0.45, double_sided=False,
        ),
        "CatSignalRedLensDE": make_solid_mat(
            "CatSignalRedLensDE", (0.56, 0.045, 0.035), rough=0.14, metallic=0.0, spec=0.72, double_sided=True,
        ),
        "CatSignalAmberLensDE": make_solid_mat(
            "CatSignalAmberLensDE", (0.64, 0.34, 0.025), rough=0.14, metallic=0.0, spec=0.72, double_sided=True,
        ),
        "CatWarningYellowDE": make_solid_mat(
            "CatWarningYellowDE", (0.86, 0.68, 0.08), rough=0.48, metallic=0.08, spec=0.38, double_sided=True,
        ),
    }
    # Give CatSignalRed/Amber/Wire a normalTexture link? Requirement in some registrars: normal_mats > 0 (we already have 4 PBR mats with normalTexture).
    # For solid wire/ceramic/lens, add wire normal map so PBR shading is consistent.
    for mname in ("CatWireCopperDarkDE", "CatInsulatorCeramicDE", "CatSignalHousingDE", "CatSignalRedLensDE", "CatSignalAmberLensDE", "CatWarningYellowDE"):
        m = mats[mname]
        nt = m.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        tc = nt.nodes.new("ShaderNodeTexCoord")
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = bpy.data.images.load(tex_paths["wire_nor"], check_existing=True)
        tn.image.colorspace_settings.name = "Non-Color"
        nt.links.new(tc.outputs["UV"], tn.inputs["Vector"])
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = 0.35
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    mb = MeshBuilder(ax, ay, az)

    # ---- 1. Build Masts ----
    for m in plan["masts"]:
        emit_mast(mb, m)

    # ---- 2. Build Overhead Wires (Contact Wire + Messenger Wire + Droppers) ----
    # Import rail helper to sample exact rail z,y along every x
    sys.path.insert(0, os.path.dirname(os.path.dirname(BASE_DIR)))
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(BASE_DIR)), "microzones", "mz_crosswalks"))
    import redzone_common as rc
    import fsb_exact as fx
    import plan_tram_catenary as ptc

    rm = rc.RedZoneMask()
    idx = fx.ExactFSBIndex()
    rail = ptc.RailAlignment(idx, rm)

    H_C = float(plan["wire_geometry"]["h_contact"])        # 5.55
    H_MM = float(plan["wire_geometry"]["h_mess_mast"])     # 6.55
    SAG = float(plan["wire_geometry"]["sag"])              # 0.50
    R_C = float(plan["wire_geometry"]["contact_radius"])   # 0.020
    R_M = float(plan["wire_geometry"]["messenger_radius"]) # 0.018
    R_D = float(plan["wire_geometry"]["dropper_radius"])   # 0.010

    # Build each wire segment (west: 468.21..544.6, east: 705.4..1066.6) outside ZOB box
    for seg in plan["wire_segments"]:
        sxs = [float(x) for x in seg["support_xs"]]
        # Clamp ends strictly to safe in-mask and outside ZOB box with 0.35m margin
        sxs[0] = max(sxs[0], 468.3)
        sxs[-1] = min(sxs[-1], 1066.5)
        if seg["name"] == "west":
            sxs = [min(x, 544.55) for x in sxs]
        else:
            sxs = [max(x, 705.45) for x in sxs]

        # Contact wire polyline (smooth at 1.5m steps)
        contact_pts = []
        for xa, xb in zip(sxs[:-1], sxs[1:]):
            n_steps = max(2, int(math.ceil((xb - xa) / 1.8)))
            for k in range(n_steps + 1):
                if k == 0 and contact_pts:
                    continue
                xq = xa + (xb - xa) * (k / float(n_steps))
                _, ry, rz, *_ = rail.sample_x(xq)
                contact_pts.append((xq, ry + H_C, rz))

        # Messenger wire with parabolic/catenary sag per span: +6.55 at supports -> +6.05 at mid-span
        mess_pts = []
        for xa, xb in zip(sxs[:-1], sxs[1:]):
            n_steps = max(4, int(math.ceil((xb - xa) / 2.0)))
            for k in range(n_steps + 1):
                if k == 0 and mess_pts:
                    continue
                t = k / float(n_steps)
                xq = xa + (xb - xa) * t
                _, ry, rz, *_ = rail.sample_x(xq)
                # True cosh catenary shape normalized to sag=SAG at t=0.5
                sag_shape = (math.cosh(1.6 * 2.0 * (t - 0.5)) - math.cosh(1.6)) / (1.0 - math.cosh(1.6))
                # sag_shape is 0 at t=0,1 and 1 at t=0.5
                wy = ry + H_MM - SAG * sag_shape
                mess_pts.append((xq, wy, rz))

        # Also build messenger wire at mas
        mb.add_tube_polyline(contact_pts, R_C, "CatWireCopperDarkDE", segs=6, cap_ends=True)
        mb.add_tube_polyline(mess_pts, R_M, "CatWireCopperDarkDE", segs=6, cap_ends=True)

        # Droppers every 7-9 m: connect messenger to contact wire within each span
        for sp in plan["spans"]:
            if sp["segment"] != seg["name"]:
                continue
            # Ensure span belongs to active clamped segment
            xa = max(float(sp["x_start"]), sxs[0])
            xb = min(float(sp["x_end"]), sxs[-1])
            if xb - xa < 3.0:
                continue
            for td in sp["dropper_ts"]:
                xd = xa + (xb - xa) * float(td)
                _, ry, rz, *_ = rail.sample_x(xd)
                t_loc = td if abs(float(sp["x_end"]) - xb) < 0.5 and abs(float(sp["x_start"]) - xa) < 0.5 else 0.5 * (xd - xa) / max(1e-6, xb - xa)
                sag_shape = (math.cosh(1.6 * 2.0 * (t_loc - 0.5)) - math.cosh(1.6)) / (1.0 - math.cosh(1.6))
                y_top = ry + H_MM - SAG * sag_shape
                y_bot = ry + H_C
                mb.add_tube_polyline(
                    [(xd, y_bot, rz), (xd, y_top, rz)],
                    R_D, "CatWireCopperDarkDE", segs=4, cap_ends=False,
                )

    # ---- 3. Build StVO Crossing Warning Assemblies ----
    for s in plan["crossing_signals"]:
        emit_crossing_signal(mb, s, idx)

    print(f"[build] Built geometry: verts={len(mb.verts)} faces={len(mb.faces)}")

    # Create Blender mesh
    mesh = bpy.data.meshes.new(LID + "_Mesh")
    mesh.from_pydata(mb.verts, [], mb.faces)

    uniq_mats = []
    mat_to_idx = {}
    for mn in mb.face_mats:
        if mn not in mat_to_idx:
            mat_to_idx[mn] = len(uniq_mats)
            uniq_mats.append(mn)
    for mn in uniq_mats:
        mesh.materials.append(mats[mn])

    uv_layer = mesh.uv_layers.new(name="UVMap")
    mesh.polygons.foreach_set("material_index", [mat_to_idx[mn] for mn in mb.face_mats])
    mesh.polygons.foreach_set("use_smooth", mb.face_smooth)
    loop_uvs = []
    for face_uvs in mb.face_uvs:
        for (u, v) in face_uvs:
            loop_uvs.extend((u, v))
    uv_layer.data.foreach_set("uv", loop_uvs)
    mesh.update()
    mesh.validate(clean_customdata=False)

    obj = bpy.data.objects.new(LID, mesh)
    bpy.context.collection.objects.link(obj)

    # Export raw GLB
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    raw_glb = OUT_GLB + ".raw.glb"
    bpy.ops.export_scene.gltf(
        filepath=raw_glb,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_apply=True,
    )

    # Compact to baseline SOF0/PNG, <= 2.2 MiB
    from baunatal_core_fsb_utils import compact_and_validate_glb
    last_err = None
    final_sz = None
    orig_sz = os.path.getsize(raw_glb)
    for jq, max_side in ((86, 512), (82, 512), (78, 384), (72, 384), (64, 256)):
        try:
            _, final_sz = compact_and_validate_glb(
                raw_glb, OUT_GLB, max_mb=2.2,
                max_opaque_side=max_side, max_alpha_side=512, jpeg_quality=jq,
            )
            last_err = None
            break
        except AssertionError as e:
            last_err = e
            continue
    if last_err is not None:
        raise last_err
    try:
        os.remove(raw_glb)
    except OSError:
        pass
    print(f"[build] Exported {OUT_GLB}: raw={orig_sz/1048576.0:.3f} MiB final={final_sz/1048576.0:.3f} MiB (<= 2.2 MiB)")

    # Save manifest
    man = dict(plan)
    man["glb_size_mib"] = round(final_sz / 1048576.0, 4)
    man["vertices"] = len(mb.verts)
    man["triangles"] = int(sum(len(f) - 2 for f in mb.faces))
    man["materials"] = uniq_mats
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(man, f, indent=2, ensure_ascii=True)
    print(f"[build] Saved manifest: {OUT_MANIFEST} ({time.time() - t0:.1f}s)")


if __name__ == "__main__":
    main()
