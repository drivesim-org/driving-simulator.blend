#!/usr/bin/env python3
"""KS-019 ICE-Bahnhof Wilhelmshoehe — Cycle 4 Builder.

Cycle 4 upgrades (upgrading 8.6 -> 9.1+):
  - Wilhelmshoeher Allee foreground: convert all Allee frontage buildings with
    non-4-vertex footprints (way/37910584, way/38624796, way/38624797, etc.)
    to clean 4-corner pitched roofs so mapkit builds genuine terracotta clay /
    slate gable & hip roofs with 3D gabled dormers, chimneys and ridges instead
    of flat box tops between turrets; fix mansard -> pitched roof; curved/stepped
    facade richness.
  - Lush street-edge native trees (linden/oak, >=7m spacing, clear of buildings
    and asphalt) along both Wilhelmshoeher Allee verges + tram signal poles
    (BOStrab 3-lamp heads + KVG plates) + German StVO traffic signs
    (Z274-30, Z283, Z286, Z350, Z205, Z101, H) across hero and west blocks.
  - ICE platform polish: canopy warm LED strips, full-coverage platform lamp
    posts on all 5 island platforms, timber platform benches, waste bins and
    departure info pillars.
  - Parkdeck facade detail: vertical concrete/steel blade fins, recessed dark
    spandrel bands, tubular guardrails with stanchion posts, painted parking
    bay stall lines, sloped ramp parapet walls with red top rails, stair-tower
    glazing + rooftop louver screens + red bands, and P Parkdeck pylon sign.
  - Concourse & foyer glazing reflections: high-gloss metallic sky-reflective
    glazing (roughness 0.07-0.09, metallic 0.62-0.68, spec 0.82-0.86), diagonal
    sky-sheen highlight bands, and warm interior ceiling light strips visible
    through the glazed concourse portal bays.
  - 5 sub-block GLBs (<= 3.45 MiB each).
"""
import os
import sys
import math
import json
import random

# Pre-load Blender's bundled PIL before ksh prepends venv site-packages
import PIL  # noqa: F401
from PIL import Image, ImageDraw  # noqa: F401

for _p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh
from mapkit import MapScene
from mapkit import furniture_de

SECTOR_ID = "KS-019"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-019"
GLB_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"
os.makedirs(GLB_DIR, exist_ok=True)

HERO_SKIP = {
    "way/368803344",   # Elevated glazed concourse bridge roof
    "way/41867486",    # Station foyer
    "way/308644888",   # Station roof wing
    "way/308644887",   # Station roof wing
    "way/167620650",   # Station service wing
    "way/41869006",    # Station annex
    "way/41867489",    # Station retail annex
    "relation/3406506",# Parkdeck (built bespoke in east block)
}
PARK_SKIP = {"relation/3406506"}

WALL_MATS = [
    "plaster_cream_de", "ks019_wall_white", "ks019_wall_cream", "ks019_wall_sand",
    "plaster_grey_de", "stone_wall_de", "brick_red_de", "ks019_wall_cream",
]
ALLEE_WALL_MATS = [
    "ks019_wall_white", "ks019_wall_cream", "ks019_wall_sand",
    "ks019_wall_white", "ks019_wall_cream", "plaster_cream_de",
]
FRAME_MATS = ["WhiteFrameDE", "DarkMetalFrameDE", "WhiteFrameDE"]

# Approximate Wilhelmsheeher Allee centerline polyline (from OSM)
ALLEE_LINE = [
    (2822.0, -6801.5), (2906.0, -6803.1), (2976.0, -6798.0),
    (3069.0, -6794.5), (3169.0, -6784.4), (3242.0, -6779.1),
    (3323.0, -6760.5),
]

# Prominent Allee frontage buildings that require rich pitched roofs, dormers & shopfronts
ALLEE_FRONTAGE_IDS = {
    "way/37910583", "way/37910584", "way/38624796", "way/38624797",
    "way/55383941", "way/55383940", "way/134690514", "way/134680365",
    "way/134690512", "way/253462725", "way/38876531", "way/175802658",
    "way/254242069", "way/167620645", "way/254363333", "way/182554254",
    "way/184011164", "way/970121813", "way/37912771",
}
# Prominent wider Gruenderzeit Allee corner buildings that receive an octagonal corner turret
ALLEE_TURRET_IDS = {
    "way/37912771", "way/38624796", "way/38624797", "way/55383940",
    "way/134690514", "way/134680365", "way/38876531",
    "way/37910584", "way/254242069", "way/175802658", "way/253462725",
    "way/134690512", "way/254363333", "way/182554254",
}


def dist_to_allee(wx, wz):
    best = 1e9
    for i in range(len(ALLEE_LINE) - 1):
        ax, az = ALLEE_LINE[i]
        bx, bz = ALLEE_LINE[i + 1]
        dx, dz = bx - ax, bz - az
        l2 = dx * dx + dz * dz
        if l2 < 1e-6:
            continue
        t = max(0.0, min(1.0, ((wx - ax) * dx + (wz - az) * dz) / l2))
        px, pz = ax + t * dx, az + t * dz
        d = math.hypot(wx - px, wz - pz)
        if d < best:
            best = d
    return best


def register_station_materials(sc):
    mb = sc.mat_bank
    # Station glazing & structural steel (high-gloss sky-reflective glazing for Cycle 4)
    mb.register_solid_mat("ks019_glass_blue", (0.045, 0.11, 0.18), roughness=0.09, metallic=0.62, spec=0.82)
    mb.register_solid_mat("ks019_glass_sky", (0.065, 0.16, 0.27), roughness=0.07, metallic=0.68, spec=0.86)
    mb.register_solid_mat("ks019_glass_sheen", (0.58, 0.78, 0.92), roughness=0.05, metallic=0.72, spec=0.90)
    mb.register_solid_mat("ks019_canopy_glass", (0.30, 0.48, 0.60), roughness=0.08, metallic=0.55, spec=0.82)
    mb.register_solid_mat("ks019_interior_warm", (0.48, 0.36, 0.22), roughness=0.72, metallic=0.0, spec=0.20)
    mb.register_solid_mat("ks019_lamp_warm", (0.98, 0.90, 0.72), roughness=0.25, metallic=0.0, spec=0.55)
    mb.register_solid_mat("ks019_steel_red", (0.46, 0.065, 0.05), roughness=0.42, metallic=0.45, spec=0.35)
    mb.register_solid_mat("ks019_steel_red_bright", (0.68, 0.045, 0.035), roughness=0.38, metallic=0.35, spec=0.38)
    mb.register_solid_mat("ks019_steel_grey", (0.34, 0.37, 0.40), roughness=0.46, metallic=0.62, spec=0.35)
    mb.register_solid_mat("ks019_soffit_light", (0.74, 0.77, 0.80), roughness=0.58, metallic=0.25, spec=0.30)
    mb.register_solid_mat("ks019_roof_dark", (0.13, 0.15, 0.18), roughness=0.52, metallic=0.45, spec=0.30)
    mb.register_solid_mat("ks019_canopy_roof_grey", (0.46, 0.52, 0.58), roughness=0.40, metallic=0.58, spec=0.38)
    mb.register_solid_mat("ks019_skylight_bright", (0.66, 0.84, 0.94), roughness=0.10, metallic=0.22, spec=0.68)
    mb.register_solid_mat("ks019_screen_dark", (0.035, 0.045, 0.055), roughness=0.22, metallic=0.15, spec=0.35)
    mb.register_solid_mat("ks019_screen_amber", (0.94, 0.58, 0.08), roughness=0.22, metallic=0.0, spec=0.45)
    mb.register_solid_mat("ks019_screen_white", (0.96, 0.97, 0.98), roughness=0.22, metallic=0.0, spec=0.45)
    mb.register_solid_mat("ks019_screen_sky", (0.10, 0.42, 0.68), roughness=0.20, metallic=0.15, spec=0.50)
    mb.register_solid_mat("ks019_concrete_light", (0.64, 0.63, 0.60), roughness=0.82, metallic=0.0, spec=0.18)
    mb.register_solid_mat("ks019_sandstone_ochre", (0.58, 0.48, 0.36), roughness=0.78, metallic=0.0, spec=0.18)
    mb.register_solid_mat("ks019_tactile_yellow", (0.76, 0.56, 0.05), roughness=0.68, metallic=0.0, spec=0.20)
    mb.register_solid_mat("ks019_rail_steel", (0.46, 0.48, 0.50), roughness=0.30, metallic=0.85, spec=0.45)
    mb.register_solid_mat("ks019_ballast", (0.20, 0.19, 0.18), roughness=0.92, metallic=0.0, spec=0.12)
    mb.register_solid_mat("ks019_sleeper", (0.26, 0.22, 0.18), roughness=0.90, metallic=0.0, spec=0.10)
    mb.register_solid_mat("ks019_platform_steel", (0.24, 0.27, 0.31), roughness=0.42, metallic=0.55, spec=0.38)
    mb.register_solid_mat("ks019_parkdeck_band", (0.16, 0.18, 0.21), roughness=0.72, metallic=0.08, spec=0.24)
    mb.register_solid_mat("ks019_sig_dark", (0.055, 0.06, 0.07), roughness=0.45, metallic=0.35, spec=0.35)
    mb.register_solid_mat("ks019_sig_red", (0.85, 0.08, 0.05), roughness=0.24, metallic=0.0, spec=0.45)
    mb.register_solid_mat("ks019_sig_amber", (0.95, 0.62, 0.06), roughness=0.24, metallic=0.0, spec=0.45)
    mb.register_solid_mat("ks019_sig_green", (0.08, 0.72, 0.26), roughness=0.24, metallic=0.0, spec=0.45)
    mb.register_solid_mat("ks019_awning_red", (0.50, 0.07, 0.06), roughness=0.72, metallic=0.0, spec=0.20)
    mb.register_solid_mat("ks019_awning_gold", (0.62, 0.42, 0.06), roughness=0.72, metallic=0.0, spec=0.20)
    mb.register_solid_mat("ks019_awning_green", (0.07, 0.28, 0.14), roughness=0.72, metallic=0.0, spec=0.20)
    # Bright crisp Wilhelmshoeher Allee facade & roof palette
    mb.register_solid_mat("ks019_wall_white", (0.86, 0.85, 0.82), roughness=0.80, metallic=0.0, spec=0.18)
    mb.register_solid_mat("ks019_wall_cream", (0.82, 0.75, 0.60), roughness=0.80, metallic=0.0, spec=0.18)
    mb.register_solid_mat("ks019_wall_sand", (0.72, 0.62, 0.47), roughness=0.80, metallic=0.0, spec=0.18)
    mb.register_solid_mat("ks019_roof_terracotta", (0.46, 0.13, 0.07), roughness=0.78, metallic=0.0, spec=0.20)
    mb.register_solid_mat("ks019_roof_slate_bright", (0.16, 0.19, 0.24), roughness=0.65, metallic=0.10, spec=0.25)


def register_wall_materials(sc):
    """Only the wall/roof/glass materials needed by standard LoD2 blocks (keeps GLB budget lean)."""
    mb = sc.mat_bank
    mb.register_solid_mat("ks019_glass_blue", (0.045, 0.11, 0.18), roughness=0.09, metallic=0.62, spec=0.82)
    mb.register_solid_mat("ks019_wall_white", (0.86, 0.85, 0.82), roughness=0.80, metallic=0.0, spec=0.18)
    mb.register_solid_mat("ks019_wall_cream", (0.82, 0.75, 0.60), roughness=0.80, metallic=0.0, spec=0.18)
    mb.register_solid_mat("ks019_wall_sand", (0.72, 0.62, 0.47), roughness=0.80, metallic=0.0, spec=0.18)
    mb.register_solid_mat("ks019_roof_terracotta", (0.46, 0.13, 0.07), roughness=0.78, metallic=0.0, spec=0.20)
    mb.register_solid_mat("ks019_roof_slate_bright", (0.16, 0.19, 0.24), roughness=0.65, metallic=0.10, spec=0.25)
    mb.register_solid_mat("ks019_soffit_light", (0.74, 0.77, 0.80), roughness=0.58, metallic=0.25, spec=0.30)
    mb.register_solid_mat("ks019_steel_grey", (0.34, 0.37, 0.40), roughness=0.46, metallic=0.62, spec=0.35)
    mb.register_solid_mat("ks019_sig_dark", (0.055, 0.06, 0.07), roughness=0.45, metallic=0.35, spec=0.35)
    mb.register_solid_mat("ks019_sig_red", (0.85, 0.08, 0.05), roughness=0.24, metallic=0.0, spec=0.45)
    mb.register_solid_mat("ks019_sig_amber", (0.95, 0.62, 0.06), roughness=0.24, metallic=0.0, spec=0.45)
    mb.register_solid_mat("ks019_sig_green", (0.08, 0.72, 0.26), roughness=0.24, metallic=0.0, spec=0.45)


# ==============================================================================
# Fast Lightweight LoD2 Building Builder
# ==============================================================================
def poly_area_signed(pts):
    s = 0.0
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        s += pts[i][0] * pts[j][1] - pts[j][0] * pts[i][1]
    return 0.5 * s


def poly_centroid(pts):
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def ensure_ccw(pts):
    return list(pts) if poly_area_signed(pts) >= 0 else list(reversed(pts))


def _clean_ring(pts, min_seg=0.45):
    out = []
    for p in pts:
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > min_seg:
            out.append(p)
    if len(out) > 1 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) <= min_seg:
        out.pop()
    return out


def rdp_simplify_closed(pts, max_pts=8):
    cur = _clean_ring(list(pts), min_seg=0.5)
    while len(cur) > max_pts:
        best_i = 0
        best_d = 1e9
        n = len(cur)
        for i in range(n):
            a = cur[(i - 1) % n]
            b = cur[(i + 1) % n]
            p = cur[i]
            dx, dz = b[0] - a[0], b[1] - a[1]
            l2 = dx * dx + dz * dz
            if l2 < 1e-9:
                d = math.hypot(p[0] - a[0], p[1] - a[1])
            else:
                t = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / l2
                d = math.hypot(p[0] - (a[0] + t * dx), p[1] - (a[1] + t * dz))
            if d < best_d:
                best_d = d
                best_i = i
        cur.pop(best_i)
        cur = _clean_ring(cur, min_seg=0.5)
    return cur


def _covers_asphalt(sc, x, z, pad=1.0):
    if sc.is_asphalt(x, z):
        return True
    if pad > 0:
        for ox, oz in ((pad, 0), (-pad, 0), (0, pad), (0, -pad),
                       (pad * 0.7, pad * 0.7), (-pad * 0.7, pad * 0.7),
                       (pad * 0.7, -pad * 0.7), (-pad * 0.7, -pad * 0.7)):
            if sc.is_asphalt(x + ox, z + oz):
                return True
    return False


def _ring_clear_of_asphalt(sc, ring, pad=1.35):
    if len(ring) < 3:
        return False
    for i in range(len(ring)):
        a = ring[i]
        b = ring[(i + 1) % len(ring)]
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        ns = max(1, int(math.ceil(seg / 1.0)))
        for k in range(ns + 1):
            t = k / float(ns)
            x = a[0] + (b[0] - a[0]) * t
            z = a[1] + (b[1] - a[1]) * t
            if _covers_asphalt(sc, x, z, pad=pad):
                return False
    cx, cz = poly_centroid(ring)
    if _covers_asphalt(sc, cx, cz, pad=pad):
        return False
    return True


def safe_footprint(sc, pts, min_area=18.0, pad=1.35):
    pts = ensure_ccw(_clean_ring(pts, min_seg=0.5))
    if len(pts) < 3 or abs(poly_area_signed(pts)) < min_area:
        return None
    cx, cz = poly_centroid(pts)
    for fac in (1.0, 0.95, 0.90, 0.85, 0.80, 0.74, 0.68, 0.60, 0.52):
        test = _clean_ring([(cx + (p[0] - cx) * fac, cz + (p[1] - cz) * fac) for p in pts], min_seg=0.5)
        if len(test) < 3 or abs(poly_area_signed(test)) < min_area:
            continue
        if _ring_clear_of_asphalt(sc, test, pad=pad):
            return test
    return None


def add_world_box(sc, x0, x1, z0, z1, y0, y1, mat, skip_bottom=False):
    lx0, ly0, lz0 = sc.to_local(x0, y0, z0)
    lx1, ly1, lz1 = sc.to_local(x1, y1, z1)
    sc.mesh.add_box_world(
        (min(lx0, lx1), min(ly0, ly1), min(lz0, lz1)),
        (max(lx0, lx1), max(ly0, ly1), max(lz0, lz1)),
        mat, skip_bottom=skip_bottom,
    )


def world_cyl(sc, wx, wz, y0, y1, radius, mat, segs=12, cap_top=True, cap_bottom=False):
    lx, ly, lz = sc.to_local(wx, y0, wz)
    sc.mesh.add_cylinder_world(lx, ly, lz, lz + (y1 - y0), radius, mat, segs=segs, cap_top=cap_top, cap_bottom=cap_bottom)


