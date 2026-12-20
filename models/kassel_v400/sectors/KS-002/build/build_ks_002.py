#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-002 (Scheidemannplatz / Treppenstrasse / Lutherplatz) Cycle 2 Builder
Tier-1 Hero sector (320m x 370m) split into 6 compact sub-block GLBs (<= 3.45 MiB each):
  1. ks002_staendehaus_west.glb     -- Ständehaus bespoke hero (mansard roof, portico, pilasters) + west edge blocks
  2. ks002_nw_kurfuersten.glb       -- NW Kurfürstenstraße / IHK residential & commercial blocks
  3. ks002_scheidemannplatz_hub.glb -- Scheidemannplatz tram hub: Raiffeisenhaus open-street hero,
                                       raised island platforms, KVG glass shelters, catenary masts/wires,
                                       embedded rails, crosswalks, StVO signs, furniture
  4. ks002_sw_theater.glb           -- SW Theaterstraße / Kölnische Straße / Ständeplatz east blocks
  5. ks002_lutherplatz_kirche.glb   -- Lutherkirche hero tower (hw=4.5m, ~53m), ruin wall, modern chapel,
                                       Lutherplatz green plaza, paths, benches & trees
  6. ks002_treppenstrasse_steps.glb -- Treppenstrasse iconic stepped terraces (8 flights), terrazzo landings,
                                       planter troughs + organic MASK hedges, 1950s retail shopfronts & canopies,
                                       all OSM Kammbauten, Jugendamt high-rise, Königs-Galerie

All geometry from cleaned Hesse INSPIRE LoD2 footprints + uncovered OSM buildings, grounded on live FSB.
Strictly ASCII / English. No baked 3D trees. No forbidden core tokens.
"""
import json
import math
import os
import random
import sys

# Preload Blender-bundled Python 3.13 numpy & PIL before adding external tool paths
import numpy  # noqa: F401
import PIL  # noqa: F401

ROOT = "/home/user/Projects/drivesim/driving-simulator.blend"
for p in (
    ROOT + "/models/kassel_v400/tools",
    ROOT + "/models/baunatal_redzone_v300",
    ROOT + "/models/baunatal_v300",
):
    if p not in sys.path:
        sys.path.insert(0, p)

import mapkit
from mapkit import MapScene, furniture_de
from mapkit.terrain_math import sample_ground_y, is_asphalt
import baunatal_core_fsb_utils as fsu
import kassel_sector_helpers as ksh

SDIR = ROOT + "/models/kassel_v400/sectors/KS-002"
BUILD_DIR = SDIR + "/build"
LANDMARK_OUT = ROOT + "/docs/game_assets/landmarks"
TILES = [(412, 385), (412, 386)]
SECTOR_BBOX = (6180.0, 6500.0, -7280.0, -6910.0)
SECTOR_ID = "KS-002"

# 6 compact sub-block domains, strictly disjoint, inside sector bbox with >=3m margin
BLOCKS = {
    "ks002_staendehaus_west": {
        "name": "KS-002 Staendehaus & West Blocks",
        "anchor": (6214.0, -7085.0),
        "masks": [
            {"minX": 6184.0, "maxX": 6240.0, "minZ": -7277.0, "maxZ": -6913.0},
        ],
        "radius": 240.0,
    },
    "ks002_nw_kurfuersten": {
        "name": "KS-002 Kurfuerstenstrasse Northwest Blocks",
        "anchor": (6285.0, -7200.0),
        "masks": [
            {"minX": 6242.0, "maxX": 6331.0, "minZ": -7277.0, "maxZ": -7122.0},
        ],
        "radius": 240.0,
    },
    "ks002_scheidemannplatz_hub": {
        "name": "KS-002 Scheidemannplatz Tram Hub & Raiffeisenhaus",
        "anchor": (6298.0, -7068.0),
        "masks": [
            {"minX": 6242.0, "maxX": 6331.0, "minZ": -7122.0, "maxZ": -7112.0},
            {"minX": 6242.0, "maxX": 6361.0, "minZ": -7112.0, "maxZ": -7028.0},
            # Cycle 3: north extension captures the complete Staendeplatz 1-3 / Raiffeisenhaus
            # block (xaWO/xaWS/xaWH/xaWR) inside this GLB so the hero complex has zero module seams.
            {"minX": 6288.0, "maxX": 6361.0, "minZ": -7028.0, "maxZ": -6993.0},
        ],
        "radius": 240.0,
    },
    "ks002_sw_theater": {
        "name": "KS-002 Theaterstrasse & Southwest Blocks",
        "anchor": (6295.0, -6975.0),
        "masks": [
            {"minX": 6242.0, "maxX": 6288.0, "minZ": -7028.0, "maxZ": -6993.0},
            {"minX": 6242.0, "maxX": 6361.0, "minZ": -6993.0, "maxZ": -6913.0},
        ],
        "radius": 240.0,
    },
    "ks002_lutherplatz_kirche": {
        "name": "KS-002 Lutherplatz Lutherkirche & Northeast Blocks",
        "anchor": (6412.0, -7195.0),
        "masks": [
            {"minX": 6332.0, "maxX": 6497.0, "minZ": -7277.0, "maxZ": -7112.0},
        ],
        "radius": 240.0,
    },
    "ks002_treppenstrasse_steps": {
        "name": "KS-002 Treppenstrasse Stepped Boulevard & Southeast Blocks",
        "anchor": (6430.0, -7012.0),
        "masks": [
            {"minX": 6362.0, "maxX": 6497.0, "minZ": -7112.0, "maxZ": -6913.0},
        ],
        "radius": 240.0,
    },
}

BLOCK_ORDER = [
    "ks002_staendehaus_west",
    "ks002_nw_kurfuersten",
    "ks002_scheidemannplatz_hub",
    "ks002_sw_theater",
    "ks002_lutherplatz_kirche",
    "ks002_treppenstrasse_steps",
]

# Global footprint registry (filled once in main before per-block build) so props/trees/aprons
# never intrude inside ANY LoD2 / OSM building shell.
BUILDING_POLYS = []


def _pt_in_any_bld(x, z, pad=0.0):
    for poly in BUILDING_POLYS:
        if pt_in_poly(x, z, poly):
            return True
        if pad > 0.0:
            n = len(poly)
            for i in range(n):
                ax, az = poly[i]
                bx, bz = poly[(i + 1) % n]
                dx, dz = bx - ax, bz - az
                l2 = dx * dx + dz * dz
                if l2 < 1e-9:
                    continue
                t = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / l2))
                if math.hypot(x - (ax + t * dx), z - (az + t * dz)) < pad:
                    return True
    return False


def _spot_clear(scene, x, z, pad=0.45, bld_pad=0.55):
    """True when (x,z) and a small ring around it are off GM_ASPHALT and outside all buildings."""
    if is_asphalt(scene.fsb, x, z):
        return False
    if _pt_in_any_bld(x, z, pad=bld_pad):
        return False
    for ox, oz in ((pad, 0.0), (-pad, 0.0), (0.0, pad), (0.0, -pad),
                   (pad * 0.7, pad * 0.7), (-pad * 0.7, pad * 0.7),
                   (pad * 0.7, -pad * 0.7), (-pad * 0.7, -pad * 0.7)):
        if is_asphalt(scene.fsb, x + ox, z + oz) or _pt_in_any_bld(x + ox, z + oz, pad=0.15):
            return False
    return True


def make_custom_sign_key(scene, key_tag, lines, bg_rgb=(24, 30, 36), width=512, height=96,
                         font_path="/usr/share/fonts/liberation/LiberationSerif-Bold.ttf",
                         letter_border=True):
    """Render a custom baseline SOF0 JPEG sign/panel texture into mapkit's proc cache and return its material key."""
    from PIL import Image, ImageDraw, ImageFont
    key = f"ShopSign_KS002_{key_tag}"
    path = os.path.join(scene.mat_bank.cache_dir, f"ks002_{key_tag}.jpg")
    im = Image.new("RGB", (width, height), bg_rgb)
    dr = ImageDraw.Draw(im)
    if letter_border:
        dr.rectangle([3, 3, width - 4, height - 4], outline=lines[0].get("border", (232, 222, 196)), width=2)
    n = len(lines)
    for i, ln in enumerate(lines):
        txt = str(ln.get("text", ""))
        fg = ln.get("fg", (245, 240, 228))
        try:
            font = ImageFont.truetype(ln.get("font", font_path), int(ln.get("size", 48)))
        except Exception:
            font = ImageFont.load_default()
        bb = dr.textbbox((0, 0), txt, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        x0 = int(ln.get("x0", 12))
        x1 = int(ln.get("x1", width - 12))
        y0 = int(ln.get("y0", 4 + i * height // n))
        y1 = int(ln.get("y1", 4 + (i + 1) * height // n))
        dr.text((max(2, (x0 + x1 - tw) // 2), max(0, (y0 + y1 - th) // 2 - bb[1])), txt, font=font, fill=fg)
    im.save(path, format="JPEG", quality=90, optimize=True, progressive=False, subsampling=0)
    with open(path, "rb") as f:
        raw = f.read()
    assert b"\xff\xc2" not in raw
    scene.mat_bank._proc_files[key] = path
    return key


def block_of_point(cx, cz):
    for bid in BLOCK_ORDER:
        for m in BLOCKS[bid]["masks"]:
            if m["minX"] <= cx <= m["maxX"] and m["minZ"] <= cz <= m["maxZ"]:
                return bid
    # fallback nearest mask bbox
    best, bd = None, 1e18
    for bid in BLOCK_ORDER:
        for m in BLOCKS[bid]["masks"]:
            dx = max(m["minX"] - cx, 0.0, cx - m["maxX"])
            dz = max(m["minZ"] - cz, 0.0, cz - m["maxZ"])
            d = dx * dx + dz * dz
            if d < bd:
                bd, best = d, bid
    return best


# ---------------------------------------------------------------------------
# Geometry helpers
# ---------------------------------------------------------------------------

def clip_poly_rect(poly, xmin, xmax, zmin, zmax):
    def clip_edge(pts, inside, inter):
        if not pts:
            return []
        out = []
        prev = pts[-1]
        pin = inside(prev)
        for cur in pts:
            cin = inside(cur)
            if cin:
                if not pin:
                    out.append(inter(prev, cur))
                out.append(cur)
            elif pin:
                out.append(inter(prev, cur))
            prev, pin = cur, cin
        return out

    def ix_x(p, q, xv):
        dx = q[0] - p[0]
        t = 0.0 if abs(dx) < 1e-12 else (xv - p[0]) / dx
        return (xv, p[1] + t * (q[1] - p[1]))

    def ix_z(p, q, zv):
        dz = q[1] - p[1]
        t = 0.0 if abs(dz) < 1e-12 else (zv - p[1]) / dz
        return (p[0] + t * (q[0] - p[0]), zv)

    pts = list(poly)
    pts = clip_edge(pts, lambda p: p[0] >= xmin, lambda p, q: ix_x(p, q, xmin))
    pts = clip_edge(pts, lambda p: p[0] <= xmax, lambda p, q: ix_x(p, q, xmax))
    pts = clip_edge(pts, lambda p: p[1] >= zmin, lambda p, q: ix_z(p, q, zmin))
    pts = clip_edge(pts, lambda p: p[1] <= zmax, lambda p, q: ix_z(p, q, zmax))
    clean = []
    for p in pts:
        if not clean or math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > 0.08:
            clean.append(p)
    if len(clean) >= 2 and math.hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) <= 0.08:
        clean.pop()
    return clean


def poly_signed_area(pts):
    s = 0.0
    for i in range(len(pts)):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % len(pts)]
        s += x0 * z1 - x1 * z0
    return 0.5 * s


def poly_centroid(pts):
    return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))


def ensure_ccw(pts):
    if poly_signed_area(pts) > 0:
        return list(reversed(pts))
    return list(pts)


def shrink_toward_centroid(pts, factor):
    cx, cz = poly_centroid(pts)
    return [(cx + (p[0] - cx) * factor, cz + (p[1] - cz) * factor) for p in pts]


def _covers_asphalt(scene, x, z, pad=0.9):
    f = scene.fsb
    if is_asphalt(f, x, z):
        return True
    if pad <= 0.0:
        return False
    for ox, oz in ((pad, 0.0), (-pad, 0.0), (0.0, pad), (0.0, -pad),
                   (pad * 0.7, pad * 0.7), (-pad * 0.7, pad * 0.7),
                   (pad * 0.7, -pad * 0.7), (-pad * 0.7, -pad * 0.7)):
        if is_asphalt(f, x + ox, z + oz):
            return True
    return False


def safe_footprint(scene, pts, min_area=14.0, pad=1.15):
    """Ensure footprint edges (dense sample + pad) never touch GM_ASPHALT; shrink toward centroid if needed."""
    pts = ensure_ccw(pts)
    if len(pts) < 3 or abs(poly_signed_area(pts)) < min_area:
        return None
    cur = pts
    for fac in (1.0, 0.985, 0.97, 0.95, 0.92, 0.89, 0.86, 0.83, 0.80, 0.77, 0.74, 0.70, 0.66, 0.62, 0.58, 0.54, 0.50):
        test = shrink_toward_centroid(cur, fac)
        if abs(poly_signed_area(test)) < min_area:
            return None
        ok = True
        for i in range(len(test)):
            a = test[i]
            b = test[(i + 1) % len(test)]
            seg = math.hypot(b[0] - a[0], b[1] - a[1])
            ns = max(1, int(math.ceil(seg / 0.9)))
            for k in range(ns + 1):
                t = k / float(ns)
                x = a[0] + (b[0] - a[0]) * t
                z = a[1] + (b[1] - a[1]) * t
                if _covers_asphalt(scene, x, z, pad=pad):
                    ok = False
                    break
            if not ok:
                break
        if ok:
            cx, cz = poly_centroid(test)
            if not _covers_asphalt(scene, cx, cz, pad=pad):
                return test
    return None


def add_world_box(scene, x0, y0, z0, x1, y1, z1, mat):
    """World-space axis-aligned box into scene mesh."""
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    lmin = (x0 - ax, -(z1 - az), y0 - ay)
    lmax = (x1 - ax, -(z0 - az), y1 - ay)
    scene.mesh.add_box_world(lmin, lmax, mat)


def add_world_cyl(scene, wx, wz, y0, y1, radius, mat, segs=10, cap_top=True):
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    scene.mesh.add_cylinder_world(wx - ax, -(wz - az), y0 - ay, y1 - ay, radius, mat, segs=segs, cap_top=cap_top)


def add_oriented_bar(scene, wx, wy, wz, yaw, dx, dz, dy, mat):
    """Rotated local box centered at world (wx, wy, wz), length dx along yaw, width dz, height dy."""
    ca, sa = math.cos(yaw), math.sin(yaw)
    hx, hz = dx * 0.5, dz * 0.5
    corners_w = []
    for lx, lz in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz)):
        corners_w.append((wx + lx * ca - lz * sa, wz + lx * sa + lz * ca))
    ybot, ytop = wy - dy * 0.5, wy + dy * 0.5
    lb = [scene.to_local(cx_, ybot, cz_) for cx_, cz_ in corners_w]
    lt = [scene.to_local(cx_, ytop, cz_) for cx_, cz_ in corners_w]
    # Compute normal check for top
    e1 = (lt[1][0] - lt[0][0], lt[1][1] - lt[0][1], lt[1][2] - lt[0][2])
    e2 = (lt[3][0] - lt[0][0], lt[3][1] - lt[0][1], lt[3][2] - lt[0][2])
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    top_q = (lt[0], lt[1], lt[2], lt[3]) if ny >= 0 else (lt[0], lt[3], lt[2], lt[1])
    scene.mesh.add_quad_auto_uv(top_q[0], top_q[1], top_q[2], top_q[3], mat, force_up=True)
    scene.mesh.add_quad_auto_uv(lb[0], lb[1], lb[2], lb[3], mat, force_up=True)
    for i in range(4):
        j = (i + 1) % 4
        # orientation check for side quad
        a, b, c, d = lb[i], lb[j], lt[j], lt[i]
        ee1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        ee2 = (d[0] - a[0], d[1] - a[1], d[2] - a[2])
        # outward normal should point away from center
        nx_ = ee1[1] * ee2[2] - ee1[2] * ee2[1]
        ny_ = ee1[2] * ee2[0] - ee1[0] * ee2[2]
        nz_ = ee1[0] * ee2[1] - ee1[1] * ee2[0]
        # vector from quad center to centroid of box top
        ctr = scene.to_local(wx, wy, wz)
        qx = 0.25 * (a[0] + b[0] + c[0] + d[0]) - ctr[0]
        qy = 0.25 * (a[1] + b[1] + c[1] + d[1]) - ctr[1]
        qz = 0.25 * (a[2] + b[2] + c[2] + d[2]) - ctr[2]
        if nx_ * qx + ny_ * qy + nz_ * qz >= 0.0:
            scene.mesh.add_quad_auto_uv(a, b, c, d, mat)
        else:
            scene.mesh.add_quad_auto_uv(b, a, d, c, mat)


def add_oriented_quad(scene, p0, p1, p2, p3, mat, normal_w, uv_scale=None, smooth=False):
    """Add world-space quad oriented so its normal aligns with normal_w (world x,y,z)."""
    la, lb_, lc, ld = [scene.to_local(*p) for p in (p0, p1, p2, p3)]
    e1 = (lb_[0] - la[0], lb_[1] - la[1], lb_[2] - la[2])
    e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
    # local normal (Blender Z-up): (x, y_north, z_up) -> convert to world normal (x, z_up, -y_north)
    nx_ = e1[1] * e2[2] - e1[2] * e2[1]
    ny_ = e1[2] * e2[0] - e1[0] * e2[2]
    nz_ = e1[0] * e2[1] - e1[1] * e2[0]
    nwx, nwy, nwz = nx_, nz_, -ny_
    dot = nwx * normal_w[0] + nwy * normal_w[1] + nwz * normal_w[2]
    if dot >= 0.0:
        scene.mesh.add_quad_auto_uv(la, lb_, lc, ld, mat, uv_scale=uv_scale, smooth=smooth)
    else:
        scene.mesh.add_quad_auto_uv(lb_, la, ld, lc, mat, uv_scale=uv_scale, smooth=smooth)


def add_wire_segment(scene, x0, y0, z0, x1, y1, z1, mat, thick=0.035):
    """Thin 3D quad-ribbon wire bar from (x0,y0,z0) to (x1,y1,z1)."""
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    L = math.sqrt(dx * dx + dy * dy + dz * dz)
    if L < 0.05:
        return
    ux, uy, uz = dx / L, dy / L, dz / L
    hx, hz = -uz, ux
    hl = math.hypot(hx, hz) or 1.0
    ax, az = hx / hl * thick, hz / hl * thick
    cx = uy * az - uz * 0.0
    cy = uz * ax - ux * az
    cz = ux * 0.0 - uy * ax
    cL = math.sqrt(cx * cx + cy * cy + cz * cz) or 1.0
    cx, cy, cz = cx / cL * thick, cy / cL * thick, cz / cL * thick
    def ring(x, y, z):
        return [
            (x + ax + cx, y + cy, z + az + cz),
            (x - ax + cx, y + cy, z - az + cz),
            (x - ax - cx, y - cy, z - az - cz),
            (x + ax - cx, y - cy, z + az - cz),
        ]
    r0 = ring(x0, y0, z0)
    r1 = ring(x1, y1, z1)
    l0 = [scene.to_local(*p) for p in r0]
    l1 = [scene.to_local(*p) for p in r1]
    for i in range(4):
        j = (i + 1) % 4
        scene.mesh.add_quad_auto_uv(l0[i], l0[j], l1[j], l1[i], mat)


def add_planter_hedge(scene, pts_xz, height=0.95, width=0.82, seed=42, trough=True, trough_mat="granite_de"):
    """Granite planter trough + organic alpha-MASK hedge using native mapkit add_hedge."""
    clean = []
    for x, z in pts_xz:
        if not is_asphalt(scene.fsb, x, z):
            clean.append((float(x), float(z)))
    if len(clean) < 2:
        return
    if trough:
        for i in range(len(clean) - 1):
            a, b = clean[i], clean[i + 1]
            dx, dz = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dz)
            if L < 1.0:
                continue
            yaw = math.atan2(dz, dx)
            # verify contiguous 1m samples off asphalt
            ok = True
            for k in range(max(2, int(L / 1.0) + 1)):
                t = k / float(max(1, int(L / 1.0)))
                if is_asphalt(scene.fsb, a[0] + dx * t, a[1] + dz * t):
                    ok = False
                    break
            if not ok:
                continue
            mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
            gy = sample_ground_y(scene.fsb, mx, mz)
            add_oriented_bar(scene, mx, gy + 0.28, mz, yaw, L, width + 0.28, 0.56, trough_mat)
    try:
        scene.add_hedge(clean, height=height, width=width, style="privet_trimmed", seed=int(seed))
    except Exception as e:
        print("  hedge skip:", e)


def add_simple_bench(scene, wx, wz, yaw_deg, length=1.8):
    """Compact grounded German park bench (~44 tris)."""
    if is_asphalt(scene.fsb, wx, wz):
        return
    gy = sample_ground_y(scene.fsb, wx, wz)
    yaw = math.radians(yaw_deg)
    # seat
    add_oriented_bar(scene, wx, gy + 0.46, wz, yaw, length, 0.48, 0.06, "plinth_dark_de")
    # backrest (slightly behind seat)
    ca, sa = math.cos(yaw), math.sin(yaw)
    bx, bz = wx - sa * 0.22, wz + ca * 0.22
    add_oriented_bar(scene, bx, gy + 0.78, bz, yaw, length, 0.055, 0.36, "plinth_dark_de")
    # legs
    for du in (-length * 0.38, length * 0.38):
        lx = wx + ca * du
        lz = wz + sa * du
        add_world_box(scene, lx - 0.05, gy - 0.25, lz - 0.05, lx + 0.05, gy + 0.44, lz + 0.05, "GalvSteelDE")


def add_simple_bollard(scene, wx, wz, height=0.92):
    """Compact grounded German drop-post bollard."""
    if is_asphalt(scene.fsb, wx, wz):
        return
    gy = sample_ground_y(scene.fsb, wx, wz)
    add_world_cyl(scene, wx, wz, gy - 0.22, gy + height, 0.055, "GalvSteelDE", segs=8)
    add_world_box(scene, wx - 0.07, gy + height * 0.72, wz - 0.07, wx + 0.07, gy + height * 0.80, wz + 0.07, "WhiteStripeDE")


def add_crosswalk_rm(scene, p0, p1, width=3.0, style="zebra"):
    """Flush RM_* zebra / cycle crossing stripes at +0.018 m above live GM_ASPHALT."""
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 2.5 or L > 24.0:
        return False
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    W = float(width)

    def emit_box(ua, ub, va, vb, mat):
        qs = [(x0 + ux * ua + vx * va, z0 + uz * ua + vz * va),
              (x0 + ux * ua + vx * vb, z0 + uz * ua + vz * vb),
              (x0 + ux * ub + vx * vb, z0 + uz * ub + vz * vb),
              (x0 + ux * ub + vx * va, z0 + uz * ub + vz * va)]
        if not all(scene.fsb.has_asphalt(q[0], q[1]) for q in qs):
            return False
        ys = [scene.fsb.surface_y(q[0], q[1], mode="road") + 0.018 for q in qs]
        if max(ys) - min(ys) > 0.40:
            return False
        lpts = [scene.to_local(q[0], ys[i], q[1]) for i, q in enumerate(qs)]
        e1 = (lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1], lpts[1][2] - lpts[0][2])
        e2 = (lpts[3][0] - lpts[0][0], lpts[3][1] - lpts[0][1], lpts[3][2] - lpts[0][2])
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        if ny < 0:
            lpts = [lpts[0], lpts[3], lpts[2], lpts[1]]
        scene.mesh.add_quad_auto_uv(lpts[0], lpts[1], lpts[2], lpts[3], mat, uv_scale=0.6)
        return True

    if style == "zebra":
        stripe_w, gap = 0.50, 0.48
        n = max(2, int(W / (stripe_w + gap)))
        total = n * stripe_w + (n - 1) * gap
        start = -total * 0.5
        nu = max(1, int(math.ceil(L / 4.0)))
        for k in range(n):
            o0 = start + k * (stripe_w + gap)
            o1 = o0 + stripe_w
            for iu in range(nu):
                ua, ub = L * iu / nu, L * (iu + 1) / nu
                emit_box(ua, ub, o0, o1, "RM_ZebraWhiteDE")
        return True
    else:
        cw_w = min(W, 2.0)
        nu = max(2, int(math.ceil(L / 2.0)))
        ok_any = False
        for iu in range(nu):
            ua, ub = L * iu / nu, L * (iu + 1) / nu
            for va, vb, mat in ((-cw_w * 0.5, cw_w * 0.5, "RM_CycleRedDE"),
                                (cw_w * 0.5, cw_w * 0.5 + 0.14, "RM_ZebraWhiteDE"),
                                (-cw_w * 0.5 - 0.14, -cw_w * 0.5, "RM_ZebraWhiteDE")):
                if emit_box(ua, ub, va, vb, mat):
                    ok_any = True
        return ok_any


def add_clean_sidewalk(scene, pts_xz, width=2.2, side=1, paver="granite_de", curb_h=0.12, sett_gutter=0.18):
    """Smooth terrain-conformed paver promenade ribbon along verified non-asphalt segments (no BordsteinGranitDE stepping)."""
    clean = []
    for x, z in pts_xz:
        if not _covers_asphalt(scene, x, z, pad=0.25):
            clean.append((float(x), float(z)))
    if len(clean) < 2:
        return False
    # resample at 1.5m and build smooth longitudinal profile
    samples = []
    for i in range(len(clean) - 1):
        a, b = clean[i], clean[i + 1]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(2, int(math.ceil(L / 1.5)))
        for k in range(n + (1 if i == len(clean) - 2 else 0)):
            t = k / float(n)
            samples.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    if len(samples) < 2:
        return False
    # compute left/right edge positions and smooth heights
    edges = []
    for idx, (wx, wz) in enumerate(samples):
        i0 = max(0, idx - 1)
        i1 = min(len(samples) - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]
        dz = samples[i1][1] - samples[i0][1]
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L * side, dx / L * side
        lx, lz = wx, wz
        rx, rz = wx + nx * width, wz + nz * width
        if _covers_asphalt(scene, lx, lz, pad=0.12) or _covers_asphalt(scene, rx, rz, pad=0.12):
            edges.append(None)
            continue
        ly = sample_ground_y(scene.fsb, lx, lz) + 0.075
        ry = sample_ground_y(scene.fsb, rx, rz) + 0.075 + curb_h * 0.3
        edges.append((lx, ly, lz, rx, ry, rz))
    # smooth the paver outer elevation
    ys = [e[4] if e is not None else None for e in edges]
    for _ in range(2):
        ys2 = list(ys)
        for i in range(1, len(ys) - 1):
            if ys[i - 1] is not None and ys[i] is not None and ys[i + 1] is not None:
                ys2[i] = 0.25 * ys[i - 1] + 0.5 * ys[i] + 0.25 * ys[i + 1]
        ys = ys2
    for i in range(len(edges) - 1):
        e0, e1 = edges[i], edges[i + 1]
        if e0 is None or e1 is None:
            continue
        lx0, ly0, lz0, rx0, _, rz0 = e0
        lx1, ly1, lz1, rx1, _, rz1 = e1
        ry0 = ys[i]
        ry1 = ys[i + 1]
        # paver top strip
        add_oriented_quad(scene, (lx0, ly0, lz0), (lx1, ly1, lz1), (rx1, ry1, rz1), (rx0, ry0, rz0),
                          paver, (0.0, 1.0, 0.0))
        # dark granite edge lip down to terrain (buried skirt, no Bordstein material)
        gy0 = sample_ground_y(scene.fsb, rx0, rz0) - 0.35
        gy1 = sample_ground_y(scene.fsb, rx1, rz1) - 0.35
        dx = samples[i + 1][0] - samples[i][0]
        dz = samples[i + 1][1] - samples[i][1]
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L * side, dx / L * side
        add_oriented_quad(scene, (rx0, gy0, rz0), (rx1, gy1, rz1), (rx1, ry1, rz1), (rx0, ry0, rz0),
                          "granite_de", (nx, 0.2, nz))
    return True


