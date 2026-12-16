#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
UF-1 Big Eastern Roundabout & Heinrich-Nordhoff-Str. Forensic 1:1 Streetscape Builder
(uf1_east_roundabout_streetscape.glb).
Resolves user-annotated streetscape items across Views 1 & 2:
  - #71: Flush cool-grey interlocking concrete-block central median bordered by crisp granite
         edge stones + smooth continuous flush dark basalt sett outer gutters (0 sawtooth!).
  - #72: Continuous watertight right-side (west) cool-grey block-paved angled parking apron
         with uniform ~2.5m x 5.0m stalls, flush 7cm stall lines & dark rear curb.
  - #73: Reversed-angle continuous watertight left-side (east, Nimet Markt / City Doener)
         diagonal block-paved parking apron (0 sawtooth triangles, 0 raised white bars!) +
         continuous raised shopfront sidewalk promenade.
  - #75/#76: Roundabout approach signage/streetlamps, repositioned right-foreground blue P
             sign, dark monument stele, 3-stake wooden sapling guard (Dreibock), & clear_trees.
  - #77: 120-segment per-angle locally-clamped white roundabout ring curb sealing right up to
         the exact live FSB asphalt inner circle (0 green grass ring, 0 road_hits!).
  - #78: Substantial ~0.46m tall battered coursed grey granite block central island retaining
         wall, fine-scale concentric grey granite cobble truck apron, & natural low perennial
         mound (0 artificial vertical grey sticks!).
  - #82: Smooth continuous curved teardrop West (Friedrich-Ebert-Allee) splitter island with
         unbroken bevelled granite curbs, grey cobble surface, & accurate StVO signs.
  - #83: Smooth 120-ray radial outer roundabout curb + 2.45m dark-asphalt curved pedestrian/
         cycle path + continuous lush green lawn verge in front of the 11F tower.
  - #84: 100% continuous PBR dark-grey asphalt P1 parking lot seamlessly bridging non-asphalt
         stall islands with white painted bay lines, perimeter curbs, & sculpted parked cars.