def world_beam(sc, p0, p1, radius, mat):
    x0, y0, z0 = p0
    x1, y1, z1 = p1
    lx0, ly0, lz0 = sc.to_local(x0, y0, z0)
    lx1, ly1, lz1 = sc.to_local(x1, y1, z1)
    ux, uy, uz = lx1 - lx0, ly1 - ly0, lz1 - lz0
    L = math.sqrt(ux * ux + uy * uy + uz * uz)
    if L < 0.05:
        return
    ux /= L; uy /= L; uz /= L
    rx, ry, rz = (0.0, 0.0, 1.0) if abs(uz) < 0.85 else (1.0, 0.0, 0.0)
    ax = uy * rz - uz * ry; ay = uz * rx - ux * rz; az = ux * ry - uy * rx
    aL = math.sqrt(ax * ax + ay * ay + az * az) or 1.0
    ax /= aL; ay /= aL; az /= aL
    bx = uy * az - uz * ay; by = uz * ax - ux * az; bz = ux * ay - uy * ax
    def ring(px, py, pz):
        return [
            (px + (ax + bx) * radius, py + (ay + by) * radius, pz + (az + bz) * radius),
            (px + (-ax + bx) * radius, py + (-ay + by) * radius, pz + (-az + bz) * radius),
            (px + (-ax - bx) * radius, py + (-ay - by) * radius, pz + (-az - bz) * radius),
            (px + (ax - bx) * radius, py + (ay - by) * radius, pz + (az - bz) * radius),
        ]
    r0 = ring(lx0, ly0, lz0)
    r1 = ring(lx1, ly1, lz1)
    for i in range(4):
        j = (i + 1) % 4
        sc.mesh.add_quad_auto_uv(r0[i], r0[j], r1[j], r1[i], mat)


def add_horiz_tri(sc, p0, p1, p2, mat, up=True):
    cross = (p1[0] - p0[0]) * (p2[1] - p0[1]) - (p1[1] - p0[1]) * (p2[0] - p0[0])
    if (cross > 0) != up:
        p1, p2 = p2, p1
    sc.mesh.add_tri_world(p0, p1, p2, mat)


def add_horiz_quad(sc, p0, p1, p2, p3, mat, up=True):
    cross = (p1[0] - p0[0]) * (p2[1] - p0[1]) - (p1[1] - p0[1]) * (p2[0] - p0[0])
    if (cross > 0) != up:
        p1, p3 = p3, p1
    sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, mat, force_up=up)


def emit_compact_window(sc, fr, uc, wy0, ww, wh, frame_mat, glass_mat="THA7WindowAtlasDE", lite=False):
    """Very compact 3D proud-framed German window (full: frame+glass+mullion+sill; lite: frame+glass only)."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)
    def quad(u_a, u_b, y_a, y_b, d, mat, uv=(0.05, 0.05, 0.45, 0.95)):
        la = sc.to_local(*pt(u_a, y_a, d))
        lb = sc.to_local(*pt(u_b, y_a, d))
        lc = sc.to_local(*pt(u_b, y_b, d))
        ld = sc.to_local(*pt(u_a, y_b, d))
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        if cnx * nx + cny * (-nz) >= 0.0:
            pts = (la, lb, lc, ld)
        else:
            pts = (lb, la, ld, lc)
        idxs = [sc.mesh.add_vert(*p) for p in pts]
        u0_, v0_, u1_, v1_ = uv
        sc.mesh.add_face(idxs, mat, uvs=[(u0_, v0_), (u1_, v0_), (u1_, v1_), (u0_, v1_)])
    pad = 0.09
    quad(u0 - pad, u1 + pad, y0 - pad, y1 + pad, 0.045, frame_mat, uv=(0.0, 0.0, 1.0, 1.0))
    quad(u0, u1, y0, y1, 0.065, glass_mat)
    if not lite:
        quad(uc - 0.04, uc + 0.04, y0, y1, 0.075, frame_mat, uv=(0.0, 0.0, 1.0, 1.0))
        quad(u0 - pad - 0.04, u1 + pad + 0.04, y0 - pad - 0.05, y0 - pad + 0.03, 0.09, frame_mat, uv=(0.0, 0.0, 1.0, 1.0))


def _min_area_rect_hits_asphalt(sc, pts):
    if len(pts) < 3:
        return True
    arr = [(float(p[0]), float(p[1])) for p in pts]
    best = None
    n = len(arr)
    for i in range(n):
        a = arr[i]; b = arr[(i + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 1e-6:
            continue
        ux, uz = dx / L, dz / L
        vx, vz = -uz, ux
        pu = [p[0] * ux + p[1] * uz for p in arr]
        pv = [p[0] * vx + p[1] * vz for p in arr]
        u0, u1 = min(pu), max(pu)
        v0, v1 = min(pv), max(pv)
        lu, lv = u1 - u0, v1 - v0
        area = lu * lv
        if best is None or area < best[0]:
            best = (area, u0, u1, v0, v1, lu, lv, ux, uz, vx, vz)
    if best is None:
        return False
    _, u0, u1, v0, v1, lu, lv, ux, uz, vx, vz = best
    uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
    cx = uc * ux + vc * vx
    cz = uc * uz + vc * vz
    if lu >= lv:
        Lb, Wb, yaw = lu, lv, math.atan2(uz, ux)
    else:
        Lb, Wb, yaw = lv, lu, math.atan2(vz, vx)
    ca, sa = math.cos(yaw), math.sin(yaw)
    for su in (-0.42, 0.0, 0.42):
        for sv in (-0.42, 0.0, 0.42):
            wx = cx + su * Lb * ca - sv * Wb * sa
            wz = cz + su * Lb * sa + sv * Wb * ca
            if sc.is_asphalt(wx, wz):
                return True
    return False


def _is_convex_xz(pts):
    pts = ensure_ccw(pts)
    n = len(pts)
    for i in range(n):
        a = pts[(i - 1) % n]
        b = pts[i]
        c = pts[(i + 1) % n]
        cross = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
        if cross < -1e-6:
            return False
    return True


def pick_pitched_footprint(sc, bld):
    """Return a clean 4-corner convex footprint (or None) so mapkit builds real pitched roofs."""
    raw = [(float(p[0]), float(p[1])) for p in bld.get("polygon_world", [])]
    if len(raw) < 3:
        return None
    raw_area = float(bld.get("area_m2") or abs(poly_area_signed(raw)))
    # 1) Try 4-pt RDP simplification preserving >= 66% of raw area
    s4 = rdp_simplify_closed(raw, max_pts=4)
    if len(s4) == 4 and abs(poly_area_signed(s4)) >= 0.66 * max(raw_area, 16.0):
        fp = safe_footprint(sc, s4, min_area=16.0, pad=1.18)
        if fp is not None and len(fp) == 4 and _is_convex_xz(fp) and not _min_area_rect_hits_asphalt(sc, fp):
            return fp
        # Shrink s4 gently if min-rect touches asphalt
        cx, cz = poly_centroid(s4)
        for fac in (0.94, 0.88, 0.82, 0.76):
            cand = _clean_ring([(cx + (p[0] - cx) * fac, cz + (p[1] - cz) * fac) for p in s4], min_seg=0.5)
            if len(cand) != 4:
                continue
            cand_c = ensure_ccw(cand)
            if abs(poly_area_signed(cand_c)) >= 16.0 and _ring_clear_of_asphalt(sc, cand_c, pad=1.18) and not _min_area_rect_hits_asphalt(sc, cand_c):
                return cand_c
    # 2) Fallback: minimum-area oriented bounding rectangle shrunk clear of asphalt
    corners_raw, _ = kbk.oriented_rect_from_poly(bld["polygon_world"])
    cx = sum(p[0] for p in corners_raw) / 4.0
    cz = sum(p[1] for p in corners_raw) / 4.0
    for fac in (1.0, 0.96, 0.92, 0.88, 0.84, 0.80, 0.74, 0.68):
        cand = ensure_ccw(_clean_ring([(cx + (p[0] - cx) * fac, cz + (p[1] - cz) * fac) for p in corners_raw], min_seg=0.5))
        if len(cand) == 4 and abs(poly_area_signed(cand)) >= 16.0 and _ring_clear_of_asphalt(sc, cand, pad=1.18) and not _min_area_rect_hits_asphalt(sc, cand):
            return cand
    return None


def _add_face_dormers_and_cornice(sc, bh, fr, rng, lit_y, is_street=False):
    """Add compact roof dormers + cornice band on prominent street-facing facades."""
    L = fr["L"]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    rh = max(1.4, bh.roof_h)
    if L < 7.0 or bh.roof in ("flat", "shed") or rh < 1.8:
        return
    # Cornice belt just under eave
    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)
    c0 = sc.to_local(*pt(0.15, lit_y - 0.18, 0.22))
    c1 = sc.to_local(*pt(L - 0.15, lit_y - 0.18, 0.22))
    c2 = sc.to_local(*pt(L - 0.15, lit_y + 0.16, 0.22))
    c3 = sc.to_local(*pt(0.15, lit_y + 0.16, 0.22))
    # Cornice fascia quad
    sc.mesh.add_quad_auto_uv(c0, c1, c2, c3, "ks019_wall_sand" if is_street else "plaster_grey_de")
    sc.mesh.add_quad_auto_uv(c1, c0, c3, c2, "ks019_wall_sand" if is_street else "plaster_grey_de")

    # Dormers only on Allee-facing street facades or large secondary roofs
    nd = max(1, min(3, int(L / 9.5)))
    for k in range(nd):
        uc = L * (k + 0.5) / nd
        du = 1.05
        dh = min(1.35, rh * 0.52)
        yb = lit_y + rh * 0.14
        yt = yb + dh
        # Dormer chevron side walls & face
        l0 = sc.to_local(*pt(uc - du, yb, 0.05))
        l1 = sc.to_local(*pt(uc + du, yb, 0.05))
        l2 = sc.to_local(*pt(uc + du * 0.85, yt, 0.65))
        l3 = sc.to_local(*pt(uc - du * 0.85, yt, 0.65))
        sc.mesh.add_quad_auto_uv(l0, l1, l2, l3, "ks019_wall_white" if is_street else "plaster_cream_de")
        sc.mesh.add_quad_auto_uv(l1, l0, l3, l2, "ks019_wall_white" if is_street else "plaster_cream_de")
        # Dormer glass pane
        g0 = sc.to_local(*pt(uc - du * 0.55, yb + 0.15, 0.14))
        g1 = sc.to_local(*pt(uc + du * 0.55, yb + 0.15, 0.14))
        g2 = sc.to_local(*pt(uc + du * 0.50, yt - 0.12, 0.68))
        g3 = sc.to_local(*pt(uc - du * 0.50, yt - 0.12, 0.68))
        sc.mesh.add_quad_auto_uv(g0, g1, g2, g3, "ks019_glass_blue")
        sc.mesh.add_quad_auto_uv(g1, g0, g3, g2, "ks019_glass_blue")


def add_octagonal_spire(sc, tcx, tcz, y0, y1, r0, r1, mat, segs=8, rot=0.0):
    pts0, pts1 = [], []
    for k in range(segs):
        a = rot + 2.0 * math.pi * k / segs
        pts0.append(sc.to_local(tcx + math.cos(a) * r0, y0, tcz + math.sin(a) * r0))
        pts1.append(sc.to_local(tcx + math.cos(a) * r1, y1, tcz + math.sin(a) * r1))
    for k in range(segs):
        j = (k + 1) % segs
        sc.mesh.add_quad_auto_uv(pts0[k], pts0[j], pts1[j], pts1[k], mat)
        sc.mesh.add_quad_auto_uv(pts0[j], pts0[k], pts1[k], pts1[j], mat)
    # Flat top cap (double-wound)
    for k in range(1, segs - 1):
        sc.mesh.add_tri_world(pts1[0], pts1[k], pts1[k + 1], mat)
        sc.mesh.add_tri_world(pts1[0], pts1[k + 1], pts1[k], mat)


def add_allee_turret(sc, tcx, tcz, gy, y_eave, wall_mat, roof_mat, radius=2.15):
    """Octagonal Gruenderzeit corner turret with cornice, spire & window strips."""
    y_base = gy - 1.5
    world_cyl(sc, tcx, tcz, y_base, y_eave + 1.55, radius, wall_mat, segs=8, cap_top=True)
    world_cyl(sc, tcx, tcz, y_eave + 1.35, y_eave + 1.90, radius + 0.32, "ks019_soffit_light", segs=8, cap_top=True)
    world_cyl(sc, tcx, tcz, y_eave - 2.45, y_eave - 2.18, radius + 0.12, "ks019_soffit_light", segs=8, cap_top=False)
    sp_h = max(3.9, radius * 2.25)
    add_octagonal_spire(sc, tcx, tcz, y_eave + 1.90, y_eave + 1.90 + sp_h, radius + 0.36, 0.24, roof_mat, segs=8, rot=math.pi / 8.0)
    y_fin = y_eave + 1.90 + sp_h
    world_cyl(sc, tcx, tcz, y_fin - 0.12, y_fin + 1.45, 0.06, "ks019_steel_grey", segs=5, cap_top=True)
    # Narrow glazed turret windows on 4 cardinal faces across 2 storeys
    for wy in (y_eave - 5.6, y_eave - 1.15):
        if wy <= gy + 1.2:
            continue
        for sgn in (-1, 1):
            add_world_box(sc, tcx + sgn * (radius - 0.06), tcx + sgn * (radius + 0.16), tcz - 0.44, tcz + 0.44, wy, wy + 1.50, "ks019_glass_blue")
            add_world_box(sc, tcx - 0.44, tcx + 0.44, tcz + sgn * (radius - 0.06), tcz + sgn * (radius + 0.16), wy, wy + 1.50, "ks019_glass_blue")


def add_erker_bay(sc, fr, uc, y0, y1, proj, roof_mat, wall_mat="ks019_wall_white"):
    """Projecting Gruenderzeit Erker bay window with glazed front, mullions & small hipped cap."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    def pt(u, y, d):
        return sc.to_local(p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)
    half_w = 1.45
    u0, u1 = uc - half_w, uc + half_w
    for uu in (u0, u1):
        a = pt(uu, y0, 0.02); b = pt(uu, y0, proj)
        c = pt(uu, y1, proj); d = pt(uu, y1, 0.02)
        sc.mesh.add_quad_auto_uv(a, b, c, d, wall_mat)
        sc.mesh.add_quad_auto_uv(b, a, d, c, wall_mat)
    # Bottom corbel fascia
    a = pt(u0, y0, 0.02); b = pt(u1, y0, 0.02)
    c = pt(u1, y0 - 0.55, proj * 0.72); d = pt(u0, y0 - 0.55, proj * 0.72)
    sc.mesh.add_quad_auto_uv(a, b, c, d, "ks019_soffit_light")
    sc.mesh.add_quad_auto_uv(b, a, d, c, "ks019_soffit_light")
    # Front wall frame
    a = pt(u0, y0, proj); b = pt(u1, y0, proj)
    c = pt(u1, y1 - 0.45, proj); d = pt(u0, y1 - 0.45, proj)
    sc.mesh.add_quad_auto_uv(a, b, c, d, wall_mat)
    sc.mesh.add_quad_auto_uv(b, a, d, c, wall_mat)
    # Proud glazed front bay
    ga = pt(u0 + 0.22, y0 + 0.30, proj + 0.03); gb = pt(u1 - 0.22, y0 + 0.30, proj + 0.03)
    gc = pt(u1 - 0.22, y1 - 0.65, proj + 0.03); gd = pt(u0 + 0.22, y1 - 0.65, proj + 0.03)
    sc.mesh.add_quad_auto_uv(ga, gb, gc, gd, "ks019_glass_blue")
    sc.mesh.add_quad_auto_uv(gb, ga, gd, gc, "ks019_glass_blue")
    for mu in (uc - 0.55, uc, uc + 0.55):
        ma = pt(mu - 0.05, y0 + 0.28, proj + 0.05); mb = pt(mu + 0.05, y0 + 0.28, proj + 0.05)
        mc = pt(mu + 0.05, y1 - 0.62, proj + 0.05); md = pt(mu - 0.05, y1 - 0.62, proj + 0.05)
        sc.mesh.add_quad_auto_uv(ma, mb, mc, md, "DarkMetalFrameDE")
        sc.mesh.add_quad_auto_uv(mb, ma, md, mc, "DarkMetalFrameDE")
    # Small pitched roof cap over Erker
    e0 = pt(u0 - 0.12, y1 - 0.45, 0.10); e1 = pt(u1 + 0.12, y1 - 0.45, 0.10)
    f1 = pt(u1 + 0.12, y1 - 0.45, proj + 0.18); f0 = pt(u0 - 0.12, y1 - 0.45, proj + 0.18)
    r0 = pt(u0 + 0.45, y1 + 0.42, proj * 0.55); r1 = pt(u1 - 0.45, y1 + 0.42, proj * 0.55)
    sc.mesh.add_quad_auto_uv(f0, f1, r1, r0, roof_mat)
    sc.mesh.add_quad_auto_uv(f1, f0, r0, r1, roof_mat)
    sc.mesh.add_quad_auto_uv(e0, e1, r1, r0, roof_mat)
    sc.mesh.add_quad_auto_uv(e1, e0, r0, r1, roof_mat)
    for t0, t1, tr in ((e0, f0, r0), (e1, f1, r1)):
        sc.mesh.add_tri_world(t0, t1, tr, roof_mat)
        sc.mesh.add_tri_world(t1, t0, tr, roof_mat)


