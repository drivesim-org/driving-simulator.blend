#!/usr/bin/env python3
"""
Shared Blender 5.3+ architectural geometry, PBR material factory, KVG transit hub
builder (exact 1:1 photo-verified cantilevered silver-post DFI + royal-blue HH monolith),
3D grooved tram rail builder, and GLB binary validator for Kassel Center Gaps (DriveSim 3.0.0).
"""
import os
import sys
import json
import math
import struct
import bpy
import bmesh
from mathutils import Vector, Matrix

MODELS_ROOT = "/home/user/Documents/driving-simulator.blend/models"
if MODELS_ROOT not in sys.path:
    sys.path.insert(0, MODELS_ROOT)

import kvg_dfi_helper as kdfi

BASE_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_center_gaps_v300"
TEX_DIR = os.path.join(BASE_DIR, "textures")
OUT_BLEND = os.path.join(BASE_DIR, "exports")
OUT_GAME = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
os.makedirs(OUT_BLEND, exist_ok=True)
os.makedirs(OUT_GAME, exist_ok=True)

Z_UP = Vector((0.0, 0.0, 1.0))


def uv_rect(x0, y0, x1, y1, W=1024, H=1024, pad=2.0):
    return ((x0 + pad) / W, 1.0 - (y1 - pad) / H, (x1 - pad) / W, 1.0 - (y0 + pad) / H)


AM_STERN_UV = {
    "dfi":           uv_rect(0, 0, 512, 384),
    "totem":         uv_rect(512, 0, 768, 512),
    "ticket":        uv_rect(768, 0, 1024, 512),
    "hdr_stop":      uv_rect(0, 384, 512, 512),
    "sternhaus":     uv_rect(0, 512, 512, 640),
    "stern_markt":   uv_rect(512, 512, 1024, 640),
    "urfa":          uv_rect(0, 640, 512, 768),
    "spielhalle":    uv_rect(512, 640, 1024, 768),
    "mode":          uv_rect(0, 768, 512, 896),
    "ernstings":     uv_rect(512, 768, 1024, 896),
    "tw812":         uv_rect(0, 896, 256, 1024),
    "w804":          uv_rect(256, 896, 512, 1024),
    "street_uk":     uv_rect(512, 896, 1024, 1024),
}

SCHEIDEMANN_UV = {
    "dfi":           uv_rect(0, 0, 512, 384),
    "totem":         uv_rect(512, 0, 768, 512),
    "ticket":        uv_rect(768, 0, 1024, 512),
    "hdr_stop":      uv_rect(0, 384, 512, 512),
    "hwk":           uv_rect(0, 512, 1024, 640),
    "signal_iduna":  uv_rect(0, 640, 512, 768),
    "volksbank":     uv_rect(512, 640, 1024, 768),
    "street_sp":     uv_rect(0, 768, 512, 896),
    "mosaics":       uv_rect(512, 768, 1024, 1024),
    "kurfuersten":   uv_rect(0, 896, 512, 1024),
}

LUTHER_STAENDE_UV = {
    "dfi_luther":    uv_rect(0, 0, 512, 384),
    "dfi_staende":   uv_rect(512, 0, 1024, 384),
    "totem_luther":  uv_rect(0, 384, 256, 768),
    "totem_staende": uv_rect(256, 384, 512, 768),
    "clock":         uv_rect(512, 384, 768, 640),
    "cross_banner":  uv_rect(768, 384, 1024, 896),
    "tympanum":      uv_rect(512, 640, 768, 896),
    "staendehaus":   uv_rect(0, 768, 512, 896),
    "hdr_luther":    uv_rect(0, 896, 512, 1024),
    "hdr_staende":   uv_rect(512, 896, 1024, 1024),
}

GRIMMWELT_UV = {
    "facade_sign":   uv_rect(0, 0, 1024, 512),
    "falada_banner": uv_rect(0, 512, 256, 1024),
    "foyer_interior":uv_rect(256, 512, 768, 1024),
    "wayfinding":    uv_rect(768, 512, 1024, 1024),
}


class TerrainRoadSampler:
    """Bilinear sampler for exact FSB terrain (`grid`) and FSB road surface (`surf`)."""

    def __init__(self, grid_path: str):
        with open(grid_path, "r", encoding="utf-8") as f:
            g = json.load(f)
        self.x0 = float(g["x0"])
        self.z0 = float(g["z0"])
        self.step = float(g["step"])
        self.nx = int(g["nx"])
        self.nz = int(g["nz"])
        self.hgt = g["grid"]
        self.surf = g["surf"]
        self.has_road = g["has_road"]

    def contains(self, wx: float, wz: float) -> bool:
        return (self.x0 <= wx <= self.x0 + (self.nx - 1) * self.step and
                self.z0 <= wz <= self.z0 + (self.nz - 1) * self.step)

    def _sample(self, arr, wx: float, wz: float) -> float:
        u = max(0.0, min(self.nx - 1.0001, (wx - self.x0) / self.step))
        v = max(0.0, min(self.nz - 1.0001, (wz - self.z0) / self.step))
        i0, j0 = int(u), int(v)
        fu, fv = u - i0, v - j0
        return (
            arr[j0][i0] * (1.0 - fu) * (1.0 - fv)
            + arr[j0][i0 + 1] * fu * (1.0 - fv)
            + arr[j0 + 1][i0] * (1.0 - fu) * fv
            + arr[j0 + 1][i0 + 1] * fu * fv
        )

    def height_at(self, wx: float, wz: float) -> float:
        return self._sample(self.hgt, wx, wz)

    def surface_at(self, wx: float, wz: float) -> float:
        return self._sample(self.surf, wx, wz)

    def is_road(self, wx: float, wz: float) -> bool:
        ix = max(0, min(self.nx - 1, int(round((wx - self.x0) / self.step))))
        iz = max(0, min(self.nz - 1, int(round((wz - self.z0) / self.step))))
        return bool(self.has_road[iz][ix])


