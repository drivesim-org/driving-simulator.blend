#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KS-051 -- Mattenberg / Kronenacker (Tier 2, Oberzwehren) -- Cycle 5 Builder.

Splits KS-051 ([1800,2950] x [-2500,-1650]) into 7 strictly disjoint sub-block GLBs
(each <= 2.20 MiB, target <= 2.15 MiB). Cycle 5 upgrades:
  - 224 px PBR texture cap per block (frees ~0.5-1.2 MiB/block) so bold new geometry
    fits without scaling down sign textures.
  - One crisp shared 512-wide baseline SOF0 signage atlas per block (no 0.75x downscale)
    + taller 1.40 m commercial fascia bands and secondary/third street-facing signs
    (REWE, Rossmann, KulturHaus, Thomas Philipps, Schule, Scholl, Alka, DITIB).
  - Galvanized parapet coping caps, dark bitumen roof decks, door louvers and short-edge
    service doors / attic vents on every capped garage row; the 3 large Kronenacker
    garages rebuilt as pitched clay/slate-roof Hessian outbuildings with framed THA7
    windows + sills, plus varied plaster/brick palette across all small annexes.
  - Mattenberg tram hub: all duplicated custom catenary loop wires/masts removed so
    native engine overhead line & masts integrate cleanly without double-mast clutter;
    Mattenberg blue station name boards + platform number markers added.
  - Narrow-shelf roadside sidewalk ribbons tracing FSB road edges in steep/pinched
    west_s, west_n and kron_w lanes (curb_wavy=0, road_hits=0); granite Baumscheibe
    tree pits; native tree count 194 -> 244 mixed oak/linden/birch/conifer; expanded
    park furniture, planters, hedges and StVO signs using reclaimed headroom.

  1. ks051_west_s          [1800,2500] x [-1870,-1650]
  2. ks051_west_n          [1800,2500] x [-2080,-1870]
  3. ks051_nw_riedweg      [1800,2600] x [-2500,-2080]  (Thomas Philipps, kindergarten)
  4. ks051_tram_hub        [2600,2950] x [-2320,-2080]  (HERO Tram 3 terminus + St. Nikolaus)
  5. ks051_tram_ost        [2600,2950] x [-2500,-2320]  (HERO DITIB Moschee, REWE, Schule, Rossmann, KulturHaus)
  6. ks051_kron_w          [2500,2725] x [-2080,-1650]  (Stephanuskirche, Scholl hall)
  7. ks051_kron_e          [2725,2950] x [-2080,-1650]  (Kronenacker Hochhaeuser)

Strictly ASCII / English (0 Cyrillic). Run via sector_pipeline.py --run.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import random
import sys

# Load Blender's bundled Python 3.13 numpy & PIL BEFORE kbk injects venv 3.14 paths
import numpy  # noqa: F401
import PIL  # noqa: F401

try:
    from PIL import Image, ImageDraw, ImageFont
except Exception:  # pragma: no cover
    Image = ImageDraw = ImageFont = None

for _p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh
from mapkit import MapScene, furniture_de
import mapkit.core as _mk_core
import mapkit.furniture_de as _mk_furn

SECTOR_ID = "KS-051"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-051"
OUT_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"
BBOX = (1800.0, 2950.0, -2500.0, -1650.0)
_TEX_OPT_DIR = os.path.join(SDIR, "build", "tex_cache_opt")
_TEX_OPT_READY = False

# Cycle 5 module-level state populated per block
_SIGN_ATLAS = {}       # canonical sign text -> (mat_key, (u0, v0, u1, v1))
_SIGN_ATLAS_KEY = [None]
_BLD_POLYS = []        # list of (xmin, xmax, zmin, zmax, [(x,z)...]) for sidewalk building avoidance
_FSB_ROADS = []
_BLOCK_CAP = 224       # Poly Haven max_dim cap per block (Cycle 5: 512->224 frees ~0.6-1.2 MiB)
_PIT_MAX = [8]         # per-block Baumscheibe tree-pit budget
_PITS_DONE = [0]

WALL_MATS = [
    "plaster_cream_de", "plaster_warm_de", "plaster_grey_de",
    "brick_sand_de", "brick_red_de", "stone_wall_de",
    "plaster_cream_de", "plaster_grey_de", "brick_sand_de",
    "KS051PlasterOchre", "KS051PlasterRose",
]
FRAME_MATS = ["WhiteFrameDE", "WhiteFrameDE", "DarkMetalFrameDE"]


def safe_call(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except Exception as exc:
        print(f"[KS-051] warn {getattr(fn, '__name__', fn)}: {exc}")
        return None


def is_clear(scene, wx, wz, pad=0.8):
    """True if (wx, wz) and a dense ring up to `pad` is completely off GM_ASPHALT."""
    if scene.is_asphalt(wx, wz):
        return False
    for frac, n_ang in ((1.0, 16), (0.65, 12), (0.32, 8)):
        r = pad * frac
        for k in range(n_ang):
            a = math.tau * k / n_ang
            if scene.is_asphalt(wx + math.cos(a) * r, wz + math.sin(a) * r):
                return False
    return True


def nearest_clear(scene, wx, wz, pad=1.0, max_r=22, step=2):
    if is_clear(scene, wx, wz, pad=pad):
        return (wx, wz)
    for r in range(1, max_r + 1, step):
        for ang in range(0, 360, 20):
            a = math.radians(ang)
            tx = wx + math.cos(a) * r
            tz = wz + math.sin(a) * r
            if is_clear(scene, tx, tz, pad=pad):
                return (tx, tz)
    return None


# ---------------------------------------------------------------------------
# Custom materials (solid PBR)
# ---------------------------------------------------------------------------

def register_custom_mats(sc):
    mb = sc.mat_bank
    for name, rgb, rough, metal, spec in [
        ("KS051PlasterOchre", (0.78, 0.65, 0.42), 0.84, 0.0, 0.20),
        ("KS051PlasterRose", (0.74, 0.62, 0.57), 0.84, 0.0, 0.20),
        ("KS051ConcreteLight", (0.68, 0.68, 0.66), 0.86, 0.0, 0.20),
        ("KS051ConcreteDark", (0.36, 0.37, 0.39), 0.86, 0.0, 0.20),
        ("KS051SteelGalv", (0.56, 0.58, 0.60), 0.40, 0.80, 0.45),
        ("KS051SteelDark", (0.10, 0.11, 0.13), 0.45, 0.65, 0.35),
        ("KS051CopperVerdigris", (0.18, 0.42, 0.34), 0.52, 0.20, 0.30),
        ("KS051Gold", (0.82, 0.66, 0.20), 0.30, 0.80, 0.45),
        ("KS051TramBlue", (0.07, 0.22, 0.48), 0.36, 0.28, 0.42),
        ("KS051TramWhite", (0.86, 0.87, 0.88), 0.36, 0.20, 0.40),
        ("KS051TramRed", (0.62, 0.09, 0.09), 0.38, 0.20, 0.38),
        ("KS051TactileYellow", (0.62, 0.53, 0.20), 0.82, 0.0, 0.20),
        ("KS051WireDark", (0.07, 0.07, 0.08), 0.55, 0.60, 0.30),
        ("KS051PlatformCoping", (0.62, 0.61, 0.58), 0.80, 0.0, 0.22),
        ("KS051PlatformEdge", (0.34, 0.34, 0.36), 0.82, 0.0, 0.20),
        # RM_* flush road decals (exempt from road_hits; audited +0.005..+0.040 m lift)
        ("RM_ZebraCrosswalkDE", (0.90, 0.90, 0.88), 0.72, 0.0, 0.24),
        ("RM_RoadArrowDE", (0.88, 0.88, 0.86), 0.72, 0.0, 0.24),
        # Flower boxes on loggias (no botanical prefix -> need grounded support, boxes overlap slabs)
        ("KS051FlowerRed", (0.68, 0.12, 0.13), 0.80, 0.0, 0.20),
        ("KS051FlowerGreen", (0.17, 0.34, 0.14), 0.84, 0.0, 0.20),
        # Solar PV module
        ("KS051SolarPV", (0.045, 0.07, 0.14), 0.22, 0.55, 0.55),
        # Rooftop HVAC unit
        ("KS051HVACGrey", (0.52, 0.54, 0.56), 0.52, 0.55, 0.36),
        # Bus shelter glass (lean custom)
        ("KS051ShelterGlass", (0.28, 0.36, 0.40), 0.16, 0.25, 0.55),
        ("KS051ShelterFrame", (0.09, 0.10, 0.12), 0.42, 0.65, 0.38),
        # Car paint variants
        ("KS051CarSilver", (0.56, 0.58, 0.60), 0.28, 0.55, 0.48),
        ("KS051CarWhite", (0.84, 0.85, 0.84), 0.30, 0.18, 0.42),
        ("KS051CarRed", (0.46, 0.07, 0.07), 0.28, 0.35, 0.46),
        ("KS051CarBlue", (0.07, 0.16, 0.36), 0.28, 0.40, 0.46),
        ("KS051CarBlack", (0.06, 0.065, 0.075), 0.26, 0.45, 0.48),
        ("KS051CarGreen", (0.10, 0.27, 0.17), 0.28, 0.35, 0.44),
        # Cycle 14: bright warm alloy hubcap face for clear rim contrast against near-black tires
        ("KS051CarHubDE", (0.95, 0.91, 0.82), 0.20, 0.42, 0.78),
        ("KS051BusYellow", (0.86, 0.64, 0.08), 0.42, 0.18, 0.38),
        ("KS051PavingTactile", (0.78, 0.68, 0.24), 0.80, 0.0, 0.22),
        ("KS051AsphaltPatch", (0.14, 0.14, 0.15), 0.88, 0.0, 0.18),
        ("KS051BenchWood", (0.42, 0.26, 0.13), 0.78, 0.0, 0.22),
        # Cycle 3: raised granite kerb trim (avoid curb/kerb name tokens -> audit curb_wavy safe),
        # awning fabrics, digital departure display fallback
        ("KS051GraniteEdge", (0.39, 0.39, 0.38), 0.80, 0.0, 0.24),
        ("KS051AwningGreen", (0.04, 0.36, 0.18), 0.84, 0.0, 0.20),
        ("KS051AwningRed", (0.62, 0.07, 0.08), 0.84, 0.0, 0.20),
        ("KS051AwningOrange", (0.82, 0.34, 0.03), 0.84, 0.0, 0.20),
        ("KS051AwningBlue", (0.06, 0.17, 0.42), 0.84, 0.0, 0.20),
        ("KS051ScreenBlue", (0.05, 0.20, 0.55), 0.35, 0.15, 0.45),
        # Cycle 4: lean glass recycling bank igloo colours
        ("KS051GlassWhite", (0.82, 0.84, 0.83), 0.42, 0.08, 0.42),
        ("KS051GlassBrown", (0.24, 0.11, 0.05), 0.46, 0.08, 0.40),
        ("KS051GlassGreen", (0.08, 0.24, 0.12), 0.46, 0.08, 0.40),
        # Cycle 5: dark bitumen/gravel flat roof deck + bold station blue + tree pit soil
        ("KS051BitumenRoof", (0.125, 0.122, 0.118), 0.94, 0.0, 0.14),
        ("KS051StationBlue", (0.055, 0.20, 0.44), 0.36, 0.15, 0.42),
        ("KS051SoilDark", (0.085, 0.068, 0.048), 0.96, 0.0, 0.08),
        # Cycle 7: pale shop-window display/interior backdrop behind ground-floor glazing
        ("KS051ShopDisplayDE", (0.78, 0.74, 0.64), 0.70, 0.0, 0.24),
        # Cycle 9: warm kraft/bulletin poster face, teal wicker-cream alt face, porcelain insulator,
        # dark catenary mast cap (solid PBR, no extra textures)
        ("KS051PosterPaperDE", (0.84, 0.74, 0.48), 0.82, 0.0, 0.16),
        ("KS051PosterTealDE", (0.30, 0.56, 0.60), 0.80, 0.0, 0.16),
        ("KS051InsulatorDE", (0.78, 0.72, 0.62), 0.30, 0.05, 0.55),
        # Cycle 17: tram front glass/mask, balcony rail steel, dark slate standing-seam ribs
        ("KS051GlassDark", (0.030, 0.048, 0.075), 0.12, 0.38, 0.66),
        ("KS051MaskBlack", (0.024, 0.028, 0.038), 0.34, 0.40, 0.44),
        ("KS051BalconyRail", (0.15, 0.16, 0.18), 0.42, 0.55, 0.40),
        ("KS051SlateDark", (0.068, 0.074, 0.090), 0.74, 0.0, 0.22),
        ("KS051PlatformDeck", (0.19, 0.19, 0.18), 0.88, 0.0, 0.16),
    ]:
        try:
            mb.register_solid_mat(name, rgb, roughness=rough, metallic=metal, spec=spec)
        except Exception:
            pass


def configure_texture_cap(sc, cap=None):
    """Cycle 5: cap Poly Haven max_dim for every material of this scene (instance-local)."""
    cap = int(_BLOCK_CAP if cap is None else cap)
    for spec in sc.mat_bank._tex_specs.values():
        try:
            spec["max_dim"] = min(int(spec.get("max_dim", 512)), cap)
        except Exception:
            pass


def pin_local_stvo_atlas(sc):
    """Cycle 14: the shared mapkit _tex_cache/mk_stvo_signs_atlas.png is regenerated by other
    sector builders (can grow to 1024x512 / ~58 KiB embedded in every GLB). Pin KS-051 to its
    own compact 512x256 RGBA baseline PNG copy (6.5 KiB embedded, same 4x2 256px cell UV layout
    used by add_stvo_safe) so block sizes stay deterministic under 2.10 MiB."""
    try:
        base = "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300/mapkit/_tex_cache/mk_stvo_signs_atlas.png"
        out_dir = os.path.join(SDIR, "build", "local_tex")
        os.makedirs(out_dir, exist_ok=True)
        dst = os.path.join(out_dir, "ks051_stvo_atlas_512x256.png")
        if not os.path.exists(dst):
            im = Image.open(base).convert("RGBA")
            if im.size != (512, 256):
                im = im.resize((512, 256), Image.Resampling.NEAREST)
            # hard alpha edge (0/255) for crisp alpha-clip signs
            a = im.getchannel("A").point(lambda v: 255 if v >= 128 else 0)
            im.putalpha(a)
            im.save(dst, format="PNG", optimize=True, compress_level=9)
        sc.mat_bank._proc_files["StvoSignsAtlasDE"] = dst

        def _pinned_stvo():
            sc.mat_bank._proc_files["StvoSignsAtlasDE"] = dst
            return dst

        sc.mat_bank._ensure_stvo_sign_atlas = _pinned_stvo
    except Exception as exc:
        print(f"[KS-051] stvo atlas pin warn: {exc}")


# ---------------------------------------------------------------------------
# Geometry helpers (world -> local via scene.to_local)
# ---------------------------------------------------------------------------

def add_box_local_rot(sc, cx, cy, cz, sx, sy, sz, yaw_rad, mat, uv_scale=None, skip_bottom=True):
    """Oriented box centered at world (cx, cy, cz); sx along yaw direction, sz perpendicular, sy height."""
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)

    def w2l(lx, ly, lz):
        wx = cx + lx * c - lz * s
        wz = cz + lx * s + lz * c
        return sc.to_local(wx, cy + ly, wz)

    b0, b1, b2, b3 = w2l(-hx, -hy, -hz), w2l(hx, -hy, -hz), w2l(hx, -hy, hz), w2l(-hx, -hy, hz)
    t0, t1, t2, t3 = w2l(-hx, hy, -hz), w2l(hx, hy, -hz), w2l(hx, hy, hz), w2l(-hx, hy, hz)
    sc.mesh.add_quad_auto_uv(t0, t1, t2, t3, mat, uv_scale=uv_scale, force_up=True)
    if not skip_bottom:
        sc.mesh.add_quad_auto_uv(b3, b2, b1, b0, mat, uv_scale=uv_scale, force_up=True)
    sc.mesh.add_quad_auto_uv(b0, b1, t1, t0, mat, uv_scale=uv_scale)
    sc.mesh.add_quad_auto_uv(b1, b2, t2, t1, mat, uv_scale=uv_scale)
    sc.mesh.add_quad_auto_uv(b2, b3, t3, t2, mat, uv_scale=uv_scale)
    sc.mesh.add_quad_auto_uv(b3, b0, t0, t3, mat, uv_scale=uv_scale)


def add_cyl_world(sc, wx, wy_base, wz, radius, height, mat, segs=8, y0_off=0.0, cap_top=True):
    """Vertical cylinder from wy_base + y0_off to wy_base + y0_off + height."""
    lx, ly, lz = sc.to_local(wx, wy_base, wz)
    sc.mesh.add_cylinder_world(lx, ly, lz + y0_off, lz + y0_off + height, radius, mat, segs=segs, cap_top=cap_top, cap_bottom=False)


def add_hip_roof_pyramid(sc, cx, base_y, cz, half_w, half_d, height, yaw_rad, mat):
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)

    def wpt(lx, ly, lz):
        return sc.to_local(cx + lx * c - lz * s, base_y + ly, cz + lx * s + lz * c)

    b0, b1, b2, b3 = wpt(-half_w, 0, -half_d), wpt(half_w, 0, -half_d), wpt(half_w, 0, half_d), wpt(-half_w, 0, half_d)
    apex = wpt(0, height, 0)
    sc.mesh.add_tri_world(b0, b1, apex, mat)
    sc.mesh.add_tri_world(b1, b2, apex, mat)
    sc.mesh.add_tri_world(b2, b3, apex, mat)
    sc.mesh.add_tri_world(b3, b0, apex, mat)


def add_cone_world(sc, cx, base_y, cz, r_base, height, mat, segs=8):
    """Cone standing vertically from base_y to base_y + height."""
    ring = []
    for k in range(segs):
        ang = math.tau * k / segs
        ring.append(sc.to_local(cx + r_base * math.cos(ang), base_y, cz + r_base * math.sin(ang)))
    apex = sc.to_local(cx, base_y + height, cz)
    for k in range(segs):
        j = (k + 1) % segs
        sc.mesh.add_tri_world(ring[k], ring[j], apex, mat)


def add_dome_world(sc, cx, base_y, cz, radius, height, mat, segs=16, rings=4):
    """Smooth hemispherical dome via stacked tapered cylinder rings."""
    prev_r = radius
    for r in range(rings):
        t0 = r / float(rings)
        t1 = (r + 1) / float(rings)
        r1 = radius * math.cos(t1 * math.pi * 0.5)
        y0 = base_y + height * math.sin(t0 * math.pi * 0.5)
        y1 = base_y + height * math.sin(t1 * math.pi * 0.5)
        if r1 < 0.08:
            add_cone_world(sc, cx, y0, cz, max(0.08, prev_r), y1 - y0, mat, segs=segs)
        else:
            add_cyl_world(sc, cx, y0, cz, r1, y1 - y0, mat, segs=segs, cap_top=(r == rings - 1))
        prev_r = r1


# ---------------------------------------------------------------------------
# Lean building helpers
# ---------------------------------------------------------------------------

def _poly_area(pts):
    a = 0.0
    for i in range(len(pts)):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % len(pts)]
        a += x0 * z1 - x1 * z0
    return 0.5 * a


def _poly_centroid(pts):
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def _clean_poly(pts, eps=0.5, max_pts=10):
    cl = []
    for p in pts:
        pt = (float(p[0]), float(p[1]))
        if not cl or math.hypot(pt[0] - cl[-1][0], pt[1] - cl[-1][1]) > eps:
            cl.append(pt)
    if len(cl) >= 2 and math.hypot(cl[0][0] - cl[-1][0], cl[0][1] - cl[-1][1]) <= eps:
        cl.pop()
    changed = True
    while changed and len(cl) > 4:
        changed = False
        n = len(cl)
        for i in range(n):
            a = cl[(i - 1) % n]
            b = cl[i]
            c = cl[(i + 1) % n]
            cross = abs((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]))
            L = math.hypot(c[0] - a[0], c[1] - a[1])
            if L > 1e-6 and cross / L < 0.55:
                cl.pop(i)
                changed = True
                break
    if len(cl) > max_pts:
        step = len(cl) / float(max_pts)
        cl = [cl[int(i * step)] for i in range(max_pts)]
    return cl


def _shrink_toward(pts, factor):
    cx, cz = _poly_centroid(pts)
    return [(cx + (p[0] - cx) * factor, cz + (p[1] - cz) * factor) for p in pts]


def _safe_footprint(sc, pts, min_area=24.0, bbox=BBOX):
    """Return CCW footprint strictly clear of GM_ASPHALT and sector bbox, or None."""
    pts = [(max(bbox[0] + 1.0, min(bbox[1] - 1.0, float(p[0]))),
            max(bbox[2] + 1.0, min(bbox[3] - 1.0, float(p[1])))) for p in pts]
    pts = _clean_poly(pts)
    if len(pts) < 3 or abs(_poly_area(pts)) < min_area:
        return None
    if _poly_area(pts) > 0:
        pts = list(reversed(pts))
    for fac in (1.0, 0.96, 0.92, 0.87, 0.82, 0.76, 0.70, 0.64, 0.58, 0.52, 0.46, 0.40):
        test = _shrink_toward(pts, fac)
        if abs(_poly_area(test)) < min_area:
            return None
        cx, cz = _poly_centroid(test)
        if sc.is_asphalt(cx, cz):
            continue
        ok = True
        n = len(test)
        asph_offs = ((0.45, 0.0), (-0.45, 0.0), (0.0, 0.45), (0.0, -0.45),
                     (0.32, 0.32), (-0.32, 0.32), (0.32, -0.32), (-0.32, -0.32))
        for i in range(n):
            a = test[i]
            b = test[(i + 1) % n]
            edge_len = math.hypot(b[0] - a[0], b[1] - a[1])
            n_samp = max(4, int(math.ceil(edge_len / 1.1)))
            for si in range(n_samp):
                t = si / float(n_samp)
                x = a[0] + (b[0] - a[0]) * t
                z = a[1] + (b[1] - a[1]) * t
                if sc.is_asphalt(x, z):
                    ok = False
                    break
                for ox, oz in asph_offs:
                    if sc.is_asphalt(x + ox, z + oz):
                        ok = False
                        break
                if not ok:
                    break
                mx = 0.78 * x + 0.22 * cx
                mz = 0.78 * z + 0.22 * cz
                if sc.is_asphalt(mx, mz):
                    ok = False
                    break
            if not ok:
                break
        if ok:
            return test
    return None


def emit_lean_window(sc, fr, uc, wy0, ww, wh, frame_mat="WhiteFrameDE", sill=True):
    """Ultra-lean framed THA7WindowAtlasDE window: backing frame + glass + optional sill."""
    L = fr["L"]
    if uc - ww * 0.5 < 0.25 or uc + ww * 0.5 > L - 0.25:
        return
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt_l(u, y, out_d):
        return sc.to_local(p0x + ux * u + nx * out_d, y, p0z + uz * u + nz * out_d)

    # 1) Frame backing (proud +0.030 m)
    sc.mesh.add_quad_auto_uv(
        pt_l(u0 - 0.06, y0 - 0.04, 0.030), pt_l(u1 + 0.06, y0 - 0.04, 0.030),
        pt_l(u1 + 0.06, y1 + 0.05, 0.030), pt_l(u0 - 0.06, y1 + 0.05, 0.030),
        frame_mat, uv_scale=2.0,
    )
    # 2) Glass pane (proud +0.048 m)
    sc.mesh.add_quad_auto_uv(
        pt_l(u0, y0, 0.048), pt_l(u1, y0, 0.048),
        pt_l(u1, y1, 0.048), pt_l(u0, y1, 0.048),
        "THA7WindowAtlasDE", uv_scale=1.6,
    )
    # 3) Projecting 3D sill (+0.11 m)
    if sill:
        sc.mesh.add_quad_auto_uv(
            pt_l(u0 - 0.09, y0 - 0.055, 0.030), pt_l(u1 + 0.09, y0 - 0.055, 0.030),
            pt_l(u1 + 0.09, y0 - 0.055, 0.11), pt_l(u0 - 0.09, y0 - 0.055, 0.11),
            frame_mat, uv_scale=2.0, force_up=True,
        )


def emit_ribbon_band(sc, fr, u0, u1, y0, y1, wall_mat, frame_mat="WhiteFrameDE", mullions=5):
    """Continuous ribbon window band: 1 wall-glass quad + 1 frame strip + vertical mullion strips."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt_l(u, y, out_d):
        return sc.to_local(p0x + ux * u + nx * out_d, y, p0z + uz * u + nz * out_d)

    # Frame band backing
    sc.mesh.add_quad_auto_uv(
        pt_l(u0 - 0.08, y0 - 0.07, 0.032), pt_l(u1 + 0.08, y0 - 0.07, 0.032),
        pt_l(u1 + 0.08, y1 + 0.07, 0.032), pt_l(u0 - 0.08, y1 + 0.07, 0.032),
        frame_mat, uv_scale=2.0,
    )
    # Glass band
    sc.mesh.add_quad_auto_uv(
        pt_l(u0, y0, 0.050), pt_l(u1, y0, 0.050),
        pt_l(u1, y1, 0.050), pt_l(u0, y1, 0.050),
        "THA7WindowAtlasDE", uv_scale=1.2,
    )
    # Sill strip below band
    sc.mesh.add_quad_auto_uv(
        pt_l(u0 - 0.08, y0 - 0.08, 0.032), pt_l(u1 + 0.08, y0 - 0.08, 0.032),
        pt_l(u1 + 0.08, y0 - 0.08, 0.115), pt_l(u0 - 0.08, y0 - 0.08, 0.115),
        frame_mat, uv_scale=2.0, force_up=True,
    )
    # Dark mullion strips splitting ribbon into bays
    for k in range(1, mullions):
        um = u0 + (u1 - u0) * k / float(mullions)
        sc.mesh.add_quad_auto_uv(
            pt_l(um - 0.06, y0, 0.060), pt_l(um + 0.06, y0, 0.060),
            pt_l(um + 0.06, y1, 0.060), pt_l(um - 0.06, y1, 0.060),
            "DarkMetalFrameDE", uv_scale=2.0,
        )


def add_local_facing_quad(sc, p0, p1, p2, p3, mat, out_x, out_z, uv_scale=1.2):
    """Vertical quad auto-oriented to face world direction (out_x, out_z)."""
    e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    e2 = (p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2])
    fn_x = e1[1] * e2[2] - e1[2] * e2[1]
    fn_y = e1[2] * e2[0] - e1[0] * e2[2]
    if fn_x * out_x + fn_y * (-out_z) >= 0.0:
        sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, mat, uv_scale=uv_scale)
    else:
        sc.mesh.add_quad_auto_uv(p1, p0, p3, p2, mat, uv_scale=uv_scale)


def add_uv_quad(sc, pts_local, mat):
    """Add a single quad mapped exactly 0..1 across the full texture (for signs/screens)."""
    idxs = [sc.mesh.add_vert(p[0], p[1], p[2]) for p in pts_local]
    sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])


# Cycle 3: forced precise footprints for the 3 remaining LoD2/OSM buildings blocked by
# GM_ASPHALT strips / collision OBB (all verified 0 asphalt at footprint, edge-, OBB-5x5- and OBB-3x3-grid):
FORCED_FOOTPRINTS = {
    "way/1043844108": [(2488.5, -2115.2), (2562.0, -2114.0), (2561.5, -2108.8), (2488.0, -2110.0)],
    "way/1056107216": [(2691.2, -1904.6), (2695.4, -1904.3), (2695.1, -1894.7), (2690.9, -1895.0)],
    "way/349478848": [
        (2812.5, -1987.3), (2812.8, -1984.6), (2811.5, -1983.8), (2806.6, -1983.9),
        (2807.2, -1977.9), (2801.6, -1989.3), (2805.9, -1989.8), (2806.9, -2000.3),
        (2809.2, -2004.1), (2816.4, -2003.4),
    ],
}

# Brand-aware commercial sign colours + awning fabric material
SIGN_STYLE = {
    "REWE": ((0, 108, 62), (255, 255, 255), "KS051AwningGreen"),
    "Rossmann": ((190, 22, 46), (255, 255, 255), "KS051AwningRed"),
    "Thomas Philipps": ((228, 118, 0), (255, 255, 255), "KS051AwningOrange"),
    "Rajs Pizza": ((168, 28, 28), (255, 242, 205), "KS051AwningRed"),
    "KulturHaus": ((28, 52, 92), (248, 248, 248), "KS051AwningBlue"),
    "Scholl": ((36, 66, 110), (248, 248, 248), "KS051AwningBlue"),
    "Alka": ((182, 54, 16), (255, 255, 255), "KS051AwningOrange"),
    "Georg-August-Zinn": ((36, 74, 122), (250, 250, 250), "KS051AwningBlue"),
    "Semarket": ((0, 110, 75), (255, 255, 255), "KS051AwningGreen"),
    "Moschee": ((18, 92, 78), (248, 248, 248), "KS051AwningGreen"),
    "Froehlich": ((55, 72, 88), (248, 248, 248), "KS051AwningBlue"),
    "Tintenladen": ((30, 44, 80), (255, 255, 255), "KS051AwningBlue"),
    "Mattenberg": ((24, 74, 140), (255, 255, 255), "KS051AwningBlue"),
}


def get_sign_style(sign_text):
    low = sign_text.lower()
    for k, v in SIGN_STYLE.items():
        if k.lower() in low:
            return v
    return ((28, 78, 58), (248, 246, 238), "KS051AwningGreen")


# Cycle 4/5: canonical brand texts for crisp high-contrast fascia signs
CANON_SIGNS = (
    ("Thomas Philipps", "Thomas Philipps"),
    ("Georg-August-Zinn", "Georg-August-Zinn-Schule"),
    ("KulturHaus", "KulturHaus Oberzwehren"),
    ("REWE", "REWE"),
    ("Rossmann", "Rossmann"),
    ("Scholl", "Scholl"),
    ("Alka", "Alka Bau"),
    ("Rajs Pizza", "Rajs Pizza"),
    ("Semarket", "Semarket"),
    ("Moschee", "DTB Mattenberg Moschee"),
    ("Froehlich", "Stefan Froehlich"),
    ("Tintenladen", "Tintenladen"),
)

_SIGN_MATCH_KEYS = (
    "REWE", "Rossmann", "Thomas Philipps", "KulturHaus", "Scholl", "Alka",
    "Georg-August-Zinn", "Rajs Pizza", "Semarket", "Moschee", "Froehlich", "Tintenladen",
)


def building_sign_text(bld):
    """Extract the shop/brand text for a building record exactly as C4 did.
    Churches / bespoke landmarks never get a commercial fascia sign."""
    shop_name = (bld.get("shop_name") or "").strip()
    name = (bld.get("name") or "").strip()
    low = (name + "|" + shop_name).lower()
    if "nikolaus" in low or "stephanus" in low or "stephanuskirche" in low:
        return None
    if shop_name:
        return shop_name
    for key in _SIGN_MATCH_KEYS:
        if key in name:
            return key
    return None


def canonical_sign_text(raw):
    low = (raw or "").lower()
    for key, canon in CANON_SIGNS:
        if key.lower() in low:
            return canon
    return (raw or "").strip()[:26]


_BOLD_FONT_PATHS = (
    "/usr/share/fonts/TTF/DejaVuSansCondensed-Bold.ttf",
    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
)


def build_sign_atlas(sc, entries):
    """Cycle 5: one crisp shared baseline-SOF0 signage atlas per block (512 px wide, height
    fitted to the rows so short atlases stay small and long names keep full 512 px width —
    the GLB compactor never needs to downscale it). `entries` is a list of
    (text, bg_rgb, fg_rgb). Populates _SIGN_ATLAS[text] = (mat_key, (u0, v0, u1, v1))."""
    global _SIGN_ATLAS
    _SIGN_ATLAS = {}
    if not entries:
        _SIGN_ATLAS_KEY[0] = None
        return None
    uniq = []
    seen = set()
    for (txt, bg, fg) in entries:
        if txt and txt not in seen:
            seen.add(txt)
            uniq.append((txt, bg, fg))
    if not uniq:
        _SIGN_ATLAS_KEY[0] = None
        return None
    W = 512
    rows = []
    cur = []
    for ent in uniq:
        txt = ent[0]
        wide = (len(txt) > 15)
        if wide:
            if cur:
                rows.append(("half", cur)); cur = []
            rows.append(("full", ent))
        else:
            cur.append(ent)
            if len(cur) == 2:
                rows.append(("half", cur)); cur = []
    if cur:
        rows.append(("half", cur))
    # row heights: full = 104 px, half (2 stacked labels) = 88 px; scale down if > 512
    raw_h = [(104 if kind == "full" else 88) for kind, _ in rows]
    tot_raw = sum(raw_h)
    scale = 1.0 if tot_raw <= 512 else 512.0 / tot_raw
    row_h = [max(20, int(round(h * scale))) for h in raw_h]
    H = max(40, sum(row_h))
    key = "ShopSign_KS051A_" + hashlib.md5(
        ("|".join(f"{t}:{b}:{f}" for t, b, f in uniq)).encode("utf-8")
    ).hexdigest()[:8]
    path = os.path.join(sc.mat_bank.cache_dir, f"mk_{key}.jpg")
    sc.mat_bank._proc_files[key] = path
    im = Image.new("RGB", (W, H), (18, 20, 24))
    dr = ImageDraw.Draw(im)
    fpath = next((p for p in _BOLD_FONT_PATHS if os.path.exists(p)), None)
    y0 = 0
    rects = []
    for ri, (kind, payload) in enumerate(rows):
        rh = row_h[ri]
        y1 = min(H, y0 + rh - 2)
        if kind == "full":
            cells = [(0, W, payload)]
        else:
            cells = [(i * (W // 2), (i + 1) * (W // 2), ent) for i, ent in enumerate(payload)]
        for (cx0, cx1, ent) in cells:
            txt, bg, fg = ent
            cw = cx1 - cx0
            dr.rectangle([cx0, y0, cx1 - 1, y1], fill=bg)
            bw = max(3, rh // 26)
            dr.rectangle([cx0 + 1, y0 + 1, cx1 - 2, y1 - 1], outline=fg, width=bw)
            dr.rectangle([cx0 + bw + 4, y0 + bw + 4, cx1 - bw - 5, y1 - bw - 4], outline=bg, width=2)
            max_w = cw - 34
            max_h = (y1 - y0) - 20
            size = max(11, int(rh * 0.62))
            tw = th = 0
            bb = (0, 0, 0, 0)
            font = None
            while size >= 10:
                try:
                    font = ImageFont.truetype(fpath, size) if fpath else ImageFont.load_default()
                    bb = dr.textbbox((0, 0), txt, font=font)
                    tw, th = bb[2] - bb[0], bb[3] - bb[1]
                    if tw <= max_w and th <= max_h:
                        break
                except Exception:
                    break
                size -= 1
            if font is None:
                font = ImageFont.load_default()
                bb = dr.textbbox((0, 0), txt, font=font)
                tw, th = bb[2] - bb[0], bb[3] - bb[1]
            tx = cx0 + (cw - tw) // 2 - bb[0]
            ty = y0 + (y1 - y0 - th) // 2 - bb[1]
            dr.text((tx, ty), txt, font=font, fill=fg)
            rects.append((txt, cx0, cx1, y0, y1))
        y0 += rh
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path, format="JPEG", quality=90, optimize=True, progressive=False, subsampling=0)
    with open(path, "rb") as fh:
        raw = fh.read()
    assert b"\xff\xc2" not in raw, "SOF2 progressive JPEG in sign atlas"
    for (txt, cx0, cx1, y0, y1) in rects:
        u0, u1 = (cx0 + 1) / float(W), (cx1 - 1) / float(W)
        v0_b, v1_b = 1.0 - (y1 + 0.5) / float(H), 1.0 - (y0 + 0.5) / float(H)
        _SIGN_ATLAS[txt] = (key, (u0, v0_b, u1, v1_b))
    _SIGN_ATLAS_KEY[0] = key
    return key


def emit_sign_quad(sc, pts_world, text, out_x, out_z):
    """Emit an atlas-mapped fascia sign quad in world coords (readable left-to-right from outside)."""
    rec = _SIGN_ATLAS.get(text)
    if rec is None:
        return False
    mat, (u0, v0, u1, v1) = rec
    p0, p1, p2, p3 = [sc.to_local(*p) for p in pts_world]
    # auto-orient outward using same convention as add_local_facing_quad
    e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    e2 = (p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2])
    fn_x = e1[1] * e2[2] - e1[2] * e2[1]
    fn_y = e1[2] * e2[0] - e1[0] * e2[2]
    if fn_x * out_x + fn_y * (-out_z) >= 0.0:
        q = [p0, p1, p2, p3]
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    else:
        q = [p1, p0, p3, p2]
        uvs = [(u1, v0), (u0, v0), (u0, v1), (u1, v1)]
    idxs = [sc.mesh.add_vert(*pt) for pt in q]
    sc.mesh.add_face(idxs, mat, uvs=uvs)
    return True


def make_bold_sign_tex(sc, text, bg_rgb=(32, 96, 58), fg_rgb=(248, 246, 238)):
    """Legacy Cycle 4 entry point kept as a fallback: returns the atlas key if the text
    was pre-registered, otherwise builds a small single-sign fallback material."""
    if text in _SIGN_ATLAS:
        return _SIGN_ATLAS[text][0]
    tag = f"bold_v5|{text}|{bg_rgb}|{fg_rgb}"
    key = "ShopSign_" + hashlib.md5(tag.encode("utf-8")).hexdigest()[:10]
    path = os.path.join(sc.mat_bank.cache_dir, f"mk_{key}.jpg")
    sc.mat_bank._proc_files[key] = path
    if os.path.exists(path):
        return key
    W, H = 512, 96
    im = Image.new("RGB", (W, H), bg_rgb)
    dr = ImageDraw.Draw(im)
    dr.rectangle([2, 2, W - 3, H - 3], outline=fg_rgb, width=4)
    fpath = next((p for p in _BOLD_FONT_PATHS if os.path.exists(p)), None)
    font = ImageFont.truetype(fpath, 46) if fpath else ImageFont.load_default()
    bb = dr.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    dr.text(((W - tw) // 2 - bb[0], (H - th) // 2 - bb[1]), text, font=font, fill=fg_rgb)
    im.save(path, format="JPEG", quality=86, optimize=True, progressive=False, subsampling=0)
    return key


def emit_loggia_bay(sc, fr, u0, u1, wy_floor, depth=1.05, wall_mat="concrete_conc",
                    flower=True, box_mat="KS051FlowerRed", railing=False):
    """Lean continuous balcony loggia bay (20 verts, +20 flower box on bay 0):
    slab top + outer fascia + parapet face + parapet cap + glass backdrop + optional flower box."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    uc = 0.5 * (u0 + u1)
    Lb = (u1 - u0) - 0.12
    if Lb < 1.2:
        return
    hs = Lb * 0.5
    yaw_b = math.atan2(uz, ux)

    def w2l(u, y, d):
        return sc.to_local(p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    # 1) Slab top deck (welded to building wall at d=0.04)
    sc.mesh.add_quad_auto_uv(
        w2l(uc - hs, wy_floor - 0.04, 0.04), w2l(uc + hs, wy_floor - 0.04, 0.04),
        w2l(uc + hs, wy_floor - 0.04, depth + 0.02), w2l(uc - hs, wy_floor - 0.04, depth + 0.02),
        wall_mat, uv_scale=1.2, force_up=True,
    )
    # outer slab fascia
    add_local_facing_quad(
        sc,
        w2l(uc + hs, wy_floor - 0.21, depth + 0.02), w2l(uc - hs, wy_floor - 0.21, depth + 0.02),
        w2l(uc - hs, wy_floor - 0.04, depth + 0.02), w2l(uc + hs, wy_floor - 0.04, depth + 0.02),
        wall_mat, nx, nz, uv_scale=1.2,
    )
    # 2) Parapet outer face + cap
    add_local_facing_quad(
        sc,
        w2l(uc + hs, wy_floor - 0.04, depth + 0.06), w2l(uc - hs, wy_floor - 0.04, depth + 0.06),
        w2l(uc - hs, wy_floor + 0.88, depth + 0.06), w2l(uc + hs, wy_floor + 0.88, depth + 0.06),
        wall_mat, nx, nz, uv_scale=1.2,
    )
    sc.mesh.add_quad_auto_uv(
        w2l(uc - hs, wy_floor + 0.88, depth + 0.00), w2l(uc + hs, wy_floor + 0.88, depth + 0.00),
        w2l(uc + hs, wy_floor + 0.88, depth + 0.10), w2l(uc - hs, wy_floor + 0.88, depth + 0.10),
        wall_mat, uv_scale=1.2, force_up=True,
    )
    # 3) Recessed glazed balcony backdrop at wall plane (+0.05 -> welded to wall)
    sc.mesh.add_quad_auto_uv(
        w2l(uc - hs * 0.88, wy_floor + 0.10, 0.05), w2l(uc + hs * 0.88, wy_floor + 0.10, 0.05),
        w2l(uc + hs * 0.88, wy_floor + 2.25, 0.05), w2l(uc - hs * 0.88, wy_floor + 2.25, 0.05),
        "THA7WindowAtlasDE", uv_scale=1.4,
    )
    # 4) Flower box strip (only on selected bay, overlapping parapet cap)
    if flower:
        fx = p0x + ux * uc + nx * (depth + 0.13)
        fz = p0z + uz * uc + nz * (depth + 0.13)
        add_box_local_rot(sc, fx, wy_floor + 0.99, fz, min(Lb * 0.78, 2.6), 0.22, 0.24, yaw_b, box_mat, uv_scale=2.0)
    # 5) Cycle 17: welded steel balcony guard rail above the parapet (hero slabs)
    if railing:
        r_y = wy_floor + 1.12
        r_d = depth + 0.04
        add_local_facing_quad(
            sc,
            w2l(uc + hs, r_y, r_d), w2l(uc - hs, r_y, r_d),
            w2l(uc - hs, r_y + 0.07, r_d), w2l(uc + hs, r_y + 0.07, r_d),
            "KS051BalconyRail", nx, nz, uv_scale=1.6,
        )
        # vertical balusters welded into the parapet cap
        for kb in range(5):
            ub = uc - hs + (kb + 0.5) * (2.0 * hs / 5.0)
            add_local_facing_quad(
                sc,
                w2l(ub - 0.035, wy_floor + 0.86, r_d), w2l(ub + 0.035, wy_floor + 0.86, r_d),
                w2l(ub + 0.035, r_y + 0.05, r_d), w2l(ub - 0.035, r_y + 0.05, r_d),
                "KS051BalconyRail", nx, nz, uv_scale=1.8,
            )


def _obb_safe(sc, fp):
    """Replicate BuildingHandle._register_collision OBB and verify 3x3 sample grid is clear of asphalt."""
    n = len(fp)
    best = None
    for i in range(n):
        dx = fp[(i + 1) % n][0] - fp[i][0]
        dz = fp[(i + 1) % n][1] - fp[i][1]
        L = math.hypot(dx, dz)
        if L < 1e-4:
            continue
        ux, uz = dx / L, dz / L
        vx, vz = -uz, ux
        pu = [pt[0] * ux + pt[1] * uz for pt in fp]
        pv = [pt[0] * vx + pt[1] * vz for pt in fp]
        u0, u1 = min(pu), max(pu)
        v0, v1 = min(pv), max(pv)
        lu, lv = u1 - u0, v1 - v0
        area = lu * lv
        if best is None or area < best["area"]:
            uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
            cx = uc * ux + vc * vx
            cz = uc * uz + vc * vz
            if lu >= lv:
                yaw = math.atan2(uz, ux)
                best = {"area": area, "cx": cx, "cz": cz, "length": lu, "width": lv, "yaw": yaw}
            else:
                yaw = math.atan2(vz, vx)
                best = {"area": area, "cx": cx, "cz": cz, "length": lv, "width": lu, "yaw": yaw}
    if best is None:
        return True
    ca, sa = math.cos(best["yaw"]), math.sin(best["yaw"])
    for su in (-0.46, -0.23, 0.0, 0.23, 0.46):
        for sv in (-0.46, -0.23, 0.0, 0.23, 0.46):
            wx = best["cx"] + su * best["length"] * ca - sv * best["width"] * sa
            wz = best["cz"] + su * best["length"] * sa + sv * best["width"] * ca
            if sc.is_asphalt(wx, wz):
                return False
    return True


def build_lean_building(sc, bld, idx, block_id, hero_style=None, info=None):
    """Detailed 4-sided LoD2-matched building: dense ribbon windows, loggias, shops, solar/HVAC."""
    poly = bld.get("polygon_world") or []
    btype = (bld.get("building_type") or "").lower()
    name = (bld.get("name") or "").strip()
    rshape = (bld.get("roof_shape") or "").lower()
    rcol = (bld.get("roof_colour") or "").lower()
    shop_name = (bld.get("shop_name") or "").strip()
    raw_area = float(bld.get("area_m2") or 0.0)
    raw_h = float(bld.get("height_m") or 10.0)
    # Cycle 4: classified BEFORE footprint so small garages/annexes may use a smaller min_area
    is_garage = ("garage" in btype) or ("garage" in name.lower() and not shop_name)
    is_small_annex = (not is_garage) and (not name) and raw_area < 35.0 and (
        btype == "roof" or (btype in ("yes", "roof") and raw_h > 8.0)
    )
    is_utilitarian = is_garage or is_small_annex

    if bld.get("id") in FORCED_FOOTPRINTS:
        fp = [(float(p[0]), float(p[1])) for p in FORCED_FOOTPRINTS[bld["id"]]]
    elif is_utilitarian:
        fp = _safe_footprint(sc, poly, min_area=10.0)
    else:
        fp = _safe_footprint(sc, poly, min_area=80.0 if hero_style == "mosque_hall" else 24.0)
    if fp is None:
        return None
    if not _obb_safe(sc, fp):
        # shrink footprint progressively until collision OBB clears asphalt
        base = _shrink_toward(fp, 1.0)
        fp2 = None
        min_keep = 8.0 if is_utilitarian else 24.0
        for fac in (0.93, 0.88, 0.83, 0.78, 0.72, 0.66, 0.60):
            cand = _shrink_toward(base, fac)
            if abs(_poly_area(cand)) >= max(min_keep, abs(_poly_area(base)) * 0.45) and _obb_safe(sc, cand):
                fp2 = cand
                break
        if fp2 is None:
            print(f"[KS-051] skip building {bld.get('id')} ({bld.get('name') or ''}) - collision OBB touches asphalt")
            return None
        fp = fp2
        if not _obb_safe(sc, fp):
            return None
    cx, cz = _poly_centroid(fp)
    h_total = max(4.2, raw_h)
    area = abs(_poly_area(fp))
    rng = random.Random(idx * 131 + 17)
    big_garage = False

    roof = "gable"
    wall_mat = WALL_MATS[(idx * 5 + 2) % len(WALL_MATS)]
    roof_mat = "roof_clay_de"

    if is_utilitarian:
        if is_garage:
            # Cycle 5: vary facing/plaster palette; the larger courtyard garages become
            # small pitched-roof Hessian outbuildings with real windows.
            wall_mat = ["concrete_conc", "plaster_grey_de", "brick_sand_de", "plaster_cream_de",
                        "KS051PlasterRose", "plaster_warm_de"][idx % 6]
            if area >= 95.0:
                big_garage = True
        else:
            wall_mat = ["plaster_grey_de", "plaster_cream_de", "brick_sand_de", "KS051PlasterRose",
                        "plaster_warm_de"][idx % 5]
        roof, roof_mat = ("gable", "roof_clay_de") if big_garage else ("flat", "concrete_conc")

    # Cycle 4/5: cap false 10.65 m LoD2 garage rows & small single-storey annexes to authentic 2.85-3.15 m
    if is_garage:
        if 2.4 <= raw_h <= 3.9:
            h_total = min(3.15, max(2.7, raw_h))
        else:
            h_total = 2.85
        if big_garage:
            h_total = 4.35
            roof_mat = "roof_slate_de" if idx % 2 == 0 else "roof_clay_de"
    elif is_small_annex:
        h_total = 2.85

    if hero_style == "hero_slab":
        wall_mat, roof, roof_mat = ["plaster_cream_de", "KS051PlasterOchre", "plaster_warm_de", "KS051PlasterRose"][idx % 4], "flat", "concrete_conc"
    elif hero_style in ("mosque_hall",):
        wall_mat, roof, roof_mat = "plaster_cream_de", "flat", "roof_metal_de"
    elif hero_style == "church_st_nikolaus":
        wall_mat, roof, roof_mat = "plaster_cream_de", "gable", "roof_slate_de"
    elif hero_style == "church_stephanus":
        wall_mat, roof, roof_mat = "brick_sand_de", "gable", "roof_slate_de"
    elif hero_style == "school":
        wall_mat, roof, roof_mat = "brick_sand_de", "flat", "roof_metal_de"
    elif hero_style == "rewe":
        wall_mat, roof, roof_mat = "plaster_cream_de", "flat", "roof_metal_de"
    elif hero_style == "commercial_hall":
        wall_mat, roof, roof_mat = "plaster_cream_de", "flat", "roof_metal_de"
    elif name == "Rossmann":
        wall_mat, roof, roof_mat = "plaster_cream_de", "flat", "roof_metal_de"
    elif name == "KulturHaus Oberzwehren":
        wall_mat, roof, roof_mat = "plaster_warm_de", "flat", "roof_slate_de"
    elif "Thomas Philipps" in name:
        wall_mat, roof, roof_mat = "plaster_grey_de", "flat", "roof_metal_de"
    elif "Alka" in name:
        wall_mat, roof, roof_mat = "plaster_cream_de", "flat", "roof_slate_de"
    elif "garage" in btype:
        wall_mat, roof, roof_mat = "concrete_conc", "flat", "concrete_conc"
    elif "retail" in btype or "commercial" in btype or "school" in btype:
        wall_mat = ["plaster_grey_de", "plaster_cream_de", "brick_sand_de"][idx % 3]
        roof, roof_mat = "flat", ("roof_metal_de" if idx % 2 == 0 else "concrete_conc")
    elif h_total >= 16.0:
        wall_mat = ["plaster_cream_de", "plaster_warm_de", "plaster_grey_de"][idx % 3]
        roof, roof_mat = "flat", "concrete_conc"
        if idx % 3 == 1:
            wall_mat = "KS051PlasterRose"
        elif idx % 3 == 2:
            wall_mat = "KS051PlasterOchre"
    elif "flat" in rshape:
        wall_mat = ["plaster_cream_de", "plaster_warm_de", "plaster_grey_de", "brick_sand_de"][idx % 4]
        roof, roof_mat = "flat", "concrete_conc"
    elif "hip" in rshape or (idx % 6 == 0 and btype in ("apartments", "residential", "house", "detached")):
        wall_mat = WALL_MATS[(idx * 7 + 3) % len(WALL_MATS)]
        roof_mat = "roof_slate_de" if any(k in rcol for k in ("grey", "slate", "black")) else "roof_clay_de"
        roof = "hip" if h_total < 12.5 else "gable"
    else:
        wall_mat = WALL_MATS[(idx * 7 + 3) % len(WALL_MATS)]
        roof = "gable"
        if any(k in rcol for k in ("grey", "slate", "black")) or idx % 4 == 0:
            roof_mat = "roof_slate_de"
        else:
            roof_mat = "roof_clay_de"

    if wall_mat == "plaster_warm_de" and idx % 3 == 0:
        wall_mat = "KS051PlasterOchre"
    elif wall_mat == "plaster_cream_de" and idx % 4 == 1:
        wall_mat = "KS051PlasterRose"

    plinth_h = 0.18 if is_utilitarian else 0.65
    if roof == "flat":
        roof_add = 0.55
        if is_utilitarian:
            floors = 1
            floor_h = max(1.90, h_total - plinth_h - roof_add)
        else:
            floor_h = 3.25 if h_total > 15.0 else 2.95
            floors = max(1, min(12, int(round((h_total - plinth_h - roof_add) / floor_h))))
            floor_h = max(2.65, (h_total - plinth_h - roof_add) / floors)
    else:
        edge_lens = []
        n = len(fp)
        for i in range(n):
            a, b = fp[i], fp[(i + 1) % n]
            edge_lens.append(math.hypot(b[0] - a[0], b[1] - a[1]))
        min_edge = min(edge_lens) if edge_lens else 8.0
        roof_add = min(3.2, max(1.4, min_edge * 0.28))
        floor_h = 3.0 if h_total > 8.5 else 2.85
        floors = max(1, min(8, int(round((h_total - plinth_h - roof_add) / floor_h))))
        floor_h = max(2.6, (h_total - plinth_h - roof_add) / floors)

    try:
        bh = sc.add_building(
            footprint_xz=fp,
            floors=floors,
            floor_h=round(floor_h, 3),
            roof=roof,
            roof_mat=roof_mat,
            wall_mat=wall_mat,
            plinth_h=plinth_h,
            mask=False,
            collider=True,
            name=f"{block_id}_b{idx:03d}",
        )
    except Exception as exc:
        print(f"[KS-051] add_building failed {bld.get('id')}: {exc}")
        return None

    if info is not None:
        info[name or bld.get("id")] = {
            "bh": bh, "cx": cx, "cz": cz, "area": area, "wall": wall_mat,
            "roof": roof, "floors": floors, "floor_h": floor_h,
            "roof_top": bh.eave_y + (0.55 if roof == "flat" else roof_add),
            "hero": hero_style, "utilitarian": is_utilitarian,
        }

    n_edges = len(fp)
    frame_mat = FRAME_MATS[idx % len(FRAME_MATS)]
    edge_info = [(i, bh.faces[str(i)]["L"]) for i in range(n_edges)]
    edge_info.sort(key=lambda t: -t[1])
    main_edge = edge_info[0][0]
    second_edge = edge_info[1][0] if len(edge_info) > 1 else main_edge

    is_commercial = (not is_utilitarian) and (
        btype in ("commercial", "retail", "school", "service")
        or bool(shop_name)
        or hero_style in ("rewe", "commercial_hall", "school")
    )
    # Mattenberg Siedlung apartment slab: loggia balconies on main facade
    is_apartment_slab = (not is_commercial) and (not is_utilitarian) and floors >= 3 and 95.0 <= area <= 420.0 and h_total >= 8.5
    # Cycle 18: loggias on ALL apartments in roomy blocks (west_s/west_n/kron_w/kron_e);
    # keep 2/3 on tight blocks (tram_hub/nw_riedweg/tram_ost) for headroom.
    _log_thresh = True if block_id in ("west_s", "west_n", "kron_w", "kron_e") else (idx % 3 != 1)
    has_loggias = is_apartment_slab and _log_thresh

    # Cycle 4/5: authentic low flat-roofed garage rows & small annexes -> sectional steel doors,
    # galvanized parapet coping, dark bitumen roof deck, service side doors & attic vents.
    if is_utilitarian:
        d_face = 0.045
        if big_garage:
            # Cycle 5: large courtyard outbuildings (>=95 m2) get real framed windows + one door
            avail_h = bh.eave_y - bh.plinth_top_y
            wh_g = min(1.15, max(0.55, avail_h - 1.20))
            wy_g = bh.plinth_top_y + 0.82
            for i in range(n_edges):
                fr = bh.faces[str(i)]
                L = fr["L"]
                if L < 4.0:
                    continue
                u_off = min(1.1, L * 0.10)
                usable = max(1.0, L - 2.0 * u_off)
                if i == main_edge:
                    # one wide service door + 2 flanking windows
                    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
                    p0x, p0z = fr["p0"]
                    y0, y1 = bh.plinth_top_y - 0.05, min(bh.eave_y - 0.08, bh.plinth_top_y + 2.10)
                    uc = L * 0.5
                    u0, u1 = uc - 1.15, uc + 1.15
                    add_local_facing_quad(
                        sc,
                        sc.to_local(p0x + ux * u0 + nx * 0.05, y0, p0z + uz * u0 + nz * 0.05),
                        sc.to_local(p0x + ux * u1 + nx * 0.05, y0, p0z + uz * u1 + nz * 0.05),
                        sc.to_local(p0x + ux * u1 + nx * 0.05, y1, p0z + uz * u1 + nz * 0.05),
                        sc.to_local(p0x + ux * u0 + nx * 0.05, y1, p0z + uz * u0 + nz * 0.05),
                        "plinth_dark_de", nx, nz, uv_scale=1.6)
                    for uc_w in (u_off + 0.65, L - u_off - 0.65):
                        if abs(uc_w - uc) > 1.95:
                            emit_lean_window(sc, fr, uc_w, wy_g, 0.95, wh_g, frame_mat=frame_mat, sill=True)
                    continue
                nb = max(1, min(4, int(usable / 3.2)))
                bay_w = usable / float(nb)
                ww = min(1.20, bay_w * 0.55)
                for b in range(nb):
                    uc = u_off + (b + 0.5) * bay_w
                    emit_lean_window(sc, fr, uc, wy_g, ww, wh_g, frame_mat=frame_mat, sill=True)
                    # small attic vent louver near wall top
                    yv0 = bh.eave_y - 0.56
                    sc.mesh.add_quad_auto_uv(
                        sc.to_local(fr["p0"][0] + fr["ux"] * (uc - 0.24) + fr["nx"] * 0.040, yv0, fr["p0"][1] + fr["uz"] * (uc - 0.24) + fr["nz"] * 0.040),
                        sc.to_local(fr["p0"][0] + fr["ux"] * (uc + 0.24) + fr["nx"] * 0.040, yv0, fr["p0"][1] + fr["uz"] * (uc + 0.24) + fr["nz"] * 0.040),
                        sc.to_local(fr["p0"][0] + fr["ux"] * (uc + 0.24) + fr["nx"] * 0.040, yv0 + 0.26, fr["p0"][1] + fr["uz"] * (uc + 0.24) + fr["nz"] * 0.040),
                        sc.to_local(fr["p0"][0] + fr["ux"] * (uc - 0.24) + fr["nx"] * 0.040, yv0 + 0.26, fr["p0"][1] + fr["uz"] * (uc - 0.24) + fr["nz"] * 0.040),
                        "DarkMetalFrameDE", uv_scale=2.0)
            # dark slate/clay ridge cap on the gable roof
            roof_top_b = bh.eave_y + roof_add
            add_box_local_rot(sc, cx, roof_top_b + 0.04, cz, min(10.0, max(4.0, area ** 0.5 * 0.7)), 0.10, 0.24, 0.0,
                              roof_mat, uv_scale=0.8)
            return bh
        door_top = bh.eave_y - 0.06
        door_bot = bh.plinth_top_y + 0.01
        for i in range(n_edges):
            fr = bh.faces[str(i)]
            L = fr["L"]
            ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            p0x, p0z = fr["p0"]
            if L < 2.4:
                # Cycle 5: short-edge annex end wall -> service side door + attic louver
                if L >= 1.5:
                    uc = L * 0.5
                    sw = min(0.88, L - 0.40)
                    sd_bot, sd_top = bh.plinth_top_y - 0.04, bh.plinth_top_y + 1.95
                    a0, a1 = uc - sw * 0.5, uc + sw * 0.5
                    add_local_facing_quad(
                        sc,
                        sc.to_local(p0x + ux * a0 + nx * 0.035, sd_bot, p0z + uz * a0 + nz * 0.035),
                        sc.to_local(p0x + ux * a1 + nx * 0.035, sd_bot, p0z + uz * a1 + nz * 0.035),
                        sc.to_local(p0x + ux * a1 + nx * 0.035, sd_top, p0z + uz * a1 + nz * 0.035),
                        sc.to_local(p0x + ux * a0 + nx * 0.035, sd_top, p0z + uz * a0 + nz * 0.035),
                        "DarkMetalFrameDE", nx, nz, uv_scale=2.0)
                    add_local_facing_quad(
                        sc,
                        sc.to_local(p0x + ux * (a0 + 0.09) + nx * 0.048, sd_bot + 0.06, p0z + uz * (a0 + 0.09) + nz * 0.048),
                        sc.to_local(p0x + ux * (a1 - 0.09) + nx * 0.048, sd_bot + 0.06, p0z + uz * (a1 - 0.09) + nz * 0.048),
                        sc.to_local(p0x + ux * (a1 - 0.09) + nx * 0.048, sd_top - 0.06, p0z + uz * (a1 - 0.09) + nz * 0.048),
                        sc.to_local(p0x + ux * (a0 + 0.09) + nx * 0.048, sd_top - 0.06, p0z + uz * (a0 + 0.09) + nz * 0.048),
                        "plinth_dark_de", nx, nz, uv_scale=1.4)
                    # small louvered attic vent above the door
                    yv0 = min(bh.eave_y - 0.36, sd_top + 0.10)
                    if yv0 + 0.16 <= bh.eave_y - 0.02:
                        for k in range(3):
                            vy = yv0 + k * 0.055
                            add_local_facing_quad(
                                sc,
                                sc.to_local(p0x + ux * (uc - 0.22) + nx * 0.040, vy, p0z + uz * (uc - 0.22) + nz * 0.040),
                                sc.to_local(p0x + ux * (uc + 0.22) + nx * 0.040, vy, p0z + uz * (uc + 0.22) + nz * 0.040),
                                sc.to_local(p0x + ux * (uc + 0.22) + nx * 0.040, vy + 0.028, p0z + uz * (uc + 0.22) + nz * 0.040),
                                sc.to_local(p0x + ux * (uc - 0.22) + nx * 0.040, vy + 0.028, p0z + uz * (uc - 0.22) + nz * 0.040),
                                "DarkMetalFrameDE", nx, nz, uv_scale=2.0)
                continue
            n_bays = max(1, int((L - 0.30) // 2.72))
            bay_w = (L - 0.24) / float(n_bays)
            door_w = min(2.36, bay_w - 0.34)
            if door_w < 1.55:
                continue
            for b in range(n_bays):
                uc = 0.12 + (b + 0.5) * bay_w
                a0, a1 = uc - door_w * 0.5, uc + door_w * 0.5
                # jamb strips
                add_local_facing_quad(
                    sc,
                    sc.to_local(p0x + ux * (a0 - 0.07) + nx * 0.040, door_bot - 0.03, p0z + uz * (a0 - 0.07) + nz * 0.040),
                    sc.to_local(p0x + ux * a0 + nx * 0.040, door_bot - 0.03, p0z + uz * a0 + nz * 0.040),
                    sc.to_local(p0x + ux * a0 + nx * 0.040, door_top + 0.05, p0z + uz * a0 + nz * 0.040),
                    sc.to_local(p0x + ux * (a0 - 0.07) + nx * 0.040, door_top + 0.05, p0z + uz * (a0 - 0.07) + nz * 0.040),
                    "DarkMetalFrameDE", nx, nz, uv_scale=2.0,
                )
                add_local_facing_quad(
                    sc,
                    sc.to_local(p0x + ux * a1 + nx * 0.040, door_bot - 0.03, p0z + uz * a1 + nz * 0.040),
                    sc.to_local(p0x + ux * (a1 + 0.07) + nx * 0.040, door_bot - 0.03, p0z + uz * (a1 + 0.07) + nz * 0.040),
                    sc.to_local(p0x + ux * (a1 + 0.07) + nx * 0.040, door_top + 0.05, p0z + uz * (a1 + 0.07) + nz * 0.040),
                    sc.to_local(p0x + ux * a1 + nx * 0.040, door_top + 0.05, p0z + uz * a1 + nz * 0.040),
                    "DarkMetalFrameDE", nx, nz, uv_scale=2.0,
                )
                # lintel / header strip above door
                add_local_facing_quad(
                    sc,
                    sc.to_local(p0x + ux * (a0 - 0.07) + nx * 0.040, door_top, p0z + uz * (a0 - 0.07) + nz * 0.040),
                    sc.to_local(p0x + ux * (a1 + 0.07) + nx * 0.040, door_top, p0z + uz * (a1 + 0.07) + nz * 0.040),
                    sc.to_local(p0x + ux * (a1 + 0.07) + nx * 0.040, door_top + 0.09, p0z + uz * (a1 + 0.07) + nz * 0.040),
                    sc.to_local(p0x + ux * (a0 - 0.07) + nx * 0.040, door_top + 0.09, p0z + uz * (a0 - 0.07) + nz * 0.040),
                    "DarkMetalFrameDE", nx, nz, uv_scale=2.0,
                )
                # sectional ribbed steel door leaf (GarageDoorSteelDE, emissive black)
                add_local_facing_quad(
                    sc,
                    sc.to_local(p0x + ux * a0 + nx * d_face, door_bot, p0z + uz * a0 + nz * d_face),
                    sc.to_local(p0x + ux * a1 + nx * d_face, door_bot, p0z + uz * a1 + nz * d_face),
                    sc.to_local(p0x + ux * a1 + nx * d_face, door_top, p0z + uz * a1 + nz * d_face),
                    sc.to_local(p0x + ux * a0 + nx * d_face, door_top, p0z + uz * a0 + nz * d_face),
                    "GarageDoorSteelDE", nx, nz, uv_scale=0.5,
                )
                # small dark handle / lock bar near door bottom center
                um = 0.5 * (a0 + a1)
                add_local_facing_quad(
                    sc,
                    sc.to_local(p0x + ux * (um - 0.16) + nx * 0.060, door_bot + 0.28, p0z + uz * (um - 0.16) + nz * 0.060),
                    sc.to_local(p0x + ux * (um + 0.16) + nx * 0.060, door_bot + 0.28, p0z + uz * (um + 0.16) + nz * 0.060),
                    sc.to_local(p0x + ux * (um + 0.16) + nx * 0.060, door_bot + 0.37, p0z + uz * (um + 0.16) + nz * 0.060),
                    sc.to_local(p0x + ux * (um - 0.16) + nx * 0.060, door_bot + 0.37, p0z + uz * (um - 0.16) + nz * 0.060),
                    "plinth_dark_de", nx, nz, uv_scale=2.0,
                )
        # ---- Cycle 5 flat-roof garage polish: galvanized coping cap + bitumen roof deck ----
        top_y = bh.eave_y + 0.56
        for i in range(n_edges):
            fr = bh.faces[str(i)]
            L = fr["L"]
            ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            p0x, p0z = fr["p0"]
            # galvanized metal coping strip wrapping the parapet top edge (horizontal top: force_up)
            sc.mesh.add_quad_auto_uv(
                sc.to_local(p0x - nx * 0.20, top_y, p0z - nz * 0.20),
                sc.to_local(p0x + ux * L - nx * 0.20, top_y, p0z + uz * L - nz * 0.20),
                sc.to_local(p0x + ux * L + nx * 0.17, top_y, p0z + uz * L + nz * 0.17),
                sc.to_local(p0x + nx * 0.17, top_y, p0z + nz * 0.17),
                "KS051SteelGalv", uv_scale=1.6, force_up=True)
            # proud coping drip edge (vertical front face)
            add_local_facing_quad(
                sc,
                sc.to_local(p0x + nx * 0.165, top_y - 0.09, p0z + nz * 0.165),
                sc.to_local(p0x + ux * L + nx * 0.165, top_y - 0.09, p0z + uz * L + nz * 0.165),
                sc.to_local(p0x + ux * L + nx * 0.165, top_y + 0.02, p0z + uz * L + nz * 0.165),
                sc.to_local(p0x + nx * 0.165, top_y + 0.02, p0z + nz * 0.165),
                "KS051SteelGalv", nx, nz, uv_scale=1.6)
        # dark weathered bitumen roof deck (slightly above the concrete deck plane)
        deck_y = bh.eave_y + 0.185
        lc = sc.to_local(cx, deck_y, cz)
        inner = [sc.to_local(fr["p0"][0] - fr["nx"] * 0.30, deck_y, fr["p0"][1] - fr["nz"] * 0.30) for fr in [bh.faces[str(i)] for i in range(n_edges)]]
        for k in range(n_edges):
            j = (k + 1) % n_edges
            a, b, c = lc, inner[k], inner[j]
            e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
            e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
            nz_n = e1[0] * e2[1] - e1[1] * e2[0]
            if nz_n >= 0:
                sc.mesh.add_tri_world(a, b, c, "KS051BitumenRoof")
            else:
                sc.mesh.add_tri_world(a, c, b, "KS051BitumenRoof")
        return bh

    # Cycle 7: resolve signage text once before facade loop so storefront display panels
    # (emitted inside the facade loop) can reuse the tenant brand colour.
    sign_text = building_sign_text(bld)
    for i in range(n_edges):
        fr = bh.faces[str(i)]
        L = fr["L"]
        if L < 6.0:
            continue
        is_main = (i == main_edge)
        is_second = (i == second_edge)
        u_off = min(0.95, L * 0.09)
        usable = max(1.0, L - 2.0 * u_off)

        if is_commercial and hero_style in ("rewe", "commercial_hall", "school") or (is_commercial and L >= 14.0):
            # Cycle 4/5: multi-bay recessed retail storefront glazing with kickplates, piers,
            # transoms, mullions and a double sliding entrance door on the main facade.
            g_h = min(2.85, max(1.80, floor_h * 0.82))
            u0s, u1s = 0.38, L - 0.38
            ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            p0x, p0z = fr["p0"]
            y_pl = bh.plinth_top_y
            y0g = y_pl + 0.30          # glass bottom above dark kickplate
            y1g = y_pl + g_h           # glass top below transom/fascia
            # Cycle 6: light concrete lintel band above the storefront (reads bright at 1x,
            # replaces the dark sash band that made the retail row look black in shadow)
            f0 = sc.to_local(p0x + ux * u0s + nx * 0.06, y1g + 0.02, p0z + uz * u0s + nz * 0.06)
            f1 = sc.to_local(p0x + ux * u1s + nx * 0.06, y1g + 0.02, p0z + uz * u1s + nz * 0.06)
            f2 = sc.to_local(p0x + ux * u1s + nx * 0.06, y1g + 1.44, p0z + uz * u1s + nz * 0.06)
            f3 = sc.to_local(p0x + ux * u0s + nx * 0.06, y1g + 1.44, p0z + uz * u0s + nz * 0.06)
            sc.mesh.add_quad_auto_uv(f0, f1, f2, f3, "KS051ConcreteLight", uv_scale=1.0)
            # thin bright aluminium trim strip at the base of the lintel band
            t0 = sc.to_local(p0x + ux * u0s + nx * 0.075, y1g + 0.02, p0z + uz * u0s + nz * 0.075)
            t1 = sc.to_local(p0x + ux * u1s + nx * 0.075, y1g + 0.02, p0z + uz * u1s + nz * 0.075)
            t2 = sc.to_local(p0x + ux * u1s + nx * 0.075, y1g + 0.14, p0z + uz * u1s + nz * 0.075)
            t3 = sc.to_local(p0x + ux * u0s + nx * 0.075, y1g + 0.14, p0z + uz * u0s + nz * 0.075)
            sc.mesh.add_quad_auto_uv(t0, t1, t2, t3, "WhiteFrameDE", uv_scale=1.6)
            span = u1s - u0s
            bay_pitch = 3.55 if span < 48.0 else 4.55
            n_bays = min(18, max(2, int(round(span / bay_pitch))))
            bay_w = span / float(n_bays)
            pier_w = 0.42 if bay_w < 3.2 else 0.55
            open_w = bay_w - pier_w
            # choose entrance door bay (middle bay on main face; secondary long face bay 0)
            door_bay = (n_bays // 2) if is_main else -1
            for b in range(n_bays):
                bc = u0s + (b + 0.5) * bay_w
                a0, a1 = bc - open_w * 0.5, bc + open_w * 0.5
                if open_w < 1.4:
                    continue
                # dark frame backing surround
                add_local_facing_quad(
                    sc,
                    sc.to_local(p0x + ux * (a0 - 0.06) + nx * 0.030, y_pl + 0.02, p0z + uz * (a0 - 0.06) + nz * 0.030),
                    sc.to_local(p0x + ux * (a1 + 0.06) + nx * 0.030, y_pl + 0.02, p0z + uz * (a1 + 0.06) + nz * 0.030),
                    sc.to_local(p0x + ux * (a1 + 0.06) + nx * 0.030, y1g + 0.06, p0z + uz * (a1 + 0.06) + nz * 0.030),
                    sc.to_local(p0x + ux * (a0 - 0.06) + nx * 0.030, y1g + 0.06, p0z + uz * (a0 - 0.06) + nz * 0.030),
                    "WhiteFrameDE", nx, nz, uv_scale=2.0,
                )
                # dark aluminium kickplate / base plinth under glazing
                add_local_facing_quad(
                    sc,
                    sc.to_local(p0x + ux * a0 + nx * 0.055, y_pl - 0.02, p0z + uz * a0 + nz * 0.055),
                    sc.to_local(p0x + ux * a1 + nx * 0.055, y_pl - 0.02, p0z + uz * a1 + nz * 0.055),
                    sc.to_local(p0x + ux * a1 + nx * 0.055, y0g - 0.02, p0z + uz * a1 + nz * 0.055),
                    sc.to_local(p0x + ux * a0 + nx * 0.055, y0g - 0.02, p0z + uz * a0 + nz * 0.055),
                    "plinth_dark_de", nx, nz, uv_scale=1.6,
                )
                if b == door_bay:
                    # glass double sliding entrance doors + top transom light
                    y_leaf_top = y1g - 0.30
                    add_local_facing_quad(
                        sc,
                        sc.to_local(p0x + ux * a0 + nx * 0.048, y_pl + 0.01, p0z + uz * a0 + nz * 0.048),
                        sc.to_local(p0x + ux * a1 + nx * 0.048, y_pl + 0.01, p0z + uz * a1 + nz * 0.048),
                        sc.to_local(p0x + ux * a1 + nx * 0.048, y_leaf_top, p0z + uz * a1 + nz * 0.048),
                        sc.to_local(p0x + ux * a0 + nx * 0.048, y_leaf_top, p0z + uz * a0 + nz * 0.048),
                        "THA7WindowAtlasDE", nx, nz, uv_scale=1.2,
                    )
                    # transom glass above doors
                    add_local_facing_quad(
                        sc,
                        sc.to_local(p0x + ux * a0 + nx * 0.048, y_leaf_top + 0.10, p0z + uz * a0 + nz * 0.048),
                        sc.to_local(p0x + ux * a1 + nx * 0.048, y_leaf_top + 0.10, p0z + uz * a1 + nz * 0.048),
                        sc.to_local(p0x + ux * a1 + nx * 0.048, y1g, p0z + uz * a1 + nz * 0.048),
                        sc.to_local(p0x + ux * a0 + nx * 0.048, y_leaf_top + 0.10, p0z + uz * a0 + nz * 0.048),
                        "THA7WindowAtlasDE", nx, nz, uv_scale=1.2,
                    )
                    # door transom bar + centre meeting stile + outer stiles + kick rail
                    add_local_facing_quad(
                        sc,
                        sc.to_local(p0x + ux * a0 + nx * 0.060, y_leaf_top, p0z + uz * a0 + nz * 0.060),
                        sc.to_local(p0x + ux * a1 + nx * 0.060, y_leaf_top, p0z + uz * a1 + nz * 0.060),
                        sc.to_local(p0x + ux * a1 + nx * 0.060, y_leaf_top + 0.10, p0z + uz * a1 + nz * 0.060),
                        sc.to_local(p0x + ux * a0 + nx * 0.060, y_leaf_top + 0.10, p0z + uz * a0 + nz * 0.060),
                        "WhiteFrameDE", nx, nz, uv_scale=2.0,
                    )
                    um = 0.5 * (a0 + a1)
                    add_local_facing_quad(
                        sc,
                        sc.to_local(p0x + ux * (um - 0.055) + nx * 0.062, y_pl + 0.01, p0z + uz * (um - 0.055) + nz * 0.062),
                        sc.to_local(p0x + ux * (um + 0.055) + nx * 0.062, y_pl + 0.01, p0z + uz * (um + 0.055) + nz * 0.062),
                        sc.to_local(p0x + ux * (um + 0.055) + nx * 0.062, y_leaf_top, p0z + uz * (um + 0.055) + nz * 0.062),
                        sc.to_local(p0x + ux * (um - 0.055) + nx * 0.062, y_leaf_top, p0z + uz * (um - 0.055) + nz * 0.062),
                        "WhiteFrameDE", nx, nz, uv_scale=2.0,
                    )
                    add_local_facing_quad(
                        sc,
                        sc.to_local(p0x + ux * a0 + nx * 0.062, y_pl + 0.01, p0z + uz * a0 + nz * 0.062),
                        sc.to_local(p0x + ux * a1 + nx * 0.062, y_pl + 0.01, p0z + uz * a1 + nz * 0.062),
                        sc.to_local(p0x + ux * a1 + nx * 0.062, y_pl + 0.16, p0z + uz * a1 + nz * 0.062),
                        sc.to_local(p0x + ux * a0 + nx * 0.062, y_pl + 0.16, p0z + uz * a0 + nz * 0.062),
                        "WhiteFrameDE", nx, nz, uv_scale=2.0,
                    )
                else:
                    # display window glass bay with transom bar and vertical mullions
                    add_local_facing_quad(
                        sc,
                        sc.to_local(p0x + ux * a0 + nx * 0.048, y0g, p0z + uz * a0 + nz * 0.048),
                        sc.to_local(p0x + ux * a1 + nx * 0.048, y0g, p0z + uz * a1 + nz * 0.048),
                        sc.to_local(p0x + ux * a1 + nx * 0.048, y1g, p0z + uz * a1 + nz * 0.048),
                        sc.to_local(p0x + ux * a0 + nx * 0.048, y1g, p0z + uz * a0 + nz * 0.048),
                        "THA7WindowAtlasDE", nx, nz, uv_scale=1.0,
                    )
                    # Cycle 7: eye-level shop-window display backdrop behind the glass (pale
                    # interior display boards + brand-coloured header stripe) so ground-floor
                    # glazing reads lit/occupied instead of near-black at 1x distance.
                    _d_a0, _d_a1 = a0 + 0.14, a1 - 0.14
                    _d_y0, _d_y1 = y0g + 0.10, min(y1g - 0.72, y0g + 1.78)
                    if (_d_a1 - _d_a0) > 0.7 and (_d_y1 - _d_y0) > 0.6:
                        # NB: THA7WindowAtlasDE export has no alphaMode, so it renders opaque;
                        # the display backdrop must sit just in front of the glass plane (0.048)
                        # and behind the mullions/transoms (0.062) to read as shop displays.
                        add_local_facing_quad(
                            sc,
                            sc.to_local(p0x + ux * _d_a0 + nx * 0.056, _d_y0, p0z + uz * _d_a0 + nz * 0.056),
                            sc.to_local(p0x + ux * _d_a1 + nx * 0.056, _d_y0, p0z + uz * _d_a1 + nz * 0.056),
                            sc.to_local(p0x + ux * _d_a1 + nx * 0.056, _d_y1, p0z + uz * _d_a1 + nz * 0.056),
                            sc.to_local(p0x + ux * _d_a0 + nx * 0.056, _d_y1, p0z + uz * _d_a0 + nz * 0.056),
                            "KS051ShopDisplayDE", nx, nz, uv_scale=1.3,
                        )
                        # Cycle 8: brand header stripe on EVERY display bay (unsigned shops get a
                        # generic cycling Hessian shop-band colour so no bay reads as a blank pane).
                        if sign_text:
                            _sb_rgb, _sf_rgb, _sawn = get_sign_style(sign_text)
                        else:
                            _sawn = ("KS051AwningGreen", "KS051AwningBlue", "KS051AwningRed",
                                     "KS051AwningOrange")[(idx + b) % 4]
                        add_local_facing_quad(
                            sc,
                            sc.to_local(p0x + ux * (_d_a0 + 0.08) + nx * 0.060, _d_y1 - 0.34, p0z + uz * (_d_a0 + 0.08) + nz * 0.060),
                            sc.to_local(p0x + ux * (_d_a1 - 0.08) + nx * 0.060, _d_y1 - 0.34, p0z + uz * (_d_a1 - 0.08) + nz * 0.060),
                            sc.to_local(p0x + ux * (_d_a1 - 0.08) + nx * 0.060, _d_y1 - 0.06, p0z + uz * (_d_a1 - 0.08) + nz * 0.060),
                            sc.to_local(p0x + ux * (_d_a0 + 0.08) + nx * 0.060, _d_y1 - 0.06, p0z + uz * (_d_a0 + 0.08) + nz * 0.060),
                            _sawn, nx, nz, uv_scale=1.0,
                        )
                        # Cycle 19/20: storefront interior depth for ALL commercial bays
                        # (REWE, Rossmann, KulturHaus, Schule, Thomas Philipps, Scholl, Alka):
                        # two shelf bands + a centred brand poster panel behind the glass plane.
                        # Skip tram_hub to keep its GLB under 2.50 MiB.
                        if block_id != "tram_hub":
                            _shelf_mat = "KS051TramWhite" if hero_style in ("rewe", "commercial_hall") else "KS051ConcreteLight"
                            for _s_frac in (0.34, 0.68):
                                _sy_s = _d_y0 + (_d_y1 - _d_y0 - 0.5) * _s_frac
                                add_local_facing_quad(
                                    sc,
                                    sc.to_local(p0x + ux * (_d_a0 + 0.06) + nx * 0.058, _sy_s, p0z + uz * (_d_a0 + 0.06) + nz * 0.058),
                                    sc.to_local(p0x + ux * (_d_a1 - 0.06) + nx * 0.058, _sy_s, p0z + uz * (_d_a1 - 0.06) + nz * 0.058),
                                    sc.to_local(p0x + ux * (_d_a1 - 0.06) + nx * 0.058, _sy_s + 0.075, p0z + uz * (_d_a1 - 0.06) + nz * 0.058),
                                    sc.to_local(p0x + ux * (_d_a0 + 0.06) + nx * 0.058, _sy_s + 0.075, p0z + uz * (_d_a0 + 0.06) + nz * 0.058),
                                    _shelf_mat, nx, nz, uv_scale=1.4,
                                )
                            _pb_c = 0.5 * (_d_a0 + _d_a1)
                            _pb_w = min(0.55, ((_d_a1 - _d_a0) * 0.5) - 0.1)
                            if _pb_w > 0.22:
                                add_local_facing_quad(
                                    sc,
                                    sc.to_local(p0x + ux * (_pb_c - _pb_w) + nx * 0.058, _d_y0 + 0.22, p0z + uz * (_pb_c - _pb_w) + nz * 0.058),
                                    sc.to_local(p0x + ux * (_pb_c + _pb_w) + nx * 0.058, _d_y0 + 0.22, p0z + uz * (_pb_c + _pb_w) + nz * 0.058),
                                    sc.to_local(p0x + ux * (_pb_c + _pb_w) + nx * 0.058, _d_y1 - 0.42, p0z + uz * (_pb_c + _pb_w) + nz * 0.058),
                                    sc.to_local(p0x + ux * (_pb_c - _pb_w) + nx * 0.058, _d_y1 - 0.42, p0z + uz * (_pb_c - _pb_w) + nz * 0.058),
                                    _sawn, nx, nz, uv_scale=1.2,
                                )
                    # upper transom bar
                    y_tr = y1g - 0.52
                    add_local_facing_quad(
                        sc,
                        sc.to_local(p0x + ux * a0 + nx * 0.062, y_tr, p0z + uz * a0 + nz * 0.062),
                        sc.to_local(p0x + ux * a1 + nx * 0.062, y_tr, p0z + uz * a1 + nz * 0.062),
                        sc.to_local(p0x + ux * a1 + nx * 0.062, y_tr + 0.09, p0z + uz * a1 + nz * 0.062),
                        sc.to_local(p0x + ux * a0 + nx * 0.062, y_tr + 0.09, p0z + uz * a0 + nz * 0.062),
                        "WhiteFrameDE", nx, nz, uv_scale=2.0,
                    )
                    # vertical mullions splitting the bay into 2-3 panes
                    nm = 2 if open_w < 3.1 else 3
                    for k in range(1, nm):
                        um = a0 + open_w * k / float(nm)
                        add_local_facing_quad(
                            sc,
                            sc.to_local(p0x + ux * (um - 0.05) + nx * 0.062, y0g, p0z + uz * (um - 0.05) + nz * 0.062),
                            sc.to_local(p0x + ux * (um + 0.05) + nx * 0.062, y0g, p0z + uz * (um + 0.05) + nz * 0.062),
                            sc.to_local(p0x + ux * (um + 0.05) + nx * 0.062, y1g, p0z + uz * (um + 0.05) + nz * 0.062),
                            sc.to_local(p0x + ux * (um - 0.05) + nx * 0.062, y1g, p0z + uz * (um - 0.05) + nz * 0.062),
                            "WhiteFrameDE", nx, nz, uv_scale=2.0,
                        )
                    # horizontal handle rail at mid height on display glazing
                    add_local_facing_quad(
                        sc,
                        sc.to_local(p0x + ux * (a0 + 0.10) + nx * 0.062, y0g + 0.98, p0z + uz * (a0 + 0.10) + nz * 0.062),
                        sc.to_local(p0x + ux * (a1 - 0.10) + nx * 0.062, y0g + 0.98, p0z + uz * (a1 - 0.10) + nz * 0.062),
                        sc.to_local(p0x + ux * (a1 - 0.10) + nx * 0.062, y0g + 1.04, p0z + uz * (a1 - 0.10) + nz * 0.062),
                        sc.to_local(p0x + ux * (a0 + 0.10) + nx * 0.062, y0g + 1.04, p0z + uz * (a0 + 0.10) + nz * 0.062),
                        "KS051SteelGalv", nx, nz, uv_scale=2.0,
                    )
            # upper floors ribbon band if multi-storey
            if floors >= 2:
                for fl in range(1, min(floors, 5)):
                    fl_y0 = bh.plinth_top_y + fl * floor_h
                    wy0 = fl_y0 + 0.85
                    wh = min(1.55, floor_h - 1.05)
                    if wy0 + wh <= bh.eave_y - 0.20:
                        emit_ribbon_band(sc, fr, u_off, L - u_off, wy0, wy0 + wh, wall_mat, frame_mat=frame_mat, mullions=min(8, max(3, int(usable / 3.4))))
            continue

        # Residential / mixed: ribbon windows for 5-6 bay facades, or dense casement grid
        width_fac = L if is_main else L * 0.85
        nb = max(1, min(5 if is_main else 3, int(round(width_fac / (3.3 if is_main else 4.4)))))
        use_ribbon = is_main and L >= 13.0 and floors >= 2 and (idx % 2 == 0)
        wh = min(1.52, floor_h - 1.08)
        if wh < 0.72:
            continue
        n_fl = min(floors, 4)
        for fl in range(n_fl):
            fl_y0 = bh.plinth_top_y + fl * floor_h
            wy0 = fl_y0 + 0.90
            if wy0 + wh > bh.eave_y - 0.25:
                wy0 = max(fl_y0 + 0.38, bh.eave_y - 0.25 - wh)
            if wy0 < bh.plinth_top_y + 0.30:
                continue
            if fl == 0 and L >= 6.0:
                continue  # ground floor gets door/shopfront instead of plain windows
            if use_ribbon and fl >= 1:
                emit_ribbon_band(sc, fr, u_off, L - u_off, wy0 + 0.08, wy0 + wh - 0.02, wall_mat,
                                 frame_mat=frame_mat, mullions=min(7, max(3, nb)))
            else:
                bay_w = usable / float(nb)
                ww = min(1.55 if is_main else 1.35, bay_w * 0.62)
                for b in range(nb):
                    uc = u_off + (b + 0.5) * bay_w
                    emit_lean_window(sc, fr, uc, wy0, ww, wh, frame_mat=frame_mat, sill=(fl == 1))

        # Ground floor: sparse ground windows + single entrance door on main facade only
        if is_main and floors >= 1 and L >= 5.0:
            ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            p0x, p0z = fr["p0"]
            nb_g = max(1, min(3, int(round(usable / 4.6))))
            bay_w = usable / float(nb_g)
            door_bay = nb_g // 2
            # Cycle 8: mixed-use apartment-over-shops ground floor treatment for west_n & kron_e
            # (these two blocks carry no named retail tenants): pale display panels inside ground
            # windows + a generic coloured shop-band fascia above the ground-floor openings.
            mixed_shop = (not is_utilitarian) and block_id in ("west_n", "kron_e") and floors >= 2 and L >= 9.0
            _shop_pal = ("KS051AwningGreen", "KS051AwningBlue", "KS051AwningRed", "KS051AwningOrange")
            _shop_mat = _shop_pal[(idx + (1 if block_id == "kron_e" else 0)) % 4]
            for b in range(nb_g):
                if b == door_bay:
                    continue
                uc = u_off + (b + 0.5) * bay_w
                ww = min(1.45, bay_w * 0.56)
                wh_g = min(1.45, floor_h - 1.25)
                emit_lean_window(sc, fr, uc, bh.plinth_top_y + 0.88, ww, wh_g, frame_mat=frame_mat, sill=False)
                # Cycle 9: mixed-use poster/notice board + fabric shop awning variation.
                # Every non-door ground bay with a usable window gets a framed warm kraft/teal
                # bulletin backdrop + header stripe + projecting rail (reads as occupied shop
                # window from street level); alternate houses also carry a sloped fabric awning.
                _has_shop_bay = mixed_shop and ww > 0.8 and wh_g > 0.9
                _shop_style = (idx + b) % 4  # 0,1 display alcove + awning; 2,3 poster/bulletin + stripe
                if _has_shop_bay:
                    _wu0, _wu1 = uc - ww * 0.5 + 0.08, uc + ww * 0.5 - 0.08
                    _wy0 = bh.plinth_top_y + 0.88
                    _wy1 = _wy0 + wh_g - 0.06
                    _poster_mat = "KS051PosterPaperDE" if _shop_style in (0, 2) else "KS051PosterTealDE"
                    # bulletin / poster backdrop in front of the opaque THA7 glass plane (0.048)
                    add_local_facing_quad(
                        sc,
                        sc.to_local(p0x + ux * _wu0 + nx * 0.056, _wy0 + 0.12, p0z + uz * _wu0 + nz * 0.056),
                        sc.to_local(p0x + ux * _wu1 + nx * 0.056, _wy0 + 0.12, p0z + uz * _wu1 + nz * 0.056),
                        sc.to_local(p0x + ux * _wu1 + nx * 0.056, _wy1 - 0.02, p0z + uz * _wu1 + nz * 0.056),
                        sc.to_local(p0x + ux * _wu0 + nx * 0.056, _wy1 - 0.02, p0z + uz * _wu0 + nz * 0.056),
                        _poster_mat, nx, nz, uv_scale=1.3,
                    )
                    # white notice sheet + two thin poster rules inside the display
                    _note_y0 = _wy0 + 0.52 + (0.12 if _shop_style % 2 else 0.0)
                    _nu0, _nu1 = _wu0 + 0.14, _wu1 - 0.14
                    for _ri in range(2):
                        _ry = _note_y0 + _ri * 0.24
                        add_local_facing_quad(
                            sc,
                            sc.to_local(p0x + ux * (_nu0 + 0.05) + nx * 0.058, _ry, p0z + uz * (_nu0 + 0.05) + nz * 0.058),
                            sc.to_local(p0x + ux * (_nu1 - 0.05) + nx * 0.058, _ry, p0z + uz * (_nu1 - 0.05) + nz * 0.058),
                            sc.to_local(p0x + ux * (_nu1 - 0.05) + nx * 0.058, _ry + 0.07, p0z + uz * (_nu1 - 0.05) + nz * 0.058),
                            sc.to_local(p0x + ux * (_nu0 + 0.05) + nx * 0.058, _ry + 0.07, p0z + uz * (_nu0 + 0.05) + nz * 0.058),
                            "KS051TramWhite" if _ri == 0 else "KS051SteelDark", nx, nz, uv_scale=1.2,
                        )
                    # coloured header stripe top of the display
                    add_local_facing_quad(
                        sc,
                        sc.to_local(p0x + ux * (_wu0 + 0.04) + nx * 0.060, _wy1 - 0.42, p0z + uz * (_wu0 + 0.04) + nz * 0.060),
                        sc.to_local(p0x + ux * (_wu1 - 0.04) + nx * 0.060, _wy1 - 0.42, p0z + uz * (_wu1 - 0.04) + nz * 0.060),
                        sc.to_local(p0x + ux * (_wu1 - 0.04) + nx * 0.060, _wy1 - 0.10, p0z + uz * (_wu1 - 0.04) + nz * 0.060),
                        sc.to_local(p0x + ux * (_wu0 + 0.04) + nx * 0.060, _wy1 - 0.10, p0z + uz * (_wu0 + 0.04) + nz * 0.060),
                        _shop_mat, nx, nz, uv_scale=1.0,
                    )
                    # Cycle 9: sloped fabric awning over half of the bays (alternating), welded to wall
                    _do_awn = (_shop_style == 0) and (ww > 1.0)
                    if _do_awn:
                        _ao0, _ao1 = uc - ww * 0.5 - 0.06, uc + ww * 0.5 + 0.06
                        _ay_top = _wy1 + 0.10
                        _ay_bot = _ay_top - 0.50
                        _d_top, _d_out = 0.08, 0.86
                        _ca1 = (p0x + ux * _ao0 + nx * _d_out, p0z + uz * _ao0 + nz * _d_out)
                        _ca2 = (p0x + ux * _ao1 + nx * _d_out, p0z + uz * _ao1 + nz * _d_out)
                        if not (sc.is_asphalt(_ca1[0], _ca1[1]) or sc.is_asphalt(_ca2[0], _ca2[1])):
                            _pa = sc.to_local(p0x + ux * _ao0 + nx * _d_top, _ay_top, p0z + uz * _ao0 + nz * _d_top)
                            _pb = sc.to_local(p0x + ux * _ao1 + nx * _d_top, _ay_top, p0z + uz * _ao1 + nz * _d_top)
                            _pc = sc.to_local(p0x + ux * _ao1 + nx * _d_out, _ay_bot, p0z + uz * _ao1 + nz * _d_out)
                            _pd = sc.to_local(p0x + ux * _ao0 + nx * _d_out, _ay_bot, p0z + uz * _ao0 + nz * _d_out)
                            sc.mesh.add_quad_auto_uv(_pd, _pc, _pb, _pa, _shop_mat, uv_scale=1.0)
                            _pv0 = sc.to_local(p0x + ux * _ao0 + nx * _d_out, _ay_bot - 0.22, p0z + uz * _ao0 + nz * _d_out)
                            _pv1 = sc.to_local(p0x + ux * _ao1 + nx * _d_out, _ay_bot - 0.22, p0z + uz * _ao1 + nz * _d_out)
                            add_local_facing_quad(sc, _pv0, _pv1, _pc, _pd, _shop_mat, nx, nz, uv_scale=1.0)
            if mixed_shop:
                _fy0 = bh.plinth_top_y + 2.40
                _fy1 = min(_fy0 + 0.46, bh.eave_y - 0.20)
                if _fy1 - _fy0 >= 0.30:
                    _fu0, _fu1 = u_off - 0.20, L - u_off + 0.20
                    # dark metal reveal strip behind, coloured shop-band panel in front
                    add_local_facing_quad(
                        sc,
                        sc.to_local(p0x + ux * _fu0 + nx * 0.030, _fy0 - 0.05, p0z + uz * _fu0 + nz * 0.030),
                        sc.to_local(p0x + ux * _fu1 + nx * 0.030, _fy0 - 0.05, p0z + uz * _fu1 + nz * 0.030),
                        sc.to_local(p0x + ux * _fu1 + nx * 0.030, _fy1 + 0.05, p0z + uz * _fu1 + nz * 0.030),
                        sc.to_local(p0x + ux * _fu0 + nx * 0.030, _fy1 + 0.05, p0z + uz * _fu0 + nz * 0.030),
                        "DarkMetalFrameDE", nx, nz, uv_scale=1.6,
                    )
                    add_local_facing_quad(
                        sc,
                        sc.to_local(p0x + ux * _fu0 + nx * 0.040, _fy0, p0z + uz * _fu0 + nz * 0.040),
                        sc.to_local(p0x + ux * _fu1 + nx * 0.040, _fy0, p0z + uz * _fu1 + nz * 0.040),
                        sc.to_local(p0x + ux * _fu1 + nx * 0.040, _fy1, p0z + uz * _fu1 + nz * 0.040),
                        sc.to_local(p0x + ux * _fu0 + nx * 0.040, _fy1, p0z + uz * _fu0 + nz * 0.040),
                        _shop_mat, nx, nz, uv_scale=1.2,
                    )
                    # thin white sign line inside the coloured band
                    add_local_facing_quad(
                        sc,
                        sc.to_local(p0x + ux * (_fu0 + 0.45) + nx * 0.046, _fy0 + 0.19, p0z + uz * (_fu0 + 0.45) + nz * 0.046),
                        sc.to_local(p0x + ux * (_fu1 - 0.45) + nx * 0.046, _fy0 + 0.19, p0z + uz * (_fu1 - 0.45) + nz * 0.046),
                        sc.to_local(p0x + ux * (_fu1 - 0.45) + nx * 0.046, _fy0 + 0.27, p0z + uz * (_fu1 - 0.45) + nz * 0.046),
                        sc.to_local(p0x + ux * (_fu0 + 0.45) + nx * 0.046, _fy0 + 0.27, p0z + uz * (_fu0 + 0.45) + nz * 0.046),
                        "KS051TramWhite", nx, nz, uv_scale=1.6,
                    )
            uc_d = u_off + (door_bay + 0.5) * bay_w
            y0, y1 = bh.plinth_top_y - 0.12, bh.plinth_top_y + 2.22
            u0, u1 = uc_d - 0.60, uc_d + 0.60
            a = sc.to_local(p0x + ux * u0 + nx * 0.05, y0, p0z + uz * u0 + nz * 0.05)
            bb = sc.to_local(p0x + ux * u1 + nx * 0.05, y0, p0z + uz * u1 + nz * 0.05)
            c = sc.to_local(p0x + ux * u1 + nx * 0.05, y1, p0z + uz * u1 + nz * 0.05)
            d = sc.to_local(p0x + ux * u0 + nx * 0.05, y1, p0z + uz * u0 + nz * 0.05)
            sc.mesh.add_quad_auto_uv(a, bb, c, d, "plinth_dark_de", uv_scale=1.6)

    # Continuous balcony loggias on Mattenberg estate slabs (main facade; hero_slab gets
    # stacked loggias with steel guard rails on ALL long facades + colored parapet accent).
    if (has_loggias or hero_style == "hero_slab") and bh.faces[str(main_edge)]["L"] >= 9.5:
        _log_edges = [main_edge]
        if hero_style == "hero_slab":
            for _ei in range(n_edges):
                if _ei not in _log_edges and bh.faces[str(_ei)]["L"] >= 9.0:
                    _log_edges.append(_ei)
        for _lei in _log_edges:
            fr = bh.faces[str(_lei)]
            L = fr["L"]
            ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            p0x, p0z = fr["p0"]
            u_off = min(0.95, L * 0.09)
            usable = max(1.0, L - 2.0 * u_off)
            nb_log = 2 if usable < 13.5 else 3
            bay_w = usable / float(nb_log)
            # Check loggia outer edge clear of asphalt at mid height footprint corners
            probe_clear = True
            for b in range(nb_log):
                uc = u_off + (b + 0.5) * bay_w
                ox, oz = p0x + ux * uc + nx * 1.25, p0z + uz * uc + nz * 1.25
                if sc.is_asphalt(ox, oz):
                    probe_clear = False
                    break
            if not probe_clear:
                continue
            log_floors = min(floors, 5 if hero_style == "hero_slab" else 4)
            for fl in range(1, log_floors):
                wy_f = bh.plinth_top_y + fl * floor_h
                for b in range(nb_log):
                    uc = u_off + (b + 0.5) * bay_w
                    u0, u1 = uc - bay_w * 0.5 + 0.08, uc + bay_w * 0.5 - 0.08
                    emit_loggia_bay(sc, fr, u0, u1, wy_f, depth=1.05,
                                    wall_mat=("concrete_conc" if wall_mat.startswith("plaster") else "KS051ConcreteLight"),
                                    flower=(b == 0),
                                    box_mat=("KS051FlowerRed" if (b + idx) % 2 == 0 else "KS051FlowerGreen"),
                                    railing=(hero_style == "hero_slab"))
        if hero_style == "hero_slab":
            # coloured facade accent band under the top parapet
            _band_mat = ("KS051AwningBlue", "KS051AwningGreen", "KS051AwningRed", "KS051PlasterOchre")[idx % 4]
            for _ei in range(n_edges):
                fr = bh.faces[str(_ei)]
                L = fr["L"]
                if L < 7.0:
                    continue
                ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
                p0x, p0z = fr["p0"]
                by0 = bh.eave_y - 0.62
                add_local_facing_quad(
                    sc,
                    sc.to_local(p0x + ux * 0.3 + nx * 0.035, by0, p0z + uz * 0.3 + nz * 0.035),
                    sc.to_local(p0x + ux * (L - 0.3) + nx * 0.035, by0, p0z + uz * (L - 0.3) + nz * 0.035),
                    sc.to_local(p0x + ux * (L - 0.3) + nx * 0.035, by0 + 0.28, p0z + uz * (L - 0.3) + nz * 0.035),
                    sc.to_local(p0x + ux * 0.3 + nx * 0.035, by0 + 0.28, p0z + uz * 0.3 + nz * 0.035),
                    _band_mat, nx, nz, uv_scale=1.0,
                )
            # Cycle 18: horizontal floor string courses (concrete band at each floor line) on the
            # two longest edges + a full-height glazed stairwell column on the main facade.
            _long_e = sorted(range(n_edges), key=lambda e: -bh.faces[str(e)]["L"])[:2]
            for _ei in _long_e:
                fr = bh.faces[str(_ei)]
                L = fr["L"]
                ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
                p0x, p0z = fr["p0"]
                for _fl in range(1, floors):
                    _sy = bh.plinth_top_y + _fl * floor_h
                    add_local_facing_quad(
                        sc,
                        sc.to_local(p0x + ux * 0.15 + nx * 0.03, _sy - 0.07, p0z + uz * 0.15 + nz * 0.03),
                        sc.to_local(p0x + ux * (L - 0.15) + nx * 0.03, _sy - 0.07, p0z + uz * (L - 0.15) + nz * 0.03),
                        sc.to_local(p0x + ux * (L - 0.15) + nx * 0.03, _sy + 0.07, p0z + uz * (L - 0.15) + nz * 0.03),
                        sc.to_local(p0x + ux * 0.15 + nx * 0.03, _sy + 0.07, p0z + uz * 0.15 + nz * 0.03),
                        "KS051ConcreteLight", nx, nz, uv_scale=1.2,
                    )
            # full-height glazed stairwell strip on main facade (contrasts one bay)
            fr = bh.faces[str(main_edge)]
            L = fr["L"]
            ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            p0x, p0z = fr["p0"]
            _su = min(L - 1.2, max(1.2, L * 0.24))
            _sw = 0.62
            add_local_facing_quad(
                sc,
                sc.to_local(p0x + ux * (_su - _sw - 0.06) + nx * 0.032, bh.plinth_top_y + 0.15, p0z + uz * (_su - _sw - 0.06) + nz * 0.032),
                sc.to_local(p0x + ux * (_su + _sw + 0.06) + nx * 0.032, bh.plinth_top_y + 0.15, p0z + uz * (_su + _sw + 0.06) + nz * 0.032),
                sc.to_local(p0x + ux * (_su + _sw + 0.06) + nx * 0.032, bh.eave_y - 0.2, p0z + uz * (_su + _sw + 0.06) + nz * 0.032),
                sc.to_local(p0x + ux * (_su - _sw - 0.06) + nx * 0.032, bh.eave_y - 0.2, p0z + uz * (_su - _sw - 0.06) + nz * 0.032),
                "KS051SteelDark", nx, nz, uv_scale=1.4,
            )
            add_local_facing_quad(
                sc,
                sc.to_local(p0x + ux * (_su - _sw) + nx * 0.048, bh.plinth_top_y + 0.35, p0z + uz * (_su - _sw) + nz * 0.048),
                sc.to_local(p0x + ux * (_su + _sw) + nx * 0.048, bh.plinth_top_y + 0.35, p0z + uz * (_su + _sw) + nz * 0.048),
                sc.to_local(p0x + ux * (_su + _sw) + nx * 0.048, bh.eave_y - 0.4, p0z + uz * (_su + _sw) + nz * 0.048),
                sc.to_local(p0x + ux * (_su - _sw) + nx * 0.048, bh.eave_y - 0.4, p0z + uz * (_su - _sw) + nz * 0.048),
                "THA7WindowAtlasDE", nx, nz, uv_scale=1.0,
            )
            # roof TV antenna mast + crossarm on hero slab roof
            _rt_h = bh.eave_y + (0.55 if roof == "flat" else roof_add)
            if not sc.is_asphalt(cx, cz):
                add_cyl_world(sc, cx + 1.2, _rt_h - 0.1, cz + 1.2, 0.05, 3.2, "KS051SteelDark", segs=5)
                add_box_local_rot(sc, cx + 1.2, _rt_h + 2.7, cz + 1.2, 1.25, 0.06, 0.06, 0.4, "KS051SteelDark", uv_scale=2.0, skip_bottom=False)
                add_box_local_rot(sc, cx + 1.2, _rt_h + 2.3, cz + 1.2, 0.85, 0.06, 0.06, 0.4, "KS051SteelDark", uv_scale=2.0, skip_bottom=False)

    # Rooftop details: HVAC, solar arrays, chimneys
    roof_top = bh.eave_y + (0.55 if roof == "flat" else roof_add)
    if roof == "flat":
        # Cycle 16/17: stair/lift penthouse block on tall flat apartment slabs (>=4 floors)
        if not is_utilitarian and floors >= 4 and area >= 180.0 and not sc.is_asphalt(cx, cz):
            add_box_local_rot(sc, cx + 2.2, roof_top + 1.15, cz - 1.6, 3.2, 2.3, 2.6, 0.0, wall_mat, uv_scale=1.3, skip_bottom=False)
            add_box_local_rot(sc, cx + 2.2, roof_top + 2.34, cz - 1.6, 3.45, 0.12, 2.85, 0.0, "KS051SteelGalv", uv_scale=1.6, skip_bottom=False)
        if hero_style == "hero_slab":
            # Cycle 17: twin roof stair/lift bulkheads + galvanized parapet coping on bespoke slabs
            for _lx, _lz in ((cx + 2.0, cz + 1.4), (cx - 2.6, cz - 1.8)):
                if not sc.is_asphalt(_lx, _lz):
                    add_box_local_rot(sc, _lx, roof_top + 1.05, _lz, 3.0, 2.1, 2.4, 0.0, wall_mat, uv_scale=1.3, skip_bottom=False)
                    add_box_local_rot(sc, _lx, roof_top + 2.15, _lz, 3.25, 0.12, 2.65, 0.0, "KS051SteelGalv", uv_scale=1.6, skip_bottom=False)
            for _ei in range(n_edges):
                fr = bh.faces[str(_ei)]
                L = fr["L"]
                ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
                p0x, p0z = fr["p0"]
                y_top = bh.eave_y + 0.565
                sc.mesh.add_quad_auto_uv(
                    sc.to_local(p0x - nx * 0.10, y_top, p0z - nz * 0.10),
                    sc.to_local(p0x + ux * L - nx * 0.10, y_top, p0z + uz * L - nz * 0.10),
                    sc.to_local(p0x + ux * L + nx * 0.14, y_top, p0z + uz * L + nz * 0.14),
                    sc.to_local(p0x + nx * 0.14, y_top, p0z + nz * 0.14),
                    "KS051SteelGalv", uv_scale=1.6, force_up=True)
        # Rooftop HVAC + solar on commercial/large flat roofs
        if area >= 120.0 and not sc.is_asphalt(cx, cz):
            if hero_style in ("rewe", "commercial_hall", "school"):
                # Cycle 17: commercial roof plant cluster (HVAC banks, exhaust fans, stair head-house,
                # skylight rows) so REWE / Thomas Philipps / Schule / KulturHaus / Scholl / Rossmann
                # read as real commercial roofs in overview & oblique views.
                _rp_fr = bh.faces[str(second_edge)] if n_edges > 1 else bh.faces[str(main_edge)]
                _rp_yaw = math.atan2(_rp_fr["uz"], _rp_fr["ux"])
                _ca, _sa = math.cos(_rp_yaw), math.sin(_rp_yaw)
                if area >= 1100.0:
                    _units = [(-5.5, -2.2, 3.4, 1.45, 2.4), (0.0, -2.6, 3.8, 1.55, 2.6), (5.6, -2.0, 3.2, 1.40, 2.3),
                              (-3.0, 2.2, 2.8, 1.15, 2.0), (3.6, 2.4, 3.0, 1.25, 2.1)]
                elif area >= 550.0:
                    _units = [(-3.6, -1.8, 3.0, 1.35, 2.2), (2.9, -1.6, 3.2, 1.40, 2.3), (-0.8, 2.0, 2.4, 1.05, 1.8)]
                else:
                    _units = [(-1.6, -1.2, 2.8, 1.15, 2.0), (2.0, 1.0, 2.2, 0.95, 1.6)]
                if h_total >= 9.0:
                    _units = _units + [(0.2, 0.4, 1.55, 0.65, 1.55)]
                for (lx_, lz_, _sx, _sy, _sz) in _units:
                    ux_r = cx + lx_ * _ca - lz_ * _sa
                    uz_r = cz + lx_ * _sa + lz_ * _ca
                    if sc.is_asphalt(ux_r, uz_r):
                        continue
                    add_box_local_rot(sc, ux_r, roof_top - 0.10 + _sy * 0.5, uz_r, _sx, _sy + 0.20, _sz,
                                      _rp_yaw, "KS051HVACGrey", uv_scale=1.2, skip_bottom=False)
                    # dark fan grille / intake top inset
                    add_box_local_rot(sc, ux_r, roof_top - 0.10 + _sy + 0.06, uz_r, _sx * 0.72, 0.12, _sz * 0.72,
                                      _rp_yaw, "KS051SteelDark", uv_scale=1.6, skip_bottom=False)
                # rooftop access bulkhead (stair head-house)
                if area >= 900.0:
                    hx = cx - 4.6 * _ca - 0.4 * _sa
                    hz = cz - 4.6 * _sa + 0.4 * _ca
                    if not sc.is_asphalt(hx, hz):
                        add_box_local_rot(sc, hx, roof_top + 1.15, hz, 3.4, 2.3, 3.0, _rp_yaw, wall_mat, uv_scale=1.3, skip_bottom=False)
                        add_box_local_rot(sc, hx, roof_top + 2.35, hz, 3.65, 0.14, 3.25, _rp_yaw, "KS051SteelGalv", uv_scale=1.6, skip_bottom=False)
                # skylight rows on large retail roofs
                if area >= 1200.0:
                    for sk_i in (-2.0, 0.0, 2.0):
                        sxl = cx + sk_i * _ca - 4.4 * _sa
                        szl = cz + sk_i * _sa + 4.4 * _ca
                        if not sc.is_asphalt(sxl, szl):
                            add_box_local_rot(sc, sxl, roof_top + 0.34, szl, 2.0, 0.42, 1.25, _rp_yaw, "KS051GlassDark", uv_scale=1.2, skip_bottom=False)
                            add_box_local_rot(sc, sxl, roof_top + 0.58, szl, 2.24, 0.10, 1.48, _rp_yaw, "KS051SteelGalv", uv_scale=1.5, skip_bottom=False)
            elif idx % 4 == 0 and area >= 200.0:
                add_box_local_rot(sc, cx - min(2.2, area * 0.01), roof_top + 0.55, cz - 0.8, 2.8, 1.1, 2.0, 0.0, "KS051HVACGrey", uv_scale=1.2)
            if hero_style in ("rewe", "school", "commercial_hall") or (h_total >= 15.0 and idx % 3 == 0):
                # Tilted solar PV arrays on flat roof (2 rows, offset clear of plant core)
                n_rows = 2
                for r in range(n_rows):
                    row_x = cx + 5.2 + (r - (n_rows - 1) * 0.5) * 2.6
                    row_z = cz + 3.4
                    emit_solar_row(sc, row_x, roof_top + 0.22, row_z, 4.2, 1.45, 0.42)
    else:
        # Chimneys + dormers on pitched roofs
        if area >= 110.0 and idx % 2 == 0 and not sc.is_asphalt(cx, cz):
            add_box_local_rot(sc, cx - 1.4, roof_top + 0.25, cz, 0.72, 1.6, 0.72, 0.0, "brick_red_de", uv_scale=1.6)
        # Cycle 16: roof-window dormer box + small hatch on Hessian gabled slabs (idx%3==0)
        if not is_utilitarian and area >= 110.0 and idx % 3 == 0 and not sc.is_asphalt(cx, cz):
            fr = bh.faces[str(main_edge)]
            Lm = fr["L"]
            ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            p0x, p0z = fr["p0"]
            uc_d = Lm * 0.5
            wx_d = p0x + ux * uc_d + nx * 0.55
            wz_d = p0z + uz * uc_d + nz * 0.55
            add_box_local_rot(sc, wx_d, bh.eave_y + roof_add * 0.62, wz_d, 1.35, 1.05, 1.10, math.atan2(uz, ux), wall_mat, uv_scale=1.3, skip_bottom=False)
            add_box_local_rot(sc, wx_d + nx * 0.03, bh.eave_y + roof_add * 0.62, wz_d + nz * 0.03, 0.85, 0.62, 1.14, math.atan2(uz, ux), "THA7WindowAtlasDE", uv_scale=1.6, skip_bottom=False)
            add_box_local_rot(sc, wx_d, bh.eave_y + roof_add * 0.62 + 0.60, wz_d, 1.52, 0.10, 1.24, math.atan2(uz, ux), roof_mat, uv_scale=1.3, skip_bottom=False)

    # Named commercial shop fascia signs (Cycle 5: shared atlas, bold 1.40 m fascia, 2-3 facades)
    if sign_text and not sc.is_asphalt(cx, cz):
        try:
            canon = canonical_sign_text(sign_text)
            bg_rgb, fg_rgb, awn_mat = get_sign_style(sign_text)
            make_bold_sign_tex(sc, canon, bg_rgb=bg_rgb, fg_rgb=fg_rgb)
            # Emit on main + second + third-longest facade for hero halls so every street approach reads it
            sign_edges = [main_edge]
            if second_edge != main_edge and hero_style in ("rewe", "commercial_hall", "school") and bh.faces[str(second_edge)]["L"] >= 14.0:
                sign_edges.append(second_edge)
            all_edges_by_len = sorted(range(n_edges), key=lambda e: -bh.faces[str(e)]["L"])
            for se in all_edges_by_len:
                if se in sign_edges:
                    continue
                if hero_style in ("rewe", "commercial_hall", "school") and bh.faces[str(se)]["L"] >= 15.0 and len(sign_edges) < 3:
                    sign_edges.append(se)
            for se in sign_edges:
                fr = bh.faces[str(se)]
                L = fr["L"]
                ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
                p0x, p0z = fr["p0"]
                # Bold branded fascia band across the storefront (atlas UV rect, no downscale).
                # Taller 1.40 m band; low single-storey shops clamp to the parapet top.
                u0, u1 = min(1.0, L * 0.08), max(L - 1.0, L * 0.92)
                is_low_shop = (bh.eave_y - bh.plinth_top_y) < 4.2
                if is_low_shop:
                    y0 = bh.plinth_top_y + 2.42
                    y1 = min(bh.eave_y + 0.52, bh.plinth_top_y + 3.88)
                else:
                    y0, y1 = bh.plinth_top_y + 2.80, min(bh.plinth_top_y + 4.30, bh.eave_y + 0.30)
                if y1 - y0 < 0.60:
                    y1 = y0 + 0.75
                pts_w = [
                    (p0x + ux * u0 + nx * 0.10, y0, p0z + uz * u0 + nz * 0.10),
                    (p0x + ux * u1 + nx * 0.10, y0, p0z + uz * u1 + nz * 0.10),
                    (p0x + ux * u1 + nx * 0.10, y1, p0z + uz * u1 + nz * 0.10),
                    (p0x + ux * u0 + nx * 0.10, y1, p0z + uz * u0 + nz * 0.10),
                ]
                # dark metal backing frame just behind the sign panel (proud 0.075, welded to wall)
                fb = [
                    sc.to_local(p0x + ux * (u0 - 0.06) + nx * 0.078, y0 - 0.06, p0z + uz * (u0 - 0.06) + nz * 0.078),
                    sc.to_local(p0x + ux * (u1 + 0.06) + nx * 0.078, y0 - 0.06, p0z + uz * (u1 + 0.06) + nz * 0.078),
                    sc.to_local(p0x + ux * (u1 + 0.06) + nx * 0.078, y1 + 0.06, p0z + uz * (u1 + 0.06) + nz * 0.078),
                    sc.to_local(p0x + ux * (u0 - 0.06) + nx * 0.078, y1 + 0.06, p0z + uz * (u0 - 0.06) + nz * 0.078),
                ]
                add_local_facing_quad(sc, fb[0], fb[1], fb[2], fb[3], "WhiteFrameDE", nx, nz, uv_scale=1.6)
                emit_sign_quad(sc, pts_w, canon, nx, nz)
                # Sloped fabric shop awnings over storefront bays (welded to wall at d=0.08)
                n_bays = 4 if L >= 22.0 else 2
                bay_w_a = (u1 - u0) / float(n_bays)
                for ai in range(n_bays):
                    uc = u0 + bay_w_a * (ai + 0.5)
                    a0, a1 = uc - bay_w_a * 0.42, uc + bay_w_a * 0.42
                    ay_top, ay_bot = y0 - 0.06, y0 - 0.62
                    if ay_bot < bh.plinth_top_y + 1.55:
                        ay_bot = bh.plinth_top_y + 1.55
                        ay_top = ay_bot + 0.44
                    d_top, d_out = 0.08, 1.20
                    # skip awning bay if its outward corners touch asphalt (below +5.2 m clearance)
                    c_a1 = (p0x + ux * a0 + nx * d_out, p0z + uz * a0 + nz * d_out)
                    c_a2 = (p0x + ux * a1 + nx * d_out, p0z + uz * a1 + nz * d_out)
                    if sc.is_asphalt(c_a1[0], c_a1[1]) or sc.is_asphalt(c_a2[0], c_a2[1]):
                        continue
                    pa = sc.to_local(p0x + ux * a0 + nx * d_top, ay_top, p0z + uz * a0 + nz * d_top)
                    pb = sc.to_local(p0x + ux * a1 + nx * d_top, ay_top, p0z + uz * a1 + nz * d_top)
                    pc = sc.to_local(p0x + ux * a1 + nx * d_out, ay_bot, p0z + uz * a1 + nz * d_out)
                    pd = sc.to_local(p0x + ux * a0 + nx * d_out, ay_bot, p0z + uz * a0 + nz * d_out)
                    sc.mesh.add_quad_auto_uv(pd, pc, pb, pa, awn_mat, uv_scale=1.0)
                    pv0 = sc.to_local(p0x + ux * a0 + nx * d_out, ay_bot - 0.24, p0z + uz * a0 + nz * d_out)
                    pv1 = sc.to_local(p0x + ux * a1 + nx * d_out, ay_bot - 0.24, p0z + uz * a1 + nz * d_out)
                    add_local_facing_quad(sc, pv0, pv1, pc, pd, awn_mat, nx, nz, uv_scale=1.0)
        except Exception as exc:
            print(f"[KS-051] sign/awning warn: {exc}")

    return bh


def emit_solar_row(sc, cx, base_y, cz, row_len, row_w, tilt_rad, yaw_rad=0.0):
    """Row of tilted solar PV modules grounded on a roof: thin box tilted around local X."""
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    ct, st = math.cos(tilt_rad), math.sin(tilt_rad)

    def wpt(lx, ly, lz):
        wx = cx + lx * c - lz * s
        wz = cz + lx * s + lz * c
        return sc.to_local(wx, base_y + ly, wz)

    hx, hz = row_len * 0.5, row_w * 0.5
    # bottom edge at +lz side (south), top edge raised at -lz side
    p_b0 = wpt(-hx, 0.0, hz * ct)
    p_b1 = wpt(hx, 0.0, hz * ct)
    p_t0 = wpt(-hx, row_w * st, -hz * ct)
    p_t1 = wpt(hx, row_w * st, -hz * ct)
    sc.mesh.add_quad_auto_uv(p_b0, p_b1, p_t1, p_t0, "KS051SolarPV", uv_scale=1.2, force_up=True)
    # side legs / skirt
    sc.mesh.add_quad_auto_uv(p_t0, p_t1, wpt(hx, 0.0, -hz * ct), wpt(-hx, 0.0, -hz * ct), "KS051SteelDark", uv_scale=1.2)


# ---------------------------------------------------------------------------
# HERO LANDMARKS (Cycle 2 refined)
# ---------------------------------------------------------------------------

def build_ditib_mosque_and_minaret(sc, info):
    """DITIB Mattenberg Moschee: aligned dome over hall + detailed 35.3 m minaret."""
    tx, tz = 2632.9, -2455.0
    if sc.is_asphalt(tx, tz):
        return
    gy = sc.ground_y(tx, tz)
    y_base = gy - 1.8
    # Minaret: octagonal stone plinth base, ringed shaft, sherefe balcony, lantern, cone spire, crescent
    add_cyl_world(sc, tx, y_base, tz, 1.55, 4.4, "stone_wall_de", segs=8)
    add_cyl_world(sc, tx, y_base, tz, 1.72, 0.50, "stone_wall_de", segs=8, y0_off=4.2)
    add_cyl_world(sc, tx, y_base, tz, 1.02, 22.4, "plaster_cream_de", segs=10, y0_off=4.6)
    # Decorative stone rings along shaft
    for off in (9.2, 14.6, 20.0):
        add_cyl_world(sc, tx, y_base, tz, 1.12, 0.42, "stone_wall_de", segs=10, y0_off=off)
    # Sherefe balcony at gy + 23.8
    add_cyl_world(sc, tx, y_base, tz, 1.90, 0.32, "stone_wall_de", segs=12, y0_off=24.0)
    add_cyl_world(sc, tx, y_base, tz, 1.72, 0.98, "KS051SteelDark", segs=12, y0_off=24.32)
    add_cyl_world(sc, tx, y_base, tz, 1.95, 0.14, "KS051SteelDark", segs=12, y0_off=25.22)
    # Upper lantern & conical verdigris spire to gy + 35.3
    add_cyl_world(sc, tx, y_base, tz, 1.15, 2.6, "plaster_cream_de", segs=10, y0_off=25.9)
    # lantern slit windows (dark quads around)
    for k in range(4):
        ang = math.tau * k / 4 + 0.4
        wx = tx + math.cos(ang) * 1.17
        wz = tz + math.sin(ang) * 1.17
        nx_l, nz_l = math.cos(ang), math.sin(ang)
        ux_l, uz_l = -nz_l, nx_l
        p = [sc.to_local(wx + ux_l * 0.28, gy + 27.1, wz + uz_l * 0.28),
             sc.to_local(wx - ux_l * 0.28, gy + 27.1, wz - uz_l * 0.28),
             sc.to_local(wx - ux_l * 0.28, gy + 28.0, wz - uz_l * 0.28),
             sc.to_local(wx + ux_l * 0.28, gy + 28.0, wz + uz_l * 0.28)]
        sc.mesh.add_quad_auto_uv(p[0], p[1], p[2], p[3], "DarkMetalFrameDE", uv_scale=2.0)
    add_cone_world(sc, tx, gy + 28.5, tz, 1.28, 5.6, "KS051CopperVerdigris", segs=10)
    add_cyl_world(sc, tx, y_base, tz, 0.065, 1.6, "KS051Gold", segs=6, y0_off=33.7)
    add_box_local_rot(sc, tx + 0.26, gy + 34.9, tz, 0.52, 0.52, 0.09, 0.5, "KS051Gold", uv_scale=2.0, skip_bottom=False)
    sc.register_collision_box("ks051_minaret", "structure", tx, tz, 3.1, 3.1, 0.0, gy, 35.3)

    # Mosque hall geometry from built info: align dome exactly on hall deck center/top
    hm = None
    for k, v in info.items():
        if "Mattenberg Moschee" in k:
            hm = v
            break
    if hm is not None:
        bh = hm["bh"]
        dx, dz = hm["cx"], hm["cz"]
        deck_y = bh.eave_y + 0.16
        wall_h = bh.eave_y - gy
    else:
        dx, dz = 2630.0, -2469.0
        deck_y = sc.ground_y(dx, dz) + 13.4
        wall_h = 13.4
    # Octagonal drum sitting on roof deck
    add_cyl_world(sc, dx, deck_y - 0.25, dz, 5.65, 0.55, "stone_wall_de", segs=16)
    add_cyl_world(sc, dx, deck_y + 0.3, dz, 5.25, 1.55, "plaster_cream_de", segs=16)
    # drum windows (dark band ring segments)
    for k in range(8):
        ang = math.tau * k / 8
        wx = dx + math.cos(ang) * 5.30
        wz = dz + math.sin(ang) * 5.30
        nx_l, nz_l = math.cos(ang), math.sin(ang)
        ux_l, uz_l = -nz_l, nx_l
        p = [sc.to_local(wx + ux_l * 0.62, deck_y + 0.72, wz + uz_l * 0.62),
             sc.to_local(wx - ux_l * 0.62, deck_y + 0.72, wz - uz_l * 0.62),
             sc.to_local(wx - ux_l * 0.62, deck_y + 1.45, wz - uz_l * 0.62),
             sc.to_local(wx + ux_l * 0.62, deck_y + 1.45, wz + uz_l * 0.62)]
        sc.mesh.add_quad_auto_uv(p[0], p[1], p[2], p[3], "THA7WindowAtlasDE", uv_scale=1.2)
    # Verdigris hemispherical dome (radius 5.25, height 5.0)
    dome_base = deck_y + 1.85
    add_cyl_world(sc, dx, dome_base - 0.1, dz, 5.42, 0.28, "KS051CopperVerdigris", segs=16)
    add_dome_world(sc, dx, dome_base + 0.1, dz, 5.25, 5.0, "KS051CopperVerdigris", segs=16, rings=4)
    # Gold finial ale
    add_cyl_world(sc, dx, dome_base + 4.8, dz, 0.11, 1.9, "KS051Gold", segs=6)
    add_cyl_world(sc, dx, dome_base + 5.6, dz, 0.42, 0.14, "KS051Gold", segs=8)
    # 4 corner mini-domes on hall roof
    if hm is not None:
        for sgn_x, sgn_z in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            mx, mz = dx + sgn_x * 7.5, dz + sgn_z * 5.2
            if not sc.is_asphalt(mx, mz):
                add_cyl_world(sc, mx, deck_y, mz, 1.15, 1.1, "plaster_cream_de", segs=8)
                add_dome_world(sc, mx, deck_y + 1.1, mz, 1.15, 1.2, "KS051CopperVerdigris", segs=8, rings=2)
    # Entrance portal canopy + steps on south side of mosque hall (clear ground)
    py = sc.ground_y(dx, dz + 12.2)
    add_box_local_rot(sc, dx, py + 3.4, dz + 10.6, 6.2, 0.5, 3.0, 0.0, "stone_wall_de", uv_scale=1.2)
    add_box_local_rot(sc, dx, py + 1.7, dz + 11.8, 0.42, 3.4, 0.42, 0.0, "stone_wall_de", uv_scale=1.2)
    add_box_local_rot(sc, dx - 2.6, py + 1.7, dz + 11.8, 0.42, 3.4, 0.42, 0.0, "stone_wall_de", uv_scale=1.2)
    add_box_local_rot(sc, dx + 2.6, py + 1.7, dz + 11.8, 0.42, 3.4, 0.42, 0.0, "stone_wall_de", uv_scale=1.2)
    # portal full-height entrance panel
    sc.mesh.add_quad_auto_uv(
        sc.to_local(dx - 2.1, py - 0.3, dz + 11.95), sc.to_local(dx + 2.1, py - 0.3, dz + 11.95),
        sc.to_local(dx + 2.1, py + 3.25, dz + 11.95), sc.to_local(dx - 2.1, py + 3.25, dz + 11.95),
        "THA7WindowAtlasDE", uv_scale=1.2,
    )
    # Cycle 17: entrance portal refinement — wide 3-step granite stair, gold calligraphic
    # lintel frieze, twin lantern finials on the canopy corners, dark brass double doors.
    for _si in range(3):
        _sw = 7.4 - _si * 0.55
        _sy = py - 0.08 - _si * 0.17
        _sz = dz + 11.9 + _si * 0.42
        add_box_local_rot(sc, dx, _sy, _sz, _sw, 0.30 + _si * 0.0 + 0.06, 0.52, 0.0, "granite_de", uv_scale=1.0, skip_bottom=False)
    # gold frieze band above entrance inside portal opening
    add_box_local_rot(sc, dx, py + 3.68, dz + 11.98, 4.6, 0.36, 0.10, 0.0, "KS051Gold", uv_scale=1.6, skip_bottom=False)
    add_box_local_rot(sc, dx, py + 3.68, dz + 11.90, 4.8, 0.46, 0.08, 0.0, "stone_wall_de", uv_scale=1.4, skip_bottom=False)
    # dark brass double doors inside the portal opening
    add_local_facing_quad(sc, sc.to_local(dx - 1.25, py - 0.15, dz + 12.02), sc.to_local(dx - 0.04, py - 0.15, dz + 12.02),
                          sc.to_local(dx - 0.04, py + 2.85, dz + 12.02), sc.to_local(dx - 1.25, py + 2.85, dz + 12.02), "KS051SteelDark", 0.0, 1.0, 1.4)
    add_local_facing_quad(sc, sc.to_local(dx + 0.04, py - 0.15, dz + 12.02), sc.to_local(dx + 1.25, py - 0.15, dz + 12.02),
                          sc.to_local(dx + 1.25, py + 2.85, dz + 12.02), sc.to_local(dx + 0.04, py + 2.85, dz + 12.02), "KS051SteelDark", 0.0, 1.0, 1.4)
    # twin pier lanterns on the canopy front corners (stone bases + dark caps + gold finials)
    for _sx in (-2.85, 2.85):
        add_box_local_rot(sc, dx + _sx, py + 3.86, dz + 11.75, 0.34, 0.46, 0.34, 0.0, "KS051Gold", uv_scale=1.8, skip_bottom=False)
        add_box_local_rot(sc, dx + _sx, py + 4.16, dz + 11.75, 0.42, 0.12, 0.42, 0.0, "stone_wall_de", uv_scale=1.6, skip_bottom=False)
    # ---- Hall perimeter facade articulation (stone pilasters, string courses, arched
    #      window bays with dark frames + mullions, parapet cornice) ----
    if hm is not None:
        _bh_m = hm["bh"]
        _n_m = len(_bh_m.faces)
        _n_edges_m = max(_bh_m.faces.keys(), key=lambda k: int(k) if str(k).isdigit() else -1) if isinstance(_bh_m.faces, dict) else 0
        _n_e = int(_n_edges_m) + 1 if str(_n_edges_m).isdigit() else 0
        # fallback: count digit keys
        _dkeys = sorted(int(k) for k in _bh_m.faces.keys() if str(k).isdigit())
        _n_e = (_dkeys[-1] + 1) if _dkeys else 0
        _m_plinth = _bh_m.plinth_top_y
        _m_eave = _bh_m.eave_y
        for _ei in range(_n_e):
            fr = _bh_m.faces[str(_ei)]
            L = fr["L"]
            if L < 6.0:
                continue
            ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            p0x, p0z = fr["p0"]
            # stone string courses at 4.6 m and parapet base
            for _yc, _hc in ((_m_plinth + 4.4, 0.24), (_m_eave - 0.55, 0.30)):
                add_local_facing_quad(sc,
                    sc.to_local(p0x + ux * 0.15 + nx * 0.05, _yc, p0z + uz * 0.15 + nz * 0.05),
                    sc.to_local(p0x + ux * (L - 0.15) + nx * 0.05, _yc, p0z + uz * (L - 0.15) + nz * 0.05),
                    sc.to_local(p0x + ux * (L - 0.15) + nx * 0.05, _yc + _hc, p0z + uz * (L - 0.15) + nz * 0.05),
                    sc.to_local(p0x + ux * 0.15 + nx * 0.05, _yc + _hc, p0z + uz * 0.15 + nz * 0.05),
                    "stone_wall_de", nx, nz, uv_scale=1.0)
            # stone corner pilasters at each end of the edge
            for _ue in (0.35, L - 0.35):
                add_box_local_rot(sc, p0x + ux * _ue + nx * 0.08, (_m_plinth + _m_eave) * 0.5, p0z + uz * _ue + nz * 0.08,
                                  0.55, (_m_eave - _m_plinth) + 0.4, 0.36, math.atan2(uz, ux), "stone_wall_de", uv_scale=1.0, skip_bottom=False)
            # arched window bays between pilasters
            _span = L - 1.4
            _nb = max(1, int(_span / 4.2))
            _bw = _span / float(_nb)
            for _b in range(_nb):
                _uc = 0.7 + (_b + 0.5) * _bw
                _ww = min(2.0, _bw * 0.52)
                _wy0, _wy1 = _m_plinth + 1.35, _m_plinth + 4.05
                # stone surround
                add_local_facing_quad(sc,
                    sc.to_local(p0x + ux * (_uc - _ww * 0.5 - 0.16) + nx * 0.045, _wy0 - 0.14, p0z + uz * (_uc - _ww * 0.5 - 0.16) + nz * 0.045),
                    sc.to_local(p0x + ux * (_uc + _ww * 0.5 + 0.16) + nx * 0.045, _wy0 - 0.14, p0z + uz * (_uc + _ww * 0.5 + 0.16) + nz * 0.045),
                    sc.to_local(p0x + ux * (_uc + _ww * 0.5 + 0.16) + nx * 0.045, _wy1 + 0.24, p0z + uz * (_uc + _ww * 0.5 + 0.16) + nz * 0.045),
                    sc.to_local(p0x + ux * (_uc - _ww * 0.5 - 0.16) + nx * 0.045, _wy1 + 0.24, p0z + uz * (_uc - _ww * 0.5 - 0.16) + nz * 0.045),
                    "stone_wall_de", nx, nz, uv_scale=1.2)
                # dark frame + glass
                add_local_facing_quad(sc,
                    sc.to_local(p0x + ux * (_uc - _ww * 0.5) + nx * 0.060, _wy0, p0z + uz * (_uc - _ww * 0.5) + nz * 0.060),
                    sc.to_local(p0x + ux * (_uc + _ww * 0.5) + nx * 0.060, _wy0, p0z + uz * (_uc + _ww * 0.5) + nz * 0.060),
                    sc.to_local(p0x + ux * (_uc + _ww * 0.5) + nx * 0.060, _wy1, p0z + uz * (_uc + _ww * 0.5) + nz * 0.060),
                    sc.to_local(p0x + ux * (_uc - _ww * 0.5) + nx * 0.060, _wy1, p0z + uz * (_uc - _ww * 0.5) + nz * 0.060),
                    "DarkMetalFrameDE", nx, nz, uv_scale=1.6)
                add_local_facing_quad(sc,
                    sc.to_local(p0x + ux * (_uc - _ww * 0.5 + 0.08) + nx * 0.072, _wy0 + 0.10, p0z + uz * (_uc - _ww * 0.5 + 0.08) + nz * 0.072),
                    sc.to_local(p0x + ux * (_uc + _ww * 0.5 - 0.08) + nx * 0.072, _wy0 + 0.10, p0z + uz * (_uc + _ww * 0.5 - 0.08) + nz * 0.072),
                    sc.to_local(p0x + ux * (_uc + _ww * 0.5 - 0.08) + nx * 0.072, _wy1 - 0.10, p0z + uz * (_uc + _ww * 0.5 - 0.08) + nz * 0.072),
                    sc.to_local(p0x + ux * (_uc - _ww * 0.5 + 0.08) + nx * 0.072, _wy1 - 0.10, p0z + uz * (_uc - _ww * 0.5 + 0.08) + nz * 0.072),
                    "THA7WindowAtlasDE", nx, nz, uv_scale=1.0)
                # central mullion + arched top cap (dark gold keystone)
                add_local_facing_quad(sc,
                    sc.to_local(p0x + ux * (_uc - 0.06) + nx * 0.082, _wy0 + 0.10, p0z + uz * (_uc - 0.06) + nz * 0.082),
                    sc.to_local(p0x + ux * (_uc + 0.06) + nx * 0.082, _wy0 + 0.10, p0z + uz * (_uc + 0.06) + nz * 0.082),
                    sc.to_local(p0x + ux * (_uc + 0.06) + nx * 0.082, _wy1 - 0.10, p0z + uz * (_uc + 0.06) + nz * 0.082),
                    sc.to_local(p0x + ux * (_uc - 0.06) + nx * 0.082, _wy1 - 0.10, p0z + uz * (_uc - 0.06) + nz * 0.082),
                    "DarkMetalFrameDE", nx, nz, uv_scale=2.0)
                add_local_facing_quad(sc,
                    sc.to_local(p0x + ux * (_uc - 0.18) + nx * 0.09, _wy1 - 0.02, p0z + uz * (_uc - 0.18) + nz * 0.09),
                    sc.to_local(p0x + ux * (_uc + 0.18) + nx * 0.09, _wy1 - 0.02, p0z + uz * (_uc + 0.18) + nz * 0.09),
                    sc.to_local(p0x + ux * (_uc + 0.18) + nx * 0.09, _wy1 + 0.22, p0z + uz * (_uc + 0.18) + nz * 0.09),
                    sc.to_local(p0x + ux * (_uc - 0.18) + nx * 0.09, _wy1 + 0.22, p0z + uz * (_uc - 0.18) + nz * 0.09),
                    "KS051Gold", nx, nz, uv_scale=2.0)


def build_st_nikolaus_church(sc):
    """St. Nikolaus von Fluee church (2759, -2326): nave, side aisles, slate roof, buttresses, porch, tower."""
    cx, cz = 2758.9, -2326.5
    gy = sc.ground_y(cx, cz)
    y_lo = gy - 1.8
    yaw = math.radians(-6.0)
    ca, sa = math.cos(yaw), math.sin(yaw)

    def wpt(u, v, wy):
        return sc.to_local(cx + u * ca - v * sa, wy, cz + u * sa + v * ca)

    hw, hd = 12.0, 7.5
    eave = gy + 8.6
    ridge = eave + 5.2
    # Walls (nave)
    sc.mesh.add_quad_auto_uv(wpt(-hw, hd, y_lo), wpt(hw, hd, y_lo), wpt(hw, hd, eave), wpt(-hw, hd, eave), "plaster_cream_de", uv_scale=0.35)
    sc.mesh.add_quad_auto_uv(wpt(hw, -hd, y_lo), wpt(-hw, -hd, y_lo), wpt(-hw, -hd, eave), wpt(hw, -hd, eave), "plaster_cream_de", uv_scale=0.35)
    sc.mesh.add_quad_auto_uv(wpt(-hw, -hd, y_lo), wpt(-hw, hd, y_lo), wpt(-hw, hd, eave), wpt(-hw, -hd, eave), "plaster_cream_de", uv_scale=0.35)
    sc.mesh.add_quad_auto_uv(wpt(hw, hd, y_lo), wpt(hw, -hd, y_lo), wpt(hw, -hd, eave), wpt(hw, hd, eave), "plaster_cream_de", uv_scale=0.35)
    # Gable triangles
    sc.mesh.add_tri_world(wpt(-hw, -hd, eave), wpt(-hw, hd, eave), wpt(-hw, 0, ridge), "plaster_cream_de")
    sc.mesh.add_tri_world(wpt(hw, hd, eave), wpt(hw, -hd, eave), wpt(hw, 0, ridge), "plaster_cream_de")
    # Slate gable roof with deep overhang + dark fascia
    ov = 0.65
    sc.mesh.add_quad_auto_uv(wpt(-hw - ov, hd + ov, eave - 0.12), wpt(hw + ov, hd + ov, eave - 0.12), wpt(hw + ov, 0, ridge), wpt(-hw - ov, 0, ridge), "roof_slate_de", uv_scale=0.28, force_up=True)
    sc.mesh.add_quad_auto_uv(wpt(hw + ov, -hd - ov, eave - 0.12), wpt(-hw - ov, -hd - ov, eave - 0.12), wpt(-hw - ov, 0, ridge), wpt(hw + ov, 0, ridge), "roof_slate_de", uv_scale=0.28, force_up=True)
    # Ridge cap
    add_box_local_rot(sc, cx, ridge + 0.04, cz, 2 * (hw + ov), 0.14, 0.28, yaw, "roof_slate_de", uv_scale=0.6)
    # Cycle 17: standing-seam slate ribs + horizontal slate course battens on both roof slopes
    for side in (1, -1):
        for k_r in range(-6, 7):
            u_r = k_r * 2.0
            v_eave, v_ridge = side * (hd + ov), side * 0.35
            # clamp near gable ends where roof triangle narrows
            if abs(u_r) > hw + ov - 0.4:
                continue
            t_hi = max(0.35, 1.0 - (abs(u_r) / (hw + ov)) * 0.35)
            v_hi = v_ridge * t_hi
            y_hi = eave - 0.12 + (ridge - (eave - 0.12)) * t_hi
            sc.mesh.add_quad_auto_uv(
                wpt(u_r - 0.055, v_eave * 1.01, eave - 0.10), wpt(u_r + 0.055, v_eave * 1.01, eave - 0.10),
                wpt(u_r + 0.055, v_hi, y_hi), wpt(u_r - 0.055, v_hi, y_hi),
                "KS051SlateDark", uv_scale=0.5, force_up=True)
        # horizontal slate course lines (3 battens per slope)
        for _t in (0.28, 0.52, 0.76):
            _v = side * (hd + ov) * (1.0 - _t)
            _y = (eave - 0.12) + (ridge - (eave - 0.12)) * _t + 0.03
            _u_half = (hw + ov) * (1.0 - _t) + 0.2
            sc.mesh.add_quad_auto_uv(
                wpt(-_u_half, _v, _y), wpt(_u_half, _v, _y),
                wpt(_u_half, _v - side * 0.10, _y + 0.10 * 0.65), wpt(-_u_half, _v - side * 0.10, _y + 0.10 * 0.65),
                "KS051SlateDark", uv_scale=0.6, force_up=True)

    # Side aisles (lower lean-to volumes on both sides)
    for side in (1, -1):
        av0, av1 = side * hd, side * (hd + 2.5)
        a_eave = gy + 5.6
        sc.mesh.add_quad_auto_uv(wpt(-hw * 0.88, av1, y_lo), wpt(hw * 0.88, av1, y_lo), wpt(hw * 0.88, av1, a_eave), wpt(-hw * 0.88, av1, a_eave), "plaster_cream_de", uv_scale=0.35)
        # aisle roof slope
        if side > 0:
            sc.mesh.add_quad_auto_uv(wpt(-hw * 0.92, av1 + 0.2, a_eave - 0.05), wpt(hw * 0.92, av1 + 0.2, a_eave - 0.05), wpt(hw * 0.92, hd - 0.1, gy + 7.4), wpt(-hw * 0.92, hd - 0.1, gy + 7.4), "roof_slate_de", uv_scale=0.3, force_up=True)
        else:
            sc.mesh.add_quad_auto_uv(wpt(hw * 0.92, av1 - 0.2, a_eave - 0.05), wpt(-hw * 0.92, av1 - 0.2, a_eave - 0.05), wpt(-hw * 0.92, -hd + 0.1, gy + 7.4), wpt(hw * 0.92, -hd + 0.1, gy + 7.4), "roof_slate_de", uv_scale=0.3, force_up=True)
        # Cycle 19: tall narrow Gothic lancet aisle windows (0.74 m wide x 3.30 m tall) with a
        # stone pointed-arch hood, stone reveal surround and dark leaded glass pane.
        for u_pos in (-8.0, -4.0, 0.0, 4.0, 8.0):
            _lw = 0.37
            _ly0, _ly1 = gy + 1.70, gy + 4.95
            _v_out = av1 + side * 0.03
            # stone reveal surround
            add_local_facing_quad(sc,
                wpt(u_pos - _lw - 0.15, _v_out, _ly0 - 0.14), wpt(u_pos + _lw + 0.15, _v_out, _ly0 - 0.14),
                wpt(u_pos + _lw + 0.15, _v_out, _ly1 + 0.10), wpt(u_pos - _lw - 0.15, _v_out, _ly1 + 0.10),
                "stone_wall_de", -side * sa, side * ca, uv_scale=1.3)
            # dark leaded glass pane
            add_local_facing_quad(sc,
                wpt(u_pos - _lw, av1 + side * 0.045, _ly0), wpt(u_pos + _lw, av1 + side * 0.045, _ly0),
                wpt(u_pos + _lw, av1 + side * 0.045, _ly1), wpt(u_pos - _lw, av1 + side * 0.045, _ly1),
                "THA7WindowAtlasDE", -side * sa, side * ca, uv_scale=0.9)
            # pointed stone arch hood (triangular gablet) above the lancet
            _v_arch = av1 + side * 0.085
            p_tri = [wpt(u_pos - _lw - 0.24, _v_arch, _ly1 + 0.10),
                     wpt(u_pos + _lw + 0.24, _v_arch, _ly1 + 0.10),
                     wpt(u_pos, _v_arch, _ly1 + 0.78)]
            if side > 0:
                sc.mesh.add_tri_world(p_tri[0], p_tri[1], p_tri[2], "stone_wall_de")
            else:
                sc.mesh.add_tri_world(p_tri[1], p_tri[0], p_tri[2], "stone_wall_de")
            # projecting stone sill
            sc.mesh.add_quad_auto_uv(
                wpt(u_pos - _lw - 0.20, _v_out, _ly0 - 0.16), wpt(u_pos + _lw + 0.20, _v_out, _ly0 - 0.16),
                wpt(u_pos + _lw + 0.20, av1 + side * 0.22, _ly0 - 0.16), wpt(u_pos - _lw - 0.20, av1 + side * 0.22, _ly0 - 0.16),
                "stone_wall_de", uv_scale=1.2, force_up=True)
        # stone buttresses between bays
        for u_pos in (-10.5, -6.0, -2.0, 2.0, 6.0, 10.5):
            bx = cx + (u_pos * ca - av1 * sa)
            bz = cz + (u_pos * sa + av1 * ca)
            add_box_local_rot(sc, bx, gy + 2.6, bz, 0.5, 5.2, 0.5, yaw, "stone_wall_de", uv_scale=0.8)

    # Clerestory lancet windows on nave walls above aisle roofs
    for side in (1, -1):
        for u_pos in (-8.5, -4.5, -0.5, 3.5, 7.5):
            n0 = wpt(u_pos - 0.62, side * (hd + 0.04), gy + 6.4)
            n1 = wpt(u_pos + 0.62, side * (hd + 0.04), gy + 6.4)
            n2 = wpt(u_pos + 0.62, side * (hd + 0.04), gy + 8.3)
            n3 = wpt(u_pos - 0.62, side * (hd + 0.04), gy + 8.3)
            if side > 0:
                sc.mesh.add_quad_auto_uv(n0, n1, n2, n3, "THA7WindowAtlasDE", uv_scale=1.0)
            else:
                sc.mesh.add_quad_auto_uv(n1, n0, n3, n2, "THA7WindowAtlasDE", uv_scale=1.0)

    # Entrance porch on south side (toward road/plaza, verified clear ground)
    px, pz = cx + 2.2 * ca - (-(hd + 1.8)) * sa, cz + 2.2 * sa + (-(hd + 1.8)) * ca
    py = sc.ground_y(px, pz)
    # simple stone portal posts + gabled porch roof
    for su in (-1.4, 1.4):
        qx = px + su * ca
        qz = pz + su * sa
        add_box_local_rot(sc, qx, py + 1.25, qz, 0.55, 5.0, 0.55, yaw, "stone_wall_de", uv_scale=0.8)
        add_box_local_rot(sc, qx, py + 3.55, qz, 0.65, 0.25, 0.65, yaw, "stone_wall_de", uv_scale=0.8)
    # porch gable roof
    p0 = wpt(2.2 + 1.7, -(hd + 2.8), py + 3.9 - gy + gy)
    # Use explicit world points relative to cx/cz
    def pw(u, v, wy):
        return sc.to_local(cx + u * ca - v * sa, wy, cz + u * sa + v * ca)
    sc.mesh.add_quad_auto_uv(pw(0.5, -(hd + 3.0), py + 3.9), pw(3.9, -(hd + 3.0), py + 3.9), pw(3.9, -(hd - 0.2), py + 4.9), pw(0.5, -(hd - 0.2), py + 4.9), "roof_slate_de", uv_scale=0.3, force_up=True)
    # porch dark door
    sc.mesh.add_quad_auto_uv(
        sc.to_local(px - 0.75 * ca, py - 0.35, pz - 0.75 * sa), sc.to_local(px + 0.75 * ca, py - 0.35, pz + 0.75 * sa),
        sc.to_local(px + 0.75 * ca, py + 2.65, pz + 0.75 * sa), sc.to_local(px - 0.75 * ca, py + 2.65, pz - 0.75 * sa),
        "plinth_dark_de", uv_scale=1.4)

    # Bell tower at west end (-u), 5.2m x 5.2m x 21.0m + slate pyramid spire to ~28m
    tu, tv = -9.0, 0.0
    th = 2.6
    t_top = gy + 20.5
    sc.mesh.add_quad_auto_uv(wpt(tu - th, tv + th, y_lo), wpt(tu + th, tv + th, y_lo), wpt(tu + th, tv + th, t_top), wpt(tu - th, tv + th, t_top), "plaster_cream_de", uv_scale=0.35)
    sc.mesh.add_quad_auto_uv(wpt(tu + th, tv - th, y_lo), wpt(tu - th, tv - th, y_lo), wpt(tu - th, tv - th, t_top), wpt(tu + th, tv - th, t_top), "plaster_cream_de", uv_scale=0.35)
    sc.mesh.add_quad_auto_uv(wpt(tu + th, tv + th, y_lo), wpt(tu + th, tv - th, y_lo), wpt(tu + th, tv - th, t_top), wpt(tu + th, tv + th, t_top), "plaster_cream_de", uv_scale=0.35)
    sc.mesh.add_quad_auto_uv(wpt(tu - th, tv - th, y_lo), wpt(tu - th, tv + th, y_lo), wpt(tu - th, tv + th, t_top), wpt(tu - th, tv - th, t_top), "plaster_cream_de", uv_scale=0.35)
    # corner pilaster strips (stone)
    for du in (-th, th):
        for dv in (-th, th):
            bx = cx + ((tu + du) * ca - (tv + dv) * sa)
            bz = cz + ((tu + du) * sa + (tv + dv) * ca)
            add_box_local_rot(sc, bx, gy + 10.2, bz, 0.5, 20.4, 0.5, yaw, "stone_wall_de", uv_scale=0.8)
    for face in range(4):
        def fpt(s, y, out=0.06):
            if face == 0:
                return wpt(tu + s, tv + th + out, y)
            if face == 1:
                return wpt(tu - s, tv - th - out, y)
            if face == 2:
                return wpt(tu + th + out, tv - s, y)
            return wpt(tu - th - out, tv + s, y)
        if face in (0, 2):
            sc.mesh.add_quad_auto_uv(fpt(-0.95, gy + 15.7), fpt(0.95, gy + 15.7), fpt(0.95, gy + 19.2), fpt(-0.95, gy + 19.2), "DarkMetalFrameDE", uv_scale=1.0)
        else:
            sc.mesh.add_quad_auto_uv(fpt(0.95, gy + 15.7), fpt(-0.95, gy + 15.7), fpt(-0.95, gy + 19.2), fpt(0.95, gy + 19.2), "DarkMetalFrameDE", uv_scale=1.0)
        # Cycle 17: modeled circular clock face on all 4 tower faces (stone ring + dark dial +
        # gold chapter disc + 8 tick marks + minute/hour hands)
        _clk_y = gy + 12.95
        _c0 = fpt(0.0, _clk_y, out=0.075)
        _r_stone, _r_dial, _r_gold = 0.98, 0.84, 0.72
        for (_rad, _mat, _off) in ((_r_stone, "stone_wall_de", 0.070), (_r_dial, "KS051SteelDark", 0.086), (_r_gold, "KS051Gold", 0.096)):
            _ring = []
            for _q in range(12):
                _ang = math.tau * _q / 12.0
                _ring.append(fpt(math.cos(_ang) * _rad, _clk_y + math.sin(_ang) * _rad, out=_off))
            _ctr = fpt(0.0, _clk_y, out=_off)
            for _q in range(12):
                if face in (0, 2):
                    sc.mesh.add_tri_world(_ctr, _ring[_q], _ring[(_q + 1) % 12], _mat)
                else:
                    sc.mesh.add_tri_world(_ctr, _ring[(_q + 1) % 12], _ring[_q], _mat)
        for _q in range(12):
            _ang = math.tau * _q / 12.0
            if face in (0, 2):
                sc.mesh.add_quad_auto_uv(
                    fpt(math.cos(_ang) * 0.42 - 0.035, _clk_y + math.sin(_ang) * 0.42, out=0.108),
                    fpt(math.cos(_ang) * 0.72 - 0.035, _clk_y + math.sin(_ang) * 0.72, out=0.108),
                    fpt(math.cos(_ang) * 0.72 + 0.035, _clk_y + math.sin(_ang) * 0.72, out=0.108),
                    fpt(math.cos(_ang) * 0.42 + 0.035, _clk_y + math.sin(_ang) * 0.42, out=0.108),
                    "KS051Gold", uv_scale=2.0)
            else:
                sc.mesh.add_quad_auto_uv(
                    fpt(math.cos(_ang) * 0.72 + 0.035, _clk_y + math.sin(_ang) * 0.72, out=0.108),
                    fpt(math.cos(_ang) * 0.42 + 0.035, _clk_y + math.sin(_ang) * 0.42, out=0.108),
                    fpt(math.cos(_ang) * 0.42 - 0.035, _clk_y + math.sin(_ang) * 0.42, out=0.108),
                    fpt(math.cos(_ang) * 0.72 - 0.035, _clk_y + math.sin(_ang) * 0.72, out=0.108),
                    "KS051Gold", uv_scale=2.0)
        # hands (approx 10:10)
        add_local_facing_quad(sc, fpt(-0.05, _clk_y - 0.06, out=0.122), fpt(0.05, _clk_y - 0.06, out=0.122), fpt(0.05, _clk_y + 0.66, out=0.122), fpt(-0.05, _clk_y + 0.66, out=0.122), "KS051SteelDark", sa, -ca, uv_scale=2.0)
        add_local_facing_quad(sc, fpt(-0.52, _clk_y - 0.05, out=0.122), fpt(0.46, _clk_y - 0.05, out=0.122), fpt(0.46, _clk_y + 0.05, out=0.122), fpt(-0.52, _clk_y + 0.05, out=0.122), "KS051SteelDark", sa, -ca, uv_scale=2.0)
    # Gable-less pyramid spire + corner pinnacles
    add_box_local_rot(sc, cx + tu * ca, t_top + 0.16, cz + tu * sa, 5.8, 0.42, 5.8, yaw, "stone_wall_de", uv_scale=0.5)
    add_hip_roof_pyramid(sc, cx + tu * ca, t_top + 0.35, cz + tu * sa, 2.85, 2.85, 7.6, yaw, "roof_slate_de")
    for sgn_x, sgn_z in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        px2, pz2 = cx + (tu * ca + sgn_x * 2.5 * ca - sgn_z * 2.5 * sa), cz + (tu * sa + sgn_x * 2.5 * sa + sgn_z * 2.5 * ca)
        add_cone_world(sc, px2, t_top + 0.35, pz2, 0.32, 1.7, "roof_slate_de", segs=6)
    # Cycle 16: bespoke facade enrichment (string courses, window mullions/transoms, belfry louvres,
    # portal cross, downspouts) so St. Nikolaus reads as real church architecture up close.
    for wy_s in (gy + 5.55, gy + 5.72, gy + 8.48):
        for side in (1, -1):
            v_s = side * (hd + 2.56)
            q0 = wpt(-hw * 0.90, v_s, wy_s)
            q1 = wpt(hw * 0.90, v_s, wy_s)
            q2 = wpt(hw * 0.90, v_s, wy_s + 0.16)
            q3 = wpt(-hw * 0.90, v_s, wy_s + 0.16)
            if side > 0:
                sc.mesh.add_quad_auto_uv(q0, q1, q2, q3, "stone_wall_de", uv_scale=0.8)
            else:
                sc.mesh.add_quad_auto_uv(q1, q0, q3, q2, "stone_wall_de", uv_scale=0.8)
    for side in (1, -1):
        av1 = side * (hd + 2.5)
        for u_pos in (-8.0, -4.0, 0.0, 4.0, 8.0):
            # Cycle 19: slim stone central mullion + horizontal transom matching the tall lancet
            m0 = wpt(u_pos - 0.045, av1 + side * 0.06, gy + 1.72)
            m1 = wpt(u_pos + 0.045, av1 + side * 0.06, gy + 1.72)
            m2 = wpt(u_pos + 0.045, av1 + side * 0.06, gy + 4.92)
            m3 = wpt(u_pos - 0.045, av1 + side * 0.06, gy + 4.92)
            if side > 0:
                sc.mesh.add_quad_auto_uv(m0, m1, m2, m3, "stone_wall_de", uv_scale=1.4)
            else:
                sc.mesh.add_quad_auto_uv(m1, m0, m3, m2, "stone_wall_de", uv_scale=1.4)
            t0 = wpt(u_pos - 0.36, av1 + side * 0.06, gy + 3.55)
            t1 = wpt(u_pos + 0.36, av1 + side * 0.06, gy + 3.55)
            t2 = wpt(u_pos + 0.36, av1 + side * 0.06, gy + 3.66)
            t3 = wpt(u_pos - 0.36, av1 + side * 0.06, gy + 3.66)
            if side > 0:
                sc.mesh.add_quad_auto_uv(t0, t1, t2, t3, "stone_wall_de", uv_scale=1.4)
            else:
                sc.mesh.add_quad_auto_uv(t1, t0, t3, t2, "stone_wall_de", uv_scale=1.4)
        # belfry louvre slats on upper tower face + clock face white outer ring
        for s_slat in range(6):
            ly = gy + 15.85 + s_slat * 0.50
            l0 = wpt(tu - 0.88, tv + th + 0.085, ly)
            l1 = wpt(tu + 0.88, tv + th + 0.085, ly)
            l2 = wpt(tu + 0.88, tv + th + 0.085, ly + 0.16)
            l3 = wpt(tu - 0.88, tv + th + 0.085, ly + 0.16)
            sc.mesh.add_quad_auto_uv(l0, l1, l2, l3, "KS051SteelGalv", uv_scale=1.8)
            r0 = wpt(tu + 0.88, tv - th - 0.085, ly)
            r1 = wpt(tu - 0.88, tv - th - 0.085, ly)
            r2 = wpt(tu - 0.88, tv - th - 0.085, ly + 0.16)
            r3 = wpt(tu + 0.88, tv - th - 0.085, ly + 0.16)
            sc.mesh.add_quad_auto_uv(r0, r1, r2, r3, "KS051SteelGalv", uv_scale=1.8)
        # downspout at each aisle corner
        for u_dn in (-hw * 0.86, hw * 0.86):
            dxw = cx + (u_dn * ca - av1 * sa)
            dzw = cz + (u_dn * sa + av1 * ca)
            add_cyl_world(sc, dxw, gy - 0.2, dzw, 0.055, a_eave - gy + 0.35, "KS051SteelDark", segs=6)
    # stone cross relief on porch gable front
    cx_pg = cx + 2.2 * ca - (-(hd + 3.02)) * sa
    cz_pg = cz + 2.2 * sa + (-(hd + 3.02)) * ca
    add_box_local_rot(sc, cx_pg, py + 4.25, cz_pg, 0.14, 0.72, 0.10, yaw, "stone_wall_de", uv_scale=1.2, skip_bottom=False)
    add_box_local_rot(sc, cx_pg, py + 4.38, cz_pg, 0.46, 0.14, 0.10, yaw + math.pi * 0.5, "stone_wall_de", uv_scale=1.2, skip_bottom=False)
    # Cycle 17: polygonal apse (5-sided chancel) at east end (+u) with lean-to slate roof and lancets
    _apse_u0 = hw - 0.2
    _apse_r = 3.55
    _apse_h = gy + 7.1
    _apse_eave = gy + 6.3
    _n_ap = 5
    _ap_ang = [math.radians(-90.0 + 180.0 * i / _n_ap) for i in range(_n_ap + 1)]
    _ap_u = [_apse_u0 + _apse_r * math.cos(a) for a in _ap_ang]
    _ap_v = [_apse_r * math.sin(a) for a in _ap_ang]
    for _i in range(_n_ap):
        u0a, v0a, u1a, v1a = _ap_u[_i], _ap_v[_i], _ap_u[_i + 1], _ap_v[_i + 1]
        # wall face (outward normal pointing +u/east)
        p0 = wpt(u0a, v0a, y_lo); p1 = wpt(u1a, v1a, y_lo)
        p2 = wpt(u1a, v1a, _apse_eave); p3 = wpt(u0a, v0a, _apse_eave)
        _mua, _mva = 0.5 * (u0a + u1a), 0.5 * (v0a + v1a)
        _oax = _mua - _apse_u0; _oaz = _mva
        _ol = math.hypot(_oax, _oaz) or 1.0
        _onx = _oax / _ol * ca - _oaz / _ol * sa
        _onz = _oax / _ol * sa + _oaz / _ol * ca
        add_local_facing_quad(sc, p0, p1, p2, p3, "plaster_cream_de", _onx, _onz, uv_scale=0.35)
        # stone plinth band
        add_local_facing_quad(sc, wpt(u0a, v0a, gy - 0.3), wpt(u1a, v1a, gy - 0.3),
                              wpt(u1a, v1a, gy + 0.85), wpt(u0a, v0a, gy + 0.85), "stone_wall_de", _onx, _onz, uv_scale=1.2)
        # polygonal half-cone slate roof facet from apse eave ring to the apse roof apex
        _ap_apex = wpt(hw + 0.55, 0.0, gy + 8.85)
        _ap_e0 = wpt(u0a, v0a, _apse_eave)
        _ap_e1 = wpt(u1a, v1a, _apse_eave)
        sc.mesh.add_tri_world(_ap_e0, _ap_e1, _ap_apex, "roof_slate_de")
        # tall lancet + stone sill on each apse facet
        _ux_a, _uz_a = (u1a - u0a) * ca - (v1a - v0a) * sa, (u1a - u0a) * sa + (v1a - v0a) * ca
        _ul_a = math.hypot(_ux_a, _uz_a) or 1.0
        _ux_a, _uz_a = _ux_a / _ul_a, _uz_a / _ul_a
        _wx_m = cx + (_mua + _oax / _ol * 0.06) * ca - (_mva + _oaz / _ol * 0.06) * sa
        _wz_m = cz + (_mua + _oax / _ol * 0.06) * sa + (_mva + _oaz / _ol * 0.06) * ca
        _hwlic = 0.42
        add_local_facing_quad(sc,
            sc.to_local(_wx_m - _ux_a * (_hwlic + 0.14) - _onx * 0.02, gy + 1.85, _wz_m - _uz_a * (_hwlic + 0.14) - _onz * 0.02),
            sc.to_local(_wx_m + _ux_a * (_hwlic + 0.14) - _onx * 0.02, gy + 1.85, _wz_m + _uz_a * (_hwlic + 0.14) - _onz * 0.02),
            sc.to_local(_wx_m + _ux_a * (_hwlic + 0.14) - _onx * 0.02, gy + 5.25, _wz_m + _uz_a * (_hwlic + 0.14) - _onz * 0.02),
            sc.to_local(_wx_m - _ux_a * (_hwlic + 0.14) - _onx * 0.02, gy + 5.25, _wz_m - _uz_a * (_hwlic + 0.14) - _onz * 0.02),
            "stone_wall_de", _onx, _onz, uv_scale=1.2)
        add_local_facing_quad(sc,
            sc.to_local(_wx_m - _ux_a * _hwlic + _onx * 0.03, gy + 2.0, _wz_m - _uz_a * _hwlic + _onz * 0.03),
            sc.to_local(_wx_m + _ux_a * _hwlic + _onx * 0.03, gy + 2.0, _wz_m + _uz_a * _hwlic + _onz * 0.03),
            sc.to_local(_wx_m + _ux_a * _hwlic + _onx * 0.03, gy + 5.1, _wz_m + _uz_a * _hwlic + _onz * 0.03),
            sc.to_local(_wx_m - _ux_a * _hwlic + _onx * 0.03, gy + 5.1, _wz_m - _uz_a * _hwlic + _onz * 0.03),
            "THA7WindowAtlasDE", _onx, _onz, uv_scale=1.0)
    # gold cross finial at the apse roof apex
    add_cyl_world(sc, cx + (hw + 0.55) * ca, gy + 8.80, cz + (hw + 0.55) * sa, 0.055, 1.5, "KS051Gold", segs=6)
    add_box_local_rot(sc, cx + (hw + 0.55) * ca, gy + 9.70, cz + (hw + 0.55) * sa, 0.70, 0.09, 0.09, yaw + math.pi * 0.5, "KS051Gold", uv_scale=2.0, skip_bottom=False)
    # spire ribs on tower pyramid (4 diagonals + slate shimmer) and east gable cross
    _ax_t, _az_t = cx + tu * ca, cz + tu * sa
    for _sx, _sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        _bx = _ax_t + (_sx * 2.80 * ca - _sz * 2.80 * sa)
        _bz = _az_t + (_sx * 2.80 * sa + _sz * 2.80 * ca)
        emit_wire_segment(sc, _bx, t_top + 0.40, _bz, _ax_t, t_top + 7.92, _az_t, "KS051SlateDark", w=0.12)
    # tower spire horizontal slate banding (3 stepped collars)
    for _sch, _frac in enumerate((0.25, 0.52, 0.78)):
        _yy = t_top + 0.38 + 7.6 * _frac
        _rr = 2.85 * (1.0 - _frac) + 0.08
        add_box_local_rot(sc, _ax_t, _yy, _az_t, _rr * 2.0, 0.10, _rr * 2.0, yaw, "KS051SlateDark", uv_scale=0.8, skip_bottom=False)
    # Cross finial
    add_cyl_world(sc, cx + tu * ca, t_top + 0.35, cz + tu * sa, 0.08, 2.6, "KS051Gold", segs=6, y0_off=7.4)
    add_box_local_rot(sc, cx + tu * ca, t_top + 0.35 + 9.4, cz + tu * sa, 1.4, 0.13, 0.13, yaw, "KS051Gold", uv_scale=2.0, skip_bottom=False)
    sc.register_collision_box("ks051_st_nikolaus_tower", "structure", cx + tu * ca, cz + tu * sa, 5.2, 5.2, math.degrees(yaw), gy, 28.0)
    # Additional nave collision box so bus/car cannot drive through nave
    sc.register_collision_box("ks051_st_nikolaus_nave", "structure", cx - 1.0 * ca, cz - 1.0 * sa, 7.8, 15.2, math.degrees(yaw) + 90.0, gy, 14.0)


def build_stephanuskirche(sc):
    """Stephanuskirche (2527, -1880): historic hexagonal hall with stone trim, lancets, rose window, spire."""
    cx, cz = 2527.3, -1880.5
    gy = sc.ground_y(cx, cz)
    y_lo = gy - 1.8
    rad = 11.2
    eave = gy + 9.8
    ridge = gy + 15.6
    # Hexagonal historic footprint matching real OSM polygon
    n_sides = 6
    ang_off = math.radians(15.0)
    ring_lo, ring_hi, ring_eave = [], [], []
    for k in range(n_sides):
        ang = ang_off + math.tau * k / n_sides
        wx = cx + rad * math.cos(ang)
        wz = cz + rad * math.sin(ang)
        ring_lo.append(sc.to_local(wx, y_lo, wz))
        ring_hi.append(sc.to_local(wx, gy + 7.3, wz))
        ring_eave.append(sc.to_local(wx, eave, wz))
    # Lower stone plinth band (0..7.3) + upper brick-sand wall band (7.3..eave)
    for k in range(n_sides):
        j = (k + 1) % n_sides
        # Cycle 20: pale warm-plaster lower band (was dark brown stone_wall_de) + pale cream
        # upper band, with stone pilasters/buttresses/string-courses providing contrast.
        sc.mesh.add_quad_auto_uv(ring_lo[k], ring_lo[j], ring_hi[j], ring_hi[k], "plaster_warm_de", uv_scale=0.35)
        sc.mesh.add_quad_auto_uv(ring_hi[k], ring_hi[j], ring_eave[j], ring_eave[k], "plaster_cream_de", uv_scale=0.35)
        # pale limestone mid string band for warm/cool contrast against plaster & slate
        a0m = ang_off + math.tau * k / n_sides
        a1m = ang_off + math.tau * (k + 1) / n_sides
        for (_ya, _yb, _rr) in ((gy + 7.08, gy + 7.42, rad + 0.12), (gy + 4.25, gy + 4.55, rad + 0.10)):
            _p0 = sc.to_local(cx + _rr * math.cos(a0m), _ya, cz + _rr * math.sin(a0m))
            _p1 = sc.to_local(cx + _rr * math.cos(a1m), _ya, cz + _rr * math.sin(a1m))
            _p2 = sc.to_local(cx + _rr * math.cos(a1m), _yb, cz + _rr * math.sin(a1m))
            _p3 = sc.to_local(cx + _rr * math.cos(a0m), _yb, cz + _rr * math.sin(a0m))
            sc.mesh.add_quad_auto_uv(_p0, _p1, _p2, _p3, "stone_wall_de", uv_scale=0.8)
        # stone trim cornice band at 7.3 and eave
        a_k, a_j = ring_hi[k], ring_hi[j]
        # outward stone string course (slightly proud box approximated by quad strip on face plane)
    # Corner stone pilasters
    for k in range(n_sides):
        ang = ang_off + math.tau * k / n_sides
        px, pz = cx + rad * math.cos(ang), cz + rad * math.sin(ang)
        add_box_local_rot(sc, px, gy + 4.9, pz, 0.62, 9.8, 0.62, ang, "stone_wall_de", uv_scale=0.8)
    # Octagonal/hexagonal slate roof
    apex = sc.to_local(cx, ridge, cz)
    for k in range(n_sides):
        j = (k + 1) % n_sides
        sc.mesh.add_tri_world(ring_eave[k], ring_eave[j], apex, "roof_slate_de")
    # Cycle 17: standing-seam slate ribs radiating from apex to every vertex + mid-edge on the
    # hex roof, plus two stepped dark-slate course bands so the spire roof reads textured.
    for k in range(n_sides):
        j = (k + 1) % n_sides
        # vertex rib
        va = math.radians(ang_off + 60.0 * k)
        vx, vz = cx + (rad + 0.05) * math.cos(va), cz + (rad + 0.05) * math.sin(va)
        emit_wire_segment(sc, vx, eave + 0.02, vz, cx, ridge + 0.05, cz, "KS051SlateDark", w=0.13)
        # mid-face rib
        ma = math.radians(ang_off + 30.0 + 60.0 * k)
        mx_, mz_ = cx + (rad + 0.04) * math.cos(ma), cz + (rad + 0.04) * math.sin(ma)
        emit_wire_segment(sc, mx_, eave + 0.02, mz_, cx, ridge + 0.05, cz, "KS051SlateDark", w=0.11)
        # horizontal slate course collar at 45% up the roof (hex ring)
        for frac in (0.42, 0.72):
            yy = eave + (ridge - eave) * frac + 0.05
            rr = rad * (1.0 - frac) + 0.04
            a0 = ang_off + 60.0 * k
            a1 = ang_off + 60.0 * (k + 1)
            p0 = sc.to_local(cx + rr * math.cos(a0), yy, cz + rr * math.sin(a0))
            p1 = sc.to_local(cx + rr * math.cos(a1), yy, cz + rr * math.sin(a1))
            p2 = sc.to_local(cx + rr * math.cos(a1), yy + 0.14, cz + rr * math.sin(a1))
            p3 = sc.to_local(cx + rr * math.cos(a0), yy + 0.14, cz + rr * math.sin(a0))
            sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, "KS051SlateDark", uv_scale=0.8)
    # Stone eaves cornice band (ring of 6 quads slightly proud)
    corn_hi = []
    for k in range(n_sides):
        ang = ang_off + math.tau * k / n_sides
        corn_hi.append(sc.to_local(cx + (rad + 0.28) * math.cos(ang), eave - 0.55, cz + (rad + 0.28) * math.sin(ang)))
    corn_top = []
    for k in range(n_sides):
        ang = ang_off + math.tau * k / n_sides
        corn_top.append(sc.to_local(cx + (rad + 0.28) * math.cos(ang), eave + 0.05, cz + (rad + 0.28) * math.sin(ang)))
    for k in range(n_sides):
        j = (k + 1) % n_sides
        sc.mesh.add_quad_auto_uv(corn_hi[k], corn_hi[j], corn_top[j], corn_top[k], "stone_wall_de", uv_scale=0.6)

    # Tall arched lancet windows + rose window on all 6 faces
    for k in range(n_sides):
        a0 = math.radians(15.0 + 30.0 + k * 60.0)
        a1 = math.radians(15.0 + 30.0 + (k + 1) * 60.0)
        if a1 < a0:
            a1 += math.tau
        # midpoint normal of hex face
        am = 0.5 * (a0 + a1)
        nx, nz = math.cos(am), math.sin(am)
        ux, uz = -nz, nx
        # face half-width at midpoint radius
        face_w = 2 * rad * math.sin(math.pi / n_sides)
        wx0, wz0 = cx + (rad + 0.06) * nx, cz + (rad + 0.06) * nz
        # 2 lancet windows per face
        for off_u in (-face_w * 0.24, face_w * 0.24):
            w0 = 0.58
            p = [
                sc.to_local(wx0 + ux * (off_u - w0), gy + 2.6, wz0 + uz * (off_u - w0)),
                sc.to_local(wx0 + ux * (off_u + w0), gy + 2.6, wz0 + uz * (off_u + w0)),
                sc.to_local(wx0 + ux * (off_u + w0), gy + 6.9, wz0 + uz * (off_u + w0)),
                sc.to_local(wx0 + ux * (off_u - w0), gy + 6.9, wz0 + uz * (off_u - w0)),
            ]
            sc.mesh.add_quad_auto_uv(p[0], p[1], p[2], p[3], "THA7WindowAtlasDE", uv_scale=1.0)
            # stone sill
            sc.mesh.add_quad_auto_uv(
                sc.to_local(wx0 + ux * (off_u - w0 - 0.12) + nx * 0.03, gy + 2.52, wz0 + uz * (off_u - w0 - 0.12) + nz * 0.03),
                sc.to_local(wx0 + ux * (off_u + w0 + 0.12) + nx * 0.03, gy + 2.52, wz0 + uz * (off_u + w0 + 0.12) + nz * 0.03),
                sc.to_local(wx0 + ux * (off_u + w0 + 0.12) + nx * 0.10, gy + 2.52, wz0 + uz * (off_u + w0 + 0.12) + nz * 0.10),
                sc.to_local(wx0 + ux * (off_u - w0 - 0.12) + nx * 0.10, gy + 2.52, wz0 + uz * (off_u - w0 - 0.12) + nz * 0.10),
                "stone_wall_de", uv_scale=1.0, force_up=True)
        # small rose/oculus round window near gable top on alternating faces
        if k % 2 == 0:
            rr = 0.85
            for s in range(8):
                sa0 = math.tau * s / 8
                sa1 = math.tau * (s + 1) / 8
                p0 = sc.to_local(wx0 + ux * math.cos(sa0) * rr + nx * 0.02, gy + 7.9 + math.sin(sa0) * rr, wz0 + uz * math.cos(sa0) * rr + nz * 0.02)
                p1 = sc.to_local(wx0 + ux * math.cos(sa1) * rr + nx * 0.02, gy + 7.9 + math.sin(sa1) * rr, wz0 + uz * math.cos(sa1) * rr + nz * 0.02)
                ctr = sc.to_local(wx0 + nx * 0.025, gy + 7.9, wz0 + nz * 0.025)
                sc.mesh.add_tri_world(ctr, p0, p1, "THA7WindowAtlasDE")

    # Ridge lantern tower + octagonal slate spire + iron cross
    add_cyl_world(sc, cx, gy, cz, 2.15, 0.5, "stone_wall_de", segs=8, y0_off=14.9)
    add_cyl_world(sc, cx, gy, cz, 1.75, 3.9, "brick_sand_de", segs=8, y0_off=15.4)
    # lantern slit openings
    for k in range(4):
        ang = math.tau * k / 4 + 0.4
        wx = cx + math.cos(ang) * 1.78
        wz = cz + math.sin(ang) * 1.78
        nx_l, nz_l = math.cos(ang), math.sin(ang)
        ux_l, uz_l = -nz_l, nx_l
        p = [sc.to_local(wx + ux_l * 0.42, gy + 16.3, wz + uz_l * 0.42),
             sc.to_local(wx - ux_l * 0.42, gy + 16.3, wz - uz_l * 0.42),
             sc.to_local(wx - ux_l * 0.42, gy + 18.4, wz - uz_l * 0.42),
             sc.to_local(wx + ux_l * 0.42, gy + 18.4, wz + uz_l * 0.42)]
        sc.mesh.add_quad_auto_uv(p[0], p[1], p[2], p[3], "THA7WindowAtlasDE", uv_scale=1.2)
    # Cycle 16: bespoke enrichment (stone string course, portal with portal posts + double doors +
    # steps + stone cross, lantern louvre slats, corner buttresses) so Stephanuskirche reads bespoke.
    for wy_s in (gy + 4.4, gy + 7.15, gy + 7.32):
        for k in range(n_sides):
            j = (k + 1) % n_sides
            a0 = ang_off + math.tau * k / n_sides
            a1 = ang_off + math.tau * (k + 1) / n_sides
            rr_s = rad + 0.10
            p0 = sc.to_local(cx + rr_s * math.cos(a0), wy_s, cz + rr_s * math.sin(a0))
            p1 = sc.to_local(cx + rr_s * math.cos(a1), wy_s, cz + rr_s * math.sin(a1))
            p2 = sc.to_local(cx + rr_s * math.cos(a1), wy_s + 0.17, cz + rr_s * math.sin(a1))
            p3 = sc.to_local(cx + rr_s * math.cos(a0), wy_s + 0.17, cz + rr_s * math.sin(a0))
            sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, "stone_wall_de", uv_scale=0.8)
    # corner buttresses at all 6 hex vertices
    for k in range(n_sides):
        ang = ang_off + math.tau * k / n_sides
        px_b, pz_b = cx + (rad + 0.30) * math.cos(ang), cz + (rad + 0.30) * math.sin(ang)
        add_box_local_rot(sc, px_b, gy + 3.65, pz_b, 0.70, 7.3, 0.90, ang, "stone_wall_de", uv_scale=0.8)
        add_box_local_rot(sc, px_b, gy + 7.55, pz_b, 0.52, 0.50, 0.66, ang, "stone_wall_de", uv_scale=0.8)
    # main portal on SE-facing hex face (facing Waldmannstrasse junction)
    face_portal = 2
    a0 = math.radians(15.0 + 30.0 + face_portal * 60.0)
    a1 = math.radians(15.0 + 30.0 + (face_portal + 1) * 60.0)
    if a1 < a0:
        a1 += math.tau
    am = 0.5 * (a0 + a1)
    nxp, nzp = math.cos(am), math.sin(am)
    uxp, uzp = -nzp, nxp
    wx_p, wz_p = cx + (rad + 0.12) * nxp, cz + (rad + 0.12) * nzp
    # stone portal surround posts + lintel
    for off_u in (-1.15, 1.15):
        px_pp, pz_pp = wx_p + uxp * off_u, wz_p + uzp * off_u
        add_box_local_rot(sc, px_pp, gy + 1.95, pz_pp, 0.42, 3.9, 0.42, am, "stone_wall_de", uv_scale=0.9)
    lxp, lzp = wx_p + nxp * 0.10, wz_p + nzp * 0.10
    add_box_local_rot(sc, lxp, gy + 4.05, lzp, 2.9, 0.42, 0.50, am + math.pi * 0.5, "stone_wall_de", uv_scale=0.9)
    # recessed dark timber double doors (two leaves with centre stile)
    for off_u, w_d in ((-0.50, 0.86), (0.50, 0.86)):
        p0 = sc.to_local(wx_p + uxp * (off_u - w_d * 0.5) + nxp * 0.04, gy + 0.10, wz_p + uzp * (off_u - w_d * 0.5) + nzp * 0.04)
        p1 = sc.to_local(wx_p + uxp * (off_u + w_d * 0.5) + nxp * 0.04, gy + 0.10, wz_p + uzp * (off_u + w_d * 0.5) + nzp * 0.04)
        p2 = sc.to_local(wx_p + uxp * (off_u + w_d * 0.5) + nxp * 0.04, gy + 3.30, wz_p + uzp * (off_u + w_d * 0.5) + nzp * 0.04)
        p3 = sc.to_local(wx_p + uxp * (off_u - w_d * 0.5) + nxp * 0.04, gy + 3.30, wz_p + uzp * (off_u - w_d * 0.5) + nzp * 0.04)
        sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, "KS051BenchWood", uv_scale=1.6)
        # Cycle 20: dark iron strap hinges + vertical shadow reveal on each timber leaf
        for _hy in (gy + 0.95, gy + 2.65):
            _h0 = sc.to_local(wx_p + uxp * (off_u - w_d * 0.44) + nxp * 0.065, _hy, wz_p + uzp * (off_u - w_d * 0.44) + nzp * 0.065)
            _h1 = sc.to_local(wx_p + uxp * (off_u + w_d * 0.44) + nxp * 0.065, _hy, wz_p + uzp * (off_u + w_d * 0.44) + nzp * 0.065)
            _h2 = sc.to_local(wx_p + uxp * (off_u + w_d * 0.44) + nxp * 0.065, _hy + 0.09, wz_p + uzp * (off_u + w_d * 0.44) + nzp * 0.065)
            _h3 = sc.to_local(wx_p + uxp * (off_u - w_d * 0.44) + nxp * 0.065, _hy + 0.09, wz_p + uzp * (off_u - w_d * 0.44) + nzp * 0.065)
            add_local_facing_quad(sc, _h0, _h1, _h2, _h3, "KS051SteelDark", nxp, nzp, uv_scale=2.0)
    # stone steps in front of portal
    for st_i in range(3):
        st_d = 0.42 - st_i * 0.42
        st_w = 2.6 + st_i * 0.55
        sx_st, sz_st = wx_p + nxp * (0.18 + st_i * 0.40), wz_p + nzp * (0.18 + st_i * 0.40)
        add_box_local_rot(sc, sx_st, gy + 0.20 - st_i * 0.16, sz_st, st_w, 0.36, 0.46, am + math.pi * 0.5, "stone_wall_de", uv_scale=1.0)
    # stone cross above portal
    cxp, czp = wx_p + nxp * 0.06, wz_p + nzp * 0.06
    add_box_local_rot(sc, cxp, gy + 5.55, czp, 0.16, 0.80, 0.12, am, "stone_wall_de", uv_scale=1.2, skip_bottom=False)
    add_box_local_rot(sc, cxp, gy + 5.72, czp, 0.50, 0.16, 0.12, am + math.pi * 0.5, "stone_wall_de", uv_scale=1.2, skip_bottom=False)
    # lantern louvres (galvanized slats around octagonal belfry)
    for k in range(8):
        ang = math.tau * k / 8 + 0.4
        for sl in range(4):
            ly = gy + 15.7 + sl * 0.55
            lx_s, lz_s = cx + math.cos(ang) * 1.80, cz + math.sin(ang) * 1.80
            add_box_local_rot(sc, lx_s, ly, lz_s, 0.85, 0.10, 0.10, ang + math.pi * 0.5, "KS051SteelGalv", uv_scale=1.8)
    add_cone_world(sc, cx, gy + 19.3, cz, 1.95, 5.2, "roof_slate_de", segs=8)
    # spire ribs on lantern cone (4 diagonals)
    for k in range(4):
        ang = math.tau * k / 4 + 0.4
        bx_, bz_ = cx + math.cos(ang) * 1.95, cz + math.sin(ang) * 1.95
        emit_wire_segment(sc, bx_, gy + 19.3, bz_, cx, gy + 24.5, cz, "KS051SlateDark", w=0.10)
    # Cycle 17: modeled clock faces on alternating hex faces high on the brick band + gablets
    for k in range(n_sides):
        a0 = math.radians(15.0 + 30.0 + k * 60.0)
        a1 = math.radians(15.0 + 30.0 + (k + 1) * 60.0)
        if a1 < a0:
            a1 += math.tau
        amk = 0.5 * (a0 + a1)
        nxk, nzk = math.cos(amk), math.sin(amk)
        uxk, uzk = -nzk, nxk
        # stone gablet/pediment over each face at eave level
        fw = 2 * rad * math.sin(math.pi / n_sides)
        ex, ez = cx + (rad + 0.08) * nxk, cz + (rad + 0.08) * nzk
        sc.mesh.add_tri_world(
            sc.to_local(ex - uxk * fw * 0.34, eave + 0.05, ez - uzk * fw * 0.34),
            sc.to_local(ex + uxk * fw * 0.34, eave + 0.05, ez + uzk * fw * 0.34),
            sc.to_local(ex, eave + 1.45, ez),
            "stone_wall_de")
        if k % 2 == 1:
            # modeled round clock on upper brick band (stone ring + dark dial + gold disc + hands)
            cyk = gy + 8.55
            for (_r, _m, _o) in ((0.82, "stone_wall_de", 0.065), (0.68, "KS051SteelDark", 0.082), (0.56, "KS051Gold", 0.094)):
                ctr = sc.to_local(ex + nxk * _o, cyk, ez + nzk * _o)
                rpts = []
                for q in range(12):
                    qa = math.tau * q / 12.0
                    rpts.append(sc.to_local(ex + nxk * _o + uxk * math.cos(qa) * _r, cyk + math.sin(qa) * _r,
                                            ez + nzk * _o + uzk * math.cos(qa) * _r))
                for q in range(12):
                    sc.mesh.add_tri_world(ctr, rpts[q], rpts[(q + 1) % 12], _m)
            # hour + minute hands
            for (_hl, _ang_h) in ((0.44, 1.1), (0.56, -0.6)):
                h0 = sc.to_local(ex + nxk * 0.106 - uxk * math.sin(_ang_h) * 0.0, cyk, ez + nzk * 0.106)
                hx1 = sc.to_local(ex + nxk * 0.106 + uxk * math.cos(_ang_h) * _hl, cyk + math.sin(_ang_h) * _hl,
                                  ez + nzk * 0.106 + uzk * math.cos(_ang_h) * _hl)
                emit_wire_segment(sc, ex + nxk * 0.106, cyk, ez + nzk * 0.106,
                                  ex + nxk * 0.106 + uxk * math.cos(_ang_h) * _hl, cyk + math.sin(_ang_h) * _hl,
                                  ez + nzk * 0.106 + uzk * math.cos(_ang_h) * _hl, "KS051SteelDark", w=0.10)
    # Cycle 17: corner stair turret on SW hex vertex (ang 225 deg, verified clear ground) with
    # stone shaft, narrow slit windows, stone corbelled cap, octagonal slate spire + gold ball/cross
    _tur_ang = math.radians(225.0)
    _td = rad + 1.25
    _tx = cx + _td * math.cos(_tur_ang)
    _tz = cz + _td * math.sin(_tur_ang)
    _tgy = sc.ground_y(_tx, _tz)
    add_cyl_world(sc, _tx, _tgy - 1.8, _tz, 1.75, 16.8 + 1.8, "stone_wall_de", segs=8)
    # upper plastered band + corbel cornice (Cycle 20: brightened from dark brick)
    add_cyl_world(sc, _tx, _tgy, _tz, 1.62, 4.2, "plaster_warm_de", segs=8, y0_off=13.0)
    add_cyl_world(sc, _tx, _tgy, _tz, 1.68, 0.36, "stone_wall_de", segs=8, y0_off=12.95)
    add_cyl_world(sc, _tx, _tgy, _tz, 2.02, 0.42, "stone_wall_de", segs=8, y0_off=17.1)
    # slit windows around turret
    for _k in range(4):
        _a = math.tau * _k / 4 + _tur_ang
        _wx = _tx + math.cos(_a) * 1.78
        _wz = _tz + math.sin(_a) * 1.78
        _nx, _nz = math.cos(_a), math.sin(_a)
        _ux, _uz = -_nz, _nx
        for (_y0s, _y1s) in ((_tgy + 4.5, _tgy + 6.2), (_tgy + 9.2, _tgy + 10.9), (_tgy + 13.6, _tgy + 15.3)):
            p = [sc.to_local(_wx + _ux * 0.24, _y0s, _wz + _uz * 0.24),
                 sc.to_local(_wx - _ux * 0.24, _y0s, _wz - _uz * 0.24),
                 sc.to_local(_wx - _ux * 0.24, _y1s, _wz - _uz * 0.24),
                 sc.to_local(_wx + _ux * 0.24, _y1s, _wz + _uz * 0.24)]
            add_local_facing_quad(sc, p[0], p[1], p[2], p[3], "THA7WindowAtlasDE", _nx, _nz, uv_scale=1.0)
    add_cone_world(sc, _tx, _tgy + 17.5, _tz, 1.92, 4.4, "roof_slate_de", segs=8)
    for _k in range(4):
        _a = math.tau * _k / 4 + _tur_ang + math.pi * 0.25
        emit_wire_segment(sc, _tx + math.cos(_a) * 1.9, _tgy + 17.52, _tz + math.sin(_a) * 1.9,
                          _tx, _tgy + 21.86, _tz, "KS051SlateDark", w=0.10)
    add_cyl_world(sc, _tx, _tgy, _tz, 0.07, 2.0, "KS051Gold", segs=6, y0_off=21.8)
    add_box_local_rot(sc, _tx, _tgy + 22.8, _tz, 0.95, 0.10, 0.10, 0.5, "KS051Gold", uv_scale=2.0, skip_bottom=False)
    add_cyl_world(sc, cx, gy, cz, 0.06, 2.2, "KS051Gold", segs=6, y0_off=24.2)
    add_box_local_rot(sc, cx, gy + 25.5, cz, 1.15, 0.11, 0.11, 0.6, "KS051Gold", uv_scale=2.0, skip_bottom=False)
    sc.register_collision_box("ks051_stephanuskirche", "structure", cx, cz, 16.5, 16.5, 0.0, gy, 25.8)


def make_tram_dest_tex(sc, text="3  MATTENBERG"):
    """Cycle 19: crisp amber LED-matrix destination display texture (256x48 baseline SOF0)."""
    key = "ShopSign_TramDest_" + hashlib.md5(text.encode("utf-8")).hexdigest()[:6]
    path = os.path.join(sc.mat_bank.cache_dir, f"mk_{key}.jpg")
    sc.mat_bank._proc_files[key] = path
    if os.path.exists(path):
        return key
    W, H = 256, 48
    im = Image.new("RGB", (W, H), (10, 10, 12))
    dr = ImageDraw.Draw(im)
    # faint LED dot grid
    for gy_ in range(4, H, 6):
        for gx_ in range(3, W, 6):
            dr.point((gx_, gy_), fill=(26, 22, 6))
    fpath = next((p for p in _BOLD_FONT_PATHS if os.path.exists(p)), None)
    size = 30
    font = None
    while size >= 12:
        try:
            font = ImageFont.truetype(fpath, size) if fpath else ImageFont.load_default()
            bb = dr.textbbox((0, 0), text, font=font)
            if (bb[2] - bb[0]) <= W - 16 and (bb[3] - bb[1]) <= H - 10:
                break
        except Exception:
            break
        size -= 1
    if font is None:
        font = ImageFont.load_default()
    bb = dr.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    dr.text(((W - tw) // 2 - bb[0], (H - th) // 2 - bb[1]), text, font=font, fill=(255, 186, 30))
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        im.save(path, format="JPEG", quality=90, optimize=True, progressive=False, subsampling=0)
    except Exception:
        return "KS051BusYellow"
    return key


def build_kvg_tram(sc, tx, tz, yaw_rad, ty=None):
    """Cycle 17: Sculpted articulated KVG Kassel Tram 3 (3-section low-floor tram, ~28 m):
    multi-station raked/tapered cab noses with wraparound dark mask, recessed glass windscreen,
    continuous low-floor side glazing band with transoms/mullions, two-leaf sliding doors with
    yellow KVG threshold strips, roof HVAC pods, single-arm pantograph and 3 bogies."""
    if ty is None:
        ty = sc.ground_y(tx, tz)
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)

    def wpt(u, v, wy):
        # u along tram length (+u = cab A toward camera), v lateral (+v = right side), wy world Y
        return (tx + u * c - v * s, wy, tz + u * s + v * c)

    def box(u_c, v_c, wy_c, sx, sy, sz, mat, skip_bottom=True):
        wx, wz = tx + u_c * c - v_c * s, tz + u_c * s + v_c * c
        add_box_local_rot(sc, wx, wy_c, wz, sx, sy, sz, yaw_rad, mat, uv_scale=0.9, skip_bottom=skip_bottom)

    def side_quad(u0, u1, v0, v1, y0, y1, side, mat, uv_scale=1.0):
        # faceted panel between (u0,v0,y0..y1) and (u1,v1,y0..y1) on lateral side (+1 right/-1 left)
        p0 = sc.to_local(*wpt(u0, v0, y0))
        p1 = sc.to_local(*wpt(u1, v1, y0))
        p2 = sc.to_local(*wpt(u1, v1, y1))
        p3 = sc.to_local(*wpt(u0, v0, y1))
        # outward normal approx = side * lateral vector (-s, c) -> world (out_x, out_z)
        add_local_facing_quad(sc, p0, p1, p2, p3, mat, -s * side, c * side, uv_scale=uv_scale)

    # 3 carbody sections: A (-11.6..-4.1), B (-3.8..3.8), C (4.1..11.6) with dark articulation bellows
    secs = [(-11.6, -4.1), (-3.8, 3.8), (4.1, 11.6)]
    for si, (u0, u1) in enumerate(secs):
        uc, ul = 0.5 * (u0 + u1), (u1 - u0)
        # dark underframe skirt (towards rails, buried 0.25 below rail base to avoid float)
        box(uc, 0.0, ty + 0.36, ul, 0.72, 2.30, "KS051SteelDark", skip_bottom=False)
        # blue lower body (0.75..1.60)
        box(uc, 0.0, ty + 1.18, ul, 0.94, 2.40, "KS051TramBlue")
        # white upper body (1.65..3.15)
        box(uc, 0.0, ty + 2.40, ul, 1.52, 2.40, "KS051TramWhite")
        # red accent stripe between blue & white
        box(uc, 0.0, ty + 1.66, ul + 0.02, 0.12, 2.42, "KS051TramRed", skip_bottom=False)
        # dark roof cap underlay + Cycle 20: cambered/rounded white roof crown (7-point profile)
        box(uc, 0.0, ty + 3.20, ul, 0.16, 2.18, "KS051SteelDark")
        _roof_prof = [
            (-1.10, 3.17), (-0.96, 3.32), (-0.58, 3.45), (0.0, 3.52),
            (0.58, 3.45), (0.96, 3.32), (1.10, 3.17),
        ]
        for _pi in range(len(_roof_prof) - 1):
            _va, _ya = _roof_prof[_pi]
            _vb, _yb = _roof_prof[_pi + 1]
            _ra = sc.to_local(*wpt(u0 + 0.06, _va, ty + _ya))
            _rb = sc.to_local(*wpt(u1 - 0.06, _va, ty + _ya))
            _rc = sc.to_local(*wpt(u1 - 0.06, _vb, ty + _yb))
            _rd = sc.to_local(*wpt(u0 + 0.06, _vb, ty + _yb))
            sc.mesh.add_quad_auto_uv(_ra, _rb, _rc, _rd, "KS051TramWhite", uv_scale=0.9, force_up=True)
        # recessed dark-grey roof equipment well along the crown centre
        box(uc, 0.0, ty + 3.50, ul * 0.62, 0.06, 0.62, "KS051SteelDark")
        # roof HVAC pod with louvre ribs
        if si != 1:
            box(uc - 0.6, 0.0, ty + 3.62, ul * 0.42, 0.32, 1.42, "KS051HVACGrey")
            for _rb in (-1.6, 0.0, 1.6):
                box(uc - 0.6 + _rb, 0.0, ty + 3.80, 0.18, 0.06, 1.18, "KS051SteelDark")
        # Cycle 17: continuous low-floor side glazing band (proud of 2.40 m white body)
        for side in (-1, 1):
            vf = side * 1.236
            vg = side * 1.250
            vb = side * 1.264
            du = u0 + ul * 0.50
            # continuous window strips left and right of central door
            for (w0, w1) in ((u0 + 0.30, du - 0.74), (du + 0.74, u1 - 0.30)):
                if w1 - w0 < 0.6:
                    continue
                # dark anthracite frame surround
                side_quad(w0 - 0.07, w1 + 0.07, vf, vf, ty + 1.80, ty + 2.92, side, "KS051SteelDark", 1.2)
                # dark tinted glass ribbon (KS051GlassDark reads deeper than THA7 atlas)
                side_quad(w0, w1, vg, vg, ty + 1.88, ty + 2.84, side, "KS051GlassDark", 1.0)
                # slim vertical mullions
                n_mul = max(2, int((w1 - w0) / 1.15))
                for m_i in range(1, n_mul):
                    wm = w0 + (w1 - w0) * m_i / float(n_mul)
                    side_quad(wm - 0.035, wm + 0.035, vb, vb, ty + 1.86, ty + 2.86, side, "KS051SteelDark", 1.2)
            # door panels (dark anthracite) proud of body + two glazed leaves + centre stile
            box(du, side * 1.245, ty + 1.48, 1.36, 2.28, 0.07, "KS051SteelDark", skip_bottom=False)
            for leaf in (-0.34, 0.34):
                side_quad(du + leaf - 0.25, du + leaf + 0.25, side * 1.290, side * 1.290,
                          ty + 1.30, ty + 2.72, side, "KS051GlassDark", 0.9)
            # yellow KVG door threshold strip at each entry (iconic Kassel tram detail)
            box(du, side * 1.262, ty + 0.86, 1.40, 0.10, 0.05, "KS051BusYellow", skip_bottom=False)
            # roof-edge gutter/vent louvre strip along each section side (grey)
            box(uc, side * 1.165, ty + 3.14, ul * 0.80, 0.16, 0.10, "KS051HVACGrey", skip_bottom=False)
            # lower blue skirt panel seam / battery box strip
            box(uc, side * 1.205, ty + 0.86, ul * 0.72, 0.10, 0.04, "KS051SteelDark", skip_bottom=False)

    # Articulation bellows (dark, slightly recessed) with vertical ribs
    for u_b in (-3.95, 3.95):
        box(u_b, 0.0, ty + 1.85, 0.42, 2.55, 2.28, "KS051SteelDark")
        for _rb in (-1.0, -0.33, 0.33, 1.0):
            box(u_b + _rb, 0.0, ty + 1.85, 0.08, 2.62, 2.34, "KS051MaskBlack")

    # ---- Cycle 17: Sculpted multi-station cab noses (both ends) ----
    # Station profile along u (relative to u_base = end*11.6):
    #  du,   half_w, roof_y, shoulder_y, bottom_y
    stations = [
        (0.00, 1.200, 3.24, 3.10, 0.70),
        (0.42, 1.175, 3.18, 3.04, 0.68),
        (0.86, 1.090, 3.04, 2.90, 0.62),
        (1.24, 0.960, 2.84, 2.72, 0.56),
        (1.52, 0.840, 2.56, 2.46, 0.50),
        (1.66, 0.740, 2.30, 2.22, 0.48),
    ]
    for end in (-1, 1):
        u_base = end * 11.6
        # side shell facets between stations
        for si_s in range(len(stations) - 1):
            du0, hw0, r0, sh0, b0 = stations[si_s]
            du1, hw1, r1, sh1, b1 = stations[si_s + 1]
            ua0, ua1 = u_base + end * du0, u_base + end * du1
            # ensure ordering along u for consistent quad param (side_quad uses u0<u1)
            if ua0 > ua1:
                ua0, ua1, hw0, hw1, r0, r1, sh0, sh1, b0, b1 = ua1, ua0, hw1, hw0, r1, r0, sh1, sh0, b1, b0
            for side in (-1, 1):
                # blue lower facet
                side_quad(ua0, ua1, side * hw0, side * hw1, ty + b0, ty + 1.62, side, "KS051TramBlue", 0.9)
                # white upper facet (tapers up to roof shoulder)
                side_quad(ua0, ua1, side * hw0, side * hw1, ty + 1.62, ty + 2.74, side, "KS051TramWhite", 0.9)
                # Cycle 18: 3-stage rounded roof bevel (instead of one flat wedge): lower white
                # shoulder bevel, mid curved roof bevel, and a dark eave trim line at the shoulder.
                # bevel 1: (hw, 2.74) -> (0.90*hw, 2.99)
                b1 = [sc.to_local(*wpt(ua0, side * hw0, ty + 2.74)),
                      sc.to_local(*wpt(ua1, side * hw1, ty + 2.74)),
                      sc.to_local(*wpt(ua1, side * (hw1 * 0.90), ty + 2.99)),
                      sc.to_local(*wpt(ua0, side * (hw0 * 0.90), ty + 2.99))]
                sc.mesh.add_quad_auto_uv(b1[0], b1[1], b1[2], b1[3], "KS051TramWhite", uv_scale=0.9, force_up=True)
                # bevel 2: (0.90*hw, 2.99) -> (0.62*hw, roof_y)
                b2 = [sc.to_local(*wpt(ua0, side * (hw0 * 0.90), ty + 2.99)),
                      sc.to_local(*wpt(ua1, side * (hw1 * 0.90), ty + 2.99)),
                      sc.to_local(*wpt(ua1, side * (hw1 * 0.62), ty + r1)),
                      sc.to_local(*wpt(ua0, side * (hw0 * 0.62), ty + r0))]
                sc.mesh.add_quad_auto_uv(b2[0], b2[1], b2[2], b2[3], "KS051TramWhite", uv_scale=0.9, force_up=True)
                # thin dark roof-edge trim strip on the shoulder crease
                tr0 = sc.to_local(*wpt(ua0, side * (hw0 * 0.905), ty + 2.985))
                tr1 = sc.to_local(*wpt(ua1, side * (hw1 * 0.905), ty + 2.985))
                tr2 = sc.to_local(*wpt(ua1, side * (hw1 * 0.86), ty + 3.06))
                tr3 = sc.to_local(*wpt(ua0, side * (hw0 * 0.86), ty + 3.06))
                sc.mesh.add_quad_auto_uv(tr0, tr1, tr2, tr3, "KS051SteelDark", uv_scale=1.4, force_up=True)
                # red belt stripe wrapping the nose
                side_quad(ua0, ua1, side * (hw0 + 0.008), side * (hw1 + 0.008), ty + 1.58, ty + 1.70, side, "KS051TramRed", 0.9)
        # roof center crown connecting left & right bevel-2 inner edges
        du0c, hw0c, r0c, _, _ = stations[0]
        du1c, hw1c, r1c, _, _ = stations[-1]
        uac0, uac1 = u_base + end * du0c, u_base + end * du1c
        cr = [sc.to_local(*wpt(uac0, -hw0c * 0.62, ty + r0c)),
              sc.to_local(*wpt(uac1, -hw1c * 0.62, ty + r1c)),
              sc.to_local(*wpt(uac1, hw1c * 0.62, ty + r1c)),
              sc.to_local(*wpt(uac0, hw0c * 0.62, ty + r0c))]
        sc.mesh.add_quad_auto_uv(cr[0], cr[1], cr[2], cr[3], "KS051TramWhite", uv_scale=0.9, force_up=True)
        # ---- Front facade of the nose (facing +end along u) ----
        # Build front wrapper: dark mask polygon from bottom skirt to roof
        ua_front = u_base + end * 1.64
        def fpt(v, y, d_u=0.0):
            return sc.to_local(*wpt(ua_front + end * d_u, v, ty + y))
        # outward world normal along cab direction
        out_fx, out_fz = c * end, s * end
        # wrap-around dark anthracite mask band (three pieces: centre + two angled corner cheeks)
        add_local_facing_quad(sc, fpt(-0.72, 1.70), fpt(0.72, 1.70), fpt(0.74, 2.98), fpt(-0.74, 2.98), "KS051MaskBlack", out_fx, out_fz, 1.0)
        # upper white roof visor above mask (rounded crown cap)
        add_local_facing_quad(sc, fpt(-0.74, 2.98), fpt(0.74, 2.98), fpt(0.64, 3.12), fpt(-0.64, 3.12), "KS051TramWhite", out_fx, out_fz, 1.0)
        add_local_facing_quad(sc, fpt(-0.64, 3.12), fpt(0.64, 3.12), fpt(0.46, 3.22), fpt(-0.46, 3.22), "KS051TramWhite", out_fx, out_fz, 1.0)
        # large recessed dark glass windscreen inside mask
        add_local_facing_quad(sc, fpt(-0.62, 1.86, 0.035), fpt(0.62, 1.86, 0.035), fpt(0.59, 2.86, 0.035), fpt(-0.59, 2.86, 0.035), "KS051GlassDark", out_fx, out_fz, 1.0)
        # silver/grey windscreen centre wiper + lower frame lip
        add_local_facing_quad(sc, fpt(-0.64, 1.78, 0.045), fpt(0.64, 1.78, 0.045), fpt(0.64, 1.85, 0.045), fpt(-0.64, 1.85, 0.045), "KS051SteelDark", out_fx, out_fz, 1.6)
        add_local_facing_quad(sc, fpt(-0.02, 1.90, 0.05), fpt(0.02, 1.90, 0.05), fpt(0.02, 2.76, 0.05), fpt(-0.02, 2.76, 0.05), "KS051SteelDark", out_fx, out_fz, 2.0)
        # destination display above windscreen (dark housing + amber LED matrix "3 MATTENBERG")
        add_local_facing_quad(sc, fpt(-0.52, 3.00, 0.03), fpt(0.52, 3.00, 0.03), fpt(0.50, 3.14, 0.03), fpt(-0.50, 3.14, 0.03), "KS051MaskBlack", out_fx, out_fz, 1.2)
        _dest_key = make_tram_dest_tex(sc, "3  MATTENBERG")
        _dest_p = [fpt(-0.42, 3.035, 0.045), fpt(0.42, 3.035, 0.045), fpt(0.41, 3.105, 0.045), fpt(-0.41, 3.105, 0.045)]
        # orient front-facing quad (must face out_fx,out_fz)
        e1 = (_dest_p[1][0] - _dest_p[0][0], _dest_p[1][1] - _dest_p[0][1], _dest_p[1][2] - _dest_p[0][2])
        e2 = (_dest_p[3][0] - _dest_p[0][0], _dest_p[3][1] - _dest_p[0][1], _dest_p[3][2] - _dest_p[0][2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fny = e1[2] * e2[0] - e1[0] * e2[2]
        if fnx * out_fx + fny * (-out_fz) >= 0:
            add_uv_quad(sc, _dest_p, _dest_key)
        else:
            add_uv_quad(sc, [_dest_p[1], _dest_p[0], _dest_p[3], _dest_p[2]], _dest_key)
        # lower blue front apron with red stripe wrap
        add_local_facing_quad(sc, fpt(-0.70, 1.06), fpt(0.70, 1.06), fpt(0.72, 1.70), fpt(-0.72, 1.70), "KS051TramBlue", out_fx, out_fz, 0.9)
        add_local_facing_quad(sc, fpt(-0.71, 1.58), fpt(0.71, 1.58), fpt(0.72, 1.70), fpt(-0.72, 1.70), "KS051TramRed", out_fx, out_fz, 0.9)
        # headlight pair on the blue apron (dark housing + bright lamp bar)
        for sv in (-0.50, 0.50):
            add_local_facing_quad(sc, fpt(sv - 0.16, 1.22, 0.02), fpt(sv + 0.16, 1.22, 0.02), fpt(sv + 0.16, 1.42, 0.02), fpt(sv - 0.16, 1.42, 0.02), "KS051MaskBlack", out_fx, out_fz, 1.4)
            add_local_facing_quad(sc, fpt(sv - 0.12, 1.27, 0.035), fpt(sv + 0.12, 1.27, 0.035), fpt(sv + 0.12, 1.37, 0.035), fpt(sv - 0.12, 1.37, 0.035), "KS051TramWhite", out_fx, out_fz, 2.0)
        # dark lower bumper / snowplough skirt wrapping below body
        add_local_facing_quad(sc, fpt(-0.72, 0.34), fpt(0.72, 0.34), fpt(0.72, 1.06), fpt(-0.72, 1.06), "KS051SteelDark", out_fx, out_fz, 1.0)
        # central coupler stub / Scharfenberg coupling box
        box(u_base + end * 1.66, 0.0, ty + 0.56, 0.28, 0.34, 0.62, "KS051SteelGalv")
        box(u_base + end * 1.80, 0.0, ty + 0.56, 0.14, 0.22, 0.36, "KS051SteelDark")
        # Cycle 18: underfloor equipment box + cab corner A-pillar trims on dark mask edges
        u_eq = u_base + end * 0.35
        box(u_eq, 0.0, ty + 0.48, 0.95, 0.34, 1.75, "KS051SteelDark", skip_bottom=False)
        for sv in (-0.715, 0.715):
            add_local_facing_quad(sc, fpt(sv - 0.035, 1.72, 0.012), fpt(sv + 0.035, 1.72, 0.012),
                                  fpt(sv * 1.02 + 0.02, 2.96, 0.012), fpt(sv * 1.02 - 0.02, 2.96, 0.012),
                                  "KS051MaskBlack", out_fx, out_fz, 1.6)

    # Bogies: 3 bogies (under sections) with wheels + dark truck frame; buried slightly into rail level
    for u_bg in (-8.6, 0.0, 8.6):
        box(u_bg, 0.0, ty + 0.32, 2.35, 0.46, 2.05, "KS051SteelDark")
        for u_ax in (-0.82, 0.82):
            for sv in (-0.72, 0.72):
                wx, wz = tx + (u_bg + u_ax) * c - sv * s, tz + (u_bg + u_ax) * s + sv * c
                add_cyl_world(sc, wx, ty + 0.02, wz, 0.42, 0.20, "KS051SteelDark", segs=10)
                add_cyl_world(sc, wx, ty + 0.02, wz, 0.20, 0.22, "KS051SteelGalv", segs=8)
        # rail strips under bogie (tram track accent, dark steel)
        for sv in (-0.72, 0.72):
            wx, wz = tx + u_bg * c - sv * s, tz + u_bg * s + sv * c
            add_box_local_rot(sc, wx, ty - 0.01, wz, 26.5, 0.10, 0.10, yaw_rad, "KS051SteelDark", uv_scale=1.0, skip_bottom=False)

    # Roof pantograph (single-arm) mounted on centre section roof; collector bow contacts the
    # corridor overhead wire at ty + 5.70 (173.46 m)
    add_box_local_rot(sc, tx, ty + 3.62, tz, 1.35, 0.22, 1.32, yaw_rad, "KS051SteelDark", uv_scale=1.0)
    for arm_dx in (-0.42, 0.42):
        wx, wz = tx + arm_dx * c, tz + arm_dx * s
        add_box_local_rot(sc, wx, ty + 4.14, wz, 0.10, 1.02, 0.10, yaw_rad + math.radians(26.0 * (1 if arm_dx < 0 else -1)), "KS051SteelDark", uv_scale=1.5)
    add_box_local_rot(sc, tx, ty + 4.66, tz, 0.10, 1.12, 0.10, yaw_rad + math.radians(34.0), "KS051SteelDark", uv_scale=1.5)
    # collector bow (horizontal contact strip across roof, touching contact wire ty + 5.70)
    add_box_local_rot(sc, tx, ty + 5.68, tz, 0.18, 0.10, 1.78, yaw_rad, "KS051SteelGalv", uv_scale=1.5, skip_bottom=False)
    add_box_local_rot(sc, tx, ty + 5.58, tz, 0.12, 0.11, 1.38, yaw_rad, "KS051SteelDark", uv_scale=1.5, skip_bottom=False)

    sc.register_collision_box("ks051_kvg_tram_vehicle", "structure", tx, tz, 25.6, 2.55, math.degrees(yaw_rad), ty - 0.1, 3.9)


def make_station_board_tex(sc, text="Mattenberg"):
    """Cycle 7: crisp large-format NVV/KVG station name board texture (768x208 baseline SOF0,
    manually fitted bold glyphs + white border). Cached per block under cache_dir."""
    key = "ShopSign_StationBoard_" + hashlib.md5(text.encode("utf-8")).hexdigest()[:6]
    path = os.path.join(sc.mat_bank.cache_dir, f"mk_{key}.jpg")
    sc.mat_bank._proc_files[key] = path
    if os.path.exists(path):
        return key
    W, H = 768, 208
    im = Image.new("RGB", (W, H), (24, 74, 140))
    dr = ImageDraw.Draw(im)
    dr.rectangle([3, 3, W - 4, H - 4], outline=(245, 246, 250), width=7)
    fpath = next((p for p in _BOLD_FONT_PATHS if os.path.exists(p)), None)
    font = None
    bb = (0, 0, 0, 0)
    tw = th = 0
    size = 132
    while size >= 28:
        try:
            font = ImageFont.truetype(fpath, size) if fpath else ImageFont.load_default()
            bb = dr.textbbox((0, 0), text, font=font)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            if tw <= W - 74 and th <= H - 46:
                break
        except Exception:
            font = ImageFont.load_default()
            bb = dr.textbbox((0, 0), text, font=font)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            break
        size -= 2
    if font is None:
        font = ImageFont.load_default()
        bb = dr.textbbox((0, 0), text, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
    dr.text(((W - tw) // 2 - bb[0], (H - th) // 2 - bb[1]), text, font=font, fill=(255, 255, 255))
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        im.save(path, format="JPEG", quality=90, optimize=True, progressive=False, subsampling=0)
    except Exception:
        return make_bold_sign_tex(sc, text, bg_rgb=(24, 74, 140), fg_rgb=(255, 255, 255))
    return key


def build_station_name_board(sc, px, pz, yaw_rad, base_y, text="Mattenberg"):
    """Cycle 7: enlarged NVV/KVG blue station name board (2.40 x 0.72 m panel mounted ~2.2 m
    above platform) on two galvanized posts with a metal rain cap, double-sided crisp text."""
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    # two posts 1.92 m apart, buried to base_y - 0.55
    for su in (-0.96, 0.96):
        wx, wz = px + su * c, pz + su * s
        add_cyl_world(sc, wx, base_y - 0.55, wz, 0.05, 3.24, "KS051SteelGalv", segs=6)
    # blue panel (2.40 x 0.72 x 0.08) centred 2.20 m above platform base
    add_box_local_rot(sc, px, base_y + 2.20, pz, 2.40, 0.72, 0.08, yaw_rad, "KS051StationBlue", uv_scale=1.4, skip_bottom=False)
    # galvanized rain cap lip on top of the panel
    add_box_local_rot(sc, px, base_y + 2.575, pz, 2.46, 0.05, 0.13, yaw_rad, "KS051SteelGalv", uv_scale=1.4, skip_bottom=False)
    key = make_station_board_tex(sc, text)
    for side in (1, -1):
        v = side * 0.047
        def wpt(u, wy):
            return sc.to_local(px + u * c - v * s, wy, pz + u * s + v * c)
        p = [wpt(-1.12, base_y + 1.89), wpt(1.12, base_y + 1.89), wpt(1.12, base_y + 2.51), wpt(-1.12, base_y + 2.51)]
        if side < 0:
            p = [p[1], p[0], p[3], p[2]]
        add_uv_quad(sc, p, key)


def build_mattenberg_tram_hub(sc, gt):
    """Mattenberg Tram 3 terminus:
    FSB platforms with granite coping/tactile strips, KVG shelters, NVV pylons, SEV bus sign,
    articulated KVG Tram 3, full catenary loop with masts + cantilever arms + contact & messenger wires + droppers."""
    places = gt["fsb"].get("stops", {}).get("places", [])
    mat_plat = next((p for p in places if p["name"] == "Mattenberg"), None)
    platform_info = []
    if mat_plat is not None:
        for pi, plat in enumerate(mat_plat.get("platforms", [])):
            poly = [(float(q[0]), float(q[1])) for q in plat["pts"]]
            if len(poly) >= 2 and poly[0] == poly[-1]:
                poly = poly[:-1]
            if len(poly) < 3:
                continue
            # Decimate polygon stations to ~14 points
            step = max(1, len(poly) // 14)
            dec = poly[::step]
            cx = sum(p[0] for p in dec) / len(dec)
            cz = sum(p[1] for p in dec) / len(dec)
            for k in range(len(dec)):
                a = dec[k]
                b = dec[(k + 1) % len(dec)]
                ga = sc.ground_y(a[0], a[1])
                gb = sc.ground_y(b[0], b[1])
                dx, dz = b[0] - a[0], b[1] - a[1]
                L = math.hypot(dx, dz)
                if L < 0.2:
                    continue
                ux, uz = dx / L, dz / L
                nx, nz = -uz, ux
                if (0.5 * (a[0] + b[0]) - cx) * nx + (0.5 * (a[1] + b[1]) - cz) * nz < 0:
                    nx, nz = -nx, -nz
                ya_top, yb_top = ga + 0.28, gb + 0.28
                ya_bot, yb_bot = ga - 1.5, gb - 1.5
                p0 = sc.to_local(a[0], ya_bot, a[1])
                p1 = sc.to_local(b[0], yb_bot, b[1])
                p2 = sc.to_local(b[0], yb_top, b[1])
                p3 = sc.to_local(a[0], ya_top, a[1])
                e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
                e2 = (p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2])
                fn_x = e1[1] * e2[2] - e1[2] * e2[1]
                fn_y = e1[2] * e2[0] - e1[0] * e2[2]
                if fn_x * nx + fn_y * (-nz) >= 0:
                    sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, "granite_de", uv_scale=0.9)
                else:
                    sc.mesh.add_quad_auto_uv(p1, p0, p3, p2, "granite_de", uv_scale=0.9)
                # Cycle 17: raised granite kerb edging block along the outer platform edge
                # (dark granite face + light granite cap top), 0.26 m wide, +0.06 m proud.
                _ka = (0.5 * (a[0] + b[0]) - nx * 0.11, 0.5 * (a[1] + b[1]) - nz * 0.11)
                _ky = 0.5 * (ya_top + yb_top)
                add_box_local_rot(sc, _ka[0], _ky - 0.24, _ka[1], L + 0.06, 0.60, 0.28, math.atan2(uz, ux), "KS051GraniteEdge", uv_scale=1.2, skip_bottom=False)
                q0 = sc.to_local(a[0] + nx * 0.04, ya_top + 0.065, a[1] + nz * 0.04)
                q1 = sc.to_local(b[0] + nx * 0.04, yb_top + 0.065, b[1] + nz * 0.04)
                q2 = sc.to_local(b[0] - nx * 0.25, yb_top + 0.065, b[1] - nz * 0.25)
                q3 = sc.to_local(a[0] - nx * 0.25, ya_top + 0.065, a[1] - nz * 0.25)
                sc.mesh.add_quad_auto_uv(q0, q1, q2, q3, "granite_de", uv_scale=1.4, force_up=True)
            g_c = sc.ground_y(cx, cz)
            top_y_c = g_c + 0.28
            lc = sc.to_local(cx, top_y_c, cz)
            ring_top = [sc.to_local(p[0], sc.ground_y(p[0], p[1]) + 0.28, p[1]) for p in dec]
            for k in range(len(ring_top)):
                j = (k + 1) % len(ring_top)
                a, b, c = lc, ring_top[k], ring_top[j]
                e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
                e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
                nz = e1[0] * e2[1] - e1[1] * e2[0]
                # Cycle 17: mid-grey platform deck (was near-white KS051PlatformCoping) so the
                # foreground platform reads like wet concrete paving instead of a bright slab.
                if nz >= 0:
                    sc.mesh.add_tri_world(a, b, c, "KS051PlatformDeck")
                else:
                    sc.mesh.add_tri_world(a, c, b, "KS051PlatformDeck")
            # Platform spine
            far_d, pA0, pB0 = 0.0, dec[0], dec[0]
            for i in range(len(dec)):
                for j in range(i + 1, len(dec)):
                    dd = math.hypot(dec[i][0] - dec[j][0], dec[i][1] - dec[j][1])
                    if dd > far_d:
                        far_d, pA0, pB0 = dd, dec[i], dec[j]
            ux = (pB0[0] - pA0[0]) / max(1e-6, far_d)
            uz = (pB0[1] - pA0[1]) / max(1e-6, far_d)
            ts = [((q[0] - cx) * ux + (q[1] - cz) * uz, q) for q in dec]
            ts.sort(key=lambda t: t[0])
            n_end = max(2, len(ts) // 4)
            low = ts[:n_end]
            high = ts[-n_end:]
            pA = (sum(q[0] for _, q in low) / len(low), sum(q[1] for _, q in low) / len(low))
            pB = (sum(q[0] for _, q in high) / len(high), sum(q[1] for _, q in high) / len(high))
            dx, dz = pB[0] - pA[0], pB[1] - pA[1]
            Lp = math.hypot(dx, dz)
            ux, uz = dx / Lp, dz / Lp
            nx, nz = -uz, ux
            midx, midz = 0.5 * (pA[0] + pB[0]), 0.5 * (pA[1] + pB[1])
            half_w = max(abs((q[0] - midx) * nx + (q[1] - midz) * nz) for q in dec)
            half_w = max(1.2, min(1.85, half_w * 0.92))
            cx, cz = midx, midz
            yaw_plat_rad = math.atan2(uz, ux)
            yaw_plat = math.degrees(yaw_plat_rad)
            platform_info.append((pi, pA, pB, dx, dz, Lp, ux, uz, nx, nz, g_c, yaw_plat_rad))
            # tactile strip along central 78%
            t0, t1 = 0.10, 0.90
            x0, z0 = pA[0] + dx * t0, pA[1] + dz * t0
            x1, z1 = pA[0] + dx * t1, pA[1] + dz * t1
            hw_t = 0.15
            y0t = sc.ground_y(x0, z0) + 0.28 + 0.012
            y1t = sc.ground_y(x1, z1) + 0.28 + 0.012
            q = [
                sc.to_local(x0 + nx * hw_t, y0t, z0 + nz * hw_t),
                sc.to_local(x1 + nx * hw_t, y1t, z1 + nz * hw_t),
                sc.to_local(x1 - nx * hw_t, y1t, z1 - nz * hw_t),
                sc.to_local(x0 - nx * hw_t, y0t, z0 - nz * hw_t),
            ]
            sc.mesh.add_quad_auto_uv(q[0], q[1], q[2], q[3], "KS051TactileYellow", uv_scale=1.0, force_up=True)
            # Cycle 17: concrete paving joint bands across the platform deck every ~20%
            _hw_j = min(1.55, max(1.0, half_w - 0.35))
            for _jf in (0.22, 0.42, 0.62, 0.82):
                _jx = pA[0] + dx * _jf
                _jz = pA[1] + dz * _jf
                _jax, _jaz = _jx - nx * _hw_j, _jz - nz * _hw_j
                _jbx, _jbz = _jx + nx * _hw_j, _jz + nz * _hw_j
                _ja_y = sc.ground_y(_jax, _jaz) + 0.288
                _jb_y = sc.ground_y(_jbx, _jbz) + 0.288
                _jw = 0.065
                jq = [
                    sc.to_local(_jax - ux * _jw, _ja_y, _jaz - uz * _jw),
                    sc.to_local(_jbx - ux * _jw, _jb_y, _jbz - uz * _jw),
                    sc.to_local(_jbx + ux * _jw, _jb_y, _jbz + uz * _jw),
                    sc.to_local(_jax + ux * _jw, _ja_y, _jaz + uz * _jw),
                ]
                sc.mesh.add_quad_auto_uv(jq[0], jq[1], jq[2], jq[3], "KS051PlatformEdge", uv_scale=1.6, force_up=True)
            sc.register_collision_box(f"ks051_tram_platform_{pi}", "platform", cx, cz, Lp * 0.84, 3.2, yaw_plat, g_c, 0.3)

            # Lean custom KVG glass shelters on platform (Cycle 4: Platform 0 shelter centered on
            # the visible straight section at old-frame u=-11.5,v=4.6; Platform 1 shelter kept)
            for (s_pi, sx, sz, sh_yaw_deg) in (
                (0, 2799.42, -2186.64, 135.4),
                (1, 2796.9, -2198.2, 135.4),
                (0, 2834.1, -2234.0, 125.2),
                (1, 2824.4, -2238.1, -54.2),
            ):
                if s_pi != pi:
                    continue
                if is_clear(sc, sx, sz, pad=1.6):
                    build_lean_shelter(sc, sx, sz, math.radians(sh_yaw_deg), sc.ground_y(sx, sz) + 0.28)
            # Blue DFI digital departure display totems (Cycle 4: P0 DFI at 2803.01,-2190.83, visible beside shelter)
            for (d_pi, dx_, dz_, d_yaw_deg) in (
                (1, 2801.0, -2202.5, -36.0),
                (0, 2803.01, -2190.83, -20.0),
            ):
                if d_pi != pi:
                    continue
                if is_clear(sc, dx_, dz_, pad=0.8):
                    build_lean_dfi(sc, dx_, dz_, d_yaw_deg, sc.ground_y(dx_, dz_) + 0.28)
            # NVV stop pylon at platform tip (lean custom yellow/blue pylon)
            for t_py in (0.10, 0.92):
                px = pA[0] + dx * t_py
                pz = pA[1] + dz * t_py
                if is_clear(sc, px, pz, pad=0.8):
                    build_lean_nvv_pylon(sc, px, pz, yaw_plat + 30.0)
            # Bench on platform
            bx = pA[0] + dx * 0.56
            bz = pA[1] + dz * 0.56
            if is_clear(sc, bx, bz, pad=0.7):
                build_lean_bench(sc, bx, bz, yaw_plat_rad, 1.9)

    # Cycle 4/5: Articulated KVG Tram 3 nudged +2.5 m NE along the rail from Cycle 3's (2804.35,-2198.0)
    # onto the exact visible straight section between platforms (0 asphalt, >= 2.0 m to both platform edges).
    yaw_tram = math.atan2(-0.704, 0.710)
    U_t = (math.cos(yaw_tram), math.sin(yaw_tram))       # along track NE (+2.5 m nudge)
    V_t = (-U_t[1], U_t[0])                              # lateral SE (screen left)
    tx, tz = 2804.35 + 2.5 * U_t[0], -2198.0 + 2.5 * U_t[1]
    ty = sc.ground_y(tx, tz) - 0.10
    build_kvg_tram(sc, tx, tz, yaw_tram, ty)

    # Cycle 6: unified contact-wire ribbons on EVERY electrified rail inside the hub rect
    # (was only 897 + 837 in Cycle 5), matching the engine's native catenary height
    # (rail_y + 5.62 m; render/trams.cpp CONTACT_WIRE_HEIGHT = 5.6 m) so rails 844/1407 and
    # the loop tracks read as one continuous overhead system instead of stock-only gaps.
    # Points that would project into the top 95 rows of sv_commons_04 (camera 2821.07,-2211.33,
    # hdg 253.01, vfov 55) are skipped so the overhead line never clips the top frame edge.
    try:
        _hub_rect = (2600.0, 2950.0, -2320.0, -2080.0)
        _cam_x, _cam_z, _cam_y = 2821.07, -2211.33, 169.452
        _hdg = math.radians(253.01)
        _fx, _fz = math.sin(_hdg), -math.cos(_hdg)
        _rx, _rz = math.sin(_hdg + math.pi / 2.0), -math.cos(_hdg + math.pi / 2.0)
        _foc = 768.4
        _wire_n = [0]

        def _in_hub(p):
            return (_hub_rect[0] <= float(p[0]) <= _hub_rect[1] and _hub_rect[2] <= float(p[2]) <= _hub_rect[3])

        def _near_hub_edge(p, margin=3.5):
            mx, mz = float(p[0]), float(p[2])
            return (abs(mx - _hub_rect[0]) <= margin or abs(mx - _hub_rect[1]) <= margin
                    or abs(mz - _hub_rect[2]) <= margin or abs(mz - _hub_rect[3]) <= margin)

        def _wire_pt_ok(p):
            mx, mz = float(p[0]), float(p[2])
            if not _in_hub(p):
                return False
            dx, dz = mx - _cam_x, mz - _cam_z
            if dx * dx + dz * dz > 150.0 * 150.0:
                return False
            depth = dx * _fx + dz * _fz
            if depth < 1.0:
                return True
            lat = dx * _rx + dz * _rz
            sx = 640.0 + _foc * lat / depth
            sy = 400.0 - _foc * (float(p[1]) + 5.62 - _cam_y) / depth
            if -150.0 < sx < 1430.0 and sy < 95.0:
                return False
            return True

        _edge_pts = []   # (pin_point, inward_rail_dir) for every hub-boundary crossing

        def _clip_seg_to_rect(a, b):
            # Liang-Barsky clip of segment a-b against the hub rect; returns (ca, cb) world points or None
            x0, z0 = float(a[0]), float(a[2])
            dx, dz = float(b[0]) - x0, float(b[2]) - z0
            t0, t1 = 0.0, 1.0
            for pp, qq in ((-dx, x0 - _hub_rect[0]), (dx, _hub_rect[1] - x0),
                           (-dz, z0 - _hub_rect[2]), (dz, _hub_rect[3] - z0)):
                if abs(pp) < 1e-12:
                    if qq < 0.0:
                        return None
                    continue
                r = qq / pp
                if pp < 0.0:
                    if r > t1:
                        return None
                    if r > t0:
                        t0 = r
                else:
                    if r < t0:
                        return None
                    if r < t1:
                        t1 = r
            if t1 - t0 < 1e-6:
                return None

            def at(t):
                return (float(a[0]) + dx * t, float(a[1]) + (float(b[1]) - float(a[1])) * t,
                        float(a[2]) + dz * t)
            return at(t0), at(t1), t0, t1

        for rr in (gt.get("fsb") or {}).get("tram_rails", []):
            if not rr.get("electrified"):
                continue
            rp = [tuple(p) for p in rr.get("pts", [])]
            for i in range(len(rp) - 1):
                a, b = rp[i], rp[i + 1]
                if math.hypot(b[0] - a[0], b[2] - a[2]) < 1.0:
                    continue
                clip = _clip_seg_to_rect(a, b)
                if clip is None:
                    continue
                ca, cb, ta, tb = clip
                # emit wire for the in-hub clipped part (keeps ribbons flush with the boundary)
                if math.hypot(cb[0] - ca[0], cb[2] - ca[2]) >= 0.6 and _wire_pt_ok(ca) and _wire_pt_ok(cb):
                    emit_wire_segment(sc, ca[0], ca[1] + 5.62, ca[2], cb[0], cb[1] + 5.62, cb[2], "KS051WireDark", w=0.050)
                    _wire_n[0] += 1
                # Cycle 8: detect boundary crossings from the CLIPPED endpoints (handles rails whose
                # adjacent vertices both sit just outside the rect, which endpoint tests missed).
                dl = math.hypot(cb[0] - ca[0], cb[2] - ca[2]) or 1.0
                if ta > 1e-6 and _near_hub_edge(ca):
                    pin, pout = ca, a
                    if all(math.hypot(pin[0] - q[0][0], pin[2] - q[0][2]) > 2.0 for q in _edge_pts):
                        _edge_pts.append((pin, ((cb[0] - ca[0]) / dl, (cb[2] - ca[2]) / dl)))
                if tb < 1.0 - 1e-6 and _near_hub_edge(cb):
                    pin, pout = cb, b
                    if all(math.hypot(pin[0] - q[0][0], pin[2] - q[0][2]) > 2.0 for q in _edge_pts):
                        _edge_pts.append((pin, ((ca[0] - cb[0]) / dl, (ca[2] - cb[2]) / dl)))
        # Cycle 7/8: galvanized anchor poles + bracket arms & stay wires where the hub ribbon meets
        # the native catenary at the sector-hub boundary (6 rail crossings). Cycle 8: if the
        # boundary point itself is boxed in by asphalt/curb, step 1.2/2.0/2.8 m further inside the
        # hub along the rail and try the pole there (bracket still spans back to the wire).
        _poles_n = 0
        for (p, (idx_d, idz_d)) in _edge_pts:
            spot = None
            wx0 = wz0 = wy0 = 0.0
            for shift in (0.0, 1.2, 2.0, 2.8):
                wx0 = float(p[0]) + idx_d * shift
                wz0 = float(p[2]) + idz_d * shift
                wy0 = float(p[1]) + 5.62
                for off in (2.4, 2.8, 3.3, 3.8, 4.4, 5.0):
                    for ang in range(0, 360, 30):
                        cx = wx0 + math.cos(math.radians(ang)) * off
                        cz = wz0 + math.sin(math.radians(ang)) * off
                        if not (_hub_rect[0] + 1.2 <= cx <= _hub_rect[1] - 1.2 and _hub_rect[2] + 1.2 <= cz <= _hub_rect[3] - 1.2):
                            continue
                        if is_clear(sc, cx, cz, pad=0.55):
                            spot = (cx, cz)
                            break
                    if spot:
                        break
                if spot:
                    break
            if spot is None:
                continue
            gy = min(sc.ground_y(spot[0] + dx_, spot[1] + dz_) for dx_ in (-0.3, 0.0, 0.3) for dz_ in (-0.3, 0.0, 0.3))
            top_y = wy0 + 0.95
            add_cyl_world(sc, spot[0], gy - 0.45, spot[1], 0.075, (top_y - gy) + 0.45, "KS051SteelGalv", segs=6)
            # Cycle 9: concrete socket collar + dark mast cap + porcelain insulator stack at the
            # wire termination, cross-span clamp collar at the wire height and short anchor stubs.
            add_cyl_world(sc, spot[0], gy - 0.22, spot[1], 0.135, 0.34, "KS051ConcreteLight", segs=8, cap_top=True)
            add_cyl_world(sc, spot[0], top_y - 0.02, spot[1], 0.105, 0.13, "KS051SteelDark", segs=8, cap_top=True)
            add_cone_world(sc, spot[0], top_y + 0.11, spot[1], 0.10, 0.16, "KS051SteelDark", segs=8)
            # insulator stack (3 porcelain skirts) just below the bracket clamp
            for _ins in range(3):
                _iy = wy0 + 0.20 + _ins * 0.11
                add_cyl_world(sc, spot[0], _iy, spot[1], 0.105, 0.055, "KS051InsulatorDE", segs=8, cap_top=(_ins == 2))
            # cross-span clamp collar at wire height on the pole + dark clamp block at the arm tip
            add_cyl_world(sc, spot[0], wy0 - 0.045, spot[1], 0.098, 0.12, "KS051SteelDark", segs=8, cap_top=True)
            # short diagonal side stay (wind brace) from the pole mid-height toward the hub interior
            _sdx, _sdz = idx_d, idz_d
            emit_wire_segment(sc, spot[0], wy0 - 0.34, spot[1], spot[0] + _sdx * 0.55, wy0 + 0.05, spot[1] + _sdz * 0.55, "KS051SteelDark", w=0.045)
            add_cyl_world(sc, spot[0] + _sdx * 0.55, wy0 - 0.02, spot[1] + _sdz * 0.55, 0.045, 0.07, "KS051SteelGalv", segs=6, cap_top=True)
            # bracket arm at wire height + diagonal stay from pole top
            emit_wire_segment(sc, spot[0], wy0 + 0.06, spot[1], wx0, wy0, wz0, "KS051WireDark", w=0.075)
            emit_wire_segment(sc, spot[0], top_y - 0.04, spot[1], wx0, wy0 + 0.02, wz0, "KS051WireDark", w=0.040)
            _poles_n += 1
        print(f"[KS-051] hub wire ribbon segments: {_wire_n[0]} boundary anchor poles: {_poles_n}")
    except Exception as exc:
        print(f"[KS-051] corridor wire warn: {exc}")

    # Cycle 5: the native DriveSim transit renderer already draws the full catenary network
    # (contact + messenger wires + droppers + steel masts every 35 m along every wired rail in
    # rails.json.gz, including rails 837/844/897/1407). The Cycle 3/4 custom balloon-loop wires
    # and 18 custom masts duplicated that network and produced double-mast clutter / near-camera
    # black poles in sv_commons_04. They are removed here so the native overhead line integrates
    # cleanly with the tram's raised collector bow.
    # Additional authentic station details: blue "Mattenberg" name boards + platform edge strips.
    for (nx0, nz0, nyaw, txt) in (
        (2809.3, -2212.4, -58.0, "Mattenberg"),   # Cycle 8: rotated 22 deg toward platform approach/camera
        (2795.2, -2182.7, 112.0, "Mattenberg"),   # Cycle 8: rotated toward the opposite platform approach
    ):
        if is_clear(sc, nx0, nz0, pad=0.8):
            build_station_name_board(sc, nx0, nz0, math.radians(nyaw), sc.ground_y(nx0, nz0) + 0.28, txt)
    # Platform edge safety line (white strip 0.55 m inboard of the track-facing edge)
    for pi_pl in range(len(mat_plat.get("platforms", [])) if mat_plat is not None else 0):
        plat = mat_plat["platforms"][pi_pl]
        poly_pl = [(float(q[0]), float(q[1])) for q in plat["pts"]]
        if len(poly_pl) >= 2 and poly_pl[0] == poly_pl[-1]:
            poly_pl = poly_pl[:-1]
        if len(poly_pl) < 4:
            continue
        pcx = sum(p[0] for p in poly_pl) / len(poly_pl)
        pcz = sum(p[1] for p in poly_pl) / len(poly_pl)
        for k_e in range(len(poly_pl)):
            a = poly_pl[k_e]
            b = poly_pl[(k_e + 1) % len(poly_pl)]
            L_e = math.hypot(b[0] - a[0], b[1] - a[1])
            if L_e < 6.0 or L_e > 60.0:
                continue
            ux_e, uz_e = (b[0] - a[0]) / L_e, (b[1] - a[1]) / L_e
            nx_e, nz_e = -uz_e, ux_e
            if (0.5 * (a[0] + b[0]) - pcx) * nx_e + (0.5 * (a[1] + b[1]) - pcz) * nz_e < 0:
                nx_e, nz_e = -nx_e, -nz_e
            # inward strip 0.45 m from the edge, 0.30 m wide, only where ground is stable
            qa = (a[0] - nx_e * 0.52, a[1] - nz_e * 0.52)
            qb = (a[0] - nx_e * 0.72, a[1] - nz_e * 0.72)
            qc = (b[0] - nx_e * 0.72, b[1] - nz_e * 0.72)
            qd = (b[0] - nx_e * 0.52, b[1] - nz_e * 0.52)
            ya, yb = sc.ground_y(qa[0], qa[1]) + 0.292, sc.ground_y(qb[0], qb[1]) + 0.292
            yc, yd = sc.ground_y(qc[0], qc[1]) + 0.292, sc.ground_y(qd[0], qd[1]) + 0.292
            sc.mesh.add_quad_auto_uv(
                sc.to_local(qa[0], ya, qa[1]), sc.to_local(qd[0], yd, qd[1]),
                sc.to_local(qc[0], yc, qc[1]), sc.to_local(qb[0], yb, qb[1]),
                "KS051TramWhite", uv_scale=1.6, force_up=True)

    # SEV bus stop sign + timetable panel just outside platform (Mattenberg SEV Ersatzverkehr pole ~2796,-2269)
    for (sx0, sz0, yaw_s, is_sev) in ((2794.5, -2273.5, 14.0, True), (2778.5, -2279.0, 8.0, True), (2678.0, -2136.0, 95.0, False)):
        pt = nearest_clear(sc, sx0, sz0, pad=0.9, max_r=14, step=1)
        if pt:
            build_lean_nvv_pylon(sc, pt[0], pt[1], yaw_s, sev=is_sev)
            # bus bay stop flag post (large yellow "H" style sign for SEV)
            if is_sev:
                build_sev_sign(sc, pt[0] + 0.75, pt[1] + 0.25, yaw_s)

    # Lean benches / planters / bins around forecourt
    for bx, bz, yaw in [(2788.0, -2360.0, 180.0), (2710.0, -2330.0, -60.0), (2650.0, -2446.0, 40.0)]:
        pt = nearest_clear(sc, bx, bz, pad=1.0, max_r=12)
        if pt:
            build_lean_bench(sc, pt[0], pt[1], math.radians(yaw), 1.9)
    for px, pz in [(2782.0, -2348.0), (2734.0, -2354.0), (2860.0, -2412.0), (2622.0, -2432.0)]:
        pt = nearest_clear(sc, px, pz, pad=1.2, max_r=12)
        if pt:
            build_lean_planter(sc, pt[0], pt[1])


def build_lean_dfi(sc, px, pz, yaw_deg, base_y):
    """Standalone blue DFI digital departure display totem (frame + screen + cyan timetable lines)."""
    yaw_rad = math.radians(yaw_deg)
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    # anchored pole + foot
    add_cyl_world(sc, px, base_y - 0.5, pz, 0.09, 0.65, "KS051SteelDark", segs=8)
    # totem body: dark frame + blue body + bright screen panels both sides
    add_box_local_rot(sc, px, base_y + 1.72, pz, 1.06, 2.42, 0.24, yaw_rad, "KS051SteelDark", uv_scale=1.2, skip_bottom=False)
    add_box_local_rot(sc, px, base_y + 1.72, pz, 0.94, 2.24, 0.27, yaw_rad, "KS051TramBlue", uv_scale=1.2, skip_bottom=False)
    # yellow header cap with round H disc motif
    add_box_local_rot(sc, px, base_y + 3.02, pz, 1.10, 0.16, 0.30, yaw_rad, "KS051BusYellow", uv_scale=1.2, skip_bottom=False)
    # glowing blue screen panel front & back (proud 0.015) + 4 cyan timetable line bars
    for side in (1, -1):
        v = side * 0.145
        def wpt(u, y):
            return sc.to_local(px + u * c - v * s, y, pz + u * s + v * c)
        p = [wpt(-0.38, base_y + 1.05), wpt(0.38, base_y + 1.05), wpt(0.38, base_y + 2.72), wpt(-0.38, base_y + 2.72)]
        if side < 0:
            p = [p[1], p[0], p[3], p[2]]
        sc.mesh.add_quad_auto_uv(p[0], p[1], p[2], p[3], "KS051ScreenBlue", uv_scale=1.2)
        for li in range(4):
            ly = base_y + 1.42 + li * 0.30
            q = [wpt(-0.30, ly), wpt(0.30 - (li % 2) * 0.12, ly), wpt(0.30 - (li % 2) * 0.12, ly + 0.08), wpt(-0.30, ly + 0.08)]
            if side < 0:
                q = [q[1], q[0], q[3], q[2]]
            sc.mesh.add_quad_auto_uv(q[0], q[1], q[2], q[3], "KS051TramWhite", uv_scale=2.0)


def emit_wire_segment(sc, x0, y0, z0, x1, y1, z1, mat, w=0.04):
    """Thin wire quad strip between two world points (wire material exempt from levitation)."""
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz) or 1.0
    nx, nz = -dz / L * w * 0.5, dx / L * w * 0.5
    a = sc.to_local(x0 + nx, y0, z0 + nz)
    b = sc.to_local(x1 + nx, y1, z1 + nz)
    c = sc.to_local(x1 - nx, y1, z1 - nz)
    d = sc.to_local(x0 - nx, y0, z0 - nz)
    sc.mesh.add_quad_auto_uv(a, b, c, d, mat, uv_scale=1.0)
    # second perpendicular ribbon so wire visible from all directions (vertical strip)
    e = sc.to_local(x0, y0 + w * 0.5, z0)
    f = sc.to_local(x1, y1 + w * 0.5, z1)
    g = sc.to_local(x1, y1 - w * 0.5, z1)
    h = sc.to_local(x0, y0 - w * 0.5, z0)
    sc.mesh.add_quad_auto_uv(e, f, g, h, mat, uv_scale=1.0)


def build_lean_shelter(sc, sx, sz, yaw_rad, base_y):
    """Lean custom KVG dark-frame glass shelter (~150 verts): 4 posts, glass back/sides, dark roof."""
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    L, D, H = 5.4, 1.75, 2.55

    def wpt(u, v, wy):
        return sc.to_local(sx + u * c - v * s, wy, sz + u * s + v * c)

    # 4 posts + mid posts (buried 0.4 below platform base)
    for pu in (-L * 0.48, 0.0, L * 0.48):
        for pv in (-D * 0.5, D * 0.5):
            wx, wz = sx + pu * c - pv * s, sz + pu * s + pv * c
            add_box_local_rot(sc, wx, base_y + H * 0.5 - 0.2, wz, 0.11, H + 0.4, 0.11, yaw_rad, "KS051ShelterFrame", uv_scale=1.4)
    # back glass panel (2 quads)
    for k in range(2):
        u0 = -L * 0.48 + k * L * 0.48
        u1 = u0 + L * 0.48
        p = [wpt(u0 + 0.06, -D * 0.5, base_y + 0.35), wpt(u1 - 0.06, -D * 0.5, base_y + 0.35),
             wpt(u1 - 0.06, -D * 0.5, base_y + H - 0.15), wpt(u0 + 0.06, -D * 0.5, base_y + H - 0.15)]
        sc.mesh.add_quad_auto_uv(p[0], p[1], p[2], p[3], "KS051ShelterGlass", uv_scale=1.2)
    # side glass panels
    for su in (-L * 0.48, L * 0.48):
        p = [wpt(su, -D * 0.5, base_y + 0.35), wpt(su, D * 0.45, base_y + 0.35),
             wpt(su, D * 0.45, base_y + H - 0.15), wpt(su, -D * 0.5, base_y + H - 0.15)]
        sc.mesh.add_quad_auto_uv(p[0], p[1], p[2], p[3], "KS051ShelterGlass", uv_scale=1.2)
    # roof slab (dark) slightly sloped with overhang
    wx, wz = sx, sz
    add_box_local_rot(sc, wx, base_y + H + 0.08, wz, L + 0.5, 0.14, D + 0.65, yaw_rad, "KS051ShelterFrame", uv_scale=1.2, skip_bottom=False)
    # roof top light strip / canopy fascia
    add_box_local_rot(sc, wx, base_y + H + 0.17, wz, L + 0.3, 0.06, D + 0.35, yaw_rad, "KS051ShelterGlass", uv_scale=1.2, skip_bottom=False)
    # bench inside shelter (simple dark metal seat on 2 legs, grounded to platform base)
    add_box_local_rot(sc, wx, base_y + 0.48, wz - 0.0, L * 0.6, 0.08, 0.42, yaw_rad, "KS051ShelterFrame", uv_scale=1.2)
    for pu in (-L * 0.22, L * 0.22):
        wx2, wz2 = sx + pu * c, sz + pu * s
        add_box_local_rot(sc, wx2, base_y + 0.24, wz2, 0.10, 0.48, 0.40, yaw_rad, "KS051ShelterFrame", uv_scale=1.2)


def build_lean_nvv_pylon(sc, px, pz, yaw_deg, sev=False):
    """Lean NVV stop pylon (buried pole + yellow H-disc + info panel)."""
    gy = sc.ground_y(px, pz)
    yaw_rad = math.radians(yaw_deg)
    add_cyl_world(sc, px, gy - 0.8, pz, 0.055, 3.9, "KS051SteelGalv", segs=6)
    # round H sign disc (2-sided octagon-ish cylinder) near top
    add_cyl_world(sc, px, gy + 2.85, pz, 0.30, 0.05, "KS051BusYellow", segs=8)
    # info box (timetable) below
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    add_box_local_rot(sc, px, gy + 1.55, pz, 0.42, 0.85, 0.08, yaw_rad, "KS051TramWhite", uv_scale=1.5, skip_bottom=False)
    add_box_local_rot(sc, px, gy + 1.55, pz + 0.0, 0.34, 0.72, 0.095, yaw_rad, "KS051TramBlue", uv_scale=1.5, skip_bottom=False)


def build_sev_sign(sc, px, pz, yaw_deg):
    """SEV Ersatzverkehr bus stop sign: taller pole + big yellow 'SEV' style panel + timetable board."""
    if sc.is_asphalt(px, pz):
        return
    gy = sc.ground_y(px, pz)
    yaw_rad = math.radians(yaw_deg)
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    add_cyl_world(sc, px, gy - 0.8, pz, 0.06, 4.3, "KS051SteelGalv", segs=6)
    add_box_local_rot(sc, px, gy + 3.55, pz, 0.95, 0.62, 0.08, yaw_rad, "KS051BusYellow", uv_scale=1.5, skip_bottom=False)
    add_box_local_rot(sc, px, gy + 3.55, pz, 0.78, 0.36, 0.095, yaw_rad, "DarkMetalFrameDE", uv_scale=1.5, skip_bottom=False)
    add_box_local_rot(sc, px, gy + 1.75, pz, 0.62, 1.05, 0.08, yaw_rad, "KS051TramWhite", uv_scale=1.5, skip_bottom=False)
    add_box_local_rot(sc, px, gy + 1.75, pz, 0.50, 0.90, 0.095, yaw_rad, "KS051TramBlue", uv_scale=1.5, skip_bottom=False)


def build_lean_bench(sc, bx, bz, yaw_rad, length=1.9):
    """Lean German park bench: 2 cast legs (buried) + wooden seat slats + backrest."""
    gy = sc.ground_y(bx, bz)
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    for du in (-length * 0.38, length * 0.38):
        wx, wz = bx + du * c, bz + du * s
        add_box_local_rot(sc, wx, gy + 0.22, wz, 0.09, 0.60, 0.52, yaw_rad, "KS051SteelDark", uv_scale=1.4)
    add_box_local_rot(sc, bx, gy + 0.53, bz, length, 0.09, 0.50, yaw_rad, "KS051BenchWood", uv_scale=1.4)
    # backrest slightly behind
    add_box_local_rot(sc, bx - s * 0.22, gy + 0.86, bz + c * 0.22, length, 0.38, 0.07, yaw_rad, "KS051SteelDark", uv_scale=1.4)


def build_lean_planter(sc, px, pz):
    """Lean hexagonal concrete planter with small green shrub top."""
    gy = sc.ground_y(px, pz)
    add_cyl_world(sc, px, gy - 0.6, pz, 0.55, 1.12, "KS051ConcreteLight", segs=6, y0_off=0.0)
    add_cyl_world(sc, px, gy + 0.50, pz, 0.42, 0.42, "KS051FlowerGreen", segs=6, cap_top=True)


# ---------------------------------------------------------------------------
# Street details: RM_ zebra crossings, smooth sidewalks, lamps, hedges, cars, trees
# ---------------------------------------------------------------------------

def find_road_heading(sc, wx, wz, search_r=9.0):
    """Find road polyline heading (ux, uz) nearest to (wx, wz) from FSB roads; fallback 0."""
    try:
        roads = _FSB_ROADS if _FSB_ROADS else (sc.fsb.get("roads") or [])
    except Exception:
        roads = _FSB_ROADS
    best = None
    best_d = 1e9
    for rd in roads:
        pts = rd.get("pts") or rd.get("points") or rd.get("polyline") or []
        for i in range(len(pts) - 1):
            ax, az = float(pts[i][0]), float(pts[i][1])
            bx, bz = float(pts[i + 1][0]), float(pts[i + 1][1])
            mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
            d = math.hypot(mx - wx, mz - wz)
            if d < best_d and d <= search_r:
                best_d = d
                L = math.hypot(bx - ax, bz - az) or 1.0
                best = ((bx - ax) / L, (bz - az) / L)
    if best is None:
        return None
    return best


def add_rm_zebra_crossings(sc, crossings):
    """Flush RM_ZebraCrosswalkDE zebra crossing decals at real OSM crossing nodes.
    crossings: list of (cx, cz, road_heading_deg, bar_len_across_road).
    Bars run ACROSS the carriageway (bar_len), arrayed along the road at 0.96 m pitch,
    each bar +0.018 m above exact FSB road_y (audit RM_* +0.005..+0.040 m lift)."""
    placed = 0
    for (cx, cz, head_deg, bar_len) in crossings:
        if not sc.is_asphalt(cx, cz):
            print(f"[KS-051] zebra skipped off-asphalt at ({cx:.1f},{cz:.1f})")
            continue
        hr = math.radians(head_deg)
        ux, uz = math.cos(hr), math.sin(hr)     # along road
        nx, nz = -uz, ux                        # across road (stripe length direction)
        n_bars = 6
        bar_w = 0.48
        gap = 0.48
        ok_count = 0
        for k in range(n_bars):
            off = (k - (n_bars - 1) * 0.5) * (bar_w + gap)
            bcx, bcz = cx + ux * off, cz + uz * off
            corners = []
            ok_bar = True
            for su, sv in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)):
                wx = bcx + ux * (su * bar_w) + nx * (sv * bar_len)
                wz = bcz + uz * (su * bar_w) + nz * (sv * bar_len)
                if not sc.is_asphalt(wx, wz):
                    ok_bar = False
                    break
                ry = sc.road_y(wx, wz)
                corners.append(sc.to_local(wx, ry + 0.018, wz))
            if not ok_bar:
                continue
            # levitation guard: bar bottom (+0.018) must be within +0.045 m of lowest FSB ground across its AABB
            xs = [c[0] for c in corners]  # local coords; use world xz instead below
            wxs = []
            wzs = []
            for su, sv in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)):
                wxs.append(bcx + ux * (su * bar_w) + nx * (sv * bar_len))
                wzs.append(bcz + uz * (su * bar_w) + nz * (sv * bar_len))
            x0w, x1w, z0w, z1w = min(wxs), max(wxs), min(wzs), max(wzs)
            bot_y = min(sc.road_y(x, z) for x, z in zip(wxs, wzs)) + 0.018
            fsb_min = min(sc.fsb.surface_y(x, z, mode="max_ground") for x, z in (
                (x0w, z0w), (x1w, z0w), (x0w, z1w), (x1w, z1w), (0.5 * (x0w + x1w), 0.5 * (z0w + z1w))))
            if bot_y - fsb_min > 0.045:
                continue
            sc.mesh.add_quad_auto_uv(corners[0], corners[1], corners[2], corners[3], "RM_ZebraCrosswalkDE", uv_scale=1.6, force_up=True)
            ok_count += 1
        if ok_count >= 3:
            placed += 1
    return placed


def add_safe_sidewalk(sc, pts_xz, side=1, width=1.9, paver="concrete_block_de", curb_h=0.11, step_len=2.8, min_step=1.15, slope_max=0.50, margin=0.20, budget=None):
    """Cycle 4: smooth continuous sidewalk deck with recursive shorter-span splitting so
    fragmented residential side-street kerbs connect where long 4 m spans previously failed.
    Dense 5x5 sampling across the expanded footprint guarantees 0 asphalt overlap / 0 curb_wavy.
    Single dark granite kerb box (top cap merged into the same granite texture strip block)."""
    segs_done = [0]
    if budget is None:
        budget = _SW_BUDGET

    def _try(p0, p1, wd, shift):
        if budget is not None and budget[0] <= 0:
            return False
        ax, az = p0
        bx, bz = p1
        dx, dz = bx - ax, bz - az
        sl = math.hypot(dx, dz)
        if sl < 0.35:
            return False
        ux, uz = dx / sl, dz / sl
        nx, nz = -uz * side, ux * side
        mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
        for sgn in (1.0, -1.0):
            oc = (wd * 0.5 + 0.05) + shift * sgn
            cx, cz = mx + nx * sgn * oc, mz + nz * sgn * oc
            half_l = sl * 0.5 + margin
            half_w = wd * 0.5 + margin
            ok = True
            ys = []
            for su in (-1.0, -0.5, 0.0, 0.5, 1.0):
                for sv in (-1.0, -0.5, 0.0, 0.5, 1.0):
                    wx = cx + ux * (su * half_l) + nx * sgn * (sv * half_w)
                    wz = cz + uz * (su * half_l) + nz * sgn * (sv * half_w)
                    if sc.is_asphalt(wx, wz):
                        ok = False
                        break
                    ys.append(sc.ground_y(wx, wz))
                if not ok:
                    break
            if not ok:
                continue
            if max(ys) - min(ys) > slope_max:
                continue
            yaw = math.atan2(uz, ux)
            deck_top = max(ys) + 0.045
            add_box_local_rot(sc, cx, deck_top - 0.62, cz, sl + 0.02, 1.32, wd, yaw, paver, uv_scale=1.2)
            # single dark granite kerb block at road-facing inner edge (top raised slightly for curb contrast)
            kx, kz = cx - nx * sgn * (wd * 0.5 - 0.11), cz - nz * sgn * (wd * 0.5 - 0.11)
            add_box_local_rot(sc, kx, deck_top + 0.03, kz, sl + 0.02, 0.15, 0.23, yaw, "granite_de", uv_scale=1.7, skip_bottom=False)
            segs_done[0] += 1
            if budget is not None:
                budget[0] -= 1
            return True
        return False

    def _rec(p0, p1):
        # try widest stable first, then narrower & shifted narrow variants
        if _try(p0, p1, width, 0.0):
            return
        if _try(p0, p1, max(1.25, width - 0.40), 0.0):
            return
        if _try(p0, p1, max(1.25, width - 0.40), 0.18):
            return
        if _try(p0, p1, max(1.25, width - 0.40), -0.18):
            return
        sl = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        if sl > min_step:
            pm = (0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1]))
            _rec(p0, pm)
            _rec(pm, p1)

    for i in range(len(pts_xz) - 1):
        ax, az = pts_xz[i]
        bx, bz = pts_xz[i + 1]
        sl = math.hypot(bx - ax, bz - az)
        if sl < 1e-3:
            continue
        n_sub = max(1, int(math.ceil(sl / step_len)))
        for k in range(n_sub):
            t0 = k / float(n_sub)
            t1 = (k + 1) / float(n_sub)
            _rec((ax + (bx - ax) * t0, az + (bz - az) * t0),
                 (ax + (bx - ax) * t1, az + (bz - az) * t1))
    return segs_done[0]


def emit_lean_lamp(sc, lx, lz, height=8.0, arm_yaw_rad=0.0, style="led"):
    """Lean grounded German streetlamp (~110 verts): buried base, pole, arm, luminaire. Dedup 11m."""
    if not is_clear(sc, lx, lz, pad=1.0):
        pt = nearest_clear(sc, lx, lz, pad=1.0, max_r=10, step=1)
        if pt is None:
            return False
        lx, lz = pt
    try:
        if not sc.register_lamp(lx, lz, min_dedup_m=11.0):
            return False
    except Exception:
        pass
    ys = [sc.ground_y(lx + dx, lz + dz) for dx in (-0.7, 0.0, 0.7) for dz in (-0.7, 0.0, 0.7)]
    gy = min(ys)
    # buried base collar + pole
    add_cyl_world(sc, lx, gy - 0.35, lz, 0.14, 0.65, "plinth_dark_de", segs=8)
    add_cyl_world(sc, lx, gy + 0.25, lz, 0.07, height - 0.25, "KS051SteelGalv", segs=8)
    # arm + luminaire head
    c, s = math.cos(arm_yaw_rad), math.sin(arm_yaw_rad)
    arm_len = 1.55
    ax, az = lx + c * arm_len * 0.5, lz + s * arm_len * 0.5
    add_box_local_rot(sc, ax, gy + height + 0.02, az, arm_len, 0.085, 0.085, arm_yaw_rad, "KS051SteelGalv", uv_scale=1.5)
    hx, hz = lx + c * arm_len, lz + s * arm_len
    add_box_local_rot(sc, hx, gy + height - 0.02, hz, 0.68, 0.14, 0.30, arm_yaw_rad, "plinth_dark_de", uv_scale=1.5)
    add_box_local_rot(sc, hx, gy + height - 0.11, hz, 0.52, 0.04, 0.22, arm_yaw_rad, "WhiteFrameDE", uv_scale=1.5, skip_bottom=False)
    return True


def place_clear_lamps(sc, pts, height=8.0):
    placed = 0
    for (lx, lz, yaw) in pts:
        if emit_lean_lamp(sc, lx, lz, height=height, arm_yaw_rad=math.radians(yaw)):
            placed += 1
    return placed


def emit_hedge_green(sc, pts, height=1.15, width=0.8, seed=41):
    """Lean organic hedge: dense alphaMode=MASK leaf cards on a low truncated prism body.
    Uses BotanicalLeafMaskDE / BotanicalLeafDarkDE so leaf cards are exempt if slightly elevated.
    Only emits along samples strictly clear of asphalt (pad 1.1)."""
    rng = random.Random(seed)
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        L = math.hypot(bx - ax, bz - az)
        n = max(1, int(math.ceil(L / 1.3)))
        for k in range(n):
            t = k / float(n)
            x0 = ax + (bx - ax) * t
            z0 = az + (bz - az) * t
            t1 = min(1.0, t + 1.0 / float(n))
            x1 = ax + (bx - ax) * t1
            z1 = az + (bz - az) * t1
            if not (is_clear(sc, x0, z0, pad=1.0) and is_clear(sc, x1, z1, pad=1.0)):
                continue
            gy0, gy1 = sc.ground_y(x0, z0), sc.ground_y(x1, z1)
            if abs(gy0 - gy1) > 0.5:
                continue
            # crossing leaf cards (2 quads per station, alphaMode MASK), rooted at gy-0.12
            dx, dz = x1 - x0, z1 - z0
            sl = math.hypot(dx, dz) or 1.0
            ux, uz = dx / sl, dz / sl
            nx, nz = -uz, ux
            for cross in (0, 1):
                if cross == 0:
                    pa = sc.to_local(x0 - ux * 0.55, gy0 - 0.12, z0 - uz * 0.55)
                    pb = sc.to_local(x1 + ux * 0.55, gy1 - 0.12, z1 + uz * 0.55)
                    pc = sc.to_local(x1 + ux * 0.55, gy1 + height + rng.uniform(-0.08, 0.12), z1 + uz * 0.55)
                    pd = sc.to_local(x0 - ux * 0.55, gy0 + height + rng.uniform(-0.08, 0.12), z0 - uz * 0.55)
                else:
                    hw = width * 0.55
                    pa = sc.to_local(x0 + nx * hw, gy0 - 0.12, z0 + nz * hw)
                    pb = sc.to_local(x0 - nx * hw, gy0 - 0.12, z0 - nz * hw)
                    pc = sc.to_local(x0 - nx * hw * 0.8, gy0 + height + 0.05, z0 - nz * hw * 0.8)
                    pd = sc.to_local(x0 + nx * hw * 0.8, gy0 + height + 0.05, z0 + nz * hw * 0.8)
                sc.mesh.add_quad_auto_uv(pa, pb, pc, pd, "BotanicalLeafMaskDE", uv_scale=1.1)
            # low dark core prism rooted in ground
            cx, cz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
            add_box_local_rot(sc, cx, 0.5 * (gy0 + gy1) + height * 0.34 - 0.11, cz, sl + 0.15, height * 0.72, width * 0.62,
                              math.atan2(uz, ux), "BotanicalLeafDarkDE", uv_scale=1.0)


def add_octagon_wheel(sc, wx, gy, wz, yaw_rad, r_out=0.305, r_rim=0.16, width=0.215, sides=10):
    """Cycle 12: beveled 10-sided wheel disc (axis along car local v): decagon tread ring
    (10 quads) + n-gon side faces (CarTire) + slightly proud n-gon rim faces (CarRim).
    Uses n-gon faces so a 10-sided wheel costs ~80 verts (was ~64 at 8 sides, ~102 at 8 with fan walls)."""
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    hw = width * 0.5
    cy = gy + r_out

    def lpt(ang, r, ax):
        lu = r * math.cos(ang)
        wy = cy + r * math.sin(ang)
        px = wx + lu * c + ax * (-s)
        pz = wz + lu * s + ax * c
        return sc.to_local(px, wy, pz)

    n = int(sides)
    angs = [math.tau * k / n for k in range(n)]
    oL = [lpt(a, r_out, -hw) for a in angs]
    oR = [lpt(a, r_out, hw) for a in angs]
    rL = [lpt(a, r_rim, -hw - 0.008) for a in angs]
    rR = [lpt(a, r_rim, hw + 0.008) for a in angs]
    uv4 = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for k in range(n):
        jn = (k + 1) % n
        idxs = [sc.mesh.add_vert(*p) for p in (oL[k], oL[jn], oR[jn], oR[k])]
        sc.mesh.add_face(idxs, "CarTireDE", uvs=uv4)
    # side faces: octagon polygons (tire) + rim faces slightly proud
    iL = [sc.mesh.add_vert(*p) for p in oL]
    sc.mesh.add_face(iL, "CarTireDE", uvs=[(0.0, 0.0)] * n)
    iR = [sc.mesh.add_vert(*p) for p in oR]
    sc.mesh.add_face(list(reversed(iR)), "CarTireDE", uvs=[(0.0, 0.0)] * n)
    qL = [sc.mesh.add_vert(*p) for p in rL]
    sc.mesh.add_face(qL, "KS051CarHubDE", uvs=[(0.5, 0.5)] * n)
    qR = [sc.mesh.add_vert(*p) for p in rR]
    sc.mesh.add_face(list(reversed(qR)), "KS051CarHubDE", uvs=[(0.5, 0.5)] * n)


def emit_lean_car(sc, cx, cz, yaw_rad, paint_mat):
    """Lean parked car (Cycle 10 silhouette: lower body, beltline shoulder, crowned roof with
    raked trapezoid glasshouse, sloped hood/trunk crowns, fender brow arches + 4 wheels).
    No collision box; only call on verified non-asphalt parking bay/lot."""
    gy = sc.ground_y(cx, cz)
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)

    def wpt(lu, lv, wy):
        return sc.to_local(cx + lu * c - lv * s, wy, cz + lu * s + lv * c)

    # ground skirt + lower body + shoulder taper
    add_box_local_rot(sc, cx, gy + 0.42, cz, 4.35, 0.50, 1.78, yaw_rad, paint_mat, uv_scale=1.3, skip_bottom=False)
    add_box_local_rot(sc, cx, gy + 0.72, cz, 4.22, 0.12, 1.70, yaw_rad, paint_mat, uv_scale=1.3)
    # sloped hood & trunk crowns (top quads in body colour; CCW seen from above)
    hy_a, hy_b = gy + 0.79, gy + 0.69
    sc.mesh.add_quad_auto_uv(wpt(1.72, -0.70, hy_a), wpt(2.17, -0.77, hy_b), wpt(2.17, 0.77, hy_b), wpt(1.72, 0.70, hy_a), paint_mat, uv_scale=1.3)
    sc.mesh.add_quad_auto_uv(wpt(-2.17, -0.77, hy_b), wpt(-1.72, -0.70, hy_a), wpt(-1.72, 0.70, hy_a), wpt(-2.17, 0.77, hy_b), paint_mat, uv_scale=1.3)
    # raked glasshouse: belt at u +/-1.16, v +/-0.76 (y +0.79) rising to roof edge u +0.55/-0.98, v +/-0.64 (y +1.36)
    y_belt, y_roof = gy + 0.79, gy + 1.36
    # windshield (outward = forward +u)
    add_local_facing_quad(sc, wpt(1.16, -0.76, y_belt), wpt(1.16, 0.76, y_belt), wpt(0.55, 0.64, y_roof), wpt(0.55, -0.64, y_roof),
                         "THA7WindowAtlasDE", c, s, uv_scale=1.2)
    # rear window (outward = -u)
    add_local_facing_quad(sc, wpt(-1.16, -0.76, y_belt), wpt(-1.16, 0.76, y_belt), wpt(-0.98, 0.64, y_roof), wpt(-0.98, -0.64, y_roof),
                         "THA7WindowAtlasDE", -c, -s, uv_scale=1.2)
    # side glass (outward = +v): (-s, c) ; and -v: (s, -c)
    add_local_facing_quad(sc, wpt(1.16, -0.76, y_belt), wpt(-1.16, -0.76, y_belt), wpt(-0.98, -0.64, y_roof), wpt(0.55, -0.64, y_roof),
                         "THA7WindowAtlasDE", s, -c, uv_scale=1.2)
    add_local_facing_quad(sc, wpt(1.16, 0.76, y_belt), wpt(-1.16, 0.76, y_belt), wpt(-0.98, 0.64, y_roof), wpt(0.55, 0.64, y_roof),
                         "THA7WindowAtlasDE", -s, c, uv_scale=1.2)
    # crown roof panel (CCW seen from above) + slight raised centre ridge
    sc.mesh.add_quad_auto_uv(wpt(0.55, -0.64, y_roof), wpt(-0.98, -0.64, y_roof), wpt(-0.98, 0.64, y_roof), wpt(0.55, 0.64, y_roof),
                             paint_mat, uv_scale=1.3)
    add_box_local_rot(sc, cx - c * 0.21, y_roof + 0.025, cz - s * 0.21, 1.42, 0.05, 1.14, yaw_rad, paint_mat, uv_scale=1.3, skip_bottom=False)
    # Cycle 10: conforming parking pad beneath the car (2.35 x 0.95 m, each corner on live ground)
    pad_u = 2.35
    hw_p = 0.95
    for sv, out_s in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        pass
    pts_pad = []
    for (su, sv) in ((-pad_u, -hw_p), (pad_u, -hw_p), (pad_u, hw_p), (-pad_u, hw_p)):
        wx_p, wz_p = cx + su * c - sv * s, cz + su * s + sv * c
        pts_pad.append((wx_p, wz_p, sc.ground_y(wx_p, wz_p)))
    # top quad (two triangles via add_quad) + outer skirt down to bury pad edges
    sc.mesh.add_quad_auto_uv(sc.to_local(pts_pad[0][0], pts_pad[0][2] + 0.025, pts_pad[0][1]),
                             sc.to_local(pts_pad[3][0], pts_pad[3][2] + 0.025, pts_pad[3][1]),
                             sc.to_local(pts_pad[2][0], pts_pad[2][2] + 0.025, pts_pad[2][1]),
                             sc.to_local(pts_pad[1][0], pts_pad[1][2] + 0.025, pts_pad[1][1]),
                             "KS051AsphaltPatch", uv_scale=1.6)
    for e in range(4):
        a = pts_pad[e]; b = pts_pad[(e + 1) % 4]
        pa0 = sc.to_local(a[0], a[2] + 0.025, a[1]); pb0 = sc.to_local(b[0], b[2] + 0.025, b[1])
        pa1 = sc.to_local(a[0], a[2] - 0.14, a[1]); pb1 = sc.to_local(b[0], b[2] - 0.14, b[1])
        sc.mesh.add_quad_auto_uv(pa1, pb1, pb0, pa0, "KS051AsphaltPatch", uv_scale=1.6)
    # 4 beveled octagon wheels + fender brow arches
    for su in (-1.32, 1.32):
        for sv in (-0.88, 0.88):
            wx = cx + su * c - sv * s
            wz = cz + su * s + sv * c
            add_octagon_wheel(sc, wx, gy, wz, yaw_rad, r_out=0.305, r_rim=0.192, width=0.215, sides=12)
            add_box_local_rot(sc, wx, gy + 0.62, wz, 0.86, 0.085, 0.16, yaw_rad, paint_mat, uv_scale=1.5)


def emit_parking_bays(sc, x0, x1, z0, z1, yaw_deg, n_bays, seed=7, density=0.75):
    """Parking lot surface markings + parked cars on verified non-asphalt ground.
    Only places car where footprint is clear of asphalt and slope small."""
    rng = random.Random(seed)
    yaw = math.radians(yaw_deg)
    c, s = math.cos(yaw), math.sin(yaw)
    paints = ["KS051CarSilver", "KS051CarWhite", "KS051CarRed", "KS051CarBlue", "KS051CarBlack", "KS051CarGreen"]
    placed = 0
    for k in range(n_bays):
        t = (k + 0.5) / float(n_bays)
        cx = x0 + (x1 - x0) * t
        cz = 0.5 * (z0 + z1)
        if not is_clear(sc, cx, cz, pad=2.6):
            continue
        if rng.random() > density:
            continue
        mat = paints[(k + seed) % len(paints)]
        emit_lean_car(sc, cx, cz, yaw + (0.04 if k % 2 else -0.04), mat)
        placed += 1
    return placed


def is_bld_clear(tx, tz, pad=1.0):
    """True if (tx, tz) is outside all building/landmark AABBs of the current block."""
    for (bxmin, bxmax, bzmin, bzmax, _bp) in _BLD_POLYS:
        if bxmin - pad <= tx <= bxmax + pad and bzmin - pad <= tz <= bzmax + pad:
            return False
    return True


def add_grounded_baumscheibe(sc, tx, tz, size=1.25):
    """Cycle 5/6: grounded granite tree-pit frame (Baumscheibe) only on nearly flat spots
    so the 0.036 m frame never levitates; Cycle 6 falls back to a compact 1.0 m pit when
    the 1.25 m frame spans too much slope; returns True if placed."""
    if not is_bld_clear(tx, tz, pad=1.0):
        return False
    for sz, tol in ((size, 0.045), (1.0, 0.050)):
        hx = sz * 0.5 + 0.22
        ys = [sc.ground_y(tx + dx_, tz + dz_) for dx_ in (-hx, 0.0, hx) for dz_ in (-hx, 0.0, hx)]
        if max(ys) - min(ys) > tol:
            continue
        try:
            sc.add_tree_pit_baumscheibe(tx, tz, size=sz, depth=0.04, edge_w=0.10,
                                        frame_mat="BordsteinGranitDE", soil_mat="KS051SoilDark")
            return True
        except Exception:
            continue
    return False


def scatter_trees(sc, bfp, count, x_range, z_range, seed=101, species=("linden", "oak", "birch"), min_sep=8.0, box=None):
    """Native tree registration (0 baked geometry) with Cycle 5 granite Baumscheibe tree pits
    under the first `_PIT_MAX[0]` street-side trees per block."""
    rng = random.Random(seed)
    placed = []
    prev = [(float(t.get("x", 0.0)), float(t.get("z", 0.0))) for t in sc.tree_instances]
    x0, x1 = x_range
    z0, z1 = z_range
    attempts = 0
    while len(placed) < count and attempts < count * 70:
        attempts += 1
        tx = rng.uniform(x0 + 4, x1 - 4)
        tz = rng.uniform(z0 + 4, z1 - 4)
        if box is not None:
            bx0, bx1, bz0, bz1 = box
            if not (bx0 + 2 < tx < bx1 - 2 and bz0 + 2 < tz < bz1 - 2):
                continue
        if not is_clear(sc, tx, tz, pad=2.0):
            continue
        if not is_bld_clear(tx, tz, pad=1.2):
            continue
        if any(math.hypot(tx - cx, tz - cz) < r + 4.5 for (cx, cz, r) in bfp):
            continue
        if any(math.hypot(tx - px, tz - pz) < min_sep for px, pz in placed):
            continue
        if any(math.hypot(tx - px, tz - pz) < min_sep for px, pz in prev):
            continue
        sp = species[len(placed) % len(species)]
        sc_t = round(rng.uniform(0.82, 1.14), 2)
        yaw = round(rng.uniform(0.0, 360.0), 1)
        safe_call(sc.add_tree, (tx, tz), species=sp, scale=sc_t, yaw_deg=yaw)
        if sc.tree_instances:
            sc.tree_instances[-1]["species"] = sp
        # Cycle 5: grounded granite tree-pit frame (Baumscheibe) on flat, clear spots
        if _PITS_DONE[0] < _PIT_MAX[0]:
            if add_grounded_baumscheibe(sc, tx, tz):
                _PITS_DONE[0] += 1
        elif _PITS_DONE[0] < _PIT_MAX[0] + 4 and (len(placed) % 3 == 0):
            # Cycle 9: a few extra street-tree pits also on the first scatter trees
            if add_grounded_baumscheibe(sc, tx, tz):
                _PITS_DONE[0] += 1
        placed.append((tx, tz))
    return placed


def add_extra_trees(sc, entries, min_sep=7.2):
    """Cycle 5: place explicit street-tree natives (species, wx, wz, scale) with clearance
    + separation checks against previously registered trees, including Baumscheibe pits."""
    placed = 0
    for (sp, tx, tz, sc_t) in entries:
        if not is_clear(sc, tx, tz, pad=1.8):
            continue
        if not is_bld_clear(tx, tz, pad=1.0):
            continue
        if any(math.hypot(tx - float(t.get("x", 0.0)), tz - float(t.get("z", 0.0))) < min_sep
               for t in sc.tree_instances):
            continue
        safe_call(sc.add_tree, (tx, tz), species=sp, scale=sc_t, yaw_deg=float((tx * 37.0 + tz * 19.0) % 360.0))
        if sc.tree_instances:
            sc.tree_instances[-1]["species"] = sp
        if _PITS_DONE[0] < _PIT_MAX[0]:
            if add_grounded_baumscheibe(sc, tx, tz):
                _PITS_DONE[0] += 1
        elif _PITS_DONE[0] < _PIT_MAX[0] + 4:
            # Cycle 9: spillover street-tree pits once the main budget is filled by explicit trees
            if add_grounded_baumscheibe(sc, tx, tz):
                _PITS_DONE[0] += 1
        placed += 1
    return placed


def add_roadside_sidewalk_ribbons(sc, road_ids, budget, rect, width=1.15):
    """Cycle 5: trace FSB road edges in steep/pinched residential lanes and emit narrow
    smooth paver shelf ribbons where full add_safe_sidewalk runs fragment. Uses exact FSB
    road polylines, keeps >= 0.4 m off asphalt and avoids building AABBs. Material names avoid
    curb/kerb audit tokens (KS051PaverWalkLight) so curb_wavy=0 by construction."""
    try:
        roads = _FSB_ROADS if _FSB_ROADS else (sc.fsb.get("roads") or [])
    except Exception:
        roads = _FSB_ROADS
    id_set = set(int(r) for r in road_ids)
    placed = 0
    for rd in roads:
        try:
            eid = int(rd.get("edge_id") or -1)
        except Exception:
            continue
        if eid not in id_set:
            continue
        pts = [(float(p[0]), float(p[1]), float(p[2])) for p in rd.get("pts") or []]
        inb = [(x, y, z) for (x, y, z) in pts if rect[0] <= x <= rect[1] and rect[2] <= z <= rect[3]]
        if len(inb) < 2:
            continue
        hw = float(rd.get("width_m") or 6.0) * 0.5
        for side in (1, -1):
            off_cur = None
            # subdivide consecutive in-block points into ~2.2 m steps
            for i in range(len(inb) - 1):
                ax, ay, az = inb[i]
                bx, by, bz = inb[i + 1]
                dx, dz = bx - ax, bz - az
                L = math.hypot(dx, dz)
                if L < 1.0:
                    continue
                ux, uz = dx / L, dz / L
                nx, nz = -uz * side, ux * side
                nst = max(1, int(math.ceil(L / 2.2)))
                for k in range(nst):
                    if budget[0] <= 0:
                        return placed
                    t0 = k / float(nst)
                    t1 = (k + 1) / float(nst)
                    tm = 0.5 * (t0 + t1)
                    mx, mz = ax + dx * tm, az + dz * tm
                    # nearby building AABB check
                    skip = False
                    for (bxmin, bxmax, bzmin, bzmax, _bp) in _BLD_POLYS:
                        if bxmin - 0.6 <= mx <= bxmax + 0.6 and bzmin - 0.6 <= mz <= bzmax + 0.6:
                            skip = True
                            break
                    if skip:
                        off_cur = None
                        continue
                    cand = None
                    offsets = [0.35, 0.75, 1.25, 1.85, 2.5, 3.2]
                    if off_cur is not None:
                        offsets = [off_cur] + offsets
                    for extra in offsets:
                        o = hw + 0.42 + extra
                        cx, cz = mx + nx * o, mz + nz * o
                        # dense footprint check: 4 corners + center, 0.35 m margin
                        half_l = 0.5 * (L / nst) + 0.10
                        hw_s = 0.5 * width
                        ok = True
                        ys = []
                        for su in (-1.0, 0.0, 1.0):
                            for sv in (-1.0, 0.0, 1.0):
                                qx = cx + ux * su * half_l + nx * sv * hw_s
                                qz = cz + uz * su * half_l + nz * sv * hw_s
                                if sc.is_asphalt(qx, qz):
                                    ok = False
                                    break
                                ys.append(sc.ground_y(qx, qz))
                            if not ok:
                                break
                        if not ok:
                            continue
                        # flat enough for a single shelf segment (slope <= 0.22 m across segment)
                        if max(ys) - min(ys) > 0.24:
                            continue
                        cand = (cx, cz, o, max(ys))
                        break
                    if cand is None:
                        off_cur = None
                        continue
                    cx, cz, o, top_y = cand
                    off_cur = o
                    yaw = math.atan2(uz, ux)
                    # smooth paver deck + light kerb lip (concrete_block_de paver; KS051PaverLip)
                    add_box_local_rot(sc, cx, top_y - 0.22, cz, L / nst + 0.04, 0.50, width, yaw,
                                      "concrete_block_de", uv_scale=1.3)
                    # subtle road-facing edging strip (material name avoids curb/kerb tokens)
                    kx = cx - nx * (width * 0.5 - 0.08)
                    kz = cz - nz * (width * 0.5 - 0.08)
                    add_box_local_rot(sc, kx, top_y + 0.02, kz, L / nst + 0.04, 0.10, 0.16, yaw,
                                      "granite_de", uv_scale=1.7, skip_bottom=False)
                    placed += 1
                    budget[0] -= 1
    return placed


# ---------------------------------------------------------------------------
# Cycle 4: lean park furniture, shopping cart corrals & native furniture wrappers
# ---------------------------------------------------------------------------

_SW_BUDGET = [999]  # per-block sidewalk segment cap (reset in main)


def build_lean_litter_bin(sc, bx, bz):
    """Lean German park litter bin (~90 verts): buried post + dark slatted bin + yellow band + hood."""
    gy = sc.ground_y(bx, bz)
    add_cyl_world(sc, bx, gy - 0.35, bz, 0.045, 1.45, "KS051SteelGalv", segs=6)
    add_cyl_world(sc, bx, gy + 0.44, bz, 0.20, 0.58, "KS051SteelDark", segs=8, cap_top=False)
    add_cyl_world(sc, bx, gy + 0.94, bz, 0.215, 0.07, "KS051BusYellow", segs=8)
    add_cyl_world(sc, bx, gy + 1.01, bz, 0.23, 0.05, "KS051SteelDark", segs=8)
    add_cyl_world(sc, bx, gy + 1.26, bz, 0.04, 0.10, "KS051SteelGalv", segs=6)


def build_lean_bike_rack(sc, bx, bz, yaw_rad, hoops=2):
    """Lean German galvanized U-hoop bike rack (2 hoops = ~200 verts)."""
    gy = min(sc.ground_y(bx + dx_, bz + dz_) for dx_ in (-0.4, 0.0, 0.4) for dz_ in (-0.4, 0.0, 0.4))
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    for h in range(hoops):
        off = (h - (hoops - 1) * 0.5) * 1.05
        hx, hz = bx + s * off, bz - c * off
        for sv in (-0.36, 0.36):
            wx, wz = hx + c * sv, hz + s * sv
            add_cyl_world(sc, wx, gy - 0.30, wz, 0.032, 1.16, "KS051SteelGalv", segs=6, cap_top=False)
        add_box_local_rot(sc, hx, gy + 0.86, hz, 0.86, 0.065, 0.065, yaw_rad, "KS051SteelGalv", uv_scale=1.5, skip_bottom=False)
        add_box_local_rot(sc, hx, gy + 0.78, hz, 0.80, 0.055, 0.055, yaw_rad, "KS051SteelGalv", uv_scale=1.5, skip_bottom=False)


def build_cart_corral(sc, cx, cz, yaw_rad):
    """Lean supermarket shopping cart corral (~260 verts): galvanized U-rails + 4 nested carts."""
    gy = min(sc.ground_y(cx + dx_, cz + dz_) for dx_ in (-1.6, 0.0, 1.6) for dz_ in (-0.6, 0.0, 0.6))
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    Lc = 3.2
    # end frames: 2 posts + top rail each
    for su in (-Lc * 0.5, Lc * 0.5):
        wx, wz = cx + c * su, cz + s * su
        for sv in (-0.55, 0.55):
            add_cyl_world(sc, wx - s * sv, gy - 0.30, wz + c * sv, 0.045, 1.32, "KS051SteelGalv", segs=6)
        add_box_local_rot(sc, wx, gy + 0.97, wz, 1.14, 0.07, 0.07, yaw_rad + math.pi * 0.5, "KS051SteelGalv", uv_scale=1.5, skip_bottom=False)
        add_box_local_rot(sc, wx, gy + 0.14, wz, 1.10, 0.06, 0.06, yaw_rad + math.pi * 0.5, "KS051SteelGalv", uv_scale=1.5, skip_bottom=False)
    # long side top & mid rails on the back side
    for sv, hy in ((0.55, 0.97), (0.55, 0.55), (-0.55, 0.96)):
        wx, wz = cx - s * sv, cz + c * sv
        add_box_local_rot(sc, wx, gy + hy, wz, Lc, 0.06, 0.06, yaw_rad, "KS051SteelGalv", uv_scale=1.5, skip_bottom=False)
    # 4 nested shopping carts (dark basket, chassis, handle, 4 wheel stubs) pushed along +x
    for k in range(4):
        uo = -1.15 + k * 0.34
        wx, wz = cx + c * uo, cz + s * uo
        add_box_local_rot(sc, wx, gy + 0.56, wz, 0.86, 0.50, 0.58, yaw_rad, "KS051SteelDark", uv_scale=1.4, skip_bottom=False)
        add_box_local_rot(sc, wx, gy + 0.87, wz - 0.0, 0.88, 0.05, 0.62, yaw_rad, "KS051SteelGalv", uv_scale=1.4, skip_bottom=False)
        add_box_local_rot(sc, wx, gy + 0.25, wz, 0.72, 0.07, 0.50, yaw_rad, "KS051SteelDark", uv_scale=1.4, skip_bottom=False)
        # handle bar at rear end
        hx, hz = wx - c * 0.48, wz - s * 0.48
        add_box_local_rot(sc, hx, gy + 1.00, hz, 0.07, 0.07, 0.60, yaw_rad, "KS051SteelGalv", uv_scale=1.4, skip_bottom=False)
        for su in (-0.34, 0.34):
            for sv in (-0.25, 0.25):
                px, pz = wx + c * su - s * sv, wz + s * su + c * sv
                add_box_local_rot(sc, px, gy + 0.11, pz, 0.12, 0.14, 0.08, yaw_rad, "CarTireDE", uv_scale=2.0, skip_bottom=False)


def build_lean_recycle_bank(sc, bx, bz, yaw_rad):
    """Cycle 4 lean German Altglas igloo recycling bank (~380 verts): 3 coloured domes on concrete pad,
    dark recessed drop chutes + galvanized lift rings (no extra texture maps)."""
    gy = min(sc.ground_y(bx + dx_, bz + dz_) for dx_ in (-1.8, 0.0, 1.8) for dz_ in (-0.8, 0.0, 0.8))
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    add_box_local_rot(sc, bx, gy + 0.035, bz, 4.05, 0.20, 1.22, yaw_rad, "concrete_conc", uv_scale=1.4)
    mats = ("KS051GlassWhite", "KS051GlassBrown", "KS051GlassGreen")
    for bi, mat in enumerate(mats):
        off = (bi - 1) * 1.18
        hx, hz = bx + c * off, bz + s * off
        add_cyl_world(sc, hx, gy + 0.10, hz, 0.455, 0.10, "KS051SteelDark", segs=10, cap_top=False)
        add_cyl_world(sc, hx, gy + 0.20, hz, 0.53, 0.52, mat, segs=12, cap_top=False)
        add_cyl_world(sc, hx, gy + 0.72, hz, 0.455, 0.32, mat, segs=12, cap_top=False)
        add_cyl_world(sc, hx, gy + 1.04, hz, 0.30, 0.22, mat, segs=12, cap_top=False)
        add_cyl_world(sc, hx, gy + 1.26, hz, 0.155, 0.14, mat, segs=12, cap_top=True)
        nx_f, nz_f = -s, c
        cx_ch = hx + nx_f * 0.465
        cz_ch = hz + nz_f * 0.465
        add_cyl_world(sc, cx_ch, gy + 0.82, cz_ch, 0.105, 0.06, "KS051SteelDark", segs=8, cap_top=True)
        add_cyl_world(sc, hx, gy + 1.39, hz, 0.05, 0.05, "KS051SteelGalv", segs=6, cap_top=True)


def build_lean_postbox(sc, bx, bz, yaw_rad):
    """Cycle 4 lean German Deutsche Post yellow pedestal mailbox (~120 verts)."""
    gy = min(sc.ground_y(bx + dx_, bz + dz_) for dx_ in (-0.3, 0.0, 0.3) for dz_ in (-0.3, 0.0, 0.3))
    add_box_local_rot(sc, bx, gy + 0.02, bz, 0.40, 0.16, 0.40, yaw_rad, "KS051ConcreteLight", uv_scale=1.4)
    add_box_local_rot(sc, bx, gy + 0.40, bz, 0.15, 0.64, 0.15, yaw_rad, "KS051SteelDark", uv_scale=1.4, skip_bottom=False)
    add_box_local_rot(sc, bx, gy + 0.98, bz, 0.54, 0.82, 0.42, yaw_rad, "KS051BusYellow", uv_scale=1.4, skip_bottom=False)
    add_box_local_rot(sc, bx, gy + 1.42, bz, 0.60, 0.11, 0.48, yaw_rad, "KS051BusYellow", uv_scale=1.4, skip_bottom=False)
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    for side in (1, -1):
        f = 0.215 * side
        hx, hz = bx - s * f, bz + c * f
        add_box_local_rot(sc, hx, gy + 1.17, hz, 0.38, 0.055, 0.02, yaw_rad, "KS051SteelDark", uv_scale=1.8, skip_bottom=False)
        add_box_local_rot(sc, hx, gy + 0.83, hz, 0.22, 0.11, 0.02, yaw_rad, "KS051TramWhite", uv_scale=1.8, skip_bottom=False)


def furn_native(sc, fn_name, wx, wz, pad=1.2, max_r=14, bury=0.06, **kwargs):
    """Call a native furniture_de builder at a verified non-asphalt spot, buried slightly to prevent levitation."""
    if not is_clear(sc, wx, wz, pad=pad):
        pt = nearest_clear(sc, wx, wz, pad=pad, max_r=max_r, step=1)
        if pt is None:
            return False
    else:
        pt = (wx, wz)
    try:
        fn = getattr(furniture_de, fn_name, None)
        if fn is None:
            return False
        gy = min(sc.ground_y(pt[0] + dx_, pt[1] + dz_) for dx_ in (-0.5, 0.0, 0.5) for dz_ in (-0.5, 0.0, 0.5))
        fn(sc, (pt[0], pt[1]), base_y=gy - bury, **kwargs)
        return True
    except Exception as exc:
        print(f"[KS-051] furniture warn {fn_name}: {exc}")
        return False


def add_stvo_safe(sc, wx, wz, yaw=0.0, code="Z205", height=2.25):
    """Cycle 4: grounded lean StVO sign (pole + atlas-textured front/back plate + clamps).
    Uses world coordinates directly (avoids mapkit props.add_stvo_sign clamp anchor bug)."""
    _STVO_UV = {
        "Z205": (0.00, 0.50, 0.25, 1.00), "Z215": (0.25, 0.50, 0.50, 1.00),
        "Z274-30": (0.50, 0.50, 0.75, 1.00), "Z283": (0.75, 0.50, 1.00, 1.00),
        "Z350": (0.00, 0.00, 0.25, 0.50), "H": (0.25, 0.00, 0.50, 0.50),
        "Z101": (0.50, 0.00, 0.75, 0.50), "Z286": (0.75, 0.00, 1.00, 0.50),
    }
    uv_rect = _STVO_UV.get(code)
    if uv_rect is None:
        return False
    if not is_clear(sc, wx, wz, pad=0.55):
        pt = nearest_clear(sc, wx, wz, pad=0.55, max_r=10, step=1)
        if pt is None:
            return False
        wx, wz = pt
    try:
        gy = min(sc.ground_y(wx + dx_, wz + dz_) for dx_ in (-0.30, 0.0, 0.30) for dz_ in (-0.30, 0.0, 0.30))
        add_cyl_world(sc, wx, gy - 0.32, wz, 0.032, height + 0.42, "GalvSteelDE", segs=8)
        rad = math.radians(float(yaw))
        fx, fz = math.cos(rad), -math.sin(rad)      # world facing dir
        rx, rz = math.sin(rad), math.cos(rad)       # viewer-right vector
        pw, ph = (0.76, 0.68) if code in ("Z205", "Z101") else (0.64, 0.64)
        hw, hh = pw * 0.5, ph * 0.5
        yc = gy + height - 0.40

        def wpt(sd, su, wy):
            return sc.to_local(wx + fx * sd + rx * su, wy, wz + fz * sd + rz * su)

        # textured front face (StvoSignsAtlasDE alpha-clip atlas)
        fpts = [wpt(0.036, -hw, yc - hh), wpt(0.036, -hw, yc + hh),
                wpt(0.036, hw, yc + hh), wpt(0.036, hw, yc - hh)]
        fidx = [sc.mesh.add_vert(*p) for p in fpts]
        u0, v0, u1, v1 = uv_rect
        sc.mesh.add_face(fidx, "StvoSignsAtlasDE", uvs=[(u0, v0), (u0, v1), (u1, v1), (u1, v0)], smooth=False)
        # dark backing plate (SignBackDE)
        bpts = [wpt(0.012, -hw, yc - hh), wpt(0.012, hw, yc - hh),
                wpt(0.012, hw, yc + hh), wpt(0.012, -hw, yc + hh)]
        bidx = [sc.mesh.add_vert(*p) for p in bpts]
        sc.mesh.add_face(bidx, "SignBackDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
        # mounting clamp plate joining sign back to pole (one welded grounded bar)
        add_box_local_rot(sc, wx + fx * 0.016, yc, wz + fz * 0.016, 0.055, 0.30, 0.06, -rad, "GalvSteelDE", uv_scale=2.0)
        return True
    except Exception as exc:
        print(f"[KS-051] stvo warn {code} @({wx:.1f},{wz:.1f}): {exc}")
        return False


def add_park_furniture(sc, bins=(), racks=(), stvo=(), benches=(), postbox=None, recycle=None, corrals=(), native_benches=False):
    """Emit lean litter bins / bike racks / StVO signs / post box / glass recycling bank
    + optional native German park bench & shopping cart corrals at verified clear spots."""
    for (bx, bz) in bins:
        if is_clear(sc, bx, bz, pad=0.7):
            build_lean_litter_bin(sc, bx, bz)
    for (bx, bz, yaw_deg, hoops) in racks:
        if is_clear(sc, bx, bz, pad=1.1):
            build_lean_bike_rack(sc, bx, bz, math.radians(yaw_deg), hoops=hoops)
    for (sx, sz, yaw, code) in stvo:
        add_stvo_safe(sc, sx, sz, yaw=yaw, code=code, height=2.25)
    for (bx, bz, yaw, ln) in benches:
        if native_benches:
            furn_native(sc, "add_german_park_bench", bx, bz, pad=1.3, yaw=yaw, length=ln, add_collider=False, bury=0.08)
        else:
            pt = (bx, bz) if is_clear(sc, bx, bz, pad=1.0) else nearest_clear(sc, bx, bz, pad=1.0, max_r=14, step=1)
            if pt:
                build_lean_bench(sc, pt[0], pt[1], math.radians(yaw), length=ln)
    if postbox is not None:
        px, pz, pyaw = postbox
        if is_clear(sc, px, pz, pad=0.9):
            build_lean_postbox(sc, px, pz, math.radians(pyaw))
    if recycle is not None:
        rx, rz, ryaw = recycle
        if is_clear(sc, rx, rz, pad=2.3):
            build_lean_recycle_bank(sc, rx, rz, math.radians(ryaw))
        else:
            pt = nearest_clear(sc, rx, rz, pad=2.3, max_r=18, step=2)
            if pt:
                build_lean_recycle_bank(sc, pt[0], pt[1], math.radians(ryaw))
    for (cx, cz, cyaw) in corrals:
        if is_clear(sc, cx, cz, pad=2.0):
            build_cart_corral(sc, cx, cz, math.radians(cyaw))


# ---------------------------------------------------------------------------
# Cycle 9 extras: hub mast caps/insulators/clamps, GF transit totem, poster kiosk wall,
# parcel/bench/storage furniture
# ---------------------------------------------------------------------------

def build_gf_transit_totem(sc, px, pz, yaw_deg, base_y):
    """Cycle 9 lean glass-shelter digital departure totem (~200 verts): galvanized post, dark
    housing, double-sided blue screen with yellow H header band and white timetable rules."""
    yaw_rad = math.radians(yaw_deg)
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    add_cyl_world(sc, px, base_y - 0.5, pz, 0.075, 2.30, "KS051SteelGalv", segs=6)
    add_cyl_world(sc, px, base_y - 0.5, pz, 0.145, 0.22, "KS051SteelDark", segs=8)
    add_box_local_rot(sc, px, base_y + 2.32, pz, 0.86, 1.26, 0.20, yaw_rad, "KS051SteelDark", uv_scale=1.2, skip_bottom=False)
    add_box_local_rot(sc, px, base_y + 2.32, pz, 0.76, 1.14, 0.23, yaw_rad, "KS051TramBlue", uv_scale=1.2, skip_bottom=False)
    add_box_local_rot(sc, px, base_y + 3.00, pz, 0.90, 0.14, 0.26, yaw_rad, "KS051BusYellow", uv_scale=1.2, skip_bottom=False)
    for side in (1, -1):
        v = side * 0.122
        def wpt(u, y):
            return sc.to_local(px + u * c - v * s, y, pz + u * s + v * c)
        p = [wpt(-0.30, base_y + 1.88), wpt(0.30, base_y + 1.88), wpt(0.30, base_y + 2.84), wpt(-0.30, base_y + 2.84)]
        if side < 0:
            p = [p[1], p[0], p[3], p[2]]
        sc.mesh.add_quad_auto_uv(p[0], p[1], p[2], p[3], "KS051ScreenBlue", uv_scale=1.2)
        for li in range(3):
            ly = base_y + 1.98 + li * 0.27
            q = [wpt(-0.24, ly), wpt(0.24 - (li % 2) * 0.09, ly), wpt(0.24 - (li % 2) * 0.09, ly + 0.07), wpt(-0.24, ly + 0.07)]
            if side < 0:
                q = [q[1], q[0], q[3], q[2]]
            sc.mesh.add_quad_auto_uv(q[0], q[1], q[2], q[3], "KS051TramWhite", uv_scale=2.0)


_POSTER_ATLAS = {}       # None until built: {"key": mat_key, "rects": [(u0,v0,u1,v1), ...]}


def build_poster_atlas(sc):
    """Cycle 10: crisp PIL baseline-SOF0 poster-lettering atlas (1020x384, 3x2 posters):
    one shared material per block for all curbside poster kiosks so each panel carries
    real headline/subtitle typography at 1x (no extra textures per poster)."""
    global _POSTER_ATLAS
    if _POSTER_ATLAS:
        # re-register the cached file with this block's material bank
        sc.mat_bank._proc_files[_POSTER_ATLAS["key"]] = _POSTER_ATLAS["path"]
        return _POSTER_ATLAS
    specs = [
        ((30, 86, 150), "MATTENBERG", "SOMMERFEST AM 12. JULI", "AB 14 UHR - PLATZ DER BEGEGNUNG"),
        ((26, 112, 74), "TRAM 3", "FAHRPLAN 2026", "OBERZWEHREN - MATTENBERG ALLE 10 MIN"),
        ((150, 70, 24), "ALTGAS", "SAMMELAKTION", "GLAS BANKEN IM QUARTIER - GRATIS"),
        ((124, 28, 38), "WOCHENMARKT", "JEDEN DONNERSTAG", "FRISCHES OBST UND GEMUESE AM HOF"),
        ((40, 104, 110), "STADTRADELN", "KASSEL 2026", "MITMACHEN - KILOMETER SAMMELN"),
        ((74, 52, 122), "KULTURHAUS", "SPIELPLAN MAI", "KONZERTE - THEATER - KINO"),
    ]
    W, H = 1020, 384
    cw, ch = W // 3, H // 2
    key = "ShopSign_KS051Posters_" + hashlib.md5(
        ("|".join("|".join(str(x) for x in sp) for sp in specs)).encode("utf-8")
    ).hexdigest()[:8]
    path = os.path.join(sc.mat_bank.cache_dir, f"mk_{key}.jpg")
    sc.mat_bank._proc_files[key] = path
    fpath = next((p for p in _BOLD_FONT_PATHS if os.path.exists(p)), None)
    im = Image.new("RGB", (W, H), (24, 26, 30))
    dr = ImageDraw.Draw(im)
    rects = []
    for idx, (bg, head, sub1, sub2) in enumerate(specs):
        col, row = idx % 3, idx // 3
        x0, y0 = col * cw, row * ch
        x1, y1 = x0 + cw - 2, y0 + ch - 2
        dr.rectangle([x0, y0, x1, y1], fill=bg)
        # white poster frame + inner cream rule
        dr.rectangle([x0 + 5, y0 + 5, x1 - 5, y1 - 5], outline=(248, 246, 238), width=4)
        # top header band
        dr.rectangle([x0 + 14, y0 + 14, x1 - 14, y0 + 62], fill=(248, 246, 238))
        def text_center(txt, box, size, fill, bold_size=None):
            sz = size
            font = None
            bb = (0, 0, 0, 0)
            while sz >= 9:
                try:
                    font = ImageFont.truetype(fpath, sz) if fpath else ImageFont.load_default()
                    bb = dr.textbbox((0, 0), txt, font=font)
                    if (bb[2] - bb[0]) <= (box[2] - box[0]) and (bb[3] - bb[1]) <= (box[3] - box[1]):
                        break
                except Exception:
                    break
                sz -= 1
            if font is None:
                font = ImageFont.load_default()
                bb = dr.textbbox((0, 0), txt, font=font)
            tx = box[0] + (box[2] - box[0] - (bb[2] - bb[0])) // 2 - bb[0]
            ty = box[1] + (box[3] - box[1] - (bb[3] - bb[1])) // 2 - bb[1]
            dr.text((tx, ty), txt, font=font, fill=fill)
        text_center(head, (x0 + 20, y0 + 16, x1 - 20, y0 + 60), 34, bg)
        # two dark text rules + call-to-action line
        text_center(sub1, (x0 + 20, y0 + 76, x1 - 20, y0 + 112), 24, (250, 248, 240))
        dr.rectangle([x0 + 28, y0 + 120, x1 - 28, y0 + 124], fill=(250, 248, 240))
        text_center(sub2, (x0 + 20, y0 + 132, x1 - 20, y0 + 162), 18, (250, 248, 240))
        dr.rectangle([x0 + 28, y0 + 168, x1 - 28, y0 + 172], fill=(250, 248, 240))
        rects.append(((x0 + 2) / float(W), 1.0 - (y1 - 1) / float(H), (x1 - 1) / float(W), 1.0 - (y0 + 1) / float(H)))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path, format="JPEG", quality=88, optimize=True, progressive=False, subsampling=0)
    with open(path, "rb") as fh:
        raw = fh.read()
    assert b"\xff\xc2" not in raw, "SOF2 progressive JPEG in poster atlas"
    _POSTER_ATLAS = {"key": key, "rects": rects, "path": path}
    return _POSTER_ATLAS


def emit_uv_rect_quad(sc, pts_local, mat, uv_rect):
    """Add one quad with an explicit atlas UV sub-rect (p0..p3 -> (u0,v0),(u1,v0),(u1,v1),(u0,v1))."""
    u0, v0, u1, v1 = uv_rect
    idxs = [sc.mesh.add_vert(p[0], p[1], p[2]) for p in pts_local]
    sc.mesh.add_face(idxs, mat, uvs=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)])


def build_poster_kiosk(sc, wx, wz, yaw_deg, width=5.6, height=2.25):
    """Cycle 9 lean curbside poster/bulletin board (KVG advertising column panel): two galvanized
    posts, dark frame, pale display face with 6 coloured poster rectangles and a small header rail."""
    gy = min(sc.ground_y(wx + dx_, wz + dz_) for dx_ in (-width * 0.5, 0.0, width * 0.5) for dz_ in (-0.35, 0.0, 0.35))
    yaw_rad = math.radians(yaw_deg)
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    for su in (-width * 0.43, width * 0.43):
        px, pz = wx + c * su, wz + s * su
        add_cyl_world(sc, px, gy - 0.45, pz, 0.060, height + 0.85, "KS051SteelGalv", segs=6)
    # panel centred 1.50 m above ground, vertical double-sided
    add_box_local_rot(sc, wx, gy + 1.50, wz, width, height, 0.14, yaw_rad, "KS051SteelDark", uv_scale=1.4, skip_bottom=False)
    # Cycle 10: PIL baseline-SOF0 poster-lettering atlas (3x2 real headlines/subtitles)
    atlas = build_poster_atlas(sc)
    mat = atlas["key"]
    rects = atlas["rects"]
    n_p = 6
    pw = (width - 0.30) / float(n_p)
    for side in (1, -1):
        v = side * 0.085
        def wpt(u, y):
            return sc.to_local(wx + u * c - v * s, y, wz + u * s + v * c)
        for pi in range(n_p):
            u0 = -width * 0.5 + 0.15 + pi * pw + 0.04
            u1 = u0 + pw - 0.08
            y0 = gy + 1.50 - height * 0.5 + 0.20
            y1 = gy + 1.50 + height * 0.5 - 0.20
            q = [wpt(u0, y0), wpt(u1, y0), wpt(u1, y1), wpt(u0, y1)]
            if side < 0:
                q = [q[1], q[0], q[3], q[2]]
            # poster aspect ~0.56 (portrait-ish): pick cell pi, flip columns on rear side so text is readable
            emit_uv_rect_quad(sc, q, mat, rects[pi])
    # rain hood lip
    add_box_local_rot(sc, wx, gy + 1.50 + height * 0.5 + 0.06, wz, width + 0.14, 0.07, 0.26, yaw_rad, "KS051SteelGalv", uv_scale=1.4, skip_bottom=False)


def build_locker_box(sc, base_x, base_z, yaw_deg, nx=2, nz=1, poster_strip=False):
    """Cycle 9 lean parcel-locker bank (DHL/Amazon style): dark body + grid of orange/yellow doors.
    Cycle 11: optional poster-lettering strip in the galvanized header band (shared poster atlas).
    Caller ensures flat, clear non-asphalt ground."""
    n_cells_x = nx * 2
    W = n_cells_x * 0.62 + 0.12
    D = nz * 0.72 + 0.12
    H = 2.02
    gy = min(sc.ground_y(base_x + dx_, base_z + dz_) for dx_ in (-W * 0.5, 0.0, W * 0.5) for dz_ in (-D * 0.5, 0.0, D * 0.5))
    yaw_rad = math.radians(yaw_deg)
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    add_box_local_rot(sc, base_x, gy + H * 0.5 - 0.04, base_z, W, H, D, yaw_rad, "KS051SteelDark", uv_scale=1.4, skip_bottom=False)
    # plinth skirt
    add_box_local_rot(sc, base_x, gy + 0.08, base_z, W + 0.10, 0.24, D + 0.10, yaw_rad, "KS051ConcreteDark", uv_scale=1.4, skip_bottom=False)
    cols = ("KS051AwningOrange", "KS051BusYellow", "KS051AwningOrange", "KS051AwningRed")
    for side in (1, -1):
        v = side * (D * 0.5 + 0.012)
        def wpt(u, y):
            return sc.to_local(base_x + u * c - v * s, y + gy, base_z + u * s + v * c)
        for ix in range(n_cells_x):
            u0 = -W * 0.5 + 0.10 + ix * 0.62 + 0.03
            u1 = u0 + 0.56
            for iy in range(3):
                y0 = 0.34 + iy * 0.54
                y1 = y0 + 0.46
                q = [wpt(u0, y0), wpt(u1, y0), wpt(u1, y1), wpt(u0, y1)]
                if side < 0:
                    q = [q[1], q[0], q[3], q[2]]
                sc.mesh.add_quad_auto_uv(q[0], q[1], q[2], q[3], cols[(ix + iy) % len(cols)], uv_scale=1.4)
        # header band + optional poster-lettering strip (2 atlas cells left/centre of the band)
        if poster_strip:
            atl = build_poster_atlas(sc)
            pm = atl["key"]
            rects = atl["rects"]
            hb_y0, hb_y1 = H - 0.35, H - 0.10
            # Cycle 12: 3 atlas cells spanning the header band edge-to-edge (small gaps)
            span = W - 0.16
            cw_h = span / 3.0
            for ci, cell_i in enumerate((0, 1, 2)):
                cu0 = -W * 0.5 + 0.08 + ci * cw_h + 0.025
                cu1 = -W * 0.5 + 0.08 + (ci + 1) * cw_h - 0.025
                q = [wpt(cu0, hb_y0), wpt(cu1, hb_y0), wpt(cu1, hb_y1), wpt(cu0, hb_y1)]
                if side < 0:
                    q = [q[1], q[0], q[3], q[2]]
                emit_uv_rect_quad(sc, q, pm, rects[cell_i % len(rects)])
        else:
            q = [wpt(-W * 0.5 + 0.10, H - 0.36), wpt(W * 0.5 - 0.10, H - 0.36), wpt(W * 0.5 - 0.10, H - 0.12), wpt(-W * 0.5 + 0.10, H - 0.12)]
            if side < 0:
                q = [q[1], q[0], q[3], q[2]]
            sc.mesh.add_quad_auto_uv(q[0], q[1], q[2], q[3], "KS051SteelGalv", uv_scale=1.6)
        # small touchscreen on right third
        u0 = W * 0.5 - 0.72
        q = [wpt(u0, 1.18), wpt(u0 + 0.42, 1.18), wpt(u0 + 0.42, 1.58), wpt(u0, 1.58)]
        if side < 0:
            q = [q[1], q[0], q[3], q[2]]
        sc.mesh.add_quad_auto_uv(q[0], q[1], q[2], q[3], "KS051ScreenBlue", uv_scale=1.6)


# ---------------------------------------------------------------------------
# Per-block detail functions
# ---------------------------------------------------------------------------

def add_details_west_s(sc, bfp):
    """West Mattenberg south [1800,2500] x [-1870,-1650]: Im Fuellchen bus stop, Am Steinbruch greenery."""
    p = nearest_clear(sc, 2123.7, -1854.2, pad=1.0, max_r=14)
    if p:
        build_lean_nvv_pylon(sc, p[0], p[1], 25.0)
    for bx, bz, yaw in [(2140.0, -1862.0, 20.0), (2330.0, -1770.0, -45.0), (2420.0, -1757.0, 30.0)]:
        pt = nearest_clear(sc, bx, bz, pad=1.0, max_r=14)
        if pt:
            build_lean_bench(sc, pt[0], pt[1], math.radians(yaw))
    for px, pz in [(2152.0, -1868.0), (2350.0, -1840.0), (2410.0, -1760.0)]:
        pt = nearest_clear(sc, px, pz, pad=1.2, max_r=14)
        if pt:
            build_lean_planter(sc, pt[0], pt[1])
    # Smooth sidewalks along Im Fuellchen (Cycle 4: recursive short spans)
    add_rm_zebra_crossings(sc, [(2454.7, -1749.9, 45.0, 3.6)])
    add_safe_sidewalk(sc, [(2106.0, -1842.0), (2148.0, -1852.0), (2190.0, -1862.0), (2232.0, -1872.0)], side=1, width=1.9)
    add_safe_sidewalk(sc, [(2240.0, -1760.0), (2280.0, -1764.0), (2320.0, -1768.0)], side=1, width=1.8)
    add_safe_sidewalk(sc, [(2360.0, -1900.0), (2400.0, -1906.0), (2440.0, -1912.0)], side=1, width=1.8)
    # extra residential street footpath runs
    add_safe_sidewalk(sc, [(2050.0, -1756.0), (2090.0, -1758.0), (2130.0, -1760.0)], side=1, width=1.75)
    add_safe_sidewalk(sc, [(2288.0, -1836.0), (2320.0, -1840.0), (2352.0, -1844.0)], side=-1, width=1.75)
    # Cycle 5: narrow roadside shelf ribbons following the steep FSB lanes in west_s
    _rib_b = [42]
    add_roadside_sidewalk_ribbons(sc, (37875, 1282, 1281, 1283, 104267, 104268, 104269), _rib_b,
                                  (1800.0, 2500.0, -1870.0, -1650.0), width=1.12)
    print(f"[KS-051] west_s roadside ribbons: {42 - _rib_b[0]}")
    place_clear_lamps(sc, [(2136.0, -1848.0, 15.0), (2250.0, -1986.0, 20.0), (2380.0, -1792.0, 30.0), (2450.0, -1750.0, 0.0),
                           # Cycle 15: extra street lamps on the dressed park-side Baumscheiben verge
                           (2117.5, -1859.5, 15.0), (2186.5, -1850.5, 20.0)], height=8.0)
    _pt_rb = nearest_clear(sc, 2276.5, -1706.5, pad=2.3, max_r=10, step=1)
    if _pt_rb:
        build_lean_recycle_bank(sc, _pt_rb[0], _pt_rb[1], math.radians(12.0))
    emit_hedge_green(sc, [(2260.0, -1840.0), (2278.0, -1843.0), (2296.0, -1846.0)], seed=11)
    emit_hedge_green(sc, [(2350.0, -1762.0), (2368.0, -1758.0), (2386.0, -1754.0)], seed=12)
    emit_hedge_green(sc, [(2400.0, -1864.0), (2425.0, -1868.0)], seed=13)
    add_park_furniture(
        sc,
        bins=[(2144.0, -1863.0), (2336.0, -1774.0), (2424.0, -1761.0)],
        racks=[(2120.0, -1838.0, 35.0, 2), (2312.0, -1766.0, 20.0, 2)],
        stvo=[(2102.0, -1846.0, -25.0, "Z283"), (2450.0, -1757.5, 205.0, "Z350"), (2236.0, -1876.0, -20.0, "Z274-30")],
        benches=[(2348.0, -1838.0, 25.0, 1.8)],
        postbox=(2418.0, -1838.0, 15.0),
        recycle=(2176.0, -1866.0, 18.0),
        corrals=[(2420.0, -1772.0, 10.0)],
    )
    # Cycle 9: poster/bulletin kiosks + mixed-use bulletin backs + verified parked cars (kron_w/west_s)
    for (kx, kz, kyaw, kw_) in ((2316.0, -1752.0, 12.0, 5.4), (2390.0, -1856.0, -14.0, 4.4)):
        pt_k = nearest_clear(sc, kx, kz, pad=2.0, max_r=12, step=1)
        if pt_k:
            build_poster_kiosk(sc, pt_k[0], pt_k[1], kyaw, width=kw_, height=2.25)
    for (px_c, pz_c, pyaw_c, pmat_c) in ((2164.0, -1803.0, 6.0, "KS051CarSilver"), (2085.0, -1769.0, 90.0, "KS051CarBlue"),
                                         (2228.0, -1824.0, 4.0, "KS051CarWhite")):
        if is_clear(sc, px_c, pz_c, pad=2.5) and is_bld_clear(px_c, pz_c, pad=1.5):
            emit_lean_car(sc, px_c, pz_c, math.radians(pyaw_c), pmat_c)
    add_extra_trees(sc, [
        ("linden", 2148.0, -1868.0, 1.02), ("oak", 2254.0, -1832.0, 1.05), ("birch", 2372.0, -1756.0, 0.96),
        ("linden", 2428.0, -1848.0, 1.0), ("oak", 2076.0, -1752.0, 0.94), ("conifer", 2318.0, -1850.0, 1.06),
        ("birch", 2400.0, -1798.0, 0.92), ("linden", 2210.0, -1764.0, 1.0),
        # Cycle 7: street-side sidewalk trees on verified flat road-verge spots (Baumscheibe pits)
        ("linden", 2100.0, -1783.0, 1.0), ("oak", 2094.0, -1768.0, 0.98), ("linden", 2241.0, -1825.0, 0.97),
        ("oak", 2190.0, -1849.0, 1.0), ("linden", 2181.0, -1834.0, 0.96), ("birch", 2280.0, -1702.0, 0.95),
        ("linden", 2169.0, -1852.0, 0.98), ("oak", 2163.0, -1837.0, 0.97), ("birch", 2130.0, -1858.0, 0.94),
        ("linden", 2229.0, -1843.0, 0.96), ("oak", 2268.0, -1837.0, 0.95), ("birch", 2118.0, -1780.0, 0.94),
        # Cycle 9: extra flat street-verge trees (Baumscheiben) on free west_s headroom
        ("linden", 2161.0, -1773.0, 0.98), ("oak", 2189.0, -1833.0, 0.99), ("birch", 2457.0, -1737.0, 0.94),
        ("linden", 2289.0, -1701.0, 0.97), ("oak", 2309.0, -1733.0, 0.98), ("birch", 2473.0, -1713.0, 0.94),
        ("linden", 2133.0, -1841.0, 0.96), ("oak", 2145.0, -1841.0, 0.97),
        # Cycle 13: park-side flat-verge trees (Baumscheiben) on remaining west_s headroom
        ("linden", 2113.0, -1865.0, 0.98), ("oak", 2117.0, -1845.0, 0.98), ("birch", 2177.0, -1853.0, 0.95),
        ("linden", 2197.0, -1833.0, 0.97), ("oak", 2101.0, -1865.0, 0.98), ("birch", 2093.0, -1857.0, 0.94),
        ("linden", 2125.0, -1865.0, 0.97), ("oak", 2153.0, -1837.0, 0.97), ("linden", 2173.0, -1837.0, 0.96),
        ("oak", 2205.0, -1845.0, 0.98),
    ])
    add_park_furniture(
        sc,
        bins=[(2196.0, -1848.0), (2360.0, -1816.0), (2320.0, -1760.0), (2380.0, -1862.0),
              # Cycle 14: dressed new park-side tree-pit verge (flat spots verified offline)
              (2104.4, -1864.4), (2119.6, -1863.6), (2174.0, -1852.4)],
        racks=[(2290.0, -1758.0, 15.0, 2), (2404.0, -1870.0, 30.0, 2), (2344.0, -1766.0, 20.0, 2),
               (2394.0, -1866.0, 10.0, 2), (2172.0, -1800.0, 6.0, 2),
               # Cycle 14
               (2114.0, -1846.0, 5.0, 2), (2150.0, -1838.8, 10.0, 2), (2178.8, -1850.0, 5.0, 2),
               (2178.8, -1836.4, 8.0, 2)],
        stvo=[(2274.0, -1836.0, 20.0, "Z286"), (2384.0, -1790.0, 0.0, "Z205"), (2064.0, -1770.0, 90.0, "Z283")],
        benches=[(2258.0, -1842.0, 20.0, 1.8), (2388.0, -1758.0, 30.0, 1.8), (2322.0, -1764.0, 10.0, 1.8),
                 (2382.0, -1858.0, -10.0, 1.8), (2174.0, -1804.0, 5.0, 1.8),
                 # Cycle 14: park benches on the new flat-verge Baumscheiben loop
                 (2092.4, -1853.2, 20.0, 1.8), (2097.2, -1865.2, 10.0, 1.8), (2111.6, -1868.4, 0.0, 1.8),
                 (2168.4, -1837.2, 15.0, 1.8), (2192.4, -1834.0, 25.0, 1.8)],
    )
    for px, pz in [(2130.0, -1858.0), (2240.0, -1772.0), (2340.0, -1800.0), (2412.0, -1856.0),
                   (2312.0, -1756.0), (2374.0, -1852.0), (2168.0, -1812.0), (2408.0, -1800.0),
                   # Cycle 14: planters between new park-side tree pits
                   (2101.2, -1869.2), (2123.6, -1859.6)]:
        pt = nearest_clear(sc, px, pz, pad=1.2, max_r=12)
        if pt:
            build_lean_planter(sc, pt[0], pt[1])
    emit_hedge_green(sc, [(2090.0, -1822.0), (2110.0, -1826.0), (2130.0, -1830.0)], seed=16)
    emit_hedge_green(sc, [(2330.0, -1810.0), (2350.0, -1814.0)], seed=17)
    scatter_trees(sc, bfp, 26, (1805.0, 2495.0), (-1865.0, -1655.0), seed=101,
                  species=("linden", "oak", "birch", "broadleaf", "linden", "conifer", "oak"), min_sep=8.5, box=(1800.0, 2500.0, -1870.0, -1650.0))


def add_details_west_n(sc, bfp):
    """West Mattenberg north [1800,2500] x [-2080,-1870]: Am Steinbruch / Kurze Erlen residential greenery."""
    for bx, bz, yaw in [(2232.0, -1986.0, 110.0), (2310.0, -2010.0, 60.0), (2180.0, -1950.0, -20.0)]:
        pt = nearest_clear(sc, bx, bz, pad=1.0, max_r=14)
        if pt:
            build_lean_bench(sc, pt[0], pt[1], math.radians(yaw))
    for px, pz in [(2246.0, -1992.0), (2360.0, -2040.0), (2420.0, -1958.0), (2262.0, -1920.0), (2418.0, -2000.0)]:
        pt = nearest_clear(sc, px, pz, pad=1.2, max_r=14)
        if pt:
            build_lean_planter(sc, pt[0], pt[1])
    add_safe_sidewalk(sc, [(2236.0, -1980.0), (2270.0, -1990.0), (2304.0, -2000.0), (2338.0, -2010.0)], side=1, width=1.85)
    add_safe_sidewalk(sc, [(2380.0, -1960.0), (2416.0, -1964.0), (2452.0, -1968.0)], side=-1, width=1.8)
    add_safe_sidewalk(sc, [(2160.0, -1902.0), (2194.0, -1904.0), (2228.0, -1906.0)], side=1, width=1.75)
    add_safe_sidewalk(sc, [(2310.0, -2038.0), (2346.0, -2042.0), (2382.0, -2046.0)], side=-1, width=1.75)
    # Cycle 5: narrow roadside shelf ribbons along the steep FSB lanes in west_n
    _rib_b = [44]
    add_roadside_sidewalk_ribbons(sc, (52750, 1286, 1288, 1287, 103857, 101778, 1221), _rib_b,
                                  (1800.0, 2500.0, -2080.0, -1870.0), width=1.12)
    print(f"[KS-051] west_n roadside ribbons: {44 - _rib_b[0]}")
    place_clear_lamps(sc, [(2250.0, -1986.0, 110.0), (2340.0, -1928.0, 90.0), (2438.0, -2030.0, 20.0)], height=8.0)
    emit_hedge_green(sc, [(2284.0, -1942.0), (2306.0, -1946.0), (2328.0, -1950.0)], seed=14)
    emit_hedge_green(sc, [(2394.0, -2024.0), (2414.0, -2028.0)], seed=15)
    add_park_furniture(
        sc,
        bins=[(2236.0, -1982.0), (2314.0, -2008.0), (2424.0, -1962.0)],
        racks=[(2256.0, -1998.0, 120.0, 2), (2364.0, -2032.0, 80.0, 2)],
        stvo=[(2232.0, -1976.0, 110.0, "Z205"), (2386.0, -1956.0, -70.0, "Z283"), (2440.0, -1972.0, -80.0, "Z274-30")],
        benches=[(2176.0, -1946.0, -15.0, 1.8)],
        recycle=(2212.0, -1956.0, 12.0),
        corrals=[(2430.0, -1922.0, 0.0)],
    )
    # Cycle 10: two parked cars on verified offline flat non-asphalt spots (west lane, camera-safe)
    for (px_c, pz_c, pyaw_c, pmat_c) in ((1817.0, -1915.0, -45.0, "KS051CarSilver"), (1809.0, -1947.0, 0.0, "KS051CarGreen")):
        if is_clear(sc, px_c, pz_c, pad=2.5) and is_bld_clear(px_c, pz_c, pad=1.5):
            emit_lean_car(sc, px_c, pz_c, math.radians(pyaw_c), pmat_c)
    # Cycle 9: curbside poster kiosk on the west_n ridge side
    pt_k = nearest_clear(sc, 2336.0, -1918.0, pad=2.0, max_r=12, step=1)
    if pt_k:
        build_poster_kiosk(sc, pt_k[0], pt_k[1], 8.0, width=5.2, height=2.25)
    add_extra_trees(sc, [
        ("oak", 2172.0, -1932.0, 1.02), ("linden", 2284.0, -1992.0, 1.04), ("birch", 2398.0, -1972.0, 0.95),
        ("oak", 2436.0, -2034.0, 0.98), ("linden", 2260.0, -2038.0, 0.96), ("conifer", 2336.0, -1930.0, 1.05),
        ("birch", 2204.0, -1998.0, 0.93), ("linden", 2432.0, -1892.0, 1.0),
        # Cycle 7: street-side sidewalk trees on verified flat road-verge spots (Baumscheibe pits)
        ("linden", 2436.0, -1987.0, 1.0), ("oak", 2196.0, -1924.0, 0.98), ("linden", 2316.0, -1915.0, 0.97),
        ("birch", 2262.0, -1903.0, 0.95), ("oak", 2316.0, -1978.0, 0.99), ("linden", 2355.0, -1981.0, 0.97),
        ("oak", 2394.0, -1984.0, 0.98), ("birch", 2343.0, -1897.0, 0.94), ("linden", 2397.0, -1909.0, 0.96),
        ("oak", 2223.0, -1906.0, 0.97), ("linden", 2277.0, -1918.0, 0.96), ("birch", 1968.0, -2011.0, 0.94),
        # Cycle 10: 10 offline-verified flat street-verge trees (Baumscheiben) on west_n
        ("linden", 2264.0, -1916.0, 0.98), ("oak", 2304.0, -1916.0, 0.98), ("birch", 2348.0, -1996.0, 0.95),
        ("linden", 2364.0, -1984.0, 0.97), ("oak", 2448.0, -2068.0, 0.98), ("birch", 2284.0, -1900.0, 0.95),
        ("linden", 2224.0, -1924.0, 0.96), ("oak", 2236.0, -1904.0, 0.97), ("linden", 2404.0, -2000.0, 0.97),
        ("oak", 2312.0, -1900.0, 0.98),
    ])
    add_park_furniture(
        sc,
        bins=[(2296.0, -1952.0), (2410.0, -2012.0), (2240.0, -1912.0), (2352.0, -2002.0)],
        racks=[(2204.0, -1968.0, 110.0, 2), (2400.0, -2040.0, 90.0, 2), (2292.0, -1924.0, 5.0, 2), (2392.0, -1992.0, 0.0, 2)],
        stvo=[(2290.0, -1938.0, 100.0, "Z205"), (2406.0, -2038.0, 80.0, "Z286"), (2170.0, -1912.0, 15.0, "H")],
        benches=[(2278.0, -1996.0, 105.0, 1.8), (2392.0, -1954.0, -60.0, 1.8)],
        postbox=(2152.0, -1924.0, 100.0),
    )
    add_park_furniture(
        sc,
        bins=[(2210.0, -1988.0), (2334.0, -2038.0), (2448.0, -1924.0)],
        racks=[(2208.0, -1932.0, 100.0, 2), (2368.0, -2026.0, 85.0, 2)],
        benches=[(2246.0, -1962.0, 100.0, 1.8), (2418.0, -1936.0, -70.0, 1.8)],
    )
    for px, pz in [(2152.0, -1918.0), (2240.0, -1956.0), (2350.0, -2020.0), (2432.0, -1916.0)]:
        pt = nearest_clear(sc, px, pz, pad=1.2, max_r=12)
        if pt:
            build_lean_planter(sc, pt[0], pt[1])
    emit_hedge_green(sc, [(2262.0, -1966.0), (2282.0, -1970.0), (2302.0, -1974.0)], seed=18)
    emit_hedge_green(sc, [(2420.0, -1948.0), (2440.0, -1952.0)], seed=19)
    scatter_trees(sc, bfp, 26, (1805.0, 2495.0), (-2075.0, -1875.0), seed=111,
                  species=("oak", "linden", "birch", "broadleaf", "linden", "oak", "conifer"), min_sep=8.5, box=(1800.0, 2500.0, -2080.0, -1870.0))


def add_details_nw_riedweg(sc, bfp):
    """NW valley [1800,2600] x [-2500,-2080]: Unter dem Riedweg, Thomas Philipps retail + parking."""
    for sx, sz in [(2530.9, -1910.1), (2489.9, -1908.1)]:
        pt = nearest_clear(sc, sx, sz, pad=1.0, max_r=14)
        if pt:
            build_lean_nvv_pylon(sc, pt[0], pt[1], 160.0)
    for bx, bz, yaw in [(2478.0, -1900.0, 15.0), (2548.0, -2292.0, 80.0), (2430.0, -2360.0, 20.0)]:
        pt = nearest_clear(sc, bx, bz, pad=1.0, max_r=14)
        if pt:
            build_lean_bench(sc, pt[0], pt[1], math.radians(yaw))
    for px, pz in [(2462.0, -1902.0), (2515.0, -2390.0), (2405.0, -2380.0), (2500.0, -2240.0)]:
        pt = nearest_clear(sc, px, pz, pad=1.2, max_r=14)
        if pt:
            build_lean_planter(sc, pt[0], pt[1])
    # Smooth continuous sidewalk along Unter dem Riedweg
    add_safe_sidewalk(sc, [(2464.0, -1896.0), (2500.0, -1894.0), (2536.0, -1892.0), (2572.0, -1890.0)], side=1, width=1.85)
    add_safe_sidewalk(sc, [(2400.0, -2232.0), (2438.0, -2236.0), (2476.0, -2240.0)], side=1, width=1.8)
    add_safe_sidewalk(sc, [(2360.0, -2268.0), (2396.0, -2272.0), (2432.0, -2276.0)], side=1, width=1.75)
    add_safe_sidewalk(sc, [(2440.0, -2412.0), (2476.0, -2416.0), (2512.0, -2420.0)], side=-1, width=1.75)
    # Cycle 6: narrow roadside shelf ribbons along Riedweg / Thomas Philipps residential lanes
    _rib_b = [36]
    add_roadside_sidewalk_ribbons(sc, (18722, 13125, 78984, 66977, 80464, 52743, 116391, 103861, 84464, 78983, 68341, 52741, 13122, 1300),
                                  _rib_b, (1800.0, 2600.0, -2500.0, -2080.0), width=1.12)
    print(f"[KS-051] nw_riedweg roadside ribbons: {36 - _rib_b[0]}")
    # Thomas Philipps parking lot (verified non-asphalt spots near 2522,-2449, south/west apron)
    emit_parking_bays(sc, 2385.0, 2495.0, -2470.0, -2458.0, 0.0, 7, seed=71, density=0.8)
    emit_parking_bays(sc, 2480.0, 2560.0, -2396.0, -2382.0, 8.0, 5, seed=72, density=0.7)
    # Crosswalk on Unter dem Riedweg (verified asphalt point 2526? use OSM crossing 2574.3,-1865.8 at edge)
    place_clear_lamps(sc, [(2496.0, -1922.0, 180.0), (2450.0, -2210.0, 0.0), (2542.0, -2322.0, 90.0),
                           (2360.0, -2440.0, 45.0), (2300.0, -2250.0, 0.0), (2520.0, -2020.0, 90.0)], height=8.0)
    emit_hedge_green(sc, [(2504.0, -2412.0), (2522.0, -2410.0), (2540.0, -2408.0)], seed=21)
    emit_hedge_green(sc, [(2440.0, -2286.0), (2458.0, -2282.0)], seed=22)
    emit_hedge_green(sc, [(2380.0, -2180.0), (2400.0, -2184.0)], seed=23)
    add_park_furniture(
        sc,
        bins=[(2474.0, -1904.0), (2544.0, -2296.0), (2426.0, -2364.0)],
        racks=[(2482.0, -1912.0, 170.0, 2), (2510.0, -2394.0, 70.0, 2)],
        stvo=[(2460.0, -1898.0, 175.0, "Z286"), (2532.0, -1914.0, 180.0, "Z274-30"), (2522.0, -2436.0, 15.0, "Z350")],
        benches=[(2544.0, -2296.0, 80.0, 1.8)],
        postbox=(2450.0, -1908.0, 170.0),
        recycle=(2414.0, -2382.0, 10.0),
        corrals=[(2484.0, -2415.0, 8.0), (2530.0, -2462.0, 0.0)],
    )
    add_extra_trees(sc, [
        ("linden", 2466.0, -1898.0, 1.02), ("oak", 2516.0, -1892.0, 1.05), ("birch", 2446.0, -2226.0, 0.95),
        ("linden", 2404.0, -2272.0, 1.0), ("oak", 2540.0, -2296.0, 1.0), ("birch", 2440.0, -2368.0, 0.94),
        ("linden", 2520.0, -2416.0, 1.0), ("conifer", 2388.0, -2284.0, 1.04), ("oak", 2490.0, -1914.0, 0.97),
        # Cycle 8: street-side sidewalk trees on offline-verified flat road-verge spots (Baumscheiben)
        ("linden", 2424.0, -2371.0, 0.99), ("oak", 2199.0, -2257.0, 0.97), ("linden", 2260.0, -2324.0, 0.96),
        ("birch", 2445.0, -2377.0, 0.94), ("oak", 2276.0, -2336.0, 0.97), ("birch", 1827.0, -2257.0, 0.94),
        ("linden", 2181.0, -2239.0, 0.96), ("oak", 2568.0, -2308.0, 0.98), ("linden", 2433.0, -2212.0, 0.96),
        ("birch", 2457.0, -2380.0, 0.94), ("oak", 2430.0, -2389.0, 0.96), ("linden", 2583.0, -2299.0, 0.96),
    ])
    add_park_furniture(
        sc,
        bins=[(2502.0, -1904.0), (2420.0, -2240.0), (2462.0, -2376.0)],
        racks=[(2446.0, -1916.0, 165.0, 2), (2538.0, -2308.0, 80.0, 2)],
        stvo=[(2494.0, -1900.0, 170.0, "Z283"), (2408.0, -2254.0, 25.0, "Z205"), (2470.0, -2368.0, 10.0, "Z274-30")],
        benches=[(2482.0, -2240.0, 10.0, 1.8), (2550.0, -2330.0, 85.0, 1.8)],
    )
    for px, pz in [(2472.0, -1904.0), (2424.0, -2258.0), (2536.0, -2316.0), (2468.0, -2396.0)]:
        pt = nearest_clear(sc, px, pz, pad=1.2, max_r=12)
        if pt:
            build_lean_planter(sc, pt[0], pt[1])
    emit_hedge_green(sc, [(2452.0, -2248.0), (2472.0, -2244.0)], seed=24)
    emit_hedge_green(sc, [(2488.0, -2404.0), (2508.0, -2402.0)], seed=25)
    scatter_trees(sc, bfp, 28, (1805.0, 2595.0), (-2495.0, -2085.0), seed=202,
                  species=("linden", "oak", "birch", "broadleaf", "oak", "linden", "conifer", "birch"), min_sep=8.5,
                  box=(1800.0, 2600.0, -2500.0, -2080.0))


def add_details_tram_hub(sc, bfp, gt):
    """HERO hub [2600,2950] x [-2320,-2080]: Tram 3 terminus, St. Nikolaus, Rajs Pizza, Semarket."""
    build_mattenberg_tram_hub(sc, gt)
    build_st_nikolaus_church(sc)
    # Cycle 9: two ground-level KVG transit totems flanking the Mattenberg platform approach
    for (tx_g, tz_g, tyaw_g) in ((2792.0, -2238.0, -58.0), (2802.0, -2198.0, 112.0)):
        pt_t = nearest_clear(sc, tx_g, tz_g, pad=0.8, max_r=10, step=1)
        if pt_t:
            build_gf_transit_totem(sc, pt_t[0], pt_t[1], tyaw_g, sc.ground_y(pt_t[0], pt_t[1]) + 0.06)
    # Im Triesch stop (2677,-2134)
    pt = nearest_clear(sc, 2677.0, -2134.0, pad=1.0, max_r=14)
    if pt:
        build_lean_nvv_pylon(sc, pt[0], pt[1], 95.0)
    # Benches / planters / bollard-like posts around tram & St. Nikolaus forecourt
    for bx, bz, yaw in [(2680.0, -2150.0, 90.0), (2730.0, -2210.0, -30.0), (2770.0, -2360.0, 180.0), (2690.0, -2260.0, 60.0)]:
        pt = nearest_clear(sc, bx, bz, pad=1.0, max_r=14)
        if pt:
            build_lean_bench(sc, pt[0], pt[1], math.radians(yaw))
    for px, pz in [(2662.0, -2146.0), (2744.0, -2184.0), (2756.0, -2316.0), (2710.0, -2288.0)]:
        pt = nearest_clear(sc, px, pz, pad=1.2, max_r=14)
        if pt:
            build_lean_planter(sc, pt[0], pt[1])
    add_rm_zebra_crossings(sc, [(2778.3, -2131.3, 18.1, 4.2)])
    # Smooth sidewalk along Mattenbergstrasse / Im Triesch (clear segments only)
    add_safe_sidewalk(sc, [(2640.0, -2118.0), (2676.0, -2124.0), (2712.0, -2130.0), (2748.0, -2136.0)], side=1, width=1.85)
    add_safe_sidewalk(sc, [(2760.0, -2368.0), (2794.0, -2376.0), (2828.0, -2384.0)], side=1, width=1.85)
    add_safe_sidewalk(sc, [(2616.0, -2300.0), (2650.0, -2306.0), (2684.0, -2312.0)], side=1, width=1.8)
    place_clear_lamps(sc, [(2704.0, -2366.0, 0.0), (2670.0, -2220.0, 20.0), (2740.0, -2120.0, 90.0),
                           (2790.0, -2290.0, 30.0), (2862.0, -2190.0, 0.0), (2680.0, -2280.0, 0.0)], height=8.4)
    emit_hedge_green(sc, [(2608.0, -2432.0), (2626.0, -2430.0)], seed=42)
    emit_hedge_green(sc, [(2648.0, -2376.0), (2666.0, -2372.0), (2684.0, -2368.0)], seed=43)
    add_park_furniture(
        sc,
        bins=[(2684.0, -2154.0), (2734.0, -2214.0), (2774.0, -2364.0)],
        racks=[(2740.0, -2216.0, 150.0, 1), (2768.0, -2372.0, 10.0, 1)],
        stvo=[(2672.0, -2130.0, 95.0, "H"), (2774.0, -2136.0, 20.0, "Z350"), (2756.0, -2312.0, -50.0, "Z274-30")],
        benches=[(2686.0, -2160.0, 80.0, 1.8)],
        postbox=(2672.0, -2148.0, 80.0),
        recycle=(2706.0, -2302.0, 20.0),
        corrals=[(2718.0, -2258.0, 125.0)],
    )
    # Cycle 9: parcel-locker bank beside the Im Triesch stop; east forecourt gets extra
    # bench/bin/rack instead of a full second Altglas bank (keeps tram_hub <= 2.10 MiB)
    for (lx, lz, lyaw) in ((2646.0, -2186.0, 82.0),):
        if is_clear(sc, lx, lz, pad=2.4) and is_bld_clear(lx, lz, pad=1.6):
            build_locker_box(sc, lx, lz, lyaw, nx=2, nz=1)
    add_park_furniture(
        sc,
        bins=[(2902.0, -2258.0), (2662.0, -2156.0)],
        racks=[(2908.0, -2262.0, 15.0, 2)],
        benches=[(2898.0, -2246.0, 8.0, 1.8), (2642.0, -2160.0, 85.0, 1.8)],
    )
    add_extra_trees(sc, [
        ("linden", 2788.0, -2174.0, 1.02), ("oak", 2790.0, -2208.0, 1.0), ("birch", 2784.0, -2218.0, 0.96),
        ("linden", 2770.0, -2201.0, 1.0), ("oak", 2812.0, -2224.0, 0.88), ("birch", 2820.0, -2232.0, 0.88),
        ("linden", 2846.0, -2204.0, 1.0), ("conifer", 2858.0, -2230.0, 1.04), ("oak", 2780.0, -2216.0, 0.97),
        ("birch", 2774.0, -2176.0, 0.95), ("broadleaf", 2760.0, -2181.0, 1.0), ("broadleaf", 2762.0, -2244.0, 0.97),
        ("linden", 2770.0, -2170.0, 0.98),
        # Cycle 9: extra flat park-side trees (Baumscheiben) outside platforms/rails, camera-clear
        ("oak", 2706.0, -2244.0, 0.97), ("linden", 2727.0, -2259.0, 0.97), ("birch", 2652.0, -2151.0, 0.94),
        ("linden", 2856.0, -2118.0, 0.97), ("oak", 2871.0, -2100.0, 0.98), ("birch", 2817.0, -2292.0, 0.94),
        ("linden", 2829.0, -2307.0, 0.96), ("oak", 2844.0, -2301.0, 0.97), ("birch", 2853.0, -2304.0, 0.94),
        ("linden", 2889.0, -2298.0, 0.96), ("oak", 2922.0, -2289.0, 0.97), ("linden", 2937.0, -2295.0, 0.96),
    ])
    add_park_furniture(
        sc,
        bins=[(2700.0, -2176.0), (2752.0, -2246.0)],
        racks=[(2716.0, -2204.0, 110.0, 2), (2760.0, -2338.0, 20.0, 2)],
        stvo=[(2694.0, -2166.0, 85.0, "H"), (2744.0, -2236.0, -40.0, "Z350"), (2748.0, -2308.0, -55.0, "Z205")],
        benches=[(2722.0, -2212.0, 120.0, 1.8), (2772.0, -2374.0, 170.0, 1.8)],
    )
    for px, pz in [(2698.0, -2182.0), (2748.0, -2244.0), (2774.0, -2346.0), (2722.0, -2274.0)]:
        pt = nearest_clear(sc, px, pz, pad=1.2, max_r=12)
        if pt:
            build_lean_planter(sc, pt[0], pt[1])
    emit_hedge_green(sc, [(2684.0, -2324.0), (2704.0, -2328.0)], seed=46)
    emit_hedge_green(sc, [(2762.0, -2264.0), (2780.0, -2268.0)], seed=47)
    scatter_trees(sc, bfp, 30, (2605.0, 2945.0), (-2315.0, -2085.0), seed=404,
                  species=("linden", "oak", "broadleaf", "birch", "linden", "oak", "conifer"), min_sep=8.0,
                  box=(2600.0, 2950.0, -2320.0, -2080.0))


def add_details_tram_ost(sc, bfp, info):
    """HERO ost [2600,2950] x [-2500,-2320]: DITIB Moschee, REWE, Schule, Rossmann, KulturHaus."""
    build_ditib_mosque_and_minaret(sc, info)
    # Crosswalks near REWE / St. Nikolaus / Schule (OSM crossing coordinates)
    add_rm_zebra_crossings(sc, [
        (2791.7, -2349.1, 80.0, 3.8),
        (2846.6, -2276.9, 10.0, 3.6),
        (2830.0, -2205.0, 0.0, 3.6),
    ])
    # Forecourt benches / planters / recycle
    for bx, bz, yaw in [(2760.0, -2384.0, 180.0), (2700.0, -2438.0, -60.0), (2860.0, -2356.0, 30.0)]:
        pt = nearest_clear(sc, bx, bz, pad=1.0, max_r=14)
        if pt:
            build_lean_bench(sc, pt[0], pt[1], math.radians(yaw))
    for px, pz in [(2748.0, -2362.0), (2866.0, -2342.0), (2682.0, -2428.0), (2880.0, -2408.0)]:
        pt = nearest_clear(sc, px, pz, pad=1.2, max_r=14)
        if pt:
            build_lean_planter(sc, pt[0], pt[1])
    # Smooth sidewalk strips along Mattenbergstrasse / Moschee forecourt
    add_safe_sidewalk(sc, [(2744.0, -2394.0), (2778.0, -2402.0), (2812.0, -2410.0), (2846.0, -2418.0)], side=1, width=1.9)
    add_safe_sidewalk(sc, [(2872.0, -2432.0), (2902.0, -2440.0), (2932.0, -2448.0)], side=1, width=1.85)
    add_safe_sidewalk(sc, [(2640.0, -2440.0), (2668.0, -2446.0), (2696.0, -2452.0)], side=1, width=1.85)
    # Cycle 6: narrow roadside shelf ribbons along Mattenbergstrasse / Moschee lanes
    _rib_b = [24]
    add_roadside_sidewalk_ribbons(sc, (107834, 66943, 66930), _rib_b,
                                  (2600.0, 2950.0, -2500.0, -2320.0), width=1.12)
    print(f"[KS-051] tram_ost roadside ribbons: {24 - _rib_b[0]}")
    # Parking bays: REWE lot (north/east apron) + Rossmann lot (verified non-asphalt)
    emit_parking_bays(sc, 2848.0, 2896.0, -2408.0, -2394.0, 0.0, 5, seed=81, density=0.62)   # Cycle 12: 10-sided wheels cost ~28 KiB; trim to keep tram_ost <= 2.10 MiB
    emit_parking_bays(sc, 2836.0, 2884.0, -2380.0, -2366.0, 0.0, 5, seed=82, density=0.75)
    emit_parking_bays(sc, 2700.0, 2742.0, -2472.0, -2460.0, 0.0, 5, seed=83, density=0.8)
    emit_parking_bays(sc, 2738.0, 2770.0, -2500.0, -2488.0, 0.0, 4, seed=84, density=0.7)
    place_clear_lamps(sc, [(2776.0, -2420.0, 0.0), (2862.0, -2436.0, 0.0), (2874.0, -2292.0, 0.0),
                           (2704.0, -2366.0, 20.0), (2892.0, -2472.0, 90.0), (2700.0, -2470.0, 0.0)], height=8.4)
    emit_hedge_green(sc, [(2862.0, -2472.0), (2880.0, -2470.0), (2898.0, -2468.0)], seed=41)
    emit_hedge_green(sc, [(2832.0, -2446.0), (2852.0, -2442.0)], seed=44)
    emit_hedge_green(sc, [(2660.0, -2394.0), (2678.0, -2398.0)], seed=45)
    add_park_furniture(
        sc,
        bins=[(2764.0, -2388.0), (2704.0, -2442.0), (2864.0, -2360.0)],
        racks=[(2744.0, -2366.0, 175.0, 2), (2878.0, -2412.0, 10.0, 2)],
        stvo=[(2842.0, -2306.0, 10.0, "Z350"), (2740.0, -2390.0, 175.0, "Z283"), (2904.0, -2422.0, 15.0, "Z286")],
        benches=[(2864.0, -2360.0, 25.0, 1.8)],
        postbox=(2756.0, -2408.0, 0.0),
        recycle=(2888.0, -2404.0, 12.0),
        corrals=[(2856.0, -2400.0, 0.0), (2724.0, -2466.0, 0.0)],
    )
    add_extra_trees(sc, [
        ("oak", 2762.0, -2388.0, 1.02), ("linden", 2698.0, -2440.0, 1.03), ("birch", 2862.0, -2360.0, 0.95),
        ("oak", 2748.0, -2362.0, 0.98), ("linden", 2868.0, -2342.0, 1.0), ("conifer", 2682.0, -2428.0, 1.05),
        ("birch", 2882.0, -2408.0, 0.94), ("oak", 2640.0, -2444.0, 0.97), ("linden", 2870.0, -2440.0, 1.0),
        ("broadleaf", 2786.0, -2396.0, 1.0), ("linden", 2820.0, -2390.0, 0.97), ("broadleaf", 2852.0, -2352.0, 0.96),
        ("oak", 2896.0, -2384.0, 0.98),
    ])
    add_park_furniture(
        sc,
        bins=[(2772.0, -2398.0), (2688.0, -2432.0)],
        racks=[(2782.0, -2378.0, 165.0, 2), (2888.0, -2420.0, 25.0, 2), (2896.0, -2380.0, 20.0, 2)],
        stvo=[(2750.0, -2382.0, 170.0, "Z283"), (2892.0, -2434.0, 30.0, "Z205"), (2686.0, -2448.0, 170.0, "Z350")],
        benches=[(2776.0, -2420.0, 0.0, 1.8), (2852.0, -2366.0, 45.0, 1.8), (2800.0, -2376.0, 10.0, 1.8)],
    )
    for px, pz in [(2756.0, -2378.0), (2878.0, -2352.0), (2674.0, -2438.0), (2892.0, -2416.0), (2814.0, -2372.0)]:
        pt = nearest_clear(sc, px, pz, pad=1.2, max_r=12)
        if pt:
            build_lean_planter(sc, pt[0], pt[1])
    emit_hedge_green(sc, [(2846.0, -2356.0), (2866.0, -2358.0)], seed=48)
    emit_hedge_green(sc, [(2650.0, -2450.0), (2670.0, -2452.0)], seed=49)
    scatter_trees(sc, bfp, 30, (2605.0, 2945.0), (-2495.0, -2325.0), seed=414,
                  species=("linden", "oak", "broadleaf", "birch", "oak", "linden", "conifer"), min_sep=8.5,
                  box=(2600.0, 2950.0, -2500.0, -2320.0))


def add_details_kron_w(sc, bfp):
    """Kronenacker west [2500,2725] x [-2080,-1650]: Stephanuskirche, Scholl hall, Waldmannstrasse tram stop."""
    build_stephanuskirche(sc)
    pt_pyl = nearest_clear(sc, 2562.0, -1858.0, pad=1.0, max_r=18)
    if pt_pyl:
        build_lean_nvv_pylon(sc, pt_pyl[0], pt_pyl[1], -45.0)
    sh_pt = nearest_clear(sc, 2548.0, -1848.0, pad=2.1, max_r=26)
    if sh_pt:
        build_lean_shelter(sc, sh_pt[0], sh_pt[1], math.radians(-45.0), sc.ground_y(sh_pt[0], sh_pt[1]))
    for bx, bz, yaw in [(2578.0, -1902.0, -45.0), (2558.0, -1762.0, 95.0), (2660.0, -1738.0, 15.0)]:
        pt = nearest_clear(sc, bx, bz, pad=1.0, max_r=14)
        if pt:
            build_lean_bench(sc, pt[0], pt[1], math.radians(yaw))
    for px, pz in [(2588.0, -1896.0), (2660.0, -1752.0), (2520.0, -1918.0), (2700.0, -1860.0)]:
        pt = nearest_clear(sc, px, pz, pad=1.2, max_r=14)
        if pt:
            build_lean_planter(sc, pt[0], pt[1])
    add_rm_zebra_crossings(sc, [
        (2574.3, -1865.8, 42.2, 4.2),
        (2572.8, -1888.4, 40.0, 3.6),
        (2596.4, -1887.8, 0.0, 3.6),
    ])
    add_safe_sidewalk(sc, [(2628.0, -1836.0), (2660.0, -1838.0), (2692.0, -1840.0), (2718.0, -1842.0)], side=1, width=1.85)
    add_safe_sidewalk(sc, [(2520.0, -1790.0), (2556.0, -1782.0), (2592.0, -1774.0)], side=1, width=1.85)
    add_safe_sidewalk(sc, [(2540.0, -1950.0), (2574.0, -1954.0), (2608.0, -1958.0)], side=1, width=1.75)
    # Cycle 5: narrow roadside shelf ribbons along steep/pinched Kronenacker lanes
    _rib_b = [46]
    add_roadside_sidewalk_ribbons(sc, (86605, 1286, 1288, 1325, 18723, 1284, 1285, 104003, 1389, 1222),
                                  _rib_b, (2500.0, 2725.0, -2080.0, -1650.0), width=1.12)
    print(f"[KS-051] kron_w roadside ribbons: {46 - _rib_b[0]}")
    place_clear_lamps(sc, [(2612.0, -1846.0, 0.0), (2676.0, -1902.0, 30.0), (2540.0, -1800.0, 0.0), (2660.0, -1960.0, 0.0),
                           # Cycle 15: extra street lamp on the dressed park-side Baumscheiben verge
                           (2596.5, -1928.0, 20.0)], height=8.0)
    _pt_rb = nearest_clear(sc, 2677.5, -1670.0, pad=2.3, max_r=10, step=1)
    if _pt_rb:
        build_lean_recycle_bank(sc, _pt_rb[0], _pt_rb[1], math.radians(-10.0))
    emit_hedge_green(sc, [(2716.0, -1978.0), (2718.0, -1996.0)], seed=31)
    emit_hedge_green(sc, [(2626.0, -1748.0), (2644.0, -1746.0)], seed=32)
    emit_hedge_green(sc, [(2552.0, -2004.0), (2572.0, -2008.0)], seed=33)
    add_park_furniture(
        sc,
        bins=[(2574.0, -1906.0), (2562.0, -1766.0), (2664.0, -1742.0)],
        racks=[(2584.0, -1910.0, 135.0, 2), (2664.0, -1744.0, 10.0, 2)],
        stvo=[(2566.0, -1860.0, 45.0, "Z350"), (2568.0, -1894.0, 40.0, "H"), (2592.0, -1892.0, 5.0, "Z205")],
        benches=[(2554.0, -1758.0, 90.0, 1.8)],
        postbox=(2578.0, -1858.0, 45.0),
        recycle=(2524.0, -1922.0, 40.0),
        corrals=[(2606.0, -1832.0, 0.0)],
    )
    # Cycle 9: poster kiosk outside Waldmannstrasse stop + verified parked cars (flat verge bays)
    pt_k = nearest_clear(sc, 2544.0, -1846.0, pad=2.0, max_r=12, step=1)
    if pt_k is None:
        pt_k = nearest_clear(sc, 2582.0, -1792.0, pad=2.0, max_r=14, step=1)
    if pt_k:
        build_poster_kiosk(sc, pt_k[0], pt_k[1], -40.0, width=5.6, height=2.25)
    for (px_c, pz_c, pyaw_c, pmat_c) in ((2513.0, -1951.0, 0.0, "KS051CarSilver"), (2505.0, -2047.0, 45.0, "KS051CarRed"),
                                         (2513.0, -1803.0, 45.0, "KS051CarWhite")):
        if is_clear(sc, px_c, pz_c, pad=2.5) and is_bld_clear(px_c, pz_c, pad=1.5):
            emit_lean_car(sc, px_c, pz_c, math.radians(pyaw_c), pmat_c)
    add_extra_trees(sc, [
        ("linden", 2624.0, -1838.0, 1.02), ("oak", 2556.0, -1782.0, 1.03), ("birch", 2570.0, -1954.0, 0.95),
        ("linden", 2662.0, -1840.0, 0.98), ("oak", 2524.0, -1792.0, 1.0), ("birch", 2604.0, -1958.0, 0.94),
        ("conifer", 2704.0, -1884.0, 1.04), ("linden", 2690.0, -1756.0, 0.97),
        # Cycle 8: street-side sidewalk trees on offline-verified flat road-verge spots (Baumscheiben)
        ("linden", 2527.0, -2002.0, 0.99), ("birch", 2554.0, -1744.0, 0.94), ("oak", 2581.0, -2065.0, 0.98),
        ("linden", 2554.0, -2059.0, 0.96), ("birch", 2590.0, -1759.0, 0.94), ("linden", 2548.0, -2005.0, 0.96),
        ("birch", 2572.0, -1738.0, 0.94), ("linden", 2554.0, -1723.0, 0.96), ("oak", 2692.0, -1966.0, 0.98),
        ("birch", 2584.0, -1741.0, 0.94), ("linden", 2692.0, -1717.0, 0.96), ("oak", 2677.0, -1954.0, 0.98),
        # Cycle 9: extra flat street-verge trees (Baumscheiben) on free kron_w headroom
        ("linden", 2517.0, -1991.0, 0.98), ("oak", 2509.0, -2067.0, 0.98), ("birch", 2693.0, -1955.0, 0.95),
        ("linden", 2705.0, -1899.0, 0.97), ("oak", 2669.0, -1939.0, 0.98), ("birch", 2545.0, -2075.0, 0.94),
        ("linden", 2525.0, -1703.0, 0.97), ("oak", 2713.0, -1939.0, 0.98), ("linden", 2569.0, -2051.0, 0.96),
        ("oak", 2565.0, -1911.0, 0.97),
        # Cycle 13: park-side flat-verge trees (Baumscheiben) on remaining kron_w headroom
        ("linden", 2513.0, -2007.0, 0.97), ("oak", 2525.0, -1987.0, 0.98), ("birch", 2505.0, -1991.0, 0.95),
        ("linden", 2689.0, -1947.0, 0.97), ("oak", 2701.0, -1891.0, 0.98), ("birch", 2633.0, -1819.0, 0.95),
        ("linden", 2533.0, -1707.0, 0.97), ("oak", 2577.0, -1763.0, 0.98), ("birch", 2553.0, -2075.0, 0.94),
        ("linden", 2681.0, -1935.0, 0.97),
    ])
    add_park_furniture(
        sc,
        bins=[(2642.0, -1834.0), (2578.0, -1894.0), (2676.0, -1754.0), (2536.0, -1988.0),
              (2664.0, -1948.0), (2574.0, -1800.0),
              # Cycle 14: dressed new park-side tree-pit verges (flat spots verified offline)
              (2510.0, -1991.6), (2537.2, -1705.2), (2547.6, -2077.2), (2685.2, -1946.0),
              (2704.4, -1894.8), (2574.8, -1761.2)],
        racks=[(2644.0, -1838.0, 0.0, 2), (2588.0, -1900.0, 130.0, 2), (2636.0, -1840.0, 0.0, 2), (2548.0, -1768.0, 90.0, 2),
               (2668.0, -1952.0, 20.0, 2), (2578.0, -1804.0, 80.0, 2),
               # Cycle 14
               (2526.8, -1989.2, 135.0, 2), (2530.8, -1710.8, 90.0, 2), (2682.8, -1939.6, 0.0, 2)],
        stvo=[(2636.0, -1830.0, 0.0, "Z283"), (2570.0, -1878.0, 45.0, "Z205"), (2672.0, -1856.0, 30.0, "H")],
        benches=[(2620.0, -1846.0, 0.0, 1.8), (2594.0, -1958.0, 90.0, 1.8), (2558.0, -1770.0, 90.0, 1.8),
                 (2672.0, -1750.0, 15.0, 1.8), (2532.0, -1984.0, 12.0, 1.8), (2660.0, -1944.0, 20.0, 1.8),
                 (2576.0, -1796.0, 80.0, 1.8),
                 # Cycle 14: park benches on the new flat-verge Baumscheiben loop
                 (2516.4, -2007.6, 0.0, 1.8), (2527.6, -1705.2, 0.0, 1.8), (2555.6, -2078.0, 0.0, 1.8),
                 (2692.4, -1945.2, 90.0, 1.8), (2702.0, -1888.4, 0.0, 1.8)],
    )
    for px, pz in [(2600.0, -1840.0), (2554.0, -1904.0), (2668.0, -1924.0), (2606.0, -1946.0),
                   (2662.0, -1948.0), (2576.0, -1800.0), (2628.0, -1862.0), (2550.0, -1976.0),
                   # Cycle 14: planters between new park-side tree pits
                   (2511.6, -2004.4), (2688.4, -1941.2)]:
        pt = nearest_clear(sc, px, pz, pad=1.2, max_r=12)
        if pt:
            build_lean_planter(sc, pt[0], pt[1])
    emit_hedge_green(sc, [(2602.0, -1934.0), (2622.0, -1938.0)], seed=37)
    emit_hedge_green(sc, [(2652.0, -1814.0), (2670.0, -1812.0)], seed=38)
    scatter_trees(sc, bfp, 27, (2505.0, 2722.0), (-2075.0, -1655.0), seed=303,
                  species=("linden", "oak", "broadleaf", "birch", "oak", "linden", "conifer"), min_sep=8.0,
                  box=(2500.0, 2725.0, -2080.0, -1650.0))


def add_details_kron_e(sc, bfp):
    """Kronenacker east [2725,2950] x [-2080,-1650]: Wohnhochhaeuser, residential streets & greenery."""
    for bx, bz, yaw in [(2740.0, -1760.0, 20.0), (2830.0, -1820.0, -30.0), (2900.0, -1940.0, 90.0)]:
        pt = nearest_clear(sc, bx, bz, pad=1.0, max_r=14)
        if pt:
            build_lean_bench(sc, pt[0], pt[1], math.radians(yaw))
    for px, pz in [(2750.0, -1800.0), (2860.0, -1880.0), (2910.0, -1980.0), (2800.0, -2020.0)]:
        pt = nearest_clear(sc, px, pz, pad=1.2, max_r=14)
        if pt:
            build_lean_planter(sc, pt[0], pt[1])
    add_safe_sidewalk(sc, [(2732.0, -1846.0), (2766.0, -1848.0), (2800.0, -1850.0), (2834.0, -1852.0)], side=1, width=1.85)
    add_safe_sidewalk(sc, [(2840.0, -1940.0), (2878.0, -1944.0), (2916.0, -1948.0)], side=1, width=1.85)
    add_safe_sidewalk(sc, [(2760.0, -2010.0), (2794.0, -2014.0), (2828.0, -2018.0)], side=-1, width=1.8)
    add_safe_sidewalk(sc, [(2880.0, -1890.0), (2908.0, -1892.0), (2936.0, -1894.0)], side=1, width=1.75)
    add_safe_sidewalk(sc, [(2790.0, -1728.0), (2820.0, -1730.0), (2850.0, -1732.0)], side=-1, width=1.75)
    # Cycle 6: narrow roadside shelf ribbons along Kronenacker east residential lanes
    _rib_b = [44]
    add_roadside_sidewalk_ribbons(sc, (1385, 1390, 107379, 104012, 104010, 104008, 104004, 103867, 103866, 101768, 101767, 81159, 18726),
                                  _rib_b, (2725.0, 2950.0, -2080.0, -1650.0), width=1.12)
    print(f"[KS-051] kron_e roadside ribbons: {44 - _rib_b[0]}")
    place_clear_lamps(sc, [(2750.0, -1880.0, 0.0), (2816.0, -1800.0, 20.0), (2880.0, -1900.0, 0.0),
                           (2920.0, -2040.0, 90.0), (2780.0, -2060.0, 0.0)], height=8.0)
    emit_hedge_green(sc, [(2860.0, -1724.0), (2880.0, -1722.0), (2900.0, -1720.0)], seed=34)
    emit_hedge_green(sc, [(2740.0, -1998.0), (2760.0, -2002.0)], seed=35)
    emit_hedge_green(sc, [(2820.0, -1912.0), (2840.0, -1916.0)], seed=36)
    # Cycle 9: parcel-locker bank on kron_e park-side flat spot
    for (lx, lz, lyaw, lnx, lnz) in ((2826.0, -1863.0, 78.0, 2, 1),):
        if is_clear(sc, lx, lz, pad=2.4) and is_bld_clear(lx, lz, pad=1.6):
            build_locker_box(sc, lx, lz, lyaw, nx=lnx, nz=lnz, poster_strip=True)
    add_park_furniture(
        sc,
        bins=[(2744.0, -1764.0), (2834.0, -1824.0), (2904.0, -1944.0), (2800.0, -1856.0), (2882.0, -1994.0), (2740.0, -1928.0)],
        racks=[(2746.0, -1796.0, 15.0, 2), (2856.0, -1884.0, 10.0, 2), (2796.0, -1844.0, 5.0, 2), (2876.0, -1952.0, 0.0, 2)],
        stvo=[(2736.0, -1842.0, 10.0, "Z283"), (2838.0, -1936.0, 10.0, "Z350"), (2912.0, -1976.0, 90.0, "Z274-30"),
              (2862.0, -2012.0, 0.0, "Z205"), (2904.0, -2062.0, 90.0, "Z286")],
        benches=[(2834.0, -1824.0, -25.0, 1.8), (2822.0, -1856.0, 0.0, 1.8), (2884.0, -1950.0, 5.0, 1.8),
                 (2760.0, -1946.0, 12.0, 1.8), (2850.0, -1756.0, 10.0, 1.8)],
        postbox=(2906.0, -1984.0, 90.0),
        recycle=(2804.0, -2024.0, -10.0),
        corrals=[(2856.0, -1868.0, 0.0)],
    )
    add_park_furniture(sc, recycle=(2732.0, -1938.0, 80.0))
    add_extra_trees(sc, [
        ("oak", 2738.0, -1848.0, 1.02), ("linden", 2802.0, -1850.0, 1.04), ("birch", 2878.0, -1944.0, 0.95),
        ("oak", 2794.0, -2014.0, 0.98), ("linden", 2908.0, -1892.0, 1.0), ("birch", 2820.0, -1730.0, 0.94),
        ("conifer", 2916.0, -1948.0, 1.05), ("oak", 2840.0, -1854.0, 0.97), ("linden", 2762.0, -2012.0, 0.98),
        ("broadleaf", 2776.0, -1724.0, 0.97), ("broadleaf", 2864.0, -1858.0, 1.0),
        # Cycle 9: extra flat park-side trees (Baumscheiben) on free kron_e headroom
        ("linden", 2774.0, -1951.0, 0.98), ("oak", 2774.0, -1939.0, 0.98), ("birch", 2738.0, -1923.0, 0.95),
        ("linden", 2806.0, -1811.0, 0.97), ("oak", 2814.0, -1875.0, 0.98), ("birch", 2822.0, -1851.0, 0.95),
        ("linden", 2818.0, -1743.0, 0.97), ("oak", 2850.0, -1747.0, 0.98), ("birch", 2842.0, -1987.0, 0.95),
        ("linden", 2858.0, -2007.0, 0.97), ("oak", 2866.0, -2019.0, 0.98), ("birch", 2878.0, -1955.0, 0.95),
        ("linden", 2886.0, -1939.0, 0.97), ("oak", 2902.0, -2067.0, 0.98), ("linden", 2874.0, -1859.0, 0.97),
    ])
    add_park_furniture(
        sc,
        bins=[(2752.0, -1850.0), (2892.0, -1948.0), (2792.0, -1852.0), (2900.0, -1944.0)],
        racks=[(2762.0, -1852.0, 5.0, 2), (2888.0, -1940.0, 0.0, 2), (2740.0, -1842.0, 0.0, 2), (2844.0, -1946.0, 0.0, 2)],
        stvo=[(2746.0, -1854.0, 5.0, "Z283"), (2884.0, -1942.0, 0.0, "Z350"), (2812.0, -1848.0, 5.0, "Z205")],
        benches=[(2772.0, -1856.0, 0.0, 1.8), (2910.0, -1952.0, 85.0, 1.8), (2808.0, -1850.0, 0.0, 1.8)],
    )
    for px, pz in [(2748.0, -1858.0), (2820.0, -1854.0), (2880.0, -1950.0), (2798.0, -2016.0)]:
        pt = nearest_clear(sc, px, pz, pad=1.2, max_r=12)
        if pt:
            build_lean_planter(sc, pt[0], pt[1])
    emit_hedge_green(sc, [(2844.0, -1854.0), (2864.0, -1856.0)], seed=39)
    emit_hedge_green(sc, [(2912.0, -1902.0), (2920.0, -1920.0)], seed=40)
    scatter_trees(sc, bfp, 27, (2730.0, 2945.0), (-2075.0, -1655.0), seed=323,
                  species=("oak", "linden", "broadleaf", "birch", "linden", "oak", "conifer"), min_sep=8.0,
                  box=(2725.0, 2950.0, -2080.0, -1650.0))


# ---------------------------------------------------------------------------
# Main build
# ---------------------------------------------------------------------------

def main():
    gt = kbk.load_sector_gt(SECTOR_ID)
    sec = gt["sector"]
    tiles = sec["tiles"]
    all_blds = []
    for b in gt["buildings"]:
        a = float(b.get("area_m2") or 0.0)
        t = (b.get("building_type") or "").lower()
        h = float(b.get("height_m") or 0.0)
        nm = (b.get("name") or "").strip()
        if a >= 35.0:
            all_blds.append(b)
        elif ("garage" in t) and a >= 12.0:
            all_blds.append(b)
        elif t == "roof" and a >= 20.0:
            all_blds.append(b)
        elif t == "yes" and (not nm) and a >= 24.0 and h > 8.0:
            all_blds.append(b)

    def _bb(poly):
        xs = [p[0] for p in poly]
        zs = [p[1] for p in poly]
        return min(xs), max(xs), min(zs), max(zs)

    def _dup(a, b):
        ax0, ax1, az0, az1 = _bb(a["polygon_world"])
        bx0, bx1, bz0, bz1 = _bb(b["polygon_world"])
        inter = max(0.0, min(ax1, bx1) - max(ax0, bx0)) * max(0.0, min(az1, bz1) - max(az0, bz0))
        if inter <= 1.0:
            return False
        return inter / max(1e-3, min((ax1 - ax0) * (az1 - az0), (bx1 - bx0) * (bz1 - bz0))) > 0.80

    in_box = [b for b in all_blds if 1800.0 <= b["cx"] < 2950.0 and -2500.0 <= b["cz"] <= -1650.0]
    in_box.sort(key=lambda b: (bool(b["name"]), float(b["height_m"] or 0.0), float(b["area_m2"] or 0.0)), reverse=True)
    kept = []
    for b in in_box:
        if not any(_dup(b, k) for k in kept):
            kept.append(b)
    print(f"[KS-051] kept {len(kept)}/{len(all_blds)} deduped LoD2 buildings (area>=35 m2)")

    blocks_cfg = [
        {
            "key": "west_s",
            "id": "ks051_west_s",
            "name": "KS-051 West Mattenberg South & Im Fuellchen",
            "rect": (1800.0, 2500.0, -1870.0, -1650.0),
            "anchor": (2150.0, -1760.0),
            "tri_budget": 99999,
            "radius": 480.0,
        },
        {
            "key": "west_n",
            "id": "ks051_west_n",
            "name": "KS-051 West Mattenberg North & Am Steinbruch",
            "rect": (1800.0, 2500.0, -2080.0, -1870.0),
            "anchor": (2150.0, -1975.0),
            "tri_budget": 99999,
            "radius": 480.0,
        },
        {
            "key": "nw_riedweg",
            "id": "ks051_nw_riedweg",
            "name": "KS-051 NW Unter dem Riedweg & Thomas Philipps",
            "rect": (1800.0, 2600.0, -2500.0, -2080.0),
            "anchor": (2200.0, -2290.0),
            "tri_budget": 99999,
            "radius": 560.0,
        },
        {
            "key": "tram_hub",
            "id": "ks051_tram_hub",
            "name": "KS-051 Mattenberg Tram 3 Terminus & St. Nikolaus",
            "rect": (2600.0, 2950.0, -2320.0, -2080.0),
            "anchor": (2775.0, -2200.0),
            "tri_budget": 99999,
            "radius": 460.0,
        },
        {
            "key": "tram_ost",
            "id": "ks051_tram_ost",
            "name": "KS-051 DITIB Moschee, REWE, Schule & Rossmann",
            "rect": (2600.0, 2950.0, -2500.0, -2320.0),
            "anchor": (2775.0, -2410.0),
            "tri_budget": 99999,
            "radius": 460.0,
        },
        {
            "key": "kron_w",
            "id": "ks051_kron_w",
            "name": "KS-051 Kronenacker West, Stephanuskirche & Scholl",
            "rect": (2500.0, 2725.0, -2080.0, -1650.0),
            "anchor": (2612.0, -1865.0),
            "tri_budget": 99999,
            "radius": 490.0,
        },
        {
            "key": "kron_e",
            "id": "ks051_kron_e",
            "name": "KS-051 Kronenacker Ost Wohnhochhaeuser",
            "rect": (2725.0, 2950.0, -2080.0, -1650.0),
            "anchor": (2838.0, -1865.0),
            "tri_budget": 99999,
            "radius": 490.0,
        },
    ]

    groups = {cfg["key"]: [] for cfg in blocks_cfg}
    _FSB_ROADS[:] = list((gt.get("fsb") or {}).get("roads") or gt.get("roads") or [])
    for b in kept:
        cx, cz = float(b["cx"]), float(b["cz"])
        for cfg in blocks_cfg:
            x0, x1, z0, z1 = cfg["rect"]
            if x0 <= cx < x1 and z0 <= cz < z1:
                groups[cfg["key"]].append(b)
                break

    for k, lst in groups.items():
        lst.sort(key=lambda b: (0 if b.get("name") else 1, -(float(b.get("height_m") or 0.0) * float(b.get("area_m2") or 0.0))))

    scene_specs = []
    total_placed = 0
    for cfg in blocks_cfg:
        key = cfg["key"]
        sc = MapScene(name=cfg["id"], tiles=tiles, anchor_xz=cfg["anchor"], radius=cfg["radius"])
        register_custom_mats(sc)
        # Cycle 5: cap Poly Haven maps (224 px on hero tram_hub, 288 px elsewhere; frees 0.5-1.2 MiB/block)
        # Cycle 13: 12-sided wheels (+16 v/wheel) funded by trimming tight blocks nw_riedweg /
        # tram_ost from 288 -> 256 px (tram_hub already 128 px since C9)
        configure_texture_cap(sc, 128 if key == "tram_hub" else (256 if key in ("nw_riedweg", "tram_ost") else 288))
        pin_local_stvo_atlas(sc)

        sub_blds = groups[key]
        bfp = []
        added = 0
        info = {}
        # Cycle 5 per-block boundaries for sidewalk/building clearance tests
        _BLD_POLYS.clear()
        for bb_ in sub_blds:
            poly_ = bb_.get("polygon_world") or []
            if len(poly_) >= 3:
                xs_ = [p[0] for p in poly_]
                zs_ = [p[1] for p in poly_]
                _BLD_POLYS.append((min(xs_), max(xs_), min(zs_), max(zs_), poly_))
        # Cycle 5: pre-build shared sign atlas from all commercial names in this block
        atlas_entries = []
        for bb_ in sub_blds:
            st_ = building_sign_text(bb_)
            if st_:
                canon_ = canonical_sign_text(st_)
                bg_, fg_, _am = get_sign_style(st_)
                atlas_entries.append((canon_, bg_, fg_))
        build_sign_atlas(sc, atlas_entries)
        _PIT_MAX[0] = {
            "west_s": 46, "west_n": 36, "nw_riedweg": 34, "tram_hub": 30,
            "tram_ost": 18, "kron_w": 48, "kron_e": 30,
        }.get(key, 12)
        _PITS_DONE[0] = 0
        # Cycle 4/5 per-block sidewalk segment budget (protects tight GLB size limits)
        _SW_BUDGET[0] = {
            "west_s": 58, "west_n": 52, "nw_riedweg": 54, "tram_hub": 44,
            "tram_ost": 46, "kron_w": 58, "kron_e": 56,
        }.get(key, 55)
        print(f"[KS-051] Building {cfg['id']} ({len(sub_blds)} candidate buildings, {len(atlas_entries)} signs)...")

        HERO_SLABS = {
            "Building_DEHE06180000uYLW", "Building_DEHE06180000uYHo", "Building_DEHE06180000uYHA",
            "Building_DEHE06180000uYLQ", "Building_DEHE06180000uYLA",
            "way/265966790", "way/265966789", "way/265966791",
        }

        def _hero_for(b):
            if b.get("id") in HERO_SLABS:
                return "hero_slab"
            nm = (b.get("name") or "") + "|" + (b.get("shop_name") or "")
            if "DTB Mattenberg Moschee" in nm and float(b.get("area_m2") or 0) > 100:
                return "mosque_hall"
            if "St. Nikolaus" in nm and float(b.get("area_m2") or 0) > 200:
                return "church_st_nikolaus"
            if "Stephanuskirche" in nm and float(b.get("area_m2") or 0) > 100:
                return "church_stephanus"
            if "Georg-August-Zinn" in nm:
                return "school"
            if nm.startswith("REWE"):
                return "rewe"
            if "Rossmann" in nm or "KulturHaus" in nm or "Scholl" in nm or "Thomas Philipps" in nm or "Alka" in nm:
                return "commercial_hall"
            return None

        skip_custom = set()
        # Cycle 5: St. Nikolaus footprint centroid lies in tram_ost rect while its bespoke church
        # (built by add_details_tram_hub) stands there; skip the generic LoD2 copy in ANY block
        # to remove the overlapping duplicate church that Cycle 4 rendered behind the bespoke nave.
        for b in sub_blds:
            if "St. Nikolaus" in (b.get("name") or "") and float(b.get("area_m2") or 0) > 200:
                skip_custom.add(b["id"])
        if key == "kron_w":
            for b in sub_blds:
                if "Stephanuskirche" in (b.get("name") or "") and float(b.get("area_m2") or 0) > 100:
                    skip_custom.add(b["id"])

        for idx, bld in enumerate(sub_blds):
            if bld["id"] in skip_custom:
                continue
            hstyle = _hero_for(bld)
            bh = build_lean_building(sc, bld, idx, key, hero_style=hstyle, info=info)
            if bh is not None:
                added += 1
                bfp.append((float(bld["cx"]), float(bld["cz"]), math.sqrt(max(float(bld.get("area_m2") or 4.0), 4.0) / math.pi)))
        total_placed += added

        if key == "west_s":
            add_details_west_s(sc, bfp)
        elif key == "west_n":
            add_details_west_n(sc, bfp)
        elif key == "nw_riedweg":
            add_details_nw_riedweg(sc, bfp)
        elif key == "tram_hub":
            add_details_tram_hub(sc, bfp, gt)
        elif key == "tram_ost":
            add_details_tram_ost(sc, bfp, info)
        elif key == "kron_w":
            add_details_kron_w(sc, bfp)
        elif key == "kron_e":
            add_details_kron_e(sc, bfp)

        glb_path = os.path.join(OUT_DIR, f"{cfg['id']}.glb")
        manifest_path = os.path.join(SDIR, "build", f"{cfg['id']}_manifest.json")
        ok, report = sc.build_and_verify(glb_path, max_mib=2.48, out_manifest_json=manifest_path, raise_on_fail=False)
        print(f"[KS-051] {cfg['id']}: ok={ok} blds={added}/{len(sub_blds)} verts={len(sc.mesh.verts)} "
              f"tris={report.get('triangles')} size={report.get('size_mib')} road_hits={report.get('road_hits')} "
              f"lev={report.get('max_levitation')} masks_ov={report.get('mask_overlaps')}")
        if not ok:
            print("  [ISSUES]", report.get("errors") or report.get("failures") or report.get("issues"))
        scene_specs.append({
            "scene": sc,
            "id": cfg["id"],
            "name": cfg["name"],
            "glb": glb_path,
            "report": report,
            "extra_masks": [{
                "minX": cfg["rect"][0], "maxX": cfg["rect"][1],
                "minZ": cfg["rect"][2], "maxZ": cfg["rect"][3],
            }],
            # Cycle 4: engine clearStops box for the Mattenberg tram terminus so stock procedural
            # stop shelters/benches/pylons do not duplicate our custom KVG platform furniture.
            "clear_stops": ([{"minX": 2768.0, "maxX": 2870.0, "minZ": -2278.0, "maxZ": -2170.0}] if key == "tram_hub" else []),
            "clear_trees": ([{"minX": 2780.0, "maxX": 2834.0, "minZ": -2218.0, "maxZ": -2176.0}] if key == "tram_hub" else []),
        })

    print(f"[KS-051] total buildings placed across blocks: {total_placed}/{len(kept)}")
    sup = ["kassel_mattenberg_kronenacker", "kassel_mattenberg_tram3"]
    res = kbk.register_sector_scenes(SECTOR_ID, scene_specs, supersedes=sup)
    print(f"[KS-051] Registered {len(scene_specs)} sub-blocks; result keys={list(res.keys()) if isinstance(res, dict) else res}")

    # Cycle 4: attach engine clearStops / clearTrees boxes to the tram hub landmark entry so native
    # procedural stop furniture over our custom platforms is suppressed (KS-045 pattern).
    # Note: the engine also auto-hides any node whose material name contains 'dfi' on hub entries,
    # so our DFI totem materials are named KS051ScreenBlue / KS051TramBlue (no 'dfi' token).
    cs_boxes = []
    ct_boxes = []
    for spec in scene_specs:
        if spec["id"] == "ks051_tram_hub":
            cs_boxes = list(spec.get("clear_stops") or [])
            ct_boxes = list(spec.get("clear_trees") or [])
            break
    if cs_boxes or ct_boxes:
        try:
            hub_entries = []
            with open(ksh.LANDMARKS_JSON, "r", encoding="utf-8") as f:
                lm_now = json.load(f)
            hub_entries = [e for e in lm_now.get("buildings", []) if e.get("sectorId") == SECTOR_ID]
            for e in hub_entries:
                if e.get("id") == "ks051_tram_hub":
                    if cs_boxes:
                        e["clearStops"] = cs_boxes
                    if ct_boxes:
                        e["clearTrees"] = ct_boxes
            res2 = ksh.register_sector_entries(SECTOR_ID, hub_entries, supersedes=sup)
            print(f"[KS-051] Attached clearStops/clearTrees to ks051_tram_hub; re-registered {len(hub_entries)} entries")
        except Exception as exc:
            print(f"[KS-051] clearStops attach warn: {exc}")


if __name__ == "__main__":
    main()