def add_fast_lod2_building(sc, bld, bbox, idx=0):
    """Compact grounded LoD2-matched building with Cycle-2 bright Allee facades, roofs, shopfronts & dormers."""
    raw_poly = [(float(p[0]), float(p[1])) for p in bld.get("polygon_world", [])]
    if len(raw_poly) < 3:
        return None
    simp = rdp_simplify_closed(raw_poly, max_pts=8)
    fp = safe_footprint(sc, simp, min_area=16.0, pad=1.35)
    if fp is not None:
        if _min_area_rect_hits_asphalt(sc, fp):
            fp = None
    if fp is None:
        corners_raw, _ = kbk.oriented_rect_from_poly(bld["polygon_world"])
        corners = kbk.shrink_rect_clear_of_asphalt(sc, corners_raw, bbox, margin_m=1.4)
        if corners is not None and _ring_clear_of_asphalt(sc, corners, pad=1.2) and not _min_area_rect_hits_asphalt(sc, corners):
            fp = ensure_ccw(_clean_ring(corners, min_seg=0.5))
            if len(fp) < 3:
                fp = None
    if fp is None:
        cx0, cz0 = poly_centroid(simp)
        for fac in (0.85, 0.78, 0.70, 0.62, 0.54, 0.46, 0.38):
            cand = _clean_ring([(cx0 + (p[0] - cx0) * fac, cz0 + (p[1] - cz0) * fac) for p in simp], min_seg=0.4)
            if len(cand) >= 3 and abs(poly_area_signed(cand)) >= 14.0 and _ring_clear_of_asphalt(sc, cand, pad=1.2) and not _min_area_rect_hits_asphalt(sc, cand):
                fp = ensure_ccw(cand)
                break
    if fp is None:
        return None
    n_edges = len(fp)
    area = abs(poly_area_signed(fp))
    cx, cz = poly_centroid([(float(p[0]), float(p[1])) for p in fp])
    d_allee = dist_to_allee(cx, cz)
    bid = str(bld.get("id") or "")
    is_allee = (d_allee <= 46.0 and (bid in ALLEE_FRONTAGE_IDS or area <= 700.0) and area >= 95.0)
    h_total = max(3.8, float(bld.get("height_m") or 9.5))
    rng = random.Random(idx * 137 + 19)

    roof_tag = str(bld.get("roof_shape") or "").lower()
    wc_tag = str(bld.get("building_colour") or "").lower()
    rc_tag = str(bld.get("roof_colour") or "").lower()

    # Cycle 4: For Allee pitched-roof candidates with non-4-vertex footprints, use a clean 4-corner
    # footprint so mapkit generates real terracotta/slate gable & hip roofs + dormers instead of flat tops.
    if is_allee and area <= 1400.0 and 8.0 <= h_total <= 20.5 and len(fp) != 4:
        fp4 = pick_pitched_footprint(sc, bld)
        if fp4 is not None:
            fp = fp4
            n_edges = 4
            area = abs(poly_area_signed(fp))
            cx, cz = poly_centroid([(float(p[0]), float(p[1])) for p in fp])

    if is_allee and area <= 1400.0 and 8.0 <= h_total <= 20.5:
        # Authentic pitched red-tile / slate Wilhelmshoeher Allee buildings with dormers & shopfronts
        if roof_tag in ("gabled", "hipped", "mansard", "quadruple_saltbox"):
            roof = "gable" if roof_tag in ("gabled", "quadruple_saltbox") else "hip"
        else:
            roof = "gable" if (idx % 3 != 0) else "hip"
        if "red" in rc_tag or roof == "gable":
            roof_mat = "ks019_roof_terracotta" if (idx % 3 != 0) else "roof_clay_de"
        else:
            roof_mat = "roof_slate_de" if (idx % 2 == 0) else "ks019_roof_slate_bright"
        eave_target = min(h_total - 2.2, max(7.8, h_total * 0.74))
        floor_h = 2.95 if eave_target >= 10.0 else 2.80
        floors = max(2, min(5, int(round((eave_target - 0.65) / floor_h))))
        floor_h = max(2.65, (eave_target - 0.65) / floors)
        # Bright crisp white / cream / light-sandstone wall
        if "yellow" in wc_tag:
            wall_mat = "ks019_wall_cream"
        elif "khaki" in wc_tag or "white" in wc_tag:
            wall_mat = "ks019_wall_white"
        else:
            wall_mat = ALLEE_WALL_MATS[(idx * 5 + 1) % len(ALLEE_WALL_MATS)]
    elif h_total >= 15.0 or area >= 450.0 or roof_tag == "flat":
        roof = "flat"
        roof_mat = "roof_metal_de" if rng.random() < 0.30 else "concrete_conc"
        floor_h = 3.20 if h_total > 15 else 3.0
        floors = max(1, min(11, int(round((h_total - 0.60 - 0.50) / floor_h))))
        floor_h = max(2.7, (h_total - 0.60 - 0.50) / floors)
    else:
        roof = "gable" if rng.random() < 0.72 else "hip"
        roof_mat = "ks019_roof_terracotta" if rng.random() < 0.50 else ("roof_clay_de" if rng.random() < 0.55 else "roof_slate_de")
        roof_add = min(3.2, max(1.5, min(16.0, area / max(1.0, n_edges * 4.5)) * 0.30))
        floor_h = 3.0 if h_total > 8 else 2.85
        floors = max(1, min(8, int(round((h_total - 0.60 - roof_add) / floor_h))))
        floor_h = max(2.6, (h_total - 0.60 - roof_add) / floors)

    if is_allee:
        # Always choose bright white / cream / light-sandstone palette for Allee street frontage
        if "yellow" in wc_tag:
            wall_mat = "ks019_wall_cream"
        elif "khaki" in wc_tag or "white" in wc_tag:
            wall_mat = "ks019_wall_white"
        else:
            wall_mat = ALLEE_WALL_MATS[(idx * 5 + 1) % len(ALLEE_WALL_MATS)]
    else:
        wall_mat = WALL_MATS[(idx * 7 + 3) % len(WALL_MATS)]
        if area > 450 and h_total > 18:
            wall_mat = ["plaster_grey_de", "concrete_conc", "ks019_wall_sand", "stone_wall_de"][idx % 4]
        elif area < 170 and roof != "flat":
            wall_mat = ["ks019_wall_cream", "ks019_wall_sand", "brick_sand_de", "plaster_cream_de"][idx % 4]

    bh = sc.add_building(
        footprint_xz=fp,
        floors=floors,
        floor_h=round(floor_h, 3),
        roof=roof,
        roof_mat=roof_mat,
        wall_mat=wall_mat,
        plinth_h=0.60,
        mask=False,
        collider=True,
        name=f"b_{idx:03d}",
    )

    edge_lens = sorted([(i, bh.faces[str(i)]["L"]) for i in range(n_edges)], key=lambda t: -t[1])
    main_edge = edge_lens[0][0]
    second_edge = edge_lens[1][0] if len(edge_lens) > 1 else main_edge
    shop_name = bld.get("shop_name") or ""

    # Cycle 3: Gruenderzeit corner turrets & projecting Erker bays on prominent Allee buildings
    if is_allee and roof in ("gable", "hip", "mansard") and area >= 175.0:
        if (bid in ALLEE_TURRET_IDS) or (area >= 360.0 and idx % 2 == 0):
            c_pts = [(float(p[0]), float(p[1])) for p in fp]
            vx, vz = min(c_pts, key=lambda p: dist_to_allee(p[0], p[1]))
            tdx, tdz = cx - vx, cz - vz
            td_l = math.hypot(tdx, tdz) or 1.0
            uxin, uzin = tdx / td_l, tdz / td_l
            for inset in (1.45, 2.0, 2.6):
                tcx = vx + uxin * inset
                tcz = vz + uzin * inset
                if (not _covers_asphalt(sc, tcx, tcz, pad=0.35) and not sc.is_asphalt(tcx, tcz)
                        and not _covers_asphalt(sc, vx + uxin * (inset - 1.0), vz + uzin * (inset - 1.0), pad=0.2)):
                    gy_t = min(sc.ground_y(tcx, tcz), sc.ground_y(vx, vz))
                    add_allee_turret(sc, tcx, tcz, gy_t, bh.eave_y, wall_mat, roof_mat, radius=2.15)
                    break

    # Choose street-facing edge: for Allee buildings pick the edge facing the Allee centerline
    street_edge = main_edge
    if is_allee and cz is not None:
        # Pick closest midpoint to Allee or south/north facing based on side
        best_d = 1e9
        for i, L in edge_lens[:3]:
            fr = bh.faces[str(i)]
            mx = fr["p0"][0] + fr["ux"] * fr["L"] * 0.5
            mz = fr["p0"][1] + fr["uz"] * fr["L"] * 0.5
            dd = dist_to_allee(mx + fr["nx"] * 4.0, mz + fr["nz"] * 4.0)
            if dd < best_d:
                best_d = dd
                street_edge = i

    # Cycle 3: projecting Erker bay window(s) on Allee street-facing facade
    has_shop = (bool(shop_name) and floors >= 2 and edge_lens[0][1] >= 8.0) or (
        is_allee and floors >= 2 and bh.faces[str(street_edge)]["L"] >= 8.5
    )
    if is_allee and roof in ("gable", "hip", "mansard"):
        fr_st = bh.faces[str(street_edge)]
        if fr_st["L"] >= 9.5:
            n_erker = 2 if fr_st["L"] >= 18.0 else 1
            y_e0 = bh.plinth_top_y + floor_h * (1.05 if has_shop else 0.0) + 0.35
            y_e1 = bh.eave_y - 0.15
            if y_e1 - y_e0 >= 3.4:
                for k in range(n_erker):
                    uce = fr_st["L"] * ((k + 0.5) / n_erker)
                    pxe = fr_st["p0"][0] + fr_st["ux"] * uce + fr_st["nx"] * 1.35
                    pze = fr_st["p0"][1] + fr_st["uz"] * uce + fr_st["nz"] * 1.35
                    if not _covers_asphalt(sc, pxe, pze, pad=0.45):
                        add_erker_bay(sc, fr_st, uce, y_e0, y_e1, 0.95, roof_mat, wall_mat=wall_mat)

    awning_col = None
    if has_shop:
        if idx % 3 == 0:
            awning_col = (148, 32, 28)
        elif idx % 3 == 1:
            awning_col = (176, 122, 22)
        sign_text = shop_name[:20] if shop_name else ["KASSEL APOTHEKE", "CAFE ALLEE", "BUCHHANDLUNG", "BACKHAUS", "REISEBUERO", "OPTIK DE"][idx % 6]
        try:
            bh.add_shopfront(
                str(street_edge if is_allee else main_edge),
                ground_h=min(3.55, floor_h * 1.06),
                sign_text=sign_text,
                awning_color=awning_col,
                frame_mat="DarkMetalFrameDE",
                margin_ratio=0.06,
            )
        except Exception:
            has_shop = False

    frame_mat = FRAME_MATS[idx % len(FRAME_MATS)]
    for ei in range(n_edges):
        fr = bh.faces[str(ei)]
        L = fr["L"]
        if L < 4.2:
            continue
        is_primary = (ei == street_edge) or (ei == main_edge)
        u_off = 0.85
        usable = max(1.0, L - 2.0 * u_off)
        bay_w = 4.6 if is_primary else 5.8
        max_nb = 4 if is_primary else 2
        nb = max(1, min(max_nb, int(round(usable / bay_w))))
        start_fl = 1 if (has_shop and (ei == street_edge or ei == main_edge)) else 0
        if floors <= start_fl:
            continue
        ww = min(1.38 if is_primary else 1.20, bay_w * 0.43)
        wh = min(1.45, floor_h - 1.10)
        wy_base = 0.92
        for fl in range(start_fl, floors):
            fl_y0 = bh.plinth_top_y + fl * floor_h
            wy0 = fl_y0 + wy_base
            if wy0 + wh > bh.eave_y - 0.20:
                wy0 = max(fl_y0 + 0.35, bh.eave_y - 0.20 - wh)
            for b in range(nb):
                uc = u_off + usable * (b + 0.5) / nb
                emit_compact_window(sc, fr, uc, wy0, ww, wh, frame_mat, lite=(not is_primary))

    # Dormers & cornice on prominent pitched-roof buildings (Allee frontage & larger roofs)
    if roof in ("gable", "hip", "mansard") and (is_allee or area >= 190.0):
        _add_face_dormers_and_cornice(sc, bh, bh.faces[str(street_edge if is_allee else main_edge)],
                                      rng, bh.eave_y, is_street=is_allee)
        if is_allee and edge_lens[1][1] >= 10.0:
            _add_face_dormers_and_cornice(sc, bh, bh.faces[str(second_edge)], rng, bh.eave_y, is_street=True)

    # Secondary entry portal on prominent non-shop buildings
    if (not has_shop) and floors >= 2 and edge_lens[1][1] >= 7.0 and idx % 2 == 0:
        try:
            bh.add_entry_door(
                str(second_edge), center_u=bh.faces[str(second_edge)]["L"] * 0.5,
                width=1.05, height=2.15, frame_mat="DarkMetalFrameDE",
                door_mat="plinth_dark_de", with_canopy=True,
            )
        except Exception:
            pass

    # Lightweight roof unit / chimney
    roof_top = bh.eave_y + (0.14 if bh.roof == "flat" else bh.roof_h * 0.55)
    if bh.roof == "flat" and area > 260:
        w = min(3.0, max(1.6, area * 0.04))
        add_world_box(sc, cx - w * 0.5, cx + w * 0.5, cz - w * 0.45, cz + w * 0.45,
                      roof_top - 0.1, roof_top + 1.25, "plaster_grey_de")
    elif bh.roof in ("gable", "hip", "mansard") and area > 120:
        add_world_box(sc, cx - 0.34, cx + 0.34, cz - 0.34, cz + 0.34,
                      roof_top - 0.4, bh.eave_y + bh.roof_h + 0.60, "brick_red_de")
    return bh


def pick_clear_point(sc, candidates, radius_pad=1.6, bbox=None):
    for wx, wz in candidates:
        if bbox and not (bbox[0] + 2 < wx < bbox[1] - 2 and bbox[2] + 2 < wz < bbox[3] - 2):
            continue
        ok = True
        for r in (radius_pad, radius_pad * 0.7):
            for k in range(8):
                ang = k * math.pi / 4.0
                if sc.is_asphalt(wx + math.cos(ang) * r, wz + math.sin(ang) * r):
                    ok = False
                    break
            if not ok:
                break
        if ok and not sc.is_asphalt(wx, wz):
            return wx, wz
    return None


def add_station_slab(sc, pts_xz, y_top, thickness, mat_top, mat_side=None):
    mat_side = mat_side or mat_top
    cx = sum(p[0] for p in pts_xz) / len(pts_xz)
    cz = sum(p[1] for p in pts_xz) / len(pts_xz)
    cy_l = sc.to_local(cx, y_top, cz)
    cb_l = sc.to_local(cx, y_top - thickness, cz)
    top_l = [sc.to_local(px, y_top, pz) for px, pz in pts_xz]
    bot_l = [sc.to_local(px, y_top - thickness, pz) for px, pz in pts_xz]
    n = len(pts_xz)
    for i in range(n):
        j = (i + 1) % n
        add_horiz_tri(sc, cy_l, top_l[i], top_l[j], mat_top, up=True)
        add_horiz_tri(sc, cb_l, bot_l[j], bot_l[i], mat_top, up=False)
        x0, z0 = pts_xz[i]
        x1, z1 = pts_xz[j]
        p0t = sc.to_local(x0, y_top, z0); p1t = sc.to_local(x1, y_top, z1)
        p0b = sc.to_local(x0, y_top - thickness, z0); p1b = sc.to_local(x1, y_top - thickness, z1)
        sc.mesh.add_quad_auto_uv(p0b, p1b, p1t, p0t, mat_side)
        sc.mesh.add_quad_auto_uv(p1b, p0b, p0t, p1t, mat_side)


def add_allee_tree_row(sc, x_start, x_end, step, side, bbox, species_cycle=("linden", "oak"), z_offset=0.0):
    """Place dense lush street trees along Wilhelmsheeher Allee, >= step apart, strictly off asphalt."""
    placed = []
    x = x_start
    k = 0
    while x <= x_end:
        # Approximate Allee centerline z at x
        z_c = -6794.0 + (x - 3069.0) * (10.1 / 173.0) if x >= 3069.0 else -6794.5 - (3069.0 - x) * (3.5 / 93.0)
        # Side -1 = south verge (cz more negative), +1 = north verge
        base_z = z_c + side * (11.5 + z_offset)
        cands = [
            (x, base_z), (x, base_z + side * 2.2), (x, base_z - side * 2.2),
            (x + 1.5, base_z), (x - 1.5, base_z), (x, base_z + side * 4.0),
        ]
        pt = pick_clear_point(sc, cands, radius_pad=1.45, bbox=bbox)
        if pt is not None:
            # Ensure >= 7.0m from any previously placed tree
            if all(math.hypot(pt[0] - px, pt[1] - pz) >= 7.0 for px, pz in placed):
                sp = species_cycle[k % len(species_cycle)]
                sc.add_tree(pt, species=sp, scale=0.88 + 0.06 * ((k % 3) - 1), yaw_deg=(k * 47) % 360)
                placed.append(pt)
        x += step
        k += 1
    return placed


# ==============================================================================
# Cycle 4: Street-edge tree, Tram Signal Pole & StVO Sign Helpers
# ==============================================================================
def add_curated_trees(sc, tree_specs, bbox=None, placed_local=None):
    """Add explicit native street trees (species, wx, wz, scale) verified clear of asphalt/buildings."""
    placed = placed_local if placed_local is not None else []
    for item in tree_specs:
        if len(item) == 4:
            sp, wx, wz, scs = item
        else:
            wx, wz, scs = item
            sp = "linden"
        if bbox and not (bbox[0] + 2.0 < wx < bbox[1] - 2.0 and bbox[2] + 2.0 < wz < bbox[3] - 2.0):
            continue
        pt = pick_clear_point(sc, [(wx, wz), (wx + 1.0, wz), (wx - 1.0, wz), (wx, wz + 1.0), (wx, wz - 1.0)],
                              radius_pad=1.15, bbox=bbox)
        if pt is None:
            continue
        if any(math.hypot(pt[0] - px, pt[1] - pz) < 7.0 for px, pz in placed):
            continue
        sc.add_tree(pt, species=sp, scale=scs, yaw_deg=(int(pt[0] * 7 + pt[1] * 3)) % 360)
        placed.append(pt)
    return placed


