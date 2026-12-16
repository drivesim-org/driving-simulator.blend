#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Shared Blender 5.3.1 PolyHaven PBR materials, architectural mesh builder,
pan-Eurasian `lcc_eurasia` projection helpers (exact parity with
tools/germany/projection.mjs), and strict glTF 2.0 baseline-JPEG exporter
(<= 3.45 MB, 0 Draco, 0 WebP, 0 SOF2, 0 baked trees, 0 Cyrillic).
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector

MODEL_DIR = "/home/user/Documents/driving-simulator.blend/models/eurasia_pl_cz_v300"
TEX_DIR = os.path.join(MODEL_DIR, "textures")
GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks_eurasia/pl_cz"
MANIFEST_PATH = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks_eurasia/pl_cz_landmarks.json"

# Exact WGS84 Lambert Conformal Conic (2SP) parity with tools/germany/projection.mjs
_WGS84_A = 6378137.0
_WGS84_F = 1.0 / 298.257223563
_WGS84_E2 = _WGS84_F * (2.0 - _WGS84_F)
_WGS84_E = math.sqrt(_WGS84_E2)


def _lcc_m(phi):
    s = math.sin(phi)
    return math.cos(phi) / math.sqrt(1.0 - _WGS84_E2 * s * s)


def _lcc_t(phi):
    es = _WGS84_E * math.sin(phi)
    return math.tan(math.pi * 0.25 - phi * 0.5) / (((1.0 - es) / (1.0 + es)) ** (_WGS84_E * 0.5))


_PHI1 = math.radians(47.0)
_PHI2 = math.radians(60.0)
_PHI0 = math.radians(51.2535)
_LAM0 = math.radians(9.4000)
_LCC_N = (math.log(_lcc_m(_PHI1)) - math.log(_lcc_m(_PHI2))) / (math.log(_lcc_t(_PHI1)) - math.log(_lcc_t(_PHI2)))
_LCC_F = _lcc_m(_PHI1) / (_LCC_N * (_lcc_t(_PHI1) ** _LCC_N))
_LCC_RHO0 = _WGS84_A * _LCC_F * (_lcc_t(_PHI0) ** _LCC_N)


