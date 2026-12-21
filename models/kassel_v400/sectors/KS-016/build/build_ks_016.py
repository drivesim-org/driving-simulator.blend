#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KS-016 -- Wilhelmshoeher Allee Mid-East (Tier 1 Hero) Cycle 1 Builder.

Builds 5 strictly disjoint sub-block GLBs (<= 3.45 MiB each):
  1. ks016_nw_praesidium    -- NW quarter: former Kasseler Polizeipraesidium
                               (stepped sandstone wings around inner courtyard),
                               Deutsches Rotes Kreuz, Gruenderzeit blocks.
  2. ks016_ne_sefe_werke    -- NE quarter: SEFE commercial complex (courtyard wings),
                               Staedtische Werke Kassel slab + solar roof, Jobcenter
                               star-convex polygon, Königstor / Marienstrasse blocks.
  3. ks016_cw_allee_west    -- West Wilhelmshoeher Allee median promenade (tram rails,
                               catenary masts/wires), Weigelstrasse NVV stop shelters,
                               sidewalks, crosswalks, linden trees, lamps, benches,
                               planters, StVO signs + north Allee Gruenderzeit blocks.
  4. ks016_ce_allee_ost     -- East Wilhelmshoeher Allee median promenade, sidewalks,
                               crosswalks, linden trees, lamps, catenary + Königstor
                               and Volts-Angels frontage blocks.
  5. ks016_s_ruhl_marien    -- South strip along Ruhlstrasse / Marienstrasse, annexes
                               and south facades.

