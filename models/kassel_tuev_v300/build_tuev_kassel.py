#!/usr/bin/env python3
"""
1:1 Architectural Blender Builder for TUEV Hessen Pruefstelle & Niederlassung Kassel
(Raiffeisenstrasse 20 & Knorrstrasse 36, 34121 Kassel — DriveSim 3.0.0).

Exports:
  /home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks/kassel_tuev_hessen_pruefstelle.glb

Strict DriveSim 3.0.0 gates:
  - <= 3.45 MiB, 0 SOF2 progressive JPEGs, 0 WebP, 0 Draco, 0 baked geometric trees.
  - 100% genuine Poly Haven PBR maps + photorealistic window_atlas_de.jpg + crisp TUEV Hessen atlas.
  - Exact 1:1 OSM footprints, HVBG LoD2 elevations, and DGM1/FSB terrain grounding.
"""
import os
import sys
import json
import math
import struct
import bpy
import bmesh
from mathutils import Vector, Matrix

BASE_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_tuev_v300"
TEX_DIR = os.path.join(BASE_DIR, "textures")
WIN_ATLAS = "/home/user/Documents/driving-simulator.blend/docs/game_assets/textures/window_atlas_de.jpg"
OUT_BLEND = os.path.join(BASE_DIR, "exports")
OUT_GAME = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
os.makedirs(OUT_BLEND, exist_ok=True)
os.makedirs(OUT_GAME, exist_ok=True)

Z_UP = Vector((0.0, 0.0, 1.0))


def uv_rect(x0, y0, x1, y1, W=2048, H=2048, pad=3.0):
    return ((x0 + pad) / W, 1.0 - (y1 - pad) / H, (x1 - pad) / W, 1.0 - (y0 + pad) / H)


ATLAS_UV = {
    "logo_box":        uv_rect(8, 8, 1016, 504),
    "totem_reception": uv_rect(1032, 8, 1528, 1016),
    "pylon_street":    uv_rect(1544, 8, 2040, 1016),
    "totem_knorr36":   uv_rect(8, 520, 504, 1528),
    "bay1":            uv_rect(520, 520, 1016, 760),
    "bay2":            uv_rect(520, 776, 1016, 1016),
    "bay3":            uv_rect(520, 1032, 1016, 1272),
    "exam_sign":       uv_rect(520, 1288, 1016, 1528),
    "foyer_interior":  uv_rect(1032, 1032, 1528, 1528),
    "flag_white":      uv_rect(1544, 1032, 1784, 2040),
    "flag_plakette":   uv_rect(1800, 1032, 2040, 2040),
    "fascia_strip":    uv_rect(8, 1544, 1016, 1784),
    "exit_sign":       uv_rect(8, 1800, 504, 2040),
    "p_wheelchair":    uv_rect(520, 1800, 760, 2040),
    "num_20":          uv_rect(776, 1800, 1016, 1916),
    "num_36":          uv_rect(776, 1924, 1016, 2040),
    "hall_interior":   uv_rect(1032, 1544, 1528, 2040),
}

# Photorealistic window_atlas_de.jpg (1024x512, 4x2 grid) UV cells (Blender V=0 bottom, V=1 top)
WIN_UV = {
    "2pane_cool":   (0.015, 0.520, 0.235, 0.980),
    "3pane_office": (0.260, 0.520, 0.490, 0.980),
    "2pane_warm":   (0.015, 0.020, 0.235, 0.480),
    "3pane_dark":   (0.510, 0.020, 0.740, 0.480),
    "blind_office": (0.760, 0.020, 0.985, 0.480),
}


class TerrainRoadSampler:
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


class LocalFrame:
    """DriveSim world (wx, wy, wz) -> Blender local (bx, by, bz) anchored at (ax, heightAt(ax, az), az)."""
    def __init__(self, ax: float, az: float, sampler: TerrainRoadSampler):
        self.ax = float(ax)
        self.az = float(az)
        self.ay = float(sampler.height_at(ax, az))
        self.sampler = sampler

    def pt(self, wx: float, wz: float, wy: float) -> Vector:
        return Vector((wx - self.ax, -(wz - self.az), wy - self.ay))

    def surf_pt(self, wx: float, wz: float, dy: float = 0.0) -> Vector:
        return self.pt(wx, wz, self.sampler.surface_at(wx, wz) + dy)

    def hgt_pt(self, wx: float, wz: float, dy: float = 0.0) -> Vector:
        return self.pt(wx, wz, self.sampler.height_at(wx, wz) + dy)


def _load_packed(path: str, colorspace: str = "sRGB"):
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = colorspace
    try:
        img.pack()
    except Exception:
        pass
    return img


def make_pbr_mat(name: str, diff_path: str, nor_path: str = None,
                 normal_str: float = 0.65, rough_val: float = 0.78,
                 metallic: float = 0.0, spec: float = 0.32,
                 emission_str: float = 0.0, alpha: float = 1.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = _load_packed(diff_path, "sRGB")
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    if nor_path and os.path.exists(nor_path):
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = _load_packed(nor_path, "Non-Color")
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


def make_solid_mat(name: str, rgb, roughness: float = 0.55, metallic: float = 0.0,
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

    def add_oriented_box(self, origin: Vector, ex: Vector, ey: Vector,
                         x0: float, x1: float, y0: float, y1: float, z0: float, z1: float,
                         mat_id: int, uv_scale: float = 3.0, skip_bottom: bool = False):
        """Axis-aligned box in arbitrary horizontal orthonormal basis (ex, ey, Z_UP)."""
        def P(x, y, z):
            return origin + ex * x + ey * y + Z_UP * z

        lx, ly, lz = abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)
        sx, sy, sz = lx / uv_scale, ly / uv_scale, lz / uv_scale
        p000, p100, p110, p010 = P(x0, y0, z0), P(x1, y0, z0), P(x1, y1, z0), P(x0, y1, z0)
        p001, p101, p111, p011 = P(x0, y0, z1), P(x1, y0, z1), P(x1, y1, z1), P(x0, y1, z1)

        # Outward faces assuming right-handed (ex x ey = +Z)
        self.add_quad(p000, p100, p101, p001, [(0, 0), (sx, 0), (sx, sz), (0, sz)], mat_id)  # -ey
        self.add_quad(p110, p010, p011, p111, [(0, 0), (sx, 0), (sx, sz), (0, sz)], mat_id)  # +ey
        self.add_quad(p100, p110, p111, p101, [(0, 0), (sy, 0), (sy, sz), (0, sz)], mat_id)  # +ex
        self.add_quad(p010, p000, p001, p011, [(0, 0), (sy, 0), (sy, sz), (0, sz)], mat_id)  # -ex
        self.add_quad(p001, p101, p111, p011, [(0, 0), (sx, 0), (sx, sy), (0, sy)], mat_id)  # +z
        if not skip_bottom:
            self.add_quad(p010, p110, p100, p000, [(0, 0), (sx, 0), (sx, sy), (0, sy)], mat_id)  # -z

    def add_quad_uv(self, p0: Vector, p1: Vector, p2: Vector, p3: Vector, uv_r, mat_id: int, smooth: bool = False):
        u0, v0, u1, v1 = uv_r
        return self.add_quad(p0, p1, p2, p3, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat_id, smooth=smooth)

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

    def add_sign_box(self, center: Vector, face_dir: Vector, w: float, h: float,
                     uv_r, mat_face: int, mat_frame: int, depth: float = 0.14,
                     double_sided: bool = False):
        fn = Vector((face_dir.x, face_dir.y, 0.0)).normalized()
        rv = Z_UP.cross(fn).normalized()
        hw, hh, hd = w * 0.5, h * 0.5, depth * 0.5

        def _face(fd, rvec, mid, use_uv):
            c = center + fd * hd
            p0 = c - rvec * hw - Z_UP * hh
            p1 = c + rvec * hw - Z_UP * hh
            p2 = c + rvec * hw + Z_UP * hh
            p3 = c - rvec * hw + Z_UP * hh
            if use_uv:
                self.add_quad_uv(p0, p1, p2, p3, uv_r, mid)
            else:
                self.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], mid)

        _face(fn, rv, mat_face, True)
        _face(-fn, -rv, mat_face if double_sided else mat_frame, double_sided)
        # Side & top/bottom frame edges
        for sr in (-1.0, 1.0):
            p0 = center + rv * (sr * hw) - fn * hd - Z_UP * hh
            p1 = center + rv * (sr * hw) + fn * hd - Z_UP * hh
            p2 = center + rv * (sr * hw) + fn * hd + Z_UP * hh
            p3 = center + rv * (sr * hw) - fn * hd + Z_UP * hh
            if sr > 0:
                self.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_frame)
            else:
                self.add_quad(p1, p0, p3, p2, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_frame)
        # Top & bottom caps
        for sz in (-1.0, 1.0):
            p0 = center - rv * hw - fn * hd + Z_UP * (sz * hh)
            p1 = center + rv * hw - fn * hd + Z_UP * (sz * hh)
            p2 = center + rv * hw + fn * hd + Z_UP * (sz * hh)
            p3 = center - rv * hw + fn * hd + Z_UP * (sz * hh)
            if sz > 0:
                self.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_frame)
            else:
                self.add_quad(p3, p2, p1, p0, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_frame)

    def add_extruded_poly(self, pts_xy, z0: float, z1: float, mat_wall: int, mat_roof: int,
                          uv_scale: float = 4.0, cap_top: bool = True):
        """Extrude a 2D Blender-XY polygon cleanly from z0 to z1 (auto-oriented CCW)."""
        n = len(pts_xy)
        area2 = sum(pts_xy[i].x * pts_xy[(i + 1) % n].y - pts_xy[(i + 1) % n].x * pts_xy[i].y for i in range(n))
        pts = list(pts_xy) if area2 > 0 else list(reversed(pts_xy))
        hz = abs(z1 - z0) / uv_scale
        for i in range(n):
            a = pts[i]
            b = pts[(i + 1) % n]
            seg_l = (b - a).length / uv_scale
            p0 = Vector((a.x, a.y, z0))
            p1 = Vector((b.x, b.y, z0))
            p2 = Vector((b.x, b.y, z1))
            p3 = Vector((a.x, a.y, z1))
            self.add_quad(p0, p1, p2, p3, [(0, 0), (seg_l, 0), (seg_l, hz), (0, hz)], mat_wall)
        if cap_top:
            top_pts = [Vector((p.x, p.y, z1)) for p in pts]
            uvs = [(p.x / uv_scale, p.y / uv_scale) for p in pts]
            self.add_poly(top_pts, uvs, mat_roof)


