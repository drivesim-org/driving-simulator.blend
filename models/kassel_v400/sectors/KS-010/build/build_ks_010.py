#!/usr/bin/env python3
"""
KS-010 -- Orangerie / Karlsaue East (Tier 1 Hero) -- Cycle 1 Builder.
Builds 4 disjoint sub-block GLBs (<= 3.45 MiB each) into docs/game_assets/landmarks/:
  1. ks010_orangerie_palace.glb  (Block A: x 6801..6995, z -6519..-6400)
     - Orangerie Kassel: Baroque 5-section palace (W/E corner pavilions, SW/NE tall
       arched gallery wings, central gabled risalit pavilion), warm ochre walls,
       sandstone pilasters/cornices/pediments/urns, slate hip roofs, grand terrace,
       retaining wall, central double/double-flight stone staircase, sphinx/urn piers.
     - Marmorbad: 5-vertex Baroque pavilion, arched windows, slate pyramid + lantern,
       columned portico with pediment & steps.
     - SW Kuechengraben basin: water sheet + sandstone quay retaining walls.
  2. ks010_karlswiese_park.glb   (Block B: x 6801..6995, z -6399..-6101)
     - Kuechenpavillon: 5-vertex Baroque garden pavilion with cupola/lantern.
     - Karlswiese formal Baroque parterre: gravel axial & cross paths, central
       sandstone fountain roundel, trimmed organic alpha-MASK hedges, native trees.
  3. ks010_fulda_east.glb        (Block C: x 6996..7249, z -6519..-6371)
     - Spitzhacke (Claes Oldenburg) tilted giant pickaxe sculpture + plinth/deck.
     - Fulda river south water sheet, west-bank promenade, Ahoi! Bootsverleih
       boathouse/jetty/boats, matched LoD2 urban blocks.
  4. ks010_auedamm_blocks.glb    (Block D: x 6996..7249, z -6370..-6101)
     - Fulda river north water sheet, Casseler Kanu-Club, Auedamm promenade,
       Orangerie NVV bus stops, matched LoD2 urban blocks + trees/lamps.

Strictly ASCII / English (zero Cyrillic). Grounded on live FSB terrain.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import random
import sys

ROOT = "/home/user/Projects/drivesim/driving-simulator.blend"
for _p in (
    ROOT + "/models/baunatal_redzone_v300",
    ROOT + "/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

# Import PIL & mapkit BEFORE kassel_sector_helpers (which prepends python3.14 venv site-packages)
import PIL  # noqa: F401
from PIL import Image, ImageDraw, ImageFont
from mapkit import MapScene, furniture_de

if (ROOT + "/models/kassel_v400/tools") not in sys.path:
    sys.path.insert(0, ROOT + "/models/kassel_v400/tools")
import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh

SECTOR_ID = "KS-010"
SDIR = ROOT + "/models/kassel_v400/sectors/KS-010"
EXPORTS_DIR = SDIR + "/exports"
LANDMARK_OUT = ROOT + "/docs/game_assets/landmarks"
os.makedirs(EXPORTS_DIR, exist_ok=True)
os.makedirs(LANDMARK_OUT, exist_ok=True)

# Orangerie aligned frame: +u along SW->NE gallery axis, +v toward Karlswiese
OR_C0 = (6906.65, -6435.0)
OR_U = (0.8731, 0.4876)
OR_V = (-0.4876, 0.8731)


def st_w(s: float, t: float) -> tuple[float, float]:
    return (
        OR_C0[0] + s * OR_U[0] + t * OR_V[0],
        OR_C0[1] + s * OR_U[1] + t * OR_V[1],
    )


def st_rect(s0: float, s1: float, t0: float, t1: float) -> list[tuple[float, float]]:
    return [st_w(s0, t0), st_w(s1, t0), st_w(s1, t1), st_w(s0, t1)]


def q(p):
    return (round(float(p[0]), 2), round(float(p[1]), 2))


# ---------------------------------------------------------------------------
# Custom materials (solid linear RGB -> tiny GLB footprint, warm Baroque palette)
# ---------------------------------------------------------------------------

def register_ks010_mats(sc: MapScene) -> None:
    mb = sc.mat_bank
    mb.register_solid_mat("KS010_OchreWallDE", (0.55, 0.32, 0.10), 0.85, 0.0, 0.22)
    mb.register_solid_mat("KS010_OchreLightDE", (0.66, 0.42, 0.15), 0.84, 0.0, 0.22)
    mb.register_solid_mat("KS010_SandstoneDE", (0.56, 0.45, 0.30), 0.80, 0.0, 0.25)
    mb.register_solid_mat("KS010_SandstoneWarmDE", (0.44, 0.33, 0.19), 0.82, 0.0, 0.24)
    mb.register_solid_mat("KS010_SandstoneDarkDE", (0.34, 0.25, 0.15), 0.86, 0.0, 0.20)
    mb.register_solid_mat("KS010_LightStoneDE", (0.67, 0.61, 0.50), 0.72, 0.0, 0.24)
    mb.register_solid_mat("KS010_SlateDarkDE", (0.07, 0.09, 0.12), 0.62, 0.05, 0.30)
    mb.register_solid_mat("KS010_BronzeGreenDE", (0.16, 0.34, 0.28), 0.50, 0.35, 0.35)
    mb.register_solid_mat("KS010_GoldDE", (0.80, 0.58, 0.14), 0.38, 0.75, 0.40)
    mb.register_solid_mat("KS010_WindowGlassDE", (0.05, 0.08, 0.11), 0.16, 0.12, 0.55)
    mb.register_solid_mat("KS010_WindowFrameDE", (0.74, 0.68, 0.56), 0.60, 0.0, 0.25)
    mb.register_solid_mat("KS010_GravelDE", (0.41, 0.35, 0.25), 0.93, 0.0, 0.14)
    mb.register_solid_mat("KS010_ParterreSandDE", (0.50, 0.41, 0.27), 0.92, 0.0, 0.14)
    mb.register_solid_mat("KS010_ParterreEarthDE", (0.17, 0.13, 0.06), 0.96, 0.0, 0.10)
    mb.register_solid_mat("KS010_WaterDE", (0.04, 0.09, 0.08), 0.14, 0.05, 0.60)
    mb.register_solid_mat("KS010_TimberDE", (0.32, 0.21, 0.12), 0.78, 0.0, 0.18)
    mb.register_solid_mat("KS010_SpitzhackeDE", (0.42, 0.14, 0.07), 0.72, 0.16, 0.28)
    mb.register_solid_mat("KS010_SpitzhackeDarkDE", (0.27, 0.09, 0.05), 0.76, 0.18, 0.26)
    mb.register_solid_mat("KS010_SpitzhackeRustLightDE", (0.50, 0.21, 0.085), 0.80, 0.12, 0.22)
    mb.register_solid_mat("KS010_SpitzhackeRustDarkDE", (0.20, 0.065, 0.035), 0.86, 0.20, 0.20)
    mb.register_solid_mat("KS010_SpitzhackeFilletDE", (0.36, 0.13, 0.06), 0.66, 0.26, 0.30)
    mb.register_solid_mat("KS010_AptOchreDE", (0.56, 0.43, 0.24), 0.86, 0.0, 0.22)
    mb.register_solid_mat("KS010_AptSandstoneDE", (0.63, 0.53, 0.38), 0.86, 0.0, 0.22)
    mb.register_solid_mat("KS010_AptSageDE", (0.38, 0.44, 0.33), 0.86, 0.0, 0.20)
    mb.register_solid_mat("KS010_AptTerracottaDE", (0.52, 0.30, 0.20), 0.88, 0.0, 0.20)
    mb.register_solid_mat("KS010_PlaqueBrassDE", (0.58, 0.44, 0.16), 0.45, 0.65, 0.35)
    mb.register_solid_mat("KS010_PlaqueBlueDE", (0.13, 0.27, 0.50), 0.52, 0.18, 0.30)
    mb.register_solid_mat("KS010_BikeRackSteelDE", (0.24, 0.26, 0.28), 0.48, 0.75, 0.35)
    mb.register_solid_mat("KS010_WaterJetDE", (0.55, 0.68, 0.72), 0.18, 0.05, 0.65)
    mb.register_solid_mat("KS010_SignAwningDE", (0.14, 0.24, 0.36), 0.85, 0.0, 0.18)
    mb.register_solid_mat("KS010_SignAwningRedDE", (0.42, 0.10, 0.08), 0.85, 0.0, 0.18)
    mb.register_solid_mat("KS010_RiverstoneDE", (0.30, 0.27, 0.23), 0.90, 0.0, 0.18)
    # Cycle 5 materials: Orangery tubs, Ahoi boats/cafe, lifebuoys, per-block urban fascia accents
    mb.register_solid_mat("KS010_TubWoodDE", (0.26, 0.15, 0.07), 0.74, 0.0, 0.20)
    mb.register_solid_mat("KS010_TubBandDE", (0.09, 0.09, 0.10), 0.52, 0.58, 0.30)
    mb.register_solid_mat("KS010_CitrusOrangeDE", (0.86, 0.40, 0.04), 0.52, 0.0, 0.25)
    mb.register_solid_mat("KS010_CitrusLeafDE", (0.11, 0.26, 0.08), 0.86, 0.0, 0.18)
    mb.register_solid_mat("KS010_CitrusLeafLightDE", (0.19, 0.37, 0.10), 0.86, 0.0, 0.18)
    mb.register_solid_mat("KS010_CafeCanvasDE", (0.79, 0.71, 0.55), 0.88, 0.0, 0.18)
    mb.register_solid_mat("KS010_CafeCanvasRedDE", (0.58, 0.16, 0.10), 0.88, 0.0, 0.18)
    mb.register_solid_mat("KS010_AhoiBlueDE", (0.06, 0.24, 0.42), 0.62, 0.05, 0.28)
    mb.register_solid_mat("KS010_AhoiYellowDE", (0.78, 0.56, 0.08), 0.65, 0.0, 0.24)
    mb.register_solid_mat("KS010_LifebuoyRedDE", (0.76, 0.13, 0.04), 0.54, 0.0, 0.28)
    mb.register_solid_mat("KS010_FasciaBurgundyDE", (0.36, 0.06, 0.08), 0.78, 0.0, 0.22)
    mb.register_solid_mat("KS010_FasciaForestDE", (0.07, 0.22, 0.12), 0.78, 0.0, 0.22)
    mb.register_solid_mat("KS010_FasciaOchreDE", (0.58, 0.37, 0.06), 0.80, 0.0, 0.22)
    mb.register_solid_mat("KS010_FasciaCreamDE", (0.73, 0.67, 0.53), 0.76, 0.0, 0.22)
    mb.register_solid_mat("KS010_FasciaNavyDE", (0.07, 0.13, 0.28), 0.78, 0.0, 0.22)
    mb.register_solid_mat("KS010_SpitzhackeRustMidDE", (0.31, 0.098, 0.046), 0.78, 0.16, 0.24)
    # Cycle 6 materials: Ahoi deck weathered planks & riverstone quay coping
    mb.register_solid_mat("KS010_DeckWoodLightDE", (0.39, 0.26, 0.13), 0.80, 0.0, 0.18)
    mb.register_solid_mat("KS010_QuayBasaltDE", (0.21, 0.20, 0.18), 0.90, 0.0, 0.16)
    # Cycle 7 materials: weathered mooring rope for Ahoi jetty bollards
    mb.register_solid_mat("KS010_RopeTanDE", (0.50, 0.41, 0.27), 0.94, 0.0, 0.12)
    # Cycle 8 materials: deeper carved swag relief shadows, subtle warm boathouse wall-lamps, roof dormers
    mb.register_solid_mat("KS010_SwagCarvedDE", (0.45, 0.34, 0.18), 0.82, 0.0, 0.22)
    mb.register_solid_mat("KS010_SwagShadowDE", (0.16, 0.11, 0.055), 0.90, 0.0, 0.14)
    mb.register_solid_mat("KS010_WarmLampGlowDE", (0.95, 0.70, 0.32), 0.26, 0.0, 0.48)
    mb.register_solid_mat("KS010_DormerSlateDE", (0.12, 0.14, 0.17), 0.68, 0.06, 0.26)
    mb.register_solid_mat("KS010_DormerTrimDE", (0.58, 0.50, 0.36), 0.80, 0.0, 0.22)
    # Cycle 11 materials: subtle solid tonal variation for distant eastern residential slabs (budget-neutral)
    mb.register_solid_mat("KS010_AptCreamWarmDE", (0.66, 0.56, 0.40), 0.86, 0.0, 0.22)
    mb.register_solid_mat("KS010_AptGreyWarmDE", (0.55, 0.52, 0.47), 0.86, 0.0, 0.22)
    mb.register_solid_mat("KS010_AptBrickMutedDE", (0.44, 0.25, 0.19), 0.88, 0.0, 0.20)


# ---------------------------------------------------------------------------
# World-space geometry helpers (all faces oriented outward via out_w)
# ---------------------------------------------------------------------------

def quad_w(sc, p0, p1, p2, p3, mat, out_w=None, smooth=False):
    locs = [sc.to_local(*p) for p in (p0, p1, p2, p3)]
    if out_w is not None:
        o = (out_w[0], -out_w[2], out_w[1])
        e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
        e2 = (locs[3][0] - locs[0][0], locs[3][1] - locs[0][1], locs[3][2] - locs[0][2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        if nx * o[0] + ny * o[1] + nz * o[2] < 0.0:
            locs = [locs[3], locs[2], locs[1], locs[0]]
    sc.mesh.add_quad_auto_uv(locs[0], locs[1], locs[2], locs[3], mat, smooth=smooth)


def tri_w(sc, p0, p1, p2, mat, out_w=None, smooth=False):
    locs = [sc.to_local(*p) for p in (p0, p1, p2)]
    if out_w is not None:
        o = (out_w[0], -out_w[2], out_w[1])
        e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
        e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1], locs[2][2] - locs[0][2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        if nx * o[0] + ny * o[1] + nz * o[2] < 0.0:
            locs = [locs[0], locs[2], locs[1]]
    idxs = [sc.mesh.add_vert(*p) for p in locs]
    sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)], smooth=smooth)


def box_w(sc, x0, x1, z0, z1, y0, y1, mat, skip_bottom=True):
    if x1 < x0:
        x0, x1 = x1, x0
    if z1 < z0:
        z0, z1 = z1, z0
    if y1 < y0:
        y0, y1 = y1, y0
    ax, ay, az = sc.anchor_x, sc.anchor_y, sc.anchor_z
    sc.mesh.add_box_world((x0 - ax, az - z1, y0 - ay), (x1 - ax, az - z0, y1 - ay), mat, skip_bottom=skip_bottom)


def st_box(sc, s0, s1, t0, t1, y0, y1, mat, top_mat=None, skip_bottom=True, skip_top=False):
    c = st_rect(s0, s1, t0, t1)
    cx = sum(p[0] for p in c) / 4.0
    cz = sum(p[1] for p in c) / 4.0
    for i in range(4):
        a = c[i]
        b = c[(i + 1) % 4]
        mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        ex, ez = b[0] - a[0], b[1] - a[1]
        nx, nz = ez, -ex
        if nx * (mx - cx) + nz * (mz - cz) < 0.0:
            nx, nz = -nx, -nz
        quad_w(sc, (a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1]), mat, out_w=(nx, 0.0, nz))
    if not skip_top:
        tm = top_mat or mat
        quad_w(sc, (c[0][0], y1, c[0][1]), (c[1][0], y1, c[1][1]), (c[2][0], y1, c[2][1]), (c[3][0], y1, c[3][1]), tm, out_w=(0.0, 1.0, 0.0))
    if not skip_bottom:
        quad_w(sc, (c[0][0], y0, c[0][1]), (c[3][0], y0, c[3][1]), (c[2][0], y0, c[2][1]), (c[1][0], y0, c[1][1]), mat, out_w=(0.0, -1.0, 0.0))


def cyl_3d(sc, p0, p1, r0, r1, mat, segs=10, cap_top=True, cap_bottom=False, smooth=True):
    ax = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    L = math.sqrt(ax[0] ** 2 + ax[1] ** 2 + ax[2] ** 2)
    if L < 1e-6:
        return
    a = (ax[0] / L, ax[1] / L, ax[2] / L)
    up = (0.0, 1.0, 0.0) if abs(a[1]) < 0.9 else (1.0, 0.0, 0.0)
    ux = a[1] * up[2] - a[2] * up[1]
    uy = a[2] * up[0] - a[0] * up[2]
    uz = a[0] * up[1] - a[1] * up[0]
    ul = math.sqrt(ux * ux + uy * uy + uz * uz)
    u = (ux / ul, uy / ul, uz / ul)
    vx = a[1] * u[2] - a[2] * u[1]
    vy = a[2] * u[0] - a[0] * u[2]
    vz = a[0] * u[1] - a[1] * u[0]
    v = (vx, vy, vz)
    ring0, ring1 = [], []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        ca, sa = math.cos(ang), math.sin(ang)
        dx = u[0] * ca + v[0] * sa
        dy = u[1] * ca + v[1] * sa
        dz = u[2] * ca + v[2] * sa
        ring0.append((p0[0] + dx * r0, p0[1] + dy * r0, p0[2] + dz * r0))
        ring1.append((p1[0] + dx * r1, p1[1] + dy * r1, p1[2] + dz * r1))
    for i in range(segs):
        j = (i + 1) % segs
        ang_m = 2.0 * math.pi * (i + 0.5) / segs
        dx = u[0] * math.cos(ang_m) + v[0] * math.sin(ang_m)
        dy = u[1] * math.cos(ang_m) + v[1] * math.sin(ang_m)
        dz = u[2] * math.cos(ang_m) + v[2] * math.sin(ang_m)
        quad_w(sc, ring0[i], ring0[j], ring1[j], ring1[i], mat, out_w=(dx, dy, dz), smooth=smooth)
    if cap_top and r1 > 0.01:
        for i in range(segs):
            j = (i + 1) % segs
            tri_w(sc, p1, ring1[i], ring1[j], mat, out_w=(a[0], a[1], a[2]))
    if cap_bottom and r0 > 0.01:
        for i in range(segs):
            j = (i + 1) % segs
            tri_w(sc, p0, ring0[j], ring0[i], mat, out_w=(-a[0], -a[1], -a[2]))


def add_urn(sc, wx, wz, y_base, scale=1.0, mat_ped="KS010_SandstoneDE", mat_vase="KS010_LightStoneDE"):
    """Bolder Baroque pedestal + turned urn with cornice cap, shoulder collar & flame finial."""
    hp = 0.72 * scale
    box_w(sc, wx - 0.42 * scale, wx + 0.42 * scale, wz - 0.42 * scale, wz + 0.42 * scale, y_base, y_base + 0.22 * scale, mat_ped)
    box_w(sc, wx - 0.33 * scale, wx + 0.33 * scale, wz - 0.33 * scale, wz + 0.33 * scale, y_base + 0.22 * scale, y_base + hp, mat_ped)
    box_w(sc, wx - 0.48 * scale, wx + 0.48 * scale, wz - 0.48 * scale, wz + 0.48 * scale, y_base + hp, y_base + hp + 0.15 * scale, "KS010_SandstoneDarkDE" if mat_ped == "KS010_SandstoneDE" else mat_ped)
    y0 = y_base + hp + 0.15 * scale
    cyl_3d(sc, (wx, y0, wz), (wx, y0 + 0.24 * scale, wz), 0.24 * scale, 0.17 * scale, mat_vase, segs=6, cap_top=False, smooth=True)
    cyl_3d(sc, (wx, y0 + 0.24 * scale, wz), (wx, y0 + 0.78 * scale, wz), 0.17 * scale, 0.34 * scale, mat_vase, segs=6, cap_top=False, smooth=True)
    cyl_3d(sc, (wx, y0 + 0.78 * scale, wz), (wx, y0 + 1.12 * scale, wz), 0.34 * scale, 0.16 * scale, mat_vase, segs=6, cap_top=False, smooth=True)
    cyl_3d(sc, (wx, y0 + 1.12 * scale, wz), (wx, y0 + 1.28 * scale, wz), 0.16 * scale, 0.25 * scale, mat_vase, segs=6, cap_top=True, smooth=True)
    cyl_3d(sc, (wx, y0 + 1.28 * scale, wz), (wx, y0 + 1.66 * scale, wz), 0.14 * scale, 0.015 * scale, mat_vase, segs=4, cap_top=False, smooth=True)


def add_obelisk_finial(sc, wx, wz, y_base, scale=1.0, mat="KS010_LightStoneDE", mat_base="KS010_SandstoneDE"):
    """Stone obelisk/peak finial for roof corners and terrace ends."""
    box_w(sc, wx - 0.36 * scale, wx + 0.36 * scale, wz - 0.36 * scale, wz + 0.36 * scale, y_base, y_base + 0.26 * scale, mat_base)
    box_w(sc, wx - 0.26 * scale, wx + 0.26 * scale, wz - 0.26 * scale, wz + 0.26 * scale, y_base + 0.26 * scale, y_base + 0.38 * scale, mat)
    cyl_3d(sc, (wx, y_base + 0.36 * scale, wz), (wx, y_base + 1.55 * scale, wz), 0.20 * scale, 0.03 * scale, mat, segs=4, cap_top=False)
    cyl_3d(sc, (wx, y_base + 1.52 * scale, wz), (wx, y_base + 1.78 * scale, wz), 0.10 * scale, 0.02 * scale, "KS010_GoldDE", segs=6, cap_top=True)


def st_pediment(sc, s_c, half_w, t_front, y_base, rise, thick, mat_wall, mat_trim, sign=1.0):
    """Baroque triangular pediment in Orangerie s,t frame (sign=+1 faces +v/SE, sign=-1 faces -v/NW)."""
    t_back = t_front - sign * thick
    pL = st_w(s_c - half_w, t_front)
    pR = st_w(s_c + half_w, t_front)
    pA = st_w(s_c, t_front)
    out_v = (OR_V[0] * sign, 0.0, OR_V[1] * sign)
    tri_w(sc, (pL[0], y_base, pL[1]), (pR[0], y_base, pR[1]), (pA[0], y_base + rise, pA[1]), mat_wall, out_w=out_v)
    pLb = st_w(s_c - half_w, t_back)
    pRb = st_w(s_c + half_w, t_back)
    pAb = st_w(s_c, t_back)
    tri_w(sc, (pLb[0], y_base, pLb[1]), (pRb[0], y_base, pRb[1]), (pAb[0], y_base + rise, pAb[1]), mat_wall, out_w=(-out_v[0], 0.0, -out_v[2]))
    quad_w(sc, (pL[0], y_base, pL[1]), (pA[0], y_base + rise, pA[1]), (pAb[0], y_base + rise, pAb[1]), (pLb[0], y_base, pLb[1]), mat_trim, out_w=(-OR_U[0], 1.0, -OR_U[1]))
    quad_w(sc, (pR[0], y_base, pR[1]), (pRb[0], y_base, pRb[1]), (pAb[0], y_base + rise, pAb[1]), (pA[0], y_base + rise, pA[1]), mat_trim, out_w=(OR_U[0], 1.0, OR_U[1]))
    # Raking cornice beams
    cyl_3d(sc, (pL[0], y_base, pL[1]), (pA[0], y_base + rise, pA[1]), 0.14, 0.14, mat_trim, segs=5, cap_top=True)
    cyl_3d(sc, (pR[0], y_base, pR[1]), (pA[0], y_base + rise, pA[1]), 0.14, 0.14, mat_trim, segs=5, cap_top=True)
    # Decorative medallion on tympanum
    pm = st_w(s_c, t_front + 0.04 * sign)
    p0 = (pm[0], y_base + rise * 0.36, pm[1])
    p1 = (pm[0] + out_v[0] * 0.10, p0[1], pm[1] + out_v[2] * 0.10)
    cyl_3d(sc, p0, p1, 0.52, 0.52, "KS010_BronzeGreenDE", segs=10, cap_top=True)
    cyl_3d(sc, p1, (p1[0] + out_v[0] * 0.08, p1[1], p1[2] + out_v[2] * 0.08), 0.32, 0.32, "KS010_GoldDE", segs=8, cap_top=True)


def add_window_grid_safe(bh, faces_idx, floors, bays, style="arched", recess=0.13):
    for fi in faces_idx:
        try:
            bh.add_window_grid(str(fi), floors=floors, bays=bays, style=style, recess=recess)
        except Exception as exc:
            print("  [warn] window grid failed face", fi, exc)


def add_pilaster_row(sc, s_list, t_face, y0, y1, mat="KS010_SandstoneDE", w=0.55, depth=0.22, sign=1.0):
    for s in s_list:
        if sign > 0:
            t0, t1 = t_face - 0.04, t_face + depth
        else:
            t0, t1 = t_face - depth, t_face + 0.04
        st_box(sc, s - w * 0.5, s + w * 0.5, t0, t1, y0, y1, mat, skip_top=False)


def st_wall_panel(sc, s0, s1, t_face, y0, y1, mat="KS010_OchreWallDE", sign=1.0, lift=0.025):
    """Clean outward-facing facade wall panel along constant t_face (sign=+1 faces +v, -1 faces -v)."""
    p0 = st_w(s0, t_face + sign * lift)
    p1 = st_w(s1, t_face + sign * lift)
    out_w = (OR_V[0] * sign, 0.0, OR_V[1] * sign)
    quad_w(sc, (p0[0], y0, p0[1]), (p1[0], y0, p1[1]), (p1[0], y1, p1[1]), (p0[0], y1, p0[1]), mat, out_w=out_w)


def st_face_window(sc, s_c, t_face, y_bot, y_top, w=1.75, arch_h=0.65, sign=1.0,
                   mat_frame="KS010_SandstoneDE", mat_glass="THA7WindowAtlasDE",
                   surround=0.20, has_pediment=True):
    """Bespoke Baroque round-arched window with sandstone surround, archivolt, keystone, sill & 2x2 mullions.
    Works identically on +v (SE) and -v (NW) facades via outward offset tf(d) = t_face + sign*d."""
    hw = w * 0.5
    sw = surround

    def tf(d):
        return t_face + sign * d

    s_spring = y_top - arch_h
    out_w = (OR_V[0] * sign, 0.0, OR_V[1] * sign)
    # 1. Sandstone surround jambs + projecting sill
    st_box(sc, s_c - hw - sw, s_c - hw, tf(0.02), tf(0.16), y_bot - 0.08, s_spring, mat_frame, skip_top=True)
    st_box(sc, s_c + hw, s_c + hw + sw, tf(0.02), tf(0.16), y_bot - 0.08, s_spring, mat_frame, skip_top=True)
    st_box(sc, s_c - hw - sw - 0.08, s_c + hw + sw + 0.08, tf(0.02), tf(0.23), y_bot - 0.16, y_bot, mat_frame, skip_top=False)
    # 2. Glass + transom + vertical mullion
    pA, pB = st_w(s_c - hw, tf(0.05)), st_w(s_c + hw, tf(0.05))
    quad_w(sc, (pA[0], y_bot, pA[1]), (pB[0], y_bot, pB[1]), (pB[0], y_top, pB[1]), (pA[0], y_top, pA[1]), mat_glass, out_w=out_w)
    pf = st_w(s_c, tf(0.08))
    box_w(sc, pf[0] - 0.05, pf[0] + 0.05, pf[1] - 0.05, pf[1] + 0.05, y_bot, y_top, mat_frame)
    y_tr = y_bot + (y_top - y_bot) * 0.44
    pt0, pt1 = st_w(s_c - hw, tf(0.08)), st_w(s_c + hw, tf(0.08))
    quad_w(sc, (pt0[0], y_tr - 0.05, pt0[1]), (pt1[0], y_tr - 0.05, pt1[1]), (pt1[0], y_tr + 0.05, pt1[1]), (pt0[0], y_tr + 0.05, pt0[1]), mat_frame, out_w=out_w)
    # 3. Segmental sandstone arch head (5-segment archivolt + spandrel infill)
    n_seg = 5
    R = hw + sw
    prev = None
    for k in range(n_seg + 1):
        ang = math.pi * k / n_seg
        cs, sn = math.cos(ang), math.sin(ang)
        s_in = s_c + hw * cs
        y_in = s_spring + arch_h * sn
        s_out = s_c + (hw + sw) * cs
        y_out = s_spring + (arch_h + sw * 1.05) * sn
        if prev is not None:
            ps_in, py_in, ps_out, py_out = prev
            # Front face of archivolt ring at d=0.16
            q0 = st_w(ps_in, tf(0.16)); q1 = st_w(s_in, tf(0.16))
            q2 = st_w(s_out, tf(0.16)); q3 = st_w(ps_out, tf(0.16))
            quad_w(sc, (q0[0], py_in, q0[1]), (q1[0], y_in, q1[1]), (q2[0], y_out, q2[1]), (q3[0], py_out, q3[1]), mat_frame, out_w=out_w)
            # Inner arch soffit (d=0.16 -> d=0.02)
            a0 = st_w(ps_in, tf(0.16)); b0 = st_w(s_in, tf(0.16))
            a1 = st_w(ps_in, tf(0.02)); b1 = st_w(s_in, tf(0.02))
            quad_w(sc, (a1[0], py_in, a1[1]), (b1[0], y_in, b1[1]), (b0[0], y_in, b0[1]), (a0[0], py_in, a0[1]), mat_frame, out_w=(0.0, 1.0, 0.0))
            # Outer arch rim top (d=0.16 -> d=0.04)
            ao = st_w(ps_out, tf(0.16)); bo = st_w(s_out, tf(0.16))
            ao2 = st_w(ps_out, tf(0.04)); bo2 = st_w(s_out, tf(0.04))
            quad_w(sc, (ao2[0], py_out, ao2[1]), (bo2[0], y_out, bo2[1]), (bo[0], y_out, bo[1]), (ao[0], py_out, ao[1]), mat_frame, out_w=(0.0, 1.0, 0.0))
            # Spandrel wall fill above outer arch up to y_top
            if y_top > y_out:
                quad_w(sc, (ao2[0], py_out, ao2[1]), (bo2[0], y_out, bo2[1]), (bo2[0], y_top, bo2[1]), (ao2[0], y_top, ao2[1]), "KS010_OchreWallDE", out_w=out_w)
        prev = (s_in, y_in, s_out, y_out)
    # Side spandrel strips above spring line
    st_wall_panel(sc, s_c - R, s_c - hw, t_face, s_spring, y_top, "KS010_OchreWallDE", sign=sign, lift=0.04)
    st_wall_panel(sc, s_c + hw, s_c + R, t_face, s_spring, y_top, "KS010_OchreWallDE", sign=sign, lift=0.04)
    # 4. Keystone
    st_box(sc, s_c - 0.16, s_c + 0.16, tf(0.02), tf(0.24), s_spring + arch_h - 0.06, s_spring + arch_h + sw + 0.18,
           "KS010_LightStoneDE", skip_top=False)
    # 5. Window pediment / cornice hood
    if has_pediment:
        y_pd = y_top + 0.05
        st_box(sc, s_c - hw - sw - 0.18, s_c + hw + sw + 0.18, tf(0.02), tf(0.22), y_pd, y_pd + 0.14, mat_frame, skip_top=False)
        pL = st_w(s_c - hw - sw - 0.12, tf(0.22))
        pR = st_w(s_c + hw + sw + 0.12, tf(0.22))
        pT = st_w(s_c, tf(0.22))
        tri_w(sc, (pL[0], y_pd + 0.14, pL[1]), (pR[0], y_pd + 0.14, pR[1]), (pT[0], y_pd + 0.14 + 0.42, pT[1]), mat_frame, out_w=out_w)


def st_face_window_lean(sc, s_c, t_face, y_bot, y_top, w=1.82, arch_h=0.66, sign=-1.0,
                        mat_frame="KS010_SandstoneDE", mat_glass="THA7WindowAtlasDE",
                        surround=0.19, has_pediment=True):
    """Vertex-lean Baroque round-arched window for rear/upper secondary elevations (~72 verts)."""
    hw = w * 0.5
    sw = surround
    s_spring = y_top - arch_h
    out_w = (OR_V[0] * sign, 0.0, OR_V[1] * sign)

    def tf(d):
        return t_face + sign * d

    # 1. Sandstone jambs (front face + narrow outer reveal) using face quads
    for side_s in (-1.0, 1.0):
        sa = s_c + side_s * hw
        sb = s_c + side_s * (hw + sw)
        p0f, p1f = st_w(sa, tf(0.15)), st_w(sb, tf(0.15))
        p0b, p1b = st_w(sa, tf(0.02)), st_w(sb, tf(0.02))
        quad_w(sc, (p0f[0], y_bot, p0f[1]), (p1f[0], y_bot, p1f[1]), (p1f[0], s_spring, p1f[1]), (p0f[0], s_spring, p0f[1]), mat_frame, out_w=out_w)
        # inner reveal face
        rev_s = -side_s
        quad_w(sc, (p0f[0], y_bot, p0f[1]), (p0b[0], y_bot, p0b[1]), (p0b[0], s_spring, p0b[1]), (p0f[0], s_spring, p0f[1]),
               mat_frame, out_w=(OR_U[0] * rev_s, 0.0, OR_U[1] * rev_s))
    # 2. Projecting sill (front + bottom)
    sl0, sl1 = st_w(s_c - hw - sw - 0.06, tf(0.21)), st_w(s_c + hw + sw + 0.06, tf(0.21))
    sb0, sb1 = st_w(s_c - hw - sw - 0.06, tf(0.02)), st_w(s_c + hw + sw + 0.06, tf(0.02))
    quad_w(sc, (sl0[0], y_bot - 0.15, sl0[1]), (sl1[0], y_bot - 0.15, sl1[1]), (sl1[0], y_bot, sl1[1]), (sl0[0], y_bot, sl0[1]), mat_frame, out_w=out_w)
    quad_w(sc, (sl0[0], y_bot - 0.15, sl0[1]), (sb0[0], y_bot - 0.15, sb0[1]), (sb1[0], y_bot - 0.15, sb1[1]), (sl1[0], y_bot - 0.15, sl1[1]), mat_frame, out_w=(0.0, -1.0, 0.0))
    # 3. Glass panel + arch fan + mullion & transom
    ga, gb = st_w(s_c - hw, tf(0.05)), st_w(s_c + hw, tf(0.05))
    quad_w(sc, (ga[0], y_bot, ga[1]), (gb[0], y_bot, gb[1]), (gb[0], y_top, gb[1]), (ga[0], y_top, ga[1]), mat_glass, out_w=out_w)
    # Mullion + transom
    gm0, gm1 = st_w(s_c - 0.04, tf(0.09)), st_w(s_c + 0.04, tf(0.09))
    quad_w(sc, (gm0[0], y_bot, gm0[1]), (gm1[0], y_bot, gm1[1]), (gm1[0], y_top, gm1[1]), (gm0[0], y_top, gm0[1]), mat_frame, out_w=out_w)
    y_tr = y_bot + (y_top - y_bot) * 0.44
    gt0, gt1 = st_w(s_c - hw, tf(0.09)), st_w(s_c + hw, tf(0.09))
    quad_w(sc, (gt0[0], y_tr - 0.045, gt0[1]), (gt1[0], y_tr - 0.045, gt1[1]), (gt1[0], y_tr + 0.045, gt1[1]), (gt0[0], y_tr + 0.045, gt0[1]), mat_frame, out_w=out_w)
    # 4. 3-segment archivolt ring + spandrel
    n_seg = 3
    R = hw + sw
    prev = None
    for k in range(n_seg + 1):
        ang = math.pi * k / n_seg
        cs, sn = math.cos(ang), math.sin(ang)
        s_in = s_c + hw * cs
        y_in = s_spring + arch_h * sn
        s_out = s_c + (hw + sw) * cs
        y_out = s_spring + (arch_h + sw * 1.05) * sn
        if prev is not None:
            ps_in, py_in, ps_out, py_out = prev
            q0 = st_w(ps_in, tf(0.15)); q1 = st_w(s_in, tf(0.15))
            q2 = st_w(s_out, tf(0.15)); q3 = st_w(ps_out, tf(0.15))
            quad_w(sc, (q0[0], py_in, q0[1]), (q1[0], y_in, q1[1]), (q2[0], y_out, q2[1]), (q3[0], py_out, q3[1]), mat_frame, out_w=out_w)
            if y_top > y_out:
                quad_w(sc, (q3[0], py_out, q3[1]), (q2[0], y_out, q2[1]), (q2[0], y_top, q2[1]), (q3[0], y_top, q3[1]), "KS010_OchreWallDE", out_w=out_w)
                b1, b2 = st_w(s_out, tf(0.03)), st_w(ps_out, tf(0.03))
                quad_w(sc, (b2[0], py_out, b2[1]), (b1[0], y_out, b1[1]), (q2[0], y_out, q2[1]), (q3[0], py_out, q3[1]), mat_frame, out_w=(0.0, 1.0, 0.0))
        prev = (s_in, y_in, s_out, y_out)
    st_wall_panel(sc, s_c - R, s_c - hw, t_face, s_spring, y_top, "KS010_OchreWallDE", sign=sign, lift=0.04)
    st_wall_panel(sc, s_c + hw, s_c + R, t_face, s_spring, y_top, "KS010_OchreWallDE", sign=sign, lift=0.04)
    # 5. Keystone + cornice hood & small pediment
    kf0, kf1 = st_w(s_c - 0.15, tf(0.22)), st_w(s_c + 0.15, tf(0.22))
    quad_w(sc, (kf0[0], s_spring + arch_h - 0.04, kf0[1]), (kf1[0], s_spring + arch_h - 0.04, kf1[1]),
           (kf1[0], s_spring + arch_h + sw + 0.16, kf1[1]), (kf0[0], s_spring + arch_h + sw + 0.16, kf0[1]), "KS010_LightStoneDE", out_w=out_w)
    if has_pediment:
        y_pd = y_top + 0.05
        h0, h1 = st_w(s_c - hw - sw - 0.16, tf(0.20)), st_w(s_c + hw + sw + 0.16, tf(0.20))
        quad_w(sc, (h0[0], y_pd, h0[1]), (h1[0], y_pd, h1[1]), (h1[0], y_pd + 0.15, h1[1]), (h0[0], y_pd + 0.15, h0[1]), mat_frame, out_w=out_w)
        pL = st_w(s_c - hw - sw - 0.10, tf(0.20)); pR = st_w(s_c + hw + sw + 0.10, tf(0.20)); pT = st_w(s_c, tf(0.20))
        tri_w(sc, (pL[0], y_pd + 0.15, pL[1]), (pR[0], y_pd + 0.15, pR[1]), (pT[0], y_pd + 0.55, pT[1]), mat_frame, out_w=out_w)


def add_baluster_prism(sc, sv, t_c, y0, y1, half_s, half_t, mat, bottom_scale=0.94, top_scale=0.72):
    """Vertex-lean 4-side solid turning baluster post (16 verts, 4 side quads, no hidden caps)."""
    sb, tb = half_s * bottom_scale, half_t * bottom_scale
    st, tt = half_s * top_scale, half_t * top_scale
    # 4 corners at bottom and top in (s, t) local frame
    b00 = st_w(sv - sb, t_c - tb); b10 = st_w(sv + sb, t_c - tb)
    b11 = st_w(sv + sb, t_c + tb); b01 = st_w(sv - sb, t_c + tb)
    t00 = st_w(sv - st, t_c - tt); t10 = st_w(sv + st, t_c - tt)
    t11 = st_w(sv + st, t_c + tt); t01 = st_w(sv - st, t_c + tt)
    quad_w(sc, (b00[0], y0, b00[1]), (b10[0], y0, b10[1]), (t10[0], y1, t10[1]), (t00[0], y1, t00[1]), mat, out_w=(-OR_V[0], 0.0, -OR_V[1]))
    quad_w(sc, (b10[0], y0, b10[1]), (b11[0], y0, b11[1]), (t11[0], y1, t11[1]), (t10[0], y1, t10[1]), mat, out_w=(OR_U[0], 0.0, OR_U[1]))
    quad_w(sc, (b11[0], y0, b11[1]), (b01[0], y0, b01[1]), (t01[0], y1, t01[1]), (t11[0], y1, t11[1]), mat, out_w=(OR_V[0], 0.0, OR_V[1]))
    quad_w(sc, (b01[0], y0, b01[1]), (b00[0], y0, b00[1]), (t00[0], y1, t00[1]), (t01[0], y1, t01[1]), mat, out_w=(-OR_U[0], 0.0, -OR_U[1]))


def st_balustrade_lean(sc, s0, s1, t_c, y_base, h=1.02, mat="KS010_SandstoneDE",
                       mat_cap="KS010_LightStoneDE", spacing=0.52, thick=0.34):
    """Vertex-lean balustrade for high roof lines: single tapered prism baluster posts (budget-lean)."""
    st_box(sc, s0, s1, t_c - thick * 0.52, t_c + thick * 0.52, y_base, y_base + 0.20, mat, skip_top=False)
    st_box(sc, s0, s1, t_c - thick * 0.60, t_c + thick * 0.60, y_base + h - 0.17, y_base + h, mat_cap, skip_top=False)
    n = max(2, int(round((s1 - s0) / spacing)))
    y_v0 = y_base + 0.20
    y_v1 = y_base + h - 0.17
    for k in range(n + 1):
        sv = s0 + (s1 - s0) * k / n
        add_baluster_prism(sc, sv, t_c, y_v0, y_v1, 0.115, thick * 0.30, mat_cap, bottom_scale=0.92, top_scale=0.74)


def st_balustrade(sc, s0, s1, t_c, y_base, h=0.92, mat="KS010_SandstoneDE",
                  mat_cap="KS010_LightStoneDE", spacing=0.42, thick=0.34):
    """Dense Baroque balustrade: bolder plinth/handrail and tapered turned baluster on EVERY post."""
    st_box(sc, s0, s1, t_c - thick * 0.52, t_c + thick * 0.52, y_base, y_base + 0.20, mat, skip_top=False)
    st_box(sc, s0, s1, t_c - thick * 0.60, t_c + thick * 0.60, y_base + h - 0.17, y_base + h, mat_cap, skip_top=False)
    n = max(2, int(round((s1 - s0) / spacing)))
    y_v0 = y_base + 0.20
    y_v1 = y_base + h - 0.17
    for k in range(n + 1):
        sv = s0 + (s1 - s0) * k / n
        add_baluster_prism(sc, sv, t_c, y_v0, y_v1, 0.135, thick * 0.39, mat_cap, bottom_scale=0.86, top_scale=0.72)


# ---------------------------------------------------------------------------
# Generic BuildingHandle face-frame classical facade helpers (for Marmorbad,
# Kuechenpavillon & urban portals on arbitrary polygon orientations)
# ---------------------------------------------------------------------------

def face_pt(fr, u, y, d=0.0):
    return (fr["p0"][0] + fr["ux"] * u + fr["nx"] * d, y, fr["p0"][1] + fr["uz"] * u + fr["nz"] * d)


def face_quad(sc, fr, u0, u1, y0, y1, d, mat, out_w=None, smooth=False):
    n = out_w if out_w is not None else (fr["nx"], 0.0, fr["nz"])
    quad_w(sc, face_pt(fr, u0, y0, d), face_pt(fr, u1, y0, d), face_pt(fr, u1, y1, d), face_pt(fr, u0, y1, d), mat, out_w=n, smooth=smooth)


def face_box(sc, fr, u0, u1, d0, d1, y0, y1, mat, skip_top=False, skip_bottom=True, skip_back=False):
    if u1 < u0:
        u0, u1 = u1, u0
    if d1 < d0:
        d0, d1 = d1, d0
    if y1 < y0:
        y0, y1 = y1, y0
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    quad_w(sc, face_pt(fr, u0, y0, d1), face_pt(fr, u1, y0, d1), face_pt(fr, u1, y1, d1), face_pt(fr, u0, y1, d1), mat, out_w=(nx, 0.0, nz))
    if not skip_back:
        quad_w(sc, face_pt(fr, u0, y0, d0), face_pt(fr, u1, y0, d0), face_pt(fr, u1, y1, d0), face_pt(fr, u0, y1, d0), mat, out_w=(-nx, 0.0, -nz))
    quad_w(sc, face_pt(fr, u0, y0, d0), face_pt(fr, u0, y0, d1), face_pt(fr, u0, y1, d1), face_pt(fr, u0, y1, d0), mat, out_w=(-ux, 0.0, -uz))
    quad_w(sc, face_pt(fr, u1, y0, d0), face_pt(fr, u1, y0, d1), face_pt(fr, u1, y1, d1), face_pt(fr, u1, y1, d0), mat, out_w=(ux, 0.0, uz))
    if not skip_top:
        quad_w(sc, face_pt(fr, u0, y1, d0), face_pt(fr, u1, y1, d0), face_pt(fr, u1, y1, d1), face_pt(fr, u0, y1, d1), mat, out_w=(0.0, 1.0, 0.0))
    if not skip_bottom:
        quad_w(sc, face_pt(fr, u0, y0, d0), face_pt(fr, u1, y0, d0), face_pt(fr, u1, y0, d1), face_pt(fr, u0, y0, d1), mat, out_w=(0.0, -1.0, 0.0))


def face_arched_window(sc, fr, u_c, y_bot, y_top, w=1.48, arch_h=0.52, surround=0.18,
                       mat_frame="KS010_SandstoneDE", mat_glass="THA7WindowAtlasDE",
                       mat_wall="KS010_OchreWallDE", has_pediment=True, has_mullion=True):
    """Lean bespoke classical round-arched window in arbitrary face-local coordinates (~80 tris)."""
    hw = w * 0.5
    sw = surround
    A = min(arch_h, hw * 0.95)
    s_spring = y_top - A
    y_arch_top = y_top + sw * 1.08
    d0, d1 = 0.035, 0.19
    out_n = (fr["nx"], 0.0, fr["nz"])
    # 1. Sandstone jambs + projecting sill
    face_box(sc, fr, u_c - hw - sw, u_c - hw, d0, d1, y_bot - 0.06, s_spring, mat_frame, skip_top=True)
    face_box(sc, fr, u_c + hw, u_c + hw + sw, d0, d1, y_bot - 0.06, s_spring, mat_frame, skip_top=True)
    face_box(sc, fr, u_c - hw - sw - 0.08, u_c + hw + sw + 0.08, d0, d1 + 0.07, y_bot - 0.16, y_bot, mat_frame, skip_top=False)
    # 2. Glass rectangle + semicircular glass arch fan
    face_quad(sc, fr, u_c - hw, u_c + hw, y_bot, s_spring, 0.075, mat_glass)
    n_seg = 3
    c_pt = face_pt(fr, u_c, s_spring, 0.08)
    for k in range(n_seg):
        a0 = math.pi * k / n_seg
        a1 = math.pi * (k + 1) / n_seg
        p0 = face_pt(fr, u_c + hw * math.cos(a0), s_spring + A * math.sin(a0), 0.08)
        p1 = face_pt(fr, u_c + hw * math.cos(a1), s_spring + A * math.sin(a1), 0.08)
        tri_w(sc, c_pt, p0, p1, mat_glass, out_w=out_n)
    # 3. Mullion + transom
    if has_mullion:
        face_box(sc, fr, u_c - 0.045, u_c + 0.045, 0.085, 0.13, y_bot, s_spring + A * 0.85, mat_frame, skip_top=True, skip_bottom=True, skip_back=True)
        y_tr = y_bot + (s_spring - y_bot) * 0.46
        face_quad(sc, fr, u_c - hw, u_c + hw, y_tr - 0.045, y_tr + 0.045, 0.095, mat_frame)
    # 4. Classical archivolt ring (front face + outer soffit)
    prev = None
    for k in range(n_seg + 1):
        ang = math.pi * k / n_seg
        cs, sn = math.cos(ang), math.sin(ang)
        u_in = u_c + hw * cs
        y_in = s_spring + A * sn
        u_out = u_c + (hw + sw) * cs
        y_out = s_spring + (A + sw * 1.08) * sn
        if prev is not None:
            pu_in, py_in, pu_out, py_out = prev
            quad_w(sc, face_pt(fr, pu_in, py_in, d1), face_pt(fr, u_in, y_in, d1),
                   face_pt(fr, u_out, y_out, d1), face_pt(fr, pu_out, py_out, d1),
                   mat_frame, out_w=out_n)
            quad_w(sc, face_pt(fr, pu_out, py_out, d0), face_pt(fr, u_out, y_out, d0),
                   face_pt(fr, u_out, y_out, d1), face_pt(fr, pu_out, py_out, d1),
                   mat_frame, out_w=(0.0, 1.0, 0.0))
        prev = (u_in, y_in, u_out, y_out)
    # 5. Bold keystone & window hood / pediment
    face_box(sc, fr, u_c - 0.16, u_c + 0.16, 0.02, 0.25, y_top - 0.06, y_arch_top + 0.20, "KS010_LightStoneDE", skip_top=False)
    if has_pediment:
        y_pd = y_arch_top + 0.08
        face_box(sc, fr, u_c - hw - sw - 0.16, u_c + hw + sw + 0.16, d0, d1 + 0.07, y_pd, y_pd + 0.15, mat_frame, skip_top=False)
        pL = face_pt(fr, u_c - hw - sw - 0.10, y_pd + 0.15, d1 + 0.06)
        pR = face_pt(fr, u_c + hw + sw + 0.10, y_pd + 0.15, d1 + 0.06)
        pT = face_pt(fr, u_c, y_pd + 0.15 + 0.42, d1 + 0.06)
        tri_w(sc, pL, pR, pT, mat_frame, out_w=out_n)


def face_portal(sc, fr, u_c, y0, height, width,
                mat_frame="KS010_SandstoneDE", mat_light="KS010_LightStoneDE",
                mat_door="KS010_WindowGlassDE", mat_accent="KS010_BronzeGreenDE"):
    """Sculpted classical sandstone portal with rusticated jambs, arched fanlight, keystone & triangular pediment."""
    out_n = (fr["nx"], 0.0, fr["nz"])
    hw = width * 0.5
    # Stepped rusticated jambs (3 courses each side)
    n_course = 3
    y_ap = y0 + height * 0.76
    ch = (y_ap - y0) / n_course
    for side in (-1.0, 1.0):
        for ci in range(n_course):
            d_out = 0.22 + (ci % 2) * 0.05
            ua = u_c + side * hw
            ub = u_c + side * (hw + 0.36 + (ci % 2) * 0.04)
            face_box(sc, fr, min(ua, ub), max(ua, ub), 0.03, d_out, y0 + ci * ch, y0 + (ci + 1) * ch - 0.03, mat_frame, skip_top=False)
        # Jamb caps / imposts at springline
        face_box(sc, fr, min(u_c + side * hw, u_c + side * (hw + 0.44)), max(u_c + side * hw, u_c + side * (hw + 0.44)),
                 0.02, 0.30, y_ap - 0.18, y_ap + 0.06, mat_light, skip_top=False)
    # Recessed door/fanlight panel
    face_quad(sc, fr, u_c - hw * 0.86, u_c + hw * 0.86, y0, y_ap + 0.35, 0.095, mat_door)
    # Center door division
    face_box(sc, fr, u_c - 0.05, u_c + 0.05, 0.10, 0.15, y0, y_ap, mat_frame, skip_top=True, skip_bottom=True, skip_back=True)
    # Arch fanlight + archivolt ring
    n_seg = 3
    A_arch = hw * 0.62
    prev = None
    for k in range(n_seg + 1):
        ang = math.pi * k / n_seg
        cs, sn = math.cos(ang), math.sin(ang)
        u_in = u_c + hw * 0.86 * cs
        y_in = y_ap + A_arch * sn
        u_out = u_c + (hw + 0.32) * cs
        y_out = y_ap + (A_arch + 0.32) * sn
        if prev is not None:
            pu_in, py_in, pu_out, py_out = prev
            quad_w(sc, face_pt(fr, pu_in, py_in, 0.26), face_pt(fr, u_in, y_in, 0.26),
                   face_pt(fr, u_out, y_out, 0.26), face_pt(fr, pu_out, py_out, 0.26), mat_frame, out_w=out_n)
            quad_w(sc, face_pt(fr, pu_out, py_out, 0.03), face_pt(fr, u_out, y_out, 0.03),
                   face_pt(fr, u_out, y_out, 0.26), face_pt(fr, pu_out, py_out, 0.26), mat_frame, out_w=(0.0, 1.0, 0.0))
        prev = (u_in, y_in, u_out, y_out)
    y_top_portal = y_ap + A_arch + 0.34
    # Entablature / lintel band + brackets
    face_box(sc, fr, u_c - hw - 0.50, u_c + hw + 0.50, 0.02, 0.34, y_top_portal, y_top_portal + 0.28, mat_frame, skip_top=False)
    face_box(sc, fr, u_c - hw - 0.62, u_c + hw + 0.62, 0.02, 0.44, y_top_portal + 0.24, y_top_portal + 0.40, mat_light, skip_top=False)
    # Large keystone
    face_box(sc, fr, u_c - 0.18, u_c + 0.18, 0.03, 0.36, y_ap + A_arch - 0.08, y_top_portal + 0.32, mat_light, skip_top=False)
    # Sculpted triangular pediment over portal
    y_pd = y_top_portal + 0.40
    pL = face_pt(fr, u_c - hw - 0.58, y_pd, 0.42)
    pR = face_pt(fr, u_c + hw + 0.58, y_pd, 0.42)
    pT = face_pt(fr, u_c, y_pd + 0.68, 0.42)
    tri_w(sc, pL, pR, pT, mat_light, out_w=out_n)
    # Medallion plaque in pediment & relief medallion above
    pm = face_pt(fr, u_c, y_pd + 0.26, 0.46)
    cyl_3d(sc, (pm[0], pm[1], pm[2]), (pm[0] + fr["nx"] * 0.10, pm[1], pm[2] + fr["nz"] * 0.10), 0.20, 0.20, mat_accent, segs=8, cap_top=True)


def face_medallion(sc, fr, u_c, y_c, r=0.34, d=0.05):
    """Classical circular sandstone-framed relief medallion / oculus."""
    p0 = face_pt(fr, u_c, y_c, d)
    p1 = face_pt(fr, u_c, y_c, d + 0.10)
    cyl_3d(sc, p0, p1, r, r, "KS010_LightStoneDE", segs=8, cap_top=True)
    cyl_3d(sc, (p0[0] + fr["nx"] * 0.06, y_c, p0[2] + fr["nz"] * 0.06),
           (p0[0] + fr["nx"] * 0.14, y_c, p0[2] + fr["nz"] * 0.14), r * 0.58, r * 0.58, "KS010_BronzeGreenDE", segs=8, cap_top=True)


def face_pediment(sc, fr, u_c, half_w, y_base, rise, d_front=0.42, d_back=0.08,
                  mat_wall="KS010_OchreLightDE", mat_trim="KS010_SandstoneDE"):
    """Baroque triangular pediment glued to arbitrary BuildingHandle face (works on front, rear & gable ends)."""
    out_n = (fr["nx"], 0.0, fr["nz"])
    pLf = face_pt(fr, u_c - half_w, y_base, d_front)
    pRf = face_pt(fr, u_c + half_w, y_base, d_front)
    pTf = face_pt(fr, u_c, y_base + rise, d_front)
    pLb = face_pt(fr, u_c - half_w, y_base, d_back)
    pRb = face_pt(fr, u_c + half_w, y_base, d_back)
    pTb = face_pt(fr, u_c, y_base + rise, d_back)
    tri_w(sc, pLf, pRf, pTf, mat_wall, out_w=out_n)
    tri_w(sc, pLb, pRb, pTb, mat_wall, out_w=(-out_n[0], 0.0, -out_n[2]))
    quad_w(sc, pLf, pTf, pTb, pLb, "KS010_SlateDarkDE", out_w=(-fr["ux"], 0.5, -fr["uz"]))
    quad_w(sc, pRf, pRb, pTb, pTf, "KS010_SlateDarkDE", out_w=(fr["ux"], 0.5, fr["uz"]))
    # Sandstone raking cornice beams along both pediment slopes
    cyl_3d(sc, pLf, pTf, 0.15, 0.15, mat_trim, segs=6, cap_top=True)
    cyl_3d(sc, pRf, pTf, 0.15, 0.15, mat_trim, segs=6, cap_top=True)
    # Tympanum sandstone/bronze/gold medallion
    pm = face_pt(fr, u_c, y_base + rise * 0.36, d_front + 0.02)
    cyl_3d(sc, pm, (pm[0] + out_n[0] * 0.12, pm[1], pm[2] + out_n[2] * 0.12), 0.42, 0.42, mat_trim, segs=10, cap_top=True)
    cyl_3d(sc, (pm[0] + out_n[0] * 0.12, pm[1], pm[2] + out_n[2] * 0.12),
           (pm[0] + out_n[0] * 0.22, pm[1], pm[2] + out_n[2] * 0.22), 0.24, 0.24, "KS010_GoldDE", segs=8, cap_top=True)


def add_trimmed_bush_ribbon(sc, pts_xz, height=0.55, width=0.46, step=0.64, seed=42, low=False, closed=False):
    """Vertex-efficient organic alpha-MASK botanical trimmed boxwood/privet ribbon along polyline."""
    pts = [(float(p[0]), float(p[1])) for p in pts_xz]
    if len(pts) < 2:
        return
    rng = random.Random(int(seed))
    samples = []
    n_seg = len(pts) if closed else len(pts) - 1
    for i in range(n_seg):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % len(pts)]
        seg = math.hypot(x1 - x0, z1 - z0)
        if seg < 1e-4:
            continue
        ns = max(1, int(math.ceil(seg / step)))
        for k in range(ns):
            tt = k / float(ns)
            samples.append((x0 + (x1 - x0) * tt, z0 + (z1 - z0) * tt))
    if not closed:
        samples.append(pts[-1])
    n_s = len(samples)
    if n_s < 2:
        return
    mat_body = "BotanicalLeafDarkDE"
    mat_leaf = "BotanicalLeafMaskDE"

    # 1) Buried dark organic inner foliage body (terrain-grounded, no overhang)
    hl = width * 0.5 * 0.58
    rings = []
    for idx in range(n_s):
        wx, wz = samples[idx]
        if closed:
            i0, i1 = (idx - 1) % n_s, (idx + 1) % n_s
        else:
            i0, i1 = max(0, idx - 1), min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]
        dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / tl, dx / tl
        gy = sc.ground_y(wx, wz)
        y_bot = gy - 0.24
        y_top = gy + height * 0.78
        pA = (wx + nx * hl, y_bot, wz + nz * hl)
        pB = (wx - nx * hl, y_bot, wz - nz * hl)
        pC = (wx - nx * hl * 0.78, y_top, wz - nz * hl * 0.78)
        pD = (wx + nx * hl * 0.78, y_top, wz + nz * hl * 0.78)
        rings.append([sc.mesh.add_vert(*sc.to_local(*p)) for p in (pA, pB, pC, pD)])
    n_link = n_s if closed else n_s - 1
    for i in range(n_link):
        a0, b0, c0, d0 = rings[i]
        a1, b1, c1, d1 = rings[(i + 1) % n_s]
        # Outward-wound faces: +n side, -n side, top crown (skip top when low to save verts)
        sc.mesh.add_face([a0, a1, d1, d0], mat_body, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=True)
        sc.mesh.add_face([b0, c0, b1, c1], mat_body, uvs=[(0, 0), (0, 1), (1, 1), (1, 0)], smooth=True)
        if not low:
            sc.mesh.add_face([d0, d1, c1, c0], mat_body, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=True)

    # 2) Multi-layer botanical leaf cards around perimeter, crown & ends
    card_sz = 0.46 if low else (0.52 if height < 0.9 else 0.56)
    if height >= 0.9:
        tiers = (0.30, 0.72, 0.96)
        n_top = 2
    elif low:
        tiers = (0.56,)
        n_top = 1
    else:
        tiers = (0.34, 0.80)
        n_top = 2

    def emit_card(px, py, pz, ang_world, tilt, size, top_card=False):
        ca, sa = math.cos(ang_world), math.sin(ang_world)
        lx, ly = ca, -sa  # world (E, S) -> local (X East, Y North)
        if top_card:
            u_vec = (lx, ly, 0.0)
            v_vec = (-ly, lx, 0.0)
            h_u, h_v = size * 0.58, size * 0.42
        else:
            ct, st = math.cos(tilt), math.sin(tilt)
            u_vec = (lx * ct, ly * ct, st)
            v_vec = (0.0, 0.0, 0.94)
            h_u, h_v = size * 0.56, size * 0.50
        c_loc = sc.to_local(px, py, pz)
        m_c = mat_leaf if (rng.random() < 0.78) else mat_body
        sc.add_foliage_card(c_loc, u_vec, v_vec, h_u, h_v, mat_name=m_c)

    for idx in range(n_s):
        wx, wz = samples[idx]
        if closed:
            i0, i1 = (idx - 1) % n_s, (idx + 1) % n_s
        else:
            i0, i1 = max(0, idx - 1), min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]
        dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        gy = sc.ground_y(wx, wz)
        # Side foliage cards
        for side in (-1.0, 1.0):
            for tier in tiers:
                lat = side * (0.5 * width * (0.96 - 0.18 * max(0.0, tier - 0.7) / 0.3) + rng.uniform(-0.03, 0.05))
                jit_s = rng.uniform(-0.14, 0.14) if not low else rng.uniform(-0.08, 0.08)
                px = wx + nx * lat + ux * jit_s
                pz = wz + nz * lat + uz * jit_s
                py = gy + height * tier + rng.uniform(-0.03, 0.04)
                yaw_w = math.atan2(uz * side, ux * side) + rng.uniform(-0.45, 0.45)
                emit_card(px, py, pz, yaw_w, rng.uniform(-0.20, 0.20), card_sz * rng.uniform(0.90, 1.10))
        # Crown foliage cards
        for kt in range(n_top):
            frac = 0.0 if n_top == 1 else (-0.28 + 0.56 * kt / (n_top - 1))
            lat = frac * width
            jit_s = rng.uniform(-0.10, 0.10)
            px = wx + nx * lat + ux * jit_s
            pz = wz + nz * lat + uz * jit_s
            py = gy + height * (0.98 - 0.10 * (frac * 2.0) ** 2) + rng.uniform(-0.02, 0.04)
            ang = math.atan2(uz, ux) + rng.uniform(-0.6, 0.6)
            emit_card(px, py, pz, ang, 0.0, card_sz * rng.uniform(0.94, 1.12), top_card=True)
        # Rounded end caps for open ribbons
        if (not closed) and idx in (0, n_s - 1):
            sgn = -1.0 if idx == 0 else 1.0
            for iw in (-0.26, 0.26):
                for ih in (0.40, 0.84):
                    ex = wx + ux * sgn * rng.uniform(0.04, 0.12) + nx * iw * width
                    ez = wz + uz * sgn * rng.uniform(0.04, 0.12) + nz * iw * width
                    ey = gy + height * ih + rng.uniform(-0.03, 0.04)
                    yaw_w = math.atan2(nz, nx) + sgn * 0.6 + rng.uniform(-0.3, 0.3)
                    emit_card(ex, ey, ez, yaw_w, rng.uniform(-0.18, 0.18), card_sz)


def add_river_riprap(sc, pts_xz, n_per_seg=2, seed=42, mat_a="KS010_RiverstoneDE", mat_b="KS010_SandstoneDarkDE"):
    """Scatter low faceted river boulders half-buried along bank toe (0 road hits, grounded)."""
    rng = random.Random(int(seed))
    placed = 0
    for i in range(len(pts_xz) - 1):
        a, b = pts_xz[i], pts_xz[i + 1]
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        if seg < 1e-3:
            continue
        dx, dz = (b[0] - a[0]) / seg, (b[1] - a[1]) / seg
        nx, nz = -dz, dx
        for k in range(n_per_seg):
            tt = (k + rng.uniform(0.15, 0.85)) / float(n_per_seg)
            lat = rng.uniform(-0.55, 0.55)
            bx = a[0] + (b[0] - a[0]) * tt + nx * lat
            bz = a[1] + (b[1] - a[1]) * tt + nz * lat
            if sc.is_asphalt(bx, bz) or any(sc.is_asphalt(bx + ox, bz + oz) for ox, oz in ((1.3, 0), (-1.3, 0), (0, 1.3), (0, -1.3))):
                continue
            gy = sc.ground_y(bx, bz)
            rx = rng.uniform(0.48, 0.92)
            rz = rng.uniform(0.42, 0.80)
            rh = rng.uniform(0.26, 0.46)
            ang = rng.uniform(0.0, math.pi)
            ca, sa = math.cos(ang), math.sin(ang)
            mt = mat_a if (rng.random() < 0.62) else mat_b
            # 5-sided faceted low boulder prism half-buried in bank
            ring0, ring1 = [], []
            for v in range(5):
                th = 2.0 * math.pi * v / 5.0
                lx = math.cos(th) * rx * rng.uniform(0.82, 1.05)
                lz = math.sin(th) * rz * rng.uniform(0.82, 1.05)
                wx = bx + lx * ca - lz * sa
                wz = bz + lx * sa + lz * ca
                ring0.append((wx, gy - 0.42, wz))
                ring1.append((wx + rng.uniform(-0.12, 0.12), gy + rh * rng.uniform(0.82, 1.05), wz + rng.uniform(-0.12, 0.12)))
            top_c = (bx + rng.uniform(-0.15, 0.15), gy + rh + rng.uniform(0.04, 0.12), bz + rng.uniform(-0.15, 0.15))
            for v in range(5):
                vj = (v + 1) % 5
                mx = 0.25 * (ring0[v][0] + ring0[vj][0] + ring1[vj][0] + ring1[v][0]) - bx
                mz = 0.25 * (ring0[v][2] + ring0[vj][2] + ring1[vj][2] + ring1[v][2]) - bz
                quad_w(sc, ring0[v], ring0[vj], ring1[vj], ring1[v], mt, out_w=(mx, 0.15, mz))
                tri_w(sc, top_c, ring1[v], ring1[vj], mt, out_w=(0.0, 1.0, 0.0))
            placed += 1
    return placed


def add_bike_rack(sc, wx, wz, yaw_deg=0.0, n_loops=2):
    """Compact welded German steel bicycle stand hoops (buried feet, 0 levitation)."""
    if sc.is_asphalt(wx, wz) or any(sc.is_asphalt(wx + dx, wz + dz) for dx, dz in ((1.1, 0), (-1.1, 0), (0, 1.1), (0, -1.1))):
        return False
    gy = sc.ground_y(wx, wz)
    yaw = math.radians(yaw_deg)
    ux, uz = math.cos(yaw), math.sin(yaw)
    spacing = 0.72
    mat = "KS010_BikeRackSteelDE"
    for k in range(n_loops):
        off = (k - 0.5 * (n_loops - 1)) * spacing
        cx = wx + ux * off
        cz = wz + uz * off
        # Two upright posts + top crossbar forming inverted U hoop
        for sgn in (-1.0, 1.0):
            px = cx + (-uz) * sgn * 0.34
            pz = cz + (ux) * sgn * 0.34
            cyl_3d(sc, (px, gy - 0.16, pz), (px, gy + 0.86, pz), 0.036, 0.036, mat, segs=5, cap_top=True)
        pL = (cx - (-uz) * 0.34, gy + 0.86, cz - (ux) * 0.34)
        pR = (cx + (-uz) * 0.34, gy + 0.86, cz + (ux) * 0.34)
        cyl_3d(sc, pL, pR, 0.036, 0.036, mat, segs=5, cap_top=True)
        # Mid stabilizing rail
        cyl_3d(sc, (pL[0], gy + 0.46, pL[2]), (pR[0], gy + 0.46, pR[2]), 0.026, 0.026, mat, segs=4, cap_top=False)
    return True


def add_slim_bollard(sc, wx, wz, mat="KS010_BikeRackSteelDE", band_mat="KS010_LightStoneDE"):
    """Sleek German steel bollard with reflective collar band (buried base, compact)."""
    if sc.is_asphalt(wx, wz) or any(sc.is_asphalt(wx + dx, wz + dz) for dx, dz in ((0.5, 0), (-0.5, 0), (0, 0.5), (0, -0.5))):
        return False
    gy = sc.ground_y(wx, wz)
    cyl_3d(sc, (wx, gy - 0.20, wz), (wx, gy + 0.68, wz), 0.068, 0.062, mat, segs=6, cap_top=False)
    cyl_3d(sc, (wx, gy + 0.68, wz), (wx, gy + 0.80, wz), 0.074, 0.074, band_mat, segs=6, cap_top=False)
    cyl_3d(sc, (wx, gy + 0.80, wz), (wx, gy + 0.96, wz), 0.062, 0.056, mat, segs=6, cap_top=True)
    return True


def add_door_plaque(sc, fr, u, y, style="brass"):
    """Projecting metal street-number / shop plaque + backing frame on a building face."""
    mt = "KS010_PlaqueBrassDE" if style == "brass" else "KS010_PlaqueBlueDE"
    face_box(sc, fr, u - 0.24, u + 0.24, 0.015, 0.075, y - 0.10, y + 0.10, "KS010_SandstoneDarkDE", skip_top=False)
    face_box(sc, fr, u - 0.20, u + 0.20, 0.075, 0.115, y - 0.07, y + 0.07, mt, skip_top=False)
    # tiny mounting bracket underneath
    face_box(sc, fr, u - 0.10, u + 0.10, 0.015, 0.09, y - 0.45, y - 0.10, "DarkMetalFrameDE", skip_top=False)


def add_wing_dormer(sc, s_c, t_face, y_base, sign=1.0):
    """Baroque slate roof dormer with sandstone cheeks, curved pediment hood, and glass casement."""
    d0, d1 = (t_face - 0.5, t_face + 1.75) if sign > 0 else (t_face - 1.75, t_face + 0.5)
    # dormer body (slate sides, sandstone face)
    st_box(sc, s_c - 0.95, s_c + 0.95, d0, d1, y_base, y_base + 2.05, "KS010_SlateDarkDE", skip_top=False)
    tf = d1 if sign > 0 else d0
    out_w = (OR_V[0] * sign, 0.0, OR_V[1] * sign)
    # sandstone front frame
    st_box(sc, s_c - 1.06, s_c - 0.68, min(tf, tf + 0.32 * sign), max(tf, tf + 0.32 * sign), y_base - 0.1, y_base + 2.05, "KS010_SandstoneDE")
    st_box(sc, s_c + 0.68, s_c + 1.06, min(tf, tf + 0.32 * sign), max(tf, tf + 0.32 * sign), y_base - 0.1, y_base + 2.05, "KS010_SandstoneDE")
    st_box(sc, s_c - 1.12, s_c + 1.12, min(tf, tf + 0.38 * sign), max(tf, tf + 0.38 * sign), y_base + 2.05, y_base + 2.26, "KS010_LightStoneDE")
    # dormer glass + mullion
    pg = st_w(s_c, tf + 0.04 * sign)
    pL, pR = st_w(s_c - 0.68, tf + 0.04 * sign), st_w(s_c + 0.68, tf + 0.04 * sign)
    quad_w(sc, (pL[0], y_base + 0.12, pL[1]), (pR[0], y_base + 0.12, pR[1]), (pR[0], y_base + 1.98, pR[1]), (pL[0], y_base + 1.98, pL[1]), "THA7WindowAtlasDE", out_w=out_w)
    quad_w(sc, (pg[0] - 0.04, y_base + 0.12, pg[1]), (pg[0] + 0.04, y_base + 0.12, pg[1]), (pg[0] + 0.04, y_base + 1.98, pg[1]), (pg[0] - 0.04, y_base + 1.98, pg[1]), "KS010_WindowFrameDE", out_w=out_w)
    # triangular/hipped slate dormer roof + sandstone pediment
    pTop = st_w(s_c, tf - 0.85 * sign)
    pLb, pRb = st_w(s_c - 1.15, tf + 0.35 * sign), st_w(s_c + 1.15, tf + 0.35 * sign)
    tri_w(sc, (pLb[0], y_base + 2.24, pLb[1]), (pRb[0], y_base + 2.24, pRb[1]), (pTop[0], y_base + 3.12, pTop[1]), "KS010_SandstoneDE", out_w=out_w)
    # roof cheeks
    pLb0, pRb0 = st_w(s_c - 1.05, tf - 1.75 * sign), st_w(s_c + 1.05, tf - 1.75 * sign)
    quad_w(sc, (pLb0[0], y_base + 2.05, pLb0[1]), (pLb[0], y_base + 2.24, pLb[1]), (pTop[0], y_base + 3.12, pTop[1]), (pTop[0], y_base + 2.55, pTop[1]), "KS010_SlateDarkDE", out_w=(-OR_U[0], 0.5, -OR_U[1]))
    quad_w(sc, (pRb0[0], y_base + 2.05, pRb0[1]), (pRb[0], y_base + 2.24, pRb[1]), (pTop[0], y_base + 3.12, pTop[1]), (pTop[0], y_base + 2.55, pTop[1]), "KS010_SlateDarkDE", out_w=(OR_U[0], 0.5, OR_U[1]))
    # roof slope back to ridge
    pBackTop = st_w(s_c, tf - 1.75 * sign)
    quad_w(sc, (pTop[0], y_base + 3.12, pTop[1]), (pRb[0], y_base + 2.24, pRb[1]), (pRb0[0], y_base + 2.05, pRb0[1]), (pBackTop[0], y_base + 2.55, pBackTop[1]), "KS010_SlateDarkDE", out_w=out_w)
    quad_w(sc, (pTop[0], y_base + 3.12, pTop[1]), (pLb[0], y_base + 2.24, pLb[1]), (pLb0[0], y_base + 2.05, pLb0[1]), (pBackTop[0], y_base + 2.55, pBackTop[1]), "KS010_SlateDarkDE", out_w=out_w)


# ---------------------------------------------------------------------------
# Procedural river / basin water ribbons
# ---------------------------------------------------------------------------

def add_water_ribbon(sc, rows, y_water, mat="KS010_WaterDE", inset_l=4.0, inset_r=3.0):
    """rows: list of (z, x_left, x_right) -> build flat water polygon strip."""
    left, right = [], []
    for (z, xl, xr) in rows:
        xl2 = xl + inset_l
        xr2 = xr - inset_r
        if xr2 - xl2 < 6.0:
            continue
        left.append((xl2, z))
        right.append((xr2, z))
    if len(left) < 2:
        return
    for i in range(len(left) - 1):
        aL, bL = left[i], left[i + 1]
        aR, bR = right[i], right[i + 1]
        quad_w(
            sc,
            (aL[0], y_water, aL[1]),
            (bL[0], y_water, bL[1]),
            (bR[0], y_water, bR[1]),
            (aR[0], y_water, aR[1]),
            mat,
            out_w=(0.0, 1.0, 0.0),
        )


def add_ground_strip(sc, pts_xz, width, mat="KS010_GravelDE", step=6.0, lift=0.045, guard_asphalt=True):
    """Terrain-conforming flat gravel/path strip along polyline pts_xz."""
    if len(pts_xz) < 2:
        return
    # densify
    dense = []
    for i in range(len(pts_xz) - 1):
        a, b = pts_xz[i], pts_xz[i + 1]
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        ns = max(1, int(math.ceil(seg / step)))
        for k in range(ns):
            tt = k / float(ns)
            dense.append((a[0] + (b[0] - a[0]) * tt, a[1] + (b[1] - a[1]) * tt))
    dense.append(pts_xz[-1])
    if guard_asphalt and any(sc.is_asphalt(p[0], p[1]) for p in dense):
        return
    hw = width * 0.5
    for i in range(len(dense) - 1):
        a, b = dense[i], dense[i + 1]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 1e-3:
            continue
        nx, nz = -dz / L, dx / L
        p0 = (a[0] + nx * hw, a[1] + nz * hw)
        p1 = (b[0] + nx * hw, b[1] + nz * hw)
        p2 = (b[0] - nx * hw, b[1] - nz * hw)
        p3 = (a[0] - nx * hw, a[1] - nz * hw)
        quad_w(
            sc,
            (p0[0], sc.ground_y(p0[0], p0[1]) + lift, p0[1]),
            (p1[0], sc.ground_y(p1[0], p1[1]) + lift, p1[1]),
            (p2[0], sc.ground_y(p2[0], p2[1]) + lift, p2[1]),
            (p3[0], sc.ground_y(p3[0], p3[1]) + lift, p3[1]),
            mat,
            out_w=(0.0, 1.0, 0.0),
        )


def safe_tree(sc, wx, wz, species="linden", scale=0.95, pad=1.0):
    if any(sc.is_asphalt(wx + dx, wz + dz) for dx, dz in ((0, 0), (pad, 0), (-pad, 0), (0, pad), (0, -pad))):
        return False
    if abs(wx) < 0 or wx < 6802 or wx > 7248 or wz < -6518 or wz > -6102:
        return False
    ent = sc.add_tree((wx, wz), species=species, scale=scale)
    # Propagate true species (mapkit register_tree omits species; kbk register_sector_scenes reads t["species"])
    if isinstance(ent, dict) and species in ("linden", "oak", "birch", "conifer", "pine"):
        ent["species"] = "conifer" if species == "pine" else species
    return True


def safe_bench(sc, wx, wz, yaw=0.0, length=1.8):
    if sc.is_asphalt(wx, wz) or any(sc.is_asphalt(wx + dx, wz + dz) for dx, dz in ((1.2, 0), (-1.2, 0), (0, 1.2), (0, -1.2))):
        return False
    try:
        furniture_de.add_german_park_bench(sc, (wx, wz), yaw=yaw, length=length)
        return True
    except Exception as exc:
        print("  [bench skipped]", exc)
        return False


def safe_bollard(sc, wx, wz, yaw=0.0):
    if sc.is_asphalt(wx, wz):
        return False
    try:
        furniture_de.add_stvo_bollard(sc, (wx, wz), yaw=yaw)
        return True
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Cycle 7 helpers: bespoke Ahoi sign, garden benches, deck props, lean LoD2 builder
# ---------------------------------------------------------------------------

def _tag_in(tag: str, tags) -> bool:
    """Match normalized LoD2 id suffix (e.g. 'xfZL', '016G2H') against a tag set."""
    t = str(tag)
    return any(t == str(x) or t.endswith(str(x)) for x in tags)


def _make_ahoi_sign_mat(sc) -> str:
    """Generate crisp baseline-SOF0 AHOI! BOOTSVERLEIH & CAFE fascia texture."""
    key = "ShopSign_AhoiDE"
    path = os.path.join(sc.mat_bank.cache_dir, "mk_shop_sign_ahoi_de_v2.jpg")
    if not os.path.exists(path):
        W, H = 1280, 96
        im = Image.new("RGB", (W, H), (12, 52, 88))
        dr = ImageDraw.Draw(im)
        dr.rectangle([0, 0, W - 1, H - 1], fill=(12, 52, 88))
        dr.rectangle([4, 4, W - 5, H - 5], outline=(243, 232, 202), width=4)
        dr.rectangle([10, H - 18, W - 11, H - 9], fill=(214, 164, 44))
        txt = "AHOI! BOOTSVERLEIH & CAFE"
        fpath = None
        for cand in ("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
                     "/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
                     "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                     "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
            if os.path.exists(cand):
                fpath = cand
                break
        font = ImageFont.truetype(fpath, 62) if fpath else ImageFont.load_default()
        bb = dr.textbbox((0, 0), txt, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        tx = (W - tw) // 2
        ty = (H - 18 - th) // 2 - bb[1] + 1
        dr.text((tx, ty), txt, font=font, fill=(250, 244, 224))
        im.save(path, "JPEG", quality=90, progressive=False, optimize=False, subsampling=0)
    sc.mat_bank._proc_files[key] = path
    return key


def add_facade_swag(sc, fr, u0, y0, u1, y1, sag, d=0.22, n_seg=6, r=0.052, bead_r=0.08,
                    mat="KS010_SwagCarvedDE", mat_bead="KS010_SwagShadowDE"):
    """Carved sandstone festoon garland swag spanning between two points on a face-local plane."""
    prev = None
    prev_sh = None
    for k in range(n_seg + 1):
        t = k / float(n_seg)
        u = u0 + (u1 - u0) * t
        y = y0 + (y1 - y0) * t - sag * 4.0 * t * (1.0 - t)
        cur = face_pt(fr, u, y, d)
        cur_sh = face_pt(fr, u, y - 0.055, d - 0.015)
        if prev is not None:
            # Deep cast-shadow under-cord behind the carved garland for crisp relief at distance
            cyl_3d(sc, prev_sh, cur_sh, r * 0.95, r * 0.95, "KS010_SwagShadowDE", segs=4, cap_top=False, smooth=False)
            cyl_3d(sc, prev, cur, r, r, mat, segs=5, cap_top=(k == n_seg), smooth=False)
        prev = cur
        prev_sh = cur_sh
    # beads along the swag body (rich dark shadow beads with raised sandstone patera hub)
    for k in range(1, n_seg):
        t = k / float(n_seg)
        u = u0 + (u1 - u0) * t
        y = y0 + (y1 - y0) * t - sag * 4.0 * t * (1.0 - t)
        pb = face_pt(fr, u, y - 0.02, d + 0.055)
        cyl_3d(sc, (pb[0], pb[1] - bead_r * 1.05, pb[2]), (pb[0], pb[1] + bead_r * 1.05, pb[2]),
               bead_r * 0.92, bead_r * 0.92, mat_bead, segs=6, cap_top=True, smooth=False)
        pb2 = face_pt(fr, u, y - 0.02, d + 0.082)
        cyl_3d(sc, (pb2[0], pb2[1] - bead_r * 0.44, pb2[2]), (pb2[0], pb2[1] + bead_r * 0.44, pb2[2]),
               bead_r * 0.72, bead_r * 0.64, "KS010_SandstoneDE", segs=6, cap_top=True, smooth=False)
    # end rosette bosses: dark outer ring + lite carved hub
    for (ue, ye) in ((u0, y0), (u1, y1)):
        pe = face_pt(fr, ue, ye + 0.03, d + 0.045)
        cyl_3d(sc, (pe[0], pe[1] - bead_r * 1.05, pe[2]), (pe[0], pe[1] + bead_r * 1.05, pe[2]),
               bead_r * 1.18, bead_r * 1.18, mat_bead, segs=6, cap_top=True, smooth=False)
        pe2 = face_pt(fr, ue, ye + 0.03, d + 0.075)
        cyl_3d(sc, (pe2[0], pe2[1] - bead_r * 0.60, pe2[2]), (pe2[0], pe2[1] + bead_r * 0.60, pe2[2]),
               bead_r * 0.66, bead_r * 0.58, "KS010_LightStoneDE", segs=6, cap_top=True, smooth=False)


def add_vertical_garland(sc, fr, u_c, y_top, y_bot, d=0.20, n_beads=8, wiggle=0.024,
                         mat="KS010_SandstoneDarkDE", mat_ribbon="KS010_SwagShadowDE"):
    """Vertical carved garland relief strip (dark laurel stem with alternating swagged bead clusters)."""
    pts = []
    for k in range(n_beads + 1):
        t = k / float(n_beads)
        y = y_top + (y_bot - y_top) * t
        u = u_c + wiggle * math.sin(t * math.pi * 2.2)
        pts.append(face_pt(fr, u, y, d))
    for k in range(len(pts) - 1):
        cyl_3d(sc, pts[k], pts[k + 1], 0.038, 0.038, mat_ribbon, segs=5, cap_top=(k == len(pts) - 2), smooth=False)
    for k in range(1, len(pts) - 1):
        px, py, pz = pts[k]
        rr = 0.078 if (k % 2 == 0) else 0.060
        off_u = (-0.045 if (k % 2 == 0) else 0.045)
        pu = face_pt(fr, u_c + wiggle * math.sin((k / float(n_beads)) * math.pi * 2.2) + off_u, py, d + 0.045)
        bead_m = "KS010_SwagShadowDE" if (k % 2 == 0) else mat
        cyl_3d(sc, (pu[0], py - rr * 0.75, pu[2]), (pu[0], py + rr * 0.75, pu[2]),
               rr, rr, bead_m, segs=5, cap_top=True, smooth=False)
        # small highlighted patera cap on alternate beads for sculptural depth
        if k % 2 == 0:
            pu2 = face_pt(fr, u_c + wiggle * math.sin((k / float(n_beads)) * math.pi * 2.2) + off_u, py, d + 0.070)
            cyl_3d(sc, (pu2[0], py - rr * 0.34, pu2[2]), (pu2[0], py + rr * 0.34, pu2[2]),
                   rr * 0.48, rr * 0.42, "KS010_SandstoneWarmDE", segs=5, cap_top=True, smooth=False)


def face_quad_uv(sc, fr, u0, u1, y0, y1, d, mat, uv_rect=(0.0, 0.0, 1.0, 1.0)):
    """Outward-facing face-local quad with explicit UV rect (sign / fascia textures)."""
    p_bl = face_pt(fr, u0, y0, d)
    p_br = face_pt(fr, u1, y0, d)
    p_tr = face_pt(fr, u1, y1, d)
    p_tl = face_pt(fr, u0, y1, d)
    locs = [sc.to_local(*p) for p in (p_bl, p_br, p_tr, p_tl)]
    e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
    e2 = (locs[3][0] - locs[0][0], locs[3][1] - locs[0][1], locs[3][2] - locs[0][2])
    nx_l = e1[1] * e2[2] - e1[2] * e2[1]
    ny_l = e1[2] * e2[0] - e1[0] * e2[2]
    onx = fr["nx"]
    ony = -fr["nz"]
    u0r, v0r, u1r, v1r = uv_rect
    idxs = [sc.mesh.add_vert(*p) for p in locs]
    if nx_l * onx + ny_l * ony >= 0.0:
        sc.mesh.add_face(idxs, mat, uvs=[(u0r, v0r), (u1r, v0r), (u1r, v1r), (u0r, v1r)], smooth=False)
    else:
        sc.mesh.add_face([idxs[0], idxs[3], idxs[2], idxs[1]], mat,
                         uvs=[(u0r, v0r), (u0r, v1r), (u1r, v1r), (u1r, v0r)], smooth=False)


def add_garden_bench_st(sc, s_c, t_c, length=1.72, face_sign=-1.0, base_y=None):
    """Lean historic cast-iron & timber park bench aligned to Orangerie s,t frame."""
    wx0, wz0 = st_w(s_c, t_c)
    yg = sc.ground_y(wx0, wz0) if base_y is None else float(base_y)
    hl = length * 0.5
    t_front = t_c + face_sign * 0.27
    t_back = t_c - face_sign * 0.27
    t_back_post = t_back - face_sign * 0.08
    y_seat = yg + 0.45
    for s_end in (s_c - hl + 0.13, s_c + hl - 0.13):
        # cast-iron front & rear legs
        st_box(sc, s_end - 0.045, s_end + 0.045, t_front - 0.045, t_front + 0.045, yg - 0.08, y_seat, "FurnDE_AnthraciteSteel", skip_top=True)
        st_box(sc, s_end - 0.045, s_end + 0.045, t_back - 0.045, t_back + 0.045, yg - 0.08, y_seat, "FurnDE_AnthraciteSteel", skip_top=True)
        # seat side rail & scrolled armrest bar + front arm support
        st_box(sc, s_end - 0.035, s_end + 0.035, t_back - 0.04, t_front + 0.04, y_seat - 0.065, y_seat - 0.015, "FurnDE_AnthraciteSteel", skip_top=False)
        st_box(sc, s_end - 0.04, s_end + 0.04, t_back - 0.05, t_front + 0.03, y_seat + 0.225, y_seat + 0.275, "FurnDE_AnthraciteSteel", skip_top=False)
        st_box(sc, s_end - 0.028, s_end + 0.028, t_front - 0.03, t_front + 0.03, y_seat, y_seat + 0.24, "FurnDE_AnthraciteSteel", skip_top=True)
        # back upright & grounded footing pads
        st_box(sc, s_end - 0.04, s_end + 0.04, t_back_post - 0.04, t_back + 0.04, y_seat, y_seat + 0.50, "FurnDE_AnthraciteSteel", skip_top=True)
        for t_f in (t_front, t_back):
            st_box(sc, s_end - 0.08, s_end + 0.08, t_f - 0.08, t_f + 0.08, yg - 0.14, yg - 0.075, "FurnDE_AnthraciteSteel", skip_top=False)
    # 3 warm timber seat slats
    for k_s in range(3):
        ta = t_back + (t_front - t_back) * (k_s + 0.10) / 3.0
        tb = t_back + (t_front - t_back) * (k_s + 0.90) / 3.0
        st_box(sc, s_c - hl, s_c + hl, min(ta, tb), max(ta, tb), y_seat, y_seat + 0.045, "FurnDE_Timber", skip_top=False)
    # 2 timber backrest slats
    for k_b in range(2):
        yb = y_seat + 0.20 + k_b * 0.185
        tb0 = t_back_post - face_sign * 0.035
        tb1 = t_back_post + face_sign * 0.025
        st_box(sc, s_c - hl, s_c + hl, min(tb0, tb1), max(tb0, tb1), yb, yb + 0.13, "FurnDE_Timber", skip_top=False)


def add_standing_bar_table(sc, wx, wz, y_base):
    """Timber-topped standing bistro bar table on dark steel pedestal (h=1.08 m)."""
    cyl_3d(sc, (wx, y_base, wz), (wx, y_base + 0.045, wz), 0.27, 0.25, "FurnDE_AnthraciteSteel", segs=8, cap_top=True)
    cyl_3d(sc, (wx, y_base + 0.045, wz), (wx, y_base + 1.03, wz), 0.058, 0.048, "FurnDE_AnthraciteSteel", segs=6, cap_top=False)
    cyl_3d(sc, (wx, y_base + 0.285, wz), (wx, y_base + 0.315, wz), 0.20, 0.20, "FurnDE_AnthraciteSteel", segs=8, cap_top=True)
    cyl_3d(sc, (wx, y_base + 1.02, wz), (wx, y_base + 1.075, wz), 0.40, 0.40, "KS010_DeckWoodLightDE", segs=10, cap_top=True)


def add_folded_parasol_rack(sc, wx, wz, y_base, yaw_deg=0.0):
    """Timber A-frame rack holding 2 folded canvas parasols beside the cafe deck."""
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    def lp(lx, ly):
        return (wx + lx * ca - ly * sa, wz + lx * sa + ly * ca)

    for lx_e in (-0.46, 0.46):
        p = lp(lx_e, 0.0)
        box_w(sc, p[0] - 0.045, p[0] + 0.045, p[1] - 0.045, p[1] + 0.045, y_base, y_base + 1.42, "KS010_TimberDE")
    _o_box(sc, wx, wz, ca, sa, -0.56, 0.56, -0.12, 0.12, y_base, y_base + 0.08, "KS010_TimberDE")
    _o_box(sc, wx, wz, ca, sa, -0.56, 0.56, -0.05, 0.05, y_base + 1.34, y_base + 1.44, "KS010_TimberDE")
    for (lx_p, mat_c) in ((-0.18, "KS010_CafeCanvasRedDE"), (0.22, "KS010_CafeCanvasDE")):
        p = lp(lx_p, 0.06)
        cyl_3d(sc, (p[0], y_base + 0.08, p[1]), (p[0], y_base + 2.64, p[1]), 0.030, 0.026, "FurnDE_Timber", segs=5, cap_top=True)
        cyl_3d(sc, (p[0], y_base + 0.98, p[1]), (p[0], y_base + 1.62, p[1]), 0.115, 0.105, mat_c, segs=6, cap_top=False, smooth=False)
        cyl_3d(sc, (p[0], y_base + 1.62, p[1]), (p[0], y_base + 2.34, p[1]), 0.105, 0.035, mat_c, segs=6, cap_top=True, smooth=False)
        cyl_3d(sc, (p[0], y_base + 1.18, p[1]), (p[0], y_base + 1.25, p[1]), 0.120, 0.120, "KS010_TimberDE", segs=6, cap_top=True, smooth=False)
        cyl_3d(sc, (p[0], y_base + 2.34, p[1]), (p[0], y_base + 2.52, p[1]), 0.042, 0.012, "KS010_TimberDE", segs=5, cap_top=True)


def add_balcony_face_lean(sc, fr, floor_h, y_base, bays, floors_sel=(1, 2), mat_rail="FurnDE_AnthraciteSteel", mat_slab="KS010_AptSandstoneDE", with_flowers=False):
    """Lightweight French balcony slab + 3-bar iron railing aligned to compact window bays (+ optional Geranienkästen)."""
    L = float(fr["L"])
    margin = min(0.85, L * 0.10)
    span = max(0.5, L - 2.0 * margin)
    bay_w = span / max(1, bays)
    win_w = min(1.55, bay_w * 0.56)
    fl_h = float(floor_h)
    win_h = min(1.55, fl_h * 0.54)
    bay_idx = max(0, min(bays - 1, bays // 2))
    cu = margin + (bay_idx + 0.5) * bay_w
    hw = win_w * 0.5 + 0.10
    for fl in floors_sel:
        cy = y_base + fl * fl_h + fl_h * 0.54
        y0 = max(y_base + 0.35, cy - win_h * 0.5) - 0.06
        # projecting slab
        face_box(sc, fr, cu - hw, cu + hw, 0.0, 0.42, y0 - 0.07, y0, mat_slab, skip_top=False)
        # railing: 2 end posts + 3 horizontal bars + top handrail
        for ue in (cu - hw + 0.03, cu + hw - 0.03):
            face_box(sc, fr, ue - 0.028, ue + 0.028, 0.36, 0.42, y0, y0 + 0.94, mat_rail, skip_top=False, skip_back=True)
        for yb, thk in ((y0 + 0.93, 0.045), (y0 + 0.52, 0.028), (y0 + 0.16, 0.028)):
            face_box(sc, fr, cu - hw + 0.02, cu + hw - 0.02, 0.375, 0.415, yb, yb + thk, mat_rail, skip_top=False, skip_back=True)
        # 2 intermediate vertical bars
        for uk in (-0.33, 0.33):
            face_box(sc, fr, cu + uk * hw - 0.018, cu + uk * hw + 0.018, 0.385, 0.41, y0 + 0.16, y0 + 0.93, mat_rail, skip_top=True, skip_bottom=True, skip_back=True)
        if with_flowers:
            # 2 timber Geranienkästen hanging on the railing front (lush green leaf puffs + bright flower dots)
            for kf, (uf_off, fl_mat) in enumerate(((-0.44, "KS010_LifebuoyRedDE"), (0.44, "KS010_AhoiYellowDE"))):
                ufc = cu + uf_off * hw
                fw = min(hw * 0.62, 0.78)
                ufa, ufb = ufc - fw * 0.5, ufc + fw * 0.5
                y_tb = y0 + 0.74
                face_box(sc, fr, ufa, ufb, 0.42, 0.57, y_tb, y_tb + 0.15, "KS010_TimberDE", skip_top=False)
                for kl in range(4):
                    ul = ufa + 0.09 + (fw - 0.18) * kl / 3.0
                    pl = face_pt(fr, ul, y_tb + 0.20 + 0.03 * ((kl + kf) % 2), 0.48)
                    cyl_3d(sc, (pl[0], y_tb + 0.10, pl[2]), (pl[0], y_tb + 0.24 + 0.04 * ((kl + kf) % 2), pl[2]),
                           0.085, 0.045, "KS010_CitrusLeafDE" if (kl % 2 == 0) else "KS010_CitrusLeafLightDE", segs=4, cap_top=True, smooth=False)
                    if kl % 2 == 0:
                        pf = face_pt(fr, ul + 0.03, y_tb + 0.28 + 0.02 * ((kl + kf) % 2), 0.54)
                        cyl_3d(sc, (pf[0], y_tb + 0.24, pf[2]), (pf[0], y_tb + 0.32, pf[2]), 0.052, 0.036, fl_mat, segs=4, cap_top=True, smooth=False)


def _pick_street_face(bh, road_pts, min_L=6.8):
    """Return face key of bh whose outward normal best faces the nearest FSB road point to the building centroid."""
    faces = [str(i) for i in range(bh.n_edges)]
    if not faces:
        return None
    if not road_pts:
        return max(faces, key=lambda k: bh.faces[k]["L"])
    fp = getattr(bh, "footprint", None)
    if fp is None or len(fp) == 0:
        return max(faces, key=lambda k: bh.faces[k]["L"])
    cx = sum(float(p[0]) for p in fp) / float(len(fp))
    cz = sum(float(p[1]) for p in fp) / float(len(fp))
    best_pt = None
    best_d2 = 1e18
    for rx, rz in road_pts:
        d2 = (rx - cx) ** 2 + (rz - cz) ** 2
        if d2 < best_d2:
            best_d2 = d2
            best_pt = (rx, rz)
    cands = []
    for k in faces:
        fr = bh.faces[k]
        Lf = float(fr["L"])
        if Lf < min_L:
            continue
        mx = fr["p0"][0] + fr["ux"] * Lf * 0.5
        mz = fr["p0"][1] + fr["uz"] * Lf * 0.5
        vx, vz = best_pt[0] - mx, best_pt[1] - mz
        vl = math.hypot(vx, vz) or 1.0
        align = (fr["nx"] * vx + fr["nz"] * vz) / vl
        cands.append((align, Lf, k))
    if not cands:
        return max(faces, key=lambda k: bh.faces[k]["L"])
    cands.sort(reverse=True)
    return cands[0][2]


def _emit_rich_facade_windows(scene, bh, fk, floors, bays, with_shop_ground=False,
                              frame_mat="KS010_WindowFrameDE", lintel_mat="KS010_AptSandstoneDE",
                              rich=True, rich_trim=True):
    """Cycle 16 bespoke multi-pane urban windows: casing, THA7 glass, mullion+transom, stone lintel hood & sill.
    ~16 tris/window — reads distinctly architectural at street/heritage inspection distances vs plain black squares."""
    fr = bh.faces[fk]
    L = float(fr["L"])
    y_base = float(fr["y_base"])
    y_top = float(fr["y_top"])
    fl_h = (y_top - y_base) / max(1, floors)
    p0x, p0z = fr["p0"]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]

    def q(u0, u1, y0, y1, d, mat, force_up=False):
        def pt(u, y, dd):
            return scene.to_local(p0x + ux * u + nx * dd, y, p0z + uz * u + nz * dd)
        a, b, c, d2 = pt(u0, y0, d), pt(u1, y0, d), pt(u1, y1, d), pt(u0, y1, d)
        scene.mesh.add_quad_auto_uv(a, b, c, d2, mat, uv_scale=2.0, force_up=force_up)

    margin = min(0.85, L * 0.10)
    span = max(0.5, L - 2.0 * margin)
    bay_w = span / max(1, bays)
    win_w = min(1.52, bay_w * 0.54)
    win_h = min(1.50, fl_h * 0.52)
    start_fl = 1 if with_shop_ground else 0
    for fl in range(start_fl, floors):
        cy = y_base + fl * fl_h + fl_h * 0.52
        y0 = max(y_base + 0.36, cy - win_h * 0.5)
        y1 = min(y_top - 0.30, cy + win_h * 0.5)
        if y1 - y0 < 0.45:
            continue
        for b in range(bays):
            cu = margin + (b + 0.5) * bay_w
            u0, u1 = cu - win_w * 0.5, cu + win_w * 0.5
            # 1) cream casing frame (slightly larger apron)
            q(u0 - 0.10, u1 + 0.10, y0 - 0.08, y1 + 0.08, 0.026, frame_mat)
            # 2) THA7 glass pane
            q(u0, u1, y0, y1, 0.044, "THA7WindowAtlasDE")
            # 3) center mullion + transom sash bars in casing color (hero faces only to stay in budget)
            um = 0.5 * (u0 + u1)
            ym = y0 + (y1 - y0) * 0.62
            if rich:
                q(um - 0.032, um + 0.032, y0, y1, 0.058, frame_mat)
                q(u0, u1, ym - 0.028, ym + 0.028, 0.058, frame_mat)
            # 4) projecting sill
            q(u0 - 0.13, u1 + 0.13, y0 - 0.06, y0 - 0.02, 0.12, lintel_mat, force_up=True)
            if rich:
                # 5) sandstone window hood / lintel cap (classical urban stucco surround)
                q(u0 - 0.15, u1 + 0.15, y1 + 0.10, y1 + 0.22, 0.075, lintel_mat)
                q(u0 - 0.15, u1 + 0.15, y1 + 0.06, y1 + 0.10, 0.12, lintel_mat, force_up=True)
                # 6) raised keystone accent over each window
                q(um - 0.09, um + 0.09, y1 + 0.12, y1 + 0.32, 0.095, lintel_mat)
    # horizontal floor stringcourse lines across full facade (architectural banding)
    if rich_trim and floors >= 2:
        for fl in range(1, floors):
            yb = y_base + fl * fl_h
            q(0.12, L - 0.12, yb - 0.075, yb + 0.075, 0.055, lintel_mat)
    # ground-floor plinth/apron band + corner pilaster strips
    if rich_trim:
        q(0.10, L - 0.10, y_base - 0.05, y_base + 0.55, 0.045, "KS010_SandstoneWarmDE")
        q(0.16, L - 0.16, y_top - 0.14, y_top + 0.05, 0.065, lintel_mat)
        for u_c in (0.52, L - 0.52):
            q(u_c - 0.26, u_c + 0.26, y_base + 0.45, y_top - 0.10, 0.065, lintel_mat)

def add_lod2_building_lean(
    scene, bld, bbox, idx=0, wall_mat=None, roof=None, roof_mat=None, win_style=None,
    with_shop_ground=False, entry_other=False, shop_face_fk=None, road_pts=None,
):
    """Cycle 7/8 lean LoD2 builder: emits compact THA7 windows ONCE per canonical face (no alias duplication)."""
    corners_raw, metrics = kbk.oriented_rect_from_poly(bld["polygon_world"])
    corners = kbk.shrink_rect_clear_of_asphalt(scene, corners_raw, bbox, margin_m=0.8)
    if corners is None:
        return None
    w_mat, r_type, r_mat, w_sty = kbk.pick_kassel_materials(bld, idx)
    wall_mat = wall_mat or w_mat
    roof = roof or r_type
    roof_mat = roof_mat or r_mat
    win_style = win_style or w_sty
    h_total = float(bld.get("height_m") or 10.0)
    roof_allowance = 2.6 if roof in ("gable", "hip") else 0.4
    wall_h = max(3.2, h_total - roof_allowance)
    floors = max(1, min(12, int(round(wall_h / 3.15))))
    floor_h = max(2.75, min(3.85, wall_h / floors))
    bname = kbk._ascii_clean(bld.get("name") or bld.get("id") or f"b_{idx}", 28).replace(" ", "_")
    bh = scene.add_building(
        corners, floors=floors, floor_h=floor_h, roof=roof, roof_mat=roof_mat,
        wall_mat=wall_mat, plinth_h=0.65, mask=False, collider=True, name=f"b_{idx:03d}_{bname}",
    )
    bh.flush_faces()
    faces = [str(i) for i in range(bh.n_edges)]
    ordered = sorted(faces, key=lambda k: -float(bh.faces[k]["L"]))
    longest_face = ordered[0] if ordered else None
    shop_fk = None
    if with_shop_ground:
        if shop_face_fk and shop_face_fk in bh.faces and float(bh.faces[shop_face_fk]["L"]) >= 6.8:
            shop_fk = shop_face_fk
        elif road_pts:
            cand_fk = _pick_street_face(bh, road_pts, 6.8)
            shop_fk = cand_fk if (cand_fk and float(bh.faces[cand_fk]["L"]) >= 6.8) else (longest_face if (longest_face and float(bh.faces[longest_face]["L"]) >= 6.8) else None)
        else:
            shop_fk = longest_face if (longest_face and float(bh.faces[longest_face]["L"]) >= 6.8) else None
    bh._lean_shop_fk = shop_fk
    second_face = None
    if entry_other and len(ordered) > 1:
        for fk_e in ordered:
            if fk_e != shop_fk and float(bh.faces[fk_e]["L"]) >= 7.0:
                second_face = fk_e
                break
    bh._lean_second_fk = second_face
    for fk in ordered:
        Lf = float(bh.faces[fk]["L"])
        if Lf < 3.6:
            continue
        is_prim = (fk == longest_face)
        bays = max(1, min(6 if is_prim else 4, int(round(Lf / (3.8 if is_prim else 4.8)))))
        skip_ground = (fk == second_face and Lf >= 7.0) or (fk == shop_fk and Lf >= 6.8)
        # Cycle 16: rich multi-pane sash windows (casing+glass+mullion+transom+sill) on all faces;
        # stone lintel hoods / stringcourses / pilasters ONLY on primary, shop & street faces to stay in budget.
        is_hero_face = (fk == longest_face) or (fk == shop_fk) or (fk == second_face)
        _emit_rich_facade_windows(
            scene, bh, fk, floors=min(floors, 6), bays=bays, with_shop_ground=skip_ground,
            rich=(is_hero_face and Lf >= 7.5),
            rich_trim=(is_hero_face and Lf >= 7.5 and floors >= 2),
        )
    return bh


def add_roof_dormer_lean(sc, bh, fr, roof_mat="KS010_DormerSlateDE", trim_mat="KS010_DormerTrimDE", n_override=None):
    """Cycle 8: lean pitched-roof dormer(s) flush on rectangular building roof slope above face fr."""
    if bh.n_edges != 4 or bh.roof not in ("gable", "hip") or not fr:
        return 0
    L0 = float(bh.faces["0"]["L"])
    L1 = float(bh.faces["1"]["L"])
    perp = min(L0, L1)
    L = float(fr["L"])
    if perp < 6.0 or L < 6.2:
        return 0
    # Only place dormers on the true roof slope faces (not gable triangle ends)
    if bh.roof == "gable":
        # Ridge runs parallel to longer pair; slope faces are the long faces (L == max(L0,L1))
        if abs(L - max(L0, L1)) > 0.4:
            return 0
    overhang = 0.32
    y_e = bh.eave_y - 0.08
    y_r = bh.eave_y + bh.roof_h
    if y_r - y_e < 1.15:
        return 0
    d_in = min(0.85, max(0.55, perp * 0.15))

    def y_slope(dd):
        return y_e + (y_r - y_e) * (overhang - dd) / (overhang + perp * 0.5)

    y_b = y_slope(-d_in) - 0.16
    h_d = min(1.18, max(0.86, (y_r - y_e) * 0.50))
    w_d = min(1.42, max(1.02, L / 6.8))
    hip = (bh.roof == "hip")
    u_min = (perp * 0.5 + w_d * 0.5 + 0.55) if hip else (w_d * 0.62 + 0.55)
    u_max = L - u_min
    if u_max <= u_min:
        return 0
    span_u = u_max - u_min
    if n_override is not None:
        n_d = int(n_override)
    else:
        n_d = 1 if span_u < 4.4 else (2 if span_u < 10.5 else 3)
    nx_f, nz_f = fr["nx"], fr["nz"]
    count = 0
    for k in range(n_d):
        u_d = u_min + span_u * ((k + 0.5) / n_d)
        u0, u1 = u_d - w_d * 0.5, u_d + w_d * 0.5
        y_t = y_b + h_d
        # embedded dormer body (slate cheeks, rear buried in roof slope)
        face_box(sc, fr, u0, u1, -d_in - 1.15, -d_in, y_b - 0.40, y_t, roof_mat, skip_top=True, skip_bottom=True, skip_back=True)
        # front face panel (warm trim stucco/sandstone)
        face_box(sc, fr, u0, u1, -d_in - 0.015, -d_in + 0.015, y_b, y_t, trim_mat, skip_top=False, skip_back=True)
        # recessed THA7 dormer window + mullion cross + frame & sill
        ww, wh = w_d * 0.60, h_d * 0.54
        yw0 = y_b + h_d * 0.22
        yw1 = yw0 + wh
        face_quad(sc, fr, u_d - ww * 0.5, u_d + ww * 0.5, yw0, yw1, -d_in + 0.022, "THA7WindowAtlasDE")
        fm = "KS010_WindowFrameDE"
        face_quad(sc, fr, u_d - ww * 0.5 - 0.065, u_d - ww * 0.5, yw0 - 0.05, yw1 + 0.05, -d_in + 0.042, fm)
        face_quad(sc, fr, u_d + ww * 0.5, u_d + ww * 0.5 + 0.065, yw0 - 0.05, yw1 + 0.05, -d_in + 0.042, fm)
        face_quad(sc, fr, u_d - ww * 0.5, u_d + ww * 0.5, yw1, yw1 + 0.06, -d_in + 0.042, fm)
        face_quad(sc, fr, u_d - ww * 0.5 - 0.09, u_d + ww * 0.5 + 0.09, yw0 - 0.08, yw0, -d_in + 0.072, fm)
        face_quad(sc, fr, u_d - 0.026, u_d + 0.026, yw0, yw1, -d_in + 0.038, fm)
        face_quad(sc, fr, u_d - ww * 0.5, u_d + ww * 0.5, 0.5 * (yw0 + yw1) - 0.026, 0.5 * (yw0 + yw1) + 0.026, -d_in + 0.038, fm)
        # small triangular gable pediment cap + two sloped slate roof planes meeting back into main roof
        y_apex = y_t + 0.36
        p_bl = face_pt(fr, u0, y_t, -d_in + 0.01)
        p_br = face_pt(fr, u1, y_t, -d_in + 0.01)
        p_ap = face_pt(fr, u_d, y_apex, -d_in + 0.01)
        tri_w(sc, p_bl, p_br, p_ap, roof_mat, out_w=(nx_f, 0.0, nz_f))
        # sloped roof flanks extending back into main roof slope
        y_back = y_apex + 0.34
        b_bl0 = face_pt(fr, u0 - 0.08, y_t - 0.03, -d_in + 0.06)
        b_br0 = face_pt(fr, u1 + 0.08, y_t - 0.03, -d_in + 0.06)
        b_ap0 = face_pt(fr, u_d, y_apex + 0.02, -d_in + 0.04)
        b_bl1 = face_pt(fr, u0 - 0.08, y_t + 0.24, -d_in - 1.15)
        b_br1 = face_pt(fr, u1 + 0.08, y_t + 0.24, -d_in - 1.15)
        b_ap1 = face_pt(fr, u_d, y_back, -d_in - 1.15)
        # left and right roof slopes (outward normals via quad_w automatic winding check)
        quad_w(sc, b_bl0, b_ap0, b_ap1, b_bl1, roof_mat, out_w=(nx_f * 0.55 - fr["ux"] * 0.55, 1.0, nz_f * 0.55 - fr["uz"] * 0.55))
        quad_w(sc, b_br0, b_ap0, b_ap1, b_br1, roof_mat, out_w=(nx_f * 0.55 + fr["ux"] * 0.55, 1.0, nz_f * 0.55 + fr["uz"] * 0.55))
        count += 1
    return count


def add_chimney_lean(sc, bh, fr, u, roof_mat="KS010_AptSandstoneDE"):
    """Compact grounded masonry chimney with cap & twin clay pots near roof ridge."""
    if bh.n_edges != 4 or bh.roof not in ("gable", "hip"):
        return
    L0, L1 = float(bh.faces["0"]["L"]), float(bh.faces["1"]["L"])
    perp = min(L0, L1)
    if bh.roof == "gable" and abs(float(fr["L"]) - max(L0, L1)) > 0.4:
        return
    overhang = 0.32
    d_in = perp * 0.5 + 0.25  # slightly past ridge toward ridge center
    y_r = bh.eave_y + bh.roof_h
    p_base = face_pt(fr, u, y_r - 0.55, -d_in + 0.35)
    p_top = face_pt(fr, u, y_r + 1.05, -d_in + 0.35)
    bx, bz = p_base[0], p_base[2]
    tx, tz = p_top[0], p_top[2]
    cyl_3d(sc, (bx, y_r - 0.70, bz), (tx, y_r + 0.95, tz), 0.34, 0.30, roof_mat, segs=4, cap_top=True, smooth=False)
    cyl_3d(sc, (tx, y_r + 0.95, tz), (tx, y_r + 1.08, tz), 0.42, 0.36, "KS010_DormerSlateDE", segs=4, cap_top=True, smooth=False)
    for off in (-0.14, 0.14):
        ox = tx + fr["ux"] * off
        oz = tz + fr["uz"] * off
        cyl_3d(sc, (ox, y_r + 1.06, oz), (ox, y_r + 1.42, oz), 0.095, 0.078, "KS010_AptTerracottaDE", segs=5, cap_top=True, smooth=False)


def add_cafe_window_face(sc, fr, u0, u1, y0, y1, panes_x=3, panes_y=2):
    """Bespoke multi-light café window with cream timber frame, mullions & THA7 glass on a face."""
    d_glass = 0.030
    face_quad(sc, fr, u0, u1, y0, y1, d_glass, "THA7WindowAtlasDE")
    fm = "KS010_WindowFrameDE"
    # outer cream timber frame (jambs, header, sill)
    face_quad(sc, fr, u0 - 0.095, u0, y0 - 0.05, y1 + 0.10, 0.048, fm)
    face_quad(sc, fr, u1, u1 + 0.095, y0 - 0.05, y1 + 0.10, 0.048, fm)
    face_quad(sc, fr, u0 - 0.10, u1 + 0.10, y1, y1 + 0.10, 0.050, fm)
    face_quad(sc, fr, u0 - 0.12, u1 + 0.12, y0 - 0.075, y0, 0.075, fm)
    # mullions & transom
    for k in range(1, panes_x):
        um = u0 + (u1 - u0) * k / panes_x
        face_quad(sc, fr, um - 0.026, um + 0.026, y0, y1, 0.058, fm)
    for k in range(1, panes_y):
        ym = y0 + (y1 - y0) * k / panes_y
        face_quad(sc, fr, u0, u1, ym - 0.028, ym + 0.028, 0.056, fm)


def add_boathouse_wall_lantern(sc, fr, u, y_c, d_out=0.78):
    """Subtle warm café wall lantern (dark iron bracket, tapered hood, amber non-blown-out glass) on any face."""
    # Wall backplate
    face_box(sc, fr, u - 0.10, u + 0.10, 0.015, 0.075, y_c - 0.16, y_c + 0.30, "FurnDE_AnthraciteSteel", skip_top=False, skip_back=True)
    # Horizontal bracket arm + diagonal brace
    p0 = face_pt(fr, u, y_c + 0.25, 0.06)
    p1 = face_pt(fr, u, y_c + 0.25, d_out)
    cyl_3d(sc, p0, p1, 0.026, 0.022, "FurnDE_AnthraciteSteel", segs=4, cap_top=True)
    p2 = face_pt(fr, u, y_c - 0.02, 0.06)
    p3 = face_pt(fr, u, y_c + 0.24, d_out - 0.13)
    cyl_3d(sc, p2, p3, 0.020, 0.018, "FurnDE_AnthraciteSteel", segs=4, cap_top=False)
    # World center of hanging lantern (aligned to west facade orientation)
    pw = face_pt(fr, u, y_c, d_out)
    wx, wz = pw[0], pw[2]
    # Hanging stem rod + 4-sided tapered hood
    cyl_3d(sc, (wx, y_c + 0.25, wz), (wx, y_c + 0.17, wz), 0.022, 0.020, "FurnDE_AnthraciteSteel", segs=4, cap_top=False)
    cyl_3d(sc, (wx, y_c + 0.075, wz), (wx, y_c + 0.185, wz), 0.165, 0.028, "KS010_QuayBasaltDE", segs=4, cap_top=True, smooth=False)
    # 4-sided warm amber glass core (subtle non-emissive warm lantern look — never blown out)
    box_w(sc, wx - 0.068, wx + 0.068, wz - 0.068, wz + 0.068, y_c - 0.115, y_c + 0.085, "KS010_WarmLampGlowDE")
    # 4 slim iron corner frame bars + base plate
    for (dx_c, dz_c) in ((-0.075, -0.075), (0.075, -0.075), (0.075, 0.075), (-0.075, 0.075)):
        box_w(sc, wx + dx_c - 0.015, wx + dx_c + 0.015, wz + dz_c - 0.015, wz + dz_c + 0.015, y_c - 0.13, y_c + 0.095, "FurnDE_AnthraciteSteel")
    box_w(sc, wx - 0.098, wx + 0.098, wz - 0.098, wz + 0.098, y_c - 0.155, y_c - 0.125, "FurnDE_AnthraciteSteel")


def add_ahoi_boathouse(sc):
    """Cycle 7 bespoke Ahoi! Bootsverleih & Café boathouse with timber siding, café windows, striped awning & crisp sign."""
    corners_ah = [(7182.91, -6439.92), (7185.04, -6473.0), (7201.94, -6471.91), (7199.81, -6438.83)]
    bh_ah = sc.add_building(
        corners_ah, floors=1, floor_h=3.2, roof="gable", roof_mat="roof_slate_de",
        wall_mat="KS010_TimberDE", plinth_h=0.65, mask=False, collider=True, name="ahoi_boathouse",
    )
    bh_ah.flush_faces()
    fkeys = [str(i) for i in range(bh_ah.n_edges)]
    west_fk = min(fkeys, key=lambda k: bh_ah.faces[k]["nx"])
    east_fk = max(fkeys, key=lambda k: bh_ah.faces[k]["nx"])
    north_fk = max(fkeys, key=lambda k: bh_ah.faces[k]["nz"])
    south_fk = min(fkeys, key=lambda k: bh_ah.faces[k]["nz"])
    fr_w = bh_ah.faces[west_fk]
    fr_e = bh_ah.faces[east_fk]
    fr_s = bh_ah.faces[south_fk]
    fr_n = bh_ah.faces[north_fk]
    Lw = float(fr_w["L"])
    yb = float(bh_ah.plinth_top_y)   # ~138.69
    ye = float(bh_ah.eave_y)         # ~141.89
    yr = ye + float(bh_ah.roof_h)    # ~145.49

    # --- East & north gables: crisp compact windows (lean) ---
    kbk._emit_compact_facade_windows(sc, bh_ah, east_fk, floors=1, bays=6, with_shop_ground=False)
    # --- West café front: warm horizontal timber board-and-batten siding ---
    face_quad(sc, fr_w, 0.0, Lw, yb + 0.02, ye - 0.02, 0.012, "KS010_DeckWoodLightDE")
    # horizontal clapboard shadow joints (single thin stripes)
    y_s = yb + 0.34
    while y_s < ye - 0.16:
        face_quad(sc, fr_w, 0.18, Lw - 0.18, y_s, y_s + 0.048, 0.026, "KS010_TimberDE")
        y_s += 0.285
    # dark wainscot band at base and frieze beam under eave
    face_quad(sc, fr_w, 0.0, Lw, yb + 0.02, yb + 0.30, 0.022, "KS010_TimberDE")
    face_quad(sc, fr_w, 0.0, Lw, ye - 0.24, ye - 0.02, 0.030, "KS010_TimberDE")
    # vertical structural timber posts flanking the bays
    for up in (0.30, 4.30, 8.30, 12.30, 22.50, 26.50, 30.50, Lw - 0.28):
        face_box(sc, fr_w, up - 0.095, up + 0.095, 0.02, 0.085, yb + 0.02, ye - 0.02, "KS010_TimberDE", skip_top=True, skip_back=True)
    # trim corner boards at both ends
    for up in (0.22, Lw - 0.22):
        face_box(sc, fr_w, up - 0.12, up + 0.12, 0.03, 0.10, yb + 0.02, ye - 0.02, "KS010_TimberDE", skip_top=True, skip_back=True)
    # 5 multi-light café windows in bays
    for uc_w in (2.30, 6.30, 10.30, 24.50, 28.50):
        add_cafe_window_face(sc, fr_w, uc_w - 1.38, uc_w + 1.38, yb + 0.82, yb + 2.62, panes_x=3, panes_y=2)
    # --- Service bay (u 12.3..22.5): glazed café door, service hatch, timber counter, striped awning & sign ---
    # Glazed café entry door near left post
    du0, du1 = 13.15, 14.30
    dy0, dy1 = yb + 0.04, yb + 2.42
    face_quad(sc, fr_w, du0 + 0.07, du1 - 0.07, dy0 + 0.06, dy1 - 0.08, 0.032, "THA7WindowAtlasDE")
    face_quad(sc, fr_w, du0 + 0.07, du1 - 0.07, dy0 + 0.06, dy0 + 0.42, 0.036, "KS010_AhoiBlueDE")
    for (ua, ub, va, vb) in ((du0, du0 + 0.08, dy0, dy1), (du1 - 0.08, du1, dy0, dy1),
                             (du0, du1, dy1 - 0.09, dy1), (du0, du1, dy0, dy0 + 0.07),
                             (0.5 * (du0 + du1) - 0.035, 0.5 * (du0 + du1) + 0.035, dy0 + 0.05, dy1 - 0.09)):
        face_quad(sc, fr_w, ua, ub, va, vb, 0.052, "KS010_WindowFrameDE")
    # vertical brass pull handle
    face_box(sc, fr_w, du1 - 0.24, du1 - 0.19, 0.055, 0.10, dy0 + 0.95, dy0 + 1.30, "KS010_GoldDE", skip_top=False)
    # Service counter hatch (large multi-pane serving window)
    cu0, cu1 = 15.05, 20.05
    cy0, cy1 = yb + 0.56, yb + 2.06
    face_quad(sc, fr_w, cu0, cu1, cy0, cy1, 0.032, "THA7WindowAtlasDE")
    for k_c in range(1, 4):
        um = cu0 + (cu1 - cu0) * k_c / 4.0
        face_quad(sc, fr_w, um - 0.032, um + 0.032, cy0, cy1, 0.060, "KS010_WindowFrameDE")
    ycm = 0.5 * (cy0 + cy1)
    face_quad(sc, fr_w, cu0, cu1, ycm - 0.035, ycm + 0.035, 0.058, "KS010_WindowFrameDE")
    for (ua, ub, va, vb) in ((cu0 - 0.09, cu0, cy0 - 0.05, cy1 + 0.10), (cu1, cu1 + 0.09, cy0 - 0.05, cy1 + 0.10),
                             (cu0 - 0.10, cu1 + 0.10, cy1, cy1 + 0.10)):
        face_quad(sc, fr_w, ua, ub, va, vb, 0.052, "KS010_WindowFrameDE")
    # Projecting timber service counter shelf + brackets + blue apron
    face_box(sc, fr_w, cu0 - 0.22, cu1 + 0.22, 0.03, 0.56, cy0 - 0.10, cy0 - 0.02, "KS010_DeckWoodLightDE", skip_top=False)
    face_quad(sc, fr_w, cu0 - 0.18, cu1 + 0.18, cy0 - 0.44, cy0 - 0.10, 0.045, "KS010_AhoiBlueDE")
    for ub_c in (cu0 - 0.05, cu1 + 0.05):
        face_box(sc, fr_w, ub_c - 0.06, ub_c + 0.06, 0.04, 0.50, cy0 - 0.40, cy0 - 0.10, "KS010_TimberDE", skip_top=True)
    # --- Striped service-counter awning (blue & cream) ---
    n_st = 8
    au0, au1 = 12.55, 22.25
    ay_top = ye - 0.78
    ay_front = ye - 1.26
    ad_top, ad_front = 0.10, 1.72
    for k_s in range(n_st):
        ua = au0 + (au1 - au0) * k_s / n_st
        ub = au0 + (au1 - au0) * (k_s + 1) / n_st
        m_st = "KS010_AhoiBlueDE" if (k_s % 2 == 0) else "KS010_CafeCanvasDE"
        p_tl = face_pt(fr_w, ua, ay_top, ad_top); p_tr = face_pt(fr_w, ub, ay_top, ad_top)
        p_bl = face_pt(fr_w, ua, ay_front, ad_front); p_br = face_pt(fr_w, ub, ay_front, ad_front)
        # top slope, underside, front valance
        quad_w(sc, p_tl, p_tr, p_br, p_bl, m_st, out_w=(fr_w["nx"] * 0.45, 1.0, fr_w["nz"] * 0.45))
        quad_w(sc, p_tl, p_bl, p_br, p_tr, m_st, out_w=(-fr_w["nx"] * 0.45, -1.0, -fr_w["nz"] * 0.45))
        v_bl = (p_bl[0], ay_front - 0.17, p_bl[2]); v_br = (p_br[0], ay_front - 0.17, p_br[2])
        quad_w(sc, p_bl, p_br, v_br, v_bl, m_st, out_w=(fr_w["nx"], 0.0, fr_w["nz"]))
    # awning support arms at both ends
    for ua in (au0 + 0.12, au1 - 0.12):
        pa0 = face_pt(fr_w, ua, ay_top - 0.06, 0.06)
        pa1 = face_pt(fr_w, ua, ay_front - 0.04, ad_front - 0.04)
        cyl_3d(sc, pa0, pa1, 0.032, 0.028, "KS010_TimberDE", segs=4, cap_top=True)
    # --- Crisp AHOI fascia sign board above awning ---
    sa0, sa1 = 12.45, 22.35
    sy0, sy1 = ye - 0.72, ye - 0.06
    face_box(sc, fr_w, sa0, sa1, 0.04, 0.16, sy0, sy1, "KS010_AhoiBlueDE", skip_top=False)
    face_box(sc, fr_w, sa0 - 0.04, sa1 + 0.04, 0.04, 0.19, sy1 - 0.07, sy1 + 0.02, "KS010_AhoiYellowDE", skip_top=False)
    face_box(sc, fr_w, sa0 - 0.04, sa1 + 0.04, 0.04, 0.19, sy0 - 0.02, sy0 + 0.06, "KS010_AhoiYellowDE", skip_top=False)
    sign_mat = _make_ahoi_sign_mat(sc)
    face_quad_uv(sc, fr_w, 14.35, 20.45, sy0 + 0.09, sy1 - 0.10, 0.172, sign_mat, uv_rect=(0.0, 0.0, 1.0, 1.0))
    # --- South gable end (faces jetty/water): large sliding boathouse door + loft windows ---
    Ls = float(fr_s["L"])
    face_quad(sc, fr_s, 0.0, Ls, yb + 0.02, ye - 0.02, 0.012, "KS010_DeckWoodLightDE")
    y_s = yb + 0.34
    while y_s < ye - 0.16:
        face_quad(sc, fr_s, 0.15, Ls - 0.15, y_s, y_s + 0.048, 0.026, "KS010_TimberDE")
        y_s += 0.285
    du0_s, du1_s = 5.65, 11.29
    dy0_s, dy1_s = yb + 0.06, ye - 0.14
    face_box(sc, fr_s, du0_s, du1_s, 0.02, 0.075, dy0_s, dy1_s, "KS010_TimberDE", skip_top=False)
    # vertical door planks + dark iron hinges / cross-brace
    for k_p in range(1, 6):
        up = du0_s + (du1_s - du0_s) * k_p / 6.0
        face_quad(sc, fr_s, up - 0.035, up + 0.035, dy0_s + 0.04, dy1_s - 0.04, 0.082, "KS010_DeckWoodLightDE")
    face_box(sc, fr_s, du0_s - 0.10, du1_s + 0.10, 0.04, 0.13, dy0_s - 0.08, dy0_s + 0.03, "FurnDE_AnthraciteSteel", skip_top=False)
    face_box(sc, fr_s, du0_s - 0.10, du1_s + 0.10, 0.04, 0.13, dy1_s - 0.04, dy1_s + 0.07, "FurnDE_AnthraciteSteel", skip_top=False)
    # diagonal timber Z-braces on door face
    for (ua, va, ub, vb) in ((du0_s + 0.12, dy0_s + 0.28, du1_s - 0.12, dy1_s - 0.32),
                             (du0_s + 0.12, dy1_s - 0.32, du1_s - 0.12, dy0_s + 0.28)):
        pt_a = face_pt(fr_s, ua, va, 0.088); pt_b = face_pt(fr_s, ub, vb, 0.088)
        cyl_3d(sc, pt_a, pt_b, 0.045, 0.045, "KS010_TimberDE", segs=4, cap_top=True)
    # flanking small square windows + gable loft window
    for uc_s in (2.55, Ls - 2.55):
        add_cafe_window_face(sc, fr_s, uc_s - 0.72, uc_s + 0.72, yb + 0.95, yb + 2.22, panes_x=2, panes_y=2)
    add_cafe_window_face(sc, fr_s, Ls * 0.5 - 0.85, Ls * 0.5 + 0.85, ye + 0.42, ye + 1.42, panes_x=3, panes_y=1)
    # north gable end: compact windows + loft window
    kbk._emit_compact_facade_windows(sc, bh_ah, north_fk, floors=1, bays=3, with_shop_ground=False)
    Ln = float(fr_n["L"])
    face_quad(sc, fr_n, 0.0, Ln, yb + 0.02, ye - 0.02, 0.012, "KS010_DeckWoodLightDE")
    y_s = yb + 0.34
    while y_s < ye - 0.16:
        face_quad(sc, fr_n, 0.15, Ln - 0.15, y_s, y_s + 0.048, 0.026, "KS010_TimberDE")
        y_s += 0.285
    add_cafe_window_face(sc, fr_n, Ln * 0.5 - 0.85, Ln * 0.5 + 0.85, ye + 0.42, ye + 1.42, panes_x=3, panes_y=1)
    # --- Timber bargeboards on both gable ends + ridge cap + eave gutter ---
    for fr_g, Lg in ((fr_s, Ls), (fr_n, Ln)):
        p_eL = face_pt(fr_g, -0.30, ye - 0.10, 0.34)
        p_eR = face_pt(fr_g, Lg + 0.30, ye - 0.10, 0.34)
        p_ap = face_pt(fr_g, Lg * 0.5, yr + 0.02, 0.30)
        cyl_3d(sc, p_eL, p_ap, 0.105, 0.105, "KS010_TimberDE", segs=4, cap_top=True)
        cyl_3d(sc, p_eR, p_ap, 0.105, 0.105, "KS010_TimberDE", segs=4, cap_top=True)
        # gable apex finial drop board
        p_fin = face_pt(fr_g, Lg * 0.5, yr - 0.05, 0.30)
        cyl_3d(sc, (p_fin[0], yr + 0.10, p_fin[2]), (p_fin[0], yr - 0.48, p_fin[2]), 0.085, 0.06, "KS010_TimberDE", segs=4, cap_top=True)
    p_ridge_s = face_pt(fr_s, Ls * 0.5, yr + 0.04, 0.0)
    p_ridge_n = face_pt(fr_n, Ln * 0.5, yr + 0.04, 0.0)
    cyl_3d(sc, p_ridge_s, p_ridge_n, 0.14, 0.14, "KS010_SlateDarkDE", segs=4, cap_top=True)
    # west eave gutter & 2 downspouts
    face_box(sc, fr_w, 0.15, Lw - 0.15, 0.16, 0.28, ye - 0.05, ye + 0.03, "KS010_TimberDE", skip_top=False)
    for ud in (1.35, Lw - 1.55):
        pd0 = face_pt(fr_w, ud, ye - 0.05, 0.20)
        pd1 = face_pt(fr_w, ud, yb - 0.05, 0.18)
        cyl_3d(sc, pd0, pd1, 0.055, 0.055, "KS010_QuayBasaltDE", segs=5, cap_top=False)
    # Cycle 8 Fix #2: subtle warm café wall-lantern accents on timber posts flanking windows & service bay
    for ul in (4.30, 8.30, 12.30, 22.50, 26.50):
        add_boathouse_wall_lantern(sc, fr_w, ul, yb + 2.80, d_out=0.80)
    return bh_ah


def add_rope_bollard(sc, wx, wz, y_base, top_y, coil_d=0.22, n_coils=2, mat_post="KS010_TimberDE"):
    """Weathered timber mooring bollard with twisted rope coils around its head."""
    cyl_3d(sc, (wx, y_base, wz), (wx, top_y, wz), 0.115, 0.105, mat_post, segs=6, cap_top=True)
    # domed weathered timber cap
    cyl_3d(sc, (wx, top_y, wz), (wx, top_y + 0.07, wz), 0.125, 0.095, mat_post, segs=6, cap_top=True)
    for kc in range(n_coils):
        yc = top_y - 0.16 - kc * 0.105
        cyl_3d(sc, (wx, yc, wz), (wx, yc + 0.075, wz), coil_d * 0.5, coil_d * 0.5, "KS010_RopeTanDE", segs=8, cap_top=True, smooth=False)


def add_entry_door_lean(sc, fr, y_base, center_u=None, width=1.12, height=2.25):
    """Lean German Haustuer entry portal with granite surround, dark frame, glazed sidelight & canopy."""
    L = float(fr["L"])
    uc = (L * 0.5) if center_u is None else float(center_u)
    hw = width * 0.5
    u0, u1 = uc - hw, uc + hw
    # granite jamb surrounds + lintel + threshold step
    face_box(sc, fr, u0 - 0.20, u0, 0.0, 0.20, y_base - 0.02, y_base + height + 0.16, "KS010_AptSandstoneDE", skip_top=True, skip_back=True)
    face_box(sc, fr, u1, u1 + 0.20, 0.0, 0.20, y_base - 0.02, y_base + height + 0.16, "KS010_AptSandstoneDE", skip_top=True, skip_back=True)
    face_box(sc, fr, u0 - 0.24, u1 + 0.24, 0.0, 0.24, y_base + height + 0.08, y_base + height + 0.26, "KS010_AptSandstoneDE", skip_top=False, skip_back=True)
    face_box(sc, fr, u0 - 0.16, u1 + 0.16, 0.0, 0.42, y_base - 0.10, y_base + 0.03, "KS010_AptSandstoneDE", skip_top=False)
    # dark metal door frame + warm timber door leaf + upper glass light
    face_box(sc, fr, u0, u0 + 0.10, 0.02, 0.14, y_base, y_base + height, "FurnDE_AnthraciteSteel", skip_top=True, skip_back=True)
    face_box(sc, fr, u1 - 0.10, u1, 0.02, 0.14, y_base, y_base + height, "FurnDE_AnthraciteSteel", skip_top=True, skip_back=True)
    face_box(sc, fr, u0, u1, 0.02, 0.14, y_base + height - 0.10, y_base + height, "FurnDE_AnthraciteSteel", skip_top=False, skip_back=True)
    face_quad(sc, fr, u0 + 0.10, u1 - 0.10, y_base + 0.04, y_base + height - 0.10, 0.055, "KS010_TimberDE")
    face_quad(sc, fr, u0 + 0.20, u1 - 0.20, y_base + 1.08, y_base + height - 0.22, 0.075, "THA7WindowAtlasDE")
    face_quad(sc, fr, u0 + 0.13, u1 - 0.13, y_base + 0.92, y_base + 1.02, 0.070, "KS010_WindowFrameDE")
    # small flat rain canopy on 2 steel brackets
    face_box(sc, fr, u0 - 0.34, u1 + 0.34, 0.06, 0.96, y_base + height + 0.28, y_base + height + 0.37, "KS010_QuayBasaltDE", skip_top=False)
    p_c0 = face_pt(fr, u0 - 0.18, y_base + height + 0.27, 0.08)
    p_c1 = face_pt(fr, u0 - 0.18, y_base + height + 0.27, 0.90)
    p_c0b = face_pt(fr, u1 + 0.18, y_base + height + 0.27, 0.08)
    p_c1b = face_pt(fr, u1 + 0.18, y_base + height + 0.27, 0.90)
    cyl_3d(sc, p_c0, p_c1, 0.028, 0.026, "FurnDE_AnthraciteSteel", segs=4, cap_top=True)
    cyl_3d(sc, p_c0b, p_c1b, 0.028, 0.026, "FurnDE_AnthraciteSteel", segs=4, cap_top=True)


def add_rope_coil(sc, px, pz, y_base, r_outer=0.235, h=0.075):
    """Rope wraps around an existing square timber post/post top."""
    cyl_3d(sc, (px, y_base, pz), (px, y_base + h, pz), r_outer, r_outer, "KS010_RopeTanDE", segs=8, cap_top=True, smooth=False)


def add_rope_span(sc, p0, p1, sag=0.14, r=0.024, n_seg=2):
    """Sagging weathered mooring rope between two bollard points (3D xyz)."""
    prev = p0
    for k in range(1, n_seg + 1):
        t = k / float(n_seg)
        cur = (p0[0] + (p1[0] - p0[0]) * t,
               p0[1] + (p1[1] - p0[1]) * t - sag * 4.0 * t * (1.0 - t),
               p0[2] + (p1[2] - p0[2]) * t)
        cyl_3d(sc, prev, cur, r, r, "KS010_RopeTanDE", segs=4, cap_top=(k == n_seg), smooth=False)
        prev = cur


def sweep_beveled_slab(sc, pts, hw_list, ht_list, w_dir, t_dir, mat):
    """Build a continuous beveled rectangular/octagonal forged-steel slab along 3D centerline pts.
    hw_list: half-width along w_dir at each point; ht_list: half-thickness along t_dir at each point."""
    n = len(pts)
    rings = []
    for i in range(n):
        c = pts[i]
        hw = hw_list[i]
        ht = ht_list[i]
        wd = w_dir[i] if isinstance(w_dir, list) else w_dir
        td = t_dir[i] if isinstance(t_dir, list) else t_dir
        # 8-vertex beveled profile (chamfered slab cross-section)
        prof = (
            (1.0, 0.55), (0.62, 1.0), (-0.62, 1.0), (-1.0, 0.55),
            (-1.0, -0.55), (-0.62, -1.0), (0.62, -1.0), (1.0, -0.55),
        )
        ring = []
        for ku, kt in prof:
            ring.append((
                c[0] + wd[0] * (ku * hw) + td[0] * (kt * ht),
                c[1] + wd[1] * (ku * hw) + td[1] * (kt * ht),
                c[2] + wd[2] * (ku * hw) + td[2] * (kt * ht),
            ))
        rings.append(ring)
    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(8):
            kj = (k + 1) % 8
            p0, p1, p2, p3 = r0[k], r0[kj], r1[kj], r1[k]
            # outward normal from centerline midpoint
            cx = 0.25 * (p0[0] + p1[0] + p2[0] + p3[0]) - 0.5 * (pts[i][0] + pts[i + 1][0])
            cy = 0.25 * (p0[1] + p1[1] + p2[1] + p3[1]) - 0.5 * (pts[i][1] + pts[i + 1][1])
            cz = 0.25 * (p0[2] + p1[2] + p2[2] + p3[2]) - 0.5 * (pts[i][2] + pts[i + 1][2])
            m_use = mat(i, k) if callable(mat) else mat
            quad_w(sc, p0, p1, p2, p3, m_use, out_w=(cx, cy, cz))
    # Tip caps
    for (ring, ctr, sgn) in ((rings[0], pts[0], -1.0), (rings[-1], pts[-1], 1.0)):
        if hw_list[0 if sgn < 0 else -1] > 0.02:
            p_dir = (ring[0][0] - ring[4][0], ring[0][1] - ring[4][1], ring[0][2] - ring[4][2])
            m_cap = mat(-1 if sgn < 0 else n, 0) if callable(mat) else mat
            tri_w(sc, ctr, ring[2], ring[6], m_cap, out_w=p_dir)


def add_bank_revetment(sc, pts_xz, mat_wall="KS010_SandstoneWarmDE", mat_cap="KS010_SandstoneDE",
                       width=0.95, wall_h=0.78, water_side_sign=1.0, guard_asphalt=True,
                       mat_cap_fascia="KS010_SandstoneDarkDE", cap_overhang=0.06, add_courses=False):
    """Stone riverbank revetment wall + profiled overhanging capstone along polyline pts_xz (buried skirt, 0 road hits)."""
    if len(pts_xz) < 2:
        return 0
    # Densify to ~6m segments and verify none touch asphalt
    dense = []
    for i in range(len(pts_xz) - 1):
        a, b = pts_xz[i], pts_xz[i + 1]
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        ns = max(1, int(math.ceil(seg / 6.5)))
        for k in range(ns):
            t = k / float(ns)
            dense.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    dense.append(pts_xz[-1])
    if guard_asphalt and any(sc.is_asphalt(p[0], p[1]) for p in dense):
        return 0
    count = 0
    hw = width * 0.5
    cap_hw = hw + cap_overhang
    for i in range(len(dense) - 1):
        a, b = dense[i], dense[i + 1]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 1e-3:
            continue
        nx, nz = -dz / L * water_side_sign, dx / L * water_side_sign
        ya = sc.ground_y(*a)
        yb = sc.ground_y(*b)
        y_top = max(ya, yb, 137.35) + wall_h
        y_base = min(ya, yb) - 1.5
        # 4 corners on river side and land side
        a_out = (a[0] + nx * hw, a[1] + nz * hw)
        b_out = (b[0] + nx * hw, b[1] + nz * hw)
        a_in = (a[0] - nx * hw, a[1] - nz * hw)
        b_in = (b[0] - nx * hw, b[1] - nz * hw)
        # Overhanging coping slab corners
        a_cout = (a[0] + nx * cap_hw, a[1] + nz * cap_hw)
        b_cout = (b[0] + nx * cap_hw, b[1] + nz * cap_hw)
        a_cin = (a[0] - nx * cap_hw, a[1] - nz * cap_hw)
        b_cin = (b[0] - nx * cap_hw, b[1] - nz * cap_hw)
        cap_bot = y_top - 0.20
        # Water-facing vertical wall (with slight batter)
        quad_w(sc, (a_out[0] - nx * 0.16, y_base, a_out[1] - nz * 0.16), (b_out[0] - nx * 0.16, y_base, b_out[1] - nz * 0.16),
               (b_out[0], cap_bot, b_out[1]), (a_out[0], cap_bot, a_out[1]), mat_wall, out_w=(nx, 0.0, nz))
        # Top cap slab (weathered coping)
        quad_w(sc, (a_cin[0], y_top, a_cin[1]), (b_cin[0], y_top, b_cin[1]),
               (b_cout[0], y_top, b_cout[1]), (a_cout[0], y_top, a_cout[1]), mat_cap, out_w=(0.0, 1.0, 0.0))
        # Cap fascia lip facing water
        quad_w(sc, (a_cout[0], cap_bot, a_cout[1]), (b_cout[0], cap_bot, b_cout[1]),
               (b_cout[0], y_top, b_cout[1]), (a_cout[0], y_top, a_cout[1]), mat_cap_fascia, out_w=(nx, 0.0, nz))
        # Cap underside overhang strip facing water-down
        quad_w(sc, (a_out[0], cap_bot, a_out[1]), (b_out[0], cap_bot, b_out[1]),
               (b_cout[0], cap_bot, b_cout[1]), (a_cout[0], cap_bot, a_cout[1]), mat_cap_fascia, out_w=(nx * 0.4, -1.0, nz * 0.4))
        # Optional dressed stone mid-course string band for weathering detail
        if add_courses and (y_top - y_base) > 1.2:
            yc0 = 0.5 * (y_base + y_top) - 0.14
            yc1 = yc0 + 0.24
            quad_w(sc, (a_out[0] + nx * 0.05, yc0, a_out[1] + nz * 0.05),
                   (b_out[0] + nx * 0.05, yc0, b_out[1] + nz * 0.05),
                   (b_out[0] + nx * 0.05, yc1, b_out[1] + nz * 0.05),
                   (a_out[0] + nx * 0.05, yc1, a_out[1] + nz * 0.05), mat_cap_fascia, out_w=(nx, 0.0, nz))
        # Land-side wall (buried skirt)
        quad_w(sc, (a_in[0], y_base, a_in[1]), (b_in[0], y_base, b_in[1]),
               (b_in[0], y_top, b_in[1]), (a_in[0], y_top, a_in[1]), mat_wall, out_w=(-nx, 0.0, -nz))
        # End caps
        if i == 0:
            quad_w(sc, (a_cout[0], cap_bot, a_cout[1]), (a_cin[0], cap_bot, a_cin[1]),
                   (a_cin[0], y_top, a_cin[1]), (a_cout[0], y_top, a_cout[1]), mat_cap_fascia,
                   out_w=(-dx / L, 0.0, -dz / L))
        if i == len(dense) - 2:
            quad_w(sc, (b_cout[0], cap_bot, b_cout[1]), (b_cin[0], cap_bot, b_cin[1]),
                   (b_cin[0], y_top, b_cin[1]), (b_cout[0], y_top, b_cout[1]), mat_cap_fascia,
                   out_w=(dx / L, 0.0, dz / L))
        count += 1
    return count


def add_custom_shopfront_face(sc, fr, y_base, ground_h=3.15, width_ratio=0.84,
                              sign_text="GALERIE", awning_mat="KS010_SignAwningDE",
                              mat_wall="plaster_cream_de", mat_frame="DarkMetalFrameDE",
                              fascia_mat="KS010_SandstoneDarkDE", fascia_trim_mat="KS010_FasciaCreamDE",
                              sign_key=None):
    """Bespoke ground-floor glazed shopfront + awning + mullions + fascia on any BuildingHandle face."""
    L = fr["L"]
    margin = L * (1.0 - width_ratio) * 0.5
    u0, u1 = max(0.6, margin), min(L - 0.6, L - margin)
    if u1 - u0 < 3.2:
        return
    out_n = (fr["nx"], 0.0, fr["nz"])
    # Ground-floor wall apron panel and glazing
    face_box(sc, fr, u0, u1, 0.015, 0.075, y_base + 0.05, y_base + ground_h - 0.68, mat_wall, skip_top=False, skip_bottom=True, skip_back=True)
    # Recessed-look dark reflective glass pane (proud of wall)
    face_quad(sc, fr, u0 + 0.16, u1 - 0.16, y_base + 0.28, y_base + ground_h - 0.78, 0.095, "KS010_WindowGlassDE")
    # Dark metal storefront frame: jambs, top transom, sill base
    face_box(sc, fr, u0, u0 + 0.18, 0.04, 0.14, y_base, y_base + ground_h - 0.62, mat_frame, skip_top=True)
    face_box(sc, fr, u1 - 0.18, u1, 0.04, 0.14, y_base, y_base + ground_h - 0.62, mat_frame, skip_top=True)
    face_box(sc, fr, u0, u1, 0.04, 0.14, y_base, y_base + 0.30, mat_frame, skip_top=False)
    face_box(sc, fr, u0, u1, 0.04, 0.14, y_base + ground_h - 0.84, y_base + ground_h - 0.68, mat_frame, skip_top=False)
    # Vertical mullions every ~1.9m
    n_v = max(2, int(round((u1 - u0) / 1.9)))
    for k in range(1, n_v):
        um = u0 + (u1 - u0) * k / n_v
        face_box(sc, fr, um - 0.045, um + 0.045, 0.04, 0.13, y_base + 0.30, y_base + ground_h - 0.84, mat_frame, skip_top=True, skip_bottom=True, skip_back=True)
    # Door bay dark panel on one bay
    um_d = u0 + (u1 - u0) * (0.5 if n_v == 2 else 1.0 / n_v)
    face_quad(sc, fr, um_d - 0.42, um_d + 0.42, y_base + 0.28, y_base + ground_h - 0.84, 0.115, mat_frame)
    face_quad(sc, fr, um_d - 0.34, um_d + 0.34, y_base + 0.42, y_base + ground_h - 1.0, 0.125, "KS010_WindowGlassDE")
    # Sign fascia band above glazing (per-block accent color) + crisp upper/lower trim moulding & lettering bars
    # Cycle 9: widened/taller fascia band so 768x112 German sign text reads larger at grazing street angles
    y_f0 = y_base + ground_h - 0.70
    y_f1 = y_f0 + 0.62
    face_box(sc, fr, u0 - 0.06, u1 + 0.06, 0.02, 0.19, y_f0, y_f1, fascia_mat, skip_top=False)
    face_box(sc, fr, u0 - 0.08, u1 + 0.08, 0.02, 0.22, y_f1 - 0.08, y_f1, fascia_trim_mat, skip_top=False)
    face_box(sc, fr, u0 - 0.08, u1 + 0.08, 0.02, 0.22, y_f0, y_f0 + 0.07, fascia_trim_mat, skip_top=False)
    # Crisp procedural German shop sign texture on the fascia band (or raised lettering blocks fallback)
    u_mid_f = 0.5 * (u0 + u1)
    if sign_key:
        sw_s = min(u1 - u0 - 0.55, 4.40)
        face_quad_uv(sc, fr, u_mid_f - sw_s * 0.5, u_mid_f + sw_s * 0.5, y_f0 + 0.085, y_f1 - 0.095, 0.205, sign_key, uv_rect=(0.0, 0.0, 1.0, 1.0))
    else:
        span_f = min(u1 - u0 - 1.0, 3.2)
        for k_l in range(4):
            ul = u_mid_f - span_f * 0.5 + span_f * (k_l + 0.5) / 4.0
            face_box(sc, fr, ul - span_f * 0.085, ul + span_f * 0.085, 0.19, 0.235, y_f0 + 0.16, y_f1 - 0.15, fascia_trim_mat, skip_top=False)
    # Sloping fabric awning below fascia
    aw_y0 = y_base + ground_h - 0.86
    aw_drop = 0.36
    aw_out = 1.02
    p0_t = face_pt(fr, u0 + 0.10, aw_y0, 0.14)
    p1_t = face_pt(fr, u1 - 0.10, aw_y0, 0.14)
    p2_b = face_pt(fr, u1 - 0.10, aw_y0 - aw_drop, 0.14 + aw_out)
    p3_b = face_pt(fr, u0 + 0.10, aw_y0 - aw_drop, 0.14 + aw_out)
    quad_w(sc, p0_t, p1_t, p2_b, p3_b, awning_mat, out_w=(fr["nx"] * 0.4, 1.0, fr["nz"] * 0.4))
    quad_w(sc, p0_t, p3_b, p2_b, p1_t, awning_mat, out_w=(-fr["nx"] * 0.4, -1.0, -fr["nz"] * 0.4))
    # Front valance strip of awning
    p2_v = face_pt(fr, u1 - 0.10, aw_y0 - aw_drop - 0.16, 0.14 + aw_out)
    p3_v = face_pt(fr, u0 + 0.10, aw_y0 - aw_drop - 0.16, 0.14 + aw_out)
    quad_w(sc, p3_b, p2_b, p2_v, p3_v, awning_mat, out_w=(fr["nx"], 0.0, fr["nz"]))


# ---------------------------------------------------------------------------
# Cycle 5 Master-Polish Helpers:
#   - Orangery wooden citrus-tree planter tubs (Orangenkuebel) with fruiting citrus trees
#   - Ahoi! Bootsverleih sculpted rowboats/pedal-boats, cafe terrace sets & parasols, lifebuoy post
#   - Per-block colored urban shopfront fascias/awnings & flush-seated parked cars
# ---------------------------------------------------------------------------

def add_orangenkuebel(sc, wx, wz, y_base, scale=1.0, seed=1, with_fruit=True):
    """Historic Baroque octagonal wooden orange-tree planter tub (Orangenkuebel) with iron bands + lush multi-puff citrus crown."""
    rng = random.Random(seed)
    r_bot, r_top = 0.58 * scale, 0.74 * scale
    h_tub = 0.84 * scale
    # 8-sided tapered wooden stave tub
    cyl_3d(sc, (wx, y_base, wz), (wx, y_base + h_tub, wz), r_bot, r_top, "KS010_TubWoodDE", segs=8, cap_top=True, cap_bottom=False, smooth=False)
    # Rolled moulded wooden rim lip
    cyl_3d(sc, (wx, y_base + h_tub - 0.04 * scale, wz), (wx, y_base + h_tub + 0.07 * scale, wz), r_top + 0.055 * scale, r_top + 0.045 * scale, "KS010_TubWoodDE", segs=8, cap_top=True, smooth=False)
    # Dark iron hoops at lower and upper stave courses
    for yb, rr in ((y_base + 0.18 * scale, r_bot + (r_top - r_bot) * 0.22 + 0.025), (y_base + 0.60 * scale, r_bot + (r_top - r_bot) * 0.72 + 0.025)):
        cyl_3d(sc, (wx, yb, wz), (wx, yb + 0.065 * scale, wz), rr + 0.018 * scale, rr + 0.018 * scale, "KS010_TubBandDE", segs=8, cap_top=False, smooth=False)
    # Dark soil disc inside rim
    cyl_3d(sc, (wx, y_base + h_tub + 0.03 * scale, wz), (wx, y_base + h_tub + 0.08 * scale, wz), r_top * 0.84, r_top * 0.80, "KS010_ParterreEarthDE", segs=6, cap_top=True, smooth=False)
    # Side lifting ring lugs on opposite faces
    for sgn in (-1.0, 1.0):
        lx, lz = wx + sgn * (r_top * 0.88), wz
        box_w(sc, lx - 0.07 * scale, lx + 0.07 * scale, lz - 0.09 * scale, lz + 0.09 * scale, y_base + h_tub - 0.20 * scale, y_base + h_tub - 0.10 * scale, "KS010_TubBandDE")
    # Central trunk + multi-tier rounded knobby citrus crown
    y_tr0 = y_base + h_tub + 0.04 * scale
    h_tr = 0.96 * scale
    cyl_3d(sc, (wx, y_tr0, wz), (wx, y_tr0 + h_tr, wz), 0.095 * scale, 0.068 * scale, "KS010_TubWoodDE", segs=6, cap_top=False, smooth=True)
    # Dark bark handle (KS010_TubWoodDE)
    if not with_fruit:
        return
    leaf_mats = ("KS010_CitrusLeafDE", "KS010_CitrusLeafLightDE")
    # 5 organically arranged rounded foliage puffs (central crown + lower mounding side puffs + upper tuft)
    puffs = [
        (0.0, y_tr0 + h_tr + 0.42 * scale, 0.0, 0.86 * scale, 0),
        (-0.42 * scale, y_tr0 + h_tr + 0.10 * scale, -0.22 * scale, 0.64 * scale, 1),
        (0.44 * scale, y_tr0 + h_tr + 0.14 * scale, 0.24 * scale, 0.66 * scale, 0),
        (0.18 * scale, y_tr0 + h_tr + 0.04 * scale, -0.46 * scale, 0.62 * scale, 1),
        (-0.24 * scale, y_tr0 + h_tr + 0.72 * scale, 0.14 * scale, 0.60 * scale, 0),
    ]
    for (ox, oy, oz, rr, mi) in puffs:
        # Slightly jitter angles via seed for organic asymmetry
        jx = (rng.random() - 0.5) * 0.10 * scale
        jz = (rng.random() - 0.5) * 0.10 * scale
        cyl_3d(sc, (wx + ox + jx, oy - rr * 0.62, wz + oz + jz),
               (wx + ox + jx, oy + rr * 0.58, wz + oz + jz),
               rr * 0.88, rr * 0.56, leaf_mats[mi], segs=6, cap_top=True, smooth=True)
    # 6 bright orange fruit accents distributed around crown perimeter & mid skirt
    for fi in range(6):
        ang = fi * (2.0 * math.pi / 6.0) + 0.25
        fy_off = (-0.08 + 0.18 * (fi % 3) * 0.5) * scale
        rad_f = (0.64 + 0.08 * (fi % 2)) * scale
        ox = math.cos(ang) * rad_f
        oz = math.sin(ang) * rad_f
        oy = y_tr0 + h_tr + 0.24 * scale + fy_off
        cyl_3d(sc, (wx + ox, oy - 0.085 * scale, wz + oz), (wx + ox, oy + 0.085 * scale, wz + oz), 0.105 * scale, 0.105 * scale, "KS010_CitrusOrangeDE", segs=5, cap_top=True, smooth=False)


def add_cafe_set(sc, wx, wz, y_base, yaw_deg=0.0, parasol_mat="KS010_CafeCanvasDE", with_parasol=True):
    """Outdoor riverside cafe table + 2 bistro chairs + optional octagonal canvas parasol."""
    # Round pedestal cafe table (h=0.74m, dia=0.74m)
    cyl_3d(sc, (wx, y_base - 0.06, wz), (wx, y_base + 0.03, wz), 0.26, 0.20, "FurnDE_AnthraciteSteel", segs=8, cap_top=True)
    cyl_3d(sc, (wx, y_base + 0.03, wz), (wx, y_base + 0.71, wz), 0.045, 0.045, "FurnDE_AnthraciteSteel", segs=6, cap_top=False)
    cyl_3d(sc, (wx, y_base + 0.70, wz), (wx, y_base + 0.75, wz), 0.38, 0.38, "KS010_LightStoneDE", segs=10, cap_top=True)
    # 2 bistro chairs opposite each other
    ya = math.radians(yaw_deg)
    ux, uz = math.cos(ya), math.sin(ya)
    tx, tz = -uz, ux
    for side in (-1.0, 1.0):
        cx_c = wx + ux * side * 0.72
        cz_c = wz + uz * side * 0.72
        # Seat pad + 4 slim legs + backrest
        box_w(sc, cx_c - 0.21, cx_c + 0.21, cz_c - 0.21, cz_c + 0.21, y_base + 0.42, y_base + 0.47, "FurnDE_Timber")
        for lx_o in (-0.16, 0.16):
            for lz_o in (-0.16, 0.16):
                box_w(sc, cx_c + lx_o - 0.025, cx_c + lx_o + 0.025, cz_c + lz_o - 0.025, cz_c + lz_o + 0.025, y_base - 0.05, y_base + 0.43, "FurnDE_AnthraciteSteel")
        # Backrest on outer side
        bx = cx_c + ux * side * 0.20
        bz = cz_c + uz * side * 0.20
        box_w(sc, bx - 0.22, bx + 0.22, bz - 0.035, bz + 0.035, y_base + 0.47, y_base + 0.88, "FurnDE_Timber")
    if with_parasol:
        # Central parasol pole rising through table + octagonal sloping canvas canopy with valance
        h_pole = 2.42
        cyl_3d(sc, (wx, y_base + 0.02, wz), (wx, y_base + h_pole, wz), 0.032, 0.028, "FurnDE_Timber", segs=6, cap_top=True)
        y_eave = y_base + h_pole - 0.10
        y_apex = y_base + h_pole + 0.34
        segs = 8
        r_eave = 1.42
        for k in range(segs):
            a0 = 2.0 * math.pi * k / segs
            a1 = 2.0 * math.pi * (k + 1) / segs
            am = 0.5 * (a0 + a1)
            ox, oz = math.cos(am), math.sin(am)
            p0 = (wx + math.cos(a0) * r_eave, y_eave, wz + math.sin(a0) * r_eave)
            p1 = (wx + math.cos(a1) * r_eave, y_eave, wz + math.sin(a1) * r_eave)
            p_apex = (wx, y_apex, wz)
            # Canopy top panel
            tri_w(sc, p_apex, p0, p1, parasol_mat, out_w=(ox * 0.55, 1.0, oz * 0.55))
            # Underside of canopy
            tri_w(sc, p_apex, p1, p0, parasol_mat, out_w=(-ox * 0.55, -1.0, -oz * 0.55))
            # Valance skirt (0.16m drop)
            quad_w(sc, (p0[0], y_eave, p0[2]), (p1[0], y_eave, p1[2]), (p1[0], y_eave - 0.16, p1[2]), (p0[0], y_eave - 0.16, p0[2]), parasol_mat, out_w=(ox, 0.0, oz))
        cyl_3d(sc, (wx, y_apex - 0.04, wz), (wx, y_apex + 0.16, wz), 0.055, 0.02, "FurnDE_Timber", segs=5, cap_top=True)
    # Saucer + espresso cup accent
    cyl_3d(sc, (wx + 0.08, y_base + 0.75, wz - 0.05), (wx + 0.08, y_base + 0.79, wz - 0.05), 0.075, 0.065, "WhiteFrameDE", segs=6, cap_top=True)


def add_lifebuoy_post(sc, wx, wz, yaw_deg=0.0, base_y=None):
    """Grounded riverside rescue post with bright red-white lifebuoy ring + plaque."""
    gy = sc.ground_y(wx, wz) if base_y is None else float(base_y)
    y_bot_embed = min(gy - 0.45, 136.10)
    # Timber steel-edged post buried 0.45m
    box_w(sc, wx - 0.08, wx + 0.08, wz - 0.08, wz + 0.08, y_bot_embed, gy + 1.72, "KS010_TimberDE")
    box_w(sc, wx - 0.11, wx + 0.11, wz - 0.11, wz + 0.11, gy + 1.64, gy + 1.74, "KS010_SandstoneDE")
    # Lifebuoy ring mounted proud of post facing waterfront (yaw dir)
    ya = math.radians(yaw_deg)
    nx, nz = math.cos(ya), math.sin(ya)
    cx = wx + nx * 0.12
    cz = wz + nz * 0.12
    yc = gy + 1.18
    segs = 10
    r_maj, r_min = 0.34, 0.085
    for k in range(segs):
        a0 = 2.0 * math.pi * k / segs
        a1 = 2.0 * math.pi * (k + 1) / segs
        am = 0.5 * (a0 + a1)
        # local frame perpendicular to facing normal
        tx, tz = -nz, nx
        p0 = (cx + tx * math.cos(a0) * r_maj, yc + math.sin(a0) * r_maj, cz + tz * math.cos(a0) * r_maj)
        p1 = (cx + tx * math.cos(a1) * r_maj, yc + math.sin(a1) * r_maj, cz + tz * math.cos(a1) * r_maj)
        mat_seg = "KS010_LifebuoyRedDE" if (k % 2 == 0) else "KS010_LightStoneDE"
        cyl_3d(sc, p0, p1, r_min, r_min, mat_seg, segs=5, cap_top=True, smooth=True)
    # Yellow rescue info plaque below buoy
    box_w(sc, wx - 0.14, wx + 0.14, wz - 0.02, wz + 0.02, gy + 0.62, gy + 0.86, "KS010_AhoiYellowDE")


def _o_box(sc, wx, wz, ca, sa, lx0, lx1, ly0, ly1, y0, y1, mat):
    """Oriented box in world XZ rotated by (ca, sa) around (wx, wz)."""
    if lx1 < lx0:
        lx0, lx1 = lx1, lx0
    if ly1 < ly0:
        ly0, ly1 = ly1, ly0
    c00 = (wx + lx0 * ca - ly0 * sa, wz + lx0 * sa + ly0 * ca)
    c10 = (wx + lx1 * ca - ly0 * sa, wz + lx1 * sa + ly0 * ca)
    c11 = (wx + lx1 * ca - ly1 * sa, wz + lx1 * sa + ly1 * ca)
    c01 = (wx + lx0 * ca - ly1 * sa, wz + lx0 * sa + ly1 * ca)
    cx = 0.25 * (c00[0] + c10[0] + c11[0] + c01[0])
    cz = 0.25 * (c00[1] + c10[1] + c11[1] + c01[1])
    for a, b in ((c00, c10), (c10, c11), (c11, c01), (c01, c00)):
        mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        ex, ez = b[0] - a[0], b[1] - a[1]
        nx, nz = ez, -ex
        if nx * (mx - cx) + nz * (mz - cz) < 0.0:
            nx, nz = -nx, -nz
        quad_w(sc, (a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1]), mat, out_w=(nx, 0.0, nz))
    quad_w(sc, (c00[0], y1, c00[1]), (c10[0], y1, c10[1]), (c11[0], y1, c11[1]), (c01[0], y1, c01[1]), mat, out_w=(0.0, 1.0, 0.0))
    quad_w(sc, (c00[0], y0, c00[1]), (c01[0], y0, c01[1]), (c11[0], y0, c11[1]), (c10[0], y0, c10[1]), mat, out_w=(0.0, -1.0, 0.0))


def add_rowboat(sc, wx, wz, yaw_deg, water_y=136.30, style="rowboat", hull_mat="KS010_TimberDE", accent_mat="KS010_AhoiBlueDE"):
    """Sculpted grounded moored wooden rowboat or pedal-boat resting at water level (zero levitation)."""
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    def lp(lx, ly):
        return (wx + lx * ca - ly * sa, wz + lx * sa + ly * ca)

    if style == "pedalboat":
        # Twin-pontoon catamaran pedal-boat with blue/white striped canopy roof and pedal wells
        Lb = 3.85
        beam = 1.72
        hw_p = 0.34
        y_bot = water_y - 0.02
        y_deck = water_y + 0.42
        for side in (-1.0, 1.0):
            secs = ((-1.92, 0.72), (-1.45, 1.0), (0.95, 1.0), (1.58, 0.78), (1.92, 0.30))
            for k in range(len(secs) - 1):
                x0, w0 = secs[k]
                x1, w1 = secs[k + 1]
                for part, (m, wscale, y0, y1) in enumerate(((hull_mat, 1.0, y_bot, y_deck), (accent_mat, 1.02, water_y + 0.16, water_y + 0.28))):
                    hw0, hw1 = hw_p * w0 * wscale, hw_p * w1 * wscale
                    cy0 = side * (beam * 0.5 - hw_p)
                    # Side outer & inner walls + top/bottom
                    a0o = lp(x0, cy0 + side * hw0); b0o = lp(x1, cy0 + side * hw1)
                    a0i = lp(x0, cy0 - side * hw0); b0i = lp(x1, cy0 - side * hw1)
                    quad_w(sc, (a0o[0], y0, a0o[1]), (b0o[0], y0, b0o[1]), (b0o[0], y1, b0o[1]), (a0o[0], y1, a0o[1]), m, out_w=(side * sa, 0.0, -side * ca))
                    quad_w(sc, (a0i[0], y0, a0i[1]), (b0i[0], y0, b0i[1]), (b0i[0], y1, b0i[1]), (a0i[0], y1, a0i[1]), m, out_w=(-side * sa, 0.0, side * ca))
                    quad_w(sc, (a0o[0], y1, a0o[1]), (b0o[0], y1, b0o[1]), (b0i[0], y1, b0i[1]), (a0i[0], y1, a0i[1]), m, out_w=(0.0, 1.0, 0.0))
                    if part == 0:
                        quad_w(sc, (a0o[0], y0, a0o[1]), (b0o[0], y0, b0o[1]), (b0i[0], y0, b0i[1]), (a0i[0], y0, a0i[1]), m, out_w=(0.0, -1.0, 0.0))
        # Main timber cross-deck platform between pontoons
        _o_box(sc, wx, wz, ca, sa, -1.65, 1.25, -beam * 0.5 - 0.32, beam * 0.5 + 0.32, y_deck - 0.10, y_deck + 0.04, hull_mat)
        # Twin pedal wells + stern bench
        _o_box(sc, wx, wz, ca, sa, -1.30, 0.90, -0.42, 0.42, y_deck + 0.04, y_deck + 0.48, accent_mat)
        _o_box(sc, wx, wz, ca, sa, -1.72, -1.42, -0.68, 0.68, y_deck + 0.04, y_deck + 0.46, hull_mat)
        # 4 canopy support posts + striped blue/white canopy roof
        for px in (-1.28, 0.96):
            for py in (-0.68, 0.68):
                p = lp(px, py)
                box_w(sc, p[0] - 0.045, p[0] + 0.045, p[1] - 0.045, p[1] + 0.045, y_deck, water_y + 1.98, "FurnDE_AnthraciteSteel")
        # Cambered canopy roof (5 diagonal white/blue strips)
        n_st = 5
        for k in range(n_st):
            lx0 = -1.45 + k * (2.62 / n_st)
            lx1 = lx0 + (2.62 / n_st)
            m_st = accent_mat if (k % 2 == 0) else "KS010_LightStoneDE"
            p0 = lp(lx0, -0.86); p1 = lp(lx1, -0.86)
            p2 = lp(lx1, 0.86); p3 = lp(lx0, 0.86)
            pc0 = lp(0.5 * (lx0 + lx1), 0.0)
            tri_w(sc, (pc0[0], water_y + 2.12, pc0[1]), (p0[0], water_y + 1.95, p0[1]), (p1[0], water_y + 1.95, p1[1]), m_st, out_w=(0.0, 1.0, 0.0))
            tri_w(sc, (pc0[0], water_y + 2.12, pc0[1]), (p3[0], water_y + 1.95, p3[1]), (p2[0], water_y + 1.95, p2[1]), m_st, out_w=(0.0, 1.0, 0.0))
            tri_w(sc, (pc0[0], water_y + 2.09, pc0[1]), (p1[0], water_y + 1.92, p1[1]), (p0[0], water_y + 1.92, p0[1]), m_st, out_w=(0.0, -1.0, 0.0))
            tri_w(sc, (pc0[0], water_y + 2.09, pc0[1]), (p2[0], water_y + 1.92, p2[1]), (p3[0], water_y + 1.92, p3[1]), m_st, out_w=(0.0, -1.0, 0.0))
        return

    # --- Classic wooden rowboat / canoe (5-station tapered clinker hull) ---
    L_row = 4.30
    y_bot = water_y - 0.02
    y_gun = water_y + 0.44
    # stations: (lx, half_beam_bottom, half_beam_top)
    stations = [
        (-L_row * 0.5, 0.26, 0.50),
        (-L_row * 0.32, 0.44, 0.70),
        (-L_row * 0.05, 0.52, 0.78),
        (L_row * 0.24, 0.40, 0.64),
        (L_row * 0.44, 0.14, 0.24),
        (L_row * 0.52, 0.02, 0.03),
    ]
    for k in range(len(stations) - 1):
        x0, wb0, wt0 = stations[k]
        x1, wb1, wt1 = stations[k + 1]
        for side in (-1.0, 1.0):
            # outer hull wall (slightly flared)
            p0b = lp(x0, side * wb0); p1b = lp(x1, side * wb1)
            p0t = lp(x0, side * wt0); p1t = lp(x1, side * wt1)
            quad_w(sc, (p0b[0], y_bot, p0b[1]), (p1b[0], y_bot, p1b[1]), (p1t[0], y_gun, p1t[1]), (p0t[0], y_gun, p0t[1]), hull_mat, out_w=(side * sa, 0.0, -side * ca))
            # inner hull wall
            quad_w(sc, (p0b[0], y_bot + 0.04, p0b[1]), (p1b[0], y_bot + 0.04, p1b[1]), (p1t[0], y_gun - 0.04, p1t[1]), (p0t[0], y_gun - 0.04, p0t[1]), hull_mat, out_w=(-side * sa, 0.0, side * ca))
            # gunwale cap plank accent
            quad_w(sc, (p0t[0], y_gun, p0t[1]), (p1t[0], y_gun, p1t[1]), (p1t[0], y_gun + 0.06, p1t[1]), (p0t[0], y_gun + 0.06, p0t[1]), accent_mat, out_w=(0.0, 1.0, 0.0))
        # flat floor planks
        p0b0, p0b1 = lp(x0, -wb0), lp(x0, wb0)
        p1b0, p1b1 = lp(x1, -wb1), lp(x1, wb1)
        quad_w(sc, (p0b0[0], y_bot + 0.02, p0b0[1]), (p1b0[0], y_bot + 0.02, p1b0[1]), (p1b1[0], y_bot + 0.02, p1b1[1]), (p0b1[0], y_bot + 0.02, p0b1[1]), "KS010_SandstoneWarmDE", out_w=(0.0, 1.0, 0.0))
    # Transom stern + sharp prow stem post + metal prow cap
    s0 = stations[0]
    pa, pb = lp(s0[0], -s0[2]), lp(s0[0], s0[2])
    quad_w(sc, (pa[0], y_bot, pa[1]), (pb[0], y_bot, pb[1]), (pb[0], y_gun, pb[1]), (pa[0], y_gun, pa[1]), hull_mat, out_w=(-ca, 0.0, -sa))
    prow = lp(L_row * 0.50, 0.0)
    box_w(sc, prow[0] - 0.07, prow[0] + 0.07, prow[1] - 0.07, prow[1] + 0.07, y_bot - 0.02, y_gun + 0.14, accent_mat)
    # 2 interior wooden thwarts + oars resting across gunwales
    for tx in (-0.78, 0.42):
        _o_box(sc, wx, wz, ca, sa, tx - 0.16, tx + 0.16, -0.68, 0.68, y_gun - 0.10, y_gun - 0.02, "KS010_SandstoneWarmDE")
    for oy in (-0.20, 0.24):
        pa_o = lp(-1.25, oy - 0.16); pb_o = lp(1.35, oy + 0.18)
        cyl_3d(sc, (pa_o[0], y_gun + 0.09, pa_o[1]), (pb_o[0], y_gun + 0.09, pb_o[1]), 0.032, 0.028, "KS010_SandstoneDE", segs=5, cap_top=True)
        # oar blade
        bl0 = lp(1.35, oy + 0.18); bl1 = lp(1.78, oy + 0.25)
        cyl_3d(sc, (bl0[0], y_gun + 0.09, bl0[1]), (bl1[0], y_gun + 0.09, bl1[1]), 0.028, 0.08, accent_mat, segs=4, cap_top=True)
    # Colored bow stripe band so each moored boat reads clearly from bank
    for side in (-1.0, 1.0):
        p0s = lp(-L_row * 0.26, side * 0.72); p1s = lp(L_row * 0.18, side * 0.60)
        quad_w(sc, (p0s[0], y_gun - 0.15, p0s[1]), (p1s[0], y_gun - 0.15, p1s[1]), (p1s[0], y_gun - 0.05, p1s[1]), (p0s[0], y_gun - 0.05, p0s[1]), accent_mat, out_w=(side * sa, 0.0, -side * ca))


# ---------------------------------------------------------------------------
# Block A: Orangerie Palace + Marmorbad + SW Kuechengraben
# ---------------------------------------------------------------------------

def build_block_a(gt):
    name = "ks010_orangerie_palace"
    sc = MapScene(name=name, tiles=gt["sector"]["tiles"], anchor_xz=(6900.0, -6460.0), radius=260.0)
    register_ks010_mats(sc)
    print(f"[{name}] anchor_y={sc.anchor_y}")

    # --- 1. Orangerie Kassel (5 sections matching OSM/LoD2 footprint 00xbBr) ---
    # Ground elevation around Orangerie is ~139.2m.
    # NOTE Cycle 4: generic window grids removed completely; EVERY facade (SE front, NW rear corridor,
    # W/E gable ends, risalit returns) gets bespoke Baroque round-arched sandstone ornamentation below.
    # West corner pavilion
    bh_wp = sc.add_building(st_rect(-77.2, -63.8, -20.0, 0.4), floors=3, floor_h=4.05,
                            roof="hip", roof_mat="roof_slate_de", wall_mat="KS010_OchreWallDE",
                            plinth_h=1.15, mask=False, collider=True, name="orangerie_w_pav")
    bh_wp.flush_faces()

    # SW gallery wing (50m long)
    bh_sw = sc.add_building(st_rect(-63.8, -13.7, -17.8, -3.0), floors=2, floor_h=5.55,
                            roof="hip", roof_mat="roof_slate_de", wall_mat="KS010_OchreWallDE",
                            plinth_h=1.05, mask=False, collider=True, name="orangerie_sw_wing")
    bh_sw.flush_faces()

    # Central pavilion / risalit (projects forward to t=-0.4)
    bh_cp = sc.add_building(st_rect(-11.2, 0.4, -22.0, -0.4), floors=3, floor_h=4.2,
                            roof="hip", roof_mat="roof_slate_de", wall_mat="KS010_OchreWallDE",
                            plinth_h=1.25, mask=False, collider=True, name="orangerie_center_pav")
    bh_cp.flush_faces()

    # NE gallery wing (50m long)
    bh_ne = sc.add_building(st_rect(0.4, 50.1, -17.9, -3.5), floors=2, floor_h=5.55,
                            roof="hip", roof_mat="roof_slate_de", wall_mat="KS010_OchreWallDE",
                            plinth_h=1.05, mask=False, collider=True, name="orangerie_ne_wing")
    bh_ne.flush_faces()

    # East corner pavilion
    bh_ep = sc.add_building(st_rect(50.1, 62.7, -22.3, -0.4), floors=3, floor_h=4.05,
                            roof="hip", roof_mat="roof_slate_de", wall_mat="KS010_OchreWallDE",
                            plinth_h=1.15, mask=False, collider=True, name="orangerie_e_pav")
    bh_ep.flush_faces()

    # Cycle 7 Fix #1b: Exterior connector gallery closing the exact LoD2 00xbBr transition block
    # between SW wing (s=-13.7) and Mittelpavillon west return (s=-11.2) — eliminates the green grass sliver gap!
    link_poly = [st_w(-13.7, -3.0), st_w(-11.2, -0.4), st_w(-11.2, -22.0), st_w(-13.7, -17.8)]
    bh_lk = sc.add_building(link_poly, floors=2, floor_h=5.55,
                            roof="hip", roof_mat="roof_slate_de", wall_mat="KS010_OchreWallDE",
                            plinth_h=1.05, mask=False, collider=True, name="orangerie_link")
    bh_lk.flush_faces()
    # Decorate both visible diagonal faces of the connector gallery to match the Baroque wing language
    for (lk_fi, n_bay, w_win) in ((0, 1, (1.20, 0.44)), (2, 1, (1.40, 0.48))):
        fr_lk = bh_lk.faces[str(lk_fi)]
        Llk = float(fr_lk["L"])
        yb_lk, ye_lk = float(bh_lk.plinth_top_y), float(bh_lk.eave_y)
        face_quad(sc, fr_lk, 0.0, Llk, 139.25, ye_lk + 0.06, 0.030, "KS010_OchreWallDE")
        # sandstone plinth, horizontal stringcourses & roof cornice
        for (y0s, y1s, ds, mts) in (
            (139.25, 140.55, 0.22, "KS010_SandstoneDarkDE"),
            (140.12, 140.42, 0.32, "KS010_SandstoneWarmDE"),
            (145.02, 145.30, 0.30, "KS010_SandstoneDE"),
            (150.28, 150.56, 0.34, "KS010_SandstoneDE"),
            (ye_lk - 0.16, ye_lk + 0.34, 0.46, "KS010_SandstoneDE"),
        ):
            face_box(sc, fr_lk, 0.0, Llk, -0.05, ds, y0s, y1s, mts, skip_top=False)
        # corner pilasters framing the single transition bay
        for up in (0.36, Llk - 0.36):
            face_box(sc, fr_lk, up - 0.27, up + 0.27, -0.03, 0.22, 140.42, ye_lk - 0.18, "KS010_SandstoneDE", skip_top=False)
            face_box(sc, fr_lk, up - 0.33, up + 0.33, -0.04, 0.28, ye_lk - 0.58, ye_lk - 0.16, "KS010_LightStoneDE", skip_top=False)
        # bespoke round-arched windows on both storeys (matching SW/CP language)
        u_w = Llk * 0.5
        face_arched_window(sc, fr_lk, u_w, 141.0, 144.72, w=w_win[0], arch_h=w_win[1], surround=0.17, has_pediment=True)
        face_arched_window(sc, fr_lk, u_w, 145.95, 150.04, w=w_win[0], arch_h=w_win[1], surround=0.17, has_pediment=True)
        # carved apron relief panel under lower window
        face_box(sc, fr_lk, u_w - 0.55, u_w + 0.55, 0.02, 0.12, 140.88, 141.32, "KS010_SandstoneWarmDE", skip_top=False)
        # roof dormer over the connector
        p_dk = face_pt(fr_lk, u_w, ye_lk + 0.72, 0.25)
        box_w(sc, p_dk[0] - 0.78, p_dk[0] + 0.78, p_dk[2] - 0.72, p_dk[2] + 0.72, ye_lk + 0.62, ye_lk + 2.30, "KS010_SlateDarkDE")
        face_quad(sc, fr_lk, u_w - 0.48, u_w + 0.48, ye_lk + 0.80, ye_lk + 2.08, 0.80, "THA7WindowAtlasDE")
        face_box(sc, fr_lk, u_w - 0.60, u_w - 0.42, 0.60, 0.86, ye_lk + 0.72, ye_lk + 2.18, "KS010_SandstoneDE", skip_top=False)
        face_box(sc, fr_lk, u_w + 0.42, u_w + 0.60, 0.60, 0.86, ye_lk + 0.72, ye_lk + 2.18, "KS010_SandstoneDE", skip_top=False)
        face_box(sc, fr_lk, u_w - 0.68, u_w + 0.68, 0.54, 0.92, ye_lk + 2.14, ye_lk + 2.34, "KS010_LightStoneDE", skip_top=False)

    # --- Bespoke Baroque facade articulation on Orangerie (ALL 4 elevations: SE front + NW rear + E/W gables + risalit returns) ---
    pil_s_sw = [-61.5, -57.3, -53.1, -48.9, -44.7, -40.5, -36.3, -32.1, -27.9, -23.7, -19.5, -15.5]
    pil_s_ne = [2.2, 6.4, 10.6, 14.8, 19.0, 23.2, 27.4, 31.6, 35.8, 40.0, 44.2, 48.4]
    # Clean ochre wall overlays so front/rear articulation is seamless
    st_wall_panel(sc, -63.8, -13.7, -3.0, 139.25, 152.15, "KS010_OchreWallDE", sign=1.0)
    st_wall_panel(sc, 0.4, 50.1, -3.5, 139.25, 152.15, "KS010_OchreWallDE", sign=1.0)
    st_wall_panel(sc, -77.2, -63.8, 0.4, 139.25, 152.45, "KS010_OchreWallDE", sign=1.0)
    st_wall_panel(sc, 50.1, 62.7, -0.4, 139.25, 152.45, "KS010_OchreWallDE", sign=1.0)
    st_wall_panel(sc, -11.2, 0.4, -0.4, 139.25, 152.9, "KS010_OchreWallDE", sign=1.0)

    # ---- FRONT (SE, +v) pilasters, capitals & stringcourses ----
    add_pilaster_row(sc, pil_s_sw, -3.0, 140.35, 152.1, w=0.62, depth=0.26, sign=1.0)
    add_pilaster_row(sc, pil_s_ne, -3.5, 140.35, 152.1, w=0.62, depth=0.26, sign=1.0)
    for s_pil in pil_s_sw:
        st_box(sc, s_pil - 0.44, s_pil + 0.44, -3.04, -2.68, 151.65, 152.12, "KS010_LightStoneDE", skip_top=False)
        st_box(sc, s_pil - 0.40, s_pil + 0.40, -3.04, -2.70, 145.10, 145.45, "KS010_LightStoneDE", skip_top=False)
        st_box(sc, s_pil - 0.44, s_pil + 0.44, -3.04, -2.68, 140.35, 140.80, "KS010_SandstoneDarkDE", skip_top=False)
    for s_pil in pil_s_ne:
        st_box(sc, s_pil - 0.44, s_pil + 0.44, -3.54, -3.18, 151.65, 152.12, "KS010_LightStoneDE", skip_top=False)
        st_box(sc, s_pil - 0.40, s_pil + 0.40, -3.54, -3.20, 145.10, 145.45, "KS010_LightStoneDE", skip_top=False)
        st_box(sc, s_pil - 0.44, s_pil + 0.44, -3.54, -3.18, 140.35, 140.80, "KS010_SandstoneDarkDE", skip_top=False)
    # Front horizontal stringcourses on wings
    for (sa, sb, tf) in ((-63.8, -13.7, -3.0), (0.4, 50.1, -3.5)):
        st_box(sc, sa, sb, tf - 0.05, tf + 0.34, 140.12, 140.42, "KS010_SandstoneWarmDE", skip_top=False)
        st_box(sc, sa, sb, tf - 0.05, tf + 0.30, 145.02, 145.30, "KS010_SandstoneDE", skip_top=False)
        st_box(sc, sa, sb, tf - 0.05, tf + 0.34, 150.28, 150.56, "KS010_SandstoneDE", skip_top=False)
        st_box(sc, sa, sb, tf - 0.08, tf + 0.52, 152.02, 152.46, "KS010_SandstoneDE", skip_top=False)

    # ---- REAR (NW, -v) corridor facade matched to front: pilasters, capitals & stringcourses ----
    t_sw_rear, t_ne_rear = -17.8, -17.9
    add_pilaster_row(sc, pil_s_sw, t_sw_rear, 140.35, 151.95, w=0.60, depth=0.24, sign=-1.0)
    add_pilaster_row(sc, pil_s_ne, t_ne_rear, 140.35, 151.95, w=0.60, depth=0.24, sign=-1.0)
    for s_pil in pil_s_sw:
        st_box(sc, s_pil - 0.42, s_pil + 0.42, t_sw_rear - 0.26, t_sw_rear + 0.04, 151.52, 151.98, "KS010_LightStoneDE", skip_top=False)
        st_box(sc, s_pil - 0.38, s_pil + 0.38, t_sw_rear - 0.24, t_sw_rear + 0.04, 145.10, 145.44, "KS010_LightStoneDE", skip_top=False)
        st_box(sc, s_pil - 0.42, s_pil + 0.42, t_sw_rear - 0.26, t_sw_rear + 0.04, 140.35, 140.78, "KS010_SandstoneDarkDE", skip_top=False)
    for s_pil in pil_s_ne:
        st_box(sc, s_pil - 0.42, s_pil + 0.42, t_ne_rear - 0.26, t_ne_rear + 0.04, 151.52, 151.98, "KS010_LightStoneDE", skip_top=False)
        st_box(sc, s_pil - 0.38, s_pil + 0.38, t_ne_rear - 0.24, t_ne_rear + 0.04, 145.10, 145.44, "KS010_LightStoneDE", skip_top=False)
        st_box(sc, s_pil - 0.42, s_pil + 0.42, t_ne_rear - 0.26, t_ne_rear + 0.04, 140.35, 140.78, "KS010_SandstoneDarkDE", skip_top=False)
    for (sa, sb, tf) in ((-63.8, -13.7, t_sw_rear), (0.4, 50.1, t_ne_rear)):
        st_box(sc, sa, sb, tf - 0.32, tf + 0.05, 140.12, 140.42, "KS010_SandstoneWarmDE", skip_top=False)
        st_box(sc, sa, sb, tf - 0.28, tf + 0.05, 145.02, 145.30, "KS010_SandstoneDE", skip_top=False)
        st_box(sc, sa, sb, tf - 0.30, tf + 0.05, 150.28, 150.56, "KS010_SandstoneDE", skip_top=False)
        st_box(sc, sa, sb, tf - 0.48, tf + 0.08, 152.02, 152.46, "KS010_SandstoneDE", skip_top=False)

    # ---- Bespoke round-arched Baroque windows: SE front ----
    for i_bay in range(11):
        s_sw = 0.5 * (pil_s_sw[i_bay] + pil_s_sw[i_bay + 1])
        s_ne = 0.5 * (pil_s_ne[i_bay] + pil_s_ne[i_bay + 1])
        st_face_window(sc, s_sw, -3.0, 141.0, 144.75, w=1.90, arch_h=0.70, sign=1.0, has_pediment=True)
        st_face_window(sc, s_ne, -3.5, 141.0, 144.75, w=1.90, arch_h=0.70, sign=1.0, has_pediment=True)
        st_face_window(sc, s_sw, -3.0, 145.95, 150.05, w=1.90, arch_h=0.68, sign=1.0, has_pediment=True)
        st_face_window(sc, s_ne, -3.5, 145.95, 150.05, w=1.90, arch_h=0.68, sign=1.0, has_pediment=True)
    # ---- REAR (NW) corridor arched windows: full 2-storey rhythm matching SE front ----
    for i_bay in range(11):
        s_sw = 0.5 * (pil_s_sw[i_bay] + pil_s_sw[i_bay + 1])
        s_ne = 0.5 * (pil_s_ne[i_bay] + pil_s_ne[i_bay + 1])
        st_face_window_lean(sc, s_sw, t_sw_rear, 141.0, 144.70, w=1.82, arch_h=0.66, sign=-1.0, has_pediment=True)
        st_face_window_lean(sc, s_ne, t_ne_rear, 141.0, 144.70, w=1.82, arch_h=0.66, sign=-1.0, has_pediment=True)
        st_face_window_lean(sc, s_sw, t_sw_rear, 145.90, 149.95, w=1.82, arch_h=0.64, sign=-1.0, has_pediment=True)
        st_face_window_lean(sc, s_ne, t_ne_rear, 145.90, 149.95, w=1.82, arch_h=0.64, sign=-1.0, has_pediment=True)

    # Corner pavilions (3 storeys x 3 bays each): front + rear + side returns
    cp_storeys = ((140.75, 144.3, 0.58, 1.72), (145.35, 148.8, 0.55, 1.68), (149.75, 152.05, 0.45, 1.48))
    for s_cp in (-74.9, -70.5, -66.1):
        for (y0w, y1w, ah, ww) in cp_storeys:
            st_face_window(sc, s_cp, 0.4, y0w, y1w, w=ww, arch_h=ah, sign=1.0, has_pediment=(y0w < 149.0))
            st_face_window_lean(sc, s_cp, -20.0, y0w, y1w, w=ww, arch_h=ah, sign=-1.0, has_pediment=(y0w < 149.0))
    for s_cp in (52.5, 56.4, 60.3):
        for (y0w, y1w, ah, ww) in cp_storeys:
            st_face_window(sc, s_cp, -0.4, y0w, y1w, w=ww, arch_h=ah, sign=1.0, has_pediment=(y0w < 149.0))
            st_face_window_lean(sc, s_cp, -22.3, y0w, y1w, w=ww, arch_h=ah, sign=-1.0, has_pediment=(y0w < 149.0))

    # Central pavilion flanking & upper French windows: front (SE) + rear (NW)
    for s_cw in (-10.25, -0.55):
        st_face_window(sc, s_cw, -0.4, 141.0, 144.7, w=1.62, arch_h=0.62, sign=1.0, has_pediment=True)
        st_face_window(sc, s_cw, -0.4, 145.9, 150.1, w=1.68, arch_h=0.65, sign=1.0, has_pediment=True)
        st_face_window(sc, s_cw, -0.4, 150.75, 152.4, w=1.15, arch_h=0.35, sign=1.0, has_pediment=False)
        st_face_window_lean(sc, s_cw, -22.0, 141.0, 144.7, w=1.62, arch_h=0.62, sign=-1.0, has_pediment=True)
        st_face_window_lean(sc, s_cw, -22.0, 145.9, 150.1, w=1.68, arch_h=0.65, sign=-1.0, has_pediment=True)
        st_face_window_lean(sc, s_cw, -22.0, 150.75, 152.4, w=1.15, arch_h=0.35, sign=-1.0, has_pediment=False)

    # -- Rear corridor portal on central pavilion (NW entrance facing Karlsaue north / river) --
    for s_val in (-10.4, -8.3, -2.5, -0.5):
        st_box(sc, s_val - 0.44, s_val + 0.44, -22.55, -22.02, 140.1, 152.9, "KS010_SandstoneDE", skip_top=False)
        st_box(sc, s_val - 0.52, s_val + 0.52, -22.62, -21.99, 152.35, 152.85, "KS010_LightStoneDE", skip_top=False)
        st_box(sc, s_val - 0.52, s_val + 0.52, -22.62, -21.99, 140.1, 140.65, "KS010_SandstoneDarkDE", skip_top=False)
    st_box(sc, -8.0, -2.8, -22.45, -22.0, 139.45, 144.85, "KS010_SandstoneDE", skip_top=False)
    pr0 = st_w(-6.95, -22.42)
    pr1 = st_w(-3.85, -22.42)
    quad_w(sc, (pr0[0], 139.6, pr0[1]), (pr1[0], 139.6, pr1[1]), (pr1[0], 143.9, pr1[1]), (pr0[0], 143.9, pr0[1]),
           "KS010_WindowGlassDE", out_w=(-OR_V[0], 0.0, -OR_V[1]))
    prm = st_w(-5.4, -22.48)
    quad_w(sc, (prm[0] - 0.07, 139.6, prm[1]), (prm[0] + 0.07, 139.6, prm[1]),
           (prm[0] + 0.07, 143.9, prm[1]), (prm[0] - 0.07, 143.9, prm[1]), "KS010_WindowFrameDE", out_w=(-OR_V[0], 0.0, -OR_V[1]))
    # Rear portal arched fanlight + keystone
    pKLr, pKRr = st_w(-7.15, -22.50), st_w(-3.65, -22.50)
    arch_r = [(pKLr[0], 143.6, pKLr[1])]
    for k in range(7):
        ang = math.pi * (1.0 - k / 6.0)
        rx_a, rz_a = st_w(-5.4 + math.cos(ang) * 1.75, -22.50)
        arch_r.append((rx_a, 143.6 + math.sin(ang) * 0.95, rz_a))
    for k in range(len(arch_r) - 1):
        quad_w(sc, arch_r[k], arch_r[k + 1], (arch_r[k + 1][0], 144.85, arch_r[k + 1][2]),
               (arch_r[k][0], 144.85, arch_r[k][2]), "KS010_SandstoneDE", out_w=(-OR_V[0], 0.0, -OR_V[1]))
    st_box(sc, -5.72, -5.08, -22.66, -22.26, 144.15, 145.05, "KS010_LightStoneDE", skip_top=False)
    # Cycle 5: Enriched NW rear portal sculptural relief (entablature, frieze panels, corbels, crest, lanterns & flanking urns)
    st_box(sc, -8.55, -2.25, -22.88, -22.05, 145.02, 146.16, "KS010_SandstoneDE", skip_top=False)
    st_box(sc, -8.78, -2.02, -23.08, -22.05, 146.10, 146.46, "KS010_LightStoneDE", skip_top=False)
    # 3 carved frieze relief panels inset along the huge rear entablature
    for s_fp in (-5.4, -6.95, -3.85):
        pfp = st_w(s_fp, -22.90)
        box_w(sc, pfp[0] - 0.58, pfp[0] + 0.58, pfp[1] - 0.08, pfp[1] + 0.02, 145.22, 145.96, "KS010_SandstoneWarmDE")
        box_w(sc, pfp[0] - 0.46, pfp[0] + 0.46, pfp[1] - 0.11, pfp[1] - 0.04, 145.34, 145.84, "KS010_SandstoneDarkDE")
    # Central carved acanthus crest / cartouche above portal architrave
    pcr0, pcr1 = st_w(-5.4, -22.84), st_w(-5.4, -23.14)
    cyl_3d(sc, (pcr0[0], 146.74, pcr0[1]), (pcr1[0], 146.74, pcr1[1]), 0.56, 0.50, "KS010_LightStoneDE", segs=8, cap_top=True, smooth=False)
    pcr2 = st_w(-5.4, -23.16)
    cyl_3d(sc, (pcr1[0], 146.74, pcr1[1]), (pcr2[0], 146.74, pcr2[1]), 0.34, 0.34, "KS010_BronzeGreenDE", segs=8, cap_top=True, smooth=True)
    # Scrolled sandstone corbel brackets supporting rear entablature
    for s_cb in (-7.85, -2.95):
        pcb_t = st_w(s_cb, -22.72); pcb_b = st_w(s_cb, -22.24)
        quad_w(sc, (pcb_t[0] - 0.24 * OR_U[0], 144.95, pcb_t[1] - 0.24 * OR_U[1]),
               (pcb_t[0] + 0.24 * OR_U[0], 144.95, pcb_t[1] + 0.24 * OR_U[1]),
               (pcb_b[0] + 0.24 * OR_U[0], 143.55, pcb_b[1] + 0.24 * OR_U[1]),
               (pcb_b[0] - 0.24 * OR_U[0], 143.55, pcb_b[1] - 0.24 * OR_U[1]), "KS010_SandstoneWarmDE", out_w=(-OR_V[0], 0.3, -OR_V[1]))
        box_w(sc, pcb_t[0] - 0.30, pcb_t[0] + 0.30, pcb_t[1] - 0.24, pcb_t[1] + 0.24, 144.56, 145.02, "KS010_LightStoneDE")
    # Flanking carved pilaster medallions & bronze wall lantern sconces
    for s_md in (-8.95, -1.85):
        pmd = st_w(s_md, -22.56)
        cyl_3d(sc, (pmd[0], 145.62, pmd[1] + 0.02), (pmd[0] + OR_V[0] * 0.12, 145.62, pmd[1] + OR_V[1] * 0.12), 0.36, 0.36, "KS010_LightStoneDE", segs=8, cap_top=True, smooth=False)
    for s_lt in (-8.42, -2.38):
        plt0 = st_w(s_lt, -22.22); plt1 = st_w(s_lt, -22.86)
        cyl_3d(sc, (plt0[0], 142.35, plt0[1]), (plt1[0], 142.42, plt1[1]), 0.055, 0.055, "KS010_TubBandDE", segs=5, cap_top=True)
        cyl_3d(sc, (plt1[0], 142.42, plt1[1]), (plt1[0], 142.18, plt1[1]), 0.045, 0.045, "KS010_TubBandDE", segs=5, cap_top=False)
        box_w(sc, plt1[0] - 0.17, plt1[0] + 0.17, plt1[1] - 0.17, plt1[1] + 0.17, 142.24, 142.60, "THA7WindowAtlasDE")
        box_w(sc, plt1[0] - 0.22, plt1[0] + 0.22, plt1[1] - 0.22, plt1[1] + 0.22, 142.58, 142.72, "KS010_TubBandDE")
    # Flanking urns on rear entry cheek pedestals
    for s_ru, t_ru in ((-8.82, -23.58), (-1.98, -23.58)):
        pru = st_w(s_ru, t_ru)
        box_w(sc, pru[0] - 0.36, pru[0] + 0.36, pru[1] - 0.36, pru[1] + 0.36, 138.75, 139.46, "KS010_SandstoneDE")
        add_urn(sc, pru[0], pru[1], 139.46, scale=0.82)
    # Rear portal stone entrance steps & cheek blocks descending onto rear corridor lawn (ground ~138.9-139.3)
    for k in range(3):
        ta = -22.02 - k * 0.46
        tb = ta - 0.50
        yt = 139.58 - k * 0.19
        st_box(sc, -8.05 + k * 0.14, -2.75 - k * 0.14, tb, ta, 138.2, yt, "KS010_LightStoneDE", top_mat="KS010_LightStoneDE")
        st_box(sc, -8.30 + k * 0.14, -8.05 + k * 0.14, tb, ta, 138.2, yt + 0.16, "KS010_SandstoneDE")
        st_box(sc, -2.75 - k * 0.14, -2.50 - k * 0.14, tb, ta, 138.2, yt + 0.16, "KS010_SandstoneDE")
    # Rear central pediment + cornice
    st_box(sc, -11.6, 0.8, -22.62, -22.05, 152.9, 153.35, "KS010_SandstoneDE", skip_top=False)
    st_pediment(sc, -5.4, 6.2, -22.05, 153.35, 4.0, 0.85, "KS010_OchreWallDE", "KS010_SandstoneDE", sign=-1.0)
    # Rear pediment obelisk apex
    p_apex_r = st_w(-5.4, -22.05)
    add_obelisk_finial(sc, p_apex_r[0], p_apex_r[1], 157.35, scale=1.10)

    # -- Central pavilion side returns (risalit west & east walls projecting both NW and SE) --
    # bh_cp face 3 (west return, p0=st(-11.2,-22.0), u runs along +t): rear strip u~0..4.2, front strip u~19..21.6
    fr_cp3 = bh_cp.faces["3"]
    # bh_cp face 1 (east return, p0=st(0.4,-0.4), u runs along -t): front strip u~0..3.1, rear strip u~17.5..21.6
    fr_cp1 = bh_cp.faces["1"]
    face_quad(sc, fr_cp3, 0.0, fr_cp3["L"], 139.25, 152.95, 0.025, "KS010_OchreWallDE")
    face_quad(sc, fr_cp1, 0.0, fr_cp1["L"], 139.25, 152.95, 0.025, "KS010_OchreWallDE")
    for fr_ret, u_pil_list, u_win_list in (
        (fr_cp3, (0.35, 4.15, 18.95, 21.30), (2.15, 20.15)),
        (fr_cp1, (0.35, 3.10, 17.50, 21.25), (1.65, 19.50)),
    ):
        for up in u_pil_list:
            face_box(sc, fr_ret, up - 0.28, up + 0.28, -0.04, 0.22, 140.3, 152.6, "KS010_SandstoneDE", skip_top=False)
            face_box(sc, fr_ret, up - 0.34, up + 0.34, -0.04, 0.28, 152.15, 152.6, "KS010_LightStoneDE", skip_top=False)
        for ub in u_win_list:
            face_arched_window(sc, fr_ret, ub, 141.0, 144.6, w=1.18, arch_h=0.46, surround=0.16, has_pediment=True)
            face_arched_window(sc, fr_ret, ub, 145.9, 149.9, w=1.18, arch_h=0.44, surround=0.16, has_pediment=True)
            face_arched_window(sc, fr_ret, ub, 150.75, 152.25, w=0.92, arch_h=0.30, surround=0.14, has_pediment=False)
        face_box(sc, fr_ret, 0.0, fr_ret["L"], -0.04, 0.24, 140.12, 140.42, "KS010_SandstoneWarmDE", skip_top=False)
        face_box(sc, fr_ret, 0.0, fr_ret["L"], -0.04, 0.22, 145.02, 145.30, "KS010_SandstoneDE", skip_top=False)
        face_box(sc, fr_ret, 0.0, fr_ret["L"], -0.04, 0.24, 150.28, 150.56, "KS010_SandstoneDE", skip_top=False)
        face_box(sc, fr_ret, 0.0, fr_ret["L"], -0.06, 0.42, 152.86, 153.24, "KS010_SandstoneDE", skip_top=False)

    # -- Outer WEST gable end (W_PAV face 3: s=-77.2, L=20.4 along t) --
    fr_wp3 = bh_wp.faces["3"]
    Lw = fr_wp3["L"]  # 20.4
    y_w_bot, y_w_eave = 139.3, 152.48
    face_quad(sc, fr_wp3, 0.0, Lw, y_w_bot, y_w_eave + 0.06, 0.03, "KS010_OchreWallDE")
    # Sandstone plinth band + 3 horizontal stringcourses + roof cornice
    for (y0b, y1b, db, mtb) in (
        (139.25, 140.55, 0.24, "KS010_SandstoneDarkDE"),
        (140.12, 140.42, 0.32, "KS010_SandstoneWarmDE"),
        (145.02, 145.30, 0.30, "KS010_SandstoneDE"),
        (150.28, 150.56, 0.34, "KS010_SandstoneDE"),
        (152.02, 152.48, 0.52, "KS010_SandstoneDE"),
    ):
        face_box(sc, fr_wp3, 0.0, Lw, -0.05, db, y0b, y1b, mtb, skip_top=False)
    # Rusticated plinth course lines
    face_box(sc, fr_wp3, 0.0, Lw, -0.04, 0.12, 139.95, 140.10, "KS010_SandstoneWarmDE", skip_top=False)
    # Corner & intermediate pilasters (6 across 20.4 m)
    pil_u_w = (0.45, 4.15, 7.85, 12.55, 16.25, 19.95)
    for up in pil_u_w:
        face_box(sc, fr_wp3, up - 0.33, up + 0.33, -0.04, 0.26, 140.42, 152.05, "KS010_SandstoneDE", skip_top=False)
        face_box(sc, fr_wp3, up - 0.40, up + 0.40, -0.05, 0.32, 151.60, 152.10, "KS010_LightStoneDE", skip_top=False)
        face_box(sc, fr_wp3, up - 0.38, up + 0.38, -0.04, 0.30, 145.08, 145.44, "KS010_LightStoneDE", skip_top=False)
        face_box(sc, fr_wp3, up - 0.40, up + 0.40, -0.05, 0.32, 140.42, 140.86, "KS010_SandstoneDarkDE", skip_top=False)
    # 4 bays x 3 storeys bespoke round-arched windows (u centers between pilasters)
    u_bays_w = (2.30, 6.00, 10.20, 14.40, 18.10)
    for ub in u_bays_w:
        for (y0w, y1w, ah, ww) in cp_storeys:
            face_arched_window(sc, fr_wp3, ub, y0w, y1w, w=ww, arch_h=ah, surround=0.19, has_pediment=(y0w < 149.0))
        # Window apron relief panel
        face_box(sc, fr_wp3, ub - 0.64, ub + 0.64, 0.02, 0.12, 140.92, 141.38, "KS010_SandstoneWarmDE", skip_top=False)
    # Upper frieze medallions & blind oculus between central windows
    face_medallion(sc, fr_wp3, 8.20, 152.20, r=0.24, d=0.10)
    face_medallion(sc, fr_wp3, 12.20, 152.20, r=0.24, d=0.10)
    # Classical triangular gable pediment + sandstone cornice
    face_box(sc, fr_wp3, -0.25, Lw + 0.25, -0.04, 0.62, 152.48, 153.02, "KS010_SandstoneDE", skip_top=False)
    face_pediment(sc, fr_wp3, Lw * 0.5, 8.4, 153.02, 3.15, d_front=0.56, d_back=0.06,
                  mat_wall="KS010_OchreWallDE", mat_trim="KS010_SandstoneDE")
    # Gable roof dormers facing west + gable apex obelisk finial
    # 2 flanking dormers + corner urns on W gable roof
    for (s_dw, t_dw) in ((-76.6, -14.5), (-76.6, -5.5)):
        pdw = st_w(s_dw, t_dw)
        box_w(sc, pdw[0] - 0.72, pdw[0] + 0.72, pdw[1] - 0.90, pdw[1] + 0.90, 153.0, 154.85, "KS010_SlateDarkDE")
        # west-facing glass + sandstone surround
        box_w(sc, pdw[0] - 0.86, pdw[0] - 0.56, pdw[1] - 0.62, pdw[1] + 0.62, 153.25, 154.78, "KS010_SandstoneDE")
        box_w(sc, pdw[0] - 0.90, pdw[0] - 0.60, pdw[1] - 0.42, pdw[1] + 0.42, 153.42, 154.66, "THA7WindowAtlasDE")
        box_w(sc, pdw[0] - 0.98, pdw[0] + 0.10, pdw[1] - 0.78, pdw[1] + 0.78, 154.82, 155.05, "KS010_SandstoneDE")
    for (s_u, t_u) in ((-66.0, -18.6), (-66.0, -1.6), (-66.0, -10.2)):
        pu = st_w(s_u, t_u)
        add_urn(sc, pu[0], pu[1], 154.55, scale=1.0)

    # -- Outer EAST gable end (E_PAV face 1: s=62.7, L=21.9 along t from -0.4 to -22.3) --
    fr_ep1 = bh_ep.faces["1"]
    Le = fr_ep1["L"]  # 21.9
    y_e_bot, y_e_eave = 139.25, 152.36
    face_quad(sc, fr_ep1, 0.0, Le, y_e_bot, y_e_eave + 0.06, 0.03, "KS010_OchreWallDE")
    for (y0b, y1b, db, mtb) in (
        (139.25, 140.55, 0.24, "KS010_SandstoneDarkDE"),
        (140.12, 140.42, 0.32, "KS010_SandstoneWarmDE"),
        (145.02, 145.30, 0.30, "KS010_SandstoneDE"),
        (150.28, 150.56, 0.34, "KS010_SandstoneDE"),
        (152.02, 152.44, 0.52, "KS010_SandstoneDE"),
    ):
        face_box(sc, fr_ep1, 0.0, Le, -0.05, db, y0b, y1b, mtb, skip_top=False)
    face_box(sc, fr_ep1, 0.0, Le, -0.04, 0.12, 139.95, 140.10, "KS010_SandstoneWarmDE", skip_top=False)
    pil_u_e = (0.45, 4.65, 8.85, 13.05, 17.25, 21.45)
    for up in pil_u_e:
        face_box(sc, fr_ep1, up - 0.33, up + 0.33, -0.04, 0.26, 140.42, 151.95, "KS010_SandstoneDE", skip_top=False)
        face_box(sc, fr_ep1, up - 0.40, up + 0.40, -0.05, 0.32, 151.52, 152.00, "KS010_LightStoneDE", skip_top=False)
        face_box(sc, fr_ep1, up - 0.38, up + 0.38, -0.04, 0.30, 145.08, 145.44, "KS010_LightStoneDE", skip_top=False)
        face_box(sc, fr_ep1, up - 0.40, up + 0.40, -0.05, 0.32, 140.42, 140.86, "KS010_SandstoneDarkDE", skip_top=False)
    u_bays_e = (2.55, 6.75, 10.95, 15.15, 19.35)
    for ub in u_bays_e:
        for (y0w, y1w, ah, ww) in cp_storeys:
            face_arched_window(sc, fr_ep1, ub, y0w, y1w, w=ww, arch_h=ah, surround=0.19, has_pediment=(y0w < 149.0))
        face_box(sc, fr_ep1, ub - 0.64, ub + 0.64, 0.02, 0.12, 140.92, 141.38, "KS010_SandstoneWarmDE", skip_top=False)
    face_medallion(sc, fr_ep1, 10.95, 152.12, r=0.24, d=0.10)
    face_box(sc, fr_ep1, -0.25, Le + 0.25, -0.04, 0.62, 152.44, 152.98, "KS010_SandstoneDE", skip_top=False)
    face_pediment(sc, fr_ep1, Le * 0.5, 9.1, 152.98, 3.10, d_front=0.56, d_back=0.06,
                  mat_wall="KS010_OchreWallDE", mat_trim="KS010_SandstoneDE")
    # East gable roof dormers + urns along ridge
    for (s_de, t_de) in ((61.6, -5.2), (61.6, -17.4)):
        pde = st_w(s_de, t_de)
        box_w(sc, pde[0] - 0.72, pde[0] + 0.72, pde[1] - 1.0, pde[1] + 0.9, 152.95, 154.80, "KS010_SlateDarkDE")
        box_w(sc, pde[0] + 0.56, pde[0] + 0.86, pde[1] - 0.62, pde[1] + 0.62, 153.20, 154.72, "KS010_SandstoneDE")
        box_w(sc, pde[0] + 0.60, pde[0] + 0.90, pde[1] - 0.42, pde[1] + 0.42, 153.38, 154.60, "THA7WindowAtlasDE")
        box_w(sc, pde[0] - 0.10, pde[0] + 0.96, pde[1] - 0.88, pde[1] + 0.88, 154.76, 154.99, "KS010_SandstoneDE")
    for (s_u, t_u) in ((51.6, -10.2), (51.6, -19.8), (51.6, -2.8)):
        pu = st_w(s_u, t_u)
        add_urn(sc, pu[0], pu[1], 154.52, scale=1.0)

    # --- Wing roof dormers, pediments & balustrades (FRONT + REAR) ---
    for s_d in (-57.3, -46.8, -36.3, -25.8, -15.6):
        add_wing_dormer(sc, s_d, -3.0, 152.38, sign=1.0)
        add_wing_dormer(sc, s_d, t_sw_rear, 152.38, sign=-1.0)
    for s_d in (6.4, 16.9, 27.4, 37.9, 46.4):
        add_wing_dormer(sc, s_d, -3.5, 152.38, sign=1.0)
        add_wing_dormer(sc, s_d, t_ne_rear, 152.38, sign=-1.0)
    # Corner pavilion roof dormers (front + rear)
    for s_d in (-74.6, -66.4):
        add_wing_dormer(sc, s_d, 0.4, 152.85, sign=1.0)
        add_wing_dormer(sc, s_d, -20.0, 152.85, sign=-1.0)
    for s_d in (52.8, 60.0):
        add_wing_dormer(sc, s_d, -0.4, 152.85, sign=1.0)
        add_wing_dormer(sc, s_d, -22.3, 152.85, sign=-1.0)

    # Roof balustrades with dense turned baluster rows (FRONT + REAR)
    st_balustrade(sc, -63.8, -13.7, -3.05, 152.42, h=1.04, spacing=0.56, thick=0.36)
    st_balustrade(sc, 0.4, 50.1, -3.55, 152.42, h=1.04, spacing=0.56, thick=0.36)
    st_balustrade_lean(sc, -63.8, -13.7, t_sw_rear - 0.05, 152.42, h=1.02, spacing=0.52, thick=0.34)
    st_balustrade_lean(sc, 0.4, 50.1, t_ne_rear - 0.05, 152.42, h=1.02, spacing=0.52, thick=0.34)
    # Balustrade piers + bold urns along wing fronts AND rears
    for s_val in (-61.0, -50.0, -39.0, -28.0, -17.0):
        p = st_w(s_val, -3.0)
        st_box(sc, s_val - 0.58, s_val + 0.58, -3.58, -2.52, 152.4, 153.82, "KS010_SandstoneDE", skip_top=False)
        add_urn(sc, p[0], p[1] - 0.15, 153.80, scale=1.05)
        if s_val in (-50.0, -39.0, -28.0):
            pr = st_w(s_val, t_sw_rear - 0.05)
            st_box(sc, s_val - 0.56, s_val + 0.56, t_sw_rear - 0.60, t_sw_rear + 0.46, 152.4, 153.80, "KS010_SandstoneDE", skip_top=False)
            add_urn(sc, pr[0], pr[1], 153.78, scale=1.0)
    for s_val in (4.0, 15.0, 26.0, 37.0, 47.5):
        p = st_w(s_val, -3.5)
        st_box(sc, s_val - 0.58, s_val + 0.58, -4.08, -3.02, 152.4, 153.82, "KS010_SandstoneDE", skip_top=False)
        add_urn(sc, p[0], p[1] - 0.15, 153.80, scale=1.05)
        if s_val in (15.0, 26.0, 37.0):
            pr = st_w(s_val, t_ne_rear - 0.05)
            st_box(sc, s_val - 0.56, s_val + 0.56, t_ne_rear - 0.60, t_ne_rear + 0.46, 152.4, 153.80, "KS010_SandstoneDE", skip_top=False)
            add_urn(sc, pr[0], pr[1], 153.78, scale=1.0)
    # Corner pavilion outer roof finials (obelisk + gold orb tips) for strong medium-distance Baroque silhouette
    for (s_f, t_f) in ((-75.8, -0.6), (-65.0, -0.6), (51.6, -1.2), (61.2, -1.2)):
        pf = st_w(s_f, t_f)
        add_obelisk_finial(sc, pf[0], pf[1], 153.05, scale=1.12)
    # Corner pavilion rear pediments & roof cornices
    st_box(sc, -77.4, -63.6, -20.68, -20.0, 152.45, 152.98, "KS010_SandstoneDE", skip_top=False)
    st_pediment(sc, -70.5, 5.6, -20.66, 152.98, 3.1, 0.75, "KS010_OchreWallDE", "KS010_SandstoneDE", sign=-1.0)
    st_box(sc, 49.9, 62.9, -22.98, -22.30, 152.45, 152.98, "KS010_SandstoneDE", skip_top=False)
    st_pediment(sc, 56.4, 5.4, -22.96, 152.98, 3.0, 0.75, "KS010_OchreWallDE", "KS010_SandstoneDE", sign=-1.0)
    # Central pediment apex finial is created with the main central pavilion below (Cycle 6)
    # (kept single authoritative finial at the updated pediment apex)

    # Central pavilion (SE front): giant order pilasters, main portal, pediment, dormers
    for s_val in (-10.4, -8.3, -2.5, -0.5):
        st_box(sc, s_val - 0.44, s_val + 0.44, -0.55, -0.02, 140.1, 152.9, "KS010_SandstoneDE", skip_top=False)
        st_box(sc, s_val - 0.52, s_val + 0.52, -0.58, 0.05, 152.35, 152.85, "KS010_LightStoneDE", skip_top=False)
        st_box(sc, s_val - 0.52, s_val + 0.52, -0.58, 0.05, 140.1, 140.65, "KS010_SandstoneDarkDE", skip_top=False)
    # Grand portal surround and recessed arched portal with sandstone archivolt
    st_box(sc, -8.0, -2.8, -0.55, -0.10, 139.45, 144.85, "KS010_SandstoneDE", skip_top=False)
    pp0 = st_w(-6.95, 0.01)
    pp1 = st_w(-3.85, 0.01)
    quad_w(sc, (pp0[0], 139.6, pp0[1]), (pp1[0], 139.6, pp1[1]), (pp1[0], 143.9, pp1[1]), (pp0[0], 143.9, pp0[1]),
           "KS010_WindowGlassDE", out_w=(OR_V[0], 0.0, OR_V[1]))
    # Door mullions & transom on grand portal
    pm_p = st_w(-5.4, 0.06)
    quad_w(sc, (pm_p[0] - 0.07, 139.6, pm_p[1]), (pm_p[0] + 0.07, 139.6, pm_p[1]),
           (pm_p[0] + 0.07, 143.9, pm_p[1]), (pm_p[0] - 0.07, 143.9, pm_p[1]), "KS010_WindowFrameDE", out_w=(OR_V[0], 0.0, OR_V[1]))
    # Arched fanlight header + keystone over portal
    pKL, pKR, pKT = st_w(-7.15, 0.08), st_w(-3.65, 0.08), st_w(-5.4, 0.08)
    arch_pts = [(pKL[0], 143.6, pKL[1])]
    for k in range(7):
        ang = math.pi * (1.0 - k / 6.0)
        sx_a, sy_a = st_w(-5.4 + math.cos(ang) * 1.75, 0.08)
        arch_pts.append((sx_a, 143.6 + math.sin(ang) * 0.95, sy_a))
    for k in range(len(arch_pts) - 1):
        quad_w(sc, arch_pts[k], arch_pts[k + 1], (arch_pts[k + 1][0], 144.85, arch_pts[k + 1][2]),
               (arch_pts[k][0], 144.85, arch_pts[k][2]), "KS010_SandstoneDE", out_w=(OR_V[0], 0.0, OR_V[1]))
    st_box(sc, -5.72, -5.08, -0.14, 0.26, 144.15, 145.05, "KS010_LightStoneDE", skip_top=False)
    # portal balcony with turned stone balustrade (low plinth + 9 turned balusters + cornice handrail)
    st_box(sc, -8.2, -2.6, -0.55, 0.38, 144.6, 145.05, "KS010_LightStoneDE", skip_top=False)
    st_box(sc, -8.2, -2.6, 0.20, 0.38, 145.05, 145.20, "KS010_SandstoneDE", skip_top=False)
    for k_bl in range(9):
        s_bl = -7.90 + k_bl * (5.0 / 8.0)
        add_baluster_prism(sc, s_bl, 0.29, 145.20, 145.74, 0.095, 0.052, "KS010_LightStoneDE", bottom_scale=0.92, top_scale=0.70)
    st_box(sc, -8.24, -2.56, 0.18, 0.40, 145.74, 145.96, "KS010_SandstoneDE", skip_top=False)
    # Cycle 6 Fix #1: Baroque Mittelpavillon central bay articulation above grand portal
    # (fluted giant-order pilasters + classical 3-light arched Palladian window group + oculus + entablature + cartouche pediment)
    for s_val in (-10.4, -8.3, -2.5, -0.5):
        # Crisp giant pilaster flute shadow grooves & raised fillets on the SE front face (pilaster front at t=-0.02)
        for s_off in (-0.23, -0.08, 0.08, 0.23):
            st_box(sc, s_val + s_off - 0.022, s_val + s_off + 0.022, -0.045, 0.008, 140.72, 152.30, "KS010_SandstoneDarkDE", skip_top=True)
        for s_off in (-0.155, 0.0, 0.155):
            st_box(sc, s_val + s_off - 0.038, s_val + s_off + 0.038, -0.045, 0.036, 140.72, 152.30, "KS010_LightStoneDE", skip_top=True)
        # Moulded entablature necking & capital abacus above giant pilasters
        st_box(sc, s_val - 0.50, s_val + 0.50, -0.58, 0.05, 152.08, 152.36, "KS010_LightStoneDE", skip_top=False)
        st_box(sc, s_val - 0.53, s_val + 0.53, -0.60, 0.08, 152.36, 152.86, "KS010_SandstoneDE", skip_top=False)
        st_box(sc, s_val - 0.50, s_val + 0.50, -0.58, 0.05, 140.10, 140.42, "KS010_SandstoneDarkDE", skip_top=False)
        st_box(sc, s_val - 0.55, s_val + 0.55, -0.60, 0.08, 140.42, 140.72, "KS010_SandstoneDE", skip_top=False)
    # Centre-bay classical entablature beam + frieze band above the portal balcony (y 145.96..146.34)
    st_box(sc, -8.15, -2.65, -0.44, 0.02, 145.96, 146.34, "KS010_SandstoneDE", skip_top=False)
    st_box(sc, -8.28, -2.52, -0.44, 0.08, 146.28, 146.52, "KS010_LightStoneDE", skip_top=False)
    # Carved frieze festoon swag garlands along the spandrel zone bridging the Mittelpavillon Palladian windows
    # (Cycle 7 Fix #1: sculpted sandstone swags + bead rosettes hanging between the window pediments)
    fr_mp_front = {
        "p0": st_w(-11.2, -0.40), "ux": OR_U[0], "uz": OR_U[1], "L": 11.6,
        "nx": OR_V[0], "nz": OR_V[1],
    }
    left_u = (-7.06 + 11.2, -6.14 + 11.2)
    right_u = (-4.66 + 11.2, -3.74 + 11.2)
    add_facade_swag(sc, fr_mp_front, left_u[0], 151.13, left_u[1], 151.13, 0.42, d=0.225, n_seg=6, r=0.058, bead_r=0.095)
    add_facade_swag(sc, fr_mp_front, right_u[0], 151.13, right_u[1], 151.13, 0.42, d=0.225, n_seg=6, r=0.058, bead_r=0.095)
    # Vertical carved garland relief strips in the narrow piers BETWEEN the central & flanking arched windows
    for s_pier in (-6.50, -4.30):
        add_vertical_garland(sc, fr_mp_front, s_pier + 11.2, 150.60, 147.02, d=0.215, n_beads=8, wiggle=0.024)
    # Central tall round-arched Baroque French window + flanking narrow arched side windows (all THA7WindowAtlasDE)
    st_face_window(sc, -5.40, -0.40, 146.66, 150.64, w=1.58, arch_h=0.66, sign=1.0, has_pediment=True)
    st_face_window(sc, -7.16, -0.40, 146.80, 150.02, w=0.82, arch_h=0.36, sign=1.0, surround=0.14, has_pediment=True)
    st_face_window(sc, -3.64, -0.40, 146.80, 150.02, w=0.82, arch_h=0.36, sign=1.0, surround=0.14, has_pediment=True)
    # Cycle 7 Fix #1: Oxidized verdigris-bronze accents on all 3 Palladian window keystones + portal keystone
    for (s_ky, y_ky, r_ky) in ((-5.40, 150.80, 0.145), (-7.16, 150.15, 0.125), (-3.64, 150.15, 0.125)):
        pk0, pk1, pk2 = st_w(s_ky, -0.175), st_w(s_ky, -0.095), st_w(s_ky, -0.055)
        cyl_3d(sc, (pk0[0], y_ky, pk0[1]), (pk1[0], y_ky, pk1[1]), r_ky, r_ky * 0.86, "KS010_BronzeGreenDE", segs=7, cap_top=True, smooth=False)
        cyl_3d(sc, (pk1[0], y_ky, pk1[1]), (pk2[0], y_ky + 0.01, pk2[1]), r_ky * 0.52, r_ky * 0.36, "KS010_BronzeGreenDE", segs=6, cap_top=True, smooth=False)
        # small oxidized bronze drop finial at top of keystone
        pt0 = st_w(s_ky, -0.14)
        cyl_3d(sc, (pt0[0], y_ky + r_ky * 0.55, pt0[1]), (pt0[0], y_ky + r_ky * 1.10, pt0[1]), 0.062, 0.022, "KS010_BronzeGreenDE", segs=5, cap_top=True, smooth=False)
    # oxidized bronze cartouche accent on portal fanlight keystone
    pkp0, pkp1 = st_w(-5.40, 0.26), st_w(-5.40, 0.335)
    cyl_3d(sc, (pkp0[0], 144.62, pkp0[1]), (pkp1[0], 144.62, pkp1[1]), 0.165, 0.14, "KS010_BronzeGreenDE", segs=7, cap_top=True, smooth=False)
    # Carved apron panels under flanking side windows and centre window sill
    for s_ap in (-7.16, -3.64):
        st_box(sc, s_ap - 0.46, s_ap + 0.46, -0.39, -0.24, 146.36, 146.70, "KS010_SandstoneWarmDE", skip_top=False)
    st_box(sc, -6.16, -4.64, -0.39, -0.22, 146.24, 146.54, "KS010_SandstoneWarmDE", skip_top=False)
    # Sculpted segmental relief pediment over the central arched window
    st_box(sc, -6.54, -4.26, -0.40, -0.18, 151.06, 151.24, "KS010_SandstoneDE", skip_top=False)
    st_box(sc, -6.34, -4.46, -0.40, -0.14, 151.24, 151.52, "KS010_LightStoneDE", skip_top=False)
    st_box(sc, -5.94, -4.86, -0.40, -0.10, 151.50, 151.72, "KS010_SandstoneDE", skip_top=False)
    # Circular Baroque attic oculus / medallion window in upper frieze zone (y 151.94)
    po = st_w(-5.40, -0.38)
    po_in = st_w(-5.40, -0.16)
    cyl_3d(sc, (po[0], 151.94, po[1]), (po_in[0], 151.94, po_in[1]), 0.62, 0.60, "KS010_SandstoneDE", segs=10, cap_top=True, smooth=True)
    po_gl = st_w(-5.40, -0.14)
    cyl_3d(sc, (po_in[0], 151.94, po_in[1]), (po_gl[0], 151.94, po_gl[1]), 0.43, 0.41, "THA7WindowAtlasDE", segs=10, cap_top=True, smooth=True)
    po_cr = st_w(-5.40, -0.10)
    cyl_3d(sc, (po_gl[0], 151.94, po_gl[1]), (po_cr[0], 151.94, po_cr[1]), 0.12, 0.11, "KS010_LightStoneDE", segs=8, cap_top=True, smooth=True)
    # Flanking attic blind-relief panels + small pilaster strips framing the oculus
    for s_at in (-7.25, -3.55):
        st_box(sc, s_at - 0.44, s_at + 0.44, -0.40, -0.22, 151.10, 152.32, "KS010_SandstoneWarmDE", skip_top=False)
        st_box(sc, s_at - 0.30, s_at + 0.30, -0.23, -0.14, 151.26, 152.16, "KS010_SandstoneDE", skip_top=False)
    for s_ap2 in (-6.76, -4.04):
        st_box(sc, s_ap2 - 0.11, s_ap2 + 0.11, -0.40, -0.14, 150.82, 152.42, "KS010_SandstoneDE", skip_top=False)
        st_box(sc, s_ap2 - 0.16, s_ap2 + 0.16, -0.42, -0.10, 152.12, 152.42, "KS010_LightStoneDE", skip_top=False)
    # Enriched classical entablature architrave-frieze-cornice across full centre pavilion width
    st_box(sc, -11.2, 0.4, -0.44, 0.06, 152.48, 152.86, "KS010_SandstoneDE", skip_top=False)
    st_box(sc, -11.4, 0.6, -0.50, 0.14, 152.84, 153.28, "KS010_LightStoneDE", skip_top=False)
    # central pediment + sculpted Baroque coat-of-arms cartouche & scrolled volute acroteria
    st_box(sc, -11.6, 0.8, -0.72, -0.10, 153.24, 153.44, "KS010_SandstoneDE", skip_top=False)
    st_pediment(sc, -5.4, 6.2, -0.12, 153.44, 4.05, 0.85, "KS010_OchreWallDE", "KS010_SandstoneDE")
    # Raised scrolled coat-of-arms cartouche shield + crown & flanking volute scrolls on the SE pediment tympanum
    st_box(sc, -6.05, -4.75, -0.24, 0.02, 154.66, 155.94, "KS010_LightStoneDE", skip_top=False)
    st_box(sc, -5.92, -4.88, -0.08, 0.04, 154.84, 155.74, "KS010_BronzeGreenDE", skip_top=False)
    # Oval crest centerpiece + gold crown device
    pc0 = st_w(-5.40, -0.18); pc1 = st_w(-5.40, 0.06)
    cyl_3d(sc, (pc0[0], 155.30, pc0[1]), (pc1[0], 155.30, pc1[1]), 0.46, 0.42, "KS010_SandstoneDE", segs=10, cap_top=True, smooth=True)
    pc2 = st_w(-5.40, 0.10)
    cyl_3d(sc, (pc1[0], 155.30, pc1[1]), (pc2[0], 155.30, pc2[1]), 0.29, 0.27, "KS010_GoldDE", segs=8, cap_top=True, smooth=True)
    # Flanking S-scroll volutes (left & right of cartouche)
    for side_v in (-1.0, 1.0):
        pv = st_w(-5.40 + side_v * 1.55, -0.18)
        cyl_3d(sc, (pv[0], 154.94, pv[1]), (pv[0] + OR_V[0] * 0.14, 154.94, pv[1] + OR_V[1] * 0.14), 0.32, 0.28, "KS010_SandstoneDE", segs=8, cap_top=True, smooth=False)
        pv2 = st_w(-5.40 + side_v * 2.35, -0.20)
        cyl_3d(sc, (pv2[0], 154.44, pv2[1]), (pv2[0] + OR_V[0] * 0.12, 154.44, pv2[1] + OR_V[1] * 0.12), 0.26, 0.22, "KS010_LightStoneDE", segs=8, cap_top=True, smooth=False)
    # Apex crown & cross finial above cartouche (kept at apex height 157.45)
    p_apex = st_w(-5.4, -0.25)
    add_obelisk_finial(sc, p_apex[0], p_apex[1], 157.48, scale=1.12)
    # central dormers (baroque style) front + rear
    for s_d in (-8.2, -2.6):
        add_wing_dormer(sc, s_d, -3.2, 154.15, sign=1.0)
        add_wing_dormer(sc, s_d, -20.9, 154.15, sign=-1.0)

    # Corner pavilion front pediments & cornices
    st_box(sc, -77.4, -63.6, 0.0, 0.68, 152.45, 152.98, "KS010_SandstoneDE", skip_top=False)
    st_pediment(sc, -70.5, 5.6, 0.62, 152.98, 3.1, 0.75, "KS010_OchreWallDE", "KS010_SandstoneDE")
    st_box(sc, 49.9, 62.9, -0.75, -0.12, 152.45, 152.98, "KS010_SandstoneDE", skip_top=False)
    st_pediment(sc, 56.4, 5.4, -0.18, 152.98, 3.0, 0.75, "KS010_OchreWallDE", "KS010_SandstoneDE")
    # Roof urns on corner pavilions & chimneys
    for (s_u, t_u) in ((-74.0, -1.5), (-66.8, -1.5), (53.3, -2.2), (59.5, -2.2)):
        pu = st_w(s_u, t_u)
        add_urn(sc, pu[0], pu[1], 154.85, scale=1.0)
    for (sc_c, tc_c) in ((-70.0, -9.0), (-70.0, -15.0), (56.0, -10.0), (56.0, -16.0)):
        pc = st_w(sc_c, tc_c)
        box_w(sc, pc[0] - 0.65, pc[0] + 0.65, pc[1] - 0.65, pc[1] + 0.65, 154.0, 157.2, "KS010_SandstoneWarmDE")
        box_w(sc, pc[0] - 0.78, pc[0] + 0.78, pc[1] - 0.78, pc[1] + 0.78, 157.2, 157.45, "KS010_SandstoneDE")

    # --- 2. Grand Baroque Terrace & Central Stone Staircase ---
    y_terr = 139.42
    y_bot = 137.0
    st_box(sc, -63.8, 50.1, -2.8, 14.8, y_bot, y_terr, "KS010_SandstoneWarmDE", top_mat="KS010_LightStoneDE")
    # Terrace retaining wall rustication stringcourses
    st_box(sc, -63.8, 50.1, 14.8, 15.12, 137.85, 138.12, "KS010_SandstoneDarkDE", skip_top=False)
    st_box(sc, -63.8, 50.1, 14.8, 15.12, 138.65, 138.95, "KS010_SandstoneDarkDE", skip_top=False)
    # Terrace edge cornice
    st_box(sc, -63.8, 50.1, 14.8, 15.18, 139.18, 139.52, "KS010_SandstoneDE", skip_top=False)
    # Terrace balustrade with dense baluster rows, bold urns & end finials (gaps for grand stairs AND 2 overlook landings)
    for (sa, sb) in ((-62.8, -38.6), (-34.4, -12.8), (1.8, 23.9), (28.1, 49.2)):
        st_balustrade(sc, sa, sb, 14.78, 139.50, h=1.02, spacing=0.52, thick=0.35)
        # piers + bold urns along terrace balustrade (closer rhythmic spacing for Cycle 5)
        n_p = max(2, int(round((sb - sa) / 8.0)))
        for k in range(n_p + 1):
            sp = sa + (sb - sa) * k / n_p
            pw = st_w(sp, 14.55)
            box_w(sc, pw[0] - 0.40, pw[0] + 0.40, pw[1] - 0.40, pw[1] + 0.40, 139.5, 141.08, "KS010_SandstoneDE")
            box_w(sc, pw[0] - 0.48, pw[0] + 0.48, pw[1] - 0.48, pw[1] + 0.48, 141.02, 141.18, "KS010_LightStoneDE")
            add_urn(sc, pw[0], pw[1], 141.18, scale=1.08)
    # Cycle 5: Stair-opening newel piers with carved urn finials flanking grand staircase
    for sp_nw in (-12.62, 1.64):
        pw_n = st_w(sp_nw, 14.55)
        box_w(sc, pw_n[0] - 0.56, pw_n[0] + 0.56, pw_n[1] - 0.56, pw_n[1] + 0.56, 139.44, 141.32, "KS010_SandstoneDE")
        box_w(sc, pw_n[0] - 0.66, pw_n[0] + 0.66, pw_n[1] - 0.66, pw_n[1] + 0.66, 141.22, 141.42, "KS010_LightStoneDE")
        add_urn(sc, pw_n[0], pw_n[1], 141.42, scale=1.24)
    # Cycle 5: Twin projecting sandstone Baroque overlook landings along the south terrace rim
    for s_lnd in (-36.5, 26.0):
        t0_l, t1_l = 14.75, 16.95
        s0_l, s1_l = s_lnd - 1.95, s_lnd + 1.95
        # Overlook deck slab + moulded outer fascia beam
        st_box(sc, s0_l, s1_l, t0_l, t1_l, 139.12, 139.42, "KS010_LightStoneDE", top_mat="KS010_LightStoneDE")
        st_box(sc, s0_l - 0.12, s1_l + 0.12, t0_l, t1_l + 0.16, 139.02, 139.20, "KS010_SandstoneDE", skip_top=False)
        # 2 grounded sandstone corbel buttress piers under the landing corners
        for s_cb in (s0_l + 0.55, s1_l - 0.55):
            st_box(sc, s_cb - 0.30, s_cb + 0.30, 14.85, t1_l - 0.35, 137.0, 139.02, "KS010_SandstoneWarmDE", skip_top=True)
            st_box(sc, s_cb - 0.42, s_cb + 0.42, 14.85, t1_l - 0.15, 138.62, 139.06, "KS010_SandstoneDE", skip_top=False)
        # Balustrade around 3 open sides of the overlook landing (outer edge + 2 sides)
        st_balustrade(sc, s0_l, s1_l, t1_l - 0.05, 139.40, h=0.96, spacing=0.48, thick=0.30)
        # short side returns
        for s_ret in (s0_l, s1_l):
            st_box(sc, s_ret - 0.15, s_ret + 0.15, t0_l, t1_l, 139.42, 139.64, "KS010_SandstoneDE", skip_top=False)
            st_box(sc, s_ret - 0.18, s_ret + 0.18, t0_l, t1_l, 140.16, 140.34, "KS010_LightStoneDE", skip_top=False)
            for k_ret in range(4):
                tk = t0_l + 0.28 + (t1_l - t0_l - 0.56) * k_ret / 3.0
                pk = st_w(s_ret, tk)
                box_w(sc, pk[0] - 0.10, pk[0] + 0.10, pk[1] - 0.10, pk[1] + 0.10, 139.64, 140.16, "KS010_LightStoneDE")
        # Outer corner piers + carved urn finials on the overlook landing
        for s_cp in (s0_l, s1_l):
            pc_l = st_w(s_cp, t1_l - 0.05)
            box_w(sc, pc_l[0] - 0.26, pc_l[0] + 0.26, pc_l[1] - 0.26, pc_l[1] + 0.26, 139.40, 140.58, "KS010_SandstoneDE")
            box_w(sc, pc_l[0] - 0.32, pc_l[0] + 0.32, pc_l[1] - 0.32, pc_l[1] + 0.32, 140.52, 140.68, "KS010_LightStoneDE")
            add_urn(sc, pc_l[0], pc_l[1], 140.68, scale=0.92)
    # Terrace outer corner obelisk finials
    for (sa_t, sb_t) in ((-62.8, 49.2), (1.8, 49.2)):
        pc_t = st_w(sb_t, 14.55)
        add_obelisk_finial(sc, pc_t[0], pc_t[1], 141.18, scale=1.05)
    # Cycle 6 Fix #3: Historic Baroque wooden citrus-tree planter tubs (Orangenkuebel) placed near terrace rim
    # cleanly flanking the grand stair landing and spaced rhythmically along the sunlit south terrace
    for idx_tub, (s_tb, t_tb) in enumerate((
        (-56.0, 12.85), (-45.0, 12.85), (-35.0, 12.85), (-24.5, 12.85), (-11.45, 12.85),
        (0.65, 12.85), (11.5, 12.85), (21.5, 12.85), (31.0, 12.85), (40.5, 12.85), (46.8, 12.85),
    )):
        ptb = st_w(s_tb, t_tb)
        add_orangenkuebel(sc, ptb[0], ptb[1], y_terr, scale=1.0, seed=501 + idx_tub * 7, with_fruit=True)
    # Grand central staircase: 9 steps descending from 139.42 at t=14.8 to ~137.75 at t=23.35
    s_c = -5.4
    hw_st = 6.8
    n_steps = 9
    rise = 0.185
    tread = 0.95
    for i in range(n_steps):
        ta = 14.8 + i * tread
        tb = ta + tread + 0.02
        yt = y_terr - (i + 1) * rise
        st_box(sc, s_c - hw_st, s_c + hw_st, ta, tb, y_bot, yt, "KS010_LightStoneDE", top_mat="KS010_LightStoneDE")
        st_box(sc, s_c - hw_st - 0.25, s_c - hw_st, ta, tb, y_bot, yt + 0.14, "KS010_SandstoneDE")
        st_box(sc, s_c + hw_st, s_c + hw_st + 0.25, ta, tb, y_bot, yt + 0.14, "KS010_SandstoneDE")
    # Cycle 6 Fix #2: Sculpted classical sandstone stair cheek walls with stepped sloping coping,
    # moulded base plinth, recessed relief panels, and bold bottom pedestals with urn finials
    for s_ch in (s_c - hw_st - 0.55, s_c + hw_st + 0.55):
        # Moulded base plinth course (projects slightly)
        st_box(sc, s_ch - 0.50, s_ch + 0.50, 14.8, 23.3, 137.0, 137.58, "KS010_SandstoneWarmDE", skip_top=False)
        # Main sandstone cheek body (buried down to y_bot=137.0)
        st_box(sc, s_ch - 0.42, s_ch + 0.42, 14.8, 23.35, 137.52, 140.02, "KS010_SandstoneDE", skip_top=False)
        # 4 descending stepped coping blocks hugging the stair slope (profiled LightStone coping with overhang)
        for k_cp in range(3):
            t_ca = 14.8 + k_cp * 2.85
            t_cb = t_ca + 2.95
            y_cp = 140.04 - k_cp * 0.30
            st_box(sc, s_ch - 0.48, s_ch + 0.48, t_ca, t_cb, y_cp - 0.04, y_cp + 0.18, "KS010_LightStoneDE", top_mat="KS010_LightStoneDE", skip_top=False)
        # Recessed carved relief panels on the outer and inner cheek flanks (matching classical Roman Baroque)
        for k_pn in range(3):
            t_pa = 15.35 + k_pn * 2.45
            t_pb = t_pa + 1.75
            y_pa = 138.28 + (k_pn * -0.08)
            y_pb = y_pa + 1.02
            st_box(sc, s_ch + 0.42, s_ch + 0.46, t_pa, t_pb, y_pa, y_pb, "KS010_SandstoneWarmDE", skip_top=False)
            st_box(sc, s_ch - 0.46, s_ch - 0.42, t_pa, t_pb, y_pa, y_pb, "KS010_SandstoneWarmDE", skip_top=False)
        # Bold bottom terminal pedestal pier + moulded cap + urn finial
        p_bot = st_w(s_ch, 23.7)
        box_w(sc, p_bot[0] - 0.74, p_bot[0] + 0.74, p_bot[1] - 0.74, p_bot[1] + 0.74, 137.0, 137.68, "KS010_SandstoneWarmDE")
        box_w(sc, p_bot[0] - 0.64, p_bot[0] + 0.64, p_bot[1] - 0.64, p_bot[1] + 0.64, 137.60, 140.16, "KS010_SandstoneDE")
        # Paneled recess on pedestal faces
        box_w(sc, p_bot[0] - 0.44, p_bot[0] + 0.44, p_bot[1] - 0.68, p_bot[1] - 0.62, 137.92, 139.78, "KS010_SandstoneWarmDE")
        box_w(sc, p_bot[0] - 0.44, p_bot[0] + 0.44, p_bot[1] + 0.62, p_bot[1] + 0.68, 137.92, 139.78, "KS010_SandstoneWarmDE")
        box_w(sc, p_bot[0] - 0.70, p_bot[0] + 0.70, p_bot[1] - 0.70, p_bot[1] + 0.70, 140.10, 140.30, "KS010_LightStoneDE")
        box_w(sc, p_bot[0] - 0.82, p_bot[0] + 0.82, p_bot[1] - 0.82, p_bot[1] + 0.82, 140.26, 140.44, "KS010_SandstoneDE")
        add_urn(sc, p_bot[0], p_bot[1], 140.44, scale=1.28)

    # Cycle 6 Fix #2: Classical Baroque Sphinx sculptures on carved pedestal plinths flanking stairs bottom
    # (replaces unarticulated 3-box stack with sculpted lion haunches, chest, stretched forepaws, nemes head & swept wings)
    def add_baroque_sphinx(sc_, s_sx, t_sx, yg_):
        ux, uz = OR_U
        vx, vz = OR_V
        def lp(ls, lt):
            p = st_w(s_sx + ls, t_sx + lt)
            return (p[0], p[1])
        # 1. Stepped moulded sandstone pedestal plinth with overhanging cap & base (buried deep & flush on terrain)
        # Cycle 7 Fix #1: deeper burst skirt + flush ground apron eliminates peeking plinth tab behind sphinx pedestal
        st_box(sc_, s_sx - 1.10, s_sx + 1.10, t_sx - 1.86, t_sx + 1.86, yg_ - 1.35, yg_ - 0.02, "KS010_SandstoneWarmDE", skip_top=True, skip_bottom=True)
        st_box(sc_, s_sx - 0.98, s_sx + 0.98, t_sx - 1.72, t_sx + 1.72, yg_ - 0.50, yg_ + 0.22, "KS010_SandstoneWarmDE", top_mat="KS010_SandstoneDE", skip_top=False)
        st_box(sc_, s_sx - 0.82, s_sx + 0.82, t_sx - 1.56, t_sx + 1.56, yg_ + 0.22, yg_ + 0.86, "KS010_SandstoneDE", top_mat="KS010_LightStoneDE", skip_top=False)
        st_box(sc_, s_sx - 0.92, s_sx + 0.92, t_sx - 1.62, t_sx + 1.62, yg_ + 0.80, yg_ + 0.96, "KS010_LightStoneDE", top_mat="KS010_LightStoneDE", skip_top=False)
        # Carved plinth relief inset frames on long flanks (palace-aligned st_box; was misaligned world box tab)
        for sgn_f in (-1.0, 1.0):
            s_fr = s_sx + sgn_f * 0.835
            st_box(sc_, s_fr - 0.045, s_fr + 0.045, t_sx - 1.12, t_sx + 1.12, yg_ + 0.38, yg_ + 0.70, "KS010_SandstoneWarmDE", skip_top=True)
        y0 = yg_ + 0.96
        # Sphinx local frame: body length along +v (facing Karlswiese +t, out toward viewer)
        # 2. Recumbent lion haunches (rear at t=-0.85): rounded sculpted rump cylinder across s + sloping thigh
        p_rear = lp(0.0, -0.78)
        cyl_3d(sc_, (p_rear[0] - 0.06, y0 + 0.34, p_rear[1]), (p_rear[0] + 0.06, y0 + 0.34, p_rear[1]), 0.40, 0.38, "KS010_LightStoneDE", segs=8, cap_top=True, cap_bottom=True, smooth=True)
        # Tapered tail curling around rear haunch on right flank
        p_t0 = lp(0.30, -1.12); p_t1 = lp(0.48, -0.65); p_t2 = lp(0.42, -0.10)
        cyl_3d(sc_, (p_t0[0], y0 + 0.28, p_t0[1]), (p_t1[0], y0 + 0.34, p_t1[1]), 0.085, 0.075, "KS010_LightStoneDE", segs=5, cap_top=True)
        cyl_3d(sc_, (p_t1[0], y0 + 0.34, p_t1[1]), (p_t2[0], y0 + 0.48, p_t2[1]), 0.075, 0.055, "KS010_LightStoneDE", segs=5, cap_top=True)
        # 3. Sculpted lion torso / back rising from haunch (slightly narrowed waist then broad chest)
        torso_pts = [
            (0.0, -0.72, 0.46, 0.34), (0.0, -0.38, 0.44, 0.36), (0.0, 0.05, 0.46, 0.38),
            (0.0, 0.42, 0.42, 0.40), (0.0, 0.70, 0.44, 0.36),
        ]
        prev_r = None
        for (ls, lt, hw_t, hh_t) in torso_pts:
            cx_t, cz_t = lp(ls, lt)
            cur_r = (cx_t, cz_t, hw_t, hh_t)
            if prev_r is not None:
                # 6-sided solid sculpted torso frustum between stations
                px0, pz0, w0, h0 = prev_r
                px1, pz1, w1, h1 = cur_r
                # ring 6 verts around local (u, y) plane
                def ring6(cx_r, pz_r, yy_c, w_r, h_r):
                    # bottom-left, mid-left, top-left, top-right, mid-right, bottom-right in (u, up)
                    return [
                        (cx_r - w_r * ux, yy_c - h_r * 0.55, pz_r - w_r * uz),
                        (cx_r - w_r * 1.02 * ux, yy_c + h_r * 0.25, pz_r - w_r * 1.02 * uz),
                        (cx_r - w_r * 0.48 * ux, yy_c + h_r * 1.00, pz_r - w_r * 0.48 * uz),
                        (cx_r + w_r * 0.48 * ux, yy_c + h_r * 1.00, pz_r + w_r * 0.48 * uz),
                        (cx_r + w_r * 1.02 * ux, yy_c + h_r * 0.25, pz_r + w_r * 1.02 * uz),
                        (cx_r + w_r * ux, yy_c - h_r * 0.55, pz_r + w_r * uz),
                    ]
                rA = ring6(px0, pz0, y0, w0, h0)
                rB = ring6(px1, pz1, y0, w1, h1)
                for kk in range(6):
                    kj = (kk + 1) % 6
                    p0, p1, p2, p3 = rA[kk], rA[kj], rB[kj], rB[kk]
                    mx = 0.25 * (p0[0] + p1[0] + p2[0] + p3[0]) - 0.5 * (px0 + px1)
                    my = 0.25 * (p0[1] + p1[1] + p2[1] + p3[1]) - (y0 + 0.15)
                    mz = 0.25 * (p0[2] + p1[2] + p2[2] + p3[2]) - 0.5 * (pz0 + pz1)
                    quad_w(sc_, p0, p1, p2, p3, "KS010_LightStoneDE", out_w=(mx, my, mz), smooth=True)
            prev_r = cur_r
        # 4. Two extended straight forelegs reaching forward (+t) with sculpted paws
        for side_s in (-0.24, 0.24):
            p0 = lp(side_s, 0.58); p1 = lp(side_s, 1.16); p2 = lp(side_s, 1.42)
            cyl_3d(sc_, (p0[0], y0 + 0.16, p0[1]), (p1[0], y0 + 0.13, p1[1]), 0.135, 0.105, "KS010_LightStoneDE", segs=6, cap_top=True, smooth=True)
            cyl_3d(sc_, (p1[0], y0 + 0.13, p1[1]), (p2[0], y0 + 0.12, p2[1]), 0.105, 0.12, "KS010_LightStoneDE", segs=6, cap_top=True, smooth=True)
            # Paw block with 3 subtle toe grooves
            pp = lp(side_s, 1.50)
            box_w(sc_, pp[0] - 0.13, pp[0] + 0.13, pp[1] - 0.12, pp[1] + 0.13, y0 + 0.01, y0 + 0.21, "KS010_LightStoneDE")
        # 5. Sculpted chest ruff / carved wing tops sweeping back along upper flanks
        for side_s in (-1.0, 1.0):
            # Folded raised wing plate sweeping from shoulder back toward haunch
            w_b0 = lp(side_s * 0.42, 0.42); w_b1 = lp(side_s * 0.50, -0.30); w_t0 = lp(side_s * 0.47, 0.35); w_t1 = lp(side_s * 0.56, -0.45)
            quad_w(sc_, (w_b0[0], y0 + 0.56, w_b0[1]), (w_b1[0], y0 + 0.58, w_b1[1]),
                   (w_t1[0], y0 + 0.98, w_t1[1]), (w_t0[0], y0 + 0.96, w_t0[1]), "KS010_LightStoneDE",
                   out_w=(side_s * ux, 0.35, side_s * uz))
            quad_w(sc_, (w_b0[0], y0 + 0.56, w_b0[1]), (w_t0[0], y0 + 0.96, w_t0[1]),
                   (w_t1[0], y0 + 0.98, w_t1[1]), (w_b1[0], y0 + 0.58, w_b1[1]), "KS010_LightStoneDE",
                   out_w=(-side_s * ux, 0.35, -side_s * uz))
        # 6. Sphinx head + Egyptian-Baroque nemes headdress rising proud above chest (t~0.64, y0+1.05)
        p_nk = lp(0.0, 0.56); p_hd = lp(0.0, 0.68)
        cyl_3d(sc_, (p_nk[0], y0 + 0.62, p_nk[1]), (p_hd[0], y0 + 0.92, p_hd[1]), 0.26, 0.23, "KS010_LightStoneDE", segs=7, cap_top=False, smooth=True)
        # Nemes / mane collar hood wider at sides, tapering up
        cyl_3d(sc_, (p_hd[0], y0 + 0.78, p_hd[1]), (p_hd[0], y0 + 1.28, p_hd[1]), 0.34, 0.29, "KS010_LightStoneDE", segs=7, cap_top=True, smooth=True)
        # Projecting carved face mask toward +v (t) with brow & chin
        p_fc = lp(0.0, 0.91)
        box_w(sc_, p_fc[0] - 0.17, p_fc[0] + 0.17, p_fc[1] - 0.11, p_fc[1] + 0.10, y0 + 1.03, y0 + 1.24, "KS010_SandstoneDarkDE")
        # Uraeus brow crest + small sun disk at crown of nemes
        p_cr = lp(0.0, 0.68)
        cyl_3d(sc_, (p_cr[0], y0 + 1.28, p_cr[1]), (p_cr[0], y0 + 1.42, p_cr[1]), 0.17, 0.10, "KS010_LightStoneDE", segs=6, cap_top=True, smooth=True)
        # Flanking lion ears
        for es in (-1.0, 1.0):
            pe = lp(es * 0.20, 0.64)
            box_w(sc_, pe[0] - 0.06, pe[0] + 0.06, pe[1] - 0.06, pe[1] + 0.06, y0 + 1.16, y0 + 1.34, "KS010_LightStoneDE")

    for s_sx in (s_c - hw_st - 2.42, s_c + hw_st + 2.42):
        psx = st_w(s_sx, 21.5)
        yg = sc.ground_y(psx[0], psx[1])
        add_baroque_sphinx(sc, s_sx, 21.5, yg)

    # --- 3. Marmorbad (5-vertex OSM polygon 00xbBn, ctr 6819.4,-6465.3, h=15.56m) ---
    mb_poly = [
        (6806.7, -6462.6), (6809.5, -6461.0), (6821.0, -6454.6),
        (6829.2, -6469.0), (6814.9, -6477.0),
    ]
    bh_mb = sc.add_building(mb_poly, floors=2, floor_h=5.15, roof="hip", roof_mat="roof_slate_de",
                            wall_mat="KS010_OchreWallDE", plinth_h=1.25, mask=False, collider=True, name="marmorbad")
    bh_mb.flush_faces()
    y_mb_bot = bh_mb.plinth_top_y  # ~140.49
    y_mb_eave = bh_mb.eave_y       # ~150.79
    # Clean ochre wall panels + bespoke classical arched windows, pilasters & stringcourses on ALL 5 sides
    mb_face_bays = {0: [0.5], 1: [3.9, 9.2], 2: [3.3, 12.9], 3: [3.6, 8.2, 12.8], 4: [3.6, 8.2, 12.8]}
    for fi in range(5):
        fr = bh_mb.faces[str(fi)]
        Lf = fr["L"]
        # Clean ochre wall panel overlay so nothing clashes with generic windows
        face_quad(sc, fr, 0.0, Lf, y_mb_bot - 0.05, y_mb_eave + 0.05, 0.025, "KS010_OchreWallDE")
        # Horizontal sandstone rustication/stringcourse bands & top cornice
        face_box(sc, fr, 0.0, Lf, -0.04, 0.20, y_mb_bot - 0.05, y_mb_bot + 0.30, "KS010_SandstoneDE", skip_top=False)
        face_box(sc, fr, 0.0, Lf, -0.04, 0.16, y_mb_bot + 5.05, y_mb_bot + 5.34, "KS010_SandstoneDE", skip_top=False)
        face_box(sc, fr, 0.0, Lf, -0.06, 0.34, y_mb_eave - 0.42, y_mb_eave + 0.12, "KS010_SandstoneDE", skip_top=False)
        # Corner pilaster strips on each face
        for uc_p in (0.38, Lf - 0.38):
            face_box(sc, fr, uc_p - 0.26, uc_p + 0.26, -0.03, 0.20, y_mb_bot + 0.30, y_mb_eave - 0.42, "KS010_SandstoneDE", skip_top=False)
        # Bespoke classical round-arched windows on both storeys
        for uc in mb_face_bays[fi]:
            face_arched_window(sc, fr, uc, 141.95, 145.55, w=1.46, arch_h=0.52, surround=0.18, has_pediment=True)
            face_arched_window(sc, fr, uc, 146.70, 149.95, w=1.42, arch_h=0.48, surround=0.18, has_pediment=True)
        # Circular classical medallions in frieze above upper windows
        if Lf > 10.0:
            face_medallion(sc, fr, Lf * 0.5, y_mb_bot + 4.95, r=0.30, d=0.12)
        # Subtle apron relief panels under ground windows
        for uc in mb_face_bays[fi]:
            face_box(sc, fr, uc - 0.62, uc + 0.62, 0.02, 0.12, 141.25, 141.78, "KS010_SandstoneWarmDE", skip_top=False)
    # Marmorbad sculpted classical portal on main SE facade (face 2, L=16.57)
    fr_mb2 = bh_mb.faces["2"]
    face_portal(sc, fr_mb2, fr_mb2["L"] * 0.5, y_mb_bot + 0.05, height=3.55, width=2.15,
                mat_frame="KS010_SandstoneDE", mat_light="KS010_LightStoneDE",
                mat_door="KS010_WindowGlassDE", mat_accent="KS010_BronzeGreenDE")
    # Marmorbad classical slate pyramid roof seated at true eave_y, 4 ribs, octagonal lantern & finial
    mb_c = (6816.26, -6464.84)
    y_mb_base = y_mb_eave + 0.05  # ~150.84
    box_w(sc, mb_c[0] - 7.6, mb_c[0] + 7.6, mb_c[1] - 7.6, mb_c[1] + 7.6, y_mb_base - 0.28, y_mb_base + 0.16, "KS010_SandstoneDE")
    # Octagonal 8-sided slate pyramid transitioning from pentagon body up to lantern
    cyl_3d(sc, (mb_c[0], y_mb_base + 0.05, mb_c[1]), (mb_c[0], y_mb_base + 3.25, mb_c[1]), 8.6, 1.85, "KS010_SlateDarkDE", segs=8, cap_top=False)
    # 5 projecting sandstone hip ribs matching the 5-sided footprint angles up to lantern
    for rib_i in range(5):
        ang_r = -0.32 + rib_i * (2.0 * math.pi / 5.0)
        bx0, bz0 = mb_c[0] + math.cos(ang_r) * 8.55, mb_c[1] + math.sin(ang_r) * 8.55
        bx1, bz1 = mb_c[0] + math.cos(ang_r) * 1.9, mb_c[1] + math.sin(ang_r) * 1.9
        cyl_3d(sc, (bx0, y_mb_base + 0.12, bz0), (bx1, y_mb_base + 3.20, bz1), 0.20, 0.14, "KS010_SandstoneDE", segs=6, cap_top=True)
    # octagonal lantern with base cornice, ribbed drum, glass windows & slate dome finial
    cyl_3d(sc, (mb_c[0], y_mb_base + 2.85, mb_c[1]), (mb_c[0], y_mb_base + 3.25, mb_c[1]), 2.05, 2.05, "KS010_SandstoneDE", segs=8, cap_top=True)
    cyl_3d(sc, (mb_c[0], y_mb_base + 3.20, mb_c[1]), (mb_c[0], y_mb_base + 5.10, mb_c[1]), 1.78, 1.68, "KS010_LightStoneDE", segs=8, cap_top=True)
    for k in range(8):
        ang = 2.0 * math.pi * k / 8.0
        lx = mb_c[0] + math.cos(ang) * 1.82
        lz = mb_c[1] + math.sin(ang) * 1.82
        box_w(sc, lx - 0.14, lx + 0.14, lz - 0.14, lz + 0.14, y_mb_base + 3.20, y_mb_base + 5.10, "KS010_SandstoneDE")
        # lantern window recess
        lx2 = mb_c[0] + math.cos(ang + 0.3927) * 1.77
        lz2 = mb_c[1] + math.sin(ang + 0.3927) * 1.77
        box_w(sc, lx2 - 0.22, lx2 + 0.22, lz2 - 0.06, lz2 + 0.06, y_mb_base + 3.55, y_mb_base + 4.70, "KS010_WindowGlassDE")
    cyl_3d(sc, (mb_c[0], y_mb_base + 5.05, mb_c[1]), (mb_c[0], y_mb_base + 5.30, mb_c[1]), 1.98, 1.98, "KS010_SandstoneDE", segs=8, cap_top=True)
    cyl_3d(sc, (mb_c[0], y_mb_base + 5.25, mb_c[1]), (mb_c[0], y_mb_base + 6.75, mb_c[1]), 1.90, 0.34, "KS010_SlateDarkDE", segs=8, cap_top=False)
    cyl_3d(sc, (mb_c[0], y_mb_base + 6.65, mb_c[1]), (mb_c[0], y_mb_base + 7.75, mb_c[1]), 0.22, 0.04, "KS010_GoldDE", segs=6, cap_top=True)

    # Marmorbad front colonnaded portico aligned EXACTLY to face 2 outward normal (fr_mb2)
    fr_dir = (fr_mb2["nx"], fr_mb2["nz"])
    perp_dir = (-fr_dir[1], fr_dir[0])  # along face tangent
    u_mid_g = fr_mb2["L"] * 0.5
    col_xz = []
    for side_u in (-2.1, -1.05, 0.0, 1.05, 2.1):
        cx, _, cz = face_pt(fr_mb2, u_mid_g + side_u, 0.0, 3.55)
        col_xz.append((cx, cz))
        yg = sc.ground_y(cx, cz)
        box_w(sc, cx - 0.44, cx + 0.44, cz - 0.44, cz + 0.44, yg - 0.3, yg + 0.52, "KS010_SandstoneDE")
        box_w(sc, cx - 0.36, cx + 0.36, cz - 0.36, cz + 0.36, yg + 0.52, yg + 0.72, "KS010_LightStoneDE")
        cyl_3d(sc, (cx, yg + 0.70, cz), (cx, yg + 4.95, cz), 0.36, 0.30, "KS010_LightStoneDE", segs=10, cap_top=True)
        box_w(sc, cx - 0.46, cx + 0.46, cz - 0.46, cz + 0.46, yg + 4.95, yg + 5.28, "KS010_SandstoneDE")
    # Portico entablature, cornice & proper triangular pediment glued to face 2
    y_ent = 144.45
    ex, _, ez = face_pt(fr_mb2, u_mid_g, 0.0, 2.45)
    # Entablature beam spanning u from u_mid_g-2.75..+2.75, depth d from 0.15..4.45
    for (ua, ub, da, db, ya, yb, mt) in (
        (u_mid_g - 2.70, u_mid_g + 2.70, 0.10, 4.35, y_ent, y_ent + 0.78, "KS010_SandstoneDE"),
        (u_mid_g - 2.88, u_mid_g + 2.88, 0.05, 4.55, y_ent + 0.72, y_ent + 0.96, "KS010_LightStoneDE"),
    ):
        face_box(sc, fr_mb2, ua, ub, da, db, ya, yb, mt, skip_top=False)
    # Triangular pediment (gable front-facing along fr_dir, glued at wall d=0.15..4.45)
    d_f = 4.45
    d_b = 0.15
    p_FL = face_pt(fr_mb2, u_mid_g - 2.85, y_ent + 0.96, d_f)
    p_FR = face_pt(fr_mb2, u_mid_g + 2.85, y_ent + 0.96, d_f)
    p_FT = face_pt(fr_mb2, u_mid_g, y_ent + 2.42, d_f)
    p_BL = face_pt(fr_mb2, u_mid_g - 2.85, y_ent + 0.96, d_b)
    p_BR = face_pt(fr_mb2, u_mid_g + 2.85, y_ent + 0.96, d_b)
    p_BT = face_pt(fr_mb2, u_mid_g, y_ent + 2.42, d_b)
    out_f = (fr_dir[0], 0.0, fr_dir[1])
    tri_w(sc, p_FL, p_FR, p_FT, "KS010_OchreLightDE", out_w=out_f)
    tri_w(sc, p_BL, p_BR, p_BT, "KS010_OchreLightDE", out_w=(-out_f[0], 0.0, -out_f[2]))
    quad_w(sc, p_FL, p_FT, p_BT, p_BL, "KS010_SlateDarkDE", out_w=(-perp_dir[0], 0.5, -perp_dir[1]))
    quad_w(sc, p_FR, p_BR, p_BT, p_FT, "KS010_SlateDarkDE", out_w=(perp_dir[0], 0.5, perp_dir[1]))
    # Sandstone raking cornice beams along both pediment slopes
    cyl_3d(sc, p_FL, p_FT, 0.16, 0.16, "KS010_SandstoneDE", segs=6, cap_top=True)
    cyl_3d(sc, p_FR, p_FT, 0.16, 0.16, "KS010_SandstoneDE", segs=6, cap_top=True)
    # Tympanum medallion & gilded rosette
    pm_p = face_pt(fr_mb2, u_mid_g, y_ent + 1.52, d_f + 0.02)
    cyl_3d(sc, pm_p, (pm_p[0] + fr_dir[0] * 0.14, pm_p[1], pm_p[2] + fr_dir[1] * 0.14), 0.44, 0.44, "KS010_SandstoneDE", segs=10, cap_top=True)
    cyl_3d(sc, (pm_p[0] + fr_dir[0] * 0.14, pm_p[1], pm_p[2] + fr_dir[1] * 0.14),
           (pm_p[0] + fr_dir[0] * 0.24, pm_p[1], pm_p[2] + fr_dir[1] * 0.24), 0.25, 0.25, "KS010_GoldDE", segs=8, cap_top=True)
    # Portico stone entrance steps & cheek blocks descending toward garden
    yg_st = sc.ground_y(face_pt(fr_mb2, u_mid_g, 0.0, 4.8)[0], face_pt(fr_mb2, u_mid_g, 0.0, 4.8)[2])
    for k in range(3):
        da = 3.15 + k * 0.42
        db = da + 0.46
        yt_s = y_mb_bot - k * 0.22
        face_box(sc, fr_mb2, u_mid_g - 2.55 + k * 0.15, u_mid_g + 2.55 - k * 0.15, da, db, yg_st - 0.6, yt_s, "KS010_LightStoneDE", skip_top=False)

    # --- 4. SW Kuechengraben basin: quay retaining walls (NO opaque water ribbon — live Sierra Water Engine!) ---
    # Low terrain basin at x 6890..6990, z -6520..-6468 (ground ~137.55m). Live water engine renders basin water!
    # Sandstone quay retaining walls along north & west edges of SW basin
    box_w(sc, 6887.0, 6994.0, -6468.5, -6466.8, 137.2, 139.35, "KS010_SandstoneWarmDE", skip_bottom=True)
    box_w(sc, 6887.0, 6888.8, -6519.0, -6467.0, 137.2, 139.35, "KS010_SandstoneWarmDE", skip_bottom=True)
    box_w(sc, 6886.8, 6994.2, -6468.8, -6466.5, 139.35, 139.65, "KS010_SandstoneDE", skip_bottom=True)

    # Small LoD2 shed 00xbBK in SW bank (bespoke lean building with KS010 mats -> saves ~0.35 MiB PBR textures)
    shed_poly = [(6884.7, -6519.5), (6889.8, -6517.0), (6884.4, -6511.5), (6879.2, -6514.4)]
    bh_s = sc.add_building(shed_poly, floors=1, floor_h=3.0, roof="gable", roof_mat="KS010_SlateDarkDE",
                           wall_mat="KS010_SandstoneWarmDE", plinth_h=0.45, mask=False, collider=True, name="b_00xbBK_shed")
    bh_s.flush_faces()

    # --- Props, trees & furniture ---
    # Trees framing terrace flanks & Marmorbad (Cycle 5: denser beech/linden/oak bosquet frame)
    tree_pts = [
        (6842.0, -6440.5, "linden", 1.05), (6837.5, -6435.0, "oak", 1.0),
        (6957.0, -6398.0, "linden", 1.0), (6964.0, -6403.5, "linden", 0.95),
        (6808.0, -6447.0, "oak", 0.95), (6833.0, -6445.0, "linden", 1.0),
        (6872.0, -6502.0, "linden", 0.95), (6974.0, -6496.0, "linden", 0.95),
        (6944.0, -6412.0, "linden", 0.95), (6856.0, -6427.0, "oak", 1.0),
        (6986.0, -6432.0, "linden", 0.95), (6982.0, -6402.0, "oak", 0.95),
        (6860.0, -6502.0, "oak", 0.95),
    ]
    for (tx, tz, sp, scl) in tree_pts:
        safe_tree(sc, tx, tz, sp, scl)
    # Benches on terrace (seated flush on terrace top 139.42, not ground below) & by Marmorbad
    add_garden_bench_st(sc, -28.0, 9.4, length=1.72, face_sign=1.0, base_y=y_terr)
    add_garden_bench_st(sc, 22.0, 9.4, length=1.72, face_sign=1.0, base_y=y_terr)
    add_garden_bench_st(sc, -48.0, 9.4, length=1.72, face_sign=1.0, base_y=y_terr)
    add_garden_bench_st(sc, 40.0, 9.4, length=1.72, face_sign=1.0, base_y=y_terr)
    safe_bench(sc, 6807.5, -6469.0, yaw=math.radians(-20))
    # Cycle 7 Fix #1: modern red/white road bollards removed from the Baroque palace stair approach
    # (historic terrace steps are now completely clear of modern street traffic bollards).
    # Cycle 7 Fix #4: historic cast-iron & timber park benches paired along the relocated t=27.5 lower garden lamp walk
    for (s_bn, t_bn) in ((-50.5, 28.8), (-29.5, 28.8), (18.0, 28.8), (38.0, 28.8)):
        add_garden_bench_st(sc, s_bn, t_bn, length=1.72, face_sign=-1.0)
    # Lamps along lower garden walks clear of Baroque stair cheeks/balustrade (Cycle 6 relocation)
    try:
        sc.add_lamp_row([st_w(-54.0, 27.5), st_w(-26.0, 27.5)], spacing=28.0, style="de_galv_led")
        sc.add_lamp_row([st_w(14.0, 27.5), st_w(42.0, 27.5)], spacing=28.0, style="de_galv_led")
    except Exception as exc:
        print("  [lamp skipped]", exc)

    glb_path = os.path.join(LANDMARK_OUT, f"{name}.glb")
    manifest_path = os.path.join(EXPORTS_DIR, f"{name}_manifest.json")
    ok, rep = sc.build_and_verify(glb_path, max_mib=3.45, out_manifest_json=manifest_path, raise_on_fail=False)
    print(f"[{name}] ok={ok} size={rep.get('size_mib')} tris={rep.get('tris')} road_hits={rep.get('road_hits')} lev={rep.get('max_levitation')} errs={rep.get('errors')[:4]}")

    extra_masks = [
        {"minX": 6834.0, "maxX": 6977.0, "minZ": -6497.0, "maxZ": -6402.0},  # Orangerie + terrace back
        {"minX": 6804.0, "maxX": 6833.0, "minZ": -6481.0, "maxZ": -6452.0},  # Marmorbad
        {"minX": 6885.0, "maxX": 6994.0, "minZ": -6519.0, "maxZ": -6465.0},  # SW Kuechengraben quay/shed
    ]
    return {"scene": sc, "id": name, "name": "KS-010 Orangerie Palace, Marmorbad & Kuechengraben", "glb": glb_path, "report": rep, "extra_masks": extra_masks}


# ---------------------------------------------------------------------------
# Block B: Karlswiese formal park + Kuechenpavillon
# ---------------------------------------------------------------------------

def build_block_b(gt):
    name = "ks010_karlswiese_park"
    sc = MapScene(name=name, tiles=gt["sector"]["tiles"], anchor_xz=(6900.0, -6260.0), radius=250.0)
    register_ks010_mats(sc)
    print(f"[{name}] anchor_y={sc.anchor_y}")

    # --- 1. Kuechenpavillon (5-vertex OSM polygon 00xbBB, ctr 6966.4,-6383.8) ---
    kp_poly = [
        (6956.2, -6377.6), (6966.3, -6371.9), (6970.4, -6369.6),
        (6978.6, -6384.0), (6964.4, -6392.0),
    ]
    bh_kp = sc.add_building(kp_poly, floors=2, floor_h=5.90, roof="hip", roof_mat="roof_slate_de",
                            wall_mat="KS010_OchreWallDE", plinth_h=1.20, mask=False, collider=True, name="kuechenpavillon")
    bh_kp.flush_faces()
    y_kp_bot = bh_kp.plinth_top_y  # ~140.24
    y_kp_eave = bh_kp.eave_y       # ~152.04
    # Clean ochre wall panels + bespoke classical arched windows, pilasters & stringcourses on ALL 5 sides
    kp_face_bays = {0: [3.1, 8.5], 1: [2.35], 2: [3.3, 12.9], 3: [3.6, 8.2, 12.7], 4: [3.3, 12.9]}
    for fi in range(5):
        fr = bh_kp.faces[str(fi)]
        Lf = fr["L"]
        face_quad(sc, fr, 0.0, Lf, y_kp_bot - 0.05, y_kp_eave + 0.05, 0.025, "KS010_OchreWallDE")
        face_box(sc, fr, 0.0, Lf, -0.04, 0.20, y_kp_bot - 0.05, y_kp_bot + 0.30, "KS010_SandstoneDE", skip_top=False)
        face_box(sc, fr, 0.0, Lf, -0.04, 0.16, y_kp_bot + 5.72, y_kp_bot + 6.02, "KS010_SandstoneDE", skip_top=False)
        face_box(sc, fr, 0.0, Lf, -0.06, 0.34, y_kp_eave - 0.42, y_kp_eave + 0.12, "KS010_SandstoneDE", skip_top=False)
        for uc_p in (0.38, Lf - 0.38):
            face_box(sc, fr, uc_p - 0.26, uc_p + 0.26, -0.03, 0.20, y_kp_bot + 0.30, y_kp_eave - 0.42, "KS010_SandstoneDE", skip_top=False)
        for uc in kp_face_bays[fi]:
            w_w = 1.28 if Lf < 6.0 else 1.46
            face_arched_window(sc, fr, uc, 141.72, 145.40, w=w_w, arch_h=0.50, surround=0.18, has_pediment=True)
            face_arched_window(sc, fr, uc, 147.45, 150.85, w=w_w, arch_h=0.48, surround=0.18, has_pediment=True)
        if Lf > 10.0:
            face_medallion(sc, fr, Lf * 0.5, y_kp_bot + 5.60, r=0.32, d=0.12)
        for uc in kp_face_bays[fi]:
            face_box(sc, fr, uc - 0.62, uc + 0.62, 0.02, 0.12, 141.02, 141.55, "KS010_SandstoneWarmDE", skip_top=False)
    # Kuechenpavillon sculpted classical portal on SW face 4 (toward Karlswiese)
    fr_kp4 = bh_kp.faces["4"]
    face_portal(sc, fr_kp4, fr_kp4["L"] * 0.5, y_kp_bot + 0.05, height=3.55, width=2.10,
                mat_frame="KS010_SandstoneDE", mat_light="KS010_LightStoneDE",
                mat_door="KS010_WindowGlassDE", mat_accent="KS010_BronzeGreenDE")
    # Kuechenpavillon octagonal slate cupola, 8 ribs, louvers, lantern & finial seated on true eave_y
    kp_c = (6967.18, -6379.02)
    y_kp = y_kp_eave + 0.05  # ~152.09
    box_w(sc, kp_c[0] - 6.4, kp_c[0] + 6.4, kp_c[1] - 6.4, kp_c[1] + 6.4, y_kp - 0.32, y_kp + 0.18, "KS010_SandstoneDE")
    # Octagonal slate roof cupola with 8 projecting hip ribs
    cyl_3d(sc, (kp_c[0], y_kp + 0.05, kp_c[1]), (kp_c[0], y_kp + 2.05, kp_c[1]), 7.2, 2.05, "KS010_SlateDarkDE", segs=8, cap_top=False)
    for rib_i in range(8):
        ang_r = rib_i * (2.0 * math.pi / 8.0) + 0.3927
        bx0, bz0 = kp_c[0] + math.cos(ang_r) * 7.15, kp_c[1] + math.sin(ang_r) * 7.15
        bx1, bz1 = kp_c[0] + math.cos(ang_r) * 2.08, kp_c[1] + math.sin(ang_r) * 2.08
        cyl_3d(sc, (bx0, y_kp + 0.10, bz0), (bx1, y_kp + 2.02, bz1), 0.18, 0.13, "KS010_SandstoneDE", segs=6, cap_top=True)
    # Octagonal lantern drum with stone pilasters & louvered ventilation slats
    cyl_3d(sc, (kp_c[0], y_kp + 1.85, kp_c[1]), (kp_c[0], y_kp + 2.15, kp_c[1]), 2.25, 2.25, "KS010_SandstoneDE", segs=8, cap_top=True)
    cyl_3d(sc, (kp_c[0], y_kp + 2.15, kp_c[1]), (kp_c[0], y_kp + 4.05, kp_c[1]), 1.85, 1.82, "KS010_LightStoneDE", segs=8, cap_top=True)
    for k in range(8):
        ang = 2.0 * math.pi * k / 8.0
        # corner pilasters
        lx = kp_c[0] + math.cos(ang) * 1.88
        lz = kp_c[1] + math.sin(ang) * 1.88
        box_w(sc, lx - 0.13, lx + 0.13, lz - 0.13, lz + 0.13, y_kp + 2.15, y_kp + 4.05, "KS010_SandstoneDE")
        # louvered vent between pilasters (4 horizontal slats facing radially)
        ang_m = ang + 0.3927
        lx_m = kp_c[0] + math.cos(ang_m) * 1.85
        lz_m = kp_c[1] + math.sin(ang_m) * 1.85
        box_w(sc, lx_m - 0.34, lx_m + 0.34, lz_m - 0.16, lz_m + 0.16, y_kp + 2.42, y_kp + 3.78, "KS010_SlateDarkDE")
        for lv in range(4):
            y_lv = y_kp + 2.58 + lv * 0.29
            box_w(sc, lx_m - 0.42, lx_m + 0.42, lz_m - 0.24, lz_m + 0.24, y_lv, y_lv + 0.11, "KS010_SandstoneWarmDE")
    # Lantern cornice, 8-ribbed slate cupola dome & gilded finial spike
    cyl_3d(sc, (kp_c[0], y_kp + 4.02, kp_c[1]), (kp_c[0], y_kp + 4.30, kp_c[1]), 2.18, 2.18, "KS010_SandstoneDE", segs=8, cap_top=True)
    cyl_3d(sc, (kp_c[0], y_kp + 4.25, kp_c[1]), (kp_c[0], y_kp + 5.55, kp_c[1]), 2.08, 0.34, "KS010_SlateDarkDE", segs=8, cap_top=False)
    for rib_i in range(8):
        ang_r = rib_i * (2.0 * math.pi / 8.0)
        bx0, bz0 = kp_c[0] + math.cos(ang_r) * 2.06, kp_c[1] + math.sin(ang_r) * 2.06
        bx1, bz1 = kp_c[0] + math.cos(ang_r) * 0.36, kp_c[1] + math.sin(ang_r) * 0.36
        cyl_3d(sc, (bx0, y_kp + 4.28, bz0), (bx1, y_kp + 5.54, bz1), 0.09, 0.05, "KS010_SandstoneDE", segs=5, cap_top=True)
    cyl_3d(sc, (kp_c[0], y_kp + 5.48, kp_c[1]), (kp_c[0], y_kp + 6.65, kp_c[1]), 0.22, 0.04, "KS010_GoldDE", segs=6, cap_top=True)
    # Stone entrance steps descending from portal on face 4 toward Karlswiese
    yg_kp = sc.ground_y(*face_pt(fr_kp4, fr_kp4["L"] * 0.5, 0.0, 4.2)[::2])
    for k in range(3):
        da = 2.9 + k * 0.42
        db = da + 0.46
        yt_s = y_kp_bot - k * 0.22
        face_box(sc, fr_kp4, fr_kp4["L"] * 0.5 - 2.45 + k * 0.15, fr_kp4["L"] * 0.5 + 2.45 - k * 0.15, da, db, yg_kp - 0.5, yt_s, "KS010_LightStoneDE", skip_top=False)

    # --- 2. Karlswiese formal gravel paths & central round fountain ---
    def clip_b(x, z):
        return 6802.0 <= x <= 6994.0 and -6436.0 <= z <= -6103.0

    # Central park axis along v (s=-5.4 aligned with Orangerie central pavilion)
    axis_pts = []
    for t in range(18, 175, 6):
        wx, wz = st_w(-5.4, t)
        if clip_b(wx, wz):
            axis_pts.append((wx, wz))
    if len(axis_pts) >= 2:
        add_ground_strip(sc, axis_pts, 5.2, "KS010_GravelDE")

    # Cross paths and diagonal Baroque allée walks
    for t_cross in (48, 86, 124):
        row_pts = []
        for s in range(-70, 75, 6):
            wx, wz = st_w(s, t_cross)
            if clip_b(wx, wz):
                row_pts.append((wx, wz))
        if len(row_pts) >= 2:
            add_ground_strip(sc, row_pts, 3.4, "KS010_GravelDE")
    for (s_a, t_a, s_b, t_b) in ((-46.0, 34.0, -14.0, 72.0), (33.0, 34.0, 2.0, 72.0)):
        diag_pts = [st_w(s_a + (s_b - s_a) * k / 8.0, t_a + (t_b - t_a) * k / 8.0) for k in range(9)]
        diag_pts = [p for p in diag_pts if clip_b(*p) and not sc.is_asphalt(*p)]
        if len(diag_pts) >= 2:
            add_ground_strip(sc, diag_pts, 2.3, "KS010_ParterreSandDE")

    # Parterre compartment perimeter paths (warm sandstone gravel walks)
    for s_edge in (-58, -28, 17, 47):
        pts_e = []
        for t in range(30, 145, 6):
            wx, wz = st_w(s_edge, t)
            if clip_b(wx, wz):
                pts_e.append((wx, wz))
        if len(pts_e) >= 2:
            add_ground_strip(sc, pts_e, 2.1, "KS010_ParterreSandDE")
    for t_edge in (32, 70, 102, 140):
        pts_t = []
        for s in range(-60, 60, 6):
            wx, wz = st_w(s, t_edge)
            if clip_b(wx, wz):
                pts_t.append((wx, wz))
        if len(pts_t) >= 2:
            add_ground_strip(sc, pts_t, 2.1, "KS010_ParterreSandDE")

    # --- 2b. Four complete formal broderie parterre beds with outer boxwood borders ---
    # All 4 beds fit inside the sector x>=6803 and inside the formal compartment grid between paths:
    #   Band A (t 51.0..67.6 between cross-walks t=48 & t=70) and Band D (t 104.4..121.0 between t=102 & t=124).
    parterre_beds = [
        (-54.0, -31.5, 51.0, 67.6),   # SW-N bed (west of axis)
        (21.0, 43.5, 51.0, 67.6),     # SE-N bed (east of axis)
        (-45.5, -24.5, 104.4, 121.0), # SW-S bed (shifted east to stay inside x>=6803)
        (21.0, 43.5, 104.4, 121.0),   # SE-S bed
    ]
    for bi, (s0, s1, t0, t1) in enumerate(parterre_beds):
        sc_m, tc_m = 0.5 * (s0 + s1), 0.5 * (t0 + t1)
        hs, ht = 0.5 * (s1 - s0) - 1.6, 0.5 * (t1 - t0) - 1.6
        # Recessed dark-earth parterre bed base
        bed_corners = [st_w(s0 + 1.1, t0 + 1.1), st_w(s1 - 1.1, t0 + 1.1), st_w(s1 - 1.1, t1 - 1.1), st_w(s0 + 1.1, t1 - 1.1)]
        bed_y = sc.ground_y(sc_m, tc_m) + 0.055
        if all(clip_b(*p) for p in bed_corners):
            quad_w(sc, (bed_corners[0][0], sc.ground_y(*bed_corners[0]) + 0.055, bed_corners[0][1]),
                   (bed_corners[1][0], sc.ground_y(*bed_corners[1]) + 0.055, bed_corners[1][1]),
                   (bed_corners[2][0], sc.ground_y(*bed_corners[2]) + 0.055, bed_corners[2][1]),
                   (bed_corners[3][0], sc.ground_y(*bed_corners[3]) + 0.055, bed_corners[3][1]),
                   "KS010_ParterreEarthDE", out_w=(0.0, 1.0, 0.0))
            # Inner sandstone gravel frame inside the dark earth bed
            fr_corners = [st_w(s0 + 2.4, t0 + 2.4), st_w(s1 - 2.4, t0 + 2.4), st_w(s1 - 2.4, t1 - 2.4), st_w(s0 + 2.4, t1 - 2.4)]
            quad_w(sc, (fr_corners[0][0], sc.ground_y(*fr_corners[0]) + 0.070, fr_corners[0][1]),
                   (fr_corners[1][0], sc.ground_y(*fr_corners[1]) + 0.070, fr_corners[1][1]),
                   (fr_corners[2][0], sc.ground_y(*fr_corners[2]) + 0.070, fr_corners[2][1]),
                   (fr_corners[3][0], sc.ground_y(*fr_corners[3]) + 0.070, fr_corners[3][1]),
                   "KS010_ParterreEarthDE", out_w=(0.0, 1.0, 0.0))
        # Low boxwood OUTER rectangular border ribbon framing every broderie bed (organic alpha-MASK cards)
        perim_s0, perim_s1 = s0 + 0.65, s1 - 0.65
        perim_t0, perim_t1 = t0 + 0.65, t1 - 0.65
        border_pts = [st_w(perim_s0, perim_t0), st_w(perim_s1, perim_t0),
                      st_w(perim_s1, perim_t1), st_w(perim_s0, perim_t1)]
        try:
            add_trimmed_bush_ribbon(sc, border_pts, height=0.46, width=0.44, step=0.84,
                                    seed=300 + bi * 17, low=True, closed=True)
        except Exception as exc:
            print("  [parterre outer border skipped]", exc)
        # Graceful low boxwood scroll/medallion embroidery (2 nested rounded loops)
        for li, (rs, rt, h_box) in enumerate(((hs * 0.72, ht * 0.72, 0.66), (hs * 0.33, ht * 0.33, 0.58))):
            loop_pts = []
            n_loop_pts = 16 if li == 0 else 12
            for k in range(n_loop_pts):
                ang = 2.0 * math.pi * k / float(n_loop_pts)
                cs_a, sn_a = math.cos(ang), math.sin(ang)
                rs_a = rs * (1.0 + 0.14 * math.cos(4.0 * ang))
                rt_a = rt * (1.0 + 0.14 * math.cos(4.0 * ang))
                wx, wz = st_w(sc_m + rs_a * cs_a, tc_m + rt_a * sn_a)
                if clip_b(wx, wz):
                    loop_pts.append((wx, wz))
            if len(loop_pts) >= 6:
                try:
                    add_trimmed_bush_ribbon(sc, loop_pts, height=h_box, width=0.48, step=0.72,
                                            seed=210 + bi * 23 + li * 7, low=False, closed=True)
                except Exception as exc:
                    print("  [scroll hedge skipped]", exc)
        # Central gravel fleur-de-lis / diamond medallion
        dm_pts = [st_w(sc_m, tc_m - 2.3), st_w(sc_m + 2.3, tc_m), st_w(sc_m, tc_m + 2.3), st_w(sc_m - 2.3, tc_m)]
        if all(clip_b(*p) for p in dm_pts):
            quad_w(sc, (dm_pts[0][0], bed_y + 0.02, dm_pts[0][1]),
                   (dm_pts[1][0], bed_y + 0.02, dm_pts[1][1]),
                   (dm_pts[2][0], bed_y + 0.02, dm_pts[2][1]),
                   (dm_pts[3][0], bed_y + 0.02, dm_pts[3][1]),
                   "KS010_ParterreSandDE", out_w=(0.0, 1.0, 0.0))
        # 4 delicate corner scroll C-hooks
        for (c_s, c_t) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            c_pts = []
            for k in range(6):
                ang = math.pi * 0.5 + c_s * c_t * (k / 5.0) * math.pi * 0.65
                wx, wz = st_w(sc_m + c_s * hs * 0.56 + math.cos(ang) * 2.2,
                              tc_m + c_t * ht * 0.56 + math.sin(ang) * 2.2)
                if clip_b(wx, wz):
                    c_pts.append((wx, wz))
            if len(c_pts) >= 4:
                try:
                    add_trimmed_bush_ribbon(sc, c_pts, height=0.52, width=0.40, step=0.78,
                                            seed=240 + bi * 11 + int(c_s * 3 + c_t * 7), low=False, closed=False)
                except Exception:
                    pass

    # --- 2c. Outer low boxwood borders along the cross-walks flanking the parterre compartments ---
    outer_border_lines = []
    for (ta, tb) in ((51.5, 67.0), (105.0, 120.5)):
        # east outer colonnade boxwood borders at s=19.3 & s=45.2 and west outer corner borders
        outer_border_lines.extend([
            [(19.2, ta), (19.2, tb)],
            [(45.3, ta), (45.3, tb)],
        ])
    for (ta, tb) in ((51.5, 67.0), (105.0, 120.5)):
        # short cross-walk flanking boxwood borders facing the central avenue
        outer_border_lines.extend([
            [(20.5, ta + 0.6), (42.5, ta + 0.6)],
            [(20.5, tb - 0.6), (42.5, tb - 0.6)],
        ])
    # Semicircular outer boxwood ring segments framing the central fountain roundel (r=10.4 m)
    for q in range(4):
        a0 = q * 90 + 22.0
        a1 = q * 90 + 68.0
        arc_s = []
        for k in range(6):
            ang = math.radians(a0 + (a1 - a0) * k / 5.0)
            arc_s.append((-5.4 + math.cos(ang) * 10.4, 86.0 + math.sin(ang) * 10.4))
        outer_border_lines.append(arc_s)
    for oi, st_pts in enumerate(outer_border_lines):
        wpts = [st_w(*p) for p in st_pts]
        if not all(clip_b(*p) and not sc.is_asphalt(*p) for p in wpts):
            continue
        try:
            add_trimmed_bush_ribbon(sc, wpts, height=0.46, width=0.42, step=0.86,
                                    seed=420 + oi * 13, low=True, closed=False)
        except Exception:
            pass

    # Central baroque fountain roundel at s=-5.4, t=86 with stepped stone basin & bronze/stone sculpture
    fc = st_w(-5.4, 86.0)
    fy = sc.ground_y(fc[0], fc[1])
    if clip_b(fc[0], fc[1]) and not sc.is_asphalt(fc[0], fc[1]):
        # Stepped circular sandstone plinth ring (3 concentric courses)
        r_out, r_in = 6.4, 5.55
        segs = 16
        for k in range(segs):
            a0 = 2.0 * math.pi * k / segs
            a1 = 2.0 * math.pi * (k + 1) / segs
            mid = 0.5 * (a0 + a1)
            ox, oz = math.cos(mid), math.sin(mid)
            # Lower broad step ring (r 6.4..7.35, h 0.24)
            r2 = 7.35
            q0 = (fc[0] + math.cos(a0) * r_out, fy + 0.24, fc[1] + math.sin(a0) * r_out)
            q1 = (fc[0] + math.cos(a1) * r_out, fy + 0.24, fc[1] + math.sin(a1) * r_out)
            q2 = (fc[0] + math.cos(a1) * r2, fy + 0.24, fc[1] + math.sin(a1) * r2)
            q3 = (fc[0] + math.cos(a0) * r2, fy + 0.24, fc[1] + math.sin(a0) * r2)
            quad_w(sc, q0, q1, q2, q3, "KS010_SandstoneWarmDE", out_w=(0.0, 1.0, 0.0))
            quad_w(sc, (q3[0], fy - 0.5, q3[2]), (q2[0], fy - 0.5, q2[2]), q2, q3, "KS010_SandstoneWarmDE", out_w=(ox, 0.0, oz))
            # Main basin rim top
            p0i = (fc[0] + math.cos(a0) * r_in, fy + 0.58, fc[1] + math.sin(a0) * r_in)
            p1i = (fc[0] + math.cos(a1) * r_in, fy + 0.58, fc[1] + math.sin(a1) * r_in)
            p0o = (fc[0] + math.cos(a0) * r_out, fy + 0.58, fc[1] + math.sin(a0) * r_out)
            p1o = (fc[0] + math.cos(a1) * r_out, fy + 0.58, fc[1] + math.sin(a1) * r_out)
            quad_w(sc, p0i, p1i, p1o, p0o, "KS010_LightStoneDE", out_w=(0.0, 1.0, 0.0))
            b0o = (p0o[0], fy + 0.24, p0o[2])
            b1o = (p1o[0], fy + 0.24, p1o[2])
            quad_w(sc, b0o, b1o, p1o, p0o, "KS010_SandstoneDE", out_w=(ox, 0.0, oz))
            b0i = (p0i[0], fy + 0.10, p0i[2])
            b1i = (p1i[0], fy + 0.10, p1i[2])
            quad_w(sc, b0i, b1i, p1i, p0i, "KS010_SandstoneWarmDE", out_w=(-ox, 0.0, -oz))
        # 8 carved sandstone rim piers with small bronze urn accents around fountain basin
        for k in range(8):
            ang_p = 2.0 * math.pi * (k + 0.5) / 8.0
            px, pz = fc[0] + math.cos(ang_p) * 5.98, fc[1] + math.sin(ang_p) * 5.98
            box_w(sc, px - 0.30, px + 0.30, pz - 0.30, pz + 0.30, fy + 0.50, fy + 0.88, "KS010_SandstoneDE")
            box_w(sc, px - 0.36, px + 0.36, pz - 0.36, pz + 0.36, fy + 0.88, fy + 1.02, "KS010_LightStoneDE")
        # water surface inside basin
        for k in range(segs):
            a0 = 2.0 * math.pi * k / segs
            a1 = 2.0 * math.pi * (k + 1) / segs
            tri_w(
                sc,
                (fc[0], fy + 0.42, fc[1]),
                (fc[0] + math.cos(a0) * r_in, fy + 0.42, fc[1] + math.sin(a0) * r_in),
                (fc[0] + math.cos(a1) * r_in, fy + 0.42, fc[1] + math.sin(a1) * r_in),
                "KS010_WaterDE",
                out_w=(0.0, 1.0, 0.0),
            )
        # --- Central Baroque bronze & stone fountain sculpture (stepped pedestal, 4 bronze swan/basin spouts, bowl & obelisk jet) ---
        # Wide octagonal stone base + moulded plinth
        cyl_3d(sc, (fc[0], fy + 0.10, fc[1]), (fc[0], fy + 1.15, fc[1]), 1.55, 1.38, "KS010_SandstoneDE", segs=8, cap_top=True)
        cyl_3d(sc, (fc[0], fy + 1.15, fc[1]), (fc[0], fy + 1.42, fc[1]), 1.48, 1.22, "KS010_LightStoneDE", segs=8, cap_top=True)
        # Sculpted bronze pedestal drum + four bronze heraldic/fish-like spout scrolls facing cardinal directions
        cyl_3d(sc, (fc[0], fy + 1.40, fc[1]), (fc[0], fy + 2.35, fc[1]), 0.82, 0.66, "KS010_BronzeGreenDE", segs=8, cap_top=True)
        for k in range(4):
            ang_sp = k * math.pi * 0.5 + math.pi * 0.25
            ux_s, uz_s = math.cos(ang_sp), math.sin(ang_sp)
            tx_s, tz_s = -uz_s, ux_s
            # Curved bronze swan/proboscis spout neck (4 smooth lofted segments) + wing fins + falling trickle
            swan_pts = [
                (fc[0] + ux_s * 0.48, fy + 2.02, fc[1] + uz_s * 0.48),
                (fc[0] + ux_s * 0.98, fy + 2.22, fc[1] + uz_s * 0.98),
                (fc[0] + ux_s * 1.46, fy + 2.42, fc[1] + uz_s * 1.46),
                (fc[0] + ux_s * 1.86, fy + 2.34, fc[1] + uz_s * 1.86),
                (fc[0] + ux_s * 2.12, fy + 2.08, fc[1] + uz_s * 2.12),
                (fc[0] + ux_s * 2.24, fy + 1.86, fc[1] + uz_s * 2.24),
            ]
            swan_r = (0.27, 0.25, 0.22, 0.19, 0.15, 0.125)
            for kk in range(len(swan_pts) - 1):
                cyl_3d(sc, swan_pts[kk], swan_pts[kk + 1], swan_r[kk], swan_r[kk + 1], "KS010_BronzeGreenDE", segs=7, cap_top=True, smooth=True)
            n1 = swan_pts[2]
            n2 = swan_pts[-1]
            # small side fins / wing plates on spout
            quad_w(sc, (n1[0] - tx_s * 0.30, n1[1] + 0.42, n1[2] - tz_s * 0.30),
                   (n1[0] + tx_s * 0.30, n1[1] + 0.42, n1[2] + tz_s * 0.30),
                   (n1[0] + tx_s * 0.08, n1[1] - 0.12, n1[2] + tz_s * 0.08),
                   (n1[0] - tx_s * 0.08, n1[1] - 0.12, n1[2] - tz_s * 0.08), "KS010_BronzeGreenDE", out_w=(ux_s, 0.2, uz_s))
            # falling water stream arc from spout into basin (3 smooth curve segments)
            p_a = (n2[0], n2[1] - 0.08, n2[2])
            p_b = (n2[0] + ux_s * 0.34, fy + 1.56, n2[2] + uz_s * 0.34)
            p_c = (n2[0] + ux_s * 0.58, fy + 1.08, n2[2] + uz_s * 0.58)
            p_d = (n2[0] + ux_s * 0.68, fy + 0.44, n2[2] + uz_s * 0.68)
            cyl_3d(sc, p_a, p_b, 0.085, 0.075, "KS010_WaterJetDE", segs=5, cap_top=False)
            cyl_3d(sc, p_b, p_c, 0.075, 0.078, "KS010_WaterJetDE", segs=5, cap_top=False)
            cyl_3d(sc, p_c, p_d, 0.078, 0.085, "KS010_WaterJetDE", segs=5, cap_top=False)
        # Upper lower bronze bowl (wide dish) + gilded lip band
        cyl_3d(sc, (fc[0], fy + 2.30, fc[1]), (fc[0], fy + 2.52, fc[1]), 0.62, 1.72, "KS010_BronzeGreenDE", segs=10, cap_top=False)
        cyl_3d(sc, (fc[0], fy + 2.52, fc[1]), (fc[0], fy + 2.62, fc[1]), 1.78, 1.74, "KS010_GoldDE", segs=10, cap_top=True)
        # Stone central stem rising through bronze bowl
        cyl_3d(sc, (fc[0], fy + 2.55, fc[1]), (fc[0], fy + 3.65, fc[1]), 0.42, 0.30, "KS010_LightStoneDE", segs=8, cap_top=True)
        # Second smaller bronze shell bowl
        cyl_3d(sc, (fc[0], fy + 3.55, fc[1]), (fc[0], fy + 3.76, fc[1]), 0.34, 0.98, "KS010_BronzeGreenDE", segs=10, cap_top=False)
        cyl_3d(sc, (fc[0], fy + 3.76, fc[1]), (fc[0], fy + 3.85, fc[1]), 1.02, 1.00, "KS010_GoldDE", segs=10, cap_top=True)
        # Finial pedestal + gilded orb & flame/water jet crown
        cyl_3d(sc, (fc[0], fy + 3.80, fc[1]), (fc[0], fy + 4.55, fc[1]), 0.26, 0.16, "KS010_SandstoneDE", segs=8, cap_top=True)
        cyl_3d(sc, (fc[0], fy + 4.50, fc[1]), (fc[0], fy + 5.05, fc[1]), 0.32, 0.32, "KS010_GoldDE", segs=8, cap_top=True)
        cyl_3d(sc, (fc[0], fy + 5.02, fc[1]), (fc[0], fy + 6.20, fc[1]), 0.22, 0.03, "KS010_GoldDE", segs=6, cap_top=True)
        # Central vertical jet plume + 6 arcing radial fountain streams from upper bowl
        cyl_3d(sc, (fc[0], fy + 6.15, fc[1]), (fc[0], fy + 7.55, fc[1]), 0.085, 0.03, "KS010_WaterJetDE", segs=5, cap_top=False)
        for k in range(6):
            a_j = k * math.pi / 3.0
            ux_j, uz_j = math.cos(a_j), math.sin(a_j)
            j0 = (fc[0] + ux_j * 0.92, fy + 3.86, fc[1] + uz_j * 0.92)
            j1 = (fc[0] + ux_j * 1.75, fy + 4.35, fc[1] + uz_j * 1.75)
            j2 = (fc[0] + ux_j * 2.25, fy + 3.15, fc[1] + uz_j * 2.25)
            j3 = (fc[0] + ux_j * 2.30, fy + 0.44, fc[1] + uz_j * 2.30)
            cyl_3d(sc, j0, j1, 0.055, 0.045, "KS010_WaterJetDE", segs=4, cap_top=False)
            cyl_3d(sc, j1, j2, 0.045, 0.05, "KS010_WaterJetDE", segs=4, cap_top=False)
            cyl_3d(sc, j2, j3, 0.05, 0.06, "KS010_WaterJetDE", segs=4, cap_top=False)
        # 4 carved stone corner finial urns on plinth steps around sculpture (grounded on step)
        for k in range(4):
            ang_u = k * math.pi * 0.5
            ux_u, uz_u = math.cos(ang_u), math.sin(ang_u)
            ux_c, uz_c = fc[0] + ux_u * 3.35, fc[1] + uz_u * 3.35
            add_urn(sc, ux_c, uz_c, fy + 0.22, scale=0.55)

    # --- 3. Trimmed organic alpha-MASK tall hedge enclosures around the 4 parterre compartments ---
    hedge_rects = [
        (-55.5, -30.0, 50.6, 68.1),
        (19.6, 44.9, 50.6, 68.1),
        (-47.0, -23.0, 104.0, 121.5),
        (19.6, 44.9, 104.0, 121.5),
    ]
    for hi, (s0, s1, t0, t1) in enumerate(hedge_rects):
        corners = [st_w(s0, t0), st_w(s1, t0), st_w(s1, t1), st_w(s0, t1)]
        # check each side stays in bounds & clear of asphalt
        ok_rect = True
        for ei in range(4):
            a = corners[ei]
            b = corners[(ei + 1) % 4]
            for u in (0.0, 0.25, 0.5, 0.75, 1.0):
                px, pz = a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u
                if not clip_b(px, pz) or sc.is_asphalt(px, pz):
                    ok_rect = False
                    break
            if not ok_rect:
                break
        if ok_rect:
            try:
                add_trimmed_bush_ribbon(sc, corners, height=1.10, width=0.84, step=0.66,
                                        seed=100 + hi, low=False, closed=True)
            except Exception as exc:
                print("  [hedge skipped]", exc)
    # Two flanking curved bosquet hedge arcs near the central roundel
    for side in (-1, 1):
        arc = []
        for deg in range(-60, 61, 20):
            ss = -5.4 + side * 15.5 + deg * 0.16
            tt = 86.0 + 24.0 * math.cos(math.radians(deg)) + 4.0
            wx, wz = st_w(ss, tt)
            if clip_b(wx, wz):
                arc.append((wx, wz))
        if len(arc) >= 3:
            try:
                add_trimmed_bush_ribbon(sc, arc, height=1.04, width=0.80, step=0.68,
                                        seed=170 + side, low=False, closed=False)
            except Exception:
                pass

    # --- 4. Native trees: formal avenues & bosquet edges ---
    trees_b = []
    # Flanking avenue trees along central axis (t=36..140 every ~12m at s=-19 and s=+8)
    for t in range(40, 150, 14):
        for s_av in (-19.0, 8.5):
            wx, wz = st_w(s_av, t)
            if clip_b(wx, wz):
                trees_b.append((wx, wz, "linden" if (t // 14) % 2 == 0 else "oak", 0.95))
    # Outer bosquet grove trees
    for (s_g, t_g, sp, sc_t) in [
        (-62, 46, "oak", 1.05), (-62, 80, "linden", 1.0), (-62, 114, "oak", 1.1), (-62, 140, "linden", 0.95),
        (50, 40, "linden", 1.0), (50, 74, "oak", 1.05), (50, 108, "linden", 0.95), (50, 134, "oak", 1.05),
        (-36, 50, "linden", 0.9), (28, 50, "linden", 0.9),
        (-36, 86, "oak", 0.95), (28, 86, "oak", 0.95),
        (-36, 120, "linden", 0.9), (28, 120, "linden", 0.9),
        (-10, 152, "oak", 1.05), (0, 156, "linden", 1.0),
    ]:
        wx, wz = st_w(s_g, t_g)
        if clip_b(wx, wz):
            trees_b.append((wx, wz, sp, sc_t))
    # Cycle 5: Dense outer bosquet perimeter ring framing Karlswiese W/N/E borders (~38 additional native trees)
    extra_b_trees = [
        (6808.0, -6428.0, "oak", 0.95), (6812.0, -6412.0, "linden", 0.95), (6812.0, -6380.0, "linden", 0.95), (6814.0, -6364.0, "oak", 0.95),
        (6822.0, -6332.0, "oak", 0.95), (6826.0, -6316.0, "linden", 0.95), (6838.0, -6284.0, "linden", 0.95), (6846.0, -6268.0, "oak", 0.95),
        (6854.0, -6252.0, "linden", 0.95), (6862.0, -6236.0, "oak", 0.95), (6870.0, -6220.0, "linden", 0.95), (6878.0, -6204.0, "oak", 0.95),
        (6886.0, -6188.0, "linden", 0.95), (6896.0, -6172.0, "oak", 0.95), (6908.0, -6158.0, "linden", 0.95), (6922.0, -6146.0, "oak", 0.95),
        (6938.0, -6136.0, "linden", 0.95), (6956.0, -6128.0, "oak", 0.95), (6974.0, -6122.0, "linden", 0.95), (6978.0, -6144.0, "linden", 0.95),
        (6972.0, -6162.0, "oak", 0.95), (6968.0, -6180.0, "linden", 0.95), (6964.0, -6198.0, "oak", 0.95), (6962.0, -6216.0, "linden", 0.95),
        (6962.0, -6234.0, "oak", 0.95), (6964.0, -6252.0, "linden", 0.95), (6968.0, -6270.0, "oak", 0.95), (6972.0, -6288.0, "linden", 0.95),
        (6976.0, -6306.0, "oak", 0.95), (6980.0, -6324.0, "linden", 0.95), (6982.0, -6342.0, "oak", 0.95), (6984.0, -6360.0, "linden", 0.95),
        (6986.0, -6378.0, "oak", 0.95), (6988.0, -6396.0, "linden", 0.95), (6872.0, -6284.0, "linden", 0.95), (6890.0, -6276.0, "oak", 0.95),
        (6908.0, -6270.0, "linden", 0.95), (6926.0, -6266.0, "oak", 0.95),
    ]
    trees_b.extend(extra_b_trees)
    # clear of Kuechenpavillon & asphalt
    placed = 0
    for (tx, tz, sp, scl) in trees_b:
        if math.hypot(tx - 6966.8, tz + 6380.5) < 14.0:
            continue
        if safe_tree(sc, tx, tz, sp, scl, pad=1.2):
            placed += 1
    print(f"  [{name}] trees placed={placed}/{len(trees_b)}")

    # --- 5. Park furniture: benches, lamps, signs, bollards ---
    for (s_bn, t_bn, yaw_deg) in [(-11.0, 52.0, 0.0), (0.5, 52.0, 180.0),
                                   (-11.0, 118.0, 0.0), (0.5, 118.0, 180.0),
                                   (-32.0, 86.0, -90.0), (21.0, 86.0, 90.0)]:
        wx, wz = st_w(s_bn, t_bn)
        if clip_b(wx, wz):
            safe_bench(sc, wx, wz, yaw=math.radians(yaw_deg + 61.0))
    # Lamps along central axis & cross walk (using lamp_row on dense polylines)
    try:
        lam_axis = [st_w(-5.4, tt) for tt in range(46, 145, 8) if clip_b(*st_w(-5.4, tt))]
        if len(lam_axis) >= 2:
            sc.add_lamp_row(lam_axis, spacing=28.0, style="de_galv_led")
    except Exception as exc:
        print("  [lamp_row skipped]", exc)
    # Bollards at axis / cross path ends & park entrance
    for (s_bd, t_bd) in [(-11.5, 34.0), (0.6, 34.0), (-11.5, 71.0), (-11.5, 101.0)]:
        wx, wz = st_w(s_bd, t_bd)
        if clip_b(wx, wz):
            safe_bollard(sc, wx, wz)
    # Park info / StVO signs
    for (sx, sy, code) in [(-12.5, 32.0, "H"), (1.6, 32.0, "H")]:
        wx, wz = st_w(sx, sy)
        if clip_b(wx, wz) and not sc.is_asphalt(wx, wz):
            try:
                sc.add_stvo_sign((wx, wz), yaw=0.0, code=code, height=2.2)
            except Exception:
                pass

    glb_path = os.path.join(LANDMARK_OUT, f"{name}.glb")
    manifest_path = os.path.join(EXPORTS_DIR, f"{name}_manifest.json")
    ok, rep = sc.build_and_verify(glb_path, max_mib=3.45, out_manifest_json=manifest_path, raise_on_fail=False)
    print(f"[{name}] ok={ok} size={rep.get('size_mib')} tris={rep.get('tris')} road_hits={rep.get('road_hits')} lev={rep.get('max_levitation')} errs={rep.get('errors')[:4]}")

    extra_masks = [
        {"minX": 6952.0, "maxX": 6982.0, "minZ": -6396.0, "maxZ": -6368.0},  # Kuechenpavillon
    ]
    return {"scene": sc, "id": name, "name": "KS-010 Karlswiese Formal Parterre & Kuechenpavillon", "glb": glb_path, "report": rep, "extra_masks": extra_masks}


# ---------------------------------------------------------------------------
# Shared urban block builder for C & D
# ---------------------------------------------------------------------------

def lod2_override(bld, idx):
    nm = (bld.get("name") or "")
    h = float(bld.get("height_m") or 0.0)
    bid = bld.get("id") or ""
    tag = bid[-6:]
    if "Ahoi" in nm:
        return dict(wall_mat="KS010_TimberDE", roof="gable", roof_mat="roof_slate_de", win_style="casement_de")
    if "Kanu" in nm:
        return dict(wall_mat="plaster_cream_de", roof="hip", roof_mat="roof_slate_de", win_style="casement_de")
    if bid.endswith("016G2H"):
        return dict(wall_mat="plaster_cream_de", roof="hip", roof_mat="roof_clay_de", win_style="casement_de")
    # Cycle 4: curated subtle palette variety for Kassel urban residential / mixed blocks
    palette_hi = [
        ("KS010_AptOchreDE", "roof_clay_de", "gable"),
        ("plaster_cream_de", "roof_slate_de", "hip"),
        ("KS010_AptSandstoneDE", "roof_clay_de", "mansard"),
        ("plaster_warm_de", "roof_slate_de", "gable"),
        ("KS010_AptSageDE", "roof_slate_de", "hip"),
        ("KS010_AptTerracottaDE", "roof_clay_de", "gable"),
        ("brick_sand_de", "roof_slate_de", "hip"),
    ]
    # Specific curated assignments for eastern apartment slabs so adjacent slabs stagger in color & roof silhouette
    # Cycle 9: replace 00xfYY brick_sand_de (3 embedded PBR images ~152 KiB) with material-matching KS010_AptOchreDE
    # to reclaim ~150 KiB in ks010_fulda_east.glb for Block C residential dormers/chimneys/flowers/signs.
    special = {
        "00xfZL": ("KS010_AptOchreDE", "roof_clay_de", "gable"),
        "00xfZR": ("KS010_AptSandstoneDE", "roof_slate_de", "mansard"),
        "00xfZU": ("plaster_warm_de", "roof_slate_de", "hip"),
        "00xfYU": ("KS010_AptOchreDE", "roof_slate_de", "gable"),
        "00xfYY": ("KS010_AptOchreDE", "roof_clay_de", "gable"),
        "00xfZz": ("KS010_AptSageDE", "roof_slate_de", "hip"),
        "00xfYR": ("plaster_cream_de", "roof_slate_de", "mansard"),
        "00xfYO": ("KS010_AptTerracottaDE", "roof_clay_de", "gable"),
        "00xg1m": ("KS010_AptSandstoneDE", "roof_clay_de", "gable"),
        "00xg1i": ("KS010_AptOchreDE", "roof_slate_de", "hip"),
        "00xg1d": ("KS010_AptSageDE", "roof_clay_de", "gable"),
        "00xg15": ("plaster_warm_de", "roof_clay_de", "gable"),
        "00xg18": ("KS010_AptSandstoneDE", "roof_slate_de", "hip"),
        "00xg19": ("KS010_AptOchreDE", "roof_slate_de", "hip"),
        "080722": ("plaster_cream_de", "roof_clay_de", "gable"),
        "080723": ("KS010_AptTerracottaDE", "roof_clay_de", "hip"),
        "01oGGJ": ("KS010_AptSandstoneDE", "roof_slate_de", "hip"),
        # Cycle 11: subtle solid plaster/brick tonal variation on distant eastern residential slabs
        "00xfYR": ("KS010_AptCreamWarmDE", "roof_slate_de", "mansard"),
        "00xg8K": ("KS010_AptGreyWarmDE", "roof_clay_de", "gable"),
        "00xfVI": ("KS010_AptBrickMutedDE", "roof_clay_de", "gable"),
        "00xg1a": ("KS010_AptBrickMutedDE", "roof_clay_de", "gable"),
    }
    if tag in special:
        w_m, r_m, rf = special[tag]
        return dict(wall_mat=w_m, roof=rf, roof_mat=r_m, win_style="casement_de")
    if h >= 14.0:
        wall, rmat, rf = palette_hi[idx % len(palette_hi)]
        return dict(wall_mat=wall, roof=rf, roof_mat=rmat, win_style="casement_de")
    return {}


# Cycle 8: unique German shop names & fascia-matched sign palettes for Auedamm / eastern urban streets
FASCIA_SIGN_RGB = {
    "KS010_FasciaBurgundyDE": ((86, 14, 20), (250, 240, 226)),
    "KS010_FasciaNavyDE": ((16, 30, 66), (246, 242, 228)),
    "KS010_FasciaForestDE": ((16, 52, 28), (246, 244, 230)),
    "KS010_FasciaOchreDE": ((138, 88, 14), (250, 246, 230)),
}
GERMAN_SHOPS = {
    "016G2H": "BAECKEREI ORANGERIE",
    "00xg1m": "CAFE AM AUEDAMM",
    "00xg1i": "TEE & KAFFEE",
    "00xg15": "GALERIE KARLSWIESE",
    "00xg1d": "BUCHHANDLUNG",
    "01oGGJ": "BISTRO AM FLUSS",
    "00xg1p": "FARBEN & STIL",
    "080722": "BLUMEN ATELIER",
    "080723": "APOTHEKE KARLSAUE",
    "00xg8K": "REISE & KARTEN",
    "00xfZL": "MODE STUDIO",
    "00xfZR": "FOTO KASSEL",
    "00xfZU": "WEIN & GENUSS",
    "00xfYU": "PAPIERWAREN",
    "00xfYR": "SCHUHHAUS",
    "00xfZQ": "OPTIK AM PARK",
    "00xg2N": "FEINKOST LADEN",
    "00xfY3": "WOHNDESIGN",
    "00xfZz": "RESTAURANT SUED",
    "00xfYO": "KONDITOREI PARK",
}


def add_gable_attic_oculus(sc, bh, fr_prim, roof_mat="KS010_DormerSlateDE", trim_mat="KS010_DormerTrimDE"):
    """Cycle 9: small round/arched attic oculus in the street-facing gable triangle of a 2-storey gable shed."""
    if bh.n_edges != 4 or bh.roof != "gable":
        return 0
    L0, L1 = float(bh.faces["0"]["L"]), float(bh.faces["1"]["L"])
    maxL = max(L0, L1)
    # gable triangles are on the short faces (length == min(L0,L1))
    if abs(float(fr_prim["L"]) - maxL) <= 0.4:
        # prim face is an eave slope face; pick first short face instead
        short = [str(i) for i in range(4) if abs(float(bh.faces[str(i)]["L"]) - min(L0, L1)) <= 0.4]
        if not short:
            return 0
        fr_g = bh.faces[short[0]]
    else:
        fr_g = fr_prim
    Lg = float(fr_g["L"])
    if Lg < 3.6:
        return 0
    y_e = bh.eave_y
    y_r = bh.eave_y + bh.roof_h
    rise = y_r - y_e
    if rise < 0.9:
        return 0
    uc = Lg * 0.5
    y_c = y_e + min(rise * 0.42, 0.92)
    r_out = min(0.44, Lg * 0.11, rise * 0.26)
    if r_out < 0.24:
        return 0
    # octagonal sandstone/slate surround ring + THA7 glass lens + frame cross + stone sill
    cyl_3d(sc, (face_pt(fr_g, uc, y_c, 0.0)[0], y_c, face_pt(fr_g, uc, y_c, 0.0)[2]),
           (face_pt(fr_g, uc, y_c, 0.10)[0], y_c, face_pt(fr_g, uc, y_c, 0.10)[2]),
           r_out * 1.12, r_out * 1.06, trim_mat, segs=8, cap_top=True, smooth=False)
    cyl_3d(sc, (face_pt(fr_g, uc, y_c, 0.08)[0], y_c, face_pt(fr_g, uc, y_c, 0.08)[2]),
           (face_pt(fr_g, uc, y_c, 0.125)[0], y_c, face_pt(fr_g, uc, y_c, 0.125)[2]),
           r_out * 0.80, r_out * 0.78, "THA7WindowAtlasDE", segs=8, cap_top=True, smooth=False)
    face_quad(sc, fr_g, uc - 0.032, uc + 0.032, y_c - r_out * 0.80, y_c + r_out * 0.80, 0.135, trim_mat)
    face_quad(sc, fr_g, uc - r_out * 0.80, uc + r_out * 0.80, y_c - 0.032, y_c + 0.032, 0.135, trim_mat)
    face_box(sc, fr_g, uc - r_out * 0.95, uc + r_out * 0.95, 0.02, 0.16, y_c - r_out * 0.86 - 0.10, y_c - r_out * 0.86, trim_mat, skip_top=False)
    return 1


def _emit_uv_quad_w(sc, p_bl, p_br, p_tr, p_tl, mat, out_w):
    """Outward-facing free 3D quad with explicit [0..1] UVs (double-sided shop signs)."""
    locs = [sc.to_local(*p) for p in (p_bl, p_br, p_tr, p_tl)]
    e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
    e2 = (locs[3][0] - locs[0][0], locs[3][1] - locs[0][1], locs[3][2] - locs[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    o = (out_w[0], -out_w[2], out_w[1])
    idxs = [sc.mesh.add_vert(*p) for p in locs]
    if nx * o[0] + ny * o[1] + nz * o[2] >= 0.0:
        sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
    else:
        sc.mesh.add_face([idxs[0], idxs[3], idxs[2], idxs[1]], mat,
                         uvs=[(0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)], smooth=False)


def add_projecting_shop_sign(sc, fr, u, y_c, sign_key, w=0.95, h=0.23, d0=0.18):
    """German hanging bracket shop sign (double-sided textured blade, iron arm + tie rod)."""
    nx, nz = fr["nx"], fr["nz"]
    ux, uz = fr["ux"], fr["uz"]
    # iron bracket arm & diagonal tie rod
    p0 = face_pt(fr, u, y_c + h * 0.5 + 0.10, 0.03)
    p1 = face_pt(fr, u, y_c + h * 0.5 + 0.10, d0 + w + 0.10)
    cyl_3d(sc, p0, p1, 0.024, 0.018, "FurnDE_AnthraciteSteel", segs=4, cap_top=True)
    p2 = face_pt(fr, u, y_c + h * 0.5 + 0.62, 0.03)
    p3 = face_pt(fr, u, y_c + h * 0.5 + 0.10, d0 + w * 0.42)
    cyl_3d(sc, p2, p3, 0.016, 0.014, "FurnDE_AnthraciteSteel", segs=4, cap_top=False)
    # two hanging links from arm to board
    for ld in (d0 + 0.22, d0 + w - 0.18):
        pa = face_pt(fr, u, y_c + h * 0.5 + 0.10, ld)
        pb = face_pt(fr, u, y_c + h * 0.5, ld)
        cyl_3d(sc, pa, pb, 0.014, 0.014, "FurnDE_AnthraciteSteel", segs=4, cap_top=False)
    # thin dark backing board + two double-sided textured faces
    c_bl = face_pt(fr, u, y_c - h * 0.5, d0)
    c_br = face_pt(fr, u, y_c - h * 0.5, d0 + w)
    c_tr = face_pt(fr, u, y_c + h * 0.5, d0 + w)
    c_tl = face_pt(fr, u, y_c + h * 0.5, d0)
    _emit_uv_quad_w(sc, c_bl, c_br, c_tr, c_tl, sign_key, (-ux, 0.0, -uz))
    _emit_uv_quad_w(sc, c_bl, c_br, c_tr, c_tl, sign_key, (ux, 0.0, uz))


def add_shop_planter_pot(sc, fr, u, y_base, d=0.55, scale=1.0):
    """Terracotta/stone sidewalk planter pot with clipped boxwood puff & bright flower dots."""
    p = face_pt(fr, u, y_base, d)
    wx, wz = p[0], p[2]
    cyl_3d(sc, (wx, y_base - 0.08, wz), (wx, y_base + 0.42 * scale, wz), 0.24 * scale, 0.31 * scale, "KS010_AptTerracottaDE", segs=6, cap_top=True, smooth=False)
    cyl_3d(sc, (wx, y_base + 0.42 * scale, wz), (wx, y_base + 0.50 * scale, wz), 0.33 * scale, 0.33 * scale, "KS010_LightStoneDE", segs=6, cap_top=True, smooth=False)
    for (ox, oz, rr, m_l) in ((0.0, 0.0, 0.27, "KS010_CitrusLeafDE"), (0.14, 0.08, 0.19, "KS010_CitrusLeafLightDE"), (-0.13, -0.06, 0.17, "KS010_CitrusLeafDE")):
        cyl_3d(sc, (wx + ox * scale, y_base + 0.48 * scale, wz + oz * scale),
               (wx + ox * scale, y_base + (0.48 + 0.30) * scale, wz + oz * scale),
               rr * scale, rr * 0.62 * scale, m_l, segs=5, cap_top=True, smooth=False)
    for (ox, oz, fm) in ((0.06, 0.12, "KS010_LifebuoyRedDE"), (-0.10, 0.06, "KS010_AhoiYellowDE"), (0.02, -0.13, "KS010_LifebuoyRedDE")):
        cyl_3d(sc, (wx + ox * scale, y_base + 0.72 * scale, wz + oz * scale),
               (wx + ox * scale, y_base + 0.81 * scale, wz + oz * scale),
               0.055 * scale, 0.035 * scale, fm, segs=4, cap_top=True, smooth=False)


def _make_shop_sign_de(sc, text: str, bg_rgb, fg_rgb) -> str:
    """Cycle 8 crisp German shop fascia texture (768x112 baseline-SOF0 JPEG with real DejaVuSans-Bold font).

    System has /usr/share/fonts/TTF/DejaVuSans-Bold.ttf (mapkit default path lacks fallback), so render here.
    """
    tag = hashlib.md5(f"{text}|{bg_rgb}|{fg_rgb}|v8".encode("utf-8")).hexdigest()[:10]
    key = f"ShopSign_ks010_{tag}"
    path = os.path.join(sc.mat_bank.cache_dir, f"mk_{key}.jpg")
    if not os.path.exists(path):
        W, H = 768, 112
        im = Image.new("RGB", (W, H), bg_rgb)
        dr = ImageDraw.Draw(im)
        dr.rectangle([0, 0, W - 1, H - 1], fill=bg_rgb)
        dr.rectangle([5, 5, W - 6, H - 6], outline=fg_rgb, width=4)
        fpath = None
        for cand in ("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
                     "/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
                     "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
            if os.path.exists(cand):
                fpath = cand
                break
        if len(text) <= 16:
            fsize = 56
        elif len(text) <= 21:
            fsize = 46
        else:
            fsize = 38
        font = ImageFont.truetype(fpath, fsize) if fpath else ImageFont.load_default()
        bb = dr.textbbox((0, 0), text, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        tx = (W - tw) // 2
        ty = (H - th) // 2 - bb[1]
        dr.text((tx, ty), text, font=font, fill=fg_rgb)
        im.save(path, "JPEG", quality=90, progressive=False, optimize=False, subsampling=0)
    sc.mat_bank._proc_files[key] = path
    return key


def add_lod2_urban(sc, gt, domain, skip_ids=(), shop_ids=(), balcony_ids=(), entry_ids=(), accent_style="D"):
    x0, x1, z0, z1 = domain
    built = 0
    skipped = 0
    built_map = {}
    # FSB road sample points for street-facing facade selection
    road_pts = []
    for r in (gt.get("fsb", {}).get("roads") or []):
        if float(r.get("width_m") or 0.0) < 2.0:
            continue
        pts = r.get("pts") or []
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            for k in range(6):
                tt = k / 6.0
                road_pts.append((a[0] + (b[0] - a[0]) * tt, a[2] + (b[2] - a[2]) * tt))
    is_d = (accent_style != "C")
    # Cycle 9: all residential urban polish (dormers/chimneys/downspouts/flowers/planters/bracket signs) now applies to BOTH C & D
    is_d = True
    if accent_style == "C":
        accent_sets = [
            ("KS010_FasciaBurgundyDE", "KS010_FasciaCreamDE", "KS010_SignAwningRedDE"),
            ("KS010_FasciaNavyDE", "KS010_FasciaCreamDE", "KS010_SignAwningDE"),
            ("KS010_FasciaForestDE", "KS010_FasciaCreamDE", "KS010_SignAwningDE"),
            ("KS010_FasciaOchreDE", "KS010_FasciaNavyDE", "KS010_SignAwningRedDE"),
        ]
    else:
        accent_sets = [
            ("KS010_FasciaNavyDE", "KS010_FasciaCreamDE", "KS010_SignAwningDE"),
            ("KS010_FasciaOchreDE", "KS010_FasciaNavyDE", "KS010_SignAwningRedDE"),
            ("KS010_FasciaForestDE", "KS010_FasciaCreamDE", "KS010_SignAwningDE"),
            ("KS010_FasciaBurgundyDE", "KS010_FasciaCreamDE", "KS010_SignAwningRedDE"),
        ]
    for idx, b in enumerate(gt["buildings"]):
        cx, cz = float(b["cx"]), float(b["cz"])
        if not (x0 <= cx <= x1 and z0 <= cz <= z1):
            continue
        bid_full = str(b["id"])
        tag = bid_full[-6:]
        if _tag_in(bid_full, skip_ids):
            continue
        if float(b.get("area_m2") or 0.0) < 12.0 and not b.get("name"):
            skipped += 1
            continue
        ov = lod2_override(b, idx)
        want_shop = _tag_in(bid_full, shop_ids)
        want_balc = _tag_in(bid_full, balcony_ids)
        want_entry = _tag_in(bid_full, entry_ids)
        if want_shop:
            ov["with_shopfront"] = True
            ov["detail_tier"] = "hero" if float(b.get("height_m") or 0.0) >= 18.0 else "standard"
        if not want_shop and b.get("name") and "Ahoi" not in (b.get("name") or ""):
            ov.setdefault("detail_tier", "standard")
        try:
            # Cycle 7/8: lean bespoke builder emits compact THA7 windows ONCE per canonical face
            bh = add_lod2_building_lean(
                sc, b, gt["bbox"], idx=idx,
                wall_mat=ov.get("wall_mat"), roof=ov.get("roof"), roof_mat=ov.get("roof_mat"),
                win_style=ov.get("win_style"), with_shop_ground=want_shop,
                entry_other=want_entry, road_pts=road_pts,
            )
        except Exception as exc:
            print("  [lod2 err]", b["id"], exc)
            bh = None
        if bh is not None:
            face_keys = [str(i) for i in range(bh.n_edges)]
            prim_fk = max(face_keys, key=lambda k: bh.faces[k]["L"])
            shop_fk = getattr(bh, "_lean_shop_fk", None) or prim_fk
            fac_m, trim_m, awn_m = accent_sets[built % len(accent_sets)]
            # Optional secondary street entry door on non-shop face
            other_fk = getattr(bh, "_lean_second_fk", None)
            if want_entry and other_fk and other_fk not in bh._shopfronts and bh.faces[other_fk]["L"] >= 7.0:
                L2 = float(bh.faces[other_fk]["L"])
                add_entry_door_lean(sc, bh.faces[other_fk], bh.plinth_top_y,
                                    center_u=min(L2 * 0.52, L2 - 2.0), width=1.10, height=2.24)
            # Ground-floor shopfront with per-block colored fascia, crisp German sign texture, awning & mullions
            shop_face_used = None
            if want_shop and bh.faces[shop_fk]["L"] >= 6.8:
                fr_s = bh.faces[shop_fk]
                shop_face_used = shop_fk
                Ls = float(fr_s["L"])
                gh_s = min(bh.floor_h + 0.30, 3.35)
                sign_text = GERMAN_SHOPS.get(tag, "LADEN")
                bg_rgb, fg_rgb = FASCIA_SIGN_RGB.get(fac_m, ((24, 30, 38), (244, 242, 236)))
                sign_key = _make_shop_sign_de(sc, sign_text, bg_rgb, fg_rgb)
                add_custom_shopfront_face(
                    sc, fr_s, bh.plinth_top_y,
                    ground_h=gh_s,
                    sign_text=sign_text,
                    awning_mat=awn_m,
                    mat_wall=bh.wall_mat,
                    fascia_mat=fac_m,
                    fascia_trim_mat=trim_m,
                    sign_key=sign_key,
                )
                if want_balc and bh.floors >= 2:
                    bays_fr = max(1, min(6, int(round(Ls / 3.8))))
                    add_balcony_face_lean(sc, fr_s, bh.floor_h, bh.plinth_top_y, bays_fr, floors_sel=(1,),
                                          with_flowers=is_d)
                # Cycle 8 D street life: terracotta potted shop planters + selected hanging bracket blades
                if is_d and Ls >= 9.0:
                    add_shop_planter_pot(sc, fr_s, max(1.15, Ls * 0.10), sc.ground_y(*face_pt(fr_s, max(1.15, Ls * 0.10), 0.0, 0.55)[::2]), d=0.52, scale=1.0)
                    add_shop_planter_pot(sc, fr_s, min(Ls - 1.15, Ls * 0.90), sc.ground_y(*face_pt(fr_s, min(Ls - 1.15, Ls * 0.90), 0.0, 0.55)[::2]), d=0.52, scale=0.92)
                if is_d and tag in ("01oGGJ", "00xg1m", "00xg1p", "080722", "00xg15", "00xfZL", "00xfZU", "00xfYR", "00xfZR"):
                    u_proj = max(0.95, Ls * 0.08 + 0.65)
                    y_proj = bh.plinth_top_y + gh_s - 0.70 + 0.31 + 0.72
                    add_projecting_shop_sign(sc, fr_s, u_proj, y_proj, sign_key, w=0.95, h=0.23, d0=0.18)
            elif want_balc and bh.floors >= 3:
                fr_s = bh.faces[prim_fk]
                bays_fr = max(1, min(6, int(round(float(fr_s["L"]) / 3.8))))
                add_balcony_face_lean(sc, fr_s, bh.floor_h, bh.plinth_top_y, bays_fr, floors_sel=(1, 2),
                                      with_flowers=is_d)
            # Overlay sandstone stringcourse belt above ground floor on taller slabs
            if bh.floors >= 3 and bh.faces[prim_fk]["L"] >= 14.0:
                fr_s = bh.faces[prim_fk]
                Ls = float(fr_s["L"])
                y_sc = bh.plinth_top_y + bh.floor_h * 0.96
                face_box(sc, fr_s, 0.35, Ls - 0.35, 0.01, 0.10, y_sc, y_sc + 0.20, "KS010_AptSandstoneDE", skip_top=True)
            # Cycle 8 D: residential roof dormers, chimneys & weather-downspouts on pitched-roof slabs
            if is_d and bh.roof in ("gable", "hip") and bh.floors >= 2:
                slope_faces = sorted(face_keys, key=lambda k: -float(bh.faces[k]["L"]))
                if bh.roof == "gable":
                    # slope faces are the two faces matching the longer pair length
                    maxL = float(bh.faces[slope_faces[0]]["L"])
                    slope_faces = [k for k in face_keys if abs(float(bh.faces[k]["L"]) - maxL) <= 0.5]
                for dfk in slope_faces:
                    # prioritize the street-facing slope + opposite street/visible slope
                    add_roof_dormer_lean(sc, bh, bh.faces[dfk])
                # 1-2 ridge masonry chimneys
                if bh.faces[prim_fk]["L"] >= 14.0 and bh.roof in ("gable", "hip"):
                    L_c = float(bh.faces[prim_fk]["L"])
                    add_chimney_lean(sc, bh, bh.faces[prim_fk], L_c * 0.33, roof_mat=bh.wall_mat)
                    if L_c >= 24.0:
                        add_chimney_lean(sc, bh, bh.faces[prim_fk], L_c * 0.68, roof_mat=bh.wall_mat)
                # corner eaves downspouts on primary + opposite faces for silhouette detail
                for dfk in (prim_fk, slope_faces[0] if slope_faces else prim_fk):
                    fr_d = bh.faces[dfk]
                    if float(fr_d["L"]) >= 8.0:
                        for ud in (0.28, float(fr_d["L"]) - 0.28):
                            pd0 = face_pt(fr_d, ud, bh.eave_y - 0.10, 0.16)
                            pd1 = face_pt(fr_d, ud, bh.plinth_top_y - 0.05, 0.14)
                            cyl_3d(sc, pd0, pd1, 0.045, 0.045, "KS010_QuayBasaltDE", segs=4, cap_top=False)
            elif bh.roof == "gable" and bh.floors == 1:
                # Cycle 9 Fix #3: small 2-storey gabled sheds get a subtle round attic oculus in street-facing gable
                add_gable_attic_oculus(sc, bh, bh.faces[shop_fk])
            built_map[tag] = bh
            built += 1
        else:
            skipped += 1
    print(f"  [{sc.name}] lod2 built={built} skipped={skipped}")
    return built, built_map


# ---------------------------------------------------------------------------
# Block C: Spitzhacke, Fulda south, Ahoi Bootsverleih, East urban blocks
# ---------------------------------------------------------------------------

def build_block_c(gt):
    name = "ks010_fulda_east"
    sc = MapScene(name=name, tiles=gt["sector"]["tiles"], anchor_xz=(7110.0, -6445.0), radius=250.0)
    register_ks010_mats(sc)
    print(f"[{name}] anchor_y={sc.anchor_y}")

    # --- 1. Fulda river (south half): NO opaque water sheet — live DriveSim 3.0.0 Sierra Water Engine! ---
    # Keep riverbanks clean & natural with terrain-hugging embankment path ribbons only.

    # --- 2. Spitzhacke (Claes Oldenburg) monumental tilted pickaxe at true OSM node (7070.01,-6487.49) ---
    # Oldenburg's documenta 7 icon stands on the grassy west bank right at the Fulda water's edge!
    sx, sz = 7070.01, -6487.49
    sy_terr = sc.ground_y(sx, sz)  # ~137.28
    # 3-stepped concrete island plinth buried deep (-1.5m) into sloping bank (water starts x~7076)
    box_w(sc, sx - 4.6, sx + 4.6, sz - 4.6, sz + 4.6, sy_terr - 1.6, sy_terr + 0.24, "KS010_SandstoneWarmDE")
    box_w(sc, sx - 3.5, sx + 3.5, sz - 3.5, sz + 3.5, sy_terr + 0.24, sy_terr + 0.74, "KS010_SandstoneDE")
    box_w(sc, sx - 2.45, sx + 2.45, sz - 2.45, sz + 2.45, sy_terr + 0.74, sy_terr + 1.22, "KS010_LightStoneDE")
    # 8 anchor bolts around shaft base
    for k in range(8):
        ang_b = 2.0 * math.pi * k / 8.0
        bx_b, bz_b = sx + math.cos(ang_b) * 1.50, sz + math.sin(ang_b) * 1.50
        cyl_3d(sc, (bx_b, sy_terr + 1.22, bz_b), (bx_b, sy_terr + 1.68, bz_b), 0.12, 0.12, "KS010_SpitzhackeDarkDE", segs=6, cap_top=True)
    # Bold monumental tilted shaft (~23.5 m long, 1.72 m diameter tapering to 1.36 m), leaning ESE over Fulda water (+x, +z)
    # Cycle 4: segmented into 5 weathered oxide/rust material bands with subtle proud relief steps
    y_sh0 = sy_terr + 1.12
    L_lean_xz = 11.4
    lean_u = (0.887, 0.462)  # unit horizontal direction over the river
    shaft_p0 = (sx, y_sh0, sz)
    shaft_p1 = (sx + lean_u[0] * L_lean_xz, y_sh0 + 22.85, sz + lean_u[1] * L_lean_xz)
    d_sh = (shaft_p1[0] - shaft_p0[0], shaft_p1[1] - shaft_p0[1], shaft_p1[2] - shaft_p0[2])
    dl_sh = math.sqrt(sum(v * v for v in d_sh))
    ax_u = (d_sh[0] / dl_sh, d_sh[1] / dl_sh, d_sh[2] / dl_sh)

    def shaft_pt(frac):
        return (shaft_p0[0] + d_sh[0] * frac, shaft_p0[1] + d_sh[1] * frac, shaft_p0[2] + d_sh[2] * frac)

    shaft_bands = [
        (0.00, 0.12, 0.86, 0.84, "KS010_SpitzhackeRustDarkDE"),
        (0.12, 0.24, 0.84, 0.80, "KS010_SpitzhackeDE"),
        (0.24, 0.36, 0.80, 0.775, "KS010_SpitzhackeRustLightDE"),
        (0.36, 0.48, 0.775, 0.745, "KS010_SpitzhackeRustMidDE"),
        (0.48, 0.60, 0.745, 0.72, "KS010_SpitzhackeDE"),
        (0.60, 0.72, 0.72, 0.695, "KS010_SpitzhackeRustDarkDE"),
        (0.72, 0.84, 0.695, 0.68, "KS010_SpitzhackeRustMidDE"),
        (0.84, 0.93, 0.68, 0.68, "KS010_SpitzhackeRustLightDE"),
        (0.93, 1.00, 0.68, 0.68, "KS010_SpitzhackeDE"),
    ]
    for (f0, f1, r0, r1, mb_sh) in shaft_bands:
        cyl_3d(sc, shaft_pt(f0), shaft_pt(f1), r0, r1, mb_sh, segs=12, cap_top=False)
    # Tapered sleeve collars & bolted flange rings along shaft for forged industrial silhouette
    for ci, (frac, rad, half_len, cmat) in enumerate((
        (0.12, 1.06, 0.34, "KS010_SpitzhackeDarkDE"),
        (0.30, 0.97, 0.22, "KS010_SpitzhackeFilletDE"),
        (0.42, 0.94, 0.28, "KS010_SpitzhackeDarkDE"),
        (0.58, 0.90, 0.20, "KS010_SpitzhackeFilletDE"),
        (0.72, 0.86, 0.28, "KS010_SpitzhackeDarkDE"),
        (0.90, 0.98, 0.24, "KS010_SpitzhackeFilletDE"),
        (0.96, 1.12, 0.42, "KS010_SpitzhackeDarkDE"),
    )):
        cp = shaft_pt(frac)
        cyl_3d(sc, (cp[0] - ax_u[0] * half_len, cp[1] - ax_u[1] * half_len, cp[2] - ax_u[2] * half_len),
               (cp[0] + ax_u[0] * half_len, cp[1] + ax_u[1] * half_len, cp[2] + ax_u[2] * half_len),
               rad, rad, cmat, segs=12, cap_top=True)
        # Flange end rims (slightly wider thin rings at both ends of each collar)
        for end_s in (-1.0, 1.0):
            ep = (cp[0] + ax_u[0] * end_s * half_len, cp[1] + ax_u[1] * end_s * half_len, cp[2] + ax_u[2] * end_s * half_len)
            cyl_3d(sc, (ep[0] - ax_u[0] * 0.06, ep[1] - ax_u[1] * 0.06, ep[2] - ax_u[2] * 0.06),
                   (ep[0] + ax_u[0] * 0.06, ep[1] + ax_u[1] * 0.06, ep[2] + ax_u[2] * 0.06),
                   rad + 0.07, rad + 0.07, "KS010_SpitzhackeFilletDE", segs=12, cap_top=True)
        # Cycle 7/10: localized rust-oxidized weld drips/streaks hanging beneath every collar segment
        # (3 streaks under main collars 0,2,4,6; 2 slender streaks under intermediate collars 1,3,5)
        streak_specs = (
            (
                (0.55 + ci * 0.31, 0.78 + 0.18 * (ci % 2), "KS010_SpitzhackeRustDarkDE", 0.085),
                (1.35 + ci * 0.47, 0.56 + 0.14 * (ci % 2), "KS010_SpitzhackeRustLightDE", 0.075),
                (2.15 + ci * 0.29, 0.92 + 0.12 * ((ci + 1) % 2), "KS010_SpitzhackeRustMidDE", 0.080),
            ) if ci in (0, 2, 4, 6) else (
                (0.95 + ci * 0.41, 0.62 + 0.10 * (ci % 2), "KS010_SpitzhackeRustDarkDE", 0.050),
                (2.55 + ci * 0.33, 0.74 + 0.12 * ((ci + 1) % 2), "KS010_SpitzhackeDarkDE", 0.045),
            )
        )
        if True:
            for sk_i, (ang_d, len_d, mat_d, hw_d) in enumerate(streak_specs):
                # local basis perpendicular to shaft axis
                up_ref = (1.0, 0.0, 0.0) if abs(ax_u[1]) > 0.85 else (0.0, 1.0, 0.0)
                rx = (ax_u[1] * up_ref[2] - ax_u[2] * up_ref[1], ax_u[2] * up_ref[0] - ax_u[0] * up_ref[2], ax_u[0] * up_ref[1] - ax_u[1] * up_ref[0])
                rl = math.sqrt(sum(v * v for v in rx)) or 1.0
                rx = (rx[0] / rl, rx[1] / rl, rx[2] / rl)
                ry = (ax_u[1] * rx[2] - ax_u[2] * rx[1], ax_u[2] * rx[0] - ax_u[0] * rx[2], ax_u[0] * rx[1] - ax_u[1] * rx[0])
                r_dir = (rx[0] * math.cos(ang_d) + ry[0] * math.sin(ang_d),
                         rx[1] * math.cos(ang_d) + ry[1] * math.sin(ang_d),
                         rx[2] * math.cos(ang_d) + ry[2] * math.sin(ang_d))
                t_dir = (-ax_u[1] * r_dir[2] + ax_u[2] * r_dir[1],
                         -ax_u[2] * r_dir[0] + ax_u[0] * r_dir[2],
                         -ax_u[0] * r_dir[1] + ax_u[1] * r_dir[0])
                tl = math.sqrt(sum(v * v for v in t_dir)) or 1.0
                t_dir = (t_dir[0] / tl, t_dir[1] / tl, t_dir[2] / tl)
                r_surf = rad + 0.012
                start_p = (cp[0] - ax_u[0] * half_len * 0.55 + r_dir[0] * r_surf,
                           cp[1] - ax_u[1] * half_len * 0.55 + r_dir[1] * r_surf,
                           cp[2] - ax_u[2] * half_len * 0.55 + r_dir[2] * r_surf)
                end_p = (start_p[0] - ax_u[0] * len_d + r_dir[0] * 0.015,
                         start_p[1] - ax_u[1] * len_d + r_dir[1] * 0.015,
                         start_p[2] - ax_u[2] * len_d + r_dir[2] * 0.015)
                a0 = (start_p[0] + t_dir[0] * hw_d, start_p[1] + t_dir[1] * hw_d, start_p[2] + t_dir[2] * hw_d)
                a1 = (start_p[0] - t_dir[0] * hw_d * 0.8, start_p[1] - t_dir[1] * hw_d * 0.8, start_p[2] - t_dir[2] * hw_d * 0.8)
                b0 = (end_p[0] + t_dir[0] * hw_d * 0.25, end_p[1] + t_dir[1] * hw_d * 0.25, end_p[2] + t_dir[2] * hw_d * 0.25)
                b1 = (end_p[0] - t_dir[0] * hw_d * 0.20, end_p[1] - t_dir[1] * hw_d * 0.20, end_p[2] - t_dir[2] * hw_d * 0.20)
                quad_w(sc, a0, a1, b1, b0, mat_d, out_w=(r_dir[0], r_dir[1], r_dir[2]))

    # Bold forged-slab sweeping crescent pickaxe head (~14.6 m span, 2.5 m deep blade, 1.24 m solid slab thickness)
    # Symmetric crescent arcing downward on both sides of the shaft eye, perpendicular to lean plane.
    head_c = shaft_p1
    w_horiz = (-lean_u[1], 0.0, lean_u[0])          # horizontal axis across the crescent blade
    thick_dir = (lean_u[0], 0.0, lean_u[1])         # slab thickness direction (perpendicular to blade plane)
    up_v = (0.0, 1.0, 0.0)
    s_vals = [-7.4, -6.1, -4.7, -3.1, -1.5, 0.0, 1.5, 3.1, 4.7, 6.1, 7.4]
    head_pts = []
    hw_list = []
    ht_list = []
    wd_list = []
    for s in s_vals:
        # Parabolic downward sweep of the pickaxe crescent (tips drop ~3.0 m below eye)
        drop = -0.055 * (s * s)
        # Slight lateral bow forward/back along lean direction for dynamic curve
        bow = 0.012 * (s * s)
        pt = (
            head_c[0] + w_horiz[0] * s + thick_dir[0] * bow,
            head_c[1] + drop,
            head_c[2] + w_horiz[2] * s + thick_dir[2] * bow,
        )
        head_pts.append(pt)
        as_ = abs(s)
        # Blade depth (in-plane width) & slab thickness tapering symmetrically to forged points
        if as_ < 0.5:
            hw, ht = 1.18, 0.64
        elif as_ < 3.5:
            hw, ht = 1.38, 0.58
        elif as_ < 5.0:
            hw, ht = 1.18, 0.48
        elif as_ < 6.4:
            hw, ht = 0.82, 0.34
        else:
            hw, ht = 0.06, 0.05
        hw_list.append(hw)
        ht_list.append(ht)
        # Local blade-plane width direction (perp to crescent tangent within blade plane)
        m_slope = -0.11 * s
        nl = math.hypot(1.0, m_slope)
        wd = (
            w_horiz[0] * (m_slope / nl) + 0.0,
            1.0 / nl,
            w_horiz[2] * (m_slope / nl),
        )
        wd_list.append(wd)

    def head_mat(i, k):
        # Weathered oxide/rust mottling along crescent segments & dark forged bevel edges (k=0..7)
        if k in (0, 3, 4, 7):
            return "KS010_SpitzhackeRustDarkDE" if (i % 2 == 0) else "KS010_SpitzhackeDE"
        if abs(i - 4) <= 1:
            return "KS010_SpitzhackeRustMidDE" if (k in (1, 6)) else "KS010_SpitzhackeDE"
        if k in (1, 6):
            return ("KS010_SpitzhackeRustLightDE", "KS010_SpitzhackeRustMidDE", "KS010_SpitzhackeDE", "KS010_SpitzhackeRustDarkDE")[i % 4]
        if i % 3 == 1:
            return "KS010_SpitzhackeRustMidDE"
        if i % 3 == 2:
            return "KS010_SpitzhackeRustDarkDE"
        return "KS010_SpitzhackeRustLightDE" if (i % 2 == 0) else "KS010_SpitzhackeDE"

    sweep_beveled_slab(sc, head_pts, hw_list, ht_list, wd_list, thick_dir, head_mat)
    # Cycle 10: subtle vertical rust-drip streaks hanging from the crescent blade underside (4 localized drips)
    for sk_i, (i_seg, frac_t, len_s, w_s, mat_s) in enumerate((
        (2, 0.28, 0.95, 0.11, "KS010_SpitzhackeRustDarkDE"),
        (3, 0.65, 1.25, 0.13, "KS010_SpitzhackeRustDarkDE"),
        (6, 0.38, 1.05, 0.12, "KS010_SpitzhackeDarkDE"),
        (7, 0.60, 0.82, 0.10, "KS010_SpitzhackeRustMidDE"),
    )):
        p_a = head_pts[i_seg]
        p_b = head_pts[i_seg + 1]
        # Interpolate bottom edge of crescent blade at frac_t along thickness face +thick_dir
        pc = (p_a[0] + (p_b[0] - p_a[0]) * frac_t + thick_dir[0] * (ht_list[i_seg] + 0.02),
              p_a[1] + (p_b[1] - p_a[1]) * frac_t - hw_list[i_seg] * 0.92,
              p_a[2] + (p_b[2] - p_a[2]) * frac_t + thick_dir[2] * (ht_list[i_seg] + 0.02))
        sd = (0.18 * (1 if sk_i % 2 == 0 else -1), -1.0, 0.10)
        sdl = math.sqrt(sum(v * v for v in sd))
        sd = (sd[0] / sdl, sd[1] / sdl, sd[2] / sdl)
        s_t = (-sd[2], 0.0, sd[0])
        stl = math.sqrt(sum(v * v for v in s_t)) or 1.0
        s_t = (s_t[0] / stl, 0.0, s_t[2] / stl)
        q0 = (pc[0] + s_t[0] * w_s, pc[1], pc[2] + s_t[2] * w_s)
        q1 = (pc[0] - s_t[0] * w_s, pc[1], pc[2] - s_t[2] * w_s)
        q2 = (pc[0] - s_t[0] * w_s * 0.3 + sd[0] * len_s, pc[1] + sd[1] * len_s, pc[2] - s_t[2] * w_s * 0.3 + sd[2] * len_s)
        q3 = (pc[0] + s_t[0] * w_s * 0.3 + sd[0] * len_s, pc[1] + sd[1] * len_s, pc[2] + s_t[2] * w_s * 0.3 + sd[2] * len_s)
        quad_w(sc, q0, q1, q2, q3, mat_s, out_w=(thick_dir[0], 0.0, thick_dir[2]))
    # Heavy cast eye collar wrapping shaft-head junction (octagonal boss)
    cyl_3d(sc, (head_c[0] - thick_dir[0] * 0.95, head_c[1], head_c[2] - thick_dir[2] * 0.95),
           (head_c[0] + thick_dir[0] * 0.95, head_c[1] + 0.1, head_c[2] + thick_dir[2] * 0.95),
           1.18, 1.18, "KS010_SpitzhackeDarkDE", segs=10, cap_top=True)
    # --- Weld fillet beads & gusset relief around shaft/eye junction ---
    # Upper & lower fillet weld rings hugging shaft where it enters the eye boss
    eye_bot = shaft_pt(0.925)
    eye_top = shaft_pt(0.985)
    for weld_p, wrad in ((eye_bot, 0.92), (eye_top, 0.88)):
        cyl_3d(sc, (weld_p[0] - ax_u[0] * 0.10, weld_p[1] - ax_u[1] * 0.10, weld_p[2] - ax_u[2] * 0.10),
               (weld_p[0] + ax_u[0] * 0.10, weld_p[1] + ax_u[1] * 0.10, weld_p[2] + ax_u[2] * 0.10),
               wrad, wrad, "KS010_SpitzhackeFilletDE", segs=12, cap_top=True)
    # 6 radial forged fillet gusset ribs fanning from shaft collar into crescent eye boss
    for gk in range(6):
        ang_g = gk * (math.pi / 3.0) + 0.25
        # radial outward direction in plane perpendicular to shaft axis (approx thick_dir & w_horiz combo)
        gx = thick_dir[0] * math.cos(ang_g) + w_horiz[0] * math.sin(ang_g)
        gz = thick_dir[2] * math.cos(ang_g) + w_horiz[2] * math.sin(ang_g)
        p_in = (head_c[0] + gx * 0.55, head_c[1] - 0.35, head_c[2] + gz * 0.55)
        p_out = (head_c[0] + gx * 1.18, head_c[1] - 0.05, head_c[2] + gz * 1.18)
        p_top = (head_c[0] + gx * 1.02, head_c[1] + 0.72, head_c[2] + gz * 1.02)
        # Triangular fillet gusset web (two faces)
        tx = -gz
        tz = gx
        hw_g = 0.075
        q0a = (p_in[0] - tx * hw_g, p_in[1], p_in[2] - tz * hw_g)
        q0b = (p_in[0] + tx * hw_g, p_in[1], p_in[2] + tz * hw_g)
        q1a = (p_out[0] - tx * hw_g, p_out[1], p_out[2] - tz * hw_g)
        q1b = (p_out[0] + tx * hw_g, p_out[1], p_out[2] + tz * hw_g)
        q2a = (p_top[0] - tx * hw_g, p_top[1], p_top[2] - tz * hw_g)
        q2b = (p_top[0] + tx * hw_g, p_top[1], p_top[2] + tz * hw_g)
        out_f = (gx, 0.25, gz)
        quad_w(sc, q0a, q1a, q2a, q2a, "KS010_SpitzhackeFilletDE", out_w=out_f) if False else None
        tri_w(sc, q0a, q1a, q2a, "KS010_SpitzhackeFilletDE", out_w=out_f)
        tri_w(sc, q0b, q2b, q1b, "KS010_SpitzhackeFilletDE", out_w=out_f)
        quad_w(sc, q0a, q0b, q1b, q1a, "KS010_SpitzhackeFilletDE", out_w=(-tx, 0.0, -tz))
        quad_w(sc, q0a, q0b, q2b, q2a, "KS010_SpitzhackeFilletDE", out_w=(tx, 0.0, tz))
    # 2 bolster plates/bolts on both faces of the eye boss
    for side_t in (-1.0, 1.0):
        bpt = (head_c[0] + thick_dir[0] * side_t * 0.98, head_c[1] + 0.05, head_c[2] + thick_dir[2] * side_t * 0.98)
        cyl_3d(sc, bpt, (bpt[0] + thick_dir[0] * side_t * 0.14, bpt[1], bpt[2] + thick_dir[2] * side_t * 0.14),
               0.56, 0.50, "KS010_SpitzhackeDarkDE", segs=8, cap_top=True)
        # Weld fillet ring & hex bolt studs around bolster plate
        cyl_3d(sc, (bpt[0] + thick_dir[0] * side_t * 0.04, bpt[1], bpt[2] + thick_dir[2] * side_t * 0.04),
               (bpt[0] + thick_dir[0] * side_t * 0.12, bpt[1], bpt[2] + thick_dir[2] * side_t * 0.12),
               0.62, 0.62, "KS010_SpitzhackeFilletDE", segs=8, cap_top=True)
        for bk in range(6):
            ba = 2.0 * math.pi * bk / 6.0
            bx = bpt[0] + math.cos(ba) * 0.34 + thick_dir[0] * side_t * 0.16
            bz = bpt[2] + math.sin(ba) * 0.34 + thick_dir[2] * side_t * 0.16
            cyl_3d(sc, (bx, bpt[1] + math.sin(ba) * 0.34, bz),
                   (bx + thick_dir[0] * side_t * 0.08, bpt[1] + math.sin(ba) * 0.34, bz + thick_dir[2] * side_t * 0.08),
                   0.085, 0.085, "KS010_SpitzhackeRustLightDE", segs=5, cap_top=True)
    # Viewing plaza gravel apron & bollards/benches safely west/south on dry bank
    apron_pts = [(7060.5, -6496.0), (7068.5, -6495.0), (7070.5, -6480.0), (7063.5, -6479.0)]
    quad_w(sc, (apron_pts[0][0], sc.ground_y(*apron_pts[0]) + 0.06, apron_pts[0][1]),
           (apron_pts[1][0], sc.ground_y(*apron_pts[1]) + 0.06, apron_pts[1][1]),
           (apron_pts[2][0], sc.ground_y(*apron_pts[2]) + 0.06, apron_pts[2][1]),
           (apron_pts[3][0], sc.ground_y(*apron_pts[3]) + 0.06, apron_pts[3][1]),
           "KS010_GravelDE", out_w=(0.0, 1.0, 0.0))
    for (bx, bz) in [(sx - 4.2, sz - 3.2), (sx - 4.2, sz + 3.2), (sx + 4.2, sz - 3.4), (sx + 4.2, sz + 3.4)]:
        if not sc.is_asphalt(bx, bz):
            safe_bollard(sc, bx, bz)
    safe_bench(sc, 7061.5, -6481.5, yaw=math.radians(75))
    safe_bench(sc, 7062.5, -6493.0, yaw=math.radians(105))

    # --- 3. West-bank riverside promenade + stone riverbank revetment walls (Blocks C/D) ---
    prom_w = [(7058.0, -6508.0), (7060.0, -6492.0), (7061.0, -6474.0), (7060.0, -6455.0),
              (7058.5, -6438.0), (7055.0, -6420.0), (7052.5, -6402.0), (7050.5, -6388.0), (7048.5, -6376.0)]
    add_ground_strip(sc, prom_w, 3.6, "KS010_GravelDE", step=7.0)
    # Stone riverbank revetment walls along the true Fulda bank crests (buried skirts, zero asphalt hits)
    rev_cw = [(7070.0, -6508.0), (7070.0, -6495.0), (7071.5, -6480.0), (7070.5, -6465.0),
              (7069.5, -6450.0), (7067.0, -6435.0), (7062.0, -6420.0), (7060.0, -6405.0),
              (7059.0, -6390.0), (7058.0, -6375.0), (7057.0, -6368.0)]
    n_rev = add_bank_revetment(sc, rev_cw, mat_wall="KS010_RiverstoneDE", mat_cap="KS010_SandstoneDE",
                               width=1.0, wall_h=0.72, water_side_sign=-1.0)
    rev_ce1 = [(7149.0, -6508.0), (7149.0, -6495.0), (7149.0, -6480.0), (7147.0, -6468.0)]
    n_rev += add_bank_revetment(sc, rev_ce1, mat_wall="KS010_RiverstoneDE", mat_cap="KS010_QuayBasaltDE",
                                width=1.0, wall_h=0.72, water_side_sign=1.0, cap_overhang=0.09, add_courses=True)
    # Stone revetment & riprap wrapping the Ahoi! Bootsverleih jetty root (east bank z -6468..-6450, x 7144..7152)
    rev_jr_n = [(7147.0, -6468.0), (7146.0, -6465.5), (7145.0, -6463.0)]
    n_rev += add_bank_revetment(sc, rev_jr_n, mat_wall="KS010_RiverstoneDE", mat_cap="KS010_SandstoneDE",
                                width=0.95, wall_h=0.62, water_side_sign=1.0, cap_overhang=0.09, mat_cap_fascia="KS010_QuayBasaltDE", add_courses=True)
    rev_jr_s = [(7144.2, -6456.5), (7144.0, -6454.0), (7144.5, -6450.0)]
    n_rev += add_bank_revetment(sc, rev_jr_s, mat_wall="KS010_RiverstoneDE", mat_cap="KS010_SandstoneDE",
                                width=0.95, wall_h=0.62, water_side_sign=1.0, cap_overhang=0.09, mat_cap_fascia="KS010_QuayBasaltDE", add_courses=True)
    # Jetty-root wing stone edging along both edges of the timber walkway from bank crest to Ahoi boathouse
    rev_jr_wing = [(7150.5, -6462.8), (7162.0, -6462.8), (7178.0, -6462.8)]
    n_rev += add_bank_revetment(sc, rev_jr_wing, mat_wall="KS010_RiverstoneDE", mat_cap="KS010_QuayBasaltDE",
                                width=0.80, wall_h=0.46, water_side_sign=1.0, cap_overhang=0.08, add_courses=True)
    rev_jr_wing_s = [(7150.5, -6457.2), (7162.0, -6457.2), (7178.0, -6457.2)]
    n_rev += add_bank_revetment(sc, rev_jr_wing_s, mat_wall="KS010_RiverstoneDE", mat_cap="KS010_QuayBasaltDE",
                                width=0.80, wall_h=0.46, water_side_sign=-1.0, cap_overhang=0.08, add_courses=True)
    rev_ce2 = [(7145.0, -6450.0), (7144.5, -6435.0), (7143.0, -6420.0), (7141.0, -6405.0),
               (7139.0, -6390.0), (7136.0, -6375.0), (7134.0, -6368.0)]
    n_rev += add_bank_revetment(sc, rev_ce2, mat_wall="KS010_RiverstoneDE", mat_cap="KS010_QuayBasaltDE",
                                width=1.0, wall_h=0.72, water_side_sign=1.0, cap_overhang=0.09, add_courses=True)
    # Riprap river boulders scattered along west-bank Spitzhacke shallow && Ahoi jetty root
    nr_w = add_river_riprap(sc, [(7070.5, -6504.0), (7071.5, -6494.0), (7072.0, -6484.0), (7071.0, -6474.0)], n_per_seg=2, seed=41)
    nr_e = add_river_riprap(sc, [(7146.5, -6467.0), (7145.5, -6462.0), (7145.0, -6457.0), (7145.5, -6452.0)], n_per_seg=2, seed=43)
    print(f"  [{name}] riverbank revetment segments placed={n_rev} riprap={nr_w+nr_e}")

    # --- 4. East bank promenade + Ahoi Bootsverleih jetty & boats ---
    prom_e = [(7164.0, -6510.0), (7160.0, -6485.0), (7158.0, -6460.0), (7155.0, -6435.0),
              (7154.0, -6405.0), (7156.0, -6380.0)]
    add_ground_strip(sc, prom_e, 3.8, "KS010_GravelDE", step=8.0)
    # Cycle 7: gravel service apron wrapping Ahoi boathouse west front & east/south margins (hides grass sliver)
    add_ground_strip(sc, [(7178.5, -6474.0), (7178.5, -6439.5)], 7.2, "KS010_GravelDE", step=12.0)
    # Timber jetty extending west from Ahoi boathouse bank (~x=7160) into river toward x=7122
    jy = 138.35
    jy_end = 138.05
    # walk plank from bank x=7182 to x=7154, then pier over water x=7154 to 7122 at y=137.35
    box_w(sc, 7154.0, 7182.0, -6462.0, -6458.0, 137.6, 138.4, "KS010_TimberDE")
    box_w(sc, 7122.0, 7156.0, -6461.4, -6458.6, 137.15, 137.30, "KS010_TimberDE")
    for (px, pz) in [(7125.0, -6461.5), (7125.0, -6458.5), (7133.0, -6461.5), (7133.0, -6458.5),
                     (7141.0, -6461.5), (7141.0, -6458.5), (7149.0, -6461.5), (7149.0, -6458.5)]:
        box_w(sc, px - 0.16, px + 0.16, pz - 0.16, pz + 0.16, 135.4, 137.55, "KS010_TimberDE")
    # 3 moored sculpted wooden rowboats & 2 blue-canopy pedal-boats alongside the Ahoi jetty (zero levitation, sitting at water level)
    # Classic wooden rowboats with curved clinker hulls, thwarts & oars
    add_rowboat(sc, 7134.0, -6453.2, 12.0, water_y=136.26, style="rowboat", hull_mat="KS010_TimberDE", accent_mat="KS010_AhoiBlueDE")
    add_rowboat(sc, 7142.4, -6468.2, -22.0, water_y=136.26, style="rowboat", hull_mat="KS010_SandstoneWarmDE", accent_mat="KS010_AhoiYellowDE")
    add_rowboat(sc, 7126.8, -6446.0, 42.0, water_y=136.26, style="rowboat", hull_mat="KS010_TimberDE", accent_mat="KS010_LifebuoyRedDE")
    # 2 Ahoi pedal-boats with twin pontoons & blue/white striped canopies moored at jetty
    add_rowboat(sc, 7129.8, -6466.6, 18.0, water_y=136.26, style="pedalboat", hull_mat="KS010_LightStoneDE", accent_mat="KS010_AhoiBlueDE")
    add_rowboat(sc, 7147.2, -6448.4, -14.0, water_y=136.26, style="pedalboat", hull_mat="KS010_LightStoneDE", accent_mat="KS010_AhoiBlueDE")
    # Cycle 5: Ahoi! Bootsverleih riverside cafe terrace deck on timber pilings + bistro tables, parasols & lifebuoy posts
    y_deck_ah = 138.36
    box_w(sc, 7162.6, 7178.6, -6472.6, -6441.2, y_deck_ah - 0.26, y_deck_ah, "KS010_TimberDE")
    # Cycle 6 Fix #4: weathered timber plank seams on cafe deck surface (subtle alternating board strips, 1 quad per plank seam)
    px_seam = 7163.35
    while px_seam < 7178.25:
        quad_w(sc, (px_seam - 0.045, y_deck_ah + 0.008, -6472.45), (px_seam + 0.045, y_deck_ah + 0.008, -6472.45),
               (px_seam + 0.045, y_deck_ah + 0.008, -6441.35), (px_seam - 0.045, y_deck_ah + 0.008, -6441.35),
               "KS010_DeckWoodLightDE", out_w=(0.0, 1.0, 0.0))
        px_seam += 0.72
    # Edge fascia beams (weathered timber + sandstone curb trim)
    box_w(sc, 7162.3, 7178.9, -6472.8, -6472.4, y_deck_ah - 0.34, y_deck_ah + 0.02, "KS010_SandstoneWarmDE")
    box_w(sc, 7162.3, 7178.9, -6441.4, -6441.0, y_deck_ah - 0.34, y_deck_ah + 0.02, "KS010_SandstoneWarmDE")
    box_w(sc, 7162.3, 7162.7, -6472.8, -6441.0, y_deck_ah - 0.34, y_deck_ah + 0.02, "KS010_DeckWoodLightDE")
    # Grounded timber support pilings under deck margins (buried well below local terrain 137.95..138.30)
    for px in (7164.2, 7171.2, 7178.0):
        for pz in (-6472.0, -6457.5, -6441.8):
            box_w(sc, px - 0.14, px + 0.14, pz - 0.14, pz + 0.14, 136.2, y_deck_ah - 0.24, "KS010_TimberDE")
    # Cycle 6 Fix #4: Weathered timber/steel deck perimeter railing (west river edge with jetty opening + N/S edges)
    y_rail_top = y_deck_ah + 1.02
    # West river-facing railing runs (gap z -6462.3..-6457.7 for Ahoi jetty walkway)
    for (za_r, zb_r) in ((-6472.5, -6462.3), (-6457.7, -6441.3)):
        # Top handrail & lower rail
        box_w(sc, 7162.5, 7162.68, za_r, zb_r, y_rail_top - 0.06, y_rail_top, "KS010_DeckWoodLightDE")
        box_w(sc, 7162.54, 7162.66, za_r, zb_r, y_deck_ah + 0.24, y_deck_ah + 0.29, "KS010_QuayBasaltDE")
        # Posts every ~2.2 m + slim vertical balusters
        n_p_r = max(2, int(round((zb_r - za_r) / 2.2)))
        for kp in range(n_p_r + 1):
            zp = za_r + (zb_r - za_r) * kp / n_p_r
            box_w(sc, 7162.48, 7162.72, zp - 0.065, zp + 0.065, y_deck_ah, y_rail_top, "KS010_TimberDE")
        n_b_r = max(4, int(round((zb_r - za_r) / 0.95)))
        for kb in range(1, n_b_r):
            zb = za_r + (zb_r - za_r) * kb / n_b_r
            box_w(sc, 7162.54, 7162.63, zb - 0.028, zb + 0.028, y_deck_ah + 0.29, y_rail_top - 0.06, "KS010_QuayBasaltDE")
    # North & south deck perimeter railing along z=-6472.55 and z=-6441.25
    for z_ra in (-6472.55, -6441.25):
        box_w(sc, 7162.5, 7178.7, z_ra - 0.07, z_ra + 0.07, y_rail_top - 0.06, y_rail_top, "KS010_DeckWoodLightDE")
        box_w(sc, 7162.5, 7178.7, z_ra - 0.05, z_ra + 0.05, y_deck_ah + 0.24, y_deck_ah + 0.29, "KS010_QuayBasaltDE")
        for xp in (7162.6, 7166.6, 7170.6, 7174.6, 7178.6):
            box_w(sc, xp - 0.065, xp + 0.065, z_ra - 0.10, z_ra + 0.10, y_deck_ah, y_rail_top, "KS010_TimberDE")
        for kb in range(1, 17):
            xb = 7162.6 + kb * (16.0 / 17.0)
            box_w(sc, xb - 0.028, xb + 0.028, z_ra - 0.04, z_ra + 0.04, y_deck_ah + 0.29, y_rail_top - 0.06, "KS010_QuayBasaltDE")
    # 8 cafe terrace table + 2 bistro chairs + canvas parasols spaced across Ahoi deck (clear of jetty walkway z=-6462..-6458)
    for idx_c, (cx_c, cz_c, yaw_c, ym_c) in enumerate((
        (7168.8, -6471.4, 0.0, "KS010_CafeCanvasDE"),
        (7176.2, -6470.8, 20.0, "KS010_CafeCanvasRedDE"),
        (7168.6, -6465.6, 45.0, "KS010_CafeCanvasRedDE"),
        (7176.4, -6465.4, 10.0, "KS010_CafeCanvasDE"),
        (7168.8, -6453.4, 35.0, "KS010_CafeCanvasDE"),
        (7176.2, -6453.0, 0.0, "KS010_CafeCanvasRedDE"),
        (7168.6, -6446.0, 25.0, "KS010_CafeCanvasRedDE"),
        (7176.4, -6445.4, -15.0, "KS010_CafeCanvasDE"),
    )):
        add_cafe_set(sc, cx_c, cz_c, y_deck_ah, yaw_deg=yaw_c, parasol_mat=ym_c, with_parasol=True)
    # Lifebuoy rescue posts at jetty root (both sides) & north bank walkway
    add_lifebuoy_post(sc, 7162.8, -6464.6, yaw_deg=180.0, base_y=y_deck_ah)
    add_lifebuoy_post(sc, 7151.2, -6464.4, yaw_deg=210.0)
    add_lifebuoy_post(sc, 7145.8, -6428.0, yaw_deg=180.0)

    # Cycle 7/8: Ahoi! café deck life props (standing bar tables + folded parasol rack + grounded rope bollards)
    # Micro-checked spacing vs the 8 café sets (nearest center distance 4.11 m; 2.29 m clear beyond parasol+table radii)
    for (tx_b, tz_b) in ((7172.5, -6469.0), (7172.4, -6456.8), (7172.4, -6448.0)):
        add_standing_bar_table(sc, tx_b, tz_b, y_deck_ah)
    add_folded_parasol_rack(sc, 7172.6, -6443.0, y_deck_ah, yaw_deg=0.0)
    # Weathered rope bollards flanking the jetty deck opening (inside rail, NOT intersecting rail) & along riverbank path
    # Bank bollards sample exact FSB terrain so none sink underground or float!
    rope_bollards = [
        (7163.35, -6463.35, y_deck_ah, y_deck_ah + 1.02),   # deck corner north of jetty opening
        (7163.35, -6456.65, y_deck_ah, y_deck_ah + 1.02),   # deck corner south of jetty opening
        (7158.4, -6463.35, None, None),                      # bank path north
        (7158.8, -6456.75, None, None),                      # bank path south
        (7151.8, -6463.35, None, None),                      # jetty-root bank north
        (7151.8, -6456.65, None, None),                      # jetty-root bank south
    ]
    rb_tops = []
    for (rb_x, rb_z, rb_y0, rb_y1) in rope_bollards:
        if rb_y0 is None:
            gy_b = sc.ground_y(rb_x, rb_z)
            rb_y0 = gy_b - 0.06
            rb_y1 = gy_b + 0.94
        add_rope_bollard(sc, rb_x, rb_z, rb_y0, rb_y1, coil_d=0.22, n_coils=2)
        rb_tops.append((rb_x, rb_y1 - 0.16, rb_z))
    # Sagging mooring rope spans linking jetty-root bank -> deck corners -> riverside bank bollards
    add_rope_span(sc, rb_tops[2], rb_tops[0], sag=0.26, r=0.022, n_seg=3)
    add_rope_span(sc, rb_tops[3], rb_tops[1], sag=0.26, r=0.022, n_seg=3)
    add_rope_span(sc, rb_tops[4], rb_tops[2], sag=0.22, r=0.020, n_seg=3)
    add_rope_span(sc, rb_tops[5], rb_tops[3], sag=0.22, r=0.020, n_seg=3)
    # Rope coils wrapped around 2 existing timber jetty-root rail posts (actual rail post z positions!)
    for (rx_c, rz_c) in ((7162.6, -6464.34), (7162.6, -6455.36)):
        add_rope_coil(sc, rx_c, rz_c, y_deck_ah + 0.56, r_outer=0.18, h=0.14)

    # --- 4b. Cycle 7 bespoke Ahoi! Bootsverleih & Café boathouse (replaces generic LoD2 shell; rich timber front, sign, striped awning) ---
    add_ahoi_boathouse(sc)

    # --- 5. Matched LoD2 urban blocks in C with ground-floor shopfronts, canopies & balconies ---
    # Cycle 5: also claims 3 nearby boundary blocks (00xfZQ, 00xg2N, 00xfY3) to balance GLB byte budgets across Block C/D
    _, c_map = add_lod2_urban(
        sc, gt, (6996.0, 7249.0, -6519.0, -6340.0),
        skip_ids={"xfVJ"},
        shop_ids={"xfZL", "xfZR", "xfYU", "xfZU", "xfYR", "xfZQ", "xfY3", "xg2N", "xfZz", "xfYO"},
        balcony_ids={"xfZL", "xfZU", "xfYU", "xfZR", "xfZz", "xfZQ", "xfYR", "xfYO", "xfYY", "00xg8K"},
        entry_ids={"xfZz", "xfYR", "xfYO", "xfYX", "xfVK", "xfVI", "xfY3", "xg2N"},
        accent_style="C",
    )
    # Cycle 5/6: Flush-seated parked cars along eastern residential street & An der Karlsaue south (0 road_hits, 0 wheel_sink, 0 levitation)
    # Cycle 6: all 11 cars re-seated on verified FSB-flat pads (max wheel/body ground spread <= 0.015 m)
    for (c_x, c_z, c_yaw, c_style, c_col) in (
        (7234.2, -6497.7, 90.0, "sedan", (192, 195, 198)),
        (7235.1, -6468.2, 90.0, "wagon", (62, 72, 94)),
        (7235.8, -6450.8, 90.0, "sedan", (166, 42, 36)),
        (7236.6, -6434.1, 90.0, "sedan", (222, 224, 224)),
        (7237.3, -6425.7, 90.0, "van", (44, 48, 54)),
        (7238.2, -6408.9, 90.0, "sedan", (148, 42, 36)),
        (7239.6, -6396.7, 90.0, "sedan", (186, 188, 192)),
        (7232.8, -6481.3, 0.0, "sedan", (58, 96, 74)),
        (7231.8, -6473.0, 0.0, "wagon", (196, 198, 202)),
        (7234.0, -6488.0, -62.0, "sedan", (142, 146, 152)),
        (7023.8, -6422.5, 90.0, "sedan", (68, 76, 88)),
    ):
        gy_c = sc.ground_y(c_x, c_z)
        sc.add_parked_car((c_x, c_z), c_yaw, style=c_style, color=c_col, base_y_override=gy_c)
    # Cycle 4: residential door plaques on eastern apartment blocks + street-level bike racks & bollards
    plaque_tags_c = {"xfZL", "xfZR", "xfYU", "xfZU", "xfZz", "xfYR", "xfYY", "xfYO"}
    for p_i, (tag, bh) in enumerate(c_map.items()):
        if _tag_in(tag, plaque_tags_c) and bh is not None:
            fkeys = [str(i) for i in range(bh.n_edges)]
            prim_fk = max(fkeys, key=lambda k: bh.faces[k]["L"])
            fr_p = bh.faces[prim_fk]
            # place plaque just beside the primary shopfront/entry door
            u_plq = min(max(1.35, fr_p["L"] * 0.16), fr_p["L"] * 0.5 - 1.2)
            add_door_plaque(sc, fr_p, u_plq, bh.plinth_top_y + 1.88, style="brass" if (p_i % 2 == 0) else "blue")
            # second smaller unit number plaque farther along facade
            if fr_p["L"] > 13.0:
                add_door_plaque(sc, fr_p, fr_p["L"] * 0.80, bh.plinth_top_y + 1.88, style="blue" if (p_i % 2 == 0) else "brass")
    # Curated street-side bike racks & bollards (all verified clean of GM_ASPHALT & building footprints)
    for (rx, rz, ydeg, nlp) in (
        (7212.0, -6435.0, 92.0, 2), (7212.0, -6414.0, 92.0, 2), (7212.0, -6395.0, 92.0, 2),
        (7212.0, -6372.0, 92.0, 2), (7211.0, -6456.0, 92.0, 2), (7209.0, -6488.0, 92.0, 2), (7208.0, -6505.0, 92.0, 2),
    ):
        add_bike_rack(sc, rx, rz, yaw_deg=ydeg, n_loops=nlp)
    for (bx, bz) in (
        (7151.0, -6464.6), (7151.0, -6455.4), (7190.0, -6425.0),
        (7154.0, -6514.0), (7198.0, -6510.0), (7182.0, -6512.0),
    ):
        add_slim_bollard(sc, bx, bz)
    # Ahoi! Bootsverleih: old generic boarding canopy & sign facade removed — bespoke add_ahoi_boathouse() now provides full detailing.

    # --- 6. Trees, benches, lamps in Block C (Cycle 5: denser riverside linden/oak rows) ---
    tree_pts_c = [
        (7054.0, -6504.0, "linden", 0.95), (7058.0, -6484.0, "linden", 1.0),
        (7050.0, -6448.0, "linden", 0.95), (7048.0, -6412.0, "oak", 1.0),
        (7044.0, -6386.0, "linden", 0.95),
        (7168.0, -6500.0, "linden", 1.0), (7166.0, -6475.0, "linden", 0.95),
        (7163.0, -6425.0, "linden", 1.0), (7162.0, -6395.0, "oak", 1.0),
        (7185.0, -6488.0, "linden", 0.95), (7212.0, -6438.0, "linden", 0.9),
        # Cycle 5 additions: west bank & east Fulda promenade framing trees
        (7052.0, -6512.0, "linden", 0.95), (7052.0, -6478.0, "linden", 0.95),
        (7040.0, -6464.0, "linden", 0.95), (7042.0, -6440.0, "oak", 0.95),
        (7040.0, -6426.0, "linden", 0.95), (7038.0, -6404.0, "oak", 0.95),
        (7036.0, -6390.0, "linden", 0.95), (7026.0, -6402.0, "oak", 0.95),
        (7012.0, -6412.0, "linden", 0.95), (7006.0, -6438.0, "oak", 0.95),
        (7008.0, -6492.0, "linden", 0.95), (7170.0, -6512.0, "linden", 0.95),
        (7176.0, -6482.0, "oak", 0.95), (7194.0, -6510.0, "oak", 0.95),
        (7168.0, -6430.0, "linden", 0.95), (7164.0, -6412.0, "oak", 0.95),
        (7164.0, -6402.0, "linden", 0.95),
    ]
    for (tx, tz, sp, scl) in tree_pts_c:
        safe_tree(sc, tx, tz, sp, scl)
    try:
        sc.add_lamp_row([(7062.0, -6500.0), (7059.0, -6448.0), (7048.0, -6396.0)], spacing=26.0, style="de_galv_led")
    except Exception as exc:
        print("  [lamp_row C skipped]", exc)

    glb_path = os.path.join(LANDMARK_OUT, f"{name}.glb")
    manifest_path = os.path.join(EXPORTS_DIR, f"{name}_manifest.json")
    ok, rep = sc.build_and_verify(glb_path, max_mib=3.45, out_manifest_json=manifest_path, raise_on_fail=False)
    print(f"[{name}] ok={ok} size={rep.get('size_mib')} tris={rep.get('tris')} road_hits={rep.get('road_hits')} lev={rep.get('max_levitation')} errs={rep.get('errors')[:4]}")
    return {"scene": sc, "id": name, "name": "KS-010 Spitzhacke, Fulda East Bank & Ahoi Bootsverleih", "glb": glb_path, "report": rep}


# ---------------------------------------------------------------------------
# Block D: Fulda north, Auedamm blocks, Casseler Kanu-Club, Orangerie bus stops
# ---------------------------------------------------------------------------

def build_block_d(gt):
    name = "ks010_auedamm_blocks"
    sc = MapScene(name=name, tiles=gt["sector"]["tiles"], anchor_xz=(7130.0, -6220.0), radius=260.0)
    register_ks010_mats(sc)
    print(f"[{name}] anchor_y={sc.anchor_y}")

    # --- 1. Fulda river (north half): NO opaque water sheet — live DriveSim 3.0.0 Sierra Water Engine! ---
    # Keep natural embankments and promenade clean for live water reflections.

    # --- 2. Matched LoD2 urban blocks in D with ground-floor shopfronts, canopies & entries ---
    # Cycle 5: domain starts at z=-6340.0 (boundary blocks moved to Block C to balance GLB byte budgets)
    _, d_map = add_lod2_urban(
        sc, gt, (6996.0, 7249.0, -6340.0, -6101.0),
        shop_ids={"016G2H", "xg1m", "xg1i", "xg15", "xg1d", "1oGGJ", "xg1p", "080722", "080723"},
        balcony_ids={"016G2H", "xg1m", "xg1i", "xg15", "xg18", "xg19", "080722", "080723", "1oGGJ", "xg1p", "671055", "671056"},
        entry_ids={"xg8K", "1oGGH", "xfY3", "xg2N", "xg1a", "xfWF", "xfWI"},
        accent_style="D",
    )
    # --- 2b. Riverbank stone revetment walls along Fulda north bend (buried skirts, 0 asphalt hits) ---
    # Cycle 4: extend both west & east revetments all the way north past z=-6205 to z=-6105, plus riprap boulders
    rev_dw = [(7058.0, -6372.0), (7057.0, -6365.0), (7056.0, -6358.0), (7055.0, -6355.0), (7053.0, -6340.0),
              (7050.0, -6325.0), (7046.0, -6310.0), (7045.0, -6295.0), (7042.0, -6280.0), (7035.0, -6265.0),
              (7031.0, -6250.0), (7029.0, -6235.0), (7026.0, -6222.0), (7023.0, -6208.0), (7020.0, -6195.0),
              (7018.0, -6180.0), (7016.0, -6165.0), (7014.0, -6150.0), (7011.0, -6135.0), (7009.0, -6120.0),
              (7006.0, -6105.0)]
    n_rev = add_bank_revetment(sc, rev_dw, mat_wall="KS010_RiverstoneDE", mat_cap="KS010_SandstoneDE",
                               width=1.0, wall_h=0.72, water_side_sign=-1.0)
    rev_de = [(7133.0, -6372.0), (7132.0, -6365.0), (7131.0, -6355.0), (7127.0, -6340.0), (7120.0, -6325.0),
              (7116.0, -6310.0), (7111.0, -6295.0), (7107.0, -6280.0), (7106.0, -6265.0), (7103.0, -6250.0),
              (7099.0, -6235.0), (7095.0, -6220.0), (7090.0, -6205.0), (7088.0, -6195.0), (7086.0, -6180.0),
              (7084.0, -6165.0), (7082.0, -6150.0), (7082.0, -6135.0), (7080.0, -6120.0), (7077.0, -6105.0)]
    n_rev += add_bank_revetment(sc, rev_de, mat_wall="KS010_RiverstoneDE", mat_cap="KS010_SandstoneDE",
                                width=1.0, wall_h=0.72, water_side_sign=1.0)
    # Low riprap boulders along the north-bend waterline & shallow shoreline (x ~ 7030..7088, z -6230..-6110)
    nr_dw = add_river_riprap(sc, [(7027.0, -6225.0), (7024.0, -6210.0), (7021.0, -6194.0), (7019.0, -6178.0),
                                  (7016.5, -6160.0), (7014.5, -6144.0), (7012.0, -6128.0), (7008.5, -6110.0)], n_per_seg=2, seed=51)
    nr_de = add_river_riprap(sc, [(7091.0, -6205.0), (7089.0, -6192.0), (7087.0, -6178.0), (7085.0, -6162.0),
                                  (7083.0, -6146.0), (7082.0, -6130.0), (7080.0, -6115.0), (7078.0, -6106.0)], n_per_seg=2, seed=53)
    print(f"  [{name}] riverbank revetment segments placed={n_rev} riprap={nr_dw+nr_de}")

    # --- 3. Riverside promenade (east bank green strip) & west bank path ---
    prom_east_d = [(7160.0, -6365.0), (7140.0, -6340.0), (7128.0, -6320.0), (7122.0, -6295.0),
                   (7125.0, -6265.0), (7140.0, -6240.0), (7158.0, -6222.0), (7180.0, -6210.0)]
    add_ground_strip(sc, prom_east_d, 3.8, "KS010_GravelDE", step=8.0)
    prom_west_d = [(7042.0, -6360.0), (7034.0, -6335.0), (7020.0, -6305.0), (7018.0, -6275.0), (7006.0, -6240.0)]
    add_ground_strip(sc, prom_west_d, 3.0, "KS010_GravelDE", step=8.0)

    # --- 4. Orangerie bus stops (NVV pylons + bench/planter) ---
    for (bx, bz, yaw_deg) in [(7024.74, -6355.8, 0.0), (7028.62, -6336.45, 180.0)]:
        try:
            furniture_de.add_nvv_stop_pylon(sc, (bx, bz), yaw=math.radians(yaw_deg))
        except Exception as exc:
            print("  [pylon skipped]", exc)
    # Concrete planters & bench near bus stop plaza (clear of asphalt)
    for (px, pz) in [(7021.5, -6350.0), (7022.0, -6341.0), (7019.0, -6330.0)]:
        if not sc.is_asphalt(px, pz) and not sc.is_asphalt(px + 1.0, pz) and not sc.is_asphalt(px - 1.0, pz):
            try:
                furniture_de.add_hex_concrete_planter(sc, (px, pz), yaw=0.0)
            except Exception:
                pass
    for (bxp, bzp, yawd) in [(7022.0, -6354.0, 90.0), (7021.5, -6338.0, -90.0), (7085.0, -6318.0, 0.0), (7095.0, -6250.0, 30.0)]:
        safe_bench(sc, bxp, bzp, yaw=math.radians(yawd))

    # --- 4b. Cycle 4: Residential door plaques, bike racks & street-level bollards on Block D blocks ---
    plaque_tags_d = {"016G2H", "xg1m", "xg1i", "xg1d", "xg15", "xg18", "xg19", "xg8K", "1oGGJ", "1oGGH",
                     "xfY3", "xfZQ", "080722", "080723", "671055", "671056"}
    for p_i, (tag, bh) in enumerate(d_map.items()):
        if _tag_in(tag, plaque_tags_d) and bh is not None:
            fkeys = [str(i) for i in range(bh.n_edges)]
            prim_fk = max(fkeys, key=lambda k: bh.faces[k]["L"])
            fr_p = bh.faces[prim_fk]
            if fr_p["L"] >= 9.0:
                u_plq = min(max(1.35, fr_p["L"] * 0.15), fr_p["L"] * 0.5 - 1.0)
                add_door_plaque(sc, fr_p, u_plq, bh.plinth_top_y + 1.88, style="brass" if (p_i % 2 == 0) else "blue")
            if fr_p["L"] >= 17.0:
                add_door_plaque(sc, fr_p, fr_p["L"] * 0.80, bh.plinth_top_y + 1.88, style="blue" if (p_i % 2 == 0) else "brass")
                # subtle sandstone stringcourse / lintel belt along long slab facades
                y_sc = bh.plinth_top_y + bh.floor_h * 0.96
                face_box(sc, fr_p, 0.35, fr_p["L"] - 0.35, 0.01, 0.13, y_sc, y_sc + 0.22, "KS010_AptSandstoneDE", skip_top=False)
    for (rx, rz, ydeg, nlp) in (
        (7226.0, -6327.0, 8.0, 2), (7232.0, -6282.5, 8.0, 2),
        (7148.0, -6345.0, 30.0, 2), (7170.0, -6355.0, 45.0, 2),
        (7225.0, -6272.0, 92.0, 2), (7128.0, -6238.0, 92.0, 2),
    ):
        add_bike_rack(sc, rx, rz, yaw_deg=ydeg, n_loops=nlp)
    for (bx, bz) in (
        (7020.0, -6345.0), (7020.0, -6352.5), (7124.0, -6232.0), (7118.0, -6215.0),
        (7018.0, -6342.0), (7183.0, -6225.0),
    ):
        add_slim_bollard(sc, bx, bz)
    # Cycle 5/6: Flush-seated parked cars along Auedamm & northern river bend (verified 0 asphalt hits, 0 wheel sink, flat FSB pads)
    for (c_x, c_z, c_yaw, c_style, c_col) in (
        (7204.0, -6336.5, -118.0, "sedan", (192, 195, 198)),
        (7208.5, -6323.0, -135.0, "wagon", (62, 72, 94)),
        (7221.3, -6332.7, 0.0, "sedan", (222, 224, 224)),
        (7227.3, -6338.7, -135.0, "van", (44, 48, 54)),
        (7194.3, -6311.7, 0.0, "sedan", (166, 42, 36)),
        (7216.0, -6326.0, 0.0, "sedan", (186, 188, 192)),
    ):
        gy_d = sc.ground_y(c_x, c_z)
        sc.add_parked_car((c_x, c_z), c_yaw, style=c_style, color=c_col, base_y_override=gy_d)

    # --- 5. Native trees along Auedamm & riverside park ---
    tree_pts_d = [
        (7018.0, -6352.0, "linden", 0.9), (7030.0, -6322.0, "linden", 0.95),
        (7065.0, -6305.0, "oak", 1.05), (7085.0, -6295.0, "linden", 1.0),
        (7098.0, -6275.0, "oak", 1.1), (7115.0, -6288.0, "linden", 0.95),
        (7132.0, -6270.0, "linden", 1.0), (7112.0, -6250.0, "oak", 1.05),
        (7138.0, -6245.0, "linden", 0.95), (7125.0, -6225.0, "linden", 1.0),
        (7145.0, -6215.0, "oak", 1.0), (7118.0, -6200.0, "linden", 0.9),
        (7152.0, -6195.0, "linden", 1.0), (7132.0, -6175.0, "oak", 1.05),
        (7120.0, -6155.0, "linden", 0.95),
        (7065.0, -6345.0, "linden", 0.95), (7045.0, -6358.0, "linden", 0.9),
        (7008.0, -6295.0, "linden", 0.85), (7002.0, -6260.0, "linden", 0.9),
        (6998.0, -6225.0, "oak", 1.0), (7005.0, -6185.0, "linden", 0.95),
        # Cycle 5 additions: Auedamm & north riverside park framing trees
        (7002.0, -6378.0, "linden", 0.95), (7012.0, -6370.0, "oak", 0.95),
        (7010.0, -6310.0, "oak", 0.95), (7002.0, -6278.0, "linden", 0.95),
        (7002.0, -6244.0, "oak", 0.95), (7012.0, -6166.0, "oak", 0.95),
        (7094.0, -6118.0, "linden", 0.95), (7112.0, -6122.0, "oak", 0.95),
        (7142.0, -6146.0, "oak", 0.95), (7156.0, -6162.0, "linden", 0.95),
        (7164.0, -6182.0, "oak", 0.95), (7168.0, -6202.0, "linden", 0.95),
        (7162.0, -6232.0, "oak", 0.95), (7152.0, -6258.0, "linden", 0.95),
        (7144.0, -6282.0, "oak", 0.95), (7170.0, -6365.0, "oak", 0.95),
        (7172.0, -6345.0, "linden", 0.95),
    ]
    placed = 0
    for (tx, tz, sp, scl) in tree_pts_d:
        if safe_tree(sc, tx, tz, sp, scl, pad=1.0):
            placed += 1
    print(f"  [{name}] trees placed={placed}/{len(tree_pts_d)}")

    # --- 6. Lamps along promenade ---
    try:
        sc.add_lamp_row([(7030.0, -6358.0), (7018.0, -6300.0), (7010.0, -6240.0)], spacing=28.0, style="de_galv_led")
        sc.add_lamp_row(prom_east_d, spacing=30.0, style="de_galv_led")
    except Exception as exc:
        print("  [lamp_row D skipped]", exc)

    glb_path = os.path.join(LANDMARK_OUT, f"{name}.glb")
    manifest_path = os.path.join(EXPORTS_DIR, f"{name}_manifest.json")
    ok, rep = sc.build_and_verify(glb_path, max_mib=3.45, out_manifest_json=manifest_path, raise_on_fail=False)
    print(f"[{name}] ok={ok} size={rep.get('size_mib')} tris={rep.get('tris')} road_hits={rep.get('road_hits')} lev={rep.get('max_levitation')} errs={rep.get('errors')[:4]}")
    return {"scene": sc, "id": name, "name": "KS-010 Auedamm Riverfront, Orangerie Bus Stops & Urban Blocks", "glb": glb_path, "report": rep}


def _apply_clear_trees():
    """Cycle 8: attach engine `clearTrees` boxes to registered KS-010 entries via sanctioned helper.

    Suppresses stock FSB ambient tile trees/shrubs that collide with or block our custom structures
    (notably the 1.8 m stock shrub at 7177.7,-6459.3 right in front of the Ahoi! boathouse café door,
    plus stock trees inside our Orangerie wing and urban LoD2 buildings).
    """
    try:
        lm = json.load(open(ksh.LANDMARKS_JSON, "r", encoding="utf-8"))
        ents = [b for b in lm.get("buildings", []) if b.get("sectorId") == SECTOR_ID]
        if not ents:
            print("[KS-010] WARN: no KS-010 entries found for clearTrees patch")
            return
        clear_map = {
            "ks010_fulda_east": [
                {"minX": 7172.0, "maxX": 7186.0, "minZ": -6474.0, "maxZ": -6438.0},   # Ahoi boathouse & café west apron (stock shrub)
                {"minX": 7198.5, "maxX": 7210.0, "minZ": -6451.5, "maxZ": -6442.5},   # stock fruit tree inside xfVN
                {"minX": 7185.0, "maxX": 7203.0, "minZ": -6360.5, "maxZ": -6342.5},   # stock broadleaf inside xfY3
            ],
            "ks010_auedamm_blocks": [
                {"minX": 7144.0, "maxX": 7157.0, "minZ": -6200.0, "maxZ": -6190.0},   # stock conifer inside xg15/xg1a/xg19
                {"minX": 7155.5, "maxX": 7168.0, "minZ": -6208.5, "maxZ": -6198.0},   # stock fruit tree inside xg15/xg1a/xg19
                {"minX": 7117.0, "maxX": 7130.0, "minZ": -6166.0, "maxZ": -6154.0},   # stock broadleaf inside xfWK/xfXr/xfWJ
            ],
            "ks010_orangerie_palace": [
                {"minX": 6852.0, "maxX": 6866.0, "minZ": -6459.0, "maxZ": -6445.0},   # stock broadleaf inside Orangerie SW wing
            ],
        }
        for e in ents:
            eid = str(e.get("id", ""))
            if eid in clear_map:
                e["clearTrees"] = clear_map[eid]
        res = ksh.register_sector_entries(SECTOR_ID, ents, supersedes=[])
        print(f"[KS-010] clearTrees patched: entries={len(ents)}, total_buildings={res.get('total_buildings', res.get('n_entries'))}")
    except Exception as exc:
        print(f"[KS-010] clearTrees patch failed: {exc}")


def main():
    ksh.extract_fsb_sector_data(SECTOR_ID)  # ensure fsb_sector.json is fresh
    gt = kbk.load_sector_gt(SECTOR_ID)
    specs = []
    for fn in (build_block_a, build_block_b, build_block_c, build_block_d):
        try:
            spec = fn(gt)
            specs.append(spec)
        except Exception as exc:
            import traceback
            print(f"[ERROR in {fn.__name__}] {exc}")
            traceback.print_exc()
    reg = kbk.register_sector_scenes(SECTOR_ID, specs, supersedes=gt["sector"].get("existing_landmark_ids") or [])
    print("[KS-010] register_sector_scenes keys:", list(reg.keys()) if isinstance(reg, dict) else reg)
    if isinstance(reg, dict):
        print("  summary:", {k: v for k, v in reg.items() if k in ("ok", "n_entries", "n_trees", "n_masks", "total_entries", "overlaps", "total_masks", "num_entries")})
    _apply_clear_trees()


if __name__ == "__main__":
    main()
