# -*- coding: utf-8 -*-
"""KS-068 Brasselsberg / Druseltal / LFS / Dönche - Cycle 5 builder (12 sub-block GLBs, <=2.16 MiB).

Cycle 3 upgrades over Cycle 2:
- 8 strictly disjoint GLBs (all <= 2.20 MiB) freeing triangle headroom on heavy residential zones:
  SW hub/Augustinum, SW Luisenhaus valley, NW Brasselsberg ridge, NW village west, NW village east,
  CE Stiftsheim valley, E valley south (Biohotel), NE LFS/Doenche north.
- Continuous terrain-hugging granite-curbed sidewalks (BordsteinGranitDE + concrete_block_de pavers)
  along Druseltalstrasse / Im Druseltal / Konrad-Adenauer-Strasse / Döncheweg and hillside lanes, built from
  adaptive short chords whose profile meets the curb_wavy audit (<= 0.04 m step per 1 m bin) and stays
  strictly off GM_ASPHALT (road_hits=0).
- Valley street-front retail: glazed ground-floor shopfronts with recessed glass, dark mullions,
  timber/dark fascias with PIL shop sign textures, awnings and outdoor seating/planters; plus compact
  sculpted curbside/forecourt parked cars (add_parked_car_lite, 260-320 tris, flush wheels, off-asphalt).
- Hillside villa relief: dormers, shutters, timber balconies, corner quoins, chimneys, bay windows (Erker)
  and garden railings on far more houses (triangle cap lifted after block split).
- Doenche reserve edge timber rail fences, wooden trail gates, trailside info signs; LFS training yard
  apparatus (hose drying rack, red hydrant stanchions, training container, scaffold tower, breach wall).
"""
import os, sys, json, math, random, time

ROOT = "/home/user/Projects/drivesim/driving-simulator.blend"
for _p in (ROOT + "/models/baunatal_redzone_v300", ROOT + "/models/baunatal_v300", ROOT + "/models/kassel_v400/tools"):
    if _p not in sys.path:
        sys.path.insert(0, _p)
try:
    import PIL
except Exception:
    pass
import bpy

from mapkit import MapScene, furniture_de, props
from mapkit.terrain_math import sample_ground_y, is_asphalt, footprint_min_ground_y
from mapkit.props import STVO_ATLAS_UV
import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh
import baunatal_core_fsb_utils as fsu

SECTOR_ID = "KS-068"
SDIR = os.path.join(ROOT, "models/kassel_v400/sectors", SECTOR_ID)
BUILD_DIR = os.path.join(SDIR, "build")
EXPORTS_DIR = os.path.join(SDIR, "exports")
LANDMARK_OUT = os.path.join(ROOT, "docs/game_assets/landmarks")
BBOX = (400.0, 2200.0, -5650.0, -4350.0)
ALL_TILES = [(ix, iz) for ix in range(400, 405) for iz in range(388, 392)]

BLOCKS = {
    "ks068_sw_hub_augustinum": {
        "name": "KS-068 Druseltal Hub / Augustinum",
        "anchor": (730.0, -5425.0),
        "rects": [(400.0, 906.0, -5650.0, -5120.0)],
        "masks": [{"minX": 400.25, "maxX": 905.75, "minZ": -5649.75, "maxZ": -5120.25}],
        "trees_target": 98,
    },
    "ks068_sw_luisenhaus_n": {
        "name": "KS-068 Luisenhaus / Druseltal Nord",
        "anchor": (1080.0, -5525.0),
        "rects": [(906.0, 1250.0, -5650.0, -5400.0)],
        "masks": [{"minX": 906.25, "maxX": 1249.75, "minZ": -5649.75, "maxZ": -5400.25}],
        "trees_target": 64,
    },
    "ks068_sw_luisenhaus_s": {
        "name": "KS-068 Luisenhaus / Konrad-Adenauer Sued",
        "anchor": (1080.0, -5260.0),
        "rects": [(906.0, 1250.0, -5400.0, -5120.0)],
        "masks": [{"minX": 906.25, "maxX": 1249.75, "minZ": -5399.75, "maxZ": -5120.25}],
        "trees_target": 65,
    },
    "ks068_nw_brasselsberg_ridge": {
        "name": "KS-068 Brasselsberg Ridge",
        "anchor": (760.0, -4960.0),
        "rects": [(400.0, 1250.0, -5120.0, -4800.0)],
        "masks": [{"minX": 400.25, "maxX": 1249.75, "minZ": -5119.75, "maxZ": -4800.25}],
        "trees_target": 200,
    },
    "ks068_nw_village_west": {
        "name": "KS-068 Brasselsberg Village West",
        "anchor": (610.0, -4580.0),
        "rects": [(400.0, 850.0, -4800.0, -4350.0)],
        "masks": [{"minX": 400.25, "maxX": 849.75, "minZ": -4799.75, "maxZ": -4350.25}],
        "trees_target": 95,
    },
    "ks068_nw_village_east": {
        "name": "KS-068 Brasselsberg Village East",
        "anchor": (1065.0, -4580.0),
        "rects": [(850.0, 1250.0, -4800.0, -4350.0)],
        "masks": [{"minX": 850.25, "maxX": 1249.75, "minZ": -4799.75, "maxZ": -4350.25}],
        "trees_target": 128,
    },
    "ks068_ce_stiftsheim_w": {
        "name": "KS-068 Stiftsheim / Druseltal West",
        "anchor": (1335.0, -5460.0),
        "rects": [(1250.0, 1415.0, -5650.0, -5260.0)],
        "masks": [{"minX": 1250.25, "maxX": 1414.75, "minZ": -5649.75, "maxZ": -5260.25}],
        "trees_target": 50,
    },
    "ks068_ce_stiftsheim_e": {
        "name": "KS-068 Druseltal Kaulenberg",
        "anchor": (1505.0, -5460.0),
        "rects": [(1415.0, 1600.0, -5650.0, -5260.0)],
        "masks": [{"minX": 1415.25, "maxX": 1599.75, "minZ": -5649.75, "maxZ": -5260.25}],
        "trees_target": 50,
    },
    "ks068_e_valley_n": {
        "name": "KS-068 Druseltal Ost / Biohotel",
        "anchor": (1890.0, -5555.0),
        "rects": [(1600.0, 2200.0, -5650.0, -5460.0)],
        "masks": [{"minX": 1600.25, "maxX": 2199.75, "minZ": -5649.75, "maxZ": -5460.25}],
        "trees_target": 60,
    },
    "ks068_e_valley_s": {
        "name": "KS-068 Kurhessische / Doenche Sued",
        "anchor": (1890.0, -5360.0),
        "rects": [(1600.0, 2200.0, -5460.0, -5260.0)],
        "masks": [{"minX": 1600.25, "maxX": 2199.75, "minZ": -5459.75, "maxZ": -5260.25}],
        "trees_target": 118,
    },
    "ks068_ne_lfs_west": {
        "name": "KS-068 LFS / Doenche Nordwest",
        "anchor": (1620.0, -4800.0),
        "rects": [(1250.0, 1930.0, -5260.0, -4350.0)],
        "masks": [{"minX": 1250.25, "maxX": 1929.75, "minZ": -5259.75, "maxZ": -4350.25}],
        "trees_target": 180,
    },
    "ks068_ne_doenche_east": {
        "name": "KS-068 Doenche Ost / Freilandlabor",
        "anchor": (2065.0, -4800.0),
        "rects": [(1930.0, 2200.0, -5260.0, -4350.0)],
        "masks": [{"minX": 1930.25, "maxX": 2199.75, "minZ": -5259.75, "maxZ": -4350.25}],
        "trees_target": 264,
    },
}
BLOCK_ORDER = list(BLOCKS.keys())
RETIRED_GLBS = [
    "ks068_sw_druseltal_augustinum.glb",
    "ks068_nw_brasselsberg_villas.glb",
    "ks068_ce_feuerwehrschule_stiftsheim.glb",
    "ks068_e_doenche_lfs.glb",
    "ks068_ce_stiftsheim_valley.glb",
    "ks068_e_valley_south.glb",
    "ks068_sw_luisenhaus_valley.glb",
    "ks068_ne_lfs_doenche_north.glb",
    "ks068_ce_feuerwehrschule_stiftsheim_old.glb",
    "ks068_e_valley_old.glb",
]

HERO_IDS = {
    # SW care campus / CVJM / foresters
    "way/112792462", "way/193927942", "way/319295422", "way/153575838",
    "way/166622234", "way/166622235", "way/166622236", "way/166622237",
    "way/193927932", "way/193927936",
    # NW villas
    "way/184499781", "way/184499802", "way/184499819", "way/230271876",
    # CE LFS + Stiftsheim / Familienzentrum / tower
    "Building_DEHE06180000K3oD", "Building_DEHE06180000K3oG",
    "Building_DEHE06180000K3oP", "Building_DEHE06180000K3oH",
    "way/316266650", "way/316266647", "way/316266643",
    # E LFS complex / fire station / commercial / hotel / Doenche
    "relation/5586226", "Building_DEHE06180000K3oq", "Building_DEHE06180000K3oz",
    "Building_DEHE06180000K3on", "Building_DEHE06180000K3or",
    "way/161853436", "way/171883644", "way/196471937", "way/223576871",
    "way/192461047", "way/241925929",
    # tiny broken LoD2 roof stub next to road -> skipped
    "Building_DEHE06180000K3oI",
}

# Textured PBR wall choices (deduped: stone_wall_de / brick_sand_de / plaster_grey_de dropped)
WALL_MATS = [
    "plaster_cream_de", "plaster_warm_de", "plaster_cream_de", "plaster_warm_de",
    "plaster_cream_de", "PlasterGreyDE", "PlasterOchreDE", "PlasterRoseDE",
    "PlasterSageDE", "SandstoneDE", "brick_red_de", "PlasterWhiteDE",
    "PlasterBlueGreyDE", "plaster_warm_de", "TimberCladDE", "PlasterOchreDE",
]
ROOF_PITCHED = ["roof_clay_de", "roof_clay_de", "roof_slate_de", "RoofTerracottaDE",
                "roof_slate_de", "RoofAnthraciteDE", "roof_clay_de", "RoofTerracottaDE"]
ROOF_FLAT = ["roof_slate_de", "concrete_conc", "roof_metal_de"]
GLASS_UV = [(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)]
STRIP_UV = [(0.04, 0.04), (0.46, 0.04), (0.46, 0.96), (0.04, 0.96)]

TREE_MIN_SEP = 7.25

PODIUM_SHOP_IDS = {
    # Druseltal / Im Druseltal arterial 2-storey retail podiums
    "way/166622239", "way/193927933", "way/193927941", "way/193855846", "way/193856273",
    "way/369279087", "way/193927931", "way/193927938", "way/193927939", "way/193927947",
    "way/305742841", "way/319295417", "way/363529837", "way/193601372", "way/1217177844",
    "way/193601379", "way/193601382", "way/369248642", "way/369248650", "way/369248649",
    "way/369249199", "way/369249198", "way/369252082", "way/369252083", "way/349148913",
    "way/369252076", "way/192461301", "way/369247843",
    # Brasselsberg village retail podiums
    "way/184499804", "way/160462964", "way/184499807", "way/184499770",
    "way/234584123", "way/234584129", "way/230271854",
}

CURBSIDE_LIMITS = {
    "ks068_sw_hub_augustinum": 5, "ks068_sw_luisenhaus_n": 5, "ks068_sw_luisenhaus_s": 6,
    "ks068_nw_brasselsberg_ridge": 5, "ks068_nw_village_west": 5, "ks068_nw_village_east": 6,
    "ks068_ce_stiftsheim_w": 5, "ks068_ce_stiftsheim_e": 6, "ks068_e_valley_n": 4,
    "ks068_e_valley_s": 8, "ks068_ne_lfs_west": 3, "ks068_ne_doenche_east": 6,
}

# Populated by main() from the GT OSM dataset (streets / parking polygons)
OSM_STREETS = []
OSM_PARKING = []
SHOP_SPECS = {}
OSM_ROAD_PTS = []
RELIEF_CFG = {"limit": 17500, "level": 0, "lean": 0}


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


def _covers_asphalt(scene, x, z, pad=0.80):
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


def safe_footprint(scene, pts, min_area=20.0, pad=0.80):
    pts = ensure_ccw(pts)
    if len(pts) < 3 or abs(poly_signed_area(pts)) < min_area:
        return None
    for fac in (1.0, 0.985, 0.965, 0.94, 0.91, 0.88, 0.84, 0.80, 0.75, 0.70, 0.65, 0.60, 0.55, 0.50):
        test = shrink_toward_centroid(pts, fac)
        if abs(poly_signed_area(test)) < min_area:
            return None
        ok = True
        for i in range(len(test)):
            a = test[i]
            b = test[(i + 1) % len(test)]
            seg = math.hypot(b[0] - a[0], b[1] - a[1])
            ns = max(1, int(math.ceil(seg / 0.8)))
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
    if best is None:
        return None, 0.0, 0.0
    return ensure_ccw(best[1]), best[0], best[2]


def clip_half(poly, axis, val, keep_le=True):
    out = []
    n = len(poly)
    for i in range(n):
        a = poly[i]
        b = poly[(i + 1) % n]
        fa = a[axis] - val
        fb = b[axis] - val
        if not keep_le:
            fa, fb = -fa, -fb
        ina = fa <= 1e-9
        inb = fb <= 1e-9
        if ina:
            out.append(a)
        if ina != inb:
            t = fa / (fa - fb)
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    cl = []
    for p in out:
        if not cl or math.hypot(p[0] - cl[-1][0], p[1] - cl[-1][1]) > 1e-5:
            cl.append(p)
    if len(cl) > 2 and math.hypot(cl[0][0] - cl[-1][0], cl[0][1] - cl[-1][1]) < 1e-5:
        cl.pop()
    return cl


def decompose_poly(pts, max_depth=2, stop_cov=0.90, min_box=65.0):
    c0, oa, ang0 = min_area_obb(pts)
    if c0 is None:
        return []
    ca, sa = math.cos(-ang0), math.sin(-ang0)
    cc, ss = math.cos(ang0), math.sin(ang0)

    def leaf(loc):
        ob, o2, _ = min_area_obb(loc)
        if ob is None:
            return []
        return [[(q[0] * cc - q[1] * ss, q[0] * ss + q[1] * cc) for q in ob]]

    def rec(loc, depth):
        ob, o2, _ = min_area_obb(loc)
        if ob is None:
            return []
        ap = abs(poly_signed_area(loc))
        if depth >= max_depth or o2 < 2.0 * min_box or ap / max(1e-6, o2) >= stop_cov:
            return leaf(loc)
        xs = [p[0] for p in loc]
        zs = [p[1] for p in loc]
        if (max(xs) - min(xs)) >= (max(zs) - min(zs)):
            vals = sorted(xs)
            axis = 0
        else:
            vals = sorted(zs)
            axis = 1
        mid = 0.5 * (vals[0] + vals[-1])
        A = clip_half(loc, axis, mid, True)
        B = clip_half(loc, axis, mid, False)
        if abs(poly_signed_area(A)) < min_box * 0.4 or abs(poly_signed_area(B)) < min_box * 0.4:
            return leaf(loc)
        return rec(A, depth + 1) + rec(B, depth + 1)

    loc = [(p[0] * ca - p[1] * sa, p[0] * sa + p[1] * ca) for p in pts]
    return rec(loc, 0)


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


def add_oriented_bar(scene, wx, wy, wz, yaw, dx, dz, dy, mat):
    """Rotated box centered at world (wx, wy, wz), yaw in radians, length dx along (cos,sin), width dz."""
    ca, sa = math.cos(yaw), math.sin(yaw)
    hx, hz = dx * 0.5, dz * 0.5
    corners_w = [(wx + lx * ca - lz * sa, wz + lx * sa + lz * ca)
                 for lx, lz in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz))]
    ybot, ytop = wy - dy * 0.5, wy + dy * 0.5
    lb = [scene.to_local(cx_, ybot, cz_) for cx_, cz_ in corners_w]
    lt = [scene.to_local(cx_, ytop, cz_) for cx_, cz_ in corners_w]
    scene.mesh.add_quad_auto_uv(lt[0], lt[1], lt[2], lt[3], mat, force_up=True)
    if dz > 0.30:
        scene.mesh.add_quad_auto_uv(lb[0], lb[1], lb[2], lb[3], mat, force_up=True)
    for i in range(4):
        j = (i + 1) % 4
        scene.mesh.add_quad_auto_uv(lb[i], lb[j], lt[j], lt[i], mat)


def lpt(ox, oz, yaw_rad, lx, ly):
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    return (ox + lx * c - ly * s, oz + lx * s + ly * c)


def add_lbox(scene, ox, oz, yaw_rad, lx, ly, y0, y1, sx, sy, mat, skip_bottom=False):
    """Local-frame oriented box centered at local (lx, ly), size sx*sy, world height y0..y1."""
    x0, z0 = lpt(ox, oz, yaw_rad, lx, ly)
    hx, hy = sx * 0.5, sy * 0.5
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    corners_w = [(x0 + ux * c - uy * s, z0 + ux * s + uy * c)
                 for ux, uy in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy))]
    lb = [scene.to_local(cx_, y0, cz_) for cx_, cz_ in corners_w]
    lt = [scene.to_local(cx_, y1, cz_) for cx_, cz_ in corners_w]
    scene.mesh.add_quad_auto_uv(lt[0], lt[1], lt[2], lt[3], mat, force_up=True)
    if not skip_bottom:
        scene.mesh.add_quad_auto_uv(lb[0], lb[1], lb[2], lb[3], mat, force_up=True)
    for i in range(4):
        j = (i + 1) % 4
        scene.mesh.add_quad_auto_uv(lb[i], lb[j], lt[j], lt[i], mat)


def add_lcyl(scene, ox, oz, yaw_rad, lx, ly, y0, y1, radius, mat, segs=8, cap_top=True):
    x0, z0 = lpt(ox, oz, yaw_rad, lx, ly)
    add_world_cyl(scene, x0, z0, y0, y1, radius, mat, segs=segs, cap_top=cap_top)


def add_parked_car_lite(scene, wx, wz, yaw_deg, style="sedan", paint_mat="CarSilverLiteDE", lift=0.0):
    """Compact sculpted German passenger car (~260-320 tris) with flush 8-seg wheels.
    Bottom of all tires sits at y_ground = min local terrain + 0.004 (+ optional apron lift) -> 0 levitation, 0 wheel sink."""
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

    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)

    def min_ground():
        ys = [gnd(scene, wx, wz)]
        for lx in (-1.8, 0.0, 1.8):
            for lz in (-0.85, 0.85):
                ys.append(gnd(scene, wx + lx * ca - lz * sa, wz + lx * sa + lz * ca))
        return min(ys) + 0.004

    yg = min_ground() + float(lift)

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

    rings = []
    for (sx, hw_b, yb, hw_s) in stations:
        rings.append({
            "b_r": (sx, yb + 0.02, -hw_b), "b_l": (sx, yb + 0.02, hw_b),
            "s_r": (sx, belt, -hw_s), "s_l": (sx, belt, hw_s),
            "t_r": (sx, belt + 0.055, -hw_s * 0.96), "t_l": (sx, belt + 0.055, hw_s * 0.96),
        })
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
    for r_end, sx_end in ((rings[0], stations[0][0] - 0.4), (rings[-1], stations[-1][0] + 0.4)):
        for ka, kb in (("b_r", "s_r"), ("s_r", "t_r"), ("t_r", "t_l"), ("t_l", "s_l"), ("s_l", "b_r")):
            quad((r_end[ka], r_end[kb], (sx_end, r_end[kb][1] * 0.85 + 0.25, 0.0), (sx_end, r_end[ka][1] * 0.8 + 0.1, 0.0)),
                 paint_mat, exp_c=(sx_end, 0.6, 0.0))
    gl = []
    for gx, hw_c, zt in ((glass_x0, 0.66, roof_z), (glass_x0 + 0.42, 0.76, roof_z),
                         (glass_x1 - 0.55, 0.76, roof_z), (glass_x1, 0.66, roof_z - 0.06)):
        gl.append(((gx, belt + 0.02, -0.78 if abs(gx) < 1.9 else -0.70),
                   (gx, belt + 0.02, 0.78 if abs(gx) < 1.9 else 0.70),
                   (gx, zt, -hw_c), (gx, zt, hw_c)))
    for i in range(len(gl) - 1):
        a0, a1 = gl[i], gl[i + 1]
        mx_ = 0.5 * (a0[0][0] + a1[0][0])
        for side_idx in (0, 1):
            if side_idx == 0:
                pts = (a0[0], a1[0], a1[2], a0[2])
            else:
                pts = (a0[1], a0[3], a1[3], a1[1])
            quad(pts, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.6), exp_c=(mx_, belt + 0.4, (-1.0 if side_idx == 0 else 1.0)))
        quad((a0[2], a1[2], a1[3], a0[3]), "CarRoofLiteDE", up=True)
    quad((gl[0][2], gl[0][3], gl[1][3], gl[1][2]), "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.6), exp_c=(glass_x0 - 1.0, 1.1, 0.0))
    quad((gl[-1][2], gl[-1][3], gl[-2][3], gl[-2][2]), "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.6), exp_c=(glass_x1 + 1.0, 1.1, 0.0))
    quad((gl[0][2], gl[1][2], gl[1][3], gl[0][3]), "CarRoofLiteDE", up=True)
    quad((gl[-2][2], gl[-1][2], gl[-1][3], gl[-2][3]), "CarRoofLiteDE", up=True)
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
            for cap_pts, mat_c, exp_z in ((outer, "CarTireDE", wz_l + 0.5 * (1 if wz_l > 0 else -1)),
                                          (inner, "CarTireDE", wz_l - 0.5 * (1 if wz_l > 0 else -1))):
                lpts = [WL(*pp) for pp in cap_pts]
                idxs = [scene.mesh.add_vert(*pp) for pp in (lpts[0], lpts[2], lpts[4], lpts[6])]
                idxs2 = [scene.mesh.add_vert(*pp) for pp in (lpts[2], lpts[4], lpts[6], lpts[0])]
                scene.mesh.add_face(idxs, "CarTireDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
                scene.mesh.add_face(idxs2, "CarTireDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
                rl = []
                for k in range(4):
                    ang = math.tau * k / 4 + math.pi * 0.25
                    px_ = wx_l + math.cos(ang) * r_w * 0.56
                    py_ = math.sin(ang) * r_w * 0.56 + r_w
                    zc = wz_l + 0.104 * (1 if wz_l > 0 else -1)
                    rl.append((px_, py_, zc))
                quad((rl[0], rl[1], rl[2], rl[3]), "CarRimDE", exp_c=(wx_l, r_w * 2, wz_l))
    return yg


def rect_local(cx, cz, yaw_deg, length, width):
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)
    hx, hz = length * 0.5, width * 0.5
    return [(cx + lx * ca - lz * sa, cz + lx * sa + lz * ca)
            for lx, lz in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz))]


def in_rects(x, z, rects, margin=0.0):
    for x0, x1, z0, z1 in rects:
        if x0 + margin <= x <= x1 - margin and z0 + margin <= z <= z1 - margin:
            return True
    return False


def gnd(scene, x, z):
    return scene.ground_y(x, z)


def tree_ok(scene, x, z, rects, occupied, margin=3.0):
    if not in_rects(x, z, rects, margin=margin):
        return False
    if _covers_asphalt(scene, x, z, pad=1.9):
        return False
    for bx0, bx1, bz0, bz1 in occupied:
        if bx0 - 2.3 <= x <= bx1 + 2.3 and bz0 - 2.3 <= z <= bz1 + 2.3:
            return False
    return True


def prop_ok(scene, x, z, rects, margin=2.2, pad=1.2):
    if not in_rects(x, z, rects, margin=margin):
        return False
    return not _covers_asphalt(scene, x, z, pad=pad)


def register_extra_mats(scene):
    mb = scene.mat_bank
    # Solid plaster / masonry accents (0 image bytes; dedupes rare PBRs)
    mb.register_solid_mat("PlasterSageDE", (0.56, 0.62, 0.52), 0.82, 0.0, 0.22)
    mb.register_solid_mat("PlasterRoseDE", (0.68, 0.48, 0.43), 0.82, 0.0, 0.22)
    mb.register_solid_mat("PlasterOchreDE", (0.72, 0.55, 0.28), 0.82, 0.0, 0.22)
    mb.register_solid_mat("PlasterWhiteDE", (0.86, 0.85, 0.82), 0.82, 0.0, 0.22)
    mb.register_solid_mat("PlasterGreyDE", (0.40, 0.41, 0.42), 0.82, 0.0, 0.22)
    mb.register_solid_mat("SandstoneDE", (0.44, 0.34, 0.23), 0.86, 0.0, 0.22)
    mb.register_solid_mat("ConcreteLightDE", (0.68, 0.68, 0.66), 0.86, 0.0, 0.22)
    mb.register_solid_mat("TimberDarkDE", (0.24, 0.145, 0.085), 0.78, 0.0, 0.28)
    mb.register_solid_mat("ShutterGreenDE", (0.09, 0.18, 0.11), 0.74, 0.0, 0.25)
    mb.register_solid_mat("SlateDarkDE", (0.15, 0.17, 0.20), 0.65, 0.10, 0.34)
    mb.register_solid_mat("RM_TramRailSteel", (0.38, 0.39, 0.42), 0.30, 0.88, 0.50)
    mb.register_solid_mat("RM_ZebraStripeDE", (0.88, 0.88, 0.85), 0.72, 0.0, 0.18)
    mb.register_solid_mat("CatenaryWireSteelDE", (0.04, 0.04, 0.05), 0.50, 0.70, 0.30)
    mb.register_solid_mat("CatenaryMastGreenDE", (0.12, 0.19, 0.14), 0.55, 0.45, 0.32)
    mb.register_solid_mat("PlatformTactileYellowDE", (0.84, 0.68, 0.09), 0.72, 0.0, 0.25)
    mb.register_solid_mat("RM_AnchorHidden", (0.45, 0.45, 0.45), 0.90, 0.0, 0.10)
    # --- Cycle 3 additions (all tiny solid mats, 0 texture bytes) ---
    # Compact parked cars (same palette as KS-069 lite cars)
    mb.register_solid_mat("CarSilverLiteDE", (0.58, 0.60, 0.63), 0.28, 0.42, 0.42)
    mb.register_solid_mat("CarWhiteLiteDE", (0.78, 0.78, 0.75), 0.30, 0.28, 0.40)
    mb.register_solid_mat("CarRedLiteDE", (0.42, 0.045, 0.055), 0.28, 0.36, 0.42)
    mb.register_solid_mat("CarBlueLiteDE", (0.055, 0.14, 0.32), 0.28, 0.38, 0.42)
    mb.register_solid_mat("CarGraphiteLiteDE", (0.09, 0.10, 0.12), 0.30, 0.40, 0.40)
    mb.register_solid_mat("CarRoofLiteDE", (0.36, 0.38, 0.41), 0.34, 0.34, 0.38)
    mb.register_solid_mat("CarTireDE", (0.045, 0.046, 0.050), 0.84, 0.0, 0.12)
    mb.register_solid_mat("CarRimDE", (0.56, 0.58, 0.60), 0.36, 0.68, 0.42)
    # Striped fabric awnings & retail trim
    mb.register_solid_mat("AwningRedDE", (0.55, 0.055, 0.050), 0.88, 0.0, 0.14)
    mb.register_solid_mat("AwningCreamDE", (0.86, 0.80, 0.66), 0.90, 0.0, 0.12)
    mb.register_solid_mat("AwningGreenDE", (0.06, 0.28, 0.13), 0.88, 0.0, 0.14)
    mb.register_solid_mat("AwningBlueDE", (0.07, 0.16, 0.38), 0.88, 0.0, 0.14)
    mb.register_solid_mat("ShopFasciaDarkDE", (0.055, 0.065, 0.075), 0.60, 0.15, 0.35)
    mb.register_solid_mat("ShopInteriorAmberDE", (0.52, 0.36, 0.16), 0.70, 0.0, 0.20)
    # Rustic Doenche timber fences / gates / signs / LFS yard props
    mb.register_solid_mat("TimberWeatheredDE", (0.30, 0.24, 0.17), 0.92, 0.0, 0.10)
    mb.register_solid_mat("TimberOakDE", (0.38, 0.27, 0.15), 0.86, 0.0, 0.14)
    mb.register_solid_mat("SignWhiteDE", (0.88, 0.87, 0.83), 0.72, 0.0, 0.20)
    mb.register_solid_mat("HydrantRedDE", (0.52, 0.045, 0.035), 0.42, 0.35, 0.42)
    mb.register_solid_mat("HoseCanvasDE", (0.78, 0.74, 0.62), 0.92, 0.0, 0.10)
    mb.register_solid_mat("TrainContainerGreenDE", (0.09, 0.21, 0.11), 0.58, 0.25, 0.32)
    mb.register_solid_mat("TrainScaffoldSteelDE", (0.50, 0.52, 0.54), 0.42, 0.72, 0.42)
    mb.register_solid_mat("TrainHazardYellowDE", (0.86, 0.64, 0.05), 0.55, 0.10, 0.28)
    mb.register_solid_mat("ScaffoldPlankDE", (0.52, 0.40, 0.22), 0.88, 0.0, 0.14)
    # --- Cycle 4 additions (solid mats, 0 texture bytes) ---
    mb.register_solid_mat("BurnCharDE", (0.035, 0.032, 0.030), 0.95, 0.0, 0.08)
    mb.register_solid_mat("BurnSteelDE", (0.17, 0.16, 0.15), 0.56, 0.55, 0.38)
    mb.register_solid_mat("FireBayRedDE", (0.58, 0.065, 0.045), 0.78, 0.0, 0.18)
    mb.register_solid_mat("FireBayWhiteDE", (0.87, 0.87, 0.83), 0.80, 0.0, 0.16)
    mb.register_solid_mat("TrainingYellowFrameDE", (0.86, 0.67, 0.08), 0.62, 0.1, 0.25)
    mb.register_solid_mat("ParkBayDE", (0.23, 0.24, 0.25), 0.86, 0.0, 0.18)
    mb.register_solid_mat("KurhessPanelDE", (0.72, 0.71, 0.66), 0.62, 0.08, 0.30)
    mb.register_solid_mat("KurhessBlueDE", (0.10, 0.20, 0.42), 0.55, 0.12, 0.32)
    mb.register_solid_mat("DomSignDarkDE", (0.06, 0.07, 0.08), 0.55, 0.15, 0.35)
    mb.register_solid_mat("VergeGreenDE", (0.33, 0.45, 0.22), 0.92, 0.0, 0.10)
    mb.register_solid_mat("FurnDE_Timber", (0.43, 0.29, 0.16), 0.74, 0.0, 0.18)
    # --- Cycle 5 additions (solid mats, 0 texture bytes): roof/facade variation & Doenche garden ---
    mb.register_solid_mat("RoofTerracottaDE", (0.48, 0.19, 0.11), 0.84, 0.0, 0.18)
    mb.register_solid_mat("RoofAnthraciteDE", (0.11, 0.12, 0.14), 0.74, 0.05, 0.22)
    mb.register_solid_mat("PlasterBlueGreyDE", (0.50, 0.58, 0.65), 0.82, 0.0, 0.22)
    mb.register_solid_mat("TimberCladDE", (0.20, 0.115, 0.065), 0.84, 0.0, 0.16)
    mb.register_solid_mat("GardenSoilDE", (0.18, 0.13, 0.08), 0.95, 0.0, 0.08)
    mb.register_solid_mat("CropGreenDE", (0.20, 0.44, 0.14), 0.90, 0.0, 0.12)
    mb.register_solid_mat("StrawGoldDE", (0.66, 0.54, 0.25), 0.92, 0.0, 0.10)


# ---------------------------------------------------------------------------
# Facade primitives
# ---------------------------------------------------------------------------

def emit_panel(scene, fr, u0, u1, y0, y1, d, mat, uv_rect=None):
    nx, nz = fr["nx"], fr["nz"]
    ux, uz = fr["ux"], fr["uz"]
    p0x, p0z = fr["p0"]

    def pt(u, y):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)
    la = scene.to_local(*pt(u0, y0))
    lb = scene.to_local(*pt(u1, y0))
    lc = scene.to_local(*pt(u1, y1))
    ld = scene.to_local(*pt(u0, y1))
    if uv_rect is None:
        uv_rect = [(0, 0), (1, 0), (1, 1), (0, 1)]
    e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
    e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    if cnx * nx + cny * (-nz) >= 0.0:
        pts = (la, lb, lc, ld)
        uvs = uv_rect
    else:
        pts = (lb, la, ld, lc)
        uvs = [uv_rect[1], uv_rect[0], uv_rect[3], uv_rect[2]]
    idxs = [scene.mesh.add_vert(*p) for p in pts]
    scene.mesh.add_face(idxs, mat, uvs=uvs)


def emit_face_tri(scene, fr, pts_uy, d, mat):
    nx, nz = fr["nx"], fr["nz"]
    ux, uz = fr["ux"], fr["uz"]
    p0x, p0z = fr["p0"]
    locs = []
    for u, y in pts_uy:
        wx = p0x + ux * u + nx * d
        wz = p0z + uz * u + nz * d
        locs.append(scene.to_local(wx, y, wz))
    a, b, c = locs
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    fnx = e1[1] * e2[2] - e1[2] * e2[1]
    fny = e1[2] * e2[0] - e1[0] * e2[2]
    if fnx * nx + fny * (-nz) < 0.0:
        b, c = c, b
    idxs = [scene.mesh.add_vert(*p) for p in (a, b, c)]
    scene.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)])


def emit_quad_local_oriented(scene, p0, p1, p2, p3, out_x, out_y, mat):
    """Add quad given in Blender local coords, oriented to face outward (out_x, out_y)."""
    e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    e2 = (p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2])
    fnx = e1[1] * e2[2] - e1[2] * e2[1]
    fny = e1[2] * e2[0] - e1[0] * e2[2]
    if fnx * out_x + fny * out_y < 0.0:
        p1, p2, p3 = p3, p2, p1
    idxs = [scene.mesh.add_vert(*p) for p in (p0, p1, p2, p3)]
    scene.mesh.add_face(idxs, mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])


def emit_face_box(scene, fr, u0, u1, y0, y1, d0, d1, mat):
    def pt(u, y, d):
        return (fr["p0"][0] + fr["ux"] * u + fr["nx"] * d, y, fr["p0"][1] + fr["uz"] * u + fr["nz"] * d)
    emit_panel(scene, fr, u0, u1, y0, y1, d1, mat)
    for yy in (y1, y0):
        a = scene.to_local(*pt(u0, yy, d0))
        b = scene.to_local(*pt(u1, yy, d0))
        c = scene.to_local(*pt(u1, yy, d1))
        d = scene.to_local(*pt(u0, yy, d1))
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (d[0] - a[0], d[1] - a[1], d[2] - a[2])
        up = (e1[0] * e2[1] - e1[1] * e2[0]) > 0.0
        if (yy == y1 and not up) or (yy == y0 and up):
            a, b, c, d = d, c, b, a
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (a, b, c, d)], mat)
    ux, uz = fr["ux"], fr["uz"]
    for uu, sgn in ((u0, -1.0), (u1, 1.0)):
        a = scene.to_local(*pt(uu, y0, d0))
        b = scene.to_local(*pt(uu, y0, d1))
        c = scene.to_local(*pt(uu, y1, d1))
        d = scene.to_local(*pt(uu, y1, d0))
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (d[0] - a[0], d[1] - a[1], d[2] - a[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fnz = e1[0] * e2[1] - e1[1] * e2[0]
        if fnx * (ux * sgn) + fnz * (-(uz * sgn)) < 0.0:
            a, b, c, d = b, a, d, c
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (a, b, c, d)], mat)


def emit_window(scene, fr, uc, wy0, ww, wh, frame_mat, shutters=False, shutter_mat="ShutterGreenDE", sill=False, d0=0.0):
    """Proud-framed atlas window: frame quad + glass quad + optional sill/shutters = 4-10 tris."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    emit_panel(scene, fr, u0 - 0.09, u1 + 0.09, wy0 - 0.07, wy0 + wh + 0.07, d0 + 0.025, frame_mat)
    emit_panel(scene, fr, u0, u1, wy0, wy0 + wh, d0 + 0.048, "THA7WindowAtlasDE", uv_rect=GLASS_UV)
    if sill:
        emit_panel(scene, fr, u0 - 0.13, u1 + 0.13, wy0 - 0.12, wy0 - 0.07, d0 + 0.055, "ConcreteLightDE")
    if shutters:
        emit_panel(scene, fr, u0 - 0.46, u0 - 0.05, wy0 - 0.03, wy0 + wh + 0.03, d0 + 0.032, shutter_mat)
        emit_panel(scene, fr, u1 + 0.05, u1 + 0.46, wy0 - 0.03, wy0 + wh + 0.03, d0 + 0.032, shutter_mat)


def emit_lfs_strips(scene, b, fp, frame_mat="WhiteFrameDE", pitch=5.5, strip_w=2.1,
                    spandrel_mat=None, strip_uv=None, band_mat="ConcreteLightDE",
                    pilaster_mat="brick_red_de", decor=True, ribbon=False):
    """Tall vertical industrial glazing strips + brick banding, pilasters & parapet coping."""
    floors = b.floors
    if ribbon:
        # Cycle 8: Ausbildung G white plaster with horizontal ribbon windows + white mullions
        for ei in range(4):
            fr = b.faces[str(ei)]
            L = fr["L"]
            if L < 2.8:
                continue
            margin = min(1.15, L * 0.12)
            # skip ground floor on the east facade (bespoke bay doors / stairwell tower added)
            fl_start = 1 if fr["nx"] > 0.85 else 0
            for fl in range(fl_start, floors):
                yb = b.plinth_top_y + fl * b.floor_h
                wy0 = yb + 0.88
                wy1 = yb + 2.28
                if fl == 0:
                    wy0 = b.plinth_top_y + 0.95
                    wy1 = b.plinth_top_y + 2.55
                if wy1 > b.eave_y - 0.35:
                    wy1 = b.eave_y - 0.35
                if wy1 - wy0 < 0.55:
                    continue
                emit_panel(scene, fr, margin - 0.10, L - margin + 0.10, wy0 - 0.09, wy1 + 0.09, 0.032, "WhiteFrameDE")
                emit_panel(scene, fr, margin, L - margin, wy0, wy1, 0.060, "THA7WindowAtlasDE", uv_rect=strip_uv or STRIP_UV)
                nm = max(2, int(round((L - 2.0 * margin) / 1.55)))
                for k in range(1, nm):
                    um = margin + (L - 2.0 * margin) * k / nm
                    emit_panel(scene, fr, um - 0.055, um + 0.055, wy0, wy1, 0.078, "WhiteFrameDE")
                yt = 0.5 * (wy0 + wy1)
                emit_panel(scene, fr, margin, L - margin, yt - 0.04, yt + 0.04, 0.076, "WhiteFrameDE")
            if decor:
                if band_mat and floors >= 2:
                    for fl in range(1, floors):
                        yb2 = b.plinth_top_y + fl * b.floor_h
                        if b.plinth_top_y + 0.6 < yb2 < b.eave_y - 0.6:
                            emit_panel(scene, fr, 0.0, L, yb2 - 0.10, yb2 + 0.10, 0.082, band_mat)
                if pilaster_mat and L > 4.5:
                    pw = min(0.70, L * 0.11)
                    emit_panel(scene, fr, 0.0, pw, b.plinth_top_y, b.eave_y, 0.055, pilaster_mat)
                    emit_panel(scene, fr, L - pw, L, b.plinth_top_y, b.eave_y, 0.055, pilaster_mat)
                emit_panel(scene, fr, 0.0, L, b.eave_y - 0.26, b.eave_y + 0.02, 0.11, "ConcreteLightDE")
        return
    for ei in range(4):
        fr = b.faces[str(ei)]
        L = fr["L"]
        if L < 2.8:
            continue
        margin = min(1.45, L * 0.13)
        usable = L - 2.0 * margin
        n = max(1, min(8, int(round(usable / max(2.0, pitch))))) if usable > 3.2 else 1
        sw = min(strip_w, (usable / max(1, n)) * 0.60)
        y0 = b.plinth_top_y + 0.42
        y1 = b.eave_y - 0.42
        if y1 - y0 < 0.9:
            continue
        for k in range(n):
            uc = margin + usable * (k + 0.5) / n
            emit_panel(scene, fr, uc - sw * 0.5 - 0.12, uc + sw * 0.5 + 0.12, y0 - 0.09, y1 + 0.09, 0.032, frame_mat)
            emit_panel(scene, fr, uc - sw * 0.5, uc + sw * 0.5, y0, y1, 0.060, "THA7WindowAtlasDE",
                       uv_rect=strip_uv or STRIP_UV)
        if floors >= 2 and spandrel_mat:
            for fl in range(1, floors):
                yb = b.plinth_top_y + fl * b.floor_h
                if b.plinth_top_y + 0.5 < yb < b.eave_y - 0.4:
                    emit_panel(scene, fr, 0.0, L, yb - 0.16, yb + 0.16, 0.088, spandrel_mat)
        if decor:
            # Crisp brick/concrete string courses between floors
            if band_mat and floors >= 2:
                for fl in range(1, floors):
                    yb = b.plinth_top_y + fl * b.floor_h + (0.28 if fl % 1 == 0 else 0.0)
                    if b.plinth_top_y + 0.6 < yb < b.eave_y - 0.6:
                        emit_panel(scene, fr, 0.0, L, yb - 0.13, yb + 0.13, 0.095, band_mat)
            # Corner pilasters (brick/stone articulation)
            if pilaster_mat and L > 4.5:
                pw = min(0.75, L * 0.12)
                emit_panel(scene, fr, 0.0, pw, b.plinth_top_y, b.eave_y, 0.055, pilaster_mat)
                emit_panel(scene, fr, L - pw, L, b.plinth_top_y, b.eave_y, 0.055, pilaster_mat)
            # Parapet coping band at eave
            emit_panel(scene, fr, 0.0, L, b.eave_y - 0.26, b.eave_y + 0.02, 0.11, "ConcreteLightDE")


def face_by_normal(b, ntx, ntz):
    best = None
    bd = -9.0
    for ei in range(4):
        fr = b.faces[str(ei)]
        d = fr["nx"] * ntx + fr["nz"] * ntz
        if d > bd:
            bd = d
            best = fr
    return best


def emit_door(scene, b, ntx, ntz, portal_mat="ConcreteLightDE", door_mat="TimberDarkDE",
              pw=1.7, ph=2.55, portal=True, uc_frac=0.5, x_off=None):
    fr = face_by_normal(b, ntx, ntz)
    uc = fr["L"] * uc_frac if x_off is None else x_off
    if portal:
        emit_face_box(scene, fr, uc - pw * 0.5 - 0.32, uc + pw * 0.5 + 0.32,
                      b.plinth_top_y, b.plinth_top_y + ph + 0.28, 0.0, 0.10, portal_mat)
    emit_panel(scene, fr, uc - pw * 0.5, uc + pw * 0.5, b.plinth_top_y + 0.08,
               b.plinth_top_y + ph, 0.135, door_mat)
    return fr, uc


def emit_door_on_face(scene, b, ei, u_c, w=1.05, h=2.15, portal_mat="ConcreteLightDE", door_mat="TimberDarkDE"):
    fr = b.faces[str(ei)]
    y0 = b.plinth_top_y
    emit_face_box(scene, fr, u_c - w * 0.5 - 0.24, u_c + w * 0.5 + 0.24, y0, y0 + h + 0.22, 0.0, 0.085, portal_mat)
    emit_panel(scene, fr, u_c - w * 0.5, u_c + w * 0.5, y0 + 0.06, y0 + h, 0.12, door_mat)
    # small transom glass strip in door
    emit_panel(scene, fr, u_c - w * 0.34, u_c + w * 0.34, y0 + h - 0.55, y0 + h - 0.12, 0.135, "THA7WindowAtlasDE", uv_rect=GLASS_UV)


def emit_garage_door_face(scene, b, ei, u_c, w=2.55, h=2.15):
    fr = b.faces[str(ei)]
    y0 = b.plinth_top_y
    emit_face_box(scene, fr, u_c - w * 0.5 - 0.18, u_c + w * 0.5 + 0.18, y0, y0 + h + 0.15, 0.0, 0.07, "ConcreteLightDE")
    emit_panel(scene, fr, u_c - w * 0.5, u_c + w * 0.5, y0 + 0.05, y0 + h, 0.10, "GarageDoorSteelDE")


def add_roof_dormers(scene, b, fp, idx, n_per_slope=1, max_dormers=2, wall_mat="plaster_cream_de",
                     roof_mat="roof_clay_de", width=1.35, height=0.92, frame_mat="WhiteFrameDE"):
    """Real pitched-roof gable dormers seated into the main roof slope (no floating)."""
    if b.roof not in ("gable", "hip"):
        return 0
    lens = [b.faces[str(i)]["L"] for i in range(4)]
    slope_eis = [0, 2] if lens[0] >= lens[1] else [1, 3]
    y_e = b.eave_y - 0.08
    added = 0
    for ei in slope_eis:
        if added >= max_dormers:
            break
        fr = b.faces[str(ei)]
        L = fr["L"]
        if L < 5.6:
            continue
        half_span = 0.5 * lens[(ei + 1) % 4]
        if half_span < 3.4:
            continue
        slope = b.roof_h / max(0.5, half_span)
        if slope < 0.18:
            continue
        sf = min(1.15, max(0.55, half_span * 0.26))
        yf = y_e + sf * slope
        h_wall = min(height, max(0.62, b.roof_h * 0.34))
        y1 = yf + h_wall
        ridge_top = y_e + b.roof_h
        if y1 + 0.35 > ridge_top:
            y1 = ridge_top - 0.45
            h_wall = y1 - yf
            if h_wall < 0.55:
                continue
        gh = min(0.46, width * 0.34, max(0.20, ridge_top - (y1 + 0.12)))
        s_back = min(half_span - 0.12, sf + (h_wall + gh + 0.10) / max(0.18, slope))
        if s_back <= sf + 0.55:
            continue
        # Candidate u centers (avoid roof corners on hip roofs)
        if n_per_slope <= 1:
            u_fracs = [0.50]
        elif n_per_slope == 2:
            u_fracs = [0.32, 0.68]
        else:
            u_fracs = [0.23, 0.50, 0.77]
        u_margin = min(L * 0.20, 2.6) if b.roof == "hip" else 1.4
        for uf in u_fracs:
            if added >= max_dormers:
                break
            uc = L * uf
            if uc - width * 0.5 < u_margin or uc + width * 0.5 > L - u_margin:
                continue
            # Avoid duplicate on same side from previous calls
            u0, u1 = uc - width * 0.5, uc + width * 0.5
            y0 = yf - 0.55
            # Front wall & gable triangle
            emit_panel(scene, fr, u0, u1, y0, y1, -sf, wall_mat)
            emit_face_tri(scene, fr, [(u0, y1), (u1, y1), (uc, y1 + gh)], -sf, wall_mat)
            # Front window
            ww = min(0.86, width - 0.36)
            wh = max(0.55, min(0.88, y1 - yf - 0.12))
            wy0 = yf + 0.06
            emit_panel(scene, fr, uc - ww * 0.5 - 0.08, uc + ww * 0.5 + 0.08, wy0 - 0.06, wy0 + wh + 0.06, -sf + 0.025, frame_mat)
            emit_panel(scene, fr, uc - ww * 0.5, uc + ww * 0.5, wy0, wy0 + wh, -sf + 0.048, "THA7WindowAtlasDE", uv_rect=GLASS_UV)
            # Side cheeks from front to back (top at y1, buried at back under main roof)
            ux, uz = fr["ux"], fr["uz"]
            nx, nz = fr["nx"], fr["nz"]
            p0x, p0z = fr["p0"]
            for uu, sgn in ((u0, -1.0), (u1, 1.0)):
                a = scene.to_local(p0x + ux * uu + nx * (-sf), y0, p0z + uz * uu + nz * (-sf))
                b_ = scene.to_local(p0x + ux * uu + nx * (-s_back), y0, p0z + uz * uu + nz * (-s_back))
                c = scene.to_local(p0x + ux * uu + nx * (-s_back), y1, p0z + uz * uu + nz * (-s_back))
                d_ = scene.to_local(p0x + ux * uu + nx * (-sf), y1, p0z + uz * uu + nz * (-sf))
                emit_quad_local_oriented(scene, a, b_, c, d_, ux * sgn, -uz * sgn, wall_mat)
            # Mini gable roof slopes (ridge horizontal along inward direction until buried in main roof)
            yr = y1 + gh
            d_front = -sf + 0.10
            d_back = -s_back + 0.05
            for uu_e, uu_r in ((u0 - 0.10, uc), (u1 + 0.10, uc)):
                wp0 = (p0x + ux * uu_e + nx * d_front, y1 - 0.04, p0z + uz * uu_e + nz * d_front)
                wp1 = (p0x + ux * uu_e + nx * d_back, y1 - 0.04 + gh * 0.0, p0z + uz * uu_e + nz * d_back)
                wp2 = (p0x + ux * uu_r + nx * d_back, yr, p0z + uz * uu_r + nz * d_back)
                wp3 = (p0x + ux * uu_r + nx * d_front, yr, p0z + uz * uu_r + nz * d_front)
                lp = [scene.to_local(*w) for w in (wp0, wp1, wp2, wp3)]
                scene.mesh.add_quad_auto_uv(lp[0], lp[1], lp[2], lp[3], roof_mat, force_up=True)
            added += 1
    return added


def add_balcony_stack_safe(scene, b, ei, u_centers, floors, width=2.25, depth=0.95,
                           slab_mat="ConcreteLightDE", rail_mat="TimberDarkDE", frame_mat="WhiteFrameDE"):
    """Balcony slabs + timber privacy railing + French door panels; auto-shrinks to Juliet if over asphalt."""
    fr = b.faces[str(ei)]
    L = fr["L"]
    added = 0
    for uc in u_centers:
        if uc - width * 0.5 < 0.55 or uc + width * 0.5 > L - 0.55:
            continue
        u0, u1 = uc - width * 0.5, uc + width * 0.5
        # Asphalt safety check for protruding slab
        safe_d = depth
        for uu in (u0 - 0.08, u1 + 0.08):
            px = fr["p0"][0] + fr["ux"] * uu + fr["nx"] * depth
            pz = fr["p0"][1] + fr["uz"] * uu + fr["nz"] * depth
            if scene.is_asphalt(px, pz):
                safe_d = 0.35
        for fl in floors:
            if fl < 0 or fl >= b.floors:
                continue
            y = b.plinth_top_y + fl * b.floor_h
            if y + 2.35 > b.eave_y - 0.10:
                continue
            # Slab
            emit_face_box(scene, fr, u0 - 0.08, u1 + 0.08, y - 0.09, y + 0.05, 0.0, safe_d, slab_mat)
            # Front railing panel & handrail
            emit_panel(scene, fr, u0, u1, y + 0.05, y + 0.96, safe_d, rail_mat)
            emit_face_box(scene, fr, u0 - 0.04, u1 + 0.04, y + 0.94, y + 1.02, safe_d - 0.05, safe_d + 0.025,
                          "DarkMetalFrameDE" if rail_mat == "TimberDarkDE" else rail_mat)
            # Side rails
            ux, uz = fr["ux"], fr["uz"]
            nx, nz = fr["nx"], fr["nz"]
            p0x, p0z = fr["p0"]
            for uu, sgn in ((u0, -1.0), (u1, 1.0)):
                a = scene.to_local(p0x + ux * uu + nx * 0.04, y + 0.05, p0z + uz * uu + nz * 0.04)
                b_ = scene.to_local(p0x + ux * uu + nx * safe_d, y + 0.05, p0z + uz * uu + nz * safe_d)
                c = scene.to_local(p0x + ux * uu + nx * safe_d, y + 0.96, p0z + uz * uu + nz * safe_d)
                d_ = scene.to_local(p0x + ux * uu + nx * 0.04, y + 0.96, p0z + uz * uu + nz * 0.04)
                emit_quad_local_oriented(scene, a, b_, c, d_, ux * sgn, -uz * sgn, rail_mat)
            # Full-height French balcony door
            emit_panel(scene, fr, uc - 0.56, uc + 0.56, y + 0.07, y + 2.26, 0.032, frame_mat)
            emit_panel(scene, fr, uc - 0.47, uc + 0.47, y + 0.15, y + 2.17, 0.052, "THA7WindowAtlasDE", uv_rect=GLASS_UV)
            added += 1
    return added


def add_villa_facade_variation(scene, b, fp, idx, roof, roof_mat, wall_mat, area_r, rlev, fmat):
    """Cycle 5: German hillside villa gable-end half-timbering, attic louver window & bargeboard trim."""
    if roof not in ("gable", "hip") or area_r < 64.0:
        return 0
    lens = [math.hypot(fp[(i + 1) % 4][0] - fp[i][0], fp[(i + 1) % 4][1] - fp[i][1]) for i in range(4)]
    added = 0
    if roof == "gable" and b.roof_h >= 1.4 and idx % 3 != 2:
        # gable-end faces are the two shorter faces of the rectangle
        gable_eis = [ei for ei in range(4) if lens[ei] <= lens[(ei + 1) % 4] and lens[ei] <= lens[(ei + 3) % 4]]
        if not gable_eis:
            gable_eis = [min(range(4), key=lambda i: lens[i])]
        tim = "TimberDarkDE" if idx % 2 == 0 else "TimberOakDE"
        for ei in gable_eis:
            fr = b.faces[str(ei)]
            L = fr["L"]
            if L < 4.2:
                continue
            ye = b.eave_y
            rh = b.roof_h
            # horizontal tie beam + sloping collar beam (approximated by 3 stepped collar blocks)
            # Cycle 7: proud beam depth 0.13-0.20 m (was 0.055 m, hidden by roof plane in perspective)
            emit_face_box(scene, fr, 0.08, L - 0.08, ye + 0.14, ye + 0.38, 0.0, 0.16, tim)
            # king post + two intermediate studs up to the gable slope
            for uf, wdt in ((0.50, 0.17), (0.26, 0.13), (0.74, 0.13)):
                uc = L * uf
                h_max = rh * (1.0 - abs(2.0 * uf - 1.0)) - 0.10
                if h_max > 0.45:
                    emit_face_box(scene, fr, uc - wdt * 0.5, uc + wdt * 0.5, ye + 0.38, ye + 0.14 + h_max,
                                  0.0, 0.145, tim)
            # collar beam midway up the gable triangle
            yc = ye + 0.38 + max(0.34, rh * 0.34)
            half_w = L * 0.5 * (1.0 - (yc - ye) / max(0.1, rh)) - 0.16
            if half_w > 0.7:
                uc = L * 0.5
                emit_face_box(scene, fr, uc - half_w, uc + half_w, yc - 0.10, yc + 0.10, 0.0, 0.14, tim)
            # small attic ventilation window / round louver in gable center
            if rh >= 1.7 and not (idx % 4 == 3):
                emit_window(scene, fr, L * 0.5, ye + 0.52, 0.58, 0.58, fmat, shutters=False, sill=True, d0=0.125)
                added += 1
    elif roof == "hip" and idx % 5 == 0 and rlev >= 1 and b.roof_h >= 1.6:
        # hip-roof ridge finial + small ridge vent box
        e0 = b.faces["0"]
        L = e0["L"]
        # place small cupola/ridge vent at center of ridge height (approx eave+roof_h-0.5)
        cx_, cz_ = poly_centroid(fp)
        y_r = b.eave_y + b.roof_h - 0.55
        if L >= 6.0:
            add_world_box(scene, cx_ - 0.45, y_r, cz_ - 0.45, cx_ + 0.45, y_r + 0.95, cz_ + 0.45, "TimberDarkDE")
            add_world_box(scene, cx_ - 0.60, y_r + 0.95, cz_ - 0.60, cx_ + 0.60, y_r + 1.08, cz_ + 0.60, roof_mat)
            added += 1
    return added


def add_quoins(scene, b, fp, mat="ConcreteLightDE", width=0.40):
    for ei in range(4):
        fr = b.faces[str(ei)]
        L = fr["L"]
        if L < 3.5:
            continue
        emit_panel(scene, fr, 0.0, width, b.plinth_top_y, b.eave_y, 0.034, mat)
        emit_panel(scene, fr, L - width, L, b.plinth_top_y, b.eave_y, 0.034, mat)


def add_entrance_canopy(scene, b, ei, uc, width=3.2, depth=1.35, y_drop=0.0, mat="plinth_dark_de",
                        fascia_mat="ConcreteLightDE", with_posts=True):
    fr = b.faces[str(ei)]
    L = fr["L"]
    if uc - width * 0.5 < 0.2 or uc + width * 0.5 > L - 0.2:
        uc = max(width * 0.5 + 0.2, min(L - width * 0.5 - 0.2, uc))
    y_top = b.plinth_top_y + 2.75 + y_drop
    # Check if outer edge crosses asphalt; shrink depth if so
    safe_depth = depth
    for uu in (uc - width * 0.5, uc + width * 0.5):
        px = fr["p0"][0] + fr["ux"] * uu + fr["nx"] * depth
        pz = fr["p0"][1] + fr["uz"] * uu + fr["nz"] * depth
        if scene.is_asphalt(px, pz):
            safe_depth = min(safe_depth, 0.45)
    emit_face_box(scene, fr, uc - width * 0.5, uc + width * 0.5, y_top - 0.16, y_top, 0.0, safe_depth, mat)
    emit_panel(scene, fr, uc - width * 0.52, uc + width * 0.52, y_top - 0.02, y_top + 0.16, safe_depth + 0.02, fascia_mat)
    # Back fascia
    emit_panel(scene, fr, uc - width * 0.52, uc + width * 0.52, y_top - 0.18, y_top + 0.14, safe_depth + 0.025, fascia_mat)
    if with_posts and safe_depth > 0.7:
        for uu in (uc - width * 0.42, uc + width * 0.42):
            wx = fr["p0"][0] + fr["ux"] * uu + fr["nx"] * (safe_depth - 0.16)
            wz = fr["p0"][1] + fr["uz"] * uu + fr["nz"] * (safe_depth - 0.16)
            if scene.is_asphalt(wx, wz):
                continue
            gy = float(footprint_min_ground_y(scene.fsb, wx, wz, footprint_r=0.35))
            add_world_cyl(scene, wx, wz, gy - 0.35, y_top - 0.12, 0.065, "DarkMetalFrameDE", segs=8, cap_top=False)


def add_chimney(scene, b, fp, idx, main_ei=None, cap=True):
    e_i = int(main_ei or 0)
    if b.roof == "flat":
        return
    edge_len = math.hypot(fp[(e_i + 1) % 4][0] - fp[e_i][0], fp[(e_i + 1) % 4][1] - fp[e_i][1]) or 6.0
    mx = 0.5 * (fp[e_i][0] + fp[(e_i + 1) % 4][0])
    mz = 0.5 * (fp[e_i][1] + fp[(e_i + 1) % 4][1])
    ux, uz = (fp[(e_i + 1) % 4][0] - fp[e_i][0]) / edge_len, (fp[(e_i + 1) % 4][1] - fp[e_i][1]) / edge_len
    if b.roof == "hip":
        # Stay within the hip ridge core
        short_len = min(edge_len, b.faces[str((e_i + 1) % 4)]["L"])
        off = (0.12 if idx % 2 else -0.10) * short_len
        tx, tz = mx + ux * off, mz + uz * off
    else:
        off = (0.24 if idx % 2 else -0.22) * edge_len * 0.5
        tx, tz = mx + ux * off, mz + uz * off
    # For gable roof where edge e_i is a gable end (not parallel to ridge), place at center ridge instead
    if b.roof == "gable":
        l_adj = b.faces[str((e_i + 1) % 4)]["L"]
        if edge_len < l_adj:
            # e_i is a short gable end; ridge runs parallel to adjacent edge -> place on center line
            e_long = (e_i + 1) % 4
            ml = 0.5 * (fp[e_long][0] + fp[(e_long + 1) % 4][0])
            mlz = 0.5 * (fp[e_long][1] + fp[(e_long + 1) % 4][1])
            uxl = (fp[(e_long + 1) % 4][0] - fp[e_long][0]) / max(1.0, l_adj)
            uzl = (fp[(e_long + 1) % 4][1] - fp[e_long][1]) / max(1.0, l_adj)
            off2 = (0.22 if idx % 2 else -0.18) * l_adj
            tx, tz = ml + uxl * off2, mlz + uzl * off2
    y_ridge = b.eave_y + b.roof_h
    y_ch0 = y_ridge - (1.25 if b.roof == "gable" else 1.05)
    mat = "brick_red_de" if idx % 2 == 0 else "ConcreteLightDE"
    add_world_box(scene, tx - 0.30, y_ch0, tz - 0.30, tx + 0.30, y_ridge + 0.85, tz + 0.30, mat)
    if cap:
        add_world_box(scene, tx - 0.38, y_ridge + 0.85, tz - 0.38, tx + 0.38, y_ridge + 0.98, tz + 0.38, "ConcreteLightDE")


def add_hvac(scene, b, fp, idx):
    xs = [p[0] for p in fp]
    zs = [p[1] for p in fp]
    ccx, ccz = poly_centroid(fp)
    bw = min(1.3, max(0.5, (max(xs) - min(xs)) * 0.16))
    bd = min(1.0, max(0.5, (max(zs) - min(zs)) * 0.16))
    y_deck = b.eave_y + 0.18
    add_world_box(scene, ccx - bw, y_deck, ccz - bd, ccx + bw, y_deck + 0.85, ccz + bd, "ConcreteLightDE")
    if idx % 3 == 0:
        add_world_box(scene, ccx + bw + 0.4, y_deck, ccz - bd * 0.8,
                      ccx + 2 * bw + 0.4, y_deck + 0.55, ccz + bd * 0.8, "GalvSteelDE")


# ---------------------------------------------------------------------------
# Building helpers
# ---------------------------------------------------------------------------

def choose_wall(idx, bld):
    bc = str(bld.get("building_colour") or "").lower()
    bm = str(bld.get("building_material") or "").lower()
    if "timber" in bm or "wood" in bm or "holz" in bm:
        return "TimberCladDE" if idx % 2 == 0 else "plaster_warm_de"
    if "white" in bc or "weiss" in bc:
        return "PlasterWhiteDE"
    if "yellow" in bc or "gelb" in bc:
        return "PlasterOchreDE"
    if "red" in bc or "rot" in bc or "brown" in bc or "braun" in bc:
        return "PlasterRoseDE" if idx % 3 else "SandstoneDE"
    if "green" in bc or "gruen" in bc:
        return "PlasterSageDE"
    if "grey" in bc or "gray" in bc or "grau" in bc:
        return "PlasterGreyDE" if idx % 2 else "PlasterBlueGreyDE"
    return WALL_MATS[idx % len(WALL_MATS)]


def roof_material(idx, bld, is_flat):
    rc = str(bld.get("roof_colour") or "").lower()
    if is_flat:
        return ROOF_FLAT[idx % len(ROOF_FLAT)]
    if "red" in rc or "orange" in rc or "rot" in rc:
        return "RoofTerracottaDE" if idx % 3 == 1 else "roof_clay_de"
    if "grey" in rc or "gray" in rc or "black" in rc or "schwarz" in rc:
        return "RoofAnthraciteDE" if idx % 2 == 0 else "roof_slate_de"
    return ROOF_PITCHED[idx % len(ROOF_PITCHED)]


def estimate_target_h(bld, btype, area):
    bid = str(bld.get("id", ""))
    if bid.startswith("Building_"):
        return float(bld.get("height_m") or 10.0)
    lv = bld.get("levels")
    if btype in ("civic", "hotel", "commercial", "retail", "fire_station", "kindergarten"):
        h = 10.0
    elif btype in ("apartments", "residential"):
        h = 9.8
    else:
        h = 6.3 if area < 78 else (7.8 if area < 150 else 9.4)
    if lv:
        try:
            h = max(h, 0.65 + float(lv) * 2.95 + 1.8)
        except Exception:
            pass
    return h


def floors_for_roof(target_h, roof, short_span, floor_h, plinth=0.65):
    if roof == "flat":
        fh = float(floor_h) if floor_h else 3.05
        n = int(round((target_h - plinth - 0.55) / fh))
        return max(1, min(8, n)), fh
    if roof == "gable":
        rh = min(3.6, max(1.6, short_span * 0.30))
    else:
        rh = min(3.4, max(1.5, short_span * 0.28))
    fh = float(floor_h) if floor_h else 2.95
    n = int(round((target_h - plinth - rh + 0.20) / fh))
    return max(1, min(5, n)), fh


def emit_windows_on_b(scene, b, fp, max_w, frame_mat, is_apt=False, is_garage=False, min_wh=0.8,
                      reserved=None, shutters=False, shutter_mat="ShutterGreenDE", sill=False,
                      extra_bays=False, skip_ground_eis=None, skip_l1_eis=None):
    wcount = 0
    floors = b.floors
    floor_h = b.floor_h
    if len(fp) < 4:
        return 0
    lens = [math.hypot(fp[(i + 1) % 4][0] - fp[i][0], fp[(i + 1) % 4][1] - fp[i][1]) for i in range(4)]
    main_ei = max(range(4), key=lambda i: lens[i])
    for ei in range(4):
        if wcount >= max_w:
            break
        if lens[ei] < 2.6:
            continue
        fr = b.faces[str(ei)]
        L = fr["L"]
        u_off = min(1.10, L * 0.12) if L >= 4.5 else 0.35
        usable = max(0.8, L - 2.0 * u_off)
        if is_garage:
            nb = 1 if usable > 1.8 else 0
        elif ei == main_ei:
            if extra_bays and usable >= 8.5:
                nb = 3
            elif usable >= 4.8:
                nb = 2
            else:
                nb = 1
        else:
            nb = 2 if (extra_bays and usable >= 8.0) else 1
        ww = min(1.45 if not is_apt else 1.65, (usable / max(1, nb)) * 0.54)
        wh = min(1.55, floor_h - 1.05)
        if ww < 0.65 or wh < min_wh:
            continue
        if is_garage:
            fl_list = range(0, 1)
        elif ei == main_ei:
            fl_list = range(0, floors)
        else:
            fl_list = range(0, floors) if (is_apt or floors <= 1 or wcount + nb <= max_w - 2) else range(0, 1)
        res = (reserved or {}).get(ei, [])
        for fl in fl_list:
            if wcount >= max_w:
                break
            if fl == 0 and skip_ground_eis and ei in skip_ground_eis:
                continue
            if fl == 1 and skip_l1_eis and ei in skip_l1_eis:
                continue
            y_floor = b.plinth_top_y + fl * floor_h
            wy0 = y_floor + 0.86
            if wy0 + wh > b.eave_y - 0.22:
                wy0 = max(y_floor + 0.35, b.eave_y - 0.22 - wh)
            if wy0 < b.plinth_top_y + 0.25:
                continue
            for k in range(nb):
                if wcount >= max_w:
                    break
                uc = u_off + usable * (k + 0.5) / nb
                skip = False
                for ru0, ru1 in res:
                    if uc + ww * 0.5 > ru0 and uc - ww * 0.5 < ru1:
                        skip = True
                        break
                if skip:
                    continue
                emit_window(scene, fr, uc, wy0, ww, wh, frame_mat,
                            shutters=shutters, shutter_mat=shutter_mat, sill=sill)
                wcount += 1
    return wcount


AWNING_PAIRS = {
    "red": ("AwningRedDE", "AwningCreamDE"),
    "green": ("AwningGreenDE", "AwningCreamDE"),
    "blue": ("AwningBlueDE", "AwningCreamDE"),
    "dark": ("ShopFasciaDarkDE", "AwningCreamDE"),
}


def street_facing_ei(scene, b):
    """Pick the building face whose outward normal points most toward the nearest OSM named street."""
    pts = []
    bx, bz = poly_centroid([(float(p[0]), float(p[1])) for p in b.footprint])
    best_d2 = 1e18
    best_pt = None
    for (sx, sz) in OSM_ROAD_PTS:
        dx, dz = sx - bx, sz - bz
        d2 = dx * dx + dz * dz
        if d2 < best_d2:
            best_d2 = d2
            best_pt = (sx, sz)
    if best_pt is None or best_d2 > 55.0 * 55.0:
        return max(range(4), key=lambda i: b.faces[str(i)]["L"])
    vx, vz = best_pt[0] - bx, best_pt[1] - bz
    vl = math.hypot(vx, vz) or 1.0
    vx, vz = vx / vl, vz / vl
    best_ei, best_dot = 0, -9.0
    for ei in range(4):
        fr = b.faces[str(ei)]
        d = fr["nx"] * vx + fr["nz"] * vz
        if d > best_dot:
            best_dot, best_ei = d, ei
    return best_ei


def emit_shopfront(scene, b, ei, sign_text, awning_style=None, ground_h=3.35, margin=None, bold=False, podium=False):
    """Glazed ground-floor retail shopfront: dark kick plinth, recessed reflective glazing with
    dark aluminium mullions/transom, crisp PIL sign fascia and optional striped fabric awning.
    Strictly off-asphalt (awning depth auto-shrinks or is omitted if road is close)."""
    fr = b.faces[str(ei)]
    L = float(fr["L"])
    ub = float(b.plinth_top_y)
    gh = min(float(ground_h), float(b.floor_h) - 0.22)
    if ub + gh > b.eave_y - 0.04:
        gh = float(b.eave_y) - ub - 0.04
    if margin is None:
        margin = 0.42 if podium else min(0.60 if bold else 0.85, max(0.34 if bold else 0.42, L * (0.055 if bold else 0.08)))
    if L < 3.4 or gh < 1.95:
        return False
    u0, u1 = float(margin), L - float(margin)
    if u1 - u0 < 2.2:
        return False
    # kick / stallriser plinth
    emit_face_box(scene, fr, u0 - 0.04, u1 + 0.04, ub - 0.03, ub + 0.44, 0.0, 0.095, "plinth_dark_de")
    # dark frame surround (behind glass edges) + reflective glazing
    gy1 = ub + gh - 0.66
    emit_face_box(scene, fr, u0 - 0.10, u0 + 0.02, ub + 0.42, gy1 + 0.02, 0.0, 0.115, "DarkMetalFrameDE")
    emit_face_box(scene, fr, u1 - 0.02, u1 + 0.10, ub + 0.42, gy1 + 0.02, 0.0, 0.115, "DarkMetalFrameDE")
    emit_panel(scene, fr, u0, u1, ub + 0.44, gy1, 0.072, "THA7WindowAtlasDE", uv_rect=GLASS_UV)
    # vertical aluminium mullions
    n_m = max(2, int(round((u1 - u0) / (1.35 if podium else (1.45 if bold else 1.85)))))
    for k in range(1, n_m):
        um = u0 + (u1 - u0) * k / n_m
        emit_face_box(scene, fr, um - 0.042, um + 0.042, ub + 0.44, gy1, 0.0, 0.105, "DarkMetalFrameDE")
    # transom rail
    yt = ub + min(2.52, gh - 0.86)
    if yt > ub + 1.7:
        emit_face_box(scene, fr, u0, u1, yt - 0.04, yt + 0.04, 0.0, 0.10, "DarkMetalFrameDE")
    # sign fascia band (Cycle 4 bold arterial mode: taller fascia, bigger readable PIL sign, hanging blade sign)
    fy0 = ub + gh - (0.96 if podium else (0.82 if bold else 0.64))
    fy1 = ub + gh - 0.05
    emit_face_box(scene, fr, u0 - 0.12, u1 + 0.12, fy0 - 0.04, fy1 + 0.04, 0.0, 0.105, "ShopFasciaDarkDE")
    sign_key = None
    if sign_text:
        try:
            key = scene.mat_bank.make_shop_sign_tex(str(sign_text)[:24], bg_rgb=(24, 30, 38), fg_rgb=(244, 242, 234))
            sign_key = key
            sw_tot = min((u1 - u0) - 0.24, 9.0 if podium else (7.4 if bold else 5.8))
            sh_tot = min(fy1 - fy0 - 0.06, 0.84 if podium else (0.76 if bold else 0.60))
            if sw_tot > 1.2:
                um = 0.5 * (u0 + u1)
                ym = 0.5 * (fy0 + fy1)
                emit_panel(scene, fr, um - sw_tot * 0.5, um + sw_tot * 0.5, ym - sh_tot * 0.5, ym + sh_tot * 0.5,
                           0.126, key)
        except Exception as e:
            print("  [shop sign err]", e, flush=True)
    if bold and sign_text:
        nx_, nz_ = fr["nx"], fr["nz"]
        ux_, uz_ = fr["ux"], fr["uz"]
        p0x_, p0z_ = fr["p0"]
        ubc = u1 - 0.40
        bx = p0x_ + ux_ * ubc + nx_ * 0.96
        bz = p0z_ + uz_ * ubc + nz_ * 0.96
        if not _covers_asphalt(scene, bx, bz, pad=0.30):
            # bracket arm, hanging double-sided blade plate + blue/white panel
            add_oriented_bar(scene, p0x_ + ux_ * ubc + nx_ * 0.48, ub + gh + 0.32, p0z_ + uz_ * ubc + nz_ * 0.48,
                             math.atan2(nz_, nx_), 0.98, 0.055, 0.055, "DarkMetalFrameDE")
            ang_b = math.atan2(nz_, nx_)
            bs = 1.22 if podium else 1.0
            add_oriented_bar(scene, bx, ub + gh - 0.10, bz, ang_b, 0.86 * bs, 0.060, 0.62 * bs, "ShopFasciaDarkDE")
            add_oriented_bar(scene, bx, ub + gh - 0.10, bz, ang_b, 0.72 * bs, 0.080, 0.46 * bs, "KurhessBlueDE")
            add_oriented_bar(scene, bx, ub + gh - 0.10, bz, ang_b, 0.52 * bs, 0.095, 0.24 * bs, "FireBayWhiteDE")
    # striped fabric awning (Cycle 4 bold mode: deeper drop awning)
    if awning_style:
        m1, m2 = AWNING_PAIRS.get(awning_style, AWNING_PAIRS["red"])
        a0, a1 = u0 + 0.06, u1 - 0.06
        ya = fy0 - 0.05
        aw_h = 0.46 if podium else (0.42 if bold else 0.34)
        depth = 1.34 if podium else (1.22 if bold else 0.92)
        while depth >= 0.42:
            safe = True
            for uu in (a0, 0.5 * (a0 + a1), a1):
                for frac in (0.55, 1.0):
                    px = fr["p0"][0] + fr["ux"] * uu + fr["nx"] * (0.09 + depth * frac)
                    pz = fr["p0"][1] + fr["uz"] * uu + fr["nz"] * (0.09 + depth * frac)
                    if scene.is_asphalt(px, pz) or _covers_asphalt(scene, px, pz, pad=0.04):
                        safe = False
                        break
                if not safe:
                    break
            if safe:
                break
            depth -= 0.14
        if depth >= 0.42:
            yb = ya - aw_h
            d_top, d_out = 0.085, 0.085 + depth
            nx, nz = fr["nx"], fr["nz"]
            ux, uz = fr["ux"], fr["uz"]
            p0x, p0z = fr["p0"]

            def W(u, y, d):
                return scene.to_local(p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

            ns = max(4, min(12, int(round((a1 - a0) / 0.50))))
            for k in range(ns):
                ua = a0 + (a1 - a0) * k / ns
                ub_ = a0 + (a1 - a0) * (k + 1) / ns
                mat = m1 if (k % 2 == 0) else m2
                # sloped top
                scene.mesh.add_quad_auto_uv(W(ua, ya, d_top), W(ub_, ya, d_top),
                                            W(ub_, yb, d_out), W(ua, yb, d_out), mat, force_up=True)
                # underside
                emit_quad_local_oriented(scene, W(ua, ya, d_top), W(ub_, ya, d_top),
                                         W(ub_, yb, d_out), W(ua, yb, d_out), 0.0, -1.0, mat)
                # front valance
                emit_quad_local_oriented(scene, W(ua, yb, d_out), W(ub_, yb, d_out),
                                         W(ub_, yb - 0.15, d_out), W(ua, yb - 0.15, d_out),
                                         nx, -nz, mat)
    # Cycle 4: arterial retail street furniture (heavy hazard bollards + concrete planter)
    if bold:
        nx, nz = fr["nx"], fr["nz"]
        ux, uz = fr["ux"], fr["uz"]
        p0x, p0z = fr["p0"]
        for ub_ in (u0 + 0.42, u1 - 0.42):
            px = p0x + ux * ub_ + nx * 0.98
            pz = p0z + uz * ub_ + nz * 0.98
            if _covers_asphalt(scene, px, pz, pad=0.38) or scene.is_asphalt(px, pz):
                continue
            gs_b = [gnd(scene, px + ox, pz + oz) for ox, oz in ((0, 0), (0.2, 0), (-0.2, 0), (0, 0.2), (0, -0.2))]
            if max(gs_b) - min(gs_b) > 0.20:
                continue
            gy = min(gs_b)
            add_world_cyl(scene, px, pz, gy - 0.32, gy + 0.88, 0.075, "DarkMetalFrameDE", segs=7, cap_top=True)
            add_world_cyl(scene, px, pz, gy + 0.72, gy + 0.80, 0.088, "TrainingYellowFrameDE", segs=7, cap_top=True)
        um_ = 0.5 * (u0 + u1)
        px = p0x + ux * um_ + nx * 1.95
        pz = p0z + uz * um_ + nz * 1.95
        if not _covers_asphalt(scene, px, pz, pad=0.85) and not scene.is_asphalt(px, pz):
            gs = [gnd(scene, px + ox, pz + oz) for ox, oz in ((0, 0), (0.6, 0), (-0.6, 0), (0, 0.6), (0, -0.6))]
            if max(gs) - min(gs) < 0.22:
                gy = min(gs)
                add_world_box(scene, px - 0.44, gy - 0.25, pz - 0.44, px + 0.44, gy + 0.50, pz + 0.44, "ConcreteLightDE")
                add_world_box(scene, px - 0.36, gy + 0.50, pz - 0.36, px + 0.36, gy + 0.68, pz + 0.36, "ConcreteLightDE")
                add_world_box(scene, px - 0.31, gy + 0.68, pz - 0.31, px + 0.31, gy + 0.94, pz + 0.31, "PlasterSageDE")
    # ---- Cycle 5: true two-storey retail podium articulation ----
    if podium:
        # projecting concrete cornice over shopfront line + podium-end pilasters
        emit_face_box(scene, fr, u0 - 0.16, u1 + 0.16, ub + gh - 0.02, ub + gh + 0.15, 0.0, 0.25, "ConcreteLightDE")
        yp0 = ub + gh + 0.15
        yp1 = min(yp0 + 2.50, b.eave_y - 0.25)
        if yp1 - yp0 >= 1.20:
            # mezzanine glazing ribbon with dark surround, mullions, sill & transom
            emit_face_box(scene, fr, u0 - 0.09, u1 + 0.09, yp0 + 0.24, yp1 - 0.08, 0.0, 0.045, "ShopFasciaDarkDE")
            emit_panel(scene, fr, u0, u1, yp0 + 0.44, yp1 - 0.24, 0.070, "THA7WindowAtlasDE", uv_rect=GLASS_UV)
            nm2 = max(2, int(round((u1 - u0) / 1.42)))
            for k in range(1, nm2):
                um2 = u0 + (u1 - u0) * k / nm2
                emit_face_box(scene, fr, um2 - 0.042, um2 + 0.042, yp0 + 0.40, yp1 - 0.18, 0.0, 0.102, "DarkMetalFrameDE")
            emit_panel(scene, fr, u0 - 0.05, u1 + 0.05, yp0 + 0.24, yp0 + 0.44, 0.118, "ConcreteLightDE")
            emit_face_box(scene, fr, u0, u1, yp1 - 0.28, yp1 - 0.20, 0.0, 0.096, "DarkMetalFrameDE")
            # second-storey podium fascia band + brand sign
            emit_face_box(scene, fr, u0 - 0.14, u1 + 0.14, yp1 - 0.08, yp1 + 0.34, 0.0, 0.135, "ShopFasciaDarkDE")
            if sign_key:
                sw2 = min((u1 - u0) - 0.20, 9.2)
                if sw2 > 1.6:
                    um2 = 0.5 * (u0 + u1)
                    ym2 = yp1 + 0.14
                    emit_panel(scene, fr, um2 - sw2 * 0.5 - 0.06, um2 + sw2 * 0.5 + 0.06, ym2 - 0.24, ym2 + 0.24, 0.158, "ShopFasciaDarkDE")
                    emit_panel(scene, fr, um2 - sw2 * 0.5, um2 + sw2 * 0.5, ym2 - 0.18, ym2 + 0.18, 0.185, sign_key)
        # podium-end masonry pilasters
        for (up0, up1) in ((0.02, 0.36), (L - 0.36, L - 0.02)):
            emit_face_box(scene, fr, up0, up1, ub - 0.06, max(yp1 + 0.26, ub + gh + 0.22), 0.0, 0.155, "ConcreteLightDE")
        # rooftop retail sign frame on flat-roof podiums (visible in panorama views)
        if sign_key and b.roof == "flat" and L >= 8.0 and (b.eave_y - yp1) >= 0.9:
            s0 = max(u0 + 0.6, 0.9)
            s1 = min(u1 - 0.6, L - 0.9)
            if s1 - s0 >= 3.2:
                ys = b.eave_y + 1.52
                emit_face_box(scene, fr, s0 - 0.10, s1 + 0.10, ys - 0.66, ys + 0.66, 0.02, 0.13, "ShopFasciaDarkDE")
                sw3 = min((s1 - s0) - 0.16, 8.4)
                um3 = 0.5 * (s0 + s1)
                # Cycle 7: larger, brighter rooftop panel + white frame lip so it reads at panorama distance
                emit_panel(scene, fr, um3 - sw3 * 0.5 - 0.08, um3 + sw3 * 0.5 + 0.08, ys - 0.56, ys + 0.56, 0.125, "FireBayWhiteDE")
                emit_panel(scene, fr, um3 - sw3 * 0.5, um3 + sw3 * 0.5, ys - 0.48, ys + 0.48, 0.165, sign_key)
                for us in (s0 + 0.25, s1 - 0.25):
                    emit_face_box(scene, fr, us - 0.08, us + 0.08, b.eave_y - 0.35, ys + 0.60, 0.03, 0.13, "DarkMetalFrameDE")
                # small floodlight bar under sign
                emit_face_box(scene, fr, um3 - min(1.8, sw3 * 0.3), um3 + min(1.8, sw3 * 0.3), ys - 0.86, ys - 0.78, 0.05, 0.24, "DarkMetalFrameDE")
    return True


def add_bay_window(scene, b, ei, uc, floors=(1, 2), width=1.62, depth=0.62,
                   wall_mat="plaster_cream_de", frame_mat="WhiteFrameDE",
                   cap_mat="ConcreteLightDE"):
    """Protruding 3-sided German Erker bay window across upper floors (off-asphalt guarded)."""
    fr = b.faces[str(ei)]
    L = float(fr["L"])
    if uc - width * 0.5 < 0.60 or uc + width * 0.5 > L - 0.60:
        return 0
    u0, u1 = uc - width * 0.5, uc + width * 0.5
    # asphalt guard for protruding bay
    for uu in (u0, uc, u1):
        px = fr["p0"][0] + fr["ux"] * uu + fr["nx"] * (depth + 0.06)
        pz = fr["p0"][1] + fr["uz"] * uu + fr["nz"] * (depth + 0.06)
        if scene.is_asphalt(px, pz) or _covers_asphalt(scene, px, pz, pad=0.02):
            return 0
    added = 0
    fls = [f for f in floors if 1 <= f < b.floors]
    if not fls:
        return 0
    for fl in fls:
        y0 = b.plinth_top_y + fl * b.floor_h
        y1 = min(y0 + b.floor_h - 0.10, b.eave_y - 0.06)
        if y1 - y0 < 1.55:
            continue
        # projecting box (front + 2 sides + top/bottom)
        emit_face_box(scene, fr, u0, u1, y0, y1, 0.0, depth, wall_mat)
        # base corbel & top slab
        emit_face_box(scene, fr, u0 - 0.05, u1 + 0.05, y0 - 0.12, y0 + 0.02, 0.0, depth + 0.05, cap_mat)
        emit_face_box(scene, fr, u0 - 0.08, u1 + 0.08, y1, y1 + 0.11, 0.0, depth + 0.09, cap_mat)
        # front window with frame + glass
        ww = min(width - 0.52, 1.06)
        wh = min(1.38, max(0.85, (y1 - y0) - 0.78))
        wy0 = y0 + max(0.42, ((y1 - y0) - wh) * 0.52)
        emit_panel(scene, fr, uc - ww * 0.5 - 0.08, uc + ww * 0.5 + 0.08, wy0 - 0.06, wy0 + wh + 0.06,
                   depth + 0.018, frame_mat)
        emit_panel(scene, fr, uc - ww * 0.5, uc + ww * 0.5, wy0, wy0 + wh, depth + 0.040,
                   "THA7WindowAtlasDE", uv_rect=GLASS_UV)
        emit_panel(scene, fr, uc - ww * 0.5 - 0.12, uc + ww * 0.5 + 0.12, wy0 - 0.10, wy0 - 0.05,
                   depth + 0.045, cap_mat)
        added += 1
    return added


def build_special_building(scene, bld, idx, key, stats, occupied, depth=2, roof_mode=None,
                           wall_mat=None, roof_mat_choice=None, target_h=None, floor_h=None,
                           max_w_per_rect=12, is_apt=False, name_prefix=None, use_hull=False,
                           hero=True, pad=0.75, max_rects=8, details=None):
    raw = bld.get("hull_world") if use_hull else (bld.get("polygon_world") or bld.get("hull_world") or [])
    if len(raw) < 3:
        stats["skipped"] += 1
        return None
    poly = clean_poly(raw)
    if len(poly) < 3:
        stats["skipped"] += 1
        return None
    rects = []
    if len(poly) > 4 and depth > 0:
        rects = decompose_poly(poly, max_depth=depth, stop_cov=0.90, min_box=65.0)
    if not rects:
        obc, oa, _ = min_area_obb(poly)
        rects = [obc] if obc else []
    if not rects:
        stats["skipped"] += 1
        return None
    rects = [r for r in rects if abs(poly_signed_area(r)) >= 18.0]
    rects.sort(key=lambda r: -abs(poly_signed_area(r)))
    rects = rects[:max_rects]
    if not rects:
        stats["skipped"] += 1
        return None
    btype = str(bld.get("building_type") or "house").lower()
    area = float(bld.get("area_m2") or 0.0)
    th = float(target_h) if target_h else estimate_target_h(bld, btype, area)
    nm = str(bld.get("name") or "")
    pref = name_prefix or f"{key}_{idx:03d}"
    details = details or {}
    podium_b = bool(details.get("podium")) or (str(bld.get("id", "")) in PODIUM_SHOP_IDS)
    last_b = None
    built_any = False
    n_rects_ok = 0
    for ri, rect in enumerate(rects):
        fp = safe_footprint(scene, ensure_ccw(rect), min_area=18.0, pad=pad)
        if fp is None:
            stats["skip_rects"] = stats.get("skip_rects", 0) + 1
            continue
        if len(fp) > 4:
            obc, oa, _ = min_area_obb(fp)
            if obc and len(obc) == 4 and abs(poly_signed_area(obc)) >= 18.0:
                fp = ensure_ccw(obc)
            else:
                stats["skip_rects"] = stats.get("skip_rects", 0) + 1
                continue
        rm = roof_mode or ("hip" if len(rects) > 1 else "gable")
        wm = wall_mat or choose_wall(idx + ri, bld)
        if podium_b and not hero:
            rm = "flat"
            th = max(th, 8.8)
        rmat = roof_mat_choice or roof_material(idx + ri, bld, rm == "flat")
        lens = [math.hypot(fp[(i + 1) % 4][0] - fp[i][0], fp[(i + 1) % 4][1] - fp[i][1]) for i in range(4)]
        short_span = min(lens[0], lens[1])
        fh0 = floor_h or (3.30 if (rm == "flat" and podium_b) else (3.05 if rm == "flat" else 2.95))
        fl, fh = floors_for_roof(th, rm, short_span, fh0)
        if "Pleite" in nm:
            rm = "hip"
            fl, fh = 1, 2.25
        try:
            b = scene.add_building(fp, floors=fl, floor_h=fh, roof=rm, roof_mat=rmat,
                                   wall_mat=wm, plinth_h=0.65, mask=False, collider=True,
                                   name=f"{pref}_{ri}")
            b.flush_faces()
        except Exception as e:
            stats["errors"].append(f"sp{idx}:{e}")
            continue
        xs = [p[0] for p in fp]
        zs = [p[1] for p in fp]
        occupied.append((min(xs), max(xs), min(zs), max(zs)))
        fmat = "WhiteFrameDE" if (idx + ri) % 3 != 0 else "DarkMetalFrameDE"
        main_ei = max(range(4), key=lambda i: lens[i])

        # Optional balconies reserved intervals
        reserved = {i: [] for i in range(4)}
        balc_specs = []
        if details.get("balconies"):
            bfloors = list(range(0, min(fl, 4)))
            if fl >= 2:
                bfloors = list(range(1, min(fl, 4))) if details.get("skip_ground_balcony", True) else list(range(0, min(fl, 4)))
            if bfloors:
                # Choose balcony bays along the longest face
                Lm = b.faces[str(main_ei)]["L"]
                if Lm >= 7.0:
                    fracs = [0.33, 0.67] if Lm >= 13.0 else [0.5]
                    for uf in fracs:
                        uc = max(1.6, min(Lm - 1.6, Lm * uf))
                        reserved[main_ei].append((uc - 1.25, uc + 1.25))
                        balc_specs.append((main_ei, uc, bfloors))
        # Entrance door reserved
        ent_ei = details.get("entrance_ei", main_ei)
        ent_uc = details.get("entrance_uc", b.faces[str(ent_ei)]["L"] * 0.5)
        reserved[ent_ei].append((ent_uc - 0.95, ent_uc + 0.95))
        # Optional bespoke shopfront (heroes may pass details["shop"] or use SHOP_SPECS by bld id)
        shop_spec = details.get("shop")
        if shop_spec is None:
            shop_spec = SHOP_SPECS.get(str(bld.get("id")))
        shop_ei = None
        if shop_spec and details.get("shop", True) is not False and ri == 0:
            shop_ei = details.get("shop_ei")
            if shop_ei is None:
                shop_ei = street_facing_ei(scene, b)
            reserved[shop_ei] = []
        # Optional bay window (Erker)
        bay_spec = details.get("bay")
        bay_ei = None
        if bay_spec and ri == 0:
            bay_ei = details.get("bay_ei", main_ei)
            frb = b.faces[str(bay_ei)]
            buc = frb["L"] * float(bay_spec[0])
            reserved[bay_ei].append((buc - 1.15, buc + 1.15))

        wc = emit_windows_on_b(
            scene, b, fp, max_w_per_rect, fmat, is_apt=is_apt, reserved=reserved,
            shutters=bool(details.get("shutters")),
            shutter_mat=details.get("shutter_mat", "ShutterGreenDE"),
            sill=bool(details.get("sills", True)),
            extra_bays=bool(details.get("extra_bays", is_apt)),
            skip_ground_eis={shop_ei} if shop_ei is not None else None,
            skip_l1_eis={shop_ei} if (shop_ei is not None and podium_b) else None,
        )
        # Doors
        if details.get("doors", True) and (shop_ei is None or ent_ei != shop_ei):
            emit_door_on_face(scene, b, ent_ei, ent_uc, w=details.get("door_w", 1.15), h=details.get("door_h", 2.25))
        if shop_spec and shop_ei is not None:
            emit_shopfront(scene, b, shop_ei, shop_spec[0], awning_style=shop_spec[1],
                           ground_h=shop_spec[2] if len(shop_spec) > 2 else 3.35, bold=True, podium=podium_b)
        if bay_spec and bay_ei is not None:
            frb = b.faces[str(bay_ei)]
            bfls = tuple(int(x) for x in (bay_spec[1] if len(bay_spec) > 1 else (1, 2)))
            add_bay_window(scene, b, bay_ei, frb["L"] * float(bay_spec[0]), floors=bfls,
                           depth=float(bay_spec[2]) if len(bay_spec) > 2 else 0.64,
                           wall_mat=wm, frame_mat=fmat,
                           cap_mat=details.get("quoin_mat", "ConcreteLightDE"))
        # Balconies
        for (bei, buc, bfl) in balc_specs:
            add_balcony_stack_safe(scene, b, bei, [buc], bfl, width=details.get("balcony_w", 2.35),
                                   depth=details.get("balcony_d", 1.0),
                                   rail_mat=details.get("rail_mat", "TimberDarkDE"))
        # Entrance canopy
        if details.get("entrance_canopy"):
            add_entrance_canopy(scene, b, ent_ei, ent_uc, width=details.get("canopy_w", 3.4),
                                depth=details.get("canopy_d", 1.45), mat=details.get("canopy_mat", "plinth_dark_de"))
        # Corner quoins
        if details.get("quoins"):
            add_quoins(scene, b, fp, mat=details.get("quoin_mat", "ConcreteLightDE"))
        # Dormers
        nd = int(details.get("dormers", 0))
        if nd > 0 and rm in ("gable", "hip"):
            add_roof_dormers(scene, b, fp, idx + ri, n_per_slope=nd, max_dormers=details.get("max_dormers", 2),
                             wall_mat=(details.get("dormer_wall") or wm), roof_mat=rmat, frame_mat=fmat)
        # Chimneys
        nch = int(details.get("chimneys", 1 if (rm in ("gable", "hip") and abs(poly_signed_area(fp)) >= 105.0 and ri % 2 == 0) else 0))
        for ci in range(nch):
            add_chimney(scene, b, fp, idx + ri + ci * 3, main_ei if ci == 0 else (main_ei + 1) % 4)
        if rm == "flat" and abs(poly_signed_area(fp)) >= 150.0:
            add_hvac(scene, b, fp, idx + ri)
        if (details.get("villa_trim") or podium_b) and rm in ("gable", "hip") and ri == 0:
            add_villa_facade_variation(scene, b, fp, idx, rm, rmat, wm, abs(poly_signed_area(fp)), 2, fmat)

        stats["built"] += 1
        stats["windows"] += wc
        built_any = True
        n_rects_ok += 1
        last_b = b
    if hero and built_any:
        stats["heroes"] += 1
    return last_b


def build_lfs_rects(scene, items, key, stats, occupied, prefix="lfs"):
    """Flat-roofed institutional blocks with glazing strips, brick banding/pilasters, roof plant."""
    for it in items:
        fp0 = rect_local(it["cx"], it["cz"], it["yaw"], it["L"], it["W"])
        fp = safe_footprint(scene, ensure_ccw(fp0), min_area=25.0, pad=it.get("pad", 0.70))
        if fp is None:
            stats["skipped"] += 1
            print(f"  [skip lfs] {it.get('name')} ({it['cx']},{it['cz']})", flush=True)
            continue
        if len(fp) > 4:
            obc, _, _ = min_area_obb(fp)
            if obc and len(obc) == 4:
                fp = ensure_ccw(obc)
        lens = [math.hypot(fp[(i + 1) % 4][0] - fp[i][0], fp[(i + 1) % 4][1] - fp[i][1]) for i in range(4)]
        short_span = min(lens[0], lens[1])
        h = float(it["h"])
        fh0 = float(it.get("floor_h", 3.15))
        fl, fh = floors_for_roof(h, "flat", short_span, fh0, plinth=0.65)
        b = scene.add_building(fp, floors=fl, floor_h=fh, roof="flat",
                               roof_mat=it.get("roof_mat", "roof_slate_de"),
                               wall_mat=it.get("wall", "brick_red_de"),
                               plinth_h=0.65, mask=False, collider=True,
                               name=f"{prefix}_{it.get('name', 'blk')}")
        b.flush_faces()
        xs = [p[0] for p in fp]
        zs = [p[1] for p in fp]
        occupied.append((min(xs), max(xs), min(zs), max(zs)))
        emit_lfs_strips(scene, b, fp, frame_mat=it.get("frame", "WhiteFrameDE"),
                        pitch=it.get("pitch", 5.5), strip_w=it.get("strip_w", 2.1),
                        spandrel_mat=it.get("spandrel"), band_mat=it.get("band_mat", "ConcreteLightDE"),
                        pilaster_mat=it.get("pilaster_mat", "brick_red_de" if it.get("wall", "brick_red_de") != "brick_red_de" else "ConcreteLightDE"),
                        decor=bool(it.get("decor", True)), ribbon=bool(it.get("ribbon", False)))
        if it.get("door"):
            dn = it["door"]
            emit_door(scene, b, dn[0], dn[1], portal_mat=it.get("portal_mat", "ConcreteLightDE"),
                      door_mat=it.get("door_mat", "TimberDarkDE"), pw=it.get("door_w", 2.4),
                      ph=it.get("door_h", 2.6), portal=True, uc_frac=it.get("door_uc", 0.5))
        if it.get("canopy"):
            cn = it["canopy"]
            fr_c = face_by_normal(b, cn[0], cn[1])
            add_entrance_canopy(scene, b, 0 if fr_c is b.faces.get("0") else
                                (2 if fr_c is b.faces.get("2") else (1 if fr_c is b.faces.get("1") else 3)),
                                cn[2] * fr_c["L"], width=cn[3], depth=cn[4],
                                mat=cn[5] if len(cn) > 5 else "plinth_dark_de",
                                fascia_mat=cn[6] if len(cn) > 6 else "ConcreteLightDE")
        y_deck = b.eave_y + 0.48
        for (ox, oz, w, d, hh, mat) in it.get("roof_boxes", []):
            a = math.radians(it["yaw"])
            ca, sa = math.cos(a), math.sin(a)
            px = it["cx"] + ox * ca - oz * sa
            pz = it["cz"] + ox * sa + oz * ca
            add_world_box(scene, px - w * 0.5, y_deck, pz - d * 0.5, px + w * 0.5, y_deck + hh, pz + d * 0.5, mat)
        stats["built"] += 1
        stats["heroes"] += 1
    return True


def build_generic_building(scene, bld, idx, key, rects_area, stats, occupied):
    raw = bld.get("polygon_world") or bld.get("hull_world") or []
    if len(raw) < 3:
        return None
    poly = clean_poly(raw)
    if len(poly) < 3:
        return None
    cx, cz = poly_centroid(poly)
    if not in_rects(cx, cz, rects_area, margin=0.0):
        return None
    btype = str(bld.get("building_type") or "house").lower()
    area = float(bld.get("area_m2") or 0.0)
    is_lod2 = str(bld.get("id", "")).startswith("Building_")
    rng = random.Random(1000 + idx * 37 + (hash(key) & 0xFF))

    podium_bld = str(bld.get("id", "")) in PODIUM_SHOP_IDS
    # Large/complex footprints: multi-wing BSP decomposition
    if len(poly) > 4 and area >= 260.0:
        wm = choose_wall(idx, bld)
        if btype in ("commercial", "retail", "civic", "hotel", "fire_station"):
            rm_mode, rmc = "flat", roof_material(idx, bld, True)
        elif area > 1300.0:
            rm_mode, rmc = "flat", "roof_slate_de"
        else:
            rm_mode = "gable" if (idx % 4 == 0) else "hip"
            rmc = roof_material(idx, bld, False)
        is_apt_l = btype in ("apartments", "residential") or area > 280
        rlim_ = int(RELIEF_CFG.get("limit", 17500))
        rlev_ = int(RELIEF_CFG.get("level", 0))
        lean_ = int(RELIEF_CFG.get("lean", 0))
        det = {
            "shutters": (area < 900 and (idx % 3 != 2 if (rlev_ >= 1 and not lean_) else (idx % 4 == 0 if lean_ else idx % 3 == 0))),
            "shutter_mat": "ShutterGreenDE" if idx % 2 == 0 else "TimberDarkDE",
            "sills": True,
            "doors": True,
            "quoins": (area < 900 and (idx % 4 == 0 if (rlev_ >= 1 and not lean_) else idx % 6 == 0)),
            "dormers": 1 if (rm_mode != "flat" and area >= (420 if lean_ else 300) and scene.mesh.triangle_count() < rlim_) else 0,
            "max_dormers": 1 if lean_ else 2,
            "entrance_canopy": (btype == "hotel" or (rm_mode == "flat" and area >= 450)),
            "balconies": (is_apt_l and area >= 300 and not lean_ and scene.mesh.triangle_count() < rlim_),
            "extra_bays": (not lean_),
            "podium": podium_bld,
        }
        return build_special_building(
            scene, bld, idx, key, stats, occupied,
            depth=(2 if area > 750.0 else 1), roof_mode=rm_mode, wall_mat=wm, roof_mat_choice=rmc,
            max_w_per_rect=(5 if area < 600 else 6) if lean_ else (6 if area < 600 else 8), is_apt=is_apt_l,
            name_prefix=f"{key}_{idx:03d}", hero=False, max_rects=(5 if area > 900.0 else 3),
            details=det,
        )

    if len(poly) > 4:
        obb_c, oa, _ang = min_area_obb(poly)
        fp0 = obb_c if obb_c and len(obb_c) == 4 else poly
    else:
        fp0 = poly
    fp = safe_footprint(scene, fp0, min_area=20.0, pad=0.80)
    if fp is None:
        stats["skipped"] += 1
        return None
    if len(fp) > 4:
        obb_c, oa, _ang = min_area_obb(fp)
        if obb_c and len(obb_c) == 4 and abs(poly_signed_area(obb_c)) >= 20.0:
            fp = ensure_ccw(obb_c)
        else:
            stats["skipped"] += 1
            return None

    levels = bld.get("levels")
    wall_mat = choose_wall(idx, bld)
    is_garage = btype in ("garage", "garages") or (is_lod2 and float(bld.get("height_m") or 6.0) < 4.3 and area < 70.0)
    th = estimate_target_h(bld, btype, area)
    roof_shape = str(bld.get("roof_shape") or "").lower()

    if is_garage:
        floors, floor_h, roof = 1, 2.65, "flat"
        wall_mat = "PlasterGreyDE" if idx % 3 else "concrete_conc"
    elif is_lod2:
        h_tot = float(bld.get("height_m") or 8.0)
        if roof_shape == "flat" or h_tot < 4.6 or (area > 260.0 and h_tot < 6.0):
            roof = "flat"
        elif roof_shape == "gabled":
            roof = "gable"
        elif roof_shape == "hipped":
            roof = "hip"
        else:
            roof = "flat" if (btype == "apartments" and idx % 3 == 0) else ("hip" if idx % 9 == 0 else "gable")
        lens_e = [math.hypot(fp[(i + 1) % 4][0] - fp[i][0], fp[(i + 1) % 4][1] - fp[i][1]) for i in range(4)]
        short_span = min(lens_e[0], lens_e[1])
        floors, floor_h = floors_for_roof(h_tot, roof, short_span, 2.95 if roof != "flat" else 3.05)
    elif btype in ("apartments", "residential"):
        if roof_shape == "flat" or idx % 8 == 0:
            roof = "flat"
        elif roof_shape == "hipped":
            roof = "hip"
        elif roof_shape == "gabled":
            roof = "gable"
        else:
            roof = "hip" if idx % 4 != 0 else "gable"
        lens_e = [math.hypot(fp[(i + 1) % 4][0] - fp[i][0], fp[(i + 1) % 4][1] - fp[i][1]) for i in range(4)]
        short_span = min(lens_e[0], lens_e[1])
        floors, floor_h = floors_for_roof(th, roof, short_span, 2.95)
    elif btype in ("retail", "commercial"):
        roof = "flat"
        lens_e = [math.hypot(fp[(i + 1) % 4][0] - fp[i][0], fp[(i + 1) % 4][1] - fp[i][1]) for i in range(4)]
        floors, floor_h = floors_for_roof(9.8, "flat", min(lens_e[0], lens_e[1]), 3.35)
    else:
        if roof_shape == "flat":
            roof = "flat"
        elif roof_shape == "hipped":
            roof = "hip"
        elif roof_shape == "gabled":
            roof = "gable"
        else:
            roof = "hip" if rng.random() < 0.56 else ("gable" if rng.random() < 0.95 else "flat")
        lens_e = [math.hypot(fp[(i + 1) % 4][0] - fp[i][0], fp[(i + 1) % 4][1] - fp[i][1]) for i in range(4)]
        short_span = min(lens_e[0], lens_e[1])
        floors, floor_h = floors_for_roof(th, roof, short_span, 2.95 if roof != "flat" else 3.05)
        if levels:
            try:
                floors = max(1, min(3, int(float(levels))))
            except Exception:
                pass

    if podium_bld and not is_garage:
        roof = "flat"
        floor_h = 3.30
        th = max(th, 8.8)
        floors = max(2, min(4, int(round((th - 0.70 - 0.45) / floor_h))))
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

    xs = [p[0] for p in fp]
    zs = [p[1] for p in fp]
    occupied.append((min(xs), max(xs), min(zs), max(zs)))
    lens = [math.hypot(fp[(i + 1) % 4][0] - fp[i][0], fp[(i + 1) % 4][1] - fp[i][1]) for i in range(4)]
    main_ei = max(range(4), key=lambda i: lens[i])

    fmat = "WhiteFrameDE" if (idx % 5 in (0, 1, 2)) else "DarkMetalFrameDE"
    is_apt = btype in ("apartments", "residential") or (area > 260.0 and floors >= 3)
    rlim = int(RELIEF_CFG.get("limit", 17500))
    rlev = int(RELIEF_CFG.get("level", 0))
    rlean = int(RELIEF_CFG.get("lean", 0))
    cur_tris = scene.mesh.triangle_count()
    can_extra = (cur_tris < rlim) and (not rlean)
    shop_spec = SHOP_SPECS.get(str(bld.get("id", "")))
    shop_ei = None
    if shop_spec and not is_garage:
        shop_ei = street_facing_ei(scene, b)

    if is_garage:
        wcount = emit_windows_on_b(scene, b, fp, 1, fmat, is_apt=False, is_garage=True, sill=False)
        if lens[main_ei] >= 2.8 and not _covers_asphalt(scene, *poly_centroid(fp), pad=0.8):
            fr_g = b.faces[str(main_ei)]
            emit_garage_door_face(scene, b, main_ei, fr_g["L"] * 0.5, w=min(2.55, fr_g["L"] * 0.72), h=min(2.10, b.floor_h - 0.45))
    else:
        # Determine villa / apartment detail flags with tri budget guard
        reserved = {i: [] for i in range(4)}
        balc_ucs = []
        want_balc = (is_apt or (floors >= 3 and area >= 150)) and (idx % 2 == 0 or (rlev >= 1 and idx % 3 != 2))
        if can_extra and want_balc:
            Lm = b.faces[str(main_ei)]["L"]
            if Lm >= 6.5 and floors >= 2:
                uc_b = Lm * (0.33 if idx % 4 == 0 else 0.67)
                uc_b = max(1.5, min(Lm - 1.5, uc_b))
                reserved[main_ei].append((uc_b - 1.2, uc_b + 1.2))
                balc_ucs = [uc_b]
        # Entrance door on a face (prefer main face)
        ent_uc = b.faces[str(main_ei)]["L"] * (0.25 if idx % 2 else 0.75)
        ent_uc = max(0.85, min(b.faces[str(main_ei)]["L"] - 0.85, ent_uc))
        reserved[main_ei].append((ent_uc - 0.85, ent_uc + 0.85))
        # Protruding bay window (Erker) on a long side/rear face of pitched hillside houses
        bay_ei, bay_uc = None, 0.0
        bay_fls = (1, 2) if floors >= 3 else (1,)
        if can_extra and roof in ("gable", "hip") and not is_apt and area >= 82.0 and floors >= 2 and shop_ei is None:
            bay_mod = 4 if rlev >= 2 else 5
            if idx % bay_mod == 1:
                cand_b = [ei for ei in range(4) if ei != main_ei and ei != shop_ei and b.faces[str(ei)]["L"] >= 5.6]
                if cand_b:
                    bei = cand_b[idx % len(cand_b)]
                    frb = b.faces[str(bei)]
                    buc = frb["L"] * (0.60 if idx % 2 else 0.40)
                    buc = max(1.08, min(frb["L"] - 1.08, buc))
                    bay_ei, bay_uc = bei, buc
                    reserved[bei].append((buc - 1.10, buc + 1.10))

        is_house_villa = (roof in ("gable", "hip") and area >= 72.0 and not is_apt and floors <= 3)
        villa_balc_uc = None
        if (not rlean) and roof in ("gable", "hip") and (not is_apt) and floors >= 2 and area >= 115.0 and idx % 5 == 1 and can_extra:
            Lbal = b.faces[str(main_ei)]["L"]
            if Lbal >= 6.2:
                uc_vb = max(1.55, min(Lbal - 1.55, Lbal * (0.34 if idx % 2 else 0.66)))
                villa_balc_uc = uc_vb
                reserved[main_ei].append((uc_vb - 1.08, uc_vb + 1.08))
        if rlean:
            want_shutters = is_house_villa and (idx % 4 == 0)
        elif rlev >= 2:
            want_shutters = can_extra and is_house_villa
        elif rlev >= 1:
            want_shutters = can_extra and is_house_villa and (idx % 3 != 2)
        else:
            want_shutters = can_extra and is_house_villa and (idx % 5 in (0, 1, 2))
        shutter_mat = "ShutterGreenDE" if (idx % 2 == 0) else ("TimberDarkDE" if idx % 3 else "SlateDarkDE")
        want_sill = (idx % 2 == 0) if rlean else True
        if rlean:
            max_w = 5 if is_apt else (3 if floors <= 1 else 4)
        else:
            max_w = 8 if is_apt else (4 if floors <= 1 else 6)
        wcount = emit_windows_on_b(
            scene, b, fp, max_w, fmat, is_apt=is_apt, reserved=reserved,
            shutters=want_shutters, shutter_mat=shutter_mat, sill=want_sill,
            extra_bays=(is_apt and not rlean), skip_ground_eis={shop_ei} if shop_ei is not None else None,
            skip_l1_eis={shop_ei} if (shop_ei is not None and podium_bld) else None,
        )
        # Entrance door (simple) on main face unless shopfront occupies it
        if b.faces[str(main_ei)]["L"] > 3.5 and shop_ei != main_ei:
            if rlean and idx % 2 == 1:
                fr_d = b.faces[str(main_ei)]
                emit_panel(scene, fr_d, ent_uc - 0.56, ent_uc + 0.56, b.plinth_top_y, b.plinth_top_y + 2.08, 0.045,
                           "TimberDarkDE" if idx % 3 else "DarkMetalFrameDE")
                emit_panel(scene, fr_d, ent_uc - 0.64, ent_uc + 0.64, b.plinth_top_y + 2.08, b.plinth_top_y + 2.17, 0.055,
                           "ConcreteLightDE")
            else:
                emit_door_on_face(scene, b, main_ei, ent_uc, w=1.05, h=2.10,
                                  portal_mat="ConcreteLightDE",
                                  door_mat="TimberDarkDE" if idx % 2 else "DarkMetalFrameDE")
        if shop_spec and shop_ei is not None:
            emit_shopfront(scene, b, shop_ei, shop_spec[0], awning_style=shop_spec[1],
                           ground_h=shop_spec[2] if len(shop_spec) > 2 else 3.35, bold=True, podium=podium_bld)
        if bay_ei is not None:
            wcount += add_bay_window(scene, b, bay_ei, bay_uc, floors=bay_fls, depth=0.62,
                                     wall_mat=wall_mat, frame_mat=fmat, cap_mat="ConcreteLightDE")
        if balc_ucs:
            add_balcony_stack_safe(scene, b, main_ei, balc_ucs, list(range(1, min(floors, 4))),
                                   width=2.15, depth=0.95, rail_mat="TimberDarkDE" if idx % 3 else "DarkMetalFrameDE")
            # count French doors as extra window panels roughly
            wcount += len(balc_ucs) * max(0, min(floors, 4) - 1)

    if roof in ("gable", "hip"):
        area_r = abs(poly_signed_area(fp))
        nch = 0
        if area_r >= 78.0 and (is_garage is False):
            if idx % 2 == 0 or area_r >= 150.0:
                nch = 1
            if area_r >= 190.0 and (idx % 3 == 0 if rlev >= 1 else idx % 4 == 0):
                nch = 2
        for ci in range(nch):
            add_chimney(scene, b, fp, idx + ci * 3, main_ei if ci == 0 else (main_ei + 1) % 4)
        # Dormers on designated pitched villas/houses
        if (not is_garage) and (not rlean) and scene.mesh.triangle_count() < rlim and area_r >= 74.0:
            want_dorm = (idx % 3 != 2) if rlev >= 1 else (idx % 3 == 0 or (is_apt and idx % 4 == 0))
            if want_dorm:
                n_per = 2 if (rlev >= 1 and area_r >= 145.0) else 1
                max_d = 2 if area_r >= 120.0 else 1
                add_roof_dormers(scene, b, fp, idx, n_per_slope=n_per, max_dormers=max_d,
                                 wall_mat=wall_mat, roof_mat=roof_mat, frame_mat=fmat)
        if (not is_garage) and (not rlean) and roof in ("gable", "hip") and area_r >= 140.0 and (idx % (3 if rlev >= 1 else 5) == 0) and scene.mesh.triangle_count() < rlim:
            add_quoins(scene, b, fp, mat="ConcreteLightDE")
        # Cycle 5: hillside villa gable half-timbering / attic window / hip ridge vent
        if (not is_garage) and (not rlean) and area_r >= 68.0 and rlev >= 1 and scene.mesh.triangle_count() < rlim:
            if idx % 4 == 0 or (rlev >= 2 and idx % 7 == 3):
                add_villa_facade_variation(scene, b, fp, idx, roof, roof_mat, wall_mat, area_r, rlev, fmat)
        # Cycle 5: timber villa balcony on larger hillside houses (reserved bay)
        if (not is_garage) and (not rlean) and roof in ("gable", "hip") and (not is_apt) and floors >= 2 and area >= 115.0 and idx % 5 == 1 and can_extra and villa_balc_uc is not None and scene.mesh.triangle_count() < rlim:
            add_balcony_stack_safe(scene, b, main_ei, [villa_balc_uc], [1], width=2.05, depth=0.88,
                                   rail_mat="TimberDarkDE" if idx % 2 else "TimberOakDE")
    elif roof == "flat" and not is_garage:
        if area >= 220.0 and idx % 2 == 0:
            add_hvac(scene, b, fp, idx)

    stats["built"] += 1
    stats["windows"] += wcount
    return b


# ---------------------------------------------------------------------------
# Tram hub (Druseltal loop stop)
# ---------------------------------------------------------------------------

def add_polyline_slab(scene, pts_xz, width, y_offset, thickness, mat, step=2.4,
                      avoid_asphalt=False, pad_asph=0.05):
    if len(pts_xz) < 2:
        return
    samples = []
    for i in range(len(pts_xz) - 1):
        x0, z0 = pts_xz[i]
        x1, z1 = pts_xz[i + 1]
        seglen = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(math.ceil(seglen / step)))
        for k in range(n + (1 if i == len(pts_xz) - 2 else 0)):
            t = k / float(n)
            samples.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    if len(samples) < 2:
        return
    left, right = [], []
    for idxs, (wx, wz) in enumerate(samples):
        i0 = max(0, idxs - 1)
        i1 = min(len(samples) - 1, idxs + 1)
        dx = samples[i1][0] - samples[i0][0]
        dz = samples[i1][1] - samples[i0][1]
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L, dx / L
        hw = width * 0.5
        lx, lz = wx + nx * hw, wz + nz * hw
        rx, rz = wx - nx * hw, wz - nz * hw
        ly = sample_ground_y(scene.fsb, lx, lz) + y_offset
        ry = sample_ground_y(scene.fsb, rx, rz) + y_offset
        left.append((lx, ly, lz))
        right.append((rx, ry, rz))

    def _safe(px, pz):
        if not avoid_asphalt:
            return True
        if is_asphalt(scene.fsb, px, pz):
            return False
        if pad_asph > 0:
            for ox, oz in ((pad_asph, 0), (-pad_asph, 0), (0, pad_asph), (0, -pad_asph)):
                if is_asphalt(scene.fsb, px + ox, pz + oz):
                    return False
        return True

    for i in range(len(samples) - 1):
        if avoid_asphalt:
            if not (_safe(left[i][0], left[i][2]) and _safe(right[i][0], right[i][2]) and
                    _safe(left[i + 1][0], left[i + 1][2]) and _safe(right[i + 1][0], right[i + 1][2])):
                continue
        p0 = scene.to_local(*left[i])
        p1 = scene.to_local(*right[i])
        p2 = scene.to_local(*right[i + 1])
        p3 = scene.to_local(*left[i + 1])
        scene.mesh.add_quad_auto_uv(p0, p1, p2, p3, mat, force_up=True)
        for a, b in ((left[i], left[i + 1]), (right[i + 1], right[i])):
            la = scene.to_local(*a)
            lb = scene.to_local(*b)
            la_b = (la[0], la[1], la[2] - thickness)
            lb_b = (lb[0], lb[1], lb[2] - thickness)
            scene.mesh.add_quad_auto_uv(la_b, lb_b, lb, la, mat)


def add_wire_segment(scene, x0, y0, z0, x1, y1, z1, mat, thick=0.026):
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    L = math.sqrt(dx * dx + dy * dy + dz * dz)
    if L < 0.05:
        return
    ux, uy, uz = dx / L, dy / L, dz / L
    hx, hz = -uz, ux
    hl = math.hypot(hx, hz) or 1.0
    ax, az = hx / hl * thick, hz / hl * thick
    cx = uy * az
    cy = uz * ax - ux * az
    cz = -uy * ax
    cL = math.sqrt(cx * cx + cy * cy + cz * cz) or 1.0
    cx, cy, cz = cx / cL * thick, cy / cL * thick, cz / cL * thick

    def ring(x, y, z):
        return [(x + ax + cx, y + cy, z + az + cz), (x - ax + cx, y + cy, z - az + cz),
                (x - ax - cx, y - cy, z - az - cz), (x + ax - cx, y - cy, z + az - cz)]
    l0 = [scene.to_local(*p) for p in ring(x0, y0, z0)]
    l1 = [scene.to_local(*p) for p in ring(x1, y1, z1)]
    for i in range(4):
        j = (i + 1) % 4
        scene.mesh.add_quad_auto_uv(l0[i], l0[j], l1[j], l1[i], mat)


def add_rm_crosswalk(scene, p0, p1, width=3.2, stripes=7, rects=None):
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    L = math.hypot(x1 - x0, z1 - z0)
    if L < 2.2:
        return 0
    ux, uz = (x1 - x0) / L, (z1 - z0) / L
    vx, vz = -uz, ux
    W = float(width)
    stripes = max(2, min(stripes, int(L / 0.95)))
    pitch = L / float(stripes)
    bar_w = min(0.50, pitch * 0.52)
    nv_tiles = max(1, int(round(W / 0.85)))
    dtile = W / nv_tiles
    added = 0
    for bi in range(stripes):
        u_c = (bi + 0.5) * pitch
        ua, ub = u_c - bar_w * 0.5, u_c + bar_w * 0.5
        for tv in range(nv_tiles):
            va = -W * 0.5 + tv * dtile
            vb = va + dtile
            wp = [(x0 + ux * ua + vx * va, z0 + uz * ua + vz * va),
                  (x0 + ux * ua + vx * vb, z0 + uz * ua + vz * vb),
                  (x0 + ux * ub + vx * vb, z0 + uz * ub + vz * vb),
                  (x0 + ux * ub + vx * va, z0 + uz * ub + vz * va)]
            if rects is not None:
                mcx = sum(px for px, _ in wp) * 0.25
                mcz = sum(pz for _, pz in wp) * 0.25
                if not in_rects(mcx, mcz, rects, margin=0.0):
                    continue
            if not all(scene.is_asphalt(px, pz) for px, pz in wp):
                continue
            c_ry = float(scene.fsb.surface_y(wp[0][0], wp[0][1], mode="road"))
            lp = []
            for wx, wz in wp:
                ry = float(scene.fsb.surface_y(wx, wz, mode="road")) if scene.is_asphalt(wx, wz) else c_ry
                lp.append(scene.to_local(wx, ry + 0.022, wz))
            e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
            e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1], lp[3][2] - lp[0][2])
            nz_c = e1[0] * e2[1] - e1[1] * e2[0]
            if nz_c < 0.0:
                lp = [lp[0], lp[3], lp[2], lp[1]]
            idxs = [scene.mesh.add_vert(*p) for p in lp]
            scene.mesh.add_face(idxs, "RM_ZebraStripeDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
            added += 1
    return added


def add_tram_rails(scene, fsb_data):
    """Embedded electrified tram rails (asphalt at road_y+0.015, off-asphalt ground sections at gy+0.025)."""
    n_seg = 0
    for rail in fsb_data.get("tram_rails", []):
        if int(rail.get("kind", 0)) != 0:
            continue
        pts = rail.get("pts") or []
        if len(pts) < 2:
            continue
        for i in range(len(pts) - 1):
            x0, z0 = float(pts[i][0]), float(pts[i][-1])
            x1, z1 = float(pts[i + 1][0]), float(pts[i + 1][-1])
            segL = math.hypot(x1 - x0, z1 - z0)
            if segL < 0.25:
                continue
            subn = max(1, int(math.ceil(segL / 1.6)))
            for k in range(subn):
                t0, t1 = k / float(subn), (k + 1) / float(subn)
                ax, az = x0 + (x1 - x0) * t0, z0 + (z1 - z0) * t0
                bx, bz = x0 + (x1 - x0) * t1, z0 + (z1 - z0) * t1
                mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
                on_asph = is_asphalt(scene.fsb, ax, az) and is_asphalt(scene.fsb, bx, bz)
                if on_asph:
                    # Check subsegment center also on asphalt (handle curved/clipped edges)
                    if not is_asphalt(scene.fsb, mx, mz):
                        continue
                    ya = float(scene.fsb.surface_y(ax, az, mode="road")) + 0.015
                    yb = float(scene.fsb.surface_y(bx, bz, mode="road")) + 0.015
                else:
                    if is_asphalt(scene.fsb, mx, mz):
                        continue
                    ya = sample_ground_y(scene.fsb, ax, az) + 0.025
                    yb = sample_ground_y(scene.fsb, bx, bz) + 0.025
                dx, dz = bx - ax, bz - az
                L = math.hypot(dx, dz)
                if L < 0.15:
                    continue
                hw = 0.048
                nx, nz = -dz / L * hw, dx / L * hw
                la = scene.to_local(ax + nx, ya, az + nz)
                lb = scene.to_local(ax - nx, ya, az - nz)
                lc = scene.to_local(bx - nx, yb, bz - nz)
                ld = scene.to_local(bx + nx, yb, bz + nz)
                scene.mesh.add_quad_auto_uv(la, lb, lc, ld, "RM_TramRailSteel", force_up=True)
                n_seg += 1
    return n_seg


def try_shelter(scene, x, z, yaw_deg, rects, occupied, bays=2):
    if not in_rects(x, z, rects, margin=3.0):
        return False
    L = bays * 2.65 + 0.5
    D = 1.65 + 0.55
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)
    for lx in (-L * 0.5, 0.0, L * 0.5):
        for ly in (-D * 0.5, 0.0, D * 0.5):
            # props._xform_point convention: dx = lx*cos - ly*sin, dz = -(lx*sin + ly*cos)
            wx = x + lx * ca - ly * sa
            wz = z - (lx * sa + ly * ca)
            if _covers_asphalt(scene, wx, wz, pad=0.45):
                return False
    for bx0, bx1, bz0, bz1 in occupied:
        if bx0 - 2.5 <= x <= bx1 + 2.5 and bz0 - 2.5 <= z <= bz1 + 2.5:
            return False
    try:
        scene.add_bus_shelter((x, z), yaw=yaw_deg, bays=bays, style="de_glass_dark")
        return True
    except Exception as e:
        print("  [shelter err]", x, z, e, flush=True)
        return False


def try_h_pole(scene, x, z, yaw_deg, rects, occupied):
    if not in_rects(x, z, rects, margin=1.0):
        return False
    if _covers_asphalt(scene, x, z, pad=0.40):
        return False
    for bx0, bx1, bz0, bz1 in occupied:
        if bx0 - 0.4 <= x <= bx1 + 0.4 and bz0 - 0.4 <= z <= bz1 + 0.4:
            return False
    gy = float(footprint_min_ground_y(scene.fsb, x, z, footprint_r=0.55))
    add_world_cyl(scene, x, z, gy - 0.45, gy + 3.42, 0.055, "GalvSteelDE", segs=8)
    yaw = math.radians(yaw_deg)
    add_oriented_bar(scene, x, gy + 3.06, z, yaw, 0.68, 0.08, 0.68, "PlatformTactileYellowDE")
    add_oriented_bar(scene, x, gy + 2.48, z, yaw, 0.58, 0.10, 0.30, "plinth_dark_de")
    stats_c = 0
    return True


def add_bike_rack(scene, x, z, yaw_deg, rects, occupied, hoops=4, pitch=0.78):
    if not in_rects(x, z, rects, margin=1.2):
        return False
    a = math.radians(yaw_deg)
    L = (hoops - 1) * pitch + 0.6
    D = 0.55
    for lx in (-L * 0.5, L * 0.5):
        for ly in (-D * 0.5, D * 0.5):
            wx, wz = lpt(x, z, a, lx, ly)
            if _covers_asphalt(scene, wx, wz, pad=0.35):
                return False
    for bx0, bx1, bz0, bz1 in occupied:
        if bx0 - 0.8 <= x <= bx1 + 0.8 and bz0 - 0.8 <= z <= bz1 + 0.8:
            return False
    gy = float(footprint_min_ground_y(scene.fsb, x, z, footprint_r=1.6))
    y0 = gy - 0.35
    y1 = gy + 0.82
    for i in range(hoops):
        lx = (i - (hoops - 1) * 0.5) * pitch
        # Inverted U hoop lying across local Y (depth 0.55m)
        for ly in (-0.27, 0.27):
            add_lbox(scene, x, z, a, lx, ly, y0, y1, 0.055, 0.055, "GalvSteelDE", skip_bottom=False)
        add_lbox(scene, x, z, a, lx, 0.0, y1 - 0.055, y1, 0.055, 0.60, "GalvSteelDE", skip_bottom=False)
    return True


def add_platform_canopy(scene, cx, cz, yaw_deg, length=9.2, width=3.2, height=2.85):
    """KVG steel & panel island platform canopy with 4 grounded columns."""
    a = math.radians(yaw_deg)
    # Compute column positions & verify off asphalt
    cols = []
    for lx in (-length * 0.42, length * 0.42):
        for ly in (-width * 0.34, width * 0.34):
            wx, wz = lpt(cx, cz, a, lx, ly)
            if _covers_asphalt(scene, wx, wz, pad=0.35):
                return False
            cols.append((lx, ly, wx, wz, sample_ground_y(scene.fsb, wx, wz)))
    gy_roof = max(c[4] for c in cols) + height
    # Columns + beams
    for (lx, ly, wx, wz, gyc) in cols:
        add_world_cyl(scene, wx, wz, gyc - 0.45, gy_roof - 0.08, 0.075, "CatenaryMastGreenDE", segs=8, cap_top=False)
    for lx in (-length * 0.42, length * 0.42):
        # cross beams along local Y
        wx, wz = lpt(cx, cz, a, lx, 0.0)
        add_oriented_bar(scene, wx, gy_roof - 0.12, wz, a + math.pi * 0.5, width * 0.92, 0.10, 0.12, "CatenaryMastGreenDE")
    # Longitudinal spine beam
    for ly in (-width * 0.34, width * 0.34):
        wx, wz = lpt(cx, cz, a, 0.0, ly)
        add_oriented_bar(scene, wx, gy_roof - 0.11, wz, a, length * 0.98, 0.10, 0.12, "CatenaryMastGreenDE")
    # Roof slab (two layered boxes: dark underside + slate/metal top + concrete fascia)
    add_lbox(scene, cx, cz, a, 0.0, 0.0, gy_roof - 0.04, gy_roof + 0.14, length, width, "GalvSteelDE", skip_bottom=False)
    # Skylight panels on canopy top
    add_lbox(scene, cx, cz, a, 0.0, 0.0, gy_roof + 0.14, gy_roof + 0.18, length * 0.72, width * 0.44, "SpandrelPanelDE", skip_bottom=False)
    # Fascia edges
    for ly in (-width * 0.5, width * 0.5):
        wx, wz = lpt(cx, cz, a, 0.0, ly)
        add_oriented_bar(scene, wx, gy_roof + 0.02, wz, a, length + 0.14, 0.08, 0.26, "CatenaryMastGreenDE")
    for lx in (-length * 0.5, length * 0.5):
        wx, wz = lpt(cx, cz, a, lx, 0.0)
        add_oriented_bar(scene, wx, gy_roof + 0.02, wz, a + math.pi * 0.5, width + 0.10, 0.08, 0.26, "CatenaryMastGreenDE")
    return True


def add_tram_hub(scene, fsb_data, rects, occupied, stats):
    # 1. Tram rails (asphalt & ground loop sections)
    n_rails = add_tram_rails(scene, fsb_data)

    # 2. Full raised island platform between P1 and P2 + tactile strips
    # P1: (877.6,-5411.9)->(853.3,-5373.2), P2: (857.5,-5369.6)->(883.3,-5410.5)
    A1, B1 = (853.3, -5373.2), (877.6, -5411.9)
    A2, B2 = (857.5, -5369.6), (883.3, -5410.5)
    mid_start = (0.5 * (A1[0] + A2[0]), 0.5 * (A1[1] + A2[1]))
    mid_end = (0.5 * (B1[0] + B2[0]), 0.5 * (B1[1] + B2[1]))
    mid_pt = (0.5 * (mid_start[0] + mid_end[0]), 0.5 * (mid_start[1] + mid_end[1]))
    center_line = [mid_start, mid_pt, mid_end]
    L_isl = math.hypot(mid_end[0] - mid_start[0], mid_end[1] - mid_start[1])
    ux_i, uz_i = (mid_end[0] - mid_start[0]) / L_isl, (mid_end[1] - mid_start[1]) / L_isl
    nx_i, nz_i = -uz_i, ux_i
    # Main island deck 4.4 m wide, raised 0.16 m, buried 0.65 m
    add_polyline_slab(scene, center_line, width=4.4, y_offset=0.16, thickness=0.65,
                      mat="concrete_block_de", step=2.2, avoid_asphalt=True, pad_asph=0.08)
    # Tactile yellow safety strips along both edges of island platform
    for side in (-1.0, 1.0):
        off = side * 1.95
        pA = (mid_start[0] + nx_i * off, mid_start[1] + nz_i * off)
        pB = (mid_end[0] + nx_i * off, mid_end[1] + nz_i * off)
        add_polyline_slab(scene, [pA, pB], width=0.38, y_offset=0.205, thickness=0.10,
                          mat="PlatformTactileYellowDE", step=2.2, avoid_asphalt=True, pad_asph=0.06)

    # 3. Outer side platform slabs on P1/P2 outside edges? Add bus platform C/D strip along verified clear ground
    bus_cd = [(874.4, -5377.4), (883.6, -5390.6)]
    add_polyline_slab(scene, bus_cd, width=2.6, y_offset=0.13, thickness=0.60,
                      mat="concrete_block_de", step=2.2, avoid_asphalt=True, pad_asph=0.08)
    # Bus platform tactile strip along outer side
    L_cd = math.hypot(bus_cd[1][0] - bus_cd[0][0], bus_cd[1][1] - bus_cd[0][1])
    uxc, uzc = (bus_cd[1][0] - bus_cd[0][0]) / L_cd, (bus_cd[1][1] - bus_cd[0][1]) / L_cd
    nxc, nzc = -uzc, uxc
    pC = (bus_cd[0][0] + nxc * 1.1, bus_cd[0][1] + nzc * 1.1)
    pD = (bus_cd[1][0] + nxc * 1.1, bus_cd[1][1] + nzc * 1.1)
    add_polyline_slab(scene, [pC, pD], width=0.36, y_offset=0.175, thickness=0.10,
                      mat="PlatformTactileYellowDE", step=2.2, avoid_asphalt=True, pad_asph=0.06)
    # West outer platform strip along (821.2,-5359.4)->(848,-5363) side (safe partial)
    add_polyline_slab(scene, [(833.0, -5362.5), (846.0, -5366.5), (850.5, -5371.5)],
                      width=2.3, y_offset=0.13, thickness=0.55, mat="concrete_block_de", step=2.2,
                      avoid_asphalt=True, pad_asph=0.08)

    # 4. KVG glass shelters (3 real shelters on verified clear platform spots)
    shelters = [
        (860.5, -5384.5, 57.8, 2),
        (873.5, -5404.0, 237.8, 2),
        (879.0, -5383.5, 55.0, 2),
    ]
    n_shel = 0
    for sx, sz, syaw, sb in shelters:
        if try_shelter(scene, sx, sz, syaw, rects, occupied, bays=sb):
            n_shel += 1

    # 5. Platform canopy over island center
    canopy_ok = add_platform_canopy(scene, mid_pt[0], mid_pt[1], yaw_deg=57.8, length=9.2, width=3.2, height=2.85)

    # 6. KVG "H" stop poles at platform ends and bus platform
    h_poles = ((880.5, -5414.5, 122.0), (850.5, -5369.5, 58.0), (854.5, -5366.5, 122.0),
               (886.0, -5413.0, 58.0), (895.0, -5395.0, 90.0), (861.0, -5384.0, 90.0),
               (874.5, -5376.5, 55.0), (884.5, -5391.5, 235.0), (866.0, -5400.5, 148.0))
    n_hp = 0
    for hx, hz, hy in h_poles:
        if try_h_pole(scene, hx, hz, hy, rects, occupied):
            n_hp += 1

    # 7. Catenary masts around loop & corridor (verified off-asphalt positions)
    mast_pts = [
        (886.0, -5418.0), (832.0, -5414.0), (824.0, -5406.0), (816.0, -5398.0),
        (808.0, -5390.0), (844.0, -5354.0), (850.0, -5350.0), (838.0, -5358.0),
        (888.0, -5358.0), (900.0, -5368.0), (912.0, -5382.0), (920.0, -5412.0),
        (926.0, -5430.0), (938.0, -5446.0), (944.0, -5454.0), (956.0, -5468.0),
        (966.0, -5490.0), (964.0, -5504.0), (962.0, -5518.0), (956.0, -5560.0),
        (948.0, -5590.0), (942.0, -5606.0), (934.0, -5620.0), (890.0, -5600.0),
    ]
    loop_c = (865.5, -5392.5)
    corridor_c = (954.0, -5535.0)
    n_masts = 0
    placed_masts = []
    for (mx, mz) in mast_pts:
        if is_asphalt(scene.fsb, mx, mz):
            continue
        if any(math.hypot(mx - px, mz - pz) < 6.5 for px, pz in placed_masts):
            continue
        placed_masts.append((mx, mz))
        gy = sample_ground_y(scene.fsb, mx, mz)
        add_world_cyl(scene, mx, mz, gy - 0.45, gy + 8.15, 0.13, "CatenaryMastGreenDE", segs=8, cap_top=True)
        tgt = corridor_c if mz < -5470.0 else loop_c
        dx, dz = tgt[0] - mx, tgt[1] - mz
        dl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / dl, dz / dl
        # bracket arm toward track
        add_oriented_bar(scene, mx + ux * 1.65, gy + 7.30, mz + uz * 1.65,
                         math.atan2(uz, ux), 3.3, 0.09, 0.09, "CatenaryMastGreenDE")
        # vertical dropper strut at arm tip
        add_oriented_bar(scene, mx + ux * 2.95, gy + 6.80, mz + uz * 2.95,
                         math.atan2(uz, ux), 0.11, 0.11, 1.10, "CatenaryMastGreenDE")
        n_masts += 1

    # 8. Visible overhead contact + messenger wires along electrified rails
    rails_by_idx = {int(r.get("rail_idx", -1)): r for r in fsb_data.get("tram_rails", [])}

    def build_route(seq):
        route = []
        for (ridx, rev), stride in seq:
            r = rails_by_idx.get(ridx)
            if not r:
                continue
            pts = [(float(p[0]), float(p[-1])) for p in r.get("pts") or []]
            if rev:
                pts = list(reversed(pts))
            sub = pts[::stride]
            if pts and sub and sub[-1] != pts[-1]:
                sub.append(pts[-1])
            for q in sub:
                if not route or math.hypot(q[0] - route[-1][0], q[1] - route[-1][1]) > 1.5:
                    route.append(q)
        return route

    def emit_wire_route(route, lift, thick):
        wpts = []
        for (wx, wz) in route:
            gy = max(sample_ground_y(scene.fsb, wx, wz),
                     float(scene.fsb.surface_y(wx, wz, mode="road")) if is_asphalt(scene.fsb, wx, wz) else -1e9)
            wpts.append((wx, gy + lift, wz))
        for i in range(len(wpts) - 1):
            a, b_ = wpts[i], wpts[i + 1]
            if math.hypot(b_[0] - a[0], b_[2] - a[2]) < 1.0:
                continue
            add_wire_segment(scene, a[0], a[1], a[2], b_[0], b_[1], b_[2], "CatenaryWireSteelDE", thick=thick)

    seq_a = [((2, False), 5), ((878, True), 2), ((879, False), 4), ((876, False), 3), ((877, False), 2), ((1014, False), 3)]
    route_a = build_route(seq_a)
    emit_wire_route(route_a, 5.72, 0.046)   # contact wire
    emit_wire_route(route_a, 6.42, 0.032)   # messenger wire
    seq_b = [((757, True), 5), ((878, True), 2), ((1014, False), 3)]
    route_b = build_route(seq_b)
    emit_wire_route(route_b, 5.72, 0.044)

    # 9. Verified flat off-asphalt hub curb ribbons
    curbs = [
        [(840.0, -5360.0), (842.6, -5356.6)],
        [(900.0, -5405.0), (900.7, -5400.0)],
        [(820.0, -5445.0), (814.3, -5446.2)],
        [(776.0, -5484.0), (774.2, -5480.5)],
    ]
    for ci, cpts in enumerate(curbs):
        try:
            from mapkit import streets
            streets.add_curb_ribbon(scene, cpts, curb_h=0.12, width=0.18, skirt_depth=0.26,
                                    style="granite_de", guard_asphalt=True)
        except Exception as e:
            print("  [curb err]", ci, e, flush=True)

    # 10. RM_* zebra crosswalks around hub & Im Druseltal
    xw = [
        ((887.2, -5435.0), (887.2, -5423.0), 3.2, 8),   # hub south crossing
        ((915.3, -5444.5), (911.3, -5451.7), 3.2, 7),   # hub southeast crossing
        ((968.9, -5479.2), (965.8, -5484.0), 3.0, 6),   # corridor crossing at 967
        ((785.2, -5420.8), (784.8, -5417.8), 2.8, 4),   # west Im Druseltal
        ((785.7, -5424.3), (786.3, -5427.3), 2.8, 4),   # west Im Druseltal 2
    ]
    n_xw = 0
    for p0, p1, w, st in xw:
        n_xw += add_rm_crosswalk(scene, p0, p1, width=w, stripes=st, rects=rects)

    stats["hub"] = {"rails": n_rails, "shelters": n_shel, "h_poles": n_hp, "masts": n_masts,
                    "canopy": canopy_ok, "crosswalk_tiles": n_xw}
    return True


# ---------------------------------------------------------------------------
# Hero builders
# ---------------------------------------------------------------------------

def add_sw_heroes(scene, by_id, stats, occupied):
    specs = [
        ("way/112792462", dict(
            depth=3, roof_mode="hip", wall_mat="plaster_warm_de", roof_mat_choice="roof_clay_de",
            target_h=10.65, floor_h=3.05, max_w_per_rect=14, is_apt=True, max_rects=8,
            details=dict(shutters=False, sills=True, doors=True, quoins=True, quoin_mat="ConcreteLightDE",
                         dormers=2, max_dormers=4, chimneys=2, balconies=True, skip_ground_balcony=True,
                         balcony_w=2.5, balcony_d=1.05, rail_mat="TimberDarkDE",
                         entrance_canopy=True, canopy_w=3.8, canopy_d=1.6, canopy_mat="plinth_dark_de",
                         shop=("MARKTPLATZ AUGUSTINUM", "green", 3.45), shop_ei=None),
        )),
        ("way/193927932", dict(
            depth=0, roof_mode="gable", wall_mat="plaster_cream_de", roof_mat_choice="roof_clay_de",
            target_h=8.6, floor_h=2.95, max_w_per_rect=10,
            details=dict(shutters=True, shutter_mat="ShutterGreenDE", sills=True, doors=True,
                         quoins=True, dormers=1, max_dormers=2, chimneys=1, entrance_canopy=False,
                         shop=("REVIERFOERSTEREI", "dark", 3.15), shop_ei=None),
        )),
        ("way/193927936", dict(
            depth=0, roof_mode="hip", wall_mat="plaster_warm_de", roof_mat_choice="roof_slate_de",
            target_h=8.6, floor_h=2.95, max_w_per_rect=10,
            details=dict(shutters=True, shutter_mat="TimberDarkDE", sills=True, doors=True,
                         quoins=True, dormers=1, max_dormers=2, chimneys=1, shared_shop=False),
        )),
        ("way/166622234", dict(
            depth=1, roof_mode="hip", wall_mat="PlasterOchreDE", roof_mat_choice="roof_clay_de",
            target_h=9.8, floor_h=3.05, max_w_per_rect=10, is_apt=True,
            details=dict(shutters=True, shutter_mat="TimberDarkDE", sills=True, doors=True,
                         dormers=1, max_dormers=2, chimneys=1, balconies=True, balcony_w=2.0, balcony_d=0.9,
                         entrance_canopy=True, canopy_w=2.8, canopy_d=1.25),
        )),
        ("way/166622235", dict(
            depth=1, roof_mode="hip", wall_mat="PlasterRoseDE", roof_mat_choice="roof_slate_de",
            target_h=9.8, floor_h=3.05, max_w_per_rect=10, is_apt=True,
            details=dict(shutters=True, shutter_mat="ShutterGreenDE", sills=True, doors=True,
                         dormers=1, max_dormers=2, chimneys=1, balconies=True, balcony_w=2.0, balcony_d=0.9,
                         entrance_canopy=True, canopy_w=2.8, canopy_d=1.25),
        )),
        ("way/166622236", dict(
            depth=1, roof_mode="gable", wall_mat="PlasterSageDE", roof_mat_choice="roof_clay_de",
            target_h=8.8, floor_h=2.95, max_w_per_rect=10,
            details=dict(shutters=True, shutter_mat="TimberDarkDE", sills=True, doors=True,
                         dormers=1, max_dormers=2, chimneys=1),
        )),
        ("way/166622237", dict(
            depth=1, roof_mode="hip", wall_mat="PlasterWhiteDE", roof_mat_choice="roof_clay_de",
            target_h=9.4, floor_h=3.05, max_w_per_rect=10, is_apt=True,
            details=dict(shutters=True, shutter_mat="ShutterGreenDE", sills=True, doors=True,
                         quoins=True, dormers=1, max_dormers=2, chimneys=1, balconies=True,
                         entrance_canopy=True, canopy_w=2.6, canopy_d=1.2),
        )),
        ("way/153575838", dict(
            depth=2, roof_mode="hip", wall_mat="PlasterWhiteDE", roof_mat_choice="roof_clay_de",
            target_h=10.2, floor_h=3.10, max_w_per_rect=12, is_apt=True,
            details=dict(shutters=False, sills=True, doors=True, quoins=True,
                         dormers=2, max_dormers=4, chimneys=2, balconies=True,
                         balcony_w=2.4, balcony_d=1.0,
                         entrance_canopy=True, canopy_w=3.6, canopy_d=1.5,
                         shop=("CVJM TAGUNGSHAUS", "blue", 3.30), shop_ei=None),
        )),
    ]
    for i, (bid, opts) in enumerate(specs):
        b = by_id.get(bid)
        if b:
            build_special_building(scene, b, 800 + i, "swhero", stats, occupied,
                                   name_prefix=f"ks068_{bid.replace('/', '_')}", **opts)


def add_nw_bnb_hero(scene, by_id, stats, occupied):
    """way/184499802 Bed & Breakfast villa on the Brasselsberg ridge (B3)."""
    b = by_id.get("way/184499802")
    if not b:
        return
    build_special_building(
        scene, b, 830, "nwhero", stats, occupied,
        name_prefix="ks068_way_184499802", depth=1, roof_mode="hip",
        wall_mat="PlasterWhiteDE", roof_mat_choice="roof_clay_de", target_h=8.6, floor_h=2.95,
        max_w_per_rect=10, is_apt=False,
        details=dict(shutters=True, shutter_mat="TimberDarkDE", sills=True, doors=True, quoins=True,
                     dormers=2, max_dormers=3, chimneys=2, balconies=True, balcony_w=2.1, balcony_d=0.92,
                     entrance_canopy=True, canopy_w=2.6, canopy_d=1.2, villa_trim=True,
                     bay=(0.36, (1, 2), 0.64)),
    )


def add_nw_villas(scene, by_id, stats, occupied):
    specs = [
        ("way/184499781", dict(
            depth=0, roof_mode="hip", wall_mat="plaster_warm_de", roof_mat_choice="roof_slate_de",
            target_h=9.4, floor_h=3.0, max_w_per_rect=12, is_apt=False,
            details=dict(shutters=True, shutter_mat="TimberDarkDE", sills=True, doors=True, quoins=True,
                         dormers=2, max_dormers=4, chimneys=2, balconies=True, balcony_w=2.3, balcony_d=1.0,
                         entrance_canopy=True, canopy_w=2.8, canopy_d=1.3, villa_trim=True,
                         bay=(0.30, (1, 2), 0.66)),
        )),
        ("way/184499819", dict(
            depth=0, roof_mode="hip", wall_mat="PlasterOchreDE", roof_mat_choice="roof_clay_de",
            target_h=9.6, floor_h=3.0, max_w_per_rect=12, is_apt=False,
            details=dict(shutters=True, shutter_mat="ShutterGreenDE", sills=True, doors=True, quoins=True,
                         dormers=2, max_dormers=4, chimneys=2, balconies=True, balcony_w=2.4, balcony_d=1.0,
                         entrance_canopy=True, canopy_w=3.0, canopy_d=1.35, villa_trim=True,
                         bay=(0.68, (2,), 0.66),
                         shop=("HAUS BRASSELSBERG", "green", 3.05), shop_ei=None),
        )),
        ("way/230271876", dict(
            depth=0, roof_mode="hip", wall_mat="PlasterWhiteDE", roof_mat_choice="roof_clay_de",
            target_h=4.6, floor_h=2.25, max_w_per_rect=8, is_apt=False,
            details=dict(shutters=True, shutter_mat="ShutterGreenDE", sills=True, doors=True, quoins=True,
                         dormers=0, chimneys=1, entrance_canopy=False),
        )),
    ]
    for i, (bid, opts) in enumerate(specs):
        b = by_id.get(bid)
        if b:
            build_special_building(scene, b, 820 + i, "nwhero", stats, occupied,
                                   name_prefix=f"ks068_{bid.replace('/', '_')}", **opts)


def add_sw_luis_heroes(scene, by_id, stats, occupied):
    specs = [
        ("way/193927942", dict(  # Luisenhaus care home
            depth=2, roof_mode="hip", wall_mat="plaster_cream_de", roof_mat_choice="roof_clay_de",
            target_h=10.65, floor_h=3.05, max_w_per_rect=13, is_apt=True, max_rects=6,
            details=dict(shutters=False, sills=True, doors=True, quoins=True, dormers=2, max_dormers=4,
                         chimneys=2, balconies=True, balcony_w=2.5, balcony_d=1.0, rail_mat="TimberDarkDE",
                         entrance_canopy=True, canopy_w=3.8, canopy_d=1.55,
                         shop=("PFLEGEDIENST LUISENHAUS", "red", 3.30), shop_ei=None),
        )),
        ("way/319295422", dict(  # Hospiz Kassel
            depth=2, roof_mode="hip", wall_mat="plaster_warm_de", roof_mat_choice="roof_slate_de",
            target_h=10.1, floor_h=3.0, max_w_per_rect=13, is_apt=True, max_rects=4,
            details=dict(shutters=False, sills=True, doors=True, quoins=True, dormers=2, max_dormers=3,
                         chimneys=1, balconies=True, balcony_w=2.4, balcony_d=1.0,
                         entrance_canopy=True, canopy_w=3.4, canopy_d=1.45),
        )),
    ]
    for i, (bid, opts) in enumerate(specs):
        b = by_id.get(bid)
        if b:
            build_special_building(scene, b, 840 + i, "swluis", stats, occupied,
                                   name_prefix=f"ks068_{bid.replace('/', '_')}", **opts)


def add_lfs_west_heroes(scene, by_id, stats, occupied):
    """K3oD high-rise LFS tower, K3oG twin wing, K3oP drill hall, K3oH block (B8)."""
    build_lfs_rects(scene, [
        dict(name="k3od_tower", cx=1584.0, cz=-5140.0, yaw=-2.0, L=53.0, W=28.0, h=26.12, floor_h=3.55,
             wall="brick_red_de", roof_mat="concrete_conc", frame="WhiteFrameDE", pitch=5.0, strip_w=2.35,
             spandrel="ConcreteLightDE", band_mat="ConcreteLightDE", pilaster_mat="ConcreteLightDE",
             door=(0.0, -1.0), door_w=2.8, door_h=2.9, door_mat="DarkMetalFrameDE",
             canopy=(0.0, -1.0, 0.5, 4.2, 1.6, "DarkMetalFrameDE", "ConcreteLightDE"),
             roof_boxes=[(-10.0, 0.0, 12.0, 7.5, 2.8, "ConcreteLightDE"), (6.0, -3.0, 7.0, 5.5, 2.2, "ConcreteLightDE"),
                         (11.0, 4.0, 3.6, 2.8, 1.6, "GalvSteelDE")]),
        dict(name="k3og_east", cx=1612.0, cz=-5127.0, yaw=-4.0, L=17.0, W=61.0, h=14.15, floor_h=3.35,
             wall="PlasterWhiteDE", roof_mat="roof_slate_de", frame="WhiteFrameDE", pitch=5.8, strip_w=2.1,
             spandrel="ConcreteLightDE", band_mat="ConcreteLightDE", pilaster_mat="ConcreteLightDE",
             ribbon=True,
             roof_boxes=[(0.0, -18.0, 4.5, 3.2, 1.5, "ConcreteLightDE")]),
        dict(name="k3og_west", cx=1581.0, cz=-5138.0, yaw=-3.5, L=44.0, W=25.0, h=11.2, floor_h=3.25,
             wall="PlasterWhiteDE", roof_mat="roof_slate_de", frame="WhiteFrameDE", pitch=5.8, strip_w=2.0,
             spandrel="ConcreteLightDE", band_mat="ConcreteLightDE", pilaster_mat="ConcreteLightDE",
             ribbon=True,
             roof_boxes=[(0.0, 0.0, 3.6, 2.8, 1.6, "ConcreteLightDE")]),
        dict(name="k3op_hall", cx=1660.0, cz=-5175.0, yaw=-2.0, L=22.0, W=61.0, h=5.93, floor_h=4.70,
             wall="brick_red_de", roof_mat="concrete_conc", frame="DarkMetalFrameDE", pitch=6.5, strip_w=2.6,
             spandrel=None, band_mat="ConcreteLightDE", pilaster_mat="ConcreteLightDE",
             door=(1.0, 0.0), door_w=3.2, door_h=3.4, door_mat="TimberDarkDE",
             canopy=(1.0, 0.0, 0.5, 5.0, 1.5, "DarkMetalFrameDE", "ConcreteLightDE")),
        dict(name="k3oh_block", cx=1660.0, cz=-5115.0, yaw=-2.0, L=44.0, W=16.0, h=11.51, floor_h=3.40,
             wall="plaster_cream_de", roof_mat="roof_slate_de", frame="WhiteFrameDE", pitch=5.4, strip_w=2.0,
             spandrel="ConcreteLightDE", band_mat="brick_red_de", pilaster_mat="brick_red_de",
             roof_boxes=[(-6.0, 0.0, 3.2, 2.2, 1.4, "GalvSteelDE")]),
    ], "lfsw", stats, occupied, prefix="ks068_lfsw")
    for b in scene.building_records:
        if getattr(b, "name", "").endswith("k3od_tower"):
            _add_k3od_tower_details(scene, b)
        elif getattr(b, "name", "").endswith("k3og_east"):
            _add_k3og_ausbildung_g_details(scene, b, stats)


def _add_k3og_ausbildung_g_details(scene, b, stats=None):
    """Cycle 8: bespoke Ausbildung Gebaeude G dressing matching street refs commons_04/05:
    ground-floor white/glazed sectional vehicle bay doors (4 bays on east yard face),
    tall glazed stairwell tower with red-framed glass accent + steel/glass entrance canopy,
    bold 'G' letter sign and wall clock on the white plaster facade."""
    import hashlib
    from PIL import Image, ImageDraw
    from mapkit.core import _load_font, _draw_centered, _save_baseline_jpeg
    # pick east-facing face (largest nx)
    cb = max(range(4), key=lambda i: b.faces[str(i)]["nx"])
    fr = b.faces[str(cb)]
    L = float(fr["L"])
    ub = float(b.plinth_top_y)
    ye = float(b.eave_y)
    fh = float(b.floor_h)
    # --- ground-floor white/glazed sectional vehicle bay doors ---
    bay_cs = (30.0, 36.4, 42.8, 49.2) if L > 54.0 else (L * 0.52, L * 0.70, L * 0.88)
    for uc in bay_cs:
        emit_face_box(scene, fr, uc - 2.48, uc + 2.48, ub, ub + 3.38, 0.0, 0.082, "ConcreteLightDE")
        # white sectional door sash
        emit_panel(scene, fr, uc - 2.28, uc + 2.28, ub + 0.06, ub + 3.22, 0.108, "FireBayWhiteDE")
        # 3 glazed vision panes across the upper third of each bay
        for k_ in range(3):
            gx0 = uc - 2.06 + k_ * 1.40
            gx1 = gx0 + 1.22
            emit_panel(scene, fr, gx0 - 0.06, gx1 + 0.06, ub + 1.62, ub + 2.86, 0.124, "WhiteFrameDE")
            emit_panel(scene, fr, gx0, gx1, ub + 1.70, ub + 2.78, 0.140, "THA7WindowAtlasDE", uv_rect=GLASS_UV)
        # dark horizontal sectional ribs + yellow kick stripe
        for ry in (0.46, 1.02, 1.54, 2.98):
            emit_panel(scene, fr, uc - 2.22, uc + 2.22, ub + ry - 0.035, ub + ry + 0.035, 0.130, "DarkMetalFrameDE")
        emit_panel(scene, fr, uc - 2.28, uc + 2.28, ub + 0.06, ub + 0.21, 0.126, "TrainingYellowFrameDE")
    # --- projecting glazed stairwell tower near north end (right side of commons_05 view) ---
    t0, t1 = 2.5, 7.3
    tc = 0.5 * (t0 + t1)
    emit_face_box(scene, fr, t0, t1, ub, ye + 2.65, 0.0, 0.78, "PlasterWhiteDE")
    emit_face_box(scene, fr, t0 - 0.20, t1 + 0.20, ye + 2.65, ye + 2.90, 0.0, 0.96, "ConcreteLightDE")
    # tall glazed stairwell strip (white mullions + transoms)
    g0, g1 = t0 + 0.52, t1 - 0.52
    gy0, gy1 = ub + 0.95, ye + 2.15
    emit_panel(scene, fr, g0 - 0.09, g1 + 0.09, gy0 - 0.09, gy1 + 0.09, 0.812, "WhiteFrameDE")
    emit_panel(scene, fr, g0, g1, gy0, gy1, 0.840, "THA7WindowAtlasDE", uv_rect=STRIP_UV)
    for um in (g0 + (g1 - g0) / 3.0, g0 + 2.0 * (g1 - g0) / 3.0):
        emit_panel(scene, fr, um - 0.055, um + 0.055, gy0, gy1, 0.862, "WhiteFrameDE")
    for kfl in range(1, 6):
        yt_ = ub + kfl * fh
        if yt_ < gy1 - 0.3:
            emit_panel(scene, fr, g0, g1, yt_ - 0.045, yt_ + 0.045, 0.860, "WhiteFrameDE")
    # red-framed glazed accent panel (matches commons_03/05 red square in stairwell)
    ry0 = ub + 3.0 * fh + 0.95
    ry1 = ry0 + 1.50
    if ry1 < gy1 - 0.10:
        emit_panel(scene, fr, g0 + 0.20, g1 - 0.20, ry0 - 0.07, ry0 + 0.07, 0.885, "FireBayRedDE")
        emit_panel(scene, fr, g0 + 0.20, g1 - 0.20, ry1 - 0.07, ry1 + 0.07, 0.885, "FireBayRedDE")
        emit_panel(scene, fr, g0 + 0.15, g0 + 0.29, ry0, ry1, 0.885, "FireBayRedDE")
        emit_panel(scene, fr, g1 - 0.29, g1 - 0.15, ry0, ry1, 0.885, "FireBayRedDE")
    # ground-floor glazed entrance door with red jambs
    dz0, dz1 = tc - 0.85, tc + 0.85
    emit_panel(scene, fr, dz0 - 0.12, dz1 + 0.12, ub, ub + 2.48, 0.822, "DarkMetalFrameDE")
    emit_panel(scene, fr, dz0, dz1, ub + 0.08, ub + 2.36, 0.85, "THA7WindowAtlasDE", uv_rect=GLASS_UV)
    emit_panel(scene, fr, dz0 - 0.22, dz0 - 0.04, ub + 0.06, ub + 2.42, 0.865, "FireBayRedDE")
    emit_panel(scene, fr, dz1 + 0.04, dz1 + 0.22, ub + 0.06, ub + 2.42, 0.865, "FireBayRedDE")
    # steel-and-glass entrance canopy over door (asphalt clear: 3.0+ m clearance)
    emit_face_box(scene, fr, t0 + 0.55, t1 - 0.55, ub + 2.62, ub + 2.78, 0.0, 1.62, "DarkMetalFrameDE")
    emit_panel(scene, fr, t0 + 0.50, t1 - 0.50, ub + 2.78, ub + 2.86, 1.66, "WhiteFrameDE")
    for uu_ in (t0 + 0.78, t1 - 0.78):
        px_ = fr["p0"][0] + fr["ux"] * uu_ + fr["nx"] * 1.46
        pz_ = fr["p0"][1] + fr["uz"] * uu_ + fr["nz"] * 1.46
        if not _covers_asphalt(scene, px_, pz_, pad=0.10):
            add_world_cyl(scene, px_, pz_, ub - 0.35, ub + 2.64, 0.055, "GalvSteelDE", segs=6, cap_top=False)
    # --- bold "G" letter sign (PIL baseline JPEG, white bg, dark slate letter) ---
    try:
        key = "ShopSign_AusbildungG_" + hashlib.md5(b"AUSBILDUNGSGEBAEUDE_G").hexdigest()[:8]
        path = os.path.join(scene.mat_bank.cache_dir, f"mk_{key}.jpg")
        scene.mat_bank._proc_files[key] = path
        if not os.path.exists(path):
            W, H = 160, 160
            im = Image.new("RGB", (W, H), (242, 242, 238))
            dr = ImageDraw.Draw(im)
            dr.rectangle([5, 5, W - 6, H - 6], outline=(120, 124, 128), width=3)
            _draw_centered(dr, (8, 2, W - 8, H - 4), "G", _load_font(116), (52, 56, 60))
            _save_baseline_jpeg(im, path, quality=88)
        emit_face_box(scene, fr, 8.15, 10.35, ub + 3.55, ub + 5.75, 0.0, 0.080, "ConcreteLightDE")
        emit_panel(scene, fr, 8.25, 10.25, ub + 3.65, ub + 5.65, 0.102, key)
    except Exception as e:
        print("  [k3og G sign err]", e, flush=True)
    # wall clock above bays (dark bezel + white dial + hands)
    cy = ub + 4.35
    emit_panel(scene, fr, tc - 0.62, tc + 0.62, cy - 0.62, cy + 0.62, 0.078, "DarkMetalFrameDE")
    emit_panel(scene, fr, tc - 0.50, tc + 0.50, cy - 0.50, cy + 0.50, 0.094, "FireBayWhiteDE")
    emit_panel(scene, fr, tc - 0.035, tc + 0.035, cy, cy + 0.40, 0.108, "DarkMetalFrameDE")
    emit_panel(scene, fr, tc, tc + 0.30, cy - 0.035, cy + 0.035, 0.108, "DarkMetalFrameDE")
    if stats is not None:
        stats["lfs_ausbildung_g"] = True


def add_ce_stiftsheim_heroes(scene, by_id, stats, occupied):
    """Stiftsheim residential tower + Haus am Stiftsheim + Familienzentrum (B6)."""
    build_lfs_rects(scene, [
        # 6-storey residential tower way/316266643
        dict(name="tower_stiftsheim", cx=1318.0, cz=-5501.0, yaw=0.0, L=24.0, W=20.0, h=19.4, floor_h=2.95,
             wall="plaster_warm_de", roof_mat="roof_slate_de", frame="WhiteFrameDE", pitch=5.0, strip_w=1.9,
             spandrel="plaster_cream_de", band_mat="ConcreteLightDE", pilaster_mat="ConcreteLightDE",
             door=(0.0, -1.0), door_w=2.0, door_h=2.3,
             canopy=(0.0, -1.0, 0.5, 3.2, 1.35, "plinth_dark_de", "ConcreteLightDE"),
             roof_boxes=[(0.0, 0.0, 4.0, 3.2, 1.8, "ConcreteLightDE")]),
    ], "ces", stats, occupied, prefix="ks068_ce")
    # Haus am Stiftsheim & Familienzentrum (upgraded multi-wing care/social buildings)
    for i, (bid, opts) in enumerate([
        ("way/316266650", dict(
            depth=2, roof_mode="hip", wall_mat="plaster_warm_de", roof_mat_choice="roof_clay_de",
            target_h=10.65, floor_h=3.2, max_w_per_rect=11, is_apt=True, max_rects=4,
            details=dict(shutters=False, sills=True, doors=True, quoins=True, dormers=2, max_dormers=4,
                         chimneys=2, balconies=True, balcony_w=2.4, balcony_d=1.0, rail_mat="TimberDarkDE",
                         entrance_canopy=True, canopy_w=3.6, canopy_d=1.45,
                         shop=("HAUS AM STIFTSHEIM", "green", 3.20), shop_ei=None),
        )),
        ("way/316266647", dict(
            depth=2, roof_mode="hip", wall_mat="PlasterOchreDE", roof_mat_choice="roof_clay_de",
            target_h=9.2, floor_h=3.1, max_w_per_rect=10, is_apt=False, max_rects=4,
            details=dict(shutters=True, shutter_mat="ShutterGreenDE", sills=True, doors=True, quoins=True,
                         dormers=1, max_dormers=3, chimneys=1, entrance_canopy=True, canopy_w=3.0, canopy_d=1.3,
                         shop=("FAMILIENZENTRUM", "blue", 3.10), shop_ei=None),
        )),
    ]):
        b = by_id.get(bid)
        if b:
            build_special_building(scene, b, 860 + i, "cehero", stats, occupied,
                                   name_prefix=f"ks068_{bid.replace('/', '_')}", **opts)


def _add_k3od_tower_details(scene, b):
    """Stepped crown monitor, antenna mast, brick corner piers & external steel training stair."""
    fp = [(float(p[0]), float(p[1])) for p in b.footprint]
    xs = [p[0] for p in fp]
    zs = [p[1] for p in fp]
    minx, maxx, minz, maxz = min(xs), max(xs), min(zs), max(zs)
    ccx, ccz = 0.5 * (minx + maxx), 0.5 * (minz + maxz)
    y_roof = b.eave_y + 0.55
    # Crown monitor with tall glazed strip
    add_world_box(scene, ccx - 7.5, y_roof, ccz - 4.2, ccx + 7.5, y_roof + 3.4, ccz + 4.2, "ConcreteLightDE")
    add_world_box(scene, ccx - 7.9, y_roof + 3.4, ccz - 4.6, ccx + 7.9, y_roof + 3.65, ccz + 4.6, "roof_slate_de")
    # Monitor glazing strip on south face
    add_world_box(scene, ccx - 6.4, y_roof + 0.7, ccz + 4.20, ccx + 6.4, y_roof + 2.85, ccz + 4.26, "THA7WindowAtlasDE")
    add_world_box(scene, ccx - 6.7, y_roof + 0.55, ccz + 4.21, ccx + 6.7, y_roof + 0.70, ccz + 4.29, "WhiteFrameDE")
    add_world_box(scene, ccx - 6.7, y_roof + 2.85, ccz + 4.21, ccx + 6.7, y_roof + 3.0, ccz + 4.29, "WhiteFrameDE")
    # Roof antenna / training rescue mast
    mast_x, mast_z = ccx + 10.5, ccz - 3.5
    add_world_cyl(scene, mast_x, mast_z, b.eave_y + 0.14, b.eave_y + 9.0, 0.11, "GalvSteelDE", segs=8, cap_top=True)
    add_oriented_bar(scene, mast_x, b.eave_y + 8.2, mast_z, 0.4, 2.2, 0.08, 0.08, "GalvSteelDE")
    add_oriented_bar(scene, mast_x, b.eave_y + 7.2, mast_z, 1.9, 1.6, 0.08, 0.08, "GalvSteelDE")
    # External steel training balcony/stair tower on north side (off main road)
    fr = None
    best_n = -9
    for ei in range(4):
        f = b.faces[str(ei)]
        if f["nz"] > best_n and f["nz"] < -0.5:
            best_n, fr = f["nz"], f
    if fr is None:
        return
    u_c = fr["L"] * 0.5
    # landings at floors 1..4
    for fl in (1, 2, 3, 4):
        y = b.plinth_top_y + fl * b.floor_h
        if y > b.eave_y - 0.6:
            break
        emit_face_box(scene, fr, u_c - 2.8, u_c + 2.8, y - 0.08, y + 0.06, 0.0, 1.25, "DarkMetalFrameDE")
        # railing top + posts
        emit_face_box(scene, fr, u_c - 2.8, u_c + 2.8, y + 0.95, y + 1.04, 1.18, 1.25, "GalvSteelDE")
        emit_face_box(scene, fr, u_c - 2.8, u_c - 2.72, y + 0.06, y + 1.00, 0.05, 1.25, "GalvSteelDE")
        emit_face_box(scene, fr, u_c + 2.72, u_c + 2.8, y + 0.06, y + 1.00, 0.05, 1.25, "GalvSteelDE")
        if fl >= 2:
            # diagonal stair stringer from previous landing
            p0x = fr["p0"][0] + fr["ux"] * (u_c - 2.6) + fr["nx"] * 1.12
            p0z = fr["p0"][1] + fr["uz"] * (u_c - 2.6) + fr["nz"] * 1.12
            p1x = fr["p0"][0] + fr["ux"] * (u_c + 2.5) + fr["nx"] * 1.12
            p1z = fr["p0"][1] + fr["uz"] * (u_c + 2.5) + fr["nz"] * 1.12
            y_prev = y - b.floor_h
            dx, dz, dy = p1x - p0x, p1z - p0z, y - y_prev
            L = math.sqrt(dx * dx + dz * dz + dy * dy)
            if L > 0.2:
                # sloped box approximated via oriented bar at mid-height along horizontal projection
                horiz = math.hypot(dx, dz)
                add_oriented_bar(scene, 0.5 * (p0x + p1x), 0.5 * (y + y_prev), 0.5 * (p0z + p1z),
                                 math.atan2(dz, dx), horiz * 1.03, 0.55, 0.10, "DarkMetalFrameDE")


def add_lfs_drill_tower(scene, wx=1838.0, wz=-5156.0, stats=None, occupied=None):
    """Bespoke 4-storey fire-service drill tower + training apron in LFS yard (verified clear site)."""
    # Safety check
    if scene.is_asphalt(wx, wz) or _covers_asphalt(scene, wx, wz, pad=1.5):
        print("  [skip drill tower] site on asphalt", flush=True)
        return False
    if occupied is not None:
        for bx0, bx1, bz0, bz1 in occupied:
            if bx0 - 2.0 <= wx <= bx1 + 2.0 and bz0 - 2.0 <= wz <= bz1 + 2.0:
                print("  [skip drill tower] overlap building", flush=True)
                return False
    gy = float(footprint_min_ground_y(scene.fsb, wx, wz, footprint_r=4.2))
    # 1. Concrete training apron (terrain-conforming 3x3 grid, 9.6x9.6 m, buried edge)
    R = 4.8
    nx = 3
    ap_top = []
    for ix in range(nx):
        for iz in range(nx):
            xa = wx - R + 2 * R * ix / nx
            xb = wx - R + 2 * R * (ix + 1) / nx
            za = wz - R + 2 * R * iz / nx
            zb = wz - R + 2 * R * (iz + 1) / nx
            pts_w = [(xa, za), (xb, za), (xb, zb), (xa, zb)]
            if not all(not scene.is_asphalt(px, pz) for px, pz in pts_w):
                continue
            ch = 0.07
            lp = [scene.to_local(px, sample_ground_y(scene.fsb, px, pz) + ch, pz) for px, pz in pts_w]
            scene.mesh.add_quad_auto_uv(lp[0], lp[1], lp[2], lp[3], "ConcreteLightDE", force_up=True)
            if ix == 0:
                l0 = scene.to_local(xa, sample_ground_y(scene.fsb, xa, za) + ch - 0.35, za)
                l1 = scene.to_local(xa, sample_ground_y(scene.fsb, xa, zb) + ch - 0.35, zb)
                q0 = scene.to_local(xa, sample_ground_y(scene.fsb, xa, za) + ch, za)
                q1 = scene.to_local(xa, sample_ground_y(scene.fsb, xa, zb) + ch, zb)
                scene.mesh.add_quad_auto_uv(l0, l1, q1, q0, "ConcreteLightDE")
            if ix == nx - 1:
                l0 = scene.to_local(xb, sample_ground_y(scene.fsb, xb, za) + ch - 0.35, za)
                l1 = scene.to_local(xb, sample_ground_y(scene.fsb, xb, zb) + ch - 0.35, zb)
                q0 = scene.to_local(xb, sample_ground_y(scene.fsb, xb, za) + ch, za)
                q1 = scene.to_local(xb, sample_ground_y(scene.fsb, xb, zb) + ch, zb)
                scene.mesh.add_quad_auto_uv(q0, q1, l1, l0, "ConcreteLightDE")

    # 2. Main 5.2m x 5.2m shaft, 4 stories (17.4m tall) + buried skirt
    hw = 2.6
    y_bot = gy - 1.6
    y_top = gy + 17.4
    add_world_box(scene, wx - hw, y_bot, wz - hw, wx + hw, y_top, wz + hw, "brick_red_de", skip_bottom=True)
    # Roof slab + parapet coping + concrete floor bands
    add_world_box(scene, wx - hw - 0.22, y_top, wz - hw - 0.22, wx + hw + 0.22, y_top + 0.42, wz + hw + 0.22, "ConcreteLightDE")
    # Parapet on roof
    add_world_box(scene, wx - hw, y_top + 0.42, wz - hw, wx + hw, y_top + 1.25, wz - hw + 0.28, "brick_red_de")
    add_world_box(scene, wx - hw, y_top + 0.42, wz + hw - 0.28, wx + hw, y_top + 1.25, wz + hw, "brick_red_de")
    add_world_box(scene, wx - hw, y_top + 0.42, wz - hw, wx - hw + 0.28, y_top + 1.25, wz + hw, "brick_red_de")
    add_world_box(scene, wx + hw - 0.28, y_top + 0.42, wz - hw, wx + hw, y_top + 1.25, wz + hw, "brick_red_de")
    # Horizontal concrete string courses every 4.1 m
    for fl in range(1, 4):
        yb = gy + 0.65 + fl * 4.15
        add_world_box(scene, wx - hw - 0.10, yb - 0.16, wz - hw - 0.10, wx + hw + 0.10, yb + 0.16, wz + hw + 0.10, "ConcreteLightDE")

    # 3. Training window/door openings on all 4 faces (4 floors)
    faces = [
        (math.pi, 0.0, 1.0, 0.0),   # South (+z): normal (0,1) in world xz -> wait define as (nx,nz,u_x,u_z)
    ]
    # Define 4 explicit face frames around square
    sq_faces = [
        {"cx": wx, "cz": wz + hw, "nx": 0.0, "nz": 1.0, "ux": -1.0, "uz": 0.0, "L": 5.2},   # South
        {"cx": wx, "cz": wz - hw, "nx": 0.0, "nz": -1.0, "ux": 1.0, "uz": 0.0, "L": 5.2},   # North
        {"cx": wx + hw, "cz": wz, "nx": 1.0, "nz": 0.0, "ux": 0.0, "uz": -1.0, "L": 5.2},   # East
        {"cx": wx - hw, "cz": wz, "nx": -1.0, "nz": 0.0, "ux": 0.0, "uz": 1.0, "L": 5.2},   # West
    ]
    for fi, sq in enumerate(sq_faces):
        p0 = (sq["cx"] + sq["ux"] * (-2.6), sq["cz"] + sq["uz"] * (-2.6))
        fr = {"p0": p0, "ux": sq["ux"], "uz": sq["uz"], "nx": sq["nx"], "nz": sq["nz"], "L": sq["L"]}
        for fl in range(4):
            y_fl = gy + 0.55 + fl * 4.15 + 0.85
            y_c = y_fl + 1.15
            # Concrete training portal frame + tall dark open window
            emit_face_box(scene, fr, 1.55, 3.65, y_fl - 0.12, y_c + 0.16, 0.0, 0.10, "ConcreteLightDE")
            emit_panel(scene, fr, 1.78, 3.42, y_fl + 0.02, y_c - 0.02, 0.125, "THA7WindowAtlasDE", uv_rect=GLASS_UV)
            # window rail / crossbar
            emit_panel(scene, fr, 1.74, 3.46, y_fl + 1.08, y_fl + 1.16, 0.14, "WhiteFrameDE")
            # Floor 1-2 steel training balcony on South & East faces
            if fi in (0, 2) and fl in (1, 2):
                emit_face_box(scene, fr, 1.25, 3.95, y_fl - 0.14, y_fl - 0.03, 0.0, 1.05, "DarkMetalFrameDE")
                # railing top + balusters
                emit_face_box(scene, fr, 1.25, 3.95, y_fl + 0.82, y_fl + 0.90, 0.97, 1.05, "GalvSteelDE")
                for uu in (1.25, 2.15, 3.05, 3.90):
                    emit_face_box(scene, fr, uu, uu + 0.06, y_fl - 0.03, y_fl + 0.86, 0.98, 1.04, "GalvSteelDE")
                # side rails at u=1.25 and 3.95
                emit_face_box(scene, fr, 1.25, 1.32, y_fl - 0.03, y_fl + 0.88, 0.02, 1.04, "GalvSteelDE")
                emit_face_box(scene, fr, 3.88, 3.95, y_fl - 0.03, y_fl + 0.88, 0.02, 1.04, "GalvSteelDE")
    # 4. External steel training stair tower on North side (-z face, frame index 1)
    fr_n = {"p0": (wx - 2.6, wz - hw), "ux": 1.0, "uz": 0.0, "nx": 0.0, "nz": -1.0, "L": 5.2}
    for uu in (0.55, 4.65):
        wx_p = fr_n["p0"][0] + uu
        wz_p = fr_n["p0"][1] - 1.15
        add_world_cyl(scene, wx_p, wz_p, gy - 0.35, gy + 16.6, 0.055, "DarkMetalFrameDE", segs=6, cap_top=False)
    for fl in range(4):
        y = gy + 0.65 + fl * 4.15 + 1.2
        add_world_box(scene, wx - 2.1, y - 0.09, wz - hw - 1.25, wx + 2.1, y + 0.03, wz - hw - 0.05, "DarkMetalFrameDE")
        add_world_box(scene, wx - 2.1, y + 0.85, wz - hw - 1.25, wx + 2.1, y + 0.93, wz - hw - 1.20, "GalvSteelDE")
    # roof radio/observation mast + training davit
    add_world_cyl(scene, wx - 1.4, wz - 1.2, y_top + 0.42, y_top + 6.2, 0.075, "GalvSteelDE", segs=6, cap_top=True)
    add_oriented_bar(scene, wx - 1.4, y_top + 5.5, wz - 1.2, 0.3, 1.6, 0.07, 0.07, "GalvSteelDE")
    add_world_box(scene, wx + 1.2, y_top + 0.42, wz - 0.8, wx + 2.2, y_top + 1.35, wz + 0.2, "DarkMetalFrameDE")
    # Low concrete training wall on apron SE corner (off shaft)
    add_world_box(scene, wx + 2.2, gy + 0.02, wz + 2.4, wx + 4.4, gy + 1.05, wz + 2.70, "concrete_conc")
    if stats is not None:
        stats["drill_tower"] = True
    if occupied is not None:
        occupied.append((wx - 4.2, wx + 4.4, wz - 4.2, wz + 4.2))
    return True


def add_e_south_heroes(scene, by_id, stats, occupied, subset=None):
    """Valley heroes: Kurhessische Getraenke warehouse, Biohotel, community building.
    `subset` selects which heroes to emit so the N/S split blocks stay self-contained."""
    want = set(subset) if subset else {"biohotel", "kulturhaus", "kurhessische"}
    if "kurhessische" in want:
        b = by_id.get("way/171883644")
        if b:
            build_special_building(
                scene, b, 878, "ehero", stats, occupied, depth=1, roof_mode="flat",
                wall_mat="PlasterGreyDE", roof_mat_choice="roof_metal_de", target_h=10.2,
                floor_h=4.35, max_w_per_rect=10, name_prefix="ks068_kurhessische",
                details=dict(shutters=False, sills=True, doors=False, quoins=False,
                             shop=("KURHESSISCHE GETRAENKE", "blue", 3.45), shop_ei=None),
            )
        # Cycle 4: bespoke warehouse facade dressing (blue & white panel bands, loading canopy,
        # steel roll-up doors, roof extractors + bold PIL signage on the two street faces)
        bld = None
        for rec in scene.building_records:
            if getattr(rec, "name", "").endswith("kurhessische_0"):
                bld = rec
                break
        if bld is not None:
            _add_kurhessische_details(scene, bld, stats, occupied)
        else:
            # fallback if OSM record missing: keep hardcoded warehouse
            build_lfs_rects(scene, [
                dict(name="kurhess_getraenke", cx=1990.0, cz=-5310.0, yaw=10.0, L=25.0, W=18.0, h=10.2, floor_h=4.35,
                     wall="PlasterGreyDE", roof_mat="roof_metal_de", frame="GalvSteelDE", pitch=5.5, strip_w=2.4,
                     spandrel=None, band_mat="ConcreteLightDE", pilaster_mat="ConcreteLightDE",
                     door=(1.0, 0.0), door_w=3.2, door_h=3.0, door_mat="GalvSteelDE",
                     roof_boxes=[(2.0, 0.0, 4.0, 3.0, 1.5, "GalvSteelDE")]),
            ], "es", stats, occupied, prefix="ks068_es")
    # Biohotel Wilhelmshoeher Tor (pitched hip hotel + balconies/dormers/canopy/shop sign)
    if "biohotel" in want:
        b = by_id.get("way/196471937")
        if b:
            build_special_building(scene, b, 880, "ehero", stats, occupied, depth=1, roof_mode="hip",
                                   wall_mat="PlasterOchreDE", roof_mat_choice="roof_clay_de", target_h=11.2,
                                   floor_h=3.2, max_w_per_rect=16, is_apt=True, name_prefix="ks068_biohotel",
                                   details=dict(shutters=True, shutter_mat="TimberDarkDE", sills=True, doors=True,
                                                quoins=True, dormers=2, max_dormers=4, chimneys=2, balconies=True,
                                                balcony_w=2.4, balcony_d=1.0, entrance_canopy=True, canopy_w=3.6, canopy_d=1.5,
                                                shop=("BIOHOTEL WILHELMSHOEHER TOR", "green", 3.25), shop_ei=None))
    # way/192461047 large community building (multi-wing pitched)
    if "kulturhaus" in want:
        b = by_id.get("way/192461047")
        if b:
            build_special_building(scene, b, 882, "ehero", stats, occupied, depth=2, roof_mode="hip",
                                   wall_mat="plaster_cream_de", roof_mat_choice="roof_clay_de", target_h=10.0,
                                   floor_h=3.05, max_w_per_rect=11, is_apt=True, max_rects=4,
                                   name_prefix="ks068_way192461047",
                                   details=dict(shutters=False, sills=True, doors=True, quoins=True,
                                                dormers=2, max_dormers=4, chimneys=2, balconies=True,
                                                balcony_w=2.4, balcony_d=1.0, entrance_canopy=True, canopy_w=3.4, canopy_d=1.4,
                                                shop=("KULTURHAUS DRUSELTAL", "red", 3.10), shop_ei=None))


def _add_kurhessische_details(scene, b, stats, occupied):
    """Cycle 4: bold retail/wholesale frontage for Kurhessische Getraenke along Heinrich-Schuetz-Allee.
    Blue/white panel banding, steel bay canopy, roll-up loading doors, blade sign, roof extractors."""
    # Cycle 4b: orient warehouse dressing onto the true street-facing long face
    ei_st = street_facing_ei(scene, b)
    fr_st = b.faces[str(ei_st)]
    alt = [(ei, b.faces[str(ei)]) for ei in range(4) if ei != ei_st]
    alt.sort(key=lambda t: -t[1]["L"])
    ei_s, fr_s = alt[0]
    L = fr_st["L"]
    ub = b.plinth_top_y
    # white kick plinth + bold blue fascia band + white upper band on the long street face
    emit_panel(scene, fr_st, 0.0, L, ub, ub + 0.85, 0.085, "FireBayWhiteDE")
    emit_panel(scene, fr_st, 0.0, L, ub + 0.85, ub + 1.15, 0.10, "KurhessBlueDE")
    emit_panel(scene, fr_st, 0.0, L, b.eave_y - 1.05, b.eave_y - 0.25, 0.095, "KurhessBlueDE")
    emit_panel(scene, fr_st, 0.0, L, b.eave_y - 0.25, b.eave_y + 0.03, 0.11, "ConcreteLightDE")
    # large glazed showroom band + loading docks on street face
    n_bay = max(3, int(round(L / 6.5)))
    bay_w = (L - 2.2) / n_bay
    for k in range(n_bay):
        uc = 1.1 + bay_w * (k + 0.5)
        if k % 2 == 0:
            # tall glazed display window (2-pane)
            emit_face_box(scene, fr_st, uc - bay_w * 0.42, uc + bay_w * 0.42, ub + 1.20, ub + 3.70, 0.0, 0.085, "DarkMetalFrameDE")
            emit_panel(scene, fr_st, uc - bay_w * 0.36, uc + bay_w * 0.36, ub + 1.30, ub + 3.60, 0.115, "THA7WindowAtlasDE", uv_rect=GLASS_UV)
            emit_panel(scene, fr_st, uc - 0.04, uc + 0.04, ub + 1.30, ub + 3.60, 0.135, "KurhessBlueDE")
        else:
            # steel roll-up loading door with hazard chevron bars
            emit_face_box(scene, fr_st, uc - bay_w * 0.40, uc + bay_w * 0.40, ub + 0.06, ub + 3.35, 0.0, 0.085, "ConcreteLightDE")
            emit_panel(scene, fr_st, uc - bay_w * 0.34, uc + bay_w * 0.34, ub + 0.12, ub + 3.25, 0.11, "GalvSteelDE")
            emit_panel(scene, fr_st, uc - bay_w * 0.34, uc + bay_w * 0.34, ub + 3.25, ub + 3.55, 0.12, "TrainingYellowFrameDE")
            for sy in (0.9, 1.8, 2.7):
                emit_panel(scene, fr_st, uc - bay_w * 0.32, uc + bay_w * 0.32, ub + sy - 0.03, ub + sy + 0.03, 0.125, "DarkMetalFrameDE")
    # loading canopy slab across street face (depth 1.65m, off asphalt auto-clamped)
    add_entrance_canopy(scene, b, ei_st, L * 0.5, width=min(L - 1.0, 21.0), depth=1.65, y_drop=1.05,
                        mat="DarkMetalFrameDE", fascia_mat="KurhessBlueDE", with_posts=True)
    # second long side / end wall: blue banding + slim white stripe + glazed showroom bays (no blank grey slab)
    Ls = fr_s["L"]
    emit_panel(scene, fr_s, 0.0, Ls, ub, ub + 0.9, 0.085, "KurhessBlueDE")
    emit_panel(scene, fr_s, 0.0, Ls, ub + 0.9, ub + 1.15, 0.105, "FireBayWhiteDE")
    emit_panel(scene, fr_s, 0.0, Ls, ub + 3.85, ub + 4.25, 0.10, "KurhessBlueDE")
    emit_panel(scene, fr_s, 0.0, Ls, b.eave_y - 1.0, b.eave_y - 0.25, 0.095, "KurhessBlueDE")
    n_sw = max(2, int(round((Ls - 2.4) / 4.6)))
    sw_w = (Ls - 2.4) / n_sw
    for k_ in range(n_sw):
        uc = 1.2 + sw_w * (k_ + 0.5)
        emit_face_box(scene, fr_s, uc - sw_w * 0.38, uc + sw_w * 0.38, ub + 1.45, ub + 3.65, 0.0, 0.085, "DarkMetalFrameDE")
        emit_panel(scene, fr_s, uc - sw_w * 0.32, uc + sw_w * 0.32, ub + 1.55, ub + 3.55, 0.115, "THA7WindowAtlasDE", uv_rect=GLASS_UV)
        emit_panel(scene, fr_s, uc - 0.05, uc + 0.05, ub + 1.55, ub + 3.55, 0.135, "KurhessBlueDE")
    # large PIL signboards
    try:
        key1 = scene.mat_bank.make_shop_sign_tex("KURHESSISCHE GETRAENKE", bg_rgb=(24, 62, 132), fg_rgb=(246, 246, 240))
        key2 = scene.mat_bank.make_shop_sign_tex("GETRAENKE SERVICE KASSEL", bg_rgb=(238, 236, 228), fg_rgb=(24, 62, 132))
        um = Ls * 0.5
        emit_panel(scene, fr_s, um - 4.2, um + 4.2, ub + 4.55, ub + 5.65, 0.13, "ShopFasciaDarkDE")
        emit_panel(scene, fr_s, um - 4.0, um + 4.0, ub + 4.65, ub + 5.55, 0.16, key1)
        um2 = L * 0.5
        emit_panel(scene, fr_st, um2 - 3.6, um2 + 3.6, b.eave_y - 2.4, b.eave_y - 1.35, 0.14, "ShopFasciaDarkDE")
        emit_panel(scene, fr_st, um2 - 3.4, um2 + 3.4, b.eave_y - 2.3, b.eave_y - 1.45, 0.17, key1)
        emit_panel(scene, fr_st, um2 - 2.4, um2 + 2.4, ub + 1.35, ub + 2.05, 0.14, key2)
    except Exception as e:
        print("  [kurhess sign err]", e, flush=True)
    # hanging blade sign at the north-west corner of the south wall
    px = fr_s["p0"][0] + fr_s["ux"] * (Ls - 0.6) + fr_s["nx"] * 0.90
    pz = fr_s["p0"][1] + fr_s["uz"] * (Ls - 0.6) + fr_s["nz"] * 0.90
    if not _covers_asphalt(scene, px, pz, pad=0.4):
        add_world_box(scene, px - 0.08, ub + 4.95, pz - 0.08, px + 0.08, ub + 5.10, pz + 0.08, "DarkMetalFrameDE")
        add_world_box(scene, px - 0.22, ub + 4.05, pz - 0.05, px + 0.22, ub + 4.95, pz + 0.05, "KurhessBlueDE")
        add_world_box(scene, px - 0.30, ub + 4.15, pz - 0.075, px + 0.30, ub + 4.85, pz + 0.075, "FireBayWhiteDE")
    # roof extractors + vent boxes
    ccx, ccz = poly_centroid([(float(p[0]), float(p[1])) for p in b.footprint])
    y_r = b.eave_y + 0.10
    for ox, oz, w, d in ((-6.0, -1.5, 2.2, 1.8), (0.5, 2.0, 2.4, 1.6), (6.5, -0.8, 1.8, 1.8)):
        add_world_box(scene, ccx + ox - w * 0.5, y_r, ccz + oz - d * 0.5, ccx + ox + w * 0.5, y_r + 1.15, ccz + oz + d * 0.5, "GalvSteelDE")
        add_world_cyl(scene, ccx + ox, ccz + oz, y_r + 1.15, y_r + 1.70, 0.34, "DarkMetalFrameDE", segs=8, cap_top=True)
    # stacked beverage crates outside loading docks (strictly off asphalt / clear of buildings)
    for i, ox in enumerate((4.2, 6.0)):
        qx = fr_s["p0"][0] + fr_s["ux"] * ox + fr_s["nx"] * 1.45
        qz = fr_s["p0"][1] + fr_s["uz"] * ox + fr_s["nz"] * 1.45
        if _covers_asphalt(scene, qx, qz, pad=0.60):
            continue
        blocked = False
        for rec in occupied:
            if rec[0] - 0.6 <= qx <= rec[1] + 0.6 and rec[2] - 0.6 <= qz <= rec[3] + 0.6:
                blocked = True
                break
        if blocked:
            continue
        gy = float(footprint_min_ground_y(scene.fsb, qx, qz, footprint_r=0.75)) - 0.10
        add_world_box(scene, qx - 0.55, gy, qz - 0.42, qx + 0.55, gy + 0.85, qz + 0.42, "KurhessBlueDE")
        add_world_box(scene, qx - 0.48, gy + 0.85, qz - 0.36, qx + 0.48, gy + 1.12, qz + 0.36, "KurhessPanelDE")
        if i == 0:
            add_world_box(scene, qx - 0.55, gy, qz - 1.35, qx + 0.55, gy + 0.85, qz - 0.50, "KurhessBlueDE")
    stats["heroes"] = stats.get("heroes", 0)



def add_trailhead_board(scene, x, z, yaw_deg, title, subtitle, occupied=None, stats=None):
    """Cycle 4: large framed trailhead map board (2.8m wide x 1.7m tall) on two timber posts.
    PIL-generated NSG trail-map panel texture, pitched timber cap roof, buried posts (0 grounded)."""
    import hashlib
    from PIL import Image, ImageDraw
    from mapkit.core import _load_font, _draw_centered, _save_baseline_jpeg
    if _covers_asphalt(scene, x, z, pad=0.55):
        return False
    if occupied is not None:
        for bx0, bx1, bz0, bz1 in occupied:
            if bx0 - 0.9 <= x <= bx1 + 0.9 and bz0 - 0.9 <= z <= bz1 + 0.9:
                return False
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)
    tx, tz = -sa, ca
    gy = float(footprint_min_ground_y(scene.fsb, x, z, footprint_r=1.7))
    # --- PIL trail map panel texture (512x320) ---
    key = "ShopSign_TrailMap_" + hashlib.md5((title + "|" + subtitle).encode("utf-8")).hexdigest()[:10]
    path = os.path.join(scene.mat_bank.cache_dir, f"mk_{key}.jpg")
    scene.mat_bank._proc_files[key] = path
    if not os.path.exists(path):
        W, H = 512, 280
        im = Image.new("RGB", (W, H), (238, 235, 222))
        dr = ImageDraw.Draw(im)
        # header band
        dr.rectangle([0, 0, W, 58], fill=(22, 72, 42))
        _draw_centered(dr, (8, 2, W - 8, 58), title[:26], _load_font(30), (246, 245, 236))
        # map field: light green NSG area + wood polygons + tan paths + blue viewpoint
        dr.rectangle([14, 66, W - 14, H - 42], fill=(205, 218, 186), outline=(60, 78, 54), width=3)
        dr.rectangle([34, 82, 190, 160], fill=(162, 190, 132))
        dr.rectangle([310, 174, 470, 222], fill=(158, 186, 128))
        dr.polygon([(250, 84), (300, 140), (230, 178), (196, 122)], fill=(170, 196, 140))
        # paths
        dr.line([(60, 214), (170, 180), (260, 172), (350, 148), (450, 100)], fill=(176, 128, 74), width=7)
        dr.line([(170, 180), (210, 118), (260, 84)], fill=(176, 128, 74), width=5)
        dr.line([(350, 148), (400, 206), (470, 214)], fill=(176, 128, 74), width=5)
        dr.ellipse([252, 162, 272, 182], fill=(30, 86, 168), outline=(255, 255, 255), width=2)
        dr.rectangle([278, 164, 370, 182], fill=(246, 246, 240), outline=(30, 86, 168), width=1)
        dr.text((284, 165), "STANDORT", fill=(30, 86, 168), font=_load_font(13))
        # small legend blocks
        dr.rectangle([30, 196, 48, 210], fill=(22, 72, 42))
        dr.text((54, 196), "RUNDWEG", fill=(34, 44, 34), font=_load_font(13, False))
        dr.rectangle([30, 218, 48, 232], fill=(205, 218, 186), outline=(60, 78, 54))
        dr.text((54, 218), "NSG WEIDE", fill=(34, 44, 34), font=_load_font(13, False))
        # footer band
        dr.rectangle([0, H - 40, W, H], fill=(32, 48, 34))
        _draw_centered(dr, (8, H - 39, W - 8, H - 1), subtitle[:38], _load_font(19), (244, 242, 232))
        _save_baseline_jpeg(im, path, quality=86)
    def W3(u, y, d):
        return scene.to_local(x + tx * u + ca * d, y, z + tz * u + sa * d)
    def quad_face(pts_w, mat, uvs, out_x, out_z):
        lp = [scene.to_local(*p) for p in pts_w]
        e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
        e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1], lp[3][2] - lp[0][2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fnz = e1[0] * e2[1] - e1[1] * e2[0]
        if fnx * out_x + fnz * (-out_z) < 0.0:
            lp = [lp[1], lp[0], lp[3], lp[2]]
            uvs = [uvs[1], uvs[0], uvs[3], uvs[2]]
        idxs = [scene.mesh.add_vert(*q) for q in lp]
        scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)
    # two heavy timber posts (buried 0.50m)
    for sgn in (-1.0, 1.0):
        px, pz = x + tx * sgn * 1.22, z + tz * sgn * 1.22
        add_world_box(scene, px - 0.085, gy - 0.50, pz - 0.085, px + 0.085, gy + 2.62, pz + 0.085, "TimberOakDE")
        add_world_box(scene, px - 0.11, gy - 0.42, pz - 0.11, px + 0.11, gy + 0.12, pz + 0.11, "ConcreteLightDE")
    # timber backing board (2.86w x 1.72h) + pitch roof cap
    add_oriented_bar(scene, x - ca * 0.05, gy + 1.66, z - sa * 0.05, a + math.pi * 0.5, 2.86, 0.10, 1.72, "TimberWeatheredDE")
    add_oriented_bar(scene, x, gy + 2.66, z, a + math.pi * 0.5, 3.25, 0.52, 0.09, "roof_clay_de")
    add_oriented_bar(scene, x - ca * 0.22, gy + 2.78, z - sa * 0.22, a + math.pi * 0.5, 3.30, 0.16, 0.10, "TimberOakDE")
    # map panel quad facing (ca, sa), fills the backing board frame (2.60 x 1.42 m)
    d_f = 0.018
    my0, my1 = gy + 1.06, gy + 2.46
    p00 = (x + tx * (-1.30) + ca * d_f, my0, z + tz * (-1.30) + sa * d_f)
    p10 = (x + tx * 1.30 + ca * d_f, my0, z + tz * 1.30 + sa * d_f)
    p01 = (x + tx * (-1.30) + ca * d_f, my1, z + tz * (-1.30) + sa * d_f)
    p11 = (x + tx * 1.30 + ca * d_f, my1, z + tz * 1.30 + sa * d_f)
    quad_face((p00, p10, p11, p01), key, [(0, 0), (1, 0), (1, 1), (0, 1)], ca, sa)
    # small yellow trail marker badge
    add_oriented_bar(scene, x + tx * 1.40, gy + 2.30, z + tz * 1.40, a + math.pi * 0.5, 0.16, 0.12, 0.46, "TrainingYellowFrameDE")
    if occupied is not None:
        occupied.append((x - 1.55, x + 1.55, z - 1.55, z + 1.55))
    if stats is not None:
        stats["trailhead_boards"] = stats.get("trailhead_boards", 0) + 1
    return True


def add_freilandlabor_hero(scene, by_id, stats, occupied):
    """Dönche Freilandlabor hut + large framed trailhead board (east block B12)."""
    b = by_id.get("way/223576871")
    if b:
        build_special_building(scene, b, 881, "ehero", stats, occupied, depth=0, roof_mode="gable",
                               wall_mat="TimberDarkDE", roof_mat_choice="roof_clay_de", target_h=4.8,
                               floor_h=2.55, max_w_per_rect=8, name_prefix="ks068_freilandlabor",
                               details=dict(shutters=True, shutter_mat="ShutterGreenDE", sills=True, doors=True, chimneys=1))
    # Cycle 4: large framed trailhead map board at Freilandlabor (verified flat clear ground)
    add_trailhead_board(scene, 1936.0, -4790.0, 0.0, "FREILANDLABOR DOENCHE", "NSG RUNDWEG  |  WEIDEPROJEKT",
                        occupied=occupied, stats=stats)


def add_lfs_north_heroes(scene, by_id, stats, occupied, include_freiland=False):
    """B8 LFS main complex (relation 5586226), K3oq/oZ/on/or, fire station, service bldg, drill tower, Freilandlabor."""
    wings = [
        dict(name="lfs_wsw", cx=1734.0, cz=-5182.5, yaw=-3.8, L=55.0, W=25.0, h=10.65, floor_h=3.15,
             wall="brick_red_de", roof_mat="roof_slate_de", frame="WhiteFrameDE", pitch=5.4, strip_w=2.1,
             spandrel="ConcreteLightDE", band_mat="plaster_warm_de", pilaster_mat="plaster_warm_de",
             roof_boxes=[(-10.0, 0.0, 4.5, 3.2, 1.8, "ConcreteLightDE")]),
        dict(name="lfs_spine", cx=1760.6, cz=-5151.5, yaw=89.5, L=36.0, W=10.5, h=10.65, floor_h=3.15,
             wall="plaster_warm_de", roof_mat="roof_slate_de", frame="WhiteFrameDE", pitch=5.0, strip_w=1.9,
             spandrel="ConcreteLightDE", band_mat="brick_red_de", pilaster_mat="brick_red_de"),
        dict(name="lfs_north", cx=1755.0, cz=-5118.5, yaw=-2.5, L=92.0, W=14.5, h=10.65, floor_h=3.15,
             wall="brick_red_de", roof_mat="roof_slate_de", frame="DarkMetalFrameDE", pitch=5.2, strip_w=2.2,
             spandrel="ConcreteLightDE", band_mat="ConcreteLightDE", pilaster_mat="ConcreteLightDE",
             door=(0.0, -1.0), portal_mat="DarkMetalFrameDE", door_w=3.0, door_h=2.7,
             door_mat="DarkMetalFrameDE", canopy=(0.0, -1.0, 0.5, 5.2, 1.6, "DarkMetalFrameDE", "ConcreteLightDE"),
             roof_boxes=[(-24.0, 0.0, 6.0, 3.0, 2.0, "ConcreteLightDE"), (18.0, 0.0, 5.0, 2.8, 1.6, "GalvSteelDE")]),
        dict(name="lfs_east", cx=1795.0, cz=-5180.0, yaw=0.0, L=24.0, W=20.0, h=10.0, floor_h=3.0,
             wall="plaster_warm_de", roof_mat="concrete_conc", frame="WhiteFrameDE", pitch=5.0, strip_w=1.8,
             spandrel="ConcreteLightDE", band_mat="brick_red_de", pilaster_mat="brick_red_de"),
        dict(name="lfs_se", cx=1780.0, cz=-5200.0, yaw=0.0, L=28.0, W=24.0, h=10.65, floor_h=3.15,
             wall="brick_red_de", roof_mat="roof_slate_de", frame="WhiteFrameDE", pitch=5.4, strip_w=2.1,
             spandrel="ConcreteLightDE", band_mat="ConcreteLightDE", pilaster_mat="ConcreteLightDE",
             roof_boxes=[(0.0, 0.0, 4.0, 3.0, 1.8, "ConcreteLightDE")]),
        dict(name="k3oq_west", cx=1727.0, cz=-5119.0, yaw=-8.0, L=48.0, W=20.0, h=21.06, floor_h=3.35,
             wall="brick_red_de", roof_mat="roof_slate_de", frame="WhiteFrameDE", pitch=5.6, strip_w=2.2,
             spandrel="ConcreteLightDE", band_mat="ConcreteLightDE", pilaster_mat="ConcreteLightDE",
             roof_boxes=[(-8.0, 0.0, 5.5, 3.0, 2.2, "ConcreteLightDE"), (10.0, 2.0, 4.0, 2.6, 1.8, "GalvSteelDE")]),
        dict(name="k3oq_east", cx=1781.0, cz=-5127.0, yaw=-11.0, L=46.0, W=25.0, h=21.06, floor_h=3.35,
             wall="plaster_warm_de", roof_mat="roof_slate_de", frame="WhiteFrameDE", pitch=5.6, strip_w=2.2,
             spandrel="ConcreteLightDE", band_mat="brick_red_de", pilaster_mat="brick_red_de",
             roof_boxes=[(4.0, 0.0, 5.0, 3.2, 2.0, "ConcreteLightDE")]),
        dict(name="k3oz", cx=1725.0, cz=-5182.0, yaw=-3.0, L=42.0, W=34.0, h=11.3, floor_h=3.45,
             wall="plaster_warm_de", roof_mat="concrete_conc", frame="WhiteFrameDE", pitch=5.6, strip_w=2.3,
             spandrel="ConcreteLightDE", band_mat="brick_red_de", pilaster_mat="brick_red_de",
             roof_boxes=[(0.0, 0.0, 6.0, 4.0, 1.8, "ConcreteLightDE")]),
        dict(name="k3on", cx=1768.0, cz=-5177.0, yaw=0.0, L=29.0, W=15.0, h=18.31, floor_h=3.50,
             wall="plaster_cream_de", roof_mat="roof_slate_de", frame="DarkMetalFrameDE", pitch=5.0, strip_w=1.9,
             spandrel="ConcreteLightDE", band_mat="brick_red_de", pilaster_mat="brick_red_de",
             roof_boxes=[(0.0, 0.0, 3.6, 2.8, 1.8, "GalvSteelDE")]),
        dict(name="k3or", cx=1751.0, cz=-5176.0, yaw=0.0, L=9.0, W=13.0, h=16.18, floor_h=3.05,
             wall="brick_red_de", roof_mat="roof_slate_de", frame="WhiteFrameDE", pitch=3.4, strip_w=1.4,
             spandrel=None, band_mat="ConcreteLightDE", pilaster_mat="ConcreteLightDE"),
        dict(name="fire_station", cx=1865.9, cz=-5207.5, yaw=0.0, L=54.0, W=19.0, h=10.65, floor_h=3.15,
             wall="brick_red_de", roof_mat="roof_slate_de", frame="WhiteFrameDE", pitch=5.6, strip_w=2.0,
             spandrel=None, band_mat="ConcreteLightDE", pilaster_mat="ConcreteLightDE",
             roof_boxes=[(0.0, 0.0, 4.0, 2.8, 1.4, "GalvSteelDE")]),
        # small LFS service building way/241925929
        dict(name="lfs_service", cx=1846.0, cz=-5135.5, yaw=0.0, L=15.0, W=10.5, h=9.5, floor_h=3.2,
             wall="brick_red_de", roof_mat="roof_slate_de", frame="WhiteFrameDE", pitch=4.5, strip_w=1.7,
             spandrel=None, band_mat="ConcreteLightDE", pilaster_mat="ConcreteLightDE"),
    ]
    build_lfs_rects(scene, wings, "n", stats, occupied, prefix="ks068_n")
    # Fire station: 4 red vehicle-bay doors + steel portal frames + red steel canopy band
    for b in scene.building_records:
        if getattr(b, "name", "").endswith("fire_station"):
            # Cycle 4: vehicle bay doors moved to the north face (+z, facing the road & forecourt)
            fr = face_by_normal(b, 0.0, 1.0)
            # Cycle 9: base bay doors on actual north-face ground (plinth_top_y=264.0 lies ~1.4 m
            # below the north forecourt at ~265.3 m) and raise the canopy above the bay headers
            # (white soffit) so the white/glazed sectional doors are fully visible & unshadowed.
            for k in range(4):
                uc = 9.0 + 10.5 * k
                bx_ = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * 0.5
                bz_ = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * 0.5
                gy_b = float(sample_ground_y(scene.fsb, bx_, bz_)) + 0.08
                # red portal surround + bright white/glazed sectional bay door
                emit_face_box(scene, fr, uc - 2.46, uc + 2.46, gy_b - 0.12, gy_b + 3.34, 0.0, 0.078, "RedSteelDE")
                emit_panel(scene, fr, uc - 2.28, uc + 2.28, gy_b, gy_b + 3.18, 0.102, "FireBayWhiteDE")
                # 4 glazed vision panes across the upper third of each white bay door
                for gw in range(4):
                    gx0 = uc - 2.06 + gw * 1.04
                    gx1 = gx0 + 0.92
                    emit_panel(scene, fr, gx0 - 0.05, gx1 + 0.05, gy_b + 1.56, gy_b + 2.76, 0.118, "DarkMetalFrameDE")
                    emit_panel(scene, fr, gx0, gx1, gy_b + 1.63, gy_b + 2.69, 0.132, "THA7WindowAtlasDE", uv_rect=GLASS_UV)
                # bright white jambs + yellow flashing header + yellow kick bar
                emit_panel(scene, fr, uc - 2.42, uc - 2.28, gy_b, gy_b + 3.18, 0.118, "FireBayWhiteDE")
                emit_panel(scene, fr, uc + 2.28, uc + 2.42, gy_b, gy_b + 3.18, 0.118, "FireBayWhiteDE")
                emit_panel(scene, fr, uc - 2.24, uc + 2.24, gy_b + 3.18, gy_b + 3.38, 0.132, "TrainingYellowFrameDE")
                emit_panel(scene, fr, uc - 2.28, uc + 2.28, gy_b, gy_b + 0.22, 0.122, "TrainingYellowFrameDE")
                for ry in (0.54, 1.04, 1.52, 2.94):
                    emit_panel(scene, fr, uc - 2.20, uc + 2.20, gy_b + ry - 0.035, gy_b + ry + 0.035, 0.128, "DarkMetalFrameDE")
            # Canopy sits just above the highest bay header (forecourt slopes ~2.2 m across 54 m)
            gy_bays = []
            for k in range(4):
                uc = 9.0 + 10.5 * k
                bx_ = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * 0.5
                bz_ = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * 0.5
                gy_bays.append(float(sample_ground_y(scene.fsb, bx_, bz_)) + 0.08)
            gy_mid = float(sample_ground_y(scene.fsb, fr["p0"][0] + fr["ux"] * 27.0, fr["p0"][1] + fr["uz"] * 27.0))
            y_can = max(gy_bays) + 3.62
            y_drop_c = y_can - (b.plinth_top_y + 2.75)
            add_entrance_canopy(scene, b, 0, 27.0, width=45.0, depth=1.18, y_drop=y_drop_c, mat="FireBayWhiteDE",
                                fascia_mat="RedSteelDE", with_posts=True)
            # white header soffit strip on outer canopy edge
            emit_panel(scene, fr, 4.4, 49.6, y_can - 0.22, y_can - 0.04, 1.21, "FireBayWhiteDE")
            # unit-number bands on the wall above the canopy (bright white plaques on dark backing)
            for k in range(4):
                uc = 9.0 + 10.5 * k
                emit_panel(scene, fr, uc - 1.35, uc + 1.35, y_can + 0.24, y_can + 0.86, 0.115, "ShopFasciaDarkDE")
                emit_panel(scene, fr, uc - 0.45, uc + 0.45, y_can + 0.38, y_can + 0.72, 0.145, "FireBayWhiteDE")
            # Cycle 5/9: large red/white school identification sign above bays (raised above canopy)
            try:
                skey = scene.mat_bank.make_shop_sign_tex("LANDESFEUERWEHRSCHULE", bg_rgb=(132, 22, 18), fg_rgb=(248, 244, 236))
                emit_face_box(scene, fr, 21.6, 32.4, b.plinth_top_y + 6.55, b.plinth_top_y + 8.82, 0.0, 0.14, "ConcreteLightDE")
                emit_face_box(scene, fr, 21.8, 32.2, b.plinth_top_y + 6.75, b.plinth_top_y + 8.62, 0.0, 0.16, "ShopFasciaDarkDE")
                emit_panel(scene, fr, 22.0, 32.0, b.plinth_top_y + 6.95, b.plinth_top_y + 8.42, 0.185, skey)
                for uu_ in (26.95, 27.05):
                    pass
            except Exception as e:
                print("  [lfs sign err]", e, flush=True)
    # Bespoke LFS drill tower in open training yard
    add_lfs_drill_tower(scene, wx=1838.0, wz=-5156.0, stats=stats, occupied=occupied)
    # Freilandlabor Doenche lives in the east Doenche block (ks068_ne_doenche_east);
    # kept here only when explicitly requested.
    if include_freiland:
        b = by_id.get("way/223576871")
        if b:
            build_special_building(scene, b, 881, "ehero", stats, occupied, depth=0, roof_mode="gable",
                                   wall_mat="TimberDarkDE", roof_mat_choice="roof_clay_de", target_h=4.8,
                                   floor_h=2.55, max_w_per_rect=8, name_prefix="ks068_freilandlabor",
                                   details=dict(shutters=True, shutter_mat="ShutterGreenDE", sills=True, doors=True, chimneys=1))


# ---------------------------------------------------------------------------
# Street details / planting
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# Cycle 3: continuous curbed sidewalks, shop signs, parking cars, Doenche + LFS yard
# ---------------------------------------------------------------------------

SW_PRIO_NAMES = [
    "Druseltalstra", "Im Druseltal", "Konrad-Adenauer", "Elgersh", "Kuhberg", "Kaulenberg",
    "Ahrensberg", "Dachsberg", "Brasselsbergstr", "Nordsh", "Im Rosental", "Am N\u00f6ssel", "Am Noessel",
    "Stiegelwiesen", "Bl\u00fctenweg", "Bluetenweg", "Zeche-Marie", "Heinrich-Sch",
    "Leonhard-Lechner", "Johann-Hermann", "Praetorius", "Monteverdi", "Firnsbach", "Schauenburg",
    "Hunrod", "Niederwald", "Hirzstein", "D\u00f6ncheweg", "Doencheweg",
    "An den Vogelwiesen", "Vogelwiesen", "Siedlerweg", "Am Eichelgarten", "Holzgarten",
    "Hugo-Preu", "Heinrich-Albert", "Go\u00dfmann", "Gossmann", "Mozart", "Schubert",
]


def _norm_street_name(s):
    return (s or "").replace("\u00e4", "ae").replace("\u00f6", "oe").replace("\u00fc", "ue").replace("\u00df", "ss")


def build_osm_road_points():
    pts = []
    for st in OSM_STREETS:
        nm = _norm_street_name(st.get("name") or "")
        hw = st.get("highway") or ""
        if not nm or hw in ("footway", "path", "track", "steps", "cycleway", "service", "pedestrian"):
            continue
        for p in (st.get("geometry_world") or []):
            try:
                x, z = float(p[0]), float(p[1])
            except Exception:
                continue
            if 370.0 <= x <= 2230.0 and -5680.0 <= z <= -4320.0:
                pts.append((round(x / 6.0) * 6.0, round(z / 6.0) * 6.0))
    seen = set()
    out = []
    for q in pts:
        if q not in seen:
            seen.add(q)
            out.append(q)
    return out


def _scan_street_sidewalks(scene, rects, occupied, width=2.15, max_clear=3.0, pad=0.09):
    """Scan named OSM road centerlines: find verified off-asphalt clear bands on both sides,
    produce contiguous sidewalk candidate runs (1m-resampled) with outward test normals."""
    fsb = scene.fsb
    rect_box = rects[0]
    rx0, rx1, rz0, rz1 = rect_box
    runs_out = []
    for st in OSM_STREETS:
        nm = _norm_street_name(st.get("name") or "")
        hw = st.get("highway") or ""
        if not nm or hw in ("footway", "path", "track", "steps", "cycleway", "service", "pedestrian"):
            continue
        if not any(nm.startswith(p) for p in SW_PRIO_NAMES):
            continue
        g = []
        for p in (st.get("geometry_world") or []):
            try:
                g.append((float(p[0]), float(p[1])))
            except Exception:
                continue
        if len(g) < 2:
            continue
        xs = [p[0] for p in g]
        zs = [p[1] for p in g]
        if max(xs) < rx0 - 8 or min(xs) > rx1 + 8 or max(zs) < rz0 - 8 or min(zs) > rz1 + 8:
            continue
        # densify centerline at ~2.0m spacing
        dense = []
        for i in range(len(g) - 1):
            ax, az = g[i]
            bx, bz = g[i + 1]
            L = math.hypot(bx - ax, bz - az)
            if L < 0.4:
                continue
            nn = max(1, int(math.ceil(L / 2.0)))
            for k in range(nn):
                dense.append((ax + (bx - ax) * k / nn, az + (bz - az) * k / nn))
        dense.append((g[-1][0], g[-1][1]))
        nd = len(dense)
        if nd < 4:
            continue
        for side in (1.0, -1.0):
            cand = []
            lastp = None
            cur = []
            for i, (x, z) in enumerate(dense):
                i0 = max(0, i - 1)
                i1 = min(nd - 1, i + 1)
                tx, tz = dense[i1][0] - dense[i0][0], dense[i1][1] - dense[i0][1]
                tl = math.hypot(tx, tz)
                pick = None
                if tl > 1e-6:
                    nx, nz = -tz / tl * side, tx / tl * side
                    if inr_rect(x, z, rect_box, 1.0) or inr_rect(x + nx * 4.0, z + nz * 4.0, rect_box, 1.0):
                        # scan from centerline outward to last asphalt sample on this side
                        last = None
                        if fsb.has_asphalt(x, z):
                            last = 0.0
                        s = 0.0
                        while s < max_clear + 13.0:
                            s += 0.35
                            if fsb.has_asphalt(x + nx * s, z + nz * s):
                                last = s
                        if last is not None and 0.5 <= last <= max_clear + 11.5:
                            for extra in (0.34, 0.46, 0.60, 0.76, 0.95):
                                de = last + extra
                                good = True
                                for dd in (-0.03, 0.06, 0.22, 0.60, 1.05, 1.60, width + 0.02, width + 0.12):
                                    qx, qz = x + nx * (de + dd), z + nz * (de + dd)
                                    if not inr_rect(qx, qz, rect_box, 0.30):
                                        good = False
                                        break
                                    if fsb.has_asphalt_pad(qx, qz, pad=pad, eps=0.0):
                                        good = False
                                        break
                                    for bx0, bx1, bz0, bz1 in occupied:
                                        if bx0 - 0.40 <= qx <= bx1 + 0.40 and bz0 - 0.40 <= qz <= bz1 + 0.40:
                                            good = False
                                            break
                                    if not good:
                                        break
                                if good:
                                    pick = (x + nx * de, z + nz * de, nx, nz)
                                    break
                if pick is not None:
                    if lastp is not None and math.hypot(pick[0] - lastp[0], pick[1] - lastp[1]) > 4.6:
                        if len(cur) >= 5:
                            runs_out.append((nm, list(reversed(cur)) if side < 0 else cur))
                        cur = []
                    cur.append(pick)
                    lastp = pick
                else:
                    if len(cur) >= 5:
                        runs_out.append((nm, list(reversed(cur)) if side < 0 else cur))
                    cur = []
                    lastp = None
            if len(cur) >= 5:
                runs_out.append((nm, list(reversed(cur)) if side < 0 else cur))
    return runs_out


def inr_rect(x, z, rect, margin=0.0):
    x0, x1, z0, z1 = rect
    return x0 + margin <= x <= x1 - margin and z0 + margin <= z <= z1 - margin


def _resample_run_uniform(run, spacing=1.0):
    pts = [(p[0], p[1]) for p in run]
    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    total = cum[-1]
    if total < spacing * 1.5:
        return []
    ns = int(round(total / spacing))
    out = []
    for k in range(ns + 1):
        s = k * total / ns
        j = 0
        while j < len(cum) - 2 and cum[j + 1] < s:
            j += 1
        seg = max(1e-9, cum[j + 1] - cum[j])
        t = max(0.0, min(1.0, (s - cum[j]) / seg))
        out.append((pts[j][0] + (pts[j + 1][0] - pts[j][0]) * t,
                    pts[j][1] + (pts[j + 1][1] - pts[j][1]) * t))
    return out


def _smoothed_sidewalk_profile(fsb, pts, curb_h=0.115, max_slope=0.024):
    """Terrain-hugging baseline profile (max_ground, buried-skirt safe) with slope clamped
    to <= max_slope (m/m) so granite curb audit bins (<=0.04m step / <=0.08 1/m curv) pass."""
    n = len(pts)
    ds = [0.0]
    for i in range(1, n):
        ds.append(ds[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    gy = []
    for (x, z) in pts:
        vals = []
        for ox, oz in ((0.0, 0.0), (0.25, 0.25), (-0.25, 0.25), (0.25, -0.25), (-0.25, -0.25)):
            vals.append(float(fsb.surface_y(x + ox, z + oz, mode="max_ground")))
        gy.append(max(vals))
    # smooth with 2 passes of 3-point average (keeps terrain slope but removes spikes)
    g = list(gy)
    for _ in range(2):
        ng = list(g)
        for i in range(1, n - 1):
            ng[i] = 0.25 * g[i - 1] + 0.5 * g[i] + 0.25 * g[i + 1]
        g = ng
    # slope clamp along arc length (<= max_slope so 1m curb audit bins are smooth, <=0.04m step)
    max_slope = float(max_slope)
    y = list(g)
    ds_ = ds
    for i in range(1, n):
        d = max(1e-6, ds[i] - ds[i - 1])
        lo, hi = y[i - 1] - max_slope * d, y[i - 1] + max_slope * d
        y[i] = max(lo, min(hi, y[i]))
    for i in range(n - 2, -1, -1):
        d = max(1e-6, ds[i + 1] - ds[i])
        lo, hi = y[i + 1] - max_slope * d, y[i + 1] + max_slope * d
        y[i] = max(lo, min(hi, y[i]))
    # final gentle smoothing preserve max_slope
    for _ in range(2):
        ny = list(y)
        for i in range(1, n - 1):
            ny[i] = 0.25 * y[i - 1] + 0.5 * y[i] + 0.25 * y[i + 1]
        y = ny
    return ds, g, y


def emit_sidewalk_chunk(scene, pts, y_prof, curb_h=0.115, curb_w=0.16, width=2.15,
                        curb_mat="BordsteinGranitDE", paver="concrete_block_de",
                        curb_step=0.90, end_cheeks=False):
    """Emit one terrain-following sidewalk chunk: continuous beveled granite Hochbordstein curb
    (stations <=0.72m so audit 1m centroid bins are all populated; profile slope <=0.024 m/m keeps
    bins smooth, curb_wavy=0) + continuous concrete-block paver strip with buried outer skirt."""
    n = len(pts)
    if n < 2:
        return 0
    normals = []
    for i in range(n):
        a = pts[max(0, i - 1)]
        b = pts[min(n - 1, i + 1)]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz) or 1.0
        normals.append((-dz / L, dx / L))

    def W(x, y, z):
        return scene.to_local(x, y, z)

    def add_q(pts_l, mat, uvs=None, smooth=False):
        idxs = [scene.mesh.add_vert(*p) for p in pts_l]
        scene.mesh.add_face(idxs, mat, uvs=uvs or [(0, 0), (1, 0), (1, 1), (0, 1)], smooth=smooth)

    def side_quad(p0, p1, yb0, yb1, yt0, yt1, out_x, out_z, mat, u0, u1, v0=0.0, v1=0.14):
        l0 = W(p0[0], yb0, p0[1]); l1 = W(p1[0], yb1, p1[1])
        l2 = W(p1[0], yt1, p1[1]); l3 = W(p0[0], yt0, p0[1])
        e1 = (l1[0] - l0[0], l1[1] - l0[1], l1[2] - l0[2])
        e2 = (l3[0] - l0[0], l3[1] - l0[1], l3[2] - l0[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fnz = e1[0] * e2[1] - e1[1] * e2[0]
        if fnx * out_x + fnz * (-out_z) >= 0.0:
            add_q((l0, l1, l2, l3), mat, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
        else:
            add_q((l1, l0, l3, l2), mat, [(u1, v0), (u0, v0), (u0, v1), (u1, v1)])

    def top_quad(p00, p01, p10, p11, y0, y1, mat, uvs):
        l0 = W(p00[0], y0, p00[1]); l1 = W(p01[0], y0, p01[1])
        l2 = W(p11[0], y1, p11[1]); l3 = W(p10[0], y1, p10[1])
        e1 = (l1[0] - l0[0], l1[1] - l0[1], l1[2] - l0[2])
        e2 = (l3[0] - l0[0], l3[1] - l0[1], l3[2] - l0[2])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0:
            add_q((l0, l3, l2, l1), mat, [uvs[0], uvs[3], uvs[2], uvs[1]])
        else:
            add_q((l0, l1, l2, l3), mat, uvs)

    s_acc = [0.0]
    for i in range(1, n):
        s_acc.append(s_acc[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    total_s = s_acc[-1]

    def sample_at(s):
        if s <= 0.0:
            return pts[0][0], pts[0][1], normals[0][0], normals[0][1], y_prof[0]
        if s >= total_s:
            return pts[-1][0], pts[-1][1], normals[-1][0], normals[-1][1], y_prof[-1]
        j = 0
        while j < n - 2 and s_acc[j + 1] < s:
            j += 1
        seg = max(1e-9, s_acc[j + 1] - s_acc[j])
        t = max(0.0, min(1.0, (s - s_acc[j]) / seg))
        x = pts[j][0] + (pts[j + 1][0] - pts[j][0]) * t
        z = pts[j][1] + (pts[j + 1][1] - pts[j][1]) * t
        nx = normals[j][0] + (normals[j + 1][0] - normals[j][0]) * t
        nz = normals[j][1] + (normals[j + 1][1] - normals[j][1]) * t
        nl = math.hypot(nx, nz) or 1.0
        y = y_prof[j] + (y_prof[j + 1] - y_prof[j]) * t
        return x, z, nx / nl, nz / nl, y

    # 1) Continuous granite Hochbordstein curb (stations <=0.72m)
    bev = 0.028
    hw_c = curb_w
    n_st = max(2, int(math.ceil(total_s / curb_step)))
    sts = [sample_at(total_s * k / n_st) for k in range(n_st + 1)]
    for k in range(n_st):
        x0, z0, n0x, n0z, yy0 = sts[k]
        x1, z1, n1x, n1z, yy1 = sts[k + 1]
        p0, p1 = (x0, z0), (x1, z1)
        yt0, yt1 = yy0 + curb_h, yy1 + curb_h
        u0, u1 = total_s * k / n_st, total_s * (k + 1) / n_st
        # road-facing vertical riser (buried skirt -> bevel bottom)
        side_quad(p0, p1, yy0 - 0.42, yy1 - 0.42, yt0 - bev, yt1 - bev, -n0x, -n0z, curb_mat, u0, u1, 0.0, 0.38)
        # 2.8 cm chamfer bevel
        b0 = (x0 + n0x * bev, z0 + n0z * bev)
        b1 = (x1 + n1x * bev, z1 + n1z * bev)
        side_quad(b0, b1, yt0 - bev, yt1 - bev, yt0, yt1, -n0x, -n0z, curb_mat, u0, u1, 0.0, 0.03)
        # flat granite top
        t0o = (x0 + n0x * (hw_c - bev), z0 + n0z * (hw_c - bev))
        t1o = (x1 + n1x * (hw_c - bev), z1 + n1z * (hw_c - bev))
        top_quad(b0, t0o, b1, t1o, yt0, yt1, curb_mat,
                 [(u0, 0.0), (u0, hw_c - 2 * bev), (u1, hw_c - 2 * bev), (u1, 0.0)])
        # inner drop (facing sidewalk side) to paver level
        c0 = (x0 + n0x * hw_c, z0 + n0z * hw_c)
        c1 = (x1 + n1x * hw_c, z1 + n1z * hw_c)
        side_quad(c0, c1, yy0, yy1, yt0, yt1, n0x, n0z, curb_mat, u0, u1, 0.0, 0.12)
    # curb end caps
    for (x0, z0, n0x, n0z, yy0, x1, z1, _, _, _) in (sts[0][0:5] + sts[1][0:5], sts[-1][0:5] + sts[-2][0:5]):
        ye = yy0 + curb_h
        tx, tz = (x0 - x1, z0 - z1)
        tl = math.hypot(tx, tz) or 1.0
        tx, tz = tx / tl, tz / tl
        p_a = (x0, z0)
        p_b = (x0 + n0x * hw_c, z0 + n0z * hw_c)
        side_quad(p_a, p_b, ye - 0.46, ye - 0.46, ye, ye, n0x, n0z, curb_mat, 0.0, 0.16, 0.0, 0.12)

    # 2) Continuous concrete-block paver sidewalk strip with buried outer skirt
    uv_m = 1.0 / scene.mesh.uv_meters
    for i in range(n - 1):
        p0, p1 = pts[i], pts[i + 1]
        n0x, n0z = normals[i]
        n1x, n1z = normals[i + 1]
        y0, y1 = y_prof[i], y_prof[i + 1]
        u0, u1 = s_acc[i] * uv_m, s_acc[i + 1] * uv_m
        i0 = (p0[0] + n0x * (curb_w - 0.01), p0[1] + n0z * (curb_w - 0.01))
        o0 = (p0[0] + n0x * width, p0[1] + n0z * width)
        i1 = (p1[0] + n1x * (curb_w - 0.01), p1[1] + n1z * (curb_w - 0.01))
        o1 = (p1[0] + n1x * width, p1[1] + n1z * width)
        wuv = (width - curb_w) * uv_m
        top_quad(i0, o0, i1, o1, y0, y1, paver,
                 [(u0, 0.0), (u0, wuv), (u1, wuv), (u1, 0.0)])
        side_quad(o0, o1, y0 - 0.62, y1 - 0.62, y0, y1, n0x, n0z, paver, u0, u1, 0.0, 0.22)
    # end caps of paver strip
    for (idx_e, sgn_e) in ((0, -1.0), (n - 1, 1.0)):
        pe = pts[idx_e]
        ne = normals[idx_e]
        ye = y_prof[idx_e]
        p_a = (pe[0] + ne[0] * curb_w, pe[1] + ne[1] * curb_w)
        p_b = (pe[0] + ne[0] * width, pe[1] + ne[1] * width)
        side_quad(p_a, p_b, ye - 0.60, ye - 0.60, ye, ye, ne[0], ne[1], paver, 0.0, 1.0, 0.0, 0.2)
        # Cycle 4: short cheek retaining connector joining paver edge to local terrain (hides bare gap)
        if end_cheeks:
            px, pz = pe
            i_o = 0 if idx_e == 0 else n - 1
            i_i = 1 if idx_e == 0 else n - 2
            tx, tz = px - pts[i_i][0], pz - pts[i_i][1]
            tl = math.hypot(tx, tz) or 1.0
            tx, tz = tx / tl, tz / tl
            for (dd, mat_c) in ((curb_w, paver), (curb_w + (width - curb_w) * 0.5, paver)):
                qx, qz = px + ne[0] * dd, pz + ne[1] * dd
                gy_l = sample_ground_y(scene.fsb, qx, qz)
                gy_2 = sample_ground_y(scene.fsb, qx + tx * 1.1, qz + tz * 1.1)
                c0 = W(qx, min(gy_l, gy_2) - 0.55, qz)
                c1 = W(qx, max(ye + 0.02, gy_l + 0.05), qz)
                c2 = W(qx + tx * 1.1, max(ye + 0.02, gy_2 + 0.05), qz + tz * 1.1)
                c3 = W(qx + tx * 1.1, min(gy_l, gy_2) - 0.55, qz + tz * 1.1)
                idxs = [scene.mesh.add_vert(*p) for p in (c0, c1, c2, c3)]
                scene.mesh.add_face(idxs, mat_c, uvs=[(0, 0), (0, 0.3), (1, 0.3), (1, 0)])
    return 1


def _curb_audit_sim_ok(pts, y_prof, max_step=0.032, max_curv=0.062):
    """Cycle 7: simulate audit_kassel_sector curb PCA-binning (1 m bins along principal axis,
    median y per bin, step <=0.04 / curvature <=0.08) on the emitted curb stations.
    Rejects chunks whose centroid path folds back along the axis (curved hillside lanes mix
    heights into the same 1 m bin); such chunks get bisected into straighter sub-chunks."""
    n = len(pts)
    if n < 4:
        return True
    ds = [0.0]
    for i in range(1, n):
        ds.append(ds[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    tot = ds[-1]
    if tot < 3.2:
        return True
    nst = max(2, int(math.ceil(tot / 0.72)))
    sx, sz, sy = [], [], []
    for k in range(nst + 1):
        s_ = tot * k / nst
        j = 0
        while j < n - 2 and ds[j + 1] < s_:
            j += 1
        seg = max(1e-9, ds[j + 1] - ds[j])
        t = max(0.0, min(1.0, (s_ - ds[j]) / seg))
        sx.append(pts[j][0] + (pts[j + 1][0] - pts[j][0]) * t)
        sz.append(pts[j][1] + (pts[j + 1][1] - pts[j][1]) * t)
        sy.append(y_prof[j] + (y_prof[j + 1] - y_prof[j]) * t)
    mx = sum(sx) / len(sx)
    mz = sum(sz) / len(sz)
    cxx = sum((x - mx) ** 2 for x in sx)
    czz = sum((z - mz) ** 2 for z in sz)
    cxz = sum((x - mx) * (z - mz) for x, z in zip(sx, sz))
    tr = cxx + czz
    det = cxx * czz - cxz * cxz
    disc = max(0.0, 0.25 * tr * tr - det) ** 0.5
    lam = 0.5 * tr + disc
    if abs(cxz) > 1e-9:
        vx, vz = lam - czz, cxz
    elif cxx >= czz:
        vx, vz = 1.0, 0.0
    else:
        vx, vz = 0.0, 1.0
    vl = math.hypot(vx, vz) or 1.0
    vx /= vl
    vz /= vl
    us = [(x - mx) * vx + (z - mz) * vz for x, z in zip(sx, sz)]
    u0 = min(us)
    bins = {}
    for u, y in zip(us, sy):
        b = int(math.floor((u - u0) / 1.0))
        bins.setdefault(b, []).append(y)
    ys = []
    for b in sorted(bins.keys()):
        vals = sorted(bins[b])
        m = len(vals)
        ys.append(vals[m // 2] if m % 2 else 0.5 * (vals[m // 2 - 1] + vals[m // 2]))
    if len(ys) < 2:
        return True
    for k in range(len(ys) - 1):
        if abs(ys[k + 1] - ys[k]) > max_step:
            return False
    for k in range(1, len(ys) - 1):
        if abs(ys[k + 1] - 2.0 * ys[k] + ys[k - 1]) > max_curv:
            return False
    return True


def add_valley_sidewalks(scene, key, rects, occupied, stats, budget_m=280.0, max_chunk_m=46.0):
    """Cycle 4: continuous terrain-following granite-curbed paver sidewalks along valley arterials
    & hillside lanes (0 road_hits, 0 curb_wavy, 0 levitation). Adaptive chunk bisection on steep
    lanes + cheek retaining connectors close bare gaps toward >=2.2 km coverage."""
    t0 = time.time()
    cand = _scan_street_sidewalks(scene, rects, occupied, width=2.15, max_clear=3.6)
    scored = []
    for nm, run in cand:
        pts = _resample_run_uniform(run, spacing=1.0)
        if len(pts) >= 6:
            scored.append((nm, pts, float(len(pts) - 1)))
    scored.sort(key=lambda t: -t[2])
    total_m = 0.0
    n_chunks = 0
    used_zones = []
    emitted_pts = []
    fsb = scene.fsb
    rect0 = rects[0]

    def check_chunk(chunk):
        """returns (ok, y_prof, gy) verifying asphalt clearance, bend budget & slope-clamp deviation."""
        m = len(chunk)
        if m >= 7:
            # reject strongly bent chunks (audit bins connected curb components along principal axis)
            turn_total = 0.0
            max_turn = 0.0
            prev_ang = None
            for i in range(m - 1):
                ang = math.atan2(chunk[i + 1][1] - chunk[i][1], chunk[i + 1][0] - chunk[i][0])
                if prev_ang is not None:
                    dlt = (ang - prev_ang + math.pi) % (2.0 * math.pi) - math.pi
                    turn_total += abs(dlt)
                    max_turn = max(max_turn, abs(dlt))
                prev_ang = ang
            if turn_total > 0.30 or max_turn > 0.16:
                return False, None, None
            # reject hairpin / fork bends (chord sagitta over 4-point windows)
            for i in range(2, m - 2):
                ax, az = chunk[i - 2]
                bx, bz = chunk[i + 2]
                dx, dz = bx - ax, bz - az
                dl = math.hypot(dx, dz) or 1.0
                px, pz = chunk[i][0] - ax, chunk[i][1] - az
                sag = abs(px * dz - pz * dx) / dl
                if sag > 0.42:
                    return False, None, None
        ds, gy, y_prof = _smoothed_sidewalk_profile(fsb, chunk, curb_h=0.115, max_slope=0.024)
        dev = max(abs(y_prof[i] - gy[i]) for i in range(len(chunk))) if chunk else 0.0
        if dev > 0.34:
            return False, None, None
        if not _curb_audit_sim_ok(chunk, y_prof):
            return False, None, None
        for i in range(m):
            a = chunk[max(0, i - 1)]
            b = chunk[min(m - 1, i + 1)]
            dx, dz = b[0] - a[0], b[1] - a[1]
            tl = math.hypot(dx, dz) or 1.0
            nx, nz = -dz / tl, dx / tl
            for dd in (-0.05, 0.0, 0.10, 0.55, 1.20, 2.15, 2.26):
                qx, qz = chunk[i][0] + nx * dd, chunk[i][1] + nz * dd
                if not inr_rect(qx, qz, rect0, 0.05) or fsb.has_asphalt_pad(qx, qz, pad=0.05, eps=0.0):
                    return False, None, None
        return True, y_prof, gy

    def _chunk_mid_normal(chunk):
        m = len(chunk)
        mi = m // 2
        a = chunk[max(0, mi - 1)]
        b = chunk[min(m - 1, mi + 1)]
        dx, dz = b[0] - a[0], b[1] - a[1]
        tl = math.hypot(dx, dz) or 1.0
        return -dz / tl, dx / tl

    def _zone_clash(mx, mz, nx, nz, ur, cur_half, strict=True):
        for (ux, uz, uxr, unx, unz) in used_zones:
            d = math.hypot(mx - ux, mz - uz)
            opposite = (nx * unx + nz * unz) < -0.55
            if opposite and d > 4.2:
                continue  # opposite side of the same street: allowed
            if strict:
                if d < uxr + cur_half - 3.0:
                    return True
            else:
                if d < uxr + 3.0:
                    return True
        return False

    def _trim_ends(chunk, trim=0.13):
        """Shrink chunk endpoints along end segments so adjacent chunks never weld into one
        connected component at seams / terrain steps (keeps audit curb bins monotone)."""
        if len(chunk) < 4:
            return chunk
        out = list(chunk)
        for (ia, ib) in ((0, 1), (len(out) - 1, len(out) - 2)):
            dx, dz = out[ib][0] - out[ia][0], out[ib][1] - out[ia][1]
            dl = math.hypot(dx, dz) or 1.0
            t = min(trim, dl * 0.35)
            out[ia] = (out[ia][0] + dx / dl * t, out[ia][1] + dz / dl * t)
        return out

    def try_emit(chunk, depth=0):
        nonlocal total_m, n_chunks
        m = len(chunk)
        if m < 6:
            return False
        chunk = _trim_ends(chunk, 0.13)
        mx, mz = chunk[m // 2]
        nx, nz = _chunk_mid_normal(chunk)
        if _zone_clash(mx, mz, nx, nz, 0.0, (m - 1) * 0.5, strict=False):
            return False
        ok, y_prof, gy = check_chunk(chunk)
        if not ok:
            if depth < 4 and m >= 10:
                mid = m // 2
                a = try_emit(chunk[:mid], depth + 1)
                b = try_emit(chunk[mid:], depth + 1)
                return a or b
            return False
        if _zone_clash(mx, mz, nx, nz, 0.0, (m - 1) * 0.5, strict=True):
            return False
        # Cycle 7: reject chunks whose curb stations come within 0.22 m of an already-emitted
        # chunk (overlapping runs from adjacent OSM ways): such chunks weld into one audit
        # component and mix different height profiles into the same 1 m PCA bin (curb_wavy).
        if emitted_pts:
            for q in chunk:
                for (qx_, qy_, qz_) in emitted_pts:
                    if abs(q[0] - qx_) < 0.9 and abs(q[1] - qz_) < 0.9:
                        if (q[0] - qx_) ** 2 + (q[1] - qz_) ** 2 < 0.80 * 0.80:
                            return False
        emit_sidewalk_chunk(scene, chunk, y_prof, curb_h=0.115, curb_w=0.14, width=2.15,
                            curb_mat="BordsteinGranitDE", paver="concrete_block_de",
                            curb_step=0.72, end_cheeks=True)
        for k_, q in enumerate(chunk):
            emitted_pts.append((q[0], y_prof[k_], q[1]))
        total_m += (m - 1)
        n_chunks += 1
        used_zones.append((mx, mz, (m - 1) * 0.5, nx, nz))
        sw_pts_acc = stats.setdefault("sw_pts", [])
        for q in chunk:
            sw_pts_acc.append((q[0], q[1]))
        return True

    for nm, pts, L in scored:
        if total_m >= budget_m:
            break
        n = len(pts)
        pos = 0
        while pos + 6 <= n and total_m < budget_m:
            end = min(n, pos + int(max_chunk_m) + 1)
            # trim end until no far clash with existing zones (cheap pre-check)
            while end - pos >= 6:
                mx, mz = pts[pos + (end - pos) // 2]
                if not any(math.hypot(mx - ux, mz - uz) < uxr + 3.0 and not ((0.0 * unx + 0.0 * unz) < -0.55)
                           for (ux, uz, uxr, unx, unz) in used_zones):
                    break
                end -= 4
            if end - pos < 6:
                pos += 3
                continue
            chunk = pts[pos:end]
            if try_emit(chunk):
                pos = end
            else:
                # try shorter window before skipping forward
                done = False
                for cut in (28, 20, 14):
                    if end - pos > cut + 1:
                        if try_emit(pts[pos:pos + cut + 1]):
                            pos += cut + 1
                            done = True
                            break
                if not done:
                    pos += 4
    stats["sidewalk_m"] = round(total_m, 1)
    print(f"  [sidewalk] {key}: {n_chunks} chunks, total~{total_m:.0f}m (cand runs {len(scored)}) {time.time()-t0:.1f}s", flush=True)
    return total_m


def add_parking_cars_for_block(scene, key, rects, occupied, stats, specs, limit=8):
    """Place compact parked cars strictly inside clear off-asphalt bands of OSM parking polygons."""
    def pt_in_poly(x, z, poly):
        inside = False
        n = len(poly)
        for i in range(n):
            x0, z0 = poly[i]
            x1, z1 = poly[(i + 1) % n]
            if ((z0 > z) != (z1 > z)) and (x < (x1 - x0) * (z - z0) / (z1 - z0 + 1e-12) + x0):
                inside = not inside
        return inside

    placed = []
    n_placed = 0
    for a in OSM_PARKING:
        if n_placed >= limit:
            break
        g = [(float(p[0]), float(p[1])) for p in (a.get("geometry_world") or [])]
        if len(g) < 3:
            continue
        xs = [p[0] for p in g]
        zs = [p[1] for p in g]
        x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
        cx, cz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        if not inr_rect(cx, cz, rects[0], 1.0):
            continue
        # only parking polygons whose centroid lies inside block & mostly off asphalt
        poly_area = 0.0
        for i in range(len(g)):
            xa, za = g[i]
            xb, zb = g[(i + 1) % len(g)]
            poly_area += xa * zb - xb * za
        if abs(poly_area) * 0.5 < 28.0:
            continue
        best = (0.0, 0.0)
        for i in range(len(g)):
            xa, za = g[i]
            xb, zb = g[(i + 1) % len(g)]
            d = math.hypot(xb - xa, zb - za)
            if d > best[0]:
                best = (d, math.degrees(math.atan2(zb - za, xb - xa)))
        yaw_choices = (best[1], best[1] + 90.0)
        z_ = z0 + 1.5
        while z_ < z1 - 1.0 and n_placed < limit:
            x_ = x0 + 1.5
            while x_ < x1 - 1.0 and n_placed < limit:
                if not pt_in_poly(x_, z_, g):
                    x_ += 2.8
                    continue
                # building overlap
                bld_hit = False
                for bx0, bx1, bz0, bz1 in occupied:
                    if bx0 - 1.3 <= x_ <= bx1 + 1.3 and bz0 - 1.3 <= z_ <= bz1 + 1.3:
                        bld_hit = True
                        break
                if bld_hit:
                    x_ += 2.8
                    continue
                too_close = False
                for (px_, pz_) in placed:
                    if math.hypot(px_ - x_, pz_ - z_) < 5.6:
                        too_close = True
                        break
                if too_close:
                    x_ += 2.8
                    continue
                ok = False
                yaw = yaw_choices[0]
                for yw in yaw_choices:
                    rad = math.radians(yw)
                    ca, sa = math.cos(rad), math.sin(rad)
                    hx, hz = 2.95, 1.18
                    good = True
                    for lx in (-hx, -hx * 0.5, 0.0, hx * 0.5, hx):
                        for lz in (-hz, 0.0, hz):
                            wx = x_ + lx * ca - lz * sa
                            wz = z_ + lx * sa + lz * ca
                            if not inr_rect(wx, wz, rects[0], 1.5) or scene.is_asphalt(wx, wz) or \
                               scene.fsb.has_asphalt_pad(wx, wz, pad=0.16, eps=0.0):
                                good = False
                                break
                        if not good:
                            break
                    if not good:
                        continue
                    gs = [gnd(scene, x_ + lx * ca - lz * sa, z_ + lx * sa + lz * ca)
                          for lx, lz in ((-1.5, -0.55), (1.5, -0.55), (-1.5, 0.55), (1.5, 0.55), (0.0, 0.0))]
                    if max(gs) - min(gs) > 0.36:
                        continue
                    yaw = yw
                    ok = True
                    break
                if ok:
                    st, pm = specs[n_placed % len(specs)]
                    try:
                        add_parked_car_lite(scene, x_, z_, yaw, style=st, paint_mat=pm)
                        occupied.append((x_ - 2.4, x_ + 2.4, z_ - 2.4, z_ + 2.4))
                        placed.append((x_, z_))
                        n_placed += 1
                        stats["cars"] = stats.get("cars", 0) + 1
                    except Exception as e:
                        print("  [car err]", e, flush=True)
                x_ += 2.8
            z_ += 2.6
    print(f"  [parking] {key}: {n_placed} parked cars", flush=True)
    return n_placed


CURBSIDE_SEEDS = {
    "ks068_sw_hub_augustinum": [
        (901.22, -5147.24, 153.6), (899.61, -5135.79, 153.6), (889.51, -5141.43, 153.6),
        (888.34, -5129.96, 149.2), (877.62, -5134.33, 144.8), (866.81, -5126.70, 144.8),
        (806.90, -5407.99, 2.0),
    ],
    "ks068_sw_luisenhaus_n": [
        (1072.52, -5583.31, -66.9), (1065.42, -5596.15, -86.8), (1064.49, -5511.04, 24.2),
        (1071.46, -5502.44, 75.7), (1235.62, -5572.40, -121.3), (923.79, -5405.92, 33.7),
        (1092.42, -5484.27, -10.6), (1090.60, -5494.06, -10.6),
    ],
    "ks068_sw_luisenhaus_s": [
        (1058.87, -5298.96, -5.0), (1045.11, -5289.84, 100.8), (1055.57, -5287.84, 100.8),
        (1043.58, -5278.33, 103.9), (1053.06, -5275.98, 103.9), (1039.94, -5265.31, 108.1),
        (1049.00, -5262.33, 108.1), (1036.27, -5255.35, 110.2), (1045.23, -5252.05, 110.2),
        (1031.47, -5244.95, 118.4), (1039.85, -5240.40, 118.4), (1023.12, -5231.18, 123.2),
        (1031.10, -5225.96, 123.2), (1016.98, -5223.00, 129.9), (1024.30, -5216.88, 129.9),
        (1009.36, -5213.88, 129.9),
    ],
    "ks068_nw_brasselsberg_ridge": [
        (1031.16, -5105.55, 155.2), (1019.04, -5100.21, 155.2), (1022.64, -5092.40, 155.2),
        (1007.02, -5094.67, 155.2), (1010.62, -5086.86, 155.2), (976.96, -5080.80, 155.2),
        (968.53, -5067.45, 155.2), (958.71, -5072.12, 150.5), (948.22, -5065.15, 145.3),
        (938.16, -5058.19, 145.3), (920.47, -5038.25, 127.0), (914.36, -5025.53, 103.9),
        (992.94, -4973.07, -5.2),
    ],
    "ks068_nw_village_west": [
        (582.51, -4607.92, 69.9), (587.06, -4595.48, 69.9), (582.44, -4579.68, 69.9),
        (591.61, -4583.03, 69.9), (586.16, -4566.93, 69.9), (619.88, -4795.94, 140.9),
        (608.47, -4788.32, 140.7), (594.72, -4788.07, 134.1), (601.42, -4781.56, 134.1),
        (592.00, -4771.85, 134.1), (576.81, -4767.72, 122.4), (584.70, -4762.72, 122.4),
        (570.42, -4757.64, 122.4), (578.31, -4752.64, 122.4), (563.91, -4747.04, 115.9),
        (572.39, -4742.93, 115.9),
        (577.28, -4768.61, 122.4), (579.81, -4755.23, 122.4), (566.63, -4751.80, 122.4),
        (570.61, -4738.96, 109.9), (558.56, -4733.01, 109.9), (564.63, -4720.54, 102.6),
        (553.18, -4711.97, 102.6), (551.96, -4691.39, 89.7), (553.03, -4671.97, 78.0),
        (556.64, -4654.99, 78.0), (562.13, -4636.83, 71.7),
    ],
    "ks068_nw_village_east": [
        (943.50, -4422.90, 75.7), (934.96, -4362.20, 91.2), (1098.25, -4417.60, -167.5),
        (1090.05, -4411.80, -167.5), (1085.07, -4420.52, -167.5), (1076.86, -4414.72, -167.5),
        (1071.88, -4423.45, -167.5), (1063.67, -4417.65, -167.5), (1058.69, -4426.37, -167.5),
        (1110.74, -4355.24, -79.3), (1104.70, -4363.33, -79.3),
    ],
    "ks068_ce_stiftsheim_w": [
        (1276.72, -5641.63, -109.7), (1321.51, -5449.42, -107.9), (1291.18, -5497.42, -126.5),
        (1256.71, -5554.13, -118.9), (1313.35, -5392.91, -81.8), (1322.54, -5327.65, -92.1),
        (1314.28, -5333.82, -92.1), (1322.35, -5340.60, -92.1), (1313.80, -5346.76, -92.1),
        (1321.87, -5353.54, -92.1), (1313.31, -5359.69, -92.1),
    ],
    "ks068_ce_stiftsheim_e": [
        (1573.57, -5542.66, 15.6), (1514.03, -5363.29, 87.7), (1514.56, -5349.92, 87.7),
        (1522.57, -5350.24, 87.7), (1515.09, -5336.55, 87.7), (1523.10, -5336.87, 87.7),
        (1498.05, -5583.31, 87.6), (1498.56, -5571.23, 87.6),
    ],
    "ks068_e_valley_n": [
        (1747.61, -5644.68, 65.5), (1654.94, -5524.59, -88.6), (1655.09, -5610.53, -91.1),
        (1665.49, -5638.17, -92.2), (1653.99, -5644.70, -92.2), (1739.85, -5561.18, 89.3),
        (1748.24, -5554.39, 89.3), (1740.00, -5547.40, 89.3), (1740.24, -5526.68, 89.4),
        (1740.40, -5512.79, 89.4), (1748.72, -5512.89, 89.4), (1748.57, -5499.00, 89.4),
        (1863.28, -5479.09, 51.0), (1882.78, -5469.68, 50.6), (1785.36, -5595.94, 58.7),
    ],
    "ks068_e_valley_s": [
        (1659.89, -5327.40, -86.4), (1645.82, -5341.81, -86.4), (1657.46, -5347.86, -86.4),
        (1646.66, -5355.30, -86.4), (1658.29, -5361.34, -86.4), (1647.49, -5368.78, -86.4),
        (1659.13, -5374.83, -86.4), (1648.33, -5382.27, -86.4), (1660.39, -5395.06, -86.4),
        (1649.17, -5395.75, -86.4), (1650.01, -5409.24, -86.4), (1661.65, -5415.28, -86.4),
        (1645.74, -5341.82, -86.4), (1657.68, -5350.10, -86.4), (1646.86, -5359.80, -86.4),
        (1658.79, -5368.08, -86.4), (1647.97, -5377.78, -86.4), (1660.47, -5395.05, -86.4),
        (1649.65, -5404.75, -86.4), (1650.77, -5422.73, -86.4), (1663.26, -5440.00, -86.4),
        (1652.44, -5449.70, -86.4),
    ],
    "ks068_ne_lfs_west": [
        (1320.55, -4888.84, 77.1), (1315.52, -4823.97, 88.0), (1324.42, -4824.28, 88.0),
        (1324.38, -4816.71, 90.3), (1315.78, -4816.75, 90.3),
    ],
    "ks068_ne_doenche_east": [
        (2028.00, -5216.00, 90.0), (2026.00, -5200.00, 90.0), (2022.00, -5192.00, 135.0),
        (2020.00, -5174.00, 45.0), (2018.00, -5204.00, 90.0), (2024.00, -5182.00, 120.0),
        (2034.00, -5210.00, 90.0),
    ],
}


def add_curbside_parking_bays(scene, key, rects, occupied, stats, specs, limit=6):
    """Cycle 4: carve off-asphalt curbside parking aprons (ParkBayDE, 5.4 x 2.4 m) along
    Brasselsberg / Nordshaeuser / Vogelwiesen / Konrad-Adenauer and place grounded cars."""
    seeds = CURBSIDE_SEEDS.get(key)
    if not seeds or limit <= 0:
        return 0
    fs = scene.fsb
    placed = []

    def occ_hit(x, z, pad=0.6):
        for bx0, bx1, bz0, bz1 in occupied:
            if bx0 - pad <= x <= bx1 + pad and bz0 - pad <= z <= bz1 + pad:
                return True
        return False

    n_placed = 0
    sw_pts = stats.get("sw_pts") or []
    for (sx, sz, syaw) in seeds:
        if n_placed >= limit:
            break
        if not inr_rect(sx, sz, rects[0], 3.0):
            continue
        # Cycle 5: never overlap an emitted sidewalk chunk (car bay sits in natural gaps only)
        if sw_pts and any(abs(sx - q[0]) < 4.2 and abs(sz - q[1]) < 4.2 and
                          ((sx - q[0]) ** 2 + (sz - q[1]) ** 2) < 3.55 * 3.55 for q in sw_pts):
            continue
        # try tiny outward lateral shifts (0, +0.25, -0.25, +0.5) against road normal to find fully clear apron
        a0 = math.radians(syaw)
        ca, sa = math.cos(a0), math.sin(a0)
        nx, nz = -sa, ca
        chosen = None
        for lat in (0.0, 0.28, -0.28, 0.55, -0.55, 0.85, -0.85):
            cx, cz = sx + nx * lat, sz + nz * lat
            if not inr_rect(cx, cz, rects[0], 3.4):
                continue
            if any(math.hypot(cx - px_, cz - pz_) < 6.2 for px_, pz_ in placed):
                continue
            # apron 5.3 (along road) x 2.4 (across), sampled 5x3
            ok = True
            gs = []
            for lx in (-2.60, -1.30, 0.0, 1.30, 2.60):
                for lz in (-1.20, 0.0, 1.20):
                    qx = cx + ca * lx + nx * lz
                    qz = cz + sa * lx + nz * lz
                    if not inr_rect(qx, qz, rects[0], 1.6):
                        ok = False
                        break
                    if fs.has_asphalt_pad(qx, qz, pad=0.07, eps=0.0):
                        ok = False
                        break
                    if occ_hit(qx, qz, pad=0.55):
                        ok = False
                        break
                    gs.append(float(sample_ground_y(fs, qx, qz)))
                if not ok:
                    break
            if not ok or (max(gs) - min(gs) > 0.55):
                continue
            # wheel envelope check
            wvals = []
            wok = True
            for wlx in (-1.45, 1.45):
                for wlz in (-0.80, 0.80):
                    qx = cx + ca * wlx + nx * wlz
                    qz = cz + sa * wlx + nz * wlz
                    if fs.has_asphalt_pad(qx, qz, pad=0.10, eps=0.0) or occ_hit(qx, qz, pad=0.50):
                        wok = False
                        break
                    wvals.append(float(sample_ground_y(fs, qx, qz)))
                if not wok:
                    break
            if not wok or (max(wvals) - min(wvals) > 0.085):
                continue
            chosen = (cx, cz, syaw, gs, wvals)
            break
        if chosen is None:
            continue
        cx, cz, yw, gs, wvals = chosen
        g_min = min(gs)
        # terrain-conforming apron slab (3x2 grid in bay local frame) top at ground+0.035, buried skirt -0.38
        top_h = 0.035
        nx_, nz_ = -sa, ca

        def AW3(lx, lz, y):
            return scene.to_local(cx + ca * lx + nx_ * lz, y, cz + sa * lx + nz_ * lz)

        def GW(lx, lz):
            return float(sample_ground_y(fs, cx + ca * lx + nx_ * lz, cz + sa * lx + nz_ * lz))

        def add_qw(wpts, mat, up=False):
            lp = [scene.to_local(px, py, pz) for px, py, pz in wpts]
            if up:
                scene.mesh.add_quad_auto_uv(lp[0], lp[1], lp[2], lp[3], mat, force_up=True)
            else:
                scene.mesh.add_quad_auto_uv(lp[0], lp[1], lp[2], lp[3], mat)

        for iy in range(2):
            za_l = -1.20 + 2.40 * iy / 2.0
            zb_l = -1.20 + 2.40 * (iy + 1) / 2.0
            for ix in range(3):
                xa_l = -2.65 + 5.30 * ix / 3.0
                xb_l = -2.65 + 5.30 * (ix + 1) / 3.0
                lz_c = (xa_l, za_l)
                pts_l = [(xa_l, za_l), (xb_l, za_l), (xb_l, zb_l), (xa_l, zb_l)]
                wp = [(cx + ca * lx + nx_ * lz, GW(lx, lz) + top_h, cz + sa * lx + nz_ * lz) for lx, lz in pts_l]
                add_qw(wp, "ParkBayDE", up=True)
                if iy == 0:
                    wpb = [(cx + ca * lx + nx_ * za_l, GW(lx, za_l) + top_h - 0.38, cz + sa * lx + nz_ * za_l)
                           for lx in (xa_l, xb_l)]
                    add_qw([wpb[0], wpb[1], wp[1], wp[0]], "ParkBayDE")
                if iy == 1:
                    wpb = [(cx + ca * lx + nx_ * zb_l, GW(lx, zb_l) + top_h - 0.38, cz + sa * lx + nz_ * zb_l)
                           for lx in (xa_l, xb_l)]
                    add_qw([wp[3], wp[2], wpb[1], wpb[0]], "ParkBayDE")
                # side skirts at outer ends of bay length
                if ix == 0 or ix == 2:
                    lx_s = xa_l if ix == 0 else xb_l
                    a1 = (cx + ca * lx_s + nx_ * za_l, GW(lx_s, za_l) + top_h, cz + sa * lx_s + nz_ * za_l)
                    a2 = (cx + ca * lx_s + nx_ * zb_l, GW(lx_s, zb_l) + top_h, cz + sa * lx_s + nz_ * zb_l)
                    b1 = (a1[0], a1[1] - 0.38, a1[2])
                    b2 = (a2[0], a2[1] - 0.38, a2[2])
                    add_qw([b1, b2, a2, a1], "ParkBayDE")
        # ground car on apron (wheels rest on ground+0.02; apron top 0.035 -> min gap <= 0.05)
        st, pm = specs[n_placed % len(specs)]
        try:
            add_parked_car_lite(scene, cx, cz, yw, style=st, paint_mat=pm, lift=0.018)
            occupied.append((cx - 2.7, cx + 2.7, cz - 2.7, cz + 2.7))
            placed.append((cx, cz))
            n_placed += 1
            stats["cars"] = stats.get("cars", 0) + 1
            stats["curbside_cars"] = stats.get("curbside_cars", 0) + 1
        except Exception as e:
            print("  [curbside car err]", e, flush=True)
    if n_placed:
        print(f"  [curbside] {key}: {n_placed} curbside bay cars", flush=True)
    return n_placed


def add_median_island_fill(scene, key, rects, occupied, stats):
    """Cycle 4: close FSB bare-terrain FSB-data holes on Konrad-Adenauer / Zeche-Marie and
    Dachsberg / Heinrich-Schuetz median islands with low terrain-conforming VergeGreenDE fill
    plus granite-edged concrete_block_de raised island slabs (curb_wavy-safe, 0 road_hits)."""
    fs = scene.fsb

    def emit_island(xlos, xhis, zs, ch=0.12, edge=0.16, mat_top="concrete_block_de", skirt=0.42):
        if len(zs) < 3:
            return False
        # safety: every outline vertex strictly off asphalt (pad 0.10)
        for (xlo, xhi, z) in zip(xlos, xhis, zs):
            for px in (xlo, xhi):
                if fs.has_asphalt_pad(px, z, pad=0.10, eps=0.0):
                    return False
        # top slab strips (two across so it follows terrain)
        for i in range(len(zs) - 1):
            z0, z1 = zs[i], zs[i + 1]
            xa0, xb0 = xlos[i], xhis[i]
            xa1, xb1 = xlos[i + 1], xhis[i + 1]
            if (xb0 - xa0) < 0.35 or (xb1 - xa1) < 0.35:
                continue
            xm0, xm1 = 0.5 * (xa0 + xb0), 0.5 * (xa1 + xb1)
            for (u0, u1, v0, v1) in ((xa0, xm0, xa1, xm1), (xm0, xb0, xm1, xb1)):
                pts_l = [(u0, z0), (u1, z0), (v1, z1), (v0, z1)]
                lp = [scene.to_local(px, float(sample_ground_y(fs, px, pz)) + ch, pz) for px, pz in pts_l]
                scene.mesh.add_quad_auto_uv(lp[0], lp[1], lp[2], lp[3], mat_top, force_up=True)
        # perimeter granite fascia + buried outer skirt (separate mat from top -> independent audit group)
        poly = [(xlo, z) for xlo, z in zip(xlos, zs)] + [(xhi, z) for xhi, z in reversed(list(zip(xhis, zs)))]
        n = len(poly)
        cxm = sum(p[0] for p in poly) / n
        czm = sum(p[1] for p in poly) / n
        for i in range(n):
            a_, b_ = poly[i], poly[(i + 1) % n]
            dx, dz = b_[0] - a_[0], b_[1] - a_[1]
            if math.hypot(dx, dz) < 0.08:
                continue
            g0 = float(sample_ground_y(fs, a_[0], a_[1]))
            g1 = float(sample_ground_y(fs, b_[0], b_[1]))
            # vertical outer fascia from buried -skirt up to top+ch+0.035
            lp = [scene.to_local(a_[0], g0 + ch - skirt, a_[1]), scene.to_local(b_[0], g1 + ch - skirt, b_[1]),
                  scene.to_local(b_[0], g1 + ch + 0.035, b_[1]), scene.to_local(a_[0], g0 + ch + 0.035, a_[1])]
            mx, mz = 0.5 * (a_[0] + b_[0]), 0.5 * (a_[1] + b_[1])
            outx, outz = mx - cxm, mz - czm
            e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
            e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1], lp[3][2] - lp[0][2])
            fnx = e1[1] * e2[2] - e1[2] * e2[1]
            fnz = e1[0] * e2[1] - e1[1] * e2[0]
            if fnx * outx + fnz * (-outz) < 0.0:
                lp = [lp[1], lp[0], lp[3], lp[2]]
            idxs = [scene.mesh.add_vert(*q) for q in lp]
            scene.mesh.add_face(idxs, "BordsteinGranitDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        return True

    if key == "ks068_nw_brasselsberg_ridge":
        # Corridor 01: smooth VergeGreenDE terrain patch over the FSB hole notch (x ~684..690, z -4898..-4896)
        # plus low raised paver island slab behind it
        zs = [-4899.0, -4898.0, -4897.5, -4897.0, -4896.5, -4896.0, -4895.5, -4895.0, -4894.5, -4894.0, -4893.5, -4893.0]
        xlos = [687.6, 687.2, 686.6, 686.0, 685.4, 684.8, 684.2, 683.6, 683.0, 682.4, 681.8, 681.2]
        xhis = [688.4, 689.4, 689.3, 689.1, 688.9, 688.7, 688.5, 688.3, 688.1, 687.9, 687.7, 687.5]
        # terrain-hugging grass fill strips (no skirts; flush on terrain)
        for i in range(len(zs) - 1):
            z0, z1 = zs[i], zs[i + 1]
            if xhis[i] - xlos[i] < 0.35 and xhis[i + 1] - xlos[i + 1] < 0.35:
                continue
            pts_l = [(xlos[i], z0), (xhis[i], z0), (xhis[i + 1], z1), (xlos[i + 1], z1)]
            lp = [scene.to_local(px, float(sample_ground_y(fs, px, pz)) - 0.02, pz) for px, pz in pts_l]
            scene.mesh.add_quad_auto_uv(lp[0], lp[1], lp[2], lp[3], "VergeGreenDE", force_up=True)
        # raised paver island (smaller verified-safe wedge, skipped if any vertex near asphalt)
        if emit_island([687.2, 686.8, 686.0, 684.8, 683.6, 682.4, 681.4],
                       [691.2, 691.6, 691.5, 690.8, 690.0, 689.2, 688.4],
                       [-4898.5, -4897.5, -4896.5, -4895.5, -4894.5, -4893.5, -4892.5]):
            stats["median_islands"] = stats.get("median_islands", 0) + 1
        print("  [median] C1 fill emitted", flush=True)
        return True

    if key == "ks068_e_valley_s":
        # Corridor 03: bare terrain meadow triangle beyond asphalt edge (x 1958..1978, z -5365..-5344):
        # fill missing-terrain hole cells with smooth VergeGreenDE quads (flush -0.02)
        zs = [-5365.0, -5364.0, -5363.5, -5363.0, -5362.5, -5362.0, -5361.5, -5361.0, -5360.5, -5360.0,
              -5359.5, -5359.0, -5358.5, -5358.0, -5357.5, -5357.0, -5356.5, -5356.0, -5355.5]
        xlos = [1962.2, 1960.6, 1962.0, 1964.0, 1964.8, 1964.6, 1964.8, 1965.2, 1965.6, 1966.0,
                1966.8, 1967.8, 1968.2, 1968.8, 1968.6, 1968.0, 1967.4, 1968.2, 1970.4]
        xhis = [1965.0, 1964.2, 1965.6, 1965.8, 1965.2, 1964.8, 1965.2, 1965.8, 1966.2, 1966.8,
                1967.0, 1967.6, 1968.4, 1969.2, 1968.8, 1968.2, 1967.0, 1966.4, 1966.2]
        for i in range(len(zs) - 1):
            z0, z1 = zs[i], zs[i + 1]
            if xhis[i] - xlos[i] < 0.25 and xhis[i + 1] - xlos[i + 1] < 0.25:
                continue
            pts_l = [(xlos[i], z0), (xhis[i], z0), (xhis[i + 1], z1), (xlos[i + 1], z1)]
            if any(fs.has_asphalt_pad(px, pz, pad=0.04, eps=0.0) for px, pz in pts_l):
                continue
            lp = [scene.to_local(px, float(sample_ground_y(fs, px, pz)) - 0.02, pz) for px, pz in pts_l]
            scene.mesh.add_quad_auto_uv(lp[0], lp[1], lp[2], lp[3], "VergeGreenDE", force_up=True)
        print("  [median] C3 fill emitted", flush=True)
        return True
    return False


def add_doenche_features(scene, key, rects, occupied, stats):
    """Cycle 4: long continuous timber rail pasture fences (25-40 m lines) + trail gates +
    framed large trailhead boards along Doenche NSG paths across all reserve blocks."""
    def path_pts(wid):
        for st in OSM_STREETS:
            if str(st.get("id", "")).endswith(wid):
                return [(float(p[0]), float(p[1])) for p in (st.get("geometry_world") or [])]
        return []

    sign_cache = {}

    def sign_mat(text):
        if text not in sign_cache:
            sign_cache[text] = scene.mat_bank.make_shop_sign_tex(text[:24], bg_rgb=(16, 62, 34), fg_rgb=(246, 244, 236))
        return sign_cache[text]

    def add_trail_sign(x, z, yaw_deg, text):
        if not inr_rect(x, z, rects[0], 1.4):
            return False
        if _covers_asphalt(scene, x, z, pad=0.55):
            return False
        for bx0, bx1, bz0, bz1 in occupied:
            if bx0 - 0.6 <= x <= bx1 + 0.6 and bz0 - 0.6 <= z <= bz1 + 0.6:
                return False
        gy = float(footprint_min_ground_y(scene.fsb, x, z, footprint_r=0.55))
        a = math.radians(yaw_deg)
        ca, sa = math.cos(a), math.sin(a)
        add_world_cyl(scene, x, z, gy - 0.40, gy + 1.92, 0.075, "TimberOakDE", segs=6, cap_top=True)
        bx, bz = x + ca * 0.035, z + sa * 0.035
        bw, bh = 0.92, 0.44
        rx, rz = -sa, ca
        pts_f = []
        for (u, v) in ((-bw, -bh), (bw, -bh), (bw, bh), (-bw, bh)):
            pts_f.append((bx + ca * 0.032 + rx * u, gy + 1.42 + v, bz + sa * 0.032 + rz * u))
        lp = [scene.to_local(*p_) for p_ in pts_f]
        e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
        e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1], lp[3][2] - lp[0][2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fnz = e1[0] * e2[1] - e1[1] * e2[0]
        if fnx * ca + fnz * (-sa) < 0.0:
            lp = [lp[1], lp[0], lp[3], lp[2]]
        scene.mesh.add_face([scene.mesh.add_vert(*p_) for p_ in lp], sign_mat(text),
                            uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        add_oriented_bar(scene, bx - ca * 0.02, gy + 1.42, bz - sa * 0.02, a, 1.94, 0.06, 0.92, "TimberOakDE")
        stats["trail_signs"] = stats.get("trail_signs", 0) + 1
        return True

    def add_rail_fence(pts_xz, height=1.05, spacing=2.5, max_posts=18):
        """Rustic 2-rail timber pasture fence: posts buried 0.45 m + 2 rails per span."""
        n_posts = 0
        prev = None
        for pi in range(len(pts_xz) - 1):
            a, b_ = pts_xz[pi], pts_xz[pi + 1]
            segL = math.hypot(b_[0] - a[0], b_[1] - a[1])
            ns = max(1, int(round(segL / spacing)))
            for k in range(ns + (1 if pi == len(pts_xz) - 2 else 0)):
                if n_posts >= max_posts:
                    break
                t = k / float(ns)
                px, pz = a[0] + (b_[0] - a[0]) * t, a[1] + (b_[1] - a[1]) * t
                ok = inr_rect(px, pz, rects[0], 1.3) and not _covers_asphalt(scene, px, pz, pad=0.55)
                if ok:
                    for bx0, bx1, bz0, bz1 in occupied:
                        if bx0 - 0.55 <= px <= bx1 + 0.55 and bz0 - 0.55 <= pz <= bz1 + 0.55:
                            ok = False
                            break
                if not ok:
                    prev = None
                    continue
                gy = float(footprint_min_ground_y(scene.fsb, px, pz, footprint_r=0.30))
                add_world_box(scene, px - 0.055, gy - 0.45, pz - 0.055, px + 0.055, gy + height + 0.08, pz + 0.055,
                              "TimberWeatheredDE")
                n_posts += 1
                if prev is not None:
                    qx, qz, qy = prev
                    dl = math.hypot(px - qx, pz - qz)
                    if dl <= spacing * 1.6:
                        yaw = math.atan2(pz - qz, px - qx)
                        my = 0.5 * (gy + qy)
                        mx_, mz_ = 0.5 * (px + qx), 0.5 * (pz + qz)
                        add_oriented_bar(scene, mx_, my + 0.56, mz_, yaw, dl + 0.05, 0.05, 0.085, "TimberWeatheredDE")
                        add_oriented_bar(scene, mx_, my + 0.96, mz_, yaw, dl + 0.05, 0.05, 0.085, "TimberWeatheredDE")
                        stats["fence_rails"] = stats.get("fence_rails", 0) + 2
                prev = (px, pz, gy)
        return n_posts

    def add_trail_gate(x, z, yaw_deg, label="RUNDWEG DOENCHE"):
        if not inr_rect(x, z, rects[0], 1.5) or _covers_asphalt(scene, x, z, pad=0.7):
            return False
        for bx0, bx1, bz0, bz1 in occupied:
            if bx0 - 0.7 <= x <= bx1 + 0.7 and bz0 - 0.7 <= z <= bz1 + 0.7:
                return False
        gy = float(footprint_min_ground_y(scene.fsb, x, z, footprint_r=0.9))
        a = math.radians(yaw_deg)
        ca, sa = math.cos(a), math.sin(a)
        for sgn in (-1.0, 1.0):
            px, pz = x + ca * sgn * 0.82, z + sa * sgn * 0.82
            add_world_box(scene, px - 0.09, gy - 0.45, pz - 0.09, px + 0.09, gy + 1.42, pz + 0.09, "TimberOakDE")
            add_world_box(scene, px - 0.12, gy + 1.42, pz - 0.12, px + 0.12, gy + 1.50, pz + 0.12, "TimberWeatheredDE")
        for ry in (0.42, 0.82, 1.20):
            add_oriented_bar(scene, x, gy + ry, z, a, 1.52, 0.055, 0.085, "TimberWeatheredDE")
        add_trail_sign(x - sa * 1.15, z + ca * 1.15, yaw_deg, label)
        stats["trail_gates"] = stats.get("trail_gates", 0) + 1
        return True

    def densify(poly, step=2.0):
        out = []
        for i in range(len(poly) - 1):
            ax, az = poly[i]
            bx, bz = poly[i + 1]
            L = math.hypot(bx - ax, bz - az)
            if L < 0.4:
                continue
            nn = max(1, int(math.ceil(L / step)))
            for k in range(nn):
                out.append((ax + (bx - ax) * k / nn, az + (bz - az) * k / nn))
        if poly:
            out.append(poly[-1])
        return out

    def fence_path(wid, side_list=(1.0,), off=2.15, max_lines=2, line_pts=15, skip_occ=True):
        """Find contiguous clear runs along densified path offset and emit 25-38 m 2-rail fences."""
        poly = path_pts(wid)
        if not poly:
            return
        dense = densify(poly, 2.0)
        nd = len(dense)
        if nd < 5:
            return
        emitted_lines = []
        for side in side_list:
            pts = []
            for i in range(nd):
                a = dense[max(0, i - 1)]
                b = dense[min(nd - 1, i + 1)]
                dx, dz = b[0] - a[0], b[1] - a[1]
                L = math.hypot(dx, dz) or 1.0
                ox, oz = dense[i][0] - dz / L * side * off, dense[i][1] + dx / L * side * off
                pts.append((ox, oz))
            # mark valid positions
            valid = []
            for (px, pz) in pts:
                ok = inr_rect(px, pz, rects[0], 1.5) and not _covers_asphalt(scene, px, pz, pad=0.55)
                if ok and skip_occ:
                    for bx0, bx1, bz0, bz1 in occupied:
                        if bx0 - 0.55 <= px <= bx1 + 0.55 and bz0 - 0.55 <= pz <= bz1 + 0.55:
                            ok = False
                            break
                valid.append(ok)
            # collect contiguous runs
            runs = []
            cur = []
            for i, ok in enumerate(valid):
                if ok:
                    cur.append(i)
                else:
                    if len(cur) >= line_pts:
                        runs.append((cur[0], cur[-1]))
                    cur = []
            if len(cur) >= line_pts:
                runs.append((cur[0], cur[-1]))
            runs.sort(key=lambda r: -(r[1] - r[0]))
            for (r0, r1) in runs:
                if len(emitted_lines) >= max_lines:
                    return
                seg = pts[r0:r1 + 1]
                # split long run into chunks of <= line_pts (distinct fence lines, gated ends)
                step_c = line_pts - 1
                j = 0
                while j + step_c <= len(seg) - 1 and len(emitted_lines) < max_lines:
                    sub = seg[j:j + step_c + 1]
                    mid = sub[len(sub) // 2]
                    if any(math.hypot(mid[0] - em[0], mid[1] - em[1]) < 12.0 for em in emitted_lines):
                        j += step_c
                        continue
                    n_p = add_rail_fence(sub, max_posts=line_pts)
                    if n_p >= 6:
                        emitted_lines.append(mid)
                        # trail gate at one end of the new continuous line (every other line)
                        if len(emitted_lines) % 2 == 1:
                            ga = sub[0]
                            gb = sub[1]
                            gyaw = math.degrees(math.atan2(gb[0] - ga[0], gb[1] - ga[1]))
                            add_trail_gate(ga[0], ga[1], gyaw + 90.0, "RUNDWEG DOENCHE")
                    j += step_c

    if key == "ks068_ne_lfs_west":
        # Doenche north-west: pasture fence lines (trimmed to free tri budget for LFS road-frontage props)
        fence_path("41262443", side_list=(-1.0, 1.0), off=2.2, max_lines=1, line_pts=15)
        fence_path("123392954", side_list=(1.0, -1.0), off=2.25, max_lines=1, line_pts=12)
        for (sx, sz, yw, txt) in [
            (1818.0, -5028.0, 120.0, "WEIDETIERE BITTE AUF WEGEN BLEIBEN"),
            (1700.0, -4920.0, 200.0, "RUNDWEG DOENCHE"),
            (1618.0, -5102.0, 30.0, "NSG DOENCHE"),
            (1540.0, -4820.0, 150.0, "NSG DOENCHE KERNZONE"),
        ]:
            add_trail_sign(sx, sz, yw, txt)

    elif key == "ks068_ne_doenche_east":
        # Doenche east: rich reserve fencing along Freilandlabor track, diagonal path & reserve edge
        fence_path("123392971", side_list=(1.0, -1.0), off=2.2, max_lines=2, line_pts=15)
        fence_path("123392954", side_list=(-1.0, 1.0), off=2.25, max_lines=2, line_pts=15)
        fence_path("41262443", side_list=(1.0, -1.0), off=2.2, max_lines=2, line_pts=15)
        for (sx, sz, yw, txt) in [
            (1980.0, -4812.0, 180.0, "FREILANDLABOR DOENCHE"),
            (1957.0, -5230.0, 180.0, "NSG DOENCHE"),
            (2040.0, -5212.0, 150.0, "WANDERPARKPLATZ DOENCHE"),
            (2064.0, -4988.0, 130.0, "NSG DOENCHE RUNDWEG"),
            (2012.0, -4940.0, 170.0, "WEIDETIERE BITTE AUF WEGEN BLEIBEN"),
            (1990.0, -5066.0, 140.0, "NSG DOENCHE KERNZONE"),
        ]:
            add_trail_sign(sx, sz, yw, txt)
        # Wanderparkplatz Doenche large framed trailhead board (verified clear flat site)
        add_trailhead_board(scene, 2028.0, -5210.0, 80.0, "WANDERPARKPLATZ DOENCHE", "NSG RUNDWEG  |  WEIDEPROJEKT",
                            occupied=occupied, stats=stats)

    elif key == "ks068_e_valley_s":
        # Doenche south edge: fence along footway 134931689 eastern meadow edge + signs/gate
        fence_path("134931689", side_list=(1.0, -1.0), off=2.2, max_lines=3, line_pts=15)
        for (sx, sz, yw, txt) in [
            (1948.0, -5442.0, 190.0, "NSG DOENCHE"),
            (1892.0, -5428.0, 205.0, "WEIDETIERE BITTE AUF WEGEN BLEIBEN"),
            (1928.0, -5388.0, 200.0, "WANDERPARKPLATZ DOENCHE"),
            (1880.0, -5350.0, 150.0, "RUNDWEG DOENCHE"),
        ]:
            add_trail_sign(sx, sz, yw, txt)

    elif key == "ks068_e_valley_n":
        fence_path("134931689", side_list=(-1.0, 1.0), off=2.2, max_lines=1, line_pts=14)
        for (sx, sz, yw, txt) in [
            (1768.0, -5598.0, 70.0, "DOENCHE WIESENTAL"),
            (1838.0, -5500.0, 190.0, "NSG DOENCHE"),
            (1876.0, -5528.0, 150.0, "RUNDWEG DOENCHE"),
        ]:
            add_trail_sign(sx, sz, yw, txt)


def add_lfs_cycle4_yard(scene, occupied, stats, rects, budget_tris=None):
    """Cycle 4 LFS fire-academy yard: concrete forecourt apron in front of the vehicle bays with
    red painted bay markings, concrete mock breach/rescue wall, charred burn-house, hose/hydrant manifold stations."""
    fs = scene.fsb
    def tri_ok(est=600):
        return budget_tris is None or (scene.mesh.triangle_count() + est <= int(budget_tris) + 600)
    def q_up(x0, z0, x1, z1, y0, y1, mat):
        lp = [scene.to_local(x0, y0, z0), scene.to_local(x1, y0, z0),
              scene.to_local(x1, y1, z1), scene.to_local(x0, y1, z1)]
        scene.mesh.add_quad_auto_uv(lp[0], lp[1], lp[2], lp[3], mat, force_up=True)
    def q_v(xa, za, xb, zb, y0a, y1a, y0b, y1b, mat, out):
        lp = [scene.to_local(xa, y0a, za), scene.to_local(xb, y0b, zb),
              scene.to_local(xb, y1b, zb), scene.to_local(xa, y1a, za)]
        e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
        e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1], lp[3][2] - lp[0][2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fnz = e1[0] * e2[1] - e1[1] * e2[0]
        if fnx * out[0] + fnz * (-out[1]) < 0.0:
            lp = [lp[1], lp[0], lp[3], lp[2]]
        idxs = [scene.mesh.add_vert(*q) for q in lp]
        scene.mesh.add_face(idxs, mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)

    # ---- 1. Fire station forecourt apron (north face z=-5198 -> asphalt edge) ----
    fire = None
    for b in scene.building_records:
        if getattr(b, "name", "").endswith("fire_station"):
            fire = b
            break
    if fire is not None and tri_ok(900):
        fp = [(float(p[0]), float(p[1])) for p in fire.footprint]
        xmin = min(p[0] for p in fp); xmax = max(p[0] for p in fp)
        zmax = max(p[1] for p in fp)
        zin = zmax + 0.38
        cols = []
        x = xmin + 0.32
        while x <= xmax - 0.25:
            # clamp outer z against asphalt with 0.24 m pad
            zo = zmax + 0.44
            last = None
            zz = zo
            while zz < zmax + 14.0:
                if fs.has_asphalt_pad(x, zz, pad=0.24, eps=0.0):
                    break
                last = zz
                zz += 0.08
            if last is not None and last - zin >= 0.9:
                cols.append((round(x, 2), round(last, 2)))
            x += 3.15
        ap_ok = len(cols) >= 3
        if ap_ok:
            # verify every corner/edge sample off asphalt
            for i, (cx_, cz_) in enumerate(cols):
                for zq in (zin, 0.5 * (zin + cz_), cz_):
                    for ox in (-0.12, 0.0, 0.12):
                        if fs.has_asphalt_pad(cx_ + ox, zq, pad=0.05, eps=0.0):
                            ap_ok = False
                            break
                    if not ap_ok:
                        break
                if not ap_ok:
                    break
        if ap_ok:
            def gy_at(px, pz):
                return float(sample_ground_y(fs, px, pz))
            top_h = 0.045
            for i in range(len(cols) - 1):
                xa, zoa = cols[i]
                xb, zob = cols[i + 1]
                zo_min = min(zoa, zob)
                nz = max(2, int(round((zo_min - zin) / 1.35)))
                for k in range(nz):
                    za = zin + (zo_min - zin) * k / nz
                    zb = zin + (zo_min - zin) * (k + 1) / nz
                    lp = [scene.to_local(xa, gy_at(xa, za) + top_h, za),
                          scene.to_local(xb, gy_at(xb, za) + top_h, za),
                          scene.to_local(xb, gy_at(xb, zb) + top_h, zb),
                          scene.to_local(xa, gy_at(xa, zb) + top_h, zb)]
                    scene.mesh.add_quad_auto_uv(lp[0], lp[1], lp[2], lp[3], "ParkBayDE", force_up=True)
                # outer lip to column edge zo (tapered)
                if zoa > zo_min + 0.08 or zob > zo_min + 0.08:
                    lp = [scene.to_local(xa, gy_at(xa, zo_min) + top_h, zo_min),
                          scene.to_local(xb, gy_at(xb, zo_min) + top_h, zo_min),
                          scene.to_local(xb, gy_at(xb, zob) + top_h, zob),
                          scene.to_local(xa, gy_at(xa, zoa) + top_h, zoa)]
                    scene.mesh.add_quad_auto_uv(lp[0], lp[1], lp[2], lp[3], "ParkBayDE", force_up=True)
                # buried front skirt along asphalt-side edge
                q_v(xa, zoa, xb, zob, gy_at(xa, zoa) + top_h - 0.42, gy_at(xa, zoa) + top_h,
                    gy_at(xb, zob) + top_h - 0.42, gy_at(xb, zob) + top_h, "ParkBayDE", (0.0, 1.0))
            # left & right boundary skirts + wall-side skirt
            for (xi, zi) in ((cols[0][0], cols[0][1]), (cols[-1][0], cols[-1][1])):
                pass
            xa, zoa = cols[0]
            xb, zob = cols[-1]
            q_v(xa, zin, xa, zoa, gy_at(xa, zin) + top_h, gy_at(xa, zin) + top_h,
                gy_at(xa, zoa) + top_h, gy_at(xa, zoa) + top_h, "ParkBayDE", (-1.0, 0.0))
            # wall-side skirt
            q_v(cols[0][0], zin, cols[-1][0], zin,
                gy_at(cols[0][0], zin) + top_h - 0.35, gy_at(cols[0][0], zin) + top_h,
                gy_at(cols[-1][0], zin) + top_h - 0.35, gy_at(cols[-1][0], zin) + top_h, "ParkBayDE", (0.0, -1.0))
            # red painted apparatus bay outlines + white stop bars strictly off asphalt
            for k in range(4):
                xc = xmin + 9.0 + 10.5 * k
                bw2 = 2.32
                z1p = zmax + 0.95
                z2p = zmax + 5.85
                vtx = [(xc - bw2, z1p), (xc + bw2, z1p), (xc + bw2, z2p), (xc - bw2, z2p)]
                if any(fs.has_asphalt_pad(px, pz, pad=0.10, eps=0.0) for px, pz in vtx):
                    z2p = zmax + 4.6
                    vtx = [(xc - bw2, z1p), (xc + bw2, z1p), (xc + bw2, z2p), (xc - bw2, z2p)]
                    if any(fs.has_asphalt_pad(px, pz, pad=0.10, eps=0.0) for px, pz in vtx):
                        continue
                yp = 0.022
                # red perimeter stripe (4 bars)
                for (ax_, az_, bx_, bz_) in (
                    (xc - bw2, z1p, xc + bw2, z1p + 0.16),
                    (xc - bw2, z2p - 0.16, xc + bw2, z2p),
                    (xc - bw2, z1p, xc - bw2 + 0.16, z2p),
                    (xc + bw2 - 0.16, z1p, xc + bw2, z2p),
                ):
                    lp = [scene.to_local(ax_, gy_at(ax_, az_) + top_h + yp, az_),
                          scene.to_local(bx_, gy_at(bx_, az_) + top_h + yp, az_),
                          scene.to_local(bx_, gy_at(bx_, bz_) + top_h + yp, bz_),
                          scene.to_local(ax_, gy_at(ax_, bz_) + top_h + yp, bz_)]
                    scene.mesh.add_quad_auto_uv(lp[0], lp[1], lp[2], lp[3], "FireBayRedDE", force_up=True)
                # white centre guide bar inside bay
                lp = [scene.to_local(xc - 0.09, gy_at(xc, z1p + 0.6) + top_h + yp, z1p + 0.6),
                      scene.to_local(xc + 0.09, gy_at(xc, z1p + 0.6) + top_h + yp, z1p + 0.6),
                      scene.to_local(xc + 0.09, gy_at(xc, z2p - 0.6) + top_h + yp, z2p - 0.6),
                      scene.to_local(xc - 0.09, gy_at(xc, z2p - 0.6) + top_h + yp, z2p - 0.6)]
                scene.mesh.add_quad_auto_uv(lp[0], lp[1], lp[2], lp[3], "FireBayWhiteDE", force_up=True)
            stats["lfs_forecourt_apron"] = True
            print(f"  [lfs c4] forecourt apron cols={len(cols)} bays=4", flush=True)

    # ---- 2. Concrete mock breach / rescue training wall at (1856, -5178) ----
    if tri_ok(950):
        bx0, bz0, byaw = 1856.0, -5178.0, 4.0
        a = math.radians(byaw)
        ca, sa = math.cos(a), math.sin(a)
        gy = float(footprint_min_ground_y(fs, bx0, bz0, footprint_r=3.6))
        # footing slab
        add_oriented_bar(scene, bx0, gy + 0.02, bz0, a, 7.2, 1.55, 0.34, "ConcreteLightDE")
        # stepped wall segments along local x with jagged breach opening
        segs = [(-3.35, -2.45, 2.62, "ConcreteLightDE"), (-2.45, -1.70, 2.05, "ConcreteLightDE"),
                (-1.70, -1.05, 1.15, "ConcreteLightDE"), (-1.05, -0.35, 0.55, "ConcreteLightDE"),
                (-0.35, 0.45, 0.42, "BurnCharDE"), (0.45, 1.15, 1.25, "ConcreteLightDE"),
                (1.15, 1.75, 1.95, "ConcreteLightDE"), (1.75, 2.45, 2.62, "ConcreteLightDE"),
                (2.45, 3.35, 2.62, "ConcreteLightDE")]
        for (u0, u1, hh, mat_) in segs:
            uc = 0.5 * (u0 + u1)
            wx = bx0 + ca * uc
            wz = bz0 + sa * uc
            add_oriented_bar(scene, wx, gy + 0.22 + hh * 0.5, wz, a, (u1 - u0), 0.36, hh, mat_)
            # rebar / broken char edges on top of low segments
            if hh < 2.6:
                add_oriented_bar(scene, wx, gy + 0.22 + hh + 0.08, wz, a + 0.3, (u1 - u0) * 0.72, 0.09, 0.16, "BurnSteelDE")
        # yellow steel rescue shoring frame over breach (posts + top beam + cross brace)
        for (ux_, hH) in ((-2.65, 2.95), (2.65, 2.95)):
            wx = bx0 + ca * ux_
            wz = bz0 + sa * ux_
            add_world_box(scene, wx - 0.07, gy - 0.35, wz - 0.07, wx + 0.07, gy + hH, wz + 0.07, "TrainingYellowFrameDE")
        add_oriented_bar(scene, bx0, gy + 2.95, bz0, a, 5.55, 0.12, 0.14, "TrainingYellowFrameDE")
        # broken concrete rubble blocks at base (both sides of breach)
        for (ox, oz, s, hh) in ((-2.1, 0.85, 0.55, 0.42), (-1.3, -0.75, 0.48, 0.34), (-0.5, 0.90, 0.62, 0.38),
                                (0.35, -0.80, 0.50, 0.30), (0.95, 0.75, 0.42, 0.26)):
            wx = bx0 + ca * ox - sa * oz
            wz = bz0 + sa * ox + ca * oz
            g2 = float(footprint_min_ground_y(fs, wx, wz, footprint_r=0.45))
            add_oriented_bar(scene, wx, g2 - 0.12 + hh * 0.5, wz, a + 0.5 * ox, s, s * 0.72, hh + 0.24, "ConcreteLightDE")
        # training hazard board on frame
        add_world_box(scene, bx0 + ca * (-2.65) - 0.30, gy + 1.55, bz0 + sa * (-2.65) - 0.04,
                      bx0 + ca * (-2.65) + 0.30, gy + 1.98, bz0 + sa * (-2.65) + 0.04, "TrainingYellowFrameDE")
        occupied.append((bx0 - 3.7, bx0 + 3.7, bz0 - 1.2, bz0 + 1.2))
        scene.register_collision_box(f"{scene.name}_breach_wall", "wall", bx0, bz0, 6.8, 0.85, byaw, gy, 2.9)
        stats["lfs_breach_wall"] = True
        print("  [lfs c4] mock breach wall", flush=True)

    # ---- 3. Charred burn-house training structure (Cycle 5: road-front at 1915, -5198) ----
    if tri_ok(1200):
        cx, cz = 1915.0, -5198.0
        gy = float(footprint_min_ground_y(fs, cx, cz, footprint_r=2.8))
        L_, W_ = 5.0, 4.0
        x0, x1 = cx - L_ * 0.5, cx + L_ * 0.5
        z0, z1 = cz - W_ * 0.5, cz + W_ * 0.5
        # buried concrete pad
        add_world_box(scene, x0 - 0.35, gy - 0.40, z0 - 0.35, x1 + 0.35, gy + 0.06, z1 + 0.35, "ConcreteLightDE")
        yb = gy + 0.02
        # front (south/+z) wall with open doorway gap x [cx-0.65, cx+0.65] and window opening
        add_world_box(scene, x0, yb, z0, cx - 0.72, yb + 2.15, z0 + 0.26, "BurnCharDE")
        add_world_box(scene, cx + 0.72, yb, z0, x1, yb + 2.15, z0 + 0.26, "BurnCharDE")
        add_world_box(scene, cx - 0.72, yb + 2.15, z0, cx + 0.72, yb + 3.25, z0 + 0.26, "BurnCharDE")
        # rear wall with breach gap (collapsed corner) + left/right walls with window voids
        add_world_box(scene, x0, yb, z1 - 0.26, x0 + 1.45, yb + 3.25, z1, "BurnCharDE")
        add_world_box(scene, x0 + 2.45, yb, z1 - 0.26, x1, yb + 2.35, z1, "BurnCharDE")
        add_world_box(scene, x0 + 1.45, yb, z1 - 0.26, x0 + 2.45, yb + 0.95, z1, "BurnCharDE")  # low sill
        add_world_box(scene, x0, yb, z0 + 0.26, x0 + 0.26, yb + 3.25, z1 - 0.26, "BurnCharDE")
        add_world_box(scene, x1 - 0.26, yb, z0 + 0.26, x1, yb + 3.25, z0 + 1.0, "BurnCharDE")
        add_world_box(scene, x1 - 0.26, yb, z0 + 2.1, x1, yb + 3.25, z1 - 0.26, "BurnCharDE")
        add_world_box(scene, x1 - 0.26, yb, z0 + 1.0, x1, yb + 0.95, z0 + 2.1, "BurnCharDE")
        # exposed burnt steel roof beams + remaining half roof deck (collapsed corner open to sky)
        for ry in (2.85, 3.32, 3.75):
            pass
        for oz_ in (z0 + 0.35, 0.5 * (z0 + z1), z1 - 0.35):
            add_world_box(scene, x0 - 0.10, yb + 3.25, oz_ - 0.07, x1 + 0.10, yb + 3.42, oz_ + 0.07, "BurnSteelDE")
        for ox_ in (x0 + 0.4, cx, x1 - 0.4):
            add_world_box(scene, ox_ - 0.06, yb + 3.42, z0, ox_ + 0.06, yb + 3.55, z1, "BurnSteelDE")
        add_world_box(scene, x0 - 0.08, yb + 3.42, z0 - 0.10, x0 + 2.55, yb + 3.58, z1 + 0.10, "BurnCharDE")
        # charred fallen truss leaning into open corner
        add_oriented_bar(scene, x1 - 0.75, yb + 2.55, z1 - 0.65, math.radians(57.0), 2.9, 0.12, 0.12, "BurnSteelDE")
        # interior second-floor steel platform + ladder + training mannequin silhouette
        add_world_box(scene, x0 + 0.30, yb + 2.25, z0 + 1.55, x0 + 2.55, yb + 2.36, z1 - 0.30, "BurnSteelDE")
        add_world_box(scene, x0 + 2.55, yb + 2.36, z0 + 1.55, x0 + 2.62, yb + 3.30, z1 - 0.30, "TrainingYellowFrameDE")
        for r_ in range(7):
            add_world_box(scene, x0 + 0.55, yb + 0.30 + r_ * 0.30, z0 + 1.35, x0 + 1.25, yb + 0.34 + r_ * 0.30, z0 + 1.41, "TrainingYellowFrameDE")
        for (lx_, lz_) in ((x0 + 0.55, z0 + 1.35), (x0 + 1.25, z0 + 1.35)):
            add_world_box(scene, lx_ - 0.03, yb, lz_ - 0.03, lx_ + 0.03, yb + 2.42, lz_ + 0.03, "TrainingYellowFrameDE")
        # red oil drum + charred debris inside
        add_world_cyl(scene, x0 + 1.2, z1 - 0.9, yb, yb + 0.92, 0.29, "HydrantRedDE", segs=8, cap_top=True)
        # yellow rescue simulated victim board leaning beside front door
        add_world_box(scene, cx + 1.05, yb, z0 + 0.30, cx + 1.40, yb + 1.75, z0 + 0.36, "TrainingYellowFrameDE")
        # hazard sign post beside entrance
        g_s = float(footprint_min_ground_y(fs, cx - 1.15, z0 + 0.75, footprint_r=0.25))
        add_world_cyl(scene, cx - 1.15, z0 + 0.75, g_s - 0.35, g_s + 1.45, 0.045, "GalvSteelDE", segs=6, cap_top=True)
        add_world_box(scene, cx - 1.45, g_s + 1.25, z0 + 0.72, cx - 0.85, g_s + 1.68, z0 + 0.78, "TrainingYellowFrameDE")
        occupied.append((x0 - 0.6, x1 + 0.6, z0 - 0.6, z1 + 0.6))
        scene.register_collision_box(f"{scene.name}_burn_house", "building", cx, cz, L_ + 0.4, W_ + 0.4, 0.0, gy, 3.9)
        stats["lfs_burn_house"] = True
        print("  [lfs c4] burn house", flush=True)

    # ---- 3b. Cycle 5: charred training car wreck beside the burn house ----
    if tri_ok(320):
        wx_, wz_, wyaw_ = 1908.6, -5198.6, 24.0
        if not _covers_asphalt(scene, wx_, wz_, pad=0.8):
            gyw = float(footprint_min_ground_y(fs, wx_, wz_, footprint_r=1.8))
            aw = math.radians(wyaw_)
            caw, saw = math.cos(aw), math.sin(aw)
            # concrete cribbing blocks + charred chassis/cabin/hood shell
            for sgn in (-1.0, 1.0):
                px = wx_ + caw * sgn * 1.15
                pz = wz_ + saw * sgn * 1.15
                add_lbox(scene, px, pz, aw, 0.0, 0.0, gyw - 0.25, gyw + 0.22, 0.9, 1.35, "ConcreteLightDE")
            add_lbox(scene, wx_, wz_, aw, 0.0, 0.0, gyw + 0.20, gyw + 0.78, 3.75, 1.55, "BurnCharDE")
            add_lbox(scene, wx_, wz_, aw, -0.25, 0.0, gyw + 0.76, gyw + 1.32, 1.95, 1.36, "BurnCharDE")
            add_lbox(scene, wx_, wz_, aw, 1.35, 0.0, gyw + 0.72, gyw + 1.02, 1.05, 1.42, "BurnCharDE")
            # charred steel roof frame + exposed axle beams
            add_lbox(scene, wx_, wz_, aw, -0.25, 0.0, gyw + 1.30, gyw + 1.37, 1.55, 1.10, "BurnSteelDE")
            for sgn in (-1.0, 1.0):
                add_lbox(scene, wx_, wz_, aw, 0.0, sgn * 0.72, gyw + 0.22, gyw + 0.34, 3.2, 0.12, "BurnSteelDE")
            occupied.append((wx_ - 2.2, wx_ + 2.2, wz_ - 2.2, wz_ + 2.2))
            stats["lfs_burnt_wreck"] = True

    # ---- 3c. Cycle 6: fire-engine training silhouette (LF-Trainingsattrappe) on forecourt bay 2 ----
    # Cycle 6: centered at fzmax + 4.90 (inside painted bay 2 outline) with 5x5 envelope check,
    # verified clear of the east approach asphalt by 1.0 m (road_hits=0).
    if tri_ok(720) and fire is not None:
        fpf = [(float(p[0]), float(p[1])) for p in fire.footprint]
        fxmin = min(p[0] for p in fpf)
        fzmax = max(p[1] for p in fpf)
        vx = fxmin + 9.0 + 10.5 * 2
        vz = fzmax + 4.90
        vL, vW, vH = 5.55, 2.32, 2.72
        # verify every envelope sample off asphalt & off buildings (5x5 grid, pad 0.14)
        v_ok = True
        for lz in (-2.80, -1.40, 0.0, 1.40, 2.80):
            for lx in (-1.30, -0.65, 0.0, 0.65, 1.30):
                qx, qz = vx + lx, vz + lz
                if _covers_asphalt(scene, qx, qz, pad=0.14) or fs.has_asphalt_pad(qx, qz, pad=0.14, eps=0.0):
                    v_ok = False
                    break
                for bx0, bx1, bz0, bz1 in occupied:
                    if bx0 - 0.15 <= qx <= bx1 + 0.15 and bz0 - 0.15 <= qz <= bz1 + 0.15:
                        v_ok = False
                        break
            if not v_ok:
                break
        if v_ok:
            gyv = float(sample_ground_y(fs, vx, vz)) + 0.05
            # Cycle 9: explicit local frame yaw=0 -> lx=world x (width, +/-1.2), ly=world z (length, +nose toward road)
            av = 0.0
            def elb(lx_, ly_, y0_, y1_, sx_, sy_, mat_, sb_=False):
                add_lbox(scene, vx, vz, av, lx_, ly_, y0_, y1_, sx_, sy_, mat_, skip_bottom=sb_)
            # underframe / chassis skirts
            elb(0.0, 0.0, gyv + 0.30, gyv + 0.64, 2.08, 5.40, "DarkMetalFrameDE")
            # rear apparatus body (red) + white roof
            elb(0.0, -1.25, gyv + 0.64, gyv + 2.62, 2.34, 3.28, "FireBayRedDE")
            elb(0.0, -1.25, gyv + 2.62, gyv + 2.78, 2.38, 3.34, "FireBayWhiteDE")
            # continuous white reflective belt stripe along both sides
            elb(0.0, -0.35, gyv + 1.32, gyv + 1.50, 2.37, 4.86, "FireBayWhiteDE")
            # brushed-steel roll-up equipment lockers on both sides of apparatus body
            for sgn in (-1.0, 1.0):
                for lz_ in (-2.34, -1.25, -0.16):
                    elb(sgn * 1.185, lz_, gyv + 0.94, gyv + 2.34, 0.04, 0.94, "GalvSteelDE")
                elb(sgn * 1.205, -1.25, gyv + 2.38, gyv + 2.46, 0.03, 3.06, "DarkMetalFrameDE")
            # crew cab (red) + white roof cap + sloped white roof fairing
            elb(0.0, 1.55, gyv + 0.64, gyv + 2.34, 2.26, 2.16, "FireBayRedDE")
            elb(0.0, 1.42, gyv + 2.34, gyv + 2.52, 2.12, 1.76, "FireBayWhiteDE")
            elb(0.0, 2.40, gyv + 2.20, gyv + 2.34, 2.14, 0.42, "FireBayWhiteDE")
            # Cycle 10: sloped windscreen with dark surround, frame pillars, centre divider and roof brow
            def wq(p0_, p1_, p2_, p3_, mat_):
                lp_ = [scene.to_local(*q) for q in (p0_, p1_, p2_, p3_)]
                scene.mesh.add_quad_auto_uv(lp_[0], lp_[1], lp_[2], lp_[3], mat_, force_up=False)
            zb_, yb_ = vz + 2.695, gyv + 1.28
            zt_, yt_ = vz + 2.545, gyv + 2.18
            # surround backing (dark) - slightly wider/taller than glass
            wq((vx - 1.05, yb_ - 0.06, zb_ + 0.018), (vx + 1.05, yb_ - 0.06, zb_ + 0.018),
               (vx + 1.05, yt_ + 0.06, zt_ + 0.018), (vx - 1.05, yt_ + 0.06, zt_ + 0.018), "DarkMetalFrameDE")
            # dark rubber gasket + reflective glass (inset)
            wq((vx - 0.96, yb_ + 0.06, zb_ + 0.042), (vx + 0.96, yb_ + 0.06, zb_ + 0.042),
               (vx + 0.96, yt_ - 0.06, zt_ + 0.042), (vx - 0.96, yt_ - 0.06, zt_ + 0.042), "THA7WindowAtlasDE")
            # centre pillar + top/bottom trim on windscreen
            wq((vx - 0.035, yb_ + 0.06, zb_ + 0.058), (vx + 0.035, yb_ + 0.06, zb_ + 0.058),
               (vx + 0.035, yt_ - 0.06, zt_ + 0.058), (vx - 0.035, yt_ - 0.06, zt_ + 0.058), "DarkMetalFrameDE")
            wq((vx - 0.96, yb_ + 0.52, zb_ + 0.056), (vx + 0.96, yb_ + 0.52, zb_ + 0.056),
               (vx + 0.96, yb_ + 0.58, zb_ + 0.056), (vx - 0.96, yb_ + 0.58, zb_ + 0.056), "CarGraphiteLiteDE")
            # white roof brow lip over the windscreen top
            wq((vx - 1.06, yt_ + 0.05, zt_ + 0.02), (vx + 1.06, yt_ + 0.05, zt_ + 0.02),
               (vx + 1.06, yt_ + 0.17, zt_ - 0.12), (vx - 1.06, yt_ + 0.17, zt_ - 0.12), "FireBayWhiteDE")
            # front corner pillar fills (wedge sides between lower front and sloped glass)
            for sgn in (-1.0, 1.0):
                wq((vx + sgn * 1.12, gyv + 1.26, zb_ + 0.01), (vx + sgn * 1.12, yt_ + 0.24, zt_ + 0.01),
                   (vx + sgn * 1.13, yt_ + 0.24, zt_ - 0.40), (vx + sgn * 1.13, gyv + 1.26, zb_ - 0.24), "FireBayRedDE")
            # cab side windows (upper long + lower cab door) + door mirrors + door split
            for sgn in (-1.0, 1.0):
                elb(sgn * 1.135, 1.66, gyv + 1.32, gyv + 2.12, 0.03, 1.20, "THA7WindowAtlasDE")
                elb(sgn * 1.135, 1.02, gyv + 1.32, gyv + 2.12, 0.03, 0.40, "THA7WindowAtlasDE")
                elb(sgn * 1.24, 2.28, gyv + 1.44, gyv + 1.96, 0.16, 0.10, "DarkMetalFrameDE")
                elb(sgn * 1.14, 1.48, gyv + 0.98, gyv + 2.30, 0.035, 0.06, "DarkMetalFrameDE")  # door split
                # cab step / running board below doors
                elb(sgn * 1.17, 1.45, gyv + 0.62, gyv + 0.72, 0.18, 1.34, "GalvSteelDE")
            # front grille + silver/white bumper + headlights + yellow bumper chevron + fog lamps
            elb(0.0, 2.70, gyv + 0.88, gyv + 1.22, 1.74, 0.07, "DarkMetalFrameDE")
            elb(0.0, 2.76, gyv + 0.48, gyv + 0.86, 2.34, 0.18, "FireBayWhiteDE")
            for sgn in (-1.0, 1.0):
                elb(sgn * 0.86, 2.73, gyv + 0.94, gyv + 1.16, 0.34, 0.05, "GalvSteelDE")
                elb(sgn * 0.90, 2.862, gyv + 0.56, gyv + 0.70, 0.20, 0.03, "TrainingYellowFrameDE")
            elb(0.0, 2.855, gyv + 0.60, gyv + 0.78, 2.26, 0.02, "TrainingYellowFrameDE")
            # roof ladder on rear body (rails + rungs) + blue/white light bar on cab roof
            for sgn in (-1.0, 1.0):
                elb(sgn * 0.36, -1.25, gyv + 2.80, gyv + 2.90, 0.07, 3.04, "GalvSteelDE")
            for k_ in range(6):
                elb(0.0, -1.25 + (k_ - 2.5) * 0.48, gyv + 2.82, gyv + 2.88, 0.78, 0.05, "GalvSteelDE")
            elb(0.0, 1.80, gyv + 2.54, gyv + 2.68, 1.18, 0.26, "KurhessBlueDE")
            for sgn in (-1.0, 1.0):
                elb(sgn * 0.63, 1.80, gyv + 2.56, gyv + 2.66, 0.12, 0.26, "FireBayWhiteDE")
            # rear hose reel tailboard + white bumper + tail lights
            elb(0.0, -2.78, gyv + 0.86, gyv + 1.72, 1.86, 0.22, "HydrantRedDE")
            elb(0.0, -2.90, gyv + 0.52, gyv + 0.82, 2.22, 0.10, "FireBayWhiteDE")
            for sgn in (-1.0, 1.0):
                elb(sgn * 0.92, -2.90, gyv + 1.10, gyv + 1.32, 0.28, 0.05, "HydrantRedDE")
            # 4 wheels (tire + silver rim + dark hub) + red wheel-arch flares
            for sgn in (-1.0, 1.0):
                for wz_ in (-1.72, 1.72):
                    elb(sgn * 1.06, wz_, gyv + 0.02, gyv + 0.88, 0.28, 0.88, "CarTireDE")
                    elb(sgn * 1.21, wz_, gyv + 0.18, gyv + 0.72, 0.03, 0.46, "CarRimDE")
                    elb(sgn * 1.23, wz_, gyv + 0.34, gyv + 0.56, 0.02, 0.20, "DarkMetalFrameDE")
                    elb(sgn * 1.15, wz_, gyv + 0.86, gyv + 0.96, 0.14, 1.02, "FireBayRedDE")
            occupied.append((vx - 2.0, vx + 2.0, vz - 3.0, vz + 3.0))
            stats["lfs_training_vehicle"] = True
            print(f"  [lfs c6] training engine silhouette at ({vx:.1f},{vz:.1f})", flush=True)

    # ---- 3d. Cycle 5: steel ladder-training rack near forecourt east corner ----
    if tri_ok(220):
        lrx, lrz = 1898.0, -5195.5
        if not _covers_asphalt(scene, lrx, lrz, pad=0.8) and not any(
                bx0 - 0.8 <= lrx <= bx1 + 0.8 and bz0 - 0.8 <= lrz <= bz1 + 0.8 for bx0, bx1, bz0, bz1 in occupied):
            gyl = float(footprint_min_ground_y(fs, lrx, lrz, footprint_r=1.6))
            al = math.radians(8.0)
            # A-frame posts & cross beams
            for sgn in (-1.0, 1.0):
                add_lbox(scene, lrx, lrz, al, 0.0, sgn * 1.15, gyl - 0.25, gyl + 2.05, 0.12, 0.12, "GalvSteelDE")
            add_lbox(scene, lrx, lrz, al, 0.0, -1.15, gyl + 1.98, gyl + 2.10, 2.9, 0.10, "GalvSteelDE")
            add_lbox(scene, lrx, lrz, al, 0.0, 1.15, gyl + 1.98, gyl + 2.10, 2.9, 0.10, "GalvSteelDE")
            add_lbox(scene, lrx, lrz, al, 0.0, 0.0, gyl + 0.55, gyl + 0.67, 2.7, 0.10, "GalvSteelDE")
            # 3 leaning silver training ladders
            for k, lz_ in enumerate((-0.62, 0.0, 0.62)):
                add_lbox(scene, lrx, lrz, al, 0.0, lz_, gyl + 0.15, gyl + 2.85, 0.075, 0.075, "SignWhiteDE")
                add_lbox(scene, lrx, lrz, al, 0.34, lz_, gyl + 0.15, gyl + 2.85, 0.075, 0.075, "SignWhiteDE")
                for r_ in range(5):
                    add_lbox(scene, lrx, lrz, al, 0.17, lz_, gyl + 0.55 + r_ * 0.44, gyl + 0.62 + r_ * 0.44, 0.34, 0.055, "GalvSteelDE")
            occupied.append((lrx - 1.6, lrx + 1.6, lrz - 1.5, lrz + 1.5))
            stats["lfs_ladder_rack"] = True

    # ---- 4. Hose / hydrant manifold stations (3x) ----
    stations = [(1850.0, -5172.0, 18.0), (1850.0, -5174.0, -14.0), (1860.0, -5176.0, 6.0)]
    ns = 0
    for (hx, hz, yw) in stations:
        if _covers_asphalt(scene, hx, hz, pad=0.55):
            continue
        bad_o = False
        for bx0_, bx1_, bz0_, bz1_ in occupied:
            if bx0_ - 0.8 <= hx <= bx1_ + 0.8 and bz0_ - 0.8 <= hz <= bz1_ + 0.8:
                bad_o = True
                break
        if bad_o:
            continue
        gy = float(footprint_min_ground_y(fs, hx, hz, footprint_r=0.8))
        add_world_box(scene, hx - 0.75, gy - 0.32, hz - 0.62, hx + 0.75, gy + 0.07, hz + 0.62, "ConcreteLightDE")
        a = math.radians(yw)
        ca, sa = math.cos(a), math.sin(a)
        # twin red manifold risers + cross manifold pipe + yellow handwheels + brass caps
        for sgn in (-0.48, 0.48):
            px, pz = hx + ca * sgn, hz + sa * sgn
            add_world_cyl(scene, px, pz, gy + 0.05, gy + 1.12, 0.085, "FireBayRedDE", segs=8, cap_top=True)
            add_world_cyl(scene, px, pz, gy + 1.12, gy + 1.20, 0.12, "GalvSteelDE", segs=8, cap_top=True)
            add_world_cyl(scene, px, pz, gy + 1.20, gy + 1.26, 0.09, "TrainingYellowFrameDE", segs=8, cap_top=True)
        add_oriented_bar(scene, hx, gy + 0.84, hz, a, 1.12, 0.11, 0.11, "FireBayRedDE")
        for sgn in (-1.0, 1.0):
            px, pz = hx - sa * 0.14 * sgn, hz + ca * 0.14 * sgn
            add_world_cyl(scene, px, pz, gy + 0.62, gy + 0.76, 0.055, "HydrantRedDE", segs=6, cap_top=True)
            add_world_cyl(scene, px, pz, gy + 0.76, gy + 0.80, 0.035, "GalvSteelDE", segs=6, cap_top=True)
        # coiled hose reel on side frame (canvas loops + steel reel hub)
        rx_, rz_ = hx + sa * 0.58, hz - ca * 0.58
        add_world_box(scene, rx_ - 0.05, gy + 0.05, rz_ - 0.05, rx_ + 0.05, gy + 0.92, rz_ + 0.05, "BurnSteelDE")
        for rr in (0.20, 0.29):
            for ang_ in (0.0, math.pi * 0.5):
                add_oriented_bar(scene, rx_ + ca * 0.05, gy + 0.62, rz_ + sa * 0.05, a + ang_, rr * 2.0, 0.09, 0.09, "HoseCanvasDE")
        stats["lfs_hose_stations"] = stats.get("lfs_hose_stations", 0) + 1
        ns += 1
    if ns:
        print(f"  [lfs c4] {ns} hose manifold stations", flush=True)
    return True


def add_lfs_yard_props(scene, occupied, stats, rects, wx_t=1838.0, wz_t=-5156.0, budget_tris=None):
    """Realistic LFS training yard apparatus beside the 4-storey drill tower:
    training container, scaffold/climbing tower, hose drying rack, red hydrant stanchions,
    pallet stack + practice hazard bollards. All grounded & strictly off asphalt."""
    placed = []

    def yard_ok(x, z, rx, rz, pad=0.9, yaw_deg=0.0, check_occ=True):
        if not inr_rect(x, z, rects[0], 2.5):
            return False
        a = math.radians(yaw_deg)
        ca, sa = math.cos(a), math.sin(a)
        for lx in (-rx, 0.0, rx):
            for lz in (-rz, 0.0, rz):
                qx, qz = x + lx * ca - lz * sa, z + lx * sa + lz * ca
                if not inr_rect(qx, qz, rects[0], 2.0):
                    return False
                if _covers_asphalt(scene, qx, qz, pad=pad):
                    return False
                if check_occ:
                    for bx0, bx1, bz0, bz1 in occupied:
                        if bx0 - 0.55 <= qx <= bx1 + 0.55 and bz0 - 0.55 <= qz <= bz1 + 0.55:
                            return False
        if check_occ and any(math.hypot(x - px, z - pz) < 3.8 for px, pz in placed):
            return False
        return True

    def find_spot(cands, rx, rz, pad=0.9):
        for (x, z, yw) in cands:
            if yard_ok(x, z, rx, rz, pad=pad, yaw_deg=yw):
                return (x, z, yw)
        return None

    def tri_ok(est=700):
        return budget_tris is None or (scene.mesh.triangle_count() + est <= int(budget_tris))

    # 1) Training container (20-ft ISO container, dark green with corrugation, corner castings, double doors, lock rods)
    spot = None
    if tri_ok(900):
        spot = find_spot([
            (1857.5, -5166.5, 12.0), (1855.0, -5168.0, 6.0), (1860.0, -5163.0, -8.0),
            (1852.0, -5169.5, 18.0), (1822.0, -5167.5, 10.0), (1848.0, -5168.0, 15.0),
        ], 3.4, 1.6, pad=0.7)
    if spot:
        cx, cz, yw = spot
        gy = float(footprint_min_ground_y(scene.fsb, cx, cz, footprint_r=3.3))
        # concrete bearer pad (buried skirts)
        add_world_box(scene, cx - 3.15, gy - 0.35, cz - 1.55, cx + 3.15, gy + 0.14, cz + 1.55, "ConcreteLightDE")
        y0 = gy + 0.14
        L, W, H = 6.05, 2.44, 2.60
        # main steel shell
        add_oriented_bar(scene, cx, y0 + H * 0.5, cz, math.radians(yw), L, W, H, "TrainContainerGreenDE")
        a = math.radians(yw)
        ca, sa = math.cos(a), math.sin(a)
        rx, rz = -sa, ca
        # corrugation ribs on long sides (alternate vertical strips proud 0.04m)
        nrib = 10
        for k in range(nrib):
            ux_ = -L * 0.5 + 0.42 + (L - 0.84) * k / (nrib - 1)
            for sgn in (-1.0, 1.0):
                px = cx + ca * ux_ + rx * sgn * (W * 0.5 + 0.02)
                pz = cz + sa * ux_ + rz * sgn * (W * 0.5 + 0.02)
                add_oriented_bar(scene, px, y0 + H * 0.5, pz, a + math.pi * 0.5, 0.11, 0.075, H - 0.30,
                                 "TrainContainerGreenDE" if k % 2 == 0 else "ConcreteLightDE")
        # corner castings + top/bottom rails
        for ex in (-L * 0.5 - 0.02, L * 0.5 + 0.02):
            for ez in (-W * 0.5 - 0.02, W * 0.5 + 0.02):
                px = cx + ca * ex + rx * ez
                pz = cz + sa * ex + rz * ez
                add_world_box(scene, px - 0.11, y0, pz - 0.11, px + 0.11, y0 + 0.18, pz + 0.11, "DarkMetalFrameDE")
                add_world_box(scene, px - 0.11, y0 + H - 0.18, pz - 0.11, px + 0.11, y0 + H, pz + 0.11, "DarkMetalFrameDE")
        # end double doors (on +x end) with seam & galvanized lock rods
        exd = L * 0.5 + 0.035
        for dz_ in (-W * 0.5 + 0.16, W * 0.5 - 0.16):
            px = cx + ca * exd + rx * dz_
            pz = cz + sa * exd + rz * dz_
            add_world_cyl(scene, px, pz, y0 + 0.08, y0 + H - 0.08, 0.032, "GalvSteelDE", segs=6, cap_top=True)
        px = cx + ca * (exd + 0.02)
        pz = cz + sa * (exd + 0.02)
        add_oriented_bar(scene, px, y0 + H * 0.5, pz, a + math.pi * 0.5, 0.055, 0.06, H - 0.22, "DarkMetalFrameDE")
        # stencil sign on long side facing road
        for sgn in (-1.0, 1.0):
            px = cx + rx * sgn * (W * 0.5 + 0.085)
            pz = cz + rz * sgn * (W * 0.5 + 0.085)
            # skip sign if would hit asphalt
            if _covers_asphalt(scene, px, pz, pad=0.4):
                continue
            ang = a + math.pi * 0.5
            fxn, fzn = rx * sgn, rz * sgn
            # board quad via oriented bar thin + sign panel not needed; add hazard yellow stripe band
            add_oriented_bar(scene, px, y0 + 0.42, pz, ang, L - 1.2, 0.05, 0.18, "TrainHazardYellowDE")
            break
        occupied.append((cx - 3.4, cx + 3.4, cz - 2.0, cz + 2.0))
        placed.append((cx, cz))
        stats["lfs_container"] = True
        print(f"  [lfs yard] container at ({cx:.1f},{cz:.1f}) yaw={yw}", flush=True)

    # 2) Climbing / rescue training scaffold tower (3.0 x 3.0 x 6.8 m)
    spot = None
    if tri_ok(1100):
        spot = find_spot([
            (1820.5, -5133.5, 0.0), (1817.0, -5136.0, 0.0), (1824.0, -5130.0, 0.0),
            (1826.0, -5141.5, 0.0), (1816.0, -5148.0, 0.0), (1846.5, -5168.5, 0.0),
        ], 2.2, 2.2, pad=0.8)
    if spot:
        cx, cz, _ = spot
        gy = float(footprint_min_ground_y(scene.fsb, cx, cz, footprint_r=2.1))
        # concrete base slabs (4 buried footings + deck)
        add_world_box(scene, cx - 1.85, gy - 0.35, cz - 1.85, cx + 1.85, gy + 0.06, cz + 1.85, "ConcreteLightDE")
        hw = 1.50
        H = 6.8
        # 4 vertical steel standards (6-seg cylinders)
        for sx in (-hw, hw):
            for sz in (-hw, hw):
                add_world_cyl(scene, cx + sx, cz + sz, gy - 0.40, gy + H + 0.35, 0.058, "TrainScaffoldSteelDE", segs=6, cap_top=True)
        # horizontal ledgers at 3 levels + guardrails
        for ly in (2.05, 4.15, 6.25, 7.05):
            for sz in (-hw, hw):
                add_oriented_bar(scene, cx, gy + ly, cz + sz, 0.0, 2 * hw + 0.16, 0.065, 0.065, "TrainScaffoldSteelDE")
            for sx in (-hw, hw):
                add_oriented_bar(scene, cx + sx, gy + ly, cz, math.pi * 0.5, 2 * hw + 0.16, 0.065, 0.065, "TrainScaffoldSteelDE")
        # timber scaffold decks (planks) at levels 2.05 and 4.15 with toe boards
        for ly in (2.05, 4.15):
            add_world_box(scene, cx - hw + 0.06, gy + ly + 0.04, cz - hw + 0.06,
                          cx + hw - 0.06, gy + ly + 0.13, cz + hw - 0.06, "ScaffoldPlankDE")
            # toe boards on outer edges
            add_world_box(scene, cx - hw + 0.04, gy + ly + 0.13, cz - hw + 0.04,
                          cx + hw - 0.04, gy + ly + 0.30, cz - hw + 0.11, "ScaffoldPlankDE")
            add_world_box(scene, cx - hw + 0.04, gy + ly + 0.13, cz + hw - 0.11,
                          cx + hw - 0.04, gy + ly + 0.30, cz + hw - 0.04, "ScaffoldPlankDE")
        # diagonal X-braces (approximated as cross bars on 2 faces)
        for (side_x, side_z, yaw_d) in ((0.0, hw + 0.05, 0.0), (0.0, -hw - 0.05, 0.0),
                                        (hw + 0.05, 0.0, math.pi * 0.5), (-hw - 0.05, 0.0, math.pi * 0.5)):
            for (ya, yb) in ((0.35, 1.95), (2.25, 4.05)):
                for tilt in (-0.55, 0.55):
                    # stepped diagonal: 2 short bars forming zig-zag brace
                    ym = 0.5 * (ya + yb)
                    if side_x == 0.0:
                        bx = cx + tilt * 0.9
                    else:
                        bx = cx + side_x
                    if side_z == 0.0:
                        bz = cz + tilt * 0.9
                    else:
                        bz = cz + side_z
                    add_oriented_bar(scene, bx, gy + ym, bz, yaw_d + (tilt * 0.6 if side_x == 0.0 else -tilt * 0.6),
                                     2.5, 0.05, 0.05, "TrainScaffoldSteelDE")
        # vertical ladder rungs on +x face (ground to 4.2 m)
        for r in range(11):
            ly = gy + 0.35 + r * 0.38
            add_oriented_bar(scene, cx + hw + 0.10, ly, cz, math.pi * 0.5, 0.62, 0.035, 0.035, "TrainScaffoldSteelDE")
        occupied.append((cx - 2.0, cx + 2.0, cz - 2.0, cz + 2.0))
        placed.append((cx, cz))
        stats["lfs_scaffold"] = True
        print(f"  [lfs yard] scaffold tower at ({cx:.1f},{cz:.1f})", flush=True)

    # 3) Hose drying rack (canvas hoses hanging over steel bar, ~5.0m wide x 2.3m high)
    spot = None
    if tri_ok(750):
        spot = find_spot([
            (1826.0, -5164.5, 24.0), (1827.5, -5166.0, 20.0), (1846.5, -5171.5, 15.0),
            (1825.0, -5162.5, 30.0), (1850.5, -5172.0, 10.0), (1820.0, -5146.0, 5.0),
        ], 2.9, 1.0, pad=0.7)
    if spot:
        cx, cz, yw = spot
        gy = float(footprint_min_ground_y(scene.fsb, cx, cz, footprint_r=2.7))
        a = math.radians(yw)
        ca, sa = math.cos(a), math.sin(a)
        rx, rz = -sa, ca
        # 3 galvanized posts
        for u in (-2.3, 0.0, 2.3):
            px, pz = cx + ca * u, cz + sa * u
            add_world_cyl(scene, px, pz, gy - 0.40, gy + 2.35, 0.045, "GalvSteelDE", segs=6, cap_top=True)
            # base foot
            add_world_box(scene, px - 0.14, gy - 0.35, pz - 0.14, px + 0.14, gy + 0.05, pz + 0.14, "GalvSteelDE")
        # two horizontal crossbars (upper + lower drying pipe) at 2.28m and 1.35m
        for hy, wr in ((2.28, 0.035), (1.35, 0.028)):
            for sgn in (-1.0, 1.0):
                px, pz = cx + rx * sgn * 0.52, cz + rz * sgn * 0.52
                add_oriented_bar(scene, px, gy + hy, pz, a, 4.9, 0.055, 0.055, "GalvSteelDE")
        # hanging canvas hoses (U-shaped loops across upper bar reaching down to 0.55m)
        for hi_k, u in enumerate((-1.75, -0.95, 0.0, 0.95, 1.75)):
            for sgn in (-1.0, 1.0):
                px = cx + ca * u + rx * sgn * 0.42
                pz = cz + sa * u + rz * sgn * 0.42
                mat_h = "HoseCanvasDE" if hi_k % 2 == 0 else "AwningCreamDE"
                # hanging hose as narrow tall box hugging crossbar down to 0.55m
                add_world_box(scene, px - 0.10, gy + 0.58, pz - 0.10, px + 0.10, gy + 2.26, pz + 0.10, mat_h)
            # bottom crossover connecting both legs (touches legs -> single supported component')
            px = cx + ca * u
            pz = cz + sa * u
            add_oriented_bar(scene, px, gy + 0.60, pz, a + math.pi * 0.5, 0.92, 0.10, 0.13, "HoseCanvasDE")
        occupied.append((cx - 2.6, cx + 2.6, cz - 1.2, cz + 1.2))
        placed.append((cx, cz))
        stats["lfs_hose_rack"] = True
        print(f"  [lfs yard] hose rack at ({cx:.1f},{cz:.1f}) yaw={yw}", flush=True)

    # 4) Red hydrant / standpipe training stanchions (3x)
    hyd_spots = [
        (1852.0, -5161.5, True), (1824.0, -5141.0, True), (1847.5, -5169.0, True),
        (1818.5, -5152.0, False), (1822.5, -5142.5, False),
    ]
    nh = 0
    for (hx, hz, req) in hyd_spots:
        if nh >= 3:
            break
        if not yard_ok(hx, hz, 0.32, 0.32, pad=0.55, check_occ=(req or nh < 2)):
            if req:
                continue
        gy = float(footprint_min_ground_y(scene.fsb, hx, hz, footprint_r=0.35))
        # base flange, red pillar, bonnet dome, side outlets, top yellow handwheel + cross spokes
        add_world_cyl(scene, hx, hz, gy - 0.35, gy + 0.10, 0.20, "GalvSteelDE", segs=8, cap_top=True)
        add_world_cyl(scene, hx, hz, gy + 0.10, gy + 0.94, 0.105, "HydrantRedDE", segs=8, cap_top=True)
        add_world_cyl(scene, hx, hz, gy + 0.94, gy + 1.08, 0.135, "HydrantRedDE", segs=8, cap_top=True)
        add_world_cyl(scene, hx, hz, gy + 1.08, gy + 1.17, 0.055, "GalvSteelDE", segs=6, cap_top=True)
        # two outlet nozzles
        for ang_o in (0.25, 3.39):
            ox, oz = hx + math.cos(ang_o) * 0.16, hz + math.sin(ang_o) * 0.16
            add_world_cyl(scene, ox, oz, gy + 0.62, gy + 0.80, 0.058, "HydrantRedDE", segs=6, cap_top=True)
            add_world_cyl(scene, ox, oz, gy + 0.80, gy + 0.845, 0.032, "GalvSteelDE", segs=6, cap_top=True)
        # top handwheel (yellow) with cross spokes
        add_world_cyl(scene, hx, hz, gy + 1.22, gy + 1.27, 0.145, "TrainHazardYellowDE", segs=10, cap_top=True)
        for ang_s in (0.0, math.pi * 0.5):
            add_oriented_bar(scene, hx, gy + 1.30, hz, ang_s, 0.34, 0.035, 0.035, "DarkMetalFrameDE")
        occupied.append((hx - 0.4, hx + 0.4, hz - 0.4, hz + 0.4))
        placed.append((hx, hz))
        nh += 1
    if nh:
        stats["lfs_hydrants"] = nh
        print(f"  [lfs yard] {nh} hydrant stanchions", flush=True)

    # 5) Training pallet stack + hazard bollards near drill tower apron
    spot = find_spot([(1845.0, -5150.0, 0.0), (1848.5, -5156.0, 0.0), (1844.0, -5171.0, 8.0),
                      (1822.0, -5158.0, 15.0)], 1.0, 0.8, pad=0.6)
    if spot:
        px, pz, yw = spot
        gy = float(footprint_min_ground_y(scene.fsb, px, pz, footprint_r=1.0))
        for lv in range(3):
            add_oriented_bar(scene, px + (0.04 if lv % 2 else -0.03), gy + 0.10 + lv * 0.17, pz,
                             math.radians(yw + lv * 4.0), 1.25, 0.98, 0.13, "ScaffoldPlankDE")
        occupied.append((px - 0.9, px + 0.9, pz - 0.9, pz + 0.9))
        placed.append((px, pz))
        stats["lfs_pallets"] = True

    # 6) Cycle 4: forecourt apron, mock breach wall, burn house, hose/hydrant manifold stations
    try:
        add_lfs_cycle4_yard(scene, occupied, stats, rects, budget_tris=budget_tris)
    except Exception as e:
        print("  [lfs c4 err]", e, flush=True)
    return placed


def add_stvo_sign_safe(scene, x, z, yaw_deg, rects=None, code="Z274-30", height=2.2):
    wx, wz = float(x), float(z)
    if rects is not None and not in_rects(wx, wz, rects, margin=1.5):
        return False
    if is_asphalt(scene.fsb, wx, wz) or _covers_asphalt(scene, wx, wz, pad=0.35):
        return False
    if code not in STVO_ATLAS_UV:
        code = "Z274-30"
    gmin = float(footprint_min_ground_y(scene.fsb, wx, wz, footprint_r=0.45))
    anchor_y = gmin - 0.24
    c = scene.to_local(wx, anchor_y, wz)
    lx, ly = c[0], c[1]
    z_bot = anchor_y - scene.anchor_y
    z_top = (gmin + height + 0.08) - scene.anchor_y
    plate_y = gmin + height - 0.40
    pz = plate_y - scene.anchor_y

    def add_quad(pts, mat, uvs):
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)

    hw_p = 0.032
    p_lo = [(lx - hw_p, ly - hw_p), (lx + hw_p, ly - hw_p), (lx + hw_p, ly + hw_p), (lx - hw_p, ly + hw_p)]
    for i in range(4):
        j = (i + 1) % 4
        for (za, zb) in ((z_bot, pz), (pz, z_top)):
            add_quad([
                (p_lo[i][0], p_lo[i][1], za), (p_lo[j][0], p_lo[j][1], za),
                (p_lo[j][0], p_lo[j][1], zb), (p_lo[i][0], p_lo[i][1], zb),
            ], "GalvSteelDE", [(0.0, 0.0), (0.2, 0.0), (0.2, 0.5), (0.0, 0.5)])
    add_quad([(p_lo[k][0], p_lo[k][1], z_top) for k in (0, 1, 2, 3)], "GalvSteelDE",
             [(0.0, 0.0), (0.1, 0.0), (0.1, 0.1), (0.0, 0.1)])
    if code in ("Z205", "Z101"):
        pw, ph = 0.76, 0.68
    elif code == "Z350":
        pw, ph = 0.62, 0.62
    else:
        pw, ph = 0.66, 0.66
    u0, v0, u1, v1 = STVO_ATLAS_UV[code]
    rad = math.radians(float(yaw_deg))
    fx, fy = math.cos(rad), math.sin(rad)
    rx, ry = fy, -fx
    hw, hh = pw * 0.5, ph * 0.5
    p_f = [(lx + fx * 0.021 - rx * hw, ly + fy * 0.021 - ry * hw, pz - hh),
           (lx + fx * 0.021 + rx * hw, ly + fy * 0.021 + ry * hw, pz - hh),
           (lx + fx * 0.021 + rx * hw, ly + fy * 0.021 + ry * hw, pz + hh),
           (lx + fx * 0.021 - rx * hw, ly + fy * 0.021 - ry * hw, pz + hh)]
    ctr = (lx, ly, pz)
    uv_corners = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    uv_ctr = (0.5 * (u0 + u1), 0.5 * (v0 + v1))
    for k in range(4):
        a = p_f[k]
        b = p_f[(k + 1) % 4]
        ua, va = uv_corners[k]
        ub, vb = uv_corners[(k + 1) % 4]
        idxs = [scene.mesh.add_vert(*pt) for pt in (ctr, b, a)]
        scene.mesh.add_face(idxs, "StvoSignsAtlasDE", uvs=[uv_ctr, (ub, vb), (ua, va)], smooth=False)
    p_b = [(lx + fx * 0.008 - rx * hw, ly + fy * 0.008 - ry * hw, pz - hh),
           (lx + fx * 0.008 + rx * hw, ly + fy * 0.008 + ry * hw, pz - hh),
           (lx + fx * 0.008 + rx * hw, ly + fy * 0.008 + ry * hw, pz + hh),
           (lx + fx * 0.008 - rx * hw, ly + fy * 0.008 - ry * hw, pz + hh)]
    for k in range(4):
        a = p_b[k]
        b = p_b[(k + 1) % 4]
        add_quad([ctr, a, b, ctr], "SignBackDE", [(0.5, 0.5), (0.0, 0.0), (1.0, 0.0), (0.5, 0.5)])
    return True


def try_prop(scene, fn, x, z, rects, occupied, margin=2.0, pad=1.1, foot_r=None, **kw):
    if not prop_ok(scene, x, z, rects, margin=margin, pad=pad):
        return False
    for x0, x1, z0, z1 in occupied:
        if x0 - 0.9 <= x <= x1 + 0.9 and z0 - 0.9 <= z <= z1 + 0.9:
            return False
    r_fp = float(foot_r) if foot_r is not None else max(0.80, float(pad) * 1.15)
    gy = float(footprint_min_ground_y(scene.fsb, x, z, footprint_r=r_fp)) - 0.18
    try:
        fn(scene, (x, z), base_y=gy, **kw)
        return True
    except Exception as e:
        print("  [prop err]", fn.__name__, x, z, e, flush=True)
        return False


def try_stop_pylon(scene, x, z, yaw_deg, rects, occupied):
    if not in_rects(x, z, rects, margin=1.2):
        return False
    if _covers_asphalt(scene, x, z, pad=0.30):
        return False
    for bx0, bx1, bz0, bz1 in occupied:
        if bx0 - 0.4 <= x <= bx1 + 0.4 and bz0 - 0.4 <= z <= bz1 + 0.4:
            return False
    gy = float(footprint_min_ground_y(scene.fsb, x, z, footprint_r=0.60)) - 0.16
    try:
        furniture_de.add_nvv_stop_pylon(scene, (x, z), yaw=yaw_deg, base_y=gy)
        return True
    except Exception as e:
        print("  [pylon err]", x, z, e, flush=True)
        return False


def add_hedge_safe(scene, pts, rects, occupied, height=1.1, width=0.8, seed=1, tri_budget=None,
                   style="privet_trimmed"):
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
        if not in_rects(x, z, rects, margin=3.0):
            return False
        if _covers_asphalt(scene, x, z, pad=1.9):
            return False
        for bx0, bx1, bz0, bz1 in occupied:
            if bx0 - 1.6 <= x <= bx1 + 1.6 and bz0 - 1.6 <= z <= bz1 + 1.6:
                return False
        gs.append(gnd(scene, x, z))
    if max(gs) - min(gs) > 0.75:
        return False
    est_tris = len(samples) * 62
    if tri_budget is not None and scene.mesh.triangle_count() + est_tris > tri_budget:
        return False
    try:
        scene.add_hedge(pts, height=height, width=width, style=style, seed=seed)
        return True
    except Exception as e:
        print("  [hedge err]", e, flush=True)
        return False


def add_wood_bench(scene, x, z, yaw_deg, rects, occupied, length=1.75):
    """Lightweight German timber slat bench (~50 tris) for parks & woodland edges."""
    if not in_rects(x, z, rects, margin=1.8):
        return False
    if _covers_asphalt(scene, x, z, pad=0.85):
        return False
    for bx0, bx1, bz0, bz1 in occupied:
        if bx0 - 0.8 <= x <= bx1 + 0.8 and bz0 - 0.8 <= z <= bz1 + 0.8:
            return False
    gy = float(footprint_min_ground_y(scene.fsb, x, z, footprint_r=1.1))
    a = math.radians(yaw_deg)
    y0 = gy - 0.25
    # two iron leg frames
    for lx in (-length * 0.36, length * 0.36):
        add_lbox(scene, x, z, a, lx, 0.0, y0, gy + 0.42, 0.08, 0.46, "DarkMetalFrameDE")
    # seat slats + back slats
    add_lbox(scene, x, z, a, 0.0, 0.0, gy + 0.40, gy + 0.47, length, 0.48, "FurnDE_Timber")
    add_lbox(scene, x, z, a, 0.0, -0.24, gy + 0.48, gy + 0.86, length, 0.06, "FurnDE_Timber")
    add_lbox(scene, x, z, a, 0.0, -0.24, gy + 0.46, gy + 0.90, 0.06, 0.06, "DarkMetalFrameDE")
    return True


def safe_lamp_row(scene, pts_xz, rects, occupied, spacing=24.0, style="de_galv_led", height=7.6, max_new=8):
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    total = cum[-1]
    if total < 1.0:
        return 0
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
        if placed >= max_new:
            break
        if not prop_ok(scene, wx, wz, rects, margin=2.6, pad=1.9):
            continue
        near_bld = False
        for bx0, bx1, bz0, bz1 in occupied:
            if bx0 - 2.0 <= wx <= bx1 + 2.0 and bz0 - 2.0 <= wz <= bz1 + 2.0:
                near_bld = True
                break
        if near_bld:
            continue
        gs = [gnd(scene, wx + ox, wz + oz) for ox, oz in ((0, 0), (1.3, 0), (-1.3, 0), (0, 1.3), (0, -1.3),
                                                          (0.9, 0.9), (-0.9, 0.9), (0.9, -0.9), (-0.9, -0.9))]
        if max(gs) - min(gs) > 0.22:
            continue
        try:
            n_added = scene.add_lamp_row([(wx, wz)], style=style, height=height, min_dedup_m=11.0)
            placed += int(n_added or 0)
        except Exception as e:
            print("  [lamp err]", e, flush=True)
    return placed


def seed_cross_sector_trees():
    """Read placed native trees from OTHER sectors near KS-068 bbox (same 6.2/7.25m spacing)."""
    out = []
    try:
        data = json.load(open(ksh.LANDMARKS_JSON, "r", encoding="utf-8"))
        for b in data.get("buildings", []) or []:
            if b.get("sectorId") == SECTOR_ID:
                continue
            bid_l = str(b.get("id", "")).lower()
            glb_l = os.path.basename(str(b.get("glb") or "")).lower()
            if "_tree_" in bid_l or "tree_" in glb_l:
                tx, tz = float(b.get("x", 0.0) or 0.0), float(b.get("z", 0.0) or 0.0)
                if BBOX[0] - 25 <= tx <= BBOX[1] + 25 and BBOX[2] - 25 <= tz <= BBOX[3] + 25:
                    out.append((tx, tz))
    except Exception:
        pass
    return out


def accept_tree_zone(key, x, z, rng):
    """Bias dense woodland placement toward DOP20 dense canopy zones (NW ridge & E Doenche)."""
    if key == "ks068_nw_brasselsberg_ridge":
        if x < 620.0:
            return True
        if x < 900.0:
            return rng.random() < 0.85
        return rng.random() < 0.55
    if key in ("ks068_ne_lfs_west", "ks068_ne_doenche_east"):
        if z >= -5100.0:
            return True  # Doenche nature reserve north
        if x >= 1980.0:
            return rng.random() < 0.90
        return rng.random() < 0.55
    if key == "ks068_sw_hub_augustinum":
        if x < 760.0:
            return rng.random() < 0.95
        if z < -5520.0:
            return rng.random() < 0.70
        return rng.random() < 0.52
    if key in ("ks068_sw_luisenhaus_n", "ks068_sw_luisenhaus_s"):
        if z >= -5280.0 or x > 1150.0 or z < -5550.0:
            return rng.random() < 0.78
        return rng.random() < 0.55
    if key in ("ks068_nw_village_west", "ks068_nw_village_east"):
        return rng.random() < 0.68
    if key in ("ks068_ce_stiftsheim_w", "ks068_ce_stiftsheim_e"):
        if z >= -5350.0:
            return rng.random() < 0.62
        return rng.random() < 0.54
    if key in ("ks068_e_valley_n", "ks068_e_valley_s"):
        if x >= 1960.0 and z >= -5520.0:
            return rng.random() < 0.85
        return rng.random() < 0.56
    return True


def add_woodland_trees(scene, key, rects, occupied, stats, placed_global, target_count, seed):
    rng = random.Random(seed)
    cands = []
    for pass_step, pass_jit in ((10.5, 4.4), (12.5, 4.2), (14.5, 4.0)):
        for (x0, x1, z0, z1) in rects:
            x = x0 + 5.5
            while x < x1 - 4.5:
                z = z0 + 5.5
                while z < z1 - 4.5:
                    jx = x + rng.uniform(-pass_jit, pass_jit)
                    jz = z + rng.uniform(-pass_jit, pass_jit)
                    cands.append((jx, jz))
                    z += pass_step
                x += pass_step
    rng.shuffle(cands)
    # Species mix per block
    if key in ("ks068_ne_lfs_west", "ks068_ne_doenche_east", "ks068_e_valley_n", "ks068_e_valley_s"):
        pool = ["oak", "oak", "birch", "birch", "conifer", "conifer", "linden", "linden"]
    elif key.startswith("ks068_nw_"):
        pool = ["oak", "oak", "conifer", "conifer", "linden", "linden", "birch", "birch"]
    else:
        pool = ["oak", "linden", "linden", "conifer", "birch"]
    placed = 0
    min_sep = TREE_MIN_SEP
    for (x, z) in cands:
        if placed >= target_count:
            break
        if not accept_tree_zone(key, x, z, rng):
            continue
        if not tree_ok(scene, x, z, rects, occupied, margin=3.0):
            continue
        ok = True
        for px, pz in placed_global:
            dx, dz = px - x, pz - z
            if abs(dx) < min_sep and abs(dz) < min_sep:
                if dx * dx + dz * dz < min_sep * min_sep:
                    ok = False
                    break
        if not ok:
            continue
        sp = pool[placed % len(pool)] if (placed % 2 == 0) else rng.choice(pool)
        sc_ = round(rng.choice([0.92, 0.97, 1.02, 1.08, 1.14]), 3)
        try:
            entry = scene.add_tree((x, z), species=sp, scale=sc_, yaw_deg=rng.uniform(0.0, 360.0))
            # MapScene.register_tree stores 'glb' but not 'species'; kbk.register_sector_scenes reads 'species'!
            if isinstance(entry, dict):
                entry["species"] = sp
                if entry.get("glb"):
                    entry["glb"] = f"landmarks/tree_{sp}_lod1.glb"
            if scene.tree_instances:
                scene.tree_instances[-1]["species"] = sp
                scene.tree_instances[-1]["glb"] = f"landmarks/tree_{sp}_lod1.glb"
            placed_global.append((x, z))
            placed += 1
        except Exception:
            pass
    stats["trees"] += placed
    return placed


def add_auto_street_lamps(scene, key, rects, occupied, fsb_data, budget_left, max_lamps_cap=6):
    """Add verified flat-ground street lamps along real FSB residential/secondary roads in block."""
    placed = 0
    max_lamps = max(0, min(int(max_lamps_cap), int(budget_left // 120)))
    if max_lamps <= 0:
        return 0
    edges = fsb_data.get("road_edges", [])
    rng = random.Random(hash(key) & 0xFFFF)
    cand_edges = []
    for e in edges:
        if e.get("road_class") not in ("residential", "secondary", "tertiary", "service"):
            continue
        pts = [(p[0], p[2]) for p in e.get("pts", [])]
        if len(pts) < 2:
            continue
        # keep edges intersecting block rects
        in_b = [p for p in pts if in_rects(p[0], p[1], rects, margin=6.0)]
        if len(in_b) >= 2:
            cand_edges.append(pts)
    rng.shuffle(cand_edges)
    for pts in cand_edges[:8]:
        if placed >= max_lamps:
            break
        # sample every ~26m along edge
        total = sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))
        if total < 12.0:
            continue
        cum = [0.0]
        for i in range(1, len(pts)):
            cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
        step = 26.0
        s_t = 8.0
        while s_t < total and placed < max_lamps:
            # find segment
            wx, wz = None, None
            for i in range(len(pts) - 1):
                if cum[i] <= s_t <= cum[i + 1]:
                    seg = max(1e-6, cum[i + 1] - cum[i])
                    t = (s_t - cum[i]) / seg
                    wx = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t
                    wz = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t
                    # offset laterally 3.0m off centerline
                    dx, dz = pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]
                    L = math.hypot(dx, dz) or 1.0
                    nx, nz = -dz / L, dx / L
                    wx += nx * 3.0
                    wz += nz * 3.0
                    break
            s_t += step
            if wx is None:
                continue
            if not prop_ok(scene, wx, wz, rects, margin=2.6, pad=1.8):
                continue
            too_close = False
            for bx0, bx1, bz0, bz1 in occupied:
                if bx0 - 1.8 <= wx <= bx1 + 1.8 and bz0 - 1.8 <= wz <= bz1 + 1.8:
                    too_close = True
                    break
            if too_close:
                continue
            gs = [gnd(scene, wx + ox, wz + oz) for ox, oz in ((0, 0), (1.2, 0), (-1.2, 0), (0, 1.2), (0, -1.2))]
            if max(gs) - min(gs) > 0.20:
                continue
            try:
                n_add = scene.add_lamp_row([(wx, wz)], style="de_galv_led", height=7.2, min_dedup_m=11.0)
                if n_add:
                    placed += int(n_add)
            except Exception:
                pass
    return placed



def _pick_clear_spot(scene, cands, rx, rz, rects, occupied, pad=0.75, max_dy=0.5, margin=3.0):
    fs = scene.fsb
    rect0 = rects[0]
    for (x, z, yw) in cands:
        if not inr_rect(x, z, rect0, margin):
            continue
        a = math.radians(yw)
        ca, sa = math.cos(a), math.sin(a)
        ok = True
        gs = []
        for lx in (-rx, 0.0, rx):
            for lz in (-rz, 0.0, rz):
                qx = x + lx * ca - lz * sa
                qz = z + lx * sa + lz * ca
                if not inr_rect(qx, qz, rect0, 1.8):
                    ok = False
                    break
                if _covers_asphalt(scene, qx, qz, pad=pad) or fs.has_asphalt(qx, qz):
                    ok = False
                    break
                for bx0, bx1, bz0, bz1 in occupied:
                    if bx0 - 0.45 <= qx <= bx1 + 0.45 and bz0 - 0.45 <= qz <= bz1 + 0.45:
                        ok = False
                        break
                if not ok:
                    break
                gs.append(float(sample_ground_y(fs, qx, qz)))
            if not ok:
                break
        if ok and (max(gs) - min(gs) <= max_dy):
            return (x, z, yw, min(gs))
    return None


def add_doenche_east_richness(scene, key, rects, occupied, stats):
    """Cycle 5: exploit Doenche east headroom: Freilandlabor teaching garden (raised beds, beehives,
    tool lean-to), timber observation deck + 3rd trailhead map board, meadow benches & fence rails."""
    if key != "ks068_ne_doenche_east":
        return 0
    fs = scene.fsb
    rng = random.Random(5068)
    # candidate grids around Freilandlabor (1948,-4798) and meadow edge / paths
    grid_a = []
    for gx in range(1936, 2004, 5):
        for gz in range(-4852, -4770, 5):
            grid_a.append((float(gx), float(gz), float((gx + gz) % 4 * 45)))
    grid_a.append((1966.0, -4816.0, 0.0))
    grid_a.append((1978.0, -4806.0, 15.0))
    grid_a.append((1994.0, -4840.0, 20.0))
    grid_a.append((1986.0, -4766.0, 30.0))
    rng.shuffle(grid_a)
    grid_b = []
    for gx in range(1948, 2040, 5):
        for gz in range(-5040, -4870, 5):
            grid_b.append((float(gx), float(gz), float((gx * 3 + gz) % 3 * 60)))
    rng.shuffle(grid_b)
    added = 0

    def add_bed(x, z, yw, gy):
        a = math.radians(yw)
        L, W = 3.6, 1.35
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 0.06, gy + 0.46, L - 0.14, W - 0.14, "GardenSoilDE")
        for sgn in (-1.0, 1.0):
            add_lbox(scene, x, z, a, 0.0, sgn * (W * 0.5), gy - 0.25, gy + 0.52, L, 0.085, "TimberWeatheredDE")
            add_lbox(scene, x, z, a, sgn * (L * 0.5), 0.0, gy - 0.25, gy + 0.52, 0.085, W + 0.08, "TimberWeatheredDE")
        for k in (-1.0, 0.0, 1.0):
            add_lbox(scene, x, z, a, 0.0, k * 0.36, gy + 0.46, gy + 0.63, L - 0.62, 0.22, "CropGreenDE")
        occupied.append((x - 1.9, x + 1.9, z - 1.1, z + 1.1))

    def add_hive(x, z, yw, gy):
        a = math.radians(yw)
        add_lbox(scene, x, z, a, 0.0, 0.0, gy - 0.25, gy + 0.34, 0.56, 0.56, "TimberWeatheredDE")
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 0.34, gy + 0.82, 0.48, 0.48, "PlasterOchreDE")
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 0.82, gy + 1.02, 0.44, 0.44, "AwningCreamDE")
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 1.02, gy + 1.10, 0.58, 0.58, "roof_metal_de")
        occupied.append((x - 0.55, x + 0.55, z - 0.55, z + 0.55))

    def add_lean_to(x, z, yw, gy):
        a = math.radians(yw)
        L, W = 2.9, 2.2
        # timber corner posts + boarded back/sides + mono steel roof + workbench
        for sx_ in (-1.0, 1.0):
            for sz_ in (-1.0, 1.0):
                add_lbox(scene, x, z, a, sx_ * (L * 0.5 - 0.1), sz_ * (W * 0.5 - 0.1), gy - 0.35, gy + (2.30 if sz_ < 0 else 2.05), 0.11, 0.11, "TimberOakDE")
        add_lbox(scene, x, z, a, 0.0, -W * 0.5 + 0.06, gy + 0.02, gy + 2.20, L - 0.1, 0.08, "TimberWeatheredDE")
        add_lbox(scene, x, z, a, -L * 0.5 + 0.06, 0.0, gy + 0.02, gy + 2.05, 0.08, W - 0.2, "TimberWeatheredDE")
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 2.08, gy + 2.18, L + 0.25, W + 0.30, "roof_metal_de")
        add_lbox(scene, x, z, a, 0.0, -W * 0.5 + 0.35, gy + 0.72, gy + 0.82, L - 0.35, 0.62, "ScaffoldPlankDE")
        add_lbox(scene, x, z, a, 0.0, -W * 0.5 + 0.35, gy + 0.02, gy + 0.72, 0.10, 0.55, "TimberOakDE")
        occupied.append((x - 2.0, x + 2.0, z - 1.7, z + 1.7))

    def add_view_deck(x, z, yw, gy):
        a = math.radians(yw)
        L, W = 4.6, 3.8
        deck_y = gy + 0.52
        for sx_, sz_ in ((-1.8, -1.4), (0.0, -1.4), (1.8, -1.4), (-1.8, 1.4), (0.0, 1.4), (1.8, 1.4)):
            add_lbox(scene, x, z, a, sx_, sz_, gy - 0.55, deck_y, 0.16, 0.16, "TimberOakDE")
        for k in range(5):
            add_lbox(scene, x, z, a, (k - 2) * 0.92, 0.0, deck_y, deck_y + 0.09, 0.84, W, "TimberWeatheredDE")
        # railings on 3 sides (back + two ends)
        for sz_ in (-1.0, 1.0):
            for sx_ in (-L * 0.5 + 0.1, 0.0, L * 0.5 - 0.1):
                add_lbox(scene, x, z, a, sx_, sz_ * (W * 0.5 - 0.08), deck_y, deck_y + 1.02, 0.09, 0.09, "TimberOakDE")
        add_lbox(scene, x, z, a, 0.0, W * 0.5 - 0.08, deck_y + 0.90, deck_y + 1.02, L, 0.09, "TimberWeatheredDE")
        add_lbox(scene, x, z, a, 0.0, W * 0.5 - 0.08, deck_y + 0.50, deck_y + 0.58, L, 0.07, "TimberWeatheredDE")
        for sx_ in (-1.0, 1.0):
            add_lbox(scene, x, z, a, sx_ * (L * 0.5 - 0.08), 0.0, deck_y + 0.90, deck_y + 1.02, 0.09, W, "TimberWeatheredDE")
            add_lbox(scene, x, z, a, sx_ * (L * 0.5 - 0.08), 0.0, deck_y + 0.50, deck_y + 0.58, 0.07, W, "TimberWeatheredDE")
        # built-in timber bench facing meadow
        add_lbox(scene, x, z, a, 0.0, -1.30, deck_y + 0.40, deck_y + 0.47, 2.2, 0.44, "FurnDE_Timber")
        occupied.append((x - 2.6, x + 2.6, z - 2.3, z + 2.3))
        scene.register_collision_box(f"{scene.name}_view_deck", "platform", x, z, L, W, yw, gy, 1.6)

    # 1) Cycle 9: 12 raised teaching-garden beds + 6 beehives + tool lean-to around Freilandlabor
    for _ in range(12):
        sp = _pick_clear_spot(scene, grid_a, 1.85, 0.75, rects, occupied, pad=0.65, max_dy=0.45)
        if sp:
            x, z, yw, gy = sp
            add_bed(x, z, yw, gy)
            grid_a = [c for c in grid_a if math.hypot(c[0] - x, c[1] - z) > 3.6]
            added += 1
    for _ in range(6):
        sp = _pick_clear_spot(scene, grid_a, 0.62, 0.62, rects, occupied, pad=0.55, max_dy=0.40)
        if sp:
            x, z, yw, gy = sp
            add_hive(x, z, yw, gy)
            grid_a = [c for c in grid_a if math.hypot(c[0] - x, c[1] - z) > 2.4]
            added += 1
    sp = _pick_clear_spot(scene, grid_a, 1.65, 1.30, rects, occupied, pad=0.70, max_dy=0.45)
    if sp:
        x, z, yw, gy = sp
        add_lean_to(x, z, yw, gy)
        added += 1
    # 2) timber observation deck on meadow edge (grid_b) + 3rd framed trailhead board
    sp = _pick_clear_spot(scene, grid_b, 2.45, 2.05, rects, occupied, pad=0.85, max_dy=0.60)
    deck_xy = None
    if sp:
        x, z, yw, gy = sp
        add_view_deck(x, z, yw, gy)
        deck_xy = (x, z)
        added += 1
        for (bx, bz, byw) in ((x + 2.9, z + 2.3, (yw + 180.0) % 360.0), (x - 2.9, z + 2.3, (yw + 180.0) % 360.0)):
            if add_trailhead_board(scene, bx, bz, byw, "AUSSICHTSPUNKT DOENCHE", "NSG RUNDWEG  |  WEIDEPROJEKT",
                                   occupied=occupied, stats=stats):
                added += 1
                break
    # 3) meadow benches & rustic tables along reserve trails
    def add_picnic_table(x, z, yw, gy):
        a = math.radians(yw)
        L, W = 2.15, 0.82
        # top planks (2 slabs) + 4 legs + 2 attached benches
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 0.72, gy + 0.79, L, W * 0.52, "FurnDE_Timber")
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 0.72, gy + 0.79, L, W * 0.40, "TimberWeatheredDE")
        for sx_ in (-L * 0.5 + 0.22, L * 0.5 - 0.22):
            for sy_ in (-W * 0.36, W * 0.36):
                add_lbox(scene, x, z, a, sx_, sy_, gy - 0.25, gy + 0.74, 0.09, 0.09, "TimberOakDE")
            for sy_ in (-W * 0.88, W * 0.88):
                add_lbox(scene, x, z, a, sx_, sy_ + (W * 0.14 if sy_ < 0 else -W * 0.14),
                         gy - 0.25, gy + 0.46, 0.09, 0.58, "TimberOakDE")
        for sy_ in (-W * 0.88, W * 0.88):
            add_lbox(scene, x, z, a, 0.0, sy_, gy + 0.45, gy + 0.52, L, 0.34, "TimberWeatheredDE")
        occupied.append((x - 1.5, x + 1.5, z - 1.3, z + 1.3))

    def add_compost_bin(x, z, yw, gy):
        a = math.radians(yw)
        L, W, H = 2.55, 1.10, 1.02
        # 3-bay timber plank bin with corner posts
        for k in range(4):
            ux_ = -L * 0.5 + L * k / 3.0
            for sy_ in (-W * 0.5, W * 0.5):
                add_lbox(scene, x, z, a, ux_, sy_, gy - 0.30, gy + H + 0.08, 0.10, 0.10, "TimberOakDE")
        for lv in range(3):
            yb0 = gy + 0.12 + lv * 0.32
            add_lbox(scene, x, z, a, 0.0, -W * 0.5 + 0.04, yb0, yb0 + 0.26, L - 0.08, 0.06, "TimberWeatheredDE")
            add_lbox(scene, x, z, a, 0.0, W * 0.5 - 0.04, yb0, yb0 + 0.26, L - 0.08, 0.06, "TimberWeatheredDE")
        # compost heap inside centre bay
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 0.02, gy + 0.68, L / 3.0 - 0.24, W - 0.28, "GardenSoilDE")
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 0.66, gy + 0.86, L / 3.0 - 0.44, W - 0.54, "CropGreenDE")
        occupied.append((x - 1.6, x + 1.6, z - 0.9, z + 0.9))

    def add_bird_box(x, z, yw, gy):
        a = math.radians(yw)
        add_lbox(scene, x, z, a, 0.0, 0.0, gy - 0.35, gy + 2.05, 0.09, 0.09, "TimberOakDE")
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 1.95, gy + 2.30, 0.30, 0.28, "TimberWeatheredDE")
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 2.30, gy + 2.42, 0.40, 0.38, "roof_metal_de")
        add_lbox(scene, x, z, a, 0.16, 0.0, gy + 2.08, gy + 2.16, 0.05, 0.08, "BurnCharDE")
        occupied.append((x - 0.35, x + 0.35, z - 0.35, z + 0.35))

    def add_waymark_post(x, z, yw, gy):
        a = math.radians(yw)
        add_lbox(scene, x, z, a, 0.0, 0.0, gy - 0.32, gy + 1.38, 0.085, 0.085, "TimberOakDE")
        add_lbox(scene, x, z, a, 0.0, 0.05, gy + 1.05, gy + 1.33, 0.26, 0.025, "TrainingYellowFrameDE")
        add_lbox(scene, x, z, a, 0.0, 0.035, gy + 1.15, gy + 1.23, 0.18, 0.035, "TimberDarkDE")
        occupied.append((x - 0.28, x + 0.28, z - 0.28, z + 0.28))

    def add_hay_rack(x, z, yw, gy):
        a = math.radians(yw)
        L, W = 2.6, 1.25
        for sx_ in (-L * 0.5 + 0.08, L * 0.5 - 0.08):
            for sy_ in (-W * 0.5 + 0.08, W * 0.5 - 0.08):
                add_lbox(scene, x, z, a, sx_, sy_, gy - 0.32, gy + 2.05, 0.11, 0.11, "TimberOakDE")
        add_lbox(scene, x, z, a, 0.0, -W * 0.5 + 0.08, gy + 1.18, gy + 1.28, L, 0.10, "TimberWeatheredDE")
        add_lbox(scene, x, z, a, 0.0, W * 0.5 - 0.08, gy + 1.18, gy + 1.28, L, 0.10, "TimberWeatheredDE")
        # corrugated steel roof cap
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 2.05, gy + 2.16, L + 0.24, W + 0.28, "roof_metal_de")
        # straw round bales under roof
        for bx_ in (-0.68, 0.68):
            add_lbox(scene, x, z, a, bx_, 0.0, gy + 0.04, gy + 1.06, 0.92, 1.02, "StrawGoldDE")
            add_lbox(scene, x, z, a, bx_, 0.0, gy + 1.06, gy + 1.18, 0.98, 1.06, "TimberWeatheredDE")
        occupied.append((x - 1.7, x + 1.7, z - 1.1, z + 1.1))

    def add_insect_hotel(x, z, yw, gy):
        a = math.radians(yw)
        # twin posts + timber frame box + overhanging pitched cap + stacked stem/log blocks
        for sx_ in (-0.78, 0.78):
            add_lbox(scene, x, z, a, sx_, -0.06, gy - 0.32, gy + 2.02, 0.10, 0.10, "TimberOakDE")
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 0.78, gy + 1.92, 1.52, 0.42, "TimberWeatheredDE")
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 1.92, gy + 2.05, 1.76, 0.62, "roof_metal_de")
        # tube/log segments on front
        for k_ in range(4):
            add_lbox(scene, x, z, a, -0.54 + k_ * 0.36, 0.23, gy + 0.90, gy + 1.80, 0.26, 0.08,
                     "TimberDarkDE" if k_ % 2 == 0 else "ScaffoldPlankDE")
        # small dry-wood base block with drilled holes look
        add_lbox(scene, x, z, a, 0.0, 0.22, gy + 0.05, gy + 0.72, 0.70, 0.34, "TimberWeatheredDE")
        occupied.append((x - 1.0, x + 1.0, z - 0.55, z + 0.55))

    def add_seed_table(x, z, yw, gy):
        a = math.radians(yw)
        L, W = 1.95, 0.92
        for sx_ in (-L * 0.5 + 0.16, L * 0.5 - 0.16):
            for sy_ in (-W * 0.5 + 0.14, W * 0.5 - 0.14):
                add_lbox(scene, x, z, a, sx_, sy_, gy - 0.28, gy + 0.78, 0.09, 0.09, "TimberOakDE")
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 0.78, gy + 0.86, L, W, "TimberWeatheredDE")
        # sloped seed-tray frame & trays
        for k_ in (-0.55, 0.0, 0.55):
            add_lbox(scene, x, z, a, k_, 0.0, gy + 0.86, gy + 0.97, 0.46, 0.68, "TimberDarkDE")
            add_lbox(scene, x, z, a, k_, 0.0, gy + 0.97, gy + 1.02, 0.38, 0.60, "GardenSoilDE")
        add_lbox(scene, x, z, a, 0.0, -W * 0.5 + 0.10, gy + 0.28, gy + 0.36, L - 0.20, 0.34, "ScaffoldPlankDE")
        occupied.append((x - 1.25, x + 1.25, z - 0.75, z + 0.75))

    def add_boundary_stone(x, z, yw, gy):
        a = math.radians(yw)
        add_lbox(scene, x, z, a, 0.0, 0.0, gy - 0.30, gy + 0.82, 0.44, 0.36, "ConcreteLightDE")
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 0.82, gy + 1.00, 0.30, 0.26, "TrainingYellowFrameDE")
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 1.00, gy + 1.06, 0.20, 0.18, "TimberDarkDE")
        occupied.append((x - 0.45, x + 0.45, z - 0.45, z + 0.45))

    def add_meadow_lectern(x, z, yw, gy, title, subtitle, stats_ref=None):
        import hashlib
        from PIL import Image, ImageDraw
        from mapkit.core import _load_font, _draw_centered, _save_baseline_jpeg
        a = math.radians(yw)
        # steel-edged timber legs + sloped reading desk + sloped PIL info panel
        for sx_ in (-0.56, 0.56):
            add_lbox(scene, x, z, a, sx_, 0.0, gy - 0.35, gy + 0.96, 0.12, 0.12, "TimberOakDE")
            add_lbox(scene, x, z, a, sx_, 0.0, gy - 0.35, gy + 0.08, 0.18, 0.18, "ConcreteLightDE")
        add_lbox(scene, x, z, a, 0.0, 0.14, gy + 0.90, gy + 0.985, 1.46, 0.64, "TimberWeatheredDE")
        add_lbox(scene, x, z, a, 0.0, 0.45, gy + 0.95, gy + 1.09, 1.46, 0.08, "TimberOakDE")
        key = "ShopSign_Lectern_" + hashlib.md5((title + "|" + subtitle).encode("utf-8")).hexdigest()[:10]
        path = os.path.join(scene.mat_bank.cache_dir, f"mk_{key}.jpg")
        scene.mat_bank._proc_files[key] = path
        if not os.path.exists(path):
            W_, H_ = 512, 200
            im = Image.new("RGB", (W_, H_), (238, 235, 222))
            dr = ImageDraw.Draw(im)
            dr.rectangle([0, 0, W_, 52], fill=(22, 72, 42))
            _draw_centered(dr, (8, 2, W_ - 8, 52), title[:28], _load_font(28), (246, 245, 236))
            for li, (txt, fnt, fsz) in enumerate((
                (subtitle[:44], _load_font(19, False), 19),
                ("NSG DOENCHE  |  1611004  |  KASSEL-NORDHESSEN", _load_font(16, False), 16),
                ("WEIDEPROJEKT: SCHAFE & ZIEGEN BITTE NICHT FUETTERN", _load_font(15, False), 15),
            )):
                dr.text((18, 64 + li * 40), txt, fill=(34, 44, 34), font=fnt)
            dr.rectangle([14, 60, W_ - 14, H_ - 14], outline=(60, 78, 54), width=2)
            _save_baseline_jpeg(im, path, quality=86)
        ca_, sa_ = math.cos(a), math.sin(a)
        def Wpt(lx_, ly_, yy_):
            return (x + lx_ * ca_ - ly_ * sa_, yy_, z + lx_ * sa_ + ly_ * ca_)
        p00 = Wpt(-0.69, 0.41, gy + 0.99)
        p10 = Wpt(0.69, 0.41, gy + 0.99)
        p11 = Wpt(0.69, -0.13, gy + 1.225)
        p01 = Wpt(-0.69, -0.13, gy + 1.225)
        lp = [scene.to_local(*q) for q in (p00, p10, p11, p01)]
        e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
        e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1], lp[3][2] - lp[0][2])
        fn_ = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
        if fn_[2] < 0.0:
            lp = [lp[1], lp[0], lp[3], lp[2]]
            uvs = [(1, 0), (0, 0), (0, 1), (1, 1)]
        else:
            uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
        scene.mesh.add_face([scene.mesh.add_vert(*q) for q in lp], key, uvs=uvs, smooth=False)
        occupied.append((x - 0.95, x + 0.95, z - 0.85, z + 0.85))

    def add_orchard_ladder(x, z, yw, gy):
        a = math.radians(yw)
        for sgn in (-0.22, 0.22):
            add_lbox(scene, x, z, a, sgn, 0.10, gy - 0.22, gy + 2.55, 0.06, 0.09, "TimberOakDE")
            add_lbox(scene, x, z, a, sgn, -0.42, gy - 0.22, gy + 2.75, 0.06, 0.09, "TimberOakDE")
        for k_ in range(7):
            yy_ = gy + 0.26 + k_ * 0.34
            ly_ = 0.10 - (yy_ - gy) * 0.23
            add_lbox(scene, x, z, a, 0.0, ly_, yy_ - 0.025, yy_ + 0.025, 0.44, 0.06, "ScaffoldPlankDE")
        occupied.append((x - 0.55, x + 0.55, z - 0.75, z + 0.75))

    def add_crate_stack(x, z, yw, gy):
        a = math.radians(yw)
        for (lx_, ly_, yb_, mat_) in ((0.0, 0.0, 0.0, "ScaffoldPlankDE"),
                                      (0.02, 0.04, 0.42, "TimberWeatheredDE"),
                                      (0.06, -0.03, 0.84, "ScaffoldPlankDE")):
            add_lbox(scene, x, z, a, lx_, ly_, gy + yb_ + 0.04, gy + yb_ + 0.38, 0.78, 0.58, mat_)
            add_lbox(scene, x, z, a, lx_, ly_, gy + yb_ + 0.16, gy + yb_ + 0.26, 0.80, 0.60, "TimberDarkDE")
        add_lbox(scene, x, z, a, 0.06, -0.03, gy + 1.22, gy + 1.33, 0.64, 0.44, "CropGreenDE")
        occupied.append((x - 0.60, x + 0.60, z - 0.48, z + 0.48))

    def add_wattle_hurdle(x, z, yw, gy):
        a = math.radians(yw)
        L_ = 2.4
        for k_ in range(5):
            ux_ = -L_ * 0.5 + L_ * k_ / 4.0
            add_lbox(scene, x, z, a, ux_, 0.0, gy - 0.34, gy + 1.14, 0.09, 0.09, "TimberOakDE")
        for k_ in range(4):
            yy_ = gy + 0.24 + k_ * 0.24
            add_lbox(scene, x, z, a, 0.0, 0.06 * (1 if k_ % 2 == 0 else -1), yy_ - 0.035, yy_ + 0.035,
                     L_ + 0.08, 0.055, "TimberWeatheredDE")
        occupied.append((x - 1.35, x + 1.35, z - 0.35, z + 0.35))

    def add_herb_spiral(x, z, yw, gy):
        a = math.radians(yw)
        # 3-tier stepped dry-stone herb spiral with soil & planted herbs
        add_lbox(scene, x, z, a, 0.0, 0.0, gy - 0.35, gy + 0.36, 2.10, 2.10, "ConcreteLightDE")
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 0.36, gy + 0.42, 1.90, 1.90, "GardenSoilDE")
        for sgn in (-1.0, 1.0):
            add_lbox(scene, x, z, a, sgn * 0.88, 0.0, gy + 0.36, gy + 0.72, 0.14, 1.86, "SandstoneDE")
            add_lbox(scene, x, z, a, 0.0, sgn * 0.88, gy + 0.36, gy + 0.72, 1.86, 0.14, "SandstoneDE")
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 0.72, gy + 0.78, 1.42, 1.42, "GardenSoilDE")
        for sgn in (-1.0, 1.0):
            add_lbox(scene, x, z, a, sgn * 0.64, 0.0, gy + 0.72, gy + 1.04, 0.13, 1.38, "SandstoneDE")
            add_lbox(scene, x, z, a, 0.0, sgn * 0.64, gy + 0.72, gy + 1.04, 1.38, 0.13, "SandstoneDE")
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 1.04, gy + 1.10, 0.90, 0.90, "GardenSoilDE")
        for (hx_, hy_, hm_) in ((-0.45, 0.45, "CropGreenDE"), (0.45, -0.45, "CropGreenDE"), (0.0, 0.62, "StrawGoldDE"),
                                (0.62, 0.0, "CropGreenDE"), (-0.30, -0.30, "CropGreenDE")):
            add_lbox(scene, x, z, a, hx_, hy_, gy + 0.78, gy + 0.96, 0.36, 0.36, hm_)
        add_lbox(scene, x, z, a, 0.0, 0.0, gy + 1.10, gy + 1.32, 0.46, 0.46, "CropGreenDE")
        occupied.append((x - 1.30, x + 1.30, z - 1.30, z + 1.30))

    def add_boardwalk(x0_, z0_, x1_, z1_, w_=1.35, gy0_=0.52):
        L_ = math.hypot(x1_ - x0_, z1_ - z0_)
        if L_ < 2.0:
            return False
        yaw_ = math.atan2(z1_ - z0_, x1_ - x0_)
        n_seg = max(3, int(round(L_ / 1.15)))
        xs_, zs_ = [], []
        for i in range(n_seg + 1):
            t = i / float(n_seg)
            qx = x0_ + (x1_ - x0_) * t
            qz = z0_ + (z1_ - z0_) * t
            nx_ = -(z1_ - z0_) / L_
            nz_ = (x1_ - x0_) / L_
            for sgn in (-0.80, 0.0, 0.80):
                px_ = qx + nx_ * sgn
                pz_ = qz + nz_ * sgn
                if _covers_asphalt(scene, px_, pz_, pad=0.80):
                    return False
                if any(bx0 - 0.35 <= px_ <= bx1 + 0.35 and bz0 - 0.35 <= pz_ <= bz1 + 0.35 for bx0, bx1, bz0, bz1 in occupied):
                    return False
                if not inr_rect(px_, pz_, rects[0], 2.0):
                    return False
            xs_.append(qx); zs_.append(qz)
        g_top = max(float(sample_ground_y(fs, qx, qz)) for qx, qz in zip(xs_, zs_)) + gy0_
        # stringers
        cx_, cz_ = 0.5 * (x0_ + x1_), 0.5 * (z0_ + z1_)
        for sgn in (-0.52, 0.52):
            add_lbox(scene, cx_, cz_, yaw_, 0.0, sgn, g_top - 0.24, g_top - 0.06, L_ + 0.15, 0.12, "TimberOakDE")
        # posts down to terrain
        for i in range(n_seg + 1):
            qx, qz = xs_[i], zs_[i]
            gy_i = float(sample_ground_y(fs, qx, qz))
            for sgn in (-0.56, 0.56):
                px_ = qx - math.sin(yaw_) * sgn
                pz_ = qz + math.cos(yaw_) * sgn
                add_world_box(scene, px_ - 0.07, gy_i - 0.40, pz_ - 0.07, px_ + 0.07, g_top - 0.12, pz_ + 0.07, "TimberOakDE")
        # deck planks
        for i in range(n_seg):
            t = (i + 0.5) / float(n_seg)
            qx = x0_ + (x1_ - x0_) * t
            qz = z0_ + (z1_ - z0_) * t
            add_lbox(scene, qx, qz, yaw_, 0.0, 0.0, g_top - 0.06, g_top + 0.02,
                     (L_ / n_seg) - 0.04, w_ - 0.16, "ScaffoldPlankDE")
        # low rope-rail handrail on one side (posts + top rail)
        for i in range(0, n_seg + 1, 2):
            qx, qz = xs_[i], zs_[i]
            px_ = qx - math.sin(yaw_) * 0.60
            pz_ = qz + math.cos(yaw_) * (-0.60)
            add_world_box(scene, px_ - 0.05, g_top, pz_ - 0.05, px_ + 0.05, g_top + 0.98, pz_ + 0.05, "TimberWeatheredDE")
        add_lbox(scene, cx_, cz_, yaw_, 0.0, -0.60, g_top + 0.90, g_top + 0.98, L_ + 0.10, 0.08, "TimberWeatheredDE")
        occupied.append((min(x0_, x1_) - 1.2, max(x0_, x1_) + 1.2, min(z0_, z1_) - 1.2, max(z0_, z1_) + 1.2))
        return True

    nb = 0
    for (bx, bz, byw) in grid_b[:120]:
        if nb >= 8:
            break
        if _covers_asphalt(scene, bx, bz, pad=0.9):
            continue
        if deck_xy and math.hypot(bx - deck_xy[0], bz - deck_xy[1]) < 6.0:
            continue
        if add_wood_bench(scene, bx, bz, byw, rects, occupied):
            nb += 1
            added += 1

    # 4) Cycle 6 micro-detail: 2 timber picnic tables + 3-bay compost bin + 2 bird boxes + 4 waymark posts
    nt = 0
    for (bx, bz, byw) in grid_b[:160]:
        if nt >= 5:
            break
        sp = _pick_clear_spot(scene, [(bx, bz, byw)], 1.25, 0.95, rects, occupied, pad=0.75, max_dy=0.45)
        if sp:
            x2, z2, yw2, gy2 = sp
            add_picnic_table(x2, z2, yw2, gy2)
            nt += 1
            added += 1
    # compost bin near Freilandlabor garden
    sp = _pick_clear_spot(scene, grid_a, 1.45, 0.75, rects, occupied, pad=0.65, max_dy=0.45)
    if sp:
        x2, z2, yw2, gy2 = sp
        add_compost_bin(x2, z2, yw2, gy2)
        added += 1
    # bird boxes + waymark posts along trails
    nh = 0
    for (bx, bz, byw) in grid_b[20:110]:
        if nh >= 5:
            break
        sp = _pick_clear_spot(scene, [(bx, bz, byw)], 0.30, 0.30, rects, occupied, pad=0.60, max_dy=0.45)
        if sp:
            x2, z2, yw2, gy2 = sp
            add_bird_box(x2, z2, yw2, gy2)
            nh += 1
            added += 1
    nw = 0
    for (bx, bz, byw) in grid_b[60:180]:
        if nw >= 8:
            break
        sp = _pick_clear_spot(scene, [(bx, bz, byw)], 0.25, 0.25, rects, occupied, pad=0.60, max_dy=0.45)
        if sp:
            x2, z2, yw2, gy2 = sp
            add_waymark_post(x2, z2, yw2, gy2)
            nw += 1
            added += 1
    # 5) Cycle 8: hay rack / insect hotels / seed tables / pasture boundary stones
    nhay = 0
    for (bx, bz, byw) in grid_b[10:90]:
        if nhay >= 1:
            break
        sp = _pick_clear_spot(scene, [(bx, bz, byw)], 1.45, 0.78, rects, occupied, pad=0.75, max_dy=0.45)
        if sp:
            x2, z2, yw2, gy2 = sp
            add_hay_rack(x2, z2, yw2, gy2)
            nhay += 1
            added += 1
    nin = 0
    for (bx, bz, byw) in grid_a[:80] + grid_b[:80]:
        if nin >= 2:
            break
        sp = _pick_clear_spot(scene, [(bx, bz, byw)], 0.85, 0.34, rects, occupied, pad=0.65, max_dy=0.45)
        if sp:
            x2, z2, yw2, gy2 = sp
            add_insect_hotel(x2, z2, yw2, gy2)
            nin += 1
            added += 1
    ntb = 0
    for (bx, bz, byw) in grid_a[:140]:
        if ntb >= 2:
            break
        sp = _pick_clear_spot(scene, [(bx, bz, byw)], 1.05, 0.52, rects, occupied, pad=0.65, max_dy=0.45)
        if sp:
            x2, z2, yw2, gy2 = sp
            add_seed_table(x2, z2, yw2, gy2)
            ntb += 1
            added += 1
    nbs = 0
    for (bx, bz, byw) in grid_b[30:130]:
        if nbs >= 4:
            break
        sp = _pick_clear_spot(scene, [(bx, bz, byw)], 0.28, 0.28, rects, occupied, pad=0.60, max_dy=0.45)
        if sp:
            x2, z2, yw2, gy2 = sp
            add_boundary_stone(x2, z2, yw2, gy2)
            nbs += 1
            added += 1
    # 6) Cycle 9: meadow info lecterns, herb spirals, wetland boardwalk, orchard ladders, harvest crates, wattle hurdles
    nlec = 0
    for (lx0, lz0, lyw) in [(1974.0, -4808.0, 165.0), (2028.0, -5204.0, 190.0),
                            (2036.0, -4892.0, 150.0), (1964.0, -5040.0, 130.0),
                            (1992.0, -5120.0, 175.0), (2050.0, -4970.0, 110.0)]:
        if nlec >= 4:
            break
        sp = _pick_clear_spot(scene, [(lx0, lz0, lyw)], 0.78, 0.55, rects, occupied, pad=0.88, max_dy=0.45)
        if not sp:
            sp = _pick_clear_spot(scene, grid_a[:120] + grid_b[:120], 0.78, 0.55, rects, occupied, pad=0.88, max_dy=0.45)
        if sp:
            x2, z2, yw2, gy2 = sp
            ttl = ("NSG DOENCHE WEIDEPROJEKT", "FREILANDLABOR DOENCHE",
                   "DOENCHE RUNDWEG", "WIESENTAL LEHRPFAD")[nlec]
            add_meadow_lectern(x2, z2, yw2, gy2, ttl, "BEWEIDUNG MIT SCHAFEN & ZIEGEN  |  BITTE AUF WEGEN BLEIBEN", stats)
            nlec += 1
            added += 1
    nhs = 0
    for (bx, bz, byw) in grid_a[:100] + grid_b[:100]:
        if nhs >= 2:
            break
        sp = _pick_clear_spot(scene, [(bx, bz, byw)], 1.15, 1.15, rects, occupied, pad=0.85, max_dy=0.45)
        if sp:
            x2, z2, yw2, gy2 = sp
            add_herb_spiral(x2, z2, yw2, gy2)
            nhs += 1
            added += 1
    # wetland boardwalk across low hollow east of Freilandlabor (verified off-asphalt / no buildings)
    bw_ok = False
    for (ax_, az_, bx_, bz_) in [(1968.0, -4932.0, 1992.0, -4948.0), (2008.0, -4862.0, 2032.0, -4878.0),
                                 (1994.0, -5094.0, 2016.0, -5108.0)]:
        if add_boardwalk(ax_, az_, bx_, bz_):
            added += 1
            bw_ok = True
            break
    nlad = 0
    for (bx, bz, byw) in grid_a[15:120] + grid_b[15:120]:
        if nlad >= 2:
            break
        sp = _pick_clear_spot(scene, [(bx, bz, byw)], 0.52, 0.68, rects, occupied, pad=0.70, max_dy=0.45)
        if sp:
            x2, z2, yw2, gy2 = sp
            add_orchard_ladder(x2, z2, yw2, gy2)
            nlad += 1
            added += 1
    ncr = 0
    for (bx, bz, byw) in grid_a[25:150] + grid_b[25:150]:
        if ncr >= 3:
            break
        sp = _pick_clear_spot(scene, [(bx, bz, byw)], 0.52, 0.42, rects, occupied, pad=0.65, max_dy=0.45)
        if sp:
            x2, z2, yw2, gy2 = sp
            add_crate_stack(x2, z2, yw2, gy2)
            ncr += 1
            added += 1
    nwh = 0
    for (bx, bz, byw) in grid_b[40:160] + grid_a[40:160]:
        if nwh >= 2:
            break
        sp = _pick_clear_spot(scene, [(bx, bz, byw)], 1.25, 0.25, rects, occupied, pad=0.70, max_dy=0.45)
        if sp:
            x2, z2, yw2, gy2 = sp
            add_wattle_hurdle(x2, z2, yw2, gy2)
            nwh += 1
            added += 1
    # extra trailside sign near teaching garden
    for (sx, sz, syw, txt) in [(1996.0, -4822.0, 170.0, "DOENCHE LEHRPFAD"),
                               (2014.0, -5004.0, 140.0, "DOENCHE LEHRPFAD"),
                               (2032.0, -4890.0, 165.0, "DOENCHE WIESENRUNDGANG"),
                               (1952.0, -5054.0, 110.0, "FREILANDLABOR INFOPFAD"),
                               (1988.0, -4930.0, 145.0, "BOHLENWEG MOORWIESE")]:
        if not _covers_asphalt(scene, sx, sz, pad=0.55) and not any(
                bx0 - 0.8 <= sx <= bx1 + 0.8 and bz0 - 0.8 <= sz <= bz1 + 0.8 for bx0, bx1, bz0, bz1 in occupied):
            # simple wooden post + green PIL sign plate
            gy_s = float(sample_ground_y(fs, sx, sz))
            add_world_cyl(scene, sx, sz, gy_s - 0.35, gy_s + 1.85, 0.07, "TimberOakDE", segs=6, cap_top=True)
            try:
                sk = scene.mat_bank.make_shop_sign_tex(txt, bg_rgb=(20, 68, 36), fg_rgb=(246, 244, 236))
                a_s = math.radians(syw)
                ca_s, sa_s = math.cos(a_s), math.sin(a_s)
                p0 = (sx + ca_s * 0.04, gy_s + 1.30, sz + sa_s * 0.04)
                # front quad
                nx_s, nz_s = ca_s, sa_s
                ux_s, uz_s = -sa_s, ca_s
                hw_, hh_ = 0.66, 0.27
                pts = [(p0[0] - ux_s * hw_, p0[1] - hh_, p0[2] - uz_s * hw_),
                       (p0[0] + ux_s * hw_, p0[1] - hh_, p0[2] + uz_s * hw_),
                       (p0[0] + ux_s * hw_, p0[1] + hh_, p0[2] + uz_s * hw_),
                       (p0[0] - ux_s * hw_, p0[1] + hh_, p0[2] - uz_s * hw_)]
                lp = [scene.to_local(*q) for q in pts]
                e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
                e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1], lp[3][2] - lp[0][2])
                fnx = e1[1] * e2[2] - e1[2] * e2[1]
                fnz = e1[0] * e2[1] - e1[1] * e2[0]
                if fnx * nx_s + fnz * (-nz_s) < 0.0:
                    lp = [lp[1], lp[0], lp[3], lp[2]]
                scene.mesh.add_face([scene.mesh.add_vert(*q) for q in lp], sk,
                                    uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
                add_oriented_bar(scene, sx - ca_s * 0.02, gy_s + 1.30, sz - sa_s * 0.02, a_s, 1.42, 0.055, 0.62, "TimberOakDE")
                occupied.append((sx - 0.8, sx + 0.8, sz - 0.8, sz + 0.8))
                stats["trail_signs"] = stats.get("trail_signs", 0) + 1
                added += 1
            except Exception as e:
                print("  [doenche sign err]", e, flush=True)
    stats["doenche_garden_items"] = stats.get("doenche_garden_items", 0) + added
    print(f"  [doenche c6] {key}: {added} garden/deck/bench/micro items", flush=True)
    return added


CORRIDOR_FURN = {
    "ks068_sw_hub_augustinum": (("Im Druseltal", "Druseltalstra", "Elgersh"), 5),
    "ks068_sw_luisenhaus_n": (("Druseltalstra", "Im Druseltal", "Hugo-Preuss"), 5),
    "ks068_sw_luisenhaus_s": (("Konrad-Adenauer", "Elgersh", "Dachsberg"), 8),
    "ks068_nw_brasselsberg_ridge": (("Konrad-Adenauer", "Im Rosental", "Zeche-Marie"), 5),
    "ks068_nw_village_west": (("Brasselsbergstr", "Nordshaeuser", "Bluetenweg"), 4),
    "ks068_nw_village_east": (("Nordshaeuser", "An den Vogelwiesen", "Am Eichelgarten"), 6),
    "ks068_ce_stiftsheim_w": (("Druseltalstra", "Firnsbach", "Schauenburg"), 4),
    "ks068_ce_stiftsheim_e": (("Kaulenberg", "Kuhberg", "Ahrensberg"), 4),
    "ks068_e_valley_n": (("Heinrich-Schuetz-Allee", "Doencheweg", "Johann-Hermann"), 4),
    "ks068_e_valley_s": (("Heinrich-Schuez-Allee", "Dachsberg", "Doencheweg", "Heinrich-Sch"), 6),
    "ks068_ne_lfs_west": (("Heinrich-Schuetz-Allee", "Im Rosental"), 3),
    "ks068_ne_doenche_east": (("Heinrich-Schuetz-Allee", "Doencheweg"), 4),
}


def add_corridor_furniture(scene, key, rects, occupied, stats, budget_tris=None):
    """Cycle 5: verified street furniture & lamps along real named arterials (Druseltalstrasse,
    Konrad-Adenauer, Brasselsbergstrasse, Heinrich-Schuetz-Allee, ...)."""
    cfg = CORRIDOR_FURN.get(key)
    if not cfg:
        return 0
    prefixes, target = cfg
    fs = scene.fsb
    rect0 = rects[0]
    rng = random.Random(sum((i + 1) * ord(c) for i, c in enumerate(key)) & 0xFFFF)
    cands = []
    for st in OSM_STREETS:
        nm = _norm_street_name(st.get("name") or "")
        hw = st.get("highway") or ""
        if not nm or hw in ("footway", "path", "track", "steps", "cycleway", "service", "pedestrian"):
            continue
        if not any(nm.startswith(p) for p in prefixes):
            continue
        g = []
        for p in (st.get("geometry_world") or []):
            try:
                g.append((float(p[0]), float(p[1])))
            except Exception:
                continue
        if len(g) < 2:
            continue
        for seg_i in range(len(g) - 1):
            ax, az = g[seg_i]
            bx, bz = g[seg_i + 1]
            L = math.hypot(bx - ax, bz - az)
            if L < 0.5:
                continue
            ns = max(1, int(round(L / 20.0)))
            tx, tz = (bx - ax) / L, (bz - az) / L
            for k in range(ns):
                t = (k + 0.5) / ns
                x = ax + (bx - ax) * t
                z = az + (bz - az) * t
                if not inr_rect(x, z, rect0, 6.0):
                    continue
                for side in (1.0, -1.0):
                    nx, nz = -tz * side, tx * side
                    last = None
                    s = 0.0
                    if fs.has_asphalt(x, z):
                        last = 0.0
                    while s < 12.0:
                        s += 0.4
                        if fs.has_asphalt(x + nx * s, z + nz * s):
                            last = s
                    if last is None or last > 5.5:
                        continue
                    for extra in (2.70, 3.25, 3.85, 4.5):
                        px, pz = x + nx * (last + extra), z + nz * (last + extra)
                        if inr_rect(px, pz, rect0, 2.6) and not _covers_asphalt(scene, px, pz, pad=0.85):
                            cands.append((px, pz, math.degrees(math.atan2(-nz, -nx))))
                            break
    rng.shuffle(cands)
    placed = []
    n = 0
    had_post = False
    had_bank = False
    for (px, pz, yw) in cands:
        if n >= target:
            break
        if budget_tris is not None and scene.mesh.triangle_count() > budget_tris - 220:
            break
        if any(math.hypot(px - qx, pz - qz) < 13.0 for qx, qz in placed):
            continue
        if any(bx0 - 0.8 <= px <= bx1 + 0.8 and bz0 - 0.8 <= pz <= bz1 + 0.8 for bx0, bx1, bz0, bz1 in occupied):
            continue
        kind = n % 7
        ok = False
        if kind == 2:
            gs = [gnd(scene, px + ox, pz + oz) for ox, oz in ((0, 0), (1.1, 0), (-1.1, 0), (0, 1.1), (0, -1.1))]
            if max(gs) - min(gs) <= 0.24:
                try:
                    ok = bool(scene.add_lamp_row([(px, pz)], style="de_galv_led", height=7.2, min_dedup_m=11.0))
                except Exception:
                    ok = False
        elif kind == 0:
            ok = add_wood_bench(scene, px, pz, yw, rects, occupied)
        elif kind == 1:
            ok = try_prop(scene, furniture_de.add_hex_concrete_planter, px, pz, rects, occupied,
                          margin=2.4, pad=1.0, foot_r=0.85, yaw=yw, with_shrub=True, seed=300 + n)
        elif kind == 3:
            ok = try_prop(scene, furniture_de.add_german_park_bench, px, pz, rects, occupied,
                          margin=2.4, pad=0.9, foot_r=1.1, yaw=yw, length=1.8)
        elif kind == 4:
            code = ("Z274-30", "Z205", "Z215", "Z350", "Z286")[n % 5]
            ok = add_stvo_sign_safe(scene, px, pz, yw, rects=rects, code=code)
        elif kind == 5:
            ok = try_prop(scene, furniture_de.add_parking_meter_de, px, pz, rects, occupied,
                          margin=2.4, pad=0.8, foot_r=0.45, yaw=yw)
        else:
            if not had_post:
                ok = try_prop(scene, furniture_de.add_deutsche_post_box, px, pz, rects, occupied,
                              margin=2.4, pad=0.9, foot_r=0.5, yaw=yw)
                if ok:
                    had_post = True
            elif not had_bank:
                ok = try_prop(scene, furniture_de.add_glass_recycling_bank, px, pz, rects, occupied,
                              margin=3.0, pad=1.3, foot_r=0.9, yaw=yw)
                if ok:
                    had_bank = True
            else:
                ok = try_prop(scene, furniture_de.add_stvo_bollard, px, pz, rects, occupied,
                              margin=2.2, pad=0.8, foot_r=0.32, yaw=yw, style="drop_post")
        if ok:
            placed.append((px, pz))
            n += 1
            stats["corridor_furn"] = stats.get("corridor_furn", 0) + 1
    return n


def add_block_details(scene, key, rects, occupied, stats, fsb_data, soft_tri_cap=24500, sw_budget=None, car_specs=None, car_limit=8, role_="details"):
    f = scene.fsb

    def tri_left():
        return soft_tri_cap - scene.mesh.triangle_count()

    # ---- 1. Crosswalks (verified OSM crossing locations) ----
    xw_map = {
        "ks068_sw_hub_augustinum": [],  # added inside add_tram_hub
        "ks068_sw_luisenhaus_n": [
            ((1049.0, -5514.6), (1047.6, -5517.3), 2.8, 4),
            ((1074.5, -5490.2), (1070.0, -5492.0), 2.8, 4),
        ],
        "ks068_nw_brasselsberg_ridge": [
            ((709.4, -4913.1), (703.2, -4916.4), 3.2, 7),
            ((645.3, -4818.3), (649.3, -4818.1), 3.0, 4),
            ((1002.9, -5185.2), (998.9, -5182.6), 3.0, 5),
            ((975.0, -5200.0), (975.0, -5195.0), 2.8, 4),
        ],
        "ks068_nw_village_west": [
            ((623.0, -4509.8), (622.5, -4505.3), 3.0, 5),
        ],
        "ks068_nw_village_east": [],
        "ks068_ce_stiftsheim_w": [
            ((1278.6, -5623.2), (1276.7, -5628.6), 3.2, 6),
            ((1281.2, -5620.0), (1281.2, -5613.0), 3.0, 5),
        ],
        "ks068_e_valley_s": [
            ((2053.1, -5311.6), (2049.7, -5307.0), 3.2, 6),
            ((1878.0, -5420.0), (1874.0, -5416.0), 3.0, 5),
        ],
        "ks068_e_valley_n": [], "ks068_ne_lfs_west": [], "ks068_ne_doenche_east": [],
        "ks068_sw_luisenhaus_s": [], "ks068_ce_stiftsheim_e": [],
    }
    n_xw = 0
    for p0, p1, w, st in xw_map.get(key, []):
        n_xw += add_rm_crosswalk(scene, p0, p1, width=w, stripes=st, rects=rects)
    stats["crosswalk_tiles"] = stats.get("crosswalk_tiles", 0) + n_xw

    # ---- 2. Block-specific NVV pylons, benches, planters, bollards, signs, lamps, hedges ----
    if key == "ks068_sw_hub_augustinum":
        # Druseltal hub + CVJM + Revierfoersterei + Am Steinbruch stops
        pylon_pts = [
            (894.3, -5389.8, 120.0), (895.6, -5410.3, 300.0), (865.7, -5365.0, 60.0),
            (878.7, -5392.0, 240.0), (857.5, -5395.6, 150.0), (874.5, -5376.5, 55.0),
            (884.5, -5391.5, 235.0), (539.2, -5605.8, 200.0), (569.5, -5594.0, 20.0),
        ]
        n_pyl = 0
        for (x, z, yw) in pylon_pts:
            if scene.mesh.triangle_count() > soft_tri_cap - 500:
                break
            if try_stop_pylon(scene, x, z, yw, rects, occupied):
                n_pyl += 1
        hub_benches = [(872.0, -5418.5, 120.0), (895.5, -5400.0, 250.0), (822.4, -5427.4, 205.0),
                       (860.0, -5392.0, 148.0), (880.5, -5386.0, 328.0)]
        for i, (x, z, yw) in enumerate(hub_benches):
            if scene.mesh.triangle_count() > soft_tri_cap - 900:
                break
            if i < 3:
                try_prop(scene, furniture_de.add_german_park_bench, x, z, rects, occupied,
                         margin=1.2, pad=0.8, foot_r=1.15, yaw=yw, length=1.8)
            else:
                add_wood_bench(scene, x, z, yw, rects, occupied)
        for (x, z, yw) in ((852.5, -5372.5, 57.8), (881.5, -5412.5, 57.8), (897.0, -5404.0, 120.0)):
            if scene.mesh.triangle_count() < soft_tri_cap - 600:
                add_bike_rack(scene, x, z, yw, rects, occupied, hoops=4)
        for i, (x, z) in enumerate(((884.0, -5405.5), (858.0, -5374.0), (798.0, -5429.0), (762.0, -5495.0),
                                    (873.0, -5380.5), (893.0, -5408.5))):
            if scene.mesh.triangle_count() < soft_tri_cap - 400:
                try_prop(scene, furniture_de.add_hex_concrete_planter, x, z, rects, occupied,
                         margin=1.4, pad=1.1, foot_r=0.90, yaw=30.0 * i, with_shrub=True, seed=10 + i)
        for i, (x, z) in enumerate(((879.0, -5412.0), (857.0, -5373.0), (886.0, -5398.0),
                                    (854.0, -5370.0), (880.0, -5410.0))):
            if scene.mesh.triangle_count() < soft_tri_cap - 250:
                try_prop(scene, furniture_de.add_stvo_bollard, x, z, rects, occupied,
                         margin=1.2, pad=0.7, foot_r=0.30, yaw=float(i * 40), style="drop_post")
        try_prop(scene, furniture_de.add_deutsche_post_box, 846.0, -5434.0, rects, occupied,
                 margin=1.2, pad=0.8, foot_r=0.50, yaw=114.0)
        try_prop(scene, furniture_de.add_deutsche_post_box, 880.5, -5372.0, rects, occupied,
                 margin=1.2, pad=0.8, foot_r=0.50, yaw=60.0)
        for (x, z, yw, code) in ((881.2, -5412.7, 210.0, "Z215"), (852.0, -5366.5, 30.0, "Z215"),
                                 (905.0, -5432.0, 200.0, "Z274-30"), (762.0, -5503.0, 130.0, "Z274-30"),
                                 (888.0, -5436.0, 180.0, "Z350"),
                                 (915.5, -5448.0, 240.0, "Z350"),
                                 (786.0, -5416.0, 190.0, "Z350"), (850.0, -5415.0, 260.0, "Z205")):
            add_stvo_sign_safe(scene, x, z, yw, rects=rects, code=code)
        hedges = [
            ([(778.0, -5480.0), (790.0, -5486.0)], 1.15, 14, "privet_trimmed"),
            ([(796.0, -5498.0), (806.0, -5506.0)], 1.10, 15, "privet_trimmed"),
            ([(1000.0, -5438.0), (1012.0, -5432.0)], 1.15, 16, "privet_trimmed"),
            ([(1082.0, -5445.0), (1094.0, -5439.0)], 1.10, 17, "privet_trimmed"),
            ([(898.0, -5410.0), (906.0, -5402.0)], 1.05, 18, "privet_trimmed"),
            ([(764.0, -5512.0), (774.0, -5520.0)], 1.15, 19, "privet_trimmed"),
            ([(842.0, -5445.0), (854.0, -5451.0)], 1.10, 20, "privet_trimmed"),
            ([(874.0, -5464.0), (884.0, -5472.0)], 1.10, 21, "privet_trimmed"),
            ([(462.0, -5210.0), (482.0, -5202.0)], 1.35, 22, "wild_shrub_slope"),
            ([(512.0, -5268.0), (536.0, -5276.0)], 1.45, 23, "wild_shrub_slope"),
        ]
        for (hp, hh, sd, stl) in hedges:
            if tri_left() > 900:
                add_hedge_safe(scene, hp, rects, occupied, height=hh, width=0.85, seed=sd,
                               tri_budget=soft_tri_cap, style=stl)
        safe_lamp_row(scene, [(968.0, -5590.0), (960.0, -5520.0), (943.0, -5480.0), (935.0, -5440.0)],
                      rects, occupied, spacing=26.0, height=7.6, max_new=4)
        safe_lamp_row(scene, [(822.0, -5427.0), (790.0, -5405.0), (845.0, -5354.0)],
                      rects, occupied, spacing=28.0, height=7.4, max_new=3)
        add_auto_street_lamps(scene, key, rects, occupied, fsb_data, tri_left(), max_lamps_cap=int(BLOCK_TUNE.get(key, {}).get("alamp", 5)))

    elif key in ("ks068_sw_luisenhaus_n", "ks068_sw_luisenhaus_s"):
        for (x, z, yw) in ((1254.0, -5315.0, 90.0), (1105.0, -5425.0, 180.0), (1048.0, -5530.0, 60.0),
                           (912.8, -5150.1, 170.0), (988.8, -5185.4, 10.0)):
            if scene.mesh.triangle_count() < soft_tri_cap - 400:
                try_stop_pylon(scene, x, z, yw, rects, occupied)
        for (x, z, yw) in ((1018.0, -5445.0, 100.0), (1112.0, -5468.0, 210.0), (1140.0, -5310.0, 40.0),
                           (1218.0, -5560.0, 185.0), (990.0, -5560.0, 270.0)):
            if scene.mesh.triangle_count() < soft_tri_cap - 400:
                add_wood_bench(scene, x, z, yw, rects, occupied)
        if scene.mesh.triangle_count() < soft_tri_cap - 800:
            try_prop(scene, furniture_de.add_german_park_bench, 1017.0, -5468.0, rects, occupied,
                     margin=1.2, pad=0.8, foot_r=1.15, yaw=95.0, length=1.8)
        for i, (x, z) in enumerate(((1010.0, -5435.0), (1080.0, -5442.0), (1120.0, -5470.0),
                                    (1040.0, -5550.0), (1160.0, -5400.0))):
            if scene.mesh.triangle_count() < soft_tri_cap - 400:
                try_prop(scene, furniture_de.add_hex_concrete_planter, x, z, rects, occupied,
                         margin=1.4, pad=1.0, foot_r=0.90, yaw=25.0 * i, with_shrub=True, seed=30 + i)
        for i, (x, z) in enumerate(((1005.0, -5428.0), (1082.0, -5446.0), (1118.0, -5456.0))):
            if scene.mesh.triangle_count() < soft_tri_cap - 250:
                try_prop(scene, furniture_de.add_stvo_bollard, x, z, rects, occupied,
                         margin=1.2, pad=0.7, foot_r=0.30, yaw=float(i * 42), style="drop_post")
        try_prop(scene, furniture_de.add_deutsche_post_box, 1002.0, -5488.0, rects, occupied,
                 margin=1.2, pad=0.8, foot_r=0.50, yaw=90.0)
        for (x, z, yw, code) in ((1018.0, -5484.0, 10.0, "Z274-30"), (1114.0, -5448.0, 180.0, "Z215"),
                                 (1068.0, -5528.0, 130.0, "Z205"), (1220.0, -5580.0, 250.0, "Z286"),
                                 (1175.0, -5285.0, 80.0, "Z274-30"), (936.0, -5466.0, 320.0, "Z350"),
                                 (968.0, -5476.0, 320.0, "Z350")):
            add_stvo_sign_safe(scene, x, z, yw, rects=rects, code=code)
        hedges = [
            ([(972.0, -5442.0), (984.0, -5436.0)], 1.15, 31, "privet_trimmed"),
            ([(1028.0, -5488.0), (1040.0, -5482.0)], 1.15, 32, "privet_trimmed"),
            ([(1072.0, -5445.0), (1084.0, -5439.0)], 1.15, 33, "privet_trimmed"),
            ([(1100.0, -5478.0), (1114.0, -5472.0)], 1.10, 34, "privet_trimmed"),
            ([(1060.0, -5335.0), (1078.0, -5329.0)], 1.35, 35, "wild_shrub_slope"),
            ([(1180.0, -5450.0), (1198.0, -5444.0)], 1.35, 36, "wild_shrub_slope"),
        ]
        for (hp, hh, sd, stl) in hedges:
            if tri_left() > 900:
                add_hedge_safe(scene, hp, rects, occupied, height=hh, width=0.85, seed=sd,
                               tri_budget=soft_tri_cap, style=stl)
        safe_lamp_row(scene, [(960.0, -5520.0), (1040.0, -5515.0), (1075.0, -5485.0), (1150.0, -5460.0)],
                      rects, occupied, spacing=28.0, height=7.4, max_new=7)
        add_auto_street_lamps(scene, key, rects, occupied, fsb_data, tri_left(), max_lamps_cap=int(BLOCK_TUNE.get(key, {}).get("alamp", 5)))

    elif key == "ks068_nw_brasselsberg_ridge":
        for (x, z, yw) in ((709.6, -4943.9, 240.0), (682.7, -4855.6, 60.0),
                           (950.0, -5155.0, 170.0), (1000.0, -5188.0, 20.0), (1130.0, -4980.0, 250.0)):
            if scene.mesh.triangle_count() < soft_tri_cap - 400:
                try_stop_pylon(scene, x, z, yw, rects, occupied)
        for (x, z, yw) in ((991.0, -4847.6, 100.0), (540.0, -4960.0, 80.0), (960.0, -5020.0, 140.0),
                           (1010.0, -5210.0, 15.0)):
            if scene.mesh.triangle_count() < soft_tri_cap - 300:
                add_wood_bench(scene, x, z, yw, rects, occupied)
        for (x, z, yw) in ((990.0, -5190.0, 190.0),):
            if scene.mesh.triangle_count() < soft_tri_cap - 800:
                try_prop(scene, furniture_de.add_german_park_bench, x, z, rects, occupied,
                         margin=1.2, pad=0.8, foot_r=1.15, yaw=yw, length=1.8)
        for i, (x, z) in enumerate(((975.0, -5170.0), (1025.0, -5195.0), (950.0, -4960.0))):
            if scene.mesh.triangle_count() < soft_tri_cap - 400:
                try_prop(scene, furniture_de.add_hex_concrete_planter, x, z, rects, occupied,
                         margin=1.4, pad=1.0, foot_r=0.90, yaw=20.0 * i, with_shrub=True, seed=50 + i)
        for (x, z, yw, code) in ((702.0, -4890.0, 250.0, "Z286"), (710.0, -4914.0, 150.0, "Z350"),
                                 (998.0, -5180.0, 170.0, "Z350"), (1020.0, -5170.0, 350.0, "Z274-30"),
                                 (920.0, -4910.0, 220.0, "Z205"), (840.0, -4900.0, 310.0, "Z274-30"),
                                 (1145.0, -5035.0, 50.0, "Z286")):
            add_stvo_sign_safe(scene, x, z, yw, rects=rects, code=code)
        hedges = [
            ([(990.0, -5165.0), (1004.0, -5159.0)], 1.15, 51, "privet_trimmed"),
            ([(1060.0, -5140.0), (1074.0, -5134.0)], 1.10, 52, "privet_trimmed"),
            ([(1120.0, -4860.0), (1134.0, -4854.0)], 1.15, 53, "privet_trimmed"),
            ([(1160.0, -4990.0), (1180.0, -4984.0)], 1.35, 55, "wild_shrub_slope"),
        ]
        for (hp, hh, sd, stl) in hedges:
            if tri_left() > 900:
                add_hedge_safe(scene, hp, rects, occupied, height=hh, width=0.85, seed=sd,
                               tri_budget=soft_tri_cap, style=stl)
        safe_lamp_row(scene, [(670.0, -4850.0), (700.0, -4910.0), (965.0, -5180.0), (1030.0, -5120.0),
                              (1120.0, -4960.0)], rects, occupied, spacing=28.0, height=7.4, max_new=7)
        add_auto_street_lamps(scene, key, rects, occupied, fsb_data, tri_left(), max_lamps_cap=int(BLOCK_TUNE.get(key, {}).get("alamp", 5)))

    elif key == "ks068_nw_village_west":
        for (x, z, yw) in ((587.1, -4607.1, 190.0), (572.3, -4603.8, 10.0)):
            if scene.mesh.triangle_count() < soft_tri_cap - 400:
                try_stop_pylon(scene, x, z, yw, rects, occupied)
        for (x, z, yw) in ((680.0, -4480.0, 30.0), (610.0, -4720.0, 120.0), (760.0, -4680.0, 200.0),
                           (830.0, -4460.0, 300.0)):
            if scene.mesh.triangle_count() < soft_tri_cap - 300:
                add_wood_bench(scene, x, z, yw, rects, occupied)
        for (x, z, yw) in ((610.0, -4608.0, 185.0), (660.0, -4438.0, 15.0), (805.0, -4558.0, 340.0)):
            if scene.mesh.triangle_count() < soft_tri_cap - 800:
                try_prop(scene, furniture_de.add_german_park_bench, x, z, rects, occupied,
                         margin=1.2, pad=0.8, foot_r=1.15, yaw=yw, length=1.8)
        for i, (x, z) in enumerate(((598.0, -4608.0), (676.0, -4438.0), (810.0, -4558.0),
                                    (570.0, -4815.0))):
            if scene.mesh.triangle_count() < soft_tri_cap - 400:
                try_prop(scene, furniture_de.add_hex_concrete_planter, x, z, rects, occupied,
                         margin=1.4, pad=1.0, foot_r=0.90, yaw=25.0 * i, with_shrub=True, seed=40 + i)
        for (x, z, yw, code) in ((654.0, -4442.0, 200.0, "Z274-30"), (618.0, -4610.0, 110.0, "Z274-30"),
                                 (647.0, -4816.0, 20.0, "Z350"), (623.0, -4506.0, 180.0, "Z350"),
                                 (560.0, -4700.0, 90.0, "Z205")):
            add_stvo_sign_safe(scene, x, z, yw, rects=rects, code=code)
        hedges = [
            ([(652.0, -4420.0), (664.0, -4426.0)], 1.15, 41, "privet_trimmed"),
            ([(590.0, -4590.0), (602.0, -4584.0)], 1.15, 42, "privet_trimmed"),
            ([(788.0, -4542.0), (800.0, -4536.0)], 1.10, 43, "privet_trimmed"),
            ([(660.0, -4444.0), (672.0, -4450.0)], 1.15, 44, "privet_trimmed"),
            ([(464.0, -4720.0), (492.0, -4712.0)], 1.45, 47, "wild_shrub_slope"),
            ([(506.0, -4540.0), (534.0, -4532.0)], 1.40, 48, "wild_shrub_slope"),
        ]
        for (hp, hh, sd, stl) in hedges:
            if tri_left() > 900:
                add_hedge_safe(scene, hp, rects, occupied, height=hh, width=0.85, seed=sd,
                               tri_budget=soft_tri_cap, style=stl)
        safe_lamp_row(scene, [(640.0, -4440.0), (600.0, -4600.0), (695.0, -4710.0)],
                      rects, occupied, spacing=26.0, height=7.4, max_new=7)
        add_auto_street_lamps(scene, key, rects, occupied, fsb_data, tri_left(), max_lamps_cap=int(BLOCK_TUNE.get(key, {}).get("alamp", 5)))

    elif key == "ks068_nw_village_east":
        for (x, z, yw) in ():
            if scene.mesh.triangle_count() < soft_tri_cap - 400:
                try_stop_pylon(scene, x, z, yw, rects, occupied)
        for (x, z, yw) in ((1100.0, -4720.0, 200.0), (1210.0, -4600.0, 60.0)):
            if scene.mesh.triangle_count() < soft_tri_cap - 300:
                add_wood_bench(scene, x, z, yw, rects, occupied)
        for (x, z, yw) in ((1120.0, -4740.0, 90.0),):
            if scene.mesh.triangle_count() < soft_tri_cap - 800:
                try_prop(scene, furniture_de.add_german_park_bench, x, z, rects, occupied,
                         margin=1.2, pad=0.8, foot_r=1.15, yaw=yw, length=1.8)
        for i, (x, z) in enumerate(((950.0, -4650.0), (1060.0, -4580.0), (1010.0, -4460.0), (1140.0, -4660.0))):
            if scene.mesh.triangle_count() < soft_tri_cap - 400:
                try_prop(scene, furniture_de.add_hex_concrete_planter, x, z, rects, occupied,
                         margin=1.4, pad=1.0, foot_r=0.90, yaw=20.0 * i, with_shrub=True, seed=54 + i)
        for i, (x, z) in enumerate(((975.0, -4490.0), (1105.0, -4480.0), (1025.0, -4715.0))):
            if scene.mesh.triangle_count() < soft_tri_cap - 250:
                try_prop(scene, furniture_de.add_stvo_bollard, x, z, rects, occupied,
                         margin=1.2, pad=0.7, foot_r=0.30, yaw=float(i * 42), style="drop_post")
        try_prop(scene, furniture_de.add_deutsche_post_box, 985.0, -4535.0, rects, occupied,
                 margin=1.6, pad=0.8, foot_r=0.50, yaw=60.0)
        try_prop(scene, furniture_de.add_glass_recycling_bank, 1005.0, -4630.0, rects, occupied,
                 margin=2.2, pad=1.3, foot_r=0.90, yaw=20.0)
        for (x, z, yw, code) in ((1210.0, -4760.0, 120.0, "Z274-30"), (1005.0, -4490.0, 20.0, "Z274-30"),
                                 (880.0, -4520.0, 190.0, "Z215"), (1160.0, -4680.0, 90.0, "Z350")):
            add_stvo_sign_safe(scene, x, z, yw, rects=rects, code=code)
        hedges = [
            ([(950.0, -4660.0), (964.0, -4654.0)], 1.15, 56, "privet_trimmed"),
            ([(1010.0, -4680.0), (1024.0, -4674.0)], 1.15, 57, "privet_trimmed"),
            ([(1080.0, -4540.0), (1094.0, -4534.0)], 1.10, 58, "privet_trimmed"),
            ([(1180.0, -4500.0), (1194.0, -4494.0)], 1.15, 59, "privet_trimmed"),
            ([(900.0, -4410.0), (916.0, -4404.0)], 1.15, 92, "privet_trimmed"),
            ([(1040.0, -4450.0), (1056.0, -4444.0)], 1.10, 93, "privet_trimmed"),
            ([(1120.0, -4630.0), (1138.0, -4624.0)], 1.35, 94, "wild_shrub_slope"),
            ([(940.0, -4600.0), (956.0, -4594.0)], 1.15, 95, "privet_trimmed"),
            ([(1145.0, -4705.0), (1162.0, -4699.0)], 1.35, 96, "wild_shrub_slope"),
        ]
        for (hp, hh, sd, stl) in hedges:
            if tri_left() > 900:
                add_hedge_safe(scene, hp, rects, occupied, height=hh, width=0.85, seed=sd,
                               tri_budget=soft_tri_cap, style=stl)
        safe_lamp_row(scene, [(1190.0, -4750.0), (1120.0, -4680.0), (1010.0, -4620.0)],
                      rects, occupied, spacing=24.0, height=7.4, max_new=9)
        add_auto_street_lamps(scene, key, rects, occupied, fsb_data, tri_left(), max_lamps_cap=int(BLOCK_TUNE.get(key, {}).get("alamp", 5)))

    elif key in ("ks068_ce_stiftsheim_w", "ks068_ce_stiftsheim_e"):
        for (x, z, yw) in ((1261.3, -5596.8, 200.0), (1301.5, -5643.0, 20.0), (1380.0, -5488.0, 120.0)):
            if scene.mesh.triangle_count() < soft_tri_cap - 400:
                try_stop_pylon(scene, x, z, yw, rects, occupied)
        for (x, z, yw) in ((1280.0, -5450.0, 160.0), (1285.0, -5495.0, 40.0), (1383.0, -5274.4, 80.0),
                           (1530.0, -5490.0, 200.0), (1420.0, -5420.0, 20.0)):
            if scene.mesh.triangle_count() < soft_tri_cap - 400:
                add_wood_bench(scene, x, z, yw, rects, occupied)
        for (x, z, yw) in ((1296.0, -5452.0, 100.0),):
            if scene.mesh.triangle_count() < soft_tri_cap - 800:
                try_prop(scene, furniture_de.add_german_park_bench, x, z, rects, occupied,
                         margin=1.2, pad=0.8, foot_r=1.15, yaw=yw, length=1.8)
        for i, (x, z) in enumerate(((1295.0, -5455.0), (1338.0, -5525.0), (1430.0, -5488.0), (1525.0, -5450.0))):
            if scene.mesh.triangle_count() < soft_tri_cap - 400:
                try_prop(scene, furniture_de.add_hex_concrete_planter, x, z, rects, occupied,
                         margin=1.5, pad=1.1, foot_r=0.90, yaw=35.0 * i, with_shrub=True, seed=60 + i)
        for (x, z, yw, code) in ((1317.0, -5515.0, 10.0, "Z274-30"), (1269.9, -5604.5, 80.0, "Z215"),
                                 (1280.0, -5626.0, 180.0, "Z350"), (1400.0, -5500.0, 40.0, "Z205"),
                                 (1510.0, -5468.0, 210.0, "Z274-30")):
            add_stvo_sign_safe(scene, x, z, yw, rects=rects, code=code)
        hedges = [
            ([(1288.0, -5458.0), (1300.0, -5452.0)], 1.15, 63, "privet_trimmed"),
            ([(1338.0, -5524.0), (1350.0, -5518.0)], 1.10, 64, "privet_trimmed"),
            ([(1440.0, -5520.0), (1458.0, -5514.0)], 1.15, 65, "privet_trimmed"),
            ([(1490.0, -5440.0), (1510.0, -5432.0)], 1.40, 66, "wild_shrub_slope"),
            ([(1550.0, -5580.0), (1568.0, -5574.0)], 1.35, 67, "wild_shrub_slope"),
        ]
        for (hp, hh, sd, stl) in hedges:
            if tri_left() > 900:
                add_hedge_safe(scene, hp, rects, occupied, height=hh, width=0.85, seed=sd,
                               tri_budget=soft_tri_cap, style=stl)
        safe_lamp_row(scene, [(1270.0, -5605.0), (1330.0, -5560.0), (1400.0, -5500.0), (1460.0, -5440.0)],
                      rects, occupied, spacing=28.0, height=7.4, max_new=7)
        add_auto_street_lamps(scene, key, rects, occupied, fsb_data, tri_left(), max_lamps_cap=int(BLOCK_TUNE.get(key, {}).get("alamp", 5)))

    elif key in ("ks068_e_valley_n", "ks068_e_valley_s"):
        for (x, z, yw) in ((1962.8, -5389.1, 180.0), (1963.9, -5369.9, 0.0),
                           (1754.4, -5626.8, 90.0), (1764.5, -5622.0, 270.0)):
            if scene.mesh.triangle_count() < soft_tri_cap - 400:
                try_stop_pylon(scene, x, z, yw, rects, occupied)
        for (x, z, yw) in ((1930.0, -5372.0, 90.0), (1742.0, -5638.0, 10.0),
                           (1900.0, -5430.0, 110.0), (1850.0, -5570.0, 260.0)):
            if scene.mesh.triangle_count() < soft_tri_cap - 300:
                add_wood_bench(scene, x, z, yw, rects, occupied)
        for (x, z, yw) in ((1956.0, -5382.0, 20.0), (1756.0, -5616.0, 200.0)):
            if scene.mesh.triangle_count() < soft_tri_cap - 800:
                try_prop(scene, furniture_de.add_german_park_bench, x, z, rects, occupied,
                         margin=1.2, pad=0.8, foot_r=1.15, yaw=yw, length=1.8)
        for i, (x, z) in enumerate(((1958.0, -5382.0), (1750.0, -5612.0), (1900.0, -5470.0))):
            if scene.mesh.triangle_count() < soft_tri_cap - 400:
                try_prop(scene, furniture_de.add_hex_concrete_planter, x, z, rects, occupied,
                         margin=1.5, pad=1.1, foot_r=0.90, yaw=28.0 * i, with_shrub=True, seed=70 + i)
        for i, (x, z) in enumerate(((1960.0, -5378.0), (1752.0, -5618.0))):
            if scene.mesh.triangle_count() < soft_tri_cap - 250:
                try_prop(scene, furniture_de.add_stvo_bollard, x, z, rects, occupied,
                         margin=1.0, pad=0.7, foot_r=0.30, yaw=float(i * 35), style="drop_post")
        for (x, z, yw, code) in ((1752.0, -5620.0, 90.0, "Z215"), (1965.5, -5383.5, 180.0, "Z215"),
                                 (2051.0, -5308.0, 130.0, "Z350"), (1878.0, -5420.0, 200.0, "Z286"),
                                 (1830.0, -5500.0, 130.0, "Z274-30"), (1902.0, -5392.0, 170.0, "Z274-30"),
                                 (1926.0, -5432.0, 190.0, "Z205"), (1688.0, -5466.0, 150.0, "Z350"),
                                 (1796.0, -5412.0, 110.0, "Z215"), (2012.0, -5338.0, 160.0, "Z350")):
            add_stvo_sign_safe(scene, x, z, yw, rects=rects, code=code)
        hedges = [
            ([(1732.0, -5640.0), (1744.0, -5634.0)], 1.10, 73, "privet_trimmed"),
            ([(1968.0, -5326.0), (1980.0, -5320.0)], 1.15, 74, "privet_trimmed"),
            ([(1900.0, -5560.0), (1920.0, -5552.0)], 1.35, 75, "wild_shrub_slope"),
            ([(1730.0, -5480.0), (1748.0, -5474.0)], 1.40, 76, "wild_shrub_slope"),
            ([(1845.0, -5455.0), (1864.0, -5449.0)], 1.35, 97, "wild_shrub_slope"),
            ([(1922.0, -5352.0), (1940.0, -5346.0)], 1.15, 98, "privet_trimmed"),
            ([(1696.0, -5518.0), (1714.0, -5512.0)], 1.35, 99, "wild_shrub_slope"),
            ([(1978.0, -5410.0), (1994.0, -5404.0)], 1.40, 100, "wild_shrub_slope"),
            ([(1788.0, -5608.0), (1806.0, -5602.0)], 1.10, 101, "privet_trimmed"),
        ]
        for (px_, pz_, pyw_) in ((1892.0, -5445.0, 180.0), (1780.0, -5625.0, 20.0), (1936.0, -5400.0, 140.0)):
            if scene.mesh.triangle_count() < soft_tri_cap - 300:
                add_wood_bench(scene, px_, pz_, pyw_, rects, occupied)
        try_prop(scene, furniture_de.add_deutsche_post_box, 1958.0, -5408.0, rects, occupied,
                 margin=1.8, pad=0.8, foot_r=0.50, yaw=160.0)
        try_prop(scene, furniture_de.add_parking_meter_de, 1972.0, -5390.0, rects, occupied,
                 margin=1.8, pad=0.8, foot_r=0.45, yaw=160.0)
        for (hp, hh, sd, stl) in hedges:
            if tri_left() > 900:
                add_hedge_safe(scene, hp, rects, occupied, height=hh, width=0.85, seed=sd,
                               tri_budget=soft_tri_cap, style=stl)
        safe_lamp_row(scene, [(1758.0, -5610.0), (1790.0, -5550.0), (1830.0, -5480.0), (1880.0, -5400.0),
                              (1940.0, -5360.0)], rects, occupied, spacing=24.0, height=7.4, max_new=11)
        add_auto_street_lamps(scene, key, rects, occupied, fsb_data, tri_left(), max_lamps_cap=int(BLOCK_TUNE.get(key, {}).get("alamp", 5)))

    elif key in ("ks068_ne_lfs_west", "ks068_ne_doenche_east"):
        for (x, z, yw) in ((2199.4, -5209.6, 100.0),):
            if scene.mesh.triangle_count() < soft_tri_cap - 400:
                try_stop_pylon(scene, x, z, yw, rects, occupied)
        for (x, z, yw) in ((1354.5, -5223.0, 90.0), (1390.2, -4731.5, 170.0), (1395.2, -5061.6, 220.0),
                           (1652.7, -4878.1, 260.0), (1406.8, -4850.1, 20.0), (1477.6, -5053.2, 300.0),
                           (1812.0, -5100.0, 180.0), (1826.0, -5104.0, 170.0), (1990.0, -4840.0, 200.0),
                           (2070.0, -5050.0, 300.0)):
            if scene.mesh.triangle_count() < soft_tri_cap - 300:
                add_wood_bench(scene, x, z, yw, rects, occupied)
        for (x, z, yw) in ((1816.0, -5102.0, 185.0), (1451.6, -4416.3, 200.0)):
            if scene.mesh.triangle_count() < soft_tri_cap - 800:
                try_prop(scene, furniture_de.add_german_park_bench, x, z, rects, occupied,
                         margin=1.2, pad=0.8, foot_r=1.15, yaw=yw, length=1.8)
        for i, (x, z) in enumerate(((1810.0, -5102.0), (1830.0, -5106.0), (1570.0, -5120.0), (1655.0, -5145.0))):
            if scene.mesh.triangle_count() < soft_tri_cap - 400:
                try_prop(scene, furniture_de.add_hex_concrete_planter, x, z, rects, occupied,
                         margin=1.5, pad=1.1, foot_r=0.90, yaw=28.0 * i, with_shrub=True, seed=80 + i)
        for i, (x, z) in enumerate(((1806.0, -5100.0), (1834.0, -5105.0), (1578.0, -5124.0), (1650.0, -5148.0))):
            if scene.mesh.triangle_count() < soft_tri_cap - 250:
                try_prop(scene, furniture_de.add_stvo_bollard, x, z, rects, occupied,
                         margin=1.0, pad=0.7, foot_r=0.30, yaw=float(i * 35), style="drop_post")
        for (x, z, yw, code) in ((1810.0, -5098.0, 190.0, "Z286"), (1850.0, -5200.0, 0.0, "Z205"),
                                 (1950.0, -4790.0, 200.0, "Z286"), (1450.0, -5210.0, 40.0, "Z205"),
                                 (1530.0, -5070.0, 210.0, "Z274-30")):
            add_stvo_sign_safe(scene, x, z, yw, rects=rects, code=code)
        hedges = [
            ([(1814.0, -5104.0), (1826.0, -5098.0)], 1.15, 81, "privet_trimmed"),
            ([(1850.0, -5230.0), (1862.0, -5224.0)], 1.10, 82, "privet_trimmed"),
            ([(1560.0, -5128.0), (1572.0, -5122.0)], 1.15, 83, "privet_trimmed"),
            ([(1630.0, -5120.0), (1642.0, -5114.0)], 1.15, 84, "privet_trimmed"),
            ([(1910.0, -4940.0), (1940.0, -4932.0)], 1.45, 85, "wild_shrub_slope"),
            ([(1980.0, -4840.0), (2008.0, -4832.0)], 1.45, 86, "wild_shrub_slope"),
        ]
        for (hp, hh, sd, stl) in hedges:
            if tri_left() > 900:
                add_hedge_safe(scene, hp, rects, occupied, height=hh, width=0.85, seed=sd,
                               tri_budget=soft_tri_cap, style=stl)
        add_auto_street_lamps(scene, key, rects, occupied, fsb_data, tri_left(), max_lamps_cap=int(BLOCK_TUNE.get(key, {}).get("alamp", 5)))
        if key == "ks068_ne_lfs_west":
            add_lfs_yard_props(scene, occupied, stats, rects, budget_tris=soft_tri_cap - 600)

    # ---- 3. Cycle 3: valley sidewalks + curbside/forecourt parked cars + Doenche edge detail ----
    if role_ != "hero":
        try:
            add_valley_sidewalks(scene, key, rects, occupied, stats,
                                 budget_m=(sw_budget if sw_budget is not None else 260.0))
        except Exception as e:
            print(f"  [sidewalk err] {key}: {e}", flush=True)
        if car_specs:
            try:
                add_parking_cars_for_block(scene, key, rects, occupied, stats, car_specs, limit=int(car_limit))
            except Exception as e:
                print(f"  [parking err] {key}: {e}", flush=True)
            try:
                cur_lim = int(CURBSIDE_LIMITS.get(key, 0))
                if cur_lim > 0:
                    add_curbside_parking_bays(scene, key, rects, occupied, stats, car_specs, limit=cur_lim)
            except Exception as e:
                print(f"  [curbside err] {key}: {e}", flush=True)
        if key in ("ks068_ne_lfs_west", "ks068_ne_doenche_east", "ks068_e_valley_s", "ks068_e_valley_n"):
            try:
                add_doenche_features(scene, key, rects, occupied, stats)
            except Exception as e:
                print(f"  [doenche err] {key}: {e}", flush=True)
        if key == "ks068_ne_doenche_east":
            try:
                add_doenche_east_richness(scene, key, rects, occupied, stats)
            except Exception as e:
                print(f"  [doenche rich err] {key}: {e}", flush=True)
        try:
            add_corridor_furniture(scene, key, rects, occupied, stats, budget_tris=None)
        except Exception as e:
            print(f"  [corridor furn err] {key}: {e}", flush=True)
        if key in ("ks068_nw_brasselsberg_ridge", "ks068_e_valley_s"):
            try:
                add_median_island_fill(scene, key, rects, occupied, stats)
            except Exception as e:
                print(f"  [median err] {key}: {e}", flush=True)

    stats["tris_final"] = scene.mesh.triangle_count()


# ---------------------------------------------------------------------------
# Physics cleanup: prune asphalt-intruding faces, anchor unsupported components
# ---------------------------------------------------------------------------

def _is_rm_mat(name):
    low = name.lower()
    return name.startswith("RM_") or low.startswith("rm_") or "_rm_" in low


def finalize_clean_physics(scene):
    fsb = scene.fsb
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    mesh = scene.mesh

    def wv(i):
        lx, ly, lz = mesh.verts[i]
        return (lx + ax, lz + ay, -ly + az)

    v_asph_cache = {}

    def v_asph(i):
        info = v_asph_cache.get(i)
        if info is None:
            wx, wy, wz = wv(i)
            if -35.0 <= (wy - fsb.hgt_at(wx, wz)) <= 12.0 and fsb.has_asphalt(wx, wz):
                hits = fsb.hits_at(wx, wz)
                ays = [y for m, y, _ in hits if m == 0]
                ry = max(ays) if ays else fsb.hgt_at(wx, wz)
                info = (True, ry)
            else:
                info = (False, 0.0)
            v_asph_cache[i] = info
        return info

    new_faces, new_mats, new_uvs, new_smooth = [], [], [], []
    dropped = 0
    for fi, f in enumerate(mesh.faces):
        mname = mesh.face_mats[fi]
        ml = mname.lower()
        keep = True
        if not _is_rm_mat(mname) and "fs_drivable" not in ml and not ml.startswith("fs_collider"):
            for vi in f:
                has_a, ry = v_asph(vi)
                if not has_a:
                    continue
                _, wy, _ = wv(vi)
                dy = wy - ry
                if any(k in ml for k in ("curb", "kerb", "bordstein", "gutter")) and 0.0 <= dy <= 0.30:
                    continue
                if -0.35 <= dy < 5.20:
                    keep = False
                    break
        if keep:
            new_faces.append(f)
            new_mats.append(mname)
            new_uvs.append(mesh.face_uvs[fi])
            new_smooth.append(mesh.face_smooth[fi])
        else:
            dropped += 1
    mesh.faces = new_faces
    mesh.face_mats = new_mats
    mesh.face_uvs = new_uvs
    mesh.face_smooth = new_smooth
    print(f"  [finalize] {scene.name}: dropped {dropped} road-hit faces (remaining {len(new_faces)})", flush=True)

    verts = mesh.verts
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

    for f in mesh.faces:
        a = f[0]
        for b_ in f[1:]:
            union(a, b_)
    inv = 1.0 / 0.15
    bins = {}
    for i in range(nv):
        p = verts[i]
        key = (int(round(p[0] * inv)), int(round(p[1] * inv)), int(round(p[2] * inv)))
        prev = bins.get(key)
        if prev is None:
            bins[key] = i
        else:
            union(i, prev)
    comp_v = {}
    for i in range(nv):
        comp_v.setdefault(find(i), []).append(i)
    v_mat = {}
    for fi, f in enumerate(mesh.faces):
        mn = mesh.face_mats[fi]
        for vi in f:
            v_mat.setdefault(vi, mn)

    summaries = {}
    for r, vids in comp_v.items():
        if len(vids) < 3:
            continue
        wp = [wv(i) for i in vids]
        xs = [p[0] for p in wp]; ys = [p[1] for p in wp]; zs = [p[2] for p in wp]
        lo_x, hi_x = min(xs), max(xs)
        lo_y, hi_y = min(ys), max(ys)
        lo_z, hi_z = min(zs), max(zs)
        span_xz = max(hi_x - lo_x, hi_z - lo_z)
        comp_h = hi_y - lo_y
        mats = set(v_mat.get(i, "") for i in vids[::max(1, len(vids) // 12)])
        mstr = " ".join(mats).lower()
        y_th = lo_y + max(0.05, min(0.5, comp_h * 0.1))
        bot = [p for p in wp if p[1] <= y_th] or wp
        step = max(1, len(bot) // 12)
        sub = bot[::step]
        sx = [p[0] for p in sub] + [lo_x, hi_x, lo_x, hi_x, 0.5 * (lo_x + hi_x)]
        sz = [p[2] for p in sub] + [lo_z, lo_z, hi_z, hi_z, 0.5 * (lo_z + hi_z)]
        gvals = [float(fsb.surface_y(xq, zq, mode="max_ground")) for xq, zq in zip(sx, sz)]
        fsb_min = min(gvals)
        if span_xz <= 8.0:
            gap = lo_y - fsb_min
        else:
            sub2 = bot[::max(1, len(bot) // 40)]
            gaps = [p[1] - float(fsb.surface_y(p[0], p[2], mode="max_ground")) for p in sub2]
            gaps.sort()
            gap = gaps[max(0, int(len(gaps) * 0.10) - 1)] if gaps else (lo_y - fsb_min)
        summaries[r] = {
            "lo_x": lo_x, "hi_x": hi_x, "lo_z": lo_z, "hi_z": hi_z,
            "lo_y": lo_y, "hi_y": hi_y, "nv": len(vids), "span_xz": span_xz,
            "comp_h": comp_h, "gap": gap, "mstr": mstr, "mats": mats,
            "gmin": fsb_min, "lo_idx": min(vids, key=lambda i: verts[i][2]),
        }

    supported = set(r for r, cs in summaries.items() if cs["gap"] <= 0.30 and cs["nv"] >= 8)
    for _hop in range(4):
        added = 0
        sup_list = [r for r in supported if r in summaries]
        for r, cs in summaries.items():
            if r in supported:
                continue
            lo_x, hi_x, lo_z, hi_z = cs["lo_x"], cs["hi_x"], cs["lo_z"], cs["hi_z"]
            cx_c = 0.5 * (lo_x + hi_x)
            cz_c = 0.5 * (lo_z + hi_z)
            bottom_y, top_y = cs["lo_y"], cs["hi_y"]
            for sr in sup_list:
                st = summaries[sr]
                pad_xz = 1.85 if st["comp_h"] >= 2.0 else 1.25
                ox = min(hi_x + pad_xz, st["hi_x"]) - max(lo_x - pad_xz, st["lo_x"])
                oz = min(hi_z + pad_xz, st["hi_z"]) - max(lo_z - pad_xz, st["lo_z"])
                if ox <= 0 or oz <= 0:
                    continue
                if st["lo_y"] <= top_y + 1.25 and st["hi_y"] >= bottom_y - 1.50:
                    supported.add(r); added += 1; break
                if st["lo_x"] <= cx_c <= st["hi_x"] and st["lo_z"] <= cz_c <= st["hi_z"] and bottom_y <= st["hi_y"] + 2.5:
                    supported.add(r); added += 1; break
        if added == 0:
            break

    anchored = 0
    for r, cs in summaries.items():
        if cs["gap"] <= 0.05 or r in supported:
            continue
        mstr = cs["mstr"]
        if any(k in mstr for k in ("catenary", "wire", "cable", "hoist")) or "RM_AnchorHidden" in cs["mats"]:
            continue
        if any(k in mstr for k in ("botanicalleaf", "foliage", "leafmask")) and cs["gap"] <= 2.4 and cs["comp_h"] <= 2.4 and cs["span_xz"] <= 3.5:
            continue
        if cs["span_xz"] > 8.0:
            continue
        lo_idx = cs["lo_idx"]
        lo_local = verts[lo_idx]
        wx0, wy0, wz0 = wv(lo_idx)
        ax_x, ax_z = wx0, wz0
        if is_asphalt(fsb, ax_x, ax_z):
            vids = comp_v[r]
            cx_w = sum(wv(i)[0] for i in vids) / len(vids)
            cz_w = sum(wv(i)[2] for i in vids) / len(vids)
            for fac_k in (0.25, 0.5, 0.75, 1.0, 1.4, 1.9):
                tx = wx0 + (cx_w - wx0) * fac_k
                tz = wz0 + (cz_w - wz0) * fac_k
                if not is_asphalt(fsb, tx, tz):
                    ax_x, ax_z = tx, tz
                    break
        gmin_a = min(cs["gmin"], float(fsb.surface_y(ax_x, ax_z, mode="max_ground")))
        y_bot = gmin_a - 0.45
        w_ = 0.06
        a_b0 = scene.to_local(ax_x - w_, y_bot, ax_z)
        a_b1 = scene.to_local(ax_x + w_, y_bot, ax_z)
        idxs = [mesh.add_vert(*a_b0), mesh.add_vert(*a_b1), mesh.add_vert(*lo_local), mesh.add_vert(*lo_local)]
        mesh.add_face(idxs, "RM_AnchorHidden", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        anchored += 1
    print(f"  [finalize] {scene.name}: anchored {anchored} unsupported floating components", flush=True)


# ---------------------------------------------------------------------------
# Export
# ---------------------------------------------------------------------------

def export_scene(scene, out_glb, max_mib=2.16):
    for bld in scene.building_records:
        bld.flush_faces()
    if bpy.app.background:
        bpy.ops.wm.read_factory_settings(use_empty=True)
    obj = scene.mesh.to_blender_object(scene.name, scene.mat_bank)
    tris_est = scene.mesh.triangle_count()
    print(f"  [build] {scene.name}: {len(scene.mesh.verts)} verts, {len(scene.mesh.faces)} polys, {tris_est} tris", flush=True)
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
    ladder = ((80, 448), (78, 448), (72, 384), (66, 384), (60, 320), (54, 320), (48, 256), (44, 224), (40, 192), (36, 192))
    for li, (jq, max_op) in enumerate(ladder):
        try:
            o, f = fsu.compact_and_validate_glb(
                raw_glb, out_glb, max_mb=max_mib,
                max_opaque_side=max_op, max_alpha_side=512, jpeg_quality=jq,
            )
            last_err = None
            size_m = f / 1048576.0
            # Cycle 6 soft target: keep every sub-block <= 2.15 MiB when detail is added
            if size_m > 2.128 and li < len(ladder) - 1:
                print(f"  [build] {os.path.basename(out_glb)} at {size_m:.3f} MiB > 2.128 soft cap -> next rung", flush=True)
                continue
            print(f"  [build] compacted {os.path.basename(out_glb)}: {size_m:.3f} MiB (jq={jq}, side={max_op})", flush=True)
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

def assign_block(cx, cz):
    if cx < 1250.0:
        if cz < -5120.0:
            if cx < 906.0:
                return "ks068_sw_hub_augustinum"
            return "ks068_sw_luisenhaus_n" if cz < -5400.0 else "ks068_sw_luisenhaus_s"
        if cz < -4800.0:
            return "ks068_nw_brasselsberg_ridge"
        return "ks068_nw_village_west" if cx < 850.0 else "ks068_nw_village_east"
    if cz < -5260.0:
        if cx < 1600.0:
            return "ks068_ce_stiftsheim_w" if cx < 1415.0 else "ks068_ce_stiftsheim_e"
        return "ks068_e_valley_n" if cz < -5460.0 else "ks068_e_valley_s"
    return "ks068_ne_lfs_west" if cx < 1930.0 else "ks068_ne_doenche_east"


BLOCK_TUNE = {
    "ks068_sw_hub_augustinum": dict(cap=25200, sw=260.0, relief=1, lean=0, cars=9, alamp=4),
    "ks068_sw_luisenhaus_n": dict(cap=22000, sw=205.0, relief=2, lean=0, cars=6, alamp=4),
    "ks068_sw_luisenhaus_s": dict(cap=20000, sw=270.0, relief=2, lean=0, cars=6, alamp=6),
    "ks068_nw_brasselsberg_ridge": dict(cap=26000, sw=275.0, relief=2, lean=0, cars=7, alamp=4),
    "ks068_nw_village_west": dict(cap=19500, sw=215.0, relief=1, lean=0, cars=7, alamp=3),
    "ks068_nw_village_east": dict(cap=25700, sw=340.0, relief=2, lean=0, cars=7, alamp=6),
    "ks068_ce_stiftsheim_w": dict(cap=24000, sw=220.0, relief=2, lean=0, cars=6, alamp=4),
    "ks068_ce_stiftsheim_e": dict(cap=25000, sw=260.0, relief=2, lean=0, cars=6, alamp=5),
    "ks068_e_valley_n": dict(cap=20500, sw=190.0, relief=2, lean=0, cars=7, alamp=3),
    "ks068_e_valley_s": dict(cap=25700, sw=295.0, relief=2, lean=0, cars=6, alamp=6),
    "ks068_ne_lfs_west": dict(cap=26500, sw=175.0, relief=2, lean=0, cars=8, alamp=4),
    "ks068_ne_doenche_east": dict(cap=24000, sw=300.0, relief=2, lean=0, cars=12, alamp=5),
}

CAR_PALETTES = [
    ("sedan", "CarSilverLiteDE"), ("wagon", "CarBlueLiteDE"), ("sedan", "CarWhiteLiteDE"),
    ("van", "CarGraphiteLiteDE"), ("sedan", "CarRedLiteDE"), ("wagon", "CarSilverLiteDE"),
    ("sedan", "CarGraphiteLiteDE"), ("wagon", "CarWhiteLiteDE"),
]

CURATED_SHOPS = {
    "way/166622239": ("KIOSK DRUSELTAL", "red", 3.10),
    "way/193927931": ("BISTRO DRUSELTAL", "red", 3.15),
    "way/193927933": ("BACKEREI HAUPT", "green", 3.15),
    "way/319295419": ("APOTHEKE DRUSELTAL", "blue", 3.15),
    "way/363529837": ("BLUMEN LINDENHOF", "green", 3.15),
    "way/319295409": ("CAFE ELGERSHAEUSER", "red", 3.10),
    "way/363529830": ("PRAXIS DRUSELTAL", "blue", 3.10),
    "Building_DEHE06180000K3hz": ("FRISEUR AM ROSENTAL", "red", 3.05),
    "Building_DEHE06180000K3iL": ("KLEINMARKT ROSENTAL", "green", 3.05),
    "way/193854326": ("TORANTIQUARIAT", "dark", 3.05),
    "way/230271856": ("SCHNEIDEREI SCHADT", "dark", 3.05),
    "way/1222509086": ("CAFE BRASSELSBERG", "red", 3.05),
    "way/184499807": ("BACKEREI BRASSELSBERG", "green", 3.10),
    "way/184499789": ("GASTHAUS BLUETENWEG", "red", 3.10),
    "way/184499776": ("BLUMEN BRASSELSBERG", "blue", 3.05),
    "way/234578740": ("FRISEUR NORD", "red", 3.05),
    "way/230271854": ("FLORISTIK BRASSELSBERG", "green", 3.05),
    "way/234584123": ("GASHAUS BRASSELSBERG", "red", 3.10),
    "way/234584129": ("BUCHHANDLUNG VILLA", "blue", 3.05),
    "way/230271862": ("PRAXIS NORDSHAEUSER", "dark", 3.05),
    "way/369248654": ("GRILLSTUBEN STIFTSHEIM", "red", 3.10),
    "way/369249198": ("KLEINMARKT KAULENBERG", "green", 3.10),
    "way/369249199": ("BISTRO KUHBERG", "blue", 3.05),
    "way/369248644": ("TAGESPFLEGE KUHBERG", "dark", 3.05),
    "way/369248657": ("MALERBETRIEB KAULENBERG", "red", 3.05),
    "way/369248642": ("BACKEREI FIRNSBACH", "green", 3.05),
    "way/369252082": ("CAFE DOENCHE", "red", 3.05),
    "way/369252083": ("WILDKRAEUTERLADEN", "green", 3.05),
    "way/369252079": ("BLUMEN DOENCHEWEG", "blue", 3.05),
    "way/369252088": ("PRAXIS DOENCHEWEG", "dark", 3.05),
    "way/369247843": ("GALERIE KUHBERG", "red", 3.05),
    "way/369249665": ("BIOLADEN AHRENSBERG", "green", 3.05),
    "way/171883505": ("FORSTHAUS DOENCHE", "green", 3.05),
    "way/193602464": ("KULTURSCHEUNE ROSENTAL", "dark", 3.05),
    # --- Cycle 4: arterial-scale Druseltal / Konrad-Adenauer / Brasselsberg / Doenche retail podiums ---
    "way/305742841": ("SPARKASSE DRUSELTAL", "blue", 3.25),
    "way/193601372": ("GALERIE DRUSELTAL", "red", 3.15),
    "way/193601379": ("RESTAURANT KAULENBERG", "dark", 3.20),
    "way/319295417": ("ZAHNAERZTE KONRAD", "blue", 3.15),
    "way/319295424": ("PFLEGE AM DRUSELTAL", "green", 3.20),
    "way/184499804": ("WEINLADEN BRASSELSBERG", "red", 3.15),
    "way/193927938": ("BISTRO KONRAD", "red", 3.15),
    "way/160462964": ("BANK BRASSELSBERG", "blue", 3.20),
    "way/193927941": ("HAUSMEISTER ROSENTAL", "dark", 3.10),
    "way/1217177844": ("BIO MARKT KAULENBERG", "green", 3.20),
    "way/369279087": ("CAFE DRUSELTAL", "red", 3.10),
    "way/193855846": ("SPORT UND FREIZEIT", "blue", 3.20),
    "way/193601382": ("FRISEUR KAULENBERG", "red", 3.10),
    "way/184499770": ("GASTHAUS KONRAD", "red", 3.15),
    "way/193856273": ("BUCHHANDLUNG DRUSELTAL", "dark", 3.15),
    "way/193927939": ("APOTHEKE AM PARK", "red", 3.15),
    "way/193927947": ("PRAXIS ELGERSHAEUSER", "green", 3.10),
    "way/193927944": ("BISTRO ELGERSHAEUSER", "dark", 3.10),
    "way/193927930": ("KLEINMARKT AM PARK", "green", 3.10),
    "way/369248650": ("METZGEREI KUHBERG", "red", 3.10),
    "way/369248649": ("PRAXIS KUHBERG", "blue", 3.10),
    "way/369248643": ("CAFE STIFTSBLICK", "red", 3.10),
    "way/193600602": ("FLORISTIK KUHBERG", "green", 3.10),
    "way/369249201": ("ATELIER FRISEUR KUHBERG", "dark", 3.10),
    "way/369252091": ("BIOHOF LADEN DOENCHE", "green", 3.10),
    "way/184499782": ("GASTHAUS ZUR LINDE", "red", 3.15),
    "way/234578755": ("BACKEREI NORD", "green", 3.10),
    "way/192461296": ("PENSION WILHELMSHOEHER TOR", "dark", 3.10),
    "way/192461301": ("CAFE GARTENWIRTSCHAFT", "green", 3.10),
    "way/192459376": ("KLEINGALERIE SCHEIN", "blue", 3.10),
    "way/369252076": ("KLEINMARKT WIESENTAL", "green", 3.10),
    "way/1105711466": ("PRAXIS AM WIESENTAL", "blue", 3.10),
    "way/349148913": ("BISTRO WIESENTAL", "red", 3.10),
}


def main():
    global OSM_STREETS, OSM_PARKING, OSM_ROAD_PTS, SHOP_SPECS
    t0 = time.time()
    gt = kbk.load_sector_gt(SECTOR_ID)
    buildings = gt["buildings"]
    by_id = {str(b.get("id")): b for b in buildings}
    fsb_data = json.load(open(os.path.join(BUILD_DIR, "fsb_sector.json"), "r", encoding="utf-8"))
    osm = gt.get("osm", {}) or {}
    OSM_STREETS = list(osm.get("streets", []) or [])
    OSM_PARKING = [a for a in (osm.get("amenities", []) or []) if a.get("amenity") in ("parking", "parking_space")]
    OSM_ROAD_PTS = build_osm_road_points()
    SHOP_SPECS = dict(CURATED_SHOPS)
    print(f"[KS-068] osm streets={len(OSM_STREETS)} parking={len(OSM_PARKING)} road_pts={len(OSM_ROAD_PTS)} shops={len(SHOP_SPECS)}", flush=True)

    assigned = {k: [] for k in BLOCK_ORDER}
    skipped_small = 0
    for b in buildings:
        bid = str(b.get("id", ""))
        if bid == "Building_DEHE06180000K3oI":
            continue
        btype = str(b.get("building_type") or "").lower()
        area = float(b.get("area_m2") or 0.0)
        if area < 25.0:
            skipped_small += 1
            continue
        if bid not in HERO_IDS and btype in ("garage", "garages", "carport", "hut", "service", "shed"):
            if area < 60.0:
                skipped_small += 1
                continue
        cx, cz = float(b["cx"]), float(b["cz"])
        key = assign_block(cx, cz)
        assigned[key].append(b)
    print(f"[KS-068] buildings total={len(buildings)} used={sum(len(v) for v in assigned.values())} small_skipped={skipped_small}", flush=True)

    placed_trees_global = seed_cross_sector_trees()
    print(f"[KS-068] seeded {len(placed_trees_global)} cross-sector trees near bbox", flush=True)

    specs = []
    summary = {}
    for bi, key in enumerate(BLOCK_ORDER):
        cfg = BLOCKS[key]
        tune = BLOCK_TUNE.get(key, dict(cap=24500, sw=155.0, relief=1, cars=4))
        tb = time.time()
        scene = MapScene(name=key, tiles=ALL_TILES, anchor_xz=cfg["anchor"], radius=1050.0)
        register_extra_mats(scene)
        RELIEF_CFG["level"] = int(tune["relief"])
        RELIEF_CFG["lean"] = int(tune.get("lean", 0))
        RELIEF_CFG["limit"] = int(tune["cap"]) - 4800
        rects = cfg["rects"]
        stats = {"built": 0, "skipped": 0, "heroes": 0, "windows": 0, "trees": 0, "errors": [], "props": 0}
        occupied = []

        # Bespoke heroes
        if key == "ks068_sw_hub_augustinum":
            add_sw_heroes(scene, by_id, stats, occupied)
            add_tram_hub(scene, fsb_data, rects, occupied, stats)
        elif key == "ks068_sw_luisenhaus_n":
            add_sw_luis_heroes(scene, by_id, stats, occupied)
        elif key == "ks068_nw_brasselsberg_ridge":
            add_nw_bnb_hero(scene, by_id, stats, occupied)
        elif key == "ks068_nw_village_west":
            add_nw_villas(scene, by_id, stats, occupied)
        elif key == "ks068_ce_stiftsheim_w":
            add_ce_stiftsheim_heroes(scene, by_id, stats, occupied)
        elif key == "ks068_e_valley_n":
            add_e_south_heroes(scene, by_id, stats, occupied, subset=("biohotel", "kulturhaus"))
        elif key == "ks068_e_valley_s":
            add_e_south_heroes(scene, by_id, stats, occupied, subset=("kurhessische",))
        elif key == "ks068_ne_lfs_west":
            add_lfs_west_heroes(scene, by_id, stats, occupied)
            add_lfs_north_heroes(scene, by_id, stats, occupied, include_freiland=False)
        elif key == "ks068_ne_doenche_east":
            add_freilandlabor_hero(scene, by_id, stats, occupied)

        # Generic building stock (heroes excluded)
        blds = assigned[key]
        for idx, b in enumerate(blds):
            if str(b.get("id", "")) in HERO_IDS:
                continue
            build_generic_building(scene, b, idx, key, rects, stats, occupied)

        # Street furniture, hedges, cycle-3 sidewalks/shops/cars/Doenche/LFS props
        stats["tris_before_details"] = scene.mesh.triangle_count()
        n_cars = int(tune["cars"])
        car_specs = [CAR_PALETTES[(i + bi) % len(CAR_PALETTES)] for i in range(12)]
        add_block_details(scene, key, rects, occupied, stats, fsb_data,
                          soft_tri_cap=int(tune["cap"]), sw_budget=float(tune["sw"]),
                          car_specs=car_specs, car_limit=n_cars, role_="details")
        stats["tris_before_trees"] = scene.mesh.triangle_count()

        # Native woodland trees (0 GLB tris; global >= 7.25m spacing)
        add_woodland_trees(scene, key, rects, occupied, stats, placed_trees_global,
                           cfg["trees_target"], seed=6800 + bi * 37)

        finalize_clean_physics(scene)
        stats["tris"] = scene.mesh.triangle_count()
        stats["tris_pre_decimate"] = stats["tris"]

        glb_path = os.path.join(LANDMARK_OUT, f"{key}.glb")
        manifest_path = os.path.join(EXPORTS_DIR, f"{key}_manifest.json")
        ok, rep = export_scene(scene, glb_path, max_mib=2.16)
        size_mib = rep.get("size_mib", os.path.getsize(glb_path) / (1024 * 1024))
        scene.radius = 740.0
        print(f"[{key}] ok={ok} size={size_mib:.2f} MiB built={stats['built']}/{len(blds)} heroes={stats['heroes']} "
              f"trees={len(rep.get('tree_instances', []))} tris={stats['tris']} sw={stats.get('sidewalk_m',0)}m "
              f"cars={stats.get('cars',0)} skipped={stats['skipped']} errs={stats['errors'][:3]} ({time.time()-tb:.1f}s)", flush=True)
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
            "sidewalk_m": stats.get("sidewalk_m", 0), "cars": stats.get("cars", 0),
            "errors": stats["errors"][:5],
        }

    sup = list(gt["sector"].get("existing_landmark_ids") or ["kassel_brasselsberg_druseltal"])
    reg = kbk.register_sector_scenes(SECTOR_ID, specs, supersedes=sup)
    print(f"[REGISTER] keys={list(reg.keys())} n={reg.get('num_entries', reg.get('entries', '?'))}", flush=True)
    # Remove retired GLBs no longer referenced
    for old_name in RETIRED_GLBS:
        if old_name in {os.path.basename(s["glb"]) for s in specs}:
            continue
        old_p = os.path.join(LANDMARK_OUT, old_name)
        if os.path.exists(old_p):
            try:
                os.remove(old_p)
                print(f"[CLEANUP] removed retired GLB {old_name}", flush=True)
            except OSError:
                pass
    with open(os.path.join(BUILD_DIR, "build_summary.json"), "w", encoding="utf-8") as f:
        json.dump({
            "sector_id": SECTOR_ID,
            "blocks": summary,
            "register": {k: v for k, v in reg.items() if k != "entries"},
            "elapsed_s": round(time.time() - t0, 1),
        }, f, indent=2)


if __name__ == "__main__":
    main()