Strictly <= 3.45 MiB, baseline SOF0 JPEG/PNG, 0 Draco, 0 WebP, 0 SOF2, 0 Cyrillic,
0 baked 3D trees, 0 emissive materials, road_hits == 0!
"""

import json
import math
import os
import random
import sys
from collections import deque
import numpy as np

import bpy
from mathutils import Vector

UF1_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300"
Z4_DIR = os.path.join(REDZONE_DIR, "z4_altenritter_ne")
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
SHARED_DIR = "/home/user/Documents/driving-simulator.blend/models/shared"
GAME_LANDMARKS_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"

for _sp in ("/home/user/.local/lib/python3.13/site-packages", "/usr/lib/python3/dist-packages"):
    if os.path.isdir(_sp) and _sp not in sys.path:
        sys.path.append(_sp)

for _p in (UF1_DIR, REDZONE_DIR, Z4_DIR, V300_DIR, SHARED_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ultra_pbr_kit as upk
import baunatal_core_fsb_utils as fsu
import z4_builder_lib as zb
import uf1_arch_lib as ul
import redzone_curb_smooth as rcs

UP = ul.UP


def _point_in_any_building(wx, wz, bldg_wings, pad=0.45):
    for cx, cz, hl, hw, ca, sa in bldg_wings:
        dx, dz = wx - cx, wz - cz
        if abs(dx) > hl + hw + pad or abs(dz) > hl + hw + pad:
            continue
        lu = dx * ca + dz * sa
        lv = -dx * sa + dz * ca
        if abs(lu) <= hl + pad and abs(lv) <= hw + pad:
            return True
    return False


def _trace_boundary_loops(mask_2d, cell_m, ox, oz):
    H, W = mask_2d.shape
    edges = {}
    for iz in range(H):
        for ix in range(W):
            if not mask_2d[iz, ix]:
                continue
            if iz > 0 and not mask_2d[iz - 1, ix]:
                edges.setdefault((ix, iz), []).append((ix + 1, iz))
            if ix + 1 < W and not mask_2d[iz, ix + 1]:
                edges.setdefault((ix + 1, iz), []).append((ix + 1, iz + 1))
            if iz + 1 < H and not mask_2d[iz + 1, ix]:
                edges.setdefault((ix + 1, iz + 1), []).append((ix, iz + 1))
            if ix > 0 and not mask_2d[iz, ix - 1]:
                edges.setdefault((ix, iz + 1), []).append((ix, iz))

    loops = []
    while edges:
        start = next(iter(edges))
        nxt = edges[start].pop()
        if not edges[start]:
            del edges[start]
        chain = [start, nxt]
        cur = nxt
        while cur in edges and len(chain) < 2000:
            cand = edges[cur]
            dx_p, dz_p = chain[-1][0] - chain[-2][0], chain[-1][1] - chain[-2][1]
            best_i = 0
            best_dot = -2
            for ci, v in enumerate(cand):
                dot = (v[0] - cur[0]) * dx_p + (v[1] - cur[1]) * dz_p
                if dot > best_dot:
                    best_dot = dot
                    best_i = ci
            nxt = cand.pop(best_i)
            if not cand:
                del edges[cur]
            chain.append(nxt)
            cur = nxt
            if cur == start:
                break
        if len(chain) >= 4:
            closed = (chain[0] == chain[-1])
            pts = [(ox + v[0] * cell_m, oz + v[1] * cell_m) for v in (chain[:-1] if closed else chain)]
            for _ in range(3):
                n_p = len(pts)
                npts = list(pts)
                for i in range(n_p):
                    if not closed and (i == 0 or i == n_p - 1):
                        continue
                    pa = pts[(i - 1) % n_p]
                    pb = pts[i]
                    pc = pts[(i + 1) % n_p]
                    npts[i] = (0.25 * pa[0] + 0.50 * pb[0] + 0.25 * pc[0],
                               0.25 * pa[1] + 0.50 * pb[1] + 0.25 * pc[1])
                pts = npts
            if closed:
                pts.append(pts[0])
            loops.append(pts)
    return loops


def build_uf1_streetscape():
    print("\n=== Building UF-1 GLB 2/2: uf1_east_roundabout_streetscape ===")
    ul.clear_scene()

    with open(os.path.join(Z4_DIR, "z4_data.json"), "r", encoding="utf-8") as f:
        z4_data = json.load(f)

    guard = ul.AsphaltGuard()
    anc_x, anc_z, _ = ul.ANCHORS["uf1_east_roundabout_streetscape"]
    rcx, rcz = ul.RB_CX, ul.RB_CZ
    ts = fsu.FSBSurfaceSampler(ul.TILES, anc_x, anc_z, roi=(rcx - 115.0, rcx + 120.0, rcz - 115.0, rcz + 115.0), cell_size=4.0)
    # Round 3: upper-envelope height field sits above FSB raised verge/mat9 strips
    # (old grad_limit dragged our curbs/pavers up to 0.17m below FSB GM_VERGE stripes).
    SF_uf1 = rcs.SmoothHeightField(ts, (955.0, 1190.0, -460.0, -225.0), step=1.2, sigma_m=2.8, mode="max_ground", roof_clamp=None)
    SF_uf1.build_upper_envelope(radius=3, sigma_m=5.5, lift_m=0.16)
    b = ul.UF1Builder()

    bldg_wings = []
    for bld in z4_data["buildings"]:
        if math.hypot(bld["cx"] - rcx, bld["cz"] - rcz) > 135.0:
            continue
        if bld["id"] == "z4_b113":
            # Exact 3-block staggered footprint of the 11F tower (#79)
            ca_t, sa_t = math.cos(math.radians(11.4)), math.sin(math.radians(11.4))
            bldg_wings.append((1045.0, -378.0, 15.8, 11.2, ca_t, sa_t))
            continue
        for w in bld["wings"]:
            cx, cz, L, Ww, yaw = float(w["cx"]), float(w["cz"]), float(w["L"]), float(w["W"]), float(w["yaw"])
            if bld["id"] == "z4_b103":
                bldg_wings.append((cx, cz, (L + 2.4) * 0.5, (Ww + 0.4) * 0.5, math.cos(yaw), math.sin(yaw)))
            else:
                bldg_wings.append((cx, cz, L * 0.5, Ww * 0.5, math.cos(yaw), math.sin(yaw)))

    mats, M = [], {}
    def add(k, m):
        M[k] = len(mats)
        mats.append(m)

    # Photo-Matched PBR Streetscape Materials (sharing texture sets cleanly to keep GLB well below 3.45 MiB!)
    add("COBBLE_APRON", ul.make_local_img_mat(
        "UF1_CobbleApron",
        os.path.join(ul.TEX_DIR, "uf1_granite_sett_cool.jpg"),
        roughness=0.76, spec=0.34,
        nor_path=os.path.join(ul.TEX_DIR, "uf1_granite_sett_cool_nor.jpg"),
        normal_strength=1.05,
    ))
    add("COBBLE_DARK",  ul.make_pbr_mat("UF1_CobbleDarkFan", "cobblestone_03_diff.jpg", "cobblestone_03_nor.jpg", None,
                                        base_color_factor=(0.54, 0.58, 0.63, 1.0), roughness=0.82, normal_strength=1.05, max_dim=384))
    # Authentic cool neutral-grey German interlocking rectangular concrete pavers (ZERO warm terracotta/sand tint!)
    add("BLOCK_PAVER",  ul.make_local_img_mat(
        "UF1_BlockPaver",
        os.path.join(ul.TEX_DIR, "uf1_cool_block_paver.jpg"),
        roughness=0.84, spec=0.22,
        nor_path=os.path.join(ul.TEX_DIR, "uf1_cool_block_paver_nor.jpg"),
        normal_strength=0.92,
    ))
    add("PARK_PAVER",   ul.make_local_img_mat(
        "UF1_ParkingPaver",
        os.path.join(ul.TEX_DIR, "uf1_cool_block_paver.jpg"),
        roughness=0.86, spec=0.20,
        nor_path=os.path.join(ul.TEX_DIR, "uf1_cool_block_paver_nor.jpg"),
        normal_strength=0.95,
    ))
    add("MEDIAN_PAVER", ul.make_local_img_mat(
        "UF1_MedianBuffPaver",
        os.path.join(ul.TEX_DIR, "uf1_median_buff_paver.jpg"),
        roughness=0.88, spec=0.18,
        nor_path=os.path.join(ul.TEX_DIR, "uf1_cool_block_paver_nor.jpg"),
        normal_strength=0.90,
    ))
    M["PROM_PAVER"] = M["BLOCK_PAVER"]  # Share cool block paver to save 3 redundant 512px textures (~0.40 MiB headroom!)
    # Continuous dark-grey PBR Asphalt for P1 parking lot (#84), curved 11F footpath (#83) & roundabout ring seal (#77)!
    add("ASPHALT_LOT",  ul.make_pbr_mat("UF1_ParkingAsphalt", "asphalt_02_diff.jpg", "asphalt_02_nor.jpg", None,
                                        base_color_factor=(0.35, 0.36, 0.38, 1.0), roughness=0.78, normal_strength=0.58, max_dim=384))
    # Round 3 HUNT06-01: authentic German Bordstein Granit DE light-grey granite curb.
    _bord_diff = os.path.join(REDZONE_DIR, "mapkit", "_tex_cache", "mk_bordstein_granit_de_diff.jpg")
    _bord_nor = os.path.join(REDZONE_DIR, "mapkit", "_tex_cache", "mk_bordstein_granit_de_nor.jpg")
    add("GRANITE_CURB", ul.make_local_img_mat(
        "BordsteinGranitDE", _bord_diff, roughness=0.76, spec=0.30,
        nor_path=_bord_nor if os.path.isfile(_bord_nor) else None, normal_strength=0.85))
    add("STONE_WALL_R", ul.make_local_img_mat(
        "BordsteinGranitDE", _bord_diff, roughness=0.80, spec=0.26,
        nor_path=_bord_nor if os.path.isfile(_bord_nor) else None, normal_strength=0.90))
    add("DARK_GUTTER",  ul.make_pbr_mat("UF1_DarkGutterStone", "granite_tile_02_diff.jpg", "granite_tile_02_nor.jpg", "granite_tile_02_rough.jpg",
                                        base_color_factor=(0.19, 0.22, 0.26, 1.0), roughness=0.80, normal_strength=0.85, max_dim=384))
    add("WEATH_CONC",   ul.make_pbr_mat("UF1_WeatheredConcrete", "granite_tile_02_diff.jpg", "granite_tile_02_nor.jpg", "granite_tile_02_rough.jpg",
                                        base_color_factor=(0.68, 0.75, 0.82, 1.0), roughness=0.84, normal_strength=0.72, max_dim=384))
    add("GRASS_MOUND",  ul.make_local_img_mat("UF1_GrassMound", os.path.join(ul.TEX_DIR, "uf1_mound_autumn_grass.jpg"),
                                              roughness=0.92, spec=0.14))
    add("PERENNIAL_BED", ul.make_local_img_mat("UF1_PerennialBed", os.path.join(ul.TEX_DIR, "uf1_perennial_bed.jpg"),
                                               roughness=0.93, spec=0.12))
    add("AIRY_SPRIG",   ul.make_local_img_mat("UF1_AiryPerennialSprig", os.path.join(ul.TEX_DIR, "uf1_airy_shrub_sprig.png"),
                                              roughness=0.86, spec=0.16, double_sided=True, alpha_clip=True))
    add("SLATE_WALL",   ul.make_pbr_mat("UF1_FriedhofSlate", "stone_wall_04_diff.jpg", "stone_wall_04_nor.jpg", None,
                                        base_color_factor=(0.70, 0.71, 0.70, 1.0), roughness=0.88, normal_strength=1.10, max_dim=384))
    add("MULCH_PIT",    ul.make_pbr_mat("UF1_TreePitMulch", "park_dirt_diff.jpg", "park_dirt_nor.jpg", None,
                                        base_color_factor=(0.50, 0.40, 0.31, 1.0), roughness=0.94, normal_strength=0.90, max_dim=256))
    add("GALV_STEEL",   ul.make_pbr_mat("UF1_GalvSteel", "metal_plate_diff.jpg", "metal_plate_nor.jpg", None,
                                        base_color_factor=(0.72, 0.74, 0.76, 1.0), roughness=0.34, metallic=0.78, normal_strength=0.42, max_dim=256))

    add("GULLY_GRATE",  ul.make_local_img_mat("UF1_GullyGrate", upk.ensure_gully_grate_jpg(), roughness=0.58, metallic=0.55, spec=0.45))
    add("STVO_SIGNS",   ul.make_local_img_mat("UF1_StVOAtlas", os.path.join(ul.TEX_DIR, "uf1_stvo_atlas.png"), roughness=0.36, spec=0.44))

    add("CURB_JOINT",   ul.make_solid_mat("UF1_CurbJoint", (0.17, 0.18, 0.20), roughness=0.92, spec=0.12))
    add("ANTHRACITE",   ul.make_solid_mat("UF1_StreetAnthracite", (0.11, 0.12, 0.14), roughness=0.46, metallic=0.28, spec=0.42))
    add("STELE_DARK",   ul.make_solid_mat("UF1_MonumentStele", (0.13, 0.14, 0.15), roughness=0.36, metallic=0.42, spec=0.52))
    add("SIGN_BACK",    ul.make_solid_mat("UF1_SignBackGrey", (0.54, 0.56, 0.58), roughness=0.52, metallic=0.36))
    add("TACTILE_W",    ul.make_solid_mat("UF1_TactileWhite", (0.92, 0.92, 0.90), roughness=0.70))
    add("STALL_LINE",   ul.make_solid_mat("UF1_StallLinePaint", (0.90, 0.91, 0.90), roughness=0.72, spec=0.20))
    add("RING_CURB_W",  ul.make_pbr_mat("UF1_RingWhiteCurb", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", None,
                                        base_color_factor=(0.91, 0.91, 0.90, 1.0), roughness=0.62, normal_strength=0.38, max_dim=384))
    add("LAMP_LENS",    ul.make_solid_mat("UF1_LampLens", (0.94, 0.94, 0.90), roughness=0.20, spec=0.70))
    add("ORANGE_BIN",   ul.make_solid_mat("UF1_TrashOrange", (0.86, 0.40, 0.08), roughness=0.46))
    add("UTILITY_GREY", ul.make_solid_mat("UF1_UtilityCabinet", (0.68, 0.70, 0.70), roughness=0.62, metallic=0.14))
    add("WOOD_BENCH",   ul.make_solid_mat("UF1_WoodBench", (0.44, 0.27, 0.14), roughness=0.74))
    add("STAKE_WOOD",   ul.make_solid_mat("UF1_StakePineWood", (0.48, 0.36, 0.22), roughness=0.82))
    add("MANHOLE_IRON", ul.make_solid_mat("UF1_ManholeIron", (0.20, 0.21, 0.23), roughness=0.58, metallic=0.55))
    add("BOLLARD_RED",  ul.make_solid_mat("UF1_BollardRed", (0.78, 0.14, 0.14), roughness=0.42, double_sided=True))
    add("CAR_WHITE",    ul.make_solid_mat("UF1_ParkedWhite", (0.91, 0.92, 0.93), roughness=0.26, metallic=0.06, spec=0.66, double_sided=True))
    add("CAR_SILVER",   ul.make_solid_mat("UF1_ParkedSilver", (0.68, 0.70, 0.73), roughness=0.28, metallic=0.18, spec=0.64, double_sided=True))
    add("CAR_CHARCOAL", ul.make_solid_mat("UF1_ParkedCharcoal", (0.16, 0.18, 0.21), roughness=0.26, metallic=0.16, spec=0.68, double_sided=True))
    add("CAR_RED",      ul.make_solid_mat("UF1_ParkedRed", (0.64, 0.09, 0.10), roughness=0.24, metallic=0.12, spec=0.70, double_sided=True))
    add("CAR_NAVY",     ul.make_solid_mat("UF1_ParkedNavy", (0.12, 0.20, 0.36), roughness=0.26, metallic=0.14, spec=0.68, double_sided=True))
    add("CAR_GLASS",    ul.make_solid_mat("UF1_ParkedGlass", (0.06, 0.09, 0.12), roughness=0.08, metallic=0.12, spec=0.94, double_sided=True))
    add("CAR_TIRE",     ul.make_solid_mat("UF1_ParkedTire", (0.06, 0.06, 0.07), roughness=0.86, spec=0.16, double_sided=True))
    add("CAR_CHROME",   ul.make_solid_mat("UF1_ParkedChrome", (0.78, 0.80, 0.82), roughness=0.20, metallic=0.86, spec=0.76, double_sided=True))

    # Materials QA classifies as drivable (Gate 3) are clamped flush onto exact FSB asphalt;
    # curb/median/gutter ribbons stay purely on the smooth field (zero edge steps -> Gate 2 = 0).
    UF1_DRIVABLE_MATS = {M["ASPHALT_LOT"], M["BLOCK_PAVER"], M["COBBLE_APRON"], M["COBBLE_DARK"]}

    def _sf_world_z(wx, wz, lift=0.0, road_cap=0.010, clamp_road=False):
        lz = float(SF_uf1(wx, wz)) - ts.anc_y + lift
        if clamp_road and rcs.fsb_has_asphalt(ts, wx, wz):
            try:
                lz = min(lz, float(ts.surface_y(wx, wz, mode="road")) - ts.anc_y + road_cap)
            except Exception:
                pass
        return lz

    def z_fn_local(lx, ly):
        wx, wz = ul.l2w_xy(ts, lx, ly)
        return _sf_world_z(wx, wz, 0.0, 0.010)

    def _in_fsb_asphalt_exact(wx_q, wz_q):
        cx_g = int(math.floor(wx_q / ts.cell_size))
        cz_g = int(math.floor(wz_q / ts.cell_size))
        for tid in ts.grid.get((cx_g, cz_g), ()):
            if ts.tri_mats[tid] in (0, 13) and ts._bary_tri_y(ts.tris[tid], wx_q, wz_q) is not None:
                return True
        return False

    def _pt_hits_road(wx_q, wz_q):
        for ox_q, oz_q in ((0.0, 0.0), (-0.010, 0.0), (0.010, 0.0), (0.0, -0.010), (0.0, 0.010)):
            if guard.hits_exact(wx_q + ox_q, wz_q + oz_q):
                return True
        return _in_fsb_asphalt_exact(wx_q, wz_q)

    stats = {"curbstones": 0, "paver_quads": 0, "cobble_quads": 0, "asphalt_quads": 0,
             "gully_grates": 0, "lamps": 0, "signs": 0, "bollards": 0, "bike_racks": 0, "walls": 0}
    collisions = []
    clear_trees = [
        # Clear rogue FSB trees from central roundabout AND Heinrich-Nordhoff-Str. parking aprons (#76!)
        {"minX": 1082.0, "maxX": 1138.0, "minZ": -428.0, "maxZ": -356.0},
    ]

    # ==========================================================================
    # 1. CENTRAL ROUNDABOUT ISLAND (#77 ZERO GRASS + #78 PURE CIRCULAR STONE WALL!)
    #    - 240-segment vertex-exact outer white bevelled ring curb hugging within
    #      4mm of z4_asph_grid.npy (NO chord-shrinking loop!) + deep -0.38m skirt
    #      sealing the 33cm FSB trench -> ZERO green grass ring & ZERO dark ring!
    #    - 100% PURE MATHEMATICAL CIRCLE inner 3-course grey granite block retaining
    #      wall (R_WALL = 4.92m, ~0.46m tall, ZERO flower waves, ZERO brown band!)
    # ==========================================================================
    segs = 240
    fcx, fcz = 1071.96, -341.31
    off_cx, off_cy = fcx - anc_x, -(fcz - anc_z)
    rlz = ts.surface_y(fcx, fcz, mode="max_ground") - ts.anc_y
    angs = np.array([2.0 * math.pi * i / segs for i in range(segs)], dtype=np.float64)

    def _vertex_hits_grid(wx_v, wz_v):
        for ox_v, oz_v in ((0.0, 0.0), (-0.004, 0.0), (0.004, 0.0), (0.0, -0.004), (0.0, 0.004)):
            if guard.hits_exact(wx_v + ox_v, wz_v + oz_v):
                return True
        return False

    r_max_v = np.zeros(segs, dtype=np.float64)
    for i, a in enumerate(angs):
        ca, sa = math.cos(a), math.sin(a)
        rk = 3.50
        while rk < 15.0 and not _vertex_hits_grid(fcx + ca * (rk + 0.005), fcz + sa * (rk + 0.005)):
            rk += 0.005
        r_max_v[i] = rk

    # Smooth gently with 9-tap circular kernel, then clamp EACH vertex locally to r_max_v[i] (0 chord-shrink!)
    r_curb = np.copy(r_max_v)
    for _ in range(3):
        r_curb = 0.15 * np.roll(r_curb, -2) + 0.22 * np.roll(r_curb, -1) + 0.26 * r_curb + 0.22 * np.roll(r_curb, 1) + 0.15 * np.roll(r_curb, 2)
    r_outs = [min(float(r_curb[i]), float(r_max_v[i])) for i in range(segs)]
    for i in range(segs):
        ca, sa = math.cos(angs[i]), math.sin(angs[i])
        while r_outs[i] > 4.0 and _vertex_hits_grid(fcx + ca * r_outs[i], fcz + sa * r_outs[i]):
            r_outs[i] -= 0.004

    r_mean_out = float(np.mean(r_outs))
    curb_w_out = 0.20
    gutter_w = 0.15
    R_WALL_BASE = 4.96
    # Round 2: realistic 14 cm rounded granite curb ring replaces 65 cm blocky 3-course wall.
    curb_wall_w = 0.34
    r_curb_out = R_WALL_BASE + 0.04
    r_curb_in = R_WALL_BASE - curb_wall_w + 0.04

    r_c_base, r_c_top, r_c_in = [], [], []
    r_gut_in, r_ap_mid, r_ap_in = [], [], []
    r_gc_skirt, r_gc_o0, r_gc_o1, r_gc_t0, r_gc_t1, r_gc_i1, r_gc_i0, r_w_in = [], [], [], [], [], [], [], []
    r_m_low, r_m_mid, r_m_hi = [], [], []

    for i in range(segs):
        a = float(angs[i])
        ca, sa = math.cos(a), math.sin(a)
        ro = r_outs[i]
        rc_i = ro - curb_w_out
        rg_i = rc_i - gutter_w
        ra1 = r_curb_out
        ram = 0.5 * (rg_i + ra1)

        wx_o, wz_o = fcx + ca * ro, fcz + sa * ro
        wx_w, wz_w = fcx + ca * R_WALL_BASE, fcz + sa * R_WALL_BASE
        zy = float(SF_uf1(wx_o, wz_o)) - ts.anc_y
        zyw = float(SF_uf1(wx_w, wz_w)) - ts.anc_y

        def _cvec(rad_v, z_v):
            return Vector((off_cx + ca * rad_v, off_cy - sa * rad_v, z_v))

        # Road-edge outer ring curb (flush white granite, 8cm high)
        r_c_base.append(_cvec(ro, zy - 0.42))
        r_c_top.append(_cvec(ro - 0.015, zy + 0.072))
        r_c_in.append(_cvec(rc_i, zy + 0.082))
        # Dark granite gutter + gently rising granite cobble apron
        r_gut_in.append(_cvec(rg_i, zy + 0.086))
        r_ap_mid.append(_cvec(ram, zy + 0.094))
        r_ap_in.append(_cvec(ra1, zyw + 0.070))
        # 14 cm rounded granite curb profile (7 radial rings -> smooth bullnose crown!)
        r_gc_skirt.append(_cvec(r_curb_out, zyw - 0.42))
        r_gc_o0.append(_cvec(r_curb_out, zyw + 0.070))
        r_gc_o1.append(_cvec(r_curb_out - 0.035, zyw + 0.125))
        r_gc_t0.append(_cvec(r_curb_out - 0.105, zyw + 0.142))
        r_gc_t1.append(_cvec(r_curb_out - 0.205, zyw + 0.142))
        r_gc_i1.append(_cvec(r_curb_out - 0.280, zyw + 0.124))
        r_gc_i0.append(_cvec(r_curb_in, zyw + 0.070))
        r_w_in.append(_cvec(r_curb_in, zyw + 0.035))
        # Flattened gentle autumn mound (meets inner curb top cleanly)
        r_m_low.append(_cvec(r_curb_in * 0.78, zyw + 0.28))
        r_m_mid.append(_cvec(r_curb_in * 0.48, zyw + 0.56))
        r_m_hi.append(_cvec(r_curb_in * 0.20, zyw + 0.74))
    c_apex = Vector((off_cx, off_cy, rlz + 0.86))

    arc_uv_step = (2.0 * math.pi * (r_mean_out - 1.1) / segs) / 1.85
    for i in range(segs):
        j = (i + 1) % segs
        b.add_quad(r_c_base[j], r_c_base[i], r_c_top[i], r_c_top[j],
                   [(0, 0), (0.4, 0), (0.4, 0.3), (0, 0.3)], M["RING_CURB_W"], smooth=True)
        b.add_quad(r_c_top[i], r_c_in[i], r_c_in[j], r_c_top[j],
                   [(i * 0.2, 0.0), (i * 0.2, 0.18), ((i + 1) * 0.2, 0.18), ((i + 1) * 0.2, 0.0)],
                   M["RING_CURB_W"], smooth=True)
        if i % 6 == 0:
            p_jo = r_c_top[i] + UP * 0.002
            p_ji = r_c_in[i] + UP * 0.002
            t_dir = (r_c_top[j] - r_c_top[i]).normalized() * 0.008
            b.add_quad(p_jo - t_dir, p_ji - t_dir, p_ji + t_dir, p_jo + t_dir,
                       [(0, 0), (0.2, 0), (0.2, 0.1), (0, 0.1)], M["CURB_JOINT"])
        stats["curbstones"] += 1

        u0_c, u1_c = i * arc_uv_step, (i + 1) * arc_uv_step
        b.add_quad(r_c_in[i], r_gut_in[i], r_gut_in[j], r_c_in[j],
                   [(u0_c, 0.0), (u0_c, 0.0625), (u1_c, 0.0625), (u1_c, 0.0)],
                   M["DARK_GUTTER"], smooth=True)
        b.add_quad(r_gut_in[i], r_ap_mid[i], r_ap_mid[j], r_gut_in[j],
                   [(u0_c, 0.0625), (u0_c, 0.50), (u1_c, 0.50), (u1_c, 0.0625)],
                   M["COBBLE_APRON"], smooth=True)
        b.add_quad(r_ap_mid[i], r_ap_in[i], r_ap_in[j], r_ap_mid[j],
                   [(u0_c, 0.50), (u0_c, 0.9375), (u1_c, 0.9375), (u1_c, 0.50)],
                   M["COBBLE_APRON"], smooth=True)

        # 14 cm rounded granite curb ring (BordsteinGranitDE, outward/up normals FIXED Round 3!)
        u0_w, u1_w = i * arc_uv_step * 0.72, (i + 1) * arc_uv_step * 0.72
        b.add_quad(r_gc_skirt[j], r_gc_skirt[i], r_gc_o0[i], r_gc_o0[j],
                   [(u0_w, 0.00), (u1_w, 0.00), (u1_w, 0.09), (u0_w, 0.09)], M["STONE_WALL_R"], smooth=True)
        b.add_quad(r_gc_o0[j], r_gc_o0[i], r_gc_o1[i], r_gc_o1[j],
                   [(u0_w, 0.09), (u1_w, 0.09), (u1_w, 0.16), (u0_w, 0.16)], M["STONE_WALL_R"], smooth=True)
        b.add_quad(r_gc_o1[j], r_gc_o1[i], r_gc_t0[i], r_gc_t0[j],
                   [(u0_w, 0.16), (u1_w, 0.16), (u1_w, 0.34), (u0_w, 0.34)], M["STONE_WALL_R"], smooth=True)
        b.add_quad(r_gc_t0[j], r_gc_t0[i], r_gc_t1[i], r_gc_t1[j],
                   [(u0_w, 0.34), (u1_w, 0.34), (u1_w, 0.50), (u0_w, 0.50)], M["STONE_WALL_R"], smooth=True)
        b.add_quad(r_gc_t1[j], r_gc_t1[i], r_gc_i1[i], r_gc_i1[j],
                   [(u0_w, 0.50), (u1_w, 0.50), (u1_w, 0.68), (u0_w, 0.68)], M["STONE_WALL_R"], smooth=True)
        b.add_quad(r_gc_i1[j], r_gc_i1[i], r_gc_i0[i], r_gc_i0[j],
                   [(u0_w, 0.68), (u1_w, 0.68), (u1_w, 0.76), (u0_w, 0.76)], M["STONE_WALL_R"], smooth=True)
        b.add_quad(r_gc_i0[i], r_gc_i0[j], r_w_in[j], r_w_in[i],
                   [(u0_w, 0.76), (u1_w, 0.76), (u1_w, 0.90), (u0_w, 0.90)], M["GRASS_MOUND"], smooth=True)

        def g_uv(pt):
            return (pt.x / 3.2, pt.y / 3.2)
        b.add_quad(r_w_in[i], r_m_low[i], r_m_low[j], r_w_in[j],
                   [g_uv(r_w_in[i]), g_uv(r_m_low[i]), g_uv(r_m_low[j]), g_uv(r_w_in[j])],
                   M["GRASS_MOUND"], smooth=True)
        b.add_quad(r_m_low[i], r_m_mid[i], r_m_mid[j], r_m_low[j],
                   [g_uv(r_m_low[i]), g_uv(r_m_mid[i]), g_uv(r_m_mid[j]), g_uv(r_m_low[j])],
                   M["GRASS_MOUND"], smooth=True)
        b.add_quad(r_m_mid[i], r_m_hi[i], r_m_hi[j], r_m_mid[j],
                   [g_uv(r_m_mid[i]), g_uv(r_m_hi[i]), g_uv(r_m_hi[j]), g_uv(r_m_mid[j])],
                   M["GRASS_MOUND"], smooth=True)
        b.add_tri(r_m_hi[i], c_apex, r_m_hi[j],
                  [g_uv(r_m_hi[i]), g_uv(c_apex), g_uv(r_m_hi[j])],
                  M["GRASS_MOUND"], smooth=True)

    def z_mound(lx, ly):
        r_d = math.hypot(lx - off_cx, ly - off_cy)
        ri_est = max(3.0, r_curb_in)
        t_r = min(1.0, r_d / ri_est)
        return rlz + 0.88 - 0.80 * (t_r ** 1.55)

    bed_segs = 36
    bed_out, bed_mid = [], []
    for bi_p in range(bed_segs):
        ab_p = 2.0 * math.pi * bi_p / bed_segs
        rb_o = 2.85 + 0.34 * math.sin(3.0 * ab_p + 0.6) + 0.22 * math.cos(5.0 * ab_p - 0.4)
        rb_m = rb_o * 0.48
        xo, yo = math.cos(ab_p) * rb_o, -math.sin(ab_p) * rb_o
        xm, ym = math.cos(ab_p) * rb_m, -math.sin(ab_p) * rb_m
        bed_out.append(Vector((xo, yo, z_mound(xo, yo) + 0.015)))
        bed_mid.append(Vector((xm, ym, z_mound(xm, ym) + 0.13)))
    bed_ctr = Vector((0.15, -0.10, z_mound(0.15, -0.10) + 0.18))
    for bi_p in range(bed_segs):
        bj_p = (bi_p + 1) % bed_segs
        b.add_quad(bed_out[bi_p], bed_mid[bi_p], bed_mid[bj_p], bed_out[bj_p],
                   [(bed_out[bi_p].x / 2.4, bed_out[bi_p].y / 2.4), (bed_mid[bi_p].x / 2.4, bed_mid[bi_p].y / 2.4),
                    (bed_mid[bj_p].x / 2.4, bed_mid[bj_p].y / 2.4), (bed_out[bj_p].x / 2.4, bed_out[bj_p].y / 2.4)],
                   M["PERENNIAL_BED"], smooth=True)
        b.add_tri(bed_mid[bi_p], bed_ctr, bed_mid[bj_p],
                  [(bed_mid[bi_p].x / 2.4, bed_mid[bi_p].y / 2.4), (0.05, -0.05), (bed_mid[bj_p].x / 2.4, bed_mid[bj_p].y / 2.4)],
                  M["PERENNIAL_BED"], smooth=True)

    rng_m = random.Random(10372)
    for sp_i in range(36):
        rr_s = 2.65 * math.sqrt((sp_i + 0.35) / 36.5)
        th_s = sp_i * 2.39996 + rng_m.uniform(-0.18, 0.18)
        sx = math.cos(th_s) * rr_s + 0.10
        sy = math.sin(th_s) * rr_s * 0.88
        zs = z_mound(sx, sy) + 0.08 * max(0.0, 1.0 - rr_s / 2.8)
        is_twig_tuft = (sp_i in (1, 4, 8, 13))
        sw_c = rng_m.uniform(0.74, 1.05) if not is_twig_tuft else 1.02
        sh_c = rng_m.uniform(0.32, 0.54) if not is_twig_tuft else rng_m.uniform(0.78, 1.02)
        tilt = rng_m.uniform(0.24, 0.48) if not is_twig_tuft else rng_m.uniform(0.08, 0.18)
        base_yaw = rng_m.uniform(0.0, math.pi)
        for cross_k in (0, 1):
            ya = base_yaw + cross_k * (math.pi * 0.52)
            ux_s, uy_s = math.cos(ya), math.sin(ya)
            nx_s, ny_s = -uy_s, ux_s
            p_bl = Vector((sx - ux_s * sw_c * 0.5, sy - uy_s * sw_c * 0.5, zs - 0.03))
            p_br = Vector((sx + ux_s * sw_c * 0.5, sy + uy_s * sw_c * 0.5, zs - 0.03))
            p_tr = Vector((sx + ux_s * sw_c * 0.54 + nx_s * sh_c * tilt, sy + uy_s * sw_c * 0.54 + ny_s * sh_c * tilt, zs + sh_c))
            p_tl = Vector((sx - ux_s * sw_c * 0.54 + nx_s * sh_c * tilt, sy - uy_s * sw_c * 0.54 + ny_s * sh_c * tilt, zs + sh_c))
            b.add_quad(p_bl, p_br, p_tr, p_tl, [(0.02, 0.02), (0.98, 0.02), (0.98, 0.98), (0.02, 0.98)], M["AIRY_SPRIG"])
    # NOTE: Zero vertical grey poles/sticks on the central grass mound (#78)!

    clear_trees.append({"minX": round(rcx - r_mean_out - 1.2, 2), "maxX": round(rcx + r_mean_out + 1.2, 2),
                        "minZ": round(rcz - r_mean_out - 1.2, 2), "maxZ": round(rcz + r_mean_out + 1.2, 2)})
    collisions.append(zb.make_obb_record("uf1_big_roundabout_island", "roundabout_island",
                                         fcx, fcz, R_WALL_BASE * 2.0, R_WALL_BASE * 2.0,
                                         0.0, rlz + ts.anc_y, 0.55))

    # ==========================================================================
    # 2. SMOOTH RADIAL NW/SW CORNER SIDEWALK & LAWN VERGE IN FRONT OF 11F TOWER (#83!)
    #    Eliminates 1m stair-stepped grass teeth: traces exact outer roundabout
    #    asphalt edge across angles [-171 deg .. -52 deg] -> continuous bevelled
    #    white/granite road curb -> smooth 2.45m dark-asphalt cycle/footpath ->
    #    flush concrete edging stone -> smooth continuous green lawn up to 11F tower!
    # ==========================================================================
    n_nw = 96
    # Stop NW radial sidewalk/lawn before the Nordhoff mouth (~-59 deg +-12 deg) so it
    # never overlaps the Nordhoff west parking strip (6c) or mixes curb heights (Gate 2).
    nw_angs = np.linspace(math.radians(-170.0), math.radians(-75.0), n_nw)
    r_nw_raw = np.zeros(n_nw, dtype=np.float64)
    for i_n, an in enumerate(nw_angs):
        ca, sa = math.cos(an), math.sin(an)
        # Start inside the roundabout asphalt lane (r ~ 13.5m) and step outward until off asphalt!
        rk = 12.5
        while rk < 34.0 and _pt_hits_road(rcx + ca * rk, rcz + sa * rk):
            rk += 0.04
        # Also ensure next 1.8m outward isn't catching a crosswalk notch of asphalt
        while rk < 34.0 and any(_pt_hits_road(rcx + ca * (rk + dr_c), rcz + sa * (rk + dr_c)) for dr_c in (0.0, 0.12, 0.28, 0.55)):
            rk += 0.04
        r_nw_raw[i_n] = rk + 0.025

    r_nw_sm = np.copy(r_nw_raw)
    for _ in range(3):
        tmp = np.copy(r_nw_sm)
        for i_n in range(1, n_nw - 1):
            tmp[i_n] = 0.22 * r_nw_sm[i_n - 1] + 0.56 * r_nw_sm[i_n] + 0.22 * r_nw_sm[i_n + 1]
        r_nw_sm = np.maximum(tmp, r_nw_raw)

    def _nw_vec(ang_v, rad_v, dz_v, clamp_road=False):
        wx_v = rcx + math.cos(ang_v) * rad_v
        wz_v = rcz + math.sin(ang_v) * rad_v
        lx_v, ly_v = ul.w2l_xy(ts, wx_v, wz_v)
        by_v = _sf_world_z(wx_v, wz_v, dz_v, 0.010, clamp_road)
        return Vector((lx_v, ly_v, by_v)), wx_v, wz_v

    # Per-chord outward nudge so ZERO radial slices are ever dropped on curved corners (#83!)
    for _pass_nw in range(10):
        changed_nw = False
        for i_n in range(n_nw - 1):
            a0, a1 = float(nw_angs[i_n]), float(nw_angs[i_n + 1])
            r0, r1 = float(r_nw_sm[i_n]), float(r_nw_sm[i_n + 1])
            if r0 > 33.0 or r1 > 33.0:
                continue
            x0c, z0c = rcx + math.cos(a0) * r0, rcz + math.sin(a0) * r0
            x1c, z1c = rcx + math.cos(a1) * r1, rcz + math.sin(a1) * r1
            if any(_pt_hits_road(x0c * (1.0 - t) + x1c * t, z0c * (1.0 - t) + z1c * t) for t in (0.0, 0.25, 0.50, 0.75, 1.0)):
                r_nw_sm[i_n] += 0.035
                r_nw_sm[i_n + 1] += 0.035
                changed_nw = True
        if not changed_nw:
            break

    for i_n in range(n_nw - 1):
        a0, a1 = float(nw_angs[i_n]), float(nw_angs[i_n + 1])
        r0, r1 = float(r_nw_sm[i_n]), float(r_nw_sm[i_n + 1])
        if r0 > 33.0 or r1 > 33.0:
            continue
        x0c, z0c = rcx + math.cos(a0) * r0, rcz + math.sin(a0) * r0
        x1c, z1c = rcx + math.cos(a1) * r1, rcz + math.sin(a1) * r1
        if any(_pt_hits_road(x0c * (1.0 - t) + x1c * t, z0c * (1.0 - t) + z1c * t) for t in (0.0, 0.33, 0.67, 1.0)):
            continue

        # 1) Outer granite/white road curb (r .. r+0.20)
        p0_b, _, _ = _nw_vec(a0, r0, -0.22)
        p1_b, _, _ = _nw_vec(a1, r1, -0.22)
        p0_t, _, _ = _nw_vec(a0, r0 + 0.02, 0.105)
        p1_t, _, _ = _nw_vec(a1, r1 + 0.02, 0.105)
        p0_ci, _, _ = _nw_vec(a0, r0 + 0.20, 0.115)
        p1_ci, _, _ = _nw_vec(a1, r1 + 0.20, 0.115)
        b.add_quad(p0_b, p1_b, p1_t, p0_t, [(0, 0), (0.5, 0), (0.5, 0.22), (0, 0.22)], M["RING_CURB_W"], smooth=True)
        b.add_quad(p0_ci, p0_t, p1_t, p1_ci, [(0, 0), (0.2, 0), (0.2, 0.5), (0, 0.5)], M["RING_CURB_W"], smooth=True)

        # 2) Smooth curved 2.45m dark-asphalt pedestrian & cycle path (r+0.20 .. r+2.65)
        rp0, rp1 = r0 + 2.65, r1 + 2.65
        p0_po, wx_po0, wz_po0 = _nw_vec(a0, rp0, 0.118, True)
        p1_po, wx_po1, wz_po1 = _nw_vec(a1, rp1, 0.118, True)
        if not _pt_hits_road(wx_po0, wz_po0) and not _pt_hits_road(wx_po1, wz_po1):
            b.add_quad(p0_po, p0_ci, p1_ci, p1_po,
                       [(wx_po0 / 3.0, wz_po0 / 3.0), (p0_ci.x / 3.0, p0_ci.y / 3.0),
                        (p1_ci.x / 3.0, p1_ci.y / 3.0), (wx_po1 / 3.0, wz_po1 / 3.0)],
                       M["ASPHALT_LOT"], smooth=True)
            # Subtle dark garden edging strip (NO bright white dashes!)
            p0_ed, wx_e0, wz_e0 = _nw_vec(a0, rp0 + 0.12, 0.116)
            p1_ed, wx_e1, wz_e1 = _nw_vec(a1, rp1 + 0.12, 0.116)
            if not _pt_hits_road(wx_e0, wz_e0) and not _pt_hits_road(wx_e1, wz_e1):
                b.add_quad(p0_ed, p0_po, p1_po, p1_ed, [(0, 0), (0.12, 0), (0.12, 0.5), (0, 0.5)], M["DARK_GUTTER"], smooth=True)

                # 3) Smooth continuous green grass & autumn-leaf lawn behind path up to 11F tower plinth!
                for gs_a, gs_b in ((0.12, 4.2), (4.2, 8.8), (8.8, 15.0)):
                    pa_g0, wxa0, wza0 = _nw_vec(a0, rp0 + gs_a, 0.105)
                    pa_g1, wxa1, wza1 = _nw_vec(a1, rp1 + gs_a, 0.105)
                    pb_g0, wxb0, wzb0 = _nw_vec(a0, rp0 + gs_b, 0.098)
                    pb_g1, wxb1, wzb1 = _nw_vec(a1, rp1 + gs_b, 0.098)
                    if any(_pt_hits_road(x_k, z_k) for x_k, z_k in ((wxa0, wza0), (wxa1, wza1), (wxb0, wzb0), (wxb1, wzb1))):
                        break
                    b.add_quad(pb_g0, pa_g0, pa_g1, pb_g1,
                               [(wxb0 / 3.5, wzb0 / 3.5), (wxa0 / 3.5, wza0 / 3.5),
                                (wxa1 / 3.5, wza1 / 3.5), (wxb1 / 3.5, wzb1 / 3.5)],
                               M["GRASS_MOUND"], smooth=True)

    # ==========================================================================
    # 3. SMOOTH CURVED TEARDROP WEST SPLITTER ISLAND & FEA MEDIAN (#82!)
    #    Part 3A: East Roundabout Teardrop Splitter Island (wx=1049.0..1058.7, between roundabout & crosswalk)
    #             with bevelled white granite curbs, concentric grey cobbles & galvanized reflector post!
    #    Part 3B: West FEA Central Median Road Separator (wx=1006.0..1041.6, west of crosswalk)
    #             separating westbound exit lane from eastbound entry lane!
    # ==========================================================================
    def _sp_vec(wx_p, wz_p, dz_p):
        lx_p, ly_p = ul.w2l_xy(ts, wx_p, wz_p)
        by_p = _sf_world_z(wx_p, wz_p, dz_p, 0.010)
        return Vector((lx_p, ly_p, by_p))

    def _loft_splitter_segment(xs_seg, raw_bounds, cobble_from_x=1024.0):
        clean_b = list(raw_bounds)
        for _ in range(4):
            nxt_b = list(clean_b)
            for i_s in range(1, len(xs_seg) - 1):
                if clean_b[i_s - 1] and clean_b[i_s] and clean_b[i_s + 1] and raw_bounds[i_s]:
                    zn_m = 0.25 * clean_b[i_s - 1][0] + 0.50 * clean_b[i_s][0] + 0.25 * clean_b[i_s + 1][0]
                    zs_m = 0.25 * clean_b[i_s - 1][1] + 0.50 * clean_b[i_s][1] + 0.25 * clean_b[i_s + 1][1]
                    zn_m = max(zn_m, raw_bounds[i_s][0])
                    zs_m = min(zs_m, raw_bounds[i_s][1])
                    if zs_m - zn_m >= 0.18:
                        nxt_b[i_s] = (zn_m, zs_m)
            clean_b = nxt_b

        valid_idx = [k for k, v in enumerate(clean_b) if v is not None]
        if len(valid_idx) < 2:
            return
        # Gently round the first and last valid slice widths for a smooth teardrop nose
        for end_k in (valid_idx[0], valid_idx[-1]):
            zn_e, zs_e = clean_b[end_k]
            zm_e = 0.5 * (zn_e + zs_e)
            hw_e = max(0.11, 0.32 * (zs_e - zn_e))
            clean_b[end_k] = (max(zn_e, zm_e - hw_e), min(zs_e, zm_e + hw_e))

        for i_s in range(len(xs_seg) - 1):
            if not clean_b[i_s] or not clean_b[i_s + 1]:
                continue
            x0_s, x1_s = xs_seg[i_s], xs_seg[i_s + 1]
            zn0, zs0 = clean_b[i_s]
            zn1, zs1 = clean_b[i_s + 1]
            # Nudge inward slightly if any chord midpoint touches an asphalt grid cell so NO slice is ever dropped!
            for _ in range(6):
                bad_n = any(_pt_hits_road(x0_s * (1 - t) + x1_s * t, zn0 * (1 - t) + zn1 * t) for t in (0.0, 0.5, 1.0))
                bad_s = any(_pt_hits_road(x0_s * (1 - t) + x1_s * t, zs0 * (1 - t) + zs1 * t) for t in (0.0, 0.5, 1.0))
                if not bad_n and not bad_s:
                    break
                if bad_n:
                    zn0 += 0.025
                    zn1 += 0.025
                if bad_s:
                    zs0 -= 0.025
                    zs1 -= 0.025
            if (zs0 - zn0) < 0.14 or (zs1 - zn1) < 0.14:
                continue
            quad_c = [(x0_s, zn0), (x1_s, zn1), (x1_s, zs1), (x0_s, zs0)]
            if any(_vertex_hits_grid(qx, qz) for qx, qz in quad_c) or guard.hits_quad_exact(quad_c):
                continue

            cw0 = min(0.19, 0.28 * (zs0 - zn0))
            cw1 = min(0.19, 0.28 * (zs1 - zn1))
            h_c = 0.105
            h_f = 0.125
            pN0_b, pN1_b = _sp_vec(x0_s, zn0, -0.24), _sp_vec(x1_s, zn1, -0.24)
            pN0_t, pN1_t = _sp_vec(x0_s, zn0, h_c), _sp_vec(x1_s, zn1, h_c)
            pNI0, pNI1 = _sp_vec(x0_s, zn0 + cw0, h_f), _sp_vec(x1_s, zn1 + cw1, h_f)
            b.add_quad(pN1_b, pN0_b, pN0_t, pN1_t, [(0, 0), (0.35, 0), (0.35, 0.25), (0, 0.25)], M["RING_CURB_W"], smooth=True)
            b.add_quad(pN0_t, pNI0, pNI1, pN1_t, [(0, 0), (0.18, 0), (0.18, 0.35), (0, 0.35)], M["RING_CURB_W"], smooth=True)

            pS0_b, pS1_b = _sp_vec(x0_s, zs0, -0.24), _sp_vec(x1_s, zs1, -0.24)
            pS0_t, pS1_t = _sp_vec(x0_s, zs0, h_c), _sp_vec(x1_s, zs1, h_c)
            pSI0, pSI1 = _sp_vec(x0_s, zs0 - cw0, h_f), _sp_vec(x1_s, zs1 - cw1, h_f)
            b.add_quad(pS0_b, pS1_b, pS1_t, pS0_t, [(0, 0), (0.35, 0), (0.35, 0.25), (0, 0.25)], M["RING_CURB_W"], smooth=True)
            b.add_quad(pSI0, pS0_t, pS1_t, pSI1, [(0, 0), (0.18, 0), (0.18, 0.35), (0, 0.35)], M["RING_CURB_W"], smooth=True)

            fill_m = M["COBBLE_APRON"] if x0_s >= cobble_from_x else M["GRASS_MOUND"]
            b.add_quad(pSI0, pSI1, pNI1, pNI0,
                       [(x0_s / 1.5, zs0 / 1.5), (x1_s / 1.5, zs1 / 1.5), (x1_s / 1.5, zn1 / 1.5), (x0_s / 1.5, zn0 / 1.5)],
                       fill_m, smooth=True)
            if i_s == 0 or not clean_b[i_s - 1]:
                b.add_quad(pN0_b, pS0_b, pS0_t, pN0_t, [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], M["RING_CURB_W"])
            if i_s + 1 == len(xs_seg) - 1 or not clean_b[i_s + 2]:
                b.add_quad(pS1_b, pN1_b, pN1_t, pS1_t, [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], M["RING_CURB_W"])
            stats["cobble_quads"] += 1

    # Part 3A: East Roundabout Teardrop Nose (wx = 1049.0 .. 1058.8)
    sp_east_xs = [float(x) for x in np.linspace(1049.0, 1058.8, 42)]
    sp_east_raw = []
    for wx_s in sp_east_xs:
        ix_s = int(round((wx_s - guard.gx0) / guard.res))
        iz_lo = int(round((-349.8 - guard.gz0) / guard.res))
        iz_hi = int(round((-343.6 - guard.gz0) / guard.res))
        best_run = None
        cur_start = None
        for iz_k in range(max(0, iz_lo), min(guard.nz, iz_hi + 1)):
            if not guard.grid[iz_k, ix_s]:
                if cur_start is None:
                    cur_start = iz_k
            else:
                if cur_start is not None:
                    za = guard.gz0 + cur_start * guard.res
                    zb_r = guard.gz0 + (iz_k - 1) * guard.res
                    if cur_start > max(0, iz_lo) and (best_run is None or (zb_r - za) > (best_run[1] - best_run[0])):
                        best_run = (za, zb_r)
                    cur_start = None
        if best_run is not None and (best_run[1] - best_run[0]) >= 0.24:
            zn, zs_v = best_run[0] + 0.05, best_run[1] - 0.05
            while zn < zs_v and _pt_hits_road(wx_s, zn):
                zn += 0.02
            while zs_v > zn and _pt_hits_road(wx_s, zs_v):
                zs_v -= 0.02
            sp_east_raw.append((zn + 0.015, zs_v - 0.015) if (zs_v - zn) >= 0.18 else None)
        else:
            sp_east_raw.append(None)
    _loft_splitter_segment(sp_east_xs, sp_east_raw, cobble_from_x=1048.0)

    # Slim galvanized steel guide bollard post standing on the East Teardrop Nose (exact step_103_shot_2 #82!)
    for gp_x, gp_z in ((1056.1, -345.6), (1055.3, -346.1)):
        if not guard.hits_point(gp_x, gp_z, margin_m=0.35):
            gp_v = _sp_vec(gp_x, gp_z, 0.12)
            b.add_cyl(gp_v - UP * 0.15, gp_v + UP * 0.86, 0.038, 0.036, 10, M["GALV_STEEL"], cap_top=True)
            b.add_cyl(gp_v + UP * 0.64, gp_v + UP * 0.76, 0.040, 0.040, 10, M["BOLLARD_RED"])
            break

    # Part 3B: West FEA Central Median Road Separator (wx = 1006.0 .. 1041.6, west of crosswalk!)
    sp_west_xs = [float(x) for x in np.linspace(1006.0, 1041.6, 92)]
    sp_west_raw = []
    for wx_s in sp_west_xs:
        ix_s = int(round((wx_s - guard.gx0) / guard.res))
        # Find south edge of the westbound north FEA asphalt lane (wz in [-353.0 .. -346.2])
        iz_n0 = int(round((-352.2 - guard.gz0) / guard.res))
        iz_n1 = int(round((-345.6 - guard.gz0) / guard.res))
        zn_found = None
        seen_north_asph = False
        for iz_k in range(max(0, iz_n0), min(guard.nz, iz_n1 + 1)):
            if guard.grid[iz_k, ix_s]:
                seen_north_asph = True
            elif seen_north_asph:
                zn_found = guard.gz0 + iz_k * guard.res
                break
        if zn_found is None:
            sp_west_raw.append(None)
            continue
        zn = zn_found + 0.06
        while _pt_hits_road(wx_s, zn) and zn < -344.5:
            zn += 0.025
        # Target 1.32m central splitter width (tapered at eastern crosswalk nose wx > 1039.8), clamped north of any south asphalt!
        taper_w = 1.32 if wx_s <= 1039.6 else max(0.36, 1.32 - (wx_s - 1039.6) * 0.45)
        zs_v = zn + taper_w
        # Ensure no asphalt pixel lies inside [zn .. zs_v]
        iz_a = int(round((zn - guard.gz0) / guard.res))
        iz_b = int(round((zs_v + 0.08 - guard.gz0) / guard.res))
        for iz_chk in range(max(0, iz_a), min(guard.nz, iz_b + 1)):
            if guard.grid[iz_chk, ix_s]:
                zs_v = min(zs_v, guard.gz0 + (iz_chk - 1) * guard.res - 0.06)
                break
        while zs_v > zn and _pt_hits_road(wx_s, zs_v):
            zs_v -= 0.025
        sp_west_raw.append((zn + 0.015, zs_v - 0.015) if (zs_v - zn) >= 0.22 else None)
    _loft_splitter_segment(sp_west_xs, sp_west_raw, cobble_from_x=1025.0)

    # ==========================================================================
    # 4. 100% CONTINUOUS PBR ASPHALT P1 PARKING LOT + PERIMETER CURB + SCULPTED CARS (#84!)
    #    Covers every non-asphalt grass/island strip inside P1 (wx=996..1055, wz=-345..-306)
    #    flush with the FSB asphalt driving aisles (0 grass bleed, 0 road_hits!), bordered
    #    on the roundabout side by a crisp 2.8m block-paver pedestrian sidewalk & granite curb!
    # ==========================================================================
    P1_STEP = 0.58
    p1_xs = np.arange(996.0, 1058.0, P1_STEP)
    p1_zs = np.arange(-348.4, -306.0, P1_STEP)
    np1x, np1z = len(p1_xs), len(p1_zs)

    # Pre-check vertices on the P1 0.48m grid
    p1_v_ok = np.zeros((np1z + 1, np1x + 1), dtype=bool)
    p1_v_y = np.zeros((np1z + 1, np1x + 1), dtype=np.float32)
    for jz in range(np1z + 1):
        wz_g = float(p1_zs[0] + jz * P1_STEP)
        for ix in range(np1x + 1):
            wx_g = float(p1_xs[0] + ix * P1_STEP)
            # Keep clear of the West FEA central splitter island corridor (wz < -346.6 when wx <= 1042.2, or wz < -344.2 when wx >= 1048.8)
            in_splitter_zone = (wx_g <= 1042.2 and wz_g < -346.3) or (wx_g >= 1048.6 and wz_g < -343.8)
            if (not in_splitter_zone) and (not _pt_hits_road(wx_g, wz_g)) and (not _point_in_any_building(wx_g, wz_g, bldg_wings, pad=0.25)):
                # Exclude roundabout central island (r < 15.5m)
                if math.hypot(wx_g - rcx, wz_g - rcz) > 15.5:
                    p1_v_ok[jz, ix] = True
            p1_v_y[jz, ix] = float(SF_uf1(wx_g, wz_g)) - ts.anc_y

    for jz in range(np1z):
        wz0_p = float(p1_zs[jz])
        wz1_p = wz0_p + P1_STEP
        wzc_p = 0.5 * (wz0_p + wz1_p)
        for ix in range(np1x):
            if not (p1_v_ok[jz, ix] and p1_v_ok[jz, ix + 1] and p1_v_ok[jz + 1, ix + 1] and p1_v_ok[jz + 1, ix]):
                continue
            wx0_p = float(p1_xs[ix])
            wx1_p = wx0_p + P1_STEP
            wxc_p = 0.5 * (wx0_p + wx1_p)
            if _pt_hits_road(wxc_p, wzc_p):
                continue

            # Keep the eastbound Friedrich-Ebert-Allee lane corridor (wzc_p < -342.4, wxc_p < 1048.5) flush road asphalt
            # so zero jagged BLOCK_PAVER stair-steps intrude into #82!
            fea_south_curb_z = -342.5 + max(0.0, (1046.0 - wxc_p)) * 0.04
            d_rb_p1 = math.hypot(wxc_p - rcx, wzc_p - rcz)
            sw_edge_x = 1049.2 - max(0.0, (wzc_p + 333.0)) * 0.36
            is_fea_lane_fill = (wzc_p < fea_south_curb_z - 0.24) and (wxc_p < 1048.6)
            is_fea_road_curb = (abs(wzc_p - fea_south_curb_z) <= 0.26) and (wxc_p < 1048.6)
            is_p1_sidewalk = (not is_fea_lane_fill) and (not is_fea_road_curb) and (wzc_p >= -342.6) and ((d_rb_p1 <= 24.4) or (wxc_p >= sw_edge_x))
            is_p1_curb = (not is_fea_lane_fill) and (not is_fea_road_curb) and (not is_p1_sidewalk) and (abs(wxc_p - sw_edge_x) <= 0.28 or abs(d_rb_p1 - 24.4) <= 0.28)

            if is_fea_lane_fill:
                mat_p1, dz_p1, uv_p1 = M["ASPHALT_LOT"], 0.012, 3.2
            elif is_fea_road_curb or is_p1_curb:
                mat_p1, dz_p1, uv_p1 = M["GRANITE_CURB"], 0.095, 1.2
            elif is_p1_sidewalk:
                mat_p1, dz_p1, uv_p1 = M["BLOCK_PAVER"], 0.105, 2.0
            else:
                mat_p1, dz_p1, uv_p1 = M["ASPHALT_LOT"], 0.022, 3.2

            lx0, ly0 = ul.w2l_xy(ts, wx0_p, wz0_p)
            lx1, ly1 = ul.w2l_xy(ts, wx1_p, wz1_p)
            def _p1_z(jj, ii, wxx, wzz):
                zz = float(p1_v_y[jj, ii]) + dz_p1
                if rcs.fsb_has_asphalt(ts, wxx, wzz):
                    zz = min(zz, float(ts.surface_y(wxx, wzz, mode="road")) - ts.anc_y + 0.010)
                return zz
            q00 = Vector((lx0, ly0, _p1_z(jz, ix, wx0_p, wz0_p)))
            q10 = Vector((lx1, ly0, _p1_z(jz, ix + 1, wx1_p, wz0_p)))
            q11 = Vector((lx1, ly1, _p1_z(jz + 1, ix + 1, wx1_p, wz1_p)))
            q01 = Vector((lx0, ly1, _p1_z(jz + 1, ix, wx0_p, wz1_p)))
            b.add_quad(q01, q11, q10, q00,
                       [(wx0_p / uv_p1, wz1_p / uv_p1), (wx1_p / uv_p1, wz1_p / uv_p1),
                        (wx1_p / uv_p1, wz0_p / uv_p1), (wx0_p / uv_p1, wz0_p / uv_p1)],
                       mat_p1)
            # Seal exposed edges with a neat 16cm down-skirt so zero grass peeks through at asphalt aisle seams!
            for (dj, di, va, vb) in ((1, 0, q01, q11), (-1, 0, q10, q00), (0, 1, q11, q10), (0, -1, q00, q01)):
                nj, ni = jz + dj, ix + di
                nb_ok = (0 <= nj < np1z and 0 <= ni < np1x
                         and p1_v_ok[nj, ni] and p1_v_ok[nj, ni + 1] and p1_v_ok[nj + 1, ni + 1] and p1_v_ok[nj + 1, ni])
                if not nb_ok:
                    sk_m = M["GRANITE_CURB"] if is_p1_sidewalk else M["ASPHALT_LOT"]
                    b.add_quad(va - UP * 0.16, vb - UP * 0.16, vb, va, [(0, 0), (0.5, 0), (0.5, 0.16), (0, 0.16)], sk_m)
            stats["asphalt_quads"] += 1

    # Crisp white painted parking stall divider lines across the P1 asphalt bays (#84!)
    u_p1s, n_p1s = ul.wing_basis(math.radians(25.0))
    for row_x0, row_z0 in ((1042.0, -327.0), (1039.0, -319.0), (1030.0, -342.0)):
        for st_k in range(11):
            sx_p = row_x0 - st_k * 2.55 * 0.90
            sz_p = row_z0 - st_k * 2.55 * 0.42
            if sx_p < 1001.0:
                continue
            if not guard.hits_obb_exact(sx_p, sz_p, 4.4, 0.14, math.radians(25.0)):
                lxs_p, lys_p = ul.w2l_xy(ts, sx_p, sz_p)
                if rcs.fsb_has_asphalt(ts, sx_p, sz_p):
                    bys_p = float(ts.surface_y(sx_p, sz_p, mode="road")) - ts.anc_y + 0.014
                else:
                    bys_p = float(SF_uf1(sx_p, sz_p)) - ts.anc_y + 0.032
                cs_p = Vector((lxs_p, lys_p, bys_p))
                b.add_quad(cs_p - u_p1s * 2.10 - n_p1s * 0.04, cs_p + u_p1s * 2.10 - n_p1s * 0.04,
                           cs_p + u_p1s * 2.10 + n_p1s * 0.04, cs_p - u_p1s * 2.10 + n_p1s * 0.04,
                           [(0, 0), (1, 0), (1, 1), (0, 1)], M["STALL_LINE"])

    # Round 2: origami static cars in P1 lot stripped (clean parking apron, 0 levitation hits).

    # ==========================================================================
    # 5. EAST ROUNDABOUT QUADRANTS: HOTEL SCIROCCO GRAND PROMENADE, COBBLE FANS,
    #    KIRCHBAUNAER SPLITTER & EAST SIDEWALK / LAWN VERGES + GRANITE CURBS!
    # ==========================================================================
    R_GRID = 86.0
    CELL = 1.0
    gx_min = math.floor(rcx - R_GRID)
    gz_min = math.floor(rcz - R_GRID)
    NW = int(round((2.0 * R_GRID) / CELL))
    NH = int(round((2.0 * R_GRID) / CELL))

    asph_1m = np.zeros((NH, NW), dtype=bool)
    safe_1m = np.zeros((NH, NW), dtype=bool)
    for iz in range(NH):
        wz0 = gz_min + iz * CELL
        for ix in range(NW):
            wx0 = gx_min + ix * CELL
            wxc, wzc = wx0 + 0.5 * CELL, wz0 + 0.5 * CELL
            if guard.hits_point(wxc, wzc, margin_m=0.15):
                asph_1m[iz, ix] = True
            ok_c = True
            for ox_c, oz_c in ((0.0, 0.0), (CELL, 0.0), (CELL, CELL), (0.0, CELL), (0.5 * CELL, 0.5 * CELL)):
                if guard.hits_point(wx0 + ox_c, wz0 + oz_c, margin_m=0.30):
                    ok_c = False
                    break
            safe_1m[iz, ix] = ok_c

    dist_asph = np.full((NH, NW), 99.0, dtype=np.float32)
    q = deque()
    for iz in range(NH):
        for ix in range(NW):
            if asph_1m[iz, ix]:
                dist_asph[iz, ix] = 0.0
                q.append((iz, ix))
    while q:
        cz_i, cx_i = q.popleft()
        nd = dist_asph[cz_i, cx_i] + 1.0
        if nd > 16.0:
            continue
        for dz_i, dx_i in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nz_i, nx_i = cz_i + dz_i, cx_i + dx_i
            if 0 <= nz_i < NH and 0 <= nx_i < NW and dist_asph[nz_i, nx_i] > nd:
                dist_asph[nz_i, nx_i] = nd
                q.append((nz_i, nx_i))

    cls_grid = np.zeros((NH, NW), dtype=np.uint8)
    curb_mask = np.zeros((NH, NW), dtype=bool)

    # ------------------------------------------------------------------
    # Round 3 HUNT06-01: smooth continuous curved east arc curb & plaza fan
    # Replaces jagged 1m stair-stepped brown blocks along Hotel Scirocco front.
    # ------------------------------------------------------------------
    ARC_A0, ARC_A1, ARC_N = -44.0, 44.0, 105
    arc_deg = np.linspace(ARC_A0, ARC_A1, ARC_N)
    arc_ang = np.radians(arc_deg)
    arc_r_edge = np.zeros(ARC_N, dtype=np.float64)
    for ia, ad in enumerate(arc_deg):
        ca_i, sa_i = math.cos(float(arc_ang[ia])), math.sin(float(arc_ang[ia]))
        rk = 8.0
        while rk < 22.0:
            wx_i, wz_i = rcx + ca_i * rk, rcz + sa_i * rk
            if (not _pt_hits_road(wx_i, wz_i)) and (not _vertex_hits_grid(wx_i, wz_i)):
                # require next 0.08m outward road-free as well (tight to cover FSB mat9 ring)
                if not _pt_hits_road(rcx + ca_i * (rk + 0.08), rcz + sa_i * (rk + 0.08)):
                    break
            rk += 0.02
        arc_r_edge[ia] = rk
    # Smooth outward-only (never cuts into asphalt)
    r_raw_e = arc_r_edge.copy()
    for _ in range(4):
        tmp_e = r_raw_e.copy()
        for ia in range(1, ARC_N - 1):
            tmp_e[ia] = 0.20 * r_raw_e[ia - 1] + 0.60 * r_raw_e[ia] + 0.20 * r_raw_e[ia + 1]
        r_raw_e = np.maximum(tmp_e, arc_r_edge)
    # Per-chord guard safety nudge
    for _pass_arc in range(12):
        changed_arc = False
        for ia in range(ARC_N - 1):
            a0, a1 = float(arc_ang[ia]), float(arc_ang[ia + 1])
            r0, r1 = float(r_raw_e[ia]), float(r_raw_e[ia + 1])
            for rr_ctrl in (r0, r0 + 0.26):
                pass
            for t_ch in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0):
                ang_c = a0 + (a1 - a0) * t_ch
                rad_c = r0 + (r1 - r0) * t_ch
                wx_c, wz_c = rcx + math.cos(ang_c) * rad_c, rcz + math.sin(ang_c) * rad_c
                if _pt_hits_road(wx_c, wz_c) or _vertex_hits_grid(wx_c, wz_c):
                    r_raw_e[ia] += 0.025
                    r_raw_e[ia + 1] += 0.025
                    changed_arc = True
                    break
        if not changed_arc:
            break
    arc_r_end = np.zeros(ARC_N, dtype=np.float64)
    for ia, ad in enumerate(arc_deg):
        ca_i, sa_i = math.cos(float(arc_ang[ia])), math.sin(float(arc_ang[ia]))
        r_b = None
        for rk in np.arange(15.0, 30.0, 0.15):
            wx_i, wz_i = rcx + ca_i * rk, rcz + sa_i * rk
            if _point_in_any_building(wx_i, wz_i, bldg_wings, pad=0.32):
                r_b = float(rk)
                break
        if r_b is not None:
            arc_r_end[ia] = max(float(r_raw_e[ia]) + 1.0, r_b - 0.16)
        else:
            arc_r_end[ia] = float(r_raw_e[ia]) + 11.5
    # Smooth r_end outward-only and re-clamp inside building
    r_end_raw = arc_r_end.copy()
    for _ in range(3):
        tmp_end = r_end_raw.copy()
        for ia in range(1, ARC_N - 1):
            tmp_end[ia] = 0.25 * r_end_raw[ia - 1] + 0.50 * r_end_raw[ia] + 0.25 * r_end_raw[ia + 1]
        r_end_raw = np.minimum(tmp_end, arc_r_end)
    arc_r_end = np.maximum(r_end_raw, arc_r_edge + 2.6)
    # Clamp outer fan radius to guard-safe / non-road / non-building extent (no outer vertex on asphalt!)
    arc_r_safe = np.zeros(ARC_N, dtype=np.float64)
    for ia, ad in enumerate(arc_deg):
        ca_i, sa_i = math.cos(float(arc_ang[ia])), math.sin(float(arc_ang[ia]))
        re_i = float(r_raw_e[ia]) + 0.30
        r_max_s = min(float(arc_r_end[ia]), re_i + 12.0)
        r_s = re_i + 1.1
        for rk in np.arange(re_i + 0.5, r_max_s, 0.12):
            wx_i, wz_i = rcx + ca_i * rk, rcz + sa_i * rk
            if _pt_hits_road(wx_i, wz_i) or guard.hits_point(wx_i, wz_i, margin_m=0.45) or _point_in_any_building(wx_i, wz_i, bldg_wings, pad=0.30):
                break
            r_s = rk
        arc_r_safe[ia] = max(float(r_raw_e[ia]) + 0.9, r_s)
    r_sm_s = arc_r_safe.copy()
    for _ in range(1):
        tmp_s = r_sm_s.copy()
        for ia in range(1, ARC_N - 1):
            tmp_s[ia] = 0.10 * r_sm_s[ia - 1] + 0.80 * r_sm_s[ia] + 0.10 * r_sm_s[ia + 1]
        r_sm_s = np.minimum(tmp_s, arc_r_safe)
    arc_r_end = np.maximum(r_sm_s, arc_r_edge + 2.6)

    for iz in range(NH):
        wz = gz_min + (iz + 0.5) * CELL
        for ix in range(NW):
            if not safe_1m[iz, ix]:
                continue
            wx = gx_min + (ix + 0.5) * CELL
            dx, dz = wx - rcx, wz - rcz
            dist_rb = math.hypot(dx, dz)
            if dist_rb < 11.5 or dist_rb > R_GRID - 1.5:
                continue
            if _point_in_any_building(wx, wz, bldg_wings, pad=0.40):
                continue

            da = float(dist_asph[iz, ix])
            ang_deg = math.degrees(math.atan2(dz, dx))
            # Round 3: cells inside the smooth curved east arc fan are emitted analytically below
            if ARC_A0 - 1.0 <= ang_deg <= ARC_A1 + 1.0 and dist_rb <= float(np.interp(ang_deg, arc_deg, arc_r_end)) + 0.35:
                continue

            # Nordhoff splitter nose right at roundabout entry (wz >= -360.5)
            nh_t = (wx - 1080.0) * 0.48 + (wz + 356.0) * (-0.88)
            nh_p = abs((wx - 1080.0) * 0.88 + (wz + 356.0) * 0.48)
            is_nordhoff_nose = (-2.0 <= nh_t <= 6.5 and nh_p <= 3.8 and da <= 3.0 and wz >= -360.5)

            # Kirchbaunaer Str SSW median corridor
            kb_t = (wx - 1067.0) * (-0.34) + (wz + 324.0) * 0.94
            kb_p = abs((wx - 1067.0) * 0.94 + (wz + 324.0) * 0.34)
            is_kirch_med = (-2.0 <= kb_t <= 75.0 and kb_p <= 3.8 and da <= 3.0)

            if is_nordhoff_nose or is_kirch_med:
                cls_grid[iz, ix] = 2
                curb_mask[iz, ix] = True
            else:
                # Keep ONLY East quadrants (Hotel Scirocco plaza + NE/SE cobble fans + Kirchbaunaer east)
                # because NW (#83), West splitter (#82), SW P1 (#84), and Nordhoff (#71-#73) now have exact smooth meshes!
                in_scirocco_plaza = (1082.0 <= wx <= 1126.0 and -362.5 <= wz <= -316.0 and da <= 11.5)
                is_ne_cobble_fan = (dist_rb <= 29.0 and -56.0 <= ang_deg <= -14.0 and da <= 4.5)
                is_se_cobble_fan = (dist_rb <= 29.0 and 40.0 <= ang_deg <= 82.0 and da <= 4.2)
                in_kirch_east = (wx >= 1066.0 and -318.0 <= wz <= -252.0 and da <= 10.0)

                if is_ne_cobble_fan or is_se_cobble_fan:
                    cls_grid[iz, ix] = 3
                    curb_mask[iz, ix] = True
                elif in_scirocco_plaza:
                    cls_grid[iz, ix] = 1
                    curb_mask[iz, ix] = True
                elif in_kirch_east:
                    if da <= 4.2:
                        cls_grid[iz, ix] = 1
                        curb_mask[iz, ix] = True
                    elif -312.0 <= wz <= -258.0:
                        cls_grid[iz, ix] = 5

    code_to_mat = {
        1: (M["PROM_PAVER"],   0.125, 2.2),
        2: (M["COBBLE_APRON"], 0.120, 1.8),
        3: (M["COBBLE_DARK"],  0.125, 1.6),
        5: (M["GRASS_MOUND"],  0.075, 3.6),
    }

    z_corner = {}
    def get_cz(gx_i, gz_i, z_off, clamp_road=False):
        return _sf_world_z(gx_min + gx_i * CELL, gz_min + gz_i * CELL, z_off, 0.010, clamp_road)

    for iz in range(NH):
        wz0 = gz_min + iz * CELL
        wz1 = wz0 + CELL
        for ix in range(NW):
            code = int(cls_grid[iz, ix])
            if code == 0:
                continue
            mat_i, z_off, uv_s = code_to_mat[code]
            wx0 = gx_min + ix * CELL
            wx1 = wx0 + CELL
            lx0, ly0 = ul.w2l_xy(ts, wx0, wz0)
            lx1, ly1 = ul.w2l_xy(ts, wx1, wz1)
            _clp_g = mat_i in UF1_DRIVABLE_MATS
            p00 = Vector((lx0, ly0, get_cz(ix, iz, z_off, _clp_g)))
            p10 = Vector((lx1, ly0, get_cz(ix + 1, iz, z_off, _clp_g)))
            p11 = Vector((lx1, ly1, get_cz(ix + 1, iz + 1, z_off, _clp_g)))
            p01 = Vector((lx0, ly1, get_cz(ix, iz + 1, z_off, _clp_g)))
            b.add_quad(p01, p11, p10, p00,
                       [(wx0 / uv_s, wz1 / uv_s), (wx1 / uv_s, wz1 / uv_s),
                        (wx1 / uv_s, wz0 / uv_s), (wx0 / uv_s, wz0 / uv_s)], mat_i)
            for (dz_n, dx_n, va, vb) in ((1, 0, p01, p11), (-1, 0, p10, p00), (0, 1, p11, p10), (0, -1, p00, p01)):
                nz_n, nx_n = iz + dz_n, ix + dx_n
                if not (0 <= nz_n < NH and 0 <= nx_n < NW and cls_grid[nz_n, nx_n] > 0):
                    b.add_quad(va - UP * 0.16, vb - UP * 0.16, vb, va,
                               [(0, 0), (1, 0), (1, 0.16), (0, 0.16)], M["GRANITE_CURB"] if code != 5 else M["GRASS_MOUND"])
            if code == 1:
                stats["paver_quads"] += 1
            elif code in (2, 3):
                stats["cobble_quads"] += 1

    # ------------------------------------------------------------------
    # Round 3: emit smooth continuous curved east arc granite curb + cool block-paver plaza fan
    # (replaces jagged 1m staircase cells, covers FSB neon-green GM_VERGE ring completely)
    # ------------------------------------------------------------------
    def _arc_loc(wx_v, wz_v):
        lx_v, ly_v = ul.w2l_xy(ts, wx_v, wz_v)
        return lx_v, ly_v

    def _arc_z_ref(wx_v, wz_v, lift=0.0):
        return _sf_world_z(wx_v, wz_v, lift, 0.010, True)

    # Curb radial profile rings (offset from r_edge, dz offset from plaza/curb base z_ref at SF+0.125)
    curb_prof = [
        (0.000, -0.350),
        (0.000,  0.040),
        (0.030,  0.074),
        (0.195,  0.074),
        (0.260,  0.004),
        (0.260, -0.350),
    ]
    n_prof = len(curb_prof)
    arc_curb_pts = []
    for ia in range(ARC_N):
        ad = float(arc_deg[ia])
        ca_i, sa_i = math.cos(float(arc_ang[ia])), math.sin(float(arc_ang[ia]))
        re_i = float(r_raw_e[ia])
        wx_ref, wz_ref = rcx + ca_i * (re_i + 0.13), rcz + sa_i * (re_i + 0.13)
        z_base = _arc_z_ref(wx_ref, wz_ref, 0.125)
        ring = []
        for (dr_p, dz_p) in curb_prof:
            wx_p, wz_p = rcx + ca_i * (re_i + dr_p), rcz + sa_i * (re_i + dr_p)
            lx_p, ly_p = _arc_loc(wx_p, wz_p)
            # clamp below road check safety: curb radii already outside guard margin
            ring.append(Vector((lx_p, ly_p, z_base + dz_p)))
        arc_curb_pts.append(ring)

    arc_plaza_rings = []
    rad_fracs = [0.0, 0.34, 0.68, 1.0]
    for ia in range(ARC_N):
        ca_i, sa_i = math.cos(float(arc_ang[ia])), math.sin(float(arc_ang[ia]))
        re_i = float(r_raw_e[ia]) + 0.26
        rn_i = float(arc_r_end[ia])
        ring = []
        for tf in rad_fracs:
            rr = re_i + (rn_i - re_i) * tf
            wx_p, wz_p = rcx + ca_i * rr, rcz + sa_i * rr
            lx_p, ly_p = _arc_loc(wx_p, wz_p)
            z_p = _sf_world_z(wx_p, wz_p, 0.125, 0.010, False)
            if rcs.fsb_has_asphalt(ts, wx_p, wz_p):
                try:
                    z_p = min(z_p, float(ts.surface_y(wx_p, wz_p, mode="road")) - ts.anc_y + 0.010)
                except Exception:
                    pass
            ring.append(Vector((lx_p, ly_p, z_p)))
        arc_plaza_rings.append(ring)

    for ia in range(ARC_N - 1):
        ja = ia + 1
        # smooth curved Bordstein granite curb: vertical inner riser, chamfer, crown, outer chamfer, outer riser
        for ip in range(n_prof - 1):
            p0i, p0j = arc_curb_pts[ia][ip], arc_curb_pts[ja][ip]
            p1i, p1j = arc_curb_pts[ia][ip + 1], arc_curb_pts[ja][ip + 1]
            qv = (p0i, p0j, p1j, p1i)
            u_a, u_b = ia * 0.55, ja * 0.55
            b.add_quad(qv[0], qv[1], qv[2], qv[3],
                       [(u_a, ip * 0.12), (u_b, ip * 0.12), (u_b, ip * 0.12 + 0.16), (u_a, ip * 0.12 + 0.16)],
                       M["GRANITE_CURB"], smooth=True)
        # plaza paver fan quads (outward increasing radius -> [in_i, in_j, out_j, out_i] = +UP)
        for ir_p in range(len(rad_fracs) - 1):
            p0i, p0j = arc_plaza_rings[ia][ir_p], arc_plaza_rings[ja][ir_p]
            p1i, p1j = arc_plaza_rings[ia][ir_p + 1], arc_plaza_rings[ja][ir_p + 1]
            wx_a, wz_a = rcx + math.cos(float(arc_ang[ia])) * (float(r_raw_e[ia]) + 0.26 + (float(arc_r_end[ia]) - float(r_raw_e[ia]) - 0.26) * rad_fracs[ir_p]), rcz + math.sin(float(arc_ang[ia])) * (float(r_raw_e[ia]) + 0.26 + (float(arc_r_end[ia]) - float(r_raw_e[ia]) - 0.26) * rad_fracs[ir_p])
            wx_b, wz_b = rcx + math.cos(float(arc_ang[ja])) * (float(r_raw_e[ja]) + 0.26 + (float(arc_r_end[ja]) - float(r_raw_e[ja]) - 0.26) * rad_fracs[ir_p + 1]), rcz + math.sin(float(arc_ang[ja])) * (float(r_raw_e[ja]) + 0.26 + (float(arc_r_end[ja]) - float(r_raw_e[ja]) - 0.26) * rad_fracs[ir_p + 1])
            wx_c, wz_c = rcx + math.cos(float(arc_ang[ja])) * (float(r_raw_e[ja]) + 0.26 + (float(arc_r_end[ja]) - float(r_raw_e[ja]) - 0.26) * rad_fracs[ir_p]), rcz + math.sin(float(arc_ang[ja])) * (float(r_raw_e[ja]) + 0.26 + (float(arc_r_end[ja]) - float(r_raw_e[ja]) - 0.26) * rad_fracs[ir_p])
            wx_d, wz_d = rcx + math.cos(float(arc_ang[ia])) * (float(r_raw_e[ia]) + 0.26 + (float(arc_r_end[ia]) - float(r_raw_e[ia]) - 0.26) * rad_fracs[ir_p + 1]), rcz + math.sin(float(arc_ang[ia])) * (float(r_raw_e[ia]) + 0.26 + (float(arc_r_end[ia]) - float(r_raw_e[ia]) - 0.26) * rad_fracs[ir_p + 1])
            uv_s = 2.2
            b.add_quad(p0i, p0j, p1j, p1i,
                       [(wx_a / uv_s, wz_a / uv_s), (wx_c / uv_s, wz_c / uv_s),
                        (wx_b / uv_s, wz_b / uv_s), (wx_d / uv_s, wz_d / uv_s)],
                       M["PROM_PAVER"], smooth=True)
            stats["paver_quads"] += 1

    # Segmented bevelled granite curbstones around East promenade & Kirchbaunaer islands
    loops = _trace_boundary_loops(curb_mask, CELL, gx_min, gz_min)
    for loop in loops:
        run, runs = [], []
        for pt in loop:
            near_road = guard.hits_point(pt[0], pt[1], margin_m=1.65)
            on_road = guard.hits_point(pt[0], pt[1], margin_m=0.25)
            if near_road and not on_road:
                run.append(pt)
            else:
                if len(run) >= 2:
                    runs.append(run)
                run = []
        if len(run) >= 2:
            runs.append(run)

        for r_pts in runs:
            pts_bl = [ul.w2l_xy(ts, wx, wz) for wx, wz in r_pts]
            mid_i = len(pts_bl) // 2
            if mid_i < len(pts_bl) - 1:
                dx = pts_bl[mid_i + 1][0] - pts_bl[mid_i][0]
                dy = pts_bl[mid_i + 1][1] - pts_bl[mid_i][1]
                L_seg = math.hypot(dx, dy)
                if L_seg > 1e-4:
                    nx_l, ny_l = -dy / L_seg, dx / L_seg
                    tx, ty = pts_bl[mid_i][0] + nx_l * 0.75, pts_bl[mid_i][1] + ny_l * 0.75
                    twx, twz = ul.l2w_xy(ts, tx, ty)
                    if guard.hits_point(twx, twz, margin_m=0.25):
                        pts_bl.reverse()
            clean_bl = [p_b for p_b in pts_bl if not guard.hits_point(*ul.l2w_xy(ts, p_b[0], p_b[1]), margin_m=0.28)]
            if len(clean_bl) >= 2:
                n_c = b.add_segmented_curb_run(
                    clean_bl, z_fn_local, M["GRANITE_CURB"], M["CURB_JOINT"],
                    width=0.22, h_above=0.140, seg_len=1.25,
                    gully_mat=M["GULLY_GRATE"], gully_every=12,
                )
                stats["curbstones"] += n_c
                stats["gully_grates"] += max(0, n_c // 12)

    scirocco_hatches = [
        (1089.6, -329.8, "gully"),
        (1091.2, -327.0, "square"),
        (1088.8, -324.4, "round"),
        (1087.0, -333.2, "gully"),
    ]
    for hx, hz, hkind in scirocco_hatches:
        if guard.hits_point(hx, hz, margin_m=0.45):
            continue
        lx, ly = ul.w2l_xy(ts, hx, hz)
        lz = z_fn_local(lx, ly) + 0.132
        hc = Vector((lx, ly, lz))
        if hkind == "round":
            b.add_cyl(hc - UP * 0.02, hc + UP * 0.012, 0.34, 0.34, 14, M["MANHOLE_IRON"], cap_top=True)
            b.add_cyl(hc + UP * 0.012, hc + UP * 0.016, 0.28, 0.28, 14, M["GULLY_GRATE"], cap_top=True)
        elif hkind == "square":
            u_h, n_h = ul.wing_basis(math.radians(117.0))
            b.add_obox(hc, u_h, n_h, -0.26, 0.26, -0.26, 0.26, -0.02, 0.014, M["MANHOLE_IRON"], uv=1.0)
            b.add_quad(hc - u_h * 0.21 - n_h * 0.21 + UP * 0.016, hc + u_h * 0.21 - n_h * 0.21 + UP * 0.016,
                       hc + u_h * 0.21 + n_h * 0.21 + UP * 0.016, hc - u_h * 0.21 + n_h * 0.21 + UP * 0.016,
                       [(0, 0), (1, 0), (1, 1), (0, 1)], M["GULLY_GRATE"])
        else:
            u_h, n_h = ul.wing_basis(math.radians(117.0))
            b.add_quad(hc - u_h * 0.26 - n_h * 0.20 + UP * 0.014, hc + u_h * 0.26 - n_h * 0.20 + UP * 0.014,
                       hc + u_h * 0.26 + n_h * 0.20 + UP * 0.014, hc - u_h * 0.26 + n_h * 0.20 + UP * 0.014,
                       [(0, 0), (1, 0), (1, 1), (0, 1)], M["GULLY_GRATE"])
            stats["gully_grates"] += 1

    # ==========================================================================
    # 6. HEINRICH-NORDHOFF-STR. FORENSIC REBUILD (#71, #72, #73, #75, #76!)
    #    - Smooth spline-clamped road edges & flush cool-grey central block median (#71)
    #    - Flush dark basalt sett outer gutters + bevelled granite low parking curbs (#71)
    #    - Continuous watertight East/Left parking apron (Nimet/Doener) with REVERSED
    #      diagonal stall lines & continuous shopfront promenade (0 sawtooth! #73)
    #    - Continuous watertight West/Right parking apron (11F Tower) with uniform
    #      3.45m curb-pitch stalls, curbed sapling island & dark rear curb (#72, #76)
    # ==========================================================================
    def _safe_vx(wx, wz, dir_x):
        cur = float(wx)
        for _ in range(40):
            if not _pt_hits_road(cur, wz):
                return cur
            cur += dir_x * 0.015
        return cur

    def _scan_nordhoff_slice_exact(wz):
        xc = 1082.0 + (-358.0 - wz) * (42.2 / 74.0)
        segs_n = []
        cz_g = int(math.floor(wz / ts.cell_size))
        c0_g = int(math.floor((xc - 18.0) / ts.cell_size))
        c1_g = int(math.floor((xc + 18.0) / ts.cell_size))
        seen_tids = set()
        for cx_g in range(c0_g, c1_g + 1):
            for tid in ts.grid.get((cx_g, cz_g), ()):
                if tid in seen_tids or ts.tri_mats[tid] not in (0, 13):
                    continue
                seen_tids.add(tid)
                tri = ts.tris[tid]
                zs = tri[:, 2]
                xs = tri[:, 0]
                if float(zs.min()) <= wz <= float(zs.max()):
                    pts = []
                    for a_i, b_i in ((0, 1), (1, 2), (2, 0)):
                        za, zb_v = float(zs[a_i]), float(zs[b_i])
                        if (za - wz) * (zb_v - wz) <= 0.0 and abs(zb_v - za) > 1e-7:
                            t_i = (wz - za) / (zb_v - za)
                            pts.append(float(xs[a_i]) + t_i * (float(xs[b_i]) - float(xs[a_i])))
                    if len(pts) >= 2:
                        xa, xb = min(pts), max(pts)
                        if xb >= (xc - 14.5) and xa <= (xc + 14.5):
                            segs_n.append((xa, xb))
        if segs_n:
            segs_n.sort()
            merged = []
            for xa, xb in segs_n:
                if not merged or xa > merged[-1][1] + 0.05:
                    merged.append([xa, xb])
                else:
                    merged[-1][1] = max(merged[-1][1], xb)
            # Filter out stray side-lot triangles far from the 2 main carriageways
            merged = [iv for iv in merged if iv[1] >= (xc - 11.2) and iv[0] <= (xc + 11.2)]
            if merged:
                xw_raw, xe_raw = merged[0][0], merged[-1][1]
                xw_safe = _safe_vx(xw_raw - 0.022, wz, -1.0)
                xe_safe = _safe_vx(xe_raw + 0.022, wz, +1.0)
                best_gap = None
                for k_g in range(len(merged) - 1):
                    g_w = merged[k_g + 1][0] - merged[k_g][1]
                    if 0.30 <= g_w <= 4.50:
                        if best_gap is None or g_w > (best_gap[1] - best_gap[0]):
                            best_gap = (merged[k_g][1], merged[k_g + 1][0])
                med_pair = None
                if best_gap is not None:
                    m_l = _safe_vx(best_gap[0] + 0.022, wz, +1.0)
                    m_r = _safe_vx(best_gap[1] - 0.022, wz, -1.0)
                    if m_r - m_l >= 0.22:
                        med_pair = (m_l, m_r)
                return xw_safe, xe_safe, med_pair
        return None

    nh_zs = [float(z) for z in np.linspace(-433.0, -356.5, 154)]
    raw_nh = [_scan_nordhoff_slice_exact(wz) for wz in nh_zs]

    # Smooth outer road edges & median edges with a 5-tap filter, then clamp strictly outside asphalt!
    n_nh = len(nh_zs)
    xw_arr = [s[0] if s else None for s in raw_nh]
    xe_arr = [s[1] if s else None for s in raw_nh]
    ml_arr = [s[2][0] if (s and s[2]) else None for s in raw_nh]
    mr_arr = [s[2][1] if (s and s[2]) else None for s in raw_nh]

    def _smooth_1d(vals, clamp_mode):
        out = list(vals)
        for _ in range(3):
            nxt = list(out)
            for i in range(1, len(out) - 1):
                if out[i - 1] is not None and out[i] is not None and out[i + 1] is not None:
                    avg = 0.25 * out[i - 1] + 0.50 * out[i] + 0.25 * out[i + 1]
                    if clamp_mode == "min":
                        nxt[i] = min(avg, vals[i])
                    else:
                        nxt[i] = max(avg, vals[i])
            out = nxt
        return out

    xw_sm_a = _smooth_1d(xw_arr, "min")
    xe_sm_a = _smooth_1d(xe_arr, "max")
    ml_sm_a = _smooth_1d(ml_arr, "max")
    mr_sm_a = _smooth_1d(mr_arr, "min")

    nh_slices = []
    for i_s, wz in enumerate(nh_zs):
        if xw_arr[i_s] is None or xe_arr[i_s] is None:
            nh_slices.append((wz, None))
            continue
        # Keep exact road-seal outer lip xw_lip / xe_lip within 2cm of asphalt (0 grass sliver #71!),
        # while xw_sm / xe_sm follow the smoothed inner curb curve!
        xw_lip = _safe_vx(xw_arr[i_s], wz, -1.0)
        xe_lip = _safe_vx(xe_arr[i_s], wz, +1.0)
        xw_f = min(xw_lip, _safe_vx(xw_sm_a[i_s], wz, -1.0))
        xe_f = max(xe_lip, _safe_vx(xe_sm_a[i_s], wz, +1.0))
        med_f = None
        if ml_arr[i_s] is not None and mr_arr[i_s] is not None:
            ml_f = _safe_vx(ml_arr[i_s], wz, +1.0)
            mr_f = _safe_vx(mr_arr[i_s], wz, -1.0)
            if mr_f - ml_f >= 0.22:
                med_f = (ml_f, mr_f)
        nh_slices.append((wz, (xw_f, xe_f, med_f, xw_lip, xe_lip)))

    ca_nh, sa_nh = math.cos(math.radians(29.0)), math.sin(math.radians(29.0))
    def _nh_uv(wx, wz, scale=1.05):
        return ((wx * ca_nh + wz * sa_nh) / scale, (-wx * sa_nh + wz * ca_nh) / scale)

    _valid_nh_edges = [(z_v, sv[0], sv[1]) for z_v, sv in nh_slices if sv is not None]

    def _edge_road_y_at(wx_p, wz_p):
        """Round 2: smooth slope-limited height field anchored flush to FSB asphalt edge."""
        z_base = float(SF_uf1(wx_p, wz_p))
        if rcs.fsb_has_asphalt(ts, wx_p, wz_p):
            try:
                ry = float(ts.surface_y(wx_p, wz_p, mode="road"))
                z_base = min(z_base, ry + 0.004)
            except Exception:
                pass
        return z_base

    def _nh_vec(wx_p, wz_p, dz_off, clamp_road=False):
        lx_p, ly_p = ul.w2l_xy(ts, wx_p, wz_p)
        base_y = float(SF_uf1(wx_p, wz_p)) - ts.anc_y
        z_val = base_y + dz_off
        if clamp_road and rcs.fsb_has_asphalt(ts, wx_p, wz_p):
            try:
                z_val = min(z_val, float(ts.surface_y(wx_p, wz_p, mode="road")) - ts.anc_y + 0.010)
            except Exception:
                pass
        return Vector((lx_p, ly_p, z_val))

    def _emit_strip_quad(x0a, x0b, z0, x1a, x1b, z1, dz_a, dz_b, mat_idx, uv_scale=1.15, check_road=True):
        """Watertight slice quad between slice z0 [x0a..x0b] and z1 [x1a..x1b] (x0a < x0b, z0 < z1)."""
        corners = [(x0a, z0), (x0b, z0), (x1b, z1), (x1a, z1)]
        if check_road and (any(_pt_hits_road(vx, vz) for vx, vz in corners) or guard.hits_quad_exact(corners)):
            return False
        _clp_s = mat_idx in UF1_DRIVABLE_MATS
        p0a = _nh_vec(x0a, z0, dz_a, _clp_s)
        p0b = _nh_vec(x0b, z0, dz_b, _clp_s)
        p1b = _nh_vec(x1b, z1, dz_b, _clp_s)
        p1a = _nh_vec(x1a, z1, dz_a, _clp_s)
        # Since z1 > z0 -> ly1 < ly0, upward CCW normal is (p1a, p1b, p0b, p0a)!
        b.add_quad(
            p1a, p1b, p0b, p0a,
            [_nh_uv(x1a, z1, uv_scale), _nh_uv(x1b, z1, uv_scale),
             _nh_uv(x0b, z0, uv_scale), _nh_uv(x0a, z0, uv_scale)],
            mat_idx,
        )
        return True

    # Factor from perpendicular distance to world dX slice offset (cos 29 deg = 0.8746 -> 1/cos = 1.143)
    SEC_NH = 1.143

    for idx_s in range(len(nh_slices) - 1):
        z0_s, s0 = nh_slices[idx_s]
        z1_s, s1 = nh_slices[idx_s + 1]
        if not s0 or not s1:
            continue
        xw0, xe0, med0, xwl0, xel0 = s0
        xw1, xe1, med1, xwl1, xel1 = s1
        mz_s = 0.5 * (z0_s + z1_s)
        # Round 3: vertices are already guaranteed off guard pixels by _safe_vx(±0.022);
        # no chord-midpoint shrink (it pulled lips up to 0.45m away from curved asphalt edge and exposed FSB mat9 strips!).
        xw0, xw1 = min(xw0, xwl0), min(xw1, xwl1)
        xe0, xe1 = max(xe0, xel0), max(xe1, xel1)

        # 6a. FLUSH MID-GREY/BUFF CONCRETE-BLOCK CENTRAL MEDIAN + SLIM 11cm GRANITE BORDER STONES (#71!)
        if med0 and med1:
            m0_a, m0_b = med0
            m1_a, m1_b = med1
            w0_m, w1_m = m0_b - m0_a, m1_b - m1_a
            if w0_m >= 0.22 and w1_m >= 0.22:
                cb0 = min(0.11, w0_m * 0.11)
                cb1 = min(0.11, w1_m * 0.11)
                h_edge = 0.010
                h_mid = 0.016
                # Flush edge seal + slim 11cm dark granite border stones + warm mid-grey/buff block paver interior!
                if not any(_pt_hits_road(vx, vz) for vx, vz in ((m0_a, z0_s), (m0_b, z0_s), (m1_a, z1_s), (m1_b, z1_s))):
                    pL0_b, pL0_t = _nh_vec(m0_a, z0_s, -0.22), _nh_vec(m0_a, z0_s, h_edge)
                    pL1_b, pL1_t = _nh_vec(m1_a, z1_s, -0.22), _nh_vec(m1_a, z1_s, h_edge)
                    pR0_b, pR0_t = _nh_vec(m0_b, z0_s, -0.22), _nh_vec(m0_b, z0_s, h_edge)
                    pR1_b, pR1_t = _nh_vec(m1_b, z1_s, -0.22), _nh_vec(m1_b, z1_s, h_edge)
                    b.add_quad(pL0_b, pL1_b, pL1_t, pL0_t, [(0, 0), (0.5, 0), (0.5, 0.1), (0, 0.1)], M["STONE_WALL_R"])
                    b.add_quad(pR1_b, pR0_b, pR0_t, pR1_t, [(0, 0), (0.5, 0), (0.5, 0.1), (0, 0.1)], M["STONE_WALL_R"])

                    _emit_strip_quad(m0_a, m0_a + cb0, z0_s, m1_a, m1_a + cb1, z1_s, h_edge, h_mid, M["STONE_WALL_R"], 1.0, check_road=False)
                    _emit_strip_quad(m0_b - cb0, m0_b, z0_s, m1_b - cb1, m1_b, z1_s, h_mid, h_edge, M["STONE_WALL_R"], 1.0, check_road=False)
                    med_mat = M["COBBLE_APRON"] if mz_s > -360.5 else M["MEDIAN_PAVER"]
                    _emit_strip_quad(m0_a + cb0, m0_b - cb0, z0_s, m1_a + cb1, m1_b - cb1, z1_s, h_mid, h_mid, med_mat, 0.92, check_road=False)

                    if idx_s % 2 == 0:
                        for jx_a, jx_b in ((m0_a, m0_a + cb0), (m0_b - cb0, m0_b)):
                            jp0 = _nh_vec(jx_a, z0_s, h_mid + 0.002)
                            jp1 = _nh_vec(jx_b, z0_s, h_mid + 0.002)
                            jd = Vector((-0.008, -0.015, 0.0))
                            b.add_quad(jp0, jp1, jp1 + jd, jp0 + jd, [(0, 0), (0.2, 0), (0.2, 0.04), (0, 0.04)], M["CURB_JOINT"])
                    stats["paver_quads"] += 1

        # 6b. EAST / LEFT SIDE (Nimet Markt / City Doener, #71 & #73):
        #     Continuous flush dark basalt gutter + bevelled granite curb + 4.85m continuous cool-grey
        #     block-paver parking apron + raised granite curb + continuous shopfront sidewalk promenade!
        if -430.5 <= mz_s <= -363.0:
            in_lohweg_gap = (-371.8 <= mz_s <= -366.2)
            g_w = 0.30 * SEC_NH
            c_w = 0.16 * SEC_NH
            p_w = 4.85 * SEC_NH
            rc_w = 0.18 * SEC_NH
            sw_w = 6.20 * SEC_NH

            # Road-edge seal skirt right at xel0/xel1 + flush dark basalt sett gutter (ZERO green grass sliver & ZERO cliff wall #71!)
            # Round 3: emit UNCONDITIONALLY (corners are already road-safe via _safe_vx) so no slice gap exposes FSB mat9 strip!
            pE0_b, pE0_t = _nh_vec(xel0, z0_s, -0.24), _nh_vec(xel0, z0_s, 0.008)
            pE1_b, pE1_t = _nh_vec(xel1, z1_s, -0.24), _nh_vec(xel1, z1_s, 0.008)
            b.add_quad(pE0_b, pE1_b, pE1_t, pE0_t, [(0, 0), (0.5, 0), (0.5, 0.1), (0, 0.1)], M["DARK_GUTTER"])
            _emit_strip_quad(xel0, xe0 + g_w, z0_s, xel1, xe1 + g_w, z1_s, 0.008, 0.014, M["DARK_GUTTER"], 0.85, check_road=False)
            if idx_s % 16 == 6:
                gc_e = _nh_vec(0.5 * (xe0 + xe1) + 0.16, mz_s, 0.014)
                u_ge, n_ge = ul.wing_basis(math.radians(119.0))
                b.add_quad(gc_e - u_ge * 0.22 - n_ge * 0.13, gc_e + u_ge * 0.22 - n_ge * 0.13,
                           gc_e + u_ge * 0.22 + n_ge * 0.13, gc_e - u_ge * 0.22 + n_ge * 0.13,
                           [(0, 0), (1, 0), (1, 1), (0, 1)], M["GULLY_GRATE"])

            if not in_lohweg_gap:
                x0_c0, x1_c0 = xe0 + g_w, xe1 + g_w
                x0_c1, x1_c1 = x0_c0 + c_w, x1_c0 + c_w
                x0_p1, x1_p1 = x0_c1 + p_w, x1_c1 + p_w
                x0_r1, x1_r1 = x0_p1 + rc_w, x1_p1 + rc_w
                x0_s1, x1_s1 = x0_r1 + sw_w, x1_r1 + sw_w

                _emit_strip_quad(x0_c0, x0_c1, z0_s, x1_c0, x1_c1, z1_s, 0.014, 0.044, M["GRANITE_CURB"], 1.0, check_road=False)
                if _emit_strip_quad(x0_c1, x0_p1, z0_s, x1_c1, x1_p1, z1_s, 0.045, 0.088, M["PARK_PAVER"], 1.10, check_road=False):
                    stats["paver_quads"] += 1
                # Rear raised sidewalk curb riser + top + shopfront promenade (unconditional -> no slice gaps!)
                pr0_b, pr0_t = _nh_vec(x0_p1, z0_s, 0.085), _nh_vec(x0_p1, z0_s, 0.150)
                pr1_b, pr1_t = _nh_vec(x1_p1, z1_s, 0.085), _nh_vec(x1_p1, z1_s, 0.150)
                b.add_quad(pr0_b, pr1_b, pr1_t, pr0_t, [(0, 0), (0.5, 0), (0.5, 0.08), (0, 0.08)], M["GRANITE_CURB"])
                _emit_strip_quad(x0_p1, x0_r1, z0_s, x1_p1, x1_r1, z1_s, 0.150, 0.154, M["GRANITE_CURB"], 1.0, check_road=False)
                _emit_strip_quad(x0_r1, x0_s1, z0_s, x1_r1, x1_s1, z1_s, 0.154, 0.160, M["BLOCK_PAVER"], 1.35, check_road=False)

        # 6c. WEST / RIGHT SIDE (11F Tower / Parkdeck, #71, #72, #76):
        #     Continuous flush dark basalt gutter + bevelled granite curb + 4.85m continuous cool-grey
        #     block-paver parking apron (with curbed tree blister at wz in [-399.0..-396.0]) +
        #     distinct dark basalt raised rear curb + 3.0m sidewalk + lawn up to garden wall!
        if -431.5 <= mz_s <= -362.5:
            g_w = 0.30 * SEC_NH
            c_w = 0.16 * SEC_NH
            p_w = 4.85 * SEC_NH
            rc_w = 0.18 * SEC_NH
            sw_w = 3.10 * SEC_NH
            in_blister = (-399.0 <= mz_s <= -396.0)

            # Round 3: unconditional west-edge seal + gutter (fixes 0.6m slice gaps exposing FSB mat9 strip!)
            pW0_b, pW0_t = _nh_vec(xwl0, z0_s, -0.24), _nh_vec(xwl0, z0_s, 0.008)
            pW1_b, pW1_t = _nh_vec(xwl1, z1_s, -0.24), _nh_vec(xwl1, z1_s, 0.008)
            b.add_quad(pW1_b, pW0_b, pW0_t, pW1_t, [(0, 0), (0.5, 0), (0.5, 0.1), (0, 0.1)], M["DARK_GUTTER"])
            _emit_strip_quad(xw0 - g_w, xwl0, z0_s, xw1 - g_w, xwl1, z1_s, 0.014, 0.008, M["DARK_GUTTER"], 0.85, check_road=False)
            if idx_s % 16 == 10:
                gc_w = _nh_vec(0.5 * (xw0 + xw1) - 0.16, mz_s, 0.014)
                u_gw, n_gw = ul.wing_basis(math.radians(119.0))
                b.add_quad(gc_w - u_gw * 0.22 - n_gw * 0.13, gc_w + u_gw * 0.22 - n_gw * 0.13,
                           gc_w + u_gw * 0.22 + n_gw * 0.13, gc_w - u_gw * 0.22 + n_gw * 0.13,
                           [(0, 0), (1, 0), (1, 1), (0, 1)], M["GULLY_GRATE"])

            x0_c0, x1_c0 = xw0 - g_w, xw1 - g_w
            x0_c1, x1_c1 = x0_c0 - c_w, x1_c0 - c_w
            x0_p1, x1_p1 = x0_c1 - p_w, x1_c1 - p_w
            x0_r1, x1_r1 = x0_p1 - rc_w, x1_p1 - rc_w
            x0_s1, x1_s1 = x0_r1 - sw_w, x1_r1 - sw_w

            curb_h = 0.125 if in_blister else 0.044
            _emit_strip_quad(x0_c1, x0_c0, z0_s, x1_c1, x1_c0, z1_s, curb_h, 0.014, M["GRANITE_CURB"], 1.0, check_road=False)
            ap_mat = M["BLOCK_PAVER"] if in_blister else M["PARK_PAVER"]
            ap_h0 = 0.130 if in_blister else 0.088
            ap_h1 = 0.125 if in_blister else 0.045
            if _emit_strip_quad(x0_p1, x0_c1, z0_s, x1_p1, x1_c1, z1_s, ap_h0, ap_h1, ap_mat, 1.10, check_road=False):
                stats["paver_quads"] += 1

            # Distinct dark basalt-granite rear curb separating parking bays from sidewalk (step_97_shot_2!)
            pw0_b, pw0_t = _nh_vec(x0_p1, z0_s, 0.085), _nh_vec(x0_p1, z0_s, 0.160)
            pw1_b, pw1_t = _nh_vec(x1_p1, z1_s, 0.085), _nh_vec(x1_p1, z1_s, 0.160)
            b.add_quad(pw1_b, pw0_b, pw0_t, pw1_t, [(0, 0), (0.5, 0), (0.5, 0.08), (0, 0.08)], M["DARK_GUTTER"])
            _emit_strip_quad(x0_r1, x0_p1, z0_s, x1_r1, x1_p1, z1_s, 0.162, 0.160, M["DARK_GUTTER"], 1.0, check_road=False)
            _emit_strip_quad(x0_s1, x0_r1, z0_s, x1_s1, x1_r1, z1_s, 0.166, 0.162, M["BLOCK_PAVER"], 1.35, check_road=False)
            # Lawn apron behind west sidewalk
            _emit_strip_quad(x0_s1 - 5.5, x0_s1, z0_s, x1_s1 - 5.5, x1_s1, z1_s, 0.120, 0.155, M["GRASS_MOUND"], 3.2, check_road=True)

    # 6d. FLUSH WEATHERED WHITE ANGLED STALL LINES ON BOTH EAST (#73 REVERSED!) & WEST (#72 UNIFORM!) APRONS!
    def _interp_edges_at_z(wz_q):
        for i in range(len(nh_slices) - 1):
            za, sa_v = nh_slices[i]
            zb_v, sb_v = nh_slices[i + 1]
            if sa_v and sb_v and za <= wz_q <= zb_v:
                t = (wz_q - za) / max(1e-6, zb_v - za)
                return (
                    sa_v[0] * (1.0 - t) + sb_v[0] * t,
                    sa_v[1] * (1.0 - t) + sb_v[1] * t,
                )
        return None

    def _paver_plane_z(wx_q, wz_q, side):
        """Exact height of the PARK_PAVER planar strip quad at (wx_q, wz_q) so stall stripes NEVER dip under pavers!"""
        ed_q = _interp_edges_at_z(wz_q)
        if not ed_q:
            return _nh_vec(wx_q, wz_q, 0.085).z
        g_w = 0.30 * SEC_NH
        c_w = 0.16 * SEC_NH
        p_w = 4.85 * SEC_NH
        if side == "east":
            xc1 = ed_q[1] + g_w + c_w
            xp1 = xc1 + p_w
            z_a = _nh_vec(xc1, wz_q, 0.045).z
            z_b = _nh_vec(xp1, wz_q, 0.088).z
            t_x = max(0.0, min(1.0, (wx_q - xc1) / max(1e-4, xp1 - xc1)))
            return z_a * (1.0 - t_x) + z_b * t_x
        else:
            xc1 = ed_q[0] - g_w - c_w
            xp1 = xc1 - p_w
            z_a = _nh_vec(xc1, wz_q, 0.045).z
            z_b = _nh_vec(xp1, wz_q, 0.088).z
            t_x = max(0.0, min(1.0, (xc1 - wx_q) / max(1e-4, xc1 - xp1)))
            return z_a * (1.0 - t_x) + z_b * t_x

    def _add_flush_stall_stripe(wx_a, wz_a, wx_b, wz_b, side, half_w=0.045):
        """6-subsegment plane-locked stall stripe (+0.9cm above PARK_PAVER plane) -> 100% unbroken white stall lines!"""
        dx_l, dz_l = wx_b - wx_a, wz_b - wz_a
        L_l = math.hypot(dx_l, dz_l)
        if L_l < 0.5:
            return
        nx_w, nz_w = (-dz_l / L_l) * half_w, (dx_l / L_l) * half_w
        n_sub = 6
        for ks in range(n_sub):
            t0, t1 = ks / n_sub, (ks + 1) / n_sub
            xa0, za0 = wx_a + dx_l * t0, wz_a + dz_l * t0
            xa1, za1 = wx_a + dx_l * t1, wz_a + dz_l * t1
            c_pts = [
                (xa0 - nx_w, za0 - nz_w),
                (xa0 + nx_w, za0 + nz_w),
                (xa1 + nx_w, za1 + nz_w),
                (xa1 - nx_w, za1 - nz_w),
            ]
            if any(_vertex_hits_grid(vx, vz) for vx, vz in c_pts):
                continue
            pts3d = []
            for vx, vz in c_pts:
                lx_v, ly_v = ul.w2l_xy(ts, vx, vz)
                pts3d.append(Vector((lx_v, ly_v, _paver_plane_z(vx, vz, side) + 0.009)))
            p0, p1, p2, p3 = pts3d
            if (p1 - p0).cross(p2 - p0).z >= 0:
                b.add_quad(p0, p1, p2, p3, [(0, 0), (0.1, 0), (0.1, 0.2), (0, 0.2)], M["STALL_LINE"])
            else:
                b.add_quad(p3, p2, p1, p0, [(0, 0), (0.1, 0), (0.1, 0.2), (0, 0.2)], M["STALL_LINE"])

    for z_st in np.arange(-427.5, -365.5, 3.05):
        ed = _interp_edges_at_z(float(z_st))
        if not ed:
            continue
        xw_c, xe_c = ed

        # LEFT / EAST STALLS (#73 — REVERSED ANGLE: slants UP-LEFT toward City Doener/roundabout!)
        if not (-374.5 <= z_st <= -366.0):
            xe_start = xe_c + (0.50 * SEC_NH)
            wx_e_end = xe_start + 4.55 * 0.8745 + 3.85 * (-0.485)
            wz_e_end = float(z_st) + 4.55 * 0.485 + 3.85 * 0.8745
            if wz_e_end <= -362.0 and not (-371.8 <= wz_e_end <= -366.2):
                _add_flush_stall_stripe(xe_start, float(z_st), wx_e_end, wz_e_end, "east")

        # RIGHT / WEST STALLS (#72 — UNIFORM 2.5m x 5.0m STALLS: slants gently UP-RIGHT along SSW driving direction!)
        if not (-400.2 <= z_st <= -395.2):
            xw_start = xw_c - (0.50 * SEC_NH)
            wx_w_end = xw_start + 4.55 * (-0.8745) + 3.10 * (-0.485)
            wz_w_end = float(z_st) + 4.55 * (-0.485) + 3.10 * 0.8745
            if wz_w_end <= -362.8 and not (-399.0 <= wz_w_end <= -396.0):
                _add_flush_stall_stripe(xw_start, float(z_st), wx_w_end, wz_w_end, "west")

    # Round 2: origami static cars on Nordhoff diagonal stalls stripped (clean apron, 0 levitation hits).

    # 6e. Light-Grey Precast Garden Screen Wall with Vertical Slit Windows behind West Parking (step_97_shot_1/2!)
    scr_pts = [(1075.5, -369.5), (1088.5, -396.5)]
    if not guard.hits_point(1075.5, -369.5, margin_m=1.2) and not guard.hits_point(1088.5, -396.5, margin_m=1.2):
        sx0, sz0 = scr_pts[0]
        sx1, sz1 = scr_pts[1]
        n_pan = 5
        yaw_sw = math.atan2(sz1 - sz0, sx1 - sx0)
        u_sw, n_sw = ul.wing_basis(yaw_sw)
        seg_sw = math.hypot(sx1 - sx0, sz1 - sz0) / n_pan
        for pi_s in range(n_pan):
            t_s = (pi_s + 0.5) / n_pan
            wx_s = sx0 + (sx1 - sx0) * t_s
            wz_s = sz0 + (sz1 - sz0) * t_s
            if guard.hits_obb(wx_s, wz_s, seg_sw, 0.5, yaw_sw, margin_m=0.8):
                continue
            lx_s, ly_s = ul.w2l_xy(ts, wx_s, wz_s)
            lz_s = z_fn_local(lx_s, ly_s)
            sc_v = Vector((lx_s, ly_s, 0.0))
            b.add_obox(sc_v, u_sw, n_sw, -seg_sw * 0.495, seg_sw * 0.495, -0.15, 0.15, lz_s - 0.25, lz_s + 1.85, M["WEATH_CONC"], uv=1.8)
            # Explicit grounding sliver from panel bottom corner straight down below FSB ground
            # (screen-wall panels weld spatially into one wide component -> guarantee Gate 1 = 0).
            _sw_floor = min(z_fn_local(ul.w2l_xy(ts, wx_s, wz_s)[0], ul.w2l_xy(ts, wx_s, wz_s)[1]),
                            lz_s - 0.25) - 0.55
            _sw_p0 = sc_v + u_sw * (-seg_sw * 0.47) + n_sw * 0.15 + UP * (lz_s - 0.25)
            _sw_p1 = _sw_p0 + u_sw * 0.004
            b.add_quad(_sw_p0, _sw_p1, _sw_p1 - UP * max(0.5, (_sw_p0.z - _sw_floor)),
                       _sw_p0 - UP * max(0.5, (_sw_p0.z - _sw_floor)),
                       [(0, 0), (0.01, 0), (0.01, 0.1), (0, 0.1)], M["WEATH_CONC"])
            b.add_obox(sc_v, u_sw, n_sw, -seg_sw * 0.50, seg_sw * 0.50, -0.18, 0.18, lz_s + 1.85, lz_s + 1.92, M["GRANITE_CURB"], uv=1.5, skip_bottom=False)
            for sl_i in (-0.90, -0.30, 0.30, 0.90):
                b.add_obox(sc_v + u_sw * sl_i, u_sw, n_sw, -0.07, 0.07, -0.16, 0.16, lz_s + 0.45, lz_s + 1.55, M["ANTHRACITE"], uv=0.6)

    # 6f. #76 FOREGROUND RIGHT BLUE P SIGN, DARK MONUMENT STELE & 3-STAKE WOODEN SAPLING FRAME (Dreibock!)
    #     Positioned to match step_97_shot_1_shot1.png pixel coordinates!
    for px_s, pz_s, pyaw_s in [(1100.3, -409.6, 202.0), (1086.2, -377.5, 202.0)]:
        if not guard.hits_point(px_s, pz_s, margin_m=0.55):
            lx_ps, ly_ps = ul.w2l_xy(ts, px_s, pz_s)
            lz_ps = z_fn_local(lx_ps, ly_ps)
            b.add_stvo_sign_post(Vector((lx_ps, ly_ps, lz_ps + 0.02)), pyaw_s, [
                ("z314_parking", 0.62, 0.62, 0.30),
                ("z314_sub_pkw", 0.58, 0.32, 0.82),
                ("z314_sub_2std", 0.58, 0.36, 1.18),
            ], M["GALV_STEEL"], M["STVO_SIGNS"], M["SIGN_BACK"], h_pole=2.72, double_sided=True)
            stats["signs"] += 1

    # Tall dark anthracite vertical monument stele at far-right edge of step_97_shot_1 (px ~ 1235!)
    if not guard.hits_point(1100.4, -412.8, margin_m=0.8):
        lx_st, ly_st = ul.w2l_xy(ts, 1100.4, -412.8)
        lz_st = z_fn_local(lx_st, ly_st)
        u_st_m, n_st_m = ul.wing_basis(math.radians(118.0))
        c_stm = Vector((lx_st, ly_st, 0.0))
        b.add_obox(c_stm, u_st_m, n_st_m, -0.44, 0.44, -0.20, 0.20, lz_st - 0.30, lz_st + 0.14, M["GRANITE_CURB"], uv=1.0)
        b.add_obox(c_stm, u_st_m, n_st_m, -0.37, 0.37, -0.12, 0.12, lz_st + 0.14, lz_st + 2.58, M["STELE_DARK"], uv=1.5)
        b.add_obox(c_stm, u_st_m, n_st_m, -0.38, 0.38, -0.13, 0.13, lz_st + 2.44, lz_st + 2.60, M["GALV_STEEL"], uv=1.0, skip_bottom=False)

    # Authentic 3-stake wooden tree-support frame (Dreibock) + young airy autumn sprigs in the tree blister (step_97_shot_1/2!)
    db_x, db_z = 1096.6, -397.6
    if not guard.hits_point(db_x, db_z, margin_m=0.85):
        lxd, lyd = ul.w2l_xy(ts, db_x, db_z)
        lzd = z_fn_local(lxd, lyd) + 0.12
        cd = Vector((lxd, lyd, lzd))
        b.add_cyl(cd - UP * 0.05, cd + UP * 0.03, 0.58, 0.58, 10, M["MULCH_PIT"], cap_top=True)
        stake_tops = []
        for k_st in range(3):
            ang_st = math.radians(30.0 + k_st * 120.0)
            p_sb = cd + Vector((math.cos(ang_st) * 0.42, math.sin(ang_st) * 0.42, -0.08))
            p_st = cd + Vector((math.cos(ang_st) * 0.38, math.sin(ang_st) * 0.38, 1.48))
            b.add_cyl(p_sb, p_st, 0.034, 0.032, 6, M["STAKE_WOOD"], cap_top=True)
            stake_tops.append(p_st - UP * 0.14)
        for k_st in range(3):
            b.add_cyl(stake_tops[k_st], stake_tops[(k_st + 1) % 3], 0.024, 0.024, 5, M["STAKE_WOOD"])

    for rbx, rbz in [(1095.6, -402.5), (1093.8, -397.6)]:
        if not guard.hits_point(rbx, rbz, margin_m=0.6):
            lxb, lyb = ul.w2l_xy(ts, rbx, rbz)
            lzb = z_fn_local(lxb, lyb)
            cb_r = Vector((lxb, lyb, lzb))
            b.add_cyl(cb_r - UP * 0.15, cb_r + UP * 0.95, 0.045, 0.045, 8, M["TACTILE_W"], cap_top=True)
            for rz0 in (0.22, 0.56, 0.84):
                b.add_cyl(cb_r + UP * rz0, cb_r + UP * (rz0 + 0.11), 0.047, 0.047, 8, M["BOLLARD_RED"])

    # ==========================================================================
    # 7. FRIEDHOF ALTENBAUNA DRY-STACKED SLATE RETAINING WALL EDGE & TREE PITS
    # ==========================================================================
    st = z4_data["street"]
    cem_edges = [e for e in st["kirchbaunaer_edges"] if -262.0 <= e[0] <= -246.0]
    for k in range(len(cem_edges) - 1):
        z0, z1 = cem_edges[k][0], cem_edges[k + 1][0]
        x0, x1 = cem_edges[k][2] + 4.2, cem_edges[k + 1][2] + 4.2
        mx, mz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        if guard.hits_point(mx, mz, margin_m=0.6):
            continue
        seg_l = math.hypot(x1 - x0, z1 - z0)
        yaw = math.atan2(z1 - z0, x1 - x0)
        u_w, n_w = ul.wing_basis(yaw)
        lx, ly = ul.w2l_xy(ts, mx, mz)
        lz = z_fn_local(lx, ly)
        wc = Vector((lx, ly, 0.0))
        b.add_obox(wc, u_w, n_w, -seg_l * 0.53, seg_l * 0.53, -0.26, 0.26, lz - 0.50, lz + 1.40, M["SLATE_WALL"], uv=2.0)
        b.add_obox(wc, u_w, n_w, -seg_l * 0.54, seg_l * 0.54, -0.30, 0.30, lz + 1.40, lz + 1.49, M["GRANITE_CURB"], uv=1.8, skip_bottom=False)
        collisions.append(zb.make_obb_record(f"uf1_friedhof_wall_{k}", "wall", mx, mz, seg_l, 0.60, yaw, lz + ts.anc_y, 1.49))
        stats["walls"] += 1

    for tp_x, tp_z in [(1068.5, -264.0), (1073.0, -278.0), (1078.2, -296.0)]:
        if not guard.hits_obb(tp_x, tp_z, 1.8, 1.8, math.radians(118.0), margin_m=0.45):
            lx, ly = ul.w2l_xy(ts, tp_x, tp_z)
            lz = z_fn_local(lx, ly)
            u_p, n_p = ul.wing_basis(math.radians(118.0))
            tc = Vector((lx, ly, lz))
            b.add_obox(tc, u_p, n_p, -0.78, 0.78, -0.78, 0.78, -0.32, 0.075, M["MULCH_PIT"], uv=1.4)
            for side_b in (-0.82, 0.82):
                b.add_obox(tc + n_p * side_b, u_p, n_p, -0.88, 0.88, -0.07, 0.07, -0.32, 0.155, M["GRANITE_CURB"], uv=1.0)
                b.add_obox(tc + u_p * side_b, u_p, n_p, -0.07, 0.07, -0.88, 0.88, -0.32, 0.155, M["GRANITE_CURB"], uv=1.0)
            for su_h in (-0.42, 0.42):
                b.add_cyl(tc + u_p * su_h - UP * 0.35, tc + u_p * su_h + UP * 0.64, 0.028, 0.028, 6, M["ANTHRACITE"])
            b.add_cyl(tc - u_p * 0.42 + UP * 0.64, tc + u_p * 0.42 + UP * 0.64, 0.028, 0.028, 6, M["ANTHRACITE"])

    # ==========================================================================
    # 8. GERMAN StVO TRAFFIC SIGNS, MODERN LED STREETLAMPS & STREET FURNITURE
    # ==========================================================================
    def place_sign(wx, wz, yaw_deg, items, h_pole=2.60, double_sided=True):
        for ox, oz in ((0.0, 0.0), (0.40, 0.0), (-0.40, 0.0), (0.0, 0.40), (0.0, -0.40), (0.70, 0.70), (-0.70, -0.70)):
            tx, tz = wx + ox, wz + oz
            if not guard.hits_point(tx, tz, margin_m=0.35):
                lx, ly = ul.w2l_xy(ts, tx, tz)
                lz = z_fn_local(lx, ly)
                b.add_stvo_sign_post(Vector((lx, ly, lz + 0.02)), yaw_deg, items,
                                     M["GALV_STEEL"], M["STVO_SIGNS"], M["SIGN_BACK"],
                                     h_pole=h_pole, double_sided=double_sided)
                stats["signs"] += 1
                return

    # NE Nordhoff roundabout approach signs (clearly visible in Shot 0 #75!)
    place_sign(1084.2, -358.8, 198.0, [("z350_crosswalk", 0.72, 0.72, 0.35), ("z222_keepright", 0.56, 0.56, 1.08)], h_pole=2.62, double_sided=True)
    place_sign(1091.8, -353.5, 198.0, [("z350_crosswalk", 0.70, 0.70, 0.35)], h_pole=2.58, double_sided=True)
    place_sign(1077.5, -361.5, 198.0, [("z350_crosswalk", 0.72, 0.72, 0.35)], h_pole=2.62, double_sided=True)
    # South Kirchbaunaer leg signs
    place_sign(1067.5, -322.0, 290.0, [("z350_crosswalk", 0.68, 0.68, 0.35)], h_pole=2.55, double_sided=True)
    place_sign(1076.8, -319.5, 290.0, [("z350_crosswalk", 0.68, 0.68, 0.35)], h_pole=2.55, double_sided=True)
    place_sign(1056.2, -323.5, 295.0, [("z350_crosswalk", 0.68, 0.68, 0.35)], h_pole=2.55, double_sided=True)
    # West FEA leg signs (#82 & #84 left of compare_02!)
    place_sign(1055.8, -333.2, 292.0, [("z350_crosswalk", 0.70, 0.70, 0.35)], h_pole=2.58, double_sided=True)
    place_sign(1050.8, -338.0, 292.0, [("z350_crosswalk", 0.68, 0.68, 0.35)], h_pole=2.55, double_sided=True)
    place_sign(1041.2, -346.3, 292.0, [("z350_crosswalk", 0.66, 0.66, 0.34), ("z222_keepright", 0.54, 0.54, 1.00)], h_pole=2.52, double_sided=True)
    place_sign(1051.5, -356.0, 292.0, [("z350_crosswalk", 0.68, 0.68, 0.35)], h_pole=2.55, double_sided=True)

    # Roundabout (Zeichen 215) + Yield (Zeichen 205) stacked entry signs
    place_sign(1076.2, -365.0, 198.0, [("z205_yield", 0.68, 0.62, 0.34), ("z215_roundabout", 0.62, 0.62, 1.04)], h_pole=2.68, double_sided=False)
    place_sign(1075.5, -315.0, 295.0, [("z205_yield", 0.68, 0.62, 0.34), ("z215_roundabout", 0.62, 0.62, 1.04)], h_pole=2.65, double_sided=False)
    place_sign(1047.5, -337.2, 110.0, [("z205_yield", 0.68, 0.62, 0.34), ("z215_roundabout", 0.62, 0.62, 1.04)], h_pole=2.65, double_sided=False)

    place_sign(1067.5, -258.5, 295.0, [
        ("z314_parking", 0.56, 0.56, 0.30),
        ("z314_sub_pkw", 0.56, 0.32, 0.78),
        ("z314_sub_2std", 0.56, 0.38, 1.16),
    ], h_pole=2.65)
    place_sign(1117.5, -384.0, 200.0, [("z314_parking", 0.58, 0.58, 0.30), ("z314_sub_2std", 0.58, 0.36, 0.80)], h_pole=2.55)
    place_sign(1084.0, -321.5, 35.0, [("street_kirchbaunaer", 0.76, 0.22, 0.16)], h_pole=2.45)

    # Modern German LED Streetlamps (including Nordhoff & P1 floodlights visible in Shot 0 #75 & Shot 1 #84!)
    lamp_specs = [
        (1086.0, -315.5, 200.0),
        (1077.5, -295.0, 200.0),
        (1069.0, -271.0, 200.0),
        (1099.5, -354.0, 150.0),
        (1118.0, -378.0, 150.0),
        (1084.0, -372.0, 330.0),
        (1064.5, -365.0,  25.0),
        (1046.0, -358.5,  90.0),
        (1050.5, -331.0, 315.0),
        (1033.0, -326.5, 295.0),
        (1018.0, -333.5, 295.0),
        (1058.5, -304.0,  20.0),
    ]
    for lx_w, lz_w, arm_deg in lamp_specs:
        rad = math.radians(arm_deg)
        for step_back in (0.0, 0.8, 1.6, 2.4):
            px = lx_w - math.cos(rad) * step_back
            pz = lz_w - math.sin(rad) * step_back
            hx = px + math.cos(rad) * 1.10
            hz = pz + math.sin(rad) * 1.10
            if not guard.hits_point(px, pz, margin_m=0.55) and not guard.hits_point(hx, hz, margin_m=0.45):
                lx, ly = ul.w2l_xy(ts, px, pz)
                lz = z_fn_local(lx, ly)
                b.add_modern_streetlamp(Vector((lx, ly, lz + 0.10)), arm_deg,
                                        M["GALV_STEEL"], M["ANTHRACITE"], M["LAMP_LENS"], h_lamp=7.8, arm_len=0.74)
                stats["lamps"] += 1
                break

    # U-hoop stainless bike rack row on NE plaza left of Hotel Scirocco
    br_x, br_z = 1094.5, -353.0
    if not guard.hits_obb(br_x, br_z, 4.5, 1.4, math.radians(118.0), margin_m=0.6):
        u_br, n_br = ul.wing_basis(math.radians(118.0))
        lx, ly = ul.w2l_xy(ts, br_x, br_z)
        lz = z_fn_local(lx, ly) + 0.12
        bc = Vector((lx, ly, lz))
        for bi_r in range(5):
            off_r = -1.8 + bi_r * 0.90
            rc_h = bc + u_br * off_r
            for sn in (-0.38, 0.38):
                b.add_cyl(rc_h + n_br * sn - UP * 0.40, rc_h + n_br * sn + UP * 0.80, 0.026, 0.026, 6, M["GALV_STEEL"])
            b.add_cyl(rc_h - n_br * 0.38 + UP * 0.80, rc_h + n_br * 0.38 + UP * 0.80, 0.026, 0.026, 6, M["GALV_STEEL"])
            stats["bike_racks"] += 1

    # Grey Verteilerkasten utility cabinets (NOTE: removed bright box from 11F front lawn #83!)
    for ux, uz, uyaw in [(1084.2, -304.0, 118.0), (1103.5, -356.5, 118.0)]:
        if not guard.hits_obb(ux, uz, 1.2, 0.8, math.radians(uyaw), margin_m=0.5):
            lx, ly = ul.w2l_xy(ts, ux, uz)
            lz = z_fn_local(lx, ly) + 0.10
            u_c, n_c = ul.wing_basis(math.radians(uyaw))
            uc = Vector((lx, ly, lz))
            b.add_obox(uc, u_c, n_c, -0.48, 0.48, -0.24, 0.24, -0.45, 0.16, M["GRANITE_CURB"], uv=1.0)
            b.add_obox(uc, u_c, n_c, -0.44, 0.44, -0.20, 0.20, 0.16, 1.28, M["UTILITY_GREY"], uv=1.4)
            b.add_obox(uc, u_c, n_c, -0.46, 0.46, -0.22, 0.22, 1.28, 1.36, M["ANTHRACITE"], uv=1.0, skip_bottom=False)

    for bx, bz in [(1089.0, -337.5), (1081.5, -315.5), (1054.5, -327.0)]:
        if not guard.hits_point(bx, bz, margin_m=0.55):
            lx, ly = ul.w2l_xy(ts, bx, bz)
            lz = z_fn_local(lx, ly) + 0.12
            bc = Vector((lx, ly, lz))
            b.add_cyl(bc - UP * 0.45, bc + UP * 0.98, 0.032, 0.032, 6, M["ANTHRACITE"])
            b.add_obox(bc + Vector((0.14, 0.0, 0.0)), Vector((1, 0, 0)), Vector((0, 1, 0)),
                       -0.16, 0.16, -0.14, 0.14, 0.42, 0.92, M["ORANGE_BIN"], uv=1.0, skip_bottom=False)
            b.add_obox(bc + Vector((0.14, 0.0, 0.0)), Vector((1, 0, 0)), Vector((0, 1, 0)),
                       -0.17, 0.17, -0.15, 0.15, 0.92, 0.98, M["ANTHRACITE"], uv=1.0, skip_bottom=False)

    bollard_pts = [
        (1053.5, -329.0), (1051.2, -323.5), (1048.8, -318.0), (1046.5, -312.5),
        (1044.2, -307.0), (1042.0, -301.5), (1091.5, -349.0), (1094.0, -351.2),
    ]
    for bx, bz in bollard_pts:
        if not guard.hits_point(bx, bz, margin_m=0.55):
            lx, ly = ul.w2l_xy(ts, bx, bz)
            lz = z_fn_local(lx, ly) + 0.12
            bc = Vector((lx, ly, lz))
            b.add_cyl(bc - UP * 0.45, bc + UP * 0.90, 0.062, 0.058, 8, M["ANTHRACITE"], cap_top=True)
            b.add_cyl(bc + UP * 0.72, bc + UP * 0.82, 0.064, 0.064, 8, M["TACTILE_W"], cap_top=False)
            stats["bollards"] += 1

    # Native LOD1 trees registered via uf1_streetscape_meta.json["trees"] (all road-safe >=0.45m off z4_asph_grid.npy!):
    # - #81: 4 mature 15-17m linden/broadleaf trees west/SW of 11F tower screening bare grey 3F houses (S1_x = 588..760!)
    # - #79/#83: Large spreading oak + broadleaf on the 11F tower lawn reaching 3rd-4th floor (S1_x = 957..1070!)
    # - #80: 3 tall mature lindens on safe P1 islands rising high above z4_b064 into open sky (S1_x = 262..416!)
    # - Shot 0 top-right: 2 mature trees on right Nordhoff lawn screening top-right concrete wall (S0_x = 1118..1225!)
    uf1_trees = []
    tree_specs = [
        ("uf1_tree_fea81_1",     "tree_linden_lod1.glb",    1042.5, -363.2, 1.18,  15.0),
        ("uf1_tree_fea81_2",     "tree_broadleaf_lod1.glb", 1038.0, -359.5, 1.20,  95.0),
        ("uf1_tree_fea81_3",     "tree_linden_lod1.glb",    1032.5, -357.5, 1.18, 210.0),
        ("uf1_tree_fea81_4",     "tree_broadleaf_lod1.glb", 1026.0, -355.8, 1.18,  65.0),
        ("uf1_tree_11f_oak_1",   "tree_oak_lod1.glb",       1064.6, -363.2, 1.34,  40.0),
        ("uf1_tree_11f_oak_2",   "tree_broadleaf_lod1.glb", 1061.5, -360.5, 1.22, 175.0),
        ("uf1_tree_p1_80_1",     "tree_linden_lod1.glb",    1029.0, -330.0, 1.22,  30.0),
        ("uf1_tree_p1_80_2",     "tree_linden_lod1.glb",    1026.0, -334.0, 1.24, 145.0),
        ("uf1_tree_p1_80_3",     "tree_linden_lod1.glb",    1035.0, -340.0, 1.18, 255.0),
        ("uf1_tree_nh_screen_1", "tree_linden_lod1.glb",    1097.6, -407.2, 1.20,  25.0),
        ("uf1_tree_nh_screen_2", "tree_broadleaf_lod1.glb", 1098.4, -408.8, 1.16, 140.0),
    ]
    for tid, tglb, tx, tz, tscl, tyaw in tree_specs:
        if not guard.hits_point(tx, tz, margin_m=0.45):
            uf1_trees.append({
                "id": tid,
                "glb": tglb,
                "x": round(tx, 2),
                "z": round(tz, 2),
                "scale": round(tscl, 2),
                "yawDeg": round(tyaw, 1),
                "yOffset": -0.08,
            })

    rcs.auto_ground_bmesh(b, ts, floor_margin=0.45, gap_thresh=0.015, guard=guard)
    export_dir = os.path.join(UF1_DIR, "exports")
    final_glb = os.path.join(GAME_LANDMARKS_DIR, "uf1_east_roundabout_streetscape.glb")
    res = ul.export_uf1_glb("uf1_east_roundabout_streetscape", b, mats, export_dir, final_glb, max_mb=3.45,
                            extra_stats={"stats": stats, "clear_trees": clear_trees, "trees": uf1_trees, "collisions": collisions})

    with open(os.path.join(UF1_DIR, "uf1_streetscape_meta.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2, ensure_ascii=True)
    print("Done uf1_east_roundabout_streetscape.glb! Stats:", stats)


if __name__ == "__main__":
    build_uf1_streetscape()