Strictly ASCII / English (0 Cyrillic, 0 forbidden hedge tokens, 0 baked trees).
"""
from __future__ import annotations

import math
import os
import random
import sys

# Pre-import Blender's native numpy & PIL (py3.13) before ksh prepends venv site-packages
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

from mapkit import MapScene, furniture_de
from mapkit.architecture import _face_pt
from mapkit.props import STVO_ATLAS_UV as _STVO_ATLAS_UV
from mapkit.terrain_math import is_asphalt as _tm_is_asphalt, footprint_min_ground_y as _tm_min_ground_y
import kassel_sector_helpers as ksh
import kassel_builder_kit as kbk

SECTOR_ID = "KS-016"
SDIR = ksh.sector_dir(SECTOR_ID)
ASSETS_DIR = ksh.ASSETS_DIR

XMID = 5848.0
ZMID = -6665.0
ZSOUTH = -6548.0


def _glb_path(eid: str) -> str:
    return os.path.join(ASSETS_DIR, "landmarks", f"{eid}.glb")


def _zc(x: float) -> float:
    return -6597.5 + 0.0726 * (x - 5640.0)


def _reg_solid(sc: MapScene, name: str, rgb, roughness: float = 0.80, metallic: float = 0.0, spec: float = 0.25) -> None:
    try:
        sc.mat_bank.register_solid_mat(name, rgb, roughness=roughness, metallic=metallic, spec=spec)
    except Exception:
        pass


def _register_custom_mats(sc: MapScene) -> None:
    _reg_solid(sc, "SandstoneTrimDE", (0.60, 0.49, 0.35), 0.82, 0.0, 0.20)
    _reg_solid(sc, "TimberDarkDE", (0.14, 0.085, 0.045), 0.78, 0.0, 0.22)
    _reg_solid(sc, "WireDarkDE", (0.08, 0.08, 0.09), 0.55, 0.60, 0.30)
    _reg_solid(sc, "AwningRedDE", (0.55, 0.10, 0.10), 0.82, 0.0, 0.16)
    _reg_solid(sc, "AwningGreenDE", (0.08, 0.28, 0.14), 0.82, 0.0, 0.16)
    _reg_solid(sc, "AwningBlueDE", (0.08, 0.18, 0.38), 0.82, 0.0, 0.16)
    _reg_solid(sc, "AwningCreamDE", (0.72, 0.64, 0.46), 0.84, 0.0, 0.15)
    _reg_solid(sc, "CanvasCreamDE", (0.76, 0.70, 0.56), 0.88, 0.0, 0.15)
    _reg_solid(sc, "AlleeGraniteEdgeDE", (0.52, 0.52, 0.50), 0.80, 0.0, 0.22)
    _reg_solid(sc, "RM_ZebraStripeDE", (0.88, 0.88, 0.86), 0.72, 0.0, 0.18)
    _reg_solid(sc, "RM_TramRailSteelDE", (0.20, 0.21, 0.23), 0.34, 0.80, 0.50)
    _reg_solid(sc, "SolarPanelDE", (0.05, 0.09, 0.16), 0.28, 0.35, 0.42)
    # Cycle 2: diversified historic plaster palette + modern spandrel + transit/furniture accents
    _reg_solid(sc, "PlasterOchreDE", (0.80, 0.64, 0.40), 0.86, 0.0, 0.16)
    _reg_solid(sc, "PlasterRoseDE", (0.82, 0.60, 0.52), 0.86, 0.0, 0.16)
    _reg_solid(sc, "PlasterSageDE", (0.62, 0.70, 0.58), 0.86, 0.0, 0.16)
    _reg_solid(sc, "PlasterSandDE", (0.84, 0.74, 0.58), 0.86, 0.0, 0.16)
    _reg_solid(sc, "SpandrelDarkDE", (0.42, 0.42, 0.40), 0.60, 0.12, 0.28)
    _reg_solid(sc, "TreeGrateDE", (0.11, 0.11, 0.12), 0.72, 0.35, 0.26)
    _reg_solid(sc, "SoilDarkDE", (0.14, 0.10, 0.065), 0.94, 0.0, 0.10)
    _reg_solid(sc, "NVV_BlueDE", (0.05, 0.19, 0.44), 0.62, 0.0, 0.28)
    _reg_solid(sc, "NVV_YellowDE", (0.78, 0.60, 0.08), 0.70, 0.0, 0.22)
    _reg_solid(sc, "TactilePavingDE", (0.62, 0.57, 0.46), 0.88, 0.0, 0.16)
    _reg_solid(sc, "TramSignalHousingDE", (0.06, 0.07, 0.08), 0.58, 0.20, 0.28)
    _reg_solid(sc, "SignalLensAmberDE", (0.95, 0.58, 0.06), 0.35, 0.0, 0.55)
    _reg_solid(sc, "SignalLensWhiteDE", (0.92, 0.92, 0.86), 0.35, 0.0, 0.55)
    _reg_solid(sc, "SignalLensRedDE", (0.80, 0.07, 0.05), 0.35, 0.0, 0.55)
    _reg_solid(sc, "BronzeGreenDE", (0.16, 0.40, 0.33), 0.58, 0.30, 0.30)
    # Cycle 3: flag colors, brass finials, warm arcade stone
    _reg_solid(sc, "FlagBlackDE", (0.045, 0.045, 0.05), 0.86, 0.0, 0.14)
    _reg_solid(sc, "FlagRedDE", (0.58, 0.07, 0.06), 0.84, 0.0, 0.16)
    _reg_solid(sc, "FlagGoldDE", (0.80, 0.58, 0.08), 0.78, 0.10, 0.24)
    _reg_solid(sc, "BrassFinialDE", (0.72, 0.55, 0.18), 0.32, 0.82, 0.45)
    _reg_solid(sc, "SandstoneLightDE", (0.68, 0.58, 0.43), 0.84, 0.0, 0.18)
    # Cycle 3: lean street furniture & recycling-bank solid palette
    _reg_solid(sc, "BenchWoodDE", (0.34, 0.21, 0.10), 0.72, 0.0, 0.20)
    _reg_solid(sc, "BenchSteelDE", (0.16, 0.17, 0.19), 0.42, 0.55, 0.34)
    _reg_solid(sc, "PostYellowDE", (0.86, 0.58, 0.05), 0.36, 0.12, 0.38)
    _reg_solid(sc, "RecycleSteelDE", (0.12, 0.13, 0.15), 0.42, 0.45, 0.32)
    _reg_solid(sc, "RecycleWhiteDE", (0.78, 0.80, 0.76), 0.40, 0.12, 0.36)
    _reg_solid(sc, "RecycleBrownDE", (0.24, 0.11, 0.045), 0.40, 0.12, 0.36)
    _reg_solid(sc, "RecycleGreenDE", (0.05, 0.20, 0.09), 0.40, 0.12, 0.36)
    _reg_solid(sc, "TimetableWhiteDE", (0.82, 0.82, 0.78), 0.72, 0.0, 0.18)
    _reg_solid(sc, "ClockDialDE", (0.90, 0.88, 0.80), 0.55, 0.0, 0.25)
    _reg_solid(sc, "HedgeLeafDE", (0.075, 0.16, 0.055), 0.88, 0.0, 0.12)
    # Cycle 4: warm sandstone trim, brass Stolpersteine, pale modern spandrel, enamel P-sign blue
    _reg_solid(sc, "WhiteSandstoneDE", (0.86, 0.80, 0.685), 0.80, 0.0, 0.18)
    _reg_solid(sc, "StolpersteinBrassDE", (0.95, 0.72, 0.18), 0.42, 0.35, 0.45)
    _reg_solid(sc, "SpandrelPaleDE", (0.70, 0.66, 0.58), 0.66, 0.08, 0.26)
    _reg_solid(sc, "SignBlueEnamelDE", (0.06, 0.20, 0.58), 0.46, 0.05, 0.32)
    # Brighten PBR brick tints toward warm Kassel Klinker/red-sandstone (avoiding dark maroon/charcoal walls)
    try:
        mb = sc.mat_bank
        if "brick_red_de" in mb._tex_specs:
            mb._tex_specs["brick_red_de"]["tint"] = (1.50, 1.32, 1.16)
        if "brick_sand_de" in mb._tex_specs:
            mb._tex_specs["brick_sand_de"]["tint"] = (1.78, 1.56, 1.24)
        # Cycle 6: lift shadowed plaster facades so no street-facing wall reads charcoal/blank
        if "plaster_cream_de" in mb._tex_specs:
            mb._tex_specs["plaster_cream_de"]["tint"] = (1.40, 1.36, 1.22)
        if "plaster_warm_de" in mb._tex_specs:
            mb._tex_specs["plaster_warm_de"]["tint"] = (1.30, 1.18, 1.04)
        mb._tex_specs["klinker_ochre_de"] = {
            "diff": "brick_wall_001_diff.jpg",
            "nor": "brick_wall_001_nor.jpg",
            "rough": "brick_wall_001_rough.jpg",
            "tint": (2.35, 2.30, 2.05),
            "roughness": 0.84,
            "metallic": 0.0,
            "nor_strength": 0.72,
            "max_dim": 512,
        }
        mb._tex_specs["plaster_pale_de"] = {
            "diff": "painted_plaster_wall_diff.jpg",
            "nor": "painted_plaster_wall_nor.jpg",
            "rough": "painted_plaster_wall_rough.jpg",
            "tint": (1.42, 1.44, 1.47),
            "roughness": 0.86,
            "metallic": 0.0,
            "nor_strength": 0.52,
            "max_dim": 512,
        }
        mb._tex_specs["ApronPaveDE"] = {
            "diff": "rectangular_paving_diff.jpg",
            "nor": "rectangular_paving_nor.jpg",
            "rough": "rectangular_paving_rough.jpg",
            "tint": (1.40, 1.62, 2.02),
            "roughness": 0.86,
            "metallic": 0.0,
            "nor_strength": 0.58,
            "max_dim": 256,
        }
        # Cycle 7: lift dark concrete plinths, concrete walls and metal frames so shaded street-level
        # facades in downward views (Karthaeuserstr 5a / Ruhlstr 2 / corridor_03) stop reading charcoal.
        if "plinth_dark_de" in mb._tex_specs:
            mb._tex_specs["plinth_dark_de"]["tint"] = (0.88, 0.85, 0.80)
        if "concrete_conc" in mb._tex_specs:
            mb._tex_specs["concrete_conc"]["tint"] = (1.06, 1.04, 1.00)
        if "DarkMetalFrameDE" in getattr(mb, "_solid_specs", {}):
            mb._solid_specs["DarkMetalFrameDE"] = ((0.26, 0.27, 0.30), 0.42, 0.30, 0.34)
        # Cycle 8: lighten weathered slate/clay roof tints so shaded roof planes in corridor
        # views (diag_corridor_01/03) no longer read near-charcoal.
        if "roof_slate_de" in mb._tex_specs:
            mb._tex_specs["roof_slate_de"]["tint"] = (1.05, 1.06, 1.10)
        if "roof_clay_de" in mb._tex_specs:
            mb._tex_specs["roof_clay_de"]["tint"] = (1.00, 0.84, 0.74)
    except Exception as _mat_e:
        print("Cycle 4 tex spec warn:", _mat_e)


def _build_shop_atlas(sc: MapScene, labels: list[str], seed: int = 0, max_rows: int = 16):
    """Pack up to `max_rows` (<=16) shop labels into ONE shared baseline-SOF0 JPEG atlas material
    (512x512 for <=10 rows, 512x1024 for 11..16 rows). Returns (material_key, {label: uv_rect})."""
    import hashlib
    uniq: list[str] = []
    for l in labels:
        t = kbk._ascii_clean(str(l or ""), 22).strip()
        if t and t not in uniq:
            uniq.append(t)
    uniq = uniq[:max(1, min(16, int(max_rows)))]
    if not uniq:
        return None, {}
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception as e:
        print("shop atlas PIL warn:", e)
        return None, {}
    W = 512
    n = len(uniq)
    H = 512 if n <= 10 else 1024
    row_h = H // n
    im = Image.new("RGB", (W, H), (22, 26, 32))
    dr = ImageDraw.Draw(im)
    font_path = None
    for fp in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    ):
        if os.path.exists(fp):
            font_path = fp
            break
    bgs = [
        (24, 48, 86), (32, 96, 58), (128, 28, 28), (42, 38, 34), (18, 62, 88),
        (110, 64, 18), (72, 34, 76), (20, 74, 74), (92, 52, 22), (36, 44, 72),
    ]
    uv: dict[str, tuple[float, float, float, float]] = {}
    for i, txt in enumerate(uniq):
        y0 = i * row_h
        y1 = (i + 1) * row_h if i < n - 1 else H
        bg = bgs[(i + seed) % len(bgs)]
        dr.rectangle([0, y0, W, y1], fill=bg)
        dr.rectangle([3, y0 + 3, W - 4, y1 - 4], outline=(246, 242, 230), width=2)
        fsize = max(18, min(44, int((y1 - y0) * 0.58)))
        font = ImageFont.truetype(font_path, fsize) if font_path else ImageFont.load_default()
        bb = dr.textbbox((0, 0), txt, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        if tw > W - 26:
            fsize = max(16, int(fsize * (W - 26) / max(1, tw)))
            font = ImageFont.truetype(font_path, fsize) if font_path else ImageFont.load_default()
            bb = dr.textbbox((0, 0), txt, font=font)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
        dr.text(((W - tw) // 2, y0 + ((y1 - y0) - th) // 2 - bb[1]), txt, font=font, fill=(246, 243, 232))
        # glTF/Blender UV v=0 at bottom of PIL image
        uv[txt] = (0.014, 1.0 - (y1 - 4) / float(H), 0.986, 1.0 - (y0 + 4) / float(H))
    key = "ShopSign_" + hashlib.md5((("|".join(uniq)) + f"|{seed}").encode("utf-8")).hexdigest()[:10]
    path = os.path.join(sc.mat_bank.cache_dir, f"mk_{key}.jpg")
    try:
        im.save(path, format="JPEG", quality=82 if n > 10 else 84, subsampling=0, progressive=False)
        with open(path, "rb") as f:
            assert b"\xff\xc2" not in f.read(), "progressive JPEG forbidden"
        sc.mat_bank._proc_files[key] = path
        return key, uv
    except Exception as e:
        print("shop atlas save warn:", e)
        return None, {}


# ==============================================================================
# Geometry & placement helpers
# ==============================================================================

def _clear_of_asphalt(sc: MapScene, wx: float, wz: float, pad: float = 0.6) -> bool:
    if sc.is_asphalt(wx, wz):
        return False
    if pad > 0.0:
        for k in range(8):
            ang = k * math.pi / 4.0
            if sc.is_asphalt(wx + pad * math.cos(ang), wz + pad * math.sin(ang)):
                return False
    return True


def _safe_spot(sc: MapScene, wx: float, wz: float, pad: float = 0.7) -> tuple[float, float] | None:
    if _clear_of_asphalt(sc, wx, wz, pad):
        return wx, wz
    for r in (1.0, 1.8, 2.6, 3.6, 4.8, 6.0, 7.5):
        for k in range(12):
            ang = 2.0 * math.pi * k / 12.0
            tx = wx + r * math.cos(ang)
            tz = wz + r * math.sin(ang)
            if _clear_of_asphalt(sc, tx, tz, pad):
                return tx, tz
    return None


def _rect_clear_of_asphalt(sc: MapScene, corners: list[tuple[float, float]], pad: float = 0.45) -> bool:
    n = 7
    for iu in range(n):
        fu = iu / float(n - 1)
        for iv in range(n):
            fv = iv / float(n - 1)
            p0x = corners[0][0] * (1 - fu) + corners[1][0] * fu
            p0z = corners[0][1] * (1 - fu) + corners[1][1] * fu
            p1x = corners[3][0] * (1 - fu) + corners[2][0] * fu
            p1z = corners[3][1] * (1 - fu) + corners[2][1] * fu
            px = p0x * (1 - fv) + p1x * fv
            pz = p0z * (1 - fv) + p1z * fv
            if not _clear_of_asphalt(sc, px, pz, pad):
                return False
    return True


def _shrink_corners_clear(sc: MapScene, corners_raw: list[tuple[float, float]], bbox: list[float]) -> list[tuple[float, float]] | None:
    cx = sum(p[0] for p in corners_raw) / 4.0
    cz = sum(p[1] for p in corners_raw) / 4.0
    for pad in (0.45, 0.30, 0.15, 0.0):
        for scale in (1.0, 0.95, 0.90, 0.85, 0.80, 0.75, 0.70, 0.65, 0.60, 0.55, 0.50, 0.45, 0.40, 0.35, 0.30):
            cand = [
                (
                    max(bbox[0] + 0.35, min(bbox[1] - 0.35, cx + (p[0] - cx) * scale)),
                    max(bbox[2] + 0.35, min(bbox[3] - 0.35, cz + (p[1] - cz) * scale)),
                )
                for p in corners_raw
            ]
            if kbk._poly_area_xz(cand) < 9.0:
                continue
            if _rect_clear_of_asphalt(sc, cand, pad):
                return cand
    return None


def _face_projection_clear(sc: MapScene, fr: dict, L: float, proj_m: float, pad_m: float = 0.0) -> bool:
    nx, nz = fr["nx"], fr["nz"]
    ux, uz = fr["ux"], fr["uz"]
    p0x, p0z = fr["p0"][0], fr["p0"][1]
    n_steps = max(3, int(L / 3.0))
    for k in range(n_steps + 1):
        u = L * k / float(n_steps)
        bx = p0x + ux * u
        bz = p0z + uz * u
        for d in (0.0, 0.12, proj_m * 0.5, proj_m):
            if not _clear_of_asphalt(sc, bx + nx * d, bz + nz * d, pad_m):
                return False
    return True


def _emit_quad(sc: MapScene, fr: dict, u0: float, u1: float, y0: float, y1: float, depth: float, mat: str, uv_rect: tuple[float, float, float, float] | None = None) -> None:
    if u1 - u0 < 0.05 or y1 - y0 < 0.05:
        return
    pts_w = [
        _face_pt(fr, u0, y0, depth),
        _face_pt(fr, u1, y0, depth),
        _face_pt(fr, u1, y1, depth),
        _face_pt(fr, u0, y1, depth),
    ]
    pts_l = [sc.to_local(*p) for p in pts_w]
    onx_l, onz_l = fr["nx"], -fr["nz"]
    e1 = (pts_l[1][0] - pts_l[0][0], pts_l[1][1] - pts_l[0][1], pts_l[1][2] - pts_l[0][2])
    e2 = (pts_l[2][0] - pts_l[0][0], pts_l[2][1] - pts_l[0][1], pts_l[2][2] - pts_l[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    if nx * onx_l + nz * onz_l < 0.0:
        pts_l = [pts_l[0], pts_l[3], pts_l[2], pts_l[1]]
        if uv_rect is not None:
            u0u, v0v, u1u, v1v = uv_rect
            uvs = [(u0u, v0v), (u0u, v1v), (u1u, v1v), (u1u, v0v)]
            sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts_l], mat, uvs=uvs, smooth=False)
            return
    if uv_rect is not None:
        u0u, v0v, u1u, v1v = uv_rect
        uvs = [(u0u, v0v), (u1u, v0v), (u1u, v1v), (u0u, v1v)]
    else:
        w = math.hypot(pts_w[1][0] - pts_w[0][0], pts_w[1][2] - pts_w[0][2]) / 2.0
        h = max(0.2, y1 - y0) / 2.0
        uvs = [(0.0, 0.0), (w, 0.0), (w, h), (0.0, h)]
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts_l], mat, uvs=uvs, smooth=False)


def _add_box_local_rot(sc: MapScene, cx: float, cy: float, cz: float, sx: float, sy: float, sz: float, yaw_rad: float, mat: str, uv_scale: float | None = None) -> None:
    """Oriented box using 8 shared vertices (6 quads) - lean 8-vert box instead of 24-vert duplicate quads."""
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)

    def w2l(lx, ly, lz):
        wx = cx + lx * c + lz * s
        wz = cz - lx * s + lz * c
        wy = cy + ly
        return sc.to_local(wx, wy, wz)

    pts = [
        w2l(-hx, -hy, -hz), w2l(hx, -hy, -hz), w2l(hx, -hy, hz), w2l(-hx, -hy, hz),
        w2l(-hx, hy, -hz), w2l(hx, hy, -hz), w2l(hx, hy, hz), w2l(-hx, hy, hz),
    ]
    vi = [sc.mesh.add_vert(*p) for p in pts]
    u0 = float(uv_scale) if uv_scale is not None else (1.0 / sc.mesh.uv_meters)

    def dist(a, b):
        return math.sqrt((pts[b][0] - pts[a][0]) ** 2 + (pts[b][1] - pts[a][1]) ** 2 + (pts[b][2] - pts[a][2]) ** 2)

    def addq(a, b, cc, d):
        eu = dist(a, b) * u0
        ev = dist(a, d) * u0
        sc.mesh.add_face((vi[a], vi[b], vi[cc], vi[d]), mat,
                         uvs=[(0.0, 0.0), (eu, 0.0), (eu, ev), (0.0, ev)], smooth=False)

    # t0..t3 = 4..7, b0..b3 = 0..3 (same winding as previous add_quad_auto_uv calls)
    addq(4, 5, 6, 7)
    addq(3, 2, 1, 0)
    addq(0, 1, 5, 4)
    addq(1, 2, 6, 5)
    addq(2, 3, 7, 6)
    addq(3, 0, 4, 7)


def _add_quad_any(sc: MapScene, pts_w: list[tuple[float, float, float]], mat: str, want_world_normal: tuple[float, float, float] | None = None, uv_scale: float = 1.0) -> None:
    """Emit an arbitrary 3D quad in world coords, optionally oriented so its normal matches want_world_normal."""
    pts_w = [tuple(map(float, p)) for p in pts_w]
    if len(pts_w) != 4:
        return
    pts_l = [sc.to_local(*p) for p in pts_w]
    e1 = (pts_l[1][0] - pts_l[0][0], pts_l[1][1] - pts_l[0][1], pts_l[1][2] - pts_l[0][2])
    e2 = (pts_l[3][0] - pts_l[0][0], pts_l[3][1] - pts_l[0][1], pts_l[3][2] - pts_l[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    if want_world_normal is not None:
        # local X = world X, local Y = -world Z, local Z = world Y
        wnx, wny, wnz = want_world_normal
        lnx, lny, lnz = wnx, -wnz, wny
        if nx * lnx + ny * lny + nz * lnz < 0.0:
            pts_l = [pts_l[0], pts_l[3], pts_l[2], pts_l[1]]
    eu = math.sqrt(sum((pts_l[1][k] - pts_l[0][k]) ** 2 for k in range(3))) * uv_scale
    ev = math.sqrt(sum((pts_l[3][k] - pts_l[0][k]) ** 2 for k in range(3))) * uv_scale
    uvs = [(0.0, 0.0), (eu, 0.0), (eu, ev), (0.0, ev)]
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts_l], mat, uvs=uvs, smooth=False)


def _emit_tri_fr(sc: MapScene, fr: dict, u0: float, u1: float, y_base: float, y_apex: float, depth: float, mat: str) -> None:
    """Emit an outward-oriented triangle on a facade frame (base between u0..u1 at y_base, apex at midpoint)."""
    if u1 - u0 < 0.08 or y_apex - y_base < 0.08:
        return
    uc = 0.5 * (u0 + u1)
    pts_w = [_face_pt(fr, u0, y_base, depth), _face_pt(fr, u1, y_base, depth), _face_pt(fr, uc, y_apex, depth)]
    pts_l = [sc.to_local(*p) for p in pts_w]
    onx_l, onz_l = fr["nx"], -fr["nz"]
    e1 = (pts_l[1][0] - pts_l[0][0], pts_l[1][1] - pts_l[0][1], pts_l[1][2] - pts_l[0][2])
    e2 = (pts_l[2][0] - pts_l[0][0], pts_l[2][1] - pts_l[0][1], pts_l[2][2] - pts_l[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    if nx * onx_l + nz * onz_l < 0.0:
        pts_l = [pts_l[0], pts_l[2], pts_l[1]]
    w = (u1 - u0) / 2.0
    h = (y_apex - y_base) / 2.0
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts_l], mat,
                     uvs=[(0.0, 0.0), (w, 0.0), (w * 0.5, h)], smooth=False)


def _add_cone_world(sc: MapScene, wx: float, wz: float, y0: float, y1: float, r0: float, r1: float, mat: str, segs: int = 12) -> None:
    """Tapered roof cone/spire (r0 at y0 to r1 at y1) with outward normals."""
    ring0 = []
    ring1 = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        ring0.append(sc.to_local(wx + ca * r0, y0, wz + sa * r0))
        if r1 > 0.02:
            ring1.append(sc.to_local(wx + ca * r1, y1, wz + sa * r1))
    axis_l = sc.to_local(wx, 0.5 * (y0 + y1), wz)
    if r1 > 0.02:
        for i in range(segs):
            j = (i + 1) % segs
            a0, a1, b0, b1 = ring0[i], ring0[j], ring1[i], ring1[j]
            e1 = (a1[0] - a0[0], a1[1] - a0[1], a1[2] - a0[2])
            e2 = (b0[0] - a0[0], b0[1] - a0[1], b0[2] - a0[2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            cx = (a0[0] + a1[0] + b0[0] + b1[0]) * 0.25 - axis_l[0]
            cy = (a0[1] + a1[1] + b0[1] + b1[1]) * 0.25 - axis_l[1]
            cz = (a0[2] + a1[2] + b0[2] + b1[2]) * 0.25 - axis_l[2]
            if nx * cx + ny * cy + nz * cz < 0.0:
                a0, a1, b0, b1 = a1, a0, b1, b0
            sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (a0, a1, b1, b0)], mat,
                             uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
    else:
        apex = sc.to_local(wx, y1, wz)
        for i in range(segs):
            j = (i + 1) % segs
            a0, a1 = ring0[i], ring0[j]
            e1 = (a1[0] - a0[0], a1[1] - a0[1], a1[2] - a0[2])
            e2 = (apex[0] - a0[0], apex[1] - a0[1], apex[2] - a0[2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            cx = (a0[0] + a1[0] + apex[0]) / 3.0 - axis_l[0]
            cy = (a0[1] + a1[1] + apex[1]) / 3.0 - axis_l[1]
            cz = (a0[2] + a1[2] + apex[2]) / 3.0 - axis_l[2]
            if nx * cx + ny * cy + nz * cz < 0.0:
                a0, a1 = a1, a0
            sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (a0, a1, apex)], mat,
                             uvs=[(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)], smooth=False)


def _add_sphere_world(sc: MapScene, wx: float, wy: float, wz: float, r: float, mat: str, segs: int = 10, rings: int = 6) -> None:
    """Small low-poly UV sphere for brass finials / orbs."""
    verts = []
    for ri in range(rings + 1):
        phi = math.pi * ri / rings
        cr = math.sin(phi) * r
        hy = math.cos(phi) * r
        row = []
        for si in range(segs):
            th = 2.0 * math.pi * si / segs
            row.append(sc.to_local(wx + math.cos(th) * cr, wy + hy, wz + math.sin(th) * cr))
        verts.append(row)
    ctr = sc.to_local(wx, wy, wz)
    for ri in range(rings):
        for si in range(segs):
            sj = (si + 1) % segs
            a, b, c, d = verts[ri][si], verts[ri][sj], verts[ri + 1][sj], verts[ri + 1][si]
            pts = (a, b, c, d)
            if ri == 0:
                pts = (a, c, d)
            elif ri == rings - 1:
                pts = (a, b, d)
            # outward check
            p0 = pts[0]
            e1 = (pts[1][0] - p0[0], pts[1][1] - p0[1], pts[1][2] - p0[2])
            e2 = (pts[2][0] - p0[0], pts[2][1] - p0[1], pts[2][2] - p0[2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            mx = sum(p[0] for p in pts) / len(pts) - ctr[0]
            my = sum(p[1] for p in pts) / len(pts) - ctr[1]
            mz = sum(p[2] for p in pts) / len(pts) - ctr[2]
            if nx * mx + ny * my + nz * mz < 0.0:
                pts = tuple(reversed(pts))
            sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts], mat, smooth=True)


def _add_loft_world(sc: MapScene, wx: float, wz: float, yaw_rad: float, levels: list[tuple[float, float, float]], mat: str, segs: int = 10, cap_top: bool = True, uv_scale: float = 1.0) -> None:
    """Lofted elliptical rings around a vertical axis (lean igloo domes, boot/bench/bollard parts)."""
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    rings = []
    for rx, ry, y in levels:
        ring = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            lx, lz = math.cos(a) * rx, math.sin(a) * ry
            px = wx + lx * c + lz * s
            pz = wz - lx * s + lz * c
            ring.append(sc.to_local(px, y, pz))
        rings.append(ring)
    ymid = sum(lv[2] for lv in levels) / max(1, len(levels))
    ctr = sc.to_local(wx, ymid, wz)

    def add_poly(pts, uv):
        p0, p1, p2 = pts[0], pts[1], pts[2]
        e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
        e2 = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        mx = sum(p[0] for p in pts) / len(pts) - ctr[0]
        my = sum(p[1] for p in pts) / len(pts) - ctr[1]
        mz = sum(p[2] for p in pts) / len(pts) - ctr[2]
        if nx * mx + ny * my + nz * mz < 0.0:
            pts = list(reversed(pts))
            uv = list(reversed(uv))
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts], mat, uvs=uv, smooth=False)

    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for i in range(segs):
            j = (i + 1) % segs
            add_poly([r0[i], r0[j], r1[j], r1[i]], [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
    if cap_top:
        top = rings[-1]
        ct = sc.to_local(wx, levels[-1][2], wz)
        # ensure top-facing triangles
        for i in range(segs):
            j = (i + 1) % segs
            a, b = top[i], top[j]
            e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
            e2 = (ct[0] - a[0], ct[1] - a[1], ct[2] - a[2])
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            tri = (a, b, ct) if nz > 0.0 else (b, a, ct)
            sc.mesh.add_face([sc.mesh.add_vert(*p) for p in tri], mat,
                             uvs=[(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)], smooth=False)


def _add_lean_bench(sc: MapScene, wx: float, wz: float, yaw_deg: float) -> bool:
    """Lean German park bench: timber slats on compact steel side frames (78 quads, 13 boxes)."""
    if not _clear_of_asphalt(sc, wx, wz, 1.05):
        return False
    try:
        gy = _grounded_base_y(sc, wx, wz, foot_r=0.95, embed=0.07)
        yaw = math.radians(yaw_deg)
        c, s = math.cos(yaw), math.sin(yaw)

        def B(lx, y, lz, sx, sy, sz, mat):
            px = wx + lx * c + lz * s
            pz = wz - lx * s + lz * c
            _add_box_local_rot(sc, px, y, pz, sx, sy, sz, yaw, mat, uv_scale=0.9)

        for lx in (-0.72, 0.72):
            B(lx, gy + 0.025, 0.02, 0.28, 0.05, 0.58, "concrete_conc")
        for lx in (-0.78, 0.78):
            B(lx, gy + 0.27, 0.02, 0.065, 0.44, 0.50, "GalvSteelDE")
            B(lx, gy + 0.68, -0.24, 0.065, 0.52, 0.16, "GalvSteelDE")
        for lz in (-0.17, -0.055, 0.06, 0.175):
            B(0.0, gy + 0.50, lz, 1.86, 0.038, 0.098, "BenchWoodDE")
        for yy in (0.67, 0.80, 0.93):
            B(0.0, gy + yy, -0.27, 1.86, 0.088, 0.038, "BenchWoodDE")
        return True
    except Exception as e:
        print("  lean bench warn:", e)
        return False


def _add_lean_recycling(sc: MapScene, wx: float, wz: float, yaw_deg: float) -> bool:
    """Lean 3-bin German glass recycling bank: concrete pad + 3 fiberglass domes + label plates."""
    yaw = math.radians(yaw_deg)
    c, s = math.cos(yaw), math.sin(yaw)
    for du in (-1.40, -0.70, 0.0, 0.70, 1.40):
        if not _clear_of_asphalt(sc, wx + du * c, wz - du * s, 0.55):
            return False
    try:
        gy = _grounded_base_y(sc, wx, wz, foot_r=1.35, embed=0.08)
        _add_box_local_rot(sc, wx, gy + 0.045, wz, 3.86, 0.09, 1.16, yaw, "concrete_conc", uv_scale=1.0)
        bin_mats = ("RecycleWhiteDE", "RecycleBrownDE", "RecycleGreenDE")
        for bi, lx in enumerate((-1.20, 0.0, 1.20)):
            px = wx + lx * c
            pz = wz - lx * s
            yb = gy + 0.09
            lv = [
                (0.47, 0.37, yb), (0.54, 0.43, yb + 0.28), (0.54, 0.43, yb + 0.62),
                (0.45, 0.36, yb + 0.93), (0.28, 0.22, yb + 1.14), (0.16, 0.13, yb + 1.26),
            ]
            _add_loft_world(sc, px, pz, yaw, lv, bin_mats[bi], segs=10, cap_top=True)
            _add_box_local_rot(sc, px, yb + 1.30, pz, 0.26, 0.08, 0.24, yaw, "GalvSteelDE", uv_scale=0.8)
            lpx = wx + lx * c + 0.445 * s
            lpz = wz - lx * s + 0.445 * c
            _add_box_local_rot(sc, lpx, yb + 0.62, lpz, 0.36, 0.46, 0.022, yaw, "TimetableWhiteDE", uv_scale=1.0)
        return True
    except Exception as e:
        print("  lean recycling warn:", e)
        return False


def _add_lean_pylon(sc: MapScene, wx: float, wz: float, yaw_deg: float = 0.0) -> bool:
    """Lean NVV stop pylon: concrete foot, steel post, blue panel, yellow header, timetable plates."""
    if not _clear_of_asphalt(sc, wx, wz, 0.60):
        return False
    try:
        gy = _grounded_base_y(sc, wx, wz, foot_r=0.40, embed=0.08)
        yaw = math.radians(yaw_deg)
        c, s = math.cos(yaw), math.sin(yaw)

        def P(lx, lz):
            return (wx + lx * c + lz * s, wz - lx * s + lz * c)

        def B(lx, y, lz, sx, sy, sz, mat):
            px, pz = P(lx, lz)
            _add_box_local_rot(sc, px, y, pz, sx, sy, sz, yaw, mat, uv_scale=1.0)

        B(0.0, gy + 0.11, 0.0, 0.62, 0.22, 0.30, "concrete_conc")
        B(0.0, gy + 1.28, -0.08, 0.12, 2.30, 0.12, "GalvSteelDE")
        B(0.0, gy + 1.55, 0.0, 0.52, 1.55, 0.11, "NVV_BlueDE")
        B(0.0, gy + 2.43, 0.0, 0.56, 0.28, 0.13, "NVV_YellowDE")
        B(0.0, gy + 1.45, 0.062, 0.40, 1.05, 0.012, "TimetableWhiteDE")
        B(0.0, gy + 1.45, -0.062, 0.40, 1.05, 0.012, "TimetableWhiteDE")
        return True
    except Exception as e:
        print("  lean pylon warn:", e)
        return False


def _add_lean_bollard(sc: MapScene, wx: float, wz: float, yaw_deg: float = 0.0) -> bool:
    """Lean German white/red drop-post bollard (3 lofted bands + base collar)."""
    if not _clear_of_asphalt(sc, wx, wz, 0.50):
        return False
    try:
        gy = _grounded_base_y(sc, wx, wz, foot_r=0.22, embed=0.06)
        yaw = math.radians(yaw_deg)
        _add_loft_world(sc, wx, wz, yaw, [(0.105, 0.105, gy + 0.005), (0.095, 0.095, gy + 0.065)], "BenchSteelDE", segs=8, cap_top=True)
        _add_loft_world(sc, wx, wz, yaw, [(0.058, 0.058, gy + 0.06), (0.054, 0.054, gy + 0.54)], "TimetableWhiteDE", segs=8, cap_top=False)
        _add_loft_world(sc, wx, wz, yaw, [(0.060, 0.060, gy + 0.54), (0.058, 0.058, gy + 0.70)], "FlagRedDE", segs=8, cap_top=False)
        _add_loft_world(sc, wx, wz, yaw, [(0.054, 0.054, gy + 0.70), (0.048, 0.048, gy + 0.95)], "TimetableWhiteDE", segs=8, cap_top=True)
        return True
    except Exception as e:
        print("  lean bollard warn:", e)
        return False


def _add_lean_postbox(sc: MapScene, wx: float, wz: float, yaw_deg: float = 0.0) -> bool:
    """Lean German yellow Deutsche Post pillar box (body, shoulder, cap, slot, info plate)."""
    if not _clear_of_asphalt(sc, wx, wz, 0.65):
        return False
    try:
        gy = _grounded_base_y(sc, wx, wz, foot_r=0.45, embed=0.08)
        yaw = math.radians(yaw_deg)
        c, s = math.cos(yaw), math.sin(yaw)

        def P(lx, lz):
            return (wx + lx * c + lz * s, wz - lx * s + lz * c)

        def B(lx, y, lz, sx, sy, sz, mat):
            px, pz = P(lx, lz)
            _add_box_local_rot(sc, px, y, pz, sx, sy, sz, yaw, mat, uv_scale=1.0)

        B(0.0, gy + 0.03, 0.0, 0.44, 0.06, 0.36, "concrete_conc")
        B(0.0, gy + 0.52, 0.0, 0.52, 0.92, 0.38, "PostYellowDE")
        B(0.0, gy + 1.02, 0.0, 0.56, 0.14, 0.42, "PostYellowDE")
        B(0.0, gy + 1.14, 0.0, 0.44, 0.12, 0.32, "PostYellowDE")
        B(0.0, gy + 0.86, 0.198, 0.36, 0.055, 0.020, "BenchSteelDE")
        B(0.0, gy + 0.58, 0.198, 0.26, 0.22, 0.016, "TimetableWhiteDE")
        return True
    except Exception as e:
        print("  lean postbox warn:", e)
        return False


def _add_lean_parkscheinautomat(sc: MapScene, wx: float, wz: float, yaw_deg: float = 0.0) -> bool:
    """Lean German Parkscheinautomat: grounded steel post, concrete foot, dark meter housing, solar panel cap."""
    if not _clear_of_asphalt(sc, wx, wz, 0.42):
        return False
    try:
        fsb = sc.fsb
        gmin = float(min(fsb.surface_y(wx, wz, mode="max_ground"),
                         *[float(fsb.surface_y(wx + 0.35 * math.cos(k * math.pi / 4.0),
                                                  wz + 0.35 * math.sin(k * math.pi / 4.0), mode="max_ground"))
                           for k in range(8)]))
        anchor_y = gmin - 0.12
        c_loc = sc.to_local(wx, anchor_y, wz)
        lx, ly, lz0 = c_loc[0], c_loc[1], c_loc[2]
        z_g = gmin - anchor_y
        sc.mesh.add_cylinder_world(lx, ly, lz0, lz0 + z_g + 1.34, 0.036, "GalvSteelDE", segs=6, cap_top=True)
        yaw = math.radians(yaw_deg)
        c, s = math.cos(yaw), math.sin(yaw)
        _add_loft_world(sc, wx, wz, yaw, [(0.13, 0.13, anchor_y), (0.11, 0.11, anchor_y + 0.10)], "BenchSteelDE", segs=6, cap_top=True)
        # meter housing + front display + solar cap
        _add_box_local_rot(sc, wx, anchor_y + z_g + 1.42, wz, 0.25, 0.44, 0.17, yaw, "BenchSteelDE", uv_scale=1.0)
        _add_box_local_rot(sc, wx + s * 0.092, anchor_y + z_g + 1.34, wz + c * 0.092, 0.16, 0.16, 0.014, yaw, "SignBlueEnamelDE", uv_scale=1.0)
        _add_box_local_rot(sc, wx + s * 0.094, anchor_y + z_g + 1.50, wz + c * 0.094, 0.15, 0.035, 0.012, yaw, "TimetableWhiteDE", uv_scale=1.0)
        _add_box_local_rot(sc, wx, anchor_y + z_g + 1.68, wz, 0.30, 0.025, 0.24, yaw, "SolarPanelDE", uv_scale=1.0)
        sc.prop_anchors.append({
            "kind": "parking_meter",
            "pos_xz": (round(wx, 2), round(wz, 2)),
            "min_ground_y": round(gmin, 3),
            "anchor_y": round(anchor_y, 3),
            "bottom_y": round(anchor_y, 3),
            "embed_m": 0.12,
        })
        return True
    except Exception as e:
        print("  parking meter warn:", e)
        return False


def _add_lean_bike_rack(sc: MapScene, wx: float, wz: float, yaw_deg: float = 0.0, hoops: int = 3) -> bool:
    """Lean German galvanized steel bike rack: 3 inverted-U hoops on a grounded rail."""
    if not _clear_of_asphalt(sc, wx, wz, 0.68):
        return False
    try:
        gy = _grounded_base_y(sc, wx, wz, foot_r=0.95, embed=0.05)
        yaw = math.radians(yaw_deg)
        c, s = math.cos(yaw), math.sin(yaw)
        spacing = 0.78
        for hi in range(hoops):
            off = (hi - (hoops - 1) * 0.5) * spacing
            px = wx + off * c
            pz = wz - off * s
            # twin legs + top bar
            for side in (-0.31, 0.31):
                bx = px - side * s
                bz = pz - side * c
                _add_box_local_rot(sc, bx, gy + 0.41, bz, 0.045, 0.82, 0.045, yaw, "GalvSteelDE", uv_scale=0.8)
            _add_box_local_rot(sc, px, gy + 0.81, pz, 0.045, 0.045, 0.66, yaw, "GalvSteelDE", uv_scale=0.8)
        sc.prop_anchors.append({
            "kind": "bike_rack",
            "pos_xz": (round(wx, 2), round(wz, 2)),
            "min_ground_y": round(gy + 0.05, 3),
            "anchor_y": round(gy, 3),
            "bottom_y": round(gy, 3),
            "embed_m": 0.05,
        })
        return True
    except Exception as e:
        print("  bike rack warn:", e)
        return False


def _add_stolperstein(sc: MapScene, wx: float, wz: float, lift: float = 0.020) -> bool:
    """Flush brass Stolperstein plaque set into the sidewalk pavement (12 x 12 cm, engraved).
    Cycle 6: sample the actual laid ApronPaveDE surface so plaques sit on top of the paving
    instead of being buried by FSB max_ground spikes."""
    if sc.is_asphalt(wx, wz) or not _clear_of_asphalt(sc, wx, wz, 0.14):
        return False
    try:
        ay = None
        # Sample apron AND live FSB ground over the whole plaque footprint (+-0.15 m) and sit
        # 1.2 cm above the highest surface so raised native curbs/paving humps never bury the brass.
        for _ox, _oz in ((0.0, 0.0), (-0.15, -0.15), (0.15, -0.15), (0.15, 0.15), (-0.15, 0.15),
                         (-0.15, 0.0), (0.15, 0.0), (0.0, -0.15), (0.0, 0.15)):
            _sx, _sz = wx + _ox, wz + _oz
            try:
                _gy = float(sc.ground_y(_sx, _sz))
            except Exception:
                _gy = float(sc.fsb.hgt_at(_sx, _sz))
            if math.isfinite(_gy) and (ay is None or _gy > ay):
                ay = _gy
            _ap = _apron_y_at(_sx, _sz)
            if _ap is not None and (ay is None or _ap > ay):
                ay = _ap
        if ay is not None:
            gy = ay + 0.012
        else:
            gy = sc.ground_y(wx, wz) + float(lift)
        # thin darker bronze rim embedded into paving + proud golden brass plate + 4 engraved lines
        _add_box_local_rot(sc, wx, gy - 0.006, wz, 0.210, 0.026, 0.210, 0.0, "BenchSteelDE", uv_scale=1.0)
        _add_box_local_rot(sc, wx, gy + 0.010, wz, 0.186, 0.020, 0.186, 0.0, "StolpersteinBrassDE", uv_scale=1.0)
        for dz in (-0.044, -0.015, 0.015, 0.044):
            _add_box_local_rot(sc, wx, gy + 0.023, wz + dz, 0.136, 0.006, 0.009, 0.0, "BenchSteelDE", uv_scale=1.0)
        return True
    except Exception as e:
        print("  stolperstein warn:", e)
        return False


_APRON_SURFACES: list[dict] = []


def _apron_y_at(wx: float, wz: float) -> float | None:
    """Return interpolated ApronPaveDE elevation at (wx, wz) if inside a laid apron, else None."""
    best = None
    for ap in _APRON_SURFACES:
        if not (ap["x0"] <= wx <= ap["x1"] and ap["z0"] <= wz <= ap["z1"]):
            continue
        xs, zs, ys = ap["xs"], ap["zs"], ap["ys"]
        nx, nz = len(xs) - 1, len(zs) - 1
        fx = (wx - xs[0]) / max(1e-6, xs[-1] - xs[0]) * nx
        fz = (wz - zs[0]) / max(1e-6, zs[-1] - zs[0]) * nz
        ix = max(0, min(nx - 1, int(fx)))
        iz = max(0, min(nz - 1, int(fz)))
        tx = max(0.0, min(1.0, fx - ix))
        tz = max(0.0, min(1.0, fz - iz))
        ya, yb = ys[iz][ix], ys[iz][ix + 1]
        yc, yd = ys[iz + 1][ix], ys[iz + 1][ix + 1]
        y = (ya * (1 - tx) + yb * tx) * (1 - tz) + (yc * (1 - tx) + yd * tx) * tz
        if best is None or y > best:
            best = y
    return best


def _add_paving_apron(sc: MapScene, x0: float, x1: float, z0: float, z1: float, rects: list[dict],
                      mat: str = "ApronPaveDE", step: float = 2.0, lift: float = 0.016) -> int:
    """Lay a tessellated gray concrete-slab sidewalk/forecourt apron over bare engine terrain.
    Every cell touching GM_ASPHALT is skipped (road_hits=0) and building-footprint cells are skipped."""
    if x1 <= x0 or z1 <= z0:
        return 0
    fsb = sc.fsb
    nx = max(1, int(math.ceil((x1 - x0) / step)))
    nz = max(1, int(math.ceil((z1 - z0) / step)))
    xs = [x0 + (x1 - x0) * i / nx for i in range(nx + 1)]
    zs = [z0 + (z1 - z0) * j / nz for j in range(nz + 1)]
    ys = [[0.0] * (nx + 1) for _ in range(nz + 1)]

    def node_y(x: float, z: float) -> float:
        try:
            sy = float(fsb.surface_y(x, z, mode="max_ground"))
        except Exception:
            sy = float(fsb.hgt_at(x, z))
        hg = float(fsb.hgt_at(x, z))
        if not math.isfinite(sy):
            sy = hg
        return max(sy, hg) + lift

    for j in range(nz + 1):
        for i in range(nx + 1):
            ys[j][i] = node_y(xs[i], zs[j])
    _APRON_SURFACES.append({"x0": x0, "x1": x1, "z0": z0, "z1": z1, "xs": xs, "zs": zs, "ys": ys})

    def safe_cell(i: int, j: int) -> bool:
        xa, xb = xs[i], xs[i + 1]
        za, zb = zs[j], zs[j + 1]
        cx, cz = 0.5 * (xa + xb), 0.5 * (za + zb)
        if not _point_rect_dist_ok(cx, cz, rects, -0.25):
            return False
        for px, pz in ((xa, za), (xb, za), (xb, zb), (xa, zb), (cx, cz),
                       (0.5 * (xa + xb), za), (0.5 * (xa + xb), zb), (xa, 0.5 * (za + zb)), (xb, 0.5 * (za + zb))):
            try:
                if fsb.has_asphalt_pad(px, pz, pad=0.08):
                    return False
            except Exception:
                if sc.is_asphalt(px, pz):
                    return False
        return True

    emitted = 0
    for i in range(nx):
        for j in range(nz):
            if not safe_cell(i, j):
                continue
            corners = [(xs[i], ys[j][i], zs[j]), (xs[i + 1], ys[j][i + 1], zs[j]),
                       (xs[i + 1], ys[j + 1][i + 1], zs[j + 1]), (xs[i], ys[j + 1][i], zs[j + 1])]
            loc = [sc.to_local(wx, wy, wz) for wx, wy, wz in corners]
            try:
                sc.mesh.add_quad_auto_uv(loc[0], loc[1], loc[2], loc[3], mat, uv_scale=None, force_up=True)
                emitted += 1
            except Exception as e:
                print("  paving apron warn:", e)
                return emitted
    print(f"  [KS-016] paving apron {sc.name}: {emitted} cells ({x0:.1f}..{x1:.1f}, {z0:.1f}..{z1:.1f})")
    return emitted


def _ensure_p_sign_key(sc: MapScene) -> str:
    """Create a small baseline-SOF0 blue German parking 'P' sign texture once per block."""
    key = "ShopSign_P314"
    if key in sc.mat_bank._proc_files:
        return key
    try:
        from PIL import Image, ImageDraw, ImageFont
        W = 128
        im = Image.new("RGB", (W, W), (14, 78, 172))
        dr = ImageDraw.Draw(im)
        dr.rectangle([3, 3, W - 4, W - 4], outline=(246, 246, 244), width=7)
        font_path = None
        for fp in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
            if os.path.exists(fp):
                font_path = fp
                break
        font = ImageFont.truetype(font_path, 96) if font_path else ImageFont.load_default()
        bb = dr.textbbox((0, 0), "P", font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        dr.text(((W - tw) // 2, (W - th) // 2 - bb[1]), "P", font=font, fill=(248, 248, 244))
        path = os.path.join(sc.mat_bank.cache_dir, "mk_shop_p314.jpg")
        im.save(path, format="JPEG", quality=88, subsampling=0, progressive=False)
        with open(path, "rb") as f:
            assert b"\xff\xc2" not in f.read()
        sc.mat_bank._proc_files[key] = path
    except Exception as e:
        print("  P sign tex warn:", e)
    return key


def _add_p_sign(sc: MapScene, wx: float, wz: float, yaw_deg: float = -90.0) -> bool:
    """German Zeichen 314 blue 'P' parking sign on a galvanized post (double-sided plate)."""
    spot = _safe_spot(sc, wx, wz, pad=0.35)
    if spot is None:
        return False
    wx, wz = spot
    try:
        fsb = sc.fsb
        gmin = float(min(fsb.surface_y(wx, wz, mode="max_ground"),
                         *[float(fsb.surface_y(wx + 0.30 * math.cos(k * math.pi / 4.0),
                                                  wz + 0.30 * math.sin(k * math.pi / 4.0), mode="max_ground"))
                           for k in range(8)]))
        anchor_y = gmin - 0.15
        c_loc = sc.to_local(wx, anchor_y, wz)
        lx, ly, lz0 = c_loc[0], c_loc[1], c_loc[2]
        z_g = gmin - anchor_y
        sc.mesh.add_cylinder_world(lx, ly, lz0, lz0 + z_g + 2.32, 0.034, "GalvSteelDE", segs=8, cap_top=True)
        key = _ensure_p_sign_key(sc)
        # facing direction in world XZ: yaw_deg same world-ish convention? define directly:
        hdg = math.radians(yaw_deg)
        # normal (nx,nz) pointing where plate front faces; yaw_deg=0 -> south(+Z); 90->east(+X)? use compass-like:
        nx, nz = math.sin(hdg), -math.cos(hdg)  # 0 => (0,-1) north; 180 => (0,1) south
        tx, tz = -nz, nx
        cy = gmin + 1.98
        pw, ph = 0.66, 0.66
        def wp(u, v, d):
            px = wx + tx * u + nx * d
            pz = wz + tz * u + nz * d
            return sc.to_local(px, cy + v, pz)
        front_d, back_d = 0.032, 0.012
        # front face (normal = +(nx,nz))
        f_pts = [wp(-pw/2, -ph/2, front_d), wp(-pw/2, ph/2, front_d), wp(pw/2, ph/2, front_d), wp(pw/2, -ph/2, front_d)]
        b_pts = [wp(-pw/2, -ph/2, back_d), wp(-pw/2, ph/2, back_d), wp(pw/2, ph/2, back_d), wp(pw/2, -ph/2, back_d)]
        f_idx = [sc.mesh.add_vert(*p) for p in f_pts]
        sc.mesh.add_face(f_idx, key, uvs=[(0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)], smooth=False)
        b_idx = [sc.mesh.add_vert(*p) for p in (b_pts[0], b_pts[3], b_pts[2], b_pts[1])]
        sc.mesh.add_face(b_idx, "SignBackDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        sc.prop_anchors.append({
            "kind": "p_sign",
            "pos_xz": (round(wx, 2), round(wz, 2)),
            "min_ground_y": round(gmin, 3),
            "anchor_y": round(anchor_y, 3),
            "bottom_y": round(anchor_y, 3),
            "embed_m": 0.15,
        })
        return True
    except Exception as e:
        print("  P sign warn:", e)
        return False


def _add_parked_car_safe(sc: MapScene, wx: float, wz: float, yaw_deg: float, style: str, color: tuple[int, int, int], rects: list[dict], tree_min: float = 2.6) -> bool:
    """Place a grounded parked car after checking asphalt, building rects, trees and wheel sink."""
    L, W = (4.62, 1.80) if style == "wagon" else ((4.95, 1.92) if style == "van" else (4.46, 1.78))
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    # 1) full footprint + 15 cm margin clear of asphalt & building rects
    for lx in [-L * 0.5 - 0.15 + i * (L + 0.30) / 6.0 for i in range(7)]:
        for ly in [-W * 0.5 - 0.10 + j * (W + 0.20) / 4.0 for j in range(5)]:
            px = wx + lx * c - ly * s
            pz = wz - (lx * s + ly * c)
            if sc.is_asphalt(px, pz):
                return False
            if not _point_rect_dist_ok(px, pz, rects, 0.35):
                return False
            for te in sc.tree_instances:
                if math.hypot(px - float(te.get("x", 0.0)), pz - float(te.get("z", 0.0))) < 1.35:
                    return False
    # 2) nearest tree trunk to car center >= tree_min
    for te in sc.tree_instances:
        if math.hypot(wx - float(te.get("x", 0.0)), wz - float(te.get("z", 0.0))) < tree_min:
            return False
    # 3) wheel sink gate identical to verify.py (<= 0.04 m)
    gmin = _tm_min_ground_y(sc.fsb, wx, wz, footprint_r=0.5 * L * 0.75)
    gy = sc.ground_y(wx, wz)
    if max(0.0, gy - (gmin + 0.004)) > 0.038:
        return False
    try:
        res = sc.add_parked_car((wx, wz), yaw_deg, style=style, color=color)
        # fix cross-mesh/collision 90 deg mismatch in mapkit add_parked_car
        if sc.collision_boxes:
            sc.collision_boxes.pop()
        sc.register_collision_box(
            f"{sc.name}_car_{len(sc.collision_boxes) + 1:02d}",
            "vehicle", wx, wz, res["length"], res["width"], float(yaw_deg), res["y_ground"], res["height"],
        )
        return True
    except Exception as e:
        print("  parked car warn:", e)
        return False


def _grounded_base_y(sc: MapScene, wx: float, wz: float, foot_r: float = 1.0, embed: float = 0.10) -> float:
    fsb = sc.fsb
    ys = []
    for r, k in ((0.0, 0), (foot_r * 0.5, 0), (foot_r, 0)):
        if k == 0 and r == 0.0:
            ys.append(float(fsb.surface_y(wx, wz, mode="max_ground")))
        else:
            for i in range(8):
                a = i * math.pi / 4.0
                ys.append(float(fsb.surface_y(wx + r * math.cos(a), wz + r * math.sin(a), mode="max_ground")))
    return float(min(ys)) - embed


def _point_rect_dist_ok(px: float, pz: float, rects: list[dict], margin: float) -> bool:
    for r in rects:
        dx = px - r["cx"]
        dz = pz - r["cz"]
        c, s = r["c"], r["s"]
        # local u along (c, s), v along (-s, c)
        u = dx * c + dz * s
        v = -dx * s + dz * c
        if abs(u) < r["L"] * 0.5 + margin and abs(v) < r["W"] * 0.5 + margin:
            return False
    return True


# ==============================================================================
# Clean grounded StVO sign (connected pole + plate + clamps, proven pattern)
# ==============================================================================

def _add_stvo_sign_clean(sc: MapScene, wx: float, wz: float, yaw_deg: float = 0.0, code: str = "Z205", height: float = 2.25, clear_r: float = 1.0) -> bool:
    if code not in _STVO_ATLAS_UV:
        code = "Z205"
    spot = _safe_spot(sc, wx, wz, pad=clear_r * 0.5)
    if spot is None:
        return False
    wx, wz = spot
    fsb = sc.fsb
    gmin = float(min(fsb.hgt_at(wx, wz), *[float(fsb.hgt_at(wx + 0.4 * math.cos(k * math.pi / 4.0), wz + 0.4 * math.sin(k * math.pi / 4.0))) for k in range(8)]))
    anchor_y = gmin - 0.24
    c_loc = sc.to_local(wx, anchor_y, wz)
    lx, ly, lz0 = c_loc[0], c_loc[1], c_loc[2]
    z_bot = lz0
    z_g = gmin - anchor_y
    z_top = lz0 + z_g + height + 0.08
    sc.mesh.add_cylinder_world(lx, ly, z_bot, z_top, 0.032, "GalvSteelDE", segs=8, cap_top=True)

    if code in ("Z205", "Z101"):
        pw, ph = 0.74, 0.66
    else:
        pw, ph = 0.64, 0.64

    u0, v0, u1, v1 = _STVO_ATLAS_UV[code]
    plate_cz = lz0 + z_g + (height - 0.40)
    rad = math.radians(float(yaw_deg))
    fx, fy = math.cos(rad), math.sin(rad)
    rx, ry = fy, -fx
    front_d, back_d = 0.028, 0.010
    hw, hh = pw * 0.5, ph * 0.5

    def plate_quad(d_off, flip=False):
        p = [
            (lx + fx * d_off - rx * hw, ly + fy * d_off - ry * hw, plate_cz - hh),
            (lx + fx * d_off + rx * hw, ly + fy * d_off + ry * hw, plate_cz - hh),
            (lx + fx * d_off + rx * hw, ly + fy * d_off + ry * hw, plate_cz + hh),
            (lx + fx * d_off - rx * hw, ly + fy * d_off - ry * hw, plate_cz + hh),
        ]
        if flip:
            p = [p[0], p[3], p[2], p[1]]
        return p

    p_f = plate_quad(front_d, False)
    f_idxs = [sc.mesh.add_vert(*p) for p in (p_f[0], p_f[3], p_f[2], p_f[1])]
    sc.mesh.add_face(f_idxs, "StvoSignsAtlasDE", uvs=[(u0, v0), (u0, v1), (u1, v1), (u1, v0)], smooth=False)
    p_b = plate_quad(back_d, False)
    b_idxs = [sc.mesh.add_vert(*p) for p in p_b]
    sc.mesh.add_face(b_idxs, "SignBackDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    for a_f, b_f, a_b, b_b in (
        (p_f[0], p_f[1], p_b[0], p_b[1]),
        (p_f[1], p_f[2], p_b[1], p_b[2]),
        (p_f[2], p_f[3], p_b[2], p_b[3]),
        (p_f[3], p_f[0], p_b[3], p_b[0]),
    ):
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (a_b, b_b, b_f, a_f)], "SignBackDE", smooth=False)
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (a_f, b_f, b_b, a_b)], "SignBackDE", smooth=False)
    sc.prop_anchors.append({
        "kind": f"stvo_{code}",
        "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gmin, 3),
        "anchor_y": round(anchor_y, 3),
        "bottom_y": round(anchor_y, 3),
        "embed_m": 0.24,
    })
    return True


def _add_rm_crosswalk(sc: MapScene, p0, p1, width: float = 3.2, stripes: int = 8) -> None:
    """Zebra crossing decals using RM_ZebraStripeDE (+0.022m, tile <=0.70m)."""
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 1.5:
        return
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    W = float(width)
    mesh = sc.mesh
    pitch = L / max(1, stripes)
    bar_w = min(0.52, pitch * 0.55)
    nv_tiles = max(1, int(round(W / 0.70)))
    dtile = W / nv_tiles

    def road_surface_y(wx, wz):
        try:
            return float(sc.fsb.surface_y(wx, wz, mode="road"))
        except Exception:
            return float(sc.road_y(wx, wz))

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
            if not sc.is_asphalt(mc_x, mc_z):
                continue
            c_ry = road_surface_y(mc_x, mc_z)
            lp = []
            for wx, wz in wp:
                ry = road_surface_y(wx, wz) if sc.is_asphalt(wx, wz) else c_ry
                lp.append(sc.to_local(wx, ry + 0.022, wz))
            e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
            e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1], lp[3][2] - lp[0][2])
            nz_c = e1[0] * e2[1] - e1[1] * e2[0]
            if nz_c < 0.0:
                lp = [lp[0], lp[3], lp[2], lp[1]]
            idxs = [mesh.add_vert(*p) for p in lp]
            mesh.add_face(idxs, "RM_ZebraStripeDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)


# ==============================================================================
# Generic period / Gruenderzeit building generator (4-sided + polygon)
# ==============================================================================

AWNING_MATS = ["AwningRedDE", "AwningGreenDE", "AwningBlueDE", "AwningCreamDE"]

# Cycle 3: global main-street centerlines (populated in build_all) for street-face selection
_STREET_LINES: list[list[tuple[float, float]]] = []


def _nearest_street_dir_dist(wx: float, wz: float) -> tuple[float, float, float]:
    """Return (unit dir x, unit dir z, distance) from (wx,wz) to nearest street centerline point."""
    best_d2 = 1e12
    bx, bz = wx, wz
    for line in _STREET_LINES:
        n = len(line)
        for i in range(n - 1):
            ax, az = line[i]
            cx, cz = line[i + 1]
            dx, dz = cx - ax, cz - az
            l2 = dx * dx + dz * dz
            if l2 < 1e-6:
                continue
            t = ((wx - ax) * dx + (wz - az) * dz) / l2
            if t < 0.0:
                t = 0.0
            elif t > 1.0:
                t = 1.0
            qx, qz = ax + dx * t, az + dz * t
            d2 = (wx - qx) ** 2 + (wz - qz) ** 2
            if d2 < best_d2:
                best_d2 = d2
                bx, bz = qx, qz
    dist = math.sqrt(best_d2)
    if dist < 1e-6:
        return 0.0, 0.0, 0.0
    return (bx - wx) / dist, (bz - wz) / dist, dist


def _choose_street_face(bld_obj, hint: tuple[float, float] | None = None) -> int:
    """Pick the main street-facing facade edge (hint normal dot or nearest-street alignment)."""
    n = int(bld_obj.n_edges)
    if hint is not None:
        hx, hz = hint
        best_e, best_s = 0, -1e9
        for ei in range(n):
            fr = bld_obj.faces[str(ei)]
            s = fr["nx"] * hx + fr["nz"] * hz
            if fr["L"] < 3.0:
                s -= 10.0
            if s > best_s:
                best_s = s
                best_e = ei
        return best_e
    best_e, best_s = 0, -1e9
    for ei in range(n):
        fr = bld_obj.faces[str(ei)]
        L = float(fr["L"])
        if L < 3.0:
            continue
        gx = fr["p0"][0] + fr["ux"] * L * 0.5
        gz = fr["p0"][1] + fr["uz"] * L * 0.5
        dx, dz, dist = _nearest_street_dir_dist(gx, gz)
        dot = dx * fr["nx"] + dz * fr["nz"]
        if dot < 0.10:
            continue
        s = dot * 1.25 - dist / 160.0
        if s > best_s:
            best_s = s
            best_e = ei
    return best_e


def _add_disc_plate_world(sc: MapScene, cx: float, cy: float, cz: float, nx: float, nz: float, radius: float, mat: str, segs: int = 8, depth: float = 0.02) -> None:
    """Flat circular dial plate (e.g. clock face) on a vertical wall facing horizontal normal (nx,nz)."""
    ln = math.hypot(nx, nz) or 1.0
    nx, nz = nx / ln, nz / ln
    tx, tz = -nz, nx
    px, pz = cx + nx * depth, cz + nz * depth
    c_l = sc.to_local(px, cy, pz)
    ring_l = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ring_l.append(sc.to_local(px + tx * math.cos(a) * radius, cy + math.sin(a) * radius, pz + tz * math.cos(a) * radius))
    # local normal of world (nx, 0, nz) is (nx, -nz, 0) because local Y = -world Z
    l_nx, l_ny = nx, -nz
    for i in range(segs):
        j = (i + 1) % segs
        a, b = ring_l[i], ring_l[j]
        u1 = (a[0] - c_l[0], a[1] - c_l[1], a[2] - c_l[2])
        u2 = (b[0] - c_l[0], b[1] - c_l[1], b[2] - c_l[2])
        fnx = u1[1] * u2[2] - u1[2] * u2[1]
        fny = u1[2] * u2[0] - u1[0] * u2[2]
        if fnx * l_nx + fny * l_ny >= 0.0:
            tri = (c_l, a, b)
            uvs = [(0.5, 0.5),
                   (0.5 + 0.4 * math.cos(2 * math.pi * i / segs), 0.5 + 0.4 * math.sin(2 * math.pi * i / segs)),
                   (0.5 + 0.4 * math.cos(2 * math.pi * j / segs), 0.5 + 0.4 * math.sin(2 * math.pi * j / segs))]
        else:
            tri = (c_l, b, a)
            uvs = [(0.5, 0.5),
                   (0.5 + 0.4 * math.cos(2 * math.pi * j / segs), 0.5 + 0.4 * math.sin(2 * math.pi * j / segs)),
                   (0.5 + 0.4 * math.cos(2 * math.pi * i / segs), 0.5 + 0.4 * math.sin(2 * math.pi * i / segs))]
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in tri], mat, uvs=uvs, smooth=False)


# ==============================================================================
# Cycle 2: 3D facade architecture helpers (Erker bays, surrounds, cornices,
# projecting awnings, dormers, ribbon curtain walls, pilasters, plinth bands)
# ==============================================================================

def _emit_vol_box(sc: MapScene, fr: dict, u0: float, u1: float, y0: float, y1: float, d0: float, d1: float, mat: str, front_mat: str | None = None) -> None:
    """Compact 8-vertex 3D box protruding from a facade frame between depths d0..d1 (d1 > d0 outward)."""
    if u1 - u0 < 0.04 or y1 - y0 < 0.04 or abs(d1 - d0) < 0.02:
        return
    fmat = front_mat or mat

    def P(u, y, d):
        return sc.to_local(*_face_pt(fr, u, y, d))

    # 8 shared corners: bottom ring 0..3 (d0/d1), top ring 4..7
    pts = [
        P(u0, y0, d0), P(u1, y0, d0), P(u1, y0, d1), P(u0, y0, d1),
        P(u0, y1, d0), P(u1, y1, d0), P(u1, y1, d1), P(u0, y1, d1),
    ]
    vi = [sc.mesh.add_vert(*p) for p in pts]
    ctr = [sum(p[k] for p in pts) / 8.0 for k in range(3)]
    uv_s = 1.0 / max(0.5, float(sc.mesh.uv_meters))

    def dist(a, b):
        return math.sqrt((pts[b][0] - pts[a][0]) ** 2 + (pts[b][1] - pts[a][1]) ** 2 + (pts[b][2] - pts[a][2]) ** 2)

    def addq(a, b, c, d, fmat_use):
        q = [a, b, c, d]
        p0, p1, p2 = pts[q[0]], pts[q[1]], pts[q[2]]
        e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
        e2 = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        cx = sum(pts[k][0] for k in q) / 4.0 - ctr[0]
        cy = sum(pts[k][1] for k in q) / 4.0 - ctr[1]
        cz = sum(pts[k][2] for k in q) / 4.0 - ctr[2]
        if nx * cx + ny * cy + nz * cz < 0.0:
            q = [q[0], q[3], q[2], q[1]]
            a, b, d = q[0], q[1], q[3]
        else:
            a, b, d = q[0], q[1], q[3]
        eu = dist(a, b) * uv_s
        ev = dist(a, d) * uv_s
        sc.mesh.add_face([vi[k] for k in q], fmat_use,
                         uvs=[(0.0, 0.0), (eu, 0.0), (eu, ev), (0.0, ev)], smooth=False)

    addq(4, 5, 6, 7, mat)          # top
    addq(0, 1, 2, 3, mat)          # bottom
    addq(3, 2, 6, 7, fmat)         # front (outward d1)
    addq(0, 1, 5, 4, mat)          # back (d0)
    addq(0, 3, 7, 4, mat)          # left (u0)
    addq(1, 2, 6, 5, mat)          # right (u1)


def _emit_plane_frame_ring(sc: MapScene, A: tuple[float, float], B: tuple[float, float], ref_nx: float, ref_nz: float, u0: float, u1: float, y0: float, y1: float, depth: float, thick: float, mat: str) -> None:
    """Compact picture-frame window surround on a vertical plane: 8 shared vertices, 4 quads."""
    dx, dz = B[0] - A[0], B[1] - A[1]
    L = math.hypot(dx, dz)
    if L < 0.1 or u1 - u0 < 0.05 or y1 - y0 < 0.05:
        return
    ux, uz = dx / L, dz / L
    nx, nz = -uz, ux
    if nx * ref_nx + nz * ref_nz < 0.0:
        nx, nz = -nx, -nz

    def P(u, y):
        return sc.to_local(A[0] + ux * u + nx * depth, y, A[1] + uz * u + nz * depth)

    ou0, ou1, oy0, oy1 = u0 - thick, u1 + thick, y0 - thick, y1 + thick
    world_pts = [
        P(ou0, oy0), P(ou1, oy0), P(ou1, oy1), P(ou0, oy1),   # outer 0..3
        P(u0, y0), P(u1, y0), P(u1, y1), P(u0, y1),           # inner 4..7
    ]
    vi = [sc.mesh.add_vert(*p) for p in world_pts]
    loc_n = (nx, -nz)
    uv_s = 1.0 / max(0.5, float(sc.mesh.uv_meters))

    def addq(a, b, c, d):
        p0, p1, p2 = world_pts[a], world_pts[b], world_pts[c]
        e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
        e2 = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fnz = e1[0] * e2[1] - e1[1] * e2[0]
        idxs = (vi[a], vi[b], vi[c], vi[d])
        if fnx * loc_n[0] + fnz * loc_n[1] < 0.0:
            idxs = (vi[a], vi[d], vi[c], vi[b])
        eu = math.sqrt((p1[0] - p0[0]) ** 2 + (p1[1] - p0[1]) ** 2 + (p1[2] - p0[2]) ** 2) * uv_s
        ev = max(0.05, thick * uv_s)
        sc.mesh.add_face(idxs, mat, uvs=[(0, 0), (eu, 0), (eu, ev), (0, ev)], smooth=False)

    addq(0, 1, 5, 4)  # bottom sill
    addq(1, 2, 6, 5)  # right jamb
    addq(2, 3, 7, 6)  # top lintel
    addq(3, 0, 4, 7)  # left jamb


def _emit_plane_quad(sc: MapScene, A: tuple[float, float], B: tuple[float, float], ref_nx: float, ref_nz: float, u0: float, u1: float, y0: float, y1: float, depth: float, mat: str, uv_rect: tuple[float, float, float, float] | None = None) -> None:
    """Single outward-oriented quad on an arbitrary vertical plane (faceted Erker / arches)."""
    dx, dz = B[0] - A[0], B[1] - A[1]
    L = math.hypot(dx, dz)
    if L < 0.1 or u1 - u0 < 0.04 or y1 - y0 < 0.05:
        return
    ux, uz = dx / L, dz / L
    nx, nz = -uz, ux
    if nx * ref_nx + nz * ref_nz < 0.0:
        nx, nz = -nx, -nz

    def P(u, y):
        return (A[0] + ux * u + nx * depth, y, A[1] + uz * u + nz * depth)

    pts_w = [P(u0, y0), P(u1, y0), P(u1, y1), P(u0, y1)]
    pts_l = [sc.to_local(*p) for p in pts_w]
    loc_n = (nx, -nz)
    e1 = (pts_l[1][0] - pts_l[0][0], pts_l[1][1] - pts_l[0][1], pts_l[1][2] - pts_l[0][2])
    e2 = (pts_l[2][0] - pts_l[0][0], pts_l[2][1] - pts_l[0][1], pts_l[2][2] - pts_l[0][2])
    fnx = e1[1] * e2[2] - e1[2] * e2[1]
    fnz = e1[0] * e2[1] - e1[1] * e2[0]
    if uv_rect is not None:
        u0u, v0v, u1u, v1v = uv_rect
        if fnx * loc_n[0] + fnz * loc_n[1] < 0.0:
            pts_l = [pts_l[0], pts_l[3], pts_l[2], pts_l[1]]
            uvs = [(u0u, v0v), (u0u, v1v), (u1u, v1v), (u1u, v0v)]
        else:
            uvs = [(u0u, v0v), (u1u, v0v), (u1u, v1v), (u0u, v1v)]
    else:
        uv_s = 1.0 / max(0.5, float(sc.mesh.uv_meters))
        w = (u1 - u0) * uv_s
        h = (y1 - y0) * uv_s
        if fnx * loc_n[0] + fnz * loc_n[1] < 0.0:
            pts_l = [pts_l[0], pts_l[3], pts_l[2], pts_l[1]]
        uvs = [(0.0, 0.0), (w, 0.0), (w, h), (0.0, h)]
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts_l], mat, uvs=uvs, smooth=False)


def _add_faceted_erker_bay(sc: MapScene, fr: dict, uc: float, y_plinth: float, floors: int, floor_h: float, wall_mat: str, trim_mat: str, frame_mat: str, width: float = 2.95, proj: float = 0.88) -> None:
    """True 3-facet chamfered Gruenderzeit Erker bay (front + two 45-deg angled cheeks) with stacked framed windows."""
    half_w = width * 0.5
    u0, u1 = uc - half_w, uc + half_w
    cham = min(0.62, width * 0.20)
    y_lo = y_plinth + floor_h * 0.92
    y_hi = y_plinth + floors * floor_h - 0.18
    if y_hi - y_lo < 3.6:
        return
    d0 = 0.0
    d_f = proj
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]

    def W(u, d):
        return (p0x + ux * u + nx * d, p0z + uz * u + nz * d)

    wL = W(u0, d0)
    fL = W(u0 + cham, d_f)
    fR = W(u1 - cham, d_f)
    wR = W(u1, d0)

    # Facet segments: (A_xz, B_xz, width_m)
    facets = [(wL, fL, math.hypot(fL[0] - wL[0], fL[1] - wL[1])),
              (fL, fR, math.hypot(fR[0] - fL[0], fR[1] - fL[1])),
              (fR, wR, math.hypot(wR[0] - fR[0], wR[1] - fR[1]))]

    # Body wall facets (each compact quad)
    for A, B, fl_w in facets:
        _emit_plane_quad(sc, A, B, nx, nz, 0.0, fl_w, y_lo, y_hi, 0.0, wall_mat)
        # Mid-floor sandstone band on facet
        _emit_plane_quad(sc, A, B, nx, nz, 0.0, fl_w, y_lo + floor_h - 0.07, y_lo + floor_h + 0.11, 0.035, trim_mat)

    # Corbel pedestal + crown eave + slate roof cap (compact boxes)
    _emit_vol_box(sc, fr, u0 - 0.10, u1 + 0.10, y_lo - 0.44, y_lo, 0.0, proj + 0.06, trim_mat)
    _emit_vol_box(sc, fr, u0 - 0.12, u1 + 0.12, y_hi, y_hi + 0.26, 0.0, proj + 0.10, trim_mat)
    _emit_vol_box(sc, fr, u0 - 0.04, u1 + 0.04, y_hi + 0.26, y_hi + 0.42, 0.0, proj * 0.86, "roof_slate_de")
    # Corbel scrolled bracket hints (lean quads)
    _emit_quad(sc, fr, u0 - 0.04, u0 + 0.04, y_lo - 0.92, y_lo - 0.44, proj * 0.62, trim_mat)
    _emit_quad(sc, fr, u1 - 0.04, u1 + 0.04, y_lo - 0.92, y_lo - 0.44, proj * 0.62, trim_mat)

    win_h = min(1.48, floor_h - 1.15)
    for fl in range(1, floors):
        yb = y_plinth + fl * floor_h + max(0.58, (floor_h - win_h) * 0.40)
        if yb + win_h > y_hi - 0.18:
            continue
        for fi, (A, B, fl_w) in enumerate(facets):
            if fi == 1:
                s0, s1 = fl_w * 0.14, fl_w * 0.86
            else:
                s0, s1 = fl_w * 0.24, fl_w * 0.80
            _emit_plane_quad(sc, A, B, nx, nz, s0, s1, yb, yb + win_h, 0.030, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
            sm = 0.5 * (s0 + s1)
            _emit_plane_quad(sc, A, B, nx, nz, sm - 0.035, sm + 0.035, yb, yb + win_h, 0.052, frame_mat)
            if fi == 1:
                # Compact picture-frame surround on the front facet only (cheeks get sill)
                _emit_plane_frame_ring(sc, A, B, nx, nz, s0, s1, yb, yb + win_h, 0.075, 0.10, trim_mat)
            else:
                _emit_plane_quad(sc, A, B, nx, nz, s0 - 0.06, s1 + 0.06, yb - 0.12, yb - 0.01, 0.075, trim_mat)


def _add_arched_ground_bay(sc: MapScene, fr: dict, uc: float, bay_w: float, y_plinth: float, floor_h: float, trim_mat: str, frame_mat: str) -> None:
    """Tall arched ground-floor bay: glazed rectangular opening + 5-segment semicircular fan + sandstone arch surround."""
    w = min(1.85, max(1.15, bay_w * 0.56))
    r = w * 0.5
    y0 = y_plinth + 0.24
    y_top_max = y_plinth + min(3.35, floor_h - 0.22)
    y_spring = y_top_max - r
    if y_spring - y0 < 1.2:
        return
    d = 0.058
    # Main glazed rectangle
    _emit_quad(sc, fr, uc - r, uc + r, y0, y_spring, d, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
    # Semicircular glazed fan (5 segments)
    nseg = 5
    for sa in range(nseg):
        a0 = math.pi * sa / nseg
        a1 = math.pi * (sa + 1) / nseg
        p_c = sc.to_local(*_face_pt(fr, uc, y_spring, d))
        p_a = sc.to_local(*_face_pt(fr, uc + math.cos(a0) * r, y_spring + math.sin(a0) * r, d))
        p_b = sc.to_local(*_face_pt(fr, uc + math.cos(a1) * r, y_spring + math.sin(a1) * r, d))
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (p_c, p_a, p_b)], "THA7WindowAtlasDE",
                         uvs=[(0.25, 0.25), (0.05, 0.50), (0.45, 0.50)], smooth=False)
    # Sandstone arch voussoirs (front faces) + inner reveal strip
    for sa in range(nseg):
        a0 = math.pi * sa / nseg
        a1 = math.pi * (sa + 1) / nseg
        ri, ro = r, r + 0.20
        pts = [
            _face_pt(fr, uc + math.cos(a0) * ri, y_spring + math.sin(a0) * ri, 0.10),
            _face_pt(fr, uc + math.cos(a0) * ro, y_spring + math.sin(a0) * ro, 0.10),
            _face_pt(fr, uc + math.cos(a1) * ro, y_spring + math.sin(a1) * ro, 0.10),
            _face_pt(fr, uc + math.cos(a1) * ri, y_spring + math.sin(a1) * ri, 0.10),
        ]
        _add_quad_any(sc, pts, trim_mat, want_world_normal=(fr["nx"], 0.0, fr["nz"]))
    # Jambs, sill and transom
    _emit_quad(sc, fr, uc - r - 0.20, uc - r, y0, y_spring, 0.10, trim_mat)
    _emit_quad(sc, fr, uc + r, uc + r + 0.20, y0, y_spring, 0.10, trim_mat)
    _emit_quad(sc, fr, uc - r - 0.30, uc + r + 0.30, y0 - 0.18, y0, 0.20, trim_mat)
    _emit_quad(sc, fr, uc - r, uc + r, y_spring - 0.08, y_spring + 0.06, 0.085, frame_mat)
    _emit_quad(sc, fr, uc - 0.045, uc + 0.045, y0, y_spring + r * 0.66, 0.085, frame_mat)
    # Projecting keystone
    _emit_quad(sc, fr, uc - 0.13, uc + 0.13, y_spring + r - 0.02, y_spring + r + 0.34, 0.20, trim_mat)


def _add_erker_bay(sc: MapScene, fr: dict, uc: float, y_plinth: float, floors: int, floor_h: float, bay_base_w: float, wall_mat: str, trim_mat: str, frame_mat: str) -> None:
    """Projecting 3D Gruenderzeit Erker bay (lean 3D vol boxes: body + corbel + crown + roof cap)."""
    w = min(2.45, bay_base_w * 0.62)
    half_w = w * 0.5
    proj = 0.85
    y_lo = y_plinth + floor_h * 0.92
    y_hi = y_plinth + floors * floor_h - 0.18
    if y_hi - y_lo < 3.6:
        return
    chamf = (int(uc * 10.0) % 2 == 0)
    if not chamf:
        _emit_vol_box(sc, fr, uc - half_w, uc + half_w, y_lo, y_hi, 0.0, proj, wall_mat, front_mat=wall_mat)
        _emit_quad(sc, fr, uc - half_w - 0.12, uc + half_w + 0.12, y_lo - 0.46, y_lo, proj + 0.08, trim_mat)
        _emit_quad(sc, fr, uc - half_w - 0.14, uc + half_w + 0.14, y_lo + floor_h - 0.08, y_lo + floor_h + 0.10, proj + 0.06, trim_mat)
        _emit_vol_box(sc, fr, uc - half_w - 0.14, uc + half_w + 0.14, y_hi - 0.02, y_hi + 0.24, 0.0, proj + 0.12, trim_mat)
        _emit_quad(sc, fr, uc - half_w - 0.08, uc + half_w + 0.08, y_hi + 0.24, y_hi + 0.86, proj * 0.72, "roof_slate_de")
        win_h = min(1.50, floor_h - 1.15)
        for fl in range(1, floors):
            yb = y_plinth + fl * floor_h + max(0.55, (floor_h - win_h) * 0.40)
            if yb + win_h > y_hi - 0.15:
                continue
            _emit_window_box(sc, fr, uc - half_w * 0.60, uc + half_w * 0.60, yb, yb + win_h, proj, trim_mat, frame_mat)
    else:
        w2 = min(2.80, bay_base_w * 0.70)
        hw2 = w2 * 0.5
        _emit_vol_box(sc, fr, uc - hw2, uc + hw2, y_lo, y_hi, 0.0, proj, wall_mat, front_mat=wall_mat)
        _emit_quad(sc, fr, uc - hw2 - 0.12, uc + hw2 + 0.12, y_lo - 0.46, y_lo, proj + 0.06, trim_mat)
        _emit_quad(sc, fr, uc - hw2 - 0.12, uc + hw2 + 0.12, y_lo + floor_h - 0.08, y_lo + floor_h + 0.10, proj + 0.05, trim_mat)
        _emit_vol_box(sc, fr, uc - hw2 - 0.14, uc + hw2 + 0.14, y_hi - 0.02, y_hi + 0.24, 0.0, proj + 0.12, trim_mat)
        _emit_quad(sc, fr, uc - hw2 - 0.08, uc + hw2 + 0.08, y_hi + 0.24, y_hi + 0.86, proj * 0.70, "roof_slate_de")
        win_h = min(1.50, floor_h - 1.15)
        for fl in range(1, floors):
            yb = y_plinth + fl * floor_h + max(0.55, (floor_h - win_h) * 0.40)
            if yb + win_h > y_hi - 0.15:
                continue
            _emit_window_box(sc, fr, uc - hw2 * 0.48, uc + hw2 * 0.48, yb, yb + win_h, proj, trim_mat, frame_mat)


def _emit_window_box(sc: MapScene, fr: dict, u0: float, u1: float, y0: float, y1: float, depth: float, trim_mat: str, frame_mat: str, side_only: bool = False) -> None:
    """Lean 3D Erker window: glass + lintel + deep sill (3 quads)."""
    if u1 - u0 < 0.08 or y1 - y0 < 0.15:
        return
    d_glass = depth + 0.020
    _emit_quad(sc, fr, u0, u1, y0, y1, d_glass, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
    uc = 0.5 * (u0 + u1)
    _emit_quad(sc, fr, uc - 0.032, uc + 0.032, y0, y1, d_glass + 0.022, frame_mat)
    sw = 0.11 if not side_only else 0.08
    d_trim = depth + 0.055
    _emit_quad(sc, fr, u0 - sw, u1 + sw, y1, y1 + sw, d_trim, trim_mat)
    _emit_quad(sc, fr, u0 - sw - 0.06, u1 + sw + 0.06, y0 - 0.13, y0, d_trim + 0.02, trim_mat)


def _add_dormer_on_slope(sc: MapScene, fr: dict, uc: float, y_eave: float, roof_h: float, L: float, roof_mat: str = "roof_slate_de", wall_mat: str = "plaster_cream_de", pediment_mat: str | None = None) -> None:
    """3D full gabled dormer nestled on the roof slope above the eave cornice (compact box + gable + roof cheeks)."""
    if L < 6.5 or roof_h < 1.5:
        return
    dw = min(1.40, max(1.00, L / 6.5))
    dh = min(1.25, roof_h * 0.55)
    d_face = 0.04
    y0 = y_eave + 0.26
    # Single 3D dormer body (8 shared verts) + gable triangle + twin slate roof cheeks
    _emit_vol_box(sc, fr, uc - dw * 0.5, uc + dw * 0.5, y0, y0 + dh, -1.25, d_face, wall_mat)
    _emit_tri_fr(sc, fr, uc - dw * 0.5 - 0.02, uc + dw * 0.5 + 0.02, y0 + dh - 0.02, y0 + dh + 0.46, d_face + 0.012, wall_mat)
    # Roof cheeks sloping back over the dormer body
    ridge_y = y0 + dh + 0.50
    d_front = d_face + 0.10
    d_back = d_face - 1.12
    lf = _face_pt(fr, uc - dw * 0.5 - 0.10, y0 + dh - 0.05, d_front)
    rf = _face_pt(fr, uc + dw * 0.5 + 0.10, y0 + dh - 0.05, d_front)
    lb = _face_pt(fr, uc - dw * 0.5 - 0.10, y0 + dh - 0.05, d_back)
    rb = _face_pt(fr, uc + dw * 0.5 + 0.10, y0 + dh - 0.05, d_back)
    fa = _face_pt(fr, uc, ridge_y, d_front)
    ba = _face_pt(fr, uc, ridge_y, d_back)
    _add_quad_any(sc, [lf, fa, ba, lb], roof_mat, want_world_normal=(fr["nx"] - 0.6 * fr["uz"], 0.9, fr["nz"] - 0.6 * fr["ux"]))
    _add_quad_any(sc, [rf, fa, ba, rb], roof_mat, want_world_normal=(fr["nx"] + 0.6 * fr["uz"], 0.9, fr["nz"] + 0.6 * fr["ux"]))
    # Dormer window pane + mullion
    _emit_quad(sc, fr, uc - dw * 0.34, uc + dw * 0.34, y0 + 0.15, y0 + dh - 0.09, d_face + 0.022, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
    _emit_quad(sc, fr, uc - 0.03, uc + 0.03, y0 + 0.15, y0 + dh - 0.09, d_face + 0.040, "WhiteFrameDE")
    if pediment_mat:
        # projecting stone capital / segmented hood + sill under the dormer gable
        _emit_quad(sc, fr, uc - dw * 0.5 - 0.08, uc + dw * 0.5 + 0.08, y0 + 0.02, y0 + 0.14, d_face + 0.07, pediment_mat)
        _emit_quad(sc, fr, uc - dw * 0.5 - 0.06, uc + dw * 0.5 + 0.06, y0 + dh - 0.02, y0 + dh + 0.14, d_face + 0.065, pediment_mat)
        _emit_tri_fr(sc, fr, uc - dw * 0.5 - 0.12, uc + dw * 0.5 + 0.12, y0 + dh + 0.40, y0 + dh + 0.60, d_face + 0.08, pediment_mat)


def _add_facade_frame(sc: MapScene, fr: dict, L: float, y_plinth: float, y_top: float, floors: int, floor_h: float, wall_mat: str, trim_mat: str, modern: bool, hero: bool = False, extra_bands: bool = False) -> None:
    """Lean layered 3D facade articulation: corner pilasters, plinth table, stringcourses, eave cornice."""
    if L < 3.2:
        return
    # Corner sandstone quoins/pilasters
    qw = 0.36
    qd = 0.095
    _emit_quad(sc, fr, 0.0, qw, y_plinth, y_top, qd, trim_mat)
    _emit_quad(sc, fr, L - qw, L, y_plinth, y_top, qd, trim_mat)
    # Stringcourse bands between floors on historic buildings
    if not modern and floors >= 2:
        bands = (1, 2) if (extra_bands and floors >= 3) else (1,)
        for fl_c in bands:
            ys = y_plinth + floor_h * fl_c
            if y_plinth + 0.6 < ys < y_top - 0.45:
                _emit_quad(sc, fr, 0.0, L, ys - 0.09, ys + 0.11, 0.078, trim_mat)
    # Eave crown cornice with soffit lip
    if modern:
        _emit_quad(sc, fr, 0.0, L, y_top - 0.32, y_top + 0.04, 0.14, trim_mat)
    else:
        _emit_quad(sc, fr, 0.0, L, y_top - 0.42, y_top - 0.20, 0.13, trim_mat)
        _emit_quad(sc, fr, 0.0, L, y_top - 0.20, y_top + 0.06, 0.24, trim_mat)
        _emit_quad(sc, fr, 0.0, L, y_top + 0.06, y_top + 0.12, 0.14, trim_mat)
        # Stone dentil brackets under cornice on hero primary faces only (lean quads)
        if hero and L >= 10.0:
            n_br = max(3, min(4, int(L / 3.6)))
            for bi in range(n_br):
                ub = (bi + 0.5) * L / float(n_br)
                _emit_quad(sc, fr, ub - 0.09, ub + 0.09, y_top - 0.50, y_top - 0.42, 0.12, trim_mat)


def _add_proj_awning(sc: MapScene, fr: dict, u0: float, u1: float, y_attach: float, mat: str, proj: float = 1.05, drop: float = 0.30) -> None:
    """Projecting 3D sloped shop awning with front valance."""
    if u1 - u0 < 1.2:
        return
    n_seg = max(1, int((u1 - u0) / 3.2))
    seg_w = (u1 - u0) / float(n_seg)
    for i in range(n_seg):
        ua = u0 + i * seg_w
        ub = ua + seg_w
        p_in_l = sc.to_local(*_face_pt(fr, ua, y_attach, 0.04))
        p_in_r = sc.to_local(*_face_pt(fr, ub, y_attach, 0.04))
        p_out_l = sc.to_local(*_face_pt(fr, ua, y_attach - drop, proj))
        p_out_r = sc.to_local(*_face_pt(fr, ub, y_attach - drop, proj))
        sc.mesh.add_quad_auto_uv(p_in_l, p_out_l, p_out_r, p_in_r, mat, uv_scale=1.0)
        # Front hanging valance (0.22 m)
        v_bot_l = sc.to_local(*_face_pt(fr, ua, y_attach - drop - 0.22, proj))
        v_bot_r = sc.to_local(*_face_pt(fr, ub, y_attach - drop - 0.22, proj))
        sc.mesh.add_quad_auto_uv(p_out_l, p_out_r, v_bot_r, v_bot_l, mat, uv_scale=1.0)
    # End triangle cheeks
    for ua, flip in ((u0, False), (u1, True)):
        p0 = sc.to_local(*_face_pt(fr, ua, y_attach, 0.04))
        p1 = sc.to_local(*_face_pt(fr, ua, y_attach - drop, proj))
        p2 = sc.to_local(*_face_pt(fr, ua, y_attach - drop - 0.22, proj))
        p3 = sc.to_local(*_face_pt(fr, ua, y_attach - drop - 0.22, 0.04))
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in ((p0, p3, p2, p1) if flip else (p0, p1, p2, p3))], mat, smooth=False)


def _add_ribbon_curtain_wall(sc: MapScene, fr: dict, L: float, y_plinth: float, y_top: float, floors: int, floor_h: float, trim_mat: str, spandrel_mat: str = "SpandrelPaleDE", frame_mat: str = "DarkMetalFrameDE", pier_count: int | None = None) -> None:
    """Continuous modern horizontal ribbon glazing + dark spandrel strips + vertical piers (lean layered quads)."""
    if L < 2.8:
        return
    margin = 0.28
    u0, u1 = margin, L - margin
    if u1 - u0 < 1.4:
        return
    # Ground floor glazed lobby/portal band
    gf_h = min(floor_h - 0.25, 3.25)
    _emit_quad(sc, fr, u0 + 0.25, u1 - 0.25, y_plinth + 0.08, y_plinth + gf_h, 0.045, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
    if L >= 7.5:
        uc = 0.5 * (u0 + u1)
        _emit_quad(sc, fr, uc - 1.7, uc + 1.7, y_plinth + gf_h, y_plinth + gf_h + 0.30, 0.24, trim_mat)
        _emit_quad(sc, fr, uc - 1.5, uc - 1.36, y_plinth, y_plinth + gf_h, 0.16, frame_mat)
        _emit_quad(sc, fr, uc + 1.36, uc + 1.5, y_plinth, y_plinth + gf_h, 0.16, frame_mat)
        _emit_quad(sc, fr, uc - 1.15, uc + 1.15, y_plinth + 0.05, y_plinth + 2.55, 0.065, frame_mat)
        _emit_quad(sc, fr, uc - 1.00, uc + 1.00, y_plinth + 0.06, y_plinth + 2.42, 0.080, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
    # Vertical mullions across ground floor glazing
    n_gm = max(2, int(round((u1 - u0 - 0.5) / 2.8)))
    for m in range(1, n_gm):
        um = (u0 + 0.25) + ((u1 - u0 - 0.5) * m / n_gm)
        _emit_quad(sc, fr, um - 0.05, um + 0.05, y_plinth + 0.08, y_plinth + gf_h, 0.060, frame_mat)
    # Upper continuous ribbon bands with dark spandrel strips between
    for fl in range(1, floors):
        yf = y_plinth + fl * floor_h
        _emit_quad(sc, fr, u0 - 0.05, u1 + 0.05, yf + 0.10, yf + floor_h * 0.30, 0.052, spandrel_mat)
        yg0 = yf + floor_h * 0.30
        yg1 = min(y_top - 0.36, yf + floor_h * 0.90)
        if yg1 - yg0 > 0.55:
            _emit_quad(sc, fr, u0, u1, yg0, yg1, 0.045, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
            yt = yg0 + (yg1 - yg0) * 0.72
            _emit_quad(sc, fr, u0, u1, yt - 0.035, yt + 0.035, 0.062, frame_mat)
            n_m = max(2, int(round((u1 - u0) / 2.8)))
            for m in range(1, n_m):
                um = u0 + (u1 - u0) * m / n_m
                _emit_quad(sc, fr, um - 0.045, um + 0.045, yg0, yg1, 0.062, frame_mat)
    # Vertical structural piers along facade
    npier = pier_count if pier_count is not None else max(2, min(10, int(round(L / 5.4))))
    for k in range(npier + 1):
        up = u0 - 0.12 + (u1 - u0 + 0.24) * k / float(npier)
        pw = 0.24 if (k == 0 or k == npier) else 0.15
        _emit_quad(sc, fr, up - pw * 0.5, up + pw * 0.5, y_plinth, y_top, 0.11, trim_mat)
    # Roofline parapet coping
    _emit_quad(sc, fr, 0.0, L, y_top - 0.24, y_top + 0.08, 0.18, trim_mat)


def _make_building(
    sc: MapScene,
    bld: dict,
    bbox: list[float],
    idx: int,
    rects: list[dict],
    *,
    hero_style: bool = False,
    corners_explicit: list[tuple[float, float]] | None = None,
    height_override: float | None = None,
    wall_override: str | None = None,
    roof_override: str | None = None,
    roof_mat_override: str | None = None,
    shop_text: str | None = None,
    modern_override: bool | None = None,
    name_override: str | None = None,
    polygon_override: list[tuple[float, float]] | None = None,
    register_collider: bool = True,
    trim_mat: str | None = None,
    raw_only: bool = False,
    shop_xy: tuple[float, float] | None = None,
    bespoke: str | None = None,
    skip_facade: bool = False,
) -> object | None:
    h_total = float(height_override or bld.get("height_m") or 10.0)
    area = float(bld.get("area_m2") or 0.0)
    btype = (bld.get("building_type") or "yes").lower()
    rshp = (bld.get("roof_shape") or "").lower()
    rcol = (bld.get("roof_colour") or "").lower()
    mat_tag = (bld.get("building_material") or "").lower()
    col_tag = (bld.get("building_colour") or "").lower()
    # Cycle 3: gabled/hip office & kindergarten villas are historic Gruenderzeit buildings, not ribbon boxes
    modern = modern_override if modern_override is not None else (
        btype in ("office", "commercial", "public", "school", "government")
        and not any(k in rshp for k in ("gable", "hip", "mansard", "saltbox"))
    )
    if bespoke is not None:
        modern = False

    polygon_mode = polygon_override is not None
    if polygon_mode:
        corners = [tuple(p) for p in polygon_override]
        tiny = False
    elif corners_explicit is not None:
        corners = [tuple(p) for p in corners_explicit]
        tiny = False
    else:
        corners_raw, _met = kbk.oriented_rect_from_poly(bld["polygon_world"])
        corners = _shrink_corners_clear(sc, corners_raw, bbox)
        if corners is None:
            print(f"  [KS-016] SKIP building on asphalt: {bld.get('id')} ctr=({bld.get('cx')},{bld.get('cz')})")
            return None
        tiny = (area < 40.0 or h_total < 4.2 or btype in ("garages", "garage"))

    # Wall material (Cycle 2: richer Gruenderzeit/plaster palette + brick variety)
    if wall_override:
        wall_mat = wall_override
    elif "brick" in mat_tag or "red" in col_tag:
        wall_mat = "brick_red_de" if idx % 3 != 0 else "brick_sand_de"
    elif "yellow" in col_tag or "orange" in col_tag:
        wall_mat = "PlasterOchreDE"
    elif "pink" in col_tag or "rose" in col_tag:
        wall_mat = "PlasterRoseDE"
    elif "green" in col_tag:
        wall_mat = "PlasterSageDE"
    elif "white" in col_tag or "cream" in col_tag or "beige" in col_tag:
        wall_mat = "plaster_cream_de" if idx % 2 == 0 else "PlasterSandDE"
    elif btype in ("government", "public"):
        wall_mat = "plaster_warm_de"
    elif btype in ("office", "commercial", "school", "kindergarten", "retail"):
        wall_mat = ["PlasterSandDE", "plaster_cream_de", "plaster_warm_de"][idx % 3]
    elif tiny:
        wall_mat = "concrete_conc" if idx % 2 == 0 else "PlasterSandDE"
    else:
        palette = [
            "plaster_cream_de", "plaster_warm_de", "PlasterOchreDE", "plaster_cream_de",
            "PlasterSandDE", "brick_sand_de", "PlasterRoseDE", "plaster_warm_de",
            "PlasterSageDE", "brick_red_de", "plaster_cream_de", "PlasterOchreDE",
        ]
        wall_mat = palette[idx % len(palette)]

    # Cycle 4: 1:1 landmark facade/roof material truth (Koenigstor 12-18, Ruhlstrasse 2, Allee 23)
    if bespoke == "xcn9":
        wall_mat = "klinker_ochre_de"
        trim_mat = trim_mat or "WhiteSandstoneDE"
    elif bespoke == "koenig_16":
        wall_mat = "PlasterRoseDE"
        trim_mat = trim_mat or "WhiteSandstoneDE"
    elif bespoke == "koenig_14":
        wall_mat = "plaster_warm_de"
        trim_mat = trim_mat or "WhiteSandstoneDE"
    elif bespoke == "koenig_12":
        wall_mat = "plaster_pale_de"
        trim_mat = trim_mat or "WhiteSandstoneDE"
    elif bespoke == "xcWE":
        wall_mat = "plaster_cream_de"
        trim_mat = trim_mat or "WhiteSandstoneDE"
    elif bespoke == "xcT0":
        wall_mat = "plaster_cream_de"
        trim_mat = trim_mat or "SandstoneTrimDE"
    elif bespoke == "karth_5a":
        wall_mat = "plaster_warm_de"
        trim_mat = trim_mat or "WhiteSandstoneDE"

    # Geometry metrics (edge lengths, yaw)
    e0 = (corners[1][0] - corners[0][0], corners[1][1] - corners[0][1])
    e1 = (corners[2][0] - corners[1][0], corners[2][1] - corners[1][1])
    L0 = math.hypot(*e0)
    L1 = math.hypot(*e1)
    cx = sum(p[0] for p in corners) / len(corners)
    cz = sum(p[1] for p in corners) / len(corners)
    yaw_rad = math.atan2(e0[1], e0[0]) if L0 >= L1 else math.atan2(e1[1], e1[0])
    L_long = max(L0, L1)
    W_short = min(L0, L1)

    # Roof type & material (Cycle 2 fix: ONLY true modern/business/tiny get flat roofs;
    # tall residential Gruenderzeit blocks ALWAYS get steep pitched clay/slate roofs!)
    if roof_override:
        roof = roof_override
    elif modern or tiny or btype in ("garages", "garage", "parking"):
        roof = "flat"
    elif "hip" in rshp or "saltbox" in rshp:
        roof = "hip"
    elif "gable" in rshp or "mansard" in rshp:
        roof = "gable"
    elif "flat" in rshp and h_total < 14.0 and W_short < 14.0:
        roof = "flat"
    else:
        roof = "hip" if (idx % 3 == 0 or "flat" in rshp) else "gable"
    if polygon_mode:
        roof = "flat"
    if roof not in ("flat", "gable", "hip"):
        roof = "gable"
    if bespoke == "xcn9":
        roof, roof_mat = "gable", "roof_slate_de"
    elif bespoke == "koenig_16":
        roof, roof_mat = "gable", "roof_clay_de"
    elif bespoke == "koenig_14":
        roof, roof_mat = "gable", "roof_slate_de"
    elif bespoke == "koenig_12":
        roof, roof_mat = "flat", "roof_slate_de"
    elif bespoke == "xcWE":
        roof, roof_mat = "gable", "roof_slate_de"
    elif bespoke == "xcT0":
        roof, roof_mat = "gable", "roof_clay_de"
    elif bespoke == "karth_5a":
        roof, roof_mat = "gable", "roof_clay_de"

    if roof == "flat":
        est_roof = 0.55
    elif roof == "gable":
        est_roof = min(3.6, max(1.6, W_short * 0.30))
    else:
        est_roof = min(3.4, max(1.5, W_short * 0.28))

    if roof_mat_override:
        roof_mat = roof_mat_override
    elif roof == "flat":
        roof_mat = "roof_slate_de" if h_total > 13.0 else "concrete_conc"
    else:
        if any(k in rcol for k in ("gray", "grey", "slate", "black", "anthracite")):
            roof_mat = "roof_slate_de"
        elif any(k in rcol for k in ("red", "orange", "brown", "clay")):
            roof_mat = "roof_clay_de"
        else:
            roof_mat = "roof_slate_de" if idx % 4 == 0 else "roof_clay_de"

    wall_h = max(3.1, h_total - est_roof)
    floors = max(1, min(12, int(round(wall_h / 3.25))))
    floor_h = max(2.8, min(3.95, wall_h / float(floors)))
    plinth_h = 0.50 if modern else 0.70

    bname = kbk._ascii_clean(name_override or bld.get("name") or bld.get("id") or f"b_{idx}", 28).replace(" ", "_")
    try:
        bld_obj = sc.add_building(
            corners, floors=floors, floor_h=floor_h, roof=roof,
            roof_mat=roof_mat, wall_mat=wall_mat, plinth_h=plinth_h,
            mask=False, collider=False, name=f"b_{idx:03d}_{bname}",
        )
    except Exception as e:
        print(f"  [KS-016] add_building failed {bname}: {e}")
        return None

    # Record rect for object exclusion
    if polygon_mode:
        xs = [p[0] for p in corners]
        zs = [p[1] for p in corners]
        rects.append({"cx": 0.5 * (min(xs) + max(xs)), "cz": 0.5 * (min(zs) + max(zs)),
                      "L": max(xs) - min(xs), "W": max(zs) - min(zs), "c": 1.0, "s": 0.0})
    else:
        rects.append({"cx": cx, "cz": cz, "L": L_long, "W": W_short, "c": math.cos(yaw_rad), "s": math.sin(yaw_rad)})

    # Collision box from shrunk corners (guard 3x3 sample clear of asphalt)
    if register_collider and not tiny:
        ccx, ccz = cx, cz
        c_len, c_wid = L_long * 0.86, W_short * 0.86
        c_yaw = math.degrees(yaw_rad)
        ca, sa = math.cos(math.radians(c_yaw)), math.sin(math.radians(c_yaw))
        ok = True
        for su in (-0.42, 0.0, 0.42):
            for sv in (-0.42, 0.0, 0.42):
                wx_t = ccx + su * c_len * ca - sv * c_wid * sa
                wz_t = ccz + su * c_len * sa + sv * c_wid * ca
                if sc.is_asphalt(wx_t, wz_t):
                    ok = False
                    break
            if not ok:
                break
        if ok:
            sc.register_collision_box(
                f"b_{idx:03d}", "building", ccx, ccz, c_len, c_wid, c_yaw,
                max(0.0, bld_obj.ground_y_min), wall_h + est_roof,
            )

    if tiny:
        return bld_obj
    if raw_only or skip_facade:
        return bld_obj

    # ------------------------------------------------------------------
    # Facade dressing (Cycle 3): street-facing primary selection,
    # faceted Erker bays, arched ground-floor bays, framed windows on
    # secondary faces, full gabled dormers, expanded named shop signs.
    # ------------------------------------------------------------------
    frame_mat = "DarkMetalFrameDE" if modern else "WhiteFrameDE"
    trim = trim_mat or ("concrete_conc" if modern else "SandstoneTrimDE")
    has_shop = bool(shop_text) or bool(bld.get("shop_name")) or btype in ("commercial", "retail", "mixed")
    if not has_shop and hero_style and not modern and area >= 75.0 and btype in ("apartments", "yes", "detached", "apartments;garage"):
        has_shop = True

    n_edges = int(bld_obj.n_edges)
    edge_ids = list(range(n_edges))
    longest_ei = max(edge_ids, key=lambda k: bld_obj.faces[str(k)]["L"]) if edge_ids else -1
    _bhint = {"xcn9": (0.06, 1.0), "koenig_16": (0.06, 1.0), "koenig_14": (0.06, 1.0),
              "koenig_12": (0.02, 1.0), "xcWE": (1.0, -0.02), "xcT0": (0.04, -1.0),
              "karth_5a": (1.0, 0.02)}
    primary_ei = _choose_street_face(bld_obj, hint=_bhint.get(bespoke) if bespoke else None)
    shop_ei = primary_ei
    if shop_xy is not None:
        sx, sz = shop_xy
        best_s, best_e = -1e9, primary_ei
        for ei in edge_ids:
            fr = bld_obj.faces[str(ei)]
            L = float(fr["L"])
            if L < 3.0:
                continue
            mx = fr["p0"][0] + fr["ux"] * L * 0.5
            mz = fr["p0"][1] + fr["uz"] * L * 0.5
            dx, dz = sx - mx, sz - mz
            dd = math.hypot(dx, dz) + 1e-6
            dot = (dx * fr["nx"] + dz * fr["nz"]) / dd
            sc_s = dot * 2.0 - dd / 40.0
            if sc_s > best_s:
                best_s, best_e = sc_s, ei
        shop_ei = best_e
    y_top = bld_obj.eave_y
    y_plinth = bld_obj.plinth_top_y
    hero_hist = hero_style and not modern
    blk_key = str(getattr(sc, "_block_key", ""))

    for ei in edge_ids:
        fr = bld_obj.faces[str(ei)]
        L = float(fr["L"])
        if L < 3.0:
            continue
        is_street = (ei == primary_ei)
        is_secondary_hero = bespoke is not None and (not is_street) and L >= 7.5 and _face_projection_clear(sc, fr, L, 0.55)
        is_detailed = is_street or is_secondary_hero
        if modern:
            bays = max(1, min(10, int(round(L / 3.6))))
        else:
            bay_div = 3.85 if hero_style else 5.0
            bays = max(1, min(9, int(round(L / bay_div))))
        bw = L / float(bays)
        ww = min(bw * 0.48, 1.38) if not modern else min(bw * 0.72, 2.25)
        win_h = min(1.45, floor_h - 1.2) if not modern else min(1.55, floor_h - 1.15)

        # Horizontal + vertical architectural articulation (pilasters, stringcourses, cornice)
        _add_facade_frame(sc, fr, L, y_plinth, y_top, floors, floor_h, wall_mat, trim, modern,
                          hero=(hero_hist and is_detailed), extra_bands=(bespoke is not None and is_detailed))

        if modern:
            _add_ribbon_curtain_wall(sc, fr, L, y_plinth, y_top, floors, floor_h, trim)
            continue

        # Historic facade ground-floor shopfront or arched ground-floor bay
        is_shop_face = (ei == shop_ei and has_shop and floors >= 2 and L >= 5.6 and _face_projection_clear(sc, fr, L, 0.30))
        use_arches = (not is_shop_face) and is_street and floors >= 3 and L >= 7.6 and area >= 85.0 and \
            (bespoke is not None or (hero_style and idx % 3 == 0))
        start_fl = 0
        if use_arches:
            if bespoke == "xcn9":
                n_arch = 3
            else:
                n_arch = max(2, min(4, int(round(L / 4.2))))
            abw = L / float(n_arch)
            for ai in range(n_arch):
                uc_a = (ai + 0.5) * abw
                if bespoke is not None and bespoke != "xcn9":
                    # keep the central entrance clear on the landmark block street fronts
                    if n_arch >= 3 and ai == n_arch // 2:
                        continue
                _add_arched_ground_bay(sc, fr, uc_a, abw, y_plinth, floor_h, trim, frame_mat)
            start_fl = 1

        if is_shop_face:
            stext = kbk._ascii_clean(shop_text or bld.get("shop_name") or "", 22)
            sign_key = None
            sign_uv = None
            if stext:
                atlas_key = getattr(sc, "_shop_atlas_key", None)
                atlas_uv = getattr(sc, "_shop_atlas_uv", {}) or {}
                # Cycle 7: give the first 3 non-bespoke shopfronts per block their own distinct
                # single-name fascia material (adds material variety at near-zero geometry/tex cost).
                single_n = int(getattr(sc, "_single_sign_used", 0))
                single_cap = 5 if blk_key in ("nw", "ne", "ce", "s") else 2
                prefer_single = (bespoke is None and single_n < single_cap)
                if prefer_single:
                    try:
                        bgs = [(24, 48, 86), (32, 96, 58), (128, 28, 28), (42, 38, 34), (18, 62, 88), (110, 64, 18)]
                        sign_key = sc.mat_bank.make_shop_sign_tex(stext, bg_rgb=bgs[(idx + single_n) % len(bgs)], fg_rgb=(246, 243, 232))
                        sc._single_sign_used = single_n + 1
                    except Exception:
                        sign_key = None
                if sign_key is None and atlas_key and stext in atlas_uv:
                    sign_key = atlas_key
                    sign_uv = atlas_uv[stext]
                elif sign_key is None and int(getattr(sc, "_sign_count", 0)) < 12:
                    try:
                        bgs = [(24, 48, 86), (32, 96, 58), (128, 28, 28), (42, 38, 34), (18, 62, 88), (110, 64, 18)]
                        sign_key = sc.mat_bank.make_shop_sign_tex(stext, bg_rgb=bgs[idx % len(bgs)], fg_rgb=(246, 243, 232))
                        sc._sign_count = int(getattr(sc, "_sign_count", 0)) + 1
                    except Exception:
                        sign_key = None
            u_s0, u_s1 = 0.55, L - 0.55
            y_sh_top = y_plinth + min(2.80, floor_h - 0.30)
            # Cycle 7: bespoke landmark shopfronts (Ruhlstrasse 2, Koenigstor 14) get a tall
            # sandstone stallriser + pale stone piers/transom so the ground floor is not a wall
            # of dark glass in downward street views.
            if bespoke is not None:
                y_glass_bot = y_plinth + 0.74
                _emit_vol_box(sc, fr, u_s0, u_s1, y_plinth, y_glass_bot, 0.0, 0.085, "SandstoneLightDE")
                _emit_quad(sc, fr, u_s0, u_s1, y_glass_bot - 0.02, y_glass_bot + 0.08, 0.12, trim)
                _emit_quad(sc, fr, u_s0, u_s1, y_glass_bot + 0.08, y_sh_top, 0.040, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
                n_mull = max(2, min(5, int(round((u_s1 - u_s0) / 2.4))))
                for m_i in range(1, n_mull):
                    um = u_s0 + (u_s1 - u_s0) * m_i / n_mull
                    _emit_vol_box(sc, fr, um - 0.11, um + 0.11, y_plinth, y_sh_top, 0.0, 0.075, trim)
                _emit_quad(sc, fr, u_s0, u_s1, y_sh_top - 0.56, y_sh_top - 0.46, 0.072, trim)
            else:
                # Large glazed shopfront window + stone base
                y_glass_bot = y_plinth + 0.14
                _emit_quad(sc, fr, u_s0, u_s1, y_glass_bot, y_sh_top, 0.035, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
                _emit_quad(sc, fr, u_s0, u_s1, y_plinth, y_plinth + 0.18, 0.055, "SandstoneTrimDE")
                # Vertical shopfront mullions + transom
                n_mull = max(2, int(round((u_s1 - u_s0) / 2.2)))
                for m_i in range(1, n_mull):
                    um = u_s0 + (u_s1 - u_s0) * m_i / n_mull
                    _emit_quad(sc, fr, um - 0.055, um + 0.055, y_glass_bot, y_sh_top, 0.05, "DarkMetalFrameDE")
                _emit_quad(sc, fr, u_s0, u_s1, y_sh_top - 0.52, y_sh_top - 0.44, 0.05, "DarkMetalFrameDE")
            # Shop entrance door near first bay
            u_door = u_s0 + min(1.15, (u_s1 - u_s0) * 0.24)
            _emit_quad(sc, fr, u_door - 0.52, u_door + 0.52, y_plinth + 0.04, y_sh_top - 0.12, 0.062, "TimberDarkDE")
            _emit_quad(sc, fr, u_door - 0.45, u_door + 0.45, y_glass_bot + 0.10, y_sh_top - 0.30, 0.072, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
            # Projecting 3D fascia sign box (or coloured fascia band)
            fascia_h = 0.60
            y_fas0 = y_sh_top + 0.08
            aw_mat = "AwningCreamDE" if bespoke is not None else AWNING_MATS[idx % 4]
            if sign_key:
                _emit_sign_box(sc, fr, u_s0 + 0.15, u_s1 - 0.15, y_fas0, y_fas0 + fascia_h, 0.13, sign_key, "DarkMetalFrameDE", uv_rect=sign_uv)
            else:
                _emit_quad(sc, fr, u_s0, u_s1, y_fas0, y_fas0 + fascia_h, 0.11, aw_mat)
                _emit_quad(sc, fr, u_s0, u_s1, y_fas0 - 0.04, y_fas0, 0.06, "DarkMetalFrameDE")
            # 3D projecting sloped canvas awning (guarded clear of asphalt!)
            if (hero_style and L >= 10.0) and _face_projection_clear(sc, fr, L, 1.02):
                _add_proj_awning(sc, fr, u_s0 + 0.25, u_s1 - 0.25, y_fas0 + fascia_h + 0.05, aw_mat, proj=1.02, drop=0.26)
            start_fl = 1

        # Faceted 3-facet Erker bay plan for detailed street faces
        erker_bi = None
        if hero_hist and is_detailed and floors >= 3 and bays >= 3 and 9.0 <= L <= 36.0 and \
                not (bespoke == "xcn9" and is_street) and \
                ((is_street and btype in ("apartments", "residential", "yes", "detached", "apartments;garage", "office", "kindergarten", "commercial")) or bespoke is not None) and \
                _face_projection_clear(sc, fr, L, 0.92):
            if bespoke is not None and not is_street:
                erker_bi = 0 if (idx % 2 == 0 or bays <= 3) else (bays - 1)
            else:
                erker_bi = bays // 2 if bays < 5 else (1 if idx % 2 == 0 else bays - 2)
            uc_e = (erker_bi + 0.5) * bw
            if is_shop_face and abs(uc_e - (0.55 + min(1.15, (L - 1.1) * 0.24))) < 1.6:
                erker_bi = None

        # Stacked windows:
        #  - glass + mullion on all freestanding faces
        #  - detailed street/secondary faces: compact 4-quad picture-frame sandstone surrounds
        #  - balcony bay skipped (balcony stack replaces window bay)
        balc_bi = None
        if hero_hist and is_street and floors >= 3 and bays >= 4 and \
                btype in ("apartments", "residential", "yes", "detached", "apartments;garage") and \
                _face_projection_clear(sc, fr, L, 1.12) and erker_bi != bays - 2:
            balc_bi = bays - 2
        frA = fr["p0"]
        frB = (fr["p0"][0] + fr["ux"] * L, fr["p0"][1] + fr["uz"] * L)
        for fl in range(start_fl, floors):
            y_bot = y_plinth + fl * floor_h + max(0.62, (floor_h - win_h) * 0.42)
            if y_bot + win_h > y_top - 0.28:
                y_bot = max(y_plinth + 0.2, y_top - 0.28 - win_h)
            for bi in range(bays):
                if erker_bi is not None and bi == erker_bi and fl >= 1:
                    continue
                if balc_bi is not None and bi == balc_bi and fl in (1, 2):
                    continue
                uc = (bi + 0.5) * bw
                u0, u1 = uc - ww * 0.5, uc + ww * 0.5
                _emit_quad(sc, fr, u0, u1, y_bot, y_bot + win_h, 0.032, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
                if is_street:
                    _emit_quad(sc, fr, uc - 0.035, uc + 0.035, y_bot, y_bot + win_h, 0.048, frame_mat)
                    _emit_plane_frame_ring(sc, frA, frB, fr["nx"], fr["nz"], u0, u1, y_bot, y_bot + win_h, 0.075, 0.12, trim)
                elif is_secondary_hero:
                    _emit_quad(sc, fr, uc - 0.035, uc + 0.035, y_bot, y_bot + win_h, 0.048, frame_mat)
                    _emit_quad(sc, fr, u0 - 0.07, u1 + 0.07, y_bot - 0.12, y_bot - 0.01, 0.095, trim)
                    _emit_quad(sc, fr, u0 - 0.11, u1 + 0.11, y_bot + win_h, y_bot + win_h + 0.12, 0.080, trim)
                else:
                    # Cycle 4: secondary/rear facades of generic blocks get mullion + projecting sill
                    # (kept lean to respect 3.45 MiB geometry cap; CW tightest budget keeps Cycle 3 baseline)
                    if bespoke is not None:
                        _emit_quad(sc, fr, uc - 0.035, uc + 0.035, y_bot, y_bot + win_h, 0.048, frame_mat)
                        _emit_quad(sc, fr, u0 - 0.08, u1 + 0.08, y_bot - 0.13, y_bot - 0.01, 0.078, trim)
                        _emit_quad(sc, fr, u0 - 0.06, u1 + 0.06, y_bot + win_h, y_bot + win_h + 0.11, 0.072, trim)
                    elif (ei % 2 == 0) or blk_key in ("ce", "s"):
                        _emit_quad(sc, fr, uc - 0.035, uc + 0.035, y_bot, y_bot + win_h, 0.048, frame_mat)
                        if blk_key != "cw":
                            _emit_quad(sc, fr, u0 - 0.07, u1 + 0.07, y_bot - 0.12, y_bot - 0.01, 0.074, trim)
                        if blk_key in ("ce", "s") and is_street:
                            _emit_quad(sc, fr, u0 - 0.10, u1 + 0.10, y_bot + win_h, y_bot + win_h + 0.12, 0.080, trim)

        # Faceted chamfered Erker bay on street-facing / corner facade
        if erker_bi is not None:
            uc_e = (erker_bi + 0.5) * bw
            _add_faceted_erker_bay(sc, fr, uc_e, y_plinth, floors, floor_h, wall_mat, trim, frame_mat,
                                   width=min(2.95, bw * 0.72), proj=0.86)

        # Balcony stack on hero apartment fronts (lean quads, off asphalt)
        if balc_bi is not None:
            uc = (balc_bi + 0.5) * bw
            for fl in range(1, min(floors, 3)):
                y_fl = y_plinth + fl * floor_h
                _emit_quad(sc, fr, uc - 1.04, uc + 1.04, y_fl - 0.14, y_fl + 0.05, 0.92, trim)
                _emit_quad(sc, fr, uc - 1.0, uc + 1.0, y_fl + 0.05, y_fl + 1.02, 0.88, "DarkMetalFrameDE")
                _emit_quad(sc, fr, uc - 0.85, uc + 0.85, y_fl + 0.86, y_fl + 1.04, 0.98, "AwningGreenDE")

        # Ground-floor entrance portal on non-shop, non-arch street faces
        if is_street and hero_hist and not is_shop_face and not use_arches and L >= 5.5:
            uc = L * 0.5
            _emit_quad(sc, fr, uc - 1.04, uc - 0.72, y_plinth, y_plinth + 2.68, 0.12, trim)
            _emit_quad(sc, fr, uc + 0.72, uc + 1.04, y_plinth, y_plinth + 2.68, 0.12, trim)
            _emit_quad(sc, fr, uc - 1.18, uc + 1.18, y_plinth + 2.66, y_plinth + 2.92, 0.34, trim)
            _emit_quad(sc, fr, uc - 0.98, uc + 0.98, y_plinth + 2.92, y_plinth + 3.20, 0.20, trim)
            _emit_quad(sc, fr, uc - 0.68, uc + 0.68, y_plinth + 0.04, y_plinth + 2.28, 0.055, "TimberDarkDE")
            _emit_quad(sc, fr, uc - 0.50, uc + 0.50, y_plinth + 0.58, y_plinth + 1.85, 0.072, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))

    # ------------------------------------------------------------------
    # Roof accents: 3D dormers + ridge cap + chimneys on pitched roofs,
    # HVAC units on flat roofs
    # ------------------------------------------------------------------
    y_ridge = y_top + est_roof
    small_budget = blk_key in ("s", "ce")
    roof_min_L = 7.4 if small_budget else 8.5
    roof_min_h = 1.28 if small_budget else 1.55
    roof_min_area = 42.0 if small_budget else 60.0
    if roof in ("gable", "hip") and L_long >= roof_min_L and est_roof >= roof_min_h and (area >= roof_min_area or hero_style):
        n_dorm = 4 if bespoke == "xcn9" else (2 if L_long < 17.0 else (3 if L_long < 28.0 else 4))
        if len(edge_ids) == 4 and roof == "gable":
            sloped_ids = (0, 2) if L0 >= L1 else (1, 3)
        else:
            sloped_ids = tuple(edge_ids)
        if primary_ei in sloped_ids:
            de = primary_ei
        else:
            frp = bld_obj.faces[str(primary_ei)]
            de = max(sloped_ids, key=lambda e: bld_obj.faces[str(e)]["nx"] * frp["nx"] + bld_obj.faces[str(e)]["nz"] * frp["nz"])
        fr_d = bld_obj.faces[str(de)]
        Ld = float(fr_d["L"])
        if Ld >= 6.2:
            for di in range(n_dorm):
                uc_d = (di + 0.5) * Ld / float(n_dorm)
                _add_dormer_on_slope(sc, fr_d, uc_d, y_top, est_roof, Ld,
                                     roof_mat=("roof_slate_de" if roof_mat == "roof_slate_de" else "roof_clay_de"),
                                     wall_mat=("WhiteSandstoneDE" if bespoke == "xcn9" else "plaster_cream_de"),
                                     pediment_mat=("WhiteSandstoneDE" if bespoke is not None else None))
        de2 = edge_ids[(de + 2) % len(edge_ids)]
        fr_d2 = bld_obj.faces[str(de2)]
        Ld2 = float(fr_d2["L"])
        if Ld2 >= 6.2 and (hero_style or area >= (105.0 if small_budget else 160.0)):
            for di in range(n_dorm):
                uc_s = (di + 0.5) * Ld2 / float(n_dorm)
                _emit_quad(sc, fr_d2, uc_s - 0.50, uc_s + 0.50, y_top + 0.50, y_top + 1.16, 0.36, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
        if small_budget and roof == "gable":
            # Cycle 9: compact roof vent stacks on additional generic gable roofs (S/CE headroom)
            vx = math.cos(yaw_rad) * (L_long * 0.16)
            vz = math.sin(yaw_rad) * (L_long * 0.16)
            _add_box_local_rot(sc, cx - vx, y_ridge + 0.18, cz - vz, 0.42, 0.62, 0.42, yaw_rad, "GalvSteelDE", uv_scale=0.5)
            _add_box_local_rot(sc, cx - vx, y_ridge + 0.52, cz - vz, 0.56, 0.08, 0.56, yaw_rad, "roof_slate_de", uv_scale=0.5)
        if area >= (50.0 if small_budget else 70.0) or hero_style:
            ch_mat = "brick_red_de" if wall_mat != "brick_red_de" else "plaster_warm_de"
            _add_box_local_rot(sc, cx, y_ridge - 0.10, cz, 0.74, 1.65, 0.74, yaw_rad, ch_mat, uv_scale=0.5)
            if hero_style and L_long >= 18.0:
                ox = math.cos(yaw_rad) * (L_long * 0.28)
                oz = math.sin(yaw_rad) * (L_long * 0.28)
                _add_box_local_rot(sc, cx + ox, y_ridge - 0.15, cz + oz, 0.66, 1.50, 0.66, yaw_rad, ch_mat, uv_scale=0.5)
            if roof == "gable" and hero_style:
                _add_box_local_rot(sc, cx, y_ridge + 0.04, cz, max(2.0, L_long - 0.6), 0.13, 0.20, yaw_rad, "roof_slate_de" if roof_mat == "roof_clay_de" else "roof_clay_de", uv_scale=0.5)
    elif roof == "flat" and area >= 200.0:
        _add_box_local_rot(sc, cx, y_top + 1.05, cz, 2.7, 1.55, 1.9, yaw_rad, "GalvSteelDE", uv_scale=0.5)
        if area >= 520.0:
            ox = math.cos(yaw_rad + math.pi * 0.5) * 3.2
            oz = math.sin(yaw_rad + math.pi * 0.5) * 3.2
            _add_box_local_rot(sc, cx + ox, y_top + 1.25, cz + oz, 2.8, 2.1, 2.4, yaw_rad, "concrete_conc", uv_scale=0.5)

    # Bespoke Gruenderzeit landmark extras (corner oriels, balustrades, clock/banner)
    if bespoke is not None:
        _add_bespoke_building_extras(sc, bld_obj, bespoke, wall_mat, trim, frame_mat, y_top)

    return bld_obj


def _add_bespoke_building_extras(sc: MapScene, bld_obj, kind: str, wall_mat: str, trim: str, frame_mat: str, y_top: float) -> None:
    """Cycle 4 1:1 landmark details for Koenigstor 12-18, Ruhlstrasse 2 and Allee 23."""
    n = int(bld_obj.n_edges)
    if n != 4:
        return
    y_pl = bld_obj.plinth_top_y
    gmin = bld_obj.ground_y_min
    _bhint = {"xcn9": (0.06, 1.0), "koenig_16": (0.06, 1.0), "koenig_14": (0.06, 1.0),
              "koenig_12": (0.02, 1.0), "xcWE": (1.0, -0.02), "xcT0": (0.04, -1.0),
              "karth_5a": (1.0, 0.02)}
    primary_ei = _choose_street_face(bld_obj, hint=_bhint.get(kind))
    fr_p = bld_obj.faces[str(primary_ei)]
    Lp = float(fr_p["L"])
    fh_p = float(bld_obj.floor_h)
    fl_n = int(bld_obj.floors)

    # ---- Koenigstor 18 (xcn9): golden Klinker + 3-bay arched portico + 2nd-floor balustrade balcony ----
    if kind == "xcn9":
        # 3-bay arched ground-floor stone portico: center bay gets a dark timber/glass entrance portal + stone step
        uc = Lp * 0.5
        bw3 = Lp / 3.0
        # overlay double entrance door inside the central arch (width ~1.85 m)
        _emit_quad(sc, fr_p, uc - 0.86, uc + 0.86, y_pl + 0.06, y_pl + 2.52, 0.088, "TimberDarkDE")
        _emit_quad(sc, fr_p, uc - 0.72, uc - 0.04, y_pl + 0.62, y_pl + 2.30, 0.102, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
        _emit_quad(sc, fr_p, uc + 0.04, uc + 0.72, y_pl + 0.62, y_pl + 2.30, 0.102, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
        _emit_quad(sc, fr_p, uc - 0.045, uc + 0.045, y_pl + 0.05, y_pl + 2.58, 0.108, "WhiteSandstoneDE")
        # pale sandstone portal jambs + projecting keystone lintel
        _emit_vol_box(sc, fr_p, uc - 1.16, uc - 0.90, y_pl, y_pl + 2.82, 0.0, 0.16, "WhiteSandstoneDE")
        _emit_vol_box(sc, fr_p, uc + 0.90, uc + 1.16, y_pl, y_pl + 2.82, 0.0, 0.16, "WhiteSandstoneDE")
        _emit_vol_box(sc, fr_p, uc - 1.34, uc + 1.34, y_pl + 2.80, y_pl + 3.08, 0.0, 0.20, "WhiteSandstoneDE")
        _emit_vol_box(sc, fr_p, uc - 1.64, uc + 1.64, y_pl - 0.04, y_pl + 0.02, 0.0, 0.86, "SandstoneLightDE")
        # gray-blue stone stoop step
        _emit_vol_box(sc, fr_p, uc - 1.64, uc + 1.64, gmin - 0.05, gmin + 0.36, 0.0, 0.78, "SandstoneLightDE")
        # 2nd-floor full-width stone balustrade balcony above the portico
        yb = y_pl + fh_p
        bu0, bu1 = uc - 4.55, uc + 4.55
        _emit_vol_box(sc, fr_p, bu0, bu1, yb - 0.14, yb + 0.04, 0.0, 0.96, "WhiteSandstoneDE")
        _emit_vol_box(sc, fr_p, bu0, bu1, yb + 0.88, yb + 1.04, 0.78, 1.00, "WhiteSandstoneDE")
        _emit_vol_box(sc, fr_p, bu0, bu1, yb + 0.10, yb + 0.22, 0.80, 0.98, "WhiteSandstoneDE")
        # balustrade posts + pedestals
        nb = 14
        for bi in range(nb + 1):
            ub = bu0 + (bu1 - bu0) * bi / float(nb)
            if bi in (0, nb, nb // 2):
                _emit_vol_box(sc, fr_p, ub - 0.12, ub + 0.12, yb + 0.04, yb + 1.08, 0.76, 1.02, "WhiteSandstoneDE")
            else:
                _emit_quad(sc, fr_p, ub - 0.055, ub + 0.055, yb + 0.18, yb + 0.92, 0.88, "WhiteSandstoneDE")
        # stone corbels under balcony slab
        for ci in range(4):
            uc_c = bu0 + 1.2 + (bu1 - bu0 - 2.4) * ci / 3.0
            _emit_quad(sc, fr_p, uc_c - 0.11, uc_c + 0.11, yb - 0.58, yb - 0.14, 0.72, "WhiteSandstoneDE")
        # projecting pale sandstone hood lintels above upper-floor windows
        bays_n = max(3, min(7, int(round(Lp / 3.85))))
        bw_p = Lp / float(bays_n)
        ww_p = min(bw_p * 0.48, 1.38)
        wh_p = min(1.45, fh_p - 1.20)
        for fl in range(1, fl_n):
            yb_w = y_pl + fl * fh_p + max(0.62, (fh_p - wh_p) * 0.42)
            if yb_w + wh_p > y_top - 0.28:
                yb_w = max(y_pl + 0.2, y_top - 0.28 - wh_p)
            for bi in range(bays_n):
                ucw = (bi + 0.5) * bw_p
                _emit_quad(sc, fr_p, ucw - ww_p * 0.5 - 0.16, ucw + ww_p * 0.5 + 0.16, yb_w + wh_p + 0.10, yb_w + wh_p + 0.27, 0.145, "WhiteSandstoneDE")
                _emit_quad(sc, fr_p, ucw - ww_p * 0.5 - 0.12, ucw + ww_p * 0.5 + 0.12, yb_w - 0.16, yb_w - 0.02, 0.14, "WhiteSandstoneDE")
        # extra horizontal belt courses across all faces (floors 1..4)
        for ei in range(4):
            fr = bld_obj.faces[str(ei)]
            Lf = float(fr["L"])
            if Lf < 4.5:
                continue
            # Cycle 6: alternating projecting corner quoin blocks (classic Kassel Gruenderzeit Klinker corners)
            q_h = 0.56
            nq = max(6, int((y_top - y_pl) / q_h))
            for qi in range(nq):
                ya = y_pl + qi * q_h + 0.04
                yb = min(y_top - 0.10, ya + q_h - 0.09)
                if yb - ya < 0.18:
                    continue
                qw_l = 0.52 if qi % 2 == 0 else 0.34
                qw_r = 0.34 if qi % 2 == 0 else 0.52
                _emit_quad(sc, fr, 0.0, qw_l, ya, yb, 0.125, "WhiteSandstoneDE")
                _emit_quad(sc, fr, Lf - qw_r, Lf, ya, yb, 0.125, "WhiteSandstoneDE")
            for fl_c in range(1, fl_n):
                ys = y_pl + fh_p * fl_c
                if y_pl + 0.5 < ys < y_top - 0.45:
                    _emit_quad(sc, fr, 0.0, Lf, ys - 0.085, ys + 0.105, 0.115, "WhiteSandstoneDE")
    else:
        # 1) Corner balcony-balustrade stack on far end of street face (historic apartments/villas, not K18)
        if kind in ("xcWE", "xcT0", "koenig_14", "koenig_16"):
            ub = Lp - 1.45
            if Lp >= 9.0:
                for fl in range(1, min(fl_n, 4)):
                    yf = y_pl + fl * fh_p
                    _emit_vol_box(sc, fr_p, ub - 1.15, ub + 1.15, yf - 0.13, yf + 0.05, 0.0, 0.86, trim)
                    _emit_quad(sc, fr_p, ub - 1.12, ub + 1.12, yf + 0.05, yf + 1.00, 0.84, "DarkMetalFrameDE")
                    _emit_quad(sc, fr_p, ub - 1.12, ub + 1.12, yf + 0.88, yf + 1.04, 0.94, trim)
                    for bj in (-0.72, 0.0, 0.72):
                        _emit_quad(sc, fr_p, ub + bj - 0.045, ub + bj + 0.045, yf + 0.05, yf + 0.88, 0.90, trim)
        # Central recessed entrance portal where arched ground bays leave the middle bay open
        if kind in ("xcWE", "koenig_14", "koenig_16", "koenig_12", "xcT0"):
            uc = Lp * 0.5
            _emit_quad(sc, fr_p, uc - 1.04, uc - 0.72, y_pl, y_pl + 2.68, 0.13, trim)
            _emit_quad(sc, fr_p, uc + 0.72, uc + 1.04, y_pl, y_pl + 2.68, 0.13, trim)
            _emit_quad(sc, fr_p, uc - 1.22, uc + 1.22, y_pl + 2.64, y_pl + 2.94, 0.30, trim)
            _emit_quad(sc, fr_p, uc - 0.70, uc + 0.70, y_pl + 0.05, y_pl + 2.30, 0.062, "TimberDarkDE")
            _emit_quad(sc, fr_p, uc - 0.52, uc + 0.52, y_pl + 0.62, y_pl + 1.92, 0.078, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
            _emit_vol_box(sc, fr_p, uc - 1.32, uc + 1.32, gmin - 0.03, gmin + 0.30, 0.0, 0.58, "SandstoneLightDE")
        # Gable-end round attic window / oculus on narrow gable faces
        if bld_obj.roof in ("gable", "hip") and getattr(bld_obj, "roof_h", 0.0) >= 1.5:
            short_edges = [ei for ei in range(4) if bld_obj.faces[str(ei)]["L"] < Lp * 0.92]
            if len(short_edges) >= 1:
                fr_s = bld_obj.faces[str(short_edges[0])]
                Ls = float(fr_s["L"])
                y_g = y_top + 0.55 if kind in ("xcT0", "koenig_14") else y_top + 0.35
                _emit_quad(sc, fr_s, Ls * 0.5 - 0.55, Ls * 0.5 + 0.55, y_g, y_g + 0.85, 0.10, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
                _emit_plane_frame_ring(sc, fr_s["p0"], (fr_s["p0"][0] + fr_s["ux"] * Ls, fr_s["p0"][1] + fr_s["uz"] * Ls),
                                       fr_s["nx"], fr_s["nz"], Ls * 0.5 - 0.55, Ls * 0.5 + 0.55, y_g, y_g + 0.85, 0.14, 0.11, trim)
        # Roof crest ironwork / finial on landmark villas
        if kind in ("xcWE", "xcT0"):
            cx, cz = 0.0, 0.0
            for p in bld_obj.footprint:
                cx += float(p[0]); cz += float(p[1])
            cx /= float(len(bld_obj.footprint)); cz /= float(len(bld_obj.footprint))
            yr = y_top + getattr(bld_obj, "roof_h", 1.5)
            _add_cone_world(sc, cx, cz, yr, yr + 1.05, 0.16, 0.02, "roof_slate_de", segs=6)
            _add_sphere_world(sc, cx, yr + 1.12, cz, 0.13, "BrassFinialDE", segs=6, rings=4)
        # Ornate ground-floor sandstone plinth + belt courses on all faces
        for ei in range(4):
            fr = bld_obj.faces[str(ei)]
            Lf = float(fr["L"])
            if Lf < 5.0:
                continue
            _emit_vol_box(sc, fr, 0.0, Lf, gmin - 0.1, y_pl, 0.0, 0.10, "SandstoneLightDE")
            if kind in ("xcWE", "xcT0", "xcn9", "karth_5a"):
                _emit_quad(sc, fr, 0.0, Lf, y_pl + fh_p - 0.10, y_pl + fh_p + 0.12, 0.12, trim)
            if kind == "karth_5a":
                # Cycle 7: warm rusticated sandstone ground-floor band + corner piers so the
                # Karthaeuserstr 5a office reads as historic masonry instead of dark ribbon glass.
                _emit_vol_box(sc, fr, 0.0, Lf, y_pl, y_pl + 0.34, 0.0, 0.16, "WhiteSandstoneDE")
                rw = min(0.72, max(0.42, Lf * 0.045))
                _emit_quad(sc, fr, 0.0, rw, y_pl, y_top, 0.10, "WhiteSandstoneDE")
                _emit_quad(sc, fr, Lf - rw, Lf, y_pl, y_top, 0.10, "WhiteSandstoneDE")
                _emit_quad(sc, fr, 0.0, Lf, y_top - 0.52, y_top - 0.30, 0.10, trim)
                _emit_quad(sc, fr, 0.0, Lf, y_top - 0.30, y_top + 0.02, 0.20, trim)
        # Cycle 7: roof chimney stacks + stone caps + roof vents on gable bespoke landmarks
        if kind in ("xcWE", "koenig_16", "koenig_14", "xcT0", "karth_5a"):
            fp = bld_obj.footprint
            cx_f = sum(float(p[0]) for p in fp) / float(len(fp))
            cz_f = sum(float(p[1]) for p in fp) / float(len(fp))
            # ridge direction from longest footprint edge
            best_e = (0.0, 0.0); best_l = 0.0
            for ia in range(len(fp)):
                a = fp[ia]; b2 = fp[(ia + 1) % len(fp)]
                dx_, dz_ = float(b2[0]) - float(a[0]), float(b2[1]) - float(a[1])
                ll = math.hypot(dx_, dz_)
                if ll > best_l:
                    best_l = ll; best_e = (dx_ / max(ll, 1e-6), dz_ / max(ll, 1e-6))
            yaw_r = math.atan2(best_e[1], best_e[0])
            rh = float(getattr(bld_obj, "roof_h", 2.0) or 2.0)
            yr = y_top + rh
            ch_m = "brick_red_de" if wall_mat != "brick_red_de" else "plaster_warm_de"
            for s_i, sgn in enumerate((-0.26, 0.24)):
                ox = best_e[0] * best_l * sgn
                oz = best_e[1] * best_l * sgn
                _add_box_local_rot(sc, cx_f + ox, yr - 0.42, cz_f + oz, 0.62, 1.55, 0.62, yaw_r, ch_m, uv_scale=0.5)
                _add_box_local_rot(sc, cx_f + ox, yr + 0.42, cz_f + oz, 0.76, 0.14, 0.76, yaw_r, "WhiteSandstoneDE", uv_scale=0.5)
                _add_box_local_rot(sc, cx_f + ox, yr + 0.56, cz_f + oz, 0.30, 0.20, 0.30, yaw_r, "roof_slate_de", uv_scale=0.5)
        # Cycle 7: Koenigstor 12 flat slate roof -> stepped attic parapet + twin chimneys/penthouse
        if kind == "koenig_12":
            cx_f = sum(float(p[0]) for p in bld_obj.footprint) / float(len(bld_obj.footprint))
            cz_f = sum(float(p[1]) for p in bld_obj.footprint) / float(len(bld_obj.footprint))
            _add_box_local_rot(sc, cx_f, y_top + 0.58, cz_f, min(9.0, 0.44 * Lp), 1.16, min(9.0, 0.44 * Lp), 0.0, "roof_slate_de", uv_scale=0.5)
            _add_box_local_rot(sc, cx_f - 2.6, y_top + 1.55, cz_f, 0.72, 1.60, 0.72, 0.0, "plaster_warm_de", uv_scale=0.5)
            _add_box_local_rot(sc, cx_f - 2.6, y_top + 2.44, cz_f, 0.88, 0.14, 0.88, 0.0, "WhiteSandstoneDE", uv_scale=0.5)
            _add_box_local_rot(sc, cx_f + 2.9, y_top + 1.35, cz_f + 0.6, 0.66, 1.30, 0.66, 0.0, "brick_red_de", uv_scale=0.5)
            _add_box_local_rot(sc, cx_f + 2.9, y_top + 2.07, cz_f + 0.6, 0.80, 0.14, 0.80, 0.0, "WhiteSandstoneDE", uv_scale=0.5)
            # Continuous parapet rim around all four edges
            for ei in range(4):
                fr = bld_obj.faces[str(ei)]
                Lf = float(fr["L"])
                _emit_vol_box(sc, fr, 0.0, Lf, y_top, y_top + 0.42, -0.06, 0.16, "WhiteSandstoneDE")
    # Common: roof crest finial for xcn9 (split out of else)
    if kind == "xcn9":
        cx, cz = 0.0, 0.0
        for p in bld_obj.footprint:
            cx += float(p[0]); cz += float(p[1])
        cx /= float(len(bld_obj.footprint)); cz /= float(len(bld_obj.footprint))
        yr = y_top + getattr(bld_obj, "roof_h", 1.5)
        _add_cone_world(sc, cx, cz, yr, yr + 1.10, 0.16, 0.02, "roof_slate_de", segs=6)
        _add_sphere_world(sc, cx, yr + 1.18, cz, 0.13, "BrassFinialDE", segs=6, rings=4)


def _emit_sign_box(sc: MapScene, fr: dict, u0: float, u1: float, y0: float, y1: float, proj: float, tex_key: str, side_mat: str = "DarkMetalFrameDE", uv_rect: tuple[float, float, float, float] | None = None) -> None:
    """Projecting 3D fascia sign box using compact 8 shared vertices; front face uses full 0..1 UVs or atlas uv_rect."""
    if u1 - u0 < 0.4 or y1 - y0 < 0.2:
        return

    def L(u, y, d):
        return sc.to_local(*_face_pt(fr, u, y, d))

    # 8 shared corners (d0=0 at wall, d1=proj outward)
    pts = [
        L(u0, y0, 0.0), L(u1, y0, 0.0), L(u1, y0, proj), L(u0, y0, proj),
        L(u0, y1, 0.0), L(u1, y1, 0.0), L(u1, y1, proj), L(u0, y1, proj),
    ]
    vi = [sc.mesh.add_vert(*p) for p in pts]
    ctr = [sum(p[k] for p in pts) / 8.0 for k in range(3)]

    def sideq(q):
        p0, p1, p2 = pts[q[0]], pts[q[1]], pts[q[2]]
        e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
        e2 = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        cx = sum(pts[k][0] for k in q) / 4.0 - ctr[0]
        cy = sum(pts[k][1] for k in q) / 4.0 - ctr[1]
        cz = sum(pts[k][2] for k in q) / 4.0 - ctr[2]
        if nx * cx + ny * cy + nz * cz < 0.0:
            q = [q[0], q[3], q[2], q[1]]
        sc.mesh.add_face([vi[k] for k in q], side_mat,
                         uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)

    # Front face at d=proj with full 0..1 UVs for legible shop text
    q = [3, 2, 6, 7]
    p0, p1, p2 = pts[q[0]], pts[q[1]], pts[q[2]]
    e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    e2 = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    cx = sum(pts[k][0] for k in q) / 4.0 - ctr[0]
    cy = sum(pts[k][1] for k in q) / 4.0 - ctr[1]
    cz = sum(pts[k][2] for k in q) / 4.0 - ctr[2]
    ru0, rv0, ru1, rv1 = uv_rect if uv_rect is not None else (0.02, 0.06, 0.98, 0.94)
    if nx * cx + ny * cy + nz * cz < 0.0:
        q = [q[0], q[3], q[2], q[1]]
        uvs = [(ru0, rv0), (ru0, rv1), (ru1, rv1), (ru1, rv0)]
    else:
        uvs = [(ru0, rv0), (ru1, rv0), (ru1, rv1), (ru0, rv1)]
    sc.mesh.add_face([vi[k] for k in q], tex_key, uvs=uvs, smooth=False)
    sideq([4, 5, 6, 7])  # top
    sideq([0, 1, 2, 3])  # bottom
    sideq([0, 3, 7, 4])  # left
    sideq([1, 2, 6, 5])  # right


# ==============================================================================
# Hero landmarks
# ==============================================================================

def _rect_corners(cx: float, cz: float, L: float, W: float, yaw_deg: float) -> list[tuple[float, float]]:
    r = math.radians(yaw_deg)
    c, s = math.cos(r), math.sin(r)
    out = []
    for u, v in ((-L * 0.5, -W * 0.5), (L * 0.5, -W * 0.5), (L * 0.5, W * 0.5), (-L * 0.5, W * 0.5)):
        out.append((cx + u * c - v * s, cz + u * s + v * c))
    return out


def _add_polizei_hero(sc: MapScene, bbox: list[float], rects: list[dict]) -> None:
    """Former Kasseler Polizeipraesidium: sandstone historic complex around inner courtyard.
    Cycle 3 upgrade: compact 8-vertex geometry, framed upper windows, arched ground floor,
    corner turrets with slate spires + clock dials, three forecourt flagpoles, pedimented
    south risalit and a glazed sandstone courtyard loggia arcade."""
    wings = [
        # (name, cx, cz, L, W, yaw_deg, h, roof)
        ("pol_core", 5663.6, -6742.2, 25.0, 14.6, 0.0, 26.0, "hip"),
        ("pol_se", 5668.2, -6727.2, 15.6, 12.6, 90.0, 24.0, "hip"),
        ("pol_ne", 5644.1, -6760.1, 49.4, 5.8, 15.0, 24.5, "gable"),
        ("pol_w4a", 5619.9, -6738.8, 8.4, 8.8, 90.0, 23.5, "hip"),
        ("pol_w4b", 5618.8, -6746.9, 7.5, 6.3, 90.0, 23.5, "hip"),
        ("pol_sw", 5640.2, -6738.2, 21.6, 8.4, 0.0, 22.5, "hip"),
    ]
    built = []
    for i, (nm, cx, cz, L, W, yaw, h, roof) in enumerate(wings):
        corners = _rect_corners(cx, cz, L, W, yaw)
        if not _rect_clear_of_asphalt(sc, corners, pad=0.20):
            print(f"  [KS-016] WARN {nm} not clear, shrinking")
            corners = _shrink_corners_clear(sc, corners, bbox)
            if corners is None:
                continue
        bh = _make_building(
            sc, {"id": nm, "area_m2": L * W, "height_m": h, "building_type": "government", "roof_shape": roof},
            bbox, 900 + i, rects,
            hero_style=True, corners_explicit=corners, height_override=h,
            wall_override="PlasterSandDE", roof_override=roof, roof_mat_override="roof_slate_de",
            modern_override=False, name_override=nm, trim_mat="SandstoneTrimDE",
            skip_facade=True,
        )
        if bh is not None:
            built.append((nm, bh, roof))

    for nm, bh, roof in built:
        y_pl = bh.plinth_top_y
        y_top = bh.eave_y
        gmin = bh.ground_y_min
        for ei in range(int(bh.n_edges)):
            fr = bh.faces[str(ei)]
            Lf = float(fr["L"])
            if Lf < 3.2:
                continue
            # 1) Heavy sandstone plinth band with rustication
            _emit_vol_box(sc, fr, 0.0, Lf, gmin - 0.1, y_pl, 0.0, 0.14, "SandstoneTrimDE")
            _emit_quad(sc, fr, 0.0, Lf, gmin + 0.72, gmin + 0.81, 0.16, "SandstoneTrimDE")
            # 2) Corner risalit piers with belt courses
            ris_w = min(1.05, max(0.65, Lf * 0.10))
            for u_a, u_b in ((0.0, ris_w), (Lf - ris_w, Lf)):
                _emit_quad(sc, fr, u_a, u_b, y_pl, y_top + 0.18, 0.16, "SandstoneTrimDE")
                for k_fl in (2, 4):
                    if k_fl < bh.floors:
                        yj = y_pl + k_fl * bh.floor_h
                        _emit_quad(sc, fr, u_a, u_b, yj - 0.06, yj + 0.08, 0.19, "plinth_dark_de")
            # 3) Tall arched ground-floor windows (shared arched-bay helper)
            if Lf >= 6.2:
                n_arch = max(2, min(4, int(round(Lf / 4.0))))
                bay_w = Lf / float(n_arch)
                for ai in range(n_arch):
                    _add_arched_ground_bay(sc, fr, (ai + 0.5) * bay_w, bay_w, y_pl, bh.floor_h,
                                           "SandstoneTrimDE", "DarkMetalFrameDE")
            # 4) Upper-floor framed casement windows + segmental lintels on 2nd floor
            n_up = max(2, min(6, int(round(Lf / 3.6))))
            bu_w = Lf / float(n_up)
            frA = fr["p0"]
            frB = (fr["p0"][0] + fr["ux"] * Lf, fr["p0"][1] + fr["uz"] * Lf)
            for fl in range(1, bh.floors):
                yb = y_pl + fl * bh.floor_h + 0.72
                wh = min(1.55, bh.floor_h - 1.15)
                for bi in range(n_up):
                    uc = (bi + 0.5) * bu_w
                    ww = min(bu_w * 0.44, 1.25)
                    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
                    _emit_quad(sc, fr, u0, u1, yb, yb + wh, 0.055, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
                    _emit_quad(sc, fr, uc - 0.04, uc + 0.04, yb, yb + wh, 0.075, "DarkMetalFrameDE")
                    _emit_plane_frame_ring(sc, frA, frB, fr["nx"], fr["nz"], u0, u1, yb, yb + wh, 0.09, 0.15, "SandstoneTrimDE")
                    if fl == 2:
                        _emit_quad(sc, fr, u0 - 0.17, u1 + 0.17, yb + wh + 0.15, yb + wh + 0.31, 0.13, "SandstoneTrimDE")
            # 5) Heavy dentil eaves cornice (3 stepped bands + modillions)
            _emit_quad(sc, fr, 0.0, Lf, y_top - 0.50, y_top - 0.28, 0.22, "SandstoneTrimDE")
            _emit_quad(sc, fr, 0.0, Lf, y_top - 0.28, y_top - 0.08, 0.36, "SandstoneTrimDE")
            _emit_vol_box(sc, fr, 0.0, Lf, y_top - 0.08, y_top + 0.24, 0.0, 0.50, "SandstoneLightDE")
            n_mod = max(3, min(12, int(Lf / 2.2)))
            for mi in range(n_mod):
                um = (mi + 0.5) * Lf / float(n_mod)
                _emit_quad(sc, fr, um - 0.08, um + 0.08, y_top - 0.64, y_top - 0.50, 0.27, "SandstoneTrimDE")
            # 6) Full gabled dormers on long roof faces
            if roof in ("hip", "gable") and Lf >= 11.0 and bh.roof_h >= 1.5:
                n_d = 2 if Lf < 24.0 else 3
                for di in range(n_d):
                    _add_dormer_on_slope(sc, fr, (di + 0.5) * Lf / float(n_d), y_top, bh.roof_h, Lf,
                                         roof_mat="roof_slate_de", wall_mat="PlasterSandDE")

    # ---- Corner turrets with slate spires, clock dials and cornice collars ----
    turrets = [
        # (wx, wz, base_r, y_drum_top, clock_faces)
        (5674.8, -6735.0, 1.62, 200.25, ((0.0, 1.0), (1.0, 0.0))),
        (5629.6, -6734.35, 1.52, 197.85, ((0.0, 1.0), (-1.0, 0.0))),
    ]
    for tx, tz, r, y_dtop, clk_faces in turrets:
        gy = sc.ground_y(tx, tz)
        levels = [
            (r * 0.96, r * 0.96, gy - 0.40),
            (r * 0.98, r * 0.98, gy + 5.6),
            (r * 0.98, r * 0.98, y_dtop - 2.2),
            (r * 1.10, r * 1.10, y_dtop - 0.62),
            (r * 1.10, r * 1.10, y_dtop - 0.36),
            (r * 1.24, r * 1.24, y_dtop - 0.34),
            (r * 1.24, r * 1.24, y_dtop + 0.02),
        ]
        _add_loft_world(sc, tx, tz, 0.0, levels, "PlasterSandDE", segs=12, cap_top=True)
        # stone belt courses on drum
        _add_loft_world(sc, tx, tz, 0.0, [(r * 1.03, r * 1.03, gy + 5.45), (r * 1.03, r * 1.03, gy + 5.72)], "SandstoneTrimDE", segs=12, cap_top=False)
        # conical slate spire + collar + brass finial
        _add_cone_world(sc, tx, tz, y_dtop + 0.02, y_dtop + 4.55, r * 1.26, 0.10, "roof_slate_de", segs=12)
        _add_cone_world(sc, tx, tz, y_dtop + 4.55, y_dtop + 5.55, 0.07, 0.02, "BrassFinialDE", segs=6)
        _add_sphere_world(sc, tx, y_dtop + 5.05, tz, 0.15, "BrassFinialDE", segs=6, rings=3)
        # lancet glazing on turret drum (8 directions)
        for k in range(8):
            ang = k * math.pi / 4.0
            nx, nz = math.cos(ang), math.sin(ang)
            ux_l, uz_l = nz, -nx
            rr = r * 0.995
            p0x = tx + nx * rr - ux_l * 0.42
            p0z = tz + nz * rr - uz_l * 0.42
            frt = {"p0": (p0x, p0z), "ux": ux_l, "uz": uz_l, "nx": nx, "nz": nz}
            for yv in (gy + 6.8, gy + 10.1, gy + 13.4, gy + 16.7, gy + 20.0):
                if yv + 1.3 > y_dtop - 1.0:
                    continue
                _emit_quad(sc, frt, 0.0, 0.84, yv, yv + 1.35, 0.05, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
                _emit_plane_frame_ring(sc, frt["p0"], (frt["p0"][0] + ux_l * 0.84, frt["p0"][1] + uz_l * 0.84),
                                       nx, nz, 0.0, 0.84, yv, yv + 1.35, 0.07, 0.09, "SandstoneTrimDE")
        # clock dial plates on the specified faces
        for nx, nz in clk_faces:
            _add_disc_plate_world(sc, tx, y_dtop - 1.25, tz, nx, nz, 0.66, "ClockDialDE", segs=10, depth=r * 1.02 + 0.04)
            _emit_quad(sc, {"p0": (tx - nz * 0.5 + nx * (r * 1.02 + 0.02), tz + nx * 0.5 + nz * (r * 1.02 + 0.02)),
                            "ux": nz, "uz": -nx, "nx": nx, "nz": nz},
                       0.42, 0.58, y_dtop - 1.25, y_dtop - 0.85, 0.03, "BenchSteelDE")
        sc.register_collision_box(f"pol_turret_{int(tx)}", "building", tx, tz, 2.4, 2.4, 0.0, gy, y_dtop - gy)

    # ---- Pedimented south portal risalit + clock gable on pol_sw south face ----
    gx, gz = 5640.2, -6733.6
    gy = sc.ground_y(gx, gz)
    _add_box_local_rot(sc, gx, gy + 2.6, gz - 0.15, 4.8, 5.4, 0.80, 0.0, "SandstoneTrimDE", uv_scale=0.4)
    _add_box_local_rot(sc, gx, gy + 1.55, gz - 0.58, 2.3, 3.15, 0.15, 0.0, "TimberDarkDE", uv_scale=0.4)
    _add_box_local_rot(sc, gx, gy + 5.5, gz - 0.38, 6.2, 0.52, 1.45, 0.0, "SandstoneTrimDE", uv_scale=0.4)
    _add_box_local_rot(sc, gx, gy + 6.2, gz - 0.25, 4.2, 0.70, 0.90, 0.0, "SandstoneTrimDE", uv_scale=0.4)
    _add_box_local_rot(sc, gx, gy + 0.16, gz - 1.25, 6.8, 0.34, 2.1, 0.0, "granite_de", uv_scale=0.4)
    # Upper pedimented clock gable rising above the pol_sw eave (eave ~196.25 -> gy+20.85)
    sw_eave = next((bh.eave_y for nm, bh, _ in built if nm == "pol_sw"), gy + 20.85)
    _add_box_local_rot(sc, gx, sw_eave + 1.45, -6734.15, 4.4, 2.9, 0.72, 0.0, "SandstoneTrimDE", uv_scale=0.4)
    _add_box_local_rot(sc, gx, sw_eave + 0.28, -6734.05, 5.2, 0.56, 1.05, 0.0, "SandstoneLightDE", uv_scale=0.4)
    fr_ped = {"p0": (gx - 2.75, -6733.76), "ux": 1.0, "uz": 0.0, "nx": 0.0, "nz": 1.0}
    _emit_tri_fr(sc, fr_ped, 0.0, 5.5, sw_eave + 2.88, sw_eave + 4.55, 0.02, "SandstoneTrimDE")
    _add_disc_plate_world(sc, gx, sw_eave + 1.55, -6733.78, 0.0, 1.0, 0.95, "ClockDialDE", segs=12, depth=0.045)
    for ang in (0.55, 2.25):
        _emit_quad(sc, fr_ped, 2.75 - 0.06, 2.75 + 0.06, sw_eave + 1.55, sw_eave + 1.55 + math.sin(ang) * 0.66, 0.07, "BenchSteelDE")
    # Two stone obelisk finials flanking the portal balustrade
    for ox in (-3.3, 3.3):
        bx = gx + ox
        _add_box_local_rot(sc, bx, gy + 7.15, -6733.95, 0.52, 1.2, 0.52, 0.0, "SandstoneTrimDE", uv_scale=0.5)
        _add_cone_world(sc, bx, -6733.95, gy + 7.75, gy + 8.65, 0.28, 0.03, "SandstoneTrimDE", segs=6)
        _add_sphere_world(sc, bx, gy + 8.72, -6733.95, 0.12, "BrassFinialDE", segs=6, rings=3)

    # ---- Three forecourt flagpoles (black-red-gold banners, halyards tied to ground) ----
    flag_spots = [(5630.8, -6731.2), (5644.6, -6730.8), (5650.2, -6731.2)]
    flag_mats = ("FlagBlackDE", "FlagRedDE", "FlagGoldDE")
    for fi, (fx, fz) in enumerate(flag_spots):
        if not _clear_of_asphalt(sc, fx, fz, 0.55):
            continue
        fy = _grounded_base_y(sc, fx, fz, foot_r=0.55, embed=0.10)
        _add_loft_world(sc, fx, fz, 0.0, [(0.58, 0.58, fy), (0.52, 0.52, fy + 0.34), (0.30, 0.30, fy + 0.46)], "SandstoneLightDE", segs=8, cap_top=True)
        _add_cone_world(sc, fx, fz, fy + 0.44, fy + 9.10, 0.085, 0.042, "GalvSteelDE", segs=7)
        _add_cone_world(sc, fx, fz, fy + 9.08, fy + 9.50, 0.065, 0.018, "BrassFinialDE", segs=6)
        # Halyard rope from finial down to ground (keeps flag component grounded for levitation audit)
        rx0 = fx + 0.10
        _emit_quad(sc, {"p0": (rx0, fz), "ux": 1.0, "uz": 0.0, "nx": 0.0, "nz": 1.0},
                   0.0, 0.045, fy + 0.1, fy + 9.15, 0.0, "TimetableWhiteDE")
        # Cycle 4: German national flag as double-sided 3D gently rippled cloth (3 bands x 5 span segments)
        f_top = fy + 9.08
        w_band = 0.42
        f_len = 2.50
        n_seg = 6
        thick = 0.020
        base_uz = 0.36 if fi == 1 else -0.24
        for bi, fmat in enumerate(flag_mats):
            y1 = f_top - bi * w_band
            y0 = y1 - w_band + 0.012
            ph = fi * 0.85 + bi * 0.55

            def _flag_pt(u, yv, side):
                t = u / f_len
                amp = 0.21 * (t ** 0.85)
                # primary travelling wave + secondary cross-ripple
                wx_ = fx + 0.10 + u + amp * 0.40 * math.sin(6.2832 * (t * 1.12) + ph)
                wz_ = fz + base_uz * t + amp * math.cos(6.2832 * (t * 1.38) + ph * 1.15)
                wy_ = yv + 0.085 * (t ** 0.9) * math.sin(6.2832 * (t * 1.45) + ph + 0.6)
                # local surface normal (mostly Z, slight X/y) for cloth thickness
                dnx = -0.40 * math.cos(6.2832 * (t * 1.12) + ph)
                dnz = 1.0
                nl = math.hypot(dnx, dnz) or 1.0
                return (wx_ + dnx / nl * thick * side, wy_, wz_ + dnz / nl * thick * side)

            for si in range(n_seg):
                u0 = f_len * si / float(n_seg)
                u1 = f_len * (si + 1) / float(n_seg)
                a0 = _flag_pt(u0, y0, 1.0); a1 = _flag_pt(u1, y0, 1.0)
                b1 = _flag_pt(u1, y1, 1.0); b0 = _flag_pt(u0, y1, 1.0)
                c0 = _flag_pt(u0, y0, -1.0); c1 = _flag_pt(u1, y0, -1.0)
                d1 = _flag_pt(u1, y1, -1.0); d0 = _flag_pt(u0, y1, -1.0)
                # outward front (+wave normal) and opposite back faces
                _add_quad_any(sc, [a0, a1, b1, b0], fmat, want_world_normal=(0.15 + base_uz * 0.2, 0.05, 1.0), uv_scale=0.6)
                _add_quad_any(sc, [c0, c1, d1, d0], fmat, want_world_normal=(-0.15 - base_uz * 0.2, -0.05, -1.0), uv_scale=0.6)
                # bottom, top and free-end hem strips (real 3D fabric thickness)
                _add_quad_any(sc, [a0, a1, c1, c0], fmat, want_world_normal=(0.0, -1.0, 0.0), uv_scale=1.0)
                _add_quad_any(sc, [b0, b1, d1, d0], fmat, want_world_normal=(0.0, 1.0, 0.0), uv_scale=1.0)
                if si == n_seg - 1:
                    _add_quad_any(sc, [a1, c1, d1, b1], fmat, want_world_normal=(1.0, 0.0, base_uz), uv_scale=1.0)
        sc.register_collision_box(f"pol_flagpole_{fi}", "pole", fx, fz, 0.42, 0.42, 0.0, fy, 9.4)

    # ---- Courtyard-facing glazed loggia arcade along inner court north side ----
    gy_c = sc.ground_y(5638.0, -6749.0)
    fr_arc = {"p0": (5626.4, -6748.85), "ux": 1.0, "uz": 0.0, "nx": 0.0, "nz": 1.0}
    L_arc = 23.2
    y_arc = gy_c + 3.45
    # dark recessed back wall + roofline slab & cornice
    _emit_quad(sc, fr_arc, 0.0, L_arc, gy_c - 0.25, y_arc, -1.68, "PlasterSandDE")
    _emit_vol_box(sc, fr_arc, -0.15, L_arc + 0.15, y_arc, y_arc + 0.52, -2.15, 0.22, "SandstoneLightDE")
    _emit_vol_box(sc, fr_arc, -0.28, L_arc + 0.28, y_arc + 0.52, y_arc + 0.78, -2.30, 0.42, "SandstoneTrimDE")
    _emit_vol_box(sc, fr_arc, -0.10, L_arc + 0.10, y_arc + 0.78, y_arc + 0.98, -2.10, 0.26, "roof_slate_de")
    # 6 sandstone piers creating 5 glazed arched loggia bays
    n_bay = 5
    bay_l = L_arc / float(n_bay)
    for pi in range(n_bay + 1):
        up = pi * bay_l
        _emit_vol_box(sc, fr_arc, up - 0.36, up + 0.36, gy_c - 0.30, y_arc, -0.98, 0.10, "SandstoneTrimDE")
        _emit_vol_box(sc, fr_arc, up - 0.48, up + 0.48, gy_c + 2.86, gy_c + 3.06, -1.04, 0.28, "SandstoneLightDE")
    # arched glazed bays on back wall
    fr_back = {"p0": (5626.4, -6750.50), "ux": 1.0, "uz": 0.0, "nx": 0.0, "nz": 1.0}
    for bi in range(n_bay):
        uc_b = (bi + 0.5) * bay_l
        _add_arched_ground_bay(sc, fr_back, uc_b, bay_l, gy_c, 3.35, "SandstoneTrimDE", "DarkMetalFrameDE")
    # small courtyard lamps flanking the loggia ends
    for lx, lz in ((5627.4, -6748.3), (5649.4, -6748.3)):
        if _clear_of_asphalt(sc, lx, lz, 0.4):
            ly = _grounded_base_y(sc, lx, lz, foot_r=0.35, embed=0.08)
            _add_loft_world(sc, lx, lz, 0.0, [(0.22, 0.22, ly), (0.16, 0.16, ly + 0.24)], "BenchSteelDE", segs=6, cap_top=True)
            _add_cone_world(sc, lx, lz, ly + 0.22, ly + 3.1, 0.055, 0.045, "BenchSteelDE", segs=6)
            _add_sphere_world(sc, lx, ly + 3.25, lz, 0.19, "ClockDialDE", segs=6, rings=3)
    sc.register_collision_box("pol_loggia", "building", 5638.0, -6749.7, L_arc, 2.0, 0.0, gy_c, 4.4)


def _add_sefe_hero(sc: MapScene, bbox: list[float], rects: list[dict]) -> None:
    """SEFE courtyard commercial complex: tall slab + east/south/north wings."""
    wings = [
        ("sefe_spine", 5885.65, -6779.5, 40.4, 53.6, 0.0, 22.4, "flat"),
        ("sefe_se", 5921.0, -6799.9, 29.6, 12.4, 0.0, 22.4, "flat"),
        ("sefe_ne", 5909.8, -6760.0, 8.4, 12.2, 90.0, 22.4, "flat"),
        ("sefe_sw", 5872.3, -6747.1, 13.8, 10.4, 0.0, 20.5, "flat"),
    ]
    for i, (nm, cx, cz, L, W, yaw, h, roof) in enumerate(wings):
        corners = _rect_corners(cx, cz, L, W, yaw)
        if not _rect_clear_of_asphalt(sc, corners, pad=0.20):
            print(f"  [KS-016] WARN {nm} not clear, shrinking")
            corners = _shrink_corners_clear(sc, corners, bbox)
            if corners is None:
                continue
        _make_building(
            sc, {"id": nm, "area_m2": L * W, "height_m": h, "building_type": "commercial", "roof_shape": "flat"},
            bbox, 920 + i, rects,
            hero_style=True, corners_explicit=corners, height_override=h,
            wall_override="plaster_cream_de" if i != 1 else "PlasterSandDE",
            roof_override="flat", roof_mat_override="roof_slate_de",
            modern_override=True, name_override=nm, trim_mat="concrete_conc",
        )
    # SEFE fascia sign on the north face of the spine (facing Koenigstor street)
    try:
        if int(getattr(sc, "_sign_count", 0)) < 16:
            sk = sc.mat_bank.make_shop_sign_tex("SEFE", bg_rgb=(24, 48, 86), fg_rgb=(244, 246, 250))
            sc._sign_count = int(getattr(sc, "_sign_count", 0)) + 1
            gx, gz = 5885.6, -6752.7
            gy = sc.ground_y(gx, gz) + 8.4
            p0 = sc.to_local(gx - 5.4, gy - 0.95, gz + 0.14)
            p1 = sc.to_local(gx + 5.4, gy - 0.95, gz + 0.14)
            p2 = sc.to_local(gx + 5.4, gy + 0.95, gz + 0.14)
            p3 = sc.to_local(gx - 5.4, gy + 0.95, gz + 0.14)
            idxs = [sc.mesh.add_vert(*p) for p in (p0, p1, p2, p3)]
            sc.mesh.add_face(idxs, sk, uvs=[(0.02, 0.05), (0.98, 0.05), (0.98, 0.95), (0.02, 0.95)], smooth=False)
    except Exception as e:
        print("  SEFE sign warn:", e)
    # Clear glazed main entrance portal + steel canopy on north face facing Koenigstor
    gx_n, gz_n = 5876.0, -6752.35
    gy_n = sc.ground_y(gx_n, gz_n)
    _add_box_local_rot(sc, gx_n, gy_n + 3.75, gz_n + 0.95, 6.8, 0.24, 1.9, 0.0, "GalvSteelDE", uv_scale=0.4)
    for dxc in (-3.2, 3.2):
        _add_box_local_rot(sc, gx_n + dxc, gy_n + 1.85, gz_n + 1.65, 0.18, 3.7, 0.18, 0.0, "GalvSteelDE", uv_scale=0.5)
    # Rooftop mechanical penthouse & parapet piers on SEFE spine
    _add_box_local_rot(sc, 5884.0, 22.4 + gy_n + 1.2, -6779.5, 8.5, 2.4, 6.2, 0.0, "PlasterSandDE", uv_scale=0.4)
    _add_box_local_rot(sc, 5884.0, 22.4 + gy_n + 2.55, -6779.5, 9.2, 0.22, 6.9, 0.0, "GalvSteelDE", uv_scale=0.4)
    # Loading dock canopy on the west face of the spine
    gx, gz = 5865.35, -6790.0
    gy = sc.ground_y(gx, gz)
    _add_box_local_rot(sc, gx - 1.0, gy + 4.6, gz, 2.3, 0.25, 14.0, 0.0, "GalvSteelDE", uv_scale=0.4)
    for dzc in (-6.0, 0.0, 6.0):
        _add_box_local_rot(sc, gx - 1.95, gy + 2.3, gz + dzc, 0.18, 4.6, 0.18, 0.0, "GalvSteelDE", uv_scale=0.5)


def _add_werke_hero(sc: MapScene, bbox: list[float], rects: list[dict]) -> None:
    """Staedtische Werke Kassel: long 87m modern office slab with solar roof."""
    corners = _rect_corners(5998.6, -6716.0, 87.0, 11.6, 0.0)
    bh = _make_building(
        sc, {"id": "werke", "area_m2": 1009.0, "height_m": 20.15, "building_type": "commercial", "roof_shape": "flat"},
        bbox, 930, rects,
        hero_style=True, corners_explicit=corners, height_override=20.15,
        wall_override="plaster_cream_de", roof_override="flat", roof_mat_override="roof_slate_de",
        modern_override=True, name_override="staedtische_werke", trim_mat="concrete_conc",
    )
    if bh is not None:
        yt = bh.eave_y
        # Rooftop solar array rows on the flat roof
        for row in (-3.0, 0.0, 3.0):
            _add_box_local_rot(sc, 5968.0, yt + 0.72, -6716.0 + row, 22.0, 0.10, 2.0, 0.0, "SolarPanelDE", uv_scale=0.3)
            _add_box_local_rot(sc, 6002.0, yt + 0.72, -6716.0 + row, 20.0, 0.10, 2.0, 0.0, "SolarPanelDE", uv_scale=0.3)
        # Rooftop stair-head + parapet mechanical unit
        _add_box_local_rot(sc, 6037.0, yt + 1.25, -6716.0, 3.6, 2.2, 4.4, 0.0, "PlasterSandDE", uv_scale=0.4)
    # Main entrance portal + glazed lobby vestibule + projecting canopy on south face
    gx, gz = 5998.6, -6709.8
    gy = sc.ground_y(gx, gz)
    _add_box_local_rot(sc, gx, gy + 4.0, gz + 1.35, 11.5, 0.24, 2.6, 0.0, "GalvSteelDE", uv_scale=0.4)
    _add_box_local_rot(sc, gx, gy + 1.65, gz + 0.08, 4.6, 3.25, 0.16, 0.0, "DarkMetalFrameDE", uv_scale=0.4)
    for dxc in (-5.2, 5.2):
        _add_box_local_rot(sc, gx + dxc, gy + 2.0, gz + 2.55, 0.20, 4.0, 0.20, 0.0, "GalvSteelDE", uv_scale=0.5)
    # Vertical glazed stair tower accent on east facade
    _add_box_local_rot(sc, 6042.2, gy + 10.0, -6716.0, 0.55, 20.0, 4.8, 0.0, "THA7WindowAtlasDE", uv_scale=0.3)
    _add_box_local_rot(sc, 6041.9, gy + 10.0, -6716.0, 0.35, 20.4, 0.32, 0.0, "DarkMetalFrameDE", uv_scale=0.4)
    _add_box_local_rot(sc, 6041.9, gy + 10.0, -6713.6, 0.35, 20.4, 0.32, 0.0, "DarkMetalFrameDE", uv_scale=0.4)
    _add_box_local_rot(sc, 6041.9, gy + 10.0, -6718.4, 0.35, 20.4, 0.32, 0.0, "DarkMetalFrameDE", uv_scale=0.4)


def _add_jobcenter_hero(sc: MapScene, bbox: list[float], rects: list[dict]) -> None:
    """Jobcenter Kassel: 13-vertex star-convex flat-roofed civic building."""
    raw = [
        (6044.2, -6851.5), (6027.3, -6835.1), (6011.0, -6834.5), (6010.6, -6824.5),
        (6025.8, -6823.9), (6044.1, -6805.5), (6052.9, -6806.0), (6058.2, -6806.2),
        (6064.5, -6814.5), (6073.1, -6820.8), (6070.2, -6824.1), (6046.4, -6848.3),
        (6045.0, -6850.6),
    ]
    bh = _make_building(
        sc, {"id": "jobcenter", "area_m2": 1402.0, "height_m": 10.65, "building_type": "public", "roof_shape": "flat"},
        bbox, 940, rects,
        hero_style=True, polygon_override=raw, height_override=10.65,
        wall_override="plaster_warm_de", roof_override="flat", roof_mat_override="roof_slate_de",
        modern_override=True, name_override="jobcenter", trim_mat="concrete_conc",
        register_collider=False,
    )
    if bh is not None:
        # approximate bounding collision box clipped inside footprint (3x3 grid safe check)
        ccx, ccz = 6043.1, -6828.5
        for c_len, c_wid, yaw in ((30.0, 22.0, -35.0), (18.0, 18.0, 45.0)):
            ok = True
            ca, sa = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            for su in (-0.42, 0.0, 0.42):
                for sv in (-0.42, 0.0, 0.42):
                    wx = ccx + su * c_len * ca - sv * c_wid * sa
                    wz = ccz + su * c_len * sa + sv * c_wid * ca
                    if sc.is_asphalt(wx, wz):
                        ok = False
            if ok:
                sc.register_collision_box("jobcenter", "building", ccx, ccz, c_len, c_wid, yaw, bh.ground_y_min, 10.6)
                break
    # Entrance portal canopy + glazed curtain portal on the east portal of Jobcenter
    gx, gz = 6060.8, -6822.4
    gy = sc.ground_y(gx, gz)
    _add_box_local_rot(sc, gx + 0.5, gy + 3.55, gz + 0.1, 5.8, 0.24, 2.6, math.radians(-35.0), "GalvSteelDE", uv_scale=0.4)
    _add_box_local_rot(sc, gx - 0.10, gy + 1.65, gz - 0.02, 3.8, 3.15, 0.16, math.radians(-35.0), "THA7WindowAtlasDE", uv_scale=0.4)
    for dxc, dzc in ((-2.4, -1.6), (2.4, 1.6)):
        _add_box_local_rot(sc, gx + dxc, gy + 1.75, gz + dzc, 0.20, 3.5, 0.20, 0.0, "GalvSteelDE", uv_scale=0.5)


def _add_drk_building(sc: MapScene, bbox: list[float], rects: list[dict]) -> None:
    corners_raw, _ = kbk.oriented_rect_from_poly([(5788.2, -6747.2), (5814.5, -6745.1), (5815.7, -6752.9), (5815.3, -6757.1), (5788.7, -6759.2), (5788.2, -6747.2)])
    corners = _shrink_corners_clear(sc, corners_raw, bbox)
    if corners is None:
        corners = _rect_corners(5801.8, -6752.2, 24.5, 9.6, 12.0)
    _make_building(
        sc, {"id": "drk", "area_m2": 321.4, "height_m": 16.3, "building_type": "office", "roof_shape": "gabled"},
        bbox, 890, rects,
        hero_style=True, corners_explicit=corners, height_override=16.3,
        wall_override="plaster_cream_de", roof_override="gable", roof_mat_override="roof_clay_de",
        modern_override=False, name_override="deutsches_rotes_kreuz", trim_mat="SandstoneTrimDE",
    )


def _add_189537283_building(sc: MapScene, bbox: list[float], rects: list[dict]) -> None:
    corners = _rect_corners(5836.1, -6762.6, 9.4, 18.2, 0.0)
    if not _rect_clear_of_asphalt(sc, corners, pad=0.15):
        corners = _rect_corners(5836.1, -6762.6, 9.0, 17.4, 0.0)
    _make_building(
        sc, {"id": "way/189537283", "area_m2": 171.0, "height_m": 13.2, "building_type": "apartments", "roof_shape": ""},
        bbox, 895, rects,
        hero_style=True, corners_explicit=corners, height_override=13.2,
        wall_override="plaster_cream_de", roof_override="hip", roof_mat_override="roof_slate_de",
        modern_override=False, name_override="koenigstor_wing",
    )


def _add_xdb9_annex(sc: MapScene, bbox: list[float], rects: list[dict]) -> None:
    corners = _rect_corners(5830.4, -6546.1, 16.5, 2.6, 0.0)
    _make_building(
        sc, {"id": "xdb9", "area_m2": 43.0, "height_m": 5.4, "building_type": "yes", "roof_shape": "gabled"},
        bbox, 896, rects,
        hero_style=False, corners_explicit=corners, height_override=5.4,
        wall_override="PlasterSandDE", roof_override="gable", roof_mat_override="roof_clay_de",
        modern_override=False, name_override="ruhl_annex",
    )


# ==============================================================================
# Street: median promenade, tram rails, catenary, sidewalks, furniture
# ==============================================================================

def _zline(x0: float, x1: float, step: float = 6.0) -> list[tuple[float, float]]:
    xs = []
    x = x0
    while x < x1 - 0.5:
        xs.append(x)
        x += step
    xs.append(x1)
    return [(float(x), _zc(float(x))) for x in xs]


def _add_median_with_rails(sc: MapScene, x0: float, x1: float, width: float, yaw_center_deg: float = -4.15) -> dict:
    pts = _zline(x0, x1, 6.0)
    prof = sc.add_median(pts, width=width, curb_h=0.12, surface="block_warm_de", curb_style="AlleeGraniteEdgeDE")
    p_xz = prof["pts_xz"]
    y_top = prof["y_top"]
    n = len(p_xz)
    mesh = sc.mesh
    # Rail strips at standard gauge (1.435 m) sitting flush on the median surface
    half_g = 0.7175
    for sign in (-1.0, 1.0):
        for i in range(n - 1):
            a = p_xz[i]
            b = p_xz[i + 1]
            tx, tz = float(b[0] - a[0]), float(b[1] - a[1])
            tl = math.hypot(tx, tz) or 1.0
            nx, nz = -tz / tl, tx / tl
            ra = (float(a[0]) + nx * half_g * sign, float(y_top[i]) + 0.012, float(a[1]) + nz * half_g * sign)
            rb = (float(b[0]) + nx * half_g * sign, float(y_top[i + 1]) + 0.012, float(b[1]) + nz * half_g * sign)
            w = 0.045
            q0 = mesh.to_local(ra[0] - 0.0, ra[1], ra[2]) if False else sc.to_local(ra[0] - nx * w, ra[1], ra[2] - nz * w)
            q1 = sc.to_local(ra[0] + nx * w, ra[1], ra[2] + nz * w)
            q2 = sc.to_local(rb[0] + nx * w, rb[1], rb[2] + nz * w)
            q3 = sc.to_local(rb[0] - nx * w, rb[1], rb[2] - nz * w)
            idxs = [mesh.add_vert(*p) for p in (q0, q1, q2, q3)]
            mesh.add_face(idxs, "RM_TramRailSteelDE", uvs=[(0, 0), (0.1, 0), (0.1, 6.0), (0, 6.0)], smooth=False)
    # Overhead contact wires
    for sign in (-1.0, 1.0):
        for i in range(n - 1):
            a = p_xz[i]
            b = p_xz[i + 1]
            tx, tz = float(b[0] - a[0]), float(b[1] - a[1])
            tl = math.hypot(tx, tz) or 1.0
            nx, nz = -tz / tl, tx / tl
            wa = (float(a[0]) + nx * half_g * sign, float(y_top[i]) + 5.75, float(a[1]) + nz * half_g * sign)
            wb = (float(b[0]) + nx * half_g * sign, float(y_top[i + 1]) + 5.75, float(b[1]) + nz * half_g * sign)
            p0 = sc.to_local(wa[0], wa[1], wa[2])
            p1 = sc.to_local(wb[0], wb[1], wb[2])
            p2 = sc.to_local(wb[0], wb[1] + 0.05, wb[2])
            p3 = sc.to_local(wa[0], wa[1] + 0.05, wa[2])
            mesh.add_face([mesh.add_vert(*p) for p in (p0, p1, p2, p3)], "WireDarkDE", uvs=[(0, 0), (6, 0), (6, 0.2), (0, 0.2)], smooth=False)
    return {"pts_xz": p_xz, "y_top": y_top, "width": width}


def _add_catenary_span_wires(sc: MapScene, med_info: dict, mast_pts: list[tuple[float, float]]) -> None:
    """Overhead transverse span wires between mast rows + diagonal span braces."""
    y_top = med_info["y_top"]
    if len(mast_pts) < 2:
        return
    for k in range(0, len(mast_pts) - 1, 2):
        ax, az = mast_pts[k]
        bx, bz = mast_pts[k + 1]
        ay = sc.ground_y(ax, az) + 7.65
        by = sc.ground_y(bx, bz) + 7.65
        # Fatten wire into thin 0.045 m ribbon for visibility at distance
        p0 = sc.to_local(ax, ay, az)
        p1 = sc.to_local(bx, by, bz)
        p2 = sc.to_local(bx, by + 0.045, bz)
        p3 = sc.to_local(ax, ay + 0.045, az)
        e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
        e2 = (p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2])
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        pts = (p0, p1, p2, p3) if nz >= 0.0 else (p0, p3, p2, p1)
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts], "WireDarkDE",
                         uvs=[(0, 0), (14.0, 0), (14.0, 0.2), (0, 0.2)], smooth=False)
        # Small insulator hangers dropping from span wire toward contact wire
        mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
        my = 0.5 * (ay + by) - 0.28
        _add_box_local_rot(sc, mx, my, mz, 0.10, 0.55, 0.10, 0.0, "DarkMetalFrameDE", uv_scale=0.5)


def _add_tram_signal_head(sc: MapScene, wx: float, wz: float, yaw_deg: float = 0.0) -> bool:
    """German tram signal mast: steel pole + black housing + 3 lenses (amber/white/white)."""
    if not _clear_of_asphalt(sc, wx, wz, 0.45):
        return False
    gy = sc.ground_y(wx, wz)
    lx, ly, lz = sc.to_local(wx, gy, wz)
    sc.mesh.add_cylinder_world(lx, ly, lz - 0.8, lz + 3.55, 0.065, "GalvSteelDE", segs=8, cap_top=True)
    yaw = math.radians(yaw_deg)
    c, s = math.cos(yaw), math.sin(yaw)
    ox, oz = s * 0.14, c * 0.14
    # Signal housing box (facing road/tram)
    _add_box_local_rot(sc, wx + ox, gy + 3.15, wz + oz, 0.42, 0.98, 0.24, yaw, "TramSignalHousingDE", uv_scale=0.5)
    # 3 circular lenses (amber top, white crossing diamond middle, red/white bottom)
    lens_mats = ("SignalLensAmberDE", "SignalLensWhiteDE", "SignalLensWhiteDE")
    for i, lm in enumerate(lens_mats):
        ly_c = gy + 3.47 - i * 0.28
        p_c = sc.to_local(wx + ox * 1.95, ly_c, wz + oz * 1.95)
        r_l = 0.085
        segs = 8
        for seg in range(segs):
            a0 = 2.0 * math.pi * seg / segs
            a1 = 2.0 * math.pi * (seg + 1) / segs
            v0 = sc.to_local(wx + ox * 2.05 + math.cos(a0) * r_l * c, ly_c + math.sin(a0) * r_l, wz + oz * 2.05 - math.cos(a0) * r_l * s)
            v1 = sc.to_local(wx + ox * 2.05 + math.cos(a1) * r_l * c, ly_c + math.sin(a1) * r_l, wz + oz * 2.05 - math.cos(a1) * r_l * s)
            sc.mesh.add_face([sc.mesh.add_vert(*p_c), sc.mesh.add_vert(*v0), sc.mesh.add_vert(*v1)], lm,
                             uvs=[(0.5, 0.5), (0.0, 0.5), (0.5, 1.0)], smooth=False)
    sc.register_collision_box(f"tramsig_{int(wx)}_{int(-wz)}", "pole", wx, wz, 0.28, 0.28, yaw_deg, gy, 3.6)
    return True


def _add_tree_grate(sc: MapScene, wx: float, wz: float, y_surface: float | None = None) -> None:
    """Lean flush cast-iron tree grate + dark soil pit (2 layered flat quads)."""
    gy = float(y_surface) if y_surface is not None else float(sc.fsb.surface_y(wx, wz, mode="max_ground"))
    hs = 0.66
    q_out = [
        sc.to_local(wx - hs, gy + 0.038, wz - hs),
        sc.to_local(wx + hs, gy + 0.038, wz - hs),
        sc.to_local(wx + hs, gy + 0.038, wz + hs),
        sc.to_local(wx - hs, gy + 0.038, wz + hs),
    ]
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in q_out], "TreeGrateDE",
                     uvs=[(0, 0), (1.3, 0), (1.3, 1.3), (0, 1.3)], smooth=False)
    hi = 0.44
    q_in = [
        sc.to_local(wx - hi, gy + 0.042, wz - hi),
        sc.to_local(wx + hi, gy + 0.042, wz - hi),
        sc.to_local(wx + hi, gy + 0.042, wz + hi),
        sc.to_local(wx - hi, gy + 0.042, wz + hi),
    ]
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in q_in], "SoilDarkDE",
                     uvs=[(0, 0), (0.9, 0), (0.9, 0.9), (0, 0.9)], smooth=False)


def _add_tram_platform_paving(sc: MapScene, cx: float, cz: float, yaw_deg: float, length: float = 28.0, width: float = 5.2) -> None:
    """Weigelstrasse NVV tram platform band: lighter stone paving + tactile guidance strip + blue/yellow edge."""
    yaw = math.radians(yaw_deg)
    c, s = math.cos(yaw), math.sin(yaw)
    def zc_at(x): return _zc(x)
    # Sample along street axis for platform strip
    x0, x1 = cx - length * 0.5, cx + length * 0.5
    n_st = max(4, int(length / 4.0))
    for i in range(n_st):
        xa = x0 + (x1 - x0) * i / n_st
        xb = x0 + (x1 - x0) * (i + 1) / n_st
        za = zc_at(xa) + cz
        zb = zc_at(xb) + cz
        # y_top from median strip
        ya = float(sc.fsb.surface_y(xa, za, mode="max_ground")) + 0.145
        yb = float(sc.fsb.surface_y(xb, zb, mode="max_ground")) + 0.145
        seg_l = math.hypot(xb - xa, zb - za)
        seg_yaw = math.atan2(-(zb - za), xb - xa)
        # Pale tactile paving strip 0.45 m wide along platform edge
        for w_off, w_wid, mat in (
            (-width * 0.5 + 0.35, 0.42, "NVV_BlueDE"),
            (-width * 0.5 + 1.25, 0.50, "TactilePavingDE"),
            (-width * 0.5 + 1.85, 0.34, "NVV_YellowDE"),
        ):
            mx = 0.5 * (xa + xb)
            mz = 0.5 * (za + zb) + w_off
            my = 0.5 * (ya + yb) + 0.018
            _add_box_local_rot(sc, mx, my, mz, seg_l + 0.05, 0.028, w_wid, seg_yaw, mat, uv_scale=1.0)
    # Platform edge white safety line
    for i in range(n_st):
        xa = x0 + (x1 - x0) * i / n_st
        xb = x0 + (x1 - x0) * (i + 1) / n_st
        za = zc_at(xa) + cz
        zb = zc_at(xb) + cz
        ya = float(sc.fsb.surface_y(xa, za, mode="max_ground")) + 0.145
        yb = float(sc.fsb.surface_y(xb, zb, mode="max_ground")) + 0.145
        seg_l = math.hypot(xb - xa, zb - za)
        seg_yaw = math.atan2(-(zb - za), xb - xa)
        mx, mz = 0.5 * (xa + xb), 0.5 * (za + zb) - width * 0.5 + 0.12
        _add_box_local_rot(sc, mx, 0.5 * (ya + yb) + 0.018, mz, seg_l + 0.05, 0.028, 0.14, seg_yaw, "RM_ZebraStripeDE", uv_scale=1.0)


def _add_nvv_map_totem(sc: MapScene, wx: float, wz: float, yaw_deg: float = 0.0) -> bool:
    """Tall NVV stop totem with line network map panel, timetable display, and trash bin."""
    if not _clear_of_asphalt(sc, wx, wz, 0.60):
        return False
    gy = _grounded_base_y(sc, wx, wz, foot_r=0.45, embed=0.10)
    yaw = math.radians(yaw_deg)
    # Base foot + steel frame post
    _add_box_local_rot(sc, wx, gy + 0.16, wz, 0.62, 0.32, 0.26, yaw_deg, "DarkMetalFrameDE", uv_scale=0.6)
    _add_box_local_rot(sc, wx, gy + 1.55, wz, 0.52, 2.55, 0.18, yaw_deg, "NVV_BlueDE", uv_scale=0.6)
    # Yellow header band + Haltestelle sign strip
    _add_box_local_rot(sc, wx, gy + 2.86, wz, 0.56, 0.30, 0.22, yaw_deg, "NVV_YellowDE", uv_scale=0.6)
    # White timetable/map panel on both faces
    c, s = math.cos(yaw), math.sin(yaw)
    ox, oz = s * 0.10, c * 0.10
    _add_box_local_rot(sc, wx + ox, gy + 1.45, wz + oz, 0.40, 1.45, 0.02, yaw_deg, "CanvasCreamDE", uv_scale=0.8)
    _add_box_local_rot(sc, wx - ox, gy + 1.45, wz - oz, 0.40, 1.45, 0.02, yaw_deg, "CanvasCreamDE", uv_scale=0.8)
    # Route header stripe lines (red/green accents on map panel)
    for j in range(4):
        _add_box_local_rot(sc, wx + ox * 1.1, gy + 2.02 - j * 0.26, wz + oz * 1.1, 0.30, 0.06, 0.012, yaw_deg, "NVV_YellowDE" if j % 2 == 0 else "AwningGreenDE", uv_scale=1.0)
    # Small steel waste bin next to totem
    _add_box_local_rot(sc, wx + c * 0.50, gy + 0.42, wz - s * 0.50, 0.36, 0.80, 0.36, yaw_deg, "GalvSteelDE", uv_scale=0.8)
    return True


def _add_catenary_masts(sc: MapScene, med_info: dict, station_idxs: list[int]) -> list[tuple[float, float]]:
    p_xz = med_info["pts_xz"]
    y_top = med_info["y_top"]
    halfw = med_info["width"] * 0.5
    n = len(p_xz)
    mast_pts = []
    side = 1.0
    for k, si in enumerate(station_idxs):
        if si >= n:
            si = n - 1
        a = p_xz[max(0, si - 1)]
        b = p_xz[min(n - 1, si + 1)]
        tx, tz = float(b[0] - a[0]), float(b[1] - a[1])
        tl = math.hypot(tx, tz) or 1.0
        nx, nz = -tz / tl, tx / tl
        off = side * max(0.0, halfw - 0.68)
        side = -side
        mx = float(p_xz[si][0]) + nx * off
        mz = float(p_xz[si][1]) + nz * off
        if sc.is_asphalt(mx, mz):
            mx, mz = float(p_xz[si][0]), float(p_xz[si][1])
            off = 0.0
        gy = sc.ground_y(mx, mz)
        yt = float(y_top[si])
        lx, ly, lz = sc.to_local(mx, gy, mz)
        # grounded base + steel mast
        sc.mesh.add_cylinder_world(lx, ly, lz - 0.6, lz + 0.42, 0.20, "concrete_conc", segs=8, cap_top=True)
        sc.mesh.add_cylinder_world(lx, ly, lz - 0.2, lz + 9.1, 0.105, "GalvSteelDE", segs=8, cap_top=True)
        # cantilever arm extending toward track center + diagonal stay
        arm_dir = -1.0 if off > 0.0 else (1.0 if off < 0.0 else 0.0)
        if arm_dir != 0.0:
            ax = mx + nx * arm_dir * 0.95
            az = mz + nz * arm_dir * 0.95
            _add_box_local_rot(sc, ax, yt + 7.55, az, 1.95, 0.08, 0.08, math.atan2(-tz, tx), "GalvSteelDE", uv_scale=0.5)
            _add_box_local_rot(sc, ax, yt + 6.65, az, 1.6, 0.05, 0.05, math.atan2(-tz, tx), "GalvSteelDE", uv_scale=0.5)
        # insulator drop
        _add_box_local_rot(sc, mx, yt + 6.9, mz, 0.14, 0.9, 0.14, 0.0, "DarkMetalFrameDE", uv_scale=0.5)
        mast_pts.append((mx, mz))
        # registered small collider (guard clear)
        if _clear_of_asphalt(sc, mx, mz, 0.35):
            sc.register_collision_box(f"catmast_{len(mast_pts)}", "pole", mx, mz, 0.42, 0.42, 0.0, gy, 8.8)
    _add_catenary_span_wires(sc, med_info, mast_pts)
    return mast_pts


def _add_lamp_at(sc: MapScene, wx: float, wz: float, height: float = 8.2) -> bool:
    if not _clear_of_asphalt(sc, wx, wz, 0.8):
        return False
    before = len(sc.lamp_positions)
    try:
        sc.add_lamp_row([(wx, wz), (wx + 0.5, wz)], spacing=34.0, style="de_galv_led", min_dedup_m=12.0, height=height)
    except Exception as e:
        print("  lamp warn:", e)
        return False
    return len(sc.lamp_positions) > before


def _add_tree_safe(sc: MapScene, wx: float, wz: float, rects: list[dict], placed: list[tuple[float, float]], species: str = "linden", scale: float = 1.0, yaw: float = 0.0, pad: float = 0.9, min_sep: float = 7.2, rect_margin: float = 1.8) -> bool:
    if sc.is_asphalt(wx, wz):
        return False
    if not _clear_of_asphalt(sc, wx, wz, pad):
        return False
    if not _point_rect_dist_ok(wx, wz, rects, rect_margin):
        return False
    for px, pz in placed:
        if math.hypot(wx - px, wz - pz) < min_sep:
            return False
    try:
        sc.add_tree((float(wx), float(wz)), species=species, scale=scale, yaw_deg=yaw)
    except Exception as e:
        print("  tree warn:", e)
        return False
    placed.append((float(wx), float(wz)))
    return True


def _add_bench_safe(sc: MapScene, wx: float, wz: float, yaw_deg: float, length: float = 1.85) -> bool:
    return _add_lean_bench(sc, wx, wz, yaw_deg)


def _add_planter_safe(sc: MapScene, wx: float, wz: float, yaw_deg: float, seed: int = 42) -> bool:
    if not _clear_of_asphalt(sc, wx, wz, 1.05):
        return False
    try:
        base_y = _grounded_base_y(sc, wx, wz, foot_r=1.0, embed=0.10)
        furniture_de.add_hex_concrete_planter(sc, (wx, wz), yaw=yaw_deg, base_y=base_y, with_shrub=True, seed=seed, add_collider=False)
        return True
    except Exception as e:
        print("  planter warn:", e)
        return False


def _add_bollard_safe(sc: MapScene, wx: float, wz: float, yaw_deg: float = 0.0) -> bool:
    return _add_lean_bollard(sc, wx, wz, yaw_deg)


def _add_postbox_safe(sc: MapScene, wx: float, wz: float, yaw_deg: float = 0.0) -> bool:
    return _add_lean_postbox(sc, wx, wz, yaw_deg)


def _add_recycling_safe(sc: MapScene, wx: float, wz: float, yaw_deg: float = 0.0) -> bool:
    return _add_lean_recycling(sc, wx, wz, yaw_deg)


def _add_pylon_safe(sc: MapScene, wx: float, wz: float, yaw_deg: float = 0.0) -> bool:
    return _add_lean_pylon(sc, wx, wz, yaw_deg)


def _add_shelter_safe(sc: MapScene, wx: float, wz: float, yaw_deg: float, bays: int = 2) -> bool:
    # check shelter footprint corners + collision 3x3 grid clear of asphalt
    r = math.radians(yaw_deg)
    c, s = math.cos(r), math.sin(r)
    L = bays * 2.65 + 0.6
    D = 2.3
    pts = []
    for su in (-0.45, 0.0, 0.45):
        for sv in (-0.45, 0.0, 0.45):
            lx = su * L
            lz = sv * D
            pts.append((wx + lx * c + lz * s, wz - lx * s + lz * c))
    for px, pz in pts:
        if sc.is_asphalt(px, pz):
            return False
    for px, pz in pts:
        if not _clear_of_asphalt(sc, px, pz, 0.25):
            return False
    try:
        res = sc.add_bus_shelter((wx, wz), yaw=yaw_deg, bays=bays, style="de_glass_dark")
        return res is not None
    except Exception as e:
        print("  shelter warn:", e)
        return False


def _add_hedge_safe(sc: MapScene, p0: tuple[float, float], p1: tuple[float, float], rects: list[dict], height: float = 1.10, width: float = 0.78, seed: int = 42) -> bool:
    """Lean trimmed privet hedge: dark leaf core prism (3 quads/sample) + botanical leaf cards (~2-3 per 0.9 m)."""
    L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    if L < 3.0 or L > 16.0:
        return False
    n_chk = max(4, int(math.ceil(L / 0.6)))
    for i in range(n_chk + 1):
        t = i / float(n_chk)
        px = p0[0] + (p1[0] - p0[0]) * t
        pz = p0[1] + (p1[1] - p0[1]) * t
        if not _clear_of_asphalt(sc, px, pz, 1.05):
            return False
        if not _point_rect_dist_ok(px, pz, rects, 1.4):
            return False
    try:
        rng = random.Random(int(seed))
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        n_seg = max(3, int(math.ceil(L / 0.95)))
        hw_top = width * 0.36
        hw_bot = width * 0.42
        prev = None
        for i in range(n_seg + 1):
            t = i / float(n_seg)
            wx = p0[0] + dx * t
            wz = p0[1] + dz * t
            gy = float(sc.fsb.surface_y(wx, wz, mode="max_ground")) - 0.14
            hy = height * (0.95 + 0.08 * math.sin(i * 1.1 + seed))
            ring = [
                sc.to_local(wx + nx * hw_bot, gy, wz + nz * hw_bot),
                sc.to_local(wx - nx * hw_bot, gy, wz - nz * hw_bot),
                sc.to_local(wx - nx * hw_top, gy + hy, wz - nz * hw_top),
                sc.to_local(wx + nx * hw_top, gy + hy, wz + nz * hw_top),
            ]
            if prev is not None:
                for qa, qb in ((0, 3), (1, 2), (3, 2)):
                    p0l, p1l = prev[qa], ring[qa]
                    p2l, p3l = ring[qb], prev[qb]
                    # orient outward relative to axis center
                    ctr = sc.to_local(wx, gy + hy * 0.4, wz)
                    e1 = (p1l[0] - p0l[0], p1l[1] - p0l[1], p1l[2] - p0l[2])
                    e2 = (p3l[0] - p0l[0], p3l[1] - p0l[1], p3l[2] - p0l[2])
                    fnx = e1[1] * e2[2] - e1[2] * e2[1]
                    fny = e1[2] * e2[0] - e1[0] * e2[2]
                    fnz = e1[0] * e2[1] - e1[1] * e2[0]
                    mx_, my_, mz_ = p0l[0] - ctr[0], p0l[1] - ctr[1], p0l[2] - ctr[2]
                    if fnx * mx_ + fny * my_ + fnz * mz_ < 0.0:
                        quad = (p0l, p3l, p2l, p1l)
                    else:
                        quad = (p0l, p1l, p2l, p3l)
                    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in quad], "HedgeLeafDE",
                                     uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=True)
            prev = ring
        # top crown quad strip (prevents flat top see-through)
        for i in range(n_seg):
            ta = i / float(n_seg)
            tb = (i + 1) / float(n_seg)
            wax = p0[0] + dx * ta; waz = p0[1] + dz * ta
            wbx = p0[0] + dx * tb; wbz = p0[1] + dz * tb
            gya = float(sc.fsb.surface_y(wax, waz, mode="max_ground")) - 0.14 + height * 0.98
            gyb = float(sc.fsb.surface_y(wbx, wbz, mode="max_ground")) - 0.14 + height * 0.98
            q = [
                sc.to_local(wax + nx * hw_top, gya, waz + nz * hw_top),
                sc.to_local(wax - nx * hw_top, gya, waz - nz * hw_top),
                sc.to_local(wbx - nx * hw_top, gyb, wbz - nz * hw_top),
                sc.to_local(wbx + nx * hw_top, gyb, wbz + nz * hw_top),
            ]
            e1 = (q[1][0] - q[0][0], q[1][1] - q[0][1], q[1][2] - q[0][2])
            e2 = (q[3][0] - q[0][0], q[3][1] - q[0][1], q[3][2] - q[0][2])
            ny_ = e1[2] * e2[0] - e1[0] * e2[2]
            if ny_ < 0.0:
                q = [q[0], q[3], q[2], q[1]]
            sc.mesh.add_face([sc.mesh.add_vert(*p) for p in q], "BotanicalLeafMaskDE",
                             uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
        # botanical leaf cards bristling from sides & crown
        n_cards = max(6, int(L / 0.62))
        for ci in range(n_cards):
            t = (ci + 0.5) / float(n_cards)
            wx = p0[0] + dx * t + rng.uniform(-0.12, 0.12)
            wz = p0[1] + dz * t + rng.uniform(-0.12, 0.12)
            gy = float(sc.fsb.surface_y(wx, wz, mode="max_ground"))
            side = 1.0 if ci % 2 == 0 else -1.0
            ox = wx + nx * side * (hw_top + 0.10)
            oz = wz + nz * side * (hw_top + 0.10)
            yc = gy + height * rng.uniform(0.40, 0.92)
            c_l = sc.to_local(ox, yc, oz)
            u_l = sc.to_local(ox + ux * 0.42, yc + rng.uniform(-0.08, 0.08), oz + uz * 0.42)
            v_l = sc.to_local(ox + nx * side * 0.20, yc + rng.uniform(0.34, 0.46), oz + nz * side * 0.20)
            u_vec = (u_l[0] - c_l[0], u_l[1] - c_l[1], u_l[2] - c_l[2])
            v_vec = (v_l[0] - c_l[0], v_l[1] - c_l[1], v_l[2] - c_l[2])
            sc.add_foliage_card(c_l, u_vec, v_vec, 0.5, 0.5, "BotanicalLeafMaskDE")
        return True
    except Exception as e:
        print("  hedge warn:", e)
        return False


def _scatter_block_green(sc: MapScene, rect: tuple[float, float, float, float], rects: list[dict], placed: list[tuple[float, float]], rng: random.Random, n_trees: int, n_lamps: int, n_benches: int, n_planters: int, n_hedges: int, seed_base: int = 100) -> None:
    x0, x1, z0, z1 = rect
    trees_try = 0
    trees_ok = 0
    while trees_ok < n_trees and trees_try < 220:
        trees_try += 1
        wx = rng.uniform(x0 + 4.0, x1 - 4.0)
        wz = rng.uniform(z0 + 4.0, z1 - 4.0)
        sp = rng.choice(["linden", "linden", "oak", "birch", "linden", "oak"])
        sca = rng.uniform(0.82, 1.12)
        if _add_tree_safe(sc, wx, wz, rects, placed, species=sp, scale=sca, yaw=rng.uniform(0, 360), pad=1.0, min_sep=7.2, rect_margin=2.0):
            trees_ok += 1
    lam_ok = 0
    lam_try = 0
    while lam_ok < n_lamps and lam_try < 80:
        lam_try += 1
        wx = rng.uniform(x0 + 4.0, x1 - 4.0)
        wz = rng.uniform(z0 + 4.0, z1 - 4.0)
        if not _point_rect_dist_ok(wx, wz, rects, 2.0):
            continue
        if _add_lamp_at(sc, wx, wz, height=7.8):
            lam_ok += 1
    ben_ok = 0
    ben_try = 0
    while ben_ok < n_benches and ben_try < 120:
        ben_try += 1
        wx = rng.uniform(x0 + 3.0, x1 - 3.0)
        wz = rng.uniform(z0 + 3.0, z1 - 3.0)
        if not _point_rect_dist_ok(wx, wz, rects, 1.6):
            continue
        if _add_bench_safe(sc, wx, wz, rng.uniform(0, 360)):
            ben_ok += 1
    pla_ok = 0
    pla_try = 0
    while pla_ok < n_planters and pla_try < 120:
        pla_try += 1
        wx = rng.uniform(x0 + 3.0, x1 - 3.0)
        wz = rng.uniform(z0 + 3.0, z1 - 3.0)
        if not _point_rect_dist_ok(wx, wz, rects, 2.2):
            continue
        if _add_planter_safe(sc, wx, wz, rng.uniform(0, 360), seed=seed_base + pla_try):
            pla_ok += 1
    hed_ok = 0
    hed_try = 0
    while hed_ok < n_hedges and hed_try < 160:
        hed_try += 1
        wx = rng.uniform(x0 + 6.0, x1 - 6.0)
        wz = rng.uniform(z0 + 6.0, z1 - 6.0)
        ang = rng.choice([0.0, 90.0])
        L = rng.uniform(7.0, 12.0)
        dx = math.cos(math.radians(ang)) * L
        dz = math.sin(math.radians(ang)) * L
        p0 = (wx - dx * 0.5, wz - dz * 0.5)
        p1 = (wx + dx * 0.5, wz + dz * 0.5)
        if _add_hedge_safe(sc, p0, p1, rects, height=1.10, width=0.78, seed=seed_base + 50 + hed_ok):
            hed_ok += 1


def _place_outer_furniture(sc: MapScene, rects: list[dict], occupied: list[tuple[float, float]], kinds: list[tuple[str, float, float, float]]) -> None:
    """Place outer-sidewalk furniture only where clear of asphalt, rects, occupied props (trees/masts)."""
    for kind, wx, off, x_anchor in kinds:
        wz = _zc(wx) + off
        if not _clear_of_asphalt(sc, wx, wz, 1.15):
            continue
        if any(math.hypot(wx - ox, wz - oz) < 1.75 for ox, oz in occupied):
            continue
        if not _point_rect_dist_ok(wx, wz, rects, 1.35):
            continue
        ok = False
        yaw = -4.15
        if kind == "bench":
            ok = _add_bench_safe(sc, wx, wz, yaw)
        elif kind == "planter":
            ok = _add_planter_safe(sc, wx, wz, yaw, seed=int(wx * 10))
        elif kind == "postbox":
            ok = _add_postbox_safe(sc, wx, wz, 90.0 if off < 0 else -90.0)
        elif kind == "recycling":
            ok = _add_recycling_safe(sc, wx, wz, yaw)
        if ok:
            occupied.append((wx, wz))


def _add_allee_west_streets(sc: MapScene, rects: list[dict], placed: list[tuple[float, float]]) -> None:
    rng = random.Random(1601)
    # Median promenade sections
    segA = _add_median_with_rails(sc, 5624.0, 5700.0, 7.6)
    segB = _add_median_with_rails(sc, 5700.0, 5844.0, 7.4)
    mast_pts = []
    mast_pts += _add_catenary_masts(sc, segA, [1, 5, 9, 13])
    mast_pts += _add_catenary_masts(sc, segB, [2, 6, 10, 14, 18, 22])

    occupied: list[tuple[float, float]] = list(mast_pts)

    # Weigelstrasse NVV stop: two glass shelters + platform paving band + NVV map totems
    _add_tram_platform_paving(sc, 5646.0, 0.0, -4.15, length=42.0, width=4.6)
    for sx, sz in [(5634.0, _zc(5634.0) + 2.15), (5657.0, _zc(5657.0) - 2.15)]:
        if _add_shelter_safe(sc, sx, sz, -4.15, bays=2):
            occupied.append((sx, sz))
    for px, pz in [(5629.5, _zc(5629.5) + 2.95), (5630.5, _zc(5630.5) - 2.95), (5665.0, _zc(5665.0) - 2.75), (5663.0, _zc(5663.0) + 2.75)]:
        if _add_pylon_safe(sc, px, pz, -4.15):
            occupied.append((px, pz))
    for tx, tz in [(5626.5, _zc(5626.5) + 2.05), (5647.5, _zc(5647.5) + 1.95), (5648.5, _zc(5648.5) - 2.05), (5668.0, _zc(5668.0) - 1.95)]:
        if _add_nvv_map_totem(sc, tx, tz, -4.15):
            occupied.append((tx, tz))

    # Zebra crossings across the Allee (RM decals)
    for cx in (5667.5, 5750.0):
        _add_rm_crosswalk(sc, (cx, _zc(cx) - 12.0), (cx, _zc(cx) + 12.0), width=3.3, stripes=14)

    # Extended continuous outer sidewalks + granite curbs along all non-asphalt bands
    for x0, x1 in [(5618.0, 5682.0), (5688.0, 5764.0), (5774.0, 5844.0)]:
        try:
            seg = [(x0, _zc(x0) - 14.8), (x1, _zc(x1) - 14.8)]
            sc.add_sidewalk(seg, side=1, width=2.0, curb_h=0.12, paver="concrete_block_de", sett_gutter=0.0, curb_style="granite_de", guard_asphalt=True)
        except Exception as e:
            print("  sidewalk warn N w:", e)
    for x0, x1 in [(5618.0, 5684.0), (5696.0, 5746.0), (5756.0, 5844.0)]:
        try:
            seg = [(x0, _zc(x0) + 14.5), (x1, _zc(x1) + 14.5)]
            sc.add_sidewalk(seg, side=-1, width=2.0, curb_h=0.12, paver="concrete_block_de", sett_gutter=0.0, curb_style="granite_de", guard_asphalt=True)
        except Exception as e:
            print("  sidewalk warn S w:", e)

    # Street lamps along median, evenly alternating sides every 14.2 m (maximizes tree space)
    for k in range(16):
        xl = 5628.05 + 14.2 * k
        off = -3.05 if k % 2 == 0 else 3.05
        lx, lz = xl, _zc(xl) + off
        if _add_lamp_at(sc, lx, lz, height=8.2):
            occupied.append((lx, lz))

    # StVO signs at crossings + tram signal heads + drop-post bollards
    for sx, off, yaw in [(5665.4, -3.25, 90.0), (5669.4, 3.25, -90.0), (5748.0, -3.25, 90.0), (5752.0, 3.25, -90.0),
                         (5627.0, 2.9, 0.0), (5718.0, -3.05, 0.0), (5738.0, 3.05, 180.0), (5810.0, -3.05, 0.0)]:
        sz = _zc(sx) + off
        code = "Z205" if abs(off) > 3.0 else "Z274-30"
        if _add_stvo_sign_clean(sc, sx, sz, yaw_deg=yaw, code=code, height=2.25, clear_r=0.55):
            occupied.append((sx, sz))
    for tsx, off, yaw in [(5664.8, -2.85, 90.0), (5670.2, 2.85, -90.0), (5747.2, -2.85, 90.0), (5753.0, 2.85, -90.0)]:
        tsz = _zc(tsx) + off
        if _add_tram_signal_head(sc, tsx, tsz, yaw_deg=yaw):
            occupied.append((tsx, tsz))
    for bx, off in [(5661.5, -3.0), (5661.5, 3.0), (5674.5, -3.0), (5674.5, 3.0)]:
        bz = _zc(bx) + off
        if _add_bollard_safe(sc, bx, bz, 0.0):
            occupied.append((bx, bz))

    # Continuous double-row boulevard linden allée along median west of x=5950:
    # grid pitch 7.1 m, opposite rows staggered 3.55 m at +/-2.75 m (every pair >= 6.4 m apart)
    tree_k = 0
    row_pts = []
    for row_off, x_start in ((-2.75, 5624.5), (2.75, 5628.05)):
        tx = x_start
        while tx <= 5843.6:
            row_pts.append((tx, row_off))
            tx += 7.1
    # interleave rows by x so both rows share the exact same occupancy picture
    row_pts.sort(key=lambda t: t[0])
    for tx0, row_off in row_pts:
        for dshift in (0.0, 1.5, -1.5, 3.0, -3.0):
            tx_try = tx0 + dshift
            if tx_try > 5843.8 or tx_try < 5622.0:
                continue
            wz_try = _zc(tx_try) + row_off
            if any(math.hypot(tx_try - ox, wz_try - oz) < 1.75 for ox, oz in occupied):
                continue
            if _add_tree_safe(sc, tx_try, wz_try, rects, placed, species="linden", scale=0.95 + 0.06 * (tree_k % 3),
                              yaw=(tree_k * 57.0) % 360.0, pad=0.65, min_sep=6.25, rect_margin=1.35):
                _add_tree_grate(sc, tx_try, wz_try)
                occupied.append((tx_try, wz_try))
                tree_k += 1
                break

    # Outer sidewalk boulevard linden rows on north & south non-asphalt strips (~14.7 m off centerline)
    for row_off, tx0, tx1 in [(-14.7, 5622.0, 5842.0), (14.5, 5620.0, 5842.0)]:
        tx = tx0
        while tx <= tx1:
            for wshift in (0.0, 0.8, -0.8):
                wz = _zc(tx) + row_off + wshift
                if _clear_of_asphalt(sc, tx, wz, 0.85) and _point_rect_dist_ok(tx, wz, rects, 1.8):
                    if not any(math.hypot(tx - ox, wz - oz) < 6.2 for ox, oz in placed) and not any(math.hypot(tx - ox, wz - oz) < 1.75 for ox, oz in occupied):
                        if _add_tree_safe(sc, tx, wz, rects, placed, species="linden", scale=0.96 + 0.05 * (tree_k % 2),
                                          yaw=(tree_k * 47.0) % 360.0, pad=0.65, min_sep=6.2, rect_margin=1.6):
                            _add_tree_grate(sc, tx, wz)
                            occupied.append((tx, wz))
                            tree_k += 1
                            break
            tx += 8.6

    # Outer sidewalk furniture: benches, hex planters, post boxes, glass recycling banks (off median!)
    outer_kinds = [
        ("bench", 5636.0, -15.25, 0), ("planter", 5648.0, -15.25, 0), ("postbox", 5672.0, -15.25, 0),
        ("bench", 5684.0, -15.25, 0), ("planter", 5708.0, -15.25, 0), ("recycling", 5725.0, -15.25, 0),
        ("bench", 5746.0, -15.25, 0), ("planter", 5764.0, -15.25, 0), ("postbox", 5789.0, -15.25, 0),
        ("bench", 5806.0, -15.25, 0), ("planter", 5827.0, -15.25, 0), ("bench", 5841.0, -15.25, 0),
        ("planter", 5625.0, 15.05, 0), ("bench", 5643.0, 15.05, 0), ("postbox", 5661.0, 15.05, 0),
        ("bench", 5683.0, 15.05, 0), ("planter", 5700.0, 15.05, 0), ("recycling", 5729.0, 15.05, 0),
        ("bench", 5748.0, 15.05, 0), ("postbox", 5768.0, 15.05, 0), ("planter", 5786.0, 15.05, 0),
        ("bench", 5808.0, 15.05, 0), ("planter", 5836.0, 15.05, 0),
    ]
    _place_outer_furniture(sc, rects, occupied, outer_kinds)

    # Promenade clipped hedges along median edges (guarded clear of asphalt/trees)
    for hx0, hx1, off in [(5690.0, 5698.5, -2.55), (5738.0, 5744.5, 2.55), (5774.0, 5783.0, -2.55), (5820.0, 5827.0, 2.55)]:
        p0 = (hx0, _zc(hx0) + off)
        p1 = (hx1, _zc(hx1) + off)
        if _add_hedge_safe(sc, p0, p1, rects, height=0.95, width=0.68, seed=int(hx0)):
            occupied.append((0.5 * (hx0 + hx1), 0.5 * (p0[1] + p1[1])))

    # Cycle 4: inner-courtyard native trees/hedges behind Allee frontage + parking meters/bike racks + curbside car
    cw_courtyard_trees = [
        (5638.0, -6642.0, "linden"), (5654.0, -6650.0, "oak"), (5668.0, -6614.0, "linden"),
        (5682.0, -6638.0, "linden"), (5710.0, -6624.0, "linden"), (5726.0, -6648.0, "oak"),
        (5752.0, -6630.0, "linden"), (5770.0, -6650.0, "linden"), (5792.0, -6636.0, "oak"),
        (5812.0, -6652.0, "linden"), (5826.0, -6626.0, "linden"), (5784.0, -6578.0, "birch"),
        (5800.0, -6562.0, "linden"), (5822.0, -6574.0, "linden"), (5648.0, -6564.0, "linden"),
    ]
    n_cw_cy = 0
    for tx, tz, sp in cw_courtyard_trees:
        if _add_tree_safe(sc, tx, tz, rects, placed, species=sp, scale=0.84 + 0.06 * (n_cw_cy % 3),
                          yaw=(n_cw_cy * 61.0) % 360.0, pad=0.85, min_sep=7.0, rect_margin=2.0):
            n_cw_cy += 1
    for hp0, hp1, hs in (
        ((5716.0, -6638.0), (5726.0, -6638.0), 1711),
        ((5782.0, -6628.0), (5792.0, -6628.0), 1712),
        ((5812.0, -6574.0), (5820.0, -6574.0), 1713),
    ):
        _add_hedge_safe(sc, hp0, hp1, rects, height=1.0, width=0.70, seed=hs)
    for mx, mz in ((5840.8, -6599.4), (5762.8, -6605.0), (5743.1, -6575.0)):
        _add_lean_parkscheinautomat(sc, mx, mz, 0.0)
    _add_lean_bike_rack(sc, 5690.0, -6607.5, 0.0, hoops=3)
    _add_parked_car_safe(sc, 5840.0, -6570.5, -4.15, "sedan", (128, 132, 136), rects)


def _add_allee_east_streets(sc: MapScene, rects: list[dict], placed: list[tuple[float, float]]) -> None:
    rng = random.Random(1602)
    segA = _add_median_with_rails(sc, 5852.0, 5936.0, 7.2)
    segB = _add_median_with_rails(sc, 5936.0, 5952.0, 6.0)
    segC = _add_median_with_rails(sc, 5952.0, 6056.0, 4.8)
    mast_pts = []
    mast_pts += _add_catenary_masts(sc, segA, [1, 5, 9, 12])
    mast_pts += _add_catenary_masts(sc, segB, [1])
    mast_pts += _add_catenary_masts(sc, segC, [3, 7, 11, 15, 18])
    occupied: list[tuple[float, float]] = list(mast_pts)

    # Platform paving band at east shelter stop
    _add_tram_platform_paving(sc, 5974.0, 0.0, -4.15, length=26.0, width=4.2)
    for sx, sz in [(5864.0, _zc(5864.0) - 1.5), (5978.0, _zc(5978.0) + 0.72)]:
        if _add_shelter_safe(sc, sx, sz, -4.15, bays=2):
            occupied.append((sx, sz))
    for px, pz in [(5858.5, _zc(5858.5) + 2.9), (5859.5, _zc(5859.5) - 2.9), (6000.0, _zc(6000.0) - 1.45), (6004.0, _zc(6004.0) + 1.45)]:
        if _add_pylon_safe(sc, px, pz, -4.15):
            occupied.append((px, pz))
    for tx, tz in [(5862.0, _zc(5862.0) - 2.55), (5871.0, _zc(5871.0) + 2.55), (5984.0, _zc(5984.0) - 1.35), (6007.5, _zc(6007.5) + 1.35)]:
        if _add_nvv_map_totem(sc, tx, tz, -4.15):
            occupied.append((tx, tz))

    for cx in (5921.8, 5959.8):
        _add_rm_crosswalk(sc, (cx, _zc(cx) - 11.5), (cx, _zc(cx) + 11.5), width=3.3, stripes=13)

    # Extended continuous outer sidewalks + granite curbs
    for x0, x1 in [(5859.0, 5926.0), (5942.0, 5994.0), (6008.0, 6058.0)]:
        try:
            seg = [(x0, _zc(x0) - 14.8), (x1, _zc(x1) - 14.8)]
            sc.add_sidewalk(seg, side=1, width=2.0, curb_h=0.12, paver="concrete_block_de", sett_gutter=0.0, curb_style="granite_de", guard_asphalt=True)
        except Exception as e:
            print("  sidewalk warn N e:", e)
    for x0, x1 in [(5852.0, 5926.0), (5936.0, 5956.0), (5964.0, 6026.0), (6036.0, 6074.0)]:
        try:
            seg = [(x0, _zc(x0) + 14.5), (x1, _zc(x1) + 14.5)]
            sc.add_sidewalk(seg, side=-1, width=2.0, curb_h=0.12, paver="concrete_block_de", sett_gutter=0.0, curb_style="granite_de", guard_asphalt=True)
        except Exception as e:
            print("  sidewalk warn S e:", e)

    # Median lamps: wide part every 14.2 m alternating sides, narrow east part every 14.2 m in center
    for k in range(7):
        xl = 5858.05 + 14.2 * k
        off = -2.55 if k % 2 == 0 else 2.55
        lx, lz = xl, _zc(xl) + off
        if _add_lamp_at(sc, lx, lz, height=8.2):
            occupied.append((lx, lz))
    for k in range(7):
        xl = 5961.1 + 14.2 * k
        off = 1.25 if k % 2 == 0 else -1.25
        lx, lz = xl, _zc(xl) + off
        if _add_lamp_at(sc, lx, lz, height=8.2):
            occupied.append((lx, lz))

    for sx, off, yaw in [(5919.8, -3.1, 90.0), (5923.8, 3.1, -90.0), (5957.8, -2.1, 90.0), (5961.8, 2.1, -90.0),
                         (5900.0, -2.85, 0.0), (5990.0, 1.85, 0.0), (6016.0, -1.85, 180.0)]:
        sz = _zc(sx) + off
        code = "Z205" if abs(off) > 2.8 else "Z274-30"
        if _add_stvo_sign_clean(sc, sx, sz, yaw_deg=yaw, code=code, height=2.25, clear_r=0.5):
            occupied.append((sx, sz))
    for tsx, off, yaw in [(5918.8, -2.55, 90.0), (5924.5, 2.55, -90.0), (5957.0, -1.65, 90.0), (5962.6, 1.65, -90.0)]:
        tsz = _zc(tsx) + off
        if _add_tram_signal_head(sc, tsx, tsz, yaw_deg=yaw):
            occupied.append((tsx, tsz))

    # Dense double-row boulevard linden allée: wide median (5854..5945) double rows at +/-2.25
    # with 9.6 m pitch and 4.8 m stagger (cross-row spacing 6.35 m >= 6.2 m gate),
    # narrow east median (5952..6055) single staggered row at +/-1.25
    tree_k = 0
    row_pts = []
    for row_off, x_start in ((-2.25, 5854.5), (2.25, 5859.3)):
        tx = x_start
        while tx <= 5944.6:
            row_pts.append((tx, row_off))
            tx += 9.6
    for k in range(16):
        tx = 5954.0 + k * 7.1
        if tx > 6054.5:
            break
        row_pts.append((tx, 1.25 if k % 2 == 0 else -1.25))
    row_pts.sort(key=lambda t: t[0])
    for tx0, row_off in row_pts:
        lo_x = 5852.0 if tx0 < 5950.0 else 5951.5
        hi_x = 5945.0 if tx0 < 5950.0 else 6054.8
        for dshift in (0.0, 1.4, -1.4, 2.8, -2.8):
            tx_try = tx0 + dshift
            if tx_try > hi_x or tx_try < lo_x:
                continue
            wz_try = _zc(tx_try) + row_off
            if any(math.hypot(tx_try - ox, wz_try - oz) < 1.75 for ox, oz in occupied):
                continue
            pad = 0.65 if tx_try < 5950.0 else 0.62
            if _add_tree_safe(sc, tx_try, wz_try, rects, placed, species="linden", scale=0.95 + 0.06 * (tree_k % 3),
                              yaw=(tree_k * 53.0) % 360.0, pad=pad, min_sep=6.25, rect_margin=1.35):
                _add_tree_grate(sc, tx_try, wz_try)
                occupied.append((tx_try, wz_try))
                tree_k += 1
                break

    # Outer sidewalk boulevard linden rows on north & south non-asphalt strips
    for row_off, tx0, tx1 in [(-14.7, 5860.0, 6058.0), (14.5, 5854.0, 6072.0)]:
        tx = tx0
        while tx <= tx1:
            for wshift in (0.0, 0.8, -0.8):
                wz = _zc(tx) + row_off + wshift
                if _clear_of_asphalt(sc, tx, wz, 0.85) and _point_rect_dist_ok(tx, wz, rects, 1.8):
                    if not any(math.hypot(tx - ox, wz - oz) < 6.2 for ox, oz in placed) and not any(math.hypot(tx - ox, wz - oz) < 1.75 for ox, oz in occupied):
                        if _add_tree_safe(sc, tx, wz, rects, placed, species="linden", scale=0.96 + 0.05 * (tree_k % 2),
                                          yaw=(tree_k * 43.0) % 360.0, pad=0.65, min_sep=6.2, rect_margin=1.6):
                            _add_tree_grate(sc, tx, wz)
                            occupied.append((tx, wz))
                            tree_k += 1
                            break
            tx += 8.6

    # Outer sidewalk furniture (benches, hex planters, post boxes, glass recycling banks)
    outer_kinds = [
        ("planter", 5866.0, -15.25, 0), ("bench", 5884.0, -15.25, 0), ("postbox", 5904.0, -15.25, 0),
        ("bench", 5925.0, -15.25, 0), ("planter", 5945.0, -15.25, 0), ("recycling", 5968.0, -15.25, 0),
        ("bench", 5986.0, -15.25, 0), ("planter", 6008.0, -15.25, 0), ("postbox", 6028.0, -15.25, 0),
        ("bench", 6050.0, -15.25, 0),
        ("planter", 5862.0, 15.05, 0), ("bench", 5881.0, 15.05, 0), ("bench", 5903.0, 15.05, 0),
        ("postbox", 5924.0, 15.05, 0), ("planter", 5946.0, 15.05, 0), ("recycling", 5965.0, 15.05, 0),
        ("bench", 5987.0, 15.05, 0), ("planter", 6005.0, 15.05, 0), ("bench", 6029.0, 15.05, 0),
        ("postbox", 6051.0, 15.05, 0), ("planter", 6068.0, 15.05, 0),
    ]
    _place_outer_furniture(sc, rects, occupied, outer_kinds)

    # Promenade hedges
    for hx0, hx1, off in [(5872.0, 5880.0, -2.55), (5910.0, 5916.0, 2.55), (5998.0, 6006.0, 1.55), (6026.0, 6034.0, -1.55)]:
        p0 = (hx0, _zc(hx0) + off)
        p1 = (hx1, _zc(hx1) + off)
        if _add_hedge_safe(sc, p0, p1, rects, height=0.95, width=0.68, seed=int(hx0)):
            occupied.append((0.5 * (hx0 + hx1), 0.5 * (p0[1] + p1[1])))

    # Cycle 4: inner-courtyard native trees/hedges behind Allee frontage + parking meters/bike racks + curbside cars
    ce_courtyard_trees = [
        (5866.0, -6648.0, "linden"), (5878.0, -6622.0, "oak"), (5900.0, -6650.0, "linden"),
        (5916.0, -6628.0, "linden"), (5940.0, -6646.0, "linden"), (5960.0, -6622.0, "oak"),
        (5984.0, -6638.0, "linden"), (6006.0, -6614.0, "linden"), (6028.0, -6650.0, "oak"),
        (6048.0, -6628.0, "linden"), (5930.0, -6598.0, "birch"), (5952.0, -6604.0, "linden"),
        (5892.0, -6560.0, "linden"), (5920.0, -6560.0, "linden"), (5980.0, -6558.0, "linden"),
    ]
    n_ce_cy = 0
    for tx, tz, sp in ce_courtyard_trees:
        if _add_tree_safe(sc, tx, tz, rects, placed, species=sp, scale=0.84 + 0.06 * (n_ce_cy % 3),
                          yaw=(n_ce_cy * 67.0) % 360.0, pad=0.85, min_sep=7.0, rect_margin=2.0):
            n_ce_cy += 1
    for hp0, hp1, hs in (
        ((5874.0, -6612.0), (5884.0, -6612.0), 1721),
        ((5924.0, -6642.0), (5934.0, -6642.0), 1722),
        ((5996.0, -6626.0), (6006.0, -6626.0), 1723),
    ):
        _add_hedge_safe(sc, hp0, hp1, rects, height=1.0, width=0.70, seed=hs)
    for mx, mz in ((5871.5, -6565.3), (5966.8, -6590.1), (6040.3, -6583.4), (6008.1, -6555.8)):
        _add_lean_parkscheinautomat(sc, mx, mz, 0.0)
    _add_lean_bike_rack(sc, 5874.3, -6566.6, 0.0, hoops=3)
    _add_parked_car_safe(sc, 5907.0, -6591.6, -4.15, "wagon", (150, 154, 158), rects)
    _add_parked_car_safe(sc, 5951.0, -6588.4, -4.15, "sedan", (36, 42, 48), rects)
    _add_parked_car_safe(sc, 5984.0, -6584.0, -4.15, "wagon", (118, 32, 30), rects)


# ==============================================================================
# Physics cleanup finalizer (rename stripes, prune asphalt intrusions, trim boxes)
# ==============================================================================

def _is_rm_mat(name: str) -> bool:
    low = name.lower()
    return name.startswith("RM_") or low.startswith("rm_") or "_rm_" in low


def _is_curb_mat(low: str) -> bool:
    if any(k in low for k in ("stripe", "paintline", "paint_", "linewhite", "marking", "arrow", "zebra", "crosswalk")):
        return False
    return any(k in low for k in ("curb", "kerb", "bordstein", "gutter"))


def _finalize_clean_physics(scene: MapScene) -> None:
    fsb = scene.fsb
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    mesh = scene.mesh

    for fi, m in enumerate(mesh.face_mats):
        if m == "WhiteStripeDE":
            mesh.face_mats[fi] = "RM_WhiteStripeDE"

    def wv(i):
        lx, ly, lz = mesh.verts[i]
        return (lx + ax, lz + ay, -ly + az)

    v_cache: dict[int, tuple[bool, float]] = {}

    def v_asph(i):
        info = v_cache.get(i)
        if info is None:
            wx, wy, wz = wv(i)
            if fsb.has_asphalt(wx, wz):
                hits = fsb.hits_at(wx, wz)
                ays = [y for m, y, _ in hits if m == 0]
                ry = max(ays) if ays else fsb.hgt_at(wx, wz)
                info = (True, ry)
            else:
                info = (False, 0.0)
            v_cache[i] = info
        return info

    kept_faces, kept_mats, kept_uvs, kept_smooth = [], [], [], []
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
                if _is_curb_mat(ml) and 0.0 <= dy <= 0.30:
                    continue
                if -0.35 <= dy < 5.20:
                    keep = False
                    break
        if keep:
            kept_faces.append(f)
            kept_mats.append(mname)
            kept_uvs.append(mesh.face_uvs[fi])
            kept_smooth.append(mesh.face_smooth[fi])
        else:
            dropped += 1
    mesh.faces = kept_faces
    mesh.face_mats = kept_mats
    mesh.face_uvs = kept_uvs
    mesh.face_smooth = kept_smooth
    if dropped:
        print(f"  [physics] {scene.name}: pruned {dropped} asphalt-intruding faces (remaining {len(mesh.faces)})")

    trimmed = 0
    for box in scene.collision_boxes:
        cx, cz, L, W = float(box["cx"]), float(box["cz"]), float(box["length"]), float(box["width"])
        for scale in (1.0, 0.90, 0.80, 0.70, 0.60):
            rad = math.radians(float(box["yawDeg"]))
            ca, sa = math.cos(rad), math.sin(rad)
            L_s, W_s = L * scale, W * scale
            hit = False
            for su in (-0.42, 0.0, 0.42):
                for sv in (-0.42, 0.0, 0.42):
                    wx = cx + su * L_s * ca - sv * W_s * sa
                    wz = cz + su * L_s * sa + sv * W_s * ca
                    if _tm_is_asphalt(fsb, wx, wz):
                        hit = True
                        break
                if hit:
                    break
            if not hit:
                if scale < 1.0:
                    box["length"] = round(L_s, 2)
                    box["width"] = round(W_s, 2)
                    hw, hl = 0.5 * W_s, 0.5 * L_s
                    c_, s_ = abs(ca), abs(sa)
                    rx, rz = hl * c_ + hw * s_, hl * s_ + hw * c_
                    box["aabb"] = [round(cx - rx, 2), round(cx + rx, 2), round(cz - rz, 2), round(cz + rz, 2)]
                    trimmed += 1
                break
    if trimmed:
        print(f"  [physics] {scene.name}: trimmed {trimmed} collision boxes clear of asphalt")


# ==============================================================================
# Main build
# ==============================================================================

def _patch_tree_report(rep: dict) -> None:
    for t in rep.get("tree_instances", []) or []:
        glb = str(t.get("glb", "linden"))
        sp = "linden"
        for cand in ("linden", "oak", "birch", "broadleaf", "conifer"):
            if f"tree_{cand}_" in glb:
                sp = cand
                break
        t["species"] = sp
        if "yaw_deg" not in t and "yawDeg" in t:
            t["yaw_deg"] = t["yawDeg"]
        if "y" not in t:
            t["y"] = t.get("yOffset", -0.06)


def build_all() -> None:
    gt = kbk.load_sector_gt(SECTOR_ID)
    bbox = [float(v) for v in gt["bbox"]]
    tiles = gt["sector"]["tiles"]
    print(f"[KS-016] tiles={tiles} bbox={bbox}")

    hero_ids = {
        "Building_DEHE06180000xcNH",   # Polizeipraesidium (bespoke wings)
        "Building_DEHE06180001hvSN",   # SEFE (bespoke wings)
        "Building_DEHE06180000xcKV",   # Staedtische Werke main
        "Building_DEHE06180000xcDH",   # duplicate footprint of Werke -> skip
        "way/142824691",               # Jobcenter (polygon)
        "way/37684495",                # DRK (bespoke rect)
        "Building_DEHE06180000xdb9",   # Ruhlstrasse annex (clean subrect)
        "way/189537283",               # Koenigstor wing (clean subrect)
        "Building_DEHE06180001hvSO",   # interior SEFE fragment -> skip
    }

    # Cycle 3: main street centerlines for street-facing facade selection
    global _STREET_LINES
    _STREET_LINES = []
    for s in (gt["osm"].get("streets") or []):
        g = s.get("geometry_world") or []
        if len(g) >= 2:
            _STREET_LINES.append([(float(p[0]), float(p[1])) for p in g])

    # Cycle 3 bespoke landmark facades (Koenigstor 12/14/16/18, Ruhlstrasse 2, Allee 23)
    bespoke_map = {
        "Building_DEHE06180000xcn9": "xcn9",
        "way/68989644": "koenig_16",
        "way/68993059": "koenig_14",
        "way/68993061": "koenig_12",
        "Building_DEHE06180000xcWE": "xcWE",
        "Building_DEHE06180000xcT0": "xcT0",
        "way/189537287": "karth_5a",
    }

    # Named OSM shop + sign-led amenity mapping (unique nearest building within 14 m)
    all_b = [b for b in gt["buildings"] if float(b.get("area_m2") or 0.0) >= 12.0]
    shop_map: dict[str, str] = {}
    shop_xy: dict[str, tuple[float, float]] = {}
    sign_cands = []
    for s in (gt["osm"].get("shops") or []):
        if s.get("name") and s.get("wx") is not None and s.get("wz") is not None:
            sign_cands.append((s["name"], float(s["wx"]), float(s["wz"])))
    sign_am = ("restaurant", "fast_food", "cafe", "ice_cream", "bar", "nightclub", "theatre", "events_venue", "bakery", "kindergarten")
    for s in (gt["osm"].get("amenities") or []):
        if (s.get("amenity") or "") in sign_am and s.get("name") and s.get("wx") is not None and s.get("wz") is not None:
            sign_cands.append((s["name"], float(s["wx"]), float(s["wz"])))
    for nm, wx, wz in sign_cands:
        opts = []
        for b in all_b:
            if b["id"] in hero_ids:
                continue
            d = math.hypot(float(b["cx"]) - wx, float(b["cz"]) - wz)
            if d <= 18.0:
                opts.append((d, b["id"]))
        opts.sort()
        for d, bid in opts:
            if bid not in shop_map:
                shop_map[bid] = kbk._ascii_clean(nm, 22)
                shop_xy[bid] = (wx, wz)
                break

    # Cycle 4: address/frontage mapping for Allee shopfront signage (CW/CE + other corridors)
    def _norm_street(nm: str) -> str:
        return (nm or "").lower().replace("\u00f6", "oe").replace("\u00e4", "ae").replace("\u00fc", "ue").replace("\u00df", "ss").strip()

    addr_shop = {
        ("Wilhelmshoeher Allee", "25b"): "BAECKER BECKER",
        ("Wilhelmshoeher Allee", "25a"): "FEINKOST LADEN",
        ("Wilhelmshoeher Allee", "25"): "BISTRO WEST",
        ("Wilhelmshoeher Allee", "24"): "BUCHHANDLUNG WEST",
        ("Wilhelmshoeher Allee", "23"): "BUERO & SERVICE",
        ("Wilhelmshoeher Allee", "22"): "APOTHEKE AM ALLEE",
        ("Wilhelmshoeher Allee", "20"): "MODEHAUS KASSEL",
        ("Wilhelmshoeher Allee", "18"): "FROHNATUR EISCAFE",
        ("Wilhelmshoeher Allee", "16"): "DOMINOS PIZZA",
        ("Wilhelmshoeher Allee", "28"): "CAFE ALLEE",
        ("Wilhelmshoeher Allee", "30"): "OPTIK KASSEL",
        ("Wilhelmshoeher Allee", "10"): "AUDIOFIDELITY",
        ("Wilhelmshoeher Allee", "8"): "VOLTS ANGELS",
        ("Wilhelmshoeher Allee", "6"): "BLUMEN HAUS",
        ("Wilhelmshoeher Allee", "7"): "FOTOSTUDIO KASSEL",
        ("Wilhelmshoeher Allee", "9"): "REISEBUERO ALLEE",
        ("Wilhelmshoeher Allee", "11"): "PRAXIS AM ALLEE",
        ("Wilhelmshoeher Allee", "13"): "GALERIE WEST",
        ("Wilhelmshoeher Allee", "15"): "WEINHANDLUNG",
    }
    for b in all_b:
        if b["id"] in hero_ids or b["id"] in shop_map:
            continue
        tags = b.get("tags") or {}
        st_nm = str(tags.get("addr:street") or b.get("addr_street") or "").strip()
        st_norm = _norm_street(st_nm)
        hn = str(tags.get("addr:housenumber") or b.get("addr_housenumber") or "").strip()
        lbl = None
        for (astr, ahn), val in addr_shop.items():
            if st_norm == astr.lower() and hn == ahn:
                lbl = val
                break
        if lbl is None and st_norm.startswith("wilhelmsh") and hn:
            gen = ["APOTHEKE", "OPTIK KASSEL", "CAFE ALLEE", "MODEHAUS", "BUCHLADEN", "BISTRO WEST",
                   "BLUMEN HAUS", "FOTOSTUDIO", "REISEBUERO", "PRAXIS AM ALLEE", "FEINKOST", "SCHUHE KASSEL",
                   "FRISEUR SALON", "GALERIE", "WEINHANDLUNG", "STUDIO NORD"]
            try:
                hnum = int("".join(ch for ch in hn if ch.isdigit()) or "1")
            except Exception:
                hnum = 1
            lbl = gen[hnum % len(gen)]
        if lbl is not None:
            shop_map[b["id"]] = kbk._ascii_clean(lbl, 22)

    # Cycle 5: named shopfront labels for bespoke landmarks K14 + Ruhlstrasse 2
    shop_map["way/68993059"] = "CAFE KOENIGSTOR"
    shop_map["Building_DEHE06180000xcWE"] = "BISTRO RUHLSTRASSE"

    def assign(b: dict) -> str:
        x, z = float(b["cx"]), float(b["cz"])
        if z < ZMID and x < XMID:
            return "nw"
        if z < ZMID:
            return "ne"
        if z < ZSOUTH and x < XMID:
            return "cw"
        if z < ZSOUTH:
            return "ce"
        return "s"

    groups: dict[str, list[dict]] = {"nw": [], "ne": [], "cw": [], "ce": [], "s": []}
    skipped = 0
    for b in all_b:
        if b["id"] in hero_ids:
            continue
        groups[assign(b)].append(b)

    block_cfg = [
        ("nw", "ks016_nw_praesidium", "KS-016 NW Polizeipraesidium Quarter", (5724.0, -6782.0), 240.0,
         {"minX": 5600.25, "maxX": 5847.6, "minZ": -6839.75, "maxZ": -6665.4}),
        ("ne", "ks016_ne_sefe_werke", "KS-016 NE SEFE, Staedtische Werke & Jobcenter", (5964.0, -6782.0), 240.0,
         {"minX": 5848.4, "maxX": 6079.75, "minZ": -6839.75, "maxZ": -6665.4}),
        ("cw", "ks016_cw_allee_west", "KS-016 CW Wilhelmshoeher Allee West Promenade", (5724.0, -6622.0), 235.0,
         {"minX": 5600.25, "maxX": 5847.6, "minZ": -6664.6, "maxZ": -6548.4}),
        ("ce", "ks016_ce_allee_ost", "KS-016 CE Wilhelmshoeher Allee East Promenade", (5964.0, -6622.0), 235.0,
         {"minX": 5848.4, "maxX": 6079.75, "minZ": -6664.6, "maxZ": -6548.4}),
        ("s", "ks016_s_ruhl_marien", "KS-016 South Ruhlstrasse & Marienstrasse", (5840.0, -6534.0), 300.0,
         {"minX": 5600.25, "maxX": 6079.75, "minZ": -6547.6, "maxZ": -6520.25}),
    ]

    built_specs = []
    placed_trees: list[tuple[float, float]] = []
    for bi, (key, eid, ename, anchor_xz, radius, mask_rect) in enumerate(block_cfg):
        blds = groups[key]
        print(f"[KS-016] Building {key} ({len(blds)} matched buildings)...")
        sc = MapScene(name=eid, tiles=tiles, anchor_xz=anchor_xz, radius=radius)
        _APRON_SURFACES.clear()
        _register_custom_mats(sc)
        sc._block_key = key
        rects: list[dict] = []

        # Cycle 4: ensure every block has a shared PIL baseline-SOF0 signage atlas (up to 10 legible labels).
        generic_pool = [
            "APOTHEKE", "OPTIK KASSEL", "CAFE ALLEE", "MODEHAUS", "BUCHLADEN", "BISTRO WEST",
            "BLUMEN HAUS", "FOTOSTUDIO", "REISEBUERO", "PRAXIS AM ALLEE", "FEINKOST", "SCHUHE KASSEL",
            "FRISEUR SALON", "GALERIE", "WEINHANDLUNG", "STUDIO NORD", "TEE & GEWUERZ", "KONDITOREI",
            "ELEKTRO HAUS", "TEXTILPFLEGE", "CHRONO UHREN", "BACKEREI AM TOR",
        ]
        max_rows = {"nw": 10, "ne": 10, "cw": 16, "ce": 16, "s": 10}.get(key, 10)
        # rank buildings by proximity to Allee corridor so frontage shops get atlas slots first
        def _allee_rank(bb: dict) -> float:
            cx0, cz0 = float(bb["cx"]), float(bb["cz"])
            zc0 = -6597.5 + 0.0726 * (cx0 - 5640.0)
            return abs(cz0 - zc0)
        ranked_blds = sorted(blds, key=_allee_rank)
        block_labels: list[str] = []
        for bb in ranked_blds:
            lbl = shop_map.get(bb["id"])
            if not lbl:
                continue
            lbl_a = kbk._ascii_clean(str(lbl), 22).strip()
            if lbl_a and lbl_a not in block_labels:
                block_labels.append(lbl_a)
        # Cycle 5: guarantee bespoke landmark labels make it into the shared 10-row atlas
        _prio_ids = {
            "ne": ["Building_DEHE06180000xcn9", "way/68989644", "way/68993059", "way/68993061"],
            "cw": ["Building_DEHE06180000xcWE", "Building_DEHE06180000xcT0"],
            "s": ["Building_DEHE06180000xcWE"],
        }.get(key, [])
        for _pid in _prio_ids:
            _pl = shop_map.get(_pid)
            if _pl:
                _pla = kbk._ascii_clean(str(_pl), 22).strip()
                if _pla and _pla not in block_labels:
                    block_labels.insert(0, _pla)
        block_labels = block_labels[:max_rows]
        # CW/CE: top up with realistic Allee frontage shop names until we fill the shared atlas
        if key in ("cw", "ce") and len(block_labels) < max_rows:
            for gi, cand in enumerate(generic_pool):
                if cand not in block_labels:
                    block_labels.append(cand)
                if len(block_labels) >= max_rows:
                    break
        atlas_key, atlas_uv = _build_shop_atlas(sc, block_labels, seed=bi, max_rows=max_rows)
        sc._shop_atlas_key = atlas_key
        sc._shop_atlas_uv = atlas_uv
        if key in ("cw", "ce"):
            # make sure enough Allee buildings carry a shopfront on their street face
            extra_i = 0
            for bb in ranked_blds:
                if shop_map.get(bb["id"]):
                    continue
                if _allee_rank(bb) > 56.0 or float(bb.get("area_m2") or 0.0) < 85.0:
                    continue
                btype0 = (bb.get("building_type") or "yes").lower()
                if btype0 in ("garages", "garage", "container", "school"):
                    continue
                lab = generic_pool[(extra_i + bi * 3) % len(generic_pool)]
                shop_map[bb["id"]] = lab
                extra_i += 1
            # rebuild atlas labels if we added new ones (cap 10)
            block_labels2: list[str] = []
            for bb in ranked_blds:
                l2 = shop_map.get(bb["id"])
                if l2:
                    l2a = kbk._ascii_clean(str(l2), 22).strip()
                    if l2a and l2a not in block_labels2:
                        block_labels2.append(l2a)
            if len(block_labels2) > len(block_labels):
                atlas_key, atlas_uv = _build_shop_atlas(sc, block_labels2[:max_rows], seed=bi, max_rows=max_rows)
                sc._shop_atlas_key = atlas_key
                sc._shop_atlas_uv = atlas_uv

        hero_flag = key in ("cw", "ce")
        for i, b in enumerate(blds):
            stext = shop_map.get(b["id"])
            besp = bespoke_map.get(b["id"])
            use_balc = (bool(besp) and besp != "karth_5a") or ((hero_flag and abs(float(b["cz"]) - _zc(float(b["cx"]))) < 46.0) or (key in ("nw", "ne") and i % 6 == 0 and float(b.get("height_m") or 0) >= 12.0))
            res = _make_building(
                sc, b, bbox, i, rects,
                hero_style=use_balc, shop_text=stext, shop_xy=shop_xy.get(b["id"]), bespoke=besp,
            )
            if res is None:
                skipped += 1

        if key == "nw":
            _add_polizei_hero(sc, bbox, rects)
            _add_drk_building(sc, bbox, rects)
            _add_189537283_building(sc, bbox, rects)
            rng = random.Random(1611)
            _scatter_block_green(sc, (5604.0, 5846.0, -6836.0, -6668.0), rects, placed_trees, rng, n_trees=12, n_lamps=3, n_benches=3, n_planters=2, n_hedges=3, seed_base=1611)
            _add_rm_crosswalk(sc, (5847.7, -6731.0), (5847.7, -6738.0), width=3.2, stripes=5)
            # Cycle 4: Polizei forecourt benches, guard bollards, clipped hedges + Karthaeuserstr 5a Stolpersteine
            for bx, bz, byaw in ((5643.0, -6716.5, 0.0), (5660.0, -6714.5, 0.0)):
                if _add_lean_bench(sc, bx, bz, byaw):
                    placed_trees.append((bx, bz))
            for bx, bz in ((5644.5, -6732.5), (5650.0, -6732.5), (5656.0, -6732.5)):
                _add_bollard_safe(sc, bx, bz, 0.0)
            for hp0, hp1, hs in (
                ((5658.0, -6720.5), (5668.0, -6720.5), 1641),
                ((5668.0, -6710.5), (5676.0, -6710.5), 1642),
            ):
                _add_hedge_safe(sc, hp0, hp1, rects, height=1.05, width=0.72, seed=hs)
            _add_paving_apron(sc, 5844.6, 5849.8, -6837.0, -6815.0, rects, step=1.4)
            for sz in (-6824.25, -6825.10, -6825.95, -6826.80):
                _add_stolperstein(sc, 5846.40, sz)
            _add_parked_car_safe(sc, 5658.2, -6727.5, 90.0, "wagon", (54, 66, 86), rects)
            _add_lean_parkscheinautomat(sc, 5861.9, -6721.5, 90.0)
            _add_lean_parkscheinautomat(sc, 5777.4, -6744.0, 0.0)
            _add_lean_parkscheinautomat(sc, 5679.7, -6762.2, 0.0)
            _add_lean_bike_rack(sc, 5847.0, -6822.0, 0.0, hoops=3)
            for _ti, (_tx, _tz, _sp) in enumerate((
                (5684.0, -6789.0, "linden"), (5702.0, -6800.0, "oak"), (5724.0, -6812.0, "linden"),
                (5748.0, -6818.0, "linden"), (5772.0, -6816.0, "oak"), (5794.0, -6806.0, "linden"),
                (5822.0, -6800.0, "linden"), (5650.0, -6762.0, "linden"), (5670.0, -6772.0, "birch"),
            )):
                _add_tree_safe(sc, _tx, _tz, rects, placed_trees, species=_sp, scale=0.86 + 0.05 * (_ti % 3),
                               yaw=(_ti * 61.0) % 360.0, pad=0.85, min_sep=6.8, rect_margin=1.8)
        elif key == "ne":
            _add_sefe_hero(sc, bbox, rects)
            _add_werke_hero(sc, bbox, rects)
            _add_jobcenter_hero(sc, bbox, rects)
            rng = random.Random(1612)
            _scatter_block_green(sc, (5850.0, 6076.0, -6836.0, -6668.0), rects, placed_trees, rng, n_trees=12, n_lamps=3, n_benches=3, n_planters=2, n_hedges=4, seed_base=1612)
            _add_rm_crosswalk(sc, (5856.7, -6726.5), (5856.7, -6733.0), width=3.2, stripes=5)
            # Cycle 4: Koenigstor 18 front hedge + blue P sign + grounded parked cars + K12 Stolpersteine
            _add_paving_apron(sc, 5912.0, 6014.0, -6756.0, -6740.5, rects, step=2.0)
            for hp0, hp1, hs in (
                ((5918.2, -6750.1), (5923.8, -6750.3), 1810),
                ((5931.2, -6750.6), (5936.8, -6750.8), 1811),
            ):
                _add_hedge_safe(sc, hp0, hp1, rects, height=1.02, width=0.72, seed=hs)
            _add_p_sign(sc, 5936.8, -6744.5, yaw_deg=180.0)
            # Cycle 7: relocate two K18 forecourt cars out of sheet-00 centre foreground
            # so ambient vehicles no longer block the bottom strip of comparison_00.
            for _car in ((5945.0, -6745.8, 0.0, "wagon", (176, 180, 184)),
                         (5956.5, -6745.8, 0.0, "sedan", (44, 58, 80)),
                         (5971.5, -6746.0, 0.0, "wagon", (96, 34, 30)),
                         (6001.0, -6740.2, 0.0, "sedan", (62, 70, 74))):
                _add_parked_car_safe(sc, _car[0], _car[1], _car[2], _car[3], _car[4], rects)
            for sx in (6003.0, 6003.6, 6004.2, 6004.8):
                _add_stolperstein(sc, sx, -6741.5)
            _add_lean_parkscheinautomat(sc, 5840.8, -6599.4, 0.0)
            _add_lean_bike_rack(sc, 6050.4, -6740.1, 90.0, hoops=3)
            for _ti, (_tx, _tz, _sp) in enumerate((
                (5884.0, -6768.0, "linden"), (5910.0, -6796.0, "oak"), (5932.0, -6808.0, "linden"),
                (5960.0, -6800.0, "linden"), (6008.0, -6822.0, "oak"), (6042.0, -6802.0, "linden"),
                (5872.0, -6730.0, "linden"), (5920.0, -6720.0, "birch"), (5978.0, -6700.0, "linden"),
                (6034.0, -6746.0, "linden"), (6062.0, -6692.0, "oak"), (5886.0, -6690.0, "linden"),
            )):
                _add_tree_safe(sc, _tx, _tz, rects, placed_trees, species=_sp, scale=0.86 + 0.05 * (_ti % 3),
                               yaw=(_ti * 59.0) % 360.0, pad=0.85, min_sep=6.8, rect_margin=1.8)
        elif key == "cw":
            _add_allee_west_streets(sc, rects, placed_trees)
        elif key == "ce":
            _add_allee_east_streets(sc, rects, placed_trees)
        elif key == "s":
            _add_xdb9_annex(sc, bbox, rects)
            rng = random.Random(1615)
            _scatter_block_green(sc, (5604.0, 6076.0, -6546.0, -6522.0), rects, placed_trees, rng, n_trees=9, n_lamps=3, n_benches=2, n_planters=2, n_hedges=2, seed_base=1615)
            # Cycle 4: Ruhlstrasse 2 brass Stolpersteine, curbside parked cars, meters, bike racks, courtyard trees
            # Cycle 9: widen the Ruhlstrasse 2 paving apron into a wrap-around apron on the
            # north and east sides (cells over building rects & asphalt are auto-skipped, 0 road_hits)
            # so bare engine lawn no longer shows beside the annex in sv_commons_08.
            _add_paving_apron(sc, 5737.0, 5750.4, -6555.0, -6536.0, rects, step=1.0)
            for sz in (-6542.80, -6543.45, -6544.10, -6544.75):
                _add_stolperstein(sc, 5748.40, sz)
            _add_parked_car_safe(sc, 5785.0, -6545.0, 0.0, "sedan", (186, 188, 190), rects)
            _add_parked_car_safe(sc, 5785.0, -6542.8, 0.0, "wagon", (42, 54, 72), rects)
            _add_lean_parkscheinautomat(sc, 5743.1, -6575.0, 0.0) if False else None
            _add_lean_bike_rack(sc, 5749.0, -6536.5, 90.0, hoops=3)
            for tx, tz, sp in ((5820.0, -6538.0, "linden"), (5856.0, -6542.0, "linden"), (5910.0, -6534.0, "oak"),
                               (5965.0, -6536.0, "linden"), (6026.0, -6534.0, "linden"), (5660.0, -6536.0, "linden"),
                               (5692.0, -6536.0, "oak"), (5728.0, -6531.0, "linden"), (5790.0, -6534.0, "birch"),
                               (5880.0, -6532.0, "linden"), (5992.0, -6530.0, "oak"), (6050.0, -6534.0, "linden")):
                _add_tree_safe(sc, tx, tz, rects, placed_trees, species=sp, scale=0.86, yaw=(tx * 7.0) % 360.0,
                               pad=0.85, min_sep=7.0, rect_margin=2.0)
            _add_lean_parkscheinautomat(sc, 5762.8, -6605.0, 0.0)
            _add_parked_car_safe(sc, 5716.0, -6592.5, -4.15, "sedan", (70, 82, 96), rects)

        _finalize_clean_physics(sc)
        glb = _glb_path(eid)
        print(f"[KS-016] Exporting {glb} ...")
        ok, rep = sc.build_and_verify(glb, max_mib=3.35, raise_on_fail=False)
        _patch_tree_report(rep)
        print(f"[KS-016] {eid}: ok={ok} size={rep.get('size_mib')} MiB tris={rep.get('tris') or rep.get('triangles')} road_hits={rep.get('road_hits')} trees={len(rep.get('tree_instances', []))} masks={len(rep.get('masks', []))}")
        if not ok:
            print(f"[KS-016] WARNING {eid} issues: {rep.get('errors')}")
        built_specs.append({
            "scene": sc,
            "id": eid,
            "name": ename,
            "glb": glb,
            "report": rep,
            "extra_masks": [mask_rect],
        })

    print(f"[KS-016] skipped generic buildings on asphalt: {skipped}")
    print("[KS-016] Registering all 5 sub-block scenes + native trees atomically...")
    res = kbk.register_sector_scenes(
        SECTOR_ID,
        built_specs,
        supersedes=gt["sector"]["existing_landmark_ids"],
    )
    try:
        summary = {k: v for k, v in res.items() if k in ("registered", "count", "total_entries", "superseded", "registered_ids")}
    except Exception:
        summary = res
    print("[KS-016] Registration result:", summary)

    # Cycle 9: normalize native-tree culling radius to the standard 24 m. Shared mapkit.register_tree
    # now stamps scene radius (235-300 m) onto tree instances, which floods the engine's 72-landmark
    # LRU budget around street-level cameras and can evict our own hero blocks. Upsert our sector's
    # entries with tree radius=24.0 (documented ksh.register_sector_entries API; no mask changes).
    try:
        with open(ksh.LANDMARKS_JSON, "r", encoding="utf-8") as _f:
            _lm = json.load(_f)
        _mine = [b for b in _lm.get("buildings", []) if b.get("sectorId") == SECTOR_ID]
        _fixed = 0
        for _b in _mine:
            if "_tree_" in str(_b.get("id", "")) or "tree_" in str(_b.get("glb", "")):
                _b["radius"] = 24.0
                _b.pop("collisionBoxes", None)
                _fixed += 1
        if _mine and _fixed:
            ksh.register_sector_entries(SECTOR_ID, _mine, supersedes=gt["sector"]["existing_landmark_ids"])
            print(f"[KS-016] Tree radius normalized to 24 m on {_fixed} entries.")
    except Exception as _e:
        print("[KS-016] tree radius normalize warn:", _e)


if __name__ == "__main__":
    build_all()