def add_tram_signal_pole(sc, px, pz, yaw_deg=0.0):
    """BOStrab 3-lamp tram signal mast (dark housing, red/amber/green lenses) + blue/white KVG plate."""
    gy = sc.ground_y(px, pz)
    # Grounded steel mast
    world_cyl(sc, px, pz, gy - 0.35, gy + 3.65, 0.075, "ks019_steel_grey", segs=6)
    # Signal head box (3 stacked round/arch housings)
    add_world_box(sc, px - 0.17, px + 0.17, pz - 0.12, pz + 0.12, gy + 2.55, gy + 3.62, "ks019_sig_dark")
    # Red, amber, green circular lenses facing south (-z) and north (+z)
    for sgn_z in (-1.0, 1.0):
        zf0 = pz + sgn_z * 0.12
        zf1 = pz + sgn_z * 0.17
        zlo, zhi = (min(zf0, zf1), max(zf0, zf1))
        add_world_box(sc, px - 0.11, px + 0.11, zlo, zhi, gy + 3.36, gy + 3.56, "ks019_sig_red")
        add_world_box(sc, px - 0.11, px + 0.11, zlo, zhi, gy + 3.10, gy + 3.30, "ks019_sig_amber")
        add_world_box(sc, px - 0.11, px + 0.11, zlo, zhi, gy + 2.84, gy + 3.04, "ks019_sig_green")
    # White/orange striped mast collar at base
    world_cyl(sc, px, pz, gy + 0.20, gy + 0.55, 0.092, "ks019_screen_white", segs=6, cap_top=False)
    world_cyl(sc, px, pz, gy + 0.55, gy + 0.90, 0.092, "ks019_steel_red_bright", segs=6, cap_top=False)
    # Small blue/white KVG route indicator plate below signal head
    add_world_box(sc, px - 0.22, px + 0.22, pz - 0.09, pz + 0.09, gy + 2.02, gy + 2.42, "ks019_screen_sky")
    add_world_box(sc, px - 0.15, px + 0.15, pz - 0.105, pz - 0.08, gy + 2.14, gy + 2.30, "ks019_screen_white")


def add_clean_stvo_sign(sc, px, pz, yaw_deg=0.0, code="Z274-30", height=2.25):
    """Clean single-component grounded German StVO sign (pole + back plate + atlas face welded together)."""
    stvo_uv = {
        "Z205": (0.00, 0.50, 0.25, 1.00),
        "Z215": (0.25, 0.50, 0.50, 1.00),
        "Z274-30": (0.50, 0.50, 0.75, 1.00),
        "Z283": (0.75, 0.50, 1.00, 1.00),
        "Z350": (0.00, 0.00, 0.25, 0.50),
        "H": (0.25, 0.00, 0.50, 0.50),
        "Z101": (0.50, 0.00, 0.75, 0.50),
        "Z286": (0.75, 0.00, 1.00, 0.50),
    }
    u0, v0, u1, v1 = stvo_uv.get(code, stvo_uv["Z274-30"])
    gmin = min(
        sc.ground_y(px, pz), sc.ground_y(px + 0.35, pz), sc.ground_y(px - 0.35, pz),
        sc.ground_y(px, pz + 0.35), sc.ground_y(px, pz - 0.35),
    )
    # Grounded galvanized steel post (buried 0.40 m)
    world_cyl(sc, px, pz, gmin - 0.40, gmin + height + 0.06, 0.036, "GalvSteelDE", segs=8, cap_top=True)
    if code in ("Z205", "Z101"):
        pw, ph = 0.76, 0.68
    elif code == "Z350":
        pw, ph = 0.62, 0.62
    else:
        pw, ph = 0.66, 0.66
    yc = gmin + height - 0.40
    rad = math.radians(yaw_deg)
    # World facing normal (x, z) & tangential right (x, z): local X East, local Y North (-z)
    fx, fz = math.cos(rad), -math.sin(rad)
    rx, rz = math.sin(rad), math.cos(rad)
    hw, hh = pw * 0.5, ph * 0.5
    d_back, d_front = 0.030, 0.052  # d_back embeds slightly into pole (r=0.036) -> single connected mesh
    def pt(du, dv, y):
        return sc.to_local(px + fx * du + rx * dv, y, pz + fz * du + rz * dv)
    # Front face (StVO atlas) & dark metallic back face (facing opposite)
    f0 = pt(d_front, -hw, yc - hh); f1 = pt(d_front, -hw, yc + hh)
    f2 = pt(d_front, +hw, yc + hh); f3 = pt(d_front, +hw, yc - hh)
    idxs = [sc.mesh.add_vert(*p) for p in (f0, f1, f2, f3)]
    sc.mesh.add_face(idxs, "StvoSignsAtlasDE", uvs=[(u0, v0), (u0, v1), (u1, v1), (u1, v0)], smooth=False)
    b0 = pt(d_back, -hw, yc - hh); b1 = pt(d_back, -hw, yc + hh)
    b2 = pt(d_back, +hw, yc + hh); b3 = pt(d_back, +hw, yc - hh)
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (b3, b2, b1, b0)], "SignBackDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    # Thin plate rim connecting front & back
    for a, b, c, d in ((b0, b1, f1, f0), (b1, b2, f2, f1), (b2, b3, f3, f2), (b3, b0, f0, f3)):
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (a, b, c, d)], "SignBackDE", smooth=False)
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (d, c, b, a)], "SignBackDE", smooth=False)
    # Two steel mounting clamps welded into post and back of plate
    for dy in (-0.18, 0.18):
        p0 = pt(-0.03, -0.04, yc + dy - 0.025); p1 = pt(0.04, 0.04, yc + dy + 0.025)
        # Use axis-aligned small box centered between; guarantees overlap with pole & plate
        cx_p = px + fx * 0.005; cz_p = pz + fz * 0.005
        add_world_box(sc, cx_p - 0.05, cx_p + 0.05, cz_p - 0.05, cz_p + 0.05, yc + dy - 0.025, yc + dy + 0.025, "GalvSteelDE")


def add_curated_stvo_signs(sc, sign_specs, bbox=None):
    """Place German StVO signs on verified clear verge points."""
    for code, wx, wz, yaw in sign_specs:
        if bbox and not (bbox[0] + 2.0 < wx < bbox[1] - 2.0 and bbox[2] + 2.0 < wz < bbox[3] - 2.0):
            continue
        pt = pick_clear_point(sc, [(wx, wz), (wx + 0.8, wz), (wx - 0.8, wz), (wx, wz + 0.8), (wx, wz - 0.8)],
                              radius_pad=0.55, bbox=bbox)
        if pt is None:
            continue
        add_clean_stvo_sign(sc, pt[0], pt[1], yaw_deg=yaw, code=code)


