#!/usr/bin/env python3
"""
Shared Blender 5.3+ 3D architectural geometry, smooth anatomical lofting,
PBR material factory, terrain/road sampler, and GLB binary validator for
Kassel Rathaus & Tram Junction (DriveSim 3.0.0).
"""
import os
import json
import math
import struct
import bpy
import bmesh
from mathutils import Vector, Matrix

BASE_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_rathaus_v300"
TEX_DIR = os.path.join(BASE_DIR, "textures")
OUT_BLEND = os.path.join(BASE_DIR, "exports")
OUT_GAME = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
os.makedirs(OUT_BLEND, exist_ok=True)
os.makedirs(OUT_GAME, exist_ok=True)

Z_UP = Vector((0.0, 0.0, 1.0))

# Exact Rathaus local axis (from live OSM WAY 49937642)
RATHAUS_ORIGIN = (6337.73, -6659.29)
RATHAUS_YAW_DEG = 44.26
RATHAUS_YAW = math.radians(RATHAUS_YAW_DEG)

# UV lookup tables (u0, v0, u1, v1) where v=0 is bottom, v=1 is top in Blender UV space
def _uv_rect(x0, y0, x1, y1, W, H, pad=2.0):
    return ((x0 + pad) / W, 1.0 - (y1 - pad) / H, (x1 - pad) / W, 1.0 - (y0 + pad) / H)


HERALDRY_UV = {
    "stadtwappen":    _uv_rect(0, 0, 384, 512, 1024, 1024, 2),
    "fanlight":       _uv_rect(384, 0, 768, 512, 1024, 1024, 2),
    "shield_eagle":   _uv_rect(768, 0, 1024, 256, 1024, 1024, 2),
    "shield_lion":    _uv_rect(768, 256, 1024, 512, 1024, 1024, 2),
    "flag_de":        _uv_rect(0, 512, 256, 1024, 1024, 1024, 2),
    "flag_he":        _uv_rect(256, 512, 512, 1024, 1024, 1024, 2),
    "lion_plinth":    _uv_rect(512, 512, 1024, 680, 1024, 1024, 2),
    "hemingway":      _uv_rect(512, 680, 768, 860, 1024, 1024, 2),
    "house_num_8":    _uv_rect(768, 680, 1024, 860, 1024, 1024, 2),
    "aschrott_plaque": _uv_rect(512, 860, 1024, 1024, 1024, 1024, 2),
}

TRANSIT_UV = {
    "hdr_rathaus":    _uv_rect(0, 0, 512, 128, 2048, 1024, 2),
    "hdr_fuenff":     _uv_rect(0, 128, 512, 256, 2048, 1024, 2),
    "dfi_rathaus":    _uv_rect(512, 0, 1024, 256, 2048, 1024, 2),
    "dfi_fuenff":     _uv_rect(1024, 0, 1536, 256, 2048, 1024, 2),
    "totem_rathaus":  _uv_rect(1536, 0, 1792, 512, 2048, 1024, 2),
    "totem_fuenff":   _uv_rect(1792, 0, 2048, 512, 2048, 1024, 2),
    "woolworth":      _uv_rect(0, 256, 512, 384, 2048, 1024, 2),
    "rossmann":       _uv_rect(512, 256, 1024, 384, 2048, 1024, 2),
    "dm":             _uv_rect(1024, 256, 1536, 384, 2048, 1024, 2),
    "anadolu":        _uv_rect(0, 384, 512, 512, 2048, 1024, 2),
    "assko":          _uv_rect(512, 384, 1024, 512, 2048, 1024, 2),
    "backfactory":    _uv_rect(1024, 384, 1536, 512, 2048, 1024, 2),
    "euroshop":       _uv_rect(0, 512, 512, 640, 2048, 1024, 2),
    "engel_apo":      _uv_rect(512, 512, 1024, 640, 2048, 1024, 2),
    "telekom":        _uv_rect(1024, 512, 1536, 640, 2048, 1024, 2),
    "stadtbib":       _uv_rect(0, 640, 512, 768, 2048, 1024, 2),
    "hessenland":     _uv_rect(512, 640, 1024, 768, 2048, 1024, 2),
    "eckstein":       _uv_rect(1024, 640, 1536, 768, 2048, 1024, 2),
    "woolworth_v":    _uv_rect(1536, 512, 1664, 1024, 2048, 1024, 2),
    "eckstein_v":     _uv_rect(1664, 512, 1792, 1024, 2048, 1024, 2),
    "ticket_auto":    _uv_rect(1792, 512, 2048, 1024, 2048, 1024, 2),
    "kiosk_lotto":    _uv_rect(0, 768, 512, 896, 2048, 1024, 2),
    "nextbike":       _uv_rect(512, 768, 768, 1024, 2048, 1024, 2),
    "tadka":          _uv_rect(768, 768, 1280, 896, 2048, 1024, 2),
    "street_ok":      _uv_rect(0, 896, 512, 1024, 2048, 1024, 2),
    "apotheke_a":     _uv_rect(1280, 768, 1536, 1024, 2048, 1024, 2),
    "kiosk_1010":     _uv_rect(768, 896, 1280, 1024, 2048, 1024, 2),
}