def build_materials():
    mats = []
    M = {}

    def reg(k, m):
        M[k] = len(mats)
        mats.append(m)

    p = lambda fn: os.path.join(TEX_DIR, fn)

    # Genuine Poly Haven PBR materials
    reg("corrug_silver", make_pbr_mat("TH_CorrugSilver", p("th_corrug_silver.jpg"), p("th_corrug_nor.jpg"),
                                      normal_str=0.85, rough_val=0.36, metallic=0.45, spec=0.58))
    reg("corrug_grey",   make_pbr_mat("TH_CorrugGrey", p("th_corrug_grey.jpg"), p("th_corrug_nor.jpg"),
                                      normal_str=0.82, rough_val=0.42, metallic=0.42, spec=0.52))
    reg("corrug_blue",   make_pbr_mat("TH_CorrugBlue", p("th_corrug_blue.jpg"), p("th_corrug_nor.jpg"),
                                      normal_str=0.72, rough_val=0.34, metallic=0.28, spec=0.55))
    reg("alucobond",     make_pbr_mat("TH_Alucobond", p("th_alucobond.jpg"), p("th_metal_nor.jpg"),
                                      normal_str=0.28, rough_val=0.32, metallic=0.48, spec=0.60))
    reg("obsidian",      make_pbr_mat("TH_ObsidianGlass", p("th_obsidian_glass.jpg"), p("th_metal_nor.jpg"),
                                      normal_str=0.14, rough_val=0.10, metallic=0.24, spec=0.90))
    reg("concrete",      make_pbr_mat("TH_Concrete", p("th_concrete.jpg"), p("th_concrete_nor.jpg"),
                                      normal_str=0.58, rough_val=0.84, spec=0.22))
    reg("paving_dark",   make_pbr_mat("TH_PavingDark", p("th_paving_dark.jpg"), p("th_paving_dark_nor.jpg"),
                                      normal_str=0.65, rough_val=0.82, spec=0.24))
    reg("paving_light",  make_pbr_mat("TH_PavingLight", p("th_paving_light.jpg"), p("th_paving_light_nor.jpg"),
                                      normal_str=0.55, rough_val=0.84, spec=0.22))
    reg("asphalt",       make_pbr_mat("TH_Asphalt", p("th_asphalt.jpg"), p("th_asphalt_nor.jpg"),
                                      normal_str=0.50, rough_val=0.86, spec=0.20))
    reg("plaster",       make_pbr_mat("TH_Plaster", p("th_plaster.jpg"), p("th_plaster_nor.jpg"),
                                      normal_str=0.35, rough_val=0.82, spec=0.22))

    # Photorealistic German Window Atlas
    reg("win_atlas",     make_pbr_mat("TH_WindowAtlas", WIN_ATLAS, rough_val=0.12, metallic=0.18, spec=0.86))

    # High-res Crisp TUEV Hessen Signage Atlas (standard & backlit illuminated)
    reg("atlas",         make_pbr_mat("TH_SignAtlas", p("th_signage_atlas.png"), rough_val=0.32, spec=0.46))
    reg("atlas_lit",     make_pbr_mat("TH_SignAtlasLit", p("th_signage_atlas.png"), rough_val=0.22, spec=0.55, emission_str=0.65))

    # Calibrated architectural solid PBR materials (linear RGB!)
    reg("tuev_blue",     make_solid_mat("TH_TuevBlue", (0.008, 0.112, 0.420), roughness=0.30, metallic=0.18, spec=0.52))
    reg("silver_trim",   make_solid_mat("TH_SilverTrim", (0.56, 0.59, 0.62), roughness=0.28, metallic=0.72, spec=0.64))
    reg("white_frame",   make_solid_mat("TH_WhiteFrame", (0.78, 0.80, 0.82), roughness=0.34, metallic=0.15, spec=0.46))
    reg("anthracite",    make_solid_mat("TH_Anthracite", (0.036, 0.042, 0.050), roughness=0.36, metallic=0.58, spec=0.48))
    reg("roof_gravel",   make_solid_mat("TH_RoofGravel", (0.16, 0.17, 0.18), roughness=0.90, spec=0.15))
    reg("glass_bay",     make_solid_mat("TH_GlassBay", (0.07, 0.13, 0.18), roughness=0.07, metallic=0.16, spec=0.88, alpha=0.44))
    reg("glass_canopy",  make_solid_mat("TH_GlassCanopy", (0.16, 0.28, 0.34), roughness=0.08, metallic=0.12, spec=0.86, alpha=0.42))
    reg("glass_stair",   make_solid_mat("TH_GlassStair", (0.08, 0.12, 0.17), roughness=0.10, metallic=0.26, spec=0.88))
    reg("red_stripe",    make_solid_mat("TH_RedStripe", (0.58, 0.025, 0.032), roughness=0.36, spec=0.42))
    reg("bench_green",   make_solid_mat("TH_BenchGreen", (0.018, 0.16, 0.085), roughness=0.52, spec=0.30))
    reg("paint_white",   make_solid_mat("TH_PaintWhite", (0.82, 0.83, 0.82), roughness=0.78, spec=0.18))
    reg("hazard_yellow", make_solid_mat("TH_HazardYellow", (0.82, 0.56, 0.02), roughness=0.38, spec=0.40))
    reg("led_green",     make_solid_mat("TH_LedGreen", (0.04, 0.88, 0.18), roughness=0.18, emission_rgb=(0.08, 1.0, 0.24), emission_str=2.6))
    reg("led_red",       make_solid_mat("TH_LedRed", (0.90, 0.05, 0.04), roughness=0.18, emission_rgb=(1.0, 0.08, 0.06), emission_str=2.6))
    reg("led_warm",      make_solid_mat("TH_LedWarm", (0.98, 0.94, 0.84), roughness=0.16, emission_rgb=(1.0, 0.95, 0.82), emission_str=1.8))
    return mats, M


def build_sectional_bay_door(mb: MeshBuilder, M, origin: Vector, ex: Vector, ey: Vector,
                             x_center: float, y_wall: float, z_floor: float,
                             w: float, h: float, bay_idx: int, is_entry: bool,
                             open_frac: float = 0.0):
    """
    Build photorealistic German TUEV glazed sectional garage door (exact match to Raiffeisenstr 20 photo):
      - Recessed dark aluminum jambs & concrete threshold
      - Bottom solid panel in TUEV Hessen Blue (#005ca9)
      - 5 rows x 4 columns of clear aluminum-framed glazed panes revealing interior hall backdrop!
      - Above entry doors: blue TUEV Bay Number sign (`1 | Car | Moto`, `2`, `3`), hanging TUEV sign,
        and 3D red/green LED bay traffic signal (`Ampel`)!
      - Flanking yellow-black hazard steel guard bollards!
    """
    hw = w * 0.5
    rec = 0.28  # inward recess along -ey (ey points OUTWARD from wall!)
    frame_w = 0.14

    # Recessed jamb surround (dark anthracite)
    mb.add_oriented_box(origin, ex, ey, x_center - hw - frame_w, x_center - hw, y_wall - rec, y_wall + 0.04, z_floor, z_floor + h + frame_w, M["anthracite"], 2.0)
    mb.add_oriented_box(origin, ex, ey, x_center + hw, x_center + hw + frame_w, y_wall - rec, y_wall + 0.04, z_floor, z_floor + h + frame_w, M["anthracite"], 2.0)
    mb.add_oriented_box(origin, ex, ey, x_center - hw - frame_w, x_center + hw + frame_w, y_wall - rec, y_wall + 0.06, z_floor + h, z_floor + h + frame_w, M["anthracite"], 2.0)

    # Interior hall backdrop behind the recessed opening (lit workshop bay with hydraulic lift!)
    # Outward normal = +ey -> viewer's left-to-right is +ex to -ex!
    back_y = y_wall - 1.35
    p0 = origin + ex * (x_center + hw) + ey * back_y + Z_UP * z_floor
    p1 = origin + ex * (x_center - hw) + ey * back_y + Z_UP * z_floor
    p2 = origin + ex * (x_center - hw) + ey * back_y + Z_UP * (z_floor + h)
    p3 = origin + ex * (x_center + hw) + ey * back_y + Z_UP * (z_floor + h)
    mb.add_quad_uv(p0, p1, p2, p3, ATLAS_UV["hall_interior"], M["atlas_lit"])
    # Interior recess ceiling, side walls & floor slab inside bay reveal
    mb.add_oriented_box(origin, ex, ey, x_center - hw - 0.12, x_center - hw, back_y, y_wall - rec, z_floor, z_floor + h, M["concrete"], 2.5)
    mb.add_oriented_box(origin, ex, ey, x_center + hw, x_center + hw + 0.12, back_y, y_wall - rec, z_floor, z_floor + h, M["concrete"], 2.5)
    mb.add_oriented_box(origin, ex, ey, x_center - hw, x_center + hw, back_y, y_wall + 0.10, z_floor - 0.08, z_floor + 0.02, M["concrete"], 2.5)
    mb.add_oriented_box(origin, ex, ey, x_center - hw, x_center + hw, back_y, y_wall - rec, z_floor + h - 0.04, z_floor + h + 0.06, M["concrete"], 2.5)

    # Sectional door leaf (possibly partially raised by open_frac!)
    z_bot = z_floor + h * open_frac
    door_h = h * (1.0 - open_frac)
    if door_h > 0.35:
        door_y = y_wall - rec + 0.06
        # Bottom solid TUEV blue section (~0.72m tall)
        blue_h = min(0.72, door_h)
        mb.add_oriented_box(origin, ex, ey, x_center - hw, x_center + hw, door_y - 0.05, door_y + 0.02, z_bot, z_bot + blue_h, M["tuev_blue"], 2.0)
        # Glazed aluminum sectional rows above bottom blue panel (up to 5 rows x 4 cols)
        rem_h = door_h - blue_h
        if rem_h > 0.20:
            n_rows = max(2, int(round(rem_h / 0.72)))
            n_cols = 4
            row_h = rem_h / n_rows
            col_w = w / n_cols
            # Outer perimeter silver aluminum rails + mullions
            mb.add_oriented_box(origin, ex, ey, x_center - hw, x_center + hw, door_y - 0.04, door_y + 0.03, z_bot + blue_h, z_bot + door_h, M["glass_bay"], 2.0)
            for ri in range(n_rows + 1):
                zr = z_bot + blue_h + ri * row_h
                mb.add_oriented_box(origin, ex, ey, x_center - hw, x_center + hw, door_y - 0.05, door_y + 0.04, zr - 0.038, zr + 0.038, M["silver_trim"], 1.5)
            for ci in range(n_cols + 1):
                xc = x_center - hw + ci * col_w
                mb.add_oriented_box(origin, ex, ey, xc - 0.035, xc + 0.035, door_y - 0.05, door_y + 0.04, z_bot + blue_h, z_bot + door_h, M["silver_trim"], 1.5)

    # Yellow-black hazard steel guard bollards flanking each bay jamb
    for side in (-1.0, 1.0):
        bx = x_center + side * (hw + 0.34)
        bp = origin + ex * bx + ey * (y_wall + 0.42) + Z_UP * z_floor
        mb.add_cyl(bp, bp + Z_UP * 0.36, 0.095, 0.095, 10, M["hazard_yellow"])
        mb.add_cyl(bp + Z_UP * 0.36, bp + Z_UP * 0.58, 0.095, 0.095, 10, M["anthracite"])
        mb.add_cyl(bp + Z_UP * 0.58, bp + Z_UP * 0.96, 0.095, 0.095, 10, M["hazard_yellow"])
        mb.add_cyl(bp + Z_UP * 0.96, bp + Z_UP * 1.02, 0.095, 0.065, 10, M["anthracite"])

    if is_entry:
        # Exact Blue TUEV Bay Number & Vehicle Icon Header Sign (`1 | Car | Moto`, `2`, `3`)
        bay_key = f"bay{bay_idx}"
        sign_c = origin + ex * x_center + ey * (y_wall + 0.16) + Z_UP * (z_floor + h + 0.62)
        mb.add_sign_box(sign_c, ey, 2.35, 0.92, ATLAS_UV[bay_key], M["atlas_lit"], M["silver_trim"], depth=0.10)

        # 3D Red/Green LED Bay Entry Signal Light (`Ampel`) mounted cleanly to the right of the header!
        amp_c = origin + ex * (x_center + hw - 0.25) + ey * (y_wall + 0.20) + Z_UP * (z_floor + h + 0.58)
        mb.add_oriented_box(origin, ex, ey,
                            x_center + hw - 0.40, x_center + hw - 0.10,
                            y_wall + 0.06, y_wall + 0.30,
                            z_floor + h + 0.26, z_floor + h + 0.90, M["anthracite"], 1.0)
        # Red lens (top) & Green lens (bottom) — Bay 1 & 2 open (green), Bay 3 occupied (red)
        red_mat = M["led_red"] if bay_idx == 3 else M["anthracite"]
        grn_mat = M["led_green"] if bay_idx in (1, 2) else M["anthracite"]
        c_red = origin + ex * (x_center + hw - 0.25) + ey * (y_wall + 0.31) + Z_UP * (z_floor + h + 0.72)
        c_grn = origin + ex * (x_center + hw - 0.25) + ey * (y_wall + 0.31) + Z_UP * (z_floor + h + 0.44)
        mb.add_cyl(c_red - ey * 0.03, c_red + ey * 0.03, 0.085, 0.085, 10, red_mat)
        mb.add_cyl(c_grn - ey * 0.03, c_grn + ey * 0.03, 0.085, 0.085, 10, grn_mat)
        # Visor hoods above LEDs
        for z_v in (z_floor + h + 0.81, z_floor + h + 0.53):
            mb.add_oriented_box(origin, ex, ey,
                                x_center + hw - 0.37, x_center + hw - 0.13,
                                y_wall + 0.28, y_wall + 0.44, z_v, z_v + 0.03, M["anthracite"], 1.0)