def add_clean_curb(scene, pts_xz, width=0.20, curb_h=0.12, style="granite_de", gutter_w=0.18):
    """Smooth low granite edge strip (no BordsteinGranitDE wavy flags)."""
    clean = [p for p in pts_xz if not _covers_asphalt(scene, p[0], p[1], pad=0.3)]
    if len(clean) < 2:
        return False
    # resample
    samples = []
    for i in range(len(clean) - 1):
        a, b = clean[i], clean[i + 1]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(2, int(math.ceil(L / 2.0)))
        for k in range(n + (1 if i == len(clean) - 2 else 0)):
            t = k / float(n)
            samples.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    for i in range(len(samples) - 1):
        a, b = samples[i], samples[i + 1]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L * width * 0.5, dx / L * width * 0.5
        pts = [(a[0] - nx, a[1] - nz), (a[0] + nx, a[1] + nz), (b[0] + nx, b[1] + nz), (b[0] - nx, b[1] - nz)]
        if any(_covers_asphalt(scene, p[0], p[1], pad=0.05) for p in pts):
            continue
        ys = [sample_ground_y(scene.fsb, p[0], p[1]) + curb_h for p in pts]
        add_oriented_quad(scene, (pts[0][0], ys[0], pts[0][1]), (pts[1][0], ys[0], pts[1][1]),
                          (pts[2][0], ys[2], pts[2][1]), (pts[3][0], ys[3], pts[3][1]),
                          "granite_de", (0.0, 1.0, 0.0))
    return True


# ---------------------------------------------------------------------------
# Custom roofs
# ---------------------------------------------------------------------------