class MultiSampler:
    """Routes queries to whichever TerrainRoadSampler covers (wx, wz)."""

    def __init__(self, samplers):
        self.samplers = list(samplers)

    def _pick(self, wx: float, wz: float):
        for s in self.samplers:
            if s.contains(wx, wz):
                return s
        # Fallback to nearest grid center
        best_s = self.samplers[0]
        best_d = 1e18
        for s in self.samplers:
            cx = s.x0 + 0.5 * (s.nx - 1) * s.step
            cz = s.z0 + 0.5 * (s.nz - 1) * s.step
            d = (wx - cx) ** 2 + (wz - cz) ** 2
            if d < best_d:
                best_d = d
                best_s = s
        return best_s

    def height_at(self, wx: float, wz: float) -> float:
        return self._pick(wx, wz).height_at(wx, wz)

    def surface_at(self, wx: float, wz: float) -> float:
        return self._pick(wx, wz).surface_at(wx, wz)

    def is_road(self, wx: float, wz: float) -> bool:
        return self._pick(wx, wz).is_road(wx, wz)


class LocalFrame:
    """
    Maps DriveSim world (wx, wy, wz) <-> Blender local (bx, by, bz) for a GLB anchored
    at (ax, az) where DriveSim places local (0,0,0) at (ax, tiles.heightAt(ax, az), az).
    With export_yup=True: Blender (bx, by, bz) -> glTF (bx, bz, -by) = (wx-ax, wy-ay, wz-az).
    """

    def __init__(self, ax: float, az: float, sampler):
        self.ax = float(ax)
        self.az = float(az)
        self.ay = float(sampler.height_at(ax, az))
        self.sampler = sampler

    def pt(self, wx: float, wz: float, wy: float) -> Vector:
        return Vector((wx - self.ax, -(wz - self.az), wy - self.ay))

    def terrain_pt(self, wx: float, wz: float, dy: float = 0.0) -> Vector:
        return self.pt(wx, wz, self.sampler.height_at(wx, wz) + dy)

    def surf_pt(self, wx: float, wz: float, dy: float = 0.0) -> Vector:
        return self.pt(wx, wz, self.sampler.surface_at(wx, wz) + dy)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _load_image_packed(path: str, colorspace: str = "sRGB"):
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = colorspace
    try:
        img.pack()
    except Exception:
        pass
    return img


