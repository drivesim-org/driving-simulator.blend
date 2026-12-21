#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-015 -- Friedrich-Ebert-Strasse / Vorderer Westen & Goethestern (Tier 1 Hero) Cycle 1 Builder.

Builds 5 strictly disjoint sub-block GLBs (<= 3.45 MiB each):
  1. ks015_nw_goethe_west        -- NW: Goethestraße west, Fraunhofer IEE, Logenhaus,
                                    Ev.-Freik. Gemeinde church, Café Fuchs, tram rails/masts.
  2. ks015_n_goethestern         -- N-mid: Goethestern star plaza medallion + monolith,
                                    Friedrich-Ebert boulevard tram corridor, Café Lange pavilion
                                    & terrace, Westendturm, NVV Annastraße stop.
  3. ks015_east_penny_gewerkschaft -- E strip: ver.di Gewerkschaftshaus / DB office, PENNY /
                                    Amplifon retail block, school, east F-E tram corridor.
  4. ks015_sw_parkstrasse        -- SW: Parkstraße / Querallee Gründerzeit quarter.
  5. ks015_s_koelnische_school   -- S-mid: school complex, Kölnische Straße blocks.

Strictly ASCII / English (0 Cyrillic, 0 forbidden tokens, 0 baked trees).
"""
from __future__ import annotations

import hashlib
import math
import os
import random
import sys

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
from mapkit import props as mk_props
from mapkit.architecture import _face_pt
from mapkit.props import STVO_ATLAS_UV as _STVO_ATLAS_UV
from mapkit.terrain_math import is_asphalt as _tm_is_asphalt, smooth_road_edge_y, footprint_min_ground_y
import kassel_sector_helpers as ksh
import kassel_builder_kit as kbk

SECTOR_ID = "KS-015"
SDIR = ksh.sector_dir(SECTOR_ID)
ASSETS_DIR = ksh.ASSETS_DIR
_TEX_OPT_READY = False
_TEX_OPT_DIR = os.path.join(SDIR, "build", "tex_cache_opt")


def _prepare_opt_tex_cache() -> str:
    """Create KS-015-local optimized texture cache (256px Poly Haven, downscaled procedural/alpha PNGs).

    Greatly reduces embedded GLB image bytes (~0.8-0.9 MiB freed per block) so Cycle 3 can afford
    richly detailed facades, bespoke Parkstrasse 43, and streetscape props inside 3.45 MiB."""
    global _TEX_OPT_READY
    from PIL import Image as _PILImage
    try:
        import mapkit.core as _mk_core
        import mapkit.furniture_de as _mk_furn
    except Exception as _e:
        print("tex cache import warn:", _e)
        return ""
    base_cache = os.path.join(
        "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300/mapkit", "_tex_cache"
    )
    if not _TEX_OPT_READY:
        os.makedirs(_TEX_OPT_DIR, exist_ok=True)
        opt_alpha_max = {
            "mk_stvo_signs_atlas.png": 512,
            "mk_botanical_privet_leaf_mask.png": 256,
            "furnde_v2_planter_shrub_card.png": 256,
            "furnde_v2_glass_manifest.png": 256,
        }
        max_op = 176
        for fn in sorted(os.listdir(base_cache)) if os.path.isdir(base_cache) else []:
            src_p = os.path.join(base_cache, fn)
            dst_p = os.path.join(_TEX_OPT_DIR, fn)
            if fn in opt_alpha_max:
                if os.path.exists(src_p):
                    try:
                        im = _PILImage.open(src_p).convert("RGBA")
                        m = opt_alpha_max[fn]
                        if max(im.size) > m:
                            sc_f = m / float(max(im.size))
                            im = im.resize((max(1, int(round(im.width * sc_f))), max(1, int(round(im.height * sc_f)))), _PILImage.Resampling.NEAREST)
                        im.save(dst_p, format="PNG", optimize=True)
                    except Exception as _e:
                        print("[warn] opt alpha:", fn, _e)
            elif fn.lower().endswith((".jpg", ".jpeg")):
                if os.path.exists(src_p):
                    try:
                        im = _PILImage.open(src_p)
                        cap = 256 if "ShopSign" in fn else max_op
                        if max(im.size) > cap:
                            sc_f = cap / float(max(im.size))
                            im = im.resize((max(1, int(round(im.width * sc_f))), max(1, int(round(im.height * sc_f)))), _PILImage.Resampling.LANCZOS)
                        im.convert("RGB").save(dst_p, format="JPEG", quality=84, optimize=True, progressive=False)
                    except Exception as _e:
                        print("[warn] opt jpg:", fn, _e)
            else:
                if not os.path.exists(dst_p):
                    try:
                        os.symlink(src_p, dst_p)
                    except Exception:
                        pass
        _TEX_OPT_READY = True
    # Redirect mapkit module-level cache roots so MaterialBank / furniture_de use optimized cache
    if getattr(_mk_core, "TEX_CACHE_DIR", None) != _TEX_OPT_DIR:
        _mk_core.TEX_CACHE_DIR = _TEX_OPT_DIR
    if getattr(_mk_furn, "TEX_CACHE_DIR", None) != _TEX_OPT_DIR:
        _mk_furn.TEX_CACHE_DIR = _TEX_OPT_DIR
    return _TEX_OPT_DIR


def _glb_path(eid: str) -> str:
    return os.path.join(ASSETS_DIR, "landmarks", f"{eid}.glb")


def _zc(x: float) -> float:
    """Approximate Friedrich-Ebert-Strasse centerline z from x."""
    return -7010.0 + 0.145 * (float(x) - 5320.0)


def _reg_solid(sc: MapScene, name: str, rgb, roughness: float = 0.80, metallic: float = 0.0, spec: float = 0.25) -> None:
    try:
        sc.mat_bank.register_solid_mat(name, rgb, roughness=roughness, metallic=metallic, spec=spec)
    except Exception:
        pass


def _register_custom_mats(sc: MapScene) -> None:
    _reg_solid(sc, "SandstoneTrimDE", (0.60, 0.49, 0.35), 0.82, 0.0, 0.20)
    _reg_solid(sc, "CreamStuccoDE", (0.86, 0.80, 0.67), 0.86, 0.0, 0.16)
    _reg_solid(sc, "WhiteTrimStuccoDE", (0.92, 0.90, 0.84), 0.84, 0.0, 0.18)
    _reg_solid(sc, "OchreStuccoDE", (0.78, 0.62, 0.41), 0.86, 0.0, 0.16)
    _reg_solid(sc, "SlateDarkRoofDE", (0.13, 0.15, 0.18), 0.66, 0.10, 0.26)
    _reg_solid(sc, "WroughtIronDE", (0.045, 0.048, 0.055), 0.52, 0.55, 0.32)
    _reg_solid(sc, "AnodizedMullionDE", (0.24, 0.27, 0.31), 0.36, 0.62, 0.40)
    _reg_solid(sc, "TimberDarkDE", (0.14, 0.085, 0.045), 0.78, 0.0, 0.22)
    _reg_solid(sc, "WireDarkDE", (0.08, 0.08, 0.09), 0.55, 0.60, 0.30)
    _reg_solid(sc, "AwningRedDE", (0.55, 0.10, 0.10), 0.82, 0.0, 0.16)
    _reg_solid(sc, "AwningGreenDE", (0.08, 0.28, 0.14), 0.82, 0.0, 0.16)
    _reg_solid(sc, "AwningBlueDE", (0.08, 0.18, 0.38), 0.82, 0.0, 0.16)
    _reg_solid(sc, "AwningCreamDE", (0.72, 0.64, 0.46), 0.84, 0.0, 0.15)
    _reg_solid(sc, "CanvasCreamDE", (0.76, 0.70, 0.56), 0.88, 0.0, 0.15)
    _reg_solid(sc, "SlateMansardDE", (0.12, 0.14, 0.17), 0.62, 0.15, 0.30)
    _reg_solid(sc, "VerdigrisCopperDE", (0.16, 0.40, 0.33), 0.52, 0.18, 0.32)
    _reg_solid(sc, "GoldFinialDE", (0.85, 0.66, 0.18), 0.28, 0.85, 0.55)
    _reg_solid(sc, "CompassBrassDE", (0.76, 0.60, 0.24), 0.34, 0.80, 0.50)
    # Cycle 6: brighter freshly-engraved brass face plate for Stolperstein memorial cobbles
    _reg_solid(sc, "EngravedBrassDE", (0.97, 0.83, 0.38), 0.24, 0.72, 0.55)
    _reg_solid(sc, "DarkGraniteDE", (0.14, 0.14, 0.15), 0.70, 0.05, 0.28)
    _reg_solid(sc, "DarkBasaltPavingDE", (0.085, 0.090, 0.105), 0.74, 0.04, 0.26)
    _reg_solid(sc, "PaleGranitePavingDE", (0.66, 0.64, 0.59), 0.78, 0.02, 0.22)
    _reg_solid(sc, "RM_ZebraStripeDE", (0.88, 0.88, 0.86), 0.72, 0.0, 0.18)
    _reg_solid(sc, "RM_TramRailSteelDE", (0.20, 0.21, 0.23), 0.34, 0.80, 0.50)
    _reg_solid(sc, "RM_WhiteStripeDE", (0.88, 0.88, 0.86), 0.72, 0.0, 0.18)
    _reg_solid(sc, "FS_DRIVABLE_TramCobbleBed", (0.30, 0.29, 0.28), 0.82, 0.0, 0.20)
    _reg_solid(sc, "KvgBlueDE", (0.05, 0.20, 0.45), 0.60, 0.1, 0.28)
    _reg_solid(sc, "KvgYellowDE", (0.92, 0.74, 0.08), 0.62, 0.05, 0.26)
    _reg_solid(sc, "PennyRedDE", (0.78, 0.07, 0.10), 0.66, 0.0, 0.24)
    _reg_solid(sc, "PennyYellowDE", (0.98, 0.78, 0.06), 0.66, 0.0, 0.24)
    _reg_solid(sc, "SolarPanelDE", (0.05, 0.09, 0.16), 0.28, 0.35, 0.42)
    _reg_solid(sc, "RoofDarkMembraneDE", (0.16, 0.17, 0.18), 0.84, 0.0, 0.16)
    _reg_solid(sc, "TactileYellowDE", (0.86, 0.70, 0.10), 0.78, 0.0, 0.18)
    _reg_solid(sc, "RM_CycleRedBandDE", (0.56, 0.14, 0.11), 0.74, 0.0, 0.20)
    _reg_solid(sc, "WarmLitWindowDE", (0.95, 0.82, 0.56), 0.28, 0.10, 0.42)
    _reg_solid(sc, "PavingCreamDE", (0.72, 0.68, 0.60), 0.82, 0.0, 0.18)
    # Cycle 5: bright shadow-side Vorderer Westen stucco & crisp white sash contrast + pitch-black basalt star pavement
    _reg_solid(sc, "BrightCreamStuccoDE", (0.95, 0.91, 0.82), 0.86, 0.0, 0.16)
    _reg_solid(sc, "WarmIvoryStuccoDE", (0.92, 0.85, 0.70), 0.86, 0.0, 0.16)
    _reg_solid(sc, "BrightSashDE", (0.98, 0.98, 0.96), 0.40, 0.02, 0.35)
    _reg_solid(sc, "BlackBasaltDE", (0.030, 0.032, 0.042), 0.70, 0.05, 0.30)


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


def _rdp_pts(pts, eps):
    if len(pts) <= 2:
        return list(pts)

    def dseg(p, a, b):
        dx, dz = b[0] - a[0], b[1] - a[1]
        l2 = dx * dx + dz * dz
        if l2 < 1e-12:
            return math.hypot(p[0] - a[0], p[1] - a[1])
        t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / l2))
        return math.hypot(p[0] - (a[0] + t * dx), p[1] - (a[1] + t * dz))

    dm, idx = 0.0, 0
    for i in range(1, len(pts) - 1):
        d = dseg(pts[i], pts[0], pts[-1])
        if d > dm:
            dm, idx = d, i
    if dm > eps:
        return _rdp_pts(pts[:idx + 1], eps)[:-1] + _rdp_pts(pts[idx:], eps)
    return [pts[0], pts[-1]]


def _clean_closed(poly, eps: float = 1.0, min_area: float = 18.0):
    pts = []
    for p in poly:
        q = (float(p[0]), float(p[1]))
        if not pts or math.hypot(q[0] - pts[-1][0], q[1] - pts[-1][1]) > 0.45:
            pts.append(q)
    if len(pts) > 2 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 0.45:
        pts.pop()
    if len(pts) < 3:
        return None
    half = len(pts) // 2
    a = _rdp_pts(pts[:half + 1], eps)
    b = _rdp_pts(pts[half:] + [pts[0]], eps)
    ring = a[:-1] + b[:-1]
    if len(ring) < 3:
        return None
    ar = 0.0
    for i in range(len(ring)):
        x0, z0 = ring[i]
        x1, z1 = ring[(i + 1) % len(ring)]
        ar += x0 * z1 - x1 * z0
    if abs(ar) * 0.5 < min_area:
        return None
    return ring


def _ring_boundary_clear(sc: MapScene, ring, pad: float = 0.30, step: float = 0.75) -> bool:
    n = len(ring)
    cx = sum(p[0] for p in ring) / n
    cz = sum(p[1] for p in ring) / n
    for i in range(n):
        a = ring[i]
        b = ring[(i + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L, dx / L
        m = max(1, int(math.ceil(L / step)))
        for k in range(m + 1):
            t = k / float(m)
            px = a[0] + dx * t
            pz = a[1] + dz * t
            if sc.is_asphalt(px, pz):
                return False
            if pad > 0.0:
                mx = 0.5 * (a[0] + b[0])
                mz = 0.5 * (a[1] + b[1])
                vx, vz = mx - cx, mz - cz
                vl = math.hypot(vx, vz) or 1.0
                for d in (0.20, 0.50, pad):
                    if sc.is_asphalt(px + vx / vl * d, pz + vz / vl * d):
                        return False
    return True


def _fit_footprint(sc: MapScene, bld: dict, bbox: list[float], prefer_poly: bool = False):
    """Return (corners_xz, is_polygon) cleared of live GM_ASPHALT, or (None, False)."""
    if prefer_poly:
        for eps in (1.1, 0.85, 1.4):
            ring = _clean_closed(bld["polygon_world"], eps=eps, min_area=18.0)
            if ring and _ring_boundary_clear(sc, ring, pad=0.30):
                return ring, True
    raw, _met = kbk.oriented_rect_from_poly(bld["polygon_world"])
    corners = _shrink_corners_clear(sc, raw, bbox)
    if not prefer_poly:
        # Cycle 4: for non-rectangular 4-corner footprints (parallelogram townhouses along Parkstrasse),
        # use the exact cleaned footprint polygon as a 4-corner building (full footprint, gable roof,
        # recessed windows) instead of shrinking the oriented rect away from its own asphalt-free corners.
        if corners is None or _rect_clear_of_asphalt(sc, raw, 0.45) is False:
            for eps in (0.95, 0.7, 1.15, 0.55, 0.4):
                ring = _clean_closed(bld["polygon_world"], eps=eps, min_area=20.0)
                if not ring or len(ring) != 4:
                    continue
                ar = 0.0
                for i in range(4):
                    x0, z0 = ring[i]; x1, z1 = ring[(i + 1) % 4]
                    ar += x0 * z1 - x1 * z0
                if abs(ar) * 0.5 < 22.0:
                    continue
                if not all(bbox[0] + 0.3 <= p[0] <= bbox[1] - 0.3 and bbox[2] + 0.3 <= p[1] <= bbox[3] - 0.3 for p in ring):
                    continue
                if _ring_boundary_clear(sc, ring, pad=0.25):
                    return ring, False
    if corners is not None:
        return corners, False
    if not prefer_poly:
        cx = sum(float(p[0]) for p in bld["polygon_world"]) / len(bld["polygon_world"])
        cz = sum(float(p[1]) for p in bld["polygon_world"]) / len(bld["polygon_world"])
        for eps in (0.9, 0.7, 1.2, 1.6):
            ring = _clean_closed(bld["polygon_world"], eps=eps, min_area=14.0)
            if not ring:
                continue
            for s in (1.0, 0.92, 0.85, 0.75, 0.65, 0.55):
                cand = [
                    (
                        max(bbox[0] + 0.5, min(bbox[1] - 0.5, cx + (p[0] - cx) * s)),
                        max(bbox[2] + 0.5, min(bbox[3] - 0.5, cz + (p[1] - cz) * s)),
                    )
                    for p in ring
                ]
                ar = 0.0
                for i in range(len(cand)):
                    x0, z0 = cand[i]
                    x1, z1 = cand[(i + 1) % len(cand)]
                    ar += x0 * z1 - x1 * z0
                if abs(ar) * 0.5 < 10.0:
                    continue
                if _ring_boundary_clear(sc, cand, pad=0.25):
                    return cand, True
    return None, False


def _recover_footprint(sc: MapScene, bld: dict, bbox: list[float]):
    """Auto-recovery for footprints partially over GM_ASPHALT: shrink and slide the oriented rect to a clear wing."""
    try:
        raw, _met = kbk.oriented_rect_from_poly(bld["polygon_world"])
    except Exception:
        return None
    cx = sum(p[0] for p in raw) / 4.0
    cz = sum(p[1] for p in raw) / 4.0
    if _rect_clear_of_asphalt(sc, raw, 0.25) and kbk._poly_area_xz(raw) >= 9.0:
        return raw
    best = None
    for scale in (0.62, 0.52, 0.44, 0.36):
        cand0 = [
            (
                max(bbox[0] + 0.35, min(bbox[1] - 0.35, cx + (p[0] - cx) * scale)),
                max(bbox[2] + 0.35, min(bbox[3] - 0.35, cz + (p[1] - cz) * scale)),
            )
            for p in raw
        ]
        area = kbk._poly_area_xz(cand0)
        if area < 12.0:
            continue
        if _rect_clear_of_asphalt(sc, cand0, 0.25):
            if best is None or area > best[0]:
                best = (area, cand0)
        # slide around to find a larger clear wing
        for rad in (1.5, 2.5, 3.5, 4.5, 5.5):
            for k in range(8):
                ang = k * math.pi / 4.0
                ox, oz = rad * math.cos(ang), rad * math.sin(ang)
                cand = [
                    (
                        max(bbox[0] + 0.35, min(bbox[1] - 0.35, p[0] + ox)),
                        max(bbox[2] + 0.35, min(bbox[3] - 0.35, p[1] + oz)),
                    )
                    for p in cand0
                ]
                if _rect_clear_of_asphalt(sc, cand, 0.22):
                    if best is None or area > best[0]:
                        best = (area, cand)
                    break
            if best is not None and best[0] >= area - 0.1:
                break
    return best[1] if best is not None else None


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
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)

    def w2l(lx, ly, lz):
        wx = cx + lx * c + lz * s
        wz = cz - lx * s + lz * c
        wy = cy + ly
        return sc.to_local(wx, wy, wz)

    b0 = w2l(-hx, -hy, -hz); b1 = w2l(hx, -hy, -hz); b2 = w2l(hx, -hy, hz); b3 = w2l(-hx, -hy, hz)
    t0 = w2l(-hx, hy, -hz); t1 = w2l(hx, hy, -hz); t2 = w2l(hx, hy, hz); t3 = w2l(-hx, hy, hz)
    sc.mesh.add_quad_auto_uv(t0, t1, t2, t3, mat, uv_scale=uv_scale)
    sc.mesh.add_quad_auto_uv(b3, b2, b1, b0, mat, uv_scale=uv_scale)
    sc.mesh.add_quad_auto_uv(b0, b1, t1, t0, mat, uv_scale=uv_scale)
    sc.mesh.add_quad_auto_uv(b1, b2, t2, t1, mat, uv_scale=uv_scale)
    sc.mesh.add_quad_auto_uv(b2, b3, t3, t2, mat, uv_scale=uv_scale)
    sc.mesh.add_quad_auto_uv(b3, b0, t0, t3, mat, uv_scale=uv_scale)


def _add_sloped_roof_pyramid(sc: MapScene, cx: float, cy_base: float, cz: float, half_w: float, half_d: float, height: float, yaw_rad: float, mat: str) -> None:
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)

    def pt(lx, ly, lz):
        wx = cx + lx * c + lz * s
        wz = cz - lx * s + lz * c
        return sc.to_local(wx, cy_base + ly, wz)

    b0 = pt(-half_w, 0.0, -half_d); b1 = pt(half_w, 0.0, -half_d)
    b2 = pt(half_w, 0.0, half_d); b3 = pt(-half_w, 0.0, half_d)
    apex = pt(0.0, height, 0.0)
    # 4-sided face with base ring + apex (downward skirt faces not needed: roof cap over solid walls)
    for a, b in ((b0, b1), (b1, b2), (b2, b3), (b3, b0)):
        # ensure upward-ish normal
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (apex[0] - a[0], apex[1] - a[1], apex[2] - a[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        if nz >= 0.0:
            sc.mesh.add_tri_world(a, b, apex, mat)
        else:
            sc.mesh.add_tri_world(b, a, apex, mat)


def _emit_oriented_quad(
    sc: MapScene,
    p_bl: tuple[float, float, float],
    p_br: tuple[float, float, float],
    p_tr: tuple[float, float, float],
    p_tl: tuple[float, float, float],
    nx: float,
    nz: float,
    mat: str,
    uv_rect: tuple[float, float, float, float] | None = None,
    uv_scale: float | None = None,
) -> None:
    """Emit a single-sided quad with outward horizontal normal (nx, nz)."""
    pts_w = [p_bl, p_br, p_tr, p_tl]
    pts_l = [sc.to_local(*p) for p in pts_w]
    e1 = (pts_l[1][0] - pts_l[0][0], pts_l[1][1] - pts_l[0][1], pts_l[1][2] - pts_l[0][2])
    e2 = (pts_l[2][0] - pts_l[0][0], pts_l[2][1] - pts_l[0][1], pts_l[2][2] - pts_l[0][2])
    cx_n = e1[1] * e2[2] - e1[2] * e2[1]
    cy_n = e1[2] * e2[0] - e1[0] * e2[2]
    flipped = (cx_n * nx + cy_n * (-nz)) < 0.0
    if uv_rect is not None:
        u0, v0, u1, v1 = uv_rect
        if flipped:
            pts_l = [pts_l[0], pts_l[3], pts_l[2], pts_l[1]]
            uvs = [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]
        else:
            uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts_l], mat, uvs=uvs, smooth=False)
    else:
        if flipped:
            pts_l = [pts_l[0], pts_l[3], pts_l[2], pts_l[1]]
        sc.mesh.add_quad_auto_uv(pts_l[0], pts_l[1], pts_l[2], pts_l[3], mat, uv_scale=uv_scale)


def _emit_face_slope(sc: MapScene, fr: dict, pts_uyd: list[tuple[float, float, float]], mat: str, hint_ud: tuple[float, float], uv_scale: float = 0.6) -> None:
    """Emit a quad given in face coordinates (u, y, depth), oriented toward hint (du, dd) in face plane."""
    lp = [sc.to_local(*_face_pt(fr, u, y, d)) for (u, y, d) in pts_uyd]
    if len(lp) != 4:
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in lp], mat, smooth=False)
        return
    # Local tangent for face +u and +depth
    tux, tuy = fr["ux"], -fr["uz"]          # world +u -> local (x, y)
    tdx, tdy = fr["nx"], -fr["nz"]          # world +depth(n_out) -> local
    hx = tux * hint_ud[0] + tdx * hint_ud[1]
    hy = tuy * hint_ud[0] + tdy * hint_ud[1]
    e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
    e2 = (lp[2][0] - lp[0][0], lp[2][1] - lp[0][1], lp[2][2] - lp[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    if nx * hx + ny * hy < 0.0:
        lp = [lp[0], lp[3], lp[2], lp[1]]
    sc.mesh.add_quad_auto_uv(lp[0], lp[1], lp[2], lp[3], mat, uv_scale=uv_scale)


def _span_projection_clear(sc: MapScene, fr: dict, u0: float, u1: float, proj_m: float, pad_m: float = 0.06) -> bool:
    """Cycle 5: clearance test ONLY along the actual span u0..u1 (not the whole facade), so short awnings
    fit on shop bays of long buildings that sit close to the carriageway."""
    nx, nz = fr["nx"], fr["nz"]
    ux, uz = fr["ux"], fr["uz"]
    p0x, p0z = fr["p0"][0], fr["p0"][1]
    n_steps = max(3, int((u1 - u0) / 1.1))
    for k in range(n_steps + 1):
        u = u0 + (u1 - u0) * k / float(n_steps)
        bx, bz = p0x + ux * u, p0z + uz * u
        for d in (0.10, proj_m * 0.55, proj_m):
            if not _clear_of_asphalt(sc, bx + nx * d, bz + nz * d, pad_m):
                return False
    return True


def _add_sloped_awning(sc: MapScene, fr: dict, u0: float, u1: float, y_top: float, proj: float, drop: float, mat_a: str, mat_b: str, valance: float = 0.24) -> bool:
    """Cycle 5: crisp projecting sloped German shop awning (~0.8-1.3 m projection) with alternating fabric
    panels and hanging striped valance.  Tries progressively shallower projections on the exact span so
    Friedrich-Ebert & Goethestern shopfronts right on the kerb still receive real 3D awnings."""
    if u1 - u0 < 2.2:
        return False

    def _pick_and_emit(a0: float, a1: float) -> bool:
        Ls = a1 - a0
        chosen = None
        for pr in (proj, 1.05, 0.88, 0.74):
            if pr < 0.68:
                continue
            if _span_projection_clear(sc, fr, a0, a1, pr + 0.05, 0.05):
                # verify exact 3-point depth edge over asphalt map
                ok_e = True
                ux, uz = fr["ux"], fr["uz"]
                p0x, p0z = fr["p0"][0], fr["p0"][1]
                for t in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0):
                    u = a0 + Ls * t
                    bx, bz = p0x + ux * u + fr["nx"] * pr, p0z + uz * u + fr["nz"] * pr
                    if sc.is_asphalt(bx, bz):
                        ok_e = False
                        break
                if ok_e:
                    chosen = pr
                    break
        if chosen is None:
            return False
        dp = min(drop, chosen * 0.36)
        n_pan = max(1, min(4, int(round(Ls / 2.6))))
        pw = Ls / float(n_pan)
        y_low = y_top - dp
        for k in range(n_pan):
            ua, ub = a0 + k * pw, a0 + (k + 1) * pw
            m = mat_a if k % 2 == 0 else mat_b
            # sloped fabric top (upward-facing single quad)
            a = _face_pt(fr, ua, y_top, 0.05); b = _face_pt(fr, ub, y_top, 0.05)
            c = _face_pt(fr, ub, y_low, chosen); d = _face_pt(fr, ua, y_low, chosen)
            sc.mesh.add_quad_auto_uv(sc.to_local(*a), sc.to_local(*b), sc.to_local(*c), sc.to_local(*d), m, uv_scale=0.5, force_up=True)
            # hanging front valance stripe at leading edge (faces street)
            bl = _face_pt(fr, ua, y_low - valance, chosen + 0.01); br = _face_pt(fr, ub, y_low - valance, chosen + 0.01)
            tr = _face_pt(fr, ub, y_low + 0.02, chosen + 0.01); tl = _face_pt(fr, ua, y_low + 0.02, chosen + 0.01)
            _emit_oriented_quad(sc, bl, br, tr, tl, fr["nx"], fr["nz"], m, uv_scale=0.5)
        return True

    # Cycle 6: try the full span first, then fall back to clear half-spans so tight kerbside shopfronts get real awnings
    if _pick_and_emit(u0, u1):
        return True
    if (u1 - u0) >= 4.4:
        um = 0.5 * (u0 + u1)
        got_l = _pick_and_emit(u0, um)
        got_r = _pick_and_emit(um, u1)
        return got_l or got_r
    return False


def _emit_recessed_window(sc: MapScene, fr: dict, u0: float, u1: float, y0: float, y1: float, trim_mat: str, frame_mat: str, glass_mat: str = "THA7WindowAtlasDE") -> None:
    """Lean 3D recessed German casement window: glass inset with angled reveals, mullion, and projecting sill."""
    u0, u1 = min(u0, u1), max(u0, u1)
    y0, y1 = min(y0, y1), max(y0, y1)
    if u1 - u0 < 0.3 or y1 - y0 < 0.3:
        return
    gd = 0.028      # glass plane depth
    od = 0.100      # outer reveal rim
    # Glass pane
    _emit_quad(sc, fr, u0, u1, y0, y1, gd, glass_mat, uv_rect=(0.05, 0.05, 0.45, 0.95))
    # 3 reveal slopes (facing toward the room/outside viewing angle)
    _emit_face_slope(sc, fr, [(u0, y0, od), (u0, y1, od), (u0, y1, gd), (u0, y0, gd)], trim_mat, (1.0, 0.6))
    _emit_face_slope(sc, fr, [(u1, y0, od), (u1, y1, od), (u1, y1, gd), (u1, y0, gd)], trim_mat, (-1.0, 0.6))
    _emit_face_slope(sc, fr, [(u0, y1, od), (u1, y1, od), (u1, y1, gd), (u0, y1, gd)], trim_mat, (0.0, 0.6))
    # Outer stone sill with projection
    _emit_quad(sc, fr, u0 - 0.09, u1 + 0.09, y0 - 0.10, y0 - 0.01, 0.14, trim_mat)
    # Center casement mullion
    uc = 0.5 * (u0 + u1)
    _emit_quad(sc, fr, uc - 0.042, uc + 0.042, y0, y1, gd + 0.022, frame_mat)


def _add_erker_bay(
    sc: MapScene,
    fr: dict,
    u_c: float,
    y_start: float,
    y_end: float,
    width: float,
    proj: float,
    floors_n: int,
    floor_h: float,
    wall_mat: str,
    trim_mat: str,
    frame_mat: str,
    cap_mat: str,
) -> None:
    """Protruding Gründerzeit Erker/oriel bay with 3-sided glazing, corbel base, cornice & pitched cap."""
    hw = width * 0.5
    y_bot = y_start
    y_top = y_end
    h = y_top - y_bot
    if h < floor_h * 1.4:
        return
    yc = 0.5 * (y_bot + y_top)
    wx, _wy, wz = _face_pt(fr, u_c, yc, proj * 0.5)
    yaw_b = math.atan2(-fr["uz"], fr["ux"])
    # Main bay box (wall material) + base corbel + top cornice
    _add_box_local_rot(sc, wx, yc, wz, width, h, proj, yaw_b, wall_mat, uv_scale=0.4)
    _add_box_local_rot(sc, wx, y_bot - 0.10, wz, width + 0.16, 0.24, proj + 0.10, yaw_b, trim_mat, uv_scale=0.5)
    _add_box_local_rot(sc, wx, y_top + 0.09, wz, width + 0.22, 0.18, proj + 0.16, yaw_b, trim_mat, uv_scale=0.5)
    # Corner pilaster strips
    for sgn in (-1.0, 1.0):
        px, _py, pz = _face_pt(fr, u_c + sgn * (hw + 0.02), yc, proj * 0.5)
        _add_box_local_rot(sc, px, yc, pz, 0.14, h, proj + 0.06, yaw_b, trim_mat, uv_scale=0.5)
    # Per-floor glazing on front + both cheeks
    for fl in range(floors_n):
        yb = y_bot + fl * floor_h + max(0.55, (floor_h - 1.35) * 0.45)
        yt = min(y_top - 0.18, yb + 1.38)
        if yt - yb < 0.55:
            continue
        # Front pane
        _emit_quad(sc, fr, u_c - hw + 0.20, u_c + hw - 0.20, yb, yt, proj + 0.025, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
        # Front center mullion
        _emit_quad(sc, fr, u_c - 0.04, u_c + 0.04, yb, yt, proj + 0.045, frame_mat)
        # Front spandrel panel between floors
        y_sp0 = y_bot + fl * floor_h + 0.12
        y_sp1 = yb - 0.14
        if fl > 0 and y_sp1 - y_sp0 > 0.25:
            _emit_quad(sc, fr, u_c - hw + 0.22, u_c + hw - 0.22, y_sp0, y_sp1, proj + 0.03, trim_mat)
        # Side cheek panes
        for sgn in (-1.0, 1.0):
            us = u_c + sgn * (hw + 0.028)
            n_x, n_z = sgn * fr["ux"], sgn * fr["uz"]
            p_bl = _face_pt(fr, us, yb, proj - 0.16)
            p_br = _face_pt(fr, us, yb, 0.16)
            p_tr = _face_pt(fr, us, yt, 0.16)
            p_tl = _face_pt(fr, us, yt, proj - 0.16)
            _emit_oriented_quad(sc, p_bl, p_br, p_tr, p_tl, n_x, n_z, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
    # Pitched copper/slate cap pyramid
    _add_sloped_roof_pyramid(sc, wx, y_top + 0.17, wz, hw + 0.18, proj * 0.5 + 0.14, 0.88, yaw_b, cap_mat)


def _add_oriel_erker(
    sc: MapScene,
    fr: dict,
    u_c: float,
    y_bot: float,
    y_top: float,
    width: float,
    proj: float,
    floor_h: float,
    trim_mat: str,
    frame_mat: str,
    cap_mat: str,
) -> None:
    """Period Gründerzeit oriel (Erker) supported by 2 carved corbels: glazed 3 sides, no heavy wall box."""
    hw = width * 0.5
    h = y_top - y_bot
    if h < floor_h * 1.1:
        return
    yc = 0.5 * (y_bot + y_top)
    wx, _wy, wz = _face_pt(fr, u_c, yc, proj * 0.5)
    yaw_b = math.atan2(-fr["uz"], fr["ux"])
    # Corbel brackets under bay
    for sgn in (-1.0, 1.0):
        cx_, cy_, cz_ = _face_pt(fr, u_c + sgn * (hw - 0.26), y_bot - 0.34, proj * 0.42)
        _add_box_local_rot(sc, cx_, cy_, cz_, 0.32, 0.72, proj * 0.84, yaw_b, trim_mat, uv_scale=0.5)
    # Base soffit slab + top cornice
    _add_box_local_rot(sc, wx, y_bot - 0.08, wz, width + 0.14, 0.20, proj + 0.06, yaw_b, trim_mat, uv_scale=0.5)
    _add_box_local_rot(sc, wx, y_top + 0.08, wz, width + 0.20, 0.17, proj + 0.14, yaw_b, trim_mat, uv_scale=0.5)
    # Trim vertical corner ribs on front corners (thin boxes, cheap detail)
    for sgn in (-1.0, 1.0):
        rx_, ry_, rz_ = _face_pt(fr, u_c + sgn * (hw - 0.02), yc, proj - 0.03)
        _add_box_local_rot(sc, rx_, ry_, rz_, 0.10, h, 0.10, yaw_b, trim_mat, uv_scale=0.5)
    n_fl = max(1, int(round(h / floor_h)))
    for fl in range(n_fl):
        yb = y_bot + fl * floor_h + max(0.45, (floor_h - 1.45) * 0.40)
        yt = min(y_top - 0.16, yb + 1.45)
        if yt - yb < 0.5:
            continue
        # Spandrel panel below window
        ys0 = y_bot + fl * floor_h + 0.06
        ys1 = yb - 0.09
        if ys1 - ys0 > 0.16:
            _emit_quad(sc, fr, u_c - hw + 0.10, u_c + hw - 0.10, ys0, ys1, proj - 0.02, trim_mat)
        # Front glazing + center mullion
        _emit_quad(sc, fr, u_c - hw + 0.14, u_c + hw - 0.14, yb, yt, proj - 0.02, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
        _emit_quad(sc, fr, u_c - 0.040, u_c + 0.040, yb, yt, proj + 0.006, frame_mat)
        # Side cheek glazing
        for sgn in (-1.0, 1.0):
            us = u_c + sgn * (hw + 0.012)
            n_x, n_z = sgn * fr["ux"], sgn * fr["uz"]
            p_bl = _face_pt(fr, us, yb, proj - 0.14)
            p_br = _face_pt(fr, us, yb, 0.10)
            p_tr = _face_pt(fr, us, yt, 0.10)
            p_tl = _face_pt(fr, us, yt, proj - 0.14)
            _emit_oriented_quad(sc, p_bl, p_br, p_tr, p_tl, n_x, n_z, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
    # Pitched copper/slate cap pyramid
    _add_sloped_roof_pyramid(sc, wx, y_top + 0.16, wz, hw + 0.16, proj * 0.5 + 0.12, 0.82, yaw_b, cap_mat)


def _add_poly_roof(sc: MapScene, ring: list[tuple[float, float]], y_eave: float, rise: float, mat: str, inset_frac: float = 0.66) -> float:
    """Emit a pitched/hip roof (steep mansard-like skirt + upper ridge plateau) over an arbitrary polygon ring."""
    n = len(ring)
    if n < 3 or rise < 0.6:
        return y_eave
    cx = sum(p[0] for p in ring) / float(n)
    cz = sum(p[1] for p in ring) / float(n)
    y_in = y_eave + rise * 0.72
    y_top = y_eave + rise
    outer = []
    inner = []
    for px, pz in ring:
        gy = sc.ground_y(px, pz)
        outer.append((px, max(y_eave, gy + 0.15), pz))
        ix = cx + (px - cx) * inset_frac
        iz = cz + (pz - cz) * inset_frac
        inner.append((ix, y_in, iz))
    mesh = sc.mesh
    for i in range(n):
        j = (i + 1) % n
        a = sc.to_local(*outer[i]); b = sc.to_local(*outer[j])
        c = sc.to_local(*inner[j]); d = sc.to_local(*inner[i])
        # skip degenerate edges
        if math.hypot(a[0] - b[0], a[1] - b[1]) < 0.05:
            continue
        mesh.add_quad_auto_uv(a, b, c, d, mat, uv_scale=0.5, force_up=True)
    # Inner cap: rise slightly to a low ridge/apex
    c_inner = (cx, y_in + rise * 0.28, cz)
    c_loc = sc.to_local(*c_inner)
    for i in range(n):
        j = (i + 1) % n
        p0 = sc.to_local(*inner[i]); p1 = sc.to_local(*inner[j])
        e1 = (p1[0] - p0[0], p1[1] - p0[1])
        e2 = (c_loc[0] - p0[0], c_loc[1] - p0[1])
        if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
            mesh.add_face([mesh.add_vert(*p) for p in (p0, p1, c_loc)], mat, smooth=False)
        else:
            mesh.add_face([mesh.add_vert(*p) for p in (p1, p0, c_loc)], mat, smooth=False)
    return y_top


def _emit_poly_face(sc: MapScene, fr: dict, uyd_list: list[tuple[float, float, float]], mat: str, uv_scale: float = 0.5) -> None:
    """Emit an arbitrary planar polygon on a facade plane (u, y, depth), guaranteeing outward normal."""
    pts_w = [_face_pt(fr, u, y, d) for (u, y, d) in uyd_list]
    pts_l = [sc.to_local(*p) for p in pts_w]
    onx_l, onz_l = fr["nx"], -fr["nz"]
    e1 = (pts_l[1][0] - pts_l[0][0], pts_l[1][1] - pts_l[0][1], pts_l[1][2] - pts_l[0][2])
    e2 = (pts_l[2][0] - pts_l[0][0], pts_l[2][1] - pts_l[0][1], pts_l[2][2] - pts_l[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    if nx * onx_l + nz * onz_l < 0.0:
        pts_l = list(reversed(pts_l))
        pts_w = list(reversed(pts_w))
    uvs = []
    for (u, y, d) in (uyd_list if not (nx * onx_l + nz * onz_l < 0.0) else list(reversed(uyd_list))):
        uvs.append((u * uv_scale, y * uv_scale))
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts_l], mat, uvs=uvs, smooth=False)


def _add_poly_mansard_roof(sc: MapScene, ring: list[tuple[float, float]], y0: float, rise: float, mat: str, inset_frac: float = 0.74) -> float:
    """Two-stage steep mansard/hip roof over arbitrary polygon ring. Returns top y."""
    n = len(ring)
    if n < 3 or rise < 0.8:
        return y0
    cx = sum(p[0] for p in ring) / float(n)
    cz = sum(p[1] for p in ring) / float(n)
    y_mid = y0 + rise * 0.62
    y_top = y0 + rise
    outer = [(px, y0, pz) for px, pz in ring]
    inner = [(cx + (px - cx) * inset_frac, y_mid, cz + (pz - cz) * inset_frac) for px, pz in ring]
    mesh = sc.mesh
    for i in range(n):
        j = (i + 1) % n
        a = sc.to_local(*outer[i]); b = sc.to_local(*outer[j])
        c = sc.to_local(*inner[j]); d = sc.to_local(*inner[i])
        if math.hypot(a[0] - b[0], a[1] - b[1]) < 0.05:
            continue
        mesh.add_quad_auto_uv(a, b, c, d, mat, uv_scale=0.5, force_up=True)
    # eave gutter/cornice band around outer perimeter
    for i in range(n):
        j = (i + 1) % n
        a = sc.to_local(outer[i][0], y0 - 0.24, outer[i][2]); b = sc.to_local(outer[j][0], y0 - 0.24, outer[j][2])
        c = sc.to_local(outer[j][0], y0 + 0.12, outer[j][2]); d = sc.to_local(outer[i][0], y0 + 0.12, outer[i][2])
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (d[0] - a[0], d[1] - a[1], d[2] - a[2])
        # orient outward (local Y = -world Z!)
        nxx = e1[1] * e2[2] - e1[2] * e2[1]; nyy = e1[2] * e2[0] - e1[0] * e2[2]
        ox, oy = outer[i][0] - cx, -(outer[i][2] - cz)
        if nxx * ox + nyy * oy >= 0:
            mesh.add_quad_auto_uv(a, b, c, d, "SandstoneTrimDE", uv_scale=0.5)
        else:
            mesh.add_quad_auto_uv(b, a, d, c, "SandstoneTrimDE", uv_scale=0.5)
    # upper shallow cap to central ridge point
    c_loc = sc.to_local(cx, y_top, cz)
    for i in range(n):
        j = (i + 1) % n
        p0 = sc.to_local(*inner[i]); p1 = sc.to_local(*inner[j])
        if math.hypot(p0[0] - p1[0], p0[1] - p1[1]) < 0.05:
            continue
        e1 = (p1[0] - p0[0], p1[1] - p0[1])
        e2 = (c_loc[0] - p0[0], c_loc[1] - p0[1])
        if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
            mesh.add_quad_auto_uv(p0, p1, c_loc, c_loc, mat, uv_scale=0.5, force_up=True) if False else mesh.add_face([mesh.add_vert(*p0), mesh.add_vert(*p1), mesh.add_vert(*c_loc)], mat, smooth=False)
        else:
            mesh.add_face([mesh.add_vert(*p1), mesh.add_vert(*p0), mesh.add_vert(*c_loc)], mat, smooth=False)
    return y_top


def _add_parkstrasse43_hero(sc: MapScene, bld: dict, bbox: list[float], rects: list[dict]) -> None:
    """Bespoke Vorderer Westen Grunderzeit hero for Parkstrasse 43 (Building_DEHE06180000xoij).

    Bright cream-white plaster, steep dark slate mansard roof with 2-level dormers, projecting
    octagonal corner turret with slate cupola + finial, sculpted Neo-Baroque gable with vertical
    ribs, stacked recessed loggias with black wrought-iron balconies, crisp white-framed
    multi-pane windows with lintel pediments & sills, corner quoins, string courses, entry portal,
    and low front-yard privet hedge + wrought-iron fence along the sidewalk verge.
    """
    ring = _clean_closed(bld["polygon_world"], eps=1.7, min_area=60.0)
    if not ring:
        print("  [KS-015] Parkstrasse 43 ring clean failed")
        return
    wall_mat = "CreamStuccoDE"
    trim_mat = "WhiteTrimStuccoDE"
    roof_mat = "roof_slate_de"
    frame_mat = "WhiteFrameDE"
    bh = sc.add_building(
        ring, floors=4, floor_h=3.50, roof="flat", roof_mat=roof_mat, wall_mat=wall_mat,
        plinth_h=0.90, mask=False, collider=False, name="ks015_parkstrasse43",
    )
    n = int(bh.n_edges)
    y_plinth = bh.plinth_top_y
    y_top = bh.eave_y
    # Register collision + rects
    xs = [p[0] for p in ring]; zs = [p[1] for p in ring]
    rects.append({"cx": 0.5 * (min(xs) + max(xs)), "cz": 0.5 * (min(zs) + max(zs)),
                  "L": max(xs) - min(xs), "W": max(zs) - min(zs), "c": 1.0, "s": 0.0})
    _register_collider_obb(sc, "ks015_parkstrasse43", ring, bh.ground_y_min, 23.0, True)

    # Identify primary faces: longest edge = Parkstrasse north front (e9); east face (e6)
    sorted_eis = sorted(range(n), key=lambda k: -bh.faces[str(k)]["L"])
    front_ei = sorted_eis[0]
    # Roof: steep mansard
    roof_start = y_top + 0.56
    roof_rise = 7.35
    _add_poly_mansard_roof(sc, ring, roof_start, roof_rise, roof_mat, inset_frac=0.74)
    y_upper = roof_start + roof_rise * 0.62

    # Per-edge facades
    for ei in range(n):
        fr = bh.faces[str(ei)]
        L = float(fr["L"])
        if L < 3.0:
            continue
        is_front = (ei == front_ei)
        nx_f, nz_f = fr["nx"], fr["nz"]
        bays = max(1, min(5, int(round(L / (3.7 if is_front else 4.1)))))
        bw = L / float(bays)
        win_w = min(1.34 if is_front else 1.16, bw * 0.54)
        win_h = 1.80

        # 1) Bright plaster panel overlay on this face (crisp cream-white)
        _emit_quad(sc, fr, 0.0, L, y_plinth, y_top, 0.012, wall_mat)
        # plinth band (sandstone) + string courses + deep eave cornice
        _emit_quad(sc, fr, 0.0, L, y_plinth - 0.05, y_plinth + 0.42, 0.045, "SandstoneTrimDE")
        for fl_i in (1, 2, 3):
            ys_c = y_plinth + fl_i * 3.50
            _emit_quad(sc, fr, 0.0, L, ys_c - 0.07, ys_c + 0.09, 0.075, trim_mat)
            _emit_quad(sc, fr, 0.0, L, ys_c + 0.09, ys_c + 0.16, 0.045, "SandstoneTrimDE")
        _emit_quad(sc, fr, 0.0, L, y_top - 0.24, y_top + 0.03, 0.26, trim_mat)
        _emit_quad(sc, fr, 0.0, L, y_top - 0.48, y_top - 0.24, 0.14, "SandstoneTrimDE")

        # Corner pilaster / quoin strips at both edge ends
        for uq in (0.0, L - 0.36):
            _emit_quad(sc, fr, uq, uq + 0.36, y_plinth + 0.42, y_top - 0.48, 0.055, trim_mat)
            for qk in range(7):
                yq = y_plinth + 0.8 + qk * 1.95
                if yq + 0.7 < y_top - 0.5:
                    _emit_quad(sc, fr, uq - 0.04, uq + 0.44, yq, yq + 0.34, 0.075, "SandstoneTrimDE")

        # Ground floor: arched rusticated base with tall windows / shop fronts
        if is_front:
            # Entry portal centered
            u_c = L * 0.42
            _emit_quad(sc, fr, u_c - 1.05, u_c + 1.05, y_plinth + 0.12, y_plinth + 2.95, 0.05, "TimberDarkDE")
            _emit_quad(sc, fr, u_c - 1.22, u_c + 1.22, y_plinth + 2.95, y_plinth + 3.22, 0.10, trim_mat)
            _emit_quad(sc, fr, u_c - 0.045, u_c + 0.045, y_plinth + 0.12, y_plinth + 2.95, 0.065, "GalvSteelDE")
            # Step
            _add_box_local_rot(sc, *_face_pt(fr, u_c, y_plinth - 0.12, 0.55), 2.5, 0.22, 1.1, math.atan2(-fr["uz"], fr["ux"]), "SandstoneTrimDE", uv_scale=0.5)
            # Ground-floor shop windows either side
            for bi in range(bays):
                uc = (bi + 0.5) * bw
                if abs(uc - u_c) < 1.7:
                    continue
                _emit_quad(sc, fr, uc - 1.10, uc + 1.10, y_plinth + 0.55, y_plinth + 2.80, 0.035, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
                _emit_quad(sc, fr, uc - 0.045, uc + 0.045, y_plinth + 0.55, y_plinth + 2.80, 0.048, "TimberDarkDE")
                _emit_quad(sc, fr, uc - 1.16, uc + 1.16, y_plinth + 2.80, y_plinth + 2.98, 0.09, trim_mat)
                _emit_quad(sc, fr, uc - 1.18, uc + 1.18, y_plinth + 0.42, y_plinth + 0.57, 0.075, "SandstoneTrimDE")
        else:
            for bi in range(bays):
                uc = (bi + 0.5) * bw
                _emit_quad(sc, fr, uc - win_w * 0.55, uc + win_w * 0.55, y_plinth + 0.95, y_plinth + 2.85, 0.035, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
                _emit_quad(sc, fr, uc - 0.035, uc + 0.035, y_plinth + 0.95, y_plinth + 2.85, 0.046, frame_mat)
                _emit_quad(sc, fr, uc - win_w * 0.62, uc + win_w * 0.62, y_plinth + 2.85, y_plinth + 3.02, 0.085, trim_mat)

        # Upper floors 1..3: recessed 3D casement windows + pediments + sills
        for fl in (1, 2, 3):
            fl_y = y_plinth + fl * 3.50
            y_bot = fl_y + 0.78
            if fl == 3:
                y_bot = fl_y + 0.70
                win_hh = 1.58
            else:
                win_hh = win_h
            for bi in range(bays):
                uc = (bi + 0.5) * bw
                u0, u1 = uc - win_w * 0.5, uc + win_w * 0.5
                if is_front and fl in (1, 2, 3) and bi == bays - 1:
                    continue  # reserve last bay for stacked loggia balconies
                _emit_recessed_window(sc, fr, u0, u1, y_bot, y_bot + win_hh, trim_mat, frame_mat)
                # Cross transom & center mullion detail
                ym = y_bot + win_hh * 0.62
                _emit_quad(sc, fr, u0, u1, ym - 0.028, ym + 0.028, 0.058, frame_mat)
                # Decorative lintel pediment
                if fl >= 2:
                    _emit_quad(sc, fr, u0 - 0.16, u1 + 0.16, y_bot + win_hh + 0.14, y_bot + win_hh + 0.28, 0.17, trim_mat)
                    _emit_quad(sc, fr, u0 - 0.04, u1 + 0.04, y_bot + win_hh + 0.28, y_bot + win_hh + 0.42, 0.12, trim_mat)
                    # small keystone
                    _emit_quad(sc, fr, uc - 0.09, uc + 0.09, y_bot + win_hh + 0.12, y_bot + win_hh + 0.40, 0.185, "SandstoneTrimDE")
                else:
                    _emit_quad(sc, fr, u0 - 0.14, u1 + 0.14, y_bot + win_hh + 0.08, y_bot + win_hh + 0.20, 0.15, trim_mat)
                # Window box flower accents on a few balconies/sills
                if fl == 1 and (bi + ei) % 3 == 0:
                    _emit_quad(sc, fr, u0 + 0.05, u1 - 0.05, y_bot - 0.32, y_bot - 0.10, 0.20, "BotanicalLeafMaskDE", uv_rect=(0.02, 0.05, 0.98, 0.95))

        # Stacked recessed loggias + black wrought-iron balconies on front right bay
        if is_front and bays >= 3:
            lg_u = L - 0.5 * bw
            lg_w = min(2.35, bw * 0.86)
            for fl in (1, 2, 3):
                fl_y = y_plinth + fl * 3.50
                yb = fl_y + 0.10
                yt = fl_y + 2.85 if fl < 3 else fl_y + 2.35
                # Recessed arch opening (dark glazing + reveal)
                _emit_quad(sc, fr, lg_u - lg_w * 0.5, lg_u + lg_w * 0.5, yb, yt, 0.03, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.95, 0.95))
                # Arched head (semicircle) using polygon on face
                r_arch = lg_w * 0.5
                arch_pts = [(lg_u - r_arch, yt, 0.03)]
                for k_a in range(7):
                    ang = math.pi * k_a / 6.0
                    arch_pts.append((lg_u - r_arch * math.cos(ang), yt + r_arch * 0.62 * math.sin(ang), 0.03))
                arch_pts.append((lg_u + r_arch, yt, 0.03))
                _emit_poly_face(sc, fr, arch_pts, "THA7WindowAtlasDE")
                # Stone surround jambs + arch trim
                _emit_quad(sc, fr, lg_u - lg_w * 0.5 - 0.16, lg_u - lg_w * 0.5, yb, yt + 0.1, 0.14, trim_mat)
                _emit_quad(sc, fr, lg_u + lg_w * 0.5, lg_u + lg_w * 0.5 + 0.16, yb, yt + 0.1, 0.14, trim_mat)
                # Balcony projecting stone slab with carved stepped scroll corbels (Cycle 5: 2-tier corbels + rosette)
                _emit_quad(sc, fr, lg_u - lg_w * 0.5 - 0.16, lg_u + lg_w * 0.5 + 0.16, yb - 0.22, yb + 0.02, 0.96, trim_mat)
                _emit_quad(sc, fr, lg_u - lg_w * 0.5 - 0.14, lg_u + lg_w * 0.5 + 0.14, yb - 0.30, yb - 0.22, 0.90, "SandstoneTrimDE")
                for sgn_c in (-1.0, 1.0):
                    uca = lg_u + sgn_c * 0.32 * lg_w
                    _emit_quad(sc, fr, uca - 0.15, uca + 0.15, yb - 0.58, yb - 0.22, 0.84, trim_mat)
                    _emit_quad(sc, fr, uca - 0.10, uca + 0.10, yb - 0.86, yb - 0.58, 0.66, trim_mat)
                    _emit_quad(sc, fr, uca - 0.06, uca + 0.06, yb - 1.04, yb - 0.86, 0.48, "SandstoneTrimDE")
                # Cycle 5: hollow wrought-iron balustrade (open vertical rail slats, bottom shoe rail, handrail, scroll brackets — NO solid backing panel)
                _emit_quad(sc, fr, lg_u - lg_w * 0.5 - 0.06, lg_u + lg_w * 0.5 + 0.06, yb + 0.04, yb + 0.13, 0.98, "WroughtIronDE")
                for kr in range(13):
                    ur = lg_u - lg_w * 0.5 - 0.04 + (lg_w + 0.08) * kr / 12.0
                    _emit_quad(sc, fr, ur - 0.017, ur + 0.017, yb + 0.10, yb + 1.02, 1.0, "WroughtIronDE")
                # decorative mid-band twist bar
                _emit_quad(sc, fr, lg_u - lg_w * 0.5 - 0.04, lg_u + lg_w * 0.5 + 0.04, yb + 0.52, yb + 0.58, 1.004, "WroughtIronDE")
                _emit_quad(sc, fr, lg_u - lg_w * 0.5 - 0.10, lg_u + lg_w * 0.5 + 0.10, yb + 0.98, yb + 1.06, 1.02, "WroughtIronDE")
                # Corner scroll fern brackets at balcony ends
                for sgn_c in (-1.0, 1.0):
                    ux_e = lg_u + sgn_c * (lg_w * 0.5 + 0.06)
                    _emit_quad(sc, fr, ux_e - 0.05, ux_e + 0.05, yb + 0.86, yb + 1.02, 1.02, "WroughtIronDE")
                # French balcony flower box
                _emit_quad(sc, fr, lg_u - lg_w * 0.34, lg_u + lg_w * 0.34, yb + 0.62, yb + 0.90, 1.05, "BotanicalLeafMaskDE", uv_rect=(0.02, 0.05, 0.98, 0.95))

        # Tall dormers (Gaupe) on steep mansard slope above this edge
        if L >= 7.0 and not is_front:
            nd = 2 if L >= 13.0 else 1
            for kd in range(nd):
                ud = L * (0.28 + 0.44 * kd / max(1, nd - 1)) if nd > 1 else L * 0.5
                _add_gaupe_on_face(sc, fr, ud, y_top + 1.25, 1.35, 2.05, 1.25, wall_mat, roof_mat)

    # Front face extra: Neo-Baroque sculpted gable with vertical trim ribs over center-left
    fr_f = bh.faces[str(front_ei)]
    Lf = float(fr_f["L"])
    gu = Lf * 0.30
    gw = 2.55
    y_gb = y_top - 0.30
    # Gable wall tiers (projecting 0.22 m forward of facade)
    _emit_quad(sc, fr_f, gu - gw, gu + gw, y_gb, y_gb + 1.35, 0.22, wall_mat)
    _emit_quad(sc, fr_f, gu - gw * 0.72, gu + gw * 0.72, y_gb + 1.35, y_gb + 2.65, 0.22, wall_mat)
    _emit_poly_face(sc, fr_f, [(gu - gw * 0.72, y_gb + 2.65, 0.22), (gu + gw * 0.72, y_gb + 2.65, 0.22), (gu, y_gb + 4.15, 0.22)], wall_mat)
    # Vertical trim ribs up the gable (7 ribs)
    for ri in range(7):
        ur = gu - gw + 0.36 + (2 * gw - 0.72) * ri / 6.0
        top_y = y_gb + (1.30 if abs(ur - gu) > gw * 0.70 else (2.55 if abs(ur - gu) > gw * 0.35 else 3.85))
        _emit_quad(sc, fr_f, ur - 0.085, ur + 0.085, y_gb + 0.10, top_y, 0.30, trim_mat)
    # Gable cornice bands (Cycle 5: extra layered mouldings, scroll volutes & attic windows)
    _emit_quad(sc, fr_f, gu - gw - 0.16, gu + gw + 0.16, y_gb + 1.30, y_gb + 1.48, 0.34, "SandstoneTrimDE")
    _emit_quad(sc, fr_f, gu - gw - 0.10, gu + gw + 0.10, y_gb + 0.96, y_gb + 1.06, 0.31, "WhiteTrimStuccoDE")
    _emit_quad(sc, fr_f, gu - gw * 0.72 - 0.14, gu + gw * 0.72 + 0.14, y_gb + 2.60, y_gb + 2.76, 0.34, "SandstoneTrimDE")
    _emit_quad(sc, fr_f, gu - gw * 0.72 - 0.08, gu + gw * 0.72 + 0.08, y_gb + 2.40, y_gb + 2.50, 0.30, "WhiteTrimStuccoDE")
    # Scroll volutes flanking the gable base + carved rosettes along tier 1
    for sgn_v in (-1.0, 1.0):
        uvx = gu + sgn_v * (gw - 0.22)
        _emit_quad(sc, fr_f, uvx - 0.26, uvx + 0.26, y_gb + 0.28, y_gb + 0.80, 0.36, "SandstoneTrimDE")
        _emit_quad(sc, fr_f, uvx - 0.15, uvx + 0.15, y_gb + 0.80, y_gb + 1.02, 0.38, "WhiteTrimStuccoDE")
        _emit_quad(sc, fr_f, uvx + sgn_v * 0.42 - 0.14, uvx + sgn_v * 0.42 + 0.14, y_gb + 0.42, y_gb + 0.70, 0.36, "SandstoneTrimDE")
        # small framed attic windows between gable ribs
        for sgn_w in (-1.0, 1.0):
            uw = gu + sgn_w * 1.095
            _emit_quad(sc, fr_f, uw - 0.24, uw + 0.24, y_gb + 0.34, y_gb + 1.12, 0.29, trim_mat)
            _emit_quad(sc, fr_f, uw - 0.19, uw + 0.19, y_gb + 0.40, y_gb + 1.06, 0.33, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
            _emit_quad(sc, fr_f, uw - 0.022, uw + 0.022, y_gb + 0.40, y_gb + 1.06, 0.355, "BrightSashDE")
            _emit_quad(sc, fr_f, uw - 0.28, uw + 0.28, y_gb + 1.12, y_gb + 1.20, 0.36, "SandstoneTrimDE")
    # Oculus round window + sculpted pediment cap
    _emit_quad(sc, fr_f, gu - 0.42, gu + 0.42, y_gb + 3.02, y_gb + 3.78, 0.28, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.95, 0.95))
    _emit_quad(sc, fr_f, gu - 0.58, gu + 0.58, y_gb + 3.80, y_gb + 3.98, 0.34, "SandstoneTrimDE")
    _emit_quad(sc, fr_f, gu - 0.70, gu + 0.70, y_gb + 3.98, y_gb + 4.09, 0.34, "WhiteTrimStuccoDE")
    _add_sloped_roof_pyramid(sc, *_face_pt(fr_f, gu, y_gb + 4.15, 0.35), 0.5, 0.5, 0.85, math.atan2(-fr_f["uz"], fr_f["ux"]), "SlateDarkRoofDE")

    # Front loggia-bay tall dormers (2) + rectangular windows on front
    for ud, dw, dh in ((Lf * 0.60, 1.5, 2.15), (Lf * 0.78, 1.5, 2.15)):
        _add_gaupe_on_face(sc, fr_f, ud, y_top + 1.25, dw, dh, 1.4, wall_mat, roof_mat)
    # Additional paired windows on front left bays already emitted by loop (bays-1 skipped)

    # Projecting octagonal corner turret with slate cupola at NE corner (facing Parkstrasse junction)
    # Corner between front edge and east edge: find outer ring vertex near (5168.2,-7127.1)
    best_v = min(range(len(ring)), key=lambda i: math.hypot(ring[i][0] - 5168.2, ring[i][1] + 7127.1))
    tvx, tvz = ring[best_v]
    # outward bisector direction from centroid
    ccx = sum(p[0] for p in ring) / len(ring); ccz = sum(p[1] for p in ring) / len(ring)
    bis_x, bis_z = tvx - ccx, tvz - ccz
    bl = math.hypot(bis_x, bis_z) or 1.0
    tcx = tvx + bis_x / bl * 0.85
    tcz = tvz + bis_z / bl * 0.85
    tg_y = min(sc.ground_y(tcx, tcz), bh.ground_y_min) - 0.15
    t_rad = 1.72
    t_y0 = y_plinth + 3.50 - 0.55
    t_y_top = y_top + 0.70
    lxt, lyt, lzt = sc.to_local(tcx, tg_y, tcz)
    sc.mesh.add_cylinder_world(lxt, lyt, lzt, lzt + (t_y_top - tg_y), t_rad, wall_mat, segs=8, cap_top=True, uv_scale=0.45)
    sc.mesh.add_cylinder_world(lxt, lyt, lzt + (t_y0 - tg_y) - 0.9, lzt + (t_y0 - tg_y), t_rad * 0.62, trim_mat, segs=8, cap_top=False, uv_scale=0.45)
    # Turret stone rings / cornices (Cycle 5: adds rusticated base drum + two intermediate belt courses)
    for cy_r, rr, hh in ((t_y0 - 0.15, t_rad + 0.20, 0.30), (y_top - 0.18, t_rad + 0.22, 0.34), (t_y_top, t_rad + 0.34, 0.38),
                         (y_plinth + 0.05, t_rad + 0.14, 0.46), (y_plinth + 3.42, t_rad + 0.10, 0.22),
                         (y_plinth + 6.92, t_rad + 0.10, 0.22), (y_plinth + 10.42, t_rad + 0.10, 0.22)):
        sc.mesh.add_cylinder_world(lxt, lyt, lzt + (cy_r - tg_y), lzt + (cy_r - tg_y + hh), rr, trim_mat if hh >= 0.3 else "SandstoneTrimDE", segs=8, cap_top=True, uv_scale=0.45)
    # Turret windows on 4 outward-facing octagon facets, floors 1..3
    for kf in range(8):
        ang = kf * (2.0 * math.pi / 8.0) + math.pi / 8.0
        wx_d, wz_d = math.cos(ang), math.sin(ang)
        # only facets facing outward (dot with bisector > 0.15)
        if wx_d * bis_x / bl + wz_d * bis_z / bl < 0.15:
            continue
        fx = tcx + wx_d * (t_rad + 0.03); fz = tcz + wz_d * (t_rad + 0.03)
        rx, rz = -wz_d, wx_d
        for fl in (1, 2, 3):
            wy0 = y_plinth + fl * 3.50 + 0.85
            wy1 = wy0 + (1.85 if fl < 3 else 1.55)
            ww2 = 0.62
            pts = [
                (fx - rx * ww2, wy0, fz - rz * ww2),
                (fx + rx * ww2, wy0, fz + rz * ww2),
                (fx + rx * ww2, wy1, fz + rz * ww2),
                (fx - rx * ww2, wy1, fz - rz * ww2),
            ]
            _emit_oriented_quad(sc, pts[0], pts[1], pts[2], pts[3], wx_d, wz_d, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
            # white frame mullion + sill
            _emit_oriented_quad(sc,
                (fx - rx * 0.04 + wx_d * 0.03, wy0, fz - rz * 0.04 + wz_d * 0.03),
                (fx + rx * 0.04 + wx_d * 0.03, wy0, fz + rz * 0.04 + wz_d * 0.03),
                (fx + rx * 0.04 + wx_d * 0.03, wy1, fz + rz * 0.04 + wz_d * 0.03),
                (fx - rx * 0.04 + wx_d * 0.03, wy1, fz - rz * 0.04 + wz_d * 0.03),
                wx_d, wz_d, frame_mat)
            _emit_oriented_quad(sc,
                (fx - rx * 0.74 + wx_d * 0.08, wy0 - 0.13, fz - rz * 0.74 + wz_d * 0.08),
                (fx + rx * 0.74 + wx_d * 0.08, wy0 - 0.13, fz + rz * 0.74 + wz_d * 0.08),
                (fx + rx * 0.74 + wx_d * 0.08, wy0 - 0.02, fz + rz * 0.74 + wz_d * 0.08),
                (fx - rx * 0.74 + wx_d * 0.08, wy0 - 0.02, fz - rz * 0.74 + wz_d * 0.08),
                wx_d, wz_d, trim_mat)
            # Cycle 5: carved lintel hood + pediment over each turret window
            _emit_oriented_quad(sc,
                (fx - rx * 0.78 + wx_d * 0.09, wy1 + 0.02, fz - rz * 0.78 + wz_d * 0.09),
                (fx + rx * 0.78 + wx_d * 0.09, wy1 + 0.02, fz + rz * 0.78 + wz_d * 0.09),
                (fx + rx * 0.78 + wx_d * 0.09, wy1 + 0.20, fz + rz * 0.78 + wz_d * 0.09),
                (fx - rx * 0.78 + wx_d * 0.09, wy1 + 0.20, fz - rz * 0.78 + wz_d * 0.09),
                wx_d, wz_d, trim_mat)
            _emit_oriented_quad(sc,
                (fx - rx * 0.42 + wx_d * 0.11, wy1 + 0.20, fz - rz * 0.42 + wz_d * 0.11),
                (fx + rx * 0.42 + wx_d * 0.11, wy1 + 0.20, fz + rz * 0.42 + wz_d * 0.11),
                (fx + rx * 0.42 + wx_d * 0.11, wy1 + 0.32, fz + rz * 0.42 + wz_d * 0.11),
                (fx - rx * 0.42 + wx_d * 0.11, wy1 + 0.32, fz - rz * 0.42 + wz_d * 0.11),
                wx_d, wz_d, "SandstoneTrimDE")
    # Octagonal slate cupola + decorative finial
    _add_sloped_roof_pyramid(sc, tcx, t_y_top + 0.38, tcz, t_rad + 0.28, t_rad + 0.28, 4.0, 0.0, "SlateDarkRoofDE")
    lxc, lyc, lzc = sc.to_local(tcx, t_y_top + 0.38, tcz)
    sc.mesh.add_cylinder_world(lxc, lyc, lzc + 3.8, lzc + 5.3, 0.06, "GoldFinialDE", segs=6, cap_top=True)
    _add_box_local_rot(sc, tcx, t_y_top + 0.38 + 5.05, tcz, 0.55, 0.09, 0.09, 0.0, "GoldFinialDE")
    sc.register_collision_box("ks015_parkstrasse43_turret", "structure", tcx, tcz, 3.4, 3.4, 0.0, tg_y, 22.0)

    # Roof chimneys (3 brick stacks with stone caps)
    y_ch = roof_start + roof_rise * 0.78
    for cxo, czo in ((-4.5, -1.5), (2.5, -2.5), (0.5, 3.5)):
        _add_box_local_rot(sc, ccx + cxo, (roof_start + y_ch) * 0.5 + 2.0, ccz + czo, 0.82, 2.9, 0.82, 0.08, "brick_red_de", uv_scale=0.5)
        _add_box_local_rot(sc, ccx + cxo, (roof_start + y_ch) * 0.5 + 3.50, ccz + czo, 1.02, 0.20, 1.02, 0.08, "SandstoneTrimDE", uv_scale=0.5)

    # Low front-yard hedge + wrought-iron fence along the sidewalk verge (north/Parkstrasse side)
    fence_pts = []
    for ix in range(0, 20):
        fx = 5148.8 + ix * 1.02
        fz = -7134.25 - 0.06 * (fx - 5158.0)
        pad_f = 0.25 if ix < 13 else 0.12
        if _clear_of_asphalt(sc, fx, fz, pad_f):
            fence_pts.append((fx, fz))
    if len(fence_pts) >= 2:
        # Cycle 5: stone terminal gate piers at both fence ends (close the turret-corner gap cleanly)
        for (gx, gz) in (fence_pts[0], fence_pts[-1]):
            gy_gp = sc.ground_y(gx, gz)
            _add_box_local_rot(sc, gx, gy_gp + 0.58, gz, 0.40, 1.42, 0.40, math.radians(-3.4), "SandstoneTrimDE", uv_scale=0.5)
            _add_box_local_rot(sc, gx, gy_gp + 1.34, gz, 0.48, 0.14, 0.48, math.radians(-3.4), "WhiteTrimStuccoDE", uv_scale=0.5)
        # fence segments: iron posts + rails + pickets
        for i in range(len(fence_pts) - 1):
            ax, az = fence_pts[i]; bx, bz = fence_pts[i + 1]
            gy_a = sc.ground_y(ax, az); gy_b = sc.ground_y(bx, bz)
            seg_l = math.hypot(bx - ax, bz - az)
            ang = math.atan2(-(bz - az), bx - ax)
            mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
            my = 0.5 * (gy_a + gy_b)
            # vertical iron post
            lx_p, ly_p, lz_p = sc.to_local(ax, min(gy_a, gy_b) - 0.25, az)
            sc.mesh.add_cylinder_world(lx_p, ly_p, lz_p, lz_p + 1.32, 0.032, "WroughtIronDE", segs=6, cap_top=True)
            # top & bottom rails
            _add_box_local_rot(sc, mx, my + 1.04, mz, seg_l, 0.055, 0.045, ang, "WroughtIronDE", uv_scale=0.5)
            _add_box_local_rot(sc, mx, my + 0.22, mz, seg_l, 0.045, 0.040, ang, "WroughtIronDE", uv_scale=0.5)
            # pickets (3 per meter = 2 between posts)
            for kp in (0.33, 0.67):
                px = ax + (bx - ax) * kp; pz = az + (bz - az) * kp
                gy_p = sc.ground_y(px, pz)
                lxp, lyp, lzp = sc.to_local(px, gy_p - 0.15, pz)
                sc.mesh.add_cylinder_world(lxp, lyp, lzp, lzp + 1.15, 0.018, "WroughtIronDE", segs=4, cap_top=True)
        # low privet hedge just inside the fence (organic alpha MASK clusters)
        hedge_line = [(fx, fz - 0.62) for (fx, fz) in fence_pts if _clear_of_asphalt(sc, fx, fz - 0.62, 0.35)]
        if len(hedge_line) >= 2:
            try:
                sc.add_hedge(hedge_line, height=0.82, width=0.62, style="privet_trimmed", seed=1543)
            except Exception as e:
                print("  P43 hedge warn:", e)
    # Small planted front yard lawn strips + two stone gateposts + native trees
    # Cycle 4: removed the two front-yard lindens that stood directly in front of the Parkstrasse 43 facade/turret
    # (blocking the hero sightline); one modest linden is kept at the far west garden edge only.
    for (tx, tz, sp, sc_s) in ((5148.8, -7132.3, "linden", 0.62),):
        if _clear_of_asphalt(sc, tx, tz, 0.9):
            try:
                sc.add_tree((tx, tz), species=sp, scale=sc_s, yaw_deg=(tx * 7.0) % 360.0)
            except Exception as e:
                print("  P43 tree warn:", e)


def _add_slope_dormer(sc: MapScene, fr: dict, u_c: float, width: float, height: float, depth: float, inset: float,
                      y_eave: float, roof_h: float, half_span: float, wall_mat: str, roof_mat: str) -> None:
    """Cycle 6: Gaupen dormer set INTO a pitched roof slope (hip/gable).  The front face stands `inset` m
    behind the wall plane and the body extends `depth` m further uphill, so the box is always solidly
    founded in the roof plane (the older outward-projection placement floated past the eave overhang)."""
    hw = width * 0.5
    yaw_b = math.atan2(-fr["uz"], fr["ux"])
    d_front = -inset
    d_center = d_front - depth * 0.5
    slope = roof_h / (half_span + 0.32)
    y_roof_front = (y_eave - 0.08) + slope * (inset + 0.32)
    y_bot = y_roof_front - 0.42
    y_top_b = y_bot + height
    yc = 0.5 * (y_bot + y_top_b)
    wx, _wy, wz = _face_pt(fr, u_c, yc, d_center)
    _add_box_local_rot(sc, wx, yc, wz, width, height, depth, yaw_b, wall_mat, uv_scale=0.4)
    # pitched slate cap pyramid flush with the dormer box head
    _add_sloped_roof_pyramid(sc, wx, y_top_b - 0.04, wz, hw + 0.14, depth * 0.5 + 0.14, 0.82, yaw_b, roof_mat)
    # projecting gable pediment + stone cornice on the dormer front
    gy0 = y_top_b - 0.04
    _emit_poly_face(sc, fr, [(u_c - hw - 0.08, gy0, d_front + 0.135), (u_c + hw + 0.08, gy0, d_front + 0.135),
                             (u_c, gy0 + 0.56, d_front + 0.135)], wall_mat)
    _emit_quad(sc, fr, u_c - hw - 0.16, u_c + hw + 0.16, gy0 - 0.11, gy0 + 0.01, d_front + 0.16, "SandstoneTrimDE")
    # white-framed crossbar window on the dormer front plane
    wu0, wu1 = u_c - hw + 0.20, u_c + hw - 0.20
    wy0, wy1 = y_bot + 0.46, y_top_b - 0.26
    _emit_quad(sc, fr, wu0 - 0.07, wu1 + 0.07, wy0 - 0.07, wy1 + 0.07, d_front + 0.022, "WhiteTrimStuccoDE")
    _emit_quad(sc, fr, wu0, wu1, wy0, wy1, d_front + 0.032, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
    _emit_quad(sc, fr, u_c - 0.038, u_c + 0.038, wy0, wy1, d_front + 0.044, "WhiteFrameDE")
    ym_w = 0.5 * (wy0 + wy1)
    _emit_quad(sc, fr, wu0, wu1, ym_w - 0.026, ym_w + 0.026, d_front + 0.044, "WhiteFrameDE")
    _emit_quad(sc, fr, wu0 - 0.14, wu1 + 0.14, wy0 - 0.16, wy0 - 0.06, d_front + 0.14, "SandstoneTrimDE")


def _add_gaupe_on_face(sc: MapScene, fr: dict, u_c: float, y_base: float, width: float, height: float, proj: float, wall_mat: str, roof_mat: str) -> None:
    """Tall roof dormer (Gaupe) on a roof slope above a facade edge: projecting stucco box, pedimented
    slate cap pyramid, and a bright white-framed window + sill emitted ON THE DORMER FRONT PLANE (Cycle 6 fix:
    previously the window sat at the wall plane, hidden inside the dormer box)."""
    hw = width * 0.5
    yaw_b = math.atan2(-fr["uz"], fr["ux"])
    wx, _wy, wz = _face_pt(fr, u_c, y_base + height * 0.5, proj * 0.5)
    _add_box_local_rot(sc, wx, y_base + height * 0.5, wz, width, height, proj, yaw_b, wall_mat, uv_scale=0.4)
    # roof cap prism (pyramid) over dormer
    _add_sloped_roof_pyramid(sc, wx, y_base + height - 0.06, wz, hw + 0.14, proj * 0.5 + 0.12, 0.85, yaw_b, roof_mat)
    # projecting gable pediment triangle + stone cornice on the dormer front
    gy0 = y_base + height - 0.06
    _emit_poly_face(sc, fr, [(u_c - hw - 0.10, gy0, proj + 0.135), (u_c + hw + 0.10, gy0, proj + 0.135),
                             (u_c, gy0 + 0.58, proj + 0.135)], wall_mat)
    _emit_quad(sc, fr, u_c - hw - 0.17, u_c + hw + 0.17, gy0 - 0.11, gy0 + 0.01, proj + 0.17, "SandstoneTrimDE")
    # window on the dormer front plane (white surround + glass + crossbars + projecting sill)
    wu0, wu1 = u_c - hw + 0.22, u_c + hw - 0.22
    wy0, wy1 = y_base + 0.44, y_base + height - 0.30
    _emit_quad(sc, fr, wu0 - 0.07, wu1 + 0.07, wy0 - 0.07, wy1 + 0.07, proj + 0.014, "WhiteTrimStuccoDE")
    _emit_quad(sc, fr, wu0, wu1, wy0, wy1, proj + 0.024, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
    _emit_quad(sc, fr, u_c - 0.038, u_c + 0.038, wy0, wy1, proj + 0.036, "WhiteFrameDE")
    ym_w = 0.5 * (wy0 + wy1)
    _emit_quad(sc, fr, wu0, wu1, ym_w - 0.026, ym_w + 0.026, proj + 0.036, "WhiteFrameDE")
    _emit_quad(sc, fr, wu0 - 0.14, wu1 + 0.14, wy0 - 0.16, wy0 - 0.06, proj + 0.14, "SandstoneTrimDE")


def _add_dormer_row(
    sc: MapScene,
    cx: float,
    cz: float,
    yaw_rad: float,
    L_long: float,
    W_short: float,
    y_eave: float,
    roof_h: float,
    count: int,
    wall_mat: str,
    primary_fr: dict,
) -> None:
    """Add 1-2 classic German roof dormers (Gaupe) on the street-facing roof slope with window + cap."""
    if count <= 0 or L_long < 7.5 or W_short < 5.5 or roof_h < 1.2:
        return
    ax, az = math.cos(yaw_rad), math.sin(yaw_rad)
    px, pz = -az, ax
    side = 1.0 if (primary_fr["nx"] * px + primary_fr["nz"] * pz) >= 0.0 else -1.0
    v = side * W_short * 0.25
    y_roof = y_eave + roof_h * 0.50
    yaw_b = -yaw_rad
    cap_mat = "roof_slate_de"
    for k in range(count):
        if count == 1:
            u = 0.0
        else:
            u = L_long * (-0.26 + 0.52 * k / float(count - 1))
        dx = cx + ax * u + px * v
        dz = cz + az * u + pz * v
        # Dormer body: buried bottom into roof slope, protruding out of slope
        _add_box_local_rot(sc, dx, y_roof + 0.28, dz, 1.22, 1.66, 1.32, yaw_b, wall_mat, uv_scale=0.4)
        # Dormer cap pyramid
        _add_sloped_roof_pyramid(sc, dx, y_roof + 1.08, dz, 0.80, 0.84, 0.58, yaw_b, cap_mat)
        # Front window facing outward across slope (Cycle 6: crisp white surround + crossbars + projecting sill on dormer front)
        nx, nz = px * side, pz * side
        rx, rz = -nz, nx
        wcx = dx + nx * 0.672
        wcz = dz + nz * 0.672
        wc_y = y_roof + 0.34
        hw, hh = 0.36, 0.42

        def _dorm_quad(r0_, r1_, y0_, y1_, off_, mat_, uv_rect=None):
            ox_, oz_ = wcx + nx * off_, wcz + nz * off_
            p_bl = (ox_ - rx * r0_, y0_, oz_ - rz * r0_)
            p_br = (ox_ + rx * r1_, y0_, oz_ + rz * r1_)
            p_tr = (ox_ + rx * r1_, y1_, oz_ + rz * r1_)
            p_tl = (ox_ - rx * r0_, y1_, oz_ - rz * r0_)
            _emit_oriented_quad(sc, p_bl, p_br, p_tr, p_tl, nx, nz, mat_, uv_rect=uv_rect)

        _dorm_quad(hw + 0.08, hw + 0.08, wc_y - hh - 0.08, wc_y + hh + 0.08, 0.004, "WhiteTrimStuccoDE")
        _dorm_quad(hw, hw, wc_y - hh, wc_y + hh, 0.014, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
        _dorm_quad(0.038, 0.038, wc_y - hh, wc_y + hh, 0.026, "WhiteFrameDE")
        _dorm_quad(hw, hw, wc_y - 0.026, wc_y + 0.026, 0.026, "WhiteFrameDE")
        # Small white frame sill
        _dorm_quad(hw + 0.12, hw + 0.12, wc_y - hh - 0.16, wc_y - hh - 0.06, 0.12, "SandstoneTrimDE")


def _drape_ring(sc: MapScene, cx: float, cz: float, r_in: float, r_out: float, lift: float, mat: str, segs: int = 32, skirt: bool = False, skirt_depth: float = 0.45) -> None:
    """Concentric terrain-draped paving ring/disc. Emits ring quads following FSB ground (±lift) and a buried outer skirt so it is an independently grounded component."""
    if r_out <= r_in + 0.02:
        return
    mesh = sc.mesh
    n = max(12, int(segs))
    rin_pts = []
    rout_pts = []
    for i in range(n):
        a = 2.0 * math.pi * i / n
        ca, sa = math.cos(a), math.sin(a)
        if r_in > 1e-3:
            xi, zi = cx + r_in * ca, cz + r_in * sa
            yi = sc.ground_y(xi, zi) + lift
            rin_pts.append((xi, yi, zi))
        xo, zo = cx + r_out * ca, cz + r_out * sa
        yo = sc.ground_y(xo, zo) + lift
        rout_pts.append((xo, yo, zo))
    if r_in <= 1e-3:
        cy = sc.ground_y(cx, cz) + lift
        c_loc = sc.to_local(cx, cy, cz)

        def up_tri(tri_pts_l):
            a, b, c = tri_pts_l
            e1 = (b[0] - a[0], b[1] - a[1])
            e2 = (c[0] - a[0], c[1] - a[1])
            if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
                return (a, b, c)
            return (a, c, b)

        for i in range(n):
            j = (i + 1) % n
            pl_i = sc.to_local(*rout_pts[i])
            pl_j = sc.to_local(*rout_pts[j])
            mesh.add_face([mesh.add_vert(*p) for p in up_tri([c_loc, pl_i, pl_j])], mat, smooth=False)
    else:
        for i in range(n):
            j = (i + 1) % n
            p00 = sc.to_local(*rin_pts[i]); p01 = sc.to_local(*rin_pts[j])
            p10 = sc.to_local(*rout_pts[i]); p11 = sc.to_local(*rout_pts[j])
            e1 = (p01[0] - p00[0], p01[1] - p00[1])
            e2 = (p11[0] - p00[0], p11[1] - p00[1])
            if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
                pts_l = [p00, p01, p11, p10]
            else:
                pts_l = [p00, p10, p11, p01]
            mesh.add_quad_auto_uv(pts_l[0], pts_l[1], pts_l[2], pts_l[3], mat, uv_scale=0.5)
    if skirt:
        # Outer buried ring skirt (down to below lowest ground at perimeter) grounds whole component
        y_bot = min(pt[1] for pt in rout_pts) - skirt_depth
        for i in range(n):
            j = (i + 1) % n
            pt_a = rout_pts[i]; pt_b = rout_pts[j]
            la = sc.to_local(pt_a[0], y_bot, pt_a[2])
            lb = sc.to_local(pt_b[0], y_bot, pt_b[2])
            ta = sc.to_local(*pt_a)
            tb = sc.to_local(*pt_b)
            e1 = (lb[0] - la[0], lb[1] - la[1])
            e2 = (tb[0] - la[0], tb[1] - la[1])
            # outward-facing (radial): just emit double-winding-safe auto quad
            mesh.add_quad_auto_uv(la, lb, tb, ta, mat, uv_scale=0.5)


def _drape_ray(sc: MapScene, cx: float, cz: float, ang: float, r0: float, r1: float, half_w0: float, half_w1: float, lift: float, mat: str, skirt_depth: float = 0.0) -> None:
    """Radial paving strip from r0 to r1 following ground, with buried inner+outer skirts."""
    if r1 <= r0 + 0.15:
        return
    ux, uz = math.cos(ang), math.sin(ang)
    px, pz = -uz, ux
    n_seg = max(1, int(math.ceil((r1 - r0) / 1.4)))
    mesh = sc.mesh
    left = []
    right = []
    for k in range(n_seg + 1):
        t = k / float(n_seg)
        r = r0 + (r1 - r0) * t
        hw = half_w0 + (half_w1 - half_w0) * t
        xl, zl = cx + ux * r - px * hw, cz + uz * r - pz * hw
        xr, zr = cx + ux * r + px * hw, cz + uz * r + pz * hw
        left.append((xl, sc.ground_y(xl, zl) + lift, zl))
        right.append((xr, sc.ground_y(xr, zr) + lift, zr))
    for k in range(n_seg):
        p00 = sc.to_local(*left[k]); p01 = sc.to_local(*left[k + 1])
        p10 = sc.to_local(*right[k]); p11 = sc.to_local(*right[k + 1])
        e1 = (p01[0] - p00[0], p01[1] - p00[1])
        e2 = (p11[0] - p00[0], p11[1] - p00[1])
        if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
            pts_l = [p00, p01, p11, p10]
        else:
            pts_l = [p00, p10, p11, p01]
        mesh.add_quad_auto_uv(pts_l[0], pts_l[1], pts_l[2], pts_l[3], mat, uv_scale=0.5)
    if skirt_depth > 0.0:
        # outer end skirt
        lt = left[-1]; rt = right[-1]
        yb = min(lt[1], rt[1]) - skirt_depth
        la = sc.to_local(lt[0], yb, lt[2]); ra = sc.to_local(rt[0], yb, rt[2])
        tl = sc.to_local(*lt); tr = sc.to_local(*rt)
        mesh.add_quad_auto_uv(la, ra, tr, tl, mat, uv_scale=0.5)
        # side skirts along both sides (thin walls buried to yb) so it's rooted along whole length
        yb_all = min(min(p[1] for p in left), min(p[1] for p in right)) - skirt_depth
        for side_pts in (left, right):
            for k in range(n_seg):
                a = side_pts[k]; b = side_pts[k + 1]
                la = sc.to_local(a[0], yb_all, a[2]); lb = sc.to_local(b[0], yb_all, b[2])
                ta = sc.to_local(*a); tb = sc.to_local(*b)
                mesh.add_quad_auto_uv(la, lb, tb, ta, mat, uv_scale=0.5)


def _drape_arc(sc: MapScene, cx: float, cz: float, r_in: float, r_out: float, a0_deg: float, a1_deg: float, lift: float, mat: str, step_deg: float = 4.5, skirt_depth: float = 0.0) -> None:
    """Curved radial fan band segment draped on terrain at radius r_in..r_out, with outer skirt."""
    mesh = sc.mesh
    n = max(2, int(abs(a1_deg - a0_deg) / step_deg))
    outer = []
    inner = []
    for k in range(n + 1):
        a = math.radians(a0_deg + (a1_deg - a0_deg) * k / n)
        xi, zi = cx + r_in * math.cos(a), cz + r_in * math.sin(a)
        xo, zo = cx + r_out * math.cos(a), cz + r_out * math.sin(a)
        inner.append((xi, sc.ground_y(xi, zi) + lift, zi))
        outer.append((xo, sc.ground_y(xo, zo) + lift, zo))
    for k in range(n):
        pts = [inner[k], inner[k + 1], outer[k + 1], outer[k]]
        lp = [sc.to_local(*p) for p in pts]
        e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1])
        e2 = (lp[2][0] - lp[0][0], lp[2][1] - lp[0][1])
        if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
            pl = [lp[0], lp[1], lp[2], lp[3]]
        else:
            pl = [lp[0], lp[3], lp[2], lp[1]]
        mesh.add_quad_auto_uv(pl[0], pl[1], pl[2], pl[3], mat, uv_scale=0.5)
    if skirt_depth > 0.0:
        yb = min(p[1] for p in outer) - skirt_depth
        for k in range(n):
            a = outer[k]; b = outer[k + 1]
            la = sc.to_local(a[0], yb, a[2]); lb = sc.to_local(b[0], yb, b[2])
            ta = sc.to_local(*a); tb = sc.to_local(*b)
            mesh.add_quad_auto_uv(la, lb, tb, ta, mat, uv_scale=0.5)


def _drape_step_ring(sc: MapScene, cx: float, cz: float, r_in: float, r_out: float, lift: float, mat: str, segs: int = 40,
                     riser_mat: str | None = None, riser_h: float = 0.14, skirt_depth: float = 0.0) -> None:
    """Raised terrain-draped terrace ring with a vertical granite riser around its outer edge (crisp 3D relief) and optional buried skirt."""
    if r_out <= r_in + 0.02:
        return
    mesh = sc.mesh
    n = max(12, int(segs))
    rin_pts = []
    rout_pts = []
    for i in range(n):
        a = 2.0 * math.pi * i / n
        ca, sa = math.cos(a), math.sin(a)
        if r_in > 1e-3:
            xi, zi = cx + r_in * ca, cz + r_in * sa
            rin_pts.append((xi, sc.ground_y(xi, zi) + lift, zi))
        xo, zo = cx + r_out * ca, cz + r_out * sa
        rout_pts.append((xo, sc.ground_y(xo, zo) + lift, zo))
    if r_in <= 1e-3:
        cy = sc.ground_y(cx, cz) + lift
        c_loc = sc.to_local(cx, cy, cz)
        for i in range(n):
            j = (i + 1) % n
            pl_i = sc.to_local(*rout_pts[i])
            pl_j = sc.to_local(*rout_pts[j])
            e1 = (pl_i[0] - c_loc[0], pl_i[1] - c_loc[1])
            e2 = (pl_j[0] - c_loc[0], pl_j[1] - c_loc[1])
            if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
                tri = [c_loc, pl_i, pl_j]
            else:
                tri = [c_loc, pl_j, pl_i]
            mesh.add_face([mesh.add_vert(*p) for p in tri], mat, smooth=False)
    else:
        for i in range(n):
            j = (i + 1) % n
            p00 = sc.to_local(*rin_pts[i]); p01 = sc.to_local(*rin_pts[j])
            p10 = sc.to_local(*rout_pts[i]); p11 = sc.to_local(*rout_pts[j])
            e1 = (p01[0] - p00[0], p01[1] - p00[1])
            e2 = (p11[0] - p00[0], p11[1] - p00[1])
            if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
                pts_l = [p00, p01, p11, p10]
            else:
                pts_l = [p00, p10, p11, p01]
            mesh.add_quad_auto_uv(pts_l[0], pts_l[1], pts_l[2], pts_l[3], mat, uv_scale=0.5)
    # Outer vertical granite riser (from terrace top down below local ground so the step is visible and grounded)
    rm = riser_mat or mat
    for i in range(n):
        j = (i + 1) % n
        a_top = rout_pts[i]; b_top = rout_pts[j]
        a_bot = (a_top[0], min(a_top[1] - riser_h, sc.ground_y(a_top[0], a_top[2]) - 0.12), a_top[2])
        b_bot = (b_top[0], min(b_top[1] - riser_h, sc.ground_y(b_top[0], b_top[2]) - 0.12), b_top[2])
        ma = 0.5 * (a_top[0] + b_top[0]); mz = 0.5 * (a_top[2] + b_top[2])
        onx, onz = ma - cx, mz - cz
        ol = math.hypot(onx, onz) or 1.0
        _emit_oriented_quad(sc, a_bot, b_bot, b_top, a_top, onx / ol, onz / ol, rm, uv_scale=0.6)
    if skirt_depth > 0.0:
        y_bot = min(pt[1] for pt in rout_pts) - skirt_depth
        for i in range(n):
            j = (i + 1) % n
            pt_a = rout_pts[i]; pt_b = rout_pts[j]
            la = sc.to_local(pt_a[0], y_bot, pt_a[2])
            lb = sc.to_local(pt_b[0], y_bot, pt_b[2])
            ta = sc.to_local(*pt_a)
            tb = sc.to_local(*pt_b)
            mesh.add_quad_auto_uv(la, lb, tb, ta, rm, uv_scale=0.5)


def _add_tram_platform(sc: MapScene, cx: float, cz: float, yaw_deg: float, L: float, W: float) -> float:
    """Grounded raised Kassel tram stop platform with granite curb rim, paving & yellow tactile strips. Returns top_y."""
    r = math.radians(yaw_deg)
    c, s = math.cos(r), math.sin(r)
    hl, hw = L * 0.5, W * 0.5

    def wpt(u, v, y):
        return (cx + u * c + v * s, y, cz - u * s + v * c)

    def loc_pt(u, v, y):
        return sc.to_local(*wpt(u, v, y))

    # Sample ground under platform
    ys = []
    for iu in range(-2, 3):
        for iv in (-1, 0, 1):
            px, _py, pz = wpt(iu * hl * 0.5, iv * hw, 0.0)
            ys.append(sc.ground_y(px, pz))
    gy_max = max(ys)
    gy_min = min(ys)
    y_top = gy_max + 0.20
    y_bot = gy_min - 0.55
    mesh = sc.mesh

    def add_quad_w(pts_w, mat, uv_scale=0.5, force_up=False):
        lp = [sc.to_local(*p) for p in pts_w]
        if force_up:
            e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1])
            e2 = (lp[2][0] - lp[0][0], lp[2][1] - lp[0][1])
            if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
                lp = [lp[0], lp[3], lp[2], lp[1]]
        mesh.add_quad_auto_uv(lp[0], lp[1], lp[2], lp[3], mat, uv_scale=uv_scale)

    # Top slab (concrete_block_de)
    add_quad_w([wpt(-hl, -hw, y_top), wpt(hl, -hw, y_top), wpt(hl, hw, y_top), wpt(-hl, hw, y_top)], "concrete_block_de", 0.5, force_up=True)
    # Granite rim strips around top perimeter (0.22m wide)
    rw = 0.22
    for va, vb in ((-hw, -hw + rw), (hw - rw, hw)):
        add_quad_w([wpt(-hl, va, y_top + 0.012), wpt(hl, va, y_top + 0.012), wpt(hl, vb, y_top + 0.012), wpt(-hl, vb, y_top + 0.012)], "BordsteinGranitDE", 0.5, force_up=True)
    for ua, ub in ((-hl, -hl + rw), (hl - rw, hl)):
        add_quad_w([wpt(ua, -hw + rw, y_top + 0.012), wpt(ub, -hw + rw, y_top + 0.012), wpt(ub, hw - rw, y_top + 0.012), wpt(ua, hw - rw, y_top + 0.012)], "BordsteinGranitDE", 0.5, force_up=True)
    # Yellow tactile guidance strips along both long edges (inside the rim)
    tb0, tb1 = hw - 0.58, hw - 0.26
    for va, vb in ((-tb1, -tb0), (tb0, tb1)):
        add_quad_w([wpt(-hl + 0.7, va, y_top + 0.022), wpt(hl - 0.7, va, y_top + 0.022), wpt(hl - 0.7, vb, y_top + 0.022), wpt(-hl + 0.7, vb, y_top + 0.022)], "TactileYellowDE", 0.6, force_up=True)
    # Platform-end warning tactile fields
    for ua, ub in ((-hl + 0.35, -hl + 0.95), (hl - 0.95, hl - 0.35)):
        add_quad_w([wpt(ua, -hw + 0.40, y_top + 0.022), wpt(ub, -hw + 0.40, y_top + 0.022), wpt(ub, hw - 0.40, y_top + 0.022), wpt(ua, hw - 0.40, y_top + 0.022)], "TactileYellowDE", 0.6, force_up=True)
    # White safety line inset 0.86 m from long edges
    wb0, wb1 = hw - 0.94, hw - 0.82
    for va, vb in ((-wb1, -wb0), (wb0, wb1)):
        add_quad_w([wpt(-hl + 1.2, va, y_top + 0.020), wpt(hl - 1.2, va, y_top + 0.020), wpt(hl - 1.2, vb, y_top + 0.020), wpt(-hl + 1.2, vb, y_top + 0.020)], "PavingCreamDE", 0.6, force_up=True)
    # Granite curb risers (vertical skirts around perimeter, buried -0.55)
    for (u0, v0), (u1, v1), (nnx, nnz) in (
        ((-hl, -hw), (hl, -hw), (0.0, -1.0)),
        ((hl, hw), (-hl, hw), (0.0, 1.0)),
        ((-hl, hw), (-hl, -hw), (-1.0, 0.0)),
        ((hl, -hw), (hl, hw), (1.0, 0.0)),
    ):
        # world outward normal via rotation of local axis: local +X -> (c,-s), local +Z(v) -> (s,c)?
        # wpt(u,v): wx = cx + u*c + v*s ; wz = cz - u*s + v*c => v-dir world = (s, c), u-dir world = (c, -s)
        out_wx = nnx * c + nnz * s
        out_wz = -nnx * s + nnz * c
        p_a_b = wpt(u0, v0, y_bot)
        p_b_b = wpt(u1, v1, y_bot)
        p_a_t = wpt(u0, v0, y_top + 0.012)
        p_b_t = wpt(u1, v1, y_top + 0.012)
        _emit_oriented_quad(sc, p_a_b, p_b_b, p_b_t, p_a_t, out_wx, out_wz, "BordsteinGranitDE", uv_scale=0.6)
    # Platform end sloped ramps (2.2 m long downward wedge from top slab to ground at each end)
    ramp_len = 2.15
    y_end = min(sc.ground_y(*wpt(-hl - ramp_len, 0, 0)[::2]) if False else gy_min + 0.12, y_top - 0.10)
    for end_sign in (-1.0, 1.0):
        u0 = end_sign * hl
        u1 = end_sign * (hl + ramp_len)
        # top sloped paved ramp
        add_quad_w([wpt(u0, -hw + rw, y_top + 0.004), wpt(u0, hw - rw, y_top + 0.004),
                    wpt(u1, hw - rw, y_end), wpt(u1, -hw + rw, y_end)], "concrete_block_de", 0.5, force_up=True)
        # yellow tactile warning strip on ramp top edge
        add_quad_w([wpt(u0 + end_sign * 0.12, -hw + 0.40, y_top + 0.014), wpt(u0 + end_sign * 0.12, hw - 0.40, y_top + 0.014),
                    wpt(u0 + end_sign * 0.55, hw - 0.40, y_top - 0.055), wpt(u0 + end_sign * 0.55, -hw + 0.40, y_top - 0.055)], "TactileYellowDE", 0.6, force_up=True)
        # side wedge skirts (buried)
        for v_side, nnz in ((-hw, -1.0), (hw, 1.0)):
            out_wx = nnz * s
            out_wz = nnz * c
            _emit_oriented_quad(sc,
                wpt(u0, v_side, y_bot), wpt(u1, v_side, y_bot),
                wpt(u1, v_side, y_end + 0.01), wpt(u0, v_side, y_top + 0.01),
                out_wx, out_wz, "BordsteinGranitDE", uv_scale=0.6)
    # Platform end edge safety stripe (white/yellow reflective edge line along long kerb edges)
    es0, es1 = hw - 0.11, hw - 0.035
    for va, vb in ((-es1, -es0), (es0, es1)):
        add_quad_w([wpt(-hl + 0.25, va, y_top + 0.028), wpt(hl - 0.25, va, y_top + 0.028),
                    wpt(hl - 0.25, vb, y_top + 0.028), wpt(-hl + 0.25, vb, y_top + 0.028)], "TactileYellowDE", 0.6, force_up=True)
    # Metallic platform number plates mounted on slim posts at each end
    for end_sign in (-1.0, 1.0):
        pu, pv = end_sign * (hl - 0.72), hw - 0.42
        px_w, _py, pz_w = wpt(pu, pv, y_top)
        lx_p, ly_p, lz_p = sc.to_local(px_w, y_top - 0.10, pz_w)
        sc.mesh.add_cylinder_world(lx_p, ly_p, lz_p, lz_p + 2.32, 0.032, "GalvSteelDE", segs=6, cap_top=True)
        # plate face normal facing +u direction along platform
        n_ux, n_uz = end_sign * c, -end_sign * s
        rx_w, rz_w = -n_uz, n_ux
        hw_p, hh_p = 0.24, 0.27
        cy_p = y_top + 2.02
        p_bl = (px_w - rx_w * hw_p, cy_p - hh_p, pz_w - rz_w * hw_p)
        p_br = (px_w + rx_w * hw_p, cy_p - hh_p, pz_w + rz_w * hw_p)
        p_tr = (px_w + rx_w * hw_p, cy_p + hh_p, pz_w + rz_w * hw_p)
        p_tl = (px_w - rx_w * hw_p, cy_p + hh_p, pz_w - rz_w * hw_p)
        atlas_k = getattr(sc, "_ks_shop_atlas", None)
        if atlas_k:
            _emit_oriented_quad(sc, p_bl, p_br, p_tr, p_tl, n_ux, n_uz, atlas_k, uv_rect=_shop_atlas_uv(16 if end_sign < 0 else 17))
            _emit_oriented_quad(sc, p_bl, p_br, p_tr, p_tl, -n_ux, -n_uz, atlas_k, uv_rect=_shop_atlas_uv(16 if end_sign < 0 else 17))
    # Platform collision box (raised slab only, not ramps)
    try:
        sc.register_collision_box(f"tram_platform_{int(round(cx))}_{int(round(cz))}", "structure", cx, cz, L, W, yaw_deg, y_top - 0.20, 0.25)
    except Exception:
        pass
    return y_top


def _add_ticket_machine(sc: MapScene, wx: float, wz: float, yaw_deg: float, base_y: float) -> bool:
    """Kassel KVG/NVV ticket vending machine: dark anodized cabinet, screen, keypad, coin slot, blue header."""
    if not _clear_of_asphalt(sc, wx, wz, 0.42):
        return False
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    def lpt(lx, ly, lz):
        return sc.to_local(wx + lx * c + ly * s, base_y + lz, wz - lx * s + ly * c)
    # Cabinet (0.62 W x 1.72 H x 0.34 D)
    hw, hd, hh = 0.31, 0.17, 1.72
    bw, bd = hw, hd
    z0, z1 = -0.20, 1.35
    # faces: front (+lx direction = facing vector), back, sides, top
    fx_a = lpt(hd, -bw, z0); fx_b = lpt(hd, bw, z0); fx_c = lpt(hd, bw, z1); fx_d = lpt(hd, -bw, z1)
    # oriented normals
    nx_f, nz_f = c, -s
    _emit_oriented_quad(sc, (wx + hd * nx_f - s * bw, base_y + z0, wz + hd * nz_f - c * bw),
                        (wx + hd * nx_f + s * bw, base_y + z0, wz + hd * nz_f + c * bw),
                        (wx + hd * nx_f + s * bw, base_y + z1, wz + hd * nz_f + c * bw),
                        (wx + hd * nx_f - s * bw, base_y + z1, wz + hd * nz_f - c * bw),
                        nx_f, nz_f, "AnodizedMullionDE")
    _emit_oriented_quad(sc, (wx - hd * nx_f - s * bw, base_y + z0, wz - hd * nz_f - c * bw),
                        (wx - hd * nx_f + s * bw, base_y + z0, wz - hd * nz_f + c * bw),
                        (wx - hd * nx_f + s * bw, base_y + z1, wz - hd * nz_f + c * bw),
                        (wx - hd * nx_f - s * bw, base_y + z1, wz - hd * nz_f - c * bw),
                        -nx_f, -nz_f, "AnodizedMullionDE")
    for side in (-1.0, 1.0):
        px = wx + (-s) * side * bw
        pz = wz + (-c) * side * bw
        nx_s, nz_s = -s * side, -c * side
        _emit_oriented_quad(sc, (px - nx_f * hd, base_y + z0, pz - nz_f * hd),
                            (px + nx_f * hd, base_y + z0, pz + nz_f * hd),
                            (px + nx_f * hd, base_y + z1, pz + nz_f * hd),
                            (px - nx_f * hd, base_y + z1, pz - nz_f * hd),
                            nx_s, nz_s, "AnodizedMullionDE")
    # Top cap
    sc.mesh.add_quad_auto_uv(
        sc.to_local(wx + hd * nx_f - s * bw, base_y + z1, wz + hd * nz_f - c * bw),
        sc.to_local(wx + hd * nx_f + s * bw, base_y + z1, wz + hd * nz_f + c * bw),
        sc.to_local(wx - hd * nx_f + s * bw, base_y + z1, wz - hd * nz_f + c * bw),
        sc.to_local(wx - hd * nx_f - s * bw, base_y + z1, wz - hd * nz_f - c * bw),
        "AnodizedMullionDE", uv_scale=0.5, force_up=True)
    # Front screen (warm), keypad, slot, KVG blue header band with atlas sign
    def fquad(u0, u1, y0, y1, d, mat, uv_rect=None):
        px = wx + (hd + d) * nx_f
        pz = wz + (hd + d) * nz_f
        p_bl = (px - s * u0, base_y + y0, pz - c * u0)
        p_br = (px - s * u1, base_y + y0, pz - c * u1)
        p_tr = (px - s * u1, base_y + y1, pz - c * u1)
        p_tl = (px - s * u0, base_y + y1, pz - c * u0)
        _emit_oriented_quad(sc, p_bl, p_br, p_tr, p_tl, nx_f, nz_f, mat, uv_rect=uv_rect)
    fquad(-0.21, 0.02, 0.92, 1.26, 0.012, "WarmLitWindowDE")
    fquad(0.08, 0.23, 0.92, 1.26, 0.014, "DarkMetalFrameDE")
    for ky in range(4):
        for kx in range(3):
            fquad(0.095 + kx * 0.045, 0.095 + kx * 0.045 + 0.032, 0.96 + ky * 0.07, 0.96 + ky * 0.07 + 0.045, 0.02, "GalvSteelDE")
    fquad(-0.21, 0.23, 0.55, 0.80, 0.012, "DarkMetalFrameDE")
    fquad(-0.21, 0.23, 1.36, 1.50, 0.02, "KvgBlueDE")
    atlas_k = getattr(sc, "_ks_shop_atlas", None)
    if atlas_k:
        fquad(-0.20, 0.22, 1.375, 1.485, 0.032, atlas_k, uv_rect=_shop_atlas_uv(19))
    sc.register_collision_box(f"ticket_machine_{int(round(wx))}_{int(round(wz))}", "prop", wx, wz, 0.42, 0.70, yaw_deg, base_y, 1.6)
    return True


def _add_rm_cycle_band(sc: MapScene, p0, p1, width: float = 1.9) -> None:
    """Brick-red cycle crossing band (RM decal, +0.020 m above live asphalt) adjacent to zebra crossing."""
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 2.0:
        return
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    W = float(width)
    n_u = max(3, int(math.ceil(L / 1.6)))
    n_v = max(1, int(round(W / 0.85)))
    mesh = sc.mesh

    def road_y(wx, wz):
        try:
            return float(sc.fsb.surface_y(wx, wz, mode="road"))
        except Exception:
            return float(sc.road_y(wx, wz))

    for iu in range(n_u):
        ua, ub = L * iu / n_u, L * (iu + 1) / n_u
        for iv in range(n_v):
            va = -W * 0.5 + W * iv / n_v
            vb = va + W / n_v
            wp = [
                (x0 + ux * ua + vx * va, z0 + uz * ua + vz * va),
                (x0 + ux * ua + vx * vb, z0 + uz * ua + vz * vb),
                (x0 + ux * ub + vx * vb, z0 + uz * ub + vz * vb),
                (x0 + ux * ub + vx * va, z0 + uz * ub + vz * va),
            ]
            mcx = sum(q[0] for q in wp) * 0.25
            mcz = sum(q[1] for q in wp) * 0.25
            if not sc.is_asphalt(mcx, mcz):
                continue
            c_ry = road_y(mcx, mcz)
            lp = []
            for wx, wz in wp:
                ry = road_y(wx, wz) if sc.is_asphalt(wx, wz) else c_ry
                lp.append(sc.to_local(wx, ry + 0.020, wz))
            e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1])
            e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1])
            if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
                lp = [lp[0], lp[3], lp[2], lp[1]]
            idxs = [mesh.add_vert(*p) for p in lp]
            mesh.add_face(idxs, "RM_CycleRedBandDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
    # White edge dashes along both sides of the red band
    for iv_side in (-0.5, 0.5):
        va = iv_side * W
        eu = 0.9
        for iu in range(n_u):
            ua = L * iu / n_u + 0.15
            ub = L * (iu + 1) / n_u - 0.15
            if ub - ua < 0.4:
                continue
            n_sub = 1
            wp = [
                (x0 + ux * ua + vx * (va - 0.06), z0 + uz * ua + vz * (va - 0.06)),
                (x0 + ux * ua + vx * (va + 0.06), z0 + uz * ua + vz * (va + 0.06)),
                (x0 + ux * ub + vx * (va + 0.06), z0 + uz * ub + vz * (va + 0.06)),
                (x0 + ux * ub + vx * (va - 0.06), z0 + uz * ub + vz * (va - 0.06)),
            ]
            mcx = sum(q[0] for q in wp) * 0.25
            mcz = sum(q[1] for q in wp) * 0.25
            if not sc.is_asphalt(mcx, mcz):
                continue
            c_ry = road_y(mcx, mcz)
            lp = [sc.to_local(wx, (road_y(wx, wz) if sc.is_asphalt(wx, wz) else c_ry) + 0.022, wz) for wx, wz in wp]
            e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1])
            e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1])
            if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
                lp = [lp[0], lp[3], lp[2], lp[1]]
            mesh.add_face([mesh.add_vert(*p) for p in lp], "RM_WhiteStripeDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)


def _horiz_asph_edge_z(sc: MapScene, x: float, z_guess: float, half_scan: float = 15.0):
    """Find asphalt band edges (z_south, z_north) along a roughly E-W street at column x near z_guess."""
    if not sc.is_asphalt(x, z_guess):
        found = None
        d = 0.5
        while d <= half_scan and found is None:
            if sc.is_asphalt(x, z_guess + d):
                found = z_guess + d
            elif sc.is_asphalt(x, z_guess - d):
                found = z_guess - d
            d += 0.5
        if found is None:
            return None, None
        zc = found
    else:
        zc = z_guess
    # Ensure we are inside the widest contiguous asphalt band near zc: expand both ways
    z_south = zc
    steps = 0
    while steps < 80 and sc.is_asphalt(x, z_south + 0.25):
        z_south += 0.25
        steps += 1
    z_north = zc
    steps = 0
    while steps < 80 and sc.is_asphalt(x, z_north - 0.25):
        z_north -= 0.25
        steps += 1
    if z_south - z_north < 3.0:
        return None, None
    return z_south, z_north


def _try_horiz_sidewalk(sc: MapScene, xa: float, xb: float, z_guess: float, side: int, width: float = 1.85, z_slope: float = 0.0, x_ref: float | None = None) -> bool:
    """Trace an E-W (optionally sloped) street edge and emit a smooth linear-grade curb + sidewalk strip.
    If the full span grade fails, automatically splits into shorter segments (keeps curb step <=0.04 m)."""
    xr = float(x_ref if x_ref is not None else 0.5 * (xa + xb))

    def _try_span(a: float, b: float) -> bool:
        for eoff in (0.85, 1.1, 1.4, 1.8, 2.2, 2.6):
            pts = []
            n = max(2, int(round((b - a) / 18.0)))
            ok = True
            for i in range(n + 1):
                x = a + (b - a) * i / float(n)
                zg = z_guess + z_slope * (x - xr)
                z_s, z_n = _horiz_asph_edge_z(sc, x, zg)
                if z_s is None:
                    ok = False
                    break
                z_edge = z_s if side > 0 else z_n
                pts.append((round(x, 1), round(z_edge + side * eoff, 1)))
            if not ok or len(pts) < 2:
                continue
            try:
                if _add_linear_curb_walk(sc, pts, side, width=width, curb_h=0.145):
                    return True
            except Exception as e:
                print("  horiz sidewalk warn:", e)
        return False

    if _try_span(xa, xb):
        return True
    # Split into 2-5 shorter segments; each is an independent linear-grade component
    for nseg in (2, 3, 4, 5):
        if (xb - xa) / nseg < 10.0:
            continue
        ok_all = True
        for k in range(nseg):
            sa = xa + (xb - xa) * k / float(nseg)
            sb = xa + (xb - xa) * (k + 1) / float(nseg)
            if not _try_span(sa, sb):
                ok_all = False
                break
        if ok_all:
            return True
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
        u = dx * c + dz * s
        v = -dx * s + dz * c
        if abs(u) < r["L"] * 0.5 + margin and abs(v) < r["W"] * 0.5 + margin:
            return False
    return True


# ==============================================================================
# German shop signage atlas (1 shared crisp texture per GLB for generic shops)
# ==============================================================================

SHOP_ATLAS_NAMES = [
    "FRISEUR", "BAECKEREI", "APOTHEKE", "OPTIK",
    "MODE", "KIOSK", "CAFE", "IMMOBILIEN",
    "BUCHHANDLUNG", "FLEISCHEREI", "RESTAURANT", "WEIN",
    "FUSSPSPFLEGE", "REINIGUNG", "TEE", "BACKSHOP",
]
_SHOP_ATLAS_PATH = os.path.join(_TEX_OPT_DIR, "ks015_shop_signs_atlas.jpg")


def _ensure_shop_atlas() -> str:
    """Generate 4x5 crisp German shop sign atlas (baseline SOF0 JPEG) once."""
    if os.path.exists(_SHOP_ATLAS_PATH):
        return _SHOP_ATLAS_PATH
    os.makedirs(_TEX_OPT_DIR, exist_ok=True)
    from PIL import Image as _PI, ImageDraw as _PD, ImageFont as _PF
    cw, ch = 256, 96
    cols, rows = 4, 5
    W, H = cw * cols, ch * rows
    palette = [((28, 36, 46), (246, 244, 236)), ((74, 24, 24), (250, 236, 208)),
               ((20, 58, 40), (246, 244, 232)), ((26, 40, 78), (248, 240, 222)),
               ((86, 52, 18), (252, 244, 220)), ((48, 24, 52), (248, 234, 244)),
               ((16, 72, 86), (244, 248, 248)), ((120, 34, 26), (254, 240, 204))]
    names = ["FRISEUR", "BAECKEREI", "APOTHEKE", "OPTIK", "MODE", "KIOSK", "CAFE", "IMMOBILIEN",
             "BUCHHANDLUNG", "FLEISCHEREI", "RESTAURANT", "WEIN", "KOSMETIK", "REINIGUNG", "TEE", "BACKSHOP",
             "STEIG 1", "STEIG 2", "STEIG Q", "FAHRKARTEN"]
    im = _PI.new("RGB", (W, H), (30, 32, 36))
    dr = _PD.Draw(im)
    font_paths = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                  "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]
    fp = next((p for p in font_paths if os.path.exists(p)), None)
    for i, nm in enumerate(names):
        col, row = i % cols, i // cols
        x0, y0 = col * cw, row * ch
        bg, fg = palette[i % len(palette)]
        if i == 16:
            bg, fg = (14, 62, 132), (246, 244, 238)
        elif i == 17:
            bg, fg = (14, 62, 132), (246, 244, 238)
        elif i == 18:
            bg, fg = (14, 62, 132), (246, 244, 238)
        elif i == 19:
            bg, fg = (30, 104, 58), (246, 244, 238)
        dr.rectangle([x0 + 2, y0 + 2, x0 + cw - 3, y0 + ch - 3], fill=bg)
        dr.rectangle([x0 + 6, y0 + 6, x0 + cw - 7, y0 + ch - 7], outline=fg, width=3)
        fs = 36 if len(nm) <= 10 else (30 if len(nm) <= 12 else 24)
        try:
            font = _PF.truetype(fp, fs) if fp else _PF.load_default()
        except Exception:
            font = _PF.load_default()
        bb = dr.textbbox((0, 0), nm, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        dr.text((x0 + (cw - tw) * 0.5 - bb[0], y0 + (ch - th) * 0.5 - bb[1]), nm, font=font, fill=fg)
    im.save(_SHOP_ATLAS_PATH, format="JPEG", quality=86, optimize=True, progressive=False)
    return _SHOP_ATLAS_PATH


def _shop_atlas_uv(index: int) -> tuple[float, float, float, float]:
    """UV rect (u0, v0, u1, v1) for cell `index` in the 4x5 shop sign atlas (v=0 bottom)."""
    i = int(index) % 20
    cols, rows = 4, 5
    col, row = i % cols, i // cols
    u0, u1 = col / cols, (col + 1) / cols
    v1 = 1.0 - row / rows
    v0 = 1.0 - (row + 1) / rows
    return (u0 + 0.004, v0 + 0.010, u1 - 0.004, v1 - 0.010)


def _bind_shop_atlas(sc: MapScene) -> None:
    path = _ensure_shop_atlas()
    try:
        sc.mat_bank._proc_files["ShopSign_KS015Atlas"] = path
    except Exception:
        pass
    try:
        sc._ks_shop_atlas = "ShopSign_KS015Atlas"
    except Exception:
        pass


def _sign_key(sc: MapScene, text: str, bg=(30, 36, 44), fg=(244, 242, 236)):
    stext = _nice_ascii(text, 24)
    if not stext:
        return None
    cache = getattr(sc, "_ks_sign_cache", None)
    if cache is None:
        cache = {}
        try:
            sc._ks_sign_cache = cache
        except Exception:
            pass
    ck = (stext, tuple(bg), tuple(fg))
    if ck in cache:
        return cache[ck]
    n_signs = sum(1 for k in sc.mat_bank._proc_files.keys() if k.startswith("ShopSign_"))
    if n_signs >= 10:
        return None
    try:
        key = sc.mat_bank.make_shop_sign_tex(stext, bg_rgb=bg, fg_rgb=fg)
        cache[ck] = key
        return key
    except Exception as e:
        print("  sign warn:", e)
        return None


def _nice_ascii(text: str, max_len: int = 24) -> str:
    t = str(text or "")
    for a, b in (("Ä", "AE"), ("Ö", "OE"), ("Ü", "UE"), ("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss"),
                 ("é", "e"), ("è", "e"), ("É", "E"), ("‘", "'"), ("’", "'"), ("&", "&")):
        t = t.replace(a, b)
    return kbk._ascii_clean(t, max_len)


# ==============================================================================
# StVO signs, crosswalks, sidewalks, tram corridor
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
    z_bot = float(lz0)
    z_g = 0.24
    z_top = z_bot + z_g + height + 0.08
    sc.mesh.add_cylinder_world(lx, ly, z_bot, z_top, 0.032, "GalvSteelDE", segs=8, cap_top=True)
    if code in ("Z205", "Z101"):
        pw, ph = 0.74, 0.66
    else:
        pw, ph = 0.64, 0.64
    u0, v0, u1, v1 = _STVO_ATLAS_UV[code]
    plate_cz = z_bot + z_g + (height - 0.40)
    rad = math.radians(float(yaw_deg))
    fx, fy = math.cos(rad), math.sin(rad)
    rx, ry = fy, -fx
    front_d, back_d = 0.028, 0.010
    hw, hh = pw * 0.5, ph * 0.5

    def plate_quad(d_off):
        return [
            (lx + fx * d_off - rx * hw, ly + fy * d_off - ry * hw, plate_cz - hh),
            (lx + fx * d_off + rx * hw, ly + fy * d_off + ry * hw, plate_cz - hh),
            (lx + fx * d_off + rx * hw, ly + fy * d_off + ry * hw, plate_cz + hh),
            (lx + fx * d_off - rx * hw, ly + fy * d_off - ry * hw, plate_cz + hh),
        ]

    p_f = plate_quad(front_d)
    f_idxs = [sc.mesh.add_vert(*p) for p in (p_f[0], p_f[3], p_f[2], p_f[1])]
    sc.mesh.add_face(f_idxs, "StvoSignsAtlasDE", uvs=[(u0, v0), (u0, v1), (u1, v1), (u1, v0)], smooth=False)
    p_b = plate_quad(back_d)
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


def _add_tram_rails(sc: MapScene, block_rect: dict, rails: list[dict]) -> int:
    """Emit flush RM_TramRailSteelDE rail strips for active tram rails clipped to block_rect (+0.022 m)."""
    mesh = sc.mesh
    x0, x1 = block_rect["minX"], block_rect["maxX"]
    z0, z1 = block_rect["minZ"], block_rect["maxZ"]
    n_seg = 0
    for rail in rails:
        if int(rail.get("kind", 0)) != 0:
            continue
        pts = rail.get("pts") or []
        for i in range(len(pts) - 1):
            ax, _ay, az = float(pts[i][0]), float(pts[i][1]), float(pts[i][2])
            bx, _by, bz = float(pts[i + 1][0]), float(pts[i + 1][1]), float(pts[i + 1][2])
            # Clip 2D segment to block rect (Liang-Barsky)
            dx, dz = bx - ax, bz - az
            t0, t1 = 0.0, 1.0
            ok = True
            for p, q in ((-dx, ax - x0), (dx, x1 - ax), (-dz, az - z0), (dz, z1 - az)):
                if abs(p) < 1e-12:
                    if q < 0:
                        ok = False
                        break
                else:
                    r = q / p
                    if p < 0:
                        if r > t1:
                            ok = False
                            break
                        if r > t0:
                            t0 = r
                    else:
                        if r < t0:
                            ok = False
                            break
                        if r < t1:
                            t1 = r
            if not ok or t1 - t0 < 0.08:
                continue
            cax, caz = ax + dx * t0, az + dz * t0
            cbx, cbz = ax + dx * t1, az + dz * t1
            cl = math.hypot(cbx - cax, cbz - caz)
            if cl < 0.5:
                continue
            nsub = max(1, int(math.ceil(cl / 4.5)))
            ux, uz = (cbx - cax) / cl, (cbz - caz) / cl
            nx, nz = -uz, ux
            w = 0.035
            prev = None
            for k in range(nsub + 1):
                t = k / float(nsub)
                px = cax + (cbx - cax) * t
                pz = caz + (cbz - caz) * t
                if not sc.is_asphalt(px, pz):
                    prev = None
                    continue
                ry = float(sc.fsb.surface_y(px, pz, mode="road"))
                p_l = sc.to_local(px - nx * w, ry + 0.022, pz - nz * w)
                p_r = sc.to_local(px + nx * w, ry + 0.022, pz + nz * w)
                if prev is not None:
                    q0, q1 = prev[0], prev[1]
                    # ensure upward normal
                    e1 = (p_r[0] - q0[0], p_r[1] - q0[1], p_r[2] - q0[2])
                    e2 = (q1[0] - q0[0], q1[1] - q0[1], q1[2] - q0[2])
                    ny_c = e1[2] * e2[0] - e1[0] * e2[2]
                    face_pts = [q0, p_r, q1, p_l] if ny_c >= 0 else [q0, p_l, q1, p_r]
                    idxs = [mesh.add_vert(*p) for p in face_pts]
                    mesh.add_face(idxs, "RM_TramRailSteelDE", uvs=[(0, 0), (0.1, 0), (0.1, 4.0), (0, 4.0)], smooth=False)
                    n_seg += 1
                prev = (p_l, p_r)
    return n_seg


def _add_catenary_for_block(sc: MapScene, block_rect: dict, rects: list[dict]) -> int:
    """Catenary masts on both sides where clear + continuous overhead contact wire ribbon along boulevard."""
    x0, x1 = block_rect["minX"], block_rect["maxX"]
    z0b, z1b = block_rect["minZ"], block_rect["maxZ"]
    masts = []
    x = 4984.0
    step = 31.0
    idx_m = 0
    while x < 5590.0:
        zc0 = _zc(x)
        if x0 + 2.2 <= x <= x1 - 2.2 and z0b + 4.0 <= zc0 <= z1b - 4.0:
            best = None
            # alternate preferred side, fall back to other side
            sgn_order = (1.0, -1.0) if idx_m % 2 == 0 else (-1.0, 1.0)
            for sgn in sgn_order:
                for off in (5.8, 6.5, 7.2, 7.9, 8.6, 9.3, 10.0):
                    z = zc0 + sgn * off
                    if sc.is_asphalt(x, z):
                        continue
                    if not _clear_of_asphalt(sc, x, z, 0.85):
                        continue
                    ring_ok = True
                    for k in range(12):
                        a = 2.0 * math.pi * k / 12.0
                        for rr in (0.28, 0.62):
                            if sc.is_asphalt(x + rr * math.cos(a), z + rr * math.sin(a)):
                                ring_ok = False
                                break
                        if not ring_ok:
                            break
                    if not ring_ok:
                        continue
                    if not _point_rect_dist_ok(x, z, rects, 1.15):
                        continue
                    best = (x, z)
                    break
                if best:
                    break
            if best:
                masts.append(best)
                idx_m += 1
        x += step
    placed = 0
    for (mx, mz) in masts:
        gy = sc.ground_y(mx, mz)
        lx, ly, lz = sc.to_local(mx, gy, mz)
        sc.mesh.add_cylinder_world(lx, ly, lz - 1.0, lz + 0.40, 0.21, "concrete_conc", segs=8, cap_top=True)
        sc.mesh.add_cylinder_world(lx, ly, lz - 0.45, lz + 8.7, 0.095, "GalvSteelDE", segs=8, cap_top=True)
        tx, tz = mx, _zc(mx)
        ddx, ddz = tx - mx, tz - mz
        dl = math.hypot(ddx, ddz) or 1.0
        ux, uz = ddx / dl, ddz / dl
        arm_len = min(3.4, max(1.8, dl * 0.62))
        yaw_arm = math.atan2(-uz, ux)
        ax = mx + ux * (arm_len * 0.5)
        az = mz + uz * (arm_len * 0.5)
        _add_box_local_rot(sc, ax, gy + 7.95, az, arm_len, 0.075, 0.075, yaw_arm, "GalvSteelDE", uv_scale=0.5)
        _add_box_local_rot(sc, mx + ux * 0.35, gy + 7.25, mz + uz * 0.35, 0.10, 1.45, 0.10, 0.0, "DarkMetalFrameDE", uv_scale=0.5)
        sc.register_collision_box(f"catmast_{placed}", "pole", mx, mz, 0.42, 0.42, 0.0, gy, 8.6)
        placed += 1
    # Continuous contact wire ribbon to block mask edges (contiguous across seams)
    if x1 - x0 > 8.0:
        xs = []
        xa = max(x0 + 0.8, 4955.0)
        xb = min(x1 - 0.8, 5596.0)
        xw = xa
        while xw <= xb + 0.1:
            xs.append(min(xw, xb))
            xw += 8.0
        prev = None
        for xw in xs:
            zw = _zc(xw)
            if not sc.is_asphalt(xw, zw):
                prev = None
                continue
            ry = float(sc.fsb.surface_y(xw, zw, mode="road"))
            for dz_w, h_w in ((0.0, 6.35),):
                p_l = sc.to_local(xw, ry + h_w, zw - 0.032)
                p_r = sc.to_local(xw, ry + h_w, zw + 0.032)
                if prev is not None:
                    q0, q1 = prev[0], prev[1]
                    sc.mesh.add_quad_auto_uv(q0, p_l, p_r, q1, "WireDarkDE", uv_scale=1.0)
                    sc.mesh.add_quad_auto_uv(q0, q1, p_r, p_l, "WireDarkDE", uv_scale=1.0)
                prev = (p_l, p_r)
    return placed


def _asph_edge_z(sc: MapScene, x: float):
    c = _zc(x)
    zn = c
    steps = 0
    while zn < c + 22.0 and sc.is_asphalt(x, zn) and steps < 90:
        zn += 0.25
        steps += 1
    zs = c
    steps = 0
    while zs > c - 22.0 and sc.is_asphalt(x, zs) and steps < 90:
        zs -= 0.25
        steps += 1
    if not sc.is_asphalt(x, c):
        return None, None
    return zn, zs


def _band_clear(sc: MapScene, pts: list[tuple[float, float]], side: int, width: float) -> bool:
    for i in range(len(pts) - 1):
        p0, p1 = pts[i], pts[i + 1]
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz)
        if L < 0.3:
            continue
        nx, nz = -dz / L * side, dx / L * side
        n = max(2, int(L / 3.0))
        for k in range(n + 1):
            t = k / float(n)
            bx = p0[0] + dx * t
            bz = p0[1] + dz * t
            for d in (0.0, 0.06, 0.15, 0.4, 0.9, 1.4, width, width + 0.28):
                if sc.is_asphalt(bx + nx * d, bz + nz * d):
                    return False
    return True


def _add_linear_curb_walk(sc: MapScene, pts: list[tuple[float, float]], side: int, width: float = 1.85, curb_h: float = 0.145) -> bool:
    """Smooth linear-paver curb + sidewalk strip with strictly linear longitudinal grade (0 curb waves)."""
    dense = []
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(math.ceil(L / 3.0)))
        for k in range(n):
            t = k / float(n)
            dense.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    dense.append(tuple(pts[-1]))
    P = [dense[0]]
    for p in dense[1:]:
        if math.hypot(p[0] - P[-1][0], p[1] - P[-1][1]) > 0.3:
            P.append(p)
    n = len(P)
    if n < 2:
        return False
    # Normal points outward (toward sidewalk side)
    nrm = []
    for i in range(n):
        if i == 0:
            tx, tz = P[1][0] - P[0][0], P[1][1] - P[0][1]
        elif i == n - 1:
            tx, tz = P[-1][0] - P[-2][0], P[-1][1] - P[-2][1]
        else:
            tx, tz = P[i + 1][0] - P[i - 1][0], P[i + 1][1] - P[i - 1][1]
        tl = math.hypot(tx, tz) or 1.0
        nx, nz = -tz / tl * side, tx / tl * side
        nrm.append((nx, nz))
    # Strict clearance: curb riser + curb top + paver strip + outer skirt all off GM_ASPHALT
    for i in range(n):
        for d in (-0.05, 0.0, 0.08, 0.17, 0.5, 1.0, 1.5, width, width + 0.06):
            if sc.is_asphalt(P[i][0] + nrm[i][0] * d, P[i][1] + nrm[i][1] * d):
                return False
    # Longitudinal smooth linear grade from smoothed ground profile
    s_arr = [0.0]
    for i in range(n - 1):
        s_arr.append(s_arr[-1] + math.hypot(P[i + 1][0] - P[i][0], P[i + 1][1] - P[i][1]))
    span = s_arr[-1]
    if span < 4.0:
        return False
    prof = smooth_road_edge_y(sc.fsb, P, sigma_m=4.0, max_curv=0.01, curb_h=curb_h)
    yr = list(prof["y_road"])
    # ensure top sits above local ground slightly
    g_vals = [sc.ground_y(P[i][0], P[i][1]) for i in range(n)]
    ys = [max(float(yr[i]), float(g_vals[i])) for i in range(n)]
    s_med = 0.5 * (s_arr[0] + s_arr[-1])
    s0 = sum((s_arr[i] - s_med) * ys[i] for i in range(n))
    s2 = sum((s_arr[i] - s_med) ** 2 for i in range(n)) or 1.0
    slope = s0 / s2
    if abs(slope) > 0.085:
        return False
    y_mean = sum(ys) / n
    y_lin = [y_mean + slope * (s_arr[i] - s_med) for i in range(n)]
    # Cycle 4 guard: reject mis-traced spans whose linear grade sits far ABOVE the true local ground
    # (e.g. an edge scanner jumping across a cross-street intersection -> floating 20 m ribbon in the sky).
    for i in range(n):
        for d in (0.0, 0.4, 0.9, width - 0.1):
            gx = P[i][0] + nrm[i][0] * d
            gz = P[i][1] + nrm[i][1] * d
            if y_lin[i] - sc.ground_y(gx, gz) > 0.55:
                return False
    # Raise the whole linear grade just enough to stay above real ground (+2 cm) without turning the curb into
    # a tall wall (cap lift <= 0.34 m above smoothed road profile). Also cap outer slab underside with skirt.
    lift_req = 0.0
    for i in range(n):
        for d in (0.0, 0.25, 0.9, width - 0.1):
            gx = P[i][0] + nrm[i][0] * d
            gz = P[i][1] + nrm[i][1] * d
            g_req = sc.ground_y(gx, gz) + 0.02 - y_lin[i]
            if g_req > lift_req:
                lift_req = g_req
            if sc.is_asphalt(gx, gz):
                return False
    if lift_req > 0.0:
        if lift_req > 0.38:
            return False
        y_lin = [y_v + lift_req for y_v in y_lin]
    mesh = sc.mesh
    cw = 0.17
    ax, ay, az = sc.anchor_x, sc.anchor_y, sc.anchor_z

    def loc(wx, wy, wz):
        return sc.to_local(wx, wy, wz)

    def vface(d: float, y0o: float, y1o: float, mat: str) -> None:
        for i in range(n - 1):
            na, nb = nrm[i], nrm[i + 1]
            ya, yb = y_lin[i], y_lin[i + 1]
            a_l = loc(P[i][0] + na[0] * d, ya + y0o, P[i][1] + na[1] * d)
            a_h = loc(P[i][0] + na[0] * d, ya + y1o, P[i][1] + na[1] * d)
            b_l = loc(P[i + 1][0] + nb[0] * d, yb + y0o, P[i + 1][1] + nb[1] * d)
            b_h = loc(P[i + 1][0] + nb[0] * d, yb + y1o, P[i + 1][1] + nb[1] * d)
            for q, rev in (([a_l, b_l, b_h, a_h], False), ([a_l, a_h, b_h, b_l], True)):
                idx = [mesh.add_vert(*p) for p in q]
                uv = [(s_arr[i], 0.0), (s_arr[i + 1], 0.0), (s_arr[i + 1], 0.25), (s_arr[i], 0.25)] if not rev else [(s_arr[i], 0.0), (s_arr[i], 0.25), (s_arr[i + 1], 0.25), (s_arr[i + 1], 0.0)]
                mesh.add_face(idx, mat, uvs=uv, smooth=False)

    def upstrip(d0: float, y0o: float, d1: float, y1o: float, mat: str) -> None:
        for i in range(n - 1):
            na, nb = nrm[i], nrm[i + 1]
            ya, yb = y_lin[i], y_lin[i + 1]
            p00 = loc(P[i][0] + na[0] * d0, ya + y0o, P[i][1] + na[1] * d0)
            p01 = loc(P[i][0] + na[0] * d1, ya + y1o, P[i][1] + na[1] * d1)
            p10 = loc(P[i + 1][0] + nb[0] * d0, yb + y0o, P[i + 1][1] + nb[1] * d0)
            p11 = loc(P[i + 1][0] + nb[0] * d1, yb + y1o, P[i + 1][1] + nb[1] * d1)
            e1 = (p10[0] - p00[0], p10[1] - p00[1], p10[2] - p00[2])
            e2 = (p01[0] - p00[0], p01[1] - p00[1], p01[2] - p00[2])
            uz = e1[0] * e2[1] - e1[1] * e2[0]
            if uz >= 0.0:
                pts_l = [p00, p01, p11, p10]
                uvs = [(0.0, s_arr[i]), (abs(d1 - d0), s_arr[i]), (abs(d1 - d0), s_arr[i + 1]), (0.0, s_arr[i + 1])]
            else:
                pts_l = [p00, p10, p11, p01]
                uvs = [(0.0, s_arr[i]), (0.0, s_arr[i + 1]), (abs(d1 - d0), s_arr[i + 1]), (abs(d1 - d0), s_arr[i])]
            idx = [mesh.add_vert(*p) for p in pts_l]
            mesh.add_face(idx, mat, uvs=uvs, smooth=False)

    vface(0.0, -0.06, curb_h, "BordsteinGranitDE")
    upstrip(0.0, curb_h, cw, curb_h, "BordsteinGranitDE")
    vface(cw, curb_h, curb_h - 0.02, "BordsteinGranitDE")
    upstrip(cw, curb_h - 0.02, width, curb_h - 0.035, "concrete_block_de")
    vface(width, curb_h - 0.035, -0.70, "concrete_block_de")
    return True


def _try_sidewalk(sc: MapScene, xa: float, xb: float, side: int) -> bool:
    for eoff in (0.85, 1.1, 1.4, 1.8, 2.2, 2.6):
        pts = []
        n = max(2, int((xb - xa) / 28.0))
        ok = True
        for i in range(n + 1):
            x = xa + (xb - xa) * i / float(n)
            zn, zs = _asph_edge_z(sc, x)
            if zn is None:
                ok = False
                break
            pts.append((round(x, 1), round((zn if side > 0 else zs) + side * eoff, 1)))
        if not ok or len(pts) < 2:
            continue
        prev_off = None
        try:
            if _add_linear_curb_walk(sc, pts, side, width=1.85, curb_h=0.145):
                return True
        except Exception as e:
            print("  sidewalk warn:", e)
    return False


# ==============================================================================
# Street furniture helpers
# ==============================================================================

# Cycle 4: keep native trees / tall props out of the calibrated street-view camera sightlines
# (camera world x, z, headingDeg, forward radius m, half-angle deg)
KS015_CAM_KEEPOUT = [
    (5187.45, -7141.74, 234.0, 26.0, 20.0),   # commons_09 Parkstrasse 43
    (5172.88, -7131.63, 329.8, 24.0, 18.0),   # commons_10 Parkstrasse 34
    (5332.65, -7201.85, 234.02, 22.0, 16.0),  # commons_08 Annastrasse 11
]


def _in_camera_keepout(wx: float, wz: float) -> bool:
    for cx, cz, hdg, rad, ha in KS015_CAM_KEEPOUT:
        dx, dz = wx - cx, wz - cz
        if math.hypot(dx, dz) > rad:
            continue
        hr = math.radians(hdg)
        fx, fz = math.sin(hr), -math.cos(hr)
        rx, rz = math.cos(hr), math.sin(hr)
        fwd = dx * fx + dz * fz
        side = dx * rx + dz * rz
        if fwd > 2.0 and math.degrees(math.atan2(abs(side), fwd)) < ha:
            return True
    return False


def _add_tree_safe(sc: MapScene, wx: float, wz: float, rects: list[dict], placed: list[tuple[float, float]], species: str = "linden", scale: float = 1.0, yaw: float = 0.0, pad: float = 0.9, min_sep: float = 7.6, rect_margin: float = 2.4) -> bool:
    if sc.is_asphalt(wx, wz):
        return False
    if _in_camera_keepout(wx, wz):
        return False
    if not _clear_of_asphalt(sc, wx, wz, pad):
        return False
    if not _point_rect_dist_ok(wx, wz, rects, rect_margin):
        return False
    for px, pz in placed:
        if math.hypot(wx - px, wz - pz) < min_sep:
            return False
    for cx_v, cz_v in getattr(sc, "_ks_car_pts", []):
        if math.hypot(wx - cx_v, wz - cz_v) < 4.2:
            return False
    try:
        sc.add_tree((float(wx), float(wz)), species=species, scale=scale, yaw_deg=yaw)
    except Exception as e:
        print("  tree warn:", e)
        return False
    placed.append((float(wx), float(wz)))
    return True


def _near_placed_car(sc: MapScene, wx: float, wz: float, dist: float = 2.6) -> bool:
    for cx_v, cz_v in getattr(sc, "_ks_car_pts", []):
        if math.hypot(wx - cx_v, wz - cz_v) < dist:
            return True
    return False


def _add_bench_safe(sc: MapScene, wx: float, wz: float, yaw_deg: float, length: float = 1.85, rects: list[dict] | None = None, rmargin: float = 1.6, base_y: float | None = None) -> bool:
    if _near_placed_car(sc, wx, wz, 3.3):
        return False
    if base_y is None and not _clear_of_asphalt(sc, wx, wz, 1.1):
        return False
    if rects is not None and not _point_rect_dist_ok(wx, wz, rects, rmargin):
        return False
    try:
        by = base_y if base_y is not None else _grounded_base_y(sc, wx, wz, foot_r=1.1, embed=0.10)
        furniture_de.add_german_park_bench(sc, (wx, wz), yaw=yaw_deg, base_y=by, length=length, add_collider=False)
        return True
    except Exception as e:
        print("  bench warn:", e)
        return False


def _add_planter_safe(sc: MapScene, wx: float, wz: float, yaw_deg: float, seed: int = 42, rects: list[dict] | None = None, rmargin: float = 1.6, base_y: float | None = None) -> bool:
    if _near_placed_car(sc, wx, wz, 3.2):
        return False
    if base_y is None and not _clear_of_asphalt(sc, wx, wz, 1.05):
        return False
    if rects is not None and not _point_rect_dist_ok(wx, wz, rects, rmargin):
        return False
    try:
        by = base_y if base_y is not None else _grounded_base_y(sc, wx, wz, foot_r=1.0, embed=0.10)
        furniture_de.add_hex_concrete_planter(sc, (wx, wz), yaw=yaw_deg, base_y=by, with_shrub=True, seed=seed, add_collider=False)
        return True
    except Exception as e:
        print("  planter warn:", e)
        return False


def _add_bollard_safe(sc: MapScene, wx: float, wz: float, yaw_deg: float = 0.0, rects: list[dict] | None = None, rmargin: float = 1.0, base_y: float | None = None) -> bool:
    if base_y is None and not _clear_of_asphalt(sc, wx, wz, 0.5):
        return False
    if rects is not None and not _point_rect_dist_ok(wx, wz, rects, rmargin):
        return False
    try:
        by = base_y if base_y is not None else _grounded_base_y(sc, wx, wz, foot_r=0.25, embed=0.08)
        furniture_de.add_stvo_bollard(sc, (wx, wz), yaw=yaw_deg, base_y=by, style="drop_post", add_collider=False)
        return True
    except Exception as e:
        print("  bollard warn:", e)
        return False


def _add_pylon_safe(sc: MapScene, wx: float, wz: float, yaw_deg: float = 0.0, rects: list[dict] | None = None, rmargin: float = 1.2, base_y: float | None = None) -> bool:
    if base_y is None and not _clear_of_asphalt(sc, wx, wz, 0.6):
        return False
    if rects is not None and not _point_rect_dist_ok(wx, wz, rects, rmargin):
        return False
    try:
        by = base_y if base_y is not None else _grounded_base_y(sc, wx, wz, foot_r=0.4, embed=0.08)
        furniture_de.add_nvv_stop_pylon(sc, (wx, wz), yaw=yaw_deg, base_y=by, add_collider=False)
        return True
    except Exception as e:
        print("  pylon warn:", e)
        return False


def _add_shelter_safe(sc: MapScene, wx: float, wz: float, yaw_deg: float, bays: int = 2, rects: list[dict] | None = None, on_platform: bool = False) -> bool:
    r = math.radians(yaw_deg)
    c, s = math.cos(r), math.sin(r)
    L = bays * 2.65 + 0.6
    D = 2.3
    pts = []
    for su in (-0.45, 0.0, 0.45):
        for sv in (-0.45, 0.0, 0.45):
            for du, dv in ((0.0, 0.0), (0.3, 0.0), (-0.3, 0.0), (0.0, 0.3), (0.0, -0.3)):
                lx = su * L + du
                lz = sv * D + dv
                pts.append((wx + lx * c + lz * s, wz - lx * s + lz * c))
    for px, pz in pts:
        if not on_platform and (sc.is_asphalt(px, pz) or not _clear_of_asphalt(sc, px, pz, 0.25)):
            return False
    if rects is not None and not _point_rect_dist_ok(wx, wz, rects, 2.4):
        return False
    try:
        if on_platform:
            # Kassel/Baunatal bespoke tubular shelter with vitrine & curved glass roof seated on raised platform top
            py = float(getattr(sc, "_ks_platform_top", sc.ground_y(wx, wz)))
            res = furniture_de.add_baunatal_bus_shelter(sc, (wx, wz), yaw=yaw_deg, base_y=py, bays=bays, with_vitrine=True, with_bin=True, add_collider=False)
            return res is not None
        res = sc.add_bus_shelter((wx, wz), yaw=yaw_deg, bays=bays, style="de_glass_dark")
        return res is not None
    except Exception as e:
        print("  shelter warn:", e)
        return False


def _add_hedge_near(sc: MapScene, ax: float, az: float, rects: list[dict], seed: int, height: float = 1.08, width: float = 0.78, min_off: float = 0.0) -> bool:
    for ang_deg in (0.0, 30.0, 60.0, 90.0, 120.0, 150.0, 45.0, 135.0, -45.0, -30.0, -60.0):
        a = math.radians(ang_deg)
        ux, uz = math.cos(a), math.sin(a)
        for sgn in (1.0, -1.0):
            for Lh in (11.5, 9.5, 7.5, 5.5):
                p0 = (ax, az)
                p1 = (ax + sgn * ux * Lh, az + sgn * uz * Lh)
                n = max(4, int(math.ceil(Lh / 0.6)))
                ok = True
                for i in range(n + 1):
                    t = i / float(n)
                    px = p0[0] + (p1[0] - p0[0]) * t
                    pz = p0[1] + (p1[1] - p0[1]) * t
                    if not _clear_of_asphalt(sc, px, pz, 0.9):
                        ok = False
                        break
                    if not _point_rect_dist_ok(px, pz, rects, 1.5):
                        ok = False
                        break
                if not ok:
                    continue
                try:
                    sc.add_hedge([p0, p1], height=height, width=width, style="privet_trimmed", seed=seed)
                    return True
                except Exception as e:
                    print("  hedge warn:", e)
                    return False
    return False


def _add_lamp_safe(sc: MapScene, wx: float, wz: float, height: float = 8.0, rects: list[dict] | None = None) -> bool:
    if _near_placed_car(sc, wx, wz, 3.2):
        return False
    if not _clear_of_asphalt(sc, wx, wz, 0.9):
        return False
    if rects is not None and not _point_rect_dist_ok(wx, wz, rects, 1.4):
        return False
    before = len(sc.lamp_positions)
    try:
        sc.add_lamp_row([(wx, wz), (wx + 0.5, wz)], spacing=36.0, style="de_galv_led", min_dedup_m=15.0, height=height)
    except Exception as e:
        print("  lamp warn:", e)
        return False
    return len(sc.lamp_positions) > before


def _add_sign_plane(sc: MapScene, cx: float, cy: float, cz: float, width: float, height: float, nx: float, nz: float, sign_key: str) -> None:
    """Double-sided-ish sign quad facing world direction (nx, nz) plus dark back."""
    nl = math.hypot(nx, nz) or 1.0
    nx, nz = nx / nl, nz / nl
    rx, rz = -nz, nx  # right vector in world
    hw, hh = width * 0.5, height * 0.5
    pts_w = [
        (cx - rx * hw, cy - hh, cz - rz * hw),
        (cx + rx * hw, cy - hh, cz + rz * hw),
        (cx + rx * hw, cy + hh, cz + rz * hw),
        (cx - rx * hw, cy + hh, cz - rz * hw),
    ]
    pts_l = [sc.to_local(*p) for p in pts_w]
    onx_l, onz_l = nx, -nz
    e1 = (pts_l[1][0] - pts_l[0][0], pts_l[1][1] - pts_l[0][1], pts_l[1][2] - pts_l[0][2])
    e2 = (pts_l[2][0] - pts_l[0][0], pts_l[2][1] - pts_l[0][1], pts_l[2][2] - pts_l[0][2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cnz = e1[0] * e2[1] - e1[1] * e2[0]
    if cnx * onx_l + cnz * onz_l < 0.0:
        pts_l = [pts_l[0], pts_l[3], pts_l[2], pts_l[1]]
        uvs = [(0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)]
    else:
        uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts_l], sign_key, uvs=uvs, smooth=False)


# ==============================================================================
# Generic / hero period building generator
# ==============================================================================

AWNING_MATS = ["AwningRedDE", "AwningGreenDE", "AwningBlueDE", "AwningCreamDE"]
SIGN_PALETTE = [((26, 36, 44), (244, 242, 236)), ((58, 24, 22), (246, 230, 204)),
                ((20, 54, 38), (244, 242, 232)), ((28, 38, 70), (246, 242, 228)),
                ((72, 46, 20), (250, 242, 220))]


def _register_collider_obb(sc: MapScene, name: str, corners: list[tuple[float, float]], ground_y: float, height: float, is_poly: bool) -> None:
    try:
        if is_poly:
            raw, _m = kbk.oriented_rect_from_poly(corners)
        else:
            raw = corners
        cx = sum(p[0] for p in raw) / len(raw)
        cz = sum(p[1] for p in raw) / len(raw)
        e0 = (raw[1][0] - raw[0][0], raw[1][1] - raw[0][1])
        e1 = (raw[2][0] - raw[1][0], raw[2][1] - raw[1][1])
        L0 = math.hypot(*e0)
        L1 = math.hypot(*e1)
        if L0 >= L1:
            c_len, c_wid, yaw = L0 * 0.86, L1 * 0.86, math.degrees(math.atan2(e0[1], e0[0]))
        else:
            c_len, c_wid, yaw = L1 * 0.86, L0 * 0.86, math.degrees(math.atan2(e1[1], e1[0]))
        if c_len < 2.0 or c_wid < 2.0:
            return
        ca, sa = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        for su in (-0.45, -0.2, 0.0, 0.2, 0.45):
            for sv in (-0.45, -0.2, 0.0, 0.2, 0.45):
                wx = cx + su * c_len * ca - sv * c_wid * sa
                wz = cz + su * c_len * sa + sv * c_wid * ca
                if sc.is_asphalt(wx, wz):
                    return
        sc.register_collision_box(name, "building", cx, cz, c_len, c_wid, yaw, max(0.0, ground_y), height)
    except Exception as e:
        print("  collider warn:", e)


def _pick_portal_face(sc: MapScene, bh, pref_nx: float = 0.0, pref_nz: float = 0.0, min_len: float = 9.0, proj: float = 1.6):
    best = None
    best_score = -1e9
    for ei in range(int(bh.n_edges)):
        fr = bh.faces[str(ei)]
        L = float(fr["L"])
        if L < min_len:
            continue
        if not _face_projection_clear(sc, fr, L, proj, 1.2):
            continue
        score = L * 0.5 + 10.0 * (fr["nx"] * pref_nx + fr["nz"] * pref_nz)
        if score > best_score:
            best_score = score
            best = ei
    return best


def _emit_portal(sc: MapScene, fr: dict, L: float, y_plinth: float, sign_key: str | None, door_w: float = 7.5, canopy_mat: str = "DarkMetalFrameDE") -> None:
    uc = L * 0.5
    u0 = max(1.4, uc - door_w * 0.5)
    u1 = min(L - 1.4, uc + door_w * 0.5)
    sh = 2.95
    y_bot = y_plinth + 0.12
    y_sh = y_plinth + sh
    _emit_quad(sc, fr, u0, u1, y_bot, y_sh, 0.045, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
    n_m = max(2, int(round((u1 - u0) / 1.45)))
    for k in range(n_m + 1):
        um = u0 + (u1 - u0) * k / float(n_m)
        _emit_quad(sc, fr, max(u0 - 0.06, um - 0.07), min(u1 + 0.06, um + 0.07), y_bot, y_sh, 0.062, canopy_mat)
    _emit_quad(sc, fr, u0 - 0.10, u1 + 0.10, y_sh, y_sh + 0.14, 0.075, canopy_mat)
    # Canopy slab
    px_w, py_w, pz_w = _face_pt(fr, uc, y_plinth + sh + 0.22, 0.0)
    yaw_rad = math.atan2(-fr["uz"], fr["ux"])
    cxm = px_w + fr["nx"] * 0.85
    czm = pz_w + fr["nz"] * 0.85
    _add_box_local_rot(sc, cxm, py_w, czm, (u1 - u0) + 0.9, 0.16, 1.7, yaw_rad, canopy_mat, uv_scale=0.5)
    if sign_key:
        y_f0 = y_plinth + sh + 0.50
        y_f1 = y_f0 + 0.72
        _emit_quad(sc, fr, u0 - 0.2, u1 + 0.2, y_f0, y_f1, 0.09, sign_key, uv_rect=(0.0, 0.0, 1.0, 1.0))


def _make_building(
    sc: MapScene,
    bld: dict,
    bbox: list[float],
    idx: int,
    rects: list[dict],
    *,
    hero_style: bool = False,
    corridor: bool = False,
    modern_override: bool | None = None,
    corners_override: list[tuple[float, float]] | None = None,
    is_poly_override: bool | None = None,
    prefer_poly: bool = False,
    wall_override: str | None = None,
    roof_override: str | None = None,
    roof_mat_override: str | None = None,
    shop_text: str | None = None,
    sign_bg=None,
    sign_fg=None,
    height_override: float | None = None,
    trim_mat: str | None = None,
    allow_shop: bool = True,
    garage_override: bool = False,
    force_erker: bool = False,
    force_corner_shop: bool = False,
    force_recess: bool | None = None,
    detail: int = 0,
    park_shop: bool = False,
    cornice_hero: bool = False,
):
    h_total = float(height_override or bld.get("height_m") or 10.0)
    area = float(bld.get("area_m2") or 0.0)
    # LoD2 area_m2 can be pathological (e.g. Parkstrasse 43 area=4 m2 for a 366 m2 polygon).
    # Fall back to the true polygon area so footprint-dependent logic is never misled.
    try:
        poly_area = float(kbk._poly_area_xz(bld["polygon_world"]))
        if poly_area > area * 1.5 + 10.0:
            area = poly_area
    except Exception:
        pass
    btype = (bld.get("building_type") or "yes").lower()
    rshp = (bld.get("roof_shape") or "").lower()
    rcol = (bld.get("roof_colour") or "").lower()
    mat_tag = (bld.get("building_material") or "").lower()
    col_tag = (bld.get("building_colour") or "").lower()
    pitched_roof_tag = any(k in rshp for k in (
        "gable", "hip", "mansard", "gambrel", "saltbox", "pyramid", "skillion", "double_saltbox",
    ))
    # Cycle 4: tall period Grunderzeit apartments with pitched roofs (e.g. Parkstrasse 45 hipped 22.7 m)
    # must NOT be misclassified as modern grey-band blocks just because h >= 21 m.
    bid_l = str(bld.get("id") or "")
    modern = modern_override if modern_override is not None else (
        btype in ("office", "commercial", "public", "school", "government", "kindergarten")
        or (h_total >= 21.0 and not pitched_roof_tag)
    )
    # Cycle 5: designated modern high-rise landmarks get full ribbon-glazing tower treatment
    is_modern_tower = bool(modern and bid_l in ("way/711240676", "way/50915413", "relation/2890556"))

    if corners_override is not None:
        corners = [tuple(p) for p in corners_override]
        is_poly = bool(is_poly_override)
        explicit = True
    else:
        corners, is_poly = _fit_footprint(sc, bld, bbox, prefer_poly=prefer_poly)
        if corners is None:
            corners = _recover_footprint(sc, bld, bbox)
            if corners is not None:
                is_poly = False
                explicit = True
                print(f"  [KS-015] RECOVERED footprint (clear wing): {bld.get('id')} ctr=({bld.get('cx')},{bld.get('cz')})")
            else:
                print(f"  [KS-015] SKIP building on asphalt: {bld.get('id')} ctr=({bld.get('cx')},{bld.get('cz')})")
                return None
        else:
            explicit = False
    tiny = garage_override or (False if explicit else (area < 40.0 or h_total < 4.2 or btype in ("garages", "garage")))
    if garage_override:
        tiny = True
    if is_poly and h_total >= 9.0:
        # LoD2 polygon buildings get true pitched roofs below (gable/hip) instead of flat boxes
        roof_poly_pitched = True
    else:
        roof_poly_pitched = False

    if wall_override:
        wall_mat = wall_override
    elif "brick" in mat_tag or "red" in col_tag:
        wall_mat = "brick_red_de" if idx % 3 != 0 else "brick_sand_de"
    elif btype in ("government", "public"):
        wall_mat = "plaster_warm_de"
    elif btype in ("office", "commercial", "school", "kindergarten", "retail"):
        wall_mat = ["plaster_grey_de", "plaster_cream_de", "plaster_warm_de"][idx % 3]
    elif tiny:
        wall_mat = "concrete_conc" if idx % 2 == 0 else "plaster_grey_de"
    else:
        palette = ["plaster_cream_de", "plaster_warm_de", "plaster_cream_de", "plaster_warm_de",
                   "brick_sand_de", "plaster_warm_de", "brick_red_de", "plaster_cream_de"]
        wall_mat = palette[idx % len(palette)]
    # Cycle 5: brighter Vorderer Westen stuccoes on hero/corridor blocks so shadow-side facades stay luminous
    if not modern and not tiny and (hero_style or corridor):
        if wall_mat == "plaster_cream_de":
            wall_mat = "BrightCreamStuccoDE"
        elif wall_mat == "plaster_warm_de":
            wall_mat = "WarmIvoryStuccoDE"

    e0 = (corners[1][0] - corners[0][0], corners[1][1] - corners[0][1])
    e1 = (corners[2][0] - corners[1][0], corners[2][1] - corners[1][1])
    L0 = math.hypot(*e0)
    L1 = math.hypot(*e1)
    cx = sum(p[0] for p in corners) / len(corners)
    cz = sum(p[1] for p in corners) / len(corners)
    yaw_rad = math.atan2(e0[1], e0[0]) if L0 >= L1 else math.atan2(e1[1], e1[0])
    L_long = max(L0, L1)
    W_short = min(L0, L1)

    if roof_override:
        roof = roof_override
    elif is_poly:
        roof = "flat"
    elif corridor and not modern and not tiny:
        # Vorderer Westen Grunderzeit corridor: steep clay/slate pitched roofs everywhere, never flat
        if "flat" in rshp and "flat" not in (rcol + mat_tag) and idx % 5 == 0:
            roof = "flat"
        elif "hip" in rshp or "saltbox" in rshp or "pyramidal" in rshp:
            roof = "hip"
        else:
            roof = "gable" if idx % 3 != 0 else "hip"
    elif "flat" in rshp or modern or tiny or btype in ("garages", "garage", "parking"):
        roof = "flat"
    elif "hip" in rshp or "saltbox" in rshp or "pyramidal" in rshp:
        roof = "hip"
    elif "gable" in rshp or "mansard" in rshp or "gambrel" in rshp:
        roof = "gable"
    else:
        # Authentic Kassel Gründerzeit: nearly all 3-5F pre-war blocks have steep clay/slate pitched roofs
        roof = "hip" if (idx % 4 == 0 or h_total < 11.5) else "gable"
    if roof not in ("flat", "gable", "hip"):
        roof = "gable"
    if roof == "flat":
        est_roof = 0.55
    elif roof == "gable":
        est_roof = min(3.8, max(1.8, W_short * 0.31))
    else:
        est_roof = min(3.5, max(1.7, W_short * 0.29))
    if roof_poly_pitched and roof == "flat":
        est_roof = min(3.4, max(1.8, W_short * 0.30))

    if roof_mat_override:
        roof_mat = roof_mat_override
    elif roof == "flat":
        roof_mat = "roof_slate_de" if h_total > 13.0 else "concrete_conc"
    elif not modern:
        roof_mat = "roof_slate_de" if ("slate" in rcol or "grey" in rcol or "black" in rcol or "anthracite" in rcol or (idx % 3 == 0 and wall_mat.startswith(("brick", "plaster_grey")))) else "roof_clay_de"
    else:
        roof_mat = "roof_slate_de" if ("slate" in rcol or "grey" in rcol) else "roof_clay_de"

    wall_h = max(3.1, h_total - est_roof)
    floors = max(1, min(12, int(round(wall_h / 3.25))))
    floor_h = max(2.8, min(3.95, wall_h / float(floors)))
    plinth_h = 0.50 if modern else 0.70

    bname = _nice_ascii(bld.get("name") or bld.get("id") or f"b_{idx}", 26).replace(" ", "_").replace("/", "_")
    try:
        bh = sc.add_building(
            corners, floors=floors, floor_h=floor_h, roof=roof,
            roof_mat=roof_mat, wall_mat=wall_mat, plinth_h=plinth_h,
            mask=False, collider=False, name=f"b_{idx:03d}_{bname}",
        )
    except Exception as e:
        print(f"  [KS-015] add_building failed {bname}: {e}")
        return None

    if is_poly:
        xs = [p[0] for p in corners]
        zs = [p[1] for p in corners]
        rects.append({"cx": 0.5 * (min(xs) + max(xs)), "cz": 0.5 * (min(zs) + max(zs)),
                      "L": max(xs) - min(xs), "W": max(zs) - min(zs), "c": 1.0, "s": 0.0})
    else:
        rects.append({"cx": cx, "cz": cz, "L": L_long, "W": W_short, "c": math.cos(yaw_rad), "s": math.sin(yaw_rad)})

    _register_collider_obb(sc, f"b_{idx:03d}", corners, bh.ground_y_min, wall_h + est_roof, is_poly)

    if tiny:
        return bh

    frame_mat = "DarkMetalFrameDE" if modern else ("BrightSashDE" if (hero_style or corridor or force_recess is True) else "WhiteFrameDE")
    atlas_key = getattr(sc, "_ks_shop_atlas", None)
    has_shop = allow_shop and (bool(shop_text) or bool(bld.get("shop_name")))
    if allow_shop and not has_shop and not modern and btype in ("commercial", "retail", "mixed", "supermarket") and floors >= 2 and h_total >= 7.0:
        has_shop = True
    if allow_shop and not has_shop and hero_style and not modern and not is_poly and area >= 130.0 and btype in ("apartments", "yes", "detached", "apartments;garage") and (idx % 2 == 0 or force_corner_shop):
        has_shop = True
    if allow_shop and not has_shop and corridor and not modern and area >= 110.0 and floors >= 2 and btype in ("apartments", "yes", "detached", "residential", "mixed") and (idx % 2 == 0 or force_corner_shop):
        has_shop = True
    if force_corner_shop:
        has_shop = True
    if park_shop:
        has_shop = True

    n_edges = int(bh.n_edges)
    edge_ids = list(range(n_edges))
    sorted_eis = sorted(edge_ids, key=lambda k: -bh.faces[str(k)]["L"])
    longest_ei = sorted_eis[0] if sorted_eis else -1
    second_ei = sorted_eis[1] if len(sorted_eis) > 1 else -1
    y_top = bh.eave_y
    y_plinth = bh.plinth_top_y
    trim = trim_mat or ("concrete_conc" if modern else "SandstoneTrimDE")

    # Shopfront faces: primary street face + wrap-around corner face on retail corners
    shop_eis: set[int] = set()
    if has_shop and not tiny:
        frp = bh.faces[str(longest_ei)]
        if float(frp["L"]) >= 6.8 and _face_projection_clear(sc, frp, float(frp["L"]), 0.25):
            shop_eis.add(longest_ei)
        if second_ei >= 0 and (force_corner_shop or hero_style or btype in ("commercial", "retail", "mixed", "supermarket")) and not is_poly:
            frs = bh.faces[str(second_ei)]
            Ls = float(frs["L"])
            zst0 = _z_park(cx)
            sgn_s0 = 1.0 if (zst0 - cz) >= 0.0 else -1.0
            # Cycle 6: on Parkstrasse row houses only wrap the shopfront onto a second face that actually fronts the street
            street_ok_2 = True
            if park_shop and not force_corner_shop:
                street_ok_2 = (frs["nz"] * sgn_s0) >= 0.35
            if Ls >= 6.2 and Ls >= 0.70 * float(frp["L"]) and street_ok_2 and _face_projection_clear(sc, frs, Ls, 0.25):
                shop_eis.add(second_ei)
        # Cycle 6: Parkstrasse corridor row shops — the street-facing facade is identified by ray-marching outward to live
        # GM_ASPHALT (many narrow townhouses present their short gable end / staggered diagonal frontage, not the longest edge)
        if park_shop and not is_poly and not modern:
            zst = _z_park(cx)
            sgn_s = 1.0 if (zst - cz) >= 0.0 else -1.0
            best_k = None
            best_score = -1e9
            span_pick = {}
            for k in edge_ids:
                frk = bh.faces[str(k)]
                Lk = float(frk["L"])
                if Lk < 4.6:
                    continue
                align = frk["nz"] * sgn_s
                if align < 0.25:
                    continue
                mx, mz = _face_pt(frk, 0.5 * Lk, 0.0, 0.0)[0::2]
                d_hit = None
                for dd in (0.4, 0.8, 1.2, 1.6, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0, 12.0, 13.0):
                    if sc.is_asphalt(mx + frk["nx"] * dd, mz + frk["nz"] * dd):
                        d_hit = dd
                        break
                if d_hit is None:
                    continue
                # prefer closest to street, with a bonus for wider clear frontage
                sc_v = -d_hit + 0.08 * min(Lk, 18.0) + 0.6 * align
                if sc_v > best_score:
                    best_score = sc_v
                    best_k = k
                    span_pick = {"d_hit": d_hit}
            if best_k is not None:
                shop_eis = {best_k}
                # optionally wrap a genuine corner that is also close to the street
                for k in edge_ids:
                    if k == best_k:
                        continue
                    frk = bh.faces[str(k)]
                    Lk = float(frk["L"])
                    if Lk >= 6.0 and frk["nz"] * sgn_s >= 0.55 and _face_projection_clear(sc, frk, Lk, 0.25):
                        shop_eis.add(k)
                        break

    erker_ei = -1
    erker_spec = None
    want_erker = (not modern and not tiny and not is_poly and floors >= 3 and L_long >= 8.8 and
                  btype in ("apartments", "residential", "yes", "mixed", "detached", "apartments;garage") and
                  (hero_style or force_erker))
    if want_erker and force_recess is not False:
        frp0 = bh.faces[str(longest_ei)]
        if _face_projection_clear(sc, frp0, float(frp0["L"]), 1.45, 0.15):
            # one projecting oriel centered on the 2nd bay (or 3rd if wider)
            bays_e = max(1, min(4, int(round(float(frp0["L"]) / 4.6))))
            bw_e = float(frp0["L"]) / float(bays_e)
            ec_u = (1.5 if bays_e >= 3 else 1.0) * bw_e
            ew = min(2.7, max(1.9, bw_e * 0.62))
            if ec_u - ew * 0.5 > 0.7 and ec_u + ew * 0.5 < float(frp0["L"]) - 0.7:
                erker_ei = longest_ei
                erker_spec = (ec_u, ew, 0.78)

    use_recess_default = bool(force_recess is True) and not modern and not is_poly and floors >= 2

    for ei in edge_ids:
        fr = bh.faces[str(ei)]
        L = float(fr["L"])
        if L < 3.8:
            continue
        is_primary = (ei == longest_ei)
        is_shop_face = (ei in shop_eis)
        if modern:
            bay_div = 5.6
            bays = max(1, min(4, int(round(L / bay_div))))
            bw = L / float(bays)
            ww = min(bw * 0.64, 2.0)
            win_h = min(1.55, floor_h - 1.15)
        else:
            bay_div = 4.3 if hero_style else (4.9 if is_primary else 6.4)
            max_bays = 4 if is_primary else 3
            bays = max(1, min(max_bays, int(round(L / bay_div))))
            bw = L / float(bays)
            ww = min(bw * (0.50 if hero_style else 0.46), 1.34)
            win_h = min(1.46, floor_h - 1.2)

        start_fl = 0
        if is_shop_face:
            stext = shop_text or bld.get("shop_name") or ""
            if sign_bg:
                bg = tuple(sign_bg)
                fg = tuple(sign_fg) if sign_fg else (244, 242, 236)
            else:
                bg, fg = SIGN_PALETTE[idx % len(SIGN_PALETTE)]
            # Only generate a new sign texture on the primary face (or if not yet made for wrap face)
            want_sign = is_primary or (second_ei == ei)
            sign_key = _sign_key(sc, stext, bg=bg, fg=fg) if (stext and want_sign) else None
            u_s0, u_s1 = 0.42, L - 0.42
            y_sh_top = y_plinth + min(2.85, floor_h - 0.30)
            _emit_quad(sc, fr, u_s0, u_s1, y_plinth + 0.12, y_sh_top, 0.035, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
            n_mull = max(2, int(round((u_s1 - u_s0) / 2.4)))
            for m_i in range(1, n_mull):
                um = u_s0 + (u_s1 - u_s0) * m_i / n_mull
                _emit_quad(sc, fr, um - 0.06, um + 0.06, y_plinth + 0.12, y_sh_top, 0.048, "DarkMetalFrameDE")
            # Entrance door in shop front
            du = min(u_s1 - 0.9, max(u_s0 + 0.9, u_s0 + (u_s1 - u_s0) * (0.22 if ei == longest_ei else 0.68)))
            _emit_quad(sc, fr, du - 0.62, du + 0.62, y_plinth + 0.05, y_plinth + min(2.42, floor_h - 0.35), 0.075, "TimberDarkDE")
            fascia_h = 0.56
            y_fas0 = y_sh_top + 0.05
            if sign_key:
                n_panels = max(1, min(3, int(round((u_s1 - u_s0) / 8.5))))
                pw = (u_s1 - u_s0) / float(n_panels)
                for p_i in range(n_panels):
                    _emit_quad(sc, fr, u_s0 + p_i * pw + 0.2, u_s0 + (p_i + 1) * pw - 0.2, y_fas0, y_fas0 + fascia_h, 0.065, sign_key, uv_rect=(0.0, 0.0, 1.0, 1.0))
                # Cycle 4/5: projecting sloped striped fabric awning below bespoke fascia sign
                _add_sloped_awning(sc, fr, u_s0 + 0.25, u_s1 - 0.25, y_fas0 - 0.02, 1.15, 0.40, AWNING_MATS[(idx + ei) % 4], AWNING_MATS[((idx + ei) + 1) % 4])
                if second_ei == ei and _span_projection_clear(sc, fr, u_s0 + 0.35, u_s1 - 0.35, 1.02, 0.05):
                    _add_sloped_awning(sc, fr, u_s0 + 0.35, u_s1 - 0.35, y_fas0 - 0.02, 1.05, 0.36, AWNING_MATS[((idx + ei) + 1) % 4], AWNING_MATS[(idx + ei) % 4])
            elif atlas_key:
                # Shared crisp German shop atlas: readable local shop fascia on every commercial frontage
                cell = (idx * 3 + ei + (5 if not is_primary else 0)) % 16
                n_panels = max(1, min(3, int(round((u_s1 - u_s0) / 7.5))))
                pw = (u_s1 - u_s0) / float(n_panels)
                for p_i in range(n_panels):
                    c_i = (cell + p_i * 4) % 16
                    uv_r = _shop_atlas_uv(c_i)
                    _emit_quad(sc, fr, u_s0 + p_i * pw + 0.2, u_s0 + (p_i + 1) * pw - 0.2, y_fas0, y_fas0 + fascia_h, 0.065, atlas_key, uv_rect=uv_r)
                # Slim awning valance below fascia replaced by real projecting fabric awning
                _add_sloped_awning(sc, fr, u_s0 + 0.25, u_s1 - 0.25, y_fas0 - 0.02, 1.25, 0.42, AWNING_MATS[(idx + ei) % 4], AWNING_MATS[((idx + ei) + 1) % 4])
                if second_ei == ei:
                    _add_sloped_awning(sc, fr, u_s0 + 0.35, u_s1 - 0.35, y_fas0 - 0.02, 1.08, 0.38, AWNING_MATS[((idx + ei) + 1) % 4], AWNING_MATS[(idx + ei) % 4])
            else:
                _emit_quad(sc, fr, u_s0, u_s1, y_fas0 - 0.04, y_fas0 + fascia_h, 0.055, AWNING_MATS[(idx + ei) % 4])
                # Cycle 5: even when no atlas is bound, still emit a real projecting striped awning where clear
                _add_sloped_awning(sc, fr, u_s0 + 0.25, u_s1 - 0.25, y_fas0 - 0.04, 1.10, 0.38, AWNING_MATS[(idx + ei) % 4], AWNING_MATS[((idx + ei) + 1) % 4])
            start_fl = 1

        use_recess = bool(
            (use_recess_default or (hero_style and not modern and L >= 7.0 and ww >= 0.84 and win_h >= 1.05 and force_recess is not False))
            and is_primary and not is_shop_face and L >= 6.5 and ww >= 0.80 and win_h >= 1.05
        )
        erker_active = (erker_ei == ei and erker_spec is not None and is_primary)
        if erker_active:
            ec_u, ew, eproj = erker_spec

        for fl in range(start_fl, max(1, floors)):
            y_bot = y_plinth + fl * floor_h + max(0.62, (floor_h - win_h) * 0.42)
            if y_bot + win_h > y_top - 0.22:
                y_bot = max(y_plinth + 0.22, y_top - 0.22 - win_h)
            for bi in range(bays):
                uc = (bi + 0.5) * bw
                if erker_active and 1 <= fl <= min(floors, 3) and abs(uc - ec_u) < ew * 0.5 + 0.28:
                    continue
                u0, u1 = uc - ww * 0.5, uc + ww * 0.5
                if use_recess and 1 <= fl <= 4:
                    _emit_recessed_window(sc, fr, u0, u1, y_bot, y_bot + win_h, trim, frame_mat)
                    if hero_style or corridor:
                        # Decorative classical lintel / pediment bar above window
                        _emit_quad(sc, fr, u0 - 0.06, u1 + 0.06, y_bot + win_h + 0.02, y_bot + win_h + 0.16, 0.11, trim)
                        if fl >= 2:
                            _emit_quad(sc, fr, u0 - 0.12, u1 + 0.12, y_bot + win_h + 0.16, y_bot + win_h + 0.26, 0.15, trim)
                    continue
                glass_m = "THA7WindowAtlasDE"
                warm_mod = 5 if (modern and area >= 220.0 and (hero_style or corridor)) else 9
                if modern and ((idx + bi * 5 + fl * 3) % warm_mod == 0) and area >= 180.0:
                    # Warm-lit night office windows on modern blocks
                    glass_m = "WarmLitWindowDE"
                    _emit_quad(sc, fr, u0, u1, y_bot, y_bot + win_h, 0.035, glass_m)
                else:
                    _emit_quad(sc, fr, u0, u1, y_bot, y_bot + win_h, 0.035, glass_m, uv_rect=(0.05, 0.05, 0.45, 0.95))
                if modern:
                    # Anodized mullions + recessed spandrel contrast band
                    mw = 0.075 if is_modern_tower else 0.045
                    _emit_quad(sc, fr, uc - mw, uc + mw, y_bot, y_bot + win_h, 0.060 if is_modern_tower else 0.046, "AnodizedMullionDE")
                    if L >= 5.0 and ww > 1.15:
                        _emit_quad(sc, fr, u0 - 0.075, u0 - 0.005, y_bot, y_bot + win_h, 0.060, "AnodizedMullionDE")
                        _emit_quad(sc, fr, u1 + 0.005, u1 + 0.075, y_bot, y_bot + win_h, 0.060, "AnodizedMullionDE")
                    _emit_quad(sc, fr, u0 - 0.075, u1 + 0.075, y_bot + win_h - 0.005, y_bot + win_h + 0.19, 0.072, "AnodizedMullionDE")
                    if is_modern_tower and ei in (longest_ei, second_ei):
                        # Cycle 6: crisp ribbon-glazing look on flagship towers — continuous bright alu sill rail,
                        # light vertical bay pier, twin slim intermediate mullions
                        _emit_quad(sc, fr, u0 - 0.12, u1 + 0.12, y_bot - 0.17, y_bot + 0.015, 0.115, "BrightSashDE")
                        _emit_quad(sc, fr, u0 - 0.09, u1 + 0.09, y_bot - 0.21, y_bot - 0.17, 0.095, "AnodizedMullionDE")
                        if uc + 0.06 < L:
                            _emit_quad(sc, fr, u0 - bw * 0.5 - 0.11, u0 - bw * 0.5 + 0.11, y_bot - 0.02, y_bot + win_h + 0.04, 0.10, "WhiteTrimStuccoDE")
                        if ww > 1.30:
                            _emit_quad(sc, fr, u0 + ww * 0.25 - 0.045, u0 + ww * 0.25 + 0.045, y_bot, y_bot + win_h, 0.054, "AnodizedMullionDE")
                            _emit_quad(sc, fr, u0 + ww * 0.75 - 0.045, u0 + ww * 0.75 + 0.045, y_bot, y_bot + win_h, 0.054, "AnodizedMullionDE")
                    # Cycle 6: continuous horizontal spandrel ribbon band EVERY floor, emitted ONCE per face (bi == 0)
                    # — previously it sat inside the per-bay loop (duplicated `bays`x) and only on the two longest faces.
                    if bi == 0 and (is_modern_tower or area >= 200.0 or hero_style):
                        y_sp_lo = y_plinth + fl * floor_h + (0.05 if is_modern_tower else 0.16)
                        y_sp_hi = y_bot - (0.13 if is_modern_tower else 0.10)
                        if y_sp_hi - y_sp_lo > 0.16:
                            _emit_quad(sc, fr, 0.0, L, y_sp_lo, y_sp_hi, 0.052, "SpandrelPanelDE", uv_rect=(0.0, 0.0, max(1.0, L / 2.5), 1.0))
                        if is_modern_tower:
                            # dark shadow reveal under the aluminium ribbon + bright horizontal fin at window head
                            _emit_quad(sc, fr, 0.0, L, y_sp_lo - 0.045, y_sp_lo + 0.02, 0.070, "AnodizedMullionDE")
                            _emit_quad(sc, fr, 0.0, L, y_sp_hi - 0.075, y_sp_hi + 0.015, 0.090, "BrightSashDE")
                            _emit_quad(sc, fr, 0.0, L, y_bot + win_h + 0.14, y_bot + win_h + 0.215, 0.082, "AnodizedMullionDE")
                else:
                    # Crisp white/cream framed casement with projecting sill (all faces get a sill)
                    _emit_quad(sc, fr, u0 - 0.055, u1 + 0.055, y_bot - 0.10, y_bot - 0.01, 0.095, frame_mat)
                    if hero_style or corridor or is_primary:
                        _emit_quad(sc, fr, uc - 0.038, uc + 0.038, y_bot, y_bot + win_h, 0.050, frame_mat)
                        _emit_quad(sc, fr, u0 - 0.07, u1 + 0.07, y_bot + win_h + 0.01, y_bot + win_h + 0.13, 0.10, trim)
                    if hero_style or corridor:
                        _emit_quad(sc, fr, u0 - 0.04, u0 + 0.03, y_bot, y_bot + win_h, 0.046, frame_mat)
                        _emit_quad(sc, fr, u1 - 0.03, u1 + 0.04, y_bot, y_bot + win_h, 0.046, frame_mat)
                        # transom bar on upper floors
                        if fl >= 2 and win_h > 1.30:
                            ym_w = y_bot + win_h * 0.68
                            _emit_quad(sc, fr, u0, u1, ym_w - 0.024, ym_w + 0.024, 0.052, frame_mat)

        # Period stucco cornice + floor string course
        if not modern and not is_poly and L >= 4.4:
            if hero_style or is_primary or corridor:
                _emit_quad(sc, fr, 0.0, L, y_top - 0.30, y_top + 0.02, 0.20, trim)
                if hero_style or corridor:
                    _emit_quad(sc, fr, 0.0, L, y_top - 0.44, y_top - 0.30, 0.12, trim)
                if floors >= 2 and (hero_style or is_primary or corridor):
                    ys = y_plinth + floor_h * 1.0
                    _emit_quad(sc, fr, 0.0, L, ys - 0.08, ys + 0.10, 0.10, trim)
                if floors >= 3 and (hero_style or corridor):
                    ys2 = y_plinth + floor_h * 2.0
                    _emit_quad(sc, fr, 0.0, L, ys2 - 0.06, ys2 + 0.08, 0.085, trim)
        elif modern and L >= 5.0:
            # Flat-roof parapet coping + roof edge fascia band
            _emit_quad(sc, fr, 0.0, L, y_top + 0.02, y_top + 0.20, 0.12, "AnodizedMullionDE")
            if area >= 260.0 and floors >= 3:
                _emit_quad(sc, fr, 0.0, L, y_plinth + floor_h * 1.0 - 0.14, y_plinth + floor_h * 1.0 + 0.14, 0.09, "SpandrelPanelDE", uv_rect=(0.0, 0.0, max(1.0, L / 2.5), 1.0))
        # Cycle 6: extra Neo-Renaissance/Baroque entablature, pilaster strips and belt courses for tall landmark townhouses (Parkstrasse 45)
        if cornice_hero and not modern and not is_poly and L >= 4.4:
            # 3-step projecting entablature under the eave
            _emit_quad(sc, fr, 0.0, L, y_top - 0.68, y_top - 0.48, 0.14, "SandstoneTrimDE")
            _emit_quad(sc, fr, 0.0, L, y_top - 0.48, y_top - 0.32, 0.25, "WhiteTrimStuccoDE")
            _emit_quad(sc, fr, 0.0, L, y_top - 0.54, y_top - 0.44, 0.31, "SandstoneTrimDE")
            # Corner pilaster / quoin strips
            for uq in (0.0, L - 0.46):
                _emit_quad(sc, fr, uq, uq + 0.46, y_plinth + 0.30, y_top - 0.68, 0.075, "SandstoneTrimDE")
                _emit_quad(sc, fr, uq + 0.06, uq + 0.40, y_plinth + 0.36, y_top - 0.74, 0.115, "WhiteTrimStuccoDE")
            # Additional belt courses above floor 2 (hero belt courses cover floors 1-2)
            for fk in (3, 4, 5):
                yb_k = y_plinth + fk * floor_h
                if yb_k + 0.16 < y_top - 0.72:
                    _emit_quad(sc, fr, 0.0, L, yb_k - 0.07, yb_k + 0.09, 0.125, "SandstoneTrimDE")
                    _emit_quad(sc, fr, 0.0, L, yb_k + 0.09, yb_k + 0.14, 0.085, "WhiteTrimStuccoDE")
            # Sill course band under the top floor windows
            yb_tf = y_plinth + (floors - 1) * floor_h
            if yb_tf > y_plinth + floor_h * 1.5:
                _emit_quad(sc, fr, 0.0, L, yb_tf + 0.30, yb_tf + 0.42, 0.13, "SandstoneTrimDE")

        # Balconies on secondary or primary face when no Erker conflict
        if hero_style and not modern and is_primary and floors >= 3 and bays >= 3 and L >= 11.0 and not erker_active and \
                (force_erker or detail >= 1 or not is_poly) and \
                btype in ("apartments", "residential", "yes", "detached", "apartments;garage") and \
                _face_projection_clear(sc, fr, L, 1.15) and (force_erker or detail >= 1 or idx % 3 == 0):
            balc_bays = [1] if bays >= 3 else [0]
            if bays >= 4:
                balc_bays = [1, 3]
            for bi in balc_bays:
                uc = (bi + 0.5) * bw
                for fl in range(1, min(floors, 4)):
                    y_fl = y_plinth + fl * floor_h
                    # Stone balcony slab with corbel brackets
                    _emit_quad(sc, fr, uc - 1.05, uc + 1.05, y_fl - 0.16, y_fl + 0.04, 0.92, trim)
                    _emit_quad(sc, fr, uc - 1.02, uc - 0.82, y_fl - 0.42, y_fl - 0.16, 0.55, trim)
                    _emit_quad(sc, fr, uc + 0.82, uc + 1.02, y_fl - 0.42, y_fl - 0.16, 0.55, trim)
                    # Wrought-iron balustrade rails + top handrail
                    _emit_quad(sc, fr, uc - 1.00, uc + 1.00, y_fl + 0.04, y_fl + 1.00, 0.90, "WroughtIronDE")
                    for k_rail in range(5):
                        ur = uc - 0.94 + 1.88 * k_rail / 4.0
                        _emit_quad(sc, fr, ur - 0.028, ur + 0.028, y_fl + 0.04, y_fl + 0.98, 0.955, "WroughtIronDE")
                    _emit_quad(sc, fr, uc - 1.02, uc + 1.02, y_fl + 0.96, y_fl + 1.03, 0.97, "WroughtIronDE")

        if hero_style and is_primary and not is_shop_face and not modern and L >= 7.0 and _face_projection_clear(sc, fr, L, 0.6):
            uc = L * 0.5
            _emit_quad(sc, fr, uc - 0.70, uc + 0.70, y_plinth + 0.04, y_plinth + 2.25, 0.05, "TimberDarkDE")
            _emit_quad(sc, fr, uc - 0.86, uc + 0.86, y_plinth + 2.28, y_plinth + 2.46, 0.45, "CanvasCreamDE")

    # Projecting Erker oriel bay on primary street face
    if erker_spec is not None and erker_ei >= 0 and floors >= 3:
        fr_e = bh.faces[str(erker_ei)]
        ec_u, ew, eproj = erker_spec
        y_e_bot = y_plinth + floor_h * 1.0 + 0.02
        y_e_top = y_plinth + floor_h * min(floors, 4) - 0.05
        cap_m = "VerdigrisCopperDE" if (idx % 2 == 0) else "SlateMansardDE"
        _add_oriel_erker(sc, fr_e, ec_u, y_e_bot, y_e_top, ew, eproj, floor_h, trim, frame_mat, cap_m)

    # Roofscape: chimneys + dormers + HVAC
    y_ridge = y_top + est_roof
    if roof_poly_pitched and roof == "flat":
        pm = roof_mat if roof_mat != "concrete_conc" else ("roof_slate_de" if (h_total >= 14.0 or idx % 2 == 0) else "roof_clay_de")
        _add_poly_roof(sc, corners, y_top + 0.01, est_roof, pm)
    if roof in ("gable", "hip") and not tiny and (area >= 60.0 or hero_style):
        ch_mat = "brick_red_de" if wall_mat != "brick_red_de" else "plaster_warm_de"
        _add_box_local_rot(sc, cx, y_ridge - 0.10, cz, 0.72, 1.55, 0.72, yaw_rad, ch_mat, uv_scale=0.5)
        if (hero_style or area >= 110.0) and L_long >= 15.0:
            ox = math.cos(yaw_rad) * (L_long * 0.27)
            oz = math.sin(yaw_rad) * (L_long * 0.27)
            _add_box_local_rot(sc, cx + ox, y_ridge - 0.15, cz + oz, 0.66, 1.40, 0.66, yaw_rad, ch_mat, uv_scale=0.5)
        # Classic roof dormers (Gaupe) facing the primary street face
        want_dorm = (hero_style or detail >= 1 or force_erker or corridor)
        if want_dorm and not is_poly and L_long >= 8.0 and W_short >= 6.2 and est_roof >= 1.45 and not cornice_hero:
            n_dorm = 2 if (L_long >= 15.5 and (force_erker or detail >= 1 or corridor)) else 1
            try:
                _add_dormer_row(sc, cx, cz, yaw_rad, L_long, W_short, y_top, est_roof, n_dorm, wall_mat, bh.faces[str(longest_ei)])
            except Exception as e:
                print("  dormer warn:", e)
        # Cycle 6: tall pedimented Gaupen dormers on landmark townhouses (Parkstrasse 45), set INTO the roof slope:
        # front face `inset` m behind the wall plane and body extending uphill, so nothing floats past the eave.
        if cornice_hero and roof in ("gable", "hip") and not is_poly:
            fr_d = bh.faces[str(longest_ei)]
            Ld = float(fr_d["L"])
            half_span = W_short * 0.5
            inset_d = min(2.05, max(1.0, half_span * 0.32))
            # on a hip roof keep dormers inside the trapezoid long-slope zone (clear of the end triangles)
            hip_shift = (half_span * 0.62) if roof == "hip" else 0.0
            u_lo = hip_shift + 1.0
            u_hi = Ld - hip_shift - 1.0
            if u_hi - u_lo >= 1.6:
                z_w = u_hi - u_lo
                nd_h = 3 if z_w >= 9.5 else (2 if z_w >= 4.4 else 1)
                for kd in range(nd_h):
                    ud_h = u_lo + z_w * ((kd + 0.5) / float(nd_h))
                    try:
                        _add_slope_dormer(sc, fr_d, ud_h, 1.32, 1.92, 1.50, inset_d, y_top, est_roof, half_span, wall_mat, roof_mat)
                    except Exception as e:
                        print("  dormer warn:", e)
                # matching rear-side roof dormers on the opposite long face
                fr_back = None
                for k_e in edge_ids:
                    if k_e != longest_ei and abs(float(bh.faces[str(k_e)]["L"]) - Ld) < 1.6 and \
                            bh.faces[str(k_e)]["nx"] * fr_d["nx"] + bh.faces[str(k_e)]["nz"] * fr_d["nz"] < -0.7:
                        fr_back = bh.faces[str(k_e)]
                        break
                if fr_back is not None:
                    Lb = float(fr_back["L"])
                    lb_lo = hip_shift + 1.0
                    lb_hi = Lb - hip_shift - 1.0
                    if lb_hi - lb_lo >= 1.6:
                        nb_h = 2 if (lb_hi - lb_lo) >= 4.4 else 1
                        for kd in range(nb_h):
                            ud_h = lb_lo + (lb_hi - lb_lo) * ((kd + 0.5) / float(nb_h))
                            try:
                                _add_slope_dormer(sc, fr_back, ud_h, 1.26, 1.80, 1.42, inset_d, y_top, est_roof, half_span, wall_mat, roof_mat)
                            except Exception as e:
                                pass
    elif roof == "flat" and not is_poly:
        if area >= 160.0:
            _add_box_local_rot(sc, cx, y_top + 0.85, cz, 2.7, 1.3, 1.9, yaw_rad, "GalvSteelDE", uv_scale=0.5)
        if area >= 420.0:
            ox = math.cos(yaw_rad + math.pi * 0.5) * 3.2
            oz = math.sin(yaw_rad + math.pi * 0.5) * 3.2
            _add_box_local_rot(sc, cx + ox, y_top + 0.95, cz + oz, 2.8, 1.5, 2.4, yaw_rad, "concrete_conc", uv_scale=0.5)
        if modern and area >= 240.0 and floors >= 3:
            # Rooftop solar / green-roof sedum panel + parapet tech box
            _add_box_local_rot(sc, cx - math.cos(yaw_rad) * 1.5, y_top + 0.32, cz - math.sin(yaw_rad) * 1.5, L_long * 0.42, 0.24, W_short * 0.42, yaw_rad, "grass", uv_scale=0.3)

    bname_l = (bld.get("name") or "").lower()
    if is_modern_tower and not tiny:
        yt = y_top + 0.55   # top of flat parapet
        c_, s_ = math.cos(yaw_rad), math.sin(yaw_rad)
        def _tower_pt(ox, oz):
            return (cx + c_ * ox - s_ * oz, cz + s_ * ox + c_ * oz)
        if bid_l == "way/711240676" or "westendturm" in bname_l:
            # Westendturm 37 m residential high-rise: crowned penthouse + louvered roof plant + mast
            _add_box_local_rot(sc, cx, yt + 0.85, cz, 14.5, 1.7, 10.5, yaw_rad, "plaster_cream_de", uv_scale=0.4)
            _add_box_local_rot(sc, cx, yt + 1.80, cz, 15.1, 0.24, 11.1, yaw_rad, "AnodizedMullionDE", uv_scale=0.5)
            _add_box_local_rot(sc, cx, yt + 3.05, cz, 8.8, 1.7, 6.8, yaw_rad, "DarkMetalFrameDE", uv_scale=0.5)
            for kx in (-4.3, 0.0, 4.3):
                px_, pz_ = _tower_pt(kx, 0.0)
                _add_box_local_rot(sc, px_, yt + 2.75, pz_, 3.4, 0.95, 7.2, yaw_rad, "GalvSteelDE", uv_scale=0.4)
            px_, pz_ = _tower_pt(-2.2, 2.6)
            _add_box_local_rot(sc, px_, yt + 1.55, pz_, 3.2, 1.1, 2.2, yaw_rad, "concrete_conc", uv_scale=0.4)
            px_, pz_ = _tower_pt(4.9, -3.1)
            _add_box_local_rot(sc, px_, yt + 1.20, pz_, 2.6, 0.9, 2.0, yaw_rad, "SolarPanelDE", uv_scale=0.4)
            lxc, lyc, lzc = sc.to_local(cx, yt + 3.6, cz)
            sc.mesh.add_cylinder_world(lxc, lyc, lzc, lzc + 5.0, 0.10, "GalvSteelDE", segs=6, cap_top=True)
            _add_box_local_rot(sc, cx, yt + 6.1, cz, 0.5, 0.09, 0.5, yaw_rad, "AwningRedDE", uv_scale=0.5)
        elif bid_l == "way/50915413" or "fraunhofer" in bname_l:
            # Fraunhofer IEE 28.7 m research tower: full solar array + twin HVAC louver boxes + penthouse
            px_, pz_ = _tower_pt(-1.2, 0.0)
            _add_box_local_rot(sc, px_, yt + 0.30, pz_, L_long * 0.70, 0.22, W_short * 0.42, yaw_rad, "SolarPanelDE", uv_scale=0.4)
            px_, pz_ = _tower_pt(1.6, W_short * 0.24)
            _add_box_local_rot(sc, px_, yt + 0.24, pz_, L_long * 0.58, 0.18, W_short * 0.20, yaw_rad, "SolarPanelDE", uv_scale=0.4)
            for ox_, oz_ in ((L_long * 0.20, 1.2), (-L_long * 0.24, -1.4)):
                px_, pz_ = _tower_pt(ox_, oz_)
                _add_box_local_rot(sc, px_, yt + 0.80, pz_, 3.1, 1.15, 2.3, yaw_rad, "GalvSteelDE", uv_scale=0.4)
                _add_box_local_rot(sc, px_, yt + 1.42, pz_, 3.3, 0.12, 2.5, yaw_rad, "AnodizedMullionDE", uv_scale=0.5)
            px_, pz_ = _tower_pt(-L_long * 0.05, 0.4)
            _add_box_local_rot(sc, px_, yt + 1.45, pz_, 5.4, 1.8, 4.2, yaw_rad, "plaster_cream_de", uv_scale=0.4)
            _add_box_local_rot(sc, px_, yt + 2.42, pz_, 5.7, 0.16, 4.5, yaw_rad, "AnodizedMullionDE", uv_scale=0.5)
        else:
            # Generic modern corridor towers (Goethe apartments, ver.di-adjacent offices): parapet plant + louvers
            _add_box_local_rot(sc, cx, yt + 0.65, cz, min(7.0, L_long * 0.42), 1.15, min(4.6, W_short * 0.40), yaw_rad, "GalvSteelDE", uv_scale=0.4)
            _add_box_local_rot(sc, cx, yt + 1.29, cz, min(7.4, L_long * 0.44), 0.12, min(4.9, W_short * 0.42), yaw_rad, "AnodizedMullionDE", uv_scale=0.5)
            px_, pz_ = _tower_pt(L_long * 0.26, -W_short * 0.20)
            _add_box_local_rot(sc, px_, yt + 0.30, pz_, min(4.2, L_long * 0.26), 0.22, min(2.6, W_short * 0.26), yaw_rad, "SolarPanelDE", uv_scale=0.4)
            lxc, lyc, lzc = sc.to_local(cx, yt + 1.3, cz)
            sc.mesh.add_cylinder_world(lxc, lyc, lzc, lzc + 2.2, 0.07, "GalvSteelDE", segs=6, cap_top=True)
    return bh


# ==============================================================================
# Hero landmarks
# ==============================================================================

def _add_gewerkschaftshaus(sc: MapScene, bld: dict, bbox: list[float], rects: list[dict]):
    bh = _make_building(
        sc, bld, bbox, 900, rects,
        hero_style=True, modern_override=True, prefer_poly=True,
        wall_override="plaster_cream_de", roof_override="flat",
        roof_mat_override="RoofDarkMembraneDE", trim_mat="concrete_conc",
        allow_shop=False,
    )
    if bh is None:
        return None
    ei = _pick_portal_face(sc, bh, pref_nx=-0.2, pref_nz=-1.0, min_len=10.0, proj=1.8)
    if ei is not None:
        fr = bh.faces[str(ei)]
        L = float(fr["L"])
        sign_key = _sign_key(sc, "ver.di GEWERKSCHAFTSHAUS", bg=(238, 238, 232), fg=(22, 92, 58))
        _emit_portal(sc, fr, L, bh.plinth_top_y, sign_key, door_w=9.0)
        db_key = _sign_key(sc, "DB", bg=(186, 22, 28), fg=(250, 250, 248))
        if db_key:
            uc = min(L - 3.0, max(3.0, L * 0.5 + 8.0))
            _emit_quad(sc, fr, uc - 1.3, uc + 1.3, bh.plinth_top_y + 3.35, bh.plinth_top_y + 4.25, 0.10, db_key, uv_rect=(0.0, 0.0, 1.0, 1.0))
        # Second fascia sign on another long face
        ei2 = None
        bestL = 0.0
        for k in range(int(bh.n_edges)):
            if k == ei:
                continue
            fr2 = bh.faces[str(k)]
            if float(fr2["L"]) > bestL and float(fr2["L"]) >= 9.0 and _face_projection_clear(sc, fr2, float(fr2["L"]), 0.3):
                # keep to mid facade stretches to avoid long stretched signs
                bestL = float(fr2["L"])
                ei2 = k
        if ei2 is not None:
            fr2 = bh.faces[str(ei2)]
            L2 = float(fr2["L"])
            sk2 = _sign_key(sc, "GEWERKSCHAFTSHAUS", bg=(238, 238, 232), fg=(22, 92, 58))
            if sk2:
                uc2 = L2 * 0.5
                _emit_quad(sc, fr2, uc2 - 3.8, uc2 + 3.8, bh.plinth_top_y + 3.25, bh.plinth_top_y + 3.95, 0.09, sk2, uv_rect=(0.0, 0.0, 1.0, 1.0))
    # Rooftop plant from real polygon AABB interior
    xs = [p[0] for p in bld["polygon_world"]]
    zs = [p[1] for p in bld["polygon_world"]]
    yt = bh.eave_y + 0.55
    for ox, oz, sx, sy, sz in ((-8.0, 22.0, 5.0, 1.8, 3.2), (6.0, 12.0, 4.2, 1.5, 2.8), (-4.0, -22.0, 6.0, 2.0, 3.4)):
        _add_box_local_rot(sc, 0.5 * (min(xs) + max(xs)) + ox, yt + sy * 0.5, 0.5 * (min(zs) + max(zs)) + oz, sx, sy, sz, 0.0, "GalvSteelDE", uv_scale=0.4)
    return bh


def _add_penny_block(sc: MapScene, bld: dict, bbox: list[float], rects: list[dict]):
    bh = _make_building(
        sc, bld, bbox, 901, rects,
        hero_style=True, modern_override=True, prefer_poly=True,
        wall_override="plaster_grey_de", roof_override="flat",
        roof_mat_override="RoofDarkMembraneDE", trim_mat="concrete_conc",
        allow_shop=False,
    )
    if bh is None:
        return None
    ei = _pick_portal_face(sc, bh, pref_nx=0.1, pref_nz=1.0, min_len=10.0, proj=1.8)
    if ei is not None:
        fr = bh.faces[str(ei)]
        L = float(fr["L"])
        pen_key = _sign_key(sc, "PENNY", bg=(190, 20, 28), fg=(255, 222, 52))
        _emit_portal(sc, fr, L, bh.plinth_top_y, pen_key, door_w=8.0)
        amp_key = _sign_key(sc, "AMPLIFON", bg=(242, 245, 248), fg=(18, 62, 126))
        if amp_key:
            u_a = min(L - 4.0, max(4.0, L - 12.0))
            _emit_quad(sc, fr, u_a - 2.4, u_a + 2.4, bh.plinth_top_y + 3.30, bh.plinth_top_y + 4.02, 0.095, amp_key, uv_rect=(0.0, 0.0, 1.0, 1.0))
        # Yellow/red fascia strip accents above ground floor on primary face
        _emit_quad(sc, fr, 0.6, L - 0.6, bh.plinth_top_y + 3.08, bh.plinth_top_y + 3.22, 0.075, "PennyRedDE")
    # Second face: Lifestyle / Amplifon entrance sign
    ei2 = None
    bestL = 0.0
    for k in range(int(bh.n_edges)):
        if k == ei:
            continue
        fr2 = bh.faces[str(k)]
        if float(fr2["L"]) > bestL and float(fr2["L"]) >= 8.0 and _face_projection_clear(sc, fr2, float(fr2["L"]), 0.3):
            bestL = float(fr2["L"])
            ei2 = k
    if ei2 is not None:
        fr2 = bh.faces[str(ei2)]
        L2 = float(fr2["L"])
        sk = _sign_key(sc, "AMPLIFON  LIFESTYLE", bg=(242, 245, 248), fg=(18, 62, 126))
        if sk:
            uc = L2 * 0.5
            _emit_quad(sc, fr2, uc - 3.2, uc + 3.2, bh.plinth_top_y + 3.22, bh.plinth_top_y + 3.92, 0.095, sk, uv_rect=(0.0, 0.0, 1.0, 1.0))
        _emit_quad(sc, fr2, 0.6, L2 - 0.6, bh.plinth_top_y + 3.06, bh.plinth_top_y + 3.20, 0.075, "PennyYellowDE")
    xs = [p[0] for p in bld["polygon_world"]]
    zs = [p[1] for p in bld["polygon_world"]]
    yt = bh.eave_y + 0.55
    for ox, oz, sx, sy, sz in ((-10.0, 10.0, 4.6, 1.6, 3.0), (4.0, 8.0, 3.8, 1.4, 2.6), (14.0, 2.0, 4.2, 1.8, 3.2)):
        _add_box_local_rot(sc, 0.5 * (min(xs) + max(xs)) + ox, yt + sy * 0.5, 0.5 * (min(zs) + max(zs)) + oz, sx, sy, sz, 0.0, "GalvSteelDE", uv_scale=0.4)
    return bh


def _add_church_hero(sc: MapScene, bld: dict, bbox: list[float], rects: list[dict]) -> None:
    # Bespoke Ev.-Freik. Gemeinde Kassel-West church complex on tliX footprint
    nave_raw = [(4957.0, -7086.6), (4971.6, -7086.6), (4971.6, -7074.2), (4957.0, -7074.2)]
    nave_fp = _shrink_corners_clear(sc, nave_raw, bbox)
    if nave_fp is None:
        nave_fp = [(4958.5, -7085.2), (4970.2, -7085.2), (4970.2, -7075.4), (4958.5, -7075.4)]
    nave = sc.add_building(
        nave_fp, floors=3, floor_h=3.55, roof="gable", roof_mat="roof_slate_de",
        wall_mat="stone_wall_de", plinth_h=0.8, mask=False, collider=False,
        name="ks015_christuskirche_nave",
    )
    nave.add_window_grid("N", floors=3, bays=4, style="arched", recess=0.16, frame_mat="WhiteFrameDE")
    nave.add_window_grid("S", floors=3, bays=4, style="arched", recess=0.16, frame_mat="WhiteFrameDE")
    nave.add_window_grid("E", floors=3, bays=2, style="arched", recess=0.16, frame_mat="WhiteFrameDE")
    nave.add_window_grid("W", floors=3, bays=2, style="ceremonial", recess=0.16, frame_mat="WhiteFrameDE")
    rects.append({"cx": 4964.3, "cz": -7080.4, "L": 14.6, "W": 12.4, "c": 1.0, "s": 0.0})
    _register_collider_obb(sc, "ks015_church_nave", nave_fp, nave.ground_y_min, 12.6, False)

    # Cornice band & belfry tower at NW corner
    _add_box_local_rot(sc, 4964.3, nave.eave_y + 0.05, -7080.4, 15.2, 0.42, 13.0, 0.0, "SandstoneTrimDE", uv_scale=0.4)
    tx, tz = 4960.2, -7076.6
    tg = sc.ground_y(tx, tz)
    tw = 4.5
    _add_box_local_rot(sc, tx, tg - 1.5 + (23.4 + 1.5) * 0.5, tz, tw, 23.4 + 1.5, tw, 0.0, "stone_wall_de", uv_scale=0.35)
    for cy_rel, bw, bh_ in ((8.0, tw + 0.42, 0.42), (15.6, tw + 0.46, 0.48), (19.6, tw + 0.62, 0.62)):
        _add_box_local_rot(sc, tx, tg + cy_rel, tz, bw, bh_, bw, 0.0, "SandstoneTrimDE", uv_scale=0.4)
    # Belfry louvre openings (4 sides)
    for dx, dz, sx_, sz_ in ((0.0, -tw * 0.5 - 0.03, 1.6, 0.10), (0.0, tw * 0.5 + 0.03, 1.6, 0.10),
                             (-tw * 0.5 - 0.03, 0.0, 0.10, 1.6), (tw * 0.5 + 0.03, 0.0, 0.10, 1.6)):
        _add_box_local_rot(sc, tx + dx, tg + 17.2, tz + dz, sx_, 2.5, sz_, 0.0, "DarkMetalFrameDE")
        _add_box_local_rot(sc, tx + dx * 1.02, tg + 12.0, tz + dz * 1.02, max(0.9, sx_), 1.9, max(0.12, sz_), 0.0, "DarkMetalFrameDE")
    # Clock face south side
    _add_box_local_rot(sc, tx, tg + 21.8, tz + tw * 0.5 + 0.06, 1.5, 1.5, 0.14, 0.0, "ClockFaceDE" if False else "WhiteFrameDE")
    # Green patina pyramidal spire + gold finial cross
    _add_sloped_roof_pyramid(sc, tx, tg + 23.5, tz, tw * 0.56, tw * 0.56, 5.2, 0.0, "VerdigrisCopperDE")
    lx, ly, lz = sc.to_local(tx, tg + 28.5, tz)
    sc.mesh.add_cylinder_world(lx, ly, lz - 0.5, lz + 2.3, 0.055, "GoldFinialDE", segs=6, cap_top=True)
    _add_box_local_rot(sc, tx, tg + 30.1, tz, 1.1, 0.11, 0.11, 0.0, "GoldFinialDE")
    _add_box_local_rot(sc, tx, tg + 30.1, tz, 0.11, 1.1, 0.11, 0.0, "GoldFinialDE")
    rects.append({"cx": tx, "cz": tz, "L": 4.9, "W": 4.9, "c": 1.0, "s": 0.0})
    sc.register_collision_box("ks015_church_tower", "structure", tx, tz, 4.6, 4.6, 0.0, tg, 30.0)

    # Low parish hall wing on east side (wall + flat roof)
    wx0, wx1, wz0, wz1 = 4970.8, 4973.8, -7084.5, -7077.5
    if _rect_clear_of_asphalt(sc, [(wx0, wz0), (wx1, wz0), (wx1, wz1), (wx0, wz1)], pad=0.25):
        gy = sc.ground_y(0.5 * (wx0 + wx1), 0.5 * (wz0 + wz1))
        _add_box_local_rot(sc, 0.5 * (wx0 + wx1), gy + 2.4, 0.5 * (wz0 + wz1), wx1 - wx0, 6.8, wz1 - wz0, 0.0, "plaster_warm_de", uv_scale=0.4)
        _add_box_local_rot(sc, 0.5 * (wx0 + wx1), gy + 5.85, 0.5 * (wz0 + wz1), wx1 - wx0 + 0.4, 0.22, wz1 - wz0 + 0.4, 0.0, "SandstoneTrimDE", uv_scale=0.4)
        _add_box_local_rot(sc, 0.5 * (wx0 + wx1), gy + 5.78, 0.5 * (wz0 + wz1), wx1 - wx0 + 0.1, 0.14, wz1 - wz0 + 0.1, 0.0, "roof_slate_de", uv_scale=0.4)
        rects.append({"cx": 0.5 * (wx0 + wx1), "cz": 0.5 * (wz0 + wz1), "L": wx1 - wx0, "W": wz1 - wz0, "c": 1.0, "s": 0.0})
    # Schwälmer Brotladen shopfront on west face toward the forecourt
    frW = nave.faces["W"]
    if _face_projection_clear(sc, frW, float(frW["L"]), 0.25):
        sk = _sign_key(sc, "SCHWAELMER BROTLADEN", bg=(92, 54, 22), fg=(248, 236, 208))
        _emit_quad(sc, frW, 0.5, float(frW["L"]) - 0.5, nave.plinth_top_y + 0.12, nave.plinth_top_y + 2.75, 0.05, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
        if sk:
            _emit_quad(sc, frW, 1.0, float(frW["L"]) - 1.0, nave.plinth_top_y + 2.9, nave.plinth_top_y + 3.48, 0.07, sk, uv_rect=(0.0, 0.0, 1.0, 1.0))
        _emit_quad(sc, frW, float(frW["L"]) * 0.5 - 0.75, float(frW["L"]) * 0.5 + 0.75, nave.plinth_top_y + 0.05, nave.plinth_top_y + 2.35, 0.07, "TimberDarkDE")


def _add_cafe_pavilion(sc: MapScene, bld: dict, bbox: list[float], rects: list[dict]) -> None:
    corners, is_poly = _fit_footprint(sc, bld, bbox, prefer_poly=False)
    if corners is None:
        print("  [KS-015] cafe pavilion skipped (asphalt)")
        return
    bh = _make_building(
        sc, bld, bbox, 902, rects,
        hero_style=False, modern_override=False, corners_override=corners, is_poly_override=False,
        wall_override="plaster_warm_de", roof_override="flat", roof_mat_override="SlateMansardDE",
        shop_text="CAFE LANGE", sign_bg=(92, 20, 24), sign_fg=(246, 230, 204),
        height_override=3.61, trim_mat="TimberDarkDE", allow_shop=True,
    )
    if bh is None:
        return
    # North facing shopfront toward Friedrich-Ebert-Strasse
    best_fr = None
    best_nz = -9.0
    for k in range(int(bh.n_edges)):
        frk = bh.faces[str(k)]
        if frk["nz"] > best_nz and float(frk["L"]) >= 6.0:
            best_nz = frk["nz"]
            best_fr = frk
    if best_fr is not None and _face_projection_clear(sc, best_fr, float(best_fr["L"]), 0.35):
        L = float(best_fr["L"])
        yp = bh.plinth_top_y
        _emit_quad(sc, best_fr, 0.4, L - 0.4, yp + 0.12, yp + 2.55, 0.04, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
        nm = max(2, int(round((L - 0.8) / 2.2)))
        for k in range(1, nm):
            um = 0.4 + (L - 0.8) * k / float(nm)
            _emit_quad(sc, best_fr, um - 0.06, um + 0.06, yp + 0.12, yp + 2.55, 0.055, "DarkMetalFrameDE")
        # Burgundy awning band + signs
        _emit_quad(sc, best_fr, 0.2, L - 0.2, yp + 2.72, yp + 3.12, 0.10, "AwningRedDE")
        sk1 = _sign_key(sc, "CAFE LANGE", bg=(92, 20, 24), fg=(246, 230, 204))
        if sk1:
            _emit_quad(sc, best_fr, max(0.5, L * 0.08), min(L - 0.5, L * 0.66), yp + 2.84, yp + 3.42, 0.13, sk1, uv_rect=(0.0, 0.0, 1.0, 1.0))
        sk2 = _sign_key(sc, "STEY", bg=(30, 34, 38), fg=(236, 222, 190))
        if sk2:
            _emit_quad(sc, best_fr, min(L - 4.2, max(L * 0.72, 2.5)), min(L - 0.5, max(L * 0.72, 2.5) + 2.8), yp + 2.84, yp + 3.42, 0.13, sk2, uv_rect=(0.0, 0.0, 1.0, 1.0))
    # Rooftop parapet coping + slim dark fascia/entablature band around all 4 sides + west-side menu board & planter borders
    cx_p = sum(p[0] for p in corners) / 4.0
    cz_p = sum(p[1] for p in corners) / 4.0
    for k in range(int(bh.n_edges)):
        frk = bh.faces[str(k)]
        Lk = float(frk["L"])
        if Lk >= 4.0:
            # timber fascia trim + dark roof membrane cap
            _emit_quad(sc, frk, 0.0, Lk, bh.eave_y - 0.12, bh.eave_y + 0.08, 0.14, "TimberDarkDE")
            _emit_quad(sc, frk, 0.0, Lk, bh.eave_y + 0.08, bh.eave_y + 0.46, 0.14, "SlateMansardDE")
            # dark corner pilasters
            _emit_quad(sc, frk, 0.0, 0.28, bh.plinth_top_y, bh.eave_y - 0.12, 0.06, "TimberDarkDE")
            _emit_quad(sc, frk, Lk - 0.28, Lk, bh.plinth_top_y, bh.eave_y - 0.12, 0.06, "TimberDarkDE")
    # North-facing stone/brick planter border boxes flanking the terrace edge (low borders)
    for bx, bz in ((5251.5, -7027.2), (5256.2, -7027.4), (5246.8, -7026.8)):
        if _clear_of_asphalt(sc, bx, bz, 0.75) and _point_rect_dist_ok(bx, bz, rects, 1.7):
            gy_b = sc.ground_y(bx, bz)
            _add_box_local_rot(sc, bx, gy_b + 0.10, bz, 1.35, 0.42, 0.55, 0.15, "TimberDarkDE", uv_scale=0.5)
            if _clear_of_asphalt(sc, bx, bz, 0.45):
                try:
                    sc.add_hedge([(bx - 0.5, bz), (bx + 0.5, bz)], height=0.58, width=0.46, style="privet_trimmed", seed=int(abs(bx * 7 + bz)))
                except Exception:
                    pass
    # A-frame street menu board near west terrace corner
    mk_x, mk_z = 5243.4, -7031.0
    if _clear_of_asphalt(sc, mk_x, mk_z, 0.45) and _point_rect_dist_ok(mk_x, mk_z, rects, 1.4):
        gy_m = sc.ground_y(mk_x, mk_z)
        for lean, off in ((0.22, 0.13), (-0.22, -0.13)):
            _add_box_local_rot(sc, mk_x + off * math.cos(0.35), gy_m + 0.56, mk_z + off * math.sin(0.35), 0.62, 1.08, 0.045, 0.35 + (0.0 if lean > 0 else 0.0), "TimberDarkDE", uv_scale=0.5)
        _add_box_local_rot(sc, mk_x, gy_m + 0.62, mk_z + 0.08, 0.50, 0.80, 0.02, 0.35, "DarkMetalFrameDE", uv_scale=0.5)
        _add_box_local_rot(sc, mk_x, gy_m + 0.62, mk_z - 0.08, 0.50, 0.80, 0.02, 0.35, "DarkMetalFrameDE", uv_scale=0.5)
    # Slightly raised stone terrace edge kerb along the north street apron
    _add_box_local_rot(sc, cx_p, bh.plinth_top_y - 0.45, cz_p, 1.0, 0.16, 1.0, 0.0, "TimberDarkDE")


def _add_table_set(sc: MapScene, tx: float, tz: float, yaw_deg: float = 0.4, parasol: bool = True, rects: list[dict] | None = None) -> bool:
    pad = 1.55 if parasol else 0.9
    if not _clear_of_asphalt(sc, tx, tz, pad):
        return False
    if rects is not None and not _point_rect_dist_ok(tx, tz, rects, 2.1):
        return False
    ty = sc.ground_y(tx, tz)
    lx, ly, lz = sc.to_local(tx, ty, tz)
    sc.mesh.add_cylinder_world(lx, ly, lz - 0.20, lz + 0.73, 0.055, "DarkMetalFrameDE", segs=8, cap_top=False)
    sc.mesh.add_cylinder_world(lx, ly, lz + 0.73, lz + 0.78, 0.44, "CanvasCreamDE", segs=12, cap_top=True)
    c, s = math.cos(yaw_deg), math.sin(yaw_deg)
    for sgn in (-1.0, 1.0):
        ox = tx + sgn * 0.76 * c
        oz = tz - sgn * 0.76 * s
        if sc.is_asphalt(ox, oz):
            continue
        _add_box_local_rot(sc, ox, ty + 0.18, oz, 0.36, 0.40, 0.36, yaw_deg, "DarkMetalFrameDE")
        _add_box_local_rot(sc, ox, ty + 0.43, oz, 0.42, 0.06, 0.42, yaw_deg, "TimberDarkDE")
        _add_box_local_rot(sc, ox + sgn * 0.19 * c, ty + 0.67, oz - sgn * 0.19 * s, 0.055, 0.44, 0.42, yaw_deg, "TimberDarkDE")
    if parasol:
        sc.mesh.add_cylinder_world(lx, ly, lz - 0.12, lz + 2.32, 0.030, "WhiteFrameDE", segs=6, cap_top=False)
        _add_sloped_roof_pyramid(sc, tx, ty + 2.26, tz, 1.30, 1.30, 0.42, 0.3, "CanvasCreamDE")
    return True


def _add_cafe_terrace(sc: MapScene, rects: list[dict]) -> int:
    placed = 0
    cands = [
        # North street-facing apron of the Café Lange pavilion
        (5244.0, -7029.0, True), (5247.0, -7029.0, True), (5251.0, -7029.0, True),
        (5254.0, -7029.0, True), (5240.0, -7029.0, False), (5242.0, -7029.0, False),
        # West terrace side (toward Elsbeth / Goldschmiede corner)
        (5236.0, -7036.0, True), (5240.0, -7038.0, True), (5244.0, -7040.0, True),
        (5246.0, -7047.0, True), (5242.0, -7048.0, False), (5238.0, -7048.0, False),
        # South garden apron
        (5263.0, -7055.0, True), (5268.0, -7055.0, True), (5272.0, -7055.0, False), (5276.0, -7053.0, False),
        # Star corner spill-out along Friedrich-Ebert
        (5276.0, -7031.0, False), (5277.0, -7036.0, False), (5280.0, -7026.0, False),
        (5302.0, -7025.5, True), (5306.0, -7021.5, True),
    ]
    for tx, tz, para in cands:
        if placed >= 12:
            break
        if _add_table_set(sc, tx, tz, 0.4, para, rects):
            placed += 1
    return placed


def _find_clear_disk(sc: MapScene, cx: float, cz: float, r: float, rects: list[dict], margin: float = 3.2):
    for rad in (0.0, 2.0, 4.0, 6.0, 8.0, 10.0):
        for k in range(12):
            ang = 2.0 * math.pi * k / 12.0
            x = cx + rad * math.cos(ang)
            z = cz + rad * math.sin(ang)
            ok = True
            for i in range(24):
                a = 2.0 * math.pi * i / 24.0
                for rr in (r, r * 0.7, r * 0.4, 0.0):
                    if sc.is_asphalt(x + rr * math.cos(a), z + rr * math.sin(a)):
                        ok = False
                        break
                if not ok:
                    break
            if not ok:
                continue
            if not _point_rect_dist_ok(x, z, rects, r + margin):
                continue
            return x, z
    return None


def _add_goethestern_hero(sc: MapScene, rects: list[dict], placed_trees: list[tuple[float, float]] | None = None) -> None:
    """Goethestern hero: large radial granite star paving, SW compass rose, NE corner island plaza & markers."""
    # ------------------------------------------------------------------
    # 1) SW / corner star medallion: large radial granite star (r~6.45 m, clear disk verified)
    # ------------------------------------------------------------------
    cx, cz = 5294.0, -7028.0
    gy = sc.ground_y(cx, cz)

    # Base draped pale granite apron disc (r 0..6.42) with crisp dark basalt / granite contrast rings
    _drape_ring(sc, cx, cz, 0.0, 6.42, 0.042, "PaleGranitePavingDE", segs=40)
    # Cycle 4: bold raised stepped granite curb apron around the SW star (2 crisp steps, 0.18 m / 0.09 m relief)
    _drape_step_ring(sc, cx, cz, 6.42, 6.86, 0.185, "PaleGranitePavingDE", segs=40, riser_mat="DarkGraniteDE", riser_h=0.62)
    _drape_step_ring(sc, cx, cz, 6.86, 7.14, 0.092, "DarkGraniteDE", segs=40, riser_mat="DarkGraniteDE", riser_h=0.55)
    # Inner radiating dark basalt star field: strong alternating wedges for unmistakable street-level contrast
    _drape_ring(sc, cx, cz, 4.35, 6.42, 0.060, "BlackBasaltDE", segs=32)
    _drape_ring(sc, cx, cz, 2.45, 4.35, 0.074, "PaleGranitePavingDE", segs=28)
    _drape_ring(sc, cx, cz, 1.36, 2.45, 0.088, "DarkBasaltPavingDE", segs=24)
    _drape_ring(sc, cx, cz, 0.0, 1.36, 0.102, "PaleGranitePavingDE", segs=20)
    # Wider brass inlay rings with dark inner shadow lines for strong visual legibility (raised above basalt)
    _drape_ring(sc, cx, cz, 5.86, 6.14, 0.096, "CompassBrassDE", segs=32)
    _drape_ring(sc, cx, cz, 4.14, 4.48, 0.108, "CompassBrassDE", segs=28)
    _drape_ring(sc, cx, cz, 2.26, 2.62, 0.118, "CompassBrassDE", segs=24)
    _drape_ring(sc, cx, cz, 1.16, 1.50, 0.130, "CompassBrassDE", segs=20)

    # Cycle 5: 8 primary PITCH-BLACK BASALT star rays (step 45 deg, bolder wider wedges for full-sun contrast)
    for k in range(8):
        _drape_ray(sc, cx, cz, math.radians(k * 45.0 + 22.5), 1.00, 6.42, 0.50, 0.92, 0.120, "BlackBasaltDE")
    # 8 secondary pitch-black basalt rays
    for k in range(8):
        _drape_ray(sc, cx, cz, math.radians(k * 45.0), 1.15, 6.42, 0.28, 0.54, 0.114, "BlackBasaltDE")
    # 16 brass inlay rays (Cycle 5: much wider bold brass bands, raised above the black basalt)
    for k in range(16):
        _drape_ray(sc, cx, cz, math.radians(k * 22.5 + 11.25), 1.36, 6.36, 0.105, 0.185, 0.134, "CompassBrassDE")
    # 8 inner brass compass points (wider)
    for k in range(8):
        r1 = 1.34 if k % 2 == 0 else 0.98
        _drape_ray(sc, cx, cz, math.radians(k * 45.0), 0.20, r1, 0.155, 0.052, 0.142, "CompassBrassDE")
    # Raised central brass compass disk (grounded cylinder)
    lx, ly, lz = sc.to_local(cx, gy, cz)
    sc.mesh.add_cylinder_world(lx, ly, lz - 0.55, lz + 0.24, 0.58, "CompassBrassDE", segs=20, cap_top=True, uv_scale=0.6)
    sc.mesh.add_cylinder_world(lx, ly, lz + 0.24, lz + 0.30, 0.34, "DarkGraniteDE", segs=14, cap_top=True, uv_scale=0.6)

    # Extended radial paving fan into clear SW/W quadrant (r 7.16..7.68 arcs: pitch-black basalt + wide brass rim)
    for k in range(5):
        a0 = 180.0 + k * 30.0
        a1 = a0 + 27.0
        _drape_arc(sc, cx, cz, 7.16, 7.50, a0, a1, 0.042, "BlackBasaltDE", step_deg=5.4)
        _drape_arc(sc, cx, cz, 7.50, 7.70, a0, a1, 0.056, "CompassBrassDE", step_deg=5.4)
        am = math.radians(0.5 * (a0 + a1))
        _drape_ray(sc, cx, cz, am, 7.14, 7.58, 0.16, 0.21, 0.070, "PaleGranitePavingDE")
    for ang_deg, r_end in ((180.0, 10.6), (202.5, 9.4), (337.5, 9.4), (0.0, 10.6), (22.5, 10.0)):
        _drape_ray(sc, cx, cz, math.radians(ang_deg), 7.16, r_end, 0.50, 0.34, 0.048, "BlackBasaltDE")
        _drape_ray(sc, cx, cz, math.radians(ang_deg), 7.18, r_end - 0.25, 0.115, 0.085, 0.066, "CompassBrassDE")

    # Cycle 5: ring of low sculpted pale-granite seat / step blocks at the outer rim of the SW star terrace
    seat_r = 7.80
    seat_done = 0
    for k in range(8):
        a = math.radians(k * 45.0)
        sx, sz = cx + seat_r * math.cos(a), cz + seat_r * math.sin(a)
        tx_, tz_ = -math.sin(a), math.cos(a)
        # clearance for a 1.9 x 0.55 block along the tangent
        ok_s = True
        ys_s = []
        for t in (-1.05, -0.55, 0.0, 0.55, 1.05):
            px_, pz_ = sx + tx_ * t, sz + tz_ * t
            if sc.is_asphalt(px_, pz_) or not _clear_of_asphalt(sc, px_, pz_, 0.16):
                ok_s = False
                break
            ys_s.append(sc.ground_y(px_, pz_))
        if not ok_s or (max(ys_s) - min(ys_s)) > 0.24 or not _point_rect_dist_ok(sx, sz, rects, 1.3):
            continue
        yaw_s = math.atan2(-tz_, tx_)
        gy_s = min(ys_s) - 0.06
        # 2-step block: broad granite base + slightly smaller seat cap (0.46 m high, crisp pale granite)
        _add_box_local_rot(sc, sx, gy_s + 0.25, sz, 1.95, 0.62, 0.60, yaw_s, "DarkGraniteDE", uv_scale=0.5)
        _add_box_local_rot(sc, sx, gy_s + 0.60, sz, 1.88, 0.12, 0.54, yaw_s, "PaleGranitePavingDE", uv_scale=0.5)
        seat_done += 1

    # Perimeter granite bollards around SW medallion (on the outer apron edge clear of the terraced steps)
    for k in range(8):
        a = math.radians(k * 45.0 + 22.5)
        _add_bollard_safe(sc, cx + 7.95 * math.cos(a), cz + 7.95 * math.sin(a), 0.0, rects, rmargin=1.0)

    # Grounded GOETHESTERN monolith sign (SW corner, facing road & plaza)
    mp = _safe_spot(sc, 5286.0, -7020.5, pad=0.9)
    if mp is not None and _point_rect_dist_ok(mp[0], mp[1], rects, 2.2):
        mx, mz = mp
        gy_m = sc.ground_y(mx, mz)
        _add_box_local_rot(sc, mx, gy_m + 0.08, mz, 2.5, 0.42, 0.80, 0.35, "concrete_conc", uv_scale=0.5)
        _add_box_local_rot(sc, mx, gy_m + 1.22, mz, 2.35, 1.92, 0.36, 0.35, "DarkGraniteDE", uv_scale=0.6)
        _add_box_local_rot(sc, mx, gy_m + 2.22, mz, 2.52, 0.11, 0.46, 0.35, "CompassBrassDE", uv_scale=0.6)
        # Small brass star finial crown on top
        _add_sloped_roof_pyramid(sc, mx, gy_m + 2.27, mz, 0.42, 0.42, 0.62, 0.35, "CompassBrassDE")
        sk = _sign_key(sc, "GOETHESTERN", bg=(22, 28, 36), fg=(238, 230, 206))
        if sk:
            nx, nz = -math.sin(0.35), math.cos(0.35)
            _add_sign_plane(sc, mx + nx * 0.21, gy_m + 1.24, mz + nz * 0.21, 1.95, 1.30, nx, nz, sk)
            _add_sign_plane(sc, mx - nx * 0.21, gy_m + 1.24, mz - nz * 0.21, 1.95, 1.30, -nx, -nz, sk)
        sc.register_collision_box("goethestern_monolith", "structure", mx, mz, 2.4, 0.50, 20.0, gy_m, 2.9)

    # Star corner furniture: benches, StVO signs, planters (seated on the raised terrace top +0.074)
    _add_bench_safe(sc, 5296.2, -7025.2, 28.0, rects=rects, base_y=gy + 0.010)
    _add_bench_safe(sc, 5300.6, -7021.0, 118.0, rects=rects)
    _add_bench_safe(sc, 5284.5, -7034.6, 205.0, rects=rects)
    _add_planter_safe(sc, 5304.8, -7024.6, 15.0, seed=715, rects=rects)
    _add_planter_safe(sc, 5289.2, -7036.4, 60.0, seed=716, rects=rects)
    _add_stvo_sign_clean(sc, 5309.0, -6996.0, yaw_deg=170.0, code="Z274-30", height=2.3, clear_r=0.8)
    _add_stvo_sign_clean(sc, 5312.0, -6998.5, yaw_deg=-15.0, code="Z205", height=2.3, clear_r=0.8)
    _add_stvo_sign_clean(sc, 5282.5, -7037.0, yaw_deg=10.0, code="Z286", height=2.3, clear_r=0.8)
    _add_stvo_sign_clean(sc, 5318.5, -7001.0, yaw_deg=125.0, code="Z205", height=2.3, clear_r=0.8)

    # ------------------------------------------------------------------
    # 2) NE corner island plaza at (5335.0, -6999.0), clear disk r=4.4 verified
    # ------------------------------------------------------------------
    nx_i, nz_i = 5335.0, -6999.0
    gy_i = sc.ground_y(nx_i, nz_i)
    _drape_ring(sc, nx_i, nz_i, 0.0, 4.15, 0.045, "PaleGranitePavingDE", segs=32)
    # Cycle 4: raised stepped granite curb apron around NE island (0.19 m / 0.09 m crisp relief)
    _drape_step_ring(sc, nx_i, nz_i, 4.15, 4.36, 0.195, "PaleGranitePavingDE", segs=36, riser_mat="DarkGraniteDE", riser_h=0.60)
    _drape_step_ring(sc, nx_i, nz_i, 4.36, 4.48, 0.096, "DarkGraniteDE", segs=36, riser_mat="DarkGraniteDE", riser_h=0.50)
    _drape_ring(sc, nx_i, nz_i, 3.00, 4.15, 0.060, "BlackBasaltDE", segs=28)
    _drape_ring(sc, nx_i, nz_i, 1.42, 3.00, 0.076, "PaleGranitePavingDE", segs=24)
    _drape_ring(sc, nx_i, nz_i, 0.0, 1.42, 0.092, "BlackBasaltDE", segs=20)
    _drape_ring(sc, nx_i, nz_i, 3.68, 3.94, 0.098, "CompassBrassDE", segs=28)
    _drape_ring(sc, nx_i, nz_i, 2.80, 3.10, 0.110, "CompassBrassDE", segs=24)
    _drape_ring(sc, nx_i, nz_i, 1.28, 1.58, 0.122, "CompassBrassDE", segs=20)
    for k in range(8):
        _drape_ray(sc, nx_i, nz_i, math.radians(k * 45.0), 1.20, 4.12, 0.36, 0.62, 0.120, "BlackBasaltDE")
    for k in range(8):
        _drape_ray(sc, nx_i, nz_i, math.radians(k * 45.0 + 22.5), 0.52, 4.08, 0.095, 0.170, 0.116, "CompassBrassDE")
    for k in range(8):
        r1 = 1.32 if k % 2 == 0 else 0.97
        _drape_ray(sc, nx_i, nz_i, math.radians(k * 45.0 + 22.5), 0.22, r1, 0.130, 0.044, 0.136, "CompassBrassDE")
    # Curved low privet hedge arc on the island's outer arc (215..325 deg) outside the granite kerb
    try:
        hedge_arc = []
        for k_a in range(11):
            a = math.radians(218.0 + k_a * 10.2)
            hx = nx_i + 4.62 * math.cos(a)
            hz = nz_i + 4.62 * math.sin(a)
            if _clear_of_asphalt(sc, hx, hz, 0.28) and _point_rect_dist_ok(hx, hz, rects, 1.6):
                hedge_arc.append((hx, hz))
        if len(hedge_arc) >= 3:
            sc.add_hedge(hedge_arc, height=0.72, width=0.58, style="privet_trimmed", seed=733)
    except Exception as e:
        print("  NE hedge arc warn:", e)

    # NE island bespoke compass star marker (dark granite plinth + tilted bronze shaft + brass star pyramid)
    _nx, _nz = nx_i, nz_i
    lx_i, ly_i, lz_i = sc.to_local(_nx, gy_i, _nz)
    _add_box_local_rot(sc, _nx, gy_i + 0.16, _nz, 1.35, 0.44, 1.35, math.radians(22.5), "DarkGraniteDE", uv_scale=0.6)
    _add_box_local_rot(sc, _nx, gy_i + 1.42, _nz, 0.88, 0.30, 0.88, math.radians(22.5), "concrete_conc", uv_scale=0.5)
    _add_box_local_rot(sc, _nx, gy_i + 1.98, _nz, 0.42, 1.85, 0.42, math.radians(22.5), "CompassBrassDE", uv_scale=0.6)
    _add_box_local_rot(sc, _nx, gy_i + 2.94, _nz, 0.50, 0.14, 0.50, math.radians(22.5), "DarkGraniteDE", uv_scale=0.6)
    _add_sloped_roof_pyramid(sc, _nx, gy_i + 3.01, _nz, 0.44, 0.44, 0.95, math.radians(22.5), "CompassBrassDE")
    # Second small bronze plaque stele w/ GOETHESTERN sign facing west/south toward the junction
    sk2 = _sign_key(sc, "GOETHESTERN", bg=(22, 28, 36), fg=(238, 230, 206))
    st_x, st_z = _nx + 1.55, _nz - 0.85
    if _clear_of_asphalt(sc, st_x, st_z, 0.85) and _point_rect_dist_ok(st_x, st_z, rects, 1.8):
        gy_s = sc.ground_y(st_x, st_z)
        _add_box_local_rot(sc, st_x, gy_s + 0.06, st_z, 1.5, 0.34, 0.46, math.radians(-35.0), "DarkGraniteDE", uv_scale=0.6)
        _add_box_local_rot(sc, st_x, gy_s + 0.92, st_z, 1.35, 1.45, 0.22, math.radians(-35.0), "DarkGraniteDE", uv_scale=0.6)
        if sk2:
            ya = math.radians(-35.0)
            nx_s, nz_s = math.sin(ya), math.cos(ya)
            _add_sign_plane(sc, st_x + nx_s * 0.13, gy_s + 0.96, st_z + nz_s * 0.13, 1.12, 0.95, nx_s, nz_s, sk2)
            _add_sign_plane(sc, st_x - nx_s * 0.13, gy_s + 0.96, st_z - nz_s * 0.13, 1.12, 0.95, -nx_s, -nz_s, sk2)
        sc.register_collision_box("goethestern_ne_stele", "structure", st_x, st_z, 1.5, 0.46, -35.0, gy_s, 1.65)
    sc.register_collision_box("goethestern_ne_star", "structure", _nx, _nz, 1.4, 1.4, 22.5, gy_i, 3.95)

    # NE island furniture: benches, planters, bollard ring, StVO signs, 3 native trees
    _add_bench_safe(sc, _nx + 2.75, _nz + 0.6, 112.0, rects=rects, rmargin=1.4, base_y=gy_i + 0.014)
    _add_bench_safe(sc, _nx - 2.55, _nz + 0.4, 248.0, rects=rects, rmargin=1.4, base_y=gy_i + 0.014)
    _add_planter_safe(sc, _nx + 0.4, _nz - 3.1, 20.0, seed=721, rects=rects, base_y=gy_i - 0.012)
    _add_planter_safe(sc, _nx - 2.2, _nz - 2.1, 55.0, seed=722, rects=rects, base_y=gy_i - 0.012)
    for k in range(6):
        a = math.radians(k * 60.0 + 15.0)
        bx, bz = _nx + 4.26 * math.cos(a), _nz + 4.26 * math.sin(a)
        _add_bollard_safe(sc, bx, bz, 0.0, rects, rmargin=0.9, base_y=gy_i + 0.135)
    _add_stvo_sign_clean(sc, _nx + 4.6, _nz - 1.4, yaw_deg=150.0, code="Z205", height=2.3, clear_r=0.8)
    _add_stvo_sign_clean(sc, _nx - 4.2, _nz + 1.8, yaw_deg=-25.0, code="Z274-30", height=2.3, clear_r=0.8)

    # Cycle 6: outer ring of low sculpted pale-granite seat/step blocks around the NE island (mirrors the SW star rim),
    # placed only on verified flat, asphalt-free, obstacle-free tangent slots.
    ne_obs = [(_nx + 2.75, _nz + 0.6, 1.35), (_nx - 2.55, _nz + 0.4, 1.35),
              (_nx + 0.4, _nz - 3.1, 0.95), (_nx - 2.2, _nz - 2.1, 0.95),
              (_nx + 1.55, _nz - 0.85, 0.95), (_nx, _nz, 1.30),
              (_nx + 3.4, _nz - 2.4, 1.15), (_nx - 3.3, _nz - 2.0, 1.15), (_nx + 1.0, _nz + 3.55, 1.15),
              (_nx + 4.6, _nz - 1.4, 0.40), (_nx - 4.2, _nz + 1.8, 0.40)]
    for kb_ in range(6):
        ab = math.radians(kb_ * 60.0 + 15.0)
        ne_obs.append((_nx + 4.26 * math.cos(ab), _nz + 4.26 * math.sin(ab), 0.42))
    ne_seats = 0
    for k in range(8):
        ak = math.radians(k * 45.0)
        for r_s in (5.55, 5.35, 5.15, 4.95, 4.80, 4.68, 4.50):
            sx, sz = _nx + r_s * math.cos(ak), _nz + r_s * math.sin(ak)
            tx_, tz_ = -math.sin(ak), math.cos(ak)
            ok_s = True
            ys_s = []
            for t in (-0.98, -0.5, 0.0, 0.5, 0.98):
                px_, pz_ = sx + tx_ * t, sz + tz_ * t
                if sc.is_asphalt(px_, pz_) or not _clear_of_asphalt(sc, px_, pz_, 0.14):
                    ok_s = False
                    break
                ys_s.append(sc.ground_y(px_, pz_))
            if not ok_s or (max(ys_s) - min(ys_s)) > 0.24 or not _point_rect_dist_ok(sx, sz, rects, 0.9):
                continue
            clash_b = False
            for ox_, oz_, rr_ in ne_obs:
                tt_ = max(-0.98, min(0.98, (ox_ - sx) * tx_ + (oz_ - sz) * tz_))
                if math.hypot(ox_ - (sx + tx_ * tt_), oz_ - (sz + tz_ * tt_)) < rr_ + 0.22:
                    clash_b = True
                    break
            if clash_b:
                continue
            yaw_s = math.atan2(-tz_, tx_)
            gy_s = min(ys_s) - 0.06
            _add_box_local_rot(sc, sx, gy_s + 0.23, sz, 1.95, 0.58, 0.60, yaw_s, "DarkGraniteDE", uv_scale=0.5)
            _add_box_local_rot(sc, sx, gy_s + 0.56, sz, 1.88, 0.12, 0.54, yaw_s, "PaleGranitePavingDE", uv_scale=0.5)
            ne_seats += 1
            break
    print(f"  [KS-015] NE island seat blocks={ne_seats}")
    if placed_trees is not None:
        for ti, (tx, tz, sp) in enumerate(((_nx + 3.4, _nz - 2.4, "linden"), (_nx - 3.3, _nz - 2.0, "oak"), (_nx + 1.0, _nz + 3.55, "linden"))):
            _add_tree_safe(sc, tx, tz, rects, placed_trees, species=sp, scale=0.95, yaw=float(ti * 73.0), pad=0.9, min_sep=7.5, rect_margin=2.2)


def _add_stolpersteine(sc: MapScene, wx0: float, wz0: float, count: int = 5, step: float = 0.66) -> int:
    """Flush brass Stolpersteine memorial cobbles (0.15 x 0.15 m) set into the Annastrasse 11 sidewalk.
    Cycle 6: freshly-engraved bright brass face plate (EngravedBrassDE), raised bevel border frame, 8-point
    compass-star glyph in dark granite + gilt, and slightly larger cobble body for legibility in low close-ups."""
    placed = 0
    ang_c = math.radians(12.0)
    ca, sa = math.cos(ang_c), math.sin(ang_c)
    # Cycle 6: drape a flush granite paving apron under the memorial row so the brass stones are embedded in a
    # proper sidewalk bed instead of sitting on bare grass (5x3 terrain-following grid + thin dark granite edge band).
    ap_x0, ap_x1 = 5314.6, 5319.8
    ap_z0, ap_z1 = -7190.6, -7188.8
    ap_ok = True
    for ix in range(6):
        for iz in range(4):
            qx = ap_x0 + (ap_x1 - ap_x0) * ix / 5.0
            qz = ap_z0 + (ap_z1 - ap_z0) * iz / 3.0
            if sc.is_asphalt(qx, qz) or not _clear_of_asphalt(sc, qx, qz, 0.04):
                ap_ok = False
                break
        if not ap_ok:
            break
    if ap_ok:
        lx_n, lz_n = 5, 3
        grid = [[sc.to_local(ap_x0 + (ap_x1 - ap_x0) * ix / float(lx_n), sc.ground_y(ap_x0 + (ap_x1 - ap_x0) * ix / float(lx_n), ap_z0 + (ap_z1 - ap_z0) * iz / float(lz_n)) + 0.028, ap_z0 + (ap_z1 - ap_z0) * iz / float(lz_n)) for iz in range(lz_n + 1)] for ix in range(lx_n + 1)]
        for ix in range(lx_n):
            for iz in range(lz_n):
                p00, p10, p11, p01 = grid[ix][iz], grid[ix + 1][iz], grid[ix + 1][iz + 1], grid[ix][iz + 1]
                # ensure upward winding (local X/Z plane); local Y = -world Z, so check local (x,z) orientation
                # orientation in local XY plane (local Y = -world Z); same convention as _drape_ring
                if (p10[0] - p00[0]) * (p01[1] - p00[1]) - (p01[0] - p00[0]) * (p10[1] - p00[1]) >= 0.0:
                    sc.mesh.add_quad_auto_uv(p00, p10, p11, p01, "PaleGranitePavingDE", uv_scale=0.5)
                else:
                    sc.mesh.add_quad_auto_uv(p00, p01, p11, p10, "PaleGranitePavingDE", uv_scale=0.5)
        # dark granite perimeter edge frame (0.12 m wide, lifted 0.036 m)
        edges_ap = [((ap_x0, ap_z0), (ap_x1, ap_z0)), ((ap_x1, ap_z0), (ap_x1, ap_z1)),
                    ((ap_x1, ap_z1), (ap_x0, ap_z1)), ((ap_x0, ap_z1), (ap_x0, ap_z0))]
        for (ea, eb) in edges_ap:
            nsg = 4
            for k in range(nsg):
                t0, t1 = k / float(nsg), (k + 1) / float(nsg)
                qa = (ea[0] + (eb[0] - ea[0]) * t0, ea[1] + (eb[1] - ea[1]) * t0)
                qb = (ea[0] + (eb[0] - ea[0]) * t1, ea[1] + (eb[1] - ea[1]) * t1)
                dx_e, dz_e = eb[0] - ea[0], eb[1] - ea[1]
                le = math.hypot(dx_e, dz_e) or 1.0
                # inward normal
                inx, inz = dz_e / le, -dx_e / le
                if (qa[0] + inx * 0.1 - 0.5 * (ap_x0 + ap_x1)) ** 2 + (qa[1] + inz * 0.1 - 0.5 * (ap_z0 + ap_z1)) ** 2 > \
                        (qa[0] - 0.5 * (ap_x0 + ap_x1)) ** 2 + (qa[1] - 0.5 * (ap_z0 + ap_z1)) ** 2:
                    inx, inz = -inx, -inz
                pa0 = (qa[0], qa[1]); pa1 = (qb[0], qb[1])
                pa2 = (qb[0] + inx * 0.12, qb[1] + inz * 0.12); pa3 = (qa[0] + inx * 0.12, qa[1] + inz * 0.12)
                ql = [sc.to_local(px_, sc.ground_y(px_, pz_) + 0.036, pz_) for (px_, pz_) in (pa0, pa1, pa2, pa3)]
                if (ql[1][0] - ql[0][0]) * (ql[3][1] - ql[0][1]) - (ql[3][0] - ql[0][0]) * (ql[1][1] - ql[0][1]) >= 0.0:
                    sc.mesh.add_quad_auto_uv(ql[0], ql[1], ql[2], ql[3], "DarkGraniteDE", uv_scale=0.5)
                else:
                    sc.mesh.add_quad_auto_uv(ql[0], ql[3], ql[2], ql[1], "DarkGraniteDE", uv_scale=0.5)
    else:
        print("  [KS-015] stolperstein apron skipped (asphalt clash)")
    for i in range(count):
        wx = wx0 + i * step
        wz = wz0
        if sc.is_asphalt(wx, wz) or not _clear_of_asphalt(sc, wx, wz, 0.10):
            continue
        gy = sc.ground_y(wx, wz)
        # slightly wider dark-bronze cobble body (top flush at +0.038 m), buried skirt keeps levitation=0
        _add_box_local_rot(sc, wx, gy - 0.07, wz, 0.165, 0.215, 0.165, ang_c, "CompassBrassDE", uv_scale=0.5)
        # bright freshly-engraved brass face plate
        _add_box_local_rot(sc, wx, gy + 0.036, wz, 0.148, 0.010, 0.148, ang_c, "EngravedBrassDE", uv_scale=0.5)
        # raised bevel border frame (4 slim strips)
        for off_l in (-0.066, 0.066):
            _add_box_local_rot(sc, wx + off_l * 0.0, gy + 0.043, wz + off_l, 0.144, 0.007, 0.014, ang_c, "GoldFinialDE", uv_scale=0.5)
            _add_box_local_rot(sc, wx + off_l, gy + 0.043, wz + off_l * 0.0, 0.014, 0.007, 0.144, ang_c, "GoldFinialDE", uv_scale=0.5)
        # 8-point engraved compass-star glyph on the plate face (4 crossed dark-granite strips forming the star)
        for rot_k, ln in ((0.0, 0.108), (0.785398, 0.084)):
            _add_box_local_rot(sc, wx, gy + 0.0445, wz, ln, 0.006, 0.011, ang_c + rot_k, "DarkGraniteDE", uv_scale=0.5)
        # small bright gilt centre boss
        _add_box_local_rot(sc, wx, gy + 0.048, wz, 0.026, 0.007, 0.026, ang_c, "GoldFinialDE", uv_scale=0.5)
        placed += 1
    if placed:
        print(f"  [KS-015] stolpersteine placed={placed}")
    return placed


# ==============================================================================
# Block streetscapes
# ==============================================================================

NEIGHBOR_TREES = [(5150.0, -6820.0), (5210.0, -6820.0), (5478.0, -6820.0), (5558.0, -6825.0),
                  (4940.0, -6928.0), (5617.0, -6872.0), (5617.0, -7019.0), (5611.0, -6920.0),
                  (5611.0, -6974.0), (5611.0, -7192.0), (5611.0, -7234.0)]


def _scatter_green(sc: MapScene, block_rect: dict, rects: list[dict], placed_trees: list[tuple[float, float]], rng: random.Random, *, n_trees: int, n_lamps: int, n_benches: int, n_planters: int, seed_base: int = 1) -> None:
    x0, x1, z0, z1 = block_rect["minX"] + 3.0, block_rect["maxX"] - 3.0, block_rect["minZ"] + 3.0, block_rect["maxZ"] - 3.0
    cand = []
    gx = x0
    while gx <= x1:
        gz = z0
        while gz <= z1:
            cand.append((round(gx, 1), round(gz, 1)))
            gz += 6.5
        gx += 6.5
    rng.shuffle(cand)
    if rng.random() < 0.5:
        cand.reverse()
    t_cnt = 0
    lamp_pts: list[tuple[float, float]] = []
    bench_pts: list[tuple[float, float]] = []
    planter_pts: list[tuple[float, float]] = []
    for (wx, wz) in cand:
        if t_cnt < n_trees:
            if any(math.hypot(wx - nx, wz - nz) < 7.8 for nx, nz in NEIGHBOR_TREES):
                pass
            else:
                sp = ("linden", "oak", "birch")[(t_cnt + seed_base) % 3]
                if _add_tree_safe(sc, wx, wz, rects, placed_trees, species=sp, scale=0.92 + 0.08 * ((t_cnt + seed_base) % 4), yaw=float((t_cnt * 61 + seed_base * 17) % 360), pad=0.95, min_sep=8.0, rect_margin=2.5):
                    t_cnt += 1
                    continue
        if len(lamp_pts) < n_lamps:
            if all(math.hypot(wx - px, wz - pz) > 26.0 for px, pz in lamp_pts):
                if _add_lamp_safe(sc, wx, wz, height=7.6 if seed_base % 2 == 0 else 8.2, rects=rects):
                    lamp_pts.append((wx, wz))
                    continue
        if len(bench_pts) < n_benches:
            if all(math.hypot(wx - px, wz - pz) > 16.0 for px, pz in bench_pts) and all(math.hypot(wx - px, wz - pz) > 3.0 for px, pz in placed_trees):
                if _add_bench_safe(sc, wx, wz, float((len(bench_pts) * 47 + seed_base * 23) % 360), rects=rects, rmargin=1.7):
                    bench_pts.append((wx, wz))
                    continue
        if len(planter_pts) < n_planters:
            if all(math.hypot(wx - px, wz - pz) > 13.0 for px, pz in planter_pts) and all(math.hypot(wx - px, wz - pz) > 2.8 for px, pz in placed_trees):
                if _add_planter_safe(sc, wx, wz, float((len(planter_pts) * 53) % 360), seed=int(abs(wx) + abs(wz)) + seed_base, rects=rects, rmargin=1.7):
                    planter_pts.append((wx, wz))
                    continue
        if t_cnt >= n_trees and len(lamp_pts) >= n_lamps and len(bench_pts) >= n_benches and len(planter_pts) >= n_planters:
            break


def _add_special_stop_furniture(sc: MapScene, block_key: str, rects: list[dict]) -> None:
    """Raised Kassel/NVV tram platforms with tactile strips, shelters, pylons & StVO furniture per block."""
    if block_key == "goethestern_hero":
        # --- NVV Annastrasse twin raised platforms on Friedrich-Ebert boulevard ---
        # Platform 1 (south side): center (5388,-6991), aligned to road tangent (-8 deg)
        top1 = _add_tram_platform(sc, 5388.0, -6991.0, -8.0, 15.0, 3.4)
        sc._ks_platform_top = top1
        _add_shelter_safe(sc, 5388.5, -6991.6, 8.0, bays=2, rects=rects, on_platform=True)
        _add_pylon_safe(sc, 5393.6, -6991.1, 8.0, rects=rects, rmargin=0.0, base_y=top1)
        _add_bench_safe(sc, 5383.6, -6990.4, 8.0, rects=rects, rmargin=0.0, base_y=top1)
        _add_planter_safe(sc, 5393.0, -6991.3, 8.0, seed=731, rects=rects, rmargin=0.0, base_y=top1)
        # Cycle 4: KVG/NVV ticket vending machine (FAHRKARTEN) seated on the raised platform slab
        _add_ticket_machine(sc, 5382.6, -6992.72, yaw_deg=8.0, base_y=top1)
        # Platform 2 (north side): center (5404,-7007), aligned to road tangent (-8 deg)
        top2 = _add_tram_platform(sc, 5404.0, -7007.0, -8.0, 15.0, 3.4)
        sc._ks_platform_top = top2
        _add_shelter_safe(sc, 5403.4, -7006.4, 188.0, bays=2, rects=rects, on_platform=True)
        _add_pylon_safe(sc, 5398.0, -7007.2, 188.0, rects=rects, rmargin=0.0, base_y=top2)
        _add_bench_safe(sc, 5408.2, -7005.8, 188.0, rects=rects, rmargin=0.0, base_y=top2)
        _add_planter_safe(sc, 5409.8, -7006.8, 188.0, seed=732, rects=rects, rmargin=0.0, base_y=top2)
        _add_ticket_machine(sc, 5398.6, -7008.72, yaw_deg=188.0, base_y=top2)
        sc._ks_platform_top = None
        for sx, sz, yaw, code in ((5384.6, -6989.2, 90.0, "H"), (5408.6, -7008.4, 270.0, "H"),
                                  (5212.0, -7034.0, 0.0, "Z205"), (5216.0, -7017.5, 180.0, "Z205"),
                                  (5410.5, -7005.6, 0.0, "Z205"), (5413.5, -6988.5, 180.0, "Z205"),
                                  (5374.0, -6983.0, 90.0, "Z205"), (5416.0, -7010.5, 270.0, "Z205"),
                                  (5392.0, -6998.5, 0.0, "Z274-30")):
            _add_stvo_sign_clean(sc, sx, sz, yaw_deg=yaw, code=code, height=2.3, clear_r=0.7)
        # Extra bollards / street furniture near Café Lange & Goethestern
        for bx, bz in ((5244.0, -7025.5), (5250.0, -7024.5), (5256.0, -7023.8), (5221.0, -7031.0), (5318.0, -6995.5)):
            _add_bollard_safe(sc, bx, bz, 0.0, rects, rmargin=1.1)
    elif block_key == "nw_goethe_west":
        # --- Querallee raised platform + NVV stop furniture ---
        top_q = _add_tram_platform(sc, 4974.5, -7053.0, -8.0, 12.0, 3.0)
        sc._ks_platform_top = top_q
        _add_shelter_safe(sc, 4972.2, -7052.8, 260.0, bays=1, rects=rects, on_platform=True)
        _add_pylon_safe(sc, 4978.6, -7052.2, 260.0, rects=rects, rmargin=0.0, base_y=top_q)
        _add_bench_safe(sc, 4975.8, -7052.4, 260.0, rects=rects, rmargin=0.0, base_y=top_q)
        _add_ticket_machine(sc, 4979.43, -7051.44, yaw_deg=260.0, base_y=top_q)
        sc._ks_platform_top = None
        _add_pylon_safe(sc, 5043.0, -7059.5, 186.0, rects=rects)
        _add_shelter_safe(sc, 5042.5, -7061.0, 190.0, bays=1, rects=rects)
        for sx, sz, yaw, code in ((5078.0, -7051.0, 0.0, "Z205"), (5078.0, -7034.0, 180.0, "Z205"),
                                  (5098.0, -6914.0, 90.0, "Z274-30"), (5103.0, -6898.0, 270.0, "Z205"),
                                  (4948.0, -7084.0, 90.0, "H"), (4968.0, -7058.5, 90.0, "H"),
                                  (4981.0, -7049.0, 270.0, "Z205")):
            _add_stvo_sign_clean(sc, sx, sz, yaw_deg=yaw, code=code, height=2.3, clear_r=0.7)
    elif block_key == "east_penny_gewerkschaft":
        for sx, sz, yaw, code in ((5548.0, -6984.5, 0.0, "Z205"), (5552.0, -6965.0, 180.0, "Z205"),
                                  (5486.0, -7014.0, 90.0, "Z274-30"), (5502.0, -7194.0, 180.0, "Z205"),
                                  (5518.0, -6982.0, 90.0, "Z205"), (5476.0, -7014.5, 270.0, "H")):
            _add_stvo_sign_clean(sc, sx, sz, yaw_deg=yaw, code=code, height=2.3, clear_r=0.7)
    elif block_key == "sw_parkstrasse":
        for sx, sz, yaw, code in ((5020.0, -7139.0, 0.0, "Z205"), (5050.0, -7160.0, 180.0, "Z205"),
                                  (5112.0, -7427.0, 0.0, "Z205"), (5124.0, -7437.0, 180.0, "Z205"),
                                  (5010.0, -7380.0, 90.0, "Z274-30"), (5040.0, -7432.0, 270.0, "Z205"),
                                  (5190.0, -7418.0, 90.0, "Z205")):
            _add_stvo_sign_clean(sc, sx, sz, yaw_deg=yaw, code=code, height=2.25, clear_r=0.7)
    elif block_key == "s_central":
        for sx, sz, yaw, code in ((5348.0, -7183.0, 90.0, "Z205"), (5310.0, -7264.0, 0.0, "Z205"),
                                  (5432.0, -7108.0, 270.0, "Z205"), (5268.0, -7206.0, 0.0, "Z205"),
                                  (5404.0, -7216.0, 180.0, "Z205"), (5460.0, -7214.0, 90.0, "Z274-30")):
            _add_stvo_sign_clean(sc, sx, sz, yaw_deg=yaw, code=code, height=2.25, clear_r=0.7)
    elif block_key == "se_gewerkschaft":
        for sx, sz, yaw, code in ((5476.0, -7210.0, 0.0, "Z205"), (5518.0, -7208.0, 180.0, "Z205"),
                                  (5536.0, -7140.0, 90.0, "H"), (5548.0, -7188.0, 0.0, "Z205"),
                                  (5452.0, -7148.0, 270.0, "Z274-30")):
            _add_stvo_sign_clean(sc, sx, sz, yaw_deg=yaw, code=code, height=2.25, clear_r=0.7)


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


# ==============================================================================
# Physics cleanup finalizer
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
# Build all 6 disjoint sub-blocks
# ==============================================================================

HERO_IDS = {
    "relation/2890556",                     # ver.di Gewerkschaftshaus / DB office
    "way/121562190",                        # PENNY / Amplifon retail block
    "Building_DEHE06180000tliX",            # Ev.-Freik. Gemeinde church
    "Building_DEHE06180000xocD",            # Cafe Lange pavilion
    "Building_DEHE06180000xoij",            # Parkstrasse 43 bespoke hero
    "Building_DEHE06180000xocO",            # duplicate of xocL -> skip
    "Building_DEHE06180000xob4",            # duplicate of xob8 -> skip
    "Building_DEHE06180000tlj2",            # duplicate church fragment -> skip
    "Building_DEHE06180000tlj1",            # duplicate church hall -> skip
}

# Cycle 3: exact-duplicate LoD2 polygons (IoU 1.00, identical footprints) -> build once only
DUP_SKIP_IDS = {
    "Building_DEHE06180000xoa6",
    "Building_DEHE06180000xnxh",
    "Building_DEHE06180000xnqw",
    "Building_DEHE06180000xnqV",
    "Building_DEHE06180000xnr0",
    "Building_DEHE06180000xnr1",
    "Building_DEHE06180000xnqf",
    "Building_DEHE06180000xnqh",
    "Building_DEHE06180000xnql",
    "Building_DEHE06180000xnqC",
    "Building_DEHE06180000xnqP",
    "Building_DEHE06180000xoc8",
    "Building_DEHE06180000xnB5",
    "Building_DEHE06180000xnB4",
    "Building_DEHE06180000tljM",
    "Building_DEHE061800010Qcl",
    "Building_DEHE061800010QcP",
}

# Verified clear-wing sub-footprints for the 6 formerly skipped asphalt-straddling buildings
RECOVER_OVERRIDES: dict[str, dict] = {
    "Building_DEHE06180000xoaa": dict(
        corners_override=[(4977.85, -6852.95), (4979.65, -6852.95), (4979.60, -6849.35), (4977.80, -6849.35)],
        is_poly_override=False, garage_override=True, allow_shop=False,
    ),
    "Building_DEHE06180000xo8K": dict(
        corners_override=[(5274.10, -6924.80), (5277.50, -6924.80), (5277.50, -6922.40), (5274.10, -6922.40)],
        is_poly_override=False, garage_override=True, allow_shop=False,
    ),
    "way/37288777": dict(
        corners_override=[(5062.83, -7067.76), (5070.83, -7067.76), (5070.83, -7059.76), (5062.83, -7059.76)],
        is_poly_override=False, allow_shop=False,
    ),
    "way/186355502": dict(
        corners_override=[(5527.02, -6870.19), (5533.02, -6870.19), (5533.02, -6856.19), (5527.02, -6856.19)],
        is_poly_override=False, allow_shop=False,
    ),
    "way/186355505": dict(
        corners_override=[(5545.69, -6863.99), (5551.69, -6863.99), (5551.69, -6851.99), (5545.69, -6851.99)],
        is_poly_override=False, allow_shop=False,
    ),
    "way/1357797095": dict(
        corners_override=[(5494.60, -6849.80), (5499.60, -6849.80), (5499.60, -6840.00), (5494.60, -6840.00)],
        is_poly_override=False, allow_shop=False,
    ),
}


def _build_shop_map(gt: dict) -> dict[str, tuple[str, tuple[int, int, int], tuple[int, int, int]]]:
    all_b = [b for b in gt["buildings"] if float(b.get("area_m2") or 0.0) >= 30.0 and (float(b.get("height_m") or 0.0) >= 6.0)]
    special = {
        "Café Fuchs": "CAFE FUCHS", "Café Lange": "CAFE LANGE", "Schwälmer Brotladen": "BROTLADEN",
        "Wein-Müller": "WEIN-MUELLER", "Diamond‘s Friseur": "DIAMONDS FRISEUR",
        "Ruch Backmanufaktur": "BACKMANUFAKTUR", "Heindrich Immobilien GmbH": "HEINDRICH",
        "Friedrich Pfeifferling Print & Copy": "PRINT & COPY", "KFZ-Schröder": "KFZ SCHROEDER",
        "Yellow! Sonnenstudio": "YELLOW SONNENSTUDIO", "Lifestyle by Rebekka Löwer": "LIFESTYLE",
        "Hair Sister‘s": "HAIR SISTERS", "Hair-Residenz": "HAIR RESIDENZ",
        "jatho": "JATHO", "Fritze Kiosk": "FRITZE KIOSK", "Achim Wiegand": "ACHIM WIEGAND",
        "Top Clean": "TOP CLEAN", "Hess Hören": "HESS HOEREN", "Scissor Hands": "SCISSOR HANDS",
        "Med Juwelier": "MED JUWELIER", "Elsbeth": "ELSBETH", "Goldschmiede Hartung": "GOLDSCHMIEDE",
        "Lucie Hicks": "LUCIE HICKS", "Rooks & Rocks": "ROOKS & ROCKS", "Natura Medica": "NATURA MEDICA",
        "Rotopol": "ROTOPOL", "Wildwood Gallery": "WILDWOOD", "34vintage": "34VINTAGE",
        "Blatt+Form": "BLATT+FORM", "Supporter-Team": "SUPPORTER TEAM", "Magazin": "MAGAZIN",
        "pralinenwerkstatt": "PRALINENWERKSTATT", "Carpe Diem": "CARPE DIEM", "Herzensgut": "HERZENSGUT",
        "Ma Vie": "MA VIE", "Lephant": "LEPHANT", "Cat Jira Spa": "CAT JIRA SPA",
        "Sarah Cosmetics": "SARAH COSMETICS", "Euro Coiffeur": "EURO COIFFEUR", "Haar Manufaktur": "HAAR MANUFAKTUR",
        "One Hair": "ONE HAIR", "Optik Biese": "OPTIK BIESE", "Team Aktuell": "TEAM AKTUELL",
        "KISS STUDIO": "KISS STUDIO", "Hanf Centrale": "HANF CENTRALE", "Gerhard Hain": "GERHARD HAIN",
        "Kosmetiksalon Margret": "KOSMETIKSALON", "Jenny B.": "JENNY B", "Kosmetik": "KOSMETIK",
        "Designerie": "DESIGNERIE", "Ulrich Fiedler": "ULRICH FIEDLER", "Kerem Kirali": "KEREM KIRALI",
        "Ankauf & Verkauf": "ANKAUF & VERKAUF", "magsky": "MAGSKY", "Firat": "FIRAT",
        "Nr. 94": "NR 94", "hab selig": "HAB SELIG", "Wasch-Treff": "WASCH-TREFF",
    }
    out: dict[str, tuple[str, tuple[int, int, int], tuple[int, int, int]]] = {}
    for si, s in enumerate(gt["osm"].get("shops") or []):
        nm = s.get("name")
        wx, wz = s.get("wx"), s.get("wz")
        if not nm or wx is None or wz is None:
            continue
        best = None
        bd = 15.0
        for b in all_b:
            if b["id"] in HERO_IDS:
                continue
            d = math.hypot(float(b["cx"]) - float(wx), float(b["cz"]) - float(wz))
            if d < bd:
                bd = d
                best = b
        if best is None or best["id"] in out:
            continue
        disp = special.get(nm) or _nice_ascii(nm.upper(), 18)
        if not disp:
            continue
        bg, fg = SIGN_PALETTE[si % len(SIGN_PALETTE)]
        out[best["id"]] = (disp, bg, fg)
    return out


# Hand-tuned hero Goethestern corner façades (bespoke Erker, wrap shops, steep slate/clay roofs)
GOETHESTERN_CORNER_OPT: dict[str, dict] = {
    "way/52039373": dict(hero_style=True, force_erker=True, force_corner_shop=True, force_recess=True, detail=1, shop_text="JATHO", sign_bg=(18, 42, 32), sign_fg=(242, 238, 224), wall_override="plaster_cream_de", roof_override="gable", roof_mat_override="roof_clay_de"),
    "way/52039374": dict(hero_style=True, force_erker=True, force_corner_shop=True, force_recess=True, detail=1, wall_override="plaster_warm_de", roof_override="gable", roof_mat_override="roof_slate_de"),
    "way/52039634": dict(hero_style=True, force_erker=True, force_corner_shop=True, force_recess=True, detail=1, shop_text="ACHIM WIEGAND", sign_bg=(28, 34, 44), sign_fg=(244, 242, 236), wall_override="plaster_cream_de", roof_override="gable", roof_mat_override="roof_clay_de"),
    "way/52039635": dict(hero_style=True, force_corner_shop=True, shop_text="FRITZE KIOSK", sign_bg=(150, 28, 24), sign_fg=(250, 242, 220), wall_override="plaster_warm_de", roof_override="hip", roof_mat_override="roof_slate_de"),
    "way/52039632": dict(hero_style=True, force_corner_shop=True, wall_override="plaster_cream_de", roof_override="hip", roof_mat_override="roof_clay_de"),
    "way/52039636": dict(hero_style=True, force_erker=True, force_corner_shop=True, force_recess=True, detail=1, shop_text="TOP CLEAN", sign_bg=(24, 48, 84), sign_fg=(240, 244, 250), wall_override="plaster_warm_de", roof_override="gable", roof_mat_override="roof_clay_de"),
    "way/46271034": dict(hero_style=True, force_erker=True, force_corner_shop=True, force_recess=True, detail=1, shop_text="ELSBETH", sign_bg=(54, 30, 36), sign_fg=(246, 232, 218), wall_override="plaster_cream_de", roof_override="gable", roof_mat_override="roof_slate_de"),
    "way/45877098": dict(hero_style=True, force_erker=True, force_corner_shop=True, force_recess=True, detail=1, wall_override="plaster_warm_de", roof_override="gable", roof_mat_override="roof_clay_de"),
    "way/51944592": dict(hero_style=True, force_erker=True, force_corner_shop=True, force_recess=True, detail=1, wall_override="plaster_cream_de", roof_override="gable", roof_mat_override="roof_clay_de"),
    "way/52039376": dict(hero_style=True, force_erker=True, force_recess=True, detail=1, shop_text="GOLDSCHMIEDE", sign_bg=(36, 30, 22), sign_fg=(244, 220, 166), wall_override="plaster_warm_de", roof_override="hip", roof_mat_override="roof_slate_de"),
    "way/1394495036": dict(hero_style=True, force_corner_shop=True, wall_override="plaster_cream_de", roof_override="gable", roof_mat_override="roof_clay_de"),
    "way/1394495035": dict(hero_style=True, force_erker=True, force_corner_shop=True, wall_override="plaster_warm_de", roof_override="gable", roof_mat_override="roof_clay_de"),
    "way/51944599": dict(hero_style=True, force_erker=True, wall_override="plaster_cream_de", roof_override="gable", roof_mat_override="roof_slate_de"),
    "Building_DEHE06180000xobL": dict(hero_style=False, modern_override=True, wall_override="plaster_grey_de", roof_override="flat", trim_mat="concrete_conc"),
    "way/117364215": dict(hero_style=True, force_erker=True, wall_override="plaster_warm_de", roof_override="hip", roof_mat_override="roof_clay_de"),
}


def _add_parked_car_safe(sc: MapScene, wx: float, wz: float, yaw_deg: float, style: str = "sedan", color=(190, 193, 196), rects: list[dict] | None = None) -> bool:
    """Place a detailed mapkit parked car on a verified clear, nearly-flat off-asphalt kerb spot (zero road_hits/levitation)."""
    L, W = (4.95, 1.95) if style == "van" else ((4.62, 1.82) if style == "wagon" else (4.46, 1.80))
    r = math.radians(yaw_deg)
    c, s = math.cos(r), math.sin(r)
    ys = []
    for iu in (-0.46, -0.2, 0.0, 0.2, 0.46):
        for iv in (-0.46, 0.0, 0.46):
            lx, ly = iu * L, iv * W
            dx = lx * c - ly * s
            dz = -(lx * s + ly * c)
            px, pz = wx + dx, wz + dz
            if sc.is_asphalt(px, pz) or not _clear_of_asphalt(sc, px, pz, 0.22):
                return False
            ys.append(sc.ground_y(px, pz))
    if not ys or (max(ys) - min(ys)) > 0.095:
        return False
    if rects is not None:
        for iu in (-0.45, 0.0, 0.45):
            for iv in (-0.45, 0.0, 0.45):
                lx, ly = iu * L, iv * W
                px, pz = wx + (lx * c - ly * s), wz - (lx * s + ly * c)
                if not _point_rect_dist_ok(px, pz, rects, 0.35):
                    return False
    # avoid lamp positions / placed trees already present
    for t in sc.tree_instances:
        if math.hypot(float(t.get("x", t.get("wx", 0))) - wx, float(t.get("z", t.get("wz", 0))) - wz) < 3.2:
            return False
    try:
        mk_props.add_parked_car(sc, (wx, wz), yaw_deg, style=style, color=color, base_y_override=float(max(ys)) + 0.004)
        if not hasattr(sc, "_ks_car_pts"):
            sc._ks_car_pts = []
        sc._ks_car_pts.append((wx, wz))
        return True
    except Exception as e:
        print("  car warn:", e)
        return False


def _add_parkstrasse_streetscape(sc: MapScene, key: str, rects: list[dict], placed_trees: list[tuple[float, float]]) -> None:
    """Cycle 4 Parkstrasse corridor: legitimate OFF-STREET parked cars (OSM parking lots & PENNY forecourt only,
    zero sidewalk parking), curated street trees clear of the Parkstrasse 43 hero sightline, lamps, benches, signs."""
    def z_park(x: float) -> float:
        return -7141.0 + 0.136 * (x - 5158.0)

    # Cycle 5: legitimate OFF-STREET parked cars in verified clear OSM lots / PENNY forecourt pockets + painted stall stripes
    # (all verified against live GM_ASPHALT & building rects: ZERO sidewalk parking, wheel_sink=0, road_hits=0)
    offstreet_by_block = {
        "nw_goethe_west": [  # OSM parking lot way/1103877408
            (5006.4, -6914.9, 0.0, "sedan", (156, 160, 166)),
        ],
        "querallee_hero": [  # OSM public parking lot way/39655458 (Querallee rear)
            (5144.3, -7001.2, 0.0, "wagon", (40, 52, 68)),
            (5150.6, -7004.9, 0.0, "van", (214, 214, 210)),
        ],
        "goethestern_hero": [  # OSM parking lot way/970597361 (north of Goethestern)
            (5273.4, -6924.1, 0.0, "sedan", (174, 178, 182)),
            (5268.0, -6927.0, 0.0, "sedan", (36, 64, 108)),
            (5270.7, -6921.3, 90.0, "sedan", (208, 206, 198)),
        ],
        "ne_east_penny": [  # PENNY forecourt pockets + OSM lot way/682384839 (all verified clear of live GM_ASPHALT)
            # Cycle 6: 2 cars parked in the north forecourt bay (x~5502/5513, z~-6973) replacing 1 loose wagon
            (5448.2, -7054.2, 0.0, "sedan", (54, 84, 62)),
            (5510.0, -7070.0, 90.0, "sedan", (72, 86, 102)),
            (5502.4, -6973.6, 90.0, "sedan", (48, 62, 82)),
            (5513.6, -6972.0, 90.0, "wagon", (176, 180, 186)),
        ],
    }
    n_cars = 0
    for cx_c, cz_c, yw, st_, col in offstreet_by_block.get(key, []):
        if _add_parked_car_safe(sc, cx_c, cz_c, yw, style=st_, color=col, rects=rects):
            n_cars += 1
    # Painted white stall divider stripes on verified clear lot strips (RM_WhiteStripeDE; finalized to RM_* decals)
    stall_lines_by_block = {
        "querallee_hero": [
            ((5135.2, -7024.4), (5140.6, -7024.4)), ((5135.2, -7022.1), (5140.6, -7022.1)),
            ((5141.6, -7002.4), (5147.0, -7002.4)), ((5141.6, -7000.0), (5147.0, -7000.0)),
            ((5147.9, -7006.1), (5153.3, -7006.1)), ((5147.9, -7003.7), (5153.3, -7003.7)),
        ],
        "ne_east_penny": [
            ((5445.9, -7052.9), (5450.5, -7052.9)), ((5445.9, -7055.5), (5450.5, -7055.5)),
            # Cycle 6: painted stall dividers in the PENNY north forecourt bay (all verified clear over GM_ASPHALT)
            ((5499.7, -6975.9), (5505.1, -6975.9)), ((5505.9, -6975.9), (5511.3, -6975.9)),
            ((5505.9, -6971.3), (5511.3, -6971.3)), ((5505.4, -6976.2), (5505.4, -6970.9)),
            ((5499.4, -6976.4), (5505.4, -6976.4)), ((5516.6, -6974.6), (5516.6, -6969.3)),
            ((5510.6, -6974.8), (5516.6, -6974.8)), ((5508.0, -6974.4), (5521.0, -6974.4)),
            ((5516.2, -6974.4), (5516.2, -6969.8)), ((5521.0, -6974.4), (5521.0, -6969.8)),
        ],
    }
    n_sl = 0
    for (x0_, z0_), (x1_, z1_) in stall_lines_by_block.get(key, []):
        # subdivide into short quads following terrain (+0.030 m above ground, 0.10 m wide)
        seg_len = math.hypot(x1_ - x0_, z1_ - z0_)
        if seg_len < 0.8:
            continue
        nseg = max(1, int(math.ceil(seg_len / 1.3)))
        ux_, uz_ = (x1_ - x0_) / seg_len, (z1_ - z0_) / seg_len
        px_, pz_ = -uz_ * 0.05, ux_ * 0.05
        ok_line = True
        for k in range(nseg):
            ta, tb = k / float(nseg), (k + 1) / float(nseg)
            ax_, az_ = x0_ + (x1_ - x0_) * ta, z0_ + (z1_ - z0_) * ta
            bx_, bz_ = x0_ + (x1_ - x0_) * tb, z0_ + (z1_ - z0_) * tb
            for qx, qz in ((ax_, az_), (bx_, bz_)):
                if sc.is_asphalt(qx, qz) or not _clear_of_asphalt(sc, qx, qz, 0.02):
                    ok_line = False
                    break
            if not ok_line:
                break
        if not ok_line:
            continue
        for k in range(nseg):
            ta, tb = k / float(nseg), (k + 1) / float(nseg)
            ax_, az_ = x0_ + (x1_ - x0_) * ta, z0_ + (z1_ - z0_) * ta
            bx_, bz_ = x0_ + (x1_ - x0_) * tb, z0_ + (z1_ - z0_) * tb
            pa = sc.to_local(ax_ - px_, sc.ground_y(ax_, az_) + 0.032, az_ - pz_)
            pb = sc.to_local(bx_ - px_, sc.ground_y(bx_, bz_) + 0.032, bz_ - pz_)
            pc = sc.to_local(bx_ + px_, sc.ground_y(bx_, bz_) + 0.032, bz_ + pz_)
            pd = sc.to_local(ax_ + px_, sc.ground_y(ax_, az_) + 0.032, az_ + pz_)
            sc.mesh.add_quad_auto_uv(pa, pb, pc, pd, "RM_WhiteStripeDE", uv_scale=0.5, force_up=True)
        n_sl += 1
    if key in offstreet_by_block:
        print(f"  [KS-015] {key}: off-street parked cars={n_cars} stall_lines={n_sl}")

    if key == "querallee_hero":
        # Curated Parkstrasse street trees: kept clear of the Parkstrasse 43 facade/turret sightline from both directions
        tree_specs = [
            (5192.0, -7130.4, "linden"), (5208.0, -7128.2, "oak"), (5224.0, -7126.0, "linden"),
            (5136.0, -7150.1, "linden"),
            # Cycle 5: Parkstrasse canopy east of hero (clears P43 sightline AND camera foreground: no trees between camera and P45)
            (5215.0, -7128.2, "linden"), (5231.0, -7125.5, "oak"), (5143.0, -7148.8, "linden"),
        ]
        tn = 0
        for tx, tz, sp in tree_specs:
            if _add_tree_safe(sc, tx, tz, rects, placed_trees, species=sp, scale=1.08, yaw=float((tx * 13.0) % 360.0), pad=0.85, min_sep=7.0, rect_margin=1.85):
                tn += 1
        print(f"  [KS-015] {key}: Parkstrasse trees={tn}")
        # Lamps, benches, bollards, signs along Parkstrasse
        for lx, lz in ((5180.5, -7118.6), (5210.5, -7114.6), (5142.0, -7140.4)):
            _add_lamp_safe(sc, lx, lz, height=6.6, rects=rects)
        for bx, bz, yw in ((5172.0, -7136.4, -8.0), (5204.0, -7133.6, -8.0), (5196.0, -7119.6, 172.0)):
            _add_bench_safe(sc, bx, bz, yw, rects=rects, rmargin=1.2)
        for bx, bz in ((5186.5, -7131.4), (5189.5, -7130.9), (5192.5, -7130.4), (5174.5, -7132.3), (5177.5, -7131.8), (5180.5, -7131.2)):
            _add_bollard_safe(sc, bx, bz, 0.0, rects, rmargin=0.8)
        for sx, sz, yw, cd in ((5166.0, -7138.4, 172.0, "Z274-30"), (5184.0, -7135.2, -8.0, "Z286"),
                               (5206.0, -7130.6, 172.0, "Z205"), (5216.0, -7117.6, -8.0, "Z274-30")):
            _add_stvo_sign_clean(sc, sx, sz, yaw_deg=yw, code=cd, height=2.25, clear_r=0.65)
        # Low front-yard hedges along north sidewalk pockets
        for hx, hz, sd in ((5176.5, -7118.6, 911), (5198.0, -7115.2, 912), (5212.0, -7113.2, 913)):
            _add_hedge_near(sc, hx, hz, rects, sd, height=0.92, width=0.72, min_off=0.0)
    elif key == "goethestern_hero":
        tree_specs = [(5240.0, -7124.4, "linden"), (5256.0, -7122.3, "oak"), (5272.0, -7120.1, "linden"),
                      (5288.0, -7117.7, "linden"), (5248.0, -7135.3, "oak"), (5264.0, -7132.7, "linden"),
                      (5280.0, -7131.3, "linden"), (5296.0, -7127.9, "oak"),
                      # Cycle 5: Parkstrasse canopy east of the hero (north verge)
                      (5279.0, -7118.9, "linden"), (5295.0, -7117.2, "oak"), (5310.0, -7115.1, "linden"),
                      (5330.0, -7110.2, "linden"), (5344.0, -7110.3, "oak")]
        for tx, tz, sp in tree_specs:
            _add_tree_safe(sc, tx, tz, rects, placed_trees, species=sp, scale=1.05, yaw=float((tx * 11.0) % 360.0), pad=0.85, min_sep=7.2, rect_margin=1.9)
        for lx, lz in ((5248.0, -7126.0), (5284.0, -7122.0)):
            _add_lamp_safe(sc, lx, lz, height=6.6, rects=rects)
        for bx, bz, yw in ((5262.0, -7128.6, 172.0), (5292.0, -7124.0, 172.0)):
            _add_bench_safe(sc, bx, bz, yw, rects=rects, rmargin=1.2)
        for sx, sz, yw, cd in ((5252.0, -7120.0, 172.0, "Z205"), (5276.0, -7126.4, -8.0, "Z274-30")):
            _add_stvo_sign_clean(sc, sx, sz, yaw_deg=yw, code=cd, height=2.25, clear_r=0.65)
    elif key == "sw_parkstrasse":
        tree_specs = [(5040.0, -7154.1, "linden"), (5064.0, -7148.9, "oak"), (5088.0, -7145.4, "linden"),
                      (5048.0, -7160.6, "linden"), (5064.0, -7158.4, "oak"), (5080.0, -7156.3, "linden")]
        for tx, tz, sp in tree_specs:
            _add_tree_safe(sc, tx, tz, rects, placed_trees, species=sp, scale=1.05, yaw=float((tx * 9.0) % 360.0), pad=0.85, min_sep=7.2, rect_margin=1.9)
        for lx, lz in ((5056.0, -7151.0), (5088.0, -7146.0)):
            _add_lamp_safe(sc, lx, lz, height=6.6, rects=rects)
    elif key == "ne_east_penny":
        tree_specs = [(5358.0, -7108.4, "linden")]
        for tx, tz, sp in tree_specs:
            _add_tree_safe(sc, tx, tz, rects, placed_trees, species=sp, scale=1.04, yaw=float((tx * 9.0) % 360.0), pad=0.85, min_sep=7.2, rect_margin=1.9)
    elif key == "s_east":
        tree_specs = [(5278.0, -7129.0, "linden"), (5292.0, -7127.0, "oak"), (5306.0, -7125.0, "linden"),
                      (5322.0, -7123.0, "linden"),
                      # Cycle 5: south verge extension
                      (5255.0, -7133.4, "oak"), (5271.0, -7132.2, "linden")]
        for tx, tz, sp in tree_specs:
            _add_tree_safe(sc, tx, tz, rects, placed_trees, species=sp, scale=1.05, yaw=float((tx * 9.0) % 360.0), pad=0.85, min_sep=7.2, rect_margin=1.9)
        for lx, lz in ((5286.0, -7126.0), (5316.0, -7121.5)):
            _add_lamp_safe(sc, lx, lz, height=6.6, rects=rects)
        for bx, bz, yw in ((5296.0, -7120.6, 172.0), (5310.0, -7118.4, 172.0)):
            _add_bench_safe(sc, bx, bz, yw, rects=rects, rmargin=1.2)
        for sx, sz, yw, cd in ((5300.0, -7124.6, 172.0, "Z274-30"), (5320.0, -7119.8, -8.0, "Z205")):
            _add_stvo_sign_clean(sc, sx, sz, yaw_deg=yw, code=cd, height=2.25, clear_r=0.65)


def _add_gewerkschaft_forecourt(sc: MapScene, rects: list[dict], placed_trees: list[tuple[float, float]]) -> None:
    """ver.di Gewerkschaftshaus / DB forecourt plaza north of the building (Kölnische Str. 81):
    paved entrance apron, steel entrance canopy with slender columns, flagpoles (ver.di green + red),
    planters, benches, bollard row, StVO signs."""
    # Building north facade runs along z ~ -7101.7, x 5498..5574. Clear apron z -7112..-7094.
    # 1) Draped pale paver apron strip in front of the north entrance
    y_top_apron = sc.ground_y(5530.0, -7104.0)
    for ix in range(6):
        xa, xb = 5508.0 + ix * 9.0, 5508.0 + (ix + 1) * 9.0
        pts = [(xa, -7110.5), (xb, -7110.5), (xb, -7096.5), (xa, -7096.5)]
        if all(not sc.is_asphalt(p[0], p[1]) for p in pts):
            lpts = [sc.to_local(px, sc.ground_y(px, pz) + 0.035, pz) for (px, pz) in pts]
            # upward normal
            e1 = (lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1])
            e2 = (lpts[2][0] - lpts[0][0], lpts[2][1] - lpts[0][1])
            if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
                lpts = [lpts[0], lpts[3], lpts[2], lpts[1]]
            sc.mesh.add_quad_auto_uv(lpts[0], lpts[1], lpts[2], lpts[3], "PaleGranitePavingDE", uv_scale=0.5)
    # 2) Main entrance canopy projecting north from building center (x ~ 5534)
    cn_x, cn_z = 5534.0, -7107.2
    gy_cn = sc.ground_y(cn_x, -7101.4)
    _add_box_local_rot(sc, cn_x, gy_cn + 3.55, cn_z, 10.5, 0.24, 4.6, 0.0, "AnodizedMullionDE", uv_scale=0.5)
    _add_box_local_rot(sc, cn_x, gy_cn + 3.74, cn_z, 10.7, 0.14, 4.8, 0.0, "steel" if False else "GalvSteelDE", uv_scale=0.5)
    for kx in (-4.6, 4.6):
        px, pz = cn_x + kx, cn_z - 1.9
        gy_p = sc.ground_y(px, pz)
        lx_p, ly_p, lz_p = sc.to_local(px, gy_p, pz)
        sc.mesh.add_cylinder_world(lx_p, ly_p, lz_p - 0.35, lz_p + 3.48, 0.085, "AnodizedMullionDE", segs=10, cap_top=True)
    # 3) Flagpoles with green/red flags at the forecourt west edge
    for fi, (fx, fz, fmat, frgb) in enumerate(((5516.0, -7099.5, "verdi_green", (22, 132, 72)), (5519.6, -7099.9, "verdi_red", (190, 32, 40)))):
        if _clear_of_asphalt(sc, fx, fz, 0.55) and _point_rect_dist_ok(fx, fz, rects, 1.4):
            gy_f = sc.ground_y(fx, fz)
            lx_f, ly_f, lz_f = sc.to_local(fx, gy_f, fz)
            sc.mesh.add_cylinder_world(lx_f, ly_f, lz_f - 0.35, lz_f + 7.6, 0.075, "GalvSteelDE", segs=8, cap_top=True)
            sc.mesh.add_cylinder_world(lx_f, ly_f, lz_f - 0.10, lz_f + 0.55, 0.24, "DarkGraniteDE", segs=8, cap_top=True)
            # Flag cloth (banner)
            bx0 = fx + 0.10
            bz = fz
            pts_w = [
                (bx0, gy_f + 7.45, bz), (bx0 + 1.9, gy_f + 7.15, bz + 0.12),
                (bx0 + 1.9, gy_f + 5.35, bz + 0.12), (bx0, gy_f + 5.65, bz),
            ]
            _emit_oriented_quad(sc, pts_w[0], pts_w[1], pts_w[2], pts_w[3], 0.0, -1.0, "AwningGreenDE" if fi == 0 else "AwningRedDE")
            _emit_oriented_quad(sc, pts_w[0], pts_w[1], pts_w[2], pts_w[3], 0.0, 1.0, "AwningGreenDE" if fi == 0 else "AwningRedDE")
            sc.register_collision_box(f"verdi_flagpole_{fi}", "pole", fx, fz, 0.24, 0.24, 0.0, gy_f, 7.6)
    # 4) Forecourt furniture: benches, planters, bollard row, lamp, trees
    _add_bench_safe(sc, 5524.0, -7100.4, 0.0, rects=rects, rmargin=1.3)
    _add_bench_safe(sc, 5544.5, -7100.2, 0.0, rects=rects, rmargin=1.3)
    _add_bench_safe(sc, 5552.0, -7104.5, 90.0, rects=rects, rmargin=1.3)
    _add_planter_safe(sc, 5512.5, -7105.8, 5.0, seed=851, rects=rects, rmargin=1.2)
    _add_planter_safe(sc, 5558.0, -7100.8, 25.0, seed=852, rects=rects, rmargin=1.2)
    for bx in (5510.0, 5516.0, 5522.0, 5528.0, 5540.0, 5546.0, 5552.0, 5558.0):
        _add_bollard_safe(sc, bx, -7095.6 + 0.09 * (bx - 5534.0), 0.0, rects, rmargin=0.9, base_y=sc.ground_y(bx, -7095.6 + 0.09 * (bx - 5534.0)))
    _add_lamp_safe(sc, 5507.0, -7104.0, height=7.4, rects=rects)
    _add_lamp_safe(sc, 5560.0, -7103.5, height=7.4, rects=rects)
    for sx, sz, yw, cd in ((5505.0, -7108.5, 90.0, "Z286"), (5561.0, -7107.0, 270.0, "Z205")):
        _add_stvo_sign_clean(sc, sx, sz, yaw_deg=yw, code=cd, height=2.3, clear_r=0.7)
    for tx, tz, sp in ((5504.5, -7100.5, "linden"), (5562.0, -7100.0, "linden"), (5548.0, -7110.8, "oak")):
        _add_tree_safe(sc, tx, tz, rects, placed_trees, species=sp, scale=1.02, yaw=float((tx * 7.0) % 360.0), pad=0.85, min_sep=7.2, rect_margin=2.0)
    # Bespoke ver.di pylon sign at plaza corner
    px_s, pz_s = 5510.0, -7097.2
    if _clear_of_asphalt(sc, px_s, pz_s, 0.8) and _point_rect_dist_ok(px_s, pz_s, rects, 1.6):
        gy_s = sc.ground_y(px_s, pz_s)
        _add_box_local_rot(sc, px_s, gy_s + 0.08, pz_s, 1.5, 0.30, 0.55, 0.2, "DarkGraniteDE", uv_scale=0.5)
        _add_box_local_rot(sc, px_s, gy_s + 1.55, pz_s, 1.35, 2.55, 0.28, 0.2, "DarkMetalFrameDE", uv_scale=0.5)
        sk_v = _sign_key(sc, "ver.di", bg=(22, 132, 72), fg=(250, 250, 246))
        if sk_v:
            nx_v, nz_v = -math.sin(0.2), math.cos(0.2)
            _add_sign_plane(sc, px_s + nx_v * 0.17, gy_s + 2.35, pz_s + nz_v * 0.17, 1.10, 0.52, nx_v, nz_v, sk_v)
            _add_sign_plane(sc, px_s - nx_v * 0.17, gy_s + 2.35, pz_s - nz_v * 0.17, 1.10, 0.52, -nx_v, -nz_v, sk_v)
        sc.register_collision_box("verdi_forecourt_pylon", "structure", px_s, pz_s, 1.5, 0.55, 11.5, gy_s, 2.9)


def _z_park(x: float) -> float:
    return -7141.0 + 0.136 * (float(x) - 5158.0)


def _z_koel(x: float) -> float:
    return -7276.8 + 0.129 * (float(x) - 4953.0)


# Bespoke corridor building overrides (Cycle 3: signature Vorderer Westen Grunderzeit / modern buildings)
CORRIDOR_BUILDING_OPT: dict[str, dict] = {
    # Parkstrasse north side (viewed in commons_09/10)
    "way/45781981": dict(hero_style=True, corridor=True, force_recess=True, force_corner_shop=True, park_shop=True, detail=1,
                         wall_override="WarmIvoryStuccoDE", roof_override="gable", roof_mat_override="roof_slate_de",
                         trim_mat="SandstoneTrimDE", shop_text="FRISEUR", sign_bg=(74, 24, 24), sign_fg=(250, 236, 208)),
    "Building_DEHE06180000xoe5": dict(hero_style=True, corridor=True, force_recess=True, force_corner_shop=True, park_shop=True, detail=1,
                                      wall_override="WarmIvoryStuccoDE", roof_override="gable", roof_mat_override="roof_clay_de",
                                      trim_mat="SandstoneTrimDE"),
    "way/45781983": dict(hero_style=True, corridor=True, force_recess=True, force_corner_shop=True, park_shop=True, detail=1,
                         wall_override="BrightCreamStuccoDE", roof_override="gable", roof_mat_override="roof_slate_de"),
    "way/45781984": dict(hero_style=True, corridor=True, force_recess=True, force_corner_shop=True, park_shop=True, detail=1,
                         wall_override="BrightCreamStuccoDE", roof_override="gable", roof_mat_override="roof_clay_de"),
    "way/45781985": dict(hero_style=True, corridor=True, force_recess=True, force_corner_shop=True, park_shop=True, detail=1,
                         wall_override="WarmIvoryStuccoDE", roof_override="gable", roof_mat_override="roof_slate_de"),
    "Building_DEHE06180000xoin": dict(hero_style=True, corridor=True, force_recess=True, park_shop=True, cornice_hero=True, detail=1,
                                      wall_override="BrightCreamStuccoDE", roof_override="hip", roof_mat_override="roof_slate_de",
                                      trim_mat="SandstoneTrimDE"),
    "way/45741560": dict(hero_style=True, corridor=True, force_recess=True, park_shop=True, detail=1,
                         wall_override="WarmIvoryStuccoDE", roof_override="hip", roof_mat_override="roof_slate_de",
                         trim_mat="SandstoneTrimDE"),
    "way/37826060": dict(hero_style=True, corridor=True, force_recess=True, park_shop=True, detail=1,
                         wall_override="BrightCreamStuccoDE", roof_override="gable", roof_mat_override="roof_clay_de"),
    "way/37043880": dict(hero_style=True, corridor=True, force_recess=True, park_shop=True, detail=1,
                         wall_override="WarmIvoryStuccoDE", roof_override="gable", roof_mat_override="roof_slate_de"),
    # Parkstrasse south side (commons_09/10 foreground/background)
    "Building_DEHE06180000xnxe": dict(hero_style=True, corridor=True, force_recess=True, force_corner_shop=True, park_shop=True, detail=1,
                                      wall_override="BrightCreamStuccoDE", roof_override="gable", roof_mat_override="roof_clay_de",
                                      trim_mat="SandstoneTrimDE", shop_text="BAECKEREI", sign_bg=(86, 52, 18), sign_fg=(252, 244, 220)),
    "way/45935210": dict(hero_style=True, corridor=True, force_recess=True, force_corner_shop=True, park_shop=True, detail=1,
                         wall_override="WarmIvoryStuccoDE", roof_override="gable", roof_mat_override="roof_slate_de",
                         trim_mat="SandstoneTrimDE"),
    "way/46193487": dict(hero_style=True, corridor=True, force_recess=True, force_corner_shop=True, park_shop=True, detail=1,
                         wall_override="WarmIvoryStuccoDE", roof_override="gable", roof_mat_override="roof_clay_de",
                         trim_mat="SandstoneTrimDE"),
    "way/46193488": dict(hero_style=True, corridor=True, force_recess=True, park_shop=True, detail=1,
                         wall_override="BrightCreamStuccoDE", roof_override="gable", roof_mat_override="roof_slate_de",
                         trim_mat="SandstoneTrimDE"),
    "Building_DEHE06180000xnx2": dict(hero_style=True, corridor=True, force_recess=True, force_corner_shop=True, park_shop=True, detail=1,
                                      wall_override="BrightCreamStuccoDE", roof_override="gable", roof_mat_override="roof_clay_de",
                                      trim_mat="SandstoneTrimDE", shop_text="OPTIK", sign_bg=(26, 40, 78), sign_fg=(248, 240, 222)),
    "Building_DEHE06180000xnLN": dict(hero_style=True, corridor=True, force_recess=True, park_shop=True, detail=1,
                                      wall_override="WarmIvoryStuccoDE", roof_override="gable", roof_mat_override="roof_clay_de"),
    "way/46193798": dict(hero_style=True, corridor=True, force_recess=True, park_shop=True, detail=1,
                         wall_override="BrightCreamStuccoDE", roof_override="hip", roof_mat_override="roof_slate_de"),
    # Modern towers: glass curtain-wall treatment
    "Building_DEHE06180000xoj6": dict(hero_style=True, modern_override=True, wall_override="plaster_grey_de", roof_override="flat",
                                      trim_mat="concrete_conc", roof_mat_override="roof_slate_de"),
    "Building_DEHE06180000xoa3": dict(hero_style=True, modern_override=True, wall_override="plaster_grey_de", roof_override="flat",
                                      trim_mat="concrete_conc", roof_mat_override="roof_slate_de"),
    "way/50915413": dict(hero_style=True, modern_override=True, prefer_poly=False, wall_override="plaster_grey_de", roof_override="flat",
                         roof_mat_override="roof_slate_de"),
    "way/711240676": dict(hero_style=True, modern_override=True, prefer_poly=False, wall_override="plaster_grey_de", roof_override="flat",
                          roof_mat_override="roof_slate_de"),
    "way/52038859": dict(hero_style=True, modern_override=True, wall_override="plaster_grey_de", roof_override="flat",
                         trim_mat="concrete_conc", roof_mat_override="roof_slate_de"),
    "way/241127474": dict(hero_style=True, modern_override=True, wall_override="plaster_grey_de", roof_override="flat",
                          trim_mat="concrete_conc", roof_mat_override="roof_slate_de"),
}


def build_all() -> None:
    gt = kbk.load_sector_gt(SECTOR_ID)
    bbox = [float(v) for v in gt["bbox"]]
    tiles = gt["sector"]["tiles"]
    print(f"[KS-015] tiles={tiles} bbox={bbox}")
    shop_map = _build_shop_map(gt)
    _prepare_opt_tex_cache()

    # Cycle 4: 8 strictly disjoint sub-blocks rebalanced to relieve nw_goethe_west (3.441) & goethestern_hero (3.427):
    # NW cut 5120 -> 5100 (moves way/45741560 + xoaP apartment tower to querallee_hero);
    # Goethe/NE north cut 5410 -> 5365 (moves 4 Annastrasse townhouses + way/241127474 tower to ne_east_penny);
    # South central cut 5260 -> 5215 & south east cut 5410 -> 5385 (shifts border parcels into s_east & se_gewerkschaft).
    X_N1 = 5096.0          # Cycle 5: north cut NW / Querallee hero (moves 2 border buildings, relieves NW budget)
    X_N2 = 5248.0          # Cycle 5: north cut Querallee hero / Goethestern hero (relieves goethestern_hero budget)
    X2 = 5365.0            # north cut Goethestern hero / NE Penny
    X_S1 = 5120.0          # south cut SW / South Central
    X_S2 = 5215.0          # south cut South Central / South East
    X2E = 5385.0           # south cut South East / SE Gewerkschaft
    ZCUT = -7132.0

    def assign(b: dict) -> str:
        x, z = float(b["cx"]), float(b["cz"])
        if z >= ZCUT:
            if x < X_N1:
                return "nw_goethe_west"
            if x < X_N2:
                return "querallee_hero"
            if x < X2:
                return "goethestern_hero"
            return "ne_east_penny"
        if x < X_S1:
            return "sw_parkstrasse"
        if x < X_S2:
            return "s_central"
        if x < X2E:
            return "s_east"
        return "se_gewerkschaft"

    block_keys = ["nw_goethe_west", "querallee_hero", "goethestern_hero", "ne_east_penny",
                  "sw_parkstrasse", "s_central", "s_east", "se_gewerkschaft"]
    groups: dict[str, list[dict]] = {k: [] for k in block_keys}
    for b in gt["buildings"]:
        if b["id"] in HERO_IDS or b["id"] in DUP_SKIP_IDS:
            continue
        groups[assign(b)].append(b)
    for k, v in groups.items():
        print(f"[KS-015] group {k}: {len(v)} buildings")

    specs_cfg = [
        ("nw_goethe_west", "ks015_nw_goethe_west", "KS-015 NW Goethestraße West, Church & Querallee Quarter",
         (5035.0, -6980.0), 310.0,
         [{"minX": 4950.25, "maxX": X_N1, "minZ": ZCUT, "maxZ": -6840.25}]),
        ("querallee_hero", "ks015_querallee_parkstrasse43", "KS-015 Querallee & Parkstraße 43 Gründerzeit Hero Quarter",
         (5175.0, -7130.0), 300.0,
         [{"minX": X_N1, "maxX": X_N2, "minZ": ZCUT, "maxZ": -6840.25}]),
        ("goethestern_hero", "ks015_goethestern_hero", "KS-015 Goethestern Star, Cafe Lange & Annastraße Tram Hub",
         (5300.0, -6980.0), 310.0,
         [{"minX": X_N2, "maxX": X2, "minZ": ZCUT, "maxZ": -6840.25}]),
        ("ne_east_penny", "ks015_ne_east_penny", "KS-015 NE Annastraße East, PENNY & Amplifon Retail Corridor",
         (5480.0, -6980.0), 310.0,
         [{"minX": X2, "maxX": 5599.75, "minZ": ZCUT, "maxZ": -6840.25}]),
        ("sw_parkstrasse", "ks015_sw_parkstrasse", "KS-015 SW Parkstraße & Querallee Gründerzeit Quarter",
         (5035.0, -7300.0), 350.0,
         [{"minX": 4950.25, "maxX": X_S1, "minZ": -7479.75, "maxZ": ZCUT}]),
        ("s_central", "ks015_s_central", "KS-015 South Central Annastraße & Kölnische Straße Quarter",
         (5190.0, -7300.0), 350.0,
         [{"minX": X_S1, "maxX": X_S2, "minZ": -7479.75, "maxZ": ZCUT}]),
        ("s_east", "ks015_s_east_koelnische", "KS-015 South East Kölnische Straße & School Quarter",
         (5300.0, -7300.0), 340.0,
         [{"minX": X_S2, "maxX": X2E, "minZ": -7479.75, "maxZ": ZCUT}]),
        ("se_gewerkschaft", "ks015_se_gewerkschaft", "KS-015 SE ver.di Gewerkschaftshaus, DB Office & Kölnische East",
         (5495.0, -7300.0), 330.0,
         [{"minX": X2E, "maxX": 5599.75, "minZ": -7479.75, "maxZ": ZCUT}]),
    ]

    hb_by_id = {b["id"]: b for b in gt["buildings"] if b["id"] in HERO_IDS}
    active_rails = list(gt["fsb"].get("tram_rails") or [])

    block_crossings = {
        "nw_goethe_west": [((5100.0, -7049.2), (5100.0, -7036.6), 3.0, 7), ((5100.0, -6910.6), (5100.0, -6899.2), 2.8, 6)],
        "querallee_hero": [((5214.0, -7032.2), (5214.0, -7020.4), 3.0, 7)],
        "goethestern_hero": [((5238.0, -7014.8), (5238.0, -7002.0), 3.0, 7), ((5408.0, -7004.4), (5408.0, -6991.4), 3.0, 7),
                             ((5362.0, -7028.5), (5348.0, -7043.0), 3.0, 7)],
        "ne_east_penny": [((5550.0, -6981.8), (5550.0, -6974.8), 3.0, 5)],
        "sw_parkstrasse": [((5118.0, -7436.0), (5118.0, -7426.2), 2.8, 5), ((5158.0, -7209.0), (5158.0, -7197.0), 2.8, 6)],
        "s_central": [((5300.0, -7214.0), (5312.0, -7217.0), 2.8, 6), ((5192.0, -7247.8), (5204.0, -7246.4), 2.8, 6)],
        "s_east": [((5386.0, -7223.1), (5398.0, -7221.9), 2.8, 6)],
        "se_gewerkschaft": [((5480.0, -7217.0), (5492.0, -7215.0), 2.8, 6)],
    }
    block_cycle_bands = {
        "nw_goethe_west": [((5103.0, -7049.2), (5103.0, -7036.6), 1.7), ((5103.0, -6910.6), (5103.0, -6899.2), 1.6)],
        "querallee_hero": [((5216.9, -7032.2), (5216.9, -7020.4), 1.7)],
        "goethestern_hero": [((5240.9, -7014.8), (5240.9, -7002.0), 1.7), ((5410.9, -7004.4), (5410.9, -6991.4), 1.6)],
        "ne_east_penny": [((5552.8, -6981.8), (5552.8, -6974.8), 1.5)],
        "sw_parkstrasse": [((5121.0, -7436.0), (5121.0, -7426.2), 1.6), ((5161.0, -7209.0), (5161.0, -7197.0), 1.5)],
        "s_central": [],
        "s_east": [],
        "se_gewerkschaft": [],
    }
    block_sidewalks = {
        "nw_goethe_west": [(5005.0, 5104.0, 1), (5005.0, 5104.0, -1), (5030.0, 5100.0, -1)],
        "querallee_hero": [(5128.0, 5222.0, 1), (5128.0, 5222.0, -1)],
        "goethestern_hero": [(5324.0, 5408.0, 1), (5370.0, 5408.0, -1), (5240.0, 5290.0, 1), (5240.0, 5290.0, -1)],
        "ne_east_penny": [(5465.0, 5525.0, 1), (5465.0, 5505.0, -1), (5532.0, 5590.0, 1), (5540.0, 5590.0, -1)],
        "sw_parkstrasse": [],
        "s_central": [],
        "s_east": [],
        "se_gewerkschaft": [],
    }
    # E-W sloped sidewalk runs along Parkstraße (SW/S) and Kölnische Straße (S/SE): (xa, xb, z_guess, z_slope, x_ref, side)
    # Cycle 5: dense short-segment sidewalk/curb coverage bridging every clear Parkstrasse / Koelnische window
    # (each span verified against live GM_ASPHALT & linear-grade guard -> curb_wavy=0, road_hits=0, 0 levitation)
    block_hsidewalks = {
        "nw_goethe_west": [],
        "querallee_hero": [
            # north side Parkstrasse
            (5134.0, 5146.0, _z_park(5140.0), 0.136, 5140.0, 1),
            (5146.0, 5158.0, _z_park(5152.0), 0.136, 5152.0, 1),
            (5178.0, 5194.0, _z_park(5186.0), 0.136, 5186.0, 1),
            (5194.0, 5210.0, _z_park(5202.0), 0.136, 5202.0, 1),
            (5210.0, 5226.0, _z_park(5218.0), 0.136, 5218.0, 1),
            (5239.0, 5247.0, _z_park(5243.0), 0.136, 5243.0, 1),
            # south side Parkstrasse (camera side)
            (5134.0, 5150.0, _z_park(5142.0), 0.136, 5142.0, -1),
            (5150.0, 5158.0, _z_park(5154.0), 0.136, 5154.0, -1),
            (5162.0, 5178.0, _z_park(5170.0), 0.136, 5170.0, -1),
            (5188.0, 5204.0, _z_park(5196.0), 0.136, 5196.0, -1),
            (5204.0, 5220.0, _z_park(5212.0), 0.136, 5212.0, -1),
            (5220.0, 5236.0, _z_park(5228.0), 0.136, 5228.0, -1),
        ],
        "goethestern_hero": [
            # north side Parkstrasse (5300..5312 probe + 5329..5361 windows)
            (5278.0, 5294.0, _z_park(5286.0), 0.136, 5286.0, 1),
            (5329.0, 5345.0, _z_park(5337.0), 0.136, 5337.0, 1),
            (5345.0, 5361.0, _z_park(5353.0), 0.136, 5353.0, 1),
            # south side Parkstrasse
            (5270.0, 5312.0, _z_park(5291.0), 0.136, 5291.0, -1),
            (5325.0, 5341.0, _z_park(5333.0), 0.136, 5333.0, -1),
            (5247.0, 5263.0, _z_park(5255.0), 0.136, 5255.0, -1),
        ],
        "ne_east_penny": [
            (5366.0, 5382.0, _z_park(5374.0), 0.136, 5374.0, 1),
            (5382.0, 5398.0, _z_park(5390.0), 0.136, 5390.0, 1),
            (5398.0, 5414.0, _z_park(5406.0), 0.136, 5406.0, 1),
            (5414.0, 5430.0, _z_park(5422.0), 0.136, 5422.0, 1),
            (5430.0, 5446.0, _z_park(5438.0), 0.136, 5438.0, 1),
            (5438.0, 5454.0, _z_park(5446.0), 0.136, 5446.0, -1),
        ],
        "sw_parkstrasse": [
            (4978.0, 4994.0, _z_park(4986.0), 0.136, 4986.0, 1),
            (4994.0, 5010.0, _z_park(5002.0), 0.136, 5002.0, 1),
            (5010.0, 5026.0, _z_park(5018.0), 0.136, 5018.0, 1),
            (5026.0, 5042.0, _z_park(5034.0), 0.136, 5034.0, 1),
            (5060.0, 5076.0, _z_park(5068.0), 0.136, 5068.0, 1),
            (5078.0, 5094.0, _z_park(5086.0), 0.136, 5086.0, 1),
            (5098.0, 5114.0, _z_park(5106.0), 0.136, 5106.0, 1),
            (4978.0, 4994.0, _z_park(4986.0), 0.136, 4986.0, -1),
            (4994.0, 5010.0, _z_park(5002.0), 0.136, 5002.0, -1),
            (5010.0, 5026.0, _z_park(5018.0), 0.136, 5018.0, -1),
            (5026.0, 5042.0, _z_park(5034.0), 0.136, 5034.0, -1),
            (5062.0, 5078.0, _z_park(5070.0), 0.136, 5070.0, -1),
            (5078.0, 5094.0, _z_park(5086.0), 0.136, 5086.0, -1),
            (5100.0, 5116.0, _z_park(5108.0), 0.136, 5108.0, -1),
        ],
        "s_central": [
            (5248.0, 5258.0, -7232.0, 0.065, 5253.0, 1),
        ],
        "s_east": [
            (5216.0, 5232.0, -7240.19, 0.095, 5224, 1),
            (5216.0, 5232.0, -7240.19, 0.095, 5224, -1),
            (5234.0, 5250.0, -7238.58, 0.095, 5242, -1),
            (5248.0, 5264.0, -7237.15, 0.095, 5256, 1),
            (5250.0, 5266.0, -7236.97, 0.095, 5258, -1),
            (5262.0, 5278.0, -7235.82, 0.095, 5270, -1),
            (5300.0, 5316.0, -7232.22, 0.095, 5308, 1),
            (5314.0, 5330.0, -7230.89, 0.095, 5322, 1),
            (5312.0, 5328.0, -7231.17, 0.095, 5320, -1),
            (5342.0, 5358.0, -7228.33, 0.095, 5350, 1),
            (5358.0, 5374.0, -7226.7, 0.095, 5366, 1),
            (5358.0, 5374.0, -7226.7, 0.095, 5366, -1),
        ],
        "se_gewerkschaft": [
            # Cycle 6: dense short segments bridging the remaining far-east Koelnische sidewalk gaps (x 5394..5582)
            (5394.0, 5410.0, -7218.56, 0.09, 5402.0, 1),
            (5410.0, 5426.0, -7217.12, 0.09, 5418.0, 1),
            (5398.0, 5414.0, -7218.2, 0.09, 5406.0, -1),
            (5440.0, 5480.0, -7213.34, 0.09, 5460, -1),
            (5480.0, 5500.0, -7210.64, 0.09, 5490, -1),
            (5460.0, 5480.0, -7212.44, 0.09, 5470, 1),
            (5480.0, 5500.0, -7210.54, 0.09, 5490, 1),
            (5504.0, 5520.0, -7208.66, 0.09, 5512.0, 1),
            (5524.0, 5540.0, -7206.86, 0.09, 5532.0, 1),
            (5530.0, 5548.0, -7206.23, 0.09, 5539, 1),
            (5524.0, 5540.0, -7206.86, 0.09, 5532.0, -1),
            (5548.0, 5566.0, -7204.61, 0.09, 5557, -1),
            (5560.0, 5578.0, -7203.53, 0.09, 5569, -1),
        ],
    }
    block_hedges = {
        "nw_goethe_west": [(4957.0, -7090.0, 61), (4948.0, -7076.0, 62), (5000.0, -7000.0, 63), (5068.0, -6925.0, 64)],
        "querallee_hero": [(5188.0, -7068.0, 65), (5224.0, -7072.0, 66), (5140.0, -7094.0, 67)],
        "goethestern_hero": [(5258.0, -7056.0, 73), (5272.0, -7059.0, 74), (5332.0, -6950.0, 75)],
        "ne_east_penny": [(5495.0, -7005.0, 81), (5498.0, -7103.0, 82), (5558.0, -6900.0, 85)],
        "sw_parkstrasse": [(5110.0, -7110.0, 91), (5105.0, -7118.0, 92), (5020.0, -7320.0, 93), (5040.0, -7365.0, 94)],
        "s_central": [(5200.0, -7258.0, 95), (5230.0, -7360.0, 96), (5248.0, -7440.0, 97)],
        "s_east": [(5340.0, -7255.0, 98), (5380.0, -7310.0, 99)],
        "se_gewerkschaft": [(5510.0, -7196.0, 83), (5535.0, -7240.0, 84)],
    }
    block_green = {
        "nw_goethe_west": dict(n_trees=14, n_lamps=5, n_benches=4, n_planters=3, seed_base=151),
        "querallee_hero": dict(n_trees=12, n_lamps=4, n_benches=3, n_planters=2, seed_base=157),
        "goethestern_hero": dict(n_trees=14, n_lamps=4, n_benches=3, n_planters=2, seed_base=152),
        "ne_east_penny": dict(n_trees=13, n_lamps=4, n_benches=2, n_planters=3, seed_base=153),  # Cycle 6: 2 scattered benches (NE island gained 4 outer seat blocks; keeps GLB <=3.35 MiB)
        "sw_parkstrasse": dict(n_trees=14, n_lamps=5, n_benches=4, n_planters=3, seed_base=154),
        "s_central": dict(n_trees=13, n_lamps=5, n_benches=4, n_planters=3, seed_base=155),
        "s_east": dict(n_trees=12, n_lamps=4, n_benches=3, n_planters=2, seed_base=158),
        "se_gewerkschaft": dict(n_trees=12, n_lamps=4, n_benches=3, n_planters=3, seed_base=156),
    }

    built_specs = []
    placed_trees: list[tuple[float, float]] = []
    for key, eid, ename, anchor_xz, radius, extra_masks in specs_cfg:
        blds = groups[key]
        print(f"[KS-015] Building {key} ({len(blds)} matched buildings)...")
        sc = MapScene(name=eid, tiles=tiles, anchor_xz=anchor_xz, radius=radius)
        _bind_shop_atlas(sc)
        _register_custom_mats(sc)
        rects: list[dict] = []
        block_rect = extra_masks[0]
        rng = random.Random(15000 + len(key) * 37 + int(abs(anchor_xz[1])))

        north_block = key in ("nw_goethe_west", "querallee_hero", "goethestern_hero", "ne_east_penny")
        for i, b in enumerate(blds):
            bid = b["id"]
            x, z = float(b["cx"]), float(b["cz"])
            if bid in RECOVER_OVERRIDES:
                opts = dict(RECOVER_OVERRIDES[bid])
            elif bid in CORRIDOR_BUILDING_OPT:
                opts = dict(CORRIDOR_BUILDING_OPT[bid])
            elif bid in GOETHESTERN_CORNER_OPT and key in ("goethestern_hero", "ne_east_penny", "querallee_hero"):
                opts = dict(GOETHESTERN_CORNER_OPT[bid])
            elif bid == "way/1394529254":
                opts = dict(prefer_poly=True, modern_override=True, wall_override="plaster_warm_de", roof_override="flat", trim_mat="concrete_conc")
            elif bid == "way/1394529252":
                opts = dict(prefer_poly=False, modern_override=True, wall_override="plaster_grey_de", roof_override="flat", trim_mat="concrete_conc")
            elif bid == "way/39522343":
                opts = dict(hero_style=True, force_erker=True, modern_override=False, wall_override="stone_wall_de", roof_override="hip", roof_mat_override="roof_slate_de", trim_mat="SandstoneTrimDE")
            elif bid == "way/51783112":
                opts = dict(hero_style=True, force_erker=True, force_corner_shop=True, modern_override=False, shop_text="CAFE FUCHS", sign_bg=(56, 30, 22), sign_fg=(246, 228, 196), wall_override="plaster_warm_de")
            elif bid == "way/39521353":
                opts = dict(hero_style=True, force_erker=True, modern_override=False, wall_override="plaster_cream_de")
            else:
                sm = shop_map.get(bid)
                if north_block:
                    corridor_hero = abs(z - _zc(x)) < 30.0
                    ge_near = (5285.0 <= x <= 5415.0 and -7035.0 <= z <= -6975.0)
                    park_near = (key == "querallee_hero" and _z_park(x) - 34.0 <= z <= _z_park(x) + 4.0)
                    hero_this = corridor_hero or ge_near or park_near or (key in ("nw_goethe_west", "ne_east_penny") and i % 6 == 0)
                    in_corridor = corridor_hero or park_near
                else:
                    park_near = (4950.0 <= x <= 5480.0 and abs(z - _z_park(x)) < 28.0)
                    koel_near = abs(z - _z_koel(x)) < 28.0
                    corridor_hero = park_near or koel_near or z > -7190.0
                    hero_this = corridor_hero
                    in_corridor = corridor_hero
                if sm:
                    opts = dict(hero_style=hero_this, corridor=in_corridor,
                                force_corner_shop=(hero_this and i % 3 == 0 and key != "goethestern_hero"),
                                shop_text=sm[0], sign_bg=sm[1], sign_fg=sm[2])
                else:
                    opts = dict(hero_style=hero_this, corridor=in_corridor,
                                force_corner_shop=(hero_this and btype_shop(b) and i % 4 == 0 and key != "goethestern_hero"))
            _make_building(sc, b, bbox, i, rects, **opts)

        # Hero buildings placed explicitly by centroid group
        if key == "nw_goethe_west":
            for hid in ("Building_DEHE06180000tliX",):
                if hid in hb_by_id:
                    _add_church_hero(sc, hb_by_id[hid], bbox, rects)
        elif key == "querallee_hero":
            if "Building_DEHE06180000xoij" in hb_by_id:
                _add_parkstrasse43_hero(sc, hb_by_id["Building_DEHE06180000xoij"], bbox, rects)
        elif key == "goethestern_hero":
            if "Building_DEHE06180000xocD" in hb_by_id:
                _add_cafe_pavilion(sc, hb_by_id["Building_DEHE06180000xocD"], bbox, rects)
        elif key == "ne_east_penny":
            if "way/121562190" in hb_by_id:
                _add_penny_block(sc, hb_by_id["way/121562190"], bbox, rects)
        elif key == "se_gewerkschaft":
            if "relation/2890556" in hb_by_id:
                _add_gewerkschaftshaus(sc, hb_by_id["relation/2890556"], bbox, rects)
                _add_gewerkschaft_forecourt(sc, rects, placed_trees)

        # Tram rails + catenary along F-E corridor inside this block
        n_rails = _add_tram_rails(sc, block_rect, active_rails)
        n_masts = _add_catenary_for_block(sc, block_rect, rects)
        print(f"  [KS-015] {key}: rail_segs={n_rails} catenary_masts={n_masts}")

        # Crosswalks (RM decals) + cycle red bands
        for p0, p1, w, st in block_crossings.get(key, []):
            _add_rm_crosswalk(sc, p0, p1, width=w, stripes=st)
        for p0, p1, w in block_cycle_bands.get(key, []):
            _add_rm_cycle_band(sc, p0, p1, width=w)

        # Smooth granite curbs + sidewalk strips along F-E (N-S)
        for xa, xb, side in block_sidewalks.get(key, []):
            _try_sidewalk(sc, xa, xb, side)
        # Parkstraße / Kölnische Straße horizontal sidewalks
        for xa, xb, zg, zsl, xr, side in block_hsidewalks.get(key, []):
            _try_horiz_sidewalk(sc, xa, xb, zg, side, 1.85, z_slope=zsl, x_ref=xr)

        # Hedges at courtyard / sidewalk pockets
        for ax, az, sd in block_hedges.get(key, []):
            _add_hedge_near(sc, ax, az, rects, sd)

        # Hero star / cafe terrace (Goethestern block)
        if key == "goethestern_hero":
            _add_goethestern_hero(sc, rects, placed_trees)
            n_tab = _add_cafe_terrace(sc, rects)
            print(f"  [KS-015] goethestern_hero: cafe tables={n_tab}")

        # Parkstrasse streetscape (cars, trees, lamps, benches, signs)
        _add_parkstrasse_streetscape(sc, key, rects, placed_trees)
        # Cycle 4: Stolperstein memorial row in the Annastrasse 11 sidewalk (commons_01..07 reference subject)
        if key == "s_east":
            _add_stolpersteine(sc, 5316.1, -7190.15, count=5, step=0.64)

        # NVV stops / raised tram platforms + StVO furniture
        _add_special_stop_furniture(sc, key, rects)

        # Trees, lamps, benches, planters
        gcfg = block_green[key]
        _scatter_green(sc, block_rect, rects, placed_trees, rng, **gcfg)
        print(f"  [KS-015] {key}: cumulative native trees={len(placed_trees)}")

        _finalize_clean_physics(sc)
        glb = _glb_path(eid)
        print(f"[KS-015] Exporting {glb} ...")
        ok, rep = sc.build_and_verify(glb, max_mib=3.45, raise_on_fail=False)
        _patch_tree_report(rep)
        print(f"[KS-015] {eid}: ok={ok} size={rep.get('size_mib')} MiB tris={rep.get('tris') or rep.get('triangles')} road_hits={rep.get('road_hits')} trees={len(rep.get('tree_instances', []))} masks={len(rep.get('masks', []))}")
        if not ok:
            print(f"[KS-015] WARNING {eid} issues: {rep.get('errors') or rep.get('issues')}")
        built_specs.append({
            "scene": sc,
            "id": eid,
            "name": ename,
            "glb": glb,
            "report": rep,
            "extra_masks": extra_masks,
        })

    print("[KS-015] Registering all 8 sub-block scenes + native trees atomically...")
    res = kbk.register_sector_scenes(
        SECTOR_ID,
        built_specs,
        supersedes=gt["sector"]["existing_landmark_ids"],
    )
    try:
        summary = {k: v for k, v in res.items() if k in ("registered", "count", "total_entries", "superseded", "registered_ids")}
    except Exception:
        summary = res
    print("[KS-015] Registration result:", summary)


def btype_shop(b: dict) -> bool:
    bt = (b.get("building_type") or "").lower()
    return bt in ("commercial", "retail", "mixed", "supermarket", "apartments", "yes")


if __name__ == "__main__":
    build_all()