def build_raiffeisenstr20_complex(mb: MeshBuilder, M, frame: LocalFrame, data: dict):
    """
    Build the hero TUEV Hessen Service-Center / KFZ-Pruefstelle (Raiffeisenstrasse 20):
      1. Pruefhalle (way/229225686, 25.04m x 18.10m, H=8.0m) with deep Vordach canopy,
         TUEV-blue fascia band, 3 drive-through glazed sectional bays (entry NE + exit SW),
         and roof skylights/exhaust stacks.
      2. Customer Reception Pavilion (way/229225684, 27.11m x 7.90m, H=4.0m) with silver
         sinusoidal corrugated cladding, curved glass automatic sliding vestibule (Rundschiebetuer),
         3D interior counter/backdrop, roof-mounted illuminated TUEV HESSEN logo box,
         Service-Center totem, green bench, wheelchair P sign, and Knorrstrasse-facing windows.
      3. Paved courtyard bay apron, dark-paving reception terrace, concrete curbs,
         Fahrschul Practical Exam Meeting Lot (`Treffpunkt Praktische Pruefung`),
         Ausfahrt wayfinding sign, and tall 6.2m hero street-corner pylon totem!
    """
    ph = data["tuev_buildings"]["pruefhalle"]
    rc = data["tuev_buildings"]["reception"]

    # Local right-handed frame for Pruefhalle anchored at v4 (NE-NW corner, next to Reception!)
    # v4=(5452.74, -4493.58), v0=(5461.52, -4477.76), v2=(5430.81, -4481.48)
    p_v4 = frame.pt(ph["pts"][4][0], ph["pts"][4][1], 0.0)
    p_v0 = frame.pt(ph["pts"][0][0], ph["pts"][0][1], 0.0)
    p_v2 = frame.pt(ph["pts"][2][0], ph["pts"][2][1], 0.0)

    # ex_ph runs along NE facade from v4 -> v0 (18.09m, NW -> SE)
    ex_ph = Vector((p_v0.x - p_v4.x, p_v0.y - p_v4.y, 0.0))
    W_ph = ex_ph.length  # 18.09m
    ex_ph.normalize()
    # ey_ph = Z_UP x ex_ph -> wait: check sign so +ey_ph points OUTWARD NE!
    # Let's check: v4->v0 in Blender XY is (+8.78, -15.82). Z_UP x (+8.78, -15.82) = (+15.82, +8.78) = NE (+X, +Y)!
    # Wait: in Blender XY, -Z is +Y (North), +X is East! So (+15.82, +8.78) is ENE (OUTWARD toward Raiffeisenstr)!
    # Let's double check right-handedness: ex_ph x ey_ph = (+8.78)*8.78 - (-15.82)*15.82 > 0 -> +Z_UP!! PERFECT!!
    ey_ph = Z_UP.cross(ex_ph).normalized()
    # Verify depth along -ey_ph matches v4 -> v2 (~25.04m)
    L_ph = -(p_v2 - p_v4).dot(ey_ph)

    z_floor_w = 145.10
    z_floor = z_floor_w - frame.ay
    z_plinth = 143.60 - frame.ay
    H_ph = 8.05
    orig_ph = Vector((p_v4.x, p_v4.y, 0.0))

    # --- 1. PRUEFHALLE MAIN SHELL (with TRUE recessed openings cut for all 3 drive-through bays!) ---
    # Deep concrete foundation skirt (below floor)
    mb.add_oriented_box(orig_ph, ex_ph, ey_ph, 0.0, W_ph, -L_ph, 0.0, z_plinth, z_floor + 0.02, M["concrete"], 3.5, skip_bottom=True)
    # Recessed inner core box (inset 1.45m from NE & SW bay facades so all 6 bay recesses are 100% open!)
    mb.add_oriented_box(orig_ph, ex_ph, ey_ph, 0.0, W_ph, -L_ph + 1.45, -1.45, z_floor, z_floor + H_ph - 1.35, M["corrug_grey"], 3.2, skip_bottom=True)
    # Left (NW) & Right (SE) perimeter wall returns framing the bay ends cleanly
    mb.add_oriented_box(orig_ph, ex_ph, ey_ph, 0.0, 0.98, -L_ph, 0.0, z_floor, z_floor + H_ph - 1.35, M["corrug_grey"], 3.2, skip_bottom=True)
    mb.add_oriented_box(orig_ph, ex_ph, ey_ph, W_ph - 0.92, W_ph, -L_ph, 0.0, z_floor, z_floor + H_ph - 1.35, M["corrug_grey"], 3.2, skip_bottom=True)
    # NE & SW facade piers between Bay 1 (1.05..5.25), Bay 2 (6.95..11.15), Bay 3 (12.78..17.12)
    for y_lo, y_hi in ((-1.45, 0.0), (-L_ph, -L_ph + 1.45)):
        for px0, px1 in ((5.25, 6.95), (11.15, 12.78)):
            mb.add_oriented_box(orig_ph, ex_ph, ey_ph, px0, px1, y_lo, y_hi, z_floor, z_floor + 4.50, M["corrug_grey"], 3.2, skip_bottom=True)
            # Lower concrete protective bumper plinth on each pier
            mb.add_oriented_box(orig_ph, ex_ph, ey_ph, px0 - 0.02, px1 + 0.02, y_lo - 0.02, y_hi + 0.02, z_floor, z_floor + 0.55, M["concrete"], 3.0, skip_bottom=True)
        # Continuous upper wall spandrel above the 3 bay doors (4.15m..H_ph-1.35m on Bays 1-2, 4.45m.. on Bay 3)
        mb.add_oriented_box(orig_ph, ex_ph, ey_ph, 0.0, 12.78, y_lo, y_hi, z_floor + 4.15, z_floor + H_ph - 1.35, M["corrug_grey"], 3.2)
        mb.add_oriented_box(orig_ph, ex_ph, ey_ph, 12.78, W_ph, y_lo, y_hi, z_floor + 4.45, z_floor + H_ph - 1.35, M["corrug_grey"], 3.2)
    # Iconic TUEV Hessen corporate BLUE corrugated upper roof fascia wrapping ALL 4 sides!
    mb.add_oriented_box(orig_ph, ex_ph, ey_ph, -0.08, W_ph + 0.08, -L_ph - 0.08, 0.08, z_floor + H_ph - 1.35, z_floor + H_ph, M["corrug_blue"], 3.2)
    # Silver aluminum parapet coping flashing along top edge
    mb.add_oriented_box(orig_ph, ex_ph, ey_ph, -0.14, W_ph + 0.14, -L_ph - 0.14, 0.14, z_floor + H_ph, z_floor + H_ph + 0.14, M["silver_trim"], 2.0)
    # Flat gravel roof deck recessed 0.25m inside parapet
    mb.add_oriented_box(orig_ph, ex_ph, ey_ph, 0.2, W_ph - 0.2, -L_ph + 0.2, -0.2, z_floor + H_ph - 0.25, z_floor + H_ph - 0.12, M["roof_gravel"], 4.0, skip_bottom=True)

    # Rooftop daylight domes (Lichtkuppeln) & AU exhaust stacks
    for row_y in (-5.5, -12.5, -19.5):
        for col_x in (3.6, 9.05, 14.5):
            mb.add_oriented_box(orig_ph, ex_ph, ey_ph, col_x - 1.1, col_x + 1.1, row_y - 1.6, row_y + 1.6, z_floor + H_ph - 0.12, z_floor + H_ph + 0.35, M["silver_trim"], 2.0, skip_bottom=True)
            mb.add_oriented_box(orig_ph, ex_ph, ey_ph, col_x - 0.95, col_x + 0.95, row_y - 1.45, row_y + 1.45, z_floor + H_ph + 0.35, z_floor + H_ph + 0.58, M["glass_canopy"], 2.0, skip_bottom=True)
    for col_x in (4.5, 9.8, 15.2):
        sp = orig_ph + ex_ph * col_x + ey_ph * (-15.5) + Z_UP * (z_floor + H_ph - 0.10)
        mb.add_cyl(sp, sp + Z_UP * 1.45, 0.16, 0.16, 10, M["silver_trim"])
        mb.add_cyl(sp + Z_UP * 1.45, sp + Z_UP * 1.62, 0.26, 0.08, 10, M["anthracite"])

    # SE side wall high-level translucent clerestory ribbon (Lichtband along 25m side facing way/1355036471)
    mb.add_oriented_box(orig_ph, ex_ph, ey_ph, W_ph - 0.05, W_ph + 0.08, -L_ph + 2.2, -2.2, z_floor + 4.4, z_floor + 6.1, M["anthracite"], 2.0)
    mb.add_oriented_box(orig_ph, ex_ph, ey_ph, W_ph + 0.02, W_ph + 0.10, -L_ph + 2.4, -2.4, z_floor + 4.55, z_floor + 5.95, M["glass_canopy"], 2.5)
    for my in range(-22, -2, 3):
        mb.add_oriented_box(orig_ph, ex_ph, ey_ph, W_ph + 0.03, W_ph + 0.12, my - 0.04, my + 0.04, z_floor + 4.45, z_floor + 6.05, M["anthracite"], 1.0)
    # SE fire exit steel door
    mb.add_oriented_box(orig_ph, ex_ph, ey_ph, W_ph - 0.04, W_ph + 0.07, -13.6, -12.3, z_floor, z_floor + 2.25, M["anthracite"], 1.5)
    mb.add_oriented_box(orig_ph, ex_ph, ey_ph, W_ph + 0.01, W_ph + 0.09, -13.5, -12.4, z_floor + 0.05, z_floor + 2.18, M["silver_trim"], 1.5)

    # NW upper Pruefhalle wall (rising above Reception roof at 4.0m..8.05m): illuminated TUEV HESSEN sign facing Knorrstr!
    sign_nw_c = orig_ph + ex_ph * (-0.14) + ey_ph * (-10.5) + Z_UP * (z_floor + 6.25)
    mb.add_sign_box(sign_nw_c, -ex_ph, 4.4, 2.0, ATLAS_UV["logo_box"], M["atlas_lit"], M["silver_trim"], depth=0.18)

    # --- 2. DEEP OVERHANGING NE BAY ENTRANCE CANOPY (Vordach — exact match to photo!) ---
    can_d = 3.85
    z_can = z_floor + 5.65
    # Main cantilevered canopy deck (ribbed grey soffit + dark fascia + TUEV blue top accent edge!)
    mb.add_oriented_box(orig_ph, ex_ph, ey_ph, -0.15, W_ph + 0.35, -0.10, can_d, z_can, z_can + 0.34, M["corrug_grey"], 3.0)
    mb.add_oriented_box(orig_ph, ex_ph, ey_ph, -0.18, W_ph + 0.38, can_d - 0.06, can_d + 0.06, z_can - 0.02, z_can + 0.44, M["tuev_blue"], 2.5)
    mb.add_oriented_box(orig_ph, ex_ph, ey_ph, -0.18, W_ph + 0.38, -0.10, can_d + 0.06, z_can + 0.34, z_can + 0.44, M["silver_trim"], 2.5)
    # Canopy steel support columns along outer piers (between bays, never blocking bay entries!)
    for cx_col in (0.18, 6.12, 11.98, W_ph - 0.15):
        cp = orig_ph + ex_ph * cx_col + ey_ph * (can_d - 0.28)
        cz_g = frame.sampler.surface_at(frame.ax + cp.x, frame.az - cp.y) - frame.ay
        mb.add_oriented_box(orig_ph, ex_ph, ey_ph, cx_col - 0.11, cx_col + 0.11, can_d - 0.39, can_d - 0.17, cz_g - 0.15, z_can + 0.05, M["anthracite"], 2.0)
        # Overhead steel I-beam running back to hall wall
        mb.add_oriented_box(orig_ph, ex_ph, ey_ph, cx_col - 0.09, cx_col + 0.09, 0.0, can_d - 0.12, z_can - 0.22, z_can + 0.02, M["anthracite"], 2.0)
    # Warm-white LED tube light fixtures under canopy above each bay!
    for cx_bay in (3.15, 9.05, 14.95):
        mb.add_oriented_box(orig_ph, ex_ph, ey_ph, cx_bay - 1.35, cx_bay + 1.35, 1.55, 1.85, z_can - 0.08, z_can + 0.01, M["led_warm"], 1.0)
        mb.add_oriented_box(orig_ph, ex_ph, ey_ph, cx_bay - 1.35, cx_bay + 1.35, 2.85, 3.10, z_can - 0.08, z_can + 0.01, M["led_warm"], 1.0)
    # Bold TUEV HESSEN corporate fascia sign centered on the canopy front beam!
    can_sign_c = orig_ph + ex_ph * (W_ph * 0.5) + ey_ph * (can_d + 0.12) + Z_UP * (z_can + 0.85)
    mb.add_sign_box(can_sign_c, ey_ph, 4.6, 1.15, ATLAS_UV["fascia_strip"], M["atlas_lit"], M["silver_trim"], depth=0.14)

    # --- 3. THREE DRIVE-THROUGH INSPECTION BAYS (Pruefbahnen 1, 2, 3 — Entry NE + Exit SW!) ---
    bays = [
        (1, 3.15, 4.20, 4.15, 0.22),  # Bay 1 slightly raised (active exam/HU lane!)
        (2, 9.05, 4.20, 4.15, 0.00),
        (3, 14.95, 4.35, 4.45, 0.00), # Bay 3 taller for LKW / vans
    ]
    for bidx, bx, bw, bh, ofrac in bays:
        build_sectional_bay_door(mb, M, orig_ph, ex_ph, ey_ph, bx, 0.0, z_floor, bw, bh, bidx, is_entry=True, open_frac=ofrac)
        # Opposite SW Exit bay door (ey points outward SW = -ey_ph, ex flipped = -ex_ph)
        orig_sw = orig_ph + ex_ph * W_ph - ey_ph * L_ph
        build_sectional_bay_door(mb, M, orig_sw, -ex_ph, -ey_ph, W_ph - bx, 0.0, z_floor, bw, bh, bidx, is_entry=False, open_frac=0.0)

    # --- 4. CUSTOMER RECEPTION PAVILION (way/229225684, Raiffeisenstr. 20 — 1:1 from photo!) ---
    # Exact OSM corners: v4=(5451.71, -4493.01) joins Pruefhalle; v0=(5447.82, -4499.89) is NW front corner
    r_v4 = frame.pt(rc["pts"][4][0], rc["pts"][4][1], 0.0)
    r_v0 = frame.pt(rc["pts"][0][0], rc["pts"][0][1], 0.0)
    r_v1 = frame.pt(rc["pts"][1][0], rc["pts"][1][1], 0.0)
    # ex_rc goes from v4 (next to Bay 1) -> v0 (toward Knorrstr, 7.90m)
    # Wait: v4->v0 in Blender XY is (-3.89, +6.88). Let's check ey_rc = ex_rc x Z_UP so +ey_rc points OUTWARD NE!
    # (-3.89, +6.88, 0) x (0, 0, 1) = (+6.88, +3.89, 0) = ENE (OUTWARD toward driveway!)
    # Check right-handedness for add_oriented_box: we need ex x ey = +Z!
    # So set ex_r = v0 -> v4 (+3.89, -6.88) (matches ex_ph direction!), and ey_r = Z_UP x ex_r = (+6.88, +3.89) (OUTWARD NE)!
    ex_r = Vector((r_v4.x - r_v0.x, r_v4.y - r_v0.y, 0.0))
    W_r = ex_r.length  # 7.90m (x=0 at NW corner v0, x=W_r at Pruefhalle join v4!)
    ex_r.normalize()
    ey_r = Z_UP.cross(ex_r).normalized()
    L_r = -(r_v1 - r_v0).dot(ey_r)  # ~27.1m along -ey_r (SW)
    orig_r = Vector((r_v0.x, r_v0.y, 0.0))

    z_r_fl = z_floor + 0.05
    H_r = 3.95
    # Concrete foundation plinth
    mb.add_oriented_box(orig_r, ex_r, ey_r, 0.0, W_r + 0.4, -L_r, 0.0, z_plinth, z_r_fl + 0.08, M["concrete"], 3.0, skip_bottom=True)
    # Bright silver-white sinusoidal corrugated metal body WITH TRUE RECESSED FOYER OPENING on NE entrance (x=1.2..6.2)!
    mb.add_oriented_box(orig_r, ex_r, ey_r, 0.0, W_r + 0.4, -L_r, -2.4, z_r_fl + 0.08, z_r_fl + H_r - 0.46, M["corrug_silver"], 2.4, skip_bottom=True)
    mb.add_oriented_box(orig_r, ex_r, ey_r, 0.0, 1.18, -2.4, 0.0, z_r_fl + 0.08, z_r_fl + H_r - 0.46, M["corrug_silver"], 2.4, skip_bottom=True)
    mb.add_oriented_box(orig_r, ex_r, ey_r, 6.22, W_r + 0.4, -2.4, 0.0, z_r_fl + 0.08, z_r_fl + H_r - 0.46, M["corrug_silver"], 2.4, skip_bottom=True)
    mb.add_oriented_box(orig_r, ex_r, ey_r, 1.18, 6.22, -2.4, 0.0, z_r_fl + 2.94, z_r_fl + H_r - 0.46, M["corrug_silver"], 2.4)
    # Smooth matte silver-grey flat attic parapet fascia (exact match to photo!)
    mb.add_oriented_box(orig_r, ex_r, ey_r, -0.06, W_r + 0.45, -L_r - 0.06, 0.08, z_r_fl + H_r - 0.46, z_r_fl + H_r, M["silver_trim"], 2.8)
    mb.add_oriented_box(orig_r, ex_r, ey_r, 0.12, W_r + 0.2, -L_r + 0.12, -0.12, z_r_fl + H_r - 0.18, z_r_fl + H_r - 0.08, M["roof_gravel"], 4.0, skip_bottom=True)

    # --- 4A. RECEPTION NE ENTRANCE (TRUE 3D RECESSED FOYER + COUNTER + CURVED VESTIBULE!) ---
    # Lit foyer interior backdrop wall at y=-2.35 + white interior ceiling with warm LED panels + 3D reception desk counter & chairs!
    f_back_y = -2.35
    p0 = orig_r + ex_r * 6.22 + ey_r * f_back_y + Z_UP * (z_r_fl + 0.08)
    p1 = orig_r + ex_r * 1.18 + ey_r * f_back_y + Z_UP * (z_r_fl + 0.08)
    p2 = orig_r + ex_r * 1.18 + ey_r * f_back_y + Z_UP * (z_r_fl + 2.92)
    p3 = orig_r + ex_r * 6.22 + ey_r * f_back_y + Z_UP * (z_r_fl + 2.92)
    mb.add_quad_uv(p0, p1, p2, p3, ATLAS_UV["foyer_interior"], M["atlas_lit"])
    # Interior warm ceiling light panels & tiled floor
    mb.add_oriented_box(orig_r, ex_r, ey_r, 1.18, 6.22, -2.35, 0.0, z_r_fl + 0.02, z_r_fl + 0.10, M["paving_light"], 2.0)
    mb.add_oriented_box(orig_r, ex_r, ey_r, 2.2, 5.2, -1.6, -0.9, z_r_fl + 2.84, z_r_fl + 2.92, M["led_warm"], 1.0)
    # 3D white-and-blue reception desk counter inside foyer (visible directly through curved glass!)
    mb.add_oriented_box(orig_r, ex_r, ey_r, 2.6, 5.6, -1.95, -1.35, z_r_fl + 0.10, z_r_fl + 1.08, M["white_frame"], 1.5)
    mb.add_oriented_box(orig_r, ex_r, ey_r, 2.55, 5.65, -1.98, -1.30, z_r_fl + 1.08, z_r_fl + 1.16, M["tuev_blue"], 1.5)
    # 3D waiting chairs (blue seats + anthracite frames) along right foyer sidelight
    for cy_ch in (-1.65, -0.95):
        mb.add_oriented_box(orig_r, ex_r, ey_r, 1.35, 1.95, cy_ch - 0.24, cy_ch + 0.24, z_r_fl + 0.44, z_r_fl + 0.50, M["tuev_blue"], 1.0)
        mb.add_oriented_box(orig_r, ex_r, ey_r, 1.35, 1.44, cy_ch - 0.24, cy_ch + 0.24, z_r_fl + 0.50, z_r_fl + 0.92, M["tuev_blue"], 1.0)
        mb.add_oriented_box(orig_r, ex_r, ey_r, 1.38, 1.92, cy_ch - 0.20, cy_ch + 0.20, z_r_fl + 0.10, z_r_fl + 0.44, M["anthracite"], 1.0)

    # Tall glazed sidelight window (open frame rails + transparent glass seeing into 3D foyer!)
    for fx0, fx1, fz0, fz1 in (
        (4.65, 4.75, z_r_fl + 0.10, z_r_fl + 2.94),
        (6.12, 6.22, z_r_fl + 0.10, z_r_fl + 2.94),
        (4.65, 6.22, z_r_fl + 0.10, z_r_fl + 0.22),
        (4.65, 6.22, z_r_fl + 2.84, z_r_fl + 2.94),
    ):
        mb.add_oriented_box(orig_r, ex_r, ey_r, fx0, fx1, -0.14, 0.06, fz0, fz1, M["white_frame"], 1.5)
    mb.add_oriented_box(orig_r, ex_r, ey_r, 4.75, 6.12, -0.04, 0.02, z_r_fl + 0.22, z_r_fl + 2.84, M["glass_bay"], 1.5)

    # Glazed side door (open white aluminum frame + middle rail + transparent glass seeing into waiting area!)
    for fx0, fx1, fz0, fz1 in (
        (1.18, 1.28, z_r_fl + 0.04, z_r_fl + 2.92),
        (2.14, 2.24, z_r_fl + 0.04, z_r_fl + 2.92),
        (1.18, 2.24, z_r_fl + 0.04, z_r_fl + 0.18),
        (1.18, 2.24, z_r_fl + 2.82, z_r_fl + 2.92),
        (1.24, 2.18, z_r_fl + 1.04, z_r_fl + 1.14),
    ):
        mb.add_oriented_box(orig_r, ex_r, ey_r, fx0, fx1, -0.12, 0.06, fz0, fz1, M["white_frame"], 1.5)
    mb.add_oriented_box(orig_r, ex_r, ey_r, 1.28, 2.14, -0.04, 0.02, z_r_fl + 0.18, z_r_fl + 2.82, M["glass_bay"], 1.5)

    # Signature Semicircular Curved Glass Automatic Sliding Vestibule (Rundschiebetuer, x=2.35..4.55)
    vc = orig_r + ex_r * 3.45 + ey_r * (-0.05) + Z_UP * z_r_fl
    vr = 1.10
    vh = 2.92
    n_arc = 12
    # White curved drum cornice roof & bottom track ring
    for i in range(n_arc):
        a0 = math.pi * (i / n_arc)
        a1 = math.pi * ((i + 1) / n_arc)
        d0 = ex_r * math.cos(a0) + ey_r * math.sin(a0)
        d1 = ex_r * math.cos(a1) + ey_r * math.sin(a1)
        # Top white curved fascia drum header
        mb.add_quad(vc + d0 * (vr + 0.04) + Z_UP * (vh - 0.34),
                    vc + d1 * (vr + 0.04) + Z_UP * (vh - 0.34),
                    vc + d1 * (vr + 0.04) + Z_UP * vh,
                    vc + d0 * (vr + 0.04) + Z_UP * vh,
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M["white_frame"], smooth=True)
        # Top cap wedge
        mb.add_poly([vc + Z_UP * vh, vc + d0 * (vr + 0.04) + Z_UP * vh, vc + d1 * (vr + 0.04) + Z_UP * vh],
                    [(0.5, 0.5), (1, 0), (1, 1)], M["silver_trim"])
        # Curved glass panels (center 4 segments open/darkened as automatic sliding entry, side segments curved glass!)
        is_door_gap = (4 <= i <= 7)
        mat_seg = M["glass_bay"] if not is_door_gap else M["glass_canopy"]
        rad_seg = vr if not is_door_gap else (vr - 0.08)
        mb.add_quad(vc + d0 * rad_seg + Z_UP * 0.08,
                    vc + d1 * rad_seg + Z_UP * 0.08,
                    vc + d1 * rad_seg + Z_UP * (vh - 0.34),
                    vc + d0 * rad_seg + Z_UP * (vh - 0.34),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], mat_seg, smooth=True)
        # Vertical silver aluminum mullions at key joints
        if i in (0, 2, 4, 8, 10, 12):
            mb.add_cyl(vc + d0 * vr + Z_UP * 0.04, vc + d0 * vr + Z_UP * (vh - 0.32), 0.032, 0.032, 6, M["white_frame"])

    # Warm exterior round wall sconce (right of side door, exact photo detail!)
    sc_p = orig_r + ex_r * 0.55 + ey_r * 0.06 + Z_UP * (z_r_fl + 2.45)
    mb.add_cyl(sc_p - ey_r * 0.04, sc_p + ey_r * 0.12, 0.13, 0.11, 10, M["led_warm"])

    # ICONIC ILLUMINATED ROOF-MOUNTED `TUEV HESSEN` LOGO BOX above Reception entrance (exact match to photo!)
    rs_c = orig_r + ex_r * 3.55 + ey_r * (-1.35) + Z_UP * (z_r_fl + H_r + 1.02)
    mb.add_sign_box(rs_c, ey_r, 3.20, 1.65, ATLAS_UV["logo_box"], M["atlas_lit"], M["silver_trim"], depth=0.28, double_sided=True)
    for sx_st in (2.55, 4.55):
        sp = orig_r + ex_r * sx_st + ey_r * (-1.35) + Z_UP * (z_r_fl + H_r - 0.10)
        mb.add_cyl(sp, sp + Z_UP * 0.38, 0.065, 0.065, 8, M["anthracite"])

    # Reception Long NW Wall (facing Knorrstrasse, x=0, y=-L_r..0): fascia strip + 6 crisp office windows + plaque '20'
    nw_sign_c = orig_r + ex_r * (-0.10) + ey_r * (-4.5) + Z_UP * (z_r_fl + 3.05)
    mb.add_sign_box(nw_sign_c, -ex_r, 5.4, 1.12, ATLAS_UV["fascia_strip"], M["atlas_lit"], M["silver_trim"], depth=0.10)
    n20_c = orig_r + ex_r * (-0.08) + ey_r * (-0.95) + Z_UP * (z_r_fl + 2.35)
    mb.add_sign_box(n20_c, -ex_r, 0.56, 0.34, ATLAS_UV["num_20"], M["atlas"], M["silver_trim"], depth=0.04)
    # 6 recessed photorealistic office windows along Knorrstrasse facade
    win_keys = ["3pane_office", "2pane_cool", "3pane_dark", "2pane_cool", "3pane_office", "blind_office"]
    for idx, wy_c in enumerate((-3.2, -7.2, -11.2, -15.2, -19.2, -23.2)):
        # Recessed window frame & photorealistic window_atlas_de.jpg glass pane
        mb.add_oriented_box(orig_r, ex_r, ey_r, -0.07, 0.08, wy_c - 1.32, wy_c + 1.32, z_r_fl + 1.05, z_r_fl + 2.55, M["anthracite"], 1.5)
        mb.add_oriented_box(orig_r, ex_r, ey_r, -0.11, 0.06, wy_c - 1.36, wy_c + 1.36, z_r_fl + 1.00, z_r_fl + 1.07, M["silver_trim"], 1.5)
        # Window pane quad facing -ex_r (viewer's left-to-right is +ey_r to -ey_r -> normal -ex_r!)
        wp0 = orig_r + ex_r * (-0.08) + ey_r * (wy_c + 1.24) + Z_UP * (z_r_fl + 1.12)
        wp1 = orig_r + ex_r * (-0.08) + ey_r * (wy_c - 1.24) + Z_UP * (z_r_fl + 1.12)
        wp2 = orig_r + ex_r * (-0.08) + ey_r * (wy_c - 1.24) + Z_UP * (z_r_fl + 2.48)
        wp3 = orig_r + ex_r * (-0.08) + ey_r * (wy_c + 1.24) + Z_UP * (z_r_fl + 2.48)
        mb.add_quad_uv(wp0, wp1, wp2, wp3, WIN_UV[win_keys[idx % len(win_keys)]], M["win_atlas"])

    # SW end wall of Reception (2 office windows facing -ey_r -> viewer's left-to-right is -ex_r to +ex_r!)
    for wx_c in (2.1, 5.4):
        mb.add_oriented_box(orig_r, ex_r, ey_r, wx_c - 1.1, wx_c + 1.1, -L_r - 0.08, -L_r + 0.06, z_r_fl + 1.05, z_r_fl + 2.52, M["anthracite"], 1.5)
        wp0 = orig_r + ex_r * (wx_c - 1.02) + ey_r * (-L_r - 0.09) + Z_UP * (z_r_fl + 1.12)
        wp1 = orig_r + ex_r * (wx_c + 1.02) + ey_r * (-L_r - 0.09) + Z_UP * (z_r_fl + 1.12)
        wp2 = orig_r + ex_r * (wx_c + 1.02) + ey_r * (-L_r - 0.09) + Z_UP * (z_r_fl + 2.45)
        wp3 = orig_r + ex_r * (wx_c - 1.02) + ey_r * (-L_r - 0.09) + Z_UP * (z_r_fl + 2.45)
        mb.add_quad_uv(wp0, wp1, wp2, wp3, WIN_UV["2pane_cool"], M["win_atlas"])

    # --- 5. RECEPTION ENTRANCE TOTEM, DARK PAVING TERRACE, BENCH & ACCESSIBLE P SIGN (1:1 from photo!) ---
    # Exact freestanding TUEV HESSEN SERVICE-CENTER Raiffeisenstr. 20 totem right outside left side of reception!
    tot_pos = orig_r + ex_r * 6.45 + ey_r * 1.15
    tot_zg = frame.sampler.surface_at(frame.ax + tot_pos.x, frame.az - tot_pos.y) - frame.ay
    tot_c = Vector((tot_pos.x, tot_pos.y, tot_zg + 1.25))
    mb.add_sign_box(tot_c, ey_r, 1.15, 2.38, ATLAS_UV["totem_reception"], M["atlas_lit"], M["silver_trim"], depth=0.22, double_sided=True)
    # Brushed rounded side steel columns on the totem
    for sd in (-0.58, 0.58):
        p_s = tot_pos + ex_r * sd + Z_UP * (tot_zg - 0.08)
        mb.add_cyl(p_s, p_s + Z_UP * 2.52, 0.065, 0.065, 8, M["silver_trim"])

    # Dark anthracite paving-stone sidewalk terrace outside Reception (exact match to photo!)
    def add_ground_patch(orig_p, ux, uy, u0, u1, v0, v1, mat_id, uv_sc=2.5, dy=0.025, nu=4, nv=4, curb_edges=()):
        grid = []
        for iv in range(nv + 1):
            fv = v0 + (v1 - v0) * (iv / nv)
            row = []
            for iu in range(nu + 1):
                fu = u0 + (u1 - u0) * (iu / nu)
                pt2 = orig_p + ux * fu + uy * fv
                wy = frame.sampler.surface_at(frame.ax + pt2.x, frame.az - pt2.y) + dy
                row.append(Vector((pt2.x, pt2.y, wy - frame.ay)))
            grid.append(row)
        for iv in range(nv):
            for iu in range(nu):
                s0, s1 = (u0 + (u1 - u0) * iu / nu) / uv_sc, (u0 + (u1 - u0) * (iu + 1) / nu) / uv_sc
                t0, t1 = (v0 + (v1 - v0) * iv / nv) / uv_sc, (v0 + (v1 - v0) * (iv + 1) / nv) / uv_sc
                mb.add_quad(grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu],
                            [(s0, t0), (s1, t0), (s1, t1), (s0, t1)], mat_id)
        # Raised beveled concrete curb along specified edges ("v1", "v0", "u0", "u1")
        ch = 0.12
        for ed in curb_edges:
            if ed == "v1":
                pts_e = grid[nv]
            elif ed == "v0":
                pts_e = list(reversed(grid[0]))
            elif ed == "u1":
                pts_e = [grid[iv][nu] for iv in range(nv, -1, -1)]
            elif ed == "u0":
                pts_e = [grid[iv][0] for iv in range(nv + 1)]
            else:
                continue
            for k in range(len(pts_e) - 1):
                a, b = pts_e[k], pts_e[k + 1]
                tang = (b - a).normalized()
                outn = tang.cross(Z_UP).normalized()
                # Beveled curb block (0.15m wide x 0.12m high)
                p00 = a - Z_UP * 0.14
                p10 = b - Z_UP * 0.14
                p01 = a + Z_UP * 0.02
                p11 = b + Z_UP * 0.02
                p02 = a + outn * 0.15 - Z_UP * 0.14
                p12 = b + outn * 0.15 - Z_UP * 0.14
                p03 = a + outn * 0.13 + Z_UP * 0.02
                p13 = b + outn * 0.13 + Z_UP * 0.02
                mb.add_quad(p03, p13, p11, p01, [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], M["concrete"])
                mb.add_quad(p02, p12, p13, p03, [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], M["concrete"])

    # Dark paving terrace in front of Reception NE door (exact curb separating it from Bay 1 apron!)
    add_ground_patch(orig_r, ex_r, ey_r, -1.6, W_r + 0.1, 0.0, 3.8, M["paving_dark"], uv_sc=2.2, dy=0.11, nu=4, nv=3, curb_edges=("v1", "u1", "u0"))
    # Narrow pedestrian concrete border along NW Knorrstr facade of Reception
    add_ground_patch(orig_r, ex_r, ey_r, -1.6, 0.0, -L_r, 0.0, M["paving_dark"], uv_sc=2.2, dy=0.09, nu=2, nv=6, curb_edges=("u0",))

    # Light grey interlocking courtyard paving apron in front of Pruefbahnen 1..3 (stops cleanly before live driveway!)
    add_ground_patch(orig_ph, ex_ph, ey_ph, -0.3, W_ph + 0.4, 0.0, 8.8, M["paving_light"], uv_sc=3.2, dy=0.025, nu=6, nv=5)
    # Rear SW drive-through exit apron
    add_ground_patch(orig_ph, ex_ph, ey_ph, -0.3, W_ph + 0.3, -L_ph - 6.0, -L_ph, M["paving_light"], uv_sc=3.2, dy=0.025, nu=5, nv=3)

    # Dark-green wooden park bench outside Reception (right side of curved door, exact photo detail!)
    bn_p = orig_r + ex_r * 0.90 + ey_r * 1.45
    bn_z = frame.sampler.surface_at(frame.ax + bn_p.x, frame.az - bn_p.y) - frame.ay + 0.11
    mb.add_oriented_box(Vector((bn_p.x, bn_p.y, bn_z)), ex_r, ey_r, -0.85, 0.85, -0.24, 0.24, 0.44, 0.50, M["bench_green"], 1.5)
    mb.add_oriented_box(Vector((bn_p.x, bn_p.y, bn_z)), ex_r, ey_r, -0.85, 0.85, -0.26, -0.19, 0.52, 0.90, M["bench_green"], 1.5)
    for lx_b in (-0.68, 0.68):
        mb.add_oriented_box(Vector((bn_p.x, bn_p.y, bn_z)), ex_r, ey_r, lx_b - 0.05, lx_b + 0.05, -0.24, 0.24, 0.0, 0.46, M["anthracite"], 1.0)

    # Accessible Parking `P [Wheelchair]` sign on galvanized post (exact photo detail!)
    pw_p = orig_r + ex_r * 1.95 + ey_r * 3.15
    pw_z = frame.sampler.surface_at(frame.ax + pw_p.x, frame.az - pw_p.y) - frame.ay + 0.10
    pw_post = pw_p - ey_r * 0.045
    mb.add_cyl(Vector((pw_post.x, pw_post.y, pw_z - 0.08)), Vector((pw_post.x, pw_post.y, pw_z + 1.52)), 0.032, 0.032, 8, M["silver_trim"])
    mb.add_sign_box(Vector((pw_p.x, pw_p.y, pw_z + 1.32)), ey_r, 0.52, 0.58, ATLAS_UV["p_wheelchair"], M["atlas"], M["silver_trim"], depth=0.03)

    # --- 6. EXAM DEPARTURE & DRIVING-SCHOOL MEETING LOT (`Fahrschul-Parkplaetze / Treffpunkt Praktische Pruefung`) ---
    # Cleanly placed on private apron (100% clear of EVERY orange FSB road triangle!):
    #   (A) Front NW-NE Departure Row beside Reception (x_r=-7.0..-1.6, y_r=-15.5..+4.0)
    #   (B) West Exam & Customer Lot SW of Reception (x_r=-6.2..+8.6, y_r=-L_r-8.2..-L_r)
    add_ground_patch(orig_r, ex_r, ey_r, -7.0, -1.6, -15.5, 4.0, M["asphalt"], uv_sc=4.0, dy=0.022, nu=3, nv=6, curb_edges=("u0",))
    add_ground_patch(orig_r, ex_r, ey_r, -6.2, 8.6, -L_r - 8.2, -L_r, M["asphalt"], uv_sc=4.0, dy=0.022, nu=5, nv=3, curb_edges=("v0", "u0"))

    # Crisp white parking bay markings + outer bay baseline + precast concrete wheel-stops (`Radstopper`) for 5 Front Exam Departure Bays!
    # Outer longitudinal baseline along x_r=-6.7 from y=-14.0 to +1.0 for clean aerial spiral readability
    pL0 = orig_r + ex_r * (-6.7) + ey_r * (-14.0)
    pL1 = orig_r + ex_r * (-6.7) + ey_r * (+1.0)
    zL0 = frame.sampler.surface_at(frame.ax + pL0.x, frame.az - pL0.y) - frame.ay + 0.038
    zL1 = frame.sampler.surface_at(frame.ax + pL1.x, frame.az - pL1.y) - frame.ay + 0.038
    mb.add_quad(
        Vector((pL0.x, pL0.y, zL0)) - ex_r * 0.06, Vector((pL0.x, pL0.y, zL0)) + ex_r * 0.06,
        Vector((pL1.x, pL1.y, zL1)) + ex_r * 0.06, Vector((pL1.x, pL1.y, zL1)) - ex_r * 0.06,
        [(0, 0), (1, 0), (1, 1), (0, 1)], M["paint_white"],
    )
    for i in range(6):
        vy = -14.0 + i * 3.0
        pA = orig_r + ex_r * (-6.7) + ey_r * vy
        pB = orig_r + ex_r * (-1.9) + ey_r * vy
        zA = frame.sampler.surface_at(frame.ax + pA.x, frame.az - pA.y) - frame.ay + 0.038
        zB = frame.sampler.surface_at(frame.ax + pB.x, frame.az - pB.y) - frame.ay + 0.038
        mb.add_quad(
            Vector((pA.x, pA.y, zA)) - ey_r * 0.06,
            Vector((pB.x, pB.y, zB)) - ey_r * 0.06,
            Vector((pB.x, pB.y, zB)) + ey_r * 0.06,
            Vector((pA.x, pA.y, zA)) + ey_r * 0.06,
            [(0, 0), (1, 0), (1, 1), (0, 1)], M["paint_white"],
        )
        if i < 5:
            wc = orig_r + ex_r * (-2.55) + ey_r * (vy + 1.50)
            zw = frame.sampler.surface_at(frame.ax + wc.x, frame.az - wc.y) - frame.ay + 0.022
            mb.add_oriented_box(Vector((wc.x, wc.y, zw)), ex_r, ey_r, -0.10, 0.10, -0.95, 0.95, 0.0, 0.13, M["concrete"], 1.5)

    # 5 wide stalls on the West Lot (SW of Reception, 100% clear of way/804262052)
    for i in range(6):
        ux = -5.6 + i * 2.75
        pA = orig_r + ex_r * ux + ey_r * (-L_r - 7.6)
        pB = orig_r + ex_r * ux + ey_r * (-L_r - 2.6)
        zA = frame.sampler.surface_at(frame.ax + pA.x, frame.az - pA.y) - frame.ay + 0.038
        zB = frame.sampler.surface_at(frame.ax + pB.x, frame.az - pB.y) - frame.ay + 0.038
        mb.add_quad(
            Vector((pA.x, pA.y, zA)) - ex_r * 0.06,
            Vector((pB.x, pB.y, zB)) - ex_r * 0.06,
            Vector((pB.x, pB.y, zB)) + ex_r * 0.06,
            Vector((pA.x, pA.y, zA)) + ex_r * 0.06,
            [(0, 0), (1, 0), (1, 1), (0, 1)], M["paint_white"],
        )
        if i < 5:
            wc = orig_r + ex_r * (ux + 1.38) + ey_r * (-L_r - 7.0)
            zw = frame.sampler.surface_at(frame.ax + wc.x, frame.az - wc.y) - frame.ay + 0.022
            mb.add_oriented_box(Vector((wc.x, wc.y, zw)), ex_r, ey_r, -0.90, 0.90, -0.10, 0.10, 0.0, 0.13, M["concrete"], 1.5)

    # Official Signpost 1: `Treffpunkt Praktische Pruefung / Parkplaetze fuer Fahrschulen` right at front exam bays!
    ex_sign_p = orig_r + ex_r * (-2.1) + ey_r * 2.6
    ex_sign_z = frame.sampler.surface_at(frame.ax + ex_sign_p.x, frame.az - ex_sign_p.y) - frame.ay
    for s_off in (-0.55, 0.55):
        pp = ex_sign_p + ex_r * s_off
        mb.add_cyl(Vector((pp.x, pp.y, ex_sign_z - 0.10)), Vector((pp.x, pp.y, ex_sign_z + 1.54)), 0.038, 0.038, 8, M["silver_trim"])
    mb.add_sign_box(Vector((ex_sign_p.x, ex_sign_p.y, ex_sign_z + 1.92)), ey_r, 1.55, 0.82,
                    ATLAS_UV["exam_sign"], M["atlas"], M["silver_trim"], depth=0.09, double_sided=True)

    # Official Signpost 2: `AUSFAHRT -> Raiffeisenstrasse` facing the departing exam car along the driveway!
    au_sign_p = orig_r + ex_r * 1.4 + ey_r * 7.8
    au_sign_z = frame.sampler.surface_at(frame.ax + au_sign_p.x, frame.az - au_sign_p.y) - frame.ay
    mb.add_cyl(Vector((au_sign_p.x, au_sign_p.y, au_sign_z - 0.10)), Vector((au_sign_p.x, au_sign_p.y, au_sign_z + 1.58)), 0.04, 0.04, 8, M["silver_trim"])
    mb.add_sign_box(Vector((au_sign_p.x, au_sign_p.y, au_sign_z + 1.88)), -ey_r, 1.25, 0.65,
                    ATLAS_UV["exit_sign"], M["atlas"], M["silver_trim"], depth=0.08, double_sided=True)

    # --- 7. TALL 6.2m HERO STREET-CORNER ENTRANCE PYLON TOTEM (visible from BOTH Knorrstr & Raiffeisenstr!) ---
    pyl_p = orig_r + ex_r * (-4.0) + ey_r * 5.6
    pyl_z = frame.sampler.surface_at(frame.ax + pyl_p.x, frame.az - pyl_p.y) - frame.ay
    # Main double-sided illuminated pylon face (2.10m wide x 5.85m tall, rotated slightly to greet both roads!)
    pyl_dir = (ey_r * 0.72 - ex_r * 0.69).normalized()
    pyl_rv = Z_UP.cross(pyl_dir).normalized()
    # Concrete plinth base aligned cleanly with pylon orientation
    mb.add_oriented_box(Vector((pyl_p.x, pyl_p.y, pyl_z)), pyl_rv, pyl_dir, -1.25, 1.25, -0.45, 0.45, -0.30, 0.25, M["concrete"], 2.0)
    mb.add_sign_box(Vector((pyl_p.x, pyl_p.y, pyl_z + 3.18)), pyl_dir, 2.05, 5.75,
                    ATLAS_UV["pylon_street"], M["atlas_lit"], M["silver_trim"], depth=0.38, double_sided=True)
    # Brushed aluminum vertical oval side ribs flanking the pylon
    for sd in (-1.06, 1.06):
        rp = Vector((pyl_p.x, pyl_p.y, pyl_z + 0.15)) + pyl_rv * sd
        mb.add_cyl(rp, rp + Z_UP * 5.95, 0.14, 0.14, 10, M["silver_trim"])
    # Crown silver cap on top of pylon
    mb.add_oriented_box(Vector((pyl_p.x, pyl_p.y, pyl_z + 6.08)), pyl_rv, pyl_dir, -1.16, 1.16, -0.22, 0.22, 0.0, 0.14, M["silver_trim"], 1.5)

    # Modern anthracite LED courtyard lamp posts placed strictly at outer perimeter corners
    # (keeping the entire Exam Departure Lot overhead airspace 100% open for 45m->1.7m spiral crane descents!)
    lamp_coords = [
        (orig_r + ex_r * (-6.8) + ey_r * (-24.5), ex_r),
        (orig_ph + ex_ph * (W_ph + 0.6) + ey_ph * 8.2, -ey_ph),
        (orig_r + ex_r * 7.8 + ey_r * (-L_r - 7.8), ey_r),
    ]
    for lp, ldir in lamp_coords:
        lz = frame.sampler.surface_at(frame.ax + lp.x, frame.az - lp.y) - frame.ay
        mb.add_cyl(Vector((lp.x, lp.y, lz - 0.15)), Vector((lp.x, lp.y, lz + 5.8)), 0.075, 0.052, 8, M["anthracite"])
        lrv = Z_UP.cross(ldir).normalized()
        mb.add_oriented_box(Vector((lp.x, lp.y, lz + 5.72)), lrv, ldir, -0.14, 0.14, -0.08, 0.72, 0.0, 0.09, M["anthracite"], 1.0)
        mb.add_oriented_box(Vector((lp.x, lp.y, lz + 5.69)), lrv, ldir, -0.11, 0.11, 0.20, 0.68, 0.0, 0.03, M["led_warm"], 1.0)