def make_pbr_mat(name: str, diff_path: str, nor_path: str = None,
                 normal_str: float = 0.65, rough_val: float = 0.80,
                 metallic: float = 0.0, spec: float = 0.30,
                 emission_str: float = 0.0, alpha: float = 1.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = _load_image_packed(diff_path, "sRGB")
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    if nor_path and os.path.exists(nor_path):
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = _load_image_packed(nor_path, "Non-Color")
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = normal_str
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Roughness"].default_value = rough_val
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    if emission_str > 0.0 and "Emission Strength" in bsdf.inputs:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission_str
    if alpha < 0.999 and "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"
    return mat


def make_solid_mat(name: str, rgb, roughness: float = 0.65, metallic: float = 0.0,
                   spec: float = 0.35, emission_rgb=None, emission_str: float = 0.0,
                   alpha: float = 1.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    if emission_str > 0.0 and "Emission Strength" in bsdf.inputs:
        ec = emission_rgb if emission_rgb else rgb
        bsdf.inputs["Emission Color"].default_value = (ec[0], ec[1], ec[2], 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_str
    if alpha < 0.999 and "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"
    return mat


class MeshBuilder:
    """High-precision BMesh architectural mesh builder with per-face UV & smooth control."""

    def __init__(self):
        self.bm = bmesh.new()
        self.uv_layer = self.bm.loops.layers.uv.new("UVMap")

    def add_poly(self, pts, uvs, mat_id: int, smooth: bool = False):
        if len(pts) < 3:
            return None
        verts = [self.bm.verts.new(p) for p in pts]
        try:
            f = self.bm.faces.new(verts)
        except ValueError:
            return None
        f.material_index = mat_id
        f.smooth = smooth
        for lp, uv in zip(f.loops, uvs):
            lp[self.uv_layer].uv = uv
        return f

    def add_quad(self, p0, p1, p2, p3, uvs, mat_id: int, smooth: bool = False):
        return self.add_poly((p0, p1, p2, p3), uvs, mat_id, smooth=smooth)

    def add_box(self, center: Vector, size: Vector, yaw: float, mat_id: int,
                uv_scale: float = 3.0, pitch: float = 0.0, roll: float = 0.0):
        hx, hy, hz = size.x * 0.5, size.y * 0.5, size.z * 0.5
        rot = Matrix.Rotation(yaw, 3, "Z") @ Matrix.Rotation(pitch, 3, "X") @ Matrix.Rotation(roll, 3, "Y")

        def c(x, y, z):
            return center + rot @ Vector((x, y, z))

        p = [
            c(-hx, -hy, -hz), c(+hx, -hy, -hz), c(+hx, +hy, -hz), c(-hx, +hy, -hz),
            c(-hx, -hy, +hz), c(+hx, -hy, +hz), c(+hx, +hy, +hz), c(-hx, +hy, +hz),
        ]
        sx, sy, sz = size.x / uv_scale, size.y / uv_scale, size.z / uv_scale
        self.add_quad(p[0], p[1], p[5], p[4], [(0, 0), (sx, 0), (sx, sz), (0, sz)], mat_id)
        self.add_quad(p[2], p[3], p[7], p[6], [(0, 0), (sx, 0), (sx, sz), (0, sz)], mat_id)
        self.add_quad(p[1], p[2], p[6], p[5], [(0, 0), (sy, 0), (sy, sz), (0, sz)], mat_id)
        self.add_quad(p[3], p[0], p[4], p[7], [(0, 0), (sy, 0), (sy, sz), (0, sz)], mat_id)
        self.add_quad(p[4], p[5], p[6], p[7], [(0, 0), (sx, 0), (sx, sy), (0, sy)], mat_id)
        self.add_quad(p[3], p[2], p[1], p[0], [(0, 0), (sx, 0), (sx, sy), (0, sy)], mat_id)

    def add_cyl(self, p0: Vector, p1: Vector, r0: float, r1: float, segs: int,
                mat_id: int, cap0: bool = True, cap1: bool = True, smooth: bool = True):
        axis = p1 - p0
        L = axis.length
        if L < 1e-5:
            return
        ez = axis / L
        ref = Vector((1.0, 0.0, 0.0)) if abs(ez.x) < 0.9 else Vector((0.0, 1.0, 0.0))
        ex = ez.cross(ref).normalized()
        ey = ez.cross(ex).normalized()
        ring0, ring1 = [], []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            d = ex * math.cos(a) + ey * math.sin(a)
            ring0.append(p0 + d * r0)
            ring1.append(p1 + d * r1)
        for i in range(segs):
            ni = (i + 1) % segs
            u0, u1 = i / segs, (i + 1) / segs
            self.add_quad(ring0[i], ring0[ni], ring1[ni], ring1[i],
                          [(u0, 0.0), (u1, 0.0), (u1, L * 0.4), (u0, L * 0.4)], mat_id, smooth=smooth)
        if cap0 and r0 > 1e-4:
            self.add_poly(list(reversed(ring0)), [(0.5, 0.5)] * segs, mat_id, smooth=False)
        if cap1 and r1 > 1e-4:
            self.add_poly(ring1, [(0.5, 0.5)] * segs, mat_id, smooth=False)

    def add_uv_sphere(self, center: Vector, rx: float, ry: float, rz: float,
                      yaw: float, mat_id: int, rings: int = 8, segs: int = 12, smooth: bool = True):
        rot = Matrix.Rotation(yaw, 3, "Z")
        grid = []
        for ri in range(rings + 1):
            phi = math.pi * ri / rings
            sp, cp = math.sin(phi), math.cos(phi)
            row = []
            for si in range(segs):
                th = 2.0 * math.pi * si / segs
                v = Vector((rx * sp * math.cos(th), ry * sp * math.sin(th), rz * cp))
                row.append(center + rot @ v)
            grid.append(row)
        for ri in range(rings):
            for si in range(segs):
                nsi = (si + 1) % segs
                p00, p01 = grid[ri][si], grid[ri][nsi]
                p11, p10 = grid[ri + 1][nsi], grid[ri + 1][si]
                if ri == 0:
                    self.add_poly((p00, p10, p11), [(0, 0), (0, 1), (1, 1)], mat_id, smooth=smooth)
                elif ri == rings - 1:
                    self.add_poly((p00, p10, p01), [(0, 0), (0, 1), (1, 0)], mat_id, smooth=smooth)
                else:
                    self.add_quad(p00, p10, p11, p01, [(0, 0), (0, 1), (1, 1), (1, 0)], mat_id, smooth=smooth)

    def add_sign_panel(self, center: Vector, face_dir: Vector, w: float, h: float,
                       uv_r, mat_atlas: int, mat_back: int, depth: float = 0.08,
                       double_sided: bool = False):
        fn = face_dir.normalized()
        rv = Z_UP.cross(fn)
        if rv.length < 1e-4:
            rv = Vector((1.0, 0.0, 0.0))
        rv.normalize()
        u0, v0, u1, v1 = uv_r
        hw, hh, hd = w * 0.5, h * 0.5, depth * 0.5

        def _face(fd, rvec, mid, use_uv):
            c = center + fd * hd
            p0 = c - rvec * hw - Z_UP * hh
            p1 = c + rvec * hw - Z_UP * hh
            p2 = c + rvec * hw + Z_UP * hh
            p3 = c - rvec * hw + Z_UP * hh
            uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)] if use_uv else [(0, 0), (1, 0), (1, 1), (0, 1)]
            self.add_quad(p0, p1, p2, p3, uvs, mid)

        _face(fn, rv, mat_atlas, True)
        _face(-fn, -rv, mat_atlas if double_sided else mat_back, double_sided)
        for sr in (-1.0, 1.0):
            ec = center + rv * (sr * hw)
            p0, p1 = ec - fn * hd - Z_UP * hh, ec + fn * hd - Z_UP * hh
            p2, p3 = ec + fn * hd + Z_UP * hh, ec - fn * hd + Z_UP * hh
            if sr > 0:
                self.add_quad(p1, p0, p3, p2, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)
            else:
                self.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)
        for su in (-1.0, 1.0):
            ec = center + Z_UP * (su * hh)
            p0, p1 = ec - rv * hw - fn * hd, ec + rv * hw - fn * hd
            p2, p3 = ec + rv * hw + fn * hd, ec - rv * hw + fn * hd
            if su > 0:
                self.add_quad(p3, p2, p1, p0, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)
            else:
                self.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)

    def add_hip_roof(self, base: Vector, u: Vector, v: Vector, L: float, W: float,
                     z0: float, z1: float, mat_id: int, ridge_ratio: float = 0.68, uv_s: float = 3.2):
        hl, hw = L * 0.5, W * 0.5
        rl = max(0.25, hl * ridge_ratio) if L >= W else 0.0
        rw = max(0.25, hw * ridge_ratio) if W > L else 0.0

        def p(lu, lv, lz):
            return base + u * lu + v * lv + Z_UP * lz

        slope_h = math.hypot(hw if L >= W else hl, z1 - z0)
        if L >= W:
            self.add_quad(p(-hl, -hw, z0), p(+hl, -hw, z0), p(+rl, 0, z1), p(-rl, 0, z1),
                          [(0, 0), (L / uv_s, 0), ((hl + rl) / uv_s, slope_h / uv_s), ((hl - rl) / uv_s, slope_h / uv_s)], mat_id)
            self.add_quad(p(+hl, +hw, z0), p(-hl, +hw, z0), p(-rl, 0, z1), p(+rl, 0, z1),
                          [(0, 0), (L / uv_s, 0), ((hl + rl) / uv_s, slope_h / uv_s), ((hl - rl) / uv_s, slope_h / uv_s)], mat_id)
            self.add_poly((p(-hl, +hw, z0), p(-hl, -hw, z0), p(-rl, 0, z1)),
                          [(0, 0), (W / uv_s, 0), (hw / uv_s, slope_h / uv_s)], mat_id)
            self.add_poly((p(+hl, -hw, z0), p(+hl, +hw, z0), p(+rl, 0, z1)),
                          [(0, 0), (W / uv_s, 0), (hw / uv_s, slope_h / uv_s)], mat_id)
        else:
            self.add_quad(p(-hl, +hw, z0), p(-hl, -hw, z0), p(0, -rw, z1), p(0, +rw, z1),
                          [(0, 0), (W / uv_s, 0), ((hw + rw) / uv_s, slope_h / uv_s), ((hw - rw) / uv_s, slope_h / uv_s)], mat_id)
            self.add_quad(p(+hl, -hw, z0), p(+hl, +hw, z0), p(0, +rw, z1), p(0, -rw, z1),
                          [(0, 0), (W / uv_s, 0), ((hw + rw) / uv_s, slope_h / uv_s), ((hw - rw) / uv_s, slope_h / uv_s)], mat_id)
            self.add_poly((p(-hl, -hw, z0), p(+hl, -hw, z0), p(0, -rw, z1)),
                          [(0, 0), (L / uv_s, 0), (hl / uv_s, slope_h / uv_s)], mat_id)
            self.add_poly((p(+hl, +hw, z0), p(-hl, +hw, z0), p(0, +rw, z1)),
                          [(0, 0), (L / uv_s, 0), (hl / uv_s, slope_h / uv_s)], mat_id)