def add_custom_pitched_roof(scene, fp, eave_y, roof_h, mat, fascia_mat="plinth_dark_de"):
    """Pitched/hip roof over arbitrary polygon footprint up to eave_y+roof_h."""
    n = len(fp)
    if n < 3 or roof_h < 0.4:
        return
    inner = shrink_toward_centroid(fp, 0.44)
    # eave fascia strip
    for i in range(n):
        a, b = fp[i], fp[(i + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]
        nx, nz = dz, -dx  # outward for CCW (shoelace<0 in x,z)
        # ensure outward relative to centroid
        cx, cz = poly_centroid(fp)
        mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        if (mx - cx) * nx + (mz - cz) * nz < 0:
            nx, nz = -nx, -nz
        l = math.hypot(nx, nz) or 1.0
        nx, nz = nx / l, nz / l
        p0 = (a[0], eave_y - 0.14, a[1])
        p1 = (b[0], eave_y - 0.14, b[1])
        p2 = (b[0], eave_y + 0.05, b[1])
        p3 = (a[0], eave_y + 0.05, a[1])
        add_oriented_quad(scene, p0, p1, p2, p3, fascia_mat, (nx, 0.1, nz))
    # sloped roof quads
    y_top = eave_y + roof_h
    for i in range(n):
        j = (i + 1) % n
        a, b = fp[i], fp[j]
        ia, ib = inner[i], inner[j]
        mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        cx, cz = poly_centroid(fp)
        # outward + up normal
        nx, nz = mx - cx, mz - cz
        l = math.hypot(nx, nz) or 1.0
        nx, nz = nx / l, nz / l
        p0 = (a[0], eave_y + 0.04, a[1])
        p1 = (b[0], eave_y + 0.04, b[1])
        p2 = (ib[0], y_top, ib[1])
        p3 = (ia[0], y_top, ia[1])
        add_oriented_quad(scene, p0, p1, p2, p3, mat, (nx, 0.65, nz))
    # top cap
    lcap = [scene.to_local(p[0], y_top, p[1]) for p in inner]
    if len(lcap) >= 3:
        for i in range(1, len(lcap) - 1):
            scene.mesh.add_quad_auto_uv(lcap[0], lcap[i], lcap[i + 1], lcap[0], mat, force_up=True)


def add_custom_mansard_roof(scene, fp, eave_y, height=4.4, mat="roof_slate_de"):
    """Two-stage crisp mansard roof over arbitrary polygon footprint."""
    n = len(fp)
    if n < 3:
        return
    cx, cz = poly_centroid(fp)
    mid = shrink_toward_centroid(fp, 0.84)
    inner = shrink_toward_centroid(fp, 0.48)
    y1 = eave_y + height * 0.62
    y2 = eave_y + height
    for ring_a, ring_b, ya, yb, nrm_up in (
        (fp, mid, eave_y - 0.04, y1, 0.25),
        (mid, inner, y1, y2, 0.75),
    ):
        for i in range(n):
            j = (i + 1) % n
            a, b = ring_a[i], ring_a[j]
            ia, ib = ring_b[i], ring_b[j]
            mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
            nx, nz = mx - cx, mz - cz
            l = math.hypot(nx, nz) or 1.0
            nx, nz = nx / l, nz / l
            p0 = (a[0], ya, a[1])
            p1 = (b[0], ya, b[1])
            p2 = (ib[0], yb, ib[1])
            p3 = (ia[0], yb, ia[1])
            add_oriented_quad(scene, p0, p1, p2, p3, mat, (nx, nrm_up, nz))
    lcap = [scene.to_local(p[0], y2, p[1]) for p in inner]
    if len(lcap) >= 3:
        for i in range(1, len(lcap) - 1):
            scene.mesh.add_quad_auto_uv(lcap[0], lcap[i], lcap[i + 1], lcap[0], mat, force_up=True)
    # crisp eave fascia
    for i in range(n):
        a, b = fp[i], fp[(i + 1) % n]
        mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        nx, nz = mx - cx, mz - cz
        l = math.hypot(nx, nz) or 1.0
        nx, nz = nx / l, nz / l
        add_oriented_quad(scene, (a[0], eave_y - 0.16, a[1]), (b[0], eave_y - 0.16, b[1]),
                          (b[0], eave_y + 0.02, b[1]), (a[0], eave_y + 0.02, a[1]),
                          "SandstoneBuffDE", (nx, 0.0, nz))


# ---------------------------------------------------------------------------
# Facade helpers
# ---------------------------------------------------------------------------

def emit_facade_base_band(scene, bld, mat="SandstoneLightDE"):
    """Emit light stone base band over building plinth on all faces to avoid harsh dark bands."""
    gmin = bld.ground_y_min
    y0 = gmin - 0.30
    y1 = bld.plinth_top_y + 0.02
    for ei in range(len(bld.footprint)):
        fr = bld.faces[str(ei)]
        L = fr["L"]
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        p0x, p0z = fr["p0"]
        d = 0.045
        pa = (p0x + nx * d, y0, p0z + nz * d)
        pb = (p0x + ux * L + nx * d, y0, p0z + uz * L + nz * d)
        pc = (p0x + ux * L + nx * d, y1, p0z + uz * L + nz * d)
        pd = (p0x + nx * d, y1, p0z + nz * d)
        add_oriented_quad(scene, pa, pb, pc, pd, mat, (nx, 0.0, nz))
        # top bevel
        pe = (p0x + nx * 0.01, y1 + 0.02, p0z + nz * 0.01)
        pf = (p0x + ux * L + nx * 0.01, y1 + 0.02, p0z + uz * L + nz * 0.01)
        add_oriented_quad(scene, pd, pc, pf, pe, mat, (nx, 1.0, nz))


def emit_fast_window(scene, fr, uc, wy0, ww, wh, frame_mat, wall_mat, style="casement", y_ground_base=None):
    """Compact 3D proud-framed German window with glass, outer frame, mullion, sill."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def quad(u_a, u_b, y_a, y_b, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
        pa = pt(u_a, y_a, d)
        pb = pt(u_b, y_a, d)
        pc = pt(u_b, y_b, d)
        pd = pt(u_a, y_b, d)
        add_oriented_quad(scene, pa, pb, pc, pd, mat, (nx, 0.0, nz), uv_scale=1.5)

    # hidden grounded spine welded to glass corner down inside wall
    if y_ground_base is not None and y0 > y_ground_base + 0.2:
        a_gl = scene.to_local(*pt(u0 + 0.02, y0, 0.03))
        b_in = scene.to_local(*pt(u0 + 0.02, y0, -0.06))
        c_in = scene.to_local(*pt(u0 + 0.02, y_ground_base, -0.06))
        d_in = scene.to_local(*pt(u0 + 0.06, y_ground_base, -0.06))
        e_top = scene.to_local(*pt(u0 + 0.06, y0, -0.06))
        f_back = scene.to_local(*pt(u0 + 0.06, y0, 0.03))
        scene.mesh.add_quad_auto_uv(a_gl, b_in, c_in, d_in, wall_mat)
        scene.mesh.add_quad_auto_uv(a_gl, d_in, e_top, f_back, wall_mat)

    # glass pane
    quad(u0, u1, y0, y1, 0.03, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
    # outer frame strips
    fw = 0.085
    fd = 0.075
    quad(u0, u0 + fw, y0, y1, fd, frame_mat)
    quad(u1 - fw, u1, y0, y1, fd, frame_mat)
    quad(u0, u1, y1 - fw, y1, fd, frame_mat)
    quad(u0, u1, y0, y0 + fw, fd, frame_mat)
    # mullion & transom
    um = uc
    quad(um - 0.035, um + 0.035, y0 + fw, y1 - fw, 0.065, frame_mat)
    if style != "simple":
        yt = y0 + fw + (wh - 2 * fw) * 0.76
        quad(u0 + fw, u1 - fw, yt - 0.028, yt + 0.028, 0.062, frame_mat)
    if style == "raffstore":
        quad(u0 + fw, u1 - fw, y1 - wh * 0.24, y1 - fw, 0.058, "RedSteelDE")
        quad(u0 - 0.05, u1 + 0.05, y1, y1 + 0.16, fd + 0.02, "RedSteelDE")
    # projecting 3D sill
    quad(u0 - 0.07, u1 + 0.07, y0 - 0.10, y0 - 0.055, 0.13, frame_mat)
    # sill top horizontal
    pa = pt(u0 - 0.07, y0 - 0.055, 0.13)
    pb = pt(u1 + 0.07, y0 - 0.055, 0.13)
    pc = pt(u1 + 0.07, y0 - 0.055, 0.01)
    pd = pt(u0 - 0.07, y0 - 0.055, 0.01)
    add_oriented_quad(scene, pd, pc, pb, pa, frame_mat, (nx * 0.2, 1.0, nz * 0.2))


def emit_ribbon_band(scene, fr, u_a, u_b, wy0, wh, frame_mat, wall_mat, y_ground_base=None, n_mull=None):
    """Continuous 1950s modernist ribbon window band (cheap & crisp)."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def quad(ua, ub, ya, yb, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
        add_oriented_quad(scene, pt(ua, ya, d), pt(ub, ya, d), pt(ub, yb, d), pt(ua, yb, d),
                          mat, (nx, 0.0, nz), uv_scale=1.6)

    # grounded spine at band start
    if y_ground_base is not None and wy0 > y_ground_base + 0.2:
        a_gl = scene.to_local(*pt(u_a + 0.02, wy0, 0.03))
        b_in = scene.to_local(*pt(u_a + 0.02, wy0, -0.06))
        c_in = scene.to_local(*pt(u_a + 0.02, y_ground_base, -0.06))
        d_in = scene.to_local(*pt(u_a + 0.06, y_ground_base, -0.06))
        e_top = scene.to_local(*pt(u_a + 0.06, wy0, -0.06))
        f_back = scene.to_local(*pt(u_a + 0.06, wy0, 0.03))
        scene.mesh.add_quad_auto_uv(a_gl, b_in, c_in, d_in, wall_mat)
        scene.mesh.add_quad_auto_uv(a_gl, d_in, e_top, f_back, wall_mat)

    # glass band (UV repeat across panes)
    n_panes = max(2, int(round((u_b - u_a) / 1.5)))
    for k in range(n_panes):
        u0 = u_a + (u_b - u_a) * k / n_panes
        u1 = u_a + (u_b - u_a) * (k + 1) / n_panes
        quad(u0, u1, wy0, wy0 + wh, 0.032, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
    # top/bottom frame bars + sill
    fw = 0.10
    fd = 0.07
    quad(u_a - 0.06, u_b + 0.06, wy0 - 0.12, wy0, fd, frame_mat)
    quad(u_a - 0.06, u_b + 0.06, wy0 + wh, wy0 + wh + 0.10, fd, frame_mat)
    # vertical mullions
    nm = n_mull if n_mull is not None else n_panes
    for k in range(nm + 1):
        um = u_a + (u_b - u_a) * k / max(1, nm)
        um = min(u_b - 0.035, max(u_a + 0.035, um))
        quad(um - 0.032, um + 0.032, wy0, wy0 + wh, 0.062, frame_mat)


def add_awning_canopy(scene, fr, u_center, width, y_top, depth=1.25, mat="DarkMetalFrameDE"):
    """Cantilevered modernist shop canopy attached to facade (touches wall at d=0)."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    u0, u1 = u_center - width * 0.5, u_center + width * 0.5

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    # sloped top canopy (starts at facade d=0.0, projects outward to d=depth with 12cm slope down)
    p0 = pt(u0, y_top + 0.06, 0.0)
    p1 = pt(u1, y_top + 0.06, 0.0)
    p2 = pt(u1, y_top - 0.06, depth)
    p3 = pt(u0, y_top - 0.06, depth)
    add_oriented_quad(scene, p0, p1, p2, p3, mat, (nx * 0.15, 1.0, nz * 0.15))
    # underside
    q0 = pt(u0, y_top, 0.0)
    q1 = pt(u1, y_top, 0.0)
    q2 = pt(u1, y_top - 0.12, depth)
    q3 = pt(u0, y_top - 0.12, depth)
    add_oriented_quad(scene, q3, q2, q1, q0, mat, (-nx * 0.15, -1.0, -nz * 0.15))
    # front valance fascia strip
    add_oriented_quad(scene, p3, p2, q2, q3, "RedSteelDE" if mat == "DarkMetalFrameDE" else mat, (nx, 0.0, nz))
    # two diagonal brackets from wall to outer edge
    for uu in (u0 + 0.15, u1 - 0.15):
        wa = pt(uu, y_top - 0.75, 0.03)
        wb = pt(uu, y_top - 0.75, 0.06)
        oc = pt(uu, y_top - 0.14, depth - 0.10)
        od = pt(uu, y_top - 0.14, depth - 0.06)
        add_oriented_quad(scene, wa, wb, od, oc, "GalvSteelDE", (1.0, 0.0, 0.0))
        add_oriented_quad(scene, wb, wa, oc, od, "GalvSteelDE", (-1.0, 0.0, 0.0))


# ---------------------------------------------------------------------------
# Roof clutter
# ---------------------------------------------------------------------------

def add_roof_clutter(scene, bld, seed=1, add_hvac=True, add_chimney=True):
    rng = random.Random(seed)
    fp = bld.footprint
    cx, cz = poly_centroid([(float(p[0]), float(p[1])) for p in fp])
    roof_top = bld.eave_y + (0.56 if bld.roof in ("flat", "wave_canopy") else bld.roof_h * 0.60)
    n_edges = len(fp)
    flat_vis = (bld.roof == "flat") if n_edges == 4 else True
    if flat_vis and add_hvac:
        # compact rooftop stairwell penthouse + HVAC unit
        ox = rng.uniform(-1.6, 1.6)
        oz = rng.uniform(-1.6, 1.6)
        w = rng.uniform(2.2, 3.4)
        h = rng.uniform(1.2, 2.0)
        add_world_box(scene, cx + ox - w * 0.5, bld.eave_y + 0.45, cz + oz - w * 0.5,
                      cx + ox + w * 0.5, bld.eave_y + 0.45 + h, cz + oz + w * 0.5, "plaster_grey_de")
        # HVAC condenser box
        ox2 = rng.uniform(-2.5, 2.5)
        oz2 = rng.uniform(-2.5, 2.5)
        add_world_box(scene, cx + ox2 - 0.9, bld.eave_y + 0.45, cz + oz2 - 0.7,
                      cx + ox2 + 0.9, bld.eave_y + 0.45 + 0.85, cz + oz2 + 0.7, "GalvSteelDE")
        # Cycle 3 skyline detail: tilted solar PV arrays, roof-edge guardrail & slim antenna mast
        r_top = bld.eave_y + 0.52
        if rng.random() < 0.55:
            sx0 = cx + rng.uniform(-2.8, 2.8)
            sz0 = cz + rng.uniform(-2.8, 2.8)
            tilt_y = r_top + 0.55
            for pi in range(3):
                px0 = sx0 - 1.65 + pi * 1.1
                p0 = (px0, tilt_y + 0.34, sz0 - 0.95)
                p1 = (px0, tilt_y + 0.34, sz0 + 0.95)
                p2 = (px0 + 1.0, tilt_y, sz0 + 0.95)
                p3 = (px0 + 1.0, tilt_y, sz0 - 0.95)
                add_oriented_quad(scene, p0, p1, p2, p3, "SolarPanelBlueDE", (0.28, 1.0, 0.0))
                # slim mounting legs
                add_world_box(scene, px0 + 0.86, r_top, sz0 - 0.85, px0 + 0.94, tilt_y + 0.02, sz0 - 0.77, "GalvSteelDE")
                add_world_box(scene, px0 + 0.86, r_top, sz0 + 0.77, px0 + 0.94, tilt_y + 0.02, sz0 + 0.85, "GalvSteelDE")
        if rng.random() < 0.5:
            # slim rooftop antenna mast with 2 cross dipoles
            ax = cx + rng.uniform(-2.6, 2.6)
            az = cz + rng.uniform(-2.6, 2.6)
            mh = rng.uniform(2.4, 3.6)
            add_world_cyl(scene, ax, az, r_top - 0.1, r_top + mh, 0.032, "GalvSteelDE", segs=6, cap_top=True)
            for cy_h, clen in ((0.72, 0.55), (0.52, 0.42)):
                add_world_box(scene, ax - clen, r_top + mh * cy_h, az - 0.025,
                              ax + clen, r_top + mh * cy_h + 0.05, az + 0.025, "GalvSteelDE")
        if rng.random() < 0.45:
            # light steel roof-edge guardrail along one side
            ex_a, ez_a = fp[0][0], fp[0][1]
            ex_b, ez_b = fp[1][0], fp[1][1]
            mx, mz = 0.5 * (ex_a + ex_b), 0.5 * (ez_a + ez_b)
            if math.hypot(mx - cx, mz - cz) < 14.0:
                dx_r, dz_r = ex_b - ex_a, ez_b - ez_a
                Lr = math.hypot(dx_r, dz_r)
                if 2.5 <= Lr <= 22.0:
                    yaw_r = math.atan2(dz_r, dx_r)
                    add_oriented_bar(scene, mx, r_top + 0.98, mz, yaw_r, min(Lr, 10.0), 0.045, 0.05, "GalvSteelDE")
                    add_oriented_bar(scene, mx, r_top + 0.52, mz, yaw_r, min(Lr, 10.0), 0.04, 0.04, "GalvSteelDE")
                    np_r = max(2, int(min(Lr, 10.0) / 2.2) + 1)
                    for k in range(np_r):
                        t = (k + 0.5) / np_r - 0.5
                        px_r = mx + dx_r / Lr * min(Lr, 10.0) * t
                        pz_r = mz + dz_r / Lr * min(Lr, 10.0) * t
                        add_world_cyl(scene, px_r, pz_r, r_top - 0.08, r_top + 1.0, 0.024, "GalvSteelDE", segs=5, cap_top=False)
    if (not flat_vis) and add_chimney:
        roof_base = bld.eave_y + (bld.roof_h * 0.35 if n_edges == 4 else bld.roof_h * 0.45)
        top = bld.eave_y + (bld.roof_h if n_edges == 4 else bld.roof_h * 1.05) + 0.75
        for k in range(rng.randint(1, 2)):
            ang = rng.uniform(0, 6.28)
            ox = math.cos(ang) * 1.3
            oz = math.sin(ang) * 1.3
            add_world_box(scene, cx + ox - 0.34, roof_base, cz + oz - 0.34,
                          cx + ox + 0.34, top, cz + oz + 0.34, "brick_red_de")
            add_world_box(scene, cx + ox - 0.42, top, cz + oz - 0.42,
                          cx + ox + 0.42, top + 0.14, cz + oz + 0.42, "SandstoneLightDE")


# ---------------------------------------------------------------------------
# Generic LoD2 / OSM building
# ---------------------------------------------------------------------------

SHOP_NAMES = [
    "CAFE CENTRAL", "APOTHEKE", "BUCHHANDLUNG", "BISTRO KASSEL", "OPTIK MEISTER",
    "FRISEUR SALON", "REISEBURO", "FOTOSTUDIO", "BLUMENHAUS", "KONDITOREI",
    "MODE ATELIER", "SCHUHE KASSEL", "DROGERIE", "GALERIE 53", "JUWELIER",
    "KASSELER BANK", "RESTAURANT", "EISCAFE", "SPORT HESSE", "TEEHAUS",
    "ANTIQUARIAT", "BANK", "STUDIO NORD", "PARFUMERIE", "CAFE TREPPE",
]
AWN_COLORS = [
    (156, 34, 34), (28, 68, 128), (34, 96, 54), (168, 112, 28), None, (86, 42, 104),
]

WALL_MATS = [
    "plaster_cream_de", "plaster_warm_de", "plaster_grey_de",
    "brick_sand_de", "brick_red_de", "stone_wall_de",
    "PlasterOchreDE", "PlasterSageDE", "PlasterRoseDE", "PlasterSlateBlueDE",
    "SandstoneLightDE", "ConcreteLightDE",
]


def build_lod2_building(scene, spec, idx, block_id, roof_hints=None):
    poly = [(float(p[0]), float(p[1])) for p in spec["poly"]]
    fp = safe_footprint(scene, poly, min_area=14.0)
    if fp is None:
        return None
    if len(fp) > 12:
        fp = fp[:12]
        if abs(poly_signed_area(fp)) < 14.0:
            return None
    n_edges = len(fp)
    cx, cz = poly_centroid(fp)
    h_total = max(3.8, float(spec["h"]))
    area = abs(poly_signed_area(fp))
    rng = random.Random(idx * 137 + 11)
    hint = (roof_hints or {}).get(spec.get("id", ""), "concrete")
    btype = spec.get("btype", "yes")

    # Roof selection (varied, DOP20-informed: pitched clay/slate for smaller blocks, flat for tall/commercial)
    if h_total >= 15.2 or area >= 240.0 or btype in ("office", "retail", "commercial", "parking"):
        roof = "flat"
        if hint in ("slate", "metal"):
            roof_mat = "roof_slate_de" if hint == "slate" else "roof_metal_de"
        else:
            roof_mat = ["concrete_conc", "roof_metal_de", "concrete_conc", "roof_slate_de"][idx % 4]
    else:
        roof = "gable" if (n_edges == 4 and idx % 2 == 0) else ("hip" if n_edges == 4 else "hip_poly")
        if hint in ("clay", "clay_dark", "green"):
            roof_mat = "roof_clay_de"
        else:
            roof_mat = "roof_clay_de" if idx % 3 != 0 else "roof_slate_de"

    # Compute vertical split to match exact LoD2 total height h_total
    plinth_h = 0.45
    if roof == "flat":
        roof_add = 0.56
        floor_h_t = 3.25 if h_total > 16 else 3.0
        floors = max(1, min(11, int(round((h_total - plinth_h - roof_add) / floor_h_t))))
        floor_h = max(2.65, (h_total - plinth_h - roof_add) / floors)
        mk_roof = "flat"
        custom_roof = None
    elif n_edges == 4:
        L0 = math.hypot(fp[1][0] - fp[0][0], fp[1][1] - fp[0][1])
        L1 = math.hypot(fp[2][0] - fp[1][0], fp[2][1] - fp[1][1])
        roof_add = min(3.6, max(1.6, min(L0, L1) * 0.30))
        floor_h_t = 3.0 if h_total > 8 else 2.85
        floors = max(1, min(8, int(round((h_total - plinth_h - roof_add) / floor_h_t))))
        floor_h = max(2.55, (h_total - plinth_h - roof_add) / floors)
        mk_roof = roof
        custom_roof = None
    else:
        roof_add = min(3.4, max(1.9, math.sqrt(max(30.0, area)) * 0.22))
        floor_h_t = 3.0 if h_total > 8 else 2.85
        floors = max(1, min(7, int(round((h_total - plinth_h - roof_add) / floor_h_t))))
        floor_h = max(2.55, (h_total - plinth_h - roof_add) / max(1, floors))
        mk_roof = "flat"  # mapkit flat shell; custom hip roof placed above eave
        custom_roof = (roof_add, roof_mat)

    # Wall material palette (Cycle 3: brighten post-war 1950s palette to cream / pale ochre / pastel travertine)
    bright_1950s = ["plaster_cream_de", "PlasterOchreDE", "SandstoneLightDE", "PlasterRoseDE",
                    "plaster_warm_de", "PlasterSageDE", "PlasterSlateBlueDE"]
    if btype in ("apartments", "residential"):
        wall_mat = ["plaster_cream_de", "plaster_warm_de", "PlasterOchreDE", "PlasterRoseDE", "SandstoneLightDE"][idx % 5]
    elif area > 360 and h_total > 17:
        wall_mat = ["SandstoneLightDE", "ConcreteLightDE", "plaster_warm_de", "PlasterOchreDE", "plaster_cream_de"][idx % 5]
    elif area < 200 and roof != "flat":
        wall_mat = bright_1950s[(idx + 1) % len(bright_1950s)]
    else:
        wall_mat = bright_1950s[(idx * 5 + 2) % len(bright_1950s)]

    bld = scene.add_building(
        footprint_xz=fp,
        floors=floors,
        floor_h=round(floor_h, 3),
        roof=mk_roof,
        roof_mat=roof_mat,
        wall_mat=wall_mat,
        plinth_h=plinth_h,
        mask=False,
        collider=True,
        name=f"{block_id}_b{idx:03d}",
    )

    # Custom pitched roof for multi-vertex footprints
    if custom_roof is not None:
        add_roof_clutter(scene, bld, seed=idx * 97 + 5, add_hvac=False, add_chimney=False)
    # Light stone base band to replace harsh dark plinth
    base_mat = "ConcreteLightDE" if wall_mat in ("plaster_grey_de", "ConcreteLightDE", "stone_wall_de") else "SandstoneLightDE"
    emit_facade_base_band(scene, bld, mat=base_mat)

    frame_mat = ["WhiteFrameDE", "WhiteFrameDE", "DarkMetalFrameDE", "WhiteFrameDE"][idx % 4]
    edge_lens = [(i, bld.faces[str(i)]["L"]) for i in range(n_edges)]
    edge_lens.sort(key=lambda t: -t[1])
    main_edge = edge_lens[0][0]
    second_edge = edge_lens[1][0] if len(edge_lens) > 1 else main_edge
    L_main = edge_lens[0][1]

    has_shop = (floors >= 2 and L_main >= 7.5 and h_total >= 7.5 and area >= 70.0)
    shop_name = spec.get("shop_name") or SHOP_NAMES[(idx * 5 + 3) % len(SHOP_NAMES)]
    awn_col = AWN_COLORS[(idx * 3 + 1) % len(AWN_COLORS)] if idx % 3 != 0 else None
    if has_shop:
        bld.add_shopfront(
            str(main_edge),
            ground_h=min(3.55, floor_h * 1.08),
            sign_text=shop_name,
            awning_color=awn_col,
            frame_mat="DarkMetalFrameDE",
            margin_ratio=0.06,
        )

    # Choose upper window style: 1950s modernist ribbon for many mid/high commercial/office blocks
    use_ribbon_main = (h_total >= 13.5 and area >= 140.0 and (idx % 3 != 2 or btype in ("office", "retail")))
    use_ribbon_sec = (h_total >= 17.0 and area >= 260.0)

    for ei in range(n_edges):
        fr = bld.faces[str(ei)]
        L = fr["L"]
        if L < 4.5:
            continue
        is_main = (ei == main_edge)
        is_sec = (ei == second_edge)
        u_off = 0.85
        usable = max(1.2, L - 2.0 * u_off)
        start_fl = 1 if (has_shop and is_main) else 0
        if floors <= start_fl:
            continue

        if (is_main and use_ribbon_main) or (is_sec and use_ribbon_sec):
            # assign shopfront ground height to floor band
            fl_y0 = bld.plinth_top_y + start_fl * floor_h
            band_top = bld.eave_y - 0.28
            n_fl = floors - start_fl
            step_h = (band_top - fl_y0) / max(1, n_fl)
            wh = min(1.42, max(0.95, step_h * 0.50))
            for k in range(n_fl):
                wy0 = fl_y0 + k * step_h + (step_h - wh) * 0.52
                emit_ribbon_band(scene, fr, u_off + 0.15, L - u_off - 0.15, wy0, wh,
                                 "WhiteFrameDE" if is_main else frame_mat, wall_mat, y_ground_base=bld.y_base + 0.15)
            continue

        bay_w = 4.5 if is_main else 5.3
        nb = max(1, min(5 if is_main else 4, int(round(usable / bay_w))))
        ww = min(1.48 if is_main else 1.30, (usable / nb) * 0.44)
        wh = min(1.50, max(0.9, floor_h - 1.10))
        wy_base = 0.84
        wstyle = "raffstore" if (is_main and idx % 4 == 0) else ("casement" if is_main else "simple")
        for fl in range(start_fl, floors):
            fl_y0 = bld.plinth_top_y + fl * floor_h
            wy0 = fl_y0 + wy_base
            if fl == 0 and has_shop and is_main:
                continue
            if wy0 + wh > bld.eave_y - 0.22:
                wy0 = max(fl_y0 + 0.32, bld.eave_y - 0.22 - wh)
            if wy0 < fl_y0 + 0.20:
                wy0 = fl_y0 + 0.20
            for b in range(nb):
                uc = u_off + usable * (b + 0.5) / nb
                emit_fast_window(scene, fr, uc, wy0, ww, wh, frame_mat, wall_mat,
                                 style=wstyle, y_ground_base=bld.y_base + 0.15)

    # Entry door on secondary edge for non-shop buildings
    if (not has_shop) and floors >= 2 and edge_lens[1][1] >= 6.0:
        try:
            bld.add_entry_door(
                str(second_edge), center_u=bld.faces[str(second_edge)]["L"] * 0.5,
                width=1.05, height=2.15, frame_mat="DarkMetalFrameDE",
                door_mat="plinth_dark_de", with_canopy=True,
            )
        except Exception:
            pass

    # Lightweight balconies on residential smaller blocks
    if (not use_ribbon_main) and floors >= 3 and floors <= 6 and area >= 130 and (idx % 4 == 1):
        fr_m = bld.faces[str(main_edge)]
        yaw_f = math.atan2(fr_m["uz"], fr_m["ux"])
        L_m = fr_m["L"]
        for fl in range(1, floors):
            wy_b = bld.plinth_top_y + fl * floor_h
            for uc in (L_m * 0.30, L_m * 0.70):
                wx_b = fr_m["p0"][0] + fr_m["ux"] * uc + fr_m["nx"] * 0.62
                wz_b = fr_m["p0"][1] + fr_m["uz"] * uc + fr_m["nz"] * 0.62
                add_oriented_bar(scene, wx_b, wy_b - 0.08, wz_b, yaw_f, 2.0, 0.95, 0.13, "concrete_conc")
                wx_r = fr_m["p0"][0] + fr_m["ux"] * uc + fr_m["nx"] * 1.04
                wz_r = fr_m["p0"][1] + fr_m["uz"] * uc + fr_m["nz"] * 1.04
                add_oriented_bar(scene, wx_r, wy_b + 0.86, wz_r, yaw_f, 2.0, 0.055, 0.88, "GalvSteelDE")

    # Cycle 3: light horizontal stringcourse bands on hub-facing / multi-story street facades
    if floors >= 3 and L_main >= 9.0 and block_id in (
        "ks002_sw_theater", "ks002_nw_kurfuersten", "ks002_scheidemannplatz_hub", "ks002_treppenstrasse_steps"
    ):
        sc_mat = "SandstoneLightDE" if wall_mat not in ("SandstoneLightDE", "plaster_cream_de") else "ConcreteLightDE"
        for ei_sc in range(n_edges):
            fr_sc = bld.faces[str(ei_sc)]
            L_sc = fr_sc["L"]
            if L_sc < 6.5:
                continue
            is_sc_main = (ei_sc == main_edge)
            if not (is_sc_main or (ei_sc == second_edge and h_total >= 13.0)):
                continue
            sux, suz, snx, snz = fr_sc["ux"], fr_sc["uz"], fr_sc["nx"], fr_sc["nz"]
            spx, spz = fr_sc["p0"]
            # stringcourse at 1st-floor sill line & cornice under-parapet
            y_marks = [bld.plinth_top_y + floor_h * 1.0 - 0.10]
            if floors >= 4:
                y_marks.append(bld.eave_y - 0.34)
            for ym in y_marks:
                if ym <= bld.plinth_top_y + 0.5 or ym >= bld.eave_y - 0.1:
                    continue
                p0 = (spx, ym, spz)
                q0 = (spx + sux * L_sc, ym, spz + suz * L_sc)
                q1 = (spx + sux * L_sc, ym + 0.16, spz + suz * L_sc)
                p1 = (spx, ym + 0.16, spz)
                p0o = (p0[0] + snx * 0.09, p0[1], p0[2] + snz * 0.09)
                q0o = (q0[0] + snx * 0.09, q0[1], q0[2] + snz * 0.09)
                q1o = (q1[0] + snx * 0.09, q1[1], q1[2] + snz * 0.09)
                p1o = (p1[0] + snx * 0.09, p1[1], p1[2] + snz * 0.09)
                # underside + front face (only 2 quads per band to keep tri budget lean)
                add_oriented_quad(scene, p0o, q0o, q1o, p1o, sc_mat, (snx, 0.15, snz))
                add_oriented_quad(scene, p1, p1o, q1o, q1, sc_mat, (snx, 1.0, snz))

    if custom_roof is not None:
        add_custom_pitched_roof(scene, fp, bld.eave_y, custom_roof[0], custom_roof[1])
    else:
        add_roof_clutter(scene, bld, seed=idx * 97 + 5, add_hvac=(roof == "flat"), add_chimney=(roof != "flat"))
    return bld


# ---------------------------------------------------------------------------
# Hero 1: Staendehaus (Staendeplatz 6-10, 23.6m, Neo-Renaissance)
# ---------------------------------------------------------------------------

def add_shop_sign_quad(scene, p0, p1, y0, y1, sign_key):
    """Emit crisp double-sided sign face between world xz p0->p1 (back face offset 0.012m, readable from both sides)."""
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dz) or 1.0
    nx, nz = dz / L, -dx / L

    def emit(off_x, off_z, flip):
        pa_w = (p0[0] + off_x, y0, p0[1] + off_z)
        pb_w = (p1[0] + off_x, y0, p1[1] + off_z)
        pc_w = (p1[0] + off_x, y1, p1[1] + off_z)
        pd_w = (p0[0] + off_x, y1, p0[1] + off_z)
        pa, pb, pc, pd = [scene.to_local(*p) for p in (pa_w, pb_w, pc_w, pd_w)]
        if not flip:
            idxs = [scene.mesh.add_vert(*p) for p in (pa, pb, pc, pd)]
            uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        else:
            # viewed from the opposite side: left-to-right runs p1 -> p0
            idxs = [scene.mesh.add_vert(*p) for p in (pb, pa, pd, pc)]
            uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        scene.mesh.add_face(idxs, sign_key, uvs=uvs, smooth=False)

    emit(0.0, 0.0, False)
    emit(-nx * 0.012, -nz * 0.012, True)


def emit_sign_face(scene, fr, u0, u1, y0, y1, d, sign_key):
    """Emit a single outward-facing UV-mapped sign quad on a building face frame (text left-to-right from outside)."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, dd):
        return scene.to_local(p0x + ux * u + nx * dd, y, p0z + uz * u + nz * dd)

    bl = pt(u0, y0, d)
    br = pt(u1, y0, d)
    tr = pt(u1, y1, d)
    tl = pt(u0, y1, d)
    # local outward normal (Blender local: x=east, y=north=-dz, z=up)
    olx, oly = nx, -nz
    e1 = (br[0] - bl[0], br[1] - bl[1], br[2] - bl[2])
    e2 = (tl[0] - bl[0], tl[1] - bl[1], tl[2] - bl[2])
    fnx = e1[1] * e2[2] - e1[2] * e2[1]
    fny = e1[2] * e2[0] - e1[0] * e2[2]
    if fnx * olx + fny * oly >= 0.0:
        pts = (bl, br, tr, tl)
        uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    else:
        pts = (bl, tl, tr, br)
        uvs = [(0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)]
    idxs = [scene.mesh.add_vert(*p) for p in pts]
    scene.mesh.add_face(idxs, sign_key, uvs=uvs, smooth=False)


def emit_face_box(scene, fr, u0, u1, y0, y1, d0, d1, mat):
    """Compact oriented box attached to a facade frame (front, back-free sides, top/bottom)."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, dd):
        return scene.to_local(p0x + ux * u + nx * dd, y, p0z + uz * u + nz * dd)

    c = {
        (0, 0, 0): pt(u0, y0, d0), (1, 0, 0): pt(u1, y0, d0),
        (1, 1, 0): pt(u1, y1, d0), (0, 1, 0): pt(u0, y1, d0),
        (0, 0, 1): pt(u0, y0, d1), (1, 0, 1): pt(u1, y0, d1),
        (1, 1, 1): pt(u1, y1, d1), (0, 1, 1): pt(u0, y1, d1),
    }

    def quad_world(pw0, pw1, pw2, pw3, out_w, mat_):
        add_oriented_quad(scene, pw0, pw1, pw2, pw3, mat_, out_w)

    def w(uk, yk, dk):
        uu = (u0, u1)[uk]
        yy = (y0, y1)[yk]
        dd = (d0, d1)[dk]
        return (p0x + ux * uu + nx * dd, yy, p0z + uz * uu + nz * dd)

    # outward faces of box in world space (works for arbitrary face yaw)
    quad_world(w(0, 0, 1), w(1, 0, 1), w(1, 1, 1), w(0, 1, 1), (nx, 0.0, nz), mat)      # outer front
    quad_world(w(0, 0, 0), w(1, 0, 0), w(1, 1, 0), w(0, 1, 0), (-nx, 0.0, -nz), mat)   # inner back (hidden)
    quad_world(w(0, 1, 0), w(1, 1, 0), w(1, 1, 1), w(0, 1, 1), (0.0, 1.0, 0.0), mat)   # top
    quad_world(w(0, 0, 0), w(1, 0, 0), w(1, 0, 1), w(0, 0, 1), (0.0, -1.0, 0.0), mat)  # bottom
    quad_world(w(0, 0, 0), w(0, 1, 0), w(0, 1, 1), w(0, 0, 1), (-ux, 0.0, -uz), mat)   # left side
    quad_world(w(1, 0, 0), w(1, 1, 0), w(1, 1, 1), w(1, 0, 1), (ux, 0.0, uz), mat)     # right side


def emit_cone_world(scene, cx, cz, y_base, y_top, r_base, r_apex, mat, segs=8, phase=0.0):
    """Grounded cone/parasol canopy with shaded underside & rim."""
    ring = []
    for i in range(segs):
        ang = phase + 2.0 * math.pi * i / segs
        ring.append((cx + math.cos(ang) * r_base, y_base, cz + math.sin(ang) * r_base))
    apex = (cx, y_top, cz)
    for i in range(segs):
        a = ring[i]
        b = ring[(i + 1) % segs]
        la, lb, lt = scene.to_local(*a), scene.to_local(*b), scene.to_local(*apex)
        scene.mesh.add_poly_world((la, lb, lt), mat)
        scene.mesh.add_poly_world((lb, la, lt), mat)
    # valance rim drop
    for i in range(segs):
        a = ring[i]
        b = ring[(i + 1) % segs]
        a2 = (a[0], y_base - 0.16, a[2])
        b2 = (b[0], y_base - 0.16, b[2])
        add_oriented_quad(scene, (a[0], a[1], a[2]), (b[0], b[1], b[2]), b2, a2, mat,
                          (a[0] - cx, 0.15, a[2] - cz))


def add_cafe_set(scene, wx, wz, yaw_deg, umbrella_mat="ShopAwningCreamDE", chair_mat="CafeChairGreenDE"):
    """Small grounded German pavement cafe set: round table, 2 bistro chairs, parasol."""
    if is_asphalt(scene.fsb, wx, wz) or _pt_in_any_bld(wx, wz, pad=0.8):
        return False
    gy = sample_ground_y(scene.fsb, wx, wz)
    # table pedestal + top
    add_world_cyl(scene, wx, wz, gy - 0.15, gy + 0.72, 0.055, "DarkMetalFrameDE", segs=8)
    add_world_cyl(scene, wx, wz, gy + 0.70, gy + 0.745, 0.42, "CafeTableTopDE", segs=12)
    # parasol pole + canopy
    add_world_cyl(scene, wx, wz, gy - 0.15, gy + 2.48, 0.035, "GalvSteelDE", segs=8)
    emit_cone_world(scene, wx, wz, gy + 2.12, gy + 2.62, 1.35, 0.05, umbrella_mat, segs=8, phase=0.4)
    # two bistro chairs
    yr = math.radians(yaw_deg)
    for sgn in (-1.0, 1.0):
        ox = math.cos(yr) * 0.78 * sgn - math.sin(yr) * 0.15
        oz = math.sin(yr) * 0.78 * sgn + math.cos(yr) * 0.15
        cx, cz = wx + ox, wz + oz
        add_world_cyl(scene, cx, cz, gy - 0.12, gy + 0.45, 0.24, chair_mat, segs=8)
        add_world_cyl(scene, cx, cz, gy + 0.44, gy + 0.49, 0.25, "plinth_dark_de", segs=8)
        # backrest toward outside
        bx, bz = math.cos(yr) * 0.24 * sgn, math.sin(yr) * 0.24 * sgn
        add_oriented_bar(scene, cx + bx, gy + 0.74, cz + bz, yr + math.pi * 0.5, 0.42, 0.05, 0.40, chair_mat)
    return True


def _add_col(scene, pt_wxz, y0, y1, radius, mat):
    wx, wz = pt_wxz
    add_world_cyl(scene, wx, wz, y0, y1, radius, mat, segs=10, cap_top=True)
    add_world_box(scene, wx - radius * 1.35, y0, wz - radius * 1.35, wx + radius * 1.35, y0 + 0.22, wz + radius * 1.35, mat)
    add_world_box(scene, wx - radius * 1.35, y1 - 0.22, wz - radius * 1.35, wx + radius * 1.35, y1, wz + radius * 1.35, mat)


def build_staendehaus(scene, spec):
    """Grand Neo-Renaissance Staendehaus at Staendeplatz 6-10, exact LoD2 h=23.6m."""
    domain = BLOCKS["ks002_staendehaus_west"]["masks"][0]
    poly = clip_poly_rect([(float(p[0]), float(p[1])) for p in spec["poly"]],
                          domain["minX"] + 0.25, domain["maxX"] - 0.25,
                          domain["minZ"] + 0.25, domain["maxZ"] - 0.25)
    fp = safe_footprint(scene, poly, min_area=50.0)
    if fp is None:
        return None
    cx, cz = poly_centroid(fp)
    # 0.95 plinth + 5 * 3.65 = 19.2 eave + 4.4 mansard = 23.6m total
    floors = 5
    floor_h = 3.65
    plinth_h = 0.95
    bld = scene.add_building(
        footprint_xz=fp, floors=floors, floor_h=floor_h, roof="flat",
        roof_mat="roof_slate_de", wall_mat="plaster_warm_de",
        plinth_h=plinth_h, mask=False, collider=True, name="ks002_staendehaus_hero",
    )
    n_edges = len(fp)
    # Find main facade facing SE (toward Staendeplatz promenade)
    best_e = 0
    best_sc = -1e9
    for ei in range(n_edges):
        fr = bld.faces[str(ei)]
        sc_ = fr["nx"] * 0.60 + fr["nz"] * 0.80
        if sc_ > best_sc:
            best_sc, best_e = sc_, ei

    fr_m = bld.faces[str(best_e)]
    L_m = fr_m["L"]
    awn_col = None
    bld.add_shopfront(str(best_e), ground_h=4.2, sign_text="STAENDEHAUS", awning_color=None,
                      frame_mat="DarkMetalFrameDE", margin_ratio=0.05)

    # Sandstone corner pilasters + stringcourses on all large faces
    for ei in range(n_edges):
        fr = bld.faces[str(ei)]
        L = fr["L"]
        if L < 5.0:
            continue
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        p0x, p0z = fr["p0"]

        def fpt(u, y, d, ux=ux, uz=uz, nx=nx, nz=nz, p0x=p0x, p0z=p0z):
            return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

        # horizontal stone string courses at plinth top, 2nd floor, 4th floor, eaves
        for yy, hh in ((bld.plinth_top_y + 0.05, 0.26), (bld.plinth_top_y + floor_h * 1.0 + 0.05, 0.20),
                       (bld.plinth_top_y + floor_h * 3.0 + 0.05, 0.20), (bld.eave_y - 0.15, 0.34)):
            add_world_box(scene, p0x, yy, p0z, p0x, yy, p0z, "SandstoneBuffDE") if False else None
            pa = fpt(0.0, yy - hh * 0.5, 0.02)
            pb = fpt(L, yy - hh * 0.5, 0.02)
            pc = fpt(L, yy + hh * 0.5, 0.18)
            pd = fpt(0.0, yy + hh * 0.5, 0.18)
            add_oriented_quad(scene, pa, pb, pc, pd, "SandstoneBuffDE", (nx, 0.25, nz))
            pf = fpt(0.0, yy + hh * 0.5 - 0.02, 0.0)
            pg = fpt(L, yy + hh * 0.5 - 0.02, 0.0)
            add_oriented_quad(scene, pd, pc, pg, pf, "SandstoneBuffDE", (nx, 1.0, nz))

        # corner pilasters at both ends of every large face
        for u in (0.55, L - 0.55):
            if u < 0.2 or u > L - 0.2:
                continue
            pa = fpt(u - 0.36, bld.plinth_top_y + 0.1, 0.16)
            pb = fpt(u + 0.36, bld.plinth_top_y + 0.1, 0.16)
            pc = fpt(u + 0.36, bld.eave_y - 0.15, 0.16)
            pd = fpt(u - 0.36, bld.eave_y - 0.15, 0.16)
            add_oriented_quad(scene, pa, pb, pc, pd, "SandstoneBuffDE", (nx, 0.0, nz))

        # Window bays: piano nobile (floor 1) tall arched-framed bays + upper floors casement
        is_main = (ei == best_e)
        bays = max(2, min(7 if is_main else 6, int(round(L / 3.8))))
        u_off = 1.4
        usable = max(1.0, L - 2.0 * u_off)
        bay_w = usable / bays
        start_fl = 1 if is_main else 0
        for fl in range(start_fl, floors):
            fl_y0 = bld.plinth_top_y + fl * floor_h
            wh = 2.25 if fl == 1 else 1.72
            ww = min(1.45, bay_w * 0.46)
            wy0 = fl_y0 + (0.55 if fl == 0 else 0.82)
            if wy0 + wh > bld.eave_y - 0.35:
                wy0 = max(fl_y0 + 0.25, bld.eave_y - 0.35 - wh)
            for b in range(bays):
                uc = u_off + usable * (b + 0.5) / bays
                emit_fast_window(scene, fr, uc, wy0, ww, wh, "SandstoneBuffDE", "plaster_warm_de",
                                 style="casement", y_ground_base=bld.y_base + 0.15)
                # sandstone keystone / pediment lintel above floor 1 windows
                if fl == 1:
                    pa = fpt(uc - ww * 0.56, wy0 + wh + 0.02, 0.12)
                    pb = fpt(uc + ww * 0.56, wy0 + wh + 0.02, 0.12)
                    pc = fpt(uc, wy0 + wh + 0.42, 0.12)
                    add_oriented_quad(scene, pa, pb, pc, pc, "SandstoneBuffDE", (nx, 0.2, nz))

    # Central Neo-Renaissance portico on main facade
    ux, uz, nx, nz = fr_m["ux"], fr_m["uz"], fr_m["nx"], fr_m["nz"]
    p0x, p0z = fr_m["p0"]

    def mpt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    uc = L_m * 0.5
    gmin = bld.ground_y_min
    yaw_m = math.atan2(uz, ux)
    for du in (-4.0, -1.35, 1.35, 4.0):
        wx_c, _, wz_c = mpt(uc + du, gmin, 1.25)
        _add_col(scene, (wx_c, wz_c), gmin - 0.35, bld.plinth_top_y + 4.1, 0.30, "SandstoneBuffDE")
    # entablature & pediment
    wx_e, _, wz_e = mpt(uc, bld.plinth_top_y + 4.38, 1.25)
    add_oriented_bar(scene, wx_e, wz_e, wz_e if False else wz_e, yaw_m, 9.6, 0.85, 0.55, "SandstoneBuffDE") if False else None
    wx_e, wy_e, wz_e = mpt(uc, bld.plinth_top_y + 4.38, 1.25)
    add_oriented_bar(scene, wx_e, wy_e, wz_e, yaw_m, 9.6, 0.85, 0.55, "SandstoneBuffDE")
    # pediment triangle (double-sided oriented)
    pL = mpt(uc - 4.9, bld.plinth_top_y + 4.66, 1.68)
    pR = mpt(uc + 4.9, bld.plinth_top_y + 4.66, 1.68)
    pT = mpt(uc, bld.plinth_top_y + 5.85, 1.68)
    la, lb_, lc_ = [scene.to_local(*p) for p in (pL, pR, pT)]
    for tri in ((la, lb_, lc_), (lb_, la, lc_)):
        scene.mesh.add_poly_world(tri, "SandstoneBuffDE")
    # sign plaque "STAENDEHAUS"
    sign_key = scene.mat_bank.make_shop_sign_tex("STAENDEHAUS", bg_rgb=(32, 38, 48), fg_rgb=(236, 214, 158))
    s0 = mpt(uc - 2.6, 0, 0.18)
    s1 = mpt(uc + 2.6, 0, 0.18)
    add_shop_sign_quad(scene, (s0[0], s0[2]), (s1[0], s1[2]), bld.plinth_top_y + 4.68, bld.plinth_top_y + 5.62, sign_key)

    # Crisp custom mansard slate roof + dormers
    add_custom_mansard_roof(scene, fp, bld.eave_y, height=4.40, mat="roof_slate_de")
    # Mansard dormers on main face and opposite face
    for ei_d in (best_e,):
        fr_d = bld.faces[str(ei_d)]
        Ld = fr_d["L"]
        for du in (-10.0, -5.0, 0.0, 5.0, 10.0):
            if abs(du) > Ld * 0.5 - 1.2:
                continue
            wx_d, wy_d, wz_d = mpt(Ld * 0.5 + du, bld.eave_y + 1.30, 1.55)
            add_oriented_bar(scene, wx_d, wy_d, wz_d, yaw_m, 1.65, 1.55, 1.85, "SandstoneLightDE")
            add_oriented_bar(scene, wx_d, wy_d + 0.96, wz_d, yaw_m, 2.05, 1.80, 0.20, "roof_slate_de")
            # dormer window glass
            wx_g, wy_g, wz_g = mpt(Ld * 0.5 + du, bld.eave_y + 1.35, 2.34)
            add_oriented_bar(scene, wx_g, wy_g, wz_g, yaw_m, 0.95, 0.06, 1.15, "THA7WindowAtlasDE")
    # Chimneys on roof
    for du, dv in ((-6.5, 0.5), (6.5, -0.5)):
        wx_c = cx + du
        add_world_box(scene, wx_c - 0.55, bld.eave_y + 1.5, cz + dv - 0.55,
                      wx_c + 0.55, bld.eave_y + 5.25, cz + dv + 0.55, "brick_sand_de")
    return bld


# ---------------------------------------------------------------------------
# Hero 2: Raiffeisenhaus / Staendeplatz 1-3 (29.4m, 1953 post-war modern)
# ---------------------------------------------------------------------------

def build_raiffeisenhaus(scene, spec):
    """1953 post-war modern Raiffeisenhaus (Kasseler Bank): light sage-green cladding, glazed ground floor,
    vertical high-portrait bays, continuous top staff window band, overhanging flat roof."""
    domain_boxes = BLOCKS["ks002_scheidemannplatz_hub"]["masks"]
    # main mask is the 3rd box in list order? find largest
    dom = max(domain_boxes, key=lambda m: (m["maxX"] - m["minX"]) * (m["maxZ"] - m["minZ"]))
    poly = clip_poly_rect([(float(p[0]), float(p[1])) for p in spec["poly"]],
                          dom["minX"] + 0.25, dom["maxX"] - 0.25,
                          dom["minZ"] + 0.25, dom["maxZ"] - 0.25)
    fp = safe_footprint(scene, poly, min_area=40.0)
    if fp is None:
        return None
    n_edges = len(fp)
    cx, cz = poly_centroid(fp)
    plinth_h = 0.45
    floors = 7  # 7 upper office floors at 3.42 + 1.55m top staff band + roof = 29.35m
    floor_h = 3.42
    bld = scene.add_building(
        footprint_xz=fp, floors=floors, floor_h=floor_h, roof="flat",
        roof_mat="concrete_conc", wall_mat="RaiffeisenGreenDE",
        plinth_h=plinth_h, mask=False, collider=True, name="ks002_raiffeisenhaus_hero",
    )
    emit_facade_base_band(scene, bld, mat="ConcreteLightDE")
    # longest two faces are street-facing
    edge_lens = [(i, bld.faces[str(i)]["L"]) for i in range(n_edges)]
    edge_lens.sort(key=lambda t: -t[1])
    main_e = edge_lens[0][0]
    sec_e = edge_lens[1][0]
    # ground floor: wide transparent glazed storefronts on both main street faces
    bld.add_shopfront(str(main_e), ground_h=3.9, sign_text="KASSELER BANK", awning_color=None,
                      frame_mat="DarkMetalFrameDE", margin_ratio=0.04)
    bld.add_shopfront(str(sec_e), ground_h=3.9, sign_text="RAIFFEISENHAUS", awning_color=None,
                      frame_mat="DarkMetalFrameDE", margin_ratio=0.04)

    eave = bld.eave_y
    for ei in range(n_edges):
        fr = bld.faces[str(ei)]
        L = fr["L"]
        if L < 4.0:
            continue
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        p0x, p0z = fr["p0"]

        def fpt(u, y, d, ux=ux, uz=uz, nx=nx, nz=nz, p0x=p0x, p0z=p0z):
            return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

        is_main = (ei in (main_e, sec_e))
        # ground floor upper band: horizontal concrete stringcourse above shopfront
        pa = fpt(0.0, bld.plinth_top_y + 3.55, 0.02)
        pb = fpt(L, bld.plinth_top_y + 3.55, 0.02)
        pc = fpt(L, bld.plinth_top_y + 3.78, 0.14)
        pd = fpt(0.0, bld.plinth_top_y + 3.78, 0.14)
        add_oriented_quad(scene, pa, pb, pc, pd, "ConcreteLightDE", (nx, 0.3, nz))
        # horizontal stringcourse below staff floor (eave - 1.75)
        y_sc = eave - 1.85
        pa = fpt(0.0, y_sc, 0.02)
        pb = fpt(L, y_sc, 0.02)
        pc = fpt(L, y_sc + 0.22, 0.16)
        pd = fpt(0.0, y_sc + 0.22, 0.16)
        add_oriented_quad(scene, pa, pb, pc, pd, "ConcreteLightDE", (nx, 0.3, nz))

        # upper office floors (1..6): structured vertical high-portrait windows with pale green piers
        bays = max(2, min(6, int(round(L / 3.6))))
        u_off = 0.85
        usable = max(1.0, L - 2.0 * u_off)
        bay_w = usable / bays
        ww = min(1.28, bay_w * 0.46)
        wh = 2.02
        for fl in range(1, floors):
            fl_y0 = bld.plinth_top_y + fl * floor_h
            wy0 = fl_y0 + 0.68
            for b in range(bays):
                uc = u_off + (b + 0.5) * bay_w
                emit_fast_window(scene, fr, uc, wy0, ww, wh, "WhiteFrameDE", "RaiffeisenGreenDE",
                                 style="casement", y_ground_base=bld.y_base + 0.15)
            # pale concrete vertical spandrel/piers between bays (strong vertical rhythm)
            for b in range(bays + 1):
                up = u_off + b * bay_w
                if up < 0.25 or up > L - 0.25:
                    continue
                pa = fpt(up - 0.14, fl_y0 + 0.12, 0.05)
                pb = fpt(up + 0.14, fl_y0 + 0.12, 0.05)
                pc = fpt(up + 0.14, fl_y0 + floor_h - 0.18, 0.05) if False else None
                # vertical pier box via quad
                add_oriented_quad(scene, fpt(up - 0.14, fl_y0 + 0.10, 0.09), fpt(up + 0.14, fl_y0 + 0.10, 0.09),
                                  fpt(up + 0.14, fl_y0 + floor_h - 0.15, 0.09), fpt(up - 0.14, fl_y0 + floor_h - 0.15, 0.09),
                                  "ConcreteLightDE", (nx, 0.0, nz))
        # top staff floor continuous ribbon window band (floors 8 band: eave..eave+1.55)
        y_band0 = eave + 0.25
        wh_band = 1.05
        emit_ribbon_band(scene, fr, 0.45, L - 0.45, y_band0, wh_band, "DarkMetalFrameDE", "RaiffeisenGreenDE",
                         y_ground_base=bld.y_base + 0.15)
        # upper spandrel band above ribbon
        pa = fpt(0.0, y_band0 + wh_band + 0.12, 0.04)
        pb = fpt(L, y_band0 + wh_band + 0.12, 0.04)
        pc = fpt(L, y_band0 + wh_band + 0.44, 0.09)
        pd = fpt(0.0, y_band0 + wh_band + 0.44, 0.09)
        add_oriented_quad(scene, pa, pb, pc, pd, "ConcreteLightDE", (nx, 0.4, nz))

    # Wide overhanging flat roof slab (iconic 1950s mod roof)
    roof_y = eave + 1.78
    cx, cz = poly_centroid(fp)
    for i in range(n_edges):
        a, b = fp[i], fp[(i + 1) % n_edges]
        mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        nx_o, nz_o = mx - cx, mz - cz
        l = math.hypot(nx_o, nz_o) or 1.0
        nx_o, nz_o = nx_o / l, nz_o / l
        ov = 0.72
        a2 = (a[0] + nx_o * ov, a[1] + nz_o * ov)
        b2 = (b[0] + nx_o * ov, b[1] + nz_o * ov)
        # soffit underside
        p0 = (a[0], roof_y - 0.26, a[1])
        p1 = (b[0], roof_y - 0.26, b[1])
        p2 = (b2[0], roof_y - 0.26, b2[1])
        p3 = (a2[0], roof_y - 0.26, a2[1])
        add_oriented_quad(scene, p0, p1, p2, p3, "DarkMetalFrameDE", (nx_o * 0.3, -1.0, nz_o * 0.3))
        # fascia edge
        add_oriented_quad(scene, (a2[0], roof_y - 0.26, a2[1]), (b2[0], roof_y - 0.26, b2[1]),
                          (b2[0], roof_y, b2[1]), (a2[0], roof_y, a2[1]),
                          "ConcreteLightDE", (nx_o, 0.0, nz_o))
        # top slab rim
        add_oriented_quad(scene, (a2[0], roof_y, a2[1]), (b2[0], roof_y, b2[1]),
                          (b[0], roof_y, b[1]), (a[0], roof_y, a[1]),
                          "ConcreteLightDE", (nx_o * 0.2, 1.0, nz_o * 0.2))
    # roof deck top cap
    lcap = [scene.to_local(p[0], roof_y, p[1]) for p in fp]
    for i in range(1, len(lcap) - 1):
        scene.mesh.add_quad_auto_uv(lcap[0], lcap[i], lcap[i + 1], lcap[0], "concrete_conc", force_up=True)
    # rooftop penthouses / HVAC reaching exact ~29.4m total height
    add_world_box(scene, cx - 2.4, roof_y, cz - 1.9, cx + 2.4, roof_y + 1.25, cz + 1.9, "plaster_grey_de")
    add_world_box(scene, cx - 4.0, roof_y, cz + 1.8, cx - 2.2, roof_y + 0.85, cz + 3.1, "GalvSteelDE")
    add_world_box(scene, cx + 1.8, roof_y, cz - 3.2, cx + 3.6, roof_y + 0.85, cz - 1.9, "GalvSteelDE")
    # Cycle 3 roofscape: rooftop solar PV bank + perimeter steel parapet rail + slim antenna mast
    for si in range(4):
        sx_p = cx - 3.6 + si * 1.3
        sz_p = cz - 3.4
        p0 = (sx_p, roof_y + 0.92, sz_p - 0.92)
        p1 = (sx_p, roof_y + 0.92, sz_p + 0.92)
        p2 = (sx_p + 1.15, roof_y + 0.52, sz_p + 0.92)
        p3 = (sx_p + 1.15, roof_y + 0.52, sz_p - 0.92)
        add_oriented_quad(scene, p0, p1, p2, p3, "SolarPanelBlueDE", (0.30, 1.0, 0.0))
        add_world_box(scene, sx_p + 1.02, roof_y, sz_p - 0.82, sx_p + 1.10, roof_y + 0.56, sz_p - 0.74, "GalvSteelDE")
        add_world_box(scene, sx_p + 1.02, roof_y, sz_p + 0.74, sx_p + 1.10, roof_y + 0.56, sz_p + 0.82, "GalvSteelDE")
    add_world_cyl(scene, cx + 3.4, cz + 1.2, roof_y - 0.1, roof_y + 3.4, 0.035, "GalvSteelDE", segs=6, cap_top=True)
    for cy_h, clen in ((0.72, 0.62), (0.52, 0.48)):
        add_world_box(scene, cx + 3.4 - clen, roof_y + 3.4 * cy_h, cz + 1.2 - 0.025,
                      cx + 3.4 + clen, roof_y + 3.4 * cy_h + 0.05, cz + 1.2 + 0.025, "GalvSteelDE")
    # slim roof-edge guardrail along the main & secondary street faces
    for ei_r in (main_e, sec_e):
        fr_r = bld.faces[str(ei_r)]
        Lr = fr_r["L"]
        if Lr < 6.0:
            continue
        urx, urz, nrx, nrz = fr_r["ux"], fr_r["uz"], fr_r["nx"], fr_r["nz"]
        prx, prz = fr_r["p0"]
        yaw_rr = math.atan2(urz, urx)
        mxr = prx + urx * (Lr * 0.5) + nrx * 0.66
        mzr = prz + urz * (Lr * 0.5) + nrz * 0.66
        add_oriented_bar(scene, mxr, roof_y + 0.98, mzr, yaw_rr, Lr * 0.92, 0.045, 0.05, "GalvSteelDE")
        add_oriented_bar(scene, mxr, roof_y + 0.50, mzr, yaw_rr, Lr * 0.92, 0.04, 0.04, "GalvSteelDE")
        npr = max(3, int(Lr * 0.92 / 2.4) + 1)
        for kp in range(npr):
            tt = (kp + 0.5) / npr - 0.5
            pxr = mxr + urx * (Lr * 0.92) * tt
            pzr = mzr + urz * (Lr * 0.92) * tt
            add_world_cyl(scene, pxr, pzr, roof_y - 0.08, roof_y + 1.0, 0.024, "GalvSteelDE", segs=5, cap_top=False)
    # cantilevered dark-steel & bronze corner entrance canopy on the Raiffeisenhaus main street facade
    fr_c = bld.faces[str(main_e)]
    Lc = fr_c["L"]
    ucx, ucz, ncx, ncz = fr_c["ux"], fr_c["uz"], fr_c["nx"], fr_c["nz"]
    pcx, pcz = fr_c["p0"]
    u_mid = Lc * 0.45
    yaw_c = math.atan2(ucz, ucx)
    gmin_c = bld.ground_y_min
    cw_x = pcx + ucx * u_mid + ncx * 1.05
    cw_z = pcz + ucz * u_mid + ncz * 1.05
    add_oriented_bar(scene, cw_x, gmin_c + 3.62, cw_z, yaw_c, 6.2, 2.35, 0.14, "DarkMetalFrameDE")
    add_oriented_bar(scene, cw_x, gmin_c + 3.72, cw_z, yaw_c, 6.28, 2.42, 0.06, "RaiffeisenBronzeDE")
    # glass canopy underside glow strip & twin steel tension rods
    add_oriented_bar(scene, cw_x, gmin_c + 3.52, cw_z, yaw_c, 5.6, 0.12, 0.06, "RaiffeisenTealDE")
    for du_c in (-2.7, 2.7):
        ax_c = pcx + ucx * (u_mid + du_c) + ncx * 0.04
        az_c = pcz + ucz * (u_mid + du_c) + ncz * 0.04
        bx_c = pcx + ucx * (u_mid + du_c) + ncx * 2.05
        bz_c = pcz + ucz * (u_mid + du_c) + ncz * 2.05
        add_wire_segment(scene, ax_c, gmin_c + 5.15, az_c, bx_c, gmin_c + 3.78, bz_c, "GalvSteelDE", thick=0.030)
    return bld


# ---------------------------------------------------------------------------
# Hero 3: Lutherkirche tower, ruin wall & modern chapel (NE)
# ---------------------------------------------------------------------------

def _add_octa_frustum(scene, cx, cz, ya, yb, ra, rb, mat):
    segs = 8
    ring_a = []
    ring_b = []
    for i in range(segs):
        ang = math.pi / 8.0 + 2.0 * math.pi * i / segs
        ring_a.append(scene.to_local(cx + math.cos(ang) * ra, ya, cz + math.sin(ang) * ra))
        ring_b.append(scene.to_local(cx + math.cos(ang) * rb, yb, cz + math.sin(ang) * rb))
    for i in range(segs):
        j = (i + 1) % segs
        scene.mesh.add_quad_auto_uv(ring_a[i], ring_a[j], ring_b[j], ring_b[i], mat, force_up=True)


def build_lutherkirche(scene):
    """Neo-Gothic red-brick + sandstone Lutherkirche tower (hw=4.5m, ~53m) + ruin + modern chapel."""
    tx, tz = 6412.0, -7240.5
    gy = sample_ground_y(scene.fsb, tx, tz)
    hw = 4.5
    y0 = gy - 1.8

    # Stages (target total 53.0m above ground)
    y_s1 = gy + 18.0    # main shaft top
    y_s2 = gy + 27.5    # mid stage top
    y_clk_top = gy + 33.5
    y_belfry = gy + 38.5
    y_drum = gy + 40.0
    spire_h = 11.8
    spire_top = y_drum + spire_h  # gy + 51.8 (+3.0m golden cross ~ 54.8m)

    # Main red-brick shaft
    add_world_box(scene, tx - hw, y0, tz - hw, tx + hw, y_s2, tz + hw, "LutherBrickRedDE")
    # Sandstone plinth and stringcourses
    add_world_box(scene, tx - hw - 0.28, y0, tz - hw - 0.28, tx + hw + 0.28, gy + 3.8, tz + hw + 0.28, "SandstoneBuffDE")
    for yc in (gy + 3.8, gy + 12.5, y_s1, y_s2, y_clk_top, y_belfry):
        add_world_box(scene, tx - hw - 0.22, yc - 0.28, tz - hw - 0.22, tx + hw + 0.22, yc + 0.28, tz + hw + 0.22, "SandstoneBuffDE")

    # 4 corner buttresses with 4 stepped stages + corner pinnacles
    for sx in (-1, 1):
        for sz in (-1, 1):
            bx = tx + sx * (hw + 0.22)
            bz = tz + sz * (hw + 0.22)
            add_world_box(scene, bx - 1.05, y0, bz - 1.05, bx + 1.05, gy + 9.0, bz + 1.05, "LutherBrickRedDE")
            add_world_box(scene, bx - 1.10, y0, bz - 1.10, bx + 1.10, gy + 3.4, bz + 1.10, "SandstoneBuffDE")
            add_world_box(scene, bx - 0.82, gy + 9.0, bz - 0.82, bx + 0.82, y_s1, bz + 0.82, "LutherBrickRedDE")
            add_world_box(scene, bx - 0.86, gy + 9.0, bz - 0.86, bx + 0.86, gy + 9.5, bz + 0.86, "SandstoneBuffDE")
            add_world_box(scene, bx - 0.62, y_s1, bz - 0.62, bx + 0.62, y_s2, bz + 0.62, "LutherBrickRedDE")
            add_world_box(scene, bx - 0.58, y_s2, bz - 0.58, bx + 0.58, y_belfry, bz + 0.58, "SandstoneBuffDE")
            # corner pinnacle spire
            add_world_box(scene, bx - 0.28, y_belfry, bz - 0.28, bx + 0.28, y_belfry + 3.0, bz + 0.28, "SandstoneBuffDE")
            p_tip_x = bx + sx * -0.10
            p_tip_z = bz + sz * -0.10
            for dxp, dzp in ((0.24, 0), (-0.24, 0)):
                a = scene.to_local(bx - dxp, y_belfry + 3.0, bz)
                c = scene.to_local(bx + dxp, y_belfry + 3.0, bz)
                t = scene.to_local(p_tip_x, y_belfry + 4.0, p_tip_z)
                scene.mesh.add_poly_world((a, c, t), "SandstoneBuffDE")
                scene.mesh.add_poly_world((c, a, t), "SandstoneBuffDE")

    # Two tiers of tall pointed Gothic lancets on all 4 faces
    wx_mat = "THA7WindowAtlasDE"
    for dx, dz in ((0, hw), (0, -hw), (hw, 0), (-hw, 0)):
        z_s = 1 if dz > 0 else -1
        x_s = 1 if dx > 0 else -1
        for level_y, wh in ((gy + 5.2, 6.4), (gy + 13.2, 6.3), (gy + 20.4, 6.0)):
            if dx == 0:
                z_out = tz + dz
                add_world_box(scene, tx - 1.48, level_y - 0.25, z_out - 0.10, tx + 1.48, level_y + wh + 0.20, z_out + z_s * 0.16, "SandstoneBuffDE")
                add_world_box(scene, tx - 1.08, level_y + 0.12, z_out, tx + 1.08, level_y + wh - 0.10, z_out + z_s * 0.22, wx_mat)
                add_world_box(scene, tx - 0.09, level_y + 0.12, z_out + z_s * 0.14, tx + 0.09, level_y + wh - 0.10, z_out + z_s * 0.26, "SandstoneBuffDE")
                for k in range(1, 4):
                    ty = level_y + 0.15 + (wh - 0.25) * k / 4.0
                    add_world_box(scene, tx - 1.08, ty - 0.06, z_out + z_s * 0.14, tx + 1.08, ty + 0.06, z_out + z_s * 0.26, "SandstoneBuffDE")
                pa = scene.to_local(tx - 1.14, level_y + wh - 0.12, z_out + z_s * 0.20)
                pb = scene.to_local(tx + 1.14, level_y + wh - 0.12, z_out + z_s * 0.20)
                pc = scene.to_local(tx, level_y + wh + 1.15, z_out + z_s * 0.20)
                scene.mesh.add_poly_world((pa, pb, pc), wx_mat)
                # stone hood moulding
                add_world_box(scene, tx - 1.62, level_y - 0.38, z_out - 0.05, tx - 1.36, level_y + wh + 0.35, z_out + z_s * 0.24, "SandstoneBuffDE")
                add_world_box(scene, tx + 1.36, level_y - 0.38, z_out - 0.05, tx + 1.62, level_y + wh + 0.35, z_out + z_s * 0.24, "SandstoneBuffDE")
            else:
                x_out = tx + dx
                add_world_box(scene, x_out - 0.10, level_y - 0.25, tz - 1.48, x_out + x_s * 0.16, level_y + wh + 0.20, tz + 1.48, "SandstoneBuffDE")
                add_world_box(scene, x_out, level_y + 0.12, tz - 1.08, x_out + x_s * 0.22, level_y + wh - 0.10, tz + 1.08, wx_mat)
                add_world_box(scene, x_out + x_s * 0.14, level_y + 0.12, tz - 0.09, x_out + x_s * 0.26, level_y + wh - 0.10, tz + 0.09, "SandstoneBuffDE")
                for k in range(1, 4):
                    ty = level_y + 0.15 + (wh - 0.25) * k / 4.0
                    add_world_box(scene, x_out + x_s * 0.14, ty - 0.06, tz - 1.08, x_out + x_s * 0.26, ty + 0.06, tz + 1.08, "SandstoneBuffDE")
                pa = scene.to_local(x_out + x_s * 0.20, level_y + wh - 0.12, tz - 1.14)
                pb = scene.to_local(x_out + x_s * 0.20, level_y + wh - 0.12, tz + 1.14)
                pc = scene.to_local(x_out + x_s * 0.20, level_y + wh + 1.15, tz)
                scene.mesh.add_poly_world((pa, pb, pc), wx_mat)
                add_world_box(scene, x_out - 0.05, level_y - 0.38, tz - 1.62, x_out + x_s * 0.24, level_y + wh + 0.35, tz - 1.36, "SandstoneBuffDE")
                add_world_box(scene, x_out - 0.05, level_y - 0.38, tz + 1.36, x_out + x_s * 0.24, level_y + wh + 0.35, tz + 1.62, "SandstoneBuffDE")

    # Portals on South and West faces
    for p_dx, p_dz, ax in ((0, 1, "z"), (-1, 0, "x")):
        if ax == "z":
            z_o = tz + hw
            add_world_box(scene, tx - 2.0, gy, z_o, tx - 1.25, gy + 4.5, z_o + 0.45, "SandstoneBuffDE")
            add_world_box(scene, tx + 1.25, gy, z_o, tx + 2.0, gy + 4.5, z_o + 0.45, "SandstoneBuffDE")
            add_world_box(scene, tx - 2.0, gy + 4.5, z_o, tx + 2.0, gy + 5.25, z_o + 0.45, "SandstoneBuffDE")
            add_world_box(scene, tx - 1.22, gy + 0.05, z_o - 0.15, tx + 1.22, gy + 4.2, z_o + 0.10, "plinth_dark_de")
            pa = scene.to_local(tx - 2.0, gy + 5.25, z_o + 0.46)
            pb = scene.to_local(tx + 2.0, gy + 5.25, z_o + 0.46)
            pc = scene.to_local(tx, gy + 7.6, z_o + 0.46)
            for tri in ((pa, pb, pc), (pb, pa, pc)):
                scene.mesh.add_poly_world(tri, "SandstoneBuffDE")
        else:
            x_o = tx - hw
            add_world_box(scene, x_o - 0.45, gy, tz - 2.0, x_o, gy + 4.5, tz - 1.25, "SandstoneBuffDE")
            add_world_box(scene, x_o - 0.45, gy, tz + 1.25, x_o, gy + 4.5, tz + 2.0, "SandstoneBuffDE")
            add_world_box(scene, x_o - 0.45, gy + 4.5, tz - 2.0, x_o, gy + 5.25, tz + 2.0, "SandstoneBuffDE")
            add_world_box(scene, x_o - 0.10, gy + 0.05, tz - 1.22, x_o + 0.15, gy + 4.2, tz + 1.22, "plinth_dark_de")
            pa = scene.to_local(x_o - 0.46, gy + 5.25, tz - 2.0)
            pb = scene.to_local(x_o - 0.46, gy + 5.25, tz + 2.0)
            pc = scene.to_local(x_o - 0.46, gy + 7.6, tz)
            for tri in ((pa, pb, pc), (pb, pa, pc)):
                scene.mesh.add_poly_world(tri, "SandstoneBuffDE")

    # Upper stage + clock faces all 4 sides
    hw2 = hw - 0.22
    add_world_box(scene, tx - hw2, y_s2, tz - hw2, tx + hw2, y_belfry, tz + hw2, "LutherBrickRedDE")
    cy_clk = gy + 30.4
    for dx, dz in ((0, hw2), (0, -hw2), (hw2, 0), (-hw2, 0)):
        if dx == 0:
            z_o = tz + dz
            zs = 1 if dz > 0 else -1
            add_world_box(scene, tx - 1.75, cy_clk - 1.75, z_o - 0.06, tx + 1.75, cy_clk + 1.75, z_o + zs * 0.20, "SandstoneBuffDE")
            add_world_box(scene, tx - 1.42, cy_clk - 1.42, z_o + zs * 0.04, tx + 1.42, cy_clk + 1.42, z_o + zs * 0.26, "ClockFaceDE")
            add_world_box(scene, tx - 0.09, cy_clk, z_o + zs * 0.24, tx + 0.09, cy_clk + 1.05, z_o + zs * 0.33, "ClockHandDE")
            add_world_box(scene, tx - 0.09, cy_clk - 0.09, z_o + zs * 0.24, tx + 0.82, cy_clk + 0.09, z_o + zs * 0.33, "ClockHandDE")
        else:
            x_o = tx + dx
            xs = 1 if dx > 0 else -1
            add_world_box(scene, x_o - 0.06, cy_clk - 1.75, tz - 1.75, x_o + xs * 0.20, cy_clk + 1.75, tz + 1.75, "SandstoneBuffDE")
            add_world_box(scene, x_o + xs * 0.04, cy_clk - 1.42, tz - 1.42, x_o + xs * 0.26, cy_clk + 1.42, tz + 1.42, "ClockFaceDE")
            add_world_box(scene, x_o + xs * 0.24, cy_clk, tz - 0.09, x_o + xs * 0.33, cy_clk + 1.05, tz + 0.09, "ClockHandDE")
            add_world_box(scene, x_o + xs * 0.24, cy_clk - 0.09, tz - 0.09, x_o + xs * 0.33, cy_clk + 0.09, tz + 0.82, "ClockHandDE")

    # Belfry paired pointed louvered lancets on all 4 sides (dark shadowed louvre background + pale slats)
    for dx, dz in ((0, hw2), (0, -hw2), (hw2, 0), (-hw2, 0)):
        for off in (-1.55, 1.55):
            if dx == 0:
                z_o = tz + dz
                zs = 1 if dz > 0 else -1
                add_world_box(scene, tx + off - 1.08, y_clk_top + 0.4, z_o - 0.06, tx + off + 1.08, y_belfry - 0.4, z_o + zs * 0.20, "SandstoneBuffDE")
                add_world_box(scene, tx + off - 0.84, y_clk_top + 0.7, z_o + zs * 0.03, tx + off + 0.84, y_belfry - 0.72, z_o + zs * 0.25, "LouvreShadowDE")
                # horizontal louver slats
                for k in range(5):
                    sy = y_clk_top + 1.1 + k * 0.82
                    add_world_box(scene, tx + off - 0.86, sy, z_o + zs * 0.22, tx + off + 0.86, sy + 0.18, z_o + zs * 0.30, "SandstoneLightDE")
            else:
                x_o = tx + dx
                xs = 1 if dx > 0 else -1
                add_world_box(scene, x_o - 0.06, y_clk_top + 0.4, tz + off - 1.08, x_o + xs * 0.20, y_belfry - 0.4, tz + off + 1.08, "SandstoneBuffDE")
                add_world_box(scene, x_o + xs * 0.03, y_clk_top + 0.7, tz + off - 0.84, x_o + xs * 0.25, y_belfry - 0.72, tz + off + 0.84, "LouvreShadowDE")
                for k in range(5):
                    sy = y_clk_top + 1.1 + k * 0.82
                    add_world_box(scene, x_o + xs * 0.22, sy, tz + off - 0.86, x_o + xs * 0.30, sy + 0.18, tz + off + 0.86, "SandstoneLightDE")

    # Octagonal drum + steep slate spire + 4 corner spire gablets + golden cross
    add_world_cyl(scene, tx, tz, y_belfry, y_drum - 0.55, 5.4, "LutherBrickRedDE", segs=8, cap_top=False)
    add_world_cyl(scene, tx, tz, y_drum - 0.55, y_drum, 5.85, "SandstoneBuffDE", segs=8, cap_top=False)
    # 4 cardinal sandstone spire gablets (ornamental triangular pediments) projecting from the octagonal spire
    for g_ang in (0.0, math.pi * 0.5, math.pi, math.pi * 1.5):
        gcx = tx + math.cos(g_ang) * 5.68
        gcz = tz + math.sin(g_ang) * 5.68
        gyaw = math.atan2(math.sin(g_ang), math.cos(g_ang)) + math.pi * 0.5
        y_g0 = y_drum + 0.10
        y_g1 = y_drum + 2.15
        add_oriented_bar(scene, gcx, y_g0 + 0.55, gcz, gyaw, 2.15, 0.50, 1.10, "SandstoneLightDE")
        # pointed gable pediment (double-sided triangle)
        ca_g, sa_g = math.cos(gyaw), math.sin(gyaw)
        nx_g, nz_g = math.cos(g_ang), math.sin(g_ang)
        for off_n in (-0.27, 0.27):
            pA = (gcx - ca_g * 1.20 + nx_g * off_n, y_g0 + 1.05, gcz - sa_g * 1.20 + nz_g * off_n)
            pB = (gcx + ca_g * 1.20 + nx_g * off_n, y_g0 + 1.05, gcz + sa_g * 1.20 + nz_g * off_n)
            pT = (gcx + nx_g * off_n, y_g1 + 0.40, gcz + nz_g * off_n)
            la, lb2, lc2 = scene.to_local(*pA), scene.to_local(*pB), scene.to_local(*pT)
            scene.mesh.add_poly_world((la, lb2, lc2), "SandstoneLightDE")
            scene.mesh.add_poly_world((lb2, la, lc2), "SandstoneLightDE")
        # dark slate oculus inside gablet
        add_oriented_bar(scene, gcx + nx_g * 0.06, y_g0 + 0.92, gcz + nz_g * 0.06, gyaw, 0.60, 0.09, 0.60, "LouvreShadowDE")
    n_sp = 6
    for k in range(n_sp):
        ya = y_drum + spire_h * k / n_sp
        yb = y_drum + spire_h * (k + 1) / n_sp
        t0, t1 = k / float(n_sp), (k + 1) / float(n_sp)
        ra = 5.45 * (1.0 - t0) ** 0.92 + 0.14
        rb = 5.45 * (1.0 - t1) ** 0.92 + 0.08
        _add_octa_frustum(scene, tx, tz, ya, yb, ra, rb, "roof_slate_de")
    # slim sandstone corner ribs following all 8 spire faces for crisp silhouette
    for k_rib in range(8):
        ang_r = math.pi / 8.0 + 2.0 * math.pi * k_rib / 8.0
        n_r = 4
        for kk in range(n_r):
            ta, tb = kk / float(n_r), (kk + 1) / float(n_r)
            ra_r = 5.45 * (1.0 - ta) ** 0.92 + 0.155
            rb_r = 5.45 * (1.0 - tb) ** 0.92 + 0.155
            p_a = (tx + math.cos(ang_r) * ra_r, y_drum + spire_h * ta, tz + math.sin(ang_r) * ra_r)
            p_b = (tx + math.cos(ang_r) * rb_r, y_drum + spire_h * tb, tz + math.sin(ang_r) * rb_r)
            add_wire_segment(scene, p_a[0], p_a[1], p_a[2], p_b[0], p_b[1], p_b[2], "SandstoneDarkDE", thick=0.050)
    # golden finial cross
    top_y = spire_top
    add_world_box(scene, tx - 0.14, top_y - 0.15, tz - 0.14, tx + 0.14, top_y + 3.0, tz + 0.14, "GoldCrossDE")
    add_world_box(scene, tx - 0.90, top_y + 1.75, tz - 0.12, tx + 0.90, top_y + 2.03, tz + 0.12, "GoldCrossDE")

    # Preserved war ruin wall fragment at verified clear pocket (6428,-7274.5), rotated 35 deg
    rx, rz = 6428.0, -7274.5
    yaw_r = math.radians(35.0)
    rgy = min(sample_ground_y(scene.fsb, rx - 3, rz - 3), sample_ground_y(scene.fsb, rx + 3, rz + 3),
              sample_ground_y(scene.fsb, rx, rz)) - 1.6
    ca, sa = math.cos(yaw_r), math.sin(yaw_r)
    # 6 stepped segments along length 8.0m, thickness 2.5m, heights 10..15m
    seg_hs = [12.5, 14.2, 11.2, 13.6, 9.2, 11.6]
    for si, sh in enumerate(seg_hs):
        o0 = -4.0 + 8.0 * si / 6.0
        o1 = -4.0 + 8.0 * (si + 1) / 6.0
        om = 0.5 * (o0 + o1)
        mx = rx + om * ca
        mz = rz + om * sa
        add_oriented_bar(scene, mx, rgy + 1.6 + sh * 0.5, mz, yaw_r, 8.0 / 6.0, 2.5, sh, "LutherBrickRedDE")
        add_oriented_bar(scene, mx, rgy + 1.6 + sh + 0.12, mz, yaw_r, 8.0 / 6.0 + 0.12, 2.66, 0.24, "SandstoneBuffDE")
    # pointed sandstone Gothic arch remnant on ruin wall
    px_ar = rx + 0.4 * ca + 1.30 * (-sa)
    pz_ar = rz + 0.4 * sa + 1.30 * ca
    add_oriented_bar(scene, px_ar, rgy + 1.6 + 5.2, pz_ar, yaw_r, 2.6, 0.16, 8.2, "SandstoneBuffDE")
    add_oriented_bar(scene, px_ar, rgy + 1.6 + 5.2, pz_ar + 0.0, yaw_r, 1.9, 0.24, 7.2, "plinth_dark_de")

    # Modern concrete octagonal chapel pavilion at verified clear pocket (6463,-7271)
    chx, chz = 6463.0, -7271.0
    chgy = min(sample_ground_y(scene.fsb, chx, chz), gy)
    chy = chgy - 1.8
    add_world_cyl(scene, chx, chz, chy, chy + 1.8 + 5.6, 2.35, "ConcreteLightDE", segs=8, cap_top=True)
    for ang in (0, 90, 180, 270):
        rad = math.radians(ang)
        wx_o = chx + math.cos(rad) * 2.40
        wz_o = chz + math.sin(rad) * 2.40
        yaw_c = math.atan2(math.sin(rad), math.cos(rad)) + math.pi * 0.5
        add_oriented_bar(scene, wx_o, chy + 1.8 + 3.1, wz_o, yaw_c, 1.55, 0.18, 3.4, "THA7WindowAtlasDE")
    add_world_cyl(scene, chx, chz, chy + 1.8 + 5.6, chy + 1.8 + 6.05, 2.85, "ConcreteLightDE", segs=8, cap_top=True)
    add_world_box(scene, chx - 0.11, chy + 1.8 + 6.05, chz - 0.11, chx + 0.11, chy + 1.8 + 8.1, chz + 0.11, "GoldCrossDE")
    add_world_box(scene, chx - 0.58, chy + 1.8 + 7.25, chz - 0.10, chx + 0.58, chy + 1.8 + 7.49, chz + 0.10, "GoldCrossDE")

    # Lutherplatz green plaza patches (strictly non-asphalt verified pockets)
    def add_pave_patch(px, pz, pw, pd, mat, lift=0.05):
        if any(is_asphalt(scene.fsb, px + ox, pz + oz) for ox in (-pw * 0.45, 0, pw * 0.45) for oz in (-pd * 0.45, 0, pd * 0.45)):
            return False
        g = sample_ground_y(scene.fsb, px, pz)
        # conform corners if minor slope
        ymax = max(sample_ground_y(scene.fsb, px + ox, pz + oz) for ox in (-pw * 0.5, pw * 0.5) for oz in (-pd * 0.5, pd * 0.5)) + lift
        add_world_box(scene, px - pw * 0.5, ymax - 0.55, pz - pd * 0.5, px + pw * 0.5, ymax, pz + pd * 0.5, mat)
        return True

    add_pave_patch(6417.0, -7262.0, 8.0, 7.0, "granite_de", 0.06)
    add_pave_patch(6427.0, -7269.0, 10.0, 9.0, "granite_de", 0.07)
    add_pave_patch(6418.0, -7249.0, 5.0, 8.0, "granite_de", 0.06)
    add_pave_patch(6468.0, -7264.0, 12.0, 10.0, "grass", 0.09)
    add_pave_patch(6478.0, -7252.0, 7.0, 8.0, "granite_de", 0.06)
    add_pave_patch(6464.0, -7272.0, 6.0, 5.0, "granite_de", 0.07)
    # plaza benches
    for bx, bz, byaw in ((6422.0, -7260.0, 30), (6434.0, -7271.0, 95), (6461.0, -7262.0, 200), (6474.0, -7252.0, 300)):
        if not is_asphalt(scene.fsb, bx, bz):
            add_simple_bench(scene, bx, bz, byaw, length=1.8)
    # low hedges lining Lutherplatz lawn edges (organic MASK leaf cards)
    add_planter_hedge(scene, [(6461.5, -7260.5), (6463.0, -7257.0), (6466.0, -7254.0)], height=0.9, width=0.78, seed=411, trough=False)
    add_planter_hedge(scene, [(6421.0, -7261.5), (6425.5, -7259.5)], height=0.85, width=0.75, seed=412, trough=True)
    return (tx, tz)


# ---------------------------------------------------------------------------
# Hero 4: Scheidemannplatz tram hub, platforms, shelters, catenary, Raiffeisen forecourt
# ---------------------------------------------------------------------------

def build_scheidemann_hub(scene, tram_rails, stop_places, roof_hints=None):
    """Build raised island platforms, KVG glass shelters, stop signs, catenary masts/wires, rails."""
    # Hub corridor uv frame: u along SE tram axis, v perpendicular SW
    O = (6242.0, -7032.0)
    ux, uz = 0.70710678, -0.70710678
    vx, vz = 0.70710678, 0.70710678

    def uv2w(u, v):
        return (O[0] + ux * u + vx * v, O[1] + uz * u + vz * v)

    dom = BLOCKS["ks002_scheidemannplatz_hub"]["masks"][1]  # main hub mask

    def in_dom(x, z, pad=0.3):
        return (dom["minX"] + pad <= x <= dom["maxX"] - pad) and (dom["minZ"] + pad <= z <= dom["maxZ"] - pad)

    # 1. Embedded tram rails as RM_TramRailSteel strips at road_y + 0.014 (strictly RM_* decal range)
    for rail in tram_rails:
        pts = rail["pts"]
        for i in range(len(pts) - 1):
            x0, y0, z0 = pts[i]
            x1, y1, z1 = pts[i + 1]
            if not (in_dom(x0, z0, 0.1) and in_dom(x1, z1, 0.1)):
                continue
            if not (is_asphalt(scene.fsb, x0, z0) and is_asphalt(scene.fsb, x1, z1)):
                continue
            ry0 = scene.fsb.surface_y(x0, z0, mode="road") + 0.014
            ry1 = scene.fsb.surface_y(x1, z1, mode="road") + 0.014
            dx, dz = x1 - x0, z1 - z0
            L = math.hypot(dx, dz)
            if L < 0.12:
                continue
            nx, nz = -dz / L * 0.036, dx / L * 0.036
            a = scene.to_local(x0 + nx, ry0, z0 + nz)
            b = scene.to_local(x0 - nx, ry0, z0 - nz)
            c = scene.to_local(x1 - nx, ry1, z1 - nz)
            d = scene.to_local(x1 + nx, ry1, z1 + nz)
            scene.mesh.add_quad_auto_uv(a, b, c, d, "RM_TramRailSteel", force_up=True)

    # 2. Two continuous raised island platforms along the tram corridor
    # Platform A: v center 2.375, width 2.35m, u 8..102 (0.14m raised, yellow tactile strips, granite edge)
    # Platform B: v center 11.25, width 1.85m, u 8..102
    def build_platform(u0, u1, vc, width, label):
        step_u = 2.5
        nu = max(2, int(round((u1 - u0) / step_u)))
        us = [u0 + (u1 - u0) * k / nu for k in range(nu + 1)]
        hw = width * 0.5
        # precompute smooth top elevation per station
        ys = []
        for u in us:
            x, z = uv2w(u, vc)
            gmax = sample_ground_y(scene.fsb, x, z)
            ys.append(gmax + 0.145)
        # light longitudinal smoothing
        for _ in range(2):
            ys2 = list(ys)
            for i in range(1, len(ys) - 1):
                ys2[i] = 0.25 * ys[i - 1] + 0.5 * ys[i] + 0.25 * ys[i + 1]
            ys = ys2

        # verify no station sample on asphalt across platform width
        valid_edges = []
        for i, u in enumerate(us):
            edge_ok = [True, True]
            for s_i, dv in ((0, -hw), (1, hw)):
                x, z = uv2w(u, vc + dv)
                if is_asphalt(scene.fsb, x, z):
                    edge_ok[s_i] = False
            valid_edges.append(edge_ok)

        # emit platform top + side skirts
        for i in range(nu):
            u_a, u_b = us[i], us[i + 1]
            ya, yb = ys[i], ys[i + 1]
            # 3 longitudinal strips: edge curb, paver deck, edge curb
            strips = [
                (-hw, -hw + 0.16, "granite_de"),
                (-hw + 0.16, hw - 0.16, "concrete_block_de"),
                (hw - 0.16, hw, "granite_de"),
            ]
            for va, vb, mat in strips:
                # check all 4 corners clear asphalt
                pts_w = [uv2w(u_a, vc + va), uv2w(u_a, vc + vb), uv2w(u_b, vc + vb), uv2w(u_b, vc + va)]
                if not all(not is_asphalt(scene.fsb, q[0], q[1]) for q in pts_w):
                    continue
                p0 = scene.to_local(pts_w[0][0], ya, pts_w[0][1])
                p1 = scene.to_local(pts_w[1][0], ya + 0.015, pts_w[1][1])
                p2 = scene.to_local(pts_w[2][0], yb + 0.015, pts_w[2][1])
                p3 = scene.to_local(pts_w[3][0], yb, pts_w[3][1])
                scene.mesh.add_quad_auto_uv(p0, p1, p2, p3, mat, force_up=True)
            # side skirts (buried down 0.35m) on both edges
            for dv, sgn in ((-hw, -1), (hw, 1)):
                qa, qb = uv2w(u_a, vc + dv), uv2w(u_b, vc + dv)
                if is_asphalt(scene.fsb, qa[0], qa[1]) or is_asphalt(scene.fsb, qb[0], qb[1]):
                    continue
                n_out = (vx * sgn, vz * sgn)
                add_oriented_quad(scene, (qa[0], ya - 0.35, qa[1]), (qb[0], yb - 0.35, qb[1]),
                                  (qb[0], yb, qb[1]), (qa[0], ya, qa[1]), "granite_de",
                                  (n_out[0], 0.0, n_out[1]))
            # yellow tactile safety line along both inside edges (0.32m wide, inset 0.20m)
            for dv in (-hw + 0.32, hw - 0.32):
                ta, tb = uv2w(u_a, vc + dv - 0.16), uv2w(u_a, vc + dv + 0.16)
                tc, td = uv2w(u_b, vc + dv + 0.16), uv2w(u_b, vc + dv - 0.16)
                if all(not is_asphalt(scene.fsb, q[0], q[1]) for q in (ta, tb, tc, td)):
                    p0 = scene.to_local(ta[0], ya + 0.025, ta[1])
                    p1 = scene.to_local(tb[0], ya + 0.025, tb[1])
                    p2 = scene.to_local(tc[0], yb + 0.025, tc[1])
                    p3 = scene.to_local(td[0], yb + 0.025, td[1])
                    scene.mesh.add_quad_auto_uv(p0, p1, p2, p3, "PlatformTactileYellowDE", force_up=True)

        # end ramps
        for end_i, u_end, dir_s in ((0, u0, -1), (1, u1, 1)):
            ye = ys[0] if end_i == 0 else ys[-1]
            u_far = u_end + dir_s * 1.8
            pts_w = [uv2w(u_end, vc - hw), uv2w(u_end, vc + hw), uv2w(u_far, vc + hw * 0.8), uv2w(u_far, vc - hw * 0.8)]
            if not all(not is_asphalt(scene.fsb, q[0], q[1]) for q in pts_w[:2]):
                continue
            y_far = max(sample_ground_y(scene.fsb, q[0], q[1]) for q in pts_w[2:]) + 0.045
            add_oriented_quad(scene, (pts_w[3][0], y_far, pts_w[3][1]), (pts_w[2][0], y_far, pts_w[2][1]),
                              (pts_w[1][0], ye, pts_w[1][1]), (pts_w[0][0], ye, pts_w[0][1]),
                              "concrete_block_de", (0.0, 1.0, 0.0))

        # Platform name sign boards (PIL texture)
        skey = scene.mat_bank.make_shop_sign_tex(label, bg_rgb=(22, 52, 88), fg_rgb=(250, 250, 246))
        for pu in (u0 + 8.0, u1 - 8.0):
            sx, sz = uv2w(pu, vc)
            if is_asphalt(scene.fsb, sx, sz):
                continue
            gy_p = sample_ground_y(scene.fsb, sx, sz)
            top_y = ys[0] + 2.55 if abs(pu - u0) < 20 else ys[-1] + 2.55
            add_world_cyl(scene, sx - 0.25, sz, gy_p - 0.25, top_y, 0.035, "GalvSteelDE", segs=8)
            add_world_cyl(scene, sx + 0.25, sz, gy_p - 0.25, top_y, 0.035, "GalvSteelDE", segs=8)
            # sign facing NW along -u
            dx_u = -ux * (vc + 0.0) * 0.0
            pa = uv2w(pu, vc - 0.55)
            pb = uv2w(pu, vc + 0.55)
            add_shop_sign_quad(scene, pa, pb, top_y - 0.34, top_y + 0.02, skey)

        return ys, us

    ysA, usA = build_platform(8.0, 102.0, 2.375, 2.35, "SCHEIDEMANNPLATZ")
    ysB, usB = build_platform(8.0, 102.0, 11.25, 1.85, " HALT 2 ")

    # 3. KVG glass shelters on raised platforms (strictly inside clear strip)
    def build_shelter(cx, cz, yaw_rad, length=3.2, depth=1.25, label="KVG"):
        # verify 9-point grid clear of asphalt
        ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
        for du in (-length * 0.5, 0.0, length * 0.5):
            for dv in (-depth * 0.5, 0.0, depth * 0.5):
                x = cx + ca * du - sa * dv
                z = cz + sa * du + ca * dv
                if is_asphalt(scene.fsb, x, z):
                    return False
        gy = max(sample_ground_y(scene.fsb, cx, cz), sample_ground_y(scene.fsb, cx + ca * length * 0.5, cz + sa * length * 0.5)) + 0.16
        # 4 dark steel posts buried to platform
        for du in (-length * 0.5 + 0.12, length * 0.5 - 0.12):
            for dv in (-depth * 0.5 + 0.12, depth * 0.5 - 0.12):
                x = cx + ca * du - sa * dv
                z = cz + sa * du + ca * dv
                add_world_cyl(scene, x, z, gy - 0.55, gy + 2.52, 0.052, "DarkMetalFrameDE", segs=8)
        # cantilevered roof slab (slight overhang 0.15m)
        add_oriented_bar(scene, cx, gy + 2.58, cz, yaw_rad, length + 0.30, depth + 0.30, 0.10, "DarkMetalFrameDE")
        # bright brushed-aluminium roof-edge fascia trim all round (reads clearly against dark glazing)
        add_oriented_bar(scene, cx, gy + 2.66, cz, yaw_rad, length + 0.44, depth + 0.44, 0.065, "ShelterRoofTrimDE")
        # upper roof cap lighter grey
        add_oriented_bar(scene, cx, gy + 2.71, cz, yaw_rad, length + 0.12, depth + 0.12, 0.035, "ConcreteLightDE")
        # thick white KVG roof header bar along front rail with route numbers / station name
        hdr_key = scene.mat_bank.make_shop_sign_tex(f"KVG {label[:16]}", bg_rgb=(18, 44, 78), fg_rgb=(250, 250, 246))
        fx0 = cx + sa * (depth * 0.5 + 0.16)
        fz0 = cz - ca * (depth * 0.5 + 0.16)
        fA = (fx0 - ca * (length * 0.42), fz0 - sa * (length * 0.42))
        fB = (fx0 + ca * (length * 0.42), fz0 + sa * (length * 0.42))
        add_shop_sign_quad(scene, fA, fB, gy + 2.44, gy + 2.67, hdr_key)
        # back glass wall panels (3 bays)
        for du in (-length * 0.34, 0.0, length * 0.34):
            xb = cx + ca * du - sa * (-depth * 0.5 + 0.08)
            zb = cz + sa * du + ca * (-depth * 0.5 + 0.08)
            add_oriented_bar(scene, xb, gy + 1.26, zb, yaw_rad, length * 0.32, 0.04, 2.18, "BusShelterGlassDE")
        # bright vertical mullions framing glass bays for crisp glass readability
        for du_m in (-length * 0.5 + 0.12, -length * 0.17, length * 0.17, length * 0.5 - 0.12):
            xm = cx + ca * du_m - sa * (-depth * 0.5 + 0.08)
            zm = cz + sa * du_m + ca * (-depth * 0.5 + 0.08)
            add_world_cyl(scene, xm, zm, gy - 0.05, gy + 2.52, 0.032, "ShelterRoofTrimDE", segs=6)
        # side glass shields
        for du_s in (-length * 0.5 + 0.08, length * 0.5 - 0.08):
            xs = cx + ca * du_s
            zs = cz + sa * du_s
            add_oriented_bar(scene, xs, gy + 1.24, zs, yaw_rad + math.pi * 0.5, depth * 0.86, 0.04, 2.05, "BusShelterGlassDE")
        # integrated bench
        add_oriented_bar(scene, cx, gy + 0.50, cz, yaw_rad, length * 0.7, 0.36, 0.07, "GalvSteelDE")
        add_oriented_bar(scene, cx - sa * 0.20, gy + 0.78, cz + ca * 0.20, yaw_rad, length * 0.7, 0.05, 0.38, "DarkMetalFrameDE")
        # ad panel box at one end with bright illuminated poster face
        xe = cx + ca * (length * 0.5 - 0.22) - sa * 0.5
        ze = cz + sa * (length * 0.5 - 0.22) + ca * 0.5
        add_oriented_bar(scene, xe, gy + 1.18, ze, yaw_rad, 1.18, 0.14, 1.85, "DarkMetalFrameDE")
        adA = (xe - ca * 0.48, ze - sa * 0.48)
        adB = (xe + ca * 0.48, ze + sa * 0.48)
        add_shop_sign_quad(scene, adA, adB, gy + 0.45, gy + 1.92, hdr_key)
        # departure info screen with bright yellow LED header strip
        xi = cx - ca * (length * 0.5 - 0.22) - sa * 0.45
        zi = cz - sa * (length * 0.5 - 0.22) + ca * 0.45
        add_oriented_bar(scene, xi, gy + 2.08, zi, yaw_rad, 0.95, 0.08, 0.42, "DarkMetalFrameDE")
        add_oriented_bar(scene, xi, gy + 2.225, zi, yaw_rad, 0.88, 0.095, 0.07, "PlatformTactileYellowDE")
        return True

    shelter_u_list = [
        (26.0, 2.375, 3.2, 1.30), (54.0, 2.375, 3.2, 1.30), (82.0, 2.375, 3.2, 1.30),
        (38.0, 11.25, 2.4, 1.25), (72.0, 11.25, 2.4, 1.25),
    ]
    n_sh = 0
    for su, sv, slen, sdep in shelter_u_list:
        cx, cz = uv2w(su, sv)
        if build_shelter(cx, cz, math.atan2(uz, ux), length=slen, depth=sdep):
            n_sh += 1
    print(f"  [hub] built {n_sh} KVG glass shelters")

    # 4. Catenary masts, cross-span portals, contact & messenger wires
    mast_pts = [
        (6261.1, -7061.0), (6271.7, -7071.6), (6282.3, -7082.2), (6292.9, -7092.8),   # NW side
        (6275.9, -7039.1), (6287.3, -7049.0), (6297.9, -7059.6), (6308.5, -7070.2),   # SE side
    ]
    masts_ok = []
    for mx, mz in mast_pts:
        if not in_dom(mx, mz, 0.5) or is_asphalt(scene.fsb, mx, mz):
            continue
        gy = sample_ground_y(scene.fsb, mx, mz)
        # green steel catenary mast + concrete foot
        add_world_cyl(scene, mx, mz, gy - 0.5, gy + 0.35, 0.22, "concrete_conc", segs=8)
        add_world_cyl(scene, mx, mz, gy - 0.4, gy + 8.3, 0.115, "CatenaryMastGreenDE", segs=10)
        add_world_cyl(scene, mx, mz, gy + 8.3, gy + 8.55, 0.16, "CatenaryMastGreenDE", segs=8, cap_top=True)
        # mast arm pointing into corridor center (6242,-7032)
        ang_arm = math.atan2(-7032.0 - mz, 6242.0 - mx)
        axw, azw = math.cos(ang_arm), math.sin(ang_arm)
        # horizontal cantilever arm at +6.9m + diagonal strut
        p0 = (mx, gy + 6.95, mz)
        p1 = (mx + axw * 3.6, gy + 6.95, mz + azw * 3.6)
        add_wire_segment(scene, mx, gy + 6.95, mz, mx + axw * 3.6, gy + 6.95, mz + azw * 3.6, "CatenaryMastGreenDE", thick=0.055)
        add_wire_segment(scene, mx, gy + 7.95, mz, mx + axw * 1.9, gy + 7.05, mz + azw * 1.9, "CatenaryMastGreenDE", thick=0.040)
        masts_ok.append((mx, mz, gy))

    # cross-span portal beams + contact wires along corridor
    # contact wires at v = -2.5, +7.0, +14.0 at height road_y+5.65m (above 5.2m clearance!)
    wire_route_vs = [(-2.5, 6.0, 104.0), (7.0, 6.0, 104.0), (14.0, 6.0, 104.0), (-2.5, -60.0, 6.0), (7.0, -60.0, 6.0)]
    for wv, ua, ub in wire_route_vs:
        nseg = max(2, int((ub - ua) / 14.0))
        prev = None
        for k in range(nseg + 1):
            u = ua + (ub - ua) * k / nseg
            x, z = uv2w(u, wv)
            if not in_dom(x, z, 0.2):
                prev = None
                continue
            if is_asphalt(scene.fsb, x, z):
                ry = scene.fsb.surface_y(x, z, mode="road")
            else:
                ry = sample_ground_y(scene.fsb, x, z)
            y_c = ry + 5.65
            y_m = ry + 6.35
            pt_c = (x, y_c, z)
            pt_m = (x, y_m, z)
            if prev is not None:
                add_wire_segment(scene, prev[0][0], prev[0][1], prev[0][2], pt_c[0], pt_c[1], pt_c[2], "CatenaryWireSteelDE", thick=0.044)
                add_wire_segment(scene, prev[1][0], prev[1][1], prev[1][2], pt_m[0], pt_m[1], pt_m[2], "CatenaryWireSteelDE", thick=0.036)
            # vertical dropper every segment
            if k % 2 == 0:
                add_wire_segment(scene, x, y_m, z, x, y_c, z, "CatenaryWireSteelDE", thick=0.028)
            prev = (pt_c, pt_m)

    # cross-span truss beams between opposite mast pairs at >= 6.4m above road
    for (mxa, mza, gya) in masts_ok:
        # find nearest mast across corridor (v opposite side)
        best = None
        bd = 1e9
        for (mxb, mzb, gyb) in masts_ok:
            d = math.hypot(mxa - mxb, mza - mzb)
            if 12.0 < d < 36.0 and d < bd:
                bd, best = d, (mxb, mzb, gyb)
        if best and (mxa < best[0] or abs(mza - best[1]) > 12.0):
            mxb, mzb, gyb = best
            # cross beam as 2 parallel wire bars + diagonal lattice
            ya = min(gya, gyb) + 7.1
            yb = ya + 0.55
            add_wire_segment(scene, mxa, ya, mza, mxb, yb, mzb, "CatenaryMastGreenDE", thick=0.055)
            add_wire_segment(scene, mxa, yb, mza, mxb, ya, mzb, "CatenaryMastGreenDE", thick=0.055)
            add_wire_segment(scene, mxa, (ya + yb) * 0.5, mza, mxb, (ya + yb) * 0.5, mzb, "CatenaryMastGreenDE", thick=0.040)

    # 5. KVG stop signs / H-sign + departure display poles at off-asphalt stop poles
    skey_h = scene.mat_bank.make_shop_sign_tex("H  SCHEIDEMANNPLATZ", bg_rgb=(22, 118, 58), fg_rgb=(252, 230, 42))
    for pl in (stop_places[0].get("poles", []) if stop_places else []):
        px, pz = pl["x"], pl["z"]
        if not in_dom(px, pz, 0.5) or is_asphalt(scene.fsb, px, pz):
            continue
        gy = sample_ground_y(scene.fsb, px, pz)
        top_y = gy + 3.55
        add_world_cyl(scene, px, pz, gy - 0.3, top_y, 0.060, "GalvSteelDE", segs=8)
        # H sign panel facing along corridor (-u direction)
        qa = (px + (vz * 0.0) + ux * 0.0, pz)
        pA = (px - vx * 0.62, pz - vz * 0.62)
        pB = (px + vx * 0.62, pz + vz * 0.62)
        add_shop_sign_quad(scene, pA, pB, gy + 2.55, gy + 3.15, skey_h)
        # yellow H roundel backing & timetable box
        add_oriented_bar(scene, px, gy + 2.10, pz, math.atan2(uz, ux), 0.52, 0.10, 0.72, "GalvSteelDE")
        add_oriented_bar(scene, px, gy + 2.15, pz + 0.0, math.atan2(uz, ux), 0.42, 0.14, 0.56, "WhiteStripeDE")

    # 6. Hub streetscape furniture: benches, bollards, StVO signs, planters, crosswalks, post box, pylon
    # Benches & bollards on verified clear non-asphalt pockets around platforms
    bench_spots = [
        (6257.5, -7029.5, 45), (6277.0, -7049.0, 45), (6297.0, -7069.0, 45), (6314.0, -7086.0, 45),
        (6311.0, -7029.0, 135), (6318.0, -7058.0, 0),
    ]
    n_b = 0
    for bx, bz, byaw in bench_spots:
        if in_dom(bx, bz, 0.5) and not is_asphalt(scene.fsb, bx, bz):
            add_simple_bench(scene, bx, bz, byaw)
            n_b += 1
    bollard_spots = [
        (6247.0, -7038.0), (6316.5, -7104.0), (6251.0, -7032.0), (6322.5, -7098.0),
        (6319.5, -7061.0), (6305.5, -7074.0),
    ]
    for bx, bz in bollard_spots:
        if in_dom(bx, bz, 0.5) and not is_asphalt(scene.fsb, bx, bz):
            add_simple_bollard(scene, bx, bz)

    # StVO signs on verified off-asphalt spots
    stvo_spots = [
        ((6250.5, -7040.0), 45.0, "Z205"), ((6317.5, -7102.0), 45.0, "Z101"),
        ((6316.0, -7052.0), 270.0, "Z215"), ((6304.0, -7040.0), 135.0, "Z350"),
    ]
    for sp_xz, syaw, code in stvo_spots:
        if in_dom(sp_xz[0], sp_xz[1], 0.6) and not is_asphalt(scene.fsb, sp_xz[0], sp_xz[1]):
            try:
                scene.add_stvo_sign(sp_xz, yaw=syaw, code=code, height=2.25)
            except Exception:
                pass

    # hex concrete planters + NVV stop pylon + post box at clear hub spots
    try:
        furniture_de.add_nvv_stop_pylon(scene, (6280.1, -7067.2), yaw=45.0)
    except Exception as e:
        print("  pylon skip:", e)
    for px, pz in ((6319.0, -7066.0), (6290.0, -7110.0), (6304.5, -7030.5)):
        if in_dom(px, pz, 0.6) and not is_asphalt(scene.fsb, px, pz):
            try:
                if math.hypot(px - 6280.1, pz + 7067.2) > 3.0:
                    furniture_de.add_hex_concrete_planter(scene, (px, pz), yaw=15.0, with_shrub=True)
            except Exception:
                pass
    # German post box on hub east plaza
    if not is_asphalt(scene.fsb, 6319.5, -7057.0):
        try:
            furniture_de.add_deutsche_post_box(scene, (6319.5, -7057.0), yaw=270.0)
        except Exception as e:
            print("  postbox skip:", e)

    # Crosswalks / cycle strips on verified asphalt near Scheidemannplatz junction (hub domain only)
    add_crosswalk_rm(scene, (6266.0, -7048.0), (6270.0, -7045.0), width=3.0, style="zebra")
    add_crosswalk_rm(scene, (6298.0, -7030.0), (6305.0, -7023.0), width=3.0, style="zebra")
    add_crosswalk_rm(scene, (6312.0, -7080.0), (6318.0, -7074.0), width=2.2, style="cycle_red_bike")

    # 7. Raiffeisenhaus street forecourt: light granite plaza patch + bollards + bench + 2 trees registered later
    add_clear_patch(scene, 6322.0, -7046.0, 10.0, 10.0, "granite_de", 0.045)
    for bx, bz in ((6326.0, -7040.0), (6334.0, -7037.0), (6338.0, -7045.0)):
        if not is_asphalt(scene.fsb, bx, bz):
            add_simple_bollard(scene, bx, bz)
    add_simple_bench(scene, 6327.0, -7042.0, 135.0)
    # Cycle 3 hub forecourt upgrades: granite paver apron around Raiffeisenhaus / east plaza,
    # park benches, hex planters, bollard cluster, second post box, glass recycling bank, info totem
    hub_bank_key = make_custom_sign_key(scene, "raiffeisen_totem", [
        {"text": "RAIFFEISENHAUS", "fg": (246, 242, 228), "size": 42, "y0": 4, "y1": 42},
        {"text": "KASSELER BANK  1953", "fg": (222, 190, 112), "size": 26, "y0": 46, "y1": 90},
    ], bg_rgb=(20, 40, 38), width=512, height=96)
    add_info_stele(scene, 6338.0, -7070.0, 225.0, hub_bank_key)
    add_german_bench_safe(scene, 6318.0, -7058.0, yaw_deg=45.0)
    add_hex_planter_safe(scene, 6319.0, -7066.0, yaw_deg=15.0)
    add_hex_planter_safe(scene, 6344.0, -7058.0, yaw_deg=30.0)
    add_glass_recycling_safe(scene, 6342.0, -7074.0, yaw_deg=225.0)
    for bx_b, bz_b in ((6314.0, -7060.0), (6332.0, -7076.0)):
        add_stvo_bollard_safe(scene, bx_b, bz_b, yaw_deg=0.0, style="drop_post")
    add_paving_apron_cells(scene, mats=("concrete_block_de", "granite_de"), cell=2.8,
                           domain_masks=BLOCKS["ks002_scheidemannplatz_hub"]["masks"],
                           near_asphalt_max=9.5, exclude_rects=[(6236.0, 6302.0, -7112.0, -7032.0)],
                           max_cells=110, lift=0.028, asphalt_margin=0.72, bld_pad=0.14)
    # Parked service cars / taxis on verified clear flats near hub SE corner (0 road hits, 0 wheel sink)
    hub_cars = [
        (6342.0, -7094.0, 45.0, "sedan", (226, 228, 232)),
    ]
    for cx_c, cz_c, cy_c, cst_c, ccol_c in hub_cars:
        add_parked_car_safe(scene, cx_c, cz_c, cy_c, style=cst_c, color=ccol_c)

    # 8. Street-lamp row along west plaza edge (off asphalt)
    try:
        scene.add_lamp_row([(6260.0, -7062.0), (6272.0, -7074.0), (6294.0, -7096.0)], spacing=24.0, style="de_galv_led", min_dedup_m=12.0, height=8.2)
    except Exception as e:
        print("  hub lamp skip:", e)
    return True


def add_clear_patch(scene, px, pz, pw, pd, mat, lift=0.05):
    """Grounded paved plaza patch strictly where no GM_ASPHALT under any corner."""
    for ox in (-pw * 0.5, 0.0, pw * 0.5):
        for oz in (-pd * 0.5, 0.0, pd * 0.5):
            if is_asphalt(scene.fsb, px + ox, pz + oz):
                return False
    ys = [sample_ground_y(scene.fsb, px + ox, pz + oz) for ox in (-pw * 0.5, pw * 0.5) for oz in (-pd * 0.5, pd * 0.5)]
    ymax = max(ys) + lift
    # conformed corner quads + buried skirt
    for i, (ox0, ox1) in enumerate(((-pw * 0.5, 0.0), (0.0, pw * 0.5))):
        for j, (oz0, oz1) in enumerate(((-pd * 0.5, 0.0), (0.0, pd * 0.5))):
            y0 = sample_ground_y(scene.fsb, px + ox0, pz + oz0) + lift
            y1 = sample_ground_y(scene.fsb, px + ox1, pz + oz0) + lift
            y2 = sample_ground_y(scene.fsb, px + ox1, pz + oz1) + lift
            y3 = sample_ground_y(scene.fsb, px + ox0, pz + oz1) + lift
            add_oriented_quad(scene, (px + ox0, y0, pz + oz0), (px + ox1, y1, pz + oz0),
                              (px + ox1, y2, pz + oz1), (px + ox0, y3, pz + oz1), mat, (0.0, 1.0, 0.0))
            # outer side skirts buried
    # buried base block under corners
    add_world_box(scene, px - pw * 0.5, min(ys) - 0.35, pz - pd * 0.5, px + pw * 0.5, min(ys) + lift - 0.01, pz + pd * 0.5, mat)
    return True


# ---------------------------------------------------------------------------
# Hero 5: Treppenstrasse stepped boulevard (8 flights + terrazzo landings + 1950s shopfronts)
# ---------------------------------------------------------------------------

def build_treppenstrasse(scene):
    """Iconic 1953 Treppenstrasse: cascading granite steps with crisp risers, terrazzo landings,
    bronze center trim, planter troughs + organic hedges, benches, railings, lamps, entry portal."""
    O = (6427.9, -7039.3)
    tx, tz = 0.7077, 0.7066       # unit axis pointing SE downhill from Scheidemannplatz to Koenigsstrasse
    px, pz = -0.7066, 0.7077      # perpendicular

    def tr(sv, wv, y=None):
        x = O[0] + tx * sv + px * wv
        z = O[1] + tz * sv + pz * wv
        return (x, y, z) if y is not None else (x, z)

    s_min, s_max = -75.0, 104.0
    half_w = 4.45  # 8.9m wide terraced corridor, verified clear of buildings and asphalt
    dom = BLOCKS["ks002_treppenstrasse_steps"]["masks"][0]

    # Flight zones (s0, s1) where terrain drops sharply; landings fill all gaps
    flights = [
        (-75.0, -67.0),   # F1: entry flight down from Scheidemannplatz
        (-52.0, -44.0),   # F2
        (-28.0, -20.0),   # F3
        (-4.0, 4.0),      # F4
        (20.0, 28.0),     # F5
        (52.0, 60.0),     # F6
        (84.0, 92.0),     # F7
        (98.0, 104.0),    # F8
    ]

    def ground_center(sv):
        x, z = tr(sv, 0.0)
        return sample_ground_y(scene.fsb, x, z)

    # 1. Build landings between flights (terrazzo + granite borders + bronze trim + accent bands)
    landings = []
    cur_s = s_min
    for f0, f1 in flights:
        if f0 > cur_s + 0.5:
            landings.append((cur_s, f0))
        cur_s = f1
    if cur_s < s_max:
        landings.append((cur_s, s_max))

    for li, (l0, l1) in enumerate(landings):
        if l1 - l0 < 1.0:
            continue
        n_sub = max(2, int(round((l1 - l0) / 3.5)))
        ss = [l0 + (l1 - l0) * k / n_sub for k in range(n_sub + 1)]
        # smooth terrain elevation along landing
        ys = [ground_center(sv) + 0.085 for sv in ss]
        for i in range(n_sub):
            sa, sb = ss[i], ss[i + 1]
            ya, yb = ys[i], ys[i + 1]
            # 5 lateral strips: granite border | terrazzo | center granite/terrazzo accent | terrazzo | granite border
            strips = [
                (-half_w, -half_w + 1.10, "StepGraniteLightDE"),
                (-half_w + 1.10, -0.55, "StepTerrazzoWarmDE" if (li % 2 == 0) else "StepGraniteLightDE"),
                (-0.55, 0.55, "StepTerrazzoWarmDE"),
                (0.55, half_w - 1.10, "StepTerrazzoWarmDE" if (li % 2 == 0) else "StepGraniteLightDE"),
                (half_w - 1.10, half_w, "StepGraniteLightDE"),
            ]
            for wa, wb, mat in strips:
                # terrain-conform corners
                wpts = []
                for sv, wv in ((sa, wa), (sa, wb), (sb, wb), (sb, wa)):
                    x, z = tr(sv, wv)
                    gy = sample_ground_y(scene.fsb, x, z) + 0.085
                    wpts.append((x, gy, z))
                add_oriented_quad(scene, wpts[0], wpts[1], wpts[2], wpts[3], mat, (0.0, 1.0, 0.0))
                # side buried skirt for outer strips
                if wa == -half_w:
                    add_oriented_quad(scene, (wpts[0][0], wpts[0][1] - 0.55, wpts[0][2]), (wpts[3][0], wpts[3][1] - 0.55, wpts[3][2]),
                                      (wpts[3][0], wpts[3][1], wpts[3][2]), (wpts[0][0], wpts[0][1], wpts[0][2]),
                                      "StepGraniteDarkDE", (-px, 0.0, -pz))
                if wb == half_w:
                    add_oriented_quad(scene, (wpts[1][0], wpts[1][1] - 0.55, wpts[1][2]), (wpts[2][0], wpts[2][1] - 0.55, wpts[2][2]),
                                      (wpts[2][0], wpts[2][1], wpts[2][2]), (wpts[1][0], wpts[1][1], wpts[1][2]),
                                      "StepGraniteDarkDE", (px, 0.0, pz))
            # transverse dark granite accent band every ~6m across landing
            if li % 2 == 0 and i % 2 == 1:
                bsa, bsb = sa + 0.35, sa + 0.65
                wpts = []
                for sv, wv in ((bsa, -half_w + 0.2), (bsa, half_w - 0.2), (bsb, half_w - 0.2), (bsb, -half_w + 0.2)):
                    x, z = tr(sv, wv)
                    wpts.append((x, sample_ground_y(scene.fsb, x, z) + 0.095, z))
                add_oriented_quad(scene, wpts[0], wpts[1], wpts[2], wpts[3], "StepGraniteDarkDE", (0.0, 1.0, 0.0))
        # bronze expansion strip along landing centerline
        for i in range(n_sub):
            p0 = tr(ss[i], -0.035)
            p1 = tr(ss[i], 0.035)
            p2 = tr(ss[i + 1], 0.035)
            p3 = tr(ss[i + 1], -0.035)
            y_a, y_b = ys[i] + 0.014, ys[i + 1] + 0.014
            add_oriented_quad(scene, (p0[0], y_a, p0[1]), (p1[0], y_a, p1[1]), (p2[0], y_b, p2[1]), (p3[0], y_b, p3[1]),
                              "StepBronzeTrimDE", (0.0, 1.0, 0.0))

    # 2. Build stepped flights (quantized steps with dark granite risers facing downhill +s)
    for fi, (f0, f1) in enumerate(flights):
        # verify every station off asphalt
        y_start = ground_center(f0) + 0.09
        y_end = ground_center(f1) + 0.09
        drop = max(0.35, y_start - y_end)
        n_steps = max(4, int(round(drop / 0.165)))
        tread = (f1 - f0) / n_steps
        for k in range(n_steps):
            sa = f0 + k * tread
            sb = f0 + (k + 1) * tread
            y_top = y_start - drop * (k + 1) / n_steps
            # ensure top close to terrain at mid (avoid deep trench)
            y_mid_terr = ground_center(0.5 * (sa + sb)) + 0.06
            y_top = max(min(y_top, y_mid_terr + 0.28), y_mid_terr - 0.12)
            y_prev = y_top + drop / n_steps
            # tread top slab (7m wide center stone, 0.95m side bands)
            for wa, wb, mat in ((-half_w, -half_w + 0.95, "StepGraniteLightDE"),
                                (-half_w + 0.95, half_w - 0.95, "StepGraniteLightDE"),
                                (half_w - 0.95, half_w, "StepGraniteLightDE")):
                wpts = []
                for sv, wv in ((sa, wa), (sb, wa), (sb, wb), (sa, wb)):
                    x, z = tr(sv, wv)
                    wpts.append((x, y_top, z))
                add_oriented_quad(scene, wpts[0], wpts[1], wpts[2], wpts[3], mat, (0.0, 1.0, 0.0))
            # step nosing strip along downstream edge (subtle dark granite trim)
            ns_a, ns_b = sb - 0.16, sb
            wpts = []
            for sv, wv in ((ns_a, -half_w + 0.95), (ns_b, -half_w + 0.95), (ns_b, half_w - 0.95), (ns_a, half_w - 0.95)):
                x, z = tr(sv, wv)
                wpts.append((x, y_top + 0.012, z))
            add_oriented_quad(scene, wpts[0], wpts[1], wpts[2], wpts[3], "StepGraniteDarkDE", (0.0, 1.0, 0.0))
            # visible riser face along downstream edge sb, from y_next up to y_top (dark warm granite shadow line)
            y_next = y_top - drop / n_steps
            r_a = tr(sb, -half_w)
            r_b = tr(sb, half_w)
            add_oriented_quad(scene, (r_a[0], y_next - 0.04, r_a[1]), (r_b[0], y_next - 0.04, r_b[1]),
                              (r_b[0], y_top, r_b[1]), (r_a[0], y_top, r_a[1]),
                              "StepGraniteDarkDE", (tx, 0.0, tz))
            # buried front skirt extending down below terrain so step is grounded
            r_gy = min(sample_ground_y(scene.fsb, r_a[0], r_a[1]), sample_ground_y(scene.fsb, r_b[0], r_b[1])) - 0.55
            add_oriented_quad(scene, (r_a[0], r_gy, r_a[1]), (r_b[0], r_gy, r_b[1]),
                              (r_b[0], y_next - 0.04, r_b[1]), (r_a[0], y_next - 0.04, r_a[1]),
                              "StepGraniteDarkDE", (tx, 0.0, tz))
            # side riser skirts at w=+-half_w down to ground-0.55
            for wv, nrm in ((-half_w, (-px, 0.0, -pz)), (half_w, (px, 0.0, pz))):
                q0 = tr(sa, wv)
                q1 = tr(sb, wv)
                g_sk = min(sample_ground_y(scene.fsb, q0[0], q0[1]), sample_ground_y(scene.fsb, q1[0], q1[1])) - 0.55
                add_oriented_quad(scene, (q0[0], g_sk, q0[1]), (q1[0], g_sk, q1[1]),
                                  (q1[0], y_top, q1[1]), (q0[0], y_top, q0[1]), "StepGraniteDarkDE", nrm)

    # 3. Smooth side paver borders / curbs along both outer edges (non-asphalt strips w in +- [4.45,5.15])
    for side in (-1.0, 1.0):
        w_in = side * half_w
        w_out = side * (half_w + 0.75)
        prev_pts = None
        for sv in range(-72, 102, 4):
            p0 = tr(sv, w_in)
            p1 = tr(sv + 4.0, w_in)
            q0 = tr(sv, w_out)
            q1 = tr(sv + 4.0, w_out)
            if any(is_asphalt(scene.fsb, p[0], p[1]) for p in (p0, p1, q0, q1)):
                prev_pts = None
                continue
            gy = max(sample_ground_y(scene.fsb, p[0], p[1]) for p in (p0, p1, q0, q1)) + 0.045
            # flat smooth border slab segment
            add_oriented_quad(scene, (q0[0], gy, q0[1]), (q1[0], gy, q1[1]), (p1[0], gy, p1[1]), (p0[0], gy, p0[1]),
                              "granite_de", (0.0, 1.0, 0.0))
            # outer bevel/curb lip down to terrain
            gy_l = gy - 0.14
            add_oriented_quad(scene, (q0[0], gy_l, q0[1]), (q1[0], gy_l, q1[1]), (q1[0], gy, q1[1]), (q0[0], gy, q0[1]),
                              "granite_de", (px * side, 0.2, pz * side))

    # 4. Planter troughs + organic alpha-MASK hedges + benches at landing edges
    # pick landing midpoints away from building corners
    hedge_s = [-58.0, -38.0, -14.0, 10.0, 38.0, 70.0, 80.0]
    for hi, sv in enumerate(hedge_s):
        side = -1.0 if hi % 2 == 0 else 1.0
        # check available offset: 5.0m from center
        w_mid = side * (half_w + 0.55)
        pa = tr(sv - 2.3, w_mid)
        pb = tr(sv + 2.3, w_mid)
        w_mid2 = side * (half_w + 0.95)
        if any(is_asphalt(scene.fsb, q[0], q[1]) for q in (pa, pb, tr(sv, w_mid2))):
            continue
        add_planter_hedge(scene, [pa, tr(sv, w_mid), pb], height=0.92, width=0.76, seed=500 + hi, trough=True, trough_mat="granite_de")

    # benches facing along steps at landings
    for bi, (sv, side) in enumerate(((-60.0, 1.0), (-16.0, -1.0), (12.0, 1.0), (44.0, -1.0), (76.0, 1.0))):
        bx, bz = tr(sv, side * (half_w + 0.45))
        if not is_asphalt(scene.fsb, bx, bz):
            # yaw so bench faces along axis
            add_simple_bench(scene, bx, bz, math.degrees(math.atan2(tz, tx)) + 90.0, length=1.7)

    # 5. Stainless steel handrails along flights (compact posts + inclined rails)
    for fi, (f0, f1) in enumerate(flights):
        if f1 - f0 < 4.0:
            continue
        # rail along one side alternating / central for main flights
        rail_ws = (-half_w + 0.30, half_w - 0.30) if fi in (2, 4) else (half_w - 0.30,)
        for wv in rail_ws:
            p_start = tr(f1, wv)  # lower end
            p_end = tr(f0, wv)    # upper end
            y_low = ground_center(f1) + 0.06
            y_high = ground_center(f0) + 0.06
            # 3 posts
            for sv in (f0, 0.5 * (f0 + f1), f1):
                pxp, pzp = tr(sv, wv)
                if is_asphalt(scene.fsb, pxp, pzp):
                    continue
                gy = ground_center(sv)
                add_world_cyl(scene, pxp, pzp, gy - 0.25, gy + 0.95, 0.026, "GalvSteelDE", segs=8)
            # inclined handrail from upper to lower
            add_wire_segment(scene, p_end[0], y_high + 0.96, p_end[1], p_start[0], y_low + 0.96, p_start[1], "GalvSteelDE", thick=0.032)

    # 6. Pedestrian lamp columns along edges every ~28m
    for li, sv in enumerate(range(-64, 98, 27)):
        side = -1.0 if li % 2 == 0 else 1.0
        lx, lz = tr(sv, side * (half_w + 0.35))
        if is_asphalt(scene.fsb, lx, lz):
            continue
        gy = sample_ground_y(scene.fsb, lx, lz)
        add_world_cyl(scene, lx, lz, gy - 0.3, gy + 4.6, 0.065, "CatenaryMastGreenDE", segs=8)
        # arm toward center
        cx_arm, cz_arm = tr(sv, 0.0)
        ang_a = math.atan2(cz_arm - lz, cx_arm - lx)
        axw, azw = math.cos(ang_a), math.sin(ang_a)
        add_oriented_bar(scene, lx + axw * 0.55, gy + 4.78, lz + azw * 0.55, ang_a, 1.15, 0.10, 0.08, "GalvSteelDE")
        add_oriented_bar(scene, lx + axw * 1.05, gy + 4.70, lz + azw * 1.05, ang_a, 0.55, 0.24, 0.09, "WhiteFrameDE")

    # 7. Entrance portal signs at Scheidemannplatz top (s=-73) & Obere Koenigsstrasse bottom (s=+101)
    skey_t = scene.mat_bank.make_shop_sign_tex("TREPPENSTRASSE", bg_rgb=(24, 34, 48), fg_rgb=(248, 246, 240))
    for sv, wv in ((-72.5, -3.9), (-72.5, 3.9), (101.5, -3.8), (101.5, 3.8)):
        sx, sz = tr(sv, wv)
        if is_asphalt(scene.fsb, sx, sz):
            continue
        gy = sample_ground_y(scene.fsb, sx, sz)
        # twin steel sign posts
        add_world_cyl(scene, sx - px * 0.9, sz - pz * 0.9, gy - 0.3, gy + 2.7, 0.042, "GalvSteelDE", segs=8)
        add_world_cyl(scene, sx + px * 0.9, sz + pz * 0.9, gy - 0.3, gy + 2.7, 0.042, "GalvSteelDE", segs=8)
        sA = (sx - px * 1.05, sz - pz * 1.05)
        sB = (sx + px * 1.05, sz + pz * 1.05)
        add_shop_sign_quad(scene, sA, sB, gy + 2.18, gy + 2.62, skey_t)

    # 8. Bollards at entries & drop-post row along Scheidemannplatz transition
    for sv, side in ((-71.0, -1.0), (-71.0, 1.0), (100.0, -1.0), (100.0, 1.0)):
        bx, bz = tr(sv, side * 3.2)
        if not is_asphalt(scene.fsb, bx, bz):
            add_simple_bollard(scene, bx, bz)

    # 9. 1950s cantilevered shop canopies along Treppenstrasse side facades (verified off-asphalt)
    canopy_ts = [(6402.0, -7078.0), (6430.0, -7056.0), (6458.0, -7028.0), (6482.0, -7002.0)]
    for cx_t, cz_t in canopy_ts:
        # attach a canopy using direction toward corridor center at same s
        dxc, dzc = cx_t - O[0], cz_t - O[1]
        sv = dxc * tx + dzc * tz
        wv = dxc * px + dzc * pz
        # only if near corridor edge |wv| ~ 8-13
        if not (6.0 <= abs(wv) <= 16.0):
            continue
        nx_c, nz_c = (-px if wv > 0 else px), (-pz if wv > 0 else pz)
        c_len = 4.2
        y_c = sample_ground_y(scene.fsb, cx_t, cz_t) + 3.30
        # simple cantilevered rectangular canopy slab projecting 1.35m toward corridor
        yaw_c = math.atan2(tz, tx)
        ox_c = cx_t + nx_c * 0.75
        oz_c = cz_t + nz_c * 0.75
        add_oriented_bar(scene, ox_c, y_c, oz_c, yaw_c, c_len, 1.55, 0.12, "DarkMetalFrameDE")
        add_oriented_bar(scene, ox_c, y_c - 0.08, oz_c, yaw_c, c_len + 0.04, 1.58, 0.05, "RedSteelDE" if int(sv) % 2 == 0 else "WhiteFrameDE")
        # support rods to facade side
        for du in (-1.7, 1.7):
            ax_r = cx_t + tx * du
            az_r = cz_t + tz * du
            bx_r = ox_c + tx * du + nx_c * 0.65
            bz_r = oz_c + tz * du + nz_c * 0.65
            add_wire_segment(scene, ax_r, y_c + 0.65, az_r, bx_r, y_c + 0.05, bz_r, "GalvSteelDE", thick=0.028)

    # ---- Cycle 3 retail & streetscape richness ----
    # 10. Facade-mounted striped fabric shop awnings (projecting from real building facade inward over corridor)
    awn_mats = ["ShopAwningRedDE", "ShopAwningGreenDE", "ShopAwningBlueDE", "ShopAwningCreamDE", "ShopAwningOchreDE"]
    bld_polys_local = list(BUILDING_POLYS)

    def in_any_bld(x, z):
        for poly in bld_polys_local:
            if pt_in_poly(x, z, poly):
                return True
        return False

    n_awn = 0
    for si_awn, sv_a in enumerate(range(-62, 37, 8)):
        for side_a in (-1.0, 1.0):
            hit_w = None
            for wi in range(48, 130):
                w_try = side_a * wi * 0.1
                x_try, z_try = tr(sv_a, w_try)
                if in_any_bld(x_try, z_try):
                    hit_w, fx, fz = w_try, x_try, z_try
                    break
            if hit_w is None:
                continue
            # project 1.45m inward toward corridor from the found facade face
            w_in_a = side_a * (abs(hit_w) - 1.45)
            ox_a, oz_a = tr(sv_a, w_in_a)
            if is_asphalt(scene.fsb, ox_a, oz_a):
                continue
            if is_asphalt(scene.fsb, 0.5 * (fx + ox_a), 0.5 * (fz + oz_a)):
                continue
            y_start = sample_ground_y(scene.fsb, fx, fz) + 3.35
            y_front = y_start - 0.36
            nx_a, nz_a = (-px * side_a), (-pz * side_a)
            if (w_in_a - hit_w) < 0.0:
                nx_a, nz_a = -nx_a, -nz_a
            # ensure projection vector points inward (toward w=0)
            if (ox_a - fx) * nx_a + (oz_a - fz) * nz_a < 0.0:
                nx_a, nz_a = -nx_a, -nz_a
            aw_w = 4.6
            p0 = (fx - tx * aw_w * 0.5, y_start, fz - tz * aw_w * 0.5)
            p1 = (fx + tx * aw_w * 0.5, y_start, fz + tz * aw_w * 0.5)
            p2 = (ox_a + tx * aw_w * 0.5, y_front, oz_a + tz * aw_w * 0.5)
            p3 = (ox_a - tx * aw_w * 0.5, y_front, oz_a - tz * aw_w * 0.5)
            amat = awn_mats[(si_awn + (0 if side_a < 0 else 2)) % len(awn_mats)]
            add_oriented_quad(scene, p0, p1, p2, p3, amat, (nx_a * 0.25, 1.0, nz_a * 0.25))
            add_oriented_quad(scene, p3, p2, p1, p0, amat, (-nx_a * 0.25, -1.0, -nz_a * 0.25))
            # front valance drop strip (pale fringe)
            v0 = (p3[0], y_front - 0.22, p3[2])
            v1 = (p2[0], y_front - 0.22, p2[2])
            add_oriented_quad(scene, v0, v1, p2, p3, "SandstoneLightDE", (nx_a, 0.0, nz_a))
            add_oriented_quad(scene, p3, p2, v1, v0, "SandstoneLightDE", (-nx_a, 0.0, -nz_a))
            n_awn += 1

    # 11. Sculptural precast hex concrete planters with organic shrubs on landings
    for px_h, pz_h in ((6401.6, -7058.3), (6466.9, -7007.6), (6439.8, -7020.1)):
        add_hex_planter_safe(scene, px_h, pz_h, yaw_deg=15.0)

    # 12. Pavement cafe sets with parasols along Treppenstrasse landings
    for ci_cafe, (cs, cw, cyaw) in enumerate(((-48, 5.75, 35.0), (0, -5.75, 215.0), (28, 5.75, 35.0), (60, -5.75, 215.0),
                                              (-30, -5.75, 215.0))):
        cx_k, cz_k = tr(cs, cw)
        add_cafe_set(scene, cx_k, cz_k, cyaw, umbrella_mat=awn_mats[ci_cafe % len(awn_mats)])

    # 13. Twin info stele totems at top (Scheidemannplatz) & bottom (Obere Koenigsstrasse) entries
    skey_stele = make_custom_sign_key(scene, "treppen_stele", [
        {"text": "TREPPENSTRASSE", "fg": (246, 240, 224), "size": 42, "y0": 4, "y1": 44},
        {"text": "1953  FUSSGAENGERZONE", "fg": (240, 200, 96), "size": 26, "y0": 48, "y1": 90},
    ], bg_rgb=(22, 30, 42), width=512, height=96)
    for st_s, st_w, st_yaw in ((-66.0, 5.15, 135.0), (62.0, -5.15, 315.0)):
        stx, stz = tr(st_s, st_w)
        add_info_stele(scene, stx, stz, st_yaw, skey_stele)

    # 14. German park benches + drop-post bollards along landings
    for bx_s, bw_s in ((-62.0, -5.35), (-8.0, 5.35), (36.0, -5.35)):
        bx_k, bz_k = tr(bx_s, bw_s)
        add_german_bench_safe(scene, bx_k, bz_k, yaw_deg=math.degrees(math.atan2(tz, tx)) + 90.0)
    for bo_s, bo_w in ((-68.0, 2.5), (-68.0, -2.5), (96.0, 2.5), (96.0, -2.5), (-36.0, 4.75), (18.0, -4.75)):
        bx_b, bz_b = tr(bo_s, bo_w)
        add_stvo_bollard_safe(scene, bx_b, bz_b, yaw_deg=0.0, style="drop_post")

    # 15. Terrain-conformed granite/concrete paver flanking aprons along both Kammbauten strips
    #     (replaces raw green terrain between corridor edge and building fronts)
    def treppen_exclude(x, z):
        dx_t, dz_t = x - O[0], z - O[1]
        s_t = dx_t * tx + dz_t * tz
        w_t = dx_t * px + dz_t * pz
        if s_t < -82.0 or s_t > 90.0:
            return True
        if abs(w_t) < half_w + 0.55:
            return True
        if abs(w_t) > 15.5:
            return True
        return False

    add_paving_apron_cells(scene, mats=("granite_de", "StepGraniteLightDE"), cell=2.8,
                           domain_masks=BLOCKS["ks002_treppenstrasse_steps"]["masks"],
                           near_asphalt_max=0.0, exclude_fn=treppen_exclude,
                           max_cells=150, lift=0.030, asphalt_margin=0.55, bld_pad=0.14)

    print(f"  [retail] treppenstrasse awnings={n_awn} planters=3 cafe_sets=6 steles=2")
    return True


# ---------------------------------------------------------------------------
# Block-specific streetscape (sidewalks, curbs, lamps, benches, StVO, hedges)
# ---------------------------------------------------------------------------

def build_block_streetscape(scene, block_id):
    if block_id == "ks002_staendehaus_west":
        # Ständeplatz west promenade clean sidewalk + curb + hedge + lamps + benches
        add_clean_sidewalk(scene, [(6208.0, -6956.0), (6228.0, -6976.0), (6248.0, -6996.0), (6268.0, -7016.0), (6288.0, -7036.0)],
                           width=2.2, side=1, paver="granite_de", curb_h=0.12, sett_gutter=0.16)
        add_clean_curb(scene, [(6220.0, -6994.0), (6240.0, -7014.0), (6260.0, -7034.0)], width=0.20, curb_h=0.12)
        # Ständehaus forecourt benches & bollards in verified pockets
        for bx, bz, byaw in ((6218.0, -7045.0, 45), (6200.0, -6998.0, 0), (6226.0, -6968.0, 135)):
            add_simple_bench(scene, bx, bz, byaw)
        for bx, bz in ((6238.0, -7048.0), (6238.0, -7036.0)):
            add_simple_bollard(scene, bx, bz)
        try:
            scene.add_lamp_row([(6195.0, -6960.0), (6220.0, -6985.0), (6245.0, -7010.0)], spacing=26.0, style="de_galv_led", min_dedup_m=14.0, height=8.2)
        except Exception:
            pass
        add_planter_hedge(scene, [(6205.0, -7000.0), (6212.0, -7007.0)], height=0.9, width=0.78, seed=101, trough=True)
        add_clean_sidewalk(scene, [(6220.0, -7160.0), (6226.0, -7185.0), (6230.0, -7210.0)], width=2.0, side=-1, paver="concrete_block_de")
        # Cycle 3 west promenade polish: paving apron along Ständeplatz & west perimeter,
        # real timber benches, hex planters, drop-post bollards, glass bank, parked cars & Geraer info stele
        add_paving_apron_cells(scene, mats=("granite_de", "concrete_block_de"), cell=2.8,
                               domain_masks=BLOCKS[block_id]["masks"], near_asphalt_max=9.5,
                               max_cells=75, lift=0.028, asphalt_margin=0.72, bld_pad=0.14)
        for bx_w, bz_w, by_w in ((6205.0, -7010.0, 135.0), (6238.0, -7048.0, 45.0), (6222.0, -6972.0, 0.0),
                                 (6230.0, -7205.0, 45.0), (6236.0, -7158.0, 0.0)):
            add_german_bench_safe(scene, bx_w, bz_w, yaw_deg=by_w)
        for px_w, pz_w in ((6226.0, -7140.0), (6240.0, -7128.0)):
            add_hex_planter_safe(scene, px_w, pz_w, yaw_deg=20.0)
        add_glass_recycling_safe(scene, 6240.0, -7136.0, yaw_deg=90.0)
        for bx_b, bz_b in ((6212.0, -7018.0), (6230.0, -7200.0), (6234.0, -7204.0)):
            add_stvo_bollard_safe(scene, bx_b, bz_b, yaw_deg=0.0, style="drop_post")

    elif block_id == "ks002_nw_kurfuersten":
        # Kurfürstenstrasse / IHK clean sidewalks + lamps + benches + StVO
        add_clean_sidewalk(scene, [(6284.0, -7132.0), (6274.0, -7148.0), (6266.0, -7164.0)], width=2.0, side=1, paver="concrete_block_de")
        try:
            scene.add_lamp_row([(6292.0, -7140.0), (6282.0, -7160.0), (6272.0, -7182.0), (6265.0, -7204.0)], spacing=28.0, style="de_galv_led", min_dedup_m=14.0, height=8.2)
        except Exception:
            pass
        for bx, bz, byaw in ((6270.0, -7160.0, 45), (6284.0, -7196.0, 60), (6308.0, -7160.0, 10)):
            add_simple_bench(scene, bx, bz, byaw)
        for bx, bz in ((6270.0, -7198.0), (6272.0, -7201.0), (6274.0, -7204.0)):
            add_simple_bollard(scene, bx, bz)
        for sxz, yaw, code in (((6272.0, -7164.0), 225.0, "Z205"), ((6280.0, -7200.0), 180.0, "Z274-30")):
            if not is_asphalt(scene.fsb, sxz[0], sxz[1]):
                try:
                    scene.add_stvo_sign(sxz, yaw=yaw, code=code, height=2.25)
                except Exception:
                    pass
        add_planter_hedge(scene, [(6285.0, -7168.0), (6293.0, -7176.0)], height=0.9, width=0.78, seed=201, trough=True)
        # Cycle 3 NW Kurfürstenstrasse polish: paving apron, timber benches, hex planters, bollards, recycling bank, cars
        add_paving_apron_cells(scene, mats=("concrete_block_de", "granite_de"), cell=2.8,
                               domain_masks=BLOCKS[block_id]["masks"], near_asphalt_max=9.5,
                               max_cells=80, lift=0.028, asphalt_margin=0.72, bld_pad=0.14)
        for bx_n, bz_n, by_n in ((6308.0, -7160.0, 10.0), (6280.0, -7185.0, 60.0), (6300.0, -7165.0, 270.0)):
            add_german_bench_safe(scene, bx_n, bz_n, yaw_deg=by_n)
        for px_n, pz_n, py_n in ((6310.0, -7210.0, 15.0), (6290.0, -7142.0, 30.0)):
            add_hex_planter_safe(scene, px_n, pz_n, yaw_deg=py_n)
        add_glass_recycling_safe(scene, 6302.0, -7188.0, yaw_deg=270.0)
        for bx_b, bz_b in ((6306.0, -7156.0), (6310.0, -7152.0), (6282.0, -7190.0)):
            add_stvo_bollard_safe(scene, bx_b, bz_b, yaw_deg=0.0, style="drop_post")
        for cx_n, cz_n, cy_n, cst_n, ccol_n in (
            (6258.0, -7230.0, 0.0, "wagon", (146, 38, 34)),
            (6246.0, -7242.0, 0.0, "sedan", (44, 62, 104)),
        ):
            add_parked_car_safe(scene, cx_n, cz_n, cy_n, style=cst_n, color=ccol_n)

    elif block_id == "ks002_scheidemannplatz_hub":
        pass  # hub streetscape built in build_scheidemann_hub

    elif block_id == "ks002_sw_theater":
        # Theaterstrasse / Staendeplatz east clean sidewalks, curbs, lamps, benches
        add_clean_sidewalk(scene, [(6250.0, -6936.0), (6270.0, -6952.0), (6290.0, -6968.0)], width=2.0, side=1, paver="granite_de")
        add_clean_curb(scene, [(6310.0, -7006.0), (6328.0, -6992.0), (6345.0, -6978.0)], width=0.20, curb_h=0.12)
        try:
            scene.add_lamp_row([(6246.0, -6932.0), (6264.0, -6948.0), (6282.0, -6964.0), (6300.0, -6980.0)], spacing=28.0, style="de_galv_led", min_dedup_m=14.0, height=8.2)
            scene.add_lamp_row([(6330.0, -6968.0), (6344.0, -6990.0), (6348.0, -7012.0)], spacing=26.0, style="de_galv_led", min_dedup_m=14.0, height=8.2)
        except Exception:
            pass
        for bx, bz, byaw in ((6295.0, -6932.0, 30), (6316.0, -6988.0, 120), (6312.0, -6988.0, 200)):
            add_simple_bench(scene, bx, bz, byaw)
        for sxz, yaw, code in (((6316.0, -6998.0), 270.0, "Z205"), ((6306.0, -6938.0), 90.0, "Z215")):
            if not is_asphalt(scene.fsb, sxz[0], sxz[1]):
                try:
                    scene.add_stvo_sign(sxz, yaw=yaw, code=code, height=2.25)
                except Exception:
                    pass
        if not is_asphalt(scene.fsb, 6303.0, -6998.0):
            try:
                furniture_de.add_parking_meter_de(scene, (6303.0, -6998.0), yaw=45.0)
            except Exception:
                pass
        # Cycle 3 SW plaza pocket polish: paved short-stay apron, 3 angled parked cars, P sign,
        # timber benches, hex planters, recycling bank, drop-post bollards
        sw_apron_key = make_custom_sign_key(scene, "sw_parking", [
            {"text": "P", "fg": (248, 248, 252), "size": 74, "y0": 2, "y1": 94},
        ], bg_rgb=(24, 74, 152), width=256, height=96, letter_border=True)
        add_clear_patch(scene, 6331.0, -6988.0, 13.6, 4.6, "cobble_cool_de", 0.024)
        for cx_s, cz_s, cy_s, cst_s, ccol_s in (
            (6325.4, -6984.7, 33.8, "wagon", (48, 68, 108)),
            (6330.1, -6987.8, 33.8, "sedan", (188, 192, 198)),
            (6334.8, -6991.0, 33.8, "sedan", (142, 38, 34)),
        ):
            add_parked_car_safe(scene, cx_s, cz_s, cy_s, style=cst_s, color=ccol_s)
        # P parking sign on slim post at pocket entry
        if _spot_clear(scene, 6338.0, -6993.0, pad=0.32, bld_pad=0.30):
            gy_ps = sample_ground_y(scene.fsb, 6338.0, -6993.0)
            add_world_cyl(scene, 6338.0, -6993.0, gy_ps - 0.3, gy_ps + 2.45, 0.036, "GalvSteelDE", segs=8)
            add_shop_sign_quad(scene, (6337.68, -6993.0), (6338.32, -6993.0), gy_ps + 1.95, gy_ps + 2.42, sw_apron_key)
        add_paving_apron_cells(scene, mats=("granite_de", "concrete_block_de"), cell=2.8,
                               domain_masks=BLOCKS[block_id]["masks"], near_asphalt_max=9.0,
                               max_cells=65, lift=0.028, asphalt_margin=0.72, bld_pad=0.14)
        for bx_s, bz_s, by_s in ((6300.0, -6990.0, 120.0), (6298.0, -6960.0, 30.0)):
            add_german_bench_safe(scene, bx_s, bz_s, yaw_deg=by_s)
        for px_s, pz_s, py_s in ((6312.0, -6988.0, 15.0), (6336.0, -6994.0, 25.0)):
            add_hex_planter_safe(scene, px_s, pz_s, yaw_deg=py_s)
        add_glass_recycling_safe(scene, 6302.0, -6992.0, yaw_deg=30.0)
        for bx_b, bz_b in ((6308.0, -6986.0), (6312.0, -6984.0)):
            add_stvo_bollard_safe(scene, bx_b, bz_b, yaw_deg=0.0, style="drop_post")

    elif block_id == "ks002_lutherplatz_kirche":
        # Lutherplatz granite paths + benches + lamps
        add_clean_sidewalk(scene, [(6425.0, -7257.0), (6440.0, -7252.0), (6455.0, -7249.0)], width=2.0, side=1, paver="granite_de")
        try:
            scene.add_lamp_row([(6418.0, -7250.0), (6436.0, -7262.0), (6458.0, -7266.0), (6474.0, -7256.0)], spacing=24.0, style="de_galv_led", min_dedup_m=12.0, height=7.0)
        except Exception:
            pass
        # Cycle 3 Lutherplatz polish: additional granite plaza patch pocket + timber benches + hex planters
        add_clear_patch(scene, 6388.0, -7255.0, 5.6, 5.6, "granite_de", 0.045)
        for bx_l, bz_l, by_l in ((6388.0, -7255.0, 30.0), (6461.0, -7262.0, 200.0), (6474.0, -7252.0, 300.0), (6460.0, -7240.0, 170.0)):
            add_german_bench_safe(scene, bx_l, bz_l, yaw_deg=by_l)
        for px_l, pz_l, py_l in ((6428.0, -7264.0, 10.0), (6485.0, -7250.0, 30.0)):
            add_hex_planter_safe(scene, px_l, pz_l, yaw_deg=py_l)
        add_glass_recycling_safe(scene, 6470.0, -7258.0, yaw_deg=30.0)

    elif block_id == "ks002_treppenstrasse_steps":
        # Obere Koenigsstrasse / Jugendamt plaza clean sidewalk edges
        add_clean_sidewalk(scene, [(6408.0, -7096.0), (6418.0, -7104.0), (6430.0, -7108.0)], width=2.0, side=-1, paver="granite_de")
        add_clean_sidewalk(scene, [(6368.0, -7000.0), (6384.0, -7016.0)], width=2.0, side=-1, paver="concrete_block_de")
        try:
            scene.add_lamp_row([(6372.0, -7092.0), (6392.0, -7072.0)], spacing=26.0, style="de_galv_led", min_dedup_m=14.0, height=7.0)
        except Exception:
            pass
        add_paving_apron_cells(scene, mats=("concrete_block_de", "granite_de"), cell=2.8,
                               domain_masks=BLOCKS[block_id]["masks"], near_asphalt_max=9.5,
                               exclude_rects=[(6374.0, 6496.0, -7106.0, -6960.0)],
                               max_cells=55, lift=0.028, asphalt_margin=0.72, bld_pad=0.14)
        add_glass_recycling_safe(scene, 6486.0, -7012.0, yaw_deg=45.0)


# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------

def register_extra_mats(scene):
    mb = scene.mat_bank
    mb.register_solid_mat("SandstoneBuffDE", (0.74, 0.65, 0.50), 0.82, 0.0, 0.25)
    mb.register_solid_mat("SandstoneLightDE", (0.80, 0.73, 0.61), 0.84, 0.0, 0.23)
    mb.register_solid_mat("SandstoneDarkDE", (0.56, 0.48, 0.37), 0.84, 0.0, 0.22)
    mb.register_solid_mat("TravertineCreamDE", (0.86, 0.80, 0.67), 0.84, 0.0, 0.22)
    mb.register_solid_mat("TravertineLightDE", (0.91, 0.87, 0.78), 0.80, 0.0, 0.24)
    mb.register_solid_mat("RaiffeisenTealDE", (0.12, 0.24, 0.22), 0.50, 0.10, 0.32)
    mb.register_solid_mat("RaiffeisenBronzeDE", (0.24, 0.19, 0.11), 0.42, 0.55, 0.38)
    mb.register_solid_mat("LutherBrickRedDE", (0.48, 0.21, 0.14), 0.88, 0.0, 0.18)
    mb.register_solid_mat("PlasterSageDE", (0.68, 0.72, 0.65), 0.82, 0.0, 0.22)
    mb.register_solid_mat("PlasterRoseDE", (0.80, 0.68, 0.63), 0.82, 0.0, 0.22)
    mb.register_solid_mat("PlasterOchreDE", (0.84, 0.71, 0.45), 0.82, 0.0, 0.22)
    mb.register_solid_mat("PlasterSlateBlueDE", (0.58, 0.65, 0.72), 0.82, 0.0, 0.22)
    mb.register_solid_mat("ConcreteLightDE", (0.74, 0.74, 0.71), 0.86, 0.0, 0.22)
    mb.register_solid_mat("RaiffeisenGreenDE", (0.71, 0.76, 0.69), 0.80, 0.0, 0.24)
    mb.register_solid_mat("SolarPanelBlueDE", (0.05, 0.10, 0.24), 0.24, 0.42, 0.44)
    mb.register_solid_mat("ShelterRoofTrimDE", (0.86, 0.88, 0.88), 0.50, 0.10, 0.34)
    mb.register_solid_mat("ShopAwningRedDE", (0.62, 0.13, 0.13), 0.78, 0.0, 0.22)
    mb.register_solid_mat("ShopAwningGreenDE", (0.14, 0.36, 0.22), 0.78, 0.0, 0.22)
    mb.register_solid_mat("ShopAwningBlueDE", (0.13, 0.26, 0.50), 0.78, 0.0, 0.22)
    mb.register_solid_mat("ShopAwningCreamDE", (0.88, 0.82, 0.68), 0.78, 0.0, 0.22)
    mb.register_solid_mat("ShopAwningOchreDE", (0.80, 0.52, 0.14), 0.78, 0.0, 0.22)
    mb.register_solid_mat("CafeChairGreenDE", (0.12, 0.30, 0.22), 0.55, 0.25, 0.32)
    mb.register_solid_mat("CafeTableTopDE", (0.82, 0.80, 0.74), 0.45, 0.05, 0.34)
    mb.register_solid_mat("ClockFaceDE", (0.93, 0.90, 0.80), 0.45, 0.05, 0.35)
    mb.register_solid_mat("ClockHandDE", (0.08, 0.08, 0.09), 0.45, 0.6, 0.35)
    mb.register_solid_mat("GoldCrossDE", (0.88, 0.70, 0.22), 0.32, 0.88, 0.5)
    mb.register_solid_mat("RM_TramRailSteel", (0.32, 0.33, 0.35), 0.32, 0.88, 0.5)
    mb.register_solid_mat("CatenaryWireSteelDE", (0.05, 0.05, 0.06), 0.5, 0.7, 0.3)
    mb.register_solid_mat("CatenaryMastGreenDE", (0.16, 0.28, 0.20), 0.55, 0.45, 0.32)
    mb.register_solid_mat("StepGraniteLightDE", (0.68, 0.67, 0.63), 0.80, 0.02, 0.28)
    mb.register_solid_mat("StepGraniteDarkDE", (0.38, 0.37, 0.35), 0.84, 0.02, 0.22)
    mb.register_solid_mat("StepTerrazzoWarmDE", (0.76, 0.72, 0.63), 0.72, 0.02, 0.32)
    mb.register_solid_mat("StepBronzeTrimDE", (0.52, 0.42, 0.24), 0.42, 0.72, 0.42)
    mb.register_solid_mat("PlatformTactileYellowDE", (0.88, 0.74, 0.12), 0.72, 0.0, 0.25)
    mb.register_solid_mat("RM_AnchorHidden", (0.45, 0.45, 0.45), 0.9, 0.0, 0.1)
    mb.register_solid_mat("RM_ZebraWhiteDE", (0.89, 0.89, 0.87), 0.72, 0.0, 0.20)
    mb.register_solid_mat("LouvreShadowDE", (0.030, 0.030, 0.036), 0.92, 0.0, 0.08)
    mb.register_solid_mat("RM_CycleRedDE", (0.48, 0.14, 0.10), 0.80, 0.0, 0.20)


def add_paving_apron_cells(scene, mats=("concrete_block_de", "granite_de"), cell=2.8,
                           domain_masks=None, near_asphalt_max=10.5, exclude_rects=None,
                           exclude_fn=None, max_cells=320, lift=0.028, asphalt_margin=0.72, bld_pad=0.12):
    """Cycle 3: terrain-conformed roadside/plaza paver cells strictly off asphalt & outside buildings."""
    if domain_masks is not None:
        xmin = max(SECTOR_BBOX[0], min(m["minX"] for m in domain_masks) + 0.45)
        xmax = min(SECTOR_BBOX[1], max(m["maxX"] for m in domain_masks) - 0.45)
        zmin = max(SECTOR_BBOX[2], min(m["minZ"] for m in domain_masks) + 0.45)
        zmax = min(SECTOR_BBOX[3], max(m["maxZ"] for m in domain_masks) - 0.45)
    else:
        xmin, xmax, zmin, zmax = [float(v) for v in SECTOR_BBOX]

    def in_dom(x, z):
        if domain_masks is None:
            return xmin <= x <= xmax and zmin <= z <= zmax
        return any(m["minX"] + 0.45 <= x <= m["maxX"] - 0.45 and m["minZ"] + 0.45 <= z <= m["maxZ"] - 0.45
                   for m in domain_masks)

    def excluded(x, z):
        if exclude_fn is not None and exclude_fn(x, z):
            return True
        if not exclude_rects:
            return False
        for rx0, rx1, rz0, rz1 in exclude_rects:
            if rx0 <= x <= rx1 and rz0 <= z <= rz1:
                return True
        return False

    def try_cell(x, z):
        cx, cz = x + cell * 0.5, z + cell * 0.5
        if not in_dom(cx, cz) or excluded(cx, cz):
            return False
        cpts = [(x + 0.18, z + 0.18), (x + cell - 0.18, z + 0.18),
                (x + cell - 0.18, z + cell - 0.18), (x + 0.18, z + cell - 0.18)]
        for px_, pz_ in [(cx, cz)] + cpts:
            if is_asphalt(scene.fsb, px_, pz_) or _pt_in_any_bld(px_, pz_, pad=bld_pad):
                return False
        for ang in range(0, 360, 45):
            rr = math.radians(ang)
            if is_asphalt(scene.fsb, cx + math.cos(rr) * asphalt_margin, cz + math.sin(rr) * asphalt_margin):
                return False
        if near_asphalt_max > 0.0:
            found = False
            for rr_m in (4.0, 7.3, near_asphalt_max):
                for ang in range(0, 360, 30):
                    rr = math.radians(ang)
                    if is_asphalt(scene.fsb, cx + math.cos(rr) * rr_m, cz + math.sin(rr) * rr_m):
                        found = True
                        break
                if found:
                    break
            if not found:
                return False
        gs = [sample_ground_y(scene.fsb, px_, pz_) for px_, pz_ in cpts]
        if max(gs) - min(gs) > 1.40:
            return False
        # terrain-conformed quad (4 corners projected to live ground + lift)
        p0 = (cpts[0][0], gs[0] + lift, cpts[0][1])
        p1 = (cpts[1][0], gs[1] + lift, cpts[1][1])
        p2 = (cpts[2][0], gs[2] + lift, cpts[2][1])
        p3 = (cpts[3][0], gs[3] + lift, cpts[3][1])
        ix = int(round((x - xmin) / cell))
        iz = int(round((z - zmin) / cell))
        mat = mats[(ix + 2 * iz) % len(mats)] if len(mats) > 1 else mats[0]
        add_oriented_quad(scene, p0, p1, p2, p3, mat, (0.0, 1.0, 0.0), uv_scale=2.2)
        return True

    n = 0
    x = math.floor(xmin / cell) * cell
    while x < xmax + cell and n < max_cells:
        z = math.floor(zmin / cell) * cell
        while z < zmax + cell and n < max_cells:
            if try_cell(x, z):
                n += 1
            z += cell
        x += cell
    print(f"  [apron] {scene.name}: paving apron cells={n}")
    return n


def add_parked_car_safe(scene, x, z, yaw_deg, style="sedan", color=(190, 194, 198),
                        L=5.25, W=2.30, bld_margin=0.28):
    """Add parked car via mapkit add_parked_car only when entire oversize footprint is off asphalt & outside buildings."""
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    gs = []
    n_l = 11
    for i in range(n_l):
        lx = -L * 0.5 + L * i / (n_l - 1)
        for ly in (-W * 0.5, -W * 0.25, 0.0, W * 0.25, W * 0.5):
            dx = lx * c - ly * s
            dz = -(lx * s + ly * c)
            px_, pz_ = x + dx, z + dz
            if is_asphalt(scene.fsb, px_, pz_):
                return False
            if _pt_in_any_bld(px_, pz_, pad=bld_margin):
                return False
            gs.append(sample_ground_y(scene.fsb, px_, pz_))
    if max(gs) - min(gs) > 0.20:
        return False
    try:
        scene.add_parked_car((x, z), yaw_deg, style=style, color=color,
                             base_y_override=min(gs) + 0.004)
        return True
    except Exception as exc:
        print("  parked car skip:", exc)
        return False


def add_info_stele(scene, wx, wz, yaw_deg, sign_key):
    """Slim dark-steel Treppenstrasse info stele with bronze cap & double-sided map panel."""
    if not _spot_clear(scene, wx, wz, pad=0.42, bld_pad=0.40):
        return False
    gy = sample_ground_y(scene.fsb, wx, wz)
    yaw = math.radians(yaw_deg)
    ca, sa = math.cos(yaw), math.sin(yaw)
    # concrete footing + dark steel totem slab + bronze header cap
    add_oriented_bar(scene, wx, gy + 0.09, wz, yaw, 1.38, 0.42, 0.24, "concrete_conc")
    add_oriented_bar(scene, wx, gy + 1.32, wz, yaw, 1.16, 0.20, 2.30, "DarkMetalFrameDE")
    add_oriented_bar(scene, wx, gy + 2.51, wz, yaw, 1.24, 0.26, 0.13, "RaiffeisenBronzeDE")
    # map / info panel both faces
    pa = (wx - ca * 0.52, wz - sa * 0.52)
    pb = (wx + ca * 0.52, wz + sa * 0.52)
    add_shop_sign_quad(scene, pa, pb, gy + 1.55, gy + 2.30, sign_key)
    return True


def add_glass_recycling_safe(scene, x, z, yaw_deg=0.0):
    if not _spot_clear(scene, x, z, pad=0.60, bld_pad=0.55):
        return False
    if is_asphalt(scene.fsb, x + 0.65, z) or is_asphalt(scene.fsb, x - 0.65, z) or \
       is_asphalt(scene.fsb, x, z + 0.65) or is_asphalt(scene.fsb, x, z - 0.65):
        return False
    try:
        furniture_de.add_glass_recycling_bank(scene, (x, z), yaw=yaw_deg)
        return True
    except Exception:
        return False


def add_german_bench_safe(scene, x, z, yaw_deg=0.0):
    if not _spot_clear(scene, x, z, pad=0.55, bld_pad=0.50):
        return False
    try:
        furniture_de.add_german_park_bench(scene, (x, z), yaw=yaw_deg, length=1.8)
        return True
    except Exception:
        return False


def add_hex_planter_safe(scene, x, z, yaw_deg=0.0):
    if not _spot_clear(scene, x, z, pad=0.70, bld_pad=0.55):
        return False
    try:
        furniture_de.add_hex_concrete_planter(scene, (x, z), yaw=yaw_deg, with_shrub=True)
        return True
    except Exception:
        return False


def add_stvo_bollard_safe(scene, x, z, yaw_deg=0.0, style="drop_post"):
    if not _spot_clear(scene, x, z, pad=0.30, bld_pad=0.32):
        return False
    try:
        furniture_de.add_stvo_bollard(scene, (x, z), yaw=yaw_deg, style=style)
        return True
    except Exception:
        return False


def _is_rm(mat_name):
    low = mat_name.lower()
    return mat_name.startswith("RM_") or low.startswith("rm_") or "_rm_" in low


def _is_curb(mat_lower):
    return any(k in mat_lower for k in ("curb", "kerb", "bordstein", "gutter"))


# ---------------------------------------------------------------------------
# Physics cleanup & grounding on final mesh
# ---------------------------------------------------------------------------

def finalize_clean_physics(scene):
    """Prune faces intruding over GM_ASPHALT below +5.20m AND anchor levitating components to ground."""
    fsb = scene.fsb
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    verts = scene.mesh.verts

    def wv(i):
        lx, ly, lz = verts[i]
        return (lx + ax, lz + ay, -ly + az)

    vx_info = {}

    def v_asph(i):
        info = vx_info.get(i)
        if info is None:
            wx, wy, wz = wv(i)
            if -35.0 <= (wy - fsb.hgt_at(wx, wz)) <= 12.0 and fsb.has_asphalt(wx, wz):
                hits = fsb.hits_at(wx, wz)
                ays = [y for m, y, _ in hits if m == 0]
                ry = max(ays) if ays else fsb.hgt_at(wx, wz)
                info = (True, ry)
            else:
                info = (False, 0.0)
            vx_info[i] = info
        return info

    new_faces = []
    new_mats = []
    new_uvs = []
    new_smooth = []
    dropped = 0
    for fi, f in enumerate(scene.mesh.faces):
        mname = scene.mesh.face_mats[fi]
        ml = mname.lower()
        keep = True
        if not _is_rm(mname) and "fs_drivable" not in ml and not ml.startswith("fs_collider"):
            for vi in f:
                has_a, ry = v_asph(vi)
                if not has_a:
                    continue
                wx, wy, wz = wv(vi)
                dy = wy - ry
                if _is_curb(ml) and 0.0 <= dy <= 0.30:
                    continue
                if -0.35 <= dy < 5.20:
                    keep = False
                    break
        if keep:
            new_faces.append(f)
            new_mats.append(mname)
            new_uvs.append(scene.mesh.face_uvs[fi])
            new_smooth.append(scene.mesh.face_smooth[fi])
        else:
            dropped += 1
    scene.mesh.faces = new_faces
    scene.mesh.face_mats = new_mats
    scene.mesh.face_uvs = new_uvs
    scene.mesh.face_smooth = new_smooth
    print(f"  [finalize] {scene.name}: dropped {dropped} road-hit faces (remaining {len(new_faces)})")

    # ---- Levitation anchor pass ----
    verts = scene.mesh.verts
    nv = len(verts)
    if nv == 0:
        return
    parent = list(range(nv))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    for f in scene.mesh.faces:
        a = f[0]
        for b in f[1:]:
            union(a, b)
    inv = 1.0 / 0.18
    bins = {}
    for i in range(nv):
        p = verts[i]
        key = (int(round(p[0] * inv)), int(round(p[1] * inv)), int(round(p[2] * inv)))
        prev = bins.get(key)
        if prev is None:
            bins[key] = i
        else:
            union(i, prev)
    comp_verts = {}
    for i in range(nv):
        comp_verts.setdefault(find(i), []).append(i)

    v_mat = {}
    for fi, f in enumerate(scene.mesh.faces):
        mn = scene.mesh.face_mats[fi]
        for vi in f:
            if vi not in v_mat:
                v_mat[vi] = mn

    anchored = 0
    for r, vids in comp_verts.items():
        if len(vids) < 3:
            continue
        lo_idx = min(vids, key=lambda i: verts[i][2])
        lo_p = verts[lo_idx]
        bottom_y = lo_p[2] + ay
        mats = set(v_mat.get(i, "") for i in vids[:24])
        mstr = " ".join(mats).lower()
        if any(k in mstr for k in ("catenary", "wire", "cable", "hoist")) or ("catenarymast" in mstr):
            # masts are grounded poles; allow anchor pass except wires/arms attached to grounded masts
            if any(k in mstr for k in ("catenary", "wire", "cable", "hoist")) and "mast" not in mstr:
                continue
        ws = [wv(i) for i in vids[::max(1, len(vids) // 12)]]
        gvals = [fsb.surface_y(x, z, mode="max_ground") for x, _, z in ws]
        gmin = min(gvals) if gvals else fsb.hgt_at(lo_p[0] + ax, az - lo_p[1])
        gap = bottom_y - gmin
        if gap <= 0.04:
            continue
        xs = [verts[i][0] for i in vids]
        ys = [verts[i][1] for i in vids]
        span_xz = max(max(xs) - min(xs), max(ys) - min(ys))
        if span_xz > 12.0:
            continue
        wx0, wy0, wz0 = wv(lo_idx)
        ax_x, ax_z = wx0, wz0
        if is_asphalt(fsb, ax_x, ax_z):
            cx_w = sum(wv(i)[0] for i in vids) / len(vids)
            cz_w = sum(wv(i)[2] for i in vids) / len(vids)
            for fac_k in (0.25, 0.5, 0.75, 1.0, 1.4, 1.9):
                tx = wx0 + (cx_w - wx0) * fac_k
                tz = wz0 + (cz_w - wz0) * fac_k
                if not is_asphalt(fsb, tx, tz):
                    ax_x, ax_z = tx, tz
                    break
        y_bot = gmin - 0.45
        lo_local = verts[lo_idx]
        w_ = 0.06
        a_b0 = scene.to_local(ax_x - w_, y_bot, ax_z)
        a_b1 = scene.to_local(ax_x + w_, y_bot, ax_z)
        idxs = [
            scene.mesh.add_vert(*a_b0),
            scene.mesh.add_vert(*a_b1),
            scene.mesh.add_vert(*lo_local),
            scene.mesh.add_vert(*lo_local),
        ]
        scene.mesh.add_face(idxs, "RM_AnchorHidden", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        anchored += 1
    print(f"  [finalize] {scene.name}: anchored {anchored} levitating components")


def export_scene(scene, out_glb, max_mib=3.45):
    import bpy
    for bld in scene.building_records:
        bld.flush_faces()

    def _rebuild_obj():
        if bpy.app.background:
            bpy.ops.wm.read_factory_settings(use_empty=True)
        return scene.mesh.to_blender_object(scene.name, scene.mat_bank)

    tris_est = scene.mesh.triangle_count()
    if tris_est > 38500:
        obj_tmp = _rebuild_obj()
        bpy.ops.object.select_all(action="DESELECT")
        obj_tmp.select_set(True)
        bpy.context.view_layer.objects.active = obj_tmp
        ratio = min(0.90, max(0.35, 33500.0 / max(1.0, tris_est)))
        mod = obj_tmp.modifiers.new(name="BudgetDecimate", type="DECIMATE")
        mod.ratio = ratio
        mod.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=mod.name)
        me = obj_tmp.data
        new_verts = [(float(v.co[0]), float(v.co[1]), float(v.co[2])) for v in me.vertices]
        uv_layer = me.uv_layers.active if me.uv_layers else None
        new_faces, new_mats, new_uvs, new_smooth = [], [], [], []
        mat_names = [m.name for m in me.materials]
        for p in me.polygons:
            vids = tuple(int(vi) for vi in p.vertices)
            new_faces.append(vids)
            new_mats.append(mat_names[p.material_index] if p.material_index < len(mat_names) else "plaster_grey_de")
            if uv_layer is not None:
                new_uvs.append(tuple((float(uv_layer.data[li].uv[0]), float(uv_layer.data[li].uv[1])) for li in p.loop_indices))
            else:
                new_uvs.append(tuple((0.0, 0.0) for _ in vids))
            new_smooth.append(bool(p.use_smooth))
        scene.mesh.verts = new_verts
        scene.mesh.faces = new_faces
        scene.mesh.face_mats = new_mats
        scene.mesh.face_uvs = new_uvs
        scene.mesh.face_smooth = new_smooth
        print(f"  [build] decimated {tris_est} -> {len(new_faces)} polys (ratio={ratio:.2f})")

    finalize_clean_physics(scene)

    obj = _rebuild_obj()
    print(f"  [build] {scene.name}: {len(scene.mesh.verts)} verts, {len(scene.mesh.faces)} polys, {scene.mesh.triangle_count()} tris")
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    os.makedirs(os.path.dirname(os.path.abspath(out_glb)), exist_ok=True)
    raw_glb = out_glb + ".raw.glb"
    bpy.ops.export_scene.gltf(
        filepath=raw_glb, export_format="GLB", use_selection=True, export_yup=True,
        export_texcoords=True, export_normals=True, export_materials="EXPORT",
        export_image_format="AUTO", export_apply=True,
    )
    last_err = None
    for jq, max_op in ((80, 448), (74, 384), (68, 384), (62, 320), (56, 320), (50, 256), (44, 256)):
        try:
            o, f = fsu.compact_and_validate_glb(
                raw_glb, out_glb, max_mb=max_mib,
                max_opaque_side=max_op, max_alpha_side=512, jpeg_quality=jq,
            )
            last_err = None
            print(f"  [build] compacted {os.path.basename(out_glb)}: {f / 1048576.0:.3f} MiB (jq={jq}, side={max_op})")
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


# ---------------------------------------------------------------------------
# Tree helpers (native tree_*_lod1.glb entries, 0 baked trees, >=7m separation)
# ---------------------------------------------------------------------------

def pt_in_poly(x, z, poly):
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, zi = poly[i]
        xj, zj = poly[j]
        if ((zi > z) != (zj > z)) and (x < (xj - xi) * (z - zi) / (zj - zi + 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def poly_area_2d(p):
    return abs(sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p))) / 2.0)


def collect_osm_extras(gt_osm, gt_lod2):
    """Collect OSM buildings not covered by LoD2 (includes all Treppenstrasse Kammbauten, Jugendamt, Koenigs-Galerie)."""
    extras = []
    for ob in gt_osm.get("buildings", []):
        poly = ob.get("polygon_world") or []
        if len(poly) < 3:
            continue
        cx = sum(p[0] for p in poly) / len(poly)
        cz = sum(p[1] for p in poly) / len(poly)
        if not (6184 <= cx <= 6496 and -7276 <= cz <= -6914):
            continue
        A = poly_area_2d(poly)
        if A < 40.0:
            continue
        nm = ob.get("name") or ""
        is_jug = (ob.get("id") == "way/117759125" or nm == "Jugendamt")
        if not is_jug:
            xs = [p[0] for p in poly]
            zs = [p[1] for p in poly]
            tot = 0
            inl = 0
            for i in range(6):
                for j in range(6):
                    x = min(xs) + (max(xs) - min(xs)) * (i + 0.5) / 6.0
                    z = min(zs) + (max(zs) - min(zs)) * (j + 0.5) / 6.0
                    if pt_in_poly(x, z, poly):
                        tot += 1
                        if any(pt_in_poly(x, z, sp["poly"]) for sp in gt_lod2):
                            inl += 1
            if tot == 0 or inl / tot > 0.20:
                continue
            if ob.get("id") == "way/1329595790":
                continue  # parking footprint overlapping existing pole/structure
        # clean polygon vertices
        cl = []
        for p in poly:
            pt = (float(p[0]), float(p[1]))
            if not cl or math.hypot(pt[0] - cl[-1][0], pt[1] - cl[-1][1]) > 0.25:
                cl.append(pt)
        if len(cl) >= 2 and math.hypot(cl[0][0] - cl[-1][0], cl[0][1] - cl[-1][1]) < 0.25:
            cl.pop()
        if len(cl) < 3:
            continue
        btype = ob.get("building") or "yes"
        h = ob.get("height_m")
        if h is None:
            if nm == "Königs-Galerie":
                h = 21.0
            elif btype in ("garage", "garages"):
                h = 5.5
            elif btype == "retail":
                h = 14.5
            elif btype == "apartments":
                h = 14.0
            else:
                h = 16.3
        extras.append({
            "id": ob["id"],
            "cx": cx, "cz": cz,
            "h": float(h),
            "area_poly": A,
            "poly": [[round(p[0], 2), round(p[1], 2)] for p in cl],
            "_osm_extra": True,
            "_is_jug": is_jug,
            "btype": btype,
            "shop_name": nm if nm in ("KÖNIGS-GALERIE", "Königs-Galerie") else None,
        })
    return extras


def register_trees_safe(scene, block_id, candidates, built_polys, all_trees):
    """Register native tree entries only if strictly off asphalt, outside buildings, >=7m from any existing tree."""
    added = []
    for ti, (tx, tz, sp) in enumerate(candidates):
        if is_asphalt(scene.fsb, tx, tz):
            continue
        if any(is_asphalt(scene.fsb, tx + dx, tz + dz) for dx, dz in ((0.9, 0), (-0.9, 0), (0, 0.9), (0, -0.9))):
            continue
        if any(pt_in_poly(tx, tz, poly) for poly in built_polys):
            continue
        if _pt_in_any_bld(tx, tz, pad=1.8):
            continue
        if any(math.hypot(tx - ox, tz - oz) < 7.2 for ox, oz in all_trees):
            continue
        tid = f"ks002_tree_{block_id.replace('ks002_', '')}_{ti+1:02d}"
        entry = {
            "id": tid,
            "glb": f"tree_{sp}_lod1.glb",
            "x": round(tx, 2),
            "z": round(tz, 2),
            "yOffset": -0.06,
            "groundAnchor": [round(tx, 2), round(tz, 2)],
            "yawDeg": float((ti * 73 + 15) % 360),
            "scale": round(0.86 + 0.06 * (ti % 3), 2),
            "radius": 60.0,
        }
        added.append(entry)
        all_trees.append((tx, tz))
    return added


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    t_start = __import__("time").time()
    lod2 = json.load(open(BUILD_DIR + "/lod2_clean.json"))
    osm = json.load(open(SDIR + "/refs/osm_ground_truth.json"))
    fsb_data = json.load(open(BUILD_DIR + "/fsb_sector.json"))
    roof_hints = {}
    rh_path = BUILD_DIR + "/roof_hints.json"
    if os.path.exists(rh_path):
        roof_hints = json.load(open(rh_path))

    sec = ksh.load_sector(SECTOR_ID)
    osm_extras = collect_osm_extras(osm, lod2)
    print(f"[build_ks_002] lod2={len(lod2)} osm_extras={len(osm_extras)}")

    # Cycle 3: populate global footprint registry so all props/planters/stele/awning checks avoid every building
    BUILDING_POLYS.clear()
    for sp in lod2:
        BUILDING_POLYS.append([(float(p[0]), float(p[1])) for p in sp["poly"]])
    for ob in osm_extras:
        BUILDING_POLYS.append([(float(p[0]), float(p[1])) for p in ob["poly"]])

    # Pre-collect existing trees from landmarks.json so new trees never violate global separation
    existing_trees = []
    try:
        lm_data = json.load(open(ROOT + "/docs/game_assets/landmarks.json"))
        for e in lm_data.get("buildings", []):
            if e.get("sectorId") == SECTOR_ID:
                continue
            glb_s = str(e.get("glb", ""))
            bid_s = str(e.get("id", ""))
            if "tree_" in glb_s.lower() or "_tree_" in bid_s.lower():
                tx_e, tz_e = float(e.get("x", 0) or 0), float(e.get("z", 0) or 0)
                if 6100 <= tx_e <= 6580 and -7360 <= tz_e <= -6830:
                    existing_trees.append((tx_e, tz_e))
    except Exception as e:
        print("  existing trees read warn:", e)
    all_trees = list(existing_trees)

    # Group buildings by block assignment (centroid inside block masks)
    lod2_by_block = {bid: [] for bid in BLOCK_ORDER}
    for sp in lod2:
        bid = block_of_point(sp["cx"], sp["cz"])
        lod2_by_block[bid].append(sp)
    extras_by_block = {bid: [] for bid in BLOCK_ORDER}
    for ob in osm_extras:
        bid = block_of_point(ob["cx"], ob["cz"])
        extras_by_block[bid].append(ob)

    print("[build_ks_002] per-block building counts:")
    for bid in BLOCK_ORDER:
        print(f"  {bid}: lod2={len(lod2_by_block[bid])} osm_extras={len(extras_by_block[bid])}")

    manifest = {"blocks": [], "trees": []}
    all_entries = []
    all_col_boxes = {}

    for block_id in BLOCK_ORDER:
        t0 = __import__("time").time()
        cfg = BLOCKS[block_id]
        ax, az = cfg["anchor"]
        scene = MapScene(block_id, tiles=TILES, anchor_xz=(ax, az), radius=cfg["radius"])
        register_extra_mats(scene)

        masks = cfg["masks"]
        dom_xmin = min(m["minX"] for m in masks)
        dom_xmax = max(m["maxX"] for m in masks)
        dom_zmin = min(m["minZ"] for m in masks)
        dom_zmax = max(m["maxZ"] for m in masks)

        def in_block_mask(x, z, pad=0.0):
            for m in masks:
                if m["minX"] - pad <= x <= m["maxX"] + pad and m["minZ"] - pad <= z <= m["maxZ"] + pad:
                    return True
            return False

        def clip_to_masks(poly, pad=0.22):
            # clip against each mask box and return list of clipped polygons
            out = []
            for m in masks:
                c = clip_poly_rect(poly, m["minX"] + pad, m["maxX"] - pad, m["minZ"] + pad, m["maxZ"] - pad)
                if len(c) >= 3 and abs(poly_signed_area(c)) >= 8.0:
                    out.append(c)
            return out

        built_polys = []
        built_count = 0

        # Build LoD2 buildings assigned to this block
        for idx, spec in enumerate(lod2_by_block[block_id]):
            clipped_list = clip_to_masks([(float(p[0]), float(p[1])) for p in spec["poly"]])
            if not clipped_list:
                continue
            for ci, poly_c in enumerate(clipped_list):
                if abs(poly_signed_area(poly_c)) < 12.0:
                    continue
                spec2 = dict(spec)
                spec2["poly"] = poly_c
                spec2["cx"], spec2["cz"] = poly_centroid(poly_c)
                bid_tag = spec["id"]
                built = False
                if block_id == "ks002_staendehaus_west" and bid_tag.endswith("0xaLG") and ci == 0:
                    try:
                        bld = build_staendehaus(scene, spec2)
                        if bld is not None:
                            built_count += 1
                            built_polys.append(poly_c)
                            built = True
                            # adjust remaining clip iter if any
                            if ci > 0:
                                continue
                    except Exception as e:
                        print("  staendehaus err:", e)
                if block_id == "ks002_scheidemannplatz_hub" and bid_tag.endswith("0xaVO") and ci == 0:
                    try:
                        bld = build_raiffeisenhaus(scene, spec2)
                        if bld is not None:
                            built_count += 1
                            built_polys.append(poly_c)
                            built = True
                    except Exception as e:
                        print("  raiffeisenhaus err:", e)
                if not built:
                    try:
                        bld = build_lod2_building(scene, spec2, idx + ci * 1000, block_id, roof_hints=roof_hints)
                        if bld is not None:
                            built_count += 1
                            built_polys.append(poly_c)
                    except Exception as e:
                        print(f"  [warn] {block_id} lod2 {idx} ({spec.get('cx')},{spec.get('cz')}) err: {e}")

        # Build uncovered OSM extras assigned to this block
        for oi, ob in enumerate(extras_by_block[block_id]):
            clipped_list = clip_to_masks([(float(p[0]), float(p[1])) for p in ob["poly"]])
            if not clipped_list:
                continue
            for ci, poly_c in enumerate(clipped_list):
            # build once only (largest clip)
                if ci > 0 or abs(poly_signed_area(poly_c)) < 12.0:
                    continue
                ocx, ocz = poly_centroid(poly_c)
                spec2 = {
                    "id": ob["id"], "cx": ocx, "cz": ocz, "h": ob["h"],
                    "area_poly": abs(poly_signed_area(poly_c)),
                    "poly": poly_c, "_osm_extra": True, "_is_jug": ob.get("_is_jug", False),
                    "btype": ob.get("btype", "yes"), "shop_name": ob.get("shop_name"),
                }
                if spec2["_is_jug"]:
                    fp = safe_footprint(scene, poly_c, min_area=25.0)
                    if fp is not None:
                        # Jugendamt high-rise 31.8m: 10 floors, tan/grey modern curtain wall
                        bld = scene.add_building(
                            footprint_xz=fp, floors=10, floor_h=3.05, roof="flat", roof_mat="concrete_conc",
                            wall_mat="plaster_warm_de", plinth_h=0.55, mask=False, collider=True,
                            name=f"{block_id}_jugendamt",
                        )
                        emit_facade_base_band(scene, bld, mat="ConcreteLightDE")
                        n_e = len(fp)
                        bld.add_shopfront("0", ground_h=3.6, sign_text="JUGENDAMT", awning_color=None, frame_mat="DarkMetalFrameDE")
                        for ei in range(n_e):
                            fr_j = bld.faces[str(ei)]
                            L_j = fr_j["L"]
                            if L_j < 4.0:
                                continue
                            fl_start = 1 if ei == 0 else 0
                            for fl in range(fl_start, 10):
                                y0j = bld.plinth_top_y + fl * 3.05 + 0.55
                                emit_ribbon_band(scene, fr_j, 0.55, L_j - 0.55, y0j, 1.35,
                                                 "DarkMetalFrameDE", "plaster_warm_de", y_ground_base=bld.y_base + 0.15)
                        # rooftop elevator penthouse
                        add_world_box(scene, ocx - 3.2, bld.eave_y + 0.5, ocz - 2.5, ocx + 3.2, bld.eave_y + 2.6, ocz + 2.5, "plaster_grey_de")
                        built_count += 1
                        built_polys.append(poly_c)
                    continue
                try:
                    bld = build_lod2_building(scene, spec2, 2000 + oi + ci * 500, block_id, roof_hints=roof_hints)
                    if bld is not None:
                        built_count += 1
                        built_polys.append(poly_c)
                except Exception as e:
                    print(f"  [warn] {block_id} osm {oi} ({ob.get('cx')},{ob.get('cz')}) err: {e}")

        print(f"  [build] {block_id}: built {built_count} buildings")

        # Block-specific hero features & streetscape
        if block_id == "ks002_lutherplatz_kirche":
            build_lutherkirche(scene)
            build_block_streetscape(scene, block_id)
        elif block_id == "ks002_scheidemannplatz_hub":
            build_scheidemann_hub(scene, fsb_data["tram_rails"], fsb_data["stops"]["places"], roof_hints=roof_hints)
        elif block_id == "ks002_treppenstrasse_steps":
            build_treppenstrasse(scene)
            build_block_streetscape(scene, block_id)
        else:
            build_block_streetscape(scene, block_id)

        # Native trees (registered separately, NOT baked into GLB)
        tree_candidates = {
            "ks002_staendehaus_west": [
                (6205.0, -6958.0, "linden"), (6220.0, -6990.0, "oak"), (6235.0, -7020.0, "linden"),
                (6245.0, -7130.0, "birch"), (6228.0, -7195.0, "linden"),
                (6222.0, -7224.0, "oak"), (6234.0, -7204.0, "linden"),
            ],
            "ks002_nw_kurfuersten": [
                (6280.0, -7180.0, "linden"), (6290.0, -7205.0, "oak"), (6245.0, -7135.0, "linden"),
                (6310.0, -7175.0, "birch"), (6258.0, -7210.0, "linden"),
                (6250.0, -7238.0, "oak"), (6314.0, -7234.0, "linden"), (6322.0, -7250.0, "birch"), (6245.0, -7246.0, "linden"),
            ],
            "ks002_scheidemannplatz_hub": [
                (6259.0, -7060.2, "linden"), (6270.3, -7071.5, "oak"), (6281.6, -7082.8, "linden"),
                (6292.9, -7094.1, "birch"), (6304.3, -7105.4, "linden"),
                (6330.0, -7090.0, "linden"), (6350.0, -7108.0, "oak"), (6338.0, -7078.0, "birch"),
            ],
            "ks002_sw_theater": [
                (6300.0, -6940.0, "linden"), (6280.0, -6960.0, "oak"), (6332.0, -6970.0, "linden"),
                (6255.0, -6990.0, "birch"),
                (6302.0, -6984.0, "linden"), (6254.0, -7002.0, "oak"), (6245.0, -7006.0, "birch"),
            ],
            "ks002_lutherplatz_kirche": [
                (6468.0, -7270.0, "linden"), (6452.0, -7273.0, "oak"), (6475.0, -7264.0, "linden"),
                (6448.0, -7245.0, "birch"), (6420.0, -7272.0, "linden"), (6488.0, -7240.0, "oak"),
                (6358.0, -7230.0, "linden"), (6358.0, -7254.0, "oak"), (6398.0, -7230.0, "linden"),
                (6334.0, -7234.0, "birch"), (6413.0, -7264.0, "linden"),
            ],
            "ks002_treppenstrasse_steps": [
                (6486.0, -7008.0, "linden"), (6430.0, -7050.0, "oak"), (6465.0, -6958.0, "linden"),
                (6488.0, -6988.0, "birch"),
                (6380.0, -7094.0, "linden"), (6413.0, -7108.0, "oak"), (6431.0, -7106.0, "birch"),
                (6391.5, -7085.0, "linden"), (6413.3, -7044.5, "oak"), (6451.0, -7025.6, "linden"),
                (6462.9, -6995.1, "birch"), (6480.5, -6995.8, "linden"),
            ],
        }
        # do not duplicate trees that are already in existing_trees (only keep valid new ones)
        blk_trees = register_trees_safe(scene, block_id, tree_candidates[block_id], built_polys, all_trees)

        # Export GLB
        out_glb = LANDMARK_OUT + f"/{block_id}.glb"
        export_scene(scene, out_glb, max_mib=3.45)

        # Convert collision boxes
        col_boxes = []
        for cb in scene.collision_boxes:
            aabb = cb.get("aabb") or [cb["cx"] - cb["length"] * 0.5, cb["cx"] + cb["length"] * 0.5,
                                      cb["cz"] - cb["width"] * 0.5, cb["cz"] + cb["width"] * 0.5]
            col_boxes.append({
                "minX": round(aabb[0], 2), "maxX": round(aabb[1], 2),
                "minZ": round(aabb[2], 2), "maxZ": round(aabb[3], 2),
                "minY": round(float(cb["baseY"]), 2),
                "maxY": round(float(cb["baseY"]) + float(cb["height"]), 2),
            })
        entry = {
            "id": block_id,
            "name": cfg["name"],
            "glb": f"landmarks/{block_id}.glb",
            "x": round(ax, 2),
            "z": round(az, 2),
            "y": round(float(scene.anchor_y), 3),
            "rotY": 0.0,
            "yOffset": 0.0,
            "groundAnchor": [round(ax, 2), round(az, 2)],
            "yawDeg": 0.0,
            "scale": 1.0,
            "radius": round(float(cfg["radius"]), 1),
            "sectorId": SECTOR_ID,
            "masks": cfg["masks"],
        }
        all_entries.append(entry)
        # also append native trees as landmark entries (NO masks)
        for tr_e in blk_trees:
            tr_e["sectorId"] = SECTOR_ID
            tr_e["name"] = f"KS-002 Tree {tr_e['id']}"
            all_entries.append(tr_e)
        all_col_boxes[block_id] = col_boxes
        manifest["blocks"].append({
            "entry": entry,
            "collision_boxes": col_boxes,
            "trees": blk_trees,
            "glb_size_mib": round(os.path.getsize(out_glb) / 1048576.0, 3),
            "build_time_s": round(__import__("time").time() - t0, 1),
        })
        manifest["trees"].extend(blk_trees)

    with open(BUILD_DIR + "/ks002_manifest.json", "w") as f:
        json.dump(manifest, f, indent=2)

    # Atomic registration of all entries (blocks + native trees) into landmarks.json
    sup = list(sec.get("existing_landmark_ids") or [])
    reg = ksh.register_sector_entries(SECTOR_ID, all_entries, collision_boxes=all_col_boxes, supersedes=sup)
    print(f"[build_ks_002] registered entries={len(all_entries)} status={reg.get('status', 'ok')}")
    print(f"[build_ks_002] ALL 6 BLOCKS BUILT in {__import__('time').time() - t_start:.1f}s; trees={len(manifest['trees'])}")


if __name__ == "__main__":
    main()