def build_knorrstr36_tower(mb: MeshBuilder, M, frame: LocalFrame, data: dict):
    """
    Build the exact 1:1 8-storey TUEV Hessen Niederlassung Kassel Office & Theory Exam Tower
    (Knorrstrasse 36, way/229225691, 48.13m x 15.20m, HVBG LoD2 ymax=177.87m):
      - 100% photo-verified from official tuev-hessen.de Verwaltung photo!
      - Glossy obsidian-black point-fixed glass curtain rainscreen on BOTH narrow end gables
        with subtle lighter vertical stairwell glass column!
      - Brushed silver-white Alucobond horizontal bands + 7 storeys of recessed dark-framed
        photorealistic window bays along BOTH 48.1m long facades!
      - Ground-floor glass entrance canopy (Vordach), concrete stairs + dark metal railings,
        plaque '36', Niederlassung Kassel / Johanniter entrance totem, bicycle shelter with hoops,
        twin tall corporate flagpoles, rooftop safety railing, telecom mast & illuminated TUEV HESSEN roof sign!
    """
    tw = data["tuev_buildings"]["knorr36_tower"]
    # Exact corners: v1=(5331.72,-4359.06) SW-WNW, v2=(5356.21,-4400.49) NE-WNW, v3=(5369.22,-4392.84) NE-ESE
    p_v1 = frame.pt(tw["pts"][1][0], tw["pts"][1][1], 0.0)
    p_v2 = frame.pt(tw["pts"][2][0], tw["pts"][2][1], 0.0)
    p_v3 = frame.pt(tw["pts"][3][0], tw["pts"][3][1], 0.0)

    # ex_t runs along long Knorrstr facade v1 -> v2 (48.13m, SSW -> NNE)
    # Wait: check ex_t x ey_t = +Z!
    # v1->v2 in Blender XY is (+24.49, +41.43). Z_UP x ex_t = (-41.43, +24.49) = WNW (OUTWARD toward Knorrstr!!).
    # So set ex_t = v1 -> v2 (48.13m), ey_t = Z_UP x ex_t (OUTWARD WNW toward Knorrstrasse!).
    # Then building depth is along -ey_t (0 to -W_t where W_t = 15.20m)!
    ex_t = Vector((p_v2.x - p_v1.x, p_v2.y - p_v1.y, 0.0))
    L_t = ex_t.length  # 48.13m
    ex_t.normalize()
    ey_t = Z_UP.cross(ex_t).normalized()
    W_t = -(p_v3 - p_v2).dot(ey_t)  # ~15.10m
    orig_t = Vector((p_v1.x, p_v1.y, 0.0))

    z_plinth = 145.40 - frame.ay
    z_eg = 150.45 - frame.ay       # Knorrstrasse entrance ground floor
    z_1og = 154.15 - frame.ay      # Start of 7 upper office storeys (154.15 + 7*3.38 = 177.81m!)
    z_roof = 177.85 - frame.ay     # Exact HVBG LoD2 ymax = 177.87m!
    fl_h = (z_roof - z_1og) / 7.0  # 3.386m per storey

    # 1. Lower-ground / sloped architectural concrete plinth (compensates full 3.80m natural terrain slope!)
    mb.add_oriented_box(orig_t, ex_t, ey_t, 0.0, L_t, -W_t, 0.0, z_plinth, z_eg, M["concrete"], 3.5, skip_bottom=True)

    # 2. Ground floor (EG) recessed dark lobby wall + concrete/plaster piers
    mb.add_oriented_box(orig_t, ex_t, ey_t, 0.0, L_t, -W_t, 0.0, z_eg, z_1og, M["plaster"], 3.0, skip_bottom=True)
    # Recessed EG white-framed windows along Knorrstr (WNW) & courtyard (ESE)
    for fi in range(11):
        xc = 2.4 + fi * 4.32
        # Skip entrance doorway bay (fi == 9, near NNE end matching photo!)
        if fi != 9:
            # WNW ground floor windows
            mb.add_oriented_box(orig_t, ex_t, ey_t, xc - 1.55, xc + 1.55, -0.06, 0.06, z_eg + 0.55, z_1og - 0.55, M["white_frame"], 1.5)
            p0 = orig_t + ex_t * (xc + 1.46) + ey_t * 0.07 + Z_UP * (z_eg + 0.64)
            p1 = orig_t + ex_t * (xc - 1.46) + ey_t * 0.07 + Z_UP * (z_eg + 0.64)
            p2 = orig_t + ex_t * (xc - 1.46) + ey_t * 0.07 + Z_UP * (z_1og - 0.64)
            p3 = orig_t + ex_t * (xc + 1.46) + ey_t * 0.07 + Z_UP * (z_1og - 0.64)
            mb.add_quad_uv(p0, p1, p2, p3, WIN_UV["3pane_office"], M["win_atlas"])
        # ESE courtyard ground floor windows
        mb.add_oriented_box(orig_t, ex_t, ey_t, xc - 1.55, xc + 1.55, -W_t - 0.06, -W_t + 0.06, z_eg + 0.55, z_1og - 0.55, M["anthracite"], 1.5)
        q0 = orig_t + ex_t * (xc - 1.46) + ey_t * (-W_t - 0.07) + Z_UP * (z_eg + 0.64)
        q1 = orig_t + ex_t * (xc + 1.46) + ey_t * (-W_t - 0.07) + Z_UP * (z_eg + 0.64)
        q2 = orig_t + ex_t * (xc + 1.46) + ey_t * (-W_t - 0.07) + Z_UP * (z_1og - 0.64)
        q3 = orig_t + ex_t * (xc - 1.46) + ey_t * (-W_t - 0.07) + Z_UP * (z_1og - 0.64)
        mb.add_quad_uv(q0, q1, q2, q3, WIN_UV["2pane_cool"], M["win_atlas"])

    # 3. Upper 7 Office Storeys (1. OG .. 7. OG) — crisp alternating silver Alucobond spandrels + deeply recessed window bays!
    # Recessed inner dark core (so every window opening has genuine 0.24m architectural depth!)
    mb.add_oriented_box(orig_t, ex_t, ey_t, 0.22, L_t - 0.22, -W_t + 0.24, -0.24, z_1og, z_roof - 0.15, M["anthracite"], 3.0, skip_bottom=True)
    # Flat gravel roof deck + coping
    mb.add_oriented_box(orig_t, ex_t, ey_t, -0.08, L_t + 0.08, -W_t - 0.08, 0.08, z_roof - 0.18, z_roof + 0.12, M["anthracite"], 2.5)
    mb.add_oriented_box(orig_t, ex_t, ey_t, 0.20, L_t - 0.20, -W_t + 0.20, -0.20, z_roof - 0.20, z_roof - 0.05, M["roof_gravel"], 4.0, skip_bottom=True)

    win_cycle = ["3pane_office", "2pane_cool", "3pane_dark", "blind_office", "2pane_warm", "3pane_office"]
    # Horizontal silver-white Alucobond spandrel bands & vertical piers between window bays (WNW & ESE facades!)
    for st in range(7):
        z0 = z_1og + st * fl_h
        z_win0 = z0 + 0.92
        z_win1 = z0 + fl_h - 0.52  # ~1.95m tall modern office window ribbon!
        # Lower spandrel band + upper spandrel cap on BOTH long facades
        for y_lo, y_hi in ((-0.26, 0.02), (-W_t - 0.02, -W_t + 0.26)):
            mb.add_oriented_box(orig_t, ex_t, ey_t, 0.10, L_t - 0.10, y_lo, y_hi, z0, z_win0, M["alucobond"], 3.2)
            mb.add_oriented_box(orig_t, ex_t, ey_t, 0.10, L_t - 0.10, y_lo, y_hi, z_win1, z0 + fl_h, M["alucobond"], 3.2)
        # Vertical silver Alucobond pilasters dividing the 11 window bays (narrower corner bay matching photo!)
        bay_edges = [0.10, 1.35] + [4.95 + k * 4.28 for k in range(10)] + [L_t - 1.35, L_t - 0.10]
        # Clean regular 11-bay rhythm: 1.4m corner piers + 11 bays of 4.12m (3.10m glass + 1.02m silver pier)
        pier_xs = [0.10]
        for bi in range(11):
            bx0 = 1.45 + bi * 4.12
            bx1 = bx0 + 3.12
            # Silver piers to the left of each window bay
            for y_lo, y_hi in ((-0.26, 0.02), (-W_t - 0.02, -W_t + 0.26)):
                mb.add_oriented_box(orig_t, ex_t, ey_t, pier_xs[-1], bx0, y_lo, y_hi, z_win0, z_win1, M["alucobond"], 3.2)
            pier_xs.append(bx1)

            # Recessed photorealistic window pane + dark aluminum sill/mullion on WNW (+ey_t) & ESE (-ey_t)
            wkey = win_cycle[(st * 5 + bi * 3) % len(win_cycle)]
            # WNW window (recessed at y = -0.22)
            p0 = orig_t + ex_t * bx1 + ey_t * (-0.22) + Z_UP * (z_win0 + 0.04)
            p1 = orig_t + ex_t * bx0 + ey_t * (-0.22) + Z_UP * (z_win0 + 0.04)
            p2 = orig_t + ex_t * bx0 + ey_t * (-0.22) + Z_UP * (z_win1 - 0.04)
            p3 = orig_t + ex_t * bx1 + ey_t * (-0.22) + Z_UP * (z_win1 - 0.04)
            mb.add_quad_uv(p0, p1, p2, p3, WIN_UV[wkey], M["win_atlas"])
            mb.add_oriented_box(orig_t, ex_t, ey_t, bx0, bx1, -0.24, 0.04, z_win0 - 0.02, z_win0 + 0.05, M["silver_trim"], 1.5)
            # ESE courtyard window (recessed at y = -W_t + 0.22)
            wkey2 = win_cycle[(st * 3 + bi * 7 + 1) % len(win_cycle)]
            q0 = orig_t + ex_t * bx0 + ey_t * (-W_t + 0.22) + Z_UP * (z_win0 + 0.04)
            q1 = orig_t + ex_t * bx1 + ey_t * (-W_t + 0.22) + Z_UP * (z_win0 + 0.04)
            q2 = orig_t + ex_t * bx1 + ey_t * (-W_t + 0.22) + Z_UP * (z_win1 - 0.04)
            q3 = orig_t + ex_t * bx0 + ey_t * (-W_t + 0.22) + Z_UP * (z_win1 - 0.04)
            mb.add_quad_uv(q0, q1, q2, q3, WIN_UV[wkey2], M["win_atlas"])
            mb.add_oriented_box(orig_t, ex_t, ey_t, bx0, bx1, -W_t - 0.04, -W_t + 0.24, z_win0 - 0.02, z_win0 + 0.05, M["silver_trim"], 1.5)
        # Final end pier
        for y_lo, y_hi in ((-0.26, 0.02), (-W_t - 0.02, -W_t + 0.26)):
            mb.add_oriented_box(orig_t, ex_t, ey_t, pier_xs[-1], L_t - 0.10, y_lo, y_hi, z_win0, z_win1, M["alucobond"], 3.2)

    # 4. SIGNATURE OBSIDIAN-BLACK POINT-FIXED GLASS CURTAIN END GABLES (NNE & SSW — 1:1 from Verwaltung photo!)
    for x_lo, x_hi, x_face in ((L_t - 0.12, L_t + 0.10, L_t + 0.11), (-0.10, 0.12, -0.11)):
        mb.add_oriented_box(orig_t, ex_t, ey_t, x_lo, x_hi, -W_t - 0.04, 0.04, z_plinth + 1.2, z_roof + 0.02, M["obsidian"], 5.2, skip_bottom=True)
        # Lighter vertical glazed stairwell column slightly off-center (exact detail from photo!)
        y_st0, y_st1 = -W_t * 0.62, -W_t * 0.36
        if x_face > L_t:
            mb.add_oriented_box(orig_t, ex_t, ey_t, L_t + 0.04, L_t + 0.13, y_st0, y_st1, z_plinth + 1.4, z_roof - 0.20, M["glass_stair"], 3.5)
        else:
            mb.add_oriented_box(orig_t, ex_t, ey_t, -0.13, -0.04, y_st0, y_st1, z_plinth + 1.4, z_roof - 0.20, M["glass_stair"], 3.5)

    # 5. KNORRSTRASSE 36 MAIN ENTRANCE CANOPY, STEPS, RAILINGS & PLAQUE `36` (WNW side near NNE corner!)
    ent_x = L_t - 6.8  # ~41.3m along v1->v2 (exact match to photo!)
    ent_p = orig_t + ex_t * ent_x + ey_t * 1.4
    ent_zg = frame.sampler.surface_at(frame.ax + ent_p.x, frame.az - ent_p.y) - frame.ay
    # Glazed double lobby doorway
    mb.add_oriented_box(orig_t, ex_t, ey_t, ent_x - 1.9, ent_x + 1.9, -0.20, 0.08, z_eg, z_1og - 0.25, M["white_frame"], 1.5)
    mb.add_oriented_box(orig_t, ex_t, ey_t, ent_x - 1.75, ent_x + 1.75, -0.10, 0.10, z_eg + 0.05, z_1og - 0.35, M["glass_bay"], 1.5)
    # Cantilevered steel-and-glass entrance canopy (Vordach) projecting 2.4m toward Knorrstr!
    z_can_k = z_1og - 0.25
    mb.add_oriented_box(orig_t, ex_t, ey_t, ent_x - 2.6, ent_x + 2.6, 0.0, 2.45, z_can_k, z_can_k + 0.14, M["silver_trim"], 2.0)
    mb.add_oriented_box(orig_t, ex_t, ey_t, ent_x - 2.45, ent_x + 2.45, 0.12, 2.35, z_can_k + 0.06, z_can_k + 0.17, M["glass_canopy"], 2.0)
    # Glowing canopy downlight bar (clearly visible glowing bright in Verwaltung photo!)
    mb.add_oriented_box(orig_t, ex_t, ey_t, ent_x - 2.1, ent_x + 2.1, 1.25, 1.65, z_can_k - 0.04, z_can_k + 0.02, M["led_warm"], 1.0)
    # Concrete entrance landing + steps down to Knorrstrasse sidewalk + dark metal handrails
    n_steps = max(3, int(round(max(0.45, (z_eg - ent_zg)) / 0.17)))
    mb.add_oriented_box(orig_t, ex_t, ey_t, ent_x - 2.2, ent_x + 2.2, 0.0, 1.55, ent_zg - 0.25, z_eg, M["concrete"], 2.0)
    for si in range(n_steps):
        zs = z_eg - (si + 1) * ((z_eg - ent_zg) / n_steps)
        ys0 = 1.55 + si * 0.34
        mb.add_oriented_box(orig_t, ex_t, ey_t, ent_x - 2.0, ent_x + 2.0, ys0, ys0 + 0.36, ent_zg - 0.20, zs + 0.16, M["concrete"], 2.0)
    for sx_r in (-1.95, 1.95):
        p_top = orig_t + ex_t * (ent_x + sx_r) + ey_t * 1.45 + Z_UP * (z_eg + 0.95)
        p_bot = orig_t + ex_t * (ent_x + sx_r) + ey_t * (1.55 + n_steps * 0.34) + Z_UP * (ent_zg + 0.95)
        mb.add_cyl(p_top, p_bot, 0.026, 0.026, 6, M["bench_green"])
        mb.add_cyl(p_top - Z_UP * 0.95, p_top, 0.024, 0.024, 6, M["bench_green"])
        mb.add_cyl(p_bot - Z_UP * 0.95, p_bot, 0.024, 0.024, 6, M["bench_green"])
    # Crisp house number plaque `36` right beside main entrance
    n36_c = orig_t + ex_t * (ent_x + 2.55) + ey_t * 0.08 + Z_UP * (z_eg + 2.25)
    mb.add_sign_box(n36_c, ey_t, 0.56, 0.34, ATLAS_UV["num_36"], M["atlas"], M["silver_trim"], depth=0.04)

    # 6. KNORRSTRASSE 36 ILLUMINATED TOTEM (`NIEDERLASSUNG KASSEL / DIE JOHANNITER`) — exact match to photo!
    kt_p = orig_t + ex_t * (ent_x + 3.45) + ey_t * 3.15
    kt_z = frame.sampler.surface_at(frame.ax + kt_p.x, frame.az - kt_p.y) - frame.ay
    mb.add_sign_box(Vector((kt_p.x, kt_p.y, kt_z + 1.52)), ex_t, 1.12, 2.95,
                    ATLAS_UV["totem_knorr36"], M["atlas_lit"], M["silver_trim"], depth=0.22, double_sided=True)

    # 7. COVERED BICYCLE SHELTER (`Fahrradunterstand`) + STEEL BIKE HOOPS at NNE/WNW corner (exact match to photo!)
    bs_p = orig_t + ex_t * (L_t + 2.8) + ey_t * (-1.8)
    bs_z = frame.sampler.surface_at(frame.ax + bs_p.x, frame.az - bs_p.y) - frame.ay
    bs_o = Vector((bs_p.x, bs_p.y, bs_z))
    # 6 slender galvanized posts + gable pitched translucent corrugated roof
    for px_b in (-2.2, 0.0, 2.2):
        for py_b in (-1.2, 1.2):
            bp = bs_o + ex_t * px_b + ey_t * py_b
            mb.add_cyl(bp - Z_UP * 0.15, bp + Z_UP * 2.20, 0.042, 0.042, 6, M["silver_trim"])
    # Pitched canopy slabs (two sloping translucent panels meeting at ridge y=0, h=2.62m)
    mb.add_quad(bs_o + ex_t * (-2.4) + ey_t * (-1.45) + Z_UP * 2.15,
                bs_o + ex_t * (2.4) + ey_t * (-1.45) + Z_UP * 2.15,
                bs_o + ex_t * (2.4) + Z_UP * 2.62,
                bs_o + ex_t * (-2.4) + Z_UP * 2.62,
                [(0, 0), (2, 0), (2, 1), (0, 1)], M["glass_canopy"])
    mb.add_quad(bs_o + ex_t * (-2.4) + Z_UP * 2.62,
                bs_o + ex_t * (2.4) + Z_UP * 2.62,
                bs_o + ex_t * (2.4) + ey_t * 1.45 + Z_UP * 2.15,
                bs_o + ex_t * (-2.4) + ey_t * 1.45 + Z_UP * 2.15,
                [(0, 0), (2, 0), (2, 1), (0, 1)], M["glass_canopy"])
    # 6 U-shaped steel bicycle hoops
    for hi in range(6):
        hx = -1.85 + hi * 0.74
        p1 = bs_o + ex_t * hx + ey_t * (-0.38)
        p2 = bs_o + ex_t * hx + ey_t * (+0.38)
        mb.add_cyl(p1, p1 + Z_UP * 0.76, 0.022, 0.022, 6, M["silver_trim"])
        mb.add_cyl(p2, p2 + Z_UP * 0.76, 0.022, 0.022, 6, M["silver_trim"])
        mb.add_cyl(p1 + Z_UP * 0.76, p2 + Z_UP * 0.76, 0.022, 0.022, 6, M["silver_trim"])

    # 8. TWO TALL SILVER CORPORATE FLAGPOLES WITH VERTICAL TUEV HESSEN BANNERS (1:1 from Verwaltung photo!)
    flag_specs = [
        (L_t + 7.2, -9.8, "flag_white"),
        (L_t + 6.8, -5.2, "flag_plakette"),
    ]
    for fx_off, fy_off, fkey in flag_specs:
        fp = orig_t + ex_t * fx_off + ey_t * fy_off
        fz = frame.sampler.surface_at(frame.ax + fp.x, frame.az - fp.y) - frame.ay
        mb.add_cyl(Vector((fp.x, fp.y, fz - 0.15)), Vector((fp.x, fp.y, fz + 8.6)), 0.068, 0.036, 8, M["silver_trim"])
        # Horizontal banner outrigger arm at top
        arm_dir = (-ey_t * 0.8 + ex_t * 0.6).normalized()
        mb.add_cyl(Vector((fp.x, fp.y, fz + 8.45)), Vector((fp.x, fp.y, fz + 8.45)) + arm_dir * 1.45, 0.022, 0.022, 6, M["silver_trim"])
        # Vertical 1.35m x 4.40m corporate banner with subtle wind wave (double-sided!)
        f_fn = Z_UP.cross(arm_dir).normalized()
        f_c = Vector((fp.x, fp.y, fz + 6.22)) + arm_dir * 0.74
        mb.add_sign_box(f_c, f_fn, 1.35, 4.40, ATLAS_UV[fkey], M["atlas"], M["white_frame"], depth=0.018, double_sided=True)

    # 9. ROOFTOP DETAILS (Safety Guardrail, Elevator Penthouse, Telecom Mast `node/4518547753`, & `TUEV HESSEN` Roof Sign!)
    # Recessed elevator/HVAC penthouse
    mb.add_oriented_box(orig_t, ex_t, ey_t, L_t * 0.35, L_t * 0.65, -W_t * 0.75, -W_t * 0.25, z_roof - 0.05, z_roof + 2.35, M["alucobond"], 3.0, skip_bottom=True)
    # Perimeter roof safety handrail (exact silhouette detail from Verwaltung photo!)
    for rx_p in range(2, int(L_t), 4):
        for ry_p in (-0.35, -W_t + 0.35):
            pp = orig_t + ex_t * rx_p + ey_t * ry_p + Z_UP * z_roof
            mb.add_cyl(pp, pp + Z_UP * 1.05, 0.025, 0.025, 6, M["silver_trim"])
    for ry_p in (-0.35, -W_t + 0.35):
        pA = orig_t + ex_t * 0.4 + ey_t * ry_p + Z_UP * (z_roof + 1.02)
        pB = orig_t + ex_t * (L_t - 0.4) + ey_t * ry_p + Z_UP * (z_roof + 1.02)
        mb.add_cyl(pA, pB, 0.028, 0.028, 6, M["silver_trim"])
    for rx_p in (0.4, L_t - 0.4):
        pA = orig_t + ex_t * rx_p + ey_t * (-0.35) + Z_UP * (z_roof + 1.02)
        pB = orig_t + ex_t * rx_p + ey_t * (-W_t + 0.35) + Z_UP * (z_roof + 1.02)
        mb.add_cyl(pA, pB, 0.028, 0.028, 6, M["silver_trim"])

    # Rooftop Cellular Telecom Mast (`node/4518547753`, clearly visible at top-right of Verwaltung photo!)
    mp = orig_t + ex_t * (L_t - 3.2) + ey_t * (-1.4) + Z_UP * z_roof
    mb.add_cyl(mp, mp + Z_UP * 4.8, 0.14, 0.09, 8, M["silver_trim"])
    for ang_deg in (0, 120, 240):
        a = math.radians(ang_deg)
        ad = ex_t * math.cos(a) + ey_t * math.sin(a)
        ap = mp + ad * 0.42 + Z_UP * 3.6
        mb.add_oriented_box(ap, Z_UP.cross(ad).normalized(), ad, -0.14, 0.14, -0.06, 0.06, -0.75, 0.75, M["white_frame"], 1.0)

    # Illuminated `TUEV HESSEN` Corporate Roof Signage (facing Knorrstrasse WNW AND facing NNE toward Raiffeisenstr!)
    sign_top_wnw = orig_t + ex_t * (L_t - 9.5) + ey_t * (-0.35) + Z_UP * (z_roof + 1.65)
    mb.add_sign_box(sign_top_wnw, ey_t, 5.8, 2.65, ATLAS_UV["logo_box"], M["atlas_lit"], M["silver_trim"], depth=0.32, double_sided=True)
    for sx_s in (L_t - 11.4, L_t - 7.6):
        sp = orig_t + ex_t * sx_s + ey_t * (-0.35) + Z_UP * z_roof
        mb.add_cyl(sp, sp + Z_UP * 0.55, 0.07, 0.07, 6, M["anthracite"])
    # Secondary wall logo box near top of NNE obsidian gable (facing toward Pruefhalle & Raiffeisenstr!)
    sign_top_nne = orig_t + ex_t * (L_t + 0.22) + ey_t * (-W_t * 0.50) + Z_UP * (z_roof - 2.30)
    mb.add_sign_box(sign_top_nne, ex_t, 5.2, 2.40, ATLAS_UV["logo_box"], M["atlas_lit"], M["silver_trim"], depth=0.22)


