#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Modular Builder for South Kassel Districts:
  1. kassel_niederzwehren_center.glb         (~260x220 m, Dennhaeuser Str. / Frankfurter Str. / Am Wehrturm)
  2. kassel_niederzwehren_north_frankfurter.glb (~240x300 m, Frankfurter Str. north past Usbeckstr./Knorrstr./Kiosk Anno 1900)
  3. kassel_brueckenhof_crossing.glb         (~180x180 m, Brueckenhofstr. / Hannah-Arendt-Str. / Untere Bornwiesenstr.)

Built strictly from exact HVBG LoD2 building footprints, 2 m FSB TileManager::heightAt
terrain grids, w/*.json.gz OSM road geometry, rails.json.gz KVG tram tracks, and
staged Google Street View / Satellite references.
Strictly baseline JPEG/PNG textures, 0 WebP, 0 Draco, <= 3.5 MB each, ZERO Cyrillic.
"""
import os
import sys
import json
import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300"
MESSE_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_messe_v300"
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
MESSE_TEX = os.path.join(MESSE_DIR, "textures")
OUT_BLEND = os.path.join(SCRIPT_DIR, "exports")
OUT_GAME = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
os.makedirs(OUT_BLEND, exist_ok=True)
os.makedirs(OUT_GAME, exist_ok=True)

MODELS_ROOT = "/home/user/Documents/driving-simulator.blend/models"
for d in (MODELS_ROOT, MESSE_DIR):
    if d not in sys.path:
        sys.path.insert(0, d)
import kvg_dfi_helper as kdfi
import build_kassel_messe as km1

ArchBuilder = km1.ArchBuilder
clear_scene = km1.clear_scene
make_pbr_mat = km1.make_pbr_mat
make_solid_mat = km1.make_solid_mat
add_ribbon_quad_strip = km1.add_ribbon_quad_strip
add_cobra_street_lamp = km1.add_cobra_street_lamp
add_deciduous_tree = km1.add_deciduous_tree
add_bush_cluster = km1.add_bush_cluster

# ==============================================================================
# EXACT SECTOR ANCHORS (matched to landmarks.json!)
# ==============================================================================
ANCHORS = {
    "kassel_niederzwehren_center":          (4716.07, -3582.10),
    "kassel_niederzwehren_north_frankfurter": (4760.00, -3845.00),
    "kassel_brueckenhof_crossing":          (3199.57, -2947.62),
}

# ==============================================================================
# EXACT BILINEAR TERRAIN SAMPLER (TileManager::heightAt from FSB grids)
# ==============================================================================
class TerrainGrid:
    def __init__(self, json_path: str):
        d = json.load(open(json_path, "r", encoding="utf-8"))
        self.x0 = float(d["x0"])
        self.z0 = float(d["z0"])
        self.step = float(d["step"])
        self.nx = int(d["nx"])
        self.nz = int(d["nz"])
        self.grid = d["grid"]

    def height_at(self, wx: float, wz: float) -> float:
        fx = (wx - self.x0) / self.step
        fz = (wz - self.z0) / self.step
        fx = max(0.0, min(self.nx - 1.0001, fx))
        fz = max(0.0, min(self.nz - 1.0001, fz))
        i0, j0 = int(fx), int(fz)
        tx, tz = fx - i0, fz - j0
        g = self.grid
        return (
            g[j0][i0] * (1 - tx) * (1 - tz)
            + g[j0][i0 + 1] * tx * (1 - tz)
            + g[j0 + 1][i0] * (1 - tx) * tz
            + g[j0 + 1][i0 + 1] * tx * tz
        )

    def road_y(self, wx: float, wz: float) -> float:
        return self.height_at(wx, wz) + 0.255


class LocalFrame:
    """
    DriveSim world (wx=East, wy=Up, wz=South) -> Blender local (bx=+dx, by=-dz, bz=+dy).
    Exports cleanly with export_yup=True to DriveSim (+X East, +Y Up, +Z South).
    """
    def __init__(self, ax: float, az: float, tgrid: TerrainGrid):
        self.ax = ax
        self.az = az
        self.tg = tgrid
        self.ay = tgrid.height_at(ax, az)

    def pt(self, wx: float, wz: float, wy: float) -> Vector:
        return Vector((wx - self.ax, -(wz - self.az), wy - self.ay))

    def terrain_pt(self, wx: float, wz: float, dy: float = 0.0) -> Vector:
        return self.pt(wx, wz, self.tg.height_at(wx, wz) + dy)

    def road_pt(self, wx: float, wz: float, dy: float = 0.0) -> Vector:
        return self.pt(wx, wz, self.tg.road_y(wx, wz) + dy)


# ==============================================================================
# SIGNAGE ATLAS UV TABLE (nz_sign_atlas.png, 2048x1024; v=0 bottom, v=1 top)
# ==============================================================================
ATLAS_UV = {
    "kvg_stop_dennhaeuser":   (0.002, 0.522, 0.238, 0.998),
    "kvg_dfi_led":            (0.252, 0.782, 0.518, 0.998),
    "stvo_267":               (0.252, 0.522, 0.378, 0.768),
    "stvo_250_anlieger":      (0.392, 0.522, 0.518, 0.768),
    "stvo_205":               (0.532, 0.762, 0.648, 0.998),
    "stvo_222":               (0.662, 0.762, 0.768, 0.998),
    "stvo_201":               (0.782, 0.762, 0.898, 0.998),
    "stvo_605":               (0.912, 0.524, 0.953, 0.998),
    "stvo_306":               (0.957, 0.762, 0.998, 0.998),
    "stvo_237":               (0.957, 0.522, 0.998, 0.748),
    "kvg_map":                (0.532, 0.522, 0.708, 0.748),
    "mural_blue":             (0.722, 0.522, 0.898, 0.748),
    "shop_kiosk_1900":        (0.002, 0.342, 0.318, 0.498),
    "shop_baeckerei":         (0.332, 0.342, 0.658, 0.498),
    "shop_apotheke":          (0.672, 0.342, 0.998, 0.498),
    "shop_cafe":              (0.002, 0.172, 0.318, 0.328),
    "shop_metzgerei":         (0.332, 0.172, 0.658, 0.328),
    "shop_friseur":           (0.672, 0.172, 0.998, 0.328),
    "plaque_elisabeth":       (0.002, 0.002, 0.328, 0.158),
    "plaque_gemeinde":        (0.342, 0.002, 0.658, 0.158),
    "street_brueckenhof":     (0.672, 0.082, 0.828, 0.158),
    "street_hannah":          (0.842, 0.082, 0.998, 0.158),
    "street_bornwiesen":      (0.672, 0.002, 0.828, 0.073),
    "street_dennhaeuser":     (0.842, 0.002, 0.998, 0.073),
}

Z_UP = Vector((0.0, 0.0, 1.0))


def add_front_relief_box(ab, center: Vector, size: Vector, yaw_b: float, mat_id: int,
                         uv_scale: float = 3.2, outward_y: float = 1.0,
                         cap_tb: bool = True, cap_lr: bool = True):
    """
    Ultra-compact O(1) direct bmesh 3D relief block skipping hidden back wall face!
    outward_y = +1 -> exposes +Y face; outward_y = -1 -> exposes -Y face.
    Saves 50-75% triangles on recessed piers, spandrels, sills & Fachwerk beams with ZERO visual loss!
    """
    dx, dy, dz = size.x * 0.5, size.y * 0.5, size.z * 0.5
    if dx <= 1e-4 or dy <= 1e-4 or dz <= 1e-4:
        return
    ca, sa = math.cos(yaw_b), math.sin(yaw_b)
    ux = Vector((ca, sa, 0.0)) * dx
    vy = Vector((-sa, ca, 0.0)) * dy
    wz = Vector((0.0, 0.0, dz))
    p0 = center - ux - vy - wz
    p1 = center + ux - vy - wz
    p2 = center + ux + vy - wz
    p3 = center - ux + vy - wz
    p4 = center - ux - vy + wz
    p5 = center + ux - vy + wz
    p6 = center + ux + vy + wz
    p7 = center - ux + vy + wz
    p_arr = (p0, p1, p2, p3, p4, p5, p6, p7)
    bm = ab.bm
    uv_l = ab.uv
    sx, sy, sz = size.x / uv_scale, size.y / uv_scale, size.z / uv_scale
    quads = []
    if outward_y < 0:
        quads.append(((0, 1, 5, 4), ((0, 0), (sx, 0), (sx, sz), (0, sz))))
    else:
        quads.append(((2, 3, 7, 6), ((0, 0), (sx, 0), (sx, sz), (0, sz))))
    if cap_lr:
        quads.append(((1, 2, 6, 5), ((0, 0), (sy, 0), (sy, sz), (0, sz))))
        quads.append(((3, 0, 4, 7), ((0, 0), (sy, 0), (sy, sz), (0, sz))))
    if cap_tb:
        quads.append(((4, 5, 6, 7), ((0, 0), (sx, 0), (sx, sy), (0, sy))))
        quads.append(((3, 2, 1, 0), ((0, 0), (sx, 0), (sx, sy), (0, sy))))
    vmap = {}
    for (a, b, c, d), uvs in quads:
        fvs = []
        for idx_p in (a, b, c, d):
            v = vmap.get(idx_p)
            if v is None:
                v = bm.verts.new(p_arr[idx_p])
                vmap[idx_p] = v
            fvs.append(v)
        f = bm.faces.new(fvs)
        f.material_index = mat_id
        f.smooth = False
        for lp, uv in zip(f.loops, uvs):
            lp[uv_l].uv = uv


def add_uv_box(ab, center: Vector, size: Vector, yaw_b: float, mat_id: int, uv_scale: float = 3.2):
    """O(1) direct bmesh oriented box (500x faster than bmesh.ops.create_cube) with world-metric UVs."""
    dx, dy, dz = size.x * 0.5, size.y * 0.5, size.z * 0.5
    if dx <= 1e-4 or dy <= 1e-4 or dz <= 1e-4:
        return
    ca, sa = math.cos(yaw_b), math.sin(yaw_b)
    ux = Vector((ca, sa, 0.0)) * dx
    vy = Vector((-sa, ca, 0.0)) * dy
    wz = Vector((0.0, 0.0, dz))
    # 8 corners: bottom (0..3), top (4..7)
    p0 = center - ux - vy - wz
    p1 = center + ux - vy - wz
    p2 = center + ux + vy - wz
    p3 = center - ux + vy - wz
    p4 = center - ux - vy + wz
    p5 = center + ux - vy + wz
    p6 = center + ux + vy + wz
    p7 = center - ux + vy + wz
    bm = ab.bm
    uv_l = ab.uv
    vs = [bm.verts.new(p) for p in (p0, p1, p2, p3, p4, p5, p6, p7)]
    sx, sy, sz = size.x / uv_scale, size.y / uv_scale, size.z / uv_scale
    # 6 outward CCW faces with clean metric UVs
    quads = (
        ((0, 1, 5, 4), ((0, 0), (sx, 0), (sx, sz), (0, sz))),  # -Y front
        ((2, 3, 7, 6), ((0, 0), (sx, 0), (sx, sz), (0, sz))),  # +Y back
        ((1, 2, 6, 5), ((0, 0), (sy, 0), (sy, sz), (0, sz))),  # +X right
        ((3, 0, 4, 7), ((0, 0), (sy, 0), (sy, sz), (0, sz))),  # -X left
        ((4, 5, 6, 7), ((0, 0), (sx, 0), (sx, sy), (0, sy))),  # +Z top
        ((3, 2, 1, 0), ((0, 0), (sx, 0), (sx, sy), (0, sy))),  # -Z bottom
    )
    for (a, b, c, d), uvs in quads:
        f = bm.faces.new((vs[a], vs[b], vs[c], vs[d]))
        f.material_index = mat_id
        f.smooth = False
        for lp, uv in zip(f.loops, uvs):
            lp[uv_l].uv = uv


def add_atlas_sign(ab, center: Vector, face_dir: Vector, w: float, h: float,
                   key: str, mat_atlas: int, mat_back: int, depth: float = 0.04,
                   double_sided: bool = False):
    """Outward-facing UV-mapped sign panel (verified CCW winding: right = Z_UP x face_dir)."""
    fn = face_dir.normalized()
    rv = Z_UP.cross(fn)
    if rv.length < 1e-4:
        rv = Vector((1.0, 0.0, 0.0))
    rv.normalize()
    uv = Z_UP
    u0, v0, u1, v1 = ATLAS_UV[key]
    hw, hh, hd = w * 0.5, h * 0.5, depth * 0.5

    def add_face(fdir, rvec, mat_id, use_uv):
        c = center + fdir * hd
        p0 = c - rvec * hw - uv * hh
        p1 = c + rvec * hw - uv * hh
        p2 = c + rvec * hw + uv * hh
        p3 = c - rvec * hw + uv * hh
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)] if use_uv else [(0, 0), (1, 0), (1, 1), (0, 1)]
        ab.add_quad(p0, p1, p2, p3, uvs, mat_id)

    add_face(fn, rv, mat_atlas, True)
    add_face(-fn, -rv, mat_atlas if double_sided else mat_back, double_sided)
    # 4 thin metallic edge rims
    for sign_r in (-1.0, 1.0):
        e_c = center + rv * (sign_r * hw)
        p0 = e_c - fn * hd - uv * hh
        p1 = e_c + fn * hd - uv * hh
        p2 = e_c + fn * hd + uv * hh
        p3 = e_c - fn * hd + uv * hh
        if sign_r > 0:
            ab.add_quad(p1, p0, p3, p2, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)
        else:
            ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)
    for sign_u in (-1.0, 1.0):
        e_c = center + uv * (sign_u * hh)
        p0 = e_c - rv * hw - fn * hd
        p1 = e_c + rv * hw - fn * hd
        p2 = e_c + rv * hw + fn * hd
        p3 = e_c - rv * hw + fn * hd
        if sign_u > 0:
            ab.add_quad(p3, p2, p1, p0, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)
        else:
            ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)


# ==============================================================================
# ROAD, SIDEWALK, CURB & KVG TRAMWAY BUILDERS (upward +Z winding, subdivided!)
# ==============================================================================
def subdivide_polyline(wpts, max_seg: float = 6.0):
    if len(wpts) < 2:
        return list(wpts)
    out = [wpts[0]]
    for i in range(len(wpts) - 1):
        x0, z0 = wpts[i][0], wpts[i][1]
        x1, z1 = wpts[i + 1][0], wpts[i + 1][1]
        L = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(math.ceil(L / max_seg)))
        for k in range(1, n + 1):
            t = k / n
            out.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    return out


def clip_polyline_bbox(pts_xyz, x0, x1, z0, z1, pad: float = 10.0):
    """Return contiguous runs of (wx, wz) inside bbox."""
    runs = []
    cur = []
    for p in pts_xyz:
        wx, wz = p[0], p[2]
        inside = (x0 - pad <= wx <= x1 + pad) and (z0 - pad <= wz <= z1 + pad)
        if inside:
            cur.append((wx, wz))
        else:
            if len(cur) >= 2:
                runs.append(cur)
            cur = []
    if len(cur) >= 2:
        runs.append(cur)
    return runs


def add_road_strip(ab, fr: LocalFrame, wpts_raw, w_left: float, w_right: float,
                   mat_asph: int, mat_mark=None, uv_sc: float = 6.0, skirt: float = 0.28,
                   dash_center: bool = True, edge_lines: bool = True,
                   feather_start: bool = False, feather_end: bool = False,
                   extra_y: float = 0.0, max_seg: float = 6.0):
    """Smooth terrain-hugging road strip with guaranteed upward +Z winding on surface & markings."""
    wpts = subdivide_polyline(wpts_raw, max_seg=max_seg)
    n = len(wpts)
    if n < 2:
        return
    left_pts, right_pts = [], []
    tangents = []
    for i in range(n):
        if i == 0:
            dx, dz = wpts[1][0] - wpts[0][0], wpts[1][1] - wpts[0][1]
        elif i == n - 1:
            dx, dz = wpts[-1][0] - wpts[-2][0], wpts[-1][1] - wpts[-2][1]
        else:
            dx, dz = wpts[i + 1][0] - wpts[i - 1][0], wpts[i + 1][1] - wpts[i - 1][1]
        L = max(1e-5, math.hypot(dx, dz))
        tx, tz = dx / L, dz / L
        tangents.append((tx, tz))
        # In world XZ (+X east, +Z south): LEFT of travel (tx,tz) = (tz, -tx), RIGHT = (-tz, tx)
        lx_dir, lz_dir = tz, -tx
        rx_dir, rz_dir = -tz, tx
        dy = extra_y
        if feather_start and i == 0:
            dy -= 0.025
        if feather_end and i == n - 1:
            dy -= 0.025
        wx, wz = wpts[i]
        left_pts.append(fr.road_pt(wx + lx_dir * w_left, wz + lz_dir * w_left, dy))
        right_pts.append(fr.road_pt(wx + rx_dir * w_right, wz + rz_dir * w_right, dy))
    # add_ribbon_quad_strip(left, right) winds upward +Z in Blender!
    add_ribbon_quad_strip(ab, left_pts, right_pts, mat_asph, uv_u_scale=uv_sc, uv_v_scale=uv_sc, skirt_drop=skirt)

    if mat_mark is None:
        return
    cum = [0.0]
    for i in range(1, n):
        cum.append(cum[-1] + math.hypot(wpts[i][0] - wpts[i - 1][0], wpts[i][1] - wpts[i - 1][1]))
    tot_len = cum[-1]

    def sample_at(s):
        s = max(0.0, min(tot_len, s))
        for i in range(n - 1):
            if cum[i + 1] >= s:
                f = (s - cum[i]) / max(1e-5, cum[i + 1] - cum[i])
                wx = wpts[i][0] + (wpts[i + 1][0] - wpts[i][0]) * f
                wz = wpts[i][1] + (wpts[i + 1][1] - wpts[i][1]) * f
                return wx, wz, tangents[i][0], tangents[i][1]
        return wpts[-1][0], wpts[-1][1], tangents[-1][0], tangents[-1][1]

    def paint_seg(s0, s1, lat_off, hw):
        wx0, wz0, tx0, tz0 = sample_at(s0)
        wx1, wz1, tx1, tz1 = sample_at(s1)
        # World RIGHT of travel = (-tz, tx) -> Blender RIGHT = (-tz, -tx, 0)
        p0 = fr.road_pt(wx0 - tz0 * lat_off, wz0 + tx0 * lat_off, extra_y + 0.015)
        p1 = fr.road_pt(wx1 - tz1 * lat_off, wz1 + tx1 * lat_off, extra_y + 0.015)
        nr0 = Vector((-tz0, -tx0, 0.0)) * hw
        nr1 = Vector((-tz1, -tx1, 0.0)) * hw
        # Upward (+Z) CCW quad: (p0+nr0 -> p1+nr1 -> p1-nr1 -> p0-nr0)
        ab.add_quad(p0 + nr0, p1 + nr1, p1 - nr1, p0 - nr0, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_mark)

    if dash_center and tot_len > 6.0:
        s = 2.0
        while s + 3.0 < tot_len - 1.5:
            paint_seg(s, s + 3.0, 0.0, 0.068)
            s += 7.5
    if edge_lines and tot_len > 4.0:
        step_e = 5.0
        s = 0.8
        while s < tot_len - 0.85:
            s_nxt = min(tot_len - 0.8, s + step_e)
            if s_nxt <= s + 1e-3:
                break
            if w_left >= 2.4:
                paint_seg(s, s_nxt, -(w_left - 0.22), 0.062)
            if w_right >= 2.4:
                paint_seg(s, s_nxt, (w_right - 0.22), 0.062)
            s = s_nxt


def add_sidewalk_strip(ab, fr: LocalFrame, wpts_raw, lat_offset: float, width: float,
                       mat_sw: int, mat_curb: int, curb_h: float = 0.13, extra_y: float = 0.0):
    """Raised concrete-curbed German sidewalk running alongside a road polyline."""
    wpts = subdivide_polyline(wpts_raw, max_seg=6.0)
    n = len(wpts)
    if n < 2:
        return
    in_pts, out_pts = [], []
    hw = width * 0.5
    for i in range(n):
        if i == 0:
            dx, dz = wpts[1][0] - wpts[0][0], wpts[1][1] - wpts[0][1]
        elif i == n - 1:
            dx, dz = wpts[-1][0] - wpts[-2][0], wpts[-1][1] - wpts[-2][1]
        else:
            dx, dz = wpts[i + 1][0] - wpts[i - 1][0], wpts[i + 1][1] - wpts[i - 1][1]
        L = max(1e-5, math.hypot(dx, dz))
        tx, tz = dx / L, dz / L
        # World RIGHT = (-tz, tx)
        rx, rz = -tz, tx
        wx, wz = wpts[i]
        o_l = lat_offset - hw
        o_r = lat_offset + hw
        # Left edge (smaller lat_offset) -> left_pts, Right edge -> right_pts
        in_pts.append(fr.road_pt(wx + rx * o_l, wz + rz * o_l, curb_h + extra_y))
        out_pts.append(fr.road_pt(wx + rx * o_r, wz + rz * o_r, curb_h + extra_y))
    add_ribbon_quad_strip(ab, in_pts, out_pts, mat_sw, uv_u_scale=3.2, uv_v_scale=3.2, skirt_drop=curb_h + 0.22)


def add_tram_track(ab, fr: LocalFrame, rail_pts_xyz, mat_bed: int, mat_sleep: int,
                   mat_rail: int, mat_curb: int, bed_half_w: float = 1.45,
                   bed_dy: float = 0.03, sleepers: bool = True, curbed: bool = False):
    """Single KVG standard-gauge (1.435 m) tram track following exact rails.json.gz polyline."""
    wpts = subdivide_polyline([(p[0], p[2]) for p in rail_pts_xyz], max_seg=5.5)
    n = len(wpts)
    if n < 2:
        return
    left_b, right_b = [], []
    rail_l, rail_r = [], []
    tangents = []
    for i in range(n):
        if i == 0:
            dx, dz = wpts[1][0] - wpts[0][0], wpts[1][1] - wpts[0][1]
        elif i == n - 1:
            dx, dz = wpts[-1][0] - wpts[-2][0], wpts[-1][1] - wpts[-2][1]
        else:
            dx, dz = wpts[i + 1][0] - wpts[i - 1][0], wpts[i + 1][1] - wpts[i - 1][1]
        L = max(1e-5, math.hypot(dx, dz))
        tx, tz = dx / L, dz / L
        tangents.append((tx, tz))
        lx, lz = tz, -tx
        rx, rz = -tz, tx
        wx, wz = wpts[i]
        left_b.append(fr.road_pt(wx + lx * bed_half_w, wz + lz * bed_half_w, bed_dy))
        right_b.append(fr.road_pt(wx + rx * bed_half_w, wz + rz * bed_half_w, bed_dy))
        rail_l.append(fr.road_pt(wx + lx * 0.718, wz + lz * 0.718, bed_dy + 0.055))
        rail_r.append(fr.road_pt(wx + rx * 0.718, wz + rz * 0.718, bed_dy + 0.055))

    add_ribbon_quad_strip(ab, left_b, right_b, mat_bed, uv_u_scale=3.6, uv_v_scale=3.6, skirt_drop=bed_dy + 0.26)
    if curbed:
        for side_pts, sgn in ((left_b, -1.0), (right_b, 1.0)):
            c_in = [p + Vector((0, 0, 0.05)) for p in side_pts]
            c_out = []
            for i, p in enumerate(side_pts):
                tx, tz = tangents[i]
                nx_b, ny_b = -tz * sgn, -tx * sgn
                c_out.append(p + Vector((nx_b * 0.16, ny_b * 0.16, 0.05)))
            if sgn > 0:
                add_ribbon_quad_strip(ab, c_in, c_out, mat_curb, uv_u_scale=2.0, uv_v_scale=2.0, skirt_drop=0.28)
            else:
                add_ribbon_quad_strip(ab, c_out, c_in, mat_curb, uv_u_scale=2.0, uv_v_scale=2.0, skirt_drop=0.28)

    # Twin steel rails (6.5 cm steel bars running cleanly along exact track height!)
    for i in range(n - 1):
        ab.add_cyl(rail_l[i], rail_l[i + 1], 0.042, 0.042, 4, mat_rail)
        ab.add_cyl(rail_r[i], rail_r[i + 1], 0.042, 0.042, 4, mat_rail)

    # Concrete/timber sleepers every 1.9 m
    if sleepers:
        cum = 0.0
        next_s = 0.8
        for i in range(n - 1):
            wx0, wz0 = wpts[i]
            wx1, wz1 = wpts[i + 1]
            seg = math.hypot(wx1 - wx0, wz1 - wz0)
            if seg < 1e-4:
                continue
            yaw_b = math.atan2(-(wz1 - wz0), wx1 - wx0)
            while next_s <= cum + seg:
                f = (next_s - cum) / seg
                sx = wx0 + (wx1 - wx0) * f
                sz = wz0 + (wz1 - wz0) * f
                sp = fr.road_pt(sx, sz, bed_dy + 0.022)
                add_uv_box(ab, sp, Vector((0.22, 2.15, 0.055)), yaw_b, mat_sleep, 1.0)
                next_s += 1.9
            cum += seg


def add_catenary_line(ab, fr: LocalFrame, rail_pts_xyz, mat_pole: int, mat_wire: int,
                      spacing: float = 34.0, pole_side: float = 3.2, cross_span: bool = False):
    """Galvanized KVG tram catenary poles + cantilever arms + overhead contact & messenger wire!"""
    wpts = subdivide_polyline([(p[0], p[2]) for p in rail_pts_xyz], max_seg=8.0)
    if len(wpts) < 2:
        return
    cum = [0.0]
    for i in range(1, len(wpts)):
        cum.append(cum[-1] + math.hypot(wpts[i][0] - wpts[i - 1][0], wpts[i][1] - wpts[i - 1][1]))
    tot = cum[-1]

    def sample(s):
        s = max(0.0, min(tot, s))
        for i in range(len(wpts) - 1):
            if cum[i + 1] >= s:
                f = (s - cum[i]) / max(1e-5, cum[i + 1] - cum[i])
                wx = wpts[i][0] + (wpts[i + 1][0] - wpts[i][0]) * f
                wz = wpts[i][1] + (wpts[i + 1][1] - wpts[i][1]) * f
                dx = wpts[i + 1][0] - wpts[i][0]
                dz = wpts[i + 1][1] - wpts[i][1]
                L = max(1e-5, math.hypot(dx, dz))
                return wx, wz, dx / L, dz / L
        return wpts[-1][0], wpts[-1][1], 1.0, 0.0

    wire_pts = []
    s = 4.0
    while s <= tot - 2.0:
        wx, wz, tx, tz = sample(s)
        rx, rz = -tz, tx  # World RIGHT
        p_wire = fr.road_pt(wx, wz, 5.45)
        wire_pts.append(p_wire)
        # Galvanized pole offset to pole_side
        px = wx + rx * pole_side
        pz = wz + rz * pole_side
        pb = fr.road_pt(px, pz, -0.35)
        pt = fr.road_pt(px, pz, 7.25)
        ab.add_cyl(pb, pt, 0.11, 0.085, 6, mat_pole)
        # Cantilever arm reaching over the tram track
        arm_root = fr.road_pt(px, pz, 5.65)
        arm_tip = fr.road_pt(wx - rx * 0.25, wz - rz * 0.25, 5.65)
        ab.add_cyl(arm_root, arm_tip, 0.038, 0.032, 5, mat_pole)
        ab.add_cyl(fr.road_pt(px, pz, 6.75), arm_tip, 0.025, 0.022, 4, mat_pole)
        if cross_span:
            px2 = wx - rx * pole_side
            pz2 = wz - rz * pole_side
            ab.add_cyl(fr.road_pt(px2, pz2, -0.35), fr.road_pt(px2, pz2, 7.25), 0.11, 0.085, 6, mat_pole)
            ab.add_cyl(fr.road_pt(px, pz, 6.35), fr.road_pt(px2, pz2, 6.35), 0.022, 0.022, 4, mat_wire)
        s += spacing

    # Continuous contact wire & upper messenger wire along the entire track
    for i in range(len(wire_pts) - 1):
        ab.add_cyl(wire_pts[i], wire_pts[i + 1], 0.018, 0.018, 4, mat_wire)
        ab.add_cyl(wire_pts[i] + Z_UP * 0.65, wire_pts[i + 1] + Z_UP * 0.65, 0.015, 0.015, 4, mat_wire)


def add_traffic_signal(ab, base: Vector, face_dir: Vector, mat_pole: int, mat_dark: int,
                       mat_red: int, mat_amber: int, mat_green: int, height: float = 4.6):
    """German 3-aspect LED traffic light mast (Ampel)."""
    fn = face_dir.normalized()
    ab.add_cyl(base - Z_UP * 0.3, base + Z_UP * height, 0.065, 0.055, 6, mat_pole)
    yaw_b = math.atan2(fn.y, fn.x)
    # Signal housing box
    hc = base + Z_UP * (height - 0.65) + fn * 0.14
    add_uv_box(ab, hc, Vector((0.24, 0.30, 0.96)), yaw_b, mat_dark, 1.0)
    # 3 lenses (Red top, Amber middle, Green bottom)
    for dz, m_lens in ((0.28, mat_red), (0.0, mat_amber), (-0.28, mat_green)):
        lc = hc + fn * 0.125 + Z_UP * dz
        add_uv_box(ab, lc, Vector((0.04, 0.17, 0.17)), yaw_b, m_lens, 1.0)


# ==============================================================================
# TRUE 3D ARCHITECTURAL RELIEF BUILDING GENERATOR (ZERO FLAT BOXES!)
# ==============================================================================
def add_detailed_building(ab, fr: LocalFrame, b: dict, style: dict, mats_idx: dict):
    """
    Constructs a real North Hessian building on its EXACT HVBG LoD2 footprint with:
      - Deep stone basement plinth (+4 cm proud, anchored 1.6 m below slope min)
      - TRUE 22 cm recessed 3D window reveals (pier-and-spandrel outer facade 22 cm
        proud of recessed glass core + protruding 6 cm windowsills + 3D frames & mullions!)
      - Optional authentic 3D Hessian Fachwerk half-timbering (5 cm proud horizontal rails,
        vertical posts, and diagonal corner X-braces!)
      - Optional protruding 3D cantilevered balconies with railings & glass balcony doors!
      - Optional protruding 3D Gruenderzeit Erker (bay window)!
      - Optional ground-floor retail shopfront with recessed glass vitrine, crisp fascia
        signboard from nz_sign_atlas.png, and protruding 3D striped canvas awning!
      - 3D pitched or hipped tile roof with 0.45 m overhanging eaves, fascia trim, zinc
        rain gutters, 3D dormers (Gauben), brick chimneys, and optional roof skylights!
    """
    cx, cz = float(b["cx"]), float(b["cz"])
    L = max(4.2, float(b["len"]))
    W = max(3.6, float(b["wid"]))
    # Convert world XZ yaw (angle from +X toward +Z) to Blender XY yaw (+X toward +Y=-Z)
    yaw_b = -float(b["yaw"])
    eave_h = max(3.4, float(b["eave_h"]))
    ridge_h = float(b["ridge_h"])
    if style.get("force_eave_h"):
        eave_h = style["force_eave_h"]
    if style.get("force_ridge_h") is not None:
        ridge_h = style["force_ridge_h"]

    # Local horizontal orthonormal frame in Blender XY
    u_vec = Vector((math.cos(yaw_b), math.sin(yaw_b), 0.0))  # along L
    v_vec = Vector((-math.sin(yaw_b), math.cos(yaw_b), 0.0)) # along W

    # Sample exact terrain across 4 corners so base plinth NEVER floats on slopes!
    h_corners = []
    for su in (-0.5, 0.5):
        for sv in (-0.5, 0.5):
            bx_off = su * L * u_vec.x + sv * W * v_vec.x
            by_off = su * L * u_vec.y + sv * W * v_vec.y
            h_corners.append(fr.tg.height_at(cx + bx_off, cz - by_off))
    base_y_world = min(h_corners)
    top_ground_world = max(h_corners)
    # Match HVBG eave height above mean ground
    mean_g = sum(h_corners) / 4.0
    eave_top_world = mean_g + eave_h
    plinth_top_world = top_ground_world + style.get("plinth_h", 0.72)
    cellar_bot_world = base_y_world - 1.65

    c_base = fr.pt(cx, cz, plinth_top_world)
    z_cellar = cellar_bot_world - fr.ay
    z_plinth_top = plinth_top_world - fr.ay
    z_eave = eave_top_world - fr.ay
    wall_h = max(2.4, z_eave - z_plinth_top)

    m_wall = style["wall_mat"]
    m_roof = style["roof_mat"]
    m_plinth = mats_idx["plinth"]
    m_glass = mats_idx["glass"]
    m_frame = style.get("frame_mat", mats_idx["frame_w"])
    m_sill = mats_idx["sill"]
    m_galv = mats_idx["galv"]
    m_brick = mats_idx["brick"]
    m_dark = mats_idx["dark"]

    def box_local(lu, lv, z0, z1, dl, dw, mat_id, uv_sc=3.4):
        if z1 <= z0 + 0.005 or dl <= 0.005 or dw <= 0.005:
            return
        ctr = Vector((cx - fr.ax, -(cz - fr.az), 0.5 * (z0 + z1))) + u_vec * lu + v_vec * lv
        add_uv_box(ab, ctr, Vector((dl, dw, z1 - z0)), yaw_b, mat_id, uv_sc)

    # 1. STONE BASEMENT PLINTH (protruding +5 cm, deep cellar skirt into terrain)
    box_local(0.0, 0.0, z_cellar, z_plinth_top, L + 0.10, W + 0.10, m_plinth)
    # Crisp 8 cm water-table cap ledge on top of plinth
    box_local(0.0, 0.0, z_plinth_top - 0.08, z_plinth_top + 0.02, L + 0.16, W + 0.16, m_sill)

    # 2. RECESSED STRUCTURAL GLASS CORE (inset 22 cm from outer facade on ALL 4 sides -> TRUE 22 cm window reveals!)
    recess = 0.22
    core_L = max(1.0, L - 2.0 * recess)
    core_W = max(1.0, W - 2.0 * recess)
    box_local(0.0, 0.0, z_plinth_top, z_eave, core_L, core_W, m_glass)

    # Compute stories & window bays cleanly
    floors = max(1, min(6, int(round(wall_h / 3.05))))
    fl_h = wall_h / floors
    has_shop = style.get("shop_key") is not None and wall_h >= 5.2
    shop_side = style.get("shop_side", 1)  # +1 = +v side, -1 = -v side, +2 = +u side, -2 = -u side
    # Auto-resolve street-facing side when style["shop_face_wxz"] is provided so shopfronts & awnings ALWAYS face the boulevard!
    if has_shop and "shop_face_wxz" in style:
        tx_s, tz_s = style["shop_face_wxz"]
        to_st = Vector((tx_s - cx, -(tz_s - cz), 0.0))
        if to_st.length > 1e-3:
            to_st.normalize()
            # Prefer long wall (+v/-v) if reasonably facing street; otherwise short wall (+u/-u)
            dv = v_vec.dot(to_st)
            du = u_vec.dot(to_st)
            if abs(dv) >= abs(du) * 0.72:
                shop_side = 1 if dv >= 0 else -1
            else:
                shop_side = 2 if du >= 0 else -2

    # 3. TRUE 3D PIER-AND-SPANDREL OUTER FACADE WALLS (22 cm thick, casting real shadows into window openings!)
    fachwerk = style.get("fachwerk")  # None, "red", or "dark"
    m_fw = mats_idx["fw_red"] if fachwerk == "red" else mats_idx["fw_dark"]
    add_balconies = style.get("balconies", False) and floors >= 2
    add_erker = style.get("erker", False) and floors >= 3 and L >= 13.0
    brick_band = style.get("white_band", False)  # Frankfurter Str. 296 signature white concrete lintel band!

    def build_facade_wall(is_u_wall: bool, side_sgn: float):
        """
        is_u_wall=True: wall runs along U (length L), sits at lv = side_sgn*(W/2 - recess/2), thickness = recess along V.
        is_u_wall=False: wall runs along V (length W), sits at lu = side_sgn*(L/2 - recess/2), thickness = recess along U.
        """
        wall_len = L if is_u_wall else W
        bay_target = 4.1 if style.get("hero", False) else 5.0
        n_bays = max(2, min(7 if style.get("hero", False) else 5, int(round(wall_len / bay_target))))
        bay_w = wall_len / n_bays
        win_w = min(1.60, bay_w * 0.52)
        pier_w = bay_w - win_w
        fdir_out = (v_vec * side_sgn) if is_u_wall else (u_vec * side_sgn)
        rdir_out = Z_UP.cross(fdir_out).normalized()
        wall_yaw = yaw_b if is_u_wall else (yaw_b - math.pi * 0.5)
        # Note: for yaw_b - pi/2, local +Y = (+cos(yaw_b), +sin(yaw_b)) = +u_vec! So outward_y is ALWAYS +side_sgn!
        out_y = side_sgn

        def place_wall_box(s_center, depth_off, z0, z1, span, thick, mat_id, cap_tb=True, cap_lr=True):
            if z1 <= z0 + 0.005 or span <= 0.005 or thick <= 0.005:
                return
            if is_u_wall:
                lv = side_sgn * (W * 0.5 - recess * 0.5 + depth_off)
                ctr = Vector((cx - fr.ax, -(cz - fr.az), 0.5 * (z0 + z1))) + u_vec * s_center + v_vec * lv
            else:
                lu = side_sgn * (L * 0.5 - recess * 0.5 + depth_off)
                ctr = Vector((cx - fr.ax, -(cz - fr.az), 0.5 * (z0 + z1))) + u_vec * lu + v_vec * s_center
            add_front_relief_box(ab, ctr, Vector((span, thick, z1 - z0)), wall_yaw, mat_id, 3.4,
                                 outward_y=out_y, cap_tb=cap_tb, cap_lr=cap_lr)

        def place_flat_strip(s_center, out_dist, z0, z1, span, mat_id):
            """2-triangle crisp recessed quad (mullion / shutter bar) facing strictly outward!"""
            if z1 <= z0 + 0.005 or span <= 0.005:
                return
            if is_u_wall:
                base_c = Vector((cx - fr.ax, -(cz - fr.az), 0.0)) + u_vec * s_center + v_vec * (side_sgn * (W * 0.5 + out_dist))
            else:
                base_c = Vector((cx - fr.ax, -(cz - fr.az), 0.0)) + u_vec * (side_sgn * (L * 0.5 + out_dist)) + v_vec * s_center
            hw_s = span * 0.5
            p0 = base_c - rdir_out * hw_s + Z_UP * z0
            p1 = base_c + rdir_out * hw_s + Z_UP * z0
            p2 = base_c + rdir_out * hw_s + Z_UP * z1
            p3 = base_c - rdir_out * hw_s + Z_UP * z1
            ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_id)

        # Corner solid wall blocks ensuring crisp closed mitered corners
        for csgn in (-1.0, 1.0):
            place_wall_box(csgn * (wall_len * 0.5 - pier_w * 0.25), 0.0, z_plinth_top, z_eave, pier_w * 0.5 + 0.04, recess + 0.02, m_wall, cap_tb=False, cap_lr=True)

        is_shop_wall = (
            has_shop and (
                (is_u_wall and ((shop_side == 1 and side_sgn > 0) or (shop_side == -1 and side_sgn < 0)))
                or ((not is_u_wall) and ((shop_side == 2 and side_sgn > 0) or (shop_side == -2 and side_sgn < 0)))
            )
        )

        # Continuous vertical 22 cm piers & recessed center mullions spanning ALL residential floors (5x fewer tris, identical 22 cm 3D relief!)
        pier_z0 = (z_plinth_top + fl_h) if is_shop_wall else z_plinth_top
        for bi in range(1, n_bays):
            sx = -wall_len * 0.5 + bi * bay_w
            place_wall_box(sx, 0.0, pier_z0, z_eave, pier_w, recess, m_wall, cap_tb=False, cap_lr=True)
        for bi in range(n_bays):
            wx_c = -wall_len * 0.5 + (bi + 0.5) * bay_w
            place_flat_strip(wx_c, -0.195, pier_z0 + 0.10, z_eave - 0.15, 0.075, m_frame)
        if fachwerk:
            for bi in range(n_bays + 1):
                sx = -wall_len * 0.5 + bi * bay_w
                place_wall_box(sx, 0.12, pier_z0, z_eave, 0.15, 0.05, m_fw, cap_tb=False, cap_lr=True)

        for fi in range(floors):
            fz0 = z_plinth_top + fi * fl_h
            fz1 = fz0 + fl_h
            if fi == 0 and is_shop_wall:
                # Ground-floor retail vitrine: tall shopfront glazing, slim stone piers, fascia signboard & 3D striped awning!
                spandrel_top = fz1 - 0.68
                place_wall_box(0.0, 0.0, spandrel_top, fz1, wall_len, recess, m_wall, cap_tb=True, cap_lr=False)
                step_p = max(1, n_bays // 3)
                for bi in range(0, n_bays + 1, step_p):
                    sx = -wall_len * 0.5 + bi * bay_w
                    place_wall_box(sx, 0.0, fz0, spandrel_top, 0.42, recess, m_wall, cap_tb=False, cap_lr=True)
                place_flat_strip(0.0, -0.18, fz0, fz0 + 0.28, wall_len - 0.4, m_dark)
                place_flat_strip(0.0, -0.18, spandrel_top - 0.12, spandrel_top, wall_len - 0.4, m_dark)
                sign_w = min(wall_len * 0.72, 6.2)
                sign_h = 0.78
                if is_u_wall:
                    s_pos = Vector((cx - fr.ax, -(cz - fr.az), spandrel_top + 0.34)) + v_vec * (side_sgn * (W * 0.5 + 0.05))
                else:
                    s_pos = Vector((cx - fr.ax, -(cz - fr.az), spandrel_top + 0.34)) + u_vec * (side_sgn * (L * 0.5 + 0.05))
                add_atlas_sign(ab, s_pos, fdir_out, sign_w, sign_h, style["shop_key"], mats_idx["atlas"], m_dark, 0.07)
                # Protruding 3D sloped striped canvas awning (Markise)!
                awn_mat = mats_idx["awn_red"] if (hash(style["shop_key"]) % 2 == 0) else mats_idx["awn_blue"]
                awn_w = min(wall_len * 0.68, 5.8)
                awn_proj = 1.15
                p_top_l = s_pos - Z_UP * 0.44 - rdir_out * (awn_w * 0.5)
                p_top_r = s_pos - Z_UP * 0.44 + rdir_out * (awn_w * 0.5)
                p_bot_l = p_top_l + fdir_out * awn_proj - Z_UP * 0.42
                p_bot_r = p_top_r + fdir_out * awn_proj - Z_UP * 0.42
                ab.add_quad(p_bot_l, p_bot_r, p_top_r, p_top_l, [(0, 0), (3, 0), (3, 1), (0, 1)], awn_mat)
                ab.add_quad(p_bot_l - Z_UP * 0.18, p_bot_r - Z_UP * 0.18, p_bot_r, p_bot_l, [(0, 0), (3, 0), (3, 0.25), (0, 0.25)], awn_mat)
                continue

            # Regular residential / commercial story:
            sill_z = fz0 + fl_h * (0.28 if not brick_band else 0.34)
            lint_z = fz0 + fl_h * (0.84 if not brick_band else 0.80)
            # Continuous horizontal spandrel below windows & lintel above windows (exposes top window sill shelf & bottom soffit!)
            place_wall_box(0.0, 0.0, fz0, sill_z, wall_len, recess, m_wall, cap_tb=True, cap_lr=False)
            place_wall_box(0.0, 0.0, lint_z, fz1, wall_len, recess, mats_idx["white"] if (brick_band and fi == floors - 1) else m_wall, cap_tb=True, cap_lr=False)
            # Continuous projecting 6 cm stone windowsill course + recessed Rollladen header strip (2 strips per whole floor!)
            place_wall_box(0.0, 0.04, sill_z - 0.05, sill_z + 0.03, wall_len - 0.3, recess + 0.07, m_sill, cap_tb=True, cap_lr=False)
            place_flat_strip(0.0, -0.19, lint_z - 0.14, lint_z, wall_len - 0.3, m_frame)
            if fachwerk:
                place_flat_strip(0.0, -0.195, sill_z + (lint_z - sill_z) * 0.60, sill_z + (lint_z - sill_z) * 0.66, wall_len - 0.3, m_frame)

            # Authentic 3D Hessian Fachwerk horizontal beams & diagonal corner braces (+4 cm proud on facade!)
            if fachwerk:
                place_wall_box(0.0, 0.12, fz0 - 0.08, fz0 + 0.08, wall_len + 0.08, 0.05, m_fw, cap_tb=True, cap_lr=False)
                place_wall_box(0.0, 0.12, sill_z - 0.12, sill_z - 0.02, wall_len + 0.06, 0.045, m_fw, cap_tb=False, cap_lr=False)
                if fi == floors - 1:
                    place_wall_box(0.0, 0.12, fz1 - 0.13, fz1 + 0.02, wall_len + 0.08, 0.05, m_fw, cap_tb=False, cap_lr=False)
                for end_s in (-1.0, 1.0):
                    s_a = end_s * (wall_len * 0.5 - 0.12)
                    s_b = end_s * (wall_len * 0.5 - min(1.35, bay_w * 0.85))
                    if is_u_wall:
                        pa = Vector((cx - fr.ax, -(cz - fr.az), fz0 + 0.08)) + u_vec * s_a + v_vec * (side_sgn * (W * 0.5 + 0.03))
                        pb = Vector((cx - fr.ax, -(cz - fr.az), fz1 - 0.10)) + u_vec * s_b + v_vec * (side_sgn * (W * 0.5 + 0.03))
                    else:
                        pa = Vector((cx - fr.ax, -(cz - fr.az), fz0 + 0.08)) + u_vec * (side_sgn * (L * 0.5 + 0.03)) + v_vec * s_a
                        pb = Vector((cx - fr.ax, -(cz - fr.az), fz1 - 0.10)) + u_vec * (side_sgn * (L * 0.5 + 0.03)) + v_vec * s_b
                    ab.add_cyl(pa, pb, 0.065, 0.065, 4, m_fw, cap=False)

            # Protruding 3D Balconies on upper residential floors (long front walls)!
            if add_balconies and is_u_wall and fi >= 1 and wall_len >= 10.0 and (side_sgn > 0 or style.get("hero", False)):
                n_balk = max(1, min(3, int(wall_len / 10.0)))
                for bki in range(n_balk):
                    bs = -wall_len * 0.30 + (bki * (wall_len * 0.60 / max(1, n_balk - 1)) if n_balk > 1 else 0.0)
                    bw_bk = min(3.4, wall_len * 0.28)
                    bd_bk = 1.25
                    place_wall_box(bs, recess * 0.5 + bd_bk * 0.5, fz0 - 0.04, fz0 + 0.14, bw_bk, bd_bk, m_sill, cap_tb=True, cap_lr=True)
                    m_rail_bk = mats_idx["white"] if style.get("white_balcony") else m_galv
                    place_wall_box(bs, recess * 0.5 + bd_bk - 0.04, fz0 + 0.14, fz0 + 1.02, bw_bk, 0.08, m_rail_bk, cap_tb=True, cap_lr=True)
                    for end_bk in (-1.0, 1.0):
                        place_wall_box(bs + end_bk * (bw_bk * 0.5 - 0.04), recess * 0.5 + bd_bk * 0.5, fz0 + 0.14, fz0 + 1.02, 0.08, bd_bk, m_rail_bk, cap_tb=True, cap_lr=True)

        # Protruding 3D Gruenderzeit Erker (bay window spanning floors 1..top-1 on main front!)
        if add_erker and is_u_wall and side_sgn > 0:
            ez0 = z_plinth_top + fl_h * 0.95
            ez1 = z_eave - 0.15
            ew = min(3.6, L * 0.22)
            ed = 0.78
            place_wall_box(0.0, recess * 0.5 + ed * 0.5, ez0, ez1, ew, ed, m_wall, cap_tb=True, cap_lr=True)
            for fi in range(1, floors):
                wz0 = z_plinth_top + fi * fl_h + fl_h * 0.28
                wz1 = z_plinth_top + fi * fl_h + fl_h * 0.80
                place_flat_strip(0.0, ed + 0.015, wz0, wz1, ew * 0.68, m_glass)
            place_wall_box(0.0, recess * 0.5 + ed * 0.5, ez1, ez1 + 0.35, ew + 0.20, ed + 0.18, m_galv, cap_tb=True, cap_lr=True)

    build_facade_wall(True, +1.0)
    build_facade_wall(True, -1.0)
    build_facade_wall(False, +1.0)
    build_facade_wall(False, -1.0)

    # Optional blue/white architectural corner mural (Frankfurter Str. 290/285 matching match3_dennhaeuser_sv.png!)
    if style.get("mural_panel"):
        m_pos = Vector((cx - fr.ax, -(cz - fr.az), z_plinth_top + wall_h * 0.58)) + v_vec * (W * 0.5 + 0.05)
        add_atlas_sign(ab, m_pos, v_vec, min(5.5, L * 0.36), min(4.2, wall_h * 0.45), "mural_blue", mats_idx["atlas"], m_dark, 0.05)

    # Optional landmark plaque (Elisabeth-Selbert-Haus / Christliche Gemeinde!)
    if style.get("plaque_key"):
        p_sgn = style.get("plaque_side", 1.0)
        p_pos = Vector((cx - fr.ax, -(cz - fr.az), z_plinth_top + 2.25)) + v_vec * (p_sgn * (W * 0.5 + 0.06))
        add_atlas_sign(ab, p_pos, v_vec * p_sgn, 2.8, 0.95, style["plaque_key"], mats_idx["atlas"], m_dark, 0.05)

    # 4. DETAILED 3D PITCHED / HIPPED / FLAT ROOF WITH OVERHANGING EAVES, GUTTERS, DORMERS & CHIMNEYS!
    ovh = 0.44
    r_type = style.get("roof_type", "gable" if ridge_h >= 0.8 else "flat")
    # Crisp fascia trim band at eaves
    box_local(0.0, 0.0, z_eave - 0.18, z_eave + 0.04, L + 0.18, W + 0.18, mats_idx["white"] if fachwerk else m_dark)

    if r_type == "flat" or ridge_h < 0.7:
        # Flat roof with parapet wall & gravel/membrane deck
        par_h = 0.55
        box_local(0.0, 0.0, z_eave, z_eave + 0.18, L + 0.10, W + 0.10, m_roof)
        box_local(0.0, +(W * 0.5 - 0.14), z_eave, z_eave + par_h, L + 0.10, 0.28, m_wall)
        box_local(0.0, -(W * 0.5 - 0.14), z_eave, z_eave + par_h, L + 0.10, 0.28, m_wall)
        box_local(+(L * 0.5 - 0.14), 0.0, z_eave, z_eave + par_h, 0.28, W + 0.10, m_wall)
        box_local(-(L * 0.5 - 0.14), 0.0, z_eave, z_eave + par_h, 0.28, W + 0.10, m_wall)
        # Galvanized coping cap
        box_local(0.0, 0.0, z_eave + par_h, z_eave + par_h + 0.06, L + 0.16, W + 0.16, m_galv)
    else:
        rh = max(2.2, min(7.2, ridge_h if ridge_h >= 1.8 else W * 0.34))
        hl = L * 0.5 + ovh
        hw = W * 0.5 + ovh
        z_rdg = z_eave + rh
        z_ovh = z_eave - 0.14
        org = Vector((cx - fr.ax, -(cz - fr.az), 0.0))

        def p3(lu, lv, zz):
            return org + u_vec * lu + v_vec * lv + Z_UP * zz

        if r_type == "hip":
            # Hipped roof (Walmdach — classic for House #52, #49, corner buildings!)
            r_hl = max(0.6, hl - hw * 0.78)
            p_fl, p_fr = p3(-hl, -hw, z_ovh), p3(+hl, -hw, z_ovh)
            p_bl, p_br = p3(-hl, +hw, z_ovh), p3(+hl, +hw, z_ovh)
            p_rl, p_rr = p3(-r_hl, 0.0, z_rdg), p3(+r_hl, 0.0, z_rdg)
            uv_l = max(1.0, (2 * hl) / 3.5)
            uv_s = max(1.0, math.hypot(hw, rh) / 3.2)
            ab.add_quad(p_fl, p_fr, p_rr, p_rl, [(0, 0), (uv_l, 0), (uv_l * 0.8, uv_s), (uv_l * 0.2, uv_s)], m_roof)
            ab.add_quad(p_br, p_bl, p_rl, p_rr, [(0, 0), (uv_l, 0), (uv_l * 0.8, uv_s), (uv_l * 0.2, uv_s)], m_roof)
            ab.add_poly((p_bl, p_fl, p_rl), [(0, 0), (uv_s, 0), (uv_s * 0.5, uv_s)], m_roof)
            ab.add_poly((p_fr, p_br, p_rr), [(0, 0), (uv_s, 0), (uv_s * 0.5, uv_s)], m_roof)
        else:
            # Gable pitched roof (Satteldach) with thick solid roof planes + gable walls!
            p_fl, p_fr = p3(-hl, -hw, z_ovh), p3(+hl, -hw, z_ovh)
            p_bl, p_br = p3(-hl, +hw, z_ovh), p3(+hl, +hw, z_ovh)
            p_rl, p_rr = p3(-hl, 0.0, z_rdg), p3(+hl, 0.0, z_rdg)
            uv_l = max(1.0, (2 * hl) / 3.5)
            uv_s = max(1.0, math.hypot(hw, rh) / 3.2)
            # Outer top slopes
            ab.add_quad(p_fl, p_fr, p_rr, p_rl, [(0, 0), (uv_l, 0), (uv_l, uv_s), (0, uv_s)], m_roof)
            ab.add_quad(p_br, p_bl, p_rl, p_rr, [(0, 0), (uv_l, 0), (uv_l, uv_s), (0, uv_s)], m_roof)
            # Soffit undersides so eaves never look paper-thin from street POV!
            ab.add_quad(p_rl - Z_UP * 0.16, p_rr - Z_UP * 0.16, p_fr - Z_UP * 0.16, p_fl - Z_UP * 0.16, [(0, 0), (1, 0), (1, 1), (0, 1)], m_dark)
            ab.add_quad(p_rr - Z_UP * 0.16, p_rl - Z_UP * 0.16, p_bl - Z_UP * 0.16, p_br - Z_UP * 0.16, [(0, 0), (1, 0), (1, 1), (0, 1)], m_dark)
            # Solid triangular gable end walls at lu = +- L/2
            g_hw = W * 0.5
            for gsgn in (-1.0, 1.0):
                gu = gsgn * (L * 0.5)
                ga = p3(gu, -g_hw, z_eave - 0.04)
                gb = p3(gu, +g_hw, z_eave - 0.04)
                gc = p3(gu, 0.0, z_rdg - 0.12)
                if gsgn > 0:
                    ab.add_poly((ga, gb, gc), [(0, 0), (2, 0), (1, 1.5)], m_wall)
                else:
                    ab.add_poly((gb, ga, gc), [(0, 0), (2, 0), (1, 1.5)], m_wall)
                # Gable attic window + sill!
                box_local(gu + gsgn * 0.04, 0.0, z_eave + rh * 0.25, z_eave + rh * 0.62, 0.12, min(1.3, W * 0.16), m_glass)
                box_local(gu + gsgn * 0.08, 0.0, z_eave + rh * 0.21, z_eave + rh * 0.26, 0.16, min(1.42, W * 0.18), m_sill)
                if fachwerk:
                    # Horizontal gable collar beam & central king post
                    box_local(gu + gsgn * 0.05, 0.0, z_eave + rh * 0.44, z_eave + rh * 0.50, 0.08, W * 0.54, m_fw)
                    box_local(gu + gsgn * 0.05, 0.0, z_eave, z_rdg - 0.18, 0.08, 0.15, m_fw)

            # Cross-gable (Zwerchhaus) for iconic Elisabeth-Selbert-Haus (#298, matching match3_dennhaeuser_sv.png!)
            if style.get("cross_gable"):
                cg_w = min(6.2, L * 0.42)
                cg_u = L * 0.18
                cg_hl = W * 0.5 + ovh * 0.9
                cg_z_rdg = z_rdg - 0.25
                p1 = p3(cg_u - cg_w * 0.5, +cg_hl, z_ovh)
                p2 = p3(cg_u + cg_w * 0.5, +cg_hl, z_ovh)
                p3a = p3(cg_u - cg_w * 0.5, 0.0, z_ovh)
                p4 = p3(cg_u + cg_w * 0.5, 0.0, z_ovh)
                pr_f = p3(cg_u, +cg_hl, cg_z_rdg)
                pr_b = p3(cg_u, 0.0, cg_z_rdg)
                ab.add_quad(p3a, p1, pr_f, pr_b, [(0, 0), (2, 0), (2, 2), (0, 2)], m_roof)
                ab.add_quad(p2, p4, pr_b, pr_f, [(0, 0), (2, 0), (2, 2), (0, 2)], m_roof)
                # Front cross-gable triangle wall + Fachwerk beams + attic window!
                ab.add_poly((p3(cg_u - cg_w * 0.47, W * 0.5, z_eave - 0.04),
                             p3(cg_u + cg_w * 0.47, W * 0.5, z_eave - 0.04),
                             p3(cg_u, W * 0.5, cg_z_rdg - 0.10)), [(0, 0), (2, 0), (1, 1.5)], m_wall)
                box_local(cg_u, W * 0.5 + 0.05, z_eave + rh * 0.22, z_eave + rh * 0.58, 1.25, 0.12, m_glass)
                if fachwerk:
                    box_local(cg_u, W * 0.5 + 0.06, z_eave + rh * 0.18, z_eave + rh * 0.24, cg_w * 0.72, 0.08, m_fw)
                    box_local(cg_u, W * 0.5 + 0.06, z_eave, cg_z_rdg - 0.16, 0.15, 0.08, m_fw)

        # Ridge cap beam + Galvanized zinc gutters along both eaves!
        ab.add_cyl(p3(-hl + 0.2, 0.0, z_rdg + 0.04), p3(+hl - 0.2, 0.0, z_rdg + 0.04), 0.10, 0.10, 5, m_roof)
        for gsgn in (-1.0, 1.0):
            ab.add_cyl(p3(-hl, gsgn * hw, z_ovh - 0.04), p3(+hl, gsgn * hw, z_ovh - 0.04), 0.065, 0.065, 5, m_galv)
            # Downspout at corner
            ab.add_cyl(p3(hl - 0.45, gsgn * (W * 0.5 + 0.08), z_eave), p3(hl - 0.45, gsgn * (W * 0.5 + 0.08), z_plinth_top - 0.2), 0.048, 0.048, 5, m_galv)

        # 3D Shed Roof Dormers (Gauben) on pitched roofs >= 11 m long!
        if style.get("dormers", L >= 11.5 and r_type == "gable"):
            n_dorm = max(1, min(4, int(L / 7.5)))
            for di in range(n_dorm):
                du = -L * 0.30 + (di * (L * 0.60 / max(1, n_dorm - 1)) if n_dorm > 1 else 0.0)
                for dsgn in (-1.0, 1.0):
                    dz0 = z_eave + rh * 0.22
                    dz1 = dz0 + 1.55
                    dv_mid = dsgn * (W * 0.31)
                    box_local(du, dv_mid, dz0, dz1, 1.95, 1.65, m_wall)
                    box_local(du, dv_mid + dsgn * 0.84, dz0 + 0.22, dz1 - 0.22, 1.25, 0.08, m_glass)
                    box_local(du, dv_mid, dz1, dz1 + 0.16, 2.20, 1.95, m_galv)

        # Roof skylight window (for Brueckenhof House #2 matching satellite!)
        if style.get("skylight"):
            sk_c = p3(0.4, W * 0.22, z_eave + rh * 0.54)
            ab.add_oriented_box(sk_c, Vector((1.55, 1.25, 0.16)), (math.atan2(rh, hw), 0.0, yaw_b), m_glass)

        # Brick chimney stack + cap
        ch_u = L * 0.24
        ch_v = W * 0.12
        box_local(ch_u, ch_v, z_eave + rh * 0.55, z_rdg + 1.25, 0.78, 0.72, m_brick)
        box_local(ch_u, ch_v, z_rdg + 1.25, z_rdg + 1.35, 0.90, 0.84, m_sill)


# ==============================================================================
# SHARED MATERIAL PALETTE BUILDER (compact baseline JPEG/PNG -> <= 2.6 MB GLB!)
# ==============================================================================
def build_common_mats(prefix: str, extra_roof_orange: bool = False, extra_hedge: bool = False):
    mats = []
    idx = {}

    def reg(key, mat):
        idx[key] = len(mats)
        mats.append(mat)

    reg("asph", make_pbr_mat(f"{prefix}_Asph", os.path.join(TEX_DIR, "nz_asphalt.jpg"),
                             os.path.join(TEX_DIR, "nz_asphalt_nor.jpg"), normal_str=0.80, rough_val=0.85, spec=0.25))
    reg("sidewalk", make_pbr_mat(f"{prefix}_Sidewalk", os.path.join(TEX_DIR, "nz_sidewalk_paver.jpg"),
                                 os.path.join(TEX_DIR, "nz_sidewalk_paver_nor.jpg"), normal_str=0.85, rough_val=0.86, spec=0.20))
    reg("cobble", make_pbr_mat(f"{prefix}_Cobble", os.path.join(TEX_DIR, "nz_cobble_tram.jpg"),
                               os.path.join(TEX_DIR, "nz_cobble_tram_nor.jpg"), normal_str=1.0, rough_val=0.88, spec=0.20))
    reg("ballast", make_pbr_mat(f"{prefix}_Ballast", os.path.join(TEX_DIR, "nz_ballast.jpg"),
                                rough_val=0.92, spec=0.14))
    reg("grass", make_pbr_mat(f"{prefix}_Grass", os.path.join(TEX_DIR, "nz_grass.jpg"),
                              rough_val=0.92, spec=0.10))
    reg("curb", make_solid_mat(f"{prefix}_Curb", (0.64, 0.63, 0.60), roughness=0.84, spec=0.18))
    reg("mark", make_solid_mat(f"{prefix}_MarkWhite", (0.88, 0.87, 0.84), roughness=0.70, spec=0.22))
    reg("yellow", make_solid_mat(f"{prefix}_TactileYellow", (0.90, 0.72, 0.12), roughness=0.58, spec=0.28))

    # Architectural wall & roof materials
    reg("cream", make_pbr_mat(f"{prefix}_Cream", os.path.join(TEX_DIR, "nz_stucco_cream.jpg"), rough_val=0.86, spec=0.16))
    reg("white", make_pbr_mat(f"{prefix}_WhiteStucco", os.path.join(TEX_DIR, "nz_stucco_white.jpg"), rough_val=0.86, spec=0.16))
    reg("ochre", make_pbr_mat(f"{prefix}_Ochre", os.path.join(TEX_DIR, "nz_stucco_ochre.jpg"), rough_val=0.86, spec=0.16))
    reg("terra", make_pbr_mat(f"{prefix}_Terra", os.path.join(TEX_DIR, "nz_stucco_terracotta.jpg"), rough_val=0.86, spec=0.16))
    reg("sage", make_pbr_mat(f"{prefix}_Sage", os.path.join(TEX_DIR, "nz_stucco_sage.jpg"), rough_val=0.86, spec=0.16))
    reg("brick", make_pbr_mat(f"{prefix}_Brick", os.path.join(TEX_DIR, "nz_brick_red.jpg"),
                              os.path.join(TEX_DIR, "nz_brick_red_nor.jpg"), normal_str=1.05, rough_val=0.86, spec=0.18))
    reg("plinth", make_pbr_mat(f"{prefix}_Plinth", os.path.join(TEX_DIR, "nz_plinth_stone.jpg"),
                               os.path.join(TEX_DIR, "nz_plinth_stone_nor.jpg"), normal_str=1.05, rough_val=0.88, spec=0.16))
    reg("roof_red", make_pbr_mat(f"{prefix}_RoofRed", os.path.join(TEX_DIR, "nz_roof_clay_red.jpg"),
                                 os.path.join(TEX_DIR, "nz_roof_clay_red_nor.jpg"), normal_str=1.0, rough_val=0.78, spec=0.22))
    reg("roof_slate", make_pbr_mat(f"{prefix}_RoofSlate", os.path.join(TEX_DIR, "nz_roof_slate_dark.jpg"),
                                   os.path.join(TEX_DIR, "nz_roof_slate_dark_nor.jpg"), normal_str=0.95, rough_val=0.76, spec=0.24))
    reg("roof_brown", make_pbr_mat(f"{prefix}_RoofBrown", os.path.join(TEX_DIR, "nz_roof_brown.jpg"), rough_val=0.82, spec=0.20))
    if extra_roof_orange:
        reg("roof_orange", make_pbr_mat(f"{prefix}_RoofOrange", os.path.join(TEX_DIR, "nz_roof_orange.jpg"),
                                        os.path.join(TEX_DIR, "nz_roof_clay_red_nor.jpg"), normal_str=1.0, rough_val=0.74, spec=0.24))
    else:
        idx["roof_orange"] = idx["roof_red"]
    if extra_hedge:
        reg("hedge", make_pbr_mat(f"{prefix}_Hedge", os.path.join(TEX_DIR, "nz_hedge_foliage.jpg"),
                                  os.path.join(TEX_DIR, "nz_hedge_foliage_nor.jpg"), normal_str=0.95, rough_val=0.86, spec=0.12))
    else:
        idx["hedge"] = idx["grass"]

    reg("fw_red", make_pbr_mat(f"{prefix}_FWRed", os.path.join(TEX_DIR, "nz_wood_fachwerk_red.jpg"), rough_val=0.78, spec=0.18))
    reg("fw_dark", make_pbr_mat(f"{prefix}_FWDark", os.path.join(TEX_DIR, "nz_wood_fachwerk_dark.jpg"), rough_val=0.82, spec=0.16))
    reg("awn_red", make_pbr_mat(f"{prefix}_AwnRed", os.path.join(TEX_DIR, "nz_awning_red.jpg"), rough_val=0.82, spec=0.14))
    reg("awn_blue", make_pbr_mat(f"{prefix}_AwnBlue", os.path.join(TEX_DIR, "nz_awning_blue.jpg"), rough_val=0.82, spec=0.14))

    # Solid trim, glass, rails, signals, atlas & vegetation
    reg("glass", make_solid_mat(f"{prefix}_Glass", (0.04, 0.07, 0.11), roughness=0.14, metallic=0.12, spec=0.68))
    reg("frame_w", make_solid_mat(f"{prefix}_FrameW", (0.86, 0.86, 0.84), roughness=0.52, spec=0.30))
    reg("sill", make_solid_mat(f"{prefix}_Sill", (0.68, 0.66, 0.62), roughness=0.72, spec=0.22))
    reg("galv", make_solid_mat(f"{prefix}_Galv", (0.52, 0.55, 0.58), roughness=0.42, metallic=0.64, spec=0.45))
    reg("dark", make_solid_mat(f"{prefix}_Dark", (0.18, 0.20, 0.23), roughness=0.48, metallic=0.45, spec=0.38))
    reg("rail", make_solid_mat(f"{prefix}_Rail", (0.36, 0.32, 0.29), roughness=0.40, metallic=0.74, spec=0.55))
    reg("sleep", make_solid_mat(f"{prefix}_Sleeper", (0.48, 0.47, 0.45), roughness=0.88, spec=0.14))
    reg("bulb", make_solid_mat(f"{prefix}_Bulb", (0.98, 0.96, 0.88), roughness=0.18, spec=0.45))
    reg("sig_r", make_solid_mat(f"{prefix}_SigR", (0.92, 0.14, 0.12), roughness=0.24, spec=0.40))
    reg("sig_a", make_solid_mat(f"{prefix}_SigA", (0.94, 0.68, 0.10), roughness=0.24, spec=0.40))
    reg("sig_g", make_solid_mat(f"{prefix}_SigG", (0.12, 0.82, 0.34), roughness=0.24, spec=0.40))
    reg("kvg_blue", make_solid_mat(f"{prefix}_KvgBlue", (0.04, 0.16, 0.44), roughness=0.36, metallic=0.20, spec=0.45))
    reg("kvg_green", make_solid_mat(f"{prefix}_KvgGreen", (0.03, 0.34, 0.14), roughness=0.45, spec=0.30))
    reg("kvg_yellow", make_solid_mat(f"{prefix}_KvgYellow", (0.94, 0.78, 0.10), roughness=0.46, spec=0.30))
    reg("atlas", make_pbr_mat(f"{prefix}_Atlas", os.path.join(TEX_DIR, "nz_sign_atlas.png"), rough_val=0.38, spec=0.40))
    reg("bark", make_pbr_mat(f"{prefix}_Bark", os.path.join(TEX_DIR, "nz_bark.jpg"), rough_val=0.92, spec=0.10))
    reg("leaf1", make_pbr_mat(f"{prefix}_LeafDeep", os.path.join(TEX_DIR, "nz_leaf_deep.png"),
                              rough_val=0.74, spec=0.14, alpha_clip=True, cutoff=0.42, double_sided=True))
    reg("leaf2", make_pbr_mat(f"{prefix}_LeafSun", os.path.join(TEX_DIR, "nz_leaf_sun.png"),
                              rough_val=0.72, spec=0.14, alpha_clip=True, cutoff=0.42, double_sided=True))
    return mats, idx


def export_sector_glb(ab: ArchBuilder, mats, obj_name: str, file_stem: str):
    mesh = bpy.data.meshes.new(obj_name + "_Mesh")
    ab.bm.to_mesh(mesh)
    ab.bm.free()
    used = sorted({p.material_index for p in mesh.polygons})
    remap = {old: new for new, old in enumerate(used)}
    for idx in used:
        mesh.materials.append(mats[idx])
    for p in mesh.polygons:
        p.material_index = remap[p.material_index]
    obj = bpy.data.objects.new(obj_name, mesh)
    bpy.context.collection.objects.link(obj)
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
    print(f"[EXPORT-NZ] {file_stem:40s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB ({kb/1024:.2f} MB) -> {glb_path}", flush=True)
    return tris, kb


# ==============================================================================
# SECTOR 1: kassel_niederzwehren_center.glb (Dennhaeuser Str. / Frankfurter Str. / Am Wehrturm)
# ==============================================================================
def build_niederzwehren_center(nz_data, nz_tg):
    clear_scene()
    fr = LocalFrame(*ANCHORS["kassel_niederzwehren_center"], nz_tg)
    mats, M = build_common_mats("NZC", extra_roof_orange=False, extra_hedge=True)
    ab = ArchBuilder()
    rng = random.Random(3413401)

    X0, X1, Z0, Z1 = 4605.0, 4815.0, -3700.0, -3495.0

    # 1. ROADS FROM EXACT w/*.json.gz EDGES IN CENTER FOOTPRINT!
    for rd in nz_data["roads"]:
        runs = clip_polyline_bbox(rd["pts"], X0, X1, Z0, Z1, pad=12.0)
        if not runs:
            continue
        w = max(3.6, float(rd["w"]))
        is_main = ("Frankfurter" in rd["name"]) or ("Dennhäuser" in rd["name"])
        for run in runs:
            if len(run) < 2:
                continue
            add_road_strip(ab, fr, run, w * 0.52, w * 0.52, M["asph"],
                           M["mark"] if is_main else None,
                           uv_sc=6.0, skirt=0.30,
                           dash_center=(is_main and w >= 5.6),
                           edge_lines=is_main,
                           feather_start=True, feather_end=True,
                           extra_y=(0.012 if "Frankfurter" in rd["name"] else 0.004))

    # Compact paved junction apron strictly inside the Frankfurter Str. / Dennhaeuser Str. intersection core!
    p_j = fr.road_pt(4716.0, -3578.0, -0.008)
    add_uv_box(ab, p_j - Z_UP * 0.14, Vector((26.0, 22.0, 0.28)), 0.12, M["asph"], 6.0)

    # Sidewalks lining both sides of Frankfurter Strasse & Dennhaeuser Strasse!
    add_sidewalk_strip(ab, fr, [(4684.0, -3500.0), (4695.0, -3565.0), (4697.0, -3630.0), (4698.0, -3700.0)],
                       -4.2, 3.2, M["sidewalk"], M["curb"])
    add_sidewalk_strip(ab, fr, [(4724.0, -3505.0), (4730.0, -3565.0), (4734.0, -3630.0), (4735.0, -3700.0)],
                       +3.8, 3.2, M["sidewalk"], M["curb"])
    add_sidewalk_strip(ab, fr, [(4736.0, -3575.0), (4755.0, -3554.0), (4785.0, -3522.0)],
                       -5.2, 2.8, M["sidewalk"], M["curb"])
    add_sidewalk_strip(ab, fr, [(4728.0, -3560.0), (4748.0, -3544.0), (4775.0, -3512.0)],
                       +5.0, 2.6, M["sidewalk"], M["curb"])

    # 2. EXACT DENNHAEUSER STR. SPLITTER ISLAND + CORNER WALL + FLOWERBED (match3_dennhaeuser_sv.png!)
    # Narrow concrete-curbed splitter island between inbound & outbound Dennhaeuser Str. lanes!
    isl_pts = [(4730.5, -3570.0), (4737.5, -3564.0), (4744.5, -3558.5)]
    add_sidewalk_strip(ab, fr, isl_pts, 0.0, 1.55, M["sidewalk"], M["curb"], curb_h=0.14, extra_y=0.02)
    # Zeichen 222 (Rechts vorbei) + Leitbake 605 at the SE tip of splitter island facing arriving drivers!
    p_s1 = fr.road_pt(4742.5, -3560.2, 0.14)
    f_se = Vector((0.76, -0.65, 0.0)).normalized()
    ab.add_cyl(p_s1 - Z_UP * 0.2, p_s1 + Z_UP * 2.55, 0.036, 0.036, 6, M["galv"])
    add_atlas_sign(ab, p_s1 + Z_UP * 2.10 + f_se * 0.055, f_se, 0.62, 0.62, "stvo_222", M["atlas"], M["galv"], 0.03, double_sided=False)
    add_atlas_sign(ab, p_s1 + Z_UP * 1.15 + f_se * 0.055, f_se, 0.30, 0.96, "stvo_605", M["atlas"], M["galv"], 0.03, double_sided=True)
    # Signal mast + Zeichen 205 (Yield) slightly further NW on the splitter island!
    p_s2 = fr.road_pt(4736.5, -3565.5, 0.14)
    add_traffic_signal(ab, p_s2, f_se, M["galv"], M["dark"], M["sig_r"], M["sig_a"], M["sig_g"], height=4.4)
    add_atlas_sign(ab, p_s2 + Z_UP * 3.10 + f_se * 0.09, f_se, 0.78, 0.72, "stvo_205", M["atlas"], M["galv"], 0.03)

    # Low white corner retaining wall with red/black accent stripe + flowerbed on NE side of Dennhaeuser Str. (right side of match3_dennhaeuser_sv.png!)
    p_w0 = fr.road_pt(4744.0, -3582.0, 0.0)
    add_uv_box(ab, p_w0 + Z_UP * 0.45, Vector((9.5, 0.45, 0.90)), 0.78, M["white"], 3.0)
    add_uv_box(ab, p_w0 + Z_UP * 0.52 + Vector((0.20, 0.20, 0.0)), Vector((7.2, 0.12, 0.24)), 0.78, M["sig_r"], 2.0)
    add_uv_box(ab, p_w0 + Z_UP * 0.28 + Vector((0.20, 0.20, 0.0)), Vector((7.2, 0.12, 0.14)), 0.78, M["dark"], 2.0)
    # Flowerbed hedge island behind retaining wall
    add_uv_box(ab, fr.road_pt(4748.0, -3585.0, 0.35), Vector((8.0, 3.8, 0.70)), 0.78, M["hedge"], 1.8)

    # Cast-iron round manhole covers on Dennhaeuser Str. & Frankfurter Str.
    for mx, mz in [(4749.0, -3554.0), (4739.5, -3568.5), (4706.5, -3574.0), (4725.0, -3615.0)]:
        pm = fr.road_pt(mx, mz, 0.012)
        ab.add_cyl(pm - Z_UP * 0.02, pm + Z_UP * 0.012, 0.44, 0.44, 10, M["dark"])

    # 3. CENTRAL KVG TRAM 5/6/7 TRACKS + SIDEWALK-EDGE CROSS-SPAN CATENARY + DENNHAEUSER STRASSE TRAM STOP!
    for r_idx, rl in enumerate(nz_data["rails"]):
        runs = clip_polyline_bbox(rl["pts"], X0, X1, Z0, Z1, pad=18.0)
        for run in runs:
            if len(run) >= 2:
                pts_xyz = [[p[0], 0.0, p[1]] for p in run]
                add_tram_track(ab, fr, pts_xyz, M["cobble"], M["sleep"], M["rail"], M["curb"],
                               bed_half_w=1.42, bed_dy=0.025, sleepers=False, curbed=False)
                # Overhead cross-span catenary poles safely on outer sidewalk curbs (+-13.5 m, ZERO poles in lanes!)
                if r_idx in (0, 1, 5):
                    add_catenary_line(ab, fr, pts_xyz, M["galv"], M["dark"], spacing=38.0, pole_side=13.5, cross_span=True)

    # KVG "Dennhaeuser Strasse" Twin Boarding Platforms (Z = -3598 .. -3644 on BOTH sides of dual tram tracks!)
    for side_x, s_dir in ((4712.8, -1.0), (4722.2, +1.0)):
        plat_pts = [(side_x, -3598.0), (side_x, -3614.0), (side_x, -3630.0), (side_x, -3644.0)]
        add_sidewalk_strip(ab, fr, plat_pts, 0.0, 2.55, M["sidewalk"], M["curb"], curb_h=0.28, extra_y=0.02)
        # Yellow tactile safety strip along track-facing edge!
        tact_x = side_x - s_dir * 0.96
        add_sidewalk_strip(ab, fr, [(tact_x, -3599.0), (tact_x, -3643.0)], 0.0, 0.36, M["yellow"], M["yellow"], curb_h=0.295, extra_y=0.02)
        # Tubular galvanized pedestrian guardrail on outer carriageway-facing edge!
        gx = side_x + s_dir * 1.16
        for gz in range(-3642, -3600, 3):
            gp = fr.road_pt(gx, float(gz), 0.28)
            ab.add_cyl(gp, gp + Z_UP * 1.05, 0.028, 0.028, 5, M["galv"])
        ab.add_cyl(fr.road_pt(gx, -3642.0, 1.30), fr.road_pt(gx, -3600.0, 1.30), 0.032, 0.032, 5, M["galv"])
        ab.add_cyl(fr.road_pt(gx, -3642.0, 0.84), fr.road_pt(gx, -3600.0, 0.84), 0.024, 0.024, 5, M["galv"])

        # Modern KVG Glass-and-Steel Passenger Shelter (Wartehaeuschen) + Timber Bench + Map Vitrine!
        sh_p = fr.road_pt(side_x, -3620.0, 0.28)
        f_tr = Vector((-s_dir, 0.0, 0.0))  # facing the tram tracks!
        # Flat overhanging dark steel canopy roof (4.8 m long x 1.85 m deep)
        add_uv_box(ab, sh_p + Z_UP * 2.52, Vector((1.85, 4.80, 0.12)), 0.0, M["dark"], 2.0)
        # 4 slim steel posts + glazed back & side panels
        for py in (-2.2, 2.2):
            for px in (-0.75, 0.75):
                ab.add_cyl(sh_p + Vector((px, py, 0.0)), sh_p + Vector((px, py, 2.50)), 0.045, 0.045, 6, M["dark"])
        add_uv_box(ab, sh_p + Vector((s_dir * 0.74, 0.0, 1.25)), Vector((0.06, 4.40, 2.25)), 0.0, M["glass"], 2.0)
        # Timber bench inside shelter
        add_uv_box(ab, sh_p + Vector((s_dir * 0.36, 0.0, 0.48)), Vector((0.46, 2.60, 0.07)), 0.0, M["fw_dark"], 1.5)
        # Illuminated Kassel Tramnetz City Map Vitrine at south end of shelter
        add_atlas_sign(ab, sh_p + Vector((0.0, -2.25, 1.35)), Vector((0.0, -1.0, 0.0)), 1.35, 1.65, "kvg_map", M["atlas"], M["dark"], 0.14, double_sided=True)
        # Authentic royal-blue KVG 'HH' Monolith Totem + 1.10 x 0.90 m cantilevered silver-post KVG DFI facing ALONG Frankfurter Str.!
        tot_p = fr.road_pt(side_x + s_dir * 0.55, -3606.0, 0.28)
        kdfi.add_kvg_hh_monolith(
            ab, tot_p, Vector((0.0, -1.0, 0.0)),
            lambda c, fd, w, h, th: add_atlas_sign(ab, c, fd, w, h, "kvg_stop_dennhaeuser", M["atlas"], M["dark"], th, double_sided=True),
            mat_blue=M["kvg_blue"], mat_dark=M["dark"], mat_yellow=M["kvg_yellow"], mat_white=M["frame_w"], mat_green=M["kvg_green"],
        )
        dfi_p = fr.road_pt(side_x + s_dir * 0.68, -3632.0, 0.28)
        kdfi.add_kvg_dfi_pole(
            ab, dfi_p, Vector((0.0, -1.0, 0.0)), f_tr,
            lambda c, fd, w, h, th: add_atlas_sign(ab, c, fd, w, h, "kvg_dfi_led", M["atlas"], M["dark"], th, double_sided=True),
            mat_silver=M["galv"], mat_dark=M["dark"], mat_blue=M["kvg_blue"], mat_yellow=M["kvg_yellow"],
            mat_white=M["frame_w"], mat_green=M["kvg_green"], mat_red=M["sig_r"],
            cab_w=1.10, cab_h=0.90,
        )

    # Junction Traffic Signals + StVO Signs (Zeichen 205, 267 Verbot der Einfahrt, 306, street plates!)
    for (sx, sz, fx, fy) in [
        (4708.0, -3585.0, 0.0, 1.0),
        (4726.0, -3588.0, 0.0, -1.0),
        (4698.0, -3560.0, 0.8, 0.5),
    ]:
        add_traffic_signal(ab, fr.road_pt(sx, sz, 0.0), Vector((fx, fy, 0.0)), M["galv"], M["dark"], M["sig_r"], M["sig_a"], M["sig_g"], height=4.6)

    # Prominent Verbot der Einfahrt (267) + Yield (205) + Priority (306) + Dennhaeuser Strasse sign
    for (sx, sz, fx, fy, skey, sw, sh) in [
        (4727.5, -3585.0, 0.65, -0.75, "stvo_205", 0.78, 0.72),
        (4725.5, -3561.5, -0.75, 0.65, "stvo_267", 0.66, 0.66),
        (4696.0, -3544.5, 0.15, -0.98, "stvo_306", 0.62, 0.62),
        (4740.5, -3574.0, 0.70, -0.70, "street_dennhaeuser", 1.15, 0.28),
    ]:
        sp = fr.road_pt(sx, sz, 0.0)
        fv_sg = Vector((fx, fy, 0.0)).normalized()
        ab.add_cyl(sp - Z_UP * 0.2, sp + Z_UP * 2.85, 0.036, 0.036, 6, M["galv"])
        add_atlas_sign(ab, sp + Z_UP * 2.40 + fv_sg * 0.055, fv_sg, sw, sh, skey, M["atlas"], M["galv"], 0.03, double_sided=False)

    # 4. HERO & NEIGHBORHOOD BUILDINGS ON EXACT HVBG LoD2 FOOTPRINTS (match3_dennhaeuser_sv.png 1:1!)
    pal_walls = [M["cream"], M["ochre"], M["white"], M["terra"], M["sage"]]
    pal_roofs = [M["roof_red"], M["roof_slate"], M["roof_brown"]]
    shop_cycle = ["shop_baeckerei", "shop_apotheke", "shop_cafe", "shop_metzgerei", "shop_friseur"]

    built_count = 0
    for bi, b in enumerate(nz_data["buildings"]):
        bcx, bcz = b["cx"], b["cz"]
        if not (X0 - 10 <= bcx <= X1 + 10 and Z0 - 5 <= bcz <= Z1 + 5):
            continue
        if b["len"] * b["wid"] < 65.0:
            continue
        addr = b.get("addr", "")
        style = {
            "hero": ("Frankfurter" in addr or "Dennhäuser" in addr),
            "wall_mat": pal_walls[bi % len(pal_walls)],
            "roof_mat": pal_roofs[bi % len(pal_roofs)],
            "roof_type": "gable" if b["ridge_h"] >= 0.8 else "flat",
            "balconies": False,
            "erker": False,
            "fachwerk": None,
            "shop_key": None,
            "dormers": False,
        }

        # SPECIFIC 1:1 HERO OVERRIDES MATCHING match3_dennhaeuser_sv.png!
        if "Frankfurter Straße 298" in addr or (abs(bcx - 4682.9) < 5 and abs(bcz + 3572.8) < 5):
            # ELISABETH-SELBERT-HAUS (#298): Iconic red-timbered Hessian Fachwerk twin-gable landmark!
            style.update({
                "wall_mat": M["white"], "roof_mat": M["roof_red"], "roof_type": "gable",
                "fachwerk": "red", "cross_gable": True, "force_eave_h": 7.6, "force_ridge_h": 4.4,
                "plaque_key": "plaque_elisabeth", "plaque_side": 1.0, "dormers": False,
            })
        elif "Frankfurter Straße 296" in addr or (abs(bcx - 4678.2) < 5 and abs(bcz + 3595.4) < 5):
            # Frankfurter Str. 296: 2-story warm red-brick commercial/civic building with white lintel band!
            style.update({
                "wall_mat": M["brick"], "roof_mat": M["roof_slate"], "roof_type": "gable",
                "white_band": True, "force_eave_h": 7.4, "force_ridge_h": 2.6, "dormers": False,
            })
        elif "Frankfurter Straße 294" in addr or (abs(bcx - 4675.8) < 5 and abs(bcz + 3610.4) < 5):
            # Frankfurter Str. 294: Historic dark-timbered Fachwerk house + warm brown clay pitched roof!
            style.update({
                "wall_mat": M["cream"], "roof_mat": M["roof_brown"], "roof_type": "gable",
                "fachwerk": "dark", "force_eave_h": 7.0, "force_ridge_h": 4.5,
            })
        elif "Frankfurter Straße 292" in addr or (abs(bcx - 4681.1) < 5 and abs(bcz + 3652.0) < 5):
            # Frankfurter Str. 292/290: 3-story tan hipped corner building + blue mural + Wehrturm-Apotheke!
            style.update({
                "wall_mat": M["ochre"], "roof_mat": M["roof_slate"], "roof_type": "hip",
                "mural_panel": True, "shop_key": "shop_apotheke", "shop_side": 1, "balconies": True,
            })
        elif "Frankfurter Straße 300" in addr or (abs(bcx - 4683.9) < 5 and abs(bcz + 3554.2) < 5):
            # Frankfurter Str. 300: Historic white/dark-timbered gabled villa south of #298!
            style.update({
                "wall_mat": M["white"], "roof_mat": M["roof_brown"], "roof_type": "gable",
                "fachwerk": "dark", "force_eave_h": 7.8, "force_ridge_h": 3.8,
            })
        elif "Frankfurter Straße 285" in addr or (abs(bcx - 4747.2) < 5 and abs(bcz + 3597.4) < 5):
            # NE corner of Dennhaeuser Str. / Frankfurter Str.: 3-story tan retail corner with Baeckerei & blue panel!
            style.update({
                "wall_mat": M["ochre"], "roof_mat": M["roof_slate"], "roof_type": "hip",
                "mural_panel": True, "shop_key": "shop_baeckerei", "shop_side": -1, "balconies": True,
            })
        elif "Dennhäuser Straße 3" in addr or (abs(bcx - 4773.6) < 5 and abs(bcz + 3563.2) < 5):
            style.update({
                "wall_mat": M["cream"], "roof_mat": M["roof_red"], "roof_type": "gable",
                "shop_key": "shop_cafe", "shop_side": -1, "balconies": True,
            })
        elif "Frankfurter Straße 271" in addr or (abs(bcx - 4753.2) < 5 and abs(bcz + 3656.8) < 5):
            # 4-story cream apartment block with white 3D balconies & terracotta roof (far right of match3_dennhaeuser_sv.png!)
            style.update({
                "wall_mat": M["cream"], "roof_mat": M["roof_red"], "roof_type": "gable",
                "balconies": True, "white_balcony": True, "shop_key": "shop_metzgerei", "shop_side": 1,
            })
        elif "Frankfurter Straße 291" in addr or (abs(bcx - 4739.6) < 5 and abs(bcz + 3517.1) < 5):
            style.update({
                "wall_mat": M["cream"], "roof_mat": M["roof_red"], "roof_type": "gable",
                "balconies": True, "white_balcony": True, "shop_key": "shop_friseur", "shop_side": -1,
            })
        elif "Am Wehrturm" in addr or "Am Fronhof" in addr:
            style.update({
                "wall_mat": M["cream"] if bi % 2 == 0 else M["white"],
                "roof_mat": M["roof_red"] if bi % 2 == 0 else M["roof_brown"],
                "fachwerk": "dark" if (b["len"] < 24.0 and bi % 2 == 0) else None,
                "balconies": (b["eave_h"] >= 11.0),
            })
        else:
            if b["eave_h"] >= 9.5:
                style["balconies"] = (bi % 2 == 0)
            if "Frankfurter" in addr:
                style["shop_key"] = shop_cycle[bi % len(shop_cycle)]

        add_detailed_building(ab, fr, b, style, M)
        built_count += 1

    # 5. STREETLAMPS & DECIDUOUS STREET TREES (matching match3_dennhaeuser_sv.png framing!)
    for (lx, lz, dx, dy) in [
        (4696.0, -3525.0, 1.0, 0.0), (4698.0, -3565.0, 1.0, 0.0), (4699.0, -3610.0, 1.0, 0.0),
        (4700.0, -3655.0, 1.0, 0.0), (4735.0, -3535.0, -1.0, 0.0), (4736.0, -3585.0, -1.0, 0.0),
        (4736.0, -3635.0, -1.0, 0.0), (4736.0, -3680.0, -1.0, 0.0), (4755.0, -3545.0, -0.7, -0.7),
    ]:
        add_cobra_street_lamp(ab, fr.road_pt(lx, lz, 0.10), Vector((dx, dy, 0.0)), M["galv"], M["dark"], M["bulb"], height=8.2)

    # Verges kept clear of legacy baked trees (DriveSim spawns real instanced PBR trees).

    print(f"[NZ-CENTER] Built {built_count} true-3D buildings + KVG Dennhaeuser Str. Tram Stop + Streetscape")
    return export_sector_glb(ab, mats, "Kassel_Niederzwehren_Center", "kassel_niederzwehren_center")


# ==============================================================================
# SECTOR 2: kassel_niederzwehren_north_frankfurter.glb (Frankfurter Str. North, Gruenderzeit & Kiosk Anno 1900)
# ==============================================================================
def build_niederzwehren_north(nz_data, nz_tg):
    clear_scene()
    fr = LocalFrame(*ANCHORS["kassel_niederzwehren_north_frankfurter"], nz_tg)
    mats, M = build_common_mats("NZN", extra_roof_orange=False, extra_hedge=False)
    ab = ArchBuilder()
    rng = random.Random(3413402)

    X0, X1, Z0, Z1 = 4660.0, 4860.0, -3995.0, -3698.0

    # 1. ROADS FROM EXACT w/*.json.gz EDGES ALONG FRANKFURTER STRASSE NORTH!
    for rd in nz_data["roads"]:
        runs = clip_polyline_bbox(rd["pts"], X0, X1, Z0, Z1, pad=10.0)
        if not runs:
            continue
        w = max(3.8, float(rd["w"]))
        is_fr = "Frankfurter" in rd["name"]
        if (not is_fr) and w < 5.0:
            continue
        for run in runs:
            if len(run) < 2:
                continue
            add_road_strip(ab, fr, run, w * 0.52, w * 0.52, M["asph"],
                           M["mark"] if is_fr else None,
                           uv_sc=6.0, skirt=0.30,
                           dash_center=(is_fr and w >= 5.5),
                           edge_lines=is_fr,
                           feather_start=True, feather_end=True,
                           extra_y=(0.012 if is_fr else 0.004))

    # Continuous granite-slab sidewalks + parked-bay curbs flanking BOTH sides of Frankfurter Str. North!
    sw_west = [(4700.0, -3700.0), (4706.0, -3740.0), (4724.0, -3785.0), (4745.0, -3835.0),
               (4766.0, -3885.0), (4787.0, -3935.0), (4812.0, -3992.0)]
    sw_east = [(4736.0, -3700.0), (4742.0, -3740.0), (4760.0, -3785.0), (4781.0, -3835.0),
               (4802.0, -3885.0), (4823.0, -3935.0), (4848.0, -3992.0)]
    add_sidewalk_strip(ab, fr, sw_west, -1.8, 3.4, M["sidewalk"], M["curb"])
    add_sidewalk_strip(ab, fr, sw_east, +1.8, 3.4, M["sidewalk"], M["curb"])

    # 2. CENTRAL KVG TRAM 5/6/7 TRACKBED & SIDEWALK-EDGE CROSS-SPAN CATENARY ALONG FRANKFURTER STR. NORTH!
    for r_idx, rl in enumerate(nz_data["rails"]):
        runs = clip_polyline_bbox(rl["pts"], X0, X1, Z0, Z1, pad=16.0)
        for run in runs:
            if len(run) >= 2:
                pts_xyz = [[p[0], 0.0, p[1]] for p in run]
                add_tram_track(ab, fr, pts_xyz, M["cobble"], M["sleep"], M["rail"], M["curb"],
                               bed_half_w=1.42, bed_dy=0.025, sleepers=False, curbed=False)
                # Cross-span catenary masts mounted cleanly on outer sidewalks (+-12.5 m -> ZERO poles in driving lanes!)
                if r_idx in (4,):
                    add_catenary_line(ab, fr, pts_xyz, M["galv"], M["dark"], spacing=36.0, pole_side=12.5, cross_span=True)

    # Traffic lights at Usbeckstrasse / Knorrstrasse & Korbacher Strasse junctions!
    for (sx, sz, fx, fy) in [
        (4785.0, -3905.0, -0.35, -0.92), (4808.0, -3908.0, 0.35, 0.92),
        (4712.0, -3720.0, 0.0, -1.0),    (4734.0, -3722.0, 0.0, 1.0),
    ]:
        add_traffic_signal(ab, fr.road_pt(sx, sz, 0.0), Vector((fx, fy, 0.0)), M["galv"], M["dark"], M["sig_r"], M["sig_a"], M["sig_g"], height=4.6)

    # 3. GRUENDERZEIT & CLASSIC NORTH HESSIAN PERIMETER BLOCKS + KIOSK ANNO 1900!
    pal_walls = [M["ochre"], M["cream"], M["terra"], M["sage"], M["brick"], M["white"]]
    pal_roofs = [M["roof_red"], M["roof_slate"], M["roof_brown"]]
    shop_list = ["shop_baeckerei", "shop_cafe", "shop_apotheke", "shop_metzgerei", "shop_friseur"]

    built_count = 0
    for bi, b in enumerate(nz_data["buildings"]):
        bcx, bcz = b["cx"], b["cz"]
        if not (X0 - 8 <= bcx <= X1 + 8 and Z0 <= bcz <= Z1):
            continue
        if b["len"] * b["wid"] < 85.0:
            continue
        addr = b.get("addr", "")
        # Focus North corridor cleanly on Frankfurter Str. boulevard & immediate side corners (within ~52 m of tram axis!)
        rail_x_at_z = 4717.0 + (-3700.0 - bcz) * 0.39
        if abs(bcx - rail_x_at_z) > 52.0:
            continue
        is_frankfurter = ("Frankfurter" in addr) or ("Knorrstraße 2" in addr)
        style = {
            "hero": is_frankfurter,
            "wall_mat": pal_walls[bi % len(pal_walls)],
            "roof_mat": pal_roofs[bi % len(pal_roofs)],
            "roof_type": "gable" if (b["ridge_h"] >= 0.8 or b["eave_h"] >= 9.0) else "flat",
            "balconies": (b["eave_h"] >= 9.2),
            "white_balcony": (bi % 2 == 0),
            "erker": (is_frankfurter and b["eave_h"] >= 11.0 and bi % 2 == 0),
            "dormers": (is_frankfurter and b["len"] >= 14.0 and b["ridge_h"] >= 1.4),
            "shop_key": None,
        }

        # Iconic KIOSK ANNO 1900 right at the Frankfurter Str. / Knorrstr. / Usbeckstr. corner!
        if ("Frankfurter Straße 246" in addr or "Frankfurter Straße 254" in addr
                or ("Knorrstraße 2" in addr and b["len"] > 20.0)):
            if "Frankfurter Straße 254" in addr or "Knorrstraße 2" in addr or "246" in addr:
                style.update({
                    "wall_mat": M["ochre"], "roof_mat": M["roof_slate"], "roof_type": "hip",
                    "erker": True, "balconies": True, "shop_key": "shop_kiosk_1900",
                    "shop_face_wxz": (rail_x_at_z, bcz),
                })
        elif is_frankfurter and b["len"] >= 11.0:
            style["shop_key"] = shop_list[built_count % len(shop_list)]
            style["shop_face_wxz"] = (rail_x_at_z, bcz)
            if "263a" in addr or "257" in addr or "278" in addr:
                style["wall_mat"] = M["cream"] if "263" in addr else M["terra"]
                style["roof_mat"] = M["roof_red"]
                style["erker"] = True
                style["balconies"] = True

        add_detailed_building(ab, fr, b, style, M)
        built_count += 1

    # 4. STREETLAMPS ALONG FRANKFURTER STRASSE NORTH (ZERO legacy baked trees!)
    for i in range(len(sw_west)):
        wx, wz = sw_west[i]
        add_cobra_street_lamp(ab, fr.road_pt(wx - 0.8, wz, 0.12), Vector((0.92, -0.38, 0.0)), M["galv"], M["dark"], M["bulb"], height=8.4)
    for i in range(len(sw_east)):
        wx, wz = sw_east[i]
        add_cobra_street_lamp(ab, fr.road_pt(wx + 0.8, wz, 0.12), Vector((-0.92, 0.38, 0.0)), M["galv"], M["dark"], M["bulb"], height=8.4)

    print(f"[NZ-NORTH] Built {built_count} true-3D Gruenderzeit/perimeter buildings + Kiosk Anno 1900 + Tram Corridor")
    return export_sector_glb(ab, mats, "Kassel_Niederzwehren_North_Frankfurter", "kassel_niederzwehren_north_frankfurter")


# ==============================================================================
# SECTOR 3: kassel_brueckenhof_crossing.glb (Iconic Staggered Tramway Crossing!)
# ==============================================================================
def build_brueckenhof_crossing(br_data, br_tg):
    clear_scene()
    fr = LocalFrame(*ANCHORS["kassel_brueckenhof_crossing"], br_tg)
    mats, M = build_common_mats("BRK", extra_roof_orange=True, extra_hedge=True)
    ab = ArchBuilder()
    rng = random.Random(3413403)

    X0, X1, Z0, Z1 = 3115.0, 3285.0, -3030.0, -2865.0

    # 1. EXACT STAGGERED CROSSING ROADS FROM w/*.json.gz!
    for rd in br_data["roads"]:
        runs = clip_polyline_bbox(rd["pts"], X0, X1, Z0, Z1, pad=10.0)
        if not runs:
            continue
        w = max(3.6, float(rd["w"]))
        is_cross = ("Hannah" in rd["name"]) or ("Bornwiesen" in rd["name"]) or (rd["id"] in (115332, 247568, 260633, 260634, 260635))
        for run in runs:
            if len(run) < 2:
                continue
            add_road_strip(ab, fr, run, w * 0.52, w * 0.52, M["asph"],
                           M["mark"] if is_cross else None,
                           uv_sc=5.5, skirt=0.28,
                           dash_center=False,
                           edge_lines=is_cross,
                           feather_start=True, feather_end=True,
                           extra_y=(0.015 if is_cross else 0.005))

    # Flush concrete crossing slab deck spanning cleanly across BOTH tram tracks at the staggered jog!
    p_deck = fr.road_pt(3198.2, -2947.8, 0.006)
    add_uv_box(ab, p_deck - Z_UP * 0.14, Vector((14.2, 6.4, 0.28)), -0.22, M["asph"], 5.5)

    # Sidewalks hugging Untere Bornwiesenstr. (front of House #2 & #49) and Hannah-Arendt-Str. with ZERO grass gap!
    add_sidewalk_strip(ab, fr, [(3120.0, -2950.8), (3155.0, -2946.6), (3188.0, -2942.6)], -3.85, 2.35, M["sidewalk"], M["curb"])
    add_sidewalk_strip(ab, fr, [(3120.0, -2950.8), (3155.0, -2946.6), (3188.0, -2942.6)], +3.85, 2.35, M["sidewalk"], M["curb"])
    add_sidewalk_strip(ab, fr, [(3207.3, -2941.9), (3224.1, -2948.2), (3228.0, -2948.7), (3250.6, -2944.7), (3282.0, -2946.9)], -3.85, 2.35, M["sidewalk"], M["curb"])
    add_sidewalk_strip(ab, fr, [(3207.3, -2941.9), (3224.1, -2948.2), (3228.0, -2948.7), (3250.6, -2944.7), (3282.0, -2946.9)], +3.85, 2.35, M["sidewalk"], M["curb"])

    # Light-beige paved forecourt plaza in front of Christliche Gemeinde Kassel-Brueckenhof (House #48, match1_brueckenhofstr_satellite.png!)
    p_plaza = fr.terrain_pt(3233.0, -2935.0, 0.12)
    add_uv_box(ab, p_plaza - Z_UP * 0.18, Vector((18.5, 16.5, 0.36)), 0.78, M["sidewalk"], 3.2)

    # 2. RAISED CURBED DUAL-TRACK KVG TRAMWAY BED + SLEEPERS + 4 STEEL RAILS + CATENARY!
    for idx_r, rl in enumerate(br_data["rails"]):
        runs = clip_polyline_bbox(rl["pts"], X0, X1, Z0, Z1, pad=16.0)
        for run in runs:
            if len(run) >= 2:
                pts_xyz = [[p[0], 0.0, p[1]] for p in run]
                add_tram_track(ab, fr, pts_xyz, M["ballast"], M["sleep"], M["rail"], M["curb"],
                               bed_half_w=1.55, bed_dy=0.055, sleepers=True, curbed=True)
                if idx_r == 0:
                    add_catenary_line(ab, fr, pts_xyz, M["galv"], M["dark"], spacing=30.0, pole_side=3.6, cross_span=True)

    # 3. ICONIC DENSE GREEN TREE & HEDGE BARRIER BLOCKING STRAIGHT-AHEAD (match1_brueckenhofstr_osm_annotated.png!)
    # East barrier: dense continuous clipped hedge wall (2.1 m tall) + 6 mature dense trees immediately SOUTH of Hannah-Arendt-Str.!
    east_hedge_pts = [(3212.2, -2935.5), (3217.0, -2922.0), (3222.2, -2908.0), (3228.0, -2893.5)]
    for i in range(len(east_hedge_pts) - 1):
        p0 = fr.terrain_pt(*east_hedge_pts[i], 0.0)
        p1 = fr.terrain_pt(*east_hedge_pts[i + 1], 0.0)
        mid = 0.5 * (p0 + p1) + Z_UP * 1.05
        d = p1 - p0
        add_uv_box(ab, mid, Vector((d.length + 0.4, 2.2, 2.2)), math.atan2(d.y, d.x), M["hedge"], 1.8)
    # East hedge barrier kept clear of legacy baked trees (DriveSim spawns real instanced PBR trees).

    # West median clipped hedge strip immediately south of the crossing between tram tracks & west Brueckenhofstr. lane!
    west_hedge_pts = [(3194.5, -2941.0), (3199.5, -2928.0), (3206.5, -2914.0), (3214.0, -2898.0)]
    for i in range(len(west_hedge_pts) - 1):
        p0 = fr.terrain_pt(*west_hedge_pts[i], 0.0)
        p1 = fr.terrain_pt(*west_hedge_pts[i + 1], 0.0)
        mid = 0.5 * (p0 + p1) + Z_UP * 0.78
        d = p1 - p0
        add_uv_box(ab, mid, Vector((d.length + 0.2, 1.35, 1.65)), math.atan2(d.y, d.x), M["hedge"], 1.8)
    # Hedge tips kept clean without legacy card-bush clusters.

    # Garden hedges lining House #2 & House #49 along Untere Bornwiesenstrasse!
    for (x_a, z_a, x_b, z_b) in [
        (3158.0, -2949.5, 3183.5, -2946.5),  # House #2 front hedge
        (3152.0, -2939.5, 3184.0, -2936.0),  # House #49 front hedge
        (3209.5, -2954.5, 3230.0, -2953.5),  # House #52 south hedge
    ]:
        p0, p1 = fr.terrain_pt(x_a, z_a, 0.0), fr.terrain_pt(x_b, z_b, 0.0)
        d = p1 - p0
        add_uv_box(ab, 0.5 * (p0 + p1) + Z_UP * 0.55, Vector((d.length, 0.65, 1.15)), math.atan2(d.y, d.x), M["hedge"], 1.6)

    # 4. ALL 8 REAL STVO SIGNS AT EXACT EXTRACTED FSB COORDINATES + STREET NAME PLATES!
    # DriveSim sign yaw convention: yaw=0 faces North (+Y in Blender, -Z in world); face_dir = (sin(yaw), cos(yaw), 0)
    sign_specs = [
        # (wx, wz, yaw, key, w, h, extra_cycle_sign)
        (3208.17, -2931.76,  0.36,  "stvo_267",          0.66, 0.66, False),  # East oneway south mouth (WRONG WAY!)
        (3213.41, -2933.73,  0.36,  "stvo_267",          0.66, 0.66, False),  # East oneway south mouth right post
        (3204.97, -2957.51, -2.84,  "stvo_250_anlieger", 0.66, 0.96, True),   # East oneway north (Anlieger frei + Radweg)
        (3193.68, -2951.54, -3.04,  "stvo_267",          0.66, 0.66, False),  # West oneway north mouth (WRONG WAY!)
        (3188.11, -2950.95, -3.04,  "stvo_267",          0.66, 0.66, False),  # West oneway north mouth left post
        (3190.22, -2931.11,  0.29,  "stvo_250_anlieger", 0.66, 0.96, True),   # West oneway south (Anlieger frei + Radweg)
        (3198.06, -2944.31,  1.77,  "stvo_201",          0.82, 0.82, False),  # Andreaskreuz west crossing side
        (3200.94, -2951.64, -1.37,  "stvo_201",          0.82, 0.82, False),  # Andreaskreuz east crossing side
    ]
    for (sx, sz, syaw, skey, sw, sh, add_237) in sign_specs:
        sp = fr.road_pt(sx, sz, 0.0)
        fdir = Vector((math.sin(syaw), math.cos(syaw), 0.0)).normalized()
        ab.add_cyl(sp - Z_UP * 0.25, sp + Z_UP * 2.85, 0.036, 0.036, 6, M["galv"])
        # Offset sign plate +5.5 cm in front of pole so pole NEVER pokes through sign face!
        add_atlas_sign(ab, sp + Z_UP * 2.30 + fdir * 0.055, fdir, sw, sh, skey, M["atlas"], M["galv"], 0.03)
        if add_237:
            add_atlas_sign(ab, sp + Z_UP * 1.48 + fdir * 0.055, fdir, 0.48, 0.48, "stvo_237", M["atlas"], M["galv"], 0.03)

    # Crisp German street-name signposts at the crossing corners!
    for (sx, sz, fx, fy, skey) in [
        (3210.5, -2947.5,  0.95,  0.30, "street_hannah"),
        (3209.5, -2948.5,  0.95,  0.30, "street_brueckenhof"),
        (3187.0, -2946.5,  0.95,  0.25, "street_bornwiesen"),
    ]:
        sp = fr.road_pt(sx, sz, 0.0)
        fvs = Vector((fx, fy, 0.0)).normalized()
        ab.add_cyl(sp - Z_UP * 0.2, sp + Z_UP * 2.65, 0.032, 0.032, 6, M["galv"])
        add_atlas_sign(ab, sp + Z_UP * 2.38 + fvs * 0.05, fvs, 1.05, 0.26, skey, M["atlas"], M["galv"], 0.025, double_sided=True)

    # 5. ALL NEIGHBORHOOD BUILDINGS ON EXACT HVBG LoD2 FOOTPRINTS (match1_brueckenhofstr_satellite.png 1:1!)
    pal_walls = [M["cream"], M["white"], M["ochre"], M["sage"], M["terra"]]
    built_count = 0
    for bi, b in enumerate(br_data["buildings"]):
        bcx, bcz = b["cx"], b["cz"]
        if not (X0 - 8 <= bcx <= X1 + 8 and Z0 - 8 <= bcz <= Z1 + 8):
            continue
        if b["len"] * b["wid"] < 42.0:
            continue
        addr = b.get("addr", "")
        style = {
            "hero": any(k in addr for k in ("Bornwiesenstraße 2", "Brückenhofstraße 49", "Brückenhofstraße 52", "Brückenhofstraße 48", "Brückenhofstraße 47", "Brückenhofstraße 54")),
            "wall_mat": pal_walls[bi % len(pal_walls)],
            "roof_mat": M["roof_slate"] if (bi % 2 == 0) else M["roof_red"],
            "roof_type": "gable" if b["ridge_h"] >= 0.8 else "flat",
            "balconies": (b["eave_h"] >= 9.0),
            "white_balcony": True,
            "dormers": False,
        }

        # SPECIFIC 1:1 HERO NEIGHBORHOOD HOMES MATCHING match1_brueckenhofstr_satellite.png!
        if "Untere Bornwiesenstraße 2" in addr and abs(bcx - 3177.4) < 5:
            # ICONIC ORANGE-ROOFED HOUSE #2 (Untere Bornwiesenstr. 2, directly ahead across the tracks!)
            style.update({
                "wall_mat": M["white"], "roof_mat": M["roof_orange"], "roof_type": "gable",
                "force_eave_h": 6.4, "force_ridge_h": 4.8, "skylight": True, "dormers": False, "balconies": False,
            })
        elif "Untere Bornwiesenstraße 2" in addr and abs(bcx - 3166.3) < 5:
            # Adjacent garage/outbuilding west of House #2
            style.update({
                "wall_mat": M["cream"], "roof_mat": M["roof_brown"], "roof_type": "gable",
                "force_eave_h": 3.4, "force_ridge_h": 1.6, "dormers": False, "balconies": False,
            })
        elif "Brückenhofstraße 49" in addr:
            # House #49 (SW corner, dark charcoal-slate multi-wing hipped roof + cream stucco + balcony!)
            style.update({
                "wall_mat": M["cream"], "roof_mat": M["roof_slate"], "roof_type": "hip",
                "balconies": True, "white_balcony": True,
            })
        elif "Brückenhofstraße 52" in addr:
            # House #52 (NE corner, large dark-grey hipped-roof multi-family house!)
            style.update({
                "wall_mat": M["cream"], "roof_mat": M["roof_slate"], "roof_type": "hip",
                "force_eave_h": 7.0, "force_ridge_h": 3.4, "balconies": True,
            })
        elif "Brückenhofstraße 48" in addr:
            # CHRISTLICHE GEMEINDE KASSEL-BRUECKENHOF (SE corner, dark-slate pitched church + white cross + noticeboard!)
            style.update({
                "wall_mat": M["white"], "roof_mat": M["roof_slate"], "roof_type": "gable",
                "force_eave_h": 7.6, "force_ridge_h": 4.6, "dormers": False, "balconies": False,
                "plaque_key": "plaque_gemeinde", "plaque_side": -1.0,
            })
            # Crisp 3D cross mounted on church facade facing the paved forecourt plaza!
            p_ch = fr.terrain_pt(3237.5, -2929.5, 6.4)
            add_uv_box(ab, p_ch, Vector((0.24, 0.24, 2.8)), 0.78, M["white"], 1.0)
            add_uv_box(ab, p_ch + Z_UP * 0.55, Vector((1.65, 0.24, 0.24)), 0.78, M["white"], 1.0)
        elif "Brückenhofstraße 47" in addr or "Brückenhofstraße 54" in addr:
            style.update({
                "wall_mat": M["cream"] if "47" in addr else M["ochre"],
                "roof_mat": M["roof_red"] if "47" in addr else M["roof_slate"],
                "roof_type": "gable", "balconies": True,
            })

        add_detailed_building(ab, fr, b, style, M)
        built_count += 1

    # 6. STREETLAMPS & LUSH NEIGHBORHOOD GARDEN TREES (matching match1_brueckenhofstr_satellite.png!)
    for (lx, lz, dx, dy) in [
        (3225.0, -2951.5, 0.0, -1.0), (3255.0, -2947.5, 0.0, -1.0),
        (3170.0, -2948.5, 0.0, -1.0), (3140.0, -2951.5, 0.0, -1.0),
        (3185.0, -2978.0, 0.9, 0.4),  (3210.0, -2910.0, -0.9, -0.4),
    ]:
        add_cobra_street_lamp(ab, fr.road_pt(lx, lz, 0.10), Vector((dx, dy, 0.0)), M["galv"], M["dark"], M["bulb"], height=7.4)

    garden_trees = [
        # Lush trees framing House #52, House #49, House #2 backyard, Christliche Gemeinde & Untere Bornwiesenstr.!
        (3230.0, -2956.0), (3238.0, -2976.0), (3226.0, -2982.0), (3248.0, -2966.0),
        (3165.0, -2916.0), (3160.0, -2928.0), (3172.0, -2904.0), (3150.0, -2966.0),
        (3180.0, -2968.0), (3240.0, -2906.0), (3256.0, -2938.0), (3266.0, -2962.0),
        (3134.0, -2916.0), (3144.0, -2974.0), (3192.0, -2884.0), (3224.0, -3012.0),
    ]
    # Neighborhood gardens kept clear of legacy baked trees (DriveSim spawns real instanced PBR trees).

    print(f"[BRUECKENHOF] Built {built_count} true-3D neighborhood homes + Exact Staggered Tram Crossing + Barrier + 8 StVO Signs")
    return export_sector_glb(ab, mats, "Kassel_Brueckenhof_Crossing", "kassel_brueckenhof_crossing")


# ==============================================================================
# MAIN ENTRY POINT
# ==============================================================================
if __name__ == "__main__":
    nz_tg = TerrainGrid(os.path.join(SCRIPT_DIR, "niederzwehren_terrain_grid.json"))
    br_tg = TerrainGrid(os.path.join(SCRIPT_DIR, "brueckenhof_terrain_grid.json"))
    nz_data = json.load(open(os.path.join(SCRIPT_DIR, "niederzwehren_scene_data.json"), "r", encoding="utf-8"))
    br_data = json.load(open(os.path.join(SCRIPT_DIR, "brueckenhof_scene_data.json"), "r", encoding="utf-8"))

    only_arg = None
    for a in sys.argv:
        if a.startswith("--only="):
            only_arg = a.split("=", 1)[1].split(",")

    builders = [
        ("kassel_niederzwehren_center",            lambda: build_niederzwehren_center(nz_data, nz_tg)),
        ("kassel_niederzwehren_north_frankfurter", lambda: build_niederzwehren_north(nz_data, nz_tg)),
        ("kassel_brueckenhof_crossing",            lambda: build_brueckenhof_crossing(br_data, br_tg)),
    ]

    print("\n=== BUILDING KASSEL-NIEDERZWEHREN & BRUECKENHOF (3 MODULAR HERO SECTORS) ===")
    tot_tris = 0
    for stem, fn in builders:
        if only_arg and stem not in only_arg:
            continue
        tris, kb = fn()
        tot_tris += tris
    print(f"=== BUILD COMPLETE: {tot_tris} total triangles exported to {OUT_GAME} ===\n")