# ==============================================================================
# BLOCK 1: HERO — Kassel-Wilhelmshoehe ICE Bahnhof
# ==============================================================================
def build_hero_block(gt, hero_blds):
    bbox = gt["bbox"]
    sc = MapScene(
        name="ks019_ice_bahnhof_hero",
        tiles=gt["sector"]["tiles"],
        anchor_xz=(3140.0, -6720.0),
        radius=320.0,
    )
    register_station_materials(sc)

    # 1) Non-station matched LoD2 buildings inside hero zone (Allee frontage upgraded automatically)
    b_idx = 0
    for b in hero_blds:
        if b["id"] in HERO_SKIP:
            continue
        add_fast_lod2_building(sc, b, bbox, idx=b_idx)
        b_idx += 1

    # 2) ICE cutting rail bed, twin tracks, sleepers & overhead railway catenary gantries
    def rail_bed_y(wx, wz):
        return 187.85 - 0.0006 * (wz + 6890.0)

    rail_paths = [
        (3107.0, 3140.0), (3112.0, 3146.0), (3118.0, 3154.0),
        (3124.0, 3160.0), (3131.0, 3167.0), (3136.5, 3179.0), (3142.0, 3191.0),
    ]
    segs = 7
    for xa, xb in rail_paths:
        for s in range(segs):
            t0 = s / segs; t1 = (s + 1) / segs
            z0 = -6882.0 + t0 * 197.0
            z1 = -6882.0 + t1 * 197.0
            x0 = xa + t0 * (xb - xa)
            x1 = xa + t1 * (xb - xa)
            y0 = rail_bed_y(x0, z0) + 0.04
            y1 = rail_bed_y(x1, z1) + 0.04
            p0 = sc.to_local(x0 - 1.3, y0, z0); p1 = sc.to_local(x1 - 1.3, y1, z1)
            p2 = sc.to_local(x1 + 1.3, y1, z1); p3 = sc.to_local(x0 + 1.3, y0, z0)
            add_horiz_quad(sc, p0, p1, p2, p3, "ks019_ballast", up=True)
            # Sleepers every ~3m across segment
            nsleep = 5
            for k in range(nsleep):
                ts = (k + 0.5) / nsleep
                xs = x0 + (x1 - x0) * ts; zs = z0 + (z1 - z0) * ts
                ys = rail_bed_y(xs, zs) + 0.085
                sl0 = sc.to_local(xs - 1.10, ys, zs - 0.14)
                sl1 = sc.to_local(xs + 1.10, ys, zs - 0.14)
                sl2 = sc.to_local(xs + 1.10, ys, zs + 0.14)
                sl3 = sc.to_local(xs - 1.10, ys, zs + 0.14)
                add_horiz_quad(sc, sl0, sl1, sl2, sl3, "ks019_sleeper", up=True)
            for off in (-0.72, 0.72):
                r0 = sc.to_local(x0 + off - 0.07, y0 + 0.14, z0)
                r1 = sc.to_local(x1 + off - 0.07, y1 + 0.14, z1)
                r2 = sc.to_local(x1 + off + 0.07, y1 + 0.14, z1)
                r3 = sc.to_local(x0 + off + 0.07, y0 + 0.14, z0)
                add_horiz_quad(sc, r0, r1, r2, r3, "ks019_rail_steel", up=True)

    # Overhead railway catenary gantries spanning the ICE cutting (verified clear of asphalt above)
    gantry_zs = [-6872.0, -6840.0, -6750.0, -6712.0]
    for gz in gantry_zs:
        xl, xr = 3109.0, 3202.0
        yl = sc.ground_y(xl, gz) - 2.5; yr = sc.ground_y(xr, gz) - 2.5
        track_top = max(rail_bed_y(xl, gz), rail_bed_y(xr, gz)) + 8.2
        # Twin portal legs grounded deep below cutting floor + cross-beam lattice girder
        world_cyl(sc, xl, gz, yl, track_top + 0.35, 0.16, "ks019_steel_red_bright", segs=6)
        world_cyl(sc, xr, gz, yr, track_top + 0.35, 0.16, "ks019_steel_red_bright", segs=6)
        world_beam(sc, (xl, track_top, gz), (xr, track_top, gz), 0.14, "ks019_steel_grey")
        world_beam(sc, (xl, track_top - 0.65, gz), (xr, track_top - 0.65, gz), 0.10, "ks019_steel_red_bright")
        # Cross diagonal bracing every ~12m along gantry
        for gx in range(int(xl) + 8, int(xr) - 6, 14):
            world_beam(sc, (gx, track_top, gz), (gx + 5.0, track_top - 0.65, gz), 0.055, "ks019_steel_grey")
        # Drop brackets for each track pair
        for xa, xb in rail_paths[:-1]:
            t = (gz + 6882.0) / 197.0
            tx = xa + t * (xb - xa)
            world_beam(sc, (tx, track_top - 0.65, gz), (tx, rail_bed_y(tx, gz) + 5.45, gz), 0.04, "ks019_rail_steel")
    # Longitudinal overhead contact wires
    for xa, xb in rail_paths[:-1]:
        world_beam(sc, (xa, rail_bed_y(xa, -6840.0) + 5.45, -6840.0),
                   (xb, rail_bed_y(xb, -6712.0) + 5.45, -6712.0), 0.035, "ks019_rail_steel")

    # Island ICE platforms with yellow tactile strips & platform benches/lamps
    ice_plats = [
        (3121.0, 4.2, -6885.0, -6700.0),
        (3133.5, 4.0, -6885.0, -6698.0),
        (3146.5, 4.2, -6884.0, -6697.0),
        (3159.5, 4.0, -6882.0, -6696.0),
        (3172.5, 4.2, -6880.0, -6694.0),
    ]
    for xc, w, z0, z1 in ice_plats:
        y0 = rail_bed_y(xc, z0) + 0.55
        y1 = rail_bed_y(xc, z1) + 0.55
        p0 = sc.to_local(xc - w * 0.5, y0, z0); p1 = sc.to_local(xc - w * 0.5, y1, z1)
        p2 = sc.to_local(xc + w * 0.5, y1, z1); p3 = sc.to_local(xc + w * 0.5, y0, z0)
        add_horiz_quad(sc, p0, p1, p2, p3, "ks019_concrete_light", up=True)
        for sx in (xc - w * 0.5, xc + w * 0.5):
            q0 = sc.to_local(sx, rail_bed_y(sx, z0) - 0.1, z0)
            q1 = sc.to_local(sx, rail_bed_y(sx, z1) - 0.1, z1)
            q2 = sc.to_local(sx, y1, z1); q3 = sc.to_local(sx, y0, z0)
            sc.mesh.add_quad_auto_uv(q0, q1, q2, q3, "ks019_concrete_light")
            sc.mesh.add_quad_auto_uv(q1, q0, q3, q2, "ks019_concrete_light")
        for ex in (xc - w * 0.5 + 0.25, xc + w * 0.5 - 0.25):
            e0 = sc.to_local(ex - 0.16, y0 + 0.03, z0); e1 = sc.to_local(ex - 0.16, y1 + 0.03, z1)
            e2 = sc.to_local(ex + 0.16, y1 + 0.03, z1); e3 = sc.to_local(ex + 0.16, y0 + 0.03, z0)
            add_horiz_quad(sc, e0, e1, e2, e3, "ks019_tactile_yellow", up=True)

    # Platform weather canopies on steel columns + full platform lighting, benches & bins (Cycle 4)
    def add_platform_bench(sc, px, pz, plat_y, yaw_deg=0.0):
        """Compact timber-slat + steel frame platform bench welded flush to platform top."""
        rad = math.radians(yaw_deg)
        ca, sa = math.cos(rad), math.sin(rad)
        def obox(lu0, lu1, lv0, lv1, y0, y1, mat):
            # Oriented box around (px, pz)
            corners = [
                (px + lu * ca - lv * sa, pz + lu * sa + lv * ca)
                for lu, lv in ((lu0, lv0), (lu1, lv0), (lu1, lv1), (lu0, lv1))
            ]
            # Approximate with axis-aligned world box for speed when near axis-aligned; use oriented quads
            c0, c1, c2, c3 = corners
            def quad(a, b, yt, yu, cc, dd):
                l_a = sc.to_local(a[0], yt, a[1]); l_b = sc.to_local(b[0], yt, b[1])
                l_c = sc.to_local(cc[0], yu, cc[1]); l_d = sc.to_local(dd[0], yu, dd[1])
                sc.mesh.add_quad_auto_uv(l_a, l_b, l_c, l_d, mat)
                sc.mesh.add_quad_auto_uv(l_b, l_a, l_d, l_c, mat)
            # Top & bottom
            quad(c0, c1, y1, y1, c2, c3)
            sc.mesh.add_quad_auto_uv(sc.to_local(c3[0], y0, c3[1]), sc.to_local(c2[0], y0, c2[1]),
                                     sc.to_local(c1[0], y0, c1[1]), sc.to_local(c0[0], y0, c0[1]), mat)
            # 4 sides
            for (a, b) in ((c0, c1), (c1, c2), (c2, c3), (c3, c0)):
                l_a = sc.to_local(a[0], y0, a[1]); l_b = sc.to_local(b[0], y0, b[1])
                l_c = sc.to_local(b[0], y1, b[1]); l_d = sc.to_local(a[0], y1, a[1])
                sc.mesh.add_quad_auto_uv(l_a, l_b, l_c, l_d, mat)
        y = plat_y - 0.02
        # 2 steel leg frames
        for lx in (-0.62, 0.62):
            obox(lx - 0.04, lx + 0.04, -0.22, 0.22, y, y + 0.44, "ks019_platform_steel")
        # Seat slats + backrest slats (warm timber)
        obox(-0.82, 0.82, -0.20, 0.24, y + 0.42, y + 0.49, "ks019_sleeper")
        obox(-0.82, 0.82, -0.27, -0.21, y + 0.56, y + 0.94, "ks019_sleeper")

    def add_platform_lamp(sc, px, pz, plat_y, arm_dir=1.0):
        """Platform lamp post with cantilevered arm & warm diffuser head."""
        world_cyl(sc, px, pz, plat_y - 0.03, plat_y + 4.15, 0.065, "ks019_platform_steel", segs=5)
        add_world_box(sc, px - 0.05, px + 0.05 if arm_dir > 0 else px + 0.75,
                      pz - 0.04, pz + 0.04, plat_y + 4.05, plat_y + 4.13, "ks019_platform_steel")
        add_world_box(sc, px + (0.45 if arm_dir > 0 else -0.75),
                      px + (0.75 if arm_dir > 0 else -0.45),
                      pz - 0.12, pz + 0.12, plat_y + 3.94, plat_y + 4.06, "ks019_lamp_warm")

    for pi, (xc, w, z0, z1) in enumerate(ice_plats):
        # Platform lamp posts on every ICE island platform
        for li, lz in enumerate((-6854.0, -6822.0, -6776.0, -6744.0, -6714.0)):
            yl_plat = rail_bed_y(xc, lz) + 0.55
            side_s = -1.0 if (li + pi) % 2 == 0 else 1.0
            add_platform_lamp(sc, xc + side_s * (w * 0.5 - 0.35), lz, yl_plat, arm_dir=-side_s)
        # Platform benches + waste bin (welded flush to platform top -> 0 levitation)
        for bi, bz in enumerate((-6838.0, -6758.0)):
            yb_p = rail_bed_y(xc, bz) + 0.55
            bx_p = xc + (w * 0.5 - 0.58 if (bi + pi) % 2 == 0 else -(w * 0.5 - 0.58))
            add_platform_bench(sc, bx_p, bz, yb_p, yaw_deg=0.0)
            # Compact waste bin beside bench
            add_world_box(sc, bx_p - 0.18, bx_p + 0.18, bz + 1.35, bz + 1.65,
                          yb_p - 0.02, yb_p + 0.78, "ks019_platform_steel")

    for xc, w, z0, z1 in ice_plats[::2]:
        for s in range(5):
            za = z0 + 16 + s * 28.0
            zb = min(z1 - 16, za + 28.0)
            if zb <= za + 4:
                continue
            ya = rail_bed_y(xc, za) + 4.35
            yb = rail_bed_y(xc, zb) + 4.35
            p0 = sc.to_local(xc - w * 0.52, ya, za); p1 = sc.to_local(xc - w * 0.52, yb, zb)
            p2 = sc.to_local(xc + w * 0.52, yb, zb); p3 = sc.to_local(xc + w * 0.52, ya, za)
            add_horiz_quad(sc, p0, p1, p2, p3, "ks019_roof_dark", up=True)
            add_horiz_quad(sc, p0, p1, p2, p3, "ks019_steel_grey", up=False)
            world_cyl(sc, xc, za + 14.0, rail_bed_y(xc, za + 14.0) + 0.5, ya, 0.15, "ks019_steel_grey", segs=6)
            # Warm linear LED light strip under canopy soffit (Cycle 4)
            add_world_box(sc, xc - 0.16, xc + 0.16, za + 2.0, zb - 2.0, ya - 0.14, ya - 0.08, "ks019_lamp_warm")

    # Cutting west/east retaining walls with concrete buttress ribs
    for wx_wall, z0, z1 in [(3108.0, -6886.0, -6718.0), (3192.0, -6882.0, -6690.0)]:
        nseg = 8
        for s in range(nseg):
            za = z0 + (z1 - z0) * s / nseg
            zb = z0 + (z1 - z0) * (s + 1) / nseg
            ytop_a = rail_bed_y(wx_wall, za) + 1.2
            ytop_b = rail_bed_y(wx_wall, zb) + 1.2
            ybot_a = rail_bed_y(wx_wall, za) - 1.2
            ybot_b = rail_bed_y(wx_wall, zb) - 1.2
            p0 = sc.to_local(wx_wall, ybot_a, za); p1 = sc.to_local(wx_wall, ybot_b, zb)
            p2 = sc.to_local(wx_wall, ytop_b, zb); p3 = sc.to_local(wx_wall, ytop_a, za)
            sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, "ks019_concrete_light")
            sc.mesh.add_quad_auto_uv(p1, p0, p3, p2, "ks019_concrete_light")
            # Buttress rib every 2nd segment (buried deeply down to -1.5m below wall base)
            if s % 2 == 0:
                add_world_box(sc, wx_wall - 0.38, wx_wall + 0.38, za - 0.25, za + 0.25,
                              ybot_a - 1.5, ytop_a + 0.15, "ks019_steel_grey")

    # 3) HERO STATION FOYER & WINGS with broad dark-framed glazed retail bays, tall piers & DB signage
    def add_glazed_foyer_bay(x0, x1, z0, z1, h_above, lit_frac=0.50):
        """Foyer volume with bright concrete piers & broad dark-framed glazed retail bays on south face."""
        gs = [sc.ground_y(x0, z0), sc.ground_y(x1, z0), sc.ground_y(x0, z1), sc.ground_y(x1, z1)]
        yb = min(gs) - 1.5
        y_floor = max(gs)
        yt = y_floor + h_above
        # Main volume in bright light concrete/cream stone
        add_world_box(sc, x0, x1, z0, z1, yb, yt, "ks019_concrete_light")
        # Roof fascia slab & crisp light-grey upper parapet
        add_world_box(sc, x0 - 0.22, x1 + 0.22, z0 - 0.22, z1 + 0.22, yt - 0.25, yt + 0.22, "ks019_roof_dark")
        add_world_box(sc, x0 - 0.28, x1 + 0.28, z0 - 0.28, z1 + 0.28, yt - 0.72, yt - 0.20, "ks019_soffit_light")
        # Broad dark-framed glazed retail curtain bays on south (z0) & north (z1) faces
        span = x1 - x0
        n_bays = max(3, int(span / 6.8))
        bay_w = span / n_bays
        y_gb0 = y_floor + 0.25
        y_gb1 = y_floor + min(h_above * 0.78, 4.65)
        for i in range(n_bays):
            bx0 = x0 + i * bay_w + 0.55
            bx1 = x0 + (i + 1) * bay_w - 0.55
            # Warm interior backing + dark-framed proud glass curtain + diagonal sky reflection sheen (Cycle 4)
            add_world_box(sc, bx0, bx1, z0 - 0.08, z0 + 0.06, y_gb0, y_gb1, "ks019_glass_blue")
            # Diagonal sky-sheen highlight band across proud glass pane
            gr0 = sc.to_local(bx0 + 0.35, y_gb0 + 0.15, z0 - 0.105); gr1 = sc.to_local(bx0 + 1.55, y_gb0 + 0.15, z0 - 0.105)
            gr2 = sc.to_local(bx0 + 2.75, y_gb1 - 0.18, z0 - 0.105); gr3 = sc.to_local(bx0 + 1.55, y_gb1 - 0.18, z0 - 0.105)
            sc.mesh.add_quad_auto_uv(gr3, gr2, gr1, gr0, "ks019_glass_sheen")
            sc.mesh.add_quad_auto_uv(gr0, gr1, gr2, gr3, "ks019_glass_sheen")
            add_world_box(sc, bx0 + 0.25, bx1 - 0.25, z0 - 0.10, z0 - 0.02, y_gb1 - 0.95, y_gb1 - 0.15, "ks019_interior_warm")
            add_world_box(sc, bx0, bx1, z1 - 0.06, z1 + 0.08, y_gb0, y_gb1, "ks019_glass_blue")
            # Dark metal mullions & transoms (vertical + horizontal)
            add_world_box(sc, bx0 - 0.09, bx0 + 0.09, z0 - 0.16, z0 + 0.02, y_gb0, y_gb1 + 0.1, "DarkMetalFrameDE")
            add_world_box(sc, bx1 - 0.09, bx1 + 0.09, z0 - 0.16, z0 + 0.02, y_gb0, y_gb1 + 0.1, "DarkMetalFrameDE")
            add_world_box(sc, bx0, bx1, z0 - 0.16, z0 + 0.02, y_gb1 - 0.08, y_gb1 + 0.10, "DarkMetalFrameDE")
            add_world_box(sc, bx0, bx1, z0 - 0.16, z0 + 0.02, y_gb0 + 2.55, y_gb0 + 2.70, "DarkMetalFrameDE")
            add_world_box(sc, bx0, bx1, z1 - 0.02, z1 + 0.16, y_gb1 - 0.08, y_gb1 + 0.10, "DarkMetalFrameDE")
            # Tall bright concrete structural piers between bays
            px = x0 + i * bay_w
            add_world_box(sc, px - 0.42, px + 0.42, z0 - 0.35, z0 + 0.08, y_floor - 0.2, yt - 0.15, "ks019_wall_white")
        # End piers
        for px in (x0 + 0.35, x1 - 0.35):
            add_world_box(sc, px - 0.45, px + 0.45, z0 - 0.38, z0 + 0.10, y_floor - 0.2, yt - 0.15, "ks019_wall_white")
        return yt

    # South-west & south-east foyer blocks flanking the central drop-off driveway
    yt_sw = add_glazed_foyer_bay(3066.0, 3097.0, -6714.0, -6694.0, 6.0)
    yt_se = add_glazed_foyer_bay(3114.0, 3210.0, -6714.5, -6694.0, 6.0)
    # Bold DB red "Kassel-Wilhelmshoehe" fascia signage band above south foyer bays
    db_sign_mat = sc.mat_bank.make_shop_sign_tex(
        "DB  Kassel-Wilhelmshoehe", bg_rgb=(206, 24, 32), fg_rgb=(255, 255, 255)
    )
    def add_sign_panel(x0, x1, z_face, y0, y1, mat, facing_neg_z=True):
        if facing_neg_z:
            l0 = sc.to_local(x0, y0, z_face)
            l1 = sc.to_local(x1, y0, z_face)
            l2 = sc.to_local(x1, y1, z_face)
            l3 = sc.to_local(x0, y1, z_face)
        else:
            l0 = sc.to_local(x1, y0, z_face)
            l1 = sc.to_local(x0, y0, z_face)
            l2 = sc.to_local(x0, y1, z_face)
            l3 = sc.to_local(x1, y1, z_face)
        idxs = [sc.mesh.add_vert(*p) for p in (l0, l1, l2, l3)]
        sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])

    # Main DB red header sign band over east foyer retail bays (visible in commons_02 / commons_03)
    add_world_box(sc, 3114.5, 3209.5, -6715.0, -6713.5, yt_se - 0.85, yt_se - 0.15, "ks019_steel_red_bright")
    add_sign_panel(3132.0, 3192.0, -6715.10, yt_se - 0.82, yt_se - 0.18, db_sign_mat, facing_neg_z=True)
    # Secondary DB red header sign over west foyer bays
    add_world_box(sc, 3066.5, 3096.5, -6714.5, -6713.0, yt_sw - 0.85, yt_sw - 0.15, "ks019_steel_red_bright")
    add_sign_panel(3068.0, 3094.0, -6714.60, yt_sw - 0.82, yt_sw - 0.18, db_sign_mat, facing_neg_z=True)

    # Portal link beam bridging the central drop-off driveway (x 3097..3114) at 4th level height
    add_world_box(sc, 3097.0, 3114.0, -6714.0, -6704.0, 197.6, 200.1, "ks019_concrete_light")
    add_world_box(sc, 3097.0, 3114.0, -6714.2, -6703.8, 200.1, 200.4, "ks019_roof_dark")
    # Service wing & north roof wing
    add_glazed_foyer_bay(3072.0, 3096.0, -6696.5, -6643.0, 9.6)
    add_glazed_foyer_bay(3144.0, 3186.0, -6694.0, -6619.0, 9.6)

    # Glazed entrance vestibule portals on foyer south face with red steel canopies
    for px in (3081.5, 3090.0, 3122.5, 3135.0, 3150.0, 3164.0):
        gy = sc.ground_y(px, -6714.0)
        add_world_box(sc, px - 1.8, px + 1.8, -6714.85, -6713.9, gy - 0.1, gy + 3.15, "ks019_glass_sky")
        add_world_box(sc, px - 2.2, px + 2.2, -6715.4, -6713.5, gy + 3.15, gy + 3.50, "ks019_steel_red_bright")

    # Freestanding DB departure display pylons on forecourt (verified clear of asphalt)
    def add_db_departure_pylon(px, pz, yaw=0.0):
        gy = sc.ground_y(px, pz)
        add_world_box(sc, px - 0.42, px + 0.42, pz - 0.14, pz + 0.14, gy - 0.2, gy + 3.25, "ks019_roof_dark")
        # Red DB top cap + crisp amber/white departure display screen (Cycle 3)
        add_world_box(sc, px - 0.46, px + 0.46, pz - 0.18, pz + 0.18, gy + 3.05, gy + 3.48, "ks019_steel_red_bright")
        add_world_box(sc, px - 0.38, px + 0.38, pz - 0.19, pz - 0.14, gy + 1.05, gy + 2.98, "ks019_screen_dark")
        add_world_box(sc, px - 0.34, px + 0.34, pz - 0.20, pz - 0.16, gy + 2.30, gy + 2.82, "ks019_screen_amber")
        add_world_box(sc, px - 0.34, px + 0.34, pz - 0.20, pz - 0.17, gy + 1.78, gy + 2.22, "ks019_screen_white")
        add_world_box(sc, px - 0.34, px + 0.34, pz - 0.20, pz - 0.17, gy + 1.26, gy + 1.70, "ks019_screen_amber")
        add_world_box(sc, px - 0.26, px + 0.26, pz - 0.21, pz - 0.18, gy + 3.14, gy + 3.38, "ks019_screen_white")
    for cand in [(3072.0, -6726.0), (3092.0, -6722.0), (3058.0, -6754.0), (3106.0, -6742.0)]:
        pt = pick_clear_point(sc, [cand, (cand[0] + 1.5, cand[1]), (cand[0] - 1.5, cand[1]),
                                   (cand[0], cand[1] + 1.5), (cand[0], cand[1] - 1.5)], radius_pad=0.85, bbox=bbox)
        if pt is not None:
            add_db_departure_pylon(pt[0], pt[1])

    # 4) ELEVATED GLAZED CONCOURSE BRIDGE (way/368803344)
    y_bridge_floor = 200.1
    y_bridge_roof = 204.4
    bridge_pts = [(3114.0, -6772.0), (3212.5, -6765.0), (3213.2, -6709.5), (3115.0, -6714.5)]
    add_station_slab(sc, bridge_pts, y_bridge_floor + 0.45, 0.90, "ks019_soffit_light", "ks019_steel_red_bright")
    add_station_slab(sc, bridge_pts, y_bridge_roof, 0.80, "ks019_roof_dark", "ks019_steel_grey")

    # Glazed curtain wall, vertical steel mullions & bright transoms
    for e_i in range(4):
        pA = bridge_pts[e_i]; pB = bridge_pts[(e_i + 1) % 4]
        dx, dz = pB[0] - pA[0], pB[1] - pA[1]
        L = math.hypot(dx, dz)
        q0 = sc.to_local(pA[0], y_bridge_floor + 0.45, pA[1]); q1 = sc.to_local(pB[0], y_bridge_floor + 0.45, pB[1])
        q2 = sc.to_local(pB[0], y_bridge_roof - 0.25, pB[1]); q3 = sc.to_local(pA[0], y_bridge_roof - 0.25, pA[1])
        sc.mesh.add_quad_auto_uv(q0, q1, q2, q3, "ks019_glass_sky")
        sc.mesh.add_quad_auto_uv(q1, q0, q3, q2, "ks019_glass_sky")
        nb = max(3, int(round(L / 4.2)))
        for k in range(nb + 1):
            tt = k / nb
            px = pA[0] + dx * tt; pz = pA[1] + dz * tt
            add_world_box(sc, px - 0.13, px + 0.13, pz - 0.13, pz + 0.13, y_bridge_floor + 0.45, y_bridge_roof - 0.15, "ks019_steel_grey")
        for yy in (y_bridge_floor + 0.95, y_bridge_floor + 2.70, y_bridge_roof - 0.65):
            l0 = sc.to_local(pA[0], yy - 0.09, pA[1]); l1 = sc.to_local(pB[0], yy - 0.09, pB[1])
            l2 = sc.to_local(pB[0], yy + 0.09, pB[1]); l3 = sc.to_local(pA[0], yy + 0.09, pA[1])
            sc.mesh.add_quad_auto_uv(l0, l1, l2, l3, "ks019_steel_grey")
        # Cycle 4: Crisp diagonal sky-reflection sheen bands on concourse bridge glazing
        ang_x = dx / L; ang_z = dz / L
        # outward normal for CCW bridge_pts: (ang_z, -ang_x) or (-ang_z, ang_x)
        out_x, out_z = ang_z, -ang_x
        if (pA[0] + out_x) < 3120.0 and e_i == 0:
            pass
        # Determine outward direction by testing against bridge center (3163.5, -6740.5)
        bcx, bcz = 3163.5, -6740.5
        mid_x, mid_z = 0.5 * (pA[0] + pB[0]), 0.5 * (pA[1] + pB[1])
        if (mid_x + out_x - bcx) ** 2 + (mid_z + out_z - bcz) ** 2 < (mid_x - bcx) ** 2 + (mid_z - bcz) ** 2:
            out_x, out_z = -out_x, -out_z
        d_off = 0.022
        for sh_k in (0.14, 0.48, 0.78):
            t_a = sh_k; t_b = min(0.92, sh_k + 0.055)
            for flip in (False, True):
                t0_s = t_a if not flip else t_a + 0.04
                t1_s = t_b if not flip else t_b + 0.04
                qa = sc.to_local(pA[0] + dx * t0_s + out_x * d_off, y_bridge_floor + 0.75, pA[1] + dz * t0_s + out_z * d_off)
                qb = sc.to_local(pA[0] + dx * t1_s + out_x * d_off, y_bridge_floor + 0.75, pA[1] + dz * t1_s + out_z * d_off)
                qc = sc.to_local(pA[0] + dx * (t1_s + 0.10) + out_x * d_off, y_bridge_roof - 0.55, pA[1] + dz * (t1_s + 0.10) + out_z * d_off)
                qd = sc.to_local(pA[0] + dx * (t0_s + 0.10) + out_x * d_off, y_bridge_roof - 0.55, pA[1] + dz * (t0_s + 0.10) + out_z * d_off)
                sc.mesh.add_quad_auto_uv(qa, qb, qc, qd, "ks019_glass_sheen")
                sc.mesh.add_quad_auto_uv(qd, qc, qb, qa, "ks019_glass_sheen")

    # Cycle 4: Warm interior ceiling light strips visible through glazed concourse portal bays
    p_s0, p_s1 = bridge_pts[0], bridge_pts[1]  # (3114,-6772) -> (3212.5,-6765)
    p_n0, p_n1 = bridge_pts[3], bridge_pts[2]  # (3115,-6714.5) -> (3213.2,-6709.5)
    for k in range(5):
        t0 = (k + 0.15) / 5.0; t1 = (k + 0.85) / 5.0
        for s_frac in (0.30, 0.70):
            ax = p_s0[0] + (p_s1[0] - p_s0[0]) * t0; az = p_s0[1] + (p_s1[1] - p_s0[1]) * t0
            bx = p_s0[0] + (p_s1[0] - p_s0[0]) * t1; bz = p_s0[1] + (p_s1[1] - p_s0[1]) * t1
            nx0 = p_n0[0] + (p_n1[0] - p_n0[0]) * t0; nz0 = p_n0[1] + (p_n1[1] - p_n0[1]) * t0
            nx1 = p_n0[0] + (p_n1[0] - p_n0[0]) * t1; nz1 = p_n0[1] + (p_n1[1] - p_n0[1]) * t1
            la = (ax * (1 - s_frac) + nx0 * s_frac, az * (1 - s_frac) + nz0 * s_frac)
            lb = (bx * (1 - s_frac) + nx1 * s_frac, bz * (1 - s_frac) + nz1 * s_frac)
            world_beam(sc, (la[0], y_bridge_roof - 0.86, la[1]), (lb[0], y_bridge_roof - 0.86, lb[1]), 0.09, "ks019_lamp_warm")
        # Subtle vertical warm interior glow strips on 2 portal faces
        if k in (1, 2, 3):
            mx = p_s0[0] + (p_s1[0] - p_s0[0]) * t0
            mz = p_s0[1] + (p_s1[1] - p_s0[1]) * t0
            n_x = p_n0[0] + (p_n1[0] - p_n0[0]) * t0
            n_z = p_n0[1] + (p_n1[1] - p_n0[1]) * t0
            ix = mx * 0.80 + n_x * 0.20; iz = mz * 0.80 + n_z * 0.20
            world_cyl(sc, ix, iz, y_bridge_floor + 1.1, y_bridge_roof - 0.9, 0.07, "ks019_lamp_warm", segs=4)

    # BOLD SIGNATURE KASSEL-RED INTERNAL PORTAL TRUSS FRAMES & EXTERIOR LATTICE GIRDERS on bridge
    # Long edges: south (edge 0->1) and north (edge 3->2), 5 portal stations along span
    n_portals = 5
    for k in range(n_portals + 1):
        tt = k / n_portals
        sx = p_s0[0] + (p_s1[0] - p_s0[0]) * tt
        sz = p_s0[1] + (p_s1[1] - p_s0[1]) * tt
        nx = p_n0[0] + (p_n1[0] - p_n0[0]) * tt
        nz = p_n0[1] + (p_n1[1] - p_n0[1]) * tt
        # Bold red portal columns + deep red overhead cross-beam + knee braces visible through glazing
        world_beam(sc, (sx, y_bridge_floor + 0.45, sz), (sx, y_bridge_roof - 0.2, sz), 0.28, "ks019_steel_red_bright")
        world_beam(sc, (nx, y_bridge_floor + 0.45, nz), (nx, y_bridge_roof - 0.2, nz), 0.28, "ks019_steel_red_bright")
        world_beam(sc, (sx, y_bridge_roof - 0.65, sz), (nx, y_bridge_roof - 0.65, nz), 0.26, "ks019_steel_red_bright")
        world_beam(sc, (sx, y_bridge_floor + 0.65, sz), (nx, y_bridge_floor + 0.65, nz), 0.22, "ks019_steel_red")
        # Splayed knee braces at portal corners
        world_beam(sc, (sx, y_bridge_roof - 2.25, sz), (sx + 2.3, y_bridge_roof - 0.65, sz), 0.16, "ks019_steel_red_bright")
        world_beam(sc, (sx, y_bridge_roof - 2.25, sz), (sx, y_bridge_roof - 0.65, sz + 2.3), 0.16, "ks019_steel_red_bright")

    # Exterior red lattice girders along south & north glass faces (X-diagonals between portals)
    for k in range(n_portals):
        t0 = k / n_portals; t1 = (k + 1) / n_portals
        for pA, pB in ((p_s0, p_s1), (p_n0, p_n1)):
            x0 = pA[0] + (pB[0] - pA[0]) * t0; z0 = pA[1] + (pB[1] - pA[1]) * t0
            x1 = pA[0] + (pB[0] - pA[0]) * t1; z1 = pA[1] + (pB[1] - pA[1]) * t1
            world_beam(sc, (x0, y_bridge_roof - 0.65, z0), (x1, y_bridge_floor + 0.75, z1), 0.11, "ks019_steel_red_bright")
            world_beam(sc, (x0, y_bridge_floor + 0.75, z0), (x1, y_bridge_roof - 0.65, z1), 0.11, "ks019_steel_red_bright")

    # Red/grey portal support columns under bridge
    for px, pz in [(3120.0, -6752.0), (3119.0, -6728.0), (3205.0, -6746.0), (3206.5, -6722.0)]:
        yb = rail_bed_y(px, pz) - 0.8
        ym = y_bridge_floor - 1.2
        world_cyl(sc, px, pz, yb, ym, 0.56, "ks019_steel_red_bright", segs=12, cap_top=False)
        world_cyl(sc, px, pz, ym, y_bridge_roof + 0.1, 0.50, "ks019_steel_grey", segs=12, cap_top=True)
        world_beam(sc, (px, ym, pz), (px - 2.4, y_bridge_roof - 0.4, pz - 1.6), 0.22, "ks019_steel_red_bright")
        world_beam(sc, (px, ym, pz), (px + 2.4, y_bridge_roof - 0.4, pz + 1.6), 0.22, "ks019_steel_red_bright")
    for sx in (3116.5, 3210.5):
        world_beam(sc, (sx, y_bridge_floor + 0.3, -6770.0), (sx, y_bridge_floor + 0.3, -6712.0), 0.30, "ks019_steel_red_bright")

    # 5) ICONIC CANTILEVERED FORECOURT ROOF CANOPY (Cycle 2 bright ribbed soffit + bold red truss)
    y_canopy = 207.4
    canopy_poly = [(3062.0, -6786.0), (3118.0, -6776.0), (3119.0, -6706.0), (3066.0, -6696.0), (3054.0, -6708.0), (3054.0, -6772.0)]
    # Top roof deck: brighten to medium steel-grey (Cycle 3) + widened high-contrast skylight strips
    add_station_slab(sc, canopy_poly, y_canopy, 0.45, "ks019_canopy_roof_grey", "ks019_soffit_light")
    add_station_slab(sc, canopy_poly, y_canopy - 0.42, 0.14, "ks019_soffit_light", "ks019_soffit_light")

    # Medium steel-grey structural roof ribs on canopy top deck for crisp aerial reading
    for rx in range(3060, 3118, 8):
        add_world_box(sc, rx - 0.26, rx + 0.26, -6778.0, -6704.0, y_canopy, y_canopy + 0.12, "ks019_soffit_light")
    for rz in range(-6778, -6700, 8):
        add_world_box(sc, 3056.0, 3116.0, rz - 0.26, rz + 0.26, y_canopy, y_canopy + 0.12, "ks019_steel_grey")

    # Wide high-contrast translucent skylight strips on canopy roof + matching soffit bands
    for off in (-16.0, -5.0, 6.0, 17.0):
        add_world_box(sc, 3092.0 + off - 2.25, 3092.0 + off + 2.25, -6776.5, -6705.5, y_canopy + 0.03, y_canopy + 0.20, "ks019_skylight_bright")
        add_world_box(sc, 3092.0 + off - 2.05, 3092.0 + off + 2.05, -6775.0, -6707.0, y_canopy - 0.62, y_canopy - 0.56, "ks019_skylight_bright")
        # Contrasting dark mullion frame along skylight edges
        add_world_box(sc, 3092.0 + off - 2.42, 3092.0 + off - 2.18, -6776.5, -6705.5, y_canopy + 0.02, y_canopy + 0.16, "ks019_steel_grey")
        add_world_box(sc, 3092.0 + off + 2.18, 3092.0 + off + 2.42, -6776.5, -6705.5, y_canopy + 0.02, y_canopy + 0.16, "ks019_steel_grey")

    # Light-grey structural soffit rib grid underneath canopy (longitudinal + transverse ribs)
    # 7 longitudinal ribs along N-S under roof
    for rx in range(3062, 3118, 8):
        add_world_box(sc, rx - 0.20, rx + 0.20, -6778.0, -6704.0, y_canopy - 0.92, y_canopy - 0.54, "ks019_soffit_light")
    # 10 transverse ribs along E-W across canopy
    for rz in range(-6778, -6700, 8):
        add_world_box(sc, 3056.0, 3116.0, rz - 0.20, rz + 0.20, y_canopy - 0.96, y_canopy - 0.54, "ks019_soffit_light")

    # BOLD SIGNATURE KASSEL-RED PERIMETER TRUSS CHORDS & LATTICE GIRDER WEB
    n = len(canopy_poly)
    for i in range(n):
        pA = canopy_poly[i]; pB = canopy_poly[(i + 1) % n]
        dx, dz = pB[0] - pA[0], pB[1] - pA[1]
        L = math.hypot(dx, dz)
        # Thick lower red chord & upper red chord band
        world_beam(sc, (pA[0], y_canopy - 1.72, pA[1]), (pB[0], y_canopy - 1.72, pB[1]), 0.21, "ks019_steel_red_bright")
        world_beam(sc, (pA[0], y_canopy - 0.48, pA[1]), (pB[0], y_canopy - 0.48, pB[1]), 0.19, "ks019_steel_red_bright")
        # Continuous red fascia web panel band
        sc.mesh.add_quad_auto_uv(
            sc.to_local(pA[0], y_canopy - 1.72, pA[1]), sc.to_local(pB[0], y_canopy - 1.72, pB[1]),
            sc.to_local(pB[0], y_canopy - 0.48, pB[1]), sc.to_local(pA[0], y_canopy - 0.48, pA[1]),
            "ks019_steel_red",
        )
        sc.mesh.add_quad_auto_uv(
            sc.to_local(pB[0], y_canopy - 1.72, pB[1]), sc.to_local(pA[0], y_canopy - 1.72, pA[1]),
            sc.to_local(pA[0], y_canopy - 0.48, pA[1]), sc.to_local(pB[0], y_canopy - 0.48, pB[1]),
            "ks019_steel_red",
        )
        # Vertical red posts + bold bright-red X-diagonal lattice web along perimeter
        ns = max(2, int(L / 5.0))
        for k in range(ns + 1):
            tt = k / ns
            x0 = pA[0] + dx * tt; z0 = pA[1] + dz * tt
            world_beam(sc, (x0, y_canopy - 1.72, z0), (x0, y_canopy - 0.48, z0), 0.11, "ks019_steel_red_bright")
        for k in range(ns):
            t0 = k / ns; t1 = (k + 1) / ns
            x0 = pA[0] + dx * t0; z0 = pA[1] + dz * t0
            x1 = pA[0] + dx * t1; z1 = pA[1] + dz * t1
            world_beam(sc, (x0, y_canopy - 1.72, z0), (x1, y_canopy - 0.48, z1), 0.085, "ks019_steel_red_bright")

    # Iconic large cylindrical red-lower / grey-upper trunk columns with sculpted Y-fork capitals
    col_candidates = [
        [(3072.0, -6776.0), (3074.0, -6765.0), (3076.0, -6774.0)],
        [(3066.0, -6748.0), (3074.0, -6749.0), (3071.0, -6752.0)],
        [(3068.0, -6722.0), (3075.0, -6721.0), (3072.0, -6718.0)],
        [(3074.0, -6702.0), (3078.0, -6704.0), (3073.0, -6705.0)],
        [(3088.0, -6766.0), (3086.0, -6762.0), (3090.0, -6764.0)],
        [(3096.0, -6712.0), (3094.0, -6708.0), (3090.0, -6712.0)],
    ]
    for c_list in col_candidates:
        pt = pick_clear_point(sc, c_list, radius_pad=1.35, bbox=bbox)
        if pt is None:
            pt = next(((x, z) for x, z in c_list if not sc.is_asphalt(x, z)), None)
        if pt is None:
            continue
        cx, cz = pt
        gy = sc.ground_y(cx, cz)
        ym = gy + 5.8
        y_fork = ym + 2.8
        # Base drum, red lower trunk, grey upper trunk, collar rings
        world_cyl(sc, cx, cz, gy - 1.2, gy + 0.35, 0.96, "ks019_concrete_light", segs=14, cap_top=True)
        world_cyl(sc, cx, cz, gy + 0.35, ym, 0.76, "ks019_steel_red_bright", segs=14, cap_top=False)
        world_cyl(sc, cx, cz, ym, y_fork, 0.68, "ks019_soffit_light", segs=14, cap_top=True)
        world_cyl(sc, cx, cz, ym - 0.22, ym + 0.22, 0.90, "ks019_steel_grey", segs=14, cap_top=False)
        world_cyl(sc, cx, cz, y_fork - 0.18, y_fork + 0.18, 0.82, "ks019_steel_red_bright", segs=14, cap_top=False)
        # Sculpted 4-way Y-fork capital branches fanning cleanly into the soffit grid
        for ang_deg in (25, 115, 205, 295):
            ang = math.radians(ang_deg)
            rx_mid = cx + math.cos(ang) * 1.65; rz_mid = cz + math.sin(ang) * 1.65
            rx_top = cx + math.cos(ang) * 3.55; rz_top = cz + math.sin(ang) * 3.55
            world_beam(sc, (cx, y_fork, cz), (rx_mid, y_fork + 1.25, rz_mid), 0.28, "ks019_steel_red_bright")
            world_beam(sc, (rx_mid, y_fork + 1.25, rz_mid), (rx_top, y_canopy - 0.62, rz_top), 0.24, "ks019_soffit_light")
            # Secondary fork twig
            ang2 = ang + 0.38
            rx2 = cx + math.cos(ang2) * 3.2; rz2 = cz + math.sin(ang2) * 3.2
            world_beam(sc, (rx_mid, y_fork + 1.25, rz_mid), (rx2, y_canopy - 0.62, rz2), 0.16, "ks019_steel_red_bright")

    # Secondary entrance canopy over foyer south-west (clear of central drop-off cut)
    add_world_box(sc, 3062.0, 3096.0, -6717.5, -6709.5, 199.8, 200.15, "ks019_steel_red_bright")
    add_world_box(sc, 3062.4, 3095.6, -6717.1, -6709.9, 199.55, 199.80, "ks019_soffit_light")
    for bx in (3072.0, 3090.0):
        gy = sc.ground_y(bx, -6717.0)
        world_cyl(sc, bx, -6717.0, gy - 0.5, 199.8, 0.20, "ks019_steel_grey", segs=8)

    # 6) SWEEPING PEDESTRIAN RAMP descending from concourse bridge landing to ICE platform level
    add_world_box(sc, 3146.4, 3149.6, -6797.5, -6772.0, 200.08, 200.55, "ks019_concrete_light")
    for lz in (-6774.0, -6796.0):
        world_cyl(sc, 3148.0, lz, rail_bed_y(3148.0, lz) - 0.5, 200.08, 0.26, "ks019_steel_grey", segs=8)
    for s in range(6):
        t0 = s / 6.0; t1 = (s + 1) / 6.0
        za = -6797.5 - 70.0 * t0; zb = -6797.5 - 70.0 * t1
        ya = 200.55 - 12.25 * t0; yb = 200.55 - 12.25 * t1
        xl, xr = 3148.0 - 1.6, 3148.0 + 1.6
        p0 = sc.to_local(xl, ya, za); p1 = sc.to_local(xl, yb, zb)
        p2 = sc.to_local(xr, yb, zb); p3 = sc.to_local(xr, ya, za)
        add_horiz_quad(sc, p0, p1, p2, p3, "ks019_concrete_light", up=True)
        add_horiz_quad(sc, p0, p1, p2, p3, "ks019_concrete_light", up=False)
        for sx in (xl, xr):
            b0 = sc.to_local(sx, ya, za); b1 = sc.to_local(sx, yb, zb)
            b2 = sc.to_local(sx, yb + 1.05, zb); b3 = sc.to_local(sx, ya + 1.05, za)
            sc.mesh.add_quad_auto_uv(b0, b1, b2, b3, "ks019_glass_sky")
            sc.mesh.add_quad_auto_uv(b1, b0, b3, b2, "ks019_glass_sky")
            world_beam(sc, (sx, ya + 1.09, za), (sx, yb + 1.09, zb), 0.08, "ks019_steel_red_bright")
        if s % 2 == 1:
            world_cyl(sc, 3148.0, zb, rail_bed_y(3148.0, zb) - 0.5, yb, 0.22, "ks019_steel_grey", segs=8)

    # Secondary ramp from bridge north-west landing
    for s in range(3):
        t0 = s / 3.0; t1 = (s + 1) / 3.0
        za = -6706.0 - 24.0 * t0; zb = -6706.0 - 24.0 * t1
        ya = 200.55 - 6.5 * t0; yb = 200.55 - 6.5 * t1
        xl, xr = 3122.0 - 1.3, 3122.0 + 1.3
        p0 = sc.to_local(xl, ya, za); p1 = sc.to_local(xl, yb, zb)
        p2 = sc.to_local(xr, yb, zb); p3 = sc.to_local(xr, ya, za)
        add_horiz_quad(sc, p0, p1, p2, p3, "ks019_concrete_light", up=True)
        add_horiz_quad(sc, p0, p1, p2, p3, "ks019_concrete_light", up=False)
        for sx in (xl, xr):
            b0 = sc.to_local(sx, ya, za); b1 = sc.to_local(sx, yb, zb)
            b2 = sc.to_local(sx, yb + 1.02, zb); b3 = sc.to_local(sx, ya + 1.02, za)
            sc.mesh.add_quad_auto_uv(b0, b1, b2, b3, "ks019_glass_sky")
            sc.mesh.add_quad_auto_uv(b1, b0, b3, b2, "ks019_glass_sky")
        if s % 2 == 0:
            world_cyl(sc, 3122.0, zb, sc.ground_y(3122.0, zb) - 0.5, yb, 0.20, "ks019_steel_grey", segs=8)

    # Platform number signs (Gleis 1-13) on steel posts along ICE platforms (Cycle 3)
    for gi, (xc, w, z0, z1) in enumerate(ice_plats):
        gleis_lo = gi * 2 + 3
        for s_idx, gz in enumerate((-6856.0, -6812.0, -6768.0, -6736.0)):
            g_num = min(13, gleis_lo + (s_idx % 2))
            px = xc - w * 0.5 + 0.18 if s_idx % 2 == 0 else xc + w * 0.5 - 0.18
            gy_p = rail_bed_y(px, gz) + 0.55
            world_cyl(sc, px, gz, gy_p, gy_p + 3.15, 0.07, "ks019_steel_grey", segs=6)
            add_world_box(sc, px - 0.06, px + 0.06, gz - 0.42, gz + 0.42, gy_p + 2.55, gy_p + 3.22, "ks019_steel_red_bright")
            add_world_box(sc, px - 0.075, px + 0.075, gz - 0.34, gz + 0.34, gy_p + 2.68, gy_p + 3.10, "ks019_screen_white")

    # 7) TRAM HUB FORECOURT (Willy-Brandt-Platz)
    x0, x1, z0, z1 = 3118.0, 3198.0, -6758.5, -6752.5
    nseg = 5
    for s in range(nseg):
        xa = x0 + (x1 - x0) * s / nseg
        xb = x0 + (x1 - x0) * (s + 1) / nseg
        ga = sc.ground_y(xa, (z0 + z1) * 0.5) + 0.22
        gb = sc.ground_y(xb, (z0 + z1) * 0.5) + 0.22
        add_horiz_quad(sc, sc.to_local(xa, ga, z0), sc.to_local(xb, gb, z0),
                       sc.to_local(xb, gb, z1), sc.to_local(xa, ga, z1), "ks019_concrete_light", up=True)
        for zz in (z0, z1):
            e0 = sc.to_local(xa, ga - 0.45, zz); e1 = sc.to_local(xb, gb - 0.45, zz)
            e2 = sc.to_local(xb, gb, zz); e3 = sc.to_local(xa, ga, zz)
            sc.mesh.add_quad_auto_uv(e0, e1, e2, e3, "ks019_concrete_light")
            sc.mesh.add_quad_auto_uv(e1, e0, e3, e2, "ks019_concrete_light")

    for (sx, sz), yaw in [((3186.0, -6755.5), 0.0), ((3136.0, -6755.3), 0.05)]:
        pt = pick_clear_point(sc, [(sx, sz), (sx + 2, sz), (sx - 2, sz)], radius_pad=2.2, bbox=bbox)
        if pt is not None:
            sc.add_bus_shelter(pt, yaw=yaw, bays=2, style="de_glass_dark")
            # Cycle 3: extend sleek red/grey cantilevered shelter canopy ribbon over tram island shelter
            gy_s = sc.ground_y(pt[0], pt[1])
            ry = gy_s + 3.62
            rx0, rx1 = pt[0] - 8.4, pt[0] + 8.4
            rz0, rz1 = pt[1] - 2.55, pt[1] + 2.55
            # Medium steel-grey roof ribbon + light soffit + bold Kassel-red perimeter fascia
            add_world_box(sc, rx0, rx1, rz0, rz1, ry, ry + 0.28, "ks019_canopy_roof_grey")
            add_world_box(sc, rx0 + 0.2, rx1 - 0.2, rz0 + 0.2, rz1 - 0.2, ry - 0.14, ry + 0.02, "ks019_soffit_light")
            add_world_box(sc, rx0, rx1, rz0 - 0.10, rz0 + 0.08, ry - 0.20, ry + 0.34, "ks019_steel_red_bright")
            add_world_box(sc, rx0, rx1, rz1 - 0.08, rz1 + 0.10, ry - 0.20, ry + 0.34, "ks019_steel_red_bright")
            add_world_box(sc, rx0 - 0.08, rx0 + 0.10, rz0, rz1, ry - 0.20, ry + 0.34, "ks019_steel_red_bright")
            add_world_box(sc, rx1 - 0.10, rx1 + 0.08, rz0, rz1, ry - 0.20, ry + 0.34, "ks019_steel_red_bright")
            # Glazed skylight strip along spine of shelter ribbon
            add_world_box(sc, rx0 + 1.2, rx1 - 1.2, pt[1] - 0.78, pt[1] + 0.78, ry + 0.24, ry + 0.36, "ks019_skylight_bright")
            # Slender red-grey support columns under ribbon
            for cx_r in (rx0 + 1.4, pt[0], rx1 - 1.4):
                gy_c = sc.ground_y(cx_r, pt[1])
                world_cyl(sc, cx_r, pt[1], gy_c - 0.3, ry - 0.10, 0.11, "ks019_steel_red_bright", segs=7)
                world_cyl(sc, cx_r, pt[1], gy_c + 2.3, ry - 0.10, 0.10, "ks019_soffit_light", segs=7)

    # Cycle 3: KVG digital touch-screen info totems near tram island shelters
    def add_kvg_info_totem(px, pz):
        gy_k = sc.ground_y(px, pz)
        add_world_box(sc, px - 0.34, px + 0.34, pz - 0.12, pz + 0.12, gy_k - 0.2, gy_k + 2.55, "ks019_steel_grey")
        add_world_box(sc, px - 0.38, px + 0.38, pz - 0.15, pz + 0.15, gy_k + 2.42, gy_k + 2.72, "ks019_steel_red_bright")
        add_world_box(sc, px - 0.27, px + 0.27, pz - 0.135, pz - 0.09, gy_k + 1.18, gy_k + 2.30, "ks019_screen_sky")
        add_world_box(sc, px - 0.20, px + 0.20, pz - 0.145, pz - 0.115, gy_k + 1.95, gy_k + 2.18, "ks019_screen_white")
    for px, pz in [(3178.0, -6754.5), (3148.0, -6754.5), (3124.0, -6754.5), (3194.0, -6754.5)]:
        pt = pick_clear_point(sc, [(px, pz), (px + 1.2, pz), (px - 1.2, pz), (px, pz + 1.0), (px, pz - 1.0)], radius_pad=0.65, bbox=bbox)
        if pt is not None:
            add_kvg_info_totem(pt[0], pt[1])

    for px, pz in [(3118.0, -6750.5), (3196.0, -6750.5), (3128.0, -6742.0), (3104.0, -6752.0)]:
        pt = pick_clear_point(sc, [(px, pz), (px + 1.0, pz), (px - 1.0, pz), (px, pz + 1.0), (px, pz - 1.0)], radius_pad=0.7, bbox=bbox)
        if pt is not None:
            furniture_de.add_nvv_stop_pylon(sc, pt, yaw=0.0)

    for bx, bz, by in [(3084.0, -6744.0, 0.0), (3076.0, -6776.0, 1.57), (3186.0, -6750.8, 1.57)]:
        pt = pick_clear_point(sc, [(bx, bz), (bx + 1.2, bz), (bx - 1.2, bz), (bx, bz + 1.2), (bx, bz - 1.2)], radius_pad=0.9, bbox=bbox)
        if pt is not None:
            furniture_de.add_german_park_bench(sc, pt, yaw=by, length=1.8)

    for px, pz in [(3060.0, -6718.0), (3082.0, -6702.0), (3114.0, -6726.0)]:
        pt = pick_clear_point(sc, [(px, pz), (px + 0.8, pz), (px - 0.8, pz)], radius_pad=0.5, bbox=bbox)
        if pt is not None:
            furniture_de.add_stvo_bollard(sc, pt, yaw=0.0, style="drop_post")

    for hx, hz in [(3076.0, -6730.0), (3050.0, -6744.0), (3092.0, -6758.0)]:
        pt = pick_clear_point(sc, [(hx, hz), (hx + 1.4, hz), (hx - 1.4, hz)], radius_pad=1.2, bbox=bbox)
        if pt is not None:
            furniture_de.add_hex_concrete_planter(sc, pt, yaw=0.0, with_shrub=True)

    # 8) TRAM CATENARY MASTS & OVERHEAD WIRES
    for (ax, az), (bx, bz) in [
        ((3106.0, -6762.0), (3204.0, -6754.0)),
        ((3112.0, -6744.0), (3204.0, -6752.0)),
    ]:
        pa = pick_clear_point(sc, [(ax, az), (ax - 2, az), (ax + 2, az), (ax, az + 2), (ax, az - 2)], radius_pad=0.6, bbox=bbox)
        pb = pick_clear_point(sc, [(bx, bz), (bx + 2, bz), (bx - 2, bz), (bx, bz + 2), (bx, bz - 2)], radius_pad=0.6, bbox=bbox)
        if pa and pb:
            ya = sc.ground_y(*pa); yb = sc.ground_y(*pb)
            top = max(ya, yb) + 6.8
            world_cyl(sc, pa[0], pa[1], ya - 0.5, top, 0.14, "ks019_steel_grey", segs=6)
            world_cyl(sc, pb[0], pb[1], yb - 0.5, top, 0.14, "ks019_steel_grey", segs=6)
            world_beam(sc, (pa[0], top - 0.25, pa[1]), (pb[0], top - 0.25, pb[1]), 0.035, "ks019_rail_steel")
            world_beam(sc, (pa[0], top - 0.85, pa[1]), (pb[0], top - 0.85, pb[1]), 0.035, "ks019_rail_steel")
            for frac in (0.35, 0.65):
                mx = pa[0] + (pb[0] - pa[0]) * frac
                mz = pa[1] + (pb[1] - pa[1]) * frac
                world_beam(sc, (mx, top - 0.85, mz), (mx, top - 0.25, mz), 0.03, "ks019_rail_steel")

    # Cycle 4: Tram signal poles (BOStrab 3-lamp heads + KVG plates) & German StVO signs
    for spx, spz, syaw in [
        (3116.5, -6751.0, 180.0), (3200.0, -6751.2, 180.0), (3148.0, -6760.0, 0.0),
        (3050.0, -6804.0, 90.0), (3044.0, -6804.0, 90.0),
    ]:
        pt = pick_clear_point(sc, [(spx, spz), (spx + 1.0, spz), (spx - 1.0, spz), (spx, spz + 1.0), (spx, spz - 1.0)],
                              radius_pad=0.55, bbox=bbox)
        if pt is not None:
            add_tram_signal_pole(sc, pt[0], pt[1], yaw_deg=syaw)

    add_curated_stvo_signs(sc, [
        ("H", 3116.5, -6751.0, 45.0),
        ("H", 3200.0, -6751.2, 120.0),
        ("Z274-30", 3044.0, -6804.8, 80.0),
        ("Z283", 3074.0, -6789.5, 110.0),
        ("Z350", 3044.0, -6778.0, 100.0),
        ("Z205", 3122.0, -6745.0, 0.0),
        ("Z286", 3186.0, -6763.0, 200.0),
        ("Z101", 3142.0, -6748.0, 150.0),
    ], bbox=bbox)

    # Street lamps & rich lush street-edge native trees along both verges of Wilhelmshoeher Allee (hero section)
    sc.add_lamp_row([(3044.0, -6760.0), (3048.0, -6700.0)], spacing=20.0, style="de_galv_led", height=8.2)
    hero_tree_specs = [
        # North / right sidewalk verge along Allee foreground (visible in commons_02 & panoramax)
        ("linden", 3010.0, -6806.0, 0.94), ("oak", 3022.0, -6804.0, 0.92), ("linden", 3034.0, -6804.0, 0.95),
        ("linden", 3046.0, -6804.0, 0.96), ("oak", 3058.0, -6802.0, 0.93), ("linden", 3070.0, -6800.0, 0.96),
        ("linden", 3078.0, -6806.0, 0.90),
        # South / left sidewalk verge along Allee (lush avenue foreground)
        ("linden", 2999.0, -6774.0, 0.92), ("oak", 3011.0, -6775.0, 0.94), ("linden", 3023.0, -6775.0, 0.95),
        ("linden", 3035.0, -6775.0, 0.94), ("oak", 3047.0, -6775.0, 0.95), ("linden", 3059.0, -6773.0, 0.93),
        ("linden", 3071.0, -6775.0, 0.95),
        # Hub east verge south side
        ("linden", 3132.0, -6780.0, 0.90), ("oak", 3144.0, -6778.0, 0.92), ("linden", 3156.0, -6777.0, 0.93),
        ("linden", 3168.0, -6776.0, 0.92), ("oak", 3180.0, -6776.0, 0.93), ("linden", 3192.0, -6776.0, 0.92),
        ("linden", 3204.0, -6776.0, 0.93), ("oak", 3216.0, -6776.0, 0.90), ("linden", 3228.0, -6776.0, 0.92),
        # Kept hero tree spots (forecourt west & south-west verge)
        ("linden", 3038.0, -6704.0, 0.90), ("linden", 3068.0, -6762.0, 0.92),
        ("oak", 3015.0, -6787.0, 0.88), ("linden", 2992.0, -6785.7, 0.90),
    ]
    add_curated_trees(sc, hero_tree_specs, bbox=bbox)

    return sc


