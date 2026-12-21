# -*- coding: utf-8 -*-
"""KS-069 Brasselsberg Dorf & Emmauskirche - Cycle 3 builder (8 disjoint sub-block GLBs).

Hillside village on the Brasselsberg / Dornberg slope. Heroes: Emmauskirche (1952 hall church
with SW bell tower and slate spire), Emmaus community hall, Nahkauf village supermarket,
Bismarckturm on the west ridge (434 m), NW hotel, Schule Brasselsberg, Vereinsheim.
Generic LoD2/OSM building stock (718 buildings >= 25 m2) uses mapkit shells + lightweight
proud-framed windows. Street furniture, alpha-mask hedges and native tree_*_lod1.glb trees.
"""
import os, sys, json, math, random, time
import numpy as np

ROOT = "/home/user/Projects/drivesim/driving-simulator.blend"
for _p in (ROOT + "/models/baunatal_redzone_v300", ROOT + "/models/baunatal_v300", ROOT + "/models/kassel_v400/tools"):
    if _p not in sys.path:
        sys.path.insert(0, _p)
try:
    import PIL
except Exception:
    pass
import bpy

from mapkit import MapScene, furniture_de
from mapkit.terrain_math import sample_ground_y, is_asphalt, footprint_min_ground_y
import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh
import baunatal_core_fsb_utils as fsu

SECTOR_ID = "KS-069"
SDIR = os.path.join(ROOT, "models/kassel_v400/sectors", SECTOR_ID)
BUILD_DIR = os.path.join(SDIR, "build")
EXPORTS_DIR = os.path.join(SDIR, "exports")
LANDMARK_OUT = os.path.join(ROOT, "docs/game_assets/landmarks")
BBOX = (400.0, 2200.0, -4350.0, -3500.0)

# 15 FSB tiles covering the sector + 120 m pad, matching the audit sampler exactly.
ALL_TILES = [(ix, iz) for ix in range(400, 405) for iz in range(391, 394)]

# Cycle 3: 8 balanced strictly disjoint sub-blocks (z cut -3870; S x cuts 880/1080/1280; N x cuts 760/1000/1240)
BLOCKS = {
    "ks069_bismarckturm_sw": {
        "name": "KS-069 Bismarckturm / Suedwesthang",
        "anchor": (640.0, -4110.0),
        "domain": (400.0, 880.0, -4350.0, -3870.0),
        "masks": [{"minX": 400.5, "maxX": 879.5, "minZ": -4349.5, "maxZ": -3870.5}],
    },
    "ks069_emmaus_kirche_sued": {
        "name": "KS-069 Emmauskirche / Dorfkern Sued",
        "anchor": (980.0, -4110.0),
        "domain": (880.0, 1080.0, -4350.0, -3870.0),
        "masks": [{"minX": 880.5, "maxX": 1079.5, "minZ": -4349.5, "maxZ": -3870.5}],
    },
    "ks069_osthang_sued": {
        "name": "KS-069 Osthang Sued",
        "anchor": (1180.0, -4110.0),
        "domain": (1080.0, 1280.0, -4350.0, -3870.0),
        "masks": [{"minX": 1080.5, "maxX": 1279.5, "minZ": -4349.5, "maxZ": -3870.5}],
    },
    "ks069_doenche_sued": {
        "name": "KS-069 Doenche / Ost Sued",
        "anchor": (1740.0, -4110.0),
        "domain": (1280.0, 2200.0, -4350.0, -3870.0),
        "masks": [{"minX": 1280.5, "maxX": 2199.5, "minZ": -4349.5, "maxZ": -3870.5}],
    },
    "ks069_hotel_nordwest": {
        "name": "KS-069 Hotel Nordwest / Dornbergrand",
        "anchor": (580.0, -3685.0),
        "domain": (400.0, 760.0, -3870.0, -3500.0),
        "masks": [{"minX": 400.5, "maxX": 759.5, "minZ": -3869.5, "maxZ": -3500.5}],
    },
    "ks069_dorf_nord": {
        "name": "KS-069 Brasselsberg Dorf Nord",
        "anchor": (880.0, -3685.0),
        "domain": (760.0, 1000.0, -3870.0, -3500.0),
        "masks": [{"minX": 760.5, "maxX": 999.5, "minZ": -3869.5, "maxZ": -3500.5}],
    },
    "ks069_schule_west": {
        "name": "KS-069 Schule / Sandbuschweg Nordost",
        "anchor": (1120.0, -3685.0),
        "domain": (1000.0, 1240.0, -3870.0, -3500.0),
        "masks": [{"minX": 1000.5, "maxX": 1239.5, "minZ": -3869.5, "maxZ": -3500.5}],
    },
    "ks069_doenche_nord": {
        "name": "KS-069 Doenche / Ost Nord",
        "anchor": (1720.0, -3685.0),
        "domain": (1240.0, 2200.0, -3870.0, -3500.0),
        "masks": [{"minX": 1240.5, "maxX": 2199.5, "minZ": -3869.5, "maxZ": -3500.5}],
    },
}
BLOCK_ORDER = list(BLOCKS.keys())
# Cycle 4: keep summit / plaza sightlines free of native tree trunks
TREE_EXCLUDES = [(403.3, -4161.5, 19.0), (984.5, -4019.0, 12.0)]
# Cycle 3 per-block sidewalk triangle budgets (spread across all streets in the block)
SIDEWALK_CAPS = {
    "ks069_bismarckturm_sw": 3100,
    "ks069_emmaus_kirche_sued": 1750,
    "ks069_osthang_sued": 3600,
    "ks069_doenche_sued": 1850,
    "ks069_hotel_nordwest": 2400,
    "ks069_dorf_nord": 1500,
    "ks069_schule_west": 1150,
    "ks069_doenche_nord": 3200,
}
# Cycle 5: relaxed fallback budgets closing short steep-lane gaps (smaller chunks, narrower 1.25 m walk)
SIDEWALK_RELAX_CAPS = {
    "ks069_dorf_nord": 2100,
    "ks069_schule_west": 1500,
    "ks069_doenche_sued": 900,
}
# Cycle 6: blocks carrying new corner paving/fillets trim other decorative budgets to stay <= 22.5k tris (no decimation)
EXTRA_DETAIL_REDUCE = {"ks069_bismarckturm_sw", "ks069_doenche_nord"}

# Building ids handled by bespoke hero builders (skipped in the generic pass)
HERO_IDS = {
    "way/163443218",            # Emmauskirche
    "way/1047508545",           # Emmaus community hall
    "way/163443217",            # Nahkauf
    "way/1047508544",           # Pfarrhaus / Gemeindehaus
    "way/264671375",            # Bismarckturm
    "way/318297394",            # Schule Brasselsberg
    "way/207836720",            # NW hotel
    "Building_DEHE06180000vhSi",  # Vereinsheim
}

WALL_MATS = [
    "plaster_cream_de", "plaster_warm_de", "PlasterOchreDE", "PlasterRoseDE",
    "plaster_cream_de", "plaster_warm_de", "PlasterWhiteDE", "PlasterOchreDE",
    "PlasterRoseDE", "PlasterSageDE", "plaster_grey_de", "plaster_warm_de",
    "PlasterWhiteDE", "plaster_cream_de", "plaster_warm_de", "PlasterOchreDE",
]
ROOF_PITCHED = ["roof_clay_de", "roof_clay_de", "roof_clay_de", "roof_clay_de", "roof_slate_de", "roof_slate_de"]
ROOF_FLAT = ["roof_slate_de", "concrete_conc", "roof_slate_de"]


# ---------------------------------------------------------------------------
# Geometry helpers
# ---------------------------------------------------------------------------

def poly_signed_area(pts):
    s = 0.0
    for i in range(len(pts)):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % len(pts)]
        s += x0 * z1 - x1 * z0
    return 0.5 * s


def poly_centroid(pts):
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def ensure_ccw(pts):
    return list(reversed(pts)) if poly_signed_area(pts) > 0 else list(pts)


def shrink_toward_centroid(pts, factor):
    cx, cz = poly_centroid(pts)
    return [(cx + (p[0] - cx) * factor, cz + (p[1] - cz) * factor) for p in pts]


def _covers_asphalt(scene, x, z, pad=0.85):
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


def safe_footprint(scene, pts, min_area=20.0, pad=0.85):
    pts = ensure_ccw(pts)
    if len(pts) < 3 or abs(poly_signed_area(pts)) < min_area:
        return None
    for fac in (1.0, 0.985, 0.965, 0.94, 0.91, 0.88, 0.84, 0.80, 0.75, 0.70, 0.65):
        test = shrink_toward_centroid(pts, fac)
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
            if _covers_asphalt(scene, cx, cz, pad=pad):
                continue
            clean = []
            for p in test:
                if not clean or math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > 0.20:
                    clean.append(p)
            if len(clean) >= 2 and math.hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) <= 0.20:
                clean.pop()
            if len(clean) < 3 or abs(poly_signed_area(clean)) < min_area:
                return None
            if any(math.hypot(clean[(i + 1) % len(clean)][0] - clean[i][0],
                              clean[(i + 1) % len(clean)][1] - clean[i][1]) < 0.12 for i in range(len(clean))):
                return None
            return clean
    return None


def clean_poly(poly):
    """Remove duplicate / very short edges from a raw OSM/LoD2 footprint."""
    out = []
    for p in poly:
        q = (float(p[0]), float(p[1]))
        if not out or math.hypot(q[0] - out[-1][0], q[1] - out[-1][1]) > 0.30:
            out.append(q)
    while len(out) > 2 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) < 0.30:
        out.pop()
    return out


def convex_hull(pts):
    pts = sorted(set((round(p[0], 3), round(p[1], 3)) for p in pts))
    if len(pts) < 3:
        return pts

    def cr(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lo = []
    for p in pts:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    up = []
    for p in reversed(pts):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def min_area_obb(pts):
    """Min-area bounding rectangle -> (corners_ccw, area, long_axis_yaw_rad)."""
    h = convex_hull(pts)
    if len(h) < 3:
        return None, 0.0, 0.0
    best = None
    for i in range(len(h)):
        a = h[i]
        b = h[(i + 1) % len(h)]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 1e-6:
            continue
        ux, uz = dx / L, dz / L
        us = [(p[0] - a[0]) * ux + (p[1] - a[1]) * uz for p in h]
        vs = [-(p[0] - a[0]) * uz + (p[1] - a[1]) * ux for p in h]
        u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs)
        ar = (u1 - u0) * (v1 - v0)
        if best is None or ar < best[0]:
            corners = [(a[0] + ux * u - uz * v, a[1] + uz * u + ux * v)
                       for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
            best = (ar, corners, math.atan2(uz, ux))
    return ensure_ccw(best[1]), best[0], best[2]


def add_world_box(scene, x0, y0, z0, x1, y1, z1, mat, skip_bottom=True):
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    lmin = (x0 - ax, -(z1 - az), y0 - ay)
    lmax = (x1 - ax, -(z0 - az), y1 - ay)
    scene.mesh.add_box_world(lmin, lmax, mat, skip_bottom=skip_bottom)


def add_world_cyl(scene, wx, wz, y0, y1, radius, mat, segs=10, cap_top=True):
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    scene.mesh.add_cylinder_world(wx - ax, -(wz - az), y0 - ay, y1 - ay, radius, mat, segs=segs, cap_top=cap_top)


def obb_box(scene, cx, cz, yaw_deg, length, width, y0, y1, mat, yaw_off=0.0, skip_bottom=True, uv_scale=1.0):
    """Axis-aligned-in-local-frame world box rotated by yaw_deg (Blender-style: +X rotated toward +Z)."""
    a = math.radians(yaw_deg + yaw_off)
    ca, sa = math.cos(a), math.sin(a)
    hx, hz = length * 0.5, width * 0.5
    cs = [(cx + lx * ca - lz * sa, cz + lx * sa + lz * ca)
          for lx, lz in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz))]
    # corners in world XZ; use top quad + 4 wall quads
    def loc(x, y, z):
        return scene.to_local(x, y, z)
    lt = [loc(c[0], y1, c[1]) for c in cs]
    lb = [loc(c[0], y0, c[1]) for c in cs]
    # ensure CCW for top face from above (plane XZ: world +Y up; local axes X, -Z)
    e1 = (lt[1][0] - lt[0][0], lt[1][1] - lt[0][1], lt[1][2] - lt[0][2])
    e2 = (lt[3][0] - lt[0][0], lt[3][1] - lt[0][1], lt[3][2] - lt[0][2])
    # top normal in local = e1 x e2 ; local up is +Z
    if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
        lt = [lt[3], lt[2], lt[1], lt[0]]
        lb = [lb[3], lb[2], lb[1], lb[0]]
    du = length / scene.mesh.uv_meters * float(uv_scale)
    dv = width / scene.mesh.uv_meters * float(uv_scale)
    dh = (y1 - y0) / scene.mesh.uv_meters * float(uv_scale)
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in lt], mat,
                        uvs=[(0, 0), (du, 0), (du, dv), (0, dv)])
    for i in range(4):
        j = (i + 1) % 4
        a0, a1 = lt[i], lt[j]
        b0, b1 = lb[i], lb[j]
        # outward side quad; determine winding vs center
        mid_x = (cs[i][0] + cs[j][0]) * 0.5
        mid_z = (cs[i][1] + cs[j][1]) * 0.5
        onx = mid_x - cx
        onz = mid_z - cz
        lo = [loc(cs[i][0], y1, cs[i][1]), loc(cs[j][0], y1, cs[j][1]),
              loc(cs[j][0], y0, cs[j][1]), loc(cs[i][0], y0, cs[i][1])]
        e1 = (lo[1][0] - lo[0][0], lo[1][1] - lo[0][1], lo[1][2] - lo[0][2])
        e2 = (lo[3][0] - lo[0][0], lo[3][1] - lo[0][1], lo[3][2] - lo[0][2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fny = e1[2] * e2[0] - e1[0] * e2[2]
        if fnx * onx + fny * (-onz) < 0.0:
            lo = [lo[1], lo[0], lo[3], lo[2]]
        wlen = math.hypot(cs[j][0] - cs[i][0], cs[j][1] - cs[i][1]) / scene.mesh.uv_meters * float(uv_scale)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in lo], mat,
                            uvs=[(0, 0), (wlen, 0), (wlen, dh), (0, dh)])


def quadw(scene, pts, mat, uv=None):
    """World-space quad with guaranteed upward/outward winding via optional reference."""
    lp = [scene.to_local(*p) for p in pts]
    idxs = [scene.mesh.add_vert(*p) for p in lp]
    scene.mesh.add_face(idxs, mat, uvs=uv)


def emit_window(scene, fr, uc, wy0, ww, wh, frame_mat, uv_rect=None):
    """Lightweight proud-framed window: 6 quads = 12 tris (glass, 4 frame strips, mullion, sill)."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def q(u_a, u_b, y_a, y_b, d, mat, uv=None):
        if uv is None:
            uv = [(0, 0), (abs(u_b - u_a) / 2.0, 0), (abs(u_b - u_a) / 2.0, abs(y_b - y_a) / 2.0), (0, abs(y_b - y_a) / 2.0)]
        la = scene.to_local(*pt(u_a, y_a, d))
        lb = scene.to_local(*pt(u_b, y_a, d))
        lc = scene.to_local(*pt(u_b, y_b, d))
        ld = scene.to_local(*pt(u_a, y_b, d))
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        if cnx * nx + cny * (-nz) >= 0.0:
            pts = (la, lb, lc, ld)
            uvs = uv
        else:
            pts = (lb, la, ld, lc)
            uvs = [uv[1], uv[0], uv[3], uv[2]]
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        scene.mesh.add_face(idxs, mat, uvs=uvs)

    dg, df, ds = 0.03, 0.075, 0.14
    fw = 0.085
    if uv_rect is None:
        uv_rect = [(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)]
    q(u0, u1, y0, y1, dg, "THA7WindowAtlasDE", uv=uv_rect)
    q(u0, u0 + fw, y0, y1, df, frame_mat)
    q(u1 - fw, u1, y0, y1, df, frame_mat)
    q(u0 + fw, u1 - fw, y1 - fw, y1, df, frame_mat)
    q(u0 + fw, u1 - fw, y0, y0 + fw, df, frame_mat)
    q(uc - 0.035, uc + 0.035, y0 + fw, y1 - fw, 0.06, frame_mat)
    q(u0 - 0.07, u1 + 0.07, y0 - 0.10, y0 - 0.055, ds, frame_mat)


def emit_panel(scene, fr, u0, u1, y0, y1, d, mat, uv_rect=None):
    """Single outward-facing quad on a facade frame."""
    def pt(u, y):
        return (fr["p0"][0] + fr["ux"] * u + fr["nx"] * d, y, fr["p0"][1] + fr["uz"] * u + fr["nz"] * d)
    la = scene.to_local(*pt(u0, y0))
    lb = scene.to_local(*pt(u1, y0))
    lc = scene.to_local(*pt(u1, y1))
    ld = scene.to_local(*pt(u0, y1))
    nx, nz = fr["nx"], fr["nz"]
    e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
    e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    if uv_rect is None:
        uv_m = float(scene.mesh.uv_meters)
        uv_rect = [(0, 0), ((u1 - u0) / uv_m, 0), ((u1 - u0) / uv_m, (y1 - y0) / uv_m), (0, (y1 - y0) / uv_m)]
    if cnx * nx + cny * (-nz) >= 0.0:
        pts = (la, lb, lc, ld)
        uvs = uv_rect
    else:
        pts = (lb, la, ld, lc)
        uvs = [uv_rect[1], uv_rect[0], uv_rect[3], uv_rect[2]]
    idxs = [scene.mesh.add_vert(*p) for p in pts]
    scene.mesh.add_face(idxs, mat, uvs=uvs)


def emit_face_box(scene, fr, u0, u1, y0, y1, d0, d1, mat):
    """Proud box attached to facade frame (4 outer quads; skips hidden back face)."""
    def pt(u, y, d):
        return (fr["p0"][0] + fr["ux"] * u + fr["nx"] * d, y, fr["p0"][1] + fr["uz"] * u + fr["nz"] * d)
    # outer face at d1
    emit_panel(scene, fr, u0, u1, y0, y1, d1, mat)
    ox, oz = fr["nx"], fr["nz"]
    # top face (normal up)
    a = scene.to_local(*pt(u0, y1, d0)); b = scene.to_local(*pt(u1, y1, d0))
    c = scene.to_local(*pt(u1, y1, d1)); d = scene.to_local(*pt(u0, y1, d1))
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2]); e2 = (d[0] - a[0], d[1] - a[1], d[2] - a[2])
    if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
        a, b, c, d = d, c, b, a
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (a, b, c, d)], mat)
    # bottom face (normal down)
    a = scene.to_local(*pt(u0, y0, d0)); b = scene.to_local(*pt(u1, y0, d0))
    c = scene.to_local(*pt(u1, y0, d1)); d = scene.to_local(*pt(u0, y0, d1))
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2]); e2 = (d[0] - a[0], d[1] - a[1], d[2] - a[2])
    if e1[0] * e2[1] - e1[1] * e2[0] > 0.0:
        a, b, c, d = d, c, b, a
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (a, b, c, d)], mat)
    # left/right end faces
    ux, uz = fr["ux"], fr["uz"]
    for uu, sgn in ((u0, -1.0), (u1, 1.0)):
        a = scene.to_local(*pt(uu, y0, d0)); b = scene.to_local(*pt(uu, y0, d1))
        c = scene.to_local(*pt(uu, y1, d1)); d = scene.to_local(*pt(uu, y1, d0))
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2]); e2 = (d[0] - a[0], d[1] - a[1], d[2] - a[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]; fnz = e1[0] * e2[1] - e1[1] * e2[0]
        if fnx * (ux * sgn) + fnz * (-(uz * sgn)) < 0.0:
            a, b, c, d = b, a, d, c
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (a, b, c, d)], mat)


def add_tri_wall(scene, p0, p1, apex, mat):
    """Triangle (wall gable / spire face) with outward winding auto-checked against box center."""
    l0 = scene.to_local(*p0)
    l1 = scene.to_local(*p1)
    la = scene.to_local(*apex)
    e1 = (l1[0] - l0[0], l1[1] - l0[1], l1[2] - l0[2])
    e2 = (la[0] - l0[0], la[1] - l0[1], la[2] - l0[2])
    # no ref: caller passes p0->p1 in CCW order seen from outside (top view)
    idxs = [scene.mesh.add_vert(*p) for p in (l0, l1, la)]
    scene.mesh.add_face(idxs, mat, uvs=[(0, 0), (0.8, 0), (0.4, 0.8)])


def emit_window_compact(scene, fr, uc, wy0, ww, wh, frame_mat="WhiteFrameDE", uv_rect=None, mullion=False, with_sill=False, shutters_mat=None, flowerbox=False):
    """Compact crisp German window: backing frame + THA7 glass pane + projecting sill lip (3 quads = 6 tris).
    Optional mullion adds 2 tris; with_sill adds a top sill quad (2 tris); shutters/flowerbox add village detail."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    if uv_rect is None:
        uv_rect = [(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)]
    fw = 0.075
    emit_panel(scene, fr, u0 - fw, u1 + fw, y0 - 0.055, y1 + 0.055, 0.030, frame_mat)
    emit_panel(scene, fr, u0, u1, y0, y1, 0.046, "THA7WindowAtlasDE", uv_rect=uv_rect)
    if mullion:
        emit_panel(scene, fr, uc - 0.028, uc + 0.028, y0 + 0.02, y1 - 0.02, 0.056, frame_mat)
    emit_panel(scene, fr, u0 - 0.09, u1 + 0.09, y0 - 0.105, y0 - 0.055, 0.125, frame_mat)
    if with_sill:
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        p0x, p0z = fr["p0"]

        def wpt(u, y, d):
            return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)
        sa = scene.to_local(*wpt(u0 - 0.09, y0 - 0.055, 0.03))
        sb = scene.to_local(*wpt(u1 + 0.09, y0 - 0.055, 0.03))
        sc_ = scene.to_local(*wpt(u1 + 0.09, y0 - 0.055, 0.125))
        sd = scene.to_local(*wpt(u0 - 0.09, y0 - 0.055, 0.125))
        e1 = (sb[0] - sa[0], sb[1] - sa[1], sb[2] - sa[2])
        e2 = (sd[0] - sa[0], sd[1] - sa[1], sd[2] - sa[2])
        if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
            idxs = [scene.mesh.add_vert(*p) for p in (sa, sb, sc_, sd)]
        else:
            idxs = [scene.mesh.add_vert(*p) for p in (sd, sc_, sb, sa)]
        scene.mesh.add_face(idxs, frame_mat, uvs=[(0, 0), (0.8, 0), (0.85, 0.08), (0.05, 0.08)])
    if shutters_mat:
        sw_ = 0.235
        emit_panel(scene, fr, u0 - fw - sw_ - 0.025, u0 - fw - 0.025, y0 - 0.02, y1 + 0.02, 0.044, shutters_mat)
        emit_panel(scene, fr, u1 + fw + 0.025, u1 + fw + sw_ + 0.025, y0 - 0.02, y1 + 0.02, 0.044, shutters_mat)
    if flowerbox:
        emit_panel(scene, fr, u0 - 0.04, u1 + 0.04, y0 - 0.32, y0 - 0.06, 0.255, "TimberDarkDE")
        emit_panel(scene, fr, u0 - 0.02, u1 + 0.02, y0 - 0.06, y0 + 0.09, 0.265, "RedSteelDE")
        emit_panel(scene, fr, u0 - 0.04, u1 + 0.04, y0 - 0.36, y0 - 0.32, 0.16, "TimberDarkDE")


def emit_door(scene, fr, uc, y_floor, w=1.02, h=2.10, door_mat="TimberDarkDE", frame_mat="WhiteFrameDE", step_out=0.42):
    """Recessed-look entry door with surround frame, timber leaf, vision slit, handle and stone stoop."""
    u0, u1 = uc - w * 0.5, uc + w * 0.5
    emit_panel(scene, fr, u0 - 0.09, u1 + 0.09, y_floor + 0.06, y_floor + h + 0.08, 0.052, frame_mat)
    emit_panel(scene, fr, u0, u1, y_floor + 0.05, y_floor + h, 0.066, door_mat)
    emit_panel(scene, fr, uc - 0.14, uc + 0.14, y_floor + 1.36, y_floor + 1.90, 0.074, "THA7WindowAtlasDE",
               uv_rect=[(0.05, 0.05), (0.25, 0.05), (0.25, 0.55), (0.05, 0.55)])
    emit_panel(scene, fr, uc + 0.24, uc + 0.30, y_floor + 0.92, y_floor + 1.12, 0.085, "GalvSteelDE")
    ya = y_floor + 0.01
    yb = y_floor - 0.14
    emit_panel(scene, fr, u0 - 0.20, u1 + 0.20, yb, ya, step_out, "granite_de")


def register_extra_mats(scene):
    mb = scene.mat_bank
    mb.register_solid_mat("PlasterSageDE", (0.66, 0.70, 0.63), 0.82, 0.0, 0.22)
    mb.register_solid_mat("PlasterRoseDE", (0.76, 0.63, 0.58), 0.82, 0.0, 0.22)
    mb.register_solid_mat("PlasterOchreDE", (0.80, 0.67, 0.42), 0.82, 0.0, 0.22)
    mb.register_solid_mat("PlasterWhiteDE", (0.86, 0.85, 0.82), 0.82, 0.0, 0.22)
    mb.register_solid_mat("ConcreteLightDE", (0.68, 0.68, 0.66), 0.86, 0.0, 0.22)
    mb.register_solid_mat("GoldCrossDE", (0.86, 0.68, 0.22), 0.32, 0.88, 0.5)
    mb.register_solid_mat("CopperGreenDE", (0.30, 0.52, 0.44), 0.58, 0.35, 0.45)
    mb.register_solid_mat("CopperPatinaLightDE", (0.47, 0.67, 0.58), 0.52, 0.32, 0.45)
    mb.register_solid_mat("CopperRoofDE", (0.36, 0.57, 0.49), 0.56, 0.32, 0.45)
    mb.register_solid_mat("StainedGlassBlueDE", (0.16, 0.34, 0.58), 0.24, 0.12, 0.46)
    mb.register_solid_mat("StainedGlassGoldDE", (0.66, 0.47, 0.16), 0.26, 0.14, 0.44)
    mb.register_solid_mat("TimberDarkDE", (0.28, 0.19, 0.12), 0.78, 0.0, 0.3)
    mb.register_solid_mat("SlateDarkDE", (0.17, 0.19, 0.22), 0.65, 0.1, 0.35)
    mb.register_solid_mat("RM_zebra_stripe", (0.88, 0.88, 0.86), 0.72, 0.0, 0.20)
    # Cycle 2 parked car materials (compact reusable palette)
    mb.register_solid_mat("CarSilverLiteDE", (0.58, 0.60, 0.63), 0.28, 0.42, 0.42)
    mb.register_solid_mat("CarWhiteLiteDE", (0.78, 0.78, 0.75), 0.30, 0.28, 0.40)
    mb.register_solid_mat("CarRedLiteDE", (0.42, 0.045, 0.055), 0.28, 0.36, 0.42)
    mb.register_solid_mat("CarBlueLiteDE", (0.055, 0.14, 0.32), 0.28, 0.38, 0.42)
    mb.register_solid_mat("CarGraphiteLiteDE", (0.09, 0.10, 0.12), 0.30, 0.40, 0.40)
    mb.register_solid_mat("CarRoofLiteDE", (0.36, 0.38, 0.41), 0.34, 0.34, 0.38)
    mb.register_solid_mat("CarTireDE", (0.045, 0.046, 0.050), 0.84, 0.0, 0.12)
    mb.register_solid_mat("CarRimDE", (0.56, 0.58, 0.60), 0.36, 0.68, 0.42)
    # Cycle 5: Bismarckturm bronze brazier, hotel terrace wood, NVV blue shelter band
    mb.register_solid_mat("BronzeFireBowlDE", (0.22, 0.155, 0.095), 0.54, 0.55, 0.42)
    mb.register_solid_mat("TerraceWoodDE", (0.42, 0.28, 0.16), 0.78, 0.0, 0.25)
    mb.register_solid_mat("NVVBlueDE", (0.05, 0.20, 0.52), 0.42, 0.05, 0.34)
    # Lazy PBR variants (only exported by blocks that actually use them)
    if hasattr(mb, "_tex_specs"):
        if "roof_clay_de" in mb._tex_specs:
            # Cycle 6: mute the vivid orange clay roof sector-wide toward weathered brick-red
            mb._tex_specs["roof_clay_de"] = dict(mb._tex_specs["roof_clay_de"], tint=(0.72, 0.64, 0.60), roughness=0.82)
            mb._tex_specs["roof_clay_weathered_de"] = dict(mb._tex_specs["roof_clay_de"], tint=(0.64, 0.58, 0.56), roughness=0.86)
        if "stone_wall_de" in mb._tex_specs:
            mb._tex_specs["sandstone_light_de"] = dict(mb._tex_specs["stone_wall_de"], tint=(1.12, 1.06, 0.94), roughness=0.86)


def rect_local(cx, cz, yaw_deg, length, width):
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)
    hx, hz = length * 0.5, width * 0.5
    return [(cx + lx * ca - lz * sa, cz + lx * sa + lz * ca)
            for lx, lz in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz))]


def gnd(scene, x, z):
    return scene.ground_y(x, z)


def tree_ok(scene, x, z, domain, occupied, margin=2.5):
    x0, x1, z0, z1 = domain
    if not (x0 + margin <= x <= x1 - margin and z0 + margin <= z <= z1 - margin):
        return False
    for (ex_, ez_, er_) in TREE_EXCLUDES:
        if math.hypot(x - ex_, z - ez_) < er_:
            return False
    if _covers_asphalt(scene, x, z, pad=1.6):
        return False
    for bx0, bx1, bz0, bz1 in occupied:
        if bx0 - 1.8 <= x <= bx1 + 1.8 and bz0 - 1.8 <= z <= bz1 + 1.8:
            return False
    return True


def prop_ok(scene, x, z, domain, margin=2.2, pad=1.2):
    x0, x1, z0, z1 = domain
    if not (x0 + margin <= x <= x1 - margin and z0 + margin <= z <= z1 - margin):
        return False
    return not _covers_asphalt(scene, x, z, pad=pad)


# ---------------------------------------------------------------------------
# Generic building builder
# ---------------------------------------------------------------------------

def choose_wall(idx, bld):
    if bld.get("id", "").startswith("Building_"):
        if idx % 9 == 0:
            return "plaster_warm_de"
        if idx % 13 == 0:
            return "plaster_cream_de"
    bc = str(bld.get("building_colour") or "").lower()
    if "white" in bc or "weiss" in bc:
        return "PlasterWhiteDE"
    if "yellow" in bc or "gelb" in bc:
        return "PlasterOchreDE"
    if "red" in bc or "rot" in bc or "brown" in bc or "braun" in bc:
        return "PlasterRoseDE"
    if "green" in bc or "gruen" in bc:
        return "PlasterSageDE"
    if "grey" in bc or "gray" in bc or "grau" in bc:
        return "plaster_grey_de"
    return WALL_MATS[idx % len(WALL_MATS)]


def roof_material(idx, bld, is_flat):
    rc = str(bld.get("roof_colour") or "").lower()
    if is_flat:
        return ROOF_FLAT[idx % len(ROOF_FLAT)]
    if "red" in rc or "orange" in rc or "rot" in rc:
        return "roof_clay_de"
    if "grey" in rc or "gray" in rc or "black" in rc or "schwarz" in rc or "gray" in rc:
        return "roof_slate_de"
    return ROOF_PITCHED[idx % len(ROOF_PITCHED)]


_ROAD_SAMPLES = None


def _near_road(cx, cz, radius=10.5):
    """Cached proximity test to village street polylines (for main-row shopfront selection)."""
    global _ROAD_SAMPLES
    if _ROAD_SAMPLES is None:
        pts = []
        try:
            fd = json.load(open(os.path.join(BUILD_DIR, "fsb_sector.json"), "r", encoding="utf-8"))
            for r in fd.get("roads", []):
                if int(r.get("cls", 99)) > 13 or float(r.get("width_m") or 0.0) < 4.5:
                    continue
                rp = r.get("pts", [])
                for i in range(len(rp) - 1):
                    a, b = rp[i], rp[i + 1]
                    seg = math.hypot(b[0] - a[0], b[2] - a[2])
                    n = max(1, int(seg / 4.0))
                    for k in range(n + 1):
                        t = k / float(n)
                        pts.append((a[0] + (b[0] - a[0]) * t, a[2] + (b[2] - a[2]) * t))
        except Exception:
            pass
        _ROAD_SAMPLES = pts
    r2 = radius * radius
    for (px, pz) in _ROAD_SAMPLES:
        if abs(px - cx) <= radius and abs(pz - cz) <= radius and (px - cx) ** 2 + (pz - cz) ** 2 <= r2:
            return True
    return False


def build_generic_building(scene, bld, idx, key, domain, stats, occupied):
    """Place one LoD2/OSM building with realistic height, roof, palette and windows."""
    raw = bld.get("polygon_world") or bld.get("hull_world") or []
    if len(raw) < 3:
        return None
    poly = clean_poly(raw)
    if len(poly) < 3:
        return None
    cx, cz = poly_centroid(poly)
    x0, x1, z0, z1 = domain
    if not (x0 <= cx <= x1 and z0 <= cz <= z1):
        return None
    btype = str(bld.get("building_type") or "house").lower()
    area = float(bld.get("area_m2") or 0.0)
    is_lod2 = str(bld.get("id", "")).startswith("Building_")
    rng = random.Random(1000 + idx * 37 + (hash(key) & 0xFF))

    # Footprint: keep quads; reduce complex polygons to min-area OBB
    if len(poly) > 4:
        obb_c, oa, _ang = min_area_obb(poly)
        fp0 = obb_c if obb_c and len(obb_c) == 4 else poly
    else:
        fp0 = poly
    fp = safe_footprint(scene, fp0, min_area=20.0, pad=0.85)
    if fp is None:
        stats["skipped"] += 1
        return None
    # Final footprint must be a quad (for gable/hip); fall back to OBB corners if a cleaned vertex dropped
    if len(fp) > 4:
        obb_c, oa, _ang = min_area_obb(fp)
        if obb_c and len(obb_c) == 4 and abs(poly_signed_area(obb_c)) >= 20.0:
            obb_c = ensure_ccw(obb_c)
            fp = obb_c
        else:
            stats["skipped"] += 1
            return None

    # Type / height logic
    roof_shape = str(bld.get("roof_shape") or "").lower()
    levels = bld.get("levels")
    wall_mat = choose_wall(idx, bld)
    is_garage = btype in ("garage", "garages") or (is_lod2 and float(bld["height_m"]) < 4.3 and area < 70.0)

    if is_garage:
        floors, floor_h, roof = 1, 2.65, "flat"
        wall_mat = "plaster_grey_de" if idx % 3 else "concrete_conc"
    # ── Cycle 2: keep flat-roof share low on small houses (only true LoD2 flat roofs or large apts) ──
    elif is_lod2:
        h_tot = float(bld["height_m"])
        if roof_shape == "flat":
            roof = "flat"
        elif roof_shape == "gabled":
            roof = "gable"
        elif roof_shape == "hipped":
            roof = "hip"
        else:
            if h_tot < 4.6 or (area > 260.0 and h_tot < 6.0):
                roof = "flat"
            elif btype == "apartments" and idx % 3 == 0:
                roof = "flat"
            elif idx % 9 == 0:
                roof = "hip"
            else:
                roof = "gable"
        if roof == "flat":
            floor_h = 2.95
            nfl = max(1, int((h_tot - 0.9) / floor_h + 0.35))
            floors = max(1, min(5, nfl))
        else:
            # gable / hip: roof_h from footprint short span
            edges = [math.hypot(fp[(i + 1) % 4][0] - fp[i][0], fp[(i + 1) % 4][1] - fp[i][1]) for i in range(4)]
            short_span = min(edges[0], edges[1])
            rh_est = min(3.6, max(1.6, short_span * (0.30 if roof == "gable" else 0.28))) if roof == "gable" else min(3.4, max(1.5, short_span * 0.28))
            body_h = max(2.6, h_tot - rh_est + 0.6 - 0.65)
            floor_h = 2.9 if body_h < 6.5 else 3.0
            floors = max(1, min(4, int(round(body_h / floor_h))))
    elif btype in ("apartments", "residential"):
        if roof_shape == "flat" or idx % 3 == 0:
            roof, floors, floor_h = "flat", 3 + (1 if idx % 4 == 0 else 0), 2.95
        else:
            roof, floors, floor_h = ("hip" if idx % 5 == 0 else "gable"), 3, 2.95
    elif btype in ("retail", "commercial"):
        roof, floors, floor_h = "flat", 2, 3.2
    else:
        # Cycle 2: reduce flat roof fallback on small houses
        if roof_shape == "flat":
            roof = "flat"
        elif roof_shape == "hipped":
            roof = "hip"
        elif roof_shape == "gabled":
            roof = "gable"
        else:
            r = rng.random()
            roof = "gable" if r < 0.84 else ("hip" if r < 0.96 else "flat")
        if area < 70.0 or (area < 96.0 and idx % 3 == 0):
            floors, floor_h = 1, 2.9
        else:
            floors, floor_h = 2, 3.0
        if levels:
            try:
                lv = int(float(levels))
                floors = max(1, min(3, lv))
            except Exception:
                pass
    roof_mat = roof_material(idx, bld, roof == "flat")
    if is_lod2 and bld.get("roof_colour"):
        roof_mat = roof_material(idx, bld, roof == "flat")

    try:
        b = scene.add_building(
            fp, floors=floors, floor_h=floor_h, roof=roof, roof_mat=roof_mat,
            wall_mat=wall_mat, plinth_h=0.65, mask=False, collider=True,
            name=f"{key}_{idx:03d}",
        )
        b.flush_faces()
    except Exception as e:
        stats["errors"].append(f"b{idx}:{e}")
        return None

    # Collision / occupancy bbox
    xs = [p[0] for p in fp]
    zs = [p[1] for p in fp]
    occupied.append((min(xs), max(xs), min(zs), max(zs)))

    # Windows: rich village facade windows on ALL faces (Cycle 5: 3D trim, farmhouse shutters, flowerboxes)
    fmat = "WhiteFrameDE" if (idx % 5 in (0, 1, 2)) else "DarkMetalFrameDE"
    is_apt = btype in ("apartments", "residential") or area > 260.0 and floors >= 3
    # Cycle 5: allotment-heavy Dönche Nord block keeps the lean C4 facade budget so curbs stay under the
    # decimation threshold (zero curb_wavy regressions); all village-core blocks get the full upgrades.
    lean_dno = (key == "ks069_doenche_nord")
    is_shop = (not is_apt and not is_garage and area >= 82.0 and (idx % 2 == 0)
               and key in ("ks069_dorf_nord", "ks069_emmaus_kirche_sued", "ks069_osthang_sued", "ks069_schule_west", "ks069_hotel_nordwest")
               and (btype in ("house", "yes", "commercial", "retail", "detached") or is_lod2)
               and _near_road(cx, cz, 10.5))
    # Per-house architectural signature: shutters + flowerboxes + plinth band
    trim_blk = (key in EXTRA_DETAIL_REDUCE)
    has_shutters = (not is_apt and not is_garage and not is_shop and not trim_blk and ((idx % 4 == 1) if not lean_dno else (idx % 5 == 1)))
    shutter_mat = ["CopperGreenDE", "PlasterSageDE", "TimberDarkDE", "SlateDarkDE"][idx % 4]
    has_flowerbox = (not is_apt and not is_garage and not lean_dno and not trim_blk and (idx % 3 == 0))
    wcount = 0
    ne = len(fp)
    if is_garage:
        max_w = 2
    elif is_shop:
        max_w = 8
    elif is_apt:
        max_w = 10 if area > 280 else (8 if area > 220 else 6)
    elif lean_dno:
        max_w = 4 if floors <= 1 else 6
    elif trim_blk:
        max_w = 4 if floors <= 1 else 6
    else:
        # Cycle 8: large multi-storey houses need enough window budget to reach their short
        # gable/side faces too (close-range facade QA caught blank 16-20 m end walls at max_w=7)
        if floors <= 1:
            max_w = 5
        elif area >= 240.0:
            max_w = 10
        elif area >= 140.0:
            max_w = 8
        else:
            max_w = 7
    lens = [math.hypot(fp[(i + 1) % ne][0] - fp[i][0], fp[(i + 1) % ne][1] - fp[i][1]) for i in range(ne)]
    main_ei = max(range(ne), key=lambda i: lens[i])
    # Cycle 5: stone/concrete plinth belt + eaves shadow band on every generic house
    for ei_pl in range(ne):
        if lean_dno or trim_blk:
            break
        fr_pl = b.faces[str(ei_pl)]
        if fr_pl["L"] >= 3.0:
            emit_panel(scene, fr_pl, 0.0, fr_pl["L"], b.plinth_top_y - 0.16, b.plinth_top_y - 0.02, 0.045, "ConcreteLightDE")
    # Cycle 8: populate the LONGEST (main/street) facade FIRST, then remaining faces by descending length.
    # Polygon-ordered iteration exhausted max_w on short rear faces of 5+-sided footprints and left
    # the main street facade blank (caught by close-range facade QA on way/237128265 & way/302940501).
    face_order = [main_ei] + sorted((i for i in range(ne) if i != main_ei), key=lambda i: -lens[i])
    face_win = {i: 0 for i in range(ne)}
    for ei in face_order:
        if wcount >= max_w:
            break
        if lens[ei] < 3.0:
            continue
        fr = b.faces[str(ei)]
        L = fr["L"]
        u_off = min(1.05, L * 0.12) if L >= 4.5 else 0.35
        usable = max(0.8, L - 2.0 * u_off)
        if is_garage:
            nb = 1 if usable > 1.8 else 0
        elif ei == main_ei:
            nb = 2 if usable < 7.8 else 3
        elif is_apt or L >= 7.5:
            if (lean_dno or trim_blk) and not (L >= 8.6 and floors >= 2 and idx % 4 == 0):
                nb = 1
            else:
                nb = 2
        else:
            nb = 1
        ww = min(1.42 if not is_apt else 1.55, (usable / max(1, nb)) * 0.56)
        wh = min(1.52, floor_h - 1.05)
        if ww < 0.65 or wh < 0.8:
            continue
        # floors to render on this face (Cycle 5: full upper floors on side faces too)
        if is_garage:
            fl_list = range(0, 1)
        elif ei == main_ei:
            fl_list = range(0, floors)
        elif lean_dno or trim_blk:
            fl_list = range(0, floors) if (is_apt or floors <= 1 or wcount + nb <= max_w - 2) else range(0, 1)
        else:
            fl_list = range(0, floors) if (is_apt or floors <= 1 or wcount + nb <= max_w - 1) else range(0, 1)
        # Side / rear face detail: cantilever upper-floor balcony on wide village houses
        if (not is_apt and not is_shop and not is_garage and not lean_dno and not trim_blk and ei != main_ei and L >= 6.4 and floors >= 2 and idx % 3 == 0):
            emit_balcony_lite(scene, fr, L * 0.52, b.plinth_top_y + floor_h, bw=min(2.2, L * 0.36), depth=0.86)
        for fl in fl_list:
            if wcount >= max_w:
                break
            y_floor = b.plinth_top_y + fl * floor_h
            wy0 = y_floor + 0.86
            if wy0 + wh > b.eave_y - 0.22:
                wy0 = max(y_floor + 0.35, b.eave_y - 0.22 - wh)
            if wy0 < b.plinth_top_y + 0.25:
                continue
            for k in range(nb):
                if wcount >= max_w:
                    break
                if fl == 0 and ei == main_ei and k == 1 and not is_garage and L >= 4.2 and idx % 4 != 0:
                    # Reserve central main-facade bay on ground floor for entry door
                    continue
                uc = u_off + usable * (k + 0.5) / nb
                if fl == 0 and is_shop and ei == main_ei:
                    # Cycle 5: main street shopfront with glazed display + sign band
                    emit_panel(scene, fr, uc - ww * 0.63, uc + ww * 0.63, b.plinth_top_y + 0.30, b.plinth_top_y + 2.38, 0.075, "THA7WindowAtlasDE",
                               uv_rect=[(0.55, 0.05), (0.95, 0.05), (0.95, 0.95), (0.55, 0.95)])
                    emit_panel(scene, fr, uc - 0.035, uc + 0.035, b.plinth_top_y + 0.30, b.plinth_top_y + 2.38, 0.095, "DarkMetalFrameDE")
                    emit_panel(scene, fr, uc - ww * 0.68, uc + ww * 0.68, b.plinth_top_y + 2.46, b.plinth_top_y + 2.92, 0.11,
                               "RedSteelDE" if idx % 4 == 0 else "SlateDarkDE")
                    wcount += 1
                    face_win[ei] = face_win.get(ei, 0) + 1
                    continue
                emit_window_compact(scene, fr, uc, wy0, ww, wh, fmat,
                                    mullion=(ei == main_ei and idx % 6 == 0),
                                    shutters_mat=(shutter_mat if (has_shutters and not is_apt and (ei == main_ei or (L >= 6.2 and not lean_dno))) else None),
                                    flowerbox=(has_flowerbox and fl >= 1 and ei == main_ei and k == 0))
                wcount += 1
                face_win[ei] = face_win.get(ei, 0) + 1

    # ── Cycle 9: blank-face guarantee (caught by close-range facade QA on way/237128265) ──
    # On large multi-storey houses the main window budget can be exhausted on the two long faces,
    # leaving a 15-20 m gable/side wall completely bare. Any face >= 4.8 m that ended up with zero
    # windows gets a compact 1-2 bay window rhythm on its visible floors (entry bay respected).
    if not is_garage and not lean_dno and not trim_blk and floors >= 1:
        for ei in face_order:
            fr = b.faces[str(ei)]
            L = fr["L"]
            if L < 4.8 or face_win.get(ei, 0) > 0:
                continue
            u_off_g = min(1.05, L * 0.12)
            usable_g = max(0.8, L - 2.0 * u_off_g)
            nb_g = 2 if (L >= 9.0 or is_apt) else 1
            ww_g = min(1.42 if not is_apt else 1.55, (usable_g / max(1, nb_g)) * 0.56)
            wh_g = min(1.52, floor_h - 1.05)
            if ww_g < 0.65 or wh_g < 0.8:
                continue
            fl_g = range(0, floors) if (is_apt or floors <= 2) else range(0, 2)
            for fl in fl_g:
                y_floor = b.plinth_top_y + fl * floor_h
                wy0 = y_floor + 0.86
                if wy0 + wh_g > b.eave_y - 0.22:
                    wy0 = max(y_floor + 0.35, b.eave_y - 0.22 - wh_g)
                if wy0 < b.plinth_top_y + 0.25:
                    continue
                for k in range(nb_g):
                    if fl == 0 and ei == main_ei and k == 1 and L >= 4.2 and idx % 4 != 0:
                        continue
                    uc_g = u_off_g + usable_g * (k + 0.5) / nb_g
                    emit_window_compact(scene, fr, uc_g, wy0, ww_g, wh_g, fmat,
                                        mullion=(idx % 6 == 0),
                                        shutters_mat=(shutter_mat if (has_shutters and not is_apt and L >= 9.0) else None))
                    wcount += 1
                    face_win[ei] = face_win.get(ei, 0) + 1

    # ── Cycle 4: balconies on 3+ storey apartment blocks (compact slab + glass infill) ──
    if is_apt and floors >= 3:
        fr_m = b.faces[str(main_ei)]
        Lm = fr_m["L"]
        if Lm >= 7.0:
            nb_b = 2 if Lm >= 10.5 else 1
            for k_b in range(nb_b):
                uc_b = Lm * (0.30 if nb_b == 1 else (0.28 + 0.44 * k_b))
                for fl_b in (1, 2):
                    if fl_b >= floors:
                        continue
                    emit_balcony_lite(scene, fr_m, uc_b, b.plinth_top_y + fl_b * floor_h, bw=min(2.45, Lm * 0.24), depth=0.95)
        # simple apartment entry door + stoop on main facade
        Lm = fr_m["L"]
        if Lm >= 4.6 and idx % 2 == 0:
            d_uc = max(1.15, min(Lm - 1.15, Lm * 0.5))
            emit_door(scene, fr_m, d_uc, b.plinth_top_y, w=1.05, h=2.12, door_mat="TimberDarkDE", frame_mat=fmat)

    # ── Cycle 2: recessed-look entry door on the street-facing main facade ──
    if not is_garage and not is_apt and floors >= 1:
        fr_m = b.faces[str(main_ei)]
        Lm = fr_m["L"]
        if Lm >= 4.6:
            rng_d = (idx * 17 + int(b.ground_y_min * 3)) % 5
            d_uc = Lm * (0.50 if idx % 3 != 0 else (0.28 if idx % 2 == 0 else 0.72))
            d_uc = max(1.05, min(Lm - 1.05, d_uc))
            leaf_mat = ["TimberDarkDE", "TimberDarkDE", "SlateDarkDE", "CopperGreenDE", "TimberDarkDE"][rng_d]
            emit_door(scene, fr_m, d_uc, b.plinth_top_y, w=0.98, h=2.08, door_mat=leaf_mat, frame_mat=fmat)
    # Cycle 5: side/rear service door (cellar/terrace) on wide side faces of village houses
    if not is_garage and not is_apt and not is_shop and not lean_dno and not trim_blk:
        for ei_sd in range(ne):
            if ei_sd in (main_ei, (main_ei + 2) % ne):
                continue
            fr_sd = b.faces[str(ei_sd)]
            if fr_sd["L"] >= 5.2 and idx % 3 == 0:
                emit_door(scene, fr_sd, fr_sd["L"] * 0.72, b.plinth_top_y, w=0.88, h=1.96,
                          door_mat="TimberDarkDE", frame_mat=fmat, step_out=0.30)

    # ── Cycle 2: gable-end attic windows on pitched roofs ──
    # Cycle 9: always dress the gable triangle (removed idx%6==5 / idx%3==2 skips that left huge blank
    # gable ends on way/237128265 & others); wide gables also get a small centered loft louver above.
    if roof in ("gable", "hip") and b.roof_h >= 1.65 and floors >= 1:
        if lens[0] >= lens[1]:
            gable_eis = (1, 3)
        else:
            gable_eis = (0, 2)
        for ei in gable_eis:
            fr = b.faces[str(ei)]
            Lg = fr["L"]
            if Lg < 4.6:
                continue
            y_g0 = b.eave_y + 0.48
            wh_g = min(1.05, max(0.65, b.roof_h * 0.34))
            ww_g = min(0.82, Lg * 0.16)
            if b.roof_h >= 2.0 and Lg >= 6.2:
                # pair of gable windows kept well inside the triangle (0.30 * Lg stays under 0.7*roof_h)
                off_g = min(0.24 * Lg, max(1.35, 0.30 * Lg))
                for off_ in (-off_g, off_g):
                    emit_window_compact(scene, fr, Lg * 0.5 + off_, y_g0, min(0.74, ww_g * 1.08), min(1.0, wh_g), fmat,
                                        mullion=(idx % 6 == 0))
                    wcount += 1
                    face_win[ei] = face_win.get(ei, 0) + 1
                if b.roof_h >= 2.9 and Lg >= 11.0:
                    # small loft louver window near the apex
                    y_lv = b.eave_y + 0.56 * b.roof_h
                    emit_panel(scene, fr, Lg * 0.5 - 0.32, Lg * 0.5 + 0.32, y_lv, y_lv + 0.52, 0.032, "WhiteFrameDE")
                    emit_panel(scene, fr, Lg * 0.5 - 0.24, Lg * 0.5 + 0.24, y_lv + 0.08, y_lv + 0.44, 0.046, "TimberDarkDE")
            else:
                emit_window_compact(scene, fr, Lg * 0.5, y_g0, ww_g, min(0.95, wh_g), fmat)
                wcount += 1
                face_win[ei] = face_win.get(ei, 0) + 1

    # ── Cycle 2: roof dormers on larger pitched houses (budget-aware) ──
    if roof in ("gable", "hip") and area >= 80.0 and idx % 3 == 0 and not is_garage:
        long_eis = (0, 2) if lens[0] >= lens[1] else (1, 3)
        short_half = 0.5 * min(lens[0], lens[1])
        slope = b.roof_h / max(1.0, short_half + 0.32)
        if short_half >= 4.0 and b.roof_h >= 1.75:
            ei_d = long_eis[0] if idx % 4 in (0, 1) else long_eis[1]
            fr_d = b.faces[str(ei_d)]
            Ld = fr_d["L"]
            if Ld >= 7.0:
                d_proj = 0.86
                y_roof_proj = b.eave_y - 0.08 + (0.32 + d_proj) * slope
                base_y_d = b.eave_y + 0.30
                dh_d = max(1.05, min(1.62, y_roof_proj + 0.42 - base_y_d))
                dw = 1.52
                ucs = [Ld * 0.5]
                for uc_d in ucs:
                    if uc_d - dw * 0.5 < 1.0 or uc_d + dw * 0.5 > Ld - 1.0:
                        continue
                    # front face at d_proj
                    emit_panel(scene, fr_d, uc_d - dw * 0.5, uc_d + dw * 0.5, base_y_d, base_y_d + dh_d, d_proj, wall_mat)
                    # window on dormer front
                    fr_df = dict(fr_d)
                    fr_df["p0"] = (fr_d["p0"][0] + fr_d["nx"] * d_proj, fr_d["p0"][1] + fr_d["nz"] * d_proj)
                    emit_window_compact(scene, fr_df, uc_d, base_y_d + 0.18, 0.78, dh_d - 0.40, fmat)
                    # side cheeks from front corners back to wall plane (buried into roof)
                    for sgn_u, u_cc in ((-1.0, uc_d - dw * 0.5), (1.0, uc_d + dw * 0.5)):
                        p_f_b = (fr_d["p0"][0] + fr_d["ux"] * u_cc + fr_d["nx"] * d_proj,
                                 base_y_d - 0.35,
                                 fr_d["p0"][1] + fr_d["uz"] * u_cc + fr_d["nz"] * d_proj)
                        p_f_t = (p_f_b[0], base_y_d + dh_d, p_f_b[2])
                        p_w_b = (fr_d["p0"][0] + fr_d["ux"] * u_cc, base_y_d - 0.35,
                                 fr_d["p0"][1] + fr_d["uz"] * u_cc)
                        p_w_t = (p_w_b[0], base_y_d + dh_d, p_w_b[2])
                        la = scene.to_local(*p_f_b); lb = scene.to_local(*p_w_b)
                        lc = scene.to_local(*p_w_t); ld = scene.to_local(*p_f_t)
                        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
                        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
                        fnx = e1[1] * e2[2] - e1[2] * e2[1]
                        fnz = e1[0] * e2[1] - e1[1] * e2[0]
                        want_x, want_z = fr_d["ux"] * sgn_u, fr_d["uz"] * sgn_u
                        if fnx * want_x + fnz * (-want_z) >= 0.0:
                            idxs = [scene.mesh.add_vert(*p) for p in (la, lb, lc, ld)]
                        else:
                            idxs = [scene.mesh.add_vert(*p) for p in (lb, la, ld, lc)]
                        scene.mesh.add_face(idxs, wall_mat, uvs=[(0, 0), (0.6, 0), (0.6, 1.2), (0, 1.2)])
                    # dormer mini gable roof (2 slopes) + front gable triangle
                    r_y = base_y_d + dh_d + 0.34
                    e_y = base_y_d + dh_d - 0.04
                    x_l, z_l = (fr_d["p0"][0] + fr_d["ux"] * (uc_d - dw * 0.5 - 0.08), fr_d["p0"][1] + fr_d["uz"] * (uc_d - dw * 0.5 - 0.08))
                    x_r, z_r = (fr_d["p0"][0] + fr_d["ux"] * (uc_d + dw * 0.5 + 0.08), fr_d["p0"][1] + fr_d["uz"] * (uc_d + dw * 0.5 + 0.08))
                    nxd, nzd = fr_d["nx"], fr_d["nz"]
                    # front eave points (projected out d_proj+0.14) and back points at wall
                    l_f = (x_l + nxd * (d_proj + 0.14), z_l + nzd * (d_proj + 0.14))
                    r_f = (x_r + nxd * (d_proj + 0.14), z_r + nzd * (d_proj + 0.14))
                    l_b = (x_l, z_l); r_b = (x_r, z_r)
                    fc = (fr_d["p0"][0] + fr_d["ux"] * uc_d + nxd * (d_proj + 0.14), fr_d["p0"][1] + fr_d["uz"] * uc_d + nzd * (d_proj + 0.14))
                    bc = (fr_d["p0"][0] + fr_d["ux"] * uc_d, fr_d["p0"][1] + fr_d["uz"] * uc_d)
                    for sl_pts in (
                        [(l_f[0], e_y, l_f[1]), (fc[0], r_y, fc[1]), (bc[0], r_y, bc[1]), (l_b[0], e_y, l_b[1])],
                        [(r_f[0], e_y, r_f[1]), (r_b[0], e_y, r_b[1]), (bc[0], r_y, bc[1]), (fc[0], r_y, fc[1])],
                    ):
                        locs = [scene.to_local(*pp) for pp in sl_pts]
                        e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
                        e2 = (locs[3][0] - locs[0][0], locs[3][1] - locs[0][1], locs[3][2] - locs[0][2])
                        loc_max_y = max(pp[1] for pp in locs)
                        # ridge points (second/third) must be higher than eave points
                        if (locs[1][1] < locs[0][1] - 1e-3) or (locs[2][1] < locs[3][1] - 1e-3):
                            locs = [locs[1], locs[0], locs[3], locs[2]]
                        # ensure upward normal (local +Z)
                        ee1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1])
                        ee2 = (locs[3][0] - locs[0][0], locs[3][1] - locs[0][1])
                        if ee1[0] * ee2[1] - ee1[1] * ee2[0] < 0.0:
                            locs = [locs[3], locs[2], locs[1], locs[0]]
                        scene.mesh.add_face([scene.mesh.add_vert(*pp) for pp in locs], roof_mat,
                                            uvs=[(0, 0), (0.8, 0), (0.8, 0.6), (0, 0.6)])

    # ── Cycle 2: ridge / roof chimneys (denser, with cap slab) ──
    # Cycle 9: seat chimneys ON the ridge line (footprint centroid ± along main ridge direction).
    # Previously they sat on the eave edge at y_ridge-1.05, so on 3.6 m roofs they floated ~2.5 m
    # above the roof plane (caught by close-range facade QA on way/302940501).
    if roof in ("gable", "hip") and area >= 65.0 and floors >= 1:
        y_ridge = b.eave_y + b.roof_h
        ch_h = 1.55 if roof == "gable" else 1.20
        e_i = main_ei
        ccx = 0.25 * sum(p[0] for p in fp[:4])
        ccz = 0.25 * sum(p[1] for p in fp[:4])
        Lmain = max(1e-3, b.faces[str(e_i)]["L"])
        u_dir_x = (fp[(e_i + 1) % 4][0] - fp[e_i][0]) / Lmain
        u_dir_z = (fp[(e_i + 1) % 4][1] - fp[e_i][1]) / Lmain
        offs = [(0.18 if idx % 2 else -0.18) * Lmain]
        if area >= 200.0 and idx % 3 == 0:
            offs = [-0.24 * Lmain, 0.24 * Lmain]
        if roof == "hip":
            # hip ridge is shorter than the eave: clamp chimney offsets onto the flat ridge span
            ridge_half = max(0.0, 0.5 * (max(lens[0], lens[1]) - min(lens[0], lens[1])) + 0.4)
            lim = max(0.25, 0.55 * ridge_half)
            offs = [max(-lim, min(lim, o)) for o in offs]
        for oi, off in enumerate(offs):
            tx = ccx + u_dir_x * off
            tz = ccz + u_dir_z * off
            y_ch0 = y_ridge - (1.05 if roof == "gable" else 0.80)
            ch_mat = "plaster_grey_de" if (idx + oi) % 2 == 0 else ("ConcreteLightDE" if idx % 3 else "plaster_warm_de")
            add_world_box(scene, tx - 0.27, y_ch0, tz - 0.27, tx + 0.27, y_ridge + ch_h * 0.55, tz + 0.27, ch_mat, skip_bottom=False)
            # chimney cap slab
            add_world_box(scene, tx - 0.34, y_ridge + ch_h * 0.55, tz - 0.34,
                          tx + 0.34, y_ridge + ch_h * 0.55 + 0.12, tz + 0.34, "SlateDarkDE", skip_bottom=False)
    if roof == "flat" and area >= 170.0:
        y_deck = b.eave_y + 0.10
        hx = 0.20 * (max(p[0] for p in fp) - min(p[0] for p in fp)) or 1.0
        hz = 0.20 * (max(p[1] for p in fp) - min(p[1] for p in fp)) or 1.0
        ccx, ccz = poly_centroid(fp)
        bw = min(1.3, max(0.6, hx * 0.4))
        bd = min(1.0, max(0.5, hz * 0.4))
        add_world_box(scene, ccx - bw, y_deck - 0.05, ccz - bd, ccx + bw, y_deck + 0.85, ccz + bd, "ConcreteLightDE")

    stats["built"] += 1
    stats["windows"] += wcount
    return b


# ---------------------------------------------------------------------------
# Cycle 2 bespoke detail helpers (paving, props, compact car, StVO sign)
# ---------------------------------------------------------------------------

def _pt_in_poly(x, z, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        x1, z1 = poly[i]; x2, z2 = poly[(i + 1) % n]
        if ((z1 > z) != (z2 > z)) and (x < (x2 - x1) * (z - z1) / (z2 - z1 + 1e-12) + x1):
            inside = not inside
    return inside


def _pt_poly_dist(x, z, poly):
    if _pt_in_poly(x, z, poly):
        return 0.0
    best = 1e9
    n = len(poly)
    for i in range(n):
        ax, az = poly[i]; bx, bz = poly[(i + 1) % n]
        dx, dz = bx - ax, bz - az
        den = dx * dx + dz * dz
        if den < 1e-9:
            d = math.hypot(x - ax, z - az)
        else:
            t = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / den))
            d = math.hypot(x - (ax + t * dx), z - (az + t * dz))
        if d < best:
            best = d
    return best



def emit_paved_strip(scene, pts_xz, width=1.9, mat="cobble_cool_de", border_mat="granite_de", lift=0.075,
                     pad_asp=0.18, domain=None, side_dir=None):
    """Terrain-conforming welded straight paver strip (2 m stations) between two points, buried side skirts,
    strictly off asphalt. Returns True if emitted."""
    x0, z0 = pts_xz[0]
    x1, z1 = pts_xz[1]
    x0 = float(x0); z0 = float(z0); x1 = float(x1); z1 = float(z1)
    L = math.hypot(x1 - x0, z1 - z0)
    if L < 1.0:
        return False
    ux, uz = (x1 - x0) / L, (z1 - z0) / L
    nx, nz = (-uz, ux) if side_dir is None else (side_dir[0], side_dir[1])
    if domain is not None:
        dx0, dx1, dz0, dz1 = domain
    n = max(1, int(round(L / 2.0)))
    rows = []
    for i in range(n + 1):
        t = i / n
        cx, cz = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
        for sgn in (-1.0, -0.5, 0.0, 0.5, 1.0):
            px = cx + nx * (width * 0.5 * sgn); pz = cz + nz * (width * 0.5 * sgn)
            if _covers_asphalt(scene, px, pz, pad=pad_asp):
                return False
            if domain is not None and not (dx0 + 1.0 <= px <= dx1 - 1.0 and dz0 + 1.0 <= pz <= dz1 - 1.0):
                return False
        la = (cx - nx * width * 0.5, cz - nz * width * 0.5)
        ra = (cx + nx * width * 0.5, cz + nz * width * 0.5)
        gy = max(gnd(scene, *la), gnd(scene, *ra), gnd(scene, cx, cz)) + lift
        rows.append((la, ra, gy))
    for i in range(n):
        (l0, r0, y0), (l1, r1, y1) = rows[i], rows[i + 1]
        add_quad_ref(scene, [(l0[0], y0, l0[1]), (l1[0], y1, l1[1]), (r1[0], y1, r1[1]), (r0[0], y0, r0[1])],
                     mat, 0.0, 1.0, 0.0, uv=[(0, 0), (0.9, 0), (0.9, 0.95), (0, 0.95)])
        # side skirts
        add_quad_ref(scene, [(l0[0], y0 - 0.55, l0[1]), (l1[0], y1 - 0.55, l1[1]), (l1[0], y1, l1[1]), (l0[0], y0, l0[1])],
                     border_mat, -nx, 0.0, -nz)
        add_quad_ref(scene, [(r0[0], y0 - 0.55, r0[1]), (r1[0], y1 - 0.55, r1[1]), (r1[0], y1, r1[1]), (r0[0], y0, r0[1])],
                     border_mat, nx, 0.0, nz)
    # end caps
    (l0, r0, y0) = rows[0]
    add_quad_ref(scene, [(l0[0], y0 - 0.55, l0[1]), (r0[0], y0 - 0.55, r0[1]), (r0[0], y0, r0[1]), (l0[0], y0, l0[1])],
                 border_mat, -ux, 0.0, -uz)
    (l1, r1, y1) = rows[-1]
    add_quad_ref(scene, [(l1[0], y1 - 0.55, l1[1]), (r1[0], y1 - 0.55, r1[1]), (r1[0], y1, r1[1]), (l1[0], y1, l1[1])],
                 border_mat, ux, 0.0, uz)
    return True


def _fp_gmin(scene, fp):
    """Replicate mapkit BuildingHandle ground-min sampling over a footprint polygon."""
    cx = sum(p[0] for p in fp) / len(fp)
    cz = sum(p[1] for p in fp) / len(fp)
    gmin = float(footprint_min_ground_y(scene.fsb, cx, cz, footprint_r=1.0))
    pts = list(fp) + [(cx, cz)]
    for i in range(len(fp)):
        a, b = fp[i], fp[(i + 1) % len(fp)]
        pts.append((0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])))
    for px, pz in pts:
        g = float(footprint_min_ground_y(scene.fsb, px, pz, footprint_r=0.8))
        if g < gmin:
            gmin = g
    return gmin


def ensure_emmaus_atlas(scene):
    """Shared PIL 256x256 hero atlas (quartiles: blue leaded glass, amber leaded glass,
    verdigris copper standing-seam, warm sandstone ashlar). Returns ShopSign_ material key."""
    key = "ShopSign_EmmausHeroAtlasDE"
    if getattr(scene, "emmaus_atlas_key", None):
        return scene.emmaus_atlas_key
    try:
        from PIL import Image, ImageDraw
        cache_dir = getattr(scene.mat_bank, "cache_dir", "/tmp")
        os.makedirs(cache_dir, exist_ok=True)
        path = os.path.join(cache_dir, "mk_emmaus_hero_atlas_de.jpg")
        if not os.path.exists(path):
            W = 256
            im = Image.new("RGB", (W, W), (40, 60, 80))
            dr = ImageDraw.Draw(im)
            rng = random.Random(6904)
            # TL: deep blue stained glass with leaded diamond lattice
            for y in range(0, 128):
                for x in range(0, 128, 1):
                    pass
            import numpy as _np
            arr = _np.zeros((W, W, 3), dtype=_np.float32)
            yy, xx = _np.mgrid[0:W, 0:W]
            # blue pane gradient
            g = (yy / 128.0).clip(0, 1)
            arr[0:128, 0:128, 0] = 26 + 18 * (1 - g[0:128, 0:128]) + 6 * _np.sin(xx[0:128, 0:128] * 0.12)
            arr[0:128, 0:128, 1] = 64 + 34 * (1 - g[0:128, 0:128])
            arr[0:128, 0:128, 2] = 116 + 44 * (1 - g[0:128, 0:128])
            # amber pane
            arr[0:128, 128:256, 0] = 150 + 54 * (1 - g[0:128, 0:128])
            arr[0:128, 128:256, 1] = 92 + 58 * (1 - g[0:128, 0:128])
            arr[0:128, 128:256, 2] = 26 + 22 * (1 - g[0:128, 0:128])
            # copper verdigris panel (bottom-left)
            vg = ((yy[128:256, 0:128] - 128) / 128.0).clip(0, 1)
            arr[128:256, 0:128, 0] = 66 + 16 * _np.sin(xx[128:256, 0:128] * 0.08) + 10 * vg
            arr[128:256, 0:128, 1] = 116 + 26 * (1 - 0.3 * vg) + 9 * _np.cos(yy[128:256, 0:128] * 0.09)
            arr[128:256, 0:128, 2] = 98 + 20 * (1 - 0.2 * vg)
            # warm sandstone ashlar (bottom-right)
            arr[128:256, 128:256, 0] = 168 + 12 * _np.sin(xx[128:256, 128:256] * 0.4)
            arr[128:256, 128:256, 1] = 152 + 10 * _np.sin(xx[128:256, 128:256] * 0.33)
            arr[128:256, 128:256, 2] = 126 + 8 * _np.sin(yy[128:256, 128:256] * 0.35)
            arr += _np.array(_np.random.default_rng(6904).normal(0, 5.0, arr.shape), dtype=_np.float32)
            im = Image.fromarray(_np.clip(arr, 0, 255).astype(_np.uint8), "RGB")
            dr = ImageDraw.Draw(im)
            # leaded diamond lattice in TL and TR
            for qx in (0, 128):
                for k in range(-128, 260, 26):
                    dr.line([(qx + k, 0), (qx + k + 128, 128)], fill=(10, 12, 18), width=3)
                    dr.line([(qx + k, 0), (qx + k - 128, 128)], fill=(10, 12, 18), width=3)
                # coloured small accent panes
                for _ in range(20):
                    px = qx + rng.randint(8, 112); py = rng.randint(8, 112)
                    col = rng.choice([(196, 62, 40), (228, 196, 96), (236, 232, 214), (48, 122, 188), (116, 170, 88)])
                    dr.polygon([(px, py - 10), (px + 10, py), (px, py + 10), (px - 10, py)], fill=col, outline=(10, 12, 18))
            # copper standing seams + patina streaks in BL
            for sx in range(0, 129, 32):
                dr.line([(sx, 128), (sx, 256)], fill=(30, 60, 54), width=3)
                dr.line([(sx + 3, 128), (sx + 3, 256)], fill=(138, 184, 164), width=1)
            for _ in range(18):
                px = rng.randint(4, 122); py0 = rng.randint(130, 240); ln = rng.randint(10, 34)
                dr.line([(px, py0), (px, min(254, py0 + ln))], fill=(150, 196, 178), width=1)
            # sandstone ashlar joints in BR
            for ry in range(128, 257, 28):
                dr.line([(128, ry), (256, ry)], fill=(112, 98, 78), width=2)
                dr.line([(128, ry + 2), (256, ry + 2)], fill=(202, 188, 158), width=1)
            for row_i, ry in enumerate(range(128, 256, 28)):
                off = 0 if row_i % 2 == 0 else 28
                for sx in range(128 + off, 257, 56):
                    dr.line([(sx, ry), (sx, min(256, ry + 28))], fill=(112, 98, 78), width=2)
            im.save(path, format="JPEG", quality=88, optimize=True, progressive=False)
        scene.mat_bank._proc_files[key] = path
        scene.emmaus_atlas_key = key
    except Exception as e:
        print("  [atlas err]", e, flush=True)
        scene.emmaus_atlas_key = None
    return scene.emmaus_atlas_key


def ensure_bismarck_plaque(scene):
    """Crisp baseline-JPEG bronze dedication plaque texture for the Bismarckturm."""
    key = "ShopSign_BismarckPlaqueDE"
    if getattr(scene, "bismarck_plaque_key", None):
        return scene.bismarck_plaque_key
    try:
        from PIL import Image, ImageDraw, ImageFont
        cache_dir = getattr(scene.mat_bank, "cache_dir", "/tmp")
        os.makedirs(cache_dir, exist_ok=True)
        path = os.path.join(cache_dir, "mk_ks069_bismarck_plaque.jpg")
        if not os.path.exists(path):
            # Cycle 5: brighter readable bronze-gold dedication plaque texture
            # (high-contrast raised gold lettering on dark bronze-brass plate)
            W, H = 384, 272
            im = Image.new("RGB", (W, H), (132, 104, 50))
            dr = ImageDraw.Draw(im)
            rng = random.Random(6907)
            for _ in range(160):
                px = rng.randint(4, W - 5); py = rng.randint(4, H - 5)
                rr = rng.randint(1, 4)
                c = rng.choice([(150, 120, 60), (112, 86, 38), (144, 126, 80)])
                dr.ellipse([px - rr, py - rr, px + rr, py + rr], fill=c)
            dr.rectangle([7, 7, W - 8, H - 8], outline=(236, 202, 112), width=6)
            dr.rectangle([16, 16, W - 17, H - 17], outline=(182, 148, 72), width=2)
            def font(sz):
                for fp_ in ("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
                            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
                    if os.path.exists(fp_):
                        return ImageFont.truetype(fp_, sz)
                return ImageFont.load_default()
            def center(txt, y, sz, col=(252, 232, 160)):
                f = font(sz)
                bb = dr.textbbox((0, 0), txt, font=f)
                dr.text(((W - (bb[2] - bb[0])) // 2, y - bb[1]), txt, font=f, fill=col)
            center("BISMARCKTURM", 34, 42, (255, 238, 168))
            center("BRASSELSBERG  -  434 m", 100, 25, (246, 222, 142))
            dr.line([(48, 142), (W - 48, 142)], fill=(226, 192, 104), width=3)
            center("ERBAUT 1903", 156, 30, (252, 230, 152))
            center("DEN OPFERN DER NATION", 208, 20, (234, 208, 130))
            im.save(path, format="JPEG", quality=90, optimize=True, progressive=False)
        scene.mat_bank._proc_files[key] = path
        scene.bismarck_plaque_key = key
    except Exception as e:
        print("  [plaque err]", e, flush=True)
        scene.bismarck_plaque_key = None
    return scene.bismarck_plaque_key


def add_quad_ref(scene, pts, mat, rx, ry, rz, uv=None):
    """World-space quad with guaranteed normal aligned to reference vector (rx,ry,rz)."""
    lp = [scene.to_local(*p) for p in pts]
    if scene is None:
        return
    if len(lp) != 4:
        return
    e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
    e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1], lp[3][2] - lp[0][2])
    fnx = e1[1] * e2[2] - e1[2] * e2[1]
    fny = e1[2] * e2[0] - e1[0] * e2[2]
    fnz = e1[0] * e2[1] - e1[1] * e2[0]
    # local normal maps back to world as (nx, ny, -nz)
    if fnx * rx + fny * ry + fnz * (-rz) < 0.0:
        lp = [lp[1], lp[0], lp[3], lp[2]]
        if uv:
            uv = [uv[1], uv[0], uv[3], uv[2]]
    idxs = [scene.mesh.add_vert(*p) for p in lp]
    scene.mesh.add_face(idxs, mat, uvs=uv)


def add_tri_ref(scene, pts, mat, rx, ry, rz, uv=None):
    """World-space triangle with guaranteed normal aligned to reference vector (rx,ry,rz)."""
    lp = [scene.to_local(*p) for p in pts]
    e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
    e2 = (lp[2][0] - lp[0][0], lp[2][1] - lp[0][1], lp[2][2] - lp[0][2])
    fnx = e1[1] * e2[2] - e1[2] * e2[1]
    fny = e1[2] * e2[0] - e1[0] * e2[2]
    fnz = e1[0] * e2[1] - e1[1] * e2[0]
    if fnx * rx + fny * ry + fnz * (-rz) < 0.0:
        lp = [lp[1], lp[0], lp[2]]
        if uv:
            uv = [uv[1], uv[0], uv[2]]
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in lp], mat, uvs=uv)


def paved_local_grid(scene, C0, U, V, u0, u1, d0, d1, inside_fn, step=1.5,
                     mat="cobble_cool_de", border_mat="granite_de", lift=0.075,
                     pad_asp=0.20, min_asphalt_pad=False):
    """Welded local-frame terrain-conforming paver grid (shared nodes -> zero gaps/stripes).
    Returns number of cells emitted."""
    nu = int(round((u1 - u0) / step))
    nd = int(round((d1 - d0) / step))
    if nu <= 0 or nd <= 0:
        return 0
    ax, az = C0
    inv_uv = 1.0 / scene.mesh.uv_meters

    def w(u, d):
        return (ax + U[0] * u + V[0] * d, az + U[1] * u + V[1] * d)

    # decide cells and node heights (welded)
    cells = set()
    for iu in range(nu):
        for id_ in range(nd):
            uc = u0 + (iu + 0.5) * step
            dc = d0 + (id_ + 0.5) * step
            if not inside_fn(uc, dc):
                continue
            ok = True
            for du, dd in ((0, 0), (0.42 * step, 0), (-0.42 * step, 0), (0, 0.42 * step), (0, -0.42 * step)):
                px, pz = w(uc + du, dc + dd)
                if _covers_asphalt(scene, px, pz, pad=pad_asp):
                    ok = False
                    break
            if ok:
                cells.add((iu, id_))
    if not cells:
        return 0
    # nodes needed = corners of active cells
    node_y = {}
    for (iu, id_) in cells:
        for du, dd in ((0, 0), (1, 0), (1, 1), (0, 1)):
            key = (iu + du, id_ + dd)
            if key not in node_y:
                uu = u0 + (iu + du) * step
                dd_ = d0 + (id_ + dd) * step
                px, pz = w(uu, dd_)
                node_y[key] = max(gnd(scene, px, pz), gnd(scene, w(uu + 0.22, dd_)[0], w(uu + 0.22, dd_)[1]),
                                  gnd(scene, w(uu - 0.22, dd_)[0], w(uu - 0.22, dd_)[1]),
                                  gnd(scene, w(uu, dd_ + 0.22)[0], w(uu, dd_ + 0.22)[1]),
                                  gnd(scene, w(uu, dd_ - 0.22)[0], w(uu, dd_ - 0.22)[1])) + lift
    node_vid = {}
    for key, y in node_y.items():
        iu, id_ = key
        uu = u0 + iu * step
        dd_ = d0 + id_ * step
        px, pz = w(uu, dd_)
        lx, ly, lz = scene.to_local(px, y, pz)
        node_vid[key] = scene.mesh.add_vert(lx, ly, lz)

    for (iu, id_) in sorted(cells):
        is_border = any((iu + a, id_ + b) not in cells for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        m = border_mat if is_border else mat
        k00 = (iu, id_); k10 = (iu + 1, id_); k11 = (iu + 1, id_ + 1); k01 = (iu, id_ + 1)
        # world winding for up normal: check orientation of U,V in world XZ; ensure CCW upward
        pts_w = []
        for kk in (k00, k10, k11, k01):
            pts_w.append((u0 + kk[0] * step, d0 + kk[1] * step))
        # local frame normal check: U,V orientation may vary; build and flip if needed
        v_ids = [node_vid[k00], node_vid[k10], node_vid[k11], node_vid[k01]]
        # test upward normal in local
        p0 = scene.mesh.verts[v_ids[0]]; p1 = scene.mesh.verts[v_ids[1]]; p2 = scene.mesh.verts[v_ids[2]]; p3 = scene.mesh.verts[v_ids[3]]
        e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
        e2 = (p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2])
        # local +Z up: normal z component = e1x*e2y - e1y*e2x
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            v_ids = [v_ids[0], v_ids[3], v_ids[2], v_ids[1]]
        du = (k10[0] - k00[0]) * step * inv_uv
        dd = (k01[1] - k00[1]) * step * inv_uv
        uvs = [(0, 0), (du, 0), (du, dd), (0, dd)]
        if v_ids[0] != node_vid[k00]:
            uvs = [(0, 0), (0, dd), (du, dd), (du, 0)]
        scene.mesh.add_face(v_ids, m, uvs=uvs)
        # outer skirts only at perimeter (seamless welded sides, buried 0.55 m)
        def skirt(k_a, k_b, out_u, out_d):
            ua = u0 + k_a[0] * step; da = d0 + k_a[1] * step
            ub = u0 + k_b[0] * step; db = d0 + k_b[1] * step
            pu_a = w(ua, da); pu_b = w(ub, db)
            nxw = U[0] * out_u + V[0] * out_d; nzw = U[1] * out_u + V[1] * out_d
            ya = node_y[k_a]; yb = node_y[k_b]
            yba = min(gnd(scene, pu_a[0], pu_a[1]), ya - lift) - 0.55
            ybb = min(gnd(scene, pu_b[0], pu_b[1]), yb - lift) - 0.55
            add_quad_ref(scene, [(pu_a[0], ya, pu_a[1]), (pu_b[0], yb, pu_b[1]),
                                 (pu_b[0], ybb, pu_b[1]), (pu_a[0], yba, pu_a[1])],
                         border_mat, nxw, 0.0, nzw, uv=[(0, 0), (1.0, 0), (1.0, 0.35), (0, 0.35)])
        if (iu + 1, id_) not in cells:
            skirt(k10, k11, 1.0, 0.0)
        if (iu - 1, id_) not in cells:
            skirt(k00, k01, -1.0, 0.0)
        if (iu, id_ + 1) not in cells:
            skirt(k11, k01, 0.0, 1.0)
        if (iu, id_ - 1) not in cells:
            skirt(k00, k10, 0.0, -1.0)
    return len(cells)


def emit_wall_runs_local(scene, C0, U, V, runs, height=0.66, thick=0.26,
                         panel_len=4.6, mat="stone_wall_de", cap_mat="ConcreteLightDE"):
    """Straight level-coped warm-sandstone perimeter wall panels in a local (u,d) frame.
    runs: list of (p0_uv, p1_uv, inward_u, inward_d). Top of every panel is perfectly level;
    panels are terminated by square stone piers so small height steps read cleanly, zero V-tears."""
    ax, az = C0

    def w(u, d):
        return (ax + U[0] * u + V[0] * d, az + U[1] * u + V[1] * d)

    def world_n(inu, ind):
        return (U[0] * inu + V[0] * ind, U[1] * inu + V[1] * ind)

    def add_pier(pu, pd, inu, ind, top_y):
        # 0.44 x 0.44 stone pier centered just outside boundary
        cx, cz = w(pu, pd)
        yb = top_y - height - 0.85
        obb_box(scene, cx, cz, -44.6, 0.46, 0.46, yb, top_y, mat, skip_bottom=False, uv_scale=0.7)
        obb_box(scene, cx, cz, -44.6, 0.56, 0.56, top_y, top_y + 0.10, cap_mat, skip_bottom=False)

    for (p0, p1, inu, ind) in runs:
        Lu = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        if Lu < 0.2:
            continue
        tu, td = (p1[0] - p0[0]) / Lu, (p1[1] - p0[1]) / Lu
        npan = max(1, int(math.ceil(Lu / panel_len)))
        plen = Lu / npan
        # outer face normal in world (opposite inward)
        nw_x, nw_z = world_n(-inu, -ind)
        iw_x, iw_z = world_n(inu, ind)
        prev_top = None
        for pi in range(npan):
            t0 = pi * plen; t1 = (pi + 1) * plen
            a = (p0[0] + tu * t0, p0[1] + td * t0)
            b = (p0[0] + tu * t1, p0[1] + td * t1)
            # ground sample along panel mid-face (outer & inner)
            gs = []
            for tt in (0.0, 0.25, 0.5, 0.75, 1.0):
                uu = a[0] + (b[0] - a[0]) * tt; dd = a[1] + (b[1] - a[1]) * tt
                g1 = w(uu - inu * thick * 0.5, dd - ind * thick * 0.5)
                g2 = w(uu + inu * 0.06, dd + ind * 0.06)
                gs.append(gnd(scene, g1[0], g1[1])); gs.append(gnd(scene, g2[0], g2[1]))
            top_y = max(gs) + height
            bot_y = min(gs) - 0.65
            # outer/inner footprint corners
            ao = w(a[0] - inu * thick, a[1] - ind * thick)
            bo = w(b[0] - inu * thick, b[1] - ind * thick)
            ai = w(a[0] + inu * 0.03, a[1] + ind * 0.03)
            bi = w(b[0] + inu * 0.03, b[1] + ind * 0.03)
            # outer face
            add_quad_ref(scene, [(ao[0], bot_y, ao[1]), (bo[0], bot_y, bo[1]), (bo[0], top_y, bo[1]), (ao[0], top_y, ao[1])],
                         mat, nw_x, 0.0, nw_z, uv=[(0, 0), (plen / 2.0, 0), (plen / 2.0, (top_y - bot_y) / 2.0), (0, (top_y - bot_y) / 2.0)])
            # inner face
            add_quad_ref(scene, [(ai[0], bot_y + 0.05, ai[1]), (bi[0], bot_y + 0.05, bi[1]), (bi[0], top_y - 0.02, bi[1]), (ai[0], top_y - 0.02, ai[1])],
                         mat, iw_x, 0.0, iw_z, uv=[(0, 0), (plen / 2.0, 0), (plen / 2.0, (top_y - bot_y) / 2.0), (0, (top_y - bot_y) / 2.0)])
            # two end returns (vertical thickness faces) at a and b
            for pe_w, pe_wo, nref in ((a, ao, (-tu, -td)), (b, bo, (tu, td))):
                pe_i = w(pe_w[0] + inu * 0.03, pe_w[1] + ind * 0.03)
                nx_e = U[0] * nref[0] + V[0] * nref[1]; nz_e = U[1] * nref[0] + V[1] * nref[1]
                add_quad_ref(scene, [(pe_wo[0], bot_y, pe_wo[1]), (pe_i[0], bot_y + 0.05, pe_i[1]),
                                     (pe_i[0], top_y - 0.02, pe_i[1]), (pe_wo[0], top_y, pe_wo[1])],
                             mat, nx_e, 0.0, nz_e)
            # coping slab overhang 0.055 each side, thickness 0.10
            ctop = top_y + 0.10
            o0 = w(a[0] - inu * (thick + 0.05), a[1] - ind * (thick + 0.05))
            o1 = w(b[0] - inu * (thick + 0.05), b[1] - ind * (thick + 0.05))
            i0 = w(a[0] + inu * 0.085, a[1] + ind * 0.085)
            i1 = w(b[0] + inu * 0.085, b[1] + ind * 0.085)
            # top
            add_quad_ref(scene, [(o0[0], ctop, o0[1]), (o1[0], ctop, o1[1]), (i1[0], ctop, i1[1]), (i0[0], ctop, i0[1])],
                         cap_mat, 0.0, 1.0, 0.0, uv=[(0, 0), (plen / 2.0, 0), (plen / 2.0, 0.34), (0, 0.34)])
            # cap outer face
            add_quad_ref(scene, [(o0[0], top_y - 0.01, o0[1]), (o1[0], top_y - 0.01, o1[1]), (o1[0], ctop, o1[1]), (o0[0], ctop, o0[1])],
                         cap_mat, nw_x, 0.0, nw_z, uv=[(0, 0), (plen / 2.0, 0), (plen / 2.0, 0.07), (0, 0.07)])
            # cap inner face
            add_quad_ref(scene, [(i0[0], top_y - 0.02, i0[1]), (i1[0], top_y - 0.02, i1[1]), (i1[0], ctop, i1[1]), (i0[0], ctop, i0[1])],
                         cap_mat, iw_x, 0.0, iw_z, uv=[(0, 0), (plen / 2.0, 0), (plen / 2.0, 0.07), (0, 0.07)])
            # cap end faces
            for pe_w, pe_wo, nref in ((a, o0, (-tu, -td)), (b, o1, (tu, td))):
                pe_i = w(pe_w[0] + inu * 0.085, pe_w[1] + ind * 0.085)
                nx_e = U[0] * nref[0] + V[0] * nref[1]; nz_e = U[1] * nref[0] + V[1] * nref[1]
                add_quad_ref(scene, [(pe_wo[0], top_y - 0.01, pe_wo[1]), (pe_i[0], top_y - 0.02, pe_i[1]),
                                     (pe_i[0], ctop, pe_i[1]), (pe_wo[0], ctop, pe_wo[1])],
                             cap_mat, nx_e, 0.0, nz_e)
            # pier at panel start (skip duplicate joint? place at every panel boundary incl. start)
            add_pier(a[0], a[1], inu, ind, max(gs) + height + 0.13)
        # end pier
        gs_end = []
        for tt in (0.8, 1.0):
            uu = p0[0] + tu * Lu; dd = p0[1] + td * Lu
            gx, gz = w(p1[0], p1[1])
            gs_end.append(gnd(scene, gx, gz))
        add_pier(p1[0], p1[1], inu, ind, max(gs_end) + height + 0.13)


def emit_local_threshold(scene, C0, U, V, u0, u1, d0, d1, ytop=None, mat="granite_de", skirt=0.55):
    """Welded horizontal stone threshold / ramp slab across a wall opening, buried skirt."""
    def w(u, d):
        return (C0[0] + U[0] * u + V[0] * d, C0[1] + U[1] * u + V[1] * d)

    cs = [w(u0, d0), w(u1, d0), w(u1, d1), w(u0, d1)]
    gs = [gnd(scene, p[0], p[1]) for p in cs] + [gnd(scene, *w((u0 + u1) * 0.5, (d0 + d1) * 0.5))]
    if ytop is None:
        ytop = max(gs) + 0.09
    yb = min(gs) - skirt
    # top (split into 4 nodes heights? keep horizontal/level slab)
    top = [(cs[0][0], ytop, cs[0][1]), (cs[1][0], ytop, cs[1][1]), (cs[2][0], ytop, cs[2][1]), (cs[3][0], ytop, cs[3][1])]
    add_quad_ref(scene, top, mat, 0.0, 1.0, 0.0, uv=[(0, 0), (u1 - u0, 0), (u1 - u0, d1 - d0), (0, d1 - d0)])
    # 4 sides
    def side(pa, pb, nu, nd):
        nxw = U[0] * nu + V[0] * nd; nzw = U[1] * nu + V[1] * nd
        add_quad_ref(scene, [(pa[0], yb, pa[1]), (pb[0], yb, pb[1]), (pb[0], ytop, pb[1]), (pa[0], ytop, pa[1])],
                     mat, nxw, 0.0, nzw)
    side(cs[0], cs[1], 0.0, -1.0)
    side(cs[1], cs[2], 1.0, 0.0)
    side(cs[2], cs[3], 0.0, 1.0)
    side(cs[3], cs[0], -1.0, 0.0)
    return True


def emit_balcony_lite(scene, fr, uc, y_floor, bw=2.35, depth=0.92, frame_mat="GalvSteelDE"):
    """Compact apartment balcony: concrete slab, glass infill, top rail (10 tris)."""
    u0, u1 = uc - bw * 0.5, uc + bw * 0.5
    p_a = (fr["p0"][0] + fr["ux"] * u0, fr["p0"][1] + fr["uz"] * u0)
    p_b = (fr["p0"][0] + fr["ux"] * u1, fr["p0"][1] + fr["uz"] * u1)
    ox, oz = fr["nx"] * depth, fr["nz"] * depth
    y0 = y_floor + 0.02; y1 = y_floor + 0.14
    # slab top & underside
    for yy, ref_y in ((y1, 1.0), (y0, -1.0)):
        add_quad_ref(scene, [(p_a[0], yy, p_a[1]), (p_b[0], yy, p_b[1]),
                             (p_b[0] + ox, yy, p_b[1] + oz), (p_a[0] + ox, yy, p_a[1] + oz)],
                     "ConcreteLightDE", 0.0, ref_y, 0.0)
    # front glass balustrade
    by0, by1 = y1, y1 + 0.98
    f0 = (p_a[0] + ox, p_a[1] + oz)
    f1 = (p_b[0] + ox, p_b[1] + oz)
    add_quad_ref(scene, [(f0[0], by0, f0[1]), (f1[0], by0, f1[1]), (f1[0], by1, f1[1]), (f0[0], by1, f0[1])],
                 "BusShelterGlassDE", fr["nx"], 0.0, fr["nz"])
    # top rail as slim quad
    add_quad_ref(scene, [(f0[0] - fr["ux"] * 0.0, by1, f0[1]), (f1[0], by1, f1[1]),
                         (f1[0] + fr["nx"] * 0.045, by1 + 0.055, f1[1] + fr["nz"] * 0.045),
                         (f0[0] + fr["nx"] * 0.045, by1 + 0.055, f0[1] + fr["nz"] * 0.045)],
                 frame_mat, fr["nx"], 0.5, fr["nz"])
    return True


def emit_paved_area(scene, x0, x1, z0, z1, step=2.0, mat="cobble_cool_de", border_mat="granite_de",
                    occupied=None, domain=None, pad_occ=0.45, pad_asp=0.30, lift=0.035,
                    avoid_polys=None, pad_poly=0.40, low_wall_sides=(), wall_h=0.62, wall_thick=0.26):
    """Terrain-conforming paved slab grid strictly off GM_ASPHALT, building footprints & exact hero polygons.
    Optional low sandstone perimeter wall (inset inside boundary) on selected sides (W/E/N/S).
    Returns number of cells emitted. Every cell has buried perimeter skirts (-0.55 m) -> 0 levitation."""
    occupied = occupied or []
    i0 = int(math.floor(x0 / step))
    i1 = int(math.ceil(x1 / step))
    j0 = int(math.floor(z0 / step))
    j1 = int(math.ceil(z1 / step))
    cells = {}
    for ix in range(i0, i1):
        for iz in range(j0, j1):
            cx0, cx1 = ix * step, (ix + 1) * step
            cz0, cz1 = iz * step, (iz + 1) * step
            if cx0 < x0 - 0.01 or cx1 > x1 + 0.01 or cz0 < z0 - 0.01 or cz1 > z1 + 0.01:
                continue
            if domain is not None:
                dx0, dx1, dz0, dz1 = domain
                if cx0 < dx0 + 1.2 or cx1 > dx1 - 1.2 or cz0 < dz0 + 1.2 or cz1 > dz1 - 1.2:
                    continue
            pts = [(cx0, cz0), (cx1, cz0), (cx1, cz1), (cx0, cz1), (0.5 * (cx0 + cx1), 0.5 * (cz0 + cz1))]
            ok = True
            for px, pz in pts:
                if _covers_asphalt(scene, px, pz, pad=pad_asp):
                    ok = False
                    break
                if avoid_polys:
                    for poly in avoid_polys:
                        if _pt_poly_dist(px, pz, poly) < pad_poly:
                            ok = False
                            break
                    if not ok:
                        break
                for bx0, bx1, bz0, bz1 in occupied:
                    if bx0 - pad_occ <= px <= bx1 + pad_occ and bz0 - pad_occ <= pz <= bz1 + pad_occ:
                        ok = False
                        break
                if not ok:
                    break
            if ok:
                cells[(ix, iz)] = (
                    max(gnd(scene, px, pz) for px, pz in pts[:4]) + lift,
                    min(gnd(scene, px, pz) for px, pz in pts[:4]) - 0.55,
                )
    if not cells:
        return 0
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    inv_uv = 1.0 / scene.mesh.uv_meters

    def add_up_quad(p0, p1, p2, p3, m):
        l0 = scene.to_local(*p0); l1 = scene.to_local(*p1)
        l2 = scene.to_local(*p2); l3 = scene.to_local(*p3)
        e1 = (l1[0] - l0[0], l1[1] - l0[1], l1[2] - l0[2])
        e2 = (l3[0] - l0[0], l3[1] - l0[1], l3[2] - l0[2])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            l1, l3 = l3, l1
        idxs = [scene.mesh.add_vert(*pp) for pp in (l0, l1, l2, l3)]
        scene.mesh.add_face(idxs, m, uvs=[(0, 0), (0.8, 0), (0.8, 0.8), (0, 0.8)])

    def add_side_quad(pa, pb, ya, yb, ybot_a, ybot_b, m, outx, outz):
        l0 = scene.to_local(pa[0], ybot_a, pa[1])
        l1 = scene.to_local(pb[0], ybot_b, pb[1])
        l2 = scene.to_local(pb[0], yb, pb[1])
        l3 = scene.to_local(pa[0], ya, pa[1])
        e1 = (l1[0] - l0[0], l1[1] - l0[1], l1[2] - l0[2])
        e2 = (l3[0] - l0[0], l3[1] - l0[1], l3[2] - l0[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fnz = e1[0] * e2[1] - e1[1] * e2[0]
        if fnx * outx + fnz * (-outz) >= 0.0:
            idxs = [scene.mesh.add_vert(*pp) for pp in (l0, l1, l2, l3)]
        else:
            idxs = [scene.mesh.add_vert(*pp) for pp in (l1, l0, l3, l2)]
        scene.mesh.add_face(idxs, m, uvs=[(0, 0), (0.8, 0), (0.8, 0.2), (0, 0.2)])

    for (ix, iz), (yt, yb) in cells.items():
        cx0, cx1 = ix * step, (ix + 1) * step
        cz0, cz1 = iz * step, (iz + 1) * step
        is_border = any((ix + dx, iz + dz) not in cells for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        mat_c = border_mat if is_border else mat
        add_up_quad((cx0, yt, cz0), (cx1, yt, cz0), (cx1, yt, cz1), (cx0, yt, cz1), mat_c)
        # only add skirts where adjacent cell missing (outer perimeter + holes)
        if (ix + 1, iz) not in cells:
            add_side_quad((cx1, cz0), (cx1, cz1), yt, yt, yb, yb, border_mat, 1.0, 0.0)
        if (ix - 1, iz) not in cells:
            add_side_quad((cx0, cz1), (cx0, cz0), yt, yt, yb, yb, border_mat, -1.0, 0.0)
        if (ix, iz + 1) not in cells:
            add_side_quad((cx1, cz1), (cx0, cz1), yt, yt, yb, yb, border_mat, 0.0, 1.0)
        if (ix, iz - 1) not in cells:
            add_side_quad((cx0, cz0), (cx1, cz0), yt, yt, yb, yb, border_mat, 0.0, -1.0)

    # ── Cycle 3: low sandstone perimeter wall segments inset along selected boundary sides ──
    if low_wall_sides and cells:
        wt = float(wall_thick)
        wh = float(wall_h)
        margins = 0.05

        def wall_strip(p0, p1, nx_in, nz_in):
            """Wall body along boundary edge p0->p1 with inward unit dir (nx_in,nz_in)."""
            # inner face / outer face / top / coping
            o0 = (p0[0] - nx_in * wt, p0[1] - nz_in * wt)
            o1 = (p1[0] - nx_in * wt, p1[1] - nz_in * wt)
            i0 = (p0[0] + nx_in * margins, p0[1] + nz_in * margins)
            i1 = (p1[0] + nx_in * margins, p1[1] + nz_in * margins)
            gy0 = gnd(scene, p0[0] + nx_in * wt * 0.5, p0[1] + nz_in * wt * 0.5)
            gy1 = gnd(scene, p1[0] + nx_in * wt * 0.5, p1[1] + nz_in * wt * 0.5)
            yt0, yt1 = gy0 + wh, gy1 + wh
            yb0, yb1 = gy0 - 0.45, gy1 - 0.45
            # outer vertical face (toward boundary/outside)
            add_side_quad(o0, o1, yb0, yb1, yt0, yt1, border_mat, -nx_in, -nz_in)
            # inner vertical face (toward plaza)
            add_side_quad(i0, i1, yb0, yb1, yt0 - 0.015, yt1 - 0.015, border_mat, nx_in, nz_in)
            # top coping slab (2 tris)
            q0 = scene.to_local(o0[0], yt0, o0[1])
            q1 = scene.to_local(o1[0], yt1, o1[1])
            q2 = scene.to_local(i1[0], yt1 + 0.01, i1[1])
            q3 = scene.to_local(i0[0], yt0 + 0.01, i0[1])
            e1 = (q1[0] - q0[0], q1[1] - q0[1], q1[2] - q0[2])
            e2 = (q3[0] - q0[0], q3[1] - q0[1], q3[2] - q0[2])
            if e1[0] * e2[1] - e1[1] * e2[0] < 0:
                q1, q3 = q3, q1
            scene.mesh.add_face([scene.mesh.add_vert(*pp) for pp in (q0, q1, q2, q3)], border_mat,
                                uvs=[(0, 0), (1.2, 0), (1.2, 0.34), (0, 0.34)])

        for (ix, iz), (yt, yb) in cells.items():
            cx0, cx1 = ix * step, (ix + 1) * step
            cz0, cz1 = iz * step, (iz + 1) * step
            # W edge: neighbor ix-1 missing -> boundary x=cx0, inside is +X
            if "W" in low_wall_sides and (ix - 1, iz) not in cells:
                wall_strip((cx0, cz0), (cx0, cz1), 1.0, 0.0)
            if "E" in low_wall_sides and (ix + 1, iz) not in cells:
                wall_strip((cx1, cz1), (cx1, cz0), -1.0, 0.0)
            if "N" in low_wall_sides and (ix, iz + 1) not in cells:
                wall_strip((cx1, cz1), (cx0, cz1), 0.0, -1.0)
            if "S" in low_wall_sides and (ix, iz - 1) not in cells:
                wall_strip((cx0, cz0), (cx1, cz0), 0.0, 1.0)
    return len(cells)


def add_parked_car_lite(scene, wx, wz, yaw_deg, style="sedan", color=(176, 180, 186), paint_mat="CarSilverLiteDE"):
    """Compact sculpted German passenger car (~260-320 tris) with flush 8-seg wheels.
    Bottom of all tires sits at y_ground = min local terrain + 0.004 -> 0 levitation, 0 wheel sink."""
    style = str(style).lower()
    if style == "van":
        L, W, H, r_w, w_w = 4.85, 1.90, 1.90, 0.34, 0.20
        belt = 0.96
        stations = [
            (-2.42, 0.76, 0.32, 0.78), (-2.18, 0.90, 0.24, 0.98),
            (-0.80, 0.95, 0.22, 1.06), (0.60, 0.95, 0.22, 1.06),
            (1.25, 0.93, 0.23, 1.02), (2.05, 0.88, 0.26, 0.88), (2.40, 0.78, 0.30, 0.74),
        ]
        roof_z = 1.88
        glass_x0, glass_x1 = -2.05, 1.18
        wheel_x = (-1.52, 1.52)
    elif style == "wagon":
        L, W, H, r_w, w_w = 4.65, 1.82, 1.50, 0.32, 0.19
        belt = 0.86
        stations = [
            (-2.32, 0.72, 0.30, 0.70), (-2.10, 0.86, 0.24, 0.86),
            (-0.70, 0.90, 0.22, 0.94), (0.55, 0.90, 0.22, 0.94),
            (1.32, 0.88, 0.24, 0.88), (2.02, 0.82, 0.26, 0.78), (2.30, 0.72, 0.30, 0.66),
        ]
        roof_z = 1.48
        glass_x0, glass_x1 = -1.95, 1.20
        wheel_x = (-1.42, 1.44)
    else:
        L, W, H, r_w, w_w = 4.45, 1.78, 1.44, 0.31, 0.19
        belt = 0.84
        stations = [
            (-2.20, 0.70, 0.30, 0.70), (-2.02, 0.84, 0.24, 0.84),
            (-0.95, 0.88, 0.22, 0.92), (0.45, 0.88, 0.22, 0.92),
            (1.15, 0.86, 0.24, 0.86), (1.82, 0.80, 0.26, 0.74), (2.18, 0.70, 0.30, 0.64),
        ]
        roof_z = 1.42
        glass_x0, glass_x1 = -1.45, 1.05
        wheel_x = (-1.35, 1.36)

    def min_ground():
        ys = [gnd(scene, wx, wz)]
        a = math.radians(yaw_deg)
        ca, sa = math.cos(a), math.sin(a)
        for lx in (-1.8, 0.0, 1.8):
            for lz in (-0.85, 0.85):
                ys.append(gnd(scene, wx + lx * ca - lz * sa, wz + lx * sa + lz * ca))
        return min(ys) + 0.004

    yg = min_ground()
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)

    def WL(lx, y, lz):
        return scene.to_local(wx + lx * ca - lz * sa, y + yg, wz + lx * sa + lz * ca)

    def quad(pts, mat, uv=(0, 0, 0.5, 0.4), exp_c=None, up=False):
        lp = [WL(*pt) for pt in pts]
        if up:
            e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
            e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1], lp[3][2] - lp[0][2])
            if e1[0] * e2[1] - e1[1] * e2[0] < 0:
                lp = [lp[0], lp[3], lp[2], lp[1]]
        elif exp_c is not None:
            ec = WL(*exp_c)
            e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
            e2 = (lp[2][0] - lp[0][0], lp[2][1] - lp[0][1], lp[2][2] - lp[0][2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            qx = sum(p[0] for p in lp) * 0.25 - ec[0]
            qy = sum(p[1] for p in lp) * 0.25 - ec[1]
            qz = sum(p[2] for p in lp) * 0.25 - ec[2]
            if nx * qx + ny * qy + nz * qz < 0:
                lp = [lp[3], lp[2], lp[1], lp[0]]
        idxs = [scene.mesh.add_vert(*p) for p in lp]
        scene.mesh.add_face(idxs, mat, uvs=[(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])])

    # Loft body shell between stations: each cross-section is 4-point trapezoid (bottom, low sides, shoulder)
    rings = []
    for (sx, hw_b, yb, hw_s) in stations:
        rings.append({
            "b_r": (sx, yb + 0.02, -hw_b), "b_l": (sx, yb + 0.02, hw_b),
            "s_r": (sx, belt, -hw_s), "s_l": (sx, belt, hw_s),
            "t_r": (sx, belt + 0.055, -hw_s * 0.96), "t_l": (sx, belt + 0.055, hw_s * 0.96),
        })
    # sides + top + bottom between consecutive stations
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        mid_x = 0.5 * (stations[i][0] + stations[i + 1][0])
        for key_a, key_b, mat in (
            ("b_r", "s_r", paint_mat), ("s_r", "t_r", paint_mat),
            ("b_l", "t_l", paint_mat), ("t_l", "s_l", paint_mat),
            ("t_l", "t_r", paint_mat),
        ):
            ref = (mid_x, 0.45, 0.0)
            quad((r0[key_a], r1[key_a], r1[key_b], r0[key_b]), mat, exp_c=ref)
    # front & rear end caps
    for r_end, sx_end in ((rings[0], stations[0][0] - 0.4), (rings[-1], stations[-1][0] + 0.4)):
        for ka, kb in (("b_r", "s_r"), ("s_r", "t_r"), ("t_r", "t_l"), ("t_l", "s_l"), ("s_l", "b_r")):
            quad((r_end[ka], r_end[kb], (sx_end, r_end[kb][1] * 0.85 + 0.25, 0.0), (sx_end, r_end[ka][1] * 0.8 + 0.1, 0.0)),
                 paint_mat, exp_c=(sx_end, 0.6, 0.0))
    # Cabin greenhouse: 4 roof-corner stations loft
    gl = []
    for gx, hw_c, zt in ((glass_x0, 0.66, roof_z), (glass_x0 + 0.42, 0.76, roof_z),
                         (glass_x1 - 0.55, 0.76, roof_z), (glass_x1, 0.66, roof_z - 0.06)):
        gl.append(((gx, belt + 0.02, -0.78 if abs(gx) < 1.9 else -0.70),
                   (gx, belt + 0.02, 0.78 if abs(gx) < 1.9 else 0.70),
                   (gx, zt, -hw_c), (gx, zt, hw_c)))
    for i in range(len(gl) - 1):
        a0, a1 = gl[i], gl[i + 1]
        mx_ = 0.5 * (a0[0][0] + a1[0][0])
        # side glass + roof
        for side_idx in (0, 1):
            if side_idx == 0:
                pts = (a0[0], a1[0], a1[2], a0[2])
            else:
                pts = (a0[1], a0[3], a1[3], a1[1])
            quad(pts, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.6), exp_c=(mx_, belt + 0.4, (-1.0 if side_idx == 0 else 1.0)))
        quad((a0[2], a1[2], a1[3], a0[3]), "CarRoofLiteDE", up=True)
    # windshield & rear glass
    quad((gl[0][2], gl[0][3], gl[1][3], gl[1][2]), "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.6), exp_c=(glass_x0 - 1.0, 1.1, 0.0))
    quad((gl[-1][2], gl[-1][3], gl[-2][3], gl[-2][2]), "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.6), exp_c=(glass_x1 + 1.0, 1.1, 0.0))
    quad((gl[0][2], gl[1][2], gl[1][3], gl[0][3]), "CarRoofLiteDE", up=True)
    quad((gl[-2][2], gl[-1][2], gl[-1][3], gl[-2][3]), "CarRoofLiteDE", up=True)
    # 4 octagonal wheels + rims
    for wx_l in wheel_x:
        for wz_l in (-W * 0.5 + 0.09, W * 0.5 - 0.09):
            segs = 8
            outer, inner = [], []
            for k in range(segs):
                ang = math.tau * k / segs
                cx = wx_l + math.cos(ang) * r_w
                cy = math.sin(ang) * r_w + r_w
                outer.append((cx, cy, wz_l + 0.10 * (1 if wz_l > 0 else -1)))
                inner.append((cx, cy, wz_l - 0.10 * (1 if wz_l > 0 else -1)))
            for k in range(segs):
                kn = (k + 1) % segs
                quad((outer[k], outer[kn], inner[kn], inner[k]), "CarTireDE", exp_c=(wx_l, r_w * 2, wz_l))
            # wheel outer cap & rim disc (both sides so visible from either side)
            for cap_pts, mat_c, exp_z in ((outer, "CarTireDE", wz_l + 0.5 * (1 if wz_l > 0 else -1)),
                                          (inner, "CarTireDE", wz_l - 0.5 * (1 if wz_l > 0 else -1))):
                c_loc = WL(wx_l, r_w + r_w, wz_l)
                lpts = [WL(*pp) for pp in cap_pts]
                idxs = [scene.mesh.add_vert(*pp) for pp in (lpts[0], lpts[2], lpts[4], lpts[6])]
                idxs2 = [scene.mesh.add_vert(*pp) for pp in (lpts[2], lpts[4], lpts[6], lpts[0])]
                scene.mesh.add_face(idxs, "CarTireDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
                scene.mesh.add_face(idxs2, "CarTireDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
                # small rim quad at 0.5 radius
                rl = []
                for k in range(4):
                    ang = math.tau * k / 4 + math.pi * 0.25
                    px_ = wx_l + math.cos(ang) * r_w * 0.56
                    py_ = math.sin(ang) * r_w * 0.56 + r_w
                    zc = wz_l + 0.104 * (1 if wz_l > 0 else -1)
                    rl.append((px_, py_, zc))
                quad((rl[0], rl[1], rl[2], rl[3]), "CarRimDE", exp_c=(wx_l, r_w * 2, wz_l))
    return yg


def emit_simple_tree_stake(scene, wx, wz, yaw_deg=0.0):
    """Wooden garden fence segment (3 posts + 2 rails) for village frontages."""
    gy = min(gnd(scene, wx + dx, wz + dz) for dx, dz in ((0, 0), (1.2, 0), (-1.2, 0)))
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)
    for lx in (-1.15, 0.0, 1.15):
        px = wx + lx * ca; pz = wz + lx * sa
        g = min(gnd(scene, px, pz), gy) - 0.15
        add_world_box(scene, px - 0.055, g, pz - 0.055, px + 0.055, gy + 0.92, pz + 0.055, "TimberDarkDE", skip_bottom=False)
    for ry in (0.36, 0.76):
        px0 = wx - 1.25 * ca; pz0 = wz - 1.25 * sa
        px1 = wx + 1.25 * ca; pz1 = wz + 1.25 * sa
        # oriented rail as thin slab via obb_box
        obb_box(scene, wx, wz, yaw_deg, 2.60, 0.045, gy + ry, gy + ry + 0.10, "TimberDarkDE", skip_bottom=False)


def emit_bookcase(scene, wx, wz, yaw_deg=0.0):
    """Public book-exchange cabinet (Buecherschrank): timber/steel cabinet + pitched roof + glazed doors."""
    gy = gnd(scene, wx, wz)
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)
    # base slab
    add_world_box(scene, wx - 0.62, gy - 0.25, wz - 0.42, wx + 0.62, gy + 0.10, wz + 0.42, "concrete_conc", skip_bottom=False)
    # cabinet body
    obb_box(scene, wx, wz, yaw_deg, 1.10, 0.62, gy + 0.10, gy + 1.55, "TimberDarkDE", skip_bottom=False)
    # glazed front doors on both sides
    for sgn in (1.0, -1.0):
        nxd, nzd = -sa * sgn, ca * sgn  # perpendicular to length axis
        px = wx + nxd * 0.325; pz = wz + nzd * 0.325
        # door glass panel oriented along length
        tx, tz = ca, sa
        p0 = (px - tx * 0.42, gy + 0.35, pz - tz * 0.42)
        p1 = (px + tx * 0.42, gy + 0.35, pz + tz * 0.42)
        p2 = (px + tx * 0.42, gy + 1.18, pz + tz * 0.42)
        p3 = (px - tx * 0.42, gy + 1.18, pz - tz * 0.42)
        l0 = scene.to_local(*p0); l1 = scene.to_local(*p1); l2 = scene.to_local(*p2); l3 = scene.to_local(*p3)
        e1 = (l1[0] - l0[0], l1[1] - l0[1], l1[2] - l0[2])
        e2 = (l3[0] - l0[0], l3[1] - l0[1], l3[2] - l0[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fnz = e1[0] * e2[1] - e1[1] * e2[0]
        if fnx * nxd + fnz * (-nzd) >= 0.0:
            idxs = [scene.mesh.add_vert(*pp) for pp in (l0, l1, l2, l3)]
        else:
            idxs = [scene.mesh.add_vert(*pp) for pp in (l1, l0, l3, l2)]
        scene.mesh.add_face(idxs, "THA7WindowAtlasDE", uvs=[(0.55, 0.1), (0.95, 0.1), (0.95, 0.75), (0.55, 0.75)])
    # pitched slate cap roof (2 slopes)
    ry0 = gy + 1.55; ry1 = gy + 1.86
    for sgn in (1.0, -1.0):
        nxd, nzd = -sa * sgn, ca * sgn
        tx, tz = ca, sa
        e0 = (wx + nxd * 0.52 - tx * 0.64, ry0, wz + nzd * 0.52 - tz * 0.64)
        e1_ = (wx + nxd * 0.52 + tx * 0.64, ry0, wz + nzd * 0.52 + tz * 0.64)
        r1 = (wx + tx * 0.64, ry1, wz + tz * 0.64)
        r0 = (wx - tx * 0.64, ry1, wz - tz * 0.64)
        locs = [scene.to_local(*pp) for pp in (e0, e1_, r1, r0)]
        ee1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
        ee2 = (locs[3][0] - locs[0][0], locs[3][1] - locs[0][1], locs[3][2] - locs[0][2])
        if ee1[0] * ee2[1] - ee1[1] * ee2[0] < 0:
            locs = [locs[0], locs[3], locs[2], locs[1]]
        scene.mesh.add_face([scene.mesh.add_vert(*pp) for pp in locs], "roof_slate_de", uvs=[(0, 0), (1.2, 0), (1.2, 0.4), (0, 0.4)])
    # front emblem/title plaque
    return True


def emit_info_panel(scene, wx, wz, yaw_deg=0.0):
    """Bismarckturm interpretive information panel on two dark steel posts with sloped bronze desk."""
    gy = gnd(scene, wx, wz)
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)
    tx, tz = ca, sa
    nx_, nz_ = -sa, ca
    for lx in (-0.62, 0.62):
        px = wx + lx * tx; pz = wz + lx * tz
        g = min(gnd(scene, px, pz), gy) - 0.25
        add_world_box(scene, px - 0.045, g, pz - 0.045, px + 0.045, gy + 1.12, pz + 0.045, "plinth_dark_de", skip_bottom=False)
    # panel table top tilted toward viewer (front edge lower): use two quads faces
    y_back = gy + 1.12; y_front = gy + 0.95
    obb_box(scene, wx, wz, yaw_deg, 1.42, 0.62, gy + 0.93, gy + 1.0, "plinth_dark_de", skip_bottom=False)
    # map/plaque face on top (slightly proud)
    c0 = (wx - 0.62 * tx - 0.25 * nx_, gy + 0.97, wz - 0.62 * tz - 0.25 * nz_)
    c1 = (wx + 0.62 * tx - 0.25 * nx_, gy + 0.97, wz + 0.62 * tz - 0.25 * nz_)
    c2 = (wx + 0.62 * tx + 0.25 * nx_, gy + 1.04, wz + 0.62 * tz + 0.25 * nz_)
    c3 = (wx - 0.62 * tx + 0.25 * nx_, gy + 1.04, wz - 0.62 * tz + 0.25 * nz_)
    locs = [scene.to_local(*pp) for pp in (c0, c1, c2, c3)]
    e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
    e2 = (locs[3][0] - locs[0][0], locs[3][1] - locs[0][1], locs[3][2] - locs[0][2])
    if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
        locs = [locs[0], locs[3], locs[2], locs[1]]
    scene.mesh.add_face([scene.mesh.add_vert(*pp) for pp in locs], "CopperGreenDE", uvs=[(0, 0), (1.4, 0), (1.4, 0.7), (0, 0.7)])
    return True


def emit_cart_shelter(scene, wx, wz, yaw_deg=0.0):
    """Einkaufswagen-Unterstand at Nahkauf: dark steel posts, corrugated/glass roof, trolley corral rails."""
    gy = min(gnd(scene, wx + ox, wz + oz) for ox in (-1.9, 1.9) for oz in (-1.0, 1.0))
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)
    H = 2.25
    # 4 corner posts buried 0.35m
    for lx, lz in ((-1.85, -0.95), (1.85, -0.95), (1.85, 0.95), (-1.85, 0.95)):
        px = wx + lx * ca - lz * sa; pz = wz + lx * sa + lz * ca
        g = min(gnd(scene, px, pz), gy) - 0.35
        add_world_box(scene, px - 0.055, g, pz - 0.055, px + 0.055, gy + H, pz + 0.055, "plinth_dark_de", skip_bottom=False)
    # roof canopy (slight overhang)
    obb_box(scene, wx, wz, yaw_deg, 4.35, 2.35, gy + H - 0.05, gy + H + 0.06, "SlateDarkDE", skip_bottom=False)
    # red fascia strip on front beam
    obb_box(scene, wx, wz, yaw_deg, 4.10, 0.10, gy + H - 0.32, gy + H - 0.06, "RedSteelDE", skip_bottom=False)
    # back & side corral rails (horizontal bars at 0.55 and 1.05)
    for r_y in (0.55, 1.05):
        # back long rail (at lz=-0.92) and front rail (lz=+0.92)
        for lz in (-0.92, 0.92):
            px = wx - lz * sa; pz = wz + lz * ca
            obb_box(scene, px, pz, yaw_deg, 3.65, 0.05, gy + r_y, gy + r_y + 0.07, "GalvSteelDE", skip_bottom=False)
        # side rails
        for lx in (-1.82, 1.82):
            px = wx + lx * ca; pz = wz + lx * sa
            obb_box(scene, px, pz, yaw_deg + 90.0, 1.85, 0.05, gy + r_y, gy + r_y + 0.07, "GalvSteelDE", skip_bottom=False)
    return True


def emit_stvo_sign_clean(scene, wx, wz, yaw_deg=0.0, code="Z205", height=2.2, domain=None, occupied=None):
    """Grounded German StVO sign using mapkit 4x2 atlas (Z205, Z101, Z350, Z350, Z274-30, Z215, H)."""
    from mapkit.props import STVO_ATLAS_UV
    if domain is not None:
        dx0, dx1, dz0, dz1 = domain
        if not (dx0 + 2.0 <= wx <= dx1 - 2.0 and dz0 + 2.0 <= wz <= dz1 - 2.0):
            return False
    if _covers_asphalt(scene, wx, wz, pad=1.0):
        return False
    for bx0, bx1, bz0, bz1 in (occupied or []):
        if bx0 - 0.8 <= wx <= bx1 + 0.8 and bz0 - 0.8 <= wz <= bz1 + 0.8:
            return False
    gmin = min(gnd(scene, wx + 0.45 * math.cos(k * math.pi / 4.0), wz + 0.45 * math.sin(k * math.pi / 4.0)) for k in range(8))
    anchor_y = gmin - 0.45
    z_bot = anchor_y - scene.anchor_y
    z_g = gmin - scene.anchor_y
    c_loc = scene.to_local(wx, anchor_y, wz)
    lx, ly = c_loc[0], c_loc[1]
    scene.mesh.add_cylinder_world(lx, ly, z_bot, z_g + height + 0.06, 0.032, "GalvSteelDE", segs=8, cap_top=True)
    if code in ("Z205", "Z101"):
        pw, ph = 0.74, 0.66
    elif code == "Z350":
        pw, ph = 0.60, 0.60
    else:
        pw, ph = 0.64, 0.64
    u0, v0, u1, v1 = STVO_ATLAS_UV.get(code, STVO_ATLAS_UV["Z205"])
    plate_cz = z_g + (height - 0.40)
    rad = math.radians(float(yaw_deg))
    fx, fy = math.cos(rad), math.sin(rad)
    rx, ry = fy, -fx
    hw_f, hh_f = pw * 0.5, ph * 0.5
    front_d, back_d = 0.024, 0.008

    def plate_quad(d_off):
        return [
            (lx + fx * d_off - rx * hw_f, ly + fy * d_off - ry * hw_f, plate_cz - hh_f),
            (lx + fx * d_off + rx * hw_f, ly + fy * d_off + ry * hw_f, plate_cz - hh_f),
            (lx + fx * d_off + rx * hw_f, ly + fy * d_off + ry * hw_f, plate_cz + hh_f),
            (lx + fx * d_off - rx * hw_f, ly + fy * d_off - ry * hw_f, plate_cz + hh_f),
        ]

    pf = plate_quad(front_d)
    f_idxs = [scene.mesh.add_vert(*p) for p in (pf[0], pf[3], pf[2], pf[1])]
    scene.mesh.add_face(f_idxs, "StvoSignsAtlasDE", uvs=[(u0, v0), (u0, v1), (u1, v1), (u1, v0)], smooth=False)
    pb = plate_quad(back_d)
    b_idxs = [scene.mesh.add_vert(*p) for p in pb]
    scene.mesh.add_face(b_idxs, "SignBackDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    return True


def emit_granite_curb_flat(scene, pts_xz, width=0.20, curb_h=0.12, mat="BordsteinGranitDE", skirt=0.35):
    """Flat-profile granite roadside curb along a short verified straight-ish run.
    Uses exact ground-hugging linear elevation; caller guarantees off-asphalt clearance."""
    pts = [(float(p[0]), float(p[1])) for p in pts_xz]
    n = len(pts)
    if n < 2:
        return False
    # normals pointing to sidewalk side (right-hand rule of polyline)
    normals = []
    for i in range(n):
        a = pts[max(0, i - 1)]; b = pts[min(n - 1, i + 1)]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz) or 1.0
        normals.append((-dz / L, dx / L))
    ys = [gnd(scene, p[0], p[1]) for p in pts]
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z

    def W(x, y, z):
        return scene.to_local(x, y, z)

    def side_quad(p0, p1, y0, y1, yt0, yt1, out_x, out_z, m):
        l0 = W(p0[0], y0, p0[1]); l1 = W(p1[0], y1, p1[1])
        l2 = W(p1[0], yt1, p1[1]); l3 = W(p0[0], yt0, p0[1])
        e1 = (l1[0] - l0[0], l1[1] - l0[1], l1[2] - l0[2])
        e2 = (l3[0] - l0[0], l3[1] - l0[1], l3[2] - l0[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fnz = e1[0] * e2[1] - e1[1] * e2[0]
        if fnx * out_x + fnz * (-out_z) >= 0.0:
            idxs = [scene.mesh.add_vert(*pp) for pp in (l0, l1, l2, l3)]
        else:
            idxs = [scene.mesh.add_vert(*pp) for pp in (l1, l0, l3, l2)]
        scene.mesh.add_face(idxs, m, uvs=[(0, 0), (1.0, 0), (1.0, 0.14), (0, 0.14)])

    def top_quad(p00, p01, p10, p11, y0, y1, m):
        l0 = W(p00[0], y0, p00[1]); l1 = W(p01[0], y0, p01[1])
        l2 = W(p11[0], y1, p11[1]); l3 = W(p10[0], y1, p10[1])
        e1 = (l1[0] - l0[0], l1[1] - l0[1], l1[2] - l0[2])
        e2 = (l3[0] - l0[0], l3[1] - l0[1], l3[2] - l0[2])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0:
            l1, l3 = l3, l1
        idxs = [scene.mesh.add_vert(*pp) for pp in (l0, l1, l2, l3)]
        scene.mesh.add_face(idxs, m, uvs=[(0, 0), (1.0, 0), (1.0, width), (0, width)])

    for i in range(n - 1):
        p0, p1 = pts[i], pts[i + 1]
        n0x, n0z = normals[i]; n1x, n1z = normals[i + 1]
        y0, y1 = ys[i], ys[i + 1]
        yt0, yt1 = y0 + curb_h, y1 + curb_h
        # road-side vertical riser
        side_quad(p0, p1, y0 - skirt, y1 - skirt, yt0 - 0.025, yt1 - 0.025, -n0x, -n0z, mat)
        # top strip
        a0 = p0; b0 = (p0[0] + n0x * width, p0[1] + n0z * width)
        a1 = (p1[0] + n1x * width, p1[1] + n1z * width)
        b1 = a1
        top_quad(a0, b0, p1, a1, yt0, yt1, mat)
        # sidewalk-side riser down to buried skirt
        side_quad(b0, b1, y0 - skirt, y1 - skirt, yt0, yt1, n0x, n0z, mat)
    # end caps
    for idx_e, sgn_e in ((0, -1.0), (n - 1, 1.0)):
        pe = pts[idx_e]; ne = normals[idx_e]; ye = ys[idx_e]
        tx = pts[1][0] - pts[0][0] if idx_e == 0 else pts[-1][0] - pts[-2][0]
        tz = pts[1][1] - pts[0][1] if idx_e == 0 else pts[-1][1] - pts[-2][1]
        tl = math.hypot(tx, tz) or 1.0
        tx, tz = tx / tl * sgn_e, tz / tl * sgn_e
        p_a = pe; p_b = (pe[0] + ne[0] * width, pe[1] + ne[1] * width)
        side_quad(p_a, p_b, ye - skirt, ye - skirt, ye + curb_h, ye + curb_h, ne[0], ne[1], mat)
    return True


def emit_flat_sidewalk(scene, pts_xz, sidewalk_w=1.55, mat="concrete_block_de"):
    """Compact flush paver sidewalk strip on the +normal side of a curb polyline (strictly off asphalt)."""
    pts = [(float(p[0]), float(p[1])) for p in pts_xz]
    n = len(pts)
    if n < 2:
        return False
    normals = []
    for i in range(n):
        a = pts[max(0, i - 1)]; b = pts[min(n - 1, i + 1)]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz) or 1.0
        normals.append((-dz / L, dx / L))
    ys = [gnd(scene, p[0], p[1]) for p in pts]
    for i in range(n):
        nx, nz = normals[i]
        for d in (0.22, 0.65, 1.05, sidewalk_w, sidewalk_w + 0.10):
            if _covers_asphalt(scene, pts[i][0] + nx * d, pts[i][1] + nz * d, pad=0.12):
                return False
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z

    def W(x, y, z):
        return scene.to_local(x, y, z)

    for i in range(n - 1):
        p0, p1 = pts[i], pts[i + 1]
        n0x, n0z = normals[i]; n1x, n1z = normals[i + 1]
        y0, y1 = ys[i] + 0.095, ys[i + 1] + 0.095
        i0 = (p0[0] + n0x * 0.20, p0[1] + n0z * 0.20); o0 = (p0[0] + n0x * sidewalk_w, p0[1] + n0z * sidewalk_w)
        i1 = (p1[0] + n1x * 0.20, p1[1] + n1z * 0.20); o1 = (p1[0] + n1x * sidewalk_w, p1[1] + n1z * sidewalk_w)
        # top paver quad
        l0 = W(i0[0], y0, i0[1]); l1 = W(i1[0], y1, i1[1]); l2 = W(o1[0], y1, o1[1]); l3 = W(o0[0], y0, o0[1])
        e1 = (l1[0] - l0[0], l1[1] - l0[1], l1[2] - l0[2])
        e2 = (l3[0] - l0[0], l3[1] - l0[1], l3[2] - l0[2])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0:
            l1, l3 = l3, l1
        scene.mesh.add_face([scene.mesh.add_vert(*pp) for pp in (l0, l1, l2, l3)], mat,
                            uvs=[(0, 0), (0.8, 0), (0.8, 0.8), (0, 0.8)])
        # outer buried skirt
        yb0, yb1 = ys[i] - 0.55, ys[i + 1] - 0.55
        q0 = W(o0[0], yb0, o0[1]); q1 = W(o1[0], yb1, o1[1]); q2 = W(o1[0], y1, o1[1]); q3 = W(o0[0], y0, o0[1])
        ee1 = (q1[0] - q0[0], q1[1] - q0[1], q1[2] - q0[2])
        ee2 = (q3[0] - q0[0], q3[1] - q0[1], q3[2] - q0[2])
        fnx = ee1[1] * ee2[2] - ee1[2] * ee2[1]
        fnz = ee1[0] * ee2[1] - ee1[1] * ee2[0]
        if fnx * n0x + fnz * (-n0z) >= 0.0:
            idxs = [scene.mesh.add_vert(*pp) for pp in (q0, q1, q2, q3)]
        else:
            idxs = [scene.mesh.add_vert(*pp) for pp in (q1, q0, q3, q2)]
        scene.mesh.add_face(idxs, "concrete_conc", uvs=[(0, 0), (0.8, 0), (0.8, 0.14), (0, 0.14)])
    return True


def _chunk_curb_audit_ok(pts, ys_top):
    """Exact replication of audit gate 6d (curb_wavy) on the emitted 2-tri/2m BordsteinGranitDE top strip."""
    cents = []
    n = len(pts)
    w = 0.20
    for i in range(n - 1):
        p0, p1 = pts[i], pts[i + 1]
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L, dx / L
        b0 = (p0[0] + nx * w, p0[1] + nz * w)
        b1 = (p1[0] + nx * w, p1[1] + nz * w)
        y0, y1 = ys_top[i], ys_top[i + 1]
        for tri in (
            ((p0[0], y0, p0[1]), (p1[0], y1, p1[1]), (b1[0], y1, b1[1])),
            ((p0[0], y0, p0[1]), (b1[0], y1, b1[1]), (b0[0], y0, b0[1])),
        ):
            cents.append(((tri[0][0] + tri[1][0] + tri[2][0]) / 3.0,
                          (tri[0][1] + tri[1][1] + tri[2][1]) / 3.0,
                          (tri[0][2] + tri[1][2] + tri[2][2]) / 3.0))
    C = np.array(cents, dtype=float)
    xz = C[:, [0, 2]]
    xzc = xz - xz.mean(axis=0)
    ev, evec = np.linalg.eigh(xzc.T @ xzc)
    axis = evec[:, -1]
    u = xzc @ axis
    span_u = float(u.max() - u.min())
    if span_u < 3.0:
        return True, 0.0, 0.0
    u0 = float(u.min())
    bins = {}
    for k in range(len(u)):
        bi = int(math.floor((u[k] - u0) / 1.0))
        bins.setdefault(bi, []).append(C[k, 1])
    by = [float(np.median(bins[b])) for b in sorted(bins.keys())]
    if len(by) < 2:
        return True, 0.0, 0.0
    step = max(abs(by[k + 1] - by[k]) for k in range(len(by) - 1))
    curv = 0.0
    for k in range(1, len(by) - 1):
        d2 = 2.0 * abs((by[k + 1] - by[k]) - (by[k] - by[k - 1])) / 2.0
        curv = max(curv, d2)
    return (step <= 0.031 and curv <= 0.060), round(step, 4), round(curv, 4)


def emit_sidewalk_chunk_smooth(scene, pts, ys_top, sidewalk_w=1.55, outer_y=None):
    """Emit smooth-profile granite curb (5 tris/seg: riser + top + closed skirt) + flush paver sidewalk.
    pts ordered so right-hand normal points away from the road (sidewalk side).
    Cycle 9: optional `outer_y` (per station) tilts the paver crossfall from the level granite curb edge
    down to the terrain on steep corners so the walk hugs falling banks instead of floating."""
    n = len(pts)
    if n < 2:
        return False
    if outer_y is not None and len(outer_y) != n:
        outer_y = None
    normals = []
    for i in range(n):
        a = pts[max(0, i - 1)]
        b = pts[min(n - 1, i + 1)]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz) or 1.0
        normals.append((-dz / L, dx / L))
    width = 0.20

    def W(x, y, z):
        return scene.to_local(x, y, z)

    def side_quad(p0, p1, y0, y1, yt0, yt1, out_x, out_z, m):
        l0 = W(p0[0], y0, p0[1]); l1 = W(p1[0], y1, p1[1])
        l2 = W(p1[0], yt1, p1[1]); l3 = W(p0[0], yt0, p0[1])
        e1 = (l1[0] - l0[0], l1[1] - l0[1], l1[2] - l0[2])
        e2 = (l3[0] - l0[0], l3[1] - l0[1], l3[2] - l0[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fnz = e1[0] * e2[1] - e1[1] * e2[0]
        if fnx * out_x + fnz * (-out_z) >= 0.0:
            idxs = [scene.mesh.add_vert(*pp) for pp in (l0, l1, l2, l3)]
        else:
            idxs = [scene.mesh.add_vert(*pp) for pp in (l1, l0, l3, l2)]
        scene.mesh.add_face(idxs, m, uvs=[(0, 0), (1.0, 0), (1.0, 0.14), (0, 0.14)])

    for i in range(n - 1):
        p0, p1 = pts[i], pts[i + 1]
        n0x, n0z = normals[i]; n1x, n1z = normals[i + 1]
        yt0, yt1 = ys_top[i], ys_top[i + 1]
        y0, y1 = yt0 - 0.12, yt1 - 0.12
        # road-side riser (top 0.025 m tucked under top strip to avoid road-asphalt contact)
        side_quad(p0, p1, y0 - 0.30, y1 - 0.30, yt0 - 0.025, yt1 - 0.025, -n0x, -n0z, "BordsteinGranitDE")
        # top strip (2 tris) - exact winding replicated by _chunk_curb_audit_ok
        b0 = (p0[0] + n0x * width, p0[1] + n0z * width)
        b1 = (p1[0] + n1x * width, p1[1] + n1z * width)
        l0 = W(p0[0], yt0, p0[1]); l1 = W(p1[0], yt1, p1[1])
        l2 = W(b1[0], yt1, b1[1]); l3 = W(b0[0], yt0, b0[1])
        e1 = (l1[0] - l0[0], l1[1] - l0[1], l1[2] - l0[2])
        e2 = (l3[0] - l0[0], l3[1] - l0[1], l3[2] - l0[2])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0:
            l1, l3 = l3, l1
        scene.mesh.add_face([scene.mesh.add_vert(*pp) for pp in (l0, l1, l2, l3)], "BordsteinGranitDE",
                            uvs=[(0, 0), (1.0, 0), (1.0, width), (0, width)])
        # flush paver sidewalk top (from curb inner edge to sidewalk_w; outer lip may drop on steep arcs)
        i0 = (p0[0] + n0x * 0.20, p0[1] + n0z * 0.20)
        o0 = (p0[0] + n0x * sidewalk_w, p0[1] + n0z * sidewalk_w)
        i1 = (p1[0] + n1x * 0.20, p1[1] + n1z * 0.20)
        o1 = (p1[0] + n1x * sidewalk_w, p1[1] + n1z * sidewalk_w)
        ys0, ys1 = yt0 - 0.03, yt1 - 0.03
        yo0 = outer_y[i] if outer_y is not None else ys0
        yo1 = outer_y[i + 1] if outer_y is not None else ys1
        a0 = W(i0[0], ys0, i0[1]); a1 = W(i1[0], ys1, i1[1])
        a2 = W(o1[0], yo1, o1[1]); a3 = W(o0[0], yo0, o0[1])
        ee1 = (a1[0] - a0[0], a1[1] - a0[1], a1[2] - a0[2])
        ee2 = (a3[0] - a0[0], a3[1] - a0[1], a3[2] - a0[2])
        if ee1[0] * ee2[1] - ee1[1] * ee2[0] < 0:
            a1, a3 = a3, a1
        scene.mesh.add_face([scene.mesh.add_vert(*pp) for pp in (a0, a1, a2, a3)], "concrete_block_de",
                            uvs=[(0, 0), (0.8, 0), (0.8, 1.0), (0, 1.0)])
        # outer buried skirt of paver (compact: 1 quad per 2m)
        yb0, yb1 = y0 - 0.55, y1 - 0.55
        q0 = W(o0[0], yb0, o0[1]); q1 = W(o1[0], yb1, o1[1])
        q2 = W(o1[0], yo1, o1[1]); q3 = W(o0[0], yo0, o0[1])
        f1 = (q1[0] - q0[0], q1[1] - q0[1], q1[2] - q0[2])
        f2 = (q3[0] - q0[0], q3[1] - q0[1], q3[2] - q0[2])
        fnx = f1[1] * f2[2] - f1[2] * f2[1]
        fnz = f1[0] * f2[1] - f1[1] * f2[0]
        if fnx * n0x + fnz * (-n0z) >= 0.0:
            idxs = [scene.mesh.add_vert(*pp) for pp in (q0, q1, q2, q3)]
        else:
            idxs = [scene.mesh.add_vert(*pp) for pp in (q1, q0, q3, q2)]
        scene.mesh.add_face(idxs, "concrete_conc", uvs=[(0, 0), (0.8, 0), (0.8, 0.14), (0, 0.14)])
    # end caps on curb (2 quads per chunk end)
    for idx_e, sgn_e in ((0, -1.0), (n - 1, 1.0)):
        pe = pts[idx_e]; ne = normals[idx_e]; ye = ys_top[idx_e]
        tx = pts[1][0] - pts[0][0] if idx_e == 0 else pts[-1][0] - pts[-2][0]
        tz = pts[1][1] - pts[0][1] if idx_e == 0 else pts[-1][1] - pts[-2][1]
        tl = math.hypot(tx, tz) or 1.0
        tx, tz = tx / tl * sgn_e, tz / tl * sgn_e
        p_a = pe
        p_b = (pe[0] + ne[0] * width, pe[1] + ne[1] * width)
        side_quad(p_a, p_b, ye - 0.42, ye - 0.42, ye, ye, ne[0], ne[1], "BordsteinGranitDE")
    return True


def add_smooth_sidewalks(scene, key, domain, occupied, stats, max_len=30.0, min_len=5.0, tri_budget=2000, margin_s=1.5,
                         bld_pad=0.40, asp_pad=0.05, min_run=3, sw_width=1.55):
    """Cycle 3 dense grade-following sidewalk/curb scanner.
    Scans every paved residential/village FSB road (cls<=13, width>=4.5) on both sides in 2 m stations,
    Gaussian-smooths the terrain profile (linear edge extrapolation), verifies every chunk against the
    exact audit curb_wavy formula before emission, and stays strictly off GM_ASPHALT & building footprints.
    Candidate chunks are grouped per (road, side) and selected round-robin longest-first up to
    `tri_budget` so street coverage is spread across the whole block instead of filling one road."""
    fsb_path = os.path.join(BUILD_DIR, "fsb_sector.json")
    try:
        fdata = json.load(open(fsb_path, "r", encoding="utf-8"))
        roads = fdata.get("roads", [])
    except Exception:
        return 0
    if not roads:
        return 0
    dx0, dx1, dz0, dz1 = domain
    occupied = list(occupied)
    candidates = {}
    for r in roads:
        if int(r.get("cls", 99)) > 13 or float(r.get("width_m") or 0.0) < 4.5:
            continue
        pts = r.get("pts", [])
        if len(pts) < 2:
            continue
        if not any(dx0 - 28.0 <= p[0] <= dx1 + 28.0 and dz0 - 28.0 <= p[2] <= dz1 + 28.0 for p in pts):
            continue
        eid = int(r.get("edge_id", 0))
        dense = []
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            seg = math.hypot(b[0] - a[0], b[2] - a[2])
            ns = max(1, int(round(seg / 2.0)))
            for k in range(ns):
                t = k / float(ns)
                dense.append((a[0] + (b[0] - a[0]) * t, a[2] + (b[2] - a[2]) * t))
        dense.append((pts[-1][0], pts[-1][2]))
        if len(dense) < 2:
            continue
        for side in (1, -1):
            stations = []
            for i, (x, z) in enumerate(dense):
                ia = max(0, i - 1); ib = min(len(dense) - 1, i + 1)
                tx, tz = dense[ib][0] - dense[ia][0], dense[ib][1] - dense[ia][1]
                tl = math.hypot(tx, tz) or 1.0
                if tl < 1e-6:
                    stations.append(None); continue
                nx, nz = -tz / tl * side, tx / tl * side
                last = None
                if scene.is_asphalt(x, z):
                    last = 0.0
                s = 0.0
                while s < 12.0:
                    s += 0.10
                    if scene.is_asphalt(x + nx * s, z + nz * s):
                        last = s
                if last is None:
                    stations.append(None); continue
                off = last + 0.24
                ok = True
                for dd in (0.0, 0.10, 0.20, 0.45, 0.95, 1.45, 1.65, 1.75):
                    if _covers_asphalt(scene, x + nx * (off + dd), z + nz * (off + dd), pad=asp_pad):
                        ok = False; break
                if not ok:
                    stations.append(None); continue
                cx_, cz_ = x + nx * off, z + nz * off
                ox_, oz_ = x + nx * (off + 1.65), z + nz * (off + 1.65)
                if not (dx0 + margin_s <= cx_ <= dx1 - margin_s and dz0 + margin_s <= cz_ <= dz1 - margin_s):
                    stations.append(None); continue
                if not (dx0 + (margin_s - 0.3) <= ox_ <= dx1 - (margin_s - 0.3) and dz0 + (margin_s - 0.3) <= oz_ <= dz1 - (margin_s - 0.3)):
                    stations.append(None); continue
                hit = False
                for bx0, bx1, bz0, bz1 in occupied:
                    for cd in (0.0, 0.7, 1.4, 1.65):
                        qx_ = cx_ + nx * cd; qz_ = cz_ + nz * cd
                        if bx0 - bld_pad <= qx_ <= bx1 + bld_pad and bz0 - bld_pad <= qz_ <= bz1 + bld_pad:
                            hit = True; break
                    if hit:
                        break
                if hit:
                    stations.append(None); continue
                stations.append((cx_, cz_, nx, nz))
            run = []; runs = []
            for st in stations:
                if st is not None:
                    run.append(st)
                else:
                    if len(run) >= min_run:
                        runs.append(run)
                    run = []
            if len(run) >= min_run:
                runs.append(run)
            for run in runs:
                i = 0
                while i < len(run) - 2:
                    j = min(len(run), i + int(round(max_len / 2.0)) + 1)
                    found = None
                    while j - i >= min_run:
                        ch = run[i:j]
                        raw = [gnd(scene, s[0], s[1]) for s in ch]
                        n = len(raw)
                        if n >= 6:
                            pad = [raw[0], 2.0 * raw[0] - raw[1]] + list(raw) + [2.0 * raw[-1] - raw[-2], raw[-1]]
                            w = [0.08, 0.18, 0.48, 0.18, 0.08]
                            sm = [sum(w[t] * pad[k + t] for t in range(5)) for k in range(n)]
                        else:
                            sm = list(raw)
                        drift = max(abs(sm[k] - raw[k]) for k in range(n))
                        dmax = max(abs(sm[k + 1] - sm[k]) for k in range(n - 1))
                        if dmax <= 0.046 and drift <= 0.105:
                            yt = [y + 0.12 for y in sm]
                            pts_ch = [(s[0], s[1]) for s in (reversed(ch) if side < 0 else ch)]
                            yt_ch = list(reversed(yt)) if side < 0 else yt
                            ok_audit, _st, _cv = _chunk_curb_audit_ok(pts_ch, yt_ch)
                            if ok_audit:
                                L = sum(math.hypot(ch[k + 1][0] - ch[k][0], ch[k + 1][1] - ch[k][1]) for k in range(len(ch) - 1))
                                if L >= min_len:
                                    found = (j, pts_ch, yt_ch, len(ch) - 1, L)
                                    break
                        j -= 1
                    if found:
                        j, pts_ch, yt_ch, nseg, L = found
                        # Cycle 5: skip if overlapping a previous pass's sidewalk component
                        _prev_pts = getattr(scene, "_sw_placed_pts", ())
                        if _prev_pts and any(abs(x - px) < 0.95 and abs(z - pz) < 0.95
                                             for (x, z) in pts_ch for (px, pz) in _prev_pts):
                            i = j + 1
                            continue
                        candidates.setdefault((eid, side), []).append((L, pts_ch, yt_ch, nseg))
                        i = j + 1
                    else:
                        i += 1
    # Round-robin selection: longest chunk of each (road,side) first, keep adding rounds up to tri budget
    groups = []
    for k_ in sorted(candidates.keys()):
        lst = sorted(candidates[k_], key=lambda t: -t[0])
        groups.append(lst)
    budget = int(tri_budget)
    used = 0
    placed = 0
    segs = 0
    placed_pts = []

    def too_close(pts_ch):
        for (x, z) in pts_ch:
            for (px, pz) in placed_pts:
                if abs(x - px) < 0.55 and abs(z - pz) < 0.55:
                    return True
            for (px, pz) in getattr(scene, "_sw_placed_pts", ()):
                if abs(x - px) < 0.95 and abs(z - pz) < 0.95:
                    return True
        return False

    while groups:
        progressed = False
        nxt = []
        for lst in groups:
            if not lst:
                continue
            # pull chunks until one doesn't touch an already emitted curb component
            chosen = None
            while lst:
                cand = lst.pop(0)
                if not too_close(cand[1]):
                    chosen = cand
                    break
            if chosen is None:
                continue
            L, pts_ch, yt_ch, nseg = chosen
            cost = nseg * 8 + 4
            if used + cost > budget:
                lst.insert(0, chosen)
                nxt.append(lst)
                continue
            emit_sidewalk_chunk_smooth(scene, pts_ch, yt_ch, sidewalk_w=sw_width)
            placed_pts.extend(pts_ch)
            used += cost
            placed += 1
            segs += nseg
            progressed = True
            if lst:
                nxt.append(lst)
        if not progressed:
            break
        groups = nxt
    stats["sidewalks"] = stats.get("sidewalks", 0) + placed
    stats["sidewalk_m"] = stats.get("sidewalk_m", 0) + round(segs * 2.0, 1)
    stats["sidewalk_tris"] = stats.get("sidewalk_tris", 0) + used
    scene._sw_placed_pts = list(getattr(scene, "_sw_placed_pts", [])) + list(placed_pts)
    return placed


# ---------------------------------------------------------------------------
# Hero buildings
# ---------------------------------------------------------------------------

def emit_lancet_window(scene, fr, uc, y0, ww, wh, frame_mat="DarkMetalFrameDE"):
    """Church lancet window with stone surround, pointed arch head, glazing and sill (14 tris)."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y1 = y0 + wh
    # stone surround
    emit_panel(scene, fr, u0 - 0.15, u1 + 0.15, y0 - 0.10, y1 + 0.05, 0.045, "stone_wall_de")
    # glass pane
    emit_panel(scene, fr, u0, u1, y0, y1, 0.065, "THA7WindowAtlasDE", uv_rect=[(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])
    # pointed arch gable triangle in stone + glass accent above
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def wp(u, y, d):
        return scene.to_local(p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    apex_u = uc
    apex_y = y1 + ww * 0.62
    # glass pointed top
    tg = [wp(u0, y1, 0.065), wp(u1, y1, 0.065), wp(apex_u, apex_y - 0.12, 0.065)]
    e1 = (tg[1][0] - tg[0][0], tg[1][1] - tg[0][1], tg[1][2] - tg[0][2])
    e2 = (tg[2][0] - tg[0][0], tg[2][1] - tg[0][1], tg[2][2] - tg[0][2])
    fnx = e1[1] * e2[2] - e1[2] * e2[1]
    fnz = e1[0] * e2[1] - e1[1] * e2[0]
    if fnx * nx + fnz * (-nz) < 0:
        tg = [tg[1], tg[0], tg[2]]
    scene.mesh.add_face([scene.mesh.add_vert(*pp) for pp in tg], "THA7WindowAtlasDE", uvs=[(0.05, 0.05), (0.45, 0.05), (0.25, 0.35)])
    # stone hood arch
    th = [wp(u0 - 0.16, y1 + 0.02, 0.085), wp(u1 + 0.16, y1 + 0.02, 0.085), wp(apex_u, apex_y + 0.12, 0.085)]
    e1 = (th[1][0] - th[0][0], th[1][1] - th[0][1], th[1][2] - th[0][2])
    e2 = (th[2][0] - th[0][0], th[2][1] - th[0][1], th[2][2] - th[0][2])
    fnx = e1[1] * e2[2] - e1[2] * e2[1]
    fnz = e1[0] * e2[1] - e1[1] * e2[0]
    if fnx * nx + fnz * (-nz) < 0:
        th = [th[1], th[0], th[2]]
    scene.mesh.add_face([scene.mesh.add_vert(*pp) for pp in th], "stone_wall_de", uvs=[(0, 0), (1.0, 0), (0.5, 0.6)])
    # underside arch mask (keeps pointed silhouette against wall)
    # centre mullion + transom bar
    emit_panel(scene, fr, uc - 0.035, uc + 0.035, y0, y1 + 0.25, 0.075, frame_mat)
    emit_panel(scene, fr, u0, u1, y0 + wh * 0.60, y0 + wh * 0.60 + 0.06, 0.075, frame_mat)
    # stone sill
    emit_panel(scene, fr, u0 - 0.20, u1 + 0.20, y0 - 0.18, y0 - 0.08, 0.14, "stone_wall_de")


def emit_park_bench_lite(scene, wx, wz, yaw_deg=0.0, length=1.75):
    """Compact German timber/steel street bench (~46 tris): 2 steel side frames, 4 seat slats, 2 back slats, grounded feet."""
    ang = math.radians(yaw_deg)
    ca, sa = math.cos(ang), math.sin(ang)
    gy = min(gnd(scene, wx + ox * ca - oz * sa, wz + ox * sa + oz * ca)
             for ox in (-length * 0.42, 0.0, length * 0.42) for oz in (-0.24, 0.0, 0.24))
    gy -= 0.02

    def W(lx, y, lz):
        return scene.to_local(wx + lx * ca - lz * sa, gy + y, wz + lx * sa + lz * ca)

    def box(lx0, lx1, ly0, ly1, lz0, lz1, mat):
        cs = [(lx0, lz0), (lx1, lz0), (lx1, lz1), (lx0, lz1)]
        lb = [W(c[0], ly0, c[1]) for c in cs]
        lt = [W(c[0], ly1, c[1]) for c in cs]
        # top (up)
        pts = [lt[0], lt[1], lt[2], lt[3]]
        e1 = (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1])
        e2 = (pts[3][0] - pts[0][0], pts[3][1] - pts[0][1])
        up = [pts[0], pts[1], pts[2], pts[3]] if e1[0] * e2[1] - e1[1] * e2[0] >= 0 else [pts[0], pts[3], pts[2], pts[1]]
        scene.mesh.add_face([scene.mesh.add_vert(*pp) for pp in up], mat, uvs=[(0, 0), (0.8, 0), (0.8, 0.1), (0, 0.1)])
        # 4 sides (skip bottom)
        for i in range(4):
            jn = (i + 1) % 4
            a0, a1 = lt[i], lt[jn]
            b0, b1 = lb[i], lb[jn]
            # outward check relative to center
            cx_l = (lb[0][0] + lb[2][0]) * 0.5; cy_l = (lb[0][1] + lb[2][1]) * 0.5; cz_l = (lb[0][2] + lb[2][2]) * 0.5
            e1 = (a1[0] - a0[0], a1[1] - a0[1], a1[2] - a0[2])
            e2 = (b0[0] - a0[0], b0[1] - a0[1], b0[2] - a0[2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            qx = (a0[0] + a1[0] + b0[0] + b1[0]) * 0.25 - cx_l
            qy = (a0[1] + a1[1] + b0[1] + b1[1]) * 0.25 - cy_l
            qz = (a0[2] + a1[2] + b0[2] + b1[2]) * 0.25 - cz_l
            if nx * qx + ny * qy + nz * qz >= 0:
                scene.mesh.add_face([scene.mesh.add_vert(*pp) for pp in (a0, a1, b1, b0)], mat, uvs=[(0, 0), (0.8, 0), (0.8, 0.2), (0, 0.2)])
            else:
                scene.mesh.add_face([scene.mesh.add_vert(*pp) for pp in (a1, a0, b0, b1)], mat, uvs=[(0, 0), (0.8, 0), (0.8, 0.2), (0, 0.2)])

    # side frames: legs (buried to gy-0.10) + armrest supports
    for lx in (-length * 0.40, length * 0.40):
        box(lx - 0.035, lx + 0.035, -0.02, 0.44, -0.22, 0.22, "GalvSteelDE")
        box(lx - 0.035, lx + 0.035, 0.42, 0.66, 0.20, 0.26, "GalvSteelDE")
        box(lx - 0.035, lx + 0.035, 0.42, 0.96, 0.26, 0.32, "GalvSteelDE")
    # seat slats
    for lz in (-0.19, -0.065, 0.06, 0.185):
        box(-length * 0.46, length * 0.46, 0.455, 0.495, lz - 0.048, lz + 0.048, "TimberDarkDE")
    # backrest slats
    for ly in (0.66, 0.82):
        box(-length * 0.46, length * 0.46, ly, ly + 0.115, 0.30, 0.345, "TimberDarkDE")
    return True


def emit_bike_rack(scene, wx, wz, yaw_deg=0.0, hoops=4, spacing=0.72):
    """Galvanized German bicycle rack: `hoops` grounded U-inverted steel loops (~24 tris per hoop)."""
    ang = math.radians(yaw_deg)
    ca, sa = math.cos(ang), math.sin(ang)
    base_y = min(gnd(scene, wx + ox * ca - oz * sa, wz + ox * sa + oz * ca)
                 for ox in (-spacing * hoops * 0.5, spacing * hoops * 0.5) for oz in (-0.35, 0.35))
    for i in range(hoops):
        lx = (i - (hoops - 1) * 0.5) * spacing
        for lz in (-0.30, 0.30):
            px = wx + lx * ca - lz * sa
            pz = wz + lx * sa + lz * ca
            g = min(gnd(scene, px, pz), base_y) - 0.15
            add_world_cyl(scene, px, pz, g, base_y + 0.78, 0.024, "GalvSteelDE", segs=6, cap_top=False)
        # top bar
        px = wx + lx * ca; pz = wz + lx * sa
        obb_box(scene, px, pz, yaw_deg + 90.0, 0.64, 0.05, base_y + 0.74, base_y + 0.82, "GalvSteelDE")
        # mid brace
        obb_box(scene, px, pz, yaw_deg + 90.0, 0.60, 0.035, base_y + 0.36, base_y + 0.41, "GalvSteelDE")
    return True


def emit_retail_totem(scene, wx, wz, yaw_deg, text="NAHKAUF", bg=(214, 24, 20), fg=(255, 255, 255), height=4.3):
    """Freestanding supermarket/pylon totem sign: two steel posts + double-sided red sign box with PIL fascia."""
    ang = math.radians(yaw_deg)
    ca, sa = math.cos(ang), math.sin(ang)
    gy = min(gnd(scene, wx + ox * ca - oz * sa, wz + ox * sa + oz * ca)
             for ox in (-0.55, 0.55) for oz in (-0.12, 0.12)) - 0.05
    for lx in (-0.55, 0.55):
        px = wx + lx * ca; pz = wz + lx * sa
        g = min(gnd(scene, px, pz), gy) - 0.35
        add_world_box(scene, px - 0.07, g, pz - 0.07, px + 0.07, gy + height, pz + 0.07, "plinth_dark_de", skip_bottom=False)
    # sign box: oriented slab 1.45 wide x 0.34 deep x 1.18 tall
    obb_box(scene, wx, wz, yaw_deg, 1.46, 0.34, gy + 1.10, gy + 2.34, "RedSteelDE", skip_bottom=False)
    sign_key = scene.mat_bank.make_shop_sign_tex(text, bg_rgb=bg, fg_rgb=fg)
    # front & back PIL faces
    for sgn in (1.0, -1.0):
        # face plane normal = (0,0,±1) rotated by yaw; tangent along x rotated
        tx, tz = ca, sa
        nx, nz = -sa * sgn, ca * sgn
        ox_ = wx + nx * 0.176; oz_ = wz + nz * 0.176
        p0 = (ox_ - tx * 0.68, gy + 1.16, oz_ - tz * 0.68)
        p1 = (ox_ + tx * 0.68, gy + 1.16, oz_ + tz * 0.68)
        p2 = (ox_ + tx * 0.68, gy + 2.28, oz_ + tz * 0.68)
        p3 = (ox_ - tx * 0.68, gy + 2.28, oz_ - tz * 0.68)
        l0 = scene.to_local(*p0); l1 = scene.to_local(*p1); l2 = scene.to_local(*p2); l3 = scene.to_local(*p3)
        e1 = (l1[0] - l0[0], l1[1] - l0[1], l1[2] - l0[2])
        e2 = (l3[0] - l0[0], l3[1] - l0[1], l3[2] - l0[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fnz = e1[0] * e2[1] - e1[1] * e2[0]
        if fnx * nx + fnz * (-nz) >= 0.0:
            idxs = [scene.mesh.add_vert(*pp) for pp in (l0, l1, l2, l3)]
            uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
        else:
            idxs = [scene.mesh.add_vert(*pp) for pp in (l1, l0, l3, l2)]
            uvs = [(1, 0), (0, 0), (0, 1), (1, 1)]
        scene.mesh.add_face(idxs, sign_key, uvs=uvs)
    # small lower subtitle/opening-hours panel (dark)
    obb_box(scene, wx, wz, yaw_deg, 1.30, 0.30, gy + 0.72, gy + 1.02, "plinth_dark_de", skip_bottom=False)
    return True


def emit_retail_sign_panel(scene, fr, u0, u1, y0, y1, d, text, bg=(20, 48, 86), fg=(246, 244, 238)):
    key = scene.mat_bank.make_shop_sign_tex(text, bg_rgb=bg, fg_rgb=fg)
    emit_panel(scene, fr, u0, u1, y0, y1, d, key, uv_rect=[(0, 0), (1, 0), (1, 1), (0, 1)])
    return key


def _atlas_uv(atlas, q):
    if not atlas:
        return None
    if q == 0:
        return [(0.018, 0.982), (0.482, 0.982), (0.482, 0.518), (0.018, 0.518)]  # blue leaded glass
    if q == 1:
        return [(0.518, 0.982), (0.982, 0.982), (0.982, 0.518), (0.518, 0.518)]  # amber leaded glass
    if q == 2:
        return [(0.018, 0.482), (0.482, 0.482), (0.482, 0.018), (0.018, 0.018)]  # copper verdigris
    return [(0.518, 0.482), (0.982, 0.482), (0.982, 0.018), (0.518, 0.018)]      # warm sandstone


def emit_church_lancet(scene, fr, uc, y0, ww, wh, atlas=None, gold=False, arch=True):
    """Leaded stained-glass lancet: sandstone arch frame, blue/amber leaded atlas panes,
    stone mullion + transoms, projecting stone sill.  ~18 tris."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y1 = y0 + wh
    apex_y = y1 + ww * 0.62
    # sandstone surround frame (proud 0.035..0.10)
    emit_panel(scene, fr, u0 - 0.20, u1 + 0.20, y0 - 0.16, y1 + 0.06, 0.06, "stone_wall_de")
    # pointed sandstone hood (triangle) behind glass
    if arch:
        p0x, p0z = fr["p0"]; ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        th = [(p0x + ux * (u0 - 0.22) + nx * 0.06, y1 + 0.02, p0z + uz * (u0 - 0.22) + nz * 0.06),
              (p0x + ux * (u1 + 0.22) + nx * 0.06, y1 + 0.02, p0z + uz * (u1 + 0.22) + nz * 0.06),
              (p0x + ux * uc + nx * 0.06, apex_y + 0.18, p0z + uz * uc + nz * 0.06)]
        add_tri_ref(scene, th, "stone_wall_de", nx, 0.0, nz, uv=[(0, 0), (1.0, 0), (0.5, 0.6)])
    # glazed pane: blue leaded atlas (or amber for the chancel/choir window)
    uv_blue = _atlas_uv(atlas, 0) or [(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)]
    uv_gold = _atlas_uv(atlas, 1) or uv_blue
    mat_g = atlas if atlas else "THA7WindowAtlasDE"
    q = 1 if gold else 0
    emit_panel(scene, fr, u0, u1, y0, y1, 0.085, mat_g, uv_rect=(uv_gold if q else uv_blue))
    # pointed glass head triangle
    if arch:
        p0x, p0z = fr["p0"]; ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        tg1 = [(p0x + ux * u0 + nx * 0.085, y1 - 0.02, p0z + uz * u0 + nz * 0.085),
               (p0x + ux * u1 + nx * 0.085, y1 - 0.02, p0z + uz * u1 + nz * 0.085),
               (p0x + ux * uc + nx * 0.085, apex_y - 0.02, p0z + uz * uc + nz * 0.085)]
        uvb = (uv_gold if q else uv_blue)
        add_tri_ref(scene, tg1, mat_g, nx, 0.0, nz,
                    uv=[uvb[0], uvb[1], ((uvb[0][0] + uvb[1][0]) * 0.5, (uvb[2][1] + uvb[0][1]) * 0.5)])
    # stone mullion (center) + 2 transoms
    emit_panel(scene, fr, uc - 0.055, uc + 0.055, y0, y1 + 0.16, 0.105, "stone_wall_de")
    for ty in (y0 + wh * 0.34, y0 + wh * 0.68):
        emit_panel(scene, fr, u0, u1, ty, ty + 0.065, 0.105, "stone_wall_de")
    # projecting stone sill
    emit_panel(scene, fr, u0 - 0.26, u1 + 0.26, y0 - 0.26, y0 - 0.14, 0.16, "stone_wall_de")



def add_emmaus_nave(scene, domain, occupied, stats):
    """1952 Emmauskirche nave + chancel extension (way/163443218 main hall): whitewashed post-war hall,
    verdigris copper roof, clerestory lantern, leaded stained-glass lancets, deep recessed portal."""
    yaw = -44.6
    C0 = (974.43, -4018.69)
    U = (0.712, -0.702)
    V = (0.702, 0.712)

    def w(u, d):
        return (C0[0] + U[0] * u + V[0] * d, C0[1] + U[1] * u + V[1] * d)

    def uv_pt(x, z):
        dx, dz = x - C0[0], z - C0[1]
        return (dx * U[0] + dz * U[1], dx * V[0] + dz * V[1])

    atlas = ensure_emmaus_atlas(scene)

    # ── Main hall (nave + transept extension in the real 9-vertex OSM polygon) ──
    nave_fp = ensure_ccw(rect_local(*w(10.165, 4.155), yaw, 20.33, 8.31))
    ext_fp = ensure_ccw(rect_local(*w(4.38, 10.96), yaw, 8.76, 5.30))
    FLOOR_TARGET = 291.86

    gmin_n = _fp_gmin(scene, nave_fp)
    gmin_e = _fp_gmin(scene, ext_fp)
    bn = scene.add_building(nave_fp, floors=1, floor_h=6.50, roof="gable", roof_mat="roof_clay_weathered_de",
                            wall_mat="PlasterWhiteDE", plinth_h=max(0.85, FLOOR_TARGET - gmin_n),
                            mask=False, collider=True, name="ks069_emmauskirche_nave")
    bn.flush_faces()
    be = scene.add_building(ext_fp, floors=1, floor_h=6.50, roof="gable", roof_mat="roof_clay_weathered_de",
                            wall_mat="PlasterWhiteDE", plinth_h=max(0.85, FLOOR_TARGET - gmin_e),
                            mask=False, collider=True, name="ks069_emmauskirche_chor")
    be.flush_faces()
    for b_ in (bn, be):
        xs = [p[0] for p in b_.footprint]
        zs = [p[1] for p in b_.footprint]
        occupied.append((min(xs), max(xs), min(zs), max(zs)))
    floor_y = bn.plinth_top_y
    eave_y = bn.eave_y
    roof_h = bn.roof_h
    ridge_y = eave_y + roof_h
    # Local UV facade frames on main hall: front (d=0), nave north-east d=8.31 (u=8.76..20.33), west (u=0), east (u=20.33)
    fr_front = {"p0": w(0.0, 0.0), "ux": U[0], "uz": U[1], "nx": -V[0], "nz": -V[1], "L": 20.33}
    fr_back = {"p0": w(8.76, 8.31), "ux": U[0], "uz": U[1], "nx": V[0], "nz": V[1], "L": 20.33 - 8.76}
    fr_west = {"p0": w(0.0, 8.31), "ux": -V[0], "uz": -V[1], "nx": -U[0], "nz": -U[1], "L": 8.31}
    fr_east = {"p0": w(20.33, 0.0), "ux": V[0], "uz": V[1], "nx": U[0], "nz": U[1], "L": 8.31}
    # Extension faces: west u=0 d 8.31..13.61, back d=13.61 u 0..8.76, east u=8.76 d 8.31..13.61
    fr_ext_w = {"p0": w(0.0, 13.61), "ux": -V[0], "uz": -V[1], "nx": -U[0], "nz": -U[1], "L": 5.30}
    fr_ext_b = {"p0": w(8.76, 13.61), "ux": -U[0], "uz": -U[1], "nx": V[0], "nz": V[1], "L": 8.76}
    fr_ext_e = {"p0": w(8.76, 8.31), "ux": V[0], "uz": V[1], "nx": U[0], "nz": U[1], "L": 5.30}

    nave_bays = [5.15, 12.70, 15.40, 18.10]
    chor_bay = 5.05

    # Nave long sides: 5 blue lancets on front (d=0), 3 on back d=8.31 (u8.76..20.33)
    for k, uc in enumerate(nave_bays):
        emit_church_lancet(scene, fr_front, uc, floor_y + 1.70, 1.12, 3.80, atlas=atlas)
    for uc_loc in (1.95, 5.77, 9.62):
        emit_church_lancet(scene, fr_back, uc_loc, floor_y + 1.70, 1.12, 3.80, atlas=atlas)
    # Extension: big amber chancel window toward NW (front d=13.61 is hidden? use ext back face d=13.61) + 2 blue side lancets
    emit_church_lancet(scene, fr_ext_b, 4.38, floor_y + 1.55, 2.35, 4.25, atlas=atlas, gold=True)
    for uc_e in (1.55, 3.75):
        emit_church_lancet(scene, fr_ext_e, uc_e, floor_y + 1.70, 1.02, 3.35, atlas=atlas)
        emit_church_lancet(scene, fr_ext_w, uc_e, floor_y + 1.70, 1.02, 3.35, atlas=atlas)
    # Gable end walls: east gable two lancets; west gable one clear lancet above the SW tower
    for fr_g, bays_g in ((fr_east, (2.55, 5.75)), (fr_west, (2.10,))):
        for uc_g in bays_g:
            emit_church_lancet(scene, fr_g, uc_g, floor_y + 1.70, 1.00, 3.35, atlas=atlas)
    # Gable cross on east gable (world vector along +U)
    egx, egz = w(20.33, 4.155)
    add_world_box(scene, egx - 0.02, eave_y + 1.0, egz - 0.02, egx + 0.28, eave_y + 4.2, egz + 0.02, "CopperGreenDE", skip_bottom=False)
    add_world_box(scene, egx + 0.05, eave_y + 2.6, egz - 0.02, egx + 0.22, eave_y + 3.6, egz + 0.02, "CopperGreenDE", skip_bottom=False)

    # Nave buttresses on the front (d=0) face between bays + corner quoins
    for ub_ in (3.80, 11.55, 14.10, 16.75):
        emit_face_box(scene, fr_front, ub_ - 0.21, ub_ + 0.21, floor_y - 0.25, eave_y - 0.20, 0.0, 0.24, "stone_wall_de")

    # ── Portal: full-height recessed timber double door in projecting sandstone surround ──
    fr_p = fr_front
    uc_p = 8.55
    yp = floor_y
    # terrain-welded sandstone/aluminium portal surround seated cleanly on the level plaza edge
    _pgr = gnd(scene, *w(uc_p - 1.6, -0.55)); _pgl = gnd(scene, *w(uc_p + 1.6, -0.55)); _pbar = gnd(scene, *w(uc_p, -1.55))
    # projecting sandstone jamb piers (0.50 m proud) seated down into terrain/plaza
    emit_face_box(scene, fr_p, uc_p - 2.05, uc_p - 1.12, _pgl - 0.60, yp + 2.98, 0.0, 0.50, "stone_wall_de",)
    emit_face_box(scene, fr_p, uc_p + 1.12, uc_p + 2.05, _pgr - 0.60, yp + 2.98, 0.0, 0.50, "stone_wall_de")
    emit_face_box(scene, fr_p, uc_p - 2.18, uc_p - 1.04, yp + 2.86, yp + 3.12, 0.0, 0.60, "stone_wall_de")
    emit_face_box(scene, fr_p, uc_p + 1.04, uc_p + 2.18, yp + 2.86, yp + 3.12, 0.0, 0.60, "stone_wall_de")
    emit_face_box(scene, fr_p, uc_p - 2.18, uc_p + 2.18, yp + 3.12, yp + 3.72, 0.0, 0.56, "stone_wall_de")
    # recessed double timber door set at d=0.045 with clear 2.82 m leaf height
    ym = yp
    emit_panel(scene, fr_p, uc_p - 1.10, uc_p + 1.10, ym, ym + 2.38, 0.045, "TimberDarkDE")
    emit_panel(scene, fr_p, uc_p - 0.05, uc_p + 0.05, ym, ym + 2.38, 0.062, "plinth_dark_de")
    for uu in (uc_p - 0.78, uc_p - 0.38, uc_p + 0.38, uc_p + 0.78):
        emit_panel(scene, fr_p, uu - 0.018, uu + 0.018, ym + 0.04, ym + 2.34, 0.056, "plinth_dark_de")
    for hy in (ym + 0.60, ym + 1.68):
        emit_panel(scene, fr_p, uc_p - 1.02, uc_p - 0.14, hy, hy + 0.11, 0.070, "SlateDarkDE")
        emit_panel(scene, fr_p, uc_p + 0.14, uc_p + 1.02, hy, hy + 0.11, 0.070, "SlateDarkDE")
    # glazed leaded fanlight transom
    uv_blue = _atlas_uv(atlas, 0) or [(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)]
    emit_panel(scene, fr_p, uc_p - 1.08, uc_p + 1.08, yp + 2.38, yp + 2.86, 0.050, atlas or "THA7WindowAtlasDE", uv_rect=uv_blue)
    emit_panel(scene, fr_p, uc_p - 1.08, uc_p + 1.08, yp + 2.32, yp + 2.40, 0.060, "plinth_dark_de")
    emit_panel(scene, fr_p, uc_p - 0.03, uc_p + 0.03, yp + 2.40, yp + 2.86, 0.060, "plinth_dark_de")
    emit_panel(scene, fr_p, uc_p - 0.08, uc_p + 0.08, yp + 1.26, yp + 1.48, 0.075, "GalvSteelDE")
    # pointed sandstone gable pediment above lintel + carved stone cross
    p0x_p, p0z_p, uxp, uzp, nxp, nzp = fr_p["p0"][0], fr_p["p0"][1], fr_p["ux"], fr_p["uz"], fr_p["nx"], fr_p["nz"]
    tri = [(p0x_p + uxp * (uc_p - 1.95) + nxp * 0.52, yp + 3.70, p0z_p + uzp * (uc_p - 1.95) + nzp * 0.52),
           (p0x_p + uxp * (uc_p + 1.95) + nxp * 0.52, yp + 3.70, p0z_p + uzp * (uc_p + 1.95) + nzp * 0.52),
           (p0x_p + uxp * uc_p + nxp * 0.52, yp + 4.95, p0z_p + uzp * uc_p + nzp * 0.52)]
    add_tri_ref(scene, tri, "stone_wall_de", nxp, 0.0, nzp, uv=[(0, 0), (1.8, 0), (0.9, 0.7)])
    emit_panel(scene, fr_p, uc_p - 0.12, uc_p + 0.12, yp + 3.78, yp + 4.60, 0.56, "SlateDarkDE")
    emit_panel(scene, fr_p, uc_p - 0.42, uc_p + 0.42, yp + 4.08, yp + 4.30, 0.56, "SlateDarkDE")
    # 2 wide welded granite entrance slabs seated in the level forecourt, flush with full doorway height
    step_defs = [(0.52, 2.35, -0.07), (0.98, 2.70, -0.17)]
    for (sd_out, swp, rel) in step_defs:
        ytop = yp + rel
        # deep buried base
        g_s = [gnd(scene, *w(uc_p + du, -dd)) for du in (-swp, 0.0, swp) for dd in (sd_out - 0.50, sd_out)]
        ybot = min(g_s) - 0.55
        a0 = (p0x_p + uxp * (uc_p - swp) + nxp * sd_out, ytop, p0z_p + uzp * (uc_p - swp) + nzp * sd_out)
        a1 = (p0x_p + uxp * (uc_p + swp) + nxp * sd_out, ytop, p0z_p + uzp * (uc_p + swp) + nzp * sd_out)
        a2 = (p0x_p + uxp * (uc_p + swp) + nxp * (sd_out - 0.50), ytop, p0z_p + uzp * (uc_p + swp) + nzp * (sd_out - 0.50))
        a3 = (p0x_p + uxp * (uc_p - swp) + nxp * (sd_out - 0.50), ytop, p0z_p + uzp * (uc_p - swp) + nzp * (sd_out - 0.50))
        add_quad_ref(scene, [a0, a1, a2, a3], "granite_de", 0.0, 1.0, 0.0, uv=[(0, 0), (1.4, 0), (1.4, 0.5), (0, 0.5)])
        # front riser + side cheeks to buried depth
        add_quad_ref(scene, [a0, a1, (a1[0], ybot, a1[2]), (a0[0], ybot, a0[2])], "granite_de", nxp, 0.0, nzp)
        add_quad_ref(scene, [a3, a0, (a0[0], ybot, a0[2]), (a3[0], ybot, a3[2])], "granite_de", -uxp, 0.0, -uzp)
        add_quad_ref(scene, [a1, a2, (a2[0], ybot, a2[2]), (a1[0], ybot, a1[2])], "granite_de", uxp, 0.0, uzp)
    # ── Green-patina copper roof ridge trim, copper gutters + downpipes ──
    # ridge cap along nave ridge (u 0..20.33 at d=4.155, y=ridge_y) and extension ridge (u 8.76..u 0? ridge along V)
    n_cx, n_cz = w(10.165, 4.155)
    obb_box(scene, n_cx, n_cz, -44.6, 20.75, 0.34, ridge_y - 0.05, ridge_y + 0.16, "CopperPatinaLightDE", skip_bottom=False)
    e_cx, e_cz = w(4.38, 10.96)
    # extension ridge runs along V (yaw = -44.6+90)
    obb_box(scene, e_cx, e_cz, 45.4, 5.70, 0.30, be.eave_y + be.roof_h - 0.05, be.eave_y + be.roof_h + 0.14, "CopperPatinaLightDE", skip_bottom=False)
    # copper eaves gutters + 4 downpipes on front face (d=0)
    emit_face_box(scene, fr_front, 0.0, 20.33, eave_y - 0.24, eave_y - 0.10, 0.0, 0.20, "CopperGreenDE")
    for ud_ in (0.45, 10.0, 20.05):
        p_a = w(ud_, 0.22)
        gtop = eave_y - 0.20
        gbot = gnd(scene, p_a[0], p_a[1]) - 0.30
        add_world_cyl(scene, p_a[0], p_a[1], gbot, gtop, 0.075, "CopperGreenDE", segs=6, cap_top=False)
    # roof lantern / clerestory ridge ventilator (copper)
    obb_box(scene, *w(9.9, 4.155), -44.6, 5.6, 1.25, ridge_y - 0.25, ridge_y + 1.05, "CopperGreenDE", skip_bottom=False)
    obb_box(scene, *w(9.9, 4.155), -44.6, 6.0, 1.55, ridge_y + 1.00, ridge_y + 1.18, "CopperPatinaLightDE", skip_bottom=False)
    stats["heroes"] += 1
    return bn


def add_emmaus_tower(scene, domain, occupied, stats):
    """Emmauskirche SW bell tower at the street-facing corner (4.35 x 4.35 m, u=0.35,d=1.85):
    concrete base, whitewashed shaft, bold high-contrast clock faces, 3-bay louvered belfry,
    weathered verdigris copper pyramid spire with pale standing-seam hip ribs + copper downpipes,
    corner pinnacles, gold horn cross, full-height ground-level tower door."""
    yaw = -44.6
    C0 = (974.43, -4018.69)
    U = (0.712, -0.702)
    V = (0.702, 0.712)

    def w(u, d):
        return (C0[0] + U[0] * u + V[0] * d, C0[1] + U[1] * u + V[1] * d)

    atlas = ensure_emmaus_atlas(scene)
    floor_y = 291.86
    tw = 4.35
    tw_x, tw_z = w(0.35, 1.85)
    tw_base_g = gnd(scene, tw_x, tw_z)
    g0 = tw_base_g - 0.42
    base_y0 = tw_base_g - 2.35
    ca, sa = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    # concrete/stone base up to nave floor level, white plaster shaft
    obb_box(scene, tw_x, tw_z, yaw, tw + 0.12, tw + 0.12, base_y0, floor_y + 0.25, "ConcreteLightDE", skip_bottom=False)
    obb_box(scene, tw_x, tw_z, yaw, tw, tw, floor_y + 0.20, g0 + 4.6, "PlasterWhiteDE", skip_bottom=False)
    obb_box(scene, tw_x, tw_z, yaw, tw - 0.08, tw - 0.08, g0 + 4.6, g0 + 18.4, "PlasterWhiteDE", skip_bottom=False)
    # corner pilaster strips
    for sx in (-1, 1):
        for sz in (-1, 1):
            ox, oz = (tw * 0.5 - 0.15) * sx, (tw * 0.5 - 0.15) * sz
            obb_box(scene, tw_x + ox * ca - oz * sa, tw_z + ox * sa + oz * ca, yaw, 0.42, 0.42,
                    base_y0, g0 + 18.4, "ConcreteLightDE", skip_bottom=False)
    # string-course bands
    for sc_y, sc_w in ((g0 + 4.55, tw + 0.18), (g0 + 8.85, tw + 0.15), (g0 + 13.75, tw + 0.16), (g0 + 17.55, tw + 0.18)):
        obb_box(scene, tw_x, tw_z, yaw, sc_w, sc_w, sc_y, sc_y + 0.24, "ConcreteLightDE", skip_bottom=False)
    # 4 face frames for tower
    def tower_face(ang_deg):
        a_t = math.radians(yaw + ang_deg)
        dxo, dzo = math.cos(a_t), math.sin(a_t)
        txp, tzp = -dzo, dxo
        return {"p0": (tw_x - txp * (tw * 0.5) + dxo * (tw * 0.5), tw_z - tzp * (tw * 0.5) + dzo * (tw * 0.5)),
                "ux": txp, "uz": tzp, "nx": dxo, "nz": dzo, "L": tw}
    tfaces = [tower_face(a_) for a_ in (0.0, 90.0, 180.0, 270.0)]
    # lower tower lancets (blue leaded) + stone silt windows
    for afr in tfaces:
        emit_church_lancet(scene, afr, tw * 0.5, g0 + 5.45, 0.72, 2.40, atlas=atlas, arch=False)
        emit_panel(scene, afr, tw * 0.5 - 0.11, tw * 0.5 + 0.11, g0 + 9.25, g0 + 10.05, 0.035, "SlateDarkDE")
        emit_panel(scene, afr, tw * 0.5 - 0.09, tw * 0.5 + 0.09, g0 + 1.85, g0 + 3.55, 0.035, "SlateDarkDE")
    # Belfry: tall central louver bay + flanking louver bays on all 4 faces
    for afr in tfaces:
        emit_face_box(scene, afr, 1.05, tw - 1.05, g0 + 13.95, g0 + 17.42, 0.0, 0.06, "ConcreteLightDE")
        lu0, lu1 = tw * 0.5 - 0.55, tw * 0.5 + 0.55
        ly0, ly1 = g0 + 14.15, g0 + 17.25
        emit_panel(scene, afr, lu0, lu1, ly0, ly1, 0.085, "SlateDarkDE")
        for sy in np.linspace(ly0 + 0.22, ly1 - 0.22, 9):
            emit_panel(scene, afr, lu0, lu1, sy, sy + 0.13, 0.115, "TimberDarkDE")
        emit_panel(scene, afr, tw * 0.5 - 0.035, tw * 0.5 + 0.035, ly0, ly1, 0.125, "ConcreteLightDE")
        for (fu0, fu1) in ((0.72, 1.22), (tw - 1.22, tw - 0.72)):
            emit_panel(scene, afr, fu0, fu1, g0 + 14.15, g0 + 16.00, 0.085, "SlateDarkDE")
            for sy in np.linspace(g0 + 14.35, g0 + 15.85, 5):
                emit_panel(scene, afr, fu0, fu1, sy, sy + 0.11, 0.115, "TimberDarkDE")
    # Bold high-contrast clock faces at g0+11.35: sandstone ring, white dial, dark bezel, hands, gold hub
    cy_c = g0 + 11.35
    for afr in tfaces:
        p0x, p0z = afr["p0"]; ux, uz, nx, nz = afr["ux"], afr["uz"], afr["nx"], afr["nz"]
        ccx, ccz = p0x + ux * (tw * 0.5) + nx * 0.02, p0z + uz * (tw * 0.5) + nz * 0.02

        def disc(rad, off_d, mat, nseg=20):
            c_loc = scene.to_local(ccx + nx * off_d, cy_c, ccz + nz * off_d)
            c_idx = scene.mesh.add_vert(*c_loc)
            ring = []
            for k in range(nseg):
                ang = math.tau * k / nseg
                pu = math.cos(ang) * rad
                py = math.sin(ang) * rad
                px = ccx + ux * pu + nx * off_d
                pz = ccz + uz * pu + nz * off_d
                ring.append(scene.to_local(px, cy_c + py, pz))
            for k in range(nseg):
                a0 = ring[k]; a1 = ring[(k + 1) % nseg]
                e1 = (a0[0] - c_loc[0], a0[1] - c_loc[1], a0[2] - c_loc[2])
                e2 = (a1[0] - c_loc[0], a1[1] - c_loc[1], a1[2] - c_loc[2])
                fnx = e1[1] * e2[2] - e1[2] * e2[1]
                fnz = e1[0] * e2[1] - e1[1] * e2[0]
                if fnx * nx + fnz * (-nz) >= 0.0:
                    tri = (c_idx, scene.mesh.add_vert(*a0), scene.mesh.add_vert(*a1))
                else:
                    tri = (c_idx, scene.mesh.add_vert(*a1), scene.mesh.add_vert(*a0))
                scene.mesh.add_face(tri, mat, uvs=[(0.5, 0.5), (1, 0.5), (0.5, 1)])

        disc(1.02, 0.055, "stone_wall_de")
        disc(0.86, 0.085, "PlasterWhiteDE")
        disc(0.79, 0.095, "SlateDarkDE")
        disc(0.72, 0.105, "PlasterWhiteDE")
        # dark hour/hour markers (4 ticks at 12/3/6/9)
        for ang_m in (0, 90, 180, 270):
            ar = math.radians(ang_m)
            mu = math.sin(ar) * 0.58; my = math.cos(ar) * 0.58
            mx = ccx + ux * mu + nx * 0.118; mz = ccz + uz * mu + nz * 0.118
            for du_, dv_ in ((0.045, 0.09), (0.09, 0.045)):
                p0 = (mx - ux * du_ - nx * 0.0, cy_c + my - dv_, mz - uz * du_)
                p1 = (mx + ux * du_, cy_c + my - dv_, mz + uz * du_)
                p2 = (mx + ux * du_, cy_c + my + dv_, mz + uz * du_)
                p3 = (mx - ux * du_, cy_c + my + dv_, mz - uz * du_)
                add_quad_ref(scene, [p0, p1, p2, p3], "SlateDarkDE", nx, 0.0, nz)
        # hands: thick dark blades
        for ang_deg, length, hw_ in ((-58.0, 0.54, 0.085), (32.0, 0.64, 0.060)):
            ar = math.radians(ang_deg)
            hu = math.sin(ar) * length; hy_ = math.cos(ar) * length
            p_0 = (ccx + nx * 0.125 - ux * hw_, cy_c, ccz + nz * 0.125 - uz * hw_)
            p_1 = (ccx + nx * 0.125 + ux * hu - ux * 0.025, cy_c + hy_, ccz + nz * 0.125 + uz * hu - uz * 0.025)
            p_2 = (ccx + nx * 0.125 + ux * hu + ux * 0.025, cy_c + hy_, ccz + nz * 0.125 + uz * hu + uz * 0.025)
            p_3 = (ccx + nx * 0.125 + ux * hw_, cy_c, ccz + nz * 0.125 + uz * hw_)
            add_quad_ref(scene, [p_0, p_1, p_2, p_3], "SlateDarkDE", nx, 0.0, nz)
        disc(0.115, 0.14, "GoldCrossDE", nseg=10)
    # Eaves cornice & weathered copper pyramid spire with pale standing-seam hip ribs
    obb_box(scene, tw_x, tw_z, yaw, tw + 0.46, tw + 0.46, g0 + 18.34, g0 + 18.62, "ConcreteLightDE", skip_bottom=False)
    obb_box(scene, tw_x, tw_z, yaw, tw + 0.72, tw + 0.72, g0 + 18.52, g0 + 18.84, "CopperPatinaLightDE", skip_bottom=False)
    spire_top = g0 + 25.75
    hw_s = (tw + 0.36) * 0.5
    corners = [(tw_x + ox * hw_s * ca - oz * hw_s * sa, tw_z + ox * hw_s * sa + oz * hw_s * ca)
               for ox, oz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    if poly_signed_area(corners) < 0:
        corners = [corners[3], corners[2], corners[1], corners[0]]
    y_e = g0 + 18.84
    apex = (tw_x, spire_top, tw_z)
    for i in range(4):
        p0 = (corners[i][0], y_e, corners[i][1])
        p1 = (corners[(i + 1) % 4][0], y_e, corners[(i + 1) % 4][1])
        midx = (p0[0] + p1[0]) * 0.5 - tw_x
        midz = (p0[2] + p1[2]) * 0.5 - tw_z
        if atlas:
            # bottom-left copper quartile with fresh verdigris standing-seam streaks
            add_tri_ref(scene, [p0, p1, apex], atlas, midx, 0.35, midz, uv=[(0.03, 0.46), (0.47, 0.46), (0.25, 0.04)])
        else:
            add_tri_ref(scene, [p0, p1, apex], "CopperRoofDE", midx, 0.35, midz, uv=[(0, 0), (1.4, 0), (0.7, 2.4)])
        # pale standing-seam hip ribs
        a_h = scene.to_local(corners[i][0], y_e, corners[i][1])
        b_h = scene.to_local(apex[0], apex[1], apex[2])
        dx_h, dy_h, dz_h = b_h[0] - a_h[0], b_h[1] - a_h[1], b_h[2] - a_h[2]
        Lh = math.sqrt(dx_h * dx_h + dy_h * dy_h + dz_h * dz_h) or 1.0
        for wd, hh_off in ((0.095, 0.045), (0.045, 0.10)):
            for sgn_ in (1.0, -1.0):
                ox1 = -dz_h / Lh * wd * sgn_
                oz1 = dx_h / Lh * wd * sgn_
                q = [(a_h[0] - ox1, a_h[1] + hh_off, a_h[2] - oz1), (b_h[0] - ox1, b_h[1] + hh_off, b_h[2] - oz1),
                     (b_h[0] + ox1, b_h[1] + hh_off, b_h[2] + oz1), (a_h[0] + ox1, a_h[1] + hh_off, a_h[2] + oz1)]
                q2 = [(pp[0], pp[1] + 0.05, pp[2]) for pp in q]
                scene.mesh.add_face([scene.mesh.add_vert(*pp) for pp in q], "CopperPatinaLightDE", uvs=[(0, 0), (0, 4), (0.12, 4), (0.12, 0)])
                scene.mesh.add_face([scene.mesh.add_vert(*pp) for pp in q2], "CopperPatinaLightDE", uvs=[(0, 0), (0, 4), (0.12, 4), (0.12, 0)])
        # horizontal copper seam band 1/3 up the spire
        t1 = 0.36
        for sp_a, sp_b in ((p0, p1),):
            mx_ = (sp_a[0] + sp_b[0]) * 0.5; mz_ = (sp_a[2] + sp_b[2]) * 0.5
            q = [(sp_a[0] * (1 - t1) + apex[0] * t1, y_e * (1 - t1) + spire_top * t1 + 0.03, sp_a[2] * (1 - t1) + apex[2] * t1),
                 (sp_b[0] * (1 - t1) + apex[0] * t1, y_e * (1 - t1) + spire_top * t1 + 0.03, sp_b[2] * (1 - t1) + apex[2] * t1),
                 (sp_b[0] * (1 - t1) + apex[0] * t1, y_e * (1 - t1) + spire_top * t1 + 0.16, sp_b[2] * (1 - t1) + apex[2] * t1),
                 (sp_a[0] * (1 - t1) + apex[0] * t1, y_e * (1 - t1) + spire_top * t1 + 0.16, sp_a[2] * (1 - t1) + apex[2] * t1)]
            add_quad_ref(scene, q, "CopperPatinaLightDE", midx, 0.35, midz)
    # 4 stone corner pinnacles at spire base
    for ox, oz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        px_ = tw_x + ox * (tw * 0.5 + 0.15) * ca - oz * (tw * 0.5 + 0.15) * sa
        pz_ = tw_z + ox * (tw * 0.5 + 0.15) * sa + oz * (tw * 0.5 + 0.15) * ca
        obb_box(scene, px_, pz_, yaw, 0.36, 0.36, g0 + 18.75, g0 + 19.75, "stone_wall_de", skip_bottom=False)
        add_world_cyl(scene, px_, pz_, g0 + 19.75, g0 + 20.25, 0.12, "CopperGreenDE", segs=8, cap_top=True)
    # Gold horn cross on spire apex
    add_world_box(scene, tw_x - 0.085, spire_top - 0.25, tw_z - 0.085, tw_x + 0.085, spire_top + 2.70, tw_z + 0.085, "GoldCrossDE", skip_bottom=False)
    add_world_box(scene, tw_x - 0.55, spire_top + 1.45, tw_z - 0.085, tw_x + 0.55, spire_top + 1.67, tw_z + 0.085, "GoldCrossDE", skip_bottom=False)
    # 4 copper corner downpipes (buried into base / terrain)
    for sx in (-1, 1):
        for sz in (-1, 1):
            ox, oz = (tw * 0.5 + 0.075) * sx, (tw * 0.5 + 0.075) * sz
            px_ = tw_x + ox * ca - oz * sa
            pz_ = tw_z + ox * sa + oz * ca
            gb_ = min(gnd(scene, px_, pz_), floor_y) - 0.40
            add_world_cyl(scene, px_, pz_, gb_, g0 + 18.25, 0.058, "CopperGreenDE", segs=6, cap_top=False)
    # Tower entrance door on front/NW face at ground level (full height, terrain-derived threshold)
    front_fr = None
    for afr in tfaces:
        if afr["nx"] * (-V[0]) + afr["nz"] * (-V[1]) > 0.5:
            front_fr = afr
            break
    if front_fr is not None:
        afr = front_fr
        p0x, p0z = afr["p0"]; ux, uz, nx, nz = afr["ux"], afr["uz"], afr["nx"], afr["nz"]
        g_l = gnd(scene, p0x + ux * (tw * 0.5 - 0.75) + nx * 0.10, p0z + uz * (tw * 0.5 - 0.75) + nz * 0.10)
        g_r = gnd(scene, p0x + ux * (tw * 0.5 + 0.75) + nx * 0.10, p0z + uz * (tw * 0.5 + 0.75) + nz * 0.10)
        g_c = gnd(scene, p0x + ux * (tw * 0.5) + nx * 0.10, p0z + uz * (tw * 0.5) + nz * 0.10)
        door_y = max(g_l, g_r, g_c) + 0.04
        # projecting sandstone surround seated below ground
        emit_face_box(scene, afr, tw * 0.5 - 0.68, tw * 0.5 + 0.68, door_y - 0.65, door_y + 2.24, 0.0, 0.16, "stone_wall_de")
        emit_panel(scene, afr, tw * 0.5 - 0.54, tw * 0.5 + 0.54, door_y, door_y + 2.08, 0.175, "TimberDarkDE")
        emit_panel(scene, afr, tw * 0.5 - 0.035, tw * 0.5 + 0.035, door_y, door_y + 2.08, 0.19, "plinth_dark_de")
        emit_panel(scene, afr, tw * 0.5 - 0.06, tw * 0.5 - 0.015, door_y + 0.88, door_y + 1.06, 0.20, "GalvSteelDE")
        # stone step slab outside door seated in terrain
        st_top = door_y - 0.05
        st_bot = min(g_l, g_r, g_c) - 0.55
        sp0 = (p0x + ux * (tw * 0.5 - 0.95) + nx * 0.16, st_top, p0z + uz * (tw * 0.5 - 0.95) + nz * 0.16)
        sp1 = (p0x + ux * (tw * 0.5 + 0.95) + nx * 0.16, st_top, p0z + uz * (tw * 0.5 + 0.95) + nz * 0.16)
        sp2 = (p0x + ux * (tw * 0.5 + 0.95) + nx * 0.86, st_top, p0z + uz * (tw * 0.5 + 0.95) + nz * 0.86)
        sp3 = (p0x + ux * (tw * 0.5 - 0.95) + nx * 0.86, st_top, p0z + uz * (tw * 0.5 - 0.95) + nz * 0.86)
        add_quad_ref(scene, [sp0, sp1, sp2, sp3], "granite_de", 0.0, 1.0, 0.0)
        add_quad_ref(scene, [sp2, sp3, (sp3[0], st_bot, sp3[2]), (sp2[0], st_bot, sp2[2])], "granite_de", nx, 0.0, nz)
        add_quad_ref(scene, [sp3, sp0, (sp0[0], st_bot, sp0[2]), (sp3[0], st_bot, sp3[2])], "granite_de", ux, 0.0, uz)
        # low copper wall lamp above doorway
        emit_panel(scene, afr, tw * 0.5 - 0.18, tw * 0.5 + 0.18, door_y + 2.38, door_y + 2.66, 0.09, "CopperGreenDE")

    try:
        scene.register_collision_box("ks069_emmaus_tower", "tower", tw_x, tw_z, tw, tw, yaw, g0, 28.6)
    except Exception:
        pass
    xs_ = [tw_x - 2.4, tw_x + 2.4]
    zs_ = [tw_z - 2.4, tw_z + 2.4]
    occupied.append((min(xs_), max(xs_), min(zs_), max(zs_)))
    stats["heroes"] += 1
    return None


def add_emmaus_pfarrhaus(scene, domain, occupied, stats):
    """Pfarrhaus / Gemeindehaus (way/1047508544): 1-storey warm sandstone gable-roof parish building
    enclosing the north-east side of the level Emmauskirche plaza (real 5-vertex OSM footprint)."""
    U = (0.712, -0.702)
    V = (0.702, 0.712)
    pf_poly = [(982.87, -4007.9), (984.01, -4009.02), (990.23, -4015.15), (999.58, -4005.72), (992.22, -3998.46)]
    pf_fp = safe_footprint(scene, pf_poly, min_area=60.0, pad=0.55) or ensure_ccw(pf_poly)
    bpf = scene.add_building(pf_fp, floors=1, floor_h=3.55, roof="gable", roof_mat="roof_clay_weathered_de",
                             wall_mat="brick_sand_de", plinth_h=0.72, mask=False, collider=True,
                             name="ks069_emmaus_pfarrhaus")
    bpf.flush_faces()
    xs = [p[0] for p in bpf.footprint]; zs = [p[1] for p in bpf.footprint]
    occupied.append((min(xs), max(xs), min(zs), max(zs)))
    # windows on all 4 faces (2-3 bays, white frames + sills)
    for ei in range(len(bpf.footprint)):
        fr = bpf.faces[str(ei)]
        Ln = fr["L"]
        if Ln < 3.0:
            continue
        nb = max(2, int((Ln - 2.0) / 3.1))
        usable = Ln - 2.2
        for k in range(nb):
            uc = 1.1 + usable * (k + 0.5) / nb
            emit_window_compact(scene, fr, uc, bpf.plinth_top_y + 1.0, 1.35, 1.55, "WhiteFrameDE", mullion=False, with_sill=True)
    # gable-end attic windows on the two short ends
    lens_pf = [math.hypot(bpf.footprint[(i + 1) % 4][0] - bpf.footprint[i][0],
                          bpf.footprint[(i + 1) % 4][1] - bpf.footprint[i][1]) for i in range(len(bpf.footprint))]
    long_i = max(range(len(lens_pf)), key=lambda i: lens_pf[i])
    for ei_g in range(len(bpf.footprint)):
        if ei_g in (long_i, (long_i + 2) % 4):
            continue
        fr = bpf.faces[str(ei_g)]
        if fr["L"] >= 4.5:
            emit_window_compact(scene, fr, fr["L"] * 0.5, bpf.eave_y + 0.45, 0.85, min(1.0, bpf.roof_h * 0.36), "WhiteFrameDE")
    # glazed community entrance + timber canopy on the plaza-facing long side
    fr_pf = bpf.faces[str(long_i)]
    for ei in range(len(bpf.footprint)):
        f_ = bpf.faces[str(ei)]
        if (f_["nx"] * (-V[0]) + f_["nz"] * (-V[1]) > 0.35 or f_["nx"] * (-U[0]) + f_["nz"] * (-U[1]) > 0.35) and f_["L"] >= 6.0:
            fr_pf = f_
            break
    uc_pf = fr_pf["L"] * 0.5
    emit_face_box(scene, fr_pf, uc_pf - 1.35, uc_pf + 1.35, bpf.plinth_top_y - 0.4, bpf.plinth_top_y + 2.42, 0.0, 0.16, "ConcreteLightDE")
    emit_panel(scene, fr_pf, uc_pf - 0.95, uc_pf + 0.95, bpf.plinth_top_y + 0.08, bpf.plinth_top_y + 2.28, 0.175, "THA7WindowAtlasDE",
               uv_rect=[(0.55, 0.05), (0.95, 0.05), (0.95, 0.95), (0.55, 0.95)])
    emit_panel(scene, fr_pf, uc_pf - 0.04, uc_pf + 0.04, bpf.plinth_top_y + 0.08, bpf.plinth_top_y + 2.28, 0.19, "DarkMetalFrameDE")
    y_cpn = bpf.plinth_top_y + 2.62
    emit_face_box(scene, fr_pf, uc_pf - 1.75, uc_pf + 1.75, y_cpn, y_cpn + 0.18, 0.0, 1.15, "TimberDarkDE")
    # copper gutter + downpipes on entrance face
    emit_face_box(scene, fr_pf, 0.0, fr_pf["L"], bpf.eave_y - 0.20, bpf.eave_y - 0.08, 0.0, 0.16, "CopperGreenDE")
    for ux_ in (0.4, fr_pf["L"] - 0.4):
        pa = (fr_pf["p0"][0] + fr_pf["ux"] * ux_ + fr_pf["nx"] * 0.16, 0.0, fr_pf["p0"][1] + fr_pf["uz"] * ux_ + fr_pf["nz"] * 0.16)
        add_world_cyl(scene, pa[0], pa[2], gnd(scene, pa[0], pa[2]) - 0.30, bpf.eave_y - 0.15, 0.065, "CopperGreenDE", segs=6, cap_top=False)
    # ridge chimney + slate cap along ridge
    pfc = poly_centroid(bpf.footprint)
    add_world_box(scene, pfc[0] - 0.30, bpf.eave_y + bpf.roof_h - 0.9, pfc[1] - 0.30,
                  pfc[0] + 0.30, bpf.eave_y + bpf.roof_h + 0.95, pfc[1] + 0.30, "plaster_warm_de", skip_bottom=False)
    add_world_box(scene, pfc[0] - 0.37, bpf.eave_y + bpf.roof_h + 0.95, pfc[1] - 0.37,
                  pfc[0] + 0.37, bpf.eave_y + bpf.roof_h + 1.06, pfc[1] + 0.37, "SlateDarkDE", skip_bottom=False)
    stats["heroes"] += 1
    return bpf


def add_emmaus_hall(scene, domain, occupied, stats):
    """Community hall (way/1047508545): 2-storey flat-roof wing with entrance + ribbon windows."""
    cx, cz = 999.8, -4041.9
    yaw = 145.1
    L, W = 25.0, 12.7
    fp0 = rect_local(cx, cz, yaw, L, W)
    fp = safe_footprint(scene, fp0, min_area=60.0, pad=0.85) or ensure_ccw(fp0)
    b = scene.add_building(fp, floors=2, floor_h=3.05, roof="flat", roof_mat="roof_slate_de",
                           wall_mat="plaster_cream_de", plinth_h=0.7, mask=False, collider=True,
                           name="ks069_emmaus_haus")
    b.flush_faces()
    xs = [p[0] for p in fp]
    zs = [p[1] for p in fp]
    occupied.append((min(xs), max(xs), min(zs), max(zs)))
    # Ribbon-ish window pairs on all 4 faces, 2 floors; big entrance door on NW face
    for ei in range(4):
        fr = b.faces[str(ei)]
        Ln = fr["L"]
        if Ln < 4.0:
            continue
        n_bays = 4 if Ln > 16 else 2
        usable = Ln - 2.4
        ww = 1.25
        for fl in range(2):
            wy0 = b.plinth_top_y + fl * 3.05 + 0.95
            if wy0 + 1.45 > b.eave_y - 0.3:
                wy0 = b.eave_y - 0.3 - 1.45
            for k in range(n_bays):
                uc = 1.2 + usable * (k + 0.5) / n_bays
                emit_window(scene, fr, uc, wy0, ww, 1.45, "WhiteFrameDE")
    # Entrance on face toward church (north-west): locate by normal
    ent_e = 0
    for ei in range(4):
        fr = b.faces[str(ei)]
        if fr["nx"] * (-0.5) + fr["nz"] * (-0.85) > 0.6:
            ent_e = ei
    fr = b.faces[str(ent_e)]
    uc = fr["L"] * 0.5
    emit_face_box(scene, fr, uc - 1.5, uc + 1.5, b.plinth_top_y, b.plinth_top_y + 2.65, 0.0, 0.14, "ConcreteLightDE")
    emit_panel(scene, fr, uc - 0.9, uc + 0.9, b.plinth_top_y + 0.1, b.plinth_top_y + 2.35, 0.16, "TimberDarkDE")
    # Canopy over door (thin grounded slab attached at 3.0 m)
    y_can = b.plinth_top_y + 2.9
    p0w = (fr["p0"][0] + fr["ux"] * (uc - 1.9), fr["p0"][1] + fr["uz"] * (uc - 1.9))
    p1w = (fr["p0"][0] + fr["ux"] * (uc + 1.9), fr["p0"][1] + fr["uz"] * (uc + 1.9))
    # canopy 4 top/bottom + supports (two posts buried to ground for no levitation)
    ox, oz = fr["nx"] * 1.15, fr["nz"] * 1.15
    q0 = (p0w[0], y_can + 0.14, p0w[1])
    q1 = (p1w[0], y_can + 0.14, p1w[1])
    r0 = (p1w[0] + ox, y_can + 0.14, p1w[1] + oz)
    r1 = (p0w[0] + ox, y_can + 0.14, p0w[1] + oz)
    # top face (up)
    la = scene.to_local(*q0); lb = scene.to_local(*q1); lc = scene.to_local(*r0); ld = scene.to_local(*r1)
    e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
    e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
    if e1[0] * e2[1] - e1[1] * e2[0] < 0:
        la, lb, lc, ld = ld, lc, lb, la
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (la, lb, lc, ld)], "ConcreteLightDE")
    # bottom face
    q0b = (q0[0], y_can, q0[2]); q1b = (q1[0], y_can, q1[2]); r0b = (r0[0], y_can, r0[2]); r1b = (r1[0], y_can, r1[2])
    la = scene.to_local(*q0b); lb = scene.to_local(*q1b); lc = scene.to_local(*r0b); ld = scene.to_local(*r1b)
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (ld, lc, lb, la)], "ConcreteLightDE")
    # posts at outer corners (buried to ground)
    for (ppx, ppz) in ((r1[0] - ox * 0.1, r1[2] - oz * 0.1), (r0[0] - ox * 0.1, r0[2] - oz * 0.1)):
        gg = gnd(scene, ppx, ppz)
        add_world_box(scene, ppx - 0.07, gg - 0.5, ppz - 0.07, ppx + 0.07, y_can, ppz + 0.07, "GalvSteelDE", skip_bottom=False)
    stats["heroes"] += 1
    return b


def add_nahkauf(scene, domain, occupied, stats):
    """Nahkauf village supermarket: 2-storey flat roof, big glazing, red fascia signs, rooftop HVAC."""
    cx, cz = 938.3, -4052.2
    yaw = -60.6
    L, W = 22.8, 13.0
    fp0 = rect_local(cx, cz, yaw, L, W)
    fp = safe_footprint(scene, fp0, min_area=60.0, pad=0.85) or ensure_ccw(fp0)
    b = scene.add_building(fp, floors=2, floor_h=3.05, roof="flat", roof_mat="roof_slate_de",
                           wall_mat="PlasterWhiteDE", plinth_h=0.55, mask=False, collider=True,
                           name="ks069_nahkauf")
    b.flush_faces()
    xs = [p[0] for p in fp]
    zs = [p[1] for p in fp]
    occupied.append((min(xs), max(xs), min(zs), max(zs)))
    # Red fascia sign on the two faces facing the parking/street (E/SE and NE/SW)
    sign_key = scene.mat_bank.make_shop_sign_tex("NAHKAUF", bg_rgb=(214, 28, 24), fg_rgb=(255, 255, 255))
    rng = random.Random(69)
    for ei in range(4):
        fr = b.faces[str(ei)]
        Ln = fr["L"]
        if Ln < 3.0:
            continue
        # Ground floor shopfront glazing (large panes, dark frames) on all 4 faces
        n_panes = max(2, int((Ln - 2.0) / 2.3))
        u_off = 1.0
        usable = Ln - 2.0 * u_off
        pane_w = usable / n_panes
        y_g0 = b.plinth_top_y
        y_g1 = b.plinth_top_y + 2.45
        for k in range(n_panes):
            u0p = u_off + k * pane_w + 0.19
            u1p = u_off + (k + 1) * pane_w - 0.19
            emit_panel(scene, fr, u0p, u1p, y_g0 + 0.28, y_g1, 0.035, "THA7WindowAtlasDE",
                       uv_rect=[(0.55, 0.05), (0.95, 0.05), (0.95, 0.95), (0.55, 0.95)])
        # dark base strip + header beam (proud thin boxes)
        emit_panel(scene, fr, u_off, Ln - u_off, y_g0, y_g0 + 0.28, 0.05, "plinth_dark_de")
        # Upper floor ribbon windows
        y_up0 = b.plinth_top_y + 3.05 + 1.05
        emit_panel(scene, fr, u_off, Ln - u_off, y_up0, y_up0 + 1.25, 0.035, "THA7WindowAtlasDE",
                   uv_rect=[(0.05, 0.05), (0.95, 0.05), (0.95, 0.45), (0.05, 0.45)])
        # vertical mullions on upper ribbon
        nm = max(2, int((Ln - 2.0 * u_off) / 2.6))
        for k in range(nm + 1):
            um = u_off + (Ln - 2.0 * u_off) * k / nm
            emit_panel(scene, fr, um - 0.05, um + 0.05, y_up0, y_up0 + 1.25, 0.055, "plinth_dark_de")
        # Fascia sign band above ground glazing / under upper ribbon
        y_f0, y_f1 = b.plinth_top_y + 2.55, b.plinth_top_y + 3.02
        emit_panel(scene, fr, u_off + 0.3, Ln - u_off - 0.3, y_f0, y_f1, 0.09, "plinth_dark_de")
        emit_panel(scene, fr, u_off + 0.35, Ln - u_off - 0.35, y_f0 + 0.03, y_f1 - 0.03, 0.13, sign_key,
                   uv_rect=[(0, 0), (1, 0), (1, 1), (0, 1)])
    # Roof parapet already; add 2 detailed rooftop HVAC units + ductwork + vents on deck
    y_deck = b.eave_y + 0.12
    for (ox, oz) in ((-3.8, -1.4), (3.6, 1.6)):
        px, pz = cx + ox, cz + oz
        add_world_box(scene, px - 1.45, y_deck - 0.05, pz - 1.05, px + 1.45, y_deck + 1.15, pz + 1.05, "ConcreteLightDE")
        add_world_box(scene, px - 1.10, y_deck + 1.13, pz - 0.72, px + 1.10, y_deck + 1.19, pz + 0.72, "plinth_dark_de")
        # louver grille stripes on front/back
        for gy_off in (0.35, 0.65, 0.95):
            add_world_box(scene, px - 1.46, y_deck + gy_off, pz - 0.85, px + 1.46, y_deck + gy_off + 0.14, pz + 0.85, "SlateDarkDE")
        # rooftop fan cylinder
        add_world_cyl(scene, px - 0.75, pz, y_deck + 1.18, y_deck + 1.42, 0.42, "plinth_dark_de", segs=8, cap_top=True)
        add_world_cyl(scene, px + 0.75, pz, y_deck + 1.18, y_deck + 1.42, 0.42, "plinth_dark_de", segs=8, cap_top=True)
    # duct run linking units across roof
    add_world_box(scene, cx - 2.35, y_deck + 0.05, cz - 0.30, cx + 2.15, y_deck + 0.62, cz + 0.30, "GalvSteelDE")
    # Metal entrance canopy + glass sliding entrance doors on the NE/street face (normal toward street)
    ent_e = 0
    for ei in range(4):
        fr = b.faces[str(ei)]
        if fr["L"] > 15.0 and fr["nx"] * (-0.5) + fr["nz"] * (-0.85) > 0.35:
            ent_e = ei
            break
    fr_e = b.faces[str(ent_e)]
    uc_e = fr_e["L"] * 0.52
    y_can = b.plinth_top_y + 2.62
    ox_e, oz_e = fr_e["nx"] * 1.35, fr_e["nz"] * 1.35
    pa = (fr_e["p0"][0] + fr_e["ux"] * (uc_e - 1.85), fr_e["p0"][1] + fr_e["uz"] * (uc_e - 1.85))
    pb = (fr_e["p0"][0] + fr_e["ux"] * (uc_e + 1.85), fr_e["p0"][1] + fr_e["uz"] * (uc_e + 1.85))
    # canopy top & bottom faces
    for y_c, up_flag in ((y_can + 0.16, True), (y_can, False)):
        pts_c = [(pa[0], y_c, pa[1]), (pb[0], y_c, pb[1]),
                 (pb[0] + ox_e, y_c, pb[1] + oz_e), (pa[0] + ox_e, y_c, pa[1] + oz_e)]
        lc = [scene.to_local(*pp) for pp in pts_c]
        e1 = (lc[1][0] - lc[0][0], lc[1][1] - lc[0][1], lc[1][2] - lc[0][2])
        e2 = (lc[3][0] - lc[0][0], lc[3][1] - lc[0][1], lc[3][2] - lc[0][2])
        up_ok = (e1[0] * e2[1] - e1[1] * e2[0]) >= 0.0
        if up_ok != up_flag:
            lc = [lc[0], lc[3], lc[2], lc[1]]
        scene.mesh.add_face([scene.mesh.add_vert(*pp) for pp in lc], "ConcreteLightDE", uvs=[(0, 0), (1.5, 0), (1.5, 1.0), (0, 1.0)])
    # canopy outer fascia strip
    emit_panel(scene, fr_e, uc_e - 1.85, uc_e + 1.85, y_can + 0.04, y_can + 0.24, 1.36, "plinth_dark_de")
    # entrance glass double doors + transom
    emit_panel(scene, fr_e, uc_e - 1.15, uc_e + 1.15, b.plinth_top_y, b.plinth_top_y + 2.45, 0.16, "THA7WindowAtlasDE",
               uv_rect=[(0.55, 0.05), (0.95, 0.05), (0.95, 0.95), (0.55, 0.95)])
    emit_panel(scene, fr_e, uc_e - 0.04, uc_e + 0.04, b.plinth_top_y, b.plinth_top_y + 2.45, 0.18, "DarkMetalFrameDE")
    emit_panel(scene, fr_e, uc_e - 1.25, uc_e + 1.25, b.plinth_top_y + 2.45, b.plinth_top_y + 2.56, 0.17, "DarkMetalFrameDE")
    # Cycle 3: entrance sign panel over canopy + opening hours strip beside doors
    emit_retail_sign_panel(scene, fr_e, uc_e - 1.55, uc_e + 1.55, y_can + 0.28, y_can + 0.68, 0.12, "NAHKAUF",
                           bg=(214, 28, 24), fg=(255, 255, 255))
    emit_panel(scene, fr_e, uc_e - 1.85, uc_e - 1.70, b.plinth_top_y + 0.95, b.plinth_top_y + 2.15, 0.115, "plinth_dark_de")
    emit_panel(scene, fr_e, uc_e + 1.70, uc_e + 1.85, b.plinth_top_y + 0.95, b.plinth_top_y + 2.15, 0.115, "plinth_dark_de")
    # third rooftop unit + fresh-air intake box
    y_dk = b.eave_y + 0.12
    add_world_box(scene, cx + 0.3, y_dk - 0.05, cz + 4.0, cx + 2.0, y_dk + 0.72, cz + 5.2, "ConcreteLightDE")
    add_world_box(scene, cx - 2.0, y_dk - 0.05, cz - 4.2, cx - 0.2, y_dk + 0.62, cz - 3.1, "GalvSteelDE")
    stats["heroes"] += 1
    return b


def add_bismarckturm(scene, domain, occupied, stats):
    """Bismarckturm on west ridge (434 m): stepped basalt-sandstone terrace, tapering square shaft
    with reduced texture tiling, wide-opening open-pier gallery with 4 pinnacles, brazier bowl,
    irregular stone approach steps + galvanized handrail, bronze dedication plaque, interpretive panel."""
    cx, cz = 403.3, -4161.5
    yaw = 82.3
    g0 = gnd(scene, cx, cz)
    # Stepped rounded lookout terrace slab (buried deep skirt under ridge)
    add_world_cyl(scene, cx, cz, g0 - 1.8, g0 + 0.16, 7.2, "stone_wall_de", segs=16, cap_top=True)
    add_world_cyl(scene, cx, cz, g0 + 0.16, g0 + 0.23, 6.65, "granite_de", segs=16, cap_top=True)
    # Low octagonal bench/seat ring segments around terrace rim (granite, partial arcs so approach stays open)
    for ang_deg in (10, 55, 100, 190, 235, 280, 325):
        ar = math.radians(ang_deg)
        bx = cx + math.cos(ar) * 5.95; bz = cz + math.sin(ar) * 5.95
        obb_box(scene, bx, bz, ang_deg + 90.0, 1.85, 0.48, g0 + 0.23, g0 + 0.70, "granite_de", skip_bottom=False)
    # Stepped stone base (grounded below terrain; texture scaled 0.62x so ashlar blocks stay large/crisp)
    obb_box(scene, cx, cz, yaw, 7.3, 7.3, g0 - 2.0, g0 + 1.22, "stone_wall_de", skip_bottom=False, uv_scale=0.55)
    obb_box(scene, cx, cz, yaw, 6.2, 6.2, g0 + 1.22, g0 + 2.12, "stone_wall_de", skip_bottom=False, uv_scale=0.60)
    # Shaft: 5.0 m at base tapering to 4.15 m at 18.2 m (crisp large-block tiling)
    segs = [(2.12, 7.4, 4.95), (7.4, 12.7, 4.62), (12.7, 18.1, 4.30)]
    for (y0s, y1s, w) in segs:
        obb_box(scene, cx, cz, yaw, w, w, g0 + y0s, g0 + y1s, "stone_wall_de", skip_bottom=False, uv_scale=0.52)
    a = math.radians(yaw)
    ca, sa = math.cos(a), math.sin(a)
    # Cycle 5: continuous pale sandstone corner pilasters (support chain + banding contrast)
    for sx in (-1, 1):
        for sz in (-1, 1):
            px_c = cx + (2.36 * sx) * ca - (2.36 * sz) * sa
            pz_c = cz + (2.36 * sx) * sa + (2.36 * sz) * ca
            obb_box(scene, px_c, pz_c, yaw, 0.48, 0.48, g0 + 2.02, g0 + 18.08, "sandstone_light_de", skip_bottom=False, uv_scale=0.62)
    # Cycle 5: alternating proud sandstone quoin blocks (long/short ashlar) on top of the corner pilasters
    for (y0s, y1s, w) in segs:
        half_w = w * 0.5
        q_idx = 0
        yq = g0 + y0s + 0.06
        while yq + 0.40 <= g0 + y1s:
            long_u = (q_idx % 2 == 0)
            lu = 0.98 if long_u else 0.46
            lv = 0.46 if long_u else 0.98
            ou = (half_w + 0.045 - (0.24 if long_u else -0.09)) * 1.0
            ov = (half_w + 0.045 - (-0.09 if long_u else 0.24)) * 1.0
            for sx in (-1, 1):
                for sz in (-1, 1):
                    ox_q, oz_q = ou * sx, ov * sz
                    px_q = cx + ox_q * ca - oz_q * sa
                    pz_q = cz + ox_q * sa + oz_q * ca
                    obb_box(scene, px_q, pz_q, yaw, lu, lv, yq, yq + 0.40, "sandstone_light_de", skip_bottom=False, uv_scale=0.78)
            yq += 0.56
            q_idx += 1
    # Lighter sandstone string-course bands at shaft section joints + base plinth
    obb_box(scene, cx, cz, yaw, 6.34, 6.34, g0 + 2.06, g0 + 2.34, "sandstone_light_de", skip_bottom=False, uv_scale=0.75)
    for (yb_, wb_) in ((g0 + 7.34, 5.14), (g0 + 12.64, 4.80), (g0 + 18.04, 6.98)):
        obb_box(scene, cx, cz, yaw, wb_, wb_, yb_, yb_ + 0.28, "sandstone_light_de", skip_bottom=False, uv_scale=0.75)
    # Gallery slab at 18.1..18.55 (wider 6.9 m for generous open observation bays)
    obb_box(scene, cx, cz, yaw, 6.9, 6.9, g0 + 18.05, g0 + 18.55, "stone_wall_de", skip_bottom=False, uv_scale=0.7)
    # Open-pier balustrade: svelte piers -> 3 wide clear openings (~1.85 m each) per side; lighter sandstone cap
    rail_off = 3.25
    for (ox, oz, lx, lz) in ((0, rail_off, 6.9, 0.38), (0, -rail_off, 6.9, 0.38),
                             (rail_off, 0, 0.38, 6.9), (-rail_off, 0, 0.38, 6.9)):
        px = cx + ox * ca - oz * sa
        pz = cz + ox * sa + oz * ca
        # broad top handrail beam at 19.38..19.66 in contrasting pale sandstone (welds to piers)
        obb_box(scene, px, pz, yaw, lx, lz, g0 + 19.38, g0 + 19.66, "sandstone_light_de", skip_bottom=False, uv_scale=0.78)
        n_open = 3
        for k in range(n_open + 1):
            t = (k / float(n_open)) - 0.5
            if lx > lz:
                bx_l, bz_l = ox + t * (lx - 0.58), oz
            else:
                bx_l, bz_l = ox, oz + t * (lz - 0.58)
            wpx = cx + bx_l * ca - bz_l * sa
            wpz = cz + bx_l * sa + bz_l * ca
            wpost = 0.26 if 0 < k < n_open else 0.50
            obb_box(scene, wpx, wpz, yaw, wpost, wpost, g0 + 18.53, g0 + 19.45, "stone_wall_de", skip_bottom=False, uv_scale=0.75)
    # 4 corner pinnacles above handrail (overlapping base -> welded support chain)
    for sx in (-1, 1):
        for sz in (-1, 1):
            ox, oz = rail_off * sx, rail_off * sz
            px = cx + ox * ca - oz * sa
            pz = cz + ox * sa + oz * ca
            obb_box(scene, px, pz, yaw, 0.82, 0.82, g0 + 18.50, g0 + 20.15, "stone_wall_de", skip_bottom=False, uv_scale=0.7)
            obb_box(scene, px, pz, yaw, 0.36, 0.36, g0 + 20.10, g0 + 20.95, "stone_wall_de", skip_bottom=False, uv_scale=0.8)
            add_world_cyl(scene, px, pz, g0 + 20.48, g0 + 21.35, 0.15, "stone_wall_de", segs=8, cap_top=True)
    # Central pedestal + brazier bowl (total height ~25.6 m)
    obb_box(scene, cx, cz, yaw, 2.15, 2.15, g0 + 18.50, g0 + 21.40, "stone_wall_de", skip_bottom=False, uv_scale=0.75)
    add_world_cyl(scene, cx, cz, g0 + 21.32, g0 + 22.15, 1.25, "sandstone_light_de", segs=10, cap_top=True)
    # Cycle 5: bronze fire-bowl on flared pedestal with 8 radial flame fins + crisp bronze rim silhouette
    add_world_cyl(scene, cx, cz, g0 + 21.95, g0 + 22.30, 1.72, "BronzeFireBowlDE", segs=12, cap_top=True)
    add_world_cyl(scene, cx, cz, g0 + 22.30, g0 + 23.05, 1.56, "BronzeFireBowlDE", segs=12, cap_top=False)
    add_world_cyl(scene, cx, cz, g0 + 23.05, g0 + 23.34, 1.76, "BronzeFireBowlDE", segs=12, cap_top=True)
    add_world_cyl(scene, cx, cz, g0 + 23.34, g0 + 23.42, 1.44, "SlateDarkDE", segs=12, cap_top=True)
    for fk_ in range(8):
        fa_ = math.radians(yaw + 22.5 + fk_ * 45.0)
        fpx = cx + math.cos(fa_) * 1.10; fpz = cz + math.sin(fa_) * 1.10
        obb_box(scene, fpx, fpz, math.degrees(fa_), 0.78, 0.10, g0 + 23.42, g0 + 24.55, "BronzeFireBowlDE", skip_bottom=False, uv_scale=0.9)
    # Central flame spire (single grounded-chain column; readable silhouette from ridge camera)
    add_world_cyl(scene, cx, cz, g0 + 22.90, g0 + 25.98, 0.28, "BronzeFireBowlDE", segs=10, cap_top=True)
    add_world_cyl(scene, cx, cz, g0 + 25.90, g0 + 26.18, 0.09, "CopperGreenDE", segs=8, cap_top=True)
    # Narrow slit windows on 4 sides
    for face_ang in (0.0, 90.0, 180.0, 270.0):
        aa = math.radians(yaw + face_ang)
        dxo, dzo = math.cos(aa), math.sin(aa)
        txp, tzp = -dzo, dxo
        fcx = cx + dxo * 2.48
        fcz = cz + dzo * 2.48
        for yb in (g0 + 8.2, g0 + 13.6):
            ccx, ccz = fcx, fcz
            p0 = (ccx - txp * 0.17, yb, ccz - tzp * 0.17)
            p1 = (ccx + txp * 0.17, yb, ccz + tzp * 0.17)
            p2 = (ccx + txp * 0.17, yb + 1.35, ccz + tzp * 0.17)
            p3 = (ccx - txp * 0.17, yb + 1.35, ccz - tzp * 0.17)
            add_quad_ref(scene, [p0, p1, p2, p3], "SlateDarkDE", dxo, 0.0, dzo)
    # ── Irregular stone approach steps descending SE from terrace + sloping flagstone trail + handrail ──
    st_dir = math.radians(yaw - 30.0)  # SE approach toward ridge trail & both diagnostic cameras
    sx_u, sz_u = math.cos(st_dir), math.sin(st_dir)
    tx_u, tz_u = -sz_u, sx_u  # path lateral tangent
    # 4 irregular wide stone steps from terrace rim down to hillside path
    for si_ in range(4):
        r0 = 6.82 + si_ * 0.46
        r1 = r0 + 0.50
        mid_r = 0.5 * (r0 + r1)
        mx_ = cx + sx_u * mid_r
        mz_ = cz + sz_u * mid_r
        g_loc = gnd(scene, mx_, mz_)
        yt_ = max(g_loc + 0.09, g0 + 0.25 - si_ * 0.045)
        yb_ = min(g_loc, yt_) - 0.60
        w_ = 2.55 + 0.14 * math.sin(si_ * 1.7)
        off_ = 0.07 * math.sin(si_ * 2.3 + 0.5)
        cx_s = cx + sx_u * mid_r - sz_u * off_
        cz_s = cz + sz_u * mid_r + sx_u * off_
        obb_box(scene, cx_s, cz_s, math.degrees(st_dir) + 90.0, w_, r1 - r0 + 0.05, yb_, yt_, "granite_de", skip_bottom=False, uv_scale=0.78)
    # Sloping hand-laid flagstone trail panels following the ridge drop (draped, buried skirts)
    path_r0, path_r1, panel_l = 8.66, 16.40, 1.55
    n_pan = int(math.ceil((path_r1 - path_r0) / panel_l))
    half_w = 1.18
    prev_pair = None
    for pi_ in range(n_pan):
        ra = path_r0 + pi_ * (path_r1 - path_r0) / n_pan
        rb = path_r0 + (pi_ + 1) * (path_r1 - path_r0) / n_pan
        pair = []
        for rr in (ra, rb):
            offc = 0.10 * math.sin(rr * 0.8)
            lx_ = cx + sx_u * rr - sz_u * offc
            lz_ = cz + sz_u * rr + sx_u * offc
            gl_ = gnd(scene, lx_, lz_)
            gy_ = max(gl_ + 0.075, gnd(scene, lx_ + tx_u * half_w, lz_ + tz_u * half_w) + 0.035,
                      gnd(scene, lx_ - tx_u * half_w, lz_ - tz_u * half_w) + 0.035)
            pL = (lx_ + tx_u * half_w, gy_, lz_ + tz_u * half_w)
            pR = (lx_ - tx_u * half_w, gy_, lz_ - tz_u * half_w)
            pair.append((pL, pR, gl_))
        (La, Ra, ga), (Lb, Rb, gb) = pair
        # top (two triangles via quad, slight cross slope ignored -> level across width)
        add_quad_ref(scene, [La, Lb, Rb, Ra], "granite_de", 0.0, 1.0, 0.0, uv=[(0, 0), (0.9, 0), (0.9, 1.2), (0, 1.2)])
        # side skirts outer L/R down below local terrain
        for edge_a, edge_b, sref in ((La, Lb, 1.0), (Ra, Rb, -1.0)):
            nxw = tx_u * sref; nzw = tz_u * sref
            add_quad_ref(scene, [(edge_a[0], ga - 0.55, edge_a[2]), (edge_b[0], gb - 0.55, edge_b[2]),
                                 (edge_b[0], edge_b[1], edge_b[2]), (edge_a[0], edge_a[1], edge_a[2])],
                         "stone_wall_de", nxw, 0.0, nzw)
        if prev_pair is not None:
            # seam end buried ok; no need extra
            pass
        # start/end caps
        if pi_ == 0:
            add_quad_ref(scene, [(La[0], ga - 0.55, La[2]), (Ra[0], ga - 0.55, Ra[2]),
                                 (Ra[0], Ra[1], Ra[2]), (La[0], La[1], La[2])], "stone_wall_de", -sx_u, 0.0, -sz_u)
        if pi_ == n_pan - 1:
            add_quad_ref(scene, [(Lb[0], gb - 0.55, Lb[2]), (Rb[0], gb - 0.55, Rb[2]),
                                 (Rb[0], Rb[1], Rb[2]), (Lb[0], Lb[1], Lb[2])], "stone_wall_de", sx_u, 0.0, sz_u)
        prev_pair = pair
    # galvanized steel handrail along outer (left) side of steps + upper trail: 6 posts + segmented top rail
    rail_pts = []
    for k_ in range(7):
        rr = 6.95 + k_ * 1.48
        px_ = cx + sx_u * rr - sz_u * 1.43
        pz_ = cz + sz_u * rr + sx_u * 1.43
        g_loc = gnd(scene, px_, pz_)
        ytop_ = max(g_loc + 0.075, g0 + 0.24) + 0.94 if k_ == 0 else g_loc + 0.075 + 0.94
        rail_pts.append((px_, pz_, g_loc, ytop_))
    for (px_, pz_, gl_, yt_) in rail_pts:
        add_world_cyl(scene, px_, pz_, gl_ - 0.55, yt_, 0.036, "GalvSteelDE", segs=6, cap_top=True)
    for k_ in range(len(rail_pts) - 1):
        a_ = rail_pts[k_]; b_ = rail_pts[k_ + 1]
        mx_ = 0.5 * (a_[0] + b_[0]); mz_ = 0.5 * (a_[1] + b_[1])
        seg_yaw = math.degrees(math.atan2(b_[1] - a_[1], b_[0] - a_[0]))
        # sloped rail bar built as thin sloped quad-strip (2 quads: top + outer side)
        hw_ = 0.03
        perp_x, perp_z = -(b_[1] - a_[1]), (b_[0] - a_[0])
        pl_ = math.hypot(perp_x, perp_z) or 1.0
        perp_x, perp_z = perp_x / pl_ * hw_, perp_z / pl_ * hw_
        ya_, yb_ = a_[3], b_[3]
        for lift_, nx_, nz_ in ((0.0, 0.0, 1.0), (0.045, 0.0, 1.0)):
            pass
        # oriented rectangular bar: use obb at midpoint? tilted bar requires custom world quads
        for sgn_ in (1.0, -1.0):
            # outer face of rectangular rail bar (0.055 x 0.055) at height ya_..yb_
            add_quad_ref(scene, [(a_[0] + perp_x * sgn_, ya_ - 0.028, a_[1] + perp_z * sgn_),
                                 (b_[0] + perp_x * sgn_, yb_ - 0.028, b_[1] + perp_z * sgn_),
                                 (b_[0] + perp_x * sgn_, yb_ + 0.028, b_[1] + perp_z * sgn_),
                                 (a_[0] + perp_x * sgn_, ya_ + 0.028, a_[1] + perp_z * sgn_)],
                         "GalvSteelDE", perp_x * sgn_, 0.0, perp_z * sgn_)
        add_quad_ref(scene, [(a_[0] + perp_x, ya_ + 0.028, a_[1] + perp_z),
                             (b_[0] + perp_x, yb_ + 0.028, b_[1] + perp_z),
                             (b_[0] - perp_x, yb_ + 0.028, b_[1] - perp_z),
                             (a_[0] - perp_x, ya_ + 0.028, a_[1] - perp_z)],
                     "GalvSteelDE", 0.0, 1.0, 0.0)
    # Larger bronze dedication plaque flush-mounted beside doorway on pale sandstone backing (1.06 wide x 0.80 tall)
    aa_p = math.radians(yaw)
    dxp, dzp = math.cos(aa_p), math.sin(aa_p)
    txp2, tzp2 = -dzp, dxp
    o_out_ = 2.52
    o_side_ = 1.52
    ppx = cx + dxp * o_out_ + txp2 * o_side_
    ppz = cz + dzp * o_out_ + tzp2 * o_side_
    obb_box(scene, ppx, ppz, yaw, 0.075, 1.16, g0 + 1.22, g0 + 2.16, "sandstone_light_de", skip_bottom=False, uv_scale=0.8)
    ppx2 = ppx + dxp * 0.044; ppz2 = ppz + dzp * 0.044
    obb_box(scene, ppx2, ppz2, yaw, 0.045, 1.06, g0 + 1.26, g0 + 2.12, "CopperGreenDE", skip_bottom=False)
    plaque_key = ensure_bismarck_plaque(scene)
    if plaque_key:
        tpx, tpz = dzp, -dxp
        pl_cx = ppx2 + dxp * 0.032; pl_cz = ppz2 + dzp * 0.032
        fr_pl = {"p0": (pl_cx - tpx * 0.50, pl_cz - tpz * 0.50), "ux": tpx, "uz": tpz,
                 "nx": dxp, "nz": dzp, "L": 1.00}
        emit_panel(scene, fr_pl, 0.0, 1.00, g0 + 1.31, g0 + 2.07, 0.0, plaque_key,
                   uv_rect=[(0, 0), (1, 0), (1, 1), (0, 1)])
    # Doorway on east side (facing path): dark timber door panel with stone surround
    aa = math.radians(yaw)
    dxo, dzo = math.cos(aa), math.sin(aa)
    txp, tzp = -dzo, dxo
    fcx = cx + dxo * 2.53
    fcz = cz + dzo * 2.53
    for (woff, vv, ww_, hh, dmat) in ((0.0, g0 + 1.22, 1.38, 2.22, "stone_wall_de"), (0.045, g0 + 1.25, 1.02, 2.14, "TimberDarkDE")):
        ccx = fcx + dxo * woff
        ccz = fcz + dzo * woff
        p0 = (ccx - txp * ww_ * 0.5, vv, ccz - tzp * ww_ * 0.5)
        p1 = (ccx + txp * ww_ * 0.5, vv, ccz + tzp * ww_ * 0.5)
        p2 = (ccx + txp * ww_ * 0.5, vv + hh, ccz + tzp * ww_ * 0.5)
        p3 = (ccx - txp * ww_ * 0.5, vv + hh, ccz - tzp * ww_ * 0.5)
        add_quad_ref(scene, [p0, p1, p2, p3], dmat, dxo, 0.0, dzo,
                     uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    try:
        scene.register_collision_box("ks069_bismarckturm", "tower", cx, cz, 7.0, 7.0, yaw, g0, 25.6)
    except Exception:
        pass
    xs = [cx - 3.8, cx + 3.8]
    zs = [cz - 3.8, cz + 3.8]
    occupied.append((min(xs), max(xs), min(zs), max(zs)))
    stats["heroes"] += 1
    return None


def add_hotel_nw(scene, domain, occupied, stats):
    """Modern 4-storey L-shaped flat-roof hotel NW (way/207836720, 1243 m2), ~15.8 m,
    unified exact L-footprint with continuous 4-face ribbon windows, L-hotel balconies on
    floors 1-2, entrance canopy, rooftop plant + fascia bands."""
    fp_raw = [(472.73, -3716.48), (484.62, -3698.12), (466.05, -3686.15), (463.19, -3690.56),
              (431.53, -3667.59), (419.47, -3677.86), (436.79, -3695.55)]
    fp = safe_footprint(scene, fp_raw, min_area=100.0, pad=0.85) or ensure_ccw(fp_raw)
    # Hillside hotel: street-level entrance (east/south facade ground ~304.8 m) sits ~6.8 m above the
    # lowest downhill corner. Seat floor 0 at street grade with a tall concrete podium and 3 upper storeys
    # so roof ~315.4 m (16.5 m above downhill ground, matching LoD2 16.3 m) and entrance/canopy clear.
    gmin_h = _fp_gmin(scene, fp)
    FLOOR_TARGET_H = 304.78
    plinth_h_h = max(0.9, FLOOR_TARGET_H - gmin_h)
    HOTEL_FH = 3.35
    b = scene.add_building(fp, floors=3, floor_h=HOTEL_FH, roof="flat", roof_mat="roof_slate_de",
                           wall_mat="plaster_cream_de", plinth_h=plinth_h_h,
                           mask=False, collider=True, name="ks069_hotel_l_main")
    b.flush_faces()
    xs = [p[0] for p in fp]
    zs = [p[1] for p in fp]
    occupied.append((min(xs), max(xs), min(zs), max(zs)))
    ne = len(fp)
    # Continuous ribbon-window bays on every exterior face; full L-hotel balcony bands on floors 1-2
    balc_count = 0
    for ei in range(ne):
        fr = b.faces[str(ei)]
        Ln = fr["L"]
        if Ln < 4.0:
            continue
        nb = max(2, int((Ln - 2.2) / 4.3)) if Ln > 14.0 else 2
        usable = Ln - 2.0
        bay = usable / nb
        for fl in range(3):
            yf = b.plinth_top_y + fl * HOTEL_FH
            wy0 = yf + 0.92
            wh = 1.55
            if wy0 + wh > b.eave_y - 0.30:
                wy0 = b.eave_y - 0.30 - wh
            for k in range(nb):
                uc = 1.0 + bay * (k + 0.5)
                ww = min(2.55, bay * 0.68) if fl > 0 else min(2.85, bay * 0.72)
                emit_window_compact(scene, fr, uc, wy0, ww, wh, "DarkMetalFrameDE" if fl in (0, 3) else "WhiteFrameDE",
                                    mullion=False, with_sill=(fl == 0))
                # Unified L-hotel balconies: EVERY bay on floors 1-2 on all faces >= 11 m long
                # (longer exposed wings Ln>=15 get deeper 1.30 m balconies with side rails)
                if fl in (1, 2) and Ln >= 11.0:
                    y_bal = yf + 0.10
                    bw = min(bay - 0.28, 3.25)
                    depth = 1.28 if Ln >= 14.0 else 1.05
                    sl_u0, sl_u1 = uc - bw * 0.5, uc + bw * 0.5
                    p_a = (fr["p0"][0] + fr["ux"] * sl_u0, fr["p0"][1] + fr["uz"] * sl_u0)
                    p_b = (fr["p0"][0] + fr["ux"] * sl_u1, fr["p0"][1] + fr["uz"] * sl_u1)
                    ox, oz = fr["nx"] * depth, fr["nz"] * depth
                    # balcony slab top & underside
                    for y_sl, want_up in ((y_bal + 0.14, True), (y_bal + 0.04, False)):
                        q0 = (p_a[0], y_sl, p_a[1]); q1 = (p_b[0], y_sl, p_b[1])
                        r0 = (p_b[0] + ox, y_sl, p_b[1] + oz); r1 = (p_a[0] + ox, y_sl, p_a[1] + oz)
                        la = scene.to_local(*q0); lb = scene.to_local(*q1)
                        lc = scene.to_local(*r0); ld = scene.to_local(*r1)
                        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
                        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
                        up_ok = (e1[0] * e2[1] - e1[1] * e2[0]) >= 0.0
                        if up_ok != want_up:
                            la, lb, lc, ld = ld, lc, lb, la
                        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (la, lb, lc, ld)], "ConcreteLightDE")
                    # front glass balustrade panel (1.92..2.04 m above slab)
                    by0, by1 = y_bal + 0.14, y_bal + 1.12
                    # top handrail bar
                    emit_panel(scene, fr, sl_u0, sl_u1, by1, by1 + 0.055, depth + 0.015, "GalvSteelDE")
                    # front glass pane
                    qa = scene.to_local(r1[0], by0, r1[2]); qb = scene.to_local(r0[0], by0, r0[2])
                    qc = scene.to_local(r0[0], by1, r0[2]); qd = scene.to_local(r1[0], by1, r1[2])
                    e1 = (qb[0] - qa[0], qb[1] - qa[1], qb[2] - qa[2])
                    e2 = (qd[0] - qa[0], qd[1] - qa[1], qd[2] - qa[2])
                    fnx = e1[1] * e2[2] - e1[2] * e2[1]
                    fnz = e1[0] * e2[1] - e1[1] * e2[0]
                    if fnx * fr["nx"] + fnz * (-fr["nz"]) < 0.0:
                        qa, qb, qc, qd = qb, qa, qd, qc
                    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (qa, qb, qc, qd)], "BusShelterGlassDE")
                    # side glass returns to facade (left/right)
                    tx_u, tx_z = fr["ux"] * (depth / max(1e-3, Ln)), fr["uz"] * (depth / max(1e-3, Ln))
                    # actually return planes are along facade normal from front corner to wall at u=sl_u0/sl_u1
                    for u_end, p_fr in ((sl_u0, p_a), (sl_u1, p_b)):
                        rf0 = (p_fr[0] + ox, by0, p_fr[1] + oz)
                        rf1 = (p_fr[0], by0, p_fr[1])
                        rf2 = (p_fr[0], by1, p_fr[1])
                        rf3 = (p_fr[0] + ox, by1, p_fr[1] + oz)
                        la = scene.to_local(*rf0); lb = scene.to_local(*rf1)
                        lc = scene.to_local(*rf2); ld = scene.to_local(*rf3)
                        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (la, lb, lc, ld)], "BusShelterGlassDE")
                    balc_count += 1
    # Rooftop plant units + fascia/parapet accent bands on L-roof
    y_deck = b.eave_y + 0.14
    ccx, ccz = poly_centroid(fp)
    for ox_, oz_ in ((-2.2, -1.6), (2.4, 1.8), (5.2, 2.2)):
        px, pz = ccx + ox_, ccz + oz_
        add_world_box(scene, px - 1.35, y_deck - 0.05, pz - 0.95, px + 1.35, y_deck + 1.10, pz + 0.95, "ConcreteLightDE")
        add_world_box(scene, px - 0.95, y_deck + 1.08, pz - 0.62, px + 0.95, y_deck + 1.14, pz + 0.62, "plinth_dark_de")
    # Roof parapet dark trim band below eave
    for ei in range(ne):
        fr = b.faces[str(ei)]
        emit_panel(scene, fr, 0.0, fr["L"], b.eave_y - 0.34, b.eave_y - 0.16, 0.06, "plinth_dark_de")
    # Podium-level lower floor windows on the downhill (NE/E) facade so the tall concrete base reads as habitable floors
    for ei_p in range(ne):
        fr_p0 = b.faces[str(ei_p)]
        # downhill faces have local ground well below plinth_top
        g_t = gnd(scene, *fr_p0["p0"])
        if g_t < b.plinth_top_y - 3.0 and fr_p0["L"] >= 10.0:
            Lp = fr_p0["L"]
            nbp = max(2, int((Lp - 2.2) / 4.2))
            bayp = (Lp - 2.2) / nbp
            y0p = b.ground_y_min + 2.2
            y1p = b.plinth_top_y - 0.7
            if y1p - y0p > 1.2:
                # Cycle 5: podium cladding (terrace-wood piers + concrete belt + dark sill band) & glazed terrace doors
                for kp in range(nbp):
                    ucp = 1.1 + bayp * (kp + 0.5)
                    if kp in (0, nbp - 1) or (kp == nbp // 2 and nbp >= 4):
                        # full-height glazed terrace door with dark steel frame & threshold
                        emit_panel(scene, fr_p0, ucp - min(1.05, bayp * 0.30), ucp + min(1.05, bayp * 0.30),
                                   y0p - 0.35, y1p + 0.10, 0.062, "THA7WindowAtlasDE",
                                   uv_rect=[(0.55, 0.05), (0.95, 0.05), (0.95, 0.95), (0.55, 0.95)])
                        emit_panel(scene, fr_p0, ucp - 0.045, ucp + 0.045, y0p - 0.35, y1p + 0.10, 0.080, "DarkMetalFrameDE")
                        emit_panel(scene, fr_p0, ucp - min(1.13, bayp * 0.32), ucp + min(1.13, bayp * 0.32),
                                   y1p + 0.08, y1p + 0.19, 0.082, "DarkMetalFrameDE")
                        emit_panel(scene, fr_p0, ucp - min(1.13, bayp * 0.32), ucp + min(1.13, bayp * 0.32),
                                   y0p - 0.42, y0p - 0.33, 0.11, "ConcreteLightDE")
                    else:
                        emit_window_compact(scene, fr_p0, ucp, y0p, min(2.5, bayp * 0.66), y1p - y0p, "DarkMetalFrameDE", with_sill=False)
                    # dark recessed spandrel panel beneath each podium window
                    emit_panel(scene, fr_p0, ucp - min(1.25, bayp * 0.34), ucp + min(1.25, bayp * 0.34),
                               max(b.ground_y_min + 0.55, y0p - 1.15), y0p - 0.16, 0.056, "plinth_dark_de")
                # vertical terrace-wood cladding piers at every bay boundary + ends
                for kp in range(nbp + 1):
                    u_b = 0.95 + bayp * kp - (0.0 if kp < nbp else 0.28)
                    u_b = max(0.18, min(Lp - 0.18, u_b))
                    emit_face_box(scene, fr_p0, u_b - 0.16, u_b + 0.16, max(b.ground_y_min + 0.45, y0p - 1.45),
                                  y1p + 0.22, 0.0, 0.10, "TerraceWoodDE")
                # continuous pale concrete belt at podium crown + dark heel band at base
                emit_panel(scene, fr_p0, 0.0, Lp, y1p + 0.16, min(b.plinth_top_y - 0.10, y1p + 0.46), 0.085, "ConcreteLightDE")
                emit_panel(scene, fr_p0, 0.0, Lp, b.ground_y_min + 0.90, b.ground_y_min + 1.35, 0.10, "plinth_dark_de")
    # Entrance canopy & glazed sliding lobby doors on the longest SE face (fr_ent, outward toward road)
    fr_ent = max((b.faces[str(ei)] for ei in range(ne)), key=lambda f: f["L"])
    uc_e = fr_ent["L"] * 0.50
    y_can = b.plinth_top_y + 2.86
    ox_e, oz_e = fr_ent["nx"] * 1.95, fr_ent["nz"] * 1.95
    pa = (fr_ent["p0"][0] + fr_ent["ux"] * (uc_e - 2.55), fr_ent["p0"][1] + fr_ent["uz"] * (uc_e - 2.55))
    pb = (fr_ent["p0"][0] + fr_ent["ux"] * (uc_e + 2.55), fr_ent["p0"][1] + fr_ent["uz"] * (uc_e + 2.55))
    for y_c, up_flag in ((y_can + 0.20, True), (y_can, False)):
        pts_c = [(pa[0], y_c, pa[1]), (pb[0], y_c, pb[1]),
                 (pb[0] + ox_e, y_c, pb[1] + oz_e), (pa[0] + ox_e, y_c, pa[1] + oz_e)]
        lc = [scene.to_local(*pp) for pp in pts_c]
        e1 = (lc[1][0] - lc[0][0], lc[1][1] - lc[0][1], lc[1][2] - lc[0][2])
        e2 = (lc[3][0] - lc[0][0], lc[3][1] - lc[0][1], lc[3][2] - lc[0][2])
        up_ok = (e1[0] * e2[1] - e1[1] * e2[0]) >= 0.0
        if up_ok != up_flag:
            lc = [lc[0], lc[3], lc[2], lc[1]]
        scene.mesh.add_face([scene.mesh.add_vert(*pp) for pp in lc], "ConcreteLightDE", uvs=[(0, 0), (1.5, 0), (1.5, 1.0), (0, 1.0)])
    # canopy front fascia dark band + bright underside strip
    emit_panel(scene, fr_ent, uc_e - 2.55, uc_e + 2.55, y_can + 0.02, y_can + 0.26, 1.96, "plinth_dark_de")
    # two slender steel columns supporting canopy outer corners, buried to terrain
    for u_c_ in (uc_e - 2.35, uc_e + 2.35):
        pcol = (fr_ent["p0"][0] + fr_ent["ux"] * u_c_ + fr_ent["nx"] * 1.78,
                fr_ent["p0"][1] + fr_ent["uz"] * u_c_ + fr_ent["nz"] * 1.78)
        gcol = gnd(scene, pcol[0], pcol[1]) - 0.45
        add_world_cyl(scene, pcol[0], pcol[1], gcol, y_can, 0.075, "GalvSteelDE", segs=8, cap_top=False)
    # glazed double sliding lobby doors (bright glass) + dark frame mullions
    emit_panel(scene, fr_ent, uc_e - 1.45, uc_e + 1.45, b.plinth_top_y, b.plinth_top_y + 2.58, 0.13, "THA7WindowAtlasDE",
               uv_rect=[(0.55, 0.05), (0.95, 0.05), (0.95, 0.95), (0.55, 0.95)])
    for uu in (uc_e - 1.45, uc_e - 0.05, uc_e + 1.35):
        emit_panel(scene, fr_ent, uu, uu + 0.10, b.plinth_top_y, b.plinth_top_y + 2.58, 0.155, "DarkMetalFrameDE")
    emit_panel(scene, fr_ent, uc_e - 1.45, uc_e + 1.45, b.plinth_top_y + 2.48, b.plinth_top_y + 2.60, 0.155, "DarkMetalFrameDE")
    # large hotel name sign over entrance canopy (dark navy + white)
    emit_retail_sign_panel(scene, fr_ent, uc_e - 2.30, uc_e + 2.30, y_can + 0.38, y_can + 0.98, 0.14, "HOTEL NORDWEST",
                           bg=(24, 42, 74), fg=(244, 242, 236))
    # projecting gold/amber entrance number plaque + wall lanterns flanking doors
    for u_l_ in (uc_e - 1.90, uc_e + 1.90):
        emit_face_box(scene, fr_ent, u_l_ - 0.10, u_l_ + 0.10, b.plinth_top_y + 1.85, b.plinth_top_y + 2.35, 0.0, 0.16, "CopperGreenDE")
    # Cycle 3: courtyard face (short re-entrant edge ~5.3 m) gets 2 compact glass balconies on floors 1-2
    for ei_ in range(ne):
        fr_c = b.faces[str(ei_)]
        if 4.6 <= fr_c["L"] < 6.5:
            for fl in (1, 2):
                yf = b.plinth_top_y + fl * HOTEL_FH
                for k_c in (0, 1):
                    uc_c = fr_c["L"] * (0.28 + 0.44 * k_c)
                    bw_c = 2.15
                    yb = yf + 0.10
                    depth = 1.02
                    p_a = (fr_c["p0"][0] + fr_c["ux"] * (uc_c - bw_c * 0.5), fr_c["p0"][1] + fr_c["uz"] * (uc_c - bw_c * 0.5))
                    p_b = (fr_c["p0"][0] + fr_c["ux"] * (uc_c + bw_c * 0.5), fr_c["p0"][1] + fr_c["uz"] * (uc_c + bw_c * 0.5))
                    ox_c, oz_c = fr_c["nx"] * depth, fr_c["nz"] * depth
                    for y_sl, want_up in ((yb + 0.14, True), (yb + 0.04, False)):
                        q0 = (p_a[0], y_sl, p_a[1]); q1 = (p_b[0], y_sl, p_b[1])
                        r0 = (p_b[0] + ox_c, y_sl, p_b[1] + oz_c); r1 = (p_a[0] + ox_c, y_sl, p_a[1] + oz_c)
                        la = scene.to_local(*q0); lb = scene.to_local(*q1); lc = scene.to_local(*r0); ld = scene.to_local(*r1)
                        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2]); e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
                        if (e1[0] * e2[1] - e1[1] * e2[0] >= 0.0) != want_up:
                            la, lb, lc, ld = ld, lc, lb, la
                        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (la, lb, lc, ld)], "ConcreteLightDE")
                    emit_panel(scene, fr_c, uc_c - bw_c * 0.5, uc_c + bw_c * 0.5, yb + 1.12, yb + 1.175, depth + 0.015, "GalvSteelDE")
                    by0, by1 = yb + 0.14, yb + 1.12
                    qa = scene.to_local(p_a[0] + ox_c, by0, p_a[1] + oz_c); qb = scene.to_local(p_b[0] + ox_c, by0, p_b[1] + oz_c)
                    qc = scene.to_local(p_b[0] + ox_c, by1, p_b[1] + oz_c); qd = scene.to_local(p_a[0] + ox_c, by1, p_a[1] + oz_c)
                    e1 = (qb[0] - qa[0], qb[1] - qa[1], qb[2] - qa[2]); e2 = (qd[0] - qa[0], qd[1] - qa[1], qd[2] - qa[2])
                    fnx = e1[1] * e2[2] - e1[2] * e2[1]; fnz = e1[0] * e2[1] - e1[1] * e2[0]
                    if fnx * fr_c["nx"] + fnz * (-fr_c["nz"]) < 0.0:
                        qa, qb, qc, qd = qb, qa, qd, qc
                    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (qa, qb, qc, qd)], "BusShelterGlassDE")
    # exterior freestanding hotel sign near parking apron (edge 6 outward)
    fr_p = max((b.faces[str(ei_)] for ei_ in range(ne)), key=lambda f: f["L"])
    emit_retail_sign_panel(scene, fr_p, fr_p["L"] * 0.72 - 1.6, fr_p["L"] * 0.72 + 1.6,
                           b.plinth_top_y + 2.65, b.plinth_top_y + 3.15, 0.12, "HOTEL NORDWEST",
                           bg=(24, 42, 74), fg=(244, 242, 236))
    stats["heroes"] += 1
    return None


def add_school(scene, domain, occupied, stats):
    """Schule Brasselsberg (way/318297394): true stepped 3-wing hillside school inside the exact
    21-vertex OSM footprint (main wing W1 split into two stepped volumes, north classroom wing W2,
    east wing W3), sand-brick/cream walls, flat parapet roofs with skylights/HVAC, glazed foyer
    entrance + canopy + SCHULE BRASSELSBERG sign, forecourt paving."""
    A = (1148.77, -3702.04)
    SU = (0.494, 0.869)
    SN = (0.869, -0.494)

    def sw(s, t):
        return (A[0] + SU[0] * s + SN[0] * t, A[1] + SU[1] * s + SN[1] * t)

    def rect_st(s0, s1, t0, t1):
        return ensure_ccw([sw(s0, t0), sw(s1, t0), sw(s1, t1), sw(s0, t1)])

    # (name, s0, s1, t0, t1, wall_mat, floors, floor_h)
    vols = [
        ("ks069_schule_w1a", 0.55, 11.30, 0.55, 7.95, "brick_sand_de", 2, 3.35),
        ("ks069_schule_w1b", 11.30, 21.80, 0.55, 7.95, "brick_sand_de", 2, 3.35),
        ("ks069_schule_w2", 4.55, 21.50, 7.90, 13.30, "plaster_cream_de", 2, 3.35),
        ("ks069_schule_w3", 21.65, 30.15, 5.35, 10.15, "plaster_cream_de", 2, 3.35),
    ]
    entry_floor_y = None
    entry_fr = None
    for (nm, s0, s1, t0, t1, wmat, fl, fh) in vols:
        fp = rect_st(s0, s1, t0, t1)
        gmin = _fp_gmin(scene, fp)
        gmax = max(gnd(scene, p[0], p[1]) for p in fp)
        gmid = gnd(scene, *sw(0.5 * (s0 + s1), 0.5 * (t0 + t1)))
        plinth_h = max(0.85, gmax - gmin + 0.34)
        b = scene.add_building(fp, floors=fl, floor_h=fh, roof="flat", roof_mat="roof_slate_de",
                               wall_mat=wmat, plinth_h=plinth_h, mask=False, collider=True, name=nm)
        b.flush_faces()
        xs = [p[0] for p in fp]; zs = [p[1] for p in fp]
        occupied.append((min(xs), max(xs), min(zs), max(zs)))
        # windows on all 4 faces (ribbon-bay rhythm, white frames)
        for ei in range(4):
            fr = b.faces[str(ei)]
            Ln = fr["L"]
            if Ln < 3.0:
                continue
            nb = max(2, int(round((Ln - 2.0) / 3.35)))
            usable = Ln - 2.0
            bay = usable / nb
            for fi_ in range(fl):
                wy0 = b.plinth_top_y + fi_ * fh + 1.02
                wh = 1.72
                if wy0 + wh > b.eave_y - 0.35:
                    wy0 = b.eave_y - 0.35 - wh
                for k in range(nb):
                    uc = 1.0 + bay * (k + 0.5)
                    ww = min(2.23, bay * 0.66)
                    emit_window_compact(scene, fr, uc, wy0, ww, wh, "WhiteFrameDE", mullion=False, with_sill=(fi_ == 0))
        # rooftop skylights / vents on flat deck
        y_deck = b.eave_y + 0.16
        n_sky = max(1, int((s1 - s0) / 5.2))
        for sk_i in range(n_sky):
            ss = s0 + (s1 - s0) * (sk_i + 0.5) / n_sky
            tt = 0.5 * (t0 + t1)
            px, pz = sw(ss, tt)
            obb_box(scene, px, pz, -44.6, 1.65, 0.86, y_deck + 0.14, y_deck + 0.36, "ConcreteLightDE", skip_bottom=False)
            obb_box(scene, px, pz, -44.6, 1.42, 0.66, y_deck + 0.36, y_deck + 0.42, "THA7WindowAtlasDE", skip_bottom=False)
        if nm in ("ks069_schule_w1b", "ks069_schule_w2"):
            px, pz = sw(0.5 * (s0 + s1), 0.5 * (t0 + t1))
            obb_box(scene, px, pz, -44.6, 2.2, 1.7, y_deck - 0.05, y_deck + 0.95, "ConcreteLightDE", skip_bottom=False)
            obb_box(scene, px, pz, -44.6, 1.7, 1.25, y_deck + 0.93, y_deck + 1.02, "plinth_dark_de", skip_bottom=False)
        if nm == "ks069_schule_w1a":
            # front (t=0.55 side, outward -SN) face frame & entrance at s ~ 7.7
            fr_front = None
            for ei in range(4):
                f_ = b.faces[str(ei)]
                if f_["nx"] * (-SN[0]) + f_["nz"] * (-SN[1]) > 0.5:
                    fr_front = f_
            entry_floor_y = b.plinth_top_y
            entry_fr = fr_front
            fr = fr_front
            # entrance bay: projecting sandstone portal + glazed double door + canopy + sign
            uc_e = dict((i, v) for i, v in enumerate(())).get(0, 0.0)
            # locate s=7.7 along the front face from its p0
            p0w = fr["p0"]
            s_p0 = (p0w[0] - A[0]) * SU[0] + (p0w[1] - A[1]) * SU[1]
            uc_e = (7.7 - s_p0) / max(1e-3, (fr["ux"] * SU[0] + fr["uz"] * SU[1]))
            uc_e = max(1.8, min(fr["L"] - 1.8, uc_e))
            yp = b.plinth_top_y
            # stone portal frame (jamb piers + lintel) seated into skirt
            emit_face_box(scene, fr, uc_e - 1.62, uc_e - 1.06, yp - plinth_h - 0.20, yp + 2.72, 0.0, 0.34, "ConcreteLightDE")
            emit_face_box(scene, fr, uc_e + 1.06, uc_e + 1.62, yp - plinth_h - 0.20, yp + 2.72, 0.0, 0.34, "ConcreteLightDE")
            emit_face_box(scene, fr, uc_e - 1.62, uc_e + 1.62, yp + 2.64, yp + 3.04, 0.0, 0.42, "ConcreteLightDE")
            # glazed double entrance door at recessed plane d=0.05
            emit_panel(scene, fr, uc_e - 0.92, uc_e + 0.92, yp + 0.02, yp + 2.46, 0.045, "THA7WindowAtlasDE",
                       uv_rect=[(0.55, 0.05), (0.95, 0.05), (0.95, 0.95), (0.55, 0.95)])
            emit_panel(scene, fr, uc_e - 0.035, uc_e + 0.035, yp + 0.02, yp + 2.46, 0.062, "DarkMetalFrameDE")
            for uj in (uc_e - 0.92, uc_e + 0.92):
                emit_panel(scene, fr, uj - 0.04, uj + 0.04, yp + 0.02, yp + 2.46, 0.062, "DarkMetalFrameDE")
            # cantilevered white canopy slab (0.18 thick) projecting 1.55 m
            y_can = yp + 2.82
            emit_face_box(scene, fr, uc_e - 2.05, uc_e + 2.05, y_can, y_can + 0.18, 0.0, 1.58, "ConcreteLightDE")
            # canopy fascia dark trim + school name sign on front of canopy
            emit_face_box(scene, fr, uc_e - 2.05, uc_e + 2.05, y_can - 0.02, y_can + 0.24, 1.54, 1.62, "plinth_dark_de")
            # blue SCHULE BRASSELSBERG sign band
            sign_y = yp + 3.16
            emit_retail_sign_panel(scene, fr, uc_e - 2.25, uc_e + 2.25, sign_y, sign_y + 0.62, 0.14,
                                   "SCHULE BRASSELSBERG", bg=(26, 66, 112), fg=(248, 246, 240))
            # entrance steps down to terrain (4 granite slabs welded to slope)
            gdoor = gnd(scene, *sw(7.7, 0.1))
            for si_ in range(4):
                drop = 0.22 * (si_ + 1)
                d_o = 0.30 + si_ * 0.36
                ye = yp - drop + 0.05
                emit_face_box(scene, fr, uc_e - 1.42 - si_ * 0.10, uc_e + 1.42 + si_ * 0.10, ye - 0.50, ye, 0.0, d_o + 0.40, "granite_de")
        # continuous roof parapet cap trims already from mapkit; add thin dark coping line
    # ── School forecourt: welded cobble plaza with granite borders in local (s,t) frame (off asphalt/buildings) ──
    def in_fc(s, t):
        return (0.35 <= s <= 21.2) and (-3.55 <= t <= 0.50)
    n_fc = paved_local_grid(scene, sw(0, 0), SU, SN, 0.0, 21.6, -3.8, 0.8, in_fc, step=1.5,
                            mat="cobble_cool_de", border_mat="granite_de", lift=0.075, pad_asp=0.16)
    stats["paving"] = stats.get("paving", 0) + n_fc
    # short paved walk linking forecourt east edge to the Sandbuschweg bus-stop path
    try:
        p_a = sw(21.3, -1.6); p_b = sw(25.0, -1.9)
        if emit_paved_strip(scene, [p_a, p_b], width=1.9, mat="cobble_cool_de", border_mat="granite_de", domain=domain):
            stats["paving"] = stats.get("paving", 0) + 3
    except Exception as e:
        print("  school walk err", e, flush=True)

    stats["heroes"] += 1
    return None


def add_vereinsheim(scene, domain, occupied, stats):
    """Vereinsheim (Building_DEHE06180000vhSi): 1-storey low clubhouse ~5.1 m, cream plaster, timber door."""
    cx, cz = 1617.4, -3730.7
    obb_c, oa, ang = min_area_obb([(1626.5, -3725.5), (1620.7, -3728.2), (1616.1, -3718.6), (1605.2, -3723.7),
                                   (1611.5, -3737.0), (1616.3, -3734.7), (1618.0, -3738.4), (1624.0, -3735.6),
                                   (1623.2, -3733.8), (1629.1, -3731.0)])
    fp = safe_footprint(scene, obb_c, min_area=40.0, pad=0.85) or ensure_ccw(obb_c)
    b = scene.add_building(fp, floors=1, floor_h=3.15, roof="hip", roof_mat="roof_clay_de",
                           wall_mat="plaster_cream_de", plinth_h=0.65, mask=False, collider=True,
                           name="ks069_vereinsheim")
    b.flush_faces()
    xs = [p[0] for p in fp]
    zs = [p[1] for p in fp]
    occupied.append((min(xs), max(xs), min(zs), max(zs)))
    for ei in range(4):
        fr = b.faces[str(ei)]
        Ln = fr["L"]
        if Ln < 3.0:
            continue
        nb = 3 if Ln > 12 else 2
        usable = Ln - 2.2
        for k in range(nb):
            uc = 1.1 + usable * (k + 0.5) / nb
            emit_window(scene, fr, uc, b.plinth_top_y + 0.95, 1.25, 1.45, "TimberDarkDE")
    # timber double door on long south-east face
    frd = max((b.faces[str(i)] for i in range(4)), key=lambda f: f["L"])
    uc = frd["L"] * 0.5
    emit_panel(scene, frd, uc - 0.85, uc + 0.85, b.plinth_top_y + 0.05, b.plinth_top_y + 2.25, 0.07, "TimberDarkDE")
    emit_panel(scene, frd, uc - 1.05, uc + 1.05, b.plinth_top_y + 2.25, b.plinth_top_y + 2.45, 0.09, "plinth_dark_de")
    stats["heroes"] += 1
    return b


# ---------------------------------------------------------------------------
# Street details / planting per block
# ---------------------------------------------------------------------------

def try_prop(scene, fn, x, z, domain, occupied, margin=2.2, pad=1.2, **kw):
    if not prop_ok(scene, x, z, domain, margin=margin, pad=pad):
        return False
    for x0, x1, z0, z1 in occupied:
        if x0 - 0.9 <= x <= x1 + 0.9 and z0 - 0.9 <= z <= z1 + 0.9:
            return False
    gy = gnd(scene, x, z)
    ys = [gy]
    fsb_ = getattr(scene, "fsb", None)
    for r_ in (0.0, 0.45, 0.85):
        for k_ in range(8 if r_ > 0 else 1):
            ang_ = k_ * math.pi / 4.0
            px_, pz_ = x + r_ * math.cos(ang_), z + r_ * math.sin(ang_)
            try:
                ys.append(float(fsb_.surface_y(px_, pz_, mode="max_ground")))
            except Exception:
                ys.append(gnd(scene, px_, pz_))
    base_y = min(ys) - 0.03
    try:
        fn(scene, (x, z), base_y=base_y, **kw)
        return True
    except Exception as e:
        print("  [prop err]", fn.__name__, x, z, e, flush=True)
        return False


def add_hedge_safe(scene, pts, domain, occupied, height=1.1, width=0.8, seed=1, tri_budget=None):
    """Short alpha-mask hedge on non-asphalt garden edges with flat local slope."""
    x0d, x1d, z0d, z1d = domain
    # sample polyline densely (0.8 m) and reject any point too close to asphalt/buildings/boundary
    samples = []
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(math.ceil(seg / 0.8)))
        for k in range(n + (1 if i == len(pts) - 2 else 0)):
            t = k / float(n)
            samples.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    gs = []
    for (x, z) in samples:
        if not (x0d + 3.0 <= x <= x1d - 3.0 and z0d + 3.0 <= z <= z1d - 3.0):
            return False
        if _covers_asphalt(scene, x, z, pad=1.9):
            return False
        for bx0, bx1, bz0, bz1 in occupied:
            if bx0 - 1.6 <= x <= bx1 + 1.6 and bz0 - 1.6 <= z <= bz1 + 1.6:
                return False
        gs.append(gnd(scene, x, z))
    if max(gs) - min(gs) > 0.75:
        return False
    if tri_budget is not None and scene.mesh.triangle_count() + len(samples) * 90 > tri_budget:
        return False
    try:
        scene.add_hedge(pts, height=height, width=width, style="privet_trimmed", seed=seed)
        return True
    except Exception as e:
        print("  [hedge err]", e, flush=True)
        return False


def add_hedge_safe_poly(scene, pts, domain, polys, height=1.1, width=0.8, seed=1, min_poly_dist=1.25):
    """Cycle 7: like add_hedge_safe but clears against exact footprint POLYGONS (not AABBs), so hedges
    inside the concave courtyard of an L-shaped building (NW hotel terraces) are accepted. Still requires
    non-asphalt, domain margin and flat ground. Returns True if emitted."""
    x0d, x1d, z0d, z1d = domain
    samples = []
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(math.ceil(seg / 0.8)))
        for k in range(n + (1 if i == len(pts) - 2 else 0)):
            t = k / float(n)
            samples.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    gs = []
    for (x, z) in samples:
        if not (x0d + 3.0 <= x <= x1d - 3.0 and z0d + 3.0 <= z <= z1d - 3.0):
            return False
        if _covers_asphalt(scene, x, z, pad=1.9):
            return False
        for poly in polys:
            if _pt_poly_dist(x, z, poly) < min_poly_dist:
                return False
        gs.append(gnd(scene, x, z))
    if max(gs) - min(gs) > 0.75:
        return False
    try:
        scene.add_hedge(pts, height=height, width=width, style="privet_trimmed", seed=seed)
        return True
    except Exception as e:
        print("  [hedge-poly err]", e, flush=True)
        return False


def safe_lamp_row(scene, pts_xz, domain, occupied, spacing=24.0, style="de_galv_led", height=7.6):
    """Place mapkit street lamps only at stations safely off asphalt on gentle ground."""
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    total = cum[-1]
    n_l = max(1, int(math.floor(total / max(6.0, float(spacing)))))
    stations = []
    for k in range(n_l + 1):
        s_t = k * (total / max(1, n_l)) if n_l > 0 else 0.0
        for i in range(len(pts) - 1):
            if cum[i] <= s_t <= cum[i + 1] or i == len(pts) - 2:
                seg = max(1e-6, cum[i + 1] - cum[i])
                t = max(0.0, min(1.0, (s_t - cum[i]) / seg))
                stations.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t,
                                 pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t))
                break
    placed = 0
    for (wx, wz) in stations:
        if not prop_ok(scene, wx, wz, domain, margin=2.6, pad=1.9):
            continue
        near_bld = False
        for bx0, bx1, bz0, bz1 in occupied:
            if bx0 - 2.0 <= wx <= bx1 + 2.0 and bz0 - 2.0 <= wz <= bz1 + 2.0:
                near_bld = True
                break
        if near_bld:
            continue
        # slope check across lamp footprint: max ground spread <= 0.22 m
        gs = [gnd(scene, wx + ox, wz + oz) for ox, oz in ((0, 0), (1.3, 0), (-1.3, 0), (0, 1.3), (0, -1.3),
                                                          (0.9, 0.9), (-0.9, 0.9), (0.9, -0.9), (-0.9, -0.9))]
        if max(gs) - min(gs) > 0.22:
            continue
        try:
            n_added = scene.add_lamp_row([(wx, wz)], style=style, height=height, min_dedup_m=11.0)
            placed += int(n_added or 0)
        except Exception as e:
            print("  [lamp err]", e, flush=True)
            continue
    return placed


def add_trees(scene, candidates, domain, occupied, species_pool, stats, max_count=20):
    placed = 0
    for (x, z, sp, sc_) in candidates:
        if placed >= max_count:
            break
        if not tree_ok(scene, x, z, domain, occupied, margin=2.8):
            continue
        # keep trees apart from each other (>= 7 m)
        ok = True
        for t in scene.tree_instances:
            tx = float(t.get("x", 0.0)); tz = float(t.get("z", 0.0))
            if math.hypot(tx - x, tz - z) < 6.5:
                ok = False
                break
        if not ok:
            continue
        try:
            scene.add_tree((x, z), species=sp, scale=sc_, yaw_deg=(placed * 61 + 17) % 360)
            placed += 1
        except Exception:
            pass
    stats["trees"] += placed
    return placed


def grid_candidates(scene, domain, occupied, step=22.0, jitter=7.0, seed=3, margin=4.0):
    """Deterministic jittered grid of tree candidate positions inside the block domain."""
    rng = random.Random(seed)
    x0, x1, z0, z1 = domain
    out = []
    nx = int((x1 - x0 - 2 * margin) / step)
    nz = int((z1 - z0 - 2 * margin) / step)
    for ix in range(max(1, nx)):
        for iz in range(max(1, nz)):
            for _try in range(2):
                x = x0 + margin + (ix + 0.5 + rng.uniform(-0.45, 0.45)) * step
                z = z0 + margin + (iz + 0.5 + rng.uniform(-0.45, 0.45)) * step
                if x0 + margin <= x <= x1 - margin and z0 + margin <= z <= z1 - margin:
                    out.append((x, z))
    rng.shuffle(out)
    return out


def add_crosswalk_rm(scene, p0, p1, width=3.1):
    """Crisp German zebra crossing flush on GM_ASPHALT (+0.018 m), clamped strictly to live asphalt."""
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 1.0:
        return 0
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    bar_u = 0.50
    pitch = 1.00
    n_stripes = max(2, min(6, int(L / pitch)))
    placed = 0
    for si in range(n_stripes):
        t = (si + 0.5) / n_stripes
        cx_ = x0 + dx * t
        cz_ = z0 + dz * t
        if not scene.is_asphalt(cx_, cz_):
            continue
        half_ext = 0.0
        for sgn in (1.0, -1.0):
            d = 0.0
            while d < width * 0.5 + 0.3:
                if not scene.is_asphalt(cx_ + vx * d * sgn, cz_ + vz * d * sgn):
                    break
                d += 0.14
            half_ext = d if sgn > 0 else min(half_ext, d)
        bar_v_half = min(width * 0.44, half_ext - 0.12)
        if bar_v_half < 0.55:
            continue
        w_pts = []
        ok = True
        for su in (-bar_u * 0.5, bar_u * 0.5):
            for sv in (-bar_v_half, bar_v_half):
                px = cx_ + ux * su + vx * sv
                pz = cz_ + uz * su + vz * sv
                if not scene.is_asphalt(px, pz):
                    ok = False
                    break
                ry = scene.road_y(px, pz)
                w_pts.append((px, ry + 0.019, pz))
            if not ok:
                break
        if not ok or len(w_pts) != 4:
            continue
        la = scene.to_local(*w_pts[0]); lb = scene.to_local(*w_pts[1])
        lc = scene.to_local(*w_pts[3]); ld = scene.to_local(*w_pts[2])
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        # ensure upward normal (local +Z)
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            pts = (la, ld, lc, lb)
        else:
            pts = (la, lb, lc, ld)
        idxs = [scene.mesh.add_vert(*pp) for pp in pts]
        scene.mesh.add_face(idxs, "RM_zebra_stripe", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        placed += 1
    return placed


def emit_nvv_flag(scene, wx, wz, yaw_deg=0.0):
    """Cycle 5: compact NVV Haltestelle timetable flag beside a bus shelter (pole + H panel + timetable board)."""
    gy = gnd(scene, wx, wz)
    # buried brushed-steel pole
    add_world_cyl(scene, wx, wz, gy - 0.45, gy + 3.05, 0.042, "GalvSteelDE", segs=6, cap_top=True)
    add_world_cyl(scene, wx, wz, gy - 0.15, gy + 0.13, 0.085, "plinth_dark_de", segs=6, cap_top=False)
    a = math.radians(yaw_deg)
    dxo, dzo = math.cos(a), math.sin(a)
    txp, tzp = -dzo, dxo
    # double-sided H flag panel (yellow/green Haltestelle), 0.72 x 0.24 m at 2.68..2.92
    key_h = scene.mat_bank.make_shop_sign_tex("H", bg_rgb=(246, 204, 32), fg_rgb=(18, 84, 52))
    uvc = [(0, 0), (1, 0), (1, 1), (0, 1)]
    for sgn in (1.0, -1.0):
        nx_ = dxo * sgn; nz_ = dzo * sgn
        px = wx + dxo * 0.055 * sgn; pz = wz + dzo * 0.055 * sgn
        fr = {"p0": (px - txp * 0.36 * sgn, pz - tzp * 0.36 * sgn), "ux": txp * sgn, "uz": tzp * sgn,
              "nx": nx_, "nz": nz_, "L": 0.72}
        emit_panel(scene, fr, 0.0, 0.72, gy + 2.66, gy + 2.92, 0.0, key_h, uv_rect=uvc)
        # NVV blue timetable box hanging under the flag, 0.36 wide x 0.50 tall
        fr2 = {"p0": (px - txp * 0.18 * sgn, pz - tzp * 0.18 * sgn), "ux": txp * sgn, "uz": tzp * sgn,
               "nx": nx_, "nz": nz_, "L": 0.36}
        emit_panel(scene, fr2, 0.0, 0.36, gy + 1.92, gy + 2.52, 0.0, "NVVBlueDE", uv_rect=uvc)
        emit_panel(scene, fr2, 0.035, 0.325, gy + 1.98, gy + 2.36, 0.012, "ConcreteLightDE", uv_rect=uvc)
        emit_panel(scene, fr2, 0.035, 0.325, gy + 2.39, gy + 2.47, 0.012, "ConcreteLightDE", uv_rect=uvc)
    return True


# Cycle 7: corner sidewalk arcs are emitted as genuine emit_sidewalk_chunk_smooth chunks (same
# BordsteinGranitDE curb ring + concrete_block_de paver top, welded to the real asphalt edge via radial scan),
# replacing the standalone paving pads that read as detached in C5/C6. Standalone zebra ramp pads stay off.
_ENABLE_CORNER_PAVING_PADS = True
_ENABLE_ZEBRA_RAMPS = True


def emit_junction_fillet(scene, domain, occupied, jx, jz, ang_deg, r0=3.0, r1=4.8, half_deg=22.0, segs=6, rings=2,
                         mat="concrete_block_de", lift=0.055, reach=2.0, sw_width=1.45):
    """Cycle 7: kerb-flush corner sidewalk arc. For each candidate half-span, scans the REAL asphalt boundary
    radially along segs+1 angular samples around (jx,jz), builds a smooth-grade arc polyline at
    (road_edge + 0.24 m) and emits it through emit_sidewalk_chunk_smooth (granite curb + paver walk).
    Rejects any sample that overlaps asphalt/buildings, exceeds grade limits, or fails the audit curb gate."""
    if not _ENABLE_CORNER_PAVING_PADS:
        return 0
    dx0, dx1, dz0, dz1 = domain
    segs = 6
    for hd in (half_deg, half_deg * 1.25, half_deg * 0.8, half_deg * 1.5, half_deg * 0.64, half_deg * 0.5):
        if hd > 40.0:
            continue
        edges = []
        ok = True
        for j in range(segs + 1):
            th = math.radians(ang_deg + hd - 2.0 * hd * j / float(segs))
            last = None
            gap = 0
            started = False
            for k in range(0, 121):
                d = k * 0.05
                a_ = is_asphalt(scene.fsb, jx + math.cos(th) * d, jz + math.sin(th) * d)
                if a_:
                    started = True
                    last = d
                    gap = 0
                elif started:
                    gap += 1
                    if gap >= 2:
                        break
                elif d > 0.8:
                    ok = False
                    break
            if not ok or last is None or last < 0.55 or last > 4.6:
                ok = False
                break
            edges.append(last + 0.24)
        if not ok:
            continue
        for j in range(1, segs + 1):
            edges[j] = min(max(edges[j], edges[j - 1] - 0.42), edges[j - 1] + 0.42)
        pts = []
        for j in range(segs + 1):
            th = math.radians(ang_deg + hd - 2.0 * hd * j / float(segs))
            pts.append((jx + math.cos(th) * edges[j], jz + math.sin(th) * edges[j]))
        valid = True
        for j, (px, pz) in enumerate(pts):
            th = math.radians(ang_deg + hd - 2.0 * hd * j / float(segs))
            nx_, nz_ = math.cos(th), math.sin(th)
            if not (dx0 + 1.2 <= px <= dx1 - 1.2 and dz0 + 1.2 <= pz <= dz1 - 1.2):
                valid = False
                break
            for dd in (0.0, 0.10, 0.20, 0.55, 1.0, sw_width):
                qx, qz = px + nx_ * dd, pz + nz_ * dd
                if _covers_asphalt(scene, qx, qz, pad=0.03):
                    valid = False
                    break
                if dd >= 0.15:
                    for bx0, bx1, bz0, bz1 in occupied:
                        if bx0 - 0.40 <= qx <= bx1 + 0.40 and bz0 - 0.40 <= qz <= bz1 + 0.40:
                            valid = False
                            break
                    if not valid:
                        break
            if not valid:
                break
        if not valid:
            continue
        raw = [gnd(scene, p[0], p[1]) for p in pts]
        n = len(raw)
        if n >= 6:
            pad = [raw[0], 2.0 * raw[0] - raw[1]] + list(raw) + [2.0 * raw[-1] - raw[-2], raw[-1]]
            w = [0.08, 0.18, 0.48, 0.18, 0.08]
            sm = [sum(w[t] * pad[k + t] for t in range(5)) for k in range(n)]
        else:
            sm = list(raw)
        drift = max(abs(sm[k] - raw[k]) for k in range(n))
        dmax = max(abs(sm[k + 1] - sm[k]) for k in range(n - 1))
        if dmax > 0.044 or drift > 0.10:
            continue
        yt = [y + 0.12 for y in sm]
        # Cycle 9: crossfall outer-lip arcs. On steep/crowned corners the flat paver slab used to float
        # over the falling bank (bismarck 590,-3877.4; emmaus 939.9,-4323.4; doenche_sued/nord corners).
        # Tilt the paver walk from the level granite curb edge down to (terrain + 0.05) on the outer lip,
        # smooth along the arc, and reject only if the drop/slope/gap is unsafe (visual plank risk).
        g_outer = []
        g_mid = []
        for j, (px, pz) in enumerate(pts):
            th = math.radians(ang_deg + hd - 2.0 * hd * j / float(segs))
            nx_, nz_ = math.cos(th), math.sin(th)
            g_outer.append(gnd(scene, px + nx_ * sw_width, pz + nz_ * sw_width))
            g_mid.append(gnd(scene, px + nx_ * 0.80, pz + nz_ * 0.80))
        y_lip = [yt[j] - 0.03 for j in range(n)]
        yo_raw = [max(y_lip[j] - 0.48, min(y_lip[j], g_outer[j] + 0.05)) for j in range(n)]
        yo = list(yo_raw)
        for j in range(1, n - 1):
            yo[j] = 0.25 * yo_raw[j - 1] + 0.50 * yo_raw[j] + 0.25 * yo_raw[j + 1]
        drops = [y_lip[j] - yo[j] for j in range(n)]
        lip_gap = max(yo[j] - g_outer[j] for j in range(n))
        mid_gap = max((y_lip[j] + (yo[j] - y_lip[j]) * (0.60 / max(1e-3, sw_width - 0.20))) - g_mid[j] for j in range(n))
        slope_max = max(drops) / max(1e-3, sw_width - 0.20)
        if max(drops) > 0.48 or lip_gap > 0.14 or mid_gap > 0.30 or slope_max > 0.38:
            print(f"  [arc] ({jx:.1f},{jz:.1f})@{ang_deg:.0f} hd={hd:.1f} crossfall-guard skip "
                  f"(drop={max(drops):.2f} lip={lip_gap:.2f} mid={mid_gap:.2f})", flush=True)
            continue
        ok_audit, _st, _cv = _chunk_curb_audit_ok(pts, yt)
        if not ok_audit:
            continue
        emit_sidewalk_chunk_smooth(scene, pts, yt, sidewalk_w=sw_width, outer_y=yo)
        print(f"  [arc] ({jx:.1f},{jz:.1f})@{ang_deg:.0f} OK hd={hd:.1f} crossfall={max(drops):.2f}m", flush=True)
        return 1
    print(f"  [arc] ({jx:.1f},{jz:.1f})@{ang_deg:.0f} MISS", flush=True)
    return 0


def emit_zebra_ramp(scene, p_end, out_x, out_z, width=3.0, sw_width=1.45, occupied=(), domain=None, nst=6, lift=0.126):
    """Cycle 8: zebra kerb taper stub emitted as a genuine emit_sidewalk_chunk_smooth chunk spanning the
    crossing width. Each station traces the REAL asphalt edge along the crossing axis and sits at
    (edge + 0.24 m) along the curb line, so the granite curb ring + paver top run flush along the road edge
    across the crossing mouth. Stations are grade-smoothed and audit-checked like street sidewalks.
    Returns 1 if emitted."""
    if not _ENABLE_ZEBRA_RAMPS:
        return 0
    if domain is None:
        return 0
    dx0, dx1, dz0, dz1 = domain
    ol = math.hypot(out_x, out_z) or 1.0
    ox, oz = out_x / ol, out_z / ol
    tx, tz = -oz, ox
    st_u = [-width * 0.5 + width * j / float(nst - 1) for j in range(nst)]
    edges = []
    for j in range(nst):
        u = st_u[j]
        bx, bz = p_end[0] + tx * u, p_end[1] + tz * u
        last = None
        gap = 0
        started = False
        for k in range(0, 101):
            d = -0.9 + k * 0.05
            a_ = is_asphalt(scene.fsb, bx + ox * d, bz + oz * d)
            if a_:
                started = True
                last = d
                gap = 0
            elif started:
                gap += 1
                if gap >= 2:
                    break
        if last is None or last < -0.8 or last > 4.4:
            return 0
        edges.append(last + 0.24)
    for j in range(1, nst):
        edges[j] = min(max(edges[j], edges[j - 1] - 0.30), edges[j - 1] + 0.30)
    # path direction (oz, -ox) gives right-hand normal (-dz, dx) = (ox, oz) (outward from carriageway)
    pts = []
    for j in range(nst - 1, -1, -1):
        u = st_u[j]
        bx, bz = p_end[0] + tx * u, p_end[1] + tz * u
        pts.append((bx + ox * edges[j], bz + oz * edges[j]))
    for (px, pz) in pts:
        if not (dx0 + 1.2 <= px <= dx1 - 1.2 and dz0 + 1.2 <= pz <= dz1 - 1.2):
            return 0
        for dd in (0.0, 0.10, 0.20, 0.55, 1.0, sw_width):
            qx, qz = px + ox * dd, pz + oz * dd
            if _covers_asphalt(scene, qx, qz, pad=0.03):
                return 0
            if dd >= 0.15:
                for bb_ in (occupied or ()):
                    bx0, bx1, bz0, bz1 = bb_[:4]
                    if bx0 - 0.40 <= qx <= bx1 + 0.40 and bz0 - 0.40 <= qz <= bz1 + 0.40:
                        return 0
    raw = [gnd(scene, p[0], p[1]) for p in pts]
    n = len(raw)
    pad = [raw[0], 2.0 * raw[0] - raw[1]] + list(raw) + [2.0 * raw[-1] - raw[-2], raw[-1]]
    w = [0.08, 0.18, 0.48, 0.18, 0.08]
    sm = [sum(w[t] * pad[k + t] for t in range(5)) for k in range(n)]
    dmax = max(abs(sm[k + 1] - sm[k]) for k in range(n - 1))
    drift = max(abs(sm[k] - raw[k]) for k in range(n))
    if dmax > 0.044 or drift > 0.10:
        return 0
    yt = [y + lift for y in sm]
    ok_a, _st, _cv = _chunk_curb_audit_ok(pts, yt)
    if not ok_a:
        return 0
    emit_sidewalk_chunk_smooth(scene, pts, yt, sidewalk_w=sw_width)
    return 1


def add_crosswalk_with_ramps(scene, p0, p1, width=3.0, occupied=(), domain=None):
    """Zebra crossing flush on asphalt + kerb taper stubs (sidewalk chunks) at both ends."""
    n = add_crosswalk_rm(scene, p0, p1, width=width)
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dz) or 1.0
    ux, uz = dx / L, dz / L
    r = emit_zebra_ramp(scene, p0, -ux, -uz, width=width, occupied=occupied, domain=domain)
    r += emit_zebra_ramp(scene, p1, ux, uz, width=width, occupied=occupied, domain=domain)
    print(f"  [stub] {p0}->{p1} r={r}", flush=True)
    return n, r


def add_road_sidewalks(scene, key, domain, occupied, stats):
    """Cycle 3: dense smoothed sidewalk/curb chunks along every paved village street."""
    bud = SIDEWALK_CAPS.get(key, 1800)
    placed = add_smooth_sidewalks(scene, key, domain, occupied, stats, max_len=30.0, min_len=5.0, tri_budget=bud)
    # Cycle 5: relaxed fallback pass closing short steep-lane gaps on sparsely covered blocks
    rb = SIDEWALK_RELAX_CAPS.get(key, 0)
    if rb > 0:
        placed += add_smooth_sidewalks(scene, key, domain, occupied, stats, max_len=16.0, min_len=3.2,
                                       tri_budget=rb, bld_pad=0.15, asp_pad=0.02, min_run=2, sw_width=1.28)
    return placed


def _tree_fill(scene, cands, domain, occupied, stats, max_count, step=22.0, jitter=8.0, seed=101, margin=5.0):
    sp_pool = ["linden", "oak", "birch", "conifer"]
    for gx, gz in grid_candidates(scene, domain, occupied, step=step, jitter=jitter, seed=seed, margin=margin):
        cands.append((gx, gz, sp_pool[len(cands) % 4], 0.86 + 0.06 * (len(cands) % 3)))
    return add_trees(scene, cands, domain, occupied, sp_pool, stats, max_count=max_count)


def add_block_details(scene, key, domain, occupied, stats, tri_limit=19500):
    margin = 2.4
    # ── Cycle 3: dense round-robin smooth granite curbs + paver sidewalks across every paved village street ──
    add_road_sidewalks(scene, key, domain, occupied, stats)

    # ======================================================================================
    # N BLOCKS (north row, z >= -3870)
    # ======================================================================================
    if key == "ks069_hotel_nordwest":
        # Hotel NW (way/207836720) / Dornbergrand north-west slope
        # ── Cycle 4: terraced hillside courtyard replacing bare grass under dark plinth walls ──
        # Local frame along the 39.1 m south wing frontage (D -> E): Uc along facade, N outward.
        Dp = (463.19, -3690.56); Ep = (431.53, -3667.59)
        Lh = math.hypot(Ep[0] - Dp[0], Ep[1] - Dp[1])
        Uc = ((Ep[0] - Dp[0]) / Lh, (Ep[1] - Dp[1]) / Lh)
        Nc = (0.587, 0.809)

        def wh(s_, t_):
            return (Dp[0] + Uc[0] * s_ + Nc[0] * t_, Dp[1] + Uc[1] * s_ + Nc[1] * t_)

        def in_terrace_a(s_, t_):
            return (4.20 <= s_ <= 27.40) and (1.10 <= t_ <= 3.30)

        def in_terrace_b(s_, t_):
            return (6.80 <= s_ <= 25.60) and (4.40 <= t_ <= 6.30)

        n_ha = paved_local_grid(scene, Dp, Uc, Nc, 4.0, 27.6, 1.0, 3.4, in_terrace_a, step=1.2,
                                mat="concrete_block_de", border_mat="granite_de", lift=0.085, pad_asp=0.20)
        n_hb = paved_local_grid(scene, Dp, Uc, Nc, 6.6, 25.8, 4.3, 6.5, in_terrace_b, step=1.4,
                                mat="block_warm_de", border_mat="granite_de", lift=0.085, pad_asp=0.20)
        stats["paving"] = stats.get("paving", 0) + n_ha + n_hb
        # low sandstone retaining wall along downhill edges of both terraces + piers, stair opening
        emit_wall_runs_local(scene, Dp, Uc, Nc, [
            ((4.30, 3.28), (12.60, 3.28), 0.0, -1.0),
            ((16.60, 3.28), (27.35, 3.28), 0.0, -1.0),
            ((6.95, 6.28), (25.55, 6.28), 0.0, -1.0),
            ((4.28, 1.14), (4.28, 3.20), 1.0, 0.0),
            ((27.32, 1.14), (27.32, 3.20), -1.0, 0.0),
        ], height=0.70, thick=0.26, panel_len=3.8, mat="stone_wall_de", cap_mat="ConcreteLightDE")
        # granite stair flight connecting terrace B down to terrace A through the wall gap (12.6..16.6 m)
        for si_ in range(3):
            s_a = 12.75 + si_ * 1.26
            px, pz = wh(s_a + 0.62, 3.72)
            gy = gnd(scene, px, pz)
            obb_box(scene, px, pz, -36.0, 1.28, 0.95, gy - 0.55, gy + 0.22 - si_ * 0.04, "granite_de", skip_bottom=False, uv_scale=0.8)
        # courtyard garden furniture on terrace B (planters, lite benches, bike rack, lanterns)
        for (s_, t_, yw_, sd_) in ((8.6, 5.15, 0.4, 41), (14.4, 5.55, 1.1, 46), (22.8, 5.25, 0.7, 47),
                                    (11.4, 4.95, 0.9, 52), (18.4, 4.95, 0.5, 53), (25.0, 5.55, 0.2, 54)):
            px, pz = wh(s_, t_)
            try_prop(scene, furniture_de.add_hex_concrete_planter, px, pz, domain, occupied, yaw=yw_, with_shrub=True, seed=sd_, pad=0.85, margin=2.0)
        for (s_, t_, yw_) in ((11.4, 5.55, -36.0), (18.2, 5.55, -36.0), (24.6, 4.95, 54.0), (16.1, 5.95, -36.0)):
            px, pz = wh(s_, t_)
            if prop_ok(scene, px, pz, domain, margin=2.0, pad=0.85):
                emit_park_bench_lite(scene, px, pz, yaw_deg=yw_, length=1.7)
                stats["props"] += 1
        px, pz = wh(22.6, 4.90)
        if prop_ok(scene, px, pz, domain, margin=2.0, pad=0.85):
            emit_bike_rack(scene, px, pz, yaw_deg=-36.0, hoops=4, spacing=0.72)
            stats["props"] += 1
        # terrace A: planters + benches along long facade
        for (s_, t_, yw_, sd_) in ((7.2, 2.20, 0.3, 48), (15.2, 2.20, 0.8, 49), (24.2, 2.20, 0.5, 50),
                                    (11.2, 2.65, 0.6, 55), (19.7, 2.65, 0.1, 56)):
            px, pz = wh(s_, t_)
            try_prop(scene, furniture_de.add_hex_concrete_planter, px, pz, domain, occupied, yaw=yw_, with_shrub=True, seed=sd_, pad=0.85, margin=2.0)
        # Hotel entrance / parking furniture (west parking apron)
        try_prop(scene, furniture_de.add_german_park_bench, 425.0, -3670.0, domain, occupied, yaw=0.9, length=1.8)
        try_prop(scene, furniture_de.add_hex_concrete_planter, 481.5, -3710.5, domain, occupied, yaw=0.2, with_shrub=True, seed=44)
        try_prop(scene, furniture_de.add_hex_concrete_planter, 487.5, -3721.0, domain, occupied, yaw=0.5, with_shrub=True, seed=45, pad=1.0)
        emit_junction_fillet(scene, domain, occupied, 672.4, -3622.6, 225.0, r0=2.6, r1=4.6, half_deg=22.0)
        try_prop(scene, furniture_de.add_hex_concrete_planter, 467.0, -3726.0, domain, occupied, yaw=0.1, with_shrub=True, seed=46, pad=1.0)
        try_prop(scene, furniture_de.add_stvo_bollard, 423.2, -3672.2, domain, occupied, yaw=0.0, style="drop_post")
        try_prop(scene, furniture_de.add_stvo_bollard, 481.0, -3709.5, domain, occupied, yaw=0.0, style="drop_post")
        # Stops & signs
        try_prop(scene, furniture_de.add_nvv_stop_pylon, 630.0, -3881.8, domain, occupied, yaw=2.9)
        try_prop(scene, furniture_de.add_nvv_stop_pylon, 606.73, -3893.06, domain, occupied, yaw=1.5)
        try_prop(scene, furniture_de.add_nvv_stop_pylon, 633.7, -3921.6, domain, occupied, yaw=0.2)
        emit_stvo_sign_clean(scene, 484.0, -3722.0, yaw_deg=35.0, code="Z205", height=2.2, domain=domain, occupied=occupied)
        emit_stvo_sign_clean(scene, 416.0, -3695.0, yaw_deg=145.0, code="Z274-30", height=2.2, domain=domain, occupied=occupied)
        emit_stvo_sign_clean(scene, 675.5, -3954.0, yaw_deg=40.0, code="Z350", height=2.25, domain=domain, occupied=occupied)
        emit_stvo_sign_clean(scene, 668.0, -3946.0, yaw_deg=220.0, code="Z205", height=2.2, domain=domain, occupied=occupied)
        # ── Hotel parking bays + parked cars ──
        try:
            hbay1 = rect_local(424.0, -3720.0, 30.0, 9.0, 4.6)
            hbay2 = rect_local(446.0, -3702.0, -30.0, 9.0, 4.6)
            scene.add_parking_bay(hbay1, bays=2, angle_deg=90, surface="granite_de", with_cars=False)
            scene.add_parking_bay(hbay2, bays=2, angle_deg=90, surface="granite_de", with_cars=False)
            for (x, z, yw, st, pm) in (
                (422.2, -3720.4, 120.0, "wagon", "CarSilverLiteDE"),
                (425.8, -3719.6, 120.0, "sedan", "CarBlueLiteDE"),
                (445.43, -3703.0, 60.0, "sedan", "CarGraphiteLiteDE"),
                (446.57, -3701.0, 60.0, "wagon", "CarWhiteLiteDE"),
            ):
                add_parked_car_lite(scene, x, z, yw, style=st, paint_mat=pm)
                stats["cars"] = stats.get("cars", 0) + 1
        except Exception as e:
            print("  hotel parking err", e, flush=True)
        # hedges + lamps
        # Cycle 5/6: low clipped hedge rows masking the stepped retaining walls on terraces A & B
        # Cycle 7: poly-aware hedges inside the L-hotel courtyard (the AABB check in add_hedge_safe rejected these)
        hotel_fp_poly_ = [(472.73, -3716.48), (484.62, -3698.12), (466.05, -3686.15), (463.19, -3690.56),
                          (431.53, -3667.59), (419.47, -3677.86), (436.79, -3695.55)]
        for (u0_, u1_, t_, sd_, hh_, ww_) in ((6.9, 15.0, 6.55, 195, 0.95, 0.78), (15.0, 25.3, 6.55, 208, 0.95, 0.78),
                                              (4.5, 8.4, 3.42, 203, 0.88, 0.74), (8.4, 12.4, 3.42, 205, 0.88, 0.74),
                                              (16.8, 22.0, 3.42, 206, 0.86, 0.72), (22.0, 27.2, 3.42, 207, 0.86, 0.72)):
            nseg_ = max(1, int(math.ceil((u1_ - u0_) / 1.2)))
            hpts_ = [wh(u0_ + (u1_ - u0_) * (k / float(nseg_)), t_) for k in range(nseg_ + 1)]
            add_hedge_safe_poly(scene, hpts_, domain, [hotel_fp_poly_], height=hh_, width=ww_, seed=sd_)
        add_hedge_safe(scene, [(436.0, -3668.0), (446.0, -3674.0)], domain, occupied, height=1.2, width=0.85, seed=41, tri_budget=tri_limit)
        add_hedge_safe(scene, [(496.0, -3742.0), (508.0, -3748.0)], domain, occupied, height=1.15, width=0.85, seed=43, tri_budget=tri_limit)
        add_hedge_safe(scene, [(576.2, -3569.3), (568.6, -3565.3)], domain, occupied, height=1.2, width=0.9, seed=189, tri_budget=tri_limit)
        add_hedge_safe(scene, [(549.1, -3657.6), (561.9, -3650.8)], domain, occupied, height=1.15, width=0.88, seed=190, tri_budget=tri_limit)
        safe_lamp_row(scene, [(404.0, -3675.0), (413.0, -3672.0), (436.0, -3686.0), (460.0, -3700.0), (480.0, -3721.0)], domain, occupied, spacing=22.0, height=7.8)
        # West-slope dense Habichtswald forest edge (native trees = 0 GLB tris): explicit + jittered grid
        cands = [
            (412.0, -3648.0, "linden", 0.9), (438.0, -3652.0, "oak", 0.92), (458.0, -3658.0, "birch", 0.84),
            (492.0, -3670.0, "linden", 0.9), (522.0, -3712.0, "linden", 0.9), (488.0, -3742.0, "conifer", 0.92),
            (446.0, -3738.0, "oak", 0.9), (410.0, -3742.0, "linden", 0.9), (438.0, -3782.0, "birch", 0.84),
            (496.0, -3772.0, "oak", 0.9), (556.0, -3766.0, "linden", 0.88), (602.0, -3732.0, "conifer", 0.92),
            (548.0, -3692.0, "oak", 0.9), (592.0, -3832.0, "linden", 0.9), (534.0, -3842.0, "birch", 0.84),
            (452.0, -3846.0, "oak", 0.92), (412.0, -3822.0, "linden", 0.88), (504.0, -3810.0, "conifer", 0.92),
            (476.0, -3816.0, "birch", 0.86), (530.0, -3790.0, "oak", 0.9), (580.0, -3788.0, "linden", 0.88),
            (628.0, -3766.0, "oak", 0.9), (668.0, -3742.0, "linden", 0.88), (700.0, -3712.0, "conifer", 0.9),
            (478.0, -3860.0, "linden", 0.88), (416.0, -3862.0, "oak", 0.9), (510.0, -3850.0, "birch", 0.84),
            (658.0, -3840.0, "oak", 0.9), (716.0, -3802.0, "linden", 0.88), (744.0, -3752.0, "conifer", 0.92),
            (724.0, -3842.0, "oak", 0.9), (688.0, -3782.0, "birch", 0.84), (610.0, -3628.0, "linden", 0.88),
            (552.0, -3616.0, "oak", 0.9), (492.0, -3610.0, "conifer", 0.9), (742.0, -3612.0, "linden", 0.88),
            (704.0, -3666.0, "oak", 0.9), (668.0, -3642.0, "birch", 0.84), (578.0, -3660.0, "linden", 0.88),
            (420.0, -3602.0, "oak", 0.9), (456.0, -3578.0, "linden", 0.88), (520.0, -3572.0, "birch", 0.84),
        ]
        # Cycle 3: denser Habichtswald west-slope coverage (target 150+ native trees in this block)
        extra_west = [
            (406.0, -3662.0, "linden", 0.92), (424.0, -3670.0, "oak", 0.9), (466.0, -3668.0, "birch", 0.86),
            (506.0, -3678.0, "linden", 0.9), (540.0, -3704.0, "conifer", 0.92), (566.0, -3742.0, "oak", 0.88),
            (520.0, -3748.0, "linden", 0.9), (470.0, -3758.0, "birch", 0.86), (428.0, -3768.0, "oak", 0.9),
            (404.0, -3792.0, "conifer", 0.92), (468.0, -3798.0, "linden", 0.88), (570.0, -3778.0, "oak", 0.88),
            (616.0, -3792.0, "birch", 0.84), (648.0, -3812.0, "linden", 0.88), (576.0, -3820.0, "conifer", 0.9),
            (486.0, -3832.0, "oak", 0.9), (430.0, -3844.0, "linden", 0.88), (548.0, -3852.0, "birch", 0.84),
            (620.0, -3856.0, "oak", 0.9), (690.0, -3830.0, "linden", 0.88), (734.0, -3782.0, "conifer", 0.92),
            (748.0, -3720.0, "oak", 0.88), (680.0, -3646.0, "linden", 0.88), (636.0, -3608.0, "oak", 0.9),
            (586.0, -3588.0, "birch", 0.84), (528.0, -3590.0, "linden", 0.88), (448.0, -3596.0, "oak", 0.9),
            (412.0, -3622.0, "conifer", 0.9), (552.0, -3640.0, "oak", 0.88), (504.0, -3628.0, "linden", 0.88),
        ]
        cands.extend(extra_west)
        _tree_fill(scene, cands, domain, occupied, stats, max_count=156, step=16.0, jitter=6.5, seed=103, margin=4.0)

    elif key == "ks069_dorf_nord":
        # Village core north: stops, bookcase, post box, planters, benches, signs, garden fences, hedges
        try_prop(scene, furniture_de.add_nvv_stop_pylon, 982.0, -3996.4, domain, occupied, yaw=0.45)
        emit_nvv_flag(scene, 987.8, -3990.5, yaw_deg=129.0)
        stats["props"] += 1
        try_prop(scene, furniture_de.add_nvv_stop_pylon, 963.6, -3993.8, domain, occupied, yaw=2.7)
        # Forecourt street furniture north edge (belongs to village core north of church)
        if prop_ok(scene, 969.0, -4007.6, domain, margin=2.0, pad=0.8):
            emit_park_bench_lite(scene, 969.0, -4007.6, yaw_deg=90.0, length=1.7)
            stats["props"] += 1
        try_prop(scene, furniture_de.add_deutsche_post_box, 962.0, -3974.0, domain, occupied, yaw=0.6)
        try_prop(scene, furniture_de.add_stvo_bollard, 986.0, -4003.0, domain, occupied, yaw=0.2, style="drop_post")
        emit_stvo_sign_clean(scene, 962.8, -3990.6, yaw_deg=200.0, code="H", height=2.55, domain=domain, occupied=occupied)
        emit_stvo_sign_clean(scene, 965.5, -3986.5, yaw_deg=25.0, code="Z274-30", height=2.2, domain=domain, occupied=occupied)
        emit_stvo_sign_clean(scene, 1018.5, -3938.5, yaw_deg=-45.0, code="Z274-30", height=2.2, domain=domain, occupied=occupied)
        emit_stvo_sign_clean(scene, 943.0, -4015.5, yaw_deg=120.0, code="Z350", height=2.25, domain=domain, occupied=occupied)
        add_crosswalk_with_ramps(scene, (943.6, -4029.9), (939.9, -4025.5), width=3.0, occupied=occupied, domain=domain)
        add_crosswalk_with_ramps(scene, (797.59, -3750.29), (803.01, -3748.52), width=3.0, occupied=occupied, domain=domain)
        emit_junction_fillet(scene, domain, occupied, 829.6, -3842.2, 195.0, r0=2.6, r1=4.4, half_deg=22.0)
        emit_junction_fillet(scene, domain, occupied, 881.9, -3794.9, 105.0, r0=2.6, r1=4.4, half_deg=22.0)
        # hedges (verified safe lines)
        add_hedge_safe(scene, [(1004.5, -3988.0), (1014.0, -3982.0)], domain, occupied, height=1.2, width=0.85, seed=12, tri_budget=tri_limit)
        add_hedge_safe(scene, [(942.0, -3779.4), (951.3, -3778.8)], domain, occupied, height=1.1, width=0.85, seed=191, tri_budget=tri_limit)
        add_hedge_safe(scene, [(909.7, -3726.1), (898.0, -3725.4)], domain, occupied, height=1.1, width=0.85, seed=192, tri_budget=tri_limit)
        add_hedge_safe(scene, [(880.0, -3740.0), (892.0, -3736.0)], domain, occupied, height=1.1, width=0.82, seed=202, tri_budget=tri_limit)
        for fx, fz, fyaw in ((984.5, -3958.0, -44.0), (920.0, -3928.0, 30.0), (1006.0, -3972.0, -40.0)):
            if prop_ok(scene, fx, fz, domain, pad=1.2):
                try:
                    emit_simple_tree_stake(scene, fx, fz, yaw_deg=fyaw)
                    stats["props"] += 1
                except Exception:
                    pass
        safe_lamp_row(scene, [(942.0, -4011.0), (968.0, -4003.0), (985.0, -3985.0), (1003.0, -3966.6), (1010.0, -3958.0)], domain, occupied, spacing=24.0, height=7.6)
        if prop_ok(scene, 985.0, -3924.0, domain, margin=2.0, pad=0.9):
            emit_park_bench_lite(scene, 985.0, -3924.0, yaw_deg=20.0, length=1.7)
            stats["props"] += 1
        if prop_ok(scene, 898.5, -3939.0, domain, margin=2.0, pad=0.9):
            emit_park_bench_lite(scene, 898.5, -3939.0, yaw_deg=110.0, length=1.7)
            stats["props"] += 1
        cands = [
            (972.0, -3990.0, "linden", 0.95), (996.0, -4001.0, "oak", 0.9), (1012.0, -4014.0, "linden", 0.88),
            (942.0, -3988.0, "birch", 0.85), (921.0, -3964.0, "linden", 0.92), (886.0, -3922.0, "oak", 0.95),
            (1018.0, -3946.0, "conifer", 0.95), (998.0, -3918.0, "linden", 0.9), (812.0, -3856.0, "oak", 0.9),
            (842.0, -3902.0, "birch", 0.85), (872.0, -3952.0, "linden", 0.9), (912.0, -3912.0, "conifer", 0.92),
            (945.0, -3860.0, "oak", 0.9), (978.0, -3852.0, "linden", 0.88), (1012.0, -3878.0, "birch", 0.84),
            (1016.0, -3792.0, "linden", 0.9), (984.0, -3772.0, "oak", 0.92), (942.0, -3788.0, "conifer", 0.9),
            (898.0, -3812.0, "linden", 0.9), (856.0, -3792.0, "oak", 0.9), (816.0, -3782.0, "birch", 0.84),
            (784.0, -3726.0, "conifer", 0.94), (842.0, -3712.0, "linden", 0.88), (902.0, -3702.0, "oak", 0.9),
            (962.0, -3718.0, "linden", 0.9), (1020.0, -3698.0, "oak", 0.92), (1004.0, -3632.0, "conifer", 0.9),
            (944.0, -3642.0, "linden", 0.88), (884.0, -3616.0, "birch", 0.84), (824.0, -3602.0, "oak", 0.9),
            (792.0, -3562.0, "linden", 0.9), (866.0, -3558.0, "conifer", 0.9), (932.0, -3562.0, "oak", 0.9),
            (998.0, -3568.0, "linden", 0.88), (1022.0, -3534.0, "birch", 0.82), (960.0, -3522.0, "linden", 0.9),
            (920.0, -3680.0, "oak", 0.9), (840.0, -3600.0, "linden", 0.88),
        ]
        _tree_fill(scene, cands, domain, occupied, stats, max_count=46, step=24.0, jitter=8.0, seed=101, margin=5.0)

    elif key == "ks069_schule_west":
        # Schule Brasselsberg (way/318297394) & Sandbuschweg
        try_prop(scene, furniture_de.add_nvv_stop_pylon, 1178.8, -3685.2, domain, occupied, yaw=0.4, pad=1.0)
        emit_nvv_flag(scene, 1179.6, -3690.4, yaw_deg=131.0)
        stats["props"] += 1
        try_prop(scene, furniture_de.add_nvv_stop_pylon, 1226.4, -3624.1, domain, occupied, yaw=2.8)
        if prop_ok(scene, 1176.0, -3688.0, domain, pad=2.2):
            try:
                scene.add_bus_shelter((1176.0, -3688.0), yaw=114.0, bays=2, style="de_glass_dark")
                stats["props"] += 1
            except Exception as e:
                print("  shelter err", e, flush=True)
        add_hedge_safe(scene, [(1137.7, -3634.4), (1125.6, -3628.6)], domain, occupied, height=1.1, width=0.85, seed=193, tri_budget=tri_limit)
        add_hedge_safe(scene, [(1080.5, -3640.0), (1069.8, -3638.6)], domain, occupied, height=1.1, width=0.85, seed=194, tri_budget=tri_limit)
        # School forecourt: lite benches, planter, bike racks
        for bx_, bz_, byw_ in ((1150.6, -3694.4, -30.0), (1147.6, -3697.6, 60.0)):
            if prop_ok(scene, bx_, bz_, domain, margin=2.0, pad=1.0):
                emit_park_bench_lite(scene, bx_, bz_, yaw_deg=byw_, length=1.75)
                stats["props"] += 1
        try_prop(scene, furniture_de.add_hex_concrete_planter, 1149.2, -3695.2, domain, occupied, yaw=0.3, with_shrub=True, seed=51, pad=1.0)
        try_prop(scene, furniture_de.add_stvo_bollard, 1146.9, -3696.6, domain, occupied, yaw=0.0, style="drop_post")
        try_prop(scene, furniture_de.add_stvo_bollard, 1144.6, -3698.9, domain, occupied, yaw=0.0, style="drop_post")
        for rx_, rz_, ryw_, ho_ in ((1146.8, -3699.5, -120.0, 4), (1152.3, -3691.7, -120.0, 3)):
            if prop_ok(scene, rx_, rz_, domain, margin=2.0, pad=1.0):
                emit_bike_rack(scene, rx_, rz_, yaw_deg=ryw_, hoops=ho_, spacing=0.72)
                stats["props"] += 1
        # School parking bay + 2 parked cars
        try:
            sbay = rect_local(1178.0, -3682.0, 90.0, 9.2, 4.8)
            scene.add_parking_bay(sbay, bays=2, angle_deg=90, surface="block_warm_de", with_cars=False)
            add_parked_car_lite(scene, 1177.4, -3683.9, 0.0, style="wagon", paint_mat="CarSilverLiteDE")
            add_parked_car_lite(scene, 1178.6, -3680.1, 0.0, style="sedan", paint_mat="CarRedLiteDE")
            stats["cars"] = stats.get("cars", 0) + 2
        except Exception as e:
            print("  school parking err", e, flush=True)
        emit_stvo_sign_clean(scene, 1180.5, -3688.5, yaw_deg=280.0, code="H", height=2.55, domain=domain, occupied=occupied)
        emit_stvo_sign_clean(scene, 1148.0, -3676.0, yaw_deg=70.0, code="Z205", height=2.2, domain=domain, occupied=occupied)
        emit_stvo_sign_clean(scene, 1230.0, -3620.0, yaw_deg=190.0, code="H", height=2.55, domain=domain, occupied=occupied)
        emit_stvo_sign_clean(scene, 1168.0, -3706.0, yaw_deg=15.0, code="Z274-30", height=2.2, domain=domain, occupied=occupied)
        emit_junction_fillet(scene, domain, occupied, 1146.1, -3822.4, 135.0, r0=2.6, r1=4.4, half_deg=22.0)
        safe_lamp_row(scene, [(1232.0, -3618.0), (1226.4, -3624.1), (1200.0, -3658.0), (1178.8, -3685.2), (1164.0, -3712.0)], domain, occupied, spacing=24.0, height=7.4)
        cands = [
            (1136.0, -3716.0, "linden", 0.9), (1116.0, -3742.0, "oak", 0.9), (1092.0, -3772.0, "birch", 0.84),
            (1152.0, -3748.0, "linden", 0.9), (1196.0, -3732.0, "oak", 0.92), (1238.0, -3742.0, "conifer", 0.92),
            (1272.0, -3712.0, "linden", 0.88), (1302.0, -3662.0, "oak", 0.9), (1248.0, -3652.0, "birch", 0.84),
            (1172.0, -3622.0, "linden", 0.9), (1102.0, -3622.0, "oak", 0.9), (1076.0, -3662.0, "conifer", 0.9),
            (1092.0, -3718.0, "linden", 0.88), (1288.0, -3612.0, "oak", 0.9), (1318.0, -3582.0, "birch", 0.84),
            (1252.0, -3572.0, "linden", 0.88), (1182.0, -3562.0, "oak", 0.9), (1116.0, -3568.0, "linden", 0.88),
            (1070.0, -3552.0, "conifer", 0.9), (1298.0, -3782.0, "linden", 0.88), (1322.0, -3822.0, "oak", 0.9),
            (1258.0, -3802.0, "birch", 0.84), (1192.0, -3838.0, "linden", 0.88), (1132.0, -3832.0, "oak", 0.9),
            (1076.0, -3842.0, "conifer", 0.9), (1122.0, -3892.0, "linden", 0.88), (1188.0, -3892.0, "oak", 0.9),
            (1252.0, -3882.0, "birch", 0.84), (1308.0, -3892.0, "linden", 0.88), (1318.0, -3898.0, "conifer", 0.86),
            (1074.0, -3902.0, "oak", 0.88), (1218.0, -3912.0, "linden", 0.86), (1148.0, -3914.0, "conifer", 0.86),
        ]
        _tree_fill(scene, cands, domain, occupied, stats, max_count=46, step=24.0, jitter=8.0, seed=104, margin=5.0)

    elif key == "ks069_doenche_nord":
        # Vereinsheim (Building_DEHE06180000vhSi) + Doenche/allotment north-east
        for bx_, bz_, byw_ in ((1604.0, -3744.0, 0.4), (1596.0, -3742.0, 0.9), (1594.0, -3732.0, 0.6), (1904.18, -3756.8, 0.5)):
            if prop_ok(scene, bx_, bz_, domain, margin=2.2, pad=1.1):
                emit_park_bench_lite(scene, bx_, bz_, yaw_deg=byw_, length=1.8)
                stats["props"] += 1
        try_prop(scene, furniture_de.add_hex_concrete_planter, 1600.0, -3750.0, domain, occupied, yaw=0.9, with_shrub=True, seed=72, pad=1.1)
        try_prop(scene, furniture_de.add_hex_concrete_planter, 1611.0, -3742.0, domain, occupied, yaw=0.4, with_shrub=True, seed=73, pad=1.1)
        try_prop(scene, furniture_de.add_stvo_bollard, 1525.0, -3797.5, domain, occupied, yaw=0.0, style="drop_post")
        if prop_ok(scene, 1612.0, -3742.0, domain, margin=2.2, pad=1.0):
            emit_bike_rack(scene, 1612.0, -3742.0, yaw_deg=120.0, hoops=3, spacing=0.72)
            stats["props"] += 1
        # Doenche parking bays + 5 parked cars (apron at 1517,-3789 & 1502,-3798)
        try:
            dbay1 = rect_local(1517.0, -3789.0, -60.0, 10.5, 4.8)
            dbay2 = rect_local(1502.0, -3798.0, 120.0, 10.5, 4.8)
            scene.add_parking_bay(dbay1, bays=2, angle_deg=90, surface="granite_de", with_cars=False)
            scene.add_parking_bay(dbay2, bays=2, angle_deg=90, surface="granite_de", with_cars=False)
            for (x, z, yw, st, pm) in (
                (1515.7, -3788.0, 30.0, "sedan", "CarSilverLiteDE"),
                (1518.3, -3790.0, 30.0, "wagon", "CarBlueLiteDE"),
                (1501.4, -3798.8, -30.0, "van", "CarWhiteLiteDE"),
                (1502.6, -3797.2, -30.0, "sedan", "CarGraphiteLiteDE"),
                (1604.0, -3744.0, 120.0, "wagon", "CarRedLiteDE"),
            ):
                add_parked_car_lite(scene, x, z, yw, style=st, paint_mat=pm)
                stats["cars"] = stats.get("cars", 0) + 1
        except Exception as e:
            print("  doenche parking err", e, flush=True)
        add_hedge_safe(scene, [(1420.0, -3760.0), (1434.0, -3755.0)], domain, occupied, height=1.1, width=0.85, seed=185, tri_budget=tri_limit)
        add_hedge_safe(scene, [(2079.1, -3771.2), (2075.5, -3759.4)], domain, occupied, height=1.2, width=0.9, seed=187, tri_budget=tri_limit)
        emit_stvo_sign_clean(scene, 1522.0, -3792.0, yaw_deg=30.0, code="Z205", height=2.2, domain=domain, occupied=occupied)
        emit_stvo_sign_clean(scene, 1498.0, -3802.0, yaw_deg=210.0, code="Z101", height=2.5, domain=domain, occupied=occupied)
        safe_lamp_row(scene, [(1505.0, -3808.0), (1566.0, -3766.0), (1610.0, -3742.0)], domain, occupied, spacing=26.0, height=7.4)
        # Cycle 5: Dönche Nord junction fillets + zebra crossing
        add_crosswalk_with_ramps(scene, (1282.46, -3747.14), (1288.01, -3745.85), width=3.0, occupied=occupied, domain=domain)
        emit_junction_fillet(scene, domain, occupied, 1401.2, -3637.3, 170.0, r0=2.4, r1=4.2, half_deg=14.0)
        emit_junction_fillet(scene, domain, occupied, 1965.4, -3566.1, 240.0, r0=2.4, r1=4.2, half_deg=22.0)
        emit_junction_fillet(scene, domain, occupied, 2141.0, -3707.2, 60.0, r0=2.6, r1=4.4, half_deg=22.0)
        cands = [
            (1376.0, -3842.0, "linden", 0.9), (1438.0, -3862.0, "oak", 0.9), (1492.0, -3832.0, "birch", 0.84),
            (1552.0, -3812.0, "linden", 0.88), (1596.0, -3776.0, "oak", 0.9), (1648.0, -3792.0, "conifer", 0.9),
            (1702.0, -3772.0, "linden", 0.88), (1752.0, -3812.0, "oak", 0.9), (1812.0, -3782.0, "birch", 0.84),
            (1872.0, -3802.0, "linden", 0.88), (1932.0, -3822.0, "oak", 0.9), (1998.0, -3802.0, "conifer", 0.9),
            (2062.0, -3822.0, "linden", 0.88), (2122.0, -3802.0, "oak", 0.9), (2172.0, -3782.0, "birch", 0.82),
            (1384.0, -3742.0, "conifer", 0.92), (1446.0, -3722.0, "linden", 0.88), (1506.0, -3692.0, "oak", 0.9),
            (1562.0, -3672.0, "birch", 0.84), (1612.0, -3652.0, "linden", 0.88), (1672.0, -3632.0, "oak", 0.9),
            (1742.0, -3672.0, "conifer", 0.9), (1802.0, -3642.0, "linden", 0.88), (1868.0, -3662.0, "oak", 0.9),
            (1932.0, -3592.0, "birch", 0.84), (1996.0, -3572.0, "linden", 0.88), (2062.0, -3612.0, "oak", 0.9),
            (2128.0, -3562.0, "conifer", 0.9), (2182.0, -3602.0, "linden", 0.86), (1822.0, -3552.0, "oak", 0.9),
            (1732.0, -3542.0, "linden", 0.88), (1642.0, -3562.0, "birch", 0.84), (1542.0, -3572.0, "oak", 0.9),
            (1452.0, -3542.0, "linden", 0.88), (1378.0, -3582.0, "conifer", 0.9), (1402.0, -3642.0, "oak", 0.9),
            (1472.0, -3622.0, "linden", 0.88), (1562.0, -3622.0, "oak", 0.9), (1712.0, -3732.0, "birch", 0.84),
            (1700.0, -3850.0, "oak", 0.9), (1780.0, -3840.0, "linden", 0.88), (1880.0, -3850.0, "conifer", 0.9),
            (1980.0, -3860.0, "oak", 0.9), (2080.0, -3860.0, "birch", 0.84), (2150.0, -3660.0, "linden", 0.86),
        ]
        _tree_fill(scene, cands, domain, occupied, stats, max_count=118, step=21.0, jitter=8.0, seed=106, margin=5.0)

    # ======================================================================================
    # S BLOCKS (south row, z < -3870)
    # ======================================================================================
    elif key == "ks069_bismarckturm_sw":
        # Bismarckturm ridge (way/264671375, 434 m): viewpoint benches, info panel, ridge plaques, lanterns, post
        try_prop(scene, furniture_de.add_german_park_bench, 414.5, -4166.5, domain, occupied, yaw=2.3, length=1.8, margin=2.0)
        try_prop(scene, furniture_de.add_german_park_bench, 391.0, -4171.0, domain, occupied, yaw=0.6, length=1.8, margin=2.0)
        try:
            emit_info_panel(scene, 412.2, -4157.4, yaw_deg=142.0)
            stats["props"] += 1
        except Exception as e:
            print("  info panel err", e, flush=True)
        try_prop(scene, furniture_de.add_hex_concrete_planter, 413.0, -4169.0, domain, occupied, yaw=0.4, with_shrub=True, seed=45, pad=1.0, margin=2.0)
        if prop_ok(scene, 420.5, -4160.0, domain, margin=2.0, pad=0.9):
            emit_park_bench_lite(scene, 420.5, -4160.0, yaw_deg=250.0, length=1.8)
            stats["props"] += 1
        # trail sign + info post
        emit_stvo_sign_clean(scene, 407.0, -4154.0, yaw_deg=60.0, code="H", height=2.45, domain=domain, occupied=occupied)
        # Stops at Bilsteiner Born + Konrad-Adenauer junction
        try_prop(scene, furniture_de.add_nvv_stop_pylon, 682.99, -4263.21, domain, occupied, yaw=0.4, pad=1.0)
        try_prop(scene, furniture_de.add_nvv_stop_pylon, 698.67, -4268.5, domain, occupied, yaw=2.8, pad=1.0)
        emit_stvo_sign_clean(scene, 680.0, -4265.0, yaw_deg=10.0, code="H", height=2.5, domain=domain, occupied=occupied)
        emit_stvo_sign_clean(scene, 672.5, -3953.0, yaw_deg=220.0, code="Z205", height=2.2, domain=domain, occupied=occupied)
        add_crosswalk_with_ramps(scene, (673.6, -3952.1), (670.4, -3948.3), width=3.0, occupied=occupied, domain=domain)
        emit_junction_fillet(scene, domain, occupied, 590.0, -3877.4, 15.0, r0=2.6, r1=4.4, half_deg=22.0)
        # Cycle 4: west-ridge understory shrub clusters (alpha MASK, verified non-asphalt lines)
        add_hedge_safe(scene, [(679.0, -3988.0), (685.0, -3981.0)], domain, occupied, height=1.0, width=0.8, seed=171, tri_budget=tri_limit)
        add_hedge_safe(scene, [(679.0, -3902.0), (685.0, -3895.0)], domain, occupied, height=0.95, width=0.8, seed=172, tri_budget=tri_limit)
        add_hedge_safe(scene, [(427.0, -3902.0), (433.0, -3908.0)], domain, occupied, height=0.95, width=0.8, seed=173, tri_budget=tri_limit)
        add_hedge_safe(scene, [(699.5, -4290.5), (705.8, -4283.2)], domain, occupied, height=1.25, width=0.95, seed=177, tri_budget=tri_limit)
        add_hedge_safe(scene, [(513.1, -4076.1), (506.4, -4071.5)], domain, occupied, height=1.2, width=0.9, seed=178, tri_budget=tri_limit)
        add_hedge_safe(scene, [(792.1, -4070.6), (781.4, -4063.1)], domain, occupied, height=1.2, width=0.9, seed=179, tri_budget=tri_limit)
        add_hedge_safe(scene, [(468.0, -4050.0), (478.0, -4056.0)], domain, occupied, height=1.15, width=0.85, seed=196, tri_budget=tri_limit)
        add_hedge_safe(scene, [(560.0, -4220.0), (570.0, -4228.0)], domain, occupied, height=1.2, width=0.88, seed=197, tri_budget=tri_limit)
        # SW hillside benches/lanterns
        for bx_, bz_, byw_ in ((680.0, -4265.0, 40.0), (600.0, -4200.0, 20.0)):
            if prop_ok(scene, bx_, bz_, domain, margin=2.2, pad=1.0):
                emit_park_bench_lite(scene, bx_, bz_, yaw_deg=byw_, length=1.75)
                stats["props"] += 1
        safe_lamp_row(scene, [(760.0, -4050.0), (720.0, -4110.0), (660.0, -4170.0), (620.0, -4230.0), (672.0, -4262.0), (696.0, -4267.0)], domain, occupied, spacing=26.0, height=7.6)
        cands = [
            # Cycle 4: conifer/linden/oak ring framing the cleared 19 m summit plaza (never between camera and tower)
            (413.5, -4183.3, "conifer", 0.90), (420.5, -4178.0, "oak", 0.90), (427.5, -4168.5, "linden", 0.90),
            (431.5, -4150.5, "oak", 0.86), (403.3, -4185.0, "conifer", 0.88), (434.0, -4178.0, "birch", 0.86),
            (398.5, -4178.5, "linden", 0.86), (412.0, -4191.0, "oak", 0.88), (426.0, -4192.0, "conifer", 0.86),
            (433.0, -4160.0, "linden", 0.86),
            (478.0, -3902.0, "conifer", 0.92), (548.0, -3908.0, "linden", 0.88), (616.0, -3962.0, "oak", 0.9),
            (566.0, -3998.0, "birch", 0.84), (492.0, -3966.0, "linden", 0.88), (438.0, -3932.0, "oak", 0.92),
            (676.0, -3922.0, "linden", 0.9), (722.0, -3862.0, "conifer", 0.92), (698.0, -3782.0, "oak", 0.9),
            (744.0, -3742.0, "birch", 0.84), (712.0, -3672.0, "linden", 0.88), (508.0, -4032.0, "linden", 0.88),
            (432.0, -4042.0, "birch", 0.82), (562.0, -4112.0, "oak", 0.9), (632.0, -4152.0, "linden", 0.88),
            (702.0, -4102.0, "conifer", 0.9), (748.0, -4192.0, "oak", 0.9), (680.0, -4232.0, "birch", 0.82),
            (598.0, -4222.0, "linden", 0.88), (514.0, -4192.0, "conifer", 0.9), (452.0, -4232.0, "oak", 0.9),
            (592.0, -4302.0, "linden", 0.88), (688.0, -4298.0, "birch", 0.82), (742.0, -4322.0, "oak", 0.9),
            (498.0, -4312.0, "linden", 0.86), (422.0, -4282.0, "conifer", 0.9), (664.0, -3982.0, "linden", 0.88),
            (606.0, -4038.0, "oak", 0.9), (462.0, -4012.0, "linden", 0.88), (536.0, -4062.0, "conifer", 0.9),
            (770.0, -3930.0, "linden", 0.88), (856.0, -4210.0, "oak", 0.9), (870.0, -4120.0, "birch", 0.84),
            (850.0, -4020.0, "linden", 0.88), (866.0, -3950.0, "conifer", 0.9), (540.0, -4280.0, "oak", 0.9),
            (640.0, -4320.0, "linden", 0.88), (440.0, -4200.0, "birch", 0.84), (700.0, -4020.0, "oak", 0.9),
            (780.0, -4160.0, "conifer", 0.9), (800.0, -4260.0, "linden", 0.88), (470.0, -4100.0, "oak", 0.9),
        ]
        _tree_fill(scene, cands, domain, occupied, stats, max_count=108, step=19.0, jitter=8.0, seed=107, margin=4.5)

    elif key == "ks069_emmaus_kirche_sued":
        # Emmauskirche (way/163443218), community hall (way/1047508545), Nahkauf (way/163443217)
        try_prop(scene, furniture_de.add_nvv_stop_pylon, 969.46, -4054.05, domain, occupied, yaw=0.3)
        try_prop(scene, furniture_de.add_german_park_bench, 846.86, -4094.82, domain, occupied, yaw=1.0, length=1.8)
        try_prop(scene, furniture_de.add_deutsche_post_box, 937.0, -4063.0, domain, occupied, yaw=0.7)
        try_prop(scene, furniture_de.add_stvo_bollard, 955.2, -4054.5, domain, occupied, yaw=0.1, style="drop_post")
        try_prop(scene, furniture_de.add_stvo_bollard, 951.5, -4058.8, domain, occupied, yaw=0.1, style="drop_post")
        try_prop(scene, furniture_de.add_hex_concrete_planter, 954.5, -4048.0, domain, occupied, yaw=0.5, with_shrub=True, seed=21)

        # ── Cycle 4: ONE WELDED cobbled Emmauskirche forecourt (local church frame) with level-coped sandstone wall ──
        C0 = (974.43, -4018.69)
        U = (0.712, -0.702)
        V = (0.702, 0.712)

        def w_uv(u, d):
            return (C0[0] + U[0] * u + V[0] * d, C0[1] + U[1] * u + V[1] * d)

        def in_plaza(u, d):
            if (-12.25 <= d <= 0.0) and (-12.25 <= u <= 19.25):
                return True
            if (-12.25 <= u <= 0.0) and (0.0 < d <= 12.25):
                return True
            # welded cobbled approach walk from the road verge straight to the portal gap
            if (6.45 <= u <= 10.65) and (-17.5 <= d < -12.25):
                return True
            return False

        n_fc = paved_local_grid(scene, C0, U, V, -12.25, 19.25, -17.5, 12.25, in_plaza, step=1.75,
                                mat="cobble_cool_de", border_mat="granite_de", lift=0.085, pad_asp=0.18)
        stats["paving"] = stats.get("paving", 0) + n_fc
        # Level-coped weathered sandstone retaining wall panels on true outer edges (piers every 4.6 m,
        # entrance gaps at portal (u 3.4..8.5), west bus-stop walk (d 8.0..10.4), and east hall passage).
        wall_runs = [
            ((-11.75, -11.72), (5.85, -11.72), 0.0, 1.0),      # front west of portal
            ((11.25, -11.72), (19.0, -11.72), 0.0, 1.0),       # front east of portal
            ((-11.72, -11.72), (-11.72, 0.20), 1.0, 0.0),      # west upper
            ((-11.72, 1.05), (-11.72, 7.80), 1.0, 0.0),        # west mid (gap for bus stop walk)
            ((-11.72, 10.45), (-11.72, 11.98), 1.0, 0.0),      # west lower
            ((-11.72, 11.95), (-4.20, 11.95), 0.0, -1.0),      # south west of opening
            ((-1.30, 11.95), (-0.25, 11.95), 0.0, -1.0),       # south short stub
            ((19.18, -11.72), (19.18, -6.60), -1.0, 0.0),      # east upper
            ((19.18, -4.60), (19.18, -0.20), -1.0, 0.0),       # east lower
        ]
        emit_wall_runs_local(scene, C0, U, V, wall_runs, height=0.64, thick=0.26, panel_len=4.5,
                             mat="stone_wall_de", cap_mat="ConcreteLightDE")
        # stone threshold pads bridging wall gaps at grade
        emit_local_threshold(scene, C0, U, V, -4.20, -1.30, 11.72, 12.16, mat="granite_de")
        emit_local_threshold(scene, C0, U, V, -11.95, -11.50, 7.80, 10.45, mat="granite_de")
        emit_local_threshold(scene, C0, U, V, 19.00, 19.42, -6.60, -4.60, mat="granite_de")
        # step/ramp threshold from plaza up to portal slab
        emit_local_threshold(scene, C0, U, V, 6.30, 10.80, -0.60, 0.02, mat="granite_de")
        # west pedestrian link from plaza gap to the bus-stop pavement
        try:
            pa_w = w_uv(-12.10, 9.1); pb_w = w_uv(-13.38, 9.1)
            if emit_paved_strip(scene, [pa_w, pb_w], width=2.4, mat="cobble_cool_de", border_mat="granite_de", lift=0.085, pad_asp=0.18, domain=domain, side_dir=(V[0], V[1])):
                stats["paving"] = stats.get("paving", 0) + 2
        except Exception as e:
            print("  west link err", e, flush=True)
        # Public bookcase at real OSM Bücherschrank position, benches, lanterns, planters, racks, bollards
        try:
            emit_bookcase(scene, 972.5, -4012.1, yaw_deg=-44.6)
            stats["props"] += 1
        except Exception as e:
            print("  bookcase err", e, flush=True)
        for (u_, d_, yw_) in ((-3.4, -2.4, -1.25), (-4.6, -9.4, 0.35), (-8.2, 8.0, 0.78), (11.2, -9.2, 90.0)):
            bx_, bz_ = w_uv(u_, d_)
            if prop_ok(scene, bx_, bz_, domain, margin=2.0, pad=0.75):
                emit_park_bench_lite(scene, bx_, bz_, yaw_deg=yw_, length=1.8)
                stats["props"] += 1
        for (u_, d_, yw_, sd_) in ((-4.0, 6.2, 0.4, 4), (-8.5, -9.6, 0.8, 10), (-10.0, 6.7, 0.3, 16), (12.2, -9.6, 0.5, 22), (16.4, -4.0, 0.9, 27)):
            px_, pz_ = w_uv(u_, d_)
            try_prop(scene, furniture_de.add_hex_concrete_planter, px_, pz_, domain, occupied, yaw=yw_, with_shrub=True, seed=sd_, pad=0.75)
        for (u_, d_) in ((-4.2, 1.9), (-0.9, -3.5), (12.2, -3.5), (17.2, -10.6)):
            px_, pz_ = w_uv(u_, d_)
            try_prop(scene, furniture_de.add_stvo_bollard, px_, pz_, domain, occupied, yaw=0.2, style="drop_post", pad=0.9, margin=2.0)
        for (u_, d_, ryw_, ho_) in ((-8.4, 7.3, 45.0, 3), (-10.4, -1.4, 45.0, 3), (15.0, -2.0, -44.6, 3)):
            rx_, rz_ = w_uv(u_, d_)
            if prop_ok(scene, rx_, rz_, domain, margin=2.0, pad=0.75):
                emit_bike_rack(scene, rx_, rz_, yaw_deg=ryw_, hoops=ho_, spacing=0.72)
                stats["props"] += 1
        for (u_, d_) in ((-10.4, 5.4), (-10.4, 10.2), (17.8, -10.2)):
            lx_, lz_ = w_uv(u_, d_)
            if prop_ok(scene, lx_, lz_, domain, margin=2.0, pad=0.5):
                gy_l = min(gnd(scene, lx_ + dx, lz_ + dz) for dx, dz in ((0, 0), (0.3, 0), (-0.3, 0), (0, 0.3), (0, -0.3))) - 0.03
                add_world_cyl(scene, lx_, lz_, gy_l - 0.25, gy_l + 2.25, 0.045, "plinth_dark_de", segs=8, cap_top=False)
                add_world_box(scene, lx_ - 0.13, gy_l + 2.22, lz_ - 0.13, lx_ + 0.13, gy_l + 2.56, lz_ + 0.13, "plinth_dark_de", skip_bottom=False)
                add_world_box(scene, lx_ - 0.095, gy_l + 2.26, lz_ - 0.095, lx_ + 0.095, gy_l + 2.52, lz_ + 0.095, "ConcreteLightDE", skip_bottom=False)
                add_world_box(scene, lx_ - 0.16, gy_l + 2.56, lz_ - 0.16, lx_ + 0.16, gy_l + 2.64, lz_ + 0.16, "plinth_dark_de", skip_bottom=False)
                stats["props"] += 1
        # StVO signs near bus stop / crossing / village entrance
        # Dedicated 2-bay glass bus shelter on the pavement beside the Emmauskirche stop
        try:
            scene.add_bus_shelter((984.5, -3993.6), yaw=-45.0, bays=2, style="de_glass_dark")
            stats["props"] += 1
        except Exception as e:
            print("  emmaus shelter err", e, flush=True)
        emit_stvo_sign_clean(scene, 967.5, -4029.5, yaw_deg=48.0, code="Z350", height=2.25, domain=domain, occupied=occupied)
        emit_stvo_sign_clean(scene, 936.5, -4022.5, yaw_deg=130.0, code="Z205", height=2.2, domain=domain, occupied=occupied)
        emit_stvo_sign_clean(scene, 948.5, -4033.5, yaw_deg=120.0, code="Z205", height=2.2, domain=domain, occupied=occupied)
        emit_stvo_sign_clean(scene, 932.0, -4066.5, yaw_deg=-30.0, code="Z274-30", height=2.2, domain=domain, occupied=occupied)
        emit_stvo_sign_clean(scene, 963.5, -4071.0, yaw_deg=25.0, code="Z101", height=2.5, domain=domain, occupied=occupied)
        emit_stvo_sign_clean(scene, 830.0, -4100.0, yaw_deg=70.0, code="Z274-30", height=2.2, domain=domain, occupied=occupied)
        add_crosswalk_with_ramps(scene, (943.6, -4029.9), (939.9, -4025.5), width=3.0, occupied=occupied, domain=domain)
        # Cycle 5: new village-core zebra crossing on Am Hahnen / Nordshaeuser Strasse corner + junction fillets
        add_crosswalk_with_ramps(scene, (1039.43, -3995.24), (1042.66, -3990.54), width=3.0, occupied=occupied, domain=domain)
        emit_junction_fillet(scene, domain, occupied, 939.9, -4323.4, 150.0, r0=3.4, r1=5.4, half_deg=24.0)
        emit_junction_fillet(scene, domain, occupied, 911.9, -3967.5, 15.0, r0=3.0, r1=5.0, half_deg=22.0)

        # ── Nahkauf activation: wider 3-bay parking + 3 cars + van, totem sign, bike racks, bay stripes, cart shelter ──
        try:
            bay_w = rect_local(946.0, -4041.5, -60.0, 14.5, 4.8)
            scene.add_parking_bay(bay_w, bays=3, angle_deg=90, surface="cobble_cool_de", with_cars=False)
            add_parked_car_lite(scene, 941.75, -4034.2, 30.0, style="wagon", paint_mat="CarSilverLiteDE")
            add_parked_car_lite(scene, 946.0, -4041.5, 30.0, style="sedan", paint_mat="CarRedLiteDE")
            add_parked_car_lite(scene, 950.25, -4048.8, 30.0, style="wagon", paint_mat="CarBlueLiteDE")
            # 1 white van on apron south of store
            add_parked_car_lite(scene, 956.0, -4058.0, 15.0, style="van", paint_mat="CarWhiteLiteDE")
            stats["cars"] = stats.get("cars", 0) + 4
        except Exception as e:
            print("  car err (nahkauf)", e, flush=True)
        try:
            emit_cart_shelter(scene, 956.0, -4053.0, yaw_deg=90.0)
            stats["props"] += 1
        except Exception as e:
            print("  cart shelter err", e, flush=True)
        # tall freestanding NAHKAUF pylon totem facing the junction
        try:
            emit_retail_totem(scene, 950.8, -4037.8, yaw_deg=-48.0, text="NAHKAUF", bg=(214, 24, 20), fg=(255, 255, 255), height=4.3)
            stats["props"] += 1
        except Exception as e:
            print("  totem err", e, flush=True)
        # bicycle racks at store front and at forecourt
        for rx_, rz_, ryw_, ho_ in ((954.5, -4043.5, 30.0, 4), (954.5, -4048.0, 30.0, 3)):
            if prop_ok(scene, rx_, rz_, domain, margin=2.0, pad=0.8):
                emit_bike_rack(scene, rx_, rz_, yaw_deg=ryw_, hoops=ho_, spacing=0.72)
                stats["props"] += 1
        # hedges & lamps
        add_hedge_safe(scene, [(955.0, -4038.0), (965.0, -4044.0)], domain, occupied, height=1.15, width=0.85, seed=31, tri_budget=tri_limit)
        add_hedge_safe(scene, [(905.0, -4132.0), (917.0, -4138.0)], domain, occupied, height=1.1, width=0.8, seed=33, tri_budget=tri_limit)
        safe_lamp_row(scene, [(965.7, -4066.8), (957.4, -4031.9), (946.0, -4023.0), (932.0, -4085.0), (920.0, -4140.0)], domain, occupied, spacing=26.0, height=7.4)
        cands = [
            (918.0, -4076.0, "linden", 0.9), (902.0, -4098.0, "oak", 0.92), (880.0, -4124.0, "birch", 0.84),
            (836.0, -4108.0, "linden", 0.9), (804.0, -4146.0, "conifer", 0.9), (848.0, -4162.0, "oak", 0.9),
            (892.0, -4166.0, "linden", 0.88), (934.0, -4188.0, "oak", 0.9), (978.0, -4164.0, "birch", 0.84),
            (1012.0, -4102.0, "linden", 0.9), (986.0, -4090.0, "conifer", 0.9), (1018.0, -4182.0, "linden", 0.88),
            (1002.0, -4236.0, "oak", 0.9), (948.0, -4248.0, "birch", 0.84), (888.0, -4222.0, "linden", 0.88),
            (832.0, -4238.0, "conifer", 0.9), (790.0, -4202.0, "oak", 0.92), (810.0, -4282.0, "linden", 0.88),
            (874.0, -4298.0, "birch", 0.84), (944.0, -4302.0, "oak", 0.9), (1004.0, -4296.0, "linden", 0.88),
            (1024.0, -4324.0, "conifer", 0.9), (892.0, -4316.0, "oak", 0.9), (836.0, -4306.0, "linden", 0.88),
            (952.0, -3904.0, "linden", 0.9), (996.0, -3926.0, "oak", 0.9),
        ]
        _tree_fill(scene, cands, domain, occupied, stats, max_count=42, step=24.0, jitter=8.0, seed=102, margin=5.0)

    elif key == "ks069_osthang_sued":
        try_prop(scene, furniture_de.add_hex_concrete_planter, 1110.0, -4045.0, domain, occupied, yaw=0.4, with_shrub=True, seed=61)
        try_prop(scene, furniture_de.add_stvo_bollard, 1108.8, -4046.8, domain, occupied, yaw=0.3, style="drop_post")
        add_hedge_safe(scene, [(1109.0, -4074.0), (1115.0, -4068.0)], domain, occupied, height=1.0, width=0.8, seed=174, tri_budget=tri_limit)
        add_hedge_safe(scene, [(1310.0, -4160.0), (1318.0, -4154.0)], domain, occupied, height=1.0, width=0.8, seed=175, tri_budget=tri_limit)
        if prop_ok(scene, 1111.5, -4043.0, domain, margin=2.0, pad=0.9):
            emit_park_bench_lite(scene, 1111.5, -4043.0, yaw_deg=30.0, length=1.75)
            stats["props"] += 1
        if prop_ok(scene, 1225.0, -4185.0, domain, margin=2.2, pad=1.0):
            emit_park_bench_lite(scene, 1225.0, -4185.0, yaw_deg=80.0, length=1.8)
            stats["props"] += 1
        if prop_ok(scene, 1193.5, -4122.5, domain, margin=2.2, pad=1.0):
            emit_park_bench_lite(scene, 1193.5, -4122.5, yaw_deg=110.0, length=1.8)
            stats["props"] += 1
        emit_stvo_sign_clean(scene, 1172.0, -4092.0, yaw_deg=10.0, code="Z274-30", height=2.2, domain=domain, occupied=occupied)
        emit_stvo_sign_clean(scene, 1110.0, -4047.0, yaw_deg=190.0, code="Z205", height=2.2, domain=domain, occupied=occupied)
        emit_stvo_sign_clean(scene, 1225.0, -4185.0, yaw_deg=100.0, code="Z101", height=2.5, domain=domain, occupied=occupied)
        add_crosswalk_with_ramps(scene, (1139.93, -4068.03), (1143.91, -4063.95), width=3.0, occupied=occupied, domain=domain)
        emit_junction_fillet(scene, domain, occupied, 1115.2, -3891.2, 135.0, r0=4.2, r1=6.2, half_deg=24.0)
        emit_junction_fillet(scene, domain, occupied, 1175.7, -3985.2, 195.0, r0=3.0, r1=4.8, half_deg=22.0)
        emit_junction_fillet(scene, domain, occupied, 1123.2, -4187.1, 75.0, r0=3.2, r1=5.0, half_deg=22.0)
        add_hedge_safe(scene, [(1135.0, -4075.0), (1147.0, -4080.0)], domain, occupied, height=1.15, width=0.82, seed=63, tri_budget=tri_limit)
        add_hedge_safe(scene, [(1137.7, -3634.4), (1125.6, -3628.6)], domain, occupied, height=1.1, width=0.85, seed=193, tri_budget=tri_limit)
        add_hedge_safe(scene, [(1080.5, -3640.0), (1069.8, -3638.6)], domain, occupied, height=1.1, width=0.85, seed=194, tri_budget=tri_limit)
        add_hedge_safe(scene, [(1247.7, -4187.8), (1242.7, -4178.3)], domain, occupied, height=1.15, width=0.85, seed=180, tri_budget=tri_limit)
        add_hedge_safe(scene, [(1232.6, -4142.7), (1243.0, -4140.6)], domain, occupied, height=1.1, width=0.82, seed=181, tri_budget=tri_limit)
        add_hedge_safe(scene, [(1120.0, -4250.0), (1132.0, -4254.0)], domain, occupied, height=1.1, width=0.82, seed=198, tri_budget=tri_limit)
        safe_lamp_row(scene, [(1192.0, -4124.0), (1186.6, -4118.9), (1148.0, -4076.0), (1104.0, -4028.0)], domain, occupied, spacing=25.0, height=7.4)
        cands = [
            (1078.0, -3942.0, "linden", 0.88), (1070.0, -3992.0, "oak", 0.9), (1088.0, -4052.0, "birch", 0.84),
            (1142.0, -4002.0, "linden", 0.9), (1188.0, -3952.0, "oak", 0.92), (1248.0, -3958.0, "conifer", 0.92),
            (1304.0, -3942.0, "linden", 0.88), (1322.0, -4002.0, "oak", 0.9), (1262.0, -4012.0, "birch", 0.84),
            (1206.0, -4042.0, "linden", 0.88), (1248.0, -4072.0, "oak", 0.9), (1318.0, -4062.0, "conifer", 0.9),
            (1310.0, -4132.0, "linden", 0.88), (1248.0, -4142.0, "oak", 0.9), (1178.0, -4142.0, "birch", 0.84),
            (1112.0, -4122.0, "linden", 0.88), (1074.0, -4120.0, "conifer", 0.9), (1096.0, -4192.0, "oak", 0.9),
            (1162.0, -4192.0, "linden", 0.88), (1228.0, -4192.0, "birch", 0.84), (1298.0, -4202.0, "oak", 0.9),
            (1322.0, -4252.0, "linden", 0.88), (1262.0, -4262.0, "oak", 0.9), (1196.0, -4252.0, "conifer", 0.9),
            (1132.0, -4258.0, "linden", 0.88), (1082.0, -4242.0, "birch", 0.82), (1084.0, -4302.0, "oak", 0.9),
            (1152.0, -4302.0, "linden", 0.88), (1222.0, -4302.0, "birch", 0.84), (1292.0, -4302.0, "oak", 0.9),
            (1322.0, -4322.0, "linden", 0.86), (1188.0, -4324.0, "conifer", 0.86), (1118.0, -4324.0, "oak", 0.86),
        ]
        _tree_fill(scene, cands, domain, occupied, stats, max_count=46, step=24.0, jitter=8.0, seed=105, margin=5.0)

    elif key == "ks069_doenche_sued":
        # Doenche forest / meadow edge south-east: benches along trails, lanterns, trees
        for bx_, bz_, byw_ in ((1669.07, -4086.85, 1.2), (1637.31, -4086.95, 1.2), (1506.93, -4240.51, 0.4),
                               (1886.18, -4221.44, 2.4), (1720.0, -4150.0, 0.6), (1450.0, -4270.0, 0.3),
                               (1980.0, -3860.0, 0.8), (2070.0, -3950.0, 2.0)):
            if prop_ok(scene, bx_, bz_, domain, margin=2.3, pad=1.1):
                emit_park_bench_lite(scene, bx_, bz_, yaw_deg=byw_, length=1.8)
                stats["props"] += 1
        try_prop(scene, furniture_de.add_hex_concrete_planter, 1720.5, -4148.5, domain, occupied, yaw=0.4, with_shrub=True, seed=81, pad=1.1)
        emit_stvo_sign_clean(scene, 1542.0, -4010.0, yaw_deg=250.0, code="Z274-30", height=2.2, domain=domain, occupied=occupied)
        emit_stvo_sign_clean(scene, 1742.0, -4088.0, yaw_deg=40.0, code="Z205", height=2.2, domain=domain, occupied=occupied)
        safe_lamp_row(scene, [(1545.0, -3988.0), (1620.0, -4030.0), (1700.0, -4075.0), (1790.0, -4095.0)], domain, occupied, spacing=32.0, height=7.6)
        emit_junction_fillet(scene, domain, occupied, 1324.8, -3916.6, 165.0, r0=2.4, r1=4.2, half_deg=22.0)
        emit_junction_fillet(scene, domain, occupied, 1524.3, -3872.0, 345.0, r0=2.6, r1=4.4, half_deg=12.0)
        add_hedge_safe(scene, [(1716.0, -3992.6), (1708.3, -3987.3)], domain, occupied, height=1.2, width=0.92, seed=182, tri_budget=tri_limit)
        add_hedge_safe(scene, [(1654.3, -4184.1), (1645.5, -4180.0)], domain, occupied, height=1.2, width=0.92, seed=183, tri_budget=tri_limit)
        add_hedge_safe(scene, [(1941.6, -4040.5), (1932.9, -4040.0)], domain, occupied, height=1.15, width=0.88, seed=184, tri_budget=tri_limit)
        add_hedge_safe(scene, [(1680.0, -3960.0), (1694.0, -3954.0)], domain, occupied, height=1.15, width=0.85, seed=201, tri_budget=tri_limit)
        cands = [
            (1404.0, -4340.0, "oak", 0.95), (1462.0, -4332.0, "conifer", 0.95), (1524.0, -4342.0, "birch", 0.88),
            (1588.0, -4332.0, "oak", 0.95), (1652.0, -4342.0, "linden", 0.9), (1718.0, -4332.0, "conifer", 0.95),
            (1782.0, -4342.0, "oak", 0.92), (1848.0, -4332.0, "birch", 0.88), (1912.0, -4342.0, "linden", 0.9),
            (1978.0, -4332.0, "oak", 0.95), (2042.0, -4342.0, "conifer", 0.95), (2108.0, -4332.0, "oak", 0.92),
            (2172.0, -4342.0, "linden", 0.9),
            (1412.0, -4282.0, "conifer", 0.95), (1478.0, -4282.0, "oak", 0.95), (1544.0, -4282.0, "linden", 0.9),
            (1612.0, -4282.0, "birch", 0.88), (1678.0, -4282.0, "conifer", 0.95), (1744.0, -4282.0, "oak", 0.95),
            (1812.0, -4282.0, "linden", 0.9), (1878.0, -4282.0, "conifer", 0.95), (1944.0, -4282.0, "oak", 0.92),
            (2012.0, -4282.0, "birch", 0.88), (2078.0, -4282.0, "conifer", 0.95), (2144.0, -4282.0, "oak", 0.92),
            (1418.0, -4222.0, "oak", 0.95), (1488.0, -4222.0, "birch", 0.88), (1558.0, -4222.0, "conifer", 0.95),
            (1628.0, -4222.0, "oak", 0.95), (1698.0, -4222.0, "linden", 0.9), (1768.0, -4222.0, "conifer", 0.95),
            (1838.0, -4222.0, "oak", 0.92), (1908.0, -4222.0, "birch", 0.88), (1978.0, -4222.0, "conifer", 0.95),
            (2048.0, -4222.0, "oak", 0.92), (2118.0, -4222.0, "linden", 0.88), (2182.0, -4222.0, "oak", 0.9),
            (1408.0, -4162.0, "linden", 0.9), (1478.0, -4162.0, "conifer", 0.95), (1548.0, -4162.0, "oak", 0.95),
            (1618.0, -4162.0, "birch", 0.88), (1688.0, -4162.0, "oak", 0.95), (1758.0, -4162.0, "conifer", 0.95),
            (1828.0, -4162.0, "linden", 0.9), (1898.0, -4162.0, "oak", 0.92), (1968.0, -4162.0, "birch", 0.88),
            (2038.0, -4162.0, "conifer", 0.95), (2108.0, -4162.0, "oak", 0.92), (2172.0, -4162.0, "linden", 0.88),
            (1358.0, -4088.0, "oak", 0.92), (1428.0, -4092.0, "linden", 0.9), (1498.0, -4102.0, "birch", 0.88),
            (1568.0, -4102.0, "conifer", 0.95), (1638.0, -4102.0, "oak", 0.95), (1708.0, -4102.0, "linden", 0.9),
            (1778.0, -4102.0, "conifer", 0.95), (1848.0, -4102.0, "oak", 0.92), (1918.0, -4102.0, "birch", 0.88),
            (1988.0, -4102.0, "oak", 0.92), (2058.0, -4102.0, "conifer", 0.95), (2128.0, -4102.0, "linden", 0.88),
            (2192.0, -4102.0, "oak", 0.88),
            (1402.0, -3962.0, "conifer", 0.92), (1462.0, -3982.0, "oak", 0.9), (1532.0, -4002.0, "linden", 0.88),
            (1602.0, -3962.0, "birch", 0.84), (1668.0, -3992.0, "oak", 0.9), (1732.0, -3952.0, "conifer", 0.92),
            (1792.0, -3932.0, "linden", 0.88), (1862.0, -3992.0, "oak", 0.9), (1932.0, -3962.0, "birch", 0.84),
            (2002.0, -3932.0, "linden", 0.88), (2072.0, -3962.0, "conifer", 0.9), (2142.0, -3932.0, "oak", 0.9),
            (2172.0, -3902.0, "linden", 0.86), (1422.0, -4022.0, "birch", 0.84), (1502.0, -4042.0, "oak", 0.9),
            (1578.0, -4042.0, "linden", 0.88), (1658.0, -4052.0, "conifer", 0.92), (1742.0, -4032.0, "oak", 0.9),
            (1822.0, -4012.0, "linden", 0.88), (1902.0, -4032.0, "birch", 0.84), (1982.0, -4012.0, "oak", 0.9),
            (2062.0, -4032.0, "linden", 0.88), (2142.0, -4012.0, "conifer", 0.9),
        ]
        _tree_fill(scene, cands, domain, occupied, stats, max_count=118, step=25.0, jitter=9.0, seed=108, margin=5.0)

    stats["tris_final"] = scene.mesh.triangle_count()


# ---------------------------------------------------------------------------
# Export
# ---------------------------------------------------------------------------

def export_scene(scene, out_glb, max_mib=2.15, start_preset=0):
    for bld in scene.building_records:
        bld.flush_faces()
    if bpy.app.background:
        bpy.ops.wm.read_factory_settings(use_empty=True)
    nverts = len(scene.mesh.verts)
    obj = scene.mesh.to_blender_object(scene.name, scene.mat_bank)
    tris_est = scene.mesh.triangle_count()
    print(f"  [build] {scene.name}: {len(scene.mesh.verts)} verts, {len(scene.mesh.faces)} polys, {tris_est} tris", flush=True)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    # Cycle 2: vertex-group decimation keeps heroes + street props/signs/pylons/cars curbs intact
    prot_mask = [False] * nverts
    for a_, b_ in getattr(scene, "_protect_ranges", []):
        for i_ in range(max(0, int(a_)), min(nverts, int(b_))):
            prot_mask[i_] = True
    prot_tris = 0
    unprot_tris = 0
    for fi_, f_ in enumerate(scene.mesh.faces):
        ft_ = max(0, len(f_) - 2)
        if any(prot_mask[v_] for v_ in f_):
            prot_tris += ft_
        else:
            unprot_tris += ft_
    if tris_est > 22600 and unprot_tris > 0 and len(obj.data.vertices) == nverts:
        target_total = 21600.0
        desired_unprot = max(800.0, target_total - prot_tris)
        ratio = min(0.95, max(0.12, desired_unprot / max(1.0, float(unprot_tris))))
        vg = obj.vertex_groups.new(name="BudgetDec")
        vg.add([i_ for i_ in range(nverts) if not prot_mask[i_]], 1.0, "REPLACE")
        mod = obj.modifiers.new(name="BudgetDecimate", type="DECIMATE")
        mod.ratio = ratio
        mod.vertex_group = "BudgetDec"
        mod.vertex_group_factor = 1.0
        mod.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=mod.name)
        print(f"  [build] decimated {tris_est} -> {len(obj.data.polygons)} polys "
              f"(prot={prot_tris} unprot={unprot_tris} ratio={ratio:.2f})", flush=True)
    elif tris_est > 22600:
        mod = obj.modifiers.new(name="BudgetDecimate", type="DECIMATE")
        mod.ratio = min(0.90, max(0.30, 21600.0 / max(1.0, tris_est)))
        mod.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=mod.name)
        print(f"  [build] decimated (uniform) {tris_est} -> {len(obj.data.polygons)} polys", flush=True)
    os.makedirs(os.path.dirname(os.path.abspath(out_glb)), exist_ok=True)
    raw_glb = out_glb + ".raw.glb"
    bpy.ops.export_scene.gltf(
        filepath=raw_glb, export_format="GLB", use_selection=True, export_yup=True,
        export_texcoords=True, export_normals=True, export_materials="EXPORT",
        export_image_format="AUTO", export_apply=True,
    )
    last_err = None
    _presets = ((78, 448), (72, 384), (66, 384), (60, 320), (54, 320), (48, 256), (44, 224), (40, 192))
    for jq, max_op in _presets[start_preset:]:
        try:
            o, f = fsu.compact_and_validate_glb(
                raw_glb, out_glb, max_mb=max_mib,
                max_opaque_side=max_op, max_alpha_side=512, jpeg_quality=jq,
            )
            last_err = None
            print(f"  [build] compacted {os.path.basename(out_glb)}: {f/1048576.0:.3f} MiB (jq={jq}, side={max_op})", flush=True)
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
    rep = {
        "ok": True,
        "size_mib": round(os.path.getsize(out_glb) / (1024 * 1024), 4),
        "collision_boxes": list(getattr(scene, "collision_boxes", []) or []),
        "tree_instances": list(getattr(scene, "tree_instances", []) or []),
        "masks": [],
        "road_hits": [],
        "errors": [],
    }
    return True, rep


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def _apply_clear_trees():
    """Attach narrow engine clearTrees boxes (stock ambient FSB tile trees only; native tree_* untouched)."""
    try:
        lm = json.load(open(ksh.LANDMARKS_JSON, "r", encoding="utf-8"))
        ents = [b for b in lm.get("buildings", []) if b.get("sectorId") == SECTOR_ID]
        if not ents:
            print("[KS-069] WARN: no entries for clearTrees patch", flush=True)
            return
        clear_map = {
            "ks069_bismarckturm_sw": [
                {"minX": 384.0, "maxX": 422.5, "minZ": -4181.0, "maxZ": -4142.0},  # 19 m summit clearing
                {"minX": 397.0, "maxX": 425.0, "minZ": -4186.0, "maxZ": -4138.0},  # SE camera corridor
            ],
            "ks069_emmaus_kirche_sued": [
                {"minX": 948.0, "maxX": 1005.0, "minZ": -4057.0, "maxZ": -3984.0},  # church + forecourt + SW vista corridor
            ],
        }
        for e in ents:
            eid = str(e.get("id", ""))
            if eid in clear_map:
                e["clearTrees"] = clear_map[eid]
        res = ksh.register_sector_entries(SECTOR_ID, ents, supersedes=[])
        print("[KS-069] clearTrees patched:", {k: len(v) for k, v in clear_map.items()},
              "total=", res.get("total_buildings"), "sacred_tha=", res.get("sacred_tha_intact"), flush=True)
    except Exception as e:
        print("[KS-069] clearTrees patch failed:", e, flush=True)


def main():
    t0 = time.time()
    gt = kbk.load_sector_gt(SECTOR_ID)
    buildings = gt["buildings"]

    assigned = {k: [] for k in BLOCK_ORDER}
    skipped_small = 0
    for b in buildings:
        if float(b.get("area_m2") or 0.0) < 25.0:
            skipped_small += 1
            continue
        cx, cz = float(b["cx"]), float(b["cz"])
        # Cycle 3: 8-block partition (z cut -3870; S x cuts 880/1080/1280; N x cuts 760/1000/1240)
        if cz < -3870.0:
            if cx < 880.0:
                key = "ks069_bismarckturm_sw"
            elif cx < 1080.0:
                key = "ks069_emmaus_kirche_sued"
            elif cx < 1280.0:
                key = "ks069_osthang_sued"
            else:
                key = "ks069_doenche_sued"
        else:
            if cx < 760.0:
                key = "ks069_hotel_nordwest"
            elif cx < 1000.0:
                key = "ks069_dorf_nord"
            elif cx < 1240.0:
                key = "ks069_schule_west"
            else:
                key = "ks069_doenche_nord"
        # Buildings straddling two blocks belong to the block owning their exact domain
        dx0_, dx1_, dz0_, dz1_ = BLOCKS[key]["domain"]
        if not (dx0_ <= cx <= dx1_ and dz0_ <= cz <= dz1_):
            for kk, cfg_ in BLOCKS.items():
                d0_, d1_, e0_, e1_ = cfg_["domain"]
                if d0_ <= cx <= d1_ and e0_ <= cz <= e1_:
                    key = kk
                    break
        assigned[key].append(b)
    print(f"[KS-069] buildings total={len(buildings)} used={sum(len(v) for v in assigned.values())} small_skipped={skipped_small}", flush=True)

    specs = []
    summary = {}
    for key in BLOCK_ORDER:
        cfg = BLOCKS[key]
        tb = time.time()
        scene = MapScene(name=key, tiles=ALL_TILES, anchor_xz=cfg["anchor"], radius=960.0)
        register_extra_mats(scene)
        domain = cfg["domain"]
        stats = {"built": 0, "skipped": 0, "heroes": 0, "windows": 0, "trees": 0, "errors": [], "props": 0}
        occupied = []

        # Bespoke heroes (Cycle 3 8-block assignment)
        if key == "ks069_emmaus_kirche_sued":
            add_emmaus_nave(scene, domain, occupied, stats)
            add_emmaus_tower(scene, domain, occupied, stats)
            add_emmaus_pfarrhaus(scene, domain, occupied, stats)
            add_emmaus_hall(scene, domain, occupied, stats)
            add_nahkauf(scene, domain, occupied, stats)
        elif key == "ks069_bismarckturm_sw":
            add_bismarckturm(scene, domain, occupied, stats)
        elif key == "ks069_hotel_nordwest":
            add_hotel_nw(scene, domain, occupied, stats)
        elif key == "ks069_schule_west":
            add_school(scene, domain, occupied, stats)
        elif key == "ks069_doenche_nord":
            add_vereinsheim(scene, domain, occupied, stats)

        # Heroes end here: protect their vertices from budget decimation
        hero_end_verts = len(scene.mesh.verts)

        # Generic building stock (heroes excluded; eligible for terrain-preserving decimation)
        blds = assigned[key]
        for idx, b in enumerate(blds):
            if str(b.get("id", "")) in HERO_IDS:
                continue
            build_generic_building(scene, b, idx, key, domain, stats, occupied)

        # Street furniture, hedges, trees (protected from decimation together with heroes)
        detail_start_verts = len(scene.mesh.verts)
        add_block_details(scene, key, domain, occupied, stats, tri_limit=27500)
        scene._protect_ranges = [(0, hero_end_verts), (detail_start_verts, len(scene.mesh.verts))]
        stats["tris"] = scene.mesh.triangle_count()
        stats["tris_pre_decimate"] = stats["tris"]
        if stats["tris"] > 27500:
            mod = None  # decimation handled in export_scene

        glb_path = os.path.join(LANDMARK_OUT, f"{key}.glb")
        manifest_path = os.path.join(EXPORTS_DIR, f"{key}_manifest.json")
        ok, rep = export_scene(scene, glb_path, max_mib=2.15,
                               start_preset=(1 if key == "ks069_emmaus_kirche_sued" else 0))
        size_mib = rep.get("size_mib", os.path.getsize(glb_path) / (1024 * 1024))
        # Cycle 3: radius 960 (x1.5 engine scale = 1440 m) keeps all 8 blocks loaded at overview & street views
        scene.radius = 960.0
        print(f"[{key}] ok={ok} size={size_mib:.2f} MiB built={stats['built']}/{len(blds)} heroes={stats['heroes']} "
              f"trees={len(rep.get('tree_instances', []))} tris={stats['tris']} skipped={stats['skipped']} "
              f"sidewalks={stats.get('sidewalks',0)} cars={stats.get('cars',0)} paving={stats.get('paving',0)} "
              f"errs={stats['errors'][:3]} ({time.time()-tb:.1f}s)", flush=True)
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump({
                "block": key, "name": cfg["name"], "glb": os.path.basename(glb_path),
                "anchor": list(cfg["anchor"]), "masks": cfg["masks"], "stats": stats,
                "size_mib": round(float(size_mib), 4),
                "trees": len(rep.get("tree_instances", [])),
                "collision_boxes": len(rep.get("collision_boxes", [])),
            }, f, indent=2)
        specs.append({
            "scene": scene, "id": key, "name": cfg["name"], "glb": glb_path,
            "report": rep, "extra_masks": cfg["masks"],
        })
        summary[key] = {
            "ok": ok, "size_mib": round(float(size_mib), 3),
            "buildings_total": len(blds), "built": stats["built"], "heroes": stats["heroes"],
            "skipped": stats["skipped"], "windows": stats["windows"],
            "trees": len(rep.get("tree_instances", [])), "tris": stats["tris"],
            "errors": stats["errors"][:5],
        }

    sup = list(gt["sector"].get("existing_landmark_ids") or ["kassel_brasselsberg_emmauskirche"])
    reg = kbk.register_sector_scenes(SECTOR_ID, specs, supersedes=sup)
    print(f"[REGISTER] keys={list(reg.keys())} n={reg.get('num_entries', reg.get('entries', '?'))}", flush=True)
    _apply_clear_trees()
    with open(os.path.join(BUILD_DIR, "build_summary.json"), "w", encoding="utf-8") as f:
        json.dump({
            "sector_id": SECTOR_ID,
            "blocks": summary,
            "register": {k: v for k, v in reg.items() if k != "entries"},
            "elapsed_s": round(time.time() - t0, 1),
        }, f, indent=2)


if __name__ == "__main__":
    main()
