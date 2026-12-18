#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_mz39_40.py -- 1:1 Street-View Realism Builder for Microzone MZ-39 & MZ-40
(Southern Rudolf-Diesel / Tram Line 5 Corridor, 568 m, wx=[455..657], wz=[-17..313]).

Replaces the uncovered southern Rudolf-Diesel annex + open THA/Beethoven south-east
lawn with detailed 1:1 German architecture:
  - mz3940_rd_west_annex_113 : 2F warm-ochre stucco annex wing with pitched clay-tile
    gable roof, recessed-framed THA7 windows, thin 0.16 m projecting balcony with
    metallic picket railings & planter cards, proud German entry portal + Vordach
    canopy, glazed gable stairwell bay with SpandrelPanelDE, eave gutters & brick
    ridge chimney.
  - mz3940_rd_west_garage    : detached 1F warm-brick garage with flat roof cap and
    proud sectional GarageDoorSteelDE door, connected via a 2.7 m wide flush paver
    driveway straight to the Rudolf-Diesel-Strasse curved verge edge.
  - mz3940_tha_south_garden_apt : 3F warm-cream stucco apartment block with terracotta
    clay-tile gable roof, 2 Dachgauben roof dormers, 3-bay THA7 windows with white
    frames, projecting thin balconies on W & S facades (with picket railings and
    botanical planter cards), full-height gable-topped stairwell glass bay with
    SpandrelPanelDE, proud central entry portal + steps + Vordach canopy, eave gutters
    and twin brick ridge chimneys. Zero overlap with the neighbouring 4F apartment
    building behind it (west edge kept at 580.60, 4.50 m footprint width).
  - mz3940_tha_south_garage   : detached 1F sand-brick garage with flat roof cap and
    proud GarageDoorSteelDE sectional door, connected via a flush paver driveway
    straight to a genuine curb cut in K3a_THA_North / K3b_THA_South.

