#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-014 - Bebelplatz / Vorderer Westen (Tier 1 Hero) Cycle 2 Builder.

Builds 6 disjoint sub-block GLBs (<= 3.45 MiB each) elevating Cycle 1:
  1. ks014_bebelplatz_hero       - Bebelplatz square/kiosk/cafe terrace/shelters,
                                   catenary masts + continuous contact wires, curb/sidewalk ribbons,
                                   Gruenderzeit blocks with 3D Erker, sandstone bands, dormers,
                                   shopfronts + awnings + recessed portals + crisp signs.
  2. ks014_friedenskirche_hero   - Upgraded Friedenskirche: red-sandstone corner quoins, carved
                                   arched belfry openings with louvers, circular dark/gold clocks
                                   with hands, curved Baroque copper onion cupolas, nave roof
                                   standing seams + ridge cresting + gold ridge crosses.
  3. ks014_north_corridor        - North Friedrich-Ebert perimeter blocks, tram corridor
                                   masts/wires/ribbons, NVV stops, named shops, hero ornament.
  4. ks014_elfbuchen_west        - SW Elfbuchenstrasse Gruenderzeit/Jugendstil quarter with
                                   ribbons, organic hedges, ornate hero facades.
  5. ks014_elfbuchen_east        - East Elfbuchenstrasse quarter with ribbons/hedges/ornaments,
                                   lite window spacing on non-hero blocks for GLB budget.
  6. ks014_east_beckett          - East quarter + Samuel-Beckett-Anlage meandering footpaths,
                                   lamps, benches, hedges, Rossmann hero shopfront + ornate facades.
Native trees: 43 Cycle 1 entries preserved verbatim + 89 new spaced trees registered natively.
"""
from __future__ import annotations

import json
import math
import os
import random
import sys
from collections import defaultdict

TOOLS_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools"
for _p in (
    TOOLS_DIR,
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from mapkit import MapScene, furniture_de
from mapkit.architecture import _face_pt, _face_frame, _emit_face_box
from mapkit.terrain_math import footprint_min_ground_y
import kassel_sector_helpers as ksh
import kassel_builder_kit as kbk

SECTOR_ID = "KS-014"
SDIR = ksh.sector_dir(SECTOR_ID)
ASSETS_DIR = ksh.ASSETS_DIR
BUILD_DIR = os.path.join(SDIR, "build")

AWNING_BY_SHOP = {
    "Buchhandlung am Bebelplatz": "AwningBlueDE",
    "Brotgarten": "AwningCreamDE",
    "Baecker Becker": "AwningRedDE",
    "Rossmann": "AwningRedDE",
    "Presse Heinz": "AwningRedDE",
    "Getraenke Weber": "AwningGreenDE",
}


def _glb_path(eid: str) -> str:
    return os.path.join(ASSETS_DIR, "landmarks", f"{eid}.glb")


def _load_c2_assets() -> dict:
    with open(os.path.join(BUILD_DIR, "c2_assets.json"), "r", encoding="utf-8") as f:
        return json.load(f)


def _load_c2_wires() -> dict:
    with open(os.path.join(BUILD_DIR, "c2_wire_spans.json"), "r", encoding="utf-8") as f:
        return json.load(f)


def _load_c4_wings() -> dict:
    p = os.path.join(BUILD_DIR, "c4_wings.json")
    if not os.path.exists(p):
        return {}
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)


def _load_c4_turrets() -> list:
    p = os.path.join(BUILD_DIR, "c4_turrets.json")
    if not os.path.exists(p):
        return []
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)


def _load_build_json(name: str, default):
    p = os.path.join(BUILD_DIR, name)
    if not os.path.exists(p):
        return default
    try:
        with open(p, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


# Cycle 5 globals (populated in build_all)
_C5_WINGS: dict = {}
_C5_SKIP_DUPS: set = set()
_C5_STAIRS: dict = {}
_C5_NONHERO_BAYS: dict = {}
_C5_NEW_TREES: list = []
_C5_ARCH_SPEC: dict[str, dict] = {
    "way/42302824": {"n": (0.01, 1.0), "arch_w": 3.1, "spring_h": 2.65},
    "way/50301693": {"n": (0.01, 1.0), "arch_w": 3.0, "spring_h": 2.60},
    "way/38047669": {"n": (-1.0, 0.01), "arch_w": 2.9, "spring_h": 2.55},
    "way/37827088": {"n": (-1.0, 0.01), "arch_w": 2.7, "spring_h": 2.45},
    "way/304365269": {"n": (0.99, 0.14), "arch_w": 3.1, "spring_h": 2.65},
    "way/36257888": {"n": (0.99, 0.14), "arch_w": 3.0, "spring_h": 2.60},
}
# Cycle 5: high-visibility Bebelplatz-facing Gruenderzeit facades target normals
_C5_PLAZA_FACES: dict[str, tuple[float, float]] = {
    "relation/285431": (0.0, 1.0),
    "way/38627255": (-0.755, 0.656),
    "way/38047668": (-0.94, 0.34),
    "relation/285426": (-0.743, 0.669),
    "way/38047669": (-1.0, 0.01),
    "way/38539293": (-1.0, 0.01),
    # Cycle 5b: north-side Torbogen blocks directly visible across Bebelplatz in market hero view
    "way/42302824": (0.01, 1.0),
    "way/50301693": (0.01, 1.0),
}
# Cycle 6 globals (populated in build_all)
_C6_WINGS: dict = {}
_C6_STAIRS: dict = {}
_C5_NO_BAY_IDS: set[str] = {
    "way/42302824", "way/50301693", "way/38047669", "way/37827088",
    "way/304365269", "way/36257888", "relation/285431", "way/37827086",
    "Building_DEHE06180000tlmN", "Building_DEHE06180001a27A", "way/39352650",
    "way/45727561", "way/1361492220", "way/35829713",
    # Cycle 5b budget: drop 3 far off-plaza A_bebel bay buildings to fund plaza-facing facade enrichment
    "relation/18741194", "way/183970482", "way/67740645",
}


def _register_custom_mats(sc: MapScene) -> None:
    mb = sc.mat_bank
    mb.register_solid_mat("VerdigrisCopperDE", (0.16, 0.40, 0.33), roughness=0.52, metallic=0.18, spec=0.32)
    mb.register_solid_mat("SandstoneTrimDE", (0.58, 0.47, 0.33), roughness=0.82, metallic=0.0, spec=0.20)
    mb.register_solid_mat("RedSandstoneQuoinDE", (0.62, 0.28, 0.19), roughness=0.82, metallic=0.0, spec=0.22)
    mb.register_solid_mat("TimberDarkDE", (0.14, 0.085, 0.045), roughness=0.78, metallic=0.0, spec=0.22)
    mb.register_solid_mat("ClockFaceDE", (0.82, 0.76, 0.54), roughness=0.45, metallic=0.1, spec=0.35)
    mb.register_solid_mat("ClockFaceDarkDE", (0.025, 0.042, 0.048), roughness=0.42, metallic=0.08, spec=0.32)
    # Cycle 3: brighter, less-metallic gold so clock rims/hands & finials read clearly in overcast/shade
    mb.register_solid_mat("GoldFinialWireDE", (0.96, 0.78, 0.18), roughness=0.30, metallic=0.26, spec=0.58)
    mb.register_solid_mat("GoldClockDE", (0.99, 0.84, 0.17), roughness=0.32, metallic=0.20, spec=0.60)
    # Cycle 3: zero-texture solid roof variety & balcony flower-box accents
    mb.register_solid_mat("RoofTerracottaDE", (0.46, 0.18, 0.10), roughness=0.78, metallic=0.0, spec=0.20)
    mb.register_solid_mat("RoofAnthraciteDE", (0.055, 0.062, 0.074), roughness=0.58, metallic=0.06, spec=0.30)
    mb.register_solid_mat("RoofBrownDE", (0.23, 0.145, 0.105), roughness=0.80, metallic=0.0, spec=0.18)
    mb.register_solid_mat("FlowerRedDE", (0.62, 0.10, 0.12), roughness=0.80, metallic=0.0, spec=0.15)
    mb.register_solid_mat("FlowerGreenDE", (0.08, 0.30, 0.10), roughness=0.82, metallic=0.0, spec=0.14)
    mb.register_solid_mat("KioskGreenDE", (0.07, 0.24, 0.15), roughness=0.60, metallic=0.15, spec=0.28)
    mb.register_solid_mat("CanvasCreamDE", (0.76, 0.70, 0.56), roughness=0.88, metallic=0.0, spec=0.15)
    mb.register_solid_mat("WireDarkDE", (0.08, 0.08, 0.09), roughness=0.55, metallic=0.6, spec=0.30)
    mb.register_solid_mat("AwningRedDE", (0.55, 0.10, 0.10), roughness=0.82, metallic=0.0, spec=0.16)
    mb.register_solid_mat("AwningGreenDE", (0.08, 0.28, 0.14), roughness=0.82, metallic=0.0, spec=0.16)
    mb.register_solid_mat("AwningBlueDE", (0.08, 0.18, 0.38), roughness=0.82, metallic=0.0, spec=0.16)
    mb.register_solid_mat("AwningCreamDE", (0.72, 0.64, 0.46), roughness=0.84, metallic=0.0, spec=0.15)
    mb.register_solid_mat("CopperRibDE", (0.10, 0.31, 0.26), roughness=0.46, metallic=0.25, spec=0.34)
    mb.register_solid_mat("BelfryDarkDE", (0.018, 0.022, 0.022), roughness=0.85, metallic=0.0, spec=0.08)
    # Cycle 4: RM_* dropped-curb apron & tactile paving overlay materials (exempt from road_hits; must sit +0.005..+0.040m above asphalt)
    mb.register_solid_mat("RM_AbsenkungDE", (0.43, 0.42, 0.40), roughness=0.86, metallic=0.0, spec=0.15)
    mb.register_solid_mat("RM_TactilePadDE", (0.78, 0.58, 0.10), roughness=0.78, metallic=0.0, spec=0.20)
    # Cycle 5: warm festoon light bulbs & cafe terrace stone accents
    mb.register_solid_mat("FestoonBulbDE", (0.98, 0.84, 0.46), roughness=0.42, metallic=0.0, spec=0.35)
    mb.register_solid_mat("TerraceStoneDE", (0.52, 0.47, 0.39), roughness=0.88, metallic=0.0, spec=0.14)


def _clear_of_asphalt(sc: MapScene, wx: float, wz: float, pad: float = 0.6) -> bool:
    if sc.is_asphalt(wx, wz):
        return False
    if pad > 0.0:
        for ang in (0.0, 1.5708, 3.1416, 4.7124):
            if sc.is_asphalt(wx + pad * math.cos(ang), wz + pad * math.sin(ang)):
                return False
            if sc.is_asphalt(wx + pad * 0.7071 * math.cos(ang + 0.7854), wz + pad * 0.7071 * math.sin(ang + 0.7854)):
                return False
    return True


def _safe_spot(sc: MapScene, wx: float, wz: float, pad: float = 0.7) -> tuple[float, float] | None:
    if _clear_of_asphalt(sc, wx, wz, pad):
        return wx, wz
    for r in (1.0, 2.0, 3.2, 4.5, 6.0, 8.0):
        for k in range(12):
            ang = 2.0 * math.pi * k / 12.0
            tx = wx + r * math.cos(ang)
            tz = wz + r * math.sin(ang)
            if _clear_of_asphalt(sc, tx, tz, pad):
                return tx, tz
    return None


def _corners_clear_of_asphalt(sc: MapScene, corners: list[tuple[float, float]], pad: float = 0.55) -> bool:
    cx = sum(p[0] for p in corners) / 4.0
    cz = sum(p[1] for p in corners) / 4.0
    L0 = math.hypot(corners[1][0] - corners[0][0], corners[1][1] - corners[0][1])
    L1 = math.hypot(corners[2][0] - corners[1][0], corners[2][1] - corners[1][1])
    nu = max(5, int(L0 / 1.5))
    nv = max(5, int(L1 / 1.5))
    for ov in (-0.04, 1.0, 1.04):
        fv = ov
        for iu in range(nu + 1):
            fu = iu / float(nu)
            p0x = corners[0][0] * (1 - fu) + corners[1][0] * fu
            p0z = corners[0][1] * (1 - fu) + corners[1][1] * fu
            p1x = corners[3][0] * (1 - fu) + corners[2][0] * fu
            p1z = corners[3][1] * (1 - fu) + corners[2][1] * fu
            px = p0x * (1 - fv) + p1x * fv
            pz = p0z * (1 - fv) + p1z * fv
            if not _clear_of_asphalt(sc, px, pz, 0.0):
                return False
    for ou in (-0.035, 1.035):
        fu = ou
        for iv in range(nv + 1):
            fv = iv / float(nv)
            p0x = corners[0][0] * (1 - fu) + corners[1][0] * fu
            p0z = corners[0][1] * (1 - fu) + corners[1][1] * fu
            p1x = corners[3][0] * (1 - fu) + corners[2][0] * fu
            p1z = corners[3][1] * (1 - fu) + corners[2][1] * fu
            px = p0x * (1 - fv) + p1x * fv
            pz = p0z * (1 - fv) + p1z * fv
            if not _clear_of_asphalt(sc, px, pz, 0.0):
                return False
    for iu in range(1, max(2, nu // 2)):
        fu = iu / float(max(2, nu // 2))
        for iv in range(1, max(2, nv // 2)):
            fv = iv / float(max(2, nv // 2))
            p0x = corners[0][0] * (1 - fu) + corners[1][0] * fu
            p0z = corners[0][1] * (1 - fu) + corners[1][1] * fu
            p1x = corners[3][0] * (1 - fu) + corners[2][0] * fu
            p1z = corners[3][1] * (1 - fu) + corners[2][1] * fu
            px = p0x * (1 - fv) + p1x * fv
            pz = p0z * (1 - fv) + p1z * fv
            if not _clear_of_asphalt(sc, px, pz, 0.0):
                return False
    return True


def _shrink_corners_clear(sc: MapScene, corners_raw: list[tuple[float, float]], bbox: list[float], pad: float = 0.55) -> list[tuple[float, float]] | None:
    cx = sum(p[0] for p in corners_raw) / 4.0
    cz = sum(p[1] for p in corners_raw) / 4.0
    for scale in (1.0, 0.95, 0.90, 0.85, 0.80, 0.75, 0.70, 0.65, 0.60, 0.55, 0.50, 0.45, 0.40):
        cand = [
            (
                max(bbox[0] + 0.4, min(bbox[1] - 0.4, cx + (p[0] - cx) * scale)),
                max(bbox[2] + 0.4, min(bbox[3] - 0.4, cz + (p[1] - cz) * scale)),
            )
            for p in corners_raw
        ]
        if kbk._poly_area_xz(cand) < 10.0:
            return None
        if _corners_clear_of_asphalt(sc, cand, pad):
            return cand
    return None


def _add_custom_stvo_sign(sc: MapScene, wx: float, wz: float, yaw_rad: float = 0.0, code: str = "Z205", height: float = 2.25) -> None:
    gy = sc.ground_y(wx, wz)
    lx, ly, lz = sc.to_local(wx, gy, wz)
    sc.mesh.add_cylinder_world(lx, ly, lz - 0.80, lz + height, 0.034, "GalvSteelDE", segs=8, cap_top=True)
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    rx, rz = s, c
    pw, ph = 0.68, 0.68
    cy_p = gy + height - 0.38
    pcx = wx + c * 0.04
    pcz = wz - s * 0.04
    f0 = (pcx - rx * pw * 0.5, cy_p - ph * 0.5, pcz - rz * pw * 0.5)
    f1 = (pcx + rx * pw * 0.5, cy_p - ph * 0.5, pcz + rz * pw * 0.5)
    f2 = (pcx + rx * pw * 0.5, cy_p + ph * 0.5, pcz + rz * pw * 0.5)
    f3 = (pcx - rx * pw * 0.5, cy_p + ph * 0.5, pcz - rz * pw * 0.5)
    sc.mesh.add_quad_auto_uv(sc.to_local(*f3), sc.to_local(*f2), sc.to_local(*f1), sc.to_local(*f0), "WhiteFrameDE")
    bcx = pcx - c * 0.03
    bcz = pcz + s * 0.03
    b0 = (bcx - rx * pw * 0.5, cy_p - ph * 0.5, bcz - rz * pw * 0.5)
    b1 = (bcx + rx * pw * 0.5, cy_p - ph * 0.5, bcz + rz * pw * 0.5)
    b2 = (bcx + rx * pw * 0.5, cy_p + ph * 0.5, bcz + rz * pw * 0.5)
    b3 = (bcx - rx * pw * 0.5, cy_p + ph * 0.5, bcz - rz * pw * 0.5)
    sc.mesh.add_quad_auto_uv(sc.to_local(*b0), sc.to_local(*b1), sc.to_local(*b2), sc.to_local(*b3), "DarkMetalFrameDE")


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
    onx_w, onz_w = fr["nx"], fr["nz"]
    onx_l, onz_l = onx_w, -onz_w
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


def _add_box_world_m(sc: MapScene, wx0: float, wx1: float, wy0: float, wy1: float, wz0: float, wz1: float, mat: str, uv_scale: float | None = None) -> None:
    lx0, ly0, lz0 = sc.to_local(wx0, wy0, wz0)
    lx1, ly1, lz1 = sc.to_local(wx1, wy1, wz1)
    pmin = (min(lx0, lx1), min(ly0, ly1), min(lz0, lz1))
    pmax = (max(lx0, lx1), max(ly0, ly1), max(lz0, lz1))
    sc.mesh.add_box_world(pmin, pmax, mat, uv_scale=uv_scale)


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
    sc.mesh.add_tri_world(b0, b1, apex, mat)
    sc.mesh.add_tri_world(b1, b2, apex, mat)
    sc.mesh.add_tri_world(b2, b3, apex, mat)
    sc.mesh.add_tri_world(b3, b0, apex, mat)


# ==============================================================================
# Cycle 2 geometry helpers (world-coordinate emitters, emitters on face frames)
# ==============================================================================

def _emit_world_quad(sc: MapScene, p0, p1, p2, p3, mat: str, uv_scale: float = 0.5, force_up: bool = False, desired_n=None, smooth: bool = False, uv_rect=None) -> None:
    pts = [sc.to_local(*p) for p in (p0, p1, p2, p3)]
    e1 = (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1], pts[1][2] - pts[0][2])
    e2 = (pts[2][0] - pts[0][0], pts[2][1] - pts[0][1], pts[2][2] - pts[0][2])
    n = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    flip = False
    if force_up:
        flip = n[2] < 0.0
    elif desired_n is not None:
        dn = (desired_n[0], -desired_n[2], desired_n[1])
        flip = (n[0] * dn[0] + n[1] * dn[1] + n[2] * dn[2]) < 0.0
    if flip:
        pts = [pts[0], pts[3], pts[2], pts[1]]
    if uv_rect is not None:
        u0u, v0v, u1u, v1v = uv_rect
        uvs = [(u0u, v0v), (u1u, v0v), (u1u, v1v), (u0u, v1v)]
        if flip:
            uvs = [(u0u, v0v), (u0u, v1v), (u1u, v1v), (u1u, v0v)]
    else:
        el1 = math.sqrt((pts[1][0] - pts[0][0]) ** 2 + (pts[1][1] - pts[0][1]) ** 2 + (pts[1][2] - pts[0][2]) ** 2) * uv_scale
        el2 = math.sqrt((pts[3][0] - pts[0][0]) ** 2 + (pts[3][1] - pts[0][1]) ** 2 + (pts[3][2] - pts[0][2]) ** 2) * uv_scale
        uvs = [(0.0, 0.0), (el1, 0.0), (el1, el2), (0.0, el2)]
    idxs = [sc.mesh.add_vert(*p) for p in pts]
    sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=smooth)


def _emit_world_tri(sc: MapScene, p0, p1, p2, mat: str, uv_scale: float = 0.5, desired_n=None, smooth: bool = False) -> None:
    pts = [sc.to_local(*p) for p in (p0, p1, p2)]
    if desired_n is not None:
        e1 = (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1], pts[1][2] - pts[0][2])
        e2 = (pts[2][0] - pts[0][0], pts[2][1] - pts[0][1], pts[2][2] - pts[0][2])
        n = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
        dn = (desired_n[0], -desired_n[2], desired_n[1])
        if (n[0] * dn[0] + n[1] * dn[1] + n[2] * dn[2]) < 0.0:
            pts = [pts[0], pts[2], pts[1]]
    el1 = math.sqrt((pts[1][0] - pts[0][0]) ** 2 + (pts[1][1] - pts[0][1]) ** 2 + (pts[1][2] - pts[0][2]) ** 2) * uv_scale
    el2 = math.sqrt((pts[2][0] - pts[0][0]) ** 2 + (pts[2][1] - pts[0][1]) ** 2 + (pts[2][2] - pts[0][2]) ** 2) * uv_scale
    uvs = [(0.0, 0.0), (el1, 0.0), (el2 * 0.5, el2)]
    idxs = [sc.mesh.add_vert(*p) for p in pts]
    sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=smooth)


def _emit_face_tri(sc: MapScene, fr: dict, p0, p1, p2, mat: str, uv_scale: float = 0.5) -> None:
    w0 = _face_pt(fr, p0[0], p0[1], p0[2])
    w1 = _face_pt(fr, p1[0], p1[1], p1[2])
    w2 = _face_pt(fr, p2[0], p2[1], p2[2])
    _emit_world_tri(sc, w0, w1, w2, mat, uv_scale=uv_scale, desired_n=(fr["nx"], 0.0, fr["nz"]))


def _emit_face_quad_out(sc: MapScene, fr: dict, pts_uyd, mat: str, uv_scale: float = 0.5) -> None:
    w = [_face_pt(fr, p[0], p[1], p[2]) for p in pts_uyd]
    _emit_world_quad(sc, w[0], w[1], w[2], w[3], mat, uv_scale=uv_scale, desired_n=(fr["nx"], 0.0, fr["nz"]))


def _emit_face_disc(sc: MapScene, fr: dict, uc: float, yc: float, radius: float, depth: float, mat: str, segs: int = 16) -> None:
    c = (uc, yc, depth)
    for k in range(segs):
        a0 = 2.0 * math.pi * k / segs
        a1 = 2.0 * math.pi * (k + 1) / segs
        p0 = (uc + math.cos(a0) * radius, yc + math.sin(a0) * radius, depth)
        p1 = (uc + math.cos(a1) * radius, yc + math.sin(a1) * radius, depth)
        _emit_face_tri(sc, fr, c, p0, p1, mat)


def _add_roof_rib(sc: MapScene, A, B, n_hat, mat: str = "CopperRibDE", hw: float = 0.045, lift: float = 0.055) -> None:
    S = (B[0] - A[0], B[1] - A[1], B[2] - A[2])
    sl = math.sqrt(S[0] ** 2 + S[1] ** 2 + S[2] ** 2)
    if sl < 0.2:
        return
    # width vector perpendicular to seam on the roof plane
    wx = S[1] * n_hat[2] - S[2] * n_hat[1]
    wy = S[2] * n_hat[0] - S[0] * n_hat[2]
    wz = S[0] * n_hat[1] - S[1] * n_hat[0]
    wl = math.sqrt(wx * wx + wy * wy + wz * wz)
    if wl < 1e-4:
        wx, wy, wz = 0.0, 0.0, 1.0
        wl = 1.0
    w = (wx / wl, wy / wl, wz / wl)
    # top corners lifted along normal
    a_ml = (A[0] - w[0] * hw + n_hat[0] * lift, A[1] - w[1] * hw + n_hat[1] * lift, A[2] - w[2] * hw + n_hat[2] * lift)
    a_mr = (A[0] + w[0] * hw + n_hat[0] * lift, A[1] + w[1] * hw + n_hat[1] * lift, A[2] + w[2] * hw + n_hat[2] * lift)
    b_ml = (B[0] - w[0] * hw + n_hat[0] * lift, B[1] - w[1] * hw + n_hat[1] * lift, B[2] - w[2] * hw + n_hat[2] * lift)
    b_mr = (B[0] + w[0] * hw + n_hat[0] * lift, B[1] + w[1] * hw + n_hat[1] * lift, B[2] + w[2] * hw + n_hat[2] * lift)
    _emit_world_quad(sc, a_ml, b_ml, b_mr, a_mr, mat, uv_scale=0.5, desired_n=n_hat)
    # low side walls down to roof surface
    a_bl = (A[0] - w[0] * hw + n_hat[0] * 0.008, A[1] - w[1] * hw + n_hat[1] * 0.008, A[2] - w[2] * hw + n_hat[2] * 0.008)
    b_bl = (B[0] - w[0] * hw + n_hat[0] * 0.008, B[1] - w[1] * hw + n_hat[1] * 0.008, B[2] - w[2] * hw + n_hat[2] * 0.008)
    a_br = (A[0] + w[0] * hw + n_hat[0] * 0.008, A[1] + w[1] * hw + n_hat[1] * 0.008, A[2] + w[2] * hw + n_hat[2] * 0.008)
    b_br = (B[0] + w[0] * hw + n_hat[0] * 0.008, B[1] + w[1] * hw + n_hat[1] * 0.008, B[2] + w[2] * hw + n_hat[2] * 0.008)
    _emit_world_quad(sc, a_bl, b_bl, b_ml, a_ml, mat, uv_scale=0.5, desired_n=(-w[0], -w[1], -w[2]))
    _emit_world_quad(sc, a_br, b_br, b_mr, a_mr, mat, uv_scale=0.5, desired_n=(w[0], w[1], w[2]))


def _add_catenary_mast(sc: MapScene, mx: float, mz: float, arm_len: float = 7.0, pole_h: float = 7.6) -> None:
    gy = sc.ground_y(mx, mz)
    lx, ly, lz = sc.to_local(mx, gy, mz)
    sc.mesh.add_cylinder_world(lx, ly, lz - 1.8, lz + 0.35, 0.22, "concrete_conc", segs=8, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, lz - 0.50, lz + pole_h, 0.11, "DarkMetalFrameDE", segs=10, cap_top=True)
    # Arms reach toward -Z (rail/track side) covering both contact wires
    _add_box_local_rot(sc, mx, gy + 6.15, mz - arm_len * 0.5 + 0.15, 0.075, 0.075, arm_len, 0.0, "DarkMetalFrameDE")
    _add_box_local_rot(sc, mx, gy + 5.85, mz - (arm_len * 0.80) * 0.5 + 0.05, 0.055, 0.055, arm_len * 0.80, 0.0, "DarkMetalFrameDE")


def _add_wire_polyline(sc: MapScene, pts_world, mat: str = "WireDarkDE", rad: float = 0.026, hw: float = 0.022) -> None:
    n = len(pts_world)
    for i in range(n - 1):
        A = tuple(float(v) for v in pts_world[i])
        B = tuple(float(v) for v in pts_world[i + 1])
        sx, sy, sz = B[0] - A[0], B[1] - A[1], B[2] - A[2]
        Lh = math.hypot(sx, sz)
        if math.hypot(Lh, sy) < 0.05:
            continue
        if Lh < 1e-4:
            px, pz = 1.0, 0.0
        else:
            px, pz = -sz / Lh, sx / Lh
        a_up = (A[0], A[1] + rad, A[2]); b_up = (B[0], B[1] + rad, B[2])
        a_dn = (A[0], A[1] - rad, A[2]); b_dn = (B[0], B[1] - rad, B[2])
        _emit_world_quad(sc, a_dn, b_dn, b_up, a_up, mat, uv_scale=1.0, desired_n=(px, 0.0, pz))
        _emit_world_quad(sc, a_dn, b_dn, b_up, a_up, mat, uv_scale=1.0, desired_n=(-px, 0.0, -pz))
        a_l = (A[0] - px * hw, A[1], A[2] - pz * hw); a_r = (A[0] + px * hw, A[1], A[2] + pz * hw)
        b_l = (B[0] - px * hw, B[1], B[2] - pz * hw); b_r = (B[0] + px * hw, B[1], B[2] + pz * hw)
        _emit_world_quad(sc, a_l, b_l, b_r, a_r, mat, uv_scale=1.0, desired_n=(0.0, 1.0, 0.0))


def _add_baroque_onion_spire(sc: MapScene, cx: float, cy_base: float, cz: float) -> float:
    """Curved Baroque copper onion cupola + lantern drum + ogee spire lathe (smooth shaded)."""
    mat = "VerdigrisCopperDE"
    segs = 16
    profile = [
        (-2.50, 1.95), (0.00, 1.95), (1.60, 2.00), (2.25, 2.05),
        (2.55, 2.38), (2.82, 2.38),
        (3.05, 1.60), (3.38, 2.08), (3.88, 2.52), (4.55, 2.76),
        (5.28, 2.68), (6.00, 2.28), (6.68, 1.68), (7.25, 1.05),
        (7.64, 0.62), (7.82, 0.48),
        (8.35, 0.40), (9.40, 0.30), (10.60, 0.20), (11.70, 0.13),
        (12.60, 0.08), (13.10, 0.045),
    ]
    rings = []
    for h, r in profile:
        ring = []
        for k in range(segs):
            a = 2.0 * math.pi * k / segs
            wx = cx + math.cos(a) * r
            wy = cy_base + h
            wz = cz + math.sin(a) * r
            ring.append(sc.to_local(wx, wy, wz))
        rings.append(ring)
    for i in range(len(rings) - 1):
        ra = rings[i]
        rb = rings[i + 1]
        ha = profile[i][0]; hb = profile[i + 1][0]
        rad_a = profile[i][1]; rad_b = profile[i + 1][1]
        for k in range(segs):
            j = (k + 1) % segs
            A = ra[k]; B = ra[j]; C = rb[j]; D = rb[k]
            e1 = (B[0] - A[0], B[1] - A[1], B[2] - A[2])
            e2 = (C[0] - A[0], C[1] - A[1], C[2] - A[2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            am = 2.0 * math.pi * (k + 0.5) / segs
            # radial outward in local coords is (cos am, -sin am *? world z=sin -> local y=-sin)
            rlx, rly = math.cos(am), -math.sin(am)
            if nx * rlx + ny * rly < 0.0:
                pts = (A, D, C, B)
            else:
                pts = (A, B, C, D)
            idxs = [sc.mesh.add_vert(*p) for p in pts]
            rm_avg = 0.5 * (rad_a + rad_b)
            slen = math.hypot(hb - ha, rad_b - rad_a)
            u0 = 0.0
            u1 = (2.0 * math.pi * rm_avg) / max(0.5, slen + 0.05) * 0.4
            uvs = [(u0, 0.0), (u1, 0.0), (u1, slen * 0.4), (u0, slen * 0.4)]
            sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=True)
    # small dark belfry/lantern windows around the copper drum (4 cardinal directions)
    for k in range(4):
        a = math.pi * 0.5 * k + math.pi * 0.25
        tx = -math.sin(a); tz = math.cos(a)
        rx = math.cos(a); rz = math.sin(a)
        wc = (cx + rx * 2.04, cy_base + 1.15, cz + rz * 2.04)
        # curvature: inset corners slightly toward drum center
        hw_w = 0.30; hh = 0.52
        p0 = (wc[0] - tx * hw_w - rx * 0.03, wc[1] - hh, wc[2] - tz * hw_w - rz * 0.03)
        p1 = (wc[0] + tx * hw_w - rx * 0.03, wc[1] - hh, wc[2] + tz * hw_w - rz * 0.03)
        p2 = (wc[0] + tx * hw_w - rx * 0.03, wc[1] + hh, wc[2] + tz * hw_w - rz * 0.03)
        p3 = (wc[0] - tx * hw_w - rx * 0.03, wc[1] + hh, wc[2] - tz * hw_w - rz * 0.03)
        _emit_world_quad(sc, p0, p1, p2, p3, "BelfryDarkDE", uv_scale=0.5, desired_n=(rx, 0.0, rz))
    top_y = cy_base + 13.10
    return top_y


def _densify_poly(poly, step: float = 1.0) -> list[tuple[float, float]]:
    out = []
    for i in range(len(poly) - 1):
        a, b = poly[i], poly[i + 1]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(round(L / step)))
        for k in range(n):
            t = k / float(n)
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    out.append((float(poly[-1][0]), float(poly[-1][1])))
    res = [out[0]]
    for p in out[1:]:
        if math.hypot(p[0] - res[-1][0], p[1] - res[-1][1]) > 0.3:
            res.append(p)
    return res


def _smooth_ribbon_y(sc: MapScene, dense, sigma_m: float = 4.2, max_slope: float = 0.038, max_curv: float = 0.045,
                     y_start: float | None = None, y_end: float | None = None):
    n = len(dense)
    s = [0.0]
    for i in range(n - 1):
        s.append(s[-1] + math.hypot(dense[i + 1][0] - dense[i][0], dense[i + 1][1] - dense[i][1]))
    y0 = [float(sc.fsb.surface_y(float(x), float(z), mode="max_ground")) for x, z in dense]
    if n == 1:
        return y0
    diffs = sorted([s[i + 1] - s[i] for i in range(n - 1)])
    ds = float(diffs[len(diffs) // 2]) if diffs else 1.0
    sig = max(1.0, sigma_m / max(0.2, ds))
    m = int(max(1, round(3.0 * sig)))
    kw = [math.exp(-0.5 * (k / sig) ** 2) for k in range(-m, m + 1)]
    ksum = sum(kw) or 1.0
    kw = [v / ksum for v in kw]
    ys = []
    for i in range(n):
        acc = 0.0
        for kk, kwv in enumerate(kw):
            j = i + kk - m
            if j < 0:
                j = 0
            elif j >= n:
                j = n - 1
            acc += y0[j] * kwv
        ys.append(acc)
    for _ in range(60):
        for i in range(1, n):
            lim = max_slope * (s[i] - s[i - 1])
            d = ys[i] - ys[i - 1]
            if d > lim:
                ys[i] = ys[i - 1] + lim
            elif d < -lim:
                ys[i] = ys[i - 1] - lim
        for i in range(1, n - 1):
            d2 = ys[i + 1] - 2.0 * ys[i] + ys[i - 1]
            lim = max_curv * ds * ds
            if d2 > lim:
                ys[i] = (ys[i - 1] + ys[i + 1] - lim) / 2.0
            elif d2 < -lim:
                ys[i] = (ys[i - 1] + ys[i + 1] + lim) / 2.0
    # Cycle 3: pin exact cross-seam elevations so adjacent block ribbons join seamlessly
    if n >= 2 and (y_start is not None or y_end is not None):
        s_max = max(1e-3, s[-1])
        decay = max(4.0, sigma_m * 1.6)
        if y_start is not None:
            d0 = float(y_start) - ys[0]
            for i in range(n):
                ys[i] += d0 * math.exp(-s[i] / decay)
        if y_end is not None:
            d1 = float(y_end) - ys[-1]
            for i in range(n):
                ys[i] += d1 * math.exp(-(s_max - s[i]) / decay)
        # Enforce slope limit forward from pinned start, then backward from pinned end
        for i in range(1, n):
            lim = max_slope * (s[i] - s[i - 1])
            d = ys[i] - ys[i - 1]
            if d > lim:
                ys[i] = ys[i - 1] + lim
            elif d < -lim:
                ys[i] = ys[i - 1] - lim
        for i in range(n - 2, -1, -1):
            lim = max_slope * (s[i + 1] - s[i])
            d = ys[i] - ys[i + 1]
            if d > lim:
                ys[i] = ys[i + 1] + lim
            elif d < -lim:
                ys[i] = ys[i + 1] - lim
    return ys


def _eval_ribbon_y(sc: MapScene, dense, qx: float, qz: float) -> float:
    """Sample smoothed elevation at nearest vertex of a dense ribbon polyline."""
    ys = _smooth_ribbon_y(sc, dense, 4.2, 0.038, 0.045)
    best_i = min(range(len(dense)), key=lambda i: math.hypot(dense[i][0] - qx, dense[i][1] - qz))
    return ys[best_i]


def _add_ribbon(sc: MapScene, pts, width: float = 1.55, sigma_m: float = 4.2, max_slope: float = 0.038, max_curv: float = 0.045,
                feather_start: bool = True, feather_end: bool = True,
                y_start: float | None = None, y_end: float | None = None) -> int:
    dense = _densify_poly(pts, 1.0)
    if len(dense) < 2:
        return 0
    ys = _smooth_ribbon_y(sc, dense, sigma_m, max_slope, max_curv, y_start=y_start, y_end=y_end)
    n = len(dense)
    normals = []
    for i in range(n):
        i0 = max(0, i - 1)
        i1 = min(n - 1, i + 1)
        dx = dense[i1][0] - dense[i0][0]
        dz = dense[i1][1] - dense[i0][1]
        L = math.hypot(dx, dz) or 1.0
        normals.append((-dz / L, dx / L))
    # Cumulative arc length for clean tapered sidewalk feathering at free terminations
    cum = [0.0]
    for i in range(n - 1):
        cum.append(cum[-1] + math.hypot(dense[i + 1][0] - dense[i][0], dense[i + 1][1] - dense[i][1]))
    total_len = cum[-1]
    feather_len = min(1.9, total_len * 0.28)
    curb_h = 0.12
    paver_h = 0.032
    curb_w = 0.20
    uv_s = 1.0 / float(sc.mesh.uv_meters)
    segs = 0
    for i in range(n - 1):
        x0, z0 = dense[i]
        x1, z1 = dense[i + 1]
        nx0, nz0 = normals[i]
        nx1, nz1 = normals[i + 1]
        y0, y1 = ys[i], ys[i + 1]
        yt0, yt1 = y0 + curb_h, y1 + curb_h
        yb0, yb1 = y0 - 0.45, y1 - 0.45
        cb0 = (x0 + nx0 * curb_w, z0 + nz0 * curb_w)
        cb1 = (x1 + nx1 * curb_w, z1 + nz1 * curb_w)
        # Feather sidewalk width smoothly at free end zones (keeps granite curb elevation smooth for curb_wavy gate)
        w0, w1 = width, width
        if feather_start and cum[i] < feather_len:
            t = max(0.16, cum[i] / max(0.2, feather_len))
            w0 = width * (0.26 + 0.74 * t)
        if feather_end and (total_len - cum[i + 1]) < feather_len:
            t = max(0.16, (total_len - cum[i + 1]) / max(0.2, feather_len))
            w1 = width * (0.26 + 0.74 * t)
        # outer curb face
        _emit_world_quad(
            sc,
            (cb0[0], yb0, cb0[1]), (cb1[0], yb1, cb1[1]),
            (cb1[0], yt1, cb1[1]), (cb0[0], yt0, cb0[1]),
            "BordsteinGranitDE", uv_scale=uv_s, desired_n=((nx0 + nx1) * 0.5, 0.0, (nz0 + nz1) * 0.5),
        )
        # curb top
        _emit_world_quad(
            sc,
            (cb0[0], yt0, cb0[1]), (cb1[0], yt1, cb1[1]),
            (x1, yt1, z1), (x0, yt0, z0),
            "BordsteinGranitDE", uv_scale=uv_s, force_up=True,
        )
        p0 = (x0 - nx0 * w0, z0 - nz0 * w0)
        p1 = (x1 - nx1 * w1, z1 - nz1 * w1)
        py0, py1 = y0 + paver_h, y1 + paver_h
        # paved sidewalk deck
        _emit_world_quad(
            sc,
            (x0, yt0 - 0.02, z0), (x1, yt1 - 0.02, z1),
            (p1[0], py1, p1[1]), (p0[0], py0, p0[1]),
            "concrete_block_de", uv_scale=uv_s, force_up=True,
        )
        # outer buried skirt
        _emit_world_quad(
            sc,
            (p0[0], y0 - 0.80, p0[1]), (p1[0], y1 - 0.80, p1[1]),
            (p1[0], py1, p1[1]), (p0[0], py0, p0[1]),
            "plinth_dark_de", uv_scale=uv_s, desired_n=(-(nx0 + nx1) * 0.5, 0.0, -(nz0 + nz1) * 0.5),
        )
        segs += 1
    return segs


def _dedupe_pts(pts) -> list[tuple[float, float]]:
    out = []
    for p in pts:
        q = (float(p[0]), float(p[1]))
        if not out or math.hypot(q[0] - out[-1][0], q[1] - out[-1][1]) > 0.05:
            out.append(q)
    return out


def _get_sign_key(sc: MapScene, text: str, bg, fg, cache: dict, limit: int = 12):
    if not text:
        return None
    k = (text, tuple(bg), tuple(fg))
    if k in cache:
        return cache[k]
    if len(sc.mat_bank._proc_files) >= limit:
        return None
    try:
        key = sc.mat_bank.make_shop_sign_tex(text, bg_rgb=tuple(bg), fg_rgb=tuple(fg))
    except Exception:
        return None
    cache[k] = key
    return key


def _block_of_point(x: float, z: float) -> str:
    if x >= 4710.0:
        return "C_north" if z >= -7100.0 else "F_east"
    if z >= -7155.0:
        if x < 4490.0:
            return "A_bebel"
        if z >= -7135.0:
            return "B_frieden"
        return "E_elfE"
    return "D_elfW" if x < 4550.0 else "E_elfE"


# Cycle 3/4 globals populated in build_all for party-wall detection & deterministic roof mix
_ALL_BLD_RECTS: list[tuple[str, float, float, float, float, float]] = []
_SHOP_FACE_LOG: dict[str, dict] = {}
_C4_TURRET_ROWS: dict[tuple[str, int], list[list]] = {}
_C4_ARCH_IDS: set[str] = {"way/42302824", "way/50301693", "way/38047669", "way/37827088"}
_C4_TURRET_SEL: set[tuple[str, int, int]] = {
    ("way/38047668", 0, 0), ("way/38047668", 0, 3),
    ("way/37827090", 0, 1), ("way/37827090", 0, 3),
    ("way/67740643", 0, 1),
    ("way/50302508", 0, 0), ("way/50302508", 0, 3),
    ("way/38539298", 0, 0),
    ("way/37826319", 0, 1), ("way/37826319", 0, 0),
    ("way/289211349", 0, 0),
    ("way/37246436", 0, 0), ("way/37246436", 0, 1),
}


def _bhash(s: str) -> int:
    return sum((i + 1) * ord(c) for i, c in enumerate(str(s))) % 100


def _is_face_party_wall(bid: str, fr: dict) -> bool:
    """True if another building's oriented footprint covers most of this facade plane."""
    if not _ALL_BLD_RECTS:
        return False
    L = float(fr["L"])
    if L < 3.0:
        return False
    nx, nz = fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"][0], fr["p0"][1]
    ux, uz = fr["ux"], fr["uz"]
    hits = 0
    for frac in (0.22, 0.50, 0.78):
        sx = p0x + ux * (L * frac) + nx * 0.55
        sz = p0z + uz * (L * frac) + nz * 0.55
        for oid, ocx, ocz, ca, sa, hl, hw in _ALL_BLD_RECTS:
            if oid == bid:
                continue
            dx, dz = sx - ocx, sz - ocz
            lu = dx * ca + dz * sa
            lv = -dx * sa + dz * ca
            if abs(lu) < hl - 0.25 and abs(lv) < hw - 0.25:
                hits += 1
                break
    return hits >= 2