def add_terrain_grid_patch(mb: MeshBuilder, fr: LocalFrame, samp,
                           cx_w: float, cz_w: float, u_vec: Vector, v_vec: Vector,
                           L: float, W: float, nx: int, ny: int, mat_id: int,
                           dy: float = 0.05, uv_scale: float = 3.5, skirt: float = 0.45,
                           use_surf: bool = False):
    """Conformal terrain-hugging paved or lawn patch with deep perimeter skirt (ZERO floating edges!)."""
    grid = []
    for j in range(ny + 1):
        lv = -W * 0.5 + W * j / ny
        row = []
        for i in range(nx + 1):
            lu = -L * 0.5 + L * i / nx
            wx = cx_w + lu * u_vec.x + lv * v_vec.x
            wz = cz_w - (lu * u_vec.y + lv * v_vec.y)
            wy = (samp.surface_at(wx, wz) if use_surf else samp.height_at(wx, wz)) + dy
            row.append((fr.pt(wx, wz, wy), lu / uv_scale, lv / uv_scale))
        grid.append(row)
    for j in range(ny):
        for i in range(nx):
            p00, u00, v00 = grid[j][i]
            p10, u10, v10 = grid[j][i + 1]
            p11, u11, v11 = grid[j + 1][i + 1]
            p01, u01, v01 = grid[j + 1][i]
            mb.add_quad(p00, p10, p11, p01, [(u00, v00), (u10, v10), (u11, v11), (u01, v01)], mat_id)
    if skirt > 0.0:
        edges = []
        for i in range(nx):
            edges.append((grid[0][i][0], grid[0][i + 1][0]))
            edges.append((grid[ny][i + 1][0], grid[ny][i][0]))
        for j in range(ny):
            edges.append((grid[j + 1][0][0], grid[j][0][0]))
            edges.append((grid[j][nx][0], grid[j + 1][nx][0]))
        for a, b in edges:
            mb.add_quad(a - Z_UP * skirt, b - Z_UP * skirt, b, a,
                        [(0, 0), (1, 0), (1, 0.3), (0, 0.3)], mat_id)


def add_grooved_tram_track(mb: MeshBuilder, fr: LocalFrame, pts_3d, M: dict,
                           bed_mat: int, bed_half_w: float = 1.22, add_bed: bool = True):
    """Exact 1:1 3D grooved tram rails (Rillenschienen, 1.435 m gauge) locked +-0.000 m to rails.json.gz!"""
    if len(pts_3d) < 2:
        return
    bpts = [fr.pt(p[0], p[2], p[1]) for p in pts_3d]
    n = len(bpts)
    rights = []
    cum_s = [0.0]
    for i in range(n):
        if i > 0:
            cum_s.append(cum_s[-1] + (bpts[i] - bpts[i - 1]).length)
        if i == 0:
            t = bpts[1] - bpts[0]
        elif i == n - 1:
            t = bpts[-1] - bpts[-2]
        else:
            t = bpts[i + 1] - bpts[i - 1]
        t.z = 0.0
        if t.length < 1e-6:
            t = Vector((1.0, 0.0, 0.0))
        t.normalize()
        rights.append(Vector((t.y, -t.x, 0.0)))

    def add_ribbon(off_l, off_r, dz_l, dz_r, mat_id, uv_w=1.0, uv_len=2.2):
        for i in range(n - 1):
            p0, p1 = bpts[i], bpts[i + 1]
            r0, r1 = rights[i], rights[i + 1]
            a0 = p0 + r0 * off_l + Z_UP * dz_l
            b0 = p0 + r0 * off_r + Z_UP * dz_r
            b1 = p1 + r1 * off_r + Z_UP * dz_r
            a1 = p1 + r1 * off_l + Z_UP * dz_l
            s0, s1 = cum_s[i] / uv_len, cum_s[i + 1] / uv_len
            mb.add_quad(a0, b0, b1, a1, [(0.0, s0), (uv_w, s0), (uv_w, s1), (0.0, s1)], mat_id)

    if add_bed:
        add_ribbon(-bed_half_w, +bed_half_w, -0.010, -0.010, bed_mat, uv_w=bed_half_w * 0.9, uv_len=2.2)

    # Standard 1.435 m gauge: running heads at +-0.7175 m, inner recessed dark flangeway groove + guard lip
    add_ribbon(+0.618, +0.646, +0.005, +0.005, M["rail_steel"], 0.2, 2.0)
    add_ribbon(+0.646, +0.690, -0.008, -0.008, M["rail_groove"], 0.2, 2.0)
    add_ribbon(+0.690, +0.746, +0.010, +0.010, M["rail_steel"], 0.2, 2.0)
    add_ribbon(-0.746, -0.690, +0.010, +0.010, M["rail_steel"], 0.2, 2.0)
    add_ribbon(-0.690, -0.646, -0.008, -0.008, M["rail_groove"], 0.2, 2.0)
    add_ribbon(-0.646, -0.618, +0.005, +0.005, M["rail_steel"], 0.2, 2.0)