# ==============================================================================
# BLOCK 2: PARKDECK + EAST BLOCKS (Bundessozialgericht etc.)
# ==============================================================================
def build_parkdeck_east_block(gt, east_blds):
    bbox = gt["bbox"]
    sc = MapScene(
        name="ks019_parkdeck_east",
        tiles=gt["sector"]["tiles"],
        anchor_xz=(3250.0, -6710.0),
        radius=460.0,
    )
    register_station_materials(sc)

    # Bespoke elevated multi-storey concrete PARKDECK (relation/3406506) bridging over the ICE cutting
    px0, px1, pz0, pz1 = 3154.0, 3234.0, -6635.0, -6488.0
    max_ry = 188.6
    base_deck = max_ry + 5.85  # 194.45
    levels = [base_deck, base_deck + 2.7, base_deck + 5.4, base_deck + 8.1, base_deck + 10.65]
    for lv_i, lv_y in enumerate(levels):
        add_world_box(sc, px0, px1, pz0, pz1, lv_y - 0.32, lv_y, "ks019_concrete_light")
        # Perimeter guardrails (light concrete curb + steel rail bar)
        add_world_box(sc, px0, px1, pz0, pz0 + 0.24, lv_y, lv_y + 0.85, "ks019_concrete_light")
        add_world_box(sc, px0, px1, pz1 - 0.24, pz1, lv_y, lv_y + 0.85, "ks019_concrete_light")
        add_world_box(sc, px0, px0 + 0.24, pz0, pz1, lv_y, lv_y + 0.85, "ks019_concrete_light")
        add_world_box(sc, px1 - 0.24, px1, pz0, pz1, lv_y, lv_y + 0.85, "ks019_concrete_light")
        # Bright steel top guardrail & red accent rail
        add_world_box(sc, px0, px1, pz0 - 0.04, pz0 + 0.06, lv_y + 1.05, lv_y + 1.16, "ks019_steel_red_bright")
        add_world_box(sc, px0, px1, pz1 - 0.06, pz1 + 0.04, lv_y + 1.05, lv_y + 1.16, "ks019_steel_red_bright")
        add_world_box(sc, px0 - 0.04, px0 + 0.06, pz0, pz1, lv_y + 1.05, lv_y + 1.16, "ks019_steel_red_bright")
        add_world_box(sc, px1 - 0.06, px1 + 0.04, pz0, pz1, lv_y + 1.05, lv_y + 1.16, "ks019_steel_red_bright")
        # Deck soffit ribs visible from cutting/underneath
        if lv_i > 0:
            add_world_box(sc, px0 + 1.2, px1 - 1.2, pz0 + 1.2, pz1 - 1.2, lv_y - 2.30, lv_y - 0.32, "ks019_roof_dark")
            for rx in range(int(px0) + 8, int(px1) - 4, 10):
                add_world_box(sc, rx - 0.30, rx + 0.30, pz0 + 0.8, pz1 - 0.8, lv_y - 0.85, lv_y - 0.32, "ks019_soffit_light")
        # Cycle 4: Recessed dark spandrel/interior shadow band + vertical facade blade fins + rail stanchions
        add_world_box(sc, px0 + 0.30, px1 - 0.30, pz0 + 0.30, pz1 - 0.30, lv_y + 0.32, lv_y + 0.86, "ks019_parkdeck_band")
        add_world_box(sc, px0 + 0.02, px1 - 0.02, pz0 + 0.02, pz0 + 0.36, lv_y + 0.30, lv_y + 0.88, "ks019_parkdeck_band")
        add_world_box(sc, px0 + 0.02, px1 - 0.02, pz1 - 0.36, pz1 - 0.02, lv_y + 0.30, lv_y + 0.88, "ks019_parkdeck_band")
        add_world_box(sc, px0 + 0.02, px0 + 0.36, pz0 + 0.02, pz1 - 0.02, lv_y + 0.30, lv_y + 0.88, "ks019_parkdeck_band")
        add_world_box(sc, px1 - 0.36, px1 - 0.02, pz0 + 0.02, pz1 - 0.02, lv_y + 0.30, lv_y + 0.88, "ks019_parkdeck_band")
        # Vertical faceted concrete/steel pilaster fins on all outer faces (spaced ~8m)
        for fx in range(int(px0) + 4, int(px1) - 2, 8):
            add_world_box(sc, fx - 0.26, fx + 0.26, pz0 - 0.14, pz0 + 0.14, lv_y, lv_y + 1.12, "ks019_concrete_light")
            add_world_box(sc, fx - 0.26, fx + 0.26, pz1 - 0.14, pz1 + 0.14, lv_y, lv_y + 1.12, "ks019_concrete_light")
        for fz in range(int(pz0) + 6, int(pz1) - 2, 10):
            add_world_box(sc, px0 - 0.14, px0 + 0.14, fz - 0.26, fz + 0.26, lv_y, lv_y + 1.12, "ks019_concrete_light")
            add_world_box(sc, px1 - 0.14, px1 + 0.14, fz - 0.26, fz + 0.26, lv_y, lv_y + 1.12, "ks019_concrete_light")
        # Painted white parking-bay stall lines on open deck surface (top levels)
        if lv_i >= 2:
            for sx in range(int(px0) + 6, int(px1) - 3, 6):
                add_world_box(sc, sx - 0.07, sx + 0.07, pz0 + 1.0, pz0 + 5.4, lv_y + 0.01, lv_y + 0.03, "ks019_screen_white")
                add_world_box(sc, sx - 0.07, sx + 0.07, pz1 - 5.4, pz1 - 1.0, lv_y + 0.01, lv_y + 0.03, "ks019_screen_white")

    # Sloped Parkdeck vehicle ramp ribs on west deck face (x=px0-2.2) between levels
    for lv_y in levels[:-1]:
        for k in range(4):
            t0 = k / 4.0; t1 = (k + 1) / 4.0
            za = pz0 + 18.0 + t0 * 104.0
            zb = pz0 + 18.0 + t1 * 104.0
            ya = lv_y + 2.70 * t0; yb = lv_y + 2.70 * t1
            # Ramp slab + outer concrete parapet wall + crisp red top rail (Cycle 4)
            q0 = sc.to_local(px0 - 2.4, ya, za); q1 = sc.to_local(px0 - 2.4, yb, zb)
            q2 = sc.to_local(px0 - 0.1, yb, zb); q3 = sc.to_local(px0 - 0.1, ya, za)
            add_horiz_quad(sc, q0, q1, q2, q3, "ks019_concrete_light", up=True)
            # Outer concrete parapet wall on west edge of ramp
            w_p0 = sc.to_local(px0 - 2.4, ya, za); w_p1 = sc.to_local(px0 - 2.4, yb, zb)
            w_p2 = sc.to_local(px0 - 2.4, yb + 0.82, zb); w_p3 = sc.to_local(px0 - 2.4, ya + 0.82, za)
            sc.mesh.add_quad_auto_uv(w_p0, w_p1, w_p2, w_p3, "ks019_concrete_light")
            sc.mesh.add_quad_auto_uv(w_p1, w_p0, w_p3, w_p2, "ks019_concrete_light")
            world_beam(sc, (px0 - 2.4, ya + 0.88, za), (px0 - 2.4, yb + 0.88, zb), 0.10, "ks019_steel_red_bright")
            # Ramp underside soffit beam
            world_beam(sc, (px0 - 1.2, ya - 0.26, za), (px0 - 1.2, yb - 0.26, zb), 0.14, "ks019_soffit_light")

    # Support columns reaching down into the cutting (grounded!)
    for ix, cx in enumerate(range(3160, 3235, 10)):
        for iz, cz in enumerate(range(-6632, -6488, 10)):
            pt = pick_clear_point(sc, [(cx, cz), (cx + 2.5, cz), (cx - 2.5, cz), (cx, cz + 2.5), (cx, cz - 2.5)], radius_pad=0.75, bbox=bbox)
            if pt is None:
                continue
            cx2, cz2 = pt
            gy_col = sc.ground_y(cx2, cz2)
            add_world_box(sc, cx2 - 0.28, cx2 + 0.28, cz2 - 0.28, cz2 + 0.28, gy_col - 1.5, base_deck + 10.65, "ks019_concrete_light")

    # Stair / elevator core towers with glazed curtain bays, red floor bands, louver roof screens & red caps
    for sx, sz in [(3162.0, -6620.0), (3162.0, -6515.0), (3195.0, -6545.0)]:
        gy_c = sc.ground_y(sx, sz)
        add_world_box(sc, sx - 2.8, sx + 2.8, sz - 3.2, sz + 3.2, gy_c - 1.5, base_deck + 13.0, "plaster_cream_de")
        add_world_box(sc, sx - 3.1, sx + 3.1, sz - 3.5, sz + 3.5, base_deck + 13.0, base_deck + 13.4, "ks019_steel_red_bright")
        # Glazed stair curtain wall strip with vertical mullions
        add_world_box(sc, sx - 2.3, sx + 2.3, sz - 2.7, sz - 2.5, base_deck + 1.0, base_deck + 12.2, "ks019_glass_blue")
        add_world_box(sc, sx - 2.3, sx + 2.3, sz + 2.5, sz + 2.7, base_deck + 1.0, base_deck + 12.2, "ks019_glass_blue")
        for mx in (sx - 2.3, sx - 0.8, sx + 0.8, sx + 2.3):
            add_world_box(sc, mx - 0.08, mx + 0.08, sz - 2.82, sz - 2.46, base_deck + 0.9, base_deck + 12.3, "ks019_steel_grey")
        for lv_y in levels:
            # Red accent floor bands & light slab edge on stair tower
            add_world_box(sc, sx - 2.9, sx + 2.9, sz - 3.3, sz + 3.3, lv_y + 0.55, lv_y + 0.82, "ks019_steel_red_bright")
        # Rooftop steel louver screen panel
        add_world_box(sc, sx - 2.4, sx + 2.4, sz - 2.8, sz - 2.66, base_deck + 12.5, base_deck + 14.6, "ks019_steel_grey")
        add_world_box(sc, sx - 2.4, sx + 2.4, sz + 2.66, sz + 2.8, base_deck + 12.5, base_deck + 14.6, "ks019_steel_grey")
        add_world_box(sc, sx - 2.6, sx + 2.6, sz - 3.0, sz + 3.0, base_deck + 14.6, base_deck + 14.85, "ks019_steel_red_bright")

    # Cycle 4: Blue/white "P PARKDECK" entrance pylon sign near west deck ramp
    pk_sign_mat = sc.mat_bank.make_shop_sign_tex("P  PARKDECK", bg_rgb=(18, 62, 148), fg_rgb=(252, 252, 252))
    def add_parkdeck_sign_panel(x0, x1, z_face, y0, y1, mat):
        l0 = sc.to_local(x0, y0, z_face); l1 = sc.to_local(x1, y0, z_face)
        l2 = sc.to_local(x1, y1, z_face); l3 = sc.to_local(x0, y1, z_face)
        idxs = [sc.mesh.add_vert(*p) for p in (l0, l1, l2, l3)]
        sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
    for ppx, ppz in [(3141.0, -6576.0), (3240.0, -6540.0)]:
        gy_pk = sc.ground_y(ppx, ppz)
        world_cyl(sc, ppx, ppz, gy_pk - 0.4, gy_pk + 3.4, 0.11, "ks019_steel_grey", segs=6)
        add_world_box(sc, ppx - 1.05, ppx + 1.05, ppz - 0.14, ppz + 0.14, gy_pk + 2.25, gy_pk + 3.55, "ks019_screen_sky")
        add_world_box(sc, ppx - 1.09, ppx + 1.09, ppz - 0.17, ppz + 0.17, gy_pk + 3.45, gy_pk + 3.62, "ks019_steel_red_bright")
        add_parkdeck_sign_panel(ppx - 0.95, ppx + 0.95, ppz - 0.155, gy_pk + 2.42, gy_pk + 3.38, pk_sign_mat)
        # Small white "P" header band above
        add_world_box(sc, ppx - 0.62, ppx + 0.62, ppz - 0.16, ppz - 0.14, gy_pk + 2.10, gy_pk + 2.24, "ks019_screen_white")

    sc.collision_boxes.append({
        "id": "parkdeck_hero", "kind": "structure",
        "cx": (px0 + px1) * 0.5, "cz": (pz0 + pz1) * 0.5,
        "length": px1 - px0, "width": pz1 - pz0, "yawDeg": 0.0,
        "baseY": base_deck, "height": 10.65,
        "footprint_xz": [[px0, pz0], [px1, pz0], [px1, pz1], [px0, pz1]],
    })

    # East non-hero matched LoD2 buildings
    idx = 0
    for b in east_blds:
        if b["id"] in PARK_SKIP or b["id"] in HERO_SKIP:
            continue
        add_fast_lod2_building(sc, b, bbox, idx=idx)
        idx += 1

    # Trees along Wilhelmshoeher Allee east & east verges (Cycle 4 verified lush street-edge rows)
    east_tree_specs = [
        ("linden", 3244.0, -6772.0, 0.90), ("oak", 3256.0, -6760.0, 0.93), ("linden", 3268.0, -6758.0, 0.94),
        ("linden", 3280.0, -6756.0, 0.92), ("oak", 3292.0, -6752.0, 0.94), ("linden", 3304.0, -6752.0, 0.93),
        ("linden", 3316.0, -6748.0, 0.92), ("oak", 3328.0, -6746.0, 0.90),
        ("linden", 3292.0, -6856.0, 0.95), ("oak", 3294.0, -6795.0, 0.90),
        ("linden", 3286.0, -6692.0, 0.88), ("oak", 3280.0, -6610.0, 0.85), ("linden", 3290.0, -6540.0, 0.90),
    ]
    add_curated_trees(sc, east_tree_specs, bbox=bbox)

    for hpts, hh in [
        ([(3286.0, -6680.0), (3284.0, -6650.0), (3280.0, -6624.0)], 1.10),
    ]:
        if not any(sc.is_asphalt(x, z) for x, z in hpts):
            sc.add_hedge(hpts, height=hh, width=0.85, style="privet_trimmed", seed=19)

    sc.add_lamp_row([(3210.0, -6830.0), (3210.0, -6800.0)], spacing=30.0, style="de_galv_led", height=8.2)

    # Cycle 4: East block tram signal & StVO signs
    add_tram_signal_pole(sc, 3244.0, -6772.0, yaw_deg=180.0)
    add_curated_stvo_signs(sc, [
        ("H", 3246.0, -6778.0, 60.0),
        ("Z274-30", 3260.0, -6786.0, 90.0),
        ("Z283", 3285.0, -6782.0, 120.0),
    ], bbox=bbox)

    return sc


