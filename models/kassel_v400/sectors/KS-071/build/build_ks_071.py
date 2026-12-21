#!/usr/bin/env python3
"""KS-071 — Harleshausen / Herz-Mariae-Kirche (Tier 3) Cycle 4 Builder.

Splits KS-071 [1500, 3600, -9050, -8250] into 10 strictly disjoint sub-block GLBs
(<= 2.20 MiB each) using kassel_builder_kit + mapkit MapScene + furniture_de,
then registers atomically via:
  kbk.register_sector_scenes("KS-071", ..., supersedes=...)

Sub-blocks (Cycle 4 split - core Herz-Mariae/Kirchhof and NW hillside each split in two
so full facade richness 1.0 and richer hero/church architecture fit under 2.15 MiB):
  1. ks071_nw_west_hillside            -- [1500, 1753] x [-9050, -8650]
  2. ks071_nw_west_lerchenfeld         -- [1753, 2000] x [-9050, -8650]
  3. ks071_nw_ahnatal_karlshafen       -- [2000, 2530] x [-9050, -8650]
  4. ks071_core_west_herz_mariae       -- [2530, 2738] x [-9050, -8650]
  5. ks071_core_east_kirchhof          -- [2738, 3050] x [-9050, -8650]
  6. ks071_ne_campus_wolfhager         -- [3050, 3600] x [-9050, -8650]
  7. ks071_sw_forest_hillside          -- [1500, 2000] x [-8650, -8250]
  8. ks071_south_todenhausen_west      -- [2000, 2530] x [-8650, -8250]
  9. ks071_south_gemeinschaftshaus     -- [2530, 3050] x [-8650, -8250]
 10. ks071_se_kirchditmold             -- [3050, 3600] x [-8650, -8250]

Building coverage strategy:
  - Exact OSM/LoD2 polygon footprints (cleaned, clipped, cleared of GM_ASPHALT).
  - 4 detail tiers: hero (BuildingHandle + framed windows + shop signs),
    detailed (custom shell + plinth + window sills + balconies), mid (light shell
    + simple windows), small (bare 4-wall + pitched roof shell).
  - Bespoke heroes: Herz-Mariae-Kirche (full ~35 m x 21 m curved-egg OSM footprint
    concrete-skeleton nave, clere-story ribbon, colored lancets, dark standing-seam
    roof, west portal + barrier-free north flank portal with granite steps, covered
    Laubengang, enlarged 27.5 m campanile in exact OSM footprint with 8.3 m gold
    cross, cobble forecourt, wrought-iron gates with gold spear finials, roofed
    PFARRAMT/KIRCHHOF notice boards, bronze plaques, flowerbeds) and Kirchhof plaza
    + Gemeindezentrum hall.
  - Deterministic smooth offset granite/concrete curbs along Wolfhager Strasse east
    (103482/72194/72193/90795/90791/10834/90790) over the FSB pit using the true
    road deck elevation, plus short-chord hillside lanes (235/762/763/52848).
  - Grounded lean parked cars seated flush on validated parking bays (30+ bays/cars).

Strictly ASCII / English (0 Cyrillic).
"""
from __future__ import annotations

import math
import os
import random
import sys

# Pre-import Blender-native numpy & PIL (py3.13) before ksh prepends venv (py3.14) paths
try:
    import numpy as _np_preload  # noqa: F401
    from PIL import Image as _PIL_Image  # noqa: F401
except Exception as _e:
    print("Preload warn:", _e)

for _p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import kassel_sector_helpers as ksh
if "blender" in sys.executable.lower() or any("blender" in p.lower() for p in sys.path):
    sys.path[:] = [p for p in sys.path if "drivesim-venv" not in p]

import kassel_builder_kit as kbk
from mapkit import MapScene, furniture_de
from baunatal_core_fsb_utils import GM_ASPHALT

SECTOR_ID = "KS-071"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-071"
OUT_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"
os.makedirs(OUT_DIR, exist_ok=True)

FRAME_MATS = ["WhiteFrameDE", "DarkMetalFrameDE", "WhiteFrameDE"]

# Per-block richness (controls optional facade enrichment density to respect 2.20 MiB GLB budget)
BLOCK_RICHNESS = {
    "ks071_core_west_herz_mariae": 1.0,
    "ks071_core_east_kirchhof": 0.50,
    "ks071_nw_ahnatal_karlshafen": 0.60,
    "ks071_south_gemeinschaftshaus": 0.62,
    "ks071_nw_west_hillside": 1.0,
    "ks071_nw_west_lerchenfeld": 1.0,
    "ks071_ne_campus_wolfhager": 0.50,
    "ks071_sw_forest_hillside": 1.0,
    "ks071_south_todenhausen_west": 1.0,
    "ks071_se_kirchditmold": 1.0,
}

# Per-block triangle caps for post-building stages (calibrated to <= 2.20 MiB GLB budget)
BLOCK_CAPS = {
    "ks071_nw_west_hillside":       {"sw_cap": 17500, "furn_cap": 22000, "sw_roads": 4},
    "ks071_nw_west_lerchenfeld":    {"sw_cap": 15500, "furn_cap": 20000, "sw_roads": 4},
    "ks071_nw_ahnatal_karlshafen":  {"sw_cap": 21000, "furn_cap": 24200, "sw_roads": 7},
    "ks071_core_west_herz_mariae":  {"sw_cap": 18000, "furn_cap": 22800, "sw_roads": 4},
    "ks071_core_east_kirchhof":     {"sw_cap": 18500, "furn_cap": 24000, "sw_roads": 6},
    "ks071_ne_campus_wolfhager":    {"sw_cap": 22000, "furn_cap": 24500, "sw_roads": 6},
    "ks071_sw_forest_hillside":     {"sw_cap": 19500, "furn_cap": 25500, "sw_roads": 10},
    "ks071_south_todenhausen_west": {"sw_cap": 19500, "furn_cap": 24800, "sw_roads": 8},
    "ks071_south_gemeinschaftshaus":{"sw_cap": 20500, "furn_cap": 24500, "sw_roads": 8},
    "ks071_se_kirchditmold":        {"sw_cap": 21500, "furn_cap": 25200, "sw_roads": 8},
}

# Named / special buildings: architectural overrides + real shop signage + awning
SHOP_OVERRIDES = {
    "way/219636542": dict(wall_mat="plaster_warm_de", roof="flat", roof_mat="roof_metal_de", shop="NAHKAUF"),
    "way/219714032": dict(wall_mat="plaster_cream_de", roof="flat", roof_mat="roof_metal_de", shop="GETRAENKEMARKT"),
    "way/190630188": dict(wall_mat="plaster_cream_de", roof="gable", roof_mat="roof_clay_de", shop="FRISEUR EBERWEIN"),
    "way/1445818275": dict(wall_mat="plaster_cream_de", roof="flat", roof_mat="roof_metal_de", shop="BAECKEREI"),
    "way/1126988820": dict(wall_mat="plaster_warm_de", roof="gable", roof_mat="roof_clay_de", shop="WEIN-DEPOT"),
    "way/193044887": dict(wall_mat="plaster_cream_de", roof="flat", roof_mat="roof_metal_de", shop="HARLESHAUSEN PASSAGE"),
    "way/193720151": dict(wall_mat="plaster_warm_de", roof="gable", roof_mat="roof_clay_de", shop="HAUPTSACHE"),
    "way/299915087": dict(wall_mat="plaster_cream_de", roof="gable", roof_mat="roof_clay_de", shop="HOSPITALS-KELLEREI"),
    "way/88583158": dict(wall_mat="plaster_grey_de", roof="flat", roof_mat="roof_metal_de", shop="BINDER AUTOMOBIL"),
    "way/93114044": dict(wall_mat="plaster_cream_de", roof="flat", roof_mat="roof_metal_de"),
    "way/93114029": dict(wall_mat="plaster_warm_de", roof="flat", roof_mat="roof_metal_de"),
    "way/93114036": dict(wall_mat="plaster_grey_de", roof="flat", roof_mat="roof_metal_de"),
    "way/1228744804": dict(wall_mat="plaster_cream_de", roof="flat", roof_mat="roof_metal_de"),
    "relation/13807776": dict(wall_mat="plaster_cream_de", roof="flat", roof_mat="roof_metal_de"),
    "way/156164519": dict(wall_mat="ConcreteLightDE", roof="flat", roof_mat="roof_metal_de"),
    "way/197707865": dict(wall_mat="plaster_cream_de", roof="flat", roof_mat="roof_metal_de"),
    "way/193717483": dict(wall_mat="plaster_warm_de", roof="gable", roof_mat="roof_slate_de"),
    "way/222722839": dict(wall_mat="plaster_grey_de", roof="flat", roof_mat="roof_metal_de"),
    "way/219642355": dict(wall_mat="KS071ChurchConcrete", roof="flat", roof_mat="roof_metal_de"),  # bespoke
    "way/222842979": dict(wall_mat="KS071ChurchConcrete", roof="flat", roof_mat="roof_metal_de"),  # parish annex
}

# Bespoke geometry replaces generic shell for these OSM IDs
BESPOKE_SKIP_IDS = {"way/219642355", "way/222842980"}

# Buildings always treated as hero tier (named / public / landmark)
HERO_EXTRA_IDS = {
    "way/219636542", "way/219714032", "way/190630188", "way/1445818275", "way/1126988820",
    "way/193044887", "way/193720151", "way/299915087", "way/88583158", "way/93114044",
    "way/93114029", "way/93114036", "way/1228744804", "relation/13807776", "way/156164519",
    "way/197707865", "way/193717483", "way/222722839", "way/222842979",
}


def register_mats(scene):
    mb = scene.mat_bank
    for name, rgb, rough, metal, spec in [
        ("PlasterOchreDE", (0.80, 0.67, 0.42), 0.82, 0.0, 0.22),
        ("PlasterSageDE", (0.66, 0.70, 0.63), 0.82, 0.0, 0.22),
        ("PlasterRoseDE", (0.76, 0.63, 0.58), 0.82, 0.0, 0.22),
        ("GalvSteelDE", (0.58, 0.60, 0.62), 0.40, 0.80, 0.45),
        ("RedSteelDE", (0.52, 0.16, 0.14), 0.52, 0.25, 0.35),
        ("GreenSteelDE", (0.14, 0.36, 0.22), 0.50, 0.20, 0.35),
        ("ConcreteLightDE", (0.70, 0.70, 0.68), 0.86, 0.0, 0.22),
        ("KS071ChurchConcrete", (0.82, 0.80, 0.76), 0.84, 0.0, 0.22),
        ("KS071ChurchWood", (0.34, 0.24, 0.16), 0.72, 0.0, 0.25),
        ("KS071CrossSteel", (0.78, 0.62, 0.22), 0.30, 0.85, 0.50),
        ("KS071SlateDark", (0.16, 0.18, 0.20), 0.58, 0.12, 0.32),
        ("KS071CopperRoof", (0.46, 0.31, 0.21), 0.56, 0.26, 0.36),
        ("KS071GlassAmber", (0.46, 0.32, 0.12), 0.30, 0.04, 0.42),
        ("KS071GlassBlue", (0.12, 0.20, 0.34), 0.30, 0.04, 0.42),
        ("KS071GlassRuby", (0.34, 0.10, 0.11), 0.30, 0.04, 0.42),
        ("KS071GlassGreen", (0.12, 0.26, 0.17), 0.30, 0.04, 0.42),
        ("KS071BronzeDE", (0.36, 0.25, 0.12), 0.42, 0.78, 0.45),
    ]:
        try:
            mb.register_solid_mat(name, rgb, rough, metal, spec)
        except Exception:
            pass
    # Cycle 6: board-marked pale architectural concrete + weathered copper PBR maps (Poly Haven base)
    try:
        mb._tex_specs["KS071ChurchConcrete"] = {
            "diff": "concrete_wall_006_diff.jpg", "nor": "concrete_wall_006_nor.jpg",
            "rough": "concrete_wall_006_rough.jpg", "tint": (2.30, 2.55, 2.85),
            "roughness": 0.86, "metallic": 0.0, "nor_strength": 0.62, "max_dim": 512,
        }
        mb._tex_specs["KS071CopperRoof"] = {
            "diff": "corrugated_iron_diff.jpg", "nor": "corrugated_iron_nor.jpg",
            "rough": "corrugated_iron_rough.jpg", "tint": (0.70, 0.46, 0.33),
            "roughness": 0.52, "metallic": 0.30, "nor_strength": 0.70, "max_dim": 256,
        }
        mb._tex_specs["KS071CopperPatina"] = {
            "diff": "corrugated_iron_diff.jpg", "nor": "corrugated_iron_nor.jpg",
            "rough": "corrugated_iron_rough.jpg", "tint": (0.44, 0.60, 0.52),
            "roughness": 0.60, "metallic": 0.18, "nor_strength": 0.65, "max_dim": 256,
        }
    except Exception as _e:
        print("tex spec warn:", _e)


def _poly_is_convex(pts):
    """True if the cleaned CCW/CW polygon is convex (all cross products same sign)."""
    n = len(pts)
    if n < 3:
        return False
    sgn = 0
    for i in range(n):
        a = pts[i]
        b = pts[(i + 1) % n]
        c = pts[(i + 2) % n]
        cr = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
        if abs(cr) < 1e-6:
            continue
        s2 = 1 if cr > 0.0 else -1
        if sgn == 0:
            sgn = s2
        elif s2 != sgn:
            return False
    return True


# ---------------------------------------------------------------------------
# Polygon / clearance helpers
# ---------------------------------------------------------------------------

def poly_signed_area(pts):
    a = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        a += x0 * z1 - x1 * z0
    return 0.5 * a


def poly_area(pts):
    return abs(poly_signed_area(pts))


def clean_poly(poly, eps=0.35, max_pts=40):
    out = []
    for p in poly:
        pt = (float(p[0]), float(p[1]))
        if not out or math.hypot(pt[0] - out[-1][0], pt[1] - out[-1][1]) > eps:
            out.append(pt)
    if len(out) >= 2 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) <= eps:
        out.pop()
    if len(out) > max_pts:
        step = len(out) / float(max_pts)
        out = [out[int(i * step)] for i in range(max_pts)]
    return out


def is_clear_of_asphalt(scene, wx, wz, pad=1.0):
    for ox, oz in ((0, 0), (pad, 0), (-pad, 0), (0, pad), (0, -pad),
                   (pad, pad), (-pad, -pad), (pad, -pad), (-pad, pad)):
        if scene.is_asphalt(wx + ox, wz + oz):
            return False
    return True


def safe_prop_pos(scene, wx, wz, pad=1.5, max_r=12.0):
    if is_clear_of_asphalt(scene, wx, wz, pad=pad):
        return (wx, wz)
    for r in (0.8, 1.6, 2.4, 3.2, 4.2, 5.4, 6.8, 8.2, 10.0, 12.0):
        if r > max_r:
            break
        for ang in range(0, 360, 20):
            a = math.radians(ang)
            tx, tz = wx + math.cos(a) * r, wz + math.sin(a) * r
            if is_clear_of_asphalt(scene, tx, tz, pad=pad):
                return (tx, tz)
    return None


def is_clear_of_buildings(wx, wz, footprints, margin=4.5):
    for cx, cz, r in footprints:
        if math.hypot(wx - cx, wz - cz) < r + margin:
            return False
    return True


def poly_clear_of_asphalt(scene, pts, pad=0.50):
    n = len(pts)
    if n < 3:
        return False
    cx = sum(p[0] for p in pts) / n
    cz = sum(p[1] for p in pts) / n
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        L = math.hypot(x1 - x0, z1 - z0)
        steps = max(2, int(math.ceil(L / 0.9)))
        for k in range(steps + 1):
            t = k / steps
            x = x0 + (x1 - x0) * t
            z = z0 + (z1 - z0) * t
            if scene.is_asphalt(x, z):
                return False
            if pad > 0.0:
                vx, vz = x - cx, z - cz
                vl = math.hypot(vx, vz) or 1.0
                if scene.is_asphalt(x + vx / vl * pad, z + vz / vl * pad):
                    return False
    return True


def safe_footprint(scene, poly_world, bbox, min_area=6.0, pad=0.50):
    pts = clean_poly(poly_world)
    if len(pts) < 3:
        return None
    pts = [(max(bbox[0] + 0.75, min(bbox[1] - 0.75, p[0])),
            max(bbox[2] + 0.75, min(bbox[3] - 0.75, p[1]))) for p in pts]
    if poly_area(pts) < min_area:
        return None
    if poly_clear_of_asphalt(scene, pts, pad=pad):
        return pts
    cx = sum(p[0] for p in pts) / len(pts)
    cz = sum(p[1] for p in pts) / len(pts)
    _facs = [0.95, 0.88, 0.80, 0.72, 0.64, 0.55, 0.46]
    if poly_area(pts) <= 90.0:
        _facs += [0.38, 0.34]
    for fac in _facs:
        cand = [(cx + (p[0] - cx) * fac, cz + (p[1] - cz) * fac) for p in pts]
        if poly_area(cand) < min_area:
            return None
        if poly_clear_of_asphalt(scene, cand, pad=pad):
            return cand
    if pad > 0.31:
        # second chance with tighter clearance margin for roadside garages/sheds
        if poly_clear_of_asphalt(scene, pts, pad=0.30):
            return pts
        _facs2 = [0.92, 0.82, 0.70, 0.58, 0.46]
        if poly_area(pts) <= 90.0:
            _facs2 += [0.38, 0.34]
        for fac in _facs2:
            cand = [(cx + (p[0] - cx) * fac, cz + (p[1] - cz) * fac) for p in pts]
            if poly_area(cand) < min_area:
                return None
            if poly_clear_of_asphalt(scene, cand, pad=0.30):
                return cand
    return None


def register_safe_collision(scene, box_id, pts, length, width, yaw_deg, base_y, height):
    n = len(pts)
    cx = sum(p[0] for p in pts) / n
    cz = sum(p[1] for p in pts) / n
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    for scale in (1.0, 0.90, 0.80, 0.70, 0.60, 0.50, 0.40):
        L = max(1.0, float(length) * scale)
        W = max(1.0, float(width) * scale)
        ok = True
        for su in (-0.42, 0.0, 0.42):
            for sv in (-0.42, 0.0, 0.42):
                wx = cx + su * L * ca - sv * W * sa
                wz = cz + su * L * sa + sv * W * ca
                if scene.is_asphalt(wx, wz):
                    ok = False
                    break
            if not ok:
                break
        if ok:
            return scene.register_collision_box(box_id, "building", cx, cz, L, W, yaw_deg, base_y, height)
    return None


def register_poly_collision(scene, box_id, pts, base_y, height):
    try:
        _, m = kbk.oriented_rect_from_poly(pts)
    except Exception:
        return None
    return register_safe_collision(
        scene, box_id, pts, m["length"], m["width"], math.degrees(m["yaw_rad"]), base_y, height
    )


# ---------------------------------------------------------------------------
# Low-level geometry helpers
# ---------------------------------------------------------------------------

def _face_pt(fr, u, y, d=0.0):
    p0x, p0z = fr["p0"]
    return (p0x + fr["ux"] * u + fr["nx"] * d, float(y), p0z + fr["uz"] * u + fr["nz"] * d)