def add_kvg_platform_from_poly(mb: MeshBuilder, fr: LocalFrame, samp, poly_xz, M: dict,
                               h_above: float = 0.20, max_w: float = 4.2, min_w: float = 2.4):
    """Build sloped raised granite KVG platform from stops.json.gz polygon with white tactile strips."""
    if not poly_xz or len(poly_xz) < 3:
        return None, None, None, 0.0, 0.0
    cx = sum(p[0] for p in poly_xz) / len(poly_xz)
    cz = sum(p[1] for p in poly_xz) / len(poly_xz)
    best_l, best_dir = 0.0, Vector((1.0, 0.0, 0.0))
    for i in range(len(poly_xz)):
        a, b = poly_xz[i], poly_xz[(i + 1) % len(poly_xz)]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L > best_l:
            best_l = L
            best_dir = Vector((dx / L, -dz / L, 0.0))
    perp = Vector((-best_dir.y, best_dir.x, 0.0))

    us = [(p[0] - cx) * best_dir.x + (-(p[1] - cz)) * best_dir.y for p in poly_xz]
    vs = [(p[0] - cx) * perp.x + (-(p[1] - cz)) * perp.y for p in poly_xz]
    u0, u1 = min(us), max(us)
    v0, v1 = min(vs), max(vs)
    pl_L = max(14.0, min(68.0, u1 - u0))
    pl_W = max(min_w, min(max_w, v1 - v0))
    u_mid = 0.5 * (u0 + u1)
    v_mid = 0.5 * (v0 + v1)
    wcx = cx + u_mid * best_dir.x + v_mid * perp.x
    wcz = cz - (u_mid * best_dir.y + v_mid * perp.y)

    n_seg = max(6, int(pl_L / 4.0))
    rows = []
    for k in range(n_seg + 1):
        lu = -pl_L * 0.5 + pl_L * k / n_seg
        end_d = min(k * (pl_L / n_seg), (n_seg - k) * (pl_L / n_seg))
        ramp_h = h_above * min(1.0, end_d / 2.2)
        wx_m = wcx + lu * best_dir.x
        wz_m = wcz - lu * best_dir.y
        wy_base = samp.surface_at(wx_m, wz_m)
        p_l = fr.pt(wx_m - perp.x * pl_W * 0.5, wz_m + perp.y * pl_W * 0.5, wy_base + ramp_h)
        p_r = fr.pt(wx_m + perp.x * pl_W * 0.5, wz_m - perp.y * pl_W * 0.5, wy_base + ramp_h)
        rows.append((p_l, p_r, lu))

    for k in range(n_seg):
        l0, r0, s0 = rows[k]
        l1, r1, s1 = rows[k + 1]
        mb.add_quad(l0, r0, r1, l1, [(0, s0 / 3.0), (pl_W / 3.0, s0 / 3.0), (pl_W / 3.0, s1 / 3.0), (0, s1 / 3.0)],
                    M["plaza_granite"])
        # White tactile warning strips along both boarding edges
        tl0 = l0.lerp(r0, 0.14); tl1 = l1.lerp(r1, 0.14)
        tl0b = l0.lerp(r0, 0.27); tl1b = l1.lerp(r1, 0.27)
        mb.add_quad(tl0 + Z_UP * 0.012, tl0b + Z_UP * 0.012, tl1b + Z_UP * 0.012, tl1 + Z_UP * 0.012,
                    [(0, s0), (1, s0), (1, s1), (0, s1)], M["tactile_white"])
        tr0 = r0.lerp(l0, 0.14); tr1 = r1.lerp(l1, 0.14)
        tr0b = r0.lerp(l0, 0.27); tr1b = r1.lerp(l1, 0.27)
        mb.add_quad(tr0b + Z_UP * 0.012, tr0 + Z_UP * 0.012, tr1 + Z_UP * 0.012, tr1b + Z_UP * 0.012,
                    [(0, s0), (1, s0), (1, s1), (0, s1)], M["tactile_white"])
        mb.add_quad(l0 - Z_UP * 0.45, l1 - Z_UP * 0.45, l1, l0, [(0, 0), (1, 0), (1, 0.3), (0, 0.3)], M["curb_granite"])
        mb.add_quad(r1 - Z_UP * 0.45, r0 - Z_UP * 0.45, r0, r1, [(0, 0), (1, 0), (1, 0.3), (0, 0.3)], M["curb_granite"])

    mid_y = samp.surface_at(wcx, wcz) + h_above
    return fr.pt(wcx, wcz, mid_y), best_dir, perp, pl_L, pl_W