class TerrainRoadSampler:
    """Bilinear sampler for exact 1 m FSB terrain (`hgt`) and FSB road surface (`surf`)."""

    def __init__(self, grid_path: str = None):
        if grid_path is None:
            grid_path = os.path.join(BASE_DIR, "grid_rathaus_1m.json")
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


class LocalFrame:
    """
    Maps DriveSim world (wx, wy, wz) <-> Blender local (bx, by, bz) for a GLB anchored
    at (ax, az) where DriveSim places local (0,0,0) at (ax, tiles.heightAt(ax, az), az).
    With export_yup=True: Blender (bx, by, bz) -> glTF (bx, bz, -by) = (wx-ax, wy-ay, wz-az).
    """

    def __init__(self, ax: float, az: float, sampler: TerrainRoadSampler):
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
        mat.blend_method = "BLEND" if hasattr(mat, "blend_method") else "OPAQUE"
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
    return mat


class MeshBuilder:
    """High-precision BMesh architectural & sculptural mesh builder with per-face smooth control."""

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
            ca, sa = math.cos(a), math.sin(a)
            d = ex * ca + ey * sa
            ring0.append(p0 + d * r0)
            ring1.append(p1 + d * r1)
        for i in range(segs):
            ni = (i + 1) % segs
            u0, u1 = i / segs, (i + 1) / segs
            self.add_quad(ring0[i], ring0[ni], ring1[ni], ring1[i],
                          [(u0, 0.0), (u1, 0.0), (u1, L * 0.5), (u0, L * 0.5)], mat_id, smooth=smooth)
        if cap0 and r0 > 1e-4:
            self.add_poly(list(reversed(ring0)), [(0.5, 0.5)] * segs, mat_id, smooth=False)
        if cap1 and r1 > 1e-4:
            self.add_poly(ring1, [(0.5, 0.5)] * segs, mat_id, smooth=False)

    def add_lathe(self, base: Vector, axis: Vector, profile, segs: int, mat_id: int, smooth: bool = True):
        """
        Revolve a list of (z_along_axis, radius) pairs around `axis` starting at `base`.
        Ideal for carved balusters, Ionic columns, urn finials, bronze globes, and pedestal moldings.
        """
        ez = axis.normalized()
        ref = Vector((1.0, 0.0, 0.0)) if abs(ez.x) < 0.9 else Vector((0.0, 1.0, 0.0))
        ex = ez.cross(ref).normalized()
        ey = ez.cross(ex).normalized()
        rings = []
        for z_off, rad in profile:
            ring = []
            c = base + ez * z_off
            for i in range(segs):
                a = 2.0 * math.pi * i / segs
                ring.append(c + (ex * math.cos(a) + ey * math.sin(a)) * max(0.002, rad))
            rings.append((z_off, ring))
        for k in range(len(rings) - 1):
            z0, r0 = rings[k]
            z1, r1 = rings[k + 1]
            for i in range(segs):
                ni = (i + 1) % segs
                self.add_quad(r0[i], r0[ni], r1[ni], r1[i],
                              [(i / segs, z0), ((i + 1) / segs, z0), ((i + 1) / segs, z1), (i / segs, z1)],
                              mat_id, smooth=smooth)
        # Cap ends
        if profile[0][1] > 0.004:
            self.add_poly(list(reversed(rings[0][1])), [(0.5, 0.5)] * segs, mat_id, smooth=False)
        if profile[-1][1] > 0.004:
            self.add_poly(rings[-1][1], [(0.5, 0.5)] * segs, mat_id, smooth=False)

    def add_uv_sphere(self, center: Vector, rx: float, ry: float, rz: float,
                      yaw: float, mat_id: int, rings: int = 10, segs: int = 14, smooth: bool = True):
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
                p00 = grid[ri][si]
                p01 = grid[ri][nsi]
                p11 = grid[ri + 1][nsi]
                p10 = grid[ri + 1][si]
                if ri == 0:
                    self.add_poly((p00, p10, p11), [(0, 0), (0, 1), (1, 1)], mat_id, smooth=smooth)
                elif ri == rings - 1:
                    self.add_poly((p00, p10, p01), [(0, 0), (0, 1), (1, 0)], mat_id, smooth=smooth)
                else:
                    self.add_quad(p00, p10, p11, p01, [(0, 0), (0, 1), (1, 1), (1, 0)], mat_id, smooth=smooth)

    def add_loft_tube(self, stations, segs: int, mat_id: int, smooth: bool = True, cap_ends: bool = True):
        """
        Loft a smooth organic anatomical tube through a list of stations:
          (center: Vector, right_vec: Vector, up_vec: Vector, rx: float, ry: float)
        Allows arbitrary elliptical/organic shapes (torso, neck, limbs, tail, mane curls, scrolls).
        """
        if len(stations) < 2:
            return
        rings = []
        for st in stations:
            c, ex, ey, rx, ry = st
            ring = []
            for i in range(segs):
                a = 2.0 * math.pi * i / segs
                ring.append(c + ex * (math.cos(a) * rx) + ey * (math.sin(a) * ry))
            rings.append(ring)
        for k in range(len(rings) - 1):
            r0, r1 = rings[k], rings[k + 1]
            v0, v1 = k / (len(rings) - 1), (k + 1) / (len(rings) - 1)
            for i in range(segs):
                ni = (i + 1) % segs
                u0, u1 = i / segs, (i + 1) / segs
                self.add_quad(r0[i], r0[ni], r1[ni], r1[i],
                              [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat_id, smooth=smooth)
        if cap_ends:
            self.add_poly(list(reversed(rings[0])), [(0.5, 0.5)] * segs, mat_id, smooth=smooth)
            self.add_poly(rings[-1], [(0.5, 0.5)] * segs, mat_id, smooth=smooth)

    def add_sign_panel(self, center: Vector, face_dir: Vector, w: float, h: float,
                       uv_rect, mat_atlas: int, mat_back: int, depth: float = 0.08,
                       double_sided: bool = False):
        fn = face_dir.normalized()
        rv = Z_UP.cross(fn)
        if rv.length < 1e-4:
            rv = Vector((1.0, 0.0, 0.0))
        rv.normalize()
        u0, v0, u1, v1 = uv_rect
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


def validate_glb(glb_path: str, max_mb: float = 3.45):
    """Strict DriveSim 3.0.0 binary compliance check: size <= 3.45 MB, 0 SOF2, 0 WebP, 0 Draco."""
    data = open(glb_path, "rb").read()
    size_mb = len(data) / (1024.0 * 1024.0)
    assert data[:4] == b"glTF", "Invalid GLB magic"
    jlen = struct.unpack_from("<I", data, 12)[0]
    jtxt = data[20: 20 + jlen].decode("utf-8")
    assert "KHR_draco_mesh_compression" not in jtxt, "FORBIDDEN Draco compression detected!"
    assert "EXT_texture_webp" not in jtxt, "FORBIDDEN WebP extension detected!"
    # Scan embedded binary chunk for true JPEG SOF2 progressive marker or WEBP
    bin_off = 20 + jlen
    if bin_off + 8 < len(data):
        bchunk = data[bin_off + 8:]
        assert b"WEBP" not in bchunk[:4096], "FORBIDDEN WEBP payload!"
        # Parse glTF images to verify every embedded JPEG is baseline (no SOF2 0xFF 0xC2 in JPEG frames)
        gltf = json.loads(jtxt)
        bviews = gltf.get("bufferViews", [])
        for img in gltf.get("images", []):
            mt = img.get("mimeType", "")
            assert mt in ("image/jpeg", "image/png"), f"Forbidden image mimeType: {mt}"
            if "bufferView" in img and mt == "image/jpeg":
                bv = bviews[img["bufferView"]]
                o = bv.get("byteOffset", 0)
                seg = bchunk[o: o + bv["byteLength"]]
                # Walk JPEG markers properly (not raw byte search!)
                pos = 2
                while pos + 4 < len(seg):
                    if seg[pos] != 0xFF:
                        break
                    marker = seg[pos + 1]
                    pos += 2
                    if marker in (0xD8, 0xD9, 0x01) or (0xD0 <= marker <= 0xD7):
                        continue
                    if marker == 0xDA:  # SOS -> scan data starts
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
    # Weld coincident vertices on smooth sculpted meshes (bronze lions, Ionic columns, balusters)
    # for genuinely continuous smooth normals and ~40% smaller GLB vertex buffers!
    bmesh.ops.remove_doubles(mb.bm, verts=mb.bm.verts, dist=0.0008)
    # Recalculate outward normals cleanly before mesh conversion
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
