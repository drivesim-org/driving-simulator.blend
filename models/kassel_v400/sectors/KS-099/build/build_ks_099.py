#!/usr/bin/env python3
"""KS-099 - Bettenhausen Ost / Eichwald Nord (Cycle 8 builder)

Cycle 8 upgrades:
  - Feuerwehr door numerals & chevrons: enlarged 1.05 x 0.70 m white-framed red numeral plates on the
    upper-middle door panels and taller 6-stripe white/yellow chevron warning bands along door bases.
  - SALIM AUTOMOBILE showroom street-distance banners: custom vertical stacked-letter banners
    (SALIM / KFZ) hung behind the E/S/W showroom glass at bay piers + wider back-wall posters.
  - Residential roof colour palette extended to C2/C3 (terracotta / brown / charcoal PBR tints).
  - Loading dock aprons: dark concrete expansion joint lines (transverse + longitudinal, ground-following)
    across all 10 BrightConcreteDE aprons.
  - Texture budget: sign generator v7 (416x78 fascia / 216x108 plaques); e PBR 112 px with smaller
    furniture/leaf/shrub maps, w1 PBR 144 px with 112/96 leaf/shrub maps -> headroom recovered on e/w1.

Cycle 7 baseline:
  - Feuerwehr Niestetal: fixed `uv_to_world` scaling bug (missing * s) that had misplaced both flat roof
    slabs and the red parapet caps far outside the sector; restored real SE/NE roof fields + red parapet,
    added tilted rooftop PV arrays on the SE apparatus wing, roof access hatches and vent cowls.
  - Loading docks: bright dry concrete delivery aprons (`BrightConcreteDE`) on all 10 docks + Feuerwehr
    forecourts; backed liveried delivery vans at all remaining 5 W1 docks (LOEER KERAMIK, LAGERHALLE NORD,
    SMA LOGISTIK x2, GEBAEUDE 11) -> 10/10 docks have backed vans.
  - SALIM AUTOMOBILE showroom: raised branded wall posters clear of the car roof line and ceiling soffit,
    added dark poster frames, showroom checker floor tile grid, ceiling spot discs and floor light pools.
  - Residential micro-life: new PBR roof colour palette on C1/C4 (terracotta red, warm brown, charcoal),
    larger white dormers with framed windows, brighter colour-coded wheelie bins (green/blue/yellow-lid)
    placed closer to streets and more numerous in C1/C2/C3/C4.
  - GT hull recovery: shifted-shrink fallback reclaims asphalt-wrapped L-shapes; lower clip area threshold
    and edge-touching hull clipping recovers shared-edge GT hulls (MZCI, vWtl, MZky, MZlh, MZCz, way/223053960,
    way/293398225); tiny recovered footprints build via the compact garage pass.
  - Texture budget: w1 joins the optimized local cache (160 px PBR, trimmed furniture maps), e trims furniture
    textures tighter, and sign generator v6 uses 448x84 fascia / 224x112 plaque canvases.

Cycle 6 baseline:
  - TrueType DejaVu Bold ShopSign generator (512x96 fascia signs, 256x128 plaque canvases for bay digits)
    fixing the tiny PIL fallback-bitmap lettering; baseline SOF0 JPEGs in KS-099 local sign cache.
  - Feuerwehr Niestetal: enlarged 1.25 x 0.78 m red bay plaques on bright white projecting backing frames +
    sunlit white lintel panels (bays 1..5), hose-drying racks & yellow turnout apron lines.
  - Loading docks: split/mirrored per-canopy bay labels (1A/1B ... 10A/10B) + flat apron stencils, fleet-
    liveried delivery vans (EDEKA / ROGOWSKI HOLZ / LSK LINDNER / G50 LOGISTIK), grounded timber pallet carts.
  - SALIM AUTOMOBILE showroom: display cars enriched with wheel-arch flares, rocker trim, side mirrors,
    front/rear license plates; warm ceiling soffit, downlight strips and branded wall posters behind glass.
  - Clipped shared-edge GT hull recovery (Sutherland-Hodgman clip + lean profile) reclaiming boundary-crossing
    LoD2 hulls; extended tight-fit ladder recovers additional L-shaped garages.
  - Gemeindezentrum: full parapet coping caps (upper block + podium), 4 raised monitor skylights (non-emissive
    SpandrelPanelDE), roof access hatches, plaza barrier hoops, third flowerbed + second notice board.
  - Residential micro-life: OBB-oriented dormers (with ridge-zone placement + pent roofs + windows), roof
    lights, oriented entry-door canopies + concrete thresholds, paired gate posts, wheelie bins.
  - Texture budget: fixed tight-cache symlink overwrite hazard, lightweight c4 cache, compact 140px PBR maps
    at JPEG q72 for block e + streamlined sign textures so every GLB sits <= 2.15 MiB.

Cycle 5 baseline:
  - 7 disjoint sub-blocks (each GLB <= 2.15 MiB):
    varied gable/hip/half-hip roofs, ridge rotation, dormers and chimneys.
  - Residential front-yard garden hedges, single-quad driveway aprons and plot-level
    mixed-species native trees.
  - Gemeindezentrum stepped roof terraces, upper glazed volume, roofline solar array,
    plaza trees & bike racks; Feuerwehr bay-door reveals, dock bumpers, yard markings and
    hose-tower ladder.

Cycle 2 baseline:
  - 7 disjoint sub-blocks (each GLB <= 2.20 MiB Tier 3) covering the whole loaded FSB:
      ks099_w1_gewerbe_west   x 9600..9845  West commercial / industrial (W1)
      ks099_w2_gewerbe_ost    x 9845..10100 West retail / Gruenstrasse streetscape (W2)
      ks099_c1_residential    x 10100..10240 Central residential C1
      ks099_c2_residential    x 10240..10355 Central residential C2
      ks099_c3_residential    x 10355..10475 Central residential C3
      ks099_c4_residential    x 10475..10600 Central residential C4
      ks099_e_civic_eichwald  x 10600..10980 Civic heroes + Eichwald North (E, x <= 10980)
  - ~250+ matched LoD2/OSM buildings with a lean custom shell/window builder so every
    sub-block stays well under 2.20 MiB.
  - Ground-floor window sills guaranteed >= +0.90 m above the highest local terrain corner.
  - Bespoke heroes: Gemeindezentrum (stepped 5-pt footprint, glazed entrance bay, canopy,
    civic plaza, rooftop HVAC/skylights, signage) and Feuerwehr Niestetal (red brick +
    light-grey apparatus wing, 4 red sectional bay doors, glazed turnout bays, hose tower,
    entrance canopy, vehicle apron, rooftop HVAC/skylights, signage).
  - Gruenstrasse streetscape: bright silver corrugated metal commercial hall with white/blue
    corporate fascia + signage, galvanized wire-mesh perimeter fence, roadside planting bed
    with flowering shrubs & deciduous street trees (>= 7.0 m spacing), yellow NVV (H) pole(s),
    sidewalk strip, StVO signs/benches/planters.
  - West commercial detail: loading docks, rolling shutters, delivery aprons, rooftop
    skylights/HVAC, perimeter hedges, signage, recycling bank.

Strictly ASCII / English (0 Cyrillic). Never bakes 3D trees into GLB.
"""
from __future__ import annotations

import json
import math
import os
import random
import sys

# Pre-import Blender-native Python C extensions before ksh prepends venv site-packages
try:
    import PIL
    from PIL import Image, ImageDraw, ImageFont  # noqa: F401
except Exception:
    pass
try:
    import numpy  # noqa: F401
except Exception:
    pass

for p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if p not in sys.path:
        sys.path.insert(0, p)

import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh
from mapkit import MapScene, furniture_de
import mapkit.core as _mk_core
import mapkit.furniture_de as _mk_furn

SECTOR_ID = "KS-099"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-099"
LANDMARKS_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"

# Warm white/cream/ochre German plaster homes + brick + grey commercial + brick sand
WALL_MATS = [
    "plaster_cream_de", "plaster_warm_de", "plaster_cream_de", "plaster_warm_de",
    "plaster_grey_de", "brick_red_de", "plaster_cream_de", "brick_sand_de",
]
FRAME_MATS = ["WhiteFrameDE", "DarkMetalFrameDE", "WhiteFrameDE"]

# Hero footprints (physical CCW in world X,Z -> area2 < 0)
GEM_FP = [[10816.4, -6771.5], [10826.2, -6784.6], [10770.1, -6862.8], [10736.3, -6891.5], [10700.8, -6844.3]]
FW_FP = [[10885.7, -6765.0], [10873.1, -6752.4], [10898.3, -6727.3], [10884.9, -6713.8], [10894.7, -6704.1], [10920.7, -6730.1]]
GRUN_FP = [[9960.82, -7117.86], [9975.54, -7116.4], [9976.68, -7127.62], [9962.96, -7129.1]]

# Loaded sector world bounds (strictly keep ALL geometry x <= 10979.2 < 10980)
WORLD_BOUNDS = (9600.0, 10979.2, -7150.0, -6700.0)


# ---------------------------------------------------------------------------
# Polygon / safe footprint helpers
# ---------------------------------------------------------------------------

def _poly_area2(pts):
    s = 0.0
    for i in range(len(pts)):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % len(pts)]
        s += x0 * z1 - x1 * z0
    return s


def _poly_area(pts):
    return 0.5 * _poly_area2(pts)


def _poly_centroid(pts):
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def _ensure_ccw(pts):
    """Physical CCW in world X,Z (area2 < 0 => outward normal = (-uz, ux))."""
    if _poly_area2(pts) > 0.0:
        return list(reversed(pts))
    return list(pts)


def _clean_poly(pts, eps=0.45, max_pts=12):
    cl = []
    for p in pts:
        pt = (float(p[0]), float(p[1]))
        if not cl or math.hypot(pt[0] - cl[-1][0], pt[1] - cl[-1][1]) > eps:
            cl.append(pt)
    if len(cl) >= 2 and math.hypot(cl[0][0] - cl[-1][0], cl[0][1] - cl[-1][1]) <= eps:
        cl.pop()
    if len(cl) > max_pts:
        step = len(cl) / float(max_pts)
        cl = [cl[int(i * step)] for i in range(max_pts)]
    return cl


def _shrink_toward(pts, factor):
    cx, cz = _poly_centroid(pts)
    return [(cx + (p[0] - cx) * factor, cz + (p[1] - cz) * factor) for p in pts]


def _clip_poly_to_rect(poly, x0, x1, z0, z1):
    """Sutherland-Hodgman clip of polygon (list of (x,z)) to axis-aligned rectangle."""
    def clip_edge(pts, inside_fn, inter_fn):
        out = []
        if not pts:
            return out
        prev = pts[-1]
        prev_in = inside_fn(prev)
        for cur in pts:
            cur_in = inside_fn(cur)
            if cur_in:
                if not prev_in:
                    out.append(inter_fn(prev, cur))
                out.append(cur)
            elif prev_in:
                out.append(inter_fn(prev, cur))
            prev = cur
            prev_in = cur_in
        return out

    def ix(xc):
        return lambda a, b: (xc, a[1] + (b[1] - a[1]) * (xc - a[0]) / (b[0] - a[0] + 1e-12))

    def iz(zc):
        return lambda a, b: (a[0] + (b[0] - a[0]) * (zc - a[1]) / (b[1] - a[1] + 1e-12), zc)

    pts = [(float(p[0]), float(p[1])) for p in poly]
    pts = clip_edge(pts, lambda p: p[0] >= x0, ix(x0))
    pts = clip_edge(pts, lambda p: p[0] <= x1, ix(x1))
    pts = clip_edge(pts, lambda p: p[1] >= z0, iz(z0))
    pts = clip_edge(pts, lambda p: p[1] <= z1, iz(z1))
    # drop near-duplicate consecutive points
    cl = []
    for p in pts:
        if not cl or math.hypot(p[0] - cl[-1][0], p[1] - cl[-1][1]) > 0.12:
            cl.append(p)
    if len(cl) >= 2 and math.hypot(cl[0][0] - cl[-1][0], cl[0][1] - cl[-1][1]) <= 0.12:
        cl.pop()
    return cl


def _pt_in_poly_early(pt, poly):
    x, z = pt
    inside = False
    n = len(poly)
    for i in range(n):
        x0, z0 = poly[i]
        x1, z1 = poly[(i + 1) % n]
        if ((z0 > z) != (z1 > z)) and (x < (x1 - x0) * (z - z0) / (z1 - z0 + 1e-12) + x0):
            inside = not inside
    return inside


def _poly_edges_clear(sc, test, pad=0.85):
    """Check polygon edges + outward pad (and interior OBB 3x3 grid) clear of GM_ASPHALT."""
    n = len(test)
    if n < 3:
        return False
    cx, cz = _poly_centroid(test)
    if sc.is_asphalt(cx, cz):
        return False
    for i in range(n):
        a, b = test[i], test[(i + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]
        dl = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / dl, dx / dl
        for t in (0.0, 0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 0.875, 1.0):
            ex, ez = a[0] + dx * t, a[1] + dz * t
            if sc.is_asphalt(ex, ez):
                return False
            if pad > 0.0:
                for frac in (0.60, 1.0):
                    if sc.is_asphalt(ex + nx * pad * frac, ez + nz * pad * frac):
                        return False
                    if sc.is_asphalt(ex - nx * pad * frac, ez - nz * pad * frac):
                        return False
        # sample along collinear sub-segments at 0.75m spacing too
        nsub = max(2, int(dl / 0.75))
        for k in range(1, nsub):
            t = k / float(nsub)
            ex, ez = a[0] + dx * t, a[1] + dz * t
            if sc.is_asphalt(ex, ez):
                return False
            if pad > 0.0:
                if sc.is_asphalt(ex + nx * pad, ez + nz * pad) or sc.is_asphalt(ex - nx * pad, ez - nz * pad):
                    return False
    # Interior 3x3 OBB grid only at points strictly inside polygon (avoids L-shape false rejects)
    try:
        obb, met = kbk.oriented_rect_from_poly(test)
        rad = met["yaw_rad"]
        ca, sa = math.cos(rad), math.sin(rad)
        L, W = met["length"], met["width"]
        ox, oz = met["cx"], met["cz"]
        for su in (-0.42, 0.0, 0.42):
            for sv in (-0.42, 0.0, 0.42):
                wx = ox + su * L * ca - sv * W * sa
                wz = oz + su * L * sa + sv * W * ca
                if _pt_in_poly_early((wx, wz), test) and sc.is_asphalt(wx, wz):
                    return False
        # Roof overhang envelope: OBB extended by 0.60m (roof eaves overhang <=0.45m + margin)
        ext = 0.60
        HL, HW = L * 0.5 + ext, W * 0.5 + ext
        env_pts = []
        for t in (-1.0, -0.5, 0.0, 0.5, 1.0):
            env_pts += [(t * HL, -HW), (t * HL, HW), (-HL, t * HW), (HL, t * HW)]
        for lu, lv in env_pts:
            wx = ox + lu * ca - lv * sa
            wz = oz + lu * sa + lv * ca
            if sc.is_asphalt(wx, wz):
                return False
    except Exception:
        pass
    return True


def _safe_footprint(sc, pts, bounds, min_area=13.0, pad=0.85, raw_area=None, max_pad=0.85, facs=None):
    """Return CCW footprint shrunk/adaptive until strictly clear of GM_ASPHALT and inside world bounds.

    Uses a nested shrink x pad ladder: tries full-size with generous pad first, then progressively
    smaller pads down to 0.0 and slightly shrunk polygons for tight infill footprints.
    """
    x0b, x1b, z0b, z1b = bounds
    clean = _clean_poly(pts, eps=0.35, max_pts=16 if abs(_poly_area(pts)) > 500.0 else 12)
    if len(clean) < 3:
        return None
    base = _ensure_ccw(clean)
    area_min = 4.5 if (raw_area is not None and float(raw_area) < 13.0) else float(min_area)
    if abs(_poly_area(base)) < area_min:
        return None
    pads = [p for p in (0.85, 0.72, 0.62, 0.58) if p <= max_pad + 1e-6]
    if facs is None:
        facs = (1.0, 0.97, 0.93, 0.88, 0.82, 0.76, 0.70, 0.64, 0.58, 0.52, 0.46, 0.40, 0.34)
    for fac in facs:
        test = _shrink_toward(base, fac) if fac < 1.0 else base
        if abs(_poly_area(test)) < area_min:
            break
        tx, tz = _poly_centroid(test)
        if not (x0b <= tx <= x1b and z0b <= tz <= z1b):
            return None
        if any(not (x0b + 0.05 <= p[0] <= x1b - 0.05 and z0b + 0.05 <= p[1] <= z1b - 0.05) for p in test):
            continue
        for pad in pads:
            if _poly_edges_clear(sc, test, pad=pad):
                return test
    return None


def _fit_footprint(sc, bld):
    """Cycle 5: fit exact INSPIRE LoD2 hull_world first (area_m2 matches hull 491/491), then polygon_world.
    Reject only sources with vertices outside loaded sector."""
    x0b, x1b, z0b, z1b = WORLD_BOUNDS
    raw_area = float(bld.get("area_m2") or 0.0)
    for key in ("hull_world", "polygon_world"):
        src = bld.get(key) or []
        if len(src) < 3:
            continue
        if any(not (x0b - 0.01 <= float(p[0]) <= x1b + 0.01 and z0b - 0.01 <= float(p[1]) <= z1b + 0.01) for p in src):
            continue
        fp = _safe_footprint(sc, src, WORLD_BOUNDS, min_area=13.0, raw_area=raw_area)
        if fp is not None:
            return fp
    return None


def _fit_footprint_tight(sc, bld, min_area=3.0):
    """Cycle 5 tight footprint fit for small L-shaped garages/sheds and detached hulls:
    nested shrink x tight-pad ladder (0.65 .. 0.03 m), strictly inside WORLD_BOUNDS and off asphalt."""
    x0b, x1b, z0b, z1b = WORLD_BOUNDS
    for key in ("hull_world", "polygon_world"):
        src = bld.get(key) or []
        if len(src) < 3:
            continue
        if any(not (x0b - 0.01 <= float(p[0]) <= x1b + 0.01 and z0b - 0.01 <= float(p[1]) <= z1b + 0.01) for p in src):
            continue
        clean = _clean_poly(src, eps=0.35, max_pts=12)
        if len(clean) < 3:
            continue
        base = _ensure_ccw(clean)
        for fac in (1.0, 0.92, 0.84, 0.76, 0.68, 0.60, 0.52, 0.44, 0.38, 0.32, 0.26):
            test = _shrink_toward(base, fac) if fac < 1.0 else base
            if abs(_poly_area(test)) < min_area:
                break
            if any(not (x0b + 0.05 <= p[0] <= x1b - 0.05 and z0b + 0.05 <= p[1] <= z1b - 0.05) for p in test):
                continue
            for pad in (0.65, 0.42, 0.25, 0.12, 0.03):
                if _poly_edges_clear(sc, test, pad=pad):
                    return test
    return None


def _fit_footprint_shifted(sc, bld, min_area=2.5, max_shift=4.0, step=0.5, avoid_fps=None):
    """Cycle 7: shifted-shrink fallback for asphalt-wrapped / neighbor-blocked L-shaped GT hulls.
    Searches shrunk copies of the hull shifted up to +/-max_shift metres inside the original hull
    for a placement that is strictly inside WORLD_BOUNDS, clear of GM_ASPHALT (tiny pad) and
    topologically inside the hull interior. Keeps the largest-area valid placement."""
    x0b, x1b, z0b, z1b = WORLD_BOUNDS
    for key in ("hull_world", "polygon_world"):
        src = bld.get(key) or []
        if len(src) < 3:
            continue
        if any(not (x0b - 0.01 <= float(p[0]) <= x1b + 0.01 and z0b - 0.01 <= float(p[1]) <= z1b + 0.01) for p in src):
            continue
        clean = _clean_poly(src, eps=0.35, max_pts=12)
        if len(clean) < 3:
            continue
        base = _ensure_ccw(clean)
        hull_area = abs(_poly_area(base))
        n_shift = int(round(max_shift / step))
        shifts = [(i * step, j * step) for i in range(-n_shift, n_shift + 1) for j in range(-n_shift, n_shift + 1)]
        shifts.sort(key=lambda s: (math.hypot(s[0], s[1]), s[0], s[1]))
        best = None
        best_area = 0.0
        for fac in (0.92, 0.84, 0.76, 0.68, 0.60, 0.52, 0.46, 0.40, 0.34, 0.28, 0.22):
            shr = _shrink_toward(base, fac)
            sa = abs(_poly_area(shr))
            if sa < min_area:
                break
            if sa <= best_area:
                continue
            # drop shifts that cannot improve area (best area already >= sa means break)
            found_this = False
            for (dx, dz) in shifts:
                test = [(p[0] + dx, p[1] + dz) for p in shr]
                if any(not (x0b + 0.05 <= p[0] <= x1b - 0.05 and z0b + 0.05 <= p[1] <= z1b - 0.05) for p in test):
                    continue
                # centroid + vertices should stay within the original hull (for shifted partial fits, require
                # all vertices either inside hull or within 0.15m of a hull boundary — interior placement)
                cx_t, cz_t = _poly_centroid(test)
                if not _pt_in_poly_early((cx_t, cz_t), base):
                    continue
                in_cnt = sum(1 for p in test if _pt_in_poly_early(p, base))
                if in_cnt < max(2, (len(test) + 1) // 2):
                    continue
                if avoid_fps and _fp_overlaps_any(test, avoid_fps):
                    continue
                if not _poly_edges_clear(sc, test, pad=0.03):
                    continue
                best = test
                best_area = sa
                found_this = True
                break
            if found_this and fac <= 0.34:
                break
        if best is not None:
            return _ensure_ccw(best)
    return None


def _fp_overlaps_any(fp, bld_fps, margin=0.0):
    """True if polygon fp overlaps any existing built footprint (centroid/vertex/midpoint containment)."""
    if not bld_fps:
        return False
    n = len(fp)
    fcx, fcz = _poly_centroid(fp)
    probe = [(fcx, fcz)]
    for i in range(n):
        a, b = fp[i], fp[(i + 1) % n]
        probe.append(a)
        probe.append(((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5))
    for e in bld_fps:
        e_fp = e[0] if isinstance(e, (tuple, list)) else e
        if len(e_fp) < 3:
            continue
        for q in probe:
            if _pt_in_poly_early(q, e_fp):
                return True
        ecx, ecz = _poly_centroid(e_fp)
        if _pt_in_poly_early((ecx, ecz), fp):
            return True
    return False


def _sample_poly_interior(poly, n=8):
    """Deterministic grid sample points strictly inside a polygon (for fractional containment tests)."""
    xs = [p[0] for p in poly]
    zs = [p[1] for p in poly]
    x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
    out = []
    for i in range(n):
        for j in range(n):
            q = (x0 + (i + 0.5) * (x1 - x0) / n, z0 + (j + 0.5) * (z1 - z0) / n)
            if _pt_in_poly_early(q, poly):
                out.append(q)
    return out if out else [_poly_centroid(poly)]


def _fp_contained_in_any(fp, bld_fps, min_frac=0.88, area_ratio=0.5):
    """True if fp is >=min_frac inside an existing much-larger footprint, or a near-duplicate of one."""
    sp = _sample_poly_interior(fp, 8)
    fcx, fcz = _poly_centroid(fp)
    fa = abs(_poly_area(fp))
    for e in bld_fps:
        e_fp = e[0] if isinstance(e, (tuple, list)) else e
        if len(e_fp) < 3:
            continue
        ea = abs(_poly_area(e_fp))
        ecx, ecz = _poly_centroid(e_fp)
        if fa < ea * area_ratio:
            frac = sum(1 for q in sp if _pt_in_poly_early(q, e_fp)) / float(len(sp))
            if frac >= min_frac:
                return True
        # near-duplicate: centroid inside, similar area, nearby centroids
        if _pt_in_poly_early((fcx, fcz), e_fp) and abs(fa - ea) / max(fa, ea, 1e-6) < 0.18 and math.hypot(fcx - ecx, fcz - ecz) < 2.5:
            return True
    return False


def _block_for_x(x, subblocks):
    for sb in subblocks:
        x0, x1 = sb["bounds"][0], sb["bounds"][1]
        if x0 <= x < x1:
            return sb["key"]
    return None


# ---------------------------------------------------------------------------
# Low-level geometry helpers
# ---------------------------------------------------------------------------

def _w2l(sc, wx, wy, wz):
    return sc.to_local(wx, wy, wz)


def _add_world_box(sc, x0, x1, y0, y1, z0, z1, mat, uv_scale=0.5):
    lx0, ly0, lz0 = sc.to_local(min(x0, x1), min(y0, y1), min(z0, z1))
    lx1, ly1, lz1 = sc.to_local(max(x0, x1), max(y0, y1), max(z0, z1))
    pmin = (min(lx0, lx1), min(ly0, ly1), min(lz0, lz1))
    pmax = (max(lx0, lx1), max(ly0, ly1), max(lz0, lz1))
    sc.mesh.add_box_world(pmin, pmax, mat, uv_scale=uv_scale, skip_bottom=True)


def _emit_quad_out(sc, w_pts, mat, uvs=None, smooth=False, force_up=False):
    """Emit a world-space quad with automatic outward winding relative to an expected normal or up.
    w_pts: 4 world (wx, wy, wz) points. If force_up, ensure +Y up normal.
    For walls, caller passes points in order so that (p1-p0)x(p3-p0) points outward (right-hand rule),
    and we verify by passing optional `out_hint` via closure below.
    """
    l_pts = [sc.to_local(*p) for p in w_pts]
    idxs = [sc.mesh.add_vert(*p) for p in l_pts]
    if uvs is None:
        # auto meter UVs
        if force_up:
            uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        else:
            uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=smooth)


def _emit_wall_quad(sc, a, b, y0, y1, mat, u0=0.0, u_scale=0.5, v_scale=0.5, outward_hint=None):
    """Emit vertical wall quad between world XZ points a->b, y0..y1, with outward normal (-uz, ux)
    if a->b follows physical CCW polygon order. Verifies with outward_hint (world nx, nz)."""
    dx, dz = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dz)
    if L < 1e-4:
        return
    nx, nz = -dz / L, dx / L
    p0 = (a[0], y0, a[1])
    p1 = (b[0], y0, b[1])
    p2 = (b[0], y1, b[1])
    p3 = (a[0], y1, a[1])
    w_pts = [p0, p1, p2, p3]
    l_pts = [sc.to_local(*p) for p in w_pts]
    # local Blender coords: X=wx, Y=-wz, Z=wy. Outward world (nx,0,nz) -> local (nx, -nz, 0)
    e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1], l_pts[1][2] - l_pts[0][2])
    e2 = (l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1], l_pts[3][2] - l_pts[0][2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    cnz = e1[0] * e2[1] - e1[1] * e2[0]
    wnx, wnz = (outward_hint if outward_hint is not None else (nx, nz))
    if cnx * wnx + cny * (-wnz) < 0.0:
        l_pts = [l_pts[1], l_pts[0], l_pts[3], l_pts[2]]
        w_pts = [w_pts[1], w_pts[0], w_pts[3], w_pts[2]]
    u_len = L * u_scale
    v_len = (y1 - y0) * v_scale
    idxs = [sc.mesh.add_vert(*p) for p in l_pts]
    sc.mesh.add_face(idxs, mat, uvs=[(u0, 0.0), (u0 + u_len, 0.0), (u0 + u_len, v_len), (u0, v_len)], smooth=False)


def _emit_horizontal_quad(sc, pts_xz, y_or_fn, mat, u_scale=0.5, upward=True):
    """Emit a planar/polygon horizontal face (triangle fan for convex/simple polygons) at y or per-vertex y."""
    if len(pts_xz) < 3:
        return
    if callable(y_or_fn):
        ys = [y_or_fn(p[0], p[1]) for p in pts_xz]
    else:
        ys = [float(y_or_fn)] * len(pts_xz)
    # fan from 0
    for i in range(1, len(pts_xz) - 1):
        tri_w = [(pts_xz[0][0], ys[0], pts_xz[0][1]),
                 (pts_xz[i][0], ys[i], pts_xz[i][1]),
                 (pts_xz[i + 1][0], ys[i + 1], pts_xz[i + 1][1])]
        l_pts = [sc.to_local(*p) for p in tri_w]
        e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1], l_pts[1][2] - l_pts[0][2])
        e2 = (l_pts[2][0] - l_pts[0][0], l_pts[2][1] - l_pts[0][1], l_pts[2][2] - l_pts[0][2])
        # local +Z up ~ e1x * e2y - e1y * e2x
        up = (e1[0] * e2[1] - e1[1] * e2[0]) >= 0.0
        if up != upward:
            l_pts = [l_pts[0], l_pts[2], l_pts[1]]
        idxs = [sc.mesh.add_vert(*p) for p in l_pts]
        sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)], smooth=False)


def _emit_window(sc, fr, uc, wy0, ww, wh, frame_mat, style="simple", deep=False):
    """German window using THA7WindowAtlasDE glass with 3D framing.

    deep=False: compact proud frame backplate + glass + projecting sill (+ center mullion).
    deep=True : recessed glass at +0.035m with projecting 3D outer frame/jamb strips at +0.15m,
                baked dark reveal strips, center mullion at +0.14m and deep projecting sill (+0.17m).
    """
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def quad(ua, ub, ya, yb, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
        w_pts = [pt(ua, ya, d), pt(ub, ya, d), pt(ub, yb, d), pt(ua, yb, d)]
        l_pts = [sc.to_local(*p) for p in w_pts]
        e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1], l_pts[1][2] - l_pts[0][2])
        e2 = (l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1], l_pts[3][2] - l_pts[0][2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        if cnx * nx + cny * (-nz) < 0.0:
            l_pts = [l_pts[1], l_pts[0], l_pts[3], l_pts[2]]
        idxs = [sc.mesh.add_vert(*p) for p in l_pts]
        u0_, v0_, u1_, v1_ = uv
        sc.mesh.add_face(idxs, mat, uvs=[(u0_, v0_), (u1_, v0_), (u1_, v1_), (u0_, v1_)], smooth=False)

    if not deep:
        # Frame backplate (slightly larger than glass, reads as painted frame border around pane)
        quad(u0 - 0.08, u1 + 0.08, y0 - 0.08, y1 + 0.08, 0.030, frame_mat)
        # Glass pane proud of frame
        quad(u0, u1, y0, y1, 0.056, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.46, 0.94))
        # Projecting 3D sill
        quad(u0 - 0.11, u1 + 0.11, y0 - 0.115, y0 - 0.080, 0.105, frame_mat)
        if style != "simple":
            um = uc
            quad(um - 0.035, um + 0.035, y0, y1, 0.062, frame_mat)
        return

    # Deep 3D reveal: dark recessed glass at d=0.038, proud surround frame at d=0.150
    fw = 0.085  # frame bar width
    quad(u0, u1, y0, y1, 0.038, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.46, 0.94))
    rd = 0.075
    # outer projecting frame bars (painted frame_mat) at d=0.150
    d_outer = 0.150
    quad(u0 - fw, u0, y0 - fw, y1 + fw, d_outer, frame_mat)
    quad(u1, u1 + fw, y0 - fw, y1 + fw, d_outer, frame_mat)
    quad(u0, u1, y1, y1 + fw, d_outer, frame_mat)
    quad(u0, u1, y0 - fw, y0, d_outer, frame_mat)
    # glass mullion (vertical center) + transom at 1/3 height (casement look)
    um = uc
    quad(um - 0.040, um + 0.040, y0, y1, 0.140, frame_mat)
    if style != "simple" and wh > 1.15:
        yt = y0 + wh * 0.68
        quad(u0, u1, yt - 0.034, yt + 0.034, 0.140, frame_mat)
    # deep projecting 3D sill with front lip
    quad(u0 - 0.16, u1 + 0.16, y0 - 0.125, y0 - 0.075, 0.175, frame_mat)
    quad(u0 - 0.16, u1 + 0.16, y0 - 0.185, y0 - 0.125, 0.175, "WhiteAccentDE", uv=(0, 0, 1, 1))


def _edge_normal(a, b):
    dx, dz = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dz) or 1.0
    return dx / L, dz / L, -dz / L, dx / L, L


def _face_frame(a, b):
    ux, uz, nx, nz, L = _edge_normal(a, b)
    return {"p0": (a[0], a[1]), "ux": ux, "uz": uz, "nx": nx, "nz": nz, "L": L}


def _edge_max_ground(sc, a, b, step=1.5):
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    n = max(1, int(math.ceil(L / step)))
    vals = []
    for k in range(n + 1):
        t = k / float(n)
        x = a[0] + (b[0] - a[0]) * t
        z = a[1] + (b[1] - a[1]) * t
        vals.append(sc.ground_y(x, z))
    return max(vals), min(vals)


# ---------------------------------------------------------------------------
# Pitched roof helpers (compact)
# ---------------------------------------------------------------------------

def _emit_roof(sc, fp, eave_y, roof_type, roof_mat, wall_mat, index):
    """Emit compact gable or hip roof over CCW footprint `fp` (world XZ) at eave_y.
    For gable roofs uses the longest axis; emits gable wall triangles + 2 roof slopes.
    For hip roofs uses ridge along the longer OBB axis with 4 slopes.
    """
    n = len(fp)
    if n < 3:
        return eave_y + 1.5
    # Use OBB to define a clean rectangular pitched roof if polygon is near-rectangular
    try:
        obb, met = kbk.oriented_rect_from_poly(fp)
    except Exception:
        return eave_y + 1.2
    L, W = met["length"], met["width"]
    if W > L:
        L, W = W, L
    if W < 3.0:
        W = 3.0
    cx, cz = _poly_centroid(fp)
    # OBB corners in physical CCW order
    obb_ccw = _ensure_ccw(obb)
    # Find long axis direction from obb_ccw: edge with max length
    best_i = max(range(4), key=lambda i: math.hypot(obb_ccw[(i + 1) % 4][0] - obb_ccw[i][0], obb_ccw[(i + 1) % 4][1] - obb_ccw[i][1]))
    a0, a1 = obb_ccw[best_i], obb_ccw[(best_i + 1) % 4]
    ux, uz, nx, nz, Llong = _edge_normal(a0, a1)
    # short axis vector from a0 to previous corner (inward for CCW: -n)
    # midpoint of long edges
    # short width vector
    p_a = obb_ccw[(best_i + 3) % 4]
    dxs, dzs = p_a[0] - a0[0], p_a[1] - a0[1]
    Wshort = math.hypot(dxs, dzs) or W
    sx, sz = dxs / Wshort, dzs / Wshort  # direction along short side from long-edge-0 to long-edge-1

    rise = min(3.4, max(1.1, Wshort * (0.30 if roof_type == "gable" else 0.42)))
    ridge_y = eave_y + rise
    over = 0.38 if roof_type == "gable" else 0.30
    if roof_type == "hip":
        # hip inset along long axis
        inset = min(Wshort * 0.42, Llong * 0.30)
        ra = (a0[0] + ux * inset, a0[1] + uz * inset)
        rb = (a1[0] - ux * inset, a1[1] - uz * inset)
        # shift ridge to centerline between long edges
        ox, oz = sx * (Wshort * 0.5), sz * (Wshort * 0.5)
        ra_r = (ra[0] + ox, ra[1] + oz)
        rb_r = (rb[0] + ox, rb[1] + oz)
        # base corners lifted/expanded slightly
        c0 = (a0[0] - ux * over - sx * over, a0[1] - uz * over - sz * over)
        c1 = (a1[0] + ux * over - sx * over, a1[1] + uz * over - sz * over)
        c2 = (a1[0] + ux * over + sx * (Wshort + over), a1[1] + uz * over + sz * (Wshort + over))
        c3 = (a0[0] - ux * over + sx * (Wshort + over), a0[1] - uz * over + sz * (Wshort + over))
        # 4 slopes as quads/triangles: long side 0-1, end 1-2, long side 2-3, end 3-0
        l_mid = (lerp2(ra_r, rb_r, 0.5))
        _roof_quad(sc, c0, c1, rb_r, ra_r, roof_mat)
        _roof_quad(sc, c1, c2, rb_r, rb_r, roof_mat)  # degenerate -> triangle
        _roof_quad(sc, c2, c3, ra_r, rb_r, roof_mat)
        _roof_quad(sc, c3, c0, ra_r, ra_r, roof_mat)
    else:
        # gable: ridge at mid-span along short axis, full length + overhang on gable ends
        ox, oz = sx * (Wshort * 0.5), sz * (Wshort * 0.5)
        e0 = (a0[0] - ux * over, a0[1] - uz * over)
        e1 = (a1[0] + ux * over, a1[1] + uz * over)
        ra_r = (e0[0] + ox, e0[1] + oz)
        rb_r = (e1[0] + ox, e1[1] + oz)
        c0 = (a0[0] - ux * over - sx * over, a0[1] - uz * over - sz * over)
        c1 = (a1[0] + ux * over - sx * over, a1[1] + uz * over - sz * over)
        c2 = (a1[0] + ux * over + sx * (Wshort + over), a1[1] + uz * over + sz * (Wshort + over))
        c3 = (a0[0] - ux * over + sx * (Wshort + over), a0[1] - uz * over + sz * (Wshort + over))
        slope_a = eave_y + 0.0
        # slopes
        _roof_quad(sc, c0, c1, rb_r, ra_r, roof_mat)
        _roof_quad(sc, c2, c3, ra_r, rb_r, roof_mat)
        # gable triangles at the two ends
        _roof_gable_tri(sc, a0, a1, ox, oz, eave_y, ridge_y, wall_mat)
        _roof_gable_tri(sc, a1, a0, ox, oz, eave_y, ridge_y, wall_mat)
    # simple soffit closure / fascia skipped for budget
    return rise


def lerp2(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def _roof_quad(sc, b0, b1, r1, r0, mat):
    """Roof slope quad between bottom edge b0-b1 and ridge edge r0-r1 (may be degenerate r0==r1)."""
    pts_w = []
    if abs(r0[0] - r1[0]) < 1e-4 and abs(r0[1] - r1[1]) < 1e-4:
        # triangle: skip degenerate quad
        return _roof_tri(sc, b0, b1, r0, mat)
    for p, y in ((b0, 0.0),):
        pass
    raise NotImplementedError


def _roof_tri(sc, b0, b1, r, mat):
    pass


# ---------------------------------------------------------------------------
# Custom compact building builder
# ---------------------------------------------------------------------------

def _pick_style(bld, idx):
    nm = ((bld.get("name") or "") + " " + (bld.get("shop_name") or "")).lower()
    bt = (bld.get("building_type") or "").lower()
    rs = (bld.get("roof_shape") or "").lower()
    area = float(bld.get("area_m2") or 0.0)
    h = float(bld.get("height_m") or 10.0)

    # Default residential warm plaster palette
    if bt in ("retail", "commercial", "industrial", "warehouse", "supermarket") or area >= 650.0:
        wall = "plaster_grey_de" if idx % 2 == 0 else "plaster_cream_de"
        if "lidl" in nm:
            wall = "WhiteWallDE"
        elif "edeka" in nm:
            wall = "plaster_cream_de"
        roof = "flat"
        roof_mat = "roof_slate_de"
    elif bt in ("church",):
        wall = "stone_wall_de"
        roof = "gable"
        roof_mat = "roof_slate_de"
    elif bt in ("garage", "garages", "roof", "carport"):
        wall = "plaster_grey_de"
        roof = "flat"
        roof_mat = "roof_slate_de"
    else:
        wall = WALL_MATS[(idx * 3 + bld.get("cz", 0) and int(abs(bld.get("cz", 0)) * 3) % len(WALL_MATS)) % len(WALL_MATS)]
        # Enforce warm white/cream/ochre emphasis (avoid too much grey/brick in residential)
        r = abs((int(bld.get("cx", 0) * 13 + bld.get("cz", 0) * 7 + idx * 5)))
        r %= 10
        if r < 3:
            wall = "plaster_cream_de"
        elif r < 5:
            wall = "plaster_warm_de"
        elif r < 7:
            wall = "plaster_cream_de"
        elif r < 8:
            wall = "plaster_grey_de"
        elif r < 9:
            wall = "brick_red_de"
        else:
            wall = "plaster_warm_de"
        if rs == "flat" or h >= 16.0:
            roof = "flat"
            roof_mat = "roof_slate_de"
        elif "hip" in rs or r == 2:
            roof = "hip"
            roof_mat = "roof_clay_de" if r % 2 == 0 else "roof_slate_de"
        else:
            roof = "gable"
            roof_mat = "roof_clay_de" if r != 4 else "roof_slate_de"
    return wall, roof, roof_mat, bt, nm, area, h


# Per-block deep-window stride: 1 = deep reveals on all street faces; 2 = only even-indexed buildings (tight e block)
_DEEP_WIN_STRIDE = 1
# Cycle 7 per-block residential polish flags (set in build_sector loop):
#  _ROOF_VARIETY_BLOCK: extra PBR roof colour tints (budget-safe on c1/c4 only)
#  _RES_POLISH_BLOCK  : larger white dormers with framed windows (skip on tight e block)
_ROOF_VARIETY_BLOCK = False
_RES_POLISH_BLOCK = True


def _build_compact_building(sc, bld, bounds, idx, block_id, stats, prefit_fp=None):
    """Lean custom building: walls + windows (all faces) + gable/hip/flat roof + chimneys/balconies."""
    fp = prefit_fp if prefit_fp is not None else _fit_footprint(sc, bld)
    if fp is None:
        return None
    n = len(fp)
    cx, cz = _poly_centroid(fp)
    try:
        stats.setdefault("bld_fps", []).append((fp, float(bld.get("area_m2") or 0.0), str(bld.get("building_type") or "")))
    except Exception:
        pass
    raw_area = float(bld.get("area_m2") or 0.0)
    lean = bool(bld.get("_lean"))
    # ---- Compact garage / carport / tiny low outbuilding pass (reclaimed small footprints) ----
    if raw_area < 16.0 or (str(bld.get("building_type") or "") in ("garage", "garages", "carport", "roof") and raw_area < 40.0) or abs(_poly_area(fp)) < 14.0:
        gys_g = []
        gmin_g, gmax_g = 1e9, -1e9
        for i in range(n):
            emx, emn = _edge_max_ground(sc, fp[i], fp[(i + 1) % n], step=2.0)
            gys_g.append(emx); gmin_g = min(gmin_g, emn); gmax_g = max(gmax_g, emx)
        base_g = gmax_g + 0.14
        eave_g = base_g + min(2.85, max(2.35, float(bld.get("height_m") or 2.85) - 0.35))
        wm = "plaster_grey_de" if idx % 3 else "brick_sand_de"
        rm = "roof_slate_de" if idx % 2 else "roof_clay_de"
        for i in range(n):
            a, b = fp[i], fp[(i + 1) % n]
            _emit_wall_quad(sc, a, b, gmin_g - 1.6, base_g + 0.40, "plinth_dark_de", u_scale=0.5, v_scale=0.5)
            _emit_wall_quad(sc, a, b, base_g + 0.40, eave_g, wm, u_scale=0.5, v_scale=0.5)
        # low pitched or flat cap depending on aspect
        lens = [math.hypot(fp[(i + 1) % n][0] - fp[i][0], fp[(i + 1) % n][1] - fp[i][1]) for i in range(n)]
        if abs(_poly_area(fp)) >= 14.0 and (idx % 3 != 2):
            roof_top_g = eave_g + _emit_compact_roof(sc, fp, eave_g, "gable" if idx % 2 == 0 else "hip", rm, wm, idx)
        else:
            _emit_horizontal_quad(sc, fp, eave_g + 0.16, rm, upward=True)
            for i in range(n):
                _emit_wall_quad(sc, fp[i], fp[(i + 1) % n], eave_g, eave_g + 0.30, wm, u_scale=0.5, v_scale=0.5)
            roof_top_g = eave_g + 0.30
        # garage door quad on longest edge if long enough (GarageDoorSteelDE is NON-emissive)
        mi = max(range(n), key=lambda i: lens[i])
        if lens[mi] >= 2.6 and lens[mi] <= 9.5:
            a, b = fp[mi], fp[(mi + 1) % n]
            fr = _face_frame(a, b)
            uc = fr["L"] * 0.5
            emx, _ = _edge_max_ground(sc, a, b)
            gw = min(2.6, fr["L"] * 0.62)
            gy0 = max(base_g, emx + 0.16)
            gh = min(2.05, eave_g - gy0 - 0.25)
            if gh >= 1.4:
                ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
                p0x, p0z = fr["p0"]
                qd = [(p0x + ux * (uc - gw / 2) + nx * 0.05, gy0, p0z + uz * (uc - gw / 2) + nz * 0.05),
                      (p0x + ux * (uc + gw / 2) + nx * 0.05, gy0, p0z + uz * (uc + gw / 2) + nz * 0.05),
                      (p0x + ux * (uc + gw / 2) + nx * 0.05, gy0 + gh, p0z + uz * (uc + gw / 2) + nz * 0.05),
                      (p0x + ux * (uc - gw / 2) + nx * 0.05, gy0 + gh, p0z + uz * (uc - gw / 2) + nz * 0.05)]
                _emit_quad_out_hint(sc, qd, "GarageDoorSteelDE", (nx, nz))
        _reg_collision_safe(sc, f"{block_id}_g{idx:03d}", "garage", fp, gmin_g, eave_g - gmin_g + 0.2)
        stats["blds"] += 1
        return {"fp": fp, "eave_y": eave_g, "roof": "flat", "h_total": eave_g - gmax_g}

    wall_mat, roof, roof_mat, bt, nm, area, h_total = _pick_style(bld, idx)
    # Cycle 3/4 roof massing variety: mix hip/half-hip/cross-gable/gable + ridge orientation changes
    if roof in ("gable", "hip") and str(bld.get("building_type") or "") not in ("retail", "commercial", "industrial", "warehouse"):
        rv = abs(int(cx * 11 + cz * 17 + idx * 13)) % 12
        if rv in (0, 3):
            roof = "hip"
        elif rv in (1, 5, 8):
            roof = "half_hip"
        elif rv == 7:
            roof = "cross_gable"
        else:
            roof = "gable"
    if roof == "hip" and idx % 2:
        roof_mat = "roof_clay_de" if idx % 4 == 1 else "roof_slate_de"
    # Cycle 7: extra PBR roof colour variety on C1/C4 residential (terracotta red / warm brown / charcoal)
    if _ROOF_VARIETY_BLOCK and roof != "flat" and bt not in ("retail", "commercial", "industrial", "warehouse", "garage", "garages", "carport", "roof"):
        _rv2 = abs(int(cx * 19 + cz * 31 + idx * 7)) % 10
        if roof_mat == "roof_clay_de":
            if _rv2 in (0, 3):
                roof_mat = "roof_clay_red_de"    # bright terracotta red-brown tiles
            elif _rv2 in (1, 4):
                roof_mat = "roof_brown_de"       # aged warm brown tiles
            elif _rv2 == 6:
                roof_mat = "roof_charcoal_de"    # dark anthracite tiles
        else:
            if _rv2 in (0, 5):
                roof_mat = "roof_charcoal_de"
            elif _rv2 == 2:
                roof_mat = "roof_brown_de"
    if "lidl" in nm:
        h_total = max(h_total, 7.8)
    elif "edeka" in nm or "lsk" in nm or "rogowski" in nm or "lagerhalle" in nm or "haus sandershausen" in nm:
        h_total = max(h_total, 9.2)
    h_total = max(3.2, min(19.0, float(h_total)))

    # Determine roof/eave/floors. Total height includes roof; eave lower.
    if roof == "flat":
        roof_rise = 0.45
        floor_h = 3.05 if h_total > 13.0 else 2.90
        floors = max(1, min(7, int(round((h_total - 0.85) / floor_h))))
        floor_h = max(2.60, (h_total - 0.85) / floors)
    else:
        # Estimate footprint minor dimension for realistic gable/hip rise
        try:
            _obb_m, _met_m = kbk.oriented_rect_from_poly(fp)
            span_min = min(_met_m["length"], _met_m["width"])
        except Exception:
            xs = [p[0] for p in fp]; zs = [p[1] for p in fp]
            span_min = min(max(xs) - min(xs), max(zs) - min(zs))
        pitch_f = 0.31 if roof in ("gable", "cross_gable") else (0.36 if roof == "half_hip" else 0.40)
        roof_rise = min(3.85, max(1.30, span_min * pitch_f))
        roof_rise = min(h_total * 0.42, roof_rise)
        is_apt = (bt in ("apartments",) or h_total >= 12.2)
        floor_h = 2.80 if is_apt else (2.95 if h_total > 9.5 else 2.80)
        floors = max(1, min(5, int(round((h_total - roof_rise - 0.55) / floor_h))))
        if is_apt and floors < 3:
            floors = 3
        floor_h = max(2.55, (h_total - roof_rise - 0.55) / floors)

    # Compute per-vertex & global ground across footprint edges
    edge_gy = []
    gmin_all = 1e9
    gmax_all = -1e9
    for i in range(n):
        a, b = fp[i], fp[(i + 1) % n]
        emx, emn = _edge_max_ground(sc, a, b)
        edge_gy.append(emx)
        gmin_all = min(gmin_all, emn)
        gmax_all = max(gmax_all, emx)

    # Building base / plinth top: above max terrain corner (or moderately on huge sloped halls)
    base_top = gmax_all + 0.16
    # For huge flat halls, step base_top on slope: use per-face base_top = edge_max + 0.16 and bury all walls to gmin-1.6
    eave_y = base_top + floors * floor_h
    # total height check: wall height from gmax_all to eave_y
    pillar_depth = (gmin_all - base_top) - 1.5  # extend down to gmin - 1.5

    # Emit walls: one quad per edge down to ground + buried skirt, plus plinth band & upper wall
    for i in range(n):
        a, b = fp[i], fp[(i + 1) % n]
        ux, uz, nx, nz, L = _edge_normal(a, b)
        if L < 0.8:
            continue
        wall_bot = gmin_all - 1.8
        # For tall/sloped buildings, ensure wall extends down to cover ground gap at every edge
        # Split wall vertically into buried/base plinth (to base_top) and upper facade
        plinth_top = base_top + 0.55
        # Main upper wall: base_top + 0.55 -> eave_y (wall material)
        _emit_wall_quad(sc, a, b, plinth_top, eave_y, wall_mat, u_scale=0.5, v_scale=0.5)
        # Plinth band: base_top -> base_top + 0.55 (darker plinth)
        _emit_wall_quad(sc, a, b, base_top, plinth_top, "plinth_dark_de", u_scale=0.5, v_scale=0.5)
        # Buried skirt: wall_bot -> base_top (same wall/plinth material to seal gap)
        _emit_wall_quad(sc, a, b, wall_bot, base_top, "plinth_dark_de", u_scale=0.5, v_scale=0.5)

    # Flat roof cap (if flat) or pitched roof
    if roof == "flat":
        # roof slab top at eave_y + 0.25; add parapet rim band
        cap_y = eave_y + 0.28
        _emit_horizontal_quad(sc, fp, cap_y, roof_mat, upward=True)
        # parapet outer band from eave_y to cap_y + 0.25
        for i in range(n):
            a, b = fp[i], fp[(i + 1) % n]
            _emit_wall_quad(sc, a, b, eave_y, cap_y + 0.22, wall_mat, u_scale=0.5, v_scale=0.5)
        roof_top_y = cap_y + 0.22
    else:
        # gable / hip / half-hip / cross-gable roof (+ gutters/ridge cap on pitched residential roofs)
        _roof_is_res = bt not in ("retail", "commercial", "industrial", "warehouse", "garage", "garages", "roof", "carport")
        roof_top_y = eave_y + _emit_compact_roof(sc, fp, eave_y, roof, roof_mat, wall_mat, idx,
                                                 wall_base_y=base_top,
                                                 with_details=bool(_roof_is_res and (idx % 2 == 0)) and not lean)

    # Windows on ALL faces (guaranteed sill >= max_edge_ground + 0.90!)
    frame_mat = FRAME_MATS[idx % len(FRAME_MATS)]
    is_res = bt not in ("retail", "commercial", "industrial", "warehouse", "garage", "garages", "roof", "carport")
    is_flat_hall = (roof == "flat")
    for i in range(n):
        a, b = fp[i], fp[(i + 1) % n]
        fr = _face_frame(a, b)
        L = fr["L"]
        if L < 3.2:
            continue
        # Detect street-facing edge: probe asphalt 2..8m outward from edge midpoint(s)
        is_street_face = False
        if is_res:
            for tprobe in (0.35, 0.5, 0.65):
                _mx = a[0] + (b[0] - a[0]) * tprobe + fr["nx"] * 2.4
                _mz = a[1] + (b[1] - a[1]) * tprobe + fr["nz"] * 2.4
                if sc.is_asphalt(_mx, _mz) or sc.is_asphalt(_mx + fr["nx"] * 2.4, _mz + fr["nz"] * 2.4):
                    is_street_face = True
                    break
            if not is_street_face and (i % 2 == 0) and (idx % 2 == 0):
                # corner plots: deep-reveal at least one visible facade deterministically
                is_street_face = True
        # Max local ground along this edge (+ small margin for outward pavement)
        emx, emn = _edge_max_ground(sc, a, b)
        u_off = min(0.95, L * 0.14)
        usable = max(0.8, L - 2.0 * u_off)
        bay_w = 4.7 if is_res else 5.8
        max_bays = 2 if lean else (3 if is_res else 4)
        nb = max(1, min(max_bays, int(round(usable / bay_w))))
        ww = min(1.35 if is_res else 1.65, (usable / max(1, nb)) * 0.46)
        if ww < 0.55:
            continue
        if lean and is_res and not is_street_face and i % 2 == 1:
            continue
        # Per-floor window vertical layout; window bottom is ABOVE base_top + plinth + 0.90 etc.
        for fl in range(floors):
            if fl == 0:
                # MANDATORY: ground-floor sill >= highest local terrain/paving corner + 0.90 m
                wy0 = max(base_top + 0.90, emx + 0.90)
            else:
                wy0 = base_top + fl * floor_h + 0.82
            wh = min(1.42, floor_h - 1.08)
            if wh < 0.60:
                wh = 0.60
            if wy0 + wh > eave_y - 0.22:
                wy0 = max(base_top + 0.40, eave_y - 0.22 - wh)
                if fl == 0 and wy0 < emx + 0.90:
                    wy0 = emx + 0.90
                    wh = min(wh, eave_y - 0.12 - wy0)
                    if wh < 0.55:
                        continue
            wstyle = "casement" if (fl == 0 and is_res) else "simple"
            use_deep = bool(is_street_face and is_res and fl == 0 and wh >= 0.85 and (idx % _DEEP_WIN_STRIDE == 0) and not lean)
            for bi in range(nb):
                uc = u_off + usable * (bi + 0.5) / nb
                _emit_window(sc, fr, uc, wy0, ww, wh, frame_mat, style=wstyle, deep=use_deep)

    # Ground-floor entry door on longest edge for residential (simple recessed/colored door)
    if is_res and floors >= 1:
        # pick longest edge
        lens = [math.hypot(fp[(i + 1) % n][0] - fp[i][0], fp[(i + 1) % n][1] - fp[i][1]) for i in range(n)]
        mi = max(range(n), key=lambda i: lens[i])
        if lens[mi] >= 5.0:
            a, b = fp[mi], fp[(mi + 1) % n]
            fr = _face_frame(a, b)
            emx, _ = _edge_max_ground(sc, a, b)
            uc = fr["L"] * 0.5
            ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            p0x, p0z = fr["p0"]
            dy0 = max(base_top, emx + 0.12)
            dh = min(2.12, eave_y - dy0 - 0.5)
            if dh >= 1.65:
                u0, u1 = uc - 0.50, uc + 0.50
                w_pts = [
                    (p0x + ux * u0 + nx * 0.05, dy0, p0z + uz * u0 + nz * 0.05),
                    (p0x + ux * u1 + nx * 0.05, dy0, p0z + uz * u1 + nz * 0.05),
                    (p0x + ux * u1 + nx * 0.05, dy0 + dh, p0z + uz * u1 + nz * 0.05),
                    (p0x + ux * u0 + nx * 0.05, dy0 + dh, p0z + uz * u0 + nz * 0.05),
                ]
                _emit_quad_out_hint(sc, w_pts, "DarkMetalFrameDE", (nx, nz))
                # Cycle 6: oriented entry-door canopy slab + side brackets aligned to facade yaw (fixes old axis-aligned box)
                can_d = 0.56
                can_y0 = dy0 + dh + 0.06
                can_y1 = can_y0 + 0.095
                cw_u = 0.74
                c_pts = [
                    (p0x + ux * (uc - cw_u) + nx * 0.04, can_y0, p0z + uz * (uc - cw_u) + nz * 0.04),
                    (p0x + ux * (uc + cw_u) + nx * 0.04, can_y0, p0z + uz * (uc + cw_u) + nz * 0.04),
                    (p0x + ux * (uc + cw_u) + nx * can_d, can_y0, p0z + uz * (uc + cw_u) + nz * can_d),
                    (p0x + ux * (uc - cw_u) + nx * can_d, can_y0, p0z + uz * (uc - cw_u) + nz * can_d),
                ]
                if not any(sc.is_asphalt(q[0], q[2]) for q in c_pts):
                    # top face
                    sc.mesh.add_quad_auto_uv(
                        sc.to_local(c_pts[0][0], can_y1, c_pts[0][2]),
                        sc.to_local(c_pts[1][0], can_y1, c_pts[1][2]),
                        sc.to_local(c_pts[2][0], can_y1, c_pts[2][2]),
                        sc.to_local(c_pts[3][0], can_y1, c_pts[3][2]),
                        "plinth_dark_de", force_up=True, uv_scale=1.0)
                    # front fascia + side cheeks
                    _emit_quad_out_hint(sc, [(p[0], can_y0, p[2]) for p in (c_pts[3], c_pts[2])] +
                                        [(c_pts[2][0], can_y1, c_pts[2][2]), (c_pts[3][0], can_y1, c_pts[3][2])],
                                        "plinth_dark_de", (nx, nz))
                    _emit_quad_out_hint(sc, [(c_pts[0][0], can_y0, c_pts[0][2]), (c_pts[3][0], can_y0, c_pts[3][2]),
                                             (c_pts[3][0], can_y1, c_pts[3][2]), (c_pts[0][0], can_y1, c_pts[0][2])],
                                        "plinth_dark_de", (-ux, -uz))
                    _emit_quad_out_hint(sc, [(c_pts[1][0], can_y0, c_pts[1][2]), (c_pts[2][0], can_y0, c_pts[2][2]),
                                             (c_pts[2][0], can_y1, c_pts[2][2]), (c_pts[1][0], can_y1, c_pts[1][2])],
                                        "plinth_dark_de", (ux, uz))
                # small concrete entry step threshold at door base (grounded skirt, skipped if any corner on asphalt)
                st_cx = p0x + ux * uc + nx * 0.31
                st_cz = p0z + uz * uc + nz * 0.31
                st_yaw = math.atan2(uz, ux)
                st_ca, st_sa = math.cos(st_yaw), math.sin(st_yaw)
                st_corners = [(st_cx + du * st_ca - dv * st_sa, st_cz + du * st_sa + dv * st_ca)
                              for du, dv in ((-0.72, -0.27), (0.72, -0.27), (0.72, 0.27), (-0.72, 0.27))]
                if not any(sc.is_asphalt(q[0], q[1]) for q in st_corners):
                    _emit_oriented_prism(sc, st_cx, st_cz, 1.44, 0.54, st_yaw, dy0 - 0.42, dy0 + 0.02,
                                         "concrete_conc", cap_top=True, skirt=0.55)
    stats["blds"] += 1
    stats["windows_est"] = stats.get("windows_est", 0)

    # Roof clutter: chimney on pitched residential, HVAC units + skylights on flat commercial
    rng = random.Random(int(abs(cx * 17 + cz * 29)) % 100000)
    if roof in ("gable", "hip", "half_hip") and is_res and floors >= 1 and (idx % 2 == 0) and not lean:
        # chimney offset along ridge with varied brick/plaster finish
        ch_y = roof_top_y - roof_rise * 0.42
        cw = 0.32 if idx % 4 else 0.38
        coff = ((idx * 37) % 7 - 3) * 0.28
        _add_world_box(sc, cx + coff - cw, cx + coff + cw, ch_y, roof_top_y + 0.72, cz - cw, cz + cw, "brick_red_de" if idx % 3 else "brick_sand_de", uv_scale=1.0)
    # Roof dormers + rooflights on residential pitched roofs (gable/hip/half-hip/cross-gable):
    # Cycle 6: oriented along true OBB ridge yaw, varied side/offset/size, plus slim rooflight quads.
    if roof in ("gable", "hip", "half_hip") and is_res and floors >= 1 and roof_rise >= 1.85 and not lean:
        try:
            _obb_d, _met_d = kbk.oriented_rect_from_poly(fp)
            _yd = _met_d["yaw_rad"]
            _Ld, _Wd = _met_d["length"], _met_d["width"]
            d_ca, d_sa = math.cos(_yd), math.sin(_yd)
            d_nx, d_nz = -d_sa, d_ca  # cross-ridge (down-slope) direction
            _over_d = 0.42 if roof in ("gable", "half_hip") else 0.34

            def dP(u, v):
                return (cx + u * d_ca + v * d_nx, cz + u * d_sa + v * d_nz)

            do_dormer = (idx % 3 == 0 or (idx % 5 == 2 and floors >= 2) or (_RES_POLISH_BLOCK and idx % 4 == 1 and floors >= 2)) and _Ld >= 5.6 and _Wd >= 5.4
            if do_dormer:
                side = 1.0 if (idx // 3) % 2 == 0 else -1.0
                if _RES_POLISH_BLOCK:
                    dw = min(2.35, max(1.50, _Ld * 0.24))
                    dd = min(2.55, max(1.55, _Wd * 0.26))
                else:
                    dw = min(2.0, max(1.25, _Ld * 0.21))
                    dd = min(2.3, max(1.35, _Wd * 0.24))
                v_face_abs = max(dd * 0.5 + 0.08, _Wd * 0.25)
                v_off = side * (v_face_abs - dd * 0.5)
                u_off = ((idx * 37) % 5 - 2) * min(0.85, _Ld * 0.075)
                if roof in ("hip", "half_hip"):
                    u_lim = max(0.0, _Ld * 0.5 - min(_Wd * 0.42, _Ld * 0.30) - dw * 0.5 - 0.25)
                    # hip roof ridge spans center; keep dormer within ridge zone
                    u_lim = min(u_lim, _Ld * 0.20)
                    u_off = max(-u_lim, min(u_lim, u_off))
                else:
                    u_off = max(-(_Ld * 0.5 - dw * 0.5 - 0.55), min(_Ld * 0.5 - dw * 0.5 - 0.55, u_off))
                dy0 = eave_y + roof_rise * 0.30
                dh = roof_rise * 0.65
                y_top = dy0 + dh
                y_face_roof = eave_y + roof_rise * (1.0 - (v_face_abs / (_Wd * 0.5 + _over_d)))
                # Cycle 7: twin dormers on large gables / half-hips (polish blocks)
                dormer_slots = [(side, u_off)]
                if _RES_POLISH_BLOCK and roof in ("gable", "half_hip", "cross_gable") and _Ld >= 8.2 and (idx % 4 == 0):
                    u_alt = -u_off if abs(u_off) > 0.45 else (_Ld * 0.26)
                    if abs(u_alt - u_off) >= dw + 0.65 and abs(u_alt) <= _Ld * 0.5 - dw * 0.5 - 0.55:
                        dormer_slots.append((side, u_alt))
                for ds_i, (side, uo) in enumerate(dormer_slots):
                    dc_x, dc_z = dP(uo, v_off)
                    _ok_d = True
                    for su in (-0.5, 0.0, 0.5):
                        for sv in (-0.5, 0.0, 0.5):
                            qx, qz = dP(uo + su * (dw + 0.25), v_off + sv * (dd + 0.25))
                            if sc.is_asphalt(qx, qz):
                                _ok_d = False
                                break
                        if not _ok_d:
                            break
                    if not _ok_d:
                        continue
                    d_body = ("WhiteAccentDE" if (idx % 2 == 0) else "plaster_cream_de") if _RES_POLISH_BLOCK else ("plaster_cream_de" if idx % 2 else wall_mat)
                    _emit_oriented_prism(sc, dc_x, dc_z, dw, dd, _yd, dy0, y_top,
                                         d_body, cap_top=False)
                    # dormer front window (fully above the roof slope line) on the outer (down-slope) face
                    wv = side * (v_face_abs + 0.012)
                    wy_a = max(dy0 + 0.16, y_face_roof + 0.10)
                    wy_b = y_top - 0.12
                    if wy_b - wy_a >= 0.42:
                        wfrac = 0.62 if _RES_POLISH_BLOCK else 0.60
                        wa = dP(uo - dw * wfrac * 0.5, wv)
                        wb = dP(uo + dw * wfrac * 0.5, wv)
                        d_hint = (d_nx * side, d_nz * side)
                        _emit_quad_out_hint(sc, [(wa[0], wy_a, wa[1]), (wb[0], wy_a, wb[1]),
                                                 (wb[0], wy_b, wb[1]), (wa[0], wy_b, wa[1])],
                                            "THA7WindowAtlasDE", d_hint)
                        if _RES_POLISH_BLOCK:
                            # crisp white window frame bars + centre mullion for dormer visibility
                            wb_u = dw * wfrac * 0.5
                            fbar = 0.065
                            wv_f = side * (v_face_abs + 0.038)
                            for (ua, ub, ya, yb) in ((uo - wb_u - fbar, uo - wb_u, wy_a, wy_b),
                                                     (uo + wb_u, uo + wb_u + fbar, wy_a, wy_b),
                                                     (uo - wb_u, uo + wb_u, wy_b, wy_b + fbar),
                                                     (uo - 0.035, uo + 0.035, wy_a, wy_b)):
                                fa = dP(ua, wv_f)
                                fb2 = dP(ub, wv_f)
                                _emit_quad_out_hint(sc, [(fa[0], ya, fa[1]), (fb2[0], ya, fb2[1]),
                                                         (fb2[0], yb, fb2[1]), (fa[0], yb, fa[1])],
                                                    "WhiteFrameDE", d_hint)
                    # small dark slate pent roof cap over the dormer (front slope + back slope)
                    hw_u, hd_v = dw * 0.5 + 0.12, dd * 0.5 + 0.12
                    for s2 in (-1.0, 1.0):
                        e0 = dP(uo - hw_u, v_off + s2 * hd_v)
                        e1 = dP(uo + hw_u, v_off + s2 * hd_v)
                        r0 = dP(uo - hw_u, v_off)
                        r1 = dP(uo + hw_u, v_off)
                        _roof_quad_w(sc, e0, e1, r1, r0, y_top - 0.015, y_top + 0.26, "roof_charcoal_de" if _ROOF_VARIETY_BLOCK else "roof_slate_de")
            # slim roof window on the opposite slope for select roofs without dormers
            if (not do_dormer) and (idx % 4 == 1) and _Ld >= 5.6 and _Wd >= 5.2:
                rs = 1.0 if (idx // 4) % 2 == 0 else -1.0
                su_c = ((idx * 23) % 3 - 1) * _Ld * 0.14
                sv_c = rs * _Wd * 0.24
                _over_d = 0.42 if roof in ("gable", "half_hip", "cross_gable") else 0.34
                y_c = eave_y + roof_rise * (1.0 - abs(sv_c) / (_Wd * 0.5 + _over_d))
                q4 = [dP(su_c - 0.46, sv_c - 0.34), dP(su_c + 0.46, sv_c - 0.34),
                      dP(su_c + 0.46, sv_c + 0.34), dP(su_c - 0.46, sv_c + 0.34)]
                if not any(sc.is_asphalt(q[0], q[1]) for q in q4):
                    sc.mesh.add_quad_auto_uv(
                        sc.to_local(q4[0][0], y_c + 0.035, q4[0][1]),
                        sc.to_local(q4[1][0], y_c + 0.035, q4[1][1]),
                        sc.to_local(q4[2][0], y_c + 0.035, q4[2][1]),
                        sc.to_local(q4[3][0], y_c + 0.035, q4[3][1]),
                        "SpandrelPanelDE", force_up=True, uv_scale=1.0)
        except Exception:
            pass
    if roof == "flat" and area >= 180.0:
        # rooftop HVAC box(es) + skylights
        hv_n = 1 if lean else (2 if area >= 700.0 else 1)
        for k in range(hv_n):
            ox = (rng.random() - 0.5) * min(10.0, math.sqrt(area) * 0.35)
            oz = (rng.random() - 0.5) * min(10.0, math.sqrt(area) * 0.35)
            bw, bd, bh = 1.8, 1.35, 1.05
            _add_world_box(sc, cx + ox - bw / 2, cx + ox + bw / 2, roof_top_y, roof_top_y + bh,
                           cz + oz - bd / 2, cz + oz + bd / 2, "GalvSteelDE", uv_scale=1.0)
            # dark fan grille top
            sc.mesh.add_quad_auto_uv(
                sc.to_local(cx + ox - 0.6, roof_top_y + bh + 0.02, cz + oz - 0.45),
                sc.to_local(cx + ox + 0.6, roof_top_y + bh + 0.02, cz + oz - 0.45),
                sc.to_local(cx + ox + 0.6, roof_top_y + bh + 0.02, cz + oz + 0.45),
                sc.to_local(cx + ox - 0.6, roof_top_y + bh + 0.02, cz + oz + 0.45),
                "plinth_dark_de", force_up=True, uv_scale=1.0)
        if area >= 500.0 and not lean:
            # skylight strips on large commercial halls
            for k in range(1):
                sy = roof_top_y + 0.12
                offx = (k - 0.5) * min(8.0, math.sqrt(area) * 0.3)
                sw, sd = 3.6, 1.1
                _add_world_box(sc, cx + offx - sw / 2, cx + offx + sw / 2, roof_top_y, sy,
                               cz - sd / 2, cz + sd / 2, "plinth_dark_de", uv_scale=1.0)
                sc.mesh.add_quad_auto_uv(
                    sc.to_local(cx + offx - sw / 2 + 0.15, sy + 0.015, cz - sd / 2 + 0.12),
                    sc.to_local(cx + offx + sw / 2 - 0.15, sy + 0.015, cz - sd / 2 + 0.12),
                    sc.to_local(cx + offx + sw / 2 - 0.15, sy + 0.015, cz + sd / 2 - 0.12),
                    sc.to_local(cx + offx - sw / 2 + 0.15, sy + 0.015, cz + sd / 2 - 0.12),
                    "SpandrelPanelDE", force_up=True, uv_scale=1.0)

    # Balconies on selected 2-3 floor residential (compact slab + railing) on longest edge
    if is_res and floors >= 2 and (idx % 8 == 0) and not lean:
        lens = [math.hypot(fp[(i + 1) % n][0] - fp[i][0], fp[(i + 1) % n][1] - fp[i][1]) for i in range(n)]
        mi = max(range(n), key=lambda i: lens[i])
        if lens[mi] >= 6.0 and floors >= 2:
            a, b = fp[mi], fp[(mi + 1) % n]
            fr = _face_frame(a, b)
            uc = fr["L"] * 0.5
            ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            p0x, p0z = fr["p0"]
            for fl in range(1, min(floors, 3)):
                by = base_top + fl * floor_h + 0.05
                bw = 2.4
                bd = 1.05
                # slab top quad
                pts = []
                for (du, dd) in ((-bw / 2, 0.0), (bw / 2, 0.0), (bw / 2, bd), (-bw / 2, bd)):
                    pts.append((p0x + ux * (uc + du) + nx * dd, by, p0z + uz * (uc + du) + nz * dd))
                sc.mesh.add_quad_auto_uv(
                    sc.to_local(*pts[0]), sc.to_local(*pts[1]), sc.to_local(*pts[2]), sc.to_local(*pts[3]),
                    "plinth_dark_de", force_up=True, uv_scale=1.0)
                # front railing panel
                rp = [(pts[2][0], by + 0.02, pts[2][2]), (pts[3][0], by + 0.02, pts[3][2]),
                      (pts[3][0], by + 0.98, pts[3][2]), (pts[2][0], by + 0.98, pts[2][2])]
                _emit_quad_out_hint(sc, rp, "GalvSteelDE", (nx, nz))
                # side railing panels
                for sp0, sp1 in ((pts[1], pts[2]), (pts[3], pts[0])):
                    side = [(sp0[0], by + 0.02, sp0[2]), (sp1[0], by + 0.02, sp1[2]),
                            (sp1[0], by + 0.98, sp1[2]), (sp0[0], by + 0.98, sp0[2])]
                    side_n = (ux, uz) if sp0 == pts[1] else (-ux, -uz)
                    _emit_quad_out_hint(sc, side, "GalvSteelDE", side_n)

    # Collision box (safe OBB; masks auto-derive tight from full footprint_xz)
    _reg_collision_safe(sc, f"{block_id}_b{idx:03d}", "building", fp, gmin_all, eave_y - gmin_all)
    return {"fp": fp, "eave_y": eave_y, "roof": roof, "h_total": h_total}


def _emit_quad_out_hint(sc, w_pts, mat, out_hint):
    """Emit quad with outward horizontal hint (nx, nz)."""
    l_pts = [sc.to_local(*p) for p in w_pts]
    e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1], l_pts[1][2] - l_pts[0][2])
    e2 = (l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1], l_pts[3][2] - l_pts[0][2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    if cnx * out_hint[0] + cny * (-out_hint[1]) < 0.0:
        l_pts = [l_pts[1], l_pts[0], l_pts[3], l_pts[2]]
    idxs = [sc.mesh.add_vert(*p) for p in l_pts]
    sc.mesh.add_face(idxs, mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)


def _roof_ridge_strip(sc, pa, pb, y_ridge, mat="plinth_dark_de", hw=0.13, hh=0.11):
    """Triangular ridge cap along pa->pb at y_ridge..y_ridge+hh (2 sloped quads, slight overhang)."""
    dx, dz = pb[0] - pa[0], pb[1] - pa[1]
    L = math.hypot(dx, dz)
    if L < 0.8:
        return
    nx, nz = -dz / L, dx / L
    for sgn in (1.0, -1.0):
        a = (pa[0] + nx * hw * sgn, y_ridge - 0.01, pa[1] + nz * hw * sgn)
        b = (pb[0] + nx * hw * sgn, y_ridge - 0.01, pb[1] + nz * hw * sgn)
        c = (pb[0], y_ridge + hh, pb[1])
        d = (pa[0], y_ridge + hh, pa[1])
        out_hint = (nx * sgn, nz * sgn)
        # blend outward + up so both slopes face sky/outward
        l_pts = [sc.to_local(*p) for p in (a, b, c, d)]
        e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1], l_pts[1][2] - l_pts[0][2])
        e2 = (l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1], l_pts[3][2] - l_pts[0][2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        cnz = e1[0] * e2[1] - e1[1] * e2[0]
        # desired outward normal in local coords ~ (out_hint[0], -out_hint[1], +0.6)
        if cnx * out_hint[0] + cny * (-out_hint[1]) + cnz * 0.6 < 0.0:
            l_pts = [l_pts[1], l_pts[0], l_pts[3], l_pts[2]]
        idxs = [sc.mesh.add_vert(*p) for p in l_pts]
        du = L * 0.5
        sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (du, 0.0), (du, 0.25), (0.0, 0.25)], smooth=False)


def _roof_gutter_bar(sc, a, b, y_eave, mat="GalvSteelDE", over=0.14, hh=0.115, out_n=(0.0, 0.0)):
    """Half-round look gutter bar along eave edge a->b hanging just below/outside eave."""
    dx, dz = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dz)
    if L < 2.0:
        return
    nx, nz = -dz / L, dx / L
    # ensure nx,nz points along out_n direction
    if nx * out_n[0] + nz * out_n[1] < 0.0:
        nx, nz = -nx, -nz
    cx = nx * over
    cz = nz * over
    # outer face
    _emit_quad_out_hint(sc, [(a[0] + cx - 0.09, y_eave - hh, a[1] + cz - 0.09),
                             (b[0] + cx - 0.09, y_eave - hh, b[1] + cz - 0.09),
                             (b[0] + cx - 0.09, y_eave + 0.015, b[1] + cz - 0.09),
                             (a[0] + cx - 0.09, y_eave + 0.015, a[1] + cz - 0.09)], mat, (nx, nz))
    # inner face (toward building)
    _emit_quad_out_hint(sc, [(a[0] + cx + 0.09, y_eave - hh, a[1] + cz + 0.09),
                             (b[0] + cx + 0.09, y_eave - hh, b[1] + cz + 0.09),
                             (b[0] + cx + 0.09, y_eave + 0.015, b[1] + cz + 0.09),
                             (a[0] + cx + 0.09, y_eave + 0.015, a[1] + cz + 0.09)], mat, (-nx, -nz))


def _roof_downpipe(sc, wx, wz, y_top, y_bot, mat="GalvSteelDE", r=0.05, n_off=(0.0, 0.0), n_d=0.11):
    """Compact vertical downpipe (4-sided prism, 10 tris) from eave to ground at building corner."""
    px = wx + n_off[0] * n_d
    pz = wz + n_off[1] * n_d
    try:
        y_bot = min(y_bot, sc.ground_y(px, pz) - 0.28)
    except Exception:
        pass
    tx, tz = -n_off[1], n_off[0]  # tangent
    corners = []
    for (sa, sb) in ((1, 1), (1, -1), (-1, -1), (-1, 1)):
        corners.append((px + n_off[0] * r * sa + tx * r * sb, pz + n_off[1] * r * sa + tz * r * sb))
    for k in range(4):
        c0, c1 = corners[k], corners[(k + 1) % 4]
        # outward hint from center
        mx, mz = (c0[0] + c1[0]) * 0.5 - px, (c0[1] + c1[1]) * 0.5 - pz
        ml = math.hypot(mx, mz) or 1.0
        _emit_quad_out_hint(sc, [(c0[0], y_bot, c0[1]), (c1[0], y_bot, c1[1]),
                                 (c1[0], y_top, c1[1]), (c0[0], y_top, c0[1])], mat, (mx / ml, mz / ml))


def _emit_compact_roof(sc, fp, eave_y, roof_type, roof_mat, wall_mat, seed_idx,
                       wall_base_y=None, with_details=False):
    """Emit compact gable, half-hip, cross-gable or hip roof on OBB of fp at eave_y. Returns rise.
    Varies ridge orientation (long vs short axis) by seed_idx.
    with_details adds ridge cap + galvanized eave gutters + 2 downpipes to ground."""
    obb, met = kbk.oriented_rect_from_poly(fp)
    obb_ccw = _ensure_ccw(obb)
    # edge lengths of OBB
    elens = [math.hypot(obb_ccw[(i + 1) % 4][0] - obb_ccw[i][0], obb_ccw[(i + 1) % 4][1] - obb_ccw[i][1]) for i in range(4)]
    best_i = max(range(4), key=lambda i: elens[i])
    long_len = elens[best_i]
    short_len = min(elens[(best_i + 1) % 4], elens[(best_i + 3) % 4])
    # Rotate ridge 90 deg on every 5th residential roof (~20% cross-axis orientation)
    flip_ridge = (roof_type in ("gable", "half_hip")) and (seed_idx % 5 == 4) and (long_len > short_len * 1.18)
    if flip_ridge:
        # choose edge adjacent to longest
        i_adj = (best_i + 1) % 4
        j_adj = (best_i + 3) % 4
        best_i = i_adj if elens[i_adj] >= elens[j_adj] else j_adj
    a0 = obb_ccw[best_i]
    a1 = obb_ccw[(best_i + 1) % 4]
    p_a = obb_ccw[(best_i + 3) % 4]
    Wshort = math.hypot(p_a[0] - a0[0], p_a[1] - a0[1])
    if Wshort < 2.5:
        Wshort = 2.5
    ux, uz, nx, nz, Llong = _edge_normal(a0, a1)
    sx, sz = (p_a[0] - a0[0]) / Wshort, (p_a[1] - a0[1]) / Wshort
    is_lo = roof_type in ("gable", "half_hip", "cross_gable")
    over = 0.42 if is_lo else 0.34
    pitch_f = 0.31 if roof_type in ("gable", "cross_gable") else (0.35 if roof_type == "half_hip" else 0.39)
    rise = min(3.75, max(1.25, Wshort * pitch_f))
    # expanded base corners
    b0 = (a0[0] - ux * over - sx * over, a0[1] - uz * over - sz * over)
    b1 = (a1[0] + ux * over - sx * over, a1[1] + uz * over - sz * over)
    b2 = (a1[0] + ux * over + sx * (Wshort + over), a1[1] + uz * over + sz * (Wshort + over))
    b3 = (a0[0] - ux * over + sx * (Wshort + over), a0[1] - uz * over + sz * (Wshort + over))
    ox, oz = sx * (Wshort * 0.5), sz * (Wshort * 0.5)
    ea = (a0[0] + ox, a0[1] + oz)
    eb = (a1[0] + ox, a1[1] + oz)
    if roof_type == "hip":
        inset = min(Wshort * 0.42, Llong * 0.30)
        ra = (ea[0] + ux * inset, ea[1] + uz * inset)
        rb = (eb[0] - ux * inset, eb[1] - uz * inset)
        _roof_quad_w(sc, b0, b1, rb, ra, eave_y, eave_y + rise, roof_mat)
        _roof_quad_w(sc, b2, b3, ra, rb, eave_y, eave_y + rise, roof_mat)
        _roof_quad_w(sc, b3, b0, ra, ea, eave_y, eave_y + rise, roof_mat)
        _roof_quad_w(sc, b1, b2, rb, eb, eave_y, eave_y + rise, roof_mat)
        ridge_a, ridge_b = ra, rb
        g_edges = (b0, b1, b2, b3, ea, eb)
    elif roof_type == "half_hip":
        inset = min(Wshort * 0.40, Llong * 0.26)
        ra = (ea[0] + ux * inset, ea[1] + uz * inset)
        _roof_quad_w(sc, b0, b1, eb, ra, eave_y, eave_y + rise, roof_mat)
        _roof_quad_w(sc, b2, b3, ra, eb, eave_y, eave_y + rise, roof_mat)
        _roof_quad_w(sc, b3, b0, ra, ea, eave_y, eave_y + rise, roof_mat)
        # far gable wall triangle
        _roof_tri_w(sc, a1, (a1[0] + sx * Wshort, a1[1] + sz * Wshort), eb,
                    eave_y, eave_y + rise, wall_mat, out_hint=(ux, uz))
        ridge_a, ridge_b = ra, eb
        g_edges = (b0, b1, b2, b3, ea)
    elif roof_type == "cross_gable":
        # Main gable along long axis + perpendicular cross gable wing in the middle (T/cross silhouette)
        ra = (a0[0] - ux * over + ox, a0[1] - uz * over + oz)
        rb = (a1[0] + ux * over + ox, a1[1] + uz * over + oz)
        _roof_quad_w(sc, b0, b1, rb, ra, eave_y, eave_y + rise, roof_mat)
        _roof_quad_w(sc, b2, b3, ra, rb, eave_y, eave_y + rise, roof_mat)
        _roof_tri_w(sc, a0, (a0[0] + sx * Wshort, a0[1] + sz * Wshort), (a0[0] + ox, a0[1] + oz),
                    eave_y, eave_y + rise, wall_mat, out_hint=(-ux, -uz))
        _roof_tri_w(sc, a1, (a1[0] + sx * Wshort, a1[1] + sz * Wshort), (a1[0] + ox, a1[1] + oz),
                    eave_y, eave_y + rise, wall_mat, out_hint=(ux, uz))
        # Cross wing centered along ridge: eave at eave_y, ridge at main ridge height + slight crown
        c_len = min(Llong * 0.42, max(3.6, Wshort * 0.92))
        cw = c_len * 0.5
        wing_ridge_y = eave_y + rise * 1.06
        m0 = (a0[0] + ux * (Llong * 0.5 - cw) + ox, a0[1] + uz * (Llong * 0.5 - cw) + oz)
        m1 = (a0[0] + ux * (Llong * 0.5 + cw) + ox, a0[1] + uz * (Llong * 0.5 + cw) + oz)
        # wing eaves project past long walls by `over`
        w0 = (m0[0] - sx * (Wshort * 0.5 + over), m0[1] - sz * (Wshort * 0.5 + over))
        w1 = (m1[0] - sx * (Wshort * 0.5 + over), m1[1] - sz * (Wshort * 0.5 + over))
        w2 = (m1[0] + sx * (Wshort * 0.5 + over), m1[1] + sz * (Wshort * 0.5 + over))
        w3 = (m0[0] + sx * (Wshort * 0.5 + over), m0[1] + sz * (Wshort * 0.5 + over))
        cr_a, cr_b = m0, m1
        _roof_quad_w(sc, w0, w1, m1, m0, eave_y, wing_ridge_y, roof_mat)
        _roof_quad_w(sc, w3, w2, m1, m0, eave_y, wing_ridge_y, roof_mat)
        # vertical cross-wing gable end wall triangles above main roof slopes
        _roof_tri_w(sc, w0, w3, cr_a, eave_y, wing_ridge_y, wall_mat, out_hint=(-ux, -uz))
        _roof_tri_w(sc, w1, w2, cr_b, eave_y, wing_ridge_y, wall_mat, out_hint=(ux, uz))
        ridge_a, ridge_b = cr_a, cr_b
        g_edges = (b0, b1, b2, b3, ea, eb)
        rise = wing_ridge_y - eave_y
    else:
        ra = (a0[0] - ux * over + ox, a0[1] - uz * over + oz)
        rb = (a1[0] + ux * over + ox, a1[1] + uz * over + oz)
        _roof_quad_w(sc, b0, b1, rb, ra, eave_y, eave_y + rise, roof_mat)
        _roof_quad_w(sc, b2, b3, ra, rb, eave_y, eave_y + rise, roof_mat)
        # gable end wall triangles
        _roof_tri_w(sc, a0, (a0[0] + sx * Wshort, a0[1] + sz * Wshort), (a0[0] + ox, a0[1] + oz),
                    eave_y, eave_y + rise, wall_mat, out_hint=(-ux, -uz))
        _roof_tri_w(sc, a1, (a1[0] + sx * Wshort, a1[1] + sz * Wshort), (a1[0] + ox, a1[1] + oz),
                    eave_y, eave_y + rise, wall_mat, out_hint=(ux, uz))
        ridge_a, ridge_b = ra, rb
        g_edges = (b0, b1, b2, b3, ea, eb)

    if with_details:
        y_rdg = eave_y + rise
        # ridge tile cap along main ridge
        _roof_ridge_strip(sc, ridge_a, ridge_b, y_rdg, mat="plinth_dark_de", hw=0.14, hh=0.10)
        # galvanized eave gutters along the two long side eaves (b0-b1 and b2-b3)
        _roof_gutter_bar(sc, b0, b1, eave_y, out_n=(-sx, -sz))
        _roof_gutter_bar(sc, b2, b3, eave_y, out_n=(sx, sz))
        # two downpipes at opposite wall corners down to ground (buried slightly)
        y_top = eave_y - 0.06
        for (ca_x, ca_z, cu_x, cu_z) in ((a0[0], a0[1], ux, uz), (p_a[0], p_a[1], ux, uz)):
            wpx = ca_x + cu_x * 0.30
            wpz = ca_z + cu_z * 0.30
            yb = (wall_base_y - 0.25) if wall_base_y is not None else (eave_y - 5.0)
            try:
                yb = min(yb, sc.ground_y(wpx, wpz) - 0.30)
            except Exception:
                pass
            _roof_downpipe(sc, wpx, wpz, y_top, yb, n_off=(-sx, -sz), n_d=0.075)
    return rise


def _roof_quad_w(sc, b0, b1, r1, r0, y_eave, y_ridge, mat):
    """Upward-facing roof slope quad between eave bottom edge b0->b1 and ridge edge r0->r1."""
    pts_w = [(b0[0], y_eave, b0[1]), (b1[0], y_eave, b1[1]),
             (r1[0], y_ridge, r1[1]), (r0[0], y_ridge, r0[1])]
    l_pts = [sc.to_local(*p) for p in pts_w]
    # ensure upward normal (local Z up): cross(e1,e2).z >= 0
    e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1], l_pts[1][2] - l_pts[0][2])
    e2 = (l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1], l_pts[3][2] - l_pts[0][2])
    cnz = e1[0] * e2[1] - e1[1] * e2[0]
    if cnz < 0.0:
        l_pts = [l_pts[1], l_pts[0], l_pts[3], l_pts[2]]
    idxs = [sc.mesh.add_vert(*p) for p in l_pts]
    # metric UVs
    du = math.hypot(b1[0] - b0[0], b1[1] - b0[1]) * 0.5
    dv = math.hypot(r0[0] - b0[0], r0[1] - b0[1]) * 0.5
    sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (du, 0.0), (du, dv), (0.0, dv)], smooth=False)


def _roof_tri_w(sc, p0, p1, apex, y_eave, y_ridge, mat, out_hint=None):
    """Triangle roof/hip slope or gable wall. Ensures upward normal for roof_* mats or outward for walls."""
    pts_w = [(p0[0], y_eave, p0[1]), (p1[0], y_eave, p1[1]), (apex[0], y_ridge, apex[1])]
    l_pts = [sc.to_local(*p) for p in pts_w]
    if out_hint is not None:
        e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1], l_pts[1][2] - l_pts[0][2])
        e2 = (l_pts[2][0] - l_pts[0][0], l_pts[2][1] - l_pts[0][1], l_pts[2][2] - l_pts[0][2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        if cnx * out_hint[0] + cny * (-out_hint[1]) < 0.0:
            l_pts = [l_pts[0], l_pts[2], l_pts[1]]
    else:
        e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1])
        e2 = (l_pts[2][0] - l_pts[0][0], l_pts[2][1] - l_pts[0][1])
        cnz = e1[0] * e2[1] - e1[1] * e2[0]
        if cnz < 0.0:
            l_pts = [l_pts[0], l_pts[2], l_pts[1]]
    idxs = [sc.mesh.add_vert(*p) for p in l_pts]
    sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)], smooth=False)


# ---------------------------------------------------------------------------
# Hero: Gemeindezentrum (6,558 m2, 17.45 m)
# ---------------------------------------------------------------------------

def _reg_collision_safe(sc, box_id, kind, fp, gmin, height, footprint_xz=None):
    """Register OBB collision box shrunk/shifted if needed so its 3x3 verify grid (su,sv in -0.42,0,0.42)
    never intersects GM_ASPHALT (concave L-shapes). Masks still derive from full footprint_xz."""
    try:
        obb, met = kbk.oriented_rect_from_poly(fp)
        cx0, cz0, L, W = met["cx"], met["cz"], met["length"], met["width"]
        yaw_deg = math.degrees(met["yaw_rad"]) % 360.0
        rad = math.radians(yaw_deg)
        ca, sa = math.cos(rad), math.sin(rad)

        def grid_clear(cx, cz, Lf, Wf):
            for su in (-0.42, 0.0, 0.42):
                for sv in (-0.42, 0.0, 0.42):
                    wx = cx + su * Lf * ca - sv * Wf * sa
                    wz = cz + su * Lf * sa + sv * Wf * ca
                    if sc.is_asphalt(wx, wz):
                        return False
            return True
        # 1) center-shrink ladder
        for fac in (1.0, 0.93, 0.86, 0.80, 0.74, 0.68, 0.62, 0.56, 0.50, 0.44, 0.38):
            if grid_clear(cx0, cz0, L * fac, W * fac):
                return sc.register_collision_box(box_id, kind, cx0, cz0, L * fac, W * fac, yaw_deg,
                                                 gmin, height, footprint_xz=(footprint_xz if footprint_xz is not None else fp))
        # 2) shrink + shift toward polygon centroid / interior along both axes
        ctr = _poly_centroid(fp)
        for fac in (0.74, 0.62, 0.52, 0.44, 0.36):
            Lf, Wf = L * fac, W * fac
            for tx in (-2, -1, 0, 1, 2):
                for tz in (-2, -1, 0, 1, 2):
                    cx = cx0 + (ctr[0] - cx0) * (0.45 if tx == 0 else 0.25) + tx * L * 0.10 * ca - tz * W * 0.10 * sa
                    cz = cz0 + (ctr[1] - cz0) * (0.45 if tz == 0 else 0.25) + tx * L * 0.10 * sa + tz * W * 0.10 * ca
                    if not _pt_in_poly_early((cx, cz), fp):
                        continue
                    if grid_clear(cx, cz, Lf, Wf):
                        return sc.register_collision_box(box_id, kind, cx, cz, Lf, Wf, yaw_deg,
                                                         gmin, height, footprint_xz=(footprint_xz if footprint_xz is not None else fp))
        # 3) small guaranteed-inside box around centroid (skip if still on asphalt)
        for fac in (0.26, 0.18, 0.12):
            Lf, Wf = L * fac, W * fac
            if _pt_in_poly_early(ctr, fp) and grid_clear(ctr[0], ctr[1], Lf, Wf):
                return sc.register_collision_box(box_id, kind, ctr[0], ctr[1], Lf, Wf, yaw_deg,
                                                 gmin, height, footprint_xz=(footprint_xz if footprint_xz is not None else fp))
        return None
    except Exception:
        return None


def _emit_oriented_box_span(sc, a_xz, b_xz, y0, y1, half_w, mat):
    """Box-like beam between world XZ points a->b at y0..y1 with lateral half-width half_w (oriented quads)."""
    dx, dz = b_xz[0] - a_xz[0], b_xz[1] - a_xz[1]
    L = math.hypot(dx, dz) or 1.0
    ux, uz = dx / L, dz / L
    nx, nz = -uz / L * L, ux / L * L  # unit normal
    nx, nz = -dz / L, dx / L

    def P(u, s, yy):
        wx = a_xz[0] + ux * u + nx * s
        wz = a_xz[1] + uz * u + nz * s
        return (wx, yy, wz)
    # top
    tp = [P(0, half_w, y1), P(L, half_w, y1), P(L, -half_w, y1), P(0, -half_w, y1)]
    lt = [sc.to_local(*p) for p in tp]
    sc.mesh.add_quad_auto_uv(lt[0], lt[1], lt[2], lt[3], mat, force_up=True, uv_scale=1.0)
    # two sides
    _emit_quad_out_hint(sc, [P(0, half_w, y0), P(L, half_w, y0), P(L, half_w, y1), P(0, half_w, y1)], mat, (nx, nz))
    _emit_quad_out_hint(sc, [P(0, -half_w, y0), P(L, -half_w, y0), P(L, -half_w, y1), P(0, -half_w, y1)], mat, (-nx, -nz))


def _emit_bar_3d(sc, pa, pb, th, mat, H=2.0, V=2.0):
    """4-sided square-section beam between arbitrary 3D points pa, pb (world coords), H==1 gives 3 faces, default 4 faces (8 tris)."""
    dx, dy, dz = pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2]
    L = math.sqrt(dx * dx + dy * dy + dz * dz)
    if L < 1e-4:
        return
    tx, ty, tz = dx / L, dy / L, dz / L
    # horizontal perpendicular
    hx, hz = -tz, tx
    hl = math.hypot(hx, hz)
    if hl < 1e-4:
        hx, hz = 1.0, 0.0
    else:
        hx, hz = hx / hl, hz / hl
    # second perpendicular = t x h
    bx = ty * hz - tz * 0.0
    by = tz * hx - tx * hz
    bz = tx * 0.0 - ty * hx
    bl = math.sqrt(bx * bx + by * by + bz * bz) or 1.0
    bx, by, bz = bx / bl, by / bl, bz / bl
    ht = th * 0.5
    offs = [
        (hx * ht + bx * ht, by * ht, hz * ht + bz * ht),
        (hx * ht - bx * ht, -by * ht, hz * ht - bz * ht),
        (-hx * ht - bx * ht, -by * ht, -hz * ht - bz * ht),
        (-hx * ht + bx * ht, by * ht, -hz * ht + bz * ht),
    ]
    ring_a = [(pa[0] + ox, pa[1] + oy, pa[2] + oz) for ox, oy, oz in offs]
    ring_b = [(pb[0] + ox, pb[1] + oy, pb[2] + oz) for ox, oy, oz in offs]
    nf = 4
    for k in range(nf):
        kn = (k + 1) % nf
        a0, a1 = ring_a[k], ring_a[kn]
        b1, b0 = ring_b[kn], ring_b[k]
        # outward hint ~ midpoint normal from beam axis
        mx = (a0[0] + a1[0]) * 0.5 - pa[0] * 0.5 - pb[0] * 0.5
        mz = (a0[2] + a1[2]) * 0.5 - pa[2] * 0.5 - pb[2] * 0.5
        my = (a0[1] + a1[1]) * 0.5 - pa[1] * 0.5 - pb[1] * 0.5
        l_pts = [sc.to_local(*p) for p in (a0, a1, b1, b0)]
        if abs(mx) + abs(mz) > 1e-5 and my > -0.4:
            # orient roughly outward using local x/z
            e1x, e1y = l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1]
            e2x, e2y = l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1]
            if e1x * e2y - e1y * e2x < 0.0:
                l_pts = [l_pts[1], l_pts[0], l_pts[3], l_pts[2]]
        idxs = [sc.mesh.add_vert(*p) for p in l_pts]
        sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)


def _emit_oriented_prism(sc, cx, cz, length, width, yaw_rad, y0, y1, mat, cap_top=True, skirt=0.0, top_mat=None):
    """Compact oriented rectangular prism (box) with optional buried skirt. 5-9 quads."""
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
    hw, hd = length * 0.5, width * 0.5

    def P(u, v):
        return (cx + u * ca - v * sa, cz + u * sa + v * ca)
    corners = [P(-hw, -hd), P(hw, -hd), P(hw, hd), P(-hw, hd)]
    c_ccw = _ensure_ccw(corners)
    if cap_top:
        _emit_horizontal_quad(sc, c_ccw, y1, top_mat or mat, upward=True)
    for i in range(4):
        a, b = c_ccw[i], c_ccw[(i + 1) % 4]
        _emit_wall_quad(sc, a, b, y0 - skirt, y1, mat, u_scale=0.5, v_scale=0.5)


def _emit_pallet_cart(sc, cx, cz, yaw_rad, loaded=True, stacked=True):
    """Cycle 6: grounded timber roll-cage/pallet cart (platform deck + 4 caster wheels + cartons) for dock yards.
    All wheels touch local ground (cy - r == ground_y); skipped if any corner is on GM_ASPHALT. ~120 tris."""
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)

    def P(u, v):
        return (cx + u * ca - v * sa, cz + u * sa + v * ca)
    # quick clearance check (footprint 1.16 x 0.74) against live asphalt
    probe = [(0.0, 0.0), (0.62, 0.40), (0.62, -0.40), (-0.62, 0.40), (-0.62, -0.40), (0.62, 0.0), (0.0, 0.40), (0.0, -0.40)]
    for du, dv in probe:
        qx, qz = P(du, dv)
        if sc.is_asphalt(qx, qz):
            return False
    # sample ground under 4 wheels + deck centre; deck sits just above max ground, wheels reach min ground
    gy_vals = []
    for du, dv in ((-0.42, -0.29), (0.42, -0.29), (0.42, 0.29), (-0.42, 0.29), (0.0, 0.0)):
        qx, qz = P(du, dv)
        gy_vals.append(sc.ground_y(qx, qz))
    gy_min = min(gy_vals)
    gy_max = max(gy_vals)
    wheel_r = 0.065
    # caster wheels: 4 short dark tire cylinders with axis horizontal across v (rolling along u)
    for wu in (-0.42, 0.42):
        for wv in (-0.29, 0.29):
            wc = P(wu, wv)
            wgy = sc.ground_y(wc[0], wc[1])
            cy = wgy + wheel_r
            # tire as octagonal prism along v (8 segments, 2 caps + 8 tread quads -> allow 6 seg)
            ux, uz = ca, sa
            vx, vz = -sa, ca
            seg = 6
            w_half = 0.032
            ringA, ringB = [], []
            for k in range(seg):
                ang = 2.0 * math.pi * k / seg
                du_o = math.cos(ang) * wheel_r
                dy_o = math.sin(ang) * wheel_r
                # rim/outer cap slightly proud
                ringA.append((wc[0] + ux * du_o + vx * (wv - w_half), cy + dy_o, wc[1] + uz * du_o + vz * (wv - w_half)))
                ringB.append((wc[0] + ux * du_o + vx * (wv + w_half), cy + dy_o, wc[1] + uz * du_o + vz * (wv + w_half)))
            # tread quads (double-sided not needed: emit both windings for safety, cheap 6 seg)
            for k in range(seg):
                kn = (k + 1) % seg
                q = [ringA[k], ringA[kn], ringB[kn], ringB[k]]
                lq = [sc.to_local(*p) for p in q]
                ii = [sc.mesh.add_vert(*p) for p in lq]
                sc.mesh.add_face(ii, "BumperRubberDE", uvs=[(0, 0), (0.2, 0), (0.2, 0.3), (0, 0.3)], smooth=True)
            # outer cap disc (towards wv side)
            c_out = P(wu, wv + (w_half if wv > 0 else -w_half))
            cc = sc.to_local(c_out[0], cy, c_out[1])
            ic = sc.mesh.add_vert(*cc)
            cap_ring = ringB if wv > 0 else ringA
            for k in range(seg):
                kn = (k + 1) % seg
                i0 = sc.mesh.add_vert(*sc.to_local(*cap_ring[k]))
                i1 = sc.mesh.add_vert(*sc.to_local(*cap_ring[kn]))
                if wv > 0:
                    sc.mesh.add_face([ic, i1, i0], "BumperRubberDE", uvs=[(0.5, 0.5), (0, 0), (1, 0)], smooth=True)
                else:
                    sc.mesh.add_face([ic, i0, i1], "BumperRubberDE", uvs=[(0.5, 0.5), (0, 0), (1, 0)], smooth=True)
    # deck slab (top at gy_max + 0.155; bottom 0.085) + 4 corner caster forks down to wheel hubs
    y_d0 = gy_max + 0.085
    y_d1 = gy_max + 0.155
    # top deck face
    tp = [(P(-0.58, -0.37)[0], y_d1, P(-0.58, -0.37)[1]), (P(0.58, -0.37)[0], y_d1, P(0.58, -0.37)[1]),
          (P(0.58, 0.37)[0], y_d1, P(0.58, 0.37)[1]), (P(-0.58, 0.37)[0], y_d1, P(-0.58, 0.37)[1])]
    lt = [sc.to_local(*p) for p in tp]
    e1 = (lt[1][0] - lt[0][0], lt[1][1] - lt[0][1])
    e2 = (lt[3][0] - lt[0][0], lt[3][1] - lt[0][1])
    if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
        lt = [lt[0], lt[3], lt[2], lt[1]]
        tp = [tp[0], tp[3], tp[2], tp[1]]
    idxs = [sc.mesh.add_vert(*p) for p in lt]
    sc.mesh.add_face(idxs, "FurnDE_Timber", uvs=[(0, 0), (0.6, 0), (0.6, 0.4), (0, 0.4)], smooth=False)
    # deck sides (4) + small caster fork posts at 4 corners
    for i in range(4):
        a = tp[i]
        b = tp[(i + 1) % 4]
        q = [(a[0], y_d0, a[2]), (b[0], y_d0, b[2]), (b[0], y_d1, b[2]), (a[0], y_d1, a[2])]
        ll = [sc.to_local(*p) for p in q]
        ii = [sc.mesh.add_vert(*p) for p in ll]
        sc.mesh.add_face(ii, "FurnDE_Timber", uvs=[(0, 0), (0.6, 0), (0.6, 0.06), (0, 0.06)], smooth=False)
    for wu in (-0.42, 0.42):
        for wv in (-0.29, 0.29):
            wc = P(wu, wv)
            wgy = sc.ground_y(wc[0], wc[1])
            # small steel fork plate from wheel hub up into deck underside (connects wheel to deck)
            _emit_oriented_prism(sc, wc[0], wc[1], 0.055, 0.085, yaw_rad, wgy + wheel_r - 0.02, y_d0 + 0.02,
                                 "GalvSteelDE", cap_top=False)
    if loaded:
        # stacked cartons on deck (timber/orange carton material via FurnDE_Timber tinted not available -> use brick_sand?))
        # two carton boxes with slightly different heights; grounded on deck top (y_d1)
        h1 = 0.46 if stacked else 0.34
        _emit_oriented_prism(sc, P(-0.18, 0.02)[0], P(-0.18, 0.02)[1], 0.62, 0.50, yaw_rad, y_d1, y_d1 + h1,
                             "FurnDE_Timber", cap_top=True)
        if stacked:
            _emit_oriented_prism(sc, P(0.26, -0.03)[0], P(0.26, -0.03)[1], 0.48, 0.44, yaw_rad, y_d1, y_d1 + 0.34,
                                 "GalvSteelDE", cap_top=True)
            _emit_oriented_prism(sc, P(0.26, -0.03)[0], P(0.26, -0.03)[1], 0.42, 0.38, yaw_rad + 0.12, y_d1 + 0.34, y_d1 + 0.66,
                                 "FurnDE_Timber", cap_top=True)
    return True


def _emit_warehouse_door_leaf(sc, wx, wz, yaw_rad, yaw_open_rad, w=0.62, h=1.72, y0=0.62):
    """Detail quad slab (open steel van/shed door leaf) hinged near (wx,wz), extending along yaw_open."""
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
    oa, osa = math.cos(yaw_open_rad), math.sin(yaw_open_rad)
    p0 = (wx, wz)
    p1 = (wx + oa * w, wz + osa * w)
    p2 = (wx + ca * 0.035 + oa * w, wz + sa * 0.035 + osa * w)
    p3 = (wx + ca * 0.035, wz + sa * 0.035)
    cy = sc.ground_y(wx, wz)
    # faces
    _emit_quad_out_hint(sc, [(p0[0], cy + y0, p0[1]), (p1[0], cy + y0, p1[1]),
                             (p1[0], cy + y0 + h, p1[1]), (p0[0], cy + y0 + h, p0[1])],
                        "DarkMetalFrameDE", (ca, sa))
    _emit_quad_out_hint(sc, [(p3[0], cy + y0, p3[1]), (p2[0], cy + y0, p2[1]),
                             (p2[0], cy + y0 + h, p2[1]), (p3[0], cy + y0 + h, p3[1])],
                        "VanBodyWhiteDE", (-ca, -sa))
    # thin edges (top + free end)
    _emit_quad_out_hint(sc, [(p0[0], cy + y0 + h, p0[1]), (p1[0], cy + y0 + h, p1[1]),
                             (p2[0], cy + y0 + h, p2[1]), (p3[0], cy + y0 + h, p3[1])],
                        "VanBodyWhiteDE", (0.0, 0.0)) if False else None
    sc.mesh.add_quad_auto_uv(sc.to_local(p0[0], cy + y0 + h, p0[1]), sc.to_local(p1[0], cy + y0 + h, p1[1]),
                             sc.to_local(p2[0], cy + y0 + h, p2[1]), sc.to_local(p3[0], cy + y0 + h, p3[1]),
                             "VanBodyWhiteDE", force_up=True, uv_scale=1.0)


def _emit_tri_out_hint(sc, p0, p1, p2, mat, hint, uv=(0.0, 0.0, 1.0, 0.0, 0.5, 1.0)):
    """Emit world-space triangle with outward horizontal hint (nx, nz)."""
    pts = [sc.to_local(*p) for p in (p0, p1, p2)]
    e1 = (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1], pts[1][2] - pts[0][2])
    e2 = (pts[2][0] - pts[0][0], pts[2][1] - pts[0][1], pts[2][2] - pts[0][2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    if cnx * hint[0] + cny * (-hint[1]) < 0.0:
        pts = [pts[0], pts[2], pts[1]]
    idxs = [sc.mesh.add_vert(*p) for p in pts]
    sc.mesh.add_face(idxs, mat, uvs=[(uv[0], uv[1]), (uv[2], uv[3]), (uv[4], uv[5])], smooth=False)


def _emit_wheel_simple(sc, Pfun, u_pos, v_side, r, width, cy, segs=6, rim_ref=None):
    """Low-poly wheel (axis along local v at v_side) for showroom cars and delivery vans.
    Lowest tire vertex sits exactly at cy - r (grounded on floor/base)."""
    import math as _m
    v_in = v_side - _m.copysign(width * 0.5, v_side)
    v_out = v_side + _m.copysign(width * 0.5, v_side)
    ring_in, ring_out = [], []
    for i in range(segs):
        a = 2.0 * _m.pi * i / segs
        du = _m.cos(a) * r
        dy = _m.sin(a) * r
        ring_in.append(Pfun(u_pos + du, v_in, cy + dy))
        ring_out.append(Pfun(u_pos + du, v_out, cy + dy))
    side_sign = 1.0 if v_side >= 0 else -1.0
    for i in range(segs):
        jn = (i + 1) % segs
        # tread outward hint radial in (u, y) -> use horizontal-ish hint in u direction + top/bottom handled by
        # two quads? Use generic add_quad_auto_uv with upward when y is top? Simpler: emit double-sided-safe
        # triangles via explicit winding with normal pointing radial outward from wheel axis:
        p0, p1, p2, p3 = ring_in[i], ring_in[jn], ring_out[jn], ring_out[i]
        # midpoint normal hint
        mu = (_m.cos(2 * _m.pi * (i + 0.5) / segs) * ux_dir if False else 0.0)
        l_pts = [sc.to_local(*p) for p in (p0, p1, p2, p3)]
        idxs = [sc.mesh.add_vert(*p) for p in l_pts]
        sc.mesh.add_face(idxs, "CarTireDE", uvs=[(0, 0), (0.2, 0), (0.2, 0.3), (0, 0.3)], smooth=True)
        # second winding for robustness (tire small, negligible tri cost)
        idxs2 = [sc.mesh.add_vert(*p) for p in (p0, p3, p2, p1)]
        sc.mesh.add_face(idxs2, "CarTireDE", uvs=[(0, 0), (0.2, 0), (0.2, 0.3), (0, 0.3)], smooth=True)
    # outer cap (tire dark disc) + metallic rim hub
    c_out = Pfun(u_pos, v_out, cy)
    c_hub = Pfun(u_pos, v_out + _m.copysign(0.018, v_side), cy)
    lc = sc.to_local(*c_out)
    ic = sc.mesh.add_vert(*lc)
    for i in range(segs):
        jn = (i + 1) % segs
        p0 = sc.to_local(*ring_out[i]); p1 = sc.to_local(*ring_out[jn])
        i0 = sc.mesh.add_vert(*p0); i1 = sc.mesh.add_vert(*p1)
        if side_sign > 0:
            sc.mesh.add_face([ic, i1, i0], "CarTireDE", uvs=[(0.5, 0.5), (0, 0), (1, 0)])
        else:
            sc.mesh.add_face([ic, i0, i1], "CarTireDE", uvs=[(0.5, 0.5), (0, 0), (1, 0)])
    # hub (rim) disc
    lh = sc.to_local(*c_hub)
    ih = sc.mesh.add_vert(*lh)
    hub_r = r * 0.58
    hub_pts = []
    for i in range(segs):
        a = 2.0 * _m.pi * i / segs
        pp = Pfun(u_pos + _m.cos(a) * hub_r, v_out + _m.copysign(0.022, v_side), cy + _m.sin(a) * hub_r)
        hub_pts.append(sc.mesh.add_vert(*sc.to_local(*pp)))
    for i in range(segs):
        jn = (i + 1) % segs
        if side_sign > 0:
            sc.mesh.add_face([ih, hub_pts[jn], hub_pts[i]], "CarRimDE", uvs=[(0.5, 0.5), (0, 0), (1, 0)])
        else:
            sc.mesh.add_face([ih, hub_pts[i], hub_pts[jn]], "CarRimDE", uvs=[(0.5, 0.5), (0, 0), (1, 0)])


def _emit_display_car(sc, wx, wz, yaw_rad, floor_y, body_mat="ShowroomCarSilverDE"):
    """Clean low-poly showroom display car (~230 tris): metallic body loft + dark cabin glass + 4 wheels + lights.
    Sits with wheel bottoms flush on floor_y. Heights in stations are relative to floor_y."""
    ux, uz = math.cos(yaw_rad), math.sin(yaw_rad)
    vx, vz = -uz, ux

    def P(u, v, y_rel):
        return (wx + ux * u + vx * v, floor_y + y_rel, wz + uz * u + vz * v)

    def hint_v(side):
        return (vx * side, vz * side)

    # Body lower hull stations: (u, w_bot, w_mid, w_top, y_bot, y_mid, y_top) relative to floor_y
    stations = [
        (-2.06, 0.65, 0.80, 0.70, 0.34, 0.66, 0.80),
        (-1.82, 0.79, 0.87, 0.82, 0.27, 0.72, 0.89),
        (-0.72, 0.83, 0.89, 0.84, 0.25, 0.75, 0.92),
        (0.52, 0.83, 0.89, 0.84, 0.25, 0.75, 0.92),
        (1.50, 0.79, 0.85, 0.78, 0.29, 0.70, 0.83),
        (2.06, 0.64, 0.75, 0.66, 0.36, 0.62, 0.70),
    ]

    def ring(st):
        u, wb, wm, wt, yb, ym, yt = st
        return [(u, -wb, yb), (u, -wm, ym), (u, -wt, yt), (u, wt, yt), (u, wm, ym), (u, wb, yb)]

    rings = [ring(s) for s in stations]
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for (ia, ib, kind) in ((0, 1, 'sideR'), (1, 2, 'sideR'), (2, 3, 'top'), (3, 4, 'sideL'), (4, 5, 'sideL')):
            q = [P(*r0[ia]), P(*r1[ia]), P(*r1[ib]), P(*r0[ib])]
            if kind == 'top':
                sc.mesh.add_quad_auto_uv(sc.to_local(*q[0]), sc.to_local(*q[1]), sc.to_local(*q[2]), sc.to_local(*q[3]),
                                         body_mat, force_up=True, uv_scale=0.5)
            else:
                h = hint_v(-1.0 if kind == 'sideR' else 1.0)
                _emit_quad_out_hint(sc, q, body_mat, h)
    # front & rear end caps (fan around upper center)
    for (rg, hint, sgn) in ((rings[-1], (ux, uz), 1.0), (rings[0], (-ux, -uz), -1.0)):
        st = stations[-1] if sgn > 0 else stations[0]
        cpt = P(st[0], 0.0, st[5])
        edges = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5)]
        for (ia, ib) in edges:
            _emit_tri_out_hint(sc, cpt, P(*rg[ia]), P(*rg[ib]), body_mat, hint)

    # Cabin greenhouse glass loft (relative to floor)
    cab = [
        (-1.42, 0.77, 0.62, 0.90, 1.00),
        (-0.92, 0.80, 0.56, 0.90, 1.36),
        (0.30, 0.80, 0.56, 0.90, 1.37),
        (0.94, 0.77, 0.62, 0.90, 1.02),
    ]

    def cring(c):
        u, wb, wt, yb, yt = c
        return [(u, -wb, yb), (u, -wt, yt), (u, wt, yt), (u, wb, yb)]

    crings = [cring(c) for c in cab]
    for i in range(len(crings) - 1):
        r0, r1 = crings[i], crings[i + 1]
        qr = [P(*r0[0]), P(*r1[0]), P(*r1[1]), P(*r0[1])]
        _emit_quad_out_hint(sc, qr, "THA7WindowAtlasDE", hint_v(-1.0))
        ql = [P(*r0[3]), P(*r1[3]), P(*r1[2]), P(*r0[2])]
        _emit_quad_out_hint(sc, ql, "THA7WindowAtlasDE", hint_v(1.0))
        qt = [P(*r0[1]), P(*r1[1]), P(*r1[2]), P(*r0[2])]
        top_mat = body_mat if i == 1 else "THA7WindowAtlasDE"
        sc.mesh.add_quad_auto_uv(sc.to_local(*qt[0]), sc.to_local(*qt[1]), sc.to_local(*qt[2]), sc.to_local(*qt[3]),
                                 top_mat, force_up=True, uv_scale=0.5)
    for rg, hint in ((crings[0], (-ux, -uz)), (crings[-1], (ux, uz))):
        _emit_quad_out_hint(sc, [P(*rg[0]), P(*rg[3]), P(*rg[2]), P(*rg[1])], "THA7WindowAtlasDE", hint)
    # body-color roof panel slightly above roof top
    roof_q = [P(-0.88, -0.50, 1.345), P(0.26, -0.50, 1.378), P(0.26, 0.50, 1.378), P(-0.88, 0.50, 1.345)]
    sc.mesh.add_quad_auto_uv(sc.to_local(*roof_q[0]), sc.to_local(*roof_q[1]), sc.to_local(*roof_q[2]), sc.to_local(*roof_q[3]),
                             body_mat, force_up=True, uv_scale=0.5)
    # B-pillars (left/right thin body-color strips over glass side)
    for side in (-1.0, 1.0):
        p0 = P(-0.36, side * 0.70, 0.90)
        p1 = P(-0.24, side * 0.66, 0.90)
        p2 = P(-0.24, side * 0.585, 1.365)
        p3 = P(-0.36, side * 0.625, 1.365)
        _emit_quad_out_hint(sc, [p0, p1, p2, p3], body_mat, hint_v(side))

    # Wheels (4) — bottoms exactly at floor_y
    for wu in (-1.30, 1.30):
        for side in (-1.0, 1.0):
            _emit_wheel_simple(sc, P, wu, side * 0.84, 0.30, 0.20, 0.30, segs=6)

    # Front grille / headlights + rear taillights (relative heights)
    _emit_quad_out_hint(sc, [P(2.07, -0.34, 0.46), P(2.07, 0.34, 0.46), P(2.07, 0.34, 0.60), P(2.07, -0.34, 0.60)],
                        "plinth_dark_de", (ux, uz))
    for side in (-1.0, 1.0):
        _emit_quad_out_hint(sc, [P(2.07, side * 0.46 - 0.16, 0.56), P(2.07, side * 0.46 + 0.16, 0.56),
                                 P(2.07, side * 0.46 + 0.16, 0.68), P(2.07, side * 0.46 - 0.16, 0.68)],
                            "WhiteAccentDE", (ux, uz))
        _emit_quad_out_hint(sc, [P(-2.07, side * 0.44 - 0.18, 0.64), P(-2.07, side * 0.44 + 0.18, 0.64),
                                 P(-2.07, side * 0.44 + 0.18, 0.78), P(-2.07, side * 0.44 - 0.18, 0.78)],
                            "RedAccentDE", (-ux, -uz))

    # ---- Cycle 6 detail: dark wheel-arch fender flares, rocker trim, side mirrors, license plates ----
    for side in (-1.0, 1.0):
        hv = hint_v(side)
        # wheel-arch flares: 8-segment dark crescent over each wheel opening
        for wu in (-1.30, 1.30):
            nseg = 7
            r_out, r_in = 0.455, 0.345
            cyw = 0.30
            vp = side * 0.908
            for k in range(nseg):
                a0 = math.pi * (k - 0.06) / float(nseg)
                a1 = math.pi * (k + 1.06) / float(nseg)
                def arc_pt(ang, rr):
                    return P(wu + math.cos(ang) * rr, vp, cyw + math.sin(ang) * rr + 0.012)
                q = [arc_pt(a0, r_in), arc_pt(a0, r_out), arc_pt(a1, r_out), arc_pt(a1, r_in)]
                _emit_quad_out_hint(sc, q, "plinth_dark_de", hv)
        # rocker panel dark sill strip between wheels
        vp_r = side * 0.898
        _emit_quad_out_hint(sc, [P(-0.92, vp_r, 0.24), P(0.92, vp_r, 0.24),
                                 P(0.92, vp_r, 0.325), P(-0.92, vp_r, 0.325)], "plinth_dark_de", hv)
        # side mirror: coloured housing + stalk + dark glass face
        mu0, mu1 = 0.72, 0.88
        v_in, v_out = side * 0.935, side * 1.075
        my0, my1 = 0.945, 1.03
        # outer face (facing away from body along v)
        _emit_quad_out_hint(sc, [P(mu0, v_out, my0), P(mu1, v_out, my0), P(mu1, v_out, my1), P(mu0, v_out, my1)],
                            body_mat, hv)
        # front & rear end faces
        _emit_quad_out_hint(sc, [P(mu1, v_in, my0), P(mu1, v_out, my0), P(mu1, v_out, my1), P(mu1, v_in, my1)],
                            body_mat, (ux, uz))
        _emit_quad_out_hint(sc, [P(mu0, v_in, my0), P(mu0, v_out, my0), P(mu0, v_out, my1), P(mu0, v_in, my1)],
                            body_mat, (-ux, -uz))
        # mirror glass on the rearward face (dark glossy sliver)
        _emit_quad_out_hint(sc, [P(mu0 - 0.012, v_in + (v_out - v_in) * 0.12, my0 + 0.012),
                                 P(mu0 - 0.012, v_in + (v_out - v_in) * 0.88, my0 + 0.012),
                                 P(mu0 - 0.012, v_in + (v_out - v_in) * 0.88, my1 - 0.010),
                                 P(mu0 - 0.012, v_in + (v_out - v_in) * 0.12, my1 - 0.010)],
                            "THA7WindowAtlasDE", (-ux, -uz))
        # mirror top cap
        sc.mesh.add_quad_auto_uv(sc.to_local(*P(mu0, v_in, my1)), sc.to_local(*P(mu1, v_in, my1)),
                                 sc.to_local(*P(mu1, v_out, my1)), sc.to_local(*P(mu0, v_out, my1)),
                                 body_mat, force_up=True, uv_scale=0.5)
        # mirror stalk connecting housing to body
        _emit_quad_out_hint(sc, [P(mu0 + 0.05, side * 0.84, my0 + 0.005), P(mu0 + 0.09, side * 0.84, my0 + 0.005),
                                 P(mu0 + 0.09, side * 0.95, my0 + 0.055), P(mu0 + 0.05, side * 0.95, my0 + 0.055)],
                            "plinth_dark_de", (ux, uz))
    # front + rear license plates (white plate with dark lettering bands + blue EU strip)
    for (u_pl, hint, y_lo) in ((2.082, (ux, uz), 0.425), (-2.082, (-ux, -uz), 0.585)):
        _emit_quad_out_hint(sc, [P(u_pl, -0.26, y_lo), P(u_pl, 0.26, y_lo),
                                 P(u_pl, 0.26, y_lo + 0.13), P(u_pl, -0.26, y_lo + 0.13)],
                            "WhiteAccentDE", hint)
        # dark text bars (two groups) + small blue EU band
        for (v0, v1) in ((-0.20, -0.02), (0.01, 0.21)):
            _emit_quad_out_hint(sc, [P(u_pl + 0.004 * (1 if hint[0] * ux >= 0 else -1), v0, y_lo + 0.038),
                                     P(u_pl + 0.004 * (1 if hint[0] * ux >= 0 else -1), v1, y_lo + 0.038),
                                     P(u_pl + 0.004 * (1 if hint[0] * ux >= 0 else -1), v1, y_lo + 0.092),
                                     P(u_pl + 0.004 * (1 if hint[0] * ux >= 0 else -1), v0, y_lo + 0.092)],
                                "plinth_dark_de", hint)
        _emit_quad_out_hint(sc, [P(u_pl + 0.006 * (1 if hint[0] * ux >= 0 else -1), -0.255, y_lo + 0.012),
                                 P(u_pl + 0.006 * (1 if hint[0] * ux >= 0 else -1), -0.205, y_lo + 0.012),
                                 P(u_pl + 0.006 * (1 if hint[0] * ux >= 0 else -1), -0.205, y_lo + 0.118),
                                 P(u_pl + 0.006 * (1 if hint[0] * ux >= 0 else -1), -0.255, y_lo + 0.118)],
                            "BlueAccentDE", hint)


def _fleet_livery(sc, bnum):
    """Fleet livery lookup: returns (sign_key, stripe_mat) for dock bay number.
    Cycle 7: liveries for all 10 docks (4 LOEER KERAMIK, 5 LAGERHALLE NORD, 6/7 SMA LOGISTIK, 8 GEBAEUDE 11)."""
    defs = {
        1: ("EDEKA", (210, 28, 28), (250, 250, 248), "RedAccentDE"),
        2: ("EDEKA", (210, 28, 28), (250, 250, 248), "RedAccentDE"),
        3: ("ROGOWSKI HOLZ", (238, 236, 230), (44, 54, 32), "WhiteAccentDE"),
        4: ("LOEER KERAMIK", (18, 96, 112), (246, 250, 250), "BlueAccentDE"),
        5: ("LAGERHALLE NORD", (222, 108, 16), (252, 250, 244), "OrangeAccentDE"),
        6: ("SMA LOGISTIK", (20, 96, 68), (248, 250, 246), "BlueAccentDE"),
        7: ("SMA LOGISTIK", (20, 96, 68), (248, 250, 246), "BlueAccentDE"),
        8: ("GEBAEUDE 11", (72, 76, 84), (246, 206, 34), "plinth_dark_de"),
        9: ("LSK LINDNER", (24, 42, 82), (245, 247, 250), "BlueAccentDE"),
        10: ("G50 LOGISTIK", (40, 44, 50), (245, 200, 30), "plinth_dark_de"),
    }
    ld = defs.get(bnum)
    if ld is None:
        return None
    ltxt, lbg, lfg, lstripe = ld
    lkey = sc.mat_bank.make_shop_sign_tex(ltxt, bg_rgb=lbg, fg_rgb=lfg)
    return (lkey, lstripe)


def _emit_delivery_van(sc, wx, wz, yaw_rad, body_mat="VanBodyWhiteDE", livery=None):
    """Low-poly commercial delivery van backed to a loading dock (~190 tris). Grounded on local FSB terrain.
    Cycle 6: optional livery=(sign_key, stripe_mat) paints side/front/rear fleet branding panels + colour band."""
    ux, uz = math.cos(yaw_rad), math.sin(yaw_rad)
    vx, vz = -uz, ux

    # Dense terrain minimum under van footprint (wheels flush)
    mins = []
    for i in range(7):
        uu = -2.55 + 5.10 * i / 6.0
        for j in range(5):
            vv = -1.05 + 2.10 * j / 4.0
            px = wx + ux * uu + vx * vv
            pz = wz + uz * uu + vz * vv
            mins.append(sc.ground_y(px, pz))
    base_y = min(mins) - 0.025

    def P(u, v, y):
        return (wx + ux * u + vx * v, base_y + y, wz + uz * u + vz * v)

    def hint_v(side):
        return (vx * side, vz * side)

    # Cargo + cab body stations: (u, w_bot, w_mid, w_top, y_bot, y_mid, y_top)
    stations = [
        (-2.45, 0.78, 0.90, 0.82, 0.30, 1.02, 1.94),
        (-2.12, 0.86, 0.96, 0.90, 0.26, 1.05, 2.08),
        (1.15, 0.88, 0.97, 0.90, 0.26, 1.05, 2.10),
        (1.72, 0.86, 0.95, 0.88, 0.28, 1.04, 2.02),
        (2.32, 0.80, 0.90, 0.82, 0.34, 0.88, 1.20),
        (2.48, 0.72, 0.82, 0.74, 0.40, 0.72, 0.96),
    ]

    def ring(st):
        u, wb, wm, wt, yb, ym, yt = st
        return [(u, -wb, yb), (u, -wm, ym), (u, -wt, yt), (u, wt, yt), (u, wm, ym), (u, wb, yb)]

    rings = [ring(s) for s in stations]
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for (ia, ib, kind) in ((0, 1, 'sideR'), (1, 2, 'sideR'), (2, 3, 'top'), (3, 4, 'sideL'), (4, 5, 'sideL')):
            q = [P(*r0[ia]), P(*r1[ia]), P(*r1[ib]), P(*r0[ib])]
            if kind == 'top':
                mat = "THA7WindowAtlasDE" if i == 3 else body_mat
                sc.mesh.add_quad_auto_uv(sc.to_local(*q[0]), sc.to_local(*q[1]), sc.to_local(*q[2]), sc.to_local(*q[3]),
                                         mat, force_up=True, uv_scale=0.5)
            else:
                _emit_quad_out_hint(sc, q, body_mat, hint_v(-1.0 if kind == 'sideR' else 1.0))
    # end caps
    for (rg, st, hint) in ((rings[-1], stations[-1], (ux, uz)), (rings[0], stations[0], (-ux, -uz))):
        cpt = P(st[0], 0.0, st[5])
        for (ia, ib) in ((0, 1), (1, 2), (2, 3), (3, 4), (4, 5)):
            _emit_tri_out_hint(sc, cpt, P(*rg[ia]), P(*rg[ib]), body_mat, hint)
    # windshield glass quad on sloped top between station 3 and 4
    ws = [P(1.80, -0.81, 1.93), P(2.24, -0.76, 1.34), P(2.24, 0.76, 1.34), P(1.80, 0.81, 1.93)]
    sc.mesh.add_quad_auto_uv(sc.to_local(*ws[0]), sc.to_local(*ws[1]), sc.to_local(*ws[2]), sc.to_local(*ws[3]),
                             "THA7WindowAtlasDE", force_up=True, uv_scale=0.5)
    # side cab windows
    for side in (-1.0, 1.0):
        qw = [P(1.22, side * 0.972, 1.28), P(1.66, side * 0.960, 1.28), P(1.66, side * 0.932, 1.88), P(1.22, side * 0.950, 1.88)]
        _emit_quad_out_hint(sc, qw, "THA7WindowAtlasDE", hint_v(side))
    # headlights (front) + vertical red taillights (rear) + bumpers
    _emit_quad_out_hint(sc, [P(2.495, -0.70, 0.42), P(2.495, 0.70, 0.42), P(2.495, 0.70, 0.58), P(2.495, -0.70, 0.58)],
                        "plinth_dark_de", (ux, uz))
    _emit_quad_out_hint(sc, [P(-2.465, -0.80, 0.42), P(-2.465, 0.80, 0.42), P(-2.465, 0.80, 0.60), P(-2.465, -0.80, 0.60)],
                        "plinth_dark_de", (-ux, -uz))
    for side in (-1.0, 1.0):
        _emit_quad_out_hint(sc, [P(2.495, side * 0.62 - 0.14, 0.64), P(2.495, side * 0.62 + 0.14, 0.64),
                                 P(2.495, side * 0.62 + 0.14, 0.80), P(2.495, side * 0.62 - 0.14, 0.80)],
                            "WhiteAccentDE", (ux, uz))
        _emit_quad_out_hint(sc, [P(-2.465, side * 0.72 - 0.09, 0.86), P(-2.465, side * 0.72 + 0.09, 0.86),
                                 P(-2.465, side * 0.72 + 0.09, 1.48), P(-2.465, side * 0.72 - 0.09, 1.48)],
                            "RedAccentDE", (-ux, -uz))
    # rear door center seam
    _emit_quad_out_hint(sc, [P(-2.462, -0.025, 0.62), P(-2.462, 0.025, 0.62), P(-2.462, 0.025, 1.85), P(-2.462, -0.025, 1.85)],
                        "plinth_dark_de", (-ux, -uz))
    # Cycle 6 fleet livery: colored waist stripe + side/top/rear logo panels + door handle/outline detail
    if livery is not None:
        _l_sign, _l_stripe = livery
        for side in (-1.0, 1.0):
            hv_s = hint_v(side)
            # lower colour stripe along both cargo sides (proud ~0.02m of sloped body)
            vs_lo, vs_hi = side * 0.982, side * 0.958
            _emit_quad_out_hint(sc, [P(-2.05, side * 0.966, 0.56), P(1.42, side * 0.966, 0.56),
                                     P(1.42, vs_hi, 0.84), P(-2.05, vs_hi, 0.84)], _l_stripe, hv_s)
            # side brand panel (above stripe, on cargo side wall, set slightly proud of sloped skin)
            v_top, v_bot = side * 0.972, side * 0.990
            sp_pts = [P(-1.78, v_bot, 1.22), P(0.62, v_bot, 1.22), P(0.62, v_top, 1.74), P(-1.78, v_top, 1.74)]
            _emit_quad_out_hint(sc, sp_pts, _l_stripe, hv_s)
            sp_in = [P(-1.74, v_bot + side * 0.004, 1.255), P(0.58, v_bot + side * 0.004, 1.255),
                     P(0.58, v_top + side * 0.004, 1.705), P(-1.74, v_top + side * 0.004, 1.705)]
            if side > 0:
                _emit_sign_text(sc, sp_in[0], sp_in[1], sp_in[2], sp_in[3], _l_sign, hv_s, u0_at_B=False)
            else:
                _emit_sign_text(sc, sp_in[0], sp_in[1], sp_in[2], sp_in[3], _l_sign, hv_s, u0_at_B=True)
            # cargo side panel seam lines (2 vertical navy seams + horizontal trim)
            for su_seam in (-1.05, -0.10, 0.70):
                _emit_quad_out_hint(sc, [P(su_seam - 0.016, side * 0.989, 0.90), P(su_seam + 0.016, side * 0.989, 0.90),
                                         P(su_seam + 0.016, side * 0.978, 1.86), P(su_seam - 0.016, side * 0.978, 1.86)],
                                    "plinth_dark_de", hv_s)
            # cab door handle + mirror pods
            _emit_quad_out_hint(sc, [P(1.02, side * 0.978, 0.94), P(1.24, side * 0.978, 0.94),
                                     P(1.24, side * 0.968, 1.01), P(1.02, side * 0.968, 1.01)], "plinth_dark_de", hv_s)
            _emit_quad_out_hint(sc, [P(1.58, side * 0.99, 1.30), P(1.70, side * 0.99, 1.30),
                                     P(1.70, side * 1.12, 1.48), P(1.58, side * 1.12, 1.48)], "plinth_dark_de", hv_s)
        # rear door brand panels (both leaves, facing the dock/walkway) + upper red band
        _emit_quad_out_hint(sc, [P(-2.47, -0.96, 1.66), P(-2.47, 0.96, 1.66),
                                 P(-2.47, 0.96, 1.90), P(-2.47, -0.96, 1.90)], _l_stripe, (-ux, -uz))
        for sgn_r in (-1.0, 1.0):
            rq = [P(-2.476, sgn_r * 0.06, 0.95), P(-2.476, sgn_r * 0.78, 0.95),
                  P(-2.476, sgn_r * 0.78, 1.50), P(-2.476, sgn_r * 0.06, 1.50)]
            _emit_sign_text(sc, rq[0], rq[1], rq[2], rq[3], _l_sign, (-ux, -uz), u0_at_B=(sgn_r < 0))
        # front hood fleet stripe + roof marker
        _emit_quad_out_hint(sc, [P(2.06, -0.78, 1.20), P(2.06, 0.78, 1.20),
                                 P(2.36, 0.84, 1.04), P(2.36, -0.84, 1.04)], _l_stripe, (ux, uz))
    # wheels (4) radius 0.34
    for wu in (-1.56, 1.58):
        for side in (-1.0, 1.0):
            _emit_wheel_simple(sc, P, wu, side * 0.84, 0.34, 0.22, 0.34, segs=8)
    return base_y


def _emit_sign_text(sc, A, B, C, D, mat, out_hint, u0_at_B=None):
    """Emit textured sign quad from corners A(low-u,y0), B(high-u,y0), C(high-u,y1), D(low-u,y1).
    Cycle 6: auto-computes text handedness from world A->B and outward normal so every sign reads
    left->right for a viewer standing outside the facade (fixes mirrored text on all CCW-edge signs).
    The optional u0_at_B argument is ignored (kept for backwards-compatible call signatures)."""
    # Viewer on +out_hint side sees screen-right r = (nz, -nx) in world (x, z).
    # If A->B points along +r, then A is viewer-left -> UV u=0 must sit at A (uvs normal);
    # otherwise B is viewer-left -> u=0 at B (uvs reversed).
    abx, abz = B[0] - A[0], B[2] - A[2]
    rx, rz = out_hint[1], -out_hint[0]
    u0_at_A = (abx * rx + abz * rz) > 0.0
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)] if u0_at_A else [(1.0, 0.0), (0.0, 0.0), (0.0, 1.0), (1.0, 1.0)]
    pts = [sc.to_local(*p) for p in (A, B, C, D)]
    e1 = (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1], pts[1][2] - pts[0][2])
    e2 = (pts[3][0] - pts[0][0], pts[3][1] - pts[0][1], pts[3][2] - pts[0][2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    if cnx * out_hint[0] + cny * (-out_hint[1]) < 0.0:
        pts = [pts[1], pts[0], pts[3], pts[2]]
        uvs = [uvs[1], uvs[0], uvs[3], uvs[2]]
    idxs = [sc.mesh.add_vert(*p) for p in pts]
    sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def _build_gemeindezentrum(sc, block_id, placed_trees=None):
    fp = _ensure_ccw(GEM_FP)
    n = len(fp)
    gys = []
    for i in range(n):
        emx, emn = _edge_max_ground(sc, fp[i], fp[(i + 1) % n], step=2.0)
        gys.append(emx)
    gmax_all = max(gys)
    gmin_all = min(gys)
    base_top = gmax_all + 0.20
    wall_mat = "plaster_cream_de"
    accent_mat = "BlueAccentDE"
    glass_mat = "THA7WindowAtlasDE"
    wall_bot = gmin_all - 2.0
    plinth_top = base_top + 0.90

    # Cycle 3: stepped massing — outer podium (full 5-pt footprint) up to eave_podium,
    # inner upper block (shrunk 0.79) up to eave_main, glazed stair tower to 17.45m.
    eave_podium = base_top + 8.60
    eave_main = base_top + 11.80
    pod_cap_y = eave_podium + 0.28

    # --- Outer podium shell (full fp) ---
    for i in range(n):
        a, b = fp[i], fp[(i + 1) % n]
        _emit_wall_quad(sc, a, b, wall_bot, plinth_top, "plinth_dark_de", u_scale=0.5, v_scale=0.5)
        _emit_wall_quad(sc, a, b, plinth_top, eave_podium - 0.55, wall_mat, u_scale=0.5, v_scale=0.5)
        _emit_wall_quad(sc, a, b, eave_podium - 0.55, eave_podium, accent_mat, u_scale=0.5, v_scale=0.5)
        _emit_wall_quad(sc, a, b, plinth_top + 6.35, plinth_top + 6.65, accent_mat, u_scale=0.5, v_scale=0.5)
    # podium flat roof terrace deck + outer parapet rim
    _emit_horizontal_quad(sc, fp, pod_cap_y, "roof_slate_de", upward=True)
    for i in range(n):
        a, b = fp[i], fp[(i + 1) % n]
        _emit_wall_quad(sc, a, b, eave_podium, pod_cap_y + 0.22, wall_mat, u_scale=0.5, v_scale=0.5)

    # --- Inner stepped upper block ---
    ux1, uz1, nx1, nz1, L1 = _edge_normal(fp[1], fp[2])
    ctr = _poly_centroid(fp)
    ufp = _ensure_ccw(_shrink_toward(fp, 0.79))
    for i in range(5):
        a, b = ufp[i], ufp[(i + 1) % 5]
        _emit_wall_quad(sc, a, b, pod_cap_y - 0.30, pod_cap_y + 0.40, accent_mat, u_scale=0.5, v_scale=0.5)
        _emit_wall_quad(sc, a, b, pod_cap_y + 0.40, eave_main - 0.55, wall_mat, u_scale=0.5, v_scale=0.5)
        _emit_wall_quad(sc, a, b, eave_main - 0.55, eave_main, accent_mat, u_scale=0.5, v_scale=0.5)
    up_cap_y = eave_main + 0.30
    _emit_horizontal_quad(sc, ufp, up_cap_y, "roof_slate_de", upward=True)
    for i in range(5):
        a, b = ufp[i], ufp[(i + 1) % 5]
        _emit_wall_quad(sc, a, b, eave_main, up_cap_y + 0.25, wall_mat, u_scale=0.5, v_scale=0.5)

    # Terrace paving strips on podium around upper block (edges 1,2,4)
    def _edge_terrace(ei, u_a, u_b, d_a, d_b, mat="TerracePaveDE"):
        aa, bb = fp[ei], fp[(ei + 1) % n]
        dx, dz = bb[0] - aa[0], bb[1] - aa[1]
        LL = math.hypot(dx, dz) or 1.0
        ex, ez = dx / LL, dz / LL
        # physical CCW outward normal is (-dz, dx)/LL; terrace extends INWARD: (dz, -dx)/LL
        nx_e, nz_e = dz / LL, -dx / LL
        def P(u, d):
            return (aa[0] + ex * u + nx_e * d, aa[1] + ez * u + nz_e * d)
        q = [P(u_a, d_a), P(u_b, d_a), P(u_b, d_b), P(u_a, d_b)]
        if not all(_pt_in_poly(p, fp) for p in q):
            return
        ty = pod_cap_y + 0.035
        pts_t = [(p[0], ty, p[1]) for p in q]
        sc.mesh.add_quad_auto_uv(sc.to_local(*pts_t[0]), sc.to_local(*pts_t[1]),
                                 sc.to_local(*pts_t[2]), sc.to_local(*pts_t[3]), mat, force_up=True, uv_scale=0.5)
    _edge_terrace(0, 1.2, 14.8, 0.9, 5.0)
    _edge_terrace(1, 14.0, 78.0, 0.9, 3.3)
    _edge_terrace(2, 5.0, 39.0, 0.9, 4.7)
    _edge_terrace(3, 6.0, 52.0, 0.9, 4.8)
    _edge_terrace(4, 16.0, 118.0, 0.9, 4.7)

    # --- Podium & upper-block roof terrace balustrades (galvanized posts + top/mid rails) ---
    def _terrace_balustrade(poly_pts, edge_i, y_base, u_a, u_b, post_step=4.2, rail_h=1.02):
        aa, bb = poly_pts[edge_i], poly_pts[(edge_i + 1) % len(poly_pts)]
        dx, dz = bb[0] - aa[0], bb[1] - aa[1]
        LL = math.hypot(dx, dz) or 1.0
        ex, ez = dx / LL, dz / LL
        # inward normal for physical CCW polygon is (dz, -dx)/LL; place rail just inside outer edge
        inx, inz = dz / LL, -dx / LL
        off = 0.22
        span = u_b - u_a
        if span < 1.5:
            return
        n_posts = max(2, int(round(span / post_step)) + 1)
        def P(u):
            return (aa[0] + ex * u + inx * off, aa[1] + ez * u + inz * off)
        # top rail & mid rail thin oriented boxes
        pa, pb = P(u_a), P(u_b)
        _emit_oriented_box_span(sc, pa, pb, y_base + rail_h - 0.055, y_base + rail_h, 0.035, "GalvSteelDE")
        _emit_oriented_box_span(sc, pa, pb, y_base + rail_h * 0.52 - 0.025, y_base + rail_h * 0.52 + 0.025, 0.024, "GalvSteelDE")
        # dark steel-glass balustrade infill band (thin quad plane inside posts, 8cm below top rail)
        inf = [(pa[0], y_base + 0.12, pa[1]), (pb[0], y_base + 0.12, pb[1]),
               (pb[0], y_base + rail_h - 0.12, pb[1]), (pa[0], y_base + rail_h - 0.12, pa[1])]
        # emit double-sided dark panel (SpandrelPanelDE is non-emissive dark glass-like panel)
        _emit_quad_out_hint(sc, inf, "SpandrelPanelDE", (inx, inz))
        _emit_quad_out_hint(sc, inf, "SpandrelPanelDE", (-inx, -inz))
        # posts (compact 2-face prism: outer visible face + top cap, 4 tris each)
        for k in range(n_posts):
            uu = u_a + span * k / float(n_posts - 1)
            px, pz = P(uu)
            tx, tz = -inz, inx
            r = 0.034
            # outer face (offset outward by +r along outward normal = -inx,-inz)
            ox, oz = -inx * r, -inz * r
            _emit_quad_out_hint(sc, [(px + ox - tx * r, y_base, pz + oz - tz * r),
                                     (px + ox + tx * r, y_base, pz + oz + tz * r),
                                     (px + ox + tx * r, y_base + rail_h, pz + oz + tz * r),
                                     (px + ox - tx * r, y_base + rail_h, pz + oz - tz * r)],
                                "GalvSteelDE", (-inx, -inz))
            # top cap
            _emit_horizontal_quad(sc, [(px + ox - tx * r, pz + oz - tz * r), (px + ox + tx * r, pz + oz + tz * r),
                                       (px + inx * r + tx * r, pz + inz * r + tz * r), (px + inx * r - tx * r, pz + inz * r - tz * r)],
                                  y_base + rail_h, "GalvSteelDE", upward=True)
    # Outer podium balustrades along the long street/hall-facing edges (1, 2, 4)
    _terrace_balustrade(fp, 1, pod_cap_y, 2.0, 94.0, post_step=6.2)
    _terrace_balustrade(fp, 2, pod_cap_y, 1.5, 42.5, post_step=6.2)
    _terrace_balustrade(fp, 4, pod_cap_y, 2.0, 134.0, post_step=6.2)
    _terrace_balustrade(fp, 3, pod_cap_y, 2.0, 57.0, post_step=6.2)
    # Upper roof terrace balustrades along the 2 primary visible edges above upper block cap
    for bi in (1, 4):
        aa_u, bb_u = ufp[bi], ufp[(bi + 1) % 5]
        Lu = math.hypot(bb_u[0] - aa_u[0], bb_u[1] - aa_u[1])
        if Lu > 6.0:
            _terrace_balustrade(ufp, bi, up_cap_y + 0.02, 1.2, Lu - 1.2, post_step=8.5, rail_h=0.98)

    # --- Stepped central upper stair tower reaching 17.45m, fully inside upper block ---
    tc_x = ctr[0] + nx1 * 3.0 - ux1 * 4.0
    tc_z = ctr[1] + nz1 * 3.0 - uz1 * 4.0
    tw, td = 9.0, 11.0
    c0 = (tc_x - ux1 * tw / 2 - nx1 * td / 2, tc_z - uz1 * tw / 2 - nz1 * td / 2)
    c1 = (tc_x + ux1 * tw / 2 - nx1 * td / 2, tc_z + uz1 * tw / 2 - nz1 * td / 2)
    c2 = (tc_x + ux1 * tw / 2 + nx1 * td / 2, tc_z + uz1 * tw / 2 + nz1 * td / 2)
    c3 = (tc_x - ux1 * tw / 2 + nx1 * td / 2, tc_z - uz1 * tw / 2 + nz1 * td / 2)
    tfp = _ensure_ccw([c0, c1, c2, c3])
    tower_top = base_top + 17.45
    tower_eave = tower_top - 0.45
    for i in range(4):
        a, b = tfp[i], tfp[(i + 1) % 4]
        _emit_wall_quad(sc, a, b, eave_main - 0.2, tower_eave, wall_mat, u_scale=0.5, v_scale=0.5)
        _emit_wall_quad(sc, a, b, tower_eave, tower_top, accent_mat, u_scale=0.5, v_scale=0.5)
    _emit_horizontal_quad(sc, tfp, tower_top, "roof_slate_de", upward=True)
    # glazed stairwell bays on SE/east-facing tower walls
    for i in range(4):
        a, b = tfp[i], tfp[(i + 1) % 4]
        fr = _face_frame(a, b)
        if fr["L"] < 5.0:
            continue
        if fr["nx"] * 1.0 + fr["nz"] * (-0.5) > 0.35:
            u_off = min(1.1, fr["L"] * 0.12)
            usable = fr["L"] - 2 * u_off
            nb = max(1, int(usable / 2.2))
            for b_i in range(nb):
                uc = u_off + usable * (b_i + 0.5) / nb
                _emit_window(sc, fr, uc, eave_main + 0.55, 1.5, 3.55, "DarkMetalFrameDE", style="casement", deep=True)
        else:
            u_off = min(1.4, fr["L"] * 0.16)
            usable = fr["L"] - 2 * u_off
            nb = max(1, int(usable / 2.6))
            for b_i in range(nb):
                uc = u_off + usable * (b_i + 0.5) / nb
                _emit_window(sc, fr, uc, eave_main + 1.05, 1.35, 2.55, "WhiteFrameDE", style="simple", deep=True)

    # --- Facade fenestration: outer podium 3 floors on all 5 edges ---
    frame_mat = "WhiteFrameDE"
    for i in range(n):
        a, b = fp[i], fp[(i + 1) % n]
        fr = _face_frame(a, b)
        L = fr["L"]
        if L < 4.0:
            continue
        emx = gys[i]
        nfl = 3
        floor_h = (eave_podium - 0.60 - plinth_top) / float(nfl)
        for fl in range(nfl):
            if fl == 0:
                wy0 = max(plinth_top + 0.90, emx + 0.90)
                wh = min(1.75, floor_h - 1.25)
            else:
                wy0 = plinth_top + fl * floor_h + 0.92
                wh = min(1.65, floor_h - 1.15)
            if wy0 + wh > eave_podium - 0.65:
                wh = eave_podium - 0.65 - wy0
            if wh < 0.55:
                continue
            u_off = min(1.0, L * 0.08)
            usable = max(1.0, L - 2 * u_off)
            bay_w = 3.1
            nb = max(1, min(30, int(usable / bay_w)))
            ww = min(1.9, (usable / max(1, nb)) * 0.52)
            for bi in range(nb):
                uc = u_off + usable * (bi + 0.5) / nb
                _emit_window(sc, fr, uc, wy0, ww, wh, frame_mat, style="casement" if fl == 0 else "simple",
                             deep=(fl == 0 and bi % 2 == 0))
    # upper stepped block ribbon windows on all 5 edges
    for i in range(5):
        a, b = ufp[i], ufp[(i + 1) % 5]
        fr = _face_frame(a, b)
        L = fr["L"]
        if L < 5.0:
            continue
        u_off = min(1.2, L * 0.08)
        usable = max(1.0, L - 2 * u_off)
        nb = max(1, min(30, int(usable / 3.2)))
        ww = min(1.9, (usable / max(1, nb)) * 0.50)
        wy0 = eave_podium + 1.05
        wh = min(1.55, eave_main - 0.7 - wy0)
        if wh >= 0.65:
            for bi in range(nb):
                uc = u_off + usable * (bi + 0.5) / nb
                _emit_window(sc, fr, uc, wy0, ww, wh, frame_mat, style="casement", deep=False)

    # --- Bespoke Front Entrance Portal & Canopy on edge2 (SW front facade) ---
    a2, b2 = fp[2], fp[3]
    fr2 = _face_frame(a2, b2)
    L2 = fr2["L"]
    uc2 = L2 * 0.50
    ux2, uz2, nx2, nz2 = fr2["ux"], fr2["uz"], fr2["nx"], fr2["nz"]
    p02 = fr2["p0"]
    emx2 = gys[2]

    def pt2(u, d, y):
        return (p02[0] + ux2 * u + nx2 * d, y, p02[1] + uz2 * u + nz2 * d)

    ent_y0 = max(plinth_top, emx2 + 0.15)
    ent_y1 = ent_y0 + 5.6
    pw = 2.6
    q_glass = [pt2(uc2 - pw + 0.3, 0.06, ent_y0 + 0.9), pt2(uc2 + pw - 0.3, 0.06, ent_y0 + 0.9),
               pt2(uc2 + pw - 0.3, 0.06, ent_y1 - 0.5), pt2(uc2 - pw + 0.3, 0.06, ent_y1 - 0.5)]
    _emit_quad_out_hint(sc, q_glass, glass_mat, (nx2, nz2))
    for mu in (-pw + 0.3, -1.1, 1.1, pw - 0.3):
        q_m = [pt2(uc2 + mu - 0.10, 0.12, ent_y0 + 0.9), pt2(uc2 + mu + 0.10, 0.12, ent_y0 + 0.9),
               pt2(uc2 + mu + 0.10, 0.12, ent_y1 - 0.5), pt2(uc2 + mu - 0.10, 0.12, ent_y1 - 0.5)]
        _emit_quad_out_hint(sc, q_m, "DarkMetalFrameDE", (nx2, nz2))

    def _pier(u_center, w_u):
        _emit_quad_out_hint(sc, [pt2(u_center - w_u / 2, 2.3, ent_y0), pt2(u_center + w_u / 2, 2.3, ent_y0),
                                 pt2(u_center + w_u / 2, 2.3, ent_y1), pt2(u_center - w_u / 2, 2.3, ent_y1)],
                            wall_mat, (nx2, nz2))
        _emit_quad_out_hint(sc, [pt2(u_center - w_u / 2, 2.3, ent_y0), pt2(u_center - w_u / 2, 0.0, ent_y0),
                                 pt2(u_center - w_u / 2, 0.0, ent_y1), pt2(u_center - w_u / 2, 2.3, ent_y1)],
                            wall_mat, (-ux2, -uz2))
        _emit_quad_out_hint(sc, [pt2(u_center + w_u / 2, 2.3, ent_y0), pt2(u_center + w_u / 2, 0.0, ent_y0),
                                 pt2(u_center + w_u / 2, 0.0, ent_y1), pt2(u_center + w_u / 2, 2.3, ent_y1)],
                            wall_mat, (ux2, uz2))
    _pier(uc2 - pw - 0.55, 1.10)
    _pier(uc2 + pw + 0.55, 1.10)
    can_y = ent_y1 + 0.10
    can_pts = [pt2(uc2 - 3.9, 0.0, can_y), pt2(uc2 + 3.9, 0.0, can_y),
               pt2(uc2 + 3.9, 3.4, can_y), pt2(uc2 - 3.9, 3.4, can_y)]
    lc = [sc.to_local(*p) for p in can_pts]
    sc.mesh.add_quad_auto_uv(lc[0], lc[1], lc[2], lc[3], accent_mat, force_up=True, uv_scale=1.0)
    _emit_quad_out_hint(sc, [pt2(uc2 - 3.9, 3.4, can_y), pt2(uc2 + 3.9, 3.4, can_y),
                             pt2(uc2 + 3.9, 3.4, can_y + 0.36), pt2(uc2 - 3.9, 3.4, can_y + 0.36)],
                        accent_mat, (nx2, nz2))
    _emit_quad_out_hint(sc, [pt2(uc2 - 3.9, 0.0, can_y), pt2(uc2 - 3.9, 3.4, can_y),
                             pt2(uc2 - 3.9, 3.4, can_y + 0.36), pt2(uc2 - 3.9, 0.0, can_y + 0.36)],
                        accent_mat, (-ux2, -uz2))
    _emit_quad_out_hint(sc, [pt2(uc2 + 3.9, 0.0, can_y), pt2(uc2 + 3.9, 3.4, can_y),
                             pt2(uc2 + 3.9, 3.4, can_y + 0.36), pt2(uc2 + 3.9, 0.0, can_y + 0.36)],
                        accent_mat, (ux2, uz2))
    for cu in (uc2 - 3.2, uc2 + 3.2):
        pc = pt2(cu, 3.0, 0.0)
        gyc = sc.ground_y(pc[0], pc[2])
        lx, ly, lz = sc.to_local(pc[0], gyc - 0.3, pc[2])
        sc.mesh.add_cylinder_world(lx, ly, lz, lz + (can_y - (gyc - 0.3)), 0.13, "plinth_dark_de", segs=8, cap_top=True)

    # Entrance signage: "GEMEINDEZENTRUM" fascia above canopy (correct reading direction)
    sign_mat = sc.mat_bank.make_shop_sign_tex("GEMEINDEZENTRUM", bg_rgb=(24, 62, 112), fg_rgb=(245, 247, 250))
    sy0, sy1 = ent_y1 + 0.40, ent_y1 + 1.20
    _emit_sign_text(sc, pt2(uc2 - 3.0, 0.18, sy0), pt2(uc2 + 3.0, 0.18, sy0),
                    pt2(uc2 + 3.0, 0.18, sy1), pt2(uc2 - 3.0, 0.18, sy1), sign_mat, (nx2, nz2), u0_at_B=True)

    # --- Rooftop HVAC units, skylights and tilted solar array on upper block roof ---
    roof_y = up_cap_y + 0.04
    u_inner = _shrink_toward(ufp, 0.84)
    hv_locs = [(-10, 6), (14, -8), (2, -16)]
    for (du, dv) in hv_locs:
        hx = ctr[0] + ux1 * du + nx1 * dv
        hz = ctr[1] + uz1 * du + nz1 * dv
        if not _pt_in_poly((hx, hz), u_inner):
            continue
        _add_world_box(sc, hx - 1.5, hx + 1.5, roof_y, roof_y + 1.25, hz - 1.1, hz + 1.1, "GalvSteelDE", uv_scale=1.0)
        lq = [sc.to_local(hx - 0.55, roof_y + 1.27, hz - 0.45), sc.to_local(hx + 0.55, roof_y + 1.27, hz - 0.45),
              sc.to_local(hx + 0.55, roof_y + 1.27, hz + 0.45), sc.to_local(hx - 0.55, roof_y + 1.27, hz + 0.45)]
        sc.mesh.add_quad_auto_uv(lq[0], lq[1], lq[2], lq[3], "plinth_dark_de", force_up=True, uv_scale=1.0)
    # Tilted photovoltaic array: 3 rows x 4 cols aligned along edge1 u direction (facing SE)
    u_cent_r = -30.0
    pan_w, pan_d, tilt_h = 3.1, 1.75, 0.62
    for row in range(3):
        v_off = -8.0 + row * 3.0
        # support plinth strip under row
        p_cx = ctr[0] + ux1 * (u_cent_r + 1.5 * 3.55) + nx1 * v_off
        p_cz = ctr[1] + uz1 * (u_cent_r + 1.5 * 3.55) + nz1 * v_off
        row_ok = True
        for col in range(4):
            uc_s = u_cent_r + col * 3.55
            ccx = ctr[0] + ux1 * uc_s + nx1 * v_off
            ccz = ctr[1] + uz1 * uc_s + nz1 * v_off
            if not _pt_in_poly((ccx, ccz), _shrink_toward(ufp, 0.88)):
                row_ok = False
                break
        if not row_ok:
            continue
        # single dark support rail box strip under this row (profile along u)
        rail_a = (ctr[0] + ux1 * (u_cent_r - 1.5) + nx1 * v_off, ctr[1] + uz1 * (u_cent_r - 1.5) + nz1 * v_off)
        rail_b = (ctr[0] + ux1 * (u_cent_r + 4 * 3.55 - 1.5) + nx1 * v_off, ctr[1] + uz1 * (u_cent_r + 4 * 3.55 - 1.5) + nz1 * v_off)
        _emit_oriented_box_span(sc, rail_a, rail_b, roof_y, roof_y + 0.22, 0.55, "plinth_dark_de")
        for col in range(4):
            uc_s = u_cent_r + col * 3.55
            def pp(du, dv, yy):
                return (ctr[0] + ux1 * (uc_s + du) + nx1 * (v_off + dv), yy,
                        ctr[1] + uz1 * (uc_s + du) + nz1 * (v_off + dv))
            # tilted panel: lower edge toward +n1 (SE), higher edge toward -n1
            q = [pp(-pan_w / 2, pan_d / 2, roof_y + 0.24), pp(pan_w / 2, pan_d / 2, roof_y + 0.24),
                 pp(pan_w / 2, -pan_d / 2, roof_y + 0.24 + tilt_h), pp(-pan_w / 2, -pan_d / 2, roof_y + 0.24 + tilt_h)]
            lq = [sc.to_local(*p) for p in q]
            # ensure upward facing
            e1 = (lq[1][0] - lq[0][0], lq[1][1] - lq[0][1], lq[1][2] - lq[0][2])
            e2 = (lq[3][0] - lq[0][0], lq[3][1] - lq[0][1], lq[3][2] - lq[0][2])
            if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
                lq = [lq[1], lq[0], lq[3], lq[2]]
            idxs = [sc.mesh.add_vert(*p) for p in lq]
            sc.mesh.add_face(idxs, "SpandrelPanelDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)

    # --- Cycle 6: crisp parapet coping caps (metal overhanging cap with drip lip) ---
    # Upper block roof edge coping + podium outer rim coping (galvanized/white-grey profile all around).
    def _cop_quad_poly(poly_pts, y0, y1, over_out, mat="GalvSteelDE", lip=0.11):
        n_p = len(poly_pts)
        for i in range(n_p):
            a, b = poly_pts[i], poly_pts[(i + 1) % n_p]
            dx, dz = b[0] - a[0], b[1] - a[1]
            L_e = math.hypot(dx, dz) or 1.0
            ux_e, uz_e = dx / L_e, dz / L_e
            nx_e, nz_e = -uz_e, ux_e  # physical CCW outward
            ao = (a[0] + nx_e * over_out - ux_e * 0.015, a[1] + nz_e * over_out - uz_e * 0.015)
            bo = (b[0] + nx_e * over_out + ux_e * 0.015, b[1] + nz_e * over_out + uz_e * 0.015)
            ai = (a[0] + nx_e * lip, a[1] + nz_e * lip)
            bi = (b[0] + nx_e * lip, b[1] + nz_e * lip)
            # outer vertical fascia of coping
            _emit_quad_out_hint(sc, [(ao[0], y0, ao[1]), (bo[0], y0, bo[1]),
                                     (bo[0], y1, bo[1]), (ao[0], y1, ao[1])], mat, (nx_e, nz_e))
            # underside soffit lip (faces down; skip for tri budget) -> top cap strip
            sc.mesh.add_quad_auto_uv(sc.to_local(ao[0], y1, ao[1]), sc.to_local(bo[0], y1, bo[1]),
                                     sc.to_local(bi[0], y1, bi[1]), sc.to_local(ai[0], y1, ai[1]),
                                     mat, force_up=True, uv_scale=1.0)
    _cop_quad_poly(ufp, up_cap_y - 0.015, up_cap_y + 0.095, 0.115)
    _cop_quad_poly(fp, pod_cap_y - 0.015, pod_cap_y + 0.10, 0.115)

    # --- Cycle 6: raised roof monitoring skylight/monitor strips on the upper-block roof field ---
    # 4 crisp raised curb skylights with SpandrelPanelDE (non-emissive) glazing + GalvSteel frames in free roof zones
    _sk_specs = [
        (-6.0, 10.4, 6.4, 1.45, 0.34),   # A: front strip east of tower
        (8.4, 10.4, 6.4, 1.45, 0.34),    # B: front strip center-right
        (-40.5, 6.2, 6.2, 1.45, 0.32),   # D: west wing front
        (27.2, -14.2, 6.0, 1.45, 0.34),  # G: SE wing side
    ]
    _sk_inner = _shrink_toward(ufp, 0.855)
    for (su_c, sv_c, slen, swid, sh) in _sk_specs:
        # verify all 4 corners + center inside shrunk upper roof and clear of tower/PV/HVAC
        _q_ok = True
        _pts_xz = []
        for (du_k, dv_k) in ((-slen / 2, -swid / 2), (slen / 2, -swid / 2), (slen / 2, swid / 2), (-slen / 2, swid / 2), (0.0, 0.0)):
            _wx = ctr[0] + ux1 * (su_c + du_k) + nx1 * (sv_c + dv_k)
            _wz = ctr[1] + uz1 * (su_c + du_k) + nz1 * (sv_c + dv_k)
            _pts_xz.append((_wx, _wz))
            if not _pt_in_poly((_wx, _wz), _sk_inner):
                _q_ok = False
        if not _q_ok:
            continue
        # avoid tower/PV/HVAC boxes
        if abs(su_c + 4.0) < 4.5 + slen * 0.5 + 0.3 and abs(sv_c - 3.0) < 5.5 + swid * 0.5 + 0.3:
            continue
        if -33.5 - slen * 0.5 < su_c < -15.0 + slen * 0.5 and -10.5 - swid * 0.5 < sv_c < 0.3 + swid * 0.5:
            continue
        if any(abs(su_c - hu) < 1.5 + slen * 0.5 + 0.4 and abs(sv_c - hv) < 1.1 + swid * 0.5 + 0.4 for (hu, hv) in hv_locs):
            continue
        # oriented raised curb: outer dark frame box (low, 0.30..0.34 tall) + sloping glass top
        _y_c0 = roof_y - 0.01
        _y_c1 = roof_y + sh
        c_pts_c = [_pts_xz[0], _pts_xz[1], _pts_xz[2], _pts_xz[3]]
        c_ccw_s = _ensure_ccw(c_pts_c)
        # curb walls (4 sides)
        for ii in range(4):
            _emit_wall_quad(sc, c_ccw_s[ii], c_ccw_s[(ii + 1) % 4], _y_c0, _y_c1, "GalvSteelDE", u_scale=1.0, v_scale=1.0)
        # chamfered top frame border (Galv) around inset glazing
        _in_u = slen * 0.5 - 0.16
        _in_v = swid * 0.5 - 0.14

        def _gP(du, dv, yy):
            return (ctr[0] + ux1 * (su_c + du) + nx1 * (sv_c + dv), yy,
                    ctr[1] + uz1 * (su_c + du) + nz1 * (sv_c + dv))
        # frame top ring (north & south strips + east/west strips)
        for (a_u, b_u, a_v, b_v) in ((-slen / 2, slen / 2, -swid / 2, -_in_v), (-slen / 2, slen / 2, _in_v, swid / 2),
                                     (-slen / 2, -_in_u, -_in_v, _in_v), (_in_u, slen / 2, -_in_v, _in_v)):
            q = [_gP(a_u, a_v, _y_c1), _gP(b_u, a_v, _y_c1), _gP(b_u, b_v, _y_c1), _gP(a_u, b_v, _y_c1)]
            lq = [sc.to_local(*p) for p in q]
            e1 = (lq[1][0] - lq[0][0], lq[1][1] - lq[0][1])
            e2 = (lq[3][0] - lq[0][0], lq[3][1] - lq[0][1])
            if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
                lq = [lq[1], lq[0], lq[3], lq[2]]
            _i2 = [sc.mesh.add_vert(*p) for p in lq]
            sc.mesh.add_face(_i2, "GalvSteelDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        # dark glass/panel monitor top (SpandrelPanelDE non-emissive) slightly domed centre
        _gtl = [_gP(-_in_u, -_in_v, _y_c1 - 0.03), _gP(_in_u, -_in_v, _y_c1 - 0.03),
                _gP(_in_u, _in_v, _y_c1 - 0.03), _gP(-_in_u, _in_v, _y_c1 - 0.03)]
        _lgt = [sc.to_local(*p) for p in _gtl]
        _e1 = (_lgt[1][0] - _lgt[0][0], _lgt[1][1] - _lgt[0][1])
        _e2 = (_lgt[3][0] - _lgt[0][0], _lgt[3][1] - _lgt[0][1])
        if _e1[0] * _e2[1] - _e1[1] * _e2[0] < 0.0:
            _lgt = [_lgt[1], _lgt[0], _lgt[3], _lgt[2]]
        _ig = [sc.mesh.add_vert(*p) for p in _lgt]
        sc.mesh.add_face(_ig, "SpandrelPanelDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        # central glazing mullion strip across monitor (Galv)
        _mq = [_gP(-0.055, -_in_v, _y_c1 + 0.008), _gP(0.055, -_in_v, _y_c1 + 0.008),
               _gP(0.055, _in_v, _y_c1 + 0.008), _gP(-0.055, _in_v, _y_c1 + 0.008)]
        _lmq = [sc.to_local(*p) for p in _mq]
        _em1 = (_lmq[1][0] - _lmq[0][0], _lmq[1][1] - _lmq[0][1])
        _em2 = (_lmq[3][0] - _lmq[0][0], _lmq[3][1] - _lmq[0][1])
        if _em1[0] * _em2[1] - _em1[1] * _em2[0] < 0.0:
            _lmq = [_lmq[1], _lmq[0], _lmq[3], _lmq[2]]
        _im = [sc.mesh.add_vert(*p) for p in _lmq]
        sc.mesh.add_face(_im, "GalvSteelDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)

    # small roof access hatch + vent cowls (grounded to roof_y)
    for (hu, hv) in ((-24.0, 11.6), (16.0, 11.0)):
        _hx = ctr[0] + ux1 * hu + nx1 * hv
        _hz = ctr[1] + uz1 * hu + nz1 * hv
        if _pt_in_poly((_hx, _hz), _shrink_toward(ufp, 0.86)):
            _add_world_box(sc, _hx - 0.55, _hx + 0.55, roof_y, roof_y + 0.42, _hz - 0.45, _hz + 0.45, "GalvSteelDE", uv_scale=1.0)
            _add_world_box(sc, _hx - 0.44, _hx + 0.44, roof_y + 0.42, roof_y + 0.48, _hz - 0.34, _hz + 0.34, "plinth_dark_de", uv_scale=1.0)

    # --- Civic Plaza in front of edge2 ---
    def P2(u, d):
        return (p02[0] + ux2 * u + nx2 * d, p02[1] + uz2 * u + nz2 * d)
    # Expanded granite plaza (cells over FSB asphalt are automatically skipped by _emit_paved_poly)
    for poly_uv in (
        ((3.5, 1.0), (27.5, 1.0), (27.5, 6.4), (3.5, 6.4)),
        ((4.5, 5.4), (17.5, 5.4), (17.5, 8.6), (4.5, 8.6)),
        ((27.0, 1.0), (38.0, 1.0), (38.0, 5.0), (27.0, 5.0)),
    ):
        _emit_paved_poly(sc, [P2(uu, dd) for (uu, dd) in poly_uv], "granite_de", lift=0.03)
    # Decorative contrasting paving bands across the plaza (TerracePaveDE strips, flush lift 0.032)
    for uu in (9.0, 15.0, 21.0):
        band = [P2(uu - 0.45, 1.4), P2(uu + 0.45, 1.4), P2(uu + 0.45, 5.9), P2(uu - 0.45, 5.9)]
        if not any(sc.is_asphalt(p[0], p[1]) for p in band):
            gys_b = [sc.ground_y(p[0], p[1]) for p in band]
            if max(gys_b) - min(gys_b) <= 0.14:
                yb = max(gys_b) + 0.033
                pts_b = [(p[0], yb, p[1]) for p in band]
                sc.mesh.add_quad_auto_uv(sc.to_local(*pts_b[0]), sc.to_local(*pts_b[1]),
                                         sc.to_local(*pts_b[2]), sc.to_local(*pts_b[3]),
                                         "TerracePaveDE", force_up=True, uv_scale=0.5)
    # Flagpoles (3) near entrance (Cycle 5: third mast at west plaza corner)
    for fu, fd in ((8.0, 4.5), (11.0, 4.5), (2.6, 2.2)):
        fx, fz = P2(fu, fd)
        if not sc.is_asphalt(fx, fz):
            fgy = sc.ground_y(fx, fz)
            lx, ly, lz = sc.to_local(fx, fgy - 0.3, fz)
            sc.mesh.add_cylinder_world(lx, ly, lz, lz + 8.1, 0.075, "GalvSteelDE", segs=8, cap_top=True)
            _add_world_box(sc, fx - 0.55, fx + 0.55, fgy + 6.5, fgy + 7.5, fz - 0.025, fz + 0.025, "BlueAccentDE", uv_scale=1.0)
    # Benches along edge2
    for bu, bd in ((16.0, 5.6), (20.0, 5.6), (5.2, 6.2)):
        bx, bz = P2(bu, bd)
        _safe_prop(sc, furniture_de.add_german_park_bench, bx, bz, bounds_e(), radius_check=1.3,
                   yaw=110.0, length=1.9)
    # Planters
    for pu, pd in ((13.5, 6.2), (22.5, 2.2)):
        px, pz = P2(pu, pd)
        _safe_prop(sc, furniture_de.add_hex_concrete_planter, px, pz, bounds_e(), radius_check=1.1,
                   yaw=0.0, with_shrub=True, seed=int(pu * 3 + pd))
    # Cycle 5: civic community notice board + two raised granite flowerbeds with blossom clumps
    # (validated clear rectangles on the granite plaza, zero asphalt cells).
    yaw_e2 = math.atan2(uz2, ux2)
    nb_x, nb_z = P2(6.2, 3.2)
    _emit_civic_notice_board(sc, nb_x, nb_z, yaw_e2)
    for (fbu, fbd, flen, fwid, fseed) in ((12.3, 2.9, 2.8, 1.2, 31), (9.4, 7.4, 2.4, 1.1, 37)):
        fbx, fbz = P2(fbu, fbd)
        clumps = _emit_flowerbed(sc, fbx, fbz, flen, fwid, yaw_e2)
        for ci, (fx, fz, col) in enumerate(clumps):
            if not sc.is_asphalt(fx, fz):
                _emit_flower_clump(sc, fx, fz, col, fseed + ci)
    # Low concrete seat walls with warm timber seat slabs (3 m long, 0.46 m high) framing plaza edge
    # yaw along building edge2 direction
    for (s_u, s_d, s_len) in ((12.2, 6.05, 3.2), (25.8, 4.9, 3.0), (6.8, 8.05, 2.8)):
        sx_c, sz_c = P2(s_u, s_d)
        # sample corners to keep off asphalt & valid ground
        rad_c = yaw_e2
        ca_c, sa_c = math.cos(rad_c), math.sin(rad_c)
        c_pts = [(sx_c + du * ca_c - dv * sa_c, sz_c + du * sa_c + dv * ca_c)
                 for (du, dv) in ((-s_len / 2, -0.30), (s_len / 2, -0.30), (s_len / 2, 0.30), (-s_len / 2, 0.30))]
        if any(sc.is_asphalt(qx, qz) or not (10600.0 < qx < 10979.0) for qx, qz in c_pts):
            continue
        gy_sw = [sc.ground_y(qx, qz) for qx, qz in c_pts]
        if max(gy_sw) - min(gy_sw) > 0.22:
            continue
        y_sw = max(gy_sw)
        # concrete plinth wall with buried skirt
        _emit_oriented_prism(sc, sx_c, sz_c, s_len, 0.56, rad_c, y_sw + 0.02, y_sw + 0.44, "concrete_conc", cap_top=True, skirt=0.45)
        # warm timber seat slab overhang
        _emit_oriented_prism(sc, sx_c, sz_c, s_len + 0.10, 0.66, rad_c, y_sw + 0.44, y_sw + 0.50, "FurnDE_Timber", cap_top=True)
    # Bollards along entrance line
    for bu in (6.0, 12.0, 18.0, 24.0):
        bx, bz = P2(bu, 1.4)
        _safe_prop(sc, furniture_de.add_stvo_bollard, bx, bz, bounds_e(), radius_check=0.7, yaw=0.0, style="drop_post")

    # --- Plaza trees (native mixed species) & arched bicycle racks ---
    if placed_trees is not None:
        for (tu, td, sp, scv) in ((3.6, 4.1, "oak", 0.82), (26.4, 3.8, "linden", 0.80), (14.2, 3.2, "birch", 0.78)):
            tx, tz = P2(tu, td)
            _safe_tree(sc, tx, tz, bounds_e(), placed_trees, species=sp, scale=scv,
                       yaw=(int(tu * 37) % 360), min_sep=6.6)
    # Arched galvanized bicycle racks (5 true semicircular hoops) along plaza near edge2 u=17..22, d=4.5
    # Each hoop spans along u direction; arc is in the vertical plane perpendicular to u (curved toward plaza d direction)
    hoop_r = 0.36
    leg_h = 0.78
    n_arc = 6
    for k in range(4):
        uu = 17.5 + k * 1.05
        dd = 4.55
        cxr, czr = P2(uu, dd)
        if sc.is_asphalt(cxr, czr):
            continue
        gy_r = sc.ground_y(cxr, czr)
        # two vertical legs at +/- hoop_r along the hoop plane direction (here along n2 outward from wall)
        # Place hoops in planes parallel to facade normal (n2) so bikes park perpendicular to facade
        pts_arc = []
        for i in range(n_arc + 1):
            ang = math.pi * i / float(n_arc)  # 0..pi
            off_d = -math.cos(ang) * hoop_r
            yy = gy_r + leg_h + math.sin(ang) * hoop_r
            pts_arc.append((cxr + nx2 * off_d, yy, czr + nz2 * off_d))
        # legs down to buried ground
        for off_d in (-hoop_r, hoop_r):
            px = cxr + nx2 * off_d
            pz = czr + nz2 * off_d
            _emit_bar_3d(sc, (px, gy_r - 0.30, pz), (px, gy_r + leg_h, pz), 0.056, "GalvSteelDE")
        # semicircular top arch segments
        for i in range(n_arc):
            _emit_bar_3d(sc, pts_arc[i], pts_arc[i + 1], 0.056, "GalvSteelDE")
    # Small galvanized bicycle-shelter canopy (3.6m x 2.2m) behind racks at u=19.2, d=4.55 (single pitched roof + 4 posts)
    sh_u, sh_d = 19.2, 4.55
    sh_cx, sh_cz = P2(sh_u, sh_d)
    if not sc.is_asphalt(sh_cx, sh_cz):
        gy_sh = sc.ground_y(sh_cx, sh_cz)
        sh_len, sh_wid = 4.6, 2.15
        for su in (-sh_len / 2 + 0.15, sh_len / 2 - 0.15):
            for sd in (-sh_wid / 2 + 0.15, sh_wid / 2 - 0.15):
                ppx = sh_cx + ux2 * su + nx2 * sd
                ppz = sh_cz + uz2 * su + nz2 * sd
                _emit_bar_3d(sc, (ppx, gy_sh - 0.30, ppz), (ppx, gy_sh + 2.28, ppz), 0.075, "GalvSteelDE")
        # sloped glass/panel shelter roof (mono-pitch rising toward building, slight tilt)
        r_pts = [
            (sh_cx - ux2 * sh_len / 2 - nx2 * sh_wid / 2, gy_sh + 2.42, sh_cz - uz2 * sh_len / 2 - nz2 * sh_wid / 2),
            (sh_cx + ux2 * sh_len / 2 - nx2 * sh_wid / 2, gy_sh + 2.42, sh_cz + uz2 * sh_len / 2 - nz2 * sh_wid / 2),
            (sh_cx + ux2 * sh_len / 2 + nx2 * sh_wid / 2, gy_sh + 2.18, sh_cz + uz2 * sh_len / 2 + nz2 * sh_wid / 2),
            (sh_cx - ux2 * sh_len / 2 + nx2 * sh_wid / 2, gy_sh + 2.18, sh_cz - uz2 * sh_len / 2 + nz2 * sh_wid / 2),
        ]
        lr = [sc.to_local(*p) for p in r_pts]
        e1 = (lr[1][0] - lr[0][0], lr[1][1] - lr[0][1], lr[1][2] - lr[0][2])
        e2 = (lr[3][0] - lr[0][0], lr[3][1] - lr[0][1], lr[3][2] - lr[0][2])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            lr = [lr[1], lr[0], lr[3], lr[2]]
        idxs_s = [sc.mesh.add_vert(*p) for p in lr]
        sc.mesh.add_face(idxs_s, "SpandrelPanelDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        # frame fascia trim along front edge
        _emit_bar_3d(sc, r_pts[3], r_pts[2], 0.09, "GalvSteelDE")
        _emit_bar_3d(sc, r_pts[0], r_pts[1], 0.09, "GalvSteelDE")

    # Cycle 6: civic plaza polish - galvanized low vehicle/pedestrian barrier hoops (3) + a third planted
    # flowerbed strip + second notice board at the east plaza end (all verified asphalt-free before placing)
    for (bu6, bd6) in ((11.8, 8.4), (15.6, 8.4), (30.5, 3.0)):
        bx6, bz6 = P2(bu6, bd6)
        if sc.is_asphalt(bx6, bz6):
            continue
        gy6 = sc.ground_y(bx6, bz6)
        # low U-shaped galvanized barrier hoop (0.95m tall, 1.1m span along facade u direction)
        for s_h in (-0.55, 0.55):
            px6 = bx6 + ux2 * s_h
            pz6 = bz6 + uz2 * s_h
            if sc.is_asphalt(px6, pz6):
                continue
            _emit_bar_3d(sc, (px6, gy6 - 0.28, pz6), (px6, gy6 + 0.92, pz6), 0.055, "GalvSteelDE")
        if not any(sc.is_asphalt(bx6 + ux2 * s_h, bz6 + uz2 * s_h) for s_h in (-0.55, 0.0, 0.55)):
            _emit_bar_3d(sc, (bx6 - ux2 * 0.55, gy6 + 0.92, bz6 - uz2 * 0.55),
                         (bx6 + ux2 * 0.55, gy6 + 0.92, bz6 + uz2 * 0.55), 0.055, "GalvSteelDE")
    # third small raised flowerbed on the west plaza pocket near notice board
    _fb3x, _fb3z = P2(3.2, 6.8)
    if not sc.is_asphalt(_fb3x, _fb3z):
        clumps3 = _emit_flowerbed(sc, _fb3x, _fb3z, 1.9, 1.0, yaw_e2)
        for ci, (fx, fz, col) in enumerate(clumps3):
            if not sc.is_asphalt(fx, fz):
                _emit_flower_clump(sc, fx, fz, col, 43 + ci)
    # second civic notice board at the east plaza end (u=34.0, d=3.1 on granite paving)
    _nb2x, _nb2z = P2(34.0, 3.1)
    if not sc.is_asphalt(_nb2x, _nb2z):
        _emit_civic_notice_board(sc, _nb2x, _nb2z, yaw_e2)

    # Collision + mask
    _reg_collision_safe(sc, f"{block_id}_gemeindezentrum", "building", fp, gmin_all, 17.45)
    xs = [p[0] for p in fp]; zs = [p[1] for p in fp]
    return True


def _pt_in_poly(pt, poly):
    x, z = pt
    inside = False
    n = len(poly)
    for i in range(n):
        x0, z0 = poly[i]
        x1, z1 = poly[(i + 1) % n]
        if ((z0 > z) != (z1 > z)) and (x < (x1 - x0) * (z - z0) / (z1 - z0 + 1e-12) + x0):
            inside = not inside
    return inside


def bounds_e():
    return (10600.0, 10980.0, -7150.0, -6700.0)


# ---------------------------------------------------------------------------
# Hero: Feuerwehr Niestetal (1,348 m2, 8.54 m)
# ---------------------------------------------------------------------------

def _build_feuerwehr(sc, block_id):
    fp = _ensure_ccw(FW_FP)
    n = len(fp)
    gys = []
    for i in range(n):
        emx, emn = _edge_max_ground(sc, fp[i], fp[(i + 1) % n], step=1.5)
        gys.append(emx)
    gmax_all = max(gys)
    gmin_all = min(gys)
    base_top = gmax_all + 0.16
    # 2 wings + hose tower:
    #  L-shaped/stepped footprint: polygon is 36.8m x 49.4m rotated -45deg with notch:
    #   local coords: u along NE (SE facade edge5/edge4 direction), v along SE
    #   actual polygon points in u,v: (36.8,0),(19,0),(19,35.6),(0,35.6),(0.1,49.4),(36.8,49.4)
    #   => big SE apparatus wing (full u 0..36.8, v 35.6..49.4) + NE wing (u 0..19, v 0..35.6)
    #   wait earlier print: point0 (36.8,0), 1(19,0), 2(19,35.6), 3(0,35.6), 4(0.1,49.4), 5(36.8,49.4)
    #   So v=0 at NE end (edge4 front facing NE street), v=49.4 at SW (edge0 rear); u=0 at NW (edge1/edge2/edge3),
    #   u=36.8 at SE (edge5 long facade).
    #   SE wing = u 0..36.8, v 35.6..49.4? No: points 3,4,5,2: (0,35.6),(0.1,49.4),(36.8,49.4),(19,35.6)
    #   => lower-right block u 0..36.8, v 35.6..49.4 is 36.8 x 13.8 = 508 m2
    #   => upper-left block u 0..19, v 0..35.6 is 19 x 35.6 = 676 m2 (NE apparatus hall)
    # We build the exact 6-pt polygon shell with 2 distinct wing heights & materials:
    #   SE wing (edge5/edge0/edge1 part): light-grey plaster apparatus hall eave ~7.2m
    #   NE wing (edge2/edge3/edge4): red brick / red plaster civic fire station wing eave ~8.2m, hose tower to 17m
    # Build full polygon walls at base eave 6.9m (light grey) for full shell, then add red brick upper
    # cladding band on NE faces (edges 2,3,4) and a taller tower.

    wall_grey = "plaster_grey_de"
    wall_red = "brick_red_de" if False else "RedBrickDE" if False else "brick_red_de"
    wall_white = "plaster_cream_de"
    accent = "RedAccentDE"
    wall_bot = gmin_all - 2.0
    plinth_top = base_top + 0.85
    eave_y = base_top + 6.95   # total 8.54 m with parapet/HVAC/tower

    # Decide which edges are part of NE wing vs SE wing using local coords
    s = 1.0 / math.sqrt(2.0)
    # basis NE=(s,-s) u, SE=(s,s) v relative to min corner
    min_u = min((p[0] - p[1]) * s for p in fp)
    min_v = min((p[0] + p[1]) * s for p in fp)

    def local_uv(p):
        return (p[0] - p[1]) * s - min_u, (p[0] + p[1]) * s - min_v

    for i in range(n):
        a, b = fp[i], fp[(i + 1) % n]
        ux, uz, nx, nz, L = _edge_normal(a, b)
        emx = gys[i]
        # determine wing by edge midpoint local coords
        mu, mv = local_uv(((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5))
        # SE wing: v >= 35.6 (edges 2,3,4); NE/east wing + bay facade: v < 30 (edges 0,1,5)
        is_se_wing = mv > 30.0
        wing_eave = eave_y - 0.75 if is_se_wing else eave_y
        if is_se_wing:
            _emit_wall_quad(sc, a, b, wall_bot, emx + 0.10, "plinth_dark_de", u_scale=0.5, v_scale=0.5)
            _emit_wall_quad(sc, a, b, emx + 0.10, wing_eave, wall_grey, u_scale=0.5, v_scale=0.5)
            _emit_wall_quad(sc, a, b, wing_eave - 0.55, wing_eave, accent, u_scale=0.5, v_scale=0.5)
        else:
            # NE wing: light plinth + red brick body + white eave band
            _emit_wall_quad(sc, a, b, wall_bot, emx + 0.10, "plinth_dark_de", u_scale=0.5, v_scale=0.5)
            _emit_wall_quad(sc, a, b, emx + 0.10, base_top + 0.85, wall_grey, u_scale=0.5, v_scale=0.5)
            _emit_wall_quad(sc, a, b, base_top + 0.85, wing_eave - 0.55, wall_red, u_scale=0.5, v_scale=0.5)
            _emit_wall_quad(sc, a, b, wing_eave - 0.55, wing_eave, wall_white, u_scale=0.5, v_scale=0.5)

    # Flat roof caps at two heights: simpler to use one inner roof plate at wing_eave values.
    # Build roof slab pieces as polygon split by v=35.6 threshold:
    # Easier: cap full polygon at eave_y - 0.75 (SE wing height) then build NE wing roof cap at eave_y.
    # Since NE wing walls extend to eave_y, compute NE sub-polygon from exact local rect u 0..19, v 0..35.6
    def uv_to_world(u, v):
        # inverse: u_abs = u_min+u = (x-z)*s, v_abs = v_min+v = (x+z)*s
        # => x = (u_abs + v_abs) * s,  z = (v_abs - u_abs) * s   (since 1/(2*s) == s for s = 1/sqrt2)
        # Cycle 7 fix: previously omitted the * s scaling factor, placing both flat roof slabs
        # and red parapet caps ~5 km outside the sector (roofs were missing).
        uu = min_u + u
        vv = min_v + v
        return ((uu + vv) * s, (vv - uu) * s)

    # Exact wing roof rects from the L-shaped footprint (CCW local uv):
    #   east/NE high wing: u 19..36.8, v 0..49.4 (red-brick apparatus bays + glazed bay)
    #   SW low wing:       u 0..19,   v 35.6..49.4 (light-grey wing; hose tower sits at u~17.2, v~41.9)
    ne_fp = _ensure_ccw([uv_to_world(19.0, 0.0), uv_to_world(36.8, 0.0), uv_to_world(36.8, 49.4), uv_to_world(19.0, 49.4)])
    se_fp = _ensure_ccw([uv_to_world(0.0, 35.6), uv_to_world(19.0, 35.6), uv_to_world(19.0, 49.4), uv_to_world(0.0, 49.4)])
    roof_se_top = eave_y - 0.75 + 0.25
    roof_ne_top = eave_y + 0.25
    # roof caps (slate PBR) + flat-roof flashings
    _emit_horizontal_quad(sc, se_fp, roof_se_top, "roof_slate_de", upward=True)
    _emit_horizontal_quad(sc, ne_fp, roof_ne_top, "roof_slate_de", upward=True)
    # red parapet caps around both wing roofs (outer fascia + pale galvanized coping strip)
    for poly, yy in ((ne_fp, eave_y), (se_fp, eave_y - 0.75)):
        for i in range(4):
            aa, bb = poly[i], poly[(i + 1) % 4]
            dx_e, dz_e = bb[0] - aa[0], bb[1] - aa[1]
            L_e = math.hypot(dx_e, dz_e) or 1.0
            ex_e, ez_e = dx_e / L_e, dz_e / L_e
            nx_e, nz_e = -dz_e / L_e, dx_e / L_e
            # outer red band 0.25m tall
            _emit_wall_quad(sc, aa, bb, yy, yy + 0.25, accent, u_scale=0.5, v_scale=0.5)
            # pale coping cap strip on top of the red band (0.24m inward from edge)
            a_in = (aa[0] + nx_e * 0.24 + ex_e * 0.02, aa[1] + nz_e * 0.24 + ez_e * 0.02)
            b_in = (bb[0] + nx_e * 0.24 - ex_e * 0.02, bb[1] + nz_e * 0.24 - ez_e * 0.02)
            a_out = (aa[0] - nx_e * 0.03 - ex_e * 0.02, aa[1] - nz_e * 0.03 - ez_e * 0.02)
            b_out = (bb[0] - nx_e * 0.03 + ex_e * 0.02, bb[1] - nz_e * 0.03 + ez_e * 0.02)
            _emit_horizontal_quad(sc, [a_out, b_out, b_in, a_in], yy + 0.255, "GalvSteelDE", upward=True)

    # ---- Cycle 7: wing roof field detail (tilted PV rows on dark plinth rails + access hatches + vent cowls) ----
    # Each row: (u_center, v_center, n_panels, pan_w, pan_d, tilt_h, roof_top_y, face_sign)
    _fw_pv_rows = [
        # low SW wing west of hose tower (facing SE)
        (5.4, 39.4, 3, 2.45, 1.55, 0.42, roof_se_top, 1.0),
        (5.4, 42.7, 3, 2.45, 1.55, 0.42, roof_se_top, 1.0),
        (5.4, 46.0, 3, 2.45, 1.55, 0.42, roof_se_top, 1.0),
        # high east wing south half + mid rows (clear of HVAC/hatch/vent)
        (28.6, 11.5, 3, 2.45, 1.55, 0.42, roof_ne_top, 1.0),
        (28.6, 20.0, 3, 2.45, 1.55, 0.42, roof_ne_top, 1.0),
        (28.6, 42.0, 3, 2.45, 1.55, 0.42, roof_ne_top, 1.0),
        (28.6, 46.0, 3, 2.45, 1.55, 0.42, roof_ne_top, 1.0),
    ]
    for (ru_c, rv_c, n_pan, pan_w, pan_d, tilt_h, ry_base, fsign) in _fw_pv_rows:
        # rail along u direction under the row (dark plinth beam) anchored on roof slab top
        a_uv = (uv_to_world(ru_c - (n_pan - 1) * pan_w * 0.5 - pan_w * 0.5, rv_c))
        b_uv = (uv_to_world(ru_c + (n_pan - 1) * pan_w * 0.5 + pan_w * 0.5, rv_c))
        _emit_oriented_box_span(sc, a_uv, b_uv, ry_base - 0.01, ry_base + 0.14, 0.32, "plinth_dark_de")
        for pi in range(n_pan):
            uc_p = ru_c + (pi - (n_pan - 1) * 0.5) * pan_w
            # tilted panel: lower edge toward +v (SE, down-slope), higher edge toward -v
            def _pvp(du, dv, yy):
                wx, wz = uv_to_world(uc_p + du, rv_c + dv)
                return (wx, yy, wz)
            q = [_pvp(-pan_w * 0.5 + 0.06, fsign * pan_d * 0.5, ry_base + 0.16),
                 _pvp(pan_w * 0.5 - 0.06, fsign * pan_d * 0.5, ry_base + 0.16),
                 _pvp(pan_w * 0.5 - 0.06, -fsign * pan_d * 0.5, ry_base + 0.16 + tilt_h),
                 _pvp(-pan_w * 0.5 + 0.06, -fsign * pan_d * 0.5, ry_base + 0.16 + tilt_h)]
            lq = [sc.to_local(*p) for p in q]
            e1 = (lq[1][0] - lq[0][0], lq[1][1] - lq[0][1], lq[1][2] - lq[0][2])
            e2 = (lq[3][0] - lq[0][0], lq[3][1] - lq[0][1], lq[3][2] - lq[0][2])
            if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
                lq = [lq[1], lq[0], lq[3], lq[2]]
            idxs = [sc.mesh.add_vert(*p) for p in lq]
            sc.mesh.add_face(idxs, "SpandrelPanelDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
            # thin bright aluminum panel frame rail along high edge (GalvSteel) for crisp read
            qf = [_pvp(-pan_w * 0.5 + 0.04, -fsign * pan_d * 0.5 - 0.02, ry_base + 0.14 + tilt_h),
                  _pvp(pan_w * 0.5 - 0.04, -fsign * pan_d * 0.5 - 0.02, ry_base + 0.14 + tilt_h),
                  _pvp(pan_w * 0.5 - 0.04, -fsign * pan_d * 0.5 + 0.02, ry_base + 0.14 + tilt_h),
                  _pvp(-pan_w * 0.5 + 0.04, -fsign * pan_d * 0.5 + 0.02, ry_base + 0.14 + tilt_h)]
            lf = [sc.to_local(*p) for p in qf]
            e1f = (lf[1][0] - lf[0][0], lf[1][1] - lf[0][1])
            e2f = (lf[3][0] - lf[0][0], lf[3][1] - lf[0][1])
            if e1f[0] * e2f[1] - e1f[1] * e2f[0] < 0.0:
                lf = [lf[1], lf[0], lf[3], lf[2]]
            iq = [sc.mesh.add_vert(*p) for p in lf]
            sc.mesh.add_face(iq, "GalvSteelDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    # roof access hatches (GalvSteel curb + dark lid) on SW wing + east wing
    _fw_hatches = [
        (11.0, 37.2, roof_se_top, 0.0),     # SW wing, south-west of tower near rear parapet
        (21.2, 44.5, roof_ne_top, 0.0),     # east wing, south end clear of PV rows/HVAC/tower
        (24.8, 25.0, roof_ne_top, 0.0),     # east wing, central bay
    ]
    for (hu, hv, hy, _yaw) in _fw_hatches:
        hx, hz = uv_to_world(hu, hv)
        _add_world_box(sc, hx - 0.68, hx + 0.68, hy, hy + 0.24, hz - 0.56, hz + 0.56, "GalvSteelDE", uv_scale=1.0)
        _add_world_box(sc, hx - 0.56, hx + 0.56, hy + 0.24, hy + 0.31, hz - 0.44, hz + 0.44, "plinth_dark_de", uv_scale=1.0)
    # small galvanized vent cowls (2 on east wing, 1 on SW wing)
    _fw_vents = [
        (4.8, 37.5, roof_se_top), (34.2, 30.0, roof_ne_top), (21.4, 33.0, roof_ne_top),
    ]
    for (vu, vv, vy) in _fw_vents:
        vx, vz = uv_to_world(vu, vv)
        lx, ly, lz = sc.to_local(vx, vy - 0.02, vz)
        sc.mesh.add_cylinder_world(lx, ly, lz, lz + 0.62, 0.24, "GalvSteelDE", segs=8, cap_top=True)
        _add_world_box(sc, vx - 0.31, vx + 0.31, vy + 0.60, vy + 0.72, vz - 0.31, vz + 0.31, "plinth_dark_de", uv_scale=1.0)
    # slim red-brick roof chimney / flue stack on SW wing south of tower (breaks up grey roof field)
    _ch_u, _ch_v = 12.6, 46.6
    chx, chz = uv_to_world(_ch_u, _ch_v)
    _add_world_box(sc, chx - 0.42, chx + 0.42, roof_se_top - 0.05, roof_se_top + 1.45, chz - 0.42, chz + 0.42, "brick_red_de", uv_scale=1.0)
    _add_world_box(sc, chx - 0.52, chx + 0.52, roof_se_top + 1.45, roof_se_top + 1.60, chz - 0.52, chz + 0.52, "plinth_dark_de", uv_scale=1.0)

    # ---- Apparatus bay doors on SE facade (edge5: fp[5]->fp[0], L=49.4m, normal (0.71,-0.71)) ----
    # 4 large red sectional doors (4.2m wide x 4.3m tall) + 1 glazed bay
    a5, b5 = fp[5], fp[0]
    fr5 = _face_frame(a5, b5)
    L5 = fr5["L"]
    ux5, uz5, nx5, nz5 = fr5["ux"], fr5["uz"], fr5["nx"], fr5["nz"]
    p05 = fr5["p0"]
    emx5 = gys[5]
    door_y0 = max(base_top + 0.35, emx5 + 0.26)
    door_top = door_y0 + 4.35
    door_us = [6.8, 14.0, 21.2, 28.4]

    def pt5(u, d, y):
        return (p05[0] + ux5 * u + nx5 * d, y, p05[1] + uz5 * u + nz5 * d)

    door_recess = 0.035
    frame_d = 0.26
    for di, du in enumerate(door_us):
        u0, u1 = du - 2.15, du + 2.15
        # Recessed glossy red sectional steel door panel
        q = [pt5(u0, door_recess, door_y0), pt5(u1, door_recess, door_y0),
             pt5(u1, door_recess, door_top), pt5(u0, door_recess, door_top)]
        _emit_quad_out_hint(sc, q, "FireRedDoorDE", (nx5, nz5))
        # horizontal section ribs slightly proud of door panel
        for ry in (door_y0 + 1.05, door_y0 + 2.15, door_y0 + 3.25):
            qr = [pt5(u0 + 0.05, door_recess + 0.035, ry), pt5(u1 - 0.05, door_recess + 0.035, ry),
                  pt5(u1 - 0.05, door_recess + 0.035, ry + 0.09), pt5(u0 + 0.05, door_recess + 0.035, ry + 0.09)]
            _emit_quad_out_hint(sc, qr, "WhiteFrameDE", (nx5, nz5))
        # vision window strip near top of door
        qw = [pt5(du - 0.65, door_recess + 0.05, door_top - 0.85), pt5(du + 0.65, door_recess + 0.05, door_top - 0.85),
              pt5(du + 0.65, door_recess + 0.05, door_top - 0.35), pt5(du - 0.65, door_recess + 0.05, door_top - 0.35)]
        _emit_quad_out_hint(sc, qw, "THA7WindowAtlasDE", (nx5, nz5))
        # Deep 3D projecting steel bay surround: outer face + inner reveal sides + top soffit
        jw, hj = 0.20, 0.24
        uL0, uL1 = u0 - jw, u0
        uR0, uR1 = u1, u1 + jw
        for (ja, jb) in ((uL0, uL1), (uR0, uR1)):
            # outer face of jamb
            _emit_quad_out_hint(sc, [pt5(ja, frame_d, door_y0), pt5(jb, frame_d, door_y0),
                                     pt5(jb, frame_d, door_top + hj), pt5(ja, frame_d, door_top + hj)],
                                "DarkMetalFrameDE", (nx5, nz5))
            # inner reveal side facing into opening
            if jb == uL1:
                _emit_quad_out_hint(sc, [pt5(jb, frame_d, door_y0), pt5(jb, door_recess, door_y0),
                                         pt5(jb, door_recess, door_top + hj), pt5(jb, frame_d, door_top + hj)],
                                    "plinth_dark_de", (ux5, uz5))
            else:
                _emit_quad_out_hint(sc, [pt5(ja, frame_d, door_y0), pt5(ja, door_recess, door_y0),
                                         pt5(ja, door_recess, door_top + hj), pt5(ja, frame_d, door_top + hj)],
                                    "plinth_dark_de", (-ux5, -uz5))
        # header lintel: outer face + inner soffit reveal
        _emit_quad_out_hint(sc, [pt5(uL0, frame_d, door_top), pt5(uR1, frame_d, door_top),
                                 pt5(uR1, frame_d, door_top + hj), pt5(uL0, frame_d, door_top + hj)],
                            "DarkMetalFrameDE", (nx5, nz5))
        _emit_quad_out_hint(sc, [pt5(uL1, frame_d, door_top), pt5(uR0, frame_d, door_top),
                                 pt5(uR0, door_recess, door_top), pt5(uL1, door_recess, door_top)],
                            "plinth_dark_de", (0.0, 0.0) if False else (nx5 * 0.0 + 0.0, 0.0)) if False else None
        # top soffit quad (faces down; emit with downward hint approximated via vertical face normal)
        soff = [pt5(uL1, frame_d, door_top), pt5(uR0, frame_d, door_top),
                pt5(uR0, door_recess, door_top), pt5(uL1, door_recess, door_top)]
        ls = [sc.to_local(*q) for q in soff]
        idxs = [sc.mesh.add_vert(*q) for q in ls]
        sc.mesh.add_face(idxs, "plinth_dark_de", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        # Vertical black rubber dock bumpers at each jamb base (0.30w x 0.52h x 0.22d)
        for bu_c in (uL0 - 0.16, uR1 + 0.16):
            bx0, bx1 = bu_c - 0.15, bu_c + 0.15
            by0, by1 = door_y0 + 0.20, door_y0 + 0.72
            bd = 0.24
            # front face
            _emit_quad_out_hint(sc, [pt5(bx0, frame_d + bd, by0), pt5(bx1, frame_d + bd, by0),
                                     pt5(bx1, frame_d + bd, by1), pt5(bx0, frame_d + bd, by1)],
                                "BumperRubberDE", (nx5, nz5))
            # side faces
            _emit_quad_out_hint(sc, [pt5(bx0, frame_d, by0), pt5(bx0, frame_d + bd, by0),
                                     pt5(bx0, frame_d + bd, by1), pt5(bx0, frame_d, by1)],
                                "BumperRubberDE", (-ux5, -uz5))
            _emit_quad_out_hint(sc, [pt5(bx1, frame_d, by0), pt5(bx1, frame_d + bd, by0),
                                     pt5(bx1, frame_d + bd, by1), pt5(bx1, frame_d, by1)],
                                "BumperRubberDE", (ux5, uz5))
            # top face (upward)
            tq = [pt5(bx0, frame_d, by1), pt5(bx1, frame_d, by1), pt5(bx1, frame_d + bd, by1), pt5(bx0, frame_d + bd, by1)]
            lt = [sc.to_local(*q) for q in tq]
            sc.mesh.add_quad_auto_uv(lt[0], lt[1], lt[2], lt[3], "BumperRubberDE", force_up=True, uv_scale=1.0)
        # Yellow safety bollard posts flanking each bay (grounded cylinders, 0.9m tall)
        for bol_u in (uL0 - 0.55, uR1 + 0.55):
            pbol = pt5(bol_u, frame_d + 0.55, 0.0)
            if not sc.is_asphalt(pbol[0], pbol[2]):
                gyb = sc.ground_y(pbol[0], pbol[2])
                lx, ly, lz = sc.to_local(pbol[0], gyb - 0.25, pbol[2])
                sc.mesh.add_cylinder_world(lx, ly, lz, lz + 1.15, 0.075, "YellowSafetyDE", segs=6, cap_top=True)
        # Yellow painted bay outline guide lines on concrete apron in front of each door
        # (thin quads lifted <= 0.042 above local ground; skipped if any cell corner on asphalt)
        for line_u in (u0 + 0.55, du - 0.06, u1 - 0.55):
            if line_u == du - 0.06:
                continue
            u_a, u_b = line_u - 0.06, line_u + 0.06
            d_a, d_b = 1.45, 6.8
            seg_pts = [pt5(u_a, d_a, 0.0), pt5(u_b, d_a, 0.0), pt5(u_b, d_b, 0.0), pt5(u_a, d_b, 0.0)]
            ok_line = True
            for (qx, _, qz) in seg_pts:
                if sc.is_asphalt(qx, qz):
                    ok_line = False
                    break
                # also test along the segment midpoint & edges
            for dm in (2.0, 3.5, 5.0, 6.5):
                for um in (u_a, (u_a + u_b) * 0.5, u_b):
                    qx, _, qz = pt5(um, dm, 0.0)
                    if sc.is_asphalt(qx, qz):
                        ok_line = False
                        break
                if not ok_line:
                    break
            if not ok_line:
                continue
            # emit as two ground-hugging strips (split at d=4.0) so it follows slope
            for (da0, da1) in ((d_a, 4.1), (4.1, d_b)):
                qa = pt5(u_a, da0, 0.0); qb = pt5(u_b, da0, 0.0); qc = pt5(u_b, da1, 0.0); qd = pt5(u_a, da1, 0.0)
                gys_l = [sc.ground_y(q[0], q[2]) for q in (qa, qb, qc, qd)]
                if max(gys_l) - min(gys_l) > 0.06:
                    continue
                y_l = max(gys_l) + 0.041
                wpts = [(qa[0], y_l, qa[2]), (qb[0], y_l, qb[2]), (qc[0], y_l, qc[2]), (qd[0], y_l, qd[2])]
                ll = [sc.to_local(*q) for q in wpts]
                idxs = [sc.mesh.add_vert(*q) for q in ll]
                sc.mesh.add_face(idxs, "YellowSafetyDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        # yellow cross bar at outer apron edge d=6.8
        ca = pt5(u0 + 0.55, 6.8, 0.0); cb = pt5(u1 - 0.55, 6.8, 0.0)
        cd = pt5(u1 - 0.55, 6.94, 0.0); cc = pt5(u0 + 0.55, 6.94, 0.0)
        if not any(sc.is_asphalt(q[0], q[2]) for q in (ca, cb, cc, cd)):
            gys_l = [sc.ground_y(q[0], q[2]) for q in (ca, cb, cc, cd)]
            if max(gys_l) - min(gys_l) <= 0.06:
                y_l = max(gys_l) + 0.041
                wpts = [(q[0], y_l, q[2]) for q in (ca, cb, cc, cd)]
                ll = [sc.to_local(*q) for q in wpts]
                idxs = [sc.mesh.add_vert(*q) for q in ll]
                sc.mesh.add_face(idxs, "YellowSafetyDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)

    # Glazed watch / equipment bay door (5th bay) at u=36.6 on SE facade
    u_g0, u_g1 = 34.2, 38.4
    def pt5g(u, d, y):
        return (p05[0] + ux5 * u + nx5 * d, y, p05[1] + uz5 * u + nz5 * d)
    q_gg = [pt5g(u_g0 + 0.2, 0.06, door_y0 + 0.55), pt5g(u_g1 - 0.2, 0.06, door_y0 + 0.55),
            pt5g(u_g1 - 0.2, 0.06, door_top - 0.25), pt5g(u_g0 + 0.2, 0.06, door_top - 0.25)]
    _emit_quad_out_hint(sc, q_gg, "THA7WindowAtlasDE", (nx5, nz5))
    for (ja, jb) in ((u_g0 - 0.12, u_g0 + 0.12), (u_g1 - 0.12, u_g1 + 0.12)):
        _emit_quad_out_hint(sc, [pt5g(ja, 0.22, door_y0), pt5g(jb, 0.22, door_y0),
                                 pt5g(jb, 0.22, door_top + 0.15), pt5g(ja, 0.22, door_top + 0.15)],
                            "DarkMetalFrameDE", (nx5, nz5))
        # glazed bay mullions + frame
    for mu in (u_g0 + 0.2, (u_g0 + u_g1) / 2, u_g1 - 0.2):
        qm = [pt5g(mu - 0.09, 0.17, door_y0 + 0.55), pt5g(mu + 0.09, 0.17, door_y0 + 0.55),
              pt5g(mu + 0.09, 0.17, door_top - 0.25), pt5g(mu - 0.09, 0.17, door_top - 0.25)]
        _emit_quad_out_hint(sc, qm, "DarkMetalFrameDE", (nx5, nz5))
    q_gf = [pt5g(u_g0, 0.16, door_top - 0.25), pt5g(u_g1, 0.16, door_top - 0.25),
            pt5g(u_g1, 0.16, door_top + 0.15), pt5g(u_g0, 0.16, door_top + 0.15)]
    _emit_quad_out_hint(sc, q_gf, "RedAccentDE", (nx5, nz5))
    # Cycle 6: crisp sunlit bay-number plaques above all 5 apparatus bay doors + glazed bay.
    # Enlarged ~1.25 x 0.78 m red field inside a bright white projecting backing frame, mounted on a
    # pale sunlit lintel panel just below the red parapet band (fully clear above the door headers).
    for di_num, du_n in enumerate([door_us[0], door_us[1], door_us[2], door_us[3], (u_g0 + u_g1) / 2]):
        num_mat = sc.mat_bank.make_shop_sign_tex(str(di_num + 1), bg_rgb=(182, 20, 20), fg_rgb=(252, 252, 250))
        pn_w, pn_h = 1.25, 0.78
        pn_y1 = wing_eave - 0.61
        pn_y0 = pn_y1 - pn_h
        pn_u0, pn_u1 = du_n - pn_w * 0.5, du_n + pn_w * 0.5
        pn_d = 0.325 if di_num < 4 else 0.215
        # pale sunlit lintel panel (white accent) behind the plaque, spanning between jambs up to parapet underside
        lh_y0 = max(door_top + 0.03, pn_y0 - 0.095)
        lh_y1 = wing_eave - 0.552
        lh_u0, lh_u1 = du_n - pn_w * 0.5 - 0.55, du_n + pn_w * 0.5 + 0.55
        _emit_quad_out_hint(sc, [pt5(lh_u0, pn_d - 0.055, lh_y0), pt5(lh_u1, pn_d - 0.055, lh_y0),
                                 pt5(lh_u1, pn_d - 0.055, lh_y1), pt5(lh_u0, pn_d - 0.055, lh_y1)],
                            "WhiteAccentDE", (nx5, nz5))
        # projecting white backing frame slightly larger than red field (top/bottom/left/right bars)
        fw, fh = 0.105, 0.05
        fu0, fu1 = pn_u0 - fw, pn_u1 + fw
        fy0, fy1 = pn_y0 - fh, pn_y1 + fh
        fd_p = pn_d - 0.018
        for (ba, bb, ya, yb) in ((fu0, fu1, fy1 - fh, fy1), (fu0, fu1, fy0, fy0 + fh),
                                 (fu0, fu0 + fw, fy0, fy1), (fu1 - fw, fu1, fy0, fy1)):
            _emit_quad_out_hint(sc, [pt5(ba, fd_p, ya), pt5(bb, fd_p, ya), pt5(bb, fd_p, yb), pt5(ba, fd_p, yb)],
                                "WhiteAccentDE", (nx5, nz5))
        # dark steel shadow reveal behind the red sign field
        rv_e = 0.022
        _emit_quad_out_hint(sc, [pt5(pn_u0 - rv_e, pn_d - 0.010, pn_y0 - rv_e), pt5(pn_u1 + rv_e, pn_d - 0.010, pn_y0 - rv_e),
                                 pt5(pn_u1 + rv_e, pn_d - 0.010, pn_y1 + rv_e), pt5(pn_u0 - rv_e, pn_d - 0.010, pn_y1 + rv_e)],
                            "plinth_dark_de", (nx5, nz5))
        # red enamel sign face with bold white bay digit
        _emit_sign_text(sc, pt5(pn_u0, pn_d, pn_y0), pt5(pn_u1, pn_d, pn_y0),
                        pt5(pn_u1, pn_d, pn_y1), pt5(pn_u0, pn_d, pn_y1), num_mat, (nx5, nz5), u0_at_B=True)

    # ---- Cycle 7/8: reflective white/red chevron warning band + bold door numeral plates on the 4 bay doors ----
    for di, du in enumerate(door_us):
        u0, u1 = du - 2.15, du + 2.15
        # chevron warning band: 6 alternating white/yellow slanted parallelograms along door base (taller 0.34m)
        cy_b0, cy_b1 = door_y0 + 0.10, door_y0 + 0.44
        ch_n = 6
        ch_u_a, ch_u_b = u0 + 0.14, u1 - 0.14
        ch_w = (ch_u_b - ch_u_a) / float(ch_n)
        for ci in range(ch_n):
            ua_c = ch_u_a + ci * ch_w
            ub_c = ua_c + ch_w - 0.04
            sl = 0.19
            qc = [pt5(ua_c, door_recess + 0.014, cy_b0), pt5(ub_c, door_recess + 0.014, cy_b0),
                  pt5(ub_c + sl, door_recess + 0.014, cy_b1), pt5(ua_c + sl, door_recess + 0.014, cy_b1)]
            _emit_quad_out_hint(sc, qc, "WhiteFrameDE" if (ci % 2 == 0) else "YellowSafetyDE", (nx5, nz5))
        # Cycle 8: enlarged 1.05 x 0.70 m crisp white-framed red door numeral plate (with white inner ring)
        num_mat2 = sc.mat_bank.make_shop_sign_tex(str(di + 1), bg_rgb=(182, 20, 20), fg_rgb=(252, 252, 250))
        dp_w, dp_h = 1.05, 0.70
        dp_yc = door_top - 1.66
        dp_u_c = du
        fr_w, fr_h = 0.085, 0.065
        # outer white backing frame
        _emit_quad_out_hint(sc, [pt5(dp_u_c - dp_w * 0.5 - fr_w, door_recess + 0.016, dp_yc - dp_h * 0.5 - fr_h),
                                 pt5(dp_u_c + dp_w * 0.5 + fr_w, door_recess + 0.016, dp_yc - dp_h * 0.5 - fr_h),
                                 pt5(dp_u_c + dp_w * 0.5 + fr_w, door_recess + 0.016, dp_yc + dp_h * 0.5 + fr_h),
                                 pt5(dp_u_c - dp_w * 0.5 - fr_w, door_recess + 0.016, dp_yc + dp_h * 0.5 + fr_h)],
                            "WhiteAccentDE", (nx5, nz5))
        # dark shadow reveal
        _emit_quad_out_hint(sc, [pt5(dp_u_c - dp_w * 0.5 - 0.025, door_recess + 0.020, dp_yc - dp_h * 0.5 - 0.025),
                                 pt5(dp_u_c + dp_w * 0.5 + 0.025, door_recess + 0.020, dp_yc - dp_h * 0.5 - 0.025),
                                 pt5(dp_u_c + dp_w * 0.5 + 0.025, door_recess + 0.020, dp_yc + dp_h * 0.5 + 0.025),
                                 pt5(dp_u_c - dp_w * 0.5 - 0.025, door_recess + 0.020, dp_yc + dp_h * 0.5 + 0.025)],
                            "plinth_dark_de", (nx5, nz5))
        _emit_sign_text(sc, pt5(dp_u_c - dp_w * 0.5, door_recess + 0.026, dp_yc - dp_h * 0.5),
                        pt5(dp_u_c + dp_w * 0.5, door_recess + 0.026, dp_yc - dp_h * 0.5),
                        pt5(dp_u_c + dp_w * 0.5, door_recess + 0.026, dp_yc + dp_h * 0.5),
                        pt5(dp_u_c - dp_w * 0.5, door_recess + 0.026, dp_yc + dp_h * 0.5),
                        num_mat2, (nx5, nz5), u0_at_B=True)

    # Secondary red personnel door + windows on NW long back facade (edge1: fp[1]->fp[2], L=35.6m)
    a1, b1 = fp[1], fp[2]
    fr1 = _face_frame(a1, b1)
    ux1, uz1, nx1, nz1 = fr1["ux"], fr1["uz"], fr1["nx"], fr1["nz"]
    p01 = fr1["p0"]
    emx1 = gys[1]
    # Upper-floor windows row (dorm/office) on NW side
    for bi in range(5):
        uc = 4.0 + bi * 6.6
        wy0 = max(base_top + 4.2, emx1 + 3.2)
        _emit_window(sc, fr1, uc, wy0, 1.35, 1.35, "WhiteFrameDE", style="casement")
    # Ground floor small windows + rear door on NW side
    for uc in (6.0, 15.0, 24.0, 31.5):
        wy0 = max(base_top + 0.90, emx1 + 0.90)
        _emit_window(sc, fr1, uc, wy0, 1.35, 1.35, "WhiteFrameDE", style="simple")

    # Front NE entrance facade (edge4: fp[4]->fp[5], L=36.8m, normal (0.71,0.71) facing street)
    a4, b4 = fp[4], fp[5]
    fr4 = _face_frame(a4, b4)
    ux4, uz4, nx4, nz4 = fr4["ux"], fr4["uz"], fr4["nx"], fr4["nz"]
    p04 = fr4["p0"]
    emx4 = gys[4]
    L4 = fr4["L"]

    def pt4(u, d, y):
        return (p04[0] + ux4 * u + nx4 * d, y, p04[1] + uz4 * u + nz4 * d)

    # Entrance portal at u = 12 (toward SW of NE facade, near the interior corner) with canopy
    ent_u = 11.5
    ent_y0 = max(base_top + 0.15, emx4 + 0.16)
    # glazed double door
    qd = [pt4(ent_u - 1.25, 0.10, ent_y0), pt4(ent_u + 1.25, 0.10, ent_y0),
          pt4(ent_u + 1.25, 0.10, ent_y0 + 2.55), pt4(ent_u - 1.25, 0.10, ent_y0 + 2.55)]
    _emit_quad_out_hint(sc, qd, "THA7WindowAtlasDE", (nx4, nz4))
    for mu in (ent_u - 1.25, ent_u, ent_u + 1.25):
        qm = [pt4(mu - 0.07, 0.15, ent_y0), pt4(mu + 0.07, 0.15, ent_y0),
              pt4(mu + 0.07, 0.15, ent_y0 + 2.55), pt4(mu - 0.07, 0.15, ent_y0 + 2.55)]
        _emit_quad_out_hint(sc, qm, "DarkMetalFrameDE", (nx4, nz4))
    # canopy (4.4m wide x 2.2m deep) red fascia
    can_y = ent_y0 + 2.85
    cp = [pt4(ent_u - 2.2, 0.0, can_y), pt4(ent_u + 2.2, 0.0, can_y),
          pt4(ent_u + 2.2, 2.2, can_y), pt4(ent_u - 2.2, 2.2, can_y)]
    sc.mesh.add_quad_auto_uv(sc.to_local(*cp[0]), sc.to_local(*cp[1]), sc.to_local(*cp[2]), sc.to_local(*cp[3]),
                             "RedAccentDE", force_up=True, uv_scale=1.0)
    _emit_quad_out_hint(sc, [pt4(ent_u - 2.2, 2.2, can_y), pt4(ent_u + 2.2, 2.2, can_y),
                             pt4(ent_u + 2.2, 2.2, can_y + 0.28), pt4(ent_u - 2.2, 2.2, can_y + 0.28)],
                        "RedAccentDE", (nx4, nz4))
    # canopy support posts
    for cu in (ent_u - 1.9, ent_u + 1.9):
        pc = pt4(cu, 1.95, 0.0)
        gyc = sc.ground_y(pc[0], pc[2])
        lx, ly, lz = sc.to_local(pc[0], gyc - 0.3, pc[2])
        sc.mesh.add_cylinder_world(lx, ly, lz, lz + (can_y - (gyc - 0.3)), 0.085, "GalvSteelDE", segs=8, cap_top=True)

    # Fire station signage on NE facade above canopy
    sign_mat = sc.mat_bank.make_shop_sign_tex("FEUERWEHR NIESTETAL", bg_rgb=(168, 24, 24), fg_rgb=(250, 250, 248))
    sy0, sy1 = can_y + 0.42, can_y + 1.22
    _emit_sign_text(sc, pt4(ent_u - 2.9, 0.15, sy0), pt4(ent_u + 2.9, 0.15, sy0),
                    pt4(ent_u + 2.9, 0.15, sy1), pt4(ent_u - 2.9, 0.15, sy1), sign_mat, (nx4, nz4), u0_at_B=True)

    # Windows along NE front facade (edge4) upper & ground floor (sills >= max ground +0.90)
    for bi in range(4):
        uc = 19.5 + bi * 4.1
        if uc > L4 - 2.0:
            break
        # ground floor (high sill >= +0.90 above emx4)
        wy0 = max(base_top + 0.90, emx4 + 0.90)
        _emit_window(sc, fr4, uc, wy0, 1.4, 1.45, "WhiteFrameDE", style="casement")
        # upper floor
        wy0u = max(base_top + 3.9, emx4 + 3.4)
        _emit_window(sc, fr4, uc, wy0u, 1.4, 1.35, "WhiteFrameDE", style="simple")

    # Small west end windows (edges 2 & 3) and rear (edge 0)
    for ei in (2, 3, 0):
        aa, bb = fp[ei], fp[(ei + 1) % n]
        fr_e = _face_frame(aa, bb)
        if fr_e["L"] < 5.0:
            continue
        emxe = gys[ei]
        nb = 2 if fr_e["L"] >= 10.0 else 1
        usable = fr_e["L"] - 2.0
        for bi in range(nb):
            uc = 1.0 + usable * (bi + 0.5) / nb
            wy0 = max(base_top + 0.90, emxe + 0.90)
            _emit_window(sc, fr_e, uc, wy0, 1.25, 1.35, "WhiteFrameDE", style="simple")

    # ---- Hose-drying / training tower (slim 4.0 x 4.0m, reaching ~16.5m) inside NE wing ----
    # center (10903,-6720) verified inside footprint (edge dist 5.4m)
    tw_x, tw_z = 10901.5, -6721.5
    hw = 2.1
    tw_fp = _ensure_ccw([(tw_x - hw, tw_z - hw), (tw_x + hw, tw_z - hw),
                         (tw_x + hw, tw_z + hw), (tw_x - hw, tw_z + hw)])
    tower_top = base_top + 16.2
    tower_eave = tower_top - 0.45
    for i in range(4):
        a, b = tw_fp[i], tw_fp[(i + 1) % 4]
        # Cycle 7: tower walls now start below the restored SE roof slab (roof_se_top = eave_y - 0.50)
        _emit_wall_quad(sc, a, b, eave_y - 0.85, tower_eave, wall_red, u_scale=0.5, v_scale=0.5)
        _emit_wall_quad(sc, a, b, tower_eave, tower_top, wall_white, u_scale=0.5, v_scale=0.5)
    _emit_horizontal_quad(sc, tw_fp, tower_top, "roof_slate_de", upward=True)
    # Cycle 5: crisp hose-tower identity plaque + galvanized hose-drying rack bars on tower east/north faces
    tower_plaque_mat = sc.mat_bank.make_shop_sign_tex("HOSENTURM", bg_rgb=(168, 24, 24), fg_rgb=(250, 250, 248))
    for ti in (1, 2):
        a_t, b_t = tw_fp[ti], tw_fp[(ti + 1) % 4]
        fr_tp = _face_frame(a_t, b_t)
        ux_tp, uz_tp, nx_tp, nz_tp = fr_tp["ux"], fr_tp["uz"], fr_tp["nx"], fr_tp["nz"]
        p0_tp = fr_tp["p0"]
        uc_tp = fr_tp["L"] * 0.5

        def pt_tp(u, d, y):
            return (p0_tp[0] + ux_tp * u + nx_tp * d, y, p0_tp[1] + uz_tp * u + nz_tp * d)
        py_a, py_b = tower_top - 2.35, tower_top - 1.75
        _emit_sign_text(sc, pt_tp(uc_tp - 1.15, 0.09, py_a), pt_tp(uc_tp + 1.15, 0.09, py_a),
                        pt_tp(uc_tp + 1.15, 0.09, py_b), pt_tp(uc_tp - 1.15, 0.09, py_b),
                        tower_plaque_mat, (nx_tp, nz_tp), u0_at_B=True)
        # 2 horizontal galvanized hose-drying rails below the tower window row
        for ry in (eave_y + 1.35, eave_y + 1.75):
            _emit_quad_out_hint(sc, [pt_tp(uc_tp - 1.35, 0.16, ry), pt_tp(uc_tp + 1.35, 0.16, ry),
                                     pt_tp(uc_tp + 1.35, 0.16, ry + 0.055), pt_tp(uc_tp - 1.35, 0.16, ry + 0.055)],
                                "GalvSteelDE", (nx_tp, nz_tp))
            for (ru, rd) in ((uc_tp - 1.30, 0.07), (uc_tp + 1.30, 0.07), (uc_tp, 0.07)):
                _emit_quad_out_hint(sc, [pt_tp(ru - 0.025, 0.02, ry), pt_tp(ru + 0.025, 0.02, ry),
                                         pt_tp(ru + 0.025, rd, ry), pt_tp(ru - 0.025, rd, ry)],
                                    "GalvSteelDE", (0.0, 0.0) if False else (nx_tp, nz_tp))
    # tower slit windows on 2 faces
    for i in (0, 1):
        a, b = tw_fp[i], tw_fp[(i + 1) % 4]
        fr_t = _face_frame(a, b)
        for yy in (eave_y + 2.0, eave_y + 4.8):
            _emit_window(sc, fr_t, fr_t["L"] * 0.5, yy, 0.9, 1.3, "WhiteFrameDE", style="simple")

    # ---- Galvanized steel hose-tower ladder (2 rails + rungs + safety cage hoops) on SE face (face 0) ----
    la, lb = tw_fp[0], tw_fp[1]
    fr_l = _face_frame(la, lb)
    ux_l, uz_l, nx_l, nz_l = fr_l["ux"], fr_l["uz"], fr_l["nx"], fr_l["nz"]
    p0l = fr_l["p0"]
    uc_l = fr_l["L"] * 0.78
    lat_d = 0.30
    ladder_bot = roof_se_top + 0.10
    ladder_top = tower_top + 0.85
    def ptl(u, d, y):
        return (p0l[0] + ux_l * u + nx_l * d, y, p0l[1] + uz_l * u + nz_l * d)
    for ru in (uc_l - 0.24, uc_l + 0.24):
        ra_p = ptl(ru - 0.032, lat_d, ladder_bot)
        rb_p = ptl(ru + 0.032, lat_d, ladder_bot)
        _emit_quad_out_hint(sc, [ptl(ru - 0.032, lat_d, ladder_bot), ptl(ru + 0.032, lat_d, ladder_bot),
                                 ptl(ru + 0.032, lat_d, ladder_top), ptl(ru - 0.032, lat_d, ladder_top)],
                            "GalvSteelDE", (nx_l, nz_l))
        _emit_quad_out_hint(sc, [ptl(ru - 0.032, lat_d - 0.05, ladder_bot), ptl(ru - 0.032, lat_d, ladder_bot),
                                 ptl(ru - 0.032, lat_d, ladder_top), ptl(ru - 0.032, lat_d - 0.05, ladder_top)],
                            "GalvSteelDE", (-ux_l, -uz_l))
        _emit_quad_out_hint(sc, [ptl(ru + 0.032, lat_d - 0.05, ladder_bot), ptl(ru + 0.032, lat_d, ladder_bot),
                                 ptl(ru + 0.032, lat_d, ladder_top), ptl(ru + 0.032, lat_d - 0.05, ladder_top)],
                            "GalvSteelDE", (ux_l, uz_l))
    # rungs every 0.34m
    n_rungs = int((ladder_top - ladder_bot - 0.5) / 0.34)
    for ri in range(n_rungs):
        ry = ladder_bot + 0.45 + ri * 0.34
        _emit_quad_out_hint(sc, [ptl(uc_l - 0.24, lat_d, ry), ptl(uc_l + 0.24, lat_d, ry),
                                 ptl(uc_l + 0.24, lat_d, ry + 0.045), ptl(uc_l - 0.24, lat_d, ry + 0.045)],
                            "GalvSteelDE", (nx_l, nz_l))
    # safety cage hoops (3 hoops above eave_y + 2.2m): simple projecting U-frames at lat_d 0.55
    for hi, hy in enumerate((eave_y + 2.6, eave_y + 4.4, eave_y + 6.2)):
        hw_h = 0.44
        cage_d = 0.62
        # two side arms from lattice out to cage depth
        for su in (-hw_h, hw_h):
            _emit_quad_out_hint(sc, [ptl(uc_l + su, lat_d, hy), ptl(uc_l + su, cage_d, hy),
                                     ptl(uc_l + su, cage_d, hy + 0.055), ptl(uc_l + su, lat_d, hy + 0.055)],
                                "GalvSteelDE", (0.0, 0.0) if False else (nx_l, nz_l)) if False else None
            # top/bottom edge as horizontal strip facing outward
            _emit_quad_out_hint(sc, [ptl(uc_l + su, cage_d, hy), ptl(uc_l + su, cage_d, hy + 0.06),
                                     ptl(uc_l + su, lat_d, hy + 0.06), ptl(uc_l + su, lat_d, hy)],
                                "GalvSteelDE", (nx_l, nz_l))
        # front band of hoop
        _emit_quad_out_hint(sc, [ptl(uc_l - hw_h, cage_d, hy), ptl(uc_l + hw_h, cage_d, hy),
                                 ptl(uc_l + hw_h, cage_d, hy + 0.06), ptl(uc_l - hw_h, cage_d, hy + 0.06)],
                            "GalvSteelDE", (nx_l, nz_l))
        # vertical cage strap connecting downward 0.55m at outer front corners
        for su in (-hw_h, hw_h):
            _emit_quad_out_hint(sc, [ptl(uc_l + su, cage_d, hy - 0.52), ptl(uc_l + su, cage_d, hy),
                                     ptl(uc_l + su + 0.05, cage_d, hy), ptl(uc_l + su + 0.05, cage_d, hy - 0.52)],
                                "GalvSteelDE", (0.0, 0.0)) if False else None
    # top safety landing rail above tower roof (outward vertical posts + top bar)
    for su in (-0.42, 0.42):
        _add_world_box(sc, tw_x + su - 0.035, tw_x + su + 0.035, tower_top, tower_top + 1.05, tw_z + hw - 0.055, tw_z + hw + 0.025, "GalvSteelDE", uv_scale=1.0)
    _add_world_box(sc, tw_x - 0.47, tw_x + 0.47, tower_top + 0.99, tower_top + 1.06, tw_z + hw - 0.045, tw_z + hw + 0.035, "GalvSteelDE", uv_scale=1.0)

    # Rooftop HVAC + antenna on east wing roof (Cycle 7: relocated onto actual east-wing roof rect)
    roof_ny = roof_ne_top
    _hv1x, _hv1z = uv_to_world(23.6, 7.2)
    _hv2x, _hv2z = uv_to_world(30.2, 22.5)
    _add_world_box(sc, _hv1x - 1.5, _hv1x + 1.5, roof_ny, roof_ny + 1.15, _hv1z - 1.1, _hv1z + 1.1, "GalvSteelDE", uv_scale=1.0)
    _add_world_box(sc, _hv2x - 1.3, _hv2x + 1.3, roof_ny, roof_ny + 0.95, _hv2z - 1.0, _hv2z + 1.0, "GalvSteelDE", uv_scale=1.0)
    # roof edge safety rail
    _add_world_box(sc, tw_x - 0.06, tw_x + 0.06, tower_top, tower_top + 3.4, tw_z - 0.06, tw_z + 0.06, "GalvSteelDE", uv_scale=1.0)

    # ---- Vehicle apron / delivery yard (safe concrete apron slabs SE of edge5) ----
    # points along edge5 u 3..44, outward d 2.5..8.5 (all verified non-asphalt in precheck)
    apron_pts = []
    for uu, dd in ((2.5, 1.2), (44.5, 1.2), (44.5, 8.2), (2.5, 8.2)):
        apron_pts.append((p05[0] + ux5 * uu + nx5 * dd, p05[1] + uz5 * uu + nz5 * dd))
    # verify clear of asphalt before adding; split via grid sampling fallback: just emit where non-asphalt cells
    _emit_paved_poly(sc, apron_pts, "BrightConcreteDE", lift=0.025, max_asphalt_frac=0.02)
    # Cycle 6: Feuerwehr yard micro-polish - two grounded hose-drying timber racks + turnout-gear pallet +
    # concrete apron bay boundary lines in the forecourt (all on verified non-asphalt ground)
    for (uu_r, dd_r) in ((9.8, 9.6), (14.6, 9.6)):
        _rx, _rz = pt5(uu_r, dd_r, 0.0)[0], pt5(uu_r, dd_r, 0.0)[2]
        if not sc.is_asphalt(_rx, _rz):
            _gy_r = sc.ground_y(_rx, _rz)
            _yaw_r = math.atan2(uz5, ux5)
            # A-frame hose-drying rack: 2 slanted timber rails + 2 crossbar posts (compact prism bars)
            _rc, _rs = math.cos(_yaw_r), math.sin(_yaw_r)
            for s_h in (-0.85, 0.85):
                _px = _rx + s_h * _rc
                _pz = _rz + s_h * _rs
                _emit_oriented_prism(sc, _px, _pz, 0.11, 0.95, _yaw_r, _gy_r - 0.25, _gy_r + 1.18, "FurnDE_Timber",
                                     cap_top=True, skirt=0.35)
            _emit_oriented_prism(sc, _rx, _rz, 2.05, 0.085, _yaw_r, _gy_r + 1.04, _gy_r + 1.14, "FurnDE_Timber", cap_top=True)
            _emit_oriented_prism(sc, _rx, _rz, 2.05, 0.085, _yaw_r, _gy_r + 0.66, _gy_r + 0.75, "FurnDE_Timber", cap_top=True)
    # yellow-painted turnout apron guide lines (two thin strips parallel to bay doors) on the concrete apron
    for _dd_l in (8.65, 8.78):
        _qa = pt5(10.4, _dd_l, 0.0); _qb = pt5(31.6, _dd_l, 0.0)
        if not any(sc.is_asphalt(q[0], q[2]) for q in (_qa, _qb)):
            _gy_la = [sc.ground_y(q[0], q[2]) for q in (_qa, _qb)]
            if max(_gy_la) - min(_gy_la) <= 0.09:
                _yl = max(_gy_la) + 0.036
                _lp = [sc.to_local(_qa[0], _yl, _qa[2]), sc.to_local(_qb[0], _yl, _qb[2]),
                       sc.to_local(_qb[0], _yl + 0.004, _qb[2]), sc.to_local(_qa[0], _yl + 0.004, _qa[2])]
                _li = [sc.mesh.add_vert(*p) for p in _lp]
                sc.mesh.add_face(_li, "YellowSafetyDE", uvs=[(0, 0), (3.0, 0), (3.0, 0.15), (0, 0.15)], smooth=False)
    # concrete apron on NE front side (small pad in front of entrance, d 1..6.5, u 6..20)
    front_pts = [pt4(6.0, 1.2, 0.0)[:2] + () for _ in range(0)]
    fpts = [(pt4(5.0, 1.2, 0.0)[0], pt4(5.0, 1.2, 0.0)[2]),
            (pt4(22.0, 1.2, 0.0)[0], pt4(22.0, 1.2, 0.0)[2]),
            (pt4(22.0, 6.2, 0.0)[0], pt4(22.0, 6.2, 0.0)[2]),
            (pt4(5.0, 6.2, 0.0)[0], pt4(5.0, 6.2, 0.0)[2])]
    _emit_paved_poly(sc, [(p[0], p[1]) for p in fpts], "BrightConcreteDE", lift=0.025, max_asphalt_frac=0.02)

    # Collision + mask
    _reg_collision_safe(sc, f"{block_id}_feuerwehr", "building", fp, gmin_all, 16.2)
    xs = [p[0] for p in fp]; zs = [p[1] for p in fp]
    return True


# ---------------------------------------------------------------------------
# Hero: Gruenstrasse silver commercial hall + fence + planting bed + NVV pole
# ---------------------------------------------------------------------------

def _build_grun_hall(sc, block_id):
    """Bright silver corrugated metal commercial hall way/321990476 (167 m2, ctr 9968.8,-7122.7).
    Ground floor windows/doors sills >= max local terrain + 0.90m; white/blue corporate fascia.
    """
    fp = _ensure_ccw(GRUN_FP)
    n = len(fp)
    gys = []
    for i in range(n):
        emx, emn = _edge_max_ground(sc, fp[i], fp[(i + 1) % n], step=0.8)
        gys.append(emx)
    gmax_all = max(gys)
    gmin_all = min(gys)
    base_top = gmax_all + 0.18
    eave_y = base_top + 6.9  # GT h ~10.65 including roof; commercial shed eave ~7.1
    wall_bot = gmin_all - 2.2
    plinth_top = base_top + 0.75
    cladding = "silver_corrugated_de"
    white_mat = "WhiteAccentDE"
    blue_mat = "BlueAccentDE"

    # Cycle 5: true showroom window cut-outs on E/S/W edges so BLEND glass reveals the interior display cars
    def _grun_bays_for(ei, L):
        emx = gys[ei]
        sill = max(base_top + 0.90, emx + 0.90)
        # Cycle 7: taller 2.90m showroom glazing band so posters/display cars read above car roofs
        top = min(eave_y - 1.65, sill + 2.90)
        if top <= sill + 0.9:
            return None
        nb = max(1, int((L - 2.2) / 3.2)) if L > 6.5 else 1
        usable = max(1.2, L - 2.2)
        ww = min(2.45, (usable / max(1, nb)) * 0.70)
        bays = []
        for bi in range(nb):
            uc_w = 1.1 + usable * (bi + 0.5) / nb
            bays.append((uc_w - ww * 0.5, uc_w + ww * 0.5, uc_w))
        return sill, top, bays, ww

    for i in range(n):
        a, b = fp[i], fp[(i + 1) % n]
        ux, uz, nx, nz, L = _edge_normal(a, b)
        # buried skirt + concrete plinth up to base_top + 0.75
        _emit_wall_quad(sc, a, b, wall_bot, base_top, "plinth_dark_de", u_scale=0.5, v_scale=0.5)
        _emit_wall_quad(sc, a, b, base_top, plinth_top, "concrete_conc", u_scale=0.5, v_scale=0.5)
        # white fascia band upper
        _emit_wall_quad(sc, a, b, eave_y - 1.15, eave_y - 0.15, white_mat, u_scale=0.5, v_scale=0.5)
        # blue corporate accent stripe below white fascia
        _emit_wall_quad(sc, a, b, eave_y - 1.55, eave_y - 1.15, blue_mat, u_scale=0.5, v_scale=0.5)
        # bright silver corrugated cladding main wall (cut showroom openings on E/S/W -> true see-through bays)
        band = _grun_bays_for(i, L) if i in (1, 2, 3) else None
        if band is None:
            # Cycle 6: stop cladding below blue corporate stripe (was coplanar -> z-fighting speckles)
            _emit_wall_quad(sc, a, b, plinth_top, eave_y - 1.55, cladding, u_scale=0.6, v_scale=0.6)
        else:
            sill_h, top_h, bays_h, _ww_h = band
            if sill_h > plinth_top + 0.015:
                _emit_wall_quad(sc, a, b, plinth_top, sill_h, cladding, u_scale=0.6, v_scale=0.6)
            if eave_y - 1.55 > top_h + 0.015:
                _emit_wall_quad(sc, a, b, top_h, eave_y - 1.55, cladding, u_scale=0.6, v_scale=0.6)
            segs = [(0.0, bays_h[0][0])]
            for k in range(len(bays_h) - 1):
                segs.append((bays_h[k][1], bays_h[k + 1][0]))
            segs.append((bays_h[-1][1], L))
            for (ua, ub) in segs:
                if ub - ua > 0.02:
                    pa = (a[0] + ux * ua, a[1] + uz * ua)
                    pb = (a[0] + ux * ub, a[1] + uz * ub)
                    _emit_wall_quad(sc, pa, pb, sill_h, top_h, cladding, u0=ua * 0.6, u_scale=0.6, v_scale=0.6)

    # Shallow pitched metal roof (shed/gable roof ridge along long axis; use flat-look low gable in silver/grey)
    # Use gable roof with roof_metal_de bright variant (SilverRoofDE) + overhang
    rise = 1.35
    roof_top = eave_y + rise
    # Build gable roof on OBB
    obb, met = kbk.oriented_rect_from_poly(fp)
    obb_ccw = _ensure_ccw(obb)
    best_i = 0
    best_len = -1.0
    for i in range(4):
        LL = math.hypot(obb_ccw[(i + 1) % 4][0] - obb_ccw[i][0], obb_ccw[(i + 1) % 4][1] - obb_ccw[i][1])
        if LL > best_len:
            best_len = LL
            best_i = i
    a0 = obb_ccw[best_i]
    a1 = obb_ccw[(best_i + 1) % 4]
    p_a = obb_ccw[(best_i + 3) % 4]
    Wshort = math.hypot(p_a[0] - a0[0], p_a[1] - a0[1])
    uxr, uzr, nxr, nzr, Llong = _edge_normal(a0, a1)
    sx, sz = (p_a[0] - a0[0]) / Wshort, (p_a[1] - a0[1]) / Wshort
    over = 0.45
    b0 = (a0[0] - uxr * over - sx * over, a0[1] - uzr * over - sz * over)
    b1 = (a1[0] + uxr * over - sx * over, a1[1] + uzr * over - sz * over)
    b2 = (a1[0] + uxr * over + sx * (Wshort + over), a1[1] + uzr * over + sz * (Wshort + over))
    b3 = (a0[0] - uxr * over + sx * (Wshort + over), a0[1] - uzr * over + sz * (Wshort + over))
    ox, oz = sx * (Wshort * 0.5), sz * (Wshort * 0.5)
    ra = (a0[0] - uxr * over + ox, a0[1] - uzr * over + oz)
    rb = (a1[0] + uxr * over + ox, a1[1] + uzr * over + oz)
    _roof_quad_w(sc, b0, b1, rb, ra, eave_y, roof_top, "silver_metal_roof_de")
    _roof_quad_w(sc, b2, b3, ra, rb, eave_y, roof_top, "silver_metal_roof_de")
    # gable ends silver cladding triangles (outward normals along -uxr / +uxr)
    _roof_tri_w(sc, a0, (a0[0] + sx * Wshort, a0[1] + sz * Wshort), (a0[0] + ox, a0[1] + oz),
                eave_y, roof_top, cladding, out_hint=(-uxr, -uzr))
    _roof_tri_w(sc, a1, (a1[0] + sx * Wshort, a1[1] + sz * Wshort), (a1[0] + ox, a1[1] + oz),
                eave_y, roof_top, cladding, out_hint=(uxr, uzr))
    # ridge cap
    _add_oriented_strip_quad(sc, ra, rb, roof_top + 0.02, roof_top + 0.16, "GalvSteelDE")

    # ---- Corporate signage: front SE facade (facing the street/camera ESE) ----
    # Find edge with max normal dot toward camera view-ish (ESE direction ~ (0.88,0.47)?? actually facade facing south-east)
    # Edge 0: fp[0]->fp[1] (north edge, n ~ (0.65,0.76)? let's compute actual)
    # Our GRUN_FP CCW order: [9960.82,-7117.86] -> [9975.54,-7116.4] -> [9976.68,-7127.62] -> [9962.96,-7129.1]
    # Edges: 0: bottom-north edge (facing north), 1: east edge (facing east, toward fence/road), 2: south edge
    # (facing south toward camera!), 3: west edge. Let's put signage on south (facing camera) + east + west.
    # ---- Corporate signage: larger south/camera-facing fascia sign (edge2) + east/west signs ----
    sign_mat = sc.mat_bank.make_shop_sign_tex("SALIM AUTOMOBILE", bg_rgb=(16, 62, 130), fg_rgb=(250, 252, 255))
    sign2 = sc.mat_bank.make_shop_sign_tex("KFZ SERVICE", bg_rgb=(250, 252, 255), fg_rgb=(16, 62, 130))

    # ---- Ground-floor showroom windows with sills >= max_edge_ground + 0.90m ----
    # Cycle 5: showroom glazing uses translucent BLEND ShowroomGlassDE so display cars inside read clearly;
    # bay centers follow the compact display-car placement (3 bays edge2, 2 bays edge3, 2 bays edge1).
    for ei in range(n):
        a, b = fp[ei], fp[(ei + 1) % n]
        fr = _face_frame(a, b)
        L = fr["L"]
        if L < 6.0:
            continue
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        p0x, p0z = fr["p0"]
        emx = gys[ei]
        # Camera-facing edge2 gets the large blue SALIM AUTOMOBILE sign across nearly full fascia width
        if ei == 2:
            sw = min(11.8, L * 0.86)
            sh = 0.84
            sy0 = eave_y - 1.03
            s_mat_use = sign_mat
        else:
            sw = min(6.8, L * 0.54)
            sh = 0.62
            sy0 = eave_y - 0.95
            s_mat_use = sign2 if ei in (1, 3) else sign_mat
        sy1 = sy0 + sh
        uc = L * 0.5
        u0, u1 = uc - sw * 0.5, uc + sw * 0.5
        sp = [(p0x + ux * u0 + nx * 0.07, sy0, p0z + uz * u0 + nz * 0.07),
              (p0x + ux * u1 + nx * 0.07, sy0, p0z + uz * u1 + nz * 0.07),
              (p0x + ux * u1 + nx * 0.07, sy1, p0z + uz * u1 + nz * 0.07),
              (p0x + ux * u0 + nx * 0.07, sy1, p0z + uz * u0 + nz * 0.07)]
        _emit_sign_text(sc, sp[0], sp[1], sp[2], sp[3], s_mat_use, (nx, nz), u0_at_B=True)

        # ---- Ground-floor showroom windows with sills >= max_edge_ground + 0.90m ----
        # Large shop windows between plinth_top and eave_y
        sill_y = max(base_top + 0.90, emx + 0.90)
        win_top = min(eave_y - 1.65, sill_y + 2.90)
        if win_top > sill_y + 0.9:
            nb = max(1, int((L - 2.2) / 3.2)) if L > 6.5 else 1
            usable = max(1.2, L - 2.2)
            # Cycle 5: slightly narrower panes so adjacent bays leave 0.08m mullion piers
            ww = min(2.45, (usable / max(1, nb)) * 0.70)
            for bi in range(nb):
                uc_w = 1.1 + usable * (bi + 0.5) / nb
                if ei == 2 and bi == nb // 2:
                    # roll-up loading/service door moved to rear north face (edge0); all 3 edge2 bays glazed
                    pass
                if ei in (1, 2, 3):
                    # Bright lit showroom glazing with white projecting frame + mullions
                    u0w, u1w = uc_w - ww * 0.5, uc_w + ww * 0.5
                    y0w, y1w = sill_y, win_top
                    qg = [(p0x + ux * u0w + nx * 0.045, y0w, p0z + uz * u0w + nz * 0.045),
                          (p0x + ux * u1w + nx * 0.045, y0w, p0z + uz * u1w + nz * 0.045),
                          (p0x + ux * u1w + nx * 0.045, y1w, p0z + uz * u1w + nz * 0.045),
                          (p0x + ux * u0w + nx * 0.045, y1w, p0z + uz * u0w + nz * 0.045)]
                    _emit_quad_out_hint(sc, qg, "ShowroomGlassDE", (nx, nz))
                    # white projecting surround frame (top/bottom/left/right bars)
                    fww = 0.085
                    df = 0.15
                    for (fa, fb, ya, yb) in ((u0w - fww, u0w, y0w - fww, y1w + fww), (u1w, u1w + fww, y0w - fww, y1w + fww),
                                             (u0w, u1w, y1w, y1w + fww), (u0w, u1w, y0w - fww, y0w)):
                        qf = [(p0x + ux * fa + nx * df, ya, p0z + uz * fa + nz * df),
                              (p0x + ux * fb + nx * df, ya, p0z + uz * fb + nz * df),
                              (p0x + ux * fb + nx * df, yb, p0z + uz * fb + nz * df),
                              (p0x + ux * fa + nx * df, yb, p0z + uz * fa + nz * df)]
                        _emit_quad_out_hint(sc, qf, "WhiteAccentDE", (nx, nz))
                    # central white mullion + horizontal transom bar
                    qm = [(p0x + ux * (uc_w - 0.045) + nx * 0.14, y0w, p0z + uz * (uc_w - 0.045) + nz * 0.14),
                          (p0x + ux * (uc_w + 0.045) + nx * 0.14, y0w, p0z + uz * (uc_w + 0.045) + nz * 0.14),
                          (p0x + ux * (uc_w + 0.045) + nx * 0.14, y1w, p0z + uz * (uc_w + 0.045) + nz * 0.14),
                          (p0x + ux * (uc_w - 0.045) + nx * 0.14, y1w, p0z + uz * (uc_w - 0.045) + nz * 0.14)]
                    _emit_quad_out_hint(sc, qm, "WhiteAccentDE", (nx, nz))
                    ytm = y0w + (y1w - y0w) * 0.72
                    qt = [(p0x + ux * u0w + nx * 0.14, ytm - 0.035, p0z + uz * u0w + nz * 0.14),
                          (p0x + ux * u1w + nx * 0.14, ytm - 0.035, p0z + uz * u1w + nz * 0.14),
                          (p0x + ux * u1w + nx * 0.14, ytm + 0.035, p0z + uz * u1w + nz * 0.14),
                          (p0x + ux * u0w + nx * 0.14, ytm + 0.035, p0z + uz * u0w + nz * 0.14)]
                    _emit_quad_out_hint(sc, qt, "WhiteAccentDE", (nx, nz))
                    # Warm interior showroom light strips (ceiling light cove near top of pane + 2 vertical bars)
                    yl0, yl1 = y1w - 0.22, y1w - 0.07
                    ql = [(p0x + ux * (u0w + 0.12) + nx * 0.055, yl0, p0z + uz * (u0w + 0.12) + nz * 0.055),
                          (p0x + ux * (u1w - 0.12) + nx * 0.055, yl0, p0z + uz * (u1w - 0.12) + nz * 0.055),
                          (p0x + ux * (u1w - 0.12) + nx * 0.055, yl1, p0z + uz * (u1w - 0.12) + nz * 0.055),
                          (p0x + ux * (u0w + 0.12) + nx * 0.055, yl1, p0z + uz * (u0w + 0.12) + nz * 0.055)]
                    _emit_quad_out_hint(sc, ql, "ShowroomLightDE", (nx, nz))
                    for vfrac in (0.22, 0.78):
                        lu = u0w + (u1w - u0w) * vfrac
                        qv = [(p0x + ux * (lu - 0.05) + nx * 0.055, y0w + 0.25, p0z + uz * (lu - 0.05) + nz * 0.055),
                              (p0x + ux * (lu + 0.05) + nx * 0.055, y0w + 0.25, p0z + uz * (lu + 0.05) + nz * 0.055),
                              (p0x + ux * (lu + 0.05) + nx * 0.055, yl0 - 0.10, p0z + uz * (lu + 0.05) + nz * 0.055),
                              (p0x + ux * (lu - 0.05) + nx * 0.055, yl0 - 0.10, p0z + uz * (lu - 0.05) + nz * 0.055)]
                        _emit_quad_out_hint(sc, qv, "ShowroomLightDE", (nx, nz))
                else:
                    _emit_window(sc, fr, uc_w, sill_y, ww, win_top - sill_y, "DarkMetalFrameDE", style="simple")
        # roll-up service / workshop door on rear north face (edge0) only
        if ei == 0:
            nb0 = max(1, int((L - 2.2) / 3.6))
            usable0 = max(1.2, L - 2.2)
            for bi in range(nb0):
                if bi != nb0 // 2:
                    continue
                uc_w = 1.1 + usable0 * (bi + 0.5) / nb0
                d_u0, d_u1 = uc_w - 1.25, uc_w + 1.25
                dy0 = max(base_top + 0.90, emx + 0.90)
                dy1 = dy0 + 2.55
                qd = [(p0x + ux * d_u0 + nx * 0.06, dy0, p0z + uz * d_u0 + nz * 0.06),
                      (p0x + ux * d_u1 + nx * 0.06, dy0, p0z + uz * d_u1 + nz * 0.06),
                      (p0x + ux * d_u1 + nx * 0.06, dy1, p0z + uz * d_u1 + nz * 0.06),
                      (p0x + ux * d_u0 + nx * 0.06, dy1, p0z + uz * d_u0 + nz * 0.06)]
                _emit_quad_out_hint(sc, qd, "GarageDoorSteelDE", (nx, nz))
        # Projecting showroom canopy trim slab above ground-floor windows (SE/S/W street faces)
        if ei in (1, 2, 3):
            can0 = max(sill_y, emx + 0.90) + 3.00
            can1 = can0 + 0.30
            cd0, cd1 = 0.0, 0.72
            ua, ub = 0.55, L - 0.55
            cf = [(p0x + ux * ua + nx * cd1, can0, p0z + uz * ua + nz * cd1),
                  (p0x + ux * ub + nx * cd1, can0, p0z + uz * ub + nz * cd1),
                  (p0x + ux * ub + nx * cd1, can1, p0z + uz * ub + nz * cd1),
                  (p0x + ux * ua + nx * cd1, can1, p0z + uz * ua + nz * cd1)]
            _emit_quad_out_hint(sc, cf, "WhiteAccentDE", (nx, nz))
            # blue accent lip along lower edge of fascia
            cf2 = [(p0x + ux * ua + nx * cd1, can0 - 0.14, p0z + uz * ua + nz * cd1),
                   (p0x + ux * ub + nx * cd1, can0 - 0.14, p0z + uz * ub + nz * cd1),
                   (p0x + ux * ub + nx * cd1, can0, p0z + uz * ub + nz * cd1),
                   (p0x + ux * ua + nx * cd1, can0, p0z + uz * ua + nz * cd1)]
            _emit_quad_out_hint(sc, cf2, "BlueAccentDE", (nx, nz))
            # soffit underside (downward) & top
            top_q = [(p0x + ux * ua + nx * 0.0, can1, p0z + uz * ua + nz * 0.0),
                     (p0x + ux * ub + nx * 0.0, can1, p0z + uz * ub + nz * 0.0),
                     (p0x + ux * ub + nx * cd1, can1, p0z + uz * ub + nz * cd1),
                     (p0x + ux * ua + nx * cd1, can1, p0z + uz * ua + nz * cd1)]
            lt = [sc.to_local(*q) for q in top_q]
            sc.mesh.add_quad_auto_uv(lt[0], lt[1], lt[2], lt[3], "WhiteAccentDE", force_up=True, uv_scale=1.0)
            # end caps
            for (eu, sgn) in ((ua, -1.0), (ub, 1.0)):
                ec = [(p0x + ux * eu + nx * 0.0, can0 - 0.14, p0z + uz * eu + nz * 0.0),
                      (p0x + ux * eu + nx * cd1, can0 - 0.14, p0z + uz * eu + nz * cd1),
                      (p0x + ux * eu + nx * cd1, can1, p0z + uz * eu + nz * cd1),
                      (p0x + ux * eu + nx * 0.0, can1, p0z + uz * eu + nz * 0.0)]
                _emit_quad_out_hint(sc, ec, "WhiteAccentDE", (ux * sgn, uz * sgn))
        # Transom strip windows above (clearstory) just below blue stripe
        tr_y0 = eave_y - 2.05
        if tr_y0 > win_top + 0.22:
            nb2 = max(1, int((L - 1.6) / 2.6))
            usable2 = max(1.0, L - 1.6)
            ww2 = min(1.9, (usable2 / max(1, nb2)) * 0.68)
            for bi in range(nb2):
                uc2 = 0.8 + usable2 * (bi + 0.5) / nb2
                _emit_window(sc, fr, uc2, tr_y0, ww2, 0.50, "DarkMetalFrameDE", style="simple")

    # Small roof HVAC unit on ridge side
    cx = sum(p[0] for p in fp) / n
    cz = sum(p[1] for p in fp) / n
    _add_world_box(sc, cx - 1.1, cx + 1.1, roof_top - 0.55, roof_top + 0.35, cz - 0.8, cz + 0.8, "GalvSteelDE", uv_scale=1.0)

    # Cycle 5: grounded interior showroom backdrop + interior display cars behind the E/S/W showroom glazing
    _build_grun_display_cars(sc)

    # Collision + mask
    _reg_collision_safe(sc, f"{block_id}_grun_hall", "building", fp, gmin_all, eave_y - gmin_all)
    return True


def _build_grun_display_cars(sc):
    """Cycle 5: grounded interior showroom + display vehicles behind the E/S/W glass panes of SALIM AUTOMOBILE.
    - Inward warm showroom liner walls on all 4 footprint edges run down to gmin-0.6 (grounded, seals see-through).
    - Two low dark display pedestal cylinders per car run from ground to floor_y (grounded support for levitation gate;
      completely hidden below the 0.85m exterior concrete plinth from street level).
    - 5 overlap-free display cars (SAT-verified >=0.16m clearance, inside GRUN_FP >=0.16m wall clearance) on bays:
      edge2 (south camera-facing): 3 cars; edge1 (east): 1 car; edge3 (west): 1 car."""
    fp = _ensure_ccw(GRUN_FP)
    gmax_all = max(max(_edge_max_ground(sc, fp[i], fp[(i + 1) % 4], step=0.8)) for i in range(4))
    gmin_all = min(min(_edge_max_ground(sc, fp[i], fp[(i + 1) % 4], step=0.8)) for i in range(4))
    # Cycle 5b: raised showroom display deck (floor_y) lifts cars so bodies/roofs fill ~70% of the 2.45m pane band
    floor_y = gmax_all + 1.48
    # Inward warm showroom back-walls on all 4 edges: each partition sits 4.9m INSIDE its own facade
    # (behind the display cars at din=2.35m) and faces OUTWARD (+n) so it is visible through the BLEND glass
    # as a warm lit showroom backdrop, sealing cross-building see-through. Grounded to gmin-0.6.
    wall_bot_in = gmin_all - 0.6
    top_in = floor_y + 3.6
    for ei in range(4):
        a, b = fp[ei], fp[(ei + 1) % 4]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        d_in = 4.90
        pA = (a[0] + ux * 0.22 - nx * d_in, a[1] + uz * 0.22 - nz * d_in)
        pB = (b[0] - ux * 0.22 - nx * d_in, b[1] - uz * 0.22 - nz * d_in)
        q = [(pA[0], wall_bot_in, pA[1]), (pB[0], wall_bot_in, pB[1]),
             (pB[0], top_in, pB[1]), (pA[0], top_in, pA[1])]
        _emit_quad_out_hint(sc, q, "ShowroomInteriorDE", (nx, nz))
    # Raised interior showroom display deck (inset 0.30m inside footprint, top flush at floor_y; skirt grounded)
    deck_fp = _shrink_toward(fp, 0.955)
    _emit_horizontal_quad(sc, deck_fp, floor_y, "ShowroomGroutDE", upward=True)
    for ei in range(4):
        a, b = deck_fp[ei], deck_fp[(ei + 1) % 4]
        _emit_wall_quad(sc, a, b, wall_bot_in, floor_y, "plinth_dark_de", u_scale=0.5, v_scale=0.5)
    # Cycle 7: showroom floor tile grid (checker tiles inset over dark grout base, lift +0.010) built in the
    # footprint-aligned frame (u along edge2, v inward -normal) covering the full interior deck.
    try:
        _a2, _b2 = fp[2], fp[3]
        _dx2, _dz2 = _b2[0] - _a2[0], _b2[1] - _a2[1]
        _L2 = math.hypot(_dx2, _dz2)
        _ux2, _uz2 = _dx2 / _L2, _dz2 / _L2
        _nx2, _nz2 = -_uz2, _ux2
        _tile = 1.32
        _grout = 0.035
        _infl = _shrink_toward(fp, 0.955)
        for _ti in range(13):
            for _tj in range(11):
                _u0t = -0.6 + _ti * _tile
                _v0t = -0.6 + _tj * _tile
                _quad_uv = [(_u0t + _grout * 0.5, _v0t + _grout * 0.5),
                            (_u0t + _tile - _grout * 0.5, _v0t + _grout * 0.5),
                            (_u0t + _tile - _grout * 0.5, _v0t + _tile - _grout * 0.5),
                            (_u0t + _grout * 0.5, _v0t + _tile - _grout * 0.5)]
                _q_w = [(_a2[0] + _ux2 * _uu - _nx2 * _vv, floor_y + 0.010, _a2[1] + _uz2 * _uu - _nz2 * _vv)
                        for (_uu, _vv) in _quad_uv]
                if not all(_pt_in_poly((q[0], q[2]), _infl) for q in _q_w):
                    continue
                _tmat = "ShowroomTileLightDE" if ((_ti + _tj) % 2 == 0) else "ShowroomTileDarkDE"
                _lq_t = [sc.to_local(*q) for q in _q_w]
                _e1 = (_lq_t[1][0] - _lq_t[0][0], _lq_t[1][1] - _lq_t[0][1])
                _e2 = (_lq_t[3][0] - _lq_t[0][0], _lq_t[3][1] - _lq_t[0][1])
                if _e1[0] * _e2[1] - _e1[1] * _e2[0] < 0.0:
                    _lq_t = [_lq_t[1], _lq_t[0], _lq_t[3], _lq_t[2]]
                _it = [sc.mesh.add_vert(*q) for q in _lq_t]
                sc.mesh.add_face(_it, _tmat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    except Exception as _et:
        print("[warn] showroom tile grid:", _et)
    # Cycle 7: warm showroom ceiling soffit (raised to floor_y+2.32, clear above the taller 2.90m glazing head),
    # recessed downlight bars + circular ceiling spot discs + warm floor light pools under each display car.
    sign_mat_p = sc.mat_bank.make_shop_sign_tex("SALIM AUTOMOBILE", bg_rgb=(16, 62, 130), fg_rgb=(250, 252, 255))
    sign2_p = sc.mat_bank.make_shop_sign_tex("KFZ SERVICE", bg_rgb=(250, 252, 255), fg_rgb=(16, 62, 130))
    ce_y = floor_y + 2.50
    # Cycle 8: street-distance vertical banner textures (stacked bold letters SALIM / KFZ on blue / white)
    def _banner_tex(st_letters, bg, fg):
        import hashlib as _hl
        from PIL import Image as _BPImg, ImageDraw as _BPDraw, ImageFont as _BPFont
        def _bfont(sz):
            for _fp in ("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
                        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                        "/usr/share/fonts/TTF/LiberationSans-Bold.ttf"):
                try:
                    if os.path.exists(_fp):
                        return _BPFont.truetype(_fp, int(sz))
                except Exception:
                    pass
            return _BPFont.load_default()
        key = "ShopSign_" + _hl.md5(f"c8b|{st_letters}|{bg}|{fg}|260x340|v7".encode("utf-8")).hexdigest()[:10]
        bdir = os.path.join(SDIR, "build", "sign_cache_c6")
        os.makedirs(bdir, exist_ok=True)
        path = os.path.join(bdir, f"mk_{key}.jpg")
        sc.mat_bank._proc_files[key] = path
        if not os.path.exists(path):
            W_b, H_b = 260, 340
            im = _BPImg.new("RGB", (W_b, H_b), tuple(int(c) for c in bg))
            dr = _BPDraw.Draw(im)
            dr.rectangle([6, 6, W_b - 7, H_b - 7], outline=tuple(int(c) for c in fg), width=6)
            n_l = len(st_letters)
            cell_h = (H_b - 36) // n_l
            for li, ch in enumerate(st_letters):
                sz = min(cell_h - 6, 120)
                while sz > 14:
                    fnt = _bfont(sz)
                    bb = dr.textbbox((0, 0), ch, font=fnt)
                    if (bb[2] - bb[0]) <= W_b - 50 and (bb[3] - bb[1]) <= cell_h - 8:
                        break
                    sz -= 3
                cy_c = 14 + li * cell_h + cell_h // 2
                cx_c = W_b // 2
                dr.text((cx_c - (bb[0] + bb[2]) // 2, cy_c - (bb[1] + bb[3]) // 2), ch, font=fnt, fill=tuple(int(c) for c in fg))
            im.save(path, format="JPEG", quality=76, optimize=True, progressive=False, subsampling=1)
        return key
    ban_salim = _banner_tex("SALIM", (16, 62, 130), (250, 252, 255))
    ban_kfz = _banner_tex("KFZ", (250, 252, 255), (16, 62, 130))
    # Cycle 8: street-distance vertical banner flags mounted on the EXTERIOR facade piers between the showroom
    # bays (blue SALIM / white KFZ stacked letters, proud +0.075 m of the silver cladding below the canopy lip).
    banner_specs = {
        2: [(4.97, ban_salim, 0.92, 1.38), (8.84, ban_kfz, 0.84, 1.30)],
        1: [(5.64, ban_salim, 0.88, 1.34)],
        3: [(5.72, ban_kfz, 0.88, 1.34)],
    }
    for ei_b, blist in banner_specs.items():
        a_b, b_b = fp[ei_b], fp[(ei_b + 1) % 4]
        dx_b, dz_b = b_b[0] - a_b[0], b_b[1] - a_b[1]
        L_b = math.hypot(dx_b, dz_b)
        ux_b, uz_b = dx_b / L_b, dz_b / L_b
        nx_b, nz_b = -uz_b, ux_b
        for (bu_c, bkey, bw, bh) in blist:
            # exterior cladding plane ~ plinth_top..canopy underside (mid-band 146.70..148.05)
            d_b = 0.075
            by0_b = 146.68
            by1_b = by0_b + bh
            bA = (a_b[0] + ux_b * max(0.4, bu_c - bw * 0.5) + nx_b * d_b, a_b[1] + uz_b * max(0.4, bu_c - bw * 0.5) + nz_b * d_b)
            bB = (a_b[0] + ux_b * min(L_b - 0.4, bu_c + bw * 0.5) + nx_b * d_b, a_b[1] + uz_b * min(L_b - 0.4, bu_c + bw * 0.5) + nz_b * d_b)
            # white/silver mounting backing plate + banner face + top/bottom clamp bars
            _emit_quad_out_hint(sc, [(bA[0], by0_b - 0.05, bA[1]), (bB[0], by0_b - 0.05, bB[1]),
                                     (bB[0], by1_b + 0.05, bB[1]), (bA[0], by1_b + 0.05, bA[1])],
                                "WhiteAccentDE", (nx_b, nz_b))
            _emit_sign_text(sc, (bA[0], by0_b, bA[1]), (bB[0], by0_b, bB[1]),
                            (bB[0], by1_b, bB[1]), (bA[0], by1_b, bA[1]),
                            bkey, (nx_b, nz_b), u0_at_B=True)
            # galvanized top & bottom clamp rails anchoring the banner to the pier cladding
            for cy_r in (by0_b - 0.035, by1_b + 0.035):
                _emit_quad_out_hint(sc, [((bA[0] + nx_b * 0.012), cy_r - 0.03, (bA[1] + nz_b * 0.012)),
                                         ((bB[0] + nx_b * 0.012), cy_r - 0.03, (bB[1] + nz_b * 0.012)),
                                         ((bB[0] + nx_b * 0.012), cy_r + 0.03, (bB[1] + nz_b * 0.012)),
                                         ((bA[0] + nx_b * 0.012), cy_r + 0.03, (bA[1] + nz_b * 0.012))],
                                    "GalvSteelDE", (nx_b, nz_b))
    poster_specs = {
        2: [(3.03, "salim", 2.15, 0.40), (6.90, "salim", 2.15, 0.40), (10.77, "kfz", 1.95, 0.37)],
        1: [(3.37, "kfz", 1.95, 0.37)],
        3: [(8.03, "salim", 2.15, 0.40)],
        0: [(4.20, "salim", 2.15, 0.40), (9.60, "kfz", 1.95, 0.37)],
    }
    for ei, plist in poster_specs.items():
        a, b = fp[ei], fp[(ei + 1) % 4]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        d_in = 4.90 - 0.048
        for (pu, kind, pw, ph) in plist:
            uA = max(0.5, pu - pw * 0.5)
            uB = min(L - 0.5, pu + pw * 0.5)
            pA = (a[0] + ux * uA - nx * d_in, a[1] + uz * uA - nz * d_in)
            pB = (a[0] + ux * uB - nx * d_in, a[1] + uz * uB - nz * d_in)
            # Cycle 7: poster band raised above the display-car cabin roof sightline (floor_y+1.94..2.34)
            # and interior ceiling raised to the 2.90m glazing head so nothing clips the SALIM/KFZ logo.
            py0 = floor_y + 1.94
            py1 = min(py0 + ph, ce_y - 0.08)
            # dark poster backing frame slightly larger than sign field (mounted just behind poster, proud of wall)
            fb = 0.055
            d_fr = d_in + 0.014
            fA = (a[0] + ux * (uA - fb) - nx * d_fr, a[1] + uz * (uA - fb) - nz * d_fr)
            fB = (a[0] + ux * (uB + fb) - nx * d_fr, a[1] + uz * (uB + fb) - nz * d_fr)
            _emit_quad_out_hint(sc, [(fA[0], py0 - fb, fA[1]), (fB[0], py0 - fb, fB[1]),
                                     (fB[0], py1 + fb, fB[1]), (fA[0], py1 + fb, fA[1])],
                                "plinth_dark_de", (nx, nz))
            _emit_sign_text(sc, (pA[0], py0, pA[1]), (pB[0], py0, pB[1]),
                            (pB[0], py1, pB[1]), (pA[0], py1, pA[1]),
                            sign_mat_p if kind == "salim" else sign2_p, (nx, nz), u0_at_B=True)
        # recessed ceiling downlight strip near the glazing head (visible warm line through glass)
        dB = 2.55
        c0 = (a[0] + ux * 0.9 - nx * dB, a[1] + uz * 0.9 - nz * dB)
        c1 = (a[0] + ux * (L - 0.9) - nx * dB, a[1] + uz * (L - 0.9) - nz * dB)
        sky_y = ce_y - 0.035
        _emit_quad_out_hint(sc, [(c0[0], sky_y, c0[1]), (c1[0], sky_y, c1[1]),
                                 (c1[0], sky_y + 0.06, c1[1]), (c0[0], sky_y + 0.06, c0[1])],
                            "ShowroomLightDE", (nx, nz))
        # ceiling soffit panel (warm interior) at raised height, spanning from glass reveal to back walls
        d_ce = 4.86
        q0 = (a[0] + ux * 0.4 - nx * 0.30, a[1] + uz * 0.4 - nz * 0.30)
        q1 = (a[0] + ux * (L - 0.4) - nx * 0.30, a[1] + uz * (L - 0.4) - nz * 0.30)
        q2 = (a[0] + ux * (L - 0.4) - nx * d_ce, a[1] + uz * (L - 0.4) - nz * d_ce)
        q3 = (a[0] + ux * 0.4 - nx * d_ce, a[1] + uz * 0.4 - nz * d_ce)
        lq = [sc.to_local(q0[0], ce_y, q0[1]), sc.to_local(q1[0], ce_y, q1[1]),
              sc.to_local(q2[0], ce_y, q2[1]), sc.to_local(q3[0], ce_y, q3[1])]
        # downward-facing ceiling quads (reverse winding of upward)
        e1 = (lq[1][0] - lq[0][0], lq[1][1] - lq[0][1])
        e2 = (lq[3][0] - lq[0][0], lq[3][1] - lq[0][1])
        if e1[0] * e2[1] - e1[1] * e2[0] > 0.0:
            lq = [lq[0], lq[3], lq[2], lq[1]]
        _ci = [sc.mesh.add_vert(*p) for p in lq]
        sc.mesh.add_face(_ci, "ShowroomInteriorDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    specs = [
        # (edge index, bay u-center, body material) — SAT-verified non-overlapping 5-car layout
        (2, 3.03, "ShowroomCarSilverDE"),
        (2, 6.90, "ShowroomCarBlueDE"),
        (2, 10.77, "ShowroomCarWhiteDE"),
        (1, 3.37, "ShowroomCarBlueDE"),
        (3, 8.03, "ShowroomCarSilverDE"),
    ]
    for (ei, uc, bmat) in specs:
        a, b = fp[ei], fp[(ei + 1) % 4]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        din = 2.35
        cx = a[0] + ux * uc - nx * din
        cz = a[1] + uz * uc - nz * din
        yaw = math.atan2(nz, nx)  # car +u points outward through the glass
        # two hidden grounded display pedestal columns under each car (support chain -> levitation=0)
        for pu in (-1.10, 1.10):
            px = cx + ux * pu
            pz = cz + uz * pu
            lx, ly, lz = sc.to_local(px, gmin_all - 0.5, pz)
            sc.mesh.add_cylinder_world(lx, ly, lz, lz + (floor_y + 0.002 - (gmin_all - 0.5)), 0.62, "plinth_dark_de", segs=8, cap_top=True)
        _emit_display_car(sc, cx, cz, yaw, floor_y, body_mat=bmat)
        # Cycle 7: warm showroom ceiling spot disc + soft floor light pool under each display car
        try:
            # ceiling spot: downward-facing octagonal disc at ce_y - 0.015 over the car center (r=0.42m)
            _sp_r = 0.42
            _csc = sc.to_local(cx, ce_y - 0.015, cz)
            _ic = sc.mesh.add_vert(*_csc)
            _ring_i = []
            for _k in range(8):
                _an = 2.0 * math.pi * _k / 8.0
                _ring_i.append(sc.mesh.add_vert(*sc.to_local(cx + math.cos(_an) * _sp_r, ce_y - 0.015, cz + math.sin(_an) * _sp_r)))
            for _k in range(8):
                _kn = (_k + 1) % 8
                sc.mesh.add_face([_ic, _ring_i[_kn], _ring_i[_k]], "ShowroomLightDE",
                                 uvs=[(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)], smooth=False)
            # floor light pool: soft warm ellipse quad (1.9 x 1.1 m) slightly above deck under car (below wheels)
            _fp_pts = []
            for (_du_f, _dv_f) in ((-0.95, -0.56), (0.95, -0.56), (0.95, 0.56), (-0.95, 0.56)):
                _fp_pts.append((cx + ux * _du_f - nz * _dv_f, floor_y + 0.015, cz + uz * _du_f + nx * _dv_f))
            _lfp = [sc.to_local(*p) for p in _fp_pts]
            _ef1 = (_lfp[1][0] - _lfp[0][0], _lfp[1][1] - _lfp[0][1])
            _ef2 = (_lfp[3][0] - _lfp[0][0], _lfp[3][1] - _lfp[0][1])
            if _ef1[0] * _ef2[1] - _ef1[1] * _ef2[0] > 0.0:
                _lfp = [_lfp[1], _lfp[0], _lfp[3], _lfp[2]]
            _ifp = [sc.mesh.add_vert(*p) for p in _lfp]
            sc.mesh.add_face(_ifp, "ShowroomGlowDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        except Exception:
            pass


def _add_dock_bay_number_sign(sc, num, cx, cz, front_v, face_dir, width=0.72, height=0.52):
    """Painted bay-number sign texture helper for loading dock canopies (used inline in _add_loading_dock)."""
    return sc.mat_bank.make_shop_sign_tex(str(num), bg_rgb=(26, 86, 168), fg_rgb=(250, 252, 255))


def _emit_housing_gate_post(sc, wx, wz, yaw_rad, h=1.15, mat="GalvSteelDE"):
    """Compact residential front-garden gate post / letterbox pillar (grounded, buried 0.25m)."""
    gy = sc.ground_y(wx, wz)
    r = 0.055
    _add_world_box(sc, wx - r - 0.0, wx + r, gy - 0.25, gy + h, wz - r, wz + r, mat, uv_scale=1.0)
    # letterbox slot plate (dark top cap) on select posts
    _add_world_box(sc, wx - r * 0.75, wx + r * 0.75, gy + h * 0.62, gy + h * 0.80,
                   wz - r * 0.75, wz + r * 0.75, "DarkMetalFrameDE", uv_scale=1.0)


def _emit_mailbox_pillar(sc, wx, wz, h=1.08):
    """German multi-family letterbox pillar at driveway entrance (dark steel housing + silver slot)."""
    gy = sc.ground_y(wx, wz)
    hw = 0.19
    _add_world_box(sc, wx - hw, wx + hw, gy - 0.25, gy + h, wz - 0.14, wz + 0.14, "plinth_dark_de", uv_scale=1.0)
    # silver slot strips on front (+z) and rear (-z)
    _add_world_box(sc, wx - 0.13, wx + 0.13, gy + h * 0.56, gy + h * 0.72, wz + 0.14, wz + 0.165, "GalvSteelDE", uv_scale=1.0)
    _add_world_box(sc, wx - 0.13, wx + 0.13, gy + h * 0.56, gy + h * 0.72, wz - 0.165, wz - 0.14, "GalvSteelDE", uv_scale=1.0)


def _emit_civic_notice_board(sc, cx, cz, yaw_rad):
    """Civic community notice board: 2 galvanized posts + roof cap + glazed notice cases on a timber housing."""
    gy = sc.ground_y(cx, cz)
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
    # yaw along board width; posts at +/-1.35m
    for su in (-1.35, 1.35):
        px = cx + su * ca
        pz = cz + su * sa
        _emit_bar_3d(sc, (px, gy - 0.30, pz), (px, gy + 2.45, pz), 0.095, "GalvSteelDE")
    # board housing (3.0m wide x 1.45m tall x 0.14m deep) at y = gy+1.00 .. gy+2.45
    bx0 = cx - 0.0
    _emit_oriented_prism(sc, cx, cz, 3.15, 0.15, yaw_rad, gy + 0.96, gy + 2.46, "FurnDE_AnthraciteSteel", cap_top=True, skirt=0.0)
    # two notice-case paper panels on front (+normal) and back sides
    nx, nz = -sa, ca
    for sgn in (1.0, -1.0):
        for off_u in (-0.74, 0.74):
            ux_, uz_ = ca, sa
            p_c = (cx + off_u * ux_ + sgn * nx * 0.085, cz + off_u * uz_ + sgn * nz * 0.085)
            q = [(p_c[0] - 0.62 * ux_, gy + 1.12, p_c[1] - 0.62 * uz_),
                 (p_c[0] + 0.62 * ux_, gy + 1.12, p_c[1] + 0.62 * uz_),
                 (p_c[0] + 0.62 * ux_, gy + 2.26, p_c[1] + 0.62 * uz_),
                 (p_c[0] - 0.62 * ux_, gy + 2.26, p_c[1] - 0.62 * uz_)]
            _emit_quad_out_hint(sc, q, "CivicNoticePaperDE", (nx * sgn, nz * sgn))
    # pitched protective roof cap (2 slopes, small overhang)
    r_y0, r_y1 = gy + 2.50, gy + 2.74
    for sgn in (-1.0, 1.0):
        a0 = (cx - 1.65 * ca + sgn * 0.30 * nx, cz - 1.65 * sa + sgn * 0.30 * nz)
        a1 = (cx + 1.65 * ca + sgn * 0.30 * nx, cz + 1.65 * sa + sgn * 0.30 * nz)
        ridge_a = (cx - 1.65 * ca, cz - 1.65 * sa)
        ridge_b = (cx + 1.65 * ca, cz + 1.65 * sa)
        q = [(a0[0], r_y0, a0[1]), (a1[0], r_y0, a1[1]), (ridge_b[0], r_y1, ridge_b[1]), (ridge_a[0], r_y1, ridge_a[1])]
        lq = [sc.to_local(*p) for p in q]
        e1 = (lq[1][0] - lq[0][0], lq[1][1] - lq[0][1], lq[1][2] - lq[0][2])
        e2 = (lq[3][0] - lq[0][0], lq[3][1] - lq[0][1], lq[3][2] - lq[0][2])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            lq = [lq[1], lq[0], lq[3], lq[2]]
        idxs = [sc.mesh.add_vert(*p) for p in lq]
        sc.mesh.add_face(idxs, "FurnDE_AnthraciteSteel", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)


def _emit_flowerbed(sc, cx, cz, length, width, yaw_rad):
    """Civic raised flowerbed: low granite curbing (0.28m high) + dark soil + flowering clusters."""
    gy = sc.ground_y(cx, cz)
    _emit_oriented_prism(sc, cx, cz, length, width, yaw_rad, gy - 0.05, gy + 0.28, "granite_de", cap_top=True, skirt=0.25)
    # dark soil inset top
    _emit_oriented_prism(sc, cx, cz, length - 0.26, width - 0.26, yaw_rad, gy + 0.24, gy + 0.285, "FurnDE_Soil", cap_top=True, skirt=0.0)
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
    cols = ("FlowerPinkDE", "FlowerYellowDE", "FlowerRedDE", "FlowerPinkDE", "FlowerYellowDE")
    n_f = max(3, int(length / 0.72))
    out = []
    for i in range(n_f):
        t = (i + 0.5) / n_f
        uu = -length * 0.5 + length * t
        off_v = ((i % 3) - 1) * (width * 0.22)
        fx = cx + uu * ca - off_v * sa
        fz = cz + uu * sa + off_v * ca
        out.append((fx, fz, cols[i % len(cols)]))
    return out


def _add_oriented_strip_quad(sc, p0, p1, y0, y1, mat):
    """Small roof ridge/trim strip between p0,p1 at vertical y0..y1 (axis along p0->p1)."""
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dz) or 1.0
    nx, nz = -dz / L, dx / L
    hw = 0.12
    # top quad
    tp = [(p0[0] + nx * hw, y1, p0[1] + nz * hw), (p1[0] + nx * hw, y1, p1[1] + nz * hw),
          (p1[0] - nx * hw, y1, p1[1] - nz * hw), (p0[0] - nx * hw, y1, p0[1] - nz * hw)]
    sc.mesh.add_quad_auto_uv(sc.to_local(*tp[0]), sc.to_local(*tp[1]), sc.to_local(*tp[2]), sc.to_local(*tp[3]),
                             mat, force_up=True, uv_scale=0.5)
    _emit_quad_out_hint(sc, [(p0[0] + nx * hw, y0, p0[1] + nz * hw), (p1[0] + nx * hw, y0, p1[1] + nz * hw),
                             (p1[0] + nx * hw, y1, p1[1] + nz * hw), (p0[0] + nx * hw, y1, p0[1] + nz * hw)], mat, (nx, nz))
    _emit_quad_out_hint(sc, [(p0[0] - nx * hw, y0, p0[1] - nz * hw), (p1[0] - nx * hw, y0, p1[1] - nz * hw),
                             (p1[0] - nx * hw, y1, p1[1] - nz * hw), (p0[0] - nx * hw, y1, p0[1] - nz * hw)], mat, (-nx, -nz))


def _emit_paved_poly(sc, pts, mat, lift=0.028, max_asphalt_frac=0.0):
    """Emit ground-hugging subdivided paving polygon strictly clamped <= +0.035 above FSB and off asphalt."""
    if len(pts) < 3:
        return
    xs = [p[0] for p in pts]; zs = [p[1] for p in pts]
    x0, x1 = min(xs), max(xs)
    z0, z1 = min(zs), max(zs)
    step = 4.0 if (x1 - x0) * (z1 - z0) > 3000.0 else 3.0
    nx = max(1, int(math.ceil((x1 - x0) / step)))
    nz = max(1, int(math.ceil((z1 - z0) / step)))
    cell_data = {}
    for ix in range(nx):
        for iz in range(nz):
            cx0 = x0 + (x1 - x0) * ix / nx
            cx1 = x0 + (x1 - x0) * (ix + 1) / nx
            cz0 = z0 + (z1 - z0) * iz / nz
            cz1 = z0 + (z1 - z0) * (iz + 1) / nz
            corners = [(cx0, cz0), (cx1, cz0), (cx1, cz1), (cx0, cz1)]
            mc = ((cx0 + cx1) * 0.5, (cz0 + cz1) * 0.5)
            if not _pt_in_poly(mc, pts) and not all(_pt_in_poly(c, pts) for c in corners):
                continue
            bad = False
            for px, pz in corners + [mc]:
                if sc.is_asphalt(px, pz):
                    bad = True
                    break
            if bad:
                continue
            ys = [sc.ground_y(px, pz) + lift for px, pz in corners]
            cell_data[(ix, iz)] = (corners, ys, mc)

    def emit_skirt(corners, ys, a_i, b_i):
        ax, az = corners[a_i]; bx, bz = corners[b_i]
        ya, yb = ys[a_i], ys[b_i]
        sl = [(ax, ya, az), (bx, yb, bz), (bx, yb - 0.55, bz), (ax, ya - 0.55, az)]
        ll = [sc.to_local(*q) for q in sl]
        ii = [sc.mesh.add_vert(*q) for q in ll]
        sc.mesh.add_face(ii, mat, uvs=[(0, 0), (1, 0), (1, 0.3), (0, 0.3)], smooth=False)

    for (ix, iz), (corners, ys, mc) in cell_data.items():
        pts_w = [(corners[0][0], ys[0], corners[0][1]), (corners[1][0], ys[1], corners[1][1]),
                 (corners[2][0], ys[2], corners[2][1]), (corners[3][0], ys[3], corners[3][1])]
        l_pts = [sc.to_local(*p) for p in pts_w]
        e1x, e1y = l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1]
        e2x, e2y = l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1]
        if e1x * e2y - e1y * e2x < 0.0:
            l_pts = [l_pts[0], l_pts[3], l_pts[2], l_pts[1]]
            corners = [corners[0], corners[3], corners[2], corners[1]]
            ys = [ys[0], ys[3], ys[2], ys[1]]
        idxs = [sc.mesh.add_vert(*p) for p in l_pts]
        du = step * 0.5
        sc.mesh.add_face(idxs, mat, uvs=[(0, 0), (du, 0), (du, du), (0, du)], smooth=False)
        # perimeter skirt skirt only along edges bordering empty cells
        nbrs = ((ix - 1, iz), (ix, iz + 1), (ix + 1, iz), (ix, iz - 1))
        # corner order after winding flip may be reversed; emit skirts using original cell_data corners/ys
        orig_c, orig_y, _ = cell_data[(ix, iz)]
        for k in range(4):
            if nbrs[k] not in cell_data:
                emit_skirt(orig_c, orig_y, k, (k + 1) % 4)


def _build_wire_mesh_fence(sc, pts_xz, height=1.80, bounds=None):
    """Galvanized wire-mesh perimeter fence along polyline pts_xz with posts, rails & wires.
    All components buried 0.35m below ground so levitation==0 and connected via shared post verts."""
    if len(pts_xz) < 2:
        return
    galv = "FenceGalvDE"
    span = 2.5
    # Collect stations
    stations = []
    for i in range(len(pts_xz) - 1):
        a, b = pts_xz[i], pts_xz[i + 1]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(math.ceil(L / span)))
        for k in range(n + (1 if i == len(pts_xz) - 2 else 0)):
            t = k / float(n)
            stations.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    # Emit posts & panels
    for idx, (wx, wz) in enumerate(stations):
        gy = sc.ground_y(wx, wz)
        # post box 0.075m square, buried to gy-0.35 up to gy+height+0.08
        r = 0.042
        lx0, ly0, lz0 = sc.to_local(wx - r, gy - 0.35, wz - r)
        lx1, ly1, lz1 = sc.to_local(wx + r, gy + height + 0.08, wz + r)
        sc.mesh.add_box_world((min(lx0, lx1), min(ly0, ly1), min(lz0, lz1)),
                              (max(lx0, lx1), max(ly0, ly1), max(lz0, lz1)), galv, uv_scale=1.0, skip_bottom=True)
        if idx == 0:
            continue
        ax, az = stations[idx - 1]
        gy_a = sc.ground_y(ax, az)
        dx, dz = wx - ax, wz - az
        segL = math.hypot(dx, dz)
        if segL < 0.2:
            continue
        ux, uz = dx / segL, dz / segL
        nx, nz = -uz, ux
        # helper to emit thin bar quad/box between two world points with thickness
        def emit_bar(pa, pb, mat=galv, th=0.022, vertical=True):
            # build thin box along segment from pa=(x,y,z) to pb=(x,y,z) with square cross-section th using 4 side quads (skip caps)
            # direction
            dx3, dy3, dz3 = pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2]
            L3 = math.sqrt(dx3 * dx3 + dy3 * dy3 + dz3 * dz3)
            if L3 < 1e-4:
                return
            tx, ty, tz = dx3 / L3, dy3 / L3, dz3 / L3
            # one perpendicular in horizontal plane
            hx, hz = -tz, tx
            hl = math.hypot(hx, hz) or 1.0
            hx, hz = hx / hl, hz / hl
            # second perpendicular = cross(t, h) ~ mostly vertical
            bx = ty * hz - tz * 0.0
            by = tz * hx - tx * hz
            bz = tx * 0.0 - ty * hx
            bl = math.sqrt(bx * bx + by * by + bz * bz) or 1.0
            bx, by, bz = bx / bl * th * 0.5, by / bl * th * 0.5, bz / bl * th * 0.5
            hx, hz = hx * th * 0.5, hz * th * 0.5
            corners = []
            for sx, sy, sz in ((hx, 0.0, hz), (-hx, 0.0, -hz)):
                pass
            # 4 offsets: +h, -h, +b, -b as square cross-section
            offs = [
                (hx + bx, 0.0 + by, hz + bz),
                (hx - bx, 0.0 - by, hz - bz),
                (-hx - bx, 0.0 - by, -hz - bz),
                (-hx + bx, 0.0 + by, -hz + bz),
            ]
            ring_a = [(pa[0] + ox, pa[1] + oy, pa[2] + oz) for ox, oy, oz in offs]
            ring_b = [(pb[0] + ox, pb[1] + oy, pb[2] + oz) for ox, oy, oz in offs]
            for k in range(4):
                kn = (k + 1) % 4
                l0 = sc.to_local(*ring_a[k]); l1 = sc.to_local(*ring_a[kn])
                l2 = sc.to_local(*ring_b[kn]); l3 = sc.to_local(*ring_b[k])
                idxs = [sc.mesh.add_vert(*p) for p in (l0, l1, l2, l3)]
                sc.mesh.add_face(idxs, mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        # horizontal top & bottom rails connected to posts (y at each station)
        for frac, thick in ((height, 0.030), (height * 0.52, 0.022), (0.10, 0.022)):
            ya = gy_a + frac
            yb = gy + frac
            emit_bar((ax, ya, az), (wx, yb, wz), th=thick)
        # vertical wires every ~0.42m along the panel, from bottom rail to top rail
        n_wires = max(2, int(segL / 0.42))
        for wi in range(1, n_wires):
            t = wi / float(n_wires)
            bx_p = ax + dx * t
            bz_p = az + dz * t
            y_g = gy_a + (gy - gy_a) * t
            emit_bar((bx_p, y_g + 0.08, bz_p), (bx_p, y_g + height, bz_p), th=0.014)


def _details_grunstrasse(sc, bounds, placed_trees, stats):
    """Gruenstrasse / Egon-Hoehmann-Strasse streetscape in W2 around camera (9956.7,-7137.1) heading 118 deg.
    Includes: bright silver hall, galvanized wire-mesh fence, roadside planting bed with flowering
    shrubs & deciduous street trees (>=7m spacing), yellow NVV (H) Gruenstrasse bus-stop poles,
    sidewalk strip, StVO sign, bench/planter, extra surrounding Gruenstrasse commercial halls.
    """
    # 1) Hero silver commercial hall way/321990476
    _build_grun_hall(sc, sc.name if hasattr(sc, "name") else "w2")

    # 2) Neighboring commercial hall way/321990493 at ctr (9966.0,-7099.8) - light silver/grey shed
    try:
        fp2 = _ensure_ccw([[9959.06, -7092.62], [9971.7, -7091.7], [9972.82, -7106.9], [9960.18, -7107.82]])
        if _poly_edges_clear(sc, fp2, pad=0.7):
            gys2 = [max(_edge_max_ground(sc, fp2[i], fp2[(i + 1) % 4])) for i in range(4)]
            gmax2 = max(gys2); gmin2 = min(gys2)
            bt2 = gmax2 + 0.18; eave2 = bt2 + 6.2
            for i in range(4):
                a, b = fp2[i], fp2[(i + 1) % 4]
                _emit_wall_quad(sc, a, b, gmin2 - 2.0, bt2, "plinth_dark_de", u_scale=0.5, v_scale=0.5)
                _emit_wall_quad(sc, a, b, bt2, eave2 - 0.8, "silver_corrugated_de", u_scale=0.6, v_scale=0.6)
                _emit_wall_quad(sc, a, b, eave2 - 0.8, eave2, "WhiteAccentDE", u_scale=0.5, v_scale=0.5)
            _emit_horizontal_quad(sc, fp2, eave2 + 0.25, "roof_slate_de", upward=True)
            for i in range(4):
                a, b = fp2[i], fp2[(i + 1) % 4]
                fr = _face_frame(a, b)
                emx = gys2[i]
                sill_y = max(bt2 + 0.90, emx + 0.90)
                nb = max(1, int((fr["L"] - 2.0) / 3.2))
                for bi in range(nb):
                    uc = 1.0 + (fr["L"] - 2.0) * (bi + 0.5) / nb
                    _emit_window(sc, fr, uc, sill_y, 1.9, 2.0, "DarkMetalFrameDE", style="simple")
            obb2, met2 = kbk.oriented_rect_from_poly(fp2)
            sc.register_collision_box(f"{sc.name}_hall2", "building", met2["cx"], met2["cz"],
                                      met2["length"], met2["width"], math.degrees(met2["yaw_rad"]) % 360.0,
                                      gmin2, eave2 - gmin2, footprint_xz=fp2)
    except Exception as e:
        print("[warn] grun hall2:", e)

    # 3) Galvanized wire-mesh perimeter fence between sidewalk/planting bed and hall/side road
    fence_pts = [(9958.0, -7131.6), (9964.0, -7130.7), (9970.0, -7129.9), (9976.0, -7129.2),
                 (9978.6, -7128.8), (9979.3, -7123.0), (9979.6, -7116.0)]
    _build_wire_mesh_fence(sc, fence_pts, height=1.80)

    # 4) Roadside planting bed with flowering shrubs + wild low hedge along south side
    #   Use add_hedge with wild_shrub_slope style (alpha MASK foliage) + flowering planters.
    hedge_pts = [(9956.5, -7132.9), (9964.0, -7131.9), (9971.0, -7130.9), (9976.5, -7130.1)]
    lsafe = []
    for x, z in hedge_pts:
        if not sc.is_asphalt(x, z) and all(not sc.is_asphalt(x + 0.9 * math.cos(a * math.pi / 4), z + 0.9 * math.sin(a * math.pi / 4)) for a in range(8)):
            lsafe.append((x, z))
    if len(lsafe) >= 2:
        try:
            sc.add_hedge(lsafe, height=0.68, width=0.92, style="wild_shrub_slope", seed=991)
        except Exception as e:
            print("[warn] grun hedge:", e)
    # Flowering shrub clusters (pink/red/yellow blossom cards on low soil mounds) - safe spots preverified
    for fx, fz, col, seed in [
        (9956.0, -7131.3, "FlowerPinkDE", 1), (9960.5, -7130.6, "FlowerYellowDE", 2),
        (9964.5, -7130.1, "FlowerPinkDE", 3), (9969.0, -7129.2, "FlowerRedDE", 4),
        (9973.0, -7129.0, "FlowerYellowDE", 5), (9977.4, -7128.0, "FlowerPinkDE", 6),
        (9978.6, -7123.0, "FlowerRedDE", 7), (9978.9, -7118.5, "FlowerYellowDE", 8),
    ]:
        if sc.is_asphalt(fx, fz):
            continue
        _emit_flower_clump(sc, fx, fz, col, seed)

    # 5) Deciduous street trees along planting bed, >= 7.0 m spacing (verified non-asphalt)
    for tx, tz, sp, scv in [
        (9956.0, -7125.5, "linden", 0.80),
        (9971.8, -7135.6, "birch", 0.82),
        (9981.8, -7132.2, "oak", 0.84),
    ]:
        _safe_tree(sc, tx, tz, bounds, placed_trees, species=sp, scale=scv, yaw=(int(tx * 31) % 360), min_sep=7.0)

    # 6) Single authentic yellow NVV (H) Gruenstrasse bus-stop pole at exact FSB stop pole
    #   (removed duplicate foreground NVV pole & duplicate StVO (H) sign that occluded the right edge
    #    of sv_commons_01; only the single authentic NVV (H) pole at 9952.8,-7137.2 remains)
    _safe_prop(sc, furniture_de.add_nvv_stop_pylon, 9952.8, -7137.2, bounds, radius_check=0.8, yaw=295.0)
    # optional small NVV timetable panel / bench near stop pad
    _safe_prop(sc, furniture_de.add_german_park_bench, 9955.2, -7133.8, bounds, radius_check=1.3, yaw=118.0, length=1.7)
    _safe_prop(sc, furniture_de.add_hex_concrete_planter, 9963.8, -7133.0, bounds, radius_check=1.1, yaw=0.0, with_shrub=True, seed=77)

    # 7) Sidewalk strip along south side of Egon-Hohmann-Strasse (safe preverified centerline)
    try:
        sw_pts = _resample_polyline([(9944.0, -7137.6), (9952.0, -7137.0), (9960.0, -7136.0),
                                     (9968.0, -7134.9), (9976.0, -7134.0), (9980.2, -7132.8)], 1.4)
        sc.curb_profiles.append({"kind": "sidewalk_flat", "max_curv": 0.0, "max_curv_allowed": 0.08,
                                 "pts_xz": [(x, z) for x, z in sw_pts]})
        # emit paved concrete slabs (ground-hugging, max lift 0.03)
        for i in range(len(sw_pts) - 1):
            ax, az = sw_pts[i]
            bx, bz = sw_pts[i + 1]
            dx, dz = bx - ax, bz - az
            L = math.hypot(dx, dz)
            if L < 0.2:
                continue
            nx, nz = -dz / L, dx / L
            # width 1.9m
            hw = 0.95
            corners = [(ax - nx * hw, az - nz * hw), (ax + nx * hw, az + nz * hw),
                       (bx + nx * hw, bz + nz * hw), (bx - nx * hw, bz - nz * hw)]
            bad = any(sc.is_asphalt(px, pz) for px, pz in corners)
            if bad:
                continue
            ys = [sc.ground_y(px, pz) + 0.028 for px, pz in corners]
            pw = [(corners[0][0], ys[0], corners[0][1]), (corners[1][0], ys[1], corners[1][1]),
                  (corners[2][0], ys[2], corners[2][1]), (corners[3][0], ys[3], corners[3][1])]
            l_pts = [sc.to_local(*p) for p in pw]
            e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1])
            e2 = (l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1])
            if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
                l_pts = [l_pts[0], l_pts[3], l_pts[2], l_pts[1]]
            idxs = [sc.mesh.add_vert(*p) for p in l_pts]
            sc.mesh.add_face(idxs, "concrete_block_de", uvs=[(0, 0), (0.9, 0), (0.9, 0.7), (0, 0.7)], smooth=False)
            # buried skirt down 0.45m
            for k in range(4):
                kn = (k + 1) % 4
                qa, qb = corners[k], corners[kn]
                qya, qyb = sc.ground_y(qa[0], qa[1]) + 0.028, sc.ground_y(qb[0], qb[1]) + 0.028
                sl = [(qa[0], qya, qa[1]), (qb[0], qyb, qb[1]), (qb[0], qyb - 0.45, qb[1]), (qa[0], qya - 0.45, qa[1])]
                ll = [sc.to_local(*q) for q in sl]
                ii = [sc.mesh.add_vert(*q) for q in ll]
                sc.mesh.add_face(ii, "concrete_block_de", uvs=[(0, 0), (0.9, 0), (0.9, 0.3), (0, 0.3)], smooth=False)
    except Exception as e:
        print("[warn] grun sidewalk:", e)

    # Additional Gruenstrasse commercial buildings (way/321990495, 663801719, 1123961847, etc.) are built by
    # the main GT loop; add shop signage to surrounding halls via _pick_style / generic facade.
    stats["grun_hall"] = 1


def _resample_polyline(pts, step):
    out = [pts[0]]
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(math.ceil(L / step)))
        for k in range(1, n + 1):
            t = k / float(n)
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def _emit_flower_clump(sc, wx, wz, col_mat, seed):
    """Small flowering shrub: low soil mound + alpha-mask shrub card + colored blossom clusters."""
    gy = sc.ground_y(wx, wz)
    # buried low foliage mound (grounded cylinder core)
    r = 0.55
    flx, fly, flz = sc.to_local(wx, gy - 0.25, wz)
    sc.mesh.add_cylinder_world(flx, fly, flz, flz + 0.68, r, "BotanicalLeafDarkDE", segs=7, cap_top=True)
    # crossed shrub cards
    for k, ang in enumerate((0.0, 1.05, 2.1)):
        ca, sa = math.cos(ang), math.sin(ang)
        c_loc = sc.to_local(wx, gy + 0.42, wz)
        u_vec = (ca, sa, 0.0)
        v_vec = (-sa * 0.5, ca * 0.5, 0.86)
        sc.add_foliage_card(c_loc, u_vec, v_vec, 0.52, 0.48, mat_name="BotanicalLeafMaskDE")
    # colored blossom dots (tiny raised quads facing up/out)
    rng = random.Random(int(seed) * 131 + 7)
    for k in range(5):
        ang = rng.uniform(0, math.tau)
        rr = rng.uniform(0.08, 0.42)
        bx = wx + math.cos(ang) * rr
        bz = wz + math.sin(ang) * rr
        by = gy + rng.uniform(0.46, 0.74)
        sz = 0.11
        pts = [(bx - sz, by, bz - sz), (bx + sz, by, bz - sz), (bx + sz, by, bz + sz), (bx - sz, by, bz + sz)]
        l_pts = [sc.to_local(*p) for p in pts]
        e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1])
        e2 = (l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            l_pts = [l_pts[0], l_pts[3], l_pts[2], l_pts[1]]
        idxs = [sc.mesh.add_vert(*p) for p in l_pts]
        sc.mesh.add_face(idxs, col_mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)


# ---------------------------------------------------------------------------
# West commercial yard details: loading docks, aprons, shutters, hvac, hedges
# ---------------------------------------------------------------------------

def _add_loading_dock(sc, cx, cz, length, depth, yaw_deg, bounds, face_dir=1, bay_nums=None):
    """Cycle 5 loading dock: concrete slab (1.08m high) + steel dock levelers, anti-slip ribs, drooping lips,
    rubber bumpers, pitched steel-post canopy shelters, wheel-guide bollards, painted bay numbers,
    concrete wheel stops & yellow safety lane strips on apron, timber pallets.
    face_dir: +1 = truck face/apron on +Z side, -1 = truck face/apron on -Z side."""
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    hw, hd = length * 0.5, depth * 0.5
    fd = 1.0 if face_dir >= 0 else -1.0

    def w(u, v):
        return (cx + u * ca - v * sa, cz + u * sa + v * ca)

    corners = [w(-hw, -hd), w(hw, -hd), w(hw, hd), w(-hw, hd)]
    for px, pz in corners:
        if not (bounds[0] + 1.0 <= px <= bounds[1] - 1.0 and bounds[2] + 1.0 <= pz <= bounds[3] - 1.0):
            return False
        if sc.is_asphalt(px, pz):
            return False
    gys = [sc.ground_y(px, pz) for px, pz in corners]
    gmax, gmin = max(gys), min(gys)
    deck_y = gmax + 1.08
    c_ccw = _ensure_ccw(corners)
    _emit_horizontal_quad(sc, c_ccw, deck_y, "concrete_conc", upward=True)
    for i in range(4):
        a, b = c_ccw[i], c_ccw[(i + 1) % 4]
        _emit_wall_quad(sc, a, b, gmin - 0.6, deck_y, "concrete_conc", u_scale=0.5, v_scale=0.5)

    front_v = hd * fd  # open apron edge z-offset (signed)
    bays = [-hw * 0.48, hw * 0.48] if length >= 10.0 else [0.0]

    # ---------------- Cycle 5: concrete delivery apron pad in front of dock ----------------
    ap_len = 6.4
    ap_w = length + 0.5
    ap_pts = [
        (cx - ap_w / 2, cz + front_v),
        (cx + ap_w / 2, cz + front_v),
        (cx + ap_w / 2, cz + front_v + fd * ap_len),
        (cx - ap_w / 2, cz + front_v + fd * ap_len),
    ]
    if not any(sc.is_asphalt(qx, qz) for qx, qz in ap_pts):
        _emit_paved_poly(sc, ap_pts, "BrightConcreteDE", lift=0.026)

    # Cycle 8: dark concrete expansion joint lines across the BrightConcreteDE apron (2 longitudinal + 3 transverse
    # grooves, thin quads 0.045m wide hugging local FSB + 0.033m, asphalt-checked per segment).
    def _apron_joint(p0x, p0z, p1x, p1z, jw=0.045):
        dxj, dzj = p1x - p0x, p1z - p0z
        Lj = math.hypot(dxj, dzj)
        if Lj < 0.6:
            return
        uxj, uzj = dxj / Lj, dzj / Lj
        nxj, nzj = -uzj * jw * 0.5, uxj * jw * 0.5
        segs = max(1, int(math.ceil(Lj / 2.4)))
        for si in range(segs):
            t0, t1 = si / float(segs), (si + 1) / float(segs)
            ax, az = p0x + dxj * t0, p0z + dzj * t0
            bx, bz = p0x + dxj * t1, p0z + dzj * t1
            q4 = [(ax - nxj, az - nzj), (ax + nxj, az + nzj), (bx + nxj, bz + nzj), (bx - nxj, bz - nzj)]
            mj_x, mj_z = (ax + bx) * 0.5, (az + bz) * 0.5
            if any(sc.is_asphalt(q[0], q[1]) for q in q4) or sc.is_asphalt(mj_x, mj_z):
                continue
            gys_j = [sc.ground_y(q[0], q[1]) for q in q4]
            if max(gys_j) - min(gys_j) > 0.09:
                continue
            yj = max(gys_j) + 0.033
            _emit_horizontal_quad(sc, q4, yj, "DockJointDE", upward=True)

    def _pt_ap(uu, dd):
        wx = cx + uu * ca - (front_v + fd * dd) * sa
        wz = cz + uu * sa + (front_v + fd * dd) * ca
        return wx, wz
    # longitudinal joints parallel to dock face at d = 2.9 and 5.0
    for _jd in (2.95, 5.05):
        _apron_joint(*_pt_ap(-ap_w / 2 + 0.15, _jd), *_pt_ap(ap_w / 2 - 0.15, _jd))
    # transverse joints across apron at u = -hw*0.5, 0.0, +hw*0.5
    for _ju in (-hw * 0.5, 0.0, hw * 0.5):
        _apron_joint(*_pt_ap(_ju, 0.55), *_pt_ap(_ju, ap_len - 0.25))
    # perimeter expansion border along apron outer edge
    _apron_joint(*_pt_ap(-ap_w / 2 + 0.15, ap_len - 0.14), *_pt_ap(ap_w / 2 - 0.15, ap_len - 0.14), jw=0.06)

    # ---------------- Cycle 5: yellow painted safety lanes & concrete wheel stops ----------------
    for bay_i, bu in enumerate(bays):
        # Yellow lane boundary strips (2 lines flanking each truck bay) on apron
        for su in (bu - 1.42, bu + 1.42):
            for (d0, d1) in ((0.85, 3.45), (3.45, 6.15)):
                za = cz + front_v + fd * d0
                zb = cz + front_v + fd * d1
                x_a, x_b = cx + su - 0.075, cx + su + 0.075
                if any(sc.is_asphalt(px, pz) for px, pz in ((x_a, za), (x_b, za), (x_a, zb), (x_b, zb))):
                    continue
                gy_l = [sc.ground_y(px, pz) for px, pz in ((x_a, za), (x_b, za), (x_b, zb), (x_a, zb))]
                if max(gy_l) - min(gy_l) > 0.11:
                    continue
                yl = max(gy_l) + 0.036
                pts_l = [(x_a, yl, za), (x_b, yl, za), (x_b, yl, zb), (x_a, yl, zb)]
                sc.mesh.add_quad_auto_uv(sc.to_local(*pts_l[0]), sc.to_local(*pts_l[1]),
                                         sc.to_local(*pts_l[2]), sc.to_local(*pts_l[3]),
                                         "YellowSafetyDE", force_up=True, uv_scale=1.0)
        # Concrete wheel stop (1.85m x 0.24m x 0.17m) near outer apron end of bay, two-block / striped
        wz_c = cz + front_v + fd * 5.35
        wx_c = cx + bu
        ws_pts = [(wx_c - 0.95, wz_c - 0.12), (wx_c + 0.95, wz_c - 0.12), (wx_c + 0.95, wz_c + 0.12), (wx_c - 0.95, wz_c + 0.12)]
        if not any(sc.is_asphalt(px, pz) for px, pz in ws_pts):
            gws = [sc.ground_y(px, pz) for px, pz in ws_pts]
            if max(gws) - min(gws) <= 0.10:
                y_ws = max(gws)
                ws_ccw = _ensure_ccw(ws_pts)
                _emit_horizontal_quad(sc, ws_ccw, y_ws + 0.155, "concrete_conc", upward=True)
                for i in range(4):
                    _emit_wall_quad(sc, ws_ccw[i], ws_ccw[(i + 1) % 4], y_ws - 0.08, y_ws + 0.155, "concrete_conc", u_scale=0.5, v_scale=0.5)
                # yellow reflective end bands on wheel stop top
                for e_sx in (-0.78, 0.0, 0.78):
                    bq = [(wx_c + e_sx - 0.11, y_ws + 0.158, wz_c - 0.095), (wx_c + e_sx + 0.11, y_ws + 0.158, wz_c - 0.095),
                          (wx_c + e_sx + 0.11, y_ws + 0.158, wz_c + 0.095), (wx_c + e_sx - 0.11, y_ws + 0.158, wz_c + 0.095)]
                    sc.mesh.add_quad_auto_uv(sc.to_local(*bq[0]), sc.to_local(*bq[1]), sc.to_local(*bq[2]), sc.to_local(*bq[3]),
                                             "YellowSafetyDE", force_up=True, uv_scale=1.0)

    for bay_i, bu in enumerate(bays):
        # 1) Steel dock leveler plate hinged at dock edge (1.45w x 1.55d, steel GalvSteelDE + dark frame)
        lw, ld = 1.45, 1.55
        ly_top = deck_y + 0.025
        p_pts = [(cx + bu - lw / 2 - 0.07, ly_top - 0.012, cz + front_v - fd * ld - fd * 0.07),
                 (cx + bu + lw / 2 + 0.07, ly_top - 0.012, cz + front_v - fd * ld - fd * 0.07),
                 (cx + bu + lw / 2 + 0.07, ly_top - 0.012, cz + front_v + fd * 0.02),
                 (cx + bu - lw / 2 - 0.07, ly_top - 0.012, cz + front_v + fd * 0.02)]
        _emit_horizontal_quad(sc, [(p[0], p[2]) for p in p_pts], ly_top - 0.015, "plinth_dark_de", upward=True)
        lvl_pts = [(cx + bu - lw / 2, ly_top + 0.005, cz + front_v - fd * ld),
                   (cx + bu + lw / 2, ly_top + 0.005, cz + front_v - fd * ld),
                   (cx + bu + lw / 2, ly_top + 0.005, cz + front_v - fd * 0.10),
                   (cx + bu - lw / 2, ly_top + 0.005, cz + front_v - fd * 0.10)]
        _emit_horizontal_quad(sc, [(p[0], p[2]) for p in lvl_pts], ly_top + 0.008, "GalvSteelDE", upward=True)
        for rv in (-1.05, -0.68, -0.30):
            rpts = [(cx + bu - lw / 2 + 0.08, ly_top + 0.012, cz + front_v + fd * rv - 0.035),
                    (cx + bu + lw / 2 - 0.08, ly_top + 0.012, cz + front_v + fd * rv - 0.035),
                    (cx + bu + lw / 2 - 0.08, ly_top + 0.012, cz + front_v + fd * rv + 0.035),
                    (cx + bu - lw / 2 + 0.08, ly_top + 0.012, cz + front_v + fd * rv + 0.035)]
            _emit_horizontal_quad(sc, [(p[0], p[2]) for p in rpts], ly_top + 0.014, "plinth_dark_de", upward=True)
        lip_drop = 0.24
        lip_pts = [(cx + bu - lw / 2 + 0.04, ly_top + 0.002, cz + front_v - fd * 0.10),
                   (cx + bu + lw / 2 - 0.04, ly_top + 0.002, cz + front_v - fd * 0.10),
                   (cx + bu + lw / 2 - 0.04, ly_top + 0.02 - lip_drop, cz + front_v + fd * 0.34),
                   (cx + bu - lw / 2 + 0.04, ly_top + 0.02 - lip_drop, cz + front_v + fd * 0.34)]
        lr = [sc.to_local(*p) for p in lip_pts]
        e1 = (lr[1][0] - lr[0][0], lr[1][1] - lr[0][1], lr[1][2] - lr[0][2])
        e2 = (lr[3][0] - lr[0][0], lr[3][1] - lr[0][1], lr[3][2] - lr[0][2])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            lr = [lr[1], lr[0], lr[3], lr[2]]
        idxs_l = [sc.mesh.add_vert(*p) for p in lr]
        sc.mesh.add_face(idxs_l, "GalvSteelDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        ypts = [(cx + bu - lw / 2 - 0.02, deck_y + 0.016, cz + front_v - fd * 0.16),
                (cx + bu + lw / 2 + 0.02, deck_y + 0.016, cz + front_v - fd * 0.16),
                (cx + bu + lw / 2 + 0.02, deck_y + 0.016, cz + front_v - fd * 0.04),
                (cx + bu - lw / 2 - 0.02, deck_y + 0.016, cz + front_v - fd * 0.04)]
        _emit_horizontal_quad(sc, [(p[0], p[2]) for p in ypts], deck_y + 0.018, "YellowSafetyDE", upward=True)
        # 2) Black rubber dock bumpers flanking the leveler on the truck face
        for sx in (-lw / 2 - 0.22, lw / 2 + 0.22):
            bx = cx + bu + sx
            bz_f = cz + front_v
            _emit_quad_out_hint(sc, [(bx - 0.14, gmax + 0.24, bz_f + fd * 0.16),
                                     (bx + 0.14, gmax + 0.24, bz_f + fd * 0.16),
                                     (bx + 0.14, gmax + 0.76, bz_f + fd * 0.16),
                                     (bx - 0.14, gmax + 0.76, bz_f + fd * 0.16)], "BumperRubberDE", (0, fd))
            _emit_quad_out_hint(sc, [(bx - 0.14, gmax + 0.24, bz_f), (bx - 0.14, gmax + 0.24, bz_f + fd * 0.16),
                                     (bx - 0.14, gmax + 0.76, bz_f + fd * 0.16), (bx - 0.14, gmax + 0.76, bz_f)], "BumperRubberDE", (-1, 0))
            _emit_quad_out_hint(sc, [(bx + 0.14, gmax + 0.24, bz_f), (bx + 0.14, gmax + 0.24, bz_f + fd * 0.16),
                                     (bx + 0.14, gmax + 0.76, bz_f + fd * 0.16), (bx + 0.14, gmax + 0.76, bz_f)], "BumperRubberDE", (1, 0))
            _emit_horizontal_quad(sc, [(bx - 0.14, bz_f), (bx + 0.14, bz_f), (bx + 0.14, bz_f + fd * 0.16), (bx - 0.14, bz_f + fd * 0.16)],
                                  gmax + 0.76, "BumperRubberDE", upward=True)
        # 3) Steel-post dock shelter canopy: 4 posts + sloped roof over leveler
        sh_u0, sh_u1 = bu - lw / 2 - 0.25, bu + lw / 2 + 0.25
        sh_out = 2.45
        can_y_hi, can_y_lo = gmax + 4.35, gmax + 4.12
        for pu in (sh_u0 + 0.07, sh_u1 - 0.07):
            for (pv, py_top) in ((front_v - fd * 0.08, gmax + 4.33), (front_v + fd * sh_out, gmax + 4.14)):
                px, pz = cx + pu, cz + pv
                _emit_bar_3d(sc, (px, gmax - 0.35, pz), (px, py_top, pz), 0.095, "GalvSteelDE")
        rp = [(cx + sh_u0, can_y_hi, cz + front_v - fd * 0.15),
              (cx + sh_u1, can_y_hi, cz + front_v - fd * 0.15),
              (cx + sh_u1, can_y_lo, cz + front_v + fd * sh_out),
              (cx + sh_u0, can_y_lo, cz + front_v + fd * sh_out)]
        lrr = [sc.to_local(*p) for p in rp]
        e1 = (lrr[1][0] - lrr[0][0], lrr[1][1] - lrr[0][1], lrr[1][2] - lrr[0][2])
        e2 = (lrr[3][0] - lrr[0][0], lrr[3][1] - lrr[0][1], lrr[3][2] - lrr[0][2])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            lrr = [lrr[1], lrr[0], lrr[3], lrr[2]]
        idxs_r = [sc.mesh.add_vert(*p) for p in lrr]
        sc.mesh.add_face(idxs_r, "concrete_conc", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        _emit_quad_out_hint(sc, [(cx + sh_u0, can_y_lo - 0.20, cz + front_v + fd * sh_out),
                                 (cx + sh_u1, can_y_lo - 0.20, cz + front_v + fd * sh_out),
                                 (cx + sh_u1, can_y_lo + 0.04, cz + front_v + fd * sh_out),
                                 (cx + sh_u0, can_y_lo + 0.04, cz + front_v + fd * sh_out)], "WhiteAccentDE", (0, fd))
        # Cycle 6: numbered bay plaques per canopy bay (double-bay 10m docks get 1A/1B, 3A/3B ... both bays
        # labeled; 8m docks keep single 2/4). Plaque on canopy fascia + matching horizontal stencil on apron.
        if bay_nums and bay_i < len(bay_nums):
            bnum = bay_nums[bay_i]
            b_label = str(bnum) if len(bays) == 1 else (f"{bnum}A" if bay_i == 0 else f"{bnum}B")
            nm_key = sc.mat_bank.make_shop_sign_tex(b_label, bg_rgb=(26, 86, 168), fg_rgb=(250, 252, 255))
            nw, nh = 0.92, 0.46
            nf_z = cz + front_v + fd * (sh_out + 0.02)
            ny_mid = can_y_lo - 0.06
            bx_c = cx + bu  # centered on the bay's own canopy fascia
            qn = [(bx_c - nw / 2, ny_mid - nh / 2, nf_z),
                  (bx_c + nw / 2, ny_mid - nh / 2, nf_z),
                  (bx_c + nw / 2, ny_mid + nh / 2, nf_z),
                  (bx_c - nw / 2, ny_mid + nh / 2, nf_z)]
            # auto-handedness via _emit_sign_text (reads correctly from the apron side)
            _emit_sign_text(sc, qn[0], qn[1], qn[2], qn[3], nm_key, (0, fd))
            # --- apron concrete stencil: reusable blue/white bay code paint, lying flat ~5.86m out ---
            st_key = nm_key
            st_w, st_h = 1.24, 0.42
            st_c = cz + front_v + fd * 5.86
            # local ground frame for approaching viewer: glyph top toward dock (dir_top), viewer right = (fd, 0)
            _dtx, _dtz = 0.0, -fd
            _rgx, _rgz = fd, 0.0
            _ccx, _ccz = bx_c, st_c
            _sP00 = (_ccx - _rgx * st_w * 0.5 - _dtx * st_h * 0.5, _ccz - _rgz * st_w * 0.5 - _dtz * st_h * 0.5)
            _sP10 = (_ccx + _rgx * st_w * 0.5 - _dtx * st_h * 0.5, _ccz + _rgz * st_w * 0.5 - _dtz * st_h * 0.5)
            _sP11 = (_ccx + _rgx * st_w * 0.5 + _dtx * st_h * 0.5, _ccz + _rgz * st_w * 0.5 + _dtz * st_h * 0.5)
            _sP01 = (_ccx - _rgx * st_w * 0.5 + _dtx * st_h * 0.5, _ccz - _rgz * st_w * 0.5 + _dtz * st_h * 0.5)
            qs = [_sP00, _sP10, _sP11, _sP01]
            _st_pts = list(qs) + [_ccx and (_ccx, _ccz), ((_sP00[0] + _sP10[0]) * 0.5, (_sP00[1] + _sP10[1]) * 0.5),
                                  ((_sP01[0] + _sP11[0]) * 0.5, (_sP01[1] + _sP11[1]) * 0.5)]
            if not any(sc.is_asphalt(px, pz) for px, pz in _st_pts):
                _gy_s = [sc.ground_y(px, pz) for px, pz in qs]
                if max(_gy_s) - min(_gy_s) <= 0.085:
                    _y_st = max(_gy_s) + 0.038
                    _uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
                    _lp = [sc.to_local(q[0], _y_st, q[1]) for q in qs]
                    _e1 = (_lp[1][0] - _lp[0][0], _lp[1][1] - _lp[0][1], _lp[1][2] - _lp[0][2])
                    _e2 = (_lp[3][0] - _lp[0][0], _lp[3][1] - _lp[0][1], _lp[3][2] - _lp[0][2])
                    _upz = _e1[0] * _e2[1] - _e1[1] * _e2[0]
                    if _upz < 0.0:
                        _lp = [_lp[1], _lp[0], _lp[3], _lp[2]]
                        _uvs = [_uvs[1], _uvs[0], _uvs[3], _uvs[2]]
                    _ids = [sc.mesh.add_vert(*p) for p in _lp]
                    sc.mesh.add_face(_ids, st_key, uvs=_uvs, smooth=False)
        # dock curtain side panels
        cur_y0, cur_y1 = gmax + 1.40, gmax + 4.12
        for su, sgn in ((sh_u0 + 0.09, -1.0), (sh_u1 - 0.09, 1.0)):
            cp_ = [(cx + su, cur_y0, cz + front_v + fd * 0.02), (cx + su, cur_y0, cz + front_v + fd * 1.15),
                   (cx + su, cur_y1, cz + front_v + fd * 1.15), (cx + su, cur_y1, cz + front_v + fd * 0.02)]
            _emit_quad_out_hint(sc, cp_, "BumperRubberDE", (sgn, 0))
        # 4) Yellow wheel-guide bollards on apron in front of dock corners
        for su in (sh_u0 - 0.18, sh_u1 + 0.18):
            gx, gz = cx + su, cz + front_v + fd * 2.75
            if not sc.is_asphalt(gx, gz):
                gyg = sc.ground_y(gx, gz)
                lx, ly, lz = sc.to_local(gx, gyg - 0.25, gz)
                sc.mesh.add_cylinder_world(lx, ly, lz, lz + 1.05, 0.072, "YellowSafetyDE", segs=6, cap_top=True)

    # pallet stacks on dock deck
    for pu, pv in ((-hw + 1.1, -hd + 1.0), (hw - 1.3, -hd + 1.2)):
        if abs(pu) > hw - 0.5 or abs(pv) > hd - 0.4:
            continue
        px, pz = cx + pu, cz + pv
        _add_world_box(sc, px - 0.55, px + 0.55, deck_y, deck_y + 0.78, pz - 0.45, pz + 0.45, "FurnDE_Timber", uv_scale=1.0)

    sc.register_collision_box(f"dock_{int(cx)}_{int(cz)}", "structure", cx, cz, length, depth, yaw_deg, gmin, 1.15, footprint_xz=c_ccw)
    return True


def _add_rooftop_skylights_hvac_extras(sc, bld_rec, idx):
    pass


# ---------------------------------------------------------------------------
# Safe placement helpers
# ---------------------------------------------------------------------------

def _is_ok(sc, wx, wz, bounds, pad=0.6):
    x0, x1, z0, z1 = bounds
    return (x0 + pad < wx < x1 - pad and z0 + pad < wz < z1 - pad and not sc.is_asphalt(wx, wz))


def _safe_spot(sc, wx, wz, bounds, pad_off=0.8, radius_check=1.5):
    x0, x1, z0, z1 = bounds
    for rad in (0.0, 0.8, 1.6, 2.6, 3.6):
        for k in range(8 if rad > 0 else 1):
            ang = k * math.pi / 4.0
            cx, cz = wx + rad * math.cos(ang), wz + rad * math.sin(ang)
            if not (x0 + pad_off + radius_check < cx < x1 - pad_off - radius_check and
                    z0 + pad_off + radius_check < cz < z1 - pad_off - radius_check):
                continue
            ok = True
            for r in (0.0, radius_check * 0.6, radius_check):
                for a in range(8):
                    if sc.is_asphalt(cx + r * math.cos(a * math.pi / 4.0), cz + r * math.sin(a * math.pi / 4.0)):
                        ok = False
                        break
                if not ok:
                    break
            if ok:
                return (round(cx, 2), round(cz, 2))
    return None


def _safe_prop(sc, fn, wx, wz, bounds, radius_check=1.6, **kwargs):
    p = _safe_spot(sc, wx, wz, bounds, radius_check=radius_check)
    if p is None:
        return None
    try:
        # Bound MapScene methods (e.g. sc.add_stvo_sign, sc.add_bus_shelter) already receive scene
        if getattr(fn, "__self__", None) is not None:
            return fn(p, **kwargs)
        return fn(sc, p, **kwargs)
    except Exception as e:
        try:
            print(f"[warn] prop {getattr(fn,'__name__',fn)} at {p}: {e}")
        except Exception:
            pass
        return None


def _safe_tree(sc, wx, wz, bounds, placed_trees, species="linden", scale=0.9, yaw=0.0, min_sep=7.2, avoid_fps=None):
    p = _safe_spot(sc, wx, wz, bounds, pad_off=1.6, radius_check=1.5)
    if p is None:
        return False
    if avoid_fps and _pt_in_any_fp(p[0], p[1], avoid_fps, pad=1.0):
        return False
    for tx, tz in placed_trees:
        if math.hypot(p[0] - tx, p[1] - tz) < min_sep:
            return False
    try:
        sc.add_tree(p, species=species, scale=scale, yaw_deg=yaw)
        placed_trees.append(p)
        return True
    except Exception:
        return False


def _scatter_trees(sc, bounds, placed_trees, count, seed, species=("linden", "oak", "birch"), min_sep=7.5, avoid_rects=None, avoid_circles=None, avoid_fps=None):
    rng = random.Random(seed)
    x0, x1, z0, z1 = bounds
    added = 0
    tries = 0
    while added < count and tries < count * 40:
        tries += 1
        wx = rng.uniform(x0 + 4.0, x1 - 4.0)
        wz = rng.uniform(z0 + 4.0, z1 - 4.0)
        if avoid_rects and any(r[0] <= wx <= r[1] and r[2] <= wz <= r[3] for r in avoid_rects):
            continue
        if avoid_circles and any(math.hypot(wx - c[0], wz - c[1]) < c[2] for c in avoid_circles):
            continue
        sp = species[tries % len(species)]
        scv = round(rng.uniform(0.78, 1.05), 2)
        yw = round(rng.uniform(0, 360), 1)
        if avoid_fps and _pt_in_any_fp(wx, wz, avoid_fps, pad=1.4):
            continue
        if _safe_tree(sc, wx, wz, bounds, placed_trees, species=sp, scale=scv, yaw=yw, min_sep=min_sep, avoid_fps=avoid_fps):
            added += 1
    return added


def _hedge_line_ok(sc, safe, rad):
    for i in range(len(safe) - 1):
        ax, az = safe[i]
        bx, bz = safe[i + 1]
        L = math.hypot(bx - ax, bz - az)
        n = max(1, int(math.ceil(L / 0.5)))
        for k in range(n + 1):
            t = k / float(n)
            x, z = ax + (bx - ax) * t, az + (bz - az) * t
            if sc.is_asphalt(x, z):
                return False
            for a in range(8):
                if sc.is_asphalt(x + rad * math.cos(a * math.pi / 4.0), z + rad * math.sin(a * math.pi / 4.0)):
                    return False
    return True


def _try_emit_hedge(sc, safe, seed, height, width, style="privet_trimmed"):
    try:
        sc.add_hedge(safe, height=height, width=width, style=style, seed=seed)
        return True
    except Exception as e:
        print("[warn] hedge:", e)
        return False


def _safe_hedge(sc, pts, bounds, seed, height=1.08, width=0.75, style="privet_trimmed"):
    """Place short trimmed garden hedge; if direct line unsafe, retry shrunk/offset variants."""
    rad = width * 0.5 + 0.55
    ax, az = float(pts[0][0]), float(pts[0][1])
    bx, bz = float(pts[-1][0]), float(pts[-1][1])
    dx, dz = bx - ax, bz - az
    L = math.hypot(dx, dz)
    if L < 1.2:
        return False
    nx, nz = -dz / L, dx / L
    for fac in (1.0, 0.82, 0.64, 0.48):
        for off in (0.0, 0.65, -0.65, 1.3, -1.3):
            mx, mz = (ax + bx) * 0.5 + nx * off, (az + bz) * 0.5 + nz * off
            hx, hz = dx * 0.5 * fac, dz * 0.5 * fac
            cand = [(mx - hx, mz - hz), (mx + hx, mz + hz)]
            safe = []
            ok = True
            for x, z in cand:
                p = _safe_spot(sc, x, z, bounds, radius_check=1.25)
                if p is None:
                    ok = False
                    break
                safe.append(p)
            if not ok:
                continue
            if not _hedge_line_ok(sc, safe, rad):
                continue
            return _try_emit_hedge(sc, safe, seed + int(off * 10), height, width, style)
    return False


def _emit_driveway_apron(sc, cx, cz, width, length, yaw_rad, mat="ConcretePadDE", lift=0.024):
    """Cheap single-quad driveway apron hugging FSB with 4 buried skirt walls (grounded)."""
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
    hw, hl = width * 0.5, length * 0.5

    def P(u, v):
        return (cx + u * ca - v * sa, cz + u * sa + v * ca)
    corners = [P(-hw, -hl), P(hw, -hl), P(hw, hl), P(-hw, hl)]
    x0b, x1b, z0b, z1b = WORLD_BOUNDS
    for px, pz in corners + [(cx, cz)]:
        if not (x0b + 0.3 <= px <= x1b - 0.3 and z0b + 0.3 <= pz <= z1b - 0.3):
            return False
        if sc.is_asphalt(px, pz):
            return False
    # check edge midpoints too
    for i in range(4):
        q0, q1 = corners[i], corners[(i + 1) % 4]
        mx, mz = (q0[0] + q1[0]) * 0.5, (q0[1] + q1[1]) * 0.5
        if sc.is_asphalt(mx, mz):
            return False
    gys = [sc.ground_y(px, pz) for px, pz in corners]
    gmax = max(gys)
    ys = [gmax + lift] * 4
    # top quad (upward)
    tp = [(corners[i][0], ys[i], corners[i][1]) for i in range(4)]
    lt = [sc.to_local(*p) for p in tp]
    e1x, e1y = lt[1][0] - lt[0][0], lt[1][1] - lt[0][1]
    e2x, e2y = lt[3][0] - lt[0][0], lt[3][1] - lt[0][1]
    if e1x * e2y - e1y * e2x < 0.0:
        lt = [lt[0], lt[3], lt[2], lt[1]]
        tp = [tp[0], tp[3], tp[2], tp[1]]
    idxs = [sc.mesh.add_vert(*p) for p in lt]
    sc.mesh.add_face(idxs, mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    # 4 skirt quads down 0.50m (forms grounded closed curb-like slab)
    sk = 0.52
    for i in range(4):
        a = tp[i]; b = tp[(i + 1) % 4]
        q = [(a[0], a[1], a[2]), (b[0], b[1], b[2]),
             (b[0], b[1] - sk, b[2]), (a[0], a[1] - sk, a[2])]
        # sides face outward; winding doesn't matter much for lighting but do outward hint
        nx, nz = 0.0, 0.0
        idxs = [sc.mesh.add_vert(*sc.to_local(*p)) for p in q]
        sc.mesh.add_face(idxs, mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    return True


def _pt_in_any_fp(x, z, bld_fps, pad=0.0):
    for fp, _a, _bt in bld_fps:
        if pad > 0.0:
            tx, tz = _poly_centroid(fp)
            in_p = _pt_in_poly_early((x, z), _shrink_toward(fp, 1.0 + pad / max(1.0, math.hypot(x - tx, z - tz))))
        else:
            in_p = _pt_in_poly_early((x, z), fp)
        if in_p:
            return True
    return False


def _emit_bin_shed_bin(sc, wx, wz, yaw_rad, body_mat="BinGreenDE", lid_mat="BumperRubberDE"):
    """Grounded German wheelie bin (0.60w x 0.68d x 1.04h) with colour-coded lid + 2 wheels + handle.
    Cycle 7: brighter body/lid colours and slightly larger scale for street/overview visibility."""
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
    probes = [(0.0, 0.0), (0.38, 0.44), (0.38, -0.44), (-0.38, 0.44), (-0.38, -0.44)]
    for du, dv in probes:
        if sc.is_asphalt(wx + du * ca - dv * sa, wz + du * sa + dv * ca):
            return False
    gy = sc.ground_y(wx, wz)
    _emit_oriented_prism(sc, wx, wz, 0.58, 0.66, yaw_rad, gy + 0.07, gy + 0.88, body_mat, cap_top=True, skirt=0.02)
    _emit_oriented_prism(sc, wx, wz, 0.64, 0.72, yaw_rad, gy + 0.88, gy + 0.99, lid_mat, cap_top=True)
    # raised lid lip + rear handle bar
    _emit_oriented_prism(sc, wx, wz, 0.66, 0.12, yaw_rad, gy + 0.992, gy + 1.04, lid_mat, cap_top=True)
    fx = wx + ca * 0.365
    fz = wz + sa * 0.365
    _emit_oriented_prism(sc, fx, fz, 0.54, 0.06, yaw_rad, gy + 0.82, gy + 0.90, "GalvSteelDE", cap_top=False)
    # two wheels at rear bottom (touching ground)
    for s_w in (-0.23, 0.23):
        wwx = wx - ca * 0.31 - sa * s_w
        wwz = wz - sa * 0.31 + ca * s_w
        _emit_bar_3d(sc, (wwx - sa * 0.048, gy + 0.09, wwz + ca * 0.048),
                     (wwx + sa * 0.048, gy + 0.09, wwz - ca * 0.048), 0.18, "BumperRubberDE")
    return True


def _add_plot_gardens(sc, bounds, placed_trees, stats, seed, max_hedges=5, max_aprons=6, max_trees=5, max_gates=4, max_bins=0):
    """Front-yard garden hedges, driveway aprons, plot-level mixed-species native trees,
    and residential front-garden gate posts / letterbox pillars / wheelie bins (all strictly off asphalt)."""
    bld_fps = stats.get("bld_fps") or []
    if not bld_fps:
        return
    rng = random.Random(seed)
    # candidates: residential-ish footprints with decent street edge length
    cands = []
    for fp, area, bt in bld_fps:
        if area < 12.0 or area > 260.0:
            continue
        if bt in ("retail", "commercial", "industrial", "warehouse", "civic", "fire_station",
                  "garage", "garages", "carport", "roof"):
            continue
        n = len(fp)
        lens = [math.hypot(fp[(i + 1) % n][0] - fp[i][0], fp[(i + 1) % n][1] - fp[i][1]) for i in range(n)]
        mx_i = max(range(n), key=lambda i: lens[i])
        if lens[mx_i] < 5.2:
            continue
        cands.append((fp, area, mx_i, lens[mx_i]))
    if not cands:
        return
    rng.shuffle(cands)
    n_hed = n_apr = n_tr = 0
    n_gates = [0]
    n_bins = [0]
    tree_species = ("linden", "oak", "birch", "conifer", "broadleaf", "linden", "oak")
    for (fp, area, mi, Lm) in cands:
        if n_hed >= max_hedges and n_apr >= max_aprons and n_tr >= max_trees and n_gates[0] >= max_gates and n_bins[0] >= max_bins:
            break
        n = len(fp)
        # pick the best street-facing edge: probe asphalt 1.5..9m outward
        best_e = None
        for i in range(n):
            a, b = fp[i], fp[(i + 1) % n]
            fr = _face_frame(a, b)
            L = fr["L"]
            if L < 4.6:
                continue
            for dm in (1.6, 2.8, 4.2, 6.0, 8.0):
                mxp = a[0] + (b[0] - a[0]) * 0.5 + fr["nx"] * dm
                mzp = a[1] + (b[1] - a[1]) * 0.5 + fr["nz"] * dm
                if sc.is_asphalt(mxp, mzp):
                    best_e = (i, fr, dm)
                    break
            if best_e is not None:
                break
        if best_e is None:
            i = mi
            best_e = (i, _face_frame(fp[i], fp[(i + 1) % n]), 7.5)
        ei, fr, street_d = best_e
        L = fr["L"]
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        p0x, p0z = fr["p0"]

        def P(u, d):
            return (p0x + ux * u + nx * d, p0z + uz * u + nz * d)
        # ---- driveway apron on one half of street edge ----
        if n_apr < max_aprons and street_d >= 3.4 and L >= 5.5:
            side = 1.0 if (n_apr + int(seed)) % 2 == 0 else -1.0
            u_c = L * (0.74 if side > 0 else 0.26)
            length_ap = min(4.8, street_d - 1.2)
            if length_ap >= 2.4:
                c_ap = P(u_c, 0.75 + length_ap * 0.5)
                # check outside all building footprints (sample 5 pts)
                clear = True
                for du, dd in ((-1.35, 0.0), (1.35, 0.0), (0.0, 0.0), (0.0, 1.3), (0.0, -1.3)):
                    qx, qz = P(u_c + du, 0.85 + length_ap * 0.5 + dd)
                    if _pt_in_any_fp(qx, qz, bld_fps, pad=0.4):
                        clear = False
                        break
                    if sc.is_asphalt(qx, qz):
                        clear = False
                        break
                if clear:
                    # yaw of apron length direction = outward normal direction (nx,nz)
                    yaw_ap = math.atan2(nz, nx)
                    # our apron rect uses width along local u (perpendicular to length axis v): v axis = (ca,sa)=(nx,nz)
                    if _emit_driveway_apron(sc, c_ap[0], c_ap[1], 2.65, length_ap, yaw_ap):
                        n_apr += 1
        # ---- trimmed front-yard hedge parallel to street edge on the other half ----
        if n_hed < max_hedges and L >= 5.0:
            side = -1.0 if (n_hed + int(seed)) % 2 == 0 else 1.0
            h_c = L * (0.26 if side > 0 else 0.74)
            hl = min(2.7, L * 0.26)
            for hd in (0.85, 1.45, 2.1, 2.8):
                if hd > street_d - 0.8:
                    break
                a_pt = P(h_c - hl, hd)
                b_pt = P(h_c + hl, hd)
                # ensure outside building fps at both ends + middle (with hedge radius 0.45m -> sample pts)
                ok = True
                for t in (0.0, 0.25, 0.5, 0.75, 1.0):
                    qx = a_pt[0] + (b_pt[0] - a_pt[0]) * t
                    qz = a_pt[1] + (b_pt[1] - a_pt[1]) * t
                    if sc.is_asphalt(qx, qz) or _pt_in_any_fp(qx, qz, bld_fps, pad=0.5):
                        ok = False
                        break
                if not ok:
                    continue
                if _safe_hedge(sc, [a_pt, b_pt], WORLD_BOUNDS, seed=seed * 7 + n_hed * 53 + int(hd * 10),
                               height=1.02 + 0.06 * (n_hed % 3), width=0.72, style="privet_trimmed"):
                    n_hed += 1
                    break
        # ---- plot-level native tree (mixed species) in front/side yard ----
        if n_tr < max_trees:
            for (tu_frac, td) in ((0.12, 1.9), (0.88, 1.9), (0.50, 2.6), (0.25, 3.0), (0.75, 3.0)):
                tx, tz = P(L * tu_frac, td)
                if _pt_in_any_fp(tx, tz, bld_fps, pad=1.6):
                    continue
                sp = tree_species[(n_tr + int(seed)) % len(tree_species)]
                if _safe_tree(sc, tx, tz, bounds, placed_trees, species=sp,
                              scale=round(rng.uniform(0.76, 0.96), 2), yaw=(int(tx * 23 + tz * 7) % 360),
                              min_sep=7.2, avoid_fps=bld_fps):
                    n_tr += 1
                    break
        # ---- Cycle 5: residential front-garden gate post + letterbox pillar near driveway/hedge ----
        # Placed only on asphalt-free clear ground at the street-facing edge, outside all building footprints.
        if n_gates[0] < max_gates:
            for (gu_frac, gd) in ((0.50, 0.70), (0.42, 0.85), (0.58, 0.85)):
                gx, gz = P(L * gu_frac, gd)
                if sc.is_asphalt(gx, gz) or _pt_in_any_fp(gx, gz, bld_fps, pad=0.45):
                    continue
                if any(sc.is_asphalt(gx + 0.35 * math.cos(a * math.pi / 4), gz + 0.35 * math.sin(a * math.pi / 4)) for a in range(8)):
                    continue
                if n_gates[0] % 2 == 0:
                    _emit_housing_gate_post(sc, gx, gz, 0.0, h=1.12, mat="GalvSteelDE")
                else:
                    _emit_mailbox_pillar(sc, gx, gz, h=1.08)
                n_gates[0] += 1
                break
        # ---- Cycle 6: second mailbox / gate post paired on some plots + wheelie bins near driveway head ----
        if n_gates[0] < max_gates and n_gates[0] % 2 == 0:
            for (gu_frac, gd) in ((0.64, 0.72), (0.36, 0.72)):
                gx, gz = P(L * gu_frac, gd)
                if sc.is_asphalt(gx, gz) or _pt_in_any_fp(gx, gz, bld_fps, pad=0.45):
                    continue
                if any(sc.is_asphalt(gx + 0.35 * math.cos(a * math.pi / 4), gz + 0.35 * math.sin(a * math.pi / 4)) for a in range(8)):
                    continue
                _emit_housing_gate_post(sc, gx, gz, math.atan2(uz, ux), h=1.08, mat="GalvSteelDE")
                n_gates[0] += 1
                break
        if n_bins[0] < max_bins:
            _bin_styles = (
                ("BinGreenDE", "BinGreenDE"),
                ("BinBlueDE", "BinBlueDE"),
                ("BinDarkDE", "YellowSafetyDE"),
                ("BinGreenDE", "YellowSafetyDE"),
                ("BinBlueDE", "BinDarkDE"),
            )
            for (bu_frac, bd, byaw_add) in ((0.84, 0.86, 0.0), (0.16, 0.86, math.pi * 0.5), (0.58, 1.30, 0.0),
                                            (0.40, 1.30, math.pi), (0.72, 1.65, 0.0), (0.26, 1.65, math.pi * 0.5)):
                bx_b, bz_b = P(L * bu_frac, bd)
                if sc.is_asphalt(bx_b, bz_b) or _pt_in_any_fp(bx_b, bz_b, bld_fps, pad=0.55):
                    continue
                if all(not sc.is_asphalt(bx_b + 0.50 * math.cos(a * math.pi / 4), bz_b + 0.50 * math.sin(a * math.pi / 4)) for a in range(8)):
                    _byaw = math.atan2(nz, nx) + byaw_add
                    _bmat, _lmat = _bin_styles[n_bins[0] % len(_bin_styles)]
                    if _emit_bin_shed_bin(sc, bx_b, bz_b, _byaw, body_mat=_bmat, lid_mat=_lmat):
                        n_bins[0] += 1
                        break


def _safe_curb(sc, pts, bounds):
    safe = []
    for x, z in pts:
        p = _safe_spot(sc, x, z, bounds, radius_check=1.2)
        if p is None:
            return
        safe.append(p)
    try:
        sc.add_curb_ribbon(safe, curb_h=0.12, width=0.18, skirt_depth=0.30,
                           style="granite_de", guard_asphalt=True)
    except Exception:
        pass


def _safe_sidewalk(sc, pts, bounds, side=1, width=1.9):
    safe = []
    for x, z in pts:
        p = _safe_spot(sc, x, z, bounds, radius_check=2.2)
        if p is None:
            return
        safe.append(p)
    try:
        sc.add_sidewalk(safe, side=side, width=width, curb_h=0.12,
                        paver="concrete_block_de", sett_gutter=0.20)
    except Exception:
        pass


def _safe_crosswalk(sc, p0, p1, width=3.0, style="zebra"):
    """Add an RM_ZebraStripeDE crosswalk lying flush (+0.018 m) on GN_ASPHALT (exempt from road_hits)."""
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 3.0:
        return
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    W = float(width)
    bar_w = 0.50
    gap = 0.50
    margin = max(0.25, (L - 5.0) * 0.18)
    usable = L - 2.0 * margin
    n_bars = max(3, int(usable / (bar_w + gap)))
    pitch = usable / n_bars
    for b in range(n_bars):
        uc = margin + (b + 0.5) * pitch
        ua, ub = max(0.02, uc - bar_w * 0.25), min(L - 0.02, uc + bar_w * 0.25)
        va, vb = -W * 0.5, W * 0.5
        w_pts = [
            (x0 + ux * ua + vx * va, z0 + uz * ua + vz * va),
            (x0 + ux * ua + vx * vb, z0 + uz * ua + vz * vb),
            (x0 + ux * ub + vx * vb, z0 + uz * ub + vz * vb),
            (x0 + ux * ub + vx * va, z0 + uz * ub + vz * va),
        ]
        l_pts = []
        road_ys = []
        ground_ys = []
        for wx, wz in w_pts:
            ry = sc.fsb.surface_y(wx, wz, mode="road")
            gy = sc.fsb.surface_y(wx, wz, mode="max_ground")
            road_ys.append(ry)
            ground_ys.append(gy)
            l_pts.append(sc.to_local(wx, ry + 0.018, wz))
        if (max(road_ys) - min(ground_ys)) > 0.028:
            continue
        if (max(road_ys) - min(road_ys)) > 0.020:
            lift_y = max(road_ys) + 0.018
            if lift_y - min(road_ys) > 0.038:
                continue
            l_pts = [sc.to_local(wx, lift_y, wz) for wx, wz in w_pts]
        e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1])
        e2 = (l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1])
        if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
            pts = l_pts
        else:
            pts = [l_pts[0], l_pts[3], l_pts[2], l_pts[1]]
        idxs = [sc.mesh.add_vert(*p) for p in pts]
        sc.mesh.add_face(idxs, "RM_ZebraStripeDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)


def _safe_lamps(sc, pts, bounds, spacing=32.0, height=8.0):
    """Place streetlamps only at individually asphalt-verified stations along the polyline
    (never resample across unsafe road edges where base collars would intrude onto asphalt)."""
    if len(pts) < 2:
        return
    # Resample polyline into stations at spacing intervals
    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    total = cum[-1]
    n_l = max(1, int(math.floor(total / spacing)))
    stations = []
    for k in range(n_l + 1):
        st = k * (total / max(1, n_l))
        for i in range(len(pts) - 1):
            if cum[i] <= st <= cum[i + 1] or i == len(pts) - 2:
                seg = max(1e-6, cum[i + 1] - cum[i])
                t = max(0.0, min(1.0, (st - cum[i]) / seg))
                stations.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t,
                                 pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t))
                break
    for sx, sz in stations:
        p = _safe_spot(sc, sx, sz, bounds, radius_check=1.6)
        if p is None:
            continue
        try:
            sc.add_lamp_row([p], spacing=spacing, style="de_galv_led", min_dedup_m=18.0, height=height)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Per-sub-block detail functions
# ---------------------------------------------------------------------------

def _details_w1(sc, bounds, placed_trees, stats):
    # W1: West commercial / industrial strip x 9600..9845
    _safe_crosswalk(sc, (9660.0, -6952.0), (9660.0, -6920.0), width=3.0)
    _safe_crosswalk(sc, (9700.0, -6820.0), (9732.0, -6820.0), width=2.8)
    _safe_curb(sc, [(9640.0, -6868.0), (9640.0, -6824.0)], bounds)
    _safe_sidewalk(sc, [(9652.0, -6944.0), (9652.0, -6894.0)], bounds, side=1, width=1.9)

    # Cycle 5/6: relocated loading docks & delivery aprons — all 8 docks sit on verified clear exterior
    # ground adjacent to their hall facades. Cycle 6 adds per-canopy bay labels (1A/1B..8A/8B), apron stencils,
    # fleet-liveried delivery vans and grounded timber pallet carts on the forecourts.
    # (cx, cz, L, D, face_dir, [bay numbers], [van bay offsets])
    dock_defs = [
        (9697.0, -6958.0, 10.0, 5.0, -1, [1], [-2.45]),      # EDEKA Kiessling
        (9712.0, -6936.0, 8.0, 4.8, -1, [2], [0.0]),         # EDEKA Getraenkemarkt
        (9664.0, -6761.0, 10.0, 5.0, +1, [3], [-2.45]),      # Rogowski Holz yard
        (9742.0, -6799.0, 8.0, 4.8, +1, [4], [0.0]),         # Loeer Keramik
        (9805.0, -6753.0, 10.0, 5.0, +1, [5], [-2.45]),      # Lagerhalle Nord
        (9772.0, -6727.0, 10.0, 5.0, -1, [6], [+2.45]),      # SMA Geb 67
        (9691.0, -6742.0, 10.0, 5.0, -1, [7], [-2.45]),      # SMA Geb 90
        (9665.0, -7030.0, 10.0, 5.0, +1, [8], [+2.45]),      # Gebaeude 11
    ]
    for cx, cz, L, D, fdir, bnums, _ in dock_defs:
        _add_loading_dock(sc, cx, cz, L, D, 0.0, bounds, face_dir=fdir, bay_nums=bnums)

    # Cycle 6 fleet liveries per dock (white van + colored waist stripe + side/rear brand panel)
    def _livery_for(bnum):
        return _fleet_livery(sc, bnum)

    # Grounded commercial delivery vans backed cleanly to dock levelers (wheel_sink=0, road_hits=0)
    for cx, cz, L, D, fdir, bnums, van_bus in dock_defs:
        if not van_bus:
            continue
        hd = D * 0.5
        yaw_rad = (math.pi / 2.0) if fdir > 0 else (-math.pi / 2.0)
        for bu in van_bus:
            vx = cx + bu
            vz = cz + fdir * (hd + 0.28 + 2.47)
            # verify all 4 corners off asphalt before placing
            ux, uz = math.cos(yaw_rad), math.sin(yaw_rad)
            vxr, vzr = -uz, ux
            cs = [(vx + su * ux * 2.5 + sv * vxr * 1.05, vz + su * uz * 2.5 + sv * vzr * 1.05)
                  for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            if any(sc.is_asphalt(px, pz) for px, pz in cs):
                continue
            _emit_delivery_van(sc, vx, vz, yaw_rad, body_mat="VanBodyWhiteDE", livery=_livery_for(bnums[0] if bnums else None))
            sc.register_collision_box(f"van_{int(vx)}_{int(vz)}", "vehicle", vx, vz, 5.0, 2.1,
                                      math.degrees(yaw_rad), sc.ground_y(vx, vz), 2.15)

    # Cycle 6: grounded pallet carts staged on dock forecourts (clear of yellow lane lines, stencils, vans, buildings)
    for (_pcx, _pcz, _pyaw, _pload) in (
        (9691.2, -6966.0, 0.22, True),    # D1 EDEKA bay 1B apron edge
        (9660.4, -6754.2, -0.15, True),   # D3 Rogowski Holz bay 3A
        (9809.2, -6745.8, 0.10, True),    # D5 Lagerhalle bay 5B
        (9660.8, -7022.8, 0.05, True),    # D8 Gebaeude 11 bay 8A
    ):
        _emit_pallet_cart(sc, _pcx, _pcz, _pyaw, loaded=_pload, stacked=True)

    # Clear concrete delivery pads remaining near service lanes (old interior pads removed)
    for rect in [
        [(9688.0, -6972.0), (9708.0, -6972.0), (9708.0, -6964.5), (9688.0, -6964.5)],
        [(9728.0, -6849.5), (9756.0, -6849.5), (9756.0, -6844.0), (9728.0, -6844.0)],
    ]:
        _emit_paved_poly(sc, rect, "BrightConcreteDE", lift=0.024)

    # Interior retail parking bay
    for pts, bays, ang in [([(9696.0, -6964.0), (9736.0, -6964.0)], 5, 90)]:
        safe = [_safe_spot(sc, x, z, bounds, radius_check=2.0) for x, z in pts]
        if all(safe):
            try:
                sc.add_parking_bay(safe, bays=bays, angle_deg=ang, surface="cobble_cool_de", with_cars=False, depth=4.8)
            except Exception:
                pass

    # Perimeter hedges (short asphalt-verified)
    _safe_hedge(sc, [(9669.1, -6962.0), (9682.9, -6954.0)], bounds, seed=91, height=1.05)
    _safe_hedge(sc, [(9772.0, -6836.0), (9786.0, -6836.0)], bounds, seed=92, height=1.08)
    _safe_hedge(sc, [(9784.0, -6738.0), (9804.0, -6738.0)], bounds, seed=94, height=1.05)

    # Street furniture
    _safe_prop(sc, furniture_de.add_german_park_bench, 9688.0, -7014.0, bounds, radius_check=1.3, yaw=0.0, length=1.8)
    _safe_prop(sc, furniture_de.add_hex_concrete_planter, 9685.8, -7017.2, bounds, radius_check=1.1, yaw=0.0, with_shrub=True, seed=11)
    _safe_prop(sc, furniture_de.add_stvo_bollard, 9658.0, -6952.0, bounds, radius_check=0.7, yaw=0.0, style="drop_post")
    _safe_prop(sc, furniture_de.add_stvo_bollard, 9663.0, -6952.0, bounds, radius_check=0.7, yaw=0.0, style="drop_post")
    _safe_prop(sc, furniture_de.add_deutsche_post_box, 9720.0, -6934.0, bounds, radius_check=1.0, yaw=0.0)
    _safe_prop(sc, furniture_de.add_parking_meter_de, 9694.0, -6962.0, bounds, radius_check=0.9, yaw=0.0, with_solar=True)
    # Glass recycling bank near EDEKA parking / service road
    _safe_prop(sc, furniture_de.add_glass_recycling_bank, 9650.0, -7016.0, bounds, radius_check=2.4, yaw=0.0)

    _safe_lamps(sc, [(9650.0, -6948.0), (9650.0, -6894.0), (9650.0, -6840.0)], bounds, spacing=30.0)
    for pos, yaw, code in [((9654.0, -6952.0), 0.0, "Z205"), ((9702.0, -6822.0), 90.0, "Z274-30")]:
        _safe_prop(sc, sc.add_stvo_sign, pos[0], pos[1], bounds, radius_check=0.8, yaw=yaw, code=code, height=2.2)

    _scatter_trees(sc, bounds, placed_trees, count=22, seed=4101, species=("linden", "oak", "birch"), min_sep=8.0,
                   avoid_fps=stats.get("bld_fps"))


def _details_w2(sc, bounds, placed_trees, stats):
    # W2: West retail / Gruenstrasse streetscape x 9845..10100
    # Gruenstrasse hero streetscape around camera (9956.7,-7137.1)
    _details_grunstrasse(sc, bounds, placed_trees, stats)

    # Lidl supermarket parking & loading detail (ctr 9870.6,-7113.9)
    # Side delivery apron near Lidl side (verified non-asphalt)
    _emit_paved_poly(sc, [(9880.0, -7116.0), (9894.0, -7116.0), (9894.0, -7104.0), (9880.0, -7104.0)], "BrightConcreteDE", lift=0.024)
    # Rooftop skylight/HVAC on Lidl (Lidl is built by GT loop with override height; add extra fascia & skylights)
    # Signage fascia on Lidl south/yaw face: find safe face center near (9871,-7114)
    lidl_sign = sc.mat_bank.make_shop_sign_tex("LIDL", bg_rgb=(0, 82, 170), fg_rgb=(246, 210, 22))
    _add_facade_sign(sc, 9870.6, -7110.4, 0.0, 53.0, 9.0, 4.2, 1.15, lidl_sign, bounds)
    # EDEKA signs
    edeka_sign = sc.mat_bank.make_shop_sign_tex("EDEKA", bg_rgb=(210, 28, 28), fg_rgb=(250, 250, 248))
    _add_facade_sign(sc, 10029.8, -6928.0, 0.0, 42.0, 12.5, 4.6, 1.15, edeka_sign, bounds)
    lsk_sign = sc.mat_bank.make_shop_sign_tex("LSK LINDNER", bg_rgb=(24, 42, 82), fg_rgb=(245, 247, 250))
    _add_facade_sign(sc, 10058.8, -6988.0, 0.0, 22.0, 9.5, 3.8, 1.05, lsk_sign, bounds)
    g50_sign = sc.mat_bank.make_shop_sign_tex("G50", bg_rgb=(40, 44, 50), fg_rgb=(245, 200, 30))
    _add_facade_sign(sc, 10075.0, -7068.0, 0.0, 30.0, 9.5, 3.8, 1.05, g50_sign, bounds)

    # Delivery apron / loading docks at LSK rear & G50 side — Cycle 5 relocated to verified clear
    # exterior ground (old sites overlapped hall footprints).
    _add_loading_dock(sc, 9995.0, -6963.0, 10.0, 5.0, 0.0, bounds, face_dir=+1, bay_nums=[9])
    _add_loading_dock(sc, 10087.0, -6999.0, 10.0, 5.0, 0.0, bounds, face_dir=-1, bay_nums=[10])
    # backed delivery vans at LSK and G50 docks (Cycle 6: fleet liveries)
    for (vbnx, vbcz, vdir, _vl) in ((9992.55, -6957.75, +1, (9,)),
                                     (10084.55, -7004.25, -1, (10,))):
        yaw_rad = (math.pi / 2.0) if vdir > 0 else (-math.pi / 2.0)
        ux, uz = math.cos(yaw_rad), math.sin(yaw_rad)
        vxr, vzr = -uz, ux
        cs = [(vbnx + su * ux * 2.5 + sv * vxr * 1.05, vbcz + su * uz * 2.5 + sv * vzr * 1.05)
              for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        if not any(sc.is_asphalt(px, pz) for px, pz in cs):
            _lkey = _fleet_livery(sc, _vl[0])
            _emit_delivery_van(sc, vbnx, vbcz, yaw_rad, body_mat="VanBodyWhiteDE", livery=_lkey)
            sc.register_collision_box(f"van_{int(vbnx)}_{int(vbcz)}", "vehicle", vbnx, vbcz, 5.0, 2.1,
                                      math.degrees(yaw_rad), sc.ground_y(vbnx, vbcz), 2.15)
    # Cycle 6: grounded pallet carts on W2 forecourts (LSK bay 9B + G50 bay 10A)
    for (_pcx, _pcz, _pyaw, _pload) in ((9989.4, -6955.6, 0.18, True),
                                         (10081.4, -7006.0, -0.12, True)):
        _emit_pallet_cart(sc, _pcx, _pcz, _pyaw, loaded=_pload, stacked=True)

    # SMA bus stop (fsb stop around 9694.8,-7027.7) & side crosswalks
    _safe_prop(sc, furniture_de.add_nvv_stop_pylon, 9696.0, -7024.0, bounds, radius_check=0.9, yaw=0.0)
    _safe_prop(sc, furniture_de.add_nvv_stop_pylon, 9708.0, -7030.0, bounds, radius_check=0.9, yaw=180.0)
    _safe_prop(sc, sc.add_bus_shelter, 9690.8, -7015.2, bounds, radius_check=3.0, yaw=0.12, bays=2, style="de_glass_dark")
    _safe_crosswalk(sc, (9988.0, -6778.0), (9988.0, -6746.0), width=3.0)

    # Short perimeter hedges around retail lot edges
    _safe_hedge(sc, [(9912.0, -6992.0), (9928.0, -6992.0)], bounds, seed=93, height=1.05)
    _safe_hedge(sc, [(9982.0, -7088.0), (9982.0, -7072.0)], bounds, seed=95, height=1.02)
    _safe_hedge(sc, [(10070.0, -7102.0), (10084.0, -7102.0)], bounds, seed=96, height=1.05)

    # Retail kerbside parking bay (safe spots)
    for pts, bays, ang in [([(9920.0, -7002.0), (9954.0, -7002.0)], 5, 90)]:
        safe = [_safe_spot(sc, x, z, bounds, radius_check=2.0) for x, z in pts]
        if all(safe):
            try:
                sc.add_parking_bay(safe, bays=bays, angle_deg=ang, surface="cobble_cool_de", with_cars=False, depth=4.8)
            except Exception:
                pass

    _safe_lamps(sc, [(10000.0, -6952.0), (10000.0, -6900.0), (10000.0, -6848.0)], bounds, spacing=32.0)
    for pos, yaw, code in [((9998.0, -6766.0), 0.0, "Z205"), ((9938.0, -7078.0), 270.0, "Z274-30")]:
        _safe_prop(sc, sc.add_stvo_sign, pos[0], pos[1], bounds, radius_check=0.8, yaw=yaw, code=code, height=2.2)

    # Keep scatter trees out of the Gruenstrasse hero streetscape corridor & hall/planting strip so
    # the bright silver hall, fence, flowering bed and NVV (H) pole remain clearly visible in sv_commons_01.
    corridor_avoid = []
    cam_x, cam_z = 9956.71, -7137.09
    hdg_rad = math.radians(118.34)
    fx, fz = math.sin(hdg_rad), -math.cos(hdg_rad)
    for step in range(0, 48, 4):
        corridor_avoid.append((cam_x + fx * step, cam_z + fz * step, 6.5))
    rect_avoid = [
        (9946.0, 9984.0, -7144.0, -7104.0),   # Gruenstrasse sidewalk/planting/fence/hall strip
        (9956.0, 9982.0, -7134.0, -7114.0),   # silver hall + planting bed foreground
    ]
    _scatter_trees(sc, bounds, placed_trees, count=20, seed=4201, species=("linden", "oak", "birch"), min_sep=8.0,
                   avoid_rects=rect_avoid, avoid_circles=corridor_avoid)


def _add_facade_sign(sc, cx, cz, _pad, yaw_deg, width, height, y0_abs_rel, sign_mat, bounds):
    """Attach a flat shop sign quad to a facade: anchored at world (cx, cz), facing yaw_deg,
    bottom at local ground_y + y0_abs_rel. Skips if anchor is asphalt or outside bounds."""
    x0, x1, z0, z1 = bounds
    if not (x0 + 1.0 < cx < x1 - 1.0 and z0 + 1.0 < cz < z1 - 1.0):
        return False
    if sc.is_asphalt(cx, cz):
        return False
    gy = sc.ground_y(cx, cz)
    y0 = gy + y0_abs_rel
    y1 = y0 + height
    # simple coarse clearance check: ensure quad corners don't land on asphalt
    rad = math.radians(yaw_deg)
    # facing direction normal = (cos, sin)? use r15 hint: choose normal along sign plane
    tx, tz = math.cos(rad), -math.sin(rad)
    nx, nz = math.sin(rad), math.cos(rad)
    hw = width * 0.5
    c0 = (cx - tx * hw, y0, cz - tz * hw)
    c1 = (cx + tx * hw, y0, cz + tz * hw)
    c2 = (cx + tx * hw, y1, cz + tz * hw)
    c3 = (cx - tx * hw, y1, cz - tz * hw)
    for px, py, pz in (c0, c1, c2, c3):
        if not (x0 + 0.2 < px < x1 - 0.2 and z0 + 0.2 < pz < z1 - 0.2):
            return False
        if sc.is_asphalt(px, pz):
            return False
    # Cycle 6: always route flat facade signs through _emit_sign_text so text reads left->right
    # for a viewer on the +normal side (fixes mirrored LIDL/EDEKA/LSK/G50 fascia lettering).
    _emit_sign_text(sc, c0, c1, c2, c3, sign_mat, (nx, nz))
    return True


def _details_c1(sc, bounds, placed_trees, stats):
    # C1 residential x 10100..10240
    _safe_crosswalk(sc, (10164.0, -6838.0), (10196.0, -6838.0), width=2.8)
    for x, z, yaw in [(10172.6, -6834.6, 0.0), (10176.0, -6832.8, 180.0)]:
        _safe_prop(sc, furniture_de.add_nvv_stop_pylon, x, z, bounds, radius_check=0.9, yaw=yaw)
    _safe_prop(sc, furniture_de.add_german_park_bench, 10178.0, -6826.0, bounds, radius_check=1.3, yaw=180.0, length=1.8)
    _safe_prop(sc, furniture_de.add_hex_concrete_planter, 10167.2, -6828.8, bounds, radius_check=1.1, yaw=0.0, with_shrub=True, seed=22)
    _safe_prop(sc, sc.add_stvo_sign, 10160.0, -6842.0, bounds, radius_check=0.8, yaw=0.0, code="Z274-30", height=2.2)
    _safe_hedge(sc, [(10190.0, -6896.0), (10190.0, -6878.0)], bounds, seed=111, height=1.10)
    _safe_hedge(sc, [(10120.0, -6926.0), (10120.0, -6910.0)], bounds, seed=112, height=1.08)
    _safe_lamps(sc, [(10168.0, -6900.0), (10188.0, -6900.0)], bounds, spacing=30.0)
    # Haus Sandershausen apron
    _emit_paved_poly(sc, [(10108.0, -6906.0), (10132.0, -6906.0), (10132.0, -6890.0), (10108.0, -6890.0)], "concrete_conc", lift=0.024)
    _add_plot_gardens(sc, bounds, placed_trees, stats, seed=7101, max_hedges=5, max_aprons=8, max_trees=5, max_gates=8, max_bins=12)
    _scatter_trees(sc, bounds, placed_trees, count=30, seed=5111, species=("linden", "oak", "birch", "conifer", "linden", "broadleaf", "oak"), min_sep=7.5, avoid_fps=stats.get("bld_fps"))


def _details_c2(sc, bounds, placed_trees, stats):
    # C2 residential x 10240..10355
    _safe_crosswalk(sc, (10206.0, -6974.0), (10238.0, -6974.0), width=2.8)
    for x, z, yaw in [(10218.0, -6972.0, 0.0), (10230.0, -6970.0, 180.0)]:
        _safe_prop(sc, furniture_de.add_nvv_stop_pylon, x, z, bounds, radius_check=0.9, yaw=yaw)
    _safe_prop(sc, sc.add_bus_shelter, 10210.5, -6960.3, bounds, radius_check=3.0, yaw=0.1, bays=2, style="de_glass_dark")
    _safe_prop(sc, furniture_de.add_german_park_bench, 10224.0, -6962.0, bounds, radius_check=1.3, yaw=0.0, length=1.8)
    _safe_prop(sc, furniture_de.add_hex_concrete_planter, 10213.2, -6960.2, bounds, radius_check=1.1, yaw=0.0, with_shrub=True, seed=21)
    _safe_prop(sc, furniture_de.add_stvo_bollard, 10204.0, -6978.0, bounds, radius_check=0.7, yaw=0.0, style="drop_post")
    _safe_prop(sc, furniture_de.add_stvo_bollard, 10209.0, -6978.0, bounds, radius_check=0.7, yaw=0.0, style="drop_post")
    _safe_prop(sc, furniture_de.add_deutsche_post_box, 10238.0, -6962.0, bounds, radius_check=1.0, yaw=0.0)
    _safe_hedge(sc, [(10251.7, -6938.9), (10244.3, -6920.1)], bounds, seed=108, height=1.08)
    _safe_hedge(sc, [(10308.0, -6920.0), (10308.0, -6904.0)], bounds, seed=113, height=1.10)
    _safe_hedge(sc, [(10256.0, -6852.0), (10272.0, -6852.0)], bounds, seed=114, height=1.08)
    _safe_lamps(sc, [(10260.0, -6966.0), (10310.0, -6966.0)], bounds, spacing=32.0)
    for pos, yaw, code in [((10202.0, -6978.0), 0.0, "Z205"), ((10250.0, -6990.0), 0.0, "Z205")]:
        _safe_prop(sc, sc.add_stvo_sign, pos[0], pos[1], bounds, radius_check=0.8, yaw=yaw, code=code, height=2.2)
    _add_plot_gardens(sc, bounds, placed_trees, stats, seed=7201, max_hedges=5, max_aprons=9, max_trees=6, max_gates=9, max_bins=13)
    _scatter_trees(sc, bounds, placed_trees, count=38, seed=5211, species=("linden", "oak", "birch", "conifer", "linden", "broadleaf", "oak"), min_sep=7.5, avoid_fps=stats.get("bld_fps"))


def _details_c3(sc, bounds, placed_trees, stats):
    # C3 residential x 10355..10475
    _safe_crosswalk(sc, (10406.0, -6996.0), (10406.0, -7024.0), width=2.8)
    _safe_curb(sc, [(10242.7, -6991.1), (10281.3, -6969.9)], bounds)
    _safe_sidewalk(sc, [(10398.0, -6960.0), (10398.0, -6908.0)], bounds, side=1, width=1.9)
    _safe_hedge(sc, [(10450.0, -6750.0), (10466.0, -6766.0)], bounds, seed=103, height=1.08)
    _safe_hedge(sc, [(10392.0, -6888.0), (10410.0, -6888.0)], bounds, seed=115, height=1.08)
    _safe_hedge(sc, [(10436.0, -6944.0), (10436.0, -6928.0)], bounds, seed=116, height=1.10)
    _safe_prop(sc, furniture_de.add_german_park_bench, 10412.0, -6962.0, bounds, radius_check=1.3, yaw=90.0, length=1.8)
    _safe_prop(sc, furniture_de.add_hex_concrete_planter, 10416.0, -6962.0, bounds, radius_check=1.1, yaw=0.0, with_shrub=True, seed=25)
    _safe_prop(sc, furniture_de.add_deutsche_post_box, 10402.0, -6896.0, bounds, radius_check=1.0, yaw=0.0)
    _safe_prop(sc, furniture_de.add_parking_meter_de, 10420.0, -6976.0, bounds, radius_check=0.9, yaw=0.0, with_solar=True)
    _safe_lamps(sc, [(10380.0, -6970.0), (10430.0, -6970.0), (10470.0, -6910.0)], bounds, spacing=32.0)
    for pos, yaw, code in [((10396.0, -6962.0), 0.0, "Z205"), ((10396.0, -6992.0), 180.0, "Z205")]:
        _safe_prop(sc, sc.add_stvo_sign, pos[0], pos[1], bounds, radius_check=0.8, yaw=yaw, code=code, height=2.2)
    _add_plot_gardens(sc, bounds, placed_trees, stats, seed=7301, max_hedges=4, max_aprons=6, max_trees=6, max_gates=5, max_bins=6)
    _scatter_trees(sc, bounds, placed_trees, count=42, seed=5311, species=("linden", "oak", "birch", "conifer", "linden", "broadleaf", "oak"), min_sep=7.5, avoid_fps=stats.get("bld_fps"))


def _details_c4(sc, bounds, placed_trees, stats):
    # C4 residential x 10475..10600
    _safe_crosswalk(sc, (10530.0, -6992.0), (10530.0, -7020.0), width=2.8)
    # Naturerlebnisbad stop (10557,-7067)
    for x, z, yaw in [(10554.7, -7056.5, 0.0), (10564.0, -7054.5, 180.0)]:
        _safe_prop(sc, furniture_de.add_nvv_stop_pylon, x, z, bounds, radius_check=0.9, yaw=yaw)
    _safe_prop(sc, sc.add_bus_shelter, 10552.0, -7062.5, bounds, radius_check=3.0, yaw=0.1, bays=2, style="de_glass_dark")
    _safe_prop(sc, furniture_de.add_german_park_bench, 10554.0, -7048.0, bounds, radius_check=1.3, yaw=0.0, length=1.8)
    _safe_prop(sc, furniture_de.add_hex_concrete_planter, 10550.0, -7048.0, bounds, radius_check=1.1, yaw=0.0, with_shrub=True, seed=29)
    _safe_hedge(sc, [(10540.0, -6888.0), (10556.0, -6888.0)], bounds, seed=117, height=1.10)
    _safe_hedge(sc, [(10502.0, -6792.0), (10502.0, -6774.0)], bounds, seed=118, height=1.08)
    _safe_lamps(sc, [(10510.0, -6960.0), (10560.0, -6960.0), (10588.0, -6900.0)], bounds, spacing=32.0)
    for pos, yaw, code in [((10518.0, -7000.0), 0.0, "Z274-30"), ((10544.0, -7060.0), 0.0, "H")]:
        _safe_prop(sc, sc.add_stvo_sign, pos[0], pos[1], bounds, radius_check=0.8, yaw=yaw, code=code, height=2.2)
    _add_plot_gardens(sc, bounds, placed_trees, stats, seed=7401, max_hedges=5, max_aprons=9, max_trees=6, max_gates=8, max_bins=13)
    _scatter_trees(sc, bounds, placed_trees, count=40, seed=5411, species=("linden", "oak", "birch", "conifer", "linden", "broadleaf", "oak"), min_sep=7.5, avoid_fps=stats.get("bld_fps"))


def _details_e(sc, bounds, placed_trees, stats):
    # E: East civic heroes + Eichwald North x 10600..10980
    # Heroes
    _build_gemeindezentrum(sc, "e", placed_trees=placed_trees)
    _build_feuerwehr(sc, "e")

    # Rathaus bus stop (10752,-6921.5)
    for x, z, yaw in [(10750.0, -6918.0, 0.0), (10751.2, -6917.2, 180.0)]:
        _safe_prop(sc, furniture_de.add_nvv_stop_pylon, x, z, bounds, radius_check=0.9, yaw=yaw)
    _safe_prop(sc, sc.add_bus_shelter, 10744.0, -6918.0, bounds, radius_check=3.0, yaw=0.15, bays=2, style="de_glass_dark")

    # Relief road curbs, sidewalks, crosswalks
    _safe_crosswalk(sc, (10746.0, -6928.0), (10778.0, -6928.0), width=3.0)
    _safe_crosswalk(sc, (10874.0, -6758.0), (10902.0, -6758.0), width=3.0)
    _safe_curb(sc, [(10733.8, -6954.5), (10764.7, -6915.9)], bounds)
    _safe_sidewalk(sc, [(10752.8, -6935.4), (10781.2, -6900.6)], bounds, side=1, width=2.0)

    # Gemeindezentrum parking bay (safe zone)
    for pts, bays, ang in [([(10796.0, -6808.0), (10830.0, -6808.0)], 5, 90)]:
        safe = [_safe_spot(sc, x, z, bounds, radius_check=2.0) for x, z in pts]
        if all(safe):
            try:
                sc.add_parking_bay(safe, bays=bays, angle_deg=ang, surface="cobble_cool_de", with_cars=False, depth=4.8)
            except Exception:
                pass

    # Short hedges around civic plaza & Eichwald residential
    _safe_hedge(sc, [(10720.0, -6826.0), (10720.0, -6808.0)], bounds, seed=121, height=1.08)
    _safe_hedge(sc, [(10858.0, -6705.0), (10878.0, -6705.0)], bounds, seed=122, height=1.08)

    # Street furniture around Rathaus stop & Feuerwehr forecourt
    _safe_prop(sc, furniture_de.add_german_park_bench, 10742.0, -6914.0, bounds, radius_check=1.3, yaw=0.0, length=1.8)
    _safe_prop(sc, furniture_de.add_german_park_bench, 10874.0, -6752.0, bounds, radius_check=1.3, yaw=90.0, length=1.8)
    _safe_prop(sc, furniture_de.add_hex_concrete_planter, 10740.0, -6914.0, bounds, radius_check=1.1, yaw=0.0, with_shrub=True, seed=31)
    _safe_prop(sc, furniture_de.add_hex_concrete_planter, 10864.0, -6754.0, bounds, radius_check=1.1, yaw=0.3, with_shrub=True, seed=33)
    _safe_prop(sc, furniture_de.add_stvo_bollard, 10734.0, -6928.0, bounds, radius_check=0.7, yaw=0.0, style="drop_post")
    _safe_prop(sc, furniture_de.add_stvo_bollard, 10739.0, -6928.0, bounds, radius_check=0.7, yaw=0.0, style="drop_post")
    _safe_prop(sc, furniture_de.add_deutsche_post_box, 10766.0, -6914.0, bounds, radius_check=1.0, yaw=0.0)

    _safe_lamps(sc, [(10714.0, -6948.0), (10754.0, -6932.0), (10794.0, -6916.0)], bounds, spacing=32.0)
    _safe_lamps(sc, [(10852.0, -6762.0), (10908.6, -6760.6), (10968.0, -6762.0)], bounds, spacing=32.0)
    for pos, yaw, code in [((10738.8, -6928.2), 0.0, "Z205"), ((10868.0, -6764.0), 0.0, "Z274-30")]:
        _safe_prop(sc, sc.add_stvo_sign, pos[0], pos[1], bounds, radius_check=0.8, yaw=yaw, code=code, height=2.2)

    # Dense Eichwald North woodland belt + civic landscaping (all native species, >=7m)
    _add_plot_gardens(sc, bounds, placed_trees, stats, seed=7501, max_hedges=3, max_aprons=5, max_trees=5, max_gates=4, max_bins=3)
    _scatter_trees(sc, bounds, placed_trees, count=46, seed=6199, species=("oak", "linden", "birch", "conifer", "oak", "broadleaf"), min_sep=8.0, avoid_fps=stats.get("bld_fps"))
    for tx, tz, sp, scv in [
        (10942.0, -7120.0, "oak", 0.98), (10962.0, -7088.0, "linden", 0.94),
        (10966.0, -7028.0, "oak", 0.96), (10952.0, -6968.0, "linden", 0.92),
        (10954.0, -6904.0, "oak", 0.95), (10940.0, -6728.0, "linden", 0.92),
        (10632.0, -7124.0, "oak", 0.98), (10672.0, -7062.0, "linden", 0.92),
        (10936.0, -6876.0, "oak", 0.92), (10912.0, -6824.0, "oak", 0.94),
    ]:
        _safe_tree(sc, tx, tz, bounds, placed_trees, species=sp, scale=scv,
                   yaw=(int(tx) * 31) % 360, min_sep=7.5)


# ---------------------------------------------------------------------------
# Main build orchestration
# ---------------------------------------------------------------------------

def _select_buildings(blds, bounds, max_count):
    """Select matched GT buildings inside loaded sector WORLD_BOUNDS, prioritizing named/large & filling coverage."""
    x0, x1, z0, z1 = WORLD_BOUNDS
    cand = []
    for b in blds:
        cx, cz = float(b["cx"]), float(b["cz"])
        if not (x0 + 0.3 <= cx < x1 - 0.5 and z0 + 0.3 <= cz <= z1 - 0.3):
            continue
        area = float(b.get("area_m2") or 0.0)
        if area < 4.5:
            continue
        cand.append(b)

    def key(b):
        nm = 0 if (b.get("name") or b.get("shop_name")) else 1
        com = 0 if (b.get("building_type") in ("retail", "commercial", "industrial", "warehouse", "civic", "fire_station", "apartments", "church")) else 1
        return (nm, com, -float(b.get("area_m2") or 0.0), -float(b.get("height_m") or 0.0))

    cand.sort(key=key)
    return cand[:max_count]


_BLOCK_TEX_CACHE = None


def _prepare_block_tex_cache(block_key):
    """Create/select a per-block smart texture cache (shared mapkit _tex_cache for normal blocks,
    and a KS-099-local optimized cache for tight blocks c3/e with intermediate alpha textures).
    Called BEFORE MapScene(...) so MaterialBank + furniture_de look up the optimized cache."""
    global _BLOCK_TEX_CACHE
    base_cache = os.path.join(
        "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300/mapkit", "_tex_cache"
    )
    target_dir = base_cache
    # Full tight cache for blocks c3 + e; Cycle 7: w1 also uses the local optimized cache (160 px PBR,
    # trimmed furniture maps) to absorb the 5 new liveried delivery vans + civic/PV geometry;
    # w2/c1/c2/c4 use the shared base cache (plenty of headroom, keeps furniture alpha crisp)
    TIGHT_CACHE_BLOCKS = ("w1", "c3", "e")
    tight = block_key in TIGHT_CACHE_BLOCKS
    if tight:
        tight_dir = os.path.join(SDIR, "build", "tex_cache_opt")
        os.makedirs(tight_dir, exist_ok=True)
        # Small intermediate-alpha textures in the KS-099 optimized cache (identical path strategy as mapkit)
        # Atlas 1024x512 -> 512x256 NEAREST RGBA (6 KB, crisp signs), leaf/shrub 512->256 NEAREST RGBA
        opt_alpha = {
            "mk_stvo_signs_atlas.png": (320, 160),
            "mk_botanical_privet_leaf_mask.png": (112, 112),
            "furnde_v2_planter_shrub_card.png": (96, 96),
        }
        # Opaque procedural 256px helper textures downscaled in tight cache (Cycle 8: trimmed furniture signs)
        opt_opaque = {
            "mk_bordstein_granit_de_diff.jpg": (112, 112),
            "mk_bordstein_granit_de_nor.jpg": (112, 112),
            "mk_bordstein_granit_de_rough.jpg": (112, 112),
            "furnde_v2_planter_soil.jpg": (80, 80),
            "furnde_v2_post_horn_sign.png": (80, 80),
            "furnde_nvv_timetable_sign.png": (80, 120),
            "furnde_parkschein_screen_sign.png": (96, 120),
            "furnde_v2_glass_bank_labels.png": (144, 48),
            "furnde_v2_post_leerung_plate.png": (96, 38),
            "furnde_timber.jpg": (96, 96),
            "furnde_h_pylon_sign.png": (88, 88),
            "furnde_nvv_sub_sign.png": (96, 28),
            "furnde_parkschein_p_sign.png": (96, 96),
            "furnde_solar_cells.jpg": (112, 112),
            "mk_tha7_windows_dark_de.jpg": (112, 112),
            "mk_garage_door_steel_de.jpg": (112, 112),
            "mk_spandrel_panel_de.jpg": (112, 112),
        }
        cached_names = set(opt_alpha.keys()) | set(opt_opaque.keys())
        # Copy/link any other files from base_cache later; first write optimized textures
        for fname, (nw, nh) in opt_alpha.items():
            src_p = os.path.join(base_cache, fname)
            dst_p = os.path.join(tight_dir, fname)
            if os.path.exists(src_p):
                try:
                    from PIL import Image as _PILImage
                    im = _PILImage.open(src_p).convert("RGBA")
                    if im.size != (nw, nh):
                        im = im.resize((nw, nh), _PILImage.Resampling.NEAREST)
                    # Cycle 6 fix: never write through an existing symlink into the shared base cache
                    if os.path.islink(dst_p) or os.path.exists(dst_p):
                        os.unlink(dst_p)
                    im.save(dst_p, format="PNG", optimize=True)
                except Exception as _e:
                    print("[warn] opt alpha tex:", fname, _e)
        for fname, (nw, nh) in opt_opaque.items():
            src_p = os.path.join(base_cache, fname)
            dst_p = os.path.join(tight_dir, fname)
            if os.path.exists(src_p):
                try:
                    from PIL import Image as _PILImage
                    im = _PILImage.open(src_p)
                    if max(im.size) > max(nw, nh):
                        im = im.resize((nw, nh), _PILImage.Resampling.LANCZOS)
                    if os.path.islink(dst_p) or os.path.exists(dst_p):
                        os.unlink(dst_p)
                    if dst_p.lower().endswith(".jpg"):
                        im.convert("RGB").save(dst_p, format="JPEG", quality=82, optimize=True, progressive=False)
                    else:
                        im.save(dst_p, format="PNG", optimize=True)
                except Exception as _e:
                    print("[warn] opt opaque tex:", fname, _e)
        # Paper-thin wrapper cache dir: symlink all other base cache files into tight_dir
        try:
            for fn in os.listdir(base_cache):
                if fn in cached_names:
                    continue
                src_p = os.path.join(base_cache, fn)
                dst_p = os.path.join(tight_dir, fn)
                if not os.path.exists(dst_p):
                    try:
                        os.symlink(src_p, dst_p)
                    except FileExistsError:
                        pass
        except Exception as _e:
            print("[warn] opt cache symlink:", _e)
        target_dir = tight_dir
        # Also write 176px (or 192px) Poly Haven variants into tight_dir lazily? MaterialBank._cached_polyhaven
        # builds tag mk_{stem}_{max_dim} inside self.cache_dir, so setting max_dim=176/192 will auto-cache
        # resized copies into tight_dir without touching the global mapkit cache.
    _BLOCK_TEX_CACHE = target_dir
    # Redirect module-level cache roots & existing MaterialBank lookup path for this block
    if getattr(_mk_core, "TEX_CACHE_DIR", None) != target_dir:
        _mk_core.TEX_CACHE_DIR = target_dir
    if getattr(_mk_furn, "TEX_CACHE_DIR", None) != target_dir:
        _mk_furn.TEX_CACHE_DIR = target_dir
    # Clear furniture material defs so _bind_furniture_materials rebinds them to the new cache dir
    if hasattr(_mk_furn, "_TEX_MAT_DEFS") and isinstance(_mk_furn._TEX_MAT_DEFS, dict):
        _mk_furn._TEX_MAT_DEFS.clear()
    return target_dir


def _register_custom_materials(sc, block_key=None):
    mb = sc.mat_bank
    # Cycle 6 smart texture capping: 184px standard, 168px c3/c4, 140px e.
    # c3/c4 touch only a few furniture props: use a light cache (keeps near-native leaf/shrub/furniture textures,
    # only trims Poly Haven); e uses the full tight cache with smaller furniture textures and 140px Poly Haven.
    max_d = 144 if block_key == "w1" else (112 if block_key == "e" else (168 if block_key in ("c3", "c4") else 184))
    for sp in mb._tex_specs.values():
        if isinstance(sp, dict):
            sp["max_dim"] = min(int(sp.get("max_dim", 512)), max_d)
    # Pre-generate compact baseline JPEG Poly Haven maps for the tight e block (quality 72) into its local
    # block cache; MaterialBank._cached_polyhaven reuses existing files, saving ~30 KB with minimal loss.
    if block_key == "e":
        try:
            import numpy as _np
            from PIL import Image as _PILImage
            _pbr_dir = getattr(_mk_core, "PBR_LIB_DIR", None)
            if _pbr_dir and os.path.isdir(_pbr_dir):
                _seen = set()
                for sp in list(mb._tex_specs.values()):
                    if not isinstance(sp, dict):
                        continue
                    for kk in ("diff", "nor", "rough"):
                        fn = sp.get(kk)
                        if not fn or fn in _seen:
                            continue
                        _seen.add(fn)
                        src = os.path.join(_pbr_dir, fn)
                        if not os.path.exists(src):
                            continue
                        stem, ext = os.path.splitext(fn)
                        _md = int(max_d)
                        tag = f"mk_{stem}_{int(_md)}"
                        if kk == "diff" and sp.get("tint") is not None:
                            t = sp.get("tint")
                            tag += f"_t{int(t[0]*100)}_{int(t[1]*100)}_{int(t[2]*100)}"
                        oext = ".png" if ext.lower() == ".png" else ".jpg"
                        outp = os.path.join(mb.cache_dir, tag + oext)
                        if os.path.exists(outp) and not os.path.islink(outp):
                            continue
                        im = _PILImage.open(src)
                        if max(im.size) > _md:
                            im = im.resize((_md, _md), _PILImage.Resampling.LANCZOS)
                        if kk == "diff" and sp.get("tint") is not None:
                            t = sp.get("tint")
                            arr = _np.asarray(im.convert("RGB"), dtype=_np.float32)
                            arr[:, :, 0] = _np.clip(arr[:, :, 0] * t[0], 0, 255)
                            arr[:, :, 1] = _np.clip(arr[:, :, 1] * t[1], 0, 255)
                            arr[:, :, 2] = _np.clip(arr[:, :, 2] * t[2], 0, 255)
                            im = _PILImage.fromarray(arr.astype(_np.uint8), mode="RGB")
                        if os.path.islink(outp) or os.path.exists(outp):
                            os.unlink(outp)
                        if oext == ".jpg":
                            im.convert("RGB").save(outp, format="JPEG", quality=(68 if kk == "diff" else 64),
                                                   optimize=True, progressive=False)
                        else:
                            im.save(outp, format="PNG", optimize=True)
        except Exception as _e:
            print("[warn] e-block compact PBR precache:", _e)
    mb.register_solid_mat("RM_ZebraStripeDE", (0.90, 0.90, 0.88), roughness=0.72, metallic=0.0, spec=0.22)
    # Cycle 7 custom solids: bright dry dock concrete, orange livery stripe, bin colours, showroom floor tiles/grout
    mb.register_solid_mat("BrightConcreteDE", (0.355, 0.345, 0.315), roughness=0.92, metallic=0.0, spec=0.14)
    mb.register_solid_mat("DockJointDE", (0.115, 0.112, 0.105), roughness=0.95, metallic=0.0, spec=0.12)
    mb.register_solid_mat("OrangeAccentDE", (0.82, 0.34, 0.05), roughness=0.50, metallic=0.0, spec=0.30)
    mb.register_solid_mat("BinGreenDE", (0.045, 0.34, 0.12), roughness=0.62, metallic=0.0, spec=0.26)
    mb.register_solid_mat("BinBlueDE", (0.045, 0.20, 0.56), roughness=0.62, metallic=0.0, spec=0.26)
    mb.register_solid_mat("BinDarkDE", (0.085, 0.088, 0.095), roughness=0.66, metallic=0.0, spec=0.24)
    mb.register_solid_mat("ShowroomTileLightDE", (0.82, 0.80, 0.74), roughness=0.42, metallic=0.0, spec=0.34)
    mb.register_solid_mat("ShowroomTileDarkDE", (0.52, 0.50, 0.46), roughness=0.46, metallic=0.0, spec=0.32)
    mb.register_solid_mat("ShowroomGroutDE", (0.20, 0.19, 0.18), roughness=0.86, metallic=0.0, spec=0.18)
    # Cycle 7/8 PBR roof colour tints (used on C1-C4 residential for aerial roof colour variety)
    _md_roof = 144 if block_key in ("c3", "e") else 160
    mb._tex_specs["roof_clay_red_de"] = {
        "diff": "clay_roof_tiles_02_diff.jpg",
        "nor": "clay_roof_tiles_02_nor.jpg",
        "rough": "clay_roof_tiles_02_rough.jpg",
        "tint": (1.02, 0.62, 0.48),
        "roughness": 0.80,
        "metallic": 0.0,
        "nor_strength": 0.85,
        "max_dim": _md_roof,
    }
    mb._tex_specs["roof_brown_de"] = {
        "diff": "clay_roof_tiles_02_diff.jpg",
        "nor": "clay_roof_tiles_02_nor.jpg",
        "rough": "clay_roof_tiles_02_rough.jpg",
        "tint": (0.70, 0.52, 0.42),
        "roughness": 0.82,
        "metallic": 0.0,
        "nor_strength": 0.85,
        "max_dim": _md_roof,
    }
    mb._tex_specs["roof_charcoal_de"] = {
        "diff": "roof_slates_02_diff.jpg",
        "nor": "roof_slates_02_nor.jpg",
        "rough": None,
        "tint": (0.44, 0.46, 0.52),
        "roughness": 0.68,
        "metallic": 0.05,
        "nor_strength": 0.80,
        "max_dim": _md_roof,
    }
    # Bright metallic silver corrugated cladding & roof (Gruenstrasse hall) - NOTE: omit "rough"
    # texture key so the scalar roughness factor (0.38 / 0.42) is honored for bright metallic sheen.
    mb._tex_specs["silver_corrugated_de"] = {
        "diff": "corrugated_iron_diff.jpg",
        "nor": "corrugated_iron_nor.jpg",
        "tint": (1.55, 1.55, 1.55),
        "roughness": 0.38,
        "metallic": 0.10,
        "nor_strength": 0.85,
        "max_dim": 192,
    }
    mb._tex_specs["silver_metal_roof_de"] = {
        "diff": "corrugated_iron_diff.jpg",
        "nor": "corrugated_iron_nor.jpg",
        "tint": (1.38, 1.41, 1.44),
        "roughness": 0.42,
        "metallic": 0.12,
        "nor_strength": 0.85,
        "max_dim": 192,
    }
    mb.register_solid_mat("ConcretePadDE", (0.74, 0.75, 0.76), roughness=0.88, metallic=0.0, spec=0.22)
    mb.register_solid_mat("YellowSafetyDE", (0.93, 0.74, 0.07), roughness=0.60, metallic=0.0, spec=0.28)
    # Brightened showroom glazing + warm interior light strips (brighter albedo reads lit in building shade)
    mb.register_solid_mat("ShowroomGlassDE", (0.56, 0.72, 0.84), roughness=0.14, metallic=0.06, spec=0.62)
    mb.register_solid_mat("ShowroomLightDE", (0.99, 0.95, 0.80), roughness=0.30, metallic=0.0, spec=0.40)
    mb.register_solid_mat("ShowroomGlowDE", (0.86, 0.78, 0.60), roughness=0.26, metallic=0.0, spec=0.38)
    mb.register_solid_mat("BumperRubberDE", (0.055, 0.055, 0.062), roughness=0.90, metallic=0.0, spec=0.16)
    mb.register_solid_mat("TerracePaveDE", (0.62, 0.61, 0.59), roughness=0.85, metallic=0.0, spec=0.20)
    mb.register_solid_mat("WhiteAccentDE", (0.95, 0.96, 0.97), roughness=0.52, metallic=0.0, spec=0.30)
    mb.register_solid_mat("BlueAccentDE", (0.04, 0.20, 0.58), roughness=0.48, metallic=0.0, spec=0.32)
    mb.register_solid_mat("RedAccentDE", (0.72, 0.055, 0.045), roughness=0.50, metallic=0.0, spec=0.30)
    mb.register_solid_mat("FireRedDoorDE", (0.76, 0.055, 0.045), roughness=0.46, metallic=0.02, spec=0.34)
    mb.register_solid_mat("WhiteWallDE", (0.93, 0.93, 0.92), roughness=0.84, metallic=0.0, spec=0.22)
    mb.register_solid_mat("FenceGalvDE", (0.78, 0.80, 0.84), roughness=0.42, metallic=0.14, spec=0.40)
    mb.register_solid_mat("FlowerPinkDE", (0.88, 0.30, 0.46), roughness=0.78, metallic=0.0, spec=0.18)
    mb.register_solid_mat("FlowerYellowDE", (0.94, 0.78, 0.12), roughness=0.78, metallic=0.0, spec=0.18)
    mb.register_solid_mat("FlowerRedDE", (0.82, 0.11, 0.10), roughness=0.78, metallic=0.0, spec=0.18)
    # Cycle 5 custom solids: showroom display car paints, delivery van paint, civic notice paper
    mb.register_solid_mat("ShowroomCarSilverDE", (0.56, 0.58, 0.63), roughness=0.20, metallic=0.65, spec=0.58)
    mb.register_solid_mat("ShowroomCarBlueDE", (0.035, 0.20, 0.62), roughness=0.18, metallic=0.50, spec=0.60)
    mb.register_solid_mat("ShowroomCarWhiteDE", (0.94, 0.94, 0.92), roughness=0.20, metallic=0.25, spec=0.56)
    mb.register_solid_mat("VanBodyWhiteDE", (0.84, 0.85, 0.86), roughness=0.30, metallic=0.22, spec=0.46)
    mb.register_solid_mat("CivicNoticePaperDE", (0.91, 0.88, 0.80), roughness=0.72, metallic=0.0, spec=0.22)
    mb.register_solid_mat("ShowroomInteriorDE", (0.40, 0.37, 0.32), roughness=0.86, metallic=0.0, spec=0.20)
    # Cycle 5: translucent BLEND showroom glass so interior display cars read behind the panes.
    # Wrap mat_bank.get so the BLEND material is constructed lazily inside Blender export.
    if not getattr(mb, "_showroom_glass_wrapped", False):
        _orig_get = mb.get

        def _showroom_get(mat_name):
            import bpy
            if mat_name == "ShowroomGlassDE":
                if mat_name in bpy.data.materials:
                    return bpy.data.materials[mat_name]
                mat = bpy.data.materials.new(name=mat_name)
                mat.use_nodes = True
                mat.use_backface_culling = False
                if hasattr(mat, "blend_method"):
                    mat.blend_method = "BLEND"
                if hasattr(mat, "surface_render_method"):
                    mat.surface_render_method = "BLENDED"
                if hasattr(mat, "shadow_method"):
                    mat.shadow_method = "HASHED"
                if hasattr(mat, "show_transparent_back"):
                    mat.show_transparent_back = True
                nt = mat.node_tree
                nt.nodes.clear()
                out = nt.nodes.new("ShaderNodeOutputMaterial")
                bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
                bsdf.inputs["Base Color"].default_value = (0.74, 0.84, 0.92, 1.0)
                bsdf.inputs["Roughness"].default_value = 0.10
                bsdf.inputs["Metallic"].default_value = 0.04
                if "IOR" in bsdf.inputs:
                    bsdf.inputs["IOR"].default_value = 1.48
                if "Specular IOR Level" in bsdf.inputs:
                    bsdf.inputs["Specular IOR Level"].default_value = 0.72
                if "Alpha" in bsdf.inputs:
                    bsdf.inputs["Alpha"].default_value = 0.17
                if "Emission Strength" in bsdf.inputs:
                    bsdf.inputs["Emission Strength"].default_value = 0.0
                if "Emission Color" in bsdf.inputs:
                    bsdf.inputs["Emission Color"].default_value = (0.0, 0.0, 0.0, 1.0)
                nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
                return mat
            return _orig_get(mat_name)

        mb.get = _showroom_get
        mb._showroom_glass_wrapped = True
    # Cycle 6: crisp sign generator (fixes mapkit fallback bitmap font rendering tiny text).
    # Generates fresh baseline-SOF0 sign textures into a KS-099-owned cache dir with TrueType DejaVu Bold;
    # short digit labels use a ~2:1 plaque canvas so bay digits keep natural proportions.
    if not getattr(mb, "_sign_tex6_wrapped", False):
        import hashlib as _hl
        _sign_dir = os.path.join(SDIR, "build", "sign_cache_c6")
        os.makedirs(_sign_dir, exist_ok=True)
        from PIL import Image as _PImg, ImageDraw as _PDraw, ImageFont as _PFont

        def _font6(sz):
            for _fp in ("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
                        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                        "/usr/share/fonts/TTF/LiberationSans-Bold.ttf"):
                try:
                    if os.path.exists(_fp):
                        return _PFont.truetype(_fp, int(sz))
                except Exception:
                    pass
            return _PFont.load_default()

        def _make_sign6(text, bg_rgb=(32, 96, 58), fg_rgb=(248, 246, 238)):
            txt = str(text)
            plaque = (len(txt) <= 3 and any(ch.isdigit() for ch in txt))
            # Cycle 7/8 v7: tighter 384x72 fascia / 200x100 plaque canvases (recovers ~20 KB/block headroom)
            W, H = (200, 100) if plaque else (384, 72)
            key = "ShopSign_" + _hl.md5(f"c8|{txt}|{bg_rgb}|{fg_rgb}|{W}x{H}|v7".encode("utf-8")).hexdigest()[:10]
            path = os.path.join(_sign_dir, f"mk_{key}.jpg")
            mb._proc_files[key] = path
            if not os.path.exists(path):
                im = _PImg.new("RGB", (W, H), tuple(int(c) for c in bg_rgb))
                dr = _PDraw.Draw(im)
                inset = 4 if plaque else 3
                dr.rectangle([inset, inset, W - 1 - inset, H - 1 - inset], outline=tuple(int(c) for c in fg_rgb),
                             width=4 if plaque else 3)
                fg = tuple(int(c) for c in fg_rgb)
                if plaque:
                    sz = 74
                elif len(txt) <= 4:
                    sz = 53
                elif len(txt) <= 12:
                    sz = 46
                elif len(txt) <= 20:
                    sz = 38
                else:
                    sz = 31
                while sz > 9:
                    font = _font6(sz)
                    bb = dr.textbbox((0, 0), txt, font=font)
                    tw, th = bb[2] - bb[0], bb[3] - bb[1]
                    if tw <= W - 2 * inset - 14 and th <= H - 2 * inset - 10:
                        break
                    sz -= 2
                tx = (W - tw) // 2 - bb[0]
                ty = (H - th) // 2 - bb[1]
                dr.text((tx, ty), txt, font=font, fill=fg)
                if plaque:
                    im.save(path, format="JPEG", quality=76, optimize=True, progressive=False, subsampling=1)
                else:
                    im.save(path, format="JPEG", quality=70, optimize=True, progressive=False, subsampling=2)
                try:
                    with open(path, "rb") as _fchk:
                        assert b"\xff\xc2" not in _fchk.read(), "SOF2 in sign tex"
                except AssertionError:
                    raise
            return key

        mb.make_shop_sign_tex = _make_sign6
        mb._sign_tex6_wrapped = True


def build_sector():
    gt = kbk.load_sector_gt(SECTOR_ID)
    buildings = gt["buildings"]

    # 7 disjoint sub-blocks (all strictly inside x <= 10980)
    subblocks = [
        {
            "key": "w1",
            "id": "ks099_w1_gewerbe_west",
            "name": "KS-099 West Gewerbe / Industrie West (EDEKA / Rogowski / SMA)",
            "bounds": (9600.0, 9845.0, -7150.0, -6700.0),
            "anchor": (9722.0, -6925.0),
            "tiles": [[419, 385], [419, 386], [420, 385], [420, 386]],
            "max_blds": 70,
            "detail_fn": _details_w1,
        },
        {
            "key": "w2",
            "id": "ks099_w2_gewerbe_ost",
            "name": "KS-099 West Gewerbe / Handel Ost + Gruenstrasse",
            "bounds": (9845.0, 10100.0, -7150.0, -6700.0),
            "anchor": (9972.0, -6925.0),
            "tiles": [[419, 385], [419, 386], [420, 385], [420, 386]],
            "max_blds": 70,
            "detail_fn": _details_w2,
        },
        {
            "key": "c1",
            "id": "ks099_c1_residential",
            "name": "KS-099 Central Residential C1 (Haus Sandershausen / Sandershausen Sued)",
            "bounds": (10100.0, 10240.0, -7150.0, -6700.0),
            "anchor": (10170.0, -6925.0),
            "tiles": [[420, 385], [420, 386]],
            "max_blds": 70,
            "detail_fn": _details_c1,
        },
        {
            "key": "c2",
            "id": "ks099_c2_residential",
            "name": "KS-099 Central Residential C2 (Auguste-Foerster / Bettenhaeuser Feld)",
            "bounds": (10240.0, 10355.0, -7150.0, -6700.0),
            "anchor": (10298.0, -6925.0),
            "tiles": [[420, 385], [420, 386]],
            "max_blds": 100,
            "detail_fn": _details_c2,
        },
        {
            "key": "c3",
            "id": "ks099_c3_residential",
            "name": "KS-099 Central Residential C3 (Bettenhausen Ost Mitte)",
            "bounds": (10355.0, 10475.0, -7150.0, -6700.0),
            "anchor": (10415.0, -6925.0),
            "tiles": [[420, 385], [420, 386]],
            "max_blds": 120,
            "detail_fn": _details_c3,
        },
        {
            "key": "c4",
            "id": "ks099_c4_residential",
            "name": "KS-099 Central Residential C4 (Naturerlebnisbad / Eichwald edge)",
            "bounds": (10475.0, 10600.0, -7150.0, -6700.0),
            "anchor": (10538.0, -6925.0),
            "tiles": [[420, 385], [420, 386], [421, 385], [421, 386]],
            "max_blds": 115,
            "detail_fn": _details_c4,
        },
        {
            "key": "e",
            "id": "ks099_e_civic_eichwald",
            "name": "KS-099 East Gemeindezentrum / Feuerwehr / Eichwald Nord",
            "bounds": (10600.0, 10980.0, -7150.0, -6700.0),
            "anchor": (10790.0, -6925.0),
            "tiles": [[421, 385], [421, 386]],
            "max_blds": 75,
            "detail_fn": _details_e,
        },
    ]

    # Cycle 5: gather exact INSPIRE LoD2 hulls (area_m2 matches hull 491/491) + unused small OSM garages per block.
    # Primary hulls: dedupe nested duplicate LOD2 hulls (>=88% contained in a larger hull or near-duplicate).
    # OSM small outbuildings: 0.8..35 m2 footprints not in GT; accepted only when clear of hulls and existing fps.
    subblocks_meta = subblocks
    hero_polys = {
        "e": [_ensure_ccw(GEM_FP), _ensure_ccw(FW_FP)],
        "w2": [_ensure_ccw(GRUN_FP), _ensure_ccw([[9960.18, -7107.81], [9972.82, -7106.89], [9971.71, -7091.7], [9959.07, -7092.62]])],
    }

    def _in_hero_poly(poly, hlist):
        cp = _poly_centroid(poly)
        for hp in (hlist or []):
            if _pt_in_poly_early(cp, hp) or any(_pt_in_poly_early(q, hp) for q in poly):
                return True
        return False

    gt_cands = {s["key"]: [] for s in subblocks}
    for b in buildings:
        src = b.get("hull_world") or b.get("polygon_world") or []
        if len(src) < 3:
            continue
        hp = _ensure_ccw(_clean_poly(src, eps=0.35, max_pts=12))
        cp = _poly_centroid(hp)
        _in_ctr = (9600.0 <= cp[0] < 10979.2 and -7150.0 <= cp[1] < -6700.0)
        if not _in_ctr:
            # Cycle 7: edge-touching hulls whose centroid lies just outside the sector but whose polygon
            # overlaps the sector interior (e.g. Building_DEHE06180000MZCz at z=-6699.4): clip and recover.
            _any_in = any(9600.2 <= p[0] <= 10979.0 and -7149.8 <= p[1] <= -6700.2 for p in src)
            if not _any_in:
                continue
        bk = _block_for_x(cp[0], subblocks)
        if bk is None:
            # centroid outside x range: assign by clipped centroid later
            bk = None
        if bk is not None and _in_hero_poly(hp, hero_polys.get(bk)):
            continue
        b2 = dict(b)
        b2["polygon_world"] = src  # fit exact LoD2 hull first
        b2["_wire_fp"] = hp
        b2["_area_hull"] = abs(_poly_area(hp))
        # Cycle 6/7: boundary-crossing GT hulls (shared across sector edges): clip inward to WORLD_BOUNDS
        # and recover when the remaining wedge is large enough and clear. Lean profile saves budget.
        if any(not (9600.0 <= p[0] <= 10979.2 and -7150.0 <= p[1] <= -6700.0) for p in src):
            _ins = (9600.15, 10979.05, -7149.85, -6700.15)
            _clp = _clip_poly_to_rect(src, *_ins)
            if len(_clp) >= 3 and abs(_poly_area(_clp)) >= 4.0:
                _clp_ccw = _ensure_ccw(_clean_poly(_clp, eps=0.35, max_pts=12))
                if bk is None:
                    _ccp = _poly_centroid(_clp_ccw)
                    bk = _block_for_x(_ccp[0], subblocks)
                    if bk is None or _in_hero_poly(_clp_ccw, hero_polys.get(bk)):
                        continue
                    b2["cx"], b2["cz"] = _ccp[0], _ccp[1]
                b2["hull_world"] = _clp_ccw
                b2["polygon_world"] = _clp_ccw
                b2["_wire_fp"] = _clp_ccw
                b2["_lean"] = True
                b2["_recover"] = True
                b2["_clip"] = True
            else:
                continue
        elif bk is None:
            continue
        gt_cands[bk].append(b2)
    for bk in gt_cands:
        gt_cands[bk].sort(key=lambda b: -b["_area_hull"])

    osm_cands = {s["key"]: [] for s in subblocks}
    osm_path = os.path.join(SDIR, "refs", "osm_ground_truth.json")
    if os.path.exists(osm_path):
        try:
            with open(osm_path, "r", encoding="utf-8") as _f:
                _osm_rows = json.load(_f).get("buildings", [])
            for o in _osm_rows:
                p = o.get("polygon_world") or []
                if len(p) < 3:
                    continue
                cw = o.get("center_world") or [0.0, 0.0]
                ao = float(o.get("area_m2") or 0.0)
                if not (9600.0 <= cw[0] < 10979.2 and -7150.0 <= cw[1] < -6700.0):
                    continue
                if ao < 3.5 or ao > 80.0:
                    continue
                bk = _block_for_x(cw[0], subblocks)
                if bk is None:
                    continue
                op = _ensure_ccw(_clean_poly(p, eps=0.35, max_pts=10))
                if abs(_poly_area(op)) < 3.5:
                    continue
                osm_cands[bk].append({
                    "id": "osm_" + str(o.get("id")),
                    "cx": float(cw[0]), "cz": float(cw[1]),
                    "polygon_world": p, "hull_world": p,
                    "area_m2": ao, "height_m": 3.0,
                    "building_type": "garage", "roof_shape": "flat",
                    "name": "", "shop_name": "", "_wire_fp": op,
                })
        except Exception as _e:
            print("[warn] osm small footprint load:", _e)

    scene_specs = []

    global _DEEP_WIN_STRIDE, _ROOF_VARIETY_BLOCK, _RES_POLISH_BLOCK
    for sb in subblocks:
        key = sb["key"]
        _DEEP_WIN_STRIDE = 2 if key == "e" else 1
        _ROOF_VARIETY_BLOCK = key in ("c1", "c2", "c3", "c4")
        _RES_POLISH_BLOCK = key not in ("e",)
        bounds = sb["bounds"]
        x0, x1, z0, z1 = bounds
        # Select the per-block smart texture cache BEFORE creating MapScene (MaterialBank reads module TEX_CACHE_DIR)
        _prepare_block_tex_cache(key)
        sc = MapScene(
            name=sb["id"],
            tiles=sb["tiles"],
            anchor_xz=sb["anchor"],
            radius=420.0,
            mask_bounds=[x0, x1, z0, z1],
            cell_size=4.0,
        )
        _register_custom_materials(sc, block_key=key)

        stats = {"blds": 0, "bld_fps": []}
        acc_hulls = []

        def _process_candidate(idx, cand, is_osm):
            wire = cand["_wire_fp"]
            sp = _sample_poly_interior(wire, 6 if is_osm else 8)
            wa = abs(_poly_area(wire))
            wc = _poly_centroid(wire)
            if is_osm:
                for (eh, ea, esp, ec) in acc_hulls:
                    f = sum(1 for q in sp if _pt_in_poly_early(q, eh)) / float(len(sp))
                    if f >= 0.25:
                        return False
            else:
                if _fp_contained_in_any(wire, [(h[0], 0.0, "") for h in acc_hulls]):
                    return False
            _lean_c = bool(cand.get("_lean"))
            _recover_c = bool(cand.get("_recover"))
            if is_osm:
                fp = _safe_footprint(sc, cand["polygon_world"], WORLD_BOUNDS, min_area=4.5, raw_area=float(cand.get("area_m2") or 0.0))
                if fp is None:
                    fp = _fit_footprint_tight(sc, cand, min_area=1.6)
                    _recover_c = True
            else:
                fp = _fit_footprint(sc, cand)
                if fp is None:
                    fp = _fit_footprint_tight(sc, cand, min_area=1.6)
                    _recover_c = True
                # Cycle 7: shifted-shrink fallback for asphalt-wrapped / neighbor-blocked hulls
                if fp is None:
                    fp = _fit_footprint_shifted(sc, cand, min_area=2.5, max_shift=4.0, step=0.5,
                                                avoid_fps=stats["bld_fps"])
                    _recover_c = True
                # if a tight/clipped recovery collides with an earlier footprint, retry shifted-shrink
                if fp is not None and _recover_c and (
                        _fp_overlaps_any(fp, stats["bld_fps"]) or _fp_contained_in_any(fp, stats["bld_fps"])):
                    _sh_fp = _fit_footprint_shifted(sc, cand, min_area=2.5, max_shift=3.5, step=0.5,
                                                    avoid_fps=stats["bld_fps"])
                    if _sh_fp is None:
                        return False
                    fp = _sh_fp
                    _recover_c = True
                if fp is not None and _recover_c:
                    _lean_c = True
            if fp is None:
                return False
            if is_osm:
                if _fp_overlaps_any(fp, stats["bld_fps"]):
                    return False
            else:
                if _fp_contained_in_any(fp, stats["bld_fps"]):
                    return False
                # recovered / clipped footprints must never overlap an existing built footprint
                if _recover_c and _fp_overlaps_any(fp, stats["bld_fps"]):
                    return False
            if _lean_c and not cand.get("_lean"):
                cand = dict(cand)
                cand["_lean"] = True
            try:
                res = _build_compact_building(sc, cand, bounds, idx, key, stats, prefit_fp=fp)
            except Exception as e:
                print(f"[warn] {sb['id']} bld {idx} {cand.get('id')} failed: {e}")
                return False
            if res is not None:
                acc_hulls.append((wire, wa, _sample_poly_interior(wire, 6), wc))
                return True
            return False

        idx_c = 0
        for cand in gt_cands[key]:
            if _process_candidate(idx_c, cand, False):
                idx_c += 1
        n_gt_built = stats["blds"]
        for cand in osm_cands[key]:
            if _process_candidate(idx_c, cand, True):
                idx_c += 1
        n_osm_built = stats["blds"] - n_gt_built
        print(f"  [tris after blds] {sb['id']}: {sc.mesh.triangle_count()} (gt={n_gt_built}, osm_small={n_osm_built}, total={stats['blds']})")

        placed_trees = []
        sb["detail_fn"](sc, bounds, placed_trees, stats)
        print(f"  [tris after details] {sb['id']}: {sc.mesh.triangle_count()} (trees={len(sc.tree_instances)})")

        glb_path = os.path.join(LANDMARKS_DIR, f"{sb['id']}.glb")
        manifest_path = os.path.join(SDIR, "build", f"{sb['id']}_manifest.json")
        ok, rep = sc.build_and_verify(
            glb_path,
            max_mib=2.20,
            out_manifest_json=manifest_path,
            raise_on_fail=False,
        )
        size_mib = os.path.getsize(glb_path) / (1048576.0) if os.path.exists(glb_path) else 0.0
        print(f"[{sb['id']}] ok={ok} size={size_mib:.2f}MiB blds={stats['blds']} tris={sc.mesh.triangle_count()} trees={len(sc.tree_instances)}")
        if not ok:
            print("  report errors:", rep.get("errors", [])[:8])
            print("  road_hits:", rep.get("road_hits"), rep.get("road_hit_details", [])[:4])

        scene_specs.append({
            "scene": sc,
            "id": sb["id"],
            "name": sb["name"],
            "glb": glb_path,
            "report": rep,
        })

    res = kbk.register_sector_scenes(SECTOR_ID, scene_specs, supersedes=[])
    print("register_sector_scenes result:", {k: v for k, v in res.items() if k in ("ok", "n_entries", "n_trees", "n_masks", "overlaps", "total_masks")} if isinstance(res, dict) else res)

    # Pin exact world anchor groundAnchor/yOffset=0 on GLB entries
    with open(ksh.LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm_data = json.load(f)
    sec_entries = [dict(e) for e in lm_data.get("buildings", []) if e.get("sectorId") == SECTOR_ID]
    for e in sec_entries:
        if "_tree_" not in str(e.get("id", "")) and "tree_" not in os.path.basename(str(e.get("glb", ""))):
            e["groundAnchor"] = [round(float(e["x"]), 2), round(float(e["z"]), 2)]
            e["yOffset"] = 0.0
    ksh.register_sector_entries(SECTOR_ID, sec_entries, supersedes=[])
    print("DONE KS-099 Cycle 8 build.")


if __name__ == "__main__":
    build_sector()
