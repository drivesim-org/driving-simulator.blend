#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Shared Blender 5.3.1 PolyHaven PBR material factory, 3D architectural geometry builders,
and DriveSim 3.0.0 glTF 2.0 (baseline JPEG, 0 Draco, 0 WebP, 0 SOF2, 0 Cyrillic) exporter
for the Ural & Western Siberia landmarks and regional authenticity style kit.
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector

BASE_DIR = "/home/user/Documents/driving-simulator.blend/models/eurasia_ural_siberia_v300"
TEX_DIR = os.path.join(BASE_DIR, "textures")
PH_DIR = os.path.join(TEX_DIR, "polyhaven")
GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks_eurasia/ru_ural_siberia"
os.makedirs(GLB_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _load_img(path, colorspace="sRGB"):
    img = bpy.data.images.load(path, check_existing=True)
    try:
        img.colorspace_settings.name = colorspace
    except Exception:
        pass
    return img


def make_ph_pbr_mat(name, asset_id, tint=None, rough_val=0.82, metal=0.0, normal_strength=0.75, use_rough_map=True):
    """Create a Principled BSDF material wired with authentic PolyHaven diffuse, normal, and roughness maps."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rough_val

    diff_path = os.path.join(PH_DIR, f"{asset_id}_diff.jpg")
    nor_path = os.path.join(PH_DIR, f"{asset_id}_nor.jpg")
    rough_path = os.path.join(PH_DIR, f"{asset_id}_rough.jpg")

    if os.path.isfile(diff_path):
        tex_d = nt.nodes.new("ShaderNodeTexImage")
        tex_d.image = _load_img(diff_path, "sRGB")
        if tint is not None:
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 1.0
            mix.inputs["B"].default_value = (tint[0], tint[1], tint[2], 1.0)
            nt.links.new(tex_d.outputs["Color"], mix.inputs["A"])
            nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        else:
            nt.links.new(tex_d.outputs["Color"], bsdf.inputs["Base Color"])
    elif tint is not None:
        bsdf.inputs["Base Color"].default_value = (tint[0], tint[1], tint[2], 1.0)

    if os.path.isfile(nor_path) and normal_strength > 0.0:
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = _load_img(nor_path, "Non-Color")
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = normal_strength
        nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    if use_rough_map and os.path.isfile(rough_path):
        tex_r = nt.nodes.new("ShaderNodeTexImage")
        tex_r.image = _load_img(rough_path, "Non-Color")
        nt.links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])

    return m


def make_atlas_mat(name, jpg_name, rough=0.48, metal=0.05, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = _load_img(os.path.join(TEX_DIR, jpg_name), "sRGB")
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if emit > 0.0 and "Emission Strength" in bsdf.inputs:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit
    return m


def make_solid_mat(name, rgba, rough=0.5, metal=0.0, emit_rgba=None, emit_strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emit_rgba is not None and emit_strength > 0.0 and "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = emit_rgba
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    return m


class ArchBuilder:
    """Clean bmesh builder (Z-up Blender coordinates; glTF exporter maps +Z -> +Y up)."""

    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")

    def add_quad(self, p0, p1, p2, p3, uvs, mat, smooth=False):
        vs = [self.bm.verts.new(Vector(p)) for p in (p0, p1, p2, p3)]
        try:
            f = self.bm.faces.new(vs)
        except ValueError:
            return
        f.material_index = mat
        f.smooth = smooth
        for lp, uv in zip(f.loops, uvs):
            lp[self.uv].uv = uv

    def add_tri(self, p0, p1, p2, uvs, mat, smooth=False):
        vs = [self.bm.verts.new(Vector(p)) for p in (p0, p1, p2)]
        try:
            f = self.bm.faces.new(vs)
        except ValueError:
            return
        f.material_index = mat
        f.smooth = smooth
        for lp, uv in zip(f.loops, uvs):
            lp[self.uv].uv = uv

    def add_box(self, x0, x1, y0, y1, z0, z1, m_wall, m_top=None, m_bot=None, uv_scale=3.0):
        if m_top is None:
            m_top = m_wall
        lx = max(0.01, abs(x1 - x0))
        ly = max(0.01, abs(y1 - y0))
        lz = max(0.01, abs(z1 - z0))
        sx, sy, sz = lx / uv_scale, ly / uv_scale, lz / uv_scale
        p000 = (x0, y0, z0); p100 = (x1, y0, z0); p110 = (x1, y1, z0); p010 = (x0, y1, z0)
        p001 = (x0, y0, z1); p101 = (x1, y0, z1); p111 = (x1, y1, z1); p011 = (x0, y1, z1)
        # -Y (front), +Y (back), +X (right), -X (left), +Z (top)
        self.add_quad(p000, p100, p101, p001, [(0, 0), (sx, 0), (sx, sz), (0, sz)], m_wall)
        self.add_quad(p110, p010, p011, p111, [(0, 0), (sx, 0), (sx, sz), (0, sz)], m_wall)
        self.add_quad(p100, p110, p111, p101, [(0, 0), (sy, 0), (sy, sz), (0, sz)], m_wall)
        self.add_quad(p010, p000, p001, p011, [(0, 0), (sy, 0), (sy, sz), (0, sz)], m_wall)
        self.add_quad(p001, p101, p111, p011, [(0, 0), (sx, 0), (sx, sy), (0, sy)], m_top)
        if m_bot is not None:
            self.add_quad(p010, p110, p100, p000, [(0, 0), (sx, 0), (sx, sy), (0, sy)], m_bot)

    def add_rot_box(self, cx, cy, z0, z1, hx, hy, yaw_deg, m_wall, m_top=None, uv_scale=3.0):
        if m_top is None:
            m_top = m_wall
        r = math.radians(yaw_deg)
        c, s = math.cos(r), math.sin(r)
        def pt(u, v, z):
            return (cx + u * c - v * s, cy + u * s + v * c, z)
        sx, sy, sz = (2 * hx) / uv_scale, (2 * hy) / uv_scale, max(0.01, abs(z1 - z0)) / uv_scale
        b = [pt(-hx, -hy, z0), pt(hx, -hy, z0), pt(hx, hy, z0), pt(-hx, hy, z0)]
        t = [pt(-hx, -hy, z1), pt(hx, -hy, z1), pt(hx, hy, z1), pt(-hx, hy, z1)]
        self.add_quad(b[0], b[1], t[1], t[0], [(0, 0), (sx, 0), (sx, sz), (0, sz)], m_wall)
        self.add_quad(b[2], b[3], t[3], t[2], [(0, 0), (sx, 0), (sx, sz), (0, sz)], m_wall)
        self.add_quad(b[1], b[2], t[2], t[1], [(0, 0), (sy, 0), (sy, sz), (0, sz)], m_wall)
        self.add_quad(b[3], b[0], t[0], t[3], [(0, 0), (sy, 0), (sy, sz), (0, sz)], m_wall)
        self.add_quad(t[0], t[1], t[2], t[3], [(0, 0), (sx, 0), (sx, sy), (0, sy)], m_top)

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
        sL = L / uv_scale
        for i in range(4):
            j = (i + 1) % 4
            self.add_quad(c0[i], c0[j], c1[j], c1[i], [(0, 0), (0.3, 0), (0.3, sL), (0, sL)], mat)
        self.add_quad(c0[3], c0[2], c0[1], c0[0], [(0, 0), (0.3, 0), (0.3, 0.3), (0, 0.3)], mat)
        self.add_quad(c1[0], c1[1], c1[2], c1[3], [(0, 0), (0.3, 0), (0.3, 0.3), (0, 0.3)], mat)

    def add_cyl(self, p0, p1, r0, r1, segs, mat_side, mat_cap=None, uv_scale=3.0, smooth=True, rx_scale=1.0, ry_scale=1.0):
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
            ca, sa = math.cos(a) * rx_scale, math.sin(a) * ry_scale
            ring0.append(v0 + (u * ca + v * sa) * r0)
            ring1.append(v1 + (u * ca + v * sa) * r1)
        circ = max(0.5, 2.0 * math.pi * max(r0, r1) * 0.5 * (rx_scale + ry_scale))
        u_rep = max(1.0, circ / uv_scale)
        v_rep = max(0.25, L / uv_scale)
        for i in range(segs):
            j = (i + 1) % segs
            u0 = (i / segs) * u_rep
            u1 = ((i + 1) / segs) * u_rep
            self.add_quad(ring0[i], ring0[j], ring1[j], ring1[i], [(u0, 0), (u1, 0), (u1, v_rep), (u0, v_rep)], mat_side, smooth=smooth)
        if mat_cap is not None and r1 > 1e-4:
            for i in range(segs):
                j = (i + 1) % segs
                a0 = 2.0 * math.pi * i / segs
                a1 = 2.0 * math.pi * j / segs
                self.add_tri(
                    v1, ring1[i], ring1[j],
                    [(0.5, 0.5), (0.5 + 0.5 * math.cos(a0), 0.5 + 0.5 * math.sin(a0)), (0.5 + 0.5 * math.cos(a1), 0.5 + 0.5 * math.sin(a1))],
                    mat_cap, smooth=False,
                )

    def add_lathe(self, base_pt, profile, segs, mat, uv_rect=(0.0, 1.0, 0.0, 1.0), uv_rep_u=2.0, uv_rep_v=1.0, smooth=True, phase=0.0):
        bp = Vector(base_pt)
        u_lo, u_hi, v_lo, v_hi = uv_rect
        rings = []
        z_min = min(p[1] for p in profile)
        z_max = max(p[1] for p in profile)
        z_span = max(0.01, z_max - z_min)
        for rad, dz in profile:
            if rad < 1e-4:
                v_pole = self.bm.verts.new(bp + Vector((0.0, 0.0, dz)))
                rings.append((rad, dz, [v_pole] * segs))
            else:
                verts = []
                for i in range(segs):
                    a = phase + 2.0 * math.pi * i / segs
                    verts.append(self.bm.verts.new(bp + Vector((rad * math.cos(a), rad * math.sin(a), dz))))
                rings.append((rad, dz, verts))
        for k in range(len(rings) - 1):
            r0, z0, v0s = rings[k]
            r1, z1, v1s = rings[k + 1]
            f0 = ((z0 - z_min) / z_span) * uv_rep_v
            f1 = ((z1 - z_min) / z_span) * uv_rep_v
            # Keep UV v strictly within [v_lo, v_hi] so atlas quadrants never bleed!
            f0 = max(0.0, min(1.0, f0))
            f1 = max(0.0, min(1.0, f1))
            tv0 = v_lo + (v_hi - v_lo) * f0
            tv1 = v_lo + (v_hi - v_lo) * f1
            for i in range(segs):
                j = (i + 1) % segs
                tu0 = u_lo + (u_hi - u_lo) * ((i / segs) * uv_rep_u % 1.0)
                tu1 = u_lo + (u_hi - u_lo) * ((((i + 1) / segs) * uv_rep_u) % 1.0)
                if tu1 <= tu0:
                    tu1 = u_hi
                try:
                    if r1 < 1e-4:
                        f = self.bm.faces.new((v0s[i], v0s[j], v1s[0]))
                        uvs = [(tu0, tv0), (tu1, tv0), (0.5 * (tu0 + tu1), tv1)]
                    elif r0 < 1e-4:
                        f = self.bm.faces.new((v0s[0], v1s[j], v1s[i]))
                        uvs = [(0.5 * (tu0 + tu1), tv0), (tu1, tv1), (tu0, tv1)]
                    else:
                        f = self.bm.faces.new((v0s[i], v0s[j], v1s[j], v1s[i]))
                        uvs = [(tu0, tv0), (tu1, tv0), (tu1, tv1), (tu0, tv1)]
                    f.material_index = mat
                    f.smooth = smooth
                    for lp, uv in zip(f.loops, uvs):
                        lp[self.uv].uv = uv
                except ValueError:
                    pass

    def add_atlas_panel(self, center, normal, up, width, height, uv_rect, mat_face, mat_back, thick=0.08):
        """Add a crisp double-sided framed sign or facade plate mapped cleanly to uv_rect=(u0, u1, v0, v1)."""
        c = Vector(center)
        n = Vector(normal).normalized()
        u = Vector(up).normalized()
        r = u.cross(n).normalized()
        hw, hh = width * 0.5, height * 0.5
        u0, u1, v0, v1 = uv_rect
        fp = [
            c + n * thick - r * hw - u * hh,
            c + n * thick + r * hw - u * hh,
            c + n * thick + r * hw + u * hh,
            c + n * thick - r * hw + u * hh,
        ]
        bp = [p - n * thick for p in fp]
        self.add_quad(fp[0], fp[1], fp[2], fp[3], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat_face)
        self.add_quad(bp[1], bp[0], bp[3], bp[2], [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)
        for i in range(4):
            j = (i + 1) % 4
            self.add_quad(bp[i], bp[j], fp[j], fp[i], [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)

    def add_onion_dome(self, center_xy, z_base, radius, height, mat_dome, mat_cross=None, uv_rect=(0.0, 1.0, 0.0, 1.0), segs=20, cross_h=3.2):
        """Sculpt an authentic Russian Orthodox onion cupola + gilded eight-pointed cross."""
        profile = [
            (radius * 0.66, 0.00 * height),
            (radius * 0.86, 0.14 * height),
            (radius * 1.00, 0.30 * height),
            (radius * 0.96, 0.48 * height),
            (radius * 0.78, 0.64 * height),
            (radius * 0.48, 0.78 * height),
            (radius * 0.22, 0.88 * height),
            (radius * 0.08, 0.95 * height),
            (0.0,           1.00 * height),
        ]
        self.add_lathe((center_xy[0], center_xy[1], z_base), profile, segs, mat_dome, uv_rect=uv_rect, uv_rep_u=3.0, uv_rep_v=1.0, smooth=True)
        if mat_cross is not None and cross_h > 0.2:
            cx, cy = center_xy
            zt = z_base + height
            # Orb apple under cross
            orb_r = max(0.16, radius * 0.14)
            self.add_lathe(
                (cx, cy, zt - 0.05),
                [(0.0, 0.0), (orb_r, orb_r * 0.7), (orb_r, orb_r * 1.3), (0.0, orb_r * 2.0)],
                12, mat_cross, smooth=True,
            )
            # Russian Orthodox 8-pointed cross (vertical stem + upper titulus + main crossbar + slanted footrest)
            z0 = zt + orb_r * 1.8
            w = max(0.08, cross_h * 0.045)
            self.add_beam((cx, cy, z0), (cx, cy, z0 + cross_h), w, w, mat_cross)
            # Top short bar
            self.add_beam((cx - cross_h * 0.18, cy, z0 + cross_h * 0.84), (cx + cross_h * 0.18, cy, z0 + cross_h * 0.84), w, w, mat_cross)
            # Main crossbar
            self.add_beam((cx - cross_h * 0.36, cy, z0 + cross_h * 0.62), (cx + cross_h * 0.36, cy, z0 + cross_h * 0.62), w * 1.1, w * 1.1, mat_cross)
            # Lower diagonal suppedaneum bar
            self.add_beam((cx - cross_h * 0.20, cy, z0 + cross_h * 0.22), (cx + cross_h * 0.20, cy, z0 + cross_h * 0.34), w * 0.95, w * 0.95, mat_cross)


def export_asset(ab, mats, obj_name, glb_stem, jpeg_q=80):
    mesh = bpy.data.meshes.new(obj_name)
    ab.bm.to_mesh(mesh)
    ab.bm.free()
    for m in mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(obj_name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)

    blend_path = os.path.join(BASE_DIR, f"{glb_stem}.blend")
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
    return tris, mb