Polishes the tram-corridor east verge and southern THA embankment:
  - 4 100%-straight wave-free single granite curbs (BordsteinGranitDE, anti-wave
    <= 0.015 1/m) with muted warm-grey paver (#8A8780) footpaths, strictly outside
    live GM_ASPHALT and clear of all existing GLB geometry (zero double curbs, zero
    tram track intrusion, flush seamless joins with existing Z6 sidewalks):
      * K1_TramEast_A : straight 578.0 -> 593.7 (46.2 m)
      * K2_TramEast_B : straight 602.4 -> 624.8 (45.2 m)
      * K3a_THA_North : straight line x = 0.4639*z + 433.3742 from z=294.45 to z=305.15
      * K3b_THA_South : same straight line from z=308.45 to z=313.0 (genuine curb cut
        at z=305.15..308.45 serving the THA South Garage driveway)
  - 7 grounded sandstone retaining wall segments (stone_wall_de + granite coping),
    with clean openings at all walkways and driveways (THA entrance path
    z=299.25..301.75, THA garage drive z=305.05..308.55, THA north garden).
  - 11 flush warm-grey paver aprons, walkways, driveways & courtyards
    (strictly <= +0.022 m above live FSB, zero asphalt/GLB/mask overlap).
  - 12 organic alpha-MASK botanical leaf-card hedge rows built ONLY from dense
    overlapping alphaMode="MASK" cards grounded at -0.20 m (ZERO solid opaque cores,
    ZERO prism boxes), with clean openings matching all door walkways & driveways.
  - 4 grounded German streetlamps + 3 road-verge StVO signs + 6 native LOD1 trees.

Hard gates:
  - ZERO geometry/masks inside SACRED THA 5-7 box wx in [720..880], wz in [130..240].
  - 4 explicit disjoint building masks (validated 0 overlaps against live landmarks).
  - Strictly ASCII / English identifiers and output (zero Cyrillic).

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 \
    --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/microzones/mz_39_40_south_tram/build_mz39_40.py
"""

import json
import math
import os
import random
import sys

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
MAPKIT_DIR = os.path.join(REDZONE_DIR, "mapkit")
for _p in (BASE_DIR, MAPKIT_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from mapkit import MapScene
from mapkit.architecture import _face_pt, _emit_face_quad, _emit_face_box
from mapkit.terrain_math import (
    sample_ground_y, sample_road_or_ground_y_safe, is_asphalt,
    footprint_min_ground_y, ground_prop_safely,
)
H_sample_road_ground = sample_road_or_ground_y_safe
import build_mz39_40_helpers as H

LID = "bz_mz39_40_south_tram"
TILES = [(400, 399), (401, 399), (400, 400), (401, 400)]
ANCHOR_XZ = (555.0, 150.0)
RADIUS = 190.0

OUT_DIR = os.path.join(BASE_DIR, "exports")
OUT_GLB = os.path.join(OUT_DIR, f"{LID}.glb")
OUT_MANIFEST = os.path.join(BASE_DIR, "mz39_40_manifest.json")

# Straight THA south road-edge centerline: x = K3_A*z + K3_B at native GM_KERB top edge,
# length factor K3_L. Our granite kerb sits 0.035 m outward on that exact line,
# cleanly covering the native FSB kerb with zero double-step.
K3_A = 0.4551
K3_B = 435.742
K3_L = math.hypot(1.0, K3_A)


def k3_x(z, offset_m=0.0):
    """World x on a line parallel to K3 native kerb edge, offset_m outward (east)."""
    return K3_A * z + K3_B + offset_m * K3_L


# ==============================================================================
# Material setup (warm SV-matched plaster & brick tints backed by Poly Haven PBR)
# ==============================================================================

def setup_materials(scene):
    mb = scene.mat_bank
    mb._tex_specs["plaster_cream_warm_de"] = {
        "diff": "painted_plaster_wall_diff.jpg", "nor": "painted_plaster_wall_nor.jpg",
        "rough": "painted_plaster_wall_rough.jpg", "tint": (1.26, 1.19, 1.00),
        "roughness": 0.86, "metallic": 0.0, "nor_strength": 0.55, "max_dim": 512,
    }
    mb._tex_specs["plaster_ochre_de"] = {
        "diff": "painted_plaster_wall_diff.jpg", "nor": "painted_plaster_wall_nor.jpg",
        "rough": "painted_plaster_wall_rough.jpg", "tint": (1.16, 1.09, 0.82),
        "roughness": 0.86, "metallic": 0.0, "nor_strength": 0.55, "max_dim": 512,
    }
    mb._tex_specs["brick_red_warm_de"] = {
        "diff": "red_brick_03_diff.jpg", "nor": "red_brick_03_nor.jpg",
        "rough": "red_brick_03_rough.jpg", "tint": (1.00, 0.86, 0.78),
        "roughness": 0.84, "metallic": 0.0, "nor_strength": 0.80, "max_dim": 512,
    }


# ==============================================================================
# Proud recessed-look sectional garage door (GarageDoorSteelDE) inside concrete reveal
# ==============================================================================

def add_proud_garage_door(scene, bld, face, center_u, width=2.10, height=2.05):
    """Proud concrete reveal + ribbed steel sectional door sitting recessed inside it."""
    fr = bld._resolve_face(face)
    u_c = float(center_u)
    y0 = bld.plinth_top_y
    y1 = y0 + float(height)
    u0, u1 = u_c - 0.5 * width, u_c + 0.5 * width
    _emit_face_box(scene, fr, u0 - 0.16, u0, y0 - 0.04, y1 + 0.16, 0.0, 0.11, "concrete_conc")
    _emit_face_box(scene, fr, u1, u1 + 0.16, y0 - 0.04, y1 + 0.16, 0.0, 0.11, "concrete_conc")
    _emit_face_box(scene, fr, u0 - 0.18, u1 + 0.18, y1, y1 + 0.18, 0.0, 0.13, "concrete_conc")
    _emit_face_quad(scene, fr, u0 + 0.01, u1 - 0.01, y0 + 0.01, y1 - 0.01, 0.055,
                    "GarageDoorSteelDE", uv_rect=None, smooth=False)
    for k in range(1, 5):
        yr = y0 + float(height) * k / 5.0
        _emit_face_box(scene, fr, u0 + 0.03, u1 - 0.03, yr - 0.024, yr + 0.024, 0.055, 0.082, "GalvSteelDE")
    _emit_face_box(scene, fr, u0 - 0.04, u1 + 0.04, y0 - 0.06, y0 + 0.03, 0.0, 0.22, "granite_de")
    H.MZ39_40_TELEMETRY["bldg_custom_details"].append(
        {"building": bld.name, "detail": "garage_door_proud", "face": face, "u": round(u_c, 2)}
    )


# ==============================================================================
# Compact German roof dormer (Dachgaube): front gable, cheeks, mini-roof, THA7 window
# ==============================================================================

def add_roof_dormer(scene, bld, face, center_u, width=1.20, height=0.92,
                    roof_mat="roof_clay_de", wall_mat="plaster_cream_warm_de",
                    frame_mat="WhiteFrameDE"):
    fr = bld._resolve_face(face)
    roof_h = float(bld.roof_h)
    if roof_h < 1.2 or bld.n_edges != 4:
        return
    idx = None
    for k in range(4):
        if bld.faces[str(k)] is fr:
            idx = k
            break
    if idx is None:
        return
    adj1 = float(bld.faces[str((idx + 1) % 4)]["L"])
    adj3 = float(bld.faces[str((idx + 3) % 4)]["L"])
    D = max(5.0, 0.5 * (adj1 + adj3))
    d_f = 0.44
    d_eave = 0.32
    y_eave = float(bld.eave_y) - 0.08

    def y_main_roof(d):
        t = (d_eave - d) / max(0.5 * D + d_eave, 1.0)
        t = max(-0.2, min(1.2, t))
        return y_eave + (roof_h + 0.08) * t

    y_base = float(y_main_roof(d_f)) - 0.04
    u0 = max(0.35, float(center_u) - 0.5 * float(width))
    u1 = min(float(fr["L"]) - 0.35, float(center_u) + 0.5 * float(width))
    if u1 - u0 < 0.7:
        return
    uc = 0.5 * (u0 + u1)
    y_top = y_base + float(height)
    _emit_face_quad(scene, fr, u0, u1, y_base, y_top, d_f, wall_mat)
    pl = _face_pt(fr, u0, y_top, d_f)
    pr = _face_pt(fr, u1, y_top, d_f)
    ped = _face_pt(fr, uc, y_top + 0.28, d_f)
    l0, l1, l2 = scene.to_local(*pl), scene.to_local(*pr), scene.to_local(*ped)
    e1 = (l1[0] - l0[0], l1[1] - l0[1], l1[2] - l0[2])
    e2 = (l2[0] - l0[0], l2[1] - l0[1], l2[2] - l0[2])
    fnx = e1[1] * e2[2] - e1[2] * e2[1]
    fny = e1[2] * e2[0] - e1[0] * e2[2]
    ox, oy = fr["nx"], -fr["nz"]
    tri_pts = (l0, l1, l2) if (fnx * ox + fny * oy >= 0.0) else (l0, l2, l1)
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in tri_pts], wall_mat,
                        uvs=[(0, 0), (1, 0), (0.5, 0.8)], smooth=False)
    y_meet = y_top + 0.08
    t_meet = (y_meet - y_eave) / (roof_h + 0.08)
    d_meet = d_eave - t_meet * (d_eave + 0.5 * D)
    d_min = -0.48 * D
    d_back = max(d_min, min(d_f - 0.80, d_meet - 0.25))
    y_cheek_bot = y_base - 0.55
    for uu, sgn in ((u0, +1.0), (u1, -1.0)):
        a_b = _face_pt(fr, uu, y_cheek_bot, d_f)
        b_b = _face_pt(fr, uu, y_cheek_bot, d_back)
        b_t = _face_pt(fr, uu, y_top + 0.02, d_back)
        a_t = _face_pt(fr, uu, y_top + 0.02, d_f)
        la, lb, lc, ld = [scene.to_local(*p) for p in (a_b, b_b, b_t, a_t)]
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fny = e1[2] * e2[0] - e1[0] * e2[2]
        ex = fr["ux"] * sgn
        ey = -fr["uz"] * sgn
        pts = (la, lb, lc, ld) if (fnx * ex + fny * ey >= 0.0) else (la, ld, lc, lb)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], wall_mat,
                            uvs=[(0, 0), (1.6, 0), (1.6, 1.2), (0, 1.2)], smooth=False)

    def add_roof_quad(p0, p1, p2, p3, mat):
        locs = [scene.to_local(*p) for p in (p0, p1, p2, p3)]
        e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
        e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1], locs[2][2] - locs[0][2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        pts = (locs[0], locs[1], locs[2], locs[3]) if nz >= 0.0 else (locs[0], locs[3], locs[2], locs[1])
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], mat,
                            uvs=[(0, 0), (0.9, 0), (0.9, 1.2), (0, 1.2)], smooth=False)

    r_f = _face_pt(fr, uc, y_top + 0.34, d_f - 0.10)
    r_b = _face_pt(fr, uc, y_top + 0.34, d_back)
    fl = _face_pt(fr, u0 - 0.10, y_top + 0.08, d_f - 0.10)
    frr = _face_pt(fr, u1 + 0.10, y_top + 0.08, d_f - 0.10)
    bl = _face_pt(fr, u0 - 0.10, y_top + 0.08, d_back)
    br = _face_pt(fr, u1 + 0.10, y_top + 0.08, d_back)
    add_roof_quad(fl, r_f, r_b, bl, roof_mat)
    add_roof_quad(r_f, frr, br, r_b, roof_mat)
    ww = max(0.52, min(0.95, (u1 - u0) - 0.36))
    wh = max(0.52, float(height) - 0.34)
    wx0, wx1 = uc - 0.5 * ww, uc + 0.5 * ww
    wy0, wy1 = y_base + 0.14, y_base + 0.14 + wh
    rec = 0.09
    _emit_face_quad(scene, fr, wx0 + 0.01, wx1 - 0.01, wy0 + 0.01, wy1 - 0.01, d_f - rec,
                    "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95), smooth=False)
    H._emit_depth_quad(scene, fr, wx0, wy0, wy1, d_f, d_f - rec, wall_mat, facing_u_sign=+1.0)
    H._emit_depth_quad(scene, fr, wx1, wy0, wy1, d_f, d_f - rec, wall_mat, facing_u_sign=-1.0)
    H._emit_hdepth_quad(scene, fr, wx0, wx1, wy1, d_f, d_f - rec, wall_mat, facing_y_sign=-1.0)
    _emit_face_quad(scene, fr, wx0 - 0.055, wx1 + 0.055, wy0 - 0.045, wy0 + 0.022, d_f + 0.11, "granite_de")
    fw = 0.060
    fd = d_f + 0.024
    _emit_face_quad(scene, fr, wx0, wx0 + fw, wy0, wy1, fd, frame_mat)
    _emit_face_quad(scene, fr, wx1 - fw, wx1, wy0, wy1, fd, frame_mat)
    _emit_face_quad(scene, fr, wx0 + fw, wx1 - fw, wy1 - fw, wy1, fd, frame_mat)
    _emit_face_quad(scene, fr, wx0 + fw, wx1 - fw, wy0, wy0 + fw, fd, frame_mat)
    um = 0.5 * (wx0 + wx1)
    _emit_face_quad(scene, fr, um - 0.020, um + 0.020, wy0 + fw, wy1 - fw, fd, frame_mat)
    H.MZ39_40_TELEMETRY["bldg_custom_details"].append(
        {"building": bld.name, "detail": "dormer", "face": face, "u": round(uc, 2)}
    )


# ==============================================================================
# Scene construction
# ==============================================================================

def build_scene():
    H.install_compact_architecture()
    scene = MapScene(name=LID, tiles=TILES, anchor_xz=ANCHOR_XZ, radius=RADIUS)
    setup_materials(scene)
    H.register_paver_warm_grey(scene)
    print(f"  [mz39_40] anchor_y={scene.anchor_y:.3f} radius={RADIUS} tiles={TILES}")

    # ------------------------------------------------------------------
    # A) 100%-straight wave-free single granite curbs + paver footpaths
    #    Zero horizontal wave; seamlessly meet Z6 sidewalks; clear of all
    #    live asphalt and existing GLB geometry.
    # ------------------------------------------------------------------
    K1_TRAM_A = [(578.0, 8.30), (593.7, 7.90)]
    K2_TRAM_B = [(602.4, 7.60), (624.8, 6.95)]
    K3A_THA_NORTH = [(round(k3_x(294.45, 0.035), 3), 294.45), (round(k3_x(305.15, 0.035), 3), 305.15)]
    K3B_THA_SOUTH = [(round(k3_x(308.45, 0.035), 3), 308.45), (round(k3_x(313.0, 0.035), 3), 313.0)]
    H.add_smooth_curb_and_footpath(
        scene, K1_TRAM_A, side=+1, foot_w=1.45, curb_w=0.18, curb_h=0.13,
        paver="paver_warm_grey_de", style="BordsteinGranitDE", kerb_clear=0.030, name="K1_TramEast_A",
    )
    H.add_smooth_curb_and_footpath(
        scene, K2_TRAM_B, side=+1, foot_w=1.45, curb_w=0.18, curb_h=0.13,
        paver="paver_warm_grey_de", style="BordsteinGranitDE", kerb_clear=0.030, name="K2_TramEast_B",
    )
    k3a_res = H.add_smooth_curb_and_footpath(
        scene, K3A_THA_NORTH, side=-1, foot_w=1.45, curb_w=0.18, curb_h=0.13,
        paver="paver_warm_grey_de", style="BordsteinGranitDE", kerb_clear=0.030, name="K3a_THA_North",
    )
    H.add_smooth_curb_and_footpath(
        scene, K3B_THA_SOUTH, side=-1, foot_w=1.45, curb_w=0.18, curb_h=0.13,
        paver="paver_warm_grey_de", style="BordsteinGranitDE", kerb_clear=0.030, name="K3b_THA_South",
    )

    # ------------------------------------------------------------------
    # B) Flush warm-grey paver gateways, walkways, driveways, courtyards
    #    (strictly <= +0.022 m above live FSB; zero asphalt/GLB/mask)
    # ------------------------------------------------------------------
    PAVER_PAD = "paving_gray_court_de"
    aprons = [
        ("gate_tram1", (584.20, 585.60, 10.45, 13.20)),
        ("gate_tram2", (613.60, 615.00, 9.90, 13.20)),
        ("gate_south", (576.30, 578.20, 301.90, 303.70)),
        ("apron_tha_north", (577.90, 584.85, 295.95, 297.20)),
        ("tha_south_terrace", (578.20, 583.42, 303.75, 305.05)),
        ("tha_garage_npad", (577.60, 583.42, 305.05, 305.40)),
        ("apron_rd_entry", (456.62, 458.80, 114.30, 116.15)),
    ]
    for aname, arect in aprons:
        H.add_flush_paver_apron(scene, arect, mat=PAVER_PAD, grid_step=1.2, name=aname)

    # THA front door walkway: built across the FSB mat7 crest (z=299.35..301.65).
    # Upper cap continues the K3 footpath level over the old raised slab crest,
    # a granite step riser drops 0.6 m to the lower terrain, and the flush lower
    # walkway runs straight to the THA front door (x=580.62).
    w_z0, w_z1 = 299.35, 301.65

    def _k3_footpath_y(z):
        pts = k3a_res["pts_xz"]
        yt = k3a_res["y_top"]
        order = np.argsort(pts[:, 1])
        return float(np.interp(z, pts[order, 1], yt[order])) - 0.012

    # Upper cap grid (flush with footpath outer edge; same paver look)
    cap_nx, cap_nz = 4, 12
    cap_zs = np.linspace(w_z0, w_z1, cap_nz + 1)
    cap_grid = []
    for z in cap_zs:
        xl = k3_x(float(z), 1.48)
        xr = k3_x(float(z), 2.22)
        xs = np.linspace(xl, xr, cap_nx + 1)
        y_top = _k3_footpath_y(float(z)) - 0.004
        cap_grid.append([(float(x), float(y_top), float(z)) for x in xs])
    inv_uv = 1.0 / scene.mesh.uv_meters
    for j in range(cap_nz):
        for i in range(cap_nx):
            p00, p10 = cap_grid[j][i], cap_grid[j][i + 1]
            p01, p11 = cap_grid[j + 1][i], cap_grid[j + 1][i + 1]
            l00 = scene.to_local(*p00); l10 = scene.to_local(*p10)
            l11 = scene.to_local(*p11); l01 = scene.to_local(*p01)
            uvs = [(p00[0] * inv_uv, p00[2] * inv_uv), (p10[0] * inv_uv, p10[2] * inv_uv),
                   (p11[0] * inv_uv, p11[2] * inv_uv), (p01[0] * inv_uv, p01[2] * inv_uv)]
            e1x, e1y = l10[0] - l00[0], l10[1] - l00[1]
            e2x, e2y = l01[0] - l00[0], l01[1] - l00[1]
            if e1x * e2y - e1y * e2x >= 0.0:
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (l00, l10, l11, l01)], PAVER_PAD, uvs=uvs, smooth=True)
            else:
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (l00, l01, l11, l10)], PAVER_PAD,
                                    uvs=[uvs[0], uvs[3], uvs[2], uvs[1]], smooth=True)
    # Granite step riser at cliff face x = k3_x(z, 2.20), from lower walkway top to cap top
    rzs = np.linspace(w_z0, w_z1, 13)
    for k in range(len(rzs) - 1):
        za, zb = float(rzs[k]), float(rzs[k + 1])
        xa, xb = k3_x(za, 2.22), k3_x(zb, 2.22)
        ya_hi = _k3_footpath_y(za) - 0.004
        yb_hi = _k3_footpath_y(zb) - 0.004
        ya_lo = H_sample_road_ground(scene.fsb, xa, za) + 0.022
        yb_lo = H_sample_road_ground(scene.fsb, xb, zb) + 0.022
        pa_t = scene.to_local(xa, ya_hi, za)
        pb_t = scene.to_local(xb, yb_hi, zb)
        pb_b = scene.to_local(xb, yb_lo, zb)
        pa_b = scene.to_local(xa, ya_lo, za)
        # Face east (+X): order so cross((pb-pa),(pa_b-pa)) gives +X outward
        e1 = tuple(pb_t[i] - pa_t[i] for i in range(3))
        e2 = tuple(pa_b[i] - pa_t[i] for i in range(3))
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        if nx >= 0.0:
            pts_f = (pa_t, pb_t, pb_b, pa_b)
            uvt = [(0, 1), (1, 1), (1, 0), (0, 0)]
        else:
            pts_f = (pa_t, pa_b, pb_b, pb_t)
            uvt = [(0, 1), (0, 0), (1, 0), (1, 1)]
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts_f], "granite_de",
                            uvs=[(u * 1.6, v * 0.6) for u, v in uvt], smooth=False)
    # Lower flush walkway from cliff base to THA front door
    H.add_flush_paver_walkway_strip(
        scene, w_z0, w_z1, lambda z: k3_x(z, 2.22), 580.62,
        mat=PAVER_PAD, nx=10, nz=12, name="walkway_tha_door",
    )
    # THA south garage driveway: flush strip from slanted K3 curb cut (z 305.40..308.55) to garage N door
    H.add_flush_paver_walkway_strip(
        scene, 305.40, 308.55, lambda z: k3_x(z, 0.06), 581.02,
        mat=PAVER_PAD, nx=14, nz=18, name="driveway_tha_garage",
    )
    # RD annex front courtyard + garage entry court: flush warm-grey pad x 452.0..458.8, z 116.15..120.6
    H.add_flush_paver_apron(scene, (452.00, 458.80, 116.15, 120.60),
                            mat=PAVER_PAD, grid_step=1.4, name="apron_rd_courtyard")
    # RD garage driveway: 2.7 m wide flush trap from garage S door (458.8..461.5, z=120.15) to RD road edge
    H.add_flush_paver_driveway_trap(
        scene, 458.80, 461.50, 120.15, 135.05, 134.00,
        mat=PAVER_PAD, nx=8, nz=40, name="driveway_rd_garage",
    )

    # ------------------------------------------------------------------
    # C) Grounded sandstone retaining walls with granite coping
    #    100% straight segments parallel to the curbs; clean full-width
    #    openings at all walkways and driveways.
    # ------------------------------------------------------------------
    # Clean disjoint spans: north 294.45..299.25; door-path gap 299.25..301.75;
    # mid 301.75..305.05; garage-drive gap 305.05..308.55; south 308.55..312.95
    wall_specs = [
        ("W1a_west", [(578.05, 10.08), (583.60, 9.94)]),
        ("W1a_east", [(586.40, 9.87), (591.90, 9.73)]),
        ("W1b_west", [(602.50, 9.38), (613.15, 9.07)]),
        ("W1b_east", [(615.55, 9.00), (624.70, 8.73)]),
        ("W2_north", [(round(k3_x(294.45, 1.815), 2), 294.45), (round(k3_x(299.25, 1.815), 2), 299.25)]),
        ("W2_mid", [(round(k3_x(301.75, 1.815), 2), 301.75), (round(k3_x(305.05, 1.815), 2), 305.05)]),
        ("W2_south", [(round(k3_x(308.55, 1.815), 2), 308.55), (round(k3_x(312.95, 1.815), 2), 312.95)]),
    ]
    for wname, wpts in wall_specs:
        H.add_retaining_wall(scene, wpts, thickness=0.34, top_offset=0.20, min_height=0.60,
                             mat="stone_wall_de", cap_mat="granite_de", name=wname)

    # ------------------------------------------------------------------
    # D) 4 Detailed 1:1 German Buildings (2 hero buildings + 2 connected garages)
    #    Explicit disjoint validated masks (mask=False on add_building)
    # ------------------------------------------------------------------
    # D1. RD West Annex (2F warm-ochre stucco wing)
    b_rd = scene.add_building(
        [(452.20, 114.15), (456.55, 114.15), (456.55, 116.10), (452.20, 116.10)],
        floors=2, floor_h=2.82, roof="gable", roof_mat="roof_clay_de",
        wall_mat="plaster_ochre_de", plinth_h=0.65, mask=False, collider=True,
        name="mz3940_rd_west_annex_113",
    )
    b_rd.add_window_grid("S", floors=[1], bays=3, style="casement_de", recess=0.10)
    b_rd.add_window_grid("S", floors=[0], bays=1, style="casement_de", recess=0.10)
    b_rd.add_balcony_stack("S", bay_indices=[1], floors=[1], depth=0.85,
                           style="metal_railing", parapet_h=0.95, flowers="lush")
    b_rd.add_window_grid("N", floors=[0, 1], bays=2, style="casement_de", recess=0.10)
    b_rd.add_stairwell_bay("W", center_u=0.975, width=1.30, top="gable", grid=(2, 6))
    b_rd.add_entry_door("E", center_u=0.975, width=1.00, height=2.20, with_canopy=True)
    H.add_compact_gutter(scene, b_rd, faces=("S", "N"))
    H.add_chimney(scene, b_rd, 454.35, 115.12, width=0.56, depth=0.46, above_ridge=0.95, mat="brick_red_de")
    scene.register_mask(451.86, 456.90, 114.06, 116.42, label="mz3940_rd_west_annex_113")

    # D2. RD West Detached Brick Garage connected via 2.7 m driveway to RD road (S face door)
    b_rdg = scene.add_building(
        [(458.80, 118.40), (461.20, 118.40), (461.20, 120.15), (458.80, 120.15)],
        floors=1, floor_h=2.60, roof="flat", roof_mat="roof_slate_de",
        wall_mat="brick_red_warm_de", plinth_h=0.35, mask=False, collider=True,
        name="mz3940_rd_west_garage",
    )
    add_proud_garage_door(scene, b_rdg, "S", center_u=1.20, width=2.10, height=2.05)
    for gf in ("N", "E", "W"):
        frg = b_rdg._resolve_face(gf)
        _emit_face_quad(scene, frg, 0.32, frg["L"] - 0.32,
                        b_rdg.plinth_top_y + 1.52, b_rdg.plinth_top_y + 1.90, 0.035, "concrete_conc")
    scene.register_mask(458.60, 461.40, 118.20, 120.35, label="mz3940_rd_west_garage")

    # D3. THA South Garden Apartment (3F warm-cream stucco, 2 roof dormers)
    #     Footprint x=580.60..585.10 (4.50 m wide, 1.5 m clear of 4F apt at 586.61)
    b_tha = scene.add_building(
        [(580.60, 297.20), (585.10, 297.20), (585.10, 303.60), (580.60, 303.60)],
        floors=3, floor_h=2.85, roof="gable", roof_mat="roof_clay_de",
        wall_mat="plaster_cream_warm_de", plinth_h=0.66, mask=False, collider=True,
        name="mz3940_tha_south_garden_apt",
    )
    b_tha.add_window_grid("W", floors=[1, 2], bays=2, style="casement_de", recess=0.10)
    b_tha.add_window_grid("W", floors=[0], bays=2, style="casement_de", recess=0.10)
    b_tha.add_balcony_stack("W", bay_indices=[0], floors=[1, 2], depth=1.00,
                            style="metal_railing", parapet_h=0.98, flowers="lush")
    b_tha.add_stairwell_bay("W", center_u=4.95, width=1.55, top="gable", grid=(2, 8))
    b_tha.add_entry_door("W", center_u=3.30, width=1.05, height=2.22, with_canopy=True)
    b_tha.add_window_grid("S", floors=[0, 1, 2], bays=2, style="casement_de", recess=0.10)
    b_tha.add_balcony_stack("S", bay_indices=[0], floors=[1, 2], depth=0.90,
                            style="metal_railing", parapet_h=0.95, flowers="lush")
    b_tha.add_window_grid("N", floors=[0, 1, 2], bays=2, style="casement_de", recess=0.10)
    b_tha.add_window_grid("E", floors=[0, 1, 2], bays=3, style="casement_de", recess=0.10)
    add_roof_dormer(scene, b_tha, "W", 1.55, width=1.10, height=0.90,
                    roof_mat="roof_clay_de", wall_mat="plaster_cream_warm_de")
    add_roof_dormer(scene, b_tha, "W", 3.30, width=1.10, height=0.90,
                    roof_mat="roof_clay_de", wall_mat="plaster_cream_warm_de")
    H.add_compact_gutter(scene, b_tha, faces=("W", "E"))
    H.add_chimney(scene, b_tha, 582.85, 299.4, width=0.58, depth=0.46, above_ridge=0.95, mat="brick_red_de")
    H.add_chimney(scene, b_tha, 582.85, 301.6, width=0.54, depth=0.44, above_ridge=0.88, mat="brick_red_de")
    scene.register_mask(580.10, 585.26, 297.04, 303.76, label="mz3940_tha_south_garden_apt")

    # D4. THA South Detached Sand-Brick Garage connected via flush driveway to K3a curb cut
    b_thag = scene.add_building(
        [(581.00, 305.40), (583.30, 305.40), (583.30, 308.00), (581.00, 308.00)],
        floors=1, floor_h=2.55, roof="flat", roof_mat="roof_slate_de",
        wall_mat="brick_sand_de", plinth_h=0.35, mask=False, collider=True,
        name="mz3940_tha_south_garage",
    )
    add_proud_garage_door(scene, b_thag, "N", center_u=1.15, width=1.90, height=1.98)
    for gf in ("S", "E", "W"):
        frg = b_thag._resolve_face(gf)
        _emit_face_quad(scene, frg, 0.32, frg["L"] - 0.32,
                        b_thag.plinth_top_y + 1.50, b_thag.plinth_top_y + 1.88, 0.035, "concrete_conc")
    scene.register_mask(580.80, 583.50, 305.20, 308.20, label="mz3940_tha_south_garage")

    # ------------------------------------------------------------------
    # E) Organic alpha-MASK botanical leaf-card hedges ONLY (NO solid cores;
    #    dense overlapping MASK cards grounded at -0.20 m; clean gaps at all
    #    walkways & driveways)
    # ------------------------------------------------------------------
    hedge_specs = [
        ("H1a_tram", [(586.2, 12.7), (593.6, 12.7)], 1.12, 0.78, 391),
        ("H1b_tram", [(578.2, 12.7), (583.6, 12.7)], 1.10, 0.76, 392),
        ("H2a_tram", [(603.6, 12.8), (613.0, 12.8)], 1.12, 0.78, 393),
        ("H2b_tram", [(615.5, 12.8), (624.2, 12.8)], 1.08, 0.76, 394),
        ("H3n_tha", [(round(k3_x(294.7, 2.585), 2), 294.7), (round(k3_x(298.8, 2.585), 2), 298.8)], 1.12, 0.78, 395),
        ("H3s_tha", [(round(k3_x(302.2, 2.585), 2), 302.2), (round(k3_x(312.10, 2.585), 2), 312.10)], 1.10, 0.78, 396),
        ("H4_rd", [(511.5, 142.0), (511.5, 148.5)], 1.14, 0.78, 397),
        ("H_rd113", [(452.22, 117.9), (452.22, 120.3)], 1.12, 0.78, 398),
        ("H_rd113_n", [(452.72, 120.90), (458.30, 120.90)], 1.10, 0.78, 399),
        ("H_rd113_e", [(457.90, 116.20), (457.90, 120.20)], 1.10, 0.76, 400),
        ("H_rd_drive_w", [(457.42, 122.2), (457.42, 133.0)], 1.08, 0.74, 401),
        ("H_rd_drive_e", [(462.85, 122.2), (462.85, 131.6)], 1.08, 0.74, 402),
    ]
    for hname, hpts, hh, hw, hseed in hedge_specs:
        H.add_compact_hedge(scene, hpts, height=hh, width=hw, seed=hseed, spacing=0.78)

    # ------------------------------------------------------------------
    # F) Grounded German streetlamps & road-verge StVO signs
    # ------------------------------------------------------------------
    lamp_pts = [
        (587.90, 9.30),
        (610.50, 8.45),
        (572.55, 296.55),
        (512.80, 145.00),
    ]
    for li, (lx, lz) in enumerate(lamp_pts, start=1):
        if not scene.register_lamp(lx, lz, min_dedup_m=11.0):
            raise RuntimeError(f"Lamp dedup hit at ({lx}, {lz})")
        gmin = footprint_min_ground_y(scene.fsb, lx, lz, footprint_r=0.55)
        anchor_y = ground_prop_safely(scene.fsb, lx, lz, footprint_r=0.55, embed_m=0.28)
        z_bot = anchor_y - scene.anchor_y
        z_top = (gmin - scene.anchor_y) + 7.80
        c_loc = scene.to_local(lx, anchor_y, lz)
        ux, uy = c_loc[0], c_loc[1]
        scene.mesh.add_cylinder_world(ux, uy, z_bot, z_bot + 0.55, 0.135, "plinth_dark_de", segs=10, cap_top=True)
        scene.mesh.add_cylinder_world(ux, uy, z_bot + 0.45, z_top, 0.068, "GalvSteelDE", segs=10, cap_top=False)
        scene.mesh.add_box_world(
            (ux - 0.50, uy - 0.14, z_top - 0.08),
            (ux + 0.50, uy + 0.14, z_top + 0.03),
            "GalvSteelDE", uv_scale=0.5, skip_bottom=False,
        )
        scene.prop_anchors.append({
            "kind": "lamp",
            "pos_xz": (round(lx, 2), round(lz, 2)),
            "min_ground_y": round(gmin, 3),
            "anchor_y": round(anchor_y, 3),
            "bottom_y": round(anchor_y, 3),
            "embed_m": 0.28,
        })
        H.MZ39_40_TELEMETRY["bldg_custom_details"].append({
            "building": f"lamp_{li:02d}", "detail": "streetlamp", "pos": [round(lx, 2), round(lz, 2)],
        })

    scene.add_stvo_sign((579.40, 9.50), yaw=180.0, code="Z274-30", height=2.25)
    scene.add_stvo_sign((571.25, 294.00), yaw=270.0, code="Z274-30", height=2.25)
    scene.add_stvo_sign((512.50, 141.20), yaw=90.0, code="Z274-30", height=2.25)

    # ------------------------------------------------------------------
    # G) Native LOD1 Tree Instances (mz39_40_tree_* prefix, 0 baked 3D trees)
    # ------------------------------------------------------------------
    tree_specs = [
        ((590.8, 11.6), "linden", 0.78, 25.0),
        ((607.5, 11.5), "broadleaf", 0.80, 140.0),
        ((621.0, 11.2), "linden", 0.76, 260.0),
        ((513.5, 154.5), "birch", 0.78, 80.0),
        ((584.3, 309.3), "linden", 0.76, 170.0),
        ((455.6, 126.0), "broadleaf", 0.74, 55.0),
    ]
    for ti, (pt, sp, sc, yw) in enumerate(tree_specs, start=1):
        H.add_mz37_tree(scene, ti, pt, species=sp, scale=sc, yaw_deg=yw, y_offset=-0.06)

    return scene


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    scene = build_scene()
    ok, rep = scene.build_and_verify(
        OUT_GLB, max_mib=2.50, out_manifest_json=OUT_MANIFEST, raise_on_fail=False,
    )
    man = json.load(open(OUT_MANIFEST, "r", encoding="utf-8"))
    man["mz39_40_telemetry"] = H.MZ39_40_TELEMETRY
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(man, f, indent=2, ensure_ascii=True)

    print("=" * 78)
    print("  MZ-39 & MZ-40 SOUTH RUDOLF-DIESEL & TRAM CORRIDOR -- BUILD & HARD-GATE REPORT")
    print("=" * 78)
    print(f"  GLB path          : {OUT_GLB}")
    print(f"  Size              : {rep['size_mib']:.3f} MiB (<= 2.50 MiB, raw {rep['raw_size_mib']} MiB)")
    print(f"  Geometry          : {rep['verts']} verts | {rep['faces']} faces | {rep['tris']} tris")
    print(f"  Materials/Images  : {rep['material_count']} mats | {rep['image_count']} imgs | norm_mats={rep['normal_mats']} | alpha_mask={rep['alpha_mask_mats']}")
    print(f"  Hard Gates        : SOF2={rep['sof2_count']} | WebP={rep['webp_count']} | Draco={rep['draco_used']} | Cyrillic={rep['cyrillic']}")
    print(f"  Window/Night Rule : has_THA7={rep['has_tha7']} | THA7_rough={rep['mat_checks'].get('THA7_roughness')} | has_Spandrel={rep['has_spandrel']} | has_Garage={rep['has_garage']}")
    print(f"  Road Hits         : {rep['road_hits']} (details: {rep['road_hit_details'][:4]})")
    print(f"  Levitation        : {rep['max_levitation_m']:.4f} m (<= 0.05 m)")
    print(f"  Wavy Curb Curv    : {rep['wavy_curb_max_curv']:.5f} (pass={rep['wavy_curb_ok']})")
    print(f"  Parking/Wheel Sink: max_above_fsb={rep['max_parking_above_fsb_m']:.4f} m | wheel_sink={rep['wheel_sink_m']:.4f} m")
    print(f"  Lamps / Dedup     : {rep['lamp_count']} placed | min_sep={rep['min_lamp_sep_m']} m (>= 10.0 m)")
    print(f"  Masks             : {len(rep['masks'])} | Overlaps={rep['mask_overlaps']}")
    print(f"  Collision Boxes   : {len(rep['collision_boxes'])}")
    print(f"  Native Trees      : {len(rep['tree_instances'])} ({[t['id'] for t in rep['tree_instances'][:3]]}...)")
    print(f"  Kerb Profiles     : {json.dumps(H.MZ39_40_TELEMETRY['kerb_profiles'])}")
    print(f"  OVERALL           : {'PASS' if ok else 'FAIL'}")
    for e in rep["errors"]:
        print("    ERROR:", e)
    print("=" * 78)
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