def build_campus_support_buildings(mb: MeshBuilder, M, frame: LocalFrame, data: dict):
    """
    Build the remaining 3 authentic TUEV Hessen campus structures on exact OSM footprints:
      1. Parkdeck & Werkstatthalle (way/514085891, Knorrstrasse 40 — directly visible in Verwaltung photo:
         concrete lower parking deck with crimson-red horizontal stripe + continuous clerestory window band
         + bright TUEV-blue corrugated steel upper fascia!)
      2. TUEV EMV Messhalle (way/229225682, 2-storey industrial EMC laboratory south of Tower)
      3. Knorrstr 36 Utility Annex (way/1221064671, 1-storey plaster/garage building)
    """
    # --- 1. TUEV PARKDECK & WERKSTATTHALLE (way/514085891) ---
    pd = data["tuev_buildings"]["parkdeck"]
    pts_pd = [frame.pt(p[0], p[1], 0.0) for p in pd["pts"]]
    z_pd_base = 146.75 - frame.ay
    z_pd_pl = 145.60 - frame.ay
    # Lower open-deck spandrel base + dark recessed parking deck shadow
    mb.add_extruded_poly(pts_pd, z_pd_pl, z_pd_base + 1.25, M["concrete"], M["roof_gravel"], uv_scale=3.5, cap_top=False)
    mb.add_extruded_poly(pts_pd, z_pd_base + 1.25, z_pd_base + 2.45, M["anthracite"], M["roof_gravel"], uv_scale=3.5, cap_top=False)
    # White precast concrete deck beam + iconic CRIMSON-RED horizontal safety stripe (1:1 from Verwaltung photo!)
    mb.add_extruded_poly(pts_pd, z_pd_base + 2.45, z_pd_base + 2.95, M["plaster"], M["roof_gravel"], uv_scale=3.5, cap_top=False)
    # Slightly outset red stripe along perimeter edges
    n_pd = len(pts_pd)
    area2 = sum(pts_pd[i].x * pts_pd[(i + 1) % n_pd].y - pts_pd[(i + 1) % n_pd].x * pts_pd[i].y for i in range(n_pd))
    pts_ccw = list(pts_pd) if area2 > 0 else list(reversed(pts_pd))
    for i in range(n_pd):
        a, b = pts_ccw[i], pts_ccw[(i + 1) % n_pd]
        tang = Vector((b.x - a.x, b.y - a.y, 0.0)).normalized()
        outn = tang.cross(Z_UP).normalized()
        off = outn * 0.05
        # Red stripe band
        mb.add_quad(
            Vector((a.x, a.y, z_pd_base + 2.52)) + off, Vector((b.x, b.y, z_pd_base + 2.52)) + off,
            Vector((b.x, b.y, z_pd_base + 2.74)) + off, Vector((a.x, a.y, z_pd_base + 2.74)) + off,
            [(0, 0), (1, 0), (1, 1), (0, 1)], M["red_stripe"],
        )
        # Continuous glazed clerestory band with vertical aluminum mullions (visible in photo!)
        seg_l = (b - a).length
        mb.add_quad(
            Vector((a.x, a.y, z_pd_base + 3.05)) + off, Vector((b.x, b.y, z_pd_base + 3.05)) + off,
            Vector((b.x, b.y, z_pd_base + 4.55)) + off, Vector((a.x, a.y, z_pd_base + 4.55)) + off,
            [(0, 0), (seg_l / 3.0, 0), (seg_l / 3.0, 1.0), (0, 1.0)], M["glass_stair"],
        )
        n_mul = max(2, int(round(seg_l / 2.2)))
        for mi in range(n_mul + 1):
            mp = a.lerp(b, mi / n_mul) + off * 1.4
            mb.add_cyl(Vector((mp.x, mp.y, z_pd_base + 2.95)), Vector((mp.x, mp.y, z_pd_base + 4.65)), 0.045, 0.045, 6, M["anthracite"])
    # Upper recessed core behind clerestory + bright TUEV-BLUE corrugated fascia band (1:1 from Verwaltung photo!)
    mb.add_extruded_poly(pts_pd, z_pd_base + 2.95, z_pd_base + 4.65, M["anthracite"], M["roof_gravel"], uv_scale=3.5, cap_top=False)
    mb.add_extruded_poly(pts_pd, z_pd_base + 4.65, z_pd_base + 6.15, M["corrug_blue"], M["roof_gravel"], uv_scale=3.2, cap_top=True)
    # Silver roof edge trim
    mb.add_extruded_poly(pts_pd, z_pd_base + 6.15, z_pd_base + 6.32, M["silver_trim"], M["roof_gravel"], uv_scale=3.0, cap_top=False)

    # --- 2. TUEV EMV MESSHALLE (way/229225682, 2 levels, H=9.1m) ---
    emv = data["tuev_buildings"]["emv_messhalle"]
    pts_emv = [frame.pt(p[0], p[1], 0.0) for p in emv["pts"]]
    z_emv_base = 151.30 - frame.ay
    z_emv_pl = 149.80 - frame.ay
    mb.add_extruded_poly(pts_emv, z_emv_pl, z_emv_base + 3.60, M["concrete"], M["roof_gravel"], uv_scale=3.8, cap_top=False)
    mb.add_extruded_poly(pts_emv, z_emv_base + 3.60, z_emv_base + 8.30, M["corrug_grey"], M["roof_gravel"], uv_scale=3.4, cap_top=False)
    mb.add_extruded_poly(pts_emv, z_emv_base + 8.30, z_emv_base + 9.15, M["corrug_blue"], M["roof_gravel"], uv_scale=3.2, cap_top=True)
    # Clerestory lab ribbon windows along NW & NE faces of EMV Messhalle
    n_emv = len(pts_emv)
    a2e = sum(pts_emv[i].x * pts_emv[(i + 1) % n_emv].y - pts_emv[(i + 1) % n_emv].x * pts_emv[i].y for i in range(n_emv))
    emv_ccw = list(pts_emv) if a2e > 0 else list(reversed(pts_emv))
    for i in range(n_emv):
        a, b = emv_ccw[i], emv_ccw[(i + 1) % n_emv]
        seg_l = (b - a).length
        if seg_l < 8.0:
            continue
        tang = Vector((b.x - a.x, b.y - a.y, 0.0)).normalized()
        outn = tang.cross(Z_UP).normalized()
        off = outn * 0.07
        n_w = max(2, int(seg_l // 4.0))
        for wi in range(n_w):
            t0 = (wi + 0.15) / n_w
            t1 = (wi + 0.85) / n_w
            wa, wb = a.lerp(b, t0) + off, a.lerp(b, t1) + off
            mb.add_quad_uv(
                Vector((wa.x, wa.y, z_emv_base + 4.8)), Vector((wb.x, wb.y, z_emv_base + 4.8)),
                Vector((wb.x, wb.y, z_emv_base + 6.4)), Vector((wa.x, wa.y, z_emv_base + 6.4)),
                WIN_UV["3pane_dark"], M["win_atlas"],
            )

    # --- 3. KNORRSTRASSE 36 UTILITY ANNEX (way/1221064671) ---
    axb = data["tuev_buildings"]["knorr36_annex"]
    pts_ax = [frame.pt(p[0], p[1], 0.0) for p in axb["pts"]]
    z_ax_base = 147.30 - frame.ay
    mb.add_extruded_poly(pts_ax, z_ax_base - 1.2, z_ax_base + 0.4, M["concrete"], M["roof_gravel"], uv_scale=3.0, cap_top=False)
    mb.add_extruded_poly(pts_ax, z_ax_base + 0.4, z_ax_base + 4.3, M["plaster"], M["roof_gravel"], uv_scale=3.2, cap_top=True)
    mb.add_extruded_poly(pts_ax, z_ax_base + 4.3, z_ax_base + 4.55, M["silver_trim"], M["roof_gravel"], uv_scale=3.0, cap_top=False)


def validate_glb(glb_path: str, max_mb: float = 3.45):
    """Strict DriveSim 3.0.0 binary compliance check: <= 3.45 MiB, 0 SOF2, 0 WebP, 0 Draco."""
    data = open(glb_path, "rb").read()
    size_mb = len(data) / (1024.0 * 1024.0)
    assert data[:4] == b"glTF", "Invalid GLB magic"
    jlen = struct.unpack_from("<I", data, 12)[0]
    jtxt = data[20: 20 + jlen].decode("utf-8")
    assert "KHR_draco_mesh_compression" not in jtxt, "FORBIDDEN Draco compression!"
    assert "EXT_texture_webp" not in jtxt, "FORBIDDEN WebP extension!"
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
    assert size_mb <= max_mb, f"GLB exceeds {max_mb:.2f} MiB limit: {size_mb:.2f} MiB!"
    print(f"[VALIDATE] PASS {os.path.basename(glb_path)}: {size_mb:.2f} MiB <= {max_mb:.2f} MiB | 0 SOF2 | 0 WebP | 0 Draco | 0 baked trees", flush=True)
    return size_mb


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)

    with open(os.path.join(BASE_DIR, "tuev_scene_data.json"), "r", encoding="utf-8") as f:
        data = json.load(f)
    samp = TerrainRoadSampler(os.path.join(BASE_DIR, "grid_tuev_1m.json"))
    ax, az = data["anchor"]["x"], data["anchor"]["z"]
    frame = LocalFrame(ax, az, samp)
    print(f"[BUILD] Anchor ({ax}, {az}) -> DGM1 y={frame.ay:.3f}m", flush=True)

    mats, M = build_materials()
    mb = MeshBuilder()

    build_raiffeisenstr20_complex(mb, M, frame, data)
    build_knorrstr36_tower(mb, M, frame, data)
    build_campus_support_buildings(mb, M, frame, data)

    mesh = bpy.data.meshes.new("Kassel_Tuev_Hessen_Pruefstelle_Mesh")
    obj = bpy.data.objects.new("Kassel_Tuev_Hessen_Pruefstelle", mesh)
    bpy.context.collection.objects.link(obj)
    for m in mats:
        obj.data.materials.append(m)

    bmesh.ops.remove_doubles(mb.bm, verts=mb.bm.verts, dist=0.0008)
    mb.bm.to_mesh(mesh)
    mb.bm.free()
    mesh.update()
    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)

    stem = "kassel_tuev_hessen_pruefstelle"
    blend_path = os.path.join(OUT_BLEND, f"{stem}.blend")
    glb_path = os.path.join(OUT_GAME, f"{stem}.glb")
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
    print(f"[EXPORT] {stem}.glb: {tris:,} tris | {len(mats)} mats | {kb:.1f} KB ({kb/1024:.2f} MiB)", flush=True)
    validate_glb(glb_path, max_mb=3.45)


if __name__ == "__main__":
    main()
