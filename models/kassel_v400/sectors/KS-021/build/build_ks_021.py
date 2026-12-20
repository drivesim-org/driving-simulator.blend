#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-021 -- Bad Wilhelmshoehe / Kurhessen-Therme (Tier 1 Hero) Cycle 1 Builder.

Builds 5 disjoint sub-block GLBs (all <= 3.45 MiB) with 5 strictly disjoint
rectangular masks covering the full sector bbox [1350,1900] x [-7100,-6400]:
  1. ks021_therme_hero       -- Bespoke Kurhessen-Therme spa complex, glass rotunda,
                                outdoor thermal pool terrace, Pförtnerhaus, spa outbuildings.
  2. ks021_park_tram_depot   -- Besucherzentrum Bergpark, tram/rail maintenance depot
                                hall, Wilhelmshoehe (Park) tram terminus platforms,
                                shelters, NVV pylons, catenary masts + contact wires.
  3. ks021_klinik_west       -- Habichtswald Akut-Klinik & Hotel Burgfeld bespoke
                                faculties + clinical/villa LoD2 buildings.
  4. ks021_mulang_nw         -- Mulang / Burgfeldstrasse residential quarter with
                                brick apartment tower, Seniorenheim, hedged gardens.
  5. ks021_allee_east_ne     -- Hessischer Rundfunk Studio Kassel & office block,
                                Restaurant Gutshof, 43 m broadcast mast, NE apartments.

Strictly ASCII / English. Zero baked 3D trees (native tree_*_lod1.glb instances only).
"""
from __future__ import annotations

import math
import os
import random
import sys

TOOLS_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools"
for _p in (
    TOOLS_DIR,
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from mapkit import MapScene, furniture_de
from mapkit.architecture import _face_pt
from mapkit.terrain_math import is_asphalt as _is_asph_raw
import kassel_sector_helpers as ksh
import kassel_builder_kit as kbk

SECTOR_ID = "KS-021"
SDIR = ksh.sector_dir(SECTOR_ID)
ASSETS_DIR = ksh.ASSETS_DIR
TILES = [[402, 385], [402, 386], [402, 387], [403, 385], [403, 386], [403, 387]]


def _glb_path(eid: str) -> str:
    return os.path.join(ASSETS_DIR, "landmarks", f"{eid}.glb")


# ==============================================================================
# Material registration
# ==============================================================================

def _register_custom_mats(sc: MapScene) -> None:
    mb = sc.mat_bank
    defs = {
        # Spa / modern architecture
        "SpaGlassBlueDE": ((0.055, 0.115, 0.205), 0.14, 0.42, 0.78),
        "SpaGlassTealDE": ((0.09, 0.20, 0.24), 0.16, 0.30, 0.72),
        "SpaSandstoneDE": ((0.66, 0.49, 0.36), 0.84, 0.0, 0.22),
        "SpaWarmStuccoDE": ((0.80, 0.74, 0.63), 0.86, 0.0, 0.22),
        "SpaTerracottaDE": ((0.50, 0.22, 0.15), 0.80, 0.0, 0.20),
        "SpaCopperRoofDE": ((0.30, 0.50, 0.42), 0.46, 0.32, 0.36),
        "SpaWhiteTrimDE": ((0.86, 0.86, 0.83), 0.76, 0.02, 0.26),
        "SpaWaterDE": ((0.045, 0.33, 0.50), 0.06, 0.15, 0.90),
        "SpaPoolTileDE": ((0.72, 0.77, 0.78), 0.60, 0.0, 0.28),
        "SpaDeckWoodDE": ((0.50, 0.33, 0.19), 0.84, 0.0, 0.20),
        "SpaSilverRoofDE": ((0.72, 0.76, 0.78), 0.32, 0.55, 0.42),
        # Industrial depot / park / timber
        "DepotBrickDE": ((0.47, 0.24, 0.17), 0.88, 0.0, 0.18),
        "DepotConcreteDE": ((0.58, 0.59, 0.58), 0.88, 0.0, 0.20),
        "DepotSteelDoorDE": ((0.22, 0.26, 0.28), 0.62, 0.42, 0.32),
        "DepotRoofDE": ((0.26, 0.28, 0.29), 0.78, 0.18, 0.24),
        "ParkStoneDE": ((0.62, 0.56, 0.46), 0.86, 0.0, 0.20),
        "ParkTimberDE": ((0.44, 0.26, 0.14), 0.80, 0.0, 0.22),
        "ParkRoofMetalDE": ((0.24, 0.26, 0.25), 0.56, 0.50, 0.34),
        # Street & tram
        "TactilePavingDE": ((0.80, 0.68, 0.20), 0.78, 0.0, 0.24),
        "PlatformConcreteDE": ((0.66, 0.67, 0.68), 0.85, 0.0, 0.22),
        "CatenaryWireDE": ((0.10, 0.11, 0.12), 0.55, 0.55, 0.30),
        "CatenaryMastDE": ((0.27, 0.30, 0.31), 0.62, 0.45, 0.30),
        "RM_WhiteStripeDE": ((0.88, 0.88, 0.86), 0.66, 0.0, 0.24),
        # Architecture accents
        "SandstoneTrimDE": ((0.66, 0.56, 0.42), 0.82, 0.0, 0.22),
        "TimberDarkDE": ((0.20, 0.13, 0.08), 0.78, 0.0, 0.22),
        "VerdePatinaDE": ((0.18, 0.40, 0.34), 0.52, 0.20, 0.34),
        "BrickDarkDE": ((0.38, 0.19, 0.14), 0.88, 0.0, 0.18),
        "PlasterIvoryDE": ((0.82, 0.77, 0.67), 0.86, 0.0, 0.22),
        "PlasterOchreDE": ((0.74, 0.60, 0.42), 0.86, 0.0, 0.22),
        "PlasterSageDE": ((0.66, 0.70, 0.64), 0.86, 0.0, 0.22),
        "KlinikTealDE": ((0.10, 0.34, 0.38), 0.50, 0.18, 0.32),
        "KlinikWhiteDE": ((0.87, 0.88, 0.88), 0.74, 0.04, 0.28),
        "KlinikGreyDE": ((0.66, 0.68, 0.69), 0.82, 0.06, 0.24),
        "RoofCopperDE": ((0.30, 0.42, 0.34), 0.58, 0.22, 0.34),
        "MastRedWhiteDE": ((0.78, 0.20, 0.14), 0.52, 0.10, 0.30),
        "SpaParasolDE": ((0.84, 0.78, 0.62), 0.82, 0.0, 0.20),
        "StainlessSteelDE": ((0.70, 0.72, 0.74), 0.34, 0.75, 0.40),
        "DisplayGlassDE": ((0.04, 0.08, 0.12), 0.12, 0.20, 0.80),
        "FlowerRedDE": ((0.62, 0.12, 0.14), 0.88, 0.0, 0.18),
        "FlowerYellowDE": ((0.78, 0.64, 0.14), 0.88, 0.0, 0.18),
        # Historic 1898 Altes Stationsgebaeude / Besucherzentrum + Cycle 3 accents
        "FachwerkRedDE": ((0.30, 0.11, 0.08), 0.84, 0.0, 0.18),
        "SandstoneArcadeDE": ((0.58, 0.34, 0.26), 0.84, 0.0, 0.20),
        "TurretRedRoofDE": ((0.44, 0.14, 0.10), 0.76, 0.0, 0.22),
        "StationCreamDE": ((0.86, 0.79, 0.64), 0.86, 0.0, 0.20),
        "BoardwalkWoodDE": ((0.49, 0.33, 0.19), 0.84, 0.0, 0.20),
        "PoolFloatRedDE": ((0.82, 0.14, 0.12), 0.45, 0.0, 0.30),
        "PoolFloatBlueDE": ((0.10, 0.34, 0.72), 0.45, 0.0, 0.30),
        "DaybedCushionDE": ((0.16, 0.40, 0.44), 0.82, 0.0, 0.20),
        "StationNameBlueDE": ((0.05, 0.13, 0.34), 0.56, 0.0, 0.26),
        # Cycle 4: light flat roofs (replace dark-brown concrete_conc deck), KVG blue tram, clay tennis courts
        "FlatRoofLightDE": ((0.69, 0.71, 0.68), 0.86, 0.0, 0.22),
        "FlatRoofWarmDE": ((0.67, 0.62, 0.54), 0.86, 0.0, 0.22),
        "FlatRoofGreenDE": ((0.36, 0.46, 0.33), 0.88, 0.0, 0.20),
        "FlatRoofZincDE": ((0.58, 0.62, 0.64), 0.52, 0.34, 0.34),
        "KvgBlueDE": ((0.012, 0.145, 0.50), 0.34, 0.12, 0.38),
        "KvgBlueMidDE": ((0.03, 0.24, 0.66), 0.36, 0.10, 0.36),
        "KvgRoofGreyDE": ((0.60, 0.64, 0.67), 0.50, 0.20, 0.34),
        "KvgUnderframeDE": ((0.10, 0.11, 0.12), 0.70, 0.25, 0.28),
        "ClayCourtDE": ((0.52, 0.27, 0.16), 0.90, 0.0, 0.18),
        "CourtFenceDE": ((0.14, 0.22, 0.18), 0.62, 0.40, 0.30),
        # Cycle 5: court dark-green windbreak mesh, pale gravel path, KVG decals, mailbox metal
        "CourtMeshGreenDE": ((0.055, 0.145, 0.095), 0.92, 0.0, 0.10),
        "GravelPaleDE": ((0.69, 0.64, 0.54), 0.92, 0.0, 0.14),
        "KvgDarkTrimDE": ((0.015, 0.028, 0.055), 0.40, 0.28, 0.34),
        "KvgWhiteDecalDE": ((0.90, 0.91, 0.90), 0.46, 0.04, 0.30),
        "MailBoxGreyDE": ((0.28, 0.31, 0.34), 0.54, 0.30, 0.30),
        # Cycle 6: gilt cresting/gold crown, sea-green brine deck windbreak, tram interior/roundel, chalkboard
        "GoldCrestDE": ((0.82, 0.62, 0.16), 0.28, 0.82, 0.46),
        "GoldTrimDE": ((0.72, 0.54, 0.15), 0.36, 0.72, 0.40),
        "SpaGlassSeaGreenDE": ((0.055, 0.235, 0.255), 0.14, 0.24, 0.64),
        "WindowFlowerBoxDE": ((0.28, 0.16, 0.09), 0.80, 0.0, 0.20),
        "ChalkboardWoodDE": ((0.36, 0.22, 0.12), 0.82, 0.0, 0.20),
        "ChalkboardSlateDE": ((0.035, 0.045, 0.055), 0.86, 0.0, 0.16),
        # Cycle 7: Mulang solar PV panels/rails, copper gutters, amber courtyard lanterns, warm spa spotlights
        "SolarPVBlueDE": ((0.025, 0.055, 0.14), 0.16, 0.52, 0.62),
        "SolarFrameDE": ((0.66, 0.69, 0.72), 0.38, 0.65, 0.36),
        "LanternAmberDE": ((0.92, 0.72, 0.36), 0.24, 0.0, 0.52),
        "WarmLampDE": ((1.0, 0.94, 0.74), 0.22, 0.0, 0.52),
        "CopperGutterDE": ((0.34, 0.53, 0.44), 0.42, 0.42, 0.38),
        # Cycle 8: Mulang roof tone variations, pool lane/tile lines, light pool
        "FlatRoofWarm2DE": ((0.56, 0.53, 0.46), 0.88, 0.0, 0.20),
        "FlatRoofGravelDE": ((0.50, 0.54, 0.56), 0.90, 0.0, 0.16),
        "PoolLaneLineDE": ((0.62, 0.86, 0.94), 0.22, 0.0, 0.50),
        "PoolShallowDE": ((0.32, 0.72, 0.84), 0.10, 0.0, 0.84),
        "LightPoolWarmDE": ((0.75, 0.69, 0.56), 0.92, 0.0, 0.18),
        # Cycle 9: Mullang facade shutter/lintel & tram interior hints
        "ShutterSageDE": ((0.22, 0.33, 0.27), 0.78, 0.0, 0.24),
        "ShutterTimberDE": ((0.33, 0.22, 0.14), 0.78, 0.0, 0.24),
        "TramFloorDE": ((0.18, 0.24, 0.34), 0.86, 0.0, 0.18),
    }
    for mname, (rgb, rough, met, spec) in defs.items():
        mb.register_solid_mat(mname, rgb, roughness=rough, metallic=met, spec=spec)


def _add_flat_roof_cap(sc: MapScene, poly_xz: list[tuple[float, float]], eave_y: float, mat: str,
                       inset: float = 0.34, lift: float = 0.055) -> None:
    """Light-colored roof deck membrane laid over the dark flat-roof deck inside the parapet."""
    n = len(poly_xz)
    if n < 3:
        return
    area2 = sum(poly_xz[i][0] * poly_xz[(i + 1) % n][1] - poly_xz[(i + 1) % n][0] * poly_xz[i][1] for i in range(n))
    sgn = 1.0 if area2 >= 0.0 else -1.0
    pts = []
    for i in range(n):
        p0 = poly_xz[(i - 1) % n]; p1 = poly_xz[i]; p2 = poly_xz[(i + 1) % n]
        e0x, e0z = p1[0] - p0[0], p1[1] - p0[1]
        L0 = math.hypot(e0x, e0z) or 1.0
        e1x, e1z = p2[0] - p1[0], p2[1] - p1[1]
        L1 = math.hypot(e1x, e1z) or 1.0
        n0x, n0z = sgn * (-e0z / L0), sgn * (e0x / L0)
        n1x, n1z = sgn * (-e1z / L1), sgn * (e1x / L1)
        nx, nz = n0x + n1x, n0z + n1z
        nl = math.hypot(nx, nz)
        if nl < 1e-4:
            nx, nz, nl = n1x, n1z, 1.0
        nx, nz = nx / nl, nz / nl
        pts.append((p1[0] + nx * inset, p1[1] + nz * inset))
    y = eave_y + 0.16 + lift
    cx = sum(p[0] for p in pts) / n
    cz = sum(p[1] for p in pts) / n
    for i in range(n):
        a = pts[i]; b = pts[(i + 1) % n]
        _wtri(sc, (cx, y, cz), (a[0], y, a[1]), (b[0], y, b[1]), mat, (0.0, 1.0, 0.0))


def _add_roof_skylights(sc: MapScene, cx: float, cz: float, half_w: float, half_d: float, yaw_rad: float,
                        y: float, rows: int = 2, cols: int = 3, pitch_x: float = 4.5, pitch_z: float = 3.5,
                        w: float = 1.9, d: float = 0.9) -> None:
    """Box roof skylight strips with pale curb frames on flat roof decks."""
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    for r in range(rows):
        for k in range(cols):
            lx = (k - (cols - 1) * 0.5) * pitch_x
            lz = (r - (rows - 1) * 0.5) * pitch_z
            wx = cx + lx * c - lz * s
            wz = cz + lx * s + lz * c
            _add_box_local_rot(sc, wx, y + 0.14, wz, w, 0.28, d, yaw_rad, "SpaWhiteTrimDE")
            _add_box_local_rot(sc, wx, y + 0.30, wz, w - 0.24, 0.14, d - 0.20, yaw_rad, "SpaGlassBlueDE")


def _add_pv_panel_flat(sc: MapScene, base_x: float, base_y: float, base_z: float,
                       facing_x: float, facing_z: float, width: float = 2.0, depth: float = 1.15,
                       tilt_deg: float = 20.0, mat: str = "SolarPVBlueDE") -> None:
    """Tilted solar PV module slab whose bottom edge rests at (base_x, base_y, base_z) on a roof deck."""
    fl = math.hypot(facing_x, facing_z) or 1.0
    fx, fz = facing_x / fl, facing_z / fl
    rx, rz = -fz, fx
    t = math.radians(tilt_deg)
    hw = width * 0.5
    bx0 = base_x - rx * hw; bz0 = base_z - rz * hw
    bx1 = base_x + rx * hw; bz1 = base_z + rz * hw
    tx0 = bx0 - fx * depth * math.cos(t); tz0 = bz0 - fz * depth * math.cos(t); ty = base_y + depth * math.sin(t)
    tx1 = bx1 - fx * depth * math.cos(t); tz1 = bz1 - fz * depth * math.cos(t)
    nrm = (fx * math.sin(t), math.cos(t), fz * math.sin(t))
    th = 0.055
    top = [(bx0, base_y, bz0), (bx1, base_y, bz1), (tx1, ty, tz1), (tx0, ty, tz0)]
    bot = [(p[0] - nrm[0] * th, p[1] - nrm[1] * th, p[2] - nrm[2] * th) for p in top]
    _wquad(sc, top, mat, nrm)
    _wquad(sc, [bot[0], bot[3], bot[2], bot[1]], "SolarFrameDE", (-nrm[0], -nrm[1], -nrm[2]))
    for i_e in range(4):
        j_e = (i_e + 1) % 4
        mid = (top[i_e][0] + top[j_e][0], top[i_e][1] + top[j_e][1], top[i_e][2] + top[j_e][2])
        en = (mid[0] - 0.5 * (top[0][0] + top[2][0]), mid[1] - 0.5 * (top[0][1] + top[2][1]), mid[2] - 0.5 * (top[0][2] + top[2][2]))
        _wquad(sc, [top[i_e], bot[i_e], bot[j_e], top[j_e]], "SolarFrameDE", en)


def _add_pv_panel_slope(sc: MapScene, ctr: tuple[float, float, float],
                        u_dir: tuple[float, float, float], v_up: tuple[float, float, float],
                        width: float = 2.0, depth: float = 1.4, mat: str = "SolarPVBlueDE") -> None:
    """Roof-flush solar PV module slab on a pitched roof plane."""
    ux, uy, uz = u_dir
    vx, vy, vz = v_up
    nx = uy * vz - uz * vy
    ny = uz * vx - ux * vz
    nz = ux * vy - uy * vx
    nl = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
    nx, ny, nz = nx / nl, ny / nl, nz / nl
    if ny < 0.0:
        nx, ny, nz = -nx, -ny, -nz
    lift = 0.075
    c = (ctr[0] + nx * lift, ctr[1] + ny * lift, ctr[2] + nz * lift)
    hw, hd = width * 0.5, depth * 0.5
    def pt(su: float, sv: float, dn: float = 0.0):
        return (c[0] + ux * su + vx * sv + nx * dn,
                c[1] + uy * su + vy * sv + ny * dn,
                c[2] + uz * su + vz * sv + nz * dn)
    top = [pt(-hw, -hd), pt(hw, -hd), pt(hw, hd), pt(-hw, hd)]
    bot = [pt(-hw, -hd, -0.06), pt(hw, -hd, -0.06), pt(hw, hd, -0.06), pt(-hw, hd, -0.06)]
    _wquad(sc, top, mat, (nx, ny, nz))
    _wquad(sc, [bot[0], bot[3], bot[2], bot[1]], "SolarFrameDE", (-nx, -ny, -nz))
    for i_e in range(4):
        j_e = (i_e + 1) % 4
        _wquad(sc, [top[i_e], bot[i_e], bot[j_e], top[j_e]], "SolarFrameDE", (ux * 0.3 + vx * 0.3, uy * 0.3 + vy * 0.3, uz * 0.3 + vz * 0.3) if i_e in (0, 2) else (-ux * 0.3 + vx * 0.3, -uy * 0.3 + vy * 0.3, -uz * 0.3 + vz * 0.3))


def _add_satellite_dish(sc: MapScene, wx: float, wy: float, wz: float,
                        dir_x: float, dir_z: float, radius: float = 0.82,
                        tilt_deg: float = 34.0, pedestal_h: float = 1.25,
                        mat_dish: str = "KvgWhiteDecalDE") -> None:
    """Rooftop parabolic satellite / microwave dish on a galvanized steel pedestal."""
    fl = math.hypot(dir_x, dir_z) or 1.0
    fx_, fz_ = dir_x / fl, dir_z / fl
    el = math.radians(tilt_deg)
    nx, ny, nz = fx_ * math.cos(el), math.sin(el), fz_ * math.cos(el)
    # pedestal + base flange (anchored down into roof deck)
    _add_cyl_world(sc, wx, wz, wy - 0.35, wy + pedestal_h, 0.07, "GalvSteelDE", segs=6, cap_top=True)
    _add_box_local_rot(sc, wx, wy + 0.08, wz, 0.42, 0.12, 0.42, 0.0, "DepotSteelDoorDE")
    c_y = wy + pedestal_h + 0.42
    C = (wx - fx_ * 0.10, c_y, wz - fz_ * 0.10)
    # orthonormal basis in dish plane: R = normalize(cross(n, up)), U = cross(R, n)
    rl = math.hypot(nz, nx) or 1.0
    Rx, Ry, Rz = nz / rl, 0.0, -nx / rl
    Ux = Ry * nz - Rz * ny
    Uy = Rz * nx - Rx * nz
    Uz = Rx * ny - Ry * nx
    ul = math.sqrt(Ux * Ux + Uy * Uy + Uz * Uz) or 1.0
    Ux, Uy, Uz = Ux / ul, Uy / ul, Uz / ul
    # slight neck bracket linking pedestal top to dish back
    _add_beam_world3d(sc, (wx, wy + pedestal_h - 0.05, wz), (C[0] - nx * radius * 0.18, C[1] - ny * radius * 0.18, C[2] - nz * radius * 0.18), 0.11, 0.11, "GalvSteelDE")
    apex = (C[0] - nx * radius * 0.24, C[1] - ny * radius * 0.24, C[2] - nz * radius * 0.24)
    focus = (C[0] + nx * radius * 0.50, C[1] + ny * radius * 0.50, C[2] + nz * radius * 0.50)
    segs_d = 8
    rim = []
    for k in range(segs_d):
        a = 2.0 * math.pi * k / segs_d
        rim.append((C[0] + (Rx * math.cos(a) + Ux * math.sin(a)) * radius,
                    C[1] + (Ry * math.cos(a) + Uy * math.sin(a)) * radius,
                    C[2] + (Rz * math.cos(a) + Uz * math.sin(a)) * radius))
    for k in range(segs_d):
        a0 = rim[k]; a1 = rim[(k + 1) % segs_d]
        # concave front (white) + dark grey back shell
        _wtri(sc, apex, a0, a1, mat_dish, (nx, ny, nz))
        _wtri(sc, apex, a1, a0, "KlinikGreyDE", (-nx, -ny, -nz))
    # 3 feed struts to receiver LNB
    for k in (0, 2, 5):
        _add_beam_world3d(sc, rim[k], focus, 0.032, 0.032, "GalvSteelDE")
    _add_box_local_rot(sc, focus[0], focus[1], focus[2], 0.16, 0.20, 0.16, 0.0, "DarkMetalFrameDE")


def _add_lantern_post(sc: MapScene, wx: float, wz: float, base_y: float, height: float = 2.55) -> None:
    """Warm courtyard lantern post: cast-iron base + slim shaft + amber glass lantern with copper cap."""
    _add_cyl_world(sc, wx, wz, base_y - 0.30, base_y + 0.18, 0.115, "CatenaryMastDE", segs=6, cap_top=True)
    _add_cyl_world(sc, wx, wz, base_y + 0.14, base_y + height, 0.045, "CatenaryMastDE", segs=6, cap_top=False)
    _add_box_local_rot(sc, wx, base_y + height + 0.05, wz, 0.26, 0.10, 0.26, 0.0, "CopperGutterDE")
    _add_box_local_rot(sc, wx, base_y + height + 0.26, wz, 0.26, 0.30, 0.26, 0.0, "LanternAmberDE")
    for dx_l, dz_l in ((0.145, 0.145), (-0.145, 0.145), (0.145, -0.145), (-0.145, -0.145)):
        _add_box_local_rot(sc, wx + dx_l, base_y + height + 0.26, wz + dz_l, 0.045, 0.34, 0.045, 0.0, "CatenaryMastDE")
    _add_cone_world(sc, wx, wz, base_y + height + 0.42, base_y + height + 0.66, 0.24, 0.04, "CopperGutterDE", segs=6, cap_top=True)


# ==============================================================================
# Low-level geometry helpers
# ==============================================================================

def _is_asph(sc: MapScene, wx: float, wz: float) -> bool:
    return _is_asph_raw(sc.fsb, float(wx), float(wz))


def _clear_of_asphalt(sc: MapScene, wx: float, wz: float, pad: float = 0.6) -> bool:
    if _is_asph(sc, wx, wz):
        return False
    if pad > 0.0:
        for a in range(8):
            ang = a * math.pi / 4.0
            if _is_asph(sc, wx + pad * math.cos(ang), wz + pad * math.sin(ang)):
                return False
    return True


def _corners_clear_of_asphalt(sc: MapScene, corners: list[tuple[float, float]], pad: float = 0.55) -> bool:
    n = len(corners)
    if n < 3:
        return False
    cx = sum(p[0] for p in corners) / n
    cz = sum(p[1] for p in corners) / n
    for i in range(n):
        p0 = corners[i]
        p1 = corners[(i + 1) % n]
        L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        steps = max(1, int(L / 1.25))
        for k in range(steps + 1):
            t = k / float(steps)
            px = p0[0] + t * (p1[0] - p0[0])
            pz = p0[1] + t * (p1[1] - p0[1])
            if not _clear_of_asphalt(sc, px, pz, pad):
                return False
            # inward sample to make sure interior doesn't straddle asphalt
            ix = px * 0.85 + cx * 0.15
            iz = pz * 0.85 + cz * 0.15
            if _is_asph(sc, ix, iz):
                return False
    return _clear_of_asphalt(sc, cx, cz, pad)


def _shrink_corners_clear(sc: MapScene, corners_raw: list[tuple[float, float]], bbox: list[float], pad: float = 0.55) -> list[tuple[float, float]] | None:
    cx = sum(p[0] for p in corners_raw) / float(len(corners_raw))
    cz = sum(p[1] for p in corners_raw) / float(len(corners_raw))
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


def _shrink_poly_clear(sc: MapScene, poly: list[tuple[float, float]], pad: float = 0.35) -> list[tuple[float, float]] | None:
    cx = sum(p[0] for p in poly) / float(len(poly))
    cz = sum(p[1] for p in poly) / float(len(poly))
    for scale in (1.0, 0.97, 0.94, 0.91, 0.88, 0.85, 0.82, 0.78, 0.74, 0.70, 0.65):
        cand = [(cx + (p[0] - cx) * scale, cz + (p[1] - cz) * scale) for p in poly]
        if kbk._poly_area_xz(cand) < 18.0:
            return None
        if _corners_clear_of_asphalt(sc, cand, pad):
            return cand
    return None


def _safe_spot(sc: MapScene, wx: float, wz: float, pad: float = 0.9, max_r: float = 4.5) -> tuple[float, float] | None:
    if _clear_of_asphalt(sc, wx, wz, pad):
        return (wx, wz)
    for r in (0.8, 1.4, 2.0, 2.8, 3.6, max_r):
        for k in range(12):
            ang = math.tau * k / 12.0
            nx = wx + math.cos(ang) * r
            nz = wz + math.sin(ang) * r
            if _clear_of_asphalt(sc, nx, nz, pad):
                return (nx, nz)
    return None


def _emit_quad(sc: MapScene, fr: dict, u0: float, u1: float, y0: float, y1: float, depth: float, mat: str,
               uv_rect: tuple[float, float, float, float] | None = None) -> None:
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
        wx = cx + lx * c - lz * s
        wz = cz + lx * s + lz * c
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


def _add_cyl_world(sc: MapScene, wx: float, wz: float, wy0: float, wy1: float, radius: float, mat: str, segs: int = 10, cap_top: bool = True) -> None:
    lx, ly, lz0 = sc.to_local(wx, wy0, wz)
    _, _, lz1 = sc.to_local(wx, wy1, wz)
    sc.mesh.add_cylinder_world(lx, ly, lz0, lz1, radius, mat, segs=segs, cap_top=cap_top, cap_bottom=False)


def _add_beam_world3d(sc: MapScene, p0: tuple[float, float, float], p1: tuple[float, float, float],
                      w: float = 0.065, h: float = 0.065, mat: str = "GalvSteelDE") -> None:
    """True 3D rectangular beam between two world points (for diagonal pantograph arms & braces)."""
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    L = math.sqrt(dx * dx + dy * dy + dz * dz)
    if L < 1e-4:
        return
    ux, uy, uz = dx / L, dy / L, dz / L
    if abs(uy) < 0.92:
        rx, ry, rz = uz, 0.0, -ux
        rl = math.hypot(rx, rz) or 1.0
        rx /= rl; rz /= rl
        vx = ry * uz - rz * uy
        vy = rz * ux - rx * uz
        vz = rx * uy - ry * ux
    else:
        rx, ry, rz = 1.0, 0.0, 0.0
        vx, vy, vz = 0.0, uz, -uy
        vl = math.sqrt(vx * vx + vy * vy + vz * vz) or 1.0
        vx /= vl; vy /= vl; vz /= vl
    hw, hh = w * 0.5, h * 0.5
    def pt(su: float, sv: float, sw: float) -> tuple[float, float, float]:
        return (
            p0[0] + ux * su + rx * sv + vx * sw,
            p0[1] + uy * su + ry * sv + vy * sw,
            p0[2] + uz * su + rz * sv + vz * sw,
        )
    a0 = pt(0.0, -hw, -hh); a1 = pt(0.0, hw, -hh); a2 = pt(0.0, hw, hh); a3 = pt(0.0, -hw, hh)
    b0 = pt(L, -hw, -hh); b1 = pt(L, hw, -hh); b2 = pt(L, hw, hh); b3 = pt(L, -hw, hh)
    quads = (
        ([a0, a1, b1, b0], (-vx, -vy, -vz)),
        ([a1, a2, b2, b1], (rx, ry, rz)),
        ([a2, a3, b3, b2], (vx, vy, vz)),
        ([a3, a0, b0, b3], (-rx, -ry, -rz)),
    )
    for q, nrm in quads:
        _wquad(sc, q, mat, nrm)
    # End caps
    _wquad(sc, [a0, a3, a2, a1], mat, (-ux, -uy, -uz))
    _wquad(sc, [b0, b1, b2, b3], mat, (ux, uy, uz))


def _add_arc_roof_shell(sc: MapScene, cx: float, cy: float, cz: float, length: float, width: float,
                        rise: float, yaw_rad: float, mat: str, segs: int = 4, cap_ends: bool = True) -> None:
    """Rounded arched roof cap along local X (length) across width with elliptical crown rise."""
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    hl = length * 0.5
    hw = width * 0.5
    def wpt(u: float, v: float, lift: float) -> tuple[float, float, float]:
        return (cx + c * u - s * v, cy + lift, cz + s * u + c * v)
    # Build arc points across v from -hw to +hw
    arc_pts = []
    for k in range(segs + 1):
        t = -1.0 + 2.0 * k / float(segs)
        v = hw * t
        lift = rise * math.sqrt(max(0.0, 1.0 - t * t * 0.92))
        arc_pts.append((v, lift))
    # Slight shoulder inset at top ends so roof blends into body sides
    for k in range(segs):
        v0, l0 = arc_pts[k]
        v1, l1 = arc_pts[k + 1]
        p00 = wpt(-hl, v0, l0); p01 = wpt(-hl, v1, l1)
        p10 = wpt(hl, v0, l0); p11 = wpt(hl, v1, l1)
        # outward radial normal in local (v, lift) -> world
        nm_l = (-(l0 + l1) * 0.25, max(0.8, rise))
        # For side walls normal outward is sideways: approximate normal as (v_mid, lift + 0.3)
        vmid = 0.5 * (v0 + v1)
        lmid = 0.5 * (l0 + l1) + 0.15
        nx = c * 0.0 - s * (vmid)
        nz = s * 0.0 + c * (vmid)
        nrm = (nx * 0.4, rise + 0.35, nz * 0.4)
        _wquad(sc, [p00, p10, p11, p01], mat, nrm)
    if cap_ends:
        for u_end, sgn in ((-hl, -1.0), (hl, 1.0)):
            ctr = wpt(u_end, 0.0, 0.0)
            for k in range(segs):
                v0, l0 = arc_pts[k]
                v1, l1 = arc_pts[k + 1]
                _wtri(sc, ctr, wpt(u_end, v0, l0), wpt(u_end, v1, l1), mat, (c * sgn, 0.0, s * sgn))


def _draw_clock_dial(im, dr, w, h) -> None:
    """Heritage 1898 station clock face: ivory enamel dial with subtle corner patina, gold rim,
    minute track, gilt hour dots, Roman numerals & 10:10 hands."""
    import math as _m
    cx = cy = w * 0.5
    r = w * 0.47
    dr.rectangle([0, 0, w, h], fill=(176, 138, 58))
    # subtle patina / aging streaks at the 4 corners of the enamel plate
    patina = [(196, 184, 156), (206, 196, 170)]
    dr.rectangle([0, 0, w, h], fill=(150, 118, 52))
    dr.ellipse([w * 0.012, h * 0.012, w * 0.988, h * 0.988], fill=(238, 231, 212), outline=(182, 142, 60), width=8)
    # aged enamel corner wedges (subtle brownish-beige patina near gold bezel)
    for (px0, py0, px1, py1) in ((0, 0, int(w * 0.30), int(h * 0.30)),
                                 (int(w * 0.70), 0, w, int(h * 0.30)),
                                 (0, int(h * 0.70), int(w * 0.30), h),
                                 (int(w * 0.70), int(h * 0.70), w, h)):
        dr.ellipse([px0, py0, px1, py1], fill=(224, 213, 186))
    dr.ellipse([w * 0.05, h * 0.05, w * 0.95, h * 0.95], fill=(244, 240, 226), outline=(186, 146, 62), width=6)
    # faint age ring & hairline craquelure arcs
    dr.ellipse([w * 0.16, h * 0.16, w * 0.84, h * 0.84], outline=(214, 204, 180), width=1)
    dr.ellipse([w * 0.095, h * 0.095, w * 0.905, h * 0.905], outline=(30, 26, 22), width=2)
    dr.ellipse([w * 0.215, h * 0.215, w * 0.785, h * 0.785], outline=(38, 33, 28), width=1)
    for k in range(60):
        a = _m.radians(k * 6.0)
        r0 = r * (0.83 if k % 5 == 0 else 0.88)
        r1 = r * 0.955 if k % 5 == 0 else r * 0.935
        x0 = cx + _m.sin(a) * r0; y0 = cy - _m.cos(a) * r0
        x1 = cx + _m.sin(a) * r1; y1 = cy - _m.cos(a) * r1
        wid = 3 if k % 15 == 0 else (2 if k % 5 == 0 else 1)
        dr.line([x0, y0, x1, y1], fill=(28, 24, 20), width=wid)
    # gilt hour-marker dots between the minute track and the inner numeral ring
    for k in range(12):
        a = _m.radians(k * 30.0)
        rr = r * 0.80
        gx = cx + _m.sin(a) * rr; gy = cy - _m.cos(a) * rr
        gd = 3 if k % 3 == 0 else 2
        dr.ellipse([gx - gd, gy - gd, gx + gd, gy + gd], fill=(172, 130, 42))
    try:
        from PIL import ImageFont
        font = ImageFont.truetype("/usr/share/fonts/liberation/LiberationSerif-Bold.ttf", int(w * 0.115))
    except Exception:
        font = None
    nums = ["XII", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI"]
    for k, num in enumerate(nums):
        a = _m.radians(k * 30.0)
        rr = r * 0.64
        x = cx + _m.sin(a) * rr; y = cy - _m.cos(a) * rr
        if font is not None:
            bb = dr.textbbox((0, 0), num, font=font)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            dr.text((x - tw * 0.5 - bb[0], y - th * 0.5 - bb[1]), num, fill=(22, 18, 15), font=font)
        else:
            dr.text((x - 8, y - 6), num, fill=(22, 18, 15))
    # 10:10 heritage hands
    def _hand(ang_deg: float, length: float, half_w: float, tail: float = 0.06) -> None:
        a = _m.radians(ang_deg)
        dx_, dy_ = _m.sin(a), -_m.cos(a)
        px_, py_ = -dy_, dx_
        L = r * length; hw_ = w * half_w; tl_ = r * tail
        pts = [
            (cx + dx_ * L, cy + dy_ * L),
            (cx + px_ * hw_, cy + py_ * hw_),
            (cx - dx_ * tl_, cy - dy_ * tl_),
            (cx - px_ * hw_, cy - py_ * hw_),
        ]
        dr.polygon(pts, fill=(24, 20, 16))
    _hand(305.0, 0.40, 0.022)
    _hand(60.0, 0.62, 0.016)
    dr.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=(186, 146, 62), outline=(24, 20, 16), width=2)


def _add_radial_quad(sc: MapScene, cx: float, cy: float, cz: float, tx: float, tz: float,
                     nx: float, nz: float, hw: float, hh: float, mat: str) -> None:
    """Vertical world-space quad centered at (cx,cy,cz), right vector (tx,tz), outward normal (nx,nz)."""
    p0 = (cx - tx * hw, cy - hh, cz - tz * hw)
    p1 = (cx + tx * hw, cy - hh, cz + tz * hw)
    p2 = (cx + tx * hw, cy + hh, cz + tz * hw)
    p3 = (cx - tx * hw, cy + hh, cz - tz * hw)
    pts_l = [sc.to_local(*p) for p in (p0, p1, p2, p3)]
    e1 = (pts_l[1][0] - pts_l[0][0], pts_l[1][1] - pts_l[0][1], pts_l[1][2] - pts_l[0][2])
    e2 = (pts_l[2][0] - pts_l[0][0], pts_l[2][1] - pts_l[0][1], pts_l[2][2] - pts_l[0][2])
    fnx = e1[1] * e2[2] - e1[2] * e2[1]
    fny = e1[2] * e2[0] - e1[0] * e2[2]
    if fnx * nx + fny * (-nz) < 0.0:
        pts_l = [pts_l[1], pts_l[0], pts_l[3], pts_l[2]]
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts_l], mat,
                     uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)


def _make_pil_sign_tex(sc: MapScene, tag: str, w: int, h: int, draw_fn) -> str | None:
    """Create a crisp baseline SOF0 PIL texture registered as a ShopSign_* procedural material."""
    try:
        import hashlib
        from PIL import Image, ImageDraw
        key = "ShopSign_" + hashlib.md5(f"{tag}|{w}|{h}".encode("utf-8")).hexdigest()[:8]
        path = os.path.join(sc.mat_bank.cache_dir, f"mk_{key}.jpg")
        im = Image.new("RGB", (w, h), (24, 34, 48))
        dr = ImageDraw.Draw(im)
        draw_fn(im, dr, w, h)
        im.save(path, format="JPEG", quality=88, progressive=False, subsampling=0)
        sc.mat_bank._proc_files[key] = path
        return key
    except Exception:
        return None


def _add_entry_stoop_and_mail(sc: MapScene, fr: dict, u_c: float, y_plinth: float, floor_h: float,
                              frame_mat: str = "WhiteFrameDE", with_canopy: bool = True) -> None:
    """Ground-floor German apartment entry: projecting stone stoop steps, canopy, and wall mailbox bank."""
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]
    nrm_out = (nx, 0.0, nz)
    nrm_l = (-ux, 0.0, -uz)
    nrm_r = (ux, 0.0, uz)
    sw = 0.76     # half-width of stoop
    proj = 0.82   # stoop projection
    # Step 1 (lower, wider) & Step 2 (landing) as oriented boxes via facade quads
    def _stoop_box(u0: float, u1: float, y0: float, y1: float, d0: float, d1: float, mat: str) -> None:
        # top face
        _wquad(sc, [_face_pt(fr, u0, y1, d0), _face_pt(fr, u1, y1, d0),
                    _face_pt(fr, u1, y1, d1), _face_pt(fr, u0, y1, d1)], mat, (0.0, 1.0, 0.0))
        # front face
        _emit_quad(sc, fr, u0, u1, y0, y1, d1, mat)
        # left/right cheeks
        _wquad(sc, [_face_pt(fr, u0, y0, d0), _face_pt(fr, u0, y0, d1),
                    _face_pt(fr, u0, y1, d1), _face_pt(fr, u0, y1, d0)], mat, nrm_l)
        _wquad(sc, [_face_pt(fr, u1, y0, d0), _face_pt(fr, u1, y0, d1),
                    _face_pt(fr, u1, y1, d1), _face_pt(fr, u1, y1, d0)], mat, nrm_r)
    y_step = max(0.24, y_plinth - 0.52)
    _stoop_box(u_c - sw - 0.14, u_c + sw + 0.14, y_step - 0.14, y_step + 0.16, 0.0, proj + 0.36, "concrete_conc")
    _stoop_box(u_c - sw, u_c + sw, y_step + 0.12, y_plinth + 0.04, 0.0, proj, "concrete_conc")
    # Slim canopy slab above entry
    if with_canopy:
        y_can = y_plinth + min(2.38, floor_h - 0.65)
        _wquad(sc, [_face_pt(fr, u_c - sw - 0.08, y_can, 0.02), _face_pt(fr, u_c + sw + 0.08, y_can, 0.02),
                    _face_pt(fr, u_c + sw + 0.08, y_can - 0.05, 0.95), _face_pt(fr, u_c - sw - 0.08, y_can - 0.05, 0.95)],
               frame_mat, (0.0, 1.0, 0.0))
        _emit_quad(sc, fr, u_c - sw - 0.08, u_c + sw + 0.08, y_can - 0.20, y_can - 0.05, 0.95, frame_mat)
    # Mailbox / intercom bank mounted on wall right of entry (u_c + sw + 0.35)
    mu = u_c + sw + 0.46
    my0 = y_plinth + 0.92
    my1 = y_plinth + 1.58
    mw = 0.24
    # box body (front face at depth 0.14)
    _emit_quad(sc, fr, mu - mw, mu + mw, my0, my1, 0.14, "MailBoxGreyDE")
    # top & side returns
    _wquad(sc, [_face_pt(fr, mu - mw, my1, 0.02), _face_pt(fr, mu + mw, my1, 0.02),
                _face_pt(fr, mu + mw, my1, 0.14), _face_pt(fr, mu - mw, my1, 0.14)], "MailBoxGreyDE", (0.0, 1.0, 0.0))
    _wquad(sc, [_face_pt(fr, mu - mw, my0, 0.02), _face_pt(fr, mu - mw, my0, 0.14),
                _face_pt(fr, mu - mw, my1, 0.14), _face_pt(fr, mu - mw, my1, 0.02)], "MailBoxGreyDE", nrm_l)
    # 3 silver mail slot bars
    for si in range(3):
        ys = my0 + 0.14 + si * 0.18
        _emit_quad(sc, fr, mu - mw + 0.04, mu + mw - 0.04, ys, ys + 0.05, 0.155, "StainlessSteelDE")


def _add_blade_sign(sc: MapScene, fr: dict, u_c: float, y0: float, y1: float, proj: float,
                    width: float, height: float, sign_key: str, backing_mat: str = "StationNameBlueDE") -> None:
    """Projecting hanging shop blade sign perpendicular to facade with slim iron bracket."""
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]
    # Bracket arm from wall at (u_c, y1+0.25) outward along normal
    px0, py0, pz0 = _face_pt(fr, u_c, y1 + 0.22, 0.02)
    px1, py1, pz1 = _face_pt(fr, u_c, y1 + 0.22, proj)
    _add_beam_world3d(sc, (px0, py0, pz0), (px1, py1, pz1), 0.05, 0.05, "DarkMetalFrameDE")
    # Sign panel centered at proj*0.62 outward from wall, spanning u_c..u_c+width, y0..y1
    u0, u1 = u_c + 0.06, u_c + 0.06 + width
    d0, d1 = proj * 0.16, proj * 0.96
    # panel thickness backing box
    p00 = _face_pt(fr, u0, y0, d0); p10 = _face_pt(fr, u1, y0, d0)
    p11 = _face_pt(fr, u1, y1, d0); p01 = _face_pt(fr, u0, y1, d0)
    p00b = _face_pt(fr, u0, y0, d1); p10b = _face_pt(fr, u1, y0, d1)
    p11b = _face_pt(fr, u1, y1, d1); p01b = _face_pt(fr, u0, y1, d1)
    # thin solid box: front (+u), back (-u), top, bottom, wall-facing side
    for quad, nrm in (
        ([p10, p10b, p11b, p11], (ux, 0.0, uz)),
        ([p00, p01, p01b, p00b], (-ux, 0.0, -uz)),
        ([p01, p11, p11b, p01b], (0.0, 1.0, 0.0)),
        ([p00, p00b, p10b, p10], (0.0, -1.0, 0.0)),
        ([p00, p01, p11, p10], (-nx, 0.0, -nz)),
        ([p00b, p10b, p11b, p01b], (nx, 0.0, nz)),
    ):
        _wpoly(sc, quad, backing_mat, nrm)
    # crisp sign faces on both perpendicular sides (+u and -u) slightly proud
    for sgn, uu in ((1.0, u1 + 0.012), (-1.0, u0 - 0.012)):
        q = [_face_pt(fr, uu, y0 + 0.05, d0 + 0.04),
             _face_pt(fr, uu, y0 + 0.05, d1 - 0.04),
             _face_pt(fr, uu, y1 - 0.05, d1 - 0.04),
             _face_pt(fr, uu, y1 - 0.05, d0 + 0.04)]
        nrm = (ux * sgn, 0.0, uz * sgn)
        # guarantee face winding agrees with normal
        lpts = [sc.to_local(*p) for p in q]
        e1 = (lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1], lpts[1][2] - lpts[0][2])
        e2 = (lpts[2][0] - lpts[0][0], lpts[2][1] - lpts[0][1], lpts[2][2] - lpts[0][2])
        fn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
        if fn[0] * nrm[0] + fn[2] * nrm[2] < 0.0:
            lpts = [lpts[0], lpts[3], lpts[2], lpts[1]]
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in lpts], sign_key,
                         uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)


def _add_balcony_3d(sc: MapScene, fr: dict, u_c: float, width: float, y_floor: float,
                    depth: float = 1.22, mat_rail: str = "DarkMetalFrameDE",
                    mat_slab: str = "plinth_dark_de") -> None:
    """True 3D projecting German apartment balcony with slab, side cheeks & picket metal railing."""
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]
    hw = width * 0.5
    u0, u1 = u_c - hw, u_c + hw
    slab_y = y_floor - 0.14
    rail_h = 1.02
    # slab top
    _wquad(sc, [_face_pt(fr, u0, slab_y, 0.02), _face_pt(fr, u1, slab_y, 0.02),
                _face_pt(fr, u1, slab_y, depth), _face_pt(fr, u0, slab_y, depth)], mat_slab, (0.0, 1.0, 0.0))
    # slab underside & front fascia
    _wquad(sc, [_face_pt(fr, u0, slab_y - 0.16, 0.02), _face_pt(fr, u1, slab_y - 0.16, 0.02),
                _face_pt(fr, u1, slab_y - 0.16, depth), _face_pt(fr, u0, slab_y - 0.16, depth)], mat_slab, (0.0, -1.0, 0.0))
    _emit_quad(sc, fr, u0, u1, slab_y - 0.16, slab_y, depth, mat_slab)
    # side slabs
    _wquad(sc, [_face_pt(fr, u0, slab_y - 0.14, 0.02), _face_pt(fr, u0, slab_y - 0.14, depth),
                _face_pt(fr, u0, slab_y, depth), _face_pt(fr, u0, slab_y, 0.02)], mat_slab, (-ux, 0.0, -uz))
    _wquad(sc, [_face_pt(fr, u1, slab_y - 0.14, 0.02), _face_pt(fr, u1, slab_y - 0.14, depth),
                _face_pt(fr, u1, slab_y, depth), _face_pt(fr, u1, slab_y, 0.02)], mat_slab, (ux, 0.0, uz))
    # metal railing: top rail, bottom rail, vertical posts & balusters along front and returns
    top_y = y_floor + rail_h
    bot_y = y_floor + 0.10
    # front rail bars (solid slim boxes via quads)
    _emit_quad(sc, fr, u0, u1, top_y - 0.06, top_y, depth + 0.02, mat_rail)
    _emit_quad(sc, fr, u0, u1, bot_y, bot_y + 0.05, depth + 0.005, mat_rail)
    # front balusters (5 slim vertical)
    n_b = max(4, int(round(width / 0.34)))
    for bi in range(n_b + 1):
        ub = u0 + (u1 - u0) * bi / float(n_b)
        _emit_quad(sc, fr, ub - 0.028, ub + 0.028, bot_y, top_y, depth, mat_rail)
    # side return rails & corner/front posts
    for u_side, nrm_s in ((u0, (-ux, 0.0, -uz)), (u1, (ux, 0.0, uz))):
        # top & bottom side rails
        _wquad(sc, [_face_pt(fr, u_side, top_y - 0.06, 0.02), _face_pt(fr, u_side, top_y - 0.06, depth),
                    _face_pt(fr, u_side, top_y, depth), _face_pt(fr, u_side, top_y, 0.02)], mat_rail, nrm_s)
        _wquad(sc, [_face_pt(fr, u_side, bot_y, 0.02), _face_pt(fr, u_side, bot_y, depth),
                    _face_pt(fr, u_side, bot_y + 0.05, depth), _face_pt(fr, u_side, bot_y + 0.05, 0.02)], mat_rail, nrm_s)
        # mid side baluster
        um_s, nrm_m = (u_side, nrm_s)
        _wquad(sc, [_face_pt(fr, um_s, bot_y, depth * 0.5 - 0.025), _face_pt(fr, um_s, bot_y, depth * 0.5 + 0.025),
                    _face_pt(fr, um_s, top_y, depth * 0.5 + 0.025), _face_pt(fr, um_s, top_y, depth * 0.5 - 0.025)],
               mat_rail, nrm_m)
        # front corner post
        _emit_quad(sc, fr, u_side - 0.035, u_side + 0.035, bot_y - 0.04, top_y + 0.04, depth, mat_rail)
    # French balcony door dark glass + frame seated proud of wall quad windows/sills
    _emit_quad(sc, fr, u_c - 0.62, u_c + 0.62, y_floor + 0.04, y_floor + 2.20, 0.095, "THA7WindowAtlasDE",
               uv_rect=(0.05, 0.05, 0.45, 0.95))
    _emit_quad(sc, fr, u_c - 0.035, u_c + 0.035, y_floor + 0.04, y_floor + 2.20, 0.110, "WhiteFrameDE")
    _emit_quad(sc, fr, u_c - 0.66, u_c + 0.66, y_floor - 0.02, y_floor + 0.08, 0.125, "SandstoneTrimDE")
    # Cycle 6: timber window flower box with geraniums hung on front balcony rail
    _add_balcony_flowerbox(sc, fr, u_c, width, y_floor, depth=depth, seed=int(abs(u_c * 37.0) + int(abs(y_floor * 11.0))))


def _add_allee_shopfront(sc: MapScene, fr: dict, L: float, y_plinth: float, floor_h: float,
                         text: str, bg_rgb: tuple[int, int, int], fg_rgb: tuple[int, int, int],
                         awning_mat: str | None = None, with_blade: bool = False) -> None:
    """Crisp German shopfront: dark glass storefront with mullions/door, bold PIL fascia sign, optional blade sign & awning."""
    if L < 5.2:
        return
    u0, u1 = 0.45, L - 0.45
    y_bot = y_plinth + 0.16
    y_top_gl = y_plinth + min(2.52, floor_h - 0.42)
    # storefront glazing with warm active interior display texture & plinth kick seated proud (0.090+) over original wall quads
    disp_key = _make_shop_display_tex(sc, text, bg_rgb)
    if disp_key:
        _emit_quad(sc, fr, u0, u1, y_bot, y_top_gl, 0.090, disp_key, uv_rect=(0.0, 0.0, 1.0, 1.0))
    else:
        _emit_quad(sc, fr, u0, u1, y_bot, y_top_gl, 0.090, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
    _emit_quad(sc, fr, u0, u1, y_plinth, y_bot + 0.14, 0.098, "plinth_dark_de")
    # Decorative painted stall-riser band (matching fascia accent) along lower storefront apron
    _emit_quad(sc, fr, u0 + 0.05, u1 - 0.05, y_bot + 0.14, y_bot + 0.40, 0.096, "DarkMetalFrameDE")
    # dark metal mullions + transom
    n_mull = max(2, int(round((u1 - u0) / 2.15)))
    for mi in range(n_mull + 1):
        um = u0 + (u1 - u0) * mi / float(n_mull)
        _emit_quad(sc, fr, um - 0.055, um + 0.055, y_bot, y_top_gl, 0.105, "DarkMetalFrameDE")
    _emit_quad(sc, fr, u0, u1, y_top_gl - 0.17, y_top_gl - 0.05, 0.105, "DarkMetalFrameDE")
    # glass double entry door with white stiles near 32% mark
    u_door = u0 + (u1 - u0) * 0.32
    _emit_quad(sc, fr, u_door - 0.58, u_door + 0.58, y_plinth + 0.06, y_top_gl - 0.10, 0.112, "DisplayGlassDE")
    _emit_quad(sc, fr, u_door - 0.61, u_door - 0.51, y_plinth + 0.06, y_top_gl - 0.10, 0.120, "WhiteFrameDE")
    _emit_quad(sc, fr, u_door + 0.51, u_door + 0.61, y_plinth + 0.06, y_top_gl - 0.10, 0.120, "WhiteFrameDE")
    _emit_quad(sc, fr, u_door - 0.035, u_door + 0.035, y_plinth + 0.06, y_top_gl - 0.10, 0.120, "WhiteFrameDE")
    # Bold PIL fascia sign board with slim dark frame
    try:
        key = sc.mat_bank.make_shop_sign_tex(text, bg_rgb=bg_rgb, fg_rgb=fg_rgb)
    except Exception:
        key = None
    y_fas0 = y_top_gl + 0.08
    y_fas1 = min(y_plinth + floor_h - 0.10, y_fas0 + 0.58)
    if y_fas1 - y_fas0 >= 0.38:
        _emit_quad(sc, fr, u0 - 0.05, u1 + 0.05, y_fas0 - 0.05, y_fas1 + 0.05, 0.115, "DarkMetalFrameDE")
        if key:
            _emit_quad(sc, fr, u0 + 0.08, u1 - 0.08, y_fas0, y_fas1, 0.135, key, uv_rect=(0.0, 0.0, 1.0, 1.0))
        else:
            _emit_quad(sc, fr, u0 + 0.08, u1 - 0.08, y_fas0, y_fas1, 0.135, "StationNameBlueDE")
    if awning_mat and L >= 6.5:
        _add_awning(sc, fr, u0 + 0.2, u1 - 0.2, y_fas1 + 0.02, proj=1.05, mat=awning_mat)
    if with_blade and key:
        _add_blade_sign(sc, fr, u0 + (u1 - u0) * 0.72, y_fas0 - 0.02, y_fas0 + 0.34, proj=1.22, width=0.14, height=0.34,
                        sign_key=key, backing_mat="DarkMetalFrameDE")


def _add_clock_and_gold_crown(sc: MapScene, tx: float, tz: float, y_eave: float, y_spire_top: float,
                              r_up: float) -> None:
    """1898 heritage station clock dials on octagonal turret drum + gilded roof spine & finial weathervane crown."""
    # Cycle 7: crisp PIL-drawn heritage station clock faces (ivory enamel, gold rim, minute track, Roman numerals I-XII, 10:10 hands)
    dial_key = _make_pil_sign_tex(sc, "clock_dial_1898", 256, 256, _draw_clock_dial)
    y_clk = y_eave - 0.74
    r_clk = r_up + 0.14
    for k in range(4):
        ang = k * math.pi * 0.5
        dx, dz = math.cos(ang), math.sin(ang)
        px_ = tx + dx * r_clk
        pz_ = tz + dz * r_clk
        yaw_c = math.atan2(dz, dx)
        # Gold bezel drum (8-seg slim cylinder; apothem 0.36*cos22.5 = 0.3326)
        _add_cyl_world(sc, px_, pz_, y_clk - 0.34, y_clk + 0.34, 0.36, "GoldCrestDE", segs=8, cap_top=True)
        # Proud dark-rimmed porcelain dial slab projecting in front of the bezel flat
        _add_box_local_rot(sc, px_ + dx * 0.325, y_clk, pz_ + dz * 0.325, 0.075, 0.62, 0.62, yaw_c, "KvgWhiteDecalDE")
        if dial_key:
            # Face plane proud of porcelain body: right vector for viewer = (dz, -dx)
            _add_radial_quad(sc, px_ + dx * 0.372, y_clk, pz_ + dz * 0.372, dz, -dx, dx, dz,
                             0.295, 0.295, dial_key)
        else:
            _add_box_local_rot(sc, px_ + dx * 0.372, y_clk + 0.08, pz_ + dz * 0.372, 0.045, 0.21, 0.025, yaw_c, "ChalkboardSlateDE")
            _add_box_local_rot(sc, px_ + dx * 0.372 - dz * 0.06, y_clk - 0.02, pz_ + dz * 0.372 + dx * 0.06, 0.16, 0.045, 0.025, yaw_c, "ChalkboardSlateDE")
        # small gilt hub boss
        _add_box_local_rot(sc, px_ + dx * 0.392, y_clk, pz_ + dz * 0.392, 0.035, 0.075, 0.075, yaw_c, "GoldCrestDE")
        # Cycle 10: carved sandstone corner spandrel brackets + upper/lower pediment mouldings framing each dial
        for sgn_s in (-1.0, 1.0):
            bx_s = px_ + dx * 0.315 - dz * sgn_s * 0.36
            bz_s = pz_ + dz * 0.315 + dx * sgn_s * 0.36
            _add_box_local_rot(sc, bx_s, y_clk + 0.365, bz_s, 0.10, 0.09, 0.16, yaw_c, "SandstoneTrimDE")
            _add_box_local_rot(sc, bx_s, y_clk - 0.365, bz_s, 0.10, 0.09, 0.16, yaw_c, "SandstoneTrimDE")
        _add_box_local_rot(sc, px_ + dx * 0.33, y_clk + 0.425, pz_ + dz * 0.33, 0.09, 0.09, 0.86, yaw_c, "SandstoneTrimDE")
        _add_box_local_rot(sc, px_ + dx * 0.33, y_clk - 0.425, pz_ + dz * 0.33, 0.09, 0.09, 0.86, yaw_c, "SandstoneTrimDE")
    # Cycle 10: small sandstone dentil blocks & gilt keys spaced around the drum cornice under the eave ring
    for k_d in range(16):
        ang_d = 2.0 * math.pi * k_d / 16.0
        ddx, ddz = math.cos(ang_d), math.sin(ang_d)
        r_d = r_up + 0.43
        _add_box_local_rot(sc, tx + ddx * r_d, y_eave - 0.055, tz + ddz * r_d,
                           0.11, 0.085, 0.11, math.atan2(ddz, ddx), "GoldCrestDE" if k_d % 4 == 0 else "SandstoneTrimDE")
    # Cycle 11: gilded console scroll brackets under the drum base between the dials (8 positions)
    for k_sc in range(8):
        ang_sc = k_sc * math.pi * 0.25
        sx_d, sz_d = math.cos(ang_sc), math.sin(ang_sc)
        r_sc = r_up + 0.10
        _add_box_local_rot(sc, tx + sx_d * r_sc, y_clk - 0.56, tz + sz_d * r_sc,
                           0.16, 0.14, 0.10, math.atan2(sz_d, sx_d), "GoldCrestDE")
        _add_box_local_rot(sc, tx + sx_d * (r_sc - 0.04), y_clk - 0.66, tz + sz_d * (r_sc - 0.04),
                           0.12, 0.12, 0.12, math.atan2(sz_d, sx_d), "SandstoneTrimDE")
    # Cycle 11: small glazed corner lanterns mounted on the 4 lowest gold eave corner crockets
    for k_ln in range(4):
        ang_ln = (k_ln * 2 + 0.5) * math.pi * 0.25
        r_ln = r_up + 0.44
        lx_ln = tx + math.cos(ang_ln) * r_ln
        lz_ln = tz + math.sin(ang_ln) * r_ln
        _add_box_local_rot(sc, lx_ln, y_eave + 0.52, lz_ln, 0.13, 0.20, 0.13, math.atan2(math.sin(ang_ln), math.cos(ang_ln)), "SpaGlassTealDE")
        _add_cone_world(sc, lx_ln, lz_ln, y_eave + 0.62, y_eave + 0.80, 0.11, 0.025, "CopperGutterDE", segs=6, cap_top=True)
    # Cycle 12: carved sandstone garland friezes on the 4 diagonal drum faces between the clock dials
    for k_gf in range(4):
        ang_gf = (k_gf * 2 + 1) * math.pi * 0.25
        gx_d, gz_d = math.cos(ang_gf), math.sin(ang_gf)
        yaw_gf = math.atan2(gz_d, gx_d)
        r_gf = r_clk - 0.02
        # central sandstone relief slab + 3-leaf swag medallions (alternating gilt/sandstone bosses)
        _add_box_local_rot(sc, tx + gx_d * r_gf, y_clk + 0.12, tz + gz_d * r_gf, 0.075, 0.30, 0.66, yaw_gf, "SandstoneTrimDE")
        for gm_o in (-0.22, 0.0, 0.22):
            _add_box_local_rot(sc, tx + gx_d * (r_gf + 0.045) - gz_d * gm_o, y_clk + 0.06, tz + gz_d * (r_gf + 0.045) + gx_d * gm_o,
                               0.05, 0.16, 0.14, yaw_gf, "GoldCrestDE" if gm_o == 0.0 else "SpaWhiteTrimDE")
        _add_box_local_rot(sc, tx + gx_d * (r_gf + 0.04), y_clk + 0.26, tz + gz_d * (r_gf + 0.04), 0.05, 0.07, 0.62, yaw_gf, "GoldCrestDE")
    # Cycle 13: carved quatrefoil bosses on the 4 diagonal drum pilasters + subtle slate-blue spire banding rings
    for k_qf in range(4):
        ang_qf = (k_qf * 2 + 1) * math.pi * 0.25
        qx_d, qz_d = math.cos(ang_qf), math.sin(ang_qf)
        yaw_qf = math.atan2(qz_d, qx_d)
        r_qf = r_clk - 0.10
        for qf_o in ((0.0, 0.17), (0.0, -0.17), (0.17, 0.0), (-0.17, 0.0)):
            # 4-lobed quatrefoil: each lobe offset along the face tangent / vertical
            _add_box_local_rot(sc, tx + qx_d * r_qf - qz_d * qf_o[0], y_clk - 0.52 + qf_o[1], tz + qz_d * r_qf + qx_d * qf_o[0],
                               0.055, 0.13, 0.13, yaw_qf, "SandstoneTrimDE")
        _add_box_local_rot(sc, tx + qx_d * (r_qf + 0.03), y_clk - 0.52, tz + qz_d * (r_qf + 0.03), 0.04, 0.11, 0.11, yaw_qf, "GoldCrestDE")
    # spire slate banding: 3 slim dark-slate rings wrapped around the octagonal spire cone
    for bf in (0.30, 0.52, 0.74):
        yb_s = y_eave + 0.36 + (y_spire_top - y_eave - 0.36) * bf
        rb_s = (r_up + 0.58) * (1.0 - bf * 0.86) + 0.06
        _add_cyl_world(sc, tx, tz, yb_s - 0.09, yb_s + 0.09, rb_s, "roof_slate_de", segs=8, cap_top=False)
    # Gilded cresting finials (crockets) along the 8 octagonal spire corners + gold eave ring + copper gutter ring
    _add_cyl_world(sc, tx, tz, y_eave - 0.04, y_eave + 0.08, r_up + 0.46, "CopperGutterDE", segs=8, cap_top=False)
    _add_cyl_world(sc, tx, tz, y_eave + 0.30, y_eave + 0.42, r_up + 0.50, "GoldTrimDE", segs=8, cap_top=False)
    for k in range(8):
        ang = (k + 0.5) * math.pi * 0.25
        for frac in (0.18, 0.42, 0.68):
            rad_f = (r_up + 0.58) * (1.0 - frac * 0.86) + 0.05
            yf = y_eave + 0.36 + (y_spire_top - y_eave - 0.36) * frac
            _add_cone_world(sc, tx + math.cos(ang) * rad_f, tz + math.sin(ang) * rad_f,
                            yf - 0.06, yf + 0.36, 0.085, 0.015, "GoldCrestDE", segs=5, cap_top=True)
    # Tall gilded finial orb + ornamental weathervane cross & spear point above spire apex
    _add_cyl_world(sc, tx, tz, y_spire_top - 0.25, y_spire_top + 0.12, 0.34, "GoldCrestDE", segs=8, cap_top=True)
    _add_dome_world(sc, tx, tz, y_spire_top + 0.12, 0.28, 0.32, "GoldCrestDE", segs=8, rings=3)
    _add_cyl_world(sc, tx, tz, y_spire_top + 0.42, y_spire_top + 1.04, 0.045, "GoldCrestDE", segs=6, cap_top=True)
    _add_box_world_m(sc, tx - 0.36, tx + 0.36, y_spire_top + 0.80, y_spire_top + 0.86, tz - 0.035, tz + 0.035, "GoldCrestDE")
    _add_cone_world(sc, tx, tz, y_spire_top + 1.04, y_spire_top + 1.72, 0.065, 0.015, "GoldCrestDE", segs=6, cap_top=True)
    _add_cyl_world(sc, tx, tz, y_spire_top + 1.68, y_spire_top + 2.35, 0.025, "StainlessSteelDE", segs=5, cap_top=True)


def _add_chalkboard_aframe(sc: MapScene, wx: float, wz: float, yaw_deg: float, text: str) -> bool:
    """Sidewalk German cafe A-frame chalkboard sandwich sign with wooden frame & slate face."""
    if not _clear_of_asphalt(sc, wx, wz, 0.55):
        return False
    gy = _prop_base_y(sc, wx, wz, r=0.42)
    yaw = math.radians(yaw_deg)
    c, s = math.cos(yaw), math.sin(yaw)
    # Two angled timber legs/boards forming A-frame apex
    for side in (-1.0, 1.0):
        # Side frame post
        _add_box_local_rot(sc, wx - s * side * 0.18, gy + 0.46, wz + c * side * 0.18, 0.04, 0.92, 0.36, yaw, "ChalkboardWoodDE")
    # Top hinge bar
    _add_box_local_rot(sc, wx, gy + 0.92, wz, 0.56, 0.06, 0.12, yaw, "ChalkboardWoodDE")
    # Chalkboard slate faces on front (+normal) & back
    try:
        key = _make_pil_sign_tex(sc, f"chalk_{text}", 256, 256, lambda im, dr, w, h: _draw_chalkboard(im, dr, w, h, text))
    except Exception:
        key = None
    # Front tilted slate panel
    for side, nrm_w in ((1.0, (s * 1.0, 0.0, c * 1.0)), (-1.0, (-s * 1.0, 0.0, -c * 1.0))):
        # Panel from apex (top y=0.90, offset=0.04) down to foot (y=0.14, offset=0.34)
        px_t = wx - s * side * 0.03; pz_t = wz + c * side * 0.03
        px_b = wx - s * side * 0.34; pz_b = wz + c * side * 0.34
        pa = (px_t - c * 0.22, gy + 0.86, pz_t - s * 0.22)
        pb = (px_t + c * 0.22, gy + 0.86, pz_t + s * 0.22)
        pc = (px_b + c * 0.24, gy + 0.14, pz_b + s * 0.24)
        pd = (px_b - c * 0.24, gy + 0.14, pz_b - s * 0.24)
        if key:
            lpts = [sc.to_local(*p) for p in (pa, pb, pc, pd)]
            e1 = (lpts[1][0]-lpts[0][0], lpts[1][1]-lpts[0][1], lpts[1][2]-lpts[0][2])
            e2 = (lpts[2][0]-lpts[0][0], lpts[2][1]-lpts[0][1], lpts[2][2]-lpts[0][2])
            fn = (e1[1]*e2[2]-e1[2]*e2[1], e1[2]*e2[0]-e1[0]*e2[2], e1[0]*e2[1]-e1[1]*e2[0])
            if fn[0]*nrm_w[0] + fn[2]*nrm_w[2] < 0.0:
                lpts = [lpts[0], lpts[3], lpts[2], lpts[1]]
            sc.mesh.add_face([sc.mesh.add_vert(*p) for p in lpts], key,
                             uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
        else:
            _wpoly(sc, [pa, pb, pc, pd], "ChalkboardSlateDE", nrm_w)
    return True


def _draw_chalkboard(im, dr, w, h, text: str) -> None:
    dr.rectangle([0, 0, w, h], fill=(36, 24, 14))
    dr.rectangle([14, 14, w - 14, h - 14], fill=(24, 31, 30), outline=(210, 200, 175), width=4)
    # Decorative chalk heading & lines
    dr.text((34, 42), text[:14], fill=(244, 238, 216))
    dr.line([34, 84, w - 34, 84], fill=(220, 205, 170), width=2)
    dr.text((38, 102), "FRISCH GEMACHT", fill=(242, 224, 168))
    dr.text((38, 134), "TAGESANGEBOT", fill=(236, 236, 228))
    dr.text((52, 174), "3,80 EUR", fill=(255, 214, 110))


def _add_balcony_flowerbox(sc: MapScene, fr: dict, u_c: float, width: float, y_floor: float, depth: float = 1.18,
                           seed: int = 1) -> None:
    """Timber window/balcony flower box hung on front balcony railing with lush red/yellow geraniums."""
    hw = width * 0.42
    y0 = y_floor + 0.90
    # Slim timber trough spanning front rail at depth+0.16
    _emit_quad(sc, fr, u_c - hw, u_c + hw, y0 - 0.16, y0 + 0.06, depth + 0.20, "WindowFlowerBoxDE")
    _emit_quad(sc, fr, u_c - hw, u_c + hw, y0 + 0.05, y0 + 0.07, depth + 0.28, "WindowFlowerBoxDE")
    # Lush foliage strip + flower clusters (alternating red/yellow)
    _emit_quad(sc, fr, u_c - hw + 0.05, u_c + hw - 0.05, y0 + 0.06, y0 + 0.32, depth + 0.18, "BotanicalLeafDarkDE")
    n_f = max(3, int(round(width * 2.2)))
    for fi in range(n_f):
        uf = u_c - hw + 0.14 + (2.0 * hw - 0.28) * fi / float(max(1, n_f - 1))
        mat_f = "FlowerRedDE" if (fi + seed) % 2 == 0 else "FlowerYellowDE"
        _emit_quad(sc, fr, uf - 0.13, uf + 0.13, y0 + 0.20, y0 + 0.40, depth + 0.23, mat_f)


def _make_shop_display_tex(sc: MapScene, text: str, bg_rgb: tuple[int, int, int]) -> str | None:
    """Warm active shop interior display texture (shelves, ceiling spotlights & goods silhouettes) for storefront glazing."""
    def _draw(im, dr, w, h):
        # Dark glass behind with warm interior ceiling glow at top + shelf rows
        dr.rectangle([0, 0, w, h], fill=(24, 26, 30))
        # Warm ceiling light band
        dr.rectangle([0, 0, w, 34], fill=(215, 182, 118))
        for lx in range(36, w, 96):
            dr.rectangle([lx - 18, 4, lx + 18, 38], fill=(252, 234, 184))
        # Shelves & colorful goods silhouettes
        shelf_cols = [(176, 132, 74), (114, 150, 168), (176, 86, 78), (134, 166, 122), (206, 190, 148), tuple(bg_rgb)]
        for row_i, sy in enumerate((78, 148, 218, 286)):
            # warm interior wall behind shelves
            dr.rectangle([18, sy - 44, w - 18, sy], fill=(54, 42, 32) if row_i % 2 == 0 else (44, 36, 30))
            dr.rectangle([12, sy, w - 12, sy + 7], fill=(128, 102, 68))
            for bi in range(10):
                bx = 22 + bi * ((w - 48) / 9.5)
                col = shelf_cols[(bi * 3 + row_i * 2) % len(shelf_cols)]
                bh = 26 + ((bi * 17 + row_i * 11) % 18)
                dr.rectangle([int(bx), sy - bh, int(bx + 22), sy - 2], fill=col)
    return _make_pil_sign_tex(sc, f"disp_{text}_{bg_rgb}", 320, 320, _draw)


def _add_cone_world(sc: MapScene, wx: float, wz: float, wy0: float, wy1: float, r0: float, r1: float, mat: str, segs: int = 12, cap_top: bool = True) -> None:
    lx, ly, lz0 = sc.to_local(wx, wy0, wz)
    _, _, lz1 = sc.to_local(wx, wy1, wz)
    for i in range(segs):
        a0 = 2.0 * math.pi * i / segs
        a1 = 2.0 * math.pi * (i + 1) / segs
        p0 = (lx + r0 * math.cos(a0), ly + r0 * math.sin(a0), lz0)
        p1 = (lx + r0 * math.cos(a1), ly + r0 * math.sin(a1), lz0)
        p2 = (lx + r1 * math.cos(a1), ly + r1 * math.sin(a1), lz1)
        p3 = (lx + r1 * math.cos(a0), ly + r1 * math.sin(a0), lz1)
        sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, mat, smooth=True)
        if cap_top and r1 > 0.02:
            sc.mesh.add_tri_world((lx, ly, lz1), p3, p2, mat)


def _add_dome_world(sc: MapScene, wx: float, wz: float, wy: float, radius: float, height: float, mat: str, segs: int = 16, rings: int = 4) -> None:
    lx, ly, lz = sc.to_local(wx, wy, wz)
    for r in range(rings):
        t0 = r / float(rings)
        t1 = (r + 1) / float(rings)
        a0 = t0 * math.pi * 0.5
        a1 = t1 * math.pi * 0.5
        r0 = radius * math.cos(a0)
        r1 = radius * math.cos(a1)
        z0 = lz + height * math.sin(a0)
        z1 = lz + height * math.sin(a1)
        for k in range(segs):
            b0 = 2.0 * math.pi * k / segs
            b1 = 2.0 * math.pi * (k + 1) / segs
            p0 = (lx + r0 * math.cos(b0), ly + r0 * math.sin(b0), z0)
            p1 = (lx + r0 * math.cos(b1), ly + r0 * math.sin(b1), z0)
            p2 = (lx + r1 * math.cos(b1), ly + r1 * math.sin(b1), z1)
            p3 = (lx + r1 * math.cos(b0), ly + r1 * math.sin(b0), z1)
            sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, mat, smooth=True)


def _add_sloped_roof_pyramid(sc: MapScene, cx: float, cy_base: float, cz: float, half_w: float, half_d: float, height: float, yaw_rad: float, mat: str) -> None:
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    def pt(lx, ly, lz):
        wx = cx + lx * c - lz * s
        wz = cz + lx * s + lz * c
        return sc.to_local(wx, cy_base + ly, wz)
    b0 = pt(-half_w, 0.0, -half_d); b1 = pt(half_w, 0.0, -half_d)
    b2 = pt(half_w, 0.0, half_d); b3 = pt(-half_w, 0.0, half_d)
    apex = pt(0.0, height, 0.0)
    sc.mesh.add_tri_world(b0, b1, apex, mat)
    sc.mesh.add_tri_world(b1, b2, apex, mat)
    sc.mesh.add_tri_world(b2, b3, apex, mat)
    sc.mesh.add_tri_world(b3, b0, apex, mat)


def _add_gable_roof(sc: MapScene, cx: float, cy_base: float, cz: float, half_w: float, half_d: float, height: float, yaw_rad: float, mat: str) -> None:
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    def pt(lx, ly, lz):
        wx = cx + lx * c - lz * s
        wz = cz + lx * s + lz * c
        return sc.to_local(wx, cy_base + ly, wz)
    b0 = pt(-half_w, 0.0, -half_d); b1 = pt(half_w, 0.0, -half_d)
    b2 = pt(half_w, 0.0, half_d); b3 = pt(-half_w, 0.0, half_d)
    r0 = pt(-half_w, height, 0.0); r1 = pt(half_w, height, 0.0)
    sc.mesh.add_tri_world(b0, b3, r0, mat)
    sc.mesh.add_tri_world(b1, r1, b2, mat)
    sc.mesh.add_quad_auto_uv(b0, r0, r1, b1, mat)
    sc.mesh.add_quad_auto_uv(b3, b2, r1, r0, mat)


def _add_prism_monitor(sc: MapScene, wx0: float, wx1: float, wz0: float, wz1: float, y0: float, y1: float, mat_roof: str, mat_glass: str) -> None:
    """Clerestory roof monitor / skylight sawtooth prism on depot hall."""
    zc = 0.5 * (wz0 + wz1)
    xc0, xc1 = wx0, wx1
    # side glazed strips
    _add_box_world_m(sc, xc0, xc1, y0, y1 - 0.55, wz0, wz1, mat_glass, uv_scale=0.4)
    # pitched cap roof
    p_l0 = sc.to_local(xc0, y1 - 0.55, zc)
    p_r0 = sc.to_local(xc1, y1 - 0.55, zc)
    p_lb = sc.to_local(xc0, y1 - 0.55, wz0)
    p_lt = sc.to_local(xc0, y1, zc)
    p_rb = sc.to_local(xc1, y1 - 0.55, wz1)
    p_rt = sc.to_local(xc1, y1, zc)
    sc.mesh.add_tri_world(p_l0, p_lt, p_lb, mat_roof)
    sc.mesh.add_tri_world(p_r0, p_rb, p_rt, mat_roof)
    sc.mesh.add_tri_world(p_l0, p_lt, p_r0, mat_roof)
    sc.mesh.add_tri_world(p_r0, p_rt, p_l0, mat_roof)


def _wquad(sc: MapScene, pts_w: list[tuple[float, float, float]], mat: str, nrm_w: tuple[float, float, float] = (0.0, 1.0, 0.0), uv_scale: float | None = None) -> None:
    """World-space quad oriented so its normal agrees with nrm_w (world x, y-up, z-south)."""
    pts_l = [sc.to_local(*p) for p in pts_w]
    e1 = (pts_l[1][0] - pts_l[0][0], pts_l[1][1] - pts_l[0][1], pts_l[1][2] - pts_l[0][2])
    e2 = (pts_l[2][0] - pts_l[0][0], pts_l[2][1] - pts_l[0][1], pts_l[2][2] - pts_l[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    hx, hy, hz = nrm_w[0], -nrm_w[2], nrm_w[1]
    if nx * hx + ny * hy + nz * hz < 0.0:
        pts_l = [pts_l[0], pts_l[3], pts_l[2], pts_l[1]]
    sc.mesh.add_quad_auto_uv(pts_l[0], pts_l[1], pts_l[2], pts_l[3], mat, uv_scale=uv_scale)


def _wtri(sc: MapScene, p0: tuple[float, float, float], p1: tuple[float, float, float], p2: tuple[float, float, float],
          mat: str, nrm_w: tuple[float, float, float]) -> None:
    a, b, c = sc.to_local(*p0), sc.to_local(*p1), sc.to_local(*p2)
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    hx, hy, hz = nrm_w[0], -nrm_w[2], nrm_w[1]
    if nx * hx + ny * hy + nz * hz < 0.0:
        b, c = c, b
    sc.mesh.add_tri_world(a, b, c, mat)


def _wpoly(sc: MapScene, pts_w: list[tuple[float, float, float]], mat: str,
           nrm_w: tuple[float, float, float] = (0.0, 1.0, 0.0), uv_scale: float | None = None) -> None:
    """Convex planar polygon triangulated as fan, oriented to agree with nrm_w."""
    if len(pts_w) < 3:
        return
    if len(pts_w) == 4:
        _wquad(sc, pts_w, mat, nrm_w, uv_scale=uv_scale)
        return
    p0 = pts_w[0]
    for i in range(1, len(pts_w) - 1):
        _wtri(sc, p0, pts_w[i], pts_w[i + 1], mat, nrm_w)


def _add_barrel_vault(sc: MapScene, cx: float, cz_n: float, cz_s: float, half_w: float, base_y: float, rise: float,
                      mat_glass: str, mat_rib: str, segs: int = 8) -> None:
    """Curved glazed barrel-vault bath hall along N-S axis with blended copper end spandrels & roof collars."""
    # Low copper transition curb plinths where the barrel meets the flat roof parapet (west & east springs)
    for side_s, mat_c in ((-1.0, mat_rib), (1.0, mat_rib)):
        _add_box_local_rot(
            sc, cx + side_s * (half_w + 0.36), base_y + 0.16, 0.5 * (cz_n + cz_s),
            0.95, 0.42, abs(cz_s - cz_n) + 0.8, 0.0, mat_c, uv_scale=0.4,
        )
        # stepped weathering shoulder
        _add_box_local_rot(
            sc, cx + side_s * (half_w + 0.62), base_y - 0.14, 0.5 * (cz_n + cz_s),
            0.75, 0.28, abs(cz_s - cz_n) + 1.2, 0.0, "SpaCopperRoofDE", uv_scale=0.4,
        )
    for k in range(segs):
        a0 = math.pi * k / float(segs)
        a1 = math.pi * (k + 1) / float(segs)
        x0 = cx + half_w * math.cos(a0)
        y0 = base_y + rise * math.sin(a0)
        x1 = cx + half_w * math.cos(a1)
        y1 = base_y + rise * math.sin(a1)
        am = 0.5 * (a0 + a1)
        nrm = (math.cos(am), max(0.25, math.sin(am)), 0.0)
        p_n0 = (x0, y0, cz_n); p_n1 = (x1, y1, cz_n)
        p_s0 = (x0, y0, cz_s); p_s1 = (x1, y1, cz_s)
        _wquad(sc, [p_n0, p_n1, p_s1, p_s0], mat_glass, nrm, uv_scale=0.35)
    # longitudinal ribs at key arch angles
    for frac in (0.14, 0.5, 0.86):
        a = math.pi * frac
        rx = cx + (half_w + 0.10) * math.cos(a)
        ry = base_y + (rise + 0.10) * math.sin(a)
        _add_box_local_rot(sc, rx, ry, 0.5 * (cz_n + cz_s), 0.22, 0.16, abs(cz_s - cz_n) + 0.5, 0.0, mat_rib, uv_scale=0.4)
    # end gable infill fans + clad copper spandrel border & radial mullions on both ends
    for z_end, nz_sign in ((cz_n, -1.0), (cz_s, 1.0)):
        z_off = z_end + nz_sign * 0.06
        for k in range(segs):
            a0 = math.pi * k / float(segs)
            a1 = math.pi * (k + 1) / float(segs)
            p0 = (cx, base_y, z_end)
            p1 = (cx + half_w * math.cos(a0), base_y + rise * math.sin(a0), z_end)
            p2 = (cx + half_w * math.cos(a1), base_y + rise * math.sin(a1), z_end)
            _wtri(sc, p0, p1, p2, mat_glass, (0.0, 0.0, nz_sign))
            # outer copper clad spandrel band framing the curved end above eave line
            o1 = (cx + (half_w + 0.56) * math.cos(a0), base_y + 0.10 + (rise + 0.48) * math.sin(a0), z_off)
            o2 = (cx + (half_w + 0.56) * math.cos(a1), base_y + 0.10 + (rise + 0.48) * math.sin(a1), z_off)
            _wquad(sc, [p1, o1, o2, p2], mat_rib, (0.0, 0.0, nz_sign), uv_scale=0.4)
        # radial end ribs from spring line to arch crown
        for frac in (0.22, 0.5, 0.78):
            a = math.pi * frac
            rx = cx + (half_w + 0.14) * math.cos(a)
            ry = base_y + (rise + 0.14) * math.sin(a)
            _add_box_local_rot(sc, rx, ry, z_end + nz_sign * 0.10,
                               0.20, 0.20, abs(half_w * 1.9 * math.cos(a)) + 0.4, math.radians(90.0), mat_rib)
        # copper arch springer blocks & crown ridge cap
        for sgn_x in (-1.0, 1.0):
            _add_box_local_rot(sc, cx + sgn_x * (half_w + 0.18), base_y + 0.18, z_end,
                               0.85, 0.62, 0.72, 0.0, "SpaCopperRoofDE", uv_scale=0.4)
        _add_box_local_rot(sc, cx, base_y + rise + 0.12, z_end, 1.35, 0.26, 0.55, 0.0, mat_rib)
    # clerestory lantern end caps (copper gable chevrons)
    for z_cap in (cz_n + 0.55, cz_s + 0.35):
        _add_box_local_rot(sc, cx, base_y + 3.85, z_cap, 1.95, 0.62, 0.28, 0.0, "SpaCopperRoofDE")
    _add_cone_world(sc, cx, cz_n + 0.5, base_y + 4.18, base_y + 4.85, 0.22, 0.03, "SpaCopperRoofDE", segs=6)


def _add_parasol(sc: MapScene, wx: float, wz: float, base_y: float, radius: float = 1.5, height: float = 2.45,
                 canopy_mat: str = "SpaParasolDE") -> None:
    _add_cyl_world(sc, wx, wz, base_y - 0.12, base_y + height, 0.045, "ParkTimberDE", segs=6, cap_top=False)
    _add_cyl_world(sc, wx, wz, base_y - 0.06, base_y + 0.08, 0.22, "DepotConcreteDE", segs=8, cap_top=True)
    _add_cone_world(sc, wx, wz, base_y + height - 0.42, base_y + height, 0.06, radius, canopy_mat, segs=6, cap_top=True)


def _add_lounger(sc: MapScene, wx: float, wz: float, yaw_rad: float, base_y: float, mat: str = "SpaWhiteTrimDE") -> None:
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    _add_box_local_rot(sc, wx, base_y + 0.26, wz, 0.70, 0.09, 1.55, yaw_rad, mat)
    # raised backrest toward +z local end
    bx = wx - s * 0.45
    bz = wz + c * 0.45
    _add_box_local_rot(sc, bx, base_y + 0.52, bz, 0.70, 0.42, 0.10, yaw_rad, mat)
    # timber legs
    for lx_ in (-0.28, 0.28):
        for lz_ in (-0.55, 0.55):
            lwx = wx + lx_ * c - lz_ * s
            lwz = wz + lx_ * s + lz_ * c
            _add_box_local_rot(sc, lwx, base_y + 0.12, lwz, 0.07, 0.24, 0.07, yaw_rad, "ParkTimberDE")


def _add_dormer(sc: MapScene, fr: dict, u_c: float, eave_y: float, roof_h: float,
                mat_roof: str, mat_trim: str = "WhiteFrameDE", mat_wall: str = "plaster_cream_de") -> None:
    nx, nz = fr["nx"], fr["nz"]
    ux, uz = fr["ux"], fr["uz"]
    hw = 0.82
    y_lo = eave_y + 0.36
    y_hi = min(eave_y + roof_h * 0.78, y_lo + 1.55)
    d_front, d_back = -1.05, -2.55
    nrm_out = (nx, 0.0, nz)
    nrm_l = (-ux, 0.0, -uz)
    nrm_r = (ux, 0.0, uz)
    # front trim wall
    _wquad(sc, [_face_pt(fr, u_c - hw, y_lo, d_front), _face_pt(fr, u_c + hw, y_lo, d_front),
                _face_pt(fr, u_c + hw, y_hi, d_front), _face_pt(fr, u_c - hw, y_hi, d_front)], mat_trim, nrm_out)
    # recessed window + mullion
    _emit_quad(sc, fr, u_c - 0.55, u_c + 0.55, y_lo + 0.28, y_hi - 0.16, d_front + 0.02,
               "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
    _emit_quad(sc, fr, u_c - 0.04, u_c + 0.04, y_lo + 0.28, y_hi - 0.16, d_front + 0.03, mat_trim)
    _emit_quad(sc, fr, u_c - 0.62, u_c + 0.62, y_lo + 0.18, y_lo + 0.30, d_front + 0.05, mat_trim)
    # side cheeks reaching into roof
    for u_side, nrm_s in ((u_c - hw, nrm_l), (u_c + hw, nrm_r)):
        _wquad(sc, [_face_pt(fr, u_side, y_lo, d_front), _face_pt(fr, u_side, y_lo, d_back),
                    _face_pt(fr, u_side, y_hi, d_back), _face_pt(fr, u_side, y_hi, d_front)], mat_wall, nrm_s)
    # gable roof slopes (ridge along depth)
    y_ridge = min(eave_y + roof_h + 0.05, y_hi + 0.58)
    w_ext = hw + 0.12
    ridge_f = _face_pt(fr, u_c, y_ridge, d_front - 0.1)
    ridge_b = _face_pt(fr, u_c, y_ridge, d_back)
    eL_f = _face_pt(fr, u_c - w_ext, y_hi, d_front - 0.1)
    eL_b = _face_pt(fr, u_c - w_ext, y_hi, d_back)
    eR_f = _face_pt(fr, u_c + w_ext, y_hi, d_front - 0.1)
    eR_b = _face_pt(fr, u_c + w_ext, y_hi, d_back)
    _wquad(sc, [eL_f, ridge_f, ridge_b, eL_b], mat_roof, (-nx * 0.6 - ux * 0.6, 0.9, -nz * 0.6 - uz * 0.6))
    _wquad(sc, [ridge_f, eR_f, eR_b, ridge_b], mat_roof, (-nx * 0.6 + ux * 0.6, 0.9, -nz * 0.6 + uz * 0.6))
    # front gable triangle
    _wtri(sc, eL_f, ridge_f, eR_f, mat_trim, nrm_out)


def _add_bay_window(sc: MapScene, fr: dict, u_c: float, width: float, y0: float, y1: float,
                    proj: float = 0.82, mat_trim: str = "WhiteFrameDE") -> None:
    """3D projecting Erker / oriel bay window across multiple upper floors."""
    nx, nz = fr["nx"], fr["nz"]
    ux, uz = fr["ux"], fr["uz"]
    nrm_out = (nx, 0.0, nz)
    hw = width * 0.5
    u0, u1 = u_c - hw, u_c + hw
    # front pilasters & spandrels
    _emit_quad(sc, fr, u0, u0 + 0.16, y0, y1 + 0.08, proj, mat_trim)
    _emit_quad(sc, fr, u1 - 0.16, u1, y0, y1 + 0.08, proj, mat_trim)
    _emit_quad(sc, fr, u0, u1, y0, y0 + 0.34, proj, mat_trim)
    _emit_quad(sc, fr, u0, u1, y1 - 0.16, y1 + 0.10, proj + 0.04, mat_trim)
    # front glazing split by floor spandrel band + center mullion
    _emit_quad(sc, fr, u0 + 0.16, u1 - 0.16, y0 + 0.34, y1 - 0.16, proj + 0.02,
               "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
    ym_b = 0.5 * (y0 + y1)
    _emit_quad(sc, fr, u0 + 0.14, u1 - 0.14, ym_b - 0.14, ym_b + 0.14, proj + 0.035, mat_trim)
    _emit_quad(sc, fr, u_c - 0.04, u_c + 0.04, y0 + 0.34, y1 - 0.16, proj + 0.03, mat_trim)
    # side returns with narrow glazing strips
    for u_side, sgn in ((u0, -1.0), (u1, 1.0)):
        nrm_s = (ux * sgn, 0.0, uz * sgn)
        _wquad(sc, [_face_pt(fr, u_side, y0, 0.02), _face_pt(fr, u_side, y0, proj),
                    _face_pt(fr, u_side, y1 + 0.08, proj), _face_pt(fr, u_side, y1 + 0.08, 0.02)], mat_trim, nrm_s)
        _wquad(sc, [_face_pt(fr, u_side, y0 + 0.55, 0.04), _face_pt(fr, u_side, y0 + 0.55, proj - 0.16),
                    _face_pt(fr, u_side, y1 - 0.45, proj - 0.16), _face_pt(fr, u_side, y1 - 0.45, 0.04)],
               "SpaGlassBlueDE", nrm_s)
    # bottom support brackets
    for ub in (u0 + 0.25, u1 - 0.25):
        _wquad(sc, [_face_pt(fr, ub, y0 - 0.35, 0.02), _face_pt(fr, ub, y0, proj - 0.05),
                    _face_pt(fr, ub, y0 - 0.14, proj - 0.05), _face_pt(fr, ub, y0 - 0.35, 0.02)], mat_trim, nrm_out)


def _add_awning(sc: MapScene, fr: dict, u0: float, u1: float, y_top: float, proj: float = 1.02,
                mat: str = "SpaTerracottaDE") -> None:
    nx, nz = fr["nx"], fr["nz"]
    ux, uz = fr["ux"], fr["uz"]
    nrm_out = (nx, 0.0, nz)
    # sloped fabric top
    _wquad(sc, [_face_pt(fr, u0, y_top, 0.04), _face_pt(fr, u1, y_top, 0.04),
                _face_pt(fr, u1, y_top - 0.24, proj), _face_pt(fr, u0, y_top - 0.24, proj)], mat, (0.0, 1.0, 0.0))
    # valance
    _emit_quad(sc, fr, u0, u1, y_top - 0.46, y_top - 0.24, proj, mat)
    # side cheeks
    for u_side, sgn in ((u0, -1.0), (u1, 1.0)):
        nrm_s = (ux * sgn, 0.0, uz * sgn)
        _wtri(sc, _face_pt(fr, u_side, y_top, 0.04), _face_pt(fr, u_side, y_top - 0.24, proj),
              _face_pt(fr, u_side, y_top - 0.46, proj), mat, nrm_s)


def _emit_poly_fr(sc: MapScene, fr: dict, pts_uy: list[tuple[float, float]], depth: float, mat: str,
                  uv_scale: float | None = None) -> None:
    """Emit a planar convex polygon in facade local (u, y) coords at outward offset depth."""
    if len(pts_uy) < 3:
        return
    pts_w = [_face_pt(fr, u, y, depth) for (u, y) in pts_uy]
    _wpoly(sc, pts_w, mat, (fr["nx"], 0.0, fr["nz"]), uv_scale=uv_scale)


def _emit_strip_fr(sc: MapScene, fr: dict, u0: float, y0: float, u1: float, y1: float,
                   thick: float, depth: float, mat: str) -> None:
    """Emit a raised diagonal/straight timber strip between (u0,y0) and (u1,y1) on facade fr."""
    du, dy = u1 - u0, y1 - y0
    L = math.hypot(du, dy)
    if L < 0.08:
        return
    pu, py = -dy / L * (thick * 0.5), du / L * (thick * 0.5)
    pts = [
        (u0 - pu, y0 - py), (u1 - pu, y1 - py),
        (u1 + pu, y1 + py), (u0 + pu, y0 + py),
    ]
    _emit_poly_fr(sc, fr, pts, depth, mat)


def _add_sandstone_arch_bay(sc: MapScene, fr: dict, uc: float, bw: float, y_base: float,
                            arch_h: float, depth: float = 0.06, segs: int = 6,
                            mat_stone: str = "SandstoneArcadeDE", mat_trim: str = "SpaSandstoneDE",
                            mat_glass: str = "THA7WindowAtlasDE", mat_pier: str = "SandstoneArcadeDE",
                            lat_doors: bool = False) -> None:
    """True recessed arched colonnade bay: sandstone surround + semicircular arch fan + dark glazing."""
    hw_out = min(bw * 0.34, arch_h * 0.44)
    hw_in = max(0.28, hw_out - 0.23)
    y_spring = y_base + max(0.75, arch_h - hw_out - 0.12)
    # outer sandstone arch surround polygon (from base up sides, semicircular arch top)
    out_pts = [(uc - hw_out, y_base), (uc - hw_out, y_spring)]
    for k in range(1, segs):
        ang = math.pi - k * math.pi / float(segs)
        out_pts.append((uc + hw_out * math.cos(ang), y_spring + hw_out * math.sin(ang)))
    out_pts.extend([(uc + hw_out, y_spring), (uc + hw_out, y_base)])
    _emit_poly_fr(sc, fr, out_pts, depth, mat_stone)
    # keystone at arch crown
    _emit_quad(sc, fr, uc - 0.19, uc + 0.19, y_spring + hw_out - 0.08, y_spring + hw_out + 0.26, depth + 0.05, mat_trim)
    # inner recessed arched glazing / waiting-hall opening
    y_in_bot = y_base + (0.08 if lat_doors else 0.42)
    in_pts = [(uc - hw_in, y_in_bot), (uc - hw_in, y_spring)]
    for k in range(1, segs):
        ang = math.pi - k * math.pi / float(segs)
        in_pts.append((uc + hw_in * math.cos(ang), y_spring + hw_in * math.sin(ang)))
    in_pts.extend([(uc + hw_in, y_spring), (uc + hw_in, y_in_bot)])
    _emit_poly_fr(sc, fr, in_pts, depth + 0.035, mat_glass)
    # vertical mullions / transom bar
    _emit_quad(sc, fr, uc - 0.04, uc + 0.04, y_in_bot, y_spring + hw_in - 0.04, depth + 0.055, "TimberDarkDE")
    _emit_quad(sc, fr, uc - hw_in, uc + hw_in, y_spring - 0.05, y_spring + 0.05, depth + 0.055, "TimberDarkDE")
    # side piers
    _emit_quad(sc, fr, uc - hw_out - 0.16, uc - hw_out, y_base, y_spring, depth + 0.03, mat_pier)
    _emit_quad(sc, fr, uc + hw_out, uc + hw_out + 0.16, y_base, y_spring, depth + 0.03, mat_pier)
    # low sandstone sill / balustrade when not a door
    if not lat_doors:
        _emit_quad(sc, fr, uc - hw_out + 0.05, uc + hw_out - 0.05, y_base, y_base + 0.38, depth + 0.065, mat_trim)


def _add_sign_board(sc: MapScene, wx: float, wy_base: float, wz: float, width: float, height: float,
                    heading_deg: float, sign_key: str, backing_mat: str = "StationNameBlueDE",
                    post_h: float = 2.65, posts: bool = True, two_sided: bool = False) -> None:
    """Standalone station name / fascia sign facing compass heading heading_deg."""
    yaw = math.radians(heading_deg)
    nx, nz = math.sin(yaw), -math.cos(yaw)
    tx, tz = math.cos(yaw), math.sin(yaw)  # right vector when facing (nx, nz)
    hw, hh = width * 0.5, height * 0.5
    cy = wy_base + post_h
    # backing panel box
    _add_box_local_rot(sc, wx, cy, wz, width + 0.16, height + 0.14, 0.12, yaw, backing_mat)
    # sign face toward heading direction
    p0 = (wx - tx * hw + nx * 0.07, cy - hh, wz - tz * hw + nz * 0.07)
    p1 = (wx + tx * hw + nx * 0.07, cy - hh, wz + tz * hw + nz * 0.07)
    p2 = (wx + tx * hw + nx * 0.07, cy + hh, wz + tz * hw + nz * 0.07)
    p3 = (wx - tx * hw + nx * 0.07, cy + hh, wz - tz * hw + nz * 0.07)
    pts_l = [sc.to_local(*p) for p in (p0, p1, p2, p3)]
    # ensure facing +normal (nx, 0, nz)
    onx_l, onz_l = nx, -nz
    e1 = (pts_l[1][0] - pts_l[0][0], pts_l[1][1] - pts_l[0][1], pts_l[1][2] - pts_l[0][2])
    e2 = (pts_l[2][0] - pts_l[0][0], pts_l[2][1] - pts_l[0][1], pts_l[2][2] - pts_l[0][2])
    fnx = e1[1] * e2[2] - e1[2] * e2[1]
    fnz = e1[0] * e2[1] - e1[1] * e2[0]
    if fnx * onx_l + fnz * onz_l < 0.0:
        pts_l = [pts_l[1], pts_l[0], pts_l[3], pts_l[2]]
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts_l], sign_key,
                     uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
    if two_sided:
        pb0 = (wx - tx * hw - nx * 0.07, cy - hh, wz - tz * hw - nz * 0.07)
        pb1 = (wx + tx * hw - nx * 0.07, cy - hh, wz + tz * hw - nz * 0.07)
        pb2 = (wx + tx * hw - nx * 0.07, cy + hh, wz + tz * hw - nz * 0.07)
        pb3 = (wx - tx * hw - nx * 0.07, cy + hh, wz - tz * hw - nz * 0.07)
        pts_lb = [sc.to_local(*p) for p in (pb0, pb1, pb2, pb3)]
        e1 = (pts_lb[1][0] - pts_lb[0][0], pts_lb[1][1] - pts_lb[0][1], pts_lb[1][2] - pts_lb[0][2])
        e2 = (pts_lb[2][0] - pts_lb[0][0], pts_lb[2][1] - pts_lb[0][1], pts_lb[2][2] - pts_lb[0][2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fnz = e1[0] * e2[1] - e1[1] * e2[0]
        if fnx * (-onx_l) + fnz * (-onz_l) < 0.0:
            pts_lb = [pts_lb[1], pts_lb[0], pts_lb[3], pts_lb[2]]
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts_lb], sign_key,
                         uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
    if posts:
        for sx in (-0.38 * width, 0.38 * width):
            px_ = wx + tx * sx
            pz_ = wz + tz * sx
            gy = sc.ground_y(px_, pz_) - 0.25
            _add_cyl_world(sc, px_, pz_, gy, cy - hh + 0.04, 0.048, "StainlessSteelDE", segs=8, cap_top=True)


def _add_octagonal_turret(sc: MapScene, tx: float, tz: float, y_base: float, y_drum0: float,
                          y_drum1: float, y_eave: float, spire_h: float,
                          r_base: float = 2.15, mat_base: str = "SandstoneArcadeDE",
                          mat_drum: str = "StationCreamDE", mat_fach: str = "FachwerkRedDE",
                          mat_roof: str = "TurretRedRoofDE") -> None:
    """Signature 1898 octagonal sandstone-arcade + red Fachwerk + tall red spire turret pavilion."""
    # base plinth ring
    _add_cyl_world(sc, tx, tz, y_base - 0.5, y_base + 0.65, r_base + 0.22, "plinth_dark_de", segs=8, cap_top=True)
    _add_cyl_world(sc, tx, tz, y_base + 0.60, y_drum0, r_base, mat_base, segs=8, cap_top=True)
    # 4 cardinal arched openings on sandstone drum
    for k in range(4):
        ang = k * math.pi * 0.5
        dx, dz = math.cos(ang), math.sin(ang)
        ux, uz = -dz, dx
        px_ = tx + dx * (r_base + 0.04)
        pz_ = tz + dz * (r_base + 0.04)
        # dark glass opening + sandstone arch top
        _add_box_local_rot(sc, px_, 0.5 * (y_base + 1.1 + y_drum0 - 0.95), pz_, 0.92, (y_drum0 - 0.95) - (y_base + 1.1), 0.12,
                           math.atan2(dz, dx), "DisplayGlassDE")
        _add_box_local_rot(sc, px_ + dx * 0.05, y_drum0 - 0.85, pz_ + dz * 0.05, 1.25, 0.28, 0.18,
                           math.atan2(dz, dx), "SpaSandstoneDE")
        # arch side pilasters
        for sgn in (-1.0, 1.0):
            bx = px_ + ux * 0.62 * sgn
            bz = pz_ + uz * 0.62 * sgn
            _add_box_local_rot(sc, bx, 0.5 * (y_base + 0.65 + y_drum0 - 0.7), bz, 0.20, (y_drum0 - 0.7) - (y_base + 0.65), 0.20,
                               math.atan2(dz, dx), "SpaSandstoneDE")
    # sandstone cornice ring between base & Fachwerk drum
    _add_cyl_world(sc, tx, tz, y_drum0 - 0.18, y_drum0 + 0.24, r_base + 0.24, "SpaSandstoneDE", segs=8, cap_top=True)
    # upper cream plaster + red Fachwerk octagonal drum
    r_up = r_base * 0.89
    _add_cyl_world(sc, tx, tz, y_drum0 + 0.22, y_eave, r_up, mat_drum, segs=8, cap_top=True)
    # 8 red Fachwerk corner posts + horizontal rails
    for k in range(8):
        ang = (k + 0.5) * math.pi * 0.25
        px_ = tx + math.cos(ang) * (r_up + 0.05)
        pz_ = tz + math.sin(ang) * (r_up + 0.05)
        _add_box_local_rot(sc, px_, 0.5 * (y_drum0 + 0.24 + y_eave), pz_, 0.17, y_eave - (y_drum0 + 0.24), 0.17,
                           -ang, mat_fach)
    _add_cyl_world(sc, tx, tz, y_drum0 + 0.24, y_drum0 + 0.42, r_up + 0.07, mat_fach, segs=8, cap_top=False)
    _add_cyl_world(sc, tx, tz, y_eave - 0.30, y_eave - 0.10, r_up + 0.07, mat_fach, segs=8, cap_top=False)
    # 4 cardinal narrow arched upper windows
    for k in range(4):
        ang = k * math.pi * 0.5
        dx, dz = math.cos(ang), math.sin(ang)
        px_ = tx + dx * (r_up + 0.04)
        pz_ = tz + dz * (r_up + 0.04)
        wy_m = 0.5 * (y_drum0 + 0.24 + y_eave)
        _add_box_local_rot(sc, px_, wy_m, pz_, 0.46, min(1.35, (y_eave - y_drum0) * 0.42), 0.10,
                           math.atan2(dz, dx), "THA7WindowAtlasDE")
        _add_box_local_rot(sc, px_ + dx * 0.03, wy_m, pz_ + dz * 0.03, 0.07, min(1.35, (y_eave - y_drum0) * 0.42), 0.13,
                           math.atan2(dz, dx), "WhiteFrameDE")
    # overhanging sandstone/eave cornice + tall octagonal red spire roof
    _add_cyl_world(sc, tx, tz, y_drum1, y_eave + 0.32, r_up + 0.42, "FachwerkRedDE", segs=8, cap_top=True)
    _add_cone_world(sc, tx, tz, y_eave + 0.28, y_eave + 0.28 + spire_h, r_up + 0.58, 0.14, mat_roof, segs=8, cap_top=False)
    # 8 true 3D sloped roof ribs lying flush along the octagonal spire corners
    for k in range(8):
        ang = (k + 0.5) * math.pi * 0.25
        a0x = tx + math.cos(ang) * (r_up + 0.58)
        a0z = tz + math.sin(ang) * (r_up + 0.58)
        a1x = tx + math.cos(ang) * 0.16
        a1z = tz + math.sin(ang) * 0.16
        ym0 = y_eave + 0.34
        ym1 = y_eave + 0.28 + spire_h * 0.98
        _add_beam_world3d(sc, (a0x, ym0, a0z), (a1x, ym1, a1z), 0.095, 0.085, "FachwerkRedDE")
    # finial lantern ball + tall spire needle / weathervane + Cycle 6 heritage clock dials & gilded crown cresting
    top_y = y_eave + 0.28 + spire_h
    _add_cyl_world(sc, tx, tz, top_y - 0.15, top_y + 0.55, 0.26, "TurretRedRoofDE", segs=8, cap_top=True)
    _add_cone_world(sc, tx, tz, top_y + 0.50, top_y + 1.55, 0.18, 0.03, "SpaCopperRoofDE", segs=8, cap_top=True)
    _add_cyl_world(sc, tx, tz, top_y + 1.50, top_y + 2.25, 0.035, "StainlessSteelDE", segs=6, cap_top=True)
    _add_clock_and_gold_crown(sc, tx, tz, y_eave, top_y, r_up)


def _add_bike_rack_row(sc: MapScene, x0: float, z0: float, n: int = 4, dx: float = 0.0, dz: float = 1.15,
                       yaw_rad: float = 0.0) -> None:
    """Galvanized steel bicycle hoop racks + simple parked bicycles on clear square pocket."""
    for i in range(n):
        bx = x0 + dx * i
        bz = z0 + dz * i
        gy = _prop_base_y(sc, bx, bz, r=0.55)
        c, s = math.cos(yaw_rad), math.sin(yaw_rad)
        # U-shaped galvanized hoop (two posts + top bar)
        for side in (-0.34, 0.34):
            px_ = bx + side * c
            pz_ = bz + side * s
            _add_cyl_world(sc, px_, pz_, gy, gy + 0.82, 0.030, "StainlessSteelDE", segs=6, cap_top=True)
        _add_box_local_rot(sc, bx, gy + 0.82, bz, 0.72, 0.05, 0.05, yaw_rad, "StainlessSteelDE")
        # parked bicycle simplified (every other hoop) with 2 wheels + frame
        if i % 2 == 0:
            wyaw = yaw_rad + math.pi * 0.5
            wc, ws = math.cos(wyaw), math.sin(wyaw)
            for woff in (-0.52, 0.52):
                wx_w = bx + woff * wc
                wz_w = bz + woff * ws
                # wheel disc as thin box + axle hub
                _add_box_local_rot(sc, wx_w, gy + 0.34, wz_w, 0.06, 0.66, 0.66, wyaw, "DarkMetalFrameDE")
                _add_box_local_rot(sc, wx_w, gy + 0.34, wz_w, 0.08, 0.56, 0.56, wyaw, "SpaWhiteTrimDE")
                _add_box_local_rot(sc, wx_w, gy + 0.34, wz_w, 0.10, 0.46, 0.46, wyaw, "DarkMetalFrameDE")
            # frame top tube + seat tube + handlebars
            _add_box_local_rot(sc, bx, gy + 0.72, bz, 0.98, 0.055, 0.055, wyaw, "SpaTerracottaDE" if i % 4 == 0 else "CathedralBlueDE" if False else "SpaGlassBlueDE")
            _add_box_local_rot(sc, bx - 0.12 * wc, gy + 0.60, bz - 0.12 * ws, 0.055, 0.55, 0.055, wyaw, "DarkMetalFrameDE")
            _add_box_local_rot(sc, bx + 0.36 * wc, gy + 0.92, bz + 0.36 * ws, 0.055, 0.48, 0.42, wyaw, "DarkMetalFrameDE")
            _add_box_local_rot(sc, bx - 0.28 * wc, gy + 0.90, bz - 0.28 * ws, 0.24, 0.06, 0.14, wyaw, "TimberDarkDE")


def _add_stone_marker_post(sc: MapScene, wx: float, wz: float, yaw_deg: float = 0.0) -> None:
    """Historic sandstone station boundary / kilometre marker obelisk beside the terminus loop."""
    sp = _safe_spot(sc, wx, wz, pad=0.55, max_r=1.8)
    if sp is None:
        return
    px, pz = sp
    gy = _prop_base_y(sc, px, pz, r=0.50)
    yaw = math.radians(yaw_deg)
    _add_box_local_rot(sc, px, gy + 0.16, pz, 0.62, 0.34, 0.58, yaw, "plinth_dark_de")
    _add_box_local_rot(sc, px, gy + 0.85, pz, 0.42, 1.10, 0.42, yaw, "SandstoneArcadeDE")
    _add_box_local_rot(sc, px, gy + 1.40, pz, 0.50, 0.12, 0.50, yaw, "SpaSandstoneDE")
    # pyramidal cap
    _add_sloped_roof_pyramid(sc, px, gy + 1.46, pz, 0.26, 0.26, 0.36, yaw, "SandstoneArcadeDE")
    # dark bronze commemorative plaque band
    _add_box_local_rot(sc, px + math.cos(yaw) * 0.22, gy + 0.92, pz + math.sin(yaw) * 0.22, 0.04, 0.38, 0.26, yaw, "FachwerkRedDE")


def _add_bus_bay_markings(sc: MapScene) -> int:
    """White RM bus-bay edge dashes & bay boundary bars conforming to flat bus-bay asphalt."""
    placed = 0
    # Bus bay along Wilhelmshoeher Allee near (1496..1508, -7048..-6984)
    # Paint dashed outer boundary parallel to road edge & perpendicular bay ticks strictly on asphalt
    segments = [
        ((1490.6, -7034.0), (1492.0, -7024.0)),
        ((1492.8, -7019.0), (1494.4, -7009.0)),
        ((1495.3, -7004.0), (1497.1, -6994.0)),
        ((1498.1, -6989.0), (1499.8, -6980.0)),
    ]
    for (x0, z0), (x1, z1) in segments:
        dx, dz = x1 - x0, z1 - z0
        L = math.hypot(dx, dz)
        if L < 1.0:
            continue
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        w = 0.12
        pts = [(x0 - nx * w, z0 - nz * w), (x0 + nx * w, z0 + nz * w),
               (x1 + nx * w, z1 + nz * w), (x1 - nx * w, z1 - nz * w)]
        if not all(_is_asph(sc, px, pz) for px, pz in pts):
            continue
        loc = []
        for px, pz in pts:
            ry = sc.fsb.surface_y(px, pz, mode="road")
            loc.append(sc.to_local(px, ry + 0.024, pz))
        sc.mesh.add_quad_auto_uv(loc[0], loc[1], loc[2], loc[3], "RM_WhiteStripeDE", force_up=True)
        placed += 1
    # short perpendicular bay end ticks (only if clearly on asphalt)
    for (tx, tz, dir_x, dir_z, wlen) in ((1491.2, -7035.0, 0.95, 0.30, 2.1), (1500.2, -6981.0, 0.9, 0.42, 2.1)):
        dl = math.hypot(dir_x, dir_z); ux, uz = dir_x / dl, dir_z / dl
        nx, nz = -uz * 0.11, ux * 0.11
        pts = [(tx, tz), (tx + ux * wlen, tz + uz * wlen),
               (tx + ux * wlen + nx * 2.0, tz + uz * wlen + nz * 2.0), (tx + nx * 2.0, tz + nz * 2.0)]
        if all(_is_asph(sc, px, pz) for px, pz in pts):
            loc = [sc.to_local(px, sc.fsb.surface_y(px, pz, mode="road") + 0.024, pz) for px, pz in pts]
            sc.mesh.add_quad_auto_uv(loc[0], loc[1], loc[2], loc[3], "RM_WhiteStripeDE", force_up=True)
            placed += 1
    return placed


def _add_stone_km(sc: MapScene, wx: float, wz: float, yaw_deg: float = 0.0) -> None:
    """Historic Bad Wilhelmshoehe sandstone kilometre stone with plinth & rounded cap."""
    sp = _safe_spot(sc, wx, wz, pad=0.65, max_r=1.8)
    if sp is None:
        return
    px, pz = sp
    gy = _prop_base_y(sc, px, pz, r=0.55)
    yaw = math.radians(yaw_deg)
    _add_box_local_rot(sc, px, gy + 0.14, pz, 0.66, 0.28, 0.48, yaw, "plinth_dark_de")
    _add_box_local_rot(sc, px, gy + 0.78, pz, 0.46, 0.98, 0.34, yaw, "SandstoneTrimDE")
    _add_cyl_world(sc, px, pz, gy + 1.25, gy + 1.48, 0.22, "SandstoneTrimDE", segs=10, cap_top=True)


def _add_terrain_slab(sc: MapScene, x0: float, x1: float, z0: float, z1: float, mat_top: str,
                     mat_side: str | None = None, top_off: float = 0.16, skirt: float = 1.0,
                     grid_n: int = 1) -> None:
    """Terrain-conformed slab (grid_n=1 single plinth, or grid_n=2 stepped terraces)."""
    mat_side = mat_side or mat_top
    xs = [x0 + (x1 - x0) * i / float(grid_n) for i in range(grid_n + 1)]
    zs = [z0 + (z1 - z0) * i / float(grid_n) for i in range(grid_n + 1)]
    for ix in range(grid_n):
        for iz in range(grid_n):
            xa, xb = xs[ix], xs[ix + 1]
            za, zb = zs[iz], zs[iz + 1]
            gs = [sc.ground_y(px, pz) for px in (xa, xb) for pz in (za, zb)] + [sc.ground_y(px, pz) for px in (xa, xb) for pz in (za, zb)]
            # reject a cell if any corner or center is asphalt
            cxm, czm = 0.5 * (xa + xb), 0.5 * (za + zb)
            if any(_is_asph(sc, px, pz) for px, pz in ((xa, za), (xb, za), (xb, zb), (xa, zb), (cxm, czm))):
                continue
            yb = min(gs) - skirt
            yt = max(gs) + top_off
            _add_box_world_m(sc, xa, xb, yb, yt, za, zb, mat_top)
            # optional sandstone/retaining side trim band if requested
            if mat_side != mat_top:
                _add_box_world_m(sc, xa - 0.04, xb + 0.04, yt - 0.28, yt - 0.04, za - 0.04, zb + 0.04, mat_side)


def _add_terrain_lawn_patch(sc: MapScene, x0: float, x1: float, z0: float, z1: float,
                            mat: str = "grass", cell: float = 3.0, lift: float = 0.07,
                            skirt: float = 0.55, max_cells: int = 420) -> int:
    """Terrain-conforming lawn / meadow grid clipped strictly clear of GM_ASPHALT."""
    nx = max(1, int((x1 - x0) / cell))
    nz = max(1, int((z1 - z0) / cell))
    cells: dict[tuple[int, int], tuple[float, float, float, float, list[float]]] = {}
    for ix in range(nx):
        for iz in range(nz):
            xa = x0 + ix * cell; xb = xa + cell
            za = z0 + iz * cell; zb = za + cell
            pts = [(xa, za), (xb, za), (xb, zb), (xa, zb), (0.5 * (xa + xb), 0.5 * (za + zb))]
            if any(_is_asph(sc, px, pz) for px, pz in pts):
                continue
            ys = [sc.ground_y(xa, za), sc.ground_y(xb, za), sc.ground_y(xb, zb), sc.ground_y(xa, zb)]
            # reject wildly uneven cliff cells
            if max(ys) - min(ys) > 2.4:
                continue
            cells[(ix, iz)] = (xa, xb, za, zb, ys)
            if len(cells) >= max_cells:
                break
        if len(cells) >= max_cells:
            break
    for (ix, iz), (xa, xb, za, zb, ys) in cells.items():
        p00 = (xa, ys[0] + lift, za); p10 = (xb, ys[1] + lift, za)
        p11 = (xb, ys[2] + lift, zb); p01 = (xa, ys[3] + lift, zb)
        _wquad(sc, [p00, p10, p11, p01], mat, (0.0, 1.0, 0.0), uv_scale=0.22)
        yb = min(ys) - skirt
        if (ix - 1, iz) not in cells:
            _wquad(sc, [(xa, yb, zb), (xa, yb, za), p00, p01], mat, (-1.0, 0.0, 0.0), uv_scale=0.22)
        if (ix + 1, iz) not in cells:
            _wquad(sc, [(xb, yb, za), (xb, yb, zb), p11, p10], mat, (1.0, 0.0, 0.0), uv_scale=0.22)
        if (ix, iz - 1) not in cells:
            _wquad(sc, [(xa, yb, za), (xb, yb, za), p10, p00], mat, (0.0, 0.0, -1.0), uv_scale=0.22)
        if (ix, iz + 1) not in cells:
            _wquad(sc, [(xb, yb, zb), (xa, yb, zb), p01, p11], mat, (0.0, 0.0, 1.0), uv_scale=0.22)
    return len(cells)


def _add_gravel_path(sc: MapScene, pts_xz: list[tuple[float, float]], width: float = 1.8,
                     mat: str = "granite_de", step: float = 2.4) -> int:
    """Terrain-conforming park footpath strip that skips any segment touching asphalt."""
    samples: list[tuple[float, float, float, float]] = []
    for i in range(len(pts_xz) - 1):
        x0, z0 = pts_xz[i]; x1, z1 = pts_xz[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        if L < 0.2:
            continue
        n = max(1, int(math.ceil(L / step)))
        nx, nz = -(z1 - z0) / L, (x1 - x0) / L
        for k in range(n + (1 if i == len(pts_xz) - 2 else 0)):
            t = k / float(n)
            samples.append((x0 + t * (x1 - x0), z0 + t * (z1 - z0), nx, nz))
    hw = width * 0.5
    n_ok = 0
    for i in range(len(samples) - 1):
        ax, az, anx, anz = samples[i]
        bx, bz, bnx, bnz = samples[i + 1]
        nx = 0.5 * (anx + bnx); nz = 0.5 * (anz + bnz)
        nl = math.hypot(nx, nz) or 1.0
        nx, nz = nx / nl, nz / nl
        c = [(ax + nx * hw, az + nz * hw), (ax - nx * hw, az - nz * hw),
             (bx - nx * hw, bz - nz * hw), (bx + nx * hw, bz + nz * hw)]
        cm = (0.5 * (ax + bx), 0.5 * (az + bz))
        if any(_is_asph(sc, px, pz) for px, pz in c) or _is_asph(sc, cm[0], cm[1]):
            continue
        yt = [sc.ground_y(px, pz) + 0.07 for px, pz in c]
        yb = min(yt) - 0.45
        _wquad(sc, [(c[0][0], yt[0], c[0][1]), (c[1][0], yt[1], c[1][1]),
                    (c[2][0], yt[2], c[2][1]), (c[3][0], yt[3], c[3][1])], mat, (0.0, 1.0, 0.0), uv_scale=0.35)
        # thin side skirts
        _wquad(sc, [(c[1][0], yb, c[1][1]), (c[2][0], yb, c[2][1]),
                    (c[2][0], yt[2], c[2][1]), (c[1][0], yt[1], c[1][1])], mat, (-nz, 0.0, nx), uv_scale=0.35)
        _wquad(sc, [(c[3][0], yb, c[3][1]), (c[0][0], yb, c[0][1]),
                    (c[0][0], yt[0], c[0][1]), (c[3][0], yt[3], c[3][1])], mat, (nz, 0.0, -nx), uv_scale=0.35)
        n_ok += 1
    return n_ok


def _add_flower_bed(sc: MapScene, wx: float, wz: float, sx: float = 1.6, sz: float = 0.9, yaw_deg: float = 0.0,
                    mat: str = "FlowerRedDE") -> bool:
    sp = _safe_spot(sc, wx, wz, pad=max(sx, sz) * 0.6 + 0.3)
    if sp is None:
        return False
    px, pz = sp
    by = _prop_base_y(sc, px, pz, r=max(sx, sz) * 0.5)
    yaw = math.radians(yaw_deg)
    _add_box_local_rot(sc, px, by + 0.18, pz, sx, 0.36, sz, yaw, "plinth_dark_de")
    _add_box_local_rot(sc, px, by + 0.42, pz, sx - 0.16, 0.18, sz - 0.16, yaw, mat)
    return True


# ==============================================================================
# Periodic / modern building generator (lightweight facade)
# ==============================================================================

def _add_period_building(sc: MapScene, bld: dict, bbox: list[float], idx: int, hero_style: bool = False,
                         skip_categories: tuple[str, ...] = (), flat_roof_mat: str | None = None,
                         roof_extra: bool = False, only_stoop_if_residential: bool = True,
                         transom_threshold: float = 0.0) -> object | None:
    h_total = float(bld.get("height_m") or 10.0)
    area = float(bld.get("area_m2") or 0.0)
    btype = (bld.get("building_type") or "yes").lower()
    wall_tag = (bld.get("building_colour") or "").lower()
    mat_tag = (bld.get("building_material") or "").lower()
    rshp = (bld.get("roof_shape") or "").lower()
    rcol = (bld.get("roof_colour") or "").lower()
    if btype in skip_categories:
        return None
    tiny = (area < 45.0 or h_total < 4.2 or btype in ("garages", "garage"))

    # Use OSM polygon directly when 4-8 clean points and clear; else oriented rect
    poly_raw = [(float(p[0]), float(p[1])) for p in bld["polygon_world"]]
    if len(poly_raw) > 3 and math.hypot(poly_raw[0][0] - poly_raw[-1][0], poly_raw[0][1] - poly_raw[-1][1]) < 0.2:
        poly_raw = poly_raw[:-1]
    corners_raw, metrics = kbk.oriented_rect_from_poly(poly_raw)
    # Cycle 7: reject pathological "ring" LoD2 parts (tiny reported area but huge oriented bounding box)
    # that would otherwise extrude into giant misleading boxes smothering yards/courtyards.
    rect_area = float(metrics["length"]) * float(metrics["width"])
    if area > 0.0 and rect_area > max(area * 12.0, 900.0):
        return None
    if rect_area > 3600.0 and area < 260.0:
        return None
    corners = _shrink_corners_clear(sc, corners_raw, bbox, pad=0.55)
    if corners is None:
        return None

    # Wall palette
    if "brick" in mat_tag or "red" in wall_tag:
        wall_mat = "brick_red_de" if idx % 3 != 0 else "brick_sand_de"
    elif "stone" in mat_tag or btype in ("public", "civic"):
        wall_mat = "stone_wall_de"
    elif btype in ("office", "commercial", "retail", "industrial", "warehouse", "hospital", "school", "sports_centre"):
        wall_mat = "plaster_grey_de" if idx % 2 == 0 else "KlinikWhiteDE"
    elif btype in ("apartments", "detached", "house", "residential"):
        palette = ["plaster_cream_de", "PlasterIvoryDE", "PlasterOchreDE", "plaster_warm_de", "PlasterSageDE", "brick_sand_de"]
        wall_mat = palette[idx % len(palette)]
    else:
        palette = ["plaster_cream_de", "plaster_warm_de", "PlasterIvoryDE", "plaster_grey_de"]
        wall_mat = palette[idx % len(palette)]

    if "flat" in rshp or btype in ("commercial", "retail", "office", "supermarket", "parking", "school", "sports_hall", "hospital", "industrial", "warehouse"):
        roof = "flat"
        roof_mat = "roof_slate_de" if h_total > 12.0 else "concrete_conc"
    elif ("hip" in rshp or "pyramidal" in rshp) and h_total < 19.0:
        roof = "hip"
        roof_mat = "roof_slate_de" if ("slate" in rcol or "grey" in rcol or idx % 3 == 0) else "roof_clay_de"
    else:
        roof = "gable"
        roof_mat = "roof_slate_de" if ("slate" in rcol or "grey" in rcol or idx % 5 == 0) else "roof_clay_de"

    roof_allowance = 2.5 if roof in ("gable", "hip") else 0.55
    wall_h = max(3.1, h_total - roof_allowance)
    floors = max(1, min(12, int(round(wall_h / 3.15))))
    floor_h = max(2.75, min(3.75, wall_h / float(floors)))

    bld_obj = sc.add_building(
        corners, floors=floors, floor_h=floor_h, roof=roof,
        roof_mat=roof_mat, wall_mat=wall_mat, plinth_h=0.60,
        mask=False, collider=False, name=f"b_{idx:03d}",
    )

    if not tiny and area >= 35.0:
        ccx = sum(p[0] for p in corners) / 4.0
        ccz = sum(p[1] for p in corners) / 4.0
        e0 = (corners[1][0] - corners[0][0], corners[1][1] - corners[0][1])
        e1 = (corners[2][0] - corners[1][0], corners[2][1] - corners[1][1])
        L0 = math.hypot(*e0)
        L1 = math.hypot(*e1)
        if L0 >= L1:
            c_len, c_wid, c_yaw = L0 * 0.86, L1 * 0.86, math.degrees(math.atan2(e0[1], e0[0]))
        else:
            c_len, c_wid, c_yaw = L1 * 0.86, L0 * 0.86, math.degrees(math.atan2(e1[1], e1[0]))
        rad_y = math.radians(c_yaw)
        ca, sa = math.cos(rad_y), math.sin(rad_y)
        collider_ok = True
        for su in (-0.48, -0.24, 0.0, 0.24, 0.48):
            for sv in (-0.48, -0.24, 0.0, 0.24, 0.48):
                wx_t = ccx + su * c_len * ca - sv * c_wid * sa
                wz_t = ccz + su * c_len * sa + sv * c_wid * ca
                if _is_asph(sc, wx_t, wz_t):
                    collider_ok = False
                    break
            if not collider_ok:
                break
        if collider_ok:
            sc.register_collision_box(
                f"b_{idx:03d}", "building", ccx, ccz,
                c_len, c_wid, c_yaw,
                max(0.0, bld_obj.ground_y_min), wall_h + roof_allowance,
            )

    if tiny:
        return bld_obj

    frame_mat = "WhiteFrameDE" if wall_mat.startswith(("plaster", "Plaster")) else "SandstoneTrimDE"
    has_shop = bool(bld.get("shop_name")) or (btype in ("commercial", "retail", "mixed") and floors >= 2)
    n_edges = int(bld_obj.n_edges)
    edge_ids = list(range(n_edges))
    longest_ei = max(edge_ids, key=lambda k: bld_obj.faces[str(k)]["L"]) if edge_ids else -1
    y_top = bld_obj.eave_y
    y_plinth = bld_obj.plinth_top_y
    awning_mats = ["SpaTerracottaDE", "VerdePatinaDE", "SpaGlassBlueDE", "ParkTimberDE"]

    for ei in edge_ids:
        fr = bld_obj.faces[str(ei)]
        L = float(fr["L"])
        if L < 3.0:
            continue
        bay_div = 4.1 if not hero_style else 3.8
        bays = max(1, min(10, int(round(L / bay_div))))
        bw = L / float(bays)
        is_hospital = (btype == "hospital")
        ribbon = (btype in ("office", "commercial", "retail", "hospital", "industrial", "warehouse", "school"))
        ww = min(bw * (0.72 if ribbon else 0.48), 2.3 if ribbon else 1.35)
        win_h = min(1.55 if ribbon else 1.45, floor_h - 1.15)
        start_fl = 0
        is_shop_face = has_shop and ei == longest_ei and floors >= 2 and L >= 7.5 and not tiny and _face_projection_clear(sc, fr, L, 0.25)
        if is_shop_face:
            sign_text = kbk._ascii_clean(bld.get("shop_name") or "", 22)
            sign_key = None
            if sign_text and len(sc.mat_bank._proc_files) < 12:
                try:
                    sign_key = sc.mat_bank.make_shop_sign_tex(sign_text, bg_rgb=(28, 34, 42), fg_rgb=(244, 242, 236))
                except Exception:
                    sign_key = None
            u_s0, u_s1 = 0.45, L - 0.45
            _emit_quad(sc, fr, u_s0, u_s1, y_plinth + 0.15, y_plinth + min(2.85, floor_h - 0.35), 0.035, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
            n_mull = max(2, int(round((u_s1 - u_s0) / 2.4)))
            for m_i in range(1, n_mull):
                um = u_s0 + (u_s1 - u_s0) * m_i / n_mull
                _emit_quad(sc, fr, um - 0.06, um + 0.06, y_plinth + 0.15, y_plinth + min(2.85, floor_h - 0.35), 0.045, "DarkMetalFrameDE")
            fascia_h = 0.58
            y_fas0 = y_plinth + min(2.9, floor_h - 0.3)
            if sign_key:
                _emit_quad(sc, fr, u_s0 + 0.2, u_s1 - 0.2, y_fas0, y_fas0 + fascia_h, 0.06, sign_key)
            else:
                _emit_quad(sc, fr, u_s0, u_s1, y_fas0 - 0.08, y_fas0 + fascia_h, 0.055, awning_mats[idx % 4])
            start_fl = 1

        for fl in range(start_fl, floors):
            y_bot = y_plinth + fl * floor_h + max(0.65, (floor_h - win_h) * 0.42)
            if y_bot + win_h > y_top - 0.25:
                y_bot = max(y_plinth + 0.2, y_top - 0.25 - win_h)
            if ribbon and hero_style:
                _emit_quad(sc, fr, 0.55, L - 0.55, y_bot, y_bot + win_h, 0.035, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
                n_mull = max(2, int(round((L - 1.1) / 2.2)))
                for m_i in range(1, n_mull):
                    um = 0.55 + (L - 1.1) * m_i / n_mull
                    _emit_quad(sc, fr, um - 0.055, um + 0.055, y_bot, y_bot + win_h, 0.045, "KlinikWhiteDE" if is_hospital else frame_mat)
                _emit_quad(sc, fr, 0.45, L - 0.45, y_bot - 0.12, y_bot - 0.01, 0.085, "KlinikWhiteDE" if is_hospital else frame_mat)
            else:
                for bi in range(bays):
                    uc = (bi + 0.5) * bw
                    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
                    _emit_quad(sc, fr, u0, u1, y_bot, y_bot + win_h, 0.035, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
                    if not ribbon:
                        _emit_quad(sc, fr, uc - 0.035, uc + 0.035, y_bot, y_bot + win_h, 0.045, frame_mat)
                        if win_h >= 1.05 and floor_h >= 2.70 and (hero_style or area >= transom_threshold):
                            _emit_quad(sc, fr, u0, u1, y_bot + win_h * 0.56, y_bot + win_h * 0.61, 0.042, frame_mat)
                    _emit_quad(sc, fr, u0 - 0.05, u1 + 0.05, y_bot - 0.09, y_bot - 0.01, 0.085, frame_mat)

        if hero_style:
            # cornice band under eaves
            _emit_quad(sc, fr, 0.0, L, y_top - 0.30, y_top - 0.06, 0.085, frame_mat)

        # 3D bay window / Erker on hero residential facades
        if (hero_style and ei == longest_ei and floors >= 3 and btype in ("apartments", "residential", "yes", "hotel")
                and bays >= 3 and not is_shop_face and L >= 11.0 and _face_projection_clear(sc, fr, L, 1.08)):
            b_bay = bays // 2
            u_bay = (b_bay + 0.5) * bw
            y_bay0 = y_plinth + floor_h + 0.25
            y_bay1 = min(y_top - 0.42, y_bay0 + 2.0 * floor_h - 0.15)
            _add_bay_window(sc, fr, u_bay, min(2.6, bw * 0.72), y_bay0, y_bay1, proj=0.82, mat_trim=frame_mat)

        if hero_style and ei == longest_ei and floors >= 3 and btype in ("apartments", "residential", "yes") and bays >= 3 and not is_shop_face and _face_projection_clear(sc, fr, L, 1.15):
            balc_bays = [bays // 2] if bays < 5 else ([1, bays - 2] if bays >= 5 else [1])
            for bi in balc_bays:
                if bi == bays // 2 and L >= 11.0:
                    continue
                uc = (bi + 0.5) * bw
                for fl in range(1, min(floors, 4)):
                    y_fl = y_plinth + fl * floor_h
                    _emit_quad(sc, fr, uc - 1.05, uc + 1.05, y_fl - 0.14, y_fl + 0.04, 0.85, "plinth_dark_de")
                    _emit_quad(sc, fr, uc - 1.0, uc + 1.0, y_fl + 0.04, y_fl + 0.98, 0.83, "DarkMetalFrameDE")

        # Shop awnings / cafe frontage for commercial/mixed on Allee facing edges
        if (hero_style and floors >= 2 and not is_shop_face and btype in ("commercial", "retail", "mixed", "restaurant", "cafe")
                and ei == longest_ei and 6.0 <= L <= 24.0 and _face_projection_clear(sc, fr, L, 1.1)):
            _add_awning(sc, fr, 0.8, L - 0.8, y_plinth + min(2.95, floor_h - 0.35), proj=1.0, mat=awning_mats[idx % 4])

    # Ground-floor stoop, canopy & mailbox bank on street-facing residential face (Cycle 5)
    if (not tiny and floors >= 2 and only_stoop_if_residential) and (not has_shop) and longest_ei >= 0 and (hero_style or area >= 125.0 or floors >= 4):
        fr_st = bld_obj.faces[str(longest_ei)]
        L_st = float(fr_st["L"])
        if (btype in ("apartments", "residential", "detached", "house", "yes", "hotel")
                and 6.5 <= L_st <= 32.0 and _face_projection_clear(sc, fr_st, L_st, 1.35)):
            # Place entry at ~32% along face so it doesn't collide with mid-facade bay window
            u_st = L_st * (0.24 if L_st >= 11.0 else 0.50)
            _add_entry_stoop_and_mail(sc, fr_st, u_st, y_plinth, floor_h, frame_mat=frame_mat, with_canopy=(L_st <= 18.0))

    # Roof details: chimneys + dormers on pitched roofs; light pale flat-roof membrane + skylights/plant
    cx_b, cz_b = metrics["cx"], metrics["cz"]
    c_len, c_wid, c_yaw = metrics["length"], metrics["width"], math.degrees(metrics.get("yaw_rad", 0.0))
    if roof in ("flat",):
        # Cycle 4: override mapkit's dark-brown concrete_conc deck with authentic light gravel/bitumen membranes
        if flat_roof_mat is None:
            if btype in ("hospital", "office", "commercial", "retail"):
                flat_roof_mat = "FlatRoofLightDE"
            elif "flat" in rshp and btype in ("apartments", "residential"):
                # Cycle 8: vary roof membrane tones across Mulang apartment blocks to avoid uniformity
                flat_roof_mat = ("FlatRoofWarmDE", "FlatRoofWarm2DE", "FlatRoofGravelDE", "FlatRoofGreenDE")[idx % 4]
            elif idx % 5 == 2:
                flat_roof_mat = "FlatRoofGreenDE"
            elif idx % 5 == 3:
                flat_roof_mat = "FlatRoofGravelDE"
            elif idx % 5 == 4:
                flat_roof_mat = "FlatRoofWarm2DE"
            else:
                flat_roof_mat = "FlatRoofLightDE"
        cap_poly = [(float(p[0]), float(p[1])) for p in corners] if len(corners) >= 3 else corners_raw
        _add_flat_roof_cap(sc, cap_poly, y_top, flat_roof_mat, inset=0.33, lift=0.055)
        if area >= 240.0 or roof_extra:
            n_sk = 1 if area < 700.0 else (2 if area < 1600.0 else 3)
            _add_roof_skylights(sc, cx_b, cz_b, c_len * 0.5, c_wid * 0.5, math.radians(c_yaw), y_top + 0.235,
                                rows=n_sk, cols=2 if area < 1400.0 else 3,
                                pitch_x=min(4.4, c_len * 0.25), pitch_z=min(3.6, c_wid * 0.35),
                                w=min(2.2, c_len * 0.16), d=min(1.1, c_wid * 0.14))
            if area >= 700.0:
                _add_box_local_rot(sc, cx_b, y_top + 0.85, cz_b, 2.6, 1.15, 1.7, 0.0, "KlinikGreyDE")
                _add_box_local_rot(sc, cx_b + 3.2, y_top + 0.65, cz_b - 1.8, 1.6, 0.78, 1.2, 0.0, "FlatRoofZincDE")
    elif roof in ("gable", "hip") and int(bld_obj.n_edges) != 4:
        # mapkit falls back to a flat concrete deck for >4-edge footprints: cap with a pitched/pyramid roof
        hl, hw = c_len * 0.5, c_wid * 0.5
        if roof == "hip":
            _add_sloped_roof_pyramid(sc, cx_b, y_top, cz_b, hl, hw, max(1.6, min(3.2, hw * 0.55)), metrics.get("yaw_rad", 0.0), roof_mat)
        else:
            if area < 125.0:
                _add_sloped_roof_pyramid(sc, cx_b, y_top, cz_b, hl, hw, max(1.4, min(2.8, hw * 0.52)), metrics.get("yaw_rad", 0.0), roof_mat)
            else:
                _add_box_local_rot(sc, cx_b, y_top + 0.22, cz_b, hl * 2.02, 0.44, hw * 2.02, metrics.get("yaw_rad", 0.0), "FlatRoofWarmDE")
                _add_roof_skylights(sc, cx_b, cz_b, hl, hw, metrics.get("yaw_rad", 0.0), y_top + 0.42, rows=1, cols=2,
                                    pitch_x=hl * 0.85, pitch_z=0.0, w=min(2.2, hl * 0.24), d=min(1.1, hw * 0.28))
        top_y = y_top + 0.7
        _add_box_local_rot(sc, cx_b, top_y + 0.55, cz_b, 0.75, 1.35, 0.75, 0.0, "brick_red_de", uv_scale=0.5)
    elif roof in ("gable", "hip") and area >= 90.0:
        top_y = y_top + roof_allowance * 0.72
        _add_box_local_rot(sc, cx_b, top_y + 0.55, cz_b, 0.75, 1.35, 0.75, 0.0, "brick_red_de", uv_scale=0.5)
        # Dormers on hero pitched roofs facing longest facade
        if hero_style and roof == "gable" and floors >= 2 and longest_ei >= 0 and area >= 120.0:
            fr_l = bld_obj.faces[str(longest_ei)]
            L_l = float(fr_l["L"])
            if L_l >= 8.5:
                n_d = 2 if L_l >= 15.0 else 1
                for di in range(n_d):
                    ud = L_l * (0.33 + 0.34 * di) if n_d == 2 else L_l * 0.5
                    _add_dormer(sc, fr_l, ud, y_top, roof_allowance, roof_mat, mat_trim=frame_mat, mat_wall=wall_mat)
    return bld_obj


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


# ==============================================================================
# Custom StVO signs and tram infrastructure helpers
# ==============================================================================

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


def _add_zebra_across_road(sc: MapScene, cx: float, cz: float, dir_x: float, dir_z: float,
                           cross_w: float = 3.2, max_half: float = 16.0, step: float = 0.5) -> int:
    """Scan along (dir_x,dir_z) from (cx,cz) to find contiguous asphalt run, then paint RM zebra."""
    dl = math.hypot(dir_x, dir_z) or 1.0
    ux, uz = dir_x / dl, dir_z / dl
    if not _is_asph(sc, cx, cz):
        found = None
        for k in range(1, int(max_half / step)):
            for sgn in (1.0, -1.0):
                px, pz = cx + sgn * k * step * ux, cz + sgn * k * step * uz
                if _is_asph(sc, px, pz):
                    found = (px, pz); break
            if found:
                break
        if not found:
            return 0
        cx, cz = found
    lo = 0.0
    while lo < max_half and _is_asph(sc, cx + (lo + step) * ux, cz + (lo + step) * uz):
        lo += step
    hi = 0.0
    while hi < max_half and _is_asph(sc, cx - (hi + step) * ux, cz - (hi + step) * uz):
        hi += step
    run = lo + hi
    if run < 3.0:
        return 0
    p0 = (cx - (hi + 0.4) * ux, cz - (hi + 0.4) * uz)
    p1 = (cx + (lo + 0.4) * ux, cz + (lo + 0.4) * uz)
    return _add_rm_zebra(sc, p0, p1, width=cross_w, n_stripes=max(2, int(run / 0.95)))


def _add_rm_zebra(sc: MapScene, p0: tuple[float, float], p1: tuple[float, float], width: float = 3.0, n_stripes: int = 6) -> int:
    """White zebra stripes as RM_WhiteStripeDE decals conforming to FSB road surface."""
    x0, z0 = p0
    x1, z1 = p1
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 2.0:
        return 0
    ux, uz = dx / L, dz / L
    nx, nz = -uz, ux
    # Verify most of the strip lies on asphalt
    on_count = 0
    for i in range(5):
        t = i / 4.0
        if _is_asph(sc, x0 + t * dx, z0 + t * dz):
            on_count += 1
    if on_count < 3:
        return 0
    # stripe rectangle along crossing direction: stripe width 0.5m along road axis, gap 0.5m; crossing width along track
    stripe_w = 0.48
    pitch = min(0.96, (L - 1.0) / max(1, n_stripes))
    n_stripes = max(1, min(n_stripes, int(L / pitch)))
    start = 0.5 * (L - n_stripes * pitch)
    count = 0
    for si in range(n_stripes):
        c_along = start + (si + 0.5) * pitch
        cx = x0 + ux * c_along
        cz = z0 + uz * c_along
        a0 = c_along - stripe_w * 0.5
        a1 = c_along + stripe_w * 0.5
        pts = [
            (x0 + ux * a0 - nx * width * 0.5, z0 + uz * a0 - nz * width * 0.5),
            (x0 + ux * a0 + nx * width * 0.5, z0 + uz * a0 + nz * width * 0.5),
            (x0 + ux * a1 + nx * width * 0.5, z0 + uz * a1 + nz * width * 0.5),
            (x0 + ux * a1 - nx * width * 0.5, z0 + uz * a1 - nz * width * 0.5),
        ]
        if not all(_is_asph(sc, px, pz) for px, pz in pts):
            continue
        loc = []
        for px, pz in pts:
            ry = sc.fsb.surface_y(px, pz, mode="road")
            loc.append(sc.to_local(px, ry + 0.022, pz))
        sc.mesh.add_quad_auto_uv(loc[0], loc[1], loc[2], loc[3], "RM_WhiteStripeDE", force_up=True)
        count += 1
    return count


def _add_platform_strip(sc: MapScene, pts_xz: list[tuple[float, float]], width: float = 2.4, step: float = 2.5, name: str = "plat") -> int:
    """Terrain-conforming raised tram platform ribbon along pts_xz with granite edge and yellow tactile strip."""
    # Build dense centerline samples
    samples = []
    for i in range(len(pts_xz) - 1):
        x0, z0 = pts_xz[i]
        x1, z1 = pts_xz[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(math.ceil(L / step)))
        for k in range(n + (1 if i == len(pts_xz) - 2 else 0)):
            t = k / float(n)
            samples.append((x0 + t * (x1 - x0), z0 + t * (z1 - z0), -(z1 - z0) / max(1e-6, L), (x1 - x0) / max(1e-6, L)))
    n_ok = 0
    hw = width * 0.5
    for idx in range(len(samples) - 1):
        ax, az, anx, anz = samples[idx]
        bx, bz, bnx, bnz = samples[idx + 1]
        nx = 0.5 * (anx + bnx)
        nz = 0.5 * (anz + bnz)
        nl = math.hypot(nx, nz) or 1.0
        nx, nz = nx / nl, nz / nl
        aL = (ax + nx * hw, az + nz * hw); aR = (ax - nx * hw, az - nz * hw)
        bL = (bx + nx * hw, bz + nz * hw); bR = (bx - nx * hw, bz - nz * hw)
        corners = [aL, aR, bR, bL]
        aabb_c = [(min(aL[0], aR[0], bL[0], bR[0]), min(aL[1], aR[1], bL[1], bR[1])),
                  (max(aL[0], aR[0], bL[0], bR[0]), max(aL[1], aR[1], bL[1], bR[1]))]
        if (any(_is_asph(sc, px, pz) for px, pz in corners)
                or any(_is_asph(sc, px, pz) for px, pz in aabb_c)
                or _is_asph(sc, 0.5 * (ax + bx), 0.5 * (az + bz))):
            continue
        gs = [sc.ground_y(px, pz) for px, pz in corners]
        g_max = max(gs)
        g_min = min(gs)
        top_y = g_max + 0.20
        bot_y = g_min - 0.75
        # main slab
        _add_box_world_m(
            sc, min(aL[0], aR[0], bL[0], bR[0]), max(aL[0], aR[0], bL[0], bR[0]),
            bot_y, top_y,
            min(aL[1], aR[1], bL[1], bR[1]), max(aL[1], aR[1], bL[1], bR[1]),
            "PlatformConcreteDE",
        )
        # granite curb edge along outer edge (n + offset) -> use oriented box approx around edge segment
        for side in (1.0, -1.0):
            ex0 = ax + nx * hw * side; ez0 = az + nz * hw * side
            ex1 = bx + nx * hw * side; ez1 = bz + nz * hw * side
            exm, ezm = 0.5 * (ex0 + ex1), 0.5 * (ez0 + ez1)
            yaw = math.atan2(ez1 - ez0, ex1 - ex0)
            seg_l = math.hypot(ex1 - ex0, ez1 - ez0) + 0.05
            _add_box_local_rot(sc, exm, top_y - 0.03, ezm, seg_l, 0.26, 0.20, yaw, "granite_de")
        # yellow tactile strip near track-side edge
        tx0 = ax + nx * (hw - 0.38); tz0 = az + nz * (hw - 0.38)
        tx1 = bx + nx * (hw - 0.38); tz1 = bz + nz * (hw - 0.38)
        txm, tzm = 0.5 * (tx0 + tx1), 0.5 * (tz0 + tz1)
        tyaw = math.atan2(tz1 - tz0, tx1 - tx0)
        seg_l = math.hypot(tx1 - tx0, tz1 - tz0) + 0.04
        _add_box_local_rot(sc, txm, top_y + 0.012, tzm, seg_l, 0.03, 0.30, tyaw, "TactilePavingDE")
        n_ok += 1
    return n_ok


def _add_catenary_mast(sc: MapScene, px: float, pz: float, arm_yaw_deg: float = 0.0, height: float = 8.8, arm_len: float = 3.8):
    sp = _safe_spot(sc, px, pz, pad=0.75)
    if sp is None:
        return None
    px, pz = sp
    gy = sc.ground_y(px, pz)
    _add_cyl_world(sc, px, pz, gy - 0.45, gy + height, 0.14, "CatenaryMastDE", segs=8)
    _add_cyl_world(sc, px, pz, gy - 0.55, gy + 0.35, 0.22, "concrete_conc", segs=8)
    yaw = math.radians(arm_yaw_deg)
    c, s = math.cos(yaw), math.sin(yaw)
    ax = px + 1.8 * c
    az = pz + 1.8 * s
    _add_box_local_rot(sc, ax, gy + height - 0.65, az, arm_len, 0.10, 0.10, yaw, "CatenaryMastDE")
    _add_box_local_rot(sc, px + 0.9 * c, gy + height - 0.15, pz + 0.9 * s, 2.2, 0.06, 0.06, yaw + 0.4, "CatenaryMastDE")
    return (px + arm_len * 0.82 * c, gy + height - 0.78, pz + arm_len * 0.82 * s)


def _add_catenary_wire_path(sc: MapScene, pts_xz: list[tuple[float, float]], height: float = 5.85) -> None:
    for i in range(len(pts_xz) - 1):
        x0, z0 = pts_xz[i]
        x1, z1 = pts_xz[i + 1]
        y0 = sc.ground_y(x0, z0) + height
        y1 = sc.ground_y(x1, z1) + height
        dx, dz = x1 - x0, z1 - z0
        dl = math.hypot(dx, dz)
        if dl < 0.5:
            continue
        nx, nz = -dz / dl * 0.035, dx / dl * 0.035
        p0 = sc.to_local(x0 - nx, y0, z0 - nz)
        p1 = sc.to_local(x0 + nx, y0, z0 + nz)
        p2 = sc.to_local(x1 + nx, y1, z1 + nz)
        p3 = sc.to_local(x1 - nx, y1, z1 - nz)
        sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, "CatenaryWireDE")


def _prop_base_y(sc: MapScene, wx: float, wz: float, r: float = 0.85) -> float:
    """Lowest FSB max_ground sampling across a small prop footprint minus a small embed."""
    vals = []
    for dx, dz in ((0, 0), (r, 0), (-r, 0), (0, r), (0, -r), (r * 0.7, r * 0.7), (-r * 0.7, r * 0.7), (r * 0.7, -r * 0.7), (-r * 0.7, -r * 0.7)):
        px, pz = wx + dx, wz + dz
        try:
            vals.append(sc.fsb.surface_y(px, pz, mode="max_ground"))
        except Exception:
            vals.append(sc.ground_y(px, pz))
    return float(min(vals)) - 0.08


def _add_safe_bench(sc: MapScene, wx: float, wz: float, yaw_deg: float = 0.0, pad: float = 0.8) -> bool:
    sp = _safe_spot(sc, wx, wz, pad=pad)
    if sp is None:
        return False
    by = _prop_base_y(sc, sp[0], sp[1], r=1.0)
    try:
        furniture_de.add_german_park_bench(sc, sp, yaw=math.radians(yaw_deg), base_y=by, length=1.8, add_collider=False)
        return True
    except Exception:
        return False


def _add_safe_planter(sc: MapScene, wx: float, wz: float, yaw_deg: float = 0.0, seed: int = 42, pad: float = 1.0) -> bool:
    sp = _safe_spot(sc, wx, wz, pad=pad)
    if sp is None:
        return False
    by = _prop_base_y(sc, sp[0], sp[1], r=0.9)
    try:
        furniture_de.add_hex_concrete_planter(sc, sp, yaw=math.radians(yaw_deg), base_y=by, with_shrub=True, seed=int(seed), add_collider=False)
        return True
    except Exception:
        return False


def _add_safe_bollard(sc: MapScene, wx: float, wz: float, yaw_deg: float = 0.0, pad: float = 0.4) -> bool:
    sp = _safe_spot(sc, wx, wz, pad=pad)
    if sp is None:
        return False
    by = _prop_base_y(sc, sp[0], sp[1], r=0.35)
    try:
        furniture_de.add_stvo_bollard(sc, sp, yaw=math.radians(yaw_deg), base_y=by, style="drop_post", add_collider=False)
        return True
    except Exception:
        return False


def _add_safe_pylon(sc: MapScene, wx: float, wz: float, yaw_deg: float = 0.0, pad: float = 0.5) -> bool:
    sp = _safe_spot(sc, wx, wz, pad=pad)
    if sp is None:
        return False
    by = _prop_base_y(sc, sp[0], sp[1], r=0.45)
    try:
        furniture_de.add_nvv_stop_pylon(sc, sp, yaw=math.radians(yaw_deg), base_y=by, add_collider=False)
        return True
    except Exception:
        return False


def _add_safe_shelter(sc: MapScene, wx: float, wz: float, yaw_deg: float = 0.0, bays: int = 2) -> bool:
    L = bays * 2.65
    D = 1.65
    r = 0.55 * math.hypot(L, D)
    sp = _safe_spot(sc, wx, wz, pad=r * 0.92, max_r=2.2)
    if sp is None:
        return False
    # verify extra grid around footprint
    c, s = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    for fu in (-0.5, 0.0, 0.5):
        for fv in (-0.5, 0.0, 0.5):
            px = sp[0] + fu * L * c - fv * D * s
            pz = sp[1] + fu * L * s + fv * D * c
            if not _clear_of_asphalt(sc, px, pz, 0.25):
                return False
    try:
        sc.add_bus_shelter(sp, yaw=math.radians(yaw_deg), bays=bays, style="de_glass_dark")
        return True
    except Exception:
        return False


def _add_safe_stvo(sc: MapScene, wx: float, wz: float, yaw_deg: float = 0.0, code: str = "Z205", pad: float = 0.85) -> bool:
    sp = _safe_spot(sc, wx, wz, pad=pad, max_r=3.0)
    if sp is None:
        return False
    _add_custom_stvo_sign(sc, sp[0], sp[1], yaw_rad=math.radians(yaw_deg), code=code)
    return True


def _add_safe_lamp_row(sc: MapScene, pts_xz: list[tuple[float, float]], spacing: float = 28.0, height: float = 7.8, min_dedup_m: float = 13.0) -> int:
    """Resample polyline at spacing, validate each station well clear of asphalt (pad 1.45 m),
    then place individual lamps so _finalize_clean_physics never strips a pole leaving a floating head."""
    pts = [(float(p[0]), float(p[1])) for p in pts_xz]
    if not pts:
        return 0
    spacing = max(6.0, float(spacing))
    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    total = cum[-1]
    stations: list[tuple[float, float]] = []
    if total < 1e-3:
        stations = [pts[0]]
    else:
        n_l = max(1, int(math.floor(total / spacing)))
        for k in range(n_l + 1):
            s_t = k * (total / max(1, n_l))
            for i in range(len(pts) - 1):
                if cum[i] <= s_t <= cum[i + 1] or i == len(pts) - 2:
                    seg = max(1e-6, cum[i + 1] - cum[i])
                    t = max(0.0, min(1.0, (s_t - cum[i]) / seg))
                    stations.append((pts[i][0] + t * (pts[i + 1][0] - pts[i][0]),
                                     pts[i][1] + t * (pts[i + 1][1] - pts[i][1])))
                    break
    placed = 0
    for sx_, sz_ in stations:
        sp = _safe_spot(sc, sx_, sz_, pad=1.45, max_r=3.6)
        if sp is None:
            continue
        if not _clear_of_asphalt(sc, sp[0], sp[1], 1.35):
            continue
        try:
            n = int(sc.add_lamp_row([sp], spacing=1.0, style="de_galv_led", min_dedup_m=min_dedup_m, height=height) or 0)
            placed += n
        except Exception:
            pass
    return placed


def _add_safe_tree(sc: MapScene, wx: float, wz: float, species: str = "linden", scale: float = 1.0,
                   yaw_deg: float = 0.0, existing: list[tuple[float, float]] | None = None,
                   min_sep: float = 7.0, pad: float = 1.0) -> bool:
    if not _clear_of_asphalt(sc, wx, wz, pad):
        return False
    if existing:
        for ox, oz in existing:
            if math.hypot(wx - ox, wz - oz) < min_sep:
                return False
    sc.add_tree((wx, wz), species=species, scale=scale, yaw_deg=yaw_deg)
    if existing is not None:
        existing.append((wx, wz))
    return True


def _add_cafe_terrace(sc: MapScene, wx: float, wz: float, yaw_deg: float = 0.0, n_tables: int = 2,
                      canopy_mat: str = "SpaParasolDE", seed: int = 100) -> int:
    """German sidewalk cafe terrace: round bistro tables, simple bistro chairs, parasols on safe clear spots."""
    c, s = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    placed = 0
    for ti in range(n_tables):
        off = (ti - (n_tables - 1) * 0.5) * 2.7
        for lat in (0.0, 0.30 if ti % 2 else -0.30):
            px = wx + c * off - s * lat
            pz = wz + s * off + c * lat
            sp = _safe_spot(sc, px, pz, pad=1.15, max_r=1.8)
            if sp is None:
                continue
            bx, bz = sp
            by = _prop_base_y(sc, bx, bz, r=0.8)
            _add_cyl_world(sc, bx, bz, by, by + 0.72, 0.045, "DarkMetalFrameDE", segs=6)
            _add_cyl_world(sc, bx, bz, by + 0.72, by + 0.77, 0.40, "SpaWhiteTrimDE", segs=10)
            _add_cyl_world(sc, bx, bz, by + 0.02, by + 0.07, 0.22, "DarkMetalFrameDE", segs=8)
            # 3 simple bistro chairs around table
            for ci in range(3):
                ang = math.radians(yaw_deg + 40.0 + ci * 120.0 + ti * 25.0)
                chx = bx + math.cos(ang) * 0.72
                chz = bz + math.sin(ang) * 0.72
                cyaw = math.atan2(bz - chz, bx - chx)
                _add_box_local_rot(sc, chx, by + 0.45, chz, 0.40, 0.05, 0.40, cyaw, "ParkTimberDE")
                _add_box_local_rot(sc, chx - math.cos(cyaw) * 0.19, by + 0.72, chz - math.sin(cyaw) * 0.19, 0.06, 0.50, 0.40, cyaw, "ParkTimberDE")
                for lgx, lgz in ((0.16, 0.16), (-0.16, 0.16), (0.16, -0.16), (-0.16, -0.16)):
                    _add_cyl_world(sc, chx + lgx, chz + lgz, by, by + 0.45, 0.022, "DarkMetalFrameDE", segs=4, cap_top=False)
            if ti % 2 == 0:
                _add_parasol(sc, bx, bz, by + 0.06, radius=1.45, height=2.42, canopy_mat=canopy_mat)
            placed += 1
            break
    return placed


def _add_garden_fence(sc: MapScene, p0: tuple[float, float], p1: tuple[float, float], post_h: float = 1.15,
                      mat_post: str = "DarkMetalFrameDE") -> int:
    """Low decorative garden / terrace metal picket fence between two clear points."""
    x0, z0 = p0; x1, z1 = p1
    L = math.hypot(x1 - x0, z1 - z0)
    if L < 1.5:
        return 0
    for k in range(int(L / 1.2) + 1):
        t = k / max(1.0, float(int(L / 1.2)))
        px, pz = x0 + t * (x1 - x0), z0 + t * (z1 - z0)
        if not _clear_of_asphalt(sc, px, pz, 0.35):
            return 0
    yaw = math.atan2(z1 - z0, x1 - x0)
    mx, mz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
    gy0 = _prop_base_y(sc, x0, z0, r=0.4); gy1 = _prop_base_y(sc, x1, z1, r=0.4)
    gy = min(gy0, gy1)
    # posts + top & bottom rails + pickets
    n_posts = max(2, int(round(L / 2.2)) + 1)
    for k in range(n_posts):
        t = k / float(n_posts - 1)
        px, pz = x0 + t * (x1 - x0), z0 + t * (z1 - z0)
        _add_box_local_rot(sc, px, gy + post_h * 0.5 + 0.08, pz, 0.07, post_h + 0.16, 0.07, yaw, mat_post)
    _add_box_local_rot(sc, mx, gy + post_h * 0.92, mz, L, 0.055, 0.045, yaw, mat_post)
    _add_box_local_rot(sc, mx, gy + 0.28, mz, L, 0.045, 0.04, yaw, mat_post)
    return 1


def _add_compact_hedge(sc: MapScene, pts_xz: list[tuple[float, float]], height: float = 1.05, width: float = 0.78,
                       seed: int = 42, max_seg: float = 6.5) -> int:
    """Organic alpha-mask hedges in safe compact segments near grounded structures."""
    n_done = 0
    # break long polylines into short segments so leaf-card clusters stay compact
    for i in range(len(pts_xz) - 1):
        x0, z0 = pts_xz[i]
        x1, z1 = pts_xz[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        if L < 1.0:
            continue
        # sample clear check
        ok = True
        n_chk = max(2, int(L / 1.0))
        for k in range(n_chk + 1):
            t = k / float(n_chk)
            px, pz = x0 + t * (x1 - x0), z0 + t * (z1 - z0)
            if not _clear_of_asphalt(sc, px, pz, width * 0.5 + 0.35):
                ok = False
                break
        if not ok:
            continue
        try:
            sc.add_hedge([(x0, z0), (x1, z1)], height=height, width=width, style="privet_trimmed", seed=seed + i * 7)
            n_done += 1
        except Exception:
            continue
    return n_done


# ==============================================================================
# HERO 1: Kurhessen-Therme bespoke spa complex + outdoor thermal pool + forecourt
# ==============================================================================

THERME_POLY = [
    (1667.5, -6736.5), (1667.2, -6755.7), (1666.8, -6785.4), (1672.2, -6790.0),
    (1672.8, -6803.3), (1676.8, -6806.6), (1673.4, -6814.0), (1681.0, -6817.6),
    (1707.8, -6835.0), (1723.4, -6827.2), (1723.4, -6792.3), (1723.0, -6780.8),
    (1728.0, -6771.2), (1714.0, -6761.8), (1714.2, -6745.4), (1706.2, -6740.5),
    (1695.0, -6716.5),
]


def _add_kurhessen_therme(sc: MapScene, bld_ugsi: dict | None = None, bld_ugsz: dict | None = None,
                          bld_ugsw: dict | None = None) -> None:
    poly = THERME_POLY
    cx = sum(p[0] for p in poly) / len(poly)
    cz = sum(p[1] for p in poly) / len(poly)
    g_samples = []
    for i in range(len(poly)):
        p0 = poly[i]; p1 = poly[(i + 1) % len(poly)]
        for k in (0.0, 0.35, 0.7, 1.0):
            px = p0[0] + k * (p1[0] - p0[0])
            pz = p0[1] + k * (p1[1] - p0[1])
            g_samples.append(sc.ground_y(px, pz))
            g_samples.append(sc.ground_y(px * 0.85 + cx * 0.15, pz * 0.85 + cz * 0.15))
    g_min = min(g_samples)
    g_max = max(g_samples)
    # Stepped buried base podium terrace around main complex
    base_top = g_min + 0.55
    _add_box_world_m(sc, 1664.0, 1733.0, g_min - 2.4, base_top, -6838.0, -6712.0, "SpaSandstoneDE")
    # Upper stepped plinth terrace for east entrance court (x 1726..1736, z -6795..-6770)
    _add_box_world_m(sc, 1726.0, 1731.5, g_min - 1.5, g_min + 0.78, -6795.5, -6770.0, "SpaSandstoneDE")

    # --- Volume 1: Main lower bath-hall wing (3 floors on real 17-pt OSM outline, eave ~11.3m) ---
    bh = sc.add_building(
        poly, floors=3, floor_h=3.40, roof="flat",
        roof_mat="SpaCopperRoofDE", wall_mat="SpaWarmStuccoDE",
        plinth_h=1.10, mask=False, collider=False, name="kurhessen_therme_main",
    )

    bh_coll_ok = True
    for su in (-0.4, -0.2, 0.0, 0.2, 0.4):
        for sv in (-0.35, 0.0, 0.35):
            wx_t = 1697.4 + su * 104.0
            wz_t = -6775.7 + sv * 48.0
            if _is_asph(sc, wx_t, wz_t):
                bh_coll_ok = False
    if bh_coll_ok:
        sc.register_collision_box(
            "kurhessen_therme_main", "building", 1697.4, -6775.7,
            100.0, 48.0, 90.8, g_min, 15.2,
            footprint_xz=[[round(p[0], 2), round(p[1], 2)] for p in poly],
        )

    y_p = bh.plinth_top_y
    y_eave = bh.eave_y
    # Custom facade: indigo glass curtain wall + sandstone piers + white vertical fins + spandrel bands
    for ei in range(bh.n_edges):
        fr = bh.faces[str(ei)]
        L = float(fr["L"])
        if L < 3.0:
            continue
        _emit_quad(sc, fr, 0.0, L, y_p, y_p + 0.90, 0.06, "SpaSandstoneDE")
        bays = max(2, min(12, int(round(L / 4.2))))
        bw = L / float(bays)
        for fl in range(3):
            yb = y_p + 1.05 + fl * 3.40
            yt = min(y_eave - 0.18, yb + 2.30)
            glass_mat = "THA7WindowAtlasDE" if (fl + ei) % 3 != 0 else "SpaGlassBlueDE"
            _emit_quad(sc, fr, 0.35, L - 0.35, yb, yt, 0.045, glass_mat, uv_rect=(0.05, 0.05, 0.45, 0.95) if glass_mat == "THA7WindowAtlasDE" else None)
            _emit_quad(sc, fr, 0.25, L - 0.25, yb - 0.36, yb - 0.02, 0.05, "SpaSandstoneDE")
        for bi in range(bays + 1):
            u = min(L - 0.15, max(0.15, bi * bw))
            _emit_quad(sc, fr, u - 0.28, u + 0.28, y_p, y_eave - 0.20, 0.085, "SpaWhiteTrimDE")
        _emit_quad(sc, fr, 0.0, L, y_eave - 0.24, y_eave + 0.34, 0.12, "SpaSandstoneDE")

    roof_y = y_eave + 0.45
    # Cycle 4: pale zinc/gravel main roof deck over dark concrete slab, skylight strips + silver accents
    _add_flat_roof_cap(sc, poly, y_eave, "FlatRoofZincDE", inset=0.36, lift=0.06)
    for sk_y in (-6756.0, -6764.0, -6792.0, -6800.0):
        _add_box_local_rot(sc, 1684.0, roof_y - 0.05, sk_y, 2.0, 0.30, 3.6, 0.0, "SpaWhiteTrimDE")
        _add_box_local_rot(sc, 1684.0, roof_y + 0.12, sk_y, 1.7, 0.16, 3.2, 0.0, "SpaGlassBlueDE")
        _add_box_local_rot(sc, 1717.5, roof_y - 0.05, sk_y, 2.0, 0.30, 3.6, 0.0, "SpaWhiteTrimDE")
        _add_box_local_rot(sc, 1717.5, roof_y + 0.12, sk_y, 1.7, 0.16, 3.2, 0.0, "SpaGlassBlueDE")
    # --- Volume 2: Curved glazed barrel-vault bath hall crowning the main roof (x 1688..1712, z -6800..-6752) ---
    _add_barrel_vault(sc, 1700.0, -6752.5, -6800.0, 11.2, roof_y - 0.15, 3.85, "SpaGlassBlueDE", "SpaCopperRoofDE", segs=8)
    # Bright silver standing-seam ribs over the copper barrel vault crown
    _add_box_local_rot(sc, 1700.0, roof_y + 3.98, -6776.0, 0.34, 0.20, 47.4, 0.0, "SpaSilverRoofDE")
    for rz_s in (-6753.0, -6760.5, -6791.5, -6799.5):
        _add_box_local_rot(sc, 1700.0, roof_y + 3.92, rz_s, 5.2, 0.20, 0.34, 0.0, "SpaSilverRoofDE")
    # Clerestory spine lantern along barrel ridge
    _add_box_local_rot(sc, 1700.0, roof_y + 3.82, -6776.0, 1.8, 0.55, 22.0, 0.0, "SpaGlassTealDE")
    _add_box_local_rot(sc, 1700.0, roof_y + 4.12, -6776.0, 2.2, 0.16, 22.5, 0.0, "SpaCopperRoofDE")
    # Mechanical copper roof boxes flanking hall - lowered, parapet-merged with standing-seam silver crown & louver vents
    _add_box_local_rot(sc, 1687.2, roof_y + 0.62, -6764.0, 3.2, 1.18, 6.2, 0.0, "SpaCopperRoofDE")
    _add_box_local_rot(sc, 1687.2, roof_y + 1.24, -6764.0, 3.3, 0.12, 6.3, 0.0, "SpaSilverRoofDE")
    _add_box_local_rot(sc, 1687.2, roof_y + 1.22, -6764.0, 0.36, 0.10, 5.8, 0.0, "SpaCopperRoofDE")
    for v_z in (-6766.2, -6764.0, -6761.8):
        _add_box_local_rot(sc, 1688.72, roof_y + 0.68, v_z, 0.10, 0.72, 1.65, 0.0, "FlatRoofZincDE")
    _add_box_local_rot(sc, 1709.5, roof_y + 0.62, -6792.0, 3.5, 1.18, 7.2, 0.0, "SpaCopperRoofDE")
    _add_box_local_rot(sc, 1709.5, roof_y + 1.24, -6792.0, 3.6, 0.12, 7.3, 0.0, "SpaSilverRoofDE")
    _add_box_local_rot(sc, 1709.5, roof_y + 1.22, -6792.0, 0.36, 0.10, 6.8, 0.0, "SpaCopperRoofDE")
    for v_z in (-6794.6, -6792.0, -6789.4):
        _add_box_local_rot(sc, 1711.22, roof_y + 0.68, v_z, 0.10, 0.72, 1.85, 0.0, "FlatRoofZincDE")
    # Extra low zinc perimeter skylight strips along north-west roof shoulder to tie parapet cleanly
    for sk_x in (1674.5, 1692.0):
        _add_box_local_rot(sc, sk_x, roof_y - 0.03, -6776.0, 2.2, 0.22, 4.8, math.radians(12.0), "SpaWhiteTrimDE")
        _add_box_local_rot(sc, sk_x, roof_y + 0.11, -6776.0, 1.85, 0.12, 4.4, math.radians(12.0), "SpaGlassBlueDE")

    # --- Volume 3: Stepped South Thermal Bath & Slide Wing (real LoD2 ugsi, h=15.02m) ---
    if bld_ugsi is not None:
        poly_s = [(float(p[0]), float(p[1])) for p in bld_ugsi["polygon_world"]]
        if len(poly_s) > 3 and math.hypot(poly_s[0][0] - poly_s[-1][0], poly_s[0][1] - poly_s[-1][1]) < 0.2:
            poly_s = poly_s[:-1]
        bh_s = sc.add_building(
            poly_s, floors=4, floor_h=3.45, roof="hip",
            roof_mat="SpaCopperRoofDE", wall_mat="SpaSandstoneDE",
            plinth_h=0.85, mask=False, collider=False, name="therme_south_wing",
        )
        yp_s, ye_s = bh_s.plinth_top_y, bh_s.eave_y
        for ei in range(bh_s.n_edges):
            fr = bh_s.faces[str(ei)]
            L = float(fr["L"])
            if L < 3.5:
                continue
            # vertical fluted sandstone piers + tall arched-feel ribbon glazing
            for fl in range(4):
                yb = yp_s + 0.85 + fl * 3.45
                yt = min(ye_s - 0.2, yb + 2.25)
                _emit_quad(sc, fr, 0.55, L - 0.55, yb, yt, 0.045, "SpaGlassBlueDE")
                n_m = max(2, int(round((L - 1.1) / 2.4)))
                for mi in range(1, n_m):
                    um = 0.55 + (L - 1.1) * mi / n_m
                    _emit_quad(sc, fr, um - 0.06, um + 0.06, yb, yt, 0.055, "SpaWhiteTrimDE")
                _emit_quad(sc, fr, 0.35, L - 0.35, yb - 0.20, yb - 0.02, 0.08, "SpaWhiteTrimDE")
            _emit_quad(sc, fr, 0.0, L, ye_s - 0.22, ye_s + 0.32, 0.11, "SpaWhiteTrimDE")
        # copper roof lantern
        _add_box_local_rot(sc, 1703.0, ye_s + bh_s.roof_h + 0.55, -6821.0, 6.5, 1.05, 4.0, math.radians(108.0), "SpaGlassTealDE")
        _add_box_local_rot(sc, 1703.0, ye_s + bh_s.roof_h + 1.10, -6821.0, 7.0, 0.18, 4.5, math.radians(108.0), "SpaCopperRoofDE")
        # light silver membrane cap for the multi-edge flat fallback roof of south wing
        _add_flat_roof_cap(sc, poly_s, ye_s, "SpaSilverRoofDE", inset=0.36, lift=0.06)

    # --- Volume 4: Stepped North-East Entrance & Foyer Wing (real LoD2 ugsz, h=8.69m) ---
    if bld_ugsz is not None:
        poly_e = [(float(p[0]), float(p[1])) for p in bld_ugsz["polygon_world"]]
        if len(poly_e) > 3 and math.hypot(poly_e[0][0] - poly_e[-1][0], poly_e[0][1] - poly_e[-1][1]) < 0.2:
            poly_e = poly_e[:-1]
        bh_e = sc.add_building(
            poly_e, floors=3, floor_h=3.20, roof="flat",
            roof_mat="SpaCopperRoofDE", wall_mat="SpaSandstoneDE",
            plinth_h=0.85, mask=False, collider=False, name="therme_entrance_wing",
        )
        yp_e, ye_e = bh_e.plinth_top_y, bh_e.eave_y
        for ei in range(bh_e.n_edges):
            fr = bh_e.faces[str(ei)]
            L = float(fr["L"])
            if L < 3.5:
                continue
            # full-height glazed foyer curtain wall with warm sandstone piers
            _emit_quad(sc, fr, 0.55, L - 0.55, yp_e + 0.35, ye_e - 0.45, 0.045, "SpaGlassBlueDE")
            _emit_quad(sc, fr, 0.55, L - 0.55, yp_e + 0.35, yp_e + 2.75, 0.05, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
            n_m = max(2, int(round(L / 3.2)))
            for mi in range(n_m + 1):
                u = min(L - 0.18, max(0.18, mi * (L / n_m)))
                _emit_quad(sc, fr, u - 0.22, u + 0.22, yp_e, ye_e - 0.15, 0.09, "SpaSandstoneDE")
            _emit_quad(sc, fr, 0.0, L, ye_e - 0.55, ye_e + 0.28, 0.13, "SpaCopperRoofDE")
        # overhanging copper eave canopy around entrance wing
        _add_box_local_rot(sc, 1710.0, ye_e + 0.35, -6749.0, 34.0, 0.30, 20.0, math.radians(126.0), "SpaCopperRoofDE")
        _add_flat_roof_cap(sc, poly_e, ye_e, "FlatRoofZincDE", inset=0.36, lift=0.06)
        # recessed east foyer portal at x~1732..1736, z~-6780
        _add_box_world_m(sc, 1730.0, 1736.2, g_min - 0.5, ye_e - 0.15, -6785.0, -6770.5, "SpaGlassBlueDE")
        _add_box_world_m(sc, 1728.5, 1737.0, ye_e - 0.20, ye_e + 0.22, -6787.0, -6768.5, "SpaCopperRoofDE")
        for cz_c in (-6783.5, -6778.5, -6773.5):
            _add_cyl_world(sc, 1736.6, cz_c, g_min - 0.4, ye_e - 0.18, 0.18, "SpaWhiteTrimDE", segs=8, cap_top=False)
        # KURHESSEN-THERME main fascia sign facing east court (refined scale + slim copper bezel)
        try:
            sign_key = sc.mat_bank.make_shop_sign_tex("KURHESSEN-THERME", bg_rgb=(22, 48, 86), fg_rgb=(246, 250, 252))
        except Exception:
            sign_key = None
        if sign_key:
            _add_box_world_m(sc, 1734.9, 1735.55, ye_e + 0.22, ye_e + 1.04, -6789.2, -6771.8, "SpaSandstoneDE")
            _add_box_world_m(sc, 1735.52, 1735.70, ye_e + 1.02, ye_e + 1.10, -6789.4, -6771.6, "SpaCopperRoofDE")
            pts_l = [
                sc.to_local(1735.42, ye_e + 0.29, -6788.9),
                sc.to_local(1735.42, ye_e + 0.29, -6772.1),
                sc.to_local(1735.42, ye_e + 0.97, -6772.1),
                sc.to_local(1735.42, ye_e + 0.97, -6788.9),
            ]
            sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts_l], sign_key,
                             uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)

    # --- Volume 5: North-West Sauna & Wellness Wing (real LoD2 ugsw, h=10.32m) ---
    if bld_ugsw is not None:
        poly_w = [(float(p[0]), float(p[1])) for p in bld_ugsw["polygon_world"]]
        if len(poly_w) > 3 and math.hypot(poly_w[0][0] - poly_w[-1][0], poly_w[0][1] - poly_w[-1][1]) < 0.2:
            poly_w = poly_w[:-1]
        bh_w = sc.add_building(
            poly_w, floors=3, floor_h=3.15, roof="hip",
            roof_mat="SpaCopperRoofDE", wall_mat="SpaWarmStuccoDE",
            plinth_h=0.80, mask=False, collider=False, name="therme_sauna_wing",
        )
        yp_w, ye_w = bh_w.plinth_top_y, bh_w.eave_y
        for ei in range(bh_w.n_edges):
            fr = bh_w.faces[str(ei)]
            L = float(fr["L"])
            if L < 3.2:
                continue
            _emit_quad(sc, fr, 0.0, L, yp_w, yp_w + 0.7, 0.06, "SpaSandstoneDE")
            bays_w = max(2, int(round(L / 3.0)))
            bw_w = L / float(bays_w)
            for bi in range(bays_w):
                uc = (bi + 0.5) * bw_w
                for fl in range(3):
                    yb = yp_w + 0.85 + fl * 3.15
                    yt = min(ye_w - 0.25, yb + 1.75)
                    _emit_quad(sc, fr, uc - 0.62, uc + 0.62, yb, yt, 0.04, "SpaGlassTealDE")
                    # timber louver slats beside windows
                    _emit_quad(sc, fr, uc - 1.05, uc - 0.68, yb - 0.1, yt + 0.1, 0.06, "ParkTimberDE")
                    _emit_quad(sc, fr, uc + 0.68, uc + 1.05, yb - 0.1, yt + 0.1, 0.06, "ParkTimberDE")
                _emit_quad(sc, fr, uc - 0.72, uc + 0.72, yp_w + 0.68, yp_w + 0.82, 0.085, "SpaWhiteTrimDE")
            _emit_quad(sc, fr, 0.0, L, ye_w - 0.22, ye_w + 0.22, 0.09, "SpaWhiteTrimDE")
        _add_box_local_rot(sc, 1677.0, ye_w + bh_w.roof_h * 0.72, -6722.0, 0.8, 1.4, 0.8, 0.0, "SpaSandstoneDE")
        _add_flat_roof_cap(sc, poly_w, ye_w, "SpaSilverRoofDE", inset=0.36, lift=0.06)
        _add_sloped_roof_pyramid(sc, 1678.0, ye_w + 0.30, -6726.0, 9.5, 8.0, 2.2, math.radians(15.0), "SpaCopperRoofDE")

    # --- Integrated Iconic Glass Rotunda Dome at main/entrance junction (1716.5, -6776.0) ---
    rx, rz = 1716.2, -6775.8
    r_base_y = y_eave - 1.2
    _add_cyl_world(sc, rx, rz, r_base_y - 1.8, r_base_y + 1.65, 5.65, "SpaWhiteTrimDE", segs=20, cap_top=False)
    _add_cyl_world(sc, rx, rz, r_base_y + 0.25, r_base_y + 1.50, 5.78, "SpaGlassBlueDE", segs=20, cap_top=False)
    for k in range(20):
        ang = 2.0 * math.pi * k / 20.0
        mx = rx + 5.88 * math.cos(ang)
        mz = rz + 5.88 * math.sin(ang)
        _add_box_local_rot(sc, mx, r_base_y + 0.85, mz, 0.13, 1.45, 0.13, -ang, "SpaWhiteTrimDE")
    _add_dome_world(sc, rx, rz, r_base_y + 1.60, 5.80, 3.85, "SpaGlassTealDE", segs=20, rings=4)
    for k in range(8):
        ang = 2.0 * math.pi * k / 8.0
        px_ = rx + 5.45 * math.cos(ang)
        pz_ = rz + 5.45 * math.sin(ang)
        _add_cyl_world(sc, px_, pz_, r_base_y + 1.65, r_base_y + 2.55, 0.09, "SpaCopperRoofDE", segs=6, cap_top=False)
    _add_cone_world(sc, rx, rz, r_base_y + 5.35, r_base_y + 6.75, 0.55, 0.06, "SpaCopperRoofDE", segs=10)

    # North wing entrance canopy near x 1690..1710, z -6716..-6708
    _add_box_world_m(sc, 1690.0, 1708.0, g_min + 3.65, g_min + 3.92, -6718.5, -6711.0, "SpaCopperRoofDE")
    for cxx in (1692.0, 1706.0):
        _add_cyl_world(sc, cxx, -6711.8, g_min - 0.3, g_min + 3.68, 0.15, "SpaWhiteTrimDE", segs=8, cap_top=False)

    # ==========================================================================
    # EXPANDED ORGANIC OUTDOOR THERMAL POOL TERRACE, SUN LAWN, KIOSK & FORECOURT
    # ==========================================================================
    # 1) Main outdoor thermal pool & timber sun deck (validated clear polygon, x 1738..1752.4, z -6775.6..-6761.3)
    deck_poly = [(1738.6, -6775.6), (1752.4, -6775.6), (1752.4, -6772.2), (1750.5, -6761.3), (1738.6, -6761.3)]
    tg_min = min(sc.ground_y(x, z) for x, z in deck_poly)
    tg_max = max(sc.ground_y(x, z) for x, z in deck_poly)
    deck_y = tg_max + 0.20
    # Timber plank surface (slightly raised above deck_y) with buried stone plinth beneath
    _wpoly(sc, [(x, deck_y + 0.05, z) for x, z in deck_poly], "SpaDeckWoodDE", (0.0, 1.0, 0.0), uv_scale=0.4)
    # Stone apron skirt around deck down to terrain
    _add_box_world_m(sc, 1738.8, 1752.0, tg_min - 0.9, deck_y - 0.02, -6775.3, -6761.8, "SpaSandstoneDE", uv_scale=0.4)
    # Organic chamfered thermal pool basin (x 1740.3..1749.6, z -6773.6..-6763.4)
    pool_poly = [(1740.6, -6773.8), (1749.2, -6773.8), (1750.0, -6771.5), (1748.6, -6763.4), (1740.4, -6763.4), (1739.8, -6770.2)]
    _add_box_world_m(sc, 1740.2, 1749.7, deck_y, deck_y + 0.18, -6773.6, -6763.5, "SpaPoolTileDE", uv_scale=0.4)
    # Pool water surface & white sandstone coping rim (Cycle 8 fix: water plane sits ABOVE tile slab top deck_y+0.18)
    w_y = deck_y + 0.195
    wq = [(1740.8, w_y, -6773.2), (1749.0, w_y, -6773.2), (1749.5, w_y, -6763.8), (1740.5, w_y, -6763.8)]
    _wquad(sc, wq, "SpaWaterDE", (0.0, 1.0, 0.0))
    # Cycle 10: shallow-end depth-gradient band (north entry edge lighter aqua) + 3 pale lane line strips
    _wquad(sc, [(1740.8, w_y + 0.012, -6773.2), (1749.0, w_y + 0.012, -6773.2),
                (1748.9, w_y + 0.012, -6771.6), (1740.8, w_y + 0.012, -6771.6)], "PoolShallowDE", (0.0, 1.0, 0.0))
    for lx_l in (1743.1, 1745.0, 1746.9):
        _add_box_world_m(sc, lx_l - 0.03, lx_l + 0.03, w_y + 0.015, w_y + 0.028, -6772.8, -6764.1, "PoolLaneLineDE")
    # Cycle 11: corner stainless re-entry handrails on main pool north-west & south-east corners + underwater bench silhouette band
    for rx_re, rz_re, sgn_e in ((1740.55, -6772.9, 1.0), (1749.25, -6764.3, -1.0)):
        _add_beam_world3d(sc, (rx_re, deck_y + 0.22, rz_re), (rx_re, w_y + 0.64, rz_re), 0.04, 0.04, "StainlessSteelDE")
        _add_beam_world3d(sc, (rx_re, w_y + 0.64, rz_re), (rx_re - sgn_e * 0.36, w_y + 0.68, rz_re + sgn_e * 0.30), 0.045, 0.045, "StainlessSteelDE")
        _add_beam_world3d(sc, (rx_re - sgn_e * 0.36, w_y + 0.68, rz_re + sgn_e * 0.30), (rx_re - sgn_e * 0.52, w_y + 0.22, rz_re + sgn_e * 0.42), 0.04, 0.04, "StainlessSteelDE")
    _wquad(sc, [(1741.2, w_y + 0.016, -6764.4), (1749.0, w_y + 0.016, -6764.4),
                (1749.0, w_y + 0.016, -6763.9), (1741.2, w_y + 0.016, -6763.9)], "PoolShallowDE", (0.0, 1.0, 0.0))
    # Cycle 12: 3 floating pool rings (red/yellow/blue) on main pool + 1 foam noodle floating + corner noodle rack on deck
    for fr_i, (fr_x, fr_z, fr_mat) in enumerate(((1744.6, -6768.9, "FlowerRedDE"), (1747.1, -6766.4, "FlowerYellowDE"), (1743.4, -6766.0, "PoolFloatBlueDE"))):
        na = 8
        for kf in range(na):
            a0 = 2.0 * math.pi * kf / na
            a1 = 2.0 * math.pi * (kf + 1) / na
            xm = fr_x + math.cos((a0 + a1) * 0.5) * 0.36
            zm = fr_z + math.sin((a0 + a1) * 0.5) * 0.36
            _add_box_local_rot(sc, xm, w_y + 0.045, zm, 0.30, 0.075, 0.10, -((a0 + a1) * 0.5), fr_mat)
    # pool noodle floating near shallow NW corner (long slim cylinder)
    _add_cyl_world(sc, 1742.2, -6771.6, w_y + 0.02, w_y + 0.085, 0.035, "FlowerYellowDE", segs=5, cap_top=True)
    _add_beam_world3d(sc, (1742.2, w_y + 0.05, -6771.6), (1743.5, w_y + 0.05, -6770.6), 0.055, 0.055, "FlowerYellowDE")
    # deck-side timber A-frame noodle rack at south-east deck corner (holds 3 coloured foam noodles)
    nr_x, nr_z = 1751.6, -6762.5
    gy_nr = deck_y + 0.06
    for nx_ in (-0.36, 0.36):
        _add_beam_world3d(sc, (nr_x + nx_, gy_nr, nr_z), (nr_x + nx_ * 0.55, gy_nr + 0.85, nr_z), 0.045, 0.045, "ParkTimberDE")
        _add_beam_world3d(sc, (nr_x + nx_, gy_nr, nr_z), (nr_x + nx_, gy_nr + 0.85, nr_z), 0.04, 0.04, "ParkTimberDE")
    for ny_r, nmat_r in ((0.36, "FlowerRedDE"), (0.54, "FlowerYellowDE"), (0.72, "PoolFloatBlueDE")):
        _add_beam_world3d(sc, (nr_x - 0.25, gy_nr + ny_r, nr_z), (nr_x + 0.25, gy_nr + ny_r, nr_z), 0.06, 0.06, nmat_r)
    # Cycle 13: 4 stainless pool-edge skimmer grates + red/white lifebuoy ring mounted on NW glass windbreak post
    for sk_x in (1742.4, 1745.0, 1747.6, 1750.0):
        _add_box_world_m(sc, sk_x - 0.24, sk_x + 0.24, w_y + 0.006, w_y + 0.020, -6773.55, -6773.32, "DepotSteelDoorDE")
        for skb_i in range(3):
            _add_box_world_m(sc, sk_x - 0.20, sk_x + 0.20, w_y + 0.020, w_y + 0.024, -6773.50 + skb_i * 0.055, -6773.48 + skb_i * 0.055, "DarkMetalFrameDE")
    lb_cx, lb_cy, lb_cz = 1739.0, deck_y + 1.18, -6775.48
    for k_lb in range(8):
        a0 = 2.0 * math.pi * k_lb / 8.0
        a1 = 2.0 * math.pi * (k_lb + 1) / 8.0
        p0 = (lb_cx + math.cos(a0) * 0.26, lb_cy + math.sin(a0) * 0.26, lb_cz)
        p1 = (lb_cx + math.cos(a1) * 0.26, lb_cy + math.sin(a1) * 0.26, lb_cz)
        _add_beam_world3d(sc, p0, p1, 0.055, 0.055, "FlowerRedDE" if k_lb % 2 == 0 else "SpaWhiteTrimDE")
    _add_box_local_rot(sc, lb_cx, lb_cy + 0.28, lb_cz + 0.02, 0.08, 0.08, 0.10, 0.0, "DepotSteelDoorDE")
    _add_box_world_m(sc, 1740.0, 1740.35, deck_y + 0.02, deck_y + 0.24, -6774.0, -6763.3, "SpaWhiteTrimDE")
    _add_box_world_m(sc, 1749.65, 1750.0, deck_y + 0.02, deck_y + 0.24, -6774.0, -6763.3, "SpaWhiteTrimDE")
    _add_box_world_m(sc, 1740.0, 1750.0, deck_y + 0.02, deck_y + 0.24, -6774.0, -6773.65, "SpaWhiteTrimDE")
    _add_box_world_m(sc, 1740.0, 1750.0, deck_y + 0.02, deck_y + 0.24, -6763.65, -6763.3, "SpaWhiteTrimDE")
    # Pool stainless ladder rails + handrail
    for lr_x in (1740.3, 1740.75):
        _add_cyl_world(sc, lr_x, -6770.5, deck_y - 0.35, deck_y + 1.05, 0.032, "StainlessSteelDE", segs=6, cap_top=True)
    _add_box_local_rot(sc, 1740.5, deck_y + 1.05, -6770.5, 0.48, 0.04, 0.04, 0.0, "StainlessSteelDE")
    # Deck sun loungers + parasols (6 loungers, 4 parasols)
    for li, (lx, lz) in enumerate(((1739.6, -6772.2), (1739.6, -6769.6), (1739.6, -6767.0), (1750.4, -6772.2), (1750.4, -6768.5), (1750.4, -6765.2))):
        lyaw = math.pi * 0.5 if li < 3 else -math.pi * 0.5
        _add_lounger(sc, lx, lz, lyaw, deck_y + 0.05, mat="SpaWhiteTrimDE" if li % 2 == 0 else "SpaSandstoneDE")
    for pi_, (px_, pz_) in enumerate(((1739.0, -6774.3), (1751.2, -6774.3), (1739.3, -6764.2), (1751.0, -6762.5))):
        _add_parasol(sc, px_, pz_, deck_y + 0.05, radius=1.55, height=2.55, canopy_mat="SpaParasolDE" if pi_ % 2 == 0 else "SpaTerracottaDE")
    # Glass wind screens along south/north edges of main deck
    _add_box_world_m(sc, 1739.0, 1751.8, deck_y + 0.05, deck_y + 1.65, -6775.75, -6775.62, "SpaGlassTealDE")
    _add_box_world_m(sc, 1738.7, 1750.7, deck_y + 0.05, deck_y + 1.65, -6761.12, -6760.98, "SpaGlassTealDE")
    for sx_ in (1739.0, 1745.4, 1751.8):
        _add_cyl_world(sc, sx_, -6775.68, deck_y, deck_y + 1.72, 0.04, "GalvSteelDE", segs=6)

    # 2) Second organic thermal brine pool & sun deck on south terrace (clear box [1731,1756.5] x [-6813,-6806.5])
    sp_x0, sp_x1, sp_z0, sp_z1 = 1731.0, 1756.2, -6813.0, -6806.6
    sp_gs = [sc.ground_y(x, z) for x in (sp_x0, sp_x1) for z in (sp_z0, sp_z1)]
    sp_top = max(sp_gs) + 0.18
    _add_box_world_m(sc, sp_x0, sp_x1, min(sp_gs) - 0.9, sp_top, sp_z0, sp_z1, "SpaDeckWoodDE", uv_scale=0.4)
    # South basin water + white coping (Cycle 8 fix: water plane sits ABOVE tile slab top sp_top+0.14)
    _add_box_world_m(sc, 1735.0, 1751.0, sp_top, sp_top + 0.14, -6811.8, -6808.0, "SpaPoolTileDE", uv_scale=0.4)
    _wquad(sc, [(1735.3, sp_top + 0.158, -6811.5), (1750.7, sp_top + 0.158, -6811.5),
                (1750.7, sp_top + 0.158, -6808.3), (1735.3, sp_top + 0.158, -6808.3)], "SpaWaterDE", (0.0, 1.0, 0.0))
    # Cycle 8: submerged-look mosaic tile grid lines (pale aqua, drawn on the water surface plane so they stay readable)
    for gx_t in (1737.6, 1740.2, 1742.8, 1745.4, 1748.0):
        _add_box_world_m(sc, gx_t - 0.04, gx_t + 0.04, sp_top + 0.158, sp_top + 0.166, -6811.50, -6808.30, "PoolLaneLineDE")
    for gz_t in (-6810.65, -6809.90, -6809.15, -6808.75):
        _add_box_world_m(sc, 1735.30, 1750.70, sp_top + 0.158, sp_top + 0.166, gz_t - 0.035, gz_t + 0.035, "PoolLaneLineDE")
    # Shallow tiled perimeter gutter lip inside the basin rim
    _add_box_world_m(sc, 1735.30, 1750.70, sp_top + 0.156, sp_top + 0.168, -6811.52, -6811.42, "SpaPoolTileDE")
    _add_box_world_m(sc, 1735.30, 1750.70, sp_top + 0.156, sp_top + 0.168, -6808.38, -6808.28, "SpaPoolTileDE")
    # Cycle 10: shallow-end depth gradient band along both step benches (lighter aqua strip)
    _wquad(sc, [(1737.0, sp_top + 0.161, -6811.42), (1749.2, sp_top + 0.161, -6811.42),
                (1749.2, sp_top + 0.161, -6810.72), (1737.0, sp_top + 0.161, -6810.72)], "PoolShallowDE", (0.0, 1.0, 0.0))
    _wquad(sc, [(1741.5, sp_top + 0.161, -6808.98), (1748.0, sp_top + 0.161, -6808.98),
                (1748.0, sp_top + 0.161, -6808.38), (1741.5, sp_top + 0.161, -6808.38)], "PoolShallowDE", (0.0, 1.0, 0.0))
    _add_box_world_m(sc, 1734.75, 1751.25, sp_top + 0.02, sp_top + 0.22, -6812.05, -6811.78, "SpaWhiteTrimDE")
    _add_box_world_m(sc, 1734.75, 1751.25, sp_top + 0.02, sp_top + 0.22, -6808.02, -6807.75, "SpaWhiteTrimDE")
    _add_box_world_m(sc, 1734.75, 1735.02, sp_top + 0.02, sp_top + 0.22, -6811.8, -6808.0, "SpaWhiteTrimDE")
    _add_box_world_m(sc, 1750.98, 1751.25, sp_top + 0.02, sp_top + 0.22, -6811.8, -6808.0, "SpaWhiteTrimDE")
    # Cycle 8: poolside stainless rinse-shower post on the south-east deck corner (clear of windbreak & loungers)
    sh_x, sh_z = 1752.75, -6807.65
    _add_cyl_world(sc, sh_x, sh_z, sp_top - 0.08, sp_top + 0.06, 0.14, "DepotConcreteDE", segs=8, cap_top=True)
    _add_cyl_world(sc, sh_x, sh_z, sp_top, sp_top + 2.28, 0.048, "StainlessSteelDE", segs=8, cap_top=True)
    _add_beam_world3d(sc, (sh_x, sp_top + 2.26, sh_z), (sh_x - 0.42, sp_top + 2.30, sh_z + 0.18), 0.055, 0.055, "StainlessSteelDE")
    _add_cone_world(sc, sh_x - 0.42, sh_z + 0.18, sp_top + 2.16, sp_top + 2.29, 0.155, 0.045, "StainlessSteelDE", segs=8, cap_top=True)
    _add_box_local_rot(sc, sh_x, sp_top + 1.18, sh_z + 0.085, 0.16, 0.22, 0.12, 0.0, "StainlessSteelDE")
    _add_cyl_world(sc, sh_x - 0.14, sh_z + 0.02, sp_top + 1.12, sp_top + 1.16, 0.045, "PoolFloatRedDE", segs=6, cap_top=True)
    _add_cyl_world(sc, sh_x + 0.14, sh_z + 0.02, sp_top + 1.12, sp_top + 1.16, 0.045, "PoolFloatBlueDE", segs=6, cap_top=True)
    # Loungers + parasols + glass windbreak screens on south brine pool deck (Cycle 5 expansion)
    for lx_, lz_ in ((1732.8, -6811.15), (1732.8, -6809.75), (1733.1, -6808.55),
                     (1753.8, -6811.15), (1753.8, -6809.75), (1753.5, -6808.55)):
        _add_lounger(sc, lx_, lz_, 0.0, sp_top, mat="SpaWhiteTrimDE")
    for px_, pz_, cm in ((1732.2, -6813.05, "SpaParasolDE"), (1754.4, -6813.05, "SpaTerracottaDE"),
                         (1732.4, -6806.75, "SpaTerracottaDE"), (1754.6, -6806.75, "SpaParasolDE")):
        _add_parasol(sc, px_, pz_, sp_top, radius=1.42, height=2.42, canopy_mat=cm)
    # Cycle 6 south brine deck windbreak framing: sea-green glass panels, stainless posts, west/east returns, towel caddies & side tables
    _add_box_world_m(sc, 1732.6, 1741.2, sp_top + 0.02, sp_top + 1.62, -6806.45, -6806.32, "SpaGlassSeaGreenDE")
    _add_box_world_m(sc, 1745.2, 1754.2, sp_top + 0.02, sp_top + 1.62, -6806.45, -6806.32, "SpaGlassSeaGreenDE")
    _add_box_world_m(sc, 1732.6, 1745.5, sp_top + 0.02, sp_top + 1.62, -6813.18, -6813.05, "SpaGlassSeaGreenDE")
    _add_box_world_m(sc, 1748.5, 1756.0, sp_top + 0.02, sp_top + 1.62, -6813.18, -6813.05, "SpaGlassSeaGreenDE")
    # East & west return windbreak wings with copper top rail & stainless posts framing the brine pool sun deck
    _add_box_world_m(sc, 1755.92, 1756.05, sp_top + 0.02, sp_top + 1.62, -6812.9, -6806.6, "SpaGlassSeaGreenDE")
    _add_box_world_m(sc, 1731.38, 1731.51, sp_top + 0.02, sp_top + 1.62, -6812.9, -6808.2, "SpaGlassSeaGreenDE")
    # Slim copper top cap rails & stainless posts with dome caps
    _add_box_world_m(sc, 1732.5, 1754.3, sp_top + 1.62, sp_top + 1.70, -6806.46, -6806.33, "SpaSilverRoofDE")
    _add_box_world_m(sc, 1732.5, 1745.6, sp_top + 1.62, sp_top + 1.70, -6813.18, -6813.06, "SpaSilverRoofDE")
    _add_box_world_m(sc, 1748.4, 1756.0, sp_top + 1.62, sp_top + 1.70, -6813.18, -6813.06, "SpaSilverRoofDE")
    _add_box_world_m(sc, 1755.92, 1756.05, sp_top + 1.62, sp_top + 1.70, -6812.9, -6806.6, "SpaSilverRoofDE")
    for sx_ in (1732.6, 1736.9, 1741.2, 1745.2, 1749.7, 1754.2):
        _add_cyl_world(sc, sx_, -6806.39, sp_top, sp_top + 1.72, 0.042, "StainlessSteelDE", segs=6)
    for sx_ in (1732.6, 1739.0, 1745.5, 1748.5, 1752.2, 1756.0):
        _add_cyl_world(sc, sx_, -6813.12, sp_top, sp_top + 1.72, 0.042, "StainlessSteelDE", segs=6)
    for sz_r in (-6812.85, -6809.75, -6806.65):
        _add_cyl_world(sc, 1755.98, sz_r, sp_top, sp_top + 1.72, 0.042, "StainlessSteelDE", segs=6)
    for sz_r in (-6812.85, -6810.55, -6808.25):
        _add_cyl_world(sc, 1731.44, sz_r, sp_top, sp_top + 1.72, 0.042, "StainlessSteelDE", segs=6)
    # Towel caddies / compact side tables + folded teal/white towels between the 6 south-deck loungers
    for tx_c, tz_c in ((1731.6, -6810.45), (1735.8, -6809.95), (1751.6, -6812.25), (1754.8, -6809.95)):
        _add_cyl_world(sc, tx_c, tz_c, sp_top, sp_top + 0.50, 0.038, "StainlessSteelDE", segs=6, cap_top=True)
        _add_cyl_world(sc, tx_c, tz_c, sp_top + 0.48, sp_top + 0.54, 0.24, "SpaWhiteTrimDE", segs=8, cap_top=True)
        # Folded towel stack (white + sea-green daybed cushion)
        _add_box_local_rot(sc, tx_c, sp_top + 0.61, tz_c, 0.34, 0.09, 0.26, 0.15, "SpaWhiteTrimDE")
        _add_box_local_rot(sc, tx_c, sp_top + 0.70, tz_c, 0.30, 0.07, 0.23, -0.10, "DaybedCushionDE")
    # Extra double cushioned day-bed accents on east clear pocket of south deck
    _add_lounger(sc, 1755.2, -6809.6, 0.0, sp_top, mat="SpaWhiteTrimDE")
    _add_box_local_rot(sc, 1755.2, sp_top + 0.34, -6809.6, 0.54, 0.07, 0.92, 0.0, "DaybedCushionDE")
    # Cycle 7: curved stainless pool ladder (west basin wall) + submerged shallow tile step/bench along south inner wall
    for lr_z in (-6810.55, -6809.75):
        # curved top grab loops arching out of deck into water
        _add_cyl_world(sc, 1735.12, lr_z, sp_top + 0.11, sp_top + 0.98, 0.032, "StainlessSteelDE", segs=6, cap_top=True)
        _add_beam_world3d(sc, (1735.12, sp_top + 0.98, lr_z), (1735.42, sp_top + 1.06, lr_z), 0.05, 0.05, "StainlessSteelDE")
        _add_beam_world3d(sc, (1735.42, sp_top + 1.06, lr_z), (1735.72, sp_top + 0.98, lr_z), 0.05, 0.05, "StainlessSteelDE")
        _add_beam_world3d(sc, (1735.72, sp_top + 0.98, lr_z), (1736.00, sp_top + 0.42, lr_z), 0.05, 0.05, "StainlessSteelDE")
        _add_beam_world3d(sc, (1736.00, sp_top + 0.42, lr_z), (1736.00, sp_top - 0.05, lr_z), 0.05, 0.05, "StainlessSteelDE")
    # 3 stainless rungs inside the brine water between the two ladder rails
    for rng_i, rng_y in enumerate((sp_top + 0.10, sp_top - 0.16, sp_top - 0.42)):
        _add_beam_world3d(sc, (1736.00, rng_y, -6810.55), (1736.00, rng_y, -6809.75), 0.045, 0.045, "StainlessSteelDE")
    # Cycle 10: stainless ladder wall escutcheon brackets on basin rim (both rails)
    for lr_z in (-6810.55, -6809.75):
        _add_box_local_rot(sc, 1735.12, sp_top + 0.215, lr_z, 0.22, 0.03, 0.14, 0.0, "StainlessSteelDE")
        _add_box_local_rot(sc, 1735.05, sp_top + 0.42, lr_z, 0.04, 0.34, 0.12, 0.0, "StainlessSteelDE")
    # Cycle 14: east-side stainless handrail along the south brine step bench (bars at x=1746.5, 1749.4)
    for hr_x in (1746.5, 1749.4):
        _add_cyl_world(sc, hr_x, -6811.42, sp_top - 0.15, sp_top + 0.92, 0.032, "StainlessSteelDE", segs=6, cap_top=True)
        _add_beam_world3d(sc, (hr_x, sp_top + 0.92, -6811.42), (hr_x, sp_top + 0.90, -6808.38), 0.045, 0.045, "StainlessSteelDE")
        _add_cyl_world(sc, hr_x, -6808.38, sp_top - 0.15, sp_top + 0.90, 0.032, "StainlessSteelDE", segs=6, cap_top=True)
    # Shallow submerged stainless / pale-tile entry step bench along the south brine pool inner wall
    _add_box_world_m(sc, 1737.0, 1749.2, sp_top + 0.02, sp_top + 0.085, -6811.42, -6810.72, "SpaPoolTileDE", uv_scale=0.5)
    _add_box_world_m(sc, 1741.5, 1748.0, sp_top + 0.02, sp_top + 0.16, -6808.98, -6808.38, "SpaPoolTileDE", uv_scale=0.5)
    # Bluish anti-slip tile edge trim on step lip
    _add_box_world_m(sc, 1737.0, 1749.2, sp_top + 0.075, sp_top + 0.105, -6810.86, -6810.72, "SpaGlassBlueDE")
    _add_box_world_m(sc, 1741.5, 1748.0, sp_top + 0.15, sp_top + 0.18, -6808.52, -6808.38, "SpaGlassBlueDE")
    # South-deck directional label sign plate on west return windbreak (dark navy / white)
    try:
        brine_sign_key = sc.mat_bank.make_shop_sign_tex("SOLEBAD 32 C", bg_rgb=(16, 46, 82), fg_rgb=(248, 252, 255))
    except Exception:
        brine_sign_key = None
    if brine_sign_key:
        _add_radial_quad(sc, 1731.44, sp_top + 1.20, -6809.6, 0.0, 1.0, -1.0, 0.0, 0.78, 0.20, brine_sign_key)

    # 3) North-East Sunbathing Lawn, Poolside Kiosk & Flower Beds (clear box [1761.5,1778] x [-6745.5,-6727.5])
    n_lawn = _add_terrain_lawn_patch(sc, 1761.5, 1778.0, -6745.5, -6727.5, mat="grass", cell=2.6, lift=0.07)
    # Poolside pavilion / kiosk on clear NE pocket [1762.2,1769.8] x [-6745.2,-6739.2]
    kx0, kx1, kz0, kz1 = 1762.6, 1769.6, -6745.0, -6739.6
    k_gs = [sc.ground_y(x, z) for x in (kx0, kx1) for z in (kz0, kz1)]
    k_min, k_max = min(k_gs), max(k_gs)
    _add_box_world_m(sc, kx0, kx1, k_min - 0.8, k_max + 0.16, kz0, kz1, "ParkStoneDE", uv_scale=0.4)
    _add_box_world_m(sc, kx0 + 0.4, kx1 - 0.4, k_max + 0.16, k_max + 2.35, kz0 + 0.4, kz1 - 0.4, "SpaGlassBlueDE", uv_scale=0.4)
    for cx_k in (kx0 + 0.35, kx1 - 0.35):
        for cz_k in (kz0 + 0.35, kz1 - 0.35):
            _add_box_world_m(sc, cx_k - 0.10, cx_k + 0.10, k_max + 0.16, k_max + 2.85, cz_k - 0.10, cz_k + 0.10, "ParkTimberDE")
    # kiosk overhanging flat canopy roof
    _add_box_world_m(sc, kx0 - 0.6, kx1 + 0.6, k_max + 2.82, k_max + 3.08, kz0 - 0.4, kz1 + 0.6, "ParkTimberDE", uv_scale=0.4)
    _add_box_world_m(sc, kx0 + 0.6, kx1 - 0.6, k_max + 0.16, k_max + 1.05, kz0 + 0.28, kz0 + 0.48, "SpaDeckWoodDE", uv_scale=0.4)
    # Kiosk parasols & loungers on NE lawn
    for px_, pz_, cm in ((1770.5, -6740.5, "SpaParasolDE"), (1773.5, -6734.0, "SpaTerracottaDE"), (1766.5, -6732.0, "SpaParasolDE")):
        gy_l = sc.ground_y(px_, pz_)
        _add_parasol(sc, px_, pz_, gy_l, radius=1.55, height=2.45, canopy_mat=cm)
    for lx_, lz_, lyaw in ((1770.5, -6742.2, 0.2), (1772.0, -6742.4, 0.2), (1774.5, -6736.5, -0.3), (1766.0, -6734.5, 0.4), (1768.5, -6734.8, 0.3)):
        _add_lounger(sc, lx_, lz_, lyaw, sc.ground_y(lx_, lz_) + 0.06, mat="SpaWhiteTrimDE")
    _add_safe_bench(sc, 1764.5, -6731.0, 180.0, pad=0.6)
    _add_safe_bench(sc, 1775.0, -6743.0, -140.0, pad=0.6)
    _add_flower_bed(sc, 1760.5, -6729.0, sx=1.4, sz=0.8, mat="FlowerRedDE")
    _add_flower_bed(sc, 1776.5, -6729.5, sx=1.4, sz=0.8, mat="FlowerYellowDE")

    # 4) Expanded forecourt plaza drop-off paving & furniture on clear pockets
    _add_terrain_slab(sc, 1730.5, 1736.5, -6781.5, -6766.5, "granite_de", mat_side="SpaSandstoneDE", top_off=0.16, skirt=0.6, grid_n=2)
    _add_terrain_slab(sc, 1732.5, 1737.0, -6810.0, -6802.0, "concrete_block_de", mat_side="SpaSandstoneDE", top_off=0.16, skirt=0.6, grid_n=2)
    _add_terrain_slab(sc, 1732.0, 1738.5, -6798.0, -6792.0, "granite_de", top_off=0.15, skirt=0.6, grid_n=1)
    for bx, bz, byaw in ((1736.8, -6810.2, 90.0), (1735.6, -6780.5, 90.0), (1735.6, -6768.5, 90.0), (1743.0, -6786.0, 180.0)):
        _add_safe_bench(sc, bx, bz, byaw, pad=0.65)
    for px, pz, sy in ((1735.8, -6802.2, 2033), (1735.8, -6771.2, 2034), (1745.0, -6788.0, 2035), (1760.0, -6747.0, 2036)):
        _add_safe_planter(sc, px, pz, 0.0, seed=sy, pad=0.85)
    for bx, bz in ((1732.4, -6804.0), (1732.4, -6763.0), (1734.8, -6784.2), (1734.8, -6764.2)):
        _add_safe_bollard(sc, bx, bz, 0.0, pad=0.35)
    # Spa info/entrance sign totem
    sp_s = _safe_spot(sc, 1736.5, -6801.0, pad=0.7)
    if sp_s is not None:
        sy_ = sc.ground_y(sp_s[0], sp_s[1])
        _add_cyl_world(sc, sp_s[0], sp_s[1], sy_ - 0.4, sy_ + 2.9, 0.09, "CatenaryMastDE", segs=8)
        _add_box_local_rot(sc, sp_s[0], sy_ + 2.55, sp_s[1], 0.72, 0.72, 0.10, 0.0, "SpaGlassBlueDE")

    # --- CYCLE 5: BOLD KURHESSEN-THERME ENTRANCE PYLON / MONUMENT SIGN ON EAST FORECOURT ---
    # Located at verified clear forecourt spot (1735.8, -6802.2), visible from east Allee & south road
    px_p, pz_p = 1735.8, -6802.2
    py_g = min(sc.ground_y(px_p + dx, pz_p + dz) for dx in (-0.8, 0.0, 0.8) for dz in (-0.6, 0.0, 0.6))
    try:
        pylon_text_key = sc.mat_bank.make_shop_sign_tex("KURHESSEN-THERME", bg_rgb=(16, 42, 78), fg_rgb=(248, 252, 255))
    except Exception:
        pylon_text_key = None
    # Stone/copper plinth base & twin slim dark basalt/copper uprights (E-W oriented sign 3.0m wide)
    _add_box_world_m(sc, px_p - 0.90, px_p + 0.90, py_g - 0.45, py_g + 0.42, pz_p - 0.34, pz_p + 0.34, "SpaSandstoneDE", uv_scale=0.4)
    _add_box_world_m(sc, px_p - 0.82, px_p + 0.82, py_g + 0.42, py_g + 0.50, pz_p - 0.26, pz_p + 0.26, "ParkTimberDE" if False else "SpaCopperRoofDE")
    for post_x in (px_p - 1.18, px_p + 1.18):
        _add_box_world_m(sc, post_x - 0.10, post_x + 0.10, py_g - 0.45, py_g + 3.22, pz_p - 0.10, pz_p + 0.10, "CatenaryMastDE")
        _add_box_world_m(sc, post_x - 0.13, post_x + 0.13, py_g + 2.94, py_g + 3.28, pz_p - 0.13, pz_p + 0.13, "SpaCopperRoofDE")
    # Monument header sign board facing SOUTH (+z) and EAST (+x) corner readability
    _add_box_world_m(sc, px_p - 0.96, px_p + 0.96, py_g + 2.08, py_g + 3.02, pz_p - 0.11, pz_p + 0.11, "SpaSandstoneDE")
    _add_box_world_m(sc, px_p - 1.02, px_p + 1.02, py_g + 3.00, py_g + 3.10, pz_p - 0.16, pz_p + 0.16, "SpaCopperRoofDE")
    if pylon_text_key:
        # South face (facing +z toward service road & arriving cars)
        z_s = pz_p + 0.125
        pts_s = [sc.to_local(px_p - 0.88, py_g + 2.14, z_s), sc.to_local(px_p + 0.88, py_g + 2.14, z_s),
                 sc.to_local(px_p + 0.88, py_g + 2.96, z_s), sc.to_local(px_p - 0.88, py_g + 2.96, z_s)]
        # Check normal: +x cross +y in world (x east, y up, z south): local y = -z_world!
        # Ensure outward normal points south (+z_world => local -y)
        e1 = (pts_s[1][0]-pts_s[0][0], pts_s[1][1]-pts_s[0][1], pts_s[1][2]-pts_s[0][2])
        e2 = (pts_s[2][0]-pts_s[0][0], pts_s[2][1]-pts_s[0][1], pts_s[2][2]-pts_s[0][2])
        fn = (e1[1]*e2[2]-e1[2]*e2[1], e1[2]*e2[0]-e1[0]*e2[2], e1[0]*e2[1]-e1[1]*e2[0])
        if fn[1] > 0.0:  # local +y is world -z (north), so south requires fn[1] < 0
            pts_s = [pts_s[0], pts_s[3], pts_s[2], pts_s[1]]
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts_s], pylon_text_key,
                         uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
        # North face (facing -z toward main thermal deck / indoor foyer, visible from NE pool)
        z_n = pz_p - 0.125
        pts_n = [sc.to_local(px_p + 0.88, py_g + 2.14, z_n), sc.to_local(px_p - 0.88, py_g + 2.14, z_n),
                 sc.to_local(px_p - 0.88, py_g + 2.96, z_n), sc.to_local(px_p + 0.88, py_g + 2.96, z_n)]
        e1 = (pts_n[1][0]-pts_n[0][0], pts_n[1][1]-pts_n[0][1], pts_n[1][2]-pts_n[0][2])
        e2 = (pts_n[2][0]-pts_n[0][0], pts_n[2][1]-pts_n[0][1], pts_n[2][2]-pts_n[0][2])
        fn = (e1[1]*e2[2]-e1[2]*e2[1], e1[2]*e2[0]-e1[0]*e2[2], e1[0]*e2[1]-e1[1]*e2[0])
        if fn[1] < 0.0:
            pts_n = [pts_n[0], pts_n[3], pts_n[2], pts_n[1]]
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts_n], pylon_text_key,
                         uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
    # Perforated warm copper lower infill bays between the uprights
    _add_box_world_m(sc, px_p - 1.14, px_p + 1.14, py_g + 0.84, py_g + 1.92, pz_p - 0.035, pz_p + 0.035, "SpaCopperRoofDE")
    for bx_slot in (-0.62, 0.0, 0.62):
        _add_box_world_m(sc, px_p + bx_slot - 0.22, px_p + bx_slot + 0.22, py_g + 1.12, py_g + 1.64, pz_p - 0.06, pz_p + 0.06, "SpaGlassBlueDE")
    # Cycle 7: subtle softwash signage accent glow under the copper cornice + twin downlight domes on the pylon
    _add_box_world_m(sc, px_p - 0.88, px_p + 0.88, py_g + 2.99, py_g + 3.035, pz_p + 0.11, pz_p + 0.145, "WarmLampDE")
    _add_box_world_m(sc, px_p - 0.88, px_p + 0.88, py_g + 2.99, py_g + 3.035, pz_p - 0.145, pz_p - 0.11, "WarmLampDE")
    for lx_p in (-0.72, 0.72):
        _add_box_world_m(sc, px_p + lx_p - 0.12, px_p + lx_p + 0.12, py_g + 0.44, py_g + 0.485, pz_p + 0.22, pz_p + 0.42, "WarmLampDE")
    # --- CYCLE 5: FORE COU RT BIKE RACK ROW + PLANTERS + ARRIVAL CANOPY VESTIBULE ---
    # 4 galvanized bike hoops on clear west forecourt pocket (1731.8, -6807.2..-6803.75 verified clear)
    _add_bike_rack_row(sc, 1731.8, -6807.2, n=4, dx=0.0, dz=1.15, yaw_rad=0.0)
    # Extra forecourt planters & benches on verified clear pockets
    for px_, pz_, sy_ in ((1735.5, -6804.5, 2037), (1735.2, -6771.8, 2038), (1737.0, -6764.5, 2039)):
        _add_safe_planter(sc, px_, pz_, 0.0, seed=sy_, pad=0.75)
    for bx_, bz_, byaw_ in ((1735.2, -6806.6, 90.0), (1735.0, -6770.0, 90.0)):
        _add_safe_bench(sc, bx_, bz_, byaw_, pad=0.55)
    # Arrival canopy at east entrance vestibule (posts at 1737.5/1739.5 x -6784.8/-6771.8 verified clear across pad 0.55)
    ac_y = 233.45
    ac_x0, ac_x1, ac_z0, ac_z1 = 1736.4, 1740.6, -6785.8, -6770.8
    # Translucent teal glass canopy roof + copper perimeter fascia
    _add_box_world_m(sc, ac_x0 + 0.25, ac_x1 - 0.25, ac_y + 0.06, ac_y + 0.12, ac_z0 + 0.30, ac_z1 - 0.30, "SpaGlassTealDE")
    _add_box_world_m(sc, ac_x0, ac_x1, ac_y, ac_y + 0.18, ac_z0, ac_z0 + 0.18, "SpaCopperRoofDE")
    _add_box_world_m(sc, ac_x0, ac_x1, ac_y, ac_y + 0.18, ac_z1 - 0.18, ac_z1, "SpaCopperRoofDE")
    _add_box_world_m(sc, ac_x1 - 0.18, ac_x1, ac_y, ac_y + 0.18, ac_z0, ac_z1, "SpaCopperRoofDE")
    _add_box_world_m(sc, ac_x0, ac_x1, ac_y + 0.18, ac_y + 0.24, -6778.6, -6777.9, "SpaCopperRoofDE")
    # Cycle 7: warm recessed soffit light strip on arrival canopy south fascia
    _add_box_world_m(sc, ac_x0 + 0.10, ac_x1 - 0.10, ac_y - 0.035, ac_y + 0.01, ac_z1 - 0.11, ac_z1 - 0.075, "WarmLampDE")
    # 4 slender stainless columns with copper collar + glass side wind shield panel on west flank
    for cpx_, cpz_ in ((1739.4, ac_z0 + 0.35), (1739.4, ac_z1 - 0.35), (1737.2, ac_z0 + 0.35), (1737.2, ac_z1 - 0.35)):
        _add_cyl_world(sc, cpx_, cpz_, py_g - 0.65, ac_y - 0.01, 0.075, "StainlessSteelDE", segs=8, cap_top=False)
    _add_box_world_m(sc, 1737.6, 1737.82, ac_y - 1.28, ac_y - 0.02, -6784.8, -6773.6, "SpaGlassTealDE")
    # Short hanging directional sign on canopy south fascia
    try:
        can_sign_key = sc.mat_bank.make_shop_sign_tex("EINGANG  /  THERME", bg_rgb=(18, 46, 82), fg_rgb=(248, 252, 255))
    except Exception:
        can_sign_key = None
    if can_sign_key:
        z_cs = ac_z1 + 0.015
        pts_c = [sc.to_local(1736.9, ac_y - 0.34, z_cs), sc.to_local(1739.8, ac_y - 0.34, z_cs),
                 sc.to_local(1739.8, ac_y + 0.04, z_cs), sc.to_local(1736.9, ac_y + 0.04, z_cs)]
        e1 = (pts_c[1][0]-pts_c[0][0], pts_c[1][1]-pts_c[0][1], pts_c[1][2]-pts_c[0][2])
        e2 = (pts_c[2][0]-pts_c[0][0], pts_c[2][1]-pts_c[0][1], pts_c[2][2]-pts_c[0][2])
        fn = (e1[1]*e2[2]-e1[2]*e2[1], e1[2]*e2[0]-e1[0]*e2[2], e1[0]*e2[1]-e1[1]*e2[0])
        if fn[1] > 0.0:
            pts_c = [pts_c[0], pts_c[3], pts_c[2], pts_c[1]]
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts_c], can_sign_key,
                         uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
    # Forecourt trees (validated safe)
    fore_trees = [
        (1712.0, -6808.0, "linden", 1.05, 20.0), (1700.0, -6824.0, "oak", 1.12, 110.0),
        (1727.0, -6817.0, "linden", 0.98, 200.0), (1740.0, -6831.0, "birch", 1.02, 290.0),
        (1758.0, -6784.0, "linden", 1.08, 40.0), (1748.0, -6756.0, "oak", 1.10, 160.0),
        (1733.0, -6758.5, "birch", 0.96, 250.0), (1708.0, -6783.0, "linden", 1.04, 330.0),
        (1762.0, -6803.0, "linden", 1.00, 75.0), (1732.0, -6834.0, "linden", 1.02, 140.0),
        (1778.0, -6755.0, "linden", 1.05, 60.0),
    ]
    placed: list[tuple[float, float]] = []
    for tx, tz, spc, tsc, tyaw in fore_trees:
        _add_safe_tree(sc, tx, tz, spc, tsc, tyaw, placed, min_sep=7.5, pad=1.1)
    _add_compact_hedge(sc, [(1734.5, -6810.0), (1734.5, -6805.5)], height=0.95, width=0.72, seed=2121)
    _add_compact_hedge(sc, [(1734.5, -6762.5), (1734.5, -6758.0)], height=0.95, width=0.72, seed=2122)
    _add_compact_hedge(sc, [(1762.0, -6746.2), (1769.5, -6746.2)], height=0.90, width=0.68, seed=2123)

    # --- SEASONAL POOL FLOATS / LANE-ROPE BUOYS, DAY-BEDS & BOARDWALK LINKS ---
    # Pool lane-rope floats & lane divider lines inside main thermal pool
    for fy in (-6771.6, -6769.4, -6767.2, -6765.2):
        for fx_i in range(5):
            fx = 1741.8 + fx_i * 1.55
            _add_cyl_world(sc, fx, fy, w_y - 0.02, w_y + 0.09, 0.11, "PoolFloatRedDE" if fy in (-6771.6, -6767.2) else "PoolFloatBlueDE", segs=6, cap_top=True)
    # South brine pool lane buoys
    for fy in (-6810.9, -6809.0):
        for fx_i in range(5):
            fx = 1737.0 + fx_i * 2.8
            _add_cyl_world(sc, fx, fy, sp_top + 0.09, sp_top + 0.20, 0.12, "PoolFloatBlueDE" if fy < -6810.0 else "PoolFloatRedDE", segs=6, cap_top=True)
    # Warm timber boardwalk & deck links connecting south pool terrace -> day-bed plaza -> main thermal deck
    # Link 1: north bridge from day-bed deck to main thermal pool deck (clear x[1732.5..1736.0], z[-6779.8..-6773.0])
    l1_gs = [sc.ground_y(x, z) for x in (1732.6, 1735.9) for z in (-6779.8, -6773.2)]
    l1_top = max(l1_gs) + 0.24
    _add_box_world_m(sc, 1732.4, 1736.1, min(l1_gs) - 0.55, l1_top, -6779.8, -6773.2, "BoardwalkWoodDE", uv_scale=0.4)
    for rx_ in (1732.55, 1735.95):
        _add_box_world_m(sc, rx_ - 0.07, rx_ + 0.07, l1_top, l1_top + 0.86, -6779.8, -6773.2, "ParkTimberDE")
    # Link 2: raised timber day-bed sun plaza (clear x[1731.2..1737.8], z[-6785.8..-6780.0])
    db_gs = [sc.ground_y(x, z) for x in (1731.2, 1737.8) for z in (-6785.8, -6780.0)]
    db_top = max(db_gs) + 0.22
    _add_box_world_m(sc, 1731.0, 1738.0, min(db_gs) - 0.65, db_top, -6786.0, -6779.7, "BoardwalkWoodDE", uv_scale=0.4)
    # 3 spa day-beds (double cushioned loungers with teal cushions, headrests & side tables)
    for idx_db, (bx_, bz_, byaw_) in enumerate(((1732.8, -6784.4, math.pi * 0.5), (1732.8, -6781.6, math.pi * 0.5), (1736.1, -6782.8, -math.pi * 0.5))):
        _add_lounger(sc, bx_, bz_, byaw_, db_top + 0.02, mat="SpaWhiteTrimDE")
        _add_lounger(sc, bx_ + (0.62 if byaw_ > 0 else -0.62), bz_, byaw_, db_top + 0.02, mat="SpaWhiteTrimDE")
        # teal cushions
        _add_box_local_rot(sc, bx_, db_top + 0.33, bz_, 0.56, 0.08, 0.95, byaw_, "DaybedCushionDE")
        _add_box_local_rot(sc, bx_, db_top + 0.60, bz_ - math.cos(byaw_) * 0.42, 0.56, 0.36, 0.10, byaw_, "DaybedCushionDE")
        # small side table + umbrella
        tx_t = bx_ + math.sin(byaw_) * 0.78
        tz_t = bz_ + math.cos(byaw_) * 0.78
        _add_cyl_world(sc, tx_t, tz_t, db_top, db_top + 0.54, 0.04, "StainlessSteelDE", segs=6)
        _add_cyl_world(sc, tx_t, tz_t, db_top + 0.52, db_top + 0.58, 0.28, "SpaWhiteTrimDE", segs=8)
    _add_parasol(sc, 1734.4, -6784.6, db_top, radius=1.65, height=2.45, canopy_mat="SpaParasolDE")
    _add_parasol(sc, 1734.4, -6781.3, db_top, radius=1.65, height=2.45, canopy_mat="SpaTerracottaDE")
    # glass privacy windbreak screen along west edge of day-bed plaza
    _add_box_world_m(sc, 1731.12, 1731.26, db_top + 0.02, db_top + 1.58, -6785.7, -6780.1, "SpaGlassTealDE")
    for sz_f in (-6785.7, -6782.9, -6780.1):
        _add_cyl_world(sc, 1731.19, sz_f, db_top, db_top + 1.66, 0.04, "GalvSteelDE", segs=6)
    # Link 3 & 4: timber boardwalk steps/strips linking south deck & forecourt to day-bed plaza (all clear of asphalt)
    _add_box_world_m(sc, 1732.4, 1735.6, min(sc.ground_y(1733.0, -6805.0), sc.ground_y(1733.0, -6792.0)) - 0.55, max(sc.ground_y(1733.5, -6805.0), sc.ground_y(1733.5, -6786.0)) + 0.16, -6805.8, -6786.2, "BoardwalkWoodDE", uv_scale=0.4)
    for rx_ in (1732.52, 1735.48):
        _add_box_world_m(sc, rx_ - 0.07, rx_ + 0.07, max(sc.ground_y(1734.0, -6805.0), sc.ground_y(1734.0, -6786.0)) + 0.14, max(sc.ground_y(1734.0, -6805.0), sc.ground_y(1734.0, -6786.0)) + 0.96, -6805.6, -6786.4, "ParkTimberDE")
    # Extra glass windbreak screen along main deck north edge (extending west return beside boardwalk)
    _add_box_world_m(sc, 1736.2, 1738.55, deck_y + 0.05, deck_y + 1.65, -6775.75, -6775.62, "SpaGlassTealDE")

    # --- Pfoertnerhaus (gatehouse) bespoke ---
    pfo_poly = [(1640.8, -6861.9), (1652.4, -6861.3), (1651.7, -6846.7), (1645.8, -6847.0), (1646.0, -6853.8), (1640.4, -6854.0)]
    ph = sc.add_building(
        pfo_poly, floors=1, floor_h=3.15, roof="hip",
        roof_mat="roof_slate_de", wall_mat="SpaWarmStuccoDE",
        plinth_h=0.55, mask=False, collider=False, name="pfoertnerhaus",
    )
    y_p2, y_e2 = ph.plinth_top_y, ph.eave_y
    for ei in range(ph.n_edges):
        fr = ph.faces[str(ei)]
        L = float(fr["L"])
        if L < 3.2:
            continue
        bays = max(1, min(4, int(round(L / 3.0))))
        bw = L / float(bays)
        for bi in range(bays):
            uc = (bi + 0.5) * bw
            u0, u1 = uc - 0.55, uc + 0.55
            _emit_quad(sc, fr, u0, u1, y_p2 + 0.95, y_p2 + 2.35, 0.035, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
            _emit_quad(sc, fr, uc - 0.035, uc + 0.035, y_p2 + 0.95, y_p2 + 2.35, 0.045, "SandstoneTrimDE")
            _emit_quad(sc, fr, u0 - 0.06, u1 + 0.06, y_p2 + 0.86, y_p2 + 0.95, 0.085, "SandstoneTrimDE")
    pg = ph.ground_y_min
    _add_box_world_m(sc, 1641.8, 1648.8, pg + 2.25, pg + 2.48, -6846.9, -6844.6, "TimberDarkDE")
    _add_box_world_m(sc, 1642.2, 1648.4, pg + 0.20, pg + 2.25, -6846.9, -6846.55, "TimberDarkDE")
    for cx_p in (1642.5, 1748.0 if False else 1648.0):
        _add_box_world_m(sc, cx_p - 0.08, cx_p + 0.08, pg - 0.3, pg + 2.3, -6845.0 - 0.08, -6845.0 + 0.08, "TimberDarkDE")
    _add_box_local_rot(sc, 1646.0, y_e2 + 2.4, -6854.0, 0.65, 1.6, 0.65, 0.0, "SpaSandstoneDE")
    # Pfoertnerhaus steep slate hip roof cap over the multi-edge flat fallback deck
    _add_sloped_roof_pyramid(sc, 1646.3, y_e2 + 0.05, -6854.2, 6.6, 8.4, 2.85, math.radians(94.0), "roof_slate_de")
    _add_flat_roof_cap(sc, pfo_poly, y_e2, "FlatRoofWarmDE", inset=0.34, lift=0.055)

    # --- Outdoor pool fence / bollard line + taxi/drop-off shelter on forecourt ---
    for bzi in range(6):
        _add_safe_bollard(sc, 1735.0, -6788.5 + bzi * 2.4, 0.0, pad=0.3)
    # Safe zebra crossing across flat Therme service road 88722 (grade 0.7%)
    try:
        sc.add_crosswalk((1758.0, -6800.0), (1774.0, -6793.0), width=2.8, style="zebra")
    except Exception:
        pass


def _add_mulang_roof_energy(sc: MapScene, handles: dict) -> None:
    """Cycle 7 Mulang NW selective east-facing roof solar arrays & flush roof skylights (lightweight, budget-safe)."""
    def flat_pv(hb, n_cols: int, n_rows: int, pitch_x: float = 2.55, pitch_z: float = 1.95,
                panel_w: float = 1.90, panel_d: float = 1.10, tilt_deg: float = 20.0,
                east_bias: float = 1.80, extra_skylights: int = 0) -> int:
        corners = [(float(p[0]), float(p[1])) for p in hb.footprint]
        cx_ = sum(p[0] for p in corners) / 4.0
        cz_ = sum(p[1] for p in corners) / 4.0
        faces_k = [hb.faces[str(k)] for k in range(hb.n_edges)]
        east_f = max(faces_k, key=lambda f: float(f["nx"]))
        south_f = max(faces_k, key=lambda f: float(f["nz"]))
        ex_, ez_ = float(east_f["nx"]), float(east_f["nz"])
        sx_, sz_ = float(south_f["nx"]), float(south_f["nz"])
        # orthogonalize east/south basis
        el = math.hypot(ex_, ez_) or 1.0
        ex_, ez_ = ex_ / el, ez_ / el
        sl = math.hypot(sx_, sz_) or 1.0
        sx_, sz_ = sx_ / sl, sz_ / sl
        # project corners
        pe = [p[0] * ex_ + p[1] * ez_ for p in corners]
        ps = [p[0] * sx_ + p[1] * sz_ for p in corners]
        e_min, e_max = min(pe), max(pe)
        s_min, s_max = min(ps), max(ps)
        ce, cs = 0.5 * (e_min + e_max), 0.5 * (s_min + s_max)
        deck_y = hb.eave_y + 0.225
        hw = panel_w * 0.5
        d_s = panel_d * math.cos(math.radians(tilt_deg))
        added = 0
        for ci in range(n_cols):
            a_off = ce + east_bias + (ci - (n_cols - 1) * 0.5) * pitch_x
            if a_off - hw < e_min + 1.05 or a_off + hw > e_max - 1.05:
                continue
            for ri in range(n_rows):
                b_off = cs + (ri - (n_rows - 1) * 0.5) * pitch_z
                if b_off - d_s < s_min + 1.05 or b_off > s_max - 1.05:
                    continue
                wx = a_off * ex_ + b_off * sx_
                wz = a_off * ez_ + b_off * sz_
                _add_pv_panel_flat(sc, wx, deck_y, wz, sx_, sz_, width=panel_w, depth=panel_d, tilt_deg=tilt_deg)
                added += 1
        for sk_i in range(extra_skylights):
            a_off = ce + east_bias * 0.45
            b_off = cs + (sk_i - (extra_skylights - 1) * 0.5) * 3.1
            if a_off - 0.72 < e_min + 1.05 or a_off + 0.72 > e_max - 1.05:
                continue
            if b_off - 0.75 < s_min + 1.05 or b_off + 0.75 > s_max - 1.05:
                continue
            wx = a_off * ex_ + b_off * sx_
            wz = a_off * ez_ + b_off * sz_
            _add_box_local_rot(sc, wx, deck_y + 0.13, wz, 1.44, 0.24, 1.10, 0.0, "SpaWhiteTrimDE")
            _add_box_local_rot(sc, wx, deck_y + 0.27, wz, 1.20, 0.10, 0.86, 0.0, "SpaGlassBlueDE")
        return added

    def pitched_pv(hb, n_center: int, n_skylight: int = 0) -> int:
        if hb.roof not in ("gable", "hip") or hb.n_edges != 4:
            return 0
        overhang = 0.32
        pts_w = []
        for i in range(4):
            fr = hb.faces[str(i)]
            frp = hb.faces[str((i - 1) % 4)]
            px_, pz_ = fr["p0"]
            pts_w.append((px_ + (fr["nx"] + frp["nx"]) * overhang, pz_ + (fr["nz"] + frp["nz"]) * overhang))
        L0 = hb.faces["0"]["L"]; L1 = hb.faces["1"]["L"]; L2 = hb.faces["2"]["L"]; L3 = hb.faces["3"]["L"]
        y_e = hb.eave_y - 0.08
        y_r = hb.eave_y + hb.roof_h
        fp = hb.footprint
        def midf(i0: int, i1: int) -> tuple[float, float]:
            return (0.5 * (float(fp[i0][0]) + float(fp[i1][0])), 0.5 * (float(fp[i0][1]) + float(fp[i1][1])))
        if hb.roof == "hip":
            cx_ = 0.25 * sum(p[0] for p in pts_w); cz_ = 0.25 * sum(p[1] for p in pts_w)
            fr0 = hb.faces["0"]
            half_r = max(0.0, (max(L0, L1) * 0.5 - min(L0, L1) * 0.5 + 0.4))
            if L0 >= L1:
                r0 = (cx_ - fr0["ux"] * half_r, cz_ - fr0["uz"] * half_r)
                r1 = (cx_ + fr0["ux"] * half_r, cz_ + fr0["uz"] * half_r)
                slopes = [
                    # (eave_a, ridge_a, eave_b, ridge_b, outward_normal)
                    (pts_w[0], r0, pts_w[1], r1, (fr0["nx"], fr0["nz"])),
                    (pts_w[2], r1, pts_w[3], r0, (hb.faces["2"]["nx"], hb.faces["2"]["nz"])),
                ]
            else:
                fr1 = hb.faces["1"]
                r0 = (cx_ - fr1["ux"] * half_r, cz_ - fr1["uz"] * half_r)
                r1 = (cx_ + fr1["ux"] * half_r, cz_ + fr1["uz"] * half_r)
                slopes = [
                    (pts_w[1], r0, pts_w[2], r1, (fr1["nx"], fr1["nz"])),
                    (pts_w[3], r1, pts_w[0], r0, (hb.faces["3"]["nx"], hb.faces["3"]["nz"])),
                ]
        else:
            if L0 >= L1:
                m3 = midf(3, 0); m1 = midf(1, 2); u0 = (hb.faces["0"]["ux"], hb.faces["0"]["uz"])
                r0 = (m3[0] - u0[0] * 0.05, m3[1] - u0[1] * 0.05)
                r1 = (m1[0] + u0[0] * 0.05, m1[1] + u0[1] * 0.05)
                slopes = [
                    (pts_w[0], r0, pts_w[1], r1, (hb.faces["0"]["nx"], hb.faces["0"]["nz"])),
                    (pts_w[2], r1, pts_w[3], r0, (hb.faces["2"]["nx"], hb.faces["2"]["nz"])),
                ]
            else:
                r0 = midf(0, 1); r1 = midf(2, 3)
                slopes = [
                    (pts_w[1], r0, pts_w[2], r1, (hb.faces["1"]["nx"], hb.faces["1"]["nz"])),
                    (pts_w[3], r0, pts_w[0], r1, (hb.faces["3"]["nx"], hb.faces["3"]["nz"])),
                ]
        # pick best east/south-east facing slope (dot +x highest and upward-facing)
        best = max(slopes, key=lambda sl_: sl_[4][0] + 0.25 * sl_[4][1])
        a_xz, ta_xz, b_xz, tb_xz, n_xz = best
        if n_xz[0] < 0.25:
            return 0
        e_x = b_xz[0] - a_xz[0]; e_z = b_xz[1] - a_xz[1]
        Le = math.hypot(e_x, e_z) or 1.0
        ux_, uz_ = e_x / Le, e_z / Le
        # slope vector (eave mid -> ridge mid)
        ma_x = 0.5 * (a_xz[0] + b_xz[0]); ma_z = 0.5 * (a_xz[1] + b_xz[1])
        mt_x = 0.5 * (ta_xz[0] + tb_xz[0]); mt_z = 0.5 * (ta_xz[1] + tb_xz[1])
        sv_x = mt_x - ma_x; sv_y = y_r - y_e; sv_z = mt_z - ma_z
        Ls = math.sqrt(sv_x * sv_x + sv_y * sv_y + sv_z * sv_z) or 1.0
        vx_, vy_, vz_ = sv_x / Ls, sv_y / Ls, sv_z / Ls
        u_dir = (ux_, 0.0, uz_)
        v_up = (vx_, vy_, vz_)
        def slope_pt(u_f: float, v_f: float) -> tuple[float, float, float]:
            # point on eave at fraction u
            ep_x = a_xz[0] + (b_xz[0] - a_xz[0]) * u_f
            ep_z = a_xz[1] + (b_xz[1] - a_xz[1]) * u_f
            rp_x = ta_xz[0] + (tb_xz[0] - ta_xz[0]) * u_f
            rp_z = ta_xz[1] + (tb_xz[1] - ta_xz[1]) * u_f
            return (ep_x + (rp_x - ep_x) * v_f, y_e + (y_r - y_e) * v_f, ep_z + (rp_z - ep_z) * v_f)
        panel_w = min(1.95, Le * 0.19)
        panel_d = min(1.32, Ls * 0.30)
        added = 0
        # PV panels along mid-slope band
        for i_p in range(n_center):
            u_f = 0.5 + ((i_p - (n_center - 1) * 0.5) * (panel_w + 0.30)) / Le
            if u_f * Le < panel_w * 0.9 or (1.0 - u_f) * Le < panel_w * 0.9:
                continue
            c = slope_pt(u_f, 0.42)
            _add_pv_panel_slope(sc, c, u_dir, v_up, width=panel_w, depth=panel_d)
            added += 1
        # Skylights higher on the east slope (flush pale-framed glass strips)
        for i_s in range(n_skylight):
            u_f = 0.5 + ((i_s - (n_skylight - 1) * 0.5) * (panel_w + 0.36)) / Le
            if u_f * Le < panel_w * 0.75 or (1.0 - u_f) * Le < panel_w * 0.75:
                continue
            c = slope_pt(u_f, 0.74)
            _add_pv_panel_slope(sc, c, u_dir, v_up, width=panel_w * 0.72, depth=panel_d * 0.78, mat="SpaGlassBlueDE")
            added += 1
        return added

    plan = (
        ("Building_DEHE06180000ugh9", "flat", 2, 4, 2.35, 2.05, 2.00, 1.10, 20.0, 2.1, 0),
        ("Building_DEHE06180000ughc", "flat", 2, 3, 2.45, 2.10, 1.95, 1.10, 20.0, 2.2, 0),
        ("way/439902868", "flat", 2, 2, 2.45, 2.15, 1.95, 1.10, 20.0, 1.5, 0),
        ("way/661647595", "flat", 2, 2, 2.40, 2.05, 1.85, 1.05, 20.0, 1.4, 0),
        ("way/749160984", "flat", 2, 1, 2.35, 0.0, 1.85, 1.05, 20.0, 1.2, 2),
        ("way/192974260", "pitched", 4, 2),
        ("way/48055545", "pitched", 3, 1),
        ("way/149248048", "pitched", 2, 1),
        ("way/149248056", "pitched", 2, 1),
        ("Building_DEHE06180000ugiz", "pitched", 0, 1),
    )
    n_pv = 0
    for entry in plan:
        hb = handles.get(entry[0])
        if hb is None:
            continue
        if entry[1] == "flat":
            _, _, nc, nr, px, pz, pw, pd, tilt, bias, extra_sk = entry
            n_pv += flat_pv(hb, nc, nr, pitch_x=px, pitch_z=pz, panel_w=pw, panel_d=pd, tilt_deg=tilt, east_bias=bias, extra_skylights=extra_sk)
        else:
            _, _, nc, nsk = entry
            n_pv += pitched_pv(hb, nc, nsk)
    print(f"  [KS-021] Mulang east-facing roof PV modules / skylights placed: {n_pv}")


def _add_roof_vents_mulang(sc: MapScene, handles: dict) -> int:
    """Cycle 8: small metal ridge cowl vents + skylight curb frames on pitched Mulang roofs."""
    ids = ("way/48055544", "way/48055545", "way/149248048", "way/149248056",
           "way/192974260", "Building_DEHE06180000ugiz", "Building_DEHE06180000uglR",
           "way/439902868", "way/661647595", "way/749160984")
    n_v = 0
    for bid in ids:
        hb = handles.get(bid)
        if hb is None:
            continue
        corners = [(float(p[0]), float(p[1])) for p in hb.footprint]
        cx_ = sum(p[0] for p in corners) / 4.0
        cz_ = sum(p[1] for p in corners) / 4.0
        if hb.roof in ("gable", "hip") and hb.n_edges == 4:
            y_ridge = hb.eave_y + hb.roof_h * 0.94
            face_rows = [hb.faces[str(k)] for k in range(4)]
            long_f = max(face_rows[:2], key=lambda f: float(f["L"]))
            ux_, uz_ = float(long_f["ux"]), float(long_f["uz"])
            # place 2 small ridge vent cowls along roof ridge
            for off in (-0.22, 0.22):
                vx_ = cx_ + ux_ * off * float(long_f["L"])
                vz_ = cz_ + uz_ * off * float(long_f["L"])
                _add_cyl_world(sc, vx_, vz_, y_ridge - 0.06, y_ridge + 0.36, 0.085, "GalvSteelDE", segs=6, cap_top=True)
                _add_cone_world(sc, vx_, vz_, y_ridge + 0.36, y_ridge + 0.56, 0.17, 0.04, "DepotSteelDoorDE", segs=6, cap_top=True)
                n_v += 1
        elif hb.roof == "flat" and hb.n_edges == 4:
            # small rooftop flue/vent cowls on the west (PV-free) half of each flat roof, projected inside footprint
            if bid in ("way/439902868", "way/661647595", "way/749160984"):
                deck_y = hb.eave_y + 0.225
                faces_k = [hb.faces[str(k)] for k in range(4)]
                east_f = max(faces_k, key=lambda f: float(f["nx"]))
                south_f = max(faces_k, key=lambda f: float(f["nz"]))
                ex_, ez_ = float(east_f["nx"]), float(east_f["nz"])
                sx_, sz_ = float(south_f["nx"]), float(south_f["nz"])
                el = math.hypot(ex_, ez_) or 1.0; ex_ /= el; ez_ /= el
                sl = math.hypot(sx_, sz_) or 1.0; sx_ /= sl; sz_ /= sl
                pe = [p[0] * ex_ + p[1] * ez_ for p in corners]
                ps = [p[0] * sx_ + p[1] * sz_ for p in corners]
                e_w = min(pe) + 2.3
                s_c = 0.5 * (min(ps) + max(ps))
                for ds_off in (-2.2, 2.2):
                    a_off = e_w
                    b_off = s_c + ds_off
                    if b_off - 0.5 < min(ps) + 1.0 or b_off + 0.5 > max(ps) - 1.0:
                        continue
                    vx_ = a_off * ex_ + b_off * sx_
                    vz_ = a_off * ez_ + b_off * sz_
                    _add_box_local_rot(sc, vx_, deck_y + 0.14, vz_, 0.72, 0.28, 0.62, 0.0, "SpaWhiteTrimDE")
                    _add_box_local_rot(sc, vx_, deck_y + 0.32, vz_, 0.52, 0.12, 0.42, 0.0, "SpaGlassBlueDE")
                    n_v += 1
    print(f"  [KS-021] Mulang roof vents/cowl skylights placed: {n_v}")
    return n_v


def _add_mulang_facade_polish(sc: MapScene, handles: dict, zone_blds: list[dict]) -> int:
    """Cycle 9: cornice bands on all 4-edge Mulang blocks + paired timber/sage shutters
    and sandstone lintels on the STREET-FACING face of corridor-visible apartment blocks."""
    n_q = 0

    def _street_face(b: dict, faces_k: list[dict]) -> dict:
        cx_, cz_ = float(b["cx"]), float(b["cz"])
        best_dir = None
        for ang in range(0, 360, 15):
            ar = math.radians(ang)
            ux_, uz_ = math.sin(ar), -math.cos(ar)
            for dist in (4, 7, 10, 14, 18, 24, 30):
                if _is_asph(sc, cx_ + ux_ * dist, cz_ + uz_ * dist):
                    if best_dir is None or dist < best_dir[0]:
                        best_dir = (dist, ux_, uz_)
                    break
        if best_dir is None:
            return max(faces_k, key=lambda f: float(f["L"]))
        _, dx_, dz_ = best_dir
        return max(faces_k, key=lambda f: float(f["nx"]) * dx_ + float(f["nz"]) * dz_ + float(f["L"]) * 0.004)

    # 1) Slim projecting cornice band on street-facing face of NON-hero 4-edge Mulang blocks
    #    (hero_style blocks already emit a cornice band on all faces inside _add_period_building)
    for b in zone_blds:
        hb = handles.get(b["id"])
        if hb is None or hb.n_edges != 4 or float(b["area_m2"] or 0) < 110.0:
            continue
        if float(b["area_m2"] or 0) >= 320.0 or float(b["height_m"] or 0) >= 15.5:
            continue
        faces_k = [hb.faces[str(k)] for k in range(4)]
        long_f = _street_face(b, faces_k)
        Lf = float(long_f["L"])
        if Lf < 7.0:
            continue
        y_top = hb.eave_y
        _emit_quad(sc, long_f, -0.04, Lf + 0.04, y_top - 0.30, y_top - 0.06, 0.10,
                   "SandstoneTrimDE" if int(abs(b["cx"] * 3)) % 2 == 0 else "WhiteFrameDE")
        n_q += 1
    # 2) Paired shutters + lintel bars on street-facing facades of corridor-visible Mulang blocks
    vis_ids = (
        "way/749160983", "way/661647597", "way/749160984", "way/252131750",
        "way/439902868", "way/661647595", "way/48055545", "way/149248048",
        "Building_DEHE06180000ugh9", "Building_DEHE06180000ughc",
        "way/48055544", "way/192974260", "way/149248056", "Building_DEHE06180000ugiz",
    )
    bmap = {b["id"]: b for b in zone_blds}
    for vid in vis_ids:
        hb = handles.get(vid)
        b = bmap.get(vid)
        if hb is None or b is None:
            continue
        floors = int(getattr(hb, "floors", 3) or 3)
        floor_h = float(getattr(hb, "floor_h", 3.15) or 3.15)
        y_plinth = float(hb.plinth_top_y)
        y_top = float(hb.eave_y)
        faces_k = [hb.faces[str(k)] for k in range(4)] if hb.n_edges == 4 else [hb.faces[str(k)] for k in range(hb.n_edges)]
        fr = _street_face(b, faces_k)
        Lf = float(fr["L"])
        if Lf < 7.5:
            continue
        hs = (float(b["area_m2"] or 0) >= 320.0 or float(b["height_m"] or 0) >= 15.5)
        bay_div = 4.1 if not hs else 3.8
        bays = max(1, min(10, int(round(Lf / bay_div))))
        bw = Lf / float(bays)
        ww = min(bw * 0.48, 1.35)
        win_h = min(1.45, floor_h - 1.15)
        shut_mat = "ShutterTimberDE" if int(abs(b["cx"] * 7)) % 2 == 0 else "ShutterSageDE"
        # hero blocks carry a central 3D Erker bay window (bays//2) & balcony bays on the street face: skip those
        btype = (b.get("building_type") or "yes").lower()
        has_shop_b = bool(b.get("shop_name")) or (btype in ("commercial", "retail", "mixed") and floors >= 2)
        skip_bays: set[int] = set()
        longest_ei = max(range(4), key=lambda k: float(hb.faces[str(k)]["L"])) if hb.n_edges == 4 else -1
        is_longest_face = (longest_ei >= 0 and hb.faces[str(longest_ei)] is fr)
        if hs and is_longest_face and btype in ("apartments", "residential", "yes", "hotel") and not has_shop_b:
            if bays >= 3 and Lf >= 11.0:
                skip_bays.add(bays // 2)
                if bays >= 5:
                    skip_bays.update((1, bays - 2))
        for fl in range(max(1, floors - 2), floors):
            y_bot = y_plinth + fl * floor_h + max(0.65, (floor_h - win_h) * 0.42)
            if y_bot + win_h > y_top - 0.25:
                y_bot = max(y_plinth + 0.2, y_top - 0.25 - win_h)
            for bi in range(bays):
                if bi in skip_bays:
                    continue
                uc = (bi + 0.5) * bw
                u0, u1 = uc - ww * 0.5, uc + ww * 0.5
                if u0 - 0.48 < 0.15 or u1 + 0.48 > Lf - 0.15:
                    continue
                _emit_quad(sc, fr, u0 - 0.46, u0 - 0.06, y_bot + 0.0, y_bot + win_h, 0.060, shut_mat)
                _emit_quad(sc, fr, u1 + 0.06, u1 + 0.46, y_bot + 0.0, y_bot + win_h, 0.060, shut_mat)
                _emit_quad(sc, fr, u0 - 0.10, u1 + 0.10, y_bot + win_h + 0.04, y_bot + win_h + 0.20, 0.078, "SandstoneTrimDE")
                # Cycle 14: varied roller-blind / half-drawn blind tints on ~55% of bay windows (cream / sage / wood)
                hb_h = (bi * 37 + fl * 19 + len(vid)) % 100
                if hb_h < 56:
                    blind_mat = ("SpaWhiteTrimDE", "ShutterSageDE", "ShutterTimberDE")[hb_h % 3]
                    drop_f = 0.30 + 0.35 * ((hb_h % 11) / 10.0)
                    _emit_quad(sc, fr, u0 + 0.05, u1 - 0.05, y_bot + win_h * (1.0 - drop_f), y_bot + win_h - 0.03, 0.070, blind_mat)
                n_q += 1
    print(f"  [KS-021] Mulang cornice/shutter polish elements: {n_q}")
    # Cycle 11: roadside mailbox clusters (steel post + twin letterboxes) at validated clear sidewalk spots
    n_mb = 0
    for mx_c, mz_c, myaw in ((1464.0, -6560.0, 15.0), (1522.0, -6522.0, 100.0), (1588.0, -6472.0, 280.0)):
        sp_mb = _safe_spot(sc, mx_c, mz_c, pad=0.7)
        if sp_mb is None:
            continue
        gy_mb = sc.ground_y(sp_mb[0], sp_mb[1])
        _add_cyl_world(sc, sp_mb[0], sp_mb[1], gy_mb - 0.12, gy_mb + 1.06, 0.045, "GalvSteelDE", segs=6, cap_top=True)
        yaw_mb = math.radians(myaw)
        for mo in (-0.19, 0.19):
            bx_mb = sp_mb[0] + math.cos(yaw_mb) * mo
            bz_mb = sp_mb[1] + math.sin(yaw_mb) * mo
            _add_box_local_rot(sc, bx_mb, gy_mb + 1.18, bz_mb, 0.34, 0.36, 0.30, yaw_mb, "DepotSteelDoorDE" if mo > 0 else "KvgBlueMidDE")
            _add_box_local_rot(sc, bx_mb, gy_mb + 1.30, bz_mb, 0.26, 0.05, 0.31, yaw_mb, "DarkMetalFrameDE")
        n_mb += 1
    if n_mb:
        print(f"  [KS-021] Mulang roadside mailbox clusters placed: {n_mb}")
    # Cycle 12: 3 small timber picket garden gates (2 posts + 3 pickets) at clear sidewalk spots near villas
    n_gt = 0
    for gx_g, gz_g, gyaw in ((1486.0, -6440.0, 15.0), (1552.0, -6490.0, 190.0), (1428.0, -6590.0, 70.0)):
        sp_gt = _safe_spot(sc, gx_g, gz_g, pad=1.1)
        if sp_gt is None:
            continue
        gy_gt = sc.ground_y(sp_gt[0], sp_gt[1])
        _add_box_local_rot(sc, sp_gt[0], gy_gt + 0.50, sp_gt[1], 0.10, 1.06, 0.10, 0.0, "ParkTimberDE")
        yaw_gt = math.radians(gyaw)
        cg_, sg_ = math.cos(yaw_gt), math.sin(yaw_gt)
        for po in (-0.42, 0.42):
            px_g = sp_gt[0] + cg_ * po; pz_g = sp_gt[1] + sg_ * po
            _add_box_local_rot(sc, px_g, gy_gt + 0.50, pz_g, 0.11, 1.08, 0.11, 0.0, "ParkTimberDE")
        for pk in (-0.24, 0.0, 0.24):
            px_pk = sp_gt[0] + cg_ * pk; pz_pk = sp_gt[1] + sg_ * pk
            _add_box_local_rot(sc, px_pk, gy_gt + 0.62, pz_pk, 0.10, 0.86, 0.045, 0.0, "SpaWhiteTrimDE")
        _add_box_local_rot(sc, sp_gt[0], gy_gt + 0.40, sp_gt[1], 0.96, 0.10, 0.05, gyaw, "ParkTimberDE")
        _add_box_local_rot(sc, sp_gt[0], gy_gt + 0.88, sp_gt[1], 0.96, 0.10, 0.05, gyaw, "ParkTimberDE")
        n_gt += 1
    if n_gt:
        print(f"  [KS-021] Mulang picket garden gates placed: {n_gt}")
    # Cycle 13: clipped box-hedge topiary accents (4 pairs) flanking gates/mailboxes + varied window blind tints
    n_tp = 0
    for tx_t, tz_t in ((1464.8, -6561.8), (1523.8, -6523.6), (1589.8, -6473.6), (1550.2, -6488.2)):
        sp_t = _safe_spot(sc, tx_t, tz_t, pad=0.85)
        if sp_t is None:
            continue
        gy_t = sc.ground_y(sp_t[0], sp_t[1])
        _add_box_local_rot(sc, sp_t[0], gy_t + 0.42, sp_t[1], 0.62, 0.86, 0.62, 0.12, "BotanicalLeafDarkDE")
        _add_box_local_rot(sc, sp_t[0], gy_t + 0.86, sp_t[1], 0.48, 0.10, 0.48, 0.12, "BotanicalLeafDarkDE")
        _add_cyl_world(sc, sp_t[0], sp_t[1], gy_t - 0.10, gy_t + 0.10, 0.34, "ParkTimberDE", segs=8, cap_top=False)
        n_tp += 1
    if n_tp:
        print(f"  [KS-021] Mulang topiary boxes placed: {n_tp}")
    return n_q


def _add_therme_zone_fallback(sc: MapScene, blds: list[dict], bbox: list[float], skip_ids: set[str]) -> None:
    idx = 0
    for b in blds:
        if b["id"] in skip_ids:
            continue
        if 1665.0 <= b["cx"] <= 1730.0 and -6837.0 <= b["cz"] <= -6714.0:
            continue
        if b["id"] == "Building_DEHE06180000ugsm":
            continue
        if b["id"] == "way/140053277":
            continue
        _add_period_building(sc, b, bbox, idx, hero_style=True)
        idx += 1


# ==============================================================================
# HERO 2: Besucherzentrum Bergpark + Tram depot + terminus
# ==============================================================================

BESUCHER_POLY = [
    (1503.5, -7012.4), (1508.2, -7013.5), (1514.0, -7014.8), (1516.0, -7005.7),
    (1514.9, -7005.4), (1516.7, -6997.2), (1514.8, -6996.8), (1514.9, -6994.9),
    (1508.8, -6991.5), (1506.4, -7003.6), (1505.0, -7003.4),
]

DEPOT_POLY = [
    (1786.0, -7089.0), (1792.0, -7091.5), (1812.2, -7099.0), (1852.8, -7099.0),
    (1868.5, -7091.0), (1870.5, -7087.0), (1899.0, -7012.9), (1899.0, -6972.4),
    (1834.0, -6963.5), (1831.5, -6966.5), (1793.0, -7070.0),
]


def _add_besucherzentrum(sc: MapScene) -> None:
    """1898 Altes Stationsgebaeude / Besucherzentrum Wilhelmshoehe (OSM way/36992532):
    red sandstone arched colonnade ground floor + cream plaster with red Fachwerk upper floor
    + steep terracotta hipped roof + iconic octagonal sandstone/Fachwerk spire turret at SE corner."""
    poly = BESUCHER_POLY
    cx = sum(p[0] for p in poly) / len(poly)
    cz = sum(p[1] for p in poly) / len(poly)
    gs = [sc.ground_y(px, pz) for px, pz in poly]
    g_min, g_max = min(gs), max(gs)
    # Deep buried sandstone podium so the hillside base (y 232.4..234.6) never floats
    _add_box_world_m(sc, 1501.8, 1518.2, g_min - 2.4, g_min + 0.42, -7016.8, -6989.6, "SandstoneArcadeDE", uv_scale=0.4)
    bh = sc.add_building(
        poly, floors=2, floor_h=3.20, roof="flat",
        roof_mat="SpaTerracottaDE", wall_mat="StationCreamDE",
        plinth_h=0.75, mask=False, collider=False, name="besucherzentrum",
    )
    y_p, y_e = bh.plinth_top_y, bh.eave_y
    y_split = y_p + 3.25
    # Per-edge facade: sandstone arcade ground floor + cream/Fachwerk upper floor
    for ei in range(bh.n_edges):
        fr = bh.faces[str(ei)]
        L = float(fr["L"])
        if L < 1.6:
            continue
        # Ground floor: warm red sandstone ashlar wall + arched colonnade bays
        _emit_quad(sc, fr, 0.0, L, y_p, y_split, 0.045, "SandstoneArcadeDE")
        # horizontal sandstone string course
        _emit_quad(sc, fr, -0.04, L + 0.04, y_split - 0.16, y_split + 0.16, 0.11, "SpaSandstoneDE")
        # Ground-floor arched colonnade bays (skip tiny 1.1m offset faces)
        if L >= 3.8:
            n_bays = max(1, min(5, int(round(L / 3.05))))
            bw = L / float(n_bays)
            for bi in range(n_bays):
                uc = (bi + 0.5) * bw
                _add_sandstone_arch_bay(sc, fr, uc, bw, y_p + 0.10, arch_h=2.72, depth=0.075, segs=6,
                                        lat_doors=(ei in (5, 6, 7)))

        # Upper floor: cream plaster with red Fachwerk framework
        _emit_quad(sc, fr, 0.0, L, y_split + 0.14, y_e, 0.04, "StationCreamDE")
        # Upper red Fachwerk horizontal rails
        _emit_quad(sc, fr, 0.0, L, y_split + 0.14, y_split + 0.34, 0.075, "FachwerkRedDE")
        _emit_quad(sc, fr, 0.0, L, y_e - 0.28, y_e - 0.04, 0.08, "FachwerkRedDE")
        if L >= 2.2:
            n_u = max(2, min(8, int(round(L / 2.25))))
            uw = L / float(n_u)
            # Vertical Fachwerk posts + diagonal St. Andrew / corner braces
            for ui in range(n_u + 1):
                u = min(L - 0.10, max(0.10, ui * uw))
                _emit_quad(sc, fr, u - 0.09, u + 0.09, y_split + 0.14, y_e - 0.04, 0.08, "FachwerkRedDE")
            for ui in range(n_u):
                ua = ui * uw + 0.10
                ub = (ui + 1) * uw - 0.10
                um = 0.5 * (ua + ub)
                yy0, yy1 = y_split + 0.34, y_e - 0.28
                # diagonal braces in outer half of bay leaving central window clear
                dy = yy1 - yy0
                du = min(uw * 0.30, dy * 0.55)
                _emit_strip_fr(sc, fr, um - du, yy0, um - 0.10, yy1, 0.085, 0.07, "FachwerkRedDE")
                _emit_strip_fr(sc, fr, um + du, yy0, um + 0.10, yy1, 0.085, 0.07, "FachwerkRedDE")
                # Casement window in each upper bay
                ww = min(0.92, uw * 0.48)
                wy0 = yy0 + 0.24
                wy1 = min(y_e - 0.36, wy0 + 1.48)
                _emit_quad(sc, fr, um - ww * 0.5, um + ww * 0.5, wy0, wy1, 0.07, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
                _emit_quad(sc, fr, um - 0.035, um + 0.035, wy0, wy1, 0.085, "WhiteFrameDE")
                _emit_quad(sc, fr, um - ww * 0.5 - 0.07, um + ww * 0.5 + 0.07, wy0 - 0.10, wy0 + 0.02, 0.11, "SpaSandstoneDE")
                # little carved spandrel brackets beside window
                _emit_quad(sc, fr, um - ww * 0.5 - 0.12, um - ww * 0.5 - 0.04, wy0, wy1, 0.075, "FachwerkRedDE")
                _emit_quad(sc, fr, um + ww * 0.5 + 0.04, um + ww * 0.5 + 0.12, wy0, wy1, 0.075, "FachwerkRedDE")
        # Deep overhanging eave cornice
        _emit_quad(sc, fr, -0.08, L + 0.08, y_e - 0.08, y_e + 0.26, 0.32, "SpaSandstoneDE")

    # Steep terracotta hipped roof (fan from overhanging eave to central ridge)
    eave_ring = [(cx + (px - cx) * 1.11, cz + (pz - cz) * 1.11) for (px, pz) in poly]
    y_eave_r = y_e + 0.20
    # ridge axis oriented N-S along building long axis (roughly along z)
    r_h = 3.85
    r_n = (cx, y_eave_r + r_h, cz - 3.8)
    r_s = (cx, y_eave_r + r_h, cz + 3.8)
    n_p = len(eave_ring)
    # triangulate roof faces using centroid fan to ridge
    for i in range(n_p):
        a = eave_ring[i]; b = eave_ring[(i + 1) % n_p]
        ma = 0.5 * (a[0] + b[0]); mb = 0.5 * (a[1] + b[1])
        pa = (a[0], y_eave_r, a[1]); pb = (b[0], y_eave_r, b[1])
        # pick nearest ridge end & face normal outward
        rr = r_n if (mb < cz) else r_s
        rr2 = r_n if (ma < cz) else r_s
        nrm_out = ((ma - cx), 0.9, (mb - cz))
        if rr == rr2:
            _wtri(sc, pa, pb, rr, "SpaTerracottaDE", nrm_out)
        else:
            _wquad(sc, [pa, pb, rr, rr2], "SpaTerracottaDE", nrm_out)
    # ridge cap + terracotta hip corner trim + central finial
    _add_box_local_rot(sc, cx, y_eave_r + r_h + 0.06, cz, 0.24, 0.16, 7.6, 0.0, "FachwerkRedDE")
    _add_cyl_world(sc, cx, cz, y_eave_r + r_h, y_eave_r + r_h + 1.15, 0.07, "FachwerkRedDE", segs=6)
    # Decorative terracotta eave fascia rim
    for i in range(n_p):
        a = eave_ring[i]; b = eave_ring[(i + 1) % n_p]
        mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        _add_box_local_rot(sc, mx, y_eave_r - 0.10, mz, L + 0.1, 0.20, 0.18, math.atan2(b[1] - a[1], b[0] - a[0]), "FachwerkRedDE")
        # Cycle 7: patinated copper half-round gutter trough tucked directly under the timber fascia
        _add_box_local_rot(sc, mx, y_eave_r - 0.27, mz, L + 0.14, 0.16, 0.20, math.atan2(b[1] - a[1], b[0] - a[0]), "CopperGutterDE")
        # Cycle 14: carved sandstone eaves frieze brackets spaced along the longer fascia edges (every ~3.6 m)
        if L >= 8.0:
            nb_e = max(2, min(5, int(round(L / 3.6))))
            eyaw = math.atan2(b[1] - a[1], b[0] - a[0])
            ex_ = (b[0] - a[0]) / L; ez_ = (b[1] - a[1]) / L
            # outward normal roughly away from centroid
            enx, enz = mx - cx, mz - cz
            el = math.hypot(enx, enz) or 1.0
            enx, enz = enx / el, enz / el
            for k_br in range(nb_e):
                uf = (k_br + 0.5) / nb_e
                bx_e = a[0] + (b[0] - a[0]) * uf + enx * 0.09
                bz_e = a[1] + (b[1] - a[1]) * uf + enz * 0.09
                _add_box_local_rot(sc, bx_e, y_eave_r - 0.46, bz_e, 0.17, 0.34, 0.15, eyaw, "SandstoneTrimDE")
                _add_box_local_rot(sc, bx_e, y_eave_r - 0.30, bz_e, 0.22, 0.11, 0.19, eyaw, "SandstoneTrimDE")
    # Cycle 7: copper downspouts at outer wall corners (all verified clear of asphalt)
    for vi_p in (0, 3, 5, 7, 8, 9):
        vx_p, vz_p = poly[vi_p]
        ddx, ddz = vx_p - cx, vz_p - cz
        dd = math.hypot(ddx, ddz) or 1.0
        dp_x = cx + ddx * (dd + 0.42) / dd
        dp_z = cz + ddz * (dd + 0.42) / dd
        gy_dp = min(sc.ground_y(dp_x, dp_z), sc.ground_y(vx_p, vz_p)) - 0.15
        _add_cyl_world(sc, dp_x, dp_z, gy_dp, y_eave_r - 0.22, 0.075, "CopperGutterDE", segs=6, cap_top=False)
        # leader elbow from gutter trough to downspout collar + mid-height wall bracket band
        _add_box_local_rot(sc, dp_x, y_eave_r - 0.24, dp_z, 0.24, 0.26, 0.22, 0.0, "CopperGutterDE")
        _add_box_local_rot(sc, dp_x, 0.5 * (gy_dp + y_eave_r), dp_z, 0.20, 0.10, 0.20, 0.0, "CopperGutterDE")

    # --- Signature Octagonal Sandstone-Arcade + Red-Fachwerk + Spire Turret at SE corner ---
    # SE corner of OSM footprint = (1514.5, -6995.2), overlooking the tram loop & island platform
    tx, tz = 1514.4, -6994.8
    t_gy = sc.ground_y(tx, tz)
    _add_octagonal_turret(
        sc, tx, tz, y_base=g_min + 0.1,
        y_drum0=t_gy + 4.65, y_drum1=y_e + 3.05 - 0.30, y_eave=y_e + 3.05, spire_h=5.95,
        r_base=2.12,
    )
    # --- BESUCHERZENTRUM bronze/blue fascia sign on the SE/east ground-floor colonnade ---
    try:
        sign_key = sc.mat_bank.make_shop_sign_tex("BESUCHERZENTRUM", bg_rgb=(34, 46, 58), fg_rgb=(246, 244, 236))
        # face 7 (SE face) is visible from the tram platforms
        _emit_quad(sc, bh.faces["7"], 1.0, min(6.2, float(bh.faces["7"]["L"]) - 0.8),
                   y_e - 0.42, y_e - 0.02, 0.14, sign_key, uv_rect=(0.0, 0.0, 1.0, 1.0))
    except Exception:
        pass
    # Sandstone entrance steps / paving apron on the tram platform side (east edge)
    _add_terrain_slab(sc, 1516.2, 1521.2, -7008.5, -6994.0, "cobble_cool_de", mat_side="SpaSandstoneDE", top_off=0.14, skirt=0.6, grid_n=2)
    # Historic cast-iron park lamp post + benches near the old station forecourt
    _add_safe_bench(sc, 1517.8, -6998.0, 90.0, pad=0.6)
    _add_safe_planter(sc, 1519.5, -6991.8, 0.0, seed=3001, pad=0.8)
    _add_safe_planter(sc, 1501.8, -7008.5, 0.0, seed=3002, pad=0.8)


def _add_altes_stationsgebaeude_retired(sc: MapScene) -> None:
    """RETIRED Cycle 4: DOP orange blobs are TSG Wilhelmshoehe clay tennis courts, not a 2nd pavilion.
    Single authentic 1898 terminus is _add_besucherzentrum on OSM way/36992532."""
    # Corners directly from DOP20 PCA roof footprint (slightly inset to wall line)
    # Local frame: center (1560.06,-7010.40), u=(0.5268, 0.8500), n=(0.8500,-0.5268)
    cx, cz = 1560.06, -7010.40
    ux, uz = 0.5268, 0.8500
    nx, nz = 0.8500, -0.5268
    poly = [
        (1557.49, -7027.48), (1574.22, -7000.57), (1562.62, -6993.30), (1545.91, -7020.26),
    ]
    gs = [sc.ground_y(px, pz) for px, pz in poly]
    g_min, g_max = min(gs), max(gs)
    # Stepped buried sandstone plinth / terrace apron
    _add_box_world_m(sc, min(p[0] for p in poly) - 1.2, max(p[0] for p in poly) + 1.2, g_min - 2.0, g_min + 0.35,
                     min(p[1] for p in poly) - 1.2, max(p[1] for p in poly) + 1.2, "SandstoneArcadeDE", uv_scale=0.4)
    # Build oriented custom structure via facade boxes + hipped roof
    bh = sc.add_building(
        poly, floors=2, floor_h=3.25, roof="flat",
        roof_mat="SpaTerracottaDE", wall_mat="StationCreamDE",
        plinth_h=0.75, mask=False, collider=False, name="altes_stationsgebaeude",
    )
    y_p, y_e = bh.plinth_top_y, bh.eave_y
    y_split = y_p + 3.30
    # Edges: 0=SW facade (facing tram loop, 31.7m), 1=SE gable end (13.7m), 2=NE rear facade (31.7m), 3=NW gable end (13.7m)
    for ei in range(bh.n_edges):
        fr = bh.faces[str(ei)]
        L = float(fr["L"])
        if L < 1.6:
            continue
        is_long = L >= 20.0
        # Ground floor: warm red sandstone ashlar wall + arched colonnade
        _emit_quad(sc, fr, 0.0, L, y_p, y_split, 0.045, "SandstoneArcadeDE")
        _emit_quad(sc, fr, -0.04, L + 0.04, y_split - 0.16, y_split + 0.16, 0.11, "SpaSandstoneDE")
        n_bays = max(3, min(9, int(round(L / 3.35)))) if is_long else max(2, min(4, int(round(L / 3.2))))
        bw = L / float(n_bays)
        for bi in range(n_bays):
            uc = (bi + 0.5) * bw
            _add_sandstone_arch_bay(sc, fr, uc, bw, y_p + 0.08, arch_h=2.80, depth=0.08, segs=6,
                                    lat_doors=(is_long and bi in (n_bays // 2 - 1, n_bays // 2)))
        # Projecting gable pavilion break-forward on SW long facade center (face 0 is SW side facing tram loop)
        if ei == 0 and L >= 20.0:
            # 3-bay slightly projecting sandstone-and-timber central cross-wing
            for p_u in (L * 0.44, L * 0.56):
                _emit_quad(sc, fr, p_u - 0.34, p_u + 0.34, y_p, y_e + 0.4, 0.42, "SpaSandstoneDE")
            # central gable pediment above eaves on SW long facade
            _emit_poly_fr(sc, fr, [(L * 0.40, y_e + 0.25), (L * 0.60, y_e + 0.25), (L * 0.50, y_e + 3.25)], 0.16, "StationCreamDE")
            _emit_poly_fr(sc, fr, [(L * 0.42, y_e + 0.42), (L * 0.58, y_e + 0.42), (L * 0.50, y_e + 2.75)], 0.20, "FachwerkRedDE")
            _emit_poly_fr(sc, fr, [(L * 0.435, y_e + 0.60), (L * 0.565, y_e + 0.60), (L * 0.50, y_e + 2.45)], 0.24, "StationCreamDE")
            # central gable window + Fachwerk finial
            _emit_quad(sc, fr, L * 0.50 - 0.55, L * 0.50 + 0.55, y_e + 0.95, y_e + 2.15, 0.28, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
            _emit_quad(sc, fr, L * 0.50 - 0.04, L * 0.50 + 0.04, y_e + 0.95, y_e + 2.15, 0.30, "WhiteFrameDE")
            _emit_quad(sc, fr, L * 0.48, L * 0.52, y_e + 3.15, y_e + 4.25, 0.22, "FachwerkRedDE")

        # Upper floor: cream plaster + red Fachwerk bay framing
        _emit_quad(sc, fr, 0.0, L, y_split + 0.14, y_e, 0.04, "StationCreamDE")
        _emit_quad(sc, fr, 0.0, L, y_split + 0.14, y_split + 0.36, 0.075, "FachwerkRedDE")
        _emit_quad(sc, fr, 0.0, L, y_e - 0.28, y_e - 0.04, 0.08, "FachwerkRedDE")
        for ui in range(n_bays + 1):
            u = min(L - 0.10, max(0.10, ui * bw))
            _emit_quad(sc, fr, u - 0.10, u + 0.10, y_split + 0.14, y_e - 0.04, 0.08, "FachwerkRedDE")
        for ui in range(n_bays):
            ua = ui * bw + 0.12
            ub = (ui + 1) * bw - 0.12
            um = 0.5 * (ua + ub)
            yy0, yy1 = y_split + 0.36, y_e - 0.28
            dy = yy1 - yy0
            du = min(bw * 0.30, dy * 0.55)
            _emit_strip_fr(sc, fr, um - du, yy0, um - 0.10, yy1, 0.085, 0.07, "FachwerkRedDE")
            _emit_strip_fr(sc, fr, um + du, yy0, um + 0.10, yy1, 0.085, 0.07, "FachwerkRedDE")
            ww = min(0.95, bw * 0.46)
            wy0 = yy0 + 0.24
            wy1 = min(y_e - 0.36, wy0 + 1.45)
            _emit_quad(sc, fr, um - ww * 0.5, um + ww * 0.5, wy0, wy1, 0.07, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
            _emit_quad(sc, fr, um - 0.035, um + 0.035, wy0, wy1, 0.085, "WhiteFrameDE")
            _emit_quad(sc, fr, um - ww * 0.5 - 0.07, um + ww * 0.5 + 0.07, wy0 - 0.10, wy0 + 0.02, 0.11, "SpaSandstoneDE")
        # Eave cornice
        _emit_quad(sc, fr, -0.08, L + 0.08, y_e - 0.08, y_e + 0.26, 0.34, "SpaSandstoneDE")

    # Steep terracotta hipped roof (ridge running along local u axis, 148.2 deg compass)
    eave_poly = [(cx + (p[0] - cx) * 1.11, cz + (p[1] - cz) * 1.11) for p in poly]
    y_eave_r = y_e + 0.22
    r_h = 4.15
    # Ridge endpoints along local u axis: length 2*half_u
    half_u = 10.5
    r_sw = (cx - ux * half_u, y_eave_r + r_h, cz - uz * half_u)  # NW end
    r_ne = (cx + ux * half_u, y_eave_r + r_h, cz + uz * half_u)  # SE end
    n_p = len(eave_poly)
    for i in range(n_p):
        a = eave_poly[i]; b = eave_poly[(i + 1) % n_p]
        pa = (a[0], y_eave_r, a[1]); pb = (b[0], y_eave_r, b[1])
        ma = (a[0] - cx) * ux + (a[1] - cz) * uz
        mb = (b[0] - cx) * ux + (b[1] - cz) * uz
        ra = r_sw if ma < 0 else r_ne
        rb = r_sw if mb < 0 else r_ne
        nrm_out = ((0.5 * (a[0] + b[0]) - cx), 0.9, (0.5 * (a[1] + b[1]) - cz))
        if ra == rb:
            _wtri(sc, pa, pb, ra, "SpaTerracottaDE", nrm_out)
        else:
            _wquad(sc, [pa, pb, rb, ra], "SpaTerracottaDE", nrm_out)
    # Terracotta ridge cap + ornamental cresting + terracotta eave fascia
    yaw_u = math.atan2(uz, ux)
    _add_box_local_rot(sc, cx, y_eave_r + r_h + 0.06, cz, 2.0 * half_u + 0.5, 0.20, 0.26, yaw_u, "FachwerkRedDE")
    # Decorative ridge cresting teeth along top ridge
    for ci in range(5):
        frac = (ci + 0.5) / 5.0
        px_c = (r_sw[0] + (r_ne[0] - r_sw[0]) * frac)
        pz_c = (r_sw[2] + (r_ne[2] - r_sw[2]) * frac)
        _add_cyl_world(sc, px_c, pz_c, y_eave_r + r_h + 0.10, y_eave_r + r_h + 0.82, 0.045, "FachwerkRedDE", segs=6)
    # Dormers on SW slope (face 0, facing tram loop, 3 gabled dormers)
    fr_sw = bh.faces["0"]
    for dfrac in (0.24, 0.50, 0.76):
        _add_dormer(sc, fr_sw, dfrac * float(fr_sw["L"]), y_e + 0.20, r_h, "SpaTerracottaDE",
                    mat_trim="SandstoneArcadeDE", mat_wall="StationCreamDE")
    # Tall red-brick / sandstone chimney stacks along rear NE ridge (face 2 side)
    ne_nx, ne_nz = bh.faces["2"]["nx"], bh.faces["2"]["nz"]
    for cf in (0.28, 0.72):
        px_ch = r_sw[0] + (r_ne[0] - r_sw[0]) * cf + ne_nx * 2.4
        pz_ch = r_sw[2] + (r_ne[2] - r_sw[2]) * cf + ne_nz * 2.4
        _add_box_local_rot(sc, px_ch, y_eave_r + r_h + 0.15, pz_ch, 0.72, 2.25, 0.72, yaw_u, "SandstoneArcadeDE")
        _add_box_local_rot(sc, px_ch, y_eave_r + r_h + 1.32, pz_ch, 0.88, 0.22, 0.88, yaw_u, "SpaSandstoneDE")
    # Single side chimney near SE end
    px_ch2 = cx + ux * 12.0 + ne_nx * 2.0
    pz_ch2 = cz + uz * 12.0 + ne_nz * 2.0
    _add_box_local_rot(sc, px_ch2, y_eave_r + r_h + 0.10, pz_ch2, 0.65, 2.0, 0.65, yaw_u, "SandstoneArcadeDE")
    # Stone entrance stairway along SW arch colonnade (face 0 outward normal)
    sw_nx, sw_nz = bh.faces["0"]["nx"], bh.faces["0"]["nz"]
    for st_i in range(3):
        for st_u in (-5.0, 0.0, 5.0):
            stx = cx + ux * st_u + sw_nx * (7.35 + st_i * 0.40)
            stz = cz + uz * st_u + sw_nz * (7.35 + st_i * 0.40)
            _add_box_local_rot(sc, stx, g_max + 0.24 - st_i * 0.14, stz, 3.4, 0.18, 0.42, yaw_u, "SpaSandstoneDE")

    # --- Signature Octagonal Red-Spire Turret at SE corner overlooking the tram loop ---
    # SE corner of building at C=(1562.62,-6993.30), shift slightly outward along u & SW normal for iconic corner tower
    tx = cx + ux * 15.05 + sw_nx * 5.85
    tz = cz + uz * 15.05 + sw_nz * 5.85
    t_gy = sc.ground_y(tx, tz)
    _add_octagonal_turret(
        sc, tx, tz, y_base=g_min + 0.1,
        y_drum0=t_gy + 4.75, y_drum1=y_e + 3.35 - 0.30, y_eave=y_e + 3.35, spire_h=6.45,
        r_base=2.25,
    )
    # --- Heritage station sign boards (SW facade face 0 facing tram loop) ---
    try:
        sign_key = sc.mat_bank.make_shop_sign_tex("WILHELMSHOEHE (PARK)", bg_rgb=(18, 46, 92), fg_rgb=(248, 250, 252))
        _emit_quad(sc, bh.faces["0"], 11.0, 20.7, y_split + 0.10, y_split + 0.78, 0.14, sign_key, uv_rect=(0.0, 0.0, 1.0, 1.0))
    except Exception:
        pass


def _add_depot_hall(sc: MapScene) -> None:
    poly = DEPOT_POLY
    gs = [sc.ground_y(px, pz) for px, pz in poly]
    g_min, g_max = min(gs), max(gs)
    # Deep buried concrete yard podium under the entire depot hall
    _add_box_world_m(sc, 1784.0, 1899.2, g_min - 2.2, g_min + 0.45, -7099.2, -6962.5, "DepotConcreteDE", uv_scale=0.25)
    # Main industrial hall on real clipped depot polygon
    bh = sc.add_building(
        poly, floors=2, floor_h=3.55, roof="flat",
        roof_mat="DepotRoofDE", wall_mat="DepotBrickDE",
        plinth_h=0.85, mask=False, collider=False, name="tram_depot_hall",
    )
    y_p, y_e = bh.plinth_top_y, bh.eave_y
    for ei in range(bh.n_edges):
        fr = bh.faces[str(ei)]
        L = float(fr["L"])
        if L < 4.0:
            continue
        # Concrete plinth base + parapet ledge
        _emit_quad(sc, fr, 0.0, L, y_p, y_p + 1.15, 0.05, "DepotConcreteDE")
        # Tall brick-reveal arched/trapezoidal industrial windows on the lower level (between pilasters)
        n_pil = max(3, int(round(L / 6.5)))
        pw = L / float(n_pil)
        for pi_ in range(n_pil):
            uc = (pi_ + 0.5) * pw
            if pi_ < n_pil and 1.0 < pw < 10.0:
                # deep brick-reveal window frame
                _emit_quad(sc, fr, uc - 1.35, uc + 1.35, y_p + 1.25, y_p + 3.15, 0.045, "DepotConcreteDE")
                _emit_quad(sc, fr, uc - 1.18, uc + 1.18, y_p + 1.38, y_p + 3.02, 0.055, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
                _emit_quad(sc, fr, uc - 0.045, uc + 0.045, y_p + 1.38, y_p + 3.02, 0.065, "DepotConcreteDE")
                _emit_quad(sc, fr, uc - 1.22, uc + 1.22, y_p + 2.15, y_p + 2.23, 0.065, "DepotConcreteDE")
        # Upper clerestory glazing ribbon with brick reveal + transom bar
        _emit_quad(sc, fr, 0.8, L - 0.8, y_p + 4.45, y_p + 4.65, 0.045, "DepotConcreteDE")
        _emit_quad(sc, fr, 0.9, L - 0.9, y_p + 4.65, y_e - 0.55, 0.050, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
        _emit_quad(sc, fr, 0.85, L - 0.85, y_p + 5.38, y_p + 5.48, 0.060, "DepotConcreteDE")
        n_mull = max(3, int(round((L - 1.6) / 3.5)))
        for mi in range(n_mull + 1):
            u = 0.75 + (L - 1.5) * mi / n_mull
            _emit_quad(sc, fr, u - 0.10, u + 0.10, y_p + 4.55, y_e - 0.50, 0.08, "DepotConcreteDE")
        # Brick pilasters with capital bands
        for pi_ in range(n_pil + 1):
            u = min(L - 0.25, max(0.25, pi_ * pw))
            _emit_quad(sc, fr, u - 0.34, u + 0.34, y_p, y_e - 0.10, 0.105, "DepotConcreteDE")
            _emit_quad(sc, fr, u - 0.44, u + 0.44, y_e - 0.65, y_e - 0.38, 0.12, "DepotConcreteDE")
        # Large sliding steel depot doors with glazing vision panels on yard faces (edges 9, 7, 6)
        if ei in (9, 7, 6):
            n_doors = max(2, int(L / 20.0))
            for di in range(n_doors):
                uc = (di + 0.5) * L / n_doors
                _emit_quad(sc, fr, uc - 2.7, uc + 2.7, y_p + 0.05, y_p + 3.55, 0.070, "DepotSteelDoorDE")
                # door vision lite + rivets bar
                _emit_quad(sc, fr, uc - 0.45, uc + 0.45, y_p + 2.15, y_p + 2.75, 0.08, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
                _emit_quad(sc, fr, uc - 2.82, uc - 2.68, y_p + 0.05, y_p + 3.68, 0.085, "DepotConcreteDE")
                _emit_quad(sc, fr, uc + 2.68, uc + 2.82, y_p + 0.05, y_p + 3.68, 0.085, "DepotConcreteDE")
                _emit_quad(sc, fr, uc - 2.85, uc + 2.85, y_p + 3.55, y_p + 3.78, 0.09, "DepotConcreteDE")
        # Heavy concrete cornice / gutter band
        _emit_quad(sc, fr, 0.0, L, y_e - 0.25, y_e + 0.30, 0.115, "DepotConcreteDE")

    # Roof: ridge lanterns + sawtooth skylight monitors
    _add_flat_roof_cap(sc, poly, y_e, "FlatRoofLightDE", inset=0.36, lift=0.06)
    # pale zinc standing-seam roof strips along the hall grid (N-S long axis yaw 110.4 deg)
    for rx_s, rz_s, rlen in ((1810.0, -7028.0, 46.0), (1832.0, -7038.0, 58.0), (1854.0, -7046.0, 48.0), (1874.0, -7002.0, 34.0)):
        _add_box_local_rot(sc, rx_s, y_e + 0.36, rz_s, 4.4, 0.12, rlen, math.radians(110.4), "FlatRoofZincDE")
    roof_y = y_e + 0.35
    for mx, mz, ang, lx_, lz_ in (
        (1810.0, -7020.0, math.radians(19.0), 24.0, 6.0),
        (1850.0, -7048.0, math.radians(110.4), 34.0, 7.0),
        (1858.0, -7000.0, math.radians(110.4), 26.0, 6.0),
        (1830.0, -7065.0, math.radians(19.0), 18.0, 5.0),
    ):
        _add_box_local_rot(sc, mx, roof_y + 0.75, mz, lx_, 1.45, lz_, ang, "THA7WindowAtlasDE")
        _add_box_local_rot(sc, mx, roof_y + 1.15, mz, lx_ + 0.2, 0.18, lz_ + 0.2, ang, "DepotConcreteDE")
        _add_box_local_rot(sc, mx, roof_y + 1.55, mz, lx_ + 0.4, 0.16, lz_ + 0.4, ang, "DepotRoofDE")
    for vx, vz in ((1800.0, -7005.0), (1820.0, -7050.0), (1862.0, -6985.0), (1875.0, -7028.0), (1838.0, -7078.0)):
        _add_cyl_world(sc, vx, vz, roof_y, roof_y + 1.5, 0.38, "DepotConcreteDE", segs=8)
        _add_cyl_world(sc, vx, vz, roof_y + 1.5, roof_y + 1.75, 0.55, "DepotSteelDoorDE", segs=8)

    # --- Exterior steel gantry portal + overhead crane rail on the east/south loading apron ---
    # East apron clear box [1873,1898] x [-7000,-6968]
    ea_y = sc.ground_y(1892.0, -6984.0)
    for gx, gz in ((1875.5, -6998.5), (1897.0, -6998.5), (1875.5, -6969.5), (1897.0, -6969.5)):
        gy_g = sc.ground_y(gx, gz)
        _add_box_world_m(sc, gx - 0.24, gx + 0.24, gy_g - 0.6, ea_y + 7.6, gz - 0.24, gz + 0.24, "DepotSteelDoorDE")
    _add_box_world_m(sc, 1874.8, 1897.6, ea_y + 7.2, ea_y + 7.8, -6999.0, -6998.0, "DepotSteelDoorDE")
    _add_box_world_m(sc, 1874.8, 1897.6, ea_y + 7.2, ea_y + 7.8, -6970.0, -6969.0, "DepotSteelDoorDE")
    _add_box_world_m(sc, 1874.8, 1875.8, ea_y + 7.2, ea_y + 7.8, -6998.7, -6969.3, "DepotSteelDoorDE")
    _add_box_world_m(sc, 1896.6, 1897.6, ea_y + 7.2, ea_y + 7.8, -6998.7, -6969.3, "DepotSteelDoorDE")
    # Cross-bridging rail beam + hoist trolley
    _add_box_world_m(sc, 1875.2, 1897.2, ea_y + 7.05, ea_y + 7.25, -6984.4, -6983.6, "DepotSteelDoorDE")
    _add_box_world_m(sc, 1885.5, 1887.2, ea_y + 6.45, ea_y + 7.10, -6985.0, -6983.0, "MastRedWhiteDE")

    # --- Rail fan tracks / tram maintenance apron with dual steel rails on north/west clear apron ---
    for off_z in (-6963.2, -6961.2, -6959.2):
        pts_fan = [(1822.0, off_z - 0.5), (1836.0, off_z), (1852.0, off_z + 0.5), (1868.0, off_z + 1.2)]
        for d_r in (-0.72, 0.72):
            for fi in range(len(pts_fan) - 1):
                x0, z0 = pts_fan[fi]; x1, z1 = pts_fan[fi + 1]
                L = math.hypot(x1 - x0, z1 - z0)
                if L < 0.2:
                    continue
                yaw = math.atan2(z1 - z0, x1 - x0)
                cx_ = 0.5 * (x0 + x1) - (z1 - z0) / L * d_r
                cz_ = 0.5 * (z0 + z1) + (x1 - x0) / L * d_r
                _add_box_local_rot(sc, cx_, sc.ground_y(cx_, cz_) + 0.14, cz_, L + 0.1, 0.10, 0.08, yaw, "DepotSteelDoorDE")
        # Cycle 7: heavy steel rail buffer stop (bumper beam, 2 A-frame legs, red/white warning plate & spring buffers) at each track end
        bx_bs = 1869.6
        bz_bs = off_z + 1.32
        gy_bs = min(sc.ground_y(bx_bs, bz_bs), sc.ground_y(1868.6, bz_bs - 0.5))
        yaw_bs = math.atan2(1.2 / 46.0, 1.0)
        # skewed crossbeam perpendicular to track
        _add_box_local_rot(sc, bx_bs, gy_bs + 0.58, bz_bs, 0.34, 0.34, 2.30, yaw_bs, "TactilePavingDE")
        _add_box_local_rot(sc, bx_bs, gy_bs + 0.58, bz_bs, 0.10, 0.24, 2.06, yaw_bs, "MastRedWhiteDE")
        for sv in (-0.80, 0.80):
            leg_x = bx_bs + math.sin(yaw_bs) * sv
            leg_z = bz_bs + math.cos(yaw_bs) * sv
            # raked back A-frame legs seated into ballast, both sides
            _add_beam_world3d(sc, (leg_x - 0.85, gy_bs + 0.02, leg_z), (leg_x, gy_bs + 0.64, leg_z), 0.15, 0.15, "DepotSteelDoorDE")
            _add_beam_world3d(sc, (leg_x + 0.55, gy_bs + 0.02, leg_z), (leg_x, gy_bs + 0.64, leg_z), 0.13, 0.13, "DepotSteelDoorDE")
            # spring bumper cup facing approaching tram
            _add_box_local_rot(sc, leg_x - 0.28, gy_bs + 0.42, leg_z, 0.42, 0.26, 0.30, yaw_bs, "DepotSteelDoorDE")
            _add_box_local_rot(sc, leg_x - 0.50, gy_bs + 0.42, leg_z, 0.14, 0.20, 0.22, yaw_bs, "MastRedWhiteDE")
        # concrete sleeper/ballast pad under buffer stop
        _add_box_local_rot(sc, bx_bs, gy_bs + 0.05, bz_bs, 1.55, 0.16, 2.55, yaw_bs, "DepotConcreteDE")

    # Cycle 7: mobile rail yard maintenance crane parked beside track 1 on north apron (clear of hall polygon)
    cr_x, cr_z = 1850.5, -6959.6
    gy_cr = min(sc.ground_y(cr_x + dx, cr_z + dz) for dx in (-2.6, 0.0, 2.6) for dz in (-1.3, 0.0, 1.3))
    _add_box_local_rot(sc, cr_x, gy_cr + 0.72, cr_z, 6.2, 0.62, 2.42, 0.0, "TactilePavingDE", uv_scale=0.5)
    _add_box_local_rot(sc, cr_x - 1.55, gy_cr + 1.38, cr_z, 2.35, 1.62, 2.18, 0.0, "TactilePavingDE", uv_scale=0.5)
    # operator cab glazing + side windows + roof beacon
    _add_box_local_rot(sc, cr_x - 1.05, gy_cr + 1.72, cr_z, 0.06, 0.74, 1.72, 0.0, "THA7WindowAtlasDE", uv_scale=0.4)
    _add_box_local_rot(sc, cr_x - 1.55, gy_cr + 1.72, cr_z + 1.08, 1.05, 0.74, 0.05, 0.0, "THA7WindowAtlasDE", uv_scale=0.4)
    _add_box_local_rot(sc, cr_x - 1.55, gy_cr + 1.72, cr_z - 1.08, 1.05, 0.74, 0.05, 0.0, "THA7WindowAtlasDE", uv_scale=0.4)
    _add_cyl_world(sc, cr_x - 1.55, cr_z, gy_cr + 2.18, gy_cr + 2.40, 0.11, "LanternAmberDE", segs=6, cap_top=True)
    # 4 chunky rubber rail-yard wheels seated on ground
    for wx_c in (cr_x - 2.05, cr_x + 1.95):
        for wz_c in (cr_z - 1.12, cr_z + 1.12):
            _add_cyl_world(sc, wx_c, wz_c, gy_cr - 0.05, gy_cr + 0.78, 0.52, "KvgUnderframeDE", segs=10, cap_top=True)
            _add_cyl_world(sc, wx_c, wz_c, gy_cr + 0.28, gy_cr + 0.46, 0.20, "StainlessSteelDE", segs=8, cap_top=True)
    # outrigger stabilizer beams with yellow pads deployed on both flanks
    for ox_s in (-2.25, 2.30):
        for oz_s in (-1.48, 1.48):
            _add_box_local_rot(sc, cr_x + ox_s, gy_cr + 0.95, cr_z + oz_s, 0.42, 0.16, 0.95, 0.0, "DepotSteelDoorDE")
            _add_cyl_world(sc, cr_x + ox_s, cr_z + oz_s * 1.92, gy_cr - 0.12, gy_cr + 0.06, 0.28, "TactilePavingDE", segs=8, cap_top=True)
    # turntable slew ring + boom pedestal + telescopic red-white boom angled up & out
    _add_cyl_world(sc, cr_x + 0.55, cr_z, gy_cr + 1.02, gy_cr + 1.16, 1.08, "DepotSteelDoorDE", segs=10, cap_top=True)
    _add_box_local_rot(sc, cr_x + 0.55, gy_cr + 1.48, cr_z, 1.60, 0.74, 1.56, 0.0, "MastRedWhiteDE")
    base_pt = (cr_x + 0.75, gy_cr + 1.80, cr_z)
    knee_pt = (cr_x + 5.25, gy_cr + 4.55, cr_z + 0.25)
    tip_pt = (cr_x + 8.15, gy_cr + 4.15, cr_z + 0.45)
    _add_beam_world3d(sc, base_pt, knee_pt, 0.44, 0.46, "MastRedWhiteDE")
    _add_beam_world3d(sc, (base_pt[0] + 0.18, base_pt[1] + 0.10, base_pt[2]), (knee_pt[0] - 0.15, knee_pt[1] - 0.08, knee_pt[2]), 0.24, 0.26, "DepotSteelDoorDE")
    _add_beam_world3d(sc, knee_pt, tip_pt, 0.30, 0.32, "TactilePavingDE")
    _add_beam_world3d(sc, (knee_pt[0] + 0.20, knee_pt[1] + 0.02, knee_pt[2] + 0.08), tip_pt, 0.16, 0.18, "MastRedWhiteDE")
    # hydraulic lift ram between boom underside and turret deck
    _add_beam_world3d(sc, (cr_x + 1.45, gy_cr + 1.62, cr_z - 0.42), (cr_x + 3.50, gy_cr + 3.55, cr_z - 0.15), 0.14, 0.14, "StainlessSteelDE")
    # boom-head sheave pulley + wound cable + suspended steel I-beam / hook block
    _add_cyl_world(sc, tip_pt[0], tip_pt[2], tip_pt[1] - 0.34, tip_pt[1] + 0.34, 0.34, "DepotSteelDoorDE", segs=10, cap_top=True)
    _add_cyl_world(sc, tip_pt[0] + 0.05, tip_pt[2] + 0.45, tip_pt[1] - 0.10, gy_cr + 1.42, 0.035, "CatenaryWireDE", segs=4, cap_top=False)
    _add_beam_world3d(sc, (tip_pt[0] - 1.45, tip_pt[1] - 0.42, tip_pt[2] + 0.45), (tip_pt[0] + 1.25, tip_pt[1] - 0.42, tip_pt[2] + 0.45), 0.18, 0.22, "TactilePavingDE")
    _add_box_local_rot(sc, tip_pt[0] + 0.05, gy_cr + 1.32, tip_pt[2] + 0.45, 0.34, 0.34, 0.24, 0.0, "TactilePavingDE")
    _add_box_local_rot(sc, tip_pt[0] + 0.05, gy_cr + 1.02, tip_pt[2] + 0.45, 0.10, 0.32, 0.18, 0.0, "DepotSteelDoorDE")
    # registration collision box for crane body
    sc.register_collision_box("depot_yard_crane", "vehicle", cr_x + 0.4, cr_z, 7.0, 2.7, 0.0, gy_cr, 4.6)

    # Cycle 8: parked maintenance flat-wagon on rail fan track 2 (loaded with spare bogie, sleepers & crates)
    wg_x, wg_z = 1835.2, -6961.08
    gy_wg = sc.ground_y(wg_x, wg_z)
    yaw_wg = math.atan2(0.5, 16.0)  # gentle fan track angle
    # wagon chassis + steel flat deck
    _add_box_local_rot(sc, wg_x, gy_wg + 0.74, wg_z, 8.4, 0.26, 2.26, yaw_wg, "KvgUnderframeDE", uv_scale=0.5)
    _add_box_local_rot(sc, wg_x, gy_wg + 0.92, wg_z, 8.2, 0.14, 2.20, yaw_wg, "TactilePavingDE", uv_scale=0.5)
    # 4 axle wheelsets seated on the fan rails (2 bogies x 2 axles)
    cw_, sw_ = math.cos(yaw_wg), math.sin(yaw_wg)
    for bu in (-2.65, 2.65):
        bwx = wg_x + cw_ * bu; bwz = wg_z + sw_ * bu
        _add_box_local_rot(sc, bwx, gy_wg + 0.46, bwz, 2.10, 0.22, 1.94, yaw_wg, "KvgUnderframeDE", uv_scale=0.5)
        for au in (-0.62, 0.62):
            awx = bwx + cw_ * au; awz = bwz + sw_ * au
            _add_box_local_rot(sc, awx, gy_wg + 0.30, awz, 0.12, 0.12, 1.86, yaw_wg, "DarkMetalFrameDE")
            for av in (-0.76, 0.76):
                wwx = awx - sw_ * av; wwz = awz + cw_ * av
                _add_cyl_world(sc, wwx, wwz, gy_wg + 0.02, gy_wg + 0.44, 0.30, "KvgUnderframeDE", segs=8, cap_top=False)
                _add_box_local_rot(sc, wwx - sw_ * (0.08 if av > 0 else -0.08), gy_wg + 0.30, wwz + cw_ * (0.08 if av > 0 else -0.08), 0.20, 0.20, 0.05, yaw_wg, "StainlessSteelDE")
    # end buffer beams with red/white hazard stripes + side stake pockets
    for eu in (-4.28, 4.28):
        ex_ = wg_x + cw_ * eu; ez_ = wg_z + sw_ * eu
        _add_box_local_rot(sc, ex_, gy_wg + 0.62, ez_, 0.22, 0.30, 2.30, yaw_wg, "MastRedWhiteDE")
    for sv_ in (-1.13, 1.13):
        _add_box_local_rot(sc, wg_x - sw_ * sv_, gy_wg + 1.06, wg_z + cw_ * sv_, 8.2, 0.14, 0.10, yaw_wg, "DepotSteelDoorDE")
    # deck load: spare tram bogie frame + 2 crates + coiled cable drum + sleeper stack
    ld_x = wg_x - cw_ * 1.5; ld_z = wg_z - sw_ * 1.5
    _add_box_local_rot(sc, ld_x, gy_wg + 1.22, ld_z, 2.3, 0.42, 1.75, yaw_wg + 0.03, "DepotSteelDoorDE")
    for lv in (-0.76, 0.76):
        _add_beam_world3d(sc, (ld_x - cw_ * 1.0 - sw_ * lv, gy_wg + 1.10, ld_z - sw_ * 1.0 + cw_ * lv),
                          (ld_x + cw_ * 1.0 - sw_ * lv, gy_wg + 1.10, ld_z + sw_ * 1.0 + cw_ * lv), 0.20, 0.20, "KvgUnderframeDE")
        _add_cyl_world(sc, ld_x - sw_ * lv, ld_z + cw_ * lv, gy_wg + 0.90, gy_wg + 1.05, 0.26, "KvgUnderframeDE", segs=8, cap_top=True)
    _add_box_local_rot(sc, wg_x + cw_ * 1.6, gy_wg + 1.42, wg_z + sw_ * 1.6, 1.35, 0.86, 1.25, yaw_wg, "DepotConcreteDE")
    _add_box_local_rot(sc, wg_x + cw_ * 3.05, gy_wg + 1.26, wg_z + sw_ * 3.05, 1.25, 0.54, 1.05, yaw_wg, "DepotSteelDoorDE")
    _add_cyl_world(sc, wg_x + cw_ * 1.35, wg_z + sw_ * 1.35, gy_wg + 0.99, gy_wg + 1.56, 0.46, "TimberDarkDE", segs=10, cap_top=True)
    _add_cyl_world(sc, wg_x + cw_ * 1.35, wg_z + sw_ * 1.35, gy_wg + 1.00, gy_wg + 1.57, 0.18, "DepotSteelDoorDE", segs=8, cap_top=True)
    sc.register_collision_box("depot_flat_wagon", "vehicle", wg_x, wg_z, 8.6, 2.4, math.degrees(yaw_wg), gy_wg, 1.8)

    # Cycle 8: 2 rail-yard hand tool carts + coiled hoses beside crane & track fan (verified clear of buildings/asphalt)
    for tc_x, tc_z, tc_yaw, c_body, c_tray in (
        (1832.4, -6955.9, 0.25, "MastRedWhiteDE", "DepotSteelDoorDE"),
        (1863.4, -6954.9, -0.35, "TactilePavingDE", "DepotConcreteDE"),
    ):
        gy_tc = sc.ground_y(tc_x, tc_z)
        ct_, st_ = math.cos(tc_yaw), math.sin(tc_yaw)
        # 2 rubber caster wheels + axle frame
        for ax_off in (-0.42, 0.42):
            ax_x = tc_x + ct_ * ax_off; ax_z = tc_z + st_ * ax_off
            _add_box_local_rot(sc, ax_x, gy_tc + 0.12, ax_z, 0.09, 0.09, 0.72, tc_yaw, "DarkMetalFrameDE")
            for av_ in (-0.36, 0.36):
                _add_cyl_world(sc, ax_x - st_ * av_, ax_z + ct_ * av_, gy_tc - 0.02, gy_tc + 0.18, 0.12, "KvgUnderframeDE", segs=8, cap_top=True)
        # tool chest body + open tray deck + handle
        _add_box_local_rot(sc, tc_x, gy_tc + 0.54, tc_z, 1.14, 0.62, 0.86, tc_yaw, c_body, uv_scale=0.5)
        _add_box_local_rot(sc, tc_x, gy_tc + 0.88, tc_z, 1.20, 0.08, 0.92, tc_yaw, c_tray, uv_scale=0.5)
        for dr_i in range(3):
            _add_box_local_rot(sc, tc_x + ct_ * 0.0 - st_ * 0.0, gy_tc + 0.36 + dr_i * 0.17, tc_z, 1.02, 0.03, 0.90, tc_yaw, "DepotSteelDoorDE")
        # toolbox + coiled hose/toolkit on tray
        _add_box_local_rot(sc, tc_x + ct_ * 0.22, gy_tc + 1.02, tc_z + st_ * 0.22, 0.42, 0.20, 0.24, tc_yaw + 0.1, "MastRedWhiteDE" if c_body != "MastRedWhiteDE" else "KvgBlueMidDE")
        _add_cyl_world(sc, tc_x - ct_ * 0.26, tc_z - st_ * 0.26, gy_tc + 0.92, gy_tc + 1.06, 0.17, "TimberDarkDE", segs=8, cap_top=True)
        # push handle bar rising on one end
        _add_beam_world3d(sc, (tc_x + ct_ * 0.55, gy_tc + 0.86, tc_z + st_ * 0.55),
                          (tc_x + ct_ * 0.78, gy_tc + 1.16, tc_z + st_ * 0.78), 0.045, 0.045, "StainlessSteelDE")
        _add_beam_world3d(sc, (tc_x + ct_ * 0.78 - st_ * 0.36, gy_tc + 1.16, tc_z + st_ * 0.78 + ct_ * 0.36),
                          (tc_x + ct_ * 0.78 + st_ * 0.36, gy_tc + 1.16, tc_z + st_ * 0.78 - ct_ * 0.36), 0.05, 0.05, "StainlessSteelDE")

    # Cycle 10: stacked concrete/treated-timber railway sleeper pile + steel rail jack beside track fan
    sk_x, sk_z = 1847.6, -6951.7
    gy_sk = sc.ground_y(sk_x, sk_z)
    for tier in range(3):
        y_t = gy_sk + 0.10 + tier * 0.16
        off = 0.11 if tier % 2 else 0.0
        for sl_i in range(4):
            _add_box_local_rot(sc, sk_x + (sl_i - 1.5) * 0.43 + off, y_t, sk_z, 0.24, 0.15, 2.35,
                               math.radians(8.0), "ParkTimberDE" if tier == 2 else "DepotConcreteDE")
    # 2 timber dunnage bearers under the bottom tier (buried footing so pile sits solidly)
    for sl_i in (-1.0, 1.0):
        _add_box_local_rot(sc, sk_x + sl_i * 0.78, gy_sk + 0.04, sk_z, 0.14, 0.16, 2.55, math.radians(8.0), "TimberDarkDE")
    # Steel mechanical rail jack (toe plate, A-frame body, ratchet arm, top lifting hook)
    rj_x, rj_z = 1851.2, -6951.3
    gy_rj = sc.ground_y(rj_x, rj_z)
    _add_box_local_rot(sc, rj_x - 0.26, gy_rj + 0.10, rj_z, 0.62, 0.10, 0.34, 0.0, "DepotSteelDoorDE")
    _add_beam_world3d(sc, (rj_x - 0.04, gy_rj + 0.04, rj_z), (rj_x + 0.22, gy_rj + 1.18, rj_z), 0.14, 0.17, "MastRedWhiteDE")
    _add_beam_world3d(sc, (rj_x - 0.10, gy_rj + 0.04, rj_z - 0.18), (rj_x + 0.14, gy_rj + 0.78, rj_z - 0.18), 0.055, 0.065, "DepotSteelDoorDE")
    _add_beam_world3d(sc, (rj_x - 0.10, gy_rj + 0.04, rj_z + 0.18), (rj_x + 0.14, gy_rj + 0.78, rj_z + 0.18), 0.055, 0.065, "DepotSteelDoorDE")
    _add_beam_world3d(sc, (rj_x + 0.22, gy_rj + 1.18, rj_z), (rj_x + 0.55, gy_rj + 1.44, rj_z), 0.045, 0.045, "StainlessSteelDE")
    _add_box_local_rot(sc, rj_x + 0.60, gy_rj + 1.42, rj_z, 0.16, 0.14, 0.24, 0.0, "DepotSteelDoorDE")
    # small coil of copper cable & steel rail offcut leaning on pile
    _add_cyl_world(sc, 1849.9, -6951.2, gy_sk + 0.01, gy_sk + 0.13, 0.28, "CopperGutterDE", segs=8, cap_top=True)
    _add_cyl_world(sc, 1849.9, -6951.2, gy_sk + 0.02, gy_sk + 0.14, 0.11, "KvgUnderframeDE", segs=6, cap_top=True)
    _add_box_local_rot(sc, 1850.0, gy_sk + 0.07, -6950.15, 1.9, 0.09, 0.09, math.radians(15.0), "DarkMetalFrameDE")
    # Cycle 11: trackside workbench with top vise + 4 safety cones ringing the crane/flat-wagon zone
    wb_x, wb_z = 1855.8, -6951.2
    gy_wb = sc.ground_y(wb_x, wb_z)
    _add_box_local_rot(sc, wb_x, gy_wb + 0.84, wb_z, 2.1, 0.10, 0.78, 0.0, "TimberDarkDE")
    for lx_wb, lz_wb in ((-0.88, -0.28), (0.88, -0.28), (-0.88, 0.28), (0.88, 0.28)):
        _add_box_local_rot(sc, wb_x + lx_wb, gy_wb + 0.42, wb_z + lz_wb, 0.09, 0.82, 0.09, 0.0, "DepotSteelDoorDE")
    _add_box_local_rot(sc, wb_x - 0.62, gy_wb + 0.98, wb_z, 0.22, 0.20, 0.26, 0.0, "DepotSteelDoorDE")
    _add_box_local_rot(sc, wb_x + 0.40, gy_wb + 0.96, wb_z - 0.05, 0.50, 0.16, 0.38, 0.12, "MastRedWhiteDE")
    # 4 safety cones (orange/red conical body + white reflective collars on square base)
    for cx_co, cz_co in ((1831.5, -6950.8), (1844.2, -6948.4), (1861.2, -6950.0), (1872.0, -6954.4)):
        gy_co = sc.ground_y(cx_co, cz_co)
        _add_box_local_rot(sc, cx_co, gy_co + 0.03, cz_co, 0.34, 0.05, 0.34, 0.0, "DepotConcreteDE")
        _add_cone_world(sc, cx_co, cz_co, gy_co + 0.05, gy_co + 0.52, 0.14, 0.025, "FlowerRedDE", segs=6, cap_top=True)
        _add_cone_world(sc, cx_co, cz_co, gy_co + 0.20, gy_co + 0.32, 0.115, 0.085, "SpaWhiteTrimDE", segs=6, cap_top=False)
    # Cycle 12: stacked steel rail sections (3 steel rails on dunnage) + stack of 4 wooden pallets beside workbench
    rs_x, rs_z = 1867.2, -6950.3
    gy_rs = sc.ground_y(rs_x, rs_z)
    for rd_i, rd_v in enumerate((-0.26, 0.0, 0.26)):
        _add_box_local_rot(sc, rs_x, gy_rs + 0.06, rs_z + rd_v, 2.65, 0.09, 0.10, math.radians(82.0), "DarkMetalFrameDE")
    for rd_i, rd_v in enumerate((-0.24, 0.24)):
        _add_box_local_rot(sc, rs_x, gy_rs + 0.14, rs_z + rd_v * 0.6, 2.65, 0.10, 0.10, math.radians(82.0), "DepotSteelDoorDE")
    for rd_i, rd_v in enumerate((-0.10, 0.18)):
        _add_box_local_rot(sc, rs_x, gy_rs + 0.24, rs_z + rd_v * 0.5, 2.65, 0.10, 0.10, math.radians(82.0), "DarkMetalFrameDE")
    for rd_x in (-0.85, 0.85):
        _add_box_local_rot(sc, rs_x + rd_x, gy_rs + 0.015, rs_z, 0.16, 0.09, 1.25, math.radians(-8.0), "ParkTimberDE")
    # wooden pallet stack (4 pallets layered) at x1866.3, z-6948.4
    pl_x, pl_z = 1865.6, -6948.1
    gy_pl = sc.ground_y(pl_x, pl_z)
    for pt_i in range(4):
        y_p = gy_pl + 0.06 + pt_i * 0.15
        _add_box_local_rot(sc, pl_x, y_p + 0.11, pl_z, 1.20, 0.035, 1.00, math.radians(8.0), "ParkTimberDE")
        _add_box_local_rot(sc, pl_x, y_p + 0.02, pl_z, 1.20, 0.035, 1.00, math.radians(8.0), "TimberDarkDE")
        for psl in (-0.44, 0.0, 0.44):
            _add_box_local_rot(sc, pl_x + psl * math.cos(math.radians(8.0)), y_p + 0.065, pl_z + psl * math.sin(math.radians(8.0)), 0.12, 0.075, 0.98, math.radians(8.0), "TimberDarkDE")
    # Cycle 13: steel tool locker cabinet + pair of oil drums (blue/red) beside workbench
    lk_x, lk_z = 1859.0, -6952.3
    gy_lk = sc.ground_y(lk_x, lk_z)
    _add_box_local_rot(sc, lk_x, gy_lk + 0.94, lk_z, 1.12, 1.84, 0.56, 0.0, "DepotSteelDoorDE")
    _add_box_local_rot(sc, lk_x, gy_lk + 1.88, lk_z, 1.18, 0.07, 0.62, 0.0, "DepotConcreteDE")
    for lkd in (-0.34, 0.34):
        _add_box_local_rot(sc, lk_x + lkd, gy_lk + 0.94, lk_z + 0.29, 0.50, 1.62, 0.025, 0.0, "KvgBlueMidDE" if lkd < 0 else "DepotConcreteDE")
        _add_box_local_rot(sc, lk_x + lkd, gy_lk + 1.16, lk_z + 0.315, 0.10, 0.04, 0.04, 0.0, "StainlessSteelDE")
        for hlv in range(3):
            _add_box_local_rot(sc, lk_x + lkd, gy_lk + 0.42 + hlv * 0.32, lk_z + 0.312, 0.40, 0.025, 0.02, 0.0, "DarkMetalFrameDE")
    # 2 steel oil drums (200 L ribbed, 3 rings each) with lids beside locker
    for dx_od, dz_od, dm_od in ((1857.4, -6952.5, "KvgBlueMidDE"), (1856.6, -6951.6, "FlowerRedDE")):
        gy_od = sc.ground_y(dx_od, dz_od)
        _add_cyl_world(sc, dx_od, dz_od, gy_od - 0.04, gy_od + 0.88, 0.29, dm_od, segs=10, cap_top=True)
        for ry_od in (0.28, 0.56, 0.84):
            _add_cyl_world(sc, dx_od, dz_od, gy_od + ry_od - 0.025, gy_od + ry_od + 0.025, 0.305, "DarkMetalFrameDE", segs=10, cap_top=False)
        _add_cyl_world(sc, dx_od, dz_od, gy_od + 0.885, gy_od + 0.915, 0.11, "DepotSteelDoorDE", segs=6, cap_top=True)
    # Cycle 14: small steel yard signboard (white/blue depot plate on 2 posts) + wall-mounted/ground hose reel beside workbench
    ys_x, ys_z = 1862.4, -6955.0
    gy_ys = sc.ground_y(ys_x, ys_z)
    for yp_s in (-0.42, 0.42):
        _add_box_local_rot(sc, ys_x + yp_s, gy_ys + 0.72, ys_z, 0.07, 1.50, 0.07, 0.0, "GalvSteelDE")
    _add_box_local_rot(sc, ys_x, gy_ys + 1.38, ys_z, 1.08, 0.62, 0.06, 0.0, "KvgBlueMidDE")
    _add_box_local_rot(sc, ys_x, gy_ys + 1.38, ys_z + 0.035, 0.92, 0.46, 0.02, 0.0, "SpaWhiteTrimDE")
    _add_box_local_rot(sc, ys_x, gy_ys + 1.38, ys_z + 0.05, 0.64, 0.08, 0.015, 0.0, "KvgBlueMidDE")
    # ground hose reel (spoked steel drum on A-frame)
    hr_x, hr_z = 1853.0, -6952.6
    gy_hr = sc.ground_y(hr_x, hr_z)
    for hs_d in (-0.28, 0.28):
        _add_box_local_rot(sc, hr_x + hs_d, gy_hr + 0.36, hr_z, 0.06, 0.72, 0.50, 0.0, "DepotSteelDoorDE")
    _add_cyl_world(sc, hr_x, hr_z, gy_hr + 0.16, gy_hr + 0.56, 0.27, "FlowerYellowDE", segs=8, cap_top=True)
    _add_cyl_world(sc, hr_x, hr_z, gy_hr + 0.30, gy_hr + 0.42, 0.21, "DarkMetalFrameDE", segs=8, cap_top=True)
    _add_box_local_rot(sc, hr_x, gy_hr + 0.13, hr_z, 0.72, 0.06, 0.56, 0.0, "DepotSteelDoorDE")

    # --- Yard lamps + concrete crates/skip + bollards on depot aprons ---
    for lx_, lz_ in ((1795.0, -6985.0), (1820.0, -6972.0), (1848.0, -6968.0), (1878.0, -6968.0),
                     (1770.0, -7005.0), (1758.0, -7025.0), (1748.0, -7045.0)):
        _add_cyl_world(sc, lx_, lz_, g_min - 0.2, g_min + 5.2, 0.07, "CatenaryMastDE", segs=6)
        _add_box_local_rot(sc, lx_, g_min + 5.22, lz_, 0.55, 0.12, 0.24, 0.0, "SpaWhiteTrimDE")
    # Yard skip crates + concrete blocks on east apron
    for cr_i, (cx_, cz_, sx_, sz_) in enumerate(((1879.0, -6992.0, 2.2, 1.3), (1879.5, -6988.2, 1.9, 1.2), (1893.0, -6974.0, 2.0, 1.4))):
        gy_c = sc.ground_y(cx_, cz_)
        _add_box_local_rot(sc, cx_, gy_c + 0.55, cz_, sx_, 1.05, sz_, 0.08, "DepotConcreteDE" if cr_i % 2 == 0 else "DepotSteelDoorDE")
    for k in range(5):
        _add_cyl_world(sc, 1874.6, -6998.0 + k * 1.8, sc.ground_y(1874.6, -6998.0 + k * 1.8) - 0.2, sc.ground_y(1874.6, -6998.0 + k * 1.8) + 0.90, 0.13, "TactilePavingDE", segs=8)


def _add_tram_terminus_retired_v3(sc: MapScene) -> None:
    """RETIRED Cycle 3 (kept for reference only, never called): wide island + long canopy + 2nd pavilion."""
    # 1) Continuous island platform along the real FSB rail curve (tram_rails[2..5]):
    #    rail centerline x ~ 1516.5@-7045, 1520.0@-7029, 1521.1@-7023.6, 1526.1@-7001.7, 1531.6@-6977.5
    island_pts = [(1518.5, -7043.5), (1520.0, -7034.0), (1522.0, -7023.6), (1523.8, -7012.7), (1525.8, -7001.7), (1528.3, -6990.8), (1530.6, -6981.4)]
    n_isl = _add_platform_strip(sc, island_pts, width=3.15, step=2.2, name="island_plat")
    # Secondary east-side boarding platform along central curve
    east_c = [(1530.2, -7026.0), (1532.8, -7014.0), (1535.2, -7002.0), (1537.6, -6990.0), (1540.5, -6977.0)]
    n_east = _add_platform_strip(sc, east_c, width=2.15, step=2.4, name="east_plat")
    print(f"  [KS-021] terminus platforms segments: island={n_isl} east={n_east}")

    # 2) Modern continuous steel-and-glass station canopy roof over main island platform (x 1518.5..1525.0, z -7040..-6995)
    can_pts = [(1518.6, -7039.5), (1520.8, -7026.5), (1523.2, -7013.5), (1525.6, -7000.5)]
    can_y0 = 235.4  # uniform elevated roof datum above island platform (~232.0 + 3.4)
    # Steel spine beam + cross ribs
    for i in range(len(can_pts) - 1):
        x0, z0 = can_pts[i]; x1, z1 = can_pts[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        yaw = math.atan2(z1 - z0, x1 - x0)
        mx, mz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        # pitched glass roof slab (translucent blue-grey glass + stainless frame)
        _add_box_local_rot(sc, mx, can_y0 + 0.28, mz, 4.65, 0.12, L + 0.35, yaw, "DisplayGlassDE")
        _add_box_local_rot(sc, mx, can_y0 + 0.38, mz, 0.28, 0.16, L + 0.5, yaw, "StainlessSteelDE")
        for end_s in (-0.46, 0.46):
            _add_box_local_rot(sc, mx, can_y0 + 0.34, mz, 0.16, 0.16, L + 0.42, yaw, "StainlessSteelDE")
        for edge_side in (-1.0, 1.0):
            ex = mx + edge_side * 2.25 * (-math.sin(yaw))
            ez = mz + edge_side * 2.25 * (math.cos(yaw))
            _add_box_local_rot(sc, ex, can_y0 + 0.24, ez, 0.18, 0.24, L + 0.3, yaw, "StainlessSteelDE")
    # Canopy support columns on island platform (4 columns)
    for px_c, pz_c in ((1519.0, -7035.0), (1522.2, -7019.0), (1524.4, -7007.5), (1526.0, -6999.0)):
        gy_c = sc.ground_y(px_c, pz_c)
        _add_cyl_world(sc, px_c, pz_c, gy_c - 0.4, can_y0 + 0.25, 0.11, "StainlessSteelDE", segs=8, cap_top=False)

    # 3) Departures display board / DFI totem + platform clock under canopy
    sp_df = _safe_spot(sc, 1521.8, -7015.5, pad=0.45, max_r=1.5)
    if sp_df is not None:
        gyd = sc.ground_y(sp_df[0], sp_df[1])
        _add_cyl_world(sc, sp_df[0], sp_df[1], gyd - 0.3, gyd + 3.15, 0.075, "CatenaryMastDE", segs=8)
        _add_box_local_rot(sc, sp_df[0], gyd + 2.75, sp_df[1], 1.42, 0.56, 0.11, math.radians(35.0), "CatenaryMastDE")
        _add_box_local_rot(sc, sp_df[0], gyd + 2.75, sp_df[1], 1.28, 0.44, 0.13, math.radians(35.0), "DisplayGlassDE")
        # illuminated amber departure header strip
        _add_box_local_rot(sc, sp_df[0], gyd + 3.02, sp_df[1], 1.22, 0.07, 0.14, math.radians(35.0), "TactilePavingDE")

    # 4) Pedestrian tram square paving panels on clear east/west pockets (kept clear of 1898 station pavilion)
    # East tram square [1536.0,1545.2] x [-7041.5,-7008.0] (terrain-conformed slabs)
    _add_terrain_slab(sc, 1536.0, 1545.2, -7041.5, -7008.0, "concrete_block_de", mat_side="granite_de", top_off=0.14, skirt=0.65, grid_n=3)
    # East-south forecourt apron in front of 1898 Altes Stationsgebaeude arch colonnade [1538.0,1558.0] x [-6992.2,-6978.5]
    _add_terrain_slab(sc, 1538.0, 1558.0, -6992.2, -6978.5, "cobble_cool_de", mat_side="granite_de", top_off=0.14, skirt=0.65, grid_n=2)
    # West square pocket [1502.5,1510.5] x [-7042.5,-7010]
    _add_terrain_slab(sc, 1503.0, 1510.0, -7041.5, -7011.0, "cobble_cool_de", mat_side="granite_de", top_off=0.14, skirt=0.65, grid_n=2)

    # 4b) Place the iconic 1898 Altes Stationsgebaeude (red sandstone arcade + cream/red Fachwerk + octagonal spire turret)
    _add_altes_stationsgebaeude(sc)

    # 4c) "Wilhelmshoehe (Park)" name boards on island platform, east platform & island canopy fascia
    try:
        name_board_key = sc.mat_bank.make_shop_sign_tex("Wilhelmshoehe (Park)", bg_rgb=(14, 42, 88), fg_rgb=(246, 250, 252))
    except Exception:
        name_board_key = None
    if name_board_key:
        # Island platform cantilevered name board facing SE/SW tram curve
        gy_nb1 = sc.ground_y(1523.2, -7038.0)
        _add_sign_board(sc, 1523.2, gy_nb1, -7038.0, width=3.2, height=0.52, heading_deg=235.0,
                        sign_key=name_board_key, backing_mat="StationNameBlueDE", post_h=2.75, two_sided=True)
        # Island platform name board mid-curve facing SW
        gy_nb2 = sc.ground_y(1525.0, -7008.0)
        _add_sign_board(sc, 1525.0, gy_nb2, -7008.0, width=3.1, height=0.50, heading_deg=240.0,
                        sign_key=name_board_key, backing_mat="StationNameBlueDE", post_h=2.75, two_sided=True)
        # East platform name board near shelter
        gy_nb3 = sc.ground_y(1539.8, -7002.0)
        _add_sign_board(sc, 1539.8, gy_nb3, -7002.0, width=2.9, height=0.48, heading_deg=245.0,
                        sign_key=name_board_key, backing_mat="StationNameBlueDE", post_h=2.65, two_sided=True)
        # New 1898 station pavilion fascia name board facing SW colonnade/tram loop
        gy_nb4 = sc.ground_y(1546.5, -7012.0)
        _add_sign_board(sc, 1546.5, gy_nb4, -7012.0, width=3.4, height=0.55, heading_deg=230.0,
                        sign_key=name_board_key, backing_mat="StationNameBlueDE", post_h=2.75, two_sided=True)

    # 4d) Bike-and-ride rack row + parked bikes on east square (clear pocket x~1541.6, z -7035..-7026)
    _add_bike_rack_row(sc, 1541.5, -7035.2, n=5, dx=0.0, dz=1.95, yaw_rad=math.pi * 0.5)

    # 4e) Historic sandstone boundary / kilometre marker obelisks at tram loop entries
    _add_stone_marker_post(sc, 1521.5, -7051.5, yaw_deg=35.0)
    _add_stone_marker_post(sc, 1541.5, -6968.0, yaw_deg=-25.0)

    # 4f) Bus-bay edge & end markings on flat Wilhelmshoeher Allee bus bay
    n_bus_m = _add_bus_bay_markings(sc)
    print(f"  [KS-021] bus-bay markings placed: {n_bus_m}")

    # 5) Shelters on the platforms (validated off-asphalt spots)
    _add_safe_shelter(sc, 1525.6, -7033.5, yaw_deg=90.0, bays=2)
    _add_safe_shelter(sc, 1538.5, -7018.0, yaw_deg=90.0, bays=2)
    _add_safe_shelter(sc, 1542.5, -6983.0, yaw_deg=90.0, bays=1)
    # NVV stop pylons
    _add_safe_pylon(sc, 1528.8, -7045.0, yaw_deg=0.0)
    _add_safe_pylon(sc, 1538.2, -7016.0, yaw_deg=90.0)
    _add_safe_pylon(sc, 1541.8, -6974.0, yaw_deg=180.0)
    _add_safe_pylon(sc, 1514.0, -7046.0, yaw_deg=90.0)
    # Platform & square benches
    for bx, bz, byaw in ((1523.2, -7039.0, 90.0), (1524.8, -7027.0, 90.0), (1528.5, -7009.0, 90.0), (1537.0, -6992.0, 90.0), (1545.2, -7038.2, 180.0), (1545.0, -7014.5, 0.0)):
        _add_safe_bench(sc, bx, bz, byaw, pad=0.6)
    # KVG stop mast with yellow H sign
    for mx, mz in ((1529.5, -7041.5), (1536.2, -6967.5)):
        sp = _safe_spot(sc, mx, mz, pad=0.5)
        if sp is not None:
            gy = sc.ground_y(sp[0], sp[1])
            _add_cyl_world(sc, sp[0], sp[1], gy - 0.35, gy + 3.45, 0.06, "CatenaryMastDE", segs=6)
            _add_box_local_rot(sc, sp[0], gy + 3.28, sp[1], 0.56, 0.56, 0.08, 0.0, "TactilePavingDE")
            _add_box_local_rot(sc, sp[0], gy + 3.28, sp[1], 0.30, 0.14, 0.10, 0.0, "CatenaryMastDE")
            _add_box_local_rot(sc, sp[0], gy + 3.42, sp[1], 0.14, 0.30, 0.10, 0.0, "CatenaryMastDE")

    # 6) Catenary masts + overhead contact wires along exact FSB tram rail centerline
    track_pts = [(1516.6, -7045.5), (1518.9, -7034.6), (1521.1, -7023.6), (1523.6, -7012.7), (1526.1, -7001.7),
                 (1528.6, -6990.8), (1531.6, -6977.5), (1537.5, -6967.1), (1547.4, -6955.9), (1560.0, -6948.5),
                 (1590.0, -6945.5), (1640.0, -6939.5), (1700.0, -6934.5), (1760.0, -6931.0), (1820.0, -6931.5)]
    _add_catenary_wire_path(sc, track_pts, height=5.85)
    _add_catenary_wire_path(sc, [(p[0] - 0.9, p[1]) for p in track_pts[:8]], height=5.88)
    _add_rm_zebra(sc, (1503.5, -7024.5), (1545.5, -7018.5), width=3.0, n_stripes=10)
    masts = [
        (1508.0, -7032.0, 0.0), (1508.5, -7006.0, 0.0), (1513.0, -6978.0, 0.0),
        (1540.5, -7042.0, 180.0), (1543.0, -7015.0, 180.0), (1546.0, -6990.0, 180.0),
        (1568.0, -6958.0, 200.0), (1612.0, -6948.0, 200.0), (1660.0, -6943.0, 200.0),
        (1712.0, -6938.0, 200.0), (1762.0, -6936.0, 200.0), (1812.0, -6936.0, 200.0),
    ]
    mast_pts = []
    for mx, mz, myaw in masts:
        mt = _add_catenary_mast(sc, mx, mz, arm_yaw_deg=myaw, height=8.8, arm_len=4.0)
        if mt is not None:
            mast_pts.append(mt)
    for i in range(len(mast_pts) - 1):
        a = mast_pts[i]; b = mast_pts[i + 1]
        if abs(a[0] - b[0]) < 1.0 or math.hypot(b[0] - a[0], b[2] - a[2]) < 140.0:
            la = sc.to_local(*a); lb = sc.to_local(*b)
            w = 0.028
            sc.mesh.add_quad_auto_uv(
                (la[0] - w, la[1], la[2]), (la[0] + w, la[1], la[2]),
                (lb[0] + w, lb[1], lb[2]), (lb[0] - w, lb[1], lb[2]), "CatenaryWireDE",
            )

    # 7) Park gate square landscape: terraced lawns, gravel paths, flower beds, trees, benches, hedges
    #    (lawn & paths carefully kept clear of the 1898 Altes Stationsgebaeude footprint x[1546..1574], z[-7028..-6993])
    n_pl1 = _add_terrain_lawn_patch(sc, 1582.0, 1648.0, -7068.0, -6988.0, mat="grass", cell=4.2, lift=0.08, max_cells=170)
    n_pl2 = _add_terrain_lawn_patch(sc, 1600.0, 1720.0, -7094.0, -7020.0, mat="grass", cell=4.8, lift=0.08, max_cells=220)
    n_pl3 = _add_terrain_lawn_patch(sc, 1528.0, 1584.0, -7092.0, -7042.0, mat="grass", cell=4.2, lift=0.07, max_cells=90)
    # Winding gravel footpath from tram square passing east of 1898 station into Bergpark
    n_gp1 = _add_gravel_path(sc, [(1582.0, -7004.0), (1592.0, -6998.0), (1615.0, -6992.0), (1648.0, -6978.0), (1688.0, -6962.0)], width=1.9)
    n_gp2 = _add_gravel_path(sc, [(1598.0, -7058.0), (1635.0, -7042.0), (1672.0, -7024.0), (1705.0, -7004.0)], width=1.7)
    n_gp3 = _add_gravel_path(sc, [(1533.0, -7054.0), (1552.0, -7070.0), (1578.0, -7074.0), (1602.0, -7066.0)], width=1.6)

    # Trees: keep clear of the 1898 Altes Stationsgebaeude & denser park-edge linden canopy on southern curve
    tree_list = [
        (1582.0, -7018.0, "linden", 1.18), (1578.0, -6992.0, "oak", 1.25),
        (1588.0, -7012.0, "linden", 1.10), (1605.0, -6998.0, "oak", 1.20),
        (1625.0, -6988.0, "linden", 1.12), (1645.0, -6972.0, "linden", 1.15),
        (1665.0, -6960.0, "oak", 1.28), (1685.0, -6952.0, "linden", 1.10),
        (1705.0, -6948.0, "oak", 1.22), (1725.0, -6965.0, "linden", 1.08),
        (1600.0, -7050.0, "oak", 1.20), (1635.0, -7068.0, "linden", 1.15),
        (1670.0, -7058.0, "birch", 1.10), (1700.0, -7070.0, "linden", 1.18),
        (1525.0, -7078.0, "linden", 1.20), (1556.0, -7086.0, "oak", 1.24),
        (1590.0, -7078.0, "linden", 1.16), (1614.0, -7082.0, "linden", 1.12),
        (1575.0, -7034.0, "linden", 1.12), (1588.0, -6990.0, "oak", 1.16),
        (1548.0, -6950.0, "linden", 1.10), (1575.0, -6948.0, "oak", 1.12),
    ]
    placed_t: list[tuple[float, float]] = []
    for tx, tz, spc, tsc in tree_list:
        _add_safe_tree(sc, tx, tz, spc, tsc, (tx * 13.0) % 360.0, placed_t, min_sep=7.5, pad=1.2)
    for bx, bz, byaw in ((1584.0, -7002.0, 10.0), (1592.0, -7022.0, 15.0), (1612.0, -6988.0, -10.0),
                         (1652.0, -6976.0, 20.0), (1692.0, -6958.0, 10.0), (1714.0, -6950.0, 15.0)):
        _add_safe_bench(sc, bx, bz, byaw, pad=0.7)
    for px, pz, sd in ((1554.0, -6992.0, 4001), (1596.0, -7006.0, 4002), (1660.0, -6964.0, 4003), (1704.0, -6954.0, 4004)):
        _add_safe_planter(sc, px, pz, 0.0, seed=sd, pad=0.8)
    _add_flower_bed(sc, 1572.0, -7008.0, sx=2.0, sz=1.0, yaw_deg=20.0, mat="FlowerRedDE")
    _add_flower_bed(sc, 1628.0, -6990.0, sx=2.2, sz=1.0, yaw_deg=-15.0, mat="FlowerYellowDE")
    _add_flower_bed(sc, 1672.0, -6972.0, sx=1.8, sz=1.0, yaw_deg=10.0, mat="FlowerRedDE")
    _add_compact_hedge(sc, [(1552.0, -7036.0), (1552.0, -7028.0)], height=1.05, width=0.78, seed=4201)
    _add_compact_hedge(sc, [(1548.0, -6996.0), (1548.0, -6988.0)], height=1.05, width=0.78, seed=4202)
    _add_compact_hedge(sc, [(1602.0, -7042.0), (1614.0, -7036.0)], height=1.08, width=0.80, seed=4203)
    _add_compact_hedge(sc, [(1672.0, -6980.0), (1684.0, -6975.0)], height=1.05, width=0.78, seed=4204)
    _add_safe_stvo(sc, 1521.5, -7052.0, 95.0, "Z205")
    _add_safe_stvo(sc, 1541.0, -6964.0, 280.0, "Z101")
    _add_safe_stvo(sc, 1572.0, -6988.0, 90.0, "Z205")
    _add_safe_lamp_row(sc, [(1537.0, -7045.0), (1541.0, -7020.0), (1545.0, -6996.0), (1550.0, -6974.0)], spacing=26.0, height=7.6)
    _add_safe_lamp_row(sc, [(1565.0, -7020.0), (1600.0, -7010.0), (1645.0, -6982.0), (1690.0, -6968.0)], spacing=36.0, height=7.2)

    # 8) Smooth granite curb ribbons along flat 2-pt road edges (guard_asphalt=True, step <= 0.04m)
    sc.add_curb_ribbon([(1505.0, -6970.5), (1502.5, -6978.5)], curb_h=0.12, width=0.18, skirt_depth=0.26, style="granite_de", guard_asphalt=True)
    sc.add_curb_ribbon([(1502.8, -6980.0), (1499.8, -6990.0)], curb_h=0.12, width=0.18, skirt_depth=0.26, style="granite_de", guard_asphalt=True)
    # 9) Safe flat-road zebra crossing across flat road 80551 near Besucherzentrum
    sc.add_crosswalk((1494.2, -6986.6), (1505.4, -6982.8), width=3.0, style="zebra")


# ==============================================================================
# CYCLE 4: Real TSG Wilhelmshoehe clay tennis courts + KVG blue articulated tram
#          + accurate open-air tram terminus platforms (no glass hall canopy)
# ==============================================================================

COURT_N_RECT = [(1569.8, -7077.3), (1580.8, -7043.8), (1547.5, -7033.0), (1536.6, -7066.5)]
COURT_S_RECT = [(1559.9, -7029.4), (1575.4, -6996.9), (1560.5, -6989.7), (1544.9, -7022.3)]
TRAM_RAIL_PATH = [
    (1515.5, -7051.0), (1516.6, -7045.5), (1517.7, -7040.0), (1518.9, -7034.6), (1520.0, -7029.1),
    (1521.1, -7023.6), (1522.3, -7018.1), (1523.6, -7012.7), (1524.8, -7007.2), (1526.1, -7001.7),
    (1527.3, -6996.3), (1528.6, -6990.8), (1529.8, -6985.3), (1530.7, -6981.4), (1531.6, -6977.5),
    (1533.2, -6974.2), (1534.8, -6970.9), (1537.5, -6967.1), (1540.3, -6963.3), (1543.1, -6959.5),
    (1547.4, -6955.9), (1552.2, -6952.7), (1556.0, -6950.6), (1559.8, -6948.6), (1564.5, -6947.3),
    (1569.3, -6946.0), (1573.9, -6945.3), (1587.2, -6945.4), (1604.6, -6946.1), (1622.0, -6946.8),
    (1639.5, -6947.5), (1656.9, -6948.2), (1674.3, -6948.9), (1691.8, -6949.6), (1709.2, -6950.3),
]


def _rail_polyline() -> tuple[list[tuple[float, float]], list[float]]:
    cum = [0.0]
    for i in range(len(TRAM_RAIL_PATH) - 1):
        cum.append(cum[-1] + math.hypot(TRAM_RAIL_PATH[i + 1][0] - TRAM_RAIL_PATH[i][0],
                                       TRAM_RAIL_PATH[i + 1][1] - TRAM_RAIL_PATH[i][1]))
    return TRAM_RAIL_PATH, cum


def _rail_point_at(s: float, path: list[tuple[float, float]], cum: list[float]) -> tuple[float, float, float]:
    """Return (x, z, heading_yaw_math) at arc length s along the tram loop centerline."""
    s = max(0.0, min(cum[-1] - 0.05, s))
    for i in range(len(path) - 1):
        if cum[i + 1] >= s:
            t = (s - cum[i]) / max(1e-9, cum[i + 1] - cum[i])
            x0, z0 = path[i]; x1, z1 = path[i + 1]
            x = x0 + t * (x1 - x0); z = z0 + t * (z1 - z0)
            return x, z, math.atan2(z1 - z0, x1 - x0)
    x0, z0 = path[-2]; x1, z1 = path[-1]
    return x1, z1, math.atan2(z1 - z0, x1 - x0)


def _rail_x_at_z(z: float) -> float | None:
    """Interpolate rail centerline x at a given z on the curved loop z range [-7023.6..-6967]."""
    path, cum = _rail_polyline()
    for i in range(len(path) - 1):
        (x0, z0), (x1, z1) = path[i], path[i + 1]
        if z0 >= z >= z1:
            t = (z - z0) / (z1 - z0)
            return x0 + t * (x1 - x0)
        if z1 >= z >= z0:
            t = (z - z0) / (z1 - z0)
            return x0 + t * (x1 - x0)
    if z > path[0][1]:
        # extrapolate north along rail 2 slope (dx/dz ~ 0.21)
        return path[0][0] - 0.21 * (path[0][1] - z)
    return None


def _interp_rail_xz(z: float) -> tuple[float, float]:
    """Match the exact FSB tram curve x(z) on both approach (z -7050..-7023.6) and exit loop."""
    key = [(-7051.0, 1515.5), (-7045.5, 1516.6), (-7040.0, 1517.7), (-7034.6, 1518.9), (-7029.1, 1520.0),
           (-7023.6, 1521.1), (-7018.1, 1522.3), (-7012.7, 1523.6), (-7007.2, 1524.8), (-7001.7, 1526.1),
           (-6996.3, 1527.3), (-6990.8, 1528.6), (-6985.3, 1529.8), (-6981.4, 1530.7), (-6977.5, 1531.6),
           (-6974.2, 1533.2), (-6970.9, 1534.8), (-6967.1, 1537.5), (-6963.3, 1540.3), (-6959.5, 1543.1)]
    for i in range(len(key) - 1):
        z0, x0 = key[i]; z1, x1 = key[i + 1]
        if z0 >= z >= z1:
            t = (z - z0) / (z1 - z0)
            return x0 + t * (x1 - x0), z
    return key[-1][1], z


def _add_retaining_wall(sc: MapScene, pts_xz: list[tuple[float, float]], top_y: float, bot_y: float,
                        thick: float = 0.45, mat: str = "DepotConcreteDE", mat_cap: str = "granite_de") -> None:
    """Stepped lightweight concrete/sandstone retaining wall along terrace drop between loop & courts."""
    for i in range(len(pts_xz) - 1):
        x0, z0 = pts_xz[i]; x1, z1 = pts_xz[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        if L < 0.3:
            continue
        mx, mz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        yaw = math.atan2(z1 - z0, x1 - x0)
        _add_box_local_rot(sc, mx, 0.5 * (bot_y + top_y), mz, L + 0.04, top_y - bot_y, thick, yaw, mat, uv_scale=0.4)
        _add_box_local_rot(sc, mx, top_y + 0.06, mz, L + 0.06, 0.14, thick + 0.14, yaw, mat_cap)


def _add_tennis_courts(sc: MapScene) -> None:
    """TSG Wilhelmshoehe red-clay tennis complex (3 Sandplaetze) replacing the fake 2nd pavilion.
    N rectangle: 2 side-by-side courts; S rectangle: 1 court. Includes white line kit, nets + posts,
    perimeter chain-link-style fence, clubhouse shed, benches, retaining wall & steps down from loop terrace."""
    # Terrace datum around the courts is flat y ~229.25..229.55
    # 1) Low pale gravel / clay terrace slab bases (fixed datum just above max corner terrain)
    court_defs: list[tuple[list[tuple[float, float]], list[tuple[float, float]]]] = []
    polyN = COURT_N_RECT
    cxN = sum(p[0] for p in polyN) / 4.0; czN = sum(p[1] for p in polyN) / 4.0
    uxN, uzN = polyN[1][0] - polyN[0][0], polyN[1][1] - polyN[0][1]
    LN = math.hypot(uxN, uzN); uxN /= LN; uzN /= LN
    vxN, vzN = uzN, -uxN
    polyS = COURT_S_RECT
    cxS = sum(p[0] for p in polyS) / 4.0; czS = sum(p[1] for p in polyS) / 4.0
    uxS, uzS = polyS[1][0] - polyS[0][0], polyS[1][1] - polyS[0][1]
    LS = math.hypot(uxS, uzS); uxS /= LS; uzS /= LS
    vxS, vzS = uzS, -uxS
    n_gs = [sc.ground_y(px, pz) for px, pz in polyN]
    s_gs = [sc.ground_y(px, pz) for px, pz in polyS]
    n_top = max(n_gs) + 0.10
    s_top = max(s_gs) + 0.10
    n_bot = min(n_gs) - 1.25
    s_bot = min(s_gs) - 1.25
    # 2) Flat red-clay court sheets with white line markings, nets, posts
    def _build_court(cx_: float, cz_: float, ux_: float, uz_: float, vx_: float, vz_: float,
                     top_y: float, half_l: float = 11.885, half_w: float = 5.485) -> None:
        yaw_u = math.atan2(uz_, ux_)
        # clay base
        _add_box_local_rot(sc, cx_, top_y - 0.10, cz_, half_l * 2.0 + 2.6, 0.22, half_w * 2.0 + 2.2, yaw_u, "ClayCourtDE", uv_scale=0.3)
        # white singles/doubles lines (2 cm above clay surface)
        line_y = top_y + 0.015
        lw = 0.065
        def _line(du0: float, dv0: float, du1: float, dv1: float) -> None:
            du = du1 - du0; dv = dv1 - dv0
            L = math.hypot(du, dv)
            if L < 0.15:
                return
            mu = 0.5 * (du0 + du1); mv = 0.5 * (dv0 + dv1)
            lx = cx_ + ux_ * mu + vx_ * mv
            lz = cz_ + uz_ * mu + vz_ * mv
            ang = math.atan2(uz_ * du + vz_ * dv, ux_ * du + vx_ * dv)
            _add_box_local_rot(sc, lx, line_y, lz, L, 0.016, lw, ang, "RM_WhiteStripeDE")
        # baselines & sidelines
        for dv in (-half_w, half_w):
            _line(-half_l, dv, half_l, dv)
        for du in (-half_l, half_l):
            _line(du, -half_w, du, half_w)
        # singles sidelines (1.37 m inside doubles sidelines)
        sw = half_w - 1.37
        for dv in (-sw, sw):
            _line(-half_l, dv, half_l, dv)
        # service lines (6.40 m from net) & center service line
        for du in (-6.40, 6.40):
            _line(du, -sw, du, sw)
        _line(-6.40, 0.0, 6.40, 0.0)
        # center marks on baselines
        for du in (-half_l, half_l):
            _line(du, -0.11, du, 0.11)
        # net posts + dark mesh net along dv=0 (u=0 line)
        for sgn in (-1.0, 1.0):
            px = cx_ + vx_ * sgn * (half_w + 0.45); pz = cz_ + vz_ * sgn * (half_w + 0.45)
            _add_cyl_world(sc, px, pz, top_y - 0.15, top_y + 1.12, 0.055, "DarkMetalFrameDE", segs=6)
        net_l = 2.0 * (half_w + 0.40)
        ang_n = math.atan2(vz_, vx_)
        _add_box_local_rot(sc, cx_, top_y + 0.53, cz_, net_l, 0.94, 0.035, ang_n, "CatenaryWireDE")
        _add_box_local_rot(sc, cx_, top_y + 1.01, cz_, net_l, 0.075, 0.065, ang_n, "SpaWhiteTrimDE")
    cN_off = 6.15
    for dv in (-cN_off, cN_off):
        ccx = cxN + vxN * dv; ccz = czN + vzN * dv
        _build_court(ccx, ccz, uxN, uzN, vxN, vzN, n_top + 0.08)
    _build_court(cxS, czS, uxS, uzS, vxS, vzS, s_top + 0.08)
    # 3) Continuous flat pale-coloured court terrace apron slab spanning N rect, S rect and the strip between
    #    (buried skirts, hidden behind retaining wall/steps on the loop side)
    def _poly_slab(poly_: list[tuple[float, float]], top_y: float, mat: str) -> None:
        cx_ = sum(p[0] for p in poly_) / len(poly_); cz_ = sum(p[1] for p in poly_)
        # fan top + side skirts (convex/near-convex quads)
        yb = min(sc.ground_y(px, pz) for px, pz in poly_) - 1.15
        for i in range(len(poly_)):
            a = poly_[i]; b = poly_[(i + 1) % len(poly_)]
            nrm = ((cx_ - 0.5 * (a[0] + b[0])), 0.0, (cz_ - 0.5 * (a[1] + b[1])))
            _wquad(sc, [(a[0], top_y, a[1]), (b[0], top_y, b[1]), (b[0], yb, b[1]), (a[0], yb, a[1])], mat, nrm, uv_scale=0.3)
    n_terrace = [(1583.2, -7079.0), (1582.6, -7041.6), (1568.5, -7031.3), (1543.5, -7032.3),
                 (1535.0, -7042.5), (1535.8, -7069.2), (1545.5, -7079.8)]
    s_terrace = [(1560.5, -7031.4), (1578.2, -7028.0), (1576.9, -6995.2), (1561.0, -6988.0), (1542.8, -7021.5)]
    # low gravel terrace slabs just below colored court bases (top at top_y - 0.02 so courts sit 8 cm proud)
    _wpoly(sc, [(p[0], n_top - 0.02, p[1]) for p in n_terrace], "granite_de", (0.0, 1.0, 0.0), uv_scale=0.25)
    _wpoly(sc, [(p[0], s_top - 0.02, p[1]) for p in s_terrace], "granite_de", (0.0, 1.0, 0.0), uv_scale=0.25)
    # bridge apron between N and S terraces
    _add_box_world_m(sc, 1544.0, 1578.5, 228.55, n_top - 0.02, -7032.4, -7027.6, "granite_de", uv_scale=0.3)
    # 4) Perimeter dark-green park fence enclosing both courts (posts + rails + mesh panels)
    def _court_fence_run(p0: tuple[float, float], p1: tuple[float, float], base_y: float) -> None:
        x0, z0 = p0; x1, z1 = p1
        L = math.hypot(x1 - x0, z1 - z0)
        if L < 1.0:
            return
        n_p = max(2, int(round(L / 3.2)) + 1)
        yaw = math.atan2(z1 - z0, x1 - x0)
        for k in range(n_p):
            t = k / float(n_p - 1)
            px, pz = x0 + t * (x1 - x0), z0 + t * (z1 - z0)
            gy = sc.ground_y(px, pz)
            _add_cyl_world(sc, px, pz, min(gy, base_y) - 0.35, base_y + 2.45, 0.055, "CourtFenceDE", segs=6)
        mx, mz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        for h_r in (0.28, 1.25, 2.42):
            _add_box_local_rot(sc, mx, base_y + h_r, mz, L, 0.06, 0.05, yaw, "CourtFenceDE")
        # authentic dark-green windbreak mesh band between rails
        _add_box_local_rot(sc, mx, base_y + 0.92, mz, L - 0.3, 1.12, 0.025, yaw, "CourtMeshGreenDE")
    # outer fence runs (clearances: S rect west edge near x1545, keep 1.2 m buffer from court lines)
    _court_fence_run((1583.0, -7079.2), (1582.8, -7040.4), n_top)
    _court_fence_run((1582.8, -7040.4), (1544.0, -7033.8), n_top)
    _court_fence_run((1583.2, -7079.2), (1545.4, -7079.6), n_top)
    _court_fence_run((1545.4, -7079.6), (1534.6, -7042.8), n_top)
    _court_fence_run((1578.6, -7027.4), (1577.2, -6994.8), s_top)
    _court_fence_run((1578.6, -7027.4), (1543.0, -7021.0), s_top)
    _court_fence_run((1543.0, -7021.0), (1577.2, -6994.8), s_top)
    # 5) Small warm-timber/stucco clubhouse ball shed shifted onto clear east apron (1584.2,-7034.6)
    #    with distinct pale gravel surround, raised terracotta pitch roof, white fascia & club sign
    sh_x, sh_z = 1584.2, -7034.6
    sh_gy = min(sc.ground_y(sh_x + dx, sh_z + dz) for dx in (-2.8, 0.0, 2.8) for dz in (-1.8, 0.0, 1.8))
    sh_yaw = math.radians(16.0)
    # Pale gravel pad under & around the ball shed (distinct from green lawn)
    _add_box_local_rot(sc, sh_x + 0.2, sh_gy + 0.03, sh_z - 0.1, 8.6, 0.16, 6.2, sh_yaw, "GravelPaleDE", uv_scale=0.4)
    _add_box_local_rot(sc, sh_x, sh_gy + 0.18, sh_z, 5.6, 0.48, 3.8, sh_yaw, "ParkStoneDE", uv_scale=0.4)
    _add_box_local_rot(sc, sh_x, sh_gy + 1.46, sh_z, 5.2, 2.32, 3.4, sh_yaw, "ParkTimberDE", uv_scale=0.4)
    # Gabled terracotta roof over shed (front ridge along local X)
    _add_sloped_roof_pyramid(sc, sh_x, sh_gy + 2.72, sh_z, 3.35, 2.25, 1.35, sh_yaw, "SpaTerracottaDE")
    _add_box_local_rot(sc, sh_x, sh_gy + 2.68, sh_z, 5.8, 0.14, 4.1, sh_yaw, "SpaWhiteTrimDE", uv_scale=0.4)
    # shed door + shutter windows on west face & front (white frame trim)
    _add_box_local_rot(sc, sh_x - 2.65 * math.cos(sh_yaw), sh_gy + 1.20, sh_z - 2.65 * math.sin(sh_yaw), 0.09, 1.98, 1.18, sh_yaw, "TimberDarkDE")
    for wx_s in (-1.1, 1.25):
        _add_box_local_rot(sc, sh_x + wx_s * math.cos(sh_yaw) + 1.76 * math.sin(sh_yaw), sh_gy + 1.55,
                           sh_z + wx_s * math.sin(sh_yaw) - 1.76 * math.cos(sh_yaw), 1.15, 0.85, 0.08, sh_yaw, "SpaWhiteTrimDE")
    # Club fascia sign on north edge facing tram square: "TSG WILHELMSHOEHE"
    try:
        tsg_key = sc.mat_bank.make_shop_sign_tex("TSG WILHELMSHOEHE", bg_rgb=(20, 58, 42), fg_rgb=(248, 250, 246))
    except Exception:
        tsg_key = None
    if tsg_key:
        z_ts = sh_z - 1.99
        pts_t = [sc.to_local(sh_x - 1.65, sh_gy + 2.46, z_ts), sc.to_local(sh_x + 1.65, sh_gy + 2.46, z_ts),
                 sc.to_local(sh_x + 1.65, sh_gy + 2.86, z_ts), sc.to_local(sh_x - 1.65, sh_gy + 2.86, z_ts)]
        e1 = (pts_t[1][0]-pts_t[0][0], pts_t[1][1]-pts_t[0][1], pts_t[1][2]-pts_t[0][2])
        e2 = (pts_t[2][0]-pts_t[0][0], pts_t[2][1]-pts_t[0][1], pts_t[2][2]-pts_t[0][2])
        fn = (e1[1]*e2[2]-e1[2]*e2[1], e1[2]*e2[0]-e1[0]*e2[2], e1[0]*e2[1]-e1[1]*e2[0])
        if fn[1] < 0.0:
            pts_t = [pts_t[0], pts_t[3], pts_t[2], pts_t[1]]
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts_t], tsg_key,
                         uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
    # 6) Cycle 5: East chain-link fence posts every ~2.4 m along outer east edge & solid dark-green windbreak
    #    mesh screen band on ALL court fence runs (replaces pale glass-like teal with authentic dark green mesh)
    east_pts = [(1584.9, -7079.4), (1584.7, -7062.0), (1584.4, -7044.0), (1584.2, -7031.0), (1581.2, -6988.5)]
    for pi_e in range(len(east_pts) - 1):
        ax, az = east_pts[pi_e]; bx, bz = east_pts[pi_e + 1]
        L_e = math.hypot(bx - ax, bz - az)
        n_post = max(2, int(round(L_e / 2.4)) + 1)
        yaw_e = math.atan2(bz - az, bx - ax)
        base_top = min(sc.ground_y(ax, az), sc.ground_y(bx, bz))
        for kp in range(n_post):
            t = kp / float(max(1, n_post - 1))
            px_e = ax + t * (bx - ax); pz_e = az + t * (bz - az)
            gy_e = sc.ground_y(px_e, pz_e)
            # Tall dark-green steel chain-link posts with top cap (2.85 m)
            _add_cyl_world(sc, px_e, pz_e, gy_e - 0.35, gy_e + 2.92, 0.048, "CourtFenceDE", segs=6, cap_top=True)
        mx_e, mz_e = 0.5 * (ax + bx), 0.5 * (az + bz)
        # Top/mid/bottom galvanized-dark top rails
        for hr in (0.24, 2.86):
            _add_box_local_rot(sc, mx_e, base_top + hr, mz_e, L_e, 0.06, 0.055, yaw_e, "CourtFenceDE")
        # Dark green mesh screen panel (1.75 m tall) with subtle horizontal battens (distinct silhouette from lawn)
        _add_box_local_rot(sc, mx_e, base_top + 1.55, mz_e, L_e, 1.82, 0.035, yaw_e, "CourtMeshGreenDE")
        for hb in (0.85, 1.55, 2.25):
            _add_box_local_rot(sc, mx_e, base_top + hb, mz_e, L_e, 0.035, 0.05, yaw_e, "CourtFenceDE")
    # Extend dark-green mesh height band on north/south east runs for crisp silhouette against lawn
    for f_p0, f_p1 in (((1583.0, -7079.2), (1582.8, -7040.4)),):
        L_m = math.hypot(f_p1[0]-f_p0[0], f_p1[1]-f_p0[1])
        yaw_m = math.atan2(f_p1[1]-f_p0[1], f_p1[0]-f_p0[0])
        _add_box_local_rot(sc, 0.5*(f_p0[0]+f_p1[0]), n_top + 1.42, 0.5*(f_p0[1]+f_p1[1]),
                           L_m - 0.35, 1.48, 0.03, yaw_m, "CourtMeshGreenDE")
    # 7) Pale gravel access path connecting tram square (1535.5,-6996.5) cleanly down & around to tennis clubhouse/ball shed
    _add_gravel_path(sc, [(1535.2, -6996.2), (1538.0, -7003.5), (1539.8, -7014.0), (1541.4, -7025.0),
                          (1546.5, -7029.6), (1558.0, -7030.8), (1570.0, -7031.4), (1580.2, -7033.0)],
                     width=2.05, mat="GravelPaleDE", step=2.2)
    # Pale gravel apron linking garden steps (1532.5,-7037.5) east to the ball shed pad
    _add_box_world_m(sc, 1535.2, 1579.5, 229.05, n_top - 0.03, -7037.2, -7028.4, "GravelPaleDE", uv_scale=0.35)
    # 6) Retaining wall along the west/downslope edge of loop terrace (x~1534..1540) & steps down from platform
    #    loop terrace datum ~231.5, court datum ~229.35 -> 2.1 m drop wall + garden steps
    _add_retaining_wall(sc, [(1536.2, -7069.0), (1535.6, -7055.0), (1535.4, -7042.0)], 230.9, 228.0, thick=0.5)
    _add_retaining_wall(sc, [(1542.5, -7021.6), (1546.5, -7012.0), (1551.0, -7005.0)], 230.9, 228.0, thick=0.5)
    # garden stair (6 steps down from west platform bank near z -7034 to court terrace)
    for st in range(6):
        _add_box_world_m(sc, 1531.8 - st * 0.32, 1535.0 - st * 0.32, 229.25 + 0.02 * st, 229.42 + 0.02 * st,
                         -7041.0, -7034.0, "PlatformConcreteDE", uv_scale=0.4)
    # court club benches along fence outside N court east side & between courts
    for bx_, bz_, byaw_ in ((1584.6, -7056.0, -110.0), (1582.8, -7045.0, -100.0), (1580.0, -6998.0, -60.0)):
        _add_safe_bench(sc, bx_, bz_, byaw_, pad=0.65)


def _add_kvg_tram(sc: MapScene) -> None:
    """Crisp grounded blue KVG Line 1 articulated tram ('1 Wilhelmshoehe') parked at the terminus platform.
    Built along the exact FSB rail-5 curve (front cab at north end z~-7012, rear at z~-6985) with:
    blue body, silver-grey roof, dark glazing + doors, articulation bellows, roof HVAC + diamond pantograph,
    bogies/wheelsets seated on rails, amber LED '1 Wilhelmshoehe (Park)' destination sign."""
    path, cum = _rail_polyline()
    # s=0 is at z=-7051; rail point at z=-7023.6 is s~27.5. Park tram from s=33.5 (z~-7017) to s=61.0 (z~-6985)
    # -> visually long 3-section blue tram filling right foreground from all SV cams.
    s_front = 34.5
    s_rear = 61.0
    total_len = s_rear - s_front
    try:
        sign_key = sc.mat_bank.make_shop_sign_tex("1  Wilhelmshoehe", bg_rgb=(16, 16, 18), fg_rgb=(255, 186, 42))
    except Exception:
        sign_key = None
    try:
        livery_kvg_key = sc.mat_bank.make_shop_sign_tex("KVG  1", bg_rgb=(14, 42, 96), fg_rgb=(248, 250, 252))
    except Exception:
        livery_kvg_key = None
    try:
        tram_num_key = sc.mat_bank.make_shop_sign_tex("631", bg_rgb=(16, 48, 108), fg_rgb=(248, 250, 252))
    except Exception:
        tram_num_key = None
    try:
        route_roundel_key = _make_pil_sign_tex(sc, "route_roundel_1", 160, 160, lambda im, dr, w, h: (
            dr.rectangle([0, 0, w, h], fill=(16, 48, 108)),
            dr.ellipse([14, 14, w - 14, h - 14], fill=(248, 250, 252), outline=(255, 186, 42), width=6),
            dr.text((62, 48), "1", fill=(16, 48, 108)),
        ))
    except Exception:
        route_roundel_key = None
    # 3 articulated modules: front, middle (short), rear
    # 3 articulated modules tiling s_front..s_rear exactly (10.0 + 1.15 bellows + 5.2 + 1.15 + 9.0 = 26.5 m)
    modules = [
        ("front", s_front + 5.0, 10.0),
        ("mid", s_front + 13.75, 5.2),
        ("rear", s_rear - 4.5, 9.0),
    ]
    seg_bounds = []
    for mname, s_c, mlen in modules:
        x_c, z_c, yaw = _rail_point_at(s_c, path, cum)
        gy = sc.ground_y(x_c, z_c)
        # body sits on axles/wheelset base at gy+0.02; floor ~ gy+0.95; roof ~ gy+3.35
        body_bot = gy + 0.92
        body_top = gy + 3.36
        body_h = body_top - body_bot
        body_w = 2.42
        c, s = math.cos(yaw), math.sin(yaw)
        # underframe dark skirt + bogies/wheelsets grounded on rail
        _add_box_local_rot(sc, x_c, gy + 0.62, z_c, mlen * 0.94, 0.62, body_w * 0.88, yaw, "KvgUnderframeDE", uv_scale=0.5)
        for boff in ((-0.32, 0.32) if mlen < 6.0 else (-0.34, 0.34)):
            bx = x_c + c * (boff * mlen)
            bz = z_c + s * (boff * mlen)
            # Low-slung tight bogie side frames + central bolster seated right onto rail heads
            _add_box_local_rot(sc, bx, gy + 0.44, bz, 2.25, 0.36, 1.88, yaw, "KvgUnderframeDE", uv_scale=0.5)
            _add_box_local_rot(sc, bx, gy + 0.27, bz, 1.55, 0.14, 2.16, yaw, "KvgUnderframeDE", uv_scale=0.5)
            for side_b in (-1.0, 1.0):
                _add_box_local_rot(sc, bx - s * side_b * 0.92, gy + 0.30, bz + c * side_b * 0.92, 2.15, 0.24, 0.10, yaw, "DarkMetalFrameDE")
            # 4 tight multi-axle wheelsets per bogie (wheel radius 0.32m resting exactly on rail at gy+0.02)
            for wu in (-0.68, 0.68):
                wc_x = bx + c * wu; wc_z = bz + s * wu
                # steel axle shaft across both wheels
                _add_box_local_rot(sc, wc_x, gy + 0.33, wc_z, 0.10, 0.10, 1.94, yaw, "DarkMetalFrameDE")
                for wv in (-0.78, 0.78):
                    wx = wc_x - s * wv
                    wz = wc_z + c * wv
                    # Rotated wheel disc in vertical plane facing lateral (8-seg cylinder along lateral axis via slim boxes + hub)
                    _add_cyl_world(sc, wx, wz, gy + 0.03, gy + 0.42, 0.32, "KvgUnderframeDE", segs=10, cap_top=False)
                    _add_box_local_rot(sc, wx, gy + 0.33, wz, 0.64, 0.62, 0.13, yaw, "KvgUnderframeDE")
                    # Cycle 8: metallic wheel rim highlights + 4 radial spokes in the vertical wheel plane (true 3D beams)
                    sgn_w = 1.0 if wv > 0 else -1.0
                    lateral_x = -s * sgn_w * 0.084
                    lateral_z = c * sgn_w * 0.084
                    hub_c = (wx + lateral_x, gy + 0.33, wz + lateral_z)
                    _add_box_local_rot(sc, hub_c[0], hub_c[1], hub_c[2], 0.20, 0.20, 0.05, yaw, "StainlessSteelDE")
                    _add_box_local_rot(sc, hub_c[0] + lateral_x * 0.35, hub_c[1], hub_c[2] + lateral_z * 0.35, 0.09, 0.09, 0.05, yaw, "KvgUnderframeDE")
                    for sp_ang in (0.0, 90.0):
                        a_r = math.radians(sp_ang)
                        # radial dir in wheel plane: cos along tram axis (c,0,s), sin vertical
                        rx_d = c * math.cos(a_r); ry_d = math.sin(a_r); rz_d = s * math.cos(a_r)
                        p_a = (hub_c[0] + rx_d * 0.05, hub_c[1] + ry_d * 0.05, hub_c[2] + rz_d * 0.05)
                        p_b = (hub_c[0] + rx_d * 0.275, hub_c[1] + ry_d * 0.275, hub_c[2] + rz_d * 0.275)
                        _add_beam_world3d(sc, p_a, p_b, 0.045, 0.042, "StainlessSteelDE")
                    # Cycle 13: bright stainless wheel-rim highlight arc (1 segment on outer wheel face, budget-balanced)
                    for rim_k in range(1):
                        ra0 = math.radians(rim_k * 90.0 + 45.0)
                        rcx = hub_c[0] + c * math.cos(ra0) * 0.255
                        rcy = hub_c[1] + math.sin(ra0) * 0.255
                        rcz = hub_c[2] + s * math.cos(ra0) * 0.255
                        _add_beam_world3d(sc, (rcx - c * math.sin(ra0) * 0.045, rcy + math.cos(ra0) * 0.045, rcz - s * math.sin(ra0) * 0.045),
                                          (rcx + c * math.sin(ra0) * 0.045, rcy - math.cos(ra0) * 0.045, rcz + s * math.sin(ra0) * 0.045),
                                          0.032, 0.040, "StainlessSteelDE")
                    # Dark rail/wheel contact shadow & flange lip seated right at rail head
                    _add_box_local_rot(sc, wx, gy + 0.055, wz, 0.56, 0.09, 0.16, yaw, "KvgUnderframeDE")
                # Cycle 7: outer axlebox housings + matched primary coil-spring stacks at each wheelset
                for wv in (-0.96, 0.96):
                    ax_x = wc_x - s * wv; ax_z = wc_z + c * wv
                    _add_box_local_rot(sc, ax_x, gy + 0.34, ax_z, 0.32, 0.24, 0.18, yaw, "KvgUnderframeDE")
                    _add_box_local_rot(sc, ax_x + c * 0.03, gy + 0.34, ax_z + s * 0.03, 0.12, 0.12, 0.10, yaw, "StainlessSteelDE")
                for sp_u in (-0.32, 0.32):
                    for sp_v in (-0.86, 0.86):
                        sp_x = bx + c * sp_u - s * sp_v
                        sp_z = bz + s * sp_u + c * sp_v
                        _add_cyl_world(sc, sp_x, sp_z, gy + 0.46, gy + 0.78, 0.085, "StainlessSteelDE", segs=6, cap_top=False)
                        _add_cyl_world(sc, sp_x, sp_z, gy + 0.58, gy + 0.66, 0.105, "DarkMetalFrameDE", segs=6, cap_top=False)
        # main blue body shell (lower + upper skirt)
        _add_box_local_rot(sc, x_c, 0.5 * (body_bot + body_top), z_c, mlen, body_h, body_w, yaw, "KvgBlueDE", uv_scale=0.5)
        # mid-blue waist stripe band & lower white accent skirt
        _add_box_local_rot(sc, x_c, body_bot + 0.40, z_c, mlen + 0.03, 0.24, body_w + 0.03, yaw, "KvgBlueMidDE", uv_scale=0.5)
        _add_box_local_rot(sc, x_c, body_bot + 0.09, z_c, mlen + 0.04, 0.15, body_w + 0.04, yaw, "KvgWhiteDecalDE", uv_scale=0.5)
        # silver-grey roof fairing + ROUNDED curved roof dome shell (true arched profile along module)
        _add_box_local_rot(sc, x_c, body_top + 0.10, z_c, mlen - 0.15, 0.22, body_w - 0.08, yaw, "KvgRoofGreyDE", uv_scale=0.5)
        _add_arc_roof_shell(sc, x_c, body_top + 0.20, z_c, mlen - 0.18, body_w - 0.06, 0.24, yaw, "KvgRoofGreyDE", segs=4, cap_ends=True)
        # Roof AC / resistor pack pods seated cleanly into the curved roof dome
        _add_box_local_rot(sc, x_c, body_top + 0.37, z_c, mlen * 0.34, 0.24, body_w * 0.56, yaw, "KvgRoofGreyDE", uv_scale=0.5)
        _add_box_local_rot(sc, x_c, body_top + 0.50, z_c, mlen * 0.26, 0.06, body_w * 0.44, yaw, "KvgUnderframeDE", uv_scale=0.5)
        # Cycle 11: roof AC louver slats along both flanks of the roof pod (5 thin dark fins per side)
        for lv_i in range(5):
            lv_off = (lv_i - 2.0) * (mlen * 0.055)
            for lv_sd in (-1.0, 1.0):
                lv_x = x_c + c * lv_off - s * lv_sd * (body_w * 0.285)
                lv_z = z_c + s * lv_off + c * lv_sd * (body_w * 0.285)
                _add_box_local_rot(sc, lv_x, body_top + 0.44, lv_z, 0.035, 0.11, body_w * 0.055, yaw, "KvgDarkTrimDE")
        # Crisp KVG / route side livery decal panels on both sides of front & rear cab modules
        if mlen >= 8.5 and livery_kvg_key:
            for side_d in (-1.0, 1.0):
                lat_d = side_d * (body_w * 0.5 + 0.045)
                lx_d = x_c - s * lat_d; lz_d = z_c + c * lat_d
                # White rectangular livery band below window line above waist stripe (span 0.54..0.88)
                _add_box_local_rot(sc, lx_d, body_bot + 0.71, lz_d, 1.54, 0.31, 0.028, yaw, "KvgWhiteDecalDE")
                # KVG text patch via textured quad (facing outward normal side*c)
                tx_d, tz_d = -s * side_d, c * side_d
                nx_d, nz_d = tx_d, tz_d
                # u axis along tram coach = (c, s)
                ua_x, ua_z = c, s
                half_u = 0.58
                cx_d = lx_d + nx_d * 0.015; cz_d = lz_d + nz_d * 0.015
                p0d = (cx_d - ua_x * half_u, body_bot + 0.57, cz_d - ua_z * half_u)
                p1d = (cx_d + ua_x * half_u, body_bot + 0.57, cz_d + ua_z * half_u)
                p2d = (cx_d + ua_x * half_u, body_bot + 0.84, cz_d + ua_z * half_u)
                p3d = (cx_d - ua_x * half_u, body_bot + 0.84, cz_d - ua_z * half_u)
                pts_l = [sc.to_local(*p) for p in (p0d, p1d, p2d, p3d)]
                e1 = (pts_l[1][0]-pts_l[0][0], pts_l[1][1]-pts_l[0][1], pts_l[1][2]-pts_l[0][2])
                e2 = (pts_l[2][0]-pts_l[0][0], pts_l[2][1]-pts_l[0][1], pts_l[2][2]-pts_l[0][2])
                fn = (e1[1]*e2[2]-e1[2]*e2[1], e1[2]*e2[0]-e1[0]*e2[2], e1[0]*e2[1]-e1[1]*e2[0])
                # convert world normal (nx_d, 0, nz_d) to local: lx=nx, ly=-nz
                if fn[0]*nx_d + fn[1]*(-nz_d) < 0.0:
                    pts_l = [pts_l[1], pts_l[0], pts_l[3], pts_l[2]]
                sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts_l], livery_kvg_key,
                                 uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
        # side window band (dark glazing) + interior seat/ceiling silhouettes visible through glass + mullions on BOTH sides
        for side in (-1.0, 1.0):
            lat = side * (body_w * 0.5 + 0.015)
            sx = x_c - s * lat; sz = z_c + c * lat
            _add_box_local_rot(sc, sx, body_bot + 1.52, sz, mlen * 0.88, 1.24, 0.05, yaw, "THA7WindowAtlasDE", uv_scale=0.4)
            # Cycle 9: interior floor tone strip + 2 slim standing-passenger silhouettes + yellow grab-rail stub visible through glass
            _add_box_local_rot(sc, sx - s * side * 0.014, body_bot + 1.10, sz + c * side * 0.014,
                               mlen * 0.78, 0.16, 0.016, yaw, "TramFloorDE")
            for u_p in ((-0.28, 0.24) if mlen >= 8.0 else (-0.15,)):
                px_p = sx + c * (u_p * mlen) - s * side * 0.016
                pz_p = sz + s * (u_p * mlen) + c * side * 0.016
                _add_box_local_rot(sc, px_p, body_bot + 1.48, pz_p, 0.30, 0.86, 0.016, yaw, "KvgDarkTrimDE")
                _add_box_local_rot(sc, px_p, body_bot + 1.90, pz_p, 0.20, 0.20, 0.016, yaw, "KvgDarkTrimDE")
            _add_cyl_world(sc, sx - s * side * 0.020 - c * (0.30 if mlen < 8.0 else 0.62), sz + c * side * 0.020 - s * (0.30 if mlen < 8.0 else 0.62),
                           body_bot + 1.12, body_bot + 1.95, 0.018, "TactilePavingDE", segs=4, cap_top=False)
            # Subtle interior ceiling light strip & warm seat backrests just proud (0.018) behind glazing plane
            _add_box_local_rot(sc, sx - s * side * 0.018, body_bot + 2.02, sz + c * side * 0.018,
                               mlen * 0.80, 0.09, 0.02, yaw, "SpaWhiteTrimDE")
            # Cycle 11: faint warm interior night-glow strip just below ceiling light line
            _add_box_local_rot(sc, sx - s * side * 0.020, body_bot + 1.88, sz + c * side * 0.020,
                               mlen * 0.76, 0.045, 0.016, yaw, "LanternAmberDE")
            # Cycle 14 budget trim: keep blue seat-back + headrest silhouette only (drop 2 sub-quads/seat to restore jq=62/320 texture tier)
            n_seats = max(3, int(round(mlen * 0.84 / 1.65)))
            for si_seat in range(n_seats):
                u_s = (si_seat / float(max(1, n_seats - 1)) - 0.5) * mlen * 0.78
                _add_box_local_rot(sc, sx + c * u_s - s * side * 0.020, body_bot + 1.36, sz + s * u_s + c * side * 0.020,
                                   0.50, 0.52, 0.02, yaw, "KvgBlueMidDE")
                _add_box_local_rot(sc, sx + c * u_s - s * side * 0.025, body_bot + 1.68, sz + s * u_s + c * side * 0.025,
                                   0.34, 0.15, 0.02, yaw, "KvgBlueMidDE")
            # white/light upper trim strip below roofline
            _add_box_local_rot(sc, sx, body_top - 0.16, sz, mlen * 0.92, 0.13, 0.07, yaw, "KvgRoofGreyDE")
            # vertical window pillars
            n_m = max(2, int(round(mlen * 0.88 / 1.65)))
            for mi in range(n_m + 1):
                u_off = (mi / float(n_m) - 0.5) * mlen * 0.88
                px = sx + c * u_off; pz = sz + s * u_off
                _add_box_local_rot(sc, px, body_bot + 1.52, pz, 0.10, 1.26, 0.075, yaw, "KvgBlueDE")
            # blue sliding passenger doors (2 per module on right side, 1 on left) with glass inserts
            n_doors = 2 if mlen >= 8.0 else 1
            for di in range(n_doors):
                if side < 0 and di == n_doors - 1 and n_doors > 1:
                    continue
                u_d = (di - (n_doors - 1) * 0.5) * mlen * 0.46
                px = sx + c * u_d; pz = sz + s * u_d
                _add_box_local_rot(sc, px - s * side * 0.03, body_bot + 1.24, pz + c * side * 0.03, 1.32, 2.30, 0.055, yaw, "KvgBlueMidDE")
                _add_box_local_rot(sc, px - s * side * 0.055, body_bot + 1.58, pz + c * side * 0.055, 0.98, 1.30, 0.04, yaw, "THA7WindowAtlasDE", uv_scale=0.4)
                _add_box_local_rot(sc, px - s * side * 0.075, body_bot + 1.58, pz + c * side * 0.075, 0.06, 1.34, 0.05, yaw, "KvgBlueDE")
        seg_bounds.append((x_c, z_c, yaw, mlen, gy))
        # register grounded collision box for each module (kind tram)
        sc.register_collision_box(f"kvg_tram_{mname}", "vehicle", x_c, z_c, mlen + 0.2, body_w + 0.2,
                                  math.degrees(yaw), gy, body_h + 1.2)
    # articulation bellows joints between modules (s=45.075 and s=51.925)
    for s_j in (s_front + 10.575, s_front + 17.425):
        xj, zj, yawj = _rail_point_at(s_j, path, cum)
        gyj = sc.ground_y(xj, zj)
        _add_box_local_rot(sc, xj, gyj + 2.10, zj, 1.15, 2.42, 2.26, yawj, "KvgUnderframeDE", uv_scale=0.6)
        _add_box_local_rot(sc, xj, gyj + 2.10, zj, 0.72, 2.50, 2.34, yawj, "KvgUnderframeDE", uv_scale=0.6)
    # Front cab nose at s_front: sloped blue nose + large wrap windshield + headlights + amber destination sign
    xn, zn, yawn = _rail_point_at(s_front - 0.35, path, cum)
    gyn = sc.ground_y(xn, zn)
    cn, sn = math.cos(yawn), math.sin(yawn)
    # note module 'front' centre at s_front+10.2, half-length 5.0 => nose at s_front+5.2; extend cab at front end (smaller s = toward north)
    xcab, zcab, yawcab = _rail_point_at(s_front + 0.0, path, cum)
    gyc = sc.ground_y(xcab, zcab)
    cc, sc_ = math.cos(yawcab), math.sin(yawcab)
    # cab nose body (blue tapered lower front + big dark windshield)
    _add_box_local_rot(sc, xcab, gyc + 1.35, zcab, 1.05, 1.30, 2.34, yawcab, "KvgBlueDE", uv_scale=0.5)
    _add_box_local_rot(sc, xcab, gyc + 2.62, zcab, 1.45, 1.30, 2.30, yawcab, "KvgBlueDE", uv_scale=0.5)
    # wrap-around front windshield (dark glass) on the forward face (local -x is toward north/front)
    fx = xcab - cc * 0.74; fz = zcab - sc_ * 0.74
    _add_box_local_rot(sc, fx, gyc + 2.62, fz, 0.12, 1.22, 2.02, yawcab, "THA7WindowAtlasDE", uv_scale=0.4)
    # Cycle 7: central windshield divider mullion + upper sun/privacy band + twin wiper blades
    _add_box_local_rot(sc, fx - cc * 0.05, gyc + 2.62, fz - sc_ * 0.05, 0.075, 1.26, 0.085, yawcab, "KvgDarkTrimDE")
    _add_box_local_rot(sc, fx - cc * 0.045, gyc + 3.105, fz - sc_ * 0.045, 0.06, 0.24, 2.04, yawcab, "KvgDarkTrimDE")
    for wside in (-1.0, 1.0):
        _add_beam_world3d(sc, (fx - cc * 0.07 - sc_ * wside * 0.14, gyc + 2.08, fz - sc_ * 0.07 + cc * wside * 0.14),
                          (fx - cc * 0.08 - sc_ * wside * 0.72, gyc + 2.72, fz - sc_ * 0.08 + cc * wside * 0.72),
                          0.035, 0.035, "KvgDarkTrimDE")
    # side corner windscreens
    for side in (-1.0, 1.0):
        px = fx + cc * 0.30 - sc_ * side * 1.12; pz = fz + sc_ * 0.30 + cc * side * 1.12
        _add_box_local_rot(sc, px, gyc + 2.62, pz, 0.75, 1.20, 0.10, yawcab, "THA7WindowAtlasDE", uv_scale=0.4)
    # Cycle 10: driver's cab seat, headrest, console & control lever visible through windshield
    _add_box_local_rot(sc, xcab - cc * 0.18, gyc + 1.72, zcab - sc_ * 0.18, 0.48, 0.62, 0.46, yawcab, "KvgDarkTrimDE")
    _add_box_local_rot(sc, xcab - cc * 0.22, gyc + 2.14, zcab - sc_ * 0.22, 0.20, 0.26, 0.34, yawcab, "KvgDarkTrimDE")
    _add_box_local_rot(sc, fx + cc * 0.30, gyc + 2.02, fz + sc_ * 0.30, 0.22, 0.42, 1.75, yawcab, "KvgUnderframeDE")
    _add_cyl_world(sc, xcab - cc * 0.42 - sc_ * 0.28, zcab - sc_ * 0.42 + cc * 0.28,
                   gyc + 1.95, gyc + 2.38, 0.022, "StainlessSteelDE", segs=4, cap_top=True)
    # Cycle 10: subtle interior warm LED diffusion backing strip behind front & rear destination sign housings
    _add_box_local_rot(sc, fx - cc * 0.02, gyc + 3.23, fz - sc_ * 0.02, 0.04, 0.06, 1.72, yawcab, "WarmLampDE")
    # rounded curved cab roof dome + silver roof fairing + amber LED destination sign above windshield
    _add_arc_roof_shell(sc, xcab, gyc + 3.30, zcab, 1.55, 2.30, 0.32, yawcab, "KvgRoofGreyDE", segs=4, cap_ends=True)
    _add_box_local_rot(sc, fx - cc * 0.04, gyc + 3.54, fz - sc_ * 0.04, 0.44, 0.40, 2.06, yawcab, "KvgDarkTrimDE")
    # Front tram fleet number '631' below windshield above bumper
    if tram_num_key:
        # nose face is at xcab - cc*0.54 (local -x); seat fleet number plate 1cm proud of nose face
        qf_x = xcab - cc * 0.555
        qf_z = zcab - sc_ * 0.555
        q0 = (qf_x - sc_ * 0.34, gyc + 1.46, qf_z + cc * 0.34)
        q1 = (qf_x + sc_ * 0.34, gyc + 1.46, qf_z - cc * 0.34)
        q2 = (q1[0], gyc + 1.88, q1[2])
        q3 = (q0[0], gyc + 1.88, q0[2])
        pts_q = [sc.to_local(*p) for p in (q0, q1, q2, q3)]
        e1 = (pts_q[1][0]-pts_q[0][0], pts_q[1][1]-pts_q[0][1], pts_q[1][2]-pts_q[0][2])
        e2 = (pts_q[2][0]-pts_q[0][0], pts_q[2][1]-pts_q[0][1], pts_q[2][2]-pts_q[0][2])
        fn = (e1[1]*e2[2]-e1[2]*e2[1], e1[2]*e2[0]-e1[0]*e2[2], e1[0]*e2[1]-e1[1]*e2[0])
        # outward front normal (-cc, 0, -sc_) -> local (-cc, 0, +sc_) since local y = -z_world! wait: ly = -wz
        if fn[0]*(-cc) + fn[1]*(sc_) < 0.0:
            pts_q = [pts_q[1], pts_q[0], pts_q[3], pts_q[2]]
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts_q], tram_num_key,
                         uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
    if route_roundel_key:
        # Circular white/amber Route '1' front nose roundel to the left of fleet number 631
        qf_x2 = xcab - cc * 0.562
        qf_z2 = zcab - sc_ * 0.562
        r0 = (qf_x2 + sc_ * 0.62, gyc + 1.42, qf_z2 - cc * 0.62)
        r1 = (qf_x2 - sc_ * 0.22, gyc + 1.42, qf_z2 + cc * 0.22)
        r2 = (qf_x2 - sc_ * 0.22, gyc + 1.82, qf_z2 + cc * 0.22)
        r3 = (qf_x2 + sc_ * 0.62, gyc + 1.82, qf_z2 - cc * 0.62)
        pts_r = [sc.to_local(*p) for p in (r0, r1, r2, r3)]
        e1 = (pts_r[1][0]-pts_r[0][0], pts_r[1][1]-pts_r[0][1], pts_r[1][2]-pts_r[0][2])
        e2 = (pts_r[2][0]-pts_r[0][0], pts_r[2][1]-pts_r[0][1], pts_r[2][2]-pts_r[0][2])
        fn = (e1[1]*e2[2]-e1[2]*e2[1], e1[2]*e2[0]-e1[0]*e2[2], e1[0]*e2[1]-e1[1]*e2[0])
        if fn[0]*(-cc) + fn[1]*(sc_) < 0.0:
            pts_r = [pts_r[1], pts_r[0], pts_r[3], pts_r[2]]
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts_r], route_roundel_key,
                         uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
    if sign_key:
        # emissive amber LED matrix sign face (thin quad at front, facing forward)
        p_left = (fx - cc * 0.22 - sc_ * 0.90, gyc + 3.50, fz - sc_ * 0.22 + cc * 0.90)
        p_right = (fx - cc * 0.22 + sc_ * 0.90, gyc + 3.50, fz - sc_ * 0.22 - cc * 0.90)
        p_top_l = (p_left[0], gyc + 3.32, p_left[2]); p_top_r = (p_right[0], gyc + 3.32, p_right[2])
        p_bot_l = (p_left[0], gyc + 3.02, p_left[2]); p_bot_r = (p_right[0], gyc + 3.02, p_right[2])
        pts_l = [sc.to_local(*p) for p in (p_top_l, p_top_r, p_bot_r, p_bot_l)]
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts_l], sign_key,
                         uvs=[(0.0, 1.0), (1.0, 1.0), (1.0, 0.0), (0.0, 0.0)], smooth=False)
    # headlights + blue/white bumper skirt + coupler
    for side in (-1.0, 1.0):
        hx = fx - cc * 0.02 - sc_ * side * 0.78; hz = fz - sc_ * 0.02 + cc * side * 0.78
        _add_box_local_rot(sc, hx, gyc + 1.72, hz, 0.12, 0.24, 0.46, yawcab, "SpaWhiteTrimDE")
        _add_box_local_rot(sc, hx, gyc + 1.28, hz, 0.14, 0.20, 0.26, yawcab, "TactilePavingDE")
    _add_box_local_rot(sc, fx - cc * 0.08, gyc + 0.98, fz - sc_ * 0.08, 0.30, 0.34, 2.38, yawcab, "KvgUnderframeDE")
    _add_box_local_rot(sc, fx - cc * 0.22, gyc + 0.70, fz - sc_ * 0.22, 0.42, 0.16, 0.28, yawcab, "KvgUnderframeDE")
    # Rear end red tail lights (rear module ends at s_rear)
    xr, zr, yawr = _rail_point_at(s_rear - 0.05, path, cum)
    gyr = sc.ground_y(xr, zr)
    cr, sr = math.cos(yawr), math.sin(yawr)
    _add_box_local_rot(sc, xr, gyr + 2.62, zr, 0.12, 1.18, 1.94, yawr, "THA7WindowAtlasDE", uv_scale=0.4)
    # Cycle 7: rear cab LED destination panel, center mullion & route roundel beside fleet number
    _add_box_local_rot(sc, xr + cr * 0.02, gyr + 3.45, zr + sr * 0.02, 0.34, 0.36, 1.96, yawr, "KvgDarkTrimDE")
    _add_box_local_rot(sc, xr + cr * 0.06, gyr + 2.62, zr + sr * 0.06, 0.075, 1.24, 0.085, yawr, "KvgDarkTrimDE")
    if sign_key:
        rx_q = xr + cr * 0.205
        rz_q = zr + sr * 0.205
        # right vector for a viewer looking at the rear (+cr,+sr normal) is (sr, -cr)
        _add_radial_quad(sc, rx_q, gyr + 3.45, rz_q, sr, -cr, cr, sr, 0.88, 0.15, sign_key)
    if route_roundel_key:
        rx_r = xr + cr * 0.085
        rz_r = zr + sr * 0.085
        _add_radial_quad(sc, rx_r + sr * 0.55, gyr + 2.02, rz_r - cr * 0.55, sr, -cr, cr, sr, 0.22, 0.22, route_roundel_key)
    if tram_num_key:
        _add_radial_quad(sc, xr + cr * 0.085 - sr * 0.28, gyr + 2.02, zr + sr * 0.085 + cr * 0.28, sr, -cr, cr, sr, 0.32, 0.20, tram_num_key)
    for side in (-1.0, 1.0):
        tx = xr + cr * 0.04 - sr * side * 0.82; tz = zr + sr * 0.04 + cr * side * 0.82
        _add_box_local_rot(sc, tx, gyr + 1.35, tz, 0.12, 0.26, 0.50, yawr, "FlowerRedDE")
        _add_box_local_rot(sc, tx + cr * 0.025, gyr + 2.62, tz + sr * 0.025, 0.06, 0.30, 0.32, yawr, "FlowerRedDE")
    # Diamond pantograph on middle module roof contacting contact wire at y ~ 237.3 (ground 231.5 + 5.85)
    xp, zp, yawp = _rail_point_at(s_front + 13.75, path, cum)
    gyp = sc.ground_y(xp, zp)
    cp, sp = math.cos(yawp), math.sin(yawp)
    p_base = gyp + 3.68
    p_wire = gyp + 5.86
    # True 3D single-arm / diamond articulated pantograph with diagonal steel linkage bars meeting contact wire at 5.86m
    # 4 ceramic base insulators & roof-mounted frame rails
    for su_ins in (-1.0, 1.0):
        for sv_ins in (-0.56, 0.56):
            ins_x = xp + cp * su_ins * 0.68 - sp * sv_ins
            ins_z = zp + sp * su_ins * 0.68 + cp * sv_ins
            _add_cyl_world(sc, ins_x, ins_z, gyp + 3.56, p_base + 0.14, 0.068, "SpaWhiteTrimDE", segs=6)
    # Base transverse frame & lower diamond apex knee
    _add_box_local_rot(sc, xp, p_base + 0.12, zp, 1.85, 0.10, 0.14, yawp, "GalvSteelDE")
    _add_box_local_rot(sc, xp, p_base + 0.12, zp, 0.22, 0.12, 1.42, yawp, "GalvSteelDE")
    y_knee = p_base + 0.64 + (p_wire - p_base - 0.64) * 0.46
    y_mast_top = p_wire - 0.16
    ctrl_x = xp + cp * 0.14; ctrl_z = zp + sp * 0.14
    # Lower diagonal linkage bars from base frame ends up to mid-upper diamond knee (true 3D beams!)
    for su_arm in (-1.0, 1.0):
        a0 = (xp + cp * su_arm * 0.78, p_base + 0.14, zp + sp * su_arm * 0.78)
        a1 = (ctrl_x, y_knee, ctrl_z)
        _add_beam_world3d(sc, a0, a1, 0.065, 0.075, "GalvSteelDE")
        # Cross-tie brace between diamond arms
        a2 = (xp - cp * su_arm * 0.50, y_mast_top - 0.20, zp - sp * su_arm * 0.50)
        _add_beam_world3d(sc, a1, a2, 0.058, 0.068, "GalvSteelDE")
        # Side stabilizer guide rod
        b0 = (xp + cp * su_arm * 0.45, p_base + 0.20, zp + sp * su_arm * 0.45)
        b1 = (xp + cp * su_arm * 0.62, y_mast_top - 0.10, zp + sp * su_arm * 0.62)
        _add_beam_world3d(sc, b0, b1, 0.036, 0.036, "DarkMetalFrameDE")
    # Central vertical mast head + spring box + twin carbon contact collector strips pressing on overhead wire
    _add_box_local_rot(sc, ctrl_x, 0.5 * (y_knee + y_mast_top), ctrl_z, 0.11, y_mast_top - y_knee, 0.11, yawp, "GalvSteelDE")
    _add_box_local_rot(sc, ctrl_x, y_mast_top - 0.02, ctrl_z, 0.24, 0.14, 0.34, yawp, "DarkMetalFrameDE")
    # Twin collector bow horns at wire height (centered on contact wire)
    _add_box_local_rot(sc, xp, p_wire - 0.045, zp, 0.12, 0.075, 1.76, yawp, "GalvSteelDE")
    _add_box_local_rot(sc, xp, p_wire - 0.105, zp, 0.08, 0.062, 1.52, yawp, "CatenaryWireDE")
    # Subtle outward-curving carbon collector strip bar
    _add_box_local_rot(sc, xp, p_wire - 0.045, zp, 0.28, 0.06, 1.52, yawp, "DarkMetalFrameDE")


def _add_tram_stop_markers_and_dfi(sc: MapScene, plat1_c: list[tuple[float, float]], plat2_c: list[tuple[float, float]]) -> None:
    """Stop ref markers '1' and '2' signs, amber LED departure board (DFI), platform clock with dark hands."""
    # DFI departure board on ref-1 west platform near shelter (z~-7018), amber LED glyph texture
    try:
        dfi_key = sc.mat_bank.make_shop_sign_tex("1  Wilhelmshoehe    3 min", bg_rgb=(12, 12, 14), fg_rgb=(255, 178, 38))
    except Exception:
        dfi_key = None
    def _plat_pt(pts_src: list[tuple[float, float]], z: float, off_w: float) -> tuple[float, float]:
        # pts_src are rail-centerline (x,z); offset west (off_w<0) or east (off_w>0)
        x_c, z_c = _interp_rail_xz(z)
        return (x_c + off_w, z_c)
    # Ref-1 platform at x rail-1.80: put DFI post near its centre at z -7021.5
    p1x, p1z = _plat_pt(plat1_c, -7021.0, -1.80)
    gy1 = sc.ground_y(p1x, p1z) + 0.36
    _add_cyl_world(sc, p1x, p1z, gy1 - 0.5, gy1 + 3.0, 0.065, "CatenaryMastDE", segs=8)
    _add_box_local_rot(sc, p1x, gy1 + 2.82, p1z, 1.46, 0.58, 0.13, math.radians(64.0), "CatenaryMastDE")
    if dfi_key:
        # thin illuminated panel with UKW departure text on both faces
        yawd = math.radians(64.0)
        ndx, ndz = math.sin(yawd), -math.cos(yawd)
        tx, tz = math.cos(yawd), math.sin(yawd)
        for face_s in (0.075, -0.075):
            px = p1x + ndx * face_s; pz = p1z + ndz * face_s
            pa = (px - tx * 0.66, gy1 + 2.88, pz - tz * 0.66)
            pb = (px + tx * 0.66, gy1 + 2.88, pz + tz * 0.66)
            pc = (px + tx * 0.66, gy1 + 2.56, pz + tz * 0.66)
            pd = (px - tx * 0.66, gy1 + 2.56, pz - tz * 0.56 - 0.1)
            pd = (px - tx * 0.66, gy1 + 2.56, pz - tz * 0.66)
            pts_ = [sc.to_local(*p) for p in (pa, pb, pc, pd)]
            sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts_], dfi_key,
                             uvs=[(0, 1), (1, 1), (1, 0), (0, 0)], smooth=False)
    # Stop number square signs '1' and '2' on slim posts at platform ends
    def _stop_sign(z: float, off_w: float, label: str, bh_y_off: float = 2.55) -> None:
        sx_, sz_ = _plat_pt(plat1_c, z, off_w)
        gy_ = sc.ground_y(sx_, sz_) + 0.34
        try:
            k = sc.mat_bank.make_shop_sign_tex(label, bg_rgb=(12, 42, 92), fg_rgb=(248, 250, 252))
        except Exception:
            k = None
        _add_cyl_world(sc, sx_, sz_, gy_ - 0.45, gy_ + bh_y_off + 0.25, 0.045, "CatenaryMastDE", segs=6)
        _add_box_local_rot(sc, sx_, gy_ + bh_y_off, sz_, 0.44, 0.44, 0.07, math.radians(64.0), "StationNameBlueDE")
        if k:
            yawd = math.radians(64.0); ndx, ndz = math.sin(yawd), -math.cos(yawd); tx_, tz_ = math.cos(yawd), math.sin(yawd)
            for face_s in (0.045, -0.045):
                px = sx_ + ndx * face_s; pz = sz_ + ndz * face_s
                pa = (px - tx_ * 0.20, gy_ + bh_y_off + 0.20, pz - tz_ * 0.20)
                pb = (px + tx_ * 0.20, gy_ + bh_y_off + 0.20, pz + tz_ * 0.20)
                pc = (px + tx_ * 0.20, gy_ + bh_y_off - 0.20, pz + tz_ * 0.20)
                pd = (px - tx_ * 0.20, gy_ + bh_y_off - 0.20, pz - tz_ * 0.20)
                pts_ = [sc.to_local(*p) for p in (pa, pb, pc, pd)]
                sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts_], k, uvs=[(0, 1), (1, 1), (1, 0), (0, 0)], smooth=False)
    _stop_sign(-7040.0, -1.80, "1", 2.65)
    _stop_sign(-7006.0, -1.80, "1", 2.65)
    _stop_sign(-7036.5, 1.85, "2", 2.55)
    # Platform double-faced clock on post beside DFI (white dial + black hour/minute hands)
    cx_c, cz_c = _plat_pt(plat1_c, -7015.5, -1.85)
    gyc = sc.ground_y(cx_c, cz_c) + 0.34
    _add_cyl_world(sc, cx_c, cz_c, gyc - 0.5, gyc + 3.05, 0.055, "CatenaryMastDE", segs=8)
    for face_s in (0.055, -0.055):
        _add_box_local_rot(sc, cx_c, gyc + 2.78, cz_c + face_s, 0.02, 0.50, 0.50, math.radians(64.0), "SpaWhiteTrimDE")
    # clock hands: hour + minute dark bars on both faces
    yawd = math.radians(64.0); ndx, ndz = math.sin(yawd), -math.cos(yawd)
    for face_s in (0.075, -0.075):
        px = cx_c + ndx * face_s; pz = cz_c + ndz * face_s
        # minute hand pointing roughly 10 past (up-right-ish), hour hand pointing between 10 & 11
        _add_box_local_rot(sc, px, gyc + 2.80, pz, 0.035, 0.24, 0.035, 0.0, "KvgUnderframeDE")
        _add_box_local_rot(sc, px + 0.07, gyc + 2.76, pz, 0.18, 0.035, 0.035, 0.0, "KvgUnderframeDE")


def _add_tram_terminus(sc: MapScene) -> None:
    """Cycle 4 accurate open-air Wilhelmshoehe (Park) tram terminus matching real photos & OSM:
    2 narrow platforms (ref-1 west 1.35 m wide, ref-2 east 1.5 m wide between track & siding),
    NO glass hall canopy (open sky + catenary wires), modest glass shelter only, blue KVG tram,
    tennis court terraces, DFI/clock/stop signs, benches, NVV pylons, bike racks."""
    # 1) Accurate narrow platforms following the real rail curve offset west/east
    plat1_pts = []
    plat2_pts = []
    for z in range(-7045, -6994, 3):
        rx, _ = _interp_rail_xz(float(z))
        plat1_pts.append((rx - 1.80, float(z)))
        if z >= -7044:
            plat2_pts.append((rx + 1.85, float(z)))
    # Cycle 10: step 2.4 -> 3.0 on these 1.4 m ribbons frees ~3000 raw verts for rail-jack/sleeper pile under 3.10 MiB
    n_p1 = _add_platform_strip(sc, plat1_pts, width=1.34, step=3.0, name="ref1_west_plat")
    n_p2 = _add_platform_strip(sc, plat2_pts, width=1.46, step=3.0, name="ref2_east_plat")
    print(f"  [KS-021] terminus platforms segments: ref1={n_p1} ref2={n_p2}")

    # 2) Only a modest glass shelter on ref-1 platform (no giant continuous canopy)
    _add_safe_shelter(sc, _interp_rail_xz(-7026.0)[0] - 1.82, -7026.0, yaw_deg=78.0, bays=1)
    # historic cast-iron park lamp + bench on ref-1 platform
    _add_safe_bench(sc, _interp_rail_xz(-7038.0)[0] - 1.82, -7038.0, yaw_deg=78.0, pad=0.45)

    # 3) Stop ref markers "1"/"2" + DFI board + clock
    _add_tram_stop_markers_and_dfi(sc, plat1_pts, plat2_pts)

    # 4) Small paved tram square / cobble forecourt apron in front of the single 1898 Besucherzentrum east side
    #    (clear of tracks & tennis courts; sits on the upper terrace y 231.5..232.0)
    _add_terrain_slab(sc, 1517.5, 1523.4, -7011.8, -6995.2, "cobble_cool_de", mat_side="granite_de", top_off=0.15, skirt=0.65, grid_n=2)
    # Forecourt steps down from old station east portal to ref-1 platform (3 broad stone steps)
    for st in range(3):
        _add_box_world_m(sc, 1520.6 + st * 0.48, 1521.6 + st * 0.48, 231.55 + 0.02 * st, 231.72 + 0.02 * st,
                         -7005.5, -6997.0, "SpaSandstoneDE", uv_scale=0.4)
    # small west pocket cobble apron near bus stop (kept clear)
    _add_terrain_slab(sc, 1503.2, 1508.4, -7040.5, -7012.0, "cobble_cool_de", mat_side="granite_de", top_off=0.14, skirt=0.65, grid_n=2)

    # 4b) Single authentic 1898 Besucherzentrum / Altes Stationsgebaeude is added by _add_besucherzentrum()
    # 4c) "Wilhelmshoehe (Park)" name boards on ref-1 platform + station fascia
    try:
        name_board_key = sc.mat_bank.make_shop_sign_tex("Wilhelmshoehe (Park)", bg_rgb=(14, 42, 88), fg_rgb=(246, 250, 252))
    except Exception:
        name_board_key = None
    if name_board_key:
        gy_nb1 = sc.ground_y(*_interp_rail_xz(-7033.0)) + 0.34
        _add_sign_board(sc, _interp_rail_xz(-7033.0)[0] - 1.82, gy_nb1, -7033.0, width=2.8, height=0.46, heading_deg=90.0,
                        sign_key=name_board_key, backing_mat="StationNameBlueDE", post_h=2.65, two_sided=True)
        gy_nb2 = sc.ground_y(*_interp_rail_xz(-7001.0)) + 0.34
        _add_sign_board(sc, _interp_rail_xz(-7001.0)[0] - 1.82, gy_nb2, -7001.0, width=2.8, height=0.46, heading_deg=90.0,
                        sign_key=name_board_key, backing_mat="StationNameBlueDE", post_h=2.65, two_sided=True)

    # 4d) Bike-and-ride rack row + parked bikes on cobble forecourt pocket (clear x~1519.2, z -7010..-7003)
    _add_bike_rack_row(sc, 1519.0, -7010.0, n=4, dx=0.0, dz=1.85, yaw_rad=math.pi * 0.5)

    # 4e) Historic sandstone boundary / kilometre marker obelisks at tram loop entries
    _add_stone_marker_post(sc, 1521.5, -7051.5, yaw_deg=35.0)
    _add_stone_marker_post(sc, 1541.5, -6968.0, yaw_deg=-25.0)

    # 4f) Bus-bay edge & end markings on flat Wilhelmshoeher Allee bus bay
    n_bus_m = _add_bus_bay_markings(sc)
    print(f"  [KS-021] bus-bay markings placed: {n_bus_m}")

    # 5) Platform furniture: 2 KVG stop masts (H signs), 2 NVV pylons, 2 benches, 1 small shelter on ref-2
    _add_safe_shelter(sc, _interp_rail_xz(-7003.5)[0] + 1.85, -7003.5, yaw_deg=68.0, bays=1)
    _add_safe_pylon(sc, _interp_rail_xz(-7042.0)[0] - 1.85, -7042.0, yaw_deg=90.0)
    _add_safe_pylon(sc, _interp_rail_xz(-6996.5)[0] + 1.85, -6996.5, yaw_deg=270.0)
    _add_safe_pylon(sc, 1514.0, -7046.0, yaw_deg=90.0)
    for bx, bz, byaw in ((_interp_rail_xz(-7018.0)[0] - 1.82, -7018.0, 80.0),
                         (_interp_rail_xz(-6998.0)[0] + 1.85, -6998.0, 260.0),
                         (1519.8, -6996.0, 0.0)):
        _add_safe_bench(sc, bx, bz, byaw, pad=0.45)
    for mx, mz in ((_interp_rail_xz(-7044.0)[0] - 1.92, -7044.0), (1539.2, -6970.0)):
        sp = _safe_spot(sc, mx, mz, pad=0.45)
        if sp is not None:
            gy = sc.ground_y(sp[0], sp[1])
            _add_cyl_world(sc, sp[0], sp[1], gy - 0.35, gy + 3.45, 0.06, "CatenaryMastDE", segs=6)
            _add_box_local_rot(sc, sp[0], gy + 3.28, sp[1], 0.56, 0.56, 0.08, 0.0, "TactilePavingDE")
            _add_box_local_rot(sc, sp[0], gy + 3.28, sp[1], 0.30, 0.14, 0.10, 0.0, "CatenaryMastDE")
            _add_box_local_rot(sc, sp[0], gy + 3.42, sp[1], 0.14, 0.30, 0.10, 0.0, "CatenaryMastDE")

    # 6) Iconic blue KVG Line 1 articulated tram parked along the curved loop track
    _add_kvg_tram(sc)

    # 7) Catenary masts + overhead contact wires along exact FSB tram rail centerline
    track_pts = [(1516.6, -7045.5), (1518.9, -7034.6), (1521.1, -7023.6), (1523.6, -7012.7), (1526.1, -7001.7),
                 (1528.6, -6990.8), (1531.6, -6977.5), (1537.5, -6967.1), (1547.4, -6955.9), (1560.0, -6948.5),
                 (1590.0, -6945.5), (1640.0, -6939.5), (1700.0, -6934.5), (1760.0, -6931.0), (1820.0, -6931.5)]
    _add_catenary_wire_path(sc, track_pts, height=5.85)
    _add_catenary_wire_path(sc, [(p[0] - 0.9, p[1]) for p in track_pts[:8]], height=5.88)
    _add_rm_zebra(sc, (1503.5, -7024.5), (1545.5, -7018.5), width=3.0, n_stripes=10)
    masts = [
        (1508.0, -7032.0, 0.0), (1508.5, -7006.0, 0.0), (1513.0, -6978.0, 0.0),
        (1540.5, -7042.0, 180.0), (1539.5, -7016.0, 180.0), (1543.8, -6992.0, 180.0),
        (1568.0, -6958.0, 200.0), (1612.0, -6948.0, 200.0), (1660.0, -6943.0, 200.0),
        (1712.0, -6938.0, 200.0), (1762.0, -6936.0, 200.0), (1812.0, -6936.0, 200.0),
    ]
    mast_pts = []
    for mx, mz, myaw in masts:
        mt = _add_catenary_mast(sc, mx, mz, arm_yaw_deg=myaw, height=8.8, arm_len=4.0)
        if mt is not None:
            mast_pts.append(mt)
    for i in range(len(mast_pts) - 1):
        a = mast_pts[i]; b = mast_pts[i + 1]
        if abs(a[0] - b[0]) < 1.0 or math.hypot(b[0] - a[0], b[2] - a[2]) < 140.0:
            la = sc.to_local(*a); lb = sc.to_local(*b)
            w = 0.028
            sc.mesh.add_quad_auto_uv(
                (la[0] - w, la[1], la[2]), (la[0] + w, la[1], la[2]),
                (lb[0] + w, lb[1], lb[2]), (lb[0] - w, lb[1], lb[2]), "CatenaryWireDE",
            )

    # 8) REAL TSG Wilhelmshoehe clay tennis courts on the DOP orange rectangles (replaces fake 2nd pavilion)
    _add_tennis_courts(sc)

    # 9) Park gate square landscape: terraced lawns, gravel paths, flower beds, trees, benches, hedges
    # Cycle 8: coarsen lawn cells slightly to fund flat-wagon/tool-cart detail within 3.23 MiB
    n_pl1 = _add_terrain_lawn_patch(sc, 1582.0, 1648.0, -7068.0, -6988.0, mat="grass", cell=5.8, lift=0.08, max_cells=70)
    n_pl2 = _add_terrain_lawn_patch(sc, 1600.0, 1720.0, -7094.0, -7020.0, mat="grass", cell=6.8, lift=0.08, max_cells=85)
    n_pl3 = _add_terrain_lawn_patch(sc, 1496.0, 1536.0, -7096.0, -7046.0, mat="grass", cell=5.8, lift=0.07, max_cells=28)
    n_pl4 = _add_terrain_lawn_patch(sc, 1504.0, 1534.0, -6992.0, -6974.0, mat="grass", cell=5.0, lift=0.07, max_cells=16)
    # Winding gravel footpaths in the park (clear of courts)
    n_gp1 = _add_gravel_path(sc, [(1582.0, -7004.0), (1592.0, -6998.0), (1615.0, -6992.0), (1648.0, -6978.0), (1688.0, -6962.0)], width=1.9)
    n_gp2 = _add_gravel_path(sc, [(1598.0, -7058.0), (1635.0, -7042.0), (1672.0, -7024.0), (1705.0, -7004.0)], width=1.7)
    n_gp3 = _add_gravel_path(sc, [(1586.0, -7074.0), (1612.0, -7084.0), (1648.0, -7088.0)], width=1.6)
    n_gp4 = _add_gravel_path(sc, [(1506.0, -7086.0), (1516.0, -7078.0), (1522.0, -7066.0)], width=1.5)
    # trees along the park edge (clear of the new clay courts; no trees inside courts or rail corridor)
    tree_list = [
        (1582.0, -7018.0, "linden", 1.18), (1578.0, -6992.0, "oak", 1.25),
        (1588.0, -7012.0, "linden", 1.10), (1605.0, -6998.0, "oak", 1.20),
        (1625.0, -6988.0, "linden", 1.12), (1645.0, -6972.0, "linden", 1.15),
        (1665.0, -6960.0, "oak", 1.28), (1685.0, -6952.0, "linden", 1.10),
        (1705.0, -6948.0, "oak", 1.22), (1725.0, -6965.0, "linden", 1.08),
        (1600.0, -7050.0, "oak", 1.20), (1635.0, -7068.0, "linden", 1.15),
        (1670.0, -7058.0, "birch", 1.10), (1700.0, -7070.0, "linden", 1.18),
        (1556.0, -7086.0, "oak", 1.24), (1590.0, -7078.0, "linden", 1.16),
        (1614.0, -7082.0, "linden", 1.12), (1575.0, -7034.0, "linden", 1.12),
        (1588.0, -6990.0, "oak", 1.16), (1548.0, -6950.0, "linden", 1.10),
        (1575.0, -6948.0, "oak", 1.12),
    ]
    placed_t: list[tuple[float, float]] = []
    for tx, tz, spc, tsc in tree_list:
        _add_safe_tree(sc, tx, tz, spc, tsc, (tx * 13.0) % 360.0, placed_t, min_sep=7.5, pad=1.2)
    for bx, bz, byaw in ((1584.0, -7002.0, 10.0), (1608.0, -7020.0, 15.0), (1612.0, -6988.0, -10.0),
                         (1652.0, -6976.0, 20.0), (1692.0, -6958.0, 10.0), (1714.0, -6950.0, 15.0)):
        _add_safe_bench(sc, bx, bz, byaw, pad=0.7)
    for px, pz, sd in ((1596.0, -7006.0, 4002), (1660.0, -6964.0, 4003), (1704.0, -6954.0, 4004)):
        _add_safe_planter(sc, px, pz, 0.0, seed=sd, pad=0.8)
    _add_flower_bed(sc, 1628.0, -6990.0, sx=2.2, sz=1.0, yaw_deg=-15.0, mat="FlowerYellowDE")
    _add_flower_bed(sc, 1672.0, -6972.0, sx=1.8, sz=1.0, yaw_deg=10.0, mat="FlowerRedDE")
    _add_compact_hedge(sc, [(1602.0, -7042.0), (1614.0, -7036.0)], height=1.08, width=0.80, seed=4203)
    _add_compact_hedge(sc, [(1672.0, -6980.0), (1684.0, -6975.0)], height=1.05, width=0.78, seed=4204)
    # Cycle 14 budget trim: replace 3rd alpha-hedge (774 tris) with slim clipped box hedge to restore depot jq=62/320 tier
    _add_box_local_rot(sc, 1498.0, sc.ground_y(1498.0, -7063.0) + 0.54, -7063.0, 0.72, 1.04, 10.2, 0.0, "BotanicalLeafDarkDE")
    _add_flower_bed(sc, 1504.0, -6984.0, sx=1.8, sz=0.9, yaw_deg=15.0, mat="FlowerRedDE")
    _add_safe_stvo(sc, 1521.5, -7052.0, 95.0, "Z205")
    _add_safe_stvo(sc, 1541.0, -6964.0, 280.0, "Z101")
    _add_safe_stvo(sc, 1572.0, -6988.0, 90.0, "Z205")
    _add_safe_lamp_row(sc, [(1565.0, -7020.0), (1600.0, -7010.0), (1645.0, -6982.0), (1690.0, -6968.0)], spacing=36.0, height=7.2)

    # 10) Smooth granite curb ribbons along flat 2-pt road edges (guard_asphalt=True, step <= 0.04m)
    sc.add_curb_ribbon([(1505.0, -6970.5), (1502.5, -6978.5)], curb_h=0.12, width=0.18, skirt_depth=0.26, style="granite_de", guard_asphalt=True)
    sc.add_curb_ribbon([(1502.8, -6980.0), (1499.8, -6990.0)], curb_h=0.12, width=0.18, skirt_depth=0.26, style="granite_de", guard_asphalt=True)
    # 11) Safe flat-road zebra crossing across flat road 80551 near Besucherzentrum
    sc.add_crosswalk((1494.2, -6986.6), (1505.4, -6982.8), width=3.0, style="zebra")


# ==============================================================================
# HERO 4: Hessischer Rundfunk Studio & Gutshof + 43 m broadcast mast
# ==============================================================================

def _add_hr_studio_bespoke(sc: MapScene, bld_ui: dict) -> None:
    poly_raw = [(float(p[0]), float(p[1])) for p in bld_ui["polygon_world"]]
    if len(poly_raw) > 3 and math.hypot(poly_raw[0][0] - poly_raw[-1][0], poly_raw[0][1] - poly_raw[-1][1]) < 0.2:
        poly_raw = poly_raw[:-1]
    poly = _shrink_poly_clear(sc, poly_raw, pad=0.35)
    if poly is None:
        return
    gs = [sc.ground_y(px, pz) for px, pz in poly]
    g_min = min(gs)
    bh = sc.add_building(
        poly, floors=2, floor_h=3.65, roof="flat",
        roof_mat="roof_slate_de", wall_mat="plaster_grey_de",
        plinth_h=0.75, mask=False, collider=False, name="hr_studio_kassel",
    )
    y_p, y_e = bh.plinth_top_y, bh.eave_y
    # Low-slung 1960s/70s broadcast ensemble: brick spandrel walls + continuous horizontal ribbon glazing
    for ei in range(bh.n_edges):
        fr = bh.faces[str(ei)]
        L = float(fr["L"])
        if L < 4.0:
            continue
        for fl in range(2):
            yb = y_p + 0.65 + fl * 3.65
            yt = min(y_e - 0.25, yb + 1.95)
            _emit_quad(sc, fr, 0.50, L - 0.50, yb, yt, 0.05, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
            # brick spandrel band above windows
            _emit_quad(sc, fr, 0.30, L - 0.30, yt + 0.05, min(y_e - 0.05, yt + 0.72), 0.08, "brick_red_de")
        n_pier = max(2, int(round(L / 7.0)))
        for pi_ in range(n_pier + 1):
            u = min(L - 0.25, max(0.25, pi_ * (L / n_pier)))
            _emit_quad(sc, fr, u - 0.34, u + 0.34, y_p, y_e - 0.1, 0.095, "DepotConcreteDE")
        _emit_quad(sc, fr, 0.0, L, y_e - 0.28, y_e + 0.36, 0.13, "brick_red_de")
    roof_y = y_e + 0.55
    cx = sum(p[0] for p in poly) / len(poly)
    cz = sum(p[1] for p in poly) / len(poly)
    # Cycle 4: pale grey-green gravel/mod-bitumen roof membrane over dark flat deck + skylight rows
    _add_flat_roof_cap(sc, poly, y_e, "FlatRoofGreenDE", inset=0.38, lift=0.06)
    _add_roof_skylights(sc, cx + 2.0, cz - 1.0, 18.0, 11.0, 0.0, roof_y - 0.02, rows=3, cols=5, pitch_x=6.2, pitch_z=5.0, w=2.8, d=1.15)
    _add_box_local_rot(sc, cx + 4.0, roof_y + 0.85, cz - 2.0, 12.0, 1.75, 7.0, 0.0, "KlinikGreyDE")
    _add_box_local_rot(sc, cx - 8.0, roof_y + 0.75, cz + 3.0, 8.0, 1.55, 5.5, 0.0, "KlinikGreyDE")
    # Rooftop broadcast antennae array (3 vertical masts + dipole bars)
    for ox_, oz_, h_ant in ((-6.0, -1.0, 8.5), (2.5, 2.0, 11.5), (9.0, -3.5, 7.0)):
        _add_cyl_world(sc, cx + ox_, cz + oz_, roof_y - 0.2, roof_y + h_ant, 0.12, "GalvSteelDE", segs=6)
        _add_cyl_world(sc, cx + ox_, cz + oz_, roof_y + h_ant - 1.8, roof_y + h_ant, 0.05, "MastRedWhiteDE", segs=6)
        for dy_d in (-2.6, -1.4, -0.4):
            _add_box_local_rot(sc, cx + ox_, roof_y + h_ant + dy_d, cz + oz_, 0.08, 0.08, 1.35, 0.0, "GalvSteelDE")
    # Cycle 7: 3 rooftop parabolic satellite / microwave dishes aimed across Kassel broadcast links
    # (all offsets verified strictly inside the irregular HR Studio roof footprint with >= 7 m parapet margin)
    for ox_d, oz_d, dx_d, dz_d, rad_d, ped_d in (
        (12.3, 10.3, 0.75, 0.66, 1.05, 1.30),
        (-20.7, -1.7, 0.90, 0.43, 0.86, 1.15),
        (6.3, 16.3, 0.62, -0.78, 0.92, 1.20),
    ):
        _add_satellite_dish(sc, cx + ox_d, roof_y - 0.02, cz + oz_d, dx_d, dz_d, radius=rad_d, pedestal_h=ped_d)
    # Low concrete broadcast annex/generator wing on north-east side of HR courtyard
    # (use real annex LoD2 shells handled by generic pass; add HR perimeter fence along south edge)
    for fx in range(1862, 1890, 4):
        gy_f = sc.ground_y(fx, -6648.8)
        _add_box_world_m(sc, fx - 0.07, fx + 0.07, gy_f - 0.3, gy_f + 1.75, -6648.9, -6648.65, "CatenaryMastDE")
    _add_box_world_m(sc, 1861.5, 1889.5, sc.ground_y(1876.0, -6648.8) + 1.55, sc.ground_y(1876.0, -6648.8) + 1.70, -6648.9, -6648.67, "CatenaryMastDE")
    # HR parking bays with cars on clear south pad [1862,1888] x [-6656,-6648]
    for ci, (cx_c, col) in enumerate(((1866.0, (165, 168, 172)), (1871.0, (48, 62, 88)), (1876.0, (188, 190, 192)), (1881.0, (112, 30, 30)))):
        gy_p = sc.ground_y(cx_c, -6651.5)
        try:
            sc.add_parked_car((cx_c, -6651.5), math.radians(90.0), style="sedan", color=col, base_y_override=gy_p)
        except Exception:
            pass
    # HR sign
    try:
        sign_key = sc.mat_bank.make_shop_sign_tex("HESSISCHER RUNDFUNK", bg_rgb=(24, 40, 68), fg_rgb=(246, 248, 252))
        _emit_quad(sc, bh.faces["0"], 2.0, 13.0, y_p + 3.35, y_p + 4.05, 0.12, sign_key, uv_rect=(0.0, 0.0, 1.0, 1.0))
    except Exception:
        pass


def _add_gutshof_bespoke(sc: MapScene, bld_g: dict) -> None:
    poly_raw = [(float(p[0]), float(p[1])) for p in bld_g["polygon_world"]]
    if len(poly_raw) > 3 and math.hypot(poly_raw[0][0] - poly_raw[-1][0], poly_raw[0][1] - poly_raw[-1][1]) < 0.2:
        poly_raw = poly_raw[:-1]
    poly = _shrink_poly_clear(sc, poly_raw, pad=0.35) or poly_raw
    bh = sc.add_building(
        poly, floors=3, floor_h=3.55, roof="gable",
        roof_mat="roof_clay_de", wall_mat="plaster_warm_de",
        plinth_h=0.85, mask=False, collider=False, name="restaurant_gutshof",
    )
    y_p, y_e = bh.plinth_top_y, bh.eave_y
    for ei in range(bh.n_edges):
        fr = bh.faces[str(ei)]
        L = float(fr["L"])
        if L < 3.5:
            continue
        # rusticated sandstone ground floor with arched-window rhythm
        _emit_quad(sc, fr, 0.0, L, y_p, y_p + 3.05, 0.05, "stone_wall_de")
        bays = max(2, min(8, int(round(L / 3.6))))
        bw = L / float(bays)
        for bi in range(bays):
            uc = (bi + 0.5) * bw
            # timber-framed upper windows
            for fl in (1, 2):
                yb = y_p + fl * 3.55 + 0.95
                yt = yb + 1.55
                if yt > y_e - 0.2:
                    yt = y_e - 0.2
                _emit_quad(sc, fr, uc - 0.62, uc + 0.62, yb, yt, 0.04, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
                _emit_quad(sc, fr, uc - 0.035, uc + 0.035, yb, yt, 0.05, "TimberDarkDE")
                _emit_quad(sc, fr, uc - 0.70, uc + 0.70, yb - 0.10, yb - 0.01, 0.095, "SandstoneTrimDE")
                _emit_quad(sc, fr, uc - 0.70, uc + 0.70, yt + 0.02, yt + 0.20, 0.09, "TimberDarkDE")
            # ground-floor timber mullioned restaurant doors/windows
            if bi in (1, bays - 2):
                _emit_quad(sc, fr, uc - 0.65, uc + 0.65, y_p + 0.30, y_p + 2.55, 0.055, "TimberDarkDE")
                _emit_quad(sc, fr, uc - 0.50, uc + 0.50, y_p + 0.45, y_p + 2.35, 0.065, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
            else:
                _emit_quad(sc, fr, uc - 0.68, uc + 0.68, y_p + 0.95, y_p + 2.40, 0.05, "TimberDarkDE")
                _emit_quad(sc, fr, uc - 0.58, uc + 0.58, y_p + 1.05, y_p + 2.30, 0.06, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
                _emit_quad(sc, fr, uc - 0.035, uc + 0.035, y_p + 1.05, y_p + 2.30, 0.07, "TimberDarkDE")
        _emit_quad(sc, fr, 0.0, L, y_e - 0.36, y_e - 0.05, 0.11, "TimberDarkDE")
    try:
        sign_key = sc.mat_bank.make_shop_sign_tex("GUTSHOF", bg_rgb=(72, 34, 22), fg_rgb=(246, 238, 218))
        _emit_quad(sc, bh.faces["0"], 3.0, 13.0, y_p + 2.50, y_p + 3.20, 0.13, sign_key, uv_rect=(0.0, 0.0, 1.0, 1.0))
    except Exception:
        pass
    cx = sum(p[0] for p in poly) / len(poly)
    cz = sum(p[1] for p in poly) / len(poly)
    # Cycle 4: multi-edge gable falls back flat dark -> terracotta clay hipped/gable roof over the Gutshof body
    _add_flat_roof_cap(sc, poly, y_e, "FlatRoofWarmDE", inset=0.38, lift=0.06)
    _add_sloped_roof_pyramid(sc, cx, y_e + 0.16, cz, 17.2, 12.3, 4.3, math.radians(4.9), "roof_clay_de")
    _add_box_local_rot(sc, cx, y_e + bh.roof_h * 0.75 + 0.7, cz, 0.8, 1.5, 0.8, 0.0, "SandstoneTrimDE")
    # Courtyard wing / garden pergola on clear west courtyard [1862.5,1884] x [-6794,-6774.5]
    cy_g = sc.ground_y(1873.0, -6784.0)
    _add_box_world_m(sc, 1863.0, 1883.5, cy_g - 1.2, cy_g + 0.20, -6794.0, -6775.0, "granite_de", uv_scale=0.35)
    # beer garden timber pergola + tables
    for px_g in (1867.0, 1872.5, 1878.0):
        _add_box_world_m(sc, px_g - 0.08, px_g + 0.08, cy_g + 0.20, cy_g + 2.75, -6786.2, -6785.8, "ParkTimberDE")
        _add_box_world_m(sc, px_g - 0.08, px_g + 0.08, cy_g + 0.20, cy_g + 2.75, -6780.2, -6779.8, "ParkTimberDE")
    _add_box_world_m(sc, 1865.4, 1881.0, cy_g + 2.72, cy_g + 2.94, -6787.0, -6778.8, "ParkTimberDE")
    # Cycle 8: festoon string lanterns draped under the Gutshof pergola beams + warm light pools on courtyard paving
    for sg_i, sg_z in enumerate((-6786.55, -6782.15, -6779.35)):
        n_bulbs = 7
        for bi_l in range(n_bulbs):
            u_f = bi_l / float(n_bulbs - 1)
            bx_l = 1866.4 + u_f * 13.0
            sag = 0.22 * math.sin(math.pi * u_f)
            by_l = cy_g + 2.70 - sag
            _add_beam_world3d(sc, (bx_l - 0.14, by_l + 0.06, sg_z), (bx_l, by_l - 0.06, sg_z), 0.014, 0.014, "CatenaryWireDE")
            _add_beam_world3d(sc, (bx_l, by_l - 0.06, sg_z), (bx_l + 0.14, by_l + 0.06, sg_z), 0.014, 0.014, "CatenaryWireDE")
            _add_box_local_rot(sc, bx_l, by_l - 0.09, sg_z, 0.075, 0.12, 0.075, 0.0, "LanternAmberDE")
            _add_box_local_rot(sc, bx_l, by_l - 0.165, sg_z, 0.045, 0.03, 0.045, 0.0, "CatenaryMastDE")
    # Cycle 10: hanging flower baskets suspended from pergola beams & lantern posts around Gutshof beer garden
    for hb_x, hb_z, hb_y in ((1865.6, -6786.05, cy_g + 2.70), (1876.4, -6786.05, cy_g + 2.70),
                             (1865.6, -6780.0, cy_g + 2.70), (1876.4, -6780.0, cy_g + 2.70),
                             (1874.6, -6770.5, cy_g + 2.26), (1883.2, -6766.6, cy_g + 2.26)):
        # wrought-iron bracket arm & chain drop
        _add_cyl_world(sc, hb_x, hb_z, hb_y - 0.34, hb_y, 0.014, "CatenaryMastDE", segs=4, cap_top=False)
        _add_cyl_world(sc, hb_x, hb_z, hb_y - 0.26, hb_y - 0.02, 0.11, "WindowFlowerBoxDE", segs=6, cap_top=False)
        _add_dome_world(sc, hb_x, hb_z, hb_y - 0.30, 0.24, 0.16, "FlowerRedDE", segs=6, rings=2)
        for fi_b in range(4):
            ang_b = fi_b * math.pi * 0.5 + 0.4
            _add_dome_world(sc, hb_x + math.cos(ang_b) * 0.17, hb_z + math.sin(ang_b) * 0.17,
                            hb_y - 0.28, 0.13, 0.11, "FlowerYellowDE" if fi_b % 2 else "FlowerRedDE", segs=5, rings=2)
    # Cycle 11: 2 more hanging baskets on the historic garden wall & a timber chalkboard menu easel at the courtyard approach
    for bw_x, bw_z in ((1870.6, -6769.75), (1884.0, -6769.75)):
        bw_y = cy_g + 1.95
        _add_cyl_world(sc, bw_x, bw_z, cy_g + 0.85, bw_y, 0.03, "CatenaryMastDE", segs=5, cap_top=False)
        _add_beam_world3d(sc, (bw_x, bw_y + 0.02, bw_z), (bw_x, bw_y + 0.02, bw_z + 0.42), 0.035, 0.035, "CatenaryMastDE")
        _add_cyl_world(sc, bw_x, bw_z + 0.42, bw_y - 0.30, bw_y, 0.014, "CatenaryMastDE", segs=4, cap_top=False)
        _add_cyl_world(sc, bw_x, bw_z + 0.42, bw_y - 0.26, bw_y - 0.02, 0.11, "WindowFlowerBoxDE", segs=6, cap_top=False)
        _add_dome_world(sc, bw_x, bw_z + 0.42, bw_y - 0.30, 0.24, 0.16, "FlowerRedDE", segs=6, rings=2)
        _add_dome_world(sc, bw_x + 0.16, bw_z + 0.36, bw_y - 0.27, 0.13, 0.11, "FlowerYellowDE", segs=5, rings=2)
    # Chalkboard menu easel near Gutshof courtyard entrance (clear paved spot)
    _add_chalkboard_aframe(sc, 1877.3, -6773.4, 190.0, "GUTSHOF MENU")
    # Cycle 12: small timber beer-garden menu board on a post beside the garden wall + 3 timber planter boxes along the wall
    bm_x, bm_z = 1889.2, -6769.9
    gy_bm = min(cy_g + 0.20, sc.ground_y(bm_x, bm_z)) + 0.05
    _add_cyl_world(sc, bm_x, bm_z, gy_bm - 0.25, gy_bm + 1.18, 0.045, "ParkTimberDE", segs=6, cap_top=True)
    _add_box_local_rot(sc, bm_x, gy_bm + 1.30, bm_z, 0.62, 0.46, 0.055, 0.0, "ParkTimberDE")
    _add_box_local_rot(sc, bm_x, gy_bm + 1.30, bm_z - 0.032, 0.50, 0.34, 0.022, 0.0, "ChalkboardSlateDE")
    # 3 low timber planter boxes with flower domes along the south garden wall [1885..1895] x z=-6770.6
    for bx_p in (1885.6, 1888.9, 1892.2):
        gy_bp = min(cy_g + 0.20, sc.ground_y(bx_p, -6770.55)) + 0.05
        _add_box_local_rot(sc, bx_p, gy_bp + 0.22, -6770.55, 2.15, 0.44, 0.52, 0.0, "ParkTimberDE")
        _add_dome_world(sc, bx_p - 0.45, -6770.55, gy_bp + 0.42, 0.34, 0.20, "FlowerRedDE", segs=6, rings=2)
        _add_dome_world(sc, bx_p + 0.05, -6770.55, gy_bp + 0.44, 0.32, 0.19, "FlowerYellowDE", segs=6, rings=2)
        _add_dome_world(sc, bx_p + 0.52, -6770.55, gy_bp + 0.42, 0.30, 0.18, "FlowerRedDE", segs=6, rings=2)
    # Cycle 13: oak barrel beer tables (staved cylinders with steel hoops) with 2 round stools each in clear courtyard pocket
    for bx_o, bz_o in ((1872.8, -6775.2), (1879.2, -6775.2)):
        gy_bo = sc.ground_y(bx_o, bz_o)
        _add_cyl_world(sc, bx_o, bz_o, gy_bo - 0.04, gy_bo + 0.88, 0.42, "ParkTimberDE", segs=10, cap_top=True)
        _add_cyl_world(sc, bx_o, bz_o, gy_bo + 0.70, gy_bo + 0.92, 0.445, "ParkTimberDE", segs=10, cap_top=True)
        for ry_bh in (0.14, 0.46, 0.78):
            _add_cyl_world(sc, bx_o, bz_o, gy_bo + ry_bh - 0.035, gy_bo + ry_bh + 0.035, 0.445, "DarkMetalFrameDE", segs=10, cap_top=False)
        _add_cyl_world(sc, bx_o, bz_o, gy_bo + 0.90, gy_bo + 0.925, 0.40, "SpaWhiteTrimDE", segs=10, cap_top=True)
        for so_x, so_z in ((-0.62, 0.12), (0.62, -0.12)):
            _add_cyl_world(sc, bx_o + so_x, bz_o + so_z, gy_bo - 0.04, gy_bo + 0.46, 0.20, "TimberDarkDE", segs=8, cap_top=True)
            _add_cyl_world(sc, bx_o + so_x, bz_o + so_z, gy_bo + 0.46, gy_bo + 0.51, 0.22, "ParkTimberDE", segs=8, cap_top=True)
    # Cycle 14: 2 more oak barrel tables along courtyard passage + short timber picket fence segment by south garden wall
    for bx_o, bz_o in ((1876.0, -6791.5), (1877.6, -6791.3)):
        gy_bo = sc.ground_y(bx_o, bz_o)
        _add_cyl_world(sc, bx_o, bz_o, gy_bo - 0.04, gy_bo + 0.86, 0.38, "ParkTimberDE", segs=10, cap_top=True)
        _add_cyl_world(sc, bx_o, bz_o, gy_bo + 0.68, gy_bo + 0.90, 0.405, "ParkTimberDE", segs=10, cap_top=True)
        for ry_bh in (0.14, 0.44, 0.76):
            _add_cyl_world(sc, bx_o, bz_o, gy_bo + ry_bh - 0.032, gy_bo + ry_bh + 0.032, 0.405, "DarkMetalFrameDE", segs=10, cap_top=False)
    # short timber picket fence along garden wall east of entrance [1879.5..1885.0] z=-6772.0
    gy_pf = sc.ground_y(1882.2, -6772.0)
    for pf_i in range(8):
        pfx = 1879.8 + pf_i * 0.74
        _add_box_local_rot(sc, pfx, gy_pf + 0.46, -6772.0, 0.12, 0.92, 0.035, 0.0, "SpaWhiteTrimDE")
    for pfy in (0.26, 0.68):
        _add_box_local_rot(sc, 1882.4, gy_pf + pfy + 0.20, -6772.0, 5.30, 0.09, 0.05, 0.0, "ParkTimberDE")
    for pfx in (1879.8, 1882.4, 1884.9):
        _add_box_local_rot(sc, pfx, gy_pf + 0.52, -6772.0, 0.14, 1.10, 0.14, 0.0, "ParkTimberDE")
    # Warm light-pool discs on the granite courtyard paving beneath the 3 lantern strings & lantern posts
    # Cycle 9: softened to subtle warm-sand tint so midday rendering keeps day-vs-dusk balance
    for lp_x, lp_z, lp_r in ((1872.4, -6786.55, 0.82), (1872.9, -6782.15, 0.82), (1873.0, -6779.35, 0.74),
                             (1876.0, -6794.2, 0.70), (1876.0, -6789.0, 0.70), (1876.0, -6772.6, 0.70)):
        n_seg = 10
        c_pt = (lp_x, cy_g + 0.215, lp_z)
        for k_lp in range(n_seg):
            a0 = 2.0 * math.pi * k_lp / n_seg
            a1 = 2.0 * math.pi * (k_lp + 1) / n_seg
            p0 = (lp_x + math.cos(a0) * lp_r, cy_g + 0.215, lp_z + math.sin(a0) * lp_r)
            p1 = (lp_x + math.cos(a1) * lp_r, cy_g + 0.215, lp_z + math.sin(a1) * lp_r)
            _wtri(sc, c_pt, p0, p1, "LightPoolWarmDE", (0.0, 1.0, 0.0))
    for px_g in (1869.5, 1875.0):
        _add_cyl_world(sc, px_g, -6783.0, cy_g + 0.20, cy_g + 0.95, 0.06, "TimberDarkDE", segs=6)
        _add_cyl_world(sc, px_g, -6783.0, cy_g + 0.95, cy_g + 1.00, 0.55, "SpaWhiteTrimDE", segs=10)
    for px_u, pz_u, cm in ((1868.0, -6786.5, "SpaParasolDE"), (1876.0, -6786.5, "SpaTerracottaDE"), (1888.0, -6764.0, "SpaParasolDE"), (1894.0, -6764.0, "SpaTerracottaDE")):
        gy_u = sc.ground_y(px_u, pz_u)
        _add_parasol(sc, px_u, pz_u, gy_u, radius=1.55, height=2.55, canopy_mat=cm)
    # Low historic sandstone garden wall along south edge of Gutshof [1866.5,1899.5] x z=-6769.6
    _add_box_world_m(sc, 1866.5, 1899.5, cy_g - 0.6, cy_g + 0.85, -6769.6, -6769.25, "SandstoneTrimDE")
    # Cycle 7: warm cast-iron courtyard lantern posts along the clear Gutshof courtyard passage & south garden wall walk
    for lx_l, lz_l in ((1876.0, -6794.2), (1876.0, -6789.0), (1876.0, -6778.4), (1876.0, -6772.6),
                       (1874.5, -6770.5), (1883.2, -6766.6), (1892.5, -6764.4)):
        gy_l = min(sc.ground_y(lx_l, lz_l), cy_g + 0.35) - 0.10
        _add_lantern_post(sc, lx_l, lz_l, gy_l, height=2.55)
    # Parked cars in courtyard
    for cx_c, col in ((1880.0, (70, 74, 80)), (1884.5, (190, 190, 186))):
        try:
            sc.add_parked_car((cx_c, -6765.5), 0.0, style="sedan", color=col, base_y_override=sc.ground_y(cx_c, -6765.5))
        except Exception:
            pass


def _add_hr_office_bespoke(sc: MapScene, bld_o: dict) -> None:
    poly_raw = [(float(p[0]), float(p[1])) for p in bld_o["polygon_world"]]
    if len(poly_raw) > 3 and math.hypot(poly_raw[0][0] - poly_raw[-1][0], poly_raw[0][1] - poly_raw[-1][1]) < 0.2:
        poly_raw = poly_raw[:-1]
    poly = _shrink_poly_clear(sc, poly_raw, pad=0.35) or poly_raw
    bh = sc.add_building(
        poly, floors=3, floor_h=3.4, roof="flat",
        roof_mat="roof_slate_de", wall_mat="KlinikWhiteDE",
        plinth_h=0.75, mask=False, collider=False, name="hr_office_kassel",
    )
    y_p, y_e = bh.plinth_top_y, bh.eave_y
    for ei in range(bh.n_edges):
        fr = bh.faces[str(ei)]
        L = float(fr["L"])
        if L < 3.5:
            continue
        for fl in range(3):
            yb = y_p + 0.7 + fl * 3.4
            yt = min(y_e - 0.25, yb + 1.75)
            _emit_quad(sc, fr, 0.55, L - 0.55, yb, yt, 0.045, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
            _emit_quad(sc, fr, 0.35, L - 0.35, yt + 0.08, yt + 0.42, 0.075, "KlinikGreyDE")
        n_pier = max(2, int(round(L / 6.5)))
        for pi_ in range(n_pier + 1):
            u = min(L - 0.25, max(0.25, pi_ * (L / n_pier)))
            _emit_quad(sc, fr, u - 0.28, u + 0.28, y_p, y_e - 0.1, 0.09, "KlinikGreyDE")
        _emit_quad(sc, fr, 0.0, L, y_e - 0.22, y_e + 0.3, 0.10, "KlinikGreyDE")
    roof_y = y_e + 0.55
    cx = sum(p[0] for p in poly) / len(poly)
    cz = sum(p[1] for p in poly) / len(poly)
    # Cycle 4: pale light gravel/metal roof membrane over dark flat deck + skylights
    _add_flat_roof_cap(sc, poly, y_e, "FlatRoofLightDE", inset=0.38, lift=0.06)
    _add_roof_skylights(sc, cx + 1.0, cz + 1.0, 20.0, 16.0, 0.0, roof_y - 0.02, rows=2, cols=4, pitch_x=7.0, pitch_z=6.0, w=3.0, d=1.2)
    _add_box_local_rot(sc, cx, roof_y + 0.8, cz, 10.0, 1.6, 5.5, 0.0, "KlinikGreyDE")
    # Roof antenna mast
    _add_cyl_world(sc, cx - 3.0, cz + 1.5, roof_y - 0.1, roof_y + 9.0, 0.08, "GalvSteelDE", segs=6)
    # Cycle 7: twin rooftop relay masts with dipole cross-arms + one satellite dish on HR office roof
    for ox_m, oz_m, h_m in ((6.0, -4.0, 7.8), (-8.0, -5.0, 6.2)):
        mx_a = cx + ox_m; mz_a = cz + oz_m
        _add_box_local_rot(sc, mx_a, roof_y + 0.10, mz_a, 0.55, 0.22, 0.55, 0.0, "DepotSteelDoorDE")
        _add_cyl_world(sc, mx_a, mz_a, roof_y - 0.30, roof_y + h_m, 0.075, "GalvSteelDE", segs=6, cap_top=True)
        _add_cyl_world(sc, mx_a, mz_a, roof_y + h_m - 1.6, roof_y + h_m + 0.4, 0.035, "MastRedWhiteDE", segs=6, cap_top=True)
        for dy_r in (h_m - 3.2, h_m - 1.9, h_m - 0.7):
            _add_box_local_rot(sc, mx_a, roof_y + dy_r, mz_a, 1.25, 0.07, 0.07, 0.0, "GalvSteelDE")
            _add_box_local_rot(sc, mx_a, roof_y + dy_r, mz_a, 0.07, 0.07, 1.05, 0.0, "GalvSteelDE")
    _add_satellite_dish(sc, cx - 3.8, roof_y - 0.02, cz - 19.3, 0.82, 0.57, radius=0.95, pedestal_h=1.20)


def _add_broadcast_mast_43m(sc: MapScene, mx: float, mz: float) -> None:
    """43 m true 4-leg tapered lattice broadcast tower with cross-bracing & antenna rings at HR campus edge."""
    g = sc.ground_y(mx, mz)
    _add_box_world_m(sc, mx - 2.3, mx + 2.3, g - 1.4, g + 0.55, mz - 2.3, mz + 2.3, "concrete_conc", uv_scale=0.5)
    # 4 corner legs tapering from half-width 1.65m at base to 0.22m at top (43m)
    levels = 8
    h_leg = 41.5
    def hw_at(y: float) -> float:
        t = max(0.0, min(1.0, (y / h_leg)))
        return 1.65 * (1.0 - t) + 0.22 * t
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for li in range(levels):
        y0 = g + 0.55 + h_leg * li / float(levels)
        y1 = g + 0.55 + h_leg * (li + 1) / float(levels)
        hw0, hw1 = hw_at(y0 - 0.55), hw_at(y1 - 0.55)
        mat_seg = "KlinikGreyDE" if li % 2 == 0 else "MastRedWhiteDE"
        # 4 legs
        for sx_c, sz_c in corners:
            x0, z0 = mx + sx_c * hw0, mz + sz_c * hw0
            x1, z1 = mx + sx_c * hw1, mz + sz_c * hw1
            dx, dz = x1 - x0, z1 - z0
            dy = y1 - y0
            seg_len = math.sqrt(dx * dx + dy * dy + dz * dz)
            ym = 0.5 * (y0 + y1); hwm = 0.5 * (hw0 + hw1)
            yaw = math.atan2(dz, dx)
            _add_box_local_rot(sc, mx + sx_c * hwm, ym, mz + sz_c * hwm, 0.16, seg_len, 0.16, yaw, mat_seg)
        # horizontal perimeter ring at top of bay
        rw = hw1
        _add_box_world_m(sc, mx - rw - 0.06, mx + rw + 0.06, y1 - 0.07, y1 + 0.07, mz - rw - 0.06, mz - rw + 0.06, mat_seg)
        _add_box_world_m(sc, mx - rw - 0.06, mx + rw + 0.06, y1 - 0.07, y1 + 0.07, mz + rw - 0.06, mz + rw + 0.06, mat_seg)
        _add_box_world_m(sc, mx - rw - 0.06, mx - rw + 0.06, y1 - 0.07, y1 + 0.07, mz - rw, mz + rw, mat_seg)
        _add_box_world_m(sc, mx + rw - 0.06, mx + rw + 0.06, y1 - 0.07, y1 + 0.07, mz - rw, mz + rw, mat_seg)
        # X cross-bracing on all 4 faces
        for f_side in range(4):
            c0 = corners[f_side]; c1 = corners[(f_side + 1) % 4]
            pA0 = (mx + c0[0] * hw0, y0, mz + c0[1] * hw0)
            pB1 = (mx + c1[0] * hw1, y1, mz + c1[1] * hw1)
            pB0 = (mx + c1[0] * hw0, y0, mz + c1[1] * hw0)
            pA1 = (mx + c0[0] * hw1, y1, mz + c0[1] * hw1)
            for pa, pb in ((pA0, pB1), (pB0, pA1)):
                dx, dz = pb[0] - pa[0], pb[2] - pa[2]
                dy = pb[1] - pa[1]
                yaw = math.atan2(dz, dx)
                seg_l = math.sqrt(dx * dx + dy * dy + dz * dz)
                _add_box_local_rot(sc, 0.5 * (pa[0] + pb[0]), 0.5 * (pa[1] + pb[1]), 0.5 * (pa[2] + pb[2]),
                                   seg_l, 0.31, 0.07, yaw, mat_seg)
    # Top spire & antenna rings / dishes
    for i, (y0_, y1_, r0_, r1_, mat_) in enumerate((
        (g + 42.05, g + 42.9, 0.36, 0.10, "MastRedWhiteDE"),
        (g + 42.9, g + 43.8, 0.09, 0.03, "MastRedWhiteDE"),
    )):
        _add_cone_world(sc, mx, mz, y0_, y1_, r0_, r1_, mat_, segs=8, cap_top=(i == 1))
    for ry in (g + 13.5, g + 23.0, g + 32.0):
        _add_cyl_world(sc, mx, mz, ry - 0.16, ry + 0.16, 1.55, "KlinikGreyDE", segs=10, cap_top=True)
    for ry in (g + 19.0, g + 28.0):
        _add_box_local_rot(sc, mx + 0.9, ry, mz, 1.1, 0.10, 0.10, 0.4, "CatenaryMastDE")
    sc.register_collision_box("hr_broadcast_mast", "structure", mx, mz, 3.4, 3.4, 0.0, g, 43.5)


# ==============================================================================
# HERO 3: Habichtswald Akut-Klinik bespoke + Hotel Burgfeld
# ==============================================================================

def _add_klinik_bespoke(sc: MapScene, bld_k: dict) -> None:
    """Bespoke Habichtswald Psychosomatische Akut-Klinik main building (way/1154119969, 1034 m2)."""
    poly_raw = [(float(p[0]), float(p[1])) for p in bld_k["polygon_world"]]
    if len(poly_raw) > 3 and math.hypot(poly_raw[0][0] - poly_raw[-1][0], poly_raw[0][1] - poly_raw[-1][1]) < 0.2:
        poly_raw = poly_raw[:-1]
    poly = _shrink_poly_clear(sc, poly_raw, pad=0.35) or poly_raw
    bh = sc.add_building(
        poly, floors=2, floor_h=3.6, roof="hip",
        roof_mat="roof_slate_de", wall_mat="KlinikWhiteDE",
        plinth_h=0.8, mask=False, collider=False, name="akut_klinik_main",
    )
    y_p, y_e = bh.plinth_top_y, bh.eave_y
    for ei in range(bh.n_edges):
        fr = bh.faces[str(ei)]
        L = float(fr["L"])
        if L < 4.0:
            continue
        for fl in range(2):
            yb = y_p + 0.85 + fl * 3.6
            yt = min(y_e - 0.3, yb + 1.65)
            _emit_quad(sc, fr, 0.6, L - 0.6, yb, yt, 0.045, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
            n_mull = max(2, int(round((L - 1.2) / 2.3)))
            for mi in range(1, n_mull):
                um = 0.6 + (L - 1.2) * mi / n_mull
                _emit_quad(sc, fr, um - 0.055, um + 0.055, yb, yt, 0.055, "KlinikWhiteDE")
            _emit_quad(sc, fr, 0.45, L - 0.45, yb - 0.12, yb - 0.01, 0.085, "KlinikWhiteDE")
        # teal accent stripe
        _emit_quad(sc, fr, 0.0, L, y_e - 0.62, y_e - 0.36, 0.07, "KlinikTealDE")
    # main entrance canopy & sign
    _add_box_world_m(sc, 1570.0, 1582.0, bh.ground_y_min + 2.7, bh.ground_y_min + 2.95, -6725.0, -6717.5, "KlinikTealDE")
    _add_box_world_m(sc, 1571.0, 1580.0, bh.ground_y_min + 0.05, bh.ground_y_min + 2.72, -6724.5, -6724.0, "KlinikTealDE")
    try:
        sign_key = sc.mat_bank.make_shop_sign_tex("HABICHTSWALD KLINIK", bg_rgb=(18, 74, 82), fg_rgb=(248, 250, 250))
        _emit_quad(sc, bh.faces["0"], 2.0, 11.0, y_p + 2.55, y_p + 3.2, 0.11, sign_key, uv_rect=(0.0, 0.0, 1.0, 1.0))
    except Exception:
        pass
    # chimney + roof dormer on the east side
    cx = sum(p[0] for p in poly) / len(poly)
    cz = sum(p[1] for p in poly) / len(poly)
    # Cycle 4: multi-edge hip falls back flat dark -> pale hospital roof membrane + skylights + pitched slate accent over centre
    _add_flat_roof_cap(sc, poly, y_e, "FlatRoofLightDE", inset=0.38, lift=0.06)
    _add_roof_skylights(sc, cx, cz, 12.0, 8.0, 0.0, y_e + 0.22, rows=2, cols=3, pitch_x=5.4, pitch_z=3.8, w=2.2, d=0.95)
    _add_sloped_roof_pyramid(sc, cx, y_e + 0.24, cz, 10.5, 8.2, 2.35, math.radians(10.0), "roof_slate_de")
    _add_box_local_rot(sc, cx, y_e + bh.roof_h * 0.7 + 0.7, cz, 0.8, 1.5, 0.8, 0.0, "SandstoneTrimDE")
    # hospital main entrance / wayfinding canopy on clear north forecourt [1578,1604] x [-6714,-6704]
    ey = sc.ground_y(1591.0, -6709.0)
    _add_box_world_m(sc, 1579.0, 1603.0, ey - 0.8, ey + 0.22, -6714.0, -6705.0, "concrete_block_de", uv_scale=0.4)
    _add_box_world_m(sc, 1584.0, 1598.0, ey + 0.22, ey + 3.05, -6710.5, -6709.5, "KlinikTealDE")
    _add_box_world_m(sc, 1582.5, 1599.5, ey + 3.02, ey + 3.24, -6712.0, -6706.8, "KlinikWhiteDE")
    for col_x in (1583.2, 1598.8):
        _add_cyl_world(sc, col_x, -6707.2, ey - 0.2, ey + 3.05, 0.09, "KlinikWhiteDE", segs=8, cap_top=False)
    # Cypress / privacy hedge line + flower beds on klinik east lawn [1628,1646] x [-6752,-6732]
    _add_compact_hedge(sc, [(1629.0, -6748.0), (1639.0, -6744.0)], height=1.15, width=0.80, seed=5201)
    _add_flower_bed(sc, 1634.0, -6738.0, sx=2.2, sz=1.1, yaw_deg=25.0, mat="FlowerRedDE")
    _add_flower_bed(sc, 1641.0, -6736.0, sx=1.8, sz=0.9, yaw_deg=25.0, mat="FlowerYellowDE")
    _add_safe_bench(sc, 1638.0, -6740.0, 115.0, pad=0.6)


# ==============================================================================
# Per-block build & export
# ==============================================================================

def _finalize_clean_physics(sc: MapScene) -> int:
    """Drop any opaque low faces over GM_ASPHALT while preserving wires/markings/curbs/tactile."""
    verts = sc.mesh.verts
    if not verts:
        return 0
    keep_faces, keep_mats, keep_uvs, keep_sm = [], [], [], []
    dropped = 0
    cache: dict[tuple[int, int], float | None] = {}
    whitelist = ("wire", "cable", "rm_", "curb", "kerb", "tactile")
    for fi, f in enumerate(sc.mesh.faces):
        m = str(sc.mesh.face_mats[fi])
        ml = m.lower()
        if any(w in ml for w in whitelist):
            keep_faces.append(f); keep_mats.append(m); keep_uvs.append(sc.mesh.face_uvs[fi]); keep_sm.append(sc.mesh.face_smooth[fi])
            continue
        bad = False
        for vi in f:
            p = verts[vi]
            wx = p[0] + sc.anchor_x
            wz = -p[1] + sc.anchor_z
            wy = p[2] + sc.anchor_y
            key = (int(round(wx * 2.0)), int(round(wz * 2.0)))
            if key not in cache:
                if _is_asph(sc, wx, wz):
                    try:
                        cache[key] = sc.fsb.surface_y(wx, wz, mode="road")
                    except Exception:
                        cache[key] = sc.ground_y(wx, wz)
                else:
                    cache[key] = None
            ry = cache[key]
            if ry is not None:
                dy = wy - ry
                if -0.35 <= dy < 5.20:
                    bad = True
                    break
        if bad:
            dropped += 1
        else:
            keep_faces.append(f); keep_mats.append(m); keep_uvs.append(sc.mesh.face_uvs[fi]); keep_sm.append(sc.mesh.face_smooth[fi])
    sc.mesh.faces = keep_faces
    sc.mesh.face_mats = keep_mats
    sc.mesh.face_uvs = keep_uvs
    sc.mesh.face_smooth = keep_sm
    return dropped


def _export_scene(sc: MapScene, out_glb: str, max_mib: float = 3.45, target_tris: int = 46000) -> dict:
    import bpy
    import baunatal_core_fsb_utils as fsu
    for bld in sc.building_records:
        bld.flush_faces()
    dropped = _finalize_clean_physics(sc)
    if dropped:
        print(f"  [{sc.name}] dropped {dropped} asphalt-intruding low faces")
    if bpy.app.background:
        bpy.ops.wm.read_factory_settings(use_empty=True)
    obj = sc.mesh.to_blender_object(sc.name, sc.mat_bank)
    tris_est = sc.mesh.triangle_count()
    print(f"  [{sc.name}] raw {len(sc.mesh.verts)} verts, {len(sc.mesh.faces)} faces, {tris_est} tris")
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    os.makedirs(os.path.dirname(os.path.abspath(out_glb)), exist_ok=True)
    raw_glb = out_glb + ".raw.glb"
    last_err = None
    cur_target = float(target_tris)
    for attempt in range(3):
        # Only decimate when genuinely over target
        obj_cur = bpy.context.view_layer.objects.active
        cur_polys = len(obj_cur.data.polygons)
        if cur_polys > cur_target * 1.15:
            mod = obj_cur.modifiers.new(name="BudgetDecimate", type="DECIMATE")
            mod.ratio = max(0.4, min(0.92, cur_target / max(1.0, float(tris_est))))
            mod.use_collapse_triangulate = True
            bpy.ops.object.modifier_apply(modifier=mod.name)
            print(f"  [{sc.name}] decimated {cur_polys} -> {len(obj_cur.data.polygons)} polys (attempt {attempt})")
        bpy.ops.export_scene.gltf(
            filepath=raw_glb, export_format="GLB", use_selection=True, export_yup=True,
            export_texcoords=True, export_normals=True, export_materials="EXPORT",
            export_image_format="AUTO", export_apply=True,
        )
        last_err = None
        # For Mulang prefer 70/384 texture tier (skips 78/448 to stay crisp & compact)
        ladder = ((70, 384), (66, 352), (62, 320), (54, 256), (48, 192)) if "mulang" in sc.name else ((78, 448), (74, 416), (70, 384), (62, 320), (54, 256), (48, 192))
        for jq, max_op in ladder:
            try:
                orig_sz, final_sz = fsu.compact_and_validate_glb(
                    raw_glb, out_glb, max_mb=max_mib,
                    max_opaque_side=max_op, max_alpha_side=384, jpeg_quality=jq,
                )
                last_err = None
                print(f"  [{sc.name}] compacted {os.path.basename(out_glb)}: {final_sz / 1048576.0:.3f} MiB (jq={jq}, side={max_op})")
                break
            except AssertionError as e:
                last_err = e
                continue
        if last_err is None:
            break
        cur_target *= 0.78
        tris_est = len(obj.data.polygons)
    try:
        os.remove(raw_glb)
    except OSError:
        pass
    if last_err is not None:
        raise last_err
    size_mib = os.path.getsize(out_glb) / 1048576.0
    return {
        "size_mib": round(size_mib, 4),
        "tris": int(sum(len(p.vertices) - 2 for p in obj.data.polygons)),
        "verts": int(len(obj.data.vertices)),
    }


def _build_block(gt: dict, key: str, eid: str, ename: str, anchor_xz: tuple[float, float],
                 radius: float, blds: list[dict], extra_masks: list[dict],
                 existing_trees: list[tuple[float, float]], target_tris: int = 46000,
                 max_mib: float = 3.30) -> dict:
    print(f"[KS-021] Building {key} ({len(blds)} LoD2 buildings)...")
    bbox = [float(v) for v in gt["bbox"]]
    sc = MapScene(name=eid, tiles=TILES, anchor_xz=anchor_xz, radius=radius)
    _register_custom_mats(sc)

    zone_blds = list(blds)
    built_count = 0

    if key == "therme_hero":
        skip_ids = {"Building_DEHE06180000ugsp", "way/140053277", "Building_DEHE06180000ugsm", "Building_DEHE06180000ugsi", "Building_DEHE06180000ugsz", "Building_DEHE06180000ugsw"}
        by_id = {b["id"]: b for b in zone_blds}
        _add_kurhessen_therme(sc, bld_ugsi=by_id.get("Building_DEHE06180000ugsi"),
                              bld_ugsz=by_id.get("Building_DEHE06180000ugsz"),
                              bld_ugsw=by_id.get("Building_DEHE06180000ugsw"))
        _add_therme_zone_fallback(sc, zone_blds, bbox, skip_ids)
        built_count = len(zone_blds) - 2
    elif key == "park_tram_depot":
        skip_ids = {"way/36992532", "Building_DEHE06180000ugAx"}
        for b in zone_blds:
            if b["id"] == "way/36992532":
                # single authentic 1898 Besucherzentrum / Altes Stationsgebaeude (sandstone arcade + Fachwerk + spire)
                built_count += 1
                continue
            if b["id"] == "Building_DEHE06180000ugAx":
                continue
            _add_period_building(sc, b, bbox, len(sc.building_records), hero_style=(b["area_m2"] >= 220.0), skip_categories=())
            built_count += 1
        _add_besucherzentrum(sc)
        _add_depot_hall(sc)
        _add_tram_terminus(sc)
        # denser parkland trees (native tree_*_lod1.glb, 0 baked tris) across park strip & south strip
        placed: list[tuple[float, float]] = list(existing_trees)
        park_trees = [
            (1610.0, -7055.0, "oak", 1.20), (1638.0, -7042.0, "linden", 1.15),
            (1665.0, -7020.0, "oak", 1.28), (1690.0, -6998.0, "linden", 1.16),
            (1682.0, -7038.0, "birch", 1.10), (1716.0, -7010.0, "oak", 1.22),
            (1728.0, -7048.0, "linden", 1.18), (1738.0, -7072.0, "birch", 1.12),
            (1702.0, -7088.0, "linden", 1.20), (1662.0, -7090.0, "oak", 1.25),
            (1612.0, -7092.0, "linden", 1.15), (1575.0, -7080.0, "oak", 1.20),
            (1722.0, -6930.0, "linden", 1.08), (1680.0, -6950.0, "oak", 1.12),
            (1590.0, -7060.0, "linden", 1.15), (1508.0, -7064.0, "linden", 1.10),
            (1492.0, -7066.0, "oak", 1.15),
            # Cycle 4: new park-south-west / park-east trees (validated clear of courts, rail, buildings, asphalt)
            (1494.8, -7077.7, "linden", 1.12), (1514.7, -7087.2, "oak", 1.16),
            (1507.7, -7051.8, "linden", 1.10), (1478.5, -7034.6, "oak", 1.20),
            (1500.9, -6996.0, "linden", 1.14), (1534.6, -7090.4, "birch", 1.08),
            (1527.4, -7061.0, "linden", 1.10), (1486.0, -7025.6, "oak", 1.18),
            (1478.6, -7071.1, "linden", 1.14), (1477.4, -7015.1, "oak", 1.16),
            (1498.5, -7015.1, "linden", 1.10), (1478.6, -7003.0, "birch", 1.06),
            (1492.0, -7045.7, "oak", 1.18),
            (1469.8, -7072.6, "linden", 1.14), (1458.9, -6970.6, "oak", 1.18),
            (1399.6, -7091.6, "linden", 1.18), (1404.7, -7072.1, "oak", 1.22),
            (1379.8, -7082.7, "birch", 1.08), (1379.7, -7072.0, "linden", 1.14),
            (1431.5, -7076.8, "oak", 1.20), (1464.1, -7078.4, "linden", 1.14),
            (1460.0, -7047.3, "oak", 1.16), (1418.4, -7047.8, "linden", 1.12),
            (1528.7, -7085.9, "oak", 1.16), (1505.4, -7091.9, "linden", 1.10),
            (1508.3, -7074.4, "birch", 1.08), (1516.3, -7060.6, "linden", 1.12),
            (1525.6, -7069.0, "oak", 1.14),
            (1623.5, -7010.1, "linden", 1.12), (1645.9, -6995.9, "oak", 1.16),
            (1742.3, -6974.2, "linden", 1.12), (1670.1, -6986.9, "oak", 1.14),
            (1649.7, -7025.2, "linden", 1.10), (1602.1, -6984.0, "birch", 1.06),
            (1619.4, -7066.6, "linden", 1.16), (1641.1, -7085.8, "oak", 1.20),
            (1601.7, -7031.4, "linden", 1.10), (1686.3, -7069.0, "oak", 1.16),
            (1626.6, -7034.2, "linden", 1.10), (1721.8, -7066.7, "oak", 1.18),
            (1588.8, -6928.6, "linden", 1.10), (1672.2, -7069.3, "linden", 1.14),
            (1674.6, -7090.3, "oak", 1.18), (1672.1, -6923.8, "oak", 1.14),
            (1612.6, -6959.9, "linden", 1.12), (1639.4, -7056.0, "birch", 1.08),
            (1627.8, -6973.8, "linden", 1.10), (1742.8, -7016.7, "oak", 1.16),
            (1739.6, -6922.1, "linden", 1.12), (1742.6, -7031.2, "oak", 1.14),
        ]
        for tx, tz, spc, tsc in park_trees:
            _add_safe_tree(sc, tx, tz, spc, tsc, (tx * 11.0) % 360.0, placed, min_sep=7.2, pad=1.1)
        _add_safe_lamp_row(sc, [(1605.0, -7062.0), (1655.0, -7045.0), (1675.0, -7005.0),
                                (1710.0, -6985.0), (1708.0, -7060.0)], spacing=42.0, height=7.4)
    elif key == "klinik_west":
        klinik_ids = {"way/1154119969", "way/148885992"}
        for b in zone_blds:
            if b["id"] == "way/1154119969":
                _add_klinik_bespoke(sc, b)
                built_count += 1
                continue
            if b["id"] == "way/148885992":
                # Hotel Burgfeld bespoke: warm stucco, balconies, hotel sign, entrance canopy
                bh = _add_period_building(sc, b, bbox, len(sc.building_records), hero_style=True)
                if bh is not None and bh.n_edges > 0:
                    fr0 = bh.faces["0"]
                    _add_awning(sc, fr0, 1.2, min(7.5, fr0["L"] - 1.2), bh.plinth_top_y + 2.85, proj=1.0, mat="VerdePatinaDE")
                built_count += 1
                continue
            _add_period_building(sc, b, bbox, len(sc.building_records), hero_style=True)
            built_count += 1
        _add_safe_lamp_row(sc, [(1558.0, -6758.0), (1578.0, -6750.0), (1608.0, -6762.0),
                                (1616.0, -6790.0), (1598.0, -6822.0), (1560.0, -6812.0),
                                (1542.0, -6785.0)], spacing=34.0, height=7.8)
        placed: list[tuple[float, float]] = list(existing_trees)
        for tx, tz, spc, tsc in (
            (1568.0, -6745.0, "linden", 1.12), (1612.0, -6755.0, "oak", 1.05),
            (1566.0, -6795.0, "linden", 1.10), (1616.0, -6800.0, "birch", 1.08),
            (1588.0, -6822.0, "oak", 1.15), (1562.0, -6810.0, "linden", 1.08),
            (1480.0, -6685.0, "linden", 1.18), (1452.0, -6692.0, "oak", 1.22),
            (1508.0, -6685.0, "linden", 1.15), (1538.0, -6698.0, "oak", 1.18),
            (1612.0, -6702.0, "linden", 1.10), (1578.0, -6690.0, "birch", 1.05),
            (1600.0, -6682.0, "linden", 1.08),
            # Cycle 4 clinic-slope trees
            (1614.3, -6857.1, "linden", 1.14), (1637.7, -6667.5, "oak", 1.18),
            (1546.9, -6813.8, "linden", 1.10), (1610.5, -6772.2, "oak", 1.12),
            (1551.8, -6663.4, "birch", 1.06), (1556.0, -6828.9, "linden", 1.12),
            (1549.2, -6710.8, "oak", 1.16), (1573.4, -6860.2, "linden", 1.10),
            (1589.3, -6680.4, "birch", 1.06), (1631.0, -6830.5, "oak", 1.18),
            (1532.8, -6786.7, "linden", 1.10), (1424.2, -6828.7, "oak", 1.20),
            (1413.2, -6750.5, "linden", 1.16), (1565.7, -6725.7, "birch", 1.06),
            (1388.0, -6820.0, "oak", 1.22),
        ):
            _add_safe_tree(sc, tx, tz, spc, tsc, (tx * 17.0) % 360.0, placed, min_sep=7.2, pad=1.1)
        for bx, bz, byaw in ((1572.0, -6752.0, 20.0), (1604.0, -6762.0, 190.0),
                             (1564.0, -6802.0, 10.0), (1610.0, -6808.0, 200.0),
                             (1475.0, -6675.0, 40.0), (1512.0, -6678.0, 130.0)):
            _add_safe_bench(sc, bx, bz, byaw, pad=0.7)
        for px, pz, sd in ((1580.0, -6772.0, 5001), (1608.0, -6778.0, 5002),
                           (1566.0, -6788.0, 5003), (1468.0, -6670.0, 5004)):
            _add_safe_planter(sc, px, pz, 0.0, seed=sd, pad=0.85)
        _add_safe_stvo(sc, 1562.0, -6762.0, 0.0, "Z205")
        _add_safe_stvo(sc, 1612.0, -6792.0, 180.0, "Z101")
        _add_safe_stvo(sc, 1484.0, -6678.0, 90.0, "Z205")
        _add_compact_hedge(sc, [(1560.0, -6740.0), (1570.0, -6740.0)], height=1.0, width=0.76, seed=5101)
        _add_compact_hedge(sc, [(1610.0, -6812.0), (1620.0, -6818.0)], height=1.0, width=0.76, seed=5102)
        # post box near clinic entrance
        sp_pb = _safe_spot(sc, 1574.0, -6761.0, pad=0.65)
        if sp_pb is not None:
            try:
                furniture_de.add_deutsche_post_box(sc, sp_pb, yaw=0.0, base_y=_prop_base_y(sc, sp_pb[0], sp_pb[1], 0.5), add_collider=False)
            except Exception:
                pass
    elif key == "mulang_nw":
        handles = {}
        for b in zone_blds:
            # Cycle 5/6: trim hero_style count & transoms on <115m2 shells to reclaim headroom for 70/384 crisp textures
            hs = (b["area_m2"] >= 320.0 or b["height_m"] >= 15.5)
            hb = _add_period_building(sc, b, bbox, len(sc.building_records), hero_style=hs, transom_threshold=115.0)
            if hb is not None:
                handles[b["id"]] = hb
            built_count += 1
        # Cycle 7: selective east-facing solar PV arrays & flush roof skylights visible from corridor/overview
        _add_mulang_roof_energy(sc, handles)
        # Cycle 8: ridge cowl vents & west-side roof flue skylights
        _add_roof_vents_mulang(sc, handles)
        # Cycle 9: cornice bands + corridor-visible facade shutters & lintels
        _add_mulang_facade_polish(sc, handles, zone_blds)
        # Cycle 4 Mulang slope spruce-up: dormers/skylights on selected villas, porches, downspouts, wildflower beds, hedges
        for (vx, vz, vyaw, vw, vd) in (
            (1497.3, -6582.8, 0.15, 5.4, 4.6), (1556.0, -6579.8, 0.10, 5.2, 4.3),
            (1440.5, -6638.1, 0.85, 5.6, 3.8),
        ):
            gyv = sc.ground_y(vx, vz)
            c_ = math.cos(vyaw); s_ = math.sin(vyaw)
            # entrance porch canopy on south face
            px = vx + s_ * (vd + 0.65); pz = vz + c_ * (vd + 0.65)
            _add_box_local_rot(sc, px, gyv + 2.55, pz, 2.6, 0.18, 1.15, vyaw, "SpaTerracottaDE" if int(vx) % 2 == 0 else "VerdePatinaDE")
            for sc_side in (-1.05, 1.05):
                cpx = px + c_ * sc_side; cpz = pz + s_ * sc_side
                gyc_ = sc.ground_y(cpx, cpz)
                _add_cyl_world(sc, cpx, cpz, gyc_ - 0.65, gyv + 2.56, 0.055, "WhiteFrameDE", segs=4)
            # downspouts at front corners (anchored to local corner terrain)
            for sc_side in (-1.0, 1.0):
                dpx = vx + c_ * sc_side * (vw - 0.1) + s_ * (vd + 0.12)
                dpz = vz + s_ * sc_side * (vw - 0.1) + c_ * (vd + 0.12)
                gyd_ = sc.ground_y(dpx, dpz)
                _add_cyl_world(sc, dpx, dpz, gyd_ - 0.70, gyv + 8.6, 0.045, "GalvSteelDE", segs=4, cap_top=False)
        placed = list(existing_trees)
        tree_pts = [
            (1400.0, -6460.0, "linden", 1.25), (1418.0, -6442.0, "oak", 1.32),
            (1442.0, -6452.0, "linden", 1.18), (1394.0, -6488.0, "oak", 1.28),
            (1424.0, -6500.0, "linden", 1.22), (1452.0, -6492.0, "birch", 1.12),
            (1478.0, -6474.0, "oak", 1.30), (1502.0, -6464.0, "linden", 1.20),
            (1528.0, -6454.0, "oak", 1.25), (1554.0, -6462.0, "linden", 1.18),
            (1580.0, -6450.0, "birch", 1.12), (1608.0, -6464.0, "oak", 1.28),
            (1436.0, -6532.0, "linden", 1.20), (1470.0, -6528.0, "oak", 1.22),
            (1510.0, -6536.0, "linden", 1.15), (1540.0, -6524.0, "oak", 1.18),
            (1574.0, -6512.0, "linden", 1.12), (1606.0, -6524.0, "birch", 1.08),
            (1432.0, -6578.0, "linden", 1.20), (1468.0, -6570.0, "oak", 1.24),
            (1512.0, -6562.0, "linden", 1.16), (1552.0, -6552.0, "oak", 1.20),
            (1592.0, -6546.0, "linden", 1.14), (1620.0, -6540.0, "birch", 1.08),
            (1416.0, -6620.0, "oak", 1.22), (1456.0, -6612.0, "linden", 1.18),
            (1494.0, -6604.0, "oak", 1.20), (1534.0, -6596.0, "linden", 1.15),
            (1572.0, -6588.0, "oak", 1.18), (1608.0, -6582.0, "linden", 1.12),
            (1402.0, -6430.0, "birch", 1.10), (1464.0, -6424.0, "linden", 1.14),
            (1540.0, -6424.0, "oak", 1.20), (1596.0, -6428.0, "linden", 1.12),
            (1386.0, -6508.0, "oak", 1.24), (1508.0, -6508.0, "birch", 1.10),
            (1596.0, -6568.0, "linden", 1.10),
        ]
        for idx_t, (tx, tz, spc, tsc) in enumerate(tree_pts):
            _add_safe_tree(sc, tx, tz, spc, tsc, (idx_t * 47.0) % 360.0, placed, min_sep=7.2, pad=1.2)
        _add_safe_lamp_row(sc, [(1396.0, -6452.0), (1440.0, -6468.0), (1492.0, -6484.0),
                                (1544.0, -6476.0), (1590.0, -6462.0), (1584.0, -6518.0),
                                (1540.0, -6554.0), (1484.0, -6560.0), (1434.0, -6568.0),
                                (1420.0, -6608.0), (1476.0, -6602.0), (1534.0, -6592.0),
                                (1588.0, -6580.0), (1578.0, -6632.0), (1518.0, -6630.0),
                                (1456.0, -6632.0), (1400.0, -6512.0)], spacing=43.0, height=7.6)
        for bx, bz, byaw in ((1412.0, -6468.0, 15.0), (1528.0, -6480.0, 10.0),
                             (1576.0, -6466.0, 190.0)):
            _add_safe_bench(sc, bx, bz, byaw, pad=0.75)
        for px, pz, sd in ((1430.0, -6466.0, 6001), (1562.0, -6462.0, 6003),
                           (1446.0, -6558.0, 6004), (1574.0, -6550.0, 6005)):
            _add_safe_planter(sc, px, pz, 0.0, seed=sd, pad=0.85)
        for bx, bz in ((1406.0, -6474.0), (1418.0, -6474.0), (1500.0, -6496.0), (1586.0, -6476.0)):
            _add_safe_bollard(sc, bx, bz, 0.0, pad=0.4)
        _add_safe_stvo(sc, 1410.0, -6456.0, 85.0, "Z205")
        _add_safe_stvo(sc, 1476.0, -6472.0, 265.0, "Z205")
        _add_safe_stvo(sc, 1538.0, -6464.0, 90.0, "Z101")
        _add_safe_stvo(sc, 1588.0, -6452.0, 270.0, "Z205")
        _add_safe_stvo(sc, 1494.0, -6566.0, 10.0, "Z205")
        for sd, hpts in (
            (6101, [(1424.0, -6582.0), (1431.0, -6582.0)]),
        ):
            _add_compact_hedge(sc, hpts, height=1.08, width=0.80, seed=sd)
        sp_pb = _safe_spot(sc, 1416.0, -6462.0, pad=0.65)
        if sp_pb is not None:
            try:
                furniture_de.add_deutsche_post_box(sc, sp_pb, yaw=0.0, base_y=_prop_base_y(sc, sp_pb[0], sp_pb[1], 0.5), add_collider=False)
            except Exception:
                pass
        # Historic Mulangstrasse sandstone kilometre stones (refs commons_04 / commons_10)
        _add_stone_km(sc, 1413.5, -6648.1, yaw_deg=64.0)
        _add_stone_km(sc, 1398.9, -6622.9, yaw_deg=60.0)
        # Slope boundary hedges + flower beds in Mulang residential gardens (compact, visually bold runs)
        for sd, hpts in (
            (6201, [(1418.0, -6450.0), (1427.0, -6448.0)]),
            (6204, [(1440.0, -6566.0), (1448.0, -6564.0)]),
        ):
            _add_compact_hedge(sc, hpts, height=1.10, width=0.82, seed=sd)
        for fx, fz, fm in ((1428.0, -6460.0, "FlowerRedDE"), (1510.0, -6476.0, "FlowerYellowDE"),
                           (1572.0, -6492.0, "FlowerRedDE"), (1468.0, -6548.0, "FlowerYellowDE"),
                           (1548.0, -6588.0, "FlowerRedDE"), (1436.0, -6520.0, "FlowerYellowDE"),
                           (1592.0, -6452.0, "FlowerRedDE"), (1482.0, -6596.0, "FlowerYellowDE"),
                           (1558.0, -6508.0, "FlowerRedDE")):
            _add_flower_bed(sc, fx, fz, sx=1.6, sz=0.85, yaw_deg=20.0, mat=fm)
        for sd, hpts in (
            (6302, [(1540.0, -6448.0), (1548.0, -6448.0)]),
        ):
            _add_compact_hedge(sc, hpts, height=1.08, width=0.80, seed=sd)
        # Cycle 4 wildflower patches on Mulang slopes & extra slope trees (validated list)
        for (wx_, wz_) in ((1610.7, -6429.1), (1363.7, -6621.4), (1561.3, -6518.0), (1425.3, -6626.4),
                           (1565.0, -6618.4), (1537.7, -6445.5), (1502.2, -6633.6), (1512.4, -6607.1),
                           (1580.2, -6573.7), (1523.0, -6428.9), (1469.8, -6584.7), (1417.7, -6597.3)):
            _add_safe_tree(sc, wx_, wz_, "linden" if int(wx_) % 2 == 0 else "oak", 1.08 + (int(wx_) % 5) * 0.02,
                           (wx_ * 7.0) % 360.0, placed, min_sep=6.6, pad=1.1)
    elif key == "allee_ne":
        handles = {}
        for b in zone_blds:
            hb = _add_period_building(sc, b, bbox, len(sc.building_records), hero_style=(b["area_m2"] >= 220.0))
            if hb is not None:
                handles[b["id"]] = hb
            built_count += 1
        # Cycle 5: Allee-front shopfronts with crisp PIL fascia signage, hanging blade signs, and 3D balconies
        # Find the genuine street-facing facade per building (outward normal pointing toward nearest road/asphalt)
        def _nearest_road_dir(cx_, cz_):
            best = None
            for ang_i in range(0, 360, 12):
                ang_r = math.radians(ang_i)
                ux_, uz_ = math.cos(ang_r), math.sin(ang_r)
                for dist_i in (3, 6, 9, 12, 15, 18, 22, 26, 30, 35):
                    if _is_asph(sc, cx_ + ux_ * dist_i, cz_ + uz_ * dist_i):
                        if best is None or dist_i < best[0]:
                            best = (dist_i, ux_, uz_)
                        break
            return (best[1], best[2]) if best else None

        def _best_clear_face(hb, min_len=5.2, proj_chk=1.25, max_len=26.0):
            if hb is None or hb.n_edges < 1:
                return None, 0.0
            faces_k = [hb.faces[str(k)] for k in range(hb.n_edges)]
            cxs = sum(float(f["p0"][0]) + float(f["ux"]) * float(f["L"]) * 0.5 for f in faces_k) / 4.0
            czs = sum(float(f["p0"][1]) + float(f["uz"]) * float(f["L"]) * 0.5 for f in faces_k) / 4.0
            rdir = _nearest_road_dir(cxs, czs)
            best_fr, best_L, best_score = None, 0.0, -2.0
            for fr_k in faces_k:
                Lk = float(fr_k["L"])
                if Lk < min_len or Lk > max_len:
                    continue
                if not _face_projection_clear(sc, fr_k, Lk, proj_chk):
                    continue
                if rdir is not None:
                    sc_dot = float(fr_k["nx"]) * rdir[0] + float(fr_k["nz"]) * rdir[1]
                else:
                    sc_dot = 0.0
                # Prefer street-facing normal, break ties by longer face
                sc_tot = sc_dot * 10.0 + min(Lk, 20.0) * 0.05
                if sc_tot > best_score:
                    best_score = sc_tot
                    best_fr, best_L = fr_k, Lk
            if best_fr is not None:
                return best_fr, best_L
            # Fallback: longest clear face
            for k in sorted(range(hb.n_edges), key=lambda k: -hb.faces[str(k)]["L"]):
                fr_k = hb.faces[str(k)]
                Lk = float(fr_k["L"])
                if Lk >= min_len and _face_projection_clear(sc, fr_k, Lk, proj_chk):
                    return fr_k, Lk
            return None, 0.0

        shop_defs = (
            ("Building_DEHE06180000ugsd", "BAECKEREI & CAFE", (62, 30, 18), (250, 240, 224), "VerdePatinaDE", True),
            ("Building_DEHE06180000ugsX", "APOTHEKE", (18, 86, 48), (250, 252, 248), "SpaTerracottaDE", True),
            ("Building_DEHE06180000ugtS", "BLUMEN HAUS", (28, 68, 44), (248, 246, 236), None, False),
            ("way/149257219", "FRISEUR STUDIO", (34, 30, 42), (246, 244, 250), "SpaTerracottaDE", True),
            ("way/149257227", "BISTRO MULANG", (86, 26, 22), (250, 244, 236), "SpaParasolDE", False),
            ("way/149249297", "BUCHHANDLUNG", (24, 48, 82), (248, 250, 252), "VerdePatinaDE", True),
            ("way/193798049", "EISCAFE VENEZIA", (82, 40, 64), (252, 246, 244), "SpaTerracottaDE", False),
            ("way/252131751", "FEINKOST & WEIN", (44, 24, 20), (248, 238, 216), None, True),
        )
        for bid_s, stext, bg_c, fg_c, amat, blade in shop_defs:
            hb = handles.get(bid_s)
            fr_s, Ls = _best_clear_face(hb, min_len=5.2, proj_chk=1.20)
            if fr_s is not None:
                _add_allee_shopfront(sc, fr_s, Ls, hb.plinth_top_y, hb.floor_h, stext, bg_c, fg_c,
                                     awning_mat=amat, with_blade=blade)
                # Cycle 6: place an A-frame cafe chalkboard sign just outside the front door where sidewalk is clear of asphalt
                try:
                    # door is at u_door = 0.45 + (Ls - 0.90)*0.32 ~ 0.32*Ls + 0.16; outward normal ~1.05m, shifted +0.9m along u
                    u_cb = 0.45 + (Ls - 0.90) * 0.32 + 0.95
                    cb_x = fr_s["p0"][0] + fr_s["ux"] * u_cb + fr_s["nx"] * 1.08
                    cb_z = fr_s["p0"][1] + fr_s["uz"] * u_cb + fr_s["nz"] * 1.08
                    cb_yaw = math.degrees(math.atan2(fr_s["uz"], fr_s["ux"]))
                    if _add_chalkboard_aframe(sc, cb_x, cb_z, cb_yaw, stext.split()[0]):
                        n_chalk = locals().get("n_chalk", 0) + 1
                except Exception:
                    pass
        print(f"  [KS-021] NE Allee chalkboard A-frames placed: {locals().get('n_chalk', 0)}")
        # Keep 2 classic awnings on remaining cafe storefronts where clear
        for bid_a, amat in (("Building_DEHE06180000ugsa", "SpaParasolDE"),):
            hb = handles.get(bid_a)
            fr_a, La = _best_clear_face(hb, min_len=5.0, proj_chk=1.05)
            if fr_a is not None and La <= 24.0:
                _add_awning(sc, fr_a, 0.75, La - 0.75, hb.plinth_top_y + min(2.95, hb.floor_h - 0.35), proj=1.0, mat=amat)

        # Cycle 5: True 3D projecting balconies with metal picket railings on NE apartment buildings
        balc_defs = (
            ("Building_DEHE06180000ugfu", 0, 11.5, 3),   # big 17.2m apartments
            ("Building_DEHE06180000ugfm", 1, 18.8, 3),   # 18.8m apartment block
            ("Building_DEHE06180000ugsT", 2, 16.4, 3),
            ("Building_DEHE06180000ugr1", 0, 14.6, 2),
            ("Building_DEHE06180000ugr8", 1, 13.1, 2),
            ("Building_DEHE06180000ugs3", 2, 14.2, 2),
            ("way/192974252",           3, 10.7, 2),
            ("Building_DEHE06180000ugtZ", 0, 13.7, 2),
        )
        for bid_b, e_pref, h_b, n_fl_b in balc_defs:
            hb = handles.get(bid_b)
            if hb is None or hb.n_edges < 1:
                continue
            fr_b, Lb = _best_clear_face(hb, min_len=7.5, proj_chk=1.55, max_len=30.0)
            if fr_b is None:
                continue
            Lb = float(fr_b["L"])
            if Lb < 7.5:
                continue
            # Place 1 or 2 balconies on upper floors
            bws = 2.75
            u_list = [Lb * 0.30, Lb * 0.68] if Lb >= 11.5 else [Lb * 0.50]
            for u_b in u_list:
                for fl_i in range(1, min(n_fl_b, hb.floors)):
                    y_fl_b = hb.plinth_top_y + fl_i * hb.floor_h
                    _add_balcony_3d(sc, fr_b, u_b, bws, y_fl_b, depth=1.18, mat_rail="DarkMetalFrameDE", mat_slab="plinth_dark_de")
        # Extra foreground residential apartment stop/mailboxes on NE Allee blocks
        for bid_st in ("Building_DEHE06180000ugfu", "Building_DEHE06180000ugfm", "Building_DEHE06180000ugtS", "way/192974252"):
            hb = handles.get(bid_st)
            fr_st, L_st = _best_clear_face(hb, min_len=6.5, proj_chk=1.45)
            if fr_st is not None and L_st <= 32.0:
                _add_entry_stoop_and_mail(sc, fr_st, L_st * 0.26, hb.plinth_top_y, hb.floor_h,
                                          frame_mat="WhiteFrameDE", with_canopy=True)
        placed = list(existing_trees)
        ne_trees = (
            (1642.0, -6484.0, "linden", 1.18), (1664.0, -6472.0, "oak", 1.22),
            (1700.0, -6468.0, "linden", 1.15), (1728.0, -6458.0, "birch", 1.08),
            (1752.0, -6476.0, "oak", 1.18), (1782.0, -6484.0, "linden", 1.14),
            (1816.0, -6470.0, "linden", 1.16),
            (1776.0, -6524.0, "birch", 1.06), (1744.0, -6534.0, "linden", 1.14),
            (1712.0, -6522.0, "oak", 1.16), (1680.0, -6536.0, "linden", 1.10),
            (1648.0, -6554.0, "oak", 1.15), (1656.0, -6588.0, "linden", 1.12),
            (1692.0, -6578.0, "birch", 1.06), (1728.0, -6588.0, "oak", 1.18),
            (1764.0, -6574.0, "linden", 1.12), (1802.0, -6582.0, "linden", 1.16),
            (1690.0, -6626.0, "oak", 1.20), (1738.0, -6622.0, "linden", 1.14),
            (1784.0, -6628.0, "linden", 1.16),
            # Cycle 4 NE slope trees
            (1673.6, -6623.8, "oak", 1.16), (1744.2, -6441.9, "linden", 1.14),
            (1782.1, -6555.5, "birch", 1.08), (1794.2, -6473.8, "oak", 1.18),
            (1693.2, -6468.8, "linden", 1.12), (1705.2, -6429.4, "oak", 1.16),
            (1761.8, -6639.1, "linden", 1.12), (1657.2, -6644.2, "oak", 1.14),
            (1657.9, -6681.2, "linden", 1.10), (1727.2, -6432.9, "birch", 1.06),
            (1710.9, -6449.6, "linden", 1.12), (1679.1, -6605.9, "oak", 1.14),
            (1696.9, -6561.3, "linden", 1.10), (1722.8, -6541.4, "oak", 1.14),
            (1726.6, -6679.9, "linden", 1.12), (1635.7, -6469.2, "birch", 1.06),
            (1665.2, -6557.2, "linden", 1.10), (1761.9, -6534.8, "oak", 1.14),
            # Cycle 5: 2nd-row native street/courtyard trees (0 baked GLB tris, validated clear spots across NE quarter)
            (1802.4, -6610.7, "linden", 1.18), (1735.7, -6543.4, "oak", 1.20),
            (1800.1, -6599.8, "linden", 1.15), (1659.8, -6418.3, "birch", 1.08),
            (1712.6, -6539.6, "linden", 1.16), (1774.9, -6663.9, "oak", 1.20),
            (1804.4, -6415.9, "linden", 1.15), (1669.3, -6670.8, "oak", 1.18),
            (1787.9, -6538.5, "birch", 1.08), (1751.8, -6668.2, "linden", 1.18),
            (1739.7, -6636.1, "oak", 1.20), (1761.9, -6487.9, "linden", 1.14),
            (1776.8, -6441.6, "birch", 1.08), (1651.5, -6430.7, "oak", 1.18),
            (1715.6, -6460.1, "linden", 1.14), (1774.4, -6479.0, "oak", 1.18),
            (1780.6, -6589.9, "linden", 1.16), (1640.0, -6441.3, "oak", 1.18),
            (1800.6, -6453.8, "birch", 1.08), (1647.2, -6540.4, "linden", 1.14),
            (1791.0, -6549.3, "oak", 1.18), (1644.8, -6661.1, "linden", 1.16),
            (1654.8, -6451.4, "oak", 1.18), (1761.0, -6680.0, "linden", 1.14),
            (1656.6, -6521.2, "birch", 1.06), (1746.6, -6513.5, "oak", 1.16),
            (1785.6, -6495.8, "linden", 1.14), (1788.2, -6411.9, "oak", 1.18),
            (1734.1, -6466.7, "linden", 1.14), (1800.9, -6561.0, "birch", 1.06),
            (1737.1, -6429.7, "linden", 1.14), (1746.2, -6415.0, "oak", 1.16),
            (1810.7, -6531.8, "linden", 1.14), (1675.1, -6662.2, "oak", 1.18),
        )
        for idx_t, (tx, tz, spc, tsc) in enumerate(ne_trees):
            _add_safe_tree(sc, tx, tz, spc, tsc, (idx_t * 43.0) % 360.0, placed, min_sep=7.0, pad=1.1)
        _add_safe_lamp_row(sc, [(1712.0, -6458.0), (1778.0, -6460.0), (1810.0, -6466.0),
                                (1742.0, -6636.0), (1686.0, -6632.0),
                                (1660.0, -6580.0), (1650.0, -6516.0)], spacing=40.0, height=7.8)
        for bx, bz, byaw in ((1654.0, -6470.0, 10.0), (1734.0, -6454.0, 170.0),
                             (1800.0, -6480.0, 20.0), (1704.0, -6586.0, 15.0),
                             (1786.0, -6580.0, 185.0), (1704.0, -6632.0, 160.0),
                             (1780.0, -6636.0, 190.0)):
            _add_safe_bench(sc, bx, bz, byaw, pad=0.75)
        for px, pz, sd in ((1676.0, -6478.0, 7001), (1760.0, -6468.0, 7002),
                           (1832.0, -6480.0, 7003), (1700.0, -6566.0, 7004),
                           (1762.0, -6568.0, 7005), (1830.0, -6560.0, 7006),
                           (1722.0, -6620.0, 7007), (1820.0, -6624.0, 7008)):
            _add_safe_planter(sc, px, pz, 0.0, seed=sd, pad=0.85)
        for bx, bz in ((1668.0, -6472.0), (1680.0, -6472.0), (1722.0, -6462.0),
                       (1758.0, -6458.0)):
            _add_safe_bollard(sc, bx, bz, 0.0, pad=0.4)
        _add_safe_stvo(sc, 1662.0, -6462.0, 85.0, "Z205")
        _add_safe_stvo(sc, 1756.0, -6452.0, 270.0, "Z205")
        _add_safe_stvo(sc, 1716.0, -6608.0, 0.0, "Z205")
        for sd, hpts in (
            (7101, [(1650.0, -6456.0), (1662.0, -6456.0)]),
            (7102, [(1740.0, -6446.0), (1752.0, -6446.0)]),
            (7103, [(1692.0, -6602.0), (1704.0, -6602.0)]),
            (7105, [(1782.0, -6556.0), (1794.0, -6556.0)]),
        ):
            _add_compact_hedge(sc, hpts, height=1.05, width=0.78, seed=sd)
        # Cycle 4: sidewalk cafe terraces with bistro tables, chairs & parasols along Wilhelmshoeher Allee
        _add_cafe_terrace(sc, 1680.0, -6650.0, 32.0, 2, "SpaParasolDE", 801)
        n_c1 = _add_cafe_terrace(sc, 1650.0, -6530.0, 15.0, 2, "SpaTerracottaDE", 802)
        n_c2 = _add_cafe_terrace(sc, 1700.0, -6508.0, 20.0, 2, "SpaParasolDE", 803)
        n_c3 = _add_cafe_terrace(sc, 1655.0, -6570.0, 30.0, 2, "SpaTerracottaDE", 804)
        n_c4 = _add_cafe_terrace(sc, 1730.0, -6590.0, 20.0, 1, "SpaParasolDE", 805)
        print(f"  [KS-021] NE Alee cafe tables placed: {n_c1 + n_c2 + n_c3 + n_c4}")
        # decorative low garden / terrace boundary fences near cafes
        n_f1 = _add_garden_fence(sc, (1638.0, -6530.0), (1652.0, -6530.0))
        n_f2 = _add_garden_fence(sc, (1650.0, -6564.0), (1662.0, -6564.0))
        n_f3 = _add_garden_fence(sc, (1694.0, -6502.0), (1708.0, -6502.0))
        print(f"  [KS-021] NE Allee garden fences placed: {n_f1 + n_f2 + n_f3}")
    elif key == "hr_gutshof_east":
        skip_ids = {"Building_DEHE06180000ugui", "Building_DEHE06180000ugus", "Building_DEHE06180000ugux", "Building_DEHE06180000ugul"}
        for b in zone_blds:
            if b["id"] == "Building_DEHE06180000ugui":
                _add_hr_studio_bespoke(sc, b)
                built_count += 1
                continue
            if b["id"] == "Building_DEHE06180000ugus":
                _add_gutshof_bespoke(sc, b)
                built_count += 1
                continue
            if b["id"] == "Building_DEHE06180000ugux":
                _add_hr_office_bespoke(sc, b)
                built_count += 1
                continue
            if b["id"] == "Building_DEHE06180000ugul":
                continue
            _add_period_building(sc, b, bbox, len(sc.building_records), hero_style=(b["area_m2"] >= 220.0))
            built_count += 1
        # 43 m HR broadcast mast at real LoD2 tower point
        _add_broadcast_mast_43m(sc, 1898.1, -6644.4)
        placed = list(existing_trees)
        hr_trees = (
            (1848.0, -6486.0, "oak", 1.22), (1876.0, -6478.0, "linden", 1.12),
            (1880.0, -6516.0, "linden", 1.15), (1848.0, -6528.0, "oak", 1.20),
            (1812.0, -6516.0, "linden", 1.12),
            (1840.0, -6566.0, "oak", 1.20), (1878.0, -6572.0, "linden", 1.12),
            (1830.0, -6618.0, "oak", 1.20), (1874.0, -6622.0, "linden", 1.14),
            # Cycle 4 HR east slope trees
            (1842.1, -6659.0, "oak", 1.16), (1861.1, -6535.3, "linden", 1.12),
            (1823.8, -6639.5, "birch", 1.06), (1835.6, -6771.2, "linden", 1.12),
            (1890.7, -6693.9, "oak", 1.16), (1857.5, -6577.9, "linden", 1.12),
            (1852.5, -6652.0, "birch", 1.06), (1854.7, -6462.2, "linden", 1.12),
            (1873.0, -6492.4, "oak", 1.16), (1884.7, -6836.2, "linden", 1.14),
            (1821.0, -6788.1, "oak", 1.16), (1821.1, -6588.7, "linden", 1.12),
        )
        for idx_t, (tx, tz, spc, tsc) in enumerate(hr_trees):
            _add_safe_tree(sc, tx, tz, spc, tsc, (idx_t * 43.0) % 360.0, placed, min_sep=7.0, pad=1.1)
        _add_safe_lamp_row(sc, [(1842.0, -6466.0), (1880.0, -6510.0), (1876.0, -6574.0),
                                (1852.0, -6634.0)], spacing=40.0, height=7.8)
        for bx, bz, byaw in ((1868.0, -6510.0, 190.0), (1866.0, -6582.0, 10.0),
                             (1850.0, -6632.0, 15.0)):
            _add_safe_bench(sc, bx, bz, byaw, pad=0.75)
        for bx, bz in ((1870.0, -6530.0),):
            _add_safe_bollard(sc, bx, bz, 0.0, pad=0.4)
        _add_safe_stvo(sc, 1846.0, -6482.0, 90.0, "Z101")
        _add_safe_stvo(sc, 1876.0, -6556.0, 180.0, "Z205")
        _add_compact_hedge(sc, [(1826.0, -6606.0), (1838.0, -6606.0)], height=1.05, width=0.78, seed=7104)
        # Safe flat-ish zebra crossing across HR service road 61842 (grade 1.2%)
        try:
            sc.add_crosswalk((1824.0, -6671.5), (1827.5, -6685.0), width=3.0, style="zebra")
        except Exception:
            pass
        # Smooth 2-pt granite curb segment along flat HR road edge
        sc.add_curb_ribbon([(1854.0, -6673.8), (1846.0, -6674.6)], curb_h=0.12, width=0.18, skirt_depth=0.26, style="granite_de", guard_asphalt=True)

    glb = _glb_path(eid)
    rep_geom = _export_scene(sc, glb, max_mib=max_mib, target_tris=target_tris)
    # Build report-compatible dict
    rep = {
        "size_mib": rep_geom["size_mib"],
        "triangles": rep_geom["tris"],
        "verts": rep_geom["verts"],
        "tree_instances": list(sc.tree_instances),
        "collision_boxes": list(sc.collision_boxes),
        "masks": list(sc.masks),
        "buildings_modeled": built_count,
    }
    print(f"[KS-021] {eid}: {rep['size_mib']} MiB tris={rep['triangles']} trees={len(rep['tree_instances'])} blds={built_count}")
    return {
        "scene": sc,
        "id": eid,
        "name": ename,
        "glb": glb,
        "report": rep,
        "extra_masks": extra_masks,
    }


def _collect_existing_trees() -> list[tuple[float, float]]:
    import json
    out = []
    if not os.path.exists(ksh.LANDMARKS_JSON):
        return out
    try:
        data = json.load(open(ksh.LANDMARKS_JSON, "r", encoding="utf-8"))
    except Exception:
        return out
    for b in data.get("buildings", []) or []:
        if b.get("sectorId") == SECTOR_ID:
            continue
        bid = str(b.get("id", "")).lower()
        glb = os.path.basename(str(b.get("glb") or "")).lower()
        if "_tree_" in bid or "tree_" in glb:
            tx, tz = float(b.get("x", 0.0) or 0.0), float(b.get("z", 0.0) or 0.0)
            if 1330.0 <= tx <= 1920.0 and -7120.0 <= tz <= -6380.0:
                out.append((tx, tz))
    return out


def build_all() -> None:
    os.makedirs(os.path.join(ASSETS_DIR, "landmarks"), exist_ok=True)
    gt = kbk.load_sector_gt(SECTOR_ID)
    all_blds = gt["buildings"]
    existing_trees = _collect_existing_trees()

    def grp(b: dict) -> str:
        x, z = b["cx"], b["cz"]
        if 1625.0 <= x < 1815.0 and -6890.0 <= z < -6690.0:
            return "therme_hero"
        if -7100.0 <= z < -6890.0:
            return "park_tram_depot"
        if 1350.0 <= x < 1625.0 and -6890.0 <= z < -6650.0:
            return "klinik_west"
        if 1350.0 <= x < 1625.0 and -6650.0 <= z <= -6400.0:
            return "mulang_nw"
        if x >= 1815.0:
            return "hr_gutshof_east"
        return "allee_ne"

    groups: dict[str, list[dict]] = {k: [] for k in ("therme_hero", "park_tram_depot", "klinik_west", "mulang_nw", "allee_ne", "hr_gutshof_east")}
    for b in all_blds:
        groups[grp(b)].append(b)
    for k, v in groups.items():
        print(f"[KS-021] group {k}: {len(v)} buildings")

    cfg = [
        ("therme_hero", "ks021_therme_hero", "KS-021 Kurhessen-Therme Hero & Wilhelmshoehe Spa Quarter",
         (1745.0, -6785.0), 270.0,
         [{"minX": 1625.25, "maxX": 1815.0, "minZ": -6890.0, "maxZ": -6690.25}], 50000, 3.30),
        ("park_tram_depot", "ks021_park_tram_depot", "KS-021 Bergpark Besucherzentrum, Tram Terminus & Rail Depot",
         (1620.0, -6995.0), 420.0,
         [{"minX": 1350.25, "maxX": 1899.75, "minZ": -7099.75, "maxZ": -6890.0}], 48000, 3.10),
        ("klinik_west", "ks021_klinik_west", "KS-021 Habichtswald Klinik & Hotel Burgfeld West Slopes",
         (1488.0, -6775.0), 320.0,
         [{"minX": 1350.25, "maxX": 1625.0, "minZ": -6890.0, "maxZ": -6650.0}], 46000, 3.30),
        ("mulang_nw", "ks021_mulang_nw", "KS-021 Mulang & Burgfeldstrasse Residential Quarter",
         (1488.0, -6525.0), 360.0,
         [{"minX": 1350.25, "maxX": 1625.0, "minZ": -6650.0, "maxZ": -6400.25}], 46000, 3.10),
        ("allee_ne", "ks021_allee_ne", "KS-021 Wilhelmshoeher Allee North-East Quarter & Cafes",
         (1720.0, -6560.0), 300.0,
         [{"minX": 1625.0, "maxX": 1815.0, "minZ": -6690.0, "maxZ": -6400.25}], 42000, 3.30),
        ("hr_gutshof_east", "ks021_hr_gutshof_east", "KS-021 Hessischer Rundfunk Campus, Gutshof & Broadcast Mast",
         (1862.0, -6700.0), 260.0,
         [{"minX": 1815.0, "maxX": 1899.75, "minZ": -6890.0, "maxZ": -6400.25}], 46000, 3.30),
    ]

    built_specs = []
    for key, eid, ename, axz, rad, masks, ttris, mmib in cfg:
        spec = _build_block(gt, key, eid, ename, axz, rad, groups[key], masks, existing_trees, ttris, max_mib=mmib)
        built_specs.append(spec)

    print("[KS-021] Registering all 6 sub-block scenes + native trees atomically...")
    res = kbk.register_sector_scenes(
        SECTOR_ID,
        built_specs,
        supersedes=gt["sector"]["existing_landmark_ids"],
    )
    summary = {k: v for k, v in res.items() if k in ("sector_id", "total_buildings", "registered", "replaced_sector_entries", "removed_legacy_superseded")} if isinstance(res, dict) else res
    print("[KS-021] Registered:", summary)


if __name__ == "__main__":
    build_all()