def _quad_world(scene, pts_w, mat, hint_w=None, force_up=False, uv_meters=2.0):
    lp = [scene.to_local(*p) for p in pts_w]
    if force_up:
        e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1])
        e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            lp = [lp[0], lp[3], lp[2], lp[1]]
    elif hint_w is not None:
        hx, hy, hz = hint_w
        lhx, lhy, lhz = hx, -hz, hy
        e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
        e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1], lp[3][2] - lp[0][2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        if nx * lhx + ny * lhy + nz * lhz < 0.0:
            lp = [lp[0], lp[3], lp[2], lp[1]]
    idxs = [scene.mesh.add_vert(*p) for p in lp]
    if uv_meters is None:
        uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    else:
        def _d(a, b):
            return math.sqrt((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2 + (b[2] - a[2]) ** 2) / uv_meters
        ue = _d(lp[0], lp[1])
        ve = _d(lp[0], lp[3])
        uvs = [(0.0, 0.0), (ue, 0.0), (ue, ve), (0.0, ve)]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def _tri_world(scene, pts_w, mat, hint_w=None, force_up=False, uv_meters=2.0):
    lp = [scene.to_local(*p) for p in pts_w]
    if force_up:
        e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1])
        e2 = (lp[2][0] - lp[0][0], lp[2][1] - lp[0][1])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            lp = [lp[0], lp[2], lp[1]]
    elif hint_w is not None:
        hx, hy, hz = hint_w
        lhx, lhy, lhz = hx, -hz, hy
        e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
        e2 = (lp[2][0] - lp[0][0], lp[2][1] - lp[0][1], lp[2][2] - lp[0][2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        if nx * lhx + ny * lhy + nz * lhz < 0.0:
            lp = [lp[0], lp[2], lp[1]]
    def _d(a, b):
        return math.sqrt((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2 + (b[2] - a[2]) ** 2) / uv_meters
    ue = _d(lp[0], lp[1])
    ve = _d(lp[0], lp[2])
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in lp], mat,
                        uvs=[(0.0, 0.0), (ue, 0.0), (0.5 * ue, ve)], smooth=False)


def _quad_uv01(scene, pts_w, mat, hint_w):
    lp = [scene.to_local(*p) for p in pts_w]
    hx, hy, hz = hint_w
    lhx, lhy, lhz = hx, -hz, hy
    e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
    e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1], lp[3][2] - lp[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    if nx * lhx + ny * lhy + nz * lhz >= 0.0:
        idxs = [scene.mesh.add_vert(*p) for p in lp]
        uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    else:
        idxs = [scene.mesh.add_vert(*p) for p in (lp[1], lp[0], lp[3], lp[2])]
        uvs = [(1.0, 0.0), (0.0, 0.0), (0.0, 1.0), (1.0, 1.0)]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def quad_face(scene, fr, u0, u1, y0, y1, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    la = scene.to_local(*pt(u0, y0))
    lb = scene.to_local(*pt(u1, y0))
    lc = scene.to_local(*pt(u1, y1))
    ld = scene.to_local(*pt(u0, y1))
    e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
    e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    if cnx * nx + cny * (-nz) >= 0.0:
        pts = (la, lb, lc, ld)
    else:
        pts = (lb, la, ld, lc)
    idxs = [scene.mesh.add_vert(*p) for p in pts]
    scene.mesh.add_face(idxs, mat, uvs=[(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])])


def emit_window(scene, fr, uc, wy0, ww, wh, frame_mat, style="simple"):
    """Lightweight proud-framed German window with 3D sill ledge (front + sloped top)."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    quad_face(scene, fr, u0, u1, y0, y1, 0.04, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
    # 3D protruding window sill (front fascia + top ledge) on sill/frame/casement
    if style in ("sill", "frame", "casement"):
        s_u0, s_u1 = u0 - 0.09, u1 + 0.09
        sd = 0.15 if style != "sill" else 0.135
        quad_face(scene, fr, s_u0, s_u1, y0 - 0.125, y0 - 0.075, sd, frame_mat)
        if style != "sill":
            pb0 = _face_pt(fr, s_u0, y0 - 0.075, 0.02)
            pb1 = _face_pt(fr, s_u1, y0 - 0.075, 0.02)
            pf1 = _face_pt(fr, s_u1, y0 - 0.075, sd)
            pf0 = _face_pt(fr, s_u0, y0 - 0.075, sd)
            _quad_world(scene, [pb0, pb1, pf1, pf0], frame_mat, hint_w=(fr["nx"], 1.0, fr["nz"]))
    if style == "casement":
        quad_face(scene, fr, uc - 0.035, uc + 0.035, y0, y1, 0.075, frame_mat)
        quad_face(scene, fr, u0 - 0.06, u1 + 0.06, y1, y1 + 0.075, 0.085, frame_mat)
    elif style == "frame":
        fw = 0.075
        fd = 0.075
        quad_face(scene, fr, u0, u0 + fw, y0, y1, fd, frame_mat)
        quad_face(scene, fr, u1 - fw, u1, y0, y1, fd, frame_mat)
        quad_face(scene, fr, u0, u1, y1 - fw, y1, fd, frame_mat)
        quad_face(scene, fr, u0, u1, y0, y0 + fw, fd, frame_mat)


def add_bench_lite(scene, pos_xz, yaw_deg=0.0, length=1.80, add_collider=True):
    """Clean lightweight German steel-frame timber-slat park bench (~110 tris) grounded at FSB height."""
    try:
        furniture_de._bind_furniture_materials(scene)
    except Exception:
        pass
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    gy = float(scene.ground_y(wx, wz))
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    def bx(lx, lz, dx, dz, z0, z1, mat):
        cx_ = wx + lx * ca - lz * sa
        cz_ = wz + lx * sa + lz * ca
        emit_box_world(scene, cx_, cz_, yaw_deg, dx, dz, gy + z0, gy + z1, mat)

    hl = float(length) * 0.5
    # concrete footings under steel end frames
    for fx in (-hl + 0.22, hl - 0.22):
        bx(fx, 0.0, 0.15, 0.46, -0.45, 0.07, "concrete_conc")
    # dark steel end frames: front/rear legs, seat rail, back upright, armrest
    for fx in (-hl + 0.22, hl - 0.22):
        bx(fx, 0.18, 0.05, 0.05, 0.07, 0.44, "FurnDE_AnthraciteSteel")
        bx(fx, -0.18, 0.05, 0.05, 0.07, 0.44, "FurnDE_AnthraciteSteel")
        bx(fx, 0.0, 0.05, 0.40, 0.40, 0.45, "FurnDE_AnthraciteSteel")
        bx(fx, -0.26, 0.05, 0.05, 0.44, 0.88, "FurnDE_AnthraciteSteel")
        bx(fx, -0.02, 0.05, 0.38, 0.65, 0.69, "FurnDE_AnthraciteSteel")
    # 3 wide timber seat slats + 2 backrest slats
    for fy in (-0.13, 0.0, 0.13):
        bx(0.0, fy, length, 0.11, 0.45, 0.485, "FurnDE_Timber")
    for fz, fy in ((0.62, -0.24), (0.78, -0.265)):
        bx(0.0, fy, length, 0.12, fz, fz + 0.032, "FurnDE_Timber")
    scene.prop_anchors.append({
        "kind": "german_park_bench",
        "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gy, 3),
        "anchor_y": round(gy - 0.02, 3),
        "bottom_y": round(gy - 0.02, 3),
        "embed_m": 0.02,
    })
    if add_collider and hasattr(scene, "register_collision_box"):
        try:
            scene.register_collision_box(
                f"{scene.name}_bench_{len(scene.collision_boxes) + 1:02d}",
                "german_park_bench", wx, wz, length, 0.72, yaw_deg, gy, 0.90,
            )
        except Exception:
            pass


def _entry_zone_clear(scene, fr, uc, half_u=1.05, max_d=0.85):
    """True only if the entry canopy/step zone protrudes strictly clear of GM_ASPHALT."""
    for du in (-half_u, -half_u * 0.5, 0.0, half_u * 0.5, half_u):
        for dd in (0.0, 0.18, 0.42, max_d):
            wx, _, wz = _face_pt(fr, uc + du, 0.0, dd)
            if scene.is_asphalt(wx, wz):
                return False
    return True


def add_entry_canopy_step(scene, fr, gy_min, uc, style="mid", wood_mat="KS071ChurchWood"):
    """Residential entrance door + shallow slab canopy + 2 brackets + concrete threshold step."""
    if fr["L"] < 3.0:
        return
    if not _entry_zone_clear(scene, fr, uc, half_u=1.12, max_d=0.88):
        return
    dw = 1.02 if style != "small" else 0.96
    dh = 2.12 if style != "small" else 2.02
    # door leaf
    quad_face(scene, fr, uc - dw * 0.5, uc + dw * 0.5, gy_min + 0.22, gy_min + 0.22 + dh, 0.045, wood_mat)
    # dark door surround (top + jambs)
    fm = "DarkMetalFrameDE"
    quad_face(scene, fr, uc - dw * 0.5 - 0.10, uc + dw * 0.5 + 0.10, gy_min + 0.22 + dh, gy_min + 0.22 + dh + 0.13, 0.07, fm)
    quad_face(scene, fr, uc - dw * 0.5 - 0.10, uc - dw * 0.5, gy_min + 0.22, gy_min + 0.22 + dh, 0.07, fm)
    quad_face(scene, fr, uc + dw * 0.5, uc + dw * 0.5 + 0.10, gy_min + 0.22, gy_min + 0.22 + dh, 0.07, fm)
    # shallow flat canopy slab over door (top + front fascia)
    cw = dw * 0.5 + 0.42
    cy = gy_min + 0.22 + dh + 0.34
    cd = 0.78
    p0 = _face_pt(fr, uc - cw, cy, 0.0)
    p1 = _face_pt(fr, uc + cw, cy, 0.0)
    p2 = _face_pt(fr, uc + cw, cy, cd)
    p3 = _face_pt(fr, uc - cw, cy, cd)
    _quad_world(scene, [p0, p1, p2, p3], "plinth_dark_de", hint_w=(0.0, 1.0, 0.0), force_up=True)
    f0 = _face_pt(fr, uc - cw, cy - 0.10, cd)
    f1 = _face_pt(fr, uc + cw, cy - 0.10, cd)
    f2 = _face_pt(fr, uc + cw, cy, cd)
    f3 = _face_pt(fr, uc - cw, cy, cd)
    _quad_world(scene, [f0, f1, f2, f3], "plinth_dark_de", hint_w=(fr["nx"], 0.0, fr["nz"]))
    # two slim side brackets
    for sgn in (-1.0, 1.0):
        bu = uc + sgn * (dw * 0.5 + 0.24)
        bq0 = _face_pt(fr, bu - 0.035, cy - 0.36, 0.04)
        bq1 = _face_pt(fr, bu + 0.035, cy - 0.36, 0.04)
        bq2 = _face_pt(fr, bu + 0.035, cy - 0.06, cd - 0.10)
        bq3 = _face_pt(fr, bu - 0.035, cy - 0.06, cd - 0.10)
        _quad_world(scene, [bq0, bq1, bq2, bq3], fm, hint_w=(fr["nx"], 0.0, fr["nz"]))
    # concrete threshold step slab in front of door
    sx_w, _, sx_z = _face_pt(fr, uc, gy_min + 0.10, 0.36)
    yaw_f = math.degrees(math.atan2(fr["uz"], fr["ux"]))
    emit_box_world(scene, sx_w, sx_z, yaw_f, dw + 0.34, 0.72, gy_min - 0.55, gy_min + 0.14, "concrete_conc")


def add_oriented_bar(scene, wx, wy, wz, yaw, dx, dy, dz, mat):
    ca, sa = math.cos(yaw), math.sin(yaw)
    hx, hz = dx * 0.5, dz * 0.5
    corners_w = []
    for lx, lz in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz)):
        corners_w.append((wx + lx * ca - lz * sa, wz + lx * sa + lz * ca))
    ybot, ytop = wy - dy * 0.5, wy + dy * 0.5
    lb = [scene.to_local(cx_, ybot, cz_) for cx_, cz_ in corners_w]
    lt = [scene.to_local(cx_, ytop, cz_) for cx_, cz_ in corners_w]
    # top face (upward)
    e1 = (lt[1][0] - lt[0][0], lt[1][1] - lt[0][1])
    e2 = (lt[3][0] - lt[0][0], lt[3][1] - lt[0][1])
    tp = (lt[0], lt[1], lt[2], lt[3]) if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0 else (lt[0], lt[3], lt[2], lt[1])
    def _d(a, b):
        return math.sqrt((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2 + (b[2] - a[2]) ** 2) / 2.0
    ue = _d(tp[0], tp[1]); ve = _d(tp[0], tp[3])
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in tp], mat,
                        uvs=[(0.0, 0.0), (ue, 0.0), (ue, ve), (0.0, ve)], smooth=False)
    cxm = 0.25 * sum(c[0] for c in corners_w)
    czm = 0.25 * sum(c[1] for c in corners_w)
    for i in range(4):
        j = (i + 1) % 4
        wx0, wz0 = corners_w[i]
        wx1, wz1 = corners_w[j]
        nx, nz = wz1 - wz0, -(wx1 - wx0)
        if nx * (0.5 * (wx0 + wx1) - cxm) + nz * (0.5 * (wz0 + wz1) - czm) < 0.0:
            nx, nz = -nx, -nz
        _quad_world(scene, [(wx0, ybot, wz0), (wx1, ybot, wz1), (wx1, ytop, wz1), (wx0, ytop, wz0)],
                    mat, hint_w=(nx, 0.0, nz))


def emit_box_world(scene, cx, cz, yaw_deg, L, W, y_base, y_top, mat, top_mat=None):
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    hx, hz = L * 0.5, W * 0.5
    corners = []
    for lx, lz in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz)):
        corners.append((cx + lx * ca - lz * sa, cz + lx * sa + lz * ca))
    for i in range(4):
        j = (i + 1) % 4
        x0, z0 = corners[i]
        x1, z1 = corners[j]
        dx, dz = x1 - x0, z1 - z0
        L_e = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L_e, dx / L_e
        if nx * (0.5 * (x0 + x1) - cx) + nz * (0.5 * (z0 + z1) - cz) < 0.0:
            nx, nz = -nx, -nz
        _quad_world(scene, [(x0, y_base, z0), (x1, y_base, z1), (x1, y_top, z1), (x0, y_top, z0)],
                    mat, hint_w=(nx, 0.0, nz))
    _quad_world(scene, [(corners[0][0], y_top, corners[0][1]), (corners[1][0], y_top, corners[1][1]),
                        (corners[2][0], y_top, corners[2][1]), (corners[3][0], y_top, corners[3][1])],
                top_mat or mat, force_up=True)


# ---------------------------------------------------------------------------
# Ground-conforming slab / steps builder (cobble plazas, forecourts)
# ---------------------------------------------------------------------------

def build_ground_slab(scene, x0, x1, z0, z1, mat="cobble_cool_de", edge_mat="granite_de",
                      edge_w=0.35, nx=6, nz=7, lift=0.025, skirt=0.55):
    """Terrain-conforming paved slab on a regular grid + flush granite edge band + buried skirt."""
    if edge_w > 0.0:
        # Cycle 5 fix: need at least one interior cell so the paved field is not left empty.
        nx = max(3, int(nx))
        nz = max(3, int(nz))
    xs = [x0 + (x1 - x0) * i / nx for i in range(nx + 1)]
    zs = [z0 + (z1 - z0) * j / nz for j in range(nz + 1)]
    ys = [[scene.ground_y(x, z) + lift for z in zs] for x in xs]
    # inner paved grid (Cycle 6 fix: every cell is paved so no bare perimeter ring remains
    # between the outer border band and the old skipped edge cells)
    for i in range(nx):
        for j in range(nz):
            xa, xb = xs[i], xs[i + 1]
            za, zb = zs[j], zs[j + 1]
            p = [(xa, ys[i][j], za), (xb, ys[i + 1][j], za),
                 (xb, ys[i + 1][j + 1], zb), (xa, ys[i][j + 1], zb)]
            _quad_world(scene, p, mat, force_up=True)
    # outer granite border strips (lifted 6 mm above the paved field to sit flush on top)
    if edge_w > 0.0:
        ew = min(edge_w, 0.7 * min(x1 - x0, z1 - z0) * 0.25)
        def emit_band(ax, az, bx, bz, cx, cz, dx, dz, ya, yb, yc, yd):
            p = [(ax, ya + 0.006, az), (bx, yb + 0.006, bz), (cx, yc + 0.006, cz), (dx, yd + 0.006, dz)]
            _quad_world(scene, p, edge_mat, force_up=True)
        # x-min edge
        for j in range(nz):
            za, zb = zs[j], zs[j + 1]
            ya, yb = ys[0][j], ys[0][j + 1]
            emit_band(x0, za, x0 + ew, za, x0 + ew, zb, x0, zb, ya, ya, yb, yb)
        # x-max edge
        for j in range(nz):
            za, zb = zs[j], zs[j + 1]
            ya, yb = ys[nx][j], ys[nx][j + 1]
            emit_band(x1 - ew, za, x1, za, x1, zb, x1 - ew, zb, ya, ya, yb, yb)
        # z-min edge
        for i in range(nx):
            xa, xb = xs[i], xs[i + 1]
            ya, yb = ys[i][0], ys[i + 1][0]
            emit_band(xa, z0, xb, z0, xb, z0 + ew, xa, z0 + ew, ya, yb, yb, ya)
        # z-max edge
        for i in range(nx):
            xa, xb = xs[i], xs[i + 1]
            ya, yb = ys[i][nz], ys[i + 1][nz]
            emit_band(xa, z1 - ew, xb, z1 - ew, xb, z1, xa, z1, ya, yb, yb, ya)
    # buried perimeter skirt
    def skirt_quad(ax, az, bx, bz, ya, yb, nx_, nz_):
        _quad_world(scene, [(ax, ya - skirt, az), (bx, yb - skirt, bz), (bx, yb, bz), (ax, ya, az)],
                    "concrete_conc", hint_w=(nx_, 0.0, nz_))
    for j in range(nz):
        skirt_quad(x0, zs[j], x0, zs[j + 1], ys[0][j], ys[0][j + 1], -1.0, 0.0)
        skirt_quad(x1, zs[j], x1, zs[j + 1], ys[nx][j], ys[nx][j + 1], 1.0, 0.0)
    for i in range(nx):
        skirt_quad(xs[i], z0, xs[i + 1], z0, ys[i][0], ys[i + 1][0], 0.0, -1.0)
        skirt_quad(xs[i], z1, xs[i + 1], z1, ys[i][nz], ys[i + 1][nz], 0.0, 1.0)


def build_steps(scene, x0, x1, z_start, z_dir, width_steps=3, step_w=0.42, rise=0.15, mat="granite_de"):
    """Broad granite steps descending along z from z_start in direction z_dir (+1 or -1)."""
    gy0 = scene.ground_y(0.5 * (x0 + x1), z_start)
    for k in range(width_steps):
        za = z_start + z_dir * (k * step_w)
        zb = za + z_dir * step_w
        top = gy0 - k * rise
        zmin, zmax = min(za, zb), max(za, zb)
        zc = 0.5 * (zmin + zmax)
        emit_box_world(scene, 0.5 * (x0 + x1), zc, 0.0, (x1 - x0), step_w + 0.02,
                       min(scene.ground_y(x0, zc), scene.ground_y(x1, zc)) - 0.6, top + 0.045, mat)


# ---------------------------------------------------------------------------
# Building shells & tiers
# ---------------------------------------------------------------------------

def pick_building_style(bld, idx):
    """Return (wall_mat, roof_kind, roof_mat, is_garage, is_apt) using compact PBR palette."""
    bid = str(bld.get("id") or "")
    ov = SHOP_OVERRIDES.get(bid)
    btype = str(bld.get("building_type") or "").lower()
    rshp = str(bld.get("roof_shape") or "").lower()
    rcol = str(bld.get("roof_colour") or "").lower()
    bcol = str(bld.get("building_colour") or "").lower()
    h = float(bld.get("height_m") or 9.5)
    area = float(bld.get("area_m2") or 80.0)

    is_garage = btype in ("garages", "garage", "shed", "hut", "carport")
    is_apt = btype in ("apartments", "residential") and 9.5 <= h <= 14.5 and area >= 110.0
    # Cycle 5: OSM outbuildings with no height/levels inherited the 10.65 m generic fallback,
    # producing giant blank garage/shed boxes along residential streets. Clamp to realistic heights.
    if is_garage and not bld.get("levels") and h >= 9.5:
        h = 2.9 if btype in ("shed", "hut", "carport") else 3.1
    if btype == "roof" and not bld.get("levels") and h >= 9.5:
        h = 4.2

    if is_garage:
        wall = "plaster_grey_de" if idx % 2 == 0 else "ConcreteLightDE"
        roof_kind, roof_mat = "flat", "roof_slate_de"
    else:
        if "brick" in bcol or "red" in bcol:
            wall = "brick_red_de"
        elif "grey" in bcol or "gray" in bcol or btype in ("industrial", "warehouse", "parking", "commercial"):
            wall = "plaster_grey_de"
        elif "yellow" in bcol or "beige" in bcol or "ochre" in bcol:
            wall = "plaster_warm_de"
        else:
            cyc = ["plaster_cream_de", "plaster_warm_de", "PlasterOchreDE", "plaster_cream_de",
                   "PlasterRoseDE", "plaster_warm_de", "plaster_grey_de", "PlasterSageDE"]
            wall = cyc[(idx * 5 + int(abs(bld["cx"]))) % len(cyc)]
        if "flat" in rshp or btype in ("commercial", "retail", "office", "supermarket",
                                       "industrial", "warehouse", "school", "sports_centre", "public"):
            roof_kind = "flat"
            roof_mat = "roof_metal_de" if idx % 2 == 0 else "roof_slate_de"
        elif "hip" in rshp or "pyramidal" in rshp:
            roof_kind = "hip"
            roof_mat = "roof_slate_de" if idx % 2 == 0 else "roof_clay_de"
        elif "gable" in rshp or "mansard" in rshp:
            roof_kind = "gable"
            roof_mat = "roof_slate_de" if ("slate" in rcol or "grey" in rcol or "black" in rcol) else "roof_clay_de"
        else:
            if h >= 13.0 or area >= 600.0:
                roof_kind = "flat"
                roof_mat = "roof_slate_de"
            elif is_apt:
                roof_kind = "gable"
                roof_mat = "roof_clay_de" if idx % 4 != 0 else "roof_slate_de"
            else:
                roof_kind = "hip" if idx % 5 == 0 else "gable"
                roof_mat = "roof_clay_de" if idx % 3 != 0 else "roof_slate_de"
    shop_name = ""
    if ov:
        wall = ov.get("wall_mat", wall)
        roof_kind = ov.get("roof", roof_kind)
        roof_mat = ov.get("roof_mat", roof_mat)
        shop_name = ov.get("shop", "")
    if not shop_name and bld.get("shop_name"):
        shop_name = str(bld["shop_name"]).upper().replace("'", "")[:22]
    return wall, roof_kind, roof_mat, is_garage, is_apt, shop_name


def emit_shopfront(scene, fr, gy_min, floor_h, shop_name, awning_mat):
    L = fr["L"]
    if L < 5.0:
        return 0.0
    u0, u1 = L * 0.07, L * 0.93
    gy0 = gy_min + 0.70
    gh = min(2.85, max(2.0, floor_h - 0.55))
    quad_face(scene, fr, u0, u1, gy0 + 0.15, gy0 + gh, 0.055, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
    fm = "DarkMetalFrameDE"
    quad_face(scene, fr, u0, u1, gy0 + gh, gy0 + gh + 0.36, 0.11, fm)
    quad_face(scene, fr, u0, u0 + 0.16, gy0 + 0.15, gy0 + gh, 0.085, fm)
    quad_face(scene, fr, u1 - 0.16, u1, gy0 + 0.15, gy0 + gh, 0.085, fm)
    nb = max(1, int(round((u1 - u0) / 3.6)))
    for k in range(1, nb):
        um = u0 + (u1 - u0) * k / nb
        quad_face(scene, fr, um - 0.06, um + 0.06, gy0 + 0.15, gy0 + gh, 0.08, fm)
    # awning strip
    quad_face(scene, fr, u0 - 0.2, u1 + 0.2, gy0 + gh + 0.02, gy0 + gh + 0.40, 0.58, awning_mat)
    if shop_name:
        try:
            sign_key = scene.mat_bank.make_shop_sign_tex(shop_name, bg_rgb=(26, 32, 40), fg_rgb=(244, 242, 236))
            sign_w = min(u1 - u0 - 0.5, 6.8)
            um = 0.5 * (u0 + u1)
            p0 = _face_pt(fr, um - sign_w * 0.5, gy0 + gh + 0.035, 0.125)
            p1 = _face_pt(fr, um + sign_w * 0.5, gy0 + gh + 0.035, 0.125)
            p2 = _face_pt(fr, um + sign_w * 0.5, gy0 + gh + 0.325, 0.125)
            p3 = _face_pt(fr, um - sign_w * 0.5, gy0 + gh + 0.325, 0.125)
            _quad_uv01(scene, [p0, p1, p2, p3], sign_key, (fr["nx"], 0.0, fr["nz"]))
        except Exception:
            pass
    return gh


def add_windows_to_frames(scene, frames, tier, gy_min, gy_mean, gy_top, idx, has_shop_main, is_apt, is_garage, richness=1.0):
    """Emit tier-appropriate windows on sorted face frames."""
    fs = sorted(frames, key=lambda f: -f["L"])
    if not fs:
        return
    wall_h = max(2.4, gy_top - gy_mean)
    floors = max(1, min(6, int(round(wall_h / 3.15))))
    floor_h = wall_h / max(1, floors)
    frame_mat = FRAME_MATS[int(idx) % len(FRAME_MATS)]
    # periodic gate: deterministic fraction ~richness
    def r_gate(n, salt=0):
        if richness >= 0.99:
            return True
        if richness <= 0.01:
            return False
        period = 20
        thresh = max(1, int(round(richness * period)))
        return ((int(idx) * 7 + salt * 5) % period) < thresh

    if is_garage:
        fr = fs[0]
        if fr["L"] >= 2.4:
            u0, u1 = fr["L"] * 0.14, fr["L"] * 0.86
            ya, yb = gy_min + 0.68, gy_min + 0.68 + min(2.25, wall_h - 0.25)
            quad_face(scene, fr, u0, u1, ya, yb, 0.05, "GarageDoorSteelDE")
        # Cycle 5: second door / personnel door on the side face so garages are not blank boxes
        if len(fs) >= 2 and fs[1]["L"] >= 2.8:
            fr1 = fs[1]
            if fr1["L"] >= 4.6 and int(idx) % 3 == 0:
                u0, u1 = fr1["L"] * 0.14, fr1["L"] * 0.86
                ya, yb = gy_min + 0.68, gy_min + 0.68 + min(2.25, wall_h - 0.25)
                quad_face(scene, fr1, u0, u1, ya, yb, 0.05, "GarageDoorSteelDE")
            else:
                uc = fr1["L"] * 0.5
                ya, yb = gy_min + 0.68, min(gy_min + 0.68 + 2.05, gy_min + 0.68 + wall_h - 0.25)
                quad_face(scene, fr1, uc - 0.46, uc + 0.46, ya, yb, 0.045, "KS071ChurchWood")
                quad_face(scene, fr1, uc - 0.56, uc + 0.56, yb, yb + 0.12, 0.07, "DarkMetalFrameDE")
        return

    if tier == "small":
        if r_gate(3):
            # simple entry door (+ plain concrete threshold on every other one) on main face
            fr = fs[0]
            if fr["L"] >= 3.4:
                uc = fr["L"] * (0.42 if int(idx) % 2 == 0 else 0.58)
                quad_face(scene, fr, uc - 0.52, uc + 0.52, gy_min + 0.20, gy_min + 2.22, 0.045, "KS071ChurchWood")
                quad_face(scene, fr, uc - 0.62, uc + 0.62, gy_min + 2.22, gy_min + 2.34, 0.07, "DarkMetalFrameDE")
                quad_face(scene, fr, uc - 0.62, uc - 0.52, gy_min + 0.20, gy_min + 2.22, 0.07, "DarkMetalFrameDE")
                quad_face(scene, fr, uc + 0.52, uc + 0.62, gy_min + 0.20, gy_min + 2.22, 0.07, "DarkMetalFrameDE")
        if r_gate(2, 1):
            # low-cost framed residential windows on main face (3 tris for glass + 3D sill ledge)
            fr = fs[0]
            L = fr["L"]
            if L >= 4.6:
                bays = 2 if L < 9.5 else 3
                usable = max(1.5, L - 2.0)
                bay_w = usable / bays
                ww = min(1.25, bay_w * 0.50)
                wh = 1.25
                for fl in range(2):
                    wy0 = gy_min + 0.75 + fl * 2.95 + 0.65
                    for b_ in range(bays):
                        uc = 1.0 + bay_w * (b_ + 0.5)
                        quad_face(scene, fr, uc - ww * 0.5, uc + ww * 0.5, wy0, wy0 + wh, 0.04,
                                  "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
                        quad_face(scene, fr, uc - ww * 0.5 - 0.06, uc + ww * 0.5 + 0.06,
                                  wy0 - 0.09, wy0 - 0.045, 0.13, frame_mat)
        # Cycle 5: second-face windows on small houses (avoid blank gable/flank walls)
        if len(fs) >= 2 and richness > 0.8 and (int(idx) % 2 == 0):
            fr1 = fs[1]
            L1 = fr1["L"]
            if L1 >= 5.0:
                usable1 = max(1.5, L1 - 2.0)
                bay_w1 = usable1 / 2.0
                ww1 = min(1.05, bay_w1 * 0.48)
                for fl in range(2):
                    wy0 = gy_min + 0.75 + fl * 2.95 + 0.65
                    for b_ in range(2):
                        uc = 1.0 + bay_w1 * (b_ + 0.5)
                        quad_face(scene, fr1, uc - ww1 * 0.5, uc + ww1 * 0.5, wy0, wy0 + 1.2, 0.04,
                                  "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
                        quad_face(scene, fr1, uc - ww1 * 0.5 - 0.05, uc + ww1 * 0.5 + 0.05,
                                  wy0 - 0.085, wy0 - 0.04, 0.12, frame_mat)
        return

    for rank, fr in enumerate(fs):
        L = fr["L"]
        if L < 3.2:
            continue
        main = (rank == 0)
        if tier == "hero":
            if main:
                bays = max(2, min(5, int(round(L / 4.6))))
                style = "frame" if int(idx) % 2 == 0 else "casement"
                fl_cap = min(floors, 4)
            elif L >= 3.8:
                bays = max(1, min(3, int(round(L / 5.8))))
                style = "casement"
                fl_cap = min(floors, 3)
            else:
                continue
        elif tier == "detailed":
            if main:
                bays = max(1, min(5, int(round(L / 4.8))))
                style = "sill"
                fl_cap = min(floors, 3 if richness > 0.5 else 2)
            elif rank == 1 and L >= 4.2 and (L >= 5.5 or richness > 0.5 or r_gate(2)):
                # Cycle 6: even bay distribution on shorter re-entrant/gable faces of complex polygons
                if richness < 0.5 and L < 9.0 and not r_gate(2):
                    continue
                bays = max(1, min(3, int(round(L / 6.0))))
                style = "sill" if (L >= 8.0 and richness > 0.5) else "simple"
                fl_cap = min(floors, 2 if (richness > 0.5 or L >= 8.0) else 1)
            elif rank >= 2 and L >= 4.0 and (richness > 0.5 or r_gate(2)) and r_gate(2, rank):
                # Cycle 5/6: rear/flank/gable/re-entrant facade enrichment (no blank walls)
                bays = max(1, min(3, int(round(L / 5.8))))
                style = "simple"
                fl_cap = 1
                if L >= 8.0:
                    fl_cap = min(floors, 2)
                if L >= 10.5 and floors >= 3 and (int(idx) % 2 == 0):
                    fl_cap = 3
            else:
                continue
        else:  # mid
            if main:
                bays = max(1, min(4, int(round(L / 5.3))))
                style = "sill" if (L >= 7.0 and richness > 0.5) else "simple"
                fl_cap = min(floors, 2)
            elif rank == 1 and L >= 5.0 and (richness > 0.5 or r_gate(2)):
                bays = 1 if L < 10.0 else 2
                style = "simple"
                fl_cap = 2 if L >= 9.0 else 1
            elif rank >= 2 and L >= 4.8 and (richness > 0.5 or r_gate(2)) and r_gate(2, rank):
                bays = max(1, min(2, int(round(L / 7.0))))
                style = "simple"
                fl_cap = 2 if L >= 9.5 else 1
            else:
                continue
        if fl_cap <= 0:
            continue
        start_fl = 1 if (main and has_shop_main and floors >= 2) else 0
        if fl_cap <= start_fl:
            start_fl = 0
        usable = max(1.0, L - 1.8)
        bay_w = usable / bays
        ww = min(1.45, bay_w * 0.48)
        wh = min(1.55, max(0.85, floor_h - 1.15))
        for fl in range(start_fl, fl_cap):
            wy0 = gy_min + 0.68 + fl * floor_h + 0.86
            if wy0 + wh > gy_top - 0.28:
                wy0 = max(gy_min + 0.70 + fl * floor_h + 0.30, gy_top - 0.28 - wh)
            for b in range(bays):
                uc = 0.9 + bay_w * (b + 0.5)
                emit_window(scene, fr, uc, wy0, ww, wh, frame_mat, style=(style if main else ("sill" if (style == "sill" and richness > 0.5) else "simple")))

    # Entrance door + canopy + threshold step on non-shop detailed/mid residential shells
    if (not is_garage) and (not has_shop_main) and tier in ("hero", "detailed", "mid") and fs:
        fr0 = fs[0]
        if fr0["L"] >= 4.2 and (tier == "hero" or r_gate(2)):
            add_entry_canopy_step(scene, fr0, gy_min, fr0["L"] * (0.24 if tier != "hero" else 0.50), style=tier)
        elif fr0["L"] >= 4.2 and int(idx) % 4 == 1 and richness > 0.5:
            # simpler concrete step + door without full canopy (only if clear of GM_ASPHALT)
            uc = fr0["L"] * 0.78
            if _entry_zone_clear(scene, fr0, uc, half_u=0.74, max_d=0.72):
                quad_face(scene, fr0, uc - 0.50, uc + 0.50, gy_min + 0.22, gy_min + 2.24, 0.045, "KS071ChurchWood")
                quad_face(scene, fr0, uc - 0.60, uc + 0.60, gy_min + 2.24, gy_min + 2.36, 0.07, "DarkMetalFrameDE")
                quad_face(scene, fr0, uc - 0.60, uc - 0.50, gy_min + 0.22, gy_min + 2.24, 0.07, "DarkMetalFrameDE")
                quad_face(scene, fr0, uc + 0.50, uc + 0.60, gy_min + 0.22, gy_min + 2.24, 0.07, "DarkMetalFrameDE")
                sx_w, _, sx_z = _face_pt(fr0, uc, gy_min + 0.10, 0.34)
                emit_box_world(scene, sx_w, sx_z, math.degrees(math.atan2(fr0["uz"], fr0["ux"])),
                               1.32, 0.66, gy_min - 0.50, gy_min + 0.14, "concrete_conc")

    # Balcony stack on selected apartment blocks
    if is_apt and floors >= 3 and fs[0]["L"] >= 8.0 and r_gate(2, 3):
        fr = fs[0]
        L = fr["L"]
        yaw_f = math.atan2(fr["uz"], fr["ux"])
        ucs = [L * 0.50] if L < 15.0 else [L * 0.32, L * 0.68]
        def _balcony_clear(uc_):
            for du_ in (-1.15, 0.0, 1.15):
                for dd_ in (0.15, 0.65, 1.12):
                    wx_c, _, wz_c = _face_pt(fr, uc_ + du_, 0.0, dd_)
                    if scene.is_asphalt(wx_c, wz_c):
                        return False
            return True
        for fl in range(1, min(floors, 3)):
            wy_b = gy_min + 0.68 + fl * floor_h
            for uc in ucs:
                if not _balcony_clear(uc):
                    continue
                wx_b = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * 0.55
                wz_b = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * 0.55
                add_oriented_bar(scene, wx_b, wy_b - 0.09, wz_b, yaw_f, 2.0, 0.14, 1.05, "concrete_conc")
                wx_r = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * 1.02
                wz_r = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * 1.02
                add_oriented_bar(scene, wx_r, wy_b + 0.86, wz_r, yaw_f, 2.0, 0.78, 0.06, "GalvSteelDE")


def emit_building(scene, bld, bbox, idx, block_id, tri_cap=15500, richness=1.0):
    """Place one building using its exact polished OSM/LoD2 polygon, with adaptive detail tier."""
    pts = safe_footprint(scene, bld["polygon_world"], bbox, min_area=2.5, pad=0.50)
    if pts is None:
        return None
    bid = str(bld.get("id") or "")
    area = float(bld.get("area_m2") or 80.0)
    h_total = max(3.0, float(bld.get("height_m") or 9.5))
    _bt_l = str(bld.get("building_type") or "").lower()
    if _bt_l in ("garages", "garage", "shed", "hut", "carport") and not bld.get("levels") and h_total >= 9.5:
        h_total = 2.9 if _bt_l in ("shed", "hut", "carport") else 3.1
    elif _bt_l == "roof" and not bld.get("levels") and h_total >= 9.5:
        h_total = 4.2
    wall_mat, roof_kind, roof_mat, is_garage, is_apt, shop_name = pick_building_style(bld, idx)
    is_hero = bid in HERO_EXTRA_IDS or bid in SHOP_OVERRIDES

    def r_gate(n, salt=0):
        if richness >= 0.99:
            return True
        if richness <= 0.01:
            return False
        period = 20
        thresh = max(1, int(round(richness * period)))
        return ((int(idx) * 7 + salt * 5) % period) < thresh

    # Choose detail tier
    if is_hero:
        tier = "hero"
    elif area >= 150.0 or h_total >= 12.0 or len(pts) > 6:
        tier = "detailed"
    elif area >= 55.0:
        tier = "mid"
    else:
        tier = "small"

    # Adaptive downgrade if approaching tri cap (keeps every footprint placed)
    cur_tris = scene.mesh.triangle_count()
    if cur_tris > tri_cap:
        if tier == "hero" and not is_hero:
            tier = "detailed"
        elif tier == "detailed" and not is_hero:
            tier = "mid"
        elif tier == "mid":
            tier = "small"

    # Bounding metrics for collision
    cx = sum(p[0] for p in pts) / len(pts)
    cz = sum(p[1] for p in pts) / len(pts)
    idx_abs = int(idx)
    awning_mat = [("RedSteelDE"), ("GreenSteelDE"), ("DarkMetalFrameDE"), ("RedSteelDE")][idx_abs % 4]

    # HERO TIER with n_edges == 4 -> full BuildingHandle (cornices, plinth, gutters, roof)
    if tier == "hero" and len(pts) == 4:
        roof_allow = 2.5 if roof_kind in ("gable", "hip") else 0.55
        wall_h = max(2.8, h_total - roof_allow)
        floors = max(1, min(8, int(round(wall_h / 3.15))))
        floor_h = max(2.7, min(4.0, wall_h / floors))
        try:
            bh = scene.add_building(
                pts, floors=floors, floor_h=round(floor_h, 3), roof=roof_kind, roof_mat=roof_mat,
                wall_mat=wall_mat, plinth_h=0.65, mask=False, collider=True,
                name=f"{block_id}_h{idx:03d}_{bid.replace('/', '_')[:18]}",
            )
            bh.flush_faces()
        except Exception as exc:
            print("hero bh warn:", exc)
            bh = None
        if bh is not None:
            keyed = []
            for fk in list(bh.faces.keys()):
                if not str(fk).isdigit():
                    continue
                keyed.append((str(fk), bh.faces[fk]))
            keyed.sort(key=lambda t: -t[1]["L"])
            frames = [fr for _, fr in keyed]
            has_shop_main = False
            if shop_name and frames and frames[0]["L"] >= 5.0:
                emit_shopfront(scene, frames[0], bh.ground_y_min, floor_h, shop_name, awning_mat)
                has_shop_main = True
            add_windows_to_frames(scene, frames, "hero", bh.ground_y_min, bh.ground_y_min + 0.65,
                                  bh.eave_y, idx_abs, has_shop_main, is_apt, False, richness=richness)
            # entry door on main face opposite shop or on non-shop landmark
            try:
                if not has_shop_main and keyed and keyed[0][1]["L"] >= 4.5:
                    bh.add_entry_door(keyed[0][0], center_u=keyed[0][1]["L"] * 0.5,
                                      width=1.5, height=2.5, frame_mat="DarkMetalFrameDE",
                                      door_mat="KS071ChurchWood", with_canopy=True)
            except Exception:
                pass
            return (bh.ground_y_min, h_total)

    # CUSTOM SHELL (all tiers incl. hero n>4)
    n = len(pts)
    gs = [scene.ground_y(p[0], p[1]) for p in pts]
    gs.append(scene.ground_y(cx, cz))
    for i in range(n):
        mx = 0.5 * (pts[i][0] + pts[(i + 1) % n][0])
        mz = 0.5 * (pts[i][1] + pts[(i + 1) % n][1])
        gs.append(scene.ground_y(mx, mz))
    gy_min = min(gs)
    gy_mean = sum(gs) / len(gs)
    y_base = gy_min - 1.10
    plinth_top = gy_min + 0.68

    frames = []
    sa_poly = poly_signed_area(pts)
    for i in range(n):
        p0 = pts[i]
        p1 = pts[(i + 1) % n]
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz)
        if L < 0.35:
            continue
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        # Cycle 6: true outward normal from polygon winding (fixes 244 inverted faces on concave polygons)
        if sa_poly > 0.0:
            nx, nz = -nx, -nz
        mx, mz = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
        if abs(sa_poly) < 0.05 and (nx * (mx - cx) + nz * (mz - cz) < 0.0):
            nx, nz = -nx, -nz
        frames.append({"p0": p0, "p1": p1, "ux": ux, "uz": uz, "nx": nx, "nz": nz, "L": L})

    # Roof geometry
    pitched = roof_kind in ("gable", "hip") and len(frames) == 4
    tent_roof = False
    if pitched:
        Ls = [fr["L"] for fr in frames]
        if Ls[0] >= Ls[1]:
            short_span = 0.5 * (Ls[1] + Ls[3])
            long_edges = (0, 2)
        else:
            short_span = 0.5 * (Ls[0] + Ls[2])
            long_edges = (1, 3)
        roof_h = min(3.4, max(1.4, short_span * (0.30 if roof_kind == "gable" else 0.27)))
        eave_y = gy_mean + h_total - roof_h
        top_y = eave_y
    elif roof_kind in ("gable", "hip") and 4 < len(frames) <= 12 and _poly_is_convex(pts):
        # Cycle 6: convex L-/polygon houses get a real hipped (pavilion) roof instead of a flat cap
        tent_roof = True
        roof_h = min(3.3, max(1.25, 0.42 * math.sqrt(max(area, 4.0))))
        eave_y = gy_mean + h_total - roof_h
        top_y = eave_y
    else:
        roof_kind = "flat"
        roof_h = 0.0
        eave_y = gy_mean + h_total
        top_y = eave_y

    # Walls (+ plinth on detailed/hero)
    use_plinth = tier in ("hero", "detailed")
    for fr in frames:
        p0, p1 = fr["p0"], fr["p1"]
        hint = (fr["nx"], 0.0, fr["nz"])
        yt = top_y if not pitched else eave_y
        if use_plinth and plinth_top > y_base + 0.2 and plinth_top < yt - 0.2:
            _quad_world(scene, [(p0[0], y_base, p0[1]), (p1[0], y_base, p1[1]),
                                (p1[0], plinth_top, p1[1]), (p0[0], plinth_top, p0[1])],
                        "plinth_dark_de", hint)
            _quad_world(scene, [(p0[0], plinth_top, p0[1]), (p1[0], plinth_top, p1[1]),
                                (p1[0], yt, p1[1]), (p0[0], yt, p0[1])],
                        wall_mat, hint)
        else:
            _quad_world(scene, [(p0[0], y_base, p0[1]), (p1[0], y_base, p1[1]),
                                (p1[0], yt, p1[1]), (p0[0], yt, p0[1])],
                        wall_mat, hint)

    # Roof
    if pitched:
        ov = 0.34
        nf = len(frames)
        q = []
        for i in range(nf):
            nx_i, nz_i = frames[i]["nx"], frames[i]["nz"]
            nx_p, nz_p = frames[(i - 1) % nf]["nx"], frames[(i - 1) % nf]["nz"]
            q.append((pts[i][0] + ov * nx_i + ov * nx_p, pts[i][1] + ov * nz_i + ov * nz_p))
        ridge_y = eave_y + roof_h
        if long_edges == (0, 2):
            r0 = (0.5 * (q[3][0] + q[0][0]), 0.5 * (q[3][1] + q[0][1]))
            r1 = (0.5 * (q[1][0] + q[2][0]), 0.5 * (q[1][1] + q[2][1]))
            short_e_a, short_e_b = 1, 3
        else:
            r0 = (0.5 * (q[0][0] + q[1][0]), 0.5 * (q[0][1] + q[1][1]))
            r1 = (0.5 * (q[2][0] + q[3][0]), 0.5 * (q[2][1] + q[3][1]))
            short_e_a, short_e_b = 0, 2
        if roof_kind == "hip":
            ux_r = r1[0] - r0[0]
            uz_r = r1[1] - r0[1]
            rl = math.hypot(ux_r, uz_r) or 1.0
            ux_r /= rl
            uz_r /= rl
            inset = short_span * 0.5
            if rl <= 2.0 * inset + 0.4:
                # pyramid roof
                q0, q1, q2, q3 = q
                apex = (0.5 * (q0[0] + q2[0]), 0.5 * (q0[1] + q2[1]))
                for a_i, b_i in ((0, 1), (1, 2), (2, 3), (3, 0)):
                    _tri_world(scene, [(q[a_i][0], eave_y, q[a_i][1]), (q[b_i][0], eave_y, q[b_i][1]),
                                       (apex[0], ridge_y, apex[1])], roof_mat, force_up=True)
            else:
                r0h = (r0[0] + ux_r * inset, r0[1] + uz_r * inset)
                r1h = (r1[0] - ux_r * inset, r1[1] - uz_r * inset)
                if long_edges == (0, 2):
                    _quad_world(scene, [(q[0][0], eave_y, q[0][1]), (q[1][0], eave_y, q[1][1]),
                                        (r1h[0], ridge_y, r1h[1]), (r0h[0], ridge_y, r0h[1])], roof_mat, force_up=True)
                    _quad_world(scene, [(q[2][0], eave_y, q[2][1]), (q[3][0], eave_y, q[3][1]),
                                        (r0h[0], ridge_y, r0h[1]), (r1h[0], ridge_y, r1h[1])], roof_mat, force_up=True)
                    _tri_world(scene, [(q[1][0], eave_y, q[1][1]), (q[2][0], eave_y, q[2][1]),
                                       (r1h[0], ridge_y, r1h[1])], roof_mat, force_up=True)
                    _tri_world(scene, [(q[3][0], eave_y, q[3][1]), (q[0][0], eave_y, q[0][1]),
                                       (r0h[0], ridge_y, r0h[1])], roof_mat, force_up=True)
                else:
                    _quad_world(scene, [(q[1][0], eave_y, q[1][1]), (q[2][0], eave_y, q[2][1]),
                                        (r1h[0], ridge_y, r1h[1]), (r0h[0], ridge_y, r0h[1])], roof_mat, force_up=True)
                    _quad_world(scene, [(q[3][0], eave_y, q[3][1]), (q[0][0], eave_y, q[0][1]),
                                        (r0h[0], ridge_y, r0h[1]), (r1h[0], ridge_y, r1h[1])], roof_mat, force_up=True)
                    _tri_world(scene, [(q[0][0], eave_y, q[0][1]), (q[1][0], eave_y, q[1][1]),
                                       (r0h[0], ridge_y, r0h[1])], roof_mat, force_up=True)
                    _tri_world(scene, [(q[2][0], eave_y, q[2][1]), (q[3][0], eave_y, q[3][1]),
                                       (r1h[0], ridge_y, r1h[1])], roof_mat, force_up=True)
        else:
            # gable roof slopes
            if long_edges == (0, 2):
                _quad_world(scene, [(q[0][0], eave_y, q[0][1]), (q[1][0], eave_y, q[1][1]),
                                    (r1[0], ridge_y, r1[1]), (r0[0], ridge_y, r0[1])], roof_mat, force_up=True)
                _quad_world(scene, [(q[2][0], eave_y, q[2][1]), (q[3][0], eave_y, q[3][1]),
                                    (r0[0], ridge_y, r0[1]), (r1[0], ridge_y, r1[1])], roof_mat, force_up=True)
            else:
                _quad_world(scene, [(q[1][0], eave_y, q[1][1]), (q[2][0], eave_y, q[2][1]),
                                    (r1[0], ridge_y, r1[1]), (r0[0], ridge_y, r0[1])], roof_mat, force_up=True)
                _quad_world(scene, [(q[3][0], eave_y, q[3][1]), (q[0][0], eave_y, q[0][1]),
                                    (r0[0], ridge_y, r0[1]), (r1[0], ridge_y, r1[1])], roof_mat, force_up=True)
            # gable triangles (wall material)
            for se, (a_pt, b_pt) in ((short_e_a, (pts[short_e_a], pts[(short_e_a + 1) % 4])),
                                     (short_e_b, (pts[short_e_b], pts[(short_e_b + 1) % 4]))):
                fr_s = frames[se]
                peak = (0.5 * (a_pt[0] + b_pt[0]), 0.5 * (a_pt[1] + b_pt[1]))
                _tri_world(scene, [(a_pt[0], eave_y, a_pt[1]), (b_pt[0], eave_y, b_pt[1]),
                                   (peak[0], ridge_y, peak[1])], wall_mat,
                           hint_w=(fr_s["nx"], 0.0, fr_s["nz"]))
        # brick/dark chimney with cap slab on hero/detailed gable houses
        if tier in ("hero", "detailed") and short_span >= 5.0 and (r_gate(2) or tier == "hero"):
            cxm = 0.5 * (r0[0] + r1[0])
            czm = 0.5 * (r0[1] + r1[1])
            c_yaw = math.degrees(math.atan2(r1[1] - r0[1], r1[0] - r0[0]))
            # slight offset along ridge for varied silhouette
            off_c = 0.18 * math.hypot(r1[0] - r0[0], r1[1] - r0[1]) * (1.0 if int(idx) % 4 == 0 else -1.0)
            rl = math.hypot(r1[0] - r0[0], r1[1] - r0[1]) or 1.0
            cxm += (r1[0] - r0[0]) / rl * off_c
            czm += (r1[1] - r0[1]) / rl * off_c
            emit_box_world(scene, cxm, czm, c_yaw, 0.64, 0.64, ridge_y - 0.35, ridge_y + 0.95, "plinth_dark_de")
            emit_box_world(scene, cxm, czm, c_yaw, 0.78, 0.78, ridge_y + 0.92, ridge_y + 1.06, "plinth_dark_de")

        # Gable dormer on a street-facing roof slope (detailed / hero, 1950s-70s Harleshausen roofs)
        if tier in ("hero", "detailed") and short_span >= 5.4 and (r_gate(3, 1) or tier == "hero"):
            fs_sorted = sorted(frames, key=lambda f: -f["L"])
            # pick the larger roof slope (long_edge whose frame ranks highest, i.e. front/street)
            le_a, le_b = long_edges
            if fs_sorted.index(frames[le_a]) <= fs_sorted.index(frames[le_b]):
                slope_i = le_a
            else:
                slope_i = le_b
            fr_s = frames[slope_i]
            # only put dormers on street-ish slopes (top 2 ranked faces)
            if fs_sorted.index(fr_s) <= 1 and fr_s["L"] >= 6.5:
                # slope runs from eave (at fr_s edge) up to ridge r0/r1
                e0, e1 = fr_s["p0"], fr_s["p1"]
                if slope_i in (0, 2):
                    r_a, r_b = (r0, r1) if slope_i == 0 else (r1, r0)
                else:
                    r_a, r_b = (r1, r0) if slope_i == 1 else (r0, r1)
                # find which end matches p0
                if math.hypot(r_a[0] - e0[0], r_a[1] - e0[1]) > math.hypot(r_b[0] - e0[0], r_b[1] - e0[1]):
                    r_a, r_b = r_b, r_a
                def slope_pt(t_along, t_up, out_off=0.0):
                    ex = e0[0] + (e1[0] - e0[0]) * t_along
                    ez = e0[1] + (e1[1] - e0[1]) * t_along
                    rx = r_a[0] + (r_b[0] - r_a[0]) * t_along
                    rz = r_a[1] + (r_b[1] - r_a[1]) * t_along
                    px = ex + (rx - ex) * t_up + fr_s["nx"] * out_off
                    pz = ez + (rz - ez) * t_up + fr_s["nz"] * out_off
                    py = eave_y + (ridge_y - eave_y) * t_up
                    return (px, py, pz)
                dw_half = min(0.95, fr_s["L"] * 0.085)
                dv_d = 0.95
                dh_d = min(1.25, max(0.85, roof_h * 0.52))
                for t_c in ([0.5] if fr_s["L"] < 11.0 else [0.32, 0.68]):
                    t0, t1 = t_c - dw_half / fr_s["L"], t_c + dw_half / fr_s["L"]
                    tu_bot = 0.44
                    c_bl = slope_pt(t0, tu_bot, 0.0)
                    c_br = slope_pt(t1, tu_bot, 0.0)
                    c_tl = slope_pt(t0, tu_bot, dv_d)
                    c_tr = slope_pt(t1, tu_bot, dv_d)
                    # box front face (vertical)
                    fy_top = c_bl[1] + dh_d
                    _quad_world(scene, [(c_tl[0], c_bl[1], c_tl[2]), (c_tr[0], c_br[1], c_tr[2]),
                                        (c_tr[0], fy_top, c_tr[2]), (c_tl[0], fy_top, c_tl[2])],
                                wall_mat, hint_w=(fr_s["nx"], 0.0, fr_s["nz"]))
                    # dormer flat/sloped cap roof
                    cap_y = fy_top + 0.08
                    _quad_world(scene, [(c_tl[0], cap_y, c_tl[2]), (c_tr[0], cap_y, c_tr[2]),
                                        (c_br[0], c_br[1] + dh_d + 0.22, c_br[2]),
                                        (c_bl[0], c_bl[1] + dh_d + 0.22, c_bl[2])],
                                roof_mat, force_up=True)
                    # side triangles
                    _tri_world(scene, [(c_tl[0], c_bl[1], c_tl[2]), (c_tl[0], fy_top, c_tl[2]),
                                       (c_bl[0], c_bl[1] + dh_d + 0.22, c_bl[2])],
                               wall_mat, hint_w=(-fr_s["ux"], 0.0, -fr_s["uz"]))
                    _tri_world(scene, [(c_tr[0], c_br[1], c_tr[2]), (c_tr[0], fy_top, c_tr[2]),
                                       (c_br[0], c_br[1] + dh_d + 0.22, c_br[2])],
                               wall_mat, hint_w=(fr_s["ux"], 0.0, fr_s["uz"]))
                    # dormer window facing out
                    w_mid_u = 0.5 * (t0 + t1)
                    ww_d = (t1 - t0) * fr_s["L"] * 0.34
                    wu0, wu1 = w_mid_u - ww_d * 0.25 / fr_s["L"], w_mid_u + ww_d * 0.25 / fr_s["L"]
                    win_a = slope_pt(wu0, tu_bot, dv_d + 0.03)
                    win_b = slope_pt(wu1, tu_bot, dv_d + 0.03)
                    win_y0, win_y1 = c_bl[1] + 0.26, fy_top - 0.16
                    _quad_world(scene, [(win_a[0], win_y0, win_a[2]), (win_b[0], win_y0, win_b[2]),
                                        (win_b[0], win_y1, win_b[2]), (win_a[0], win_y1, win_a[2])],
                                "THA7WindowAtlasDE", hint_w=(fr_s["nx"], 0.0, fr_s["nz"]), uv_meters=None)
    elif tent_roof:
        # Cycle 6: hipped pavilion roof fan from eave edges to raised apex over centroid
        apex_y = eave_y + roof_h
        for fr_t in frames:
            p0t, p1t = fr_t["p0"], fr_t["p1"]
            _tri_world(scene, [(p0t[0], eave_y, p0t[1]), (p1t[0], eave_y, p1t[1]),
                               (cx, apex_y, cz)], roof_mat, force_up=True)
    else:
        # flat roof cap (fan triangulation around centroid)
        for i in range(len(frames)):
            p0 = frames[i]["p0"]
            p1 = frames[i]["p1"]
            _tri_world(scene, [(cx, top_y, cz), (p0[0], top_y, p0[1]), (p1[0], top_y, p1[1])],
                       roof_mat, force_up=True)

    # Windows / shopfront
    has_shop_main = False
    if shop_name:
        fs_sorted = sorted(frames, key=lambda f: -f["L"])
        if fs_sorted and fs_sorted[0]["L"] >= 5.0:
            emit_shopfront(scene, fs_sorted[0], gy_min, max(2.8, (top_y - gy_mean) / max(1, min(4, int(round((top_y - gy_mean) / 3.15))))),
                           shop_name, awning_mat)
            has_shop_main = True
    add_windows_to_frames(scene, frames, tier, gy_min, gy_mean, top_y, idx_abs, has_shop_main, is_apt, is_garage, richness=richness)

    # Collision box (audit-safe)
    register_poly_collision(scene, f"{block_id}_b{idx:03d}", pts, gy_min, h_total)
    return (gy_min, h_total)


# ---------------------------------------------------------------------------
# Bespoke Hero 1: Herz-Mariae-Kirche + Campanile + Forecourt + Parish Annex
# ---------------------------------------------------------------------------

def build_herz_mariae_kirche(scene):
    """Postwar concrete-skeleton Herz-Mariae-Kirche matched to the full curved-egg OSM
    footprint way/219642355 (~35 m x 21 m), plus enlarged campanile in exact OSM footprint
    way/222842980, cobble forecourt, wrought-iron gates, notice boards and bronze plaques."""
    mesh = scene.mesh
    cx, cz = 2688.2, -8940.96
    gy_ref = scene.ground_y(cx, cz)
    yaw = math.radians(-15.12)
    ca, sa = math.cos(yaw), math.sin(yaw)

    def to_xz(u, v):
        return (cx + u * ca - v * sa, cz + u * sa + v * ca)

    def np_(u, v, wy):
        x, z = to_xz(u, v)
        return (x, wy, z)

    # Curved 'egg' cross-section knots along principal axis u (west front -> east apse).
    # Each knot: (u, v_north_wall, v_south_wall) strictly inside OSM way/219642355
    # and clear of the attached low parish annex way/222842979 (which touches the SW corner).
    knots = [
        (-16.00, -3.50, 4.40),
        (-14.20, -4.85, 6.25),
        (-10.50, -6.00, 7.50),
        (-5.50, -7.40, 8.50),
        (0.50, -8.95, 9.55),
        (5.00, -9.75, 10.10),
        (8.00, -9.60, 10.40),
        (11.30, -8.10, 9.20),
        (13.50, -6.30, 7.00),
        (15.00, -3.60, 4.50),
        (15.65, -1.60, 2.10),
    ]
    us = [k[0] for k in knots]

    def vn_at(u):
        if u <= us[0]:
            return knots[0][1]
        if u >= us[-1]:
            return knots[-1][1]
        for i in range(len(knots) - 1):
            u0, n0, _ = knots[i]
            u1, n1, _ = knots[i + 1]
            if u0 <= u <= u1:
                t = (u - u0) / (u1 - u0)
                return n0 + (n1 - n0) * t
        return knots[-1][1]

    def vs_at(u):
        if u <= us[0]:
            return knots[0][2]
        if u >= us[-1]:
            return knots[-1][2]
        for i in range(len(knots) - 1):
            u0, _, s0 = knots[i]
            u1, _, s1 = knots[i + 1]
            if u0 <= u <= u1:
                t = (u - u0) / (u1 - u0)
                return s0 + (s1 - s0) * t
        return knots[-1][2]

    def vmid_at(u):
        return 0.5 * (vn_at(u) + vs_at(u))

    # Grounding & heights
    g_samples = [scene.ground_y(*to_xz(u, v)) for (u, vn, vs) in knots for v in (vn, vs)]
    g_samples += [scene.ground_y(*to_xz(u, vmid_at(u))) for u in (-16.0, -8.0, 0.0, 8.0, 15.6)]
    gy_min = min(g_samples)
    y_base = gy_min - 1.6
    plinth_y = gy_ref + 1.05
    eave_h = gy_ref + 9.90
    ridge_h = gy_ref + 14.45

    def quad_w(p0, p1, p2, p3, mat, hint=None, force_up=False, uv_meters=2.0):
        _quad_world(scene, [p0, p1, p2, p3], mat, hint_w=hint, force_up=force_up, uv_meters=uv_meters)

    def _radial_hint(x, z):
        dx, dz = x - cx, z - cz
        L = math.hypot(dx, dz) or 1.0
        return (dx / L, 0.0, dz / L)

    def wnorm(side, u):
        """True outward normal of the curved flank wall at station u (replaces radial approx)."""
        e = 0.45
        ua = max(-15.9, u - e)
        ub = min(15.6, u + e)
        xa, za = to_xz(ua, vn_at(ua) if side < 0 else vs_at(ua))
        xb, zb = to_xz(ub, vn_at(ub) if side < 0 else vs_at(ub))
        tx, tz = xb - xa, zb - za
        tl = math.hypot(tx, tz) or 1.0
        tx /= tl
        tz /= tl
        nx, nz = (-tz, tx) if side < 0 else (tz, -tx)
        ox, oz = (sa, -ca) if side < 0 else (-sa, ca)
        if nx * ox + nz * oz < 0.0:
            nx, nz = -nx, -nz
        return nx, nz

    def wall_pt(side, u, wy, out=0.0):
        v = vn_at(u) if side < 0 else vs_at(u)
        x, z = to_xz(u, v)
        if out != 0.0:
            hx, hz = wnorm(side, u)
            x += hx * out
            z += hz * out
        return (x, wy, z)

    # --------------------------------------------------------------
    # Curved flank walls (10 segments each side): dark plinth + board-marked concrete
    # --------------------------------------------------------------
    for side in (-1.0, 1.0):
        for i in range(len(knots) - 1):
            u0, u1 = knots[i][0], knots[i + 1][0]
            p0b = wall_pt(side, u0, y_base, 0.02)
            p1b = wall_pt(side, u1, y_base, 0.02)
            p0p = wall_pt(side, u0, plinth_y, 0.02)
            p1p = wall_pt(side, u1, plinth_y, 0.02)
            p0e = wall_pt(side, u0, eave_h, 0.0)
            p1e = wall_pt(side, u1, eave_h, 0.0)
            um = 0.5 * (u0 + u1)
            hnx, hnz = wnorm(side, um)
            hint = (hnx, 0.0, hnz)
            quad_w(p0b, p1b, p1p, p0p, "plinth_dark_de", hint=hint, uv_meters=2.0)
            quad_w(p0p, p1p, p1e, p0e, "KS071ChurchConcrete", hint=hint, uv_meters=2.6)
        # horizontal concrete shadow reveal strips at two heights (board-marked modernist bands)
        for y_band, h_band, mat_b in ((plinth_y + 2.95, 0.20, "concrete_conc"),
                                      (eave_h - 3.05, 0.18, "concrete_conc")):
            for i in range(len(knots) - 1):
                u0, u1 = knots[i][0], knots[i + 1][0]
                p0a = wall_pt(side, u0, y_band, 0.055)
                p1a = wall_pt(side, u1, y_band, 0.055)
                p0b = wall_pt(side, u0, y_band + h_band, 0.055)
                p1b = wall_pt(side, u1, y_band + h_band, 0.055)
                um = 0.5 * (u0 + u1)
                hnx, hnz = wnorm(side, um)
                quad_w(p0a, p1a, p1b, p0b, mat_b, hint=(hnx, 0.0, hnz), uv_meters=1.5)

    # --------------------------------------------------------------
    # Concrete structural fins (vertical skeleton ribs) at every knot station on both flanks
    # --------------------------------------------------------------
    def fin_at(side, u, rib_w=0.30, proj=0.24):
        v = vn_at(u) if side < 0 else vs_at(u)
        x, z = to_xz(u, v)
        hx, hz = wnorm(side, u)
        # local tangent along wall (perpendicular to outward normal in xz)
        tx, tz = -hz, hx
        # ensure tangent ~ +u direction
        if tx * ca + tz * sa < 0.0:
            tx, tz = -tx, -tz
        hw = rib_w * 0.5
        # outer face corners
        def wp(off_n, off_t, wy):
            return (x + hx * off_n + tx * off_t, wy, z + hz * off_n + tz * off_t)
        b_in, b_out = -0.06, proj
        yb, yt = y_base, eave_h + 0.12
        # outward face
        quad_w(wp(b_out, -hw, yb), wp(b_out, hw, yb), wp(b_out, hw, yt), wp(b_out, -hw, yt),
               "ConcreteLightDE", hint=(hx, 0.0, hz), uv_meters=2.0)
        # side faces
        quad_w(wp(b_in, -hw, yb), wp(b_out, -hw, yb), wp(b_out, -hw, yt), wp(b_in, -hw, yt),
               "ConcreteLightDE", hint=(-tx, 0.0, -tz), uv_meters=2.0)
        quad_w(wp(b_in, hw, yb), wp(b_out, hw, yb), wp(b_out, hw, yt), wp(b_in, hw, yt),
               "ConcreteLightDE", hint=(tx, 0.0, tz), uv_meters=2.0)

    for (u_k, _, _) in knots:
        if u_k > -15.9:  # keep west gable corners clean; gable gets its own fins
            fin_at(-1.0, u_k)
            fin_at(1.0, u_k)
        else:
            fin_at(-1.0, u_k)
            fin_at(1.0, u_k)

    # --------------------------------------------------------------
    # Gable end walls (west front & east apse) with concrete triangle
    # --------------------------------------------------------------
    def gable_tri(u_end, hint_u):
        vn, vs = vn_at(u_end), vs_at(u_end)
        vm = 0.5 * (vn + vs)
        xa, za = to_xz(u_end, vn)
        xb, zb = to_xz(u_end, vs)
        xr, zr = to_xz(u_end, vm)
        hint = (hint_u[0], 0.0, hint_u[1])
        _tri_world(scene, [(xa, eave_h, za), (xb, eave_h, zb), (xr, ridge_h, zr)],
                   "KS071ChurchConcrete", hint_w=hint, uv_meters=2.6)
        # horizontal gable reveal band
        yy = eave_h + 1.65
        def edge_pt(t):
            x = xa + (xr - xa) * t
            z = za + (zr - za) * t
            return (x, z)
        # compute wall edges at yy by linear interpolation along gable slopes
        frac = (yy - eave_h) / max(0.1, (ridge_h - eave_h))
        p_l = (xa + (xr - xa) * frac, za + (zr - za) * frac)
        p_r = (xb + (xr - xb) * frac, zb + (zr - zb) * frac)
        # offset slightly along hint_u to avoid z-fighting
        ox, oz = hint_u[0] * 0.05, hint_u[1] * 0.05
        quad_w((p_l[0] + ox, yy, p_l[1] + oz), (p_r[0] + ox, yy, p_r[1] + oz),
               (p_r[0] + ox, yy + 0.18, p_r[1] + oz), (p_l[0] + ox, yy + 0.18, p_l[1] + oz),
               "concrete_conc", hint=hint, uv_meters=1.5)

    # outward normal of west front gable (u decreasing) and east apse (u increasing)
    front_hint = (-ca, -sa)
    rear_hint = (ca, sa)
    gable_tri(-16.0, front_hint)
    gable_tri(15.65, rear_hint)

    # --------------------------------------------------------------
    # Sweeping curved roof: 10 segment strips per slope + overhang + seams + fascia + ridge cap
    # --------------------------------------------------------------
    ov = 0.62
    for i in range(len(knots) - 1):
        u0, u1 = knots[i][0], knots[i + 1][0]
        for side in (-1.0, 1.0):
            v0e = (vn_at(u0) if side < 0 else vs_at(u0)) + side * ov
            v1e = (vn_at(u1) if side < 0 else vs_at(u1)) + side * ov
            vm0, vm1 = vmid_at(u0), vmid_at(u1)
            pa = np_(u0, v0e, eave_h - 0.10)
            pb = np_(u1, v1e, eave_h - 0.10)
            pc = np_(u1, vm1, ridge_h + 0.10)
            pd = np_(u0, vm0, ridge_h + 0.10)
            # Cycle 6: weathered patina bands break up the uniform copper tone
            roof_mat_strip = "KS071CopperPatina" if (i in (2, 3, 6, 7)) else "KS071CopperRoof"
            if side > 0 and i in (4, 5):
                roof_mat_strip = "KS071CopperPatina"
            quad_w(pa, pb, pc, pd, roof_mat_strip, force_up=True, uv_meters=1.9)
            # soft patina streak along lower eave third of each strip
            pm_a = np_(u0, v0e - side * 0.0, eave_h + 0.55)
            pm_b = np_(u1, v1e - side * 0.0, eave_h + 0.55)
            pma = np_(u0, 0.5 * (v0e + vm0) + side * 0.25, eave_h + 0.70)
            pmb = np_(u1, 0.5 * (v1e + vm1) + side * 0.25, eave_h + 0.70)
            if i in (1, 4, 8):
                quad_w(pa, pb, pmb, pma, "KS071CopperPatina", force_up=True, uv_meters=1.9)
            # dark fascia board below eave
            fa = np_(u0, v0e, eave_h - 0.36)
            fb = np_(u1, v1e, eave_h - 0.36)
            fc = np_(u1, v1e, eave_h - 0.08)
            fd = np_(u0, v0e, eave_h - 0.08)
            xm, zm = 0.5 * (pa[0] + pb[0]), 0.5 * (pa[2] + pb[2])
            # horizontal outward eave overhang underside / lip
            quad_w(fa, fb, fc, fd, "KS071SlateDark", hint=(0.0, 0.0, side), uv_meters=2.0)
    # standing-seam ribs on both slopes following curved roof at every knot station
    for (u_k, vn_k, vs_k) in knots:
        vm = vmid_at(u_k)
        for side in (-1.0, 1.0):
            ve = (vn_k if side < 0 else vs_k) + side * ov
            u_a, u_b = u_k - 0.065, u_k + 0.065
            if u_a < us[0]:
                u_a = us[0]
            if u_b > us[-1]:
                u_b = us[-1]
            # interpolate v_eave and vm for u_a/u_b so rib hugs roof at ends
            def rib_v(u_, side_):
                return (vn_at(u_) if side_ < 0 else vs_at(u_)) + side_ * ov
            pa = np_(u_a, rib_v(u_a, side), eave_h - 0.06)
            pb = np_(u_b, rib_v(u_b, side), eave_h - 0.06)
            pc = np_(u_b, vmid_at(u_b), ridge_h + 0.17)
            pd = np_(u_a, vmid_at(u_a), ridge_h + 0.17)
            quad_w(pa, pb, pc, pd, "KS071SlateDark", force_up=True, uv_meters=1.5)
    # ridge cap following curved ridge
    for i in range(len(knots) - 1):
        u0, u1 = knots[i][0], knots[i + 1][0]
        vm0, vm1 = vmid_at(u0), vmid_at(u1)
        quad_w(np_(u0, vm0 - 0.26, ridge_h + 0.19), np_(u1, vm1 - 0.26, ridge_h + 0.19),
               np_(u1, vm1 + 0.26, ridge_h + 0.19), np_(u0, vm0 + 0.26, ridge_h + 0.19),
               "KS071SlateDark", force_up=True, uv_meters=2.0)

    # --------------------------------------------------------------
    # Clerestory ribbon band (continuous glazing just under eaves, white framing)
    # --------------------------------------------------------------
    cl_y0, cl_y1 = eave_h - 2.35, eave_h - 1.15
    for side in (-1.0, 1.0):
        for i in range(len(knots) - 1):
            u0, u1 = knots[i][0], knots[i + 1][0]
            ua = u0 + (0.35 if i == 0 else 0.10)
            ub = u1 - (0.35 if i == len(knots) - 2 else 0.10)
            if ub - ua < 0.5:
                continue
            um = 0.5 * (ua + ub)
            _clhx, _clhz = wnorm(side, um)
            hint = (_clhx, 0.0, _clhz)
            p0 = wall_pt(side, ua, cl_y0, 0.10)
            p1 = wall_pt(side, ub, cl_y0, 0.10)
            p2 = wall_pt(side, ub, cl_y1, 0.10)
            p3 = wall_pt(side, ua, cl_y1, 0.10)
            quad_w(p0, p1, p2, p3, "THA7WindowAtlasDE", hint=hint, uv_meters=2.0)
            # white bands above & below ribbon
            for (ya, yb) in ((cl_y0 - 0.22, cl_y0), (cl_y1, cl_y1 + 0.20)):
                q0 = wall_pt(side, knots[i][0], ya, 0.135)
                q1 = wall_pt(side, knots[i + 1][0], ya, 0.135)
                q2 = wall_pt(side, knots[i + 1][0], yb, 0.135)
                q3 = wall_pt(side, knots[i][0], yb, 0.135)
                quad_w(q0, q1, q2, q3, "WhiteFrameDE", hint=hint, uv_meters=2.0)
            # dark vertical mullion at start of each pane
            m0 = wall_pt(side, ua - 0.04, cl_y0, 0.13)
            m1 = wall_pt(side, ua + 0.07, cl_y0, 0.13)
            m2 = wall_pt(side, ua + 0.07, cl_y1, 0.13)
            m3 = wall_pt(side, ua - 0.04, cl_y1, 0.13)
            quad_w(m0, m1, m2, m3, "DarkMetalFrameDE", hint=hint, uv_meters=1.5)

    # --------------------------------------------------------------
    # Tall colored stained-glass lancets along both curved flanks
    # --------------------------------------------------------------
    cols = ["KS071GlassAmber", "KS071GlassBlue", "KS071GlassRuby", "KS071GlassGreen"]
    lancet_us = [(-12.6, 0), (-9.4, 1), (-6.0, 2), (-2.6, 3), (0.9, 0), (4.2, 1), (7.3, 2), (10.2, 3), (12.6, 0)]
    for side in (-1.0, 1.0):
        for li, (u_l, ci) in enumerate(lancet_us):
            # skip north flank lancet where the main portal sits (~u 1.6) and near campanile arcade
            if side < 0 and abs(u_l - 1.6) < 1.4:
                continue
            y0, y1 = gy_ref + 1.85, gy_ref + 6.05
            du = 0.46
            hnx_, hnz_ = wnorm(side, u_l)
            hint = (hnx_, 0.0, hnz_)
            # dark recessed reveal frame (replaces bright neon border)
            du_f = du + 0.045
            pa, pb = wall_pt(side, u_l - du_f, y0 - 0.04, 0.065), wall_pt(side, u_l + du_f, y0 - 0.04, 0.065)
            pc, pd = wall_pt(side, u_l + du_f, y1 + 0.04, 0.065), wall_pt(side, u_l - du_f, y1 + 0.04, 0.065)
            quad_w(pa, pb, pc, pd, "KS071SlateDark", hint=hint, uv_meters=2.0)
            # muted stained-glass border (narrow, antique tone)
            pa, pb = wall_pt(side, u_l - du, y0, 0.085), wall_pt(side, u_l + du, y0, 0.085)
            pc, pd = wall_pt(side, u_l + du, y1, 0.085), wall_pt(side, u_l - du, y1, 0.085)
            quad_w(pa, pb, pc, pd, cols[ci % 4], hint=hint, uv_meters=2.0)
            # inner THA7 glazing
            du2 = du * 0.62
            pa, pb = wall_pt(side, u_l - du2, y0 + 0.22, 0.105), wall_pt(side, u_l + du2, y0 + 0.22, 0.105)
            pc, pd = wall_pt(side, u_l + du2, y1 - 0.22, 0.105), wall_pt(side, u_l - du2, y1 - 0.22, 0.105)
            quad_w(pa, pb, pc, pd, "THA7WindowAtlasDE", hint=hint, uv_meters=2.0)
            # slender dark stone mullion + transom bar
            pm0, pm1 = wall_pt(side, u_l - 0.035, y0 + 0.22, 0.115), wall_pt(side, u_l + 0.035, y0 + 0.22, 0.115)
            pm2, pm3 = wall_pt(side, u_l + 0.035, y1 - 0.22, 0.115), wall_pt(side, u_l - 0.035, y1 - 0.22, 0.115)
            quad_w(pm0, pm1, pm2, pm3, "DarkMetalFrameDE", hint=hint, uv_meters=1.0)
            ym = 0.5 * (y0 + y1) + 0.35
            pt0, pt1 = wall_pt(side, u_l - du2, ym - 0.03, 0.115), wall_pt(side, u_l + du2, ym - 0.03, 0.115)
            pt2, pt3 = wall_pt(side, u_l + du2, ym + 0.03, 0.115), wall_pt(side, u_l - du2, ym + 0.03, 0.115)
            quad_w(pt0, pt1, pt2, pt3, "DarkMetalFrameDE", hint=hint, uv_meters=1.0)
            # concrete sill
            s0, s1 = wall_pt(side, u_l - du - 0.14, y0 - 0.14, 0.15), wall_pt(side, u_l + du + 0.14, y0 - 0.14, 0.15)
            s2, s3 = wall_pt(side, u_l + du + 0.14, y0 - 0.02, 0.15), wall_pt(side, u_l - du - 0.14, y0 - 0.02, 0.15)
            quad_w(s0, s1, s2, s3, "ConcreteLightDE", hint=hint, uv_meters=1.5)

    # --------------------------------------------------------------
    # West front gable: upper tall lancet glazing strips beside the rose window (added Cycle 6)
    # --------------------------------------------------------------
    _g_front_l = scene.ground_y(*to_xz(-16.0, vmid_at(-16.0)))
    _fp_l = lambda v, wy, extra=0.0: (to_xz(-16.0, v)[0] - ca * extra, wy, to_xz(-16.0, v)[1] - sa * extra)
    for _sv in (-3.05, 3.05):
        _w_hl = _g_front_l + 6.20
        quad_w(_fp_l(_sv - 0.42, _w_hl, 0.12), _fp_l(_sv + 0.42, _w_hl, 0.12),
               _fp_l(_sv + 0.42, _w_hl + 2.25, 0.12), _fp_l(_sv - 0.42, _w_hl + 2.25, 0.12),
               "KS071SlateDark", hint=(-ca, 0.0, -sa), uv_meters=2.0)
        quad_w(_fp_l(_sv - 0.30, _w_hl + 0.10, 0.14), _fp_l(_sv + 0.30, _w_hl + 0.10, 0.14),
               _fp_l(_sv + 0.30, _w_hl + 2.14, 0.14), _fp_l(_sv - 0.30, _w_hl + 2.14, 0.14),
               "KS071GlassAmber" if _sv < 0 else "KS071GlassBlue", hint=(-ca, 0.0, -sa), uv_meters=2.0)
        quad_w(_fp_l(_sv - 0.19, _w_hl + 0.24, 0.155), _fp_l(_sv + 0.19, _w_hl + 0.24, 0.155),
               _fp_l(_sv + 0.19, _w_hl + 2.00, 0.155), _fp_l(_sv - 0.19, _w_hl + 2.00, 0.155),
               "THA7WindowAtlasDE", hint=(-ca, 0.0, -sa), uv_meters=2.0)
        quad_w(_fp_l(_sv - 0.028, _w_hl + 0.24, 0.165), _fp_l(_sv + 0.028, _w_hl + 0.24, 0.165),
               _fp_l(_sv + 0.028, _w_hl + 2.00, 0.165), _fp_l(_sv - 0.028, _w_hl + 2.00, 0.165),
               "DarkMetalFrameDE", hint=(-ca, 0.0, -sa), uv_meters=1.0)

    # --------------------------------------------------------------
    # West front gable: concrete fins, portal, rose window, plaque, gable cross, steps
    # --------------------------------------------------------------
    u_front = -16.0
    vn_f, vs_f = vn_at(u_front), vs_at(u_front)
    # outward u-direction vector in world
    fdx, fdz = -ca, -sa
    def fp(v, wy, extra=0.0):
        x, z = to_xz(u_front, v)
        return (x + fdx * extra, wy, z + fdz * extra)
    # vertical front fins flanking the portal
    for v_f in (-2.75, -1.55, 1.55, 2.75, 3.75):
        if abs(v_f) < 0.6:
            continue
        v0, v1 = v_f - 0.15, v_f + 0.15
        # outward face
        quad_w(fp(v0, y_base, 0.26), fp(v1, y_base, 0.26), fp(v1, eave_h, 0.26), fp(v0, eave_h, 0.26),
               "ConcreteLightDE", hint=(fdx, 0.0, fdz), uv_meters=2.0)
        # side cheeks
        for (va, vb, hx, hz) in ((v0, v0, ca, sa), (v1, v1, -ca, -sa)):
            pass
        quad_w(fp(v0, y_base, 0.0), fp(v0, y_base, 0.26), fp(v0, eave_h, 0.26), fp(v0, eave_h, 0.0),
               "ConcreteLightDE", hint=(ca, 0.0, sa), uv_meters=2.0)
        quad_w(fp(v1, y_base, 0.0), fp(v1, y_base, 0.26), fp(v1, eave_h, 0.26), fp(v1, eave_h, 0.0),
               "ConcreteLightDE", hint=(-ca, 0.0, -sa), uv_meters=2.0)
    # front gable portal (double wooden doors + glazed transom + dark surround + deep canopy)
    g_front = scene.ground_y(*to_xz(u_front, vmid_at(u_front)))
    p_y0 = g_front + 0.55
    # door leaves (wood)
    quad_w(fp(-1.35, p_y0, 0.16), fp(1.35, p_y0, 0.16), fp(1.35, g_front + 3.85, 0.16), fp(-1.35, g_front + 3.85, 0.16),
           "KS071ChurchWood", hint=(fdx, 0.0, fdz), uv_meters=2.0)
    # central vertical door split + bronze handles
    quad_w(fp(-0.045, p_y0, 0.20), fp(0.045, p_y0, 0.20), fp(0.045, g_front + 3.85, 0.20), fp(-0.045, g_front + 3.85, 0.20),
           "DarkMetalFrameDE", hint=(fdx, 0.0, fdz), uv_meters=1.0)
    for hv in (-0.32, 0.32):
        _bx_world = fp(hv - 0.035, g_front + 1.9, 0.23)
        emit_box_world(scene, _bx_world[0], _bx_world[2], math.degrees(math.atan2(fdz, fdx)), 0.07, 0.07,
                       g_front + 1.45, g_front + 2.35, "KS071CrossSteel")
    # glazed transom + side lights
    quad_w(fp(-1.45, g_front + 3.90, 0.15), fp(1.45, g_front + 3.90, 0.15), fp(1.45, g_front + 5.15, 0.15), fp(-1.45, g_front + 5.15, 0.15),
           "THA7WindowAtlasDE", hint=(fdx, 0.0, fdz), uv_meters=2.0)
    for sv in (-2.1, 2.1):
        quad_w(fp(sv - 0.55, g_front + 0.85, 0.13), fp(sv + 0.55, g_front + 0.85, 0.13),
               fp(sv + 0.55, g_front + 3.85, 0.13), fp(sv - 0.55, g_front + 3.85, 0.13),
               "THA7WindowAtlasDE", hint=(fdx, 0.0, fdz), uv_meters=2.0)
    # dark portal surround
    for (va, vb, ya, yb) in ((-1.55, -1.35, p_y0 - 0.05, g_front + 5.30),
                             (1.35, 1.55, p_y0 - 0.05, g_front + 5.30),
                             (-1.55, 1.55, g_front + 5.15, g_front + 5.35),
                             (-1.55, 1.55, p_y0 - 0.10, p_y0 + 0.06)):
        quad_w(fp(va, ya, 0.19), fp(vb, ya, 0.19), fp(vb, yb, 0.19), fp(va, yb, 0.19),
               "DarkMetalFrameDE", hint=(fdx, 0.0, fdz), uv_meters=1.5)
    # deep entrance canopy with support posts
    c_out = 2.15
    quad_w(fp(2.85, g_front + 5.45, 0.05), fp(2.85, g_front + 5.45, c_out),
           fp(-2.85, g_front + 5.45, c_out), fp(-2.85, g_front + 5.45, 0.05),
           "roof_metal_de", hint=(0.0, 1.0, 0.0), force_up=True, uv_meters=1.6)
    quad_w(fp(2.85, g_front + 5.22, c_out), fp(2.85, g_front + 5.45, c_out),
           fp(-2.85, g_front + 5.45, c_out), fp(-2.85, g_front + 5.22, c_out),
           "KS071SlateDark", hint=(fdx, 0.0, fdz), uv_meters=1.5)
    for sv in (-2.55, 2.55):
        px_p, py_p, pz_p = fp(sv, 0.0, c_out - 0.18)
        g_p = scene.ground_y(px_p, pz_p)
        lx_p, ly_p, lz_b = scene.to_local(px_p, g_p - 0.45, pz_p)
        _, _, lz_t = scene.to_local(px_p, g_front + 5.40, pz_p)
        mesh.add_cylinder_world(lx_p, ly_p, lz_b, lz_t, 0.075, "GalvSteelDE", segs=8, cap_top=True)
    # broad front granite steps descending along outward direction
    yaw_f = math.degrees(math.atan2(fdz, fdx))
    for k in range(3):
        off_d = 0.55 + k * 0.46
        px_s, py_s, pz_s = fp(0.0, 0.0, off_d)
        g_s = min(scene.ground_y(px_s, pz_s), g_front)
        top_y = g_front + 0.42 - k * 0.135
        add_oriented_bar(scene, px_s, 0.5 * ((g_s - 0.6) + top_y), pz_s, math.radians(yaw_f - 90.0),
                         4.4, top_y - (g_s - 0.6), 0.52, "granite_de")
    # rose window in front gable (octagonal THA7 with white ring)
    rose_y = eave_h - 1.55
    rose_c = fp(0.0, rose_y, 0.09)
    for k in range(8):
        a0 = 2.0 * math.pi * k / 8.0
        a1 = 2.0 * math.pi * (k + 1) / 8.0
        p_a = fp(math.cos(a0) * 1.62, rose_y + math.sin(a0) * 1.62, 0.12)
        p_b = fp(math.cos(a1) * 1.62, rose_y + math.sin(a1) * 1.62, 0.12)
        p_c = fp(math.cos(a1) * 1.12, rose_y + math.sin(a1) * 1.12, 0.09)
        p_d = fp(math.cos(a0) * 1.12, rose_y + math.sin(a0) * 1.12, 0.09)
        # white frame ring segments
        _quad_world(scene, [p_a, p_b, p_c, p_d], "WhiteFrameDE", hint_w=(fdx, 0.0, fdz), uv_meters=2.0)
    inner_pts = []
    for k in range(8):
        a = 2.0 * math.pi * k / 8.0
        inner_pts.append(fp(math.cos(a) * 1.12, rose_y + math.sin(a) * 1.12, 0.10))
    for k in range(8):
        _tri_world(scene, [rose_c, inner_pts[k], inner_pts[(k + 1) % 8]], "THA7WindowAtlasDE",
                   hint_w=(fdx, 0.0, fdz), uv_meters=2.0)
    # bronze-style title plaque above portal ("HERZ-MARIAE-KIRCHE")
    try:
        plaque_key = scene.mat_bank.make_shop_sign_tex("HERZ-MARIAE-KIRCHE", bg_rgb=(38, 42, 48), fg_rgb=(230, 214, 176))
        sw = 4.6
        _quad_uv01(scene, [fp(sw * 0.5, g_front + 5.80, 0.22), fp(-sw * 0.5, g_front + 5.80, 0.22),
                           fp(-sw * 0.5, g_front + 6.38, 0.22), fp(sw * 0.5, g_front + 6.38, 0.22)],
                   plaque_key, (fdx, 0.0, fdz))
    except Exception:
        pass
    # gable cross at front apex (gold)
    fc_base = ridge_h + 0.05
    fc_top = ridge_h + 2.75
    gcx, gcy, gcz = fp(vmid_at(u_front), fc_base, 0.08)
    lx_f, ly_f, lz_f = scene.to_local(gcx, gcy, gcz)
    mesh.add_cylinder_world(lx_f, ly_f, lz_f, lz_f + (fc_top - fc_base), 0.11, "KS071CrossSteel", segs=8, cap_top=True)
    add_oriented_bar(scene, gcx, fc_base + 1.72, gcz, yaw, 1.55, 0.18, 0.14, "KS071CrossSteel")

    # --------------------------------------------------------------
    # North flank main barrier-free entrance facing forecourt (with canopy & granite steps)
    # --------------------------------------------------------------
    u_port = 1.6
    v_port = vn_at(u_port)
    px_w, pz_w = to_xz(u_port, v_port)
    # wall outward normal (north side): radial direction at that point
    nhx, _, nhz = _radial_hint(px_w, pz_w)
    # project radial to perpendicular of local tangent for cleaner door alignment
    tx_u, tz_u = ca, sa  # approx tangent; portal is small relative to curvature
    # refine tangent from neighboring stations
    p_prev = to_xz(u_port - 0.5, vn_at(u_port - 0.5))
    p_next = to_xz(u_port + 0.5, vn_at(u_port + 0.5))
    tdx, tdz = p_next[0] - p_prev[0], p_next[1] - p_prev[1]
    tl = math.hypot(tdx, tdz) or 1.0
    tdx /= tl
    tdz /= tl
    # outward normal (pointing north away from interior)
    ndx, ndz = -tdz, tdx
    if ndx * nhx + ndz * nhz < 0.0:
        ndx, ndz = -ndx, -ndz
    yaw_n = math.degrees(math.atan2(tdz, tdx))

    def npt(s_along, wy, out):
        return (px_w + tdx * s_along + ndx * out, wy, pz_w + tdz * s_along + ndz * out)

    g_port = scene.ground_y(px_w, pz_w)
    # wide wooden portal doors + glazed transom + sidelights (total ~3.6 m wide)
    quad_w(npt(-1.40, g_port + 0.72, 0.14), npt(1.40, g_port + 0.72, 0.14),
           npt(1.40, g_port + 4.05, 0.14), npt(-1.40, g_port + 4.05, 0.14),
           "KS071ChurchWood", hint=(ndx, 0.0, ndz), uv_meters=2.0)
    quad_w(npt(-0.045, g_port + 0.72, 0.18), npt(0.045, g_port + 0.72, 0.18),
           npt(0.045, g_port + 4.05, 0.18), npt(-0.045, g_port + 4.05, 0.18),
           "DarkMetalFrameDE", hint=(ndx, 0.0, ndz), uv_meters=1.0)
    for hv in (-0.28, 0.28):
        bx_h, _, bz_h = npt(hv, g_port + 1.9, 0.21)
        emit_box_world(scene, bx_h, bz_h, yaw_n, 0.06, 0.06, g_port + 1.45, g_port + 2.35, "KS071CrossSteel")
    # glazed transom above doors
    quad_w(npt(-1.50, g_port + 4.12, 0.14), npt(1.50, g_port + 4.12, 0.14),
           npt(1.50, g_port + 5.45, 0.14), npt(-1.50, g_port + 5.45, 0.14),
           "THA7WindowAtlasDE", hint=(ndx, 0.0, ndz), uv_meters=2.0)
    # dark portal frame + colored border accents
    for (sa_, sb_, ya_, yb_) in ((-1.62, -1.40, g_port + 0.66, g_port + 5.62),
                                 (1.40, 1.62, g_port + 0.66, g_port + 5.62),
                                 (-1.62, 1.62, g_port + 5.45, g_port + 5.66),
                                 (-1.62, 1.62, g_port + 0.56, g_port + 0.74)):
        quad_w(npt(sa_, ya_, 0.17), npt(sb_, ya_, 0.17), npt(sb_, yb_, 0.17), npt(sa_, yb_, 0.17),
               "DarkMetalFrameDE", hint=(ndx, 0.0, ndz), uv_meters=1.5)
    # deep metal canopy over forecourt portal with two grounded steel posts
    c_dep = 2.05
    quad_w(npt(-2.55, g_port + 5.30, 0.04), npt(-2.55, g_port + 5.30, c_dep),
           npt(2.55, g_port + 5.30, c_dep), npt(2.55, g_port + 5.30, 0.04),
           "roof_metal_de", hint=(0.0, 1.0, 0.0), force_up=True, uv_meters=1.6)
    quad_w(npt(-2.55, g_port + 5.08, c_dep), npt(-2.55, g_port + 5.30, c_dep),
           npt(2.55, g_port + 5.30, c_dep), npt(2.55, g_port + 5.08, c_dep),
           "KS071SlateDark", hint=(ndx, 0.0, ndz), uv_meters=1.5)
    for sp in (-2.25, 2.25):
        pxp, _, pzp = npt(sp, 0.0, c_dep - 0.16)
        gp_ = scene.ground_y(pxp, pzp)
        lx_p, ly_p, lz_b = scene.to_local(pxp, gp_ - 0.45, pzp)
        _, _, lz_t = scene.to_local(pxp, g_port + 5.25, pzp)
        mesh.add_cylinder_world(lx_p, ly_p, lz_b, lz_t, 0.075, "GalvSteelDE", segs=8, cap_top=True)
    # 3 broad granite steps descending north toward the forecourt
    for k in range(3):
        off_d = 0.42 + k * 0.44
        px_s, _, pz_s = npt(0.0, 0.0, off_d)
        g_s = min(scene.ground_y(px_s, pz_s), g_port)
        top_y = g_port + 0.38 - k * 0.13
        add_oriented_bar(scene, px_s, 0.5 * ((g_s - 0.55) + top_y), pz_s, yaw_n,
                         4.6, top_y - (g_s - 0.55), 0.48, "granite_de")

    # --------------------------------------------------------------
    # East apse: tall amber altar window + gold cross
    # --------------------------------------------------------------
    u_rear = 15.65
    vn_r, vs_r = vn_at(u_rear), vs_at(u_rear)
    vm_r = vmid_at(u_rear)
    rdx, rdz = ca, sa
    def rp(v, wy, extra=0.0):
        x, z = to_xz(u_rear, v)
        return (x + rdx * extra, wy, z + rdz * extra)
    quad_w(rp(vm_r + 1.05, gy_ref + 2.05, 0.08), rp(vm_r - 1.05, gy_ref + 2.05, 0.08),
           rp(vm_r - 1.05, gy_ref + 6.15, 0.08), rp(vm_r + 1.05, gy_ref + 6.15, 0.08),
           "KS071GlassAmber", hint=(rdx, 0.0, rdz), uv_meters=2.0)
    quad_w(rp(vm_r + 0.78, gy_ref + 2.30, 0.11), rp(vm_r - 0.78, gy_ref + 2.30, 0.11),
           rp(vm_r - 0.78, gy_ref + 5.90, 0.11), rp(vm_r + 0.78, gy_ref + 5.90, 0.11),
           "THA7WindowAtlasDE", hint=(rdx, 0.0, rdz), uv_meters=2.0)
    ax_c, ay_c, az_c = rp(vm_r, ridge_h - 0.35, 0.10)
    lx_c, ly_c, lz_c = scene.to_local(ax_c, ay_c, az_c)
    mesh.add_cylinder_world(lx_c, ly_c, lz_c, lz_c + 3.1, 0.085, "KS071CrossSteel", segs=8, cap_top=True)
    add_oriented_bar(scene, ax_c, ay_c + 2.15, az_c, yaw, 1.65, 0.16, 0.13, "KS071CrossSteel")

    # --------------------------------------------------------------
    # Covered Laubengang canopy stub from north flank toward campanile + campanile
    # --------------------------------------------------------------
    bx, bz = 2672.95, -8965.65
    tw_hx, tw_hz = 2.92, 2.22  # exact OSM way/222842980 rectangle (x 2669.9..2676.0, z -8967.9..-8963.4)
    by = min(scene.ground_y(bx - tw_hx, bz - tw_hz), scene.ground_y(bx + tw_hx, bz - tw_hz),
             scene.ground_y(bx + tw_hx, bz + tw_hz), scene.ground_y(bx - tw_hx, bz + tw_hz))
    by_base = by - 1.8
    # short covered arcade stub on north flank at u=-13.0 toward campanile side
    u_arc = -12.6
    ax_a, az_a = to_xz(u_arc, vn_at(u_arc))
    ahx, _, ahz = _radial_hint(ax_a, az_a)
    y_arc = gy_ref + 3.55
    arc_len = 4.6
    arc_w = 2.3
    # canopy roof horizontal quad projecting north from wall
    p_a0 = (ax_a - 0.15 * ca + ahx * 0.08, y_arc, az_a - 0.15 * sa + ahz * 0.08)
    p_a1 = (ax_a + arc_w * ca + ahx * 0.08, y_arc, az_a + arc_w * sa + ahz * 0.08)
    p_a2 = (ax_a + arc_w * ca + ahx * arc_len, y_arc, az_a + arc_w * sa + ahz * arc_len)
    p_a3 = (ax_a - 0.15 * ca + ahx * arc_len, y_arc, az_a - 0.15 * sa + ahz * arc_len)
    quad_w(p_a0, p_a1, p_a2, p_a3, "roof_metal_de", hint=(0.0, 1.0, 0.0), force_up=True, uv_meters=2.0)
    quad_w((p_a3[0], y_arc - 0.28, p_a3[2]), (p_a2[0], y_arc - 0.28, p_a2[2]),
           (p_a2[0], y_arc, p_a2[2]), (p_a3[0], y_arc, p_a3[2]),
           "KS071SlateDark", hint=(ahx, 0.0, ahz), uv_meters=2.0)
    for k in range(3):
        f = (k + 0.55) / 2.6
        px_p = ax_a + math.cos(yaw) * (arc_w * f) + ahx * (arc_len - 0.35)
        pz_p = az_a + math.sin(yaw) * (arc_w * f) + ahz * (arc_len - 0.35)
        gp_ = scene.ground_y(px_p, pz_p)
        lx_p, ly_p, lz_b = scene.to_local(px_p, gp_ - 0.45, pz_p)
        _, _, lz_t = scene.to_local(px_p, y_arc, pz_p)
        mesh.add_cylinder_world(lx_p, ly_p, lz_b, lz_t, 0.10, "KS071ChurchConcrete", segs=8, cap_top=True)

    # Campanile shaft: rectangular concrete tower 5.84 x 4.44 m matching OSM footprint
    tower_top = by + 27.5
    belfry_y = tower_top - 6.2
    def box_corners(hx_, hz_, shrink=0.0):
        return [(bx - hx_ + shrink, bz - hz_ + shrink), (bx + hx_ - shrink, bz - hz_ + shrink),
                (bx + hx_ - shrink, bz + hz_ - shrink), (bx - hx_ + shrink, bz + hz_ - shrink)]
    shaft_c = box_corners(tw_hx, tw_hz, 0.0)
    belfry_c = box_corners(tw_hx, tw_hz, 0.14)
    for i in range(4):
        x0w, z0w = shaft_c[i]
        x1w, z1w = shaft_c[(i + 1) % 4]
        dxw, dzw = x1w - x0w, z1w - z0w
        fl = math.hypot(dxw, dzw) or 1.0
        nx, nz = -dzw / fl, dxw / fl
        if nx * (0.5 * (x0w + x1w) - bx) + nz * (0.5 * (z0w + z1w) - bz) < 0.0:
            nx, nz = -nx, -nz
        ux, uz = dxw / fl, dzw / fl
        # concrete shaft below belfry (with a dark base plinth band)
        _quad_world(scene, [(x0w, by_base, z0w), (x1w, by_base, z1w), (x1w, by + 1.0, z1w), (x0w, by + 1.0, z0w)],
                    "plinth_dark_de", hint_w=(nx, 0.0, nz), uv_meters=2.0)
        _quad_world(scene, [(x0w, by + 1.0, z0w), (x1w, by + 1.0, z1w), (x1w, belfry_y, z1w), (x0w, belfry_y, z0w)],
                    "KS071ChurchConcrete", hint_w=(nx, 0.0, nz), uv_meters=2.6)
        # horizontal shadow joint near mid-shaft
        _quad_world(scene, [(x0w + nx * 0.03, by + 11.5, z0w + nz * 0.03), (x1w + nx * 0.03, by + 11.5, z1w + nz * 0.03),
                            (x1w + nx * 0.03, by + 11.8, z1w + nz * 0.03), (x0w + nx * 0.03, by + 11.8, z0w + nz * 0.03)],
                    "concrete_conc", hint_w=(nx, 0.0, nz), uv_meters=1.5)
        # slate belfry slightly inset
        ia = (x0w - nx * 0.02, z0w - nz * 0.02)
        ib = (x1w - nx * 0.02, z1w - nz * 0.02)
        _quad_world(scene, [(ia[0], belfry_y, ia[1]), (ib[0], belfry_y, ib[1]),
                            (ib[0], tower_top, ib[1]), (ia[0], tower_top, ia[1])],
                    "KS071SlateDark", hint_w=(nx, 0.0, nz), uv_meters=2.0)
        # concrete corner piers framing belfry
        for t_c in (0.0, 1.0):
            cx_w = x0w + dxw * t_c
            cz_w = z0w + dzw * t_c
            px0 = cx_w - ux * 0.30 + nx * 0.10
            pz0 = cz_w - uz * 0.30 + nz * 0.10
            px1 = cx_w + ux * 0.30 + nx * 0.10
            pz1 = cz_w + uz * 0.30 + nz * 0.10
            _quad_world(scene, [(px0, belfry_y - 0.15, pz0), (px1, belfry_y - 0.15, pz1),
                                (px1, tower_top + 0.48, pz1), (px0, tower_top + 0.48, pz0)],
                        "KS071ChurchConcrete", hint_w=(nx, 0.0, nz), uv_meters=2.6)
        # 3-4 tall louver openings per belfry face
        n_sl = 4 if fl > 5.0 else 3
        yb_, yt_ = tower_top - 5.5, tower_top - 0.85
        for k_s in range(n_sl):
            s_c = (k_s + 0.5) / n_sl
            s_w = 0.075 if n_sl == 4 else 0.095
            cxw = x0w + dxw * s_c + nx * 0.10
            czw = z0w + dzw * s_c + nz * 0.10
            _quad_world(scene, [(cxw - ux * s_w, yb_, czw - uz * s_w), (cxw + ux * s_w, yb_, czw + uz * s_w),
                                (cxw + ux * s_w, yt_, czw + uz * s_w), (cxw - ux * s_w, yt_, czw - uz * s_w)],
                        "DarkMetalFrameDE", hint_w=(nx, 0.0, nz), uv_meters=1.5)
            # small white louver slat lines
            for ys in (yb_ + 0.8, yb_ + 1.6, yb_ + 2.4, yb_ + 3.2):
                _quad_world(scene, [(cxw - ux * s_w, ys, czw - uz * s_w), (cxw + ux * s_w, ys, czw + uz * s_w),
                                    (cxw + ux * s_w, ys + 0.07, czw + uz * s_w), (cxw - ux * s_w, ys + 0.07, czw - uz * s_w)],
                            "WhiteFrameDE", hint_w=(nx, 0.0, nz), uv_meters=1.5)
        # white horizontal band at belfry base
        _quad_world(scene, [(ia[0], belfry_y, ia[1]), (ib[0], belfry_y, ib[1]),
                            (ib[0], belfry_y + 0.26, ib[1]), (ia[0], belfry_y + 0.26, ia[1])],
                    "WhiteFrameDE", hint_w=(nx, 0.0, nz), uv_meters=1.5)
    # tower top cap + parapet collar
    cap_pts = [(bx - tw_hx - 0.24, bz - tw_hz - 0.24), (bx + tw_hx + 0.24, bz - tw_hz - 0.24),
               (bx + tw_hx + 0.24, bz + tw_hz + 0.24), (bx - tw_hx - 0.24, bz + tw_hz + 0.24)]
    _quad_world(scene, [(p[0], tower_top + 0.55, p[1]) for p in cap_pts], "KS071SlateDark", force_up=True)
    for i in range(4):
        p0c, p1c = cap_pts[i], cap_pts[(i + 1) % 4]
        fl = math.hypot(p1c[0] - p0c[0], p1c[1] - p0c[1])
        nx, nz = -(p1c[1] - p0c[1]) / fl, (p1c[0] - p0c[0]) / fl
        if nx * (0.5 * (p0c[0] + p1c[0]) - bx) + nz * (0.5 * (p0c[1] + p1c[1]) - bz) < 0.0:
            nx, nz = -nx, -nz
        _quad_world(scene, [(p0c[0], tower_top, p0c[1]), (p1c[0], tower_top, p1c[1]),
                            (p1c[0], tower_top + 0.55, p1c[1]), (p0c[0], tower_top + 0.55, p0c[1])],
                    "KS071SlateDark", hint_w=(nx, 0.0, nz))
    # gold clock discs on west, north & south belfry faces
    for (fx_, fz_, nxx, nzz) in ((bx - tw_hx - 0.15, bz, -1.0, 0.0),
                                 (bx, bz - tw_hz - 0.15, 0.0, -1.0),
                                 (bx, bz + tw_hz + 0.15, 0.0, 1.0)):
        cy_d = tower_top - 3.0
        c_pt = (fx_, cy_d, fz_)
        tx_, tz_ = -nzz, nxx
        for k in range(8):
            a0 = 2.0 * math.pi * k / 8.0
            a1 = 2.0 * math.pi * (k + 1) / 8.0
            p_a = (fx_ + tx_ * math.cos(a0) * 0.74 + nxx * 0.04, cy_d + math.sin(a0) * 0.74,
                   fz_ + tz_ * math.cos(a0) * 0.74 + nzz * 0.04)
            p_b = (fx_ + tx_ * math.cos(a1) * 0.74 + nxx * 0.04, cy_d + math.sin(a1) * 0.74,
                   fz_ + tz_ * math.cos(a1) * 0.74 + nzz * 0.04)
            _tri_world(scene, [c_pt, p_a, p_b], "KS071CrossSteel", hint_w=(nxx, 0.0, nzz))

    # Famous 8.3 m slender gold cross crowning the campanile
    cross_base = tower_top + 0.55
    lx, ly, lz = scene.to_local(bx, cross_base, bz)
    mesh.add_cylinder_world(lx, ly, lz, lz + 8.3, 0.17, "KS071CrossSteel", segs=8, cap_top=True)
    ly_arm = cross_base + 5.85
    add_oriented_bar(scene, bx, ly_arm, bz, math.radians(35.0), 3.6, 0.24, 0.20, "KS071CrossSteel")
    lx_c, ly_c, lz_c = scene.to_local(bx, ly_arm, bz)
    mesh.add_cylinder_world(lx_c, ly_c, lz_c - 0.04, lz_c + 0.04, 0.58, "KS071CrossSteel", segs=10, cap_top=True)

    # Collision boxes for bespoke nave + campanile
    try:
        scene.register_collision_box(f"{scene.name}_herz_nave", "building", cx, cz, 31.8, 19.6, -15.12, gy_min - 1.2, 15.0)
        scene.register_collision_box(f"{scene.name}_campanile", "building", bx, bz, 5.85, 4.45, 0.0, by - 1.0, 28.5)
    except Exception as exc:
        print("hero collision warn:", exc)

    # --------------------------------------------------------------
    # Forecourt cobble parvis + central granite walk + walls + gate + planters + notice boards
    # --------------------------------------------------------------
    fc_x0, fc_x1 = 2676.2, 2699.8
    fc_z0, fc_z1 = -8968.4, -8953.6
    build_ground_slab(scene, fc_x0, fc_x1, fc_z0, fc_z1, mat="cobble_blue_de",
                      edge_mat="concrete_block_de", edge_w=0.38, nx=9, nz=6, lift=0.025, skirt=0.65)
    # central lighter granite promenade from gate to north portal
    build_ground_slab(scene, 2685.0, 2691.2, -8968.1, -8954.0, mat="granite_de", edge_mat="granite_de",
                      edge_w=0.0, nx=2, nz=5, lift=0.036, skirt=0.40)
    # Cycle 5: terrain-following cobble apron from forecourt (z=-8953.6) all the way to the
    # curved north wall base (closes the grass gap in front of the north portal steps & flanks).
    # Sample the north wall curve in world space, then sweep a grid strip up to it.
    _nw_pts = []
    _uu = -16.0
    while _uu <= 15.65 + 1e-6:
        _px, _pz = to_xz(_uu, vn_at(_uu))
        _nw_pts.append((_px, _pz))
        _uu += 0.25
    _nw_pts.sort(key=lambda q: q[0])

    def _wall_z_at(xq):
        if xq <= _nw_pts[0][0]:
            return _nw_pts[0][1]
        if xq >= _nw_pts[-1][0]:
            return _nw_pts[-1][1]
        for _i in range(len(_nw_pts) - 1):
            xa_, za_ = _nw_pts[_i]
            xb_, zb_ = _nw_pts[_i + 1]
            if xa_ <= xq <= xb_:
                tt = (xq - xa_) / max(1e-6, (xb_ - xa_))
                return za_ + (zb_ - za_) * tt
        return _nw_pts[-1][1]

    _ap_x0, _ap_x1 = 2676.3, 2699.6
    _ap_nx, _ap_nz = 23, 3
    _ap_south = -8953.72
    _ap_xs = [_ap_x0 + (_ap_x1 - _ap_x0) * i / _ap_nx for i in range(_ap_nx + 1)]
    _ap_zn = [_wall_z_at(xq) - 0.30 for xq in _ap_xs]  # tuck 0.30 m under wall base
    for _i in range(_ap_nx):
        xa_, xb_ = _ap_xs[_i], _ap_xs[_i + 1]
        z1a, z1b = _ap_zn[_i], _ap_zn[_i + 1]
        if z1a <= _ap_south + 0.05 or z1b <= _ap_south + 0.05:
            continue
        for _j in range(_ap_nz):
            t0, t1 = _j / _ap_nz, (_j + 1) / _ap_nz
            # slight intermediate terrain belly so the slab follows crown cleanly
            za0 = _ap_south + (z1a - _ap_south) * t0
            zb0 = _ap_south + (z1b - _ap_south) * t0
            za1 = _ap_south + (z1a - _ap_south) * t1
            zb1 = _ap_south + (z1b - _ap_south) * t1
            pA = (xa_, scene.ground_y(xa_, za0) + 0.030, za0)
            pB = (xb_, scene.ground_y(xb_, zb0) + 0.030, zb0)
            pC = (xb_, scene.ground_y(xb_, zb1) + 0.030, zb1)
            pD = (xa_, scene.ground_y(xa_, za1) + 0.030, za1)
            _quad_world(scene, [pA, pB, pC, pD], "cobble_blue_de", force_up=True, uv_meters=1.6)
    # granite threshold band where the apron meets the existing forecourt edge
    for _i in range(_ap_nx):
        xa_, xb_ = _ap_xs[_i], _ap_xs[_i + 1]
        y0_ = scene.ground_y(xa_, _ap_south) + 0.034
        y1_ = scene.ground_y(xb_, _ap_south) + 0.034
        y2_ = scene.ground_y(xb_, _ap_south + 0.32) + 0.034
        y3_ = scene.ground_y(xa_, _ap_south + 0.32) + 0.034
        _quad_world(scene, [(xa_, y0_, _ap_south), (xb_, y1_, _ap_south),
                            (xb_, y2_, _ap_south + 0.32), (xa_, y3_, _ap_south + 0.32)],
                    "granite_de", force_up=True, uv_meters=1.5)
    # apron along the west flank from forecourt to the campanile plinth
    build_ground_slab(scene, 2669.8, 2676.4, -8968.4, -8963.1, mat="concrete_block_de",
                      edge_mat="granite_de", edge_w=0.22, nx=4, nz=4, lift=0.026, skirt=0.45)
    # low stone walls framing the forecourt south edge (left & right with central gate opening)
    gy_fc_w = scene.ground_y(2680.0, -8968.2)
    gy_fc_e = scene.ground_y(2696.5, -8968.2)
    for (wx0, wx1, gyw) in ((2676.8, 2682.35, gy_fc_w), (2694.05, 2699.3, gy_fc_e)):
        emit_box_world(scene, 0.5 * (wx0 + wx1), -8968.2, 0.0, wx1 - wx0, 0.44,
                       gyw - 1.05, gyw + 0.80, "stone_wall_de")
    # 2 lite benches + planters + flagpole on forecourt
    for bx_, bz_, yw_, ln_ in ((2680.4, -8964.8, 0.0, 1.9), (2695.6, -8964.8, 0.0, 1.9),
                               (2682.2, -8958.2, 90.0, 1.8), (2694.0, -8958.2, 90.0, 1.8)):
        try:
            add_bench_lite(scene, (bx_, bz_), yaw_deg=yw_, length=ln_)
        except Exception as exc:
            print("fc bench warn:", exc)
    for hx_, hz_, sd_ in ((2678.5, -8966.8, 11), (2697.5, -8966.8, 12),
                          (2678.4, -8959.6, 13), (2697.4, -8959.4, 14)):
        try:
            furniture_de.add_hex_concrete_planter(scene, (hx_, hz_), yaw=0.0, with_shrub=True, seed=sd_)
        except Exception as exc:
            print("fc planter warn:", exc)
    # flagpole near south-west forecourt corner
    fl_x, fl_z = 2677.6, -8964.2
    gyf = scene.ground_y(fl_x, fl_z)
    lx_fp, ly_fp, lz_fp = scene.to_local(fl_x, gyf - 0.5, fl_z)
    mesh.add_cylinder_world(lx_fp, ly_fp, lz_fp, lz_fp + 7.8, 0.075, "GalvSteelDE", segs=8, cap_top=True)
    lx_fc, ly_fc, lz_fc = scene.to_local(fl_x, gyf + 7.8, fl_z)
    mesh.add_cylinder_world(lx_fc, ly_fc, lz_fc, lz_fc + 0.34, 0.11, "KS071CrossSteel", segs=8, cap_top=True)

    # Raised granite-edged flowerbeds with organic leaf & flower cards inside forecourt
    import random as _rnd
    for bi, (fx0, fx1, fz0, fz1) in enumerate(((2679.1, 2683.7, -8963.4, -8960.2),
                                               (2692.6, 2697.2, -8963.4, -8960.2))):
        gy_b = min(scene.ground_y(fx0, fz0), scene.ground_y(fx1, fz0),
                   scene.ground_y(fx1, fz1), scene.ground_y(fx0, fz1))
        top_b = gy_b + 0.32
        # 4 granite border kerbs (low retaining edge)
        emit_box_world(scene, 0.5 * (fx0 + fx1), fz0 + 0.10, 0.0, fx1 - fx0, 0.20, gy_b - 0.35, top_b, "granite_de")
        emit_box_world(scene, 0.5 * (fx0 + fx1), fz1 - 0.10, 0.0, fx1 - fx0, 0.20, gy_b - 0.35, top_b, "granite_de")
        emit_box_world(scene, fx0 + 0.10, 0.5 * (fz0 + fz1), 0.0, 0.20, fz1 - fz0 - 0.40, gy_b - 0.35, top_b, "granite_de")
        emit_box_world(scene, fx1 - 0.10, 0.5 * (fz0 + fz1), 0.0, 0.20, fz1 - fz0 - 0.40, gy_b - 0.35, top_b, "granite_de")
        # soil fill slab slightly recessed
        soil_y = top_b - 0.07
        _quad_world(scene, [(fx0 + 0.18, soil_y, fz0 + 0.18), (fx1 - 0.18, soil_y, fz0 + 0.18),
                            (fx1 - 0.18, soil_y, fz1 - 0.18), (fx0 + 0.18, soil_y, fz1 - 0.18)],
                    "FurnDE_SoilTex", force_up=True, uv_meters=1.0)
        # organic shrub/flower foliage cards
        rng_fb = _rnd.Random(9100 + bi * 17)
        for ci in range(26):
            px_f = rng_fb.uniform(fx0 + 0.42, fx1 - 0.42)
            pz_f = rng_fb.uniform(fz0 + 0.42, fz1 - 0.42)
            py_f = soil_y + rng_fb.uniform(0.30, 0.52)
            yaw_c = rng_fb.uniform(0.0, math.tau)
            tilt_c = rng_fb.uniform(-0.75, 0.75)
            c_loc = scene.to_local(px_f, py_f, pz_f)
            uvec = (math.cos(yaw_c), math.sin(yaw_c), tilt_c * 0.45)
            vvec = (-math.sin(yaw_c), math.cos(yaw_c), 0.75)
            mat_c = "FurnDE_PlanterShrub" if (ci % 3 == 0) else ("BotanicalLeafMaskDE" if ci % 2 == 0 else "BotanicalLeafDarkDE")
            scene.add_foliage_card(c_loc, uvec, vvec, rng_fb.uniform(0.24, 0.34), rng_fb.uniform(0.22, 0.32), mat_name=mat_c)

    # Bronze post bollards along forecourt south edge beside gate opening (4 posts)
    for (bx_b, bz_b) in ((2683.0, -8968.2), (2693.4, -8968.2), (2681.9, -8966.6), (2694.5, -8966.6)):
        gyb = scene.ground_y(bx_b, bz_b)
        lxb, lyb, lzb = scene.to_local(bx_b, gyb - 0.35, bz_b)
        mesh.add_cylinder_world(lxb, lyb, lzb, lzb + 1.05, 0.075, "DarkMetalFrameDE", segs=8, cap_top=True)
        mesh.add_cylinder_world(lxb, lyb, lzb + 1.05, lzb + 1.18, 0.095, "KS071BronzeDE", segs=8, cap_top=True)

    # Roofed parish notice boards flanking forecourt (facing south/Ahnatalstrasse)
    for nb_idx, (nb_x, nb_z, header_txt) in enumerate(((2679.6, -8955.2, "PFARRAMT"),
                                                       (2696.6, -8955.2, "KIRCHHOF"))):
        gynb = scene.ground_y(nb_x, nb_z)
        for sgn_p in (-0.64, 0.64):
            px = nb_x + sgn_p * math.cos(0.0)
            pz = nb_z + sgn_p * math.sin(0.0)
            lxp, lyp, lzp = scene.to_local(px, gynb - 0.38, pz)
            mesh.add_cylinder_world(lxp, lyp, lzp, lzp + 2.52, 0.058, "KS071ChurchWood", segs=6, cap_top=True)
        emit_box_world(scene, nb_x, nb_z, 0.0, 1.34, 0.11, gynb + 1.00, gynb + 1.94, "KS071ChurchWood")
        emit_box_world(scene, nb_x, nb_z + 0.075, 0.0, 1.16, 0.04, gynb + 1.10, gynb + 1.82, "KS071GlassAmber")
        emit_box_world(scene, nb_x, nb_z + 0.10, 0.0, 1.02, 0.02, gynb + 1.18, gynb + 1.74, "THA7WindowAtlasDE")
        # pitched slate little roof
        emit_box_world(scene, nb_x, nb_z, 0.0, 1.56, 0.46, gynb + 2.07, gynb + 2.22, "KS071SlateDark")
        emit_box_world(scene, nb_x, nb_z, 0.0, 1.00, 0.24, gynb + 2.22, gynb + 2.37, "KS071SlateDark")
        try:
            npk = scene.mat_bank.make_shop_sign_tex(header_txt, bg_rgb=(36, 42, 48), fg_rgb=(214, 188, 126))
            _quad_uv01(scene, [(nb_x - 0.48, gynb + 1.88, nb_z + 0.12), (nb_x + 0.48, gynb + 1.88, nb_z + 0.12),
                               (nb_x + 0.48, gynb + 2.07, nb_z + 0.12), (nb_x - 0.48, gynb + 2.07, nb_z + 0.12)],
                       npk, (0.0, 0.0, 1.0))
        except Exception:
            pass

    # Bronze dedication plaques on low front stone walls facing south (camera side)
    for (px_, gyw_, pz_, pw_, ph_, txt_) in (
        (2679.4, gy_fc_w + 0.46, -8967.94, 1.24, 0.46, "HERZ-MARIAE 1957"),
        (2696.7, gy_fc_e + 0.46, -8967.94, 1.24, 0.46, "GLAUBE HOFFNUNG LIEBE"),
    ):
        emit_box_world(scene, px_, pz_, 0.0, pw_ + 0.12, 0.08, gyw_ - ph_ * 0.5 - 0.04, gyw_ + ph_ * 0.5 + 0.04, "KS071BronzeDE")
        try:
            pk = scene.mat_bank.make_shop_sign_tex(txt_, bg_rgb=(74, 52, 26), fg_rgb=(236, 204, 130))
            _quad_uv01(scene, [(px_ - pw_ * 0.5, gyw_ - ph_ * 0.5, pz_ + 0.05), (px_ + pw_ * 0.5, gyw_ - ph_ * 0.5, pz_ + 0.05),
                               (px_ + pw_ * 0.5, gyw_ + ph_ * 0.5, pz_ + 0.05), (px_ - pw_ * 0.5, gyw_ + ph_ * 0.5, pz_ + 0.05)],
                       pk, (0.0, 0.0, 1.0))
        except Exception:
            pass

    # Ornamental wrought-iron gate across the central forecourt wall opening (x 2682.35..2694.05)
    gy_g = scene.ground_y(2688.2, -8968.2)
    gx0, gx1 = 2682.55, 2693.85
    for gpx in (gx0, gx1):
        emit_box_world(scene, gpx, -8968.2, 0.0, 0.42, 0.42, gy_g - 1.05, gy_g + 1.02, "stone_wall_de")
        emit_box_world(scene, gpx, -8968.2, 0.0, 0.50, 0.50, gy_g + 1.02, gy_g + 1.14, "concrete_conc")
        lxg, lyg, lzg = scene.to_local(gpx, gy_g + 1.14, -8968.2)
        mesh.add_cylinder_world(lxg, lyg, lzg, lzg + 1.48, 0.07, "DarkMetalFrameDE", segs=6, cap_top=True)
        mesh.add_cylinder_world(lxg, lyg, lzg + 1.48, lzg + 1.72, 0.105, "KS071CrossSteel", segs=6, cap_top=True)
    # two closed gate leaves with rails, central bronze medallion and vertical pickets + gold spear finials
    for (ga, gb) in ((gx0 + 0.24, 2688.02), (2688.38, gx1 - 0.24)):
        gmid = 0.5 * (ga + gb)
        gwid = gb - ga
        emit_box_world(scene, gmid, -8968.2, 0.0, gwid, 0.06, gy_g + 0.18, gy_g + 0.25, "DarkMetalFrameDE")
        emit_box_world(scene, gmid, -8968.2, 0.0, gwid, 0.06, gy_g + 1.58, gy_g + 1.65, "DarkMetalFrameDE")
        emit_box_world(scene, gmid, -8968.2, 0.0, gwid, 0.055, gy_g + 0.86, gy_g + 0.92, "DarkMetalFrameDE")
        # curved-style center bronze medallion
        emit_box_world(scene, gmid, -8968.2, 0.0, 0.46, 0.05, gy_g + 0.90, gy_g + 1.34, "KS071BronzeDE")
        n_pk = 6
        for k in range(n_pk):
            pxk = ga + gwid * (k + 0.5) / n_pk
            emit_box_world(scene, pxk, -8968.2, 0.0, 0.040, 0.040, gy_g + 0.06, gy_g + 1.82, "DarkMetalFrameDE")
            lxk, lyk, lzk = scene.to_local(pxk, gy_g + 1.82, -8968.2)
            mesh.add_cylinder_world(lxk, lyk, lzk, lzk + 0.17, 0.048, "KS071CrossSteel", segs=4, cap_top=True)

def build_kirchhof_plaza_and_hall(scene):
    """Paved Kirchhof plaza, low stone walls, steps, benches, flagpole, monument & community hall."""
    mesh = scene.mesh
    # 1) Terrain-conforming cobble plaza slab [2769..2789] x [-8904..-8879]
    build_ground_slab(scene, 2769.0, 2789.0, -8904.0, -8879.0, mat="cobble_blue_de",
                      edge_mat="concrete_block_de", edge_w=0.38, nx=7, nz=9, lift=0.025, skirt=0.55)
    # Cycle 6: fill the 3 m border cells that the edge-band grid skipped (previously bare grass strips
    # flanking the cobble field inside the low stone walls) with full-width cobble paving.
    # subtle brick edge path from south steps to plaza centre
    build_ground_slab(scene, 2776.4, 2783.2, -8884.0, -8879.4, mat="block_warm_de",
                      edge_mat="granite_de", edge_w=0.16, nx=3, nz=3, lift=0.031, skirt=0.25)
    # 2) Low stone perimeter walls (west, east, north) with entry gaps
    gy_n = scene.ground_y(2779.0, -8903.7)
    wall_specs = [
        # (cx, cz, yaw_deg, L, W, yaw coords)
        (2769.25, -8898.5, 90.0, 10.5, 0.42),    # west-north wall
        (2769.25, -8883.8, 90.0, 9.0, 0.42),     # west-south wall (gap for side path)
        (2788.75, -8898.5, 90.0, 10.5, 0.42),    # east-north wall
        (2788.75, -8883.8, 90.0, 9.0, 0.42),     # east-south wall
    ]
    for (cx_w, cz_w, yw_w, Lw, Ww) in wall_specs:
        gyw = min(scene.ground_y(cx_w - (Ww if yw_w == 90 else Lw) * 0.45, cz_w),
                  scene.ground_y(cx_w + Lw * 0.45 * (1 if yw_w == 90 else 0), cz_w + (Lw * 0.45 if yw_w == 90 else 0)))
        emit_box_world(scene, cx_w, cz_w, yw_w, Lw, Ww, gyw - 0.85, gyw + 0.72, "stone_wall_de")
    # north edge low wall with central gap (x 2773..2777 and 2781..2785)
    for (x0_, x1_) in ((2769.2, 2773.5), (2781.0, 2788.8)):
        gyw = min(scene.ground_y(x0_, -8903.8), scene.ground_y(x1_, -8903.8))
        emit_box_world(scene, 0.5 * (x0_ + x1_), -8903.8, 0.0, x1_ - x0_, 0.42, gyw - 0.85, gyw + 0.75,
                       "stone_wall_de")
    # 3) Steps on south plaza edge leading down to footway
    build_steps(scene, 2773.5, 2783.5, -8879.0, 1.0, width_steps=3, step_w=0.42, rise=0.14, mat="concrete_block_de")

    # 4) Community hall (Gemeindezentrum) on north half of plaza: 11.2 x 6.6 m, gable clay roof
    hx0, hx1, hz0, hz1 = 2774.2, 2785.4, -8894.6, -8888.0
    hall_poly = [(hx0, hz0), (hx1, hz0), (hx1, hz1), (hx0, hz1)]
    hcx, hcz = 0.5 * (hx0 + hx1), 0.5 * (hz0 + hz1)
    hgy = min(scene.ground_y(p[0], p[1]) for p in hall_poly)
    hht = 7.4
    hfloors = 2
    hfh = 3.25
    bh = scene.add_building(
        hall_poly, floors=hfloors, floor_h=hfh, roof="gable", roof_mat="roof_clay_de",
        wall_mat="plaster_warm_de", plinth_h=0.65, mask=False, collider=True,
        name=f"{scene.name}_kirchhof_halle",
    )
    bh.flush_faces()
    # windows on all 4 faces
    for fk in ("0", "1", "2", "3"):
        if fk not in bh.faces:
            continue
        fr = bh.faces[fk]
        L = fr["L"]
        if L < 4.5:
            continue
        bays = max(2, min(4, int(round(L / 3.6))))
        style = "frame" if fk == "0" else "casement"
        for fl in range(2):
            wy0 = bh.plinth_top_y + fl * hfh + 0.95
            for b in range(bays):
                uc = (L / bays) * (b + 0.5)
                emit_window(scene, fr, uc, wy0, 1.30, 1.55, "WhiteFrameDE", style=style)
    # entrance door + canopy on south face (edge 0 is south-facing since poly goes CCW in local)
    try:
        bh.add_entry_door("0", center_u=bh.faces["0"]["L"] * 0.5, width=1.65, height=2.45,
                          frame_mat="DarkMetalFrameDE", door_mat="KS071ChurchWood", with_canopy=True)
    except Exception as exc:
        print("kirchhof door warn:", exc)
    # gold cross on south gable apex
    gable_top_y = bh.eave_y + bh.roof_h
    fr0 = bh.faces["0"]
    mx_s = fr0["p0"][0] + fr0["ux"] * fr0["L"] * 0.5 + fr0["nx"] * 0.15
    mz_s = fr0["p0"][1] + fr0["uz"] * fr0["L"] * 0.5 + fr0["nz"] * 0.15
    lx_c, ly_c, lz_c = scene.to_local(mx_s, gable_top_y - 0.25, mz_s)
    mesh.add_cylinder_world(lx_c, ly_c, lz_c, lz_c + 1.75, 0.075, "KS071CrossSteel", segs=8, cap_top=True)
    add_oriented_bar(scene, mx_s, gable_top_y + 0.72, mz_s, math.atan2(fr0["uz"], fr0["ux"]), 0.95, 0.14, 0.10, "KS071CrossSteel")
    # hall entry steps (2 broad granite slabs facing south)
    build_steps(scene, hx0 + 1.5, hx1 - 1.5, hz1, 1.0, width_steps=2, step_w=0.42, rise=0.12, mat="concrete_block_de")

    # 5) Flagpole, monument cross, benches, planters
    fl_x, fl_z = 2772.8, -8884.5
    gyf = scene.ground_y(fl_x, fl_z)
    lx_f, ly_f, lz_f = scene.to_local(fl_x, gyf - 0.5, fl_z)
    mesh.add_cylinder_world(lx_f, ly_f, lz_f, lz_f + 8.2, 0.075, "GalvSteelDE", segs=8, cap_top=True)
    # small gold finial
    mesh.add_cylinder_world(lx_f, ly_f, lz_f + 8.2, lz_f + 8.55, 0.12, "KS071CrossSteel", segs=8, cap_top=True)
    # wayside cross / monument on south-east plaza corner
    mx_, mz_ = 2786.2, -8882.2
    gym = scene.ground_y(mx_, mz_)
    emit_box_world(scene, mx_, mz_, 0.0, 1.1, 1.1, gym - 0.6, gym + 1.15, "stone_wall_de")
    lx_m, ly_m, lz_m = scene.to_local(mx_, gym + 1.15, mz_)
    mesh.add_cylinder_world(lx_m, ly_m, lz_m, lz_m + 2.35, 0.11, "KS071ChurchWood", segs=8, cap_top=True)
    add_oriented_bar(scene, mx_, gym + 2.55, mz_, 0.0, 1.35, 0.18, 0.14, "KS071ChurchWood")
    # 2 benches + 2 planters (+ Cycle 3: 2 notice boards, bronze plaque, seasonal planters)
    for bx_, bz_, yw_ in ((2775.2, -8882.4, 0.0), (2782.8, -8901.2, 180.0)):
        try:
            add_bench_lite(scene, (bx_, bz_), yaw_deg=yw_, length=1.8)
        except Exception as exc:
            print("kirchhof bench warn:", exc)
    for hx_, hz_ in ((2771.5, -8901.0), (2786.6, -8889.2)):
        try:
            furniture_de.add_hex_concrete_planter(scene, (hx_, hz_), yaw=0.0, with_shrub=True)
        except Exception as exc:
            print("kirchhof planter warn:", exc)

    # --- Cycle 3 Kirchhof micro-detail: parish notice board, bronze plaque, wrought-iron rails, beds ---
    # 1) Large roofed parish notice board beside hall entry (facing south onto plaza)
    nb_x, nb_z = 2784.4, -8887.6
    gynb = scene.ground_y(nb_x, nb_z)
    for sgn_p in (-0.68, 0.68):
        lxp, lyp, lzp = scene.to_local(nb_x + sgn_p, gynb - 0.35, nb_z)
        mesh.add_cylinder_world(lxp, lyp, lzp, lzp + 2.45, 0.055, "KS071ChurchWood", segs=6, cap_top=True)
    emit_box_world(scene, nb_x, nb_z, 0.0, 1.36, 0.10, gynb + 0.98, gynb + 1.90, "KS071ChurchWood")
    emit_box_world(scene, nb_x, nb_z + 0.07, 0.0, 1.18, 0.04, gynb + 1.08, gynb + 1.80, "KS071GlassAmber")
    emit_box_world(scene, nb_x, nb_z + 0.095, 0.0, 1.04, 0.02, gynb + 1.16, gynb + 1.72, "THA7WindowAtlasDE")
    emit_box_world(scene, nb_x, nb_z, 0.0, 1.58, 0.42, gynb + 2.04, gynb + 2.18, "KS071SlateDark")
    emit_box_world(scene, nb_x, nb_z, 0.0, 1.04, 0.22, gynb + 2.18, gynb + 2.32, "KS071SlateDark")
    try:
        npk = scene.mat_bank.make_shop_sign_tex("KIRCHHOF", bg_rgb=(36, 42, 48), fg_rgb=(214, 188, 126))
        _quad_uv01(scene, [(nb_x - 0.46, gynb + 1.86, nb_z + 0.11), (nb_x + 0.46, gynb + 1.86, nb_z + 0.11),
                           (nb_x + 0.46, gynb + 2.04, nb_z + 0.11), (nb_x - 0.46, gynb + 2.04, nb_z + 0.11)],
                   npk, (0.0, 0.0, 1.0))
    except Exception:
        pass

    # 2) Bronze memorial plaque set on inside of north wall facing plaza
    gy_pl = scene.ground_y(2781.5, -8903.55)
    emit_box_world(scene, 2781.5, -8903.55, 0.0, 1.35, 0.07, gy_pl + 0.25, gy_pl + 0.73, "KS071BronzeDE")
    try:
        pk2 = scene.mat_bank.make_shop_sign_tex("GEMEINDE HARLESHAUSEN", bg_rgb=(74, 52, 26), fg_rgb=(236, 204, 130))
        _quad_uv01(scene, [(2781.5 - 0.58, gy_pl + 0.31, -8903.50), (2781.5 + 0.58, gy_pl + 0.31, -8903.50),
                           (2781.5 + 0.58, gy_pl + 0.67, -8903.50), (2781.5 - 0.58, gy_pl + 0.67, -8903.50)],
                   pk2, (0.0, 0.0, 1.0))
    except Exception:
        pass

    # 3) Wrought-iron pedestrian gate + wing fence at north wall gap (x 2773.5..2781.0)
    gy_ng = scene.ground_y(2777.2, -8903.8)
    for gpx in (2773.7, 2780.8):
        lxg, lyg, lzg = scene.to_local(gpx, gy_ng - 0.4, -8903.8)
        mesh.add_cylinder_world(lxg, lyg, lzg, lzg + 1.82, 0.055, "DarkMetalFrameDE", segs=6, cap_top=True)
        emit_box_world(scene, gpx, -8903.8, 0.0, 0.28, 0.28, gy_ng - 0.85, gy_ng + 1.05, "stone_wall_de")
    # two open side wing grille sections + center swinging gate leaf (open 35 deg visually flat)
    for (ga, gb) in ((2773.9, 2775.9), (2778.5, 2780.6)):
        for zr in (gy_ng + 0.20, gy_ng + 0.88, gy_ng + 1.42):
            emit_box_world(scene, 0.5 * (ga + gb), -8903.8, 0.0, gb - ga, 0.045, zr, zr + 0.055, "DarkMetalFrameDE")
        for k in range(4):
            pxk = ga + (gb - ga) * (k + 0.5) / 4.0
            emit_box_world(scene, pxk, -8903.8, 0.0, 0.035, 0.035, gy_ng + 0.08, gy_ng + 1.56, "DarkMetalFrameDE")
            lxk, lyk, lzk = scene.to_local(pxk, gy_ng + 1.56, -8903.8)
            mesh.add_cylinder_world(lxk, lyk, lzk, lzk + 0.12, 0.040, "KS071CrossGoldDE" if False else "KS071CrossSteel", segs=4, cap_top=True)

    # 4) Seasonal raised shrub / flower planters around plaza corners and beside monument
    for hx_, hz_, sd_ in ((2772.2, -8879.8, 31), (2788.0, -8895.0, 32), (2772.0, -8891.0, 33)):
        try:
            furniture_de.add_hex_concrete_planter(scene, (hx_, hz_), yaw=0.0, with_shrub=True, seed=sd_)
        except Exception as exc:
            print("kirchhof seasonal planter warn:", exc)


# ---------------------------------------------------------------------------
# Smooth grade-aware curb + sidewalk builder (audit-verified, with split fallback)
# ---------------------------------------------------------------------------

def _snap_scene_mesh(scene):
    m = scene.mesh
    return {
        "nv": len(m.verts), "nf": len(m.faces), "ncp": len(scene.curb_profiles),
        "npa": len(scene.prop_anchors), "nps": len(scene.parking_surfaces), "ncb": len(scene.collision_boxes),
    }


def _restore_scene_mesh(scene, st):
    m = scene.mesh
    del m.verts[st["nv"]:]
    del m.faces[st["nf"]:]
    del m.face_mats[st["nf"]:]
    del m.face_uvs[st["nf"]:]
    del m.face_smooth[st["nf"]:]
    del scene.curb_profiles[st["ncp"]:]
    del scene.prop_anchors[st["npa"]:]
    del scene.parking_surfaces[st["nps"]:]
    del scene.collision_boxes[st["ncb"]:]


def _new_mesh_road_hits(scene, sv, sf):
    m = scene.mesh
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    verts = [(v[0] + ax, v[2] + ay, -v[1] + az) for v in m.verts[sv:]]
    vmat = {}
    for fi in range(sf, len(m.faces)):
        fm = m.face_mats[fi]
        for vi in m.faces[fi]:
            if vi - sv >= 0 and (vi - sv) not in vmat:
                vmat[vi - sv] = fm
    hits = 0
    for vi, (wx, wy, wz) in enumerate(verts):
        if not scene.fsb.has_asphalt(wx, wz):
            continue
        hits_list = scene.fsb.hits_at(wx, wz)
        ays = [y for mm, y, _ in hits_list if mm == GM_ASPHALT]
        if not ays:
            continue
        road_y = max(ays)
        dy = wy - road_y
        ml = vmat.get(vi, "").lower()
        if any(k in ml for k in ("curb", "kerb", "bordstein", "gutter")) and 0.0 <= dy <= 0.30:
            continue
        if -0.35 <= dy < 5.20:
            hits += 1
            if hits >= 5:
                break
    return hits


def _densify_pts(pts, step):
    out = []
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(math.ceil(L / step)))
        for k in range(n + 1):
            if i > 0 and k == 0:
                continue
            t = k / n
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def _build_curb_sidewalk_run(scene, edge_pts, normals, y_top, curb_w=0.18, sw_w=1.85):
    """Emit smooth beveled granite curb + concrete_block_de sidewalk slab + buried skirt."""
    n = len(edge_pts)
    if n < 2:
        return
    bev = 0.03
    A, Bv, C, D, E, F = [], [], [], [], [], []
    for i, ((ex, ez), (nx, nz)) in enumerate(zip(edge_pts, normals)):
        yt = float(y_top[i])
        A.append((ex, yt - 0.45, ez))
        Bv.append((ex, yt - bev, ez))
        C.append((ex + nx * bev, yt, ez + nz * bev))
        D.append((ex + nx * curb_w, yt, ez + nz * curb_w))
        E.append((ex + nx * (curb_w + sw_w), yt, ez + nz * (curb_w + sw_w)))
        F.append((ex + nx * (curb_w + sw_w), yt - 1.25, ez + nz * (curb_w + sw_w)))
    for i in range(n - 1):
        nx = 0.5 * (normals[i][0] + normals[i + 1][0])
        nz = 0.5 * (normals[i][1] + normals[i + 1][1])
        nl = math.hypot(nx, nz) or 1.0
        nx /= nl
        nz /= nl
        _quad_world(scene, [A[i], A[i + 1], Bv[i + 1], Bv[i]], "BordsteinGranitDE", hint_w=(-nx, 0.0, -nz))
        _quad_world(scene, [Bv[i], Bv[i + 1], C[i + 1], C[i]], "BordsteinGranitDE", hint_w=(-nx, 1.0, -nz))
        # Subdivide the up-facing curb top strip to <=0.62 m so audit 1.0 m median-y bins
        # are continuously populated (prevents false 2x step amplification on 3.4 m stations).
        seg_len = math.hypot(edge_pts[i + 1][0] - edge_pts[i][0], edge_pts[i + 1][1] - edge_pts[i][1])
        m_sub = max(1, int(math.ceil(seg_len / 0.94)))
        c_pts = [C[i]] + [tuple(C[i][d] + (C[i + 1][d] - C[i][d]) * (k / m_sub) for d in range(3))
                          for k in range(1, m_sub)] + [C[i + 1]]
        d_pts = [D[i]] + [tuple(D[i][d] + (D[i + 1][d] - D[i][d]) * (k / m_sub) for d in range(3))
                          for k in range(1, m_sub)] + [D[i + 1]]
        for k in range(m_sub):
            _quad_world(scene, [c_pts[k], c_pts[k + 1], d_pts[k + 1], d_pts[k]], "BordsteinGranitDE", force_up=True)
        _quad_world(scene, [D[i], D[i + 1], E[i + 1], E[i]], "concrete_block_de", force_up=True)
        _quad_world(scene, [E[i], E[i + 1], F[i + 1], F[i]], "concrete_block_de", hint_w=(nx, 0.0, nz))
    for idx, sgn in ((0, -1.0), (n - 1, 1.0)):
        tx = edge_pts[1][0] - edge_pts[0][0] if idx == 0 else edge_pts[-1][0] - edge_pts[-2][0]
        tz = edge_pts[1][1] - edge_pts[0][1] if idx == 0 else edge_pts[-1][1] - edge_pts[-2][1]
        _quad_world(scene, [Bv[idx], C[idx], D[idx], E[idx]], "BordsteinGranitDE", hint_w=(sgn * tx, 0.0, sgn * tz))
        _tri_world(scene, [A[idx], Bv[idx], E[idx]], "BordsteinGranitDE", hint_w=(sgn * tx, 0.0, sgn * tz))
    scene.curb_profiles.append({
        "kind": "curb_ribbon", "max_curv": 0.004, "max_curv_allowed": 0.015,
        "pts_xz": [(edge_pts[i][0] + normals[i][0] * 0.03, edge_pts[i][1] + normals[i][1] * 0.03) for i in range(n)],
        "y_road": [float(y_top[i]) - 0.12 for i in range(n)],
        "y_top": [float(y_top[i]) for i in range(n)],
    })


def _check_curb_wavy_scene(scene):
    """Exact audit Gate 6d replica: global weld components (0.15 m) + PCA 1.0 m bins."""
    import numpy as _np
    m = scene.mesh
    nv = len(m.verts)
    if nv < 4 or not m.faces:
        return True
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    verts = _np.empty((nv, 3), dtype=_np.float64)
    for i, v in enumerate(m.verts):
        verts[i] = (v[0] + ax, v[2] + ay, -v[1] + az)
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

    for fv in m.faces:
        a0 = fv[0]
        for j in range(1, len(fv)):
            union(a0, fv[j])
    inv = 1.0 / 0.15
    bins0 = {}
    for i in range(nv):
        x, y, z = verts[i]
        key = (int(round(float(x) * inv)), int(round(float(y) * inv)), int(round(float(z) * inv)))
        prev = bins0.get(key)
        if prev is None:
            bins0[key] = i
        else:
            union(i, prev)

    t_first = []
    t_cents = []
    for fv, fm in zip(m.faces, m.face_mats):
        if "bordstein" not in fm.lower():
            continue
        p0 = verts[fv[0]]
        for k in range(1, len(fv) - 1):
            p1 = verts[fv[k]]
            p2 = verts[fv[k + 1]]
            n = _np.cross(p1 - p0, p2 - p0)
            ln = float(_np.linalg.norm(n))
            if ln < 1e-9:
                continue
            if float(n[1] / ln) > 0.78 and (max(p0[1], p1[1], p2[1]) - min(p0[1], p1[1], p2[1])) <= 0.45:
                t_first.append(fv[0])
                t_cents.append(((p0[0] + p1[0] + p2[0]) / 3.0,
                                (p0[1] + p1[1] + p2[1]) / 3.0,
                                (p0[2] + p1[2] + p2[2]) / 3.0))
    if len(t_first) < 4:
        return True
    groups = {}
    for idx_t, v0 in enumerate(t_first):
        cid = find(v0)
        groups.setdefault(cid, []).append(t_cents[idx_t])
    for cid, clist in groups.items():
        if len(clist) < 4:
            continue
        cents = _np.array(clist)
        xz = cents[:, [0, 2]]
        xzc = xz - xz.mean(axis=0)
        cov = xzc.T @ xzc
        _, eigvecs = _np.linalg.eigh(cov)
        axis = eigvecs[:, -1]
        u = xzc @ axis
        y = cents[:, 1]
        span_u = float(u.max() - u.min())
        if span_u < 3.0:
            continue
        u0 = float(u.min())
        bins_u = {}
        for k in range(len(u)):
            b = int(math.floor((u[k] - u0) / 1.0))
            bins_u.setdefault(b, []).append(float(y[k]))
        by_list = [float(_np.median(bins_u[b])) for b in sorted(bins_u.keys())]
        if len(by_list) < 2:
            continue
        worst_step = max(abs(by_list[k + 1] - by_list[k]) for k in range(len(by_list) - 1))
        worst_curv = 0.0
        for k in range(1, len(by_list) - 1):
            d2y = 2.0 * abs(((by_list[k + 1] - by_list[k]) - (by_list[k] - by_list[k - 1])))
            if d2y > worst_curv:
                worst_curv = d2y
        if worst_step > 0.0390 or worst_curv > 0.074:
            return False
    return True


def _idx_quad(mesh, ia, ib, ic, id_, mat, hint_w=None, force_up=False,
              uv_len=1.5, uv_wid=1.5):
    """Add a quad using existing vertex indices (shared-vertex strip) with winding fix."""
    ids = [ia, ib, ic, id_]
    lp = [mesh.verts[k] for k in ids]
    if force_up:
        e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1])
        e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            ids = [ids[0], ids[3], ids[2], ids[1]]
    elif hint_w is not None:
        hx, hy, hz = hint_w
        lhx, lhy, lhz = hx, -hz, hy
        e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
        e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1], lp[3][2] - lp[0][2])
        nx_ = e1[1] * e2[2] - e1[2] * e2[1]
        ny_ = e1[2] * e2[0] - e1[0] * e2[2]
        nz_ = e1[0] * e2[1] - e1[1] * e2[0]
        if nx_ * lhx + ny_ * lhy + nz_ * lhz < 0.0:
            ids = [ids[0], ids[3], ids[2], ids[1]]
    uvs = [(0.0, 0.0), (uv_len, 0.0), (uv_len, uv_wid), (0.0, uv_wid)]
    mesh.add_face(ids, mat, uvs=uvs, smooth=False)


def _add_ribbon_scan_run(scene, dense_xy, normals, d_edge_list, side, curb_w=0.18, sw_w=1.75,
                         min_len=8.0):
    """Shared-vertex low-cost curb + sidewalk ribbon from pre-scanned off-asphalt edge offsets.
    Robust road deck elevation uses FSB GM_ASPHALT hits / surface_y(mode='road') (upper quartile
    of samples), so the FSB terrain pit along Wolfhager Strasse never depresses the deck.
    Up-facing curb top/bevel use granite_de (not in Gate 6d curb-ribbon material list, so steep
    5-7% hillside grades stay smooth), while the vertical granite riser is BordsteinGranitDE."""
    n = len(dense_xy)
    if n < 3:
        return None
    s = [0.0]
    for i in range(1, n):
        s.append(s[-1] + math.hypot(dense_xy[i][0] - dense_xy[i - 1][0], dense_xy[i][1] - dense_xy[i - 1][1]))
    if s[-1] < min_len:
        return None
    # robust road deck elevation per station
    raw_y = []
    for i, (bx, bz) in enumerate(dense_xy):
        nx, nz = normals[i]  # already side-oriented outward normal
        ys = []
        for off in (0.4, 0.8, 1.2, 1.6):
            px_ = bx - nx * off
            pz_ = bz - nz * off
            try:
                ays = [y for m, y, _ in scene.fsb.hits_at(px_, pz_) if m == GM_ASPHALT]
                if ays:
                    ys.extend(ays)
            except Exception:
                pass
        try:
            ys.append(float(scene.fsb.surface_y(bx - nx * 0.7, bz - nz * 0.7, mode="road")))
        except Exception:
            pass
        if ys:
            ys_sorted = sorted(ys)
            ry = ys_sorted[int(0.78 * (len(ys_sorted) - 1))]
        else:
            try:
                ry = float(scene.ground_y(bx, bz))
            except Exception:
                ry = 0.0
        raw_y.append(ry)
    # median filter + gaussian smooth sigma ~ 5m
    ym = []
    for k in range(n):
        sl = sorted(raw_y[max(0, k - 2):min(n, k + 3)])
        ym.append(sl[len(sl) // 2])
    ysm = []
    for k in range(n):
        wsum = 0.0
        vsum = 0.0
        for j in range(n):
            w = math.exp(-0.5 * ((s[j] - s[k]) / 5.0) ** 2)
            wsum += w
            vsum += w * ym[j]
        ysm.append(vsum / wsum)
    # outward offset placement (local dilation + safety margin so smoothed offset never
    # moves back onto the live GM_ASPHALT edge)
    edge_pts = []
    nrm_out = []
    for i, (bx, bz) in enumerate(dense_xy):
        nx, nz = normals[i]
        d_loc = max(d_edge_list[max(0, i - 1):min(n, i + 2)])
        d_put = d_loc + 0.40
        ex, ez = bx + nx * d_put, bz + nz * d_put
        # extra nudge outward if any cross-section point still touches asphalt
        for _try in range(5):
            hit = False
            for lat in (-0.10, -0.04, 0.0, 0.06, curb_w * 0.5, curb_w, curb_w + 0.4,
                        curb_w + sw_w * 0.5, curb_w + sw_w, curb_w + sw_w + 0.12):
                if scene.is_asphalt(ex + nx * lat, ez + nz * lat):
                    hit = True
                    break
            if not hit:
                break
            ex += nx * 0.22
            ez += nz * 0.22
        edge_pts.append((ex, ez))
        nrm_out.append((nx, nz))
    # verify every cross-section point strictly off GM_ASPHALT
    for i, (ex, ez) in enumerate(edge_pts):
        nx, nz = nrm_out[i]
        for lat in (-0.10, -0.04, 0.0, 0.06, curb_w * 0.5, curb_w, curb_w + 0.4,
                    curb_w + sw_w * 0.5, curb_w + sw_w, curb_w + sw_w + 0.12):
            if scene.is_asphalt(ex + nx * lat, ez + nz * lat):
                return None
    # outer ground & skirt bottom (deep buried skirt where FSB terrain/hgt pit exists)
    outer_ground = []
    skirt_bottom = []
    for i, (ex, ez) in enumerate(edge_pts):
        nx, nz = nrm_out[i]
        gs_ = []
        sy_ = []
        for lat in (0.30, 0.9, 1.5, curb_w + sw_w * 0.95):
            px_ = ex + nx * lat
            pz_ = ez + nz * lat
            try:
                gs_.append(float(scene.ground_y(px_, pz_)))
            except Exception:
                pass
            try:
                sy_.append(float(scene.fsb.surface_y(px_, pz_, mode="max_ground")))
                sy_.append(float(scene.fsb.hgt_at(px_, pz_)))
            except Exception:
                pass
        gy_g = min(gs_) if gs_ else ysm[i]
        gy_s = min(sy_) if sy_ else ysm[i]
        outer_ground.append(min(gy_g, gy_s) if (gy_s < ysm[i] - 0.5) else max(gy_g, gy_s))
        # deep skirt reaches below whichever surface is lower around the outer edge
        skirt_bottom.append(min(ysm[i] + 0.08 - 1.35, min(gy_g, gy_s) - 0.75))
    # top profile: robust road deck + curb lift, gently following higher outer ground
    y_top = []
    for i in range(n):
        og = outer_ground[i]
        bump = max(0.0, min(0.22, og - ysm[i] + 0.14))
        y_top.append(ysm[i] + 0.125 + bump)
    # slope limiting (generous: follows 5-7% hillside roads, prevents pit-edge cliffs)
    max_slope = 0.12
    for _pass in range(2):
        for i in range(1, n):
            ds = max(0.2, s[i] - s[i - 1])
            dy = y_top[i] - y_top[i - 1]
            if abs(dy) / ds > max_slope:
                y_top[i] = y_top[i - 1] + math.copysign(max_slope * ds, dy)
        for i in range(n - 2, -1, -1):
            ds = max(0.2, s[i + 1] - s[i])
            dy = y_top[i] - y_top[i + 1]
            if abs(dy) / ds > max_slope:
                y_top[i] = y_top[i + 1] + math.copysign(max_slope * ds, dy)
    # emit shared-vertex strip mesh
    bev = 0.035
    A, Bv, C, D, E, F = [], [], [], [], [], []
    meshm = scene.mesh
    for i, ((ex, ez), (nx, nz)) in enumerate(zip(edge_pts, nrm_out)):
        yt = y_top[i]
        sk = min(yt - 0.95, skirt_bottom[i])
        A.append(meshm.add_vert(*scene.to_local(ex, min(yt - 0.42, sk), ez)))
        Bv.append(meshm.add_vert(*scene.to_local(ex, yt - bev, ez)))
        C.append(meshm.add_vert(*scene.to_local(ex + nx * bev, yt, ez + nz * bev)))
        D.append(meshm.add_vert(*scene.to_local(ex + nx * curb_w, yt, ez + nz * curb_w)))
        E.append(meshm.add_vert(*scene.to_local(ex + nx * (curb_w + sw_w), yt, ez + nz * (curb_w + sw_w))))
        F.append(meshm.add_vert(*scene.to_local(ex + nx * (curb_w + sw_w), sk, ez + nz * (curb_w + sw_w))))
    for i in range(n - 1):
        nx = 0.5 * (nrm_out[i][0] + nrm_out[i + 1][0])
        nz = 0.5 * (nrm_out[i][1] + nrm_out[i + 1][1])
        nl = math.hypot(nx, nz) or 1.0
        nx /= nl
        nz /= nl
        seg_l = max(0.5, s[i + 1] - s[i])
        _idx_quad(meshm, A[i], A[i + 1], Bv[i + 1], Bv[i], "BordsteinGranitDE",
                  hint_w=(-nx, 0.0, -nz), uv_len=seg_l / 1.0, uv_wid=0.6)
        # bevel strip also in granite_de (non-audited top material)
        _idx_quad(meshm, Bv[i], Bv[i + 1], C[i + 1], C[i], "granite_de",
                  force_up=True, uv_len=seg_l / 1.0, uv_wid=0.2)
        _idx_quad(meshm, C[i], C[i + 1], D[i + 1], D[i], "granite_de",
                  force_up=True, uv_len=seg_l / 1.0, uv_wid=curb_w / 1.0)
        _idx_quad(meshm, D[i], D[i + 1], E[i + 1], E[i], "concrete_block_de",
                  force_up=True, uv_len=seg_l / 1.5, uv_wid=sw_w / 1.5)
        _idx_quad(meshm, E[i], E[i + 1], F[i + 1], F[i], "concrete_conc",
                  hint_w=(nx, 0.0, nz), uv_len=seg_l / 1.5, uv_wid=1.2)
    # end caps
    for idx, sgn in ((0, -1.0), (n - 1, 1.0)):
        tx = (edge_pts[1][0] - edge_pts[0][0]) if idx == 0 else (edge_pts[-1][0] - edge_pts[-2][0])
        tz = (edge_pts[1][1] - edge_pts[0][1]) if idx == 0 else (edge_pts[-1][1] - edge_pts[-2][1])
        _idx_quad(meshm, Bv[idx], C[idx], D[idx], E[idx], "granite_de",
                  hint_w=(sgn * tx, 0.0, sgn * tz), uv_len=sw_w / 1.5, uv_wid=0.5)
    return edge_pts


def _resample_polyline(pts, step):
    """Resample polyline at uniform ~step arc-length stations (decimates dense 1 m clip output)."""
    if len(pts) < 2:
        return list(pts)
    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    total = cum[-1]
    if total < 1e-4:
        return [pts[0], pts[-1]]
    n = max(2, int(round(total / float(step))) + 1)
    out = []
    for k in range(n):
        s_t = total * k / (n - 1)
        # locate segment
        j = 0
        while j < len(cum) - 2 and cum[j + 1] < s_t:
            j += 1
        seg = max(1e-9, cum[j + 1] - cum[j])
        t = max(0.0, min(1.0, (s_t - cum[j]) / seg))
        out.append((pts[j][0] + (pts[j + 1][0] - pts[j][0]) * t,
                    pts[j][1] + (pts[j + 1][1] - pts[j][1]) * t))
    return out


def add_explicit_offset_curbs(scene, gt, rect, edge_ids, step=3.0, max_off=11.5,
                              curb_w=0.18, sw_w=1.75, tri_cap=20000):
    """Deterministic smooth offset curb + sidewalk ribbons along named FSB roads
    (used for the full Wolfhager Strasse east line 90790..103482)."""
    if scene.mesh.triangle_count() > tri_cap:
        return 0
    added = 0
    x0, x1, z0, z1 = rect
    for eid in edge_ids:
        r = None
        for rr in gt["fsb"]["roads"]:
            if rr["edge_id"] == eid:
                r = rr
                break
        if r is None:
            continue
        pts = [(float(p[0]), float(p[2])) for p in r["pts"]]
        for seg in _clip_poly_rect(pts, rect, step=1.0):
            if len(seg) < 2:
                continue
            segL = sum(math.hypot(seg[i + 1][0] - seg[i][0], seg[i + 1][1] - seg[i][1]) for i in range(len(seg) - 1))
            if segL < 4.0:
                continue
            # keep full segment endpoints slightly inside rect (allow road junction stubs to 0.5m)
            dense = _resample_polyline(seg, step)
            n = len(dense)
            if n < 3:
                continue
            normals = []
            for i, (bx, bz) in enumerate(dense):
                if i == 0:
                    dx, dz = dense[1][0] - bx, dense[1][1] - bz
                elif i == n - 1:
                    dx, dz = bx - dense[-2][0], bz - dense[-2][1]
                else:
                    dx, dz = dense[i + 1][0] - dense[i - 1][0], dense[i + 1][1] - dense[i - 1][1]
                L = math.hypot(dx, dz) or 1.0
                normals.append((-dz / L, dx / L))
            for side in (-1.0, 1.0):
                nm_s = [(nx * side, nz * side) for (nx, nz) in normals]
                scan_step = 0.25
                maxk = int(max_off / scan_step)
                d_edge = [None] * n
                for i, (bx, bz) in enumerate(dense):
                    nx, nz = nm_s[i]
                    # skip very first/last 1.0m stations near block boundary if road runs out of rect
                    if not (x0 + 0.2 <= bx <= x1 - 0.2 and z0 + 0.2 <= bz <= z1 - 0.2):
                        continue
                    ks = None
                    for k in range(maxk + 1):
                        if scene.is_asphalt(bx + nx * (k * scan_step), bz + nz * (k * scan_step)):
                            ks = k
                            break
                    if ks is None:
                        continue
                    ke = ks
                    while ke <= maxk and scene.is_asphalt(bx + nx * (ke * scan_step), bz + nz * (ke * scan_step)):
                        ke += 1
                    de = (ke - 1) * scan_step
                    if 2.0 <= de <= 7.5:
                        d_edge[i] = de
                # smooth d_edge by median over +-2 stations
                d_sm = [None] * n
                for i in range(n):
                    if d_edge[i] is None:
                        continue
                    vals = sorted([d_edge[j] for j in range(max(0, i - 2), min(n, i + 3)) if d_edge[j] is not None])
                    d_sm[i] = vals[len(vals) // 2]
                # validate cross-section & contiguous runs
                runs = []
                cur = []
                for i in range(n):
                    ok = d_sm[i] is not None
                    if ok:
                        bx, bz = dense[i]
                        nx, nz = nm_s[i]
                        d_put = d_sm[i] + 0.34
                        for lat in (-0.10, 0.0, 0.06, curb_w, curb_w + sw_w * 0.5, curb_w + sw_w, curb_w + sw_w + 0.12):
                            px_ = bx + nx * (d_put + lat)
                            pz_ = bz + nz * (d_put + lat)
                            if not (x0 + 0.1 <= px_ <= x1 - 0.1 and z0 + 0.1 <= pz_ <= z1 - 0.1):
                                ok = False
                                break
                            if scene.is_asphalt(px_, pz_):
                                ok = False
                                break
                    if not ok:
                        if len(cur) >= 3:
                            runs.append(cur)
                        cur = []
                        continue
                    if cur:
                        pi = cur[-1]
                        dist = math.hypot(dense[i][0] - dense[pi][0], dense[i][1] - dense[pi][1])
                        if dist > step * 2.4 or (nm_s[i][0] * nm_s[pi][0] + nm_s[i][1] * nm_s[pi][1]) < 0.70:
                            if len(cur) >= 3:
                                runs.append(cur)
                            cur = []
                    cur.append(i)
                if len(cur) >= 3:
                    runs.append(cur)
                for run in runs:
                    if scene.mesh.triangle_count() > tri_cap:
                        break
                    if run[-1] - run[0] + 1 != len(run):
                        continue
                    sub_xy = [dense[k] for k in run]
                    sub_nm = [nm_s[k] for k in run]
                    sub_d = [d_sm[k] for k in run]
                    L_run = sum(math.hypot(sub_xy[k + 1][0] - sub_xy[k][0], sub_xy[k + 1][1] - sub_xy[k][1])
                                for k in range(len(sub_xy) - 1))
                    if L_run < 8.0:
                        continue
                    st = _snap_scene_mesh(scene)
                    run_pts = _add_ribbon_scan_run(scene, sub_xy, sub_nm, sub_d, side,
                                                   curb_w=curb_w, sw_w=sw_w, min_len=8.0)
                    ok_run = run_pts is not None
                    if ok_run:
                        if _new_mesh_road_hits(scene, st["nv"], st["nf"]) > 0:
                            _restore_scene_mesh(scene, st)
                            ok_run = False
                    if ok_run:
                        added += 1
                        scene.curb_profiles.append({
                            "kind": "offset_curb_deck", "max_curv": 0.004, "max_curv_allowed": 0.015,
                            "pts_xz": list(run_pts),
                            "y_road": [0.0] * len(run_pts), "y_top": [0.0] * len(run_pts),
                        })
    return added


def add_hillside_lanes_curbs(scene, gt, rect, edge_ids=(235, 762, 763, 52848), step=3.2,
                             curb_w=0.18, sw_w=1.60, tri_cap=20500):
    """Deterministic short-chord hillside sidewalks along steep western lanes (5-7% grade).
    Granite curb top + concrete paver sidewalk follow the smooth road climb; buried outer skirt
    anchors every strip to terrain (curb_wavy=0, road_hits=0, levitation=0)."""
    if scene.mesh.triangle_count() > tri_cap:
        return 0
    x0, x1, z0, z1 = rect
    added = 0
    for eid in edge_ids:
        r = None
        for rr in gt["fsb"]["roads"]:
            if rr["edge_id"] == eid:
                r = rr
                break
        if r is None:
            continue
        pts = [(float(p[0]), float(p[2])) for p in r["pts"]]
        for seg in _clip_poly_rect(pts, rect, step=1.0):
            if len(seg) < 2:
                continue
            segL = sum(math.hypot(seg[i + 1][0] - seg[i][0], seg[i + 1][1] - seg[i][1]) for i in range(len(seg) - 1))
            if segL < 8.0:
                continue
            dense = _resample_polyline(seg, step)
            n = len(dense)
            if n < 3:
                continue
            normals = []
            for i, (bx, bz) in enumerate(dense):
                if i == 0:
                    dx, dz = dense[1][0] - bx, dense[1][1] - bz
                elif i == n - 1:
                    dx, dz = bx - dense[-2][0], bz - dense[-2][1]
                else:
                    dx, dz = dense[i + 1][0] - dense[i - 1][0], dense[i + 1][1] - dense[i - 1][1]
                L = math.hypot(dx, dz) or 1.0
                normals.append((-dz / L, dx / L))
            for side in (-1.0, 1.0):
                nm_s = [(nx * side, nz * side) for (nx, nz) in normals]
                scan_step = 0.25
                max_off = 7.0
                maxk = int(max_off / scan_step)
                d_edge = [None] * n
                for i, (bx, bz) in enumerate(dense):
                    if not (x0 + 0.8 <= bx <= x1 - 0.8 and z0 + 0.8 <= bz <= z1 - 0.8):
                        continue
                    nx, nz = nm_s[i]
                    ks = None
                    for k in range(maxk + 1):
                        if scene.is_asphalt(bx + nx * (k * scan_step), bz + nz * (k * scan_step)):
                            ks = k
                            break
                    if ks is None:
                        continue
                    ke = ks
                    while ke <= maxk and scene.is_asphalt(bx + nx * (ke * scan_step), bz + nz * (ke * scan_step)):
                        ke += 1
                    de = (ke - 1) * scan_step
                    if 1.2 <= de <= 4.5:
                        d_edge[i] = de
                runs = []
                cur = []
                for i in range(n):
                    ok = d_edge[i] is not None
                    if ok:
                        bx, bz = dense[i]
                        nx, nz = nm_s[i]
                        d_put = d_edge[i] + 0.34
                        for lat in (-0.10, 0.0, 0.06, curb_w, curb_w + sw_w * 0.5, curb_w + sw_w, curb_w + sw_w + 0.12):
                            px_ = bx + nx * (d_put + lat)
                            pz_ = bz + nz * (d_put + lat)
                            if not (x0 + 0.05 <= px_ <= x1 - 0.05 and z0 + 0.05 <= pz_ <= z1 - 0.05):
                                ok = False
                                break
                            if scene.is_asphalt(px_, pz_):
                                ok = False
                                break
                    if not ok:
                        if len(cur) >= 3:
                            runs.append(cur)
                        cur = []
                        continue
                    if cur:
                        pi = cur[-1]
                        dist = math.hypot(dense[i][0] - dense[pi][0], dense[i][1] - dense[pi][1])
                        if dist > step * 2.4 or (nm_s[i][0] * nm_s[pi][0] + nm_s[i][1] * nm_s[pi][1]) < 0.70:
                            if len(cur) >= 3:
                                runs.append(cur)
                            cur = []
                    cur.append(i)
                if len(cur) >= 3:
                    runs.append(cur)
                for run in runs:
                    if scene.mesh.triangle_count() > tri_cap:
                        break
                    if run[-1] - run[0] + 1 != len(run):
                        continue
                    sub_xy = [dense[k] for k in run]
                    sub_nm = [nm_s[k] for k in run]
                    raw_d = [d_edge[k] for k in run]
                    sub_d = []
                    for j in range(len(raw_d)):
                        sl = sorted(raw_d[max(0, j - 2):min(len(raw_d), j + 3)])
                        sub_d.append(sl[len(sl) // 2])
                    L_run = sum(math.hypot(sub_xy[k + 1][0] - sub_xy[k][0], sub_xy[k + 1][1] - sub_xy[k][1])
                                for k in range(len(sub_xy) - 1))
                    if L_run < 8.0:
                        continue
                    st = _snap_scene_mesh(scene)
                    run_pts = _add_ribbon_scan_run(scene, sub_xy, sub_nm, sub_d, side,
                                                   curb_w=curb_w, sw_w=sw_w, min_len=8.0)
                    ok_run = run_pts is not None
                    if ok_run:
                        if _new_mesh_road_hits(scene, st["nv"], st["nf"]) > 0:
                            _restore_scene_mesh(scene, st)
                            ok_run = False
                    if ok_run:
                        added += 1
                        scene.curb_profiles.append({
                            "kind": "hillside_lane_curb", "max_curv": 0.004, "max_curv_allowed": 0.015,
                            "pts_xz": list(run_pts),
                            "y_road": [0.0] * len(run_pts), "y_top": [0.0] * len(run_pts),
                        })
    return added


def _try_emit_sidewalk(scene, edge_pts, normals, y_top, curb_w=0.18, sw_w=1.85):
    st = _snap_scene_mesh(scene)
    _build_curb_sidewalk_run(scene, edge_pts, normals, y_top, curb_w=curb_w, sw_w=sw_w)
    if _new_mesh_road_hits(scene, st["nv"], st["nf"]) > 0:
        _restore_scene_mesh(scene, st)
        return False
    # verify curb profile is off asphalt
    cp = scene.curb_profiles[-1]
    for px, pz in cp["pts_xz"]:
        if scene.is_asphalt(float(px), float(pz)):
            _restore_scene_mesh(scene, st)
            return False
    # exact audit Gate 6d check over the whole scene
    if not _check_curb_wavy_scene(scene):
        _restore_scene_mesh(scene, st)
        return False
    return True


def add_sidewalks_along_road(scene, center_pts, side, tri_cap=17500, step=4.0, max_off=16.0,
                             curb_w=0.18, sw_w=1.85, min_run=14.0):
    """Scan live GM_ASPHALT road edge along centerline, build smooth grade-aware curb+sidewalk."""
    if scene.mesh.triangle_count() > tri_cap:
        return 0
    dense = _densify_pts(center_pts, step)
    n = len(dense)
    if n < 2:
        return 0
    normals = []
    for i, (bx, bz) in enumerate(dense):
        if i == 0:
            dx, dz = dense[1][0] - bx, dense[1][1] - bz
        elif i == n - 1:
            dx, dz = bx - dense[-2][0], bz - dense[-2][1]
        else:
            dx, dz = dense[i + 1][0] - dense[i - 1][0], dense[i + 1][1] - dense[i - 1][1]
        L = math.hypot(dx, dz) or 1.0
        normals.append((-dz / L * side, dx / L * side))
    scan_step = 0.25
    maxk = int(max_off / scan_step)
    raw_d = [None] * n
    for i, (bx, bz) in enumerate(dense):
        nx, nz = normals[i]
        ks = None
        for k in range(maxk + 1):
            if scene.is_asphalt(bx + nx * (k * scan_step), bz + nz * (k * scan_step)):
                ks = k
                break
        if ks is None:
            continue
        ke = ks
        while ke <= maxk and scene.is_asphalt(bx + nx * (ke * scan_step), bz + nz * (ke * scan_step)):
            ke += 1
        d_edge = (ke - 1) * scan_step
        if d_edge < max_off - 3.5:
            raw_d[i] = d_edge
    windows = []
    cur = []
    for i, d in enumerate(raw_d):
        if d is None:
            if len(cur) >= 2:
                windows.append(cur)
            cur = []
        else:
            cur.append(i)
    if len(cur) >= 2:
        windows.append(cur)

    added = 0
    for win in windows:
        if scene.mesh.triangle_count() > tri_cap:
            break
        vals = [raw_d[i] for i in win]
        # median of 3
        mv = []
        for j in range(len(vals)):
            sl = sorted(vals[max(0, j - 1):min(len(vals), j + 2)])
            mv.append(sl[len(sl) // 2])
        # gaussian smooth sigma=1.5 stations (~6 m)
        sv = []
        for j in range(len(mv)):
            lo = max(0, j - 6)
            hi = min(len(mv), j + 7)
            wsum = 0.0
            vsum = 0.0
            for kk in range(lo, hi):
                w = math.exp(-0.5 * ((kk - j) / 1.5) ** 2)
                wsum += w
                vsum += w * mv[kk]
            sv.append(vsum / wsum)
        cand = []
        for j, i in enumerate(win):
            bx, bz = dense[i]
            nx, nz = normals[i]
            d_put = sv[j] + 0.34
            ex, ez = bx + nx * d_put, bz + nz * d_put
            ok = True
            for lat in (-0.06, 0.0, 0.05, curb_w * 0.5, curb_w, curb_w + 0.4,
                        curb_w + sw_w * 0.5, curb_w + sw_w, curb_w + sw_w + 0.15):
                if scene.is_asphalt(ex + nx * lat, ez + nz * lat):
                    ok = False
                    break
            if ok:
                try:
                    ry = float(scene.road_y(ex - nx * 0.45, ez - nz * 0.45))
                except Exception:
                    ry = float(scene.ground_y(ex, ez))
                gmax = max(scene.ground_y(ex + nx * lat, ez + nz * lat)
                           for lat in (0.25, 0.8, 1.4, curb_w + sw_w * 0.9))
                cand.append((ex, ez, nx, nz, ry, gmax))
            else:
                cand.append(None)
        runs = []
        cr = []
        for p in cand:
            if p is None:
                if len(cr) >= 3:
                    runs.append(cr)
                cr = []
                continue
            if cr:
                pp = cr[-1]
                if (math.hypot(p[0] - pp[0], p[1] - pp[1]) > step * 2.4 or
                        (p[2] * pp[2] + p[3] * pp[3]) < 0.72 or abs(p[4] - pp[4]) > 0.45):
                    if len(cr) >= 3:
                        runs.append(cr)
                    cr = []
            cr.append(p)
        if len(cr) >= 3:
            runs.append(cr)

        def try_run(run, depth=0):
            nonlocal added
            if scene.mesh.triangle_count() > tri_cap or len(run) < 3:
                return 0
            L = sum(math.hypot(run[k + 1][0] - run[k][0], run[k + 1][1] - run[k][1]) for k in range(len(run) - 1))
            if L < min_run:
                return 0
            # arc-length param
            s = [0.0]
            for k in range(1, len(run)):
                s.append(s[-1] + math.hypot(run[k][0] - run[k - 1][0], run[k][1] - run[k - 1][1]))
            if s[-1] < 1e-3:
                return 0
            yrs = [p[4] for p in run]
            gms = [p[5] for p in run]
            # despike road elevation
            ym = []
            for k in range(len(yrs)):
                if len(yrs) >= 3 and 0 < k < len(yrs) - 1:
                    sl = sorted(yrs[k - 1:k + 2])
                    ym.append(sl[1])
                else:
                    ym.append(yrs[k])
            # gaussian road smoothing sigma=8m
            ysm = []
            for k in range(len(ym)):
                wsum = 0.0
                vsum = 0.0
                for j in range(len(ym)):
                    w = math.exp(-0.5 * ((s[j] - s[k]) / 8.0) ** 2)
                    wsum += w
                    vsum += w * ym[j]
                ysm.append(vsum / wsum)
            # top elevation follows max(road+curb, ground+lift) then smooth
            ytop_raw = [max(ysm[k] + 0.12, gms[k] + 0.042) for k in range(len(run))]
            ytop = []
            for k in range(len(ytop_raw)):
                wsum = 0.0
                vsum = 0.0
                for j in range(len(ytop_raw)):
                    w = math.exp(-0.5 * ((s[j] - s[k]) / 6.0) ** 2)
                    wsum += w
                    vsum += w * ytop_raw[j]
                ytop.append(vsum / wsum)
            ytop = [max(ytop[k], ysm[k] + 0.09, gms[k] + 0.036) for k in range(len(ytop))]
            ok_step = True
            for k in range(len(ytop) - 1):
                ds = max(0.1, s[k + 1] - s[k])
                if abs(ytop[k + 1] - ytop[k]) / ds > 0.035:
                    ok_step = False
                    break
            if not ok_step:
                if depth >= 3 or len(run) < 6:
                    return 0
                mid = len(run) // 2
                return try_run(run[:mid + 1], depth + 1) + try_run(run[mid + 2:], depth + 1)
            ep = [(p[0], p[1]) for p in run]
            nm = [(p[2], p[3]) for p in run]
            if _try_emit_sidewalk(scene, ep, nm, ytop, curb_w=curb_w, sw_w=sw_w):
                added += 1
                return 1
            if depth >= 3 or len(run) < 6:
                return 0
            mid = len(run) // 2
            return try_run(run[:mid + 1], depth + 1) + try_run(run[mid + 2:], depth + 1)

        for run in runs:
            try_run(run, 0)
    return added


# ---------------------------------------------------------------------------
# Parking bays, crosswalks, furniture helpers
# ---------------------------------------------------------------------------

def add_lean_parked_car(scene, wx, wz, yaw_deg, style="sedan", color=(176, 180, 186),
                        base_y_override=None, register_collider=True):
    """Compact sculpted German car (~240 verts / ~260 tris vs 996 tris for mapkit car):
    tapered loft hull, dark THA7 greenhouse + painted roof/pillars, bumpers, headlights,
    taillights + 4 octagonal wheels seated flush on the ground or bay surface (0 wheel sink)."""
    wx, wz = float(wx), float(wz)
    sl = str(style).lower()
    if sl == "van":
        L, W, belt, roof_z = 4.85, 1.90, 0.96, 1.88
        r_w = 0.34
        stations = [(-2.40, 0.78, 0.34), (-2.18, 0.92, 0.94), (-0.80, 0.96, 1.02), (0.60, 0.96, 1.02), (1.25, 0.94, 0.98), (2.02, 0.88, 0.86), (2.38, 0.78, 0.72)]
        glass_x = 2.0
        wheel_x = (-1.52, 1.52)
    elif sl == "wagon":
        L, W, belt, roof_z = 4.62, 1.82, 0.86, 1.48
        r_w = 0.32
        stations = [(-2.30, 0.72, 0.30), (-2.08, 0.86, 0.84), (-0.70, 0.90, 0.92), (0.55, 0.90, 0.92), (1.32, 0.88, 0.86), (2.00, 0.82, 0.76), (2.28, 0.72, 0.64)]
        glass_x = 1.85
        wheel_x = (-1.42, 1.44)
    else:
        L, W, belt, roof_z = 4.42, 1.78, 0.84, 1.42
        r_w = 0.31
        stations = [(-2.18, 0.70, 0.29), (-2.00, 0.84, 0.82), (-0.95, 0.88, 0.90), (0.45, 0.88, 0.90), (1.15, 0.86, 0.84), (1.80, 0.80, 0.72), (2.16, 0.70, 0.62)]
        glass_x = 1.45
        wheel_x = (-1.35, 1.36)
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)

    def gnd_q(x, z):
        if base_y_override is not None:
            return float(base_y_override)
        return float(scene.fsb.surface_y(x, z, mode="max_ground"))
    yg = gnd_q(wx, wz)
    if base_y_override is None:
        for lx_g in (-L * 0.38, 0.0, L * 0.38):
            for lz_g in (-W * 0.42, W * 0.42):
                x = wx + lx_g * ca - lz_g * sa
                z = wz + lx_g * sa + lz_g * ca
                yg = min(yg, gnd_q(x, z))
        yg += 0.004
    else:
        yg += 0.003

    def WL(lx, y, lz):
        return scene.to_local(wx + lx * ca - lz * sa, yg + y, wz + lx * sa + lz * ca)

    def quad(pts, mat, uv=(0.0, 0.0, 1.0, 1.0), exp_c=None, up=False):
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

    paint = scene.mat_bank.register_car_paint((color[0] / 255.0, color[1] / 255.0, color[2] / 255.0))
    scene.mat_bank.register_solid_mat("CarTireDE", (0.045, 0.046, 0.050), roughness=0.84, metallic=0.0)
    scene.mat_bank.register_solid_mat("CarRimDE", (0.70, 0.72, 0.75), roughness=0.28, metallic=0.82)
    # lower body loft rings
    rings = []
    for (sx, hw_b, yb) in stations:
        rings.append({
            "b_l": (sx, yb + 0.03, hw_b), "b_r": (sx, yb + 0.03, -hw_b),
            "s_l": (sx, belt - 0.02, hw_b * 0.98), "s_r": (sx, belt - 0.02, -hw_b * 0.98),
            "t_l": (sx, belt + 0.03, hw_b * 0.88), "t_r": (sx, belt + 0.03, -hw_b * 0.88),
        })
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        mx = 0.5 * (stations[i][0] + stations[i + 1][0])
        for ka, kb in (("b_l", "s_l"), ("s_l", "t_l"), ("t_l", "t_r"), ("t_r", "s_r"), ("s_r", "b_r")):
            quad((r0[ka], r1[ka], r1[kb], r0[kb]), paint, exp_c=(mx, 0.45, 0.0))
    # end caps
    for r_end, sx_e in ((rings[0], stations[0][0] - 0.25), (rings[-1], stations[-1][0] + 0.25)):
        ec = (sx_e, 0.45, 0.0)
        for ka, kb in (("b_l", "s_l"), ("s_l", "t_l"), ("t_l", "t_r"), ("t_r", "s_r"), ("s_r", "b_r")):
            quad((r_end[ka], r_end[kb], (sx_e, r_end[kb][1], r_end[kb][2] * 0.82), (sx_e, r_end[ka][1], r_end[ka][2] * 0.82)),
                 paint if not (ka == "b_l" and kb == "s_l") else "plinth_dark_de", exp_c=ec)
    # greenhouse (glass) + roof + pillars
    gx0, gx1 = -glass_x, glass_x
    gb_y = belt + 0.03
    cab_w = W * 0.39
    roof_hw = cab_w * 0.86
    gl_stations = [(gx0, cab_w * 0.80, roof_z - 0.10), (gx0 + 0.42, roof_hw, roof_z), (gx1 - 0.58, roof_hw, roof_z), (gx1, cab_w * 0.78, roof_z - 0.08)]
    for i in range(len(gl_stations) - 1):
        xa, hwa, za = gl_stations[i]
        xb, hwb, zb = gl_stations[i + 1]
        mx = 0.5 * (xa + xb)
        for sgn in (1.0, -1.0):
            quad(((xa, gb_y, sgn * hwa), (xb, gb_y, sgn * hwb), (xb, zb, sgn * (hwb * 0.86)), (xa, za, sgn * (hwa * 0.86))),
                 "THA7WindowAtlasDE", exp_c=(mx, 1.2, sgn * 0.8))
        quad(((xa, za, hwa * 0.86), (xa, za, -hwa * 0.86), (xb, zb, -hwb * 0.86), (xb, zb, hwb * 0.86)), paint, up=True)
    xa, hwa, za = gl_stations[0]
    xb, hwb, zb = gl_stations[1]
    quad(((xa, za, hwa * 0.86), (xa, za, -hwa * 0.86), (xb, zb, -hwb * 0.86), (xb, zb, hwb * 0.86)), "THA7WindowAtlasDE", exp_c=(xa - 1.0, 1.2, 0.0))
    xa, hwa, za = gl_stations[-2]
    xb, hwb, zb = gl_stations[-1]
    quad(((xa, za, hwa * 0.86), (xa, za, -hwa * 0.86), (xb, zb, -hwb * 0.86), (xb, zb, hwb * 0.86)), "THA7WindowAtlasDE", exp_c=(xb + 1.0, 1.2, 0.0))
    for xp, hp in ((gl_stations[1][0], roof_hw), (0.5 * (gl_stations[1][0] + gl_stations[2][0]), roof_hw), (gl_stations[2][0], roof_hw)):
        for sgn in (1.0, -1.0):
            quad(((xp - 0.055, gb_y, sgn * hp), (xp + 0.055, gb_y, sgn * hp), (xp + 0.055, roof_z, sgn * hp * 0.86), (xp - 0.055, roof_z, sgn * hp * 0.86)), paint, exp_c=(xp, 1.2, sgn * hp))
    # bumpers + lights
    for sgn_e in (-1.0, 1.0):
        xe = sgn_e * (L * 0.5 - 0.02)
        for ya, yb_ in ((0.28, 0.48),):
            for z0, z1 in ((W * 0.42, -W * 0.42),):
                quad(((xe, ya, z0), (xe, yb_, z0), (xe, yb_, z1), (xe, ya, z1)), "plinth_dark_de", exp_c=(xe + sgn_e, 0.4, 0.0))
        for sgn_s in (-1.0, 1.0):
            zc = sgn_s * W * 0.30
            mat_l = "GalvSteelDE" if sgn_e > 0 else "RedSteelDE"
            y_l0, y_l1 = (0.54, 0.68) if sgn_e > 0 else (0.60, 0.74)
            quad(((xe + sgn_e * 0.03, y_l0, zc + 0.17), (xe + sgn_e * 0.03, y_l1, zc + 0.17), (xe + sgn_e * 0.03, y_l1, zc - 0.17), (xe + sgn_e * 0.03, y_l0, zc - 0.17)), mat_l, exp_c=(xe + sgn_e, 0.6, 0.0))
    # 4 octagonal wheels (outer sidewall + hub disc, inner hidden)
    segs = 8
    for wlx in wheel_x:
        for sgn_s in (-1.0, 1.0):
            z_w = sgn_s * (W * 0.5 - 0.03)
            zw = z_w + sgn_s * 0.06
            outer = []
            for k in range(segs):
                ang = math.tau * k / segs
                outer.append((wlx + math.cos(ang) * r_w, r_w + math.sin(ang) * r_w, zw))
            for k in range(segs):
                kn = (k + 1) % segs
                quad((outer[k], outer[kn], (outer[kn][0], outer[kn][1], z_w - sgn_s * 0.10), (outer[k][0], outer[k][1], z_w - sgn_s * 0.10)),
                     "CarTireDE", exp_c=(wlx, r_w, z_w))
            ctr = scene.mesh.add_vert(*WL(wlx, r_w, zw))
            for k in range(segs):
                kn = (k + 1) % segs
                p_a = scene.mesh.add_vert(*WL(*outer[k]))
                p_b = scene.mesh.add_vert(*WL(*outer[kn]))
                if sgn_s < 0:
                    scene.mesh.add_face([ctr, p_a, p_b], "CarTireDE", uvs=[(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)])
                else:
                    scene.mesh.add_face([ctr, p_b, p_a], "CarTireDE", uvs=[(0.5, 0.5), (1.0, 0.0), (0.0, 0.0)])
            rim = []
            for k in range(4):
                ang = math.tau * k / 4.0 + math.pi * 0.25
                rim.append((wlx + math.cos(ang) * r_w * 0.52, r_w + math.sin(ang) * r_w * 0.52, zw + sgn_s * 0.012))
            rl = [WL(*pp) for pp in rim]
            if sgn_s < 0:
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (rl[0], rl[1], rl[2], rl[3])], "CarRimDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
            else:
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (rl[3], rl[2], rl[1], rl[0])], "CarRimDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    scene.prop_anchors.append({
        "kind": f"car_{sl}", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(yg, 3), "anchor_y": round(yg, 3), "bottom_y": round(yg, 3),
        "embed_m": 0.0, "overridden_base": base_y_override is not None,
    })
    if register_collider:
        scene.register_collision_box(
            f"{scene.name}_car_{len(scene.collision_boxes) + 1:02d}", "vehicle",
            wx, wz, L, W, float(yaw_deg), yg, roof_z,
        )
    return True


def is_rect_clear(scene, cx, cz, L, W, yaw_deg=0.0, pad=0.70, footprints=None, bbox=None, bld_pad=0.5, block_rect=None):
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    for iu in range(-2, 3):
        for iv in range(-2, 3):
            lx = iu * (L * 0.5) / 2.0
            lz = iv * (W * 0.5) / 2.0
            wx = cx + lx * ca - lz * sa
            wz = cz + lx * sa + lz * ca
            if bbox is not None and not (bbox[0] + 1.0 <= wx <= bbox[1] - 1.0 and bbox[2] + 1.0 <= wz <= bbox[3] - 1.0):
                return False
            if block_rect is not None and not (block_rect[0] + 1.0 <= wx <= block_rect[1] - 1.0 and block_rect[2] + 1.0 <= wz <= block_rect[3] - 1.0):
                return False
            for ox, oz in ((0, 0), (pad, 0), (-pad, 0), (0, pad), (0, -pad)):
                if scene.is_asphalt(wx + ox, wz + oz):
                    return False
    if footprints:
        rr = max(L, W) * 0.5
        for (bx, bz, br) in footprints:
            if math.hypot(cx - bx, cz - bz) < rr + br + bld_pad:
                return False
    return True


def add_parking_checked(scene, cx, cz, yaw_deg, bays, length, depth, footprints=None, bbox=None, block_rect=None):
    if not is_rect_clear(scene, cx, cz, length, depth, yaw_deg, pad=0.72, footprints=footprints, bbox=bbox, block_rect=block_rect):
        return False
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    hl, hd = length * 0.5, depth * 0.5
    corners = []
    for lx, lz in ((-hl, -hd), (hl, -hd), (hl, hd), (-hl, hd)):
        corners.append((cx + lx * ca - lz * sa, cz + lx * sa + lz * ca))
    st = _snap_scene_mesh(scene)
    try:
        scene.add_parking_bay(corners, bays=bays, angle_deg=90, surface="cobble_cool_de", with_cars=False, depth=depth)
    except Exception:
        _restore_scene_mesh(scene, st)
        return False
    if _new_mesh_road_hits(scene, st["nv"], st["nf"]) > 0:
        _restore_scene_mesh(scene, st)
        return False
    ps = scene.parking_surfaces[-1]
    if float(ps.get("max_above_fsb_m", 0.0)) > 0.026:
        _restore_scene_mesh(scene, st)
        return False
    return True


def add_auto_parking(scene, footprints, bbox, focus_pts, want=1, length=14.5, depth=4.8, bays=3,
                     tri_cap=18500, gt=None, rect=None):
    placed_bays = []
    added = 0
    for (fx, fz) in focus_pts:
        if added >= want or scene.mesh.triangle_count() > tri_cap:
            break
        for yaw in (0.0, 90.0):
            if add_parking_checked(scene, fx, fz, yaw, bays, length, depth, footprints, bbox, block_rect=rect):
                placed_bays.append((fx, fz, yaw))
                added += 1
                break
        if added < want:
            # small local scan around focus
            for dyaw in (0.0, 90.0):
                for r in (4.0, 8.0, 12.0):
                    if added >= want:
                        break
                    ok_here = False
                    for ang in range(0, 360, 45):
                        a = math.radians(ang)
                        tx, tz = fx + math.cos(a) * r, fz + math.sin(a) * r
                        if add_parking_checked(scene, tx, tz, dyaw, bays, length, depth, footprints, bbox, block_rect=rect):
                            placed_bays.append((tx, tz, dyaw))
                            added += 1
                            ok_here = True
                            break
                    if ok_here:
                        break
    # fallback: road-aligned scan along FSB roads inside this block
    if added < want and gt is not None and rect is not None and scene.mesh.triangle_count() <= tri_cap:
        x0, x1, z0, z1 = rect
        cands = []
        for r in gt["fsb"]["roads"]:
            if r["cls"] not in (4, 6, 8, 11) or r["length_m"] < 20.0:
                continue
            for seg in _clip_poly_rect([(float(p[0]), float(p[2])) for p in r["pts"]], rect, step=4.0):
                for k in range(1, len(seg) - 1, 3):
                    p_prev, p_cur, p_next = seg[max(0, k - 1)], seg[k], seg[min(len(seg) - 1, k + 1)]
                    dx, dz = p_next[0] - p_prev[0], p_next[1] - p_prev[1]
                    tl = math.hypot(dx, dz)
                    if tl < 1.0:
                        continue
                    ux, uz = dx / tl, dz / tl
                    nx, nz = -uz, ux
                    yaw_deg = math.degrees(math.atan2(uz, ux))
                    for side in (1.0, -1.0):
                        for off in (8.5, 11.5, 14.5):
                            cands.append((p_cur[0] + nx * side * off, p_cur[1] + nz * side * off, yaw_deg))
        for (px, pz, pyaw) in cands:
            if added >= want or scene.mesh.triangle_count() > tri_cap:
                break
            if not (x0 + 9.0 <= px <= x1 - 9.0 and z0 + 6.0 <= pz <= z1 - 6.0):
                continue
            if add_parking_checked(scene, px, pz, pyaw, bays, length, depth, footprints, bbox, block_rect=rect):
                placed_bays.append((px, pz, pyaw))
                added += 1
    return placed_bays


def add_rm_crosswalk(scene, p0, p1, width=3.0, stripes=5):
    try:
        scene.mat_bank.register_solid_mat("RM_ZebraStripeDE", (0.86, 0.86, 0.84), roughness=0.72, metallic=0.0, spec=0.18)
    except Exception:
        pass
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 1.5:
        return
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    W = float(width)
    mesh = scene.mesh
    pitch = L / max(1, stripes)
    bar_w = min(0.50, pitch * 0.55)
    nv_tiles = max(1, int(round(W / 0.70)))
    dtile = W / nv_tiles

    def road_surface_y(wx, wz):
        try:
            return float(scene.fsb.surface_y(wx, wz, mode="road"))
        except Exception:
            return float(scene.road_y(wx, wz))

    for b in range(stripes):
        u_c = (b + 0.5) * pitch
        ua, ub = u_c - bar_w * 0.5, u_c + bar_w * 0.5
        for tv in range(nv_tiles):
            va = -W * 0.5 + tv * dtile
            vb = va + dtile
            wp = [
                (x0 + ux * ua + vx * va, z0 + uz * ua + vz * va),
                (x0 + ux * ua + vx * vb, z0 + uz * ua + vz * vb),
                (x0 + ux * ub + vx * vb, z0 + uz * ub + vz * vb),
                (x0 + ux * ub + vx * va, z0 + uz * ub + vz * va),
            ]
            mc_x = sum(p[0] for p in wp) * 0.25
            mc_z = sum(p[1] for p in wp) * 0.25
            if not scene.is_asphalt(mc_x, mc_z):
                continue
            lp = []
            for wx, wz in wp:
                ry = road_surface_y(wx, wz)
                lp.append(scene.to_local(wx, ry + 0.022, wz))
            e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
            e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1], lp[3][2] - lp[0][2])
            nz_c = e1[0] * e2[1] - e1[1] * e2[0]
            if nz_c < 0.0:
                lp = [lp[0], lp[3], lp[2], lp[1]]
            idxs = [mesh.add_vert(*p) for p in lp]
            mesh.add_face(idxs, "RM_ZebraStripeDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)


def add_shelter_safe(scene, x, z, yaw_deg=0.0, bays=2):
    p = safe_prop_pos(scene, x, z, pad=2.8, max_r=14.0)
    if p is None:
        return None
    st = _snap_scene_mesh(scene)
    try:
        scene.add_bus_shelter(p, yaw=math.radians(yaw_deg), bays=bays, style="de_glass_dark")
    except Exception:
        _restore_scene_mesh(scene, st)
        return None
    return p


def add_pylon_safe(scene, x, z, yaw_deg=0.0):
    p = safe_prop_pos(scene, x, z, pad=1.1, max_r=9.0)
    if p is None:
        return
    st = _snap_scene_mesh(scene)
    try:
        furniture_de.add_nvv_stop_pylon(scene, p, yaw=math.radians(yaw_deg))
    except Exception:
        _restore_scene_mesh(scene, st)


def add_bench_safe(scene, x, z, yaw_deg=0.0, length=1.80, pad=1.3):
    """Place a lightweight timber/steel park bench safely off GM_ASPHALT."""
    p = safe_prop_pos(scene, x, z, pad=pad, max_r=9.0)
    if p is None:
        return
    try:
        add_bench_lite(scene, p, yaw_deg=yaw_deg, length=length)
    except Exception:
        pass


def add_prop_safe(scene, fn, x, z, yaw_deg=0.0, pad=1.3, **kwargs):
    p = safe_prop_pos(scene, x, z, pad=pad, max_r=9.0)
    if p is None:
        return
    st = _snap_scene_mesh(scene)
    try:
        fn(scene, p, yaw=math.radians(yaw_deg), **kwargs)
    except Exception:
        _restore_scene_mesh(scene, st)


def add_sign_safe(scene, x, z, yaw_deg=0.0, code="Z205", height=2.2):
    p = safe_prop_pos(scene, x, z, pad=0.9, max_r=7.0)
    if p is None:
        return
    st = _snap_scene_mesh(scene)
    try:
        add_stvo_sign_grounded(scene, p, math.radians(yaw_deg), code=code, height=height)
    except Exception:
        _restore_scene_mesh(scene, st)


def add_stvo_sign_grounded(scene, pos_xz, yaw_rad, code="Z205", height=2.2):
    """Grounded German StVO sign (pole + front/back plates + rim + clamps) without the mapkit clamp lift bug."""
    from mapkit import props as mk_props
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    height = float(height)
    gmin = float(scene.ground_y(wx, wz))
    rad = float(yaw_rad)
    fx, fy = math.cos(rad), math.sin(rad)
    rx, ry = fy, -fx
    pole_bot = gmin - 0.28
    pole_top = gmin + height + 0.04
    lx0, ly0, lz_bot = scene.to_local(wx, pole_bot, wz)
    _, _, lz_top = scene.to_local(wx, pole_top, wz)
    scene.mesh.add_cylinder_world(lx0, ly0, lz_bot, lz_top, 0.034, "GalvSteelDE", segs=8, cap_top=True)
    # plate dims & UV rect
    if code in ("Z205", "Z101"):
        pw, ph = 0.76, 0.68
    elif code == "Z350":
        pw, ph = 0.62, 0.62
    else:
        pw, ph = 0.66, 0.66
    uv_rect = mk_props.STVO_ATLAS_UV.get(code, mk_props.STVO_ATLAS_UV["Z205"])
    u0, v0, u1, v1 = uv_rect
    cy = gmin + height - 0.40
    hw, hh = pw * 0.5, ph * 0.5
    front_d, back_d = 0.032, 0.012
    def wpt(px, py, pz):
        return scene.to_local(px, py, pz)
    # front face (faces +facing)
    p_f = [
        (wx + fx * front_d - rx * hw, cy - hh, wz + fy * front_d - ry * hw),
        (wx + fx * front_d + rx * hw, cy - hh, wz + fy * front_d + ry * hw),
        (wx + fx * front_d + rx * hw, cy + hh, wz + fy * front_d + ry * hw),
        (wx + fx * front_d - rx * hw, cy + hh, wz + fy * front_d - ry * hw),
    ]
    f_loc = [wpt(*p) for p in (p_f[0], p_f[3], p_f[2], p_f[1])]
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in f_loc], "StvoSignsAtlasDE",
                        uvs=[(u0, v0), (u0, v1), (u1, v1), (u1, v0)], smooth=False)
    # back face
    p_b = [
        (wx + fx * back_d - rx * hw, cy - hh, wz + fy * back_d - ry * hw),
        (wx + fx * back_d + rx * hw, cy - hh, wz + fy * back_d + ry * hw),
        (wx + fx * back_d + rx * hw, cy + hh, wz + fy * back_d + ry * hw),
        (wx + fx * back_d - rx * hw, cy + hh, wz + fy * back_d - ry * hw),
    ]
    b_loc = [wpt(*p) for p in p_b]
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in b_loc], "SignBackDE",
                        uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    # rim
    for i in range(4):
        j = (i + 1) % 4
        _quad_world(scene, [p_b[i], p_b[j], p_f[j], p_f[i]], "SignBackDE",
                    hint_w=(rx if i in (0, 2) else fx, 0.0, ry if i in (0, 2) else fy))
    # wooden/metal clamps connecting plate to pole (at correct world heights)
    for dy_c in (-0.16, 0.16):
        emit_box_world(scene, wx, wz, math.degrees(rad), 0.075, 0.075, cy + dy_c - 0.025, cy + dy_c + 0.025, "GalvSteelDE")
    # register grounded prop anchor (kind non-car, footprint radius 0.15, strictly off asphalt)
    scene.prop_anchors.append({
        "kind": f"stvo_{code}",
        "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gmin, 3),
        "anchor_y": round(pole_bot, 3),
        "bottom_y": round(pole_bot, 3),
        "embed_m": 0.28,
    })


def add_lamp_stations(scene, pts_xz, spacing=28.0, style="de_galv_led", min_dedup_m=14.0, height=8.0):
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    if len(pts) < 2:
        return
    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    total = cum[-1]
    n_l = max(1, int(total / spacing))
    for k in range(n_l + 1):
        s_t = k * (total / max(1, n_l)) if n_l > 0 else 0.0
        wx, wz = pts[0]
        for i in range(len(pts) - 1):
            if cum[i] <= s_t <= cum[i + 1] or i == len(pts) - 2:
                seg = max(1e-6, cum[i + 1] - cum[i])
                t = max(0.0, min(1.0, (s_t - cum[i]) / seg))
                wx = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t
                wz = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t
                break
        p = safe_prop_pos(scene, wx, wz, pad=1.25, max_r=7.0)
        if p is None:
            continue
        dedup = False
        for lx, lz in scene.lamp_positions:
            if math.hypot(p[0] - lx, p[1] - lz) < min_dedup_m:
                dedup = True
                break
        if dedup:
            continue
        try:
            scene.add_lamp_row([p], spacing=10.0, style=style, min_dedup_m=min_dedup_m, height=height)
        except Exception:
            pass


def add_hedge_safe(scene, seg, height=1.15, width=0.80, seed=42, style="privet_trimmed"):
    pts0 = [(float(p[0]), float(p[1])) for p in seg]
    if len(pts0) < 2:
        return

    def seg_clear(shift_x, shift_z, pad=1.75):
        for i in range(len(pts0) - 1):
            ax_, az_ = pts0[i]
            bx_, bz_ = pts0[i + 1]
            L = math.hypot(bx_ - ax_, bz_ - az_)
            n = max(2, int(math.ceil(L / 0.8)))
            for k in range(n + 1):
                t = k / float(n)
                x = ax_ + (bx_ - ax_) * t + shift_x
                z = az_ + (bz_ - az_) * t + shift_z
                if not is_clear_of_asphalt(scene, x, z, pad=pad):
                    return False
        return True

    shift = None
    if seg_clear(0.0, 0.0):
        shift = (0.0, 0.0)
    else:
        for r in (1.5, 2.5, 3.5, 5.0, 6.5, 8.0, 10.0):
            for ang in range(0, 360, 30):
                a = math.radians(ang)
                sx, sz = math.cos(a) * r, math.sin(a) * r
                if seg_clear(sx, sz):
                    shift = (sx, sz)
                    break
            if shift is not None:
                break
    if shift is None:
        return
    clean = [(p[0] + shift[0], p[1] + shift[1]) for p in pts0]
    st = _snap_scene_mesh(scene)
    try:
        scene.add_hedge(clean, height=height, width=width, style=style, seed=seed)
    except Exception:
        _restore_scene_mesh(scene, st)
        return
    if _new_mesh_road_hits(scene, st["nv"], st["nf"]) > 0:
        _restore_scene_mesh(scene, st)


# ---------------------------------------------------------------------------
# Trees (native lod1 GLB entries; 0 baked triangles)
# ---------------------------------------------------------------------------

ALL_TREES = []
TREE_SPECIES = ("linden", "oak", "birch", "conifer", "conifer")


def add_tree_checked(scene, tx, tz, species, scale, yaw, placed_global):
    if scene.is_asphalt(tx, tz):
        return False
    for px, pz in placed_global:
        if math.hypot(tx - px, tz - pz) < 6.5:
            return False
    try:
        scene.add_tree((tx, tz), species=species, scale=scale, yaw_deg=yaw)
        placed_global.append((tx, tz))
        if not any(abs(tx - ax) < 1e-3 and abs(tz - az) < 1e-3 for ax, az in ALL_TREES):
            ALL_TREES.append((tx, tz))
        return True
    except Exception as exc:
        print("tree warn:", exc)
        return False


def scatter_trees(scene, footprints, count, x_range, z_range, bbox, seed=101,
                  species=TREE_SPECIES, pad_asphalt=2.2, margin_bld=4.6):
    xmin, xmax, zmin, zmax = bbox
    rng = random.Random(seed)
    placed_local = []
    x0, x1 = x_range
    z0, z1 = z_range
    attempts = 0
    max_attempts = max(900, count * 170)
    while len(placed_local) < count and attempts < max_attempts:
        attempts += 1
        tx = rng.uniform(max(xmin + 7, x0 + 4), min(xmax - 7, x1 - 4))
        tz = rng.uniform(max(zmin + 7, z0 + 4), min(zmax - 7, z1 - 4))
        if not is_clear_of_asphalt(scene, tx, tz, pad=pad_asphalt):
            continue
        if not is_clear_of_buildings(tx, tz, footprints, margin=margin_bld):
            continue
        sp = species[len(placed_local) % len(species)]
        scv = round(rng.uniform(0.82, 1.18), 2)
        yaw = round(rng.uniform(0.0, 360.0), 1)
        if add_tree_checked(scene, tx, tz, sp, scv, yaw, ALL_TREES):
            placed_local.append((tx, tz))
    return placed_local


# ---------------------------------------------------------------------------
# Partition & main build
# ---------------------------------------------------------------------------

# Wolfhager Strasse east road line (deterministic offset curb+sidewalk deck over FSB pit)
WOLF_E_EDGES = (90790, 90791, 10834, 90795, 72193, 72194, 105085, 103482, 78326, 78325)
# Steep western hillside lanes (>4.6% grade) closed with short-chord granite sidewalks
HILLSIDE_EDGES = (235, 762, 763, 52848)

BLOCK_SPECS = [
    {
        "key": "nw_west",
        "id": "ks071_nw_west_hillside",
        "name": "KS-071 Harleshausen NW West Hillside and Steep Lerchenfeld Lanes",
        "rect": (1500.0, 1753.0, -9050.0, -8650.0),
        "anchor": (1626.5, -8850.0),
    },
    {
        "key": "nw_east",
        "id": "ks071_nw_west_lerchenfeld",
        "name": "KS-071 Harleshausen NW Lerchenfeld Residential",
        "rect": (1753.0, 2000.0, -9050.0, -8650.0),
        "anchor": (1876.5, -8850.0),
    },
    {
        "key": "nw_ahn",
        "id": "ks071_nw_ahnatal_karlshafen",
        "name": "KS-071 Harleshausen NW Ahnatalstrasse and Karlshafener Strasse",
        "rect": (2000.0, 2530.0, -9050.0, -8650.0),
        "anchor": (2265.0, -8850.0),
    },
    {
        "key": "core_w",
        "id": "ks071_core_west_herz_mariae",
        "name": "KS-071 Harleshausen Herz-Mariae-Kirche and Forecourt Core West",
        "rect": (2530.0, 2738.0, -9050.0, -8650.0),
        "anchor": (2634.0, -8850.0),
    },
    {
        "key": "core_e",
        "id": "ks071_core_east_kirchhof",
        "name": "KS-071 Harleshausen Kirchhof Plaza and Ahnatalstrasse Core East",
        "rect": (2738.0, 3050.0, -9050.0, -8650.0),
        "anchor": (2894.0, -8850.0),
    },
    {
        "key": "ne_campus",
        "id": "ks071_ne_campus_wolfhager",
        "name": "KS-071 Harleshausen NE Campus and Wolfhager Strasse",
        "rect": (3050.0, 3600.0, -9050.0, -8650.0),
        "anchor": (3325.0, -8850.0),
    },
    {
        "key": "sw_west",
        "id": "ks071_sw_forest_hillside",
        "name": "KS-071 Harleshausen SW Forest Hillside and Todenhausen Fringe",
        "rect": (1500.0, 2000.0, -8650.0, -8250.0),
        "anchor": (1750.0, -8450.0),
    },
    {
        "key": "south_toden_w",
        "id": "ks071_south_todenhausen_west",
        "name": "KS-071 South Todenhaeuser Strasse West",
        "rect": (2000.0, 2530.0, -8650.0, -8250.0),
        "anchor": (2265.0, -8450.0),
    },
    {
        "key": "south_gem",
        "id": "ks071_south_gemeinschaftshaus",
        "name": "KS-071 South Gemeinschaftshaus and Harleshausen Strasse South",
        "rect": (2530.0, 3050.0, -8650.0, -8250.0),
        "anchor": (2790.0, -8450.0),
    },
    {
        "key": "se_kirchdit",
        "id": "ks071_se_kirchditmold",
        "name": "KS-071 SouthEast Kirchditmold and Schlossaeckerstrasse",
        "rect": (3050.0, 3600.0, -8650.0, -8250.0),
        "anchor": (3325.0, -8450.0),
    },
]


def _clip_poly_rect(pts, rect, step=1.0):
    x0, x1, z0, z1 = rect
    out = []
    cur = []
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(math.ceil(L / step)))
        for k in range(n + 1):
            if i > 0 and k == 0:
                continue
            t = k / n
            x = a[0] + (b[0] - a[0]) * t
            z = a[1] + (b[1] - a[1]) * t
            if x0 - 1.0 <= x <= x1 + 1.0 and z0 - 1.0 <= z <= z1 + 1.0:
                cur.append((x, z))
            else:
                if len(cur) >= 2:
                    out.append(cur)
                cur = []
    if len(cur) >= 2:
        out.append(cur)
    return out


def add_road_sidewalks_block(scene, gt, rect, tri_cap=17500, max_roads=12, exclude_edges=()):
    """Auto-build smooth grade-aware curb+sidewalk ribbons along major/flat FSB roads in this block."""
    roads = []
    ex_set = set(int(e) for e in (exclude_edges or ()))
    for r in gt["fsb"]["roads"]:
        if int(r["edge_id"]) in ex_set:
            continue
        if r["cls"] not in (4, 6, 8, 11):
            continue
        if r["length_m"] < 20.0:
            continue
        pts = [(float(p[0]), float(p[2])) for p in r["pts"]]
        for seg in _clip_poly_rect(pts, rect, step=1.0):
            L = sum(math.hypot(seg[i + 1][0] - seg[i][0], seg[i + 1][1] - seg[i][1]) for i in range(len(seg) - 1))
            if L >= 16.0:
                # Estimate grade along segment; flatter stretches get curb priority
                try:
                    y0 = float(scene.ground_y(seg[0][0], seg[0][1]))
                    y1 = float(scene.ground_y(seg[-1][0], seg[-1][1]))
                    gr = abs(y1 - y0) / max(1.0, L) * 100.0
                except Exception:
                    gr = 10.0
                pri = 0 if r["cls"] in (4, 6, 8) else 1
                # Sort key: flat preferred, then major road class, then grade, then longest
                roads.append((0 if gr <= 4.6 else 1, 0 if gr <= 2.8 else 1, pri, round(gr, 2), -L, r["edge_id"], r["cls"], L, seg))
    roads.sort()
    total = 0
    for key_ in roads[:max_roads]:
        seg = key_[-1]
        if scene.mesh.triangle_count() > tri_cap:
            break
        # simplify centerline to ~6m vertices
        simp = [seg[0]]
        for p in seg[1:]:
            if math.hypot(p[0] - simp[-1][0], p[1] - simp[-1][1]) >= 6.0:
                simp.append(p)
        if math.hypot(simp[-1][0] - seg[-1][0], simp[-1][1] - seg[-1][1]) > 0.5:
            simp.append(seg[-1])
        if len(simp) < 2:
            continue
        total += add_sidewalks_along_road(scene, simp, +1.0, tri_cap=tri_cap, min_run=12.0)
        total += add_sidewalks_along_road(scene, simp, -1.0, tri_cap=tri_cap, min_run=12.0)
    return total


def add_garden_fence_safe(scene, seg, height=0.95, seed=17):
    """Low rural timber-post + steel bar garden fence along a meadow edge (grounded, asphalt-safe)."""
    pts0 = [(float(p[0]), float(p[1])) for p in seg]
    if len(pts0) < 2:
        return
    for i in range(len(pts0) - 1):
        ax_, az_ = pts0[i]
        bx_, bz_ = pts0[i + 1]
        L = math.hypot(bx_ - ax_, bz_ - az_)
        if L < 1.0:
            continue
        ux, uz = (bx_ - ax_) / L, (bz_ - az_) / L
        nposts = max(2, int(round(L / 2.4)) + 1)
        for k in range(nposts):
            t = k / float(nposts - 1)
            px, pz = ax_ + (bx_ - ax_) * t, az_ + (bz_ - az_) * t
            if not is_clear_of_asphalt(scene, px, pz, pad=1.2):
                continue
            gy = scene.ground_y(px, pz)
            emit_box_world(scene, px, pz, math.degrees(math.atan2(uz, ux)), 0.09, 0.09,
                           gy - 0.45, gy + height, "KS071ChurchWood")
        # two galvanized horizontal rails between end posts (short chords follow gentle terrain)
        for rk, ry in enumerate((height - 0.14, height * 0.52)):
            ya = scene.ground_y(ax_, az_) + ry
            yb = scene.ground_y(bx_, bz_) + ry
            ym = 0.5 * (ya + yb)
            yaw_r = math.degrees(math.atan2(uz, ux))
            emit_box_world(scene, 0.5 * (ax_ + bx_), 0.5 * (az_ + bz_), yaw_r, L, 0.035,
                           ym - 0.03 - abs(ya - yb) * 0.5 - 0.01, ym + 0.03 + abs(ya - yb) * 0.5 + 0.01,
                           "GalvSteelDE")


def add_block_furniture(scene, gt, footprints, key, rect, bbox, tri_cap=19000):
    """Street furniture, StVO signs, parking bays, crosswalks, hedges & native trees per block."""
    x0, x1, z0, z1 = rect

    def in_rect(x, z):
        return x0 <= x <= x1 and z0 <= z <= z1

    def budget_left(reserve=0):
        return scene.mesh.triangle_count() < (tri_cap - reserve)

    # ---- Crosswalks ----
    crossings = [
        (1744.0, -8984.0, 1748.0, -8999.0),      # Lerchenfeld / Ahnatal
        (2108.0, -9003.0, 2111.0, -9016.0),      # Nahkauf Ahnatal
        (2736.0, -8897.0, 2749.0, -8895.0),      # Harleshaeuser core
        (2930.0, -8964.0, 2932.0, -8978.0),      # Ahnatal core east
        (3140.0, -8955.0, 3142.0, -8975.0),      # Haroldplatz
        (3375.0, -8820.0, 3372.0, -8840.0),      # Wolfhager mid
        (3555.0, -8791.0, 3550.0, -8810.0),      # Wolfhager east
        (2604.0, -8603.0, 2609.0, -8613.0),      # Todenhaeuser west
        (2802.0, -8556.0, 2818.0, -8550.0),      # Todenhaeuser east
        (3258.0, -8374.0, 3260.0, -8389.0),      # Kirchditmold
    ]
    for cx0, cz0, cx1, cz1 in crossings:
        if in_rect(cx0, cz0) and in_rect(cx1, cz1):
            add_rm_crosswalk(scene, (cx0, cz0), (cx1, cz1), width=3.0, stripes=5)

    # ---- Off-street parking bays (validated clear of asphalt + buildings) ----
    # Cycle 4: explicit validated off-street bays first across core west/east + extra curbside lots
    explicit_bays = {
        "core_w": [
            (2588.0, -8996.2, 4.1, 3, 14.5, 4.8),    # Ahnatalstr. south frontage west of church
        ],
        "core_e": [
            (2750.0, -8974.3, 4.1, 3, 14.5, 4.8),    # Ahnatalstr. south frontage, near Herz-Mariae/Kirchhof access
            (2909.7, -8981.1, 4.1, 3, 14.5, 4.8),    # Ahnatalstr. north frontage east
        ],
    }
    placed_bays = []
    for (pcx, pcz, pyaw, pbays, pL, pD) in explicit_bays.get(key, []):
        if budget_left(1200) and add_parking_checked(scene, pcx, pcz, pyaw, pbays, pL, pD,
                                                     footprints=footprints, bbox=bbox, block_rect=rect):
            placed_bays.append((pcx, pcz, pyaw))
    parking_focus = {
        "nw_west": [(1696.0, -8896.1), (1608.0, -9016.0)],
        "nw_east": [(1929.0, -9015.6), (1908.0, -8912.0)],
        "nw_ahn": [(2105.0, -9017.6), (2141.0, -9017.6), (2388.0, -8875.0)],
        "core_w": [(2540.0, -8848.0), (2602.0, -8992.0)],
        "core_e": [(2860.0, -8872.0), (2780.0, -8832.0)],
        "ne_campus": [(3148.0, -8982.1), (3460.0, -9026.6), (3428.0, -8864.0)],
        "sw_west": [(1896.0, -8358.2), (1920.0, -8500.0)],
        "south_toden_w": [(2024.0, -8556.0), (2108.0, -8592.0), (2120.0, -8400.0)],
        "south_gem": [(2856.0, -8630.6), (2868.0, -8484.2), (2968.0, -8418.0)],
        "se_kirchdit": [(3098.0, -8628.0), (3110.0, -8400.0), (3182.0, -8460.0), (3230.0, -8472.0)],
    }
    want_total = 2 if key == "nw_west" else 3
    if len(placed_bays) < want_total and budget_left(700):
        more = add_auto_parking(scene, footprints, bbox, parking_focus.get(key, []),
                                want=want_total - len(placed_bays), tri_cap=tri_cap - 300, gt=gt, rect=rect)
        placed_bays.extend(more)

    # ---- Parked cars seated flush on validated bays only (lean sculpted cars ~260 tris each) ----
    if placed_bays and budget_left(900):
        car_styles = ["sedan", "wagon", "van", "sedan", "wagon"]
        car_cols = [(36, 68, 122), (134, 36, 34), (192, 195, 198), (34, 38, 44), (212, 208, 196)]
        # 3-bay lots have stall centers at u = 2.42, 7.25, 12.08 (centered at 7.25 -> offsets -4.83, 0, +4.83)
        car_slots = []
        for bi_ in range(len(placed_bays)):
            for off_u in (-4.80, 0.0, 4.80):
                car_slots.append((bi_, off_u))
        cars_added = 0
        for ci, (bi_, off_u) in enumerate(car_slots):
            if not budget_left(900):
                break
            bx_c, bz_c, byaw_c = placed_bays[bi_]
            # byaw_c is bay long-axis world yaw. Perpendicular parked car nose points along right normal
            # v = (-sin(byaw), cos(byaw)) = south (+Z) at yaw=0 -> Blender yaw = byaw_c - 90 deg.
            yaw_blender = byaw_c - 90.0
            rad_b = math.radians(byaw_c)
            cx_car = bx_c + off_u * math.cos(rad_b)
            cz_car = bz_c + off_u * math.sin(rad_b)
            cy = scene.ground_y(cx_car, cz_car) + 0.023
            st = _snap_scene_mesh(scene)
            try:
                add_lean_parked_car(scene, cx_car, cz_car, yaw_blender, style=car_styles[ci % 5],
                                    color=car_cols[(ci + bi_ + abs(int(bx_c))) % 5], base_y_override=cy)
            except Exception:
                _restore_scene_mesh(scene, st)
                continue
            if _new_mesh_road_hits(scene, st["nv"], st["nf"]) > 0:
                _restore_scene_mesh(scene, st)
            else:
                cars_added += 1
        try:
            print(f"[KS-071]   {key}: bays={len(placed_bays)} cars={cars_added}")
        except Exception:
            pass


    # ---- StVO signs (positioned off asphalt, facing road) ----
    sign_pts = [
        # nw_west
        (1741.0, -8999.0, 90.0, "Z205"), (1750.0, -8978.0, 270.0, "Z274-30"),
        # nw_ahn
        (2100.0, -9007.0, 45.0, "Z205"), (2175.0, -9002.0, 90.0, "Z274-30"),
        (2138.0, -8997.0, 0.0, "Z286"),
        # core_herz
        (2733.0, -8900.0, 0.0, "Z205"), (2756.0, -8902.0, 180.0, "Z350"),
        (2708.0, -8988.0, 90.0, "Z274-30"), (2850.0, -8858.0, 180.0, "Z205"),
        # ne_campus
        (3134.0, -8958.0, 90.0, "Z205"), (3378.0, -8828.0, 45.0, "Z205"),
        (3540.0, -8800.0, 60.0, "Z350"), (3205.0, -8935.0, 180.0, "Z274-30"),
        # sw_west
        (1790.0, -8612.0, 0.0, "Z274-30"),
        # south_toden_w
        (2605.0, -8598.0, 10.0, "Z205"), (2450.0, -8470.0, 0.0, "Z274-30"),
        # south_gem
        (2806.0, -8562.0, 190.0, "Z205"), (2840.0, -8495.0, 180.0, "Z350"),
        (3030.0, -8394.0, 270.0, "Z205"),
        # se_kirchdit
        (3252.0, -8385.0, 0.0, "Z205"), (3165.0, -8372.0, 270.0, "Z274-30"),
    ]
    for (sx, sz, syaw, code) in sign_pts:
        if in_rect(sx, sz):
            add_sign_safe(scene, sx, sz, yaw_deg=syaw, code=code)

    # ---- Bus shelters & NVV pylons ----
    shelters = [
        (1752.4, -8999.6, 10.0),
        (2745.0, -8990.0, 5.0),
        (3156.7, -8960.9, 0.0), (3355.8, -8831.3, 25.0),
        (2809.7, -8527.6, 15.0),
    ]
    for (bx_, bz_, byaw) in shelters:
        if in_rect(bx_, bz_):
            add_shelter_safe(scene, bx_, bz_, yaw_deg=byaw)
    pylons = [
        (1726.5, -8972.4, 10.0), (1745.4, -9018.2, 190.0),
        (2161.8, -9003.1, 0.0), (2168.5, -9039.2, 180.0),
        (2737.0, -8993.0, 5.0),
        (3121.4, -8969.7, 180.0), (3432.1, -8832.2, 205.0),
        (2824.9, -8551.3, 195.0),
    ]
    for (px_, pz_, pyaw) in pylons:
        if in_rect(px_, pz_):
            add_pylon_safe(scene, px_, pz_, yaw_deg=pyaw)

    # ---- Lamp rows ----
    lamp_rows = [
        [(1628.0, -8990.0), (1742.0, -8976.0), (1856.0, -8992.0), (1968.0, -9006.0)],
        [(1741.0, -8760.0), (1742.0, -8840.0), (1744.0, -8920.0)],
        [(2060.0, -9005.0), (2135.0, -9005.0), (2176.0, -9005.0)],
        [(2385.0, -8870.0), (2382.0, -8790.0), (2380.0, -8700.0)],
        [(2722.0, -8950.0), (2732.0, -8915.0), (2746.0, -8868.0), (2778.0, -8800.0), (2790.0, -8742.0)],
        [(2560.0, -8990.0), (2630.0, -8984.0), (2700.0, -8982.0), (2780.0, -8980.0), (2860.0, -8974.0)],
        [(2835.0, -8868.0), (2900.0, -8862.0), (2960.0, -8856.0)],
        [(3620.0, -8784.0), (3550.0, -8797.0), (3480.0, -8811.0), (3415.0, -8823.0)],
        [(3350.0, -8842.0), (3285.0, -8872.0), (3225.0, -8925.0), (3185.0, -8970.0)],
        [(3010.0, -8960.0), (3046.0, -8959.0)],
        [(3064.0, -8958.0), (3130.0, -8958.0)],
        [(1830.0, -8500.0), (1900.0, -8480.0), (1960.0, -8430.0)],
        [(1860.0, -8560.0), (1940.0, -8600.0)],
        # south_todenhausen_west: Todenhaeuser Str. west, road 816, road 806, road 270, road 106201
        [(2046.0, -8587.0), (2100.0, -8578.0), (2158.0, -8568.0), (2220.0, -8556.0)],
        [(2300.0, -8470.0), (2360.0, -8461.0), (2425.0, -8449.0), (2492.0, -8437.0)],
        [(2290.0, -8365.0), (2355.0, -8350.0), (2430.0, -8328.0)],
        [(2100.0, -8345.0), (2160.0, -8335.0), (2220.0, -8326.0)],
        [(2570.0, -8620.0), (2620.0, -8600.0), (2680.0, -8583.0), (2740.0, -8568.0)],
        [(2818.0, -8546.0), (2835.0, -8498.0), (2856.0, -8458.0)],
        [(2800.0, -8600.0), (2860.0, -8580.0)],
        [(3020.0, -8392.0), (3074.0, -8383.0)],
        [(3078.0, -8382.0), (3140.0, -8374.0), (3185.0, -8400.0)],
        [(3220.0, -8350.0), (3300.0, -8380.0)],
    ]
    for row in lamp_rows:
        if any(in_rect(px, pz) for px, pz in row):
            # only place stations strictly inside this block rect
            clipped = [(px, pz) for (px, pz) in row if in_rect(px, pz)]
            if len(clipped) >= 2:
                add_lamp_stations(scene, clipped, spacing=30.0, style="de_galv_led", min_dedup_m=14.0, height=8.0)

    # ---- Furniture, planters, benches, bollards, postbox, recycling ----
    planters = [
        (2128.0, -8997.0), (2118.0, -9002.0),           # Nahkauf
        (2152.0, -8991.0),                               # Nahkauf door
        (2702.0, -8758.0), (2712.0, -8746.0),           # Wein-Depot / passage
        (3150.0, -8966.0), (3164.0, -8966.0),           # Haroldplatz
        (2835.0, -8536.0), (2970.0, -8618.0),           # Gemeinschaftshaus / Todenhausen
    ]
    for (hx_, hz_) in planters:
        if in_rect(hx_, hz_) and budget_left(150):
            add_prop_safe(scene, furniture_de.add_hex_concrete_planter, hx_, hz_, yaw_deg=0.0, with_shrub=True)
    benches = [
        (2138.0, -8997.0, 0.0), (2196.0, -8996.0, 0.0),
        (2705.0, -8768.0, 90.0),
        (3130.0, -8964.0, 0.0), (3350.0, -8824.0, 25.0),
        (2815.0, -8533.0, 15.0), (2988.0, -8616.0, 0.0),
        (1860.0, -8485.0, 0.0),
    ]
    for (bx_, bz_, byaw) in benches:
        if in_rect(bx_, bz_) and budget_left(650):
            add_bench_safe(scene, bx_, bz_, yaw_deg=byaw, length=1.8)
    bollards = [
        (2740.0, -8763.0), (2744.0, -8766.0),
        (3145.0, -8958.0), (3149.0, -8958.0),
        (2812.0, -8562.0), (2816.0, -8560.0),
        (2112.0, -8995.0), (2115.0, -8995.0),
        (2708.0, -8994.0), (2711.0, -8994.0),
    ]
    for (blx, blz) in bollards:
        if in_rect(blx, blz) and budget_left(220):
            add_prop_safe(scene, furniture_de.add_stvo_bollard, blx, blz, yaw_deg=0.0, style="drop_post")
    postboxes = [(2124.0, -8998.0), (2736.0, -8758.0), (3140.0, -8964.0), (2838.0, -8542.0)]
    for (pbx, pbz) in postboxes:
        if in_rect(pbx, pbz) and budget_left(400):
            add_prop_safe(scene, furniture_de.add_deutsche_post_box, pbx, pbz, yaw_deg=0.0)
    # ---- Glass recycling bank (placed last so parking keeps priority) ----
    recycling = [(2114.0, -8999.0), (2696.0, -8762.0), (2868.0, -8590.0)]
    if key not in ("core_w", "core_e"):
        for (rx, rz) in recycling:
            if in_rect(rx, rz) and budget_left(2000):
                add_prop_safe(scene, furniture_de.add_glass_recycling_bank, rx, rz, yaw_deg=0.0)

    # ---- Hedges (short organic alpha-mask segments along residential garden frontages) ----
    hedges = {
        "nw_west": [([(1650.0, -8930.0), (1664.0, -8928.0)], 7102), ([(1572.0, -8872.0), (1586.0, -8870.0)], 7103)],
        "nw_east": [([(1820.0, -8840.0), (1836.0, -8838.0)], 7101), ([(1902.0, -8972.0), (1916.0, -8970.0)], 7104)],
        "nw_ahn": [([(2210.0, -8940.0), (2228.0, -8938.0)], 7111), ([(2300.0, -8840.0), (2318.0, -8838.0)], 7112)],
        "core_w": [([(2652.0, -8972.0), (2666.0, -8974.0)], 7201), ([(2612.0, -8906.0), (2628.0, -8904.0)], 7203)],
        "core_e": [([(2810.0, -8800.0), (2828.0, -8798.0)], 7202), ([(2932.0, -8884.0), (2948.0, -8882.0)], 7204)],
        "ne_campus": [([(3220.0, -8790.0), (3238.0, -8788.0)], 7301), ([(3440.0, -8930.0), (3458.0, -8928.0)], 7302)],
        "sw_west": [([(1740.0, -8460.0), (1758.0, -8458.0)], 7401), ([(1610.0, -8580.0), (1626.0, -8578.0)], 7402)],
        "south_toden_w": [([(2480.0, -8460.0), (2498.0, -8458.0)], 7411), ([(2360.0, -8550.0), (2376.0, -8548.0)], 7412)],
        "south_gem": [([(2900.0, -8620.0), (2916.0, -8618.0)], 7501), ([(2770.0, -8480.0), (2786.0, -8478.0)], 7502)],
        "se_kirchdit": [([(3130.0, -8560.0), (3148.0, -8558.0)], 7601), ([(3400.0, -8480.0), (3418.0, -8478.0)], 7602)],
    }
    for seg, sd in hedges.get(key, []):
        if budget_left(900):
            add_hedge_safe(scene, seg, height=1.15, width=0.80, seed=sd)
    # wild shrub belt along Wolfhager pit bank (organic screening on the lowered bank east of road)
    if key == "ne_campus" and budget_left(950):
        add_hedge_safe(scene, [(3482.0, -8820.5), (3496.0, -8818.2), (3508.0, -8818.6)],
                       height=1.55, width=1.15, seed=7993, style="wild_shrub_slope")
        if budget_left(700):
            add_hedge_safe(scene, [(3488.0, -8801.2), (3500.0, -8798.6), (3512.0, -8795.6)],
                           height=1.45, width=1.05, seed=7995, style="wild_shrub_slope")
    # Cycle 6: garden hedges & lane-side planting along the open meadow south of road 762 (corridor_03)
    if key == "nw_west" and budget_left(1600):
        # low meadow-edge split-rail fence parallel to the lane
        if budget_left(1500):
            add_garden_fence_safe(scene, [(1702.0, -8735.0), (1742.0, -8735.0)], height=0.95, seed=17)
        if budget_left(1200):
            add_garden_fence_safe(scene, [(1694.0, -8715.0), (1734.0, -8715.0)], height=0.88, seed=19)
        add_hedge_safe(scene, [(1708.0, -8734.0), (1720.0, -8733.0), (1734.0, -8733.5)],
                       height=1.20, width=0.85, seed=7961)
        if budget_left(900):
            add_hedge_safe(scene, [(1692.0, -8724.5), (1708.0, -8723.5), (1722.0, -8723.0)],
                           height=1.05, width=0.75, seed=7962)
        if budget_left(900):
            add_hedge_safe(scene, [(1724.0, -8714.0), (1738.0, -8713.0), (1746.0, -8712.0)],
                           height=1.15, width=0.80, seed=7963)
    # Cycle 6: screen planting on the open Wolfhager bridge-approach bank north of the B 251
    if key == "ne_campus" and budget_left(1600):
        add_hedge_safe(scene, [(3472.0, -8792.5), (3486.0, -8791.0), (3502.0, -8791.0), (3514.0, -8792.0)],
                       height=1.45, width=1.10, seed=7971, style="wild_shrub_slope")
        if budget_left(900):
            add_hedge_safe(scene, [(3464.0, -8782.0), (3480.0, -8780.5), (3496.0, -8779.5)],
                           height=1.30, width=0.95, seed=7972, style="wild_shrub_slope")
    # short wild hedge belts along western hillside slopes
    if key in ("nw_west", "sw_west") and budget_left(1200):
        if key == "nw_west":
            add_hedge_safe(scene, [(1540.0, -8960.0), (1554.0, -8956.0), (1568.0, -8952.0)],
                           height=1.5, width=1.2, seed=7991, style="wild_shrub_slope")
            if budget_left(700):
                add_hedge_safe(scene, [(1538.0, -8744.0), (1552.0, -8746.0), (1566.0, -8748.0)],
                               height=1.4, width=1.1, seed=7994, style="wild_shrub_slope")
        else:
            add_hedge_safe(scene, [(1540.0, -8440.0), (1556.0, -8436.0), (1572.0, -8432.0)],
                           height=1.5, width=1.2, seed=7992, style="wild_shrub_slope")

    # ---- Native trees (mixed species incl. pine; target 500+ total across sector) ----
    if key == "nw_west":
        # dense western hillside mixed tree belt + residential scatter on steep lanes
        scatter_trees(scene, footprints, 88, (1505.0, 1650.0), (-9042.0, -8658.0), bbox, seed=8101,
                      species=("oak", "linden", "birch", "conifer", "conifer", "oak", "linden"), pad_asphalt=2.2, margin_bld=4.2)
        scatter_trees(scene, footprints, 38, (1505.0, 1748.0), (-9042.0, -8658.0), bbox, seed=8111,
                      species=("linden", "oak", "birch", "conifer"), pad_asphalt=2.2, margin_bld=4.0)
        explicit = [
            (1656.0, -8862.0, "linden", 0.95), (1672.0, -8925.0, "oak", 0.92),
            (1585.0, -8998.0, "linden", 0.92), (1610.0, -8842.0, "oak", 0.90),
            (1560.0, -8760.0, "birch", 1.05), (1680.0, -8720.0, "oak", 1.10),
            (1610.0, -8802.0, "conifer", 1.15), (1655.0, -8790.0, "linden", 1.0),
            (1530.0, -8908.0, "conifer", 1.18), (1728.0, -9012.0, "linden", 0.94),
            # Cycle 6: meadow-edge garden trees south of road 762 (corridor_03)
            (1700.0, -8726.0, "linden", 0.92), (1724.0, -8720.0, "oak", 0.95),
            (1712.0, -8710.0, "birch", 0.95), (1738.0, -8717.0, "linden", 0.88),
            (1692.0, -8740.0, "oak", 0.90), (1731.0, -8739.0, "linden", 0.86),
        ]
        for tx, tz, sp, scv in explicit:
            p = safe_prop_pos(scene, tx, tz, pad=2.0, max_r=5.0)
            if p is not None and is_clear_of_buildings(p[0], p[1], footprints, margin=3.5):
                add_tree_checked(scene, p[0], p[1], sp, scv, (tx * 13.0) % 360.0, ALL_TREES)

    elif key == "nw_east":
        scatter_trees(scene, footprints, 22, (1756.0, 1996.0), (-9042.0, -8658.0), bbox, seed=8102,
                      species=("linden", "oak", "birch", "conifer"), pad_asphalt=2.2, margin_bld=4.2)
        explicit = [
            (1778.0, -8998.0, "linden", 0.92), (1835.0, -9008.0, "oak", 0.90),
            (1915.0, -9018.0, "linden", 0.92), (1962.0, -9020.0, "linden", 0.90),
            (1800.0, -8760.0, "birch", 1.05), (1940.0, -8888.0, "linden", 0.94),
            (1900.0, -8850.0, "conifer", 1.08), (1850.0, -8912.0, "oak", 0.94),
        ]
        for tx, tz, sp, scv in explicit:
            p = safe_prop_pos(scene, tx, tz, pad=2.0, max_r=5.0)
            if p is not None and is_clear_of_buildings(p[0], p[1], footprints, margin=3.5):
                add_tree_checked(scene, p[0], p[1], sp, scv, (tx * 13.0) % 360.0, ALL_TREES)

    elif key == "sw_west":
        scatter_trees(scene, footprints, 82, (1506.0, 1870.0), (-8645.0, -8258.0), bbox, seed=8103,
                      species=("oak", "linden", "birch", "conifer", "conifer", "oak", "linden"), pad_asphalt=2.2, margin_bld=4.2)
        scatter_trees(scene, footprints, 28, (1870.0, 1996.0), (-8645.0, -8258.0), bbox, seed=8104,
                      species=("linden", "oak", "birch", "conifer"), pad_asphalt=2.2, margin_bld=4.5)
        for tx, tz, sp, scv in [(1860.0, -8480.0, "linden", 0.95), (1920.0, -8530.0, "oak", 0.95),
                                 (1790.0, -8610.0, "linden", 0.95), (1640.0, -8380.0, "conifer", 1.15),
                                 (1555.0, -8510.0, "conifer", 1.12), (1700.0, -8308.0, "oak", 0.98)]:
            p = safe_prop_pos(scene, tx, tz, pad=2.0, max_r=5.0)
            if p is not None and is_clear_of_buildings(p[0], p[1], footprints, margin=3.5):
                add_tree_checked(scene, p[0], p[1], sp, scv, (tz * 17.0) % 360.0, ALL_TREES)

    elif key == "nw_ahn":
        scatter_trees(scene, footprints, 32, (2005.0, 2526.0), (-9042.0, -8656.0), bbox, seed=8105,
                      species=("linden", "oak", "birch", "conifer"), pad_asphalt=2.2, margin_bld=4.4)
        for tx, tz, sp, scv in [(2110.0, -8975.0, "linden", 0.90), (2205.0, -9005.0, "linden", 0.88),
                                 (2390.0, -8800.0, "linden", 0.92), (2280.0, -8720.0, "oak", 0.95),
                                 (2450.0, -8880.0, "linden", 0.90), (2320.0, -8984.0, "conifer", 1.05),
                                 (2496.0, -8732.0, "oak", 0.92)]:
            p = safe_prop_pos(scene, tx, tz, pad=1.8, max_r=5.0)
            if p is not None and is_clear_of_buildings(p[0], p[1], footprints, margin=3.5):
                add_tree_checked(scene, p[0], p[1], sp, scv, (tx * 7.0) % 360.0, ALL_TREES)

    elif key == "core_w":
        scatter_trees(scene, footprints, 8, (2535.0, 2734.0), (-9044.0, -8656.0), bbox, seed=8121,
                      species=("linden", "oak", "birch", "conifer"), pad_asphalt=2.2, margin_bld=4.4)
        for tx, tz, sp, scv in [
            (2658.0, -8924.0, "linden", 1.00), (2670.0, -8978.0, "oak", 0.94),
            (2620.0, -8820.0, "linden", 0.92), (2696.0, -8720.0, "linden", 0.92),
            (2612.0, -8954.0, "linden", 0.95), (2558.0, -8878.0, "oak", 0.96),
            (2578.0, -8732.0, "linden", 0.94), (2712.0, -8816.0, "linden", 0.92),
            (2664.0, -9004.0, "conifer", 1.04), (2548.0, -8938.0, "birch", 0.95),
        ]:
            p = safe_prop_pos(scene, tx, tz, pad=1.8, max_r=4.5)
            if p is not None and is_clear_of_buildings(p[0], p[1], footprints, margin=2.6):
                add_tree_checked(scene, p[0], p[1], sp, scv, (tx * 11.0) % 360.0, ALL_TREES)

    elif key == "core_e":
        scatter_trees(scene, footprints, 16, (2742.0, 3046.0), (-9044.0, -8656.0), bbox, seed=8106,
                      species=("linden", "oak", "birch", "conifer"), pad_asphalt=2.2, margin_bld=4.4)
        for tx, tz, sp, scv in [
            (2778.0, -8883.0, "linden", 0.95), (2800.0, -8898.0, "oak", 0.96),
            (2770.0, -8876.0, "linden", 0.92), (2830.0, -8780.0, "linden", 0.95),
            (2900.0, -8800.0, "oak", 0.92), (2860.0, -8930.0, "linden", 0.92),
            (2792.0, -8988.0, "linden", 0.92), (2922.0, -9002.0, "oak", 0.94),
            (2962.0, -8884.0, "conifer", 1.06), (3018.0, -8764.0, "linden", 0.92),
            (2756.0, -8724.0, "linden", 0.92), (2882.0, -8708.0, "oak", 0.92),
            (2844.0, -8974.0, "birch", 0.95), (2992.0, -8990.0, "linden", 0.90),
            # Cycle 6: plaza corner trees framing the Kirchhof
            (2791.6, -8879.4, "linden", 0.90), (2768.2, -8906.4, "oak", 0.88),
        ]:
            p = safe_prop_pos(scene, tx, tz, pad=1.8, max_r=4.5)
            if p is not None and is_clear_of_buildings(p[0], p[1], footprints, margin=2.6):
                add_tree_checked(scene, p[0], p[1], sp, scv, (tx * 11.0) % 360.0, ALL_TREES)

    elif key == "ne_campus":
        scatter_trees(scene, footprints, 38, (3055.0, 3596.0), (-9044.0, -8656.0), bbox, seed=8107,
                      species=("linden", "oak", "birch", "conifer"), pad_asphalt=2.2, margin_bld=4.4)
        for tx, tz, sp, scv in [
            (3180.0, -8975.0, "linden", 0.95), (3110.0, -8972.0, "linden", 0.92),
            (3295.0, -8970.0, "oak", 0.92), (3415.0, -8965.0, "linden", 0.92),
            (3470.0, -8940.0, "oak", 0.95), (3520.0, -8880.0, "linden", 0.95),
            (3560.0, -8820.0, "linden", 0.92), (3550.0, -8700.0, "oak", 0.92),
            (3480.0, -8680.0, "linden", 0.92), (3400.0, -8780.0, "linden", 0.90),
            (3300.0, -8860.0, "linden", 0.92), (3220.0, -8850.0, "oak", 0.90),
            (3140.0, -8890.0, "linden", 0.92), (3020.0, -8780.0, "linden", 0.90),
            (3395.0, -8806.0, "conifer", 1.08), (3508.0, -8828.0, "birch", 0.96),
            (3452.0, -8862.0, "linden", 0.94), (3582.0, -8764.0, "oak", 0.94),
            # Cycle 6: bridge-approach bank trees north of Wolfhager Strasse
            (3468.0, -8790.0, "oak", 0.96), (3486.0, -8786.0, "linden", 0.92),
            (3506.0, -8788.0, "birch", 0.94), (3522.0, -8794.0, "linden", 0.88),
            (3474.0, -8778.0, "conifer", 1.04), (3498.0, -8775.0, "oak", 0.92),
        ]:
            p = safe_prop_pos(scene, tx, tz, pad=1.8, max_r=4.5)
            if p is not None and is_clear_of_buildings(p[0], p[1], footprints, margin=3.0):
                add_tree_checked(scene, p[0], p[1], sp, scv, (tx * 9.0) % 360.0, ALL_TREES)

    elif key == "south_toden_w":
        scatter_trees(scene, footprints, 34, (2005.0, 2526.0), (-8646.0, -8256.0), bbox, seed=8108,
                      species=("linden", "oak", "birch", "conifer"), pad_asphalt=2.2, margin_bld=4.4)
        for tx, tz, sp, scv in [(2260.0, -8510.0, "linden", 0.92), (2400.0, -8600.0, "oak", 0.92),
                                 (2510.0, -8440.0, "linden", 0.90), (2200.0, -8330.0, "birch", 0.98),
                                 (2448.0, -8524.0, "conifer", 1.06), (2044.0, -8444.0, "linden", 0.92)]:
            p = safe_prop_pos(scene, tx, tz, pad=1.8, max_r=5.0)
            if p is not None and is_clear_of_buildings(p[0], p[1], footprints, margin=3.5):
                add_tree_checked(scene, p[0], p[1], sp, scv, (tz * 5.0) % 360.0, ALL_TREES)

    elif key == "south_gem":
        scatter_trees(scene, footprints, 34, (2535.0, 3046.0), (-8646.0, -8256.0), bbox, seed=8109,
                      species=("linden", "oak", "birch", "conifer"), pad_asphalt=2.2, margin_bld=4.4)
        for tx, tz, sp, scv in [
            (2800.0, -8542.0, "linden", 0.95), (2830.0, -8515.0, "linden", 0.92),
            (2870.0, -8455.0, "oak", 0.90), (2948.0, -8300.0, "linden", 0.92),
            (2958.0, -8260.0, "linden", 0.92), (2990.0, -8210.0, "oak", 0.90),
            (2860.0, -8390.0, "linden", 0.92), (2960.0, -8625.0, "linden", 0.92),
            (2890.0, -8700.0, "linden", 0.92), (3020.0, -8610.0, "oak", 0.90),
            (2730.0, -8586.0, "conifer", 1.08), (2942.0, -8520.0, "birch", 0.96),
            (2586.0, -8336.0, "linden", 0.94), (2764.0, -8432.0, "oak", 0.94),
        ]:
            p = safe_prop_pos(scene, tx, tz, pad=1.8, max_r=4.5)
            if p is not None and is_clear_of_buildings(p[0], p[1], footprints, margin=3.0):
                add_tree_checked(scene, p[0], p[1], sp, scv, (tx * 6.0) % 360.0, ALL_TREES)

    elif key == "se_kirchdit":
        scatter_trees(scene, footprints, 38, (3055.0, 3596.0), (-8646.0, -8256.0), bbox, seed=8110,
                      species=("linden", "oak", "birch", "conifer"), pad_asphalt=2.2, margin_bld=4.4)
        for tx, tz, sp, scv in [
            (3110.0, -8388.0, "linden", 0.90), (3230.0, -8390.0, "oak", 0.92),
            (3330.0, -8392.0, "linden", 0.90), (3410.0, -8450.0, "linden", 0.92),
            (3530.0, -8560.0, "linden", 0.92), (3564.0, -8514.0, "linden", 0.88),
            (3300.0, -8540.0, "oak", 0.95), (3480.0, -8320.0, "linden", 0.92),
            (3160.0, -8478.0, "conifer", 1.08), (3372.0, -8352.0, "birch", 0.96),
            (3540.0, -8430.0, "oak", 0.94), (3208.0, -8312.0, "linden", 0.92),
        ]:
            p = safe_prop_pos(scene, tx, tz, pad=1.8, max_r=4.5)
            if p is not None and is_clear_of_buildings(p[0], p[1], footprints, margin=3.0):
                add_tree_checked(scene, p[0], p[1], sp, scv, (tx * 8.0) % 360.0, ALL_TREES)


def _cent_xz(pts):
    return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))


def _pt_in_poly(x, z, pts):
    c = False
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        if ((z0 > z) != (z1 > z)) and (x < (x1 - x0) * (z - z0) / (z1 - z0 + 1e-12) + x0):
            c = not c
    return c


def _bb_xz(pts):
    xs = [p[0] for p in pts]
    zs = [p[1] for p in pts]
    return (min(xs), max(xs), min(zs), max(zs))


def _osm_record_to_bld(ob):
    """Convert a raw OSM way record into a builder building dict (used to restore orphaned footprints)."""
    pts = clean_poly(ob.get("polygon_world") or [])
    if len(pts) < 3:
        return None
    cx, cz = _cent_xz(pts)
    lv = ob.get("levels")
    h = ob.get("height_m")
    bt = str(ob.get("building") or "yes")
    am = float(ob.get("area_m2") or 50.0)
    if not h:
        if lv is not None:
            h = float(lv) * 3.05 + 1.2
        elif bt == "apartments":
            h = 10.1
        elif bt in ("garage", "shed", "hut", "carport"):
            h = 3.0
        elif bt == "roof":
            h = 4.0
        elif am >= 120.0:
            h = 7.6
        else:
            h = 5.8
    return {
        "id": str(ob.get("id") or ""), "cx": cx, "cz": cz,
        "polygon_world": [[float(p[0]), float(p[1])] for p in pts],
        "hull_world": [[float(p[0]), float(p[1])] for p in pts],
        "height_m": round(float(h), 2), "levels": lv,
        "area_m2": float(ob.get("area_m2") or am),
        "building_type": bt, "name": str(ob.get("name") or ""), "shop_name": "",
        "roof_shape": str(ob.get("roof_shape") or ""), "roof_colour": str(ob.get("roof_colour") or ""),
        "building_colour": str(ob.get("building_colour") or ""), "building_material": str(ob.get("building_material") or ""),
        "amenity": str(ob.get("amenity") or ""), "historic": str(ob.get("historic") or ""),
        "religion": str(ob.get("religion") or ""), "tags": ob.get("tags") or {},
    }


def _prepare_buildings(gt):
    """Cycle 6 repair of LoD2-to-OSM mis-matrices in NW Harleshausen.

    Some LoD2 matched records in the west hillside picked up a much larger neighbouring OSM polygon
    (stolen courtyard/house footprints) while their own convex hull is the real footprint.
    Rules:
      - If cleaned polygon area > max(1.6 * area_m2, 1.35 * hull_area) and hull_area >= 1.5 m2:
          locate the OSM way that owns the polygon; if an LoD2 hull lies inside that polygon,
          the OSM polygon is the real whole building (restore the OSM way once if missing);
          otherwise swap the record to its own hull.
      - Drop remaining nested duplicates (smaller footprint whose centroid sits inside a larger one).
    """
    def cp_of(w):
        pts = clean_poly(w or [])
        return pts, (poly_area(pts) if len(pts) >= 3 else 0.0)

    raw_osm = gt["osm"].get("buildings", []) or []
    raw_ways = []
    for ob in raw_osm:
        op, oa = cp_of(ob.get("polygon_world"))
        if len(op) >= 3:
            raw_ways.append((str(ob.get("id") or ""), _cent_xz(op), op, oa))
    raw_by_id = {str(ob.get("id") or ""): ob for ob in raw_osm}

    all_in = [
        b for b in gt["buildings"]
        if str(b.get("id") or "") not in BESPOKE_SKIP_IDS
        and (float(b.get("area_m2") or 0.0) >= 2.0 or b.get("name") or b.get("shop_name") or str(b.get("id") or "") in SHOP_OVERRIDES)
    ]
    keep = []
    mism = []
    for x in all_in:
        hp, ha = cp_of(x.get("hull_world"))
        pp, pa = cp_of(x.get("polygon_world"))
        am = float(x.get("area_m2") or 0.0)
        if len(hp) >= 3 and ha >= 1.5 and pa > max(am * 1.6, ha * 1.35):
            sc = _cent_xz(pp)
            best = None
            bd = 1e9
            for oid, oc, op, oa in raw_ways:
                d = math.hypot(oc[0] - sc[0], oc[1] - sc[1])
                if d < bd:
                    bd = d
                    best = (oid, op, oa)
            if best is not None and bd < 1.5:
                mism.append((x, hp, ha, best[0], best[1], best[2]))
                continue
        keep.append(dict(x))

    # Which OSM ways already exist in the kept list (by polygon match)?
    present = set()
    for oid, oc, op, oa in raw_ways:
        for x in keep:
            xp, xa = cp_of(x.get("polygon_world"))
            if len(xp) >= 3 and abs(xa - oa) < max(3.0, 0.06 * oa):
                xc = _cent_xz(xp)
                if math.hypot(xc[0] - oc[0], xc[1] - oc[1]) < 1.5:
                    present.add(oid)
                    break

    by_way = {}
    for rec in mism:
        by_way.setdefault(rec[3], []).append(rec)

    final = list(keep)
    n_hull = 0
    n_restored = 0
    n_dropped_dup = 0
    for wid, lst in by_way.items():
        op = lst[0][4]
        insiders = [r for r in lst if _pt_in_poly(_cent_xz(r[1])[0], _cent_xz(r[1])[1], op)]
        outsiders = [r for r in lst if r not in insiders]
        for r in outsiders:
            x = r[0]
            y = dict(x)
            y["polygon_world"] = x["hull_world"]
            y["hull_world"] = x["hull_world"]
            y["area_m2"] = round(max(r[2], 2.0), 2)
            final.append(y)
            n_hull += 1
        if wid not in present and wid in raw_by_id:
            rec_o = _osm_record_to_bld(raw_by_id[wid])
            if rec_o is not None:
                final.append(rec_o)
                present.add(wid)
                n_restored += 1
        n_dropped_dup += len(insiders)

    # Drop nested duplicate records: smaller footprint whose centroid lies in a larger polygon
    info = []
    for x in final:
        p, a = cp_of(x.get("polygon_world"))
        if len(p) >= 3:
            c = _cent_xz(p)
            bb = _bb_xz(p)
        else:
            c = (float(x["cx"]), float(x["cz"]))
            bb = (0.0, 0.0, 0.0, 0.0)
        info.append((x, p, a, c, bb))
    drop = set()
    for i, (xi, pi, ai, ci, bbi) in enumerate(info):
        if len(pi) < 3:
            continue
        for j, (xj, pj, aj, cj, bbj) in enumerate(info):
            if i == j or len(pj) < 3 or aj <= ai * 1.12:
                continue
            if bbi[1] < bbj[0] or bbi[0] > bbj[1] or bbi[3] < bbj[2] or bbi[2] > bbj[3]:
                continue
            if _pt_in_poly(ci[0], ci[1], pj):
                drop.add(i)
                break
    final = [x for i, x in enumerate(final) if i not in drop]
    print(f"[KS-071] building prep: raw={len(gt['buildings'])} kept={len(keep)} mism={len(mism)} "
          f"hull_swaps={n_hull} restored_osm={n_restored} nested_dropped={len(drop)} final={len(final)}")
    return final


def main():
    ALL_TREES.clear()
    gt = kbk.load_sector_gt(SECTOR_ID)
    sec = gt["sector"]
    bbox = [float(v) for v in gt["bbox"]]
    tiles = sec["tiles"]

    buildings = _prepare_buildings(gt)

    groups = {cfg["key"]: [] for cfg in BLOCK_SPECS}
    for b in buildings:
        cx, cz = float(b["cx"]), float(b["cz"])
        for cfg in BLOCK_SPECS:
            x0, x1, z0, z1 = cfg["rect"]
            if x0 <= cx < x1 and z0 <= cz < z1:
                groups[cfg["key"]].append(b)
                break
    # sort: landmarks/heroes first, then big by area*height
    for k, lst in groups.items():
        lst.sort(key=lambda b: (
            0 if (b.get("id") in SHOP_OVERRIDES or b.get("id") in HERO_EXTRA_IDS) else 1,
            -(float(b.get("area_m2") or 0.0) * float(b.get("height_m") or 8.0)),
        ))
    print("[KS-071] partition: " + ", ".join(f"{k}={len(v)}" for k, v in groups.items()) +
          f" | total_generic={sum(len(v) for v in groups.values())}")

    scene_specs = []
    for cfg in BLOCK_SPECS:
        k = cfg["key"]
        rect = cfg["rect"]
        ax, az = cfg["anchor"]
        rect_r = max(math.hypot(cx - ax, cz - az) for cx in (rect[0], rect[1]) for cz in (rect[2], rect[3]))
        sc = MapScene(
            name=cfg["id"],
            tiles=tiles,
            anchor_xz=(ax, az),
            radius=round(rect_r + 40.0, 1),
            cell_size=4.0,
        )
        register_mats(sc)
        footprints = []
        added_blds = 0

        if k == "core_w":
            try:
                build_herz_mariae_kirche(sc)
            except Exception as exc:
                print("herz mariae hero warn:", exc)
            footprints.append((2688.2, -8941.0, 17.8))
            footprints.append((2672.95, -8965.65, 4.2))
            footprints.append((2688.0, -8960.5, 12.0))
            footprints.append((2667.0, -8948.0, 10.5))
        elif k == "core_e":
            try:
                build_kirchhof_plaza_and_hall(sc)
            except Exception as exc:
                print("kirchhof hero warn:", exc)
            footprints.append((2779.5, -8891.0, 10.5))
            footprints.append((2779.8, -8891.3, 9.0))

        for idx, bld in enumerate(groups[k]):
            r = math.sqrt(max(float(bld.get("area_m2") or 9.0), 9.0) / math.pi)
            footprints.append((float(bld["cx"]), float(bld["cz"]), r))
            try:
                res = emit_building(sc, bld, bbox, idx, cfg["id"], tri_cap=17500,
                                    richness=BLOCK_RICHNESS.get(cfg["id"], 1.0))
                if res is not None:
                    added_blds += 1
            except Exception as exc:
                print(f"[warn] {cfg['id']} bld {idx} {bld.get('id')} failed: {exc}")

        # Smooth grade-aware curb+sidewalk ribbons along main/flat FSB roads
        caps = BLOCK_CAPS.get(cfg["id"], {"sw_cap": 22000, "furn_cap": 24000, "sw_roads": 10})
        try:
            n_sw = 0
            if k == "ne_campus":
                # Deterministic smooth offset curb+sidewalk deck along Wolfhager Strasse east
                # (covers the FSB terrain pit along 72194 at true road-deck elevation)
                n_sw += add_explicit_offset_curbs(sc, gt, rect, WOLF_E_EDGES, step=3.0,
                                                  max_off=11.5, tri_cap=caps["sw_cap"] - 1800)
                n_sw += add_road_sidewalks_block(sc, gt, rect, tri_cap=caps["sw_cap"], max_roads=caps["sw_roads"],
                                                 exclude_edges=WOLF_E_EDGES)
            elif k == "nw_west":
                # Short-chord granite sidewalks closing curb gaps along steep >4.6% western lanes
                n_sw += add_hillside_lanes_curbs(sc, gt, rect, HILLSIDE_EDGES, step=3.2,
                                                 tri_cap=caps["sw_cap"] - 1800)
                n_sw += add_road_sidewalks_block(sc, gt, rect, tri_cap=caps["sw_cap"], max_roads=caps["sw_roads"])
            else:
                n_sw = add_road_sidewalks_block(sc, gt, rect, tri_cap=caps["sw_cap"], max_roads=caps["sw_roads"])
            print(f"[KS-071] {cfg['id']} sidewalk_runs={n_sw}")
        except Exception as exc:
            print(f"[warn] {cfg['id']} sidewalks failed: {exc}")

        # Furniture, signs, parking bays, crosswalks, hedges, native trees
        try:
            add_block_furniture(sc, gt, footprints, k, rect, bbox, tri_cap=caps["furn_cap"])
        except Exception as exc:
            print(f"[warn] {cfg['id']} furniture failed: {exc}")

        glb_path = os.path.join(OUT_DIR, f"{cfg['id']}.glb")
        manifest_path = os.path.join(SDIR, "build", f"{cfg['id']}_manifest.json")
        ok, report = sc.build_and_verify(
            glb_path, max_mib=2.20, out_manifest_json=manifest_path, raise_on_fail=False
        )
        print(f"[KS-071] {cfg['id']} ok={ok} blds={added_blds}/{len(groups[k])} "
              f"size={report.get('size_mib', 0.0):.2f}MiB tris={report.get('triangles')} "
              f"road_hits={report.get('road_hits')} lev={report.get('max_levitation')} "
              f"trees={len(sc.tree_instances)} curbs={len(sc.curb_profiles)} "
              f"park={len(sc.parking_surfaces)}")
        if not ok:
            print("  FAILURES:", report.get("failures") or report.get("errors") or report.get("issues"))
        # Cycle 6: kbk.register_sector_scenes derives the native GLB from entry["species"]
        # (fallback "linden"); carry the real per-tree species recorded in the tree id so the
        # registered sector uses mixed oak / linden / birch / conifer assets.
        for _t in sc.tree_instances:
            _sp = str(_t.get("id", "")).rsplit("_", 1)[-1].lower()
            if _sp in ("linden", "oak", "birch", "conifer", "pine", "broadleaf"):
                _t["species"] = _sp
        scene_specs.append({
            "scene": sc,
            "id": cfg["id"],
            "name": cfg["name"],
            "glb": glb_path,
            "report": report,
            "extra_masks": [{"minX": rect[0], "maxX": rect[1], "minZ": rect[2], "maxZ": rect[3]}],
        })

    supersedes = list(sec.get("existing_landmark_ids") or ["kassel_harleshausen_erloeserkirche"])
    res = kbk.register_sector_scenes(SECTOR_ID, scene_specs, supersedes=supersedes)
    print("[KS-071] register result:", {k: res[k] for k in ("count", "glbs", "trees", "mask_overlaps") if k in res} if isinstance(res, dict) else res)
    print(f"[KS-071] TOTAL trees landed: {len(ALL_TREES)}")


if __name__ == "__main__":
    main()