def add_kvg_stop_furniture(mb: MeshBuilder, ctr: Vector, along: Vector, toward_track: Vector,
                           M: dict, uv_dfi, uv_totem, uv_hdr, uv_ticket=None,
                           add_shelter: bool = True, add_dfi: bool = True,
                           add_totem: bool = True, add_ticket: bool = True,
                           add_guardrail: bool = True, sh_len: float = 5.4,
                           dfi_off: float = 6.2, totem_off: float = -6.2):
    """
    Place 1:1 photo-verified KVG stop furniture on a platform:
      - Dark anthracite/glass shelter with blue stop-name header & wooden bench
      - Exact cantilevered silver-post flag-mounted KVG DFI facing ALONG platform (+/-along!)
      - Exact tall royal-blue KVG 'HH' monolith totem facing ALONG platform (+/-along!)
      - Optional NVV ticket vending machine & roadside dark-metal guardrail U-loops!
    """
    u = Vector((along.x, along.y, 0.0)).normalized()
    t = Vector((toward_track.x, toward_track.y, 0.0))
    t = (t - u * t.dot(u)).normalized()
    yaw = math.atan2(u.y, u.x)

    if add_shelter:
        # Back wall sits away from tracks (-t * 0.72)
        sc = ctr - t * 0.35
        # Roof canopy (cantilevered slightly toward track)
        mb.add_box(sc + t * 0.15 + Z_UP * 2.52, Vector((sh_len + 0.35, 1.85, 0.14)), yaw, M["anthracite"], 1.8)
        # Blue header stop-name board along front roof fascia
        mb.add_sign_panel(sc + t * 1.09 + Z_UP * 2.52, t, sh_len * 0.78, 0.22, uv_hdr,
                          M["atlas"], M["kvg_blue"], depth=0.05)
        # Structural corner & mid dark-steel posts
        for sx in (-sh_len * 0.48, 0.0, +sh_len * 0.48):
            p_b = sc + u * sx - t * 0.66
            mb.add_box(p_b + Z_UP * 1.24, Vector((0.09, 0.09, 2.52)), yaw, M["anthracite"], 1.0)
        # Rear tempered glass panes & windbreak side walls
        mb.add_box(sc - t * 0.66 + Z_UP * 1.28, Vector((sh_len - 0.14, 0.04, 2.18)), yaw, M["glass_shelter"], 1.5)
        for sx in (-sh_len * 0.48, +sh_len * 0.48):
            mb.add_box(sc + u * sx + t * 0.04 + Z_UP * 1.28, Vector((0.04, 1.38, 2.18)), yaw, M["glass_shelter"], 1.5)
        # Warm wooden slatted waiting bench inside shelter
        mb.add_box(sc - t * 0.38 + Z_UP * 0.46, Vector((sh_len * 0.62, 0.42, 0.07)), yaw, M["wood_bench"], 1.2)
        for bx in (-sh_len * 0.24, +sh_len * 0.24):
            mb.add_box(sc + u * bx - t * 0.38 + Z_UP * 0.23, Vector((0.07, 0.38, 0.46)), yaw, M["anthracite"], 1.0)

    if add_dfi:
        # Exact 1:1 photo-verified KVG cantilevered silver-post flag-mounted DFI facing ALONG platform (+/-u)!
        dfi_pos = ctr + u * dfi_off - t * 0.68
        kdfi.add_kvg_dfi_pole(
            mb, dfi_pos, u, t,
            lambda c, fd, w, h, th: mb.add_sign_panel(c, fd, w, h, uv_dfi, M["atlas_lit"], M["kvg_blue"], th, double_sided=True),
            mat_silver=M["galv_pole"], mat_dark=M["anthracite"], mat_blue=M["kvg_blue"],
            mat_yellow=M["kvg_yellow"], mat_white=M["tactile_white"],
            mat_green=M["kvg_green"], mat_red=M["kvg_red"],
            cab_w=1.08, cab_h=0.88, cab_d=0.14, post_h=3.40, full_face=True,
        )

    if add_totem:
        # Exact 1:1 photo-verified royal-blue KVG 'HH' monolith totem facing ALONG platform (+/-u)!
        tot_pos = ctr + u * totem_off - t * 0.52
        kdfi.add_kvg_hh_monolith(
            mb, tot_pos, u,
            lambda c, fd, w, h, th: mb.add_sign_panel(c, fd, w, h, uv_totem, M["atlas"], M["kvg_blue"], th, double_sided=True),
            mat_blue=M["kvg_blue"], mat_dark=M["anthracite"],
            mat_yellow=M["kvg_yellow"], mat_white=M["tactile_white"], mat_green=M["kvg_green"],
        )

    if add_ticket and uv_ticket is not None:
        tk_pos = ctr + u * (totem_off * 0.62) - t * 0.64
        mb.add_box(tk_pos + Z_UP * 0.92, Vector((0.76, 0.56, 1.84)), yaw, M["anthracite"], 1.2)
        mb.add_sign_panel(tk_pos + t * 0.30 + Z_UP * 0.96, t, 0.68, 1.56, uv_ticket,
                          M["atlas_lit"], M["anthracite"], depth=0.04)

    if add_guardrail:
        # Dark tubular U-loop pedestrian guardrails along roadside back edge (-t * 1.15, ref Am Stern photo!)
        for gi in range(-10, 12, 2):
            if abs(gi) < 4:
                continue
            p0 = ctr + u * float(gi) - t * 1.12
            p1 = ctr + u * float(gi + 1.55) - t * 1.12
            mb.add_cyl(p0, p0 + Z_UP * 0.94, 0.028, 0.028, 6, M["anthracite"])
            mb.add_cyl(p1, p1 + Z_UP * 0.94, 0.028, 0.028, 6, M["anthracite"])
            mb.add_cyl(p0 + Z_UP * 0.92, p1 + Z_UP * 0.92, 0.030, 0.030, 6, M["anthracite"])