# ==============================================================================
# BLOCK 3/4/5: WEST & SURROUNDING MATCHED LoD2 BLOCKS
# ==============================================================================
def build_standard_block(name, anchor_xz, radius, blds, gt, add_lamps=None, tree_spots=None, allee_tree_segments=None, extra_trees=None, extra_signs=None):
    bbox = gt["bbox"]
    sc = MapScene(
        name=name,
        tiles=gt["sector"]["tiles"],
        anchor_xz=anchor_xz,
        radius=radius,
    )
    register_wall_materials(sc)
    for i, b in enumerate(blds):
        add_fast_lod2_building(sc, b, bbox, idx=i)
    if add_lamps:
        sc.add_lamp_row(add_lamps, spacing=24.0, style="de_galv_led", height=8.2)
    placed = []
    if extra_trees:
        add_curated_trees(sc, extra_trees, bbox=bbox, placed_local=placed)
    if allee_tree_segments:
        for x0, x1, side in allee_tree_segments:
            add_allee_tree_row(sc, x0, x1, 11.0, side, bbox, z_offset=-1.5)
    if extra_signs:
        add_curated_stvo_signs(sc, extra_signs, bbox=bbox)
    if tree_spots:
        for tx, tz, sp, scs in tree_spots:
            pt = pick_clear_point(sc, [(tx, tz), (tx + 2.5, tz), (tx - 2.5, tz), (tx, tz + 2.5), (tx, tz - 2.5)], radius_pad=1.3, bbox=bbox)
            if pt is not None:
                sc.add_tree(pt, species=sp, scale=scs, yaw_deg=(tx * 13) % 360)
    return sc