def lcc_eurasia_latlon_to_world(lat_deg, lon_deg):
    """Project WGS84 (lat, lon) to DriveSim lcc_eurasia (x, z) metres."""
    phi = math.radians(max(-85.0, min(89.5, lat_deg)))
    dlam = math.radians(lon_deg) - _LAM0
    while dlam > math.pi:
        dlam -= 2.0 * math.pi
    while dlam < -math.pi:
        dlam += 2.0 * math.pi
    rho = _WGS84_A * _LCC_F * (_lcc_t(phi) ** _LCC_N)
    theta = _LCC_N * dlam
    x = rho * math.sin(theta)
    north = _LCC_RHO0 - rho * math.cos(theta)
    return (x, -north)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_pbr_mat(name, stem, rough_val=0.82, metal_val=0.0, normal_strength=0.85, use_rough_map=True, shared_nr_stem=None):
    """Create a Principled BSDF material wired to PolyHaven baseline-JPEG diff + nor + rough maps."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough_val
    bsdf.inputs["Metallic"].default_value = metal_val

    nr = shared_nr_stem or stem
    diff_path = os.path.join(TEX_DIR, f"{stem}_diff.jpg")
    nor_path = os.path.join(TEX_DIR, f"{nr}_nor.jpg")
    rough_path = os.path.join(TEX_DIR, f"{nr}_rough.jpg")

    tex_d = nt.nodes.new("ShaderNodeTexImage")
    tex_d.image = bpy.data.images.load(diff_path, check_existing=True)
    nt.links.new(tex_d.outputs["Color"], bsdf.inputs["Base Color"])

    if os.path.isfile(nor_path) and normal_strength > 0.0:
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = bpy.data.images.load(nor_path, check_existing=True)
        tex_n.image.colorspace_settings.name = "Non-Color"
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = normal_strength
        nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    if use_rough_map and os.path.isfile(rough_path):
        tex_r = nt.nodes.new("ShaderNodeTexImage")
        tex_r.image = bpy.data.images.load(rough_path, check_existing=True)
        tex_r.image.colorspace_settings.name = "Non-Color"
        nt.links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])

    return m


def make_atlas_mat(name, jpg_name, rough=0.45, metal=0.05):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(os.path.join(TEX_DIR, jpg_name), check_existing=True)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def make_solid_mat(name, rgba, rough=0.5, metal=0.0, emission=None, emission_strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emission is not None and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = emission
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return m


class ArchBuilder:
    """Fast bmesh builder with explicit UVs and local-frame helpers (Blender Z-up)."""

    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")

    def add_quad(self, p0, p1, p2, p3, uvs, mat, smooth=False):
        vs = [self.bm.verts.new(Vector(p)) for p in (p0, p1, p2, p3)]
        try:
            f = self.bm.faces.new(vs)
        except ValueError:
            return None
        f.material_index = mat
        f.smooth = smooth
        for lp, uv in zip(f.loops, uvs):
            lp[self.uv].uv = uv
        return f

    def add_tri(self, p0, p1, p2, uvs, mat, smooth=False):
        vs = [self.bm.verts.new(Vector(p)) for p in (p0, p1, p2)]
        try:
            f = self.bm.faces.new(vs)
        except ValueError:
            return None
        f.material_index = mat
        f.smooth = smooth
        for lp, uv in zip(f.loops, uvs):
            lp[self.uv].uv = uv
        return f

    def add_box(self, x0, x1, y0, y1, z0, z1, m_wall, m_top=None, m_bot=None, uv_scale=4.0):
        """Axis-aligned box in Blender coords (X east, Y north, Z up)."""
        if m_top is None:
            m_top = m_wall
        lx = max(0.01, abs(x1 - x0))
        ly = max(0.01, abs(y1 - y0))
        lz = max(0.01, abs(z1 - z0))
        sx, sy, sz = lx / uv_scale, ly / uv_scale, lz / uv_scale
        p000 = (x0, y0, z0); p100 = (x1, y0, z0); p110 = (x1, y1, z0); p010 = (x0, y1, z0)
        p001 = (x0, y0, z1); p101 = (x1, y0, z1); p111 = (x1, y1, z1); p011 = (x0, y1, z1)
        # -Y (south), +Y (north), +X (east), -X (west), +Z (top)
        self.add_quad(p000, p100, p101, p001, [(0, 0), (sx, 0), (sx, sz), (0, sz)], m_wall)
        self.add_quad(p110, p010, p011, p111, [(0, 0), (sx, 0), (sx, sz), (0, sz)], m_wall)
        self.add_quad(p100, p110, p111, p101, [(0, 0), (sy, 0), (sy, sz), (0, sz)], m_wall)
        self.add_quad(p010, p000, p001, p011, [(0, 0), (sy, 0), (sy, sz), (0, sz)], m_wall)
        self.add_quad(p001, p101, p111, p011, [(0, 0), (sx, 0), (sx, sy), (0, sy)], m_top)
        if m_bot is not None:
            self.add_quad(p010, p110, p100, p000, [(0, 0), (sx, 0), (sx, sy), (0, sy)], m_bot)

    def add_beam(self, p0, p1, w, h, mat, uv_scale=2.0):
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        L = d.length
        if L < 1e-4:
            return
        t = d / L
        up = Vector((0, 0, 1)) if abs(t.z) < 0.92 else Vector((1, 0, 0))
        side = t.cross(up).normalized()
        nrm = side.cross(t).normalized()
        hw, hh = w * 0.5, h * 0.5
        c0 = [v0 - side * hw - nrm * hh, v0 + side * hw - nrm * hh, v0 + side * hw + nrm * hh, v0 - side * hw + nrm * hh]
        c1 = [v1 - side * hw - nrm * hh, v1 + side * hw - nrm * hh, v1 + side * hw + nrm * hh, v1 - side * hw + nrm * hh]
        su = L / uv_scale
        for i in range(4):
            j = (i + 1) % 4
            self.add_quad(c0[i], c0[j], c1[j], c1[i], [(0, 0), (1, 0), (1, su), (0, su)], mat)
        self.add_quad(c0[3], c0[2], c0[1], c0[0], [(0, 0), (1, 0), (1, 1), (0, 1)], mat)
        self.add_quad(c1[0], c1[1], c1[2], c1[3], [(0, 0), (1, 0), (1, 1), (0, 1)], mat)

    def add_cyl(self, p0, p1, r0, r1, segs, mat, cap_top=True, cap_bot=False, uv_scale=3.0, smooth=True):
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        L = d.length
        if L < 1e-4:
            return
        ax = d / L
        ref = Vector((0, 0, 1)) if abs(ax.z) < 0.92 else Vector((1, 0, 0))
        u = ax.cross(ref).normalized()
        v = ax.cross(u).normalized()
        ring0, ring1 = [], []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ca, sa = math.cos(a), math.sin(a)
            ring0.append(v0 + (u * ca + v * sa) * r0)
            ring1.append(v1 + (u * ca + v * sa) * r1)
        circ = max(0.5, 2.0 * math.pi * max(r0, r1)) / uv_scale
        sv = L / uv_scale
        for i in range(segs):
            j = (i + 1) % segs
            u0 = (i / segs) * circ
            u1 = ((i + 1) / segs) * circ
            self.add_quad(ring0[i], ring0[j], ring1[j], ring1[i], [(u0, 0), (u1, 0), (u1, sv), (u0, sv)], mat, smooth=smooth)
        if cap_top and r1 > 1e-4:
            for i in range(segs):
                j = (i + 1) % segs
                self.add_tri(v1, ring1[i], ring1[j], [(0.5, 0.5), (1, 0), (1, 1)], mat)
        if cap_bot and r0 > 1e-4:
            for i in range(segs):
                j = (i + 1) % segs
                self.add_tri(v0, ring0[j], ring0[i], [(0.5, 0.5), (1, 0), (1, 1)], mat)

    def add_sign_plate(self, center, normal, up, width, height, uv_rect, m_face, m_back, thick=0.10):
        """Add double-sided framed road/building sign plate with exact atlas UV rect (u0, v0, u1, v1)."""
        c = Vector(center)
        n = Vector(normal).normalized()
        u = Vector(up).normalized()
        r = u.cross(n).normalized()
        hw, hh = width * 0.5, height * 0.5
        u0, v0, u1, v1 = uv_rect
        fp = [
            c + n * thick - r * hw - u * hh,
            c + n * thick + r * hw - u * hh,
            c + n * thick + r * hw + u * hh,
            c + n * thick - r * hw + u * hh,
        ]
        bp = [p - n * thick for p in fp]
        self.add_quad(fp[0], fp[1], fp[2], fp[3], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], m_face)
        self.add_quad(bp[1], bp[0], bp[3], bp[2], [(0, 0), (1, 0), (1, 1), (0, 1)], m_back)
        for i in range(4):
            j = (i + 1) % 4
            self.add_quad(bp[i], bp[j], fp[j], fp[i], [(0, 0), (1, 0), (1, 1), (0, 1)], m_back)


def export_landmark_glb(ab, mats, obj_name, glb_stem, jpeg_q=76):
    """Save .blend and export glTF 2.0 GLB with baseline JPEG and 0 Draco."""
    os.makedirs(GLB_DIR, exist_ok=True)
    mesh = bpy.data.meshes.new(obj_name)
    ab.bm.to_mesh(mesh)
    ab.bm.free()
    for m in mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(obj_name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)

    blend_path = os.path.join(MODEL_DIR, f"{glb_stem}.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    glb_path = os.path.join(GLB_DIR, f"{glb_stem}.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        export_image_format="JPEG",
        export_image_quality=jpeg_q,
        export_draco_mesh_compression_enable=False,
        export_normals=True,
        export_texcoords=True,
        export_materials="EXPORT",
    )
    mb = os.path.getsize(glb_path) / (1024.0 * 1024.0)
    print(f"[EXPORT] {glb_stem:38s}: {tris:6d} tris | {len(mats):2d} mats | {mb:5.2f} MB -> {glb_path}")
    return tris, mb, glb_path