def add_kassel_1950s_block(mb: MeshBuilder, base: Vector, L: float, W: float, yaw: float,
                           n_floors: int, wall_mat: int, roof_mat: int, M: dict,
                           pitched_roof: bool = True, front_side: float = +1.0,
                           canopy_mat: int = None, sign_uv=None, sign_w: float = 6.5,
                           sign_h: float = 1.25, penthouse: bool = False,
                           has_balconies: bool = False):
    """
    Build an authentic post-war 1950s Kassel urban commercial/residential building
    with deep -3.8 m skirt, recessed dark-glass storefronts, 3D window reveals,
    stone sills, cornice, hipped tile/slate roof or flat parapet, and optional shop signage.
    """
    u = Vector((math.cos(yaw), math.sin(yaw), 0.0))
    v = Vector((-math.sin(yaw), math.cos(yaw), 0.0))
    gf_h = 4.0
    fl_h = 3.15
    eave_h = gf_h + max(1, n_floors - 1) * fl_h
    hl, hw = L * 0.5, W * 0.5

    # 1. Deep subterranean plinth skirt (-3.8 .. +0.35 m) -> ZERO floating edges on sloped streets!
    mb.add_box(base - Z_UP * 1.72, Vector((L + 0.16, W + 0.16, 4.15)), yaw, M["curb_granite"], 3.0)
    # 2. Recessed dark glass window core (true 0.24 m deep 3D window reveals on all facades!)
    mb.add_box(base + Z_UP * (0.5 * eave_h), Vector((L - 0.44, W - 0.44, eave_h - 0.10)), yaw, M["glass_dark"], 3.0)
    # 3. Warm ground-floor retail interior backing glow along front side
    fn = v * front_side
    mb.add_box(base + fn * (hw - 0.28) + Z_UP * (gf_h * 0.46),
               Vector((L - 1.2, 0.10, gf_h - 0.65)), yaw, M["shop_warm"], 2.5)

    # 4. Vertical structural piers across front & rear facades + end walls
    n_bays = max(3, int(round(L / 3.1)))
    bw = L / n_bays
    for bi in range(n_bays + 1):
        lu = -hl + bi * bw
        pier_w = 0.85 if (bi == 0 or bi == n_bays) else 0.72
        for sgn in (-1.0, 1.0):
            mb.add_box(base + u * lu + v * (sgn * (hw - 0.14)) + Z_UP * (0.5 * eave_h),
                       Vector((pier_w, 0.30, eave_h)), yaw, wall_mat, 3.2)
    # End flank walls (with recessed vertical window bays)
    n_sb = max(2, int(round(W / 3.4)))
    sbw = W / n_sb
    for si in range(n_sb + 1):
        lv = -hw + si * sbw
        pw = 0.90 if (si == 0 or si == n_sb) else 0.76
        for su in (-1.0, 1.0):
            mb.add_box(base + u * (su * (hl - 0.14)) + v * lv + Z_UP * (0.5 * eave_h),
                       Vector((0.30, pw, eave_h)), yaw, wall_mat, 3.2)

    # 5. Horizontal floor spandrel bands & crisp projecting stone sills on all 4 sides
    # Ground-floor header spandrel
    for sgn in (-1.0, 1.0):
        mb.add_box(base + v * (sgn * (hw - 0.14)) + Z_UP * (gf_h + 0.18),
                   Vector((L + 0.04, 0.32, 0.95)), yaw, wall_mat, 3.2)
    for su in (-1.0, 1.0):
        mb.add_box(base + u * (su * (hl - 0.14)) + Z_UP * (gf_h + 0.18),
                   Vector((0.32, W + 0.04, 0.95)), yaw, wall_mat, 3.2)
    for fl in range(1, n_floors):
        fz = gf_h + (fl - 1) * fl_h
        for sgn in (-1.0, 1.0):
            mb.add_box(base + v * (sgn * (hw - 0.14)) + Z_UP * (fz + fl_h - 0.38),
                       Vector((L + 0.04, 0.32, 1.08)), yaw, wall_mat, 3.2)
            mb.add_box(base + v * (sgn * (hw + 0.04)) + Z_UP * (fz + 0.56),
                       Vector((L - 0.4, 0.16, 0.11)), yaw, M["tactile_white"], 2.4)
        for su in (-1.0, 1.0):
            mb.add_box(base + u * (su * (hl - 0.14)) + Z_UP * (fz + fl_h - 0.38),
                       Vector((0.32, W + 0.04, 1.08)), yaw, wall_mat, 3.2)
        if has_balconies and fl in (2, 3) and L >= 14.0:
            for bu_off in (-L * 0.24, +L * 0.24):
                bc = base + u * bu_off + fn * (hw + 0.55) + Z_UP * (fz + 0.12)
                mb.add_box(bc, Vector((3.2, 1.15, 0.16)), yaw, M["tactile_white"], 1.5)
                mb.add_box(bc + fn * 0.52 + Z_UP * 0.52, Vector((3.2, 0.06, 0.92)), yaw, M["anthracite"], 1.5)

    # 6. Cantilevered ground-floor retail canopy + optional illuminated shop fascia sign!
    c_mat = canopy_mat if canopy_mat is not None else M["anthracite"]
    mb.add_box(base + fn * (hw + 0.65) + Z_UP * (gf_h - 0.28),
               Vector((L - 0.6, 1.35, 0.20)), yaw, c_mat, 2.0)
    if sign_uv is not None and "atlas" in M:
        mb.add_sign_panel(
            base + fn * (hw + 0.24) + Z_UP * (gf_h + 0.48), fn,
            min(sign_w, L - 1.6), sign_h, sign_uv, M["atlas"], M["anthracite"], depth=0.10,
        )

    # 7. Crown cornice + roof (pitched hipped clay/slate roof OR sleek 1950s floating flat roof + penthouse!)
    mb.add_box(base + Z_UP * (eave_h + 0.14), Vector((L + 0.48, W + 0.48, 0.30)), yaw, M["tactile_white"], 2.6)
    if pitched_roof:
        ridge_h = eave_h + min(4.8, max(2.6, min(L, W) * 0.24))
        mb.add_hip_roof(base, u, v, L + 0.55, W + 0.55, eave_h + 0.24, ridge_h, roof_mat, ridge_ratio=0.72, uv_s=3.4)
    else:
        mb.add_box(base + Z_UP * (eave_h + 0.42), Vector((L + 0.20, W + 0.20, 0.36)), yaw, M["curb_granite"], 3.0)
        mb.add_box(base + Z_UP * (eave_h + 0.30), Vector((L - 0.4, W - 0.4, 0.12)), yaw, roof_mat, 3.6)
        if penthouse and L >= 14.0 and W >= 10.0:
            mb.add_box(base + Z_UP * (eave_h + 1.65), Vector((L * 0.72, W * 0.64, 2.55)), yaw, M["glass_dark"], 2.5)
            mb.add_box(base + Z_UP * (eave_h + 3.02), Vector((L * 0.78, W * 0.70, 0.26)), yaw, M["tactile_white"], 2.5)