def main():
    gt = kbk.load_sector_gt(SECTOR_ID)
    blds = gt["buildings"]

    hero_blds, east_blds, wsa_blds, wsb_blds, wn_blds = [], [], [], [], []
    for b in blds:
        cx, cz = b["cx"], b["cz"]
        if (3050.0 <= cx <= 3245.0 and -6895.0 <= cz <= -6580.0) or (2950.0 <= cx < 3050.0 and cz > -6790.0):
            hero_blds.append(b)
        elif cx >= 3050.0:
            east_blds.append(b)
        elif 2905.0 <= cx < 3050.0 and cz <= -6790.0:
            wsb_blds.append(b)
        elif cx < 2905.0 and cz <= -6790.0:
            wsa_blds.append(b)
        else:
            wn_blds.append(b)

    print(f"[{SECTOR_ID}] Partition: hero={len(hero_blds)} east={len(east_blds)} "
          f"wsa={len(wsa_blds)} wsb={len(wsb_blds)} wn={len(wn_blds)}")

    sc_hero = build_hero_block(gt, hero_blds)
    sc_east = build_parkdeck_east_block(gt, east_blds)
    sc_wsa = build_standard_block(
        "ks019_west_south_a", (2850.0, -6945.0), 165.0, wsa_blds, gt,
        add_lamps=[(2804.0, -6812.0), (2804.0, -6700.0)],
        tree_spots=[],
        allee_tree_segments=[(2756.0, 2904.0, -1)],
        extra_trees=[
            ("linden", 2822.0, -6785.5, 0.93), ("oak", 2834.0, -6785.5, 0.94),
            ("linden", 2872.0, -6788.5, 0.92), ("oak", 2884.0, -6786.5, 0.94), ("linden", 2896.0, -6786.5, 0.93),
            ("linden", 2812.0, -6786.0, 0.90), ("oak", 2935.0, -6900.0, 0.88),
        ],
        extra_signs=[
            ("Z283", 2830.0, -6821.0, 90.0),
            ("H", 2850.0, -6789.0, 60.0),
        ],
    )
    sc_wsb = build_standard_block(
        "ks019_west_south_b", (2975.0, -6945.0), 165.0, wsb_blds, gt,
        add_lamps=[(2986.0, -6886.0), (2986.0, -6850.0)],
        tree_spots=[],
        allee_tree_segments=[(2912.0, 3000.0, -1)],
        extra_trees=[
            ("linden", 2972.0, -6802.0, 0.94), ("oak", 2978.0, -6816.0, 0.92),
            ("linden", 2998.0, -6814.0, 0.93), ("oak", 3008.0, -6822.0, 0.90),
            ("linden", 2988.0, -6832.0, 0.88),
        ],
        extra_signs=[
            ("H", 2914.0, -6784.0, 75.0),
            ("Z283", 2918.0, -6814.0, 90.0),
            ("Z101", 2932.0, -6780.5, 95.0),
            ("Z274-30", 3000.0, -6816.0, 85.0),
        ],
    )
    sc_wn = build_standard_block(
        "ks019_west_north", (2900.0, -6635.0), 180.0, wn_blds, gt,
        add_lamps=[(2884.0, -6760.0), (2884.0, -6720.0)],
        tree_spots=[],
        allee_tree_segments=[(2754.0, 2984.0, +1)],
        extra_trees=[
            ("linden", 2920.0, -6786.0, 0.94), ("oak", 2930.0, -6785.5, 0.93),
            ("linden", 2940.0, -6784.5, 0.94), ("oak", 2950.0, -6784.0, 0.92),
            ("linden", 2970.0, -6782.5, 0.93), ("oak", 2980.0, -6782.0, 0.92),
            ("linden", 2908.0, -6796.0, 0.90), ("oak", 2924.0, -6794.0, 0.92),
            ("linden", 2940.0, -6794.0, 0.93), ("oak", 2956.0, -6792.0, 0.92),
            ("linden", 2972.0, -6792.0, 0.93),
            ("linden", 3052.0, -6682.0, 0.90),
        ],
        extra_signs=[
            ("H", 2900.0, -6796.0, 75.0),
            ("Z283", 2900.0, -6814.0, 90.0),
            ("Z274-30", 2930.0, -6795.0, 85.0),
            ("Z350", 2904.0, -6797.0, 100.0),
        ],
    )

    specs = [
        {"scene": sc_hero, "id": "ks019_ice_bahnhof_hero", "name": "KS-019 ICE-Bahnhof Wilhelmshoehe Hero", "glb": os.path.join(GLB_DIR, "ks019_ice_bahnhof_hero.glb")},
        {"scene": sc_east, "id": "ks019_parkdeck_east", "name": "KS-019 Parkdeck & Bundessozialgericht East", "glb": os.path.join(GLB_DIR, "ks019_parkdeck_east.glb")},
        {"scene": sc_wsa, "id": "ks019_west_south_a", "name": "KS-019 West South A", "glb": os.path.join(GLB_DIR, "ks019_west_south_a.glb")},
        {"scene": sc_wsb, "id": "ks019_west_south_b", "name": "KS-019 West South B", "glb": os.path.join(GLB_DIR, "ks019_west_south_b.glb")},
        {"scene": sc_wn, "id": "ks019_west_north", "name": "KS-019 West North", "glb": os.path.join(GLB_DIR, "ks019_west_north.glb")},
    ]

    for sp in specs:
        rep_path = sp["glb"].replace(".glb", "_report.json")
        print(f"[{SECTOR_ID}] Building {sp['id']} ...")
        ok, rep = sp["scene"].build_and_verify(sp["glb"], max_mib=3.45, out_manifest_json=rep_path, raise_on_fail=False)
        sp["report"] = rep
        print(f"[{SECTOR_ID}] {sp['id']}: ok={ok} size={rep.get('hard_gates', {}).get('size_mib')} MiB")

    res = kbk.register_sector_scenes(SECTOR_ID, specs, supersedes=gt["sector"]["existing_landmark_ids"])
    print(f"[{SECTOR_ID}] Registered: entries={len(res.get('entries', []))} ok={res.get('ok', 'done')}")


if __name__ == "__main__":
    main()