def _emit_dormer(sc: MapScene, fr: dict, uc: float, y_d0: float, y_d1: float, wall_mat: str, roof_mat: str, frame_mat: str, ux: float, uz: float) -> None:
    """Compact 3D steep mansard dormer with framed window and mini gable roof cap."""
    dw = 0.60
    _emit_face_box(sc, fr, uc - dw, uc + dw, y_d0, y_d1, -0.18, 1.02, wall_mat, uv_scale=0.5)
    yw0 = y_d0 + 0.48
    yw1 = y_d1 - 0.22
    if yw1 - yw0 > 0.3:
        _emit_quad(sc, fr, uc - 0.33, uc + 0.33, yw0, yw1, 1.035, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
        _emit_quad(sc, fr, uc - 0.035, uc + 0.035, yw0, yw1, 1.045, frame_mat)
        _emit_quad(sc, fr, uc - 0.40, uc + 0.40, yw0 - 0.07, yw0 + 0.01, 1.060, "SandstoneTrimDE")
    yr = y_d1 + 0.44
    d_fr, d_rd, d_bk = 1.12, 0.45, -0.18
    y_eave_d = y_d1 + 0.02
    hw_c = dw + 0.10
    f0 = _face_pt(fr, uc - hw_c, y_eave_d, d_fr)
    f1 = _face_pt(fr, uc + hw_c, y_eave_d, d_fr)
    r0 = _face_pt(fr, uc - hw_c, yr, d_rd)
    r1 = _face_pt(fr, uc + hw_c, yr, d_rd)
    b0 = _face_pt(fr, uc - hw_c, y_eave_d, d_bk)
    b1 = _face_pt(fr, uc + hw_c, y_eave_d, d_bk)
    _emit_world_quad(sc, f0, f1, r1, r0, roof_mat, uv_scale=0.5, desired_n=(fr["nx"] * 0.6, 1.0, fr["nz"] * 0.6))
    _emit_world_quad(sc, b0, b1, r1, r0, roof_mat, uv_scale=0.5, desired_n=(-fr["nx"] * 0.6, 1.0, -fr["nz"] * 0.6))
    for us, sgn in ((uc - hw_c, -1.0), (uc + hw_c, 1.0)):
        p_a = _face_pt(fr, us, y_eave_d, d_fr)
        p_b = _face_pt(fr, us, yr, d_rd)
        p_c = _face_pt(fr, us, y_eave_d, d_bk)
        _emit_world_tri(sc, p_a, p_b, p_c, wall_mat, uv_scale=0.5, desired_n=(ux * sgn, 0.0, uz * sgn))


# ==============================================================================
# Fast, high-craft Gruenderzeit building generator (Cycle 2 ornaments/shops)
# ==============================================================================

def _plinth_h_for(sc: MapScene, corners: list[tuple[float, float]], shop_target=None, base_plinth: float = 0.60) -> float:
    """Cycle 4: hillside-aware plinth height so street-level windows/shopfronts sit near local street elevation,
    while downhill walls extend as an exposed dark retaining plinth instead of burying the ground floor.

    Computes gmin exactly as mapkit BuildingHandle does (corners + centroid + edge midpoints, footprint_r 0.8/1.0),
    and uses exterior ground samples 2.2m outside each facade (preferring the shop street face) to set plinth_top_y.
    """
    cx = sum(p[0] for p in corners) / 4.0
    cz = sum(p[1] for p in corners) / 4.0
    samp = [(float(p[0]), float(p[1])) for p in corners] + [(cx, cz)]
    for i in range(4):
        a = corners[i]; b = corners[(i + 1) % 4]
        samp.append(((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5))
    gmin = float(footprint_min_ground_y(sc.fsb, cx, cz, footprint_r=1.0))
    for px, pz in samp:
        gy = float(footprint_min_ground_y(sc.fsb, px, pz, footprint_r=0.80))
        if gy < gmin:
            gmin = gy

    def _edge_frame(ei: int):
        a = corners[ei]; b = corners[(ei + 1) % 4]
        dx = b[0] - a[0]; dz = b[1] - a[1]
        L = math.hypot(dx, dz) or 1.0
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        mx, mz = (a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5
        if (mx - cx) * nx + (mz - cz) * nz < 0.0:
            nx, nz = -nx, -nz
        return {"p0": (float(a[0]), float(a[1])), "ux": ux, "uz": uz, "nx": nx, "nz": nz, "L": L}

    # exterior ground samples (+2.2m outside each edge)
    ext_vals = []
    for ei in range(4):
        fr = _edge_frame(ei)
        L = fr["L"]
        for frac in (0.15, 0.5, 0.85):
            px = fr["p0"][0] + fr["ux"] * L * frac + fr["nx"] * 2.2
            pz = fr["p0"][1] + fr["uz"] * L * frac + fr["nz"] * 2.2
            ext_vals.append(float(sc.ground_y(px, pz)))
    ext_vals.sort()

    if shop_target is not None:
        tx, tz = float(shop_target[0]), float(shop_target[1])
        best_sc = -1.0
        best_fr = None
        for ei in range(4):
            fr = _edge_frame(ei)
            L = fr["L"]
            if L < 6.0:
                continue
            if not _face_projection_clear(sc, fr, L, 1.35):
                continue
            line_d = abs((tx - fr["p0"][0]) * fr["nx"] + (tz - fr["p0"][1]) * fr["nz"])
            sc_v = L / (line_d + 2.0)
            if sc_v > best_sc:
                best_sc = sc_v
                best_fr = fr
        if best_fr is not None:
            street_vals = []
            L = best_fr["L"]
            for frac in (0.12, 0.30, 0.50, 0.70, 0.88):
                for off in (0.30, 0.90, 1.60):
                    px = best_fr["p0"][0] + best_fr["ux"] * L * frac + best_fr["nx"] * off
                    pz = best_fr["p0"][1] + best_fr["uz"] * L * frac + best_fr["nz"] * off
                    street_vals.append(float(sc.ground_y(px, pz)))
            street_vals.sort()
            g_street = street_vals[len(street_vals) // 2]
            desired_top = g_street + 0.26
            ph = desired_top - gmin
            return max(base_plinth, min(base_plinth + 3.8, ph))
        g_ref = ext_vals[int(0.75 * (len(ext_vals) - 1))]
        desired_top = g_ref + 0.48
        ph = desired_top - gmin
        return max(base_plinth, min(base_plinth + 3.6, ph))

    g_ref = ext_vals[int(0.68 * (len(ext_vals) - 1))]
    gmax_c = max(float(sc.ground_y(float(p[0]), float(p[1]))) for p in corners)
    desired_top = min(g_ref + 0.46, gmax_c + 0.35)
    ph = desired_top - gmin
    return max(base_plinth, min(base_plinth + 2.3, ph))


def _add_archway_portal(sc: MapScene, fr: dict, uc: float, y_plinth: float, arch_w: float = 3.0, spring_h: float = 2.55) -> None:
    """Cycle 5 upgraded deep Gruenderzeit sandstone Torbogen passage with dark recess shadow depth,
    thick jamb returns, timber Tor gate, stacked sandstone voussoirs, hood molding and stepped granite threshold."""
    hw = arch_w * 0.5
    jamb_w = 0.42
    R_in = hw
    R_out = hw + jamb_w
    ys = y_plinth + spring_h
    d_back = 0.095
    d_soff = 0.38

    # deep dark recessed carriageway backing + arched lunette
    _emit_quad(sc, fr, uc - hw - 0.03, uc + hw + 0.03, y_plinth + 0.01, ys, d_back, "BelfryDarkDE")
    n_fan = 12
    cpt = (uc, ys, d_back)
    for k in range(n_fan):
        a0 = math.pi * k / n_fan
        a1 = math.pi * (k + 1) / n_fan
        p0 = (uc + math.cos(a0) * (R_in + 0.035), ys + math.sin(a0) * (R_in + 0.035), d_back)
        p1 = (uc + math.cos(a1) * (R_in + 0.035), ys + math.sin(a1) * (R_in + 0.035), d_back)
        _emit_face_tri(sc, fr, cpt, p0, p1, "BelfryDarkDE")

    # deep shadow reveal walls / intrados soffit returning from backing to jamb depth
    for sgn in (-1.0, 1.0):
        u_in = uc + sgn * hw
        p_a = _face_pt(fr, u_in, y_plinth + 0.02, d_back)
        p_b = _face_pt(fr, u_in + sgn * 0.01, ys + 0.02, d_back)
        p_c = _face_pt(fr, u_in + sgn * 0.01, ys + 0.02, d_soff)
        p_d = _face_pt(fr, u_in, y_plinth + 0.02, d_soff)
        _emit_world_quad(sc, p_a, p_d, p_c, p_b, "BelfryDarkDE", uv_scale=0.5,
                         desired_n=(-sgn * fr["ux"], 0.0, -sgn * fr["uz"]))
    for k in range(n_fan):
        a0 = math.pi * k / n_fan
        a1 = math.pi * (k + 1) / n_fan
        am = 0.5 * (a0 + a1)
        pA = _face_pt(fr, uc + math.cos(a0) * R_in, ys + math.sin(a0) * R_in, d_back)
        pB = _face_pt(fr, uc + math.cos(a1) * R_in, ys + math.sin(a1) * R_in, d_back)
        pC = _face_pt(fr, uc + math.cos(a1) * R_in, ys + math.sin(a1) * R_in, d_soff)
        pD = _face_pt(fr, uc + math.cos(a0) * R_in, ys + math.sin(a0) * R_in, d_soff)
        _emit_world_quad(sc, pA, pB, pC, pD, "BelfryDarkDE", uv_scale=0.5,
                         desired_n=(-math.cos(am) * fr["ux"], -math.sin(am), -math.cos(am) * fr["uz"]))

    # heavy double timber Tor gate recessed at d_gate, with battens, panels, seam & gold handles
    d_gate = 0.185
    g_top = min(ys + 0.56, ys + R_in * 0.58)
    leaf_w = hw - 0.07
    for sgn in (-1.0, 1.0):
        u_a = uc + sgn * 0.035
        u_b = uc + sgn * (0.035 + leaf_w)
        u0, u1 = min(u_a, u_b), max(u_a, u_b)
        _emit_quad(sc, fr, u0, u1, y_plinth + 0.06, g_top, d_gate, "TimberDarkDE")
        _emit_quad(sc, fr, u0 + 0.11, u1 - 0.11, y_plinth + 0.34, y_plinth + 1.06, d_gate + 0.014, "plinth_dark_de")
        _emit_quad(sc, fr, u0 + 0.11, u1 - 0.11, y_plinth + 1.18, g_top - 0.16, d_gate + 0.014, "plinth_dark_de")
        # horizontal iron straps
        for y_stp in (y_plinth + 0.28, y_plinth + 1.10, g_top - 0.14):
            _emit_quad(sc, fr, u0 + 0.02, u1 - 0.02, y_stp, y_stp + 0.075, d_gate + 0.03, "DarkMetalFrameDE")
    _emit_quad(sc, fr, uc - 0.048, uc + 0.048, y_plinth + 0.06, g_top, d_gate + 0.035, "DarkMetalFrameDE")
    for sgn in (-1.0, 1.0):
        _emit_quad(sc, fr, uc + sgn * 0.21 - 0.036, uc + sgn * 0.21 + 0.036, y_plinth + 0.93, y_plinth + 1.25, d_gate + 0.045, "GoldFinialWireDE")
    # dark arch tympanum shadow band just inside voussoirs
    for k in range(n_fan):
        a0 = math.pi * k / n_fan
        a1 = math.pi * (k + 1) / n_fan
        so0, co0 = math.sin(a0), math.cos(a0)
        so1, co1 = math.sin(a1), math.cos(a1)
        pts = [
            (uc + co0 * (R_in - 0.12), ys + so0 * (R_in - 0.12), d_soff + 0.01),
            (uc + co0 * R_in, ys + so0 * R_in, d_soff + 0.01),
            (uc + co1 * R_in, ys + so1 * R_in, d_soff + 0.01),
            (uc + co1 * (R_in - 0.12), ys + so1 * (R_in - 0.12), d_soff + 0.01),
        ]
        _emit_face_quad_out(sc, fr, pts, "BelfryDarkDE", uv_scale=0.5)

    # deep stacked sandstone jamb quoins (alternating red sandstone / dressed sandstone) projecting 0.40m
    n_course = max(5, int(round(spring_h / 0.48)))
    ch = spring_h / float(n_course)
    d_j = 0.40
    for k in range(n_course):
        y0 = y_plinth + k * ch
        y1 = y0 + ch - 0.028
        mat_q = "RedSandstoneQuoinDE" if k % 2 == 0 else "SandstoneTrimDE"
        _emit_face_box(sc, fr, uc - hw - jamb_w, uc - hw, y0, y1, 0.0, d_j, mat_q, uv_scale=0.5)
        _emit_face_box(sc, fr, uc + hw, uc + hw + jamb_w, y0, y1, 0.0, d_j, mat_q, uv_scale=0.5)
    # granite plinth bases & carved imposts
    _emit_face_box(sc, fr, uc - hw - jamb_w - 0.10, uc - hw, y_plinth - 0.14, y_plinth + 0.24, 0.0, 0.47, "granite_de", uv_scale=0.5)
    _emit_face_box(sc, fr, uc + hw, uc + hw + jamb_w + 0.10, y_plinth - 0.14, y_plinth + 0.24, 0.0, 0.47, "granite_de", uv_scale=0.5)
    _emit_face_box(sc, fr, uc - hw - jamb_w - 0.10, uc - hw, ys - 0.14, ys + 0.16, 0.0, 0.48, "SandstoneTrimDE", uv_scale=0.5)
    _emit_face_box(sc, fr, uc + hw, uc + hw + jamb_w + 0.10, ys - 0.14, ys + 0.16, 0.0, 0.48, "SandstoneTrimDE", uv_scale=0.5)

    # projecting radial voussoir arch ring (alternating dressed / red sandstone, 0.42m proud)
    n_vous = 13
    for k in range(n_vous):
        a0 = math.pi * k / n_vous
        a1 = math.pi * (k + 1) / n_vous
        c0, s0 = math.cos(a0), math.sin(a0)
        c1, s1 = math.cos(a1), math.sin(a1)
        d_v = 0.43 + (0.022 if k % 2 == 0 else 0.0)
        mat_v = "SandstoneTrimDE" if k % 2 == 0 else "RedSandstoneQuoinDE"
        pts = [
            (uc + c0 * R_in, ys + s0 * R_in, d_v),
            (uc + c0 * R_out, ys + s0 * R_out, d_v),
            (uc + c1 * R_out, ys + s1 * R_out, d_v),
            (uc + c1 * R_in, ys + s1 * R_in, d_v),
        ]
        _emit_face_quad_out(sc, fr, pts, mat_v, uv_scale=0.5)
        # soffit face between protruding ring and wall for crisp shadow line
        pts_s = [
            (uc + c0 * R_in, ys + s0 * R_in, 0.05),
            (uc + c0 * R_in, ys + s0 * R_in, d_v),
            (uc + c1 * R_in, ys + s1 * R_in, d_v),
            (uc + c1 * R_in, ys + s1 * R_in, 0.05),
        ]
        _emit_face_quad_out(sc, fr, pts_s, "BelfryDarkDE", uv_scale=0.5)

    # outer archivolt band, carved keystone + heavy projecting hood molding
    for k in range(n_vous):
        a0 = math.pi * k / n_vous
        a1 = math.pi * (k + 1) / n_vous
        r0, r1 = R_out, R_out + 0.15
        pts = [
            (uc + math.cos(a0) * r0, ys + math.sin(a0) * r0, 0.36),
            (uc + math.cos(a0) * r1, ys + math.sin(a0) * r1, 0.36),
            (uc + math.cos(a1) * r1, ys + math.sin(a1) * r1, 0.36),
            (uc + math.cos(a1) * r0, ys + math.sin(a1) * r0, 0.36),
        ]
        _emit_face_quad_out(sc, fr, pts, "SandstoneTrimDE", uv_scale=0.5)
    _emit_face_box(sc, fr, uc - 0.22, uc + 0.22, ys + R_in - 0.02, ys + R_out + 0.42, 0.0, 0.55, "SandstoneTrimDE", uv_scale=0.5)
    _emit_face_box(sc, fr, uc - 0.12, uc + 0.12, ys + R_out + 0.14, ys + R_out + 0.32, 0.50, 0.62, "GoldFinialWireDE", uv_scale=0.5)
    _emit_face_box(sc, fr, uc - R_out - 0.30, uc + R_out + 0.30, ys + R_out - 0.04, ys + R_out + 0.17, 0.0, 0.50, "SandstoneTrimDE", uv_scale=0.5)
    _emit_face_box(sc, fr, uc - R_out - 0.24, uc + R_out + 0.24, ys + R_out - 0.16, ys + R_out - 0.04, 0.0, 0.44, "RedSandstoneQuoinDE", uv_scale=0.5)

    # flanking engaged sandstone pilasters with bases & capitals framing the portal
    for sgn in (-1.0, 1.0):
        up = uc + sgn * (R_out + 0.40)
        _emit_face_box(sc, fr, up - 0.16, up + 0.16, y_plinth + 0.24, ys + R_out * 0.72, 0.0, 0.30, "SandstoneTrimDE", uv_scale=0.5)
        _emit_face_box(sc, fr, up - 0.21, up + 0.21, y_plinth - 0.14, y_plinth + 0.26, 0.0, 0.36, "granite_de", uv_scale=0.5)
        _emit_face_box(sc, fr, up - 0.20, up + 0.20, ys + R_out * 0.66, ys + R_out * 0.78, 0.0, 0.36, "RedSandstoneQuoinDE", uv_scale=0.5)

    # stepped granite/sandstone threshold steps projecting into sidewalk
    _emit_face_box(sc, fr, uc - R_out - 0.35, uc + R_out + 0.35, y_plinth - 0.16, y_plinth + 0.14, 0.16, 0.86, "SandstoneTrimDE", uv_scale=0.5)
    _emit_face_box(sc, fr, uc - R_out - 0.65, uc + R_out + 0.65, y_plinth - 0.36, y_plinth + 0.01, 0.38, 1.18, "granite_de", uv_scale=0.5)


# Cycle 4 selected corner turret/oriel rows keyed later; helper builds a compact polygonal corner oriel
# signature: (sc, wx, wz, yaw_deg, y_plinth, floor_h, floors, y_top, radius)
def _add_corner_turret(sc: MapScene, wx: float, wz: float, yaw_deg: float, y_plinth: float,
                       floor_h: float, floors: int, y_top: float, radius: float = 0.92,
                       flat_roof: bool = False) -> None:
    y0 = y_plinth + min(2.72, max(2.15, floor_h * 0.80))
    # Cycle 5: clear flat-roof parapet coping (rise 0.55m) with a raised corbel shelf & double cornice ring
    parapet_rise = 0.58 if flat_roof else 0.0
    y1 = y_top + parapet_rise + 0.34
    if y1 - y0 < 2.2:
        return
    if not _clear_of_asphalt(sc, wx, wz, pad=1.0):
        return
    r = min(0.95, max(0.72, radius))
    lx, ly, lz0 = sc.to_local(wx, y0, wz)
    _, _, lzt = sc.to_local(wx, y1, wz)
    # corbelled sandstone base tiers (clear stepped corbel bracket below oriel floor)
    sc.mesh.add_cylinder_world(lx, ly, lz0 - 0.70, lz0 - 0.42, r * 0.54, "SandstoneTrimDE", segs=10, cap_top=False, cap_bottom=False)
    sc.mesh.add_cylinder_world(lx, ly, lz0 - 0.44, lz0 - 0.16, r * 0.76, "SandstoneTrimDE", segs=10, cap_top=False, cap_bottom=False)
    sc.mesh.add_cylinder_world(lx, ly, lz0 - 0.20, lz0 + 0.12, r * 1.08, "SandstoneTrimDE", segs=10, cap_top=True)
    # plaster shaft
    sc.mesh.add_cylinder_world(lx, ly, lz0 + 0.10, lzt - 0.08, r, "plaster_cream_de", segs=10, cap_top=False)
    # Cycle 5: clean raised parapet collar + double sandstone cornice ring keeping clear of flat-roof eaves
    if flat_roof:
        sc.mesh.add_cylinder_world(lx, ly, lzt - 0.34, lzt - 0.04, r * 1.02, "plaster_cream_de", segs=10, cap_top=False)
        sc.mesh.add_cylinder_world(lx, ly, lzt - 0.06, lzt + 0.14, r * 1.18, "SandstoneTrimDE", segs=10, cap_top=True)
        sc.mesh.add_cylinder_world(lx, ly, lzt + 0.14, lzt + 0.30, r * 1.08, "SandstoneTrimDE", segs=10, cap_top=True)
    else:
        sc.mesh.add_cylinder_world(lx, ly, lzt - 0.18, lzt + 0.12, r * 1.12, "SandstoneTrimDE", segs=10, cap_top=True)
        sc.mesh.add_cylinder_world(lx, ly, lzt + 0.12, lzt + 0.22, r * 1.04, "SandstoneTrimDE", segs=10, cap_top=True)
    # window strips on the outward-facing arc of each storey
    win_h = min(1.30, floor_h - 1.35)
    if win_h >= 0.65 and floors >= 2:
        for fl in range(1, floors):
            yb = y_plinth + fl * floor_h + max(0.62, (floor_h - win_h) * 0.42)
            if yb < y0 - 0.15 or yb + win_h > y_top - 0.15:
                continue
            for kk in (-1, 0, 1):
                a = (yaw_deg * math.pi / 180.0) + kk * 0.58
                ca, sa = math.cos(a), math.sin(a)
                tx, tz = -sa, ca
                hw_w = r * 0.30
                wc = (wx + ca * (r + 0.018), wz + sa * (r + 0.018))
                p0 = (wc[0] - tx * hw_w, yb, wc[1] - tz * hw_w)
                p1 = (wc[0] + tx * hw_w, yb, wc[1] + tz * hw_w)
                p2 = (wc[0] + tx * hw_w, yb + win_h, wc[1] + tz * hw_w)
                p3 = (wc[0] - tx * hw_w, yb + win_h, wc[1] - tz * hw_w)
                _emit_world_quad(sc, p0, p1, p2, p3, "THA7WindowAtlasDE", uv_scale=0.5, desired_n=(ca, 0.0, sa), uv_rect=(0.05, 0.05, 0.45, 0.95))
                pmx, pmz = wx + ca * (r + 0.030), wz + sa * (r + 0.030)
                _emit_world_quad(sc,
                                 (pmx - tx * 0.04, yb, pmz - tz * 0.04), (pmx + tx * 0.04, yb, pmz + tz * 0.04),
                                 (pmx + tx * 0.04, yb + win_h, pmz + tz * 0.04), (pmx - tx * 0.04, yb + win_h, pmz - tz * 0.04),
                                 "WhiteFrameDE", uv_scale=0.5, desired_n=(ca, 0.0, sa))
                # sandstone sill lip under each oriel window
                _emit_world_quad(sc,
                                 (pmx - tx * 0.20, yb - 0.07, pmz - tz * 0.20), (pmx + tx * 0.20, yb - 0.07, pmz + tz * 0.20),
                                 (pmx + tx * 0.20, yb + 0.01, pmz + tz * 0.20), (pmx - tx * 0.20, yb + 0.01, pmz - tz * 0.20),
                                 "SandstoneTrimDE", uv_scale=0.5, desired_n=(ca, 0.0, sa))
    # slate/copper conical cap + finial (well above parapet when flat)
    cap_mat = "VerdigrisCopperDE" if (int(abs(wx * 3 + wz * 7)) % 5 == 0) else "roof_slate_de"
    _add_sloped_roof_pyramid(sc, wx, y1 + 0.28, wz, r * 1.06, r * 1.06, 1.72, 0.0, cap_mat)
    top_f = y1 + 0.28 + 1.82
    sc.mesh.add_cylinder_world(lx, ly, lz0 + (top_f - y0) - 0.15, lz0 + (top_f + 0.52 - y0), 0.030, "DarkMetalFrameDE", segs=6, cap_top=False)
    sc.mesh.add_cylinder_world(lx, ly, lz0 + (top_f + 0.10 - y0), lz0 + (top_f + 0.26 - y0), 0.085, "GoldFinialWireDE", segs=8, cap_top=True)


def _add_market_stall(sc: MapScene, sx: float, sz: float, yaw_deg: float, variant: int) -> None:
    """Compact German Wochenmarkt timber stall with striped pyramid canopy, crates & produce."""
    if not _clear_of_asphalt(sc, sx, sz, pad=1.0):
        return
    gy = sc.ground_y(sx, sz)
    yr = math.radians(yaw_deg)
    w, d = 2.05, 1.55
    # plinth & counter
    _add_box_local_rot(sc, sx, gy + 0.08, sz, w + 0.10, 0.20, d + 0.10, yr, "plinth_dark_de", uv_scale=0.5)
    _add_box_local_rot(sc, sx, gy + 0.55, sz, w, 0.86, d * 0.72, yr, "TimberDarkDE", uv_scale=0.5)
    _add_box_local_rot(sc, sx, gy + 1.00, sz, w + 0.12, 0.07, d * 0.80, yr, "TimberDarkDE", uv_scale=0.5)
    # 4 corner posts
    c, s = math.cos(yr), math.sin(yr)
    for lx in (-w * 0.5 + 0.07, w * 0.5 - 0.07):
        for lz in (-d * 0.5 + 0.07, d * 0.5 - 0.07):
            px = sx + lx * c + lz * s
            pz = sz - lx * s + lz * c
            _add_box_local_rot(sc, px, gy + 1.35, pz, 0.08, 2.55, 0.08, yr, "TimberDarkDE", uv_scale=0.5)
    # sloped striped canopy (pyramid roof) + valance band
    _add_sloped_roof_pyramid(sc, sx, gy + 2.52, sz, w * 0.60, d * 0.66, 0.52, yr, "CanvasCreamDE")
    _add_box_local_rot(sc, sx, gy + 2.46, sz, w * 1.16, 0.18, d * 1.26, yr, "CanvasCreamDE", uv_scale=0.5)
    val_mat = ("AwningRedDE", "AwningGreenDE", "AwningBlueDE", "AwningRedDE", "AwningGreenDE")[variant % 5]
    # front valance (towards +z local) and side valance strips
    for sgn_v, lz_v, sx_v, sz_v in (
        (1.0, d * 0.635, w * 1.16, 0.05),
        (-1.0, -d * 0.635, w * 1.16, 0.05),
    ):
        px = sx + lz_v * s
        pz = sz + lz_v * c
        _add_box_local_rot(sc, px, gy + 2.30, pz, sx_v, 0.28, sz_v, yr, val_mat, uv_scale=0.5)
    for lx_v in (-w * 0.585, w * 0.585):
        px = sx + lx_v * c
        pz = sz - lx_v * s
        _add_box_local_rot(sc, px, gy + 2.30, pz, 0.05, 0.28, d * 1.26, yr, val_mat, uv_scale=0.5)
    # produce crates on counter (alternating red/green produce)
    prod = ("FlowerRedDE", "FlowerGreenDE", "RoofTerracottaDE", "FlowerGreenDE", "FlowerRedDE")[variant % 5]
    for kc, lx in enumerate((-0.62, 0.0, 0.62)):
        px = sx + lx * c + (d * 0.18) * s
        pz = sz - lx * s + (d * 0.18) * c
        _add_box_local_rot(sc, px, gy + 1.13, pz, 0.50, 0.20, 0.56, yr, "TimberDarkDE", uv_scale=0.5)
        _add_box_local_rot(sc, px, gy + 1.27, pz, 0.42, 0.12, 0.48, yr, prod if kc != 1 or variant % 2 == 0 else "RoofTerracottaDE", uv_scale=0.5)
    # small chalkboard price sign on post
    _add_box_local_rot(sc, sx - (w * 0.5 + 0.05) * c, gy + 1.45, sz + (w * 0.5 + 0.05) * s, 0.05, 0.85, 0.62, yr, "DarkMetalFrameDE", uv_scale=0.5)


def _emit_rm_apron(sc: MapScene, ax: float, az: float, ux: float, uz: float, nx: float, nz: float,
                   s0: float, s1: float, v0: float, v1: float, mat: str, lift: float = 0.018,
                   step_s: float = 0.5, step_v: float = 0.45) -> int:
    """Flush terrain-conforming RM_* dropped-curb apron / tactile pad (exempt from road_hits; kept in +0.005..+0.040m)."""
    ns = max(1, int(math.ceil((s1 - s0) / step_s)))
    nv = max(1, int(math.ceil((v1 - v0) / step_v)))
    grid = []
    for i in range(ns + 1):
        s = s0 + (s1 - s0) * i / float(ns)
        row = []
        for j in range(nv + 1):
            v = v0 + (v1 - v0) * j / float(nv)
            wx = ax + ux * s + nx * v
            wz = az + uz * s + nz * v
            wy = float(sc.fsb.surface_y(wx, wz, mode="road")) + lift
            row.append((wx, wy, wz))
        grid.append(row)
    cnt = 0
    for i in range(ns):
        for j in range(nv):
            p00 = grid[i][j]
            p10 = grid[i + 1][j]
            p11 = grid[i + 1][j + 1]
            p01 = grid[i][j + 1]
            _emit_world_quad(sc, p00, p10, p11, p01, mat, uv_scale=0.5, force_up=True)
            cnt += 1
    return cnt


def _add_c5_recessed_shop_bay(sc: MapScene, fr: dict, L: float, y_plinth: float, floor_h: float, y_top: float, frame_mat: str, idx: int) -> None:
    """Cycle 5: non-named street-visible ground floor upgraded from flat quad overlay to recessed glazed
    storefront bay with sandstone piers/jambs, deep reveal shadow, transom, slim mullions, stallriser,
    carved header lintel/cornice hood and a timber service doorway."""
    u0, u1 = 0.55, L - 0.55
    if u1 - u0 < 3.2:
        u0, u1 = 0.25, L - 0.25
    if u1 - u0 < 2.4:
        return
    yg0 = min(y_plinth + 0.62, y_top - 1.2)
    yg1 = y_plinth + min(2.86, floor_h - 0.18)
    if yg1 - yg0 < 1.25:
        yg1 = min(y_top - 0.25, yg0 + 1.35)
    if yg1 - yg0 < 1.0:
        return
    # deep stone stallriser band below glazing
    _emit_face_box(sc, fr, u0, u1, y_plinth + 0.04, yg0, 0.0, 0.17, "plinth_dark_de", uv_scale=0.45)
    # recessed glazing plane close to wall plane (0.035m), with protruding stone piers/jambs/header creating real reveal depth
    _emit_quad(sc, fr, u0, u1, yg0, yg1, 0.035, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
    _emit_quad(sc, fr, u0, u1, yg0 - 0.12, yg0 + 0.02, 0.040, "BelfryDarkDE")
    _emit_quad(sc, fr, u0, u1, yg1 - 0.09, yg1, 0.040, "BelfryDarkDE")
    # stone-clad end jambs & intermediate piers standing proud of recessed glass -> real 3D reveal shadow depth
    nb = max(2, int(round((u1 - u0) / 3.4)))
    bw = (u1 - u0) / float(nb)
    _emit_face_box(sc, fr, u0 - 0.26, u0, y_plinth + 0.06, yg1, 0.0, 0.27, "SandstoneTrimDE", uv_scale=0.5)
    _emit_face_box(sc, fr, u1, u1 + 0.26, y_plinth + 0.06, yg1, 0.0, 0.27, "SandstoneTrimDE", uv_scale=0.5)
    for k in range(1, nb):
        uk = u0 + bw * k
        _emit_face_box(sc, fr, uk - 0.13, uk + 0.13, y_plinth + 0.06, yg1, 0.0, 0.25, "SandstoneTrimDE", uv_scale=0.5)
    # transom bar + slim dark metal mullions inside each bay
    if yg1 - yg0 > 1.9:
        y_tr = yg1 - 0.52
        _emit_face_box(sc, fr, u0, u1, y_tr - 0.055, y_tr + 0.055, 0.035, 0.11, "DarkMetalFrameDE", uv_scale=0.5)
    for k in range(nb):
        b0 = u0 + bw * k + (0.14 if k > 0 else 0.06)
        b1 = u0 + bw * (k + 1) - (0.14 if k < nb - 1 else 0.06)
        n_m = max(1, int(round((b1 - b0) / 1.35)))
        for mi in range(1, n_m):
            um = b0 + (b1 - b0) * mi / float(n_m)
            _emit_quad(sc, fr, um - 0.032, um + 0.032, yg0 + 0.04, yg1 - 0.06, 0.095, "DarkMetalFrameDE")
        # integrated recessed timber service doorway in one bay
        if (idx % 2 == 0 and k == nb // 2) or (idx % 2 == 1 and k == nb - 1):
            dw = min(0.62, (b1 - b0) * 0.32)
            uc_d = 0.5 * (b0 + b1)
            _emit_quad(sc, fr, uc_d - dw, uc_d + dw, yg0, yg1 - 0.05, 0.050, "TimberDarkDE")
            _emit_quad(sc, fr, uc_d - 0.035, uc_d + 0.035, yg0, yg1 - 0.05, 0.075, "DarkMetalFrameDE")
            _emit_quad(sc, fr, uc_d + 0.14, uc_d + 0.21, y_plinth + 1.02, y_plinth + 1.20, 0.085, "GoldFinialWireDE")
    # carved stone header/lintel band + projecting cornice hood over the shopfront
    yh0 = yg1
    yh1 = min(y_top - 0.35, yg1 + 0.52)
    _emit_face_box(sc, fr, u0 - 0.30, u1 + 0.30, yh0, yh1, 0.0, 0.21, "SandstoneTrimDE", uv_scale=0.5)
    _emit_face_box(sc, fr, u0 - 0.38, u1 + 0.38, yh1, yh1 + 0.15, 0.0, 0.30, "SandstoneTrimDE", uv_scale=0.5)


def _add_c6_entry_stairs(sc: MapScene, info: dict, y_plinth: float) -> None:
    """Cycle 6: stone entrance stair flight with cheek walls & slim iron handrail connecting
    a steep hillside (fall > 3.2m) raised entrance down to downhill sidewalk level."""
    mx, mz = float(info["cx"]), float(info["cz"])
    ux, uz = float(info["ux"]), float(info["uz"])
    nx, nz = float(info["nx"]), float(info["nz"])
    gy_face = float(sc.ground_y(mx, mz))
    gy_down = float(sc.ground_y(mx + nx * 2.15, mz + nz * 2.15))
    y_top = min(y_plinth, gy_face + 0.28)
    drop = max(0.0, y_top - (gy_down - 0.02))
    if drop < 0.25:
        return
    n_steps = max(2, min(8, int(round(drop / 0.165))))
    rise = drop / float(n_steps)
    run_tot = min(2.05, max(1.15, n_steps * 0.31))
    run = run_tot / float(n_steps)
    yaw = math.atan2(-uz, ux)
    width = 2.25
    # step slabs: each grounded into terrain so no floating component
    for k in range(n_steps):
        d0 = k * run + (0.02 if k > 0 else 0.0)
        d1 = (k + 1) * run
        y_step_top = y_top - k * rise
        scx = mx + nx * ((d0 + d1) * 0.5)
        scz = mz + nz * ((d0 + d1) * 0.5)
        gy_k = float(sc.ground_y(scx, scz))
        y_bot = min(gy_k, gy_down) - 0.22
        if y_step_top - y_bot < 0.08:
            continue
        mat = "granite_de" if (k % 2 == 0) else "SandstoneTrimDE"
        _add_box_local_rot(sc, scx, 0.5 * (y_step_top + y_bot), scz, width, y_step_top - y_bot, d1 - d0 + 0.01, yaw, mat, uv_scale=0.5)
    # flanking stone cheek walls + slim iron handrails (left/right of stair width)
    y_low = gy_down - 0.05
    y_hi = y_top + 0.34
    for sgn in (-1.0, 1.0):
        ckx = mx + ux * (sgn * (width * 0.5 + 0.10)) + nx * (run_tot * 0.5)
        ckz = mz + uz * (sgn * (width * 0.5 + 0.10)) + nz * (run_tot * 0.5)
        gy_c = float(sc.ground_y(ckx, ckz))
        yb = min(gy_c, gy_down) - 0.18
        _add_box_local_rot(sc, ckx, 0.5 * ((y_top - drop * 0.42) + yb), ckz, 0.16, max(0.2, (y_top - drop * 0.42) - yb), run_tot * 0.96, yaw, "plinth_dark_de", uv_scale=0.45)
        # slim post + sloping handrail approximated by 2 boxes (upper & lower segment)
        hx0 = mx + ux * (sgn * (width * 0.5 + 0.10)) + nx * 0.14
        hz0 = mz + uz * (sgn * (width * 0.5 + 0.10)) + nz * 0.14
        _add_box_local_rot(sc, hx0, y_top + 0.38, hz0, 0.05, 0.86, 0.05, yaw, "DarkMetalFrameDE", uv_scale=0.5)
        hx1 = mx + ux * (sgn * (width * 0.5 + 0.10)) + nx * (run_tot * 0.86)
        hz1 = mz + uz * (sgn * (width * 0.5 + 0.10)) + nz * (run_tot * 0.86)
        _add_box_local_rot(sc, hx1, y_top - drop * 0.68 + 0.42, hz1, 0.05, 0.86, 0.05, yaw, "DarkMetalFrameDE", uv_scale=0.5)
        # handrail tube inclined between posts
        hrx = 0.5 * (hx0 + hx1); hrz = 0.5 * (hz0 + hz1)
        hry = y_top + 0.80 - drop * 0.34
        hr_len = math.hypot(hx1 - hx0, hz1 - hz0)
        _add_box_local_rot(sc, hrx, hry, hrz, hr_len, 0.055, 0.055, yaw, "DarkMetalFrameDE", uv_scale=0.5)


def _add_gruenderzeit_building(sc: MapScene, bld: dict, bbox: list[float], idx: int, hero_style: bool = False,
                               shop_spec: dict | None = None, ornate: bool = False, lite: bool = False,
                               sign_cache: dict | None = None, corners_override: list[tuple[float, float]] | None = None,
                               skip_collider: bool = False, force_tiny: bool | None = None,
                               wall_h_override: float | None = None, archway: bool = False,
                               turret: tuple[float, float, float, float] | None = None,
                               party_self_id: str | None = None, suppress_extras: bool = False,
                               bay_div_override: float | None = None, c5_bay: dict | None = None,
                               c5_face: tuple[float, float] | None = None) -> None:
    _pid = party_self_id or str(bld.get("id", ""))
    if "friedenskirche" in (bld.get("name") or "").lower() or bld.get("building_type") == "church":
        return

    h_total = float(bld.get("height_m") or 10.0)
    area = float(bld.get("area_m2") or 0.0)
    btype = (bld.get("building_type") or "yes").lower()
    wall_tag = (bld.get("building_colour") or "").lower()
    mat_tag = (bld.get("building_material") or "").lower()
    rshp = (bld.get("roof_shape") or "").lower()
    rcol = (bld.get("roof_colour") or "").lower()
    _bid_full = str(bld.get("id", ""))
    _c5_stair = (corners_override is None and party_self_id is None and _bid_full in _C5_STAIRS and _bid_full not in _C5_WINGS and shop_spec is None and _bid_full not in _C5_SKIP_DUPS
                 and float(_C5_STAIRS[_bid_full].get("fall") or 0.0) >= 3.2 and area >= 85.0)
    if _c5_stair:
        corners_raw_probe, _ = kbk.oriented_rect_from_poly(bld["polygon_world"])
        _probe = [(max(bbox[0] + 0.5, min(bbox[1] - 0.5, float(p[0]))), max(bbox[2] + 0.5, min(bbox[3] - 0.5, float(p[1])))) for p in corners_raw_probe]
        _ys = [float(sc.ground_y(float(p[0]), float(p[1]))) for p in _probe]
        if max(_ys) - min(_ys) >= 3.2:
            # Cycle 5: fill gmin using same footprint sampling so the stepped plinth base hugs every footer
            _cxp = sum(p[0] for p in _probe) / 4.0; _czp = sum(p[1] for p in _probe) / 4.0
            _smp = _probe + [(_cxp, _czp)]
            for _ii in range(4):
                _a = _probe[_ii]; _bb = _probe[(_ii + 1) % 4]
                _smp.append(((_a[0] + _bb[0]) * 0.5, (_a[1] + _bb[1]) * 0.5))
            _gc = float(footprint_min_ground_y(sc.fsb, _cxp, _czp, footprint_r=1.0))
            for _px, _pz in _smp:
                _gg = float(footprint_min_ground_y(sc.fsb, _px, _pz, footprint_r=0.8))
                if _gg < _gc:
                    _gc = _gg
            for p in _smp:
                _g2 = float(sc.ground_y(float(p[0]), float(p[1])))
                if _g2 < _gc:
                    _gc = _g2
            _c5_base = float(sc.ground_y(_cxp, _czp))
        else:
            _c5_stair = False
            _c5_base = None
    else:
        _c5_base = None

    # Cycle 4: named shops are never dropped as tiny (e.g. 1-floor Getraenke Weber h=3.9), nor wing/infill pieces
    tiny = (area < 45.0 or h_total < 4.2 or btype in ("garages", "garage")) if force_tiny is None else bool(force_tiny)
    if shop_spec is not None:
        tiny = False

    if corners_override is not None:
        corners = list(corners_override)
        metrics = {"cx": sum(p[0] for p in corners) / 4.0, "cz": sum(p[1] for p in corners) / 4.0,
                   "area": kbk._poly_area_xz(corners)}
    else:
        corners_raw, metrics = kbk.oriented_rect_from_poly(bld["polygon_world"])
        corners = _shrink_corners_clear(sc, corners_raw, bbox, pad=0.55)
    if corners is None:
        return

    if "brick" in mat_tag or "red" in wall_tag:
        wall_mat = "brick_red_de" if idx % 3 != 0 else "brick_sand_de"
    elif "stone" in mat_tag or btype in ("public", "civic"):
        wall_mat = "stone_wall_de"
    elif btype in ("office", "commercial", "retail", "supermarket", "sports_hall"):
        wall_mat = "plaster_cream_de" if idx % 2 == 0 else "plaster_warm_de"
    else:
        palette = ["plaster_cream_de", "plaster_warm_de", "plaster_cream_de", "plaster_warm_de",
                   "plaster_grey_de", "brick_sand_de", "brick_red_de"]
        wall_mat = palette[idx % len(palette)]

    # Cycle 3: diverse slate / clay / terracotta / anthracite / brown roof mix (zero extra textures)
    bh = _bhash(bld.get("id", str(idx)))
    if "flat" in rshp or btype in ("commercial", "retail", "office", "supermarket", "parking", "school", "sports_hall"):
        roof = "flat"
        roof_mat = "roof_slate_de" if h_total > 13.0 else "concrete_conc"
    else:
        roof = "hip" if ("hip" in rshp and h_total < 19.0) else "gable"
        if "slate" in rcol or "grey" in rcol or "gray" in rcol or "black" in rcol:
            roof_mat = "roof_slate_de" if bh % 3 != 0 else "RoofAnthraciteDE"
        elif "red" in rcol or "clay" in rcol or "orange" in rcol:
            roof_mat = "roof_clay_de" if bh % 2 == 0 else "RoofTerracottaDE"
        elif bh < 26:
            roof_mat = "roof_slate_de"
        elif bh < 40:
            roof_mat = "RoofAnthraciteDE"
        elif bh < 64:
            roof_mat = "roof_clay_de"
        elif bh < 86:
            roof_mat = "RoofTerracottaDE"
        else:
            roof_mat = "RoofBrownDE"

    # Cycle 4: hillside-aware plinth keeps top height aligned with LoD2 while lifting ground floor to street level
    # Cycle 5: steep hillside (>3.2m fall) buildings anchor stepped retaining plinth to mid-slope datum + concrete foundation skirting
    plinth_h_calc = _plinth_h_for(sc, corners, (shop_spec.get("target") if shop_spec is not None else None))
    if _c5_stair and _c5_base is not None:
        _g_c = float(sc.ground_y(sum(p[0] for p in corners) / 4.0, sum(p[1] for p in corners) / 4.0))
        plinth_h_calc = max(0.75, min(3.75, (_c5_base + 0.22) - _gc))
    plinth_excess = max(0.0, plinth_h_calc - 0.60)

    roof_allowance = 2.5 if roof in ("gable", "hip") else 0.45
    wall_h = max(3.1, h_total - roof_allowance - plinth_excess)
    if wall_h_override is not None:
        wall_h = max(2.9, float(wall_h_override))
    floors = max(1, min(12, int(round(wall_h / 3.15))))
    floor_h = max(2.75, min(3.75, wall_h / float(floors)))

    bld_obj = sc.add_building(
        corners, floors=floors, floor_h=floor_h, roof=roof,
        roof_mat=roof_mat, wall_mat=wall_mat, plinth_h=plinth_h_calc,
        mask=False, collider=False, name=f"b_{idx:03d}",
    )
    # Cycle 5: stepped retaining plinth tiers + concrete footing on steep hillside fall > 3.2m
    if _c5_stair:
        _gmin_b = float(bld_obj.ground_y_min)
        _ymid = 0.5 * (_gmin_b + _c5_base)
        _step_h = max(0.35, min(1.15, (max(0.0, _c5_base - _gmin_b)) * 0.42))
        _ccx = sum(p[0] for p in corners) / 4.0
        _ccz = sum(p[1] for p in corners) / 4.0
        _e0 = (corners[1][0] - corners[0][0], corners[1][1] - corners[0][1])
        _e1 = (corners[2][0] - corners[1][0], corners[2][1] - corners[1][1])
        _L0 = math.hypot(*_e0); _L1 = math.hypot(*_e1)
        if _L0 >= _L1:
            _syaw = math.atan2(_e0[1], _e0[0]); _slen, _swid = _L0, _L1
        else:
            _syaw = math.atan2(_e1[1], _e1[0]); _slen, _swid = _L1, _L0
        # lower stepped retaining plinth tier around footprint + second setback stepped tier uphill
        _add_box_local_rot(sc, _ccx, _gmin_b + (_ymid - _gmin_b) * 0.5, _ccz, _slen + 0.46, max(0.5, _ymid - _gmin_b), _swid + 0.46, _syaw,
                           "plinth_dark_de", uv_scale=0.45)
        _add_box_local_rot(sc, _ccx, _gmin_b + (_ymid - _gmin_b) * 0.5, _ccz, _slen + 0.64, max(0.25, _step_h * 0.35), _swid + 0.64, _syaw,
                           "concrete_conc", uv_scale=0.45)
        # uphill stepped plinth terracing (2 tiers climbing slope) & buried foundation footing
        _st_info = _C5_STAIRS.get(_bid_full) or {}
        _dn = _st_info.get("dn") or [0.0, 1.0]
        _dnx, _dnz = float(_dn[0]), float(_dn[1])
        # direction from downhill to uphill toward building center is opposite of dn if dn points outward downhill; use camera-agnostic uphill = -dn
        for _ti, (_f_off, _f_w, _f_h) in enumerate(((0.22, 0.50, 0.45), (0.42, 0.44, 0.85))):
            _bx = _ccx - _dnx * (_slen * _f_off) * 0.35
            _bz = _ccz - _dnz * (_swid * _f_off) * 0.35
            _by = _gmin_b + (_c5_base - _gmin_b) * (_f_w + 0.18)
            _add_box_local_rot(sc, _bx, _by, _bz, _slen * (0.86 - _ti * 0.10), max(0.45, _f_h), _swid * (0.70 - _ti * 0.12), _syaw,
                               "plinth_dark_de", uv_scale=0.45)
        # concrete retaining grade beam / foundation skirt
        _add_box_local_rot(sc, _ccx, _gmin_b - 0.42, _ccz, _slen + 0.22, 1.1, _swid + 0.22, _syaw, "concrete_conc", uv_scale=0.4)

    if not tiny and area >= 35.0 and not skip_collider:
        ccx = sum(p[0] for p in corners) / 4.0
        ccz = sum(p[1] for p in corners) / 4.0
        e0 = (corners[1][0] - corners[0][0], corners[1][1] - corners[0][1])
        e1 = (corners[2][0] - corners[1][0], corners[2][1] - corners[1][1])
        L0 = math.hypot(*e0)
        L1 = math.hypot(*e1)
        if L0 >= L1:
            c_len, c_wid, c_yaw = L0 * 0.88, L1 * 0.88, math.degrees(math.atan2(e0[1], e0[0]))
        else:
            c_len, c_wid, c_yaw = L1 * 0.88, L0 * 0.88, math.degrees(math.atan2(e1[1], e1[0]))
        rad_y = math.radians(c_yaw)
        ca, sa = math.cos(rad_y), math.sin(rad_y)
        collider_ok = True
        for su in (-0.48, -0.24, 0.0, 0.24, 0.48):
            for sv in (-0.48, -0.24, 0.0, 0.24, 0.48):
                wx_t = ccx + su * c_len * ca - sv * c_wid * sa
                wz_t = ccz + su * c_len * sa + sv * c_wid * ca
                if sc.is_asphalt(wx_t, wz_t):
                    collider_ok = False
                    break
            if not collider_ok:
                break
        if collider_ok:
            sc.register_collision_box(
                f"b_{idx:03d}", "building", ccx, ccz,
                c_len, c_wid, c_yaw,
                max(0.0, bld_obj.ground_y_min), max(3.0, bld_obj.eave_y + roof_allowance - max(0.0, bld_obj.ground_y_min)),
            )

    if tiny:
        return

    frame_mat = "WhiteFrameDE" if wall_mat.startswith("plaster") else "plaster_cream_de"
    has_generic_shop = bool(bld.get("shop_name")) or (btype in ("commercial", "retail", "mixed") and floors >= 2) or (c5_bay is not None)
    has_shop = bool(shop_spec) or has_generic_shop
    n_edges = int(bld_obj.n_edges)
    edge_ids = list(range(n_edges))
    longest_ei = max(edge_ids, key=lambda k: bld_obj.faces[str(k)]["L"]) if edge_ids else -1
    y_top = bld_obj.eave_y
    y_plinth = bld_obj.plinth_top_y
    # Cycle 6: steep hillside entrance stair flights (E/F blocks with open downhill sidewalk)
    if corners_override is None and _bid_full in _C6_STAIRS:
        _add_c6_entry_stairs(sc, _C6_STAIRS[_bid_full], y_plinth)

    awning_mats = ["AwningRedDE", "AwningGreenDE", "AwningBlueDE", "AwningCreamDE"]

    # ---- Choose primary shop face (named shops pick nearest clear long street face) ----
    shop_face_ei = None
    if shop_spec is not None:
        tx, tz = float(shop_spec["target"][0]), float(shop_spec["target"][1])
        best_score = -1.0
        for ei in edge_ids:
            fr = bld_obj.faces[str(ei)]
            L = float(fr["L"])
            if L < 6.0:
                continue
            if not _face_projection_clear(sc, fr, L, 1.35):
                continue
            p0x, p0z = fr["p0"][0], fr["p0"][1]
            line_d = abs((tx - p0x) * fr["nx"] + (tz - p0z) * fr["nz"])
            score = L / (line_d + 2.0)
            if score > best_score:
                best_score = score
                shop_face_ei = ei
        if shop_face_ei is None:
            fr = bld_obj.faces[str(longest_ei)]
            if _face_projection_clear(sc, fr, float(fr["L"]), 0.25):
                shop_face_ei = longest_ei
    elif c5_bay is not None and floors >= 2:
        _bn = c5_bay.get("n") or [1.0, 0.0]
        _best_b = None
        for ei in edge_ids:
            fr = bld_obj.faces[str(ei)]
            L = float(fr["L"])
            if L < 8.0:
                continue
            dot = fr["nx"] * float(_bn[0]) + fr["nz"] * float(_bn[1])
            if dot < 0.75:
                continue
            if not _face_projection_clear(sc, fr, L, 0.24):
                continue
            if _best_b is None or (dot, L) > (_best_b[0], _best_b[1]):
                _best_b = (dot, L, ei)
        if _best_b is not None:
            shop_face_ei = _best_b[2]
    elif has_generic_shop and floors >= 2 and longest_ei >= 0:
        fr = bld_obj.faces[str(longest_ei)]
        if float(fr["L"]) >= 7.5 and _face_projection_clear(sc, fr, float(fr["L"]), 0.25):
            shop_face_ei = longest_ei

    if shop_spec is not None and shop_face_ei is not None:
        fr_s = bld_obj.faces[str(shop_face_ei)]
        p_mid = _face_pt(fr_s, 0.5 * float(fr_s["L"]), y_plinth + 2.2, 0.0)
        _SHOP_FACE_LOG[shop_spec.get("name", "?")] = {
            "bld": bld.get("id"), "face_ei": int(shop_face_ei), "L": round(float(fr_s["L"]), 2),
            "p0": [round(fr_s["p0"][0], 2), round(fr_s["p0"][1], 2)],
            "u": [round(fr_s["ux"], 4), round(fr_s["uz"], 4)],
            "n": [round(fr_s["nx"], 4), round(fr_s["nz"], 4)],
            "mid": [round(p_mid[0], 2), round(p_mid[1], 2), round(p_mid[2], 2)],
            "y_plinth": round(y_plinth, 2), "floor_h": round(floor_h, 2), "floors": floors,
        }

    bay_div = 4.0 if hero_style else (5.4 if lite else 4.3)
    if bay_div_override is not None:
        bay_div = float(bay_div_override)
    bays_by_ei = {}
    for ei in edge_ids:
        L_ei = float(bld_obj.faces[str(ei)]["L"])
        bays_by_ei[ei] = max(1, min(9, int(round(L_ei / bay_div))))

    for ei in edge_ids:
        fr = bld_obj.faces[str(ei)]
        L = float(fr["L"])
        if L < 3.0:
            continue
        # Skip hidden shared party-wall facades (reclaims ~10-22% window vertices)
        if ei != shop_face_ei and _is_face_party_wall(_pid, fr):
            continue
        bays = bays_by_ei[ei]
        bw = L / float(bays)
        ww = min(bw * 0.48, 1.35)
        win_h = min(1.45, floor_h - 1.25)
        n_floors_win = max(1, floors)
        start_fl = 0
        is_shop_face = (ei == shop_face_ei) and has_shop and L >= 6.0 and not tiny
        is_c5_bay = is_shop_face and shop_spec is None and c5_bay is not None and not bool(bld.get("shop_name"))
        if is_c5_bay:
            _add_c5_recessed_shop_bay(sc, fr, L, y_plinth, floor_h, y_top, frame_mat, idx)
            start_fl = 1
            is_shop_face = False

        if is_shop_face:
            shop_clear_fas = _face_projection_clear(sc, fr, L, 0.42)
            u_s0, u_s1 = 0.45, L - 0.45
            if u_s1 - u_s0 < 2.5:
                u_s0, u_s1 = 0.25, L - 0.25
            y_glass0 = y_plinth + 0.15
            y_fas0 = y_plinth + min(2.85, floor_h - 0.25)
            fascia_h = 0.64
            y_glass1 = y_fas0 - 0.08
            if y_glass1 - y_glass0 < 0.7:
                y_glass1 = min(y_top - 0.35, y_glass0 + 0.9)
            sign_key = None
            if shop_spec is not None:
                sign_key = shop_spec.get("sign_key")
            else:
                sign_text = kbk._ascii_clean(bld.get("shop_name") or "", 24)
                if sign_text:
                    sign_key = _get_sign_key(sc, sign_text, (28, 34, 42), (244, 242, 236), sign_cache if sign_cache is not None else {})
            # storefront glazing band + transom + mullions
            _emit_quad(sc, fr, u_s0, u_s1, y_glass0, y_glass1, 0.035, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
            if y_glass1 - y_glass0 > 1.75:
                _emit_quad(sc, fr, u_s0, u_s1, y_glass1 - 0.54, y_glass1 - 0.45, 0.045, "DarkMetalFrameDE")
            n_mull = max(2, int(round((u_s1 - u_s0) / 2.2)))
            for m_i in range(1, n_mull):
                um = u_s0 + (u_s1 - u_s0) * m_i / float(n_mull)
                _emit_quad(sc, fr, um - 0.055, um + 0.055, y_glass0, y_glass1, 0.045, "DarkMetalFrameDE")
            # fascia backing board + crisp baseline JPEG sign (aspect preserving, single texture)
            if shop_clear_fas:
                _emit_face_box(sc, fr, u_s0 + 0.05, u_s1 - 0.05, y_fas0 - 0.05, y_fas0 + fascia_h, 0.015, 0.075, "DarkMetalFrameDE", uv_scale=0.5)
            if sign_key:
                sw = min(max(1.2, (u_s1 - u_s0) - 0.35), fascia_h * (512.0 / 96.0) * 0.94)
                uc_s = 0.5 * (u_s0 + u_s1)
                sg0, sg1 = uc_s - sw * 0.5, uc_s + sw * 0.5
                sdepth = 0.088 if shop_clear_fas else 0.060
                _emit_quad(sc, fr, sg0, sg1, y_fas0 + 0.03, y_fas0 + fascia_h - 0.03, sdepth, sign_key, uv_rect=(0.0, 0.0, 1.0, 1.0))
            elif shop_clear_fas:
                _emit_quad(sc, fr, u_s0 + 0.12, u_s1 - 0.12, y_fas0, y_fas0 + fascia_h, 0.07, awning_mats[idx % 4])

            # 3D projecting awning (fabric slope + front valance + side triangles); slim fallback canopy for narrow clearances
            awning_candidate = (shop_spec is not None) or (floors >= 2 and L >= 6.5)
            awning_d = 1.08 if _face_projection_clear(sc, fr, L, 1.22) else (0.62 if _face_projection_clear(sc, fr, L, 0.70) else 0.0)
            if awning_candidate and awning_d > 0.0:
                if shop_spec is not None:
                    amat = AWNING_BY_SHOP.get(shop_spec.get("name", ""), awning_mats[idx % 4])
                else:
                    amat = awning_mats[idx % 4]
                au0, au1 = u_s0 + 0.12, u_s1 - 0.12
                if au1 - au0 > 2.0:
                    y_hi = y_fas0 + 0.02
                    y_lo = y_hi - (0.38 if awning_d > 0.8 else 0.26)
                    d_back, d_front = 0.060, awning_d
                    p00 = _face_pt(fr, au0, y_hi, d_back)
                    p10 = _face_pt(fr, au1, y_hi, d_back)
                    p11 = _face_pt(fr, au1, y_lo, d_front)
                    p01 = _face_pt(fr, au0, y_lo, d_front)
                    _emit_world_quad(sc, p00, p10, p11, p01, amat, uv_scale=0.6, desired_n=(fr["nx"] * 0.6, 1.0, fr["nz"] * 0.6))
                    vh = 0.20
                    v01 = (p01[0], p01[1] - vh, p01[2])
                    v11 = (p11[0], p11[1] - vh, p11[2])
                    _emit_world_quad(sc, p01, p11, v11, v01, amat, uv_scale=0.6, desired_n=(fr["nx"], 0.0, fr["nz"]))
                    for us, sgn in ((au0, -1.0), (au1, 1.0)):
                        s0 = _face_pt(fr, us, y_hi, d_back)
                        s1 = _face_pt(fr, us, y_lo, d_front)
                        s2 = (s1[0], s1[1] - vh, s1[2])
                        _emit_world_tri(sc, s0, s1, s2, amat, uv_scale=0.6, desired_n=(fr["ux"] * sgn, 0.0, fr["uz"] * sgn))

            # Recessed sandstone entrance portal for named hero shops
            y_door1 = min(y_plinth + 2.36, y_glass1 - 0.08)
            if shop_spec is not None and shop_clear_fas and floor_h >= 2.85 and (u_s1 - u_s0) >= 4.5 and (y_door1 - y_plinth) >= 1.85:
                u_dc = u_s0 + 1.55
                hw_d = 0.70
                u_d0, u_d1 = u_dc - hw_d, u_dc + hw_d
                _emit_face_box(sc, fr, u_d0 - 0.30, u_d0, y_plinth + 0.02, y_door1, 0.0, 0.28, "SandstoneTrimDE", uv_scale=0.5)
                _emit_face_box(sc, fr, u_d1, u_d1 + 0.30, y_plinth + 0.02, y_door1, 0.0, 0.28, "SandstoneTrimDE", uv_scale=0.5)
                _emit_face_box(sc, fr, u_d0 - 0.38, u_d1 + 0.38, y_door1, y_door1 + 0.22, 0.0, 0.32, "SandstoneTrimDE", uv_scale=0.5)
                _emit_face_box(sc, fr, u_d0 - 0.35, u_d1 + 0.35, y_plinth - 0.12, y_plinth + 0.04, 0.0, 0.38, "granite_de", uv_scale=0.5)
                _emit_quad(sc, fr, u_d0, u_d1, y_plinth + 0.04, y_door1 - 0.02, 0.030, "BelfryDarkDE")
                leaf_w = hw_d - 0.10
                _emit_quad(sc, fr, u_dc - leaf_w - 0.01, u_dc - 0.02, y_plinth + 0.06, y_door1 - 0.12, 0.055, "TimberDarkDE")
                _emit_quad(sc, fr, u_dc + 0.02, u_dc + leaf_w + 0.01, y_plinth + 0.06, y_door1 - 0.12, 0.055, "TimberDarkDE")
                y_fl0 = y_door1 - 0.70
                y_fl1 = y_door1 - 0.11
                if y_fl1 - y_fl0 > 0.25:
                    _emit_quad(sc, fr, u_d0 + 0.08, u_d1 - 0.08, y_fl0, y_fl1, 0.048, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
                _emit_quad(sc, fr, u_dc - 0.04, u_dc + 0.04, y_plinth + 0.06, y_door1 - 0.12, 0.060, "DarkMetalFrameDE")
                _emit_quad(sc, fr, u_dc - 0.22, u_dc - 0.16, y_plinth + 0.95, y_plinth + 1.22, 0.068, "GoldFinialWireDE")
            start_fl = 1

        # Upper floor windows on all 4 facades (front, sides, rear courtyard)
        for fl in range(start_fl, n_floors_win):
            y_bot = y_plinth + fl * floor_h + max(0.65, (floor_h - win_h) * 0.42)
            if y_bot + win_h > y_top - 0.25:
                y_bot = max(y_plinth + 0.2, y_top - 0.25 - win_h)
            for bi in range(bays):
                uc = (bi + 0.5) * bw
                u0, u1 = uc - ww * 0.5, uc + ww * 0.5
                _emit_quad(sc, fr, u0, u1, y_bot, y_bot + win_h, 0.035, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
                _emit_quad(sc, fr, uc - 0.035, uc + 0.035, y_bot, y_bot + win_h, 0.045, frame_mat)
                if not lite:
                    _emit_quad(sc, fr, u0 - 0.05, u1 + 0.05, y_bot - 0.09, y_bot - 0.01, 0.085, frame_mat)

        if hero_style and ei == longest_ei and floors >= 3 and btype in ("apartments", "residential", "yes") and bays >= 3 and not is_shop_face and _face_projection_clear(sc, fr, L, 1.15):
            balc_bays = [bays // 2] if bays < 5 else [1, bays - 2]
            for bi in balc_bays:
                uc = (bi + 0.5) * bw
                for fl in range(1, min(floors, 4)):
                    y_fl = y_plinth + fl * floor_h
                    _emit_quad(sc, fr, uc - 1.05, uc + 1.05, y_fl - 0.14, y_fl + 0.04, 0.85, "plinth_dark_de")
                    _emit_quad(sc, fr, uc - 1.0, uc + 1.0, y_fl + 0.04, y_fl + 0.98, 0.83, "DarkMetalFrameDE")

    # ---- Roof accent: aligned multi-chimney / rooftop HVAC ----
    cx_b, cz_b = metrics["cx"], metrics["cz"]
    if roof in ("gable", "hip") and area >= 75.0:
        top_y = y_top + roof_allowance * 0.68
        # Align chimneys with building primary yaw and place 1 or 2 along the roof ridge
        e0 = (corners[1][0] - corners[0][0], corners[1][1] - corners[0][1])
        e1 = (corners[2][0] - corners[1][0], corners[2][1] - corners[1][1])
        if math.hypot(*e0) >= math.hypot(*e1):
            ryaw = math.atan2(e0[1], e0[0])
            rlen = math.hypot(*e0)
        else:
            ryaw = math.atan2(e1[1], e1[0])
            rlen = math.hypot(*e1)
        ch_mat = "brick_red_de" if _bhash(bld.get("id", str(idx)) + "c") % 3 != 0 else "plaster_warm_de"
        if area >= 130.0 and rlen >= 11.0:
            for off in (-rlen * 0.22, rlen * 0.22):
                _add_box_local_rot(sc, cx_b + off * math.cos(ryaw), top_y + 0.58, cz_b + off * math.sin(ryaw), 0.72, 1.40, 0.78, ryaw, ch_mat, uv_scale=0.5)
        else:
            _add_box_local_rot(sc, cx_b, top_y + 0.55, cz_b, 0.74, 1.35, 0.76, ryaw, ch_mat, uv_scale=0.5)
    elif roof == "flat" and area >= 260.0:
        top_y = y_top + 0.25
        _add_box_local_rot(sc, cx_b + 0.8, top_y + 0.55, cz_b - 0.5, 2.2, 1.1, 1.5, 0.0, "concrete_conc", uv_scale=0.5)
        if area >= 480.0:
            _add_box_local_rot(sc, cx_b - 1.4, top_y + 0.42, cz_b + 0.9, 1.5, 0.85, 1.2, 0.0, "DarkMetalFrameDE", uv_scale=0.5)

    # ---- Cycle 4/5: crisp sandstone Gruenderzeit round-arch Torbogen on clear street/square face ----
    if archway and not tiny and corners_override is None:
        _bid_a = str(bld.get("id", ""))
        _spec_a = _C5_ARCH_SPEC.get(_bid_a)
        pick_ei = None
        if _spec_a is not None:
            snx, snz = _spec_a["n"]
            best_a = None
            for ei in edge_ids:
                fr = bld_obj.faces[str(ei)]
                L = float(fr["L"])
                if L < 9.0 or ei == shop_face_ei:
                    continue
                if not _face_projection_clear(sc, fr, L, 0.55):
                    continue
                dot = fr["nx"] * snx + fr["nz"] * snz
                if best_a is None or dot > best_a[0]:
                    best_a = (dot, ei)
            if best_a is not None and best_a[0] > 0.80:
                pick_ei = best_a[1]
        if pick_ei is None:
            cand_a = []
            for ei in edge_ids:
                fr = bld_obj.faces[str(ei)]
                L = float(fr["L"])
                if L >= 9.5 and ei != shop_face_ei and not _is_face_party_wall(_pid, fr):
                    if _face_projection_clear(sc, fr, L, 0.55):
                        p_m = _face_pt(fr, 0.5 * L, y_plinth + 1.0, 0.0)
                        dot = (4385.0 - p_m[0]) * fr["nx"] + (-7081.0 - p_m[2]) * fr["nz"]
                        cand_a.append((dot, L, ei))
            if cand_a:
                cand_a.sort(key=lambda t: (t[0] + t[1] * 6.0), reverse=True)
                def _open_depth(fr_c, L_c):
                    for d in (10.0, 9.0, 8.0, 7.0, 6.0, 5.0, 4.0):
                        if _face_projection_clear(sc, fr_c, L_c, d):
                            return d
                    return 0.0
                scored_a = []
                for _ca in cand_a:
                    _fr_c = bld_obj.faces[str(_ca[2])]
                    _L_c = float(_fr_c["L"])
                    scored_a.append((_open_depth(_fr_c, _L_c), _ca[0], _L_c, _ca[2]))
                scored_a.sort(reverse=True)
                open_c = [c for c in scored_a if c[0] >= 4.0]
                pick_a = open_c[0] if open_c else scored_a[0]
                pick_ei = pick_a[3]
        if pick_ei is not None:
            fr_a = bld_obj.faces[str(pick_ei)]
            L_a = float(fr_a["L"])
            uc_a = L_a * 0.5
            _aw = float(_spec_a["arch_w"]) if _spec_a is not None else 3.0
            _sh = float(_spec_a["spring_h"]) if _spec_a is not None else 2.55
            _aw = min(_aw, max(1.9, L_a - 1.6))
            _add_archway_portal(sc, fr_a, uc_a, y_plinth, arch_w=_aw, spring_h=_sh)

    if turret is not None:
        _tur_list = turret if isinstance(turret, list) else [turret]
        for _tr in _tur_list:
            _add_corner_turret(sc, _tr[0], _tr[1], _tr[2], y_plinth, floor_h, floors, y_top, _tr[3], flat_roof=(roof == "flat"))

    # ---- Cycle 3 non-hero richness (0 extra textures): cornices, dormers, flower-box balconies ----
    _pfb0 = c5_face if c5_face is not None else (_C5_PLAZA_FACES.get(_bid_full) if (corners_override is None and party_self_id is None) else None)
    if not ornate:
        if suppress_extras or tiny or area < 55.0 or floors < 2:
            return
        # Find primary clear non-party street face
        clear_nonparty = []
        for ei in edge_ids:
            fr = bld_obj.faces[str(ei)]
            L = float(fr["L"])
            if L >= 5.5 and ei != shop_face_ei and not _is_face_party_wall(_pid, fr):
                if _face_projection_clear(sc, fr, L, 0.85):
                    clear_nonparty.append(ei)
        if not clear_nonparty:
            return
        p_ei = max(clear_nonparty, key=lambda k: float(bld_obj.faces[str(k)]["L"]))
        p_fr = bld_obj.faces[str(p_ei)]
        p_L = float(p_fr["L"])
        p_bays = bays_by_ei[p_ei]
        p_bw = p_L / float(p_bays)
        bh2 = _bhash(bld.get("id", str(idx)) + "nh")
        # 1) Subtle sandstone top cornice on taller non-hero blocks
        if floors >= 3 and area >= 95.0 and bh2 % 2 == 0:
            _emit_face_box(sc, p_fr, -0.05, p_L + 0.05, y_top - 0.24, y_top + 0.04, 0.0, 0.28, "SandstoneTrimDE", uv_scale=0.5)
        # 2) Steep roof dormer rhythm on ~45% of pitched non-hero roofs (budget-aware)
        if roof in ("gable", "hip") and bld_obj.roof in ("gable", "hip") and area >= 70.0 and p_L >= 8.0 and bh2 % 2 == 1:
            n_dorm = 2 if p_L >= 14.5 and p_bays >= 4 else 1
            d_bays = [0, p_bays - 1] if n_dorm == 2 else [p_bays // 2]
            y_d0 = y_top - 0.10
            y_d1 = y_top + min(1.38, max(0.95, float(bld_obj.roof_h) * 0.54))
            for bi in d_bays:
                uc = (bi + 0.5) * p_bw
                _emit_dormer(sc, p_fr, uc, y_d0, y_d1, wall_mat, roof_mat, frame_mat, p_fr["ux"], p_fr["uz"])
        # 3) Flower-box balcony accent on ~30% of residential upper floors
        if floors >= 3 and area >= 85.0 and btype in ("apartments", "residential", "yes") and p_bays >= 3 and bh2 % 3 == 0:
            bi = p_bays // 2
            uc = (bi + 0.5) * p_bw
            fl_b = 1
            y_fl = y_plinth + fl_b * floor_h
            if _face_projection_clear(sc, p_fr, p_L, 1.0):
                _emit_quad(sc, p_fr, uc - 0.95, uc + 0.95, y_fl - 0.14, y_fl + 0.03, 0.78, "plinth_dark_de")
                _emit_quad(sc, p_fr, uc - 0.92, uc + 0.92, y_fl + 0.03, y_fl + 0.86, 0.75, "DarkMetalFrameDE")
                fmat = "FlowerRedDE" if bh2 % 2 == 0 else "FlowerGreenDE"
                _emit_quad(sc, p_fr, uc - 0.84, uc + 0.84, y_fl + 0.88, y_fl + 1.12, 0.76, fmat)
        # Cycle 5: lightweight Bebelplatz-facing facade enrichment (stringcourses, stone sills/lintels, dual balconies)
        if _pfb0 is not None:
            best_f = None
            for ei in edge_ids:
                fr = bld_obj.faces[str(ei)]
                L = float(fr["L"])
                if L < 7.0 or ei == shop_face_ei or _is_face_party_wall(_pid, fr):
                    continue
                if not _face_projection_clear(sc, fr, L, 1.35):
                    continue
                dd = fr["nx"] * _pfb0[0] + fr["nz"] * _pfb0[1]
                if dd > 0.72 and (best_f is None or dd > best_f[0]):
                    best_f = (dd, ei)
            if best_f is not None:
                fr = bld_obj.faces[str(best_f[1])]
                L = float(fr["L"])
                bays = bays_by_ei[best_f[1]]
                bw = L / float(bays)
                wh_o = min(1.45, floor_h - 1.25)
                _emit_face_box(sc, fr, -0.04, L + 0.04, y_plinth + floor_h - 0.17, y_plinth + floor_h + 0.17, 0.0, 0.24, "SandstoneTrimDE", uv_scale=0.5)
                _emit_face_box(sc, fr, -0.08, L + 0.08, y_top - 0.32, y_top + 0.04, 0.0, 0.36, "SandstoneTrimDE", uv_scale=0.5)
                if floors >= 4:
                    yb2 = y_plinth + 2.0 * floor_h
                    if yb2 + 0.14 < y_top - 0.5:
                        _emit_face_box(sc, fr, -0.02, L + 0.02, yb2 - 0.10, yb2 + 0.12, 0.0, 0.19, "SandstoneTrimDE", uv_scale=0.5)
                for fl in range(1, min(floors, 4)):
                    yb = y_plinth + fl * floor_h + max(0.65, (floor_h - wh_o) * 0.42)
                    if yb + wh_o > y_top - 0.25:
                        yb = max(y_plinth + 0.2, y_top - 0.25 - wh_o)
                    for bi in range(bays):
                        if bi % 2 == 1:
                            continue
                        uc_w = (bi + 0.5) * bw
                        ww_o = min(bw * 0.24, 0.68)
                        _emit_face_box(sc, fr, uc_w - ww_o - 0.10, uc_w + ww_o + 0.10, yb - 0.12, yb - 0.01, 0.0, 0.15, "SandstoneTrimDE", uv_scale=0.5)
                if floors >= 3 and bays >= 3:
                    for bi in [bays // 2]:
                        uc_b = (bi + 0.5) * bw
                        for fl in (1,):
                            if fl >= floors:
                                continue
                            y_fl = y_plinth + fl * floor_h
                            _emit_face_box(sc, fr, uc_b - 1.10, uc_b + 1.10, y_fl - 0.15, y_fl + 0.04, 0.0, 0.82, "SandstoneTrimDE", uv_scale=0.5)
                            _emit_face_box(sc, fr, uc_b - 1.03, uc_b + 1.03, y_fl + 0.04, y_fl + 0.98, 0.74, 0.79, "DarkMetalFrameDE", uv_scale=0.5)
                            fmat_b = "FlowerRedDE" if (bi + fl) % 2 == 0 else "FlowerGreenDE"
                            _emit_face_box(sc, fr, uc_b - 0.88, uc_b + 0.88, y_fl + 0.99, y_fl + 1.20, 0.75, 0.87, fmat_b, uv_scale=0.5)
        return
    orn_faces = []
    _pfb = c5_face if c5_face is not None else (_C5_PLAZA_FACES.get(_bid_full) if (corners_override is None and party_self_id is None) else None)
    for ei in edge_ids:
        fr = bld_obj.faces[str(ei)]
        L = float(fr["L"])
        if L >= 7.0 and _face_projection_clear(sc, fr, L, 1.35) and not _is_face_party_wall(_pid, fr):
            orn_faces.append(ei)
    if _pfb is not None:
        _pf_dot = []
        for ei in orn_faces:
            fr = bld_obj.faces[str(ei)]
            _dd = fr["nx"] * _pfb[0] + fr["nz"] * _pfb[1]
            if _dd > 0.72:
                _pf_dot.append((_dd, float(fr["L"]), ei))
        _pf_dot.sort(reverse=True)
        orn_faces = [e for _d, _l, e in _pf_dot[:2]] or orn_faces
    orn_faces = sorted(orn_faces, key=lambda k: float(bld_obj.faces[str(k)]["L"]), reverse=True)[:2]
    if not orn_faces:
        return
    win_h_o = min(1.45, floor_h - 1.25)

    def _win_y_bot(fl_idx: int) -> float:
        yb = y_plinth + fl_idx * floor_h + max(0.65, (floor_h - win_h_o) * 0.42)
        if yb + win_h_o > y_top - 0.25:
            yb = max(y_plinth + 0.2, y_top - 0.25 - win_h_o)
        return yb

    for ei in orn_faces:
        fr = bld_obj.faces[str(ei)]
        L = float(fr["L"])
        bays = bays_by_ei[ei]
        bw = L / float(bays)
        ux, uz = fr["ux"], fr["uz"]

        # 1) Sandstone stringcourse + top cornice bands (Cycle 5: extra mid-floor band + window lintel/sill accents on Bebelplatz-facing faces)
        _emit_face_box(sc, fr, -0.04, L + 0.04, y_plinth + floor_h - 0.17, y_plinth + floor_h + 0.17, 0.0, 0.24, "SandstoneTrimDE", uv_scale=0.5)
        _emit_face_box(sc, fr, -0.08, L + 0.08, y_top - 0.34, y_top + 0.04, 0.0, 0.40, "SandstoneTrimDE", uv_scale=0.5)
        if floors >= 4:
            yb2 = y_plinth + 2.0 * floor_h
            if yb2 + 0.14 < y_top - 0.5:
                _emit_face_box(sc, fr, -0.02, L + 0.02, yb2 - 0.11, yb2 + 0.13, 0.0, 0.20, "SandstoneTrimDE", uv_scale=0.5)
        if floors >= 5:
            yb3 = y_plinth + 3.0 * floor_h
            if yb3 + 0.14 < y_top - 0.5:
                _emit_face_box(sc, fr, -0.02, L + 0.02, yb3 - 0.10, yb3 + 0.12, 0.0, 0.18, "SandstoneTrimDE", uv_scale=0.5)
        if _pfb is not None:
            # carved sandstone window surrounds & balcony stack on the Bebelplatz-facing primary facade
            for fl in range(1, floors):
                yb = _win_y_bot(fl) if fl > 0 else (y_plinth + max(0.62, (floor_h - win_h_o) * 0.40))
                for bi in range(bays):
                    uc_w = (bi + 0.5) * bw
                    u0_w, u1_w = uc_w - min(bw * 0.24, 0.68), uc_w + min(bw * 0.24, 0.68)
                    _emit_face_box(sc, fr, u0_w - 0.10, u1_w + 0.10, yb - 0.12, yb - 0.01, 0.0, 0.15, "SandstoneTrimDE", uv_scale=0.5)
            # two elegant wrought-iron balconies with stone corbels & flower boxes
            if floors >= 3 and bays >= 3:
                for bi in [bays // 2]:
                    uc_b = (bi + 0.5) * bw
                    for fl in (1,):
                        if fl >= floors:
                            continue
                        y_fl = y_plinth + fl * floor_h
                        _emit_face_box(sc, fr, uc_b - 1.12, uc_b + 1.12, y_fl - 0.16, y_fl + 0.05, 0.0, 0.84, "SandstoneTrimDE", uv_scale=0.5)
                        _emit_face_box(sc, fr, uc_b - 1.04, uc_b + 1.04, y_fl + 0.05, y_fl + 1.02, 0.76, 0.81, "DarkMetalFrameDE", uv_scale=0.5)
                        fmat_b = "FlowerRedDE" if (bi + fl) % 2 == 0 else "FlowerGreenDE"
                        _emit_face_box(sc, fr, uc_b - 0.88, uc_b + 0.88, y_fl + 1.03, y_fl + 1.24, 0.77, 0.90, fmat_b, uv_scale=0.5)

        # 2) 3D Erker bay projections (full height of upper floors) — skip overly busy corner/plaza faces to keep GLB budget]
        erk_bays = []
        y0_e = y_plinth + floor_h + 0.55
        y1_e = y_top - 0.48
        if (not corners_override) and floors >= 3 and (y1_e - y0_e) >= 1.7 and _pfb is None:
            if L >= 14.0 and bays >= 4:
                cand = [(bays - 2), 1]
                erk_bays = []
                for cb in cand:
                    if cb not in erk_bays:
                        erk_bays.append(cb)
            else:
                erk_bays = [bays // 2]
            for bi in erk_bays:
                uc = (bi + 0.5) * bw
                ew = min(1.05, bw * 0.36)
                if ew < 0.52:
                    continue
                u0_e, u1_e = uc - ew, uc + ew
                _emit_face_box(sc, fr, u0_e, u1_e, y0_e, y1_e, 0.0, 0.62, wall_mat, uv_scale=0.5)
                _emit_face_box(sc, fr, u0_e - 0.07, u1_e + 0.07, y1_e, y1_e + 0.18, 0.0, 0.72, "SandstoneTrimDE", uv_scale=0.5)
                _emit_face_box(sc, fr, u0_e - 0.05, u1_e + 0.05, y0_e - 0.20, y0_e, 0.0, 0.68, "SandstoneTrimDE", uv_scale=0.5)
                for fl in range(1, floors):
                    yb = _win_y_bot(fl)
                    if yb < y0_e - 0.05 or yb + win_h_o > y1_e + 0.08:
                        continue
                    ww_e0, ww_e1 = u0_e + 0.18, u1_e - 0.18
                    wh_e = min(win_h_o, y1_e - yb - 0.04)
                    _emit_quad(sc, fr, ww_e0, ww_e1, yb, yb + wh_e, 0.655, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
                    _emit_quad(sc, fr, uc - 0.035, uc + 0.035, yb, yb + wh_e, 0.665, frame_mat)
                    _emit_quad(sc, fr, ww_e0 - 0.06, ww_e1 + 0.06, yb - 0.06, yb + 0.01, 0.695, "SandstoneTrimDE")

        # 3) Steep mansard dormers on pitched hero roofs
        if roof in ("gable", "hip") and bld_obj.roof in ("gable", "hip") and floors >= 2:
            avail = [b for b in range(bays) if b not in set(erk_bays)]
            if not avail:
                avail = list(range(bays))
            n_dorm = 1 if L < 13.0 else 2
            if n_dorm == 1 or len(avail) < 2:
                dorm_bays = [avail[len(avail) // 2]]
            else:
                dorm_bays = [avail[0], avail[-1]]
            dw = 0.60
            y_d0 = y_top - 0.10
            y_d1 = y_top + min(1.45, max(1.0, float(bld_obj.roof_h) * 0.55))
            for bi in dorm_bays:
                uc = (bi + 0.5) * bw
                _emit_face_box(sc, fr, uc - dw, uc + dw, y_d0, y_d1, -0.18, 1.02, wall_mat, uv_scale=0.5)
                yw0 = y_d0 + 0.48
                yw1 = y_d1 - 0.22
                if yw1 - yw0 > 0.3:
                    _emit_quad(sc, fr, uc - 0.33, uc + 0.33, yw0, yw1, 1.035, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
                    _emit_quad(sc, fr, uc - 0.035, uc + 0.035, yw0, yw1, 1.045, frame_mat)
                    _emit_quad(sc, fr, uc - 0.40, uc + 0.40, yw0 - 0.07, yw0 + 0.01, 1.060, "SandstoneTrimDE")
                # dormer pitched roof cap (front slope + back slope + gable sides)
                yr = y_d1 + 0.44
                d_fr, d_rd, d_bk = 1.12, 0.45, -0.18
                y_eave_d = y_d1 + 0.02
                hw_c = dw + 0.10
                f0 = _face_pt(fr, uc - hw_c, y_eave_d, d_fr)
                f1 = _face_pt(fr, uc + hw_c, y_eave_d, d_fr)
                r0 = _face_pt(fr, uc - hw_c, yr, d_rd)
                r1 = _face_pt(fr, uc + hw_c, yr, d_rd)
                b0 = _face_pt(fr, uc - hw_c, y_eave_d, d_bk)
                b1 = _face_pt(fr, uc + hw_c, y_eave_d, d_bk)
                _emit_world_quad(sc, f0, f1, r1, r0, roof_mat, uv_scale=0.5, desired_n=(fr["nx"] * 0.6, 1.0, fr["nz"] * 0.6))
                _emit_world_quad(sc, b0, b1, r1, r0, roof_mat, uv_scale=0.5, desired_n=(-fr["nx"] * 0.6, 1.0, -fr["nz"] * 0.6))
                for us, sgn in ((uc - hw_c, -1.0), (uc + hw_c, 1.0)):
                    p_a = _face_pt(fr, us, y_eave_d, d_fr)
                    p_b = _face_pt(fr, us, yr, d_rd)
                    p_c = _face_pt(fr, us, y_eave_d, d_bk)
                    _emit_world_tri(sc, p_a, p_b, p_c, wall_mat, uv_scale=0.5, desired_n=(ux * sgn, 0.0, uz * sgn))


# ==============================================================================
# Hero 1: Bebelplatz / August-Bebel-Platz plaza, kiosk, tram stop & catenary
# ==============================================================================

def _c5_emit_mesh_quad(sc: MapScene, pts_w, mat: str, uv_scale: float = 0.16, smooth: bool = False) -> None:
    """Emit a free quad with shared corner verts only if caller builds manually; here computes correct upward/outward winding."""
    # local points
    lp = [sc.to_local(*p) for p in pts_w]
    # check normal z / outward; caller passes proper ordering expectation via desired? default force upward-ish check by first 3 pts
    e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
    e2 = (lp[2][0] - lp[0][0], lp[2][1] - lp[0][1], lp[2][2] - lp[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    if nz < 0.0:
        lp = [lp[0], lp[3], lp[2], lp[1]]
        pts_w = [pts_w[0], pts_w[3], pts_w[2], pts_w[1]]
    idxs = [sc.mesh.add_vert(*p) for p in lp]
    uvs = [(float(p[0]) * uv_scale, float(p[2]) * uv_scale) for p in pts_w]
    sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=smooth)


def _c5_floor_poly(sc: MapScene, poly: list[tuple[float, float]], mat: str, lift: float, uv_scale: float,
                   scales=(0.24, 0.48, 0.70, 0.87, 1.0)) -> None:
    """Terrain-conforming radial ring paving (star-shaped polygon about centroid) with planar meter UVs and buried outer skirt."""
    n0 = len(poly)
    cx = sum(p[0] for p in poly) / n0
    cz = sum(p[1] for p in poly) / n0
    closed = list(poly) + [poly[0]]
    dense = _densify_poly(closed, 6.0)
    if math.hypot(dense[0][0] - dense[-1][0], dense[0][1] - dense[-1][1]) < 0.25:
        dense = dense[:-1]
    # ensure outer boundary clear of asphalt by nudging toward centroid
    bpts = []
    for px, pz in dense:
        qx, qz = px, pz
        for _ in range(8):
            if not sc.is_asphalt(qx, qz):
                break
            qx = cx + (qx - cx) * 0.985
            qz = cz + (qz - cz) * 0.985
        bpts.append((qx, qz))
    nb = len(bpts)
    ring_verts = []
    ring_world = []
    for s in scales:
        rw = [(cx + (bx - cx) * s, cz + (bz - cz) * s) for bx, bz in bpts]
        rv = []
        for wx, wz in rw:
            wy = float(sc.ground_y(wx, wz)) + lift
            lx, ly, lz = sc.to_local(wx, wy, wz)
            rv.append((sc.mesh.add_vert(lx, ly, lz), wx, wz, wy))
        ring_verts.append(rv)
        ring_world.append(rw)

    def add_tri(a, b, c):
        (ia, ax, az, ay), (ib, bx, bz, by), (ic, cxw, czw, cy) = a, b, c
        pa = sc.to_local(ax, ay, az); pb = sc.to_local(bx, by, bz); pc = sc.to_local(cxw, cy, czw)
        e1 = (pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2])
        e2 = (pc[0] - pa[0], pc[1] - pa[1], pc[2] - pa[2])
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        if nz < 0.0:
            ib, ic = ic, ib; bx, bz, by, cxw, czw, cy = cxw, czw, cy, bx, bz, by
        sc.mesh.add_face((ia, ib, ic), mat, uvs=[(ax * uv_scale, az * uv_scale), (bx * uv_scale, bz * uv_scale), (cxw * uv_scale, czw * uv_scale)], smooth=False)

    # centre fan
    cy0 = float(sc.ground_y(cx, cz)) + lift
    lx, ly, lz = sc.to_local(cx, cy0, cz)
    cvert = (sc.mesh.add_vert(lx, ly, lz), cx, cz, cy0)
    r0 = ring_verts[0]
    for i in range(nb):
        j = (i + 1) % nb
        add_tri(cvert, r0[i], r0[j])
    for k in range(len(ring_verts) - 1):
        ra = ring_verts[k]; rb = ring_verts[k + 1]
        for i in range(nb):
            j = (i + 1) % nb
            add_tri(ra[i], rb[i], rb[j])
            add_tri(ra[i], rb[j], ra[j])
    # buried outer skirt
    ro = ring_verts[-1]
    rb_idx = []
    for (vi, wx, wz, wy), in [(v,) for v in ro]:
        lx, ly, lz = sc.to_local(wx, wy - 1.35, wz)
        rb_idx.append((sc.mesh.add_vert(lx, ly, lz), wx, wz, wy - 1.35))
    for i in range(nb):
        j = (i + 1) % nb
        a_t, a_wx, a_wz, a_y = ro[i]; b_t, b_wx, b_wz, b_y = ro[j]
        a_b, _, _, _ = rb_idx[i]; b_b, _, _, _ = rb_idx[j]
        _c5_emit_mesh_quad_skirt(sc, (a_t, b_t, b_b, a_b), "cobble_cool_de", uv_scale=0.18)


def _c5_emit_mesh_quad_skirt(sc: MapScene, idx4, mat: str, uv_scale: float = 0.18) -> None:
    a_t, b_t, b_b, a_b = idx4
    sc.mesh.add_face((a_t, b_t, b_b, a_b), mat, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)


def _c5_disc_rings(sc: MapScene, cx: float, cz: float, radii: list[float], mat: str, lift: float, uv_scale: float, segs: int = 28) -> None:
    """Terrain-conforming multi-ring circular inlay (planar UVs; no radial-stretched cap)."""
    rings = []
    for r in radii:
        ring = []
        if r <= 1e-6:
            wy = float(sc.ground_y(cx, cz)) + lift
            lx, ly, lz = sc.to_local(cx, wy, cz)
            ring.append((sc.mesh.add_vert(lx, ly, lz), cx, cz, wy))
        else:
            for k in range(segs):
                a = 2.0 * math.pi * k / segs
                wx = cx + math.cos(a) * r
                wz = cz + math.sin(a) * r
                wy = float(sc.ground_y(wx, wz)) + lift
                lx, ly, lz = sc.to_local(wx, wy, wz)
                ring.append((sc.mesh.add_vert(lx, ly, lz), wx, wz, wy))
        rings.append(ring)

    def add_tri(a, b, c):
        (ia, ax, az, ay), (ib, bx, bz, by), (ic, cxw, czw, cy) = a, b, c
        pa = sc.to_local(ax, ay, az); pb = sc.to_local(bx, by, bz); pc = sc.to_local(cxw, cy, czw)
        e1 = (pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2])
        e2 = (pc[0] - pa[0], pc[1] - pa[1], pc[2] - pa[2])
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        if nz < 0.0:
            ib, ic = ic, ib; bx, bz, by, cxw, czw, cy = cxw, czw, cy, bx, bz, by
        sc.mesh.add_face((ia, ib, ic), mat, uvs=[(ax * uv_scale, az * uv_scale), (bx * uv_scale, bz * uv_scale), (cxw * uv_scale, czw * uv_scale)], smooth=False)

    for ri in range(len(rings) - 1):
        ra = rings[ri]; rb = rings[ri + 1]
        if len(ra) == 1:
            c = ra[0]
            for k in range(segs):
                add_tri(c, rb[k], rb[(k + 1) % segs])
        else:
            for k in range(segs):
                j = (k + 1) % segs
                add_tri(ra[k], rb[k], rb[j])
                add_tri(ra[k], rb[j], ra[j])


def _add_c5_festoon_pole(sc: MapScene, px: float, pz: float, height: float = 4.35) -> tuple[float, float, float] | None:
    if not _clear_of_asphalt(sc, px, pz, pad=0.40):
        return None
    gy = float(sc.ground_y(px, pz))
    lx, ly, lz = sc.to_local(px, gy, pz)
    # concrete socket + cast-iron base collar
    sc.mesh.add_cylinder_world(lx, ly, lz - 0.35, lz + 0.16, 0.16, "concrete_conc", segs=6, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, lz + 0.14, lz + 0.48, 0.095, "DarkMetalFrameDE", segs=6, cap_top=False)
    # slim cast-iron shaft
    sc.mesh.add_cylinder_world(lx, ly, lz + 0.10, lz + height, 0.052, "DarkMetalFrameDE", segs=5, cap_top=False)
    # decorative finial sphere + top eye
    sc.mesh.add_cylinder_world(lx, ly, lz + height - 0.04, lz + height + 0.14, 0.085, "GoldFinialWireDE", segs=6, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, lz + height + 0.14, lz + height + 0.26, 0.028, "DarkMetalFrameDE", segs=6, cap_top=True)
    return (px, gy + height, pz)


def _add_c5_festoon_span(sc: MapScene, A: tuple[float, float, float], B: tuple[float, float, float], n_seg: int = 5, sag: float = 0.45, bulbs: int = 2) -> None:
    pts = []
    for i in range(n_seg + 1):
        t = i / float(n_seg)
        wx = A[0] + (B[0] - A[0]) * t
        wz = A[2] + (B[2] - A[2]) * t
        wy = A[1] + (B[1] - A[1]) * t - sag * 4.0 * t * (1.0 - t)
        pts.append((wx, wy, wz))
    # double-sided slim hanging cable ribbon (shared verts)
    for side in (1.0, -1.0):
        rows_t = []
        rows_b = []
        for (wx, wy, wz) in pts:
            rows_t.append(sc.mesh.add_vert(*sc.to_local(wx, wy + 0.016, wz)))
            rows_b.append(sc.mesh.add_vert(*sc.to_local(wx, wy - 0.016, wz)))
        # vertical ribbon plane; add two opposite orientations by ordering
        if side > 0:
            for i in range(n_seg):
                sc.mesh.add_face((rows_b[i], rows_b[i + 1], rows_t[i + 1], rows_t[i]), "WireDarkDE",
                                 uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
        else:
            for i in range(n_seg):
                sc.mesh.add_face((rows_b[i + 1], rows_b[i], rows_t[i], rows_t[i + 1]), "WireDarkDE",
                                 uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
    # warm glowing bulbs (double-sided diamond quads) hanging under cable at intermediate points
    if bulbs > 0:
        for bi in range(bulbs):
            t = (bi + 1) / float(bulbs + 1)
            wx = A[0] + (B[0] - A[0]) * t
            wz = A[2] + (B[2] - A[2]) * t
            wy = A[1] + (B[1] - A[1]) * t - sag * 4.0 * t * (1.0 - t) - 0.085
            dx, dz = B[0] - A[0], B[2] - A[2]
            Lh = math.hypot(dx, dz) or 1.0
            ux, uz = dx / Lh, dz / Lh
            px_, pz_ = -uz, ux
            for axis in (0, 1):
                if axis == 0:
                    ox, oz = ux * 0.062, uz * 0.062
                else:
                    ox, oz = px_ * 0.062, pz_ * 0.062
                top = sc.to_local(wx, wy + 0.085, wz)
                bot = sc.to_local(wx, wy - 0.085, wz)
                lft = sc.to_local(wx - ox, wy, wz - oz)
                rgt = sc.to_local(wx + ox, wy, wz + oz)
                idx = [sc.mesh.add_vert(*top), sc.mesh.add_vert(*rgt), sc.mesh.add_vert(*bot), sc.mesh.add_vert(*lft)]
                sc.mesh.add_face((idx[0], idx[1], idx[2], idx[3]), "FestoonBulbDE", uvs=[(0.5, 1.0), (1.0, 0.5), (0.5, 0.0), (0.0, 0.5)], smooth=False)
                sc.mesh.add_face((idx[3], idx[2], idx[1], idx[0]), "FestoonBulbDE", uvs=[(0.5, 1.0), (0.5, 0.0), (1.0, 0.5), (0.5, 1.0)], smooth=False)


def _add_c5_litter_bin(sc: MapScene, bx: float, bz: float) -> None:
    if not _clear_of_asphalt(sc, bx, bz, pad=0.35):
        return
    gy = float(sc.ground_y(bx, bz))
    lx, ly, lz = sc.to_local(bx, gy, bz)
    # ground socket post
    sc.mesh.add_cylinder_world(lx, ly, lz - 0.25, lz + 0.74, 0.045, "DarkMetalFrameDE", segs=6, cap_top=False)
    # cylindrical dark-grey steel bin body + rim + domed cap
    sc.mesh.add_cylinder_world(lx, ly, lz + 0.66, lz + 1.15, 0.235, "DarkMetalFrameDE", segs=6, cap_top=False)
    sc.mesh.add_cylinder_world(lx, ly, lz + 1.13, lz + 1.19, 0.255, "GalvSteelDE", segs=6, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, lz + 1.19, lz + 1.24, 0.14, "DarkMetalFrameDE", segs=6, cap_top=True)



def _add_c5_cafe_set(sc: MapScene, tx: float, tz: float, base_yaw: float, has_umb: bool, umb_mat: str, variant: int) -> None:
    """Cycle 5: properly seated cafe table + two 4-legged chairs on a flat octagonal stone landing pad cut into the slope."""
    r_pad = 1.42
    ang0 = math.pi / 8.0
    pverts = []
    for k in range(8):
        a = ang0 + 2.0 * math.pi * k / 8.0
        pverts.append((tx + math.cos(a) * r_pad, tz + math.sin(a) * r_pad))
    samp = pverts + [(tx, tz)]
    for k in range(8):
        a = pverts[k]; b = pverts[(k + 1) % 8]
        samp.append(((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5))
    # ensure pad clear of asphalt
    if any(sc.is_asphalt(sx, sz) for sx, sz in pverts):
        return
    gvals = [float(sc.ground_y(sx, sz)) for sx, sz in samp]
    pad_top = max(gvals) + 0.055
    pad_bot = min(gvals) - 0.18
    # octagonal stone landing slab (top + 8 buried skirt faces, shared verts)
    top_ids = []
    bot_ids = []
    for wx, wz in pverts:
        lx, ly, lz = sc.to_local(wx, pad_top, wz)
        top_ids.append(sc.mesh.add_vert(lx, ly, lz))
        lx2, ly2, lz2 = sc.to_local(wx, pad_bot, wz)
        bot_ids.append(sc.mesh.add_vert(lx2, ly2, lz2))
    for k in range(1, 7):
        sc.mesh.add_face((top_ids[0], top_ids[k + 1], top_ids[k]), "TerraceStoneDE",
                         uvs=[(pverts[0][0] * 0.35, pverts[0][1] * 0.35),
                              (pverts[k + 1][0] * 0.35, pverts[k + 1][1] * 0.35),
                              (pverts[k][0] * 0.35, pverts[k][1] * 0.35)], smooth=False)
    for k in range(8):
        kn = (k + 1) % 8
        sc.mesh.add_face((bot_ids[kn], bot_ids[k], top_ids[k], top_ids[kn]), "TerraceStoneDE",
                         uvs=[(0.0, 0.0), (0.9, 0.0), (0.9, 0.32), (0.0, 0.32)], smooth=False)
    # table on pad_top
    lx, ly, lz = sc.to_local(tx, pad_top, tz)
    sc.mesh.add_cylinder_world(lx, ly, lz - 0.02, lz + 0.055, 0.30, "DarkMetalFrameDE", segs=6, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, lz + 0.02, lz + 0.72, 0.058, "DarkMetalFrameDE", segs=8, cap_top=False)
    sc.mesh.add_cylinder_world(lx, ly, lz + 0.72, lz + 0.77, 0.46, "CanvasCreamDE", segs=12, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, lz + 0.77, lz + 0.80, 0.075, "DarkMetalFrameDE", segs=6, cap_top=True)
    # two cafe chairs with four visible legs resting cleanly on pad_top
    for sgn in (-1, 1):
        ang = base_yaw + (0.0 if sgn > 0 else math.pi)
        ca, sa = math.cos(ang), math.sin(ang)
        txv, tzv = -sa, ca
        ccx = tx + ca * 0.82
        ccz = tz + sa * 0.82
        cyaw = -ang
        # seat
        _add_box_local_rot(sc, ccx, pad_top + 0.455, ccz, 0.42, 0.06, 0.42, cyaw, "TimberDarkDE", uv_scale=0.5)
        # backrest on outer side
        _add_box_local_rot(sc, ccx + ca * 0.195, pad_top + 0.705, ccz + sa * 0.195, 0.06, 0.49, 0.42, cyaw, "TimberDarkDE", uv_scale=0.5)
        # four slim dark-steel chair legs from pad to seat underside
        for lu in (-0.155, 0.155):
            for lv in (-0.155, 0.155):
                px_l = ccx + ca * lu + txv * lv
                pz_l = ccz + sa * lu + tzv * lv
                _add_box_local_rot(sc, px_l, pad_top + 0.215, pz_l, 0.045, 0.43, 0.045, cyaw, "DarkMetalFrameDE", uv_scale=0.5)
    if has_umb:
        sc.mesh.add_cylinder_world(lx, ly, lz - 0.03, lz + 0.10, 0.23, "DarkMetalFrameDE", segs=8, cap_top=True)
        sc.mesh.add_cylinder_world(lx, ly, lz + 0.04, lz + 2.47, 0.032, "WhiteFrameDE", segs=6, cap_top=False)
        _add_sloped_roof_pyramid(sc, tx, pad_top + 2.45, tz, 1.42, 1.42, 0.46, base_yaw + 0.35, umb_mat)
        _add_box_local_rot(sc, tx, pad_top + 2.39, tz, 2.68, 0.10, 2.68, base_yaw + 0.35, umb_mat, uv_scale=0.5)


def _add_bebelplatz_plaza(sc: MapScene, c2: dict, wires: dict) -> None:
    plaza_poly = [
        (4338.0, -7084.0), (4372.0, -7093.5), (4418.0, -7091.5), (4432.0, -7081.0),
        (4429.0, -7074.0), (4384.0, -7069.0), (4362.0, -7065.5), (4352.0, -7070.5), (4339.0, -7072.0),
    ]
    cx = sum(p[0] for p in plaza_poly) / len(plaza_poly)
    cz = sum(p[1] for p in plaza_poly) / len(plaza_poly)
    safe_poly = None
    for scale in (1.0, 0.94, 0.88, 0.82, 0.75):
        cand = [(cx + (p[0] - cx) * scale, cz + (p[1] - cz) * scale) for p in plaza_poly]
        if _corners_clear_of_asphalt(sc, cand, pad=0.30):
            safe_poly = cand
            break
    if safe_poly is None:
        safe_poly = plaza_poly[:]

    # Cycle 5: terrain-conforming radial-ring plaza paving (no flat floating fan slab or stretched cap wedge)
    _c5_floor_poly(sc, safe_poly, "block_warm_de", 0.036, 0.42, scales=(0.34, 0.67, 1.0))

    # Cycle 5: terrain-conforming cobble/granite circular medallion (planar UVs, no stretched radial cap wedges)
    mx, mz = 4385.0, -7081.0
    _c5_disc_rings(sc, mx, mz, [0.0, 1.9, 3.4], "granite_de", 0.064, 0.24, segs=16)
    _c5_disc_rings(sc, mx, mz, [3.4, 4.9, 6.36], "cobble_blue_de", 0.054, 0.24, segs=16)
    _c5_disc_rings(sc, mx, mz, [6.36, 6.55], "granite_de", 0.048, 0.28, segs=16)

    # Cycle 5b: move kiosk off the KVG tram rails (rail 883 crossed old footprint at x=4402) to clear NW plaza corner
    kx, kz = 4376.5, -7093.0
    _kyaw_t = math.radians(-12.0)
    _kco, _ksi = math.cos(_kyaw_t), math.sin(_kyaw_t)
    _kcorner_gy = [float(sc.ground_y(kx + dx * _kco - dz * _ksi, kz + dx * _ksi + dz * _kco))
                   for dx, dz in ((-3.6, -2.4), (3.6, -2.4), (3.6, 2.4), (-3.6, 2.4))]
    ky = max(_kcorner_gy) - 0.05
    kyaw = _kyaw_t
    _add_box_local_rot(sc, kx, ky + 0.15, kz, 7.2, 0.50, 4.8, kyaw, "plinth_dark_de", uv_scale=0.4)
    _add_box_local_rot(sc, kx, ky + 2.05, kz, 6.8, 3.10, 4.4, kyaw, "TimberDarkDE", uv_scale=0.5)
    _add_box_local_rot(sc, kx, ky + 2.15, kz, 6.88, 1.60, 4.48, kyaw, "THA7WindowAtlasDE", uv_scale=0.4)
    _add_box_local_rot(sc, kx, ky + 3.25, kz, 7.1, 0.75, 4.7, kyaw, "SandstoneTrimDE", uv_scale=0.4)
    _add_box_local_rot(sc, kx, ky + 1.05, kz, 7.4, 0.16, 5.0, kyaw, "TimberDarkDE", uv_scale=0.5)
    _add_box_local_rot(sc, kx, ky + 3.75, kz, 7.5, 0.30, 5.1, kyaw, "VerdigrisCopperDE", uv_scale=0.4)
    _add_sloped_roof_pyramid(sc, kx, ky + 3.9, kz, 3.65, 2.45, 1.75, kyaw, "VerdigrisCopperDE")
    _add_box_local_rot(sc, kx, ky + 3.25, kz + 2.42, 4.4, 0.58, 0.14, kyaw, "KioskGreenDE", uv_scale=0.5)
    sc.register_collision_box("bebelplatz_kiosk", "structure", kx, kz, 7.2, 4.8, -12.0, ky, 5.4)

    # Cycle 5: all 8 cafe tables + 16 chairs re-seated on flat stone landing pads with visible four legs (no step clipping)
    # Cycle 5b: all 8 terrace tables re-seated on flat landings (slope <=0.24m) clear of both tram rails, trees & stalls
    # Cycle 6: front row shifted 0.7m north to z=-7075.8 -> ~1.1m pad edge clearance from tram rail 710
    cafe_sets = [
        (4388.5, -7075.8, 0.40, False, "CanvasCreamDE"),
        (4392.5, -7075.8, 1.05, False, "CanvasCreamDE"),
        (4397.0, -7075.8, 2.05, True, "CanvasCreamDE"),
        (4401.5, -7075.8, 0.15, False, "CanvasCreamDE"),
        (4406.0, -7075.8, 0.75, True, "CanvasCreamDE"),
        (4388.5, -7085.0, 0.55, False, "CanvasCreamDE"),
        (4392.8, -7084.8, 1.30, True, "AwningCreamDE"),
        (4383.2, -7084.8, 0.95, False, "CanvasCreamDE"),
    ]
    for ci, (tx, tz, byaw, has_umb, umb_mat) in enumerate(cafe_sets):
        _add_c5_cafe_set(sc, tx, tz, byaw, has_umb, umb_mat, ci)

    # Cycle 5: 8 Wochenmarkt timber stalls (5 original + 3 new at S5-S7 along south-east plaza edge)
    stall_pts = [
        (4384.6, -7088.8, 8.0), (4390.2, -7088.9, 4.0), (4395.8, -7088.8, 6.0),
        (4401.4, -7088.6, 3.0), (4406.9, -7088.2, 7.0), (4412.6, -7087.6, 5.0),
        (4418.2, -7086.8, 9.0), (4423.0, -7085.5, 2.0),
    ]
    for si, (sx_s, sz_s, syaw_s) in enumerate(stall_pts):
        _add_market_stall(sc, sx_s, sz_s, syaw_s, si)

    # Cycle 5: festive overhead festoon light poles + sagging warm bulb strings across market/cafe terrace
    pole_specs = [
        (4376.5, -7087.0), (4388.5, -7091.2), (4399.5, -7090.8), (4410.5, -7090.6),
        (4420.5, -7088.8), (4426.0, -7083.5), (4415.0, -7076.0),
    ]
    tops = []
    for px, pz in pole_specs:
        tp = _add_c5_festoon_pole(sc, px, pz)
        tops.append(tp)
    spans_idx = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (2, 6), (6, 5)]
    for si, (a_i, b_i) in enumerate(spans_idx):
        if a_i < len(tops) and b_i < len(tops) and tops[a_i] is not None and tops[b_i] is not None:
            A, B = tops[a_i], tops[b_i]
            dist = math.hypot(B[0] - A[0], B[2] - A[2])
            nb = max(1, int(round(dist / 5.2)))
            _add_c5_festoon_span(sc, A, B, n_seg=4, sag=min(1.05, 0.035 * dist + 0.15), bulbs=nb)

    # Cycle 6: low granite kerb + slim iron handrail buffer between café terrace and tram track 710
    _buf_z = -7077.55
    _buf_xs = [4385.6 + 0.6 * i for i in range(39)]  # 4385.6..4408.4
    _buf_top = 0.24
    for i in range(len(_buf_xs) - 1):
        xa, xb = _buf_xs[i], _buf_xs[i + 1]
        ya = float(sc.ground_y(xa, _buf_z)) + _buf_top
        yb = float(sc.ground_y(xb, _buf_z)) + _buf_top
        ga = float(sc.ground_y(xa, _buf_z)) - 0.18
        gb = float(sc.ground_y(xb, _buf_z)) - 0.18
        pa0 = (xa, ya, _buf_z - 0.14); pb0 = (xb, yb, _buf_z - 0.14)
        pc0 = (xb, yb, _buf_z + 0.14); pd0 = (xa, ya, _buf_z + 0.14)
        _emit_world_quad(sc, pd0, pc0, pb0, pa0, "granite_de", uv_scale=0.45, desired_n=(0.0, 1.0, 0.0))
        _emit_world_quad(sc, (xa, ga, _buf_z - 0.14), (xb, gb, _buf_z - 0.14), (xb, yb, _buf_z - 0.14), (xa, ya, _buf_z - 0.14), "plinth_dark_de", uv_scale=0.45, desired_n=(0.0, 0.0, -1.0))
        _emit_world_quad(sc, (xa, ga, _buf_z + 0.14), (xb, gb, _buf_z + 0.14), (xb, yb, _buf_z + 0.14), (xa, ya, _buf_z + 0.14), "plinth_dark_de", uv_scale=0.45, desired_n=(0.0, 0.0, 1.0))
    for _bp_x in (4387.2, 4391.4, 4395.6, 4399.8, 4404.0, 4407.6):
        _bp_y = float(sc.ground_y(_bp_x, _buf_z)) + _buf_top
        _add_box_local_rot(sc, _bp_x, _bp_y + 0.44, _buf_z, 0.045, 0.88, 0.045, 0.0, "DarkMetalFrameDE", uv_scale=0.5)
    _hr_pts = [(x, float(sc.ground_y(x, _buf_z)) + _buf_top + 0.84) for x in (4387.2, 4399.8, 4407.6)]
    for (xa, ya), (xb, yb) in zip(_hr_pts, _hr_pts[1:]):
        _emit_world_quad(sc, (xa - 0.0, ya, _buf_z - 0.025), (xb, yb, _buf_z - 0.025), (xb, yb + 0.05, _buf_z - 0.025), (xa, ya + 0.05, _buf_z - 0.025), "DarkMetalFrameDE", uv_scale=0.5, desired_n=(0.0, 0.0, -1.0))
        _emit_world_quad(sc, (xa, ya, _buf_z + 0.025), (xb, yb, _buf_z + 0.025), (xb, yb + 0.05, _buf_z + 0.025), (xa, ya + 0.05, _buf_z + 0.025), "DarkMetalFrameDE", uv_scale=0.5, desired_n=(0.0, 0.0, 1.0))
        _emit_world_quad(sc, (xa, ya + 0.05, _buf_z - 0.025), (xb, yb + 0.05, _buf_z - 0.025), (xb, yb + 0.05, _buf_z + 0.025), (xa, ya + 0.05, _buf_z + 0.025), "DarkMetalFrameDE", uv_scale=0.5, desired_n=(0.0, 1.0, 0.0))
        _emit_world_quad(sc, (xa, ya, _buf_z - 0.025), (xb, yb, _buf_z - 0.025), (xb, yb, _buf_z + 0.025), (xa, ya, _buf_z + 0.025), "DarkMetalFrameDE", uv_scale=0.5, desired_n=(0.0, -1.0, 0.0))

    # Cycle 5: German steel litter bins along plaza edges
    for bx, bz in [(4379.5, -7084.5), (4411.5, -7084.0), (4426.5, -7076.0), (4374.0, -7082.0)]:
        _add_c5_litter_bin(sc, bx, bz)

    # extra hex planters near stalls/cafe
    for px, pz, pyaw in [(4378.8, -7086.8, 20.0), (4410.8, -7086.5, -15.0)]:
        if _clear_of_asphalt(sc, px, pz, pad=0.9):
            furniture_de.add_hex_concrete_planter(sc, (px, pz), yaw=math.radians(pyaw), with_shrub=True, seed=int(px) + 7, add_collider=False)


    for sx, sz, syaw in [(4354.0, -7088.5, 18.0), (4414.0, -7093.5, -8.0)]:
        if not sc.is_asphalt(sx, sz):
            sc.add_bus_shelter((sx, sz), yaw=math.radians(syaw), bays=2, style="de_glass_dark")
    for px, pz, pyaw in [(4348.0, -7086.0, 25.0), (4422.0, -7090.5, -15.0)]:
        if not sc.is_asphalt(px, pz):
            furniture_de.add_nvv_stop_pylon(sc, (px, pz), yaw=math.radians(pyaw), add_collider=False)

    # --- C2 Catenary Masts & Rail-Following Overhead Contact Wires (Bebelplatz) ---
    # Cycle 5b: middle mast moved 7m north off the new cafe terrace row (was standing between tables at 4392,-7075)
    mast_pts = [(4338.0, -7072.0), (4392.0, -7068.2), (4444.0, -7079.0)]
    safe_masts = []
    for mx_p, mz_p in mast_pts:
        sp = _safe_spot(sc, mx_p, mz_p, pad=0.9)
        if sp is None:
            continue
        mx_p, mz_p = sp
        _add_catenary_mast(sc, mx_p, mz_p, arm_len=7.0, pole_h=7.6)
        safe_masts.append((mx_p, sc.ground_y(mx_p, mz_p), mz_p))

    rails = c2.get("rails") or {}
    span0 = (wires.get("spans") or [{}])[0]
    for rail_key, widx in (("710", 0), ("883", 1)):
        pts_r = rails.get(rail_key) or []
        if len(pts_r) < 2 or not safe_masts:
            continue
        wp = []
        x_back = safe_masts[0][0]
        p0, p1 = pts_r[0], pts_r[1]
        dxr = p1[0] - p0[0]
        if abs(dxr) > 1e-3:
            t = (x_back - p0[0]) / dxr
            wp.append((x_back, p0[1] + (p1[1] - p0[1]) * t + 5.85, p0[2] + (p1[2] - p0[2]) * t))
        for p in pts_r:
            if p0[0] <= p[0] <= 4444.0:
                wp.append((float(p[0]), float(p[1]) + 5.85, float(p[2])))
        wspan = (span0.get("wires") or [])
        if widx < len(wspan) and wspan[widx]:
            ws = wspan[widx][0]
            if wp and math.hypot(ws[0] - wp[-1][0], ws[2] - wp[-1][2]) < 12.0:
                wp.append((float(ws[0]), float(ws[1]), float(ws[2])))
        if len(wp) >= 2:
            _add_wire_polyline(sc, wp, "WireDarkDE")

    # Bebelplatz linden grove + tree grates (native trees registered manually)
    tree_pts = [
        (4346.0, -7077.0, 1.15, 12.0), (4356.0, -7080.0, 1.05, 75.0),
        (4370.0, -7084.0, 1.25, 140.0), (4382.0, -7072.0, 1.10, 210.0),
        (4395.0, -7069.0, 0.98, 290.0), (4411.0, -7072.0, 1.08, 35.0),
        (4422.0, -7080.0, 1.18, 165.0),
    ]
    for tx, tz, tsc, tyaw in tree_pts:
        if sc.is_asphalt(tx, tz):
            continue
        ty = sc.ground_y(tx, tz)
        lx, ly, lz = sc.to_local(tx, ty, tz)
        sc.mesh.add_cylinder_world(lx, ly, lz - 0.08, lz + 0.05, 1.20, "DarkMetalFrameDE", segs=12, cap_top=True)

    for bx, bz, byaw in [
        (4362.0, -7075.5, 25.0), (4376.0, -7077.5, -35.0), (4392.0, -7068.5, 10.0),
        (4408.0, -7071.5, -20.0), (4421.0, -7076.0, 185.0), (4352.0, -7082.0, 70.0),
    ]:
        if not sc.is_asphalt(bx, bz):
            furniture_de.add_german_park_bench(sc, (bx, bz), yaw=math.radians(byaw), length=1.85, add_collider=False)
    for px, pz, pyaw in [(4350.0, -7071.5, 0.0), (4368.0, -7090.5, 45.0), (4416.0, -7090.0, 15.0), (4428.0, -7072.5, 0.0)]:
        if _clear_of_asphalt(sc, px, pz, pad=0.8):
            furniture_de.add_hex_concrete_planter(sc, (px, pz), yaw=math.radians(pyaw), with_shrub=True, seed=int(px), add_collider=False)
    for bx, bz in [(4342.0, -7065.5), (4360.0, -7064.5), (4376.0, -7066.5), (4428.0, -7069.5), (4434.0, -7076.0)]:
        if _clear_of_asphalt(sc, bx, bz, pad=0.5):
            furniture_de.add_stvo_bollard(sc, (bx, bz), yaw=0.0, style="drop_post", add_collider=False)
    for sx, sz, syaw, code in [(4340.0, -7068.0, 90.0, "Z205"), (4431.0, -7068.0, -90.0, "Z205")]:
        sp = _safe_spot(sc, sx, sz, pad=0.5)
        if sp is not None:
            _add_custom_stvo_sign(sc, sp[0], sp[1], yaw_rad=math.radians(syaw), code=code)
    if not sc.is_asphalt(4378.0, -7068.5):
        furniture_de.add_deutsche_post_box(sc, (4378.0, -7068.5), yaw=math.radians(15.0), add_collider=False)


# ==============================================================================
# Hero 2: Friedenskirche neo-baroque twin-spire church (Cycle 2 upgraded)
# ==============================================================================

def _tower_side_frames(tx: float, tz: float, tw: float, y_bot: float) -> list[dict]:
    y_top = y_bot + 35.0
    return [
        _face_frame((tx + tw, tz - tw), (tx - tw, tz - tw), y_bot, y_top),  # N outward (0,-1)
        _face_frame((tx - tw, tz + tw), (tx + tw, tz + tw), y_bot, y_top),  # S outward (0,+1)
        _face_frame((tx + tw, tz + tw), (tx + tw, tz - tw), y_bot, y_top),  # E outward (+1,0)
        _face_frame((tx - tw, tz - tw), (tx - tw, tz + tw), y_bot, y_top),  # W outward (-1,0)
    ]


def _add_friedenskirche_hero(sc: MapScene) -> None:
    cx, cz = 4611.5, -7109.5
    g0 = sc.ground_y(cx, cz)

    # 1. Sandstone main nave
    nave_fp = [(4596.0, -7121.0), (4627.0, -7121.0), (4627.0, -7098.0), (4596.0, -7098.0)]
    nave = sc.add_building(
        nave_fp, floors=4, floor_h=4.85, roof="flat", roof_mat="roof_slate_de",
        wall_mat="stone_wall_de", plinth_h=1.1, mask=False, collider=False,
        name="friedenskirche_nave",
    )
    for fk in ("S", "N"):
        nave.add_window_grid(fk, floors=4, bays=3, style="arched", recess=0.18, frame_mat="SandstoneTrimDE")
    for fk in ("E", "W"):
        nave.add_window_grid(fk, floors=4, bays=2, style="arched", recess=0.18, frame_mat="SandstoneTrimDE")

    for bx in (4596.5, 4606.0, 4617.0, 4626.5):
        for bz in (-7098.0, -7109.5, -7120.5):
            _add_box_world_m(sc, bx - 0.45, bx + 0.45, g0 - 1.5, g0 + 20.6, bz - 0.45, bz + 0.45, "SandstoneTrimDE", uv_scale=0.35)
    _add_box_world_m(sc, 4595.3, 4627.7, g0 + 19.6, g0 + 20.6, -7121.4, -7097.6, "SandstoneTrimDE", uv_scale=0.4)

    # 2. Steep verdigris copper-patina nave roof (properly inset hipped ridge)
    y_eave = g0 + 20.6
    y_ridge = g0 + 31.2
    xw, xe = 4594.8, 4628.2
    zn, zs = -7096.8, -7122.2
    rn_z = zn - 2.5
    rs_z = zs + 2.5
    p_wn = sc.to_local(xw, y_eave, zn); p_ws = sc.to_local(xw, y_eave, zs)
    p_rn = sc.to_local(cx, y_ridge, rn_z); p_rs = sc.to_local(cx, y_ridge, rs_z)
    p_en = sc.to_local(xe, y_eave, zn); p_es = sc.to_local(xe, y_eave, zs)
    sc.mesh.add_quad_auto_uv(p_wn, p_rn, p_rs, p_ws, "VerdigrisCopperDE", uv_scale=0.25)
    sc.mesh.add_quad_auto_uv(p_en, p_es, p_rs, p_rn, "VerdigrisCopperDE", uv_scale=0.25)
    p_wt = sc.to_local(xw, y_eave, zn); p_et = sc.to_local(xe, y_eave, zn); p_nk = sc.to_local(cx, y_ridge, rn_z)
    p_wb = sc.to_local(xw, y_eave, zs); p_eb = sc.to_local(xe, y_eave, zs); p_sk = sc.to_local(cx, y_ridge, rs_z)
    sc.mesh.add_tri_world(p_wt, p_nk, p_et, "VerdigrisCopperDE")
    sc.mesh.add_tri_world(p_wb, p_eb, p_sk, "VerdigrisCopperDE")

    # ---- C2 Nave copper roof standing seams, hip seams, ridge cresting & crosses ----
    def _roof_normal(a, b, c):
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        L = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        nx, ny, nz = nx / L, ny / L, nz / L
        if ny < 0.0:
            nx, ny, nz = -nx, -ny, -nz
        return (nx, ny, nz)

    n_west = _roof_normal((xw, y_eave, zn), (xw, y_eave, zs), (cx, y_ridge, rs_z))
    n_east = _roof_normal((xe, y_eave, zn), (xe, y_eave, zs), (cx, y_ridge, rs_z))
    n_hipn = _roof_normal((xw, y_eave, zn), (xe, y_eave, zn), (cx, y_ridge, rn_z))
    n_hips = _roof_normal((xw, y_eave, zs), (xe, y_eave, zs), (cx, y_ridge, rs_z))
    # 9 west + 9 east standing seams following the hip-retracted ridge
    for k in range(1, 10):
        zk = rn_z + (rs_z - rn_z) * (k / 10.0)
        _add_roof_rib(sc, (xw, y_eave, zk), (cx, y_ridge, zk), n_west, hw=0.045, lift=0.055)
        _add_roof_rib(sc, (xe, y_eave, zk), (cx, y_ridge, zk), n_east, hw=0.045, lift=0.055)
    # 4 seams per hip triangle
    for frac in (0.2, 0.4, 0.6, 0.8):
        bx_n = xw + (xe - xw) * frac
        _add_roof_rib(sc, (bx_n, y_eave, zn), (cx, y_ridge, rn_z), n_hipn, hw=0.045, lift=0.055)
        _add_roof_rib(sc, (bx_n, y_eave, zs), (cx, y_ridge, rs_z), n_hips, hw=0.045, lift=0.055)
    # ridge roll cap
    _add_box_world_m(sc, cx - 0.16, cx + 0.16, y_ridge - 0.02, y_ridge + 0.18, rs_z - 0.12, rn_z + 0.12, "CopperRibDE", uv_scale=0.5)
    # ridge cresting finials (12 posts with cross scrolls)
    for k in range(12):
        zk = rn_z - 0.55 + (rs_z - rn_z + 1.10) * (k + 0.5) / 12.0
        _add_box_local_rot(sc, cx, y_ridge + 0.18 + 0.26, zk, 0.055, 0.52, 0.055, 0.0, "CopperRibDE", uv_scale=0.5)
        _add_box_local_rot(sc, cx, y_ridge + 0.18 + 0.45, zk, 0.24, 0.05, 0.05, 0.0, "CopperRibDE", uv_scale=0.5)
    # gold crosses at both ridge ends
    for zk in (rn_z + 0.05, rs_z - 0.05):
        glx, gly, glz = sc.to_local(cx, y_ridge, zk)
        sc.mesh.add_cylinder_world(glx, gly, glz - 0.35, glz + 1.75, 0.050, "GoldFinialWireDE", segs=6, cap_top=True)
        _add_box_local_rot(sc, cx, y_ridge + 1.22, zk, 0.58, 0.075, 0.075, 0.0, "GoldFinialWireDE", uv_scale=0.5)
        _add_box_local_rot(sc, cx, y_ridge + 1.72, zk, 0.075, 0.42, 0.075, 0.0, "GoldFinialWireDE", uv_scale=0.5)

    # 3. South Apse, East/West Transepts & Cycle 3 Eastern Copper Chancel/Dome Mass (triple-dome silhouette)
    _add_box_world_m(sc, 4604.0, 4619.0, g0 - 1.5, g0 + 17.5, -7126.8, -7120.5, "stone_wall_de", uv_scale=0.28)
    _add_sloped_roof_pyramid(sc, cx, g0 + 17.5, -7123.6, 7.8, 3.4, 7.2, 0.0, "VerdigrisCopperDE")
    # Cycle 3: substantial eastern chancel/dome mass rising behind the nave & transepts (3rd dome in skyline)
    y_ch_base = g0 + 17.4
    y_drum_eave = g0 + 25.2
    ch_oct_r = 6.25
    ch_cx, ch_cz = 4611.5, -7123.8
    # Octagonal sandstone drum with 8 faces + arched chancel windows + cornice
    drum_segs = 8
    drum_pts = []
    for k in range(drum_segs):
        ang = 2.0 * math.pi * k / drum_segs + math.pi / 8.0
        drum_pts.append((ch_cx + math.cos(ang) * ch_oct_r, ch_cz + math.sin(ang) * ch_oct_r, ang))
    for k in range(drum_segs):
        x0, z0, a0 = drum_pts[k]
        x1, z1, a1 = drum_pts[(k + 1) % drum_segs]
        # faceted sandstone drum wall
        _emit_world_quad(sc, (x0, g0 - 1.5, z0), (x1, g0 - 1.5, z1), (x1, y_drum_eave, z1), (x0, y_drum_eave, z0),
                         "stone_wall_de", uv_scale=0.28, desired_n=(math.cos(0.5 * (a0 + a1)), 0.0, math.sin(0.5 * (a0 + a1))))
        # sandstone stringcourse & cornice ring bands
        _emit_world_quad(sc, (x0 * 1.0 + 0.04 * math.cos(a0), y_ch_base, z0 * 1.0 + 0.04 * math.sin(a0)),
                         (x1 + 0.04 * math.cos(a1), y_ch_base, z1 + 0.04 * math.sin(a1)),
                         (x1 + 0.04 * math.cos(a1), y_ch_base + 0.55, z1 + 0.04 * math.sin(a1)),
                         (x0 + 0.04 * math.cos(a0), y_ch_base + 0.55, z0 + 0.04 * math.sin(a0)),
                         "SandstoneTrimDE", uv_scale=0.4, desired_n=(math.cos(0.5 * (a0 + a1)), 0.0, math.sin(0.5 * (a0 + a1))))
        r_up0 = ch_oct_r + 0.22; r_up1 = ch_oct_r + 0.22
        ux0, uz0 = ch_cx + math.cos(a0) * r_up0, ch_cz + math.sin(a0) * r_up0
        ux1, uz1 = ch_cx + math.cos(a1) * r_up1, ch_cz + math.sin(a1) * r_up1
        _emit_world_quad(sc, (ux0, y_drum_eave - 0.55, uz0), (ux1, y_drum_eave - 0.55, uz1),
                         (ux1, y_drum_eave + 0.15, uz1), (ux0, y_drum_eave + 0.15, uz0),
                         "SandstoneTrimDE", uv_scale=0.4, desired_n=(math.cos(0.5 * (a0 + a1)), 0.0, math.sin(0.5 * (a0 + a1))))
        # tapered copper skirt transitioning drum -> dome base
        _emit_world_quad(sc, (ux0, y_drum_eave + 0.15, uz0), (ux1, y_drum_eave + 0.15, uz1),
                         (ch_cx + math.cos(a1) * 5.25, y_drum_eave + 1.25, ch_cz + math.sin(a1) * 5.25),
                         (ch_cx + math.cos(a0) * 5.25, y_drum_eave + 1.25, ch_cz + math.sin(a0) * 5.25),
                         "VerdigrisCopperDE", uv_scale=0.25, desired_n=(math.cos(0.5 * (a0 + a1)) * 0.6, 0.7, math.sin(0.5 * (a0 + a1)) * 0.6))
        # arched chancel windows on cardinal/ordinal faces
        mx_c = 0.5 * (x0 + x1); mz_c = 0.5 * (z0 + z1)
        nx_f = math.cos(0.5 * (a0 + a1)); nz_f = math.sin(0.5 * (a0 + a1))
        tx_f = -nz_f; tz_f = nx_f
        fr_ch = {
            "p0": (mx_c - tx_f * 1.15, mz_c - tz_f * 1.15), "ux": tx_f, "uz": tz_f,
            "nx": nx_f, "nz": nz_f, "L": 2.30, "y_base": y_ch_base, "y_top": y_drum_eave,
        }
        if k % 2 == 0:
            _emit_face_quad_out(sc, fr_ch, [(0.55, y_ch_base + 1.15, 0.06), (1.75, y_ch_base + 1.15, 0.06),
                                            (1.75, y_ch_base + 4.85, 0.06), (0.55, y_ch_base + 4.85, 0.06)], "THA7WindowAtlasDE", uv_scale=0.5)
            _emit_face_disc(sc, fr_ch, 1.15, y_ch_base + 4.85, 0.60, 0.075, "THA7WindowAtlasDE", segs=8)
        else:
            _emit_face_quad_out(sc, fr_ch, [(0.85, y_ch_base + 2.0, 0.06), (1.45, y_ch_base + 2.0, 0.06),
                                            (1.45, y_ch_base + 4.2, 0.06), (0.85, y_ch_base + 4.2, 0.06)], "BelfryDarkDE", uv_scale=0.5)
            _emit_face_box(sc, fr_ch, 0.68, 0.85, y_ch_base + 1.85, y_ch_base + 4.35, 0.0, 0.16, "SandstoneTrimDE", uv_scale=0.5)
            _emit_face_box(sc, fr_ch, 1.45, 1.62, y_ch_base + 1.85, y_ch_base + 4.35, 0.0, 0.16, "SandstoneTrimDE", uv_scale=0.5)
    # Multi-tier curved copper dome (smooth 16-seg lathe) + lantern cupola + ogee spire + gold cross
    dome_profile = [
        (0.0, 5.18), (1.10, 5.02), (2.15, 4.55), (3.10, 3.80),
        (3.90, 2.85), (4.52, 1.92), (4.95, 1.25), (5.22, 0.90),
        (5.42, 0.85), (5.95, 1.22), (6.45, 1.36), (6.95, 1.18),
        (7.48, 0.78), (8.05, 0.50), (8.85, 0.34), (9.75, 0.22),
        (10.65, 0.13), (11.25, 0.065),
    ]
    segs_d = 16
    rings_d = []
    y_dome0 = y_drum_eave + 1.15
    for hh, rr in dome_profile:
        ring = []
        for k in range(segs_d):
            aa = 2.0 * math.pi * k / segs_d
            ring.append(sc.to_local(ch_cx + math.cos(aa) * rr, y_dome0 + hh, ch_cz + math.sin(aa) * rr))
        rings_d.append(ring)
    for i in range(len(rings_d) - 1):
        ra, rb = rings_d[i], rings_d[i + 1]
        ha, ra_v = dome_profile[i]
        hb, rb_v = dome_profile[i + 1]
        slen = math.hypot(hb - ha, rb_v - ra_v)
        rm = 0.5 * (ra_v + rb_v)
        for k in range(segs_d):
            j = (k + 1) % segs_d
            A, B, C, D = ra[k], ra[j], rb[j], rb[k]
            e1 = (B[0] - A[0], B[1] - A[1], B[2] - A[2])
            e2 = (C[0] - A[0], C[1] - A[1], C[2] - A[2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]; ny = e1[2] * e2[0] - e1[0] * e2[2]; nz = e1[0] * e2[1] - e1[1] * e2[0]
            am = 2.0 * math.pi * (k + 0.5) / segs_d
            rlx, rly = math.cos(am), -math.sin(am)
            pts = (A, D, C, B) if (nx * rlx + ny * rly < 0.0) else (A, B, C, D)
            idxs = [sc.mesh.add_vert(*p) for p in pts]
            u1 = (2.0 * math.pi * max(0.6, rm)) / max(0.5, slen + 0.08) * 0.45
            sc.mesh.add_face(idxs, "VerdigrisCopperDE", uvs=[(0.0, 0.0), (u1, 0.0), (u1, slen * 0.45), (0.0, slen * 0.45)], smooth=True)
    # 16 copper standing seam ribs down dome
    for k in range(segs_d):
        aa = 2.0 * math.pi * (k + 0.5) / segs_d
        ca, sa = math.cos(aa), math.sin(aa)
        for i in (1, 3, 5):
            h0, r0 = dome_profile[i]; h1, r1 = dome_profile[min(i + 1, 6)]
            pA = (ch_cx + ca * (r0 + 0.03), y_dome0 + h0, ch_cz + sa * (r0 + 0.03))
            pB = (ch_cx + ca * (r1 + 0.03), y_dome0 + h1, ch_cz + sa * (r1 + 0.03))
            _add_box_local_rot(sc, 0.5 * (pA[0] + pB[0]), 0.5 * (pA[1] + pB[1]) + 0.04, 0.5 * (pA[2] + pB[2]),
                               0.07, math.hypot(pB[1] - pA[1], r1 - r0) + 0.1, 0.07, aa, "CopperRibDE", uv_scale=0.5)
    # lantern windows (4 cardinals)
    for k in range(4):
        aa = math.pi * 0.5 * k + math.pi * 0.25
        rx_l, rz_l = math.cos(aa), math.sin(aa)
        tx_l, tz_l = -rz_l, rx_l
        wc = (ch_cx + rx_l * 1.14, y_dome0 + 6.20, ch_cz + rz_l * 1.14)
        hw_w, hh = 0.28, 0.40
        _emit_world_quad(sc,
                         (wc[0] - tx_l * hw_w, wc[1] - hh, wc[2] - tz_l * hw_w),
                         (wc[0] + tx_l * hw_w, wc[1] - hh, wc[2] + tz_l * hw_w),
                         (wc[0] + tx_l * hw_w, wc[1] + hh, wc[2] + tz_l * hw_w),
                         (wc[0] - tx_l * hw_w, wc[1] + hh, wc[2] - tz_l * hw_w),
                         "BelfryDarkDE", uv_scale=0.5, desired_n=(rx_l, 0.0, rz_l))
    # gold pole, ball & cross atop eastern dome
    y_ch_top = y_dome0 + 11.25
    glx, gly, glz = sc.to_local(ch_cx, y_ch_top, ch_cz)
    sc.mesh.add_cylinder_world(glx, gly, glz - 0.30, glz + 3.40, 0.070, "GoldFinialWireDE", segs=8, cap_top=True)
    sc.mesh.add_cylinder_world(glx, gly, glz + 0.28, glz + 0.80, 0.20, "GoldFinialWireDE", segs=10, cap_top=True)
    _add_box_local_rot(sc, ch_cx, y_ch_top + 2.75, ch_cz, 0.74, 0.085, 0.085, 0.0, "GoldFinialWireDE", uv_scale=0.5)
    _add_box_local_rot(sc, ch_cx, y_ch_top + 3.35, ch_cz, 0.085, 0.56, 0.085, 0.0, "GoldFinialWireDE", uv_scale=0.5)
    sc.register_collision_box("friedenskirche_chancel", "structure", ch_cx, -7123.4, 14.5, 12.5, 0.0, g0, 32.0)

    # Cycle 3: slender copper ridge roof turret / flèche (Dachreiter) on nave ridge
    tr_x, tr_z = cx, -7112.4
    y_tr_base = y_ridge - 0.55
    _add_box_local_rot(sc, tr_x, y_tr_base + 1.45, tr_z, 2.35, 3.30, 2.35, 0.0, "VerdigrisCopperDE", uv_scale=0.4)
    _add_box_local_rot(sc, tr_x, y_tr_base + 2.35, tr_z, 2.62, 0.32, 2.62, 0.0, "SandstoneTrimDE", uv_scale=0.4)
    # 4 louver openings on turret
    for k in range(4):
        aa = math.pi * 0.5 * k
        nx_t, nz_t = math.cos(aa), math.sin(aa)
        tx_t, tz_t = -nz_t, nx_t
        wc = (tr_x + nx_t * 1.19, y_tr_base + 2.10, tr_z + nz_t * 1.19)
        _emit_world_quad(sc, (wc[0] - tx_t * 0.45, wc[1] - 0.78, wc[2] - tz_t * 0.45),
                         (wc[0] + tx_t * 0.45, wc[1] - 0.78, wc[2] + tz_t * 0.45),
                         (wc[0] + tx_t * 0.45, wc[1] + 0.78, wc[2] + tz_t * 0.45),
                         (wc[0] - tx_t * 0.45, wc[1] + 0.78, wc[2] - tz_t * 0.45),
                         "TimberDarkDE", uv_scale=0.5, desired_n=(nx_t, 0.0, nz_t))
    y_tr_sp0 = y_tr_base + 2.55
    # stacked octagonal copper spire rings (radius 1.5 -> 0.10)
    tr_prof = [(0.0, 1.55), (0.75, 1.72), (1.55, 1.42), (2.45, 0.96), (3.35, 0.60), (4.35, 0.34), (5.45, 0.16), (6.35, 0.05)]
    tr_rings = []
    for hh, rr in tr_prof:
        ring = []
        for k in range(8):
            aa = 2.0 * math.pi * k / 8.0 + math.pi / 8.0
            ring.append(sc.to_local(tr_x + math.cos(aa) * rr, y_tr_sp0 + hh, tr_z + math.sin(aa) * rr))
        tr_rings.append(ring)
    for i in range(len(tr_rings) - 1):
        ra, rb = tr_rings[i], tr_rings[i + 1]
        for k in range(8):
            j = (k + 1) % 8
            A, B, C, D = ra[k], ra[j], rb[j], rb[k]
            sc.mesh.add_quad_auto_uv(A, B, C, D, "VerdigrisCopperDE", uv_scale=0.35, smooth=False)
    y_tr_top = y_tr_sp0 + 6.35
    glx2, gly2, glz2 = sc.to_local(tr_x, y_tr_top, tr_z)
    sc.mesh.add_cylinder_world(glx2, gly2, glz2 - 0.25, glz2 + 2.55, 0.055, "GoldFinialWireDE", segs=6, cap_top=True)
    _add_box_local_rot(sc, tr_x, y_tr_top + 1.95, tr_z, 0.54, 0.065, 0.065, 0.0, "GoldFinialWireDE", uv_scale=0.5)
    _add_box_local_rot(sc, tr_x, y_tr_top + 2.40, tr_z, 0.065, 0.40, 0.065, 0.0, "GoldFinialWireDE", uv_scale=0.5)

    for tx0, tx1, txm in ((4588.5, 4596.0, 4592.2), (4627.0, 4634.5, 4631.2)):
        _add_box_world_m(sc, tx0, tx1, g0 - 1.5, g0 + 18.2, -7116.2, -7103.0, "stone_wall_de", uv_scale=0.28)
        _add_box_world_m(sc, tx0 - 0.4, tx1 + 0.4, g0 + 17.6, g0 + 18.5, -7116.6, -7102.6, "SandstoneTrimDE", uv_scale=0.4)
        _add_sloped_roof_pyramid(sc, txm, g0 + 18.5, -7109.6, 4.2, 7.0, 5.2, 0.0, "VerdigrisCopperDE")

    # 4. North Portico / Sandstone Entrance between Twin Towers + Cycle 3 carved archivolt relief
    _add_box_world_m(sc, 4604.0, 4619.0, g0 - 1.5, g0 + 7.8, -7099.0, -7092.8, "stone_wall_de", uv_scale=0.25)
    _add_box_world_m(sc, 4603.2, 4619.8, g0 + 7.2, g0 + 8.1, -7099.6, -7092.0, "SandstoneTrimDE", uv_scale=0.35)
    _add_box_world_m(sc, 4608.8, 4614.2, g0 - 1.2, g0 + 4.8, -7093.1, -7092.6, "TimberDarkDE", uv_scale=0.4)
    _add_box_world_m(sc, 4602.0, 4621.0, g0 - 1.2, g0 + 0.28, -7092.8, -7091.2, "granite_de", uv_scale=0.35)
    # Carved neo-baroque sandstone portal surround: paired pilasters, stepped archivolt rings,
    # keystone cartouche, relief tympanum panel and stepped entrance cheek walls on north face (z=-7092.6)
    pz_n = -7092.55
    for sx_p, px_col in ((-1, 4608.25), (1, 4614.75)):
        # outer & inner engaged pilasters + base + capital
        _add_box_world_m(sc, px_col - 0.45, px_col + 0.45, g0 - 1.2, g0 + 4.55, pz_n - 0.20, pz_n + 0.34, "SandstoneTrimDE", uv_scale=0.35)
        _add_box_world_m(sc, px_col - 0.56, px_col + 0.56, g0 + 0.05, g0 + 0.55, pz_n - 0.20, pz_n + 0.42, "SandstoneTrimDE", uv_scale=0.35)
        _add_box_world_m(sc, px_col - 0.58, px_col + 0.58, g0 + 4.35, g0 + 4.95, pz_n - 0.20, pz_n + 0.46, "SandstoneTrimDE", uv_scale=0.35)
        # carved floral rosette medallion on pilaster shaft
        _add_box_world_m(sc, px_col - 0.19, px_col + 0.19, g0 + 2.55, g0 + 2.93, pz_n + 0.30, pz_n + 0.44, "RedSandstoneQuoinDE", uv_scale=0.35)
        # outer flanking scroll buttress
        _add_box_world_m(sc, px_col + sx_p * 0.68 - 0.22, px_col + sx_p * 0.68 + 0.22, g0 - 1.2, g0 + 3.75, pz_n - 0.15, pz_n + 0.22, "SandstoneTrimDE", uv_scale=0.35)
    # Stepped archivolt rings (outer red-sandstone, inner warm sandstone) over the portal opening
    for rad_arch, dep_arch, thick_arch, mat_arch in ((2.95, 0.42, 0.28, "RedSandstoneQuoinDE"), (2.52, 0.32, 0.24, "SandstoneTrimDE")):
        n_a = 12
        for ka in range(n_a + 1):
            ph0 = math.pi * ka / n_a
            ph1 = math.pi * (ka + 1) / n_a
            if ka == n_a:
                continue
            x0a = cx - math.cos(ph0) * rad_arch; x1a = cx - math.cos(ph1) * rad_arch
            y0a = g0 + 4.55 + math.sin(ph0) * rad_arch; y1a = g0 + 4.55 + math.sin(ph1) * rad_arch
            x0b = cx - math.cos(ph0) * (rad_arch - thick_arch); x1b = cx - math.cos(ph1) * (rad_arch - thick_arch)
            y0b = g0 + 4.55 + math.sin(ph0) * (rad_arch - thick_arch); y1b = g0 + 4.55 + math.sin(ph1) * (rad_arch - thick_arch)
            _emit_world_quad(sc, (x0b, y0b, pz_n + dep_arch), (x1b, y1b, pz_n + dep_arch),
                             (x1a, y1a, pz_n + dep_arch), (x0a, y0a, pz_n + dep_arch), mat_arch, uv_scale=0.4, desired_n=(0.0, 0.0, 1.0))
            _emit_world_quad(sc, (x0b, y0b, pz_n), (x0a, y0a, pz_n), (x0a, y0a, pz_n + dep_arch), (x0b, y0b, pz_n + dep_arch),
                             mat_arch, uv_scale=0.4, desired_n=(-math.cos(0.5 * (ph0 + ph1)), -math.sin(0.5 * (ph0 + ph1)), 0.0))
    # Keystone scrolled cartouche + carved relief panel in tympanum
    _add_box_world_m(sc, cx - 0.42, cx + 0.42, g0 + 7.20, g0 + 8.35, pz_n + 0.30, pz_n + 0.58, "SandstoneTrimDE", uv_scale=0.35)
    _add_box_world_m(sc, cx - 0.24, cx + 0.24, g0 + 7.55, g0 + 8.02, pz_n + 0.55, pz_n + 0.68, "RedSandstoneQuoinDE", uv_scale=0.35)
    # Sculpted relief figures/panels flanking doorway + bronze/gold door handles and colonnettes
    for sx_d in (-1, 1):
        _add_box_world_m(sc, cx + sx_d * 1.95 - 0.28, cx + sx_d * 1.95 + 0.28, g0 + 1.15, g0 + 3.65, pz_n + 0.18, pz_n + 0.36, "SandstoneTrimDE", uv_scale=0.35)
        _add_box_world_m(sc, cx + sx_d * 1.95 - 0.14, cx + sx_d * 1.95 + 0.14, g0 + 1.45, g0 + 2.15, pz_n + 0.34, pz_n + 0.46, "RedSandstoneQuoinDE", uv_scale=0.35)
    # Wider stepped sandstone portal stairs (grounded into terrain -1.2m)
    _add_box_world_m(sc, 4607.4, 4615.6, g0 - 1.2, g0 + 0.22, -7092.6, -7091.4, "granite_de", uv_scale=0.35)
    _add_box_world_m(sc, 4608.2, 4614.8, g0 - 1.2, g0 + 0.44, -7092.6, -7092.0, "sandstone_blocks_05" if False else "SandstoneTrimDE", uv_scale=0.35)

    # 5. Twin Neo-Baroque Towers with C2 red-sandstone quoins, louvered belfry arches,
    #    circular dark/gold clock faces with hands, curved Baroque copper onion cupolas
    for idx, (tx, tz) in enumerate([(4601.8, -7097.8), (4621.2, -7097.8)]):
        tg = sc.ground_y(tx, tz)
        tw = 2.75
        _add_box_local_rot(sc, tx, tg + 16.0, tz, tw * 2.0, 35.0, tw * 2.0, 0.0, "stone_wall_de", uv_scale=0.28)
        # Red-sandstone corner piers + alternating protruding quoin blocks
        for sx in (-1, 1):
            for sz in (-1, 1):
                _add_box_local_rot(sc, tx + sx * (tw - 0.15), tg + 16.5, tz + sz * (tw - 0.15), 0.85, 34.2, 0.85, 0.0, "RedSandstoneQuoinDE", uv_scale=0.35)
                for kq, hq in enumerate((3.2, 7.4, 11.6, 15.8, 20.0)):
                    if kq % 2 == 0:
                        qx_l, qz_l = 1.18, 0.78
                    else:
                        qx_l, qz_l = 0.78, 1.18
                    _add_box_local_rot(sc, tx + sx * (tw - 0.13), tg + hq, tz + sz * (tw - 0.13), qx_l, 0.62, qz_l, 0.0, "RedSandstoneQuoinDE", uv_scale=0.35)
        # Horizontal sandstone stringcourses (belfry zone left open between 22.3 and 28.85)
        for cy_rel, bw, bh in ((12.0, 6.15, 0.55), (22.0, 6.25, 0.60), (29.18, 6.10, 0.40), (33.3, 6.65, 0.90)):
            _add_box_local_rot(sc, tx, tg + cy_rel, tz, bw, bh, bw, 0.0, "SandstoneTrimDE", uv_scale=0.4)

        frames = _tower_side_frames(tx, tz, tw, tg)
        uc = tw
        R_b = 1.02
        y_b = tg + 23.05
        y_s = tg + 26.70
        y_top_arch = y_s + R_b
        R_out = R_b + 0.27
        for fr in frames:
            # dark arched belfry opening (rectangle + semicircular top)
            _emit_face_quad_out(sc, fr, [(uc - R_b, y_b, 0.02), (uc + R_b, y_b, 0.02), (uc + R_b, y_s, 0.02), (uc - R_b, y_s, 0.02)], "BelfryDarkDE", uv_scale=0.5)
            n_arc = 8
            arc_pts = []
            for ka in range(n_arc + 1):
                ph = math.pi * (1.0 - ka / float(n_arc))  # left -> right over the top
                arc_pts.append((uc + math.cos(ph) * R_b, y_s + math.sin(ph) * R_b, 0.02))
            for ka in range(n_arc):
                _emit_face_tri(sc, fr, (uc, y_s, 0.02), arc_pts[ka], arc_pts[ka + 1], "BelfryDarkDE", uv_scale=0.5)
            # carved sandstone jambs, sill and protruding archivolt ring
            _emit_face_box(sc, fr, uc - R_b - 0.27, uc - R_b, y_b - 0.18, y_s, 0.0, 0.24, "SandstoneTrimDE", uv_scale=0.5)
            _emit_face_box(sc, fr, uc + R_b, uc + R_b + 0.27, y_b - 0.18, y_s, 0.0, 0.24, "SandstoneTrimDE", uv_scale=0.5)
            _emit_face_box(sc, fr, uc - R_b - 0.36, uc + R_b + 0.36, y_b - 0.32, y_b + 0.02, 0.0, 0.30, "SandstoneTrimDE", uv_scale=0.5)
            for ka in range(n_arc):
                ph0 = math.pi * ka / float(n_arc)
                ph1 = math.pi * (ka + 1) / float(n_arc)
                ri, ro = R_b, R_out
                # ring front face
                q = [
                    (uc + math.cos(ph0) * ri, y_s + math.sin(ph0) * ri, 0.24),
                    (uc + math.cos(ph0) * ro, y_s + math.sin(ph0) * ro, 0.24),
                    (uc + math.cos(ph1) * ro, y_s + math.sin(ph1) * ro, 0.24),
                    (uc + math.cos(ph1) * ri, y_s + math.sin(ph1) * ri, 0.24),
                ]
                _emit_face_quad_out(sc, fr, q, "SandstoneTrimDE", uv_scale=0.5)
                # inner carved reveal (from wall opening face 0.02 to arch ring front 0.24)
                ra = 0.5 * (ph0 + ph1)
                rv = [
                    (uc + math.cos(ph0) * ri, y_s + math.sin(ph0) * ri, 0.02),
                    (uc + math.cos(ph1) * ri, y_s + math.sin(ph1) * ri, 0.02),
                    (uc + math.cos(ph1) * ri, y_s + math.sin(ph1) * ri, 0.24),
                    (uc + math.cos(ph0) * ri, y_s + math.sin(ph0) * ri, 0.24),
                ]
                wv = [_face_pt(fr, p[0], p[1], p[2]) for p in rv]
                dn_in = (-fr["ux"] * math.cos(ra), -math.sin(ra), -fr["uz"] * math.cos(ra))
                _emit_world_quad(sc, wv[0], wv[1], wv[2], wv[3], "SandstoneTrimDE", uv_scale=0.5, desired_n=dn_in)
            # angled timber louver slats across the belfry aperture (7 rows)
            for kl in range(7):
                if kl < 5:
                    yl = y_b + 0.52 + kl * 0.60
                    hw_l = R_b - 0.07
                else:
                    dy_a = 0.36 + (kl - 5) * 0.50
                    if dy_a >= R_b - 0.15:
                        continue
                    yl = y_s + dy_a
                    hw_l = math.sqrt(max(0.0, R_b * R_b - dy_a * dy_a)) - 0.07
                if hw_l < 0.18:
                    continue
                slat = [
                    (uc - hw_l, yl + 0.055, 0.06),
                    (uc + hw_l, yl + 0.055, 0.06),
                    (uc + hw_l, yl - 0.055, 0.24),
                    (uc - hw_l, yl - 0.055, 0.24),
                ]
                sw = [_face_pt(fr, p[0], p[1], p[2]) for p in slat]
                _emit_world_quad(sc, sw[0], sw[1], sw[2], sw[3], "TimberDarkDE", uv_scale=0.5, desired_n=(fr["nx"], -0.45, fr["nz"]))
            # circular clock (Cycle 3 enlarged + bright GoldClockDE): backing disc + bold gold rim + deep dark face + 12 gold ticks + thicker gold hands (10:10) + hub
            yc = tg + 31.15
            _emit_face_disc(sc, fr, uc, yc, 1.24, 0.055, "DarkMetalFrameDE", segs=16)
            _emit_face_disc(sc, fr, uc, yc, 0.98, 0.130, "ClockFaceDarkDE", segs=16)
            for kt in range(16):
                a0 = 2.0 * math.pi * kt / 16.0
                a1 = 2.0 * math.pi * (kt + 1) / 16.0
                r0i, r1i = 0.98, 1.21
                _emit_face_quad_out(sc, fr, [
                    (uc + math.cos(a0) * r0i, yc + math.sin(a0) * r0i, 0.14),
                    (uc + math.cos(a0) * r1i, yc + math.sin(a0) * r1i, 0.14),
                    (uc + math.cos(a1) * r1i, yc + math.sin(a1) * r1i, 0.14),
                    (uc + math.cos(a1) * r0i, yc + math.sin(a1) * r0i, 0.14),
                ], "GoldClockDE", uv_scale=0.5)
            # hour ticks (12 at top, clockwise)
            for kt in range(12):
                a = math.pi * 0.5 - kt * math.pi / 6.0
                ca, sa = math.cos(a), math.sin(a)
                hw_t = 0.068 if kt % 3 == 0 else 0.042
                r_in, r_out = (0.72 if kt % 3 == 0 else 0.78), 0.92
                txv, tyv = -sa * hw_t, ca * hw_t
                p_ai = (uc + ca * r_in - txv, yc + sa * r_in - tyv, 0.16)
                p_bi = (uc + ca * r_in + txv, yc + sa * r_in + tyv, 0.16)
                p_bo = (uc + ca * r_out + txv, yc + sa * r_out + tyv, 0.16)
                p_ao = (uc + ca * r_out - txv, yc + sa * r_out - tyv, 0.16)
                _emit_face_quad_out(sc, fr, [p_ai, p_bi, p_bo, p_ao], "GoldClockDE", uv_scale=0.5)
            # hands: hour at ~10:10 (math angle 145 deg), minute at 10 min (30 deg)
            def _hand(angle_rad, length, hw_base, hw_tip, depth):
                ca, sa = math.cos(angle_rad), math.sin(angle_rad)
                txv, tyv = -sa, ca
                r_base = 0.05
                p0 = (uc + ca * r_base - txv * hw_base, yc + sa * r_base - tyv * hw_base, depth)
                p1 = (uc + ca * r_base + txv * hw_base, yc + sa * r_base + tyv * hw_base, depth)
                p2 = (uc + ca * length + txv * hw_tip, yc + sa * length + tyv * hw_tip, depth)
                p3 = (uc + ca * length - txv * hw_tip, yc + sa * length - tyv * hw_tip, depth)
                _emit_face_quad_out(sc, fr, [p0, p1, p2, p3], "GoldClockDE", uv_scale=0.5)

            _hand(math.radians(145.0), 0.54, 0.085, 0.036, 0.178)
            _hand(math.radians(30.0), 0.79, 0.072, 0.028, 0.190)
            _emit_face_disc(sc, fr, uc, yc, 0.125, 0.202, "GoldClockDE", segs=8)

        # Curved Baroque copper onion cupola + ogee spire + gold cross finial
        spire_top = _add_baroque_onion_spire(sc, tx, tg + 33.75, tz)
        flx, fly, flz = sc.to_local(tx, spire_top, tz)
        sc.mesh.add_cylinder_world(flx, fly, flz - 0.35, flz + 6.4, 0.095, "GoldFinialWireDE", segs=8, cap_top=True)
        sc.mesh.add_cylinder_world(flx, fly, flz + 0.55, flz + 1.35, 0.25, "GoldFinialWireDE", segs=10, cap_top=True)
        _add_box_local_rot(sc, tx, spire_top + 5.45, tz, 1.40, 0.13, 0.13, 0.0, "GoldFinialWireDE", uv_scale=0.5)
        _add_box_local_rot(sc, tx, spire_top + 4.65, tz, 0.13, 1.40, 0.13, 0.0, "GoldFinialWireDE", uv_scale=0.5)
        sc.register_collision_box(f"friedenskirche_tower_{idx}", "structure", tx, tz, 5.8, 5.8, 0.0, tg, 53.2)

    sc.register_collision_box("friedenskirche_nave", "structure", cx, -7110.5, 34.0, 26.0, 0.0, g0, 31.0)

    # 6. Kirchplatz landscaping & Friedenskirche tram stop (native trees registered manually)
    for bx, bz, byaw in [(4587.0, -7101.5, 170.0), (4635.0, -7101.5, 190.0), (4642.0, -7112.0, 90.0)]:
        if not sc.is_asphalt(bx, bz):
            furniture_de.add_german_park_bench(sc, (bx, bz), yaw=math.radians(byaw), length=1.85, add_collider=False)
    for sx, sz, syaw in [(4668.0, -7093.5, 8.0)]:
        if not sc.is_asphalt(sx, sz):
            sc.add_bus_shelter((sx, sz), yaw=math.radians(syaw), bays=2, style="de_glass_dark")
    for px, pz, pyaw in [(4662.0, -7092.0, 10.0), (4678.0, -7094.5, -10.0)]:
        if not sc.is_asphalt(px, pz):
            furniture_de.add_nvv_stop_pylon(sc, (px, pz), yaw=math.radians(pyaw), add_collider=False)
    for seed, hpts in [
        (77, [(4586.0, -7124.0), (4586.0, -7112.0)]),
        (78, [(4636.0, -7124.0), (4636.0, -7112.0)]),
    ]:
        if all(not sc.is_asphalt(p[0], p[1]) for p in hpts):
            sc.add_hedge(hpts, height=1.05, width=0.75, style="privet_trimmed", seed=seed)


# ==============================================================================
# Hero 3: Samuel-Beckett-Anlage leafy neighborhood park corridor (Cycle 2)
# ==============================================================================

def _add_samuel_beckett_park(sc: MapScene, c2: dict) -> None:
    lawn_patches = [
        (4785.0, 4820.0, -7268.0, -7232.0),
        (4825.0, 4875.0, -7270.0, -7225.0),
        (4782.0, 4830.0, -7218.0, -7178.0),
        (4838.0, 4885.0, -7212.0, -7168.0),
        (4800.0, 4870.0, -7162.0, -7136.0),
    ]
    for xa, xb, za, zb in lawn_patches:
        nx, nz = 3, 3
        dx = (xb - xa) / nx
        dz = (zb - za) / nz
        for ix in range(nx):
            for iz in range(nz):
                x0, x1 = xa + ix * dx, xa + (ix + 1) * dx
                z0, z1 = za + iz * dz, za + (iz + 1) * dz
                pts = [(x0, z0), (x1, z0), (x1, z1), (x0, z1), (0.5 * (x0 + x1), 0.5 * (z0 + z1))]
                if any(sc.is_asphalt(px, pz) for px, pz in pts):
                    continue
                y00 = sc.ground_y(x0, z0) + 0.02
                y10 = sc.ground_y(x1, z0) + 0.02
                y11 = sc.ground_y(x1, z1) + 0.02
                y01 = sc.ground_y(x0, z1) + 0.02
                p00 = sc.to_local(x0, y00, z0)
                p11 = sc.to_local(x1, y11, z1)
                p10 = sc.to_local(x1, y10, z0)
                p01 = sc.to_local(x0, y01, z1)
                sc.mesh.add_quad_auto_uv(p00, p10, p11, p01, "grass", uv_scale=0.25, force_up=True)

    # C1 park benches
    for bx, bz, byaw in [
        (4802.0, -7248.0, 15.0), (4830.0, -7250.0, -10.0), (4862.0, -7242.0, 170.0),
        (4805.0, -7195.0, 25.0), (4845.0, -7190.0, -160.0), (4838.0, -7155.0, 10.0),
    ]:
        if not sc.is_asphalt(bx, bz):
            furniture_de.add_german_park_bench(sc, (bx, bz), yaw=math.radians(byaw), length=1.85, add_collider=False)
    # C2 park benches along new meandering footpaths
    for b in c2.get("park_benches") or []:
        bx, bz, byaw = float(b[0]), float(b[1]), float(b[2])
        if not sc.is_asphalt(bx, bz):
            furniture_de.add_german_park_bench(sc, (bx, bz), yaw=math.radians(byaw), length=1.85, add_collider=False)

    # C1 park hedges
    for seed, hpts in [
        (101, [(4786.0, -7264.0), (4805.0, -7264.0), (4820.0, -7262.0)]),
        (102, [(4835.0, -7268.0), (4855.0, -7266.0), (4872.0, -7262.0)]),
        (103, [(4830.0, -7160.0), (4852.0, -7158.0), (4870.0, -7154.0)]),
    ]:
        if all(not sc.is_asphalt(p[0], p[1]) for p in hpts):
            sc.add_hedge(hpts, height=1.10, width=0.75, style="privet_trimmed", seed=seed)
    # C2 new organic hedge along park footpath
    for idx_h, hp in enumerate(c2.get("park_hedges") or []):
        pts = _dedupe_pts(hp)
        if len(pts) >= 2 and all(not sc.is_asphalt(p[0], p[1]) for p in pts):
            sc.add_hedge(pts, height=1.05, width=0.72, style="privet_trimmed", seed=104 + idx_h)

    for px, pz in [(4812.0, -7232.0), (4850.0, -7224.0), (4820.0, -7180.0), (4868.0, -7180.0)]:
        if not sc.is_asphalt(px, pz):
            furniture_de.add_hex_concrete_planter(sc, (px, pz), yaw=0.0, with_shrub=True, seed=int(px), add_collider=False)

    safe_lamp = [p for p in [(4800.0, -7245.0), (4840.0, -7232.0), (4800.0, -7190.0), (4845.0, -7170.0)] if not sc.is_asphalt(p[0], p[1])]
    if len(safe_lamp) >= 2:
        sc.add_lamp_row(safe_lamp, spacing=28.0, style="de_galv_led", min_dedup_m=14.0, height=5.6)
    # C2 dedicated park lamps (one each at exact validated non-asphalt positions)
    for pl in c2.get("park_lamps") or []:
        px, pz = float(pl[0]), float(pl[1])
        if not sc.is_asphalt(px, pz):
            sc.add_lamp_row([(px, pz), (px, pz)], spacing=10.0, style="de_galv_led", min_dedup_m=12.0, height=4.2)


# ==============================================================================
# Cycle 3: continuous single-owner ribbon builder (zero seams / zero duplicates)
# ==============================================================================

def _add_d_elfw_gap_crossings(sc: MapScene, c2: dict) -> list[dict]:
    """Cycle 4: crisp pedestrian dropped-curb crossings / tactile pads across D_elfW driveway gaps.

    Returns extra ribbon descriptors for gap2 boundary sidewalk connectors (non-RM granite-curb ribbons as
    parallel widened sidewalk pieces adjoining the existing ribbons, plus flush RM_AbsenkungDE crossing
    aprons across the full-width cross-street mouth at s=9.3..15.7).
    """
    rmap = {}
    for r in (c2["ribbons"].get("D_elfW") or []):
        rmap[str(r.get("name", ""))] = r["pts"]
    names = ["elfN1_0", "elfN2_0", "elfN3_0", "elfN4_0", "elfN5_0"]
    extra = []
    for gi in range(4):
        A = rmap[names[gi]][-1]
        B = rmap[names[gi + 1]][0]
        ax, az = float(A[0]), float(A[1])
        bx, bz = float(B[0]), float(B[1])
        L = math.hypot(bx - ax, bz - az)
        ux, uz = (bx - ax) / L, (bz - az) / L
        nx, nz = -uz, ux
        def P(s, v):
            return (ax + ux * s + nx * v, az + uz * s + nz * v)
        if gi in (0, 1, 3):
            # flush dropped-curb granite apron across full driveway gap
            _emit_rm_apron(sc, ax, az, ux, uz, nx, nz, -0.08, L + 0.08, -1.55, 0.30, "RM_AbsenkungDE", lift=0.018, step_s=0.45, step_v=0.42)
            # ochre tactile paving pads at both sidewalk-side entrances
            _emit_rm_apron(sc, ax, az, ux, uz, nx, nz, 0.02, 0.52, -1.38, -0.18, "RM_TactilePadDE", lift=0.028, step_s=0.25, step_v=0.30)
            _emit_rm_apron(sc, ax, az, ux, uz, nx, nz, L - 0.52, L - 0.02, -1.38, -0.18, "RM_TactilePadDE", lift=0.028, step_s=0.25, step_v=0.30)
        else:
            # gap2 (L=27.86m): full-width cross-street mouth at s=9.3..15.7 + long clear stretches s=0.47..9.2 / 15.4..27.45
            # 1) flush RM crossing across cross-street mouth
            _emit_rm_apron(sc, ax, az, ux, uz, nx, nz, 9.28, 15.72, -3.35, 0.38, "RM_AbsenkungDE", lift=0.018, step_s=0.5, step_v=0.45)
            # 2) ochre tactile paving bars on both crossing approaches
            _emit_rm_apron(sc, ax, az, ux, uz, nx, nz, 9.30, 9.74, -2.95, -0.92, "RM_TactilePadDE", lift=0.028, step_s=0.22, step_v=0.34)
            _emit_rm_apron(sc, ax, az, ux, uz, nx, nz, 15.26, 15.70, -2.95, -0.92, "RM_TactilePadDE", lift=0.028, step_s=0.22, step_v=0.34)
            # 3) parallel granite-curb sidewalk segment A (s=0.0->9.15 straight at v=-1.85, clear of asphalt boundary jump at s=0.47)
            #    free terrain-following elevation (sigma 4.0, slope 0.032 gives max curb bin step ~0.016m << 0.04 limit)
            pts_a = [P(s, -1.85) for s in (0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.15)]
            extra.append({"name": "elfGap2A_0", "width": 1.5, "pts": [[p[0], p[1]] for p in pts_a], "sig": 4.0, "msl": 0.032, "mcv": 0.030})
            # 4) parallel granite-curb sidewalk segment B (s=15.40->27.20 straight at v=-1.85; free terrain-following sigma 3.0 slope 0.038; ends in clear pocket)
            pts_b = [P(s, -1.85) for s in (15.40, 16.40, 17.40, 18.40, 19.40, 20.40, 21.40, 22.40, 23.40, 24.40, 25.40, 26.40, 27.20)]
            extra.append({"name": "elfGap2B_0", "width": 1.5, "pts": [[p[0], p[1]] for p in pts_b], "sig": 3.0, "msl": 0.026, "mcv": 0.030})
            # 5) flush RM transition patch tying connector outer lane back to elfN4 centerline across clear corner pocket s=27.20..27.86, v=-1.55..+0.28
            _emit_rm_apron(sc, ax, az, ux, uz, nx, nz, 27.20, 27.86, -1.55, 0.28, "RM_AbsenkungDE", lift=0.020, step_s=0.22, step_v=0.35)
            # 6) flush RM transition at gap2 start corner (s=0.0..0.46, v=-1.55..+0.28) to join elfN3 -> connector lane cleanly
            _emit_rm_apron(sc, ax, az, ux, uz, nx, nz, 0.02, 0.46, -1.55, 0.28, "RM_AbsenkungDE", lift=0.020, step_s=0.20, step_v=0.35)
    return extra


def _build_c3_ribbons(c2: dict) -> dict[str, list[dict]]:
    """Build clean single-owner continuous ribbons across mask boundaries.

    - Eliminates cross-block seam gaps at x=4490 (corrS/corrN), x=4710/z=-7100 (corrN_C)
      and duplicate elfN0_0 names in E_elfE by assigning each continuous corridor polyline
      to exactly one owning sub-block.
    - Non-park corridors keep feather_start/feather_end enabled in _add_ribbon so free
      ends taper cleanly into terrain.
    """
    by_key: dict[str, list[dict]] = {k: [] for k in ("A_bebel", "B_frieden", "C_north", "D_elfW", "E_elfE", "F_east")}
    # Collect C2 polylines by name for exact sample reuse
    rmap: dict[tuple[str, str], list[dict]] = {}
    for k, lst in c2["ribbons"].items():
        for r in lst:
            rmap.setdefault((k, str(r.get("name", ""))), []).append(r)

    def _first_pts(k: str, nm: str) -> list[list[float]]:
        return list((rmap.get((k, nm)) or [{"pts": []}])[0]["pts"])

    # 1) A_bebel: keep Bebelplatz perimeter + plaza ribbons + single-owner merged corrN_AB_full? No:
    #    Assign corrS_full to B_frieden (spans x=4640 -> 4470) and corrN_AB_full to A_bebel? Midpoint x=4515 -> B_frieden.
    by_key["A_bebel"].append({"name": "corrS_pl_0", "width": 1.55, "pts": _first_pts("A_bebel", "corrS_pl_0")})
    by_key["A_bebel"].append({"name": "bebel_N_0", "width": 1.55, "pts": _first_pts("A_bebel", "bebel_N_0")})
    by_key["A_bebel"].append({"name": "bebel_S_0", "width": 1.55, "pts": _first_pts("A_bebel", "bebel_S_0")})

    # 2) B_frieden: owns both full corridor sidewalk/curb ribbons continuously (seamless through x=4490)
    corrS_full = [[4640.0, -7075.7]]
    for x in range(4636, 4470, -4):
        corrS_full.append([float(x), -7075.7])
    corrS_full.append([4470.0, -7075.7])
    by_key["B_frieden"].append({"name": "corrS_full_0", "width": 1.55, "pts": corrS_full})

    corrN_full = [[4454.0, -7083.3], [4458.0, -7083.8], [4462.0, -7084.3]]
    for x in range(4466, 4551, 4):
        corrN_full.append([float(x), -7084.3])
    corrN_full.extend([[4555.0, -7084.61], [4559.0, -7084.8], [4563.0, -7084.8], [4567.0, -7084.8],
                       [4571.0, -7084.8], [4575.0, -7084.97], [4577.0, -7085.3]])
    by_key["B_frieden"].append({"name": "corrN_AB_full_0", "width": 1.55, "pts": corrN_full})

    # 3) C_north: owns continuous corrN_C_full spanning F->C across x=4710 and z=-7100
    corrN_C_full = [[4710.5, -7103.24], [4715.0, -7102.68], [4719.0, -7102.11], [4723.0, -7101.36],
                    [4727.0, -7100.68], [4728.4, -7100.5], [4732.4, -7100.0], [4736.4, -7099.5]]
    c_pts = _first_pts("C_north", "corrN_C_0")
    for p in c_pts:
        if float(p[0]) >= 4741.0:
            corrN_C_full.append([float(p[0]), float(p[1])])
    by_key["C_north"].append({"name": "corrN_C_full_0", "width": 1.55, "pts": corrN_C_full})

    # 4) D_elfW: keep 5 non-connecting Elfbuchenstrasse sidewalk segments (gaps cross GM_ASPHALT), uniquely named
    for nm in ("elfN1_0", "elfN2_0", "elfN3_0", "elfN4_0", "elfN5_0"):
        by_key["D_elfW"].append({"name": nm, "width": 1.5, "pts": _first_pts("D_elfW", nm)})


    # 5) E_elfE: merge duplicate elfN0_0 pieces into ONE continuous ribbon with unique name
    e0_a = _first_pts("E_elfE", "elfN0_0")
    e0_b_list = rmap.get(("E_elfE", "elfN0_0")) or []
    e0_b = list(e0_b_list[1]["pts"]) if len(e0_b_list) > 1 else []
    elfN0_merged = [[float(p[0]), float(p[1])] for p in e0_a]
    if e0_b:
        elfN0_merged.extend([[float(p[0]), float(p[1])] for p in e0_b[1:]])
    by_key["E_elfE"].append({"name": "elfN0_merged_0", "width": 1.5, "pts": elfN0_merged})

    # 6) F_east: preserve all 12 Samuel-Beckett park footpath ribbons (park_*), drop duplicate corrN_C piece
    for r in c2["ribbons"].get("F_east") or []:
        nm = str(r.get("name") or "")
        if nm.startswith("park_"):
            by_key["F_east"].append({"name": nm, "width": float(r.get("width", 1.15)), "pts": r["pts"]})

    return by_key


# ==============================================================================
# Main build & export
# ==============================================================================

def build_all() -> None:
    c2 = _load_c2_assets()
    wires = _load_c2_wires()
    c4_wings = _load_c4_wings()
    # Cycle 5: merge 14 additional validated multi-wing decompositions into c4_wings working set
    c5_wings = _load_build_json("c5_wings.json", {})
    c6_wings = _load_build_json("c6_wings.json", {})
    _C5_WINGS.clear()
    _C5_WINGS.update(c5_wings or {})
    _C5_WINGS.update(c6_wings or {})
    _C6_WINGS.clear()
    _C6_WINGS.update(c6_wings or {})
    for _k5, _v5 in (c5_wings or {}).items():
        if _k5 not in c4_wings:
            c4_wings[_k5] = _v5
    for _k6, _v6 in (c6_wings or {}).items():
        if _k6 not in c4_wings:
            c4_wings[_k6] = _v6
    # Cycle 5: deduplicate identical-polygon entries (408 -> 357 unique), steep hillside stairs, non-hero shop bays, new trees
    _C5_SKIP_DUPS.clear()
    _C5_SKIP_DUPS.update(set((_load_build_json("c5_dedup.json", {}) or {}).get("skip_dups", {}).keys()))
    _C5_STAIRS.clear()
    _C5_STAIRS.update(_load_build_json("c5_stairs.json", {}) or {})
    _C5_NONHERO_BAYS.clear()
    _C5_NONHERO_BAYS.update(_load_build_json("c5_nonhero_shops.json", {}) or {})
    _C6_STAIRS.clear()
    _C6_STAIRS.update(_load_build_json("c6_stairs.json", {}) or {})
    _C5_NONHERO_BAYS.update(_load_build_json("c6_nonhero_shops.json", {}) or {})
    _C5_NEW_TREES.clear()
    _C5_NEW_TREES.extend(_load_build_json("c5_new_trees.json", []) or [])
    # Cycle 5 A_bebel budget: keep the 3 most visible recessed non-hero bays (others finalized in C6)
    for _drop_bay in ("relation/285426", "way/67740642"):
        _C5_NONHERO_BAYS.pop(_drop_bay, None)
    for _k5 in _C5_ARCH_SPEC:
        _C4_ARCH_IDS.add(_k5)
    print(f"[KS-014] Cycle 5/6 loaded: skip_dups={len(_C5_SKIP_DUPS)}, c5_wings={len(c5_wings)}, c6_wings={len(c6_wings)}, stairs5={len(_C5_STAIRS)}, stairs6={len(_C6_STAIRS)}, nonhero_bays={len(_C5_NONHERO_BAYS)}, new_trees={len(_C5_NEW_TREES)}")
    c4_turret_rows = _load_c4_turrets()
    _SHOP_FACE_LOG.clear()
    _C4_TURRET_ROWS.clear()
    for _r in c4_turret_rows:
        _C4_TURRET_ROWS.setdefault((str(_r[0]), int(_r[1])), []).append(_r)
    gt = kbk.load_sector_gt(SECTOR_ID)
    bbox = [float(v) for v in gt["bbox"]]
    tiles = [[408, 385], [408, 386], [409, 385], [409, 386]]
    blds = gt["buildings"]

    # Cycle 3/4: cache oriented footprints for party-wall detection; multi-wing buildings contribute per-wing rects instead of single hull
    _ALL_BLD_RECTS.clear()
    for _b in blds:
        if "friedenskirche" in (_b.get("name") or "").lower() or _b.get("building_type") == "church":
            continue
        _bid = str(_b.get("id", ""))
        if bid_skip := (_bid in _C5_SKIP_DUPS):
            continue
        if _bid in c4_wings:
            for _wi, _wp in enumerate(c4_wings[_bid]):
                try:
                    _c, _m = kbk.oriented_rect_from_poly(_wp)
                except Exception:
                    continue
                _e0 = (_c[1][0] - _c[0][0], _c[1][1] - _c[0][1])
                _e1 = (_c[2][0] - _c[1][0], _c[2][1] - _c[1][1])
                _L0, _L1 = math.hypot(*_e0), math.hypot(*_e1)
                if _L0 >= _L1:
                    _ya = math.atan2(_e0[1], _e0[0]); _hl, _hw = _L0 * 0.5, _L1 * 0.5
                else:
                    _ya = math.atan2(_e1[1], _e1[0]); _hl, _hw = _L1 * 0.5, _L0 * 0.5
                _ALL_BLD_RECTS.append((f"{_bid}#w{_wi}", float(_m["cx"]), float(_m["cz"]), math.cos(_ya), math.sin(_ya), _hl, _hw))
            continue
        try:
            _c, _m = kbk.oriented_rect_from_poly(_b["polygon_world"])
        except Exception:
            continue
        _e0 = (_c[1][0] - _c[0][0], _c[1][1] - _c[0][1])
        _e1 = (_c[2][0] - _c[1][0], _c[2][1] - _c[1][1])
        _L0, _L1 = math.hypot(*_e0), math.hypot(*_e1)
        if _L0 >= _L1:
            _ya = math.atan2(_e0[1], _e0[0]); _hl, _hw = _L0 * 0.5, _L1 * 0.5
        else:
            _ya = math.atan2(_e1[1], _e1[0]); _hl, _hw = _L1 * 0.5, _L0 * 0.5
        _ALL_BLD_RECTS.append((_bid, float(_b["cx"]), float(_b["cz"]), math.cos(_ya), math.sin(_ya), _hl, _hw))

    # Preseve named shop specs; move Presse Heinz fascia to its true gabled shopfront building
    shops = dict(c2.get("shops") or {})
    if "Building_DEHE06180000tl0d" in shops and "way/39352650" not in shops:
        shops["way/39352650"] = shops.pop("Building_DEHE06180000tl0d")

    groups: dict[str, list[dict]] = {
        "A_bebel": [], "B_frieden": [], "C_north": [],
        "D_elfW": [], "E_elfE": [], "F_east": [],
    }
    for b in blds:
        groups[_block_of_point(float(b["cx"]), float(b["cz"]))].append(b)

    specs_cfg = [
        ("A_bebel", "ks014_bebelplatz_hero", "KS-014 Bebelplatz & August-Bebel-Platz Hero", (4385.0, -7055.0), 290.0),
        ("B_frieden", "ks014_friedenskirche_hero", "KS-014 Friedenskirche Hero & Central Blocks", (4611.0, -7110.0), 300.0),
        ("C_north", "ks014_north_corridor", "KS-014 North Friedrich-Ebert Perimeters", (4830.0, -7025.0), 260.0),
        ("D_elfW", "ks014_elfbuchen_west", "KS-014 Elfbuchenstrasse West Gruenderzeit Quarter", (4425.0, -7268.0), 290.0),
        ("E_elfE", "ks014_elfbuchen_east", "KS-014 Elfbuchenstrasse East Gruenderzeit Quarter", (4610.0, -7250.0), 280.0),
        ("F_east", "ks014_east_beckett", "KS-014 East Quarter & Samuel-Beckett-Anlage", (4830.0, -7240.0), 290.0),
    ]

    # Map named shop specs to building block
    shop_block = {}
    bld_by_id = {b["id"]: b for b in blds}
    for bid in shops:
        if bid in bld_by_id:
            bb = bld_by_id[bid]
            shop_block[bid] = _block_of_point(float(bb["cx"]), float(bb["cz"]))

    block_idx = 0
    built_specs = []
    for key, eid, ename, anchor_xz, radius in specs_cfg:
        block_idx += 1
        extra_masks = [{"minX": float(r[0]), "maxX": float(r[1]), "minZ": float(r[2]), "maxZ": float(r[3])}
                       for r in c2["block_rects"][key]]
        print(f"[KS-014] Building {key} ({len(groups[key])} buildings)...")
        sc = MapScene(name=eid, tiles=tiles, anchor_xz=anchor_xz, radius=radius)
        _register_custom_mats(sc)

        hero_set = set(c2["hero"].get(key) or [])
        sign_cache: dict = {}

        # Pre-create named shop sign textures on this scene mat_bank
        # Cycle 5: brighten Brotgarten baker fascia to crisp sunlit cream/warm-brown (readable vs dark shadow, not overblown)
        BROTGARTEN_SIGN_OVERRIDE = {"bg": [246, 230, 198], "fg": [96, 48, 20]}
        shop_specs_scene: dict[str, dict] = {}
        for bid, sp in shops.items():
            if shop_block.get(bid) != key:
                continue
            sp2 = dict(sp)
            if sp2.get("name") == "Brotgarten":
                sp2["bg"] = BROTGARTEN_SIGN_OVERRIDE["bg"]
                sp2["fg"] = BROTGARTEN_SIGN_OVERRIDE["fg"]
            sp2["sign_key"] = sc.mat_bank.make_shop_sign_tex(
                sp2["name"], bg_rgb=tuple(sp2["bg"]), fg_rgb=tuple(sp2["fg"])
            )
            shop_specs_scene[bid] = sp2

        for i, b_raw in enumerate(groups[key]):
            b = b_raw
            if b_raw.get("id") == "Building_DEHE06180000tl0d":
                b = dict(b_raw)
                b["shop_name"] = ""
            bid = str(b.get("id", ""))
            if bid in _C5_SKIP_DUPS:
                continue
            sp = shop_specs_scene.get(bid)
            use_balc = (b["cz"] > -7120.0) if key == "A_bebel" else (b["cx"] < 4640.0 and b["cz"] < -7155.0)
            is_ornate = bid in hero_set
            # Cycle 3: full 3D window sills on ALL non-hero blocks (E/W symmetry restored; party-wall savings funded budget)
            # Cycle 4: F_east extends lite spacing on non-hero blocks to fund recovered multi-wing footprints (way/36826784, 18NQU) within 3.45 MiB
            # Cycle 5: after 51 duplicate-polygon entries are deduplicated (408 -> 357 unique), restore full window sills in E & F
            is_lite = (key == "E_elfE" and not is_ornate and float(b.get("area_m2") or 0.0) < 75.0) or (key == "F_east" and not is_ornate and float(b.get("area_m2") or 0.0) < 75.0)
            if sp is not None:
                is_lite = False
            bbox_pad = [bbox[0], bbox[1], bbox[2], bbox[3]]

            # ---- Cycle 4: multi-wing true-footprint decomposition for non-rectangular Gruenderzeit corners ----
            if bid in c4_wings:
                wings_polys = c4_wings[bid]
                wing_corners_list = []
                for wi, wp in enumerate(wings_polys):
                    cn, _mt = kbk.oriented_rect_from_poly(wp)
                    cc = [
                        (max(bbox[0] + 0.45, min(bbox[1] - 0.45, float(p[0]))),
                         max(bbox[2] + 0.45, min(bbox[3] - 0.45, float(p[1]))))
                        for p in cn
                    ]
                    # Cycle 5: harden wings against GM_ASPHALT intrusion (shrink each wing clear of road, skip if impossible)
                    cc_clear = _shrink_corners_clear(sc, cc, bbox, pad=0.55)
                    wing_corners_list.append(cc_clear if cc_clear is not None else cc)
                # pick primary wing = largest area (or wing containing shop target / primary street)
                wing_areas = [kbk._poly_area_xz(cc) for cc in wing_corners_list]
                prim_i = max(range(len(wing_corners_list)), key=lambda k: wing_areas[k])
                if sp is not None:
                    tx, tz = float(sp["target"][0]), float(sp["target"][1])
                    for wi, cc in enumerate(wing_corners_list):
                        xs = [p[0] for p in cc]; zs = [p[1] for p in cc]
                        if min(xs) - 3.0 <= tx <= max(xs) + 3.0 and min(zs) - 3.0 <= tz <= max(zs) + 3.0:
                            prim_i = wi
                            break
                for wi, cc in enumerate(wing_corners_list):
                    w_area = wing_areas[wi]
                    is_prim = (wi == prim_i)
                    if w_area < 9.0:
                        continue
                    # secondary wings: lighten ornament, skip sills & non-hero extras to protect GLB budget
                    w_ornate = is_ornate and is_prim
                    w_lite = is_lite or (not is_prim)
                    b_wing = dict(b)
                    b_wing["area_m2"] = w_area
                    t_list = []
                    for _tr in _C4_TURRET_ROWS.get((bid, wi), []):
                        if (bid, wi, int(_tr[2])) in _C4_TURRET_SEL:
                            _tyaw = math.degrees(math.atan2(float(_tr[6]), float(_tr[5])))
                            t_list.append((float(_tr[3]), float(_tr[4]), _tyaw, 0.92))
                    _add_gruenderzeit_building(
                        sc, b_wing, bbox_pad, i * 10 + wi,
                        hero_style=False,
                        shop_spec=(sp if (is_prim and sp is not None) else None),
                        ornate=w_ornate,
                        lite=w_lite,
                        sign_cache=sign_cache,
                        corners_override=cc,
                        skip_collider=True,
                        force_tiny=False,
                        turret=(t_list if t_list else None),
                        party_self_id=f"{bid}#w{wi}",
                        suppress_extras=(not is_prim),
                        bay_div_override=(4.3 if is_prim else 6.0),
                        c5_face=(_C5_PLAZA_FACES.get(bid) if is_prim else None),
                    )
                    # Cycle 4: per-wing collision box (shrink 0.88, clear of asphalt)
                    if w_area >= 30.0:
                        wcx = sum(p[0] for p in cc) / 4.0
                        wcz = sum(p[1] for p in cc) / 4.0
                        we0 = (cc[1][0] - cc[0][0], cc[1][1] - cc[0][1])
                        we1 = (cc[2][0] - cc[1][0], cc[2][1] - cc[1][1])
                        wL0, wL1 = math.hypot(*we0), math.hypot(*we1)
                        if wL0 >= wL1:
                            wcl, wcw, wyaw = wL0 * 0.80, wL1 * 0.80, math.degrees(math.atan2(we0[1], we0[0]))
                        else:
                            wcl, wcw, wyaw = wL1 * 0.80, wL0 * 0.80, math.degrees(math.atan2(we1[1], we1[0]))
                        wry = math.radians(wyaw); wca, wsa = math.cos(wry), math.sin(wry)
                        w_ok = True
                        for _shr in (1.0, 0.88, 0.76, 0.64, 0.52):
                            w_ok = True
                            for su in (-0.5, -0.25, 0.0, 0.25, 0.5):
                                for sv in (-0.5, -0.25, 0.0, 0.25, 0.5):
                                    if sc.is_asphalt(wcx + su * wcl * _shr * wca - sv * wcw * _shr * wsa, wcz + su * wcl * _shr * wsa + sv * wcw * _shr * wca):
                                        w_ok = False; break
                                if not w_ok:
                                    break
                            if w_ok:
                                wcl *= _shr; wcw *= _shr; break
                        if not w_ok:
                            continue
                        if w_ok:
                            wgmin = float(footprint_min_ground_y(sc.fsb, wcx, wcz, footprint_r=1.0))
                            for p_ in cc:
                                g_ = float(footprint_min_ground_y(sc.fsb, float(p_[0]), float(p_[1]), footprint_r=0.8))
                                if g_ < wgmin:
                                    wgmin = g_
                            sc.register_collision_box(
                                f"b_{i:03d}_w{wi}", "building", wcx, wcz, wcl, wcw, wyaw,
                                wgmin, max(3.0, float(b.get("height_m") or 10.0)),
                            )
                # ---- validated courtyard infill connectors tying wings into continuous perimeter blocks ----
                # (non-collider low-cost wall/roof links; height matched to building, flat/shed roof style)
                infills = []
                if bid == "way/36826784":
                    infills = [(4793.5, -7105.0, 4818.0, -7099.5), (4872.7, -7110.0, 4878.0, -7095.0)]
                elif bid == "way/38047668":
                    infills = [(4461.0, -7108.7, 4463.5, -7105.1)]
                elif bid == "way/38539298":
                    infills = [(4527.5, -7106.3, 4531.0, -7104.7)]
                elif bid == "Building_DEHE06180000tl1E":
                    infills = [(4676.0, -7131.8, 4680.0, -7126.8)]
                elif bid == "way/37827090":
                    infills = [(4464.9, -7067.9, 4466.3, -7060.7)]
                elif bid == "Building_DEHE061800018NQU":
                    infills = [(4783.9, -7266.6, 4792.4, -7251.4)]
                for ii, (ix0, iz0, ix1, iz1) in enumerate(infills):
                    if sc.is_asphalt(ix0, iz0) or sc.is_asphalt(ix1, iz0) or sc.is_asphalt(ix1, iz1) or sc.is_asphalt(ix0, iz1):
                        continue
                    ic = [(ix0, iz0), (ix1, iz0), (ix1, iz1), (ix0, iz1)]
                    b_inf = dict(b)
                    b_inf["area_m2"] = abs((ix1 - ix0) * (iz1 - iz0))
                    infill_area = abs((ix1 - ix0) * (iz1 - iz0))
                    _add_gruenderzeit_building(
                        sc, b_inf, bbox_pad, i * 10 + 8 + ii,
                        hero_style=False, shop_spec=None, ornate=False, lite=True,
                        sign_cache=sign_cache, corners_override=ic,
                        skip_collider=True, force_tiny=False,
                        suppress_extras=True,
                    )
                continue

            # ---- Cycle 4/5: single-rect building path (with archway / corner turret / recessed ground-floor bay) ----
            arch_this = (bid in _C4_ARCH_IDS)
            tur_list = []
            for _tr in _C4_TURRET_ROWS.get((bid, 0), []):
                if (bid, int(_tr[1]), int(_tr[2])) in _C4_TURRET_SEL:
                    _tyaw = math.degrees(math.atan2(float(_tr[6]), float(_tr[5])))
                    tur_list.append((float(_tr[3]), float(_tr[4]), _tyaw, 0.92))
            _c5b = None
            if (sp is None and bid in _C5_NONHERO_BAYS and bid not in _C5_NO_BAY_IDS
                    and (b.get("building_type") or "").lower() in ("apartments", "yes")
                    and not arch_this):
                _c5b = _C5_NONHERO_BAYS[bid]
            _add_gruenderzeit_building(
                sc, b, bbox, i,
                hero_style=use_balc,
                shop_spec=sp,
                ornate=is_ornate,
                lite=is_lite,
                sign_cache=sign_cache,
                archway=arch_this,
                turret=(tur_list if tur_list else None),
                c5_bay=_c5b,
            )


        # ---- Cycle 3: continuous single-owner ribbons + feathered free ends ----
        ribbons_c3 = _build_c3_ribbons(c2)
        d_extra = []
        if key == "D_elfW":
            d_extra = _add_d_elfw_gap_crossings(sc, c2)
            ribbons_c3["D_elfW"].extend(d_extra)
        for rb in ribbons_c3.get(key) or []:
            nm = str(rb.get("name") or "")
            if nm.startswith("park_"):
                sig, msl, mcv = 4.0, 0.034, 0.040
            elif nm.startswith("elfN"):
                sig, msl, mcv = 4.0, 0.030, 0.030
            else:
                sig, msl, mcv = 4.2, 0.038, 0.045
            y_st = y_en = None
            if rb.get("pin_start_from"):
                src_pts = [r["pts"] for r in (c2["ribbons"].get("D_elfW") or []) if r.get("name") == rb["pin_start_from"]]
                if src_pts:
                    ys_src = _smooth_ribbon_y(sc, _densify_poly(src_pts[0], 1.0), 4.0, 0.030, 0.030)
                    y_st = ys_src[-1]
            if rb.get("pin_end_from"):
                src_pts = [r["pts"] for r in (c2["ribbons"].get("D_elfW") or []) if r.get("name") == rb["pin_end_from"]]
                if src_pts:
                    ys_src = _smooth_ribbon_y(sc, _densify_poly(src_pts[0], 1.0), 4.0, 0.030, 0.030)
                    y_en = ys_src[0]
            if rb.get("sig") is not None:
                sig, msl, mcv = float(rb["sig"]), float(rb["msl"]), float(rb["mcv"])
            is_park = nm.startswith("park_")
            is_gap_conn = nm.startswith("elfGap")
            _add_ribbon(
                sc, rb["pts"], width=float(rb.get("width", 1.55)), sigma_m=sig, max_slope=msl, max_curv=mcv,
                feather_start=(not is_park and not is_gap_conn), feather_end=(not is_park and not is_gap_conn),
                y_start=y_st, y_end=y_en,
            )

        # ---- C2 tram corridor catenary masts & overhead wires ----
        for m in c2.get("masts") or []:
            mx, mz = float(m[0]), float(m[1])
            if _block_of_point(mx, mz) == key:
                _add_catenary_mast(sc, mx, mz, arm_len=7.0, pole_h=7.6)
        for sp_w in wires.get("spans") or []:
            mid = sp_w.get("mid") or [sp_w["a"][0], sp_w["a"][1]]
            if _block_of_point(float(mid[0]), float(mid[1])) == key:
                for wire in sp_w.get("wires") or []:
                    _add_wire_polyline(sc, wire, "WireDarkDE")

        # ---- C2 NVV stop pylons ----
        for nv in c2.get("nvv") or []:
            if nv.get("block") == key:
                px, pz = float(nv["pos"][0]), float(nv["pos"][1])
                if not sc.is_asphalt(px, pz):
                    furniture_de.add_nvv_stop_pylon(sc, (px, pz), yaw=math.radians(float(nv.get("yaw", 0.0))), add_collider=False)

        # ---- C2 organic hedges (Elfbuchen street frontage) ----
        for idx_h, hp in enumerate(c2["elf_hedges"].get(key) or []):
            pts = _dedupe_pts(hp)
            if len(pts) >= 2 and all(not sc.is_asphalt(p[0], p[1]) for p in pts):
                sc.add_hedge(pts, height=1.15, width=0.80, style="privet_trimmed", seed=200 + block_idx * 10 + idx_h)

        # ---- Block-specific C1/C2 hero props ----
        if key == "A_bebel":
            _add_bebelplatz_plaza(sc, c2, wires)
            sc.add_crosswalk((4375.0, -7096.0), (4374.0, -7066.0), width=3.2, style="zebra")
            sc.add_crosswalk((4428.0, -7072.0), (4428.0, -7100.0), width=3.2, style="zebra")
        elif key == "B_frieden":
            _add_friedenskirche_hero(sc)
            sc.add_crosswalk((4665.0, -7093.0), (4665.0, -7075.0), width=3.2, style="zebra")
            # C1 north-corridor props physically inside B
            if not sc.is_asphalt(4680.0, -7094.0):
                furniture_de.add_hex_concrete_planter(sc, (4680.0, -7094.0), yaw=0.0, with_shrub=True, seed=4680, add_collider=False)
            safe_l_b = [p for p in [(4510.0, -7092.0), (4590.0, -7096.0)] if not sc.is_asphalt(p[0], p[1])]
            if safe_l_b:
                sc.add_lamp_row(safe_l_b, spacing=45.0, style="de_galv_led", min_dedup_m=18.0, height=8.0)
        elif key == "C_north":
            for px, pz in [(4740.0, -7091.5), (4810.0, -7084.0), (4868.0, -7076.0)]:
                if not sc.is_asphalt(px, pz):
                    furniture_de.add_hex_concrete_planter(sc, (px, pz), yaw=0.0, with_shrub=True, seed=int(px), add_collider=False)
            safe_l_c = [p for p in [(4750.0, -7092.0), (4850.0, -7078.0)] if not sc.is_asphalt(p[0], p[1])]
            if safe_l_c:
                sc.add_lamp_row(safe_l_c, spacing=45.0, style="de_galv_led", min_dedup_m=18.0, height=8.0)
        elif key == "D_elfW":
            for seed, hpts in [(51, [(4450.0, -7220.0), (4466.0, -7226.0), (4480.0, -7234.0)])]:
                if all(not sc.is_asphalt(p[0], p[1]) for p in hpts):
                    sc.add_hedge(hpts, height=1.15, width=0.80, style="privet_trimmed", seed=seed)
        elif key == "E_elfE":
            for seed, hpts in [(52, [(4560.0, -7318.0), (4580.0, -7312.0), (4596.0, -7306.0)])]:
                if all(not sc.is_asphalt(p[0], p[1]) for p in hpts):
                    sc.add_hedge(hpts, height=1.15, width=0.80, style="privet_trimmed", seed=seed)
        elif key == "F_east":
            _add_samuel_beckett_park(sc, c2)

        glb = _glb_path(eid)
        print(f"[KS-014] Exporting {glb} ...")
        ok, rep = sc.build_and_verify(glb, max_mib=3.45, raise_on_fail=False)
        print(f"[KS-014] {eid}: ok={ok} size={rep.get('size_mib')} MiB tris={rep.get('triangles') or rep.get('tris')} verts={rep.get('verts')} road_hits={rep.get('road_hits')} lev={rep.get('max_levitation_m')} curb_ok={rep.get('wavy_curb_ok')} masks={len(rep.get('masks', []))}")
        if not ok:
            print(f"[KS-014] WARNING: {eid}: {rep.get('issues') or rep.get('errors')}")
        built_specs.append({
            "scene": sc,
            "id": eid,
            "name": ename,
            "glb": glb,
            "report": rep,
            "extra_masks": extra_masks,
        })

    # ---- Atomic registration of 6 GLBs + 43 preserved C1 native trees + 89 new native trees ----
    print("[KS-014] Registering 6 sub-block GLBs + native trees atomically...")
    supersedes = gt["sector"]["existing_landmark_ids"]
    lm_old = json.load(open(ksh.LANDMARKS_JSON, "r", encoding="utf-8"))
    # Preserve ONLY Cycle 1 native trees (exclude positions already covered by c2 new_trees_by to prevent duplicates)
    new_tree_positions = [
        (float(t["x"]), float(t["z"]))
        for lst in (c2.get("new_trees_by") or {}).values() for t in (lst or [])
    ]
    old_trees = []
    for e in lm_old.get("buildings", []):
        if e.get("sectorId") == SECTOR_ID and "_tree_" in str(e.get("id", "")):
            _tid_num = 0
            try:
                _tid_num = int(str(e.get("id", "")).rsplit("_", 1)[-1])
            except Exception:
                _tid_num = 0
            if _tid_num > 43:
                continue
            ex, ez = float(e.get("x", 0.0)), float(e.get("z", 0.0))
            if any(abs(ex - tx) < 0.5 and abs(ez - tz) < 0.5 for tx, tz in new_tree_positions):
                continue
            rec = dict(e)
            if str(rec.get("id", "")) == "ks014_tree_013":
                # Cycle 5: relocate overhanging Brotgarten-blocking linden 9.8m SW clear of the facade sightline
                rec["x"] = 4496.0
                rec["z"] = -7086.0
                rec["groundAnchor"] = [4496.0, -7086.0]
                rec["y"] = round(float(lm_old.get("buildings") and 181.59), 2)
            old_trees.append(rec)
    old_trees.sort(key=lambda e: str(e.get("id", "")))
    print(f"[KS-014] Preserved C1 native trees: {len(old_trees)}")

    entries: list[dict] = []
    coll_by_id: dict = {}
    forbidden = kbk.collect_retained_other_masks(SECTOR_ID, supersedes=supersedes)
    for spec in built_specs:
        sc = spec["scene"]
        eid = spec["id"]
        rep = spec["report"]
        masks = kbk.make_disjoint_masks(spec["extra_masks"], bbox, forbidden)
        forbidden.extend(masks)
        entry = {
            "id": eid,
            "name": spec["name"],
            "glb": f"landmarks/{os.path.basename(spec['glb'])}",
            "x": round(float(sc.anchor_x), 3),
            "z": round(float(sc.anchor_z), 3),
            "y": round(float(sc.anchor_y), 3),
            "rotY": 0.0,
            "scale": 1.0,
            "radius": round(float(sc.radius), 1),
            "sectorId": SECTOR_ID,
            "groundAnchor": [round(float(sc.anchor_x), 3), round(float(sc.anchor_z), 3)],
            "yOffset": 0.0,
            "yawDeg": 0.0,
        }
        if masks:
            entry["masks"] = masks
        entries.append(entry)
        boxes = list(rep.get("collision_boxes") or getattr(sc, "collision_boxes", []) or [])
        if boxes:
            coll_by_id[eid] = boxes

    tree_entries: list[dict] = []
    tree_idx = len(old_trees)
    for key in ("A_bebel", "B_frieden", "C_north", "D_elfW", "E_elfE", "F_east"):
        for t in c2["new_trees_by"].get(key) or []:
            tree_idx += 1
            kind = str(t.get("kind", "linden")).lower()
            glb_tree = kbk.NATIVE_TREE_GLBS.get(kind, kbk.NATIVE_TREE_GLBS["linden"])
            wx = round(float(t["x"]), 2)
            wz = round(float(t["z"]), 2)
            tree_entries.append({
                "id": f"ks014_tree_{tree_idx:03d}",
                "name": f"KS-014 Tree {kind}",
                "glb": glb_tree,
                "x": wx,
                "z": wz,
                "groundAnchor": [wx, wz],
                "yOffset": -0.06,
                "yawDeg": round((tree_idx * 47.0) % 360.0, 2),
                "scale": round(float(t.get("scale", 1.0)), 3),
                "radius": 24.0,
                "sectorId": SECTOR_ID,
            })

    # Cycle 5: 4 new framing avenue trees along Bebelplatz (validated non-asphalt, >= 8m from existing trees)
    for _nt in _C5_NEW_TREES:
        tree_idx += 1
        _kind = str(_nt.get("kind", "linden")).lower()
        _glb_tree = kbk.NATIVE_TREE_GLBS.get(_kind, kbk.NATIVE_TREE_GLBS["linden"])
        _wx = round(float(_nt["x"]), 2)
        _wz = round(float(_nt["z"]), 2)
        tree_entries.append({
            "id": f"ks014_tree_{tree_idx:03d}",
            "name": f"KS-014 Tree {_kind}",
            "glb": _glb_tree,
            "x": _wx,
            "z": _wz,
            "groundAnchor": [_wx, _wz],
            "yOffset": -0.06,
            "yawDeg": round((tree_idx * 47.0) % 360.0, 2),
            "scale": round(float(_nt.get("scale", 1.0)), 3),
            "radius": 24.0,
            "sectorId": SECTOR_ID,
        })

    entries.extend(old_trees)
    entries.extend(tree_entries)
    print(f"[KS-014] Entries to register: {len(entries)} (6 GLBs + {len(old_trees)} preserved trees + {len(tree_entries)} new trees)")
    res = ksh.register_sector_entries(
        SECTOR_ID, entries, collision_boxes=coll_by_id, supersedes=supersedes,
    )
    print("[KS-014] Registration result keys:", list(res.keys()) if isinstance(res, dict) else res)
    try:
        with open(os.path.join(SDIR, "qa", "shop_faces_cycle_04.json"), "w", encoding="utf-8") as f:
            json.dump(_SHOP_FACE_LOG, f, indent=1)
        print("[KS-014] Shop face placements:", {k: (v["bld"], v["face_ei"], v["L"], v["mid"]) for k, v in _SHOP_FACE_LOG.items()})
    except Exception as _e:
        print("[KS-014] shop face log write failed:", _e)


if __name__ == "__main__":
    build_all()