def build_base_materials(prefix: str, atlas_file: str):
    """Build shared calibrated PolyHaven PBR & transit material dictionary for a hub GLB."""
    mats = []
    M = {}

    def reg(k, m):
        M[k] = len(mats)
        mats.append(m)

    # Solid calibrated PBR materials (linear RGB for Blender Principled BSDF!)
    reg("curb_granite",   make_solid_mat(f"{prefix}_CurbGranite", (0.24, 0.25, 0.26), roughness=0.78, spec=0.22))
    reg("tactile_white",  make_solid_mat(f"{prefix}_TactileWhite", (0.68, 0.68, 0.66), roughness=0.72, spec=0.22))
    reg("rail_steel",     make_solid_mat(f"{prefix}_RailSteel", (0.46, 0.48, 0.50), roughness=0.24, metallic=0.90, spec=0.68))
    reg("rail_groove",    make_solid_mat(f"{prefix}_RailGroove", (0.015, 0.015, 0.018), roughness=0.74, metallic=0.35, spec=0.18))
    reg("frog_steel",     make_solid_mat(f"{prefix}_FrogSteel", (0.036, 0.038, 0.044), roughness=0.46, metallic=0.78, spec=0.42))
    reg("anthracite",     make_solid_mat(f"{prefix}_Anthracite", (0.032, 0.038, 0.046), roughness=0.38, metallic=0.62, spec=0.44))
    reg("galv_pole",      make_solid_mat(f"{prefix}_GalvPole", (0.34, 0.37, 0.40), roughness=0.34, metallic=0.78, spec=0.52))
    reg("kvg_blue",       make_solid_mat(f"{prefix}_KvgBlue", (0.012, 0.048, 0.24), roughness=0.36, metallic=0.22, spec=0.46))
    reg("kvg_yellow",     make_solid_mat(f"{prefix}_KvgYellow", (0.86, 0.62, 0.02), roughness=0.34, spec=0.42))
    reg("kvg_green",      make_solid_mat(f"{prefix}_KvgGreen", (0.014, 0.18, 0.055), roughness=0.40, spec=0.34))
    reg("kvg_red",        make_solid_mat(f"{prefix}_KvgRed", (0.58, 0.022, 0.032), roughness=0.36, spec=0.40))
    reg("wood_bench",     make_solid_mat(f"{prefix}_WoodBench", (0.16, 0.075, 0.032), roughness=0.72, spec=0.20))
    reg("glass_dark",     make_solid_mat(f"{prefix}_GlassDark", (0.032, 0.052, 0.076), roughness=0.08, metallic=0.32, spec=0.86))
    reg("glass_shelter",  make_solid_mat(f"{prefix}_GlassShelter", (0.09, 0.16, 0.20), roughness=0.08, metallic=0.18, spec=0.86, alpha=0.40))
    reg("glass_teal",     make_solid_mat(f"{prefix}_GlassTeal", (0.05, 0.18, 0.17), roughness=0.10, metallic=0.28, spec=0.84))
    reg("shop_warm",      make_solid_mat(f"{prefix}_ShopWarm", (0.64, 0.48, 0.24), roughness=0.28, spec=0.42,
                                         emission_rgb=(0.90, 0.72, 0.40), emission_str=0.42))
    reg("globe_glow",     make_solid_mat(f"{prefix}_GlobeGlow", (0.96, 0.92, 0.80), roughness=0.16, spec=0.55,
                                         emission_rgb=(1.0, 0.92, 0.74), emission_str=1.25))
    reg("wire_dark",      make_solid_mat(f"{prefix}_WireDark", (0.024, 0.024, 0.028), roughness=0.48, metallic=0.72, spec=0.40))
    reg("gold_brass",     make_solid_mat(f"{prefix}_GoldBrass", (0.74, 0.54, 0.12), roughness=0.24, metallic=0.88, spec=0.68))

    # Hub-specific crisp signage/DFI PNG atlas (both unlit & emissive LED variant!)
    atlas_p = os.path.join(TEX_DIR, atlas_file)
    reg("atlas",     make_pbr_mat(f"{prefix}_Atlas", atlas_p, rough_val=0.34, spec=0.42))
    reg("atlas_lit", make_pbr_mat(f"{prefix}_AtlasLit", atlas_p, rough_val=0.22, spec=0.52, emission_str=0.85))
    return mats, M, reg


def validate_glb(glb_path: str, max_mb: float = 3.45):
    """Strict DriveSim 3.0.0 binary compliance check: size <= 3.45 MB, 0 SOF2, 0 WebP, 0 Draco."""
    data = open(glb_path, "rb").read()
    size_mb = len(data) / (1024.0 * 1024.0)
    assert data[:4] == b"glTF", "Invalid GLB magic"
    jlen = struct.unpack_from("<I", data, 12)[0]
    jtxt = data[20: 20 + jlen].decode("utf-8")
    assert "KHR_draco_mesh_compression" not in jtxt, "FORBIDDEN Draco compression detected!"
    assert "EXT_texture_webp" not in jtxt, "FORBIDDEN WebP extension detected!"
    bin_off = 20 + jlen
    if bin_off + 8 < len(data):
        bchunk = data[bin_off + 8:]
        assert b"WEBP" not in bchunk[:4096], "FORBIDDEN WEBP payload!"
        gltf = json.loads(jtxt)
        bviews = gltf.get("bufferViews", [])
        for img in gltf.get("images", []):
            mt = img.get("mimeType", "")
            assert mt in ("image/jpeg", "image/png"), f"Forbidden image mimeType: {mt}"
            if "bufferView" in img and mt == "image/jpeg":
                bv = bviews[img["bufferView"]]
                o = bv.get("byteOffset", 0)
                seg = bchunk[o: o + bv["byteLength"]]
                pos = 2
                while pos + 4 < len(seg):
                    if seg[pos] != 0xFF:
                        break
                    marker = seg[pos + 1]
                    pos += 2
                    if marker in (0xD8, 0xD9, 0x01) or (0xD0 <= marker <= 0xD7):
                        continue
                    if marker == 0xDA:
                        break
                    assert marker != 0xC2, f"FORBIDDEN progressive SOF2 JPEG in {img.get('name', '?')}!"
                    seglen = (seg[pos] << 8) | seg[pos + 1]
                    pos += seglen
    assert size_mb <= max_mb, f"GLB exceeds {max_mb:.2f} MB limit: {size_mb:.2f} MB!"
    print(f"  [VALIDATE] PASS {os.path.basename(glb_path)}: {size_mb:.2f} MB <= {max_mb:.2f} MB | 0 SOF2 | 0 WebP | 0 Draco", flush=True)
    return size_mb


def export_glb(mb: MeshBuilder, mats, obj_name: str, file_stem: str):
    mesh = bpy.data.meshes.new(obj_name + "_Mesh")
    obj = bpy.data.objects.new(obj_name, mesh)
    bpy.context.collection.objects.link(obj)
    for m in mats:
        obj.data.materials.append(m)
    bmesh.ops.remove_doubles(mb.bm, verts=mb.bm.verts, dist=0.0008)
    bmesh.ops.recalc_face_normals(mb.bm, faces=mb.bm.faces)
    mb.bm.to_mesh(mesh)
    mb.bm.free()
    mesh.update()
    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)

    blend_path = os.path.join(OUT_BLEND, f"{file_stem}.blend")
    glb_path = os.path.join(OUT_GAME, f"{file_stem}.glb")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_draco_mesh_compression_enable=False,
    )
    kb = os.path.getsize(glb_path) / 1024.0
    print(f"[EXPORT] {file_stem:34s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB ({kb/1024:.2f} MB)", flush=True)
    validate_glb(glb_path, max_mb=3.45)
    return tris, kb
